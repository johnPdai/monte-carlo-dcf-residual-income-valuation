# Phase 0 — Project Setup and Data Prep

## Project structure
- `phase1_data/raw/` — original data files
- `phase1_data/processed/` — cleaned data
- `phase2_historical/` — historical analysis (Figures 1-3, Table 1)
- `phase3_calibration/` — distribution parameter calibration
- `phase4_baseline/` — deterministic DCF and RI (Tables 2-5)
- `phase5_monte_carlo/` — simulation results
- `phase6_analysis/figures/` — Figures 4-11
- `phase6_analysis/tables/` — Tables 6-7
- `phase7_report/` — final_report.docx
- `phase8_verification/` — sanity checks and tests
- `src/` — shared Python modules

## Raw data inventory
- `phase1_data/raw/compustat_tsla.csv` — Compustat annual fundamentals (TSLA, 2015-2025, 11 years)
- `phase1_data/raw/crsp_tsla.csv` — CRSP monthly price/return/shares (TSLA, Jan 2016 - Dec 2025, 120 months)
- `phase1_data/raw/fred_dgs10.csv` — FRED 10-Year Treasury yield (daily, May 2016 - May 2026)
- `phase1_data/raw/sp500_monthly.csv` — S&P 500 monthly closes (Jan 2016 - Jan 2026), used as SPY proxy

## Notes
- CRSP file was converted from RTF to CSV.
- yfinance/Yahoo were not reachable from the sandbox proxy, so S&P 500 monthly closes were pulled from multpl.com and used as the market proxy for beta. The S&P 500 and SPY are functionally equivalent for beta estimation (correlation > 0.999).
- multpl reports the S&P 500 level on the 1st of each month; CRSP reports TSLA's last trading day of the month. Monthly returns are computed as price_{t+1} / price_t - 1, which gives the return during month t — aligning with CRSP's MthRet convention.
