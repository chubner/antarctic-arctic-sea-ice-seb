"This module calculates the specific humidity from temperature and dew point temperature. It is an old version as it uses ice=true for the calculation of the specific humitdiy from the dew point temperature, which has been changed in a newer version, taking into account that the ERA5 dew point temperature is defined with respect to liquid water."
import xarray as xr
import cfgrib
from datetime import datetime
import re
from pathlib import Path
import src.functions as fn

import logging
logging.basicConfig(level=logging.INFO)
logging.info("Starting data path organisation")

# data folder to work in
meteo_path = 'YOUR_DATA_PATH/ERA5_surface_meteorology/' #data lies here #change this path
subfolder = 'derived_properties/' #save calculated data here

current_date = datetime.now().strftime("%Y-%m-%d")

def nc_filename(filename, date, ext = '.nc'):
    """
    Create a new filename by:
      - Detecting and keeping all initial year parts (e.g. '2022_2023')
      - Inserting '_calculated_'
      - Replacing the final date (YYYY-MM-DD) with the given date
      - Keeping the file extension (.grib, .nc, etc.)
    """
    path = Path(filename)
    name = path.stem      # filename without extension
    if ext == None:
        ext = path.suffix     # file extension (e.g. '.grib')
    # Find all year-like parts at the beginning (4 digits)
    parts = name.split("_")
    # Count how many initial parts look like years
    year_parts = []
    rest_parts = []
    for p in parts:
        if re.fullmatch(r"\d{4}", p) and not rest_parts:
            year_parts.append(p)
        else:
            rest_parts.append(p)
    # Reconstruct name with "_calculated_"
    base_name = "_".join(year_parts)
    rest_name = "_".join(rest_parts)
    # Replace the last date (after last '_') with the new date
    rest_name_no_old_date = "_".join(rest_name.rsplit("_", 1)[:-1])
    new_name = f"{base_name}_calculated_{rest_name_no_old_date}_{date}{ext}"
    return new_name

### here the script starts
data_dir = Path(meteo_path)

for file_path in sorted(data_dir.glob("*.grib")):
    logging.info(f"Processing {file_path.name}...")
    # Stop if the filename starts with "2020_2021"
    """
    if file_path.name.startswith("2020_2021"):
        print("Reached 2020_2021 — stopping loop.")
        break
    """
    # Extract the first year from the filename
    fname = file_path.stem
    try:
        start_year = int(fname.split("_")[0])
    except ValueError:
        logging.warning(f"Skipping file with unexpected name format: {fname}")
        continue
    """
    if start_year < 2018:
        logging.info(f"Skipping file {fname} (before 2000_2001).")
        continue
    else: 
        filename = file_path.name
    """
    """
    if file_path.name.startswith("2020_2021_southern"):
        print("Reached 2016_2017_southern")
        filename = file_path.name
    else:
        continue
    """
    if str(file_path.name) == '2024_northern_hemisphere_summer_ch_2025-10-27.grib':#'2020_2021_northern_hemisphere_summer_ch_2025-10-29.grib'
        filename = file_path.name
    else:
        continue
        
    # actual file is now filename
    #filename = '2022_2023_southern_hemisphere_summer_ch_2025-10-20.grib'
    # construct new filename and path to save final file
    nc_new_filename = nc_filename(filename, current_date)
    save_to_path = meteo_path + subfolder + str(nc_new_filename)

    logging.info("Starting calculation")
    ## open dataset
    state, radiation =cfgrib.open_datasets(meteo_path+filename)
    #calculate specific humidities
    q_sat = fn.specific_humidity_from_T(T = state['t2m'], S = 0, p = state['sp'], ice = True, SI = True)
    q_sat.attrs = {
        "units": "kg/kg",
        "long_name": "specific saturation humidity over snow/ice",
        "description": "calculated with fn.specific_humidity_from_T, S=0, ice=0, t2m and sp"
    }
    q_real = fn.specific_humidity_from_T(T = state['d2m'], S = 0, p = state['sp'], ice = True, SI = True)
    q_real.attrs = {
        "units": "kg/kg",
        "long_name": "specific humidity over snow/ice",
        "description": "calculated with fn.specific_humidity_from_T, S=0, ice=0, d2m and sp"
    }
    #construct dataset from arrays
    ds = xr.Dataset(
        {
            "q_sat_ice": q_sat,
            "q_real_ice": q_real
        }
    )
    ds.attrs = {
        "description":"calculated meteorological variables",
        "source":"ERA5"
    }

    # save file
    ds.to_netcdf(save_to_path)
    logging.info(f"Dataset saved to {save_to_path}")

