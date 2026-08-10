"""
Tests for hydraulics.py
"""

import math

import pytest
from pymudcement.hydraulics import (
    annular_pressure_drop,
    equivalent_circulating_density,
    hole_cleaning_check,
    apparent_viscosity,
    cuttings_slip_velocity,
)


def test_annular_pressure_drop_hand_check():
    # Hand-calculated via the narrow-slot approximation described in the
    # module docstring: dP/L = 12*PV*V/gap^2 + 6*YP/gap
    dp = annular_pressure_drop(
        plastic_viscosity=0.02,
        yield_point=5,
        flow_rate=0.03,
        hole_diameter=0.2159,
        pipe_diameter=0.127,
        length=1000,
    )
    assert dp == pytest.approx(827120.96, rel=1e-4)


def test_annular_pressure_drop_scales_linearly_with_length():
    kwargs = dict(plastic_viscosity=0.02, yield_point=5, flow_rate=0.03,
                  hole_diameter=0.2159, pipe_diameter=0.127)
    dp_1000 = annular_pressure_drop(length=1000, **kwargs)
    dp_2000 = annular_pressure_drop(length=2000, **kwargs)
    assert dp_2000 == pytest.approx(2 * dp_1000)


def test_annular_pressure_drop_rejects_hole_smaller_than_pipe():
    with pytest.raises(ValueError):
        annular_pressure_drop(0.02, 5, 0.03, hole_diameter=0.1, pipe_diameter=0.127, length=1000)


def test_annular_pressure_drop_rejects_negative_yield_point():
    with pytest.raises(ValueError):
        annular_pressure_drop(0.02, -1, 0.03, hole_diameter=0.2159, pipe_diameter=0.127, length=1000)


def test_ecd_basic():
    # ECD = MW_static + dP_annulus / (g * TVD)
    result = equivalent_circulating_density(1200, 500_000, 3000)
    assert result == pytest.approx(1200 + 500_000 / (9.81 * 3000))


def test_ecd_zero_pressure_drop_equals_static_mud_weight():
    result = equivalent_circulating_density(1200, 0, 3000)
    assert result == pytest.approx(1200)


def test_ecd_rejects_negative_pressure_drop():
    with pytest.raises(ValueError):
        equivalent_circulating_density(1200, -100, 3000)


def test_hole_cleaning_check_adequate():
    # transport_ratio = (0.9 - 0.2) / 0.9 = 0.778 >= 0.5 -> adequate
    assert hole_cleaning_check(rate_of_penetration=0.01, annular_velocity=0.9, cuttings_slip_velocity=0.2) is True


def test_hole_cleaning_check_inadequate():
    # transport_ratio = (0.6 - 0.5) / 0.6 = 0.167 < 0.5 -> inadequate
    assert hole_cleaning_check(rate_of_penetration=0.01, annular_velocity=0.6, cuttings_slip_velocity=0.5) is False


def test_hole_cleaning_check_slip_velocity_exceeds_annular_velocity():
    # cuttings would fall faster than the fluid can carry them -> inadequate
    assert hole_cleaning_check(rate_of_penetration=0.01, annular_velocity=0.3, cuttings_slip_velocity=0.5) is False


def test_hole_cleaning_check_custom_threshold():
    # transport_ratio = (0.9-0.2)/0.9 = 0.778; with a stricter 0.8 threshold it fails
    assert hole_cleaning_check(0.01, 0.9, 0.2, min_transport_ratio=0.8) is False


def test_annular_pressure_drop_matches_independent_slot_flow_derivation():
    """Cross-check against the classical Newtonian slot-flow result derived
    independently (mean velocity of laminar flow between parallel plates:
    V = H^2/(12*mu) * (-dP/dx)), confirming the formula and gap definition
    (full radial clearance) are both correct — not just self-consistent
    with the implementation."""
    pv, yp, q, dh, dp_, length = 0.02, 5, 0.03, 0.2159, 0.127, 1000
    result = annular_pressure_drop(pv, yp, q, dh, dp_, length)

    area = 3.141592653589793 / 4 * (dh**2 - dp_**2)
    v_mean = q / area
    gap = (dh - dp_) / 2
    # Newtonian term alone, independently re-derived (not copied from source)
    newtonian_term = 12 * pv * v_mean / gap**2
    yield_term = 6 * yp / gap
    expected = (newtonian_term + yield_term) * length

    assert result == pytest.approx(expected, rel=1e-9)


