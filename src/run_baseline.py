"""run_baseline.py
Run deterministic baseline valuation using the mean parameter set,
and produce Tables 2-5.
"""
import json
import pandas as pd
import numpy as np
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from forecast import forecast_financials
from dcf_model import dcf_valuation
from ri_model import ri_valuation

OUT = Path(__file__).resolve().parent.parent / "phase4_baseline" / "tables"
OUT.mkdir(parents=True, exist_ok=True)

CAL = Path(__file__).resolve().parent.parent / "phase3_calibration" / "calibration.json"


def build_mean_assumptions(cfg):
    ri = cfg["random_inputs"]
    det = cfg["deterministic_inputs"]
    return {
        "g0": ri["g_0"]["mu"],
        "g_inf": ri["g_inf"]["mu"],
        "m_inf": ri["m_inf"]["mu"],
        "wacc": ri["wacc"]["mu"],
        "r": ri["r"]["mu"],
        "sc": ri["sales_to_capital"]["mu"],
        "k": det["k_growth"],
        "h": det["h_margin"],
        "m0": det["m_0"],
        "i_d": det["i_d"],
        "tau": det["tau"],
        "payout": det["payout"],
    }


def run():
    cfg = json.loads(CAL.read_text())
    bi = cfg["base_inputs"]
    a = build_mean_assumptions(cfg)
    shares = bi["shares_compustat"]

    fc = forecast_financials(bi, a, horizon=5)

    # --- Table 2: DCF Forecast Table ---
    t2 = pd.DataFrame({
        "Revenue ($M)": fc["revenue"].round(1),
        "Growth (%)": (fc["growth"] * 100).round(2),
        "EBIT Margin (%)": (fc["ebit_margin"] * 100).round(2),
        "EBIT ($M)": fc["ebit"].round(1),
        "NOPAT ($M)": fc["nopat"].round(1),
        "Reinvestment ($M)": fc["reinvestment"].round(1),
        "FCFF ($M)": fc["fcff"].round(1),
    })
    discount = (1 + a["wacc"]) ** np.arange(1, 6)
    t2["Discount Factor"] = (1 / discount).round(4)
    t2["Discounted FCFF ($M)"] = (fc["fcff"].values / discount).round(1)
    t2.index.name = "Year (t)"
    t2.to_csv(OUT / "table2_dcf_forecast.csv")

    # --- DCF valuation ---
    dcf = dcf_valuation(
        fc["fcff"].values, a["wacc"], a["g_inf"],
        bi["debt_0"], bi["cash_0"], shares
    )
    t3 = pd.DataFrame([
        ("PV of explicit-period FCFF ($M)", round(dcf["pv_explicit"], 1)),
        ("PV of terminal value ($M)", round(dcf["pv_terminal"], 1)),
        ("Enterprise value ($M)", round(dcf["enterprise_value"], 1)),
        ("Less: Total debt ($M)", round(bi["debt_0"], 1)),
        ("Plus: Cash ($M)", round(bi["cash_0"], 1)),
        ("Equity value ($M)", round(dcf["equity_value"], 1)),
        ("Shares outstanding (M)", round(shares, 1)),
        ("Value per share ($)", round(dcf["value_per_share"], 2)),
        ("Current market price ($)", round(bi["current_price"], 2)),
        ("DCF / Market", round(dcf["value_per_share"] / bi["current_price"], 3)),
    ], columns=["Item", "Value"])
    t3.to_csv(OUT / "table3_dcf_summary.csv", index=False)

    # --- Table 4: RI Forecast Table ---
    t4 = pd.DataFrame({
        "Beginning BV ($M)": fc["bv_begin"].round(1),
        "Net Income ($M)": fc["ni"].round(1),
        "Required Equity Charge ($M)": (a["r"] * fc["bv_begin"]).round(1),
        "Residual Income ($M)": fc["ri"].round(1),
        "Ending BV ($M)": fc["bv_end"].round(1),
    })
    discount_r = (1 + a["r"]) ** np.arange(1, 6)
    t4["Discount Factor"] = (1 / discount_r).round(4)
    t4["Discounted RI ($M)"] = (fc["ri"].values / discount_r).round(1)
    t4.index.name = "Year (t)"
    t4.to_csv(OUT / "table4_ri_forecast.csv")

    # --- RI valuation ---
    ri_res = ri_valuation(
        bi["bv_equity_0"], fc["ri"].values, a["r"], a["g_inf"], shares
    )
    t5 = pd.DataFrame([
        ("Current book value of equity ($M)", round(ri_res["bv_0"], 1)),
        ("PV of explicit-period RI ($M)", round(ri_res["pv_explicit"], 1)),
        ("PV of terminal RI ($M)", round(ri_res["pv_terminal"], 1)),
        ("Total equity value ($M)", round(ri_res["equity_value"], 1)),
        ("Shares outstanding (M)", round(shares, 1)),
        ("Value per share ($)", round(ri_res["value_per_share"], 2)),
        ("Current market price ($)", round(bi["current_price"], 2)),
        ("RI / Market", round(ri_res["value_per_share"] / bi["current_price"], 3)),
    ], columns=["Item", "Value"])
    t5.to_csv(OUT / "table5_ri_summary.csv", index=False)

    # Print results
    print("=== Mean assumptions ===")
    for k, v in a.items():
        print(f"  {k:10s} = {v}")
    print(f"\nShares used: {shares} M")
    print(f"Current price: ${bi['current_price']}")

    print("\n=== Table 2: DCF Forecast ===")
    print(t2.to_string())
    print("\n=== Table 3: DCF Summary ===")
    print(t3.to_string(index=False))
    print("\n=== Table 4: RI Forecast ===")
    print(t4.to_string())
    print("\n=== Table 5: RI Summary ===")
    print(t5.to_string(index=False))

    # Persist
    fc.to_csv(OUT / "forecast_baseline.csv")
    pd.DataFrame([dcf]).to_csv(OUT / "dcf_baseline.csv", index=False)
    pd.DataFrame([ri_res]).to_csv(OUT / "ri_baseline.csv", index=False)
    return {"forecast": fc, "dcf": dcf, "ri": ri_res, "a": a, "bi": bi}


if __name__ == "__main__":
    run()
