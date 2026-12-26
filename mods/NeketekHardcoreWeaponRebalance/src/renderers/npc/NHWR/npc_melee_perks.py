"""Renderer for F4SE/Plugins/RobCo_Patcher/npc/NHWR/npc_melee_perks.ini."""

from __future__ import annotations

from typing import Any

from src.common.robco import PatchPaths, render_patch, run_cli


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    plugin = cfg["perk_plugin"]
    perks = cfg["perks"]
    shared = cfg.get("shared_lists", {})
    shared_races = cfg.get("shared_race_lists", {})
    rendered_rules = []

    for rule in cfg["rules"]:
        parts: list[str] = []
        races: list[str] = list(rule.get("races", []))
        for list_name in rule.get("race_lists", []):
            races.extend(shared_races[list_name])
        if races:
            parts.append(f"filterByRaces={','.join(races)}")

        npcs: list[str] = list(rule.get("npcs", []))
        for list_name in rule.get("npc_lists", []):
            npcs.extend(shared[list_name])
        if npcs:
            parts.append(f"filterByNpcs={','.join(npcs)}")

        excluded_npcs: list[str] = list(rule.get("excluded_npcs", []))
        for list_name in rule.get("exclude_npc_lists", []):
            excluded_npcs.extend(shared[list_name])
        if excluded_npcs:
            parts.append(f"filterByNpcsExcluded={','.join(excluded_npcs)}")

        perk_form = f"{plugin}|{perks[rule['perk']]['form_id']}"
        parts.append(f"perksToAdd={perk_form}")
        rendered_rules.append({"comment": rule["comment"], "line": ":".join(parts)})

    return {**cfg, "rendered_rules": rendered_rules}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
