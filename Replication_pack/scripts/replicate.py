"""Replicate the tables in Can Institutions Buffer for Emerging Market Exchange Rates.

Reads the cleaned panel in Replication_pack/cleaned and writes estimates,
correlation tables, and a cell-by-cell comparison with the paper under
Replication_pack/output. One estimator is used for every regression:
country fixed effects, country-clustered standard errors, and a two-sided
t test with G - 1 degrees of freedom.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEANED = ROOT / "cleaned"
OUT = ROOT / "output"

DIMS = ["va", "pv", "ge", "rq", "rl", "cc"]
DIM_LABEL = {
    "va": "Voice and accountability",
    "pv": "Political stability",
    "ge": "Government effectiveness",
    "rq": "Regulatory quality",
    "rl": "Rule of law",
    "cc": "Control of corruption",
}
MONTHLY_X = [
    "d_policy_rate_l1",
    "d_inflation_l1",
    "d_log_oil_l1",
    "ln_vix_l1",
    "d_log_gepu_l1",
    "d_financial_development_l1",
    "d_public_debt_gdp_l1",
]
QUARTER_CONTROLS = [
    "d_policy_l1",
    "d_inflation_l1",
    "d_log_oil_l1",
    "ln_vix_l1",
    "d_log_gepu_l1",
    "d_fd_l1",
    "d_debt_l1",
]
ANNUAL_CONTROLS = [
    "d_policy",
    "d_inflation",
    "d_log_oil",
    "ln_vix",
    "d_log_gepu",
    "d_fd",
    "d_debt",
]


def t_pvalue(t, df):
    def betacf(a, b, x):
        maxit, eps, fpmin = 300, 3e-16, 1e-300
        qab, qap, qam = a + b, a + 1.0, a - 1.0
        c = 1.0
        d = 1.0 - qab * x / qap
        d = 1.0 / (d if abs(d) > fpmin else fpmin)
        h = d
        for m in range(1, maxit + 1):
            m2 = 2 * m
            aa = m * (b - m) * x / ((qam + m2) * (a + m2))
            d = 1.0 + aa * d
            d = 1.0 / (d if abs(d) > fpmin else fpmin)
            c = 1.0 + aa / c
            c = c if abs(c) > fpmin else fpmin
            h *= d * c
            aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
            d = 1.0 + aa * d
            d = 1.0 / (d if abs(d) > fpmin else fpmin)
            c = 1.0 + aa / c
            c = c if abs(c) > fpmin else fpmin
            h *= d * c
            if abs(d * c - 1.0) < eps:
                break
        return h

    def betai(a, b, x):
        if x <= 0:
            return 0.0
        if x >= 1:
            return 1.0
        lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        bt = math.exp(lb + a * math.log(x) + b * math.log1p(-x))
        if x < (a + 1.0) / (a + b + 2.0):
            return bt * betacf(a, b, x) / a
        return 1.0 - bt * betacf(b, a, 1.0 - x) / b

    return betai(df / 2.0, 0.5, df / (df + t * t))


def stars(p):
    if p < 0.01:
        return "***"
    if p < 0.05:
        return "**"
    if p < 0.10:
        return "*"
    return ""


def fit(frame, ycol, xcols):
    d = frame.dropna(subset=[ycol, *xcols]).reset_index(drop=True)
    if d.empty:
        raise RuntimeError(f"No rows for {ycol}")
    dum = pd.get_dummies(d["country"], prefix="c", drop_first=True, dtype=float)
    x = np.column_stack([np.ones(len(d)), d[xcols].to_numpy(float), dum.to_numpy(float)])
    y = d[ycol].to_numpy(float)
    n, k = x.shape
    xtx_inv = np.linalg.pinv(x.T @ x)
    beta = xtx_inv @ (x.T @ y)
    resid = y - x @ beta
    meat = np.zeros((k, k))
    groups = d["country"].to_numpy()
    for g in pd.unique(groups):
        idx = np.where(groups == g)[0]
        score = x[idx].T @ resid[idx]
        meat += np.outer(score, score)
    gcount = len(pd.unique(groups))
    factor = (gcount / (gcount - 1)) * ((n - 1) / (n - k))
    var = factor * xtx_inv @ meat @ xtx_inv
    se = np.sqrt(np.clip(np.diag(var), 0, None))
    rows = []
    for i, name in enumerate(["const", *xcols, *dum.columns]):
        if name.startswith("c_"):
            continue
        tstat = beta[i] / se[i]
        p = t_pvalue(tstat, gcount - 1)
        rows.append(
            {
                "term": name,
                "coef": float(beta[i]),
                "se": float(se[i]),
                "p": float(p),
                "stars": stars(p),
                "n": n,
                "countries": gcount,
            }
        )
    return pd.DataFrame(rows)


def six(frame, ycol, wgi_of, gpr_col="gpr_z", controls=()):
    blocks = []
    for dim in DIMS:
        wgi = wgi_of(dim)
        work = frame.copy()
        work["wgi"] = work[wgi]
        work["interaction"] = work["wgi"] * work[gpr_col]
        xcols = [gpr_col, "wgi", "interaction", *controls]
        est = fit(work, ycol, xcols)
        est["dimension"] = dim
        est["term"] = est["term"].replace({gpr_col: "gpr", "interaction": "wgi_x_gpr"})
        blocks.append(est)
    return pd.concat(blocks, ignore_index=True)


def load_month():
    cm = pd.read_csv(CLEANED / "country_month.csv", parse_dates=["date"])
    cm = cm.sort_values(["country", "date"]).reset_index(drop=True)
    wgi = pd.read_csv(CLEANED / "wgi.csv")
    cm["wgi_name"] = cm["country"].replace({"Korea": "South Korea", "Turkiye": "Turkey"})
    base = cm[(cm["date"] >= "2000-01-01") & (cm["date"] <= "2023-12-01")]
    stats = base.groupby("country")["gpr"].agg(["mean", "std"])
    cm["gpr_z"] = (cm["gpr"] - cm["country"].map(stats["mean"])) / cm["country"].map(stats["std"])
    wide = (
        wgi.pivot_table(index=["country", "year"], columns="dimension", values="estimate")
        .reset_index()
        .rename(columns={d: f"wgi_{d}" for d in DIMS})
    )
    cm["year"] = cm["date"].dt.year
    cm = cm.merge(
        wide,
        left_on=["wgi_name", "year"],
        right_on=["country", "year"],
        how="left",
        suffixes=("", "_wgi"),
    )
    cm = cm.sort_values(["country", "date"]).reset_index(drop=True)
    cm["q"] = cm["date"].dt.to_period("Q")
    cm["d_log_reer"] = np.log(cm["reer"]).groupby(cm["country"]).diff()
    for col in ["financial_development", "public_debt_gdp"]:
        cm[f"{col}_annual"] = cm.groupby(["country", "year"])[col].transform("first")
        cm[f"d_{col}"] = cm.groupby("country")[f"{col}_annual"].diff()
        cm[f"d_{col}"] = cm.groupby(["country", "year"])[f"d_{col}"].transform("first")
    cm["d_policy_rate"] = cm.groupby("country")["policy_rate"].diff()
    cm["d_inflation"] = cm.groupby("country")["inflation"].diff()
    cm["d_log_oil"] = np.log(cm["oil_price"]).groupby(cm["country"]).diff()
    cm["d_log_gepu"] = np.log(cm["gepu"]).groupby(cm["country"]).diff()
    cm["ln_vix"] = np.log(cm["vix"])
    lagged = [f"wgi_{d}" for d in DIMS] + [
        "d_financial_development",
        "d_public_debt_gdp",
        "d_policy_rate",
        "d_inflation",
        "d_log_oil",
        "d_log_gepu",
        "ln_vix",
    ]
    for col in lagged:
        cm[f"{col}_l1"] = cm.groupby("country")[col].shift(1)
    return cm


def monthly_sample(cm):
    window = cm[(cm["date"] >= "2002-02-01") & (cm["date"] <= "2022-01-01")].copy()
    return window[window["group"] == "Emerging"].copy()


def quarter_panel(cm):
    pieces = []
    sum_cols = {
        "d_log_reer": "d_log_reer",
        "d_policy_rate": "d_policy",
        "d_inflation": "d_inflation",
        "d_log_oil": "d_log_oil",
        "d_log_gepu": "d_log_gepu",
    }
    mean_cols = {
        "gpr_z": "gpr_z",
        "ln_vix": "ln_vix",
        "capital_flow_volatility": "vol",
        "portfolio_inflow": "inflow",
    }
    for (country, group, quarter), part in cm.groupby(["country", "group", "q"], sort=False):
        row = {"country": country, "group": group, "q": quarter, "n": len(part)}
        for src, dest in sum_cols.items():
            row[dest] = part[src].sum(min_count=3)
        for src, dest in mean_cols.items():
            row[dest] = part[src].mean() if part[src].notna().sum() == 3 else np.nan
        for dim in DIMS:
            row[f"wgi_{dim}"] = part[f"wgi_{dim}"].iloc[0]
        row["d_fd"] = part["d_financial_development"].iloc[0]
        row["d_debt"] = part["d_public_debt_gdp"].iloc[0]
        pieces.append(row)
    out = pd.DataFrame(pieces).sort_values(["country", "q"]).reset_index(drop=True)
    lag_cols = [
        "d_log_reer",
        "d_policy",
        "d_inflation",
        "d_log_oil",
        "d_log_gepu",
        "ln_vix",
        "d_fd",
        "d_debt",
        "vol",
        *[f"wgi_{d}" for d in DIMS],
    ]
    out["q_prev"] = out.groupby("country")["q"].shift(1)
    out["q_next"] = out.groupby("country")["q"].shift(-1)
    contiguous_lag = out["q_prev"].notna() & (out["q"] == out["q_prev"] + 1)
    contiguous_lead = out["q_next"].notna() & (out["q_next"] == out["q"] + 1)
    for col in lag_cols:
        lagged = out.groupby("country")[col].shift(1)
        out[f"{col}_l1"] = lagged.where(contiguous_lag)
    out["d_log_reer_lead"] = out.groupby("country")["d_log_reer"].shift(-1).where(contiguous_lead)
    return out


def quarter_window(qpanel):
    keep = qpanel[
        (qpanel["group"] == "Emerging")
        & (qpanel["q"] >= pd.Period("2002Q2", freq="Q"))
        & (qpanel["q"] <= pd.Period("2022Q1", freq="Q"))
    ].copy()
    return keep


def annual_from_month(cm):
    cm = cm.copy()
    cm["ln_reer"] = np.log(cm["reer"])
    cm["ln_oil"] = np.log(cm["oil_price"])
    cm["ln_gepu"] = np.log(cm["gepu"])
    rows = []
    for (country, group, year), part in cm.groupby(["country", "group", "year"], sort=False):
        row = {
            "country": country,
            "group": group,
            "year": int(year),
            "n": len(part),
            "n_reer": part["reer"].notna().sum(),
            "n_policy": part["policy_rate"].notna().sum(),
            "n_inflation": part["inflation"].notna().sum(),
            "n_inflow": part["portfolio_inflow"].notna().sum(),
            "n_vol": part["capital_flow_volatility"].notna().sum(),
            "ln_reer": part["ln_reer"].mean(),
            "gpr_z": part["gpr_z"].mean(),
            "gpr": part["gpr"].mean(),
            "policy": part["policy_rate"].mean(),
            "inflation": part["inflation"].mean(),
            "ln_oil": part["ln_oil"].mean(),
            "ln_vix": np.log(part["vix"]).mean(),
            "vix_level": part["vix"].mean(),
            "ln_gepu": part["ln_gepu"].mean(),
            "fd": part["financial_development"].iloc[0],
            "debt": part["public_debt_gdp"].iloc[0],
            "inflow": part["portfolio_inflow"].mean() if part["portfolio_inflow"].notna().sum() == 12 else np.nan,
            "vol": part["capital_flow_volatility"].mean() if part["capital_flow_volatility"].notna().sum() == 12 else np.nan,
            "d_policy_m": part["d_policy_rate"].mean(),
            "d_inflation_m": part["d_inflation"].mean(),
            "d_log_oil_m": part["d_log_oil"].mean(),
            "d_log_gepu_m": part["d_log_gepu"].mean(),
            "d_fd_m": part["d_financial_development"].iloc[0],
            "d_debt_m": part["d_public_debt_gdp"].iloc[0],
        }
        for dim in DIMS:
            row[f"wgi_{dim}"] = part[f"wgi_{dim}"].iloc[0]
        rows.append(row)
    out = pd.DataFrame(rows).sort_values(["country", "year"]).reset_index(drop=True)
    out["year_prev"] = out.groupby("country")["year"].shift(1)
    ok = out["year_prev"].notna() & (out["year"] == out["year_prev"] + 1)
    for src, dest in [
        ("ln_reer", "d_ln_reer"),
        ("policy", "d_policy"),
        ("inflation", "d_inflation"),
        ("ln_oil", "d_log_oil"),
        ("ln_gepu", "d_log_gepu"),
        ("fd", "d_fd"),
        ("debt", "d_debt"),
        ("gpr_z", "gpr_z_l1"),
        ("d_policy_m", "d_policy_m_l1"),
        ("d_inflation_m", "d_inflation_m_l1"),
        ("d_log_oil_m", "d_log_oil_m_l1"),
        ("d_log_gepu_m", "d_log_gepu_m_l1"),
        ("d_fd_m", "d_fd_m_l1"),
        ("d_debt_m", "d_debt_m_l1"),
        ("vix_level", "vix_l1"),
    ]:
        out[dest] = out.groupby("country")[src].shift(1).where(ok)
        if dest.startswith("d_") and src in {"ln_reer", "policy", "inflation", "ln_oil", "ln_gepu", "fd", "debt"}:
            out[dest] = out[src] - out[dest]
    out["ln_vix_l1_level"] = np.log(out["vix_l1"])
    out["debt_pct"] = 100.0 * out["d_debt"] / out.groupby("country")["debt"].shift(1).where(ok)
    return out


def previous_year_complete(sample, universe):
    """Keep a country-year only when this year and the previous year both have twelve REER and policy-rate months."""
    earlier = universe.set_index(["country", "year"])
    keep = []
    for row in sample.itertuples(index=False):
        if row.n_reer != 12 or row.n_policy != 12:
            keep.append(False)
            continue
        key = (row.country, int(row.year) - 1)
        if key not in earlier.index:
            keep.append(False)
            continue
        prev = earlier.loc[key]
        keep.append(bool(prev.n_reer == 12 and prev.n_policy == 12))
    out = sample.copy()
    out["prev_complete"] = keep
    return out[out["prev_complete"]].copy()


def tag(est, table):
    est = est.copy()
    est.insert(0, "table", table)
    return est


def table_correlations(cm):
    """Table 4. Country GPR–REER correlations, then their correlation with average WGI."""
    emerging = [
        "Brazil", "Chile", "China", "Colombia", "Hungary", "India", "Indonesia",
        "Malaysia", "Mexico", "Philippines", "Poland", "South Africa", "Thailand",
        "Turkiye", "Ukraine",
    ]
    wgi = pd.read_csv(CLEANED / "wgi.csv")
    wgi["name"] = wgi["country"].replace({"Turkey": "Turkiye", "South Korea": "Korea"})
    wgi = wgi[wgi["year"].isin([2000, *range(2002, 2024)])]
    averages = (
        wgi[wgi["name"].isin(emerging)]
        .groupby(["name", "dimension"])["estimate"]
        .mean()
        .unstack("dimension")
    )

    def country_corr(frame, x, y):
        rows = []
        for country, part in frame.groupby("country"):
            use = part.dropna(subset=[x, y])
            rows.append({"country": country, "correlation": use[x].corr(use[y]), "n": len(use)})
        return pd.DataFrame(rows).set_index("country")

    month = cm[(cm["date"] >= "2000-02-01") & (cm["date"] <= "2023-12-01") & (cm["country"].isin(emerging))]
    q = quarter_panel(cm)
    q = q[(q["country"].isin(emerging)) & (q["q"] >= pd.Period("2000Q1")) & (q["q"] <= pd.Period("2023Q4"))]
    # 2000Q1 has no same-quarter REER change, so it stays only in the lead comparison.
    lead = q.dropna(subset=["gpr_z", "d_log_reer_lead"])
    same = q.dropna(subset=["gpr_z", "d_log_reer"])
    year = annual_from_month(cm)
    year = year[(year["country"].isin(emerging)) & (year["year"].between(2001, 2023)) & (year["n_reer"] == 12)]
    year["d_log_reer_sum"] = np.nan
    # Sum of monthly log changes, requiring twelve months, matches the correlation note.
    sums = []
    sub = cm[(cm["country"].isin(emerging)) & (cm["year"].between(2001, 2023))]
    for (country, year_id), part in sub.groupby(["country", "year"]):
        sums.append(
            {
                "country": country,
                "year": int(year_id),
                "gpr_z": part["gpr_z"].mean() if part["gpr_z"].notna().sum() == 12 else np.nan,
                "d_log_reer_sum": part["d_log_reer"].sum(min_count=12),
            }
        )
    annual_xy = pd.DataFrame(sums)

    blocks = {
        "quarterly_lag0": country_corr(same, "gpr_z", "d_log_reer"),
        "quarterly_lag1": country_corr(lead, "gpr_z", "d_log_reer_lead"),
        "annual": country_corr(annual_xy, "gpr_z", "d_log_reer_sum"),
    }
    records = []
    for timing, cors in blocks.items():
        for dim in DIMS:
            paired = cors.join(averages[dim].rename("wgi"), how="inner").dropna()
            records.append(
                {
                    "table": "table4",
                    "timing": timing,
                    "dimension": dim,
                    "correlation": float(paired["correlation"].corr(paired["wgi"])),
                    "countries": int(len(paired)),
                }
            )
    detail = []
    for timing, cors in blocks.items():
        for country, row in cors.iterrows():
            detail.append({"timing": timing, "country": country, **row.to_dict()})
    return pd.DataFrame(records), pd.DataFrame(detail)


def inflow_correlations(cm):
    """Table 11. Annual GPR–inflow correlation against average WGI, 14 emerging economies."""
    countries = sorted(
        c for c in cm.loc[cm["group"] == "Emerging", "country"].unique() if c != "Ukraine"
    )
    wgi = pd.read_csv(CLEANED / "wgi.csv")
    wgi["name"] = wgi["country"].replace({"Turkey": "Turkiye"})
    wgi = wgi[wgi["year"].isin([2000, *range(2002, 2024)])]
    averages = (
        wgi[wgi["name"].isin(countries)]
        .groupby(["name", "dimension"])["estimate"]
        .mean()
        .unstack("dimension")
    )
    rows = []
    sub = cm[(cm["country"].isin(countries)) & (cm["year"].between(2002, 2021))]
    for (country, year), part in sub.groupby(["country", "year"]):
        rows.append(
            {
                "country": country,
                "year": int(year),
                "gpr_z": part["gpr_z"].mean() if len(part) == 12 else np.nan,
                "inflow": part["portfolio_inflow"].sum(min_count=12),
            }
        )
    panel = pd.DataFrame(rows)
    country_r = []
    for country, part in panel.groupby("country"):
        use = part.dropna()
        country_r.append({"country": country, "correlation": use["gpr_z"].corr(use["inflow"]), "n": len(use)})
    country_r = pd.DataFrame(country_r).set_index("country")
    out = []
    for dim in DIMS:
        paired = country_r.join(averages[dim].rename("wgi")).dropna()
        out.append(
            {
                "table": "table11",
                "dimension": dim,
                "correlation": float(paired["correlation"].corr(paired["wgi"])),
                "countries": int(len(paired)),
            }
        )
    return pd.DataFrame(out), country_r.reset_index()


def capital_flow_quarterly():
    """Table 9. Quarterly dollar flows from the cleaned primitive tables."""

    def read_country_order():
        with open(CLEANED / "country.csv", encoding="utf-8-sig", newline="") as handle:
            return [row[0].strip() for row in csv.reader(handle) if row and row[0].strip() and row[0] != "country"]

    def flows():
        out = {}
        with open(CLEANED / "capital_flow.csv", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                value = (row.get("usd_millions") or "").strip()
                if value:
                    out.setdefault(row["country"].strip(), {})[row["year_quarter"].strip()] = float(value)
        return out

    def gpr():
        out = {}
        with open(CLEANED / "gpr_country.csv", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                value = (row.get("value") or "").strip()
                if value:
                    out.setdefault(row["country"].strip(), {})[row["year_month"].strip()] = float(value)
        return out

    def monthly(path, value_col):
        out = {}
        with open(CLEANED / path, encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                value = (row.get(value_col) or "").strip()
                if value:
                    out.setdefault(row["country"].strip(), {})[row["year_month"].strip()] = float(value)
        return out

    def global_month(path, value_col):
        out = {}
        with open(CLEANED / path, encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                value = (row.get(value_col) or "").strip()
                if value:
                    out[row["year_month"].strip()] = float(value)
        return out

    def annual(path, year_col, value_col, frequency=None):
        out = {}
        with open(CLEANED / path, encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                if frequency and row.get("frequency", "").strip() != frequency:
                    continue
                year = (row.get(year_col) or "").strip()
                value = (row.get(value_col) or "").strip()
                if year and value:
                    out.setdefault(row["country"].strip(), {})[int(year)] = float(value)
        return out

    def wgi_dim(dimension):
        out = {}
        with open(CLEANED / "wgi.csv", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["dimension"].strip().lower() != dimension:
                    continue
                value = (row.get("estimate") or "").strip()
                if value:
                    out.setdefault(row["country"].strip(), {})[int(row["year"])] = float(value)
        return out

    def months(year, quarter):
        start = (quarter - 1) * 3 + 1
        return [f"{year:04d}-{month:02d}" for month in range(start, start + 3)]

    def mean_of(series, keys, transform=None):
        values = []
        for key in keys:
            value = series.get(key) if isinstance(series, dict) else None
            if value is None:
                return None
            if transform is not None:
                if value <= 0:
                    return None
                value = math.log(value)
            values.append(value)
        return float(np.mean(values))

    countries = read_country_order()
    shared = {
        "flows": flows(),
        "gpr": gpr(),
        "policy": monthly("policy_rate.csv", "value"),
        "inflation": monthly("inflation.csv", "value"),
        "oil": global_month("oil_price.csv", "wti_spot"),
        "vix": global_month("vix.csv", "value"),
        "gepu": global_month("gepu_current.csv", "value"),
        "fd": annual("financial_development.csv", "year", "fd_fdi_ovrl"),
        "debt": annual("debt_gdp.csv", "period", "debt_gdp_pct", "Annual"),
    }
    controls = [
        "policy_rate_l1", "inflation_l1", "log_oil_l1", "log_vix_l1",
        "log_gepu_l1", "financial_development_l1", "debt_gdp_l1",
    ]
    blocks = []
    for dim in DIMS:
        wgi = wgi_dim(dim)
        rows = []
        for country in countries:
            for label, flow in sorted(shared["flows"].get(country, {}).items()):
                if not ("2000-Q1" <= label <= "2023-Q4"):
                    continue
                year, quarter = (int(label[:4]), int(label[-1]))
                lag_year, lag_quarter = (year - 1, 4) if quarter == 1 else (year, quarter - 1)
                lag_months = months(lag_year, lag_quarter)
                record = {
                    "country": country,
                    "flow": flow,
                    "gpr": mean_of(shared["gpr"].get(country, {}), months(year, quarter)),
                    "wgi_raw": wgi.get(country, {}).get(lag_year),
                    "policy_rate_l1": mean_of(shared["policy"].get(country, {}), lag_months),
                    "inflation_l1": mean_of(shared["inflation"].get(country, {}), lag_months),
                    "log_oil_l1": mean_of(shared["oil"], lag_months, math.log),
                    "log_vix_l1": mean_of(shared["vix"], lag_months, math.log),
                    "log_gepu_l1": mean_of(shared["gepu"], lag_months, math.log),
                    "financial_development_l1": shared["fd"].get(country, {}).get(lag_year),
                    "debt_gdp_l1": shared["debt"].get(country, {}).get(lag_year),
                }
                if any(record[name] is None for name in ["flow", "gpr", "wgi_raw", *controls]):
                    continue
                rows.append(record)
        frame = pd.DataFrame(rows)
        moments = frame.groupby("country")["gpr"].agg(["mean", "std"])
        counts = frame.groupby("country")["gpr"].transform("size")
        sd = frame["country"].map(moments["std"])
        frame["gpr"] = (frame["gpr"] - frame["country"].map(moments["mean"])) / sd
        frame.loc[counts == 1, "gpr"] = 0.0
        center = float(frame["wgi_raw"].mean())
        frame["wgi"] = frame["wgi_raw"] - center
        frame["interaction"] = frame["wgi"] * frame["gpr"]
        est = fit(frame, "flow", ["gpr", "wgi", "interaction", *controls])
        est["term"] = est["term"].replace({"interaction": "wgi_x_gpr"})
        est["dimension"] = dim
        blocks.append(est)
    return tag(pd.concat(blocks, ignore_index=True), "table9")


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    cm = load_month()
    emerging_m = monthly_sample(cm)
    results = []

    reer_m = six(emerging_m, "d_log_reer", lambda d: f"wgi_{d}_l1", controls=MONTHLY_X)
    results.append(tag(reer_m, "table5"))

    q = quarter_window(quarter_panel(cm))
    reer_q = six(q, "d_log_reer_lead", lambda d: f"wgi_{d}_l1", controls=QUARTER_CONTROLS)
    results.append(tag(reer_q, "table6"))

    annual = annual_from_month(cm)
    annual_em = annual[(annual["group"] == "Emerging") & (annual["year"].between(2002, 2021))].copy()
    annual_em = previous_year_complete(annual_em, annual)
    reer_a = six(annual_em, "d_ln_reer", lambda d: f"wgi_{d}", controls=ANNUAL_CONTROLS)
    results.append(tag(reer_a, "table7"))

    debt = annual[(annual["group"] == "Emerging") & (annual["year"].between(2002, 2021))].copy()
    debt_est = six(debt, "debt_pct", lambda d: f"wgi_{d}", controls=())
    results.append(tag(debt_est, "table8"))

    results.append(capital_flow_quarterly())

    inflow = annual_em[annual_em["n_inflow"] == 12].copy()
    inflow_est = six(inflow, "inflow", lambda d: f"wgi_{d}", controls=ANNUAL_CONTROLS)
    results.append(tag(inflow_est, "table10"))

    vol_m = six(emerging_m, "capital_flow_volatility", lambda d: f"wgi_{d}_l1", controls=MONTHLY_X)
    results.append(tag(vol_m, "table12"))

    vol_q = six(q, "vol", lambda d: f"wgi_{d}_l1", controls=QUARTER_CONTROLS)
    results.append(tag(vol_q, "table13"))

    vol_controls = ["d_policy_m_l1", "d_inflation_m_l1", "d_log_oil_m_l1", "ln_vix_l1_level", "d_log_gepu_m_l1", "d_fd_m_l1", "d_debt_m_l1"]
    vol_a = annual[(annual["group"] == "Emerging") & (annual["year"].between(2002, 2021)) & (annual["n_vol"] == 12)].copy()
    vol_est = six(vol_a, "vol", lambda d: f"wgi_{d}", gpr_col="gpr_z", controls=vol_controls)
    results.append(tag(vol_est, "table14"))

    estimates = pd.concat(results, ignore_index=True)
    estimates.to_csv(OUT / "estimates.csv", index=False)

    corr, corr_detail = table_correlations(cm)
    corr.to_csv(OUT / "table4_wgi_correlations.csv", index=False)
    corr_detail.to_csv(OUT / "table4_country_correlations.csv", index=False)
    inflow_corr, inflow_country = inflow_correlations(cm)
    inflow_corr.to_csv(OUT / "table11_wgi_correlations.csv", index=False)
    inflow_country.to_csv(OUT / "table11_country_correlations.csv", index=False)

    alignment = compare(estimates, corr, inflow_corr)
    alignment.to_csv(OUT / "alignment.csv", index=False)
    failed = alignment.loc[~alignment["match"]]
    print(alignment.groupby("table")["match"].agg(["sum", "count"]).rename(columns={"sum": "matched", "count": "checked"}))
    print(f"\nchecked {len(alignment)} published cells, {len(failed)} differ")
    if len(failed):
        print(failed.to_string(index=False))
    else:
        print("Every checked cell matches the paper.")
    return alignment


# Published cells. Coefficients are the unrounded values behind the PDF tables.
# Correlations are the three-decimal figures printed in Tables 4 and 11.
PUBLISHED = []


def add_reg(table, dim, term, coef, se=None, p=None):
    PUBLISHED.append({"table": table, "dimension": dim, "term": term, "kind": "coef", "published": coef})
    if se is not None:
        PUBLISHED.append({"table": table, "dimension": dim, "term": term, "kind": "se", "published": se})
    if p is not None:
        PUBLISHED.append({"table": table, "dimension": dim, "term": term, "kind": "p", "published": p})


def load_targets():
    if PUBLISHED:
        return
    # Table 5, emerging monthly REER. Source-of-truth values that the PDF rounds.
    t5 = {
        "va": (-0.000105, 0.000214, 0.001961, 0.002548, -0.000641, 0.000313),
        "pv": (-0.000346, 0.000281, 0.000186, 0.001551, -0.000362, 0.000386),
        "ge": (-0.000088, 0.000291, 0.003344, 0.001439, -0.000229, 0.000516),
        "rq": (-0.000164, 0.000408, 0.004071, 0.002062, -0.000046, 0.000604),
        "rl": (-0.000193, 0.000263, 0.001419, 0.003128, -0.000324, 0.000374),
        "cc": (-0.000204, 0.000233, 0.000415, 0.002079, -0.000362, 0.000440),
    }
    for dim, (g, gs, w, ws, i, ise) in t5.items():
        add_reg("table5", dim, "gpr", g, gs)
        add_reg("table5", dim, "wgi", w, ws)
        add_reg("table5", dim, "wgi_x_gpr", i, ise)
    # Table 5 also prints the control block. Voice-and-accountability column.
    for term, coef, se in [
        ("d_policy_rate_l1", 0.001392, 0.000415),
        ("d_inflation_l1", 0.001777, 0.001253),
        ("d_log_oil_l1", 0.017703, 0.007355),
        ("ln_vix_l1", 0.002936, 0.001779),
        ("d_log_gepu_l1", 0.002953, 0.001901),
        ("d_financial_development_l1", 0.039451, 0.025691),
        ("d_public_debt_gdp_l1", -0.000774, 0.000134),
    ]:
        add_reg("table5", "va", term, coef, se)

    t6 = {
        "va": (-0.002187, 0.002234, 0.004255, 0.006305, -0.000436, 0.002690),
        "pv": (-0.002110, 0.001859, 0.000502, 0.005466, 0.000767, 0.002995),
        "ge": (-0.001984, 0.003087, -0.000133, 0.006471, -0.001024, 0.004213),
        "rq": (-0.002203, 0.002806, 0.006670, 0.005887, -0.000228, 0.003095),
        "rl": (-0.002286, 0.002110, 0.003794, 0.008297, -0.001588, 0.003361),
        "cc": (-0.002316, 0.002141, 0.001338, 0.005077, -0.000800, 0.002764),
    }
    for dim, vals in t6.items():
        add_reg("table6", dim, "gpr", vals[0], vals[1])
        add_reg("table6", dim, "wgi", vals[2], vals[3])
        add_reg("table6", dim, "wgi_x_gpr", vals[4], vals[5])

    t7 = {
        "va": (-0.014448, 0.006108, 0.028816, 0.018889, 0.004611, 0.005699),
        "pv": (-0.015417, 0.006285, 0.005083, 0.013886, 0.000715, 0.006387),
        "ge": (-0.015169, 0.005194, 0.020594, 0.013411, -0.002368, 0.007443),
        "rq": (-0.015632, 0.005447, 0.040749, 0.019382, -0.002189, 0.005651),
        "rl": (-0.014760, 0.005135, 0.029233, 0.022479, 0.003578, 0.007775),
        "cc": (-0.016072, 0.004732, 0.031395, 0.017337, 0.006505, 0.006265),
    }
    for dim, vals in t7.items():
        add_reg("table7", dim, "gpr", vals[0], vals[1])
        add_reg("table7", dim, "wgi", vals[2], vals[3])
        add_reg("table7", dim, "wgi_x_gpr", vals[4], vals[5])

    t8 = {
        "va": (-2.5231, 0.206, -2.2838, 0.683, -5.1592, 0.025),
        "pv": (-6.1566, 0.000, 1.5275, 0.605, -5.9701, 0.003),
        "ge": (0.0107, 0.996, 10.5196, 0.018, -10.0958, 0.011),
        "rq": (-0.7815, 0.755, -5.3002, 0.461, -6.9492, 0.060),
        "rl": (-3.7721, 0.011, -5.9823, 0.419, -6.1564, 0.046),
        "cc": (-3.1792, 0.030, 1.2289, 0.826, -4.9981, 0.178),
    }
    for dim, (g, gp, w, wp, i, ip) in t8.items():
        add_reg("table8", dim, "gpr", g, p=gp)
        add_reg("table8", dim, "wgi", w, p=wp)
        add_reg("table8", dim, "wgi_x_gpr", i, p=ip)

    t9 = {
        "va": (276.2182492, 0.2055872119, -4604.586959, 0.03525707745, 30.00779366, 0.9262643362),
        "pv": (271.5675733, 0.1987376189, -949.9877142, 0.4364666836, -245.8045497, 0.3450277803),
        "ge": (216.5213318, 0.3170581626, -4469.469617, 0.04428022058, 3.710850938, 0.991096184),
        "rq": (278.2089804, 0.2235565645, -2839.09492, 0.1135650476, -176.8924652, 0.576868375),
        "rl": (301.4685511, 0.1744552005, -3831.841393, 0.1581828359, -185.5328575, 0.4392452269),
        "cc": (270.78665, 0.2433856609, -4202.394296, 0.02128978573, -114.1313093, 0.6096538578),
    }
    for dim, vals in t9.items():
        add_reg("table9", dim, "gpr", vals[0], p=vals[1])
        add_reg("table9", dim, "wgi", vals[2], p=vals[3])
        add_reg("table9", dim, "wgi_x_gpr", vals[4], p=vals[5])

    t10 = {
        "va": (0.619, 0.523, 0.935, 0.875, -2.43, 1.27),
        "pv": (0.397, 0.854, 1.23, 0.856, -0.152, 0.376),
        "ge": (0.133, 0.455, 1.92, 1.12, 0.691, 1.11),
        "rq": (0.695, 1.02, 1.73, 1.03, -0.916, 0.981),
        "rl": (0.462, 0.692, 2.60, 1.41, -1.17, 1.01),
        "cc": (0.432, 0.720, 2.54, 1.39, 0.0632, 0.431),
    }
    for dim, vals in t10.items():
        add_reg("table10", dim, "gpr", vals[0], vals[1])
        add_reg("table10", dim, "wgi", vals[2], vals[3])
        add_reg("table10", dim, "wgi_x_gpr", vals[4], vals[5])

    t12 = {
        "va": (0.0686, 0.0955, 0.485, -0.6529, 0.4567, 0.176, -0.2686, 0.2360, 0.276),
        "pv": (0.0713, 0.0716, 0.338, -0.2734, 0.5352, 0.618, 0.0653, 0.0639, 0.325),
        "ge": (0.0045, 0.0990, 0.964, 1.2381, 0.5921, 0.057, 0.1162, 0.1334, 0.400),
        "rq": (0.0819, 0.1445, 0.581, -0.1969, 0.5819, 0.740, -0.0750, 0.1607, 0.648),
        "rl": (0.0522, 0.0842, 0.546, 0.0097, 0.3403, 0.978, -0.1265, 0.1482, 0.409),
        "cc": (0.0521, 0.0805, 0.529, 0.2152, 0.8864, 0.812, 0.0186, 0.0853, 0.831),
    }
    for table, source in [("table12", t12)]:
        for dim, v in source.items():
            add_reg(table, dim, "gpr", v[0], v[1], v[2])
            add_reg(table, dim, "wgi", v[3], v[4], v[5])
            add_reg(table, dim, "wgi_x_gpr", v[6], v[7], v[8])
    t13 = {
        "va": (0.1613, 0.1524, 0.309, -0.5714, 0.5015, 0.275, -0.7799, 0.4694, 0.121),
        "pv": (0.1888, 0.1899, 0.338, -0.2127, 0.5530, 0.707, 0.0918, 0.1475, 0.544),
        "ge": (0.0236, 0.1637, 0.888, 1.2736, 0.5564, 0.039, 0.3731, 0.3289, 0.277),
        "rq": (0.2810, 0.3216, 0.398, -0.1361, 0.5750, 0.817, -0.3489, 0.4524, 0.454),
        "rl": (0.1585, 0.1732, 0.377, 0.2132, 0.4465, 0.641, -0.4016, 0.4727, 0.411),
        "cc": (0.1698, 0.1921, 0.393, 0.3335, 0.9207, 0.723, 0.0740, 0.2326, 0.755),
    }
    t14 = {
        "va": (-0.2299, 0.1514, 0.153, -0.9619, 0.6467, 0.161, -0.6392, 0.3727, 0.110),
        "pv": (-0.0765, 0.1471, 0.612, -0.4699, 0.5161, 0.379, 0.2339, 0.2275, 0.323),
        "ge": (-0.3343, 0.1277, 0.021, 1.3133, 0.4809, 0.017, 0.5731, 0.3782, 0.154),
        "rq": (-0.2074, 0.2588, 0.437, -0.3366, 0.6021, 0.586, 0.1209, 0.4490, 0.792),
        "rl": (-0.2382, 0.1663, 0.176, -0.4261, 0.5289, 0.435, -0.2483, 0.4178, 0.563),
        "cc": (-0.1328, 0.1593, 0.420, 0.1094, 0.7808, 0.891, 0.3127, 0.3692, 0.412),
    }
    for table, source in [("table13", t13), ("table14", t14)]:
        for dim, v in source.items():
            add_reg(table, dim, "gpr", v[0], v[1], v[2])
            add_reg(table, dim, "wgi", v[3], v[4], v[5])
            add_reg(table, dim, "wgi_x_gpr", v[6], v[7], v[8])

    for dim, q0, q1, ann in [
        ("va", 0.109, 0.434, 0.484),
        ("pv", 0.061, 0.252, 0.407),
        ("ge", -0.006, 0.082, 0.260),
        ("rq", 0.006, 0.220, 0.360),
        ("rl", 0.051, 0.216, 0.381),
        ("cc", 0.027, 0.168, 0.331),
    ]:
        for timing, value in [("quarterly_lag0", q0), ("quarterly_lag1", q1), ("annual", ann)]:
            PUBLISHED.append(
                {"table": "table4", "dimension": dim, "term": timing, "kind": "correlation", "published": value}
            )
    for dim, value in [("va", -0.633), ("pv", -0.321), ("ge", -0.401), ("rq", -0.546), ("rl", -0.478), ("cc", -0.416)]:
        PUBLISHED.append(
            {"table": "table11", "dimension": dim, "term": "correlation", "kind": "correlation", "published": value}
        )


def compare(estimates, corr, inflow_corr):
    load_targets()
    rows = []
    for target in PUBLISHED:
        table, dim, term, kind = target["table"], target["dimension"], target["term"], target["kind"]
        published = target["published"]
        if table == "table4":
            hit = corr[(corr["dimension"] == dim) & (corr["timing"] == term)]
            estimate = float(hit["correlation"].iloc[0]) if len(hit) else np.nan
        elif table == "table11":
            hit = inflow_corr[inflow_corr["dimension"] == dim]
            estimate = float(hit["correlation"].iloc[0]) if len(hit) else np.nan
        else:
            hit = estimates[(estimates["table"] == table) & (estimates["dimension"] == dim) & (estimates["term"] == term)]
            column = {"coef": "coef", "se": "se", "p": "p"}[kind]
            estimate = float(hit[column].iloc[0]) if len(hit) else np.nan
        if kind == "correlation":
            ok = abs(estimate - published) < 0.0006
        elif kind == "p":
            ok = abs(estimate - published) < 0.0015
        elif abs(published) >= 50:
            ok = abs(estimate - published) < 0.05
        elif abs(published) >= 1:
            ok = abs(estimate - published) < 0.006
        else:
            ok = abs(estimate - published) < 5e-4
        rows.append({**target, "estimate": estimate, "difference": estimate - published, "match": bool(ok)})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    run()
