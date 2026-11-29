"""Reusable cleaning primitives.

Each function takes a provider file and returns a tidy frame whose columns are
exactly the 3NF columns declared in ``config/codebook.json``. Nothing here joins
across providers or computes a derived series: that belongs to the estimation
step. See ``docs/spec/empirical_strategy.md``.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config"


def load_aliases() -> dict[str, str]:
    """Provider label -> canonical country name."""
    with (CONFIG / "country_aliases.json").open(encoding="utf-8") as handle:
        return json.load(handle)["aliases"]


def canonical_countries(frame: pd.DataFrame, column: str = "country") -> pd.Series:
    """Rename provider labels onto the canonical country names."""
    return frame[column].astype(str).str.strip().replace(load_aliases())


def wide_to_long_months(
    frame: pd.DataFrame,
    *,
    id_columns: list[str],
    value_name: str,
    month_prefix: str = "",
) -> pd.DataFrame:
    """Melt provider columns such as ``2000-M01`` into (id..., year_month, value).

    Rows with a blank or unparseable cell are dropped rather than written as
    zero, which the cleaning contract requires.
    """
    date_columns = [c for c in frame.columns if c[:4].isdigit() and "-M" in str(c)]
    if not date_columns:
        date_columns = [c for c in frame.columns if c[:4].isdigit()]

    long = frame.melt(
        id_vars=id_columns,
        value_vars=date_columns,
        var_name="raw_period",
        value_name=value_name,
    )
    long["year_month"] = (
        long["raw_period"].astype(str).str.replace(month_prefix, "", regex=False)
        .str.replace("-M", "-", regex=False)
    )
    long[value_name] = pd.to_numeric(long[value_name], errors="coerce")
    long = long.dropna(subset=[value_name])
    return long.drop(columns=["raw_period"])


def wide_to_long_years(
    frame: pd.DataFrame,
    *,
    id_columns: list[str],
    value_name: str,
) -> pd.DataFrame:
    """Melt annual provider columns such as ``2000`` into (id..., year, value)."""
    year_columns = [
        c for c in frame.columns if str(c)[:4].isdigit() and len(str(c)) == 4
    ]
    long = frame.melt(
        id_vars=id_columns,
        value_vars=year_columns,
        var_name="year",
        value_name=value_name,
    )
    long["year"] = long["year"].astype(int)
    long[value_name] = pd.to_numeric(long[value_name], errors="coerce")
    return long.dropna(subset=[value_name])


def month_end_to_month(series: pd.Series) -> pd.Series:
    """``2000-01-31`` -> ``2000-01``."""
    parsed = pd.to_datetime(series, errors="coerce", format="mixed")
    return parsed.dt.strftime("%Y-%m")


def assert_unique_key(frame: pd.DataFrame, key: list[str], table: str) -> None:
    """The 3NF contract is one row per key. Fail loudly instead of silently duplicating."""
    duplicated = frame.duplicated(key)
    if duplicated.any():
        sample = frame.loc[duplicated, key].head(3).to_dict("records")
        raise ValueError(f"{table}: duplicate keys on {key}: {sample}")


def sort_for_output(frame: pd.DataFrame, key: list[str]) -> pd.DataFrame:
    """Stable row order so a rebuild is byte-comparable with the imported table."""
    return frame.sort_values(key).reset_index(drop=True)
