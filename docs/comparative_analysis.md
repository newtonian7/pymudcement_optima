# Comparative Analysis

This section evaluates PyMudCement-Optima's outputs against standard
industry practice conventions for the same case study used in the
Mathematical Validation section (12¼ in hole × 9⅝ in casing, 500 m
cemented interval, 15% excess).

Note for students finalising this section: replace the general industry
figures below with specific published guidance from a named cementing
service company's technical manual or case study (e.g. a Halliburton,
SLB, or Baker Hughes cementing design guide), citing your source. The
ranges below are the commonly-taught industry conventions and are a
starting point, not a substitute for that citation.

## 1. Excess/washout factor

Industry practice for open-hole cementing typically applies a 10–20%
excess factor for reasonably in-gauge hole sections, with 20–50%+ used in
known washout-prone or unconsolidated formations, and figures approaching
or exceeding 100% reserved for severe caliper-confirmed washout zones.
The software's default/tested value of 15% sits squarely inside the
"typical, reasonably in-gauge" range, and `REALISTIC_EXCESS_MAX = 1.0`
(100%) is set at the point where field practice would normally require
caliper-log confirmation rather than a blanket excess assumption — this
matches how excess factors are actually applied and flagged in practice.

**Assessment:** Aligned with standard practice. The software does not
currently ingest caliper log data to compute a depth-varying excess
profile (a common refinement in real jobs) — this is a reasonable scope
limitation for the capstone and should be named explicitly as a
limitation in the Introduction/Design Basis section.

## 2. Cement slurry density and additive selection vs. BHCT

Standard Class G cement slurry densities for surface/intermediate casing
jobs typically fall in the 1800–2000 kg/m³ (15–16.7 ppg) range depending
on additive package, broadly consistent with the software's table (1900
kg/m³ for BHCT below 90°C, rising to 2000 kg/m³ for the highest-BHCT
tier as heavier additive packages are introduced). Retarder selection
tied to BHCT (rather than a single fixed additive package) mirrors real
cementing engineering practice, where lignosulfonate-based retarders are
typical for low-to-moderate BHCT and more aggressive high-temperature
retarders plus silica flour (to prevent strength retrogression above
~110°C) are standard for deeper/hotter wells.

**Assessment:** Directionally correct and pedagogically sound, but the
software's table is a simplified four-tier lookup rather than a
continuous function of BHCT, additive concentration, and slurry
rheology as used in commercial cement design software (e.g. simulators
used by major service companies that iterate additive concentrations
against a target thickening time using lab-calibrated models). The
`interpolated_max_thickening_time()` smoothing (Section 2.2) partially
addresses the discontinuity at tier boundaries but does not replace a
true additive-concentration optimisation.

## 3. Annular pressure drop / ECD

Typical field ECD increases (mud weight equivalent added by circulating
friction) for conventional vertical wells with adequately sized annuli
are commonly in the range of roughly 15–50 kg/m³ equivalent (≈0.1–0.4
ppg), consistent with this case study's result of ~33 kg/m³. For the
same job geometry but a materially tighter annular clearance (e.g. a
liner run close to bit size), the narrow-slot model's 1/gap² sensitivity
produces pressure gradients well outside the ~0.5–2.3 kPa/m range
considered realistic in field practice — this is the known limitation
documented in `hydraulics.py` and is expected to surface if an examiner
stress-tests the software with a tight-clearance input, per the syllabus's
randomised stress-testing criterion.

**Assessment:** The model is defensible for typical-to-wide annular
clearances (as demonstrated in the Mathematical Validation case study)
but should not be presented as reliable for tight-clearance liner or
slimhole scenarios without the caveat already built into the software.
A fuller treatment (e.g. solving the Bingham-plastic plug-flow region
explicitly, or using an API RP 13D-style generalized Reynolds number
approach) is the natural next step beyond this capstone's scope.

## 4. Plug bumping pressure

Field plug-bumping pressures are typically a few hundred psi to a few
thousand psi (roughly 0.5–15 MPa) above expected static differential,
depending on displacement rate and friction losses — the case study's
result of ~4.65 MPa (≈675 psi) sits within that typical range for a
moderate-depth, moderate-rate job.

**Assessment:** Aligned with standard practice, and now (after the fixes
in this revision) derived consistently from the same annular hydraulics
and column-density inputs used elsewhere in the job, rather than being
entered as an independent, potentially inconsistent number.

## Overall conclusion

For the wide-annulus, moderate-BHCT case study used throughout this
report, PyMudCement-Optima's outputs are consistent with standard
industry-practice ranges across all four major categories compared.
Its principal documented limitation — reduced reliability of the
annular-pressure-drop model at tight clearances — is disclosed to the
user rather than hidden, which is the more defensible engineering
position for a viva/stress-test setting even though it does not
eliminate the limitation itself.
