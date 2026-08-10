"""
Tests for hydrostatics.py
"""

import pytest
from pymudcement.hydrostatics import (
    hydrostatic_pressure,
    minimum_mud_weight,
    check_safe_window,
    G,
)


def test_hydrostatic_pressure_basic():
    # rho = 1200 kg/m3, TVD = 3000 m -> P = rho * g * TVD
    result = hydrostatic_pressure(1200, 3000)
    assert result == pytest.approx(1200 * G * 3000)


def test_hydrostatic_pressure_rejects_nonpositive_inputs():
    with pytest.raises(ValueError):
        hydrostatic_pressure(-1200, 3000)
    with pytest.raises(ValueError):
        hydrostatic_pressure(1200, 0)


def test_minimum_mud_weight_basic():
    # Formation pore pressure = 35 MPa at TVD = 3000 m
    pore_pressure = 35_000_000
    tvd = 3000
    result = minimum_mud_weight(pore_pressure, tvd)
    assert result == pytest.approx(pore_pressure / (G * tvd))


def test_minimum_mud_weight_roundtrips_with_hydrostatic_pressure():
    # If we compute the minimum mud weight for a given pore pressure,
    # feeding it back into hydrostatic_pressure should reproduce that
    # pore pressure (balance condition).
    pore_pressure = 40_000_000
    tvd = 2500
    mw = minimum_mud_weight(pore_pressure, tvd)
    assert hydrostatic_pressure(mw, tvd) == pytest.approx(pore_pressure)


def test_check_safe_window_within_bounds():
    result = check_safe_window(mud_weight=1250, pore_pressure_gradient=1100, frac_gradient=1450)
    assert result.is_safe is True
    assert "SAFE" in result.message


def test_check_safe_window_underbalanced():
    result = check_safe_window(mud_weight=1000, pore_pressure_gradient=1100, frac_gradient=1450)
    assert result.is_safe is False
    assert "UNDERBALANCED" in result.message


def test_check_safe_window_overbalanced():
    result = check_safe_window(mud_weight=1500, pore_pressure_gradient=1100, frac_gradient=1450)
    assert result.is_safe is False
    assert "OVERBALANCED" in result.message


def test_check_safe_window_invalid_gradients_raise():
    # pore pressure gradient above frac gradient is a nonsensical window
    with pytest.raises(ValueError):
        check_safe_window(mud_weight=1200, pore_pressure_gradient=1500, frac_gradient=1100)
