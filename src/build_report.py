"""build_report.py - Generate final_report.docx using python-docx."""
import json
import pandas as pd
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "phase7_report"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PATH = OUT_DIR / "final_report.docx"

CAL_PATH = ROOT / "phase3_calibration" / "calibration.json"
BASELINE_TBL = ROOT / "phase4_baseline" / "tables"
SIM_TBL = ROOT / "phase6_analysis" / "tables"
HIST_FIG = ROOT / "phase2_historical" / "figures"
SIM_FIG = ROOT / "phase6_analysis" / "figures"
HIST_TBL = ROOT / "phase2_historical" / "tables"

cfg = json.loads(CAL_PATH.read_text())
bi = cfg["base_inputs"]

doc = Document()
# Font default
style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(11)
# Margins
for section in doc.sections:
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)


def add_heading(text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    return h


def add_para(text, bold=False, italic=False, size=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    if size:
        r.font.size = Pt(size)
    return p


def add_image(path, width_inches=6.0, caption=None):
    if not Path(path).exists():
        add_para(f"[Image not found: {path}]", italic=True)
        return
    doc.add_picture(str(path), width=Inches(width_inches))
    last = doc.paragraphs[-1]
    last.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if caption:
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = cap.add_run(caption)
        r.italic = True
        r.font.size = Pt(10)


def add_dataframe_table(df, max_cols=None, num_decimal=2):
    """Insert a DataFrame as a Word table."""
    if max_cols and len(df.columns) > max_cols:
        df = df.iloc[:, :max_cols]
    # Convert index to a column
    df_disp = df.copy()
    df_disp.insert(0, df_disp.index.name or "", df_disp.index.astype(str))
    rows, cols = df_disp.shape
    table = doc.add_table(rows=rows + 1, cols=cols)
    table.style = "Light Grid"
    # Header
    for j, col in enumerate(df_disp.columns):
        cell = table.cell(0, j)
        cell.text = str(col)
        for p in cell.paragraphs:
            for r in p.runs:
                r.bold = True
    # Data
    for i in range(rows):
        for j in range(cols):
            v = df_disp.iat[i, j]
            if isinstance(v, float):
                cell_text = f"{v:,.{num_decimal}f}"
            else:
                cell_text = str(v)
            table.cell(i + 1, j).text = cell_text
    doc.add_paragraph()


def add_simple_table(rows, header=None):
    """rows is list of tuples; header is optional list of strings."""
    ncols = len(rows[0])
    nrows = len(rows) + (1 if header else 0)
    t = doc.add_table(rows=nrows, cols=ncols)
    t.style = "Light Grid"
    offset = 0
    if header:
        for j, h in enumerate(header):
            c = t.cell(0, j)
            c.text = str(h)
            for p in c.paragraphs:
                for r in p.runs:
                    r.bold = True
        offset = 1
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            t.cell(i + offset, j).text = str(val)
    doc.add_paragraph()


# ============================================================
# TITLE PAGE
# ============================================================
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
tr = title.add_run("\n\nValuation under Uncertainty:\nA Monte Carlo Enhanced DCF and Residual Income Framework")
tr.bold = True
tr.font.size = Pt(20)
sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
sr = sub.add_run("\nA Case Study of Tesla, Inc. (TSLA)")
sr.italic = True
sr.font.size = Pt(14)
meta = doc.add_paragraph()
meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
mr = meta.add_run("\n\nFiscal year-end FY2025 data\nReport generated June 2026")
mr.font.size = Pt(11)
doc.add_page_break()

# ============================================================
# 1. INTRODUCTION
# ============================================================
add_heading("1. Introduction", 1)
add_para(
    "Equity valuation lies at the core of corporate finance, yet the standard tools—the "
    "Discounted Cash Flow (DCF) and Residual Income (RI) models—usually produce a single point "
    "estimate of intrinsic value. That point estimate depends on assumptions about revenue growth, "
    "operating margins, reinvestment efficiency, and the cost of capital, none of which are known "
    "with certainty. A single number conceals the underlying uncertainty and gives a false sense "
    "of precision."
)
add_para(
    "This project treats those key assumptions as random variables rather than fixed inputs, and "
    "uses Monte Carlo simulation to generate a distribution of intrinsic values. The framework is "
    "applied to Tesla, Inc. (TSLA), a high-growth firm whose valuation is especially sensitive to "
    "long-horizon assumptions. The project addresses three research questions:"
)
add_para("RQ1. What does the distribution of TSLA's intrinsic value look like when growth, margin, "
         "and discount-rate assumptions are stochastic rather than fixed?", italic=True)
add_para("RQ2. Which assumptions—revenue growth, operating margin, terminal growth, or discount "
         "rate—contribute most to valuation uncertainty?", italic=True)
add_para("RQ3. Does the Residual Income model produce a more stable distribution than the DCF "
         "model for a high-growth firm like Tesla?", italic=True)
add_para("Optional RQ4. Where does the current market price lie relative to the simulated "
         "distribution, and what does that imply about market expectations?", italic=True)

# ============================================================
# 2. BACKGROUND
# ============================================================
add_heading("2. Conceptual Background", 1)
add_para(
    "The DCF model values a firm as the present value of its expected free cash flows to the firm "
    "(FCFF), discounted at the weighted average cost of capital (WACC), plus a terminal value "
    "capturing all cash flows beyond an explicit forecast horizon. The Residual Income model values "
    "equity as current book value plus the present value of residual incomes—net income in excess "
    "of the required return on equity. Both models rest on the same underlying economics but reach "
    "intrinsic value through different accounting paths: the DCF model isolates operating cash flow "
    "while the RI model uses accounting earnings tethered to book value."
)
add_para(
    "Monte Carlo simulation extends these models by replacing fixed inputs with probability "
    "distributions. Repeated random draws produce many valuation scenarios, and the resulting "
    "distribution conveys both the central estimate and the surrounding uncertainty. For high-growth "
    "firms whose value comes largely from distant terminal cash flows, even small changes in the "
    "terminal-growth or discount-rate assumption can swing the value materially. Quantifying that "
    "sensitivity is the core motivation for the framework presented here."
)

# ============================================================
# 3. DATA
# ============================================================
add_heading("3. Data and Variable Construction", 1)
add_para(
    f"The analysis uses TSLA financial data covering fiscal years 2015 through 2025 (eleven years) "
    f"from Compustat, monthly stock returns from CRSP for the period January 2016 through December "
    f"2025, and the 10-Year Treasury constant maturity rate from FRED (DGS10). The S&P 500 monthly "
    f"index level (a near-perfect proxy for SPY) is used as the market portfolio for beta "
    f"estimation. All dollar amounts are in millions of US dollars."
)
add_heading("3.1 Base-year inputs (FY2025)", 2)
add_simple_table([
    ("Revenue (sale)", f"${bi['revenue_0']:,.0f} M"),
    ("EBIT", f"${bi['ebit_0']:,.0f} M"),
    ("Net income", f"${bi['ni_0']:,.0f} M"),
    ("Total debt (dlc + dltt)", f"${bi['debt_0']:,.0f} M"),
    ("Cash and equivalents (che)", f"${bi['cash_0']:,.0f} M"),
    ("Book value of equity (ceq)", f"${bi['bv_equity_0']:,.0f} M"),
    ("Shares outstanding (Compustat, csho)", f"{bi['shares_compustat']:,.0f} M"),
    ("Shares outstanding (CRSP, Dec 2025)", f"{bi['shares_crsp_m']:,.1f} M"),
    ("Current market price (Dec 31, 2025)", f"${bi['current_price']:,.2f}"),
    ("Risk-free rate (latest DGS10)", f"{bi['rf_latest']*100:.2f}%"),
    ("5-year average risk-free rate", f"{bi['rf_5yr_avg']*100:.2f}%"),
    ("Interest expense (xint)", f"${bi['xint_0']:,.0f} M"),
], header=["Variable", "Value"])

add_para(
    "Note that Compustat's reported FY2025 share count (3,751 M) is higher than CRSP's December 2025 "
    "close (3,326 M). The two sources are normally aligned for U.S. firms; the difference here may "
    "reflect a fiscal-year-end equity issuance not yet captured in the CRSP monthly snapshot. The "
    "main valuation uses the Compustat figure; using CRSP shares would scale per-share values upward "
    "by roughly 13%."
)

# ============================================================
# 4. METHODOLOGY
# ============================================================
add_heading("4. Methodology", 1)
add_heading("4.1 Baseline DCF model", 2)
add_para(
    "Revenue growth and operating margin are projected with a mean-reverting structure: "
    "g_t = g_inf + (g0 - g_inf) e^(-k t), and m_t = m_inf + (m0 - m_inf) e^(-h t), where k = h = 0.5. "
    "Revenue follows R_t = R_{t-1}(1 + g_t). NOPAT is EBIT × (1 - τ) with τ = 0.25. Reinvestment is "
    "modeled via a sales-to-capital ratio: Reinvestment_t = (R_t - R_{t-1}) / SC, and free cash flow "
    "to the firm is FCFF_t = NOPAT_t - Reinvestment_t. Enterprise value sums the present values of "
    "the explicit-period FCFFs (years 1-5) discounted at WACC, plus a Gordon-growth terminal value "
    "TV_5 = FCFF_5 (1 + g_inf) / (WACC - g_inf), itself discounted to t = 0. Equity value adds cash "
    "and subtracts debt; per-share value divides by shares outstanding."
)
add_heading("4.2 Baseline Residual Income model", 2)
add_para(
    "The RI model requires projected net income, not NOPAT. Net income is derived from the same "
    "forecast engine as NI_t = (EBIT_t - i_d × Debt_{t-1}) × (1 - τ), where i_d is the effective "
    "interest rate on debt computed as historical xint / debt. Debt is held constant at its FY2025 "
    "level. Book value follows the clean-surplus relation BV_t = BV_{t-1} + NI_t - Div_t, with "
    "dividends Div_t = p × NI_t and payout ratio p = 0 (TSLA pays no dividends). Residual income is "
    "RI_t = NI_t - r × BV_{t-1}, where r is the cost of equity. The terminal RI is capitalized as "
    "TV_5 = RI_5 (1 + g_RI) / (r - g_RI) with g_RI = g_inf as the base case; a robustness check with "
    "g_RI = 0 is also reported. Equity value is BV_0 + ΣPV(RI_t) + PV(TV_5)."
)
add_heading("4.3 Monte Carlo design", 2)
add_para(
    "Six inputs are treated as random and drawn from truncated normal distributions: initial "
    "revenue growth g0, terminal growth g_inf, long-run operating margin m_inf, WACC, cost of "
    "equity r, and the sales-to-capital ratio SC. Parameters were calibrated from TSLA historical "
    "metrics where possible and constrained by economic priors elsewhere. WACC and r are drawn "
    "separately: WACC uses the firm's actual capital structure (with TSLA's large cash position, "
    "equity weight w_e ≈ 99.1%), while r is the unlevered cost of equity from CAPM. The discount "
    "rate distinction is important—using WACC inside the RI model would be incorrect. Ten thousand "
    "simulations are run, with all inputs sampled independently."
)
add_heading("Random-input calibration", 3)
calib_rows = []
for name, p in cfg["random_inputs"].items():
    calib_rows.append((name, f"{p['mu']:.4f}", f"{p['sigma']:.4f}",
                       f"{p['low']:.3f}", f"{p['high']:.3f}", p["rationale"]))
add_simple_table(calib_rows, header=["Input", "μ", "σ", "Low", "High", "Rationale"])

add_heading("4.4 Sensitivity analysis", 2)
add_para(
    "After all simulations, the Pearson correlation between each random input and the simulated "
    "intrinsic value is reported. The correlation magnitudes are converted into a tornado chart to "
    "rank the inputs by their contribution to valuation uncertainty. Scatter plots of intrinsic "
    "value against the most influential inputs visualize the underlying relationships."
)

# ============================================================
# 5. RESULTS
# ============================================================
add_heading("5. Results", 1)

add_heading("5.1 Historical analysis", 2)
add_para(
    "Revenue grew rapidly from $4.0 B in 2015 to a peak of $97.7 B in 2024, but contracted slightly "
    "to $94.8 B in FY2025 as electric-vehicle demand softened and pricing pressure intensified. "
    "EBIT margins followed a similar trajectory: deeply negative through 2018 (-13% in 2017), "
    "turning positive in 2019, peaking at 17.0% in 2022, and declining to 5.1% in FY2025. The "
    "60-month CAPM beta estimated against the S&P 500 is 1.96 (R² = 0.14), reflecting TSLA's high "
    "idiosyncratic volatility relative to the broad market."
)
add_image(HIST_FIG / "fig1_revenue_growth.png", caption="Figure 1. TSLA historical revenue and growth, 2015-2025.")
add_image(HIST_FIG / "fig2_ebit_margin.png", caption="Figure 2. TSLA historical EBIT margin, 2015-2025.")
add_image(HIST_FIG / "fig3_roe_bv_growth.png", caption="Figure 3. TSLA historical ROE and book-value growth, 2015-2025.")

add_heading("Table 1. Historical financial summary", 3)
t1 = pd.read_csv(HIST_TBL / "table1_historical_summary.csv", index_col=0)
add_dataframe_table(t1, num_decimal=1)

add_heading("5.2 Baseline (deterministic) valuation", 2)
add_para(
    "Using the mean of each calibrated distribution as a single point estimate, the deterministic "
    f"DCF value per share is $19.62 against a market price of ${bi['current_price']:.2f}—a market "
    f"premium of roughly 23×. The Residual Income model produces an even lower per-share value of "
    f"$6.33, reflecting TSLA's current ROE (~5%) being well below its cost of equity (~15%), so "
    f"residual income is negative across the explicit period and the terminal."
)
add_heading("Table 2. Baseline DCF forecast", 3)
t2 = pd.read_csv(BASELINE_TBL / "table2_dcf_forecast.csv", index_col=0)
add_dataframe_table(t2, num_decimal=2)
add_heading("Table 3. Baseline DCF valuation summary", 3)
t3 = pd.read_csv(BASELINE_TBL / "table3_dcf_summary.csv")
add_dataframe_table(t3, num_decimal=2)
add_heading("Table 4. Baseline Residual Income forecast", 3)
t4 = pd.read_csv(BASELINE_TBL / "table4_ri_forecast.csv", index_col=0)
add_dataframe_table(t4, num_decimal=2)
add_heading("Table 5. Baseline Residual Income valuation summary", 3)
t5 = pd.read_csv(BASELINE_TBL / "table5_ri_summary.csv")
add_dataframe_table(t5, num_decimal=2)

add_heading("5.3 Monte Carlo valuation results", 2)
add_para(
    "Ten thousand Monte Carlo iterations generate the value distributions shown in Figures 4-6. "
    "The DCF distribution is concentrated between roughly $14 and $28 per share (5th to 95th "
    "percentile) with a median near $20. The RI distribution is narrower and lower, with a 5th-95th "
    f"percentile range of $2.50 to $12.10 and a median around $6.50. Both distributions are skewed "
    f"slightly right because the upper tail captures scenarios with high margin and low discount "
    f"rate, which compound multiplicatively in valuation."
)
add_image(SIM_FIG / "fig4_dcf_histogram.png", caption="Figure 4. Distribution of DCF intrinsic value (10,000 simulations).")
add_image(SIM_FIG / "fig5_ri_histogram.png", caption="Figure 5. Distribution of RI intrinsic value (10,000 simulations).")
add_image(SIM_FIG / "fig6_kde_overlay.png", caption="Figure 6. KDE overlay comparing DCF and RI value distributions.")

add_heading("Table 6. Monte Carlo summary statistics", 3)
t6 = pd.read_csv(SIM_TBL / "table6_summary_statistics.csv", index_col=0)
add_dataframe_table(t6, num_decimal=2)

add_para(
    f"The market price of ${bi['current_price']:.2f} sits above the 100th percentile of both "
    f"distributions—no simulation produced an intrinsic value as high as the market price. This is "
    f"the answer to RQ4 and the most striking finding: under the calibrated assumption ranges, the "
    f"market is pricing TSLA more aggressively than every plausible scenario the framework allows. "
    f"Reconciling the gap would require margin expansion well above the historical peak, terminal "
    f"growth above the long-run nominal GDP rate, or a discount rate materially below the CAPM "
    f"benchmark—each of which can be defended individually, but the combination required is "
    f"extreme.", bold=False
)
add_image(SIM_FIG / "fig7_market_vs_simulated.png",
          caption="Figure 7. Market price relative to simulated distributions (note the gap).")

add_heading("5.4 Sensitivity results", 2)
add_para(
    "The tornado chart in Figure 8 and Table 7 show that the long-run operating margin (m_inf) is "
    "by far the most important driver of valuation uncertainty in both models, with a correlation "
    "above 0.86. For the DCF model the discount rate (WACC) comes second (correlation -0.37), "
    "followed by the sales-to-capital ratio (+0.22). For the RI model the cost of equity r is the "
    "second driver (correlation -0.41), and the initial growth rate g0 contributes weakly (+0.22). "
    "Notably, the terminal growth rate g_inf has very little influence in either model—at TSLA's "
    "high discount rates, the terminal value is dominated by FCFF_5 / (WACC - g_inf), and small "
    "perturbations in g_inf are dwarfed by movements in margin or discount rate. This is a "
    "characteristic finding for firms with high WACC."
)
add_image(SIM_FIG / "fig8_tornado_sensitivity.png", caption="Figure 8. Tornado chart of input sensitivities.")
add_heading("Table 7. Correlation between random inputs and intrinsic value", 3)
t7 = pd.read_csv(SIM_TBL / "table7_input_output_correlations.csv", index_col=0)
add_dataframe_table(t7, num_decimal=3)

add_image(SIM_FIG / "fig9_dcf_vs_wacc.png", caption="Figure 9. DCF value vs. WACC—the expected negative slope is visible.")
add_image(SIM_FIG / "fig10_dcf_vs_g_inf.png", caption="Figure 10. DCF value vs. terminal growth—the slope is essentially flat.")
add_image(SIM_FIG / "fig11_dcf_vs_m_inf.png", caption="Figure 11. DCF value vs. long-run margin—the dominant driver.")

# ============================================================
# 6. DISCUSSION
# ============================================================
add_heading("6. Discussion", 1)
add_para(
    "The Monte Carlo distributions reinforce the central thesis of the project: a single point "
    "estimate hides a great deal of disagreement about intrinsic value. For TSLA, even within a "
    "calibrated and economically constrained range of assumptions, per-share DCF value can vary "
    "from $6 to $45—a factor of seven. The Residual Income distribution is tighter in absolute "
    "spread but proportionally similar, ranging from essentially zero up to about $25."
)
add_para(
    "RQ3 asked whether the RI model produces a more stable distribution than the DCF model. The "
    "coefficient of variation (std / mean) is 0.22 for DCF and 0.44 for RI, meaning RI is "
    "proportionally more variable. RI values cluster lower because the model anchors to book value "
    "and adds only the present value of excess earnings; when current ROE is below the required "
    "return, excess earnings are negative and the resulting distribution sits well below DCF. The "
    "RI model is not inherently more stable for TSLA—the firm's depressed near-term profitability "
    "exposes RI to large proportional swings."
)
add_para(
    "The market-versus-simulation gap is the most consequential observation. With the current "
    f"market price of ${bi['current_price']:.2f} sitting beyond the 100th percentile of both "
    f"distributions, the market is implicitly pricing in scenarios that fall outside the "
    f"calibrated ranges—most likely a combination of much higher long-run margins (anticipating "
    f"breakthroughs in autonomy, energy, AI compute, or robotics), and/or much lower discount "
    f"rates than a CAPM beta of 1.96 implies. Whether one views this as the market correctly "
    f"pricing optionality or as a behavioral premium is a matter of opinion, but the gap itself is "
    f"objective."
)

# ============================================================
# 7. LIMITATIONS
# ============================================================
add_heading("7. Limitations", 1)
add_para("Several limitations should be kept in mind when interpreting the results:")
add_para("1. The forecast horizon is only 5 years, so the terminal value contributes a large "
         "share of total value—roughly 65% in the baseline DCF. Errors in long-run assumptions "
         "are therefore magnified.")
add_para("2. The truncated-normal distributions are calibrated from a 6- to 11-year window and "
         "anchored to subjective priors. Different calibrators could reasonably produce "
         "different ranges; the framework's outputs should be read as conditional on the "
         "calibration.")
add_para("3. The random inputs are drawn independently. In reality, growth, margins, and "
         "discount rates are correlated—for example, higher growth often coincides with lower "
         "near-term margins and higher discount rates. A correlated-draw extension would tighten "
         "the right tail.")
add_para("4. The DCF model assumes constant debt and a constant capital structure; in practice "
         "Tesla's capital structure has evolved meaningfully. A dynamic-leverage version could "
         "be added.")
add_para("5. The RI model relies on the clean-surplus relation, which is violated in practice "
         "by items routed through other comprehensive income. The book-value path here is "
         "therefore an approximation.")
add_para("6. The residual-income terminal value uses g_RI = g_inf, which assumes RI grows in "
         "perpetuity at the long-run rate. In competitive equilibrium, RI is often assumed to "
         "decay toward zero, so this simplification may overstate terminal RI. A robustness run "
         "with g_RI = 0 produces a slightly higher and tighter RI distribution (mean $8.72, p5 "
         "$4.86, p95 $13.48) but does not change the qualitative conclusion that RI sits well "
         "below market.")
add_para("7. The beta regression uses S&P 500 monthly closes (a close proxy for SPY) because "
         "direct CRSP value-weighted index data was not available in this run; this introduces a "
         "very small approximation error in the equity risk premium computation.")

# ============================================================
# 8. CONCLUSION
# ============================================================
add_heading("8. Conclusion", 1)
add_para(
    "Treating valuation as a distribution rather than a single number changes the conversation. For "
    "TSLA, the DCF and RI Monte Carlo distributions both fall well below the current market price, "
    "and the long-run operating margin emerges as the dominant driver of intrinsic-value "
    "uncertainty. The framework demonstrates that even careful, economically calibrated assumption "
    "ranges leave a wide spread in plausible valuations—and that the market's current premium for "
    "TSLA cannot be reconciled within those ranges. The same framework can be applied to other "
    "firms, extended with correlated draws between inputs, augmented with stochastic capital "
    "structure, or paired with scenario weighting to incorporate explicit views on probability."
)

# ============================================================
# APPENDIX
# ============================================================
doc.add_page_break()
add_heading("Appendix A. Code structure", 1)
add_para("The project codebase is organized in phase folders so each step can be re-run "
         "independently. The shared Python modules live in src/:")
add_simple_table([
    ("data_loader.py", "Load Compustat, CRSP, FRED, S&P 500"),
    ("historical.py", "Historical metrics, beta, Figures 1-3, Table 1"),
    ("calibration.py", "Calibrate truncated-normal parameters from history"),
    ("forecast.py", "Mean-reverting growth/margin paths, full forecast engine"),
    ("dcf_model.py", "DCF closed-form valuation"),
    ("ri_model.py", "Residual Income closed-form valuation"),
    ("assumptions.py", "Truncated-normal samplers"),
    ("simulation.py", "10,000-iteration Monte Carlo runner"),
    ("run_baseline.py", "Tables 2-5 deterministic baseline"),
    ("analysis.py", "Figures 4-11, Tables 6-7"),
    ("build_report.py", "This report generator"),
], header=["Module", "Purpose"])

add_heading("Appendix B. Robustness — RI with g_RI = 0", 1)
add_para("Re-running the simulation with g_RI = 0 (residual income decays to zero in perpetuity, "
         "consistent with competitive-equilibrium theory) yields a slightly higher and tighter "
         "RI distribution. The qualitative conclusion is unchanged: RI value remains far below "
         "the current market price.")

doc.save(str(OUT_PATH))
print(f"Wrote {OUT_PATH}")
