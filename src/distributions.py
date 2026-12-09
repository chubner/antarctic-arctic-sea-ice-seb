"""
This file contains funtions to plot distributions from given datasets with percentiles.
Functions:
plot_all_variables: plots all variabkes from a dataset with percentiles
plot_all_variables_one_subplot: plots northern and southern hemisphere in one plot
plot_all_variables_two_columns: plots two different types of datasets (uncutted and cutted) in two rows

"""

import xarray as xr
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import interp1d
from scipy.stats import gaussian_kde

def plot_all_variables(ds_north, ds_south, percentiles_dim='percentile', SI = False):
    """
    Plot all variables in a single figure with multiple rows (variables)
    and two columns (Northern and Southern Hemisphere).
    
    Args:
        ds_north: xarray.Dataset for northern hemisphere
        ds_south: xarray.Dataset for southern hemisphere
        percentiles_dim: str, name of the percentile dimension
    """
    variables = list(ds_north.data_vars)
    n_vars = len(variables)
    
    fig, axes = plt.subplots(n_vars, 2, figsize=(14, 4*n_vars), sharey='row', sharex = 'row')
    
    if n_vars == 1:
        axes = axes.reshape(1,2)  # ensure 2D axes array for single variable
    
    for i, var_name in enumerate(variables):
        hemispheres = {'Northern Hemisphere': ds_north[var_name],
                       'Southern Hemisphere': ds_south[var_name]}
        
        for j, (hem_name, var) in enumerate(hemispheres.items()):
            ax = axes[i, j]

            # Apply unit conversion if SI=False
            if not SI:
                if var_name in ['skt', 't2m']:
                    var = var - 273.15  # K → °C
                    unit_label = '°C'
                elif var_name == 'sp':
                    var = var / 100      # Pa → hPa
                    unit_label = 'hPa'
                else:
                    unit_label = ''
            else:
                # Keep original SI units
                if var_name in ['skt', 't2m']:
                    unit_label = 'K'
                elif var_name == 'sp':
                    unit_label = 'Pa'
                else:
                    unit_label = ''
            
            # Average over any extra dimensions
            spatial_dims = [dim for dim in var.dims if dim != percentiles_dim]
            if spatial_dims:
                var_mean = var.mean(dim=spatial_dims)
            else:
                var_mean = var
            
            # Percentiles
            p = var_mean[percentiles_dim].values
            values = var_mean.values
            
            # Interpolate CDF
            cdf = interp1d(p, values, kind='linear')
            p_dense = np.linspace(p.min(), p.max(), 1000)
            samples = cdf(p_dense)
            
            # Smooth KDE
            kde = gaussian_kde(samples)
            x = np.linspace(values.min(), values.max(), 1000)
            y = kde(x)
            
            # Plot distribution
            ax.plot(x, y, label=f'{var_name} distribution')
            
            # Vertical lines for percentiles
            for val, perc in zip(values, p):
                ax.axvline(val, color='r', linestyle='--', alpha=0.6)
                ax.text(val, max(y)*0.05, f'{int(perc)}%', rotation=90,
                        va='bottom', ha='center', color='r', fontsize=8)
            
            if i == 0:
                ax.set_title(hem_name, fontsize=12)
            if j == 0:
                ax.set_ylabel('Density')
            
            ax.set_xlabel(var_name)
    
    fig.suptitle('Distributions from Percentiles by Hemisphere', fontsize=16)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.show()

    return fig, axes



