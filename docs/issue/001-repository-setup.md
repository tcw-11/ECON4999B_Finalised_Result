# 001 — Repository setup

Status: scaffold is committed and pushed to `tcw-11/Finalised-Econ-4999B`. The `protect-main` ruleset blocks deletion and force pushes on `main`.

## Problem

The group needs a private research repository before estimation. The proposal fixes the question and three capital-flow regressions. Lectures 1–5 fix version control, the raw/cleaned/output split, Third Normal Form, locked Python dependencies, and a Quarto paper.

## What this setup contains

- `README.md` states the question, the fixed choices, the open choices, and the build commands.
- `docs/spec/empirical_strategy.md` is the equation source of truth.
- `config/analysis.json` holds parameters. Unresolved choices are `null`.
- `config/sources.json` lists provider files to place in `input/`.
- `config/codebook.json` lists the cleaned tables and their keys.
- `build.sh html` renders the design paper and the codebook.
- `build.sh data` stops until raw files exist and the cleaning script is implemented.
- Tests in `test/test_project_contract.py` check that those files agree.

## Decision recorded

`institution_timing` is the lagged annual WGI score from year \(t-1\). The WGI dimensions, the developing-country rule, and the Model 1 shock window stay open.

## Not done

- Group names and GitHub usernames.
- The first issue-branch-PR loop. This note is the source for issue 001.
- The decisions in `config/analysis.json` whose value is still null. Timing is already set to the year \(t-1\) lag.
- `scripts/pipeline/clean_data.py` still halts. The tables in `cleaned/` were imported from the analysis repository, not regenerated here.

## Verified on this machine

- `uv sync --locked` resolves the 125-package locked environment.
- `uv run --extra dev pytest` passes the 7 contract tests.
- `bash build.sh html` and `bash build.sh pdf` both create the paper and the codebook.
- The PDF engine is `xelatex`, because `paper.qmd` contains the Unicode minus U+2212 and `pdflatex` rejects it.

## Data imported from the analysis repository

See note 002. `input/` and `cleaned/` were copied from `econ4999b_research`. Both folders stay gitignored: the recipe is tracked, the data is not.

## Next session

Read this file and `docs/spec/empirical_strategy.md`. Do not invent values for null decisions. Do not edit files in `input/`.
