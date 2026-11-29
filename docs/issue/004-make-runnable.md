# 004 — Make the repository runnable

Status: the repository now runs its analysis. Cleaning remains the one unimplemented stage.

## Problem

An audit found the repository looked like a working project but was not one:

1. `README.md` stated "No raw data are in the repository, and no estimates have been produced", which had not been true since note 002.
2. `config/sources.json` named 9 files that did not exist, so `build.sh data` reported all 9 missing.
3. Four of the five imported scripts failed on `ModuleNotFoundError: openpyxl`, because `openpyxl`, `numpy`, and `scipy` were imported but never declared.
4. Three scripts imported `run_export_reer_2sls` or `run_equation1_six_institution_aspects`, which were never imported.
5. Two scripts contained hardcoded Windows absolute paths (`C:\0 UST CourseWork\...`).
6. All analysis code lived in `output/`, which is an artifact folder; `scripts/report/` held a stub.

## What was done

- Added `openpyxl>=3.1`, `numpy>=1.26`, `scipy>=3.11` via `uv add`, so `pyproject.toml` and `uv.lock` stay in step.
- Imported the two missing modules from `14-ppt`, closing the import graph.
- Copied `econ4999b_literature_review/replication/output/panel.csv` (4.4 MB) and `cleaned/data_for_quarter_model.csv` (3.0 MB), both gitignored.
- Moved all 7 scripts from `output/` to `scripts/report/` with `git mv`, and changed `ROOT` to resolve two levels up so results still land in `output/`.
- Replaced both hardcoded Windows paths with `os.path` expressions relative to `__file__`.
- Rewrote `config/sources.json` against the 19 files actually in `input/`, including the three directory sources, and recorded which cleaned table each feeds.
- Changed `missing_raw_sources()` to accept directories, so the pipeline reports the truth: inputs are present, cleaning is unimplemented.
- Added `test_sources_describe_files_that_exist`, which fails if a required source names a path that is not on disk.
- Rewrote the `README.md` status, repository map, and data sections to match reality.
- Pulled the fuller `model1.md` (647 lines) and `Correlation_GPR_REER.md` (278 lines) from `origin/paper`, keeping the branch-15 versions alongside.

## Verified

- `uv run --extra dev pytest` — 8 passed.
- `bash build.sh html` and `pdf` — both render.
- `run_model1_emerging_monthly.py`, `run_capital_flow_wgi.py`, `run_capital_flow_volatility_wgi.py`, `run_model2_quarterly.py` — all run from `scripts/report/` and write to `output/`.
- `run_model2_quarterly.py` produces **859 country-quarters, 14 economies**, matching the deck's slides 9 and 15.
- `build.sh data` passes the input check and stops at `stop_until_implemented`, which is now the accurate blocker.

## Still not runnable

1. `scripts/report/run_equation2_equation3_two_stage.py` needs `cleaned/exports_three_category.csv`. That file exists on **no branch** of the source repository, so slide 12 cannot be reproduced from any commit.
2. `scripts/pipeline/clean_data.py` still halts. `cleaned/` is imported, not regenerated.
3. A fresh clone has no data: `input/`, `cleaned/`, `output/`, and the two local inputs are all gitignored.

## Next session

Implement the cleaning stage so `cleaned/` is regenerated from `input/`. Then either recover `exports_three_category.csv` or drop slide 12 from the deck.
