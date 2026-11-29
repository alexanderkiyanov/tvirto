"""Locations of non-code assets. In the container they live under /app (see Dockerfile)."""

import os
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
ROOT = Path(os.environ.get("TVIRTO_ROOT", _REPO_ROOT))

DATA_DIR = ROOT / "data"
MIGRATIONS_DIR = ROOT / "migrations"
LOCALES_DIR = ROOT / "locales"
