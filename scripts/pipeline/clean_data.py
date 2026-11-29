"""Rebuild the 3NF tables in ``cleaned/`` from the raw files in ``input/``.

The contract is strict: a table is only overwritten when the rebuild matches the
imported table exactly. A rebuild that differs is reported and left alone, so a
disagreement can never silently replace a table that produced published results.
There is no numerical tolerance; see ``docs/issue/005-cleaning-pipeline.md``.
"""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

CLEAN = ROOT / "cleaned"
RAW = ROOT / "input"


def load_steps():
    """Import ``scripts/pipeline/steps.py`` without needing it to be a package."""
    path = Path(__file__).resolve().parent / "steps.py"
    spec = importlib.util.spec_from_file_location("pipeline_steps", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["pipeline_steps"] = module
    spec.loader.exec_module(module)
    return module


@dataclass
class Outcome:
    table: str
    status: str
    detail: str = ""


def compare(existing: pd.DataFrame, rebuilt: pd.DataFrame) -> tuple[str, str]:
    """Return (status, detail). Order-insensitive: row order is not evidence."""
    if list(rebuilt.columns) != list(existing.columns):
        return "divergent", f"columns {list(rebuilt.columns)} vs {list(existing.columns)}"
    if len(rebuilt) != len(existing):
        return "divergent", f"{len(rebuilt)} rows vs {len(existing)}"

    if rebuilt.reset_index(drop=True).equals(existing.reset_index(drop=True)):
        return "identical", f"{len(rebuilt)} rows, same order"

    key = list(rebuilt.columns[:2])
    left = rebuilt.sort_values(key).reset_index(drop=True)
    right = existing.sort_values(key).reset_index(drop=True)
    if left.equals(right):
        return "identical-reordered", f"{len(rebuilt)} rows, order differs"

    differing = int(left.compare(right).dropna(how="all").shape[0])
    return "divergent", f"{differing} of {len(rebuilt)} rows differ"


def run() -> list[Outcome]:
    steps = load_steps()
    outcomes: list[Outcome] = []

    for table, build in steps.STEPS.items():
        target = CLEAN / table
        try:
            rebuilt = build()
        except Exception as error:  # noqa: BLE001 - reported, not swallowed
            outcomes.append(Outcome(table, "error", f"{type(error).__name__}: {error}"))
            continue

        if not target.exists():
            rebuilt.to_csv(target, index=False)
            outcomes.append(Outcome(table, "created", f"{len(rebuilt)} rows"))
            continue

        existing = pd.read_csv(target, low_memory=False)
        status, detail = compare(existing, rebuilt)

        if status.startswith("identical"):
            # Deliberately do not rewrite: a CSV round-trip can move the last
            # float digit, and the imported bytes produced published results.
            outcomes.append(Outcome(table, "verified", detail))
        else:
            outcomes.append(Outcome(table, "divergent", detail))

    for table, reason in steps.UNRESOLVED.items():
        outcomes.append(Outcome(table, "unresolved", reason))

    return outcomes


def report(outcomes: list[Outcome]) -> None:
    order = ["verified", "created", "divergent", "unresolved", "error"]
    for status in order:
        group = [o for o in outcomes if o.status == status]
        if not group:
            continue
        print(f"\n{status.upper()} ({len(group)})")
        for outcome in group:
            print(f"  {outcome.table:28} {outcome.detail}")

    bad = [o for o in outcomes if o.status in {"divergent", "error"}]
    print(
        f"\n{len(outcomes)} tables: "
        f"{sum(o.status in {'verified', 'created'} for o in outcomes)} rebuilt, "
        f"{len(bad)} divergent, "
        f"{sum(o.status == 'unresolved' for o in outcomes)} unresolved."
    )
    if bad:
        print("Divergent tables keep their imported values. See docs/issue/005.")


def main() -> int:
    if not (RAW / "FX.csv").exists():
        print("input/FX.csv is absent. Restore the raw provider files first.")
        return 1
    report(run())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
