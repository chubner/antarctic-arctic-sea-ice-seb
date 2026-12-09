"""
this module creates a lookup of files for each year, hemisphere-wise. The lookup contains the paths for original grib files and the rearranged radiation files with flattened time dimension. Also the sea-ice-filtered data is available.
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

pattern_radiation = re.compile(
    r"(\d{4}(?:_\d{4})?)_"                  # year or year_year
    r"radiation_valid_time_"               # fixed part
    r"(?:siconc(\d+)_)?"
    r"(northern_hemisphere|southern_hemisphere)_summer_ch",
    re.IGNORECASE
)

pattern_month = re.compile(
    r"(\d{4}(?:_\d{4})?)_"                  # year or year_year
    r"radiation_valid_time_"               # fixed part
    r"(?:siconc(\d+)_)?"
    r"month_mean_"
    r"(northern_hemisphere|southern_hemisphere)_summer_ch",
    re.IGNORECASE
)

pattern_lat = re.compile(
    r"(\d{4}(?:_\d{4})?)_"                  # year or year_year
    r"radiation_valid_time_"               # fixed part
    r"(?:siconc(\d+)_)?"
    r"month_latband_mean_"
    r"(northern_hemisphere|southern_hemisphere)_summer_ch",
    re.IGNORECASE
)

# -----------------------------
# GET FILE LISTS
# -----------------------------
orig_files = sorted(f for f in orig_dir.glob("*.grib") if not f.name.endswith(".idx"))
radiation_files = sorted(calc_dir.glob("*.nc"))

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

# ----- Radiation FILES -----
for f in radiation_files:
    m = pattern_radiation.search(f.name)
    if not m:
        continue

    year = m.group(1)
    siconc_val = m.group(2)  # None, "0", "15", ...
    hemi = m.group(3).lower()

    key = (year, hemi)
    lookup.setdefault(key, {})

    if siconc_val is None:
        lookup[key]["radiation"] = f
    else:
        lookup[key][f"siconc{siconc_val}"] = f

for f in radiation_files:
    m = pattern_month.search(f.name)
    if not m:
        continue

    year = m.group(1)
    siconc_val = m.group(2)  # None, "0", "15", ...
    hemi = m.group(3).lower()

    key = (year, hemi)
    lookup.setdefault(key, {})

    if siconc_val is None:
        lookup[key]["radiation"] = f
    else:
        lookup[key][f"siconc{siconc_val}_month"] = f

for f in radiation_files:
    m = pattern_lat.search(f.name)
    if not m:
        continue

    year = m.group(1)
    siconc_val = m.group(2)  # None, "0", "15", ...
    hemi = m.group(3).lower()

    key = (year, hemi)
    lookup.setdefault(key, {})

    if siconc_val is None:
        lookup[key]["radiation"] = f
    else:
        lookup[key][f"siconc{siconc_val}_month_latband"] = f
# -----------------------------
# CHECK RESULTS
# -----------------------------
for key, entry in lookup.items():
    print(f"\n=== {key} ===")
    for k, v in entry.items():
        print(f"{k:20s}: {v.name}")

