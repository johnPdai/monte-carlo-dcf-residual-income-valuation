# Valuation under Uncertainty: TSLA Monte Carlo DCF + RI

A probabilistic equity valuation framework applied to Tesla, Inc. (TSLA) fiscal year 2025 data.

## Quick start

The final deliverables live in:
- `phase7_report/final_report.docx` — full written report
- `phase6_analysis/figures/` — Figures 4-11
- `phase6_analysis/tables/` — Tables 6, 7
- `phase4_baseline/tables/` — Tables 2-5
- `phase2_historical/figures/` — Figures 1-3
- `phase2_historical/tables/` — Table 1
- `phase8_verification/test_results.txt` — verification test summary

## To re-run

```bash
cd src
python3 historical.py        # Phase 2
python3 calibration.py       # Phase 3
python3 run_baseline.py      # Phase 4
python3 simulation.py        # Phase 5 (~6 sec for 10,000 + 10,000 sims)
python3 analysis.py          # Phase 6
python3 build_report.py      # Phase 7
python3 test_models.py       # Phase 8
```

## Key result

The current TSLA market price ($449.72 at Dec 31 2025) sits beyond the 100th percentile of both
the DCF and Residual Income simulated distributions. Under economically calibrated assumption
ranges, the market is pricing TSLA more aggressively than any of the 10,000 Monte Carlo scenarios.
The long-run operating margin is the dominant driver of intrinsic-value uncertainty in both models.

## Data sources

- Compustat — TSLA annual fundamentals 2015-2025
- CRSP — TSLA monthly price/return/shares 2016-2025
- FRED — DGS10 daily 10-year Treasury yield
- S&P 500 monthly closes — used as SPY proxy for beta (correlation with SPY ≈ 1.0)

## Data availability

Compustat and CRSP data are licensed through WRDS and are not included in this repository.
To re-run the pipeline with WRDS access, save the extracts as:

- `phase1_data/raw/compustat_tsla.csv`
- `phase1_data/raw/crsp_tsla.csv`

`phase2_historical/tables/historical_metrics_full.csv` is also left out because it restates
Compustat line items. `src/historical.py` regenerates it.
