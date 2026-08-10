"""
Tests for plug_design.py
"""

import pytest
from pymudcement.plug_design import design_plug, CementPlug


def test_design_plug_hand_check():
    plug = design_plug(
        hole_diameter=0.2159, required_length=100, excess_factor=0.1,
        purpose="abandonment", base_depth=2000,
    )
    assert isinstance(plug, CementPlug)
    assert plug.volume == pytest.approx(4.02706, rel=1e-4)
    assert plug.bottom_depth == pytest.approx(2000)
    assert plug.top_depth == pytest.approx(1900)


def test_design_plug_rejects_invalid_purpose():
    with pytest.raises(ValueError):
        design_plug(0.2159, 100, 0.1, purpose="not_a_real_purpose", base_depth=2000)


def test_design_plug_rejects_base_depth_less_than_length():
    with pytest.raises(ValueError):
        design_plug(0.2159, required_length=100, excess_factor=0.1, purpose="suspension", base_depth=50)


def test_design_plug_all_purposes_accepted():
    for purpose in ("sidetrack", "suspension", "abandonment"):
        plug = design_plug(0.2159, 50, 0.1, purpose=purpose, base_depth=1000)
        assert plug.purpose == purpose
