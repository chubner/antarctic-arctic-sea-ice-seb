"""
This module is based on the module written by Caroline Starke under the name functions_Polar.py.


This module reads, processes and plots meteorological measurement data from POLARSTERN expeditions.
The data are cleaned up and filtered for sea-ice coverage using the synoptic code.

Functions
---------
general_information(): 
    Explanation of the different datasets.
unify_time_format(df):
    Ensure that df is in datetime-format/has datetime and date column.
read_all_query_csv(file_path):
    Read all csv files in directory.
throw_out_columns(df):
    Throw columns out of DataFrame that are seen as redundant/don't contain information.
remove_erratic_values(df,column_to_check, limit):
    Throw out erratic data rows with impossible values.
find_header_line(filepath, keywords=('Latitude', 'Longitude', 'W1 [code]'), encoding='utf-8'):
    Find header via keywords when number of rows to skip is not known.
read_file_with_dynamic_header(filepath, keywords, encoding='utf-8', sep='\t', clean_columns=True):
    Read file with header that has had to be found via find_header_line
read_multiple_files(unpub_file_path, keywords=('Latitude', 'Longitude', 'W1 [code]')):
    Read in multiple files from directory for which dynamic header search has to be applied.
merge_datafiles( df1, df2):
    Concatenate two datafiles.
plot_multi_df(dfs, data_column, long_name, labels, colors=None):
    Plot the same data column from multiple DataFrames.
get_hourly_values(df_to_filter, filter_df, max_time_offset=200, minute_in_hour=5):
    Get hourly values for DataFrame and filter those data rows that are in temporal proximity to another DataFrame.
summarise_track_parts(df):
    Get the whole track name from names of track parts, e.g. 'PS123' from 'PS123/4b'.
relative_humidity_water_ice(air_pressure,air_temp, relhum_wat):
    Calculate relative humidity with respect to ice from air pressure, temperature, relative humidity
    with respect to water.
convert_water_ice_rh(df):
    Apply relative_humidity_water_ice to measurements in DataFrame.
round_up_to_base(x, base):
    Round float x up to next integer dividable by base.
    Use to round latitudes symmetrically.
round_down_to_base(x, base):
    Round down x up to next integer dividable by base.
        Use to round latitudes symmetrically.
df_round_down_to_base(data_column, base):
    Apply round_down_to_base to each value in data column.
df_round_up_to_base(data_column, base):
    Apply round_up_to_base to each value in data column
base_round_latitude_hemispheres(df,base):
    Round latitude up to base in the northern hemisphere, down to base in
    the southern hemisphere. Latitudes are rounded symmetrically.
    See: round_up_to_base, round_down_to_base.
sort_hemisphere(df):
    Sort data points into hemispheres by filtering by latitude.
aggregate_latitude(df, parameter_column):
    Group DataFrame by hemisphere and rounded latitude, get statistical information
    on values in parameter_column for grouped rounded_latitudes.
get_parameters_plot(df_with_hem,parameter_column):
    Helper function to get statistical info from DataFrame for plotting.
filter_by_season_and_hemisphere(df, season):
    Filter DataFrame for chosen season, keep distinction between hemispheres.
def plot_round(df,df_name, parameter_column,long_name, style, base=5):
    Create plot of latitude_round, parameter in different styles.
    
Data
----
"Continuous meteorological surface measurement during POLARSTERN":
- Automated high-resolution (10 min) meteorological measurements on board of POLARSTERN, published on Pangaea.
- 201 datasets
- columns: 'date/time', 'latitude', 'longitude', 'altitude [m]', 'head [deg]', 'course [deg]', 'v [m/s]', 'ttt [°c]', 'rh [%]', 'pppp [hpa]',
       'relwinddir [deg]', 'relwindsp [m/s]', 'dd [deg]', 'ff [m/s]','swd [w/m**2]', 'visib [m]', 'ceil [feet]', 'event', 'precip [mm/10 min]',
      'elevation [m]', 'bathy depth [m]', 'temp [°c]', 'tdtdtd [°c]', 'relwindgust [m/s]', 'precip [mm]', 'datetime', 'date'


"Meteorological observations during POLARSTERN cruise"
- 3-hourly meteorological measurement data on board of POLARSTERN,  published on Pangaea.
- Partly visual observations, saved in synoptic code
- See: https://www.awi.de/en/science/long-term-observations/atmosphere/polarstern/synoptic-observations/code.html
- 285 datasets

Furthermore:
Unpublished data from isibhv, same structure as 3-hourly meteorological measurements.
"""


