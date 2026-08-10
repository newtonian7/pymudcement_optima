"""
streamlit_app.py

GUI entry point for PyMudCement-Optima.

Run with:
    streamlit run app/streamlit_app.py

Navigation mirrors the project brief (PENG258-PROJECT-2026 syllabus) exactly:
two engineering pillars, each with four sub-capabilities, so exploring the
app maps 1:1 onto reading the manual.

    1. Drilling Fluids & Hydraulics Engine
       1.1 Density & Pressure Balance
       1.2 Rheological Profiling
       1.3 System Hydraulics
       1.4 Hole Cleaning Automation
    2. Cementing Engineering Module
       2.1 Volumetric Modelling
       2.2 Slurry Design & Pump Time
       2.3 Operational Limits
       2.4 Suspension & Abandonment

Unit system (SI / Field): all internal calculations always use SI — the
values validated in the Mathematical Validation report never change. The
toggle only converts what is *displayed*, using the canonical, tested
conversion functions in src/pymudcement/units.py.

Note: PV/YP derived from raw viscometer dial readings (1.2 Rheological
Profiling, manual-entry path) are shown in their original raw units
regardless of the toggle — see rheology.py's docstring on this
simplification. The 1.3 System Hydraulics page's PV/YP inputs ARE true SI
(Pa·s, Pa) and do convert.
"""

import sys
import tempfile
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import streamlit as st
import pandas as pd

from pymudcement import units
from pymudcement.hydrostatics import hydrostatic_pressure, minimum_mud_weight, check_safe_window
from pymudcement.rheology import derive_pv_yp, shear_stress
from pymudcement.hydraulics import (
    annular_pressure_drop,
    equivalent_circulating_density,
    hole_cleaning_check,
    cuttings_slip_velocity,
)
from pymudcement.cementing import (
    slurry_volume_summary,
    select_slurry_design,
    plug_bumping_pressure,
    hydrostatic_differential,
    REALISTIC_EXCESS_MAX,
)
from pymudcement.plug_design import design_plug
from pymudcement.io_utils import load_pressure_profile, load_mud_report


def _save_upload_to_temp(uploaded_file):
    suffix = Path(uploaded_file.name).suffix
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp.write(uploaded_file.getvalue())
    tmp.close()
    return tmp.name


def safe_call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ValueError as e:
        st.warning(f"⚠️ Input error: {e}")
        return None


def upload_and_select(label, help_text, loader_fn, key_prefix):
    with st.expander(f"📂 {label}"):
        st.caption(help_text)
        upload = st.file_uploader("Choose a file", type=["csv", "xlsx", "xls"], key=f"{key_prefix}_upload")
        if upload is None:
            return None
        try:
            df = loader_fn(_save_upload_to_temp(upload))
        except (ValueError, FileNotFoundError) as e:
            st.error(f"Could not load file: {e}")
            return None
        st.dataframe(df, use_container_width=True)
        depth = st.selectbox("Use values at depth:", df["depth"].tolist(), key=f"{key_prefix}_depth")
        return df[df["depth"] == depth].iloc[0]


# ============================== UNIT SYSTEM ==============================
def unit_system():
    return st.session_state.get("unit_system", "SI")


def unit_number_input(qty, label, si_value, si_min=0.0, si_step=1.0, key=None, help=None, fmt=None):
    spec = units.UNIT_TYPES[qty]
    if unit_system() == "SI":
        return st.number_input(f"{label} ({spec['si']})", min_value=si_min, value=si_value, step=si_step, key=key, help=help, format=fmt)
    to_field, to_si = spec["to_field"], spec["to_si"]
    field_step = si_step * 9.0 / 5.0 if qty == "temperature" else to_field(si_step)
    disp = st.number_input(f"{label} ({spec['field']})", min_value=to_field(si_min), value=to_field(si_value), step=field_step, key=key, help=help, format=fmt)
    return to_si(disp)


def fmt_value(qty, si_value, decimals=2):
    spec = units.UNIT_TYPES[qty]
    if unit_system() == "SI":
        return f"{si_value:,.{decimals}f} {spec['si']}"
    return f"{spec['to_field'](si_value):,.{decimals}f} {spec['field']}"


def conv_val(qty, si_value):
    spec = units.UNIT_TYPES[qty]
    return spec["to_field"](si_value) if unit_system() == "Field" else si_value


