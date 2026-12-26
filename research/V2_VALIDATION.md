# RetireQuant | Model validation report

**Scope:** Technical and methodological audit of the supplied educational retirement simulation.  
**Audit date:** 25 December 2026  
**Model version:** RetireQuant Final Project (original V2 engine and scripts)

## Executive assessment

**Reproduction: passed. Model specification: corrections required.**

The original Python engine, fixed scenarios, baseline Monte Carlo simulations, complete sensitivity analysis and Phase 5 alternative tests were independently rerun in an isolated workspace. All compared saved results matched within floating-point tolerance. This establishes computational reproducibility for the supplied model. It does not establish the accuracy of every financial assumption, tax calculation or future probability.

No original project file has been overwritten. The additional matched-exposure experiment is a diagnostic, not a recommended investment allocation or financial forecast.

## 1. Verified computations

| Check | Outcome |
|---|---|
| All original fixed scenarios: six scenarios × three strategies | Passed |
| Annual records compared to original CSV | 540 rows; zero discrepancies at four-decimal export precision |
| Accounting identities from Phase 3 | 1,260 fund-years; all pass |
| Original six hand-worked tax examples | All passed; not a comprehensive legal tax validation |
| FIFO unit redemption test | ₹144 lakh redemption; ₹20 lakh realised gain; ₹36 lakh remaining |
| Zero return and zero inflation | All three strategies funded exactly 20 years |
| Same returns, no taxes | All three terminal balances equal the independently computed ₹771.42 lakh |
| Baseline seed 42, four strategies, 10,000 paths each | All headline metrics match; maximum absolute numeric difference < 2e-12 |
| Saved final real wealth arrays (three original strategies) | All path-level values match within 1e-10 lakh |
| Phase 4 sensitivity | 54 strategy/case result rows; 756 numeric values match |
| Phase 5 | Ten categories; all 334 numeric values match |

The comparison tolerance for sensitivity and Phase 5 was relative 1e-9 and absolute 1e-10. The independent Python runtime was Python 3.12.16, NumPy 2.3.5 and openpyxl 3.1.5, rather than the original Colab dependency versions. Small differences are expected from floating-point arithmetic.

### Baseline results reproduced

| Strategy | Saved success | Rerun success | Median final wealth, inflation-adjusted ₹ lakh |
|---|---:|---:|---:|
| S1 | 43.74% | 43.74% | ~0 |
| S2 | 55.77% | 55.77% | 39.23 |
| 70:30 control | 54.81% | 54.81% | 23.01 |
| Original matched-equity control | 55.53% | 55.53% | 29.12 |

Success means no yearly cash-need shortfall of at least ₹0.005 lakh (₹500) in 30 years, using the original engine. All results are conditional on assumed market returns, inflation, taxes and withdrawal rules.

## 2. Methodology findings and required corrections

### 2.1 High priority: distinguish short- and long-term equity gains

**Location:** src/retire_sim.py — Fund, sell, tax_parts, tax_due.

The engine tracks unit quantity and cost per FIFO lot, but no acquisition dates or holding periods. Every realised equity gain is pooled into the same 12.5% long-term-style calculation. The report itself recognises that short-term equity gains and long-term equity gains have different treatments; the Income Tax Department's capital gains guidance confirms that the rate depends on holding period and applicable conditions. [1]

There is also no state for eligible capital-loss carry-forward. Capital losses may qualify for carry-forward and offset against relevant future gains, subject to the applicable rules and filing requirements. [2] Other tax details, including the rebate, surcharge and marginal relief, would require a separate specialist review.

**Correction:** Establish precise transaction dates and a holding-period convention. Track short-term, long-term and slab-rate gain/loss categories separately, model eligible loss offsets and carry-forward, and verify a dated tax specification with test cases. Do not silently describe the existing simplified tax engine as comprehensive. Rerun all outputs after deciding on the revised tax conventions. The effect on overall success probabilities has not been quantified.

### 2.2 High priority: correct the matched-equity benchmark

**Location:** src/run_phase4.py — run, stage_base; src/retire_sim.py — record=False output.

The original matched control uses the equity fund's share of closing invested balances, omitting the 25% equity component assumed inside conservative hybrid funds. I recomputed the closing-year equity exposure across all 10,000 base paths, excluding zero or negligible invested balances. This covered 256,815 fund-years.

| Exposure / outcome | Quantity |
|---|---:|
| Mean equity-fund exposure (original match) | 72.3839% |
| Mean look-through exposure, including hybrid equity | 73.9039% |
| Original matched benchmark success | 55.53% |
| New look-through matched benchmark success | 55.96% |
| Original S2 success | 55.77% |

The additional control used the same 10,000 paths and original tax engine. It is a diagnostic experiment; the two matched controls are not identical in time-varying exposure, asset mix or withdrawal rules. The new result supports further comparison of bucket mechanics versus asset allocation, not a causal proof or investment recommendation.

**Correction:** Label direct-fund and look-through equity exposure separately and incorporate the new benchmark into the methodology. Matching average exposure alone does not control for different exposures at each time, market state or tax characteristics.

### 2.3 High priority: proposed strategy rebalancing rule

**Location:** src/run_phase5.py — proposal; src/retire_sim.py — end-year review.

