"""
This module contains functions for performing sensitivity analysis, 
manually and with SAlib and for plotting the results. They are called:
create_param_values: helper function for sensitivity analysis
sensitivity_indices: calculates sensitivity indices with SALib
sensitivity_analysis: performes the full sensitivity analysis and prints results 
    calling sensitivity_indiced and create_param_values
scale_analysis: does a scale (sensitivity) analysis by fixing all parameters except one
plot_scale_analysis: plots the results from scale_analysis
plot_sensitivity_analysis: plots results from sensitivity_analysis
"""

from typing import Callable
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.figure
from SALib.sample.sobol import sample
from SALib.analyze import sobol


def create_param_values(num_vars:int, names:list[str], bounds:list[list[float]],
                        num_val:int = 1024, second_order:bool = True)->tuple:
    """
    creates parameter values needed for sensitivity analysis with SAlib
    using SAlib.sample.sobol.sample
    
    Parameter
    ---------
    num_vars: int
        number of variables, 
        e.g. 3
    names: list[str]
        names of the variables, num_var entries, 
        e.g. ['a', 'b', 'c']
    bounds: list[list[float]]
        bound of the variables, 
        e.g.  [[1,2], # lower bound a, upper bound a
               [0,1], # bounds for b
               [0,np.pi]] # bounds for c           
    num_val: int
        number of values generated
        default num_val = 1024
    second_order: bool
        True if second order indices should be later calculated
        default second_order = True

    Returns
    -------
    tuple, containing:
    dict: dictionary with the problem definition, 
          containing number of variables, names, and boundaries of each variable,
          e.g.  problem = {
                'num_vars': num_vars,
                'names': names,
                'bounds': bounds
                }
    Pandas.DataFrame: dataframe containing the parameter values generated with
                      SALib.sample.sobol.samplel, labeled with column names
                      according to the variable 'names'.
    """
    problem = {
    'num_vars': num_vars,
    'names': names,
    'bounds': bounds
    }
    param_values = sample(problem, num_val, calc_second_order=second_order)
    param_values_structured = pd.DataFrame(param_values, columns=names)
    
    return problem, param_values_structured


def sensitivity_indices(problem:dict, param_values:pd.DataFrame, function:Callable,
                        second_order:bool = True, print_si:bool = True)->dict:
    """
    calculates the sensitivity indices of a function to parameters 
    using SALib.analyze.sobol.analyze and prints the sensitivity indices.
    
    Parameter
    ---------
    problem: dict
        dictionary containaing the number of variables, the variable names
        and a list of boundaries, as generated with create_param_values,
        e.g. problem = {
                'num_vars': 2,
                'names': ['T_a', 'T_s'],
                'bounds': [[-5, 5],   # Range for T_a
                           [-2, 0]] # Range for T_s
             }
    param_values: pandas.DataFrame
        DataFrame with the parameter values and column names
        according to 'names' in the problem dictionary
    function: Callable
        function of which the parameter must be 
        the 'names' of the problem dictionary
    second_order: bool
        True if second order indices should be later calculated
        default second_order = True
    print_si: bool
        if True, then sensitivity indices are printed
        default print = True

    Return
    ------
    SALib.util.results.ResultDict: Dictionary with labeled 
    sensitivity indices, ST (total), S1 (first order) and, 
    if requested, second order (S2, interactions between params)
    with respective confidence (_conf).
    """
    y = param_values.apply(lambda row: function(**row), axis=1).to_numpy()
    indices = sobol.analyze(problem, y, calc_second_order=second_order,print_to_console=print_si)

    return indices


