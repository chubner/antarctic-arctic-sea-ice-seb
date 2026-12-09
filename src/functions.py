"""
Contains all functions needed to calculate heat balances

Functions
---------
pref_heating: calculates the prefactor for heating a substance by a temperature difference
u_eff_r_stable: calculate effective wind speed for stable stratification after Andreas 2010
u_eff_r_unstable: calculates effective windspeed for unstabel conditions after Andreas 2010
trans_conv: calculates the transfer function for convective (sensible) heat flux across a boundary, 
     e.g. water to air 
trans_lat: calculates the transfer function for latent heat flux across a boundary, 
     e.g. water to air. 
long_wave: calculates the long wave emission or absorption of a black or grey body 
     after Stephan-Boltzmann's law
rho_seawater: Calculates the density of seawater after Andreas 2005 following Gill 1982
freezing_point: Calculates the freezingpoint of (sea)water after Andreas 2005 following Kester 1974
virtual_temperature: calculates the virtual temperature after Andreas 2005
rho_air: calculates the density of air using e_v
     following Wallace and Hobbs 2006, "Atmospheric Science: An Introductory Survey", p. 67
rho_air_Andreas: calculates density of air using q
     following Andreas 2005, 
     "Handbook of Physical Constants and Functions for Use in Atmospheric Boundary Layer Studies"
rh: calculates the relative humidity as ratio of vapour pressure and saturation vapor pressure. 
    General formula that can be also found in Andreas 2005.
q: calculates specific humidity (mass vapour/mass moist air) after Andreas 2005
specific_humidity_from_T: calculates specific humidity directly from temperature
e_v_from_q: calculates the vapour pressure in mbar given a specific humidity, 
     inversion of function q
e_v_Gil: calculate saturation vapor pressure in mbar of pure water over a plane water surface. 
     Optionally, also the vapor pressure over ice can be calculated. After Gill 1982.
e_v_Andreas: calculates the vapor pressure in mbar or Pa over water surfaces (ice, ocean...)
     After Andreas 2005 following Buck 1981
c_p_ma: calculates the specific heat capacity of moist air, technically only valid above 0°C
c_p_ma_Andreas: calculates specific heat of moist air after Andreas 2005 
     for turbulent flux calculations
c_pa: calculates specific heat of dry air after Andreas 2005 following data from Hilsenrath 1960
c_pv: calculates the specific heat capacity of water vapour after NIST
c_p_seawater: calculates specific heat of seawater after Andreas 2005
      following Gill 1982 and Millero 1973
c_p_ice: calculates specific heat of ice after Andreas 2005 following Murphy 2005
c_p_ice_Mellor: calculates the specific heat of ice with a certain impurity after Mellor 1977
    following Dickinson and Osborne 1915
L_ev: calculates latent heat of vaporization (evaporation) of freshwater after Andreas 2005 following Fleagle 1980
L_sub: calculates latent heat of sublimation of freshwater ice/snow after Andreas 2005 following Fleagle 1980
u: calculates the wind speed at height z given the windspeed at reference height z_ref. 
    After Andreas and Murphy 1986. Accurate at neutral stability only.
C_DN10: calculates neutral drag coefficient at 10m height over sea ice of given concentration after Andreas 2010
C_DNz: calculates the neutral drag coefficient at height z given the neutral drag coeffcient at 10m height, 
       after Andreas and Murphy 1986.
C_TNz: calculates the transfer coefficient for heat (sensible or latent, different ratio) 
       given the drag coefficient for neutral stability, after Andreas and Murphy 1986.
C_TNrurT: calculates the transfer coefficient for heat (sensible or latent, different roughness lengths) 
       given the roughness lenths and the meteorological measurement heights, after Andreas and Murphy 1986
C_TN_ratio2: calculates the transfer coefficient for heat (sensible or latent, different ratios)
    given the drag coefficient for neutral stability for different meteorological
    measurement heights after Andreas and Murphy 1986
Ri_b: calculates the bulk Richardson number after Gryanik 2020 
Ri_b_Pr: calculates the equivalent bulk Richardson number after Gryanik 2020
prefactor_stability_correction: calculates the prefactor for the stability correction functions 
    after Gyranik 2020
stability_correction_momentum: calculates the stability correction function for momentum 
    as applied for the drag coefficient
    for stable atmospheric conditions after Gryanik 2020
stability_correction_heat: calculates the stability correction function for heat 
    as applied for the heat transfer coefficient
    for stable atmospheric conditions after Gryanik 2020
stability_correction_unstable: calculates the stability correction for unstable conditions
    for the drag and the heat transfer coefficient
     after Louis 1979
stability_correction_all_conditions: calculates the stability correction for all conditions 
    using the previously defined functions of bulk Richardson number and stability corrections
albedo_open_water: calculates the ground albedo for open water area and direct parallel radiation
        as a function of the solar zenith angle after Taylor 1996 
        following ECMWF2016-ifs documentation cy41r2
mu_solar_zenith_angle: calculates the cosine of the solar zenith angle by 
     correcting for the curvature of the earth after ECMWF2026-ifs documentation cy41r2
albedo_snow: calculates the albedo of snow after some time after snowfall, 
    either for melting or non melting case
    after ECMWF2016-ifs documentation cy41r2
pref_i: calculates the prefactor that any sea ice bottom melt function has to be multiplied with 
     given a sea ice concentration
"""
import warnings
import numpy as np
import src.constants as cn

def pref_heating(h:float, rho:float = 300, c_p:float = 2.12e3)->float:
    """
    calculates the prefactor for heating a substance by a temperature difference DeltaT:
    required heat per area Q[J]/A[m^2] = pref_heating[J/(m^2*K)]*DeltaT[K]

    Parameters:
    -----------
    h: float
            thickness of snow layer exposed to heating/melting in m
    rho: float
            density of the medium in kg/m^3, 
            default rho = 300 (snow)
    c_p: float
            specific (isobaric) heat capacity in J/(kg*K),
            default c_p = 2.12e3 (snow/ice)
    
    Returns:
    --------
    float
        heating prefactor in J/(m^2*K)
    """

    return h*rho*c_p

def u_eff_r_stable(u_r:float)->float:
    """
    calculate effective wind speed for stable stratification after Andreas 2010

    Parameters
    ----------
    u_r: float
          wind speed at reference (e.g. 10m) height in m/s

    Return
    ------
    effective wind speed in m/s
    """
    s_r = u_r + 0.5/np.cosh(u_r)

    return s_r

def u_eff_r_unstable(u_r:float, T_va:float, T_vs:float, z_0:float = cn.z_0, g:float = cn.g, drag_ratio = 0.74)->float:
    """
    calculate effective wind speed for unstable stratification after Andreas 2010 
    using substitutions by Louis 1979

    Parameters
    ----------
    u_r: float
          wind speed at reference (e.g. 10m) height in m/s
    T_va: float
            virtual temperature in K of the air at measurement height
    T_vs: float
            virtual temperature in K at the surface
    z_0: float
            roghness length in m for momentum transfer
            default z_0 = cn.z_0
    g: float
        location acceleration in m/s^2
        default g = cn.g = 9.81 m/s
    drag_ratio: float
        ratio of drag coeff for momentum and heat in neutral limit
        default drag_ratio = 0.74 after Businger 1971, also taken by Louis 1979

    Return
    ------
    effective wind speed in m/s
    """
    pref = 1.25**2 * (600/(drag_ratio*5.3))**(2/3)
    beta_omega2 = pref*g*z_0**(1/3) * (T_va-T_vs)/T_va
    s_r = np.sqrt(u_r**2 + beta_omega2)

    return s_r