def unit_label(qty):
    spec = units.UNIT_TYPES[qty]
    return spec["field"] if unit_system() == "Field" else spec["si"]


# ============================== THEMES ==============================
THEMES = {
    "Navy Blue":  {"grad": ("#1F3864", "#2E5C8A", "#4A90D9"), "accent": "#4A90D9"},
    "Ocean Dark": {"grad": ("#012A4A", "#013A63", "#2A6F97"), "accent": "#2A6F97"},
    "Emerald":    {"grad": ("#014D4E", "#02696A", "#04A777"), "accent": "#04A777"},
    "Sunset":     {"grad": ("#6A040F", "#D00000", "#FFBA08"), "accent": "#FFBA08"},
}

st.set_page_config(page_title="PyMudCement-Optima", layout="wide", page_icon="🛢️")


# ============================== WELCOME MESSAGE ==============================
@st.dialog("🛢️ Welcome to PyMudCement-Optima")
def _welcome_dialog():
    st.markdown(
        """
**Intelligent Mud & Cement Design Suite** — PENG 258 Capstone Project,
Department of Petroleum and Natural Gas Engineering, UENR.

This tool automates the two core engineering pillars of a drilling
programme:

1. **Drilling Fluids & Hydraulics Engine** — mud weight & pore pressure
   balance, PV/YP rheology, annular hydraulics/ECD, and hole-cleaning checks.
2. **Cementing Engineering Module** — slurry/spacer/displacement volumes,
   slurry design & pump time, plug bumping pressure, and P&A plug design.

**Getting started:**
- Use the **Module** and **Section** menus in the sidebar to move between
  the eight sub-capabilities (1.1–1.4, 2.1–2.4).
- Every calculation runs in **SI units internally**; use the sidebar's
  **Units** toggle to display results in Field units without changing the
  underlying numbers.
- You can upload your own pressure profile / mud report CSVs, or just use
  the pre-filled example values to explore the tool.
- Visit **📄 Export Report** at the end to download a combined results
  sheet of everything you've computed this session.

⚠️ *This is an educational engineering tool built for a coursework
capstone — always sanity-check outputs against manual calculations and
established industry practice before relying on them.*
"""
    )
    if st.button("Get started →", type="primary", use_container_width=True):
        st.session_state["welcomed"] = True
        st.rerun()


if not st.session_state.get("welcomed", False):
    _welcome_dialog()

st.sidebar.title("Navigation")
theme_name = st.sidebar.selectbox("🎨 Theme", list(THEMES.keys()), key="theme_select")
st.session_state["unit_system"] = st.sidebar.radio("📐 Units", ["SI", "Field"], horizontal=True, key="unit_system_widget")
theme = THEMES[theme_name]
c1, c2, c3 = theme["grad"]
accent = theme["accent"]

st.markdown(f"""
<style>
.gradient-header {{
    background: linear-gradient(90deg, {c1} 0%, {c2} 55%, {c3} 100%);
    padding: 1.5rem 2rem; border-radius: 12px; margin-bottom: 1.5rem;
}}
.gradient-header h1 {{ color: white; margin: 0; font-size: 2.2rem; }}
.gradient-header p {{ color: #DCE6F1; margin: 0.3rem 0 0 0; font-size: 1.05rem; }}
section[data-testid="stSidebar"] {{ background: linear-gradient(180deg, #0E1117 0%, {c1}33 100%); }}
section[data-testid="stSidebar"] * {{ color: #FAFAFA !important; }}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {{
    color: #D4DEE8 !important;
    opacity: 1 !important;
    font-weight: 500;
}}
section[data-testid="stSidebar"] label p {{ font-weight: 500; }}
</style>
<div class="gradient-header">
    <h1>🛢️ PyMudCement-Optima</h1>
    <p>Intelligent Mud &amp; Cement Design Suite</p>
</div>
""", unsafe_allow_html=True)

st.sidebar.divider()
main_module = st.sidebar.radio(
    "📚 Module",
    ["1. Drilling Fluids & Hydraulics Engine", "2. Cementing Engineering Module", "📄 Export Report"],
)

SUB_PAGES = {
    "1. Drilling Fluids & Hydraulics Engine": [
        "1.1 Density & Pressure Balance",
        "1.2 Rheological Profiling",
        "1.3 System Hydraulics",
        "1.4 Hole Cleaning Automation",
    ],
    "2. Cementing Engineering Module": [
        "2.1 Volumetric Modelling",
        "2.2 Slurry Design & Pump Time",
        "2.3 Operational Limits",
        "2.4 Suspension & Abandonment",
    ],
}

