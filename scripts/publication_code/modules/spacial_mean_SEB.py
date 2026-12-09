"""
This module calculates all-year averages for spatial visualisation
of the surface energy budget.

It uses a common surface temperature of 0°C and therefore a common
upward longwave radiation flux for all calculations.
"""

import pandas as pd
import datetime as dt
import numpy as np
import xarray as xr

import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
import matplotlib as mpl

from cartopy import crs
import cartopy.feature as cfeature
import cartopy.crs as ccrs

import math
from datetime import timedelta, datetime, date
import glob
from pathlib import Path
import os
from math import cos, radians

import logging

import src.constants as cn
import src.functions as fn
import src.balances as bl


# =============================================================================
# PATHS
# =============================================================================

base = 'YOUR_DATA_PATH' #change this path

radiationpath = base + '/ERA5_radiation'

spacialpath = (
    'YOUR_DATA_PATH' #change this path
    'ERA5_surface_meteorology/derived_properties/spacial'
)


# =============================================================================
# DATE
# =============================================================================

today = dt.date.today().isoformat()


# =============================================================================
# LOGGING
# =============================================================================

# Create output directory if it does not already exist
os.makedirs(spacialpath, exist_ok=True)

logfile = os.path.join(
    spacialpath,
    f"seb_yearmean_{today}.log"
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(logfile),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


logger.info("=" * 80)
logger.info("Starting surface energy budget yearly-mean calculation")
logger.info("=" * 80)

logger.info(f"Date: {today}")
logger.info(f"Base directory: {base}")
logger.info(f"Radiation directory: {radiationpath}")
logger.info(f"Output directory: {spacialpath}")
logger.info(f"Log file: {logfile}")

logger.info(
    "Using a common surface temperature of 0°C "
    "for upward longwave radiation"
)


# =============================================================================
# LOADING TURBULENT FLUXES
# =============================================================================

logger.info("-" * 80)
logger.info("Loading turbulent flux datasets")
logger.info("-" * 80)


north_flux_file = (
    f"{spacialpath}/"
    "1990-2024_turbulent_fluxes_siconc15_surface_0_t_offset_0.0_"
    "northern_hemisphere_summer_ch_2026-09-04.nc"
)

south_flux_file = (
    f"{spacialpath}/"
    "1990-2024_turbulent_fluxes_siconc15_surface_0_t_offset_0.0_"
    "southern_hemisphere_summer_ch_2026-09-04.nc"
)

south_25_flux_file = (
    f"{spacialpath}/"
    "1990-2024_turbulent_fluxes_siconc15_surface_0_t_offset_2.5_"
    "southern_hemisphere_summer_ch_2026-09-04.nc"
)


logger.info("Opening northern hemisphere turbulent fluxes:")
logger.info(f"  {north_flux_file}")

ds_north = xr.open_dataset(
    north_flux_file,
    chunks='auto'
)

logger.info("Northern hemisphere turbulent fluxes loaded successfully")


logger.info("Opening southern hemisphere turbulent fluxes:")
logger.info(f"  {south_flux_file}")

ds_south = xr.open_dataset(
    south_flux_file,
    chunks='auto'
)

logger.info("Southern hemisphere turbulent fluxes loaded successfully")


logger.info(
    "Opening southern hemisphere t_offset=2.5 "
    "turbulent fluxes:"
)
logger.info(f"  {south_25_flux_file}")

ds_south_25 = xr.open_dataset(
    south_25_flux_file,
    chunks='auto'
)

logger.info(
    "Southern hemisphere t_offset=2.5 turbulent "
    "fluxes loaded successfully"
)


logger.info(f"North dataset dimensions: {ds_north.dims}")
logger.info(f"South dataset dimensions: {ds_south.dims}")
logger.info(
    f"South t_offset=2.5 dataset dimensions: "
    f"{ds_south_25.dims}"
)


# =============================================================================
# LOADING RADIATION FLUXES
# =============================================================================

logger.info("-" * 80)
logger.info("Loading radiation flux datasets")
logger.info("-" * 80)


rad_north_pattern = (
    f"{radiationpath}/*_radiation_valid_time_"
    f"siconc15_month_mean_northern*.nc"
)

rad_south_pattern = (
    f"{radiationpath}/*_radiation_valid_time_"
    f"siconc15_month_mean_south*.nc"
)


logger.info("Opening northern radiation files:")
logger.info(f"  {rad_north_pattern}")

rad_north = xr.open_mfdataset(
    rad_north_pattern,
    combine="by_coords",
    chunks='auto'
)

logger.info("Northern radiation files loaded successfully")


logger.info("Opening southern radiation files:")
logger.info(f"  {rad_south_pattern}")

rad_south = xr.open_mfdataset(
    rad_south_pattern,
    combine="by_coords",
    chunks='auto'
)

logger.info("Southern radiation files loaded successfully")


# =============================================================================
# COMBINING RADIATIVE FLUXES
# =============================================================================

logger.info("-" * 80)
logger.info("Preparing radiative flux datasets")
logger.info("-" * 80)


# No separate ERA5 lw_out dataset is needed because
# upward longwave radiation is calculated from a common
# surface temperature of 0°C below.

rad_full_north = rad_north

logger.info(
    "Northern radiation dataset prepared"
)


rad_full_south = rad_south

logger.info(
    "Southern radiation dataset prepared"
)


# =============================================================================
# SELECT SOUTHERN HEMISPHERE SUMMER MONTHS
# =============================================================================

logger.info("-" * 80)
logger.info("Selecting southern hemisphere summer months")
logger.info("-" * 80)


logger.info(
    "Selecting January-February 1991-2024"
)

rad_Jan_Feb = rad_full_south.sel(
    month=slice(1, 2),
    year=slice(1991, 2024)
)


logger.info(
    "Selecting December 1990-2023"
)

rad_Dec = rad_full_south.sel(
    month=12,
    year=slice(1990, 2023)
)


# Shift December to the following year and assign month = 0
logger.info(
    "Shifting December data to the following year"
)

rad_Dec = rad_Dec.assign_coords(
    year=rad_Dec.year + 1,
    month=0
)


# Combine December + January + February
logger.info(
    "Combining December, January and February"
)

rad_allmonth = xr.concat(
    [
        rad_Dec,
        rad_Jan_Feb
    ],
    dim="month"
).sortby("month")


logger.info(
    "Southern hemisphere summer radiation "
    "dataset prepared"
)


# =============================================================================
# SELECT RADIATION VARIABLES
# =============================================================================

logger.info("-" * 80)
logger.info("Selecting radiation variables and statistics")
logger.info("-" * 80)


# IMPORTANT:
# lw_out is deliberately NOT selected here.
# It will instead be calculated once from a common
# surface temperature of 0°C.

rad_north_sel = (
    rad_full_north
    .sel(statistic='mean')
    [['ssrd', 'strd']]
)

rad_south_sel = (
    rad_allmonth
    .sel(statistic='mean')
    [['ssrd', 'strd']]
)


logger.info(
    "Selected northern radiation variables:"
)
logger.info("  ssrd")
logger.info("  strd")


logger.info(
    "Selected southern radiation variables:"
)
logger.info("  ssrd")
logger.info("  strd")


# =============================================================================
# CONVERT RADIATION FLUXES
# =============================================================================

logger.info("-" * 80)
logger.info("Converting radiation fluxes")
logger.info("-" * 80)


logger.info(
    f"Using snow albedo: {cn.albedo_snow}"
)

logger.info(
    f"Using snow emissivity: {cn.epsilon_snow}"
)

logger.info(
    f"Seconds per hour: {cn.sperh}"
)


# -------------------------------------------------------------------------
# Northern hemisphere
# -------------------------------------------------------------------------

logger.info(
    "Converting northern hemisphere shortwave "
    "and downward longwave radiation"
)

rad_north_sel['ssrd'] = (
    rad_north_sel['ssrd']
    / cn.sperh
    * (1 - cn.albedo_snow)
)

rad_north_sel['strd'] = (
    rad_north_sel['strd']
    / cn.sperh
    * cn.epsilon_snow
)


# -------------------------------------------------------------------------
# Southern hemisphere
# -------------------------------------------------------------------------

logger.info(
    "Converting southern hemisphere shortwave "
    "and downward longwave radiation"
)

rad_south_sel['ssrd'] = (
    rad_south_sel['ssrd']
    / cn.sperh
    * (1 - cn.albedo_snow)
)

rad_south_sel['strd'] = (
    rad_south_sel['strd']
    / cn.sperh
    * cn.epsilon_snow
)


logger.info(
    "Radiation flux conversion completed"
)


# =============================================================================
# COMMON UPWARD LONGWAVE RADIATION
# =============================================================================

logger.info("-" * 80)
logger.info("Calculating common upward longwave radiation")
logger.info("-" * 80)


# Surface temperature = 0°C
surface_temperature = 0

logger.info(
    f"Surface temperature used for lw_up: "
    f"{surface_temperature}°C"
)

logger.info(
    f"Surface emissivity used for lw_up: "
    f"{cn.epsilon_snow}"
)


# Calculate upward longwave radiation once.
# This same value is used for all three SEB calculations.
lw_up = fn.long_wave(
    surface_temperature,
    cn.epsilon_snow
)


logger.info(
    f"Common lw_up calculated: {lw_up}"
)


# =============================================================================
# CALCULATING SURFACE ENERGY BUDGET
# =============================================================================

logger.info("-" * 80)
logger.info("Calculating surface energy budget")
logger.info("-" * 80)


# -------------------------------------------------------------------------
# Northern hemisphere, t_offset = 0.0
# -------------------------------------------------------------------------

logger.info(
    "Calculating northern hemisphere SEB "
    "(t_offset=0.0)"
)

SEB_north = bl.heatbalance_no_transport(
    rad_north_sel['ssrd'],
    rad_north_sel['strd'],
    lw_up,
    ds_north['sshf'],
    ds_north['slhf']
)

logger.info(
    "Northern hemisphere SEB calculated successfully"
)


# -------------------------------------------------------------------------
# Southern hemisphere, t_offset = 0.0
# -------------------------------------------------------------------------

logger.info(
    "Calculating southern hemisphere SEB "
    "(t_offset=0.0)"
)

SEB_south = bl.heatbalance_no_transport(
    rad_south_sel['ssrd'],
    rad_south_sel['strd'],
    lw_up,
    ds_south['sshf'],
    ds_south['slhf']
)

logger.info(
    "Southern hemisphere SEB calculated successfully"
)


# -------------------------------------------------------------------------
# Southern hemisphere, t_offset = 2.5
# -------------------------------------------------------------------------

logger.info(
    "Calculating southern hemisphere SEB "
    "(t_offset=2.5)"
)

SEB_south_25 = bl.heatbalance_no_transport(
    rad_south_sel['ssrd'],
    rad_south_sel['strd'],
    lw_up,
    ds_south_25['sshf'],
    ds_south_25['slhf']
)

logger.info(
    "Southern hemisphere t_offset=2.5 SEB "
    "calculated successfully"
)


# =============================================================================
# CALCULATING YEARLY MEANS
# =============================================================================

logger.info("-" * 80)
logger.info("Calculating all-year means")
logger.info("-" * 80)


# -------------------------------------------------------------------------
# Southern hemisphere, t_offset = 0.0
# -------------------------------------------------------------------------

logger.info(
    "Calculating southern hemisphere yearly mean "
    "(t_offset=0.0)"
)

SEB_south_yearmean = (
    SEB_south
    .mean(
        dim="year",
        skipna=True
    )
    .squeeze()
    .drop_vars(
        [
            "statistic",
            "number",
            "surface",
            "step"
        ]
    )
    .compute()
)

logger.info(
    "Southern hemisphere yearly mean calculated"
)


# -------------------------------------------------------------------------
# Northern hemisphere, t_offset = 0.0
# -------------------------------------------------------------------------

logger.info(
    "Calculating northern hemisphere yearly mean "
    "(t_offset=0.0)"
)

SEB_north_yearmean = (
    SEB_north
    .mean(
        dim="year",
        skipna=True
    )
    .squeeze()
    .drop_vars(
        [
            "statistic",
            "number",
            "surface",
            "step"
        ]
    )
    .compute()
)

logger.info(
    "Northern hemisphere yearly mean calculated"
)


# -------------------------------------------------------------------------
# Southern hemisphere, t_offset = 2.5
# -------------------------------------------------------------------------

logger.info(
    "Calculating southern hemisphere yearly mean "
    "(t_offset=2.5)"
)

SEB_south_25_yearmean = (
    SEB_south_25
    .mean(
        dim="year",
        skipna=True
    )
    .squeeze()
    .drop_vars(
        [
            "statistic",
            "number",
            "surface",
            "step"
        ]
    )
    .compute()
)

logger.info(
    "Southern hemisphere t_offset=2.5 "
    "yearly mean calculated"
)


# =============================================================================
# OUTPUT FILENAMES
# =============================================================================

logger.info("-" * 80)
logger.info("Creating output filenames")
logger.info("-" * 80)


outname_south = (
    f"1990-2024_seb_mean_siconc15_surface_0_"
    f"t_offset_0.0_southern_hemisphere_summer_"
    f"ch_{today}.nc"
)

outname_north = (
    f"1990-2024_seb_mean_siconc15_surface_0_"
    f"t_offset_0.0_northern_hemisphere_summer_"
    f"ch_{today}.nc"
)

outname_south_25 = (
    f"1990-2024_seb_mean_siconc15_surface_0_"
    f"t_offset_2.5_southern_hemisphere_summer_"
    f"ch_{today}.nc"
)


outfile_south = os.path.join(
    spacialpath,
    outname_south
)

outfile_north = os.path.join(
    spacialpath,
    outname_north
)

outfile_south_25 = os.path.join(
    spacialpath,
    outname_south_25
)


logger.info(
    f"Southern output: {outfile_south}"
)

logger.info(
    f"Northern output: {outfile_north}"
)

logger.info(
    f"Southern t_offset=2.5 output: "
    f"{outfile_south_25}"
)


# =============================================================================
# SAVING NETCDF FILES
# =============================================================================

logger.info("-" * 80)
logger.info("Saving yearly mean SEB files")
logger.info("-" * 80)


# -------------------------------------------------------------------------
# Southern hemisphere, t_offset = 0.0
# -------------------------------------------------------------------------

logger.info(
    "Saving southern hemisphere SEB "
    "(t_offset=0.0)"
)

SEB_south_yearmean.to_netcdf(
    outfile_south
)

logger.info(
    f"Successfully saved: {outfile_south}"
)


# -------------------------------------------------------------------------
# Northern hemisphere, t_offset = 0.0
# -------------------------------------------------------------------------

logger.info(
    "Saving northern hemisphere SEB "
    "(t_offset=0.0)"
)

SEB_north_yearmean.to_netcdf(
    outfile_north
)

logger.info(
    f"Successfully saved: {outfile_north}"
)


# -------------------------------------------------------------------------
# Southern hemisphere, t_offset = 2.5
# -------------------------------------------------------------------------

logger.info(
    "Saving southern hemisphere SEB "
    "(t_offset=2.5)"
)

SEB_south_25_yearmean.to_netcdf(
    outfile_south_25
)

logger.info(
    f"Successfully saved: {outfile_south_25}"
)


# =============================================================================
# CHECK THAT FILES EXIST
# =============================================================================

logger.info("-" * 80)
logger.info("Checking output files")
logger.info("-" * 80)


for outfile in [
    outfile_south,
    outfile_north,
    outfile_south_25
]:

    if os.path.exists(outfile):

        filesize_mb = (
            os.path.getsize(outfile)
            / (1024 ** 2)
        )

        logger.info(
            f"Output exists: {outfile} "
            f"({filesize_mb:.2f} MB)"
        )

    else:

        logger.error(
            f"Output file was NOT found: {outfile}"
        )


# =============================================================================
# FINISHED
# =============================================================================

logger.info("=" * 80)
logger.info(
    "SEB yearly-mean calculation completed successfully"
)
logger.info("=" * 80)









