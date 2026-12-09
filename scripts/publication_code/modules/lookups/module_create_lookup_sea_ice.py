
"""
Identify and organize original ERA5 meteorological GRIB files and
corresponding meteorologically filtered NetCDF files.

The module searches the ERA5 surface meteorology directory and its
'derived_properties' subdirectory for files corresponding to a specific
year or year range and hemisphere (Northern or Southern Hemisphere summer).

Original GRIB files are matched with meteorologically filtered NetCDF
files based on their year/year range and hemisphere, extracted from
their filenames using regular expressions.

File selection:
    - Original files:
        All GRIB files in the main meteorology directory, excluding
        index files ending in '.idx'.

    - Meteorologically filtered files:
        All NetCDF files in the 'derived_properties' directory matching
        the expected filename convention:
            <year>_meteo_filtered_siconc<threshold>_<hemisphere>_summer_ch

        Only files with sea ice concentration (siconc) thresholds of
        0 and 15 are considered.

The resulting lookup dictionary stores the paths to the original and
filtered files, using (year/year_range, hemisphere) as keys.

Each entry can contain:
    - original: Original ERA5 GRIB file.
    - meteo_siconc0: Meteorologically filtered NetCDF file with
      a sea ice concentration threshold of 0.
    - meteo_siconc15: Meteorologically filtered NetCDF file with
      a sea ice concentration threshold of 15.

Finally, the module prints the available files for each year/year-range
and hemisphere combination. This also makes it possible to identify
missing file combinations.

Configuration:
    meteo_path (str):
        Path to the directory containing the original ERA5 surface
        meteorological data. Must be adjusted to the local data location.

    subfolder (str):
        Subdirectory containing the meteorologically filtered NetCDF files.

Output:
    lookup (dict):
        Dictionary containing the available file paths, structured as:
        {
            (year/year_range, hemisphere): {
                "original": Path,
                "meteo_siconc0": Path,
                "meteo_siconc15": Path
            }
        }

Notes:
    Filename matching is case-insensitive for the hemisphere identifier.
    Only files matching the specified naming conventions and siconc
    thresholds are included.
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
    r"(\d{4}(?:_\d{4})?)_meteo_filtered_siconc(0|15)_(northern_hemisphere|southern_hemisphere)_summer_ch",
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

