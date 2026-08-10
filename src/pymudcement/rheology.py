"""
rheology.py

Non-Newtonian Fluid Rheology module (Bingham-Plastic Model).

Core equation:
    tau = YP + PV * gamma_dot

Where:
    tau       = Shear stress (Pa)
    YP        = Yield Point (Pa)
    PV        = Plastic Viscosity (Pa.s)
    gamma_dot = Shear rate (1/s)

Responsibilities of this module:
    - Fit / derive PV and YP from viscometer (dial) readings.
    - Compute shear stress at a given shear rate.
    - Provide rheological profile used downstream by hydraulics.py for
      pressure-drop and cuttings-transport calculations.
"""

from dataclasses import dataclass

from pymudcement.io_utils import validate_positive


@dataclass
class RheologyProfile:
    """Bingham-Plastic rheological parameters for a drilling fluid."""
    plastic_viscosity: float  # PV, Pa.s (or cP if using field units)
    yield_point: float        # YP, Pa (or lbf/100ft^2 if using field units)


def shear_stress(yield_point: float, plastic_viscosity: float, shear_rate: float) -> float:
    """
    Bingham-Plastic shear stress: tau = YP + PV * shear_rate

    Args:
        yield_point: Yield Point (Pa)
        plastic_viscosity: Plastic Viscosity (Pa.s)
        shear_rate: Shear rate (1/s)

    Returns:
        Shear stress (Pa)
    """
    if yield_point < 0:
        raise ValueError(f"yield_point must be non-negative, got {yield_point!r}")
    validate_positive(plastic_viscosity, "plastic_viscosity")
    validate_positive(shear_rate, "shear_rate")
    return yield_point + plastic_viscosity * shear_rate


def derive_pv_yp(dial_reading_600: float, dial_reading_300: float) -> RheologyProfile:
    """
    Derive PV and YP from standard two-speed viscometer dial readings
    (field-unit convention, common in mud reports):

        PV = theta_600 - theta_300
        YP = theta_300 - PV

    Args:
        dial_reading_600: Viscometer dial reading at 600 rpm
        dial_reading_300: Viscometer dial reading at 300 rpm

    Returns:
        RheologyProfile(plastic_viscosity, yield_point)
    """
    validate_positive(dial_reading_600, "dial_reading_600")
    validate_positive(dial_reading_300, "dial_reading_300")
    if dial_reading_600 <= dial_reading_300:
        raise ValueError(
            "dial_reading_600 must exceed dial_reading_300 "
            f"(got 600={dial_reading_600!r}, 300={dial_reading_300!r})"
        )

    pv = dial_reading_600 - dial_reading_300
    yp = dial_reading_300 - pv
    if yp < 0:
        raise ValueError(
            f"Derived yield point is negative ({yp!r}) — check dial readings; "
            "this usually indicates a bad or inconsistent viscometer reading."
        )

    return RheologyProfile(plastic_viscosity=pv, yield_point=yp)
