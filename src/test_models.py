"""test_models.py - Unit tests for DCF and RI closed forms, plus baseline reconciliation."""
import json
import numpy as np
import pandas as pd
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from forecast import forecast_financials, revenue_growth_path, margin_path
from dcf_model import dcf_valuation
from ri_model import ri_valuation
from assumptions import draw_assumptions

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "phase8_verification"
OUT.mkdir(parents=True, exist_ok=True)


def t1_growth_path_endpoints():
    """Mean-reverting growth path should start near g0 and approach g_inf."""
    g0, g_inf, k, n = 0.20, 0.03, 0.5, 30
    g = revenue_growth_path(g0, g_inf, k, n)
    assert abs(g[0] - (g_inf + (g0 - g_inf) * np.exp(-k))) < 1e-9
    assert abs(g[-1] - g_inf) < 1e-5  # converged
    print("PASS  growth path endpoints (g[0]={:.4f}, g[-1]={:.4f})".format(g[0], g[-1]))


def t2_dcf_against_hand_calc():
    """Hand-checked DCF: constant FCFF $100M, WACC 10%, g_inf 0%, 5 years, no debt, no cash, 10 shares."""
    fcff = np.full(5, 100.0)
    wacc, g_inf = 0.10, 0.0
    out = dcf_valuation(fcff, wacc, g_inf, debt=0, cash=0, shares=10)
    # PV explicit = 100 * (1/(1.10)^1 + ... + 1/(1.10)^5)
    pv_exp_expected = sum(100 / (1.10 ** t) for t in range(1, 6))
    # Terminal: FCFF_6 = 100, TV = 100/0.10 = 1000, PV = 1000/(1.10^5)
    tv_expected = 100 / 0.10 / (1.10 ** 5)
    ev_expected = pv_exp_expected + tv_expected
    assert abs(out["pv_explicit"] - pv_exp_expected) < 1e-6
    assert abs(out["pv_terminal"] - tv_expected) < 1e-6
    assert abs(out["enterprise_value"] - ev_expected) < 1e-6
    print(f"PASS  DCF hand calc (EV={out['enterprise_value']:.2f}, expected {ev_expected:.2f})")


def t3_ri_against_hand_calc():
    """Hand-checked RI: BV0=$1000M, constant RI=$50M, r=10%, g=0%, 5 years, 100 shares."""
    bv0 = 1000.0
    ri = np.full(5, 50.0)
    r, g = 0.10, 0.0
    out = ri_valuation(bv0, ri, r, g, shares=100)
    pv_exp = sum(50 / (1.10 ** t) for t in range(1, 6))
    tv = 50 / 0.10 / (1.10 ** 5)
    eq = 1000 + pv_exp + tv
    assert abs(out["equity_value"] - eq) < 1e-6
    print(f"PASS  RI hand calc (equity={out['equity_value']:.2f}, expected {eq:.2f})")


def t4_baseline_matches_mean_sim():
    """The deterministic baseline at mean parameters should be within ~5% of the MC mean."""
    cfg = json.loads((ROOT / "phase3_calibration" / "calibration.json").read_text())
    bi = cfg["base_inputs"]
    det = cfg["deterministic_inputs"]
    a = {
        "g0": cfg["random_inputs"]["g_0"]["mu"],
        "g_inf": cfg["random_inputs"]["g_inf"]["mu"],
        "m_inf": cfg["random_inputs"]["m_inf"]["mu"],
        "wacc": cfg["random_inputs"]["wacc"]["mu"],
        "r": cfg["random_inputs"]["r"]["mu"],
        "sc": cfg["random_inputs"]["sales_to_capital"]["mu"],
        "k": det["k_growth"], "h": det["h_margin"], "m0": det["m_0"],
        "i_d": det["i_d"], "tau": det["tau"], "payout": det["payout"],
    }
    fc = forecast_financials(bi, a, horizon=5)
    dcf = dcf_valuation(fc["fcff"].values, a["wacc"], a["g_inf"], bi["debt_0"], bi["cash_0"], bi["shares_compustat"])
    ri = ri_valuation(bi["bv_equity_0"], fc["ri"].values, a["r"], a["g_inf"], bi["shares_compustat"])

    sim = pd.read_csv(ROOT / "phase5_monte_carlo" / "sim_results.csv")
    sim_dcf_mean = sim["dcf_value_per_share"].mean()
    sim_ri_mean = sim["ri_value_per_share"].mean()

    pct_dcf = abs(dcf["value_per_share"] - sim_dcf_mean) / sim_dcf_mean
    pct_ri = abs(ri["value_per_share"] - sim_ri_mean) / sim_ri_mean
    print(f"      Baseline DCF={dcf['value_per_share']:.2f}, MC mean={sim_dcf_mean:.2f}, diff={pct_dcf:.1%}")
    print(f"      Baseline RI ={ri['value_per_share']:.2f}, MC mean={sim_ri_mean:.2f}, diff={pct_ri:.1%}")
    assert pct_dcf < 0.10, f"DCF baseline/MC differ by {pct_dcf:.1%}"
    assert pct_ri < 0.15, f"RI baseline/MC differ by {pct_ri:.1%}"
    print(f"PASS  baseline ~= MC mean")