if main_module in SUB_PAGES:
    page = st.sidebar.radio("Section", SUB_PAGES[main_module])
else:
    page = "📄 Export Report"

st.sidebar.divider()
if unit_system() == "Field":
    st.sidebar.caption("⚠️ Displaying Field units — all internal math stays SI.")

# Result variables tracked across the whole run, for the Export Report page.
min_mw = hyd_pressure = window = tvd = designed_mud_weight = frac_gradient = None
pv_value = yp_value = tau = shear_rate_query = None
dp = ecd = clean_ok = None
summary = design = p_bump = c_excess = None
plug = None

# ============================== 1.1 DENSITY & PRESSURE BALANCE ==============================
if page == "1.1 Density & Pressure Balance":
    st.header("1.1 Density & Pressure Balance")

    profile_row = upload_and_select(
        "Upload a pore pressure / fracture gradient profile (CSV/XLSX)",
        "Expected columns: depth, pore_pressure_gradient, frac_gradient (kg/m³ equivalent density, SI)",
        load_pressure_profile, "profile",
    )

    col_in, col_out = st.columns(2)
    with col_in:
        st.subheader("Inputs")
        default_tvd = float(profile_row["depth"]) if profile_row is not None else 3000.0
        default_frac = float(profile_row["frac_gradient"]) if profile_row is not None else 1650.0

        tvd = unit_number_input("length", "True vertical depth, TVD (h)", default_tvd, si_min=1.0, si_step=50.0)

        if profile_row is not None:
            st.info(f"Using uploaded pore pressure gradient: {fmt_value('density', float(profile_row['pore_pressure_gradient']), 1)} (from file, SI stored)")
            pore_pressure_gradient_from_file = float(profile_row["pore_pressure_gradient"])
        else:
            pore_pressure_mpa = unit_number_input("pressure_mpa", "Formation pore pressure", 35.0, si_min=0.1, si_step=0.5)
            pore_pressure_gradient_from_file = None

        frac_gradient = unit_number_input("density", "Fracture gradient, equivalent mud density", default_frac, si_min=1.0, si_step=10.0)
        designed_mud_weight = unit_number_input("density", "Designed mud weight (ρ_mud)", 1250.0, si_min=1.0, si_step=10.0)

    with col_out:
        st.subheader("Results")
        if pore_pressure_gradient_from_file is not None:
            min_mw = pore_pressure_gradient_from_file
        else:
            min_mw = safe_call(minimum_mud_weight, pore_pressure_mpa * 1_000_000, tvd)

        if min_mw is not None:
            hyd_pressure = safe_call(hydrostatic_pressure, designed_mud_weight, tvd)
        if min_mw is not None and hyd_pressure is not None:
            window = safe_call(check_safe_window, designed_mud_weight, min_mw, frac_gradient)

        if window is not None:
            st.metric("Minimum mud weight required (per brief)", fmt_value("density", min_mw, 1))
            st.metric("Hydrostatic pressure, P_hyd = ρ_mud·g·h", fmt_value("pressure_mpa", hyd_pressure / 1e6))
            (st.success if window.is_safe else st.error)(window.message)

            chart_df = pd.DataFrame(
                {unit_label("density"): [conv_val("density", min_mw), conv_val("density", designed_mud_weight), conv_val("density", frac_gradient)]},
                index=["Min required", "Designed", "Frac gradient"],
            )
            st.bar_chart(chart_df, color=accent)