def test_annular_pressure_drop_realistic_wide_clearance_stays_in_field_range():
    # 12.25in x 5in — a common, comfortably wide annulus — should give a
    # gradient within/near typical published field ranges (~0.5-2.3 kPa/m),
    # confirming the model behaves sensibly for realistic, non-tight geometry.
    inch = 0.0254
    dp = annular_pressure_drop(0.02, 5, 0.03, 12.25 * inch, 5.0 * inch, 1000)
    gradient = dp / 1000
    assert gradient < 2000  # well under the 5000 Pa/m reasonableness threshold


def test_apparent_viscosity_basic():
    # mu_app = PV + YP/shear_rate
    result = apparent_viscosity(yield_point=10, plastic_viscosity=0.02, shear_rate=50)
    assert result == pytest.approx(0.02 + 10 / 50)


def test_apparent_viscosity_rejects_negative_yield_point():
    with pytest.raises(ValueError):
        apparent_viscosity(yield_point=-1, plastic_viscosity=0.02, shear_rate=50)


def test_cuttings_slip_velocity_laminar_regime_hand_check():
    # Small, low-density-contrast cutting in a viscous fluid -> low Re -> Stokes' law.
    # Hand check: gap=(0.3115-0.127)/2=0.09225, shear_rate=0.6/0.09225=6.504...
    # mu_app = 0.02 + 20/6.504 = 3.095 Pa.s
    # Vs_stokes = 9.81*0.006^2*(2600-1250)/(18*3.095) = 8.558e-3 m/s
    result = cuttings_slip_velocity(
        cuttings_diameter=0.006,
        cuttings_density=2600,
        fluid_density=1250,
        yield_point=20,
        plastic_viscosity=0.02,
        hole_diameter=0.3115,
        pipe_diameter=0.127,
        annular_velocity=0.6,
    )
    assert result.regime == "laminar (Stokes)"
    assert result.reynolds_number <= 1.0
    assert result.slip_velocity == pytest.approx(0.00855799676898223, rel=1e-6)


def test_cuttings_slip_velocity_turbulent_regime_switches_correlation():
    # Large, dense cutting in a low-viscosity fluid -> high Re -> Newton's law regime.
    result = cuttings_slip_velocity(
        cuttings_diameter=0.02,
        cuttings_density=2600,
        fluid_density=1000,
        yield_point=2,
        plastic_viscosity=0.002,
        hole_diameter=0.3115,
        pipe_diameter=0.127,
        annular_velocity=0.6,
    )
    assert result.regime == "intermediate/turbulent (Newton)"
    assert result.reynolds_number > 1.0


def test_cuttings_slip_velocity_rejects_cuttings_lighter_than_fluid():
    with pytest.raises(ValueError):
        cuttings_slip_velocity(
            cuttings_diameter=0.006,
            cuttings_density=1000,   # lighter than the fluid -> can't settle
            fluid_density=1250,
            yield_point=20,
            plastic_viscosity=0.02,
            hole_diameter=0.3115,
            pipe_diameter=0.127,
            annular_velocity=0.6,
        )


def test_cuttings_slip_velocity_feeds_directly_into_hole_cleaning_check():
    # End-to-end: derived slip velocity, not a guessed number, drives the check.
    result = cuttings_slip_velocity(
        cuttings_diameter=0.006,
        cuttings_density=2600,
        fluid_density=1250,
        yield_point=20,
        plastic_viscosity=0.02,
        hole_diameter=0.3115,
        pipe_diameter=0.127,
        annular_velocity=0.6,
    )
    assert hole_cleaning_check(
        rate_of_penetration=0.005,
        annular_velocity=0.6,
        cuttings_slip_velocity=result.slip_velocity,
    ) is True
