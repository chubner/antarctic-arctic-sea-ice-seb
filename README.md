This repository contains the code accompanying the manuscript

# Antarctic and Arctic sea ice surface melt differences explainable by air temperatures only

by Chiara-Marlen Hubner, Caroline Starke and Felix Pithan, 2026

## Overview

This code investigates the surface energy budget over sea ice in the Arctic and Antarctic using ERA5 data and meteorological measurements on board the research vessel Polarstern. It accompanies the manuscript in which we show that air temperature difference between the hemispheres alone in sufficient to explain why Antarctic sea ice does not experience pronounced surface melting like Arctic sea ice with melt pond formation. It contains the analysis for the main manuscript, extended data and supplementary information. 

## Repository structure

The Repository contains:
### data:
contains example api for downloading ERA5 data from https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels?tab=overview but not the actual data itself due to the size. For some notebooks, additional data from Polarstern measurements, the SHEBA or ISPOL campaign are needed, where guidelines for the downloading process and respective modules are introduced in the respective notebook description.
### scripts:
contains two subfolders, additional_checks contains further notebooks with code for additional analysis that is not mentioned in the manuscript and publication_code that contains four notebooks with all the plots and tables apperaing in the respective section of the manuscript, the folder results where the plots are saved, and the folder modules with the python modules which were used to download, organise and compare the data and perform all heavy calculations as percentiles of parameters and the swapping experiments. Note that functions and constants that were reused several times are installed in other modules inside the src package at the beginning of each module and notebook in scripts.
### src:
contains modules with functions, constants etc used for the calculations, installable as package. It is accompanied by src.egg-info that is generated automatically. It only contains helper functions and not the actual data processing, which can be found in scripts/publication_code/modules
### requirements.txt
lists all package requirements for the scripts needed to be installed in the environment.
### setup.py
necessary for installation of src as package.

## Requirements

The package requirements are listed in requirements.txt and alongside the listed packages there, the self created package with necessary functions packed in modules and collected in folder src must be installed (see below).

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
cd YOUR-REPOSITORY
```

Install the dependencies and package:

```bash
pip install -r requirements.txt
pip install .
```

## Data

No actual data is included in this repository due to the data size and the fact that all data is publicly available.

ERA5 data needs to be downloaded from https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels?tab=overview and example apis can be found in the data folder.
Polarstern data has to be downloaded from https://doi.pangaea.de/10.1594/PANGAEA.987506 and https://doi.pangaea.de/10.1594/PANGAEA.995326 and examples for downloading and filtering all data can be found in dowload_polarstern_continuous.py and download_polarstern_3hourly_observations.py as well as filter_polarstern_3h_observations.py and filter_sea_ice_hours_polarstern_continuous.py in scripts/publication_code/modules but it is also described at the beginning of each notebook that makes use of the data.
For the Methods, also the cruise tracks from the SHEBA campaign https://data.eol.ucar.edu/dataset/13.121 and from the ISPOL campaign https://doi.pangaea.de/10.1594/PANGAEA.772853 are needed.

In each module and notebook, the path where the data is saved has to be specifed and is indicated with capitals (e.g. YOUR_DATA_PATH) that should match the location on the respective computer, the expected respective subfolder names have been kept in the code to highlight te spective structure for the data folder.
The first level substructure folders for exampke should be ERA5_calculations, ERA5_meteo, ERA5_radiation, ERA5_spacial, ERA5_surface_meteorology, ISPOL, POLARSTERN, SHEBA.

## Usage

First, install all required packages in your environment for this project.
Look for the specific plot or data part that you want to reproduce in the notebooks in scripts/publication_code. If you want to reproduce the results youself, read the description of the notebook what python modules have to be run first and what data is needed. Then, ensure that the data is downloaded and saved on your computer, run the required modules with slurm scripts that have to match your account and capacity (often, variables like sea ice concentration, hemisphere or year are set in a slurm array that calls the module.) to produce the necessary, processed data that is analyzed or visualized in the notebook. This might require several steps going back, e.g. first calculate humidities and absoulte wind speed etc. from ERA5 data to then calculate statistics before hemispheric comparisons like the swapping experiments can be performed. So the overall worklow after having identified the necessary files and modules are:
1. download the required data
2. configure data paths
3. run required processing modules
4. run corresponding notebook (cells)

## Output

The modules produce .nc or .csv files containing data which are saved in data directories that have to be specified, the notebooks produce plots that are saved as figures in results.

## Citation

If you use this code in your research, please cite this git hub repository together with https://doi.org/10.5281/zenodo.25083267 and the corresponding manuscript.
