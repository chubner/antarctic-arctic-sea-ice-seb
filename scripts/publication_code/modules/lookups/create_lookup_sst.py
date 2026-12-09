"""
This module creates a lookup of files for each year, hemisphere-wise. 
The lookup contains:
- Original ERA5 GRIB files
- Meteo filtered NetCDF files (siconc 0 or 15)
- SST summer GRIB files
- Non-SST summer GRIB files

Lookup keys: (year, hemisphere)
Lookup values include:
  "original"         → original GRIB file
  "meteo_siconc0"    → filtered nc file (siconc 0)
  "meteo_siconc15"   → filtered nc file (siconc 15)
  "sst"              → SST summer GRIB file
  "calculated_tice"  → the tice files with sst and tice
  "tice_siconc0"     → filtered tice file (siconc 0)
  "tice_siconc0_month_mean"     → filtered tice file (siconc 0) as monthly means

Caution: If new files are added manually, the lookup must be refreshed.
"""

import re
from pathlib import Path

# -----------------------------
# PATH SETUP
# -----------------------------
meteo_path = 'YOUR_DATA_PATH/ERA5_surface_meteorology/' #change this path
subfolder = 'derived_properties/'
fullpath = meteo_path + subfolder

calc_dir = Path(fullpath)
orig_dir = Path(meteo_path)

# -----------------------------
# REGEX PATTERNS
# -----------------------------

# Original GRIB files (unchanged)
pattern_original = re.compile(
    r"(\d{4}(?:_\d{4})?)_(northern_hemisphere|southern_hemisphere)_summer_ch",
    re.IGNORECASE
)

# Meteo filtered NetCDF files
pattern_meteo = re.compile(
    r"(\d{4}(?:_\d{4})?)_meteo_filtered_siconc(0|15)_month_latband_mean_(northern_hemisphere|southern_hemisphere)_summer_ch",
    re.IGNORECASE
)

# SST summer GRIB files
pattern_sst = re.compile(
    r"(\d{4}(?:_\d{4})?)_"
    r"(northern_hemisphere|southern_hemisphere)_"
    r"sst_summer_ch_\d{4}-\d{2}-\d{2}\.grib$",
    re.IGNORECASE
)

# tice file
pattern_tice = re.compile(
    r"(\d{4}(?:_\d{4})?)_calculated_tice_(northern_hemisphere|southern_hemisphere)_summer_ch",
    re.IGNORECASE
)

pattern_tice_0 = re.compile(
    r"(\d{4}(?:_\d{4})?)_calculated_tice_filtered_siconc(0|15)_(northern_hemisphere|southern_hemisphere)_summer_ch",
    re.IGNORECASE
)

pattern_tice_0_month = re.compile(
    r"(\d{4}(?:_\d{4})?)_calculated_tice_filtered_siconc(0|15)_month_mean_(northern_hemisphere|southern_hemisphere)_summer_ch",
    re.IGNORECASE
)

# -----------------------------
# GET FILE LISTS
# -----------------------------
orig_files = sorted(f for f in orig_dir.glob("*.grib") if not f.name.endswith(".idx"))
meteo_files = sorted(calc_dir.glob("*.nc"))
summer_sst_files = orig_files   # same directory; filter separately below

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
    m_tice = pattern_tice.search(f.name)
    m_tice_0 = pattern_tice_0.search(f.name)
    m_tice_0_month = pattern_tice_0_month.search(f.name)
    
    #if not m:
        #continue
    if m:
        year = m.group(1)
        siconc_val = m.group(2)
        hemi = m.group(3).lower()

        key = (year, hemi)
        lookup.setdefault(key, {})

        if siconc_val == "0":
            lookup[key]["meteo_siconc0"] = f
        elif siconc_val == "15":
            lookup[key]["meteo_siconc15"] = f
    elif m_tice_0_month:
        year = m_tice_0_month.group(1)
        siconc = m_tice_0_month.group(2)
        hemi = m_tice_0_month.group(3).lower()
        key = (year, hemi)
        lookup.setdefault(key, {})
        if siconc == "0":
            lookup[key]["tice_siconc0_month"] = f
        elif siconc == "15":
            lookup[key]["tice_siconc15_month"] = f
    elif m_tice_0:
        year = m_tice_0.group(1)
        siconc = m_tice_0.group(2)
        hemi = m_tice_0.group(3).lower()
        key = (year, hemi)
        lookup.setdefault(key, {})
        if siconc == "0":
            lookup[key]["tice_siconc0"] = f
        elif siconc == "15":
            lookup[key]["tice_siconc15"] = f
    elif m_tice:
        key = (m_tice.group(1), m_tice.group(2).lower())
        lookup.setdefault(key, {})
        lookup[key]["calculated_tice"] = f
    
    else:
        continue 
            

# ----- SST SUMMER GRIB FILES -----
for f in summer_sst_files:

    # SST first
    m_sst = pattern_sst.search(f.name)
    if m_sst:
        year, hemi = m_sst.group(1), m_sst.group(2).lower()
        key = (year, hemi)
        lookup.setdefault(key, {})
        lookup[key]["sst"] = f
        continue


# -----------------------------
# PRINT RESULTS
# -----------------------------
for key, entry in lookup.items():
    print(f"\n=== {key} ===")
    for k, v in entry.items():
        print(f"{k:20s}: {v.name}")
