"""
this module creates a lookup of files for each year, hemisphere-wise. The lookup contains the paths for original grib files and the calculated properties with the meteorological parameters filtered over sea ice concentrations of 0 or 15 and with latitudeband monthly means, such that both files can be accessed by the knowledge of hemisphere, year and whether it is calculated or the original file plus the respective sea ice concentration filter.

Caution: After adding more files with the sam pattern in the nc files or more grib files, the lookup might not be up to date anymore, such that the keys need to be specified of exclusions must be made.
"""
import re
from pathlib import Path

meteo_path = 'YOUR_DATA_PATH/ERA5_surface_meteorology/' #change this path
subfolder = 'derived_properties/'
fullpath = meteo_path + subfolder

calc_dir = Path(fullpath)
orig_dir = Path(meteo_path)

# -----------------------------
# REGEX PATTERNS
# -----------------------------

# Original GRIB files (example: 1990_1991_northern_hemisphere_summer_ch.grib)
pattern_original = re.compile(
    r"(\d{4}(?:_\d{4})?)_(northern_hemisphere|southern_hemisphere)_summer_ch",
    re.IGNORECASE
)

# Meteo filtered files with siconc threshold
# Example:
#   1990_1991_meteo_filtered_siconc0_northern_hemisphere_summer_ch_2025-11-19.nc
#   1990_1991_meteo_filtered_siconc15_southern_hemisphere_summer_ch_2025-11-19.nc
pattern_meteo = re.compile(
    r"(\d{4}(?:_\d{4})?)_meteo_filtered_siconc(0|15)_month_latband_mean_(northern_hemisphere|southern_hemisphere)_summer_ch",
    re.IGNORECASE
)

# -----------------------------
# GET FILE LISTS
# -----------------------------
orig_files = sorted(f for f in orig_dir.glob("*.grib") if not f.name.endswith(".idx"))
meteo_files = sorted(calc_dir.glob("*.nc"))

# -----------------------------
# BUILD LOOKUP
# -----------------------------
lookup = {}

# ----- ORIGINAL GRIB FILES -----
for f in orig_files:
    m = pattern_original.search(f.name)
    if m:
        key = (m.group(1), m.group(2).lower())
        lookup.setdefault(key, {})
        lookup[key]["original"] = f

# ----- METEO FILTERED FILES -----
for f in meteo_files:
    m = pattern_meteo.search(f.name)
    if not m:
        continue

    year = m.group(1)
    siconc_val = m.group(2)  # "0" or "15"
    hemi = m.group(3).lower()

    key = (year, hemi)
    lookup.setdefault(key, {})

    if siconc_val == "0":
        lookup[key]["meteo_siconc0"] = f
    elif siconc_val == "15":
        lookup[key]["meteo_siconc15"] = f

# -----------------------------
# CHECK RESULTS
# -----------------------------
for key, entry in lookup.items():
    print(f"\n=== {key} ===")
    for k, v in entry.items():
        print(f"{k:20s}: {v.name}")