def trans_conv(u_r:float,
               rho_air:float = 1.293, c_p:float = 1.0035e3, c_s:float= 0.001)->float:
    """
    Calculates the transfer function for convective (sensible) heat flux across a boundary, 
    e.g. water to air. Commonly used, e.g. Andreas 2010.
    The total heat flux F_conv is given by 
    F_conv [W/m²] = trans_conv*(T_1-T_2),
    where (T_1-T_2) [°C or K] is the temperature difference across the boundary.

    Parameters
    ----------
    u_r: float
          wind speed at reference (e.g. 10m) height in m/s, also u_eff_r
    rho_air: float
          (measured) density of air in kg/m³,
          default value rho_air = 1.293
    c_p: float
          specific heat capacity (isobaric) in J/(kg*K), 
          default value c_p = 1.0035e3
    c_s: float
          bulk transfer coefficient for sensible heat flux, dimensionless,
          default value c_s = 0.001
    
    Returns
    -------
    float: transfer function in W/(m²*K)
    """
    return rho_air*c_p*c_s*u_r

def trans_lat(u_r:float,
              rho_air:float = 1.293, L:float=2.5e6, c_L:float=0.001)->float:
    """
    Calculates the transfer function for latent heat flux across a boundary, 
    e.g. water to air. Commonly used, e.g. Andreas 2010
    The total heat flux F_lat is given by 
    F_lat [W/m²] = trans_lat*(q_s-q),
    where (q_s-q) (dimensionless) is the difference of 
    the specific humidities at saturation (q_s) 
    and measured conditions (q).

    Parameters
    ----------
    u_r: float
          wind speed at reference height (e.g. 10m) in m/s, also u_eff_r
    rho_air: float
          (measured) density of air in kg/m³, 
          default value rho_air = 1.293
    L: float
          latent heat of the phase change in J/(kg*K), 
          default value L = 2.5e6 (= latent heat of evaporization of water at 0°C)
    c_L: float
          bulk transfer coefficient for latent heat flux, dimensionless, 
          default value c_s = 0.001
    
    Returns
    -------
    float: transfer function in W/m²
    """
    return rho_air*L*c_L*u_r

def long_wave(T_C:float, 
       epsilon1:float=1.0, epsilon2:float=1.0)->float:
    """
    Calculates the long wave emission or absorption of a black or grey body
    after Stephan-Boltzmann's law
    
    Parameters
    ----------
    T_C: float
          temperature in °C of the emitting body
    epsilon1: float
          emissivity of emitting body, 
          default epsilon1=1 (black body)
    epsilon2: float
          absorptivity (= emissivity, often),
          default epsilon2=1 (black body)

    Returns
    -------
    float: long wave energy/heat flux in W/m²
    """
    T = T_C + cn.T_0 #convert temperature in °C to absolute temperature in K
    return epsilon1*epsilon2*cn.sigma*T**4

def rho_seawater(T:float = 0, S:float = 35, SI:bool = False)->float:
    """
    Calculates the density of seawater after Andreas 2005 following Gill 1982

    Parameter
    ---------
    T: float
        temperature in °C if SI = False or K if SI = True
        default T = 0 (°C, normal temperature)
    S: float
        salinity in psu
        default S = 35 (standard sea water)
    SI: bool
        unit setter, True if variables are given in SI units
        default SI = False

    Returns
    -------
    density in kg/m^3
    """
    if SI:
        T_C = T - cn.T_0
    else: 
        T_C = T
    a0 = 999.842594
    a1 = 0.06793952
    a2 = -0.00909529
    a3 = 0.0001001685
    a4 = -0.000001120083
    a5 = 0.000000006536332
    b0 = 0.824493
    b1 = -0.0040899
    b2 = 0.000076438
    b3 = -0.00000082467
    b4 = 0.0000000053875
    c0 = -0.00572466
    c1 = 0.00010227
    c2 = -0.0000016546
    d0 = 0.00048314
    rho_T = a0 + a1*T_C + a2*T_C**2 + a3*T_C**3 + a4*T_C**4 + a5*T_C**5
    rho_T_S = rho_T + S*(b0 + b1*T_C + b2*T_C**2 + b3*T_C**3 + b4*T_C**4) + (S**(3/2))*(c0 + c1*T_C + c2*T_C**2) + d0*S**2
    return rho_T_S

def freezing_point(S:float, SI:bool = False)->float:
    """
    Calculates the freezingpoint of (sea)water after Andreas 2005 following Kester 1974

    Parameter
    ---------
    S: float
        salinity in psu between [1, 40]
        default S = 35 (standard sea water)
    SI: bool
        unit setter, True if variables are returend in SI units
        default SI = False

    Returns
    -------
    freezing point in K if SI = True or °C if SI = False
    """
    T_f_C = -0.0137 - 5.1990e-2*S - 7.225e-5*S**2
    if SI:
        T_f = T_f_C + cn.T_0
    else:
        T_f = T_f_C

    return T_f

def virtual_temperature(T:float, q:float, SI:bool = False)->float:
    """
    calculates the virtual temperature after Andreas 2005

    Parameter
    ---------
    T: float
        (air) temperature in K if SI, in °C else
    q: float
        specific humidity (kg/kg, dimensionless)
    SI: bool
        unit setter, True if in- and output temperature are in K, 
        False if in- and output temperatures are in °C
        default SI = False

    Returns
    -------
    float: virtual temperature (in °C if SI = False, in K if SI = True)
    """
    if SI:
        T_K = T
        T_v = T_K*(1+0.608*q)
    else:
        T_K = T + cn.T_0
        T_v = T_K*(1+0.608*q) - cn.T_0 #return in °C
    return T_v

def rho_air(T_C:float = 0, p:float = 1013.25, e_v:float = 0, mwr = 0.622)->float: # T in K

    """
    Calculates the density of air 
    following Wallace and Hobbs 2006, "Atmospheric Science: An Introductory Survey", p. 67

    Parameters
    ----------
    T_C: float
          temperature in °C, 
          default T_C = 0 (normal temperature)
    p: float
          pressure in mbar = hPa, 
          default p = 1013.15 (normal pressure)
    e_v: float
          water vapour pressure in mbar = hPa, 
          default e_v = 0 (dry air)
    mwr: float
          mass to weight ratio, 
          default mwr = R_d/R_v = 0.622 for water vapour

    Returns
    -------
    float: density of air in kg/m³ 
    """
    T = T_C + cn.T_0 #absolute temperature in Kelvin
    p_Pa = p*100
    rho = p_Pa/(cn.R_d*T) * (1-(e_v/p)*(1-mwr))
    return rho

