"""
cementing.py

Cementing Engineering Module.

Core equation (Annular Volumetric Calculation):
    V_ann = (pi/4) * (D_hole^2 - D_casing^2) * L * (1 + We)

Where:
    V_ann     = Annular volume (m^3)
    D_hole    = Diameter of the open hole (m)
    D_casing  = Outer diameter of the casing string (m)
    L         = Length of the cemented interval (m)
    We        = Open-hole excess/washout factor (dimensionless, e.g. 0.15 for 15%)

Responsibilities of this module:
    - Volumetric modelling for cement slurry, lead/tail spacers, flush
      fluids, and displacement fluids.
    - Slurry design & pump time look-up (specialty additives vs. BHCT).
"""

import math
from dataclasses import dataclass, field

from scipy.interpolate import interp1d

from pymudcement.io_utils import validate_positive


@dataclass
class SlurryDesign:
    slurry_type: str          # e.g. "lead", "tail"
    density: float            # kg/m^3
    additives: list           # list of additive names
    thickening_time: float    # minutes, pump time before setting
    warning: str = None       # set if inputs are extrapolated beyond realistic field range
    interpolated_time_margin: float = None  # min, smoothed margin above target (see interpolated_max_thickening_time)


# Above this BHCT, the design table's top tier is being extrapolated well
# beyond typical HPHT well conditions (~260C / 500F covers the vast majority
# of real wells). Designs are still returned (the tier's additive package is
# the best available approximation), but flagged so the user/examiner is
# alerted rather than silently trusting an unvalidated extrapolation.
REALISTIC_BHCT_MAX = 260.0  # deg C

# Above this excess factor, a washout/excess input is far outside even the
# "severe washout" range seen in field practice (typically <= 100%). The
# volumetric formula remains mathematically valid, but the input itself
# should be flagged for the user to double check against caliper data.
REALISTIC_EXCESS_MAX = 1.0  # 100%


# Additive look-up "database": each tier covers a BHCT range and gives the
# achievable slurry density, additive package, and maximum thickening time
# obtainable with that package. This is a simplified but representative
# model of how retarder/additive selection scales with bottom-hole
# circulating temperature (BHCT) in real cementing operations.
_SLURRY_DESIGN_TABLE = [
    # (bhct_min_C, bhct_max_C, density_kg_m3, additives, max_thickening_time_min)
    (0, 50, 1900, ["Class G neat cement"], 180),
    (50, 90, 1900, ["Class G cement", "standard lignosulfonate retarder"], 240),
    (90, 150, 1950, ["Class G cement", "high-temp retarder", "fluid-loss additive"], 300),
    (150, 1000, 2000, ["Class G cement", "high-temp retarder", "silica flour (anti-strength retrogression)"], 360),
]

# select_slurry_design() below picks an additive *package* per discrete BHCT
# tier — that choice is inherently categorical and stays a table lookup.
# But reporting "how much margin does this design have above the target
# thickening time" as a step function is misleading right at a tier
# boundary (e.g. BHCT=49.9C vs 50.1C would jump from 180 to 240 min of
# reported margin for essentially the same well). interpolated_max_
# thickening_time() instead builds a smooth SciPy linear interpolation
# through each tier's midpoint BHCT and max achievable time, giving a
# continuous, more defensible margin estimate for the report/GUI. This is
# the actual use of the SciPy dependency listed in requirements.txt.
_ANCHOR_BHCT = [25.0, 70.0, 120.0, 205.0]  # midpoint of each tier (last tier capped at 260C)
_ANCHOR_MAX_TIME = [180.0, 240.0, 300.0, 360.0]
_thickening_time_interpolator = interp1d(
    _ANCHOR_BHCT, _ANCHOR_MAX_TIME, kind="linear", fill_value="extrapolate"
)


def interpolated_max_thickening_time(bhct: float) -> float:
    """
    Smoothed (SciPy linear-interpolation) estimate of the maximum
    achievable thickening time as a continuous function of BHCT, built
    from the midpoint BHCT/max-time of each tier in _SLURRY_DESIGN_TABLE.

    This does not replace select_slurry_design()'s discrete additive-tier
    lookup (additive package selection is categorical, not continuous) —
    it is used only to report a smooth design-margin estimate that does
    not jump discontinuously at tier boundaries.

    Args:
        bhct: Bottom-hole circulating temperature (deg C)

    Returns:
        Interpolated maximum thickening time (minutes)
    """
    validate_positive(bhct, "bhct")
    return float(_thickening_time_interpolator(bhct))


def annular_volume(
    hole_diameter: float,
    casing_od: float,
    length: float,
    excess_factor: float = 0.0,
) -> float:
    """
    Compute the annular volume to be cemented, including excess/washout.

    Args:
        hole_diameter: Open hole diameter (m)
        casing_od: Casing string outer diameter (m)
        length: Length of the cemented interval (m)
        excess_factor: Open-hole excess/washout factor (e.g. 0.15 for 15%)

    Returns:
        Annular volume (m^3)
    """
    validate_positive(hole_diameter, "hole_diameter")
    validate_positive(casing_od, "casing_od")
    validate_positive(length, "length")
    if excess_factor < 0:
        raise ValueError(f"excess_factor must be non-negative, got {excess_factor!r}")
    if hole_diameter <= casing_od:
        raise ValueError(
            f"hole_diameter ({hole_diameter}) must exceed casing_od ({casing_od})"
        )

    return (math.pi / 4) * (hole_diameter**2 - casing_od**2) * length * (1 + excess_factor)


