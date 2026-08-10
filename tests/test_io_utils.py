"""
Tests for io_utils.py
"""

import pytest
from pymudcement.io_utils import (
    load_mud_report,
    load_pressure_profile,
    validate_positive,
)


def test_load_mud_report_valid_csv(tmp_path):
    csv_path = tmp_path / "mud_report.csv"
    csv_path.write_text("Depth,Mud_Weight,PV,YP\n1000,1200,15,10\n2000,1250,18,12\n")

    df = load_mud_report(str(csv_path))
    assert list(df.columns) == ["depth", "mud_weight", "pv", "yp"]
    assert len(df) == 2
    assert df.iloc[0]["mud_weight"] == 1200


def test_load_mud_report_missing_columns_raises(tmp_path):
    csv_path = tmp_path / "bad_mud_report.csv"
    csv_path.write_text("Depth,Mud_Weight\n1000,1200\n")

    with pytest.raises(ValueError):
        load_mud_report(str(csv_path))


def test_load_mud_report_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        load_mud_report("/nonexistent/path/mud_report.csv")


def test_load_mud_report_unsupported_format_raises(tmp_path):
    bad_path = tmp_path / "report.txt"
    bad_path.write_text("not a real report")

    with pytest.raises(ValueError):
        load_mud_report(str(bad_path))


def test_load_pressure_profile_valid_csv(tmp_path):
    csv_path = tmp_path / "profile.csv"
    csv_path.write_text(
        "Depth,Pore_Pressure_Gradient,Frac_Gradient\n1000,1100,1450\n2000,1150,1500\n"
    )

    df = load_pressure_profile(str(csv_path))
    assert set(df.columns) == {"depth", "pore_pressure_gradient", "frac_gradient"}
    assert len(df) == 2


def test_load_pressure_profile_missing_columns_raises(tmp_path):
    csv_path = tmp_path / "bad_profile.csv"
    csv_path.write_text("Depth,Pore_Pressure_Gradient\n1000,1100\n")

    with pytest.raises(ValueError):
        load_pressure_profile(str(csv_path))


def test_validate_positive_accepts_positive():
    validate_positive(5, "x")  # should not raise


def test_validate_positive_rejects_zero_and_negative():
    with pytest.raises(ValueError):
        validate_positive(0, "x")
    with pytest.raises(ValueError):
        validate_positive(-5, "x")


def test_validate_positive_rejects_none():
    with pytest.raises(ValueError):
        validate_positive(None, "x")


def test_sample_pressure_profile_matches_validated_case_study():
    """Regression check: the bundled sample data file must keep reproducing
    the numbers verified in the Mathematical Validation report."""
    import os
    sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "pressure_profile_sample.csv")
    df = load_pressure_profile(sample_path)
    row = df[df["depth"] == 3000].iloc[0]
    assert row["pore_pressure_gradient"] == pytest.approx(1189.26, rel=1e-4)
    assert row["frac_gradient"] == pytest.approx(1650)


def test_sample_mud_report_matches_validated_case_study():
    import os
    sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "mud_report_sample.csv")
    df = load_mud_report(sample_path)
    row = df[df["depth"] == 3000].iloc[0]
    assert row["pv"] == pytest.approx(15)
    assert row["yp"] == pytest.approx(10)
