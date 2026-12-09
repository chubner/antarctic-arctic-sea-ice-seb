""" 
This module loads specified datasets as xarrays
from a dictionary that contains latitude band averages.

It performs a data aggregation of all years, saves the yearly data to nc files with the months shifted to 0,1,2 per year and a combination of northern and southern hemisphere. Now, for the southern hemisphere, the December of the previous year always goes together with the next year as month number 0 of the next year. For the northern hemisphere, month number 6 (June) is shifted to zero, July (7) to 1 and August (8) to 2

The previous files contained monthly latitude band means of meteorological variables over sea ice aerea with sea ice concentration > 15.
"""

import xarray as xr
import os
import sys
from datetime import datetime
import re
from pathlib import Path
import numpy as np
import shutil

import src.constants as cn
import src.functions as fn
import src.balances as bl
import src.plotting as pl

import logging
logging.basicConfig(level=logging.INFO)

#sea ice concentration passed from SLURM
sic = os.getenv("SIC", "siconc15")
logging.info("setting sic parameter")

current_date = datetime.now().strftime("%Y-%m-%d")

#load all files together
# load all latitude-band humidity files together
years = [
    '1990_1991', '1992_1993', '1994_1995', '1996_1997',
    '1998_1999', '2000_2001', '2002_2003', '2004_2005',
    '2006_2007', '2008_2009', '2010_2011', '2012_2013',
    '2014_2015', '2016_2017', '2018_2019', '2020_2021',
    '2022_2023', '2024'
]

base_dir = Path(
    "YOUR_DATA_PATH" #change this path
    "ERA5_surface_meteorology/derived_properties/means"
)

files_north = []
files_south = []

for year in years:

    pattern_north = (
        f"{year}_calculated_humidities_{sic}_"
        f"month_latband_mean_northern_hemisphere_summer_ch_*.nc"
    )

    pattern_south = (
        f"{year}_calculated_humidities_{sic}_"
        f"month_latband_mean_southern_hemisphere_summer_ch_*.nc"
    )

    north_matches = sorted(base_dir.glob(pattern_north))
    south_matches = sorted(base_dir.glob(pattern_south))

    if len(north_matches) != 1:
        raise RuntimeError(
            f"Expected exactly one northern file for {year}, "
            f"but found {len(north_matches)}:\n"
            + "\n".join(str(f) for f in north_matches)
        )

    if len(south_matches) != 1:
        raise RuntimeError(
            f"Expected exactly one southern file for {year}, "
            f"but found {len(south_matches)}:\n"
            + "\n".join(str(f) for f in south_matches)
        )

    files_north.append(str(north_matches[0]))
    files_south.append(str(south_matches[0]))

logging.info(f"Found {len(files_north)} northern files")
logging.info(f"Found {len(files_south)} southern files")

ds_north = xr.open_mfdataset(files_north, combine="by_coords")
ds_south = xr.open_mfdataset(files_south, combine="by_coords")

logging.info(f"All latitude-band humidity files loaded for {sic}")

### align coordinates for swapping
# southern hemisphere
ds_south_Jan_Feb = ds_south.sel(month = slice(1,2), year = slice(1991, 2024))
ds_south_Dec = ds_south.sel(month = 12, year = slice(1990,2023))
ds_south_Dec = ds_south_Dec.assign_coords(year=ds_south_Dec.year + 1, month=0) #shift to next year as 0 month
ds_south_DJF = xr.concat([ds_south_Dec, ds_south_Jan_Feb],dim="month").sortby("month")
ds_south_DJF = ds_south_DJF.assign_coords(latitude_bins=-ds_south_DJF.latitude_bins).sortby("latitude_bins")
logging.info(f"generated southern hemisphere dataset")

#northern hemisphere
ds_north_JJA = ds_north.sel(month = slice(6,8), year = slice(1991, 2024)) #month selection not necessary
ds_north_JJA = ds_north_JJA.assign_coords(month = ds_north_JJA.month -6).sortby(["month", "latitude_bins"]) #now June is 0, July is 1 and August 2
logging.info(f"generated northern hemisphere dataset")

### save to yearly individual files
# expand dimension
ds_south_DJF = ds_south_DJF.expand_dims(hemisphere=['S'])
ds_north_JJA = ds_north_JJA.expand_dims(hemisphere=['N'])

# Merge northern and southern hemispheres
ds_merged = xr.concat([ds_north_JJA, ds_south_DJF], dim='hemisphere')

# Output directory
out_dir = Path("YOUR_DATA_PATH/ERA5_surface_meteorology/derived_properties/merged") #change this path
out_dir.mkdir(parents=True, exist_ok=True)

# Loop over years
for yr in ds_merged.year.values:
    
    # Construct filename according to convention
    out_file = out_dir / f"{int(yr)}_merged_humidity_month_latband_summer_ch_{current_date}.nc"

    # Skip if the file already exists
    if out_file.exists():
        logging.info(f"File already exists for year {int(yr)}, skipping: {out_file}")
        continue

    logging.info(f"Processing year {int(yr)}...")
    
    # Select data for this year but keep the year dimension
    ds_year = ds_merged.sel(year=yr)
    
    # Ensure year dimension is still present
    ds_year = ds_year.expand_dims("year")  # keeps year dimension
    
    # Save to NetCDF
    ds_year.to_netcdf(out_file)
    
    logging.info(f"Saved year {int(yr)} to {out_file}")





