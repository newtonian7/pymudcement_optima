"""
hydraulics.py

System Hydraulics and Hole Cleaning module.

Responsibilities (Month 2, Milestone 2 groundwork):
    - Model dynamic pressure drops through the circulating system
      (drillstring, annulus) for non-Newtonian (Bingham-Plastic) fluids.
    - Compute Equivalent Circulating Density (ECD) to guard against
      lost circulation / wellbore instability.
    - Determine hydraulics/fluid properties needed for adequate hole cleaning
      (cuttings transport to surface).

Depends on: rheology.py (RheologyProfile), hydrostatics.py (base hydrostatic pressure)

Modelling note (annular_pressure_drop):
    The concentric annulus is approximated as a narrow parallel-plate slot
    (a standard simplification when the radial clearance is small relative
    to hole diameter). For laminar flow of a Bingham-Plastic fluid between
    parallel plates separated by gap h, with mean velocity V:

        dP/dL = 12 * PV * V / h^2  +  6 * YP / h

    The first term is the classical Newtonian slot-flow result (Hele-Shaw
    flow); the second is a first-order correction for the fluid's yield
    stress. This is an engineering-level approximation appropriate for
    this capstone's scope — a full solution would explicitly resolve the
    Bingham plastic plug-flow region.

    KNOWN LIMITATION: because the first term scales as 1/h^2, this model
    is highly sensitive to annular clearance and becomes unreliable for
    tight clearances (small D_hole - D_pipe), producing implausibly large
    pressure drops well outside realistic field ranges (~0.5-2.3 kPa/m).
    The GUI flags this with a reasonableness warning (see app/streamlit_app.py)
    rather than silently presenting an unrealistic number — this does not
    indicate a coding error, it is an inherent property of the simplified
    model, documented here and in the Comparative Analysis report section.

Modelling note (cuttings_slip_velocity):
    Rather than requiring the user to supply a slip (settling) velocity
    directly, this module derives it from cuttings size/density and the
    fluid's rheology, per classical particle-settling theory:

    1. Apparent viscosity of the Bingham-Plastic fluid is estimated at a
       characteristic shear rate (mean annular velocity / radial gap,
       consistent with the narrow-slot model used above):
           mu_app = PV + YP / shear_rate

    2. Terminal settling velocity is first estimated assuming laminar
       (Stokes') settling of a sphere:
           Vs = g * d^2 * (rho_p - rho_f) / (18 * mu_app)

    3. The particle Reynolds number is checked: Re = rho_f * Vs * d / mu_app.
       If Re > 1, Stokes' law under-predicts drag, so the intermediate/
       turbulent (Newton's law) correlation is used instead:
           Vs = 1.89 * sqrt(d * g * (rho_p - rho_f) / rho_f)

    This two-regime approach is the standard simplified treatment used in
    drilling-engineering texts (e.g. Bourgoyne et al., "Applied Drilling
    Engineering") for estimating cuttings slip velocity from first
    principles rather than an assumed constant.
"""

import math
from dataclasses import dataclass

from pymudcement.io_utils import validate_positive


@dataclass
class HydraulicsResult:
    annular_pressure_drop: float  # Pa
    ecd: float                    # kg/m^3 equivalent


@dataclass
class SlipVelocityResult:
    slip_velocity: float   # m/s
    apparent_viscosity: float  # Pa.s
    reynolds_number: float
    regime: str             # "laminar (Stokes)" or "intermediate/turbulent (Newton)"


