"""
This module matches the Polarstern data to the ERA5 humidity data and writes it to the file ERA5_humidity_like_Polarstern_siconc0.csv in the POLARSTERN folder in projects.
It can be run with match_humidity_polarstern.slurm
"""

import pandas as pd
import datetime as dt
import numpy as np
import xarray as xr

import math
from datetime import timedelta, datetime, date
import glob
from pathlib import Path
import os
from math import cos, radians

import src.pangaea_download as pado
import src.polarstern_handling as poha

import logging
logging.basicConfig(level=logging.INFO)

logging.info("setting data paths")

# set data paths
# Polarstern data
project_base = 'YOUR_DATA_PATH/POLARSTERN' #change this path
filtered_continuous_path = os.path.join(project_base, "sea_ice_filtered_continuous.csv")

# ERA5 humidity data:
filedir_ERA5 = Path("YOUR_DATA_PATH/ERA5_surface_meteorology/derived_properties/new_rh") #change this path
files_ERA5_north = sorted(filedir_ERA5.glob("*_calculated_humidities_northern_hemisphere_summer_ch_*.nc"))
files_ERA5_south = sorted(filedir_ERA5.glob("*_calculated_humidities_southern_hemisphere_summer_ch_*.nc"))
files_ERA5 = files_ERA5_north + files_ERA5_south

logging.info("all data paths set")

### crate filter from pandas dataframe
filtered_continuous = pd.read_csv(filtered_continuous_path, parse_dates=['datetime'])
filtered_continuous = poha.remove_erratic_values(filtered_continuous, 'ff [m/s]', 700)
useful_columns = ['event','datetime', 'latitude', 'longitude', 'altitude [m]', 'ttt [°c]', 'tdtdtd [°c]','rh [%]', 'pppp [hpa]', 'ff [m/s]', 'swd [w/m**2]']
filtered_continuous = filtered_continuous[useful_columns].sort_values(by="datetime").drop_duplicates(subset=["datetime", "latitude", "longitude"])

#create points in the xarray
times = xr.DataArray(filtered_continuous["datetime"].values, dims="points")
lats  = xr.DataArray(filtered_continuous["latitude"].values, dims="points")
lons  = xr.DataArray(filtered_continuous["longitude"].values, dims="points")

# split track points
north_mask = filtered_continuous['latitude'] >= 0
south_mask = filtered_continuous['latitude'] < 0

# northern points
times_north = xr.DataArray(filtered_continuous.loc[north_mask, 'datetime'].values, dims='points')
lats_north  = xr.DataArray(filtered_continuous.loc[north_mask, 'latitude'].values, dims='points')
lons_north  = xr.DataArray(filtered_continuous.loc[north_mask, 'longitude'].values, dims='points')

# southern points
times_south = xr.DataArray(filtered_continuous.loc[south_mask, 'datetime'].values, dims='points')
lats_south  = xr.DataArray(filtered_continuous.loc[south_mask, 'latitude'].values, dims='points')
lons_south  = xr.DataArray(filtered_continuous.loc[south_mask, 'longitude'].values, dims='points')

logging.info("filter points from Polarstern created")

# meteorological data
#open dataset
ds_ERA5 = xr.open_mfdataset(
    files_ERA5,
    combine="by_coords"
).reset_coords(["number", "step", "surface", "valid_time"], drop=True)
logging.info("ERA5 meteo data opened")

#filter
ds_ERA5_met = ds_ERA5.sel(
    time=times,
    latitude=lats,
    longitude=lons,
    method="nearest"
)[["rh_water", "rh_ice"]]
logging.info("ERA5 meteo data filtered by points")


## concatenate all datasets and built dataframe

# Meteo DataFrame
df_met = ds_ERA5_met.to_dataframe().reset_index()
df_met.to_csv(os.path.join(project_base, "ERA5_humidity_like_Polarstern.csv"), index=False)
logging.info("Meteo data saved")

logging.info(f"module finished")