def rho_air_Andreas(T:float = 0, p:float = 1013.25, q:float = 0, T_v = None, SI:bool = False)->float:
    """
    Calculates density of air
    following Andreas 2005, 
    "Handbook of Physical Constants and Functions for Use in Atmospheric Boundary Layer Studies"

    Parameters
    ----------
    T: float
        temperature in °C (if SI = False) or K (if SI = True)
        default T = 0 (°C, normal temperature)
    p: float
        pressure in mbar (if SI = False) or Pa (if SI = True)
        default p = 1013.15 (mbar, normal pressure)
    q: float
        specific humidity in kg(vapor)/kg(air)
        default q = 0 (dry air)
    T_v: float
        virtual temperature in °C (if SI = False) or K (if SI = True)
        default T_v = None, it will be internally calculated
    SI: bool
        unit setter, True if variables are given in SI units
        default SI = False

    Returns
    -------
    float: density of air in kg/m³ 
    """
    if SI: #check whether parameters are in SI units
        if T_v is None:
            T_v_K = virtual_temperature(T,q,SI=True)
        else:
            T_v_K = T_v
        p_Pa = p
    else: #if not, T is assumed in °C and p in mbar
        if T_v is None:
            T_K = T + cn.T_0
            T_v_K = virtual_temperature(T_K,q,SI=True)
        else:
            T_v_K = T_v + cn.T_0
        p_Pa = p*100
    rho_a = cn.Mmol_air*p_Pa/(cn.R*T_v_K)
    return rho_a

def rh(e_v:float, e_v_sat:float)->float:
    """
    Calculates the relative humidity 
    as ratio of vapour pressure and saturation vapor pressure. 
    General formula that can be also found in Andreas 2005.
    e_v and e_v_sat must have the same units.

    Parameters
    ----------
    e_v: float
          water vapour pressure in mbar = hPa or Pa, same unit as e_v_sat
    e_v_sat: float
          saturation vapour pressure in mbar = hPa or Pa, same unit as e_v

    Returns
    -------
    float: relative humidity, dimensionless
    """
    return e_v/e_v_sat

def q(e_v:float,
      p:float = 1013.25, mwr:float = 0.622)->float:
    """
    Calculates the specific humidity (mass vapour/mass moist air) 
    given the vapour pressure. General formula that can be also found in Andreas 2005.
    e_v and p must have the same units

    Parameters
    ----------
    e_v: float
          water vapour pressure in mbar = hPa or Pa, same unit as p
    p: float
          pressure in mbar = hPa or Pa, same unit as e_v, 
          default p = 1013.15 (normal pressure)
    mwr: float
          mass to weight ratio, 
          default mwr = R_d/R_v = 0.622 for water vapour

    Returns
    -------
    float: specific humidity, dimensionless
    """

    spec_hum = e_v*mwr/(p-(1-mwr)*e_v)

    return spec_hum

def specific_humidity_from_T(T:float, S:float = 0, p:float = 1013.25, ice:bool = True, SI:bool = False)->float:
    """
    Calculates the specific humidity (mass vapour/mass moist air) 
    directly from the temperature derived from Andreas 2005.
    
    Parameter:
    ----------
    T: float
        temperature in °C (SI = False) or K (SI = True)
    S: float
        salinity in psu, e.g 0 for snow/freshwater, 8 for sea ice, 35 for ocean water
        default S = 0
    p: float
        pressure in mbar (SI = False) or Pa (SI = True)
        default S = 1013.25 (standard pressure in mbar)
    ice: bool
        defines the coefficients of the formula depending on the surface type (ice or water)
        default ice = True
    SI: bool
        unit setter, if True, T and p are given in SI units
        default SI = False


    Returns:
    --------
    float: specific humidity, dimensionless (kg water vapour / kg air)
    """
    if ice == False:
        coeffs = {'q0':3.768e-3,'b0':0.9965, 'c1':17.502, 'c2':240.97, 'c10':-4781, 'c20':-32.18}
    else:
        coeffs = {'q0':3.769e-3,'b0':0.9958, 'c1':22.452, 'c2':272.55, 'c10':-6133, 'c20':-0.6000}
    if SI: #T in K, p in Pa
        q = (1-0.000537*S)*(1+coeffs['b0']*(1-p/101325))*coeffs['q0']*np.exp((coeffs['c10']+ coeffs['c1']*T)/(coeffs['c20']+T))
    else: #T in °C, p in mbar=hPa
        q = (1-0.000537*S)*(1+coeffs['b0']*(1-p/1013.25))*coeffs['q0']*np.exp((coeffs['c1']*T)/(coeffs['c2']+T))
    return q

def e_v_from_q(q:float,
               p:float = 1013.25, mwr:float = 0.622)->float:
    """
    Calculates the vapour pressure in mbar given a specific humidity, inversion of function q

    Parameter:
    ----------
    q: float
          specific humidity, dimensionless
     p: float
          pressure in mbar = hPa, 
          default p = 1013.15 (normal pressure)
     mwr: float
          mass to weight ratio,
          default mwr = R_d/R_v = 0.622 for water vapour

     Returns
     -------
     float: vapour pressure in mbar = hPa 
     """

    e_v = q*p / (mwr + (1-mwr)*q)

    return e_v

def e_v_Andreas(T:float = 0, S:float = 0, p:float = 1013.25, ice:bool = False, SI:bool = False)->float:
    """
    Calculates saturation vapor pressure over water surfaces
    after Andreas 2005, 
    "Handbook of Physical Constants and Functions for Use in Atmospheric Boundary Layer Studies"
    following Buck 1981

    Parameters
    ----------
    T: float
        temperature in °C (if SI = False) or K (if SI = True)
        default T = 0 (°C, normal temperature)
    S: float
        salinity in psu, use e.g 35 for ocean water and 8 for sea ice
        default S = 0 (fresh water)
    p: float
        pressure in mbar (if SI = False) or Pa (if SI = True)
        default p = 1013.15 (mbar, normal pressure)
    ice: bool
        distinguishes between liquid water and ice
        default ice = False (liquid water)
    SI: bool
        unit setter, True if variables are given in SI units
        default SI = False

    Returns
    -------
     float: vapour pressure in mbar = hPa (SI = False) or Pa (SI = True)
    """
    if SI: #check whether parameters are in SI units
        T_C = T - cn.T_0
        p_mbar = p/100
    else: #if not, T is assumed in °C and p in mbar
        T_C = T
        p_mbar = p
    if ice: #pure ice or snow
        e_sat_T = 6.1115*(1.0003 + 4.18e-6*p_mbar)*np.exp(22.452*T_C/(272.55+T_C))
    else:
        e_sat_T = 6.1121*(1.0007 + 3.46e-6*p_mbar)*np.exp(17.502*T_C/(240.97+T_C))
    e_sat_T_S_mbar = e_sat_T*(1-0.000537*S)

    if SI: #return in Pa
        e_sat_T_S = e_sat_T_S_mbar*100 #1mbar = 1hPa = 100Pa
    else: # return in mbar = hPa
        e_sat_T_S = e_sat_T_S_mbar

    return e_sat_T_S