The report states that the 65:35 alternative is rebalanced yearly. The engine only transfers funds when the target equity weight differs by more than five percentage points. In a two-year illustrative path with 11% equity and 6.5% debt returns, the first-year closing equity weight was 65.9356%; the recorded rule list was empty.

**Correction:** Either describe this as an annual review with a ±5 percentage-point rebalancing band or implement exact annual rebalancing and rerun Phase 5. The report and engine must agree.

### 2.4 Medium priority: monthly SWP proxy

Phase 5 approximates monthly withdrawal timing by setting the initial annual expense to ₹9.7 lakh instead of ₹10 lakh. Because future expenses grow from that reduced base, this is a recurring 3% reduction in the spending plan rather than a monthly cash-flow simulation.

**Correction:** Clearly call this a spending-reduction proxy, or implement an actual monthly schedule with equivalent total annual expenses and within-year asset return assumptions.

### 2.5 Medium priority: define funding shortfalls and guardrail spending

The engine's cash need includes prior-year tax and occasional extra expenses. Its shortfall metric therefore measures all unpaid cash need, not solely unpaid everyday living expenses. The report should use that precise definition. A ₹500 tolerance is used for pass/fail classifications. Furthermore, Phase 5 counts scheduled guardrail cut years and averages the spending multiplier across the entire simulated horizon, even after failure; those metrics are not necessarily actual spending paid.

**Correction:** Separate actual paid essential expenses, taxes, one-off expenses, scheduled guardrail spending and unmet amounts. Specify whether guardrail counts include post-failure years, and use the consistent cash-need threshold throughout the report. Avoid directly comparing flexible spending success with fixed spending success without acknowledging the reduced budget.

### 2.6 Medium priority: calibration and historical data provenance

The typed historical data reproduce a 13.2033% equity geometric annual return and 5.95% average inflation. A comparison against the World Bank CPI series as distributed by FRED found all 26 annual values, 2000–2025, match within 0.005 percentage points. [3]

The 2000–2024 equity observations are within 0.05 percentage points (rounding) of the 2025 NSE Indices whitepaper chart transcription; its 2025 observation is partial-year. [4] The 2026 whitepaper transcription reports a 2025 full-year value of 11.9%, matching the typed 2025 input, but two older observations in that transcription differ from the earlier whitepaper. [5] Confirm those observations against directly downloadable primary index-level data before claiming a definitive full historical data audit.

The baseline market generator reproduces an 11.1092% median 30-year equity CAGR, 19.9802% log-return standard deviation, 20.8997% simple-return standard deviation, 6.0159% mean inflation and 0.4022 debt–liquid correlation. Distinguish log volatility from simple-return volatility in the report. The crash frequency, distribution, correlation, fund returns and future tax indexing remain assumptions; matching historic averages does not validate them as forecasts.

**Correction:** Retain a versioned historical dataset with source links, retrieval dates, index definition, units and exact observations. Identify estimates and demonstrate uncertainty rather than claiming predictive calibration.

### 2.7 Medium priority: make the engine safe for future interactive use

The initial corpus is hardcoded at ₹200 lakh in several locations in simulate. The code also has no comprehensive input validation: a deterministic path with a −100% equity return followed by another year raises ZeroDivisionError. Unsupported market generator parameter combinations can be invalid.

**Correction:** Expose a single configurable starting corpus, require coherent allocation weights and path lengths, validate return and inflation inputs, handle zero NAV and depleted asset balances, and validate market distribution parameters. This is necessary before connecting a flexible input dashboard to the engine. A static dashboard of existing results can be built without changing the model.

## 3. Release decision

- **Research prototype:** computationally reproducible and suitable to present as an educational project with these limitations.
- **Validated financial planning tool:** not established. The tax specification, metric definitions and model design need correction before claiming this.
- **Recommended engineering next step:** agree on the model/report specification, correct the code and unit tests, run the entire pipeline again, regenerate charts and export files, update the PDF and README, then rebuild the dashboard using versioned outputs.
- This audit does not independently validate fund return assumptions, every financial source, future tax rules, Excel's formula recalculation in a native spreadsheet application, or suitability for a real person.

## References checked

1. Income Tax Department, *Sale of Shares* — capital gains holding periods and rates for equity-oriented funds: https://www.incometaxindia.gov.in/en/sale-of-shares
2. Income Tax Department, *ITR-2 FAQs* — capital-loss set-off and carry-forward conditions: https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/itr-2-faq
3. World Bank, *Inflation, consumer prices for India*, via FRED series FPCPITOTLZGIND: https://fred.stlouisfed.org/data/FPCPITOTLZGIND
4. NSE Indices, *Nifty 50 whitepaper 2025*, Exhibit 14 (calendar year INR total returns): https://www.niftyindices.com/docs/default-source/indices/nifty-50/nifty-50-whitepaper_2025.pdf#page=12
5. NSE Indices, *Nifty 50 whitepaper 2026*, Exhibit 14: https://www.niftyindices.com/docs/default-source/indices/nifty-50/nifty-50-whitepaper_2026.pdf#page=15

**Attribution:** Original model, research report and code were supplied by the project owner (Claude-assisted). Independent technical reproduction and diagnostic review were performed during this validation stage. This case study is educational and hypothetical.
