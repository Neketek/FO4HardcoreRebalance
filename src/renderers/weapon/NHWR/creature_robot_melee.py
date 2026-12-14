"""Renderer for F4SE/Plugins/RobCo_Patcher/weapon/NHWR/creature_robot_melee.ini."""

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
    dt_map = cfg["damage_types"]
    rendered_sections = []
    for sec in cfg["sections"]:
        entries = []
        for entry in sec["entries"]:
            parts = [
                f"filterByWeapons={','.join(entry['weapons'])}",
                f"attackDamage={entry['attack_damage']}",
            ]
            if entry.get("typed_damage"):
                dt_expr = ",".join(f"{dt_map[k]}={v}" for k, v in entry["typed_damage"].items())
                parts.append(f"changeDamageTypes={dt_expr}")
            entries.append(
                {
                    "name": entry["name"],
                    "note": entry.get("note", ""),
                    "line": ":".join(parts),
                }
            )
        rendered_sections.append({"title": sec["title"], "entries": entries})
    return {**cfg, "rendered_sections": rendered_sections}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
