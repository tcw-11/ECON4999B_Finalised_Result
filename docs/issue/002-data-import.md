# 002 — Import raw and cleaned data

Status: `input/` and `cleaned/` were copied from the analysis repository. Both folders are gitignored, so this is a local change only.

## Problem

The scaffold had an empty `input/` and `cleaned/`, so the codebook rendered with "File not built yet" and `build.sh data` halted. The analysis repository `econ4999b_research` already holds the downloads and the cleaned tables.

## What was done

- Copied `input/` (38 MB, 55 files, subfolders `Policy rate/`, `inflation/`, `wgi/`, `capital_outflow/`).
- Copied `cleaned/` (6.2 MB, 37 files, including `replication_cleaned/`).
- Rewrote `config/codebook.json` to the filenames, keys, and columns that actually exist, replacing the planned wide country-year schema.
- Added `test_present_cleaned_tables_match_the_codebook` so a declared column that is not on disk fails the suite.
- Passed `low_memory=False` in `report/codebook.qmd`: `debt_gdp.csv` has a quoted provider string containing commas, and the default chunk inspection misparses it.

## Decisions recorded

- Country keys are readable names, not ISO codes, because the provider downloads use names and no crosswalk exists yet.
- Time keys are strings (`YYYY-MM`, `YYYY-Qn`). They are not parsed to dates, so a key never silently becomes the first of a month.
- `capital_flow.csv` is quarterly, not annual. The specification assumes annual capital flows; this must be reconciled before estimation.
- Three `.xlsx` files remain in `cleaned/`. They are not 3NF CSV tables and are not in the codebook.

## Open issues this surfaces

1. `input/` holds 55 files under inconsistent names. `config/sources.json` still lists eight expected filenames that do not exist, so `missing_raw_sources()` reports all eight as missing.
2. The cleaned tables have no regeneration path. `clean_data.py` halts, so the tables cannot be rebuilt from `input/` yet.
3. The cleaned tables cover 17 countries, most of them middle-income rather than the proposal's developing-country frame.
4. `wgi.csv` has `country` and `dimension` in long form. The estimation scripts in the analysis repository read a wide form, so the join has to be written rather than reused.

## Next session

Reconcile `config/sources.json` with the real `input/` filenames, then implement `clean_data.py` so `cleaned/` is regenerated rather than copied.