# ============================== 1.2 RHEOLOGICAL PROFILING ==============================
elif page == "1.2 Rheological Profiling":
    st.header("1.2 Rheological Profiling")
    st.caption("PV/YP here use raw viscometer units regardless of the Units toggle — see rheology.py docstring.")

    mud_report_row = upload_and_select(
        "Upload a mud report (CSV/XLSX)", "Expected columns: depth, mud_weight, pv, yp",
        load_mud_report, "mudreport",
    )

    col_rin, col_rout = st.columns(2)
    with col_rin:
        if mud_report_row is not None:
            st.info(f"Using uploaded report: PV={mud_report_row['pv']:.1f}, YP={mud_report_row['yp']:.1f} "
                    f"(mud weight {mud_report_row['mud_weight']:.0f} kg/m³) at depth {mud_report_row['depth']:.0f} m")
        else:
            st.subheader("Viscometer Dial Readings")
            dial_600 = st.number_input("Dial reading at 600 rpm (θ₆₀₀)", min_value=1.0, value=40.0, step=1.0)
            dial_300 = st.number_input("Dial reading at 300 rpm (θ₃₀₀)", min_value=1.0, value=25.0, step=1.0)
        shear_rate_query = st.number_input("Shear rate to evaluate, γ (1/s)", min_value=1.0, value=511.0, step=10.0,
                                            help="511 s⁻¹ corresponds to the standard 300 rpm viscometer speed.")

    with col_rout:
        st.subheader("Derived Rheology")
        if mud_report_row is not None:
            pv_value, yp_value = float(mud_report_row["pv"]), float(mud_report_row["yp"])
        else:
            profile = safe_call(derive_pv_yp, dial_600, dial_300)
            if profile is not None:
                pv_value, yp_value = profile.plastic_viscosity, profile.yield_point

        if pv_value is not None:
            st.metric("Plastic Viscosity, PV (μ_p)", f"{pv_value:.1f}")
            st.metric("Yield Point, YP (τ_y)", f"{yp_value:.1f}")
            tau = safe_call(shear_stress, yp_value, pv_value, shear_rate_query)
            if tau is not None:
                st.metric(f"Shear stress τ at γ={shear_rate_query:.0f} 1/s", f"{tau:,.1f}")

                rates = list(range(0, 1001, 50))
                curve_df = pd.DataFrame({"Shear stress, τ = YP + PV·γ": [yp_value + pv_value * r for r in rates]}, index=rates)
                st.caption("Rheogram: shear stress vs. shear rate (Bingham-Plastic model)")
                st.line_chart(curve_df, color=accent)

                # --- Alert interpretation of the rheology / rheogram ---
                ratio = yp_value / pv_value if pv_value else 0
                if ratio < 0.5:
                    st.warning(
                        f"⚠️ **YP/PV ratio = {ratio:.2f} (low).** The fluid's yield point is low relative to its "
                        "plastic viscosity — cuttings-carrying capacity at low shear rates (e.g. in the annulus "
                        "during connections) may be weak. Consider raising YP for better hole cleaning; "
                        "cross-check against the 1.4 Hole Cleaning Automation result."
                    )
                elif ratio <= 1.5:
                    st.success(
                        f"✅ **YP/PV ratio = {ratio:.2f} (typical).** This is within the range commonly seen in "
                        "well-conditioned water-based drilling fluids, indicating a reasonable balance between "
                        "pumpability (low PV) and cuttings-carrying capacity (adequate YP)."
                    )
                else:
                    st.warning(
                        f"⚠️ **YP/PV ratio = {ratio:.2f} (high).** The fluid is strongly shear-thinning — good "
                        "gel/carrying strength at rest, but watch for excessive pump (surge/swab and friction) "
                        "pressures at low circulation rates. Confirm against the 1.3 System Hydraulics pressure-drop result."
                    )
                st.caption("Interpretation is a qualitative, rule-of-thumb guide (YP/PV ratio), not a pass/fail "
                           "spec — the project brief does not define a hard threshold for this ratio.")