def sensitivity_analysis(function:Callable, num_vars:int, names:list[str], bounds:list[list[int]],
                         num_val:int = 1024, second_order:bool = True, print_si:bool = True) ->dict:
    """
    calculates the sensitivity indices of a function to parameters 
    using SAlib.sample.sobol.sample and SALib.analyze.sobol.analyze
    and prints the sensitivity indices.
    It internally calls create_param_values and sensitivity_indices.

    Parameter
    ---------
    function: Callable
        function of which the parameter must be 
        the 'names' of the problem dictionary
    num_vars: int
        number of variables, 
        e.g. 3
    names: list[str]
        names of the variables, num_var entries, 
        e.g. ['a', 'b', 'c']
    bounds: list[list[float]]
        bound of the variables, 
        e.g.  [[1,2], # lower bound a, upper bound a
               [0,1], # bounds for b
               [0,np.pi]] # bounds for c           
    num_val: int
        number of values generated
        default num_val = 1024
    second_order: bool
        True if second order indices should be later calculated
        default second_order = True
    print_si: bool
        if True, then sensitivity indices are printed
        default print = True

    Return
    ------
    SALib.util.results.ResultDict: Dictionary with labeled 
    sensitivity indices, ST (total), S1 (first order) and, 
    if requested, second order (S2, interactions between params)
    with respective confidence (_conf).

    Example
    -------
    def f(a, b, c):
    return a * np.sin(b) + np.log(c + 1)
    sensi_f = sn.sensitivity_analysis(f, 3, ['a', 'b', 'c'], [[0.0, 1.0],[0.0, np.pi],[0.0, 10.0]])
    """
    probl, parvals = create_param_values(num_vars, names, bounds, num_val, second_order)

    return sensitivity_indices(probl, parvals, function, second_order, print_si)


def scale_analysis(range_val:dict, function:Callable, num:int=50)->tuple:
    """
    performs a scale analysis of a function given a range for each variable.
    
    Parameter
    ---------
    range_val: dictionary
        contains the parameter names with the range as list and,
        optionally, a third value at which the parameter is fixed
        when another variable is varied, 
        e.g. range_val = {'T_a':[-3,3, 1], # min, max, fix
                          'T_s':[-2,0],
                          'h':[0.4,0.9],
                          'u':[4,10]
                          }
        if no third value is given, the mean between min and max is used
    function: Callable
        function for which the scale analysis will be performed
        the arguments must be the names within range_val keys
    num: integer
        number of points between min and max for evaluation of function
        default num = 50

    Returns
    -------
    tuple of
        list: num numbers between 0 and 1 corresponding to anormalized range
        dict: dictionary with keys corresponding to the varied variable,
            each entry containing the varied arguments as 'x_values'
            and the respective function values 'function'.
    
    Example
    -------
    min_max_rho = {'T_a':[-3,3],
           'h':[0.4,0.9],
           'p':[913, 1113]
           }
    x_pro_rho, res_rho = sn.scale_analysis(min_max_rho, rho_air)
    x_pro_rho_andreas, res_rho_andreas = sn.scale_analysis(min_max_rho, rho_air_andreas)
    """
    results = {}
    x_val_pro = np.linspace(0,1,50)
    for key in range_val.keys():
        # set x-coordinate for argument that is varied
        x_values = np.linspace(range_val[key][0],range_val[key][1], num)
        # set numbers for arguments that are fixed
        fixed_args = {}
        for k in range_val: 
            if k != key:
                if len(range_val[k]) == 3: # there is fixed value 
                    fixed_args[k] = range_val[k][2]
                else: # there is no fixed value, just take mean of the range
                    fixed_args[k] = (range_val[k][0]+range_val[k][1])/2
        # evaluate function with merged arguments from fixed and variable
        values = []  # will store results for this key
        for x in x_values:
            args = fixed_args.copy() # copy of fixed parameters
            args[key] = x  # set the varying parameter
            val = function(**args) # matches dictionary keys to arguments of the function
            values.append(val)

        results[key] = {
            'x_values': x_values,
            function.__name__: values
        }

    return x_val_pro, results


