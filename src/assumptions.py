"""assumptions.py - truncated normal samplers."""
import numpy as np
from scipy.stats import truncnorm


def truncnorm_rvs(mu, sigma, low, high, size, rng):
    a = (low - mu) / sigma
    b = (high - mu) / sigma
    return truncnorm.rvs(a, b, loc=mu, scale=sigma, size=size, random_state=rng)


def draw_assumptions(n: int, cfg: dict, seed: int = 42) -> dict:
    """Draw n parameter sets from the calibrated distributions."""
    rng = np.random.default_rng(seed)
    ri = cfg["random_inputs"]

    def draw(name):
        p = ri[name]
        return truncnorm_rvs(p["mu"], p["sigma"], p["low"], p["high"], n, rng)

    return {
        "g0": draw("g_0"),
        "g_inf": draw("g_inf"),
        "m_inf": draw("m_inf"),
        "wacc": draw("wacc"),
        "r": draw("r"),
        "sc": draw("sales_to_capital"),
    }
