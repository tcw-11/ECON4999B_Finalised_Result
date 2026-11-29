"""Checks that the scaffold agrees with the written specification."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.settings import (  # noqa: E402
    load_analysis,
    load_codebook,
    load_sources,
    missing_cleaned_tables,
    missing_raw_sources,
)

WGI_CODES = {"va", "pv", "ge", "rq", "rl", "cc"}
REQUIRED_MODELS = {
    "model_1_two_period_did",
    "model_2a_interaction_with_time_fe",
    "model_2b_interaction_without_time_fe",
}


def test_models_match_the_proposal() -> None:
    analysis = load_analysis()
    assert set(analysis["models"]) == REQUIRED_MODELS
    assert analysis["outcomes"]["regression_outcome"] == "financial_account_balance"
    assert analysis["outcomes"]["question_outcome"] == "bilateral_exchange_rate_versus_usd"
    assert analysis["sample"]["earliest_year"] == 1990
    assert analysis["gpr"]["variation"] == "common across countries within a period"
    assert analysis["random_seed"] == 42
    assert analysis["institutions"]["timing"] == "lagged annual score from year t-1"


def test_open_decisions_are_explicit() -> None:
    decisions = load_analysis()["open_decisions"]
    identifiers = [item["id"] for item in decisions]
    assert len(identifiers) == len(set(identifiers))
    for item in decisions:
        assert item["question"].endswith("?")
        assert "value" in item


def test_wgi_dimension_choice_stays_inside_the_six() -> None:
    analysis = load_analysis()
    available = set(analysis["institutions"]["available_dimensions"])
    assert available == WGI_CODES
    selected = next(
        item["value"]
        for item in analysis["open_decisions"]
        if item["id"] == "wgi_dimensions"
    )
    if selected is not None:
        assert set(selected).issubset(available)
        assert 2 <= len(selected) <= 3


def test_source_filenames_are_unique() -> None:
    sources = load_sources()
    names = [source["expected_filename"] for source in sources]
    assert len(names) == len(set(names))
    assert any(source["id"] == "wgi" and source["required"] is True for source in sources)
    assert any(source["required"] is False for source in sources)


def test_codebook_keys_are_columns() -> None:
    for table in load_codebook():
        column_names = {column["name"] for column in table["columns"]}
        assert set(table["primary_key"]).issubset(column_names)
        for foreign_key in table["foreign_keys"]:
            assert foreign_key["column"] in column_names


def test_required_sources_name_a_file_and_a_url() -> None:
    for source in load_sources():
        filename = source["expected_filename"]
        assert filename is None or filename.endswith((".csv", ".xls", ".xlsx", "/"))
        assert source["url"].startswith("https://")
        assert isinstance(source["required"], bool)
    assert isinstance(missing_raw_sources(), list)
    assert isinstance(missing_cleaned_tables(), list)


def test_sources_describe_files_that_exist() -> None:
    import helpers

    for source in load_sources():
        filename = source["expected_filename"]
        if filename is None or not source["required"]:
            continue
        assert helpers.raw_path(filename=filename).exists(), filename


def test_present_cleaned_tables_match_the_codebook() -> None:
    import pandas as pd

    import helpers

    checked = 0
    for table in load_codebook():
        path = helpers.ROOT / table.get("path", f"cleaned/{table['filename']}")
        if not path.is_file():
            continue
        checked += 1
        actual = set(pd.read_csv(filepath_or_buffer=path, nrows=0).columns)
        declared = {column["name"] for column in table["columns"]}
        assert actual == declared, f"{table['filename']}: {actual ^ declared}"
        assert len(pd.read_csv(filepath_or_buffer=path, nrows=1)) == 1
    assert checked > 0


def test_derived_tables_are_not_declared_as_primitives() -> None:
    """cleaned/ stores primitive facts only; derived series belong in output/."""
    for table in load_codebook():
        path = table.get("path")
        assert path, f"{table['filename']} has no path"
        if table.get("layer") == "derived":
            assert path.startswith("output/"), path
        else:
            assert path.startswith("cleaned/"), path


def test_cleaning_steps_declare_a_source_for_every_rebuild() -> None:
    """Every rebuilt table must be either a step or an explicitly unresolved table."""
    import importlib.util

    import helpers

    path = helpers.ROOT / "scripts" / "pipeline" / "steps.py"
    spec = importlib.util.spec_from_file_location("steps_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    covered = set(module.STEPS) | set(module.UNRESOLVED)
    declared = {
        table["filename"]
        for table in load_codebook()
        if table.get("layer") == "primitive" and table["filename"].endswith(".csv")
    }
    # Every primitive CSV must be accounted for: rebuilt, or knowingly not rebuilt.
    assert not declared - covered, f"no decision recorded for {declared - covered}"
    assert not covered - declared - {"wgi.csv"}, f"step for undeclared table {covered - declared}"