import pandas as pd
import numpy as np
import xarray as xr

import matplotlib.pyplot as plt
from cartopy import crs
import seaborn as sns

from datetime import timedelta, datetime, date
import glob
import os
import math
from math import cos, radians

import src.functions as fn

def general_information():
    """
    Explanation of the different datasets.
    DataFrame explanation
    ---------------------
        df_all_continuous - all continuous data beginning in 19 
        df_all_observation: 3-hourly data starting in 1983 without unpublished 
        df_all_unpublished: 3-hourly data, not yet on pangaea 2022-2024. ATTENTION: No extraction of Track name possible!
        merged_obs: long dataset of ALL 3hourly data (published, unpublished)
        zici_filter: filtered version of merged_df; ci>=2, zi>=1 
        all_continuous_hourly: overlay of df_all_continuous + zici_filter: continuous data with sea ice present 
        df_long_sic: long dataset of zici_filter in early years, all_cotinuous_hourly where available, zici_filter for 2022-2024 
    """
    
def unify_time_format(df):
    """Ensure that df is in datetime-format/has datetime and date column.
    
    Parameters
    ----------
    df : DataFrame 
            Dataframe with 'date/time' formatted timestamps that has to be transformed.

    Returns
    -------
    DataFrame
            Dataframe with new columns "datetime" and "date" in datetime-format.
    """
    #Convert date/time column to datetime format, create 'date' column
    df['datetime']= pd.to_datetime(df['date/time'], errors='coerce')
    df['date']=df['datetime'].dt.date
    return(df)

def read_all_query_csv(file_path, file_list:list = None, limit:int = None, mode:str = 'head'):
    """ Read all csv files in file_path into big dataframes, drop informationless index, 
    unifies time format via unify_time_format function. Converts all column names to lowercase.

    Parameters
    ----------
    file_path : str
            Directory to data folder where all Pangaea files lie.
    file_list: list 
                with all files that should be loaded, full datapath needs o be provided
                default file_list == None generates the list from all files in the file_path
    limit: int
            limiting number of files that are read to the dataset.
            If None, all files will be loaded.
            default limit = None
    mode: str
            limits the files from the list of totally available files from head or tail
            default mode = 'head'

    Returns
    -------
    DataFrame 
            Dataframe with all the data from the files in the file_path folder.
    """
    #Create file list from directory with all files with similar names
    if file_list == None:
        file_list=glob.glob(os.path.join(file_path, 'Pangaea_dataset_*.tab'))

    if type(limit) == int:
        if mode == "head":
            file_list = file_list[:limit]
        elif mode == "tail":
            file_list = file_list[-limit:]
        else:
            raise ValueError("mode must be 'head' or 'tail'")

    #read tab delimited files
    df_name=pd.concat(
        (pd.read_csv(file, sep='\t', encoding='utf-8') for file in file_list),
        ignore_index=True)

    # remove useless Counter 'Unnamed: 0'
    if 'Unnamed: 0' in df_name.columns:
        df_name.drop(['Unnamed: 0'], axis=1, inplace=True)
    
    #lowercase in all column titles    
    df_name.columns=df_name.columns.str.lower()

    unify_time_format(df_name)
    
    print(df_name.shape)
    return(df_name)

