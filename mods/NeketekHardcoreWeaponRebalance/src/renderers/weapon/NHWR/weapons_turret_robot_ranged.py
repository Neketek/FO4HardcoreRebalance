"""Renderer for F4SE/Plugins/RobCo_Patcher/weapon/NHWR/weapons_turret_robot_ranged.ini."""

from __future__ import annotations

from typing import Any

from src.common.robco import PatchPaths, format_damage_types, render_patch, run_cli
from src.common.weapons import format_weapon_text, load_weapon_context, resolve_rule_damage


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    dt_map = cfg["damage_types"]
    ctx = load_weapon_context()
    rendered_sections = []
    for sec in cfg["sections"]:
        entries = []
        for entry in sec["entries"]:
            parts = [f"filterByWeapons={','.join(entry['weapons'])}"]
            if entry.get("new_ammo"):
                parts.append(f"setNewAmmo={entry['new_ammo']}")
            attack_damage, typed_damage = resolve_rule_damage(entry, ctx)
            if attack_damage is not None:
                parts.append(f"attackDamage={attack_damage}")
            if typed_damage:
                parts.append(f"changeDamageTypes={format_damage_types(typed_damage, dt_map)}")
            if entry.get("remove_damage_types"):
                removed = ",".join(dt_map[k] for k in entry["remove_damage_types"])
                parts.append(f"damageTypesToRemove={removed}")
            if "out_of_range_damage_mult" in entry:
                parts.append(f"outOfRangeDamageMult={entry['out_of_range_damage_mult']}")
            entries.append({"name": format_weapon_text(entry.get("name", ""), ctx), "line": ":".join(parts)})
        rendered_sections.append({"title": format_weapon_text(sec["title"], ctx), "entries": entries})
    return {**cfg, "rendered_sections": rendered_sections}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
