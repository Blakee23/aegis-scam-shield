#!/usr/bin/env python3
"""Run Aegis from a source checkout without installing dependencies."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from aegis.server import main  # noqa: E402


if __name__ == "__main__":
    main()
