"""
contains balance equations for heat and radiation

Functions
---------
heatbalance_no_transport: calculates the heat imbalance of a compartment 
    considering given external interactions
puremelt: Calculates the melt given an energy imbalance,
    either in time-rates or time-integrated values
unit_conversion_melt: calculates the necessary factor to convert a melt(rate) 
    from m(/s) to the desired output unit
icemelt: calculates the melt (rate) given an energy imbalance in desired units
"""



def heatbalance_no_transport(SW:float, LW_in:float, LW_out:float, SH:float, LH:float)->float:
    """
    Calculates the heat imbalance of a compartment considering given external interactions

    Parameters
    ----------
    SW: float
        incoming short wave (solar) radiation in W/m²
    LW_in: float
        incoming long wave radiation in W/m²
    LW_out: float
        outgoing long wave radiation in W/m²
    SH: float
        net sensible heat loss in W/m²
    LH: float
        net latent heat loss in W/m²

    Returns
    -------
    float
        net energy/heat imbalance in W/m²
    """

    return SW+LW_in-LW_out-SH-LH

def puremelt(imbalance:float, rho_si:float = 900, L_melt:float = 334e3) ->float:
    """
    Calculates the melt given an energy imbalance either in time-rates or time-integrated values

    Parameters
    ----------
    imbalance: float
        energy that is used for melting in W/m² or J/m^2
    rho_si: float
        density of ice or snow which melts in kg/m³, 
        default rho_SI = 900 kg/m³ (~ sea ice)
    L_melt: float
        latent hat of melting, 
        default L_melt = 334e3 J/kg (heat of fusion for ice)

    Returns
    -------
    float
        melt (rate) as height (lost per time),
        either in m or m/s
    """

    return imbalance/(rho_si*L_melt)

def unit_conversion_melt(unit:str)->float:
    """
    calculates the necessary factor to convert a melt(rate) from m(/s)
    to the desired output unit, e.g. mm/d

    Parameters
    ----------
    unit: string
        desired output unit of melting, input unit is m/s or m
        only allowed separator is /

    Returns
    -------
        float
            number ith which the result has to be multiplied
            in order to achieve desired output unit
    """

    factor = 1

    if '/' in unit: # unit is something like mm/d as melting rate
        l,t = unit.split('/')
        # adjust time unit
        if t == 's':
            factor *=1
        elif t == 'h':
            factor *= 3600
        elif t == 'd':
            factor *= 3600*24
        elif t == 'yr':
            factor *= 3600*24*365.2422
        else:
            raise NameError(unit + 'is not a valid unit. Please try for example m/s or cm/h')

    else: # unit is only a length unit, e.g. cm
        l = unit
    #adjust length unit
    if l == 'm':
        factor *= 1
    elif l == 'cm':
        factor *= 100
    elif l == 'mm':
        factor *= 1000
    else:
        raise NameError(unit + 'is not a valid unit. Please try for example m/s or cm/h')
    return factor


def icemelt(imbalance:float, rho_si:float = 900, L_melt:float = 334e3, unit:str = 'm/s')->float:
    """
    Calculates the melt rate given an energy imbalance

    Parameters
    ----------
    imbalance: float
        energy that is used for melting in W/m² or J/m^2
    rho_si: float
        density of ice or snow which melts in kg/m³, 
        default rho_SI = 900 kg/m³ (~ sea ice)
    L_melt: float
        latent hat of melting, 
        default L_melt = 334e3 J/kg (heat of fusion for ice)
    unit: string
        unit in which the melt rate should be given, 
        default is m/s, other options include cm, mm, m for length and s, h, d, yr for time. 
        Separator has to be /

    Returns
    -------
    float
        melt rate as height lost per time, 
        default output unit is m/s 
        or
        absolute melt in height (during time interval)
    """

    melt = puremelt(imbalance, rho_si, L_melt)

    ### adjust units
    return melt*unit_conversion_melt(unit)
