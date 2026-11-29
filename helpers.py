"""Project-relative paths shared by scripts and the Quarto report."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "input"
CLEAN_DIR = ROOT / "cleaned"
OUTPUT_DIR = ROOT / "output"
CONFIG_DIR = ROOT / "config"
ESTIMATE_DIR = OUTPUT_DIR / "estimate"
FIGURE_DIR = OUTPUT_DIR / "data_description"


def raw_path(*, filename: str) -> Path:
    return RAW_DIR / filename


def clean_path(*, filename: str) -> Path:
    return CLEAN_DIR / filename


def output_path(*, filename: str) -> Path:
    return OUTPUT_DIR / filename


def config_path(*, filename: str) -> Path:
    return CONFIG_DIR / filename
