"""
this module creates a lookup of files for each year, hemisphere-wise. The lookup contains the paths for original grib files and the derived properties with the meteorological parameters rh_ice_rho_wind, such that both files can be accessed by the knowledge of hemisphere, year and whether it is calculated or the original file.

Caution: After adding more files with the sam pattern in the nc files or more grib files, the lookup might not be up to date anymore, such that the keys need to be specified of exclusions must be made.
"""

import xarray as xr
from pathlib import Path
import re

meteo_path = 'YOUR_DATA_PATH/ERA5_surface_meteorology/' #change this path
subfolder = 'derived_properties/'
fullpath = meteo_path + subfolder

calc_dir = Path(fullpath)
orig_dir = Path(meteo_path)

# Regex for year or year_range + optional "calculated_" + hemisphere
pattern = re.compile(
    r"(\d{4}(?:_\d{4})?)_(?:calculated_rh_ice_rho_wind_)?(northern_hemisphere|southern_hemisphere)_summer_ch",
    re.IGNORECASE
)

# List files
calc_files = sorted(calc_dir.glob("*.nc"))
orig_files = sorted(f for f in orig_dir.glob("*.grib") if not f.name.endswith(".idx"))

# ---------- BUILD LOOKUP THAT STORES BOTH FILES ----------

lookup = {}   # key = (year_range, hemisphere)

# Add original GRIBs
for f in orig_files:
    m = pattern.search(f.name)
    if m:
        key = (m.group(1), m.group(2).lower())
        if key not in lookup:
            lookup[key] = {}
        lookup[key]["original"] = f

# Add calculated NetCDFs
for f in calc_files:

    # must contain exactly "calculated_"
    if "_calculated_" not in f.name:
        continue

    # match pattern
    m = pattern.search(f.name)
    if not m:
        continue

    key = (m.group(1), m.group(2).lower())

    if key not in lookup:
        lookup[key] = {}

    lookup[key]["calculated"] = f

# ---------- CHECK MATCHES ----------

for key, entry in lookup.items():
    year, hemi = key
    calc_file = entry.get("calculated")
    orig_file = entry.get("original")

    if calc_file and orig_file:
        print(f"MATCHED {key}:")
        print(f"   CALCULATED = {calc_file.name}")
        print(f"   ORIGINAL   = {orig_file.name}")
    elif calc_file and not orig_file:
        print(f"Missing original for: {calc_file.name}")
    elif orig_file and not calc_file:
        print(f"Missing calculated for: {orig_file.name}")
