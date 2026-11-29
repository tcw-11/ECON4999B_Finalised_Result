"""Cleaning steps, one function per cleaned table.

Add a step only when the transformation is fully determined by a provider file.
A table that needs a research decision stays imported and is listed in
``UNRESOLVED`` in ``scripts/pipeline/clean_data.py``.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.cleanlib import (
    canonical_countries,
    month_end_to_month,
    sort_for_output,
    wide_to_long_months,
    wide_to_long_years,
)

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "input"
CLEAN = ROOT / "cleaned"


def sample_countries() -> list[str]:
    """The 17-economy sample, read from the country entity table.

    Filtering here rather than in each step keeps the sample definition in one
    place: the entity table is the authority on which countries the project covers.
    """
    path = CLEAN / "country.csv"
    if not path.exists():
        raise FileNotFoundError(
            "cleaned/country.csv is the sample definition but is absent. "
            "Restore it before rebuilding panel tables."
        )
    return pd.read_csv(path)["country"].astype(str).str.strip().tolist()


def restrict_to_sample(frame: pd.DataFrame) -> pd.DataFrame:
    """Keep only rows whose country is in the sample."""
    return frame[frame["country"].isin(sample_countries())].copy()


def fx_rate() -> pd.DataFrame:
    """IMF ER (4.0.1), domestic currency per US dollar, period average.

    The provider file also carries an end-of-period series. The imported table
    matches the period average, so that is the series kept.
    """
    raw = pd.read_csv(RAW / "FX.csv", low_memory=False)
    raw = raw[raw["TYPE_OF_TRANSFORMATION"] == "Period average"].copy()
    raw["country"] = canonical_countries(raw, "COUNTRY")
    long = wide_to_long_months(raw, id_columns=["country"], value_name="local_per_usd")
    frame = restrict_to_sample(long)[["country", "year_month", "local_per_usd"]]
    return sort_for_output(frame, ["country", "year_month"])


def oil_price() -> pd.DataFrame:
    """FRED WTI spot price, monthly."""
    raw = pd.read_csv(RAW / "Oil Price.csv")
    frame = pd.DataFrame(
        {
            "year_month": month_end_to_month(raw["observation_date"]),
            "wti_spot": pd.to_numeric(raw["WTISPLC"], errors="coerce"),
        }
    ).dropna(subset=["wti_spot"])
    return sort_for_output(frame, ["year_month"])


def vix() -> pd.DataFrame:
    """CBOE VIX, month-end close. The workbook carries a five-line header block."""
    raw = pd.read_excel(RAW / "VIX.xlsx", header=None, skiprows=6)
    raw[0] = pd.to_datetime(raw[0], errors="coerce", format="mixed")
    raw = raw.dropna(subset=[0])
    frame = pd.DataFrame(
        {
            "year_month": month_end_to_month(raw[0]),
            "value": pd.to_numeric(raw[1], errors="coerce"),
        }
    ).dropna(subset=["value"])
    return sort_for_output(frame.drop_duplicates("year_month"), ["year_month"])


def gepu_current() -> pd.DataFrame:
    """Global economic policy uncertainty, monthly."""
    raw = pd.read_excel(RAW / "Global_Policy_Uncertainty_Data.xlsx")
    raw.columns = [str(c).strip() for c in raw.columns]
    year_col = next(c for c in raw.columns if c.lower().startswith("year"))
    month_col = next(c for c in raw.columns if c.lower().startswith("month"))
    value_col = next(c for c in raw.columns if "gepu" in c.lower() or "index" in c.lower())

    frame = pd.DataFrame(
        {
            "year_month": (
                pd.to_numeric(raw[year_col], errors="coerce").astype("Int64").astype(str)
                + "-"
                + pd.to_numeric(raw[month_col], errors="coerce")
                .astype("Int64")
                .astype(str)
                .str.zfill(2)
            ),
            "value": pd.to_numeric(raw[value_col], errors="coerce"),
        }
    ).dropna(subset=["value"])
    return sort_for_output(frame, ["year_month"])


def industrial_production() -> pd.DataFrame:
    """IMF PI (2.0.0), annual industrial production index."""
    raw = pd.read_csv(RAW / "Real industrial production.csv", low_memory=False)
    raw["country"] = canonical_countries(raw, "COUNTRY")
    long = restrict_to_sample(wide_to_long_years(raw, id_columns=["country"], value_name="index"))
    frame = long[["country", "year", "index"]]
    return sort_for_output(frame.drop_duplicates(["country", "year"]), ["country", "year"])


def debt_gdp() -> pd.DataFrame:
    """Gross general-government debt, percent of GDP, annual."""
    raw = pd.read_csv(RAW / "debt to GDP.csv", low_memory=False)
    raw = raw[
        raw["INDICATOR_LABEL"].astype(str).str.contains("Gross debt", na=False)
    ].copy()
    raw["country"] = canonical_countries(raw, "REF_AREA_LABEL")
    long = wide_to_long_years(
        raw, id_columns=["country", "FREQ_LABEL", "INDICATOR_LABEL"], value_name="debt_gdp_pct"
    )
    long = restrict_to_sample(long)
    frame = pd.DataFrame(
        {
            "country": long["country"],
            "period": long["year"],
            "frequency": long["FREQ_LABEL"],
            "debt_gdp_pct": long["debt_gdp_pct"],
            "source": long["INDICATOR_LABEL"],
        }
    )
    return sort_for_output(
        frame.drop_duplicates(["country", "period"]), ["country", "period"]
    )


# Every step above is safe to run. Steps whose transform is not yet determined
# are declared in scripts/pipeline/clean_data.py.
STEPS = {
    "fx_rate.csv": fx_rate,
    "oil_price.csv": oil_price,
    "vix.csv": vix,
    "gepu_current.csv": gepu_current,
    "industrial_production.csv": industrial_production,
    "debt_gdp.csv": debt_gdp,
}

# Tables that cannot be rebuilt from the files in input/ without a research
# decision or a missing provider file. Each keeps its imported values.
UNRESOLVED = {
    "wgi.csv": (
        "requires six governance dimensions: the workbook in input/wgi/ carries only "
        "the 'va' dimension (5,652 rows against 33,682 expected)"
    ),
    "capital_flow.csv": "requires the accounting-entry and sign convention (open decision capital_flow_sign)",
    "policy_rate.csv": "requires reconciliation of 18 per-country workbooks with different sample windows",
    "inflation.csv": "requires the year-on-year construction rule across 17 workbooks",
    "imports.csv": "requires the oil_fuels category mapping from monthly oil import.xlsx",
    "real_export.csv": "requires deflation by CPI; the deflator choice is not recorded in config/",
    "financial_development.csv": "requires the fd_fdi_ovrl column selected from a wide workbook",
    "gpr_index.csv": "requires deduplication of overlapping vintages in data_gpr_export.xls",
    "gpr_country.csv": "requires the country-level sheets from data_gpr_export.xls",
    "country.csv": (
        "sample definition imported from the analysis repository; it filters the "
        "other steps, so it cannot rebuild itself from input/"
    ),
    "cpi_values_3nf.csv": "requires the country sheet layout in monthly CPI.xlsx",
    "cpi_country_dim_3nf.csv": "dimension table of the CPI star schema; derives from CPI workbook sheet names",
    "cpi_time_dim_3nf.csv": "dimension table of the CPI star schema; derives from CPI workbook date headers",
    "replication_cleaned/country_month.csv": "replication panel imported from the literature-review folder, not built here",
    "replication_cleaned/coverage.csv": "replication coverage summary; treated as an imported artifact",
    "replication_cleaned/codebook.csv": "replication codebook; treated as an imported artifact",
}
