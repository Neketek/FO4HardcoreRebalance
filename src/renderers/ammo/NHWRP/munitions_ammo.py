"""Renderer for F4SE/Plugins/RobCo_Patcher/ammo/NHWRP/munitions_ammo.ini."""

from __future__ import annotations

from typing import Any

if __package__:
    from ...common import PatchPaths, render_patch, run_cli
else:
    from pathlib import Path
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from common import PatchPaths, render_patch, run_cli


def calc_ammo_damage(entry: dict[str, Any], formula: dict[str, Any]) -> int:
    if "damage_override" in entry:
        return int(entry["damage_override"])
    ke = entry["ke_joules"]
    ke_exp = float(formula.get("ke_exp", 1.0))
    base = int(formula["floor"]) + round(float(formula["ke_mult"]) * (ke**ke_exp))
    if entry.get("shotgun", False):
        return round(base * float(formula["shotgun_mult"]))
    return base


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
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


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
