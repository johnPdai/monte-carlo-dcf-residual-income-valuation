# Summary: Valuation under Uncertainty, a Monte Carlo DCF and Residual Income Framework (TSLA)

**Subject:** Tesla, Inc. (TSLA), base year FY2025. Report generated June 2026.
**Data:**
- Compustat annual fundamentals, 2015–2025
- CRSP monthly prices and returns, Jan 2016 – Dec 2025
- FRED DGS10 (10-year Treasury yield)
- S&P 500 monthly closes, used in place of SPY for beta

## Research questions
- **RQ1:** What does the distribution of intrinsic value look like when growth, margin and discount rates are random?
- **RQ2:** Which assumption drives most of the valuation uncertainty?
- **RQ3:** Is Residual Income (RI) more stable than DCF for a high-growth firm?
- **RQ4 (optional):** Where does the market price sit relative to the simulated distribution?

## Method
- **Forecast engine:**
  - Growth and margin revert to long-run levels: `g_t = g_inf + (g0 − g_inf)e^(−kt)` and `m_t = m_inf + (m0 − m_inf)e^(−ht)`, with k = h = 0.5.
  - The explicit forecast covers 5 years. Tax rate τ = 25%.
- **DCF:**
  - FCFF = NOPAT − ΔRevenue / (sales-to-capital).
  - Cash flows are discounted at WACC, with a Gordon terminal value.
  - Equity value = EV + cash − debt.
- **RI:**
  - NI = (EBIT − i_d·Debt)(1−τ), with i_d = 2.3%.
  - Book value follows the clean-surplus relation, with payout = 0.
  - RI = NI − r·BV_{t−1}.
  - The terminal value grows at g_inf. A robustness case sets g_RI = 0.
- **Monte Carlo:** 10,000 draws. Six inputs are drawn independently from truncated normals:

| Input | μ | σ | Range |
|---|---|---|---|
| g0 (initial growth) | 10% | 5% | 0–25% |
| g_inf (terminal growth) | 3% | 0.5% | 1.5–4.5% |
| m_inf (long-run EBIT margin) | 10% | 3% | 5–18% |
| WACC | 15.23% | 1.5% | 8–18% |
| r (cost of equity, RI) | 15.34% | 1.5% | 8–20% |
| Sales-to-capital | 2.251 | 0.42 | 1.0–3.511 |

- **Calibration:**
  - CAPM with 60-month beta = 1.96 (standard error 0.64, R² = 0.14), ERP = 5.5%, rf = 4.56%.
  - Weights: w_e ≈ 99.1%, w_d ≈ 0.9%.

## Key results
- **FY2025 base:**
  - Revenue $94.8B, down from the $97.7B peak in 2024.
  - EBIT margin 5.1%, down from the 17.0% peak in 2022.
  - Net income $3.8B, book equity $82.1B.
  - Cash $44.4B, debt $14.7B.
  - Market price **$449.72** (Dec 31 2025).
- **Deterministic baseline (inputs set to their means):**
  - DCF: **$19.62/share**, 0.044× market. The terminal value is about 65% of EV.
  - RI: **$6.33/share**, 0.014× market. ROE of about 5% is below the 15% cost of equity, so RI is negative throughout.
- **Monte Carlo distributions:**

| Model | Mean | Median | Std | P5 | P95 | Min | Max |
|---|---|---|---|---|---|---|---|
| DCF | $20.17 | $19.87 | $4.42 | $13.62 | $27.95 | $6.00 | $44.94 |
| RI | $6.80 | $6.50 | $2.97 | $2.48 | $12.07 | −$0.08 | $25.23 |

- **RQ2, main drivers** (correlation of each input with the per-share value):
  - **m_inf** dominates both models (DCF 0.885, RI 0.861).
  - Second for DCF is WACC (−0.37). Second for RI is r (−0.41).
  - Sales-to-capital affects DCF (+0.22). g0 affects RI (+0.22).
  - g_inf has almost no effect.
- **RQ3:** RI is **not** more stable. Its coefficient of variation is 0.44, against 0.22 for DCF. The cause is TSLA's weak current profitability.
- **RQ4:** the market price is **above every one of the 10,000 simulations** in both models. Matching it would need a mix of margins above the historical peak, low discount rates and high terminal growth all at once.
- **Robustness with g_RI = 0:** RI mean is $8.72 (P5 $4.86, P95 $13.48). The conclusion does not change.
- **Verification:** all 7 tests in `phase8_verification/test_results.txt` pass.

## Limitations noted in the report
- A 5-year horizon means the terminal value carries most of the weight.
- The calibration is partly based on subjective priors.
- Inputs are drawn independently, with no correlation between them.
- The capital structure is held constant.
- The RI model assumes clean surplus.
- g_RI = g_inf may overstate the terminal value.
- The S&P 500 stands in for SPY in the beta estimate.
- Compustat reports 3,751M shares and CRSP reports 3,326M. Using CRSP would raise per-share values by about 13%.

## Folder contents
| Path | Contents |
|---|---|
| `phase7_report/final_report.docx` | Final written report |
| `PROJECT 2.docx`, `PROJECT 2 (revised).docx`, `project 2 spec.pages` | Project spec and proposal (motivation, research questions, scope) |
| `README.md`, `AGENTS.md` | How to re-run and the key result; AGENTS.md holds imported project instructions |
| `phase0_setup/README.md` | Folder structure, raw data inventory, data notes |
| `phase1_data/raw/` | Compustat, CRSP (csv and rtf), FRED DGS10, S&P 500 and SPY monthly data |
| `ec7luggqgw42bt9u.csv`, `DGS10.csv`, `crsp_a_stock.rtf` | Original downloads (Compustat extract, FRED, CRSP) at the top level |
| `phase2_historical/` | Figures 1–3 (revenue growth, EBIT margin, ROE and book-value growth), Table 1, beta estimates |
| `phase3_calibration/` | `calibration.json` and the random-input table |
| `phase4_baseline/tables/` | Tables 2–5 (DCF and RI forecasts and summaries) |
| `phase5_monte_carlo/` | `sim_results.csv` and `sim_results_gri_zero.csv` (10,000 rows each) |
| `phase6_analysis/` | Figures 4–11 (histograms, KDE, market vs. simulated, tornado, scatter plots), Tables 6–7 |
| `phase8_verification/test_results.txt` | Verification test summary |
| `src/` | Python modules, run in order: `historical.py`, `calibration.py`, `run_baseline.py`, `simulation.py`, `analysis.py`, `build_report.py`, `test_models.py` (helpers: `data_loader`, `forecast`, `dcf_model`, `ri_model`, `assumptions`) |
