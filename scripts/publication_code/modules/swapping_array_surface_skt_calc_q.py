""" 
This module loads specified datasets as xarrays.

It performs swapping calculations and thus calculates diverse turbulent fluxes, depending on the choice which parameter should be exchanged between the poles. It also corrects for the fact that the specific humidity is calculated using a pressure.

The previous files contained monthly latitude band means of meteorological variables over sea ice aerea with sea ice concentration > 15 and the output files contain the turbulent fluxes.

In this file, the surface temperature was set to the ERA5 skin temperature.

This file has been adapted for the use of slurm arrays.
It can be run with swapping_try_easy.slurm.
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
import src.plotting as pl

import logging
logging.basicConfig(level=logging.INFO)

task_id = int(os.getenv("SLURM_ARRAY_TASK_ID", "-1"))
if task_id < 0:
    raise ValueError("SLURM_ARRAY_TASK_ID was not set!")
logging.info("task ID set")

current_date = datetime.now().strftime("%Y-%m-%d")

years = list(range(1991,2025,1))
if task_id >= len(years):
    raise IndexError("SLURM_ARRAY_TASK_ID out of range")
year = years[task_id]
logging.info(f"SLURM task {task_id} processing year: {year}")

base_dir = Path(
    "YOUR_DATA_PATH/ERA5_calculations/merged" #change this path
)
humid_dir = Path(
    "YOUR_DATA_PATH/ERA5_surface_meteorology/derived_properties/merged" #change this path
)

matches = list(base_dir.glob(f"{year}_merged_meteo_month_latband_summer_ch_*.nc"))
if len(matches) != 1:
    raise RuntimeError(f"Expected 1 file for {year}, found {len(matches)}")
filepath = matches[0]
ds = xr.open_dataset(filepath)

logging.info(f"loading file {filepath}")

matches_hum = list(humid_dir.glob(f"{year}_merged_humidity_month_latband_summer_ch_*.nc"))
if len(matches_hum) != 1:
    raise RuntimeError(f"Expected 1 file for {year}, found {len(matches_hum)}")
filepath_hum = matches_hum[0]
ds_hum = xr.open_dataset(filepath_hum)

logging.info(f"loading file {filepath_hum}")

### now, the fluxes can be calculated

ds_mean = ds.sel(statistic="mean") #swapping the means
ds_hum_mean = ds_hum.sel(statistic="mean") #swapping the means
keys = ['N', 'S'] #N,S
results_slhf = []
results_sshf = []

for air, wind, surf, relhum, press in product(keys, repeat=5):

    # --- Select hemispheres explicitly (drop=True) ---
    T_a = ds_mean["t2m"].sel(hemisphere=air, drop=True)
    T_s = ds_mean["skt"].sel(hemisphere=surf, drop=True)

    u = ds_mean["wind10"].sel(hemisphere=wind, drop=True)
    p = ds_mean["sp"].sel(hemisphere=press, drop=True)
    rh  = ds_hum_mean["rh_ice"].sel(hemisphere=relhum, drop=True)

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

    # --- Stability-dependent wind correction ---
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
    
    # --- Label experiment dimensions ---
    labeled_slhf = slhf.expand_dims(
        air=[air], wind=[wind], surf=[surf],
        relhum=[relhum], press=[press]
    )

    labeled_sshf = sshf.expand_dims(
        air=[air], wind=[wind], surf=[surf],
        relhum=[relhum], press=[press]
    )

    results_slhf.append(labeled_slhf)
    results_sshf.append(labeled_sshf)

    logging.info(f"finished air {air}, wind {wind}, surf {surf}, relhum {relhum}, press {press}")

# --- Combine all experiments ---
slhf_iter = xr.combine_by_coords(results_slhf)
sshf_iter = xr.combine_by_coords(results_sshf)

### create output file

ds_out = xr.Dataset(
    {
        "slhf": slhf_iter,
        "sshf": sshf_iter,
    }
)

ds_out.attrs["description"] = "Pole-swapping turbulent flux experiments"
ds_out.attrs["created_on"] = current_date
ds_out.attrs["source"] = "ERA5 surface meteorology"

# saving output

out_dir = Path(
    "YOUR_DATA_PATH/" #change this path
    "ERA5_surface_meteorology/derived_properties/swapping/correct_q_surface_skt"
)
out_dir.mkdir(parents=True, exist_ok=True)

# Replace product name and date
out_name = re.sub(
    r"merged_meteo_(.*)_\d{4}-\d{2}-\d{2}\.nc",
    rf"swapping_turbulent_fluxes_surfskt_\1_{current_date}.nc",
    filepath.name,
)

out_path = out_dir / out_name

logging.info(f"Writing swapping results to: {out_path}")

ds_out.to_netcdf(out_path)

ds.close()
ds_hum.close()
ds_out.close()

logging.info("All datasets closed")




