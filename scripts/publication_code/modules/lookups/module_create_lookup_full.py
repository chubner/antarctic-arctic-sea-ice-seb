
"""
Identify and match original ERA5 meteorological GRIB files with their
corresponding NetCDF files containing calculated relative humidity over
ice, air density, and wind properties.

The module searches the ERA5 surface meteorology directory and its
'derived_properties' subdirectory for files corresponding to a specific
year or year range and hemisphere (Northern or Southern Hemisphere summer).

Original GRIB files and calculated NetCDF files are matched based on
their year/year range and hemisphere, extracted from their filenames
using a regular expression.

File selection:
    - Original files:
        All GRIB files in the main meteorology directory, excluding
        index files ending in '.idx'.

    - Calculated files:
        NetCDF files in the 'derived_properties' directory containing
        '_calculated_' in their filename.
        The filename must follow the expected naming convention:
            <year>_calculated_rh_ice_rho_wind_<hemisphere>_summer_ch

The resulting lookup dictionary stores the paths to both the original
and calculated files, using (year/year_range, hemisphere) as keys.

Each entry can contain:
    - original: Original ERA5 GRIB file.
    - calculated: NetCDF file containing the calculated meteorological
      properties.

Finally, the module checks for corresponding file pairs and reports:
    - Matched original and calculated files.
    - Calculated files without a corresponding original GRIB file.
    - Original GRIB files without a corresponding calculated NetCDF file.

Configuration:
    meteo_path (str):
        Path to the directory containing the original ERA5 surface
        meteorological data. Must be adjusted to the local data location.

    subfolder (str):
        Subdirectory containing the derived NetCDF files.

Output:
    lookup (dict):
        Dictionary containing the matched file paths, structured as:
        {
            (year/year_range, hemisphere): {
                "original": Path,
                "calculated": Path
            }
        }

Notes:
    Filename matching is case-insensitive for the hemisphere identifier.
    Only files matching the expected naming convention are considered.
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