def e_v_Gill(T_C:float, 
            S:float = None, p:float = 1013.25, 
            aircorrection:bool = True, salt:bool = True, ice:bool = False, 
            derivative:bool = False, second:bool= False) -> float: #this line is for derivatives
    """
    Calculate saturation vapor pressure in mbar of pure water over a plane water surface. 
    Optionally, also the vapor pressure over ice can be calculated.
    Also, the temperature derivatives can be calculated. 
    From Gill 1982.

    Parameters
    ----------
    T_C: float
          water temperature in °C within [-40°C, 40°C]
    p: float
          pressure in milibar, 
          default is 1013.25.
    aircorrection: bool
          enables aircorrection prefactor,
          default aircorrection = True.
    salt: bool
          enables saltorrection prefactor reducing pressure by 2%,
          default salt = False.
    ice: bool
          enables calculation of vapour pressure of pure water above ice, -40°C < T_C < 0,
          default ice = False.
    derivative: bool
          enables calculation of derivative with respect to T_C,
          default derivative = False
    second: bool
          enables calculation of second derivative with respect to T_C,
          default second = False.
    
    Returns:
    --------
    float: saturation vapor pressure in mbar. Correct to 1 part in 500.
    """
    c1 = 0.7859
    c2 = 0.03477
    c3 = 0.00412

    i = 0.00422
    icefac = 10**(i*T_C)#ice correction factor
    dicefacdT = icefac*i*np.log(10)
    d2icefacdT2 = dicefacdT*i*np.log(10)

    pv = 10**((c1 + c2 * T_C) / (1 + c3 * T_C))     
    dpvdT = np.log(10)*pv*(c2-c1*c3)/(1+c3*T_C)**2
    d2pvdT2 = np.log(10)*dpvdT*(c2-c1*c3)/(1+c3*T_C)**2 - 2*c3*np.log(10)*pv*(c2-c1*c3)/(1+c3*T_C)**3
    f = 1+10**(-6)*p*(4.5+0.0006*T_C**2) #air correction factor
    dfdT = 2*10**(-6)*p*0.0006*T_C
    d2fdT2 = 2*10**(-6)*p*0.0006

    if ice:   
        d2pvdT2 = d2pvdT2*icefac + 2* dpvdT*dicefacdT + pv*d2icefacdT2    
        dpvdT = dpvdT*icefac + pv*dicefacdT
        pv = pv*icefac
    else:
        pass
    
    if aircorrection:
        if derivative:
            if second is False:
                ret = dfdT*pv + f*dpvdT
            else:
                ret = d2fdT2*pv + dfdT*dpvdT + dfdT*dpvdT + f*d2pvdT2
        else:
            ret = f*pv
    else:
        if derivative:
            if second is False:
                ret = dpvdT
            else:
                ret = d2pvdT2       
        else:
            ret = pv

    if salt: #correction for saltwater by Kraus 1972 p.46 cited in Gil 82
        ret = 0.98*ret
    else:
        pass

    return ret

def c_p_ma(p:float, e_v:float, c_pv:float=1.9e3, c_pa:float = 1.0035e3,mwr:float = 0.622)->float:
    """
    Calculates the specific heat capacity of moist air, technically only valid above 0°C
    after the Nelson 1980 equation from Tsilingiris 2018, valid for low humidities

    Parameters
    ----------
    p: float
          atmospheric pressure in mbar = hPa
    e_v: float
          vapor pressure in mbar = hPa
    c_pv: float
          specific heat capacity of water vapour
    c_pa: float
          specific heat capacity of dry air
    mwr: float, mass to weight ratio 
          default mwr = R_d/R_v = 0.622 for water vapour

    Returns
    -------
    float: specific heat in J/(kg*K)
    """

    c_pm = c_pa + mwr*(e_v/(p-e_v))*c_pv

    return c_pm

def c_p_ma_Andreas(q:float = 0, c_pa:float = 1.0035e3)->float:
    """
    Calculates specific heat of moist air after Andreas 2005
    for the purpose of sensible and latent heat flux calculations
    of the form H = rho_air*c_p_ma*()

    Parameter
    ---------
    q: float
        specific humidity (kg vapor/kg air)
        default = 0 (dry air)
    c_pa: bool
        specific heat capacity of dry air in J/(kg*K)
        default c_pa = 1.0035e3 J/(kg*K) at 0°C

    Returns
    -------
    specific heat of dry air in J/(kg*K)
    """
    c_p_ma = c_pa*(1+0.85*q)

    return c_p_ma

def c_pv(T_C:float, type_c:str = 'specific')->float:
    """
    Calculates the heat capacity of water vapour 
    after NIST https://webbook.nist.gov/cgi/cbook.cgi?ID=C7732185&Mask=7 
    after the Shomate Equation, technically only valid above 500K, 
    values below 0°C get increasingly bad

    Parameters
    ----------
    T_C: float
         temperature in °C
    type_c: string
         either 'specific' or 'molar', default type = 'specific'

    Returns
    -------
    float: specific heat capacity of water vapour in J/(mol*K) 
    if typec = 'molar' or in J/(kg*K) if type_c = 'specific'
    """

    A = 30.09200
    B = 6.832514
    C = 6.793435
    D = -2.534480
    E = 0.082139

    t = (T_C + cn.T_0)/1000

    c_pv_mol = A + B*t + C* t**2 + D*t**3 + E/t**2

    if type_c == 'specific':
        return c_pv_mol/cn.Mmol_water
    elif type_c == 'molar':
        return c_pv_mol
    else:
        raise NameError(type + 'is not a valid type, try specific or molar')

def c_pv_Andreas(T:float, SI:bool = False)->float:
    """
    Calculates specific heat of Water Vapor after Andreas 2005 following Reid 1987 #TODO:check formula

    Parameter
    ---------
    T: float
        temperature in °C (if SI = False) or K (if SI = True)
        default T = 0 (°C, normal temperature)
    SI: bool
        unit setter, True if variables are given in SI units
        default SI = False

    Returns
    -------
    float: specific heat of dry air in J/(kg*K)
    """
    if SI:
        T_C = T - cn.T_0
    else:
        T_C = T
    c_pv = 1858 + 0.3820*T_C + 4.220e-4*T_C**2 - 1.996e-7*T_C**3

    return c_pv 

def c_pa(T:float, SI:bool = False)->float:
    """
    Calculates specific heat of dry air after Andreas 2005 following data from Hilsenrath 1960

    Parameter
    ---------
    T: float
        temperature in °C (if SI = False) or K (if SI = True)
        default T = 0 (°C, normal temperature)
    SI: bool
        unit setter, True if variables are given in SI units
        default SI = False

    Returns
    -------
    float: specific heat of dry air in J/(kg*K)
    """
    if SI:
        c_da = 1030.15 - 0.19694*T + 0.000392*T**2
        #T_C = T - cn.T_0
    else:
        #T_C = T
        c_da = 1005.60 + 0.017211*T + 0.000392*T**2

    return c_da

