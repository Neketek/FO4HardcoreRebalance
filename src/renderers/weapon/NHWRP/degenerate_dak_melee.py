"""Renderer for F4SE/Plugins/RobCo_Patcher/weapon/NHWRP/degenerate_dak_melee.ini."""

from __future__ import annotations

from typing import Any

if __package__:
    from ...common import PatchPaths, render_patch, run_cli
else:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from common import PatchPaths, render_patch, run_cli


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    mult = float(cfg["melee_mult"])
    rendered_mods = []
    total_weapons = 0
    for mod in cfg["mods"]:
        entries = []
        for entry in mod["entries"]:
            total_weapons += 1
            if "damage_override" in entry:
                dmg = int(entry["damage_override"])
                detail = f"{dmg}"
            else:
                dmg = round(entry["vanilla_damage"] * mult)
                detail = f"{entry['vanilla_damage']} -> {dmg}"
            note = f", {entry['note']}" if entry.get("note") else ""
            entries.append(
                {
                    "weapons": entry["weapons"],
                    "damage": dmg,
                    "comment": f"{entry['name']} ({detail}{note})",
                }
            )
        rendered_mods.append({"title": mod["title"], "entries": entries})
    return {
        **cfg,
        "rendered_mods": rendered_mods,
        "total_mods": len(rendered_mods),
        "total_weapons": total_weapons,
    }


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
