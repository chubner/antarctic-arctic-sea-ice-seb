"""
Download Polarstern 3hourly observations meteorological measurements from PANGAEA. 
It can be run with slurm_download_polarstern.slurm
"""

import src.pangaea_download as pado
import logging
logging.basicConfig(level=logging.INFO)


# Query datasets
query_results_observations = pado.query_pangaea(
    "Meteorological observations during POLARSTERN cruise",
    limit = 16000,
    exclude_collection=True
)

# Optional safety check
logging.info(query_results_observations["type"].value_counts())

# Download datasets
pado.download_results(
    dataset=query_results_observations,
    long_parameters=False,
    query_short_name="observations_Meteorology_POLARSTERN",
    data_folder="YOUR_DATA_PATH/POLARSTERN/" #change this path
)

logging.info("download succeeded")