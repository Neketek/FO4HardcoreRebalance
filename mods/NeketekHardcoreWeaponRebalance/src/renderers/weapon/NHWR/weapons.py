"""Renderer for F4SE/Plugins/RobCo_Patcher/weapon/NHWR/weapons.ini."""

from __future__ import annotations

from typing import Any

from src.common.robco import PatchPaths, format_damage_types, render_patch, run_cli
from src.common.weapons import format_weapon_text, load_weapon_context, resolve_rule_damage


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    dt_map = cfg["damage_types"]
    ctx = load_weapon_context()
    rendered_sections = []
    for sec in cfg["sections"]:
        rules = []
        for rule in sec["rules"]:
            parts = [f"{rule['filter_key']}={','.join(rule['filter_values'])}"]
            attack_damage, typed_damage = resolve_rule_damage(rule, ctx)
            if attack_damage is not None:
                parts.append(f"attackDamage={attack_damage}")
            if typed_damage:
                parts.append(f"changeDamageTypes={format_damage_types(typed_damage, dt_map)}")
            if "out_of_range_damage_mult" in rule:
                parts.append(f"outOfRangeDamageMult={rule['out_of_range_damage_mult']}")
            if "cone_iron_sights_multiplier" in rule:
                parts.append(f"coneIronSightsMultiplier={rule['cone_iron_sights_multiplier']}")
            comment = format_weapon_text(rule.get("comment", ""), ctx)
            rules.append({"comment": comment, "line": ":".join(parts)})
        rendered_sections.append({"title": format_weapon_text(sec["title"], ctx), "rules": rules})
    return {**cfg, "rendered_sections": rendered_sections}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
