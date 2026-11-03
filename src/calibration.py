"""calibration.py
Calibrate truncated-normal parameters for the Monte Carlo random inputs.

Method:
  - Use TSLA historical metrics (2020-2025 "mature" period) plus broader-market priors.
  - Apply finance-theory bounds (e.g., g_inf <= 10Y Treasury yield + ERP).
  - Document each choice so the methodology section can cite numbers and reasons.
"""
import pandas as pd
import numpy as np
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from data_loader import load_compustat, get_base_inputs
from historical import compute_historical_metrics

OUT = Path(__file__).resolve().parent.parent / "phase3_calibration"
OUT.mkdir(parents=True, exist_ok=True)


def calibrate():
    cs = load_compustat()
    h = compute_historical_metrics(cs)
    bi = get_base_inputs(2025)

    # Use the post-profitability sample (2020-2025) for margin and SC calibration
    post = h.loc[2020:2025]
    recent_growth = h.loc[2021:2025, "rev_growth"]  # 5y window
    recent_margin = post["ebit_margin"]
    recent_sc = post["sales_to_capital"]

    # --- g_0: initial growth ---
    # Use a balance of recent (declining) growth and longer-window growth.
    # TSLA 2025 was -2.9%, 2024 was 0.9%, 2023 was 18.8%; the 3y avg is ~6.3%.
    # Use a range that allows recovery toward 10-20% (analyst expectations for AI/robotaxi cycle)
    # but with a center near the trailing 3y average.
    g0_3y = h.loc[2023:2025, "rev_growth"].mean()
    g0_mu = float(0.10)  # midpoint between recent slowdown and consensus high-growth outlook
    g0_sigma = float(0.05)
    g0_low, g0_high = 0.00, 0.25

    # --- g_inf: terminal growth ---
    # Anchored to long-run nominal GDP growth (~3%) and bounded by the 10Y Treasury yield
    rf = bi["rf_latest"]
    g_inf_mu = 0.030
    g_inf_sigma = 0.005
    g_inf_low = 0.015
    g_inf_high = min(0.045, rf)  # cannot exceed long-run rf

    # --- m_inf: long-run operating margin ---
    # TSLA peak EBIT margin was 17% in 2022; recent has decayed to 5-12%.
    # Auto industry mature margin is ~7-10%; tech/software much higher.
    # Use a center reflecting that TSLA aims for blended auto+energy+AI/robotaxi margins.
    m0 = float(post.loc[2025, "ebit_margin"])  # current
    m_inf_mu = 0.10
    m_inf_sigma = 0.03
    m_inf_low = 0.05
    m_inf_high = 0.18

    # --- WACC: weighted average cost of capital (for DCF) ---
    # CAPM: r_e = rf + beta * ERP
    # beta = 1.96 (60-month), ERP = 5.5% (Damodaran 2025 implied ERP for US)
    beta = 1.96
    erp = 0.055
    r_e = rf + beta * erp
    # Cost of debt: from data, xint/avg_debt ~3-5%, after-tax ~2.5-4%
    r_d_after_tax = 0.03
    # Capital structure: market cap = price * shares; using book debt
    market_cap = bi["current_price"] * bi["shares_compustat"]  # in $M
    debt = bi["debt_0"]
    total_cap = market_cap + debt
    w_e = market_cap / total_cap
    w_d = debt / total_cap
    wacc_central = w_e * r_e + w_d * r_d_after_tax
    wacc_mu = float(round(wacc_central, 4))
    wacc_sigma = 0.015
    wacc_low = 0.08
    wacc_high = 0.18

    # --- r (cost of equity, for RI) ---
    r_mu = float(round(r_e, 4))
    r_sigma = 0.015
    r_low = 0.08
    r_high = 0.20

    # --- SC: sales-to-capital ratio ---
    sc_mu = float(round(recent_sc.mean(), 3))
    sc_sigma = float(round(recent_sc.std(ddof=1), 3))
    sc_low = max(1.0, sc_mu - 3 * sc_sigma)
    sc_high = sc_mu + 3 * sc_sigma

    # --- Mean-reversion speeds (deterministic) ---
    k_growth = 0.5   # half-life ~1.4 years for growth convergence
    h_margin = 0.5   # similar for margin

    # --- Current margin (m_0, deterministic) ---
    m_0 = float(m0)

    # --- Interest rate on debt (deterministic, used in NI projection) ---
    i_d = float(round(bi["xint_0"] / bi["debt_0"], 4))

    # --- Effective tax rate (deterministic, used in NOPAT and NI) ---
    # 2025 effective tax was ~31%; statutory federal+state ~25%. Use 25%.
    tau = 0.25

    # --- Initial debt and book value evolution ---
    # Hold debt constant in DCF; let BV evolve via clean surplus in RI
    payout = 0.0  # TSLA does not pay dividends

    config = {
        "random_inputs": {
            "g_0": {"mu": g0_mu, "sigma": g0_sigma, "low": g0_low, "high": g0_high,
                    "rationale": "Recent 3y avg ~6.3%; allow 0-25% to span recession-to-growth scenarios"},
            "g_inf": {"mu": g_inf_mu, "sigma": g_inf_sigma, "low": g_inf_low, "high": g_inf_high,
                      "rationale": f"Long-run nominal GDP ~3%; capped at current 10Y rate {rf:.4f}"},
            "m_inf": {"mu": m_inf_mu, "sigma": m_inf_sigma, "low": m_inf_low, "high": m_inf_high,
                      "rationale": "TSLA peak 17% (2022); auto mature ~8%; blended mid-range = 10%"},
            "wacc": {"mu": wacc_mu, "sigma": wacc_sigma, "low": wacc_low, "high": wacc_high,
                     "rationale": f"CAPM r_e={r_e:.4f} (beta={beta}, ERP={erp}); w_e={w_e:.3f}, w_d={w_d:.3f}"},
            "r": {"mu": r_mu, "sigma": r_sigma, "low": r_low, "high": r_high,
                  "rationale": "Pure cost of equity for RI; same CAPM as WACC equity leg"},
            "sales_to_capital": {"mu": sc_mu, "sigma": sc_sigma, "low": sc_low, "high": sc_high,
                                  "rationale": f"Trailing 6y mean ({sc_mu}) and std ({sc_sigma})"},
        },
        "deterministic_inputs": {
            "k_growth": k_growth,
            "h_margin": h_margin,
            "m_0": m_0,
            "i_d": i_d,
            "tau": tau,
            "payout": payout,
        },
        "base_inputs": bi,
        "auxiliary": {
            "beta_60m": beta, "erp": erp, "rf_latest": rf,
            "market_cap_m": market_cap, "w_e": w_e, "w_d": w_d,
            "r_e_capm": r_e,
        },
    }

    # Save as JSON-friendly format
    import json
    with open(OUT / "calibration.json", "w") as f:
        json.dump(config, f, indent=2, default=float)

    # Save a tidy table
    rows = []
    for name, params in config["random_inputs"].items():
        rows.append({
            "input": name, "mu": params["mu"], "sigma": params["sigma"],
            "low": params["low"], "high": params["high"], "rationale": params["rationale"]
        })
    pd.DataFrame(rows).to_csv(OUT / "calibration_random_inputs.csv", index=False)

    return config


if __name__ == "__main__":
    cfg = calibrate()
    print("=== Random input calibration ===")
    for name, p in cfg["random_inputs"].items():
        print(f"\n{name}:")
        for k, v in p.items():
            print(f"  {k:12s} = {v}")
    print("\n=== Deterministic inputs ===")
    for k, v in cfg["deterministic_inputs"].items():
        print(f"  {k:12s} = {v}")
    print("\n=== Base inputs (year=2025) ===")
    for k, v in cfg["base_inputs"].items():
        print(f"  {k:25s} = {v}")
