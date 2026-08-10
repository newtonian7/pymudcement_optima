# 1. Introduction & Design Basis

## 1.1 Problem statement

Manual drilling-fluid and cementing calculations are repetitive,
depth-dependent, and error-prone under time pressure — a single dropped
unit conversion or a missed safe-window check can lead to a well control
incident or a failed cement job. PyMudCement-Optima automates the
engineering calculations required to design and validate drilling fluid
properties and primary cementing operations, replacing hand calculation
and spreadsheet templates with a tested, auditable software package.

## 1.2 Design philosophy

Three decisions shaped the architecture, each made to reduce the risk of
silent errors reaching a well plan:

**SI-only calculation core, unit conversion isolated to the display
layer.** Every function in `src/pymudcement/` (hydrostatics, rheology,
hydraulics, cementing, plug design) works exclusively in SI units.
`units.py` is a pure conversion layer used only by the GUI to render
field-unit labels (ppg, psi, bbl, °F, etc.) — it is never imported by a
calculation module. This means a user switching the GUI's unit toggle
between SI and Field can never change the number a calculation actually
receives, which in turn means the values reported in the Mathematical
Validation section of this report are guaranteed to match what the
software computes regardless of which unit system the user views it in.

**No hardcoded or default engineering values.** Every input to a
calculation traces back to either a user-entered value or a parsed mud
report / pressure profile (`io_utils.py`). All engineering functions run
their inputs through `validate_positive()` (or an equivalent explicit
check) before calculating anything, and raise a descriptive `ValueError`
rather than silently substituting a default when an input is missing or
physically nonsensical (e.g. a hole diameter smaller than the casing OD
it's meant to contain).

**Known modelling limitations are surfaced, not hidden.** Where a module
uses a simplified engineering model — most notably the narrow-slot
(Hele-Shaw) approximation for annular pressure drop, which becomes
unreliable at tight annular clearances — the limitation is documented in
the module's docstring and actively flagged to the user in the GUI with
a reasonableness warning, rather than presenting an unvalidated number
with false confidence. This is deliberate: the syllabus's viva stress-
testing criterion explicitly rewards software that fails predictably and
transparently under extreme inputs rather than failing silently.

## 1.3 Architecture

```
src/pymudcement/          Pure calculation core (SI units only, no I/O, no GUI)
  hydrostatics.py         Density & Pressure Balance   (SPE pillar 1)
  rheology.py              Rheological Profiling         (SPE pillar 1)
  hydraulics.py            System Hydraulics & Hole Cleaning (SPE pillar 1)
  cementing.py              Volumetric Modelling, Slurry Design, Operational Limits (SPE pillar 2)
  plug_design.py            Suspension & Abandonment      (SPE pillar 2)
  io_utils.py                Mud report / pressure profile parsing, input validation
  units.py                    SI <-> Field unit conversion (display layer only)

app/streamlit_app.py       GUI — one page per SPE sub-capability (1.1-1.4, 2.1-2.4),
                            plus an Export Report page that assembles a digital
                            "Cementing Job Procedure Sheet" from whichever sections
                            were visited that session

tests/                     pytest suite: one file per calculation module, covering
                            hand-calculated values, invariants (e.g. minimum_mud_weight
                            round-trips through hydrostatic_pressure), and error paths
```

Each GUI page calls the calculation core through a `safe_call()` wrapper
that catches `ValueError` and surfaces it as an in-app warning instead of
crashing — this is what lets the software respond gracefully to the
randomised, deliberately extreme inputs described in the syllabus's viva
stress-testing criterion, rather than throwing an unhandled exception in
front of the examiner panel.

## 1.4 Alignment with SPE industry criteria

The two-pillar structure mirrors the brief directly: the Drilling Fluids
& Hydraulics Engine addresses density/pressure balance, rheological
profiling, system hydraulics, and hole cleaning; the Cementing
Engineering Module addresses volumetric modelling, slurry design and
pump time, operational limits (plug bumping pressure), and suspension/
abandonment plug design. Within each area the software implements the
specific SPE-referenced competencies named in the brief — for example,
hole cleaning adequacy is assessed via a cuttings transport ratio driven
by a slip velocity derived from cuttings size/density and fluid
rheology (a Stokes/Newton settling correlation), rather than an assumed
constant, so the "hydraulics and fluid properties necessary to transport
drill cuttings safely to the surface" are genuinely computed from well
and fluid data rather than guessed.

## 1.5 Scope limitations (acknowledged)

- The annular pressure drop model is a narrow-slot approximation
  appropriate for the capstone's scope; it is not reliable for
  tight-clearance liner/slimhole geometries (see Comparative Analysis).
- The cement additive lookup table is a four-tier simplification of what
  commercial cement design software treats as a continuous,
  concentration-optimised model.
- The excess/washout factor is a single user-entered value per interval
  rather than a depth-varying profile derived from caliper log data.

These are named explicitly here, rather than discovered by the examiner
panel, because a defensible engineering tool states its own boundaries.
