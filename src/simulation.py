"""simulation.py - Monte Carlo engine."""
import json
import pandas as pd
import numpy as np
from pathlib import Path
import sys
from time import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from forecast import forecast_financials
from dcf_model import dcf_valuation
from ri_model import ri_valuation
from assumptions import draw_assumptions

OUT = Path(__file__).resolve().parent.parent / "phase5_monte_carlo"
OUT.mkdir(parents=True, exist_ok=True)
CAL = Path(__file__).resolve().parent.parent / "phase3_calibration" / "calibration.json"


def run_monte_carlo(n_sims: int = 10000, horizon: int = 5, seed: int = 42,
                    g_ri_mode: str = "g_inf") -> pd.DataFrame:
    """
    Run n_sims Monte Carlo iterations.
    g_ri_mode: 'g_inf' (RI terminal grows at g_inf) or 'zero' (RI terminal = 0)
    """
    cfg = json.loads(CAL.read_text())
    bi = cfg["base_inputs"]
    det = cfg["deterministic_inputs"]
    shares = bi["shares_compustat"]

    draws = draw_assumptions(n_sims, cfg, seed=seed)

    records = []
    t0 = time()
    for i in range(n_sims):
        a = {
            "g0": float(draws["g0"][i]),
            "g_inf": float(draws["g_inf"][i]),
            "m_inf": float(draws["m_inf"][i]),
            "wacc": float(draws["wacc"][i]),
            "r": float(draws["r"][i]),
            "sc": float(draws["sc"][i]),
            "k": det["k_growth"], "h": det["h_margin"],
            "m0": det["m_0"], "i_d": det["i_d"],
            "tau": det["tau"], "payout": det["payout"],
        }
        fc = forecast_financials(bi, a, horizon=horizon)
        dcf = dcf_valuation(fc["fcff"].values, a["wacc"], a["g_inf"],
                            bi["debt_0"], bi["cash_0"], shares)
        g_ri = a["g_inf"] if g_ri_mode == "g_inf" else 0.0
        ri_res = ri_valuation(bi["bv_equity_0"], fc["ri"].values, a["r"], g_ri, shares)
        records.append({
            "sim_id": i,
            "g0": a["g0"], "g_inf": a["g_inf"], "m_inf": a["m_inf"],
            "wacc": a["wacc"], "r": a["r"], "sc": a["sc"],
            "dcf_value_per_share": dcf["value_per_share"],
            "ri_value_per_share": ri_res["value_per_share"],
            "dcf_ev": dcf["enterprise_value"],
            "ri_equity": ri_res["equity_value"],
        })
    elapsed = time() - t0
    df = pd.DataFrame(records)
    print(f"Ran {n_sims} sims in {elapsed:.1f}s ({n_sims/elapsed:.0f} sims/sec)")
    return df


if __name__ == "__main__":
    # Main run: 10,000 sims with g_ri = g_inf
    df = run_monte_carlo(n_sims=10000, g_ri_mode="g_inf", seed=42)
    # csv only
    df.to_csv(OUT / "sim_results.csv", index=False)
    print("\n=== Main run summary ===")
    print(df[["dcf_value_per_share", "ri_value_per_share"]].describe(
        percentiles=[0.05, 0.25, 0.5, 0.75, 0.95]).round(2))

    # Robustness: g_ri = 0
    df2 = run_monte_carlo(n_sims=10000, g_ri_mode="zero", seed=42)
    # csv only
    df2.to_csv(OUT / "sim_results_gri_zero.csv", index=False)
    print("\n=== Robustness (g_ri=0) summary ===")
    print(df2[["dcf_value_per_share", "ri_value_per_share"]].describe(
        percentiles=[0.05, 0.25, 0.5, 0.75, 0.95]).round(2))
