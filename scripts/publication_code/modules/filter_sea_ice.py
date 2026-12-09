"""
this module filteres data for sea ice concentration of >0 or >0.15 and writes the filtered data to a file. 
The data is loaded using a list provided from the module create_lookup_full_scratch.
Currently, the year entries 3:5 are selected as well as the northern hemisphere. 

The original files shared the pattern 'calculated_rh_ice_rho_wind_', while they are now written to 'meteo_filtered_siconc15_' and 'meteo_filtered_siconc0_' depending on the applied filter.
"""

import cfgrib
import xarray as xr
import os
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
from create_lookup_full_scratch import lookup

current_date = datetime.now().strftime("%Y-%m-%d")

years = ['1990_1991', '1992_1993', '1994_1995', '1996_1997', '1998_1999', '2000_2001', '2002_2003', '2004_2005', '2006_2007', '2008_2009', '2010_2011', '2012_2013', '2014_2015', '2016_2017', '2018_2019', '2020_2021', '2022_2023', '2024']

for year in years[3:5]:
    hem = 'northern_hemisphere'
    original_file = str(lookup[year, hem]['original'])
    logging.info(f"Processing {original_file}...")
    calculated_file = str(lookup[year, hem]['calculated'])
    logging.info(f"Processing {calculated_file}...")

    ds = xr.open_dataset(calculated_file)
    ds_state, ds_rad = cfgrib.open_datasets(original_file)
    logging.info(f"files loaded")
    ds_state_cleaned = ds_state.drop_vars(['u10','v10','d2m'])
    ds_merged_meteo = xr.merge([ds_state_cleaned,ds])
    logging.info(f"meteo files merged")
# filter for sic > 0
    ds_seaice = ds_merged_meteo.where(ds_merged_meteo.siconc > 0)
    logging.info(f"filtered for siconc > 0")
    ds_seaice_15 = ds_merged_meteo.where(ds_merged_meteo.siconc > 0.15)
    logging.info(f"filtered for siconc > 0.15")
# write to file
    logging.info(f"write to file")
    new_file = re.sub(r'_\d{4}-\d{2}-\d{2}\.nc$', f'_{current_date}.nc', calculated_file)
    sea_ice_filtered_file = re.sub(
        r'calculated_rh_ice_rho_wind_', 'meteo_filtered_siconc0_', new_file
    )
    sea_ice_filtered_file_15 = re.sub(
        r'calculated_rh_ice_rho_wind_', 'meteo_filtered_siconc15_', new_file
    )
    ds_seaice.attrs = {
        "description":"filtered for siconc > 0",
        }
    ds_seaice_15.attrs = {
        "description":"filtered for siconc > 15",
        }
    ds_seaice.to_netcdf(sea_ice_filtered_file)
    logging.info(f"Successfully wrote filtered dataset to {sea_ice_filtered_file}")
    ds_seaice_15.to_netcdf(sea_ice_filtered_file_15)
    logging.info(f"Successfully wrote filtered dataset to {sea_ice_filtered_file_15}")
    ds.close()
    ds_state.close()
    ds_rad.close()
    logging.info(f"closed files")
    