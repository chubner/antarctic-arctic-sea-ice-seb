"""
Contains all constants used for calculations
"""

sigma = 5.670374419e-8 #W/m²K⁴ Stefan-Boltzmann-Konstante
k = 0.40 #von Kármán constant
R_d = 287 #J/(kg*K) gas constant for dry air after Wallace and Hobbs 2006
R = 8.31447 #J/(mol*K) universal gas constant after Andreas 2005
T_0 = 273.15 #0°C = 273.15K Nullpunkt
p_0 = 1013.25 #mbar = hPa standard sea level pressure
g = 9.81 #m/s^2 strictly not valid at poles
rho_ice = 910 #kg/m³ after Timco and Frederking 1996
rho_snow = 300 #kg/m³ at surface, after van den Broeke 2008
epsilon_snow = 0.97 #emissivity of snow, after Lecomte 2011, ECMWF uses 0.98
epsilon_ocean = 0.98 #emissivity of ocean water, after Konda 1994, TODO: check for better source (polar ocean, wind speed...), ECMWF uses 0.99
albedo_snow = 0.8 #taken from Massom 2001 #0.82 gerechnet aus Datensatz für ein Beispiel
albedo_water = 0.07 #taken from Massom 2001, does not account for the angular dependency, Haumann 2020 choose 0.06
L_0 = 334e3 #J/kg latent heat of fusion (fresh water), after Lecomte 2011 and Andreas 2005 # 333.5 after Mellor 1977
L_ice = L_0 #simple first assumption: latent heat of melting sea ice same as fresh water
L_sub = 2.84e6 #J/kg latent heat of sublimation after van den Broeke 1997 # 2838e3 after Mellor 1977
L_sub_calc = 2834000 #J/kg for T in [-3,3]
L_ev = 2.50e6 #J/kg latent hat of evaporation at 0°C https://www.engineeringtoolbox.com/water-properties-d_1573.html TODO: better source!
c_pa = 1.0035e3 #J/(kg*K) heat capacity of air Wikipedia, dry air 0°C
c_pv = 1.859e3 #engeneering toolbox https://www.engineeringtoolbox.com/water-vapor-d_979.html 
c_pa_calc = 1005.6 #J/(kg*K) for T in (-5,5), dry air
c_p_water = 4.184e3 #https://www.e-education.psu.edu/earth103/node/1005
c_p_ice = 2.008e3 #https://www.e-education.psu.edu/earth103/node/1005
c_p_snow = 2100 #J/(kg*K) after Lecomte 2011 #sehr komischer Wert 878 #https://www.e-education.psu.edu/earth103/node/1005
c_s = 0.001 #bulk transfer coefficient for heat from lecture notes
c_L = 0.001 #bulk transfer coefficient for vapor from lecture notes
c_L_sub = 0.0019 #open area, after Zhang 2004
c_s_sub = c_L_sub #after Zhang 2004
c_s_ev = 0.0018 #after Andreas and Murphy 1986 fpr small fetches, 0.001 otherwise
c_L_ev = c_s_ev #after Andreas and Murphy 1986
Mmol_water = 18.0153e-3 #kg/mol after NIST https://webbook.nist.gov/cgi/cbook.cgi?ID=C7732185&Mask=7&Type=JANAFG&Table=on#JANAFG
Mmol_air = 28.9644e-3 #kg/mol after Andreas 2005
sperh = 3600 #seconds per hour

#roughness lengths over sea ice
z_T_eff_AA_young = 2.2e-4  #m after Weiss 2011 ## for Antarctica
z_T_eff_AA_pack = 1.8e-5 #m after Weiss 2011
z_0_eff_AA_young = 4.5e-4 #m after Weiss 2011
z_0_eff_AA_pack = 4.1e-3 #m after Weiss 2011
z_0_Schröder = 5e-4 #m after Schröder 2003  ## mean over wide range of sea ice conditions, data from Arctic
z_T_Schröder = 1e-8 #m after Schröder 2003
z_q_Schröder = 1e-7 #m after Schröder 2003
z_0_Schröder_Fram = 3e-3 #m after Schröder 2003 in Fram strait
z_T_Schröder_Fram = 3e-9 #m after Schröder 2003 in Fram strait
z_q_Schröder_Fram = 1e-8 #m after Schröder 2003 in Fram strait
z_T_Gryanik = 5.4e-4 #m after Gryanik 2020 for stability functions
z_0_Gryanik = 7.7e-4 #m after Gryanik 2020

z_T = z_T_Gryanik
z_0 = z_0_Gryanik
C_DN10_calc = 0.0018
C_TN210_calc = 0.0021

C_DN10 = 1.9e-3 #+-0.8e-3 m  after Schröder 2003
C_HN10 = 0.9e-3 #+-0.3e-3 m after Schröder 2003
C_EN10 = 1.0e-3 #+-0.2e-3 m after Schröder 2003
Pr_0 = 1 #usually chosen in literature, sometimes also 0.98
