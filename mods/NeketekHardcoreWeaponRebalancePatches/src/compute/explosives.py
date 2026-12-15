"""Compute third-party patch explosive damages from src/configs/explosives.compute.config.yml.

Usage:
  uv run mods/NeketekHardcoreWeaponRebalancePatches/src/compute/explosives.py
"""

from __future__ import annotations

from pathlib import Path

from src.common.explosives import run_explosives_cli
from src.common.paths import mod_from_path

DEFAULT_CONFIG = mod_from_path(__file__).configs_dir / "explosives.compute.config.yml"
DEFAULT_JSON_OUT = Path(__file__).resolve().parent / "explosives.json"


if __name__ == "__main__":
    run_explosives_cli(DEFAULT_CONFIG, DEFAULT_JSON_OUT)