def plot_scale_analysis(fig:matplotlib.figure.Figure, ax:plt.Axes,
                        x:list, results:dict, range_val:dict,
                        grid:bool = True, legend:bool = True, x_axes:bool = True,
                        y_axes:bool = True,
                        colors: list | None = None)->tuple:
    """
    plots the scale analysis of a function as generated with scale_analysis.
    e.g.
    min_max = {'T_a':[-3,3, 1],
           'T_s':[-2,0],
           'h':[0.4,0.9],
           'u':[4,10]
           }
    x_pro_slhf, res_slhf = scale_analysis(min_max, slhf)
    x_pro_sshf, res_sshf = scale_analysis(min_max, sshf)
    fig, ax = plt.subplots(1, 2)
    fig.set_size_inches(8, 4)
    plot_scale_analysis(fig, ax[0], x_pro_slhf, res_slhf, min_max)
    plot_scale_analysis(fig, ax[1], x_pro_sshf, res_sshf, min_max)
    plt.tight_layout()
    
    Parameter
    ---------
    fig: matplotlib.figure.Figure
        figure into into which the plot will be added
    ax: plt.Axes
        suplot number/axes index where plot will be generated
    x: list
        x-axes values
    results: dictionary 
        containing the variable names and at second position the function values,
        e.g. results = {'T_a' = {'x_values':[1,2,3],
                                 'my_function':[3,8,14]},
                        'b' = {'x_values':[-4,-2,0],
                               'my_function':[-5,-1,0]}
                        }
    range_val: dictionary
        contains the parameter names with the range as list and,
        optionally, a third value at which the parameter is fixed
        when another variable is varied, 
        e.g. range_val = {'T_a':[-3,3, 1], # min, max, fix
                          'T_s':[-2,0],
                          'h':[0.4,0.9],
                          'u':[4,10]
                          }
    grid: bool
        True if a grid should be plotted
        default grid = True
    legend: bool
        True if legend should be plotted
        default legend = True
    x_axes : bool
        If True, draw the x-axis label.
    y_axes : bool
        If True, draw the y-axis label.
    colors : list of colors or None
        List of colors to use for each parameter. Length should match `results`.


    Returns
    -------
    tuple of:
        matplotlib.figure.Fig: input figure modified by plot
        plt.Axes: axes of the figure with added plot
    
    Example
    -------
    fig, ax = plt.subplots(1, 2)
    fig.set_size_inches(7, 3)
    sn.plot_scale_analysis(fig, ax[0], x_pro_rho, res_rho, min_max_rho)
    sn.plot_scale_analysis(fig, ax[1], x_pro_rho_andreas, res_rho_andreas, min_max_rho)
    plt.tight_layout()

    """
    keys = list(results.keys())
    
    # If no colors provided, use default matplotlib cycle
    if colors is None:
        prop_cycle = plt.rcParams['axes.prop_cycle']
        colors = prop_cycle.by_key()['color']
    
    # If fewer colors than variables, cycle through them
    from itertools import cycle
    color_cycle = cycle(colors)

    for key, color in zip(keys, color_cycle):
        second_keys = list(results[key].keys())
        y_values = results[key][second_keys[1]]
        ax.plot(x, y_values, label=f"{key} {range_val[key]}", color=color, lw=2)

    if x_axes:
        ax.set_xlabel('normalized parameter')
    if y_axes:
        ax.set_ylabel(second_keys[1])
    if legend:
        ax.legend(fontsize=9)
    ax.grid(grid)

    return fig, ax


def plot_sensitivity_analysis(ax, names, result, label=None, grid=True):
    """
    Plot sensitivity analysis results (total-order index) as a bar plot in a single axes.
    
    Parameters
    ----------
    ax : plt.Axes
        The axes where the plot will be drawn.
    names : list of str
        Variable names for x-axis labels.
    result : dict or pd.DataFrame
        Sensitivity analysis results. Must contain:
            - 'ST': total-order index values
            - 'ST_conf': confidence intervals
    label : str, optional
        Title for the plot (e.g., 'sshf' or 'slhf').
    grid : bool
        Whether to show a y-axis grid (default True).
        
    Returns
    -------
    ax : plt.Axes
        The axes with the plot.
    """
    
    x = np.arange(len(names))
    
    ax.bar(x, result['ST'], yerr=result['ST_conf'], capsize=4)
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=45, ha="right")
    if label:
        ax.set_title(label)
    ax.set_ylabel("Total-order index (ST)")
    if grid:
        ax.grid(axis="y", alpha=0.3)
    
    return ax