def throw_out_columns(df):
    """Drop redundant columns 'html' and 'position' from query_result Dataframe if present.
    
    Parameters
    ----------
    df : DataFrame
        DataFrame that is to be filtered.

    Returns
    -------
    DataFrame
        DataFrame without respective filtered out columns.
    """
    
    cols_to_drop = [col for col in ['file size [kbyte]', 'text', 'text (size) [bytes]'] if col in df.columns]
    if cols_to_drop:
        df = df.drop(columns=cols_to_drop)
        
    return(df)

def remove_erratic_values(df,column_to_check, limit):
    """Remove erratic/unlogical values from DataFrame if they exceed specific limit, e.g. wind speeds of 9999 m/s.
    Prints out removed values, number of removed values, shape of filtered new df.
    ATTENTION: NaN are treated as within limit.
    
    Parameters
    ----------
    df : DataFrame
        Dataframe that is supposed to get filtered.
    column_to_check : str
        Column name of column with values that will be checked. Has to be the exact name given in df head. 
    limit : int
        Maximum value that data point in column may have.
            
    Returns
    -------
    df_new : DataFrame
        Dataframe cointaining only those parts of original df that lie within limit.
    """
    #check , if values from column lie within limit, otherwise: remove
    df_new = df.loc[(df[column_to_check] <= limit) | (df[column_to_check].isna())]
    removed_values=df.loc[df[column_to_check] > limit]
    #count and print removed data points
    if df_new.shape != df.shape:
        print('Removed data points:')
        print(removed_values[column_to_check])
        print(str(len(removed_values.index)) +' rows were removed from DataFrame')
        print('Shape of new df: '+ str(df_new.shape))
    else:
        print('No data that exceed limit')
    return(df_new)


def find_header_line(filepath, keywords=('Latitude', 'Longitude', 'W1 [code]'), encoding='utf-8'):
    """Find header-row in file by searching for expected column names as keywords.

    Parameters
    ----------
    filepath : str
        Filepath to unpublished file, created via glob.glob in read_multiple_files.
    keywords : tuple(str), default ('Latitude', 'Longitude', 'W1 [code]')
        Keyword from column names that are found in every dataset's header.
    encoding : str, default 'utf-8'
        Encoding used for finding header line.
        
    Returns
    -------
    int
        Number of rows to be skipped/row where header is found, referred to as 'i'.

    Raise
    -----
        ValueError(f"No header with {keywords} found in file: {filepath}"):
            Raise if keywords can not be found within dataset.
    """
    #search for keywords in data
    with open(filepath, encoding=encoding) as f:
        for i, line in enumerate(f):
            if all(k in line for k in keywords):
                return i
    raise ValueError(f"No header with {keywords} found in file: {filepath}")

def read_file_with_dynamic_header(filepath, keywords, encoding='utf-8', sep='\t', clean_columns=True):
    """
    Read file with header in previously unknown row, applies find_header_line to
    find header, unify_time_format.

    Parameters
    ----------
    filepath : str
        Filepath to unpublished file, created via glob.glob in read_multiple_files.
    keywords : tuple(str), default ('Latitude', 'Longitude', 'W1 [code]')
        Keyword from column names that are found in every dataset's header.
    encoding : str, default 'utf-8'
        Encoding used for finding header line.
    sep : str, default '\t'
        Delimiter used in file
    clean_columns : bool, default True
        Flag for transforming column names to lowercase.

    Returns
    -------
    DataFrame
        DataFrame with data from read file, column names in lowercase letters,
        datetime time format.
    """
    #find row with header
    header = find_header_line(filepath, keywords, encoding)
    df = pd.read_csv(filepath, sep=sep, encoding=encoding, header=header)
    #convert column names to lowercase
    if clean_columns:
        df.columns = df.columns.str.strip().str.lower()
        
    unify_time_format(df)
    
    return df

