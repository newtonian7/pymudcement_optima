"""
plug_design.py

Suspension & Abandonment sub-module.

Responsibilities:
    - Design cement plugs for open-hole side-tracking, well suspension,
      or plug and abandonment (P&A) operations.
    - Compute required plug volume and placement depths for a given hole
      size, purpose, and setting (base) depth.
"""

import math
from dataclasses import dataclass

from pymudcement.io_utils import validate_positive

VALID_PURPOSES = {"sidetrack", "suspension", "abandonment"}


@dataclass
class CementPlug:
    purpose: str          # "sidetrack", "suspension", "abandonment"
    top_depth: float       # m
    bottom_depth: float    # m
    volume: float          # m^3


def design_plug(
    hole_diameter: float,
    required_length: float,
    excess_factor: float,
    purpose: str,
    base_depth: float,
) -> CementPlug:
    """
    Design a cement plug of the required isolation length for a given
    hole diameter and purpose (sidetrack / suspension / abandonment),
    set with its base at `base_depth`.

    Args:
        hole_diameter: Open hole diameter at plug depth (m)
        required_length: Minimum required plug length (m), per regulatory
            or operational guidance
        excess_factor: Excess/washout factor for volume calculation
        purpose: One of "sidetrack", "suspension", "abandonment"
        base_depth: Depth (m, TVD) of the bottom of the plug — the top of
            the plug is placed `required_length` above this

    Returns:
        CementPlug
    """
    validate_positive(hole_diameter, "hole_diameter")
    validate_positive(required_length, "required_length")
    validate_positive(base_depth, "base_depth")
    if excess_factor < 0:
        raise ValueError(f"excess_factor must be non-negative, got {excess_factor!r}")
    if purpose not in VALID_PURPOSES:
        raise ValueError(f"purpose must be one of {sorted(VALID_PURPOSES)}, got {purpose!r}")
    if base_depth < required_length:
        raise ValueError(
            f"base_depth ({base_depth}) must be >= required_length ({required_length}) "
            "so the plug top does not sit above surface"
        )

    top_depth = base_depth - required_length
    volume = (math.pi / 4) * hole_diameter**2 * required_length * (1 + excess_factor)

    return CementPlug(
        purpose=purpose,
        top_depth=top_depth,
        bottom_depth=base_depth,
        volume=volume,
    )