# ============================== 1.3 SYSTEM HYDRAULICS ==============================
elif page == "1.3 System Hydraulics":
    st.header("1.3 System Hydraulics")
    col_hin, col_hout = st.columns(2)

    with col_hin:
        st.subheader("Inputs")
        h_pv = unit_number_input("viscosity", "Plastic Viscosity, PV (μ_p)", 0.02, si_min=0.001, si_step=0.001, fmt="%.4f")
        h_yp = unit_number_input("yield_point", "Yield Point, YP (τ_y)", 5.0, si_min=0.0, si_step=0.5)
        h_flow_rate = unit_number_input("flow_rate", "Flow rate, Q", 0.03, si_min=0.001, si_step=0.001, fmt="%.4f")
        h_hole_d = unit_number_input("length", "Hole diameter (D_hole)", 0.2159, si_min=0.01, si_step=0.01, fmt="%.4f")
        h_pipe_d = unit_number_input("length", "Drillpipe OD (D_pipe)", 0.127, si_min=0.01, si_step=0.01, fmt="%.4f")
        h_length = unit_number_input("length", "Interval length, L", 1000.0, si_min=1.0, si_step=50.0)
        h_static_mw = unit_number_input("density", "Static mud weight (ρ_mud)", 1250.0, si_min=1.0, si_step=10.0)
        h_tvd = unit_number_input("length", "TVD for ECD calc (h)", 3000.0, si_min=1.0, si_step=50.0)

    with col_hout:
        st.subheader("Results")
        dp = safe_call(annular_pressure_drop, h_pv, h_yp, h_flow_rate, h_hole_d, h_pipe_d, h_length)
        if dp is not None:
            ecd = safe_call(equivalent_circulating_density, h_static_mw, dp, h_tvd)
            st.metric("Annular pressure drop, ΔP", fmt_value("pressure_mpa", dp / 1e6, 3))
            if ecd is not None:
                st.metric("Equivalent Circulating Density (ECD)", fmt_value("density", ecd, 1))
                st.caption("Per brief: ECD prevents wellbore instability and lost circulation.")

            gradient_pa_per_m = dp / h_length
            annular_clearance = (h_hole_d - h_pipe_d) / 2
            if gradient_pa_per_m > 5000:
                st.warning(
                    f"⚠️ Computed pressure gradient of {gradient_pa_per_m/1000:,.2f} kPa/m is far above "
                    f"typical field ranges (~0.5–2.3 kPa/m). Annular clearance here is "
                    f"{annular_clearance*1000:,.1f} mm — the narrow-slot approximation (see hydraulics.py "
                    "docstring) becomes unreliable at tight clearances since the model scales as 1/clearance². "
                    "This is a known model limitation, not necessarily an input error — verify against a full "
                    "annular flow model before using this for actual well planning."
                )

# ============================== 1.4 HOLE CLEANING AUTOMATION ==============================
elif page == "1.4 Hole Cleaning Automation":
    st.header("1.4 Hole Cleaning Automation")
    st.caption(
        "Cuttings slip velocity is derived from cuttings size/density and fluid rheology "
        "(Stokes/Newton settling correlation — see hydraulics.py) rather than typed in directly, "
        "so it stays consistent with actual well/fluid data."
    )
    col_hcin, col_hcout = st.columns(2)

    with col_hcin:
        st.subheader("Inputs")
        h_rop = unit_number_input("velocity", "Rate of penetration, ROP", 0.01, si_min=0.001, si_step=0.001, fmt="%.4f")
        h_ann_vel = unit_number_input("velocity", "Annular velocity", 0.9, si_min=0.01, si_step=0.05)
        h_hole_d2 = unit_number_input("length", "Hole diameter (D_hole)", 0.2159, si_min=0.01, si_step=0.01, fmt="%.4f", key="hc_hole_d")
        h_pipe_d2 = unit_number_input("length", "Drillpipe OD (D_pipe)", 0.127, si_min=0.01, si_step=0.01, fmt="%.4f", key="hc_pipe_d")
        h_pv2 = unit_number_input("viscosity", "Plastic Viscosity, PV", 0.02, si_min=0.001, si_step=0.001, fmt="%.4f", key="hc_pv")
        h_yp2 = unit_number_input("yield_point", "Yield Point, YP", 5.0, si_min=0.0, si_step=0.5, key="hc_yp")
        h_cut_d = unit_number_input("length", "Cuttings diameter", 0.006, si_min=0.0005, si_step=0.001, fmt="%.4f", key="hc_cut_d")
        h_cut_rho = unit_number_input("density", "Cuttings (rock) density", 2600.0, si_min=1.0, si_step=50.0, key="hc_cut_rho")
        h_fluid_rho = unit_number_input("density", "Drilling fluid density", 1250.0, si_min=1.0, si_step=10.0, key="hc_fluid_rho")

    with col_hcout:
        st.subheader("Results")
        slip_result = safe_call(
            cuttings_slip_velocity,
            h_cut_d, h_cut_rho, h_fluid_rho, h_yp2, h_pv2, h_hole_d2, h_pipe_d2, h_ann_vel,
        )
        if slip_result is not None:
            st.metric("Derived cuttings slip velocity", fmt_value("velocity", slip_result.slip_velocity, 4))
            st.caption(f"Settling regime: {slip_result.regime} (Re = {slip_result.reynolds_number:.3g})")

            h_slip_vel = slip_result.slip_velocity
            clean_ok = safe_call(hole_cleaning_check, h_rop, h_ann_vel, h_slip_vel)
            if clean_ok is not None:
                (st.success if clean_ok else st.error)(
                    "Hole cleaning: ADEQUATE — cuttings transport ratio meets threshold." if clean_ok
                    else "Hole cleaning: INADEQUATE — increase annular velocity or reduce slip velocity."
                )
                velocity_df = pd.DataFrame({unit_label("velocity"): [conv_val("velocity", h_ann_vel), conv_val("velocity", h_slip_vel)]},
                                            index=["Annular velocity", "Cuttings slip velocity"])
                st.bar_chart(velocity_df, color=accent)

