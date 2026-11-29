"""Stop until estimates exist and figure generation is implemented."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.settings import require_cleaned_tables, stop_until_implemented  # noqa: E402


def main() -> None:
    require_cleaned_tables()
    stop_until_implemented(stage="scripts/report/make_figures.py")


if __name__ == "__main__":
    main()
