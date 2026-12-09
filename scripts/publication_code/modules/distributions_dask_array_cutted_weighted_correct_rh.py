"""
This file calculates the distributions of selected parameters (surface and air temperature, wind speed, relative humidity, sea ice concentration and pressure) cutted for the 62-78° latitudes over sea ice of a certain concentration, more precisely speeking, it calculates given percentiles [1, 5, 10, 25, 50, 75, 90, 95, 99] of the distribution and saves it to the distributions folder in scratch.
It calculates given percentiles of the distribution using dask for memory efficiency.
It can be run with distributions_dask_array_correct_rh.slurm
"""

import os
import re
import xarray as xr
import numpy as np
from pathlib import Path
from datetime import datetime
import logging
import dask
import dask.array as da
from xhistogram.xarray import histogram

dask.config.set(scheduler="threads")
logging.basicConfig(level=logging.INFO)

# --- SLURM array index ---
task_id = int(os.getenv("SLURM_ARRAY_TASK_ID", 0))

vars_all = ["sp", "skt", "t2m", "siconc", "wind10","rh_ice", "rh_water"]

try:
    varname = vars_all[task_id]
except IndexError:
    raise ValueError(f"Invalid SLURM_ARRAY_TASK_ID={task_id}")

logging.info(f"Processing variable: {varname}")

# --- Read SLURM-passed parameters ---
hemisphere = os.getenv("HEMISPHERE")
siconc = os.getenv("SICONC")

if hemisphere not in {"northern", "southern"}:
    raise ValueError("HEMISPHERE must be 'northern' or 'southern'")

if siconc not in {"0", "15"}:
    raise ValueError("SICONC must be '0' or '15'")

logging.info(f"Loading files for {hemisphere=} {siconc=}")

# --- Base directory ---
base_dir_rh = Path(
    "YOUR_DATA_PATH" #change this path
    "ERA5_surface_meteorology/derived_properties/new_rh/"
)

base_dir_met = Path(
    "YOUR_DATA_PATH/ERA5_meteo/" #change this path
)

# --- Glob pattern ---
pattern_rh = (
    f"*calculated_humidities_siconc{siconc}_"
    f"{hemisphere}_hemisphere_summer_ch_*.nc"
)
pattern_met = (
    f"*meteo_filtered_siconc{siconc}_"
    f"{hemisphere}_hemisphere_summer_ch_*.nc"
)

if 'rh' in varname:
    files = sorted(base_dir_rh.glob(pattern_rh))
else:
    files = sorted(base_dir_met.glob(pattern_met))

if not files:
    raise FileNotFoundError(f"No files found for pattern: {pattern}")

logging.info(f"Found {len(files)} files")

# --- Optional: sort by start year explicitly ---
year_re = re.compile(r"(\d{4})_(\d{4})")

def start_year(path: Path) -> int:
    m = year_re.search(path.name)
    return int(m.group(1)) if m else 0

files = sorted(files, key=start_year)

# --- Load datasets lazily with dask ---
datasets = [xr.open_dataset(f,chunks={"time": 24, "latitude": 60, "longitude": 60})[[varname]]for f in files]
ds = xr.concat(datasets, dim="time", coords="minimal", compat="override")

logging.info("Datasets successfully loaded and concatenated with dask")

# --- Hemisphere-specific time filtering ---
if hemisphere == "northern":
    logging.info("Removing all data from year 1990 (Northern Hemisphere)")
    ds = ds.sel(time=~(ds["time"].dt.year == 1990))

elif hemisphere == "southern":
    logging.info("Removing Jan–Feb 1990 and Dec 2024 (Southern Hemisphere)")
    time = ds["time"]
    mask_remove = (
        ((time.dt.year == 1990) & (time.dt.month.isin([1, 2]))) |
        ((time.dt.year == 2024) & (time.dt.month == 12))
    )
    ds = ds.sel(time=~mask_remove)

#--- Cutting the latitudes: only filtering 63°-77° ---

if hemisphere == "northern":
    ds = ds.sel(latitude=slice(78, 62)) #bins at 63° and 77° are bin centers of 2° bins

elif hemisphere == "southern":
    ds = ds.sel(latitude=slice(-62, -78))


# --- percentiles ---
percentiles = [1, 5, 10, 25, 50, 75, 90, 95, 99]

# --- Reduce over all dimensions except variable itself ---
#reduce_dims = [d for d in ds.dims if d in ["time", "latitude", "longitude"]]

#logging.info(f"Calculating percentiles over dimensions: {reduce_dims}")

# --- weighted percentiles calculation with histogram (global, memory-safe) ---
logging.info("Calculating area-weighted percentiles using dask + weighted histogram")

da_var = ds[varname]

# weights = cos(lat), broadcast to data shape
lat = ds["latitude"]
weights_lat = np.cos(np.deg2rad(lat))

weights = xr.DataArray(
    weights_lat,
    dims=["latitude"],
    coords={"latitude": lat},
).broadcast_like(da_var)

# Compute min/max safely (small scalars)
vmin = da_var.min().compute().item()
vmax = da_var.max().compute().item()

nbins = 6000  # good default for tails like 1% and 99%
bins = np.linspace(vmin, vmax, nbins + 1)

# Weighted histogram over ALL values
hist = histogram(
    da_var,
    bins=[bins],
    weights=weights,
    dim=["time", "latitude", "longitude"],
)

# Build weighted CDF
cdf = hist.cumsum(dim=f"{varname}_bin")
cdf = cdf / cdf.isel({f"{varname}_bin": -1})

# Bin centers
bin_centers = 0.5 * (bins[:-1] + bins[1:])

# Convert percentiles to fractions
qs = np.array(percentiles) / 100.0

# Compute small 1D CDF array (safe!)
cdf_vals = cdf.compute().values

pct_values = np.interp(qs, cdf_vals, bin_centers)

ds_pct = xr.Dataset(
    {varname: (["percentile"], pct_values)},
    coords={"percentile": percentiles},
)

logging.info("Percentiles calculated")

# --- Add metadata ---
ds_pct.attrs["description"] = (
    f"Percentiles of surface meteorological variables over sea ice "
    f"(siconc ≥ {siconc}%), {hemisphere} hemisphere"
)
ds_pct.attrs["percentiles"] = ", ".join(map(str, percentiles))
ds_pct.attrs["hemisphere"] = hemisphere
ds_pct.attrs["siconc_threshold"] = siconc
ds_pct.attrs["created_on"] = datetime.now().strftime("%Y-%m-%d")

# --- Output directory ---
out_dir = Path("YOUR_DATA_PATH/ERA5_surface_meteorology/derived_properties/distributions_new_rh/weighted_cutted") #change this path
out_dir.mkdir(parents=True, exist_ok=True)

# --- Output filename ---
year_range = "1991-2024"
current_date = datetime.now().strftime("%Y-%m-%d")

out_name = (
    f"{year_range}_weighted_cutted_percentiles_{varname}_"
    f"siconc{siconc}_{hemisphere}_"
    f"summer_ch_{current_date}.nc"
)

out_path = out_dir / out_name

logging.info(f"Writing percentiles to {out_path}")

ds_pct.to_netcdf(out_path)

ds.close()
ds_pct.close()