# ============================== 2.1 VOLUMETRIC MODELLING ==============================
elif page == "2.1 Volumetric Modelling":
    st.header("2.1 Volumetric Modelling")
    col_cin, col_cout = st.columns(2)

    with col_cin:
        st.subheader("Job Geometry")
        c_hole_d = unit_number_input("length", "Open hole diameter (D_hole)", 0.3111, si_min=0.01, si_step=0.01, fmt="%.4f")
        c_casing_od = unit_number_input("length", "Casing OD (D_casing)", 0.2445, si_min=0.01, si_step=0.01, fmt="%.4f")
        c_cement_len = unit_number_input("length", "Cement interval length, L", 500.0, si_min=1.0, si_step=10.0)
        c_spacer_len = unit_number_input("length", "Spacer interval length", 100.0, si_min=1.0, si_step=10.0)
        c_disp_vol = unit_number_input("volume", "Displacement volume", 20.0, si_min=0.1, si_step=1.0)
        c_excess = st.number_input("Excess/washout factor, We (dimensionless)", min_value=0.0, value=0.15, step=0.05, format="%.2f")

    with col_cout:
        st.subheader("Volumetric Summary")
        summary = safe_call(slurry_volume_summary, c_hole_d, c_casing_od, c_cement_len, c_spacer_len, c_disp_vol, c_excess)
        if summary is not None:
            st.metric("Cement (slurry) volume, V_ann", fmt_value("volume", summary["cement_volume"]))
            st.metric("Spacer volume", fmt_value("volume", summary["spacer_volume"]))
            st.metric("Displacement volume", fmt_value("volume", summary["displacement_volume"]))
            st.metric("Total job volume", fmt_value("volume", summary["total"]))

            vol_df = pd.DataFrame(
                {unit_label("volume"): [conv_val("volume", summary["cement_volume"]), conv_val("volume", summary["spacer_volume"]), conv_val("volume", summary["displacement_volume"])]},
                index=["Cement", "Spacer", "Displacement"],
            )
            st.bar_chart(vol_df, color=accent)

            if c_excess > REALISTIC_EXCESS_MAX:
                st.warning(f"⚠️ Excess/washout factor of {c_excess*100:.0f}% is unusually severe — even "
                           "field-documented washout zones are typically ≤100%. Verify against caliper log data.")

# ============================== 2.2 SLURRY DESIGN & PUMP TIME ==============================
elif page == "2.2 Slurry Design & Pump Time":
    st.header("2.2 Slurry Design & Pump Time")
    col_sin, col_sout = st.columns(2)

    with col_sin:
        st.subheader("Inputs")
        c_bhct = unit_number_input("temperature", "Bottom-hole circulating temperature, BHCT", 85.0, si_min=1.0, si_step=5.0)
        c_target_time = st.number_input("Target thickening (pump) time (min)", min_value=1.0, value=200.0, step=10.0)

    with col_sout:
        st.subheader("Slurry Design")
        design = safe_call(select_slurry_design, c_bhct, c_target_time)
        if design is not None:
            st.write(f"**Density:** {fmt_value('density', design.density, 0)}")
            st.write(f"**Additives:** {', '.join(design.additives)}")
            st.write(f"**Thickening (pump) time:** {design.thickening_time:.0f} min")
            if design.interpolated_time_margin is not None:
                st.metric("Estimated design margin (SciPy-interpolated)", f"{design.interpolated_time_margin:+.0f} min")
                if design.interpolated_time_margin < 0:
                    st.warning("⚠️ Negative margin — target thickening time is close to or beyond what this "
                               "additive tier can smoothly support near this BHCT; consider a higher-retarder design.")
            if design.warning:
                st.warning(f"⚠️ {design.warning}")