def read_multiple_files(unpub_file_path, keywords=('Latitude', 'Longitude', 'W1 [code]')):
    """
    Read multiple files in file list into dataframe.
    Use dynamic header-recognition (different files have different numbers of rows to skip)
    by applying additional functions.

    Parameters
    ----------
    unpub_file_path : str
        Directory of unpublished/additional files.
    keywords : tuple(str), default ('Latitude', 'Longitude', 'W1 [code]')
        Keyword from column names that are found in every dataset's header.

    See also
    --------
    read_file_with_dynamic_header : function
        Synamic header-recognition, uses find_header_line.

    Returns
    -------
    DataFrame
        Concatenation of individual DataFrames created from files in unpub_file_path.
        All columns are formatted in lowercase.
    """
    #join files in unpub_file_path to list of filepaths of individual files
    file_list=glob.glob(os.path.join(unpub_file_path,'PS*_meteorology.tab'))
    
    dataframes = []
    #try to read in all files
    for file in file_list:
        try:
            df = read_file_with_dynamic_header(file, keywords)
            dataframes.append(df)
        except Exception as e:
            print(f"Fehler bei Datei {file}: {e}")
    return pd.concat(dataframes, ignore_index=True)

def merge_datafiles( df1, df2):
    """Concatenate two DataFrames to one DataFrame, axis=columns.
    
    Parameters
    ----------
    df1 : DataFrame
        First of the two Dataframes that are going to be merged.
    df2 : DataFrame
        Second Dataframe used for merging.

    Returns
    -------
    DataFrame
        Dataframe consisting of merged data from df1, df2.
    
    Comment
    -------
    
    Used here to merge meteorological Pangaea Polarstern data and yet
    unpublished meteorological Polarstern measurements."""
    df_merged=pd.concat([df1,df2], axis=0, ignore_index=False)
    return(df_merged)

def plot_multi_df(dfs, data_column, long_name, labels, colors=None):
    """Plot multiple DataFrames on the same scatter plot.

    Parameters
    ----------
    dfs : list
        List of DataFrames (each must have 'datetime' and the specified data_column).
    data_column : str 
        Name of the column/variable supposed to be plotted.
    long_name : str
        Label for the y-axis, long name of the plotted variable.
    labels : list
        List of labels corresponding to each DataFrame.
    colors : list,optional
        List of colors for each dataset. If None, default colors are used.
            
    Returns
    -------
    figure
        Plot of the variable with data from multiple DataFrames.

    Raises
    ------
    ValueError
        When a value error, e.g. unmatching number of colors or labels to DataFrames.

    Examples
    --------
    >>>label_list=['10-minute Dataset','3-hourly values', 'Measurement points with sea ice coverage (3-hourly data)']
    >>> overview_plot=plot_multi_df([df_all_continuous, merged_obs, zici_filter], 'ff [m/s]', 'Wind Speed [m/s]', label_list)
    Scatter plot with data from df_all_continuous, merged_obs, zici_filter, showing their respective 'ff [m/s]' data points, with 
    'Wind Speed [m/s]' as ylabel and '10-minute Dataset','3-hourly values' and 'Measurement points with sea ice coverage (3-hourly data)' as 
    legend labels. Colorblind-friendly colorpalette.
    """
    
    #print error if number of DataFrames doesn't correspond to number of labels
    if len(dfs) != len(labels):
        raise ValueError("The number of DataFrames must match the number of labels.")
    #print error if number of DataFrames doesn't correspond to number of colors
    if colors is not None and len(colors) != len(dfs):
        raise ValueError("The number of colors must match the number of DataFrames.")

    # Default color palette (can be expanded)
    default_colors = ['#e41a1c', 'blue', '#4daf4a', '#984ea3', '#ff7f00']

    fig = plt.figure(figsize=(10, 12))

    # use default colours if not specified otherwise
    #give list of colours for 'colors' if you want to use specific colours
    for i, df in enumerate(dfs):
        color = colors[i] if colors is not None else default_colors[i % len(default_colors)]
        plt.scatter(df['datetime'], df[data_column], color=color, label=labels[i])

    plt.ylabel(long_name)
    plt.xlabel('Year')
    plt.grid(True)
    plt.legend(loc='upper right')
    #plt.savefig('all_df_wind_speed.png')
    return fig