def plot_all_variables_one_subplot(ds_north, ds_south, percentiles_dim='percentile', SI=False):
    """
    Plot all variables in a single column of subplots, with Northern and Southern
    Hemispheres plotted together in each subplot using different colors.
    Key percentiles are highlighted with different line styles:
        - Median (50%) solid
        - 25%, 75% dashed
        - 10%, 90% dash-dot
        - 5%, 95% dotted
        - 1%, 99% custom short-long dash
    Vertical percentile lines are labeled, Southern Hemisphere labels slightly higher.
    
    Args:
        ds_north: xarray.Dataset for Northern Hemisphere
        ds_south: xarray.Dataset for Southern Hemisphere
        percentiles_dim: str, name of the percentile dimension
        SI: bool, if True keeps SI units, if False converts to °C and hPa
    """
    variables = list(ds_north.data_vars)
    n_vars = len(variables)
    
    fig, axes = plt.subplots(n_vars, 1, figsize=(8, 4*n_vars), sharex=False)
    if n_vars == 1:
        axes = [axes]
    
    colors = {'Northern Hemisphere': 'black', 'Southern Hemisphere': 'gray'}
    
    # Function to choose line style based on percentile
    def linestyle_for_percentile(p):
        if p == 50:
            return '-'      # solid
        elif p in [25, 75]:
            return '--'     # dashed
        elif p in [10, 90]:
            return '-.'     # dash-dot
        elif p in [5, 95]:
            return ':'      # dotted
        elif p in [1, 99]:
            return (0, (1, 5))  # wider dots
        else:
            return '--'     # default thin dashed
    
    for i, var_name in enumerate(variables):
        ax = axes[i]
        hemispheres = {'Northern Hemisphere': ds_north[var_name].copy(),
                       'Southern Hemisphere': ds_south[var_name].copy()}
        
        y_max_all = []
        kde_results = {}
        
        # First pass: compute KDEs and store max y for label placement
        for hem_name, var in hemispheres.items():
            # Unit conversion
            if not SI:
                if var_name in ['skt', 't2m']:
                    var = var - 273.15
                    unit_label = '°C'
                elif var_name == 'sp':
                    var = var / 100
                    unit_label = 'hPa'
                elif var_name in ['siconc', 'rh_ice']:
                    var = var * 100
                    unit_label = '%'
                else:
                    unit_label = ''
            else:
                if var_name in ['skt', 't2m']:
                    unit_label = 'K'
                elif var_name == 'sp':
                    unit_label = 'Pa'
                else:
                    unit_label = ''
            if var_name == 'wind10':
                unit_label = 'm/s'
            
            # Average over extra spatial dims
            spatial_dims = [dim for dim in var.dims if dim != percentiles_dim]
            if spatial_dims:
                var_mean = var.mean(dim=spatial_dims)
            else:
                var_mean = var
            
            p = var_mean[percentiles_dim].values
            values = var_mean.values
            
            # Interpolate and KDE
            cdf = interp1d(p, values, kind='linear')
            p_dense = np.linspace(p.min(), p.max(), 1000)
            samples = cdf(p_dense)
            kde = gaussian_kde(samples)
            x = np.linspace(values.min(), values.max(), 1000)
            y = kde(x)
            
            kde_results[hem_name] = (x, y, values, p)
            y_max_all.append(max(y))
        
        # Global max y for label placement
        y_max_global = max(y_max_all)
        
        # Second pass: plot curves and percentiles
        for hem_name, (x, y, values, p) in kde_results.items():
            # KDE curve
            if i == 0:
                ax.plot(x, y, color=colors[hem_name], label=hem_name, lw =2)
            else:
                ax.plot(x, y, color=colors[hem_name], lw=2)
            
            # Percentile lines with line styles and labels
            for val, perc in zip(values, p):
                ls = linestyle_for_percentile(int(perc))
                ax.axvline(val, color=colors[hem_name], linestyle=ls, alpha=1, lw=0.7)
                
                # Offset labels: Northern at 5%, Southern at 15% of global max
                y_text = y_max_global * 0.05 if hem_name == 'Northern Hemisphere' else y_max_global * 0.15
                ax.text(val, y_text, f'{int(perc)}%', rotation=90,
                        va='bottom', ha='center', color=colors[hem_name], fontsize=8)
        
        ax.set_xlabel(f"{var_name} [{unit_label}]" if unit_label else var_name)
        ax.set_ylabel('probability density')
    
    fig.suptitle('Distributions from Percentiles by Hemisphere', fontsize=16)
    axes[0].legend()
    plt.tight_layout(rect=[0, 0, 1, 0.98])
    plt.show()
    
    return fig, axes