def c_p_seawater(T:float = 0, S:float = 35, SI:bool = False)->float:
    """
    calculates specific heat of seawater at constant pressure after Gill 1982 and Millero 1973

    Parameter
    ---------
    T: float
        temperature in °C (if SI = False) or K (if SI = True)
        default T = 0 (°C, normal temperature)
    S: float
        salinity in psu from 0 to 40
        default S = 35
    SI: bool
        unit setter, True if variables are given in SI units
        default SI = False

    Returns
    -------
    float: specific heat of seawater in J/(kg*K)
    """
    if SI:
        T_C = T - cn.T_0
    else:
        T_C = T
    c_p_water = 4217.4 - 3.720283*T_C + 0.1412855*T_C**2 - 2.654387e-3*T_C**3 + 2.093236e-5*T_C**4
    c_p_sw = c_p_water + S*(-7.6444 + 0.10728*T_C - 1.384e-3*T_C**2) + S**(3/2)*(0.177 - 4.08e-3*T_C + 5.35e-5*T_C**2)
    return c_p_sw

def c_p_ice(T:float = 0, SI:bool = False)->float:
    """
    calculates specific heat of ice after Andreas 2005 following Murphy 2005
    which should also hold for ice (see Mellor 1977)

    Parameter
    ---------
    T: float
        temperature in °C (if SI = False) or K (if SI = True)
        default T = 0 (°C, normal temperature)
    SI: bool
        unit setter, True if variables are given in SI units
        default SI = False
    Returns
    -------
    float: specific heat of ice in J/(kg*K)
    """
    if SI:
        T_K = T 
    else:
        T_K = T + cn.T_0
    c_p_i = -114.19 + 8.1288*T_K + 3.421*T_K*np.exp(-1*(T_K/125.1)**2)

    return c_p_i

def c_p_ice_Mellor(T:float = 0, d:float =0, SI:bool = False)->float:
    """
    calculates the specific heat of ice with a certain impurity after Mellor 1977
    following Dickinson and Osborne 1915

    Parameter
    ---------
    T: float
        temperature in °C (if SI = False) or K (if SI = True)
        default T = 0 (°C, normal temperature)
    d: float
        initial freezing temperature in °C (if SI = False) or K (if SI = True)
        default T = 0 (°C)
    SI: bool
        unit setter, True if variables are given in SI units
        default SI = False
    Returns
    -------
    float: specific heat of ice in J/(kg*K)
    """
    if SI:
        T_C = T - cn.T_0
        d_C = d - cn.T_0
    else: 
        T_C = T
        d_C = d
    c_p_JgK = 4.1868*(0.5057 + 0.001863*T_C - 79.75*d_C/T_C**2) #in J/(g*K)
    c_p_JkgK = c_p_JgK*1000
    
    return c_p_JkgK

def L_ev(T:float = 0, SI:bool = False)->float:
    """
    calculates latent heat of vaporization (evaporation) of freshwater
    after Andreas 2005 following Fleagle 1980

    Parameter
    ---------
    T: float
        temperature in °C (if SI = False) or K (if SI = True)
        default T = 0 (°C, normal temperature)
    SI: bool
        unit setter, True if variables are given in SI units
        default SI = False
    Returns
    -------
    float: latent heat of vaporization in J/kg
    """
    if SI:
        #T_C = T - cn.T_0
        L_v = (31.2148 - 0.02274*T)*10**5
    else:
        #T_C = T
        L_v = (25.00-0.02274*T)*10**5

    return L_v

def L_sub(T:float = 0, SI:bool = False)->float:
    """
    calculates latent heat of sublimation of freshwater ice which should also hold for snow
    after Andreas 2005 following Fleagle 1980, checked with Mellor 1977

    Parameter
    ---------
    T: float
        temperature in °C (if SI = False) or K (if SI = True)
        default T = 0 (°C, normal temperature)
    SI: bool
        unit setter, True if variables are given in SI units
        default SI = False
    Returns
    -------
    float: latent heat of vaporization in J/kg
    """
    if SI:
        #T_C = T - cn.T_0
        L_s = (28.746 - 0.00149*T)*10**5
    else:
        #T_C = T
        L_s = (28.34-0.00149*T)*10**5

    return L_s

def u(z:float, u_ref:float, z_0:float, z_ref:float = 10)->float:
    """
    calculates the wind speed at height z given the windspeed at reference height z_ref. 
    After Andreas and Murphy 1986.
    Accurate at neutral stability only.

    Parameter
    ---------
    z: float
       height in m at which the wind speed shall be calculated
    u_ref: float
       windspeed in m/s at reference height, default is u_10
    z_0: float
       roughness length in m for momentum and velocity
    z_ref: float
       reference hight in m
       default z_ref = 10
    Return
    ------
    float: wind speed at height z in m/s
    """
    u_z = u_ref*np.log(z/z_0)/(np.log(z_ref/z_0))
    
    return u_z

def drag_coeffcient_neutral(z:float, z_0:float, k:float = 0.4)->float:
    """
    calculates the drag coefficient at height z at neutral conditions after
    C_DN = k^2/ln^2(z/z_0)

    Parameter
    ---------
    z: float
        height in m at which the drag coefficient should be calculated
    z_0: float
        roughness length in m for momentum transfer
    k: float
        von Kármán constant (dimensionless)
        default k = 0.4 

    Return
    ------
    float: drag coefficient at heigh z for neutral conditions
    """

    drag_coeff = (k/np.log(z/z_0))**2
    return drag_coeff

def C_DN10(f:float)->float:
    """
    calculates neutral drag coefficient at 10m height over sea ice of given concentration after Andreas 2010

    Parameter
    ---------
    f: float
       areal sea ice concentration (fraction between 0 and 1)
    Return
    ------
    float: neutral 10m drag coefficient, dimensionless
    """
    c_DN10 = 1e-3*(1.500 + 2.233*f - 2.333*f**2)

    return c_DN10

def C_DNz(z:float, C_DN10:float, k:float = 0.4)->float:
    """
    calculates the neutral drag coefficient at height z given the neutral drag coeffcient at 10m height
    after Andreas and Murphy 1986

    Parameter
    ---------
    z: float
       height in m at which the drag coeffcient should be calculated
    C_DN10: float
       neutral drag coeffcient (dimensionless) at refernce height 10m
    k: float
       von Kármán constant (dimensionless)
       default k = 0.4

    Return
    ------
    float: neutral drag coefficient at height z, dimensionless
    """
    c_DNz = C_DN10/(1-(np.sqrt(C_DN10)/k)*np.log(10/z))**2

    return c_DNz

def C_TNz(C_DNz:float, ratio:float, k:float = 0.4)->float:
    """
    calculates the transfer coefficient for heat (sensible or latent, different ratio) 
    given the drag coefficient for neutral stability after Andreas and Murphy 1986

    Parameter
    ---------
    C_DNz: float
       neutral drag coefficent (dimesionless) at height z
    ratio: float
       ratio of roughness lengths ratio = z_T/z_0 (dimensionless)
       with z_x roughness length for heat (x=T) or momentum (x=0)
    k: float
       von Kármán constant (dimensionless)
       default k = 0.4

    Return
    ------
    float: transfer coefficient for (latent or sensible) heat, dimensionless 
    """
    c_TNz = C_DNz/(1-(np.sqrt(C_DNz)/k)*np.log(ratio))

    return c_TNz

