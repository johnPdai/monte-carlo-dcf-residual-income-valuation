"""dcf_model.py - DCF valuation."""
import numpy as np


def dcf_valuation(fcff, wacc, g_inf, debt, cash, shares):
    """
    Compute DCF enterprise value, equity value, and per-share value.
    fcff: array of explicit-period FCFFs
    Returns dict.
    """
    horizon = len(fcff)
    # PV of explicit period
    discount = (1 + wacc) ** np.arange(1, horizon + 1)
    pv_explicit = float(np.sum(fcff / discount))
    # Terminal value (Gordon growth)
    fcff_terminal = fcff[-1] * (1 + g_inf)
    if wacc <= g_inf:
        tv = float("inf")
    else:
        tv = fcff_terminal / (wacc - g_inf)
    pv_tv = tv / discount[-1]
    ev = pv_explicit + pv_tv
    equity = ev - debt + cash
    per_share = equity / shares
    return {
        "pv_explicit": pv_explicit,
        "pv_terminal": pv_tv,
        "enterprise_value": ev,
        "equity_value": equity,
        "value_per_share": per_share,
        "terminal_value_raw": tv,
    }
