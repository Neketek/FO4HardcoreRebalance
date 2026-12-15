"""Renderer for F4SE/Plugins/RobCo_Patcher/weapon/NHWR/weapons_exotics.ini."""

from __future__ import annotations

from typing import Any

from src.common.robco import PatchPaths, format_damage_types, render_patch, run_cli


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    dt_map = cfg["damage_types"]
    rendered = []
    for entry in cfg["entries"]:
        parts = [
            f"filterByWeapons={','.join(entry['weapons'])}",
            f"attackDamage={entry['attack_damage']}",
        ]
        if entry.get("typed_damage"):
            parts.append(f"changeDamageTypes={format_damage_types(entry['typed_damage'], dt_map)}")
        rendered.append(
            {
                "name": entry["name"],
                "note": entry["note"],
                "line": ":".join(parts),
            }
        )
    return {**cfg, "rendered_entries": rendered}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