def annular_pressure_drop(
    plastic_viscosity: float,
    yield_point: float,
    flow_rate: float,
    hole_diameter: float,
    pipe_diameter: float,
    length: float,
) -> float:
    """
    Compute frictional pressure drop in the annulus for a Bingham-Plastic
    fluid over a given interval, using the narrow-slot approximation
    described in the module docstring.

    Args:
        plastic_viscosity: PV (Pa.s)
        yield_point: YP (Pa)
        flow_rate: Volumetric flow rate (m^3/s)
        hole_diameter: Open hole / casing ID (m)
        pipe_diameter: Drillpipe/casing OD (m)
        length: Interval length (m)

    Returns:
        Annular frictional pressure drop (Pa)
    """
    validate_positive(plastic_viscosity, "plastic_viscosity")
    validate_positive(flow_rate, "flow_rate")
    validate_positive(hole_diameter, "hole_diameter")
    validate_positive(pipe_diameter, "pipe_diameter")
    validate_positive(length, "length")
    if yield_point < 0:
        raise ValueError(f"yield_point must be non-negative, got {yield_point!r}")
    if hole_diameter <= pipe_diameter:
        raise ValueError(
            f"hole_diameter ({hole_diameter}) must exceed pipe_diameter ({pipe_diameter})"
        )

    area = (math.pi / 4) * (hole_diameter**2 - pipe_diameter**2)
    mean_velocity = flow_rate / area
    gap = (hole_diameter - pipe_diameter) / 2  # radial clearance

    pressure_gradient = (12 * plastic_viscosity * mean_velocity) / gap**2 + (6 * yield_point) / gap
    return pressure_gradient * length


def equivalent_circulating_density(
    static_mud_weight: float,
    annular_pressure_drop_value: float,
    tvd: float,
    g: float = 9.81,
) -> float:
    """
    Compute Equivalent Circulating Density (ECD):
        ECD = static_mud_weight + (annular_pressure_drop / (g * TVD))

    Args:
        static_mud_weight: Static mud density (kg/m^3)
        annular_pressure_drop_value: Frictional pressure drop in annulus (Pa)
        tvd: True vertical depth (m)
        g: Gravitational acceleration (m/s^2)

    Returns:
        ECD (kg/m^3 equivalent)
    """
    validate_positive(static_mud_weight, "static_mud_weight")
    validate_positive(tvd, "tvd")
    if annular_pressure_drop_value < 0:
        raise ValueError(
            f"annular_pressure_drop_value must be non-negative, got {annular_pressure_drop_value!r}"
        )
    return static_mud_weight + annular_pressure_drop_value / (g * tvd)


def apparent_viscosity(yield_point: float, plastic_viscosity: float, shear_rate: float) -> float:
    """
    Apparent (effective) viscosity of a Bingham-Plastic fluid at a given
    shear rate:

        mu_app = PV + YP / shear_rate

    Used to characterize the fluid for cuttings slip-velocity estimation.

    Args:
        yield_point: YP (Pa)
        plastic_viscosity: PV (Pa.s)
        shear_rate: Characteristic shear rate (1/s)

    Returns:
        Apparent viscosity (Pa.s)
    """
    if yield_point < 0:
        raise ValueError(f"yield_point must be non-negative, got {yield_point!r}")
    validate_positive(plastic_viscosity, "plastic_viscosity")
    validate_positive(shear_rate, "shear_rate")
    return plastic_viscosity + yield_point / shear_rate


