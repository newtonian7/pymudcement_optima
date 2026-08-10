"""
Tests for units.py — SI <-> Field conversions.
"""

import pytest
from pymudcement import units


@pytest.mark.parametrize("to_field, to_si, si_value", [
    (units.m_to_ft, units.ft_to_m, 3000.0),
    (units.kgm3_to_ppg, units.ppg_to_kgm3, 1250.0),
    (units.pa_to_psi, units.psi_to_pa, 827120.96),
    (units.mpa_to_psi, units.psi_to_mpa, 36.7875),
    (units.pas_to_cp, units.cp_to_pas, 0.02),
    (units.pa_to_lbf_100ft2, units.lbf_100ft2_to_pa, 5.0),
    (units.m3s_to_gpm, units.gpm_to_m3s, 0.03),
    (units.m3_to_bbl, units.bbl_to_m3, 16.7107),
    (units.ms_to_ftmin, units.ftmin_to_ms, 0.9),
    (units.celsius_to_fahrenheit, units.fahrenheit_to_celsius, 85.0),
])
def test_round_trip(to_field, to_si, si_value):
    """Converting SI -> Field -> SI should return the original value."""
    field_value = to_field(si_value)
    back_to_si = to_si(field_value)
    assert back_to_si == pytest.approx(si_value, rel=1e-6)


def test_hand_checked_reference_values():
    # 1 m = 3.28084 ft (well-known constant)
    assert units.m_to_ft(1.0) == pytest.approx(3.280839895, rel=1e-6)
    # Water density 1000 kg/m3 ~= 8.345 ppg
    assert units.kgm3_to_ppg(1000.0) == pytest.approx(8.345404, rel=1e-4)
    # 1 atm ~= 101325 Pa ~= 14.6959 psi
    assert units.pa_to_psi(101325.0) == pytest.approx(14.6959, rel=1e-3)
    # Water freezes/boils
    assert units.celsius_to_fahrenheit(0.0) == pytest.approx(32.0)
    assert units.celsius_to_fahrenheit(100.0) == pytest.approx(212.0)
    assert units.fahrenheit_to_celsius(32.0) == pytest.approx(0.0)


def test_unit_types_registry_structure():
    """Every entry must have si/field labels and both conversion directions,
    and to_field/to_si must actually be inverse operations."""
    for name, spec in units.UNIT_TYPES.items():
        assert "si" in spec and "field" in spec
        assert "to_field" in spec and "to_si" in spec
        test_val = 10.0
        round_tripped = spec["to_si"](spec["to_field"](test_val))
        assert round_tripped == pytest.approx(test_val, rel=1e-6), f"{name} conversion is not a true inverse pair"
