""" 
This module loads specified datasets as xarrays from the relative humidities.

It groups the data into years and months and averages over the period of one month within each year at each longitude x latitude grid cell separately.
As statistics, the mean and the standard deviation are calculated, as well as the sum of all entries, of all squared entries and the count within each month, such that the calculation of statistics can be persued for additional processing of the files.

The previous files contained humidity variables over sea ice aerea with sea ice concentration > 15 and the output files contain now the monthly means, which is why they are named no longer with the key 'meteo_filtered_siconc15' but with 'meteo_filtered_siconc15_month_mean'.

This file has been adapted for the use of slurm arrays.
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
hem = os.getenv("HEM", "northern_hemisphere")
sic = os.getenv("SIC", "siconc15")

logging.info("Setting parameters")

years = [
    '1990_1991', '1992_1993', '1994_1995', '1996_1997',
    '1998_1999', '2000_2001', '2002_2003', '2004_2005',
    '2006_2007', '2008_2009', '2010_2011', '2012_2013',
    '2014_2015', '2016_2017', '2018_2019', '2020_2021',
    '2022_2023', '2024'
]

task_id = int(os.getenv("SLURM_ARRAY_TASK_ID", 0))
year = years[task_id]

logging.info(
    f"SLURM task {task_id}: "
    f"year={year}, hemisphere={hem}, sea ice concentration={sic}"
)

out_dir = Path("YOUR_DATA_PATH/ERA5_surface_meteorology/derived_properties/means") #change this path
# ------------------------------------------------------------------
# Find the matching humidity dataset
# ------------------------------------------------------------------

base_dir_rh = Path(
    "YOUR_DATA_PATH" #change this path
    "ERA5_surface_meteorology/derived_properties/new_rh"
)

pattern = (
    f"{year}_calculated_humidities_{sic}_{hem}_"
    f"summer_ch_*.nc"
)

files = sorted(base_dir_rh.glob(pattern))

if not files:
    raise FileNotFoundError(
        f"No humidity file found for:\n"
        f"  year={year}\n"
        f"  hemisphere={hem}\n"
        f"  sic={sic}\n"
        f"  pattern={pattern}"
    )

if len(files) > 1:
    raise RuntimeError(
        f"Expected exactly one humidity file, but found {len(files)}:\n"
        + "\n".join(str(f) for f in files)
    )

file = files[0]

logging.info(f"Using humidity file: {file.name}")

ds = xr.open_dataset(file)
logging.info("Opened file")

# group by months
monthly_groups = ds.groupby(["time.year","time.month"])
logging.info("Grouped by month")

# compute sums and counts
monthly_sum = monthly_groups.sum(dim="time", skipna=True)      # Σ(x_i)
monthly_count = monthly_groups.count(dim="time")               # N

# compute sum of squares
ds_sq = ds ** 2
monthly2_sum = ds_sq.groupby(["time.year","time.month"]).sum(dim="time", skipna=True)

logging.info("Computed sum, squared sum and count")

# compute statistics
monthly_mean = monthly_sum / monthly_count
monthly_std = monthly_groups.std(dim = "time", skipna = True, ddof = 0)

logging.info("Computed statistics")

#expand dimensions
ex_monthly_sum = monthly_sum.expand_dims(statistic = ["sum_x_i"])
ex_monthly2_sum = monthly2_sum.expand_dims(statistic = ["sum_x_i2"])
ex_monthly_count = monthly_count.expand_dims(statistic = ["count_i"])
ex_monthly_mean = monthly_mean.expand_dims(statistic = ["mean"])
ex_monthly_std = monthly_std.expand_dims(statistic = ["std"])

logging.info("dimensions_expanded")

#concatenate to one dataset

ds_out = xr.concat([ex_monthly_sum, ex_monthly2_sum, ex_monthly_count, ex_monthly_mean, ex_monthly_std], dim = "statistic")
ds_out["statistic"].attrs["long_name"] = "statistical properties as monthly grouped"
ds_out["statistic"].attrs["description"] = "monthly mean, standard deviation (ddof = 0) and underlying properties"

logging.info("concatenation successful")

for var in ds_out.data_vars:
    if var in ds:
        ds_out[var].attrs.update(ds[var].attrs)
    ds_out[var].attrs["note"] = "monthly statistic computed over valid_time"

logging.info("updated attributes")

# create output directory if it does not exist 
out_dir.mkdir(parents=True, exist_ok=True) 

# create output filename based on the input filename 
current_date = datetime.now().strftime("%Y-%m-%d") 
new_file = re.sub( r'_\d{4}-\d{2}-\d{2}\.nc$', f'_{current_date}.nc', file.name ) 
outname = re.sub( r'(siconc\d+)', r'\1_month_mean', new_file ) 

# full output path 
outpath = out_dir / outname 
ds_out.to_netcdf(outpath) 
logging.info(f"Written {outpath}")

ds.close()
logging.info(f"closed files")
    