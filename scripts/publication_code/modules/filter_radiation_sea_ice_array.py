"""
this module filters data for sea ice concentration of >0 or >0.15 and writes the filtered data to a file. 
Here, it is applied to the radiation data and thus loads files from 
The data is loaded using a list provided from the module create_lookup_radiation.
It is adapted for the use of slurm job arrays.
"""

import xarray as xr
import cfgrib
import os
import sys
from datetime import datetime
import re
from pathlib import Path
import numpy as np
import shutil

import logging
logging.basicConfig(level=logging.INFO)

logging.info("getting year index and hemisphere")
# read SLURM array index (as integer)
task_id = int(os.getenv("SLURM_ARRAY_TASK_ID", "-1"))
if task_id < 0:
    raise ValueError("SLURM_ARRAY_TASK_ID was not set!")

# Read hemisphere and sea ice concentration passed from SLURM
hem = os.getenv("HEM", "northern_hemisphere")  # default if not set
sic = os.getenv("SIC", "siconc15")
logging.info("setting parameter")

current_date = datetime.now().strftime("%Y-%m-%d")
from create_lookup_radiation import lookup
years = ['1990_1991', '1992_1993', '1994_1995', '1996_1997', '1998_1999', '2000_2001', '2002_2003', '2004_2005', '2006_2007', '2008_2009', '2010_2011', '2012_2013', '2014_2015', '2016_2017', '2018_2019', '2020_2021', '2022_2023', '2024']
year = years[task_id]
logging.info(f"SLURM task {task_id} processing year: {year} hemisphere: {hem} sea ice concentration {sic}")


rad_file = str(lookup[year, hem]['radiation'])
logging.info(f"Processing {rad_file}...")
orig_file = str(lookup[year, hem]['original'])
logging.info(f"Processing {orig_file}...")

ds_rad = xr.open_dataset(rad_file).rename({"valid_time": "time"})
ds_state, ds_orig = cfgrib.open_datasets(orig_file)
logging.info("Opened file and renamed valid_time to time")

# filter for sea ice:
sic_value = float(sic.replace("siconc", ""))/100
ds_seaice = ds_rad.where(ds_state.siconc > sic_value)
logging.info(f"filtered for siconc > {sic_value}")

# write to file
logging.info(f"write to file")
new_file = re.sub(r'_\d{4}-\d{2}-\d{2}\.nc$', f'_{current_date}.nc', rad_file)
sea_ice_filtered_file = re.sub(r'radiation_valid_time_', f'radiation_valid_time_{sic}_', new_file)
ds_seaice.attrs = {"description":f"filtered for siconc > {sic_value}"}
ds_seaice.to_netcdf(sea_ice_filtered_file)
logging.info(f"Successfully wrote filtered dataset to {sea_ice_filtered_file}")

ds_rad.close()
ds_state.close()
ds_orig.close()
logging.info(f"closed files")
    