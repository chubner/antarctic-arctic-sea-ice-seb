"""
In this module, the relative humidity (based on the previous calculation of the absolute humidity) is calculated, but also the air density and the absolute wind speed are calculated.
"""
import cfgrib
import xarray as xr
import os
from datetime import datetime
import re
from pathlib import Path
import src.functions as fn
from netCDF4 import Dataset
import numpy as np
import shutil

import src.constants as cn
import src.functions as fn

import logging
logging.basicConfig(level=logging.INFO)

logging.info("loading lookup")
from module_create_lookup import lookup

logging.info("Starting data path organisation")

current_date = datetime.now().strftime("%Y-%m-%d")

years = ['1990_1991', '1992_1993', '1994_1995', '1996_1997', '1998_1999', '2000_2001', '2002_2003', '2004_2005', '2006_2007', '2008_2009', '2010_2011', '2012_2013', '2014_2015', '2016_2017', '2018_2019', '2020_2021', '2022_2023', '2024']
hemispheres = ['northern_hemisphere', 'southern_hemisphere']


for year in years[1:5]:
    hem = hemispheres[1]

    original_file = str(lookup[year, hem]['original'])
    logging.info(f"Processing {original_file}...")
    calculated_file = str(lookup[year, hem]['calculated'])
    logging.info(f"Processing {calculated_file}...")

    #exchanging filename
    new_file = re.sub(r'_\d{4}-\d{2}-\d{2}\.nc$', f'_{current_date}.nc', calculated_file)
    #rename file to current date
    if calculated_file != new_file:
        os.rename(calculated_file, new_file)
        logging.info(f"Renamed file:\n  From: {calculated_file}\n  To:   {new_file}")
    else:
        logging.info(f"File already has today's date: {new_file}")
        
    ## open dataset
    logging.info("open calculated dataset")
    ds = xr.open_dataset(new_file)
    ## open original dataset
    logging.info("open original dataset")
    ds_state, ds_rad = cfgrib.open_datasets(original_file)
    
    logging.info("Starting calculation")
    
    #calculate relative humidity
    rh_ice = ds['q_real_ice']/ds['q_sat_ice']
    rh_ice.attrs = {
        "units": "none, multiply with 100 for %",
        "long_name": "relative humidity over snow/ice",
        "description": "calculated with q_real_ice/q_sat_ice"
    }
    logging.info("relative humidity finished")
    #density
    dry_air_density = fn.rho_air_Andreas(T_v = ds_state['t2m'], #use T instead of virtual T 
                                         p = ds_state['sp'],
                                         SI = True)
    dry_air_density.attrs = {
        "units":"kg/m^3",
        "long_name":"dry air density",
        "description":"calculated with fn.rho_air_Andreas"
    }
    logging.info("dry air density finished")
    #wind
    wind_10 = np.sqrt((ds_state['u10'])**2 + (ds_state['v10'])**2)
    wind_10.attrs = {
        "units":"m/s",
        "long_name":"absolute windpeed at 10m height",
        "description":"calculated as sqrt(u10^2 + v10^2)"
    }
    logging.info("wind speed finished")
    q_sat_surf = fn.specific_humidity_from_T(T = ds_state['skt'], S = 0, 
                                             p = ds_state['sp'], ice = True,
                                             SI = True)
    q_sat_surf.attrs = {
        "units": "kg/kg",
        "long_name": "specific saturation humidity over snow/ice at surface",
        "description": "calculated with fn.specific_humidity_from_T, S=0, ice=0, skt and sp"
    }
    logging.info("q_sat_surf finished")
    logging.info("calculation finished. Start writing to file")
    # Append new variable to same file
    # --- Define new filename ---
    new_file_with_rh = re.sub(
        r'calculated_', 'calculated_rh_ice_rho_wind_', new_file
    )

    # --- Write new dataset ---
    try:
        ds_with_rh = ds.assign(q_sat_ice_surf = q_sat_surf,
                               rh_ice=rh_ice,
                               rho_air=dry_air_density,
                               wind10 = wind_10
                              )
        ds_with_rh.attrs = {
        "description":"calculated meteorological variables",
        "source":"ERA5"
        }
        ds_with_rh.to_netcdf(new_file_with_rh)
        logging.info(f"Successfully wrote dataset with rh_ice to {new_file_with_rh}")
    except Exception as e:
        logging.error(f"Failed to write {new_file_with_rh}: {e}")
        raise

    ds.close()
    logging.info(f"Processing complete for {new_file}")

