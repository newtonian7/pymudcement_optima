"""
Tests for cementing.py
"""

import pytest
from pymudcement.cementing import (
    annular_volume,
    slurry_volume_summary,
    select_slurry_design,
    plug_bumping_pressure,
    hydrostatic_differential,
    interpolated_max_thickening_time,
    SlurryDesign,
)


def test_annular_volume_hand_check():
    # V_ann = (pi/4)*(Dh^2 - Dc^2)*L*(1+We)
    v = annular_volume(hole_diameter=0.3111, casing_od=0.2445, length=500, excess_factor=0.15)
    assert v == pytest.approx(16.7107, rel=1e-4)


def test_annular_volume_zero_excess():
    v = annular_volume(hole_diameter=0.3111, casing_od=0.2445, length=500, excess_factor=0.0)
    v_with_excess = annular_volume(hole_diameter=0.3111, casing_od=0.2445, length=500, excess_factor=0.15)
    assert v_with_excess == pytest.approx(v * 1.15)


def test_annular_volume_rejects_hole_smaller_than_casing():
    with pytest.raises(ValueError):
        annular_volume(hole_diameter=0.2, casing_od=0.2445, length=500)


def test_slurry_volume_summary_totals():
    summary = slurry_volume_summary(
        hole_diameter=0.3111, casing_od=0.2445,
        cement_interval_length=500, spacer_interval_length=100,
        displacement_volume=20, excess_factor=0.15,
    )
    expected_cement = annular_volume(0.3111, 0.2445, 500, 0.15)
    expected_spacer = annular_volume(0.3111, 0.2445, 100, 0.15)
    assert summary["cement_volume"] == pytest.approx(expected_cement)
    assert summary["spacer_volume"] == pytest.approx(expected_spacer)
    assert summary["displacement_volume"] == pytest.approx(20)
    assert summary["total"] == pytest.approx(expected_cement + expected_spacer + 20)


def test_select_slurry_design_low_temp():
    design = select_slurry_design(bhct=40, target_thickening_time=150)
    assert isinstance(design, SlurryDesign)
    assert design.density == pytest.approx(1900)
    assert "Class G neat cement" in design.additives


def test_select_slurry_design_high_temp_uses_extra_additives():
    design = select_slurry_design(bhct=160, target_thickening_time=300)
    assert design.density == pytest.approx(2000)
    assert any("silica" in a.lower() for a in design.additives)
    assert design.warning is None  # 160C is within the realistic HPHT range


def test_select_slurry_design_flags_unrealistic_bhct():
    # 500C is far beyond real-world BHCT (~260C covers virtually all wells);
    # the software should still return a design (top-tier extrapolation)
    # but flag it, per the syllabus's "extreme bottom-hole temperature"
    # stress-test scenario.
    design = select_slurry_design(bhct=500, target_thickening_time=200)
    assert design is not None
    assert design.warning is not None
    assert "extrapolat" in design.warning.lower()


def test_select_slurry_design_rejects_unachievable_thickening_time():
    # Tier for BHCT=40 only supports up to 180 min
    with pytest.raises(ValueError):
        select_slurry_design(bhct=40, target_thickening_time=999)


def test_plug_bumping_pressure_basic():
    p = plug_bumping_pressure(displacement_volume=20, friction_pressure=300_000, hydrostatic_differential=1_200_000)
    assert p == pytest.approx(1_500_000)


def test_plug_bumping_pressure_rejects_negative_friction():
    with pytest.raises(ValueError):
        plug_bumping_pressure(displacement_volume=20, friction_pressure=-1, hydrostatic_differential=0)


def test_plug_bumping_pressure_rejects_nonpositive_displacement():
    with pytest.raises(ValueError):
        plug_bumping_pressure(displacement_volume=0, friction_pressure=100, hydrostatic_differential=0)


def test_hydrostatic_differential_basic():
    # dP = (rho_cement - rho_disp) * g * TVD
    result = hydrostatic_differential(cement_column_density=1900, displacement_fluid_density=1200, tvd=3000)
    assert result == pytest.approx((1900 - 1200) * 9.81 * 3000)


def test_hydrostatic_differential_negative_when_displacement_heavier():
    # A heavier displacement fluid than the cement column gives a negative
    # differential — physically valid (lighter cement column).
    result = hydrostatic_differential(cement_column_density=1500, displacement_fluid_density=1600, tvd=2000)
    assert result < 0


def test_hydrostatic_differential_feeds_directly_into_plug_bumping_pressure():
    # End-to-end: derived hydrostatic differential, not a guessed number.
    diff = hydrostatic_differential(cement_column_density=1900, displacement_fluid_density=1200, tvd=3000)
    p = plug_bumping_pressure(displacement_volume=20, friction_pressure=300_000, hydrostatic_differential=diff)
    assert p == pytest.approx(300_000 + diff)


def test_interpolated_max_thickening_time_matches_anchor_points():
    # At tier midpoints the interpolation should reproduce the table exactly.
    assert interpolated_max_thickening_time(25) == pytest.approx(180.0)
    assert interpolated_max_thickening_time(70) == pytest.approx(240.0)
    assert interpolated_max_thickening_time(120) == pytest.approx(300.0)


def test_interpolated_max_thickening_time_is_continuous_between_anchors():
    # Linear interpolation halfway between the 25C and 70C anchors.
    mid = interpolated_max_thickening_time(47.5)
    assert mid == pytest.approx((180.0 + 240.0) / 2, rel=1e-3)


def test_select_slurry_design_reports_interpolated_margin():
    design = select_slurry_design(bhct=70, target_thickening_time=200)
    assert design.interpolated_time_margin == pytest.approx(240.0 - 200)