def plot_all_variables_two_columns(
    ds_north, ds_south,
    ds_north_cut, ds_south_cut,
    percentiles_dim="percentile",
    SI=False
):
    """
    plots two different types of datasets (uncutted and cutted) in two rows, 
    but always both hemispheres in the same plot and each varaible in a separate row. 
    Cutted refers here to a subset of latitudes.
    Key percentiles are highlighted with different line styles:
        - Median (50%) solid
        - 25%, 75% dashed
        - 10%, 90% dash-dot
        - 5%, 95% dotted
        - 1%, 99% custom short-long dash
    Vertical percentile lines are labeled, Southern Hemisphere labels slightly higher.
    
    Args:
        ds_north: xarray.Dataset for Northern Hemisphere
        ds_south: xarray.Dataset for Southern Hemisphere
        ds_north_cut: xarray.Dataset for Northern Hemisphere cutted
        ds_south_cut: xarray.Dataset for Southern Hemisphere cutted
        percentiles_dim: str, name of the percentile dimension
        SI: bool, if True keeps SI units, if False converts to °C and hPa
    """
    variables = list(ds_north.data_vars)
    n_vars = len(variables)

    fig, axes = plt.subplots(
        n_vars, 2,
        figsize=(14, 4 * n_vars),
        sharex="row",
        sharey="row"
    )

    if n_vars == 1:
        axes = axes[np.newaxis, :]

    colors = {
        "Northern Hemisphere": "black",
        "Southern Hemisphere": "gray"
    }

    titles = ["Full domain", "62°–78° lat only"]

    def linestyle_for_percentile(p):
        if p == 50:
            return "-"
        elif p in [25, 75]:
            return "--"
        elif p in [10, 90]:
            return "-."
        elif p in [5, 95]:
            return ":"
        elif p in [1, 99]:
            return (0, (1, 5))
        else:
            return "--"

    # Loop over variables (rows)
    for i, var_name in enumerate(variables):

        datasets = [
            (ds_north[var_name], ds_south[var_name]),
            (ds_north_cut[var_name], ds_south_cut[var_name]),
        ]

        for j, (var_north, var_south) in enumerate(datasets):
            ax = axes[i, j]

            hemispheres = {
                "Northern Hemisphere": var_north.copy(),
                "Southern Hemisphere": var_south.copy()
            }

            y_max_all = []
            kde_results = {}

            for hem_name, var in hemispheres.items():
                # --- unit conversion ---
                if not SI:
                    if var_name in ["skt", "t2m"]:
                        var = var - 273.15
                        unit_label = "°C"
                    elif var_name == "sp":
                        var = var / 100
                        unit_label = "hPa"
                    elif var_name in ["siconc", "rh_ice"]:
                        var = var * 100
                        unit_label = "%"
                    else:
                        unit_label = ""
                else:
                    unit_label = "K" if var_name in ["skt", "t2m"] else ""

                if var_name == "wind10":
                    unit_label = "m/s"

                spatial_dims = [d for d in var.dims if d != percentiles_dim]
                var_mean = var.mean(dim=spatial_dims) if spatial_dims else var

                p = var_mean[percentiles_dim].values
                values = var_mean.values

                cdf = interp1d(p, values, kind="linear")
                p_dense = np.linspace(p.min(), p.max(), 1000)
                samples = cdf(p_dense)

                kde = gaussian_kde(samples)
                x = np.linspace(values.min(), values.max(), 1000)
                y = kde(x)

                kde_results[hem_name] = (x, y, values, p)
                y_max_all.append(y.max())

            y_max_global = max(y_max_all)

            for hem_name, (x, y, values, p) in kde_results.items():
                ax.plot(
                    x, y,
                    color=colors[hem_name],
                    lw=2,
                    label=hem_name if (i == 0 and j == 0) else None
                )

                for val, perc in zip(values, p):
                    ls = linestyle_for_percentile(int(perc))
                    ax.axvline(val, color=colors[hem_name], linestyle=ls, lw=0.7)

                    y_text = (
                        0.05 * y_max_global
                        if hem_name == "Northern Hemisphere"
                        else 0.15 * y_max_global
                    )

                    ax.text(
                        val, y_text, f"{int(perc)}%",
                        rotation=90, ha="center", va="bottom",
                        fontsize=8, color=colors[hem_name]
                    )

            #if i == n_vars - 1:
            ax.set_xlabel(f"{var_name} [{unit_label}]" if unit_label else var_name)

            if j == 0:
                ax.set_ylabel("probability density")

            if i == 0:
                ax.set_title(titles[j])

    fig.suptitle("Distributions from Percentiles by Hemisphere", fontsize=16)
    axes[0, 0].legend()
    plt.tight_layout(rect=[0, 0, 1, 0.98])
    plt.show()

    return fig, axes