"""ri_model.py - Residual Income valuation."""
import numpy as np


def ri_valuation(bv_0, ri, r, g_ri, shares):
    """
    Compute RI equity value and per-share value.
    bv_0: current book value of equity
    ri: array of explicit-period residual incomes
    r: cost of equity
    g_ri: long-run RI growth (often = g_inf, or 0 if RI decays)
    """
    horizon = len(ri)
    discount = (1 + r) ** np.arange(1, horizon + 1)
    pv_explicit = float(np.sum(ri / discount))
    # Terminal residual income
    ri_terminal = ri[-1] * (1 + g_ri)
    if r <= g_ri:
        tv = float("inf")
    else:
        tv = ri_terminal / (r - g_ri)
    pv_tv = tv / discount[-1]
    equity = bv_0 + pv_explicit + pv_tv
    per_share = equity / shares
    return {
        "bv_0": bv_0,
        "pv_explicit": pv_explicit,
        "pv_terminal": pv_tv,
        "equity_value": equity,
        "value_per_share": per_share,
    }
