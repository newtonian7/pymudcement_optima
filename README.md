# PyMudCement-Optima

**Intelligent Mud & Cement Design Suite** — a Python engineering application for drilling
fluid design and primary cementing operations, built for PENG 258 (Drilling Engineering 1),
UENR Department of Petroleum and Natural Gas Engineering.

## Overview

PyMudCement-Optima automates two core drilling engineering workflows:

1. **Drilling Fluids & Hydraulics Engine** — mud weight / pressure balance, PV/YP
   rheology, annular hydraulics, and hole-cleaning (ECD) calculations.
2. **Cementing Engineering Module** — slurry/spacer/displacement volumetrics, slurry
   design & pump time, plug bumping pressure, and P&A plug design.

## Project Structure

```
pymudcement-optima/
├── src/
│   └── pymudcement/
│       ├── __init__.py
│       ├── hydrostatics.py     # Mud weight / pore pressure balance (Eq. 1)
│       ├── rheology.py         # Bingham-Plastic model, PV/YP (Eq. 2)
│       ├── hydraulics.py       # Annular pressure drop, ECD, hole cleaning
│       ├── cementing.py        # Slurry/spacer/displacement volumes (Eq. 3), pump time
│       ├── plug_design.py      # Plug bumping pressure, P&A plug design
│       └── io_utils.py         # Mud report parsing, input validation
├── app/
│   └── streamlit_app.py        # GUI entry point
├── tests/
│   ├── test_hydrostatics.py
│   ├── test_rheology.py
│   ├── test_hydraulics.py
│   ├── test_cementing.py
│   └── test_plug_design.py
├── data/                       # Sample mud reports, benchmark validation data
├── docs/                       # Technical report drafts, hand-calc validation notes
│   ├── technical_report_outline.md
│   ├── introduction_design_basis.md   # Section 1 (drafted)
│   ├── mathematical_validation.md     # Section 2 (drafted, worked case study)
│   └── comparative_analysis.md        # Section 3 (drafted; cite a real source before submission)
├── requirements.txt
└── README.md
```

## Setup Instructions

1. **Clone the repository**
   ```bash
   git clone <repo-url>
   cd pymudcement-optima
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   pip install -e.
   ```

4. **Run the tests**
   ```bash
   pytest tests/
   ```

5. **Launch the GUI**
   ```bash
   streamlit run app/streamlit_app.py
   ```

## Dependencies

- Python 3.10+
- NumPy — numerical computation
- SciPy — used in `cementing.py` (`interpolated_max_thickening_time`) to
  linearly interpolate between additive-tier midpoints, giving a smooth
  (non-step-function) pump-time margin estimate instead of a hard jump at
  BHCT tier boundaries
- Streamlit — interactive GUI
- Pandas — mud report / data handling
- Pytest — testing

## Development Roadmap

- [x] **Month 1** — Mud & Rheology Engine (mud weight, PV/YP, safe operating window)
- [x] **Month 2** — Cementing & Hydraulics (ECD, annular pressure drop, slurry volumes, plug bumping)
- [x] **Month 3** — GUI integration, validation against benchmark data (source code + tests complete)
- [x] Technical report — Mathematical Validation and Comparative Analysis sections
      (see `docs/technical_report_outline.md` and `docs/mathematical_validation.md`)

## Deployment (GitHub + Streamlit Community Cloud, free tier)

1. **Push to GitHub**
   ```bash
   cd pymudcement-optima
   git init
   git add .
   git commit -m "PyMudCement-Optima v2"
   git branch -M main
   git remote add origin https://github.com/newtonian7/pymudcement_optima.git
   git push -u origin main
   ```

2. **Deploy on Streamlit Community Cloud**
   - Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
   - Click **New app**, pick the `pymudcement_optima` repo and the `main` branch.
   - Set **Main file path** to `app/streamlit_app.py`.
   - Click **Deploy**. The free tier builds from `requirements.txt` automatically —
     no extra config needed since this repo already has `.streamlit/config.toml`.
   - Build takes a few minutes on first deploy. Any future `git push` to `main`
     auto-redeploys the live app.

3. **After deploying**
   - The app URL will look like `https://<your-app-name>.streamlit.app` —
     add this link to your technical report's title page/appendix and to the
     GitHub repo's description.
   - If the app sleeps from inactivity (free-tier apps do), the first visitor
     after a while just needs to click "Yes, get this app back up" — this is
     normal and worth mentioning if it happens live during the viva.

## Team

- KARIKARI Mac 
- AGYEI Evans Boamah 
- DWAMENA Caleb  
- OFFEI Francisca Nketia
- ASAMPANA Gladys Akugrema

## Course Info

- Course: PENG 258 — Drilling Engineering 1
- Lecturer: Dr Yaw Akyampon Boakye-Ansah
- Submission date: 8 August 2026