# ============================== 2.3 OPERATIONAL LIMITS ==============================
elif page == "2.3 Operational Limits":
    st.header("2.3 Operational Limits")
    st.caption(
        "Friction pressure defaults to the annular pressure drop already computed in "
        "1.3 System Hydraulics (if you've visited that page this session), and the "
        "hydrostatic differential is derived from column densities and TVD rather than "
        "typed in directly — so this section stays consistent with the rest of the job."
    )
    col_oin, col_oout = st.columns(2)

    with col_oin:
        st.subheader("Inputs")
        c_disp_vol2 = unit_number_input("volume", "Displacement volume", 20.0, si_min=0.1, si_step=1.0, key="op_disp_vol")

        friction_default = dp if dp is not None else 300_000.0
        if dp is not None:
            st.caption(f"Using annular pressure drop from 1.3 System Hydraulics: {fmt_value('pressure_mpa', dp/1e6, 3)}")
        c_friction_p = unit_number_input("pressure_pa", "Friction pressure", friction_default, si_min=0.0, si_step=10_000.0, fmt="%.1f", key="op_friction")

        st.markdown("**Hydrostatic differential inputs**")
        c_cement_rho = unit_number_input("density", "Cement column density", 1900.0, si_min=1.0, si_step=10.0, key="op_cement_rho")
        c_disp_rho = unit_number_input("density", "Displacement fluid density", 1200.0, si_min=1.0, si_step=10.0, key="op_disp_rho")
        c_op_tvd = unit_number_input("length", "TVD of cemented interval", 3000.0, si_min=1.0, si_step=50.0, key="op_tvd")

    with col_oout:
        st.subheader("Results")
        c_hydro_diff = safe_call(hydrostatic_differential, c_cement_rho, c_disp_rho, c_op_tvd)
        if c_hydro_diff is not None:
            st.metric("Derived hydrostatic differential", fmt_value("pressure_mpa", c_hydro_diff / 1e6, 3))
            p_bump = safe_call(plug_bumping_pressure, c_disp_vol2, c_friction_p, c_hydro_diff)
            if p_bump is not None:
                st.metric("Plug bumping pressure", fmt_value("pressure_mpa", p_bump / 1e6, 3))
                st.caption("Safe operational limit for the rig crew, per the project brief.")

# ============================== 2.4 SUSPENSION & ABANDONMENT ==============================
elif page == "2.4 Suspension & Abandonment":
    st.header("2.4 Suspension & Abandonment")
    col_pin, col_pout = st.columns(2)

    with col_pin:
        st.subheader("Inputs")
        p_hole_d = unit_number_input("length", "Hole diameter at plug depth", 0.2159, si_min=0.01, si_step=0.01, fmt="%.4f")
        p_length = unit_number_input("length", "Required plug length", 100.0, si_min=1.0, si_step=10.0)
        p_excess = st.number_input("Excess/washout factor, We (dimensionless)", min_value=0.0, value=0.10, step=0.05, format="%.2f")
        p_purpose = st.selectbox("Purpose", ["abandonment", "suspension", "sidetrack"])
        p_base_depth = unit_number_input("length", "Base (bottom) depth of plug (TVD)", 2000.0, si_min=1.0, si_step=50.0)

    with col_pout:
        st.subheader("Results")
        plug = safe_call(design_plug, p_hole_d, p_length, p_excess, p_purpose, p_base_depth)
        if plug is not None:
            st.metric("Plug volume", fmt_value("volume", plug.volume))
            st.metric("Top depth", fmt_value("length", plug.top_depth, 1))
            st.metric("Bottom depth", fmt_value("length", plug.bottom_depth, 1))
            st.success(f"Plug designed for **{plug.purpose}** — spans {fmt_value('length', plug.top_depth, 0)} to {fmt_value('length', plug.bottom_depth, 0)} TVD.")

            depth_df = pd.DataFrame({unit_label("length"): [conv_val("length", plug.top_depth), conv_val("length", plug.bottom_depth)]}, index=["Top", "Bottom"])
            st.bar_chart(depth_df, color=accent)