def slurry_volume_summary(
    hole_diameter: float,
    casing_od: float,
    cement_interval_length: float,
    spacer_interval_length: float,
    displacement_volume: float,
    excess_factor: float = 0.0,
) -> dict:
    """
    Produce a full volumetric summary: cement slurry, spacer, and
    displacement fluid volumes for a given casing-hole configuration.

    Args:
        hole_diameter: Open hole diameter (m)
        casing_od: Casing string outer diameter (m)
        cement_interval_length: Length of the interval to be cemented (m)
        spacer_interval_length: Length of the interval occupied by spacer
            fluid ahead of the cement column (m)
        displacement_volume: Volume of displacement fluid pumped behind
            the top plug (m^3) — supplied directly (typically the internal
            casing capacity above the float collar)
        excess_factor: Open-hole excess/washout factor applied to the
            cement and spacer volumes

    Returns:
        dict with keys: "cement_volume", "spacer_volume", "displacement_volume", "total"
    """
    validate_positive(displacement_volume, "displacement_volume")

    cement_volume = annular_volume(hole_diameter, casing_od, cement_interval_length, excess_factor)
    spacer_volume = annular_volume(hole_diameter, casing_od, spacer_interval_length, excess_factor)
    total = cement_volume + spacer_volume + displacement_volume

    return {
        "cement_volume": cement_volume,
        "spacer_volume": spacer_volume,
        "displacement_volume": displacement_volume,
        "total": total,
    }


def select_slurry_design(bhct: float, target_thickening_time: float) -> SlurryDesign:
    """
    Look up / suggest a cement slurry design (density, additives) capable
    of achieving the target thickening (pump) time at a given bottom-hole
    circulating temperature (BHCT), using the additive look-up table.

    Args:
        bhct: Bottom-hole circulating temperature (deg C)
        target_thickening_time: Desired pump time (minutes)

    Returns:
        SlurryDesign

    Raises:
        ValueError: if bhct is out of the table's supported range, or if
            target_thickening_time exceeds what the selected additive
            package can achieve (an operational red flag — indicates a
            need for a more aggressive retarder package or job redesign).
    """
    validate_positive(bhct, "bhct")
    validate_positive(target_thickening_time, "target_thickening_time")

    for bhct_min, bhct_max, density, additives, max_time in _SLURRY_DESIGN_TABLE:
        if bhct_min <= bhct < bhct_max:
            if target_thickening_time > max_time:
                raise ValueError(
                    f"Target thickening time ({target_thickening_time} min) exceeds the "
                    f"maximum achievable ({max_time} min) with the standard additive package "
                    f"for BHCT={bhct}C. Consider a higher-retarder-concentration design."
                )
            warning = None
            if bhct > REALISTIC_BHCT_MAX:
                warning = (
                    f"BHCT {bhct:.0f}C exceeds the realistic HPHT range (>{REALISTIC_BHCT_MAX:.0f}C) "
                    "covered by well-characterized field data. This design extrapolates the top "
                    "additive tier and should be confirmed against manufacturer/lab data before use."
                )
            margin = interpolated_max_thickening_time(bhct) - target_thickening_time
            return SlurryDesign(
                slurry_type="tail",
                density=density,
                additives=list(additives),
                thickening_time=target_thickening_time,
                warning=warning,
                interpolated_time_margin=margin,
            )

    raise ValueError(f"BHCT {bhct}C is outside the supported design table range")


def hydrostatic_differential(
    cement_column_density: float,
    displacement_fluid_density: float,
    tvd: float,
    g: float = 9.81,
) -> float:
    """
    Compute the hydrostatic pressure differential between the cement
    column and the displacement fluid column, for use as the
    `hydrostatic_differential` input to plug_bumping_pressure(). This
    replaces a free-typed number with a value derived from the actual
    fluid densities and well depth:

        dP_hydrostatic = (rho_cement - rho_displacement) * g * TVD

    Positive if the cement column is heavier than the displacement fluid
    (the typical case), meaning the cement column's extra weight adds to
    the pressure seen when the top plug bumps.

    Args:
        cement_column_density: Cement slurry density (kg/m^3)
        displacement_fluid_density: Displacement fluid density (kg/m^3)
        tvd: True vertical depth of the cemented interval (m)
        g: Gravitational acceleration (m/s^2)

    Returns:
        Hydrostatic pressure differential (Pa)
    """
    validate_positive(cement_column_density, "cement_column_density")
    validate_positive(displacement_fluid_density, "displacement_fluid_density")
    validate_positive(tvd, "tvd")
    return (cement_column_density - displacement_fluid_density) * g * tvd


def plug_bumping_pressure(
    displacement_volume: float,
    friction_pressure: float,
    hydrostatic_differential: float,
) -> float:
    """
    Compute the expected plug bumping pressure to establish safe
    operational limits for the rig crew:

        P_bump = friction_pressure + hydrostatic_differential

    `displacement_volume` is validated (job must have a real displacement
    volume) but does not enter the pressure equation directly — it
    confirms displacement has actually taken place.

    Args:
        displacement_volume: Total displacement volume (m^3)
        friction_pressure: Frictional pressure component (Pa). In the GUI
            this is populated from the annular_pressure_drop() result
            already computed in the System Hydraulics section, rather than
            typed in separately, so the two sections stay consistent.
        hydrostatic_differential: Hydrostatic pressure differential between
            the cement column and the displacement fluid column (Pa) —
            positive if the cement column is heavier. See
            hydrostatic_differential() above to derive this from column
            densities and TVD instead of guessing a number.

    Returns:
        Plug bumping pressure (Pa)
    """
    validate_positive(displacement_volume, "displacement_volume")
    if friction_pressure < 0:
        raise ValueError(f"friction_pressure must be non-negative, got {friction_pressure!r}")

    return friction_pressure + hydrostatic_differential
