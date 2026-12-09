"""
this module selects the downloaded Polarstern 3hourly observations according to years, area and sea ice and writes the result to text files and the final dataset to a csv file.
It can be run with slurm_polarstern_calculations.slurm
"""

import pandas as pd
import datetime as dt
import numpy as np

import seaborn as sns
import math
from datetime import timedelta, datetime, date
import glob
import os
from math import cos, radians

import src.pangaea_download as pado
import src.polarstern_handling as poha

import logging
logging.basicConfig(level=logging.INFO)

logging.info("setting data paths")

project_base = 'YOUR_DATA_PATH/POLARSTERN' #change this path

#Pangaea query term:"Meteorological observations during POLARSTERN cruise"
observ_file_path = os.path.join(os.path.normpath(project_base), 'pangaea_data_observations_Meteorology_POLARSTERN/')

# select files that contain information about sea ice
file_list_obs = glob.glob(os.path.join(observ_file_path, 'Pangaea_dataset_*.tab'))
selected_obs = []
required_cols = ['zi [code]', 'ci [code]']
for file in file_list_obs:
    df = pd.read_csv(file, sep="\t", nrows=0,encoding="utf-8")
    cols = [c.lower() for c in df.columns]
    if all(col in cols for col in required_cols):
                selected_obs.append(file)

# Path where you want to save the file
selected_obs_path = os.path.join(observ_file_path,"files_with_sea_ice_info.txt")

# Make sure the folder exists
os.makedirs(os.path.dirname(selected_obs_path), exist_ok=True)

# Write the list to the text file
with open(selected_obs_path, "w") as f:
    for file_path in selected_obs:
        f.write(f"{file_path}\n")

logging.info(f"Selected files written to: {selected_obs_path}")

# read into dataframe
df_all_observation=poha.read_all_query_csv(observ_file_path, selected_obs, limit = None, mode = 'head')
df_all_observation=poha.throw_out_columns(df_all_observation)

logging.info("selected files read into dataframe")

# filter for summer months and polar regions
df_obs_datetime = df_all_observation[
    (df_all_observation["date"] >= dt.date(1990, 12, 1)) &
    (df_all_observation["date"] <= dt.date(2024, 8, 31))
]
# Extract month and latitude masks
southern_mask = (
    (df_obs_datetime["latitude"] <= -60) &
    (df_obs_datetime["datetime"].dt.month.isin([1, 2, 12]))
)

northern_mask = (
    (df_obs_datetime["latitude"] >= 60) &
    (df_obs_datetime["datetime"].dt.month.isin([6, 7, 8]))
)

# Combine both masks with OR
df_obs_polar_seasonal = df_obs_datetime[southern_mask | northern_mask]

logging.info("dataframe filtered for summer in polar regions")

# filter for sea ice
zici_filter = df_obs_polar_seasonal[(df_obs_polar_seasonal['zi [code]'].fillna(0) >=1) & (df_obs_polar_seasonal['ci [code]'].fillna(0)>=2)].copy()

logging.info("filtered for sea ice")

#extract tracks for sea ice area
PS_tracks = zici_filter['event'].unique()

logging.info("tracks of sea ice data extracted")

#write tracks to file
ps_tracks_path = os.path.join(project_base, "filtered_PS_tracks.txt")

with open(ps_tracks_path, "w") as f:
    for track in PS_tracks:
        f.write(f"{track}\n")

logging.info(f"PS tracks written to: {ps_tracks_path}")

#save the filter dataset
zici_filter_path = os.path.join(project_base, "zici_filter.csv")

zici_filter.to_csv(zici_filter_path, index=False)

logging.info(f"Filtered sea ice data written to: {zici_filter_path}")

logging.info(f"module finished")



