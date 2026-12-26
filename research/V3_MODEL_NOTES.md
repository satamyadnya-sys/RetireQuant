# RetireQuant V3
**A corrected quantitative retirement simulation for a hypothetical ₹2 crore corpus**

Educational AI-assisted engineering project, comparing ₹100L equity + ₹100L debt versus ₹130L equity + ₹30L liquid + ₹40L conservative hybrid. Initial annual expense ₹10L; 30-year base horizon, 10,000 synthetic paths per case. No individualized financial advice.

## Original V3 release context

This note describes the original private V3 package. The current repository uses the Streamlit app and static portfolio page. Archived V2 PDF/logs remain in the separately delivered V3 package. Current repository paths are listed in its root README.

## Start here

1. Open [static portfolio page](../docs/index.html) after extracting the ZIP.
2. Read [RetireQuant_V3_Report.pdf](../report/RetireQuant_V3_Report.pdf).
3. Open [RetireQuant_V3.ipynb](../notebooks/RetireQuant_V3.ipynb) in Google Colab to inspect or rerun.
4. Browse [results](../results/) and [visualisations](../visualisations/); the original V2 report and model validation are in the separate original V3 archive.

## Baseline rerun (30 years)

| Strategy | V2 funding | V3 funding | V3 median real corpus (₹ L) |
| --- | --- | --- | --- |
| Strategy 1 | 43.74% | 43.70% | 0.00 |
| Strategy 2 | 55.77% | 55.71% | 38.77 |
| 70:30 control | 54.81% | 54.83% | 23.01 |
| Matched-equity control | 55.53% | 55.96% | 32.79 |

Matched control differs in construction between releases. V3 counts total cash-need failures, including tax; its median corpus is in year-zero purchasing power. These are results conditional on these model assumptions, not observed probabilities.

## What changed from V2

- FIFO tax lots retain the acquisition month. Equity gains held for more than 12 model months are treated as long-term; the model distinguishes shorter holding periods.
- Eligible short- and long-term capital losses have separate ledgers and expire after eight subsequent tax years. One unused basic allowance is shared; gains from reserve sales are included. Tax rules are simplified and not filing-grade.
- Tax, emergency expense and living-expense deficits are tracked separately. Success means every year's combined cash need was met within the ₹500 tolerance; outstanding tax is deducted from the ending corpus and arrears are carried forward.
- The matched control targets average S2 look-through equity (direct and indirect) of 73.89%, rather than direct-only 72.37%. It averages post-review shares across nonempty portfolio-years, not an exactly matched time-varying exposure.
- Monthly withdrawals divide the same annual spending into 12 beginning-of-month payments; annual total returns are split evenly into 12 compounded periods. This is a timing experiment, not a monthly market model.
- Guardrail statistics use actual spending and count scheduled cuts only before first cash-need failure. The reserve is within the initial capital; the tested 65:35 alternative uses exact annual rebalancing. Baseline rebalancing retains its original 5-percentage-point band.
- Initial corpus is now configurable and the benchmark allocation scales proportionally.

## Limits

These simulations are educational and do not establish what anyone should invest in. Market assumptions, synthetic crash mixtures, fixed hybrid equity shares and historical data arrays retain V2's assumptions; source-data discrepancies identified in the audit are not repaired. The 30-year market path ensemble is not a forecast. Debt and hybrid tax classifications are simplified; actual fund eligibility, exact calendar dates, tax regime, other income, future thresholds, mixed-income rebate and surcharge relief, transaction costs, exit loads, and other effects can differ. The model assumes timely tax filings and annual tax settlement, and indexes thresholds to inflation unless the frozen-threshold sensitivity is selected. No tax or future financial outcome is assured. Survival measures are funding tests, not a measure of investment safety. The control shares are retrospective research benchmarks, not recommendations.

Tax modelling reference: [Income-tax Act 2025, as amended by Finance Act 2026](https://www.incometaxindia.gov.in/documents/d/guest/income_tax_act_2025_as_amended_by_fa_act_2026-pdf), provisions on equity ST/LT gains and capital-loss carryforward. The code is an approximation, not a statutory calculator. See archived V2 validation for original assumptions and source issues.


## Reproduce

In Google Colab, upload the notebook, then upload the complete **RetireQuant_V3_Project.zip** when prompted. Run the saved-results section; optionally execute the full reproduction section. The full study takes multiple minutes or longer. Source is in src/; Python 3.12.16 with versions in requirements.txt produced the saved run. Run locally:

    python -m pip install -r requirements.txt
    python reproduce.py

The wrapper runs the tests and scripts into a fresh directory. To test only, run:

    cd src
    python -m unittest test_model -v

Excel files are snapshots, not live model workbooks. Use the Python source to change assumptions. The test suite has 11 tests and verifies 1,260 fixed-scenario fund-year identities. Saved run logs are in archive/.

## Credit

The project owner supplied the hypothetical question and study objectives, supervised AI research and ran the initial Colab simulations. Claude assisted the V2 research, code and report; ChatGPT assisted packaging, audit, corrected V3 implementation and reruns. No public redistribution or open-source license has been assigned.
