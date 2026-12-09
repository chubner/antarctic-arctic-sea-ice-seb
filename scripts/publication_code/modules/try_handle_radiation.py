"""
this script tries to handle the radiation data
it flattens the dimensions to the valid time and selects the respective summer months. 
All radiation data is written to a file with the characteristic string radiation_valid_time.

The module works with slurm arrays.
"""

import cfgrib
import xarray as xr
import os
import sys
from datetime import datetime
import re
from pathlib import Path
from netCDF4 import Dataset
import numpy as np
import shutil

import src.constants as cn
import src.functions as fn

import logging
logging.basicConfig(level=logging.INFO)

logging.info("loading lookup")
from create_lookup_sst import lookup

logging.info("getting year index and hemisphere")
# read SLURM array index (as integer)
task_id = int(os.getenv("SLURM_ARRAY_TASK_ID", "-1"))
if task_id < 0:
    raise ValueError("SLURM_ARRAY_TASK_ID was not set!")

# Read hemisphere passed from SLURM
hem = os.getenv("HEM", "northern_hemisphere")  # default if not set

logging.info("setting parameter")

current_date = datetime.now().strftime("%Y-%m-%d")
years = ['1990_1991', '1992_1993', '1994_1995', '1996_1997', '1998_1999', '2000_2001', '2002_2003', '2004_2005', '2006_2007', '2008_2009', '2010_2011', '2012_2013', '2014_2015', '2016_2017', '2018_2019', '2020_2021', '2022_2023', '2024']
summer_months = {'northern_hemisphere':[6, 7, 8], 
                 'southern_hemisphere':[1,2,12]}

year = years[task_id]
logging.info(f"SLURM task {task_id} processing year: {year} hemisphere: {hem}")

original_file = str(lookup[year, hem]['original'])
logging.info(f"Processing {original_file}...")
sst_file = str(lookup[year, hem]['sst'])
logging.info(f"Processing {sst_file}...")

sst_state, sst_rad = cfgrib.open_datasets(sst_file)
ds_state, ds_rad = cfgrib.open_datasets(original_file)
logging.info(f"files loaded")

merged_radiation = xr.merge([sst_rad, ds_rad])
logging.info(f"merged")
merged_stacked = merged_radiation.stack(valid_time=("time", "step")).drop_vars(["valid_time", "time", "step"])
logging.info(f"stacked")
# Stack valid_time the same way
valid_time_stacked = merged_radiation["valid_time"].stack(valid_time=("time", "step"))
logging.info(
    f"valid time stacked with shapes: merged={merged_stacked.valid_time.shape}, "
    f"valid_time={valid_time_stacked.shape}"
)
merged_assigned = merged_stacked.assign_coords(valid_time=("valid_time",valid_time_stacked.values))
logging.info(f"assigned")
merged_sorted = merged_assigned.sortby("valid_time")
logging.info(f"sorted")

summer = summer_months[hem]
merged_summer = merged_sorted.sel(valid_time=merged_sorted.valid_time.dt.month.isin(summer))

# Build filename
outfile_name = f"{year}_radiation_valid_time_{hem}_summer_ch_{current_date}.nc"

# Save inside derived_properties folder
outpath = Path('YOUR_DATA_PATH/ERA5_surface_meteorology/derived_properties/') / outfile_name #change this path

logging.info(f"Saving dataset to: {outpath}")

# -------------------------------------------------------
# Save dataset
# -------------------------------------------------------
merged_summer.to_netcdf(outpath)

logging.info("File saved successfully.")
    





