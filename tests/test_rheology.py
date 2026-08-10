"""
Tests for rheology.py
"""

import pytest
from pymudcement.rheology import shear_stress, derive_pv_yp, RheologyProfile


def test_shear_stress_basic():
    # tau = YP + PV * gamma_dot
    result = shear_stress(yield_point=5, plastic_viscosity=0.02, shear_rate=100)
    assert result == pytest.approx(5 + 0.02 * 100)


def test_shear_stress_zero_yield_point_allowed():
    # A Newtonian-like fluid (YP = 0) should still work
    result = shear_stress(yield_point=0, plastic_viscosity=0.01, shear_rate=50)
    assert result == pytest.approx(0.01 * 50)


def test_shear_stress_rejects_negative_yield_point():
    with pytest.raises(ValueError):
        shear_stress(yield_point=-1, plastic_viscosity=0.02, shear_rate=100)


def test_shear_stress_rejects_nonpositive_pv_or_rate():
    with pytest.raises(ValueError):
        shear_stress(yield_point=5, plastic_viscosity=0, shear_rate=100)
    with pytest.raises(ValueError):
        shear_stress(yield_point=5, plastic_viscosity=0.02, shear_rate=-10)


def test_derive_pv_yp_basic():
    # theta_600 = 40, theta_300 = 25 -> PV = 15, YP = 25 - 15 = 10
    profile = derive_pv_yp(dial_reading_600=40, dial_reading_300=25)
    assert isinstance(profile, RheologyProfile)
    assert profile.plastic_viscosity == pytest.approx(15)
    assert profile.yield_point == pytest.approx(10)


def test_derive_pv_yp_requires_600_greater_than_300():
    with pytest.raises(ValueError):
        derive_pv_yp(dial_reading_600=20, dial_reading_300=25)


def test_derive_pv_yp_rejects_negative_derived_yield_point():
    # PV = 600 - 300 = 20, YP = 300 - PV = 10 - 20 = -10 -> invalid reading set
    with pytest.raises(ValueError):
        derive_pv_yp(dial_reading_600=30, dial_reading_300=10)
