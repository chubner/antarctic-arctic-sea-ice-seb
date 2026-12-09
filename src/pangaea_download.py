"""
This module queries Pangaea for Datasets, downloads and saves the results as tab-delimited files.
Metadata from the query results may be downloaded as well.
It has been crated by Caroline Starke, Chiara Hubner did some bug-fixing.

Functions
---------
add_pangaea_id(query_df):
    Extract PANGAEA dataset ID from DOI and add it as a column.
throw_out_columns(df):
    Drop redundant columns 'html' and 'position' from query_result Dataframe if present.
query_pangaea(query_term, limit = 1000, exclude_collection = False, delete_redundant_columns=True):
    Function to query Pangaea for datasets. 
    Circumvents Pangaea's limit for number of results of 500.
get_long_parameters(ds):
    Translate short parameters names to long names including unit for quick looks at datasets.
append_units_only(ds):
    Append the unit of a parameter to existing column names.
download_results(dataset=query_results,query_short_name=query_shortname, long_parameters=False):
    "Download the data from the datasets in query_results as tab-delimited files.
file_counter_check(data_direction, df):
    Checks if all search results in query_results have been successfully downloaded.
get_pangaea_meta(pangaea_id):
    Function to extract all the metadata for one dataset via the pangaea_id to store the metadata in a DataFrame.
get_pangaea_meta_df(query_term, pangaea_id_list=query_results['pangaea_id'], folder = "PANGAEA_metadata"):
    Access and download all the metadata for list/collection of query results.
"""

import pangaeapy as pan
from pangaeapy.pandataset import PanDataSet
import pandas as pd
import os

def add_pangaea_id(query_df):
    """Extract PANGAEA dataset ID from DOI and add it as a column."""
    if "pangaea_id" not in query_df.columns and "URI" in query_df.columns:
        query_df.insert(0, "pangaea_id", [int(uri.split(".")[-1]) for uri in query_df["URI"]])
    return query_df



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
    
    cols_to_drop = [col for col in ['html', 'position'] if col in df.columns]
    if cols_to_drop:
        df = df.drop(columns=cols_to_drop)
        
    return(df)


    
def query_pangaea(query_term, limit=1000, exclude_collection=False, delete_redundant_columns=True):
    """Function to query Pangaea for datasets. 
    Circumvents Pangaea's limit for number of results of 500 by using pagination.
    Uses Pangaeapy functions.
    
    Parameters
    ----------
    query_term : str
        Expression to query Pangaea for.
        Advanced search possible (usage of *, +,...).
        Use query_term = query_longname.
        Put query_term in long string if it is very specific,
        e.g. query_longname='"Meteorological observations during POLARSTERN cruise"'.
    limit : int, default 1000 
        The maximum number of query results returned in query_results.
    exclude_collection : bool, default False
        Flags allowance of dataset collections in query_results.
        Note: You might get problems when trying to download collections via Pangaeapy as 
        Pangaea does not allow the web scraping of collections.
    delete_redundant_columns : bool, default True
        Drop columns 'html' and 'position' from DataFrame as they do not contain useful information.
    
    Returns
    -------
    pandas.DataFrame
        DataFrame with list of all query results and their PANGAEA IDs.
        Contains additional information on datasets e.g. author, events, parameters in datasets, 
        citation, year, title, DOI.
        Needed to later download the datasets in the query results.

    Examples
    --------
    >>> query_longname = 'Pfannkuchen, Martin'
    >>> query_results = query_pangaea(query_longname, limit=1000)
    2 total query results. Query limited to 2 results.

        pangaea_id                         URI      score    type
    0      922933  doi:10.1594/PANGAEA.922933  35.234703  member
    1      936074  doi:10.1594/PANGAEA.936074  28.727806  member

    More complex search:

    # Find datasets that contain "Globigerina" and either "falconensis" or "bulloides"
    >>> query_results = query_pangaea("Globigerina AND (falconensis OR bulloides)", limit=1000)
    6530 total query results. Query limited to 1000 results.

    # Find datasets with uncertain spelling of single letter
    >>> query_results = query_pangaea("Gl?bigerina", limit=1000)

    # Find datasets with "Neogloboquadrina" regardless of spelling mistakes
    >>> query_results = query_pangaea("~Neogloboqadrina", limit=1000)

    # Find datasets of author "Herzschuh"
    >>> query_results = query_pangaea("citation:author:Herzschuh", limit=1000)
    """

    # Initial query (first 500 results)
    query = pan.PanQuery(query_term, limit=500)

    total_available = query.totalcount
    max_results = min(total_available, limit)

    print(f"{total_available} total query results. Query limited to {max_results} results.")

    # Collect results
    results = []
    results.extend(query.result)

    # Pagination to bypass 500 result limit
    for offset in range(500, max_results, 500):
        q = pan.PanQuery(query_term, offset=offset, limit=500)
        results.extend(q.result)

    # Convert results to DataFrame
    query_results = pd.DataFrame(results)

    # Remove possible duplicates
    query_results = query_results.drop_duplicates(subset="URI")

    # Exclude dataset collections if requested
    if exclude_collection:
        query_results = query_results[query_results["type"] != "collection"]
        print(f"{len(query_results)} datasets remaining after removing collections")

    # Get PANGAEA ID for query results
    add_pangaea_id(query_results)

    # Delete redundant columns
    if delete_redundant_columns:
        query_results = throw_out_columns(query_results)

    query_results = query_results.reset_index(drop=True)

    print(query_results)

    return query_results


