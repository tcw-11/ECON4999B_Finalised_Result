"""Load the analysis contract shared by scripts, tests, and the report."""

import json
import sys
from pathlib import Path

import helpers


def read_json(*, filename: str) -> dict:
    path = helpers.config_path(filename=filename)
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def load_analysis() -> dict:
    return read_json(filename="analysis.json")


def load_sources() -> list[dict]:
    return read_json(filename="sources.json")["sources"]


def load_codebook() -> list[dict]:
    return read_json(filename="codebook.json")["tables"]


def missing_raw_sources() -> list[dict]:
    missing = []
    for source in load_sources():
        if not source["required"]:
            continue
        filename = source["expected_filename"]
        if filename is None:
            continue
        path = helpers.raw_path(filename=filename)
        if not path.exists():
            missing.append(source)
    return missing


def missing_cleaned_tables() -> list[str]:
    missing = []
    for table in load_codebook():
        path = helpers.ROOT / table.get("path", f"cleaned/{table['filename']}")
        if not path.is_file():
            missing.append(table["filename"])
    return missing


def halt(*, message: str) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(2)


def require_raw_inputs() -> None:
    missing = missing_raw_sources()
    if not missing:
        return
    lines = ["Required raw files are not in input/ yet:"]
    for source in missing:
        lines.append(
            f"- {source['expected_filename']}: {source['provider']} ({source['url']})"
        )
    lines.append("File names and access links are listed in config/sources.json.")
    halt(message="\n".join(lines))


def require_cleaned_tables() -> None:
    missing = missing_cleaned_tables()
    if not missing:
        return
    names = ", ".join(missing)
    halt(
        message=(
            "Cleaned 3NF tables are not in cleaned/ yet: "
            f"{names}. Run the cleaning stage after raw files are in place."
        )
    )


def stop_until_implemented(*, stage: str) -> None:
    halt(
        message=(
            f"{stage} is wired into build.sh but its transformations are not "
            "implemented. The specification is docs/spec/empirical_strategy.md."
        )
    )


def project_root_from(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "config" / "analysis.json").is_file():
            return candidate
    raise FileNotFoundError("config/analysis.json not found")
