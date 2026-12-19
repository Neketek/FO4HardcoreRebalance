"""Shared kinetic-energy ammunition scaling transform and lookup for NHWR and NHWRP."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.common.balance import load_ammo_formula
from src.common.paths import resolve_mods
from src.common.robco import load_config


def resolve_ammo_formula(cfg: dict[str, Any]) -> dict[str, int | float]:
    """Merge shared balance.yml ammo_formula defaults with any per-config overrides."""
    merged = load_ammo_formula().as_dict()
    overrides = cfg.get("formula")
    if isinstance(overrides, dict):
        merged.update(overrides)
    return merged


def calc_ammo_damage(entry: dict[str, Any], formula: dict[str, Any]) -> int:
    """Compute ammo damage using round(ke_mult * KE^ke_exp * damage_mult) + damage_offset."""
    if "damage_override" in entry:
        return int(entry["damage_override"])
    ke = entry["ke_joules"]
    ke_mult = float(formula.get("ke_mult", 1.0))
    ke_exp = float(formula.get("ke_exp", 1.0))
    damage_mult = float(entry.get("damage_mult", formula.get("damage_mult", 1.0)))
    damage_offset = int(entry.get("damage_offset", formula.get("damage_offset", 0)))
    baseline = ke_mult * (ke**ke_exp)
    return round(baseline * damage_mult) + damage_offset


def load_ammo_damages(ammo_config_path: Path | None = None) -> dict[str, int]:
    """Load computed ammo damages keyed by caliber ``id`` (defaults to NHWR ammo.yml)."""
    if ammo_config_path is None:
        nhwr = resolve_mods(["NHWR"])[0]
        ammo_config_path = nhwr.configs_dir / "ammo" / "NHWR" / "ammo.yml"
    cfg = load_config(ammo_config_path)
    formula = resolve_ammo_formula(cfg)
    damages: dict[str, int] = {}
    for sec in cfg["sections"]:
        for entry in sec["entries"]:
            caliber_id = entry.get("id")
            if not caliber_id:
                continue
            key = str(caliber_id)
            if key in damages:
                raise ValueError(f"Duplicate ammo caliber id {key!r} in {ammo_config_path}")
            damages[key] = calc_ammo_damage(entry, formula)
    return damages


def transform_ammo_config(cfg: dict[str, Any]) -> dict[str, Any]:
    """Attach computed damage and formatted KE comments to each ammo config section."""
    formula = resolve_ammo_formula(cfg)
    default_mult = float(formula.get("damage_mult", 1.0))
    default_offset = int(formula.get("damage_offset", 0))
    sections = []
    for sec in cfg["sections"]:
        entries = []
        for entry in sec["entries"]:
            dmg = calc_ammo_damage(entry, formula)
            ke_str = f"{entry['ke_joules']:,} J"
            parts = [ke_str]
            if "damage_override" not in entry:
                mult = float(entry.get("damage_mult", default_mult))
                offset = int(entry.get("damage_offset", default_offset))
                if mult != 1.0:
                    parts.append(f"x{mult:g}")
                if offset != default_offset:
                    parts.append(f"{offset:+d}")
            if entry.get("note"):
                parts.append(str(entry["note"]))
            meta = ", ".join(parts)
            entries.append(
                {
                    **entry,
                    "damage": dmg,
                    "comment": f"{entry['name']} ({meta}) -> {dmg:,}",
                }
            )
        sections.append({"title": sec["title"], "entries": entries})
    return {**cfg, "formula": formula, "sections": sections}
