# RetireQuant V3

**A reproducible quantitative retirement simulation with an interactive Streamlit research dashboard.**

RetireQuant compares two hypothetical ₹2 crore retirement portfolios under an identical set of synthetic market returns and inflation paths. The study starts at ₹10 lakh of annual spending, uses 10,000 paths per baseline case, and examines 25–40-year horizons, 54 sensitivity rows, and alternative withdrawal rules. It is an educational case study, not personalized financial guidance.

## Dashboard

Run the open-source Streamlit app locally:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

If your Python 3.12 command is `python3`, check `python3 --version` and substitute it. On Windows, activate with `.venv\Scripts\activate`. The terminal prints a local browser URL (normally http://localhost:8501). Keep the terminal open; press Ctrl+C to stop. Streamlit Community Cloud is distinct from the open-source library and has separate account eligibility requirements; this repository uses local Streamlit.

The six dashboard sections cover:

- **Overview:** Choose a horizon and inspect the saved results.
- **Fixed scenarios:** Filter scenarios, inspect portfolio balances and annual cash-flow records.
- **Monte Carlo:** Cumulative cash-need shortfalls, percentile bands and risk statistics.
- **Sensitivity:** Select assumptions and measures, then compare annual versus monthly timing and guardrails.
- **Research laboratory:** Run bounded, hypothetical 100–1,000-path experiments using the corrected V3 engine and common market paths. Results are separate from the published 10,000-path study.
- **Methodology & files:** Downloads, model assumptions, validation and the V2 comparison.

Open [the static portfolio page](docs/index.html) locally if a Python server is not available. It supports selecting saved-study horizons. It is not a hosted Streamlit app and does not run the Python engine.

## Research outcomes

| Portfolio | 30-year funding success | Median final real balance (₹ lakh) |
|---|---:|---:|
| Strategy 1: equity/debt | 43.70% | 0.00 |
| Strategy 2: bucket | 55.71% | 38.77 |
| 70:30 control | 54.83% | 23.01 |
| Matched-equity control | 55.96% | 32.79 |

Funding success means no annual combined cash-need deficit of ₹500 or more. Balances are inflation-adjusted to year-zero rupees and net of accrued model tax. These percentages are conditional simulated frequencies, not measured future probabilities.

The hybrid-inclusive matched control averages about 73.89% equity exposure. Its result is close to the bucket strategy; the comparison does not prove that a bucket rule itself provides an advantage. Matching average equity exposure is not the same as matching risk throughout time.

![Monte Carlo evidence](visualisations/fig5_montecarlo.png)

## Study documentation

- [V3 report](report/RetireQuant_V3_Report.pdf)
- [V3 model notes](research/V3_MODEL_NOTES.md)
- [V2 validation report](research/V2_VALIDATION.md)
- [V3 verification evidence](research/V3_UNIT_TESTS.txt)
- [Saved data](results/)
- [Google Colab notebook](notebooks/RetireQuant_V3.ipynb)

## Reproduce the study

Python 3.12.16 was used for the V3 study. The direct dependency versions are recorded in `requirements.txt`. To reproduce the simulation outputs into a fresh folder:

```bash
python reproduce.py
```

This takes several minutes or longer. It does not overwrite saved results. For Colab, upload the notebook, then the intact release ZIP (the original V3 project archive is accepted as well). Running the full model in Colab is optional.

Tests:

```bash
python -m unittest discover -s src -p 'test_model.py' -v
python -m unittest discover -s tests -v
```

The V3 model has 11 focused unit tests. Dashboard tests independently check baseline values, filters and all six app sections, including the live research form. The GitHub Actions workflow is prepared to rerun these tests when the repository is pushed; its remote run has not yet occurred.

## File layout

```text
RetireQuant/
├── streamlit_app.py        # Local interactive app
├── dashboard_data.py       # Display data + experimental run wrapper
├── src/                    # V3 simulation and export scripts
├── tests/                  # Dashboard regression tests
├── results/                # Verified saved numerical artefacts
├── visualisations/         # Six V3 charts
├── report/                 # Six-page V3 report
├── notebooks/              # Colab notebook
├── research/               # Model notes, historical validation and checks
├── docs/                   # Static portfolio page + selected evidence
├── .streamlit/config.toml  # Local theme and configuration
└── .github/workflows/      # CI test workflow
```

## Assumptions and limitations

Market inputs and synthetic generator retain V2's assumptions; source-data discrepancies identified in the V2 audit have not been recalibrated. Real tax eligibility, filing and timing are more complex than the model; taxes, threshold indexing, costs, annual review and hybrid share are simplified. Monthly withdrawal trials spread annual returns evenly across months. A reduction in planned guardrail spending is not the same as paying the original spending in full. No real investment data, accounts, recommendations or optimization are used.

## Attribution and publication

The project owner formulated the hypothetical question and research objectives, directed the research and ran initial Colab simulations. Claude assisted the initial research, code and report. ChatGPT helped organize, audit, correct and rerun V3, and develop the dashboard and publication material. The project is not externally peer reviewed. This release does not assign a public reuse license. Before making the repository public, confirm you have permission to share the materials and review any personal information or third-party content. Never commit account credentials or tokens.
