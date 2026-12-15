"""Renderer for F4SE/Plugins/RobCo_Patcher/weapon/NHWR/weapons_turret_robot_ranged.ini."""

from __future__ import annotations

from typing import Any

from src.common.robco import PatchPaths, format_damage_types, render_patch, run_cli


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    dt_map = cfg["damage_types"]
    rendered_sections = []
    for sec in cfg["sections"]:
        entries = []
        for entry in sec["entries"]:
            parts = [f"filterByWeapons={','.join(entry['weapons'])}"]
            if entry.get("new_ammo"):
                parts.append(f"setNewAmmo={entry['new_ammo']}")
            parts.append(f"attackDamage={entry['attack_damage']}")
            if entry.get("typed_damage"):
                parts.append(f"changeDamageTypes={format_damage_types(entry['typed_damage'], dt_map)}")
            entries.append({"name": entry.get("name", ""), "line": ":".join(parts)})
        rendered_sections.append({"title": sec["title"], "entries": entries})
    return {**cfg, "rendered_sections": rendered_sections}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