def get_hourly_values(df_to_filter, filter_df, max_time_offset=200, minute_in_hour=5):
    """Filters data for hourly values at specific minute to then merge these with sea ice-filtered 3-hourly data. If the 
    temporal offset of data points to the next filtered data is larger than max_time_offset, these are omitted.

    Parameters
    ----------
    df_to_filter : DataFrame
        DataFrame that has to be filtered.
    df_to_filter : DataFrame
        DataFrame that is used for filter and only contains measurements with sea ice present.
    max_time_offset : int, default 200
        Number of minutes that data in df_to_filter rows may be distant to (maximum) to not be filtered out.
    minute_in_hour : int, default 5
        Minute of the hour that is chosen for hourly value. Only integers to the base 5 (5,10,15,...) allowed.

    Returns
    -------
    DataFrame
        Filtered Dataframe with new column ['rh_ice [%]'] added.
    """
    minute_filtered=df_to_filter[df_to_filter['datetime'].dt.minute == minute_in_hour].copy()
    # Ensure both 'date' columns are plain date objects (not datetime64[ns])
    minute_filtered['date'] = minute_filtered['datetime'].dt.date
    #Only modify copy of filtered df, get 'date' column
    filter_df = filter_df.copy()
    filter_df['date'] = filter_df['datetime'].dt.date
    filter_df['three_hour_datetime'] = filter_df['datetime']
    #Create subset of filtered data only containing time information
    filter_df_subset = filter_df[['date', 'three_hour_datetime']]
    #Merge the subset and the hourly (yet unfiltered) data
    merged = minute_filtered.merge(filter_df_subset, on='date', how='inner')
    
    # Filter: Temporal difference max. 200 minutes
    time_diff = (merged['datetime'] - merged['three_hour_datetime']).abs()
    mask = time_diff <= pd.Timedelta(minutes=max_time_offset)
    filtered_continuous_df = merged[mask].drop(columns=['three_hour_datetime'])
    filter_df=filter_df.drop(columns=['three_hour_datetime'])
    return(filtered_continuous_df)

def summarise_track_parts(df):
    """Extract name of whole track/Polarstern mission (e.g. PS17) from specific track parts (e.g. PS17/3)
    df must contain ['event'].
    ATTENTION: doesn't work for unpublished datasets as they do not contain 'event'"""
    df['EventGroup']=df['event'].str.extract(r'^(PS\d+)')
    return(df)

def relative_humidity_water_ice(air_pressure,air_temp, relhum_wat):
    """Convert relative humidity given with repect to water to relative humidity with respect to ice.
    After Andreas 2002?
    
    Parameters
    ----------
    air_pressure : float
        Measured air pressure [hPa].
    air_temp : float
        Measured air temperature [°C].
    relhum_wat : float
        Measured relative humidity with respect to water [%].

    Returns
    -------
    float
        Relative humidity of air, calculated with respect to ice [%].
    """
    e_sat_wat=(1.0007+3.46e-6*air_pressure)*6.1121*(math.exp((17.966*air_temp)/(247.15+air_temp)))
    e_sat_ice=(1.0003+4.18e-6*air_pressure)*6.1115*(math.exp((22.452*air_temp)/(272.55+air_temp)))
    relhum_ice=relhum_wat*(e_sat_wat/e_sat_ice)
    return(relhum_ice)

def relative_humidity_water_ice_Andreas2005(air_pressure,air_temp, relhum_wat):
    """Convert relative humidity given with repect to water to relative humidity with respect to ice.
    
    Parameters
    ----------
    air_pressure : float
        Measured air pressure [hPa].
    air_temp : float
        Measured air temperature [°C].
    relhum_wat : float
        Measured relative humidity with respect to water [%].

    Returns
    -------
    float
        Relative humidity of air, calculated with respect to ice [%].
    """
    e_sat_wat=fn.e_v_Andreas(T = air_temp, S = 0, p = air_pressure, ice = False, SI = False)
    e_sat_ice=fn.e_v_Andreas(T = air_temp, S = 0, p = air_pressure, ice = True, SI = False)
    relhum_ice=relhum_wat*(e_sat_wat/e_sat_ice)
    return(relhum_ice)

