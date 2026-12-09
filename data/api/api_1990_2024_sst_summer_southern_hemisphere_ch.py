import cdsapi

dataset = "reanalysis-era5-single-levels"
start_year = 1990
end_year = 2024
years = [f"{y}" for y in range(start_year, end_year + 1)]

basic_request = {
    "product_type": ["reanalysis"],
    "variable": [
        "sea_surface_temperature",
        "surface_thermal_radiation_downward_clear_sky"
    ],
    "month": ["01", "02", "12"],
    "day": [
        "01", "02", "03",
        "04", "05", "06",
        "07", "08", "09",
        "10", "11", "12",
        "13", "14", "15",
        "16", "17", "18",
        "19", "20", "21",
        "22", "23", "24",
        "25", "26", "27",
        "28", "29", "30",
        "31"
    ],
    "time": [
        "00:00", "01:00", "02:00",
        "03:00", "04:00", "05:00",
        "06:00", "07:00", "08:00",
        "09:00", "10:00", "11:00",
        "12:00", "13:00", "14:00",
        "15:00", "16:00", "17:00",
        "18:00", "19:00", "20:00",
        "21:00", "22:00", "23:00"
    ],
    "data_format": "grib",
    "download_format": "unarchived",
    "area": [-60, -180, -90, 180]
}

client = cdsapi.Client()
# Loop through every 2 years
for i in range(0, len(years), 2):
    year_block = years[i:i+2]
    
    # Skip incomplete block (e.g., if odd number of years)
    if len(year_block) < 2:
        continue
    
    # Create request with the specific years
    request = basic_request.copy()
    request["year"] = year_block

    # Create target filename using the year range
    target = f"{year_block[0]}_{year_block[1]}_southern_hemisphere_sst_summer_ch_2025-10-20.grib"

    # Perform the download
    print(f"Downloading data for years {year_block} to {target}...")
    client.retrieve(dataset, request, target)
    print(f"Finished downloading: {target}\n")

