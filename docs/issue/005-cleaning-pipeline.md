# 005 — Implement the cleaning stage

Status: the pipeline rebuilds five primitives from `input/` and verifies them against the imported tables. Sixteen tables are declared unresolved with the reason each one needs a decision or a missing file.

## Problem

After note 004 the repository ran its estimation but could not rebuild its own data. `cleaned/` held 37 tables imported from the analysis repository, 13 of which were derived series, and `scripts/pipeline/clean_data.py` was a one-line halt.

Two further problems surfaced while implementing:

1. **`cleaned/` broke its own contract.** `docs/spec/empirical_strategy.md` says `cleaned/` stores primitive facts and derived series belong in `output/`. But `cleaned/` held 13 derived tables: HP-filter cycles and trends, linear trends, model-ready panels, and comparison statistics.
2. **`input/data_gpr_export.xls` could not be opened.** `xlrd` was imported by pandas for `.xls` support but never declared in `pyproject.toml`, the same class of bug as `openpyxl` in note 004.

## What was done

- Added `xlrd>=2.0.1` with `uv add`, keeping the lock in step.
- Added `config/country_aliases.json`. Providers spell the sample countries differently: `Türkiye, Republic of`, `Korea, Republic of`, `Egypt, Arab Rep.`, `Taiwan, China`. Joins need one canonical name, so the map lives in configuration rather than in code.
- Added `src/cleanlib.py` with the shared primitives: alias resolution, wide-to-long melting, month-end to month, key uniqueness checks, stable ordering.
- Added `scripts/pipeline/steps.py`: one function per table, a `STEPS` registry of what is safe to rebuild, and an `UNRESOLVED` registry recording why each remaining table is not rebuilt.
- Rewrote `scripts/pipeline/clean_data.py` as a runner. For each step it rebuilds, compares against the imported table, and reports `verified`, `divergent`, `unresolved`, or `error`.
- Tagged every codebook table with `layer` (`primitive` or `derived`) and an explicit `path`, then moved the 13 derived tables from `cleaned/` to `output/`.
- Repointed `report/codebook.qmd`, `src/settings.missing_cleaned_tables`, `test/test_project_contract.py`, and `scripts/report/run_model2_quarterly.py` at the new `path` field.
- Added two contract tests: derived tables must declare an `output/` path, and every primitive CSV must be either a cleaning step or an explicitly unresolved table.

## The exactness rule

A rebuild only confirms a table when it matches the imported table **exactly**, with no numerical tolerance. If it differs, the imported values are kept and the difference is reported. The reason is provenance: those imported tables produced coefficients that are cited in the deck, so a silent rewrite could break a verified match.

The runner deliberately does **not** rewrite a verified table. An earlier version normalised row order by rewriting, and a CSV round-trip moved the last digit of two `industrial_production` values. Rewriting a verified file is now forbidden, and the damage was repaired by restoring the file.

## Verified

| Table | Rows | Result |
| --- | --- | --- |
| `fx_rate.csv` | 5,446 | identical, row order differs |
| `oil_price.csv` | 322 | identical |
| `vix.csv` | 322 | identical |
| `industrial_production.csv` | 178 | identical, row order differs |
| `debt_gdp.csv` | 447 | identical, row order differs |

Row order is treated as not evidentiary, because the imported tables were written in a different key order.

### One documented divergence

`gepu_current.csv` differs on 33 of 355 rows by a maximum absolute 5.68e-14 and a maximum relative 2.02e-16, which is one unit in the last place of a float64. The values are numerically identical; only the final bit differs, from float parsing and write order. Under the exact rule it is reported as divergent and the imported file is kept. This is not a data difference.

### Two findings from implementing `fx_rate.csv`

- The provider file carries both `End-of-period (EoP)` and `Period average`. The imported table matches **Period average**. Using the end-of-period series gave 5,304 of 5,446 rows wrong, so the choice is recorded in the step's docstring.
- The bond between the tables is the 17-economy sample in `cleaned/country.csv`. Without that filter the raw files yield 60,267 FX rows and 5,045 debt rows instead of 5,446 and 447.

## Unresolved, with reasons

| Table | Reason |
| --- | --- |
| `wgi.csv` | **The workbook in `input/wgi/` carries only the `va` dimension**: 5,652 rows against 33,682 needed. Five of six dimensions are absent from the local copy. |
| `capital_flow.csv` | Needs the accounting-entry and sign convention, open decision `capital_flow_sign`. |
| `policy_rate.csv` | 18 per-country workbooks with different sample windows. |
| `inflation.csv` | Year-on-year construction rule across 17 workbooks. |
| `imports.csv` | `oil_fuels` category mapping from `monthly oil import.xlsx`. |
| `real_export.csv` | Needs a deflator; the choice is not recorded in `config/`. |
| `financial_development.csv` | Wide workbook; `fd_fdi_ovrl` selection rule not recorded. |
| `gpr_index.csv` | Overlapping vintages in `data_gpr_export.xls` need a deduplication rule. |
| `gpr_country.csv` | Country-level sheets in `data_gpr_export.xls`. |
| `country.csv` | The sample definition. It filters the other steps, so it cannot rebuild itself. |
| `cpi_values_3nf.csv` | Country sheet layout in `monthly CPI.xlsx`. |
| `cpi_country_dim_3nf.csv` | CPI star-schema dimension from workbook sheet names. |
| `cpi_time_dim_3nf.csv` | CPI star-schema dimension from workbook date headers. |
| `replication_cleaned/*` (3) | Imported artifacts from the literature-review folder. |

## The WGI finding matters beyond this note

`wgi.csv` underlies every institution measure, all six dimensions in Model 2A and 2B, and the slide 11 correlations. The local workbook contains only `va`. Either the local download is incomplete, or the file was truncated when it was copied in note 002. The full six-dimension file should be re-downloaded and the step finished, because it is the one unresolved table the paper cannot do without.

## Still open

- `build.sh data` now completes the cleaning stage and then stops at `scripts/report/estimate_model.py`, which remains a stub. The working entry points are the four `scripts/report/run_*.py` scripts. Adopting the spec's canonical output schema (`term`, `label`, `estimate`, `std_error`, `p_value`, `ci_lower`, `ci_upper`, `n_obs`, `model` under `output/estimate/`) would mean rewriting those scripts' output, which would break the provenance matches verified in note 003.
- 16 of 22 primitive tables are not rebuilt.

## Next session

Re-download the six-dimension WGI workbook and finish the `wgi.csv` step. Then `build.sh data` can be pointed at the four model scripts so one command reproduces everything.
