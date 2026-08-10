"""
units.py

SI <-> Field unit conversion utilities.

All engineering calculations elsewhere in this package (hydrostatics.py,
rheology.py, hydraulics.py, cementing.py, plug_design.py) operate entirely
in SI units. This module is a pure display/input conversion layer: it does
not change any calculation logic and is not imported by the calculation
modules themselves — only by the GUI, so switching unit systems can never
affect the validated numbers in the Mathematical Validation report.

Field units used (standard oilfield conventions):
    length     -> ft
    density    -> ppg (lb/gal)
    pressure   -> psi
    viscosity  -> cP
    yield point -> lbf/100ft^2
    flow rate  -> gpm (US gallons/min)
    volume     -> bbl (barrels)
    velocity   -> ft/min
    temperature -> deg F
"""

# --- Length: m <-> ft ---
M_TO_FT = 3.280839895


def m_to_ft(value_m: float) -> float:
    return value_m * M_TO_FT


def ft_to_m(value_ft: float) -> float:
    return value_ft / M_TO_FT


# --- Density: kg/m^3 <-> ppg (lb/gal) ---
KGM3_TO_PPG = 0.008345404


def kgm3_to_ppg(value_kgm3: float) -> float:
    return value_kgm3 * KGM3_TO_PPG


def ppg_to_kgm3(value_ppg: float) -> float:
    return value_ppg / KGM3_TO_PPG


# --- Pressure: Pa <-> psi ---
PA_TO_PSI = 0.00014503774


def pa_to_psi(value_pa: float) -> float:
    return value_pa * PA_TO_PSI


def psi_to_pa(value_psi: float) -> float:
    return value_psi / PA_TO_PSI


def mpa_to_psi(value_mpa: float) -> float:
    return value_mpa * 145.03774


def psi_to_mpa(value_psi: float) -> float:
    return value_psi / 145.03774


# --- Viscosity (Plastic Viscosity): Pa.s <-> cP ---
def pas_to_cp(value_pas: float) -> float:
    return value_pas * 1000.0


def cp_to_pas(value_cp: float) -> float:
    return value_cp / 1000.0


# --- Yield Point: Pa <-> lbf/100ft^2 ---
PA_TO_LBF_100FT2 = 2.0885434


def pa_to_lbf_100ft2(value_pa: float) -> float:
    return value_pa * PA_TO_LBF_100FT2


def lbf_100ft2_to_pa(value_lbf: float) -> float:
    return value_lbf / PA_TO_LBF_100FT2


# --- Flow rate: m^3/s <-> gpm (US gallons/min) ---
M3S_TO_GPM = 15850.323


def m3s_to_gpm(value_m3s: float) -> float:
    return value_m3s * M3S_TO_GPM


def gpm_to_m3s(value_gpm: float) -> float:
    return value_gpm / M3S_TO_GPM


# --- Volume: m^3 <-> bbl (barrels) ---
M3_TO_BBL = 6.289811


def m3_to_bbl(value_m3: float) -> float:
    return value_m3 * M3_TO_BBL


def bbl_to_m3(value_bbl: float) -> float:
    return value_bbl / M3_TO_BBL


# --- Velocity: m/s <-> ft/min ---
MS_TO_FTMIN = 196.8504


def ms_to_ftmin(value_ms: float) -> float:
    return value_ms * MS_TO_FTMIN


def ftmin_to_ms(value_ftmin: float) -> float:
    return value_ftmin / MS_TO_FTMIN


# --- Temperature: deg C <-> deg F ---
def celsius_to_fahrenheit(value_c: float) -> float:
    return value_c * 9.0 / 5.0 + 32.0


def fahrenheit_to_celsius(value_f: float) -> float:
    return (value_f - 32.0) * 5.0 / 9.0


# Unit-type registry used by the GUI to render the right widget/label
# for the active unit system, and convert back to SI before calling the
# (unit-agnostic) engineering functions.
UNIT_TYPES = {
    "length":      {"si": "m",     "field": "ft",         "to_field": m_to_ft,               "to_si": ft_to_m},
    "density":     {"si": "kg/m³", "field": "ppg",        "to_field": kgm3_to_ppg,           "to_si": ppg_to_kgm3},
    "pressure_pa": {"si": "Pa",    "field": "psi",        "to_field": pa_to_psi,             "to_si": psi_to_pa},
    "pressure_mpa":{"si": "MPa",   "field": "psi",        "to_field": mpa_to_psi,            "to_si": psi_to_mpa},
    "viscosity":   {"si": "Pa·s",  "field": "cP",         "to_field": pas_to_cp,             "to_si": cp_to_pas},
    "yield_point": {"si": "Pa",    "field": "lbf/100ft²", "to_field": pa_to_lbf_100ft2,      "to_si": lbf_100ft2_to_pa},
    "flow_rate":   {"si": "m³/s",  "field": "gpm",        "to_field": m3s_to_gpm,            "to_si": gpm_to_m3s},
    "volume":      {"si": "m³",    "field": "bbl",        "to_field": m3_to_bbl,             "to_si": bbl_to_m3},
    "velocity":    {"si": "m/s",   "field": "ft/min",     "to_field": ms_to_ftmin,           "to_si": ftmin_to_ms},
    "temperature": {"si": "°C",    "field": "°F",         "to_field": celsius_to_fahrenheit, "to_si": fahrenheit_to_celsius},
}
