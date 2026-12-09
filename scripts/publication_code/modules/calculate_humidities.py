"""
This module calculates the specific humidity from the 2m dewpoint temperature from ERA5: 
https://www.ecmwf.int/sites/default/files/elibrary/2016/17117-part-iv-physical-processes.pdf#subsection.3.10.3
states that the dewpoint temperature is reported with respect to water surface, so we calculate the specific humidity as 
q_real = q(T_d, surface = water), together with saturation humidites and relative humidities with respect to water and ice surface.
The module can be run with calculate_humidities.slurm
"""

import sys
import re
import logging
import time
from pathlib import Path
from datetime import datetime
import gc

import cfgrib
import xarray as xr
import numpy as np

import src.functions as fn
import src.constants as cn


# ============================================================
# Logging
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


# ============================================================
# Target path
# ============================================================

targetpath = Path(
    "YOUR_DATA_PATH/" #change this path
    "ERA5_surface_meteorology/derived_properties/new_rh/"
)


# ============================================================
# Get input file from Slurm
# ============================================================

if len(sys.argv) != 2:
    logger.error("Expected exactly one input file as argument.")
    logger.error(f"Received arguments: {sys.argv}")
    sys.exit(1)

# This is already the complete path provided by Slurm
input_file = Path(sys.argv[1])

logger.info("====================================================")
logger.info("Starting humidity calculation")
logger.info("====================================================")
logger.info(f"Input file: {input_file}")
logger.info(f"Input file exists: {input_file.exists()}")

if not input_file.is_file():
    logger.error(f"Input file does not exist: {input_file}")
    sys.exit(1)

# ============================================================
# Construct output filenames
# ============================================================

logger.info("Constructing output filenames...")

today = datetime.now().strftime("%Y-%m-%d")

# Start from the filename without the .grib extension
input_stem = input_file.stem

# Insert "_calculated_humidities" after the year(s)
output_stem = re.sub(
    r"^(\d{4}(?:_\d{4})?)_(northern|southern)",
    rf"\1_calculated_humidities_\2",
    input_stem
)

# Replace the original date with today's date
output_stem = re.sub(
    r"_\d{4}-\d{2}-\d{2}$",
    f"_{today}",
    output_stem
)

# Full dataset
output_full = targetpath / f"{output_stem}.nc"

# Sea ice > 0
output_seaice_0 = targetpath / (
    f"{output_stem.replace('calculated_humidities', 'calculated_humidities_siconc0')}.nc"
)

# Sea ice > 15%
output_seaice_15 = targetpath / (
    f"{output_stem.replace('calculated_humidities', 'calculated_humidities_siconc15')}.nc"
)

logger.info(f"Full dataset will be saved to: {output_full}")
logger.info(f"Sea ice > 0 dataset will be saved to: {output_seaice_0}")
logger.info(f"Sea ice > 15% dataset will be saved to: {output_seaice_15}")


# ============================================================
# Create output directory
# ============================================================

targetpath.mkdir(parents=True, exist_ok=True)

logger.info(f"Output directory ready: {targetpath}")


# ============================================================
# Open GRIB file
# ============================================================

logger.info("Opening GRIB file...")

state, radiation = cfgrib.open_datasets(
    input_file,
    chunks="auto",
    backend_kwargs={"indexpath": ""}
)

# only select what is needed
state = state[["siconc", "sp", "t2m", "d2m"]]
del radiation
gc.collect()

logger.info("GRIB file opened successfully.")
logger.info(f"State variables: {list(state.data_vars)}")


# ============================================================
# Calculate specific humidities
# ============================================================

logger.info("Calculating saturation specific humidity over ice...")

q_sat_ice = fn.specific_humidity_from_T(
    T=state["t2m"],
    S=0,
    p=state["sp"],
    ice=True,
    SI=True
)

q_sat_ice.attrs = {
    "units": "kg/kg",
    "long_name": "specific saturation humidity over snow/ice",
    "description": (
        "calculated with fn.specific_humidity_from_T, "
        "S=0, ice=True, t2m and sp"
    )
}

logger.info("Finished calculating q_sat_ice.")