def get_long_parameters(ds):
    """Translate short parameters names to long names including unit, ensuring uniqueness.
    ATTENTION: don't use this for datasets you want to work with extensively 
    but only for dataset collections where you only take a quick look at the data.
    Long parameter names make it exausting to access specific columns later.

    Parameters
    ----------
    ds : DataFrame
        Dataframe that is supposed to get long parameter and unit names.
        Must contain pangaea_id.

    Returns
    -------
    DataFrame
        Dataframe with tramsformed column names.  
    """
    
    name_counts = Counter()
    new_columns = []
    seen = defaultdict(int)

    for param in ds.params.values():
        base_name = f'{param.name} [{param.unit}]' if param.unit else param.name
        seen[base_name] += 1
        if seen[base_name] > 1:
            unique_name = f"{base_name} ({seen[base_name]})"
        else:
            unique_name = base_name
        new_columns.append(unique_name)

    ds.data.columns = new_columns
    return(ds)

def append_units_only(ds):
    """Append only the unit to existing column names in ds.data.columns"""
    
    new_columns = []

    for col_name, param in zip(ds.data.columns, ds.params.values()):
        name_with_unit = f'{col_name} [{param.unit}]' if param.unit else col_name
        new_columns.append(name_with_unit)

    ds.data.columns = new_columns


def download_results(dataset, query_short_name, long_parameters=False, data_folder=None):
    """
    Download datasets from PANGAEA as tab-delimited files with units appended to column names.
    Handles restricted datasets, collections, and empty datasets gracefully.

    This function downloads tabular data from the datasets provided in `dataset`. It appends units
    to column names, optionally converts short parameter names to long names including units, and
    saves each dataset as a separate `.tab` file in a dedicated folder.

    Parameters
    ----------
    dataset : pandas.DataFrame
        DataFrame with search results from `query_pangaea`. Must contain a 'pangaea_id' column.
    query_short_name : str
        Short version of the query term, used to create the folder name for saved files.
    long_parameters : bool, default False
        If True, converts short parameter names to long names including units. Use only for
        quick inspection; long parameter names make extensive data manipulation cumbersome.
    data_folder : str, default None
        Folder path where datasets will be saved. If None, a folder will be created in the
        current working directory. The folder path is automatically normalized, so a trailing
        slash is not required.

    Returns
    -------
    dict
        Dictionary where keys are PANGAEA IDs and values are the corresponding pandas.DataFrames.
        Datasets that fail to download (restricted, collection type, or empty) are skipped and
        their IDs are printed.

    Notes
    -----
    - Datasets of type "collection", restricted datasets, or datasets with no tabular data are
      skipped automatically to prevent download errors.
    - Files are saved in a folder named 'pangaea_data_{query_short_name}' inside `data_folder`
      (or current directory if `data_folder=None`).
    - The function uses `os.makedirs(..., exist_ok=True)` to safely create the folder structure.
    - Column names in downloaded datasets have units appended automatically.

    Examples
    --------
    >>> query_results = pado.query_pangaea(
    ...     "Continuous meteorological surface measurement during POLARSTERN",
    ...     limit=1000,
    ...     exclude_collection=True
    ... )
    >>> data_dict = pado.download_results(
    ...     dataset=query_results,
    ...     query_short_name="continuous_Meteorology_POLARSTERN",
    ...     long_parameters=False,
    ...     data_folder="/home/user/POLARSTERN"
    ... )
    >>> print(data_dict.keys())
    dict_keys([913634, 913632, 913629, ...])
    """

    import os
    from pangaeapy import PanDataSet

    data_dict = {}
    failed_ids = []

    for pangaea_id in dataset.pangaea_id:
        try:
            ds = PanDataSet(pangaea_id, enable_cache=True)
            
            # Skip empty datasets
            if ds.data is None or ds.data.empty:
                print(f"Skipping empty dataset {pangaea_id}")
                failed_ids.append(pangaea_id)
                continue

            if long_parameters:
                get_long_parameters(ds)
            
            append_units_only(ds)
            data_dict[pangaea_id] = ds.data

        except Exception as e:
            print(f"Skipping dataset {pangaea_id} due to error: {e}")
            failed_ids.append(pangaea_id)
            continue

    # Normalize folder path and append query_short_name
    data_folder_name = f"pangaea_data_{query_short_name}"
    if data_folder is None:
        data_folder = data_folder_name
    else:
        data_folder = os.path.join(os.path.normpath(data_folder), data_folder_name)

    # Create folder if it doesn't exist
    os.makedirs(data_folder, exist_ok=True)

    # Save each dataset as a tab-delimited file
    for key, df in data_dict.items():
        df.to_csv(os.path.join(data_folder, f'Pangaea_dataset_{key}.tab'), sep='\t')

    print(f"Downloaded {len(data_dict)} datasets. {len(failed_ids)} failed or skipped.")
    if failed_ids:
        print(f"Failed datasets: {failed_ids}")

    return data_dict

