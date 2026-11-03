"""forecast.py
Build the deterministic forecast paths from a single parameter set.
"""
import numpy as np
import pandas as pd


def revenue_growth_path(g0: float, g_inf: float, k: float, horizon: int) -> np.ndarray:
    """Mean-reverting growth path: g_t = g_inf + (g0 - g_inf) * exp(-k*t)."""
    t = np.arange(1, horizon + 1)
    return g_inf + (g0 - g_inf) * np.exp(-k * t)


def margin_path(m0: float, m_inf: float, h: float, horizon: int) -> np.ndarray:
    """Mean-reverting margin path: m_t = m_inf + (m0 - m_inf) * exp(-h*t)."""
    t = np.arange(1, horizon + 1)
    return m_inf + (m0 - m_inf) * np.exp(-h * t)


def forecast_financials(base_inputs: dict, assumptions: dict, horizon: int = 5) -> pd.DataFrame:
    """
    Project all financial quantities for a given parameter set.
    
    base_inputs needs: revenue_0, ebit_0, ni_0, debt_0, cash_0, bv_equity_0, shares
    assumptions needs: g0, g_inf, m0, m_inf, k, h, sc, wacc, r, tau, i_d, payout
    
    Returns a DataFrame indexed by year 1..horizon with columns:
      revenue, growth, ebit_margin, ebit, nopat, reinvestment, fcff,
      interest, ni, bv_begin, bv_end, ri
    """
    R0 = base_inputs["revenue_0"]
    debt = base_inputs["debt_0"]
    BV0 = base_inputs["bv_equity_0"]
    tau = assumptions["tau"]
    i_d = assumptions["i_d"]
    payout = assumptions["payout"]
    sc = assumptions["sc"]
    r_cost = assumptions["r"]

    g = revenue_growth_path(assumptions["g0"], assumptions["g_inf"], assumptions["k"], horizon)
    m = margin_path(assumptions["m0"], assumptions["m_inf"], assumptions["h"], horizon)

    revenue = np.zeros(horizon)
    revenue[0] = R0 * (1 + g[0])
    for t in range(1, horizon):
        revenue[t] = revenue[t - 1] * (1 + g[t])

    ebit = revenue * m
    nopat = ebit * (1 - tau)

    # Reinvestment via sales-to-capital
    rev_prev = np.concatenate(([R0], revenue[:-1]))
    reinvestment = (revenue - rev_prev) / sc
    fcff = nopat - reinvestment

    # Interest expense, NI, and clean-surplus book value
    interest = np.full(horizon, debt * i_d)  # debt held constant
    pretax = ebit - interest
    taxes = pretax * tau
    ni = pretax - taxes  # = (EBIT - interest) * (1 - tau)
    div = ni * payout
    bv_begin = np.zeros(horizon)
    bv_end = np.zeros(horizon)
    prev_bv = BV0
    for t in range(horizon):
        bv_begin[t] = prev_bv
        bv_end[t] = prev_bv + ni[t] - div[t]
        prev_bv = bv_end[t]

    ri = ni - r_cost * bv_begin

    return pd.DataFrame({
        "year": np.arange(1, horizon + 1),
        "revenue": revenue, "growth": g, "ebit_margin": m,
        "ebit": ebit, "nopat": nopat,
        "reinvestment": reinvestment, "fcff": fcff,
        "interest": interest, "ni": ni,
        "bv_begin": bv_begin, "bv_end": bv_end, "ri": ri,
    }).set_index("year")
