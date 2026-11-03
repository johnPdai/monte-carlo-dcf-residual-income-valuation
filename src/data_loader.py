"""data_loader.py
Loaders for the four raw data sources used in this project:
  - Compustat annual fundamentals (TSLA)
  - CRSP monthly stock data (TSLA)
  - FRED 10Y Treasury yield (DGS10)
  - S&P 500 monthly closes (market proxy for beta)
"""
import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "phase1_data" / "raw"


def load_compustat(path: Path = None) -> pd.DataFrame:
    """Load Compustat annual fundamentals.
    Returns a DataFrame indexed by fiscal year with renamed columns:
      revenue, ebit, ni, txt, xint, dp, capx, oancf,
      debt (= dlc + dltt), cash (= che), bv_equity (= ceq),
      shares (= csho, in millions), dvt, total_assets, total_liab.
    All dollar fields are in $M; shares in millions.
    """
    path = path or DATA_DIR / "compustat_tsla.csv"
    df = pd.read_csv(path)
    df = df.copy()
    df["debt"] = df["dlc"].fillna(0) + df["dltt"].fillna(0)
    out = pd.DataFrame({
        "year": df["fyear"].astype(int),
        "revenue": df["sale"],
        "ebit": df["ebit"],
        "ni": df["ni"],
        "txt": df["txt"],
        "xint": df["xint"],
        "dp": df["dp"],
        "capx": df["capx"],
        "oancf": df["oancf"],
        "debt": df["debt"],
        "cash": df["che"],
        "bv_equity": df["ceq"],
        "shares": df["csho"],  # millions
        "dvt": df["dvt"],
        "total_assets": df["at"],
        "total_liab": df["lt"],
    }).set_index("year").sort_index()
    return out


def load_crsp(path: Path = None) -> pd.DataFrame:
    """Load CRSP monthly TSLA data.
    Returns a DataFrame indexed by month-end date with columns:
      price, ret, shares_thousands.
    """
    path = path or DATA_DIR / "crsp_tsla.csv"
    df = pd.read_csv(path)
    df["MthCalDt"] = pd.to_datetime(df["MthCalDt"])
    df = df.rename(columns={
        "MthCalDt": "date", "MthPrc": "price",
        "MthRet": "ret", "ShrOut": "shares_thousands"
    })
    return df[["date", "price", "ret", "shares_thousands"]].set_index("date").sort_index()


def load_fred(path: Path = None) -> pd.DataFrame:
    """Load FRED 10Y Treasury daily yield.
    Returns a DataFrame indexed by date with column rf (in decimal, e.g. 0.043).
    """
    path = path or DATA_DIR / "fred_dgs10.csv"
    df = pd.read_csv(path, na_values=["."])
    df["observation_date"] = pd.to_datetime(df["observation_date"])
    df = df.rename(columns={"observation_date": "date", "DGS10": "rf_pct"})
    df["rf"] = df["rf_pct"] / 100.0
    return df[["date", "rf"]].dropna().set_index("date").sort_index()


def load_sp500(path: Path = None) -> pd.DataFrame:
    """Load S&P 500 monthly closes (proxy for SPY).
    Returns a DataFrame indexed by month_start date with columns: sp500, sp500_ret.
    """
    path = path or DATA_DIR / "sp500_monthly.csv"
    df = pd.read_csv(path)
    df["month_start"] = pd.to_datetime(df["month_start"])
    return df.set_index("month_start").sort_index()


def get_base_inputs(year: int = 2025):
    """Get base-year inputs needed by the valuation models."""
    cs = load_compustat()
    crsp = load_crsp()
    fred = load_fred()
    row = cs.loc[year]
    # Current price = latest CRSP close
    latest = crsp.iloc[-1]
    # Risk-free rate = latest DGS10
    rf_latest = float(fred.iloc[-1]["rf"])
    rf_5yr_avg = float(fred.iloc[-252*5:]["rf"].mean())
    # Shares: prefer CRSP for current market cap, Compustat for fiscal year-end
    shares_crsp = float(latest["shares_thousands"]) / 1000.0  # thousands -> millions
    return {
        "year": year,
        "revenue_0": float(row["revenue"]),
        "ebit_0": float(row["ebit"]),
        "ni_0": float(row["ni"]),
        "debt_0": float(row["debt"]),
        "cash_0": float(row["cash"]),
        "bv_equity_0": float(row["bv_equity"]),
        "shares_compustat": float(row["shares"]),
        "shares_crsp_m": shares_crsp,
        "current_price": float(latest["price"]),
        "rf_latest": rf_latest,
        "rf_5yr_avg": rf_5yr_avg,
        "xint_0": float(row["xint"]),
    }


if __name__ == "__main__":
    cs = load_compustat()
    print("Compustat shape:", cs.shape)
    print(cs.tail(3))
    crsp = load_crsp()
    print("\nCRSP shape:", crsp.shape)
    print(crsp.tail(3))
    fred = load_fred()
    print("\nFRED shape:", fred.shape)
    print(fred.tail(3))
    sp = load_sp500()
    print("\nSP500 shape:", sp.shape)
    print(sp.tail(3))
    print("\nBase inputs (2025):")
    bi = get_base_inputs(2025)
    for k, v in bi.items():
        print(f"  {k:25s} = {v}")
