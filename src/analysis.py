"""analysis.py - Phase 6 figures (4-11) and tables (6-7)."""
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parent.parent
OUT_FIG = ROOT / "phase6_analysis" / "figures"
OUT_TAB = ROOT / "phase6_analysis" / "tables"
OUT_FIG.mkdir(parents=True, exist_ok=True)
OUT_TAB.mkdir(parents=True, exist_ok=True)

CAL = ROOT / "phase3_calibration" / "calibration.json"
SIM = ROOT / "phase5_monte_carlo" / "sim_results.csv"


def summarize(values):
    s = pd.Series(values)
    return {
        "mean": s.mean(),
        "median": s.median(),
        "std": s.std(ddof=1),
        "p5": s.quantile(0.05),
        "p25": s.quantile(0.25),
        "p75": s.quantile(0.75),
        "p95": s.quantile(0.95),
        "min": s.min(),
        "max": s.max(),
    }


def main():
    df = pd.read_csv(SIM)
    cfg = json.loads(CAL.read_text())
    current_price = cfg["base_inputs"]["current_price"]

    dcf = df["dcf_value_per_share"]
    ri = df["ri_value_per_share"]

    # === Table 6: Summary statistics ===
    t6 = pd.DataFrame({"DCF": summarize(dcf), "RI": summarize(ri)}).T
    t6 = t6[["mean", "median", "std", "p5", "p25", "p75", "p95", "min", "max"]]
    t6 = t6.round(2)
    t6.to_csv(OUT_TAB / "table6_summary_statistics.csv")
    print("=== Table 6 ===")
    print(t6.to_string())

    # Percentile of current price in each distribution
    dcf_pct = (dcf < current_price).mean() * 100
    ri_pct = (ri < current_price).mean() * 100
    print(f"\nCurrent price ${current_price:.2f}")
    print(f"  DCF: market price > {dcf_pct:.1f}% of simulated values")
    print(f"  RI : market price > {ri_pct:.1f}% of simulated values")

    # === Figure 4: DCF histogram ===
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(dcf, bins=60, color="#1f77b4", alpha=0.75, edgecolor="white")
    ax.axvline(dcf.median(), color="black", linestyle="--", label=f"Median: ${dcf.median():.2f}")
    ax.axvline(dcf.mean(), color="red", linestyle="--", label=f"Mean: ${dcf.mean():.2f}")
    ax.set_xlabel("DCF Value per Share ($)")
    ax.set_ylabel("Frequency")
    ax.set_title("Figure 4: Distribution of DCF Intrinsic Value (10,000 simulations)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT_FIG / "fig4_dcf_histogram.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # === Figure 5: RI histogram ===
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(ri, bins=60, color="#2ca02c", alpha=0.75, edgecolor="white")
    ax.axvline(ri.median(), color="black", linestyle="--", label=f"Median: ${ri.median():.2f}")
    ax.axvline(ri.mean(), color="red", linestyle="--", label=f"Mean: ${ri.mean():.2f}")
    ax.set_xlabel("RI Value per Share ($)")
    ax.set_ylabel("Frequency")
    ax.set_title("Figure 5: Distribution of Residual Income Intrinsic Value (10,000 simulations)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT_FIG / "fig5_ri_histogram.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # === Figure 6: KDE overlay ===
    from scipy.stats import gaussian_kde
    xgrid = np.linspace(min(dcf.min(), ri.min()) - 2, max(dcf.max(), ri.max()) + 2, 500)
    fig, ax = plt.subplots(figsize=(9, 5))
    kde_d = gaussian_kde(dcf)
    kde_r = gaussian_kde(ri)
    ax.plot(xgrid, kde_d(xgrid), color="#1f77b4", linewidth=2.5, label="DCF")
    ax.plot(xgrid, kde_r(xgrid), color="#2ca02c", linewidth=2.5, label="RI")
    ax.fill_between(xgrid, 0, kde_d(xgrid), color="#1f77b4", alpha=0.2)
    ax.fill_between(xgrid, 0, kde_r(xgrid), color="#2ca02c", alpha=0.2)
    ax.set_xlabel("Value per Share ($)")
    ax.set_ylabel("Density")
    ax.set_title("Figure 6: KDE Comparison of DCF and RI Valuation Distributions")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT_FIG / "fig6_kde_overlay.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # === Figure 7: Market price vs simulated distribution ===
    # Use a log x-scale because market price is far above intrinsic estimates
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    for ax, vals, label, color in [(axes[0], dcf, "DCF", "#1f77b4"),
                                    (axes[1], ri, "RI", "#2ca02c")]:
        ax.hist(vals, bins=60, color=color, alpha=0.75, edgecolor="white")
        ax.axvline(current_price, color="red", linewidth=2,
                   label=f"Market: ${current_price:.2f}")
        ax.axvline(vals.median(), color="black", linestyle="--",
                   label=f"Median: ${vals.median():.2f}")
        ax.set_xlabel(f"{label} Value per Share ($)")
        ax.set_ylabel("Frequency")
        ax.set_title(f"{label} vs Market Price")
        ax.legend()
        ax.grid(alpha=0.3)
        # Set x range to capture market price as a reference
        xmax = max(vals.max() * 1.05, current_price * 1.1)
        ax.set_xlim(left=0, right=xmax)
    fig.suptitle("Figure 7: Market Price vs Simulated Intrinsic Value Distributions", fontsize=13)
    fig.tight_layout()
    fig.savefig(OUT_FIG / "fig7_market_vs_simulated.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # === Sensitivity analysis ===
    inputs = ["g0", "g_inf", "m_inf", "wacc", "r", "sc"]
    sens_dcf = {}
    sens_ri = {}
    for col in inputs:
        sens_dcf[col] = df[col].corr(dcf)
        sens_ri[col] = df[col].corr(ri)
    sens = pd.DataFrame({"DCF correlation": sens_dcf, "RI correlation": sens_ri})
    sens = sens.round(3)
    sens.to_csv(OUT_TAB / "table7_input_output_correlations.csv")
    print("\n=== Table 7 ===")
    print(sens.to_string())

    # === Figure 8: Tornado chart ===
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    for ax, model, label in [(axes[0], "DCF correlation", "DCF"),
                              (axes[1], "RI correlation", "RI")]:
        srt = sens[model].abs().sort_values()
        order = srt.index.tolist()
        vals = sens.loc[order, model]
        colors = ["#d62728" if v < 0 else "#1f77b4" for v in vals]
        ax.barh(order, vals, color=colors, alpha=0.8)
        ax.axvline(0, color="black", linewidth=0.5)
        ax.set_xlabel("Correlation with intrinsic value")
        ax.set_title(f"{label} sensitivity")
        ax.grid(alpha=0.3, axis="x")
    fig.suptitle("Figure 8: Tornado Chart of Input Sensitivities (correlation)", fontsize=13)
    fig.tight_layout()
    fig.savefig(OUT_FIG / "fig8_tornado_sensitivity.png", dpi=140, bbox_inches="tight")
    plt.close(fig)

    # === Figures 9-11: scatter plots ===
    scatter_pairs = [
        ("wacc", "Figure 9: DCF Value vs WACC", "fig9_dcf_vs_wacc.png"),
        ("g_inf", "Figure 10: DCF Value vs Terminal Growth", "fig10_dcf_vs_g_inf.png"),
        ("m_inf", "Figure 11: DCF Value vs Long-Run Margin", "fig11_dcf_vs_m_inf.png"),
    ]
    for col, title, fname in scatter_pairs:
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.scatter(df[col], dcf, s=4, alpha=0.25, color="#1f77b4")
        # Trend line via OLS
        coef = np.polyfit(df[col], dcf, 1)
        xline = np.linspace(df[col].min(), df[col].max(), 100)
        ax.plot(xline, np.polyval(coef, xline), color="red", linewidth=2,
                label=f"OLS slope: {coef[0]:.1f}")
        if col in ("wacc", "g_inf", "r"):
            ax.set_xlabel(f"{col} (decimal)")
        else:
            ax.set_xlabel(col)
        ax.set_ylabel("DCF Value per Share ($)")
        ax.set_title(title)
        ax.legend()
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(OUT_FIG / fname, dpi=140, bbox_inches="tight")
        plt.close(fig)

    print("\nFigures written to", OUT_FIG)


if __name__ == "__main__":
    main()