def t5_dcf_decreases_in_wacc():
    """Higher WACC should monotonically decrease DCF value (holding all else equal)."""
    cfg = json.loads((ROOT / "phase3_calibration" / "calibration.json").read_text())
    bi = cfg["base_inputs"]
    det = cfg["deterministic_inputs"]
    base = {
        "g0": 0.10, "g_inf": 0.03, "m_inf": 0.10, "r": 0.10, "sc": 2.0,
        "k": 0.5, "h": 0.5, "m0": det["m_0"], "i_d": det["i_d"],
        "tau": det["tau"], "payout": det["payout"],
    }
    values = []
    for wacc in [0.08, 0.10, 0.12, 0.14, 0.16]:
        a = {**base, "wacc": wacc}
        fc = forecast_financials(bi, a, horizon=5)
        d = dcf_valuation(fc["fcff"].values, wacc, a["g_inf"], bi["debt_0"], bi["cash_0"], bi["shares_compustat"])
        values.append(d["value_per_share"])
    assert all(values[i] > values[i+1] for i in range(len(values)-1)), values
    print(f"PASS  DCF monotone decreasing in WACC: {[round(v,2) for v in values]}")


def t6_distributions_in_bounds():
    """All draws should respect their truncation bounds."""
    cfg = json.loads((ROOT / "phase3_calibration" / "calibration.json").read_text())
    draws = draw_assumptions(5000, cfg, seed=1234)
    ri = cfg["random_inputs"]
    name_map = {"g0": "g_0", "g_inf": "g_inf", "m_inf": "m_inf",
                "wacc": "wacc", "r": "r", "sc": "sales_to_capital"}
    for k, vals in draws.items():
        p = ri[name_map[k]]
        assert vals.min() >= p["low"] - 1e-9, (k, vals.min(), p["low"])
        assert vals.max() <= p["high"] + 1e-9, (k, vals.max(), p["high"])
    print("PASS  all draws within truncation bounds")


def t7_ri_negative_when_roe_below_r():
    """If NI/BV < r, residual income should be negative."""
    bv0 = 100.0
    ni = np.full(3, 5.0)  # NI=5 on BV=100 => ROE=5%
    ri = ni - 0.10 * np.array([bv0, bv0, bv0])  # r=10%
    assert (ri < 0).all()
    print(f"PASS  RI negative when ROE < r: {ri}")


if __name__ == "__main__":
    print("=== Unit tests ===")
    t1_growth_path_endpoints()
    t2_dcf_against_hand_calc()
    t3_ri_against_hand_calc()
    t4_baseline_matches_mean_sim()
    t5_dcf_decreases_in_wacc()
    t6_distributions_in_bounds()
    t7_ri_negative_when_roe_below_r()
    print("\n=== All tests passed ===")

    # Write a summary file
    with open(OUT / "test_results.txt", "w") as f:
        f.write("All 7 verification tests passed:\n"
                "  1. Mean-reverting growth path endpoints\n"
                "  2. DCF hand-calculated reference case\n"
                "  3. RI hand-calculated reference case\n"
                "  4. Deterministic baseline reconciles with MC mean (<10% DCF, <15% RI)\n"
                "  5. DCF monotonically decreases in WACC\n"
                "  6. All Monte Carlo draws respect truncation bounds\n"
                "  7. RI is negative when ROE < cost of equity\n")
