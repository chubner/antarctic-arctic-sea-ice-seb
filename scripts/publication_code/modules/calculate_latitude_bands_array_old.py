""" 
This module loads specified datasets as xarrays (currently from a year list the entries 1:10 and the northern hemsiphere) 
from a lookup list created in the module create_lookup_sea_ice_month_mean.

It bins the data into two degree latitude bands and averages within 1 band, so over 2° latitudes and all longitudes.
As statsitics, the mean and the standard deviation are calculated, as well as the sum of all entries, of all squared entries and the count within each band, such that the calculation of statistics can be persued for additional processing of the files.

The previous files contained monthly means of meteorological variables over sea ice aerea with sea ice concentration > 15 and the output files contain now the latitude band means, which ies why they are named no longer with the key 'meteo_filtered_siconc15_month_mean' but with 'meteo_filtered_siconc15_month_latband_mean'.

This file has been adapted for the use of slurm arrays.
can be run with the slurm_monthly_mean_array.slurm script
"""

import xarray as xr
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
from create_lookup_sea_ice_month_mean import lookup
years = ['1990_1991', '1992_1993', '1994_1995', '1996_1997', '1998_1999', '2000_2001', '2002_2003', '2004_2005', '2006_2007', '2008_2009', '2010_2011', '2012_2013', '2014_2015', '2016_2017', '2018_2019', '2020_2021', '2022_2023', '2024']
year = years[task_id]
logging.info(f"SLURM task {task_id} processing year: {year} hemisphere: {hem} sea ice concentration {sic}")

siconc_key = 'meteo_'+ sic
meteo_file_sic = str(lookup[year, hem][siconc_key])
logging.info(f"Processing {meteo_file_sic}...")

ds = xr.open_dataset(meteo_file_sic)
logging.info("Opened file")

#select relevant variables
ds_stat = ds.sel(statistic=["sum_x_i", "sum_x_i2", "count_i"])
ds.close()
logging.info(f"closed original file")

# average along longitude
ds_lon = ds_stat.sum(dim = "longitude", skipna = True)
logging.info("calculated sums along longitude")

#bin into 2° latitude bands
#create bins depending on hemisphere
if hem == 'northern_hemisphere':
    lat_bins = np.arange(60,90+2,2)
elif hem == 'southern_hemisphere':
    lat_bins = np.arange(-90,-60+2,2)
else:
    logging.info('invalid hemisphere')
lat_labels = lat_bins[:-1]+1 # bin center
ds_lon_lat = ds_lon.groupby_bins('latitude', lat_bins, labels = lat_labels).sum(skipna = True)
logging.info('binned and summed in 2° latitudes')

#calculate statistics
S  = ds_lon_lat.sel(statistic="sum_x_i")
Q  = ds_lon_lat.sel(statistic="sum_x_i2")
N  = ds_lon_lat.sel(statistic="count_i")

mean = S / N
var  = Q / N - mean**2
std  = np.sqrt(var.clip(min=0))
logging.info('computed statistics')

#expand dimension
ex_mean = mean.expand_dims(statistic=["mean"])
ex_std  = std.expand_dims(statistic=["std"])

#merge to dataset
ds_final = xr.concat([ds_lon_lat, ex_mean, ex_std], dim = 'statistic')
logging.info('merged dataset')

logging.info("concatenation successful")

#create output file
new_file = re.sub(r'_\d{4}-\d{2}-\d{2}\.nc$', f'_{current_date}.nc', meteo_file_sic)
outname = re.sub(r'month_mean', 'month_latband_mean', new_file)

ds_final.to_netcdf(outname)
logging.info(f"Written {outname}")
    