def convert_water_ice_rh(df, function_rh = relative_humidity_water_ice):
    """Convert relative humidity with respect to water to relative humidity
    with respect to ice in dataset, following formula in Andreas et.al, 2002 https://doi.org/10.1029/2000JC000411.
    Only applied on temperatures in range (-40°C, 0°C).

    Parameters
    ----------
    df : DataFrame
        DataFrame with columns containing air pressure, air temperature, relative humidity with respect to water
        (default column names: ['pppp [hpa]'], ['ttt [°c]'], ['rh [%]']).
    function_rh : callable
        function that is used to calculate the relative humidity of ice from the relative humidity of water
            
    Returns
    -------
    DataFrame
        Initial dataframe with new column ['rh_ice [%]'] added.
    """
    df['rh_ice [%]'] = df.apply(
        lambda row: relative_humidity_water_ice(row['pppp [hpa]'], row['ttt [°c]'], row['rh [%]'])
        if -40 < row['ttt [°c]'] < 0 else np.nan,
        axis=1
    )
    return df   

def round_up_to_base(x, base):
    """Round float x up to next integer dividable by base.
    Round latitudes symmetrically (together with round_down_to_base) so that
    each bin of rounded latitudes is of equal size (except latitude=0)
    
    Parameters
    ----------
    x : float
        Value that has to be rounded.
    base : int
        Base for rounding.
            
    Returns
    -------
    x : int
        Rounded value.

    Examples
    --------
    >>>a=round_up_to_base(5.678,5)
    >>>print(a)
    10.0

    >>>round_up_to_base(1.001,10)
    10.0

    >>>round_up_to_base(-41.589,2)
    -40.0
    """
    return x + (-x % base)

def round_down_to_base(x, base):
    """Round down x up to next integer dividable by base.
    
    Parameters
    ----------
    x : float
        Value that has to be rounded.
    base : int
        Base for rounding.
            
    Returns
    -------
    x : int
        Rounded value.

    Examples
    --------
    >>>round_down_to_base(-41.589,2)
    -42.0

    >>>round_down_to_base(-10.37,10)
    -20.0

    round_down_to_base(24.34,5)
    20.0
    """
    return x - (x % base)
    
def df_round_down_to_base(data_column, base):
    """Apply round_down_to_base to each value in data column.
    Return rounded value of each row in column."""
    return data_column.apply(lambda x: round_down_to_base(x, base))
    
def df_round_up_to_base(data_column, base):
    """Apply round_up_to_base to each value in data column
    Return rounded value of each row in column."""
    return data_column.apply(lambda x: round_up_to_base(x, base))
    
def base_round_latitude_hemispheres(df,base):
    """Round latitude up to base in the northern hemisphere, down to base in
    the southern hemisphere. Latitudes are rounded symmetrically so that
    each bin of rounded latitudes is of equal size (except latitude=0).
    See: round_up_to_base, round_down_to_base.

    Parameters
    ----------
    df : Dataframe
        DataFrame that contains column ['latitude'] in range (-90,90).
    base : int
        Base to round up or down to, depending on hemisphere.

    Returns
    -------
    Dataframe
        Dataframe with column ['latitude_round'].
    """
    df=sort_hemisphere(df)
    df['latitude_round']=np.where(df['hemisphere']=='northern_hem',df_round_up_to_base(df['latitude'],base), df_round_down_to_base(df['latitude'],base))
    return(df)

    
def sort_hemisphere(df):
    """Sort data points into hemispheres by filtering by latitude.
    ATTENTION: 'latitude'=0 yields 'southern_hem'.

    Parameters
    ----------
    df : Dataframe
        DataFrame that contains column ['latitude'] in range (-90,90).
        
    Returns
    -------
    Dataframe
        DataFrame that contains column 'hemisphere' with either 
        'northern_hem' or 'southern_hem'.
        """
        
    df['hemisphere']=np.where((df['latitude']>0), 'northern_hem', 'southern_hem')
    return(df)


