"""
This module calculates the longwave emission from the skin temperature hourly,
saves it, performs averaging over months, then bins into 2° latitude bands,
and saves all outputs.

Outputs:
1) hourly lw_out:
   {year}_calculated_lw_out_{sic}_{hem}_summer_ch_{date}.nc

2) monthly moments (statistic dimension):
   {year}_calculated_lw_out_{sic}_month_mean_{hem}_summer_ch_{date}.nc

3) monthly + latband moments:
   {year}_calculated_lw_out_{sic}_month_latband_mean_{hem}_summer_ch_{date}.nc
"""

import xarray as xr
import os
import logging
from pathlib import Path
from datetime import datetime
import numpy as np
import src.constants as cn

logging.basicConfig(level=logging.INFO)

today = datetime.today().strftime("%Y-%m-%d")

# -------------------------
# Parameters + SLURM
# -------------------------
years = [
    '1990_1991', '1992_1993', '1994_1995', '1996_1997', '1998_1999',
    '2000_2001', '2002_2003', '2004_2005', '2006_2007', '2008_2009',
    '2010_2011', '2012_2013', '2014_2015', '2016_2017', '2018_2019',
    '2020_2021', '2022_2023', '2024'
]

task_id = int(os.getenv("SLURM_ARRAY_TASK_ID", "-1"))
if task_id < 0:
    raise ValueError("SLURM_ARRAY_TASK_ID was not set!")
if task_id >= len(years):
    raise IndexError(f"SLURM_ARRAY_TASK_ID={task_id} but only {len(years)} years available")

hem = os.getenv("HEM", "northern_hemisphere")
sic = os.getenv("SIC", "siconc15")

year = years[task_id]

logging.info(f"SLURM task {task_id} processing year={year}, hem={hem}, sic={sic}")

datapath = Path("YOUR_DATA_PATH/ERA5_surface_meteorology/derived_properties") #change this path

# -------------------------
# Find input file
# -------------------------
pattern = f"{year}_meteo_filtered_{sic}_{hem}_summer_ch_*.nc"
matches = sorted(datapath.glob(pattern))

logging.info(f"Searching: {datapath / pattern}")
logging.info(f"Matches found: {len(matches)}")

if len(matches) == 0:
    raise FileNotFoundError(f"No file matched pattern: {datapath / pattern}")
if len(matches) > 1:
    raise RuntimeError(
        f"Pattern matched {len(matches)} files, expected 1.\n"
        f"Matches:\n" + "\n".join(str(m) for m in matches)
    )

file_to_open = matches[0]
logging.info(f"Opening file: {file_to_open}")

ds = xr.open_dataset(file_to_open)
logging.info("Opened dataset successfully")

# -------------------------
# Compute hourly lw_out
# -------------------------
lw_out = (cn.epsilon_snow * cn.sigma * ds["skt"]**4).rename("lw_out")

lw_out.attrs["long_name"] = "Surface longwave emission (outgoing)"
lw_out.attrs["units"] = "W m-2"
lw_out.attrs["description"] = "epsilon_snow * sigma * skt^4"

lw_ds = lw_out.to_dataset()

# Save hourly file
lw_file = datapath / f"{year}_calculated_lw_out_{sic}_{hem}_summer_ch_{today}.nc"
logging.info(f"Saving hourly lw_out: {lw_file}")

encoding_hourly = {"lw_out": {"zlib": True, "complevel": 4, "dtype": "float32"}}
lw_ds.to_netcdf(lw_file, encoding=encoding_hourly)

logging.info("Hourly lw_out written")

# -------------------------
# Monthly statistics (statistic dimension)
# -------------------------
logging.info("Computing monthly statistics from lw_out")

monthly_groups = lw_out.groupby(["time.year", "time.month"])

monthly_sum = monthly_groups.sum(dim="time", skipna=True)
monthly_count = monthly_groups.count(dim="time")
monthly2_sum = (lw_out**2).groupby(["time.year", "time.month"]).sum(dim="time", skipna=True)