def cuttings_slip_velocity(
    cuttings_diameter: float,
    cuttings_density: float,
    fluid_density: float,
    yield_point: float,
    plastic_viscosity: float,
    hole_diameter: float,
    pipe_diameter: float,
    annular_velocity: float,
    g: float = 9.81,
) -> SlipVelocityResult:
    """
    Estimate cuttings slip (settling) velocity from cuttings size/density
    and drilling-fluid rheology, using classical particle-settling theory
    (see module docstring for the two-regime Stokes/Newton approach).

    The characteristic shear rate used for the apparent-viscosity estimate
    is taken as annular_velocity / gap, consistent with the narrow-slot
    approximation used in annular_pressure_drop().

    Args:
        cuttings_diameter: Representative cuttings particle diameter (m)
        cuttings_density: Cuttings (rock) density (kg/m^3)
        fluid_density: Drilling fluid density (kg/m^3)
        yield_point: YP (Pa)
        plastic_viscosity: PV (Pa.s)
        hole_diameter: Open hole / casing ID (m)
        pipe_diameter: Drillpipe/casing OD (m)
        annular_velocity: Mean annular fluid velocity (m/s)
        g: Gravitational acceleration (m/s^2)

    Returns:
        SlipVelocityResult(slip_velocity, apparent_viscosity, reynolds_number, regime)
    """
    validate_positive(cuttings_diameter, "cuttings_diameter")
    validate_positive(cuttings_density, "cuttings_density")
    validate_positive(fluid_density, "fluid_density")
    validate_positive(hole_diameter, "hole_diameter")
    validate_positive(pipe_diameter, "pipe_diameter")
    validate_positive(annular_velocity, "annular_velocity")
    if yield_point < 0:
        raise ValueError(f"yield_point must be non-negative, got {yield_point!r}")
    validate_positive(plastic_viscosity, "plastic_viscosity")
    if hole_diameter <= pipe_diameter:
        raise ValueError(
            f"hole_diameter ({hole_diameter}) must exceed pipe_diameter ({pipe_diameter})"
        )
    if cuttings_density <= fluid_density:
        raise ValueError(
            f"cuttings_density ({cuttings_density}) must exceed fluid_density "
            f"({fluid_density}) for cuttings to settle at all"
        )

    gap = (hole_diameter - pipe_diameter) / 2
    shear_rate = annular_velocity / gap
    mu_app = apparent_viscosity(yield_point, plastic_viscosity, shear_rate)

    vs_stokes = g * cuttings_diameter**2 * (cuttings_density - fluid_density) / (18 * mu_app)
    re = fluid_density * vs_stokes * cuttings_diameter / mu_app

    if re <= 1.0:
        return SlipVelocityResult(
            slip_velocity=vs_stokes,
            apparent_viscosity=mu_app,
            reynolds_number=re,
            regime="laminar (Stokes)",
        )

    vs_newton = 1.89 * math.sqrt(
        cuttings_diameter * g * (cuttings_density - fluid_density) / fluid_density
    )
    re_newton = fluid_density * vs_newton * cuttings_diameter / mu_app
    return SlipVelocityResult(
        slip_velocity=vs_newton,
        apparent_viscosity=mu_app,
        reynolds_number=re_newton,
        regime="intermediate/turbulent (Newton)",
    )


def hole_cleaning_check(
    rate_of_penetration: float,
    annular_velocity: float,
    cuttings_slip_velocity: float,
    min_transport_ratio: float = 0.5,
) -> bool:
    """
    Hole cleaning adequacy check based on cuttings transport ratio:

        transport_ratio = (annular_velocity - cuttings_slip_velocity) / annular_velocity

    Cuttings are considered adequately transported to surface if the
    transport ratio meets or exceeds `min_transport_ratio` (0.5 is a
    common conservative field rule of thumb).

    `cuttings_slip_velocity` is typically produced by the
    cuttings_slip_velocity() function above (derived from cuttings size/
    density and fluid rheology) rather than supplied as a raw guess.

    Args:
        rate_of_penetration: ROP (m/s) — validated as a sanity check on
            inputs; a full cuttings-loading model would combine this with
            hole size to compute cuttings concentration (left as a future
            extension beyond this capstone's scope).
        annular_velocity: Annular fluid velocity (m/s)
        cuttings_slip_velocity: Cuttings slip (settling) velocity (m/s)
        min_transport_ratio: Minimum acceptable transport ratio (default 0.5)

    Returns:
        True if hole cleaning is adequate, False otherwise
    """
    validate_positive(rate_of_penetration, "rate_of_penetration")
    validate_positive(annular_velocity, "annular_velocity")
    if cuttings_slip_velocity < 0:
        raise ValueError(f"cuttings_slip_velocity must be non-negative, got {cuttings_slip_velocity!r}")

    if cuttings_slip_velocity >= annular_velocity:
        return False

    transport_ratio = (annular_velocity - cuttings_slip_velocity) / annular_velocity
    return transport_ratio >= min_transport_ratio
