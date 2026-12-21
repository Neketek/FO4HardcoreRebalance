"""Renderer for F4SE/Plugins/RobCo_Patcher/weapon/z_NHWRP/munitions_energy.ini."""

from __future__ import annotations

from typing import Any

from src.common.robco import PatchPaths, format_damage_types, render_patch, run_cli
from src.common.weapons import format_weapon_text, load_weapon_context, resolve_rule_damage


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    dt_map = cfg["damage_types"]
    ctx = load_weapon_context(extra_tiers=cfg.get("energy_tiers"))
    rendered = []
    for entry in cfg["entries"]:
        parts = [f"filterByAmmos={','.join(entry['ammos'])}"]
        if entry.get("excluded_keywords"):
            parts.append(f"filterByKeywordsExcluded={','.join(entry['excluded_keywords'])}")
        attack_damage, typed_damage = resolve_rule_damage(entry, ctx)
        if attack_damage is not None:
            parts.append(f"attackDamage={attack_damage}")
        if typed_damage:
            parts.append(f"changeDamageTypes={format_damage_types(typed_damage, dt_map)}")
        if "out_of_range_damage_mult" in entry:
            parts.append(f"outOfRangeDamageMult={entry['out_of_range_damage_mult']}")
        rendered.append(
            {
                "name": format_weapon_text(entry["name"], ctx),
                "note": format_weapon_text(entry.get("note", ""), ctx),
                "line": ":".join(parts),
            }
        )
    return {**cfg, "rendered_entries": rendered}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