def C_TNrurT(r_u:float, r_T:float, z_0:float, z_T:float, k:float = 0.4)->float:
    """
    calculates the transfer coefficient for heat (sensible or latent, different roughness lengths) 
    given the roughness lenths and the meteorological measurement heights, 
    after Andreas and Murphy 1986

    Parameter
    ---------
    r_u: float
       height in m at which the wind speed is measured
    r_T: float
       height in m at which the (dew point) temperature is measured
    z_0: float
       roughness length in m for momentum tranfer
    z_T: float
       roughness length in m for heat (moisture) transfer
    k: float
       von Kármán constant (dimensionless)
       default k = 0.4

    Return
    ------
    float: transfer coefficient for (latent or sensible) heat, dimensionless 
    """
    c_TNz = k**2 / (np.log(r_u/z_0)*np.log(r_T/z_T))

    return c_TNz

def C_TN_ratio2(C_DNr:float, ratio_z:float, ratio_r:float = 1, k:float = 0.4)->float:
    """
    calculates the transfer coefficient for heat (sensible or latent, different ratios)
    given the drag coefficient for neutral stability for different meteorological
    measurement heights after Andreas and Murphy 1986

    Parameter
    ---------
    C_DNr: float
       neutral drag coefficent (dimesionless) at height r_u of wind measurement
    ratio_z: float
       ratio of roughness lengths ratio = z_T/z_0 (dimensionless)
       with z_x roughness length for heat (x=T) or momentum (x=0)
    ratio_r: float
       ratio r_u/r_T of measurement heights of wind (r_u) and temperature (r_T)
       default ratio_r = 1 (same measurement height), for ERA5 ratio_r = 5
    k: float
       von Kármán constant (dimensionless)
       default k = 0.4

    Return
    ------
    float: transfer coefficient for (latent or sensible) heat, dimensionless 
    """
    c_TNr = C_DNr/(1-(np.sqrt(C_DNr)/k)*(np.log(ratio_r)+np.log(ratio_z)))

    return c_TNr

def Ri_b(T_v:float, T_s:float, u:float, r_T:float, r_u:float, z_T:float, z_0:float, g:float = cn.g, SI:bool = False)->float:
    """
    calculates the bulk richardson number after Gryanik 2020 
    can handle temperatures in K and °C

    Parameter
    ---------
    T_v: float
        temperature in K or °C at height z, 
        strictly speeking virtual potential temperature 
    T_s: float
        temperature in K  or °C at surface, 
        strictly speeking virtual potential temperature 
    u: float
        wind speed at height z in m/s
    r_T: float
        height in m at which the temperature is measured
    r_u: float
        height in m at which the wind speed is measured
    z_T: float
        roughness length scale for heat in m
    z_0: float
        roughness length scale for momentum in m
    g: float
        location acceleration in m/s^2
        default g = cn.g = 9.81 m/s
    SI: bool
        unit setter, True if variable temperature is given in SI unit K
        default SI = False

    Return
    ------
    float: bulk Richardson number
    """
    if SI:
        T_v_K = T_v
    else:
        T_v_K = T_v + cn.T_0 #in before in °C
    ri_bulk = g/T_v_K * ((T_v-T_s)/(r_T-z_T)) /(u**2/(r_u-z_0)**2) #T unit for differences irrelevant

    return ri_bulk

def Ri_b_Pr(Ri_b:float, Pr_0:float)->float:
    """
    calculates the equivalent bulk richardson number after Gryanik 2020

    Parameter
    ---------
    Ri_b: float
        bulk richardson number, dimensionless
    Pr_0: float
        neutral limit turbulent Prantl number
        typical values Pr_0 = 1, Gryanik also use Pr_0 = 0.98

    Return
    ------
    float: equivalent bulk richardson numer, dimensionless
    """
    return Ri_b/Pr_0

def prefactor_stability_correction(epsilon_m:float, epsilon_t:float,
                                   return_ln:bool = False)->float|tuple:
    """
    calculates the prefactor for the stability correction functions after Gyranik 2020 eq. 54

    Parameter
    ---------
    epsilon_m: float
        roughness parameter epsilon_m = z/z_0 for momentum as
        ratio of height z and roughness length z_0 for momentum
    epsilon_t: float
        roughness parameter epsilon_t = z/z_T for heat as
        ratio of height z and roughness length z_T for heat
    return_ln: bool
        if True, natural logarithms of roughness parameters are returned as well
        default return_ln = False 
    
    Return
    ------
    float: stability correction parameter
    if return_ln = True: tuple of
        float: stability correction parameter
        float: ln(epsilon_m)
        float: ln(epsilon_t)
    """
    l_m = np.log(epsilon_m)
    l_t = np.log(epsilon_t)
    x_m = l_m + 23.50
    x_t = l_t + 16.67
    A = (x_m**5.25/(181.3*x_t**2.625)) * ((x_m**2/x_t)-l_m**2/l_t)

    if return_ln:
        return A, l_m, l_t
    else:
        return A


def stability_correction_momentum(epsilon_m:float, epsilon_t:float, Ri_bulk_Pr:float,
                                  A:float = None)->float:
    """
    calculates the stability correction function for momentum as applied for the drag coefficient
    for stable atmospheric conditions after Gryanik 2020 eq. 55.
    C_D = stability_correction_momentum * C_DN, where C_DN is the drag coeffcient at neutral conditions

    Parameter
    ---------
    epsilon_m: float
        roughness parameter epsilon_m = z/z_0 for momentum as
        ratio of height z and roughness length z_0 for momentum
    epsilon_t: float
        roughness parameter epsilon_t = z/z_T for heat as
        ratio of height z and roughness length z_T for heat
    Ri_bulk_Pr: float
        equivalent bulk richardson number 
        Ri_bulk_Pr = Ri_bulk/Pr_0 as 
        ratio of bulk richardson number and neutral limit turbulent Prantl number
    A: float
        prefactor of stability correction function, 
        if None, it will automatically call the function to calculate it
        default A = None

    Return
    ------
    float: stability correction value, dimensionless
    """
    if isinstance(Ri_bulk_Pr, (int, float)):
        if Ri_bulk_Pr <=0:
            raise ValueError('bulk Richardson number is negative referring to unstable conditions, please use another formula.')
    else: #assuming array
        if np.any(Ri_bulk_Pr <= 0):
            warnings.warn('there are negative bulk Richardson numbers, referring to unstable conditions, please use another formula.')
    if A is None:
        A, l_m, l_t = prefactor_stability_correction(epsilon_m, epsilon_t, True)
    else:
        l_m, l_t = np.log(epsilon_m), np.log(epsilon_t)

    bracket = 1 + 0.3*(l_m**2/l_t * Ri_bulk_Pr + A*Ri_bulk_Pr**3.625)
    f_m = (1+ 50.0/l_m * (bracket**(1/3) - 1))**(-2)

    return f_m

