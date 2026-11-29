# 003 — Import result provenance

Status: results, figures, scripts, and source-of-truth documents were imported from `econ4999b_research`. The provenance map is `docs/provenance/RESULT_PROVENANCE.md`.

## Problem

The group had a slide-to-file map (`RESULT_PROVENANCE.md`) but the files it named were spread across five branches of another repository, and that repository is not this one. Nothing in this repository could produce or explain a single number on the deck.

## What was done

- Extracted 6 result CSVs and 8 figures from `14-ppt` into `output/` and `output/figures/`.
- Extracted the slide-11 correlation chart from `origin/15-quarter-model`; it does not exist on `14-ppt`.
- Extracted 5 generating scripts from `14-ppt` and `origin/16-capital-flow-vol` into `output/`. They stay in `output/` because each computes `ROOT` as its own parent directory and writes to `output/`; moving them to `scripts/` would silently redirect their output.
- Extracted 7 source-of-truth documents into `docs/source-of-truth/`, recording the origin branch of each.
- Verified 7 copies by SHA-256 against the source blobs. All identical.
- Wrote `docs/provenance/RESULT_PROVENANCE.md`: file map, origin branch per file, slide-by-slide table, reproduction record, and a work log.

## Decisions recorded

- `output/` stays gitignored, per the earlier decision to track the recipe and not the results. Source-of-truth documents and the provenance map are tracked.
- Source-of-truth documents keep their original filenames except where a space or a duplicate forced a rename; the origin branch is recorded in the provenance map rather than in the filename.
- `run_model2_quarterly.py` was taken from `origin/16-capital-flow-vol` because it does not exist on `14-ppt`. It has no committed CSV, so slides 9 and 15 remain unreproduced.

## Verified

- `uv run python output/run_model1_emerging_monthly.py` reproduces slide 8: `wgi_lag1` gives GE 0.0033436 `**`, RQ 0.0040714 `*`, VA 0.0019614, at n = 3,315 and 14 countries. Matches `model1_monthly_emerging_results.csv`.
- Byte comparison: the regenerated CSV is not byte-identical; values agree to 13 significant digits and differ in the last. Floating-point summation order, not a model change.

## Open issues

1. Slides 9, 10, 15, and 16 cite 14 economies but no committed CSV in `output/` carries a 14-country sample for those specifications. Their sample sizes (1,104 / 273 / 859 / 204) appear in no file.
2. Slide 14 states 2,567 country-months and 14 economies; `capital_flow_volatility_wgi_results.csv` gives 2,081 and 10. The coefficients match the 10-country run, so the sample note is wrong.
3. Four of the five imported scripts read paths that do not exist in this repository. `run_capital_flow_volatility_wgi.py` needs `econ4999b_literature_review/replication/output/panel.csv`.
4. Slides 7 and 17 are hand-authored and have no data file.

## Next session

Decide whether to re-point the four remaining scripts at `cleaned/`, or copy the replication inputs across. Then resolve items 1 and 2 with the group, since they change what the deck claims.
