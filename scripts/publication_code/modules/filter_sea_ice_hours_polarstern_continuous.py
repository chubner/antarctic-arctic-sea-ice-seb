"""
In this file, the data points that have been identified as containing sea ice by the 3hourly data sets are extracted with their near neighbours from the continuous dataset such that hourly sea ice filtered data is available.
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

#Pangaea query term: "Continuous meteorological surface measurement during POLARSTERN"
cont_file_path = os.path.join(os.path.normpath(project_base), 'pangaea_data_continuous_Meteorology_POLARSTERN/')

# path to the text file with filtered tracks files
selected_cont_path = os.path.join(cont_file_path,"files_with_sea_ice_tracks.txt")

# read into a list
with open(selected_cont_path, "r") as f:
    track_selected_files = [line.strip() for line in f]

logging.info("track_selected_files read to list")

#read all files from that list
df_all_continuous=poha.read_all_query_csv(cont_file_path, track_selected_files, limit = None, mode = 'head')
df_all_continuous=poha.throw_out_columns(df_all_continuous)

logging.info("selected files opened in dataframe")

# path to your saved CSV wih sea ice filter
zici_filter_path = os.path.join(project_base, "zici_filter.csv")

# read CSV into DataFrame
zici_filter = pd.read_csv(zici_filter_path, parse_dates=['datetime'])

logging.info("sea ice filter opend as dataframe")

# select corresponding entries in the continuous file
all_continuous_hourly=poha.get_hourly_values(df_all_continuous,zici_filter,200,5)

logging.info("continuous dataset filtered for sea ice")

filtered_continuous_path = os.path.join(project_base, "sea_ice_filtered_continuous.csv")
all_continuous_hourly.to_csv(filtered_continuous_path, index=False)

logging.info(f"Filtered sea ice data written to: {filtered_continuous_path}")

logging.info("module finished")