def stability_correction_heat(epsilon_m:float, epsilon_t:float, Ri_bulk_Pr:float,
                                  A:float = None, f_m:float = None)->float:
    """
    calculates the stability correction function for heat as applied for the heat transfer coefficient
    for stable atmospheric conditions after Gryanik 2020 eq. 56.
    C_T = stability_correction_momentum * C_TN, 
    where C_TN is the heat transfer coefficient at neutral conditions

    Parameter
    ---------
    epsilon_m: float
        roughness parameter epsilon_m = z/z_0 for momentum as
        ratio of height z and roughness length z_0 for momentum, dimensionless
    epsilon_t: float
        roughness parameter epsilon_t = z/z_T for heat as
        ratio of height z and roughness length z_T for heat, dimensionless
    Ri_bulk_Pr: float
        equivalent bulk richardson number, dimensionless
        Ri_bulk_Pr = Ri_bulk/Pr_0 as 
        ratio of bulk richardson number and neutral limit turbulent Prantl number
    A: float
        prefactor of stability correction function, dimensionless
        if None, it will automatically call the function to calculate it
        default A = None
    f_m: stability correction momentum, dimensionless
        if None, it will automatically call the function to calculate it
        default f_m = None

    Return
    ------
    float: stability correction value, dimensionless
    """
    if isinstance(Ri_bulk_Pr, (int, float)):
        if Ri_bulk_Pr <=0:
            raise ValueError('bulk Richardson number is negative referring to unstable conditions, please use another formula.')
    else: #assuming array
        if np.any(Ri_bulk_Pr <= 0):
            warnings.warn('there are negative bulk Richardson numbers, referring to unstable conditions, please use another formula.')
    if A is None:
        A, l_m, l_t = prefactor_stability_correction(epsilon_m, epsilon_t, True)
    else:
        l_m, l_t = np.log(epsilon_m), np.log(epsilon_t)
    if f_m is None:
        f_m = stability_correction_momentum(epsilon_m, epsilon_t, Ri_bulk_Pr, A)
    else:
        pass


    bracket = 1 + 0.4*(l_m**2/l_t * Ri_bulk_Pr + A*Ri_bulk_Pr**3.625)
    f_h = f_m**(1/2)*(1+ 12.5/l_t * np.log(bracket))**(-1)

    return f_h

def stability_correction_unstable(Ri_b:float, C_DN:float = None, z:float = 10, z_0:float = cn.z_0,
                                  momentum:bool = False)->float:
    """
    calclates the stability correction for the heat transfer coefficient or the drag coefficient 
    assuming an unstable atmospheric conditions after Louis 1979 such that
    C = stability_correction_unstable*C_N 
    where C_N is the respective transfer coefficient at neutral conditions.

    Parameter
    ---------
    Ri_b: float
        bulk Richardson number, dimensionless
    C_DN: float
        drag coefficient at neutral conditions
    z: float
        hight in m at which the stability function is calculated (wind height)
    z_0: float
        roughness length in m for momentum transfer
    momentum: bool
        if True, the correction function for momentum transfer (drag coefficient) is calculated
        if False, the correction function for heat transfer is calculated
        default momentum = False 

    Return
    ------
    float: stability correction (dimensionless) 
    """
    if isinstance(Ri_b, (int, float)):
        if Ri_b >=0:
            raise ValueError('bulk Richardson number is positive, ' \
            'referring to stable conditions, please use another formula.')
    else: #assuming array
        if np.any(Ri_b >= 0):
            warnings.warn('there are positive bulk Richardson numbers, ' \
            'referring to stable conditions, please use another formula.')
    #unstable conditions
    if C_DN is not None:
        a_square = C_DN
    else:
        a_square = drag_coeffcient_neutral(z, z_0)
    b = 9.4
    if momentum:
        C_star = 7.4
    else:
        C_star = 5.3
    c = C_star*a_square*b*np.sqrt(z/z_0)
    F = 1- (b*Ri_b)/(1+c*np.sqrt(Ri_b*(-1)))

    return F

