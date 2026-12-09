"""
This module calculates turbulent fluxes separately for each month and hemisphere on every grid point
It can be run with the slurm script spacial_mean_calculation.slurm
"""

import xarray as xr
import os
import sys
from datetime import datetime
import re
from pathlib import Path
import numpy as np
import shutil
from itertools import product

import src.constants as cn
import src.functions as fn
import src.balances as bl

import logging
logging.basicConfig(level=logging.INFO)


# --- Read SLURM-passed parameters ---
hemisphere = os.getenv("HEMISPHERE")
if hemisphere not in {"northern", "southern"}:
    raise ValueError("HEMISPHERE must be 'northern' or 'southern'")
temperature_change = float(os.getenv("TCHANGE",0))
surface = os.getenv("SURFACE")

logging.info(f"selected hemisphere: {hemisphere}")

base = 'YOUR_DATA_PATH' #change this path
meteopath = Path(base) / 'ERA5_meteo'

humiditypath = Path("YOUR_DATA_PATH/ERA5_surface_meteorology/derived_properties/means") #change this path

# --- Glob pattern ---
meteopattern = (
    f"*_meteo_filtered_siconc15_month_mean_{hemisphere}_hemisphere_*.nc"
)
humiditypattern = (f"*_calculated_humidities_siconc15_month_mean_{hemisphere}_hemisphere_*.nc")

meteofiles = sorted(meteopath.glob(meteopattern))
humidityfiles = sorted(humiditypath.glob(humiditypattern))
ds_meteo = xr.open_mfdataset(meteofiles, combine="by_coords", chunks="auto").sel(statistic = 'mean')
logging.info('meteo files loaded')
ds_humid = xr.open_mfdataset(humidityfiles, combine="by_coords", chunks="auto").sel(statistic = 'mean')
logging.info('humidity files loaded')

if hemisphere == 'southern':
    ds_meteo_Jan_Feb = ds_meteo.sel(month = slice(1,2), year = slice(1991, 2024))
    ds_meteo_Dec = ds_meteo.sel(month = 12, year = slice(1990,2023))
    ds_meteo_Dec = ds_meteo_Dec.assign_coords(year=ds_meteo_Dec.year + 1, month=0) #shift to next year as 0 month
    ds_meteo_months = xr.concat([ds_meteo_Dec, ds_meteo_Jan_Feb],dim="month").sortby("month")
    ds_humid_Jan_Feb = ds_humid.sel(month = slice(1,2), year = slice(1991, 2024))
    ds_humid_Dec = ds_humid.sel(month = 12, year = slice(1990,2023))
    ds_humid_Dec = ds_humid_Dec.assign_coords(year=ds_humid_Dec.year + 1, month=0) #shift to next year as 0 month
    ds_humid_months = xr.concat([ds_humid_Dec, ds_humid_Jan_Feb],dim="month").sortby("month")
    logging.info(f"generated southern hemisphere dataset")

elif hemisphere == 'northern':
    ds_meteo_months = ds_meteo.copy()
    ds_humid_months = ds_humid.copy()
    logging.info(f"generated northern hemisphere dataset")

else:
    logging.info(f"no valid hemisphere")

logging.info(f"calculate turbulent fluxes")
# --- Select variables ---
if surface == 'skt':
    T_s = ds_meteo_months["skt"]
    logging.info("surface skt")
else:
    T_s = cn.T_0 #273.15K
    logging.info("surface 0°C")
T_a = ds_meteo_months["t2m"] + temperature_change
p = ds_meteo_months["sp"]
u = ds_meteo_months["wind10"]
rh  = ds_humid_months["rh_ice"]
logging.info("variables selected")

# --- Thermodynamics ---
q_a = fn.specific_humidity_from_T(T = T_a, S = 0, p = p, ice = True, SI = True)*rh
q_s = fn.specific_humidity_from_T(T = T_s, S = 0, p = p, ice = True, SI = True)
T_v_a = fn.virtual_temperature(T_a, q_a, SI=True)
T_v_s = fn.virtual_temperature(T_s, q_s, SI=True)

c_p_da = fn.c_pa(T_a, SI=True)
c_p_ma = fn.c_p_ma_Andreas(q_a, c_p_da)

L_sub = fn.L_sub(T_s, SI=True)

logging.info("thermodynamics calculated")

u_stable = u.where(T_v_a >= T_v_s)
u_unstable = u.where(T_v_a < T_v_s)

s_unstable = fn.u_eff_r_unstable(u_unstable, T_v_a, T_v_s)
s_stable = fn.u_eff_r_stable(u_stable)

wind10_corr = s_stable.combine_first(s_unstable)

logging.info("wind stability correction calculated")

# --- Stability correction ---
stability = fn.stability_correction_all_conditions(
    T_a, T_s, u,
    q_s, q_a,
    r_T=2, r_u=10,
    z_T=cn.z_T, z_0=cn.z_0,
    C_DN=cn.C_DN10_calc,
    momentum=False,
    S=0, ice=True,
    p=p, g=cn.g,
    Pr_0=1, SI=True,
)

C_E = cn.C_TN210_calc * stability
rho_a = fn.rho_air_Andreas(T_a, p, q_a, T_v_a, SI=True)

logging.info("stability correction and density calculated")
    
# --- Fluxes ---
slhf = (
    fn.trans_lat(wind10_corr, rho_a, L_sub, C_E)
    * (q_s - q_a)
)

sshf = (
    fn.trans_conv(wind10_corr, rho_a, c_p_ma, C_E)
    * (T_s - T_a)
)

logging.info("turbulent fluxes calculated")

## --- cerate output file ---
current_date = datetime.now().strftime("%Y-%m-%d")
ds_out = xr.Dataset(
    {
        "slhf": slhf,
        "sshf": sshf,
    }
)

ds_out.attrs["description"] = "Grid-cell_wise turbulent fluxes over sea ice"
ds_out.attrs["created_on"] = current_date
ds_out.attrs["temperature offset"] = str(temperature_change)
ds_out.attrs["surface temperature"] = surface
ds_out.attrs["source"] = "ERA5 surface meteorology"

logging.info("outputfile created")

out_dir = Path(
    "YOUR_DATA_PATH/ERA5_surface_meteorology/derived_properties/spacial"
)
out_dir.mkdir(parents=True, exist_ok=True)

# Replace product name and date
out_name = f"1990-2024_turbulent_fluxes_siconc15_surface_{surface}_t_offset_{temperature_change}_{hemisphere}_hemisphere_summer_ch_{current_date}.nc"

out_path = out_dir / out_name

logging.info(f"Writing results to: {out_path}")

ds_out.to_netcdf(out_path, compute = True)