def aggregate_latitude(df, parameter_column):
    """Group DataFrame by hemisphere and rounded latitude, 
    get statistical information on values in parameter_column for grouped rounded_latitudes.
    ATTENTION: base_round_latitude_hemispheres must have been already applied.   
    
    Parameters
    ----------
    df : Dataframe
        DataFrame containing ['hemisphere', 'latitude_round'].
    parameter_column : str
        Name of column with values that are going to be aggregated.
        
    Returns
    -------
    Dataframe
        DataFrame grouped by ['hemisphere', 'latitude_round'] with aggregated values.
    """
    #df=base_round_latitude_hemispheres(df)
    df = df.groupby(['hemisphere', 'latitude_round'], as_index=False).agg({parameter_column: ['mean', 'std', 'min', 'max']})  
    return(df)
    
def get_parameters_plot(df_with_hem,parameter_column):
    """Access mean, std (ddof=1), min, max, range values that were calculated in aggregate_latitude 
    for the parameter in parameter_column.
    Needed to plot. Helper function to get plotting statistical info from DataFrame.
    
    Parameters
    ----------
    df_with_hem : DataFrame
        DataFrame that includes sorting into hemisphere and includes calculated statistical information.
    parameter_column : str
        Column with the parameter that is being examined.

    Returns
    -------
    float
        Float values of the statistical information that will be plotted.
    """
    param_mean = df_with_hem[(parameter_column, 'mean')]
    param_std = df_with_hem[(parameter_column, 'std')]
    param_min = df_with_hem[(parameter_column, 'min')]
    param_max = df_with_hem[(parameter_column, 'max')]
    param_lat = np.where(df_with_hem['hemisphere']=='northern_hem', df_with_hem['latitude_round'],-df_with_hem['latitude_round'])
    param_range_lower= param_mean-param_min
    param_range_upper= param_max-param_mean
    return param_mean, param_std, param_lat, param_range_lower, param_range_upper


def filter_by_season_and_hemisphere(df, season):
    """
    Filter DataFrame for chosen season, keep distinction between hemispheres.
    
    Parameters
    ----------
    df : DataFrame
        DataFrame with columns 'datetime' und 'latitude'.
    season : str
        'spring', 'summer', 'autumn', oder 'winter'.
        
    Returns
    -------
    DataFrame
        Contains only rows of the selected season, sorted for hemisphere.
    """
    # Datumsspalte sicherstellen
    # if not np.issubdtype(df['time'].dtype, np.datetime64):
    #     df['time'] = pd.to_datetime(df['time'])

    # Hemisphäre bestimmen
    df = sort_hemisphere(df)

    # Monat extrahieren
    df['month'] = df['datetime'].dt.month

    # Definition der Monate nach Saison und Hemisphäre
    season_months = {
        'spring': {'northern_hem': [3, 4, 5],  'southern_hem': [9, 10, 11]},
        'summer': {'northern_hem': [6, 7, 8],  'southern_hem': [12, 1, 2]},
        'autumn': {'northern_hem': [9, 10, 11], 'southern_hem': [3, 4, 5]},
        'winter': {'northern_hem': [12, 1, 2], 'southern_hem': [6, 7, 8]}
    }

    if season not in season_months:
        raise ValueError(f"Unknown season: {season}")

    # Filter
    nh_filter = (df['hemisphere'] == 'northern_hem') & (df['month'].isin(season_months[season]['northern_hem']))
    sh_filter = (df['hemisphere'] == 'southern_hem') & (df['month'].isin(season_months[season]['southern_hem']))

    return df[nh_filter | sh_filter].copy()

