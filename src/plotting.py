"""
contains functions and dictionaries for plotting data consitently and easily

Dictionaries
------------
cmaps: contains color maps for temperature T, ice, wind, pressure p, humidity q, heat flux HF, 
    density rho and snow which are, if applicable, either the color maps of:
    cmocean https://matplotlib.org/cmocean/; or 
    cmcrameri https://www.fabiocrameri.ch/colourmaps/ to account for readability
    (those closest to https://herbie.readthedocs.io/en/stable/user_guide/tutorial/paint.html 
    and the national weather service were chosen).

Functions
---------
cicle: builts a circle which can be used to limit the boundaries of a plot
contourplot: plots one (sub)plot to given axis as a contour plot with cartopy features.
    Optionally sets a circle as boundary.
"""

import cmocean #colormap
import cmcrameri #colormap

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.figure
import matplotlib.path as mpath
from matplotlib.colors import is_color_like

import cartopy.crs as ccrs
import cartopy.feature as cf
#from cartopy.mpl.gridliner import LONGITUDE_FORMATTER, LATITUDE_FORMATTER #not used

### pylint does rise errors for color maps called with .cm.name, therefore comments needed
cmaps = {'T':cmocean.cm.thermal, # pylint: disable=no-member
         'ice':cmocean.cm.ice, # pylint: disable=no-member
         'wind':cmcrameri.cm.batlow, # pylint: disable=no-member
         'p':cmcrameri.cm.roma.reversed(), # pylint: disable=no-member
         'q':cmcrameri.cm.hawaii, # pylint: disable=no-member
         'HF':cmcrameri.cm.managua.reversed(), # pylint: disable=no-member
         'rho':cmocean.cm.dense, # pylint: disable=no-member
         'snow':cmcrameri.cm.devon, # pylint: disable=no-member
         'melt':cmcrameri.cm.broc.reversed(), # pylint: disable=no-member
         'default':cmcrameri.cm.imola}  # pylint: disable=no-member

color_month = {3:'lightgreen', #March
               6:'orchid', #June
               9:'sienna', #September
               12:'black'} #December

def circle(x:float = 0.5, y:float = 0.5, r:float = 0.5)-> mpath.Path:
    """
    Builts a circle which can be used to limit the boundaries of a plot with
    ax.set_boundary(circle, transform = ax.transAxes)
    
    Parameters
    ----------
    x: float 
        x-axis location of the center of the circle, default x = 0.5
    y: float
        y-axis location of the center of the circle, default y = 0.5
    r: float
        radius of the circle, deafult r = 0.5

    Returns
    -------
    matplotlib.path.Path 
        path of the circle
    """
    # for plotting defining circle:
    theta = np.linspace(0, 2*np.pi, 100) # angle, full circle 2 pi
    center = [x, y]
    verts = np.vstack([np.sin(theta), np.cos(theta)]).T
    circle_path = mpath.Path(verts*r + center)
    return circle_path

def contourplot(fig:matplotlib.figure.Figure, ax:plt.Axes,
                lon:np.ndarray, lat:np.ndarray, data:np.ndarray,
                cmap = cmaps['default'], # pylint: disable=dangerous-default-value
                vmin:float = None, vmax:float = None, levels:int = 60, extend:str = 'both',
                latmin:float = -90, latmax:float = None,
                ylocs:list[float] = [-60, -70, -80], ycolor = None,
                circ:bool = True, landcolor:str = 'whitesmoke',
                title:str = None,
                add_colorbar = True):
    """
    TODO: typing for colors
    Plots one (sub)plot to given axis as a contour plot with cartopy features.
    Optionally sets a circle as boundaries (recommended, if polar projection is used).
    Figure and axes must be created in advance.
    E.g. for 3 subplots with southern polar projection with:
    fig, ax = plt.subplots(1,3, subplot_kw={'projection': ccrs.SouthPolarStereo()})
    plotting.contourplot(fig, ax[0], lon, lat, data,
        cmap=plotting.cmaps['melt'], vmin=-5, vmax=5,
        title = 'melt [m]')

    Parameters
    ----------
    fig: matplotlib.figure.Figure
        matplotlib figure, e.g. created with fig, ax = plt.subplots()
    ax: plt.Axes
        matplotlib axes, e.g. created with fig, ax = plt.subplots()
    lon: np.ndarray
        numpy array with longitude values,
        e.g. created with lon, lat = np.meshgrid(original_lon, original_lat)
    lat: np.ndarray
        numpy array with latitude values, 
        e.g. created with lon, lat = np.meshgrid(original_lon, original_lat)
    data: np.ndarray
        numpy array containing the data values, matching the coordinates lon and lat
    cmap: TODO: type
        colormap containing colorscheme for the data,
        default cmap = cmaps['default'] is cmcrameri.cm.imola
    vmin: float
        minimum data value to assign color, 
        default vmin = None and colorbar is adjusted automatically
    vmax: float
        maximum data value to assign color, 
        default vmax = None and colorbar is adjusted automatically
    levels: integer
        number of color levels for the contour, 
        default levels = 60
    extend: string
        specififies in which direction the colorscale should be extended, 
        default extend = 'both', other options: 'min', 'max', None
    latmin: float
        miniumum latitude, 
        default latmin = -90
    latmax: float   
        maximum latitude, 
        default latmax = None adjusts automatically
    ylocs: list of floats
        indicates where latitude labels should be placed, 
        default ylocs = = [-60, -70, -80]
    ycolor: TODO: type
        color of latitude labels, 
        default ycolor = None, for dark background, 'lightgrey' is recommended
    circ: bool 
        if True plots a circle as boundary of the plot, 
        default circ = True
    landcolor: string
        matplotlib color for continent drawn with cartopy, 
        default landcolor = 'whitesmoke'
    title: string
        title of the (sub)plot, 
        default title = None
    add_colorbar: bool
        if true plots a colorbar


    Returns
    -------
    fig: matplotlib.figure.Figure, 
    ax: plt.Axes 
    
        where the plot has been added to
    """
    if circ:
        ax.set_boundary(circle(), transform = ax.transAxes)
    if latmin is None:
        latmin = np.min(np.array(lat))
    if latmax is None:
        latmax = np.max(np.array(lat))

    cp = ax.contourf(lon, lat, data, levels,transform=ccrs.PlateCarree(), cmap = cmap,
                     vmin = vmin, vmax = vmax, extend = extend)
    if add_colorbar:
        fig.colorbar(cp, ax = ax)

    # --- robust extent handling ---
    lon_arr = np.asarray(lon)
    lat_arr = np.asarray(lat)

    # get 1D lon/lat for checking if needed
    if lon_arr.ndim == 2:
        lon_check = lon_arr[0, :]
    else:
        lon_check = lon_arr

    lon_min = np.nanmin(lon_check)
    lon_max = np.nanmax(lon_check)

    # make sure latmin < latmax
    lat_lo = float(min(latmin, latmax))
    lat_hi = float(max(latmin, latmax))

    if lon_min < 0:
        ax.set_extent([-180, 180, lat_lo, lat_hi], ccrs.PlateCarree())
    else:
        ax.set_extent([0, 360, lat_lo, lat_hi], ccrs.PlateCarree())
        
    ax.add_feature(cf.LAND, facecolor = landcolor)
    ax.add_feature(cf.COASTLINE)
    gl = ax.gridlines(crs = ccrs.PlateCarree(), draw_labels = True, ylocs = ylocs, zorder = 30)
    if is_color_like(ycolor):
        gl.ylabel_style = {'color':ycolor}
    ax.set_title(title)

    return fig, ax