logger.info("Calculating saturation specific humidity over water...")

q_sat_water = fn.specific_humidity_from_T(
    T=state["t2m"],
    S=0,
    p=state["sp"],
    ice=False,
    SI=True
)

q_sat_water.attrs = {
    "units": "kg/kg",
    "long_name": "specific saturation humidity over water",
    "description": (
        "calculated with fn.specific_humidity_from_T, "
        "S=0, ice=False, t2m and sp"
    )
}

logger.info("Finished calculating q_sat_water.")


logger.info("Calculating actual specific humidity...")

q_real = fn.specific_humidity_from_T(
    T=state["d2m"],
    S=0,
    p=state["sp"],
    ice=False,
    SI=True
)

q_real.attrs = {
    "units": "kg/kg",
    "long_name": "specific humidity as in reality",
    "description": (
        "calculated with fn.specific_humidity_from_T, "
        "S=0, ice=False, d2m and sp"
    )
}

logger.info("Finished calculating q_real.")


# ============================================================
# Calculate relative humidities
# ============================================================

logger.info("Calculating relative humidity over ice...")

rh_ice = q_real / q_sat_ice

rh_ice.attrs = {
    "units": "none, multiply with 100 for %",
    "long_name": "relative humidity over snow/ice",
    "description": "calculated with q_real/q_sat_ice"
}

logger.info("Finished calculating rh_ice.")


logger.info("Calculating relative humidity over water...")

rh_water = q_real / q_sat_water

rh_water.attrs = {
    "units": "none, multiply with 100 for %",
    "long_name": "relative humidity over water",
    "description": "calculated with q_real/q_sat_water"
}

logger.info("Finished calculating rh_water.")


# ============================================================
# Construct dataset
# ============================================================

logger.info("Constructing output dataset...")

ds = xr.Dataset(
    {
        "q_real": q_real,
        "q_sat_ice": q_sat_ice,
        "q_sat_water": q_sat_water,
        "rh_ice": rh_ice,
        "rh_water": rh_water
    }
)

ds.attrs = {
    "description": "calculated humidities",
    "source": "ERA5"
}

del q_sat_ice
del q_sat_water
del q_real
del rh_ice
del rh_water
gc.collect()

logger.info("Output dataset constructed.")
logger.info(f"Variables in output dataset: {list(ds.data_vars)}")

# ====
# computing one dataset
# ====

logger.info("Computing humidity fields...")
t0 = time.time()

ds = ds.compute()

logger.info(
    f"Humidity fields computed in {time.time() - t0:.1f} seconds"
)

# ============================================================
# Save ds dataset
# ============================================================

logger.info("Saving full humidity dataset...")

ds.to_netcdf(output_full)

logger.info(f"Successfully saved: {output_full}")


# ============================================================
# Filter for sea ice > 0
# ============================================================

sea_ice_concentration = state["siconc"].compute()

logger.info("Filtering dataset for sea ice concentration > 0...")

ds_seaice_0 = ds.where(sea_ice_concentration > 0)

logger.info("Finished filtering for sea ice concentration > 0.")

logger.info("Saving sea ice > 0 humidity dataset...")

ds_seaice_0.to_netcdf(output_seaice_0)

logger.info(f"Successfully saved: {output_seaice_0}")

del ds_seaice_0
gc.collect()

# ============================================================
# Filter for sea ice > 0.15
# ============================================================

logger.info("Filtering dataset for sea ice concentration > 0.15...")

ds_seaice_15 = ds.where(sea_ice_concentration > 0.15)

logger.info("Finished filtering for sea ice concentration > 0.15.")

logger.info("Saving sea ice > 15% humidity dataset...")

ds_seaice_15.to_netcdf(output_seaice_15)

logger.info(f"Successfully saved: {output_seaice_15}")

del ds_seaice_15
gc.collect()

# ============================================================
# Finished
# ============================================================

logger.info("====================================================")
logger.info("Humidity calculation completed successfully.")
logger.info(f"Input: {input_file.name}")
logger.info(f"Output directory: {targetpath}")
logger.info("====================================================")









