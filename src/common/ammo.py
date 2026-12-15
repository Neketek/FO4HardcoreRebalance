"""Shared kinetic-energy ammunition scaling transform for NHWR and NHWRP."""

from __future__ import annotations

from typing import Any


def calc_ammo_damage(entry: dict[str, Any], formula: dict[str, Any]) -> int:
    """Compute ammo damage from kinetic energy using floor + round(ke_mult * KE^ke_exp)."""
    if "damage_override" in entry:
        return int(entry["damage_override"])
    ke = entry["ke_joules"]
    ke_exp = float(formula.get("ke_exp", 1.0))
    base = int(formula["floor"]) + round(float(formula["ke_mult"]) * (ke**ke_exp))
    if entry.get("shotgun", False):
        return round(base * float(formula["shotgun_mult"]))
    return base


def transform_ammo_config(cfg: dict[str, Any]) -> dict[str, Any]:
    """Attach computed damage and formatted KE comments to each ammo config section."""
    formula = cfg["formula"]
    sections = []
    for sec in cfg["sections"]:
        entries = []
        for entry in sec["entries"]:
            dmg = calc_ammo_damage(entry, formula)
            ke_str = f"{entry['ke_joules']:,} J"
            if entry.get("shotgun", False):
                meta = f"{ke_str}, x{formula['shotgun_mult']}"
            elif entry.get("note"):
                meta = f"{ke_str}, {entry['note']}"
            else:
                meta = ke_str
            entries.append(
                {
                    **entry,
                    "damage": dmg,
                    "comment": f"{entry['name']} ({meta}) -> {dmg:,}",
                }
            )
        sections.append({"title": sec["title"], "entries": entries})
    return {**cfg, "sections": sections}