def stability_correction_all_conditions(T_a:float, T_s:float, u:float,
                                        q_s:float = None, q_a:float = None,
                                        rh:float = None, T_da:float = None,
                                        e_vs:float = None, e_va:float = None,
                                        r_T:float = 2, r_u:float = 10,
                                        z_T:float = cn.z_T, z_0:float = cn.z_0,
                                        C_DN:float = None, momentum:bool = False,
                                        S:float = 0, ice:bool = True,
                                        p:float = cn.p_0, g:float = cn.g,
                                        Pr_0:float = 1, SI:bool = False)->float:
    """
    calculates the stability correction for all conditions given external parameters, 
    considers internally different parameterizations depending on the sign of the 
    calculated bulk Richardson number.
    Uses the functions 
    Ri_b for the bulk Richardson number, 
    Ri_b_Pr for the equivalent bulk Richardson number,
    for stable conditions: stability_correction_heat, stability_correction_momentum,
    for unstable conditions: stability_correction_unstable
    used as transfer cofficient = transfer coefficient at neutral conditions * stability correction
    several parameters can be used to specify the humidity, at least one parameter for the 
    atmosphere (either dew point temperature, relative humidity or absolute humidity) must be given. 
    The absolute humidity is (if needed calculated from the other variables and) 
    used to calculate the virtual temperature. 

    Parameter:
    ----------
    T_a: float
        atmospheric temperature in K or °C at height z,  
    T_s: float
        temperature in K  or °C at surface, 
    u: float
        wind speed at height z in m/s
    q_s: float
        specific humidity in kg/kg at the surface
        default q_s = None
    q_a: float
        specific humidity in kg/kg of atmospheric air
        default q_a = None
    rh: float
        relative humidity of the atmospheric air within [0,1]
        default rh = None
    T_da: float
        dew point temperature of the atmosphere in °C (or in K if SI = True)
        default T_da = None
    e_vs: float
        water vapour pressure at the surface, assumed to be at saturation
        in mbar or Pa (if SI = True)
        default e_vs = None
    e_va: float
        water vapour pressure of the atmospheric air
        in mbar or Pa (if SI = True)
        default e_va = None
    r_T: float
        height in m at which the temperature is measured
        default r_T = 2
    r_u: float
        height in m at which the wind speed is measured
        default r_u = 10
    z_T: float
        roughness length scale for heat in m
        default z_T = cn.z_T = 5.4e-4
    z_0: float
        roughness length scale for momentum in m
        default z_0 = cn.z_0 = 7.7e-4
    C_DN: float
        drag coefficient for neutral conditions (dimensionless)
        must fit the heights r_T and r_u
        if None, it will be calculated internally using z_T and z_0
        default C_DN = None
    momentum: bool
        if True, the stability function for momentum transfer will be calculated
        if False, the stability function for heat/moisture transfer will be calculated
        default momentum = False
    S: float
        salinity (psu) to correct for ocean water in the saturation vapour pressure calculation
    ice: bool
        if true, the saturation vapour pressure is calculated above ice 
        (and not liquid water) if needed
    p: float
        surface pressure in mbar or Pa (if SI = True)
        needed for humidity calculation
        default p = cn.p_0 = 1013.15
    g: float
        location acceleration in m/s^2
        default g = cn.g = 9.81 m/s
    Pr_0: float
        neutral limit turbulent Prantl number
        typical values Pr_0 = 1, Gryanik also use Pr_0 = 0.98
    SI: bool
        unit setter, 
        True if variable temperature is given in SI unit K and pressure in Pa
        False if temperature in °C, pressure in mbar
        default SI = False

    Returns:
    --------
    float: stability correction 
    """
    # calculating virtual temperature of air
    if q_a is not None:
        q_atm = q_a
    elif e_va is not None:
        q_atm = q(e_va, p)
    elif T_da is not None:
        e_va = e_v_Andreas(T_da, S, p, ice, SI)
        q_atm = q(e_va, p)
    elif rh is not None:
        e_va_sat = e_v_Andreas(T_a, S, p, ice, SI)
        e_va = rh*e_va_sat
        q_atm = q(e_va, p)
    else:
        raise ValueError('Information about humidity is missing')
    #calculate virtual temperature at surface
    if q_s is not None:
        q_surf = q_s
    elif e_vs is not None:
        q_surf = q(e_vs, p)
    else:
        e_vs = e_v_Andreas(T_s, S, p, ice, SI)
        q_surf = q(e_vs, p)
    T_va = virtual_temperature(T_a, q_atm, SI)
    T_vs = virtual_temperature(T_s, q_surf, SI)
    # calculate richardson number:
    richardson_number = Ri_b(T_va, T_vs, u, r_T, r_u, z_T, z_0, g, SI)
    # calculate stability correction depending on the sign of richardson number
    if isinstance(richardson_number, (int, float)):
        if richardson_number == 0:
            stability_correction = 1
        elif richardson_number < 0:
            stability_correction = stability_correction_unstable(richardson_number,C_DN, r_u, z_0, momentum)
        else: # richardson_number > 0
            e_m = r_u/z_0
            e_t = r_T/z_T
            rip = richardson_number/Pr_0
            A = prefactor_stability_correction(e_m,e_t)
            stability_correction_mom = stability_correction_momentum(e_m,e_t,rip,A)
            if momentum:
                stability_correction = stability_correction_mom
            else:
                stability_correction = stability_correction_heat(e_m, e_t, rip, A, stability_correction_mom)
    elif isinstance(richardson_number,np.ndarray):
        positive_richardson_numbers = np.where(richardson_number > 0, richardson_number, np.nan)
        negative_richardson_numbers = np.where(richardson_number < 0, richardson_number, np.nan)
        zero_richardson_numbers     = np.where(richardson_number == 0, richardson_number, np.nan)
        e_m = r_u/z_0
        e_t = r_T/z_T
        rip = positive_richardson_numbers/Pr_0
        A = prefactor_stability_correction(e_m,e_t)
        stability_correction_mom = stability_correction_momentum(e_m,e_t,rip,A)
        if momentum:
            stability_positive = stability_correction_mom
        else:
            stability_positive = stability_correction_heat(e_m, e_t, rip, A, stability_correction_mom)
        stability_negative = stability_correction_unstable(negative_richardson_numbers, C_DN, r_u, z_0, momentum)
        stability_neutral = zero_richardson_numbers + 1
        stacked = np.array([stability_positive, stability_negative, stability_neutral])
        stability_correction = np.nansum(stacked, axis=0)
        allnan = np.all(np.isnan(stacked), axis = 0)
        stability_correction[allnan] = np.nan
    else: #xarray ## does not work with numpy arrays because .where method is different!
        positive_richardson_numbers = richardson_number.where(richardson_number > 0)
        negative_richardson_numbers = richardson_number.where(richardson_number < 0)
        zero_richardson_numbers     = richardson_number.where(richardson_number == 0)
        e_m = r_u/z_0
        e_t = r_T/z_T
        rip = positive_richardson_numbers/Pr_0
        A = prefactor_stability_correction(e_m,e_t)
        stability_correction_mom = stability_correction_momentum(e_m,e_t,rip,A)
        if momentum:
            stability_positive = stability_correction_mom
        else:
            stability_positive = stability_correction_heat(e_m, e_t, rip, A, stability_correction_mom)
        stability_negative = stability_correction_unstable(negative_richardson_numbers, C_DN, r_u, z_0, momentum)
        stability_neutral = zero_richardson_numbers + 1
        stability_correction = stability_positive.combine_first(stability_negative).combine_first(stability_neutral)
    return stability_correction

def albedo_open_water(mu_0:float)->float:
    """
    calculates the ground albedo for open water area and direct parallel radiation
    as a function of the solar zenith angle after Taylor 1996 
    following ECMWF2016-ifs documentation cy41r2

    Parameter
    ---------
    mu_0: float
          solar zenith angle function mu_0 = cos(theta_0), dimensionless

    Return
    ------
    float: surface albedo, dimensionless

    """
    alpha = 0.037*(1.1*mu_0**1.4 + 0.15)

    return alpha

def mu_solar_zenith_angle(mu_0_a:float, H_a:float = 0.001277)->float:
    """
    calculates the cosine of the solar zenith angle by correcting for the curvature of the earth
    after ECMWF2026-ifs documentation cy41r2

    Parameter
    ---------
    mu_0_a: float
            cosine of solar zenith angle, dimensionless
    H_a: float
         ratio H/a of atmospheric equivalent height H and earth radius a

    Return
    ------
    float: corrected (cosine of) atmospheric zenith angle
    """

    mu_0 = H_a/(np.sqrt(mu_0_a**2 + H_a*(2+H_a))-mu_0_a)

    return mu_0

def albedo_snow(alpha_0:float, t:float, melting:bool = False,
                alpha_min:float = 0.5)->float:
    """
    calculates the albedo of snow after some time after snowfall, 
    either for melting or non melting case
    after ECMWF2016-ifs documentation cy41r2

    Parameter
    ---------
    alpha_0: float
             initial snow albedo value, dimensionless
             maximum value allowed alpha_0 = 0.85
    t: float
       time in seconds after initial snow albedo value TODO:check if s
    melting: bool
             sets decay according to melting or nonmelting case
             default melting = False
    alpha_min: float
               minimal snow albedo of wet snow, dimensionless
               default alpha_min = 0.5
    alpha_max: float
               maximal snow albedo of dry, fresh snow, dimensionless
               default alpha_max = 0.85

    Return
    ------
    float: snow albedo
    """
    tau_1:float = 86400 #length of day in seconds
    if melting:
        tau_f:float = 0.24 #coeffiecent for exponential decay
        alpha_t = (alpha_0 - alpha_min)*np.exp(-1*tau_f*t/tau_1) + alpha_min
    else:
        tau_a = 0.008 #coeffieceint for linear decay (non-melting)
        alpha_t = alpha_0 - tau_a*t/tau_1

    return alpha_t

def pref_i(f_i:float)->float:
    """
    Calculates the prefactor that any sea ice bottom melt function has to be multiplied with 
    given a sea ice concentration

    Parameters
    ----------
    f_i: float
          sea ice fraction (concentration, area wise)

    Returns
    -------
    float: prefactor (1-f_i)/f_i
    """

    return (1-f_i)/f_i