def plot_round(df,df_name, parameter_column,long_name, style, base=5, save:bool = False):
    """
    Create plot of latitude_round, parameter in different styles.

    Parameters
    ----------
    df : DataFrame
        DataFrame that contains columns 'latitude', column specified in 'parameter_column'.
    df_name : str
        Information on DataFrame in the name under which the plot will be saved.
        E.g. name of the DataFrame ('summer_df', df_long_sic,...).
    parameter_column : str
        Column name of the parameter for plotting as it is written in DataFrame head.
    long_name : str
        Long version of column name, used for axis label and title.
    style : str
        Plotting Style. 
        {'violin','aggregated','raw_data'} allowed.
        'violin' gives seaborn violinplot with median (dashed), quartiles (dotted) of data, divided by hemisphere.
        'aggregated' returns errorbar plot with median for each rounded_latitude, capped std, un-capped value range.
        'raw_data' yields scatterplot of all data, only distinguished by hemisphere.
    base : int, default 5
        Base to round latitude up or down to, depending on hemisphere.
    save: bool, default False
        if True, saves the figure with an autogenerated filename using df_name
    """
    #df=sort_hemisphere(df)
    df=base_round_latitude_hemispheres(df,base)
    
    if style=='violin':
        df['latitude_round']=np.where(df['latitude_round']>0,df['latitude_round'],-df['latitude_round'])
        
    if style=='aggregate':
        df=aggregate_latitude(df, parameter_column)
        #df.columns = ['_'.join(col).strip('_') if isinstance(col, tuple) else col for col in df.columns]

        
    df2plot_north=df[df['hemisphere']=='northern_hem']
    df2plot_south=df[df['hemisphere']=='southern_hem']
    
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
   
    if style=='aggregated':
        param_mean, param_std, param_lat, param_range_lower, param_range_upper = get_parameters_plot(df2plot_north, parameter_column)
        # Northern Hemisphere: mean ± std and min-max
        ax.errorbar(param_lat, param_mean, yerr=param_std, fmt='+', color='blue',
                    alpha=0.7, label='North: Mean ± Std', capsize=4)
        ax.errorbar(param_lat, param_mean, yerr=[param_range_lower, param_range_upper],
                    fmt='none', ecolor='lightblue', alpha=0.5,
                    label='North: Min–Max Range')

        param_mean, param_std, param_lat, param_range_lower, param_range_upper=get_parameters_plot(df2plot_south,parameter_column)
        # Southern Hemisphere: mean ± std and min-max
        ax.errorbar(param_lat, param_mean, yerr=param_std, fmt='x', color='red',
                    alpha=0.7, label='South: Mean ± Std',capsize=4)
        ax.errorbar(param_lat, param_mean, yerr=[param_range_lower, param_range_upper],
                    fmt='none', ecolor='salmon', alpha=0.5,
                    label='South: Min–Max Range')
        
        plt.title('Mean '+long_name +' for rounded latitudes')

    if style == 'violin':
        sns.violinplot(x='latitude_round',y=parameter_column,data=df, ax=ax, palette='Pastel1',inner='quart',hue='hemisphere',
                       split=True)
        ax.set_title(f'Violin plot of {long_name} by rounded Latitude')
        ax.set_xlabel('Rounded Latitude')
        ax.set_ylabel(long_name)

        df['latitude_round']=np.where(df['latitude']>0,df['latitude_round'],-df['latitude_round'])
    
    if style=='raw_data':
        ax.scatter(df2plot_north['latitude_round'], df2plot_north[parameter_column],
                   color='blue', marker='+', alpha=0.5, label='Northern Hemisphere')
        ax.scatter(-df2plot_south['latitude_round'], df2plot_south[parameter_column],
                   color='red', marker='x', alpha=0.5, label='Southern Hemisphere')
            
    
    plt.xlabel('Rounded Latitude')
    plt.ylabel(long_name)
    plt.legend()
    #plt.show()
    if save: 
        #Save plot 
        plt.savefig(f'{df_name.strip('')}_{style.strip('')}_{parameter_column.strip('')}_{base}.png', dpi=600)
        print(f'{df_name.strip('')}_{style.strip('')}_{parameter_column.strip('')}_{base}')
        
    return(fig,ax)

