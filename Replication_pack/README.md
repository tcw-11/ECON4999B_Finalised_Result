# Replication pack

Replication of the tables in *Can Institutions Buffer for Emerging Market Exchange Rates*. The cleaned inputs are fixed. `scripts/replicate.py` rebuilds every reported coefficient, standard error, and correlation, and checks them against the paper.

## Run

From this folder, with pandas and numpy available (the repository environment already has both):

```bash
python scripts/replicate.py
```

The script writes `output/estimates.csv`, the correlation tables, and `output/alignment.csv`. A cell matches when the recomputed value agrees with the figure printed in the paper, within the paper's rounding.

## What is replicated

| Paper table | Outcome | Sample the script recovers |
| --- | --- | --- |
| 4 | Cross-country correlation of the GPR–REER correlation with average WGI | 15 emerging economies; quarterly lag 0, quarterly lag 1, and annual |
| 5 | Monthly change in log REER | 3,315 country-months, 14 economies, Feb 2002–Jan 2022 |
| 6 | Next-quarter change in log REER | 1,104 country-quarters, 14 economies, 2002Q2–2022Q1 |
| 7 | Annual change in mean log REER | 273 country-years, 14 economies, 2002–2021 |
| 8 | Annual percentage change in debt/GDP | 300 country-years, 15 economies, 2002–2021 |
| 9 | Quarterly capital flow, million USD | 926 country-quarters, 16 economies, 2000Q2–2023Q4 |
| 10 | Annual mean capital inflow | 212 country-years, 14 economies, 2002–2021 |
| 11 | Cross-country correlation of the annual GPR–inflow correlation with average WGI | 14 emerging economies |
| 12 | Monthly capital-inflow volatility | 2,567 country-months, 14 economies |
| 13 | Quarterly capital-inflow volatility | 859 country-quarters, 14 economies |
| 14 | Annual capital-inflow volatility | 204 country-years, 14 economies |

Every checked coefficient, standard error, p-value, and correlation in those tables matches the paper.

## Layout

```text
Replication_pack/
|-- README.md
|-- config/spec.json          sample windows and the variance formula
|-- cleaned/                  inputs, not rewritten by the script
|-- scripts/replicate.py      one estimator for every regression
`-- output/                   regenerated tables and the comparison
```

`cleaned/country_month.csv` is the monthly panel. `cleaned/wgi.csv` supplies the six governance scores. Table 9 uses the quarterly dollar flows and the other primitive files in `cleaned/`, because that regression is estimated on a different set of 16 economies.

## Estimator

Ordinary least squares with country fixed effects. Standard errors are clustered by country and multiplied by `G/(G-1) * (N-1)/(N-k)`. p-values are two-sided t statistics with `G - 1` degrees of freedom. GPR in the monthly panel is standardized within country over January 2000–December 2023, using the sample standard deviation. Each governance dimension is a separate regression.