# ============================== EXPORT REPORT ==============================
elif page == "📄 Export Report":
    st.header("Export Full Results Report")
    st.caption("⚠️ Visit each other section at least once this session so its results are available below. "
                "Report values are always in SI, matching the Mathematical Validation report, regardless of the Units toggle.")

    lines = [
        "=" * 70,
        "PyMudCement-Optima — Results Report (SI units)",
        "PENG 258: Drilling Engineering 1 — Capstone Project, UENR",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 70,
        "\n--- 1.1 DENSITY & PRESSURE BALANCE ---",
    ]
    if window is not None:
        lines += [
            f"TVD: {tvd:,.1f} m",
            f"Minimum mud weight required: {min_mw:,.1f} kg/m3",
            f"Designed mud weight: {designed_mud_weight:,.1f} kg/m3",
            f"Fracture gradient: {frac_gradient:,.1f} kg/m3",
            f"Hydrostatic pressure at TVD: {hyd_pressure/1e6:,.3f} MPa",
            f"Safe window check: {window.message}",
        ]
    else:
        lines.append("(not computed this session — visit 1.1 Density & Pressure Balance)")

    lines.append("\n--- 1.2 RHEOLOGICAL PROFILING (PV/YP) ---")
    if pv_value is not None:
        lines += [f"Plastic Viscosity (PV): {pv_value:.2f}", f"Yield Point (YP): {yp_value:.2f}"]
        if tau is not None:
            lines.append(f"Shear stress @ {shear_rate_query:.0f} 1/s: {tau:,.2f}")
    else:
        lines.append("(not computed this session — visit 1.2 Rheological Profiling)")

    lines.append("\n--- 1.3 SYSTEM HYDRAULICS ---")
    if dp is not None:
        lines.append(f"Annular pressure drop: {dp/1e6:,.4f} MPa")
        if ecd is not None:
            lines.append(f"ECD: {ecd:,.2f} kg/m3")
    else:
        lines.append("(not computed this session — visit 1.3 System Hydraulics)")

    lines.append("\n--- 1.4 HOLE CLEANING AUTOMATION ---")
    if clean_ok is not None:
        lines.append(f"Hole cleaning adequacy: {'ADEQUATE' if clean_ok else 'INADEQUATE'}")
    else:
        lines.append("(not computed this session — visit 1.4 Hole Cleaning Automation)")

    lines.append("\n--- 2.1 VOLUMETRIC MODELLING ---")
    if summary is not None:
        lines += [
            f"Cement volume: {summary['cement_volume']:,.4f} m3",
            f"Spacer volume: {summary['spacer_volume']:,.4f} m3",
            f"Displacement volume: {summary['displacement_volume']:,.4f} m3",
            f"Total job volume: {summary['total']:,.4f} m3",
        ]
        if c_excess is not None and c_excess > REALISTIC_EXCESS_MAX:
            lines.append(f"CAUTION: excess factor {c_excess*100:.0f}% exceeds typical field practice (>100%)")
    else:
        lines.append("(not computed this session — visit 2.1 Volumetric Modelling)")

    lines.append("\n--- 2.2 SLURRY DESIGN & PUMP TIME ---")
    if design is not None:
        lines += [f"Slurry density: {design.density:,.0f} kg/m3", f"Additives: {', '.join(design.additives)}",
                   f"Thickening time: {design.thickening_time:.0f} min"]
        if design.interpolated_time_margin is not None:
            lines.append(f"Estimated design margin (SciPy-interpolated): {design.interpolated_time_margin:+.0f} min")
        if design.warning:
            lines.append(f"CAUTION: {design.warning}")
    else:
        lines.append("(not computed this session — visit 2.2 Slurry Design & Pump Time)")

    lines.append("\n--- 2.3 OPERATIONAL LIMITS ---")
    if p_bump is not None:
        lines.append(f"Plug bumping pressure: {p_bump/1e6:,.4f} MPa")
    else:
        lines.append("(not computed this session — visit 2.3 Operational Limits)")

    lines.append("\n--- 2.4 SUSPENSION & ABANDONMENT ---")
    if plug is not None:
        lines += [f"Purpose: {plug.purpose}", f"Plug volume: {plug.volume:,.4f} m3",
                   f"Top depth: {plug.top_depth:,.1f} m", f"Bottom depth: {plug.bottom_depth:,.1f} m"]
    else:
        lines.append("(not computed this session — visit 2.4 Suspension & Abandonment)")

    lines += ["\n" + "=" * 70, "Generated by PyMudCement-Optima — github.com/newtonian7/pymudcement-optima"]
    report_text = "\n".join(lines)

    st.text_area("Report preview", report_text, height=400)
    st.download_button("📥 Download Report (.txt)", data=report_text,
                        file_name=f"pymudcement_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                        mime="text/plain")
