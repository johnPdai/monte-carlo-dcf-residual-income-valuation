"""historical.py
Compute historical financial metrics, beta, and produce Figures 1-3 + Table 1.
"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from data_loader import load_compustat, load_crsp, load_fred, load_sp500

OUT_FIG = Path(__file__).resolve().parent.parent / "phase2_historical" / "figures"
OUT_TAB = Path(__file__).resolve().parent.parent / "phase2_historical" / "tables"
OUT_FIG.mkdir(parents=True, exist_ok=True)
OUT_TAB.mkdir(parents=True, exist_ok=True)


def compute_historical_metrics(cs: pd.DataFrame) -> pd.DataFrame:
    """Compute year-over-year historical metrics from Compustat data."""
    h = cs.copy()
    h["rev_growth"] = h["revenue"].pct_change()
    h["ebit_margin"] = h["ebit"] / h["revenue"]
    # Effective tax rate (cap to 0-35% to handle negative-income years)
    pretax = h["ebit"] - h["xint"]
    h["eff_tax_rate"] = (h["txt"] / pretax).where(pretax > 0).clip(0, 0.35)
    # ROE on beginning book value
    h["roe"] = h["ni"] / h["bv_equity"].shift(1)
    h["bv_growth"] = h["bv_equity"].pct_change()
    # Sales-to-capital ratio: revenue / invested capital
    #   Invested capital = debt + BV equity - cash
    h["invested_capital"] = h["debt"] + h["bv_equity"] - h["cash"]
    h["sales_to_capital"] = h["revenue"] / h["invested_capital"]
    # Reinvestment / change in revenue method
    rev_delta = h["revenue"].diff()
    ic_delta = h["invested_capital"].diff()
    # Sales-to-capital (incremental view) -- only meaningful when both deltas are positive
    h["sc_incremental"] = (rev_delta / ic_delta).where(ic_delta > 0)
    # FCFF margin (rough): (EBIT*(1-tau) + DP - CapEx - ΔWC)/Revenue. ΔWC unavailable cleanly, skip.
    tau = h["eff_tax_rate"].fillna(0.21)  # use 21% when undefined
    h["fcff_proxy"] = h["ebit"] * (1 - tau) + h["dp"] - h["capx"]
    h["fcff_margin"] = h["fcff_proxy"] / h["revenue"]
    # Payout ratio
    h["payout"] = (h["dvt"] / h["ni"]).where(h["ni"] > 0).fillna(0)
    # Interest rate on debt (avg)
    avg_debt = (h["debt"] + h["debt"].shift(1)) / 2
    h["interest_rate_debt"] = (h["xint"] / avg_debt).where(avg_debt > 0)
    return h


def estimate_beta(crsp: pd.DataFrame, sp: pd.DataFrame, lookback_months: int = 60) -> dict:
    """Estimate TSLA beta vs S&P 500 over the trailing lookback_months."""
    # CRSP returns are at month-end; SP500 returns we computed are month-start to month-start
    # which = return DURING that month, same as CRSP.
    # Align by year-month.
    tsla = crsp.copy()
    tsla["ym"] = tsla.index.to_period("M")
    tsla = tsla[["ret"]].set_axis(["tsla_ret"], axis=1)
    tsla.index = pd.PeriodIndex(crsp.index, freq="M")

    spm = sp.copy()
    spm["ym"] = spm.index.to_period("M")
    spm = spm[["sp500_ret"]].set_index(spm["ym"]).rename(columns={"sp500_ret": "mkt_ret"})

    merged = tsla.join(spm, how="inner").dropna()
    merged = merged.tail(lookback_months)

    x = merged["mkt_ret"].values
    y = merged["tsla_ret"].values

    # OLS beta and alpha (excess returns approximation = raw returns since we don't subtract rf monthly)
    cov = np.cov(x, y, ddof=1)[0, 1]
    var = np.var(x, ddof=1)
    beta = cov / var
    alpha = y.mean() - beta * x.mean()
    # R^2
    yhat = alpha + beta * x
    ss_res = np.sum((y - yhat) ** 2)
    ss_tot = np.sum((y - y.mean()) ** 2)
    r2 = 1 - ss_res / ss_tot
    # Standard error of beta
    n = len(x)
    s_err = np.sqrt(ss_res / (n - 2))
    se_beta = s_err / np.sqrt(np.sum((x - x.mean()) ** 2))

    return {
        "beta": float(beta), "alpha_monthly": float(alpha),
        "r2": float(r2), "n_months": int(n), "se_beta": float(se_beta),
        "tsla_mean_ret": float(y.mean()), "tsla_std_ret": float(y.std(ddof=1)),
        "mkt_mean_ret": float(x.mean()), "mkt_std_ret": float(x.std(ddof=1)),
    }


def make_figure_1(h: pd.DataFrame, out_path: Path):
    """Historical Revenue and Revenue Growth."""
    fig, ax1 = plt.subplots(figsize=(9, 5))
    years = h.index
    ax1.bar(years, h["revenue"], color="#1f77b4", alpha=0.7, label="Revenue ($M)")
    ax1.set_ylabel("Revenue ($M)", color="#1f77b4")
    ax1.set_xlabel("Fiscal Year")
    ax1.tick_params(axis='y', labelcolor="#1f77b4")
    ax2 = ax1.twinx()
    ax2.plot(years, h["rev_growth"] * 100, color="#d62728", marker="o", linewidth=2, label="YoY Growth (%)")
    ax2.set_ylabel("YoY Revenue Growth (%)", color="#d62728")
    ax2.tick_params(axis='y', labelcolor="#d62728")
    ax2.axhline(0, color="gray", linestyle=":", linewidth=0.5)
    plt.title("Figure 1: TSLA Historical Revenue and Revenue Growth (2015-2025)")
    fig.tight_layout()
    fig.savefig(out_path, dpi=140, bbox_inches="tight")
    plt.close(fig)


def make_figure_2(h: pd.DataFrame, out_path: Path):
    """Historical EBIT Margin."""
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(h.index, h["ebit_margin"] * 100, color="#2ca02c", marker="o", linewidth=2)
    ax.axhline(0, color="black", linewidth=0.5)
    ax.fill_between(h.index, 0, h["ebit_margin"] * 100,
                    where=(h["ebit_margin"] > 0), alpha=0.2, color="#2ca02c")
    ax.fill_between(h.index, 0, h["ebit_margin"] * 100,
                    where=(h["ebit_margin"] <= 0), alpha=0.2, color="#d62728")
    ax.set_xlabel("Fiscal Year")
    ax.set_ylabel("EBIT Margin (%)")
    ax.set_title("Figure 2: TSLA Historical EBIT Margin (2015-2025)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path, dpi=140, bbox_inches="tight")
    plt.close(fig)


def make_figure_3(h: pd.DataFrame, out_path: Path):
    """Historical ROE and Book Value Growth."""
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(h.index, h["roe"] * 100, color="#9467bd", marker="o", linewidth=2, label="ROE (%)")
    ax.plot(h.index, h["bv_growth"] * 100, color="#ff7f0e", marker="s", linewidth=2, label="BV Growth (%)")
    ax.axhline(0, color="gray", linewidth=0.5, linestyle=":")
    ax.set_xlabel("Fiscal Year")
    ax.set_ylabel("Percent (%)")
    ax.set_title("Figure 3: TSLA Historical ROE and Book Value Growth (2015-2025)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path, dpi=140, bbox_inches="tight")
    plt.close(fig)


def make_table_1(h: pd.DataFrame, out_path: Path):
    """Historical Financial Summary Table."""
    cols = ["revenue", "ebit", "ni", "ebit_margin", "bv_equity", "debt", "cash", "shares"]
    tbl = h[cols].copy()
    tbl.columns = ["Revenue ($M)", "EBIT ($M)", "Net Income ($M)", "EBIT Margin",
                   "Book Value ($M)", "Total Debt ($M)", "Cash ($M)", "Shares (M)"]
    tbl["EBIT Margin"] = (tbl["EBIT Margin"] * 100).round(2).astype(str) + "%"
    for c in ["Revenue ($M)", "EBIT ($M)", "Net Income ($M)", "Book Value ($M)",
              "Total Debt ($M)", "Cash ($M)", "Shares (M)"]:
        tbl[c] = tbl[c].round(1)
    tbl.to_csv(out_path)
    return tbl


if __name__ == "__main__":
    cs = load_compustat()
    crsp = load_crsp()
    sp = load_sp500()
    fred = load_fred()

    h = compute_historical_metrics(cs)
    # Save full metrics
    h.to_csv(OUT_TAB / "historical_metrics_full.csv")

    print("=== Historical metrics (key cols) ===")
    print(h[["revenue", "rev_growth", "ebit_margin", "roe", "sales_to_capital", "eff_tax_rate"]].to_string())

    # Beta estimation - 60-month trailing
    beta_info = estimate_beta(crsp, sp, lookback_months=60)
    print("\n=== Beta (60-month vs S&P 500) ===")
    for k, v in beta_info.items():
        print(f"  {k:20s} = {v}")
    pd.Series(beta_info).to_csv(OUT_TAB / "beta_estimates.csv", header=["value"])

    # Also full-sample beta for comparison
    beta_full = estimate_beta(crsp, sp, lookback_months=120)
    print("\n=== Beta (120-month full sample) ===")
    for k, v in beta_full.items():
        print(f"  {k:20s} = {v}")

    # Figures
    make_figure_1(h, OUT_FIG / "fig1_revenue_growth.png")
    make_figure_2(h, OUT_FIG / "fig2_ebit_margin.png")
    make_figure_3(h, OUT_FIG / "fig3_roe_bv_growth.png")
    print("\nFigures saved to", OUT_FIG)

    # Table 1
    t1 = make_table_1(h, OUT_TAB / "table1_historical_summary.csv")
    print("\n=== Table 1: Historical Summary ===")
    print(t1.to_string())
