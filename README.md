# Institutional Quality, Geopolitical Risk, and Exchange Rates

ECON 4999B group project. Hong Kong University of Science and Technology.

**Question.** Does institutional quality cushion the bilateral dollar exchange rate of developing countries when geopolitical risk rises after the 1990s?

**Status.** Working research repository. The locked environment, the codebook, both Quarto render targets, and four of the five estimation scripts run on this machine. The cleaning stage now rebuilds and verifies five primitive tables from `input/` and records why each of the other sixteen is not yet rebuilt.

The proposal this repository implements is `master_presentation.qmd`, which renders to the deck. The layout and workflow follow ECON 4999B Lectures 1–5 and the course example [MacroResearchAI/qmd_example](https://github.com/MacroResearchAI/qmd_example). Equations live in [`docs/spec/empirical_strategy.md`](docs/spec/empirical_strategy.md). Parameter choices live in [`config/analysis.json`](config/analysis.json). Where each number in the deck comes from is [`docs/provenance/RESULT_PROVENANCE.md`](docs/provenance/RESULT_PROVENANCE.md).

## What runs, and what does not

| Command | State |
| --- | --- |
| `uv sync --locked` | Works. 128 packages. |
| `uv run --extra dev pytest` | Works. 8 contract tests. |
| `bash build.sh html` / `pdf` | Works. Renders the paper and the codebook from `cleaned/`. |
| `bash build.sh slides` | Works. Renders the deck from `master_presentation.qmd`; needs three figures in `output/figures/`. |
| `uv run python scripts/report/run_model1_emerging_monthly.py` | Works. Writes `output/model1_monthly_emerging_results.csv`. |
| `scripts/report/run_capital_flow_wgi.py` | Works. |
| `scripts/report/run_capital_flow_volatility_wgi.py` | Works. Needs `econ4999b_literature_review/replication/output/panel.csv`. |
| `scripts/report/run_model2_quarterly.py` | Works. Needs `cleaned/data_for_quarter_model.csv`. |
| `scripts/report/run_equation2_equation3_two_stage.py` | **Does not run.** Needs `cleaned/exports_three_category.csv`, which exists on no branch of the source repository. |
| `bash build.sh data` | Partial. Rebuilds and verifies 5 primitives, then stops at the still-stubbed `estimate_model.py`. |


## Argument the project will test

Developing economies have less room to absorb an external shock. A geopolitical shock can cut spending and investment, shift the IS curve down, lower the domestic real interest rate, and push capital toward foreign assets. The bilateral currency then depreciates.

The project asks whether that capital-flow response, and through it the exchange-rate response, is smaller where institutions are stronger.

The regressions below estimate the capital-flow step first. The exchange-rate step is the stated follow-up. Its equation is not in the proposal yet, so it is an open decision in `config/analysis.json` rather than an invented second stage.

## What is already fixed

| Piece | Choice in the proposal |
| --- | --- |
| Sample frame | Developing countries, after 1990 |
| Shock | Caldara and Iacoviello geopolitical risk index. One common time series, not a country-specific shock |
| Institutions | World Governance Indicators. Higher means better perceived institutions. Models 2A and 2B use the lagged score from year \(t-1\) |
| Flow outcome | Financial-account balance |
| Exchange-rate concept | Bilateral exchange rate versus the US dollar |
| Model 1 | Two-period difference-in-differences. Unfavorable institutions are the treated group |
| Model 2A | Country and year fixed effects. Continuous institution score interacted with GPR |
| Model 2B | Same interaction without year fixed effects, with the GPR main effect and US interest-rate and US GDP controls |
| Flow controls | Real GDP growth, trade openness, capital-account openness |

## What is still open

These fields are `null` in [`config/analysis.json`](config/analysis.json). Filling one in is a design change: record it there, update the specification, and note why in `docs/issue/`.

1. Which two or three WGI dimensions make up the institution score.
2. The cutoff that codes a country as having unfavorable institutions in Model 1.
3. Which geopolitical episode, and which before/after window, defines `Post` in Model 1.
4. The income-group rule for “developing.”
5. How monthly GPR and exchange rates are aligned with annual WGI and capital flows.
6. The quote convention for the bilateral rate, and the sign convention for the financial account.
7. The exact trade-openness, capital-account, US interest-rate, and US GDP series.
8. The second-stage equation from capital flows to the exchange rate.
9. The parallel-trends check for Model 1.

## Repository map

Lectures 2 and 3 separate evidence, cleaned facts, and results. Lecture 4’s teaching example uses `data/data_raw` and `data/data_cleaned` for one toy file. This project uses the lecture names `input/` and `cleaned/` for that same contract.

```text
README.md                 entry point
build.sh                  locked environment, then render or pipeline
pyproject.toml            Python dependencies
uv.lock                   exact environment
helpers.py                project-relative paths
paper.qmd                 design paper
master_presentation.qmd   the deck; renders to self-contained HTML
master_presentation.css   deck styling
references.bib
config/                   parameters, source list, codebook metadata
docs/spec/                model specification, the source of truth for equations
docs/issue/               session memory: problem, plan, and decision
docs/source-of-truth/     paper draft, model write-ups, correlation tables
docs/provenance/          slide-by-slide map from each number to its file
input/                    raw provider files, never edited, not committed
cleaned/                  3NF primitive tables: rebuilt from input/ and verified
output/                   derived tables, estimates, figures, and the scripts that write them
output/estimate/          regression tables
output/data_description/  figures
report/codebook.qmd       codebook rendered from both layers and metadata
src/                      loaders and cleaning primitives shared by scripts and tests
scripts/pipeline/         raw → cleaned, with an exactness check
scripts/report/           estimation and figures
scripts/temporary/        disposable scripts only
test/                     checks on the project contract
```

`cleaned/` holds primitive facts only. Derived series such as HP-filter cycles, linear trends, and model-ready panels live in `output/`. Each codebook table carries a `layer` and a `path`; a contract test fails if a derived table points into `cleaned/`.

Derived objects stay out of `cleaned/`. Lags, the institution dummy, `Post`, interactions, growth rates, and trade openness computed from exports, imports, and GDP are created in the estimation step and written under `output/`.

## Reproduce the design paper

Install once:

- Python 3.11 or later
- [uv](https://docs.astral.sh/uv/)
- [Quarto](https://quarto.org/docs/get-started/)
- A LaTeX installation, only for the PDF

From the repository root:

```bash
bash build.sh html
```

PDF:

```bash
bash build.sh pdf
```

Presentation:

```bash
bash build.sh slides
```

`html` and `pdf` sync the locked environment and render `paper.qmd` and `report/codebook.qmd`. `slides` renders `master_presentation.qmd` to a self-contained `master_presentation.html`. None of them estimate anything.

The data pipeline is wired and stops at the cleaning stage, which is not implemented yet. It reports the real `input/` files it expects, and passes that check:

```bash
bash build.sh data
```

`bash build.sh all` runs that pipeline and then renders HTML. A failed data stage stops the build.

After `uv sync --locked`, the contract tests are:

```bash
uv run --extra dev pytest
```

## Reproduce the results

Estimation scripts live in `scripts/report/` and write to `output/`.

```bash
uv run python scripts/report/run_model1_emerging_monthly.py
uv run python scripts/report/run_capital_flow_wgi.py
uv run python scripts/report/run_capital_flow_volatility_wgi.py
uv run python scripts/report/run_model2_quarterly.py
```

First create the local inputs these scripts read, both gitignored:

```bash
mkdir -p econ4999b_literature_review/replication/output
# econ4999b_literature_review/replication/output/panel.csv
# cleaned/data_for_quarter_model.csv
```

Both files were copied from the analysis repository. They are not regenerated here yet.

`scripts/report/run_equation2_equation3_two_stage.py` needs `cleaned/exports_three_category.csv`, which no branch of the source repository contains.

## Data

The 19 provider files actually present in `input/` are declared in [`config/sources.json`](config/sources.json), with the cleaned table each one feeds. Three entries are directories holding one workbook per economy: `Policy rate/` (18 files), `inflation/` (17 files), and `capital_outflow/` (3 files, including the two IMF balance-of-payments exports).

| Series | File | Role |
| --- | --- | --- |
| Worldwide Governance Indicators, 2026 update | `wgi/wgidataset_with_sourcedata-2026.xlsx` | Institution scores, six dimensions |
| Caldara–Iacoviello GPR | `data_gpr_export.xls` | Common geopolitical shock |
| IMF balance of payments | `capital_outflow/` | Capital-flow outcome |
| Bilateral USD exchange rate | `FX.csv` | Exchange-rate outcome, local currency per USD |
| BIS effective exchange rate | `Effective exchange rate raw.csv` | Real effective rate; `WS_EER_csv_col.csv` is a byte-identical duplicate |
| Policy rates | `Policy rate/` | Domestic interest rate control |
| Inflation | `inflation/`, `monthly CPI.xlsx` | Price controls |
| Industrial production | `Real industrial production.csv` | Activity control |
| Oil price, oil imports | `Oil Price.csv`, `monthly oil import.xlsx` | Commodity channel |
| Nominal exports | `monthly nominal export.xlsx` | Trade openness numerator |
| VIX, GEPU | `VIX.xlsx`, `Global_Policy_Uncertainty_Data.xlsx` | Global risk controls |
| Financial development, public debt | `Financial Development Data.xlsx`, `debt to GDP.csv` | Controls |

Raw, cleaned, and generated files are gitignored. The recipe is what Git tracks. Track a data file later only if it is small and the license allows it, in a commit that says so.


## Git workflow

Lecture 1 is the group rule:

1. One issue, one branch, one pull request. Write the issue summary in `docs/issue/` before opening the GitHub issue.
2. Keep `main` as the version that matches the last reviewed paper. On GitHub, add a ruleset for `main` that restricts deletion and blocks force pushes.
3. Each commit is one complete task.
4. Do not commit API keys, `.env` files, or personal data.

Commands the course tells the group not to use on shared work: `git reset --hard`, `git push --force`, `git clean -fd`, and `git rebase`.

Returning to the project: read `docs/issue/` and `docs/spec/empirical_strategy.md` before changing code.

## Group

| Name | GitHub | Role |
| --- | --- | --- |
|  | tcw-11 | Repository |
