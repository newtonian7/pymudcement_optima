"""
hydrostatics.py

Hydrostatic Pressure Balance module.

Core equation (Month 1, Milestone 1):
    P_hyd = rho_mud * g * TVD

Where:
    P_hyd   = Hydrostatic pressure (Pa)
    rho_mud = Mud density (kg/m^3)
    g       = Acceleration due to gravity (9.81 m/s^2)
    TVD     = True vertical depth (m)

Responsibilities of this module:
    - Compute hydrostatic pressure at a given depth for a given mud weight.
    - Compute the minimum mud weight required to balance formation pore pressure.
    - Check a designed mud weight against the safe operating window
      (pore pressure gradient <= mud weight <= fracture gradient) and
      flag/alert when it falls outside that window.
"""

from dataclasses import dataclass

from pymudcement.io_utils import validate_positive

G = 9.81  # m/s^2, standard gravity


@dataclass
class SafeWindowResult:
    """Result of checking a mud weight against the safe operating window."""
    mud_weight: float          # kg/m^3
    pore_pressure_equiv: float  # kg/m^3 equivalent
    frac_gradient_equiv: float  # kg/m^3 equivalent
    is_safe: bool
    message: str


def hydrostatic_pressure(mud_density: float, tvd: float, g: float = G) -> float:
    """
    Compute hydrostatic pressure at a given true vertical depth.

    Args:
        mud_density: Mud density (kg/m^3)
        tvd: True vertical depth (m)
        g: Gravitational acceleration (m/s^2), default 9.81

    Returns:
        Hydrostatic pressure (Pa)
    """
    validate_positive(mud_density, "mud_density")
    validate_positive(tvd, "tvd")
    return mud_density * g * tvd


def minimum_mud_weight(pore_pressure: float, tvd: float, g: float = G) -> float:
    """
    Compute the minimum mud density required to balance a given formation
    pore pressure at a given true vertical depth.

    Args:
        pore_pressure: Formation pore pressure (Pa)
        tvd: True vertical depth (m)
        g: Gravitational acceleration (m/s^2)

    Returns:
        Minimum required mud density (kg/m^3)
    """
    validate_positive(pore_pressure, "pore_pressure")
    validate_positive(tvd, "tvd")
    return pore_pressure / (g * tvd)


def check_safe_window(
    mud_weight: float,
    pore_pressure_gradient: float,
    frac_gradient: float,
) -> SafeWindowResult:
    """
    Check whether a designed mud weight falls within the safe operating
    window bounded by the pore pressure gradient (lower bound) and the
    fracture gradient (upper bound). This is Milestone 1 from the syllabus:
    "a functional backend that alerts users if a designed mud weight falls
    outside the safe operational window."

    Args:
        mud_weight: Designed mud density (kg/m^3)
        pore_pressure_gradient: Pore pressure gradient equivalent (kg/m^3)
        frac_gradient: Fracture gradient equivalent (kg/m^3)

    Returns:
        SafeWindowResult with is_safe flag and a human-readable message.
    """
    validate_positive(mud_weight, "mud_weight")
    validate_positive(pore_pressure_gradient, "pore_pressure_gradient")
    validate_positive(frac_gradient, "frac_gradient")

    if pore_pressure_gradient > frac_gradient:
        raise ValueError(
            "Invalid window: pore_pressure_gradient "
            f"({pore_pressure_gradient}) exceeds frac_gradient ({frac_gradient})"
        )

    if mud_weight < pore_pressure_gradient:
        is_safe = False
        message = (
            f"UNDERBALANCED: mud weight {mud_weight:.1f} kg/m^3 is below the pore "
            f"pressure gradient ({pore_pressure_gradient:.1f} kg/m^3) — risk of a kick / "
            "well control incident."
        )
    elif mud_weight > frac_gradient:
        is_safe = False
        message = (
            f"OVERBALANCED: mud weight {mud_weight:.1f} kg/m^3 exceeds the fracture "
            f"gradient ({frac_gradient:.1f} kg/m^3) — risk of formation fracture / "
            "lost circulation."
        )
    else:
        is_safe = True
        message = (
            f"SAFE: mud weight {mud_weight:.1f} kg/m^3 is within the operating window "
            f"[{pore_pressure_gradient:.1f}, {frac_gradient:.1f}] kg/m^3."
        )

    return SafeWindowResult(
        mud_weight=mud_weight,
        pore_pressure_equiv=pore_pressure_gradient,
        frac_gradient_equiv=frac_gradient,
        is_safe=is_safe,
        message=message,
    )