monthly_mean = monthly_sum / monthly_count
monthly_std = monthly_groups.std(dim="time", skipna=True, ddof=0)

# Expand into statistic dimension
ex_monthly_sum = monthly_sum.expand_dims(statistic=["sum_x_i"])
ex_monthly2_sum = monthly2_sum.expand_dims(statistic=["sum_x_i2"])
ex_monthly_count = monthly_count.expand_dims(statistic=["count_i"])
ex_monthly_mean = monthly_mean.expand_dims(statistic=["mean"])
ex_monthly_std = monthly_std.expand_dims(statistic=["std"])

# Concatenate -> DataArray(statistic, year, month, lat, lon)
lw_monthly = xr.concat(
    [ex_monthly_sum, ex_monthly2_sum, ex_monthly_count, ex_monthly_mean, ex_monthly_std],
    dim="statistic"
)

# Convert to Dataset with variable name lw_out
ds_monthly = lw_monthly.to_dataset(name="lw_out")

# Metadata
ds_monthly["statistic"].attrs["long_name"] = "statistical properties as monthly grouped"
ds_monthly["statistic"].attrs["description"] = "monthly sum, squared sum, count, mean, std (ddof=0)"
ds_monthly["lw_out"].attrs.update(lw_out.attrs)
ds_monthly["lw_out"].attrs["note"] = "monthly statistics computed over time dimension"

# Save monthly file
monthly_file = datapath / (
    f"{year}_calculated_lw_out_{sic}_month_mean_{hem}_summer_ch_{today}.nc"
)

logging.info(f"Saving monthly file: {monthly_file}")

encoding_monthly = {"lw_out": {"zlib": True, "complevel": 4, "dtype": "float32"}}
ds_monthly.to_netcdf(monthly_file, encoding=encoding_monthly)

logging.info("Monthly file written")

# -------------------------
# Latitude banding after monthly averaging
# -------------------------
logging.info("Computing longitude sum + latitude bins")

# Only raw moments (mean/std can be recomputed after binning)
ds_stat = ds_monthly.sel(statistic=["sum_x_i", "sum_x_i2", "count_i"])

# Sum along longitude
ds_lon = ds_stat.sum(dim="longitude", skipna=True)
logging.info("Summed along longitude")

# Latitude bins
if hem == "northern_hemisphere":
    lat_bins = np.arange(60, 90 + 2, 2)
elif hem == "southern_hemisphere":
    lat_bins = np.arange(-90, -60 + 2, 2)
else:
    raise ValueError(f"Invalid hemisphere: {hem}")

lat_labels = lat_bins[:-1] + 1  # bin centers

# Bin + sum
ds_lon_lat = ds_lon.groupby_bins(
    "latitude",
    lat_bins,
    labels=lat_labels
).sum(skipna=True)

logging.info("Binned and summed into 2° latitude bands")

# Recompute mean/std from moments
S = ds_lon_lat.sel(statistic="sum_x_i")
Q = ds_lon_lat.sel(statistic="sum_x_i2")
N = ds_lon_lat.sel(statistic="count_i")

mean = S / N
var = Q / N - mean**2
std = np.sqrt(var.clip(min=0))

ex_mean = mean.expand_dims(statistic=["mean"])
ex_std = std.expand_dims(statistic=["std"])

ds_latband = xr.concat([ds_lon_lat, ex_mean, ex_std], dim="statistic")

# Save latband file
latband_file = datapath / (
    f"{year}_calculated_lw_out_{sic}_month_latband_mean_{hem}_summer_ch_{today}.nc"
)

logging.info(f"Saving latband file: {latband_file}")

encoding_latband = {"lw_out": {"zlib": True, "complevel": 4, "dtype": "float32"}}
ds_latband.to_netcdf(latband_file, encoding=encoding_latband)

logging.info("Latband file written")

# -------------------------
# Cleanup
# -------------------------
ds.close()
logging.info("Done.")