#Direction where search results are stored
#file_direction = os.path.join(os.getcwd(), f"pangaea_data_{query_shortname}")

def file_counter_check(data_direction, df):
    """
    Checks if all search results in query_results have been successfully downloaded.

    Parameters
    ----------
    data_direction : str
        Path to folder with downloaded data files.
    df : DataFrame
        DataFrame with all query results

    Returns
    -------
    None
    """
    if not os.path.exists(data_direction):
        print(f"Directory does not exist: {data_direction}")
        return

    # Count all files in the directory and subdirectories
    file_count = sum(len(files) for _, _, files in os.walk(data_direction))
    print(f"Found {file_count} files in directory '{data_direction}'")

    if file_count == len(df):
        print(f" All {len(df)} datafiles downloaded successfully.")
    else:
        print(f" Only {file_count} of {len(df)} expected files found.")
    
    print("File count checked.")


# Function to extract metadata from Pangaea dataset
def get_pangaea_meta(pangaea_id):
    """Function to extract all the metadata for one dataset with a pangaea_id.
    Store metadata in DataFrame.
    
    Parameters
    ----------
    pangaea_id : int
        Pangaea_id of individual dataset.

    Returns
    -------
    meta : DataFrame
        DataFrame with extracted metadata.
    """
    
    try:
        #print(f'Extract metadata for Pangaea ID: {pangaea_id}')
        # Get metadata for pangaea dataset
        ds = pan.PanDataSet(pangaea_id, enable_cache=True, include_data=False)
        # Create data frame to store metadata
        meta = pd.DataFrame({"pangaea_id": [pangaea_id]})
        # Extract and add metadata    
        meta["year"] = ds.year
        meta["authors"] = "; ".join([x.fullname for x in ds.authors])
        meta["title"] = ds.title
        meta["abstract"] = ds.abstract 
        meta["citation"] = ds.citation
        meta["parameters"]= "; ".join([f'{param.name} [{param.unit}]' if param.unit else param.name for param in ds.params.values()])
        meta["publication_date"] = ds.date
        # Check if there are geometry metadata
        if ds.geometryextent:
            meta["mean_latitude"] = ds.geometryextent["meanLatitude"]
            meta["mean_longitude"] = ds.geometryextent["meanLongitude"]
        # Check if events are available
        if not ds.getEventsAsFrame().empty:   
            meta["events"] = "; ".join(ds.getEventsAsFrame()["label"])
            meta["event_device"] = ds.getEventsAsFrame()["device"]
            meta["elevation"] = ds.getEventsAsFrame()["elevation"]
            meta["campaign"] = ds.getEventsAsFrame()["campaign"]
            meta["location"] = ds.getEventsAsFrame()["location"]
        meta["doi"] = ds.doi
        meta["datastatus"] = ds.datastatus
    except AttributeError:
        meta = pd.DataFrame()
    
    return meta
    
# Function to download multiple Pangaea metadata
def get_pangaea_meta_df(query_term, pangaea_id_list, folder = "PANGAEA_metadata"):
    """Function to download Pangaea metadata from multiple datasets to local folder "PANGAEA_metadata".
    Joins all metadata in single DataFrame.
    Helpful for making citations.
        
    Parameters
    ----------
    query_term : str
        Initial search term from query.
    pangaea_id_list : list,
        use pangaea_id_list = query_results['pangaea_id']
        List of all Pangaea_ids of datasets found in query.
    folder : str
        Name of subfolder where metadata from multiple queries are going to be stored.

    Returns
    -------
    DataFrame
        Dataframe with all metadata joined together.
    """
    # Create folder for metadata
    if os.path.isdir(folder):
        print(f'{folder} already exists')
    else:
        os.mkdir(folder)
    
    # Create file path
    file_path = os.path.join(os.getcwd(), "PANGAEA_metadata", f'metadata_{query_shortname.replace(":", "_")}.csv')
    print(file_path)
    # Check if data have already been downloaded
    if os.path.isfile(file_path):
        print("File already exists")
        meta_df = pd.read_csv(file_path)
    else:
        meta_df = {}
        # Retrieve and store metadata in dictionary
        for id in pangaea_id_list:
            meta_df[id] = get_pangaea_meta(id)
        # Join all metadata into single dataframe
        meta_df = pd.concat(meta_df).reset_index(drop=True)
        # Save metadata to csv file
        meta_df.to_csv(file_path, index=False)
        print(f'Pangaea metadata saved as {file_path}')
    return meta_df