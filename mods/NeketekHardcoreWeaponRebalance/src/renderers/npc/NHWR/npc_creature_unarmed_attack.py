"""Renderer for F4SE/Plugins/RobCo_Patcher/npc/NHWR/npc_creature_unarmed_attack.ini."""

from __future__ import annotations

from typing import Any

from src.common.paths import mod_from_path
from src.common.robco import PatchPaths, format_range, render_patch, run_cli

SHARED_CONFIG = mod_from_path(__file__).configs_dir / "weapon" / "NHWR" / "creature_melee_attack.yml"


def _build_rule(item: dict[str, Any], av_form: str) -> str:
    parts = [f"filterByRaces={','.join(item['races'])}"]
    if item.get("excluded_npcs"):
        parts.append(f"filterByNpcsExcluded={','.join(item['excluded_npcs'])}")
    if item.get("level_range"):
        parts.append(f"levelRange={format_range(item['level_range'])}")
    parts.append(f"changeAVIFS={av_form}={format_range(item['unarmed_damage'])}")
    return ":".join(parts)


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    av_form = cfg["unarmed_damage_av"]
    sections = []
    for sec in cfg["unarmed_sections"]:
        entries = []
        for entry in sec["entries"]:
            if "variants" in entry:
                for variant in entry["variants"]:
                    entries.append(
                        {
                            "comment": variant["name"],
                            "rule": _build_rule(variant, av_form),
                        }
                    )
            elif "races" in entry and "unarmed_damage" in entry:
                note = f" ({entry['note']})" if entry.get("note") else ""
                entries.append(
                    {
                        "comment": f"{entry['name']}{note}",
                        "rule": _build_rule(entry, av_form),
                    }
                )
        if entries:
            sections.append({"title": sec["title"], "entries": entries})
    return {**cfg, "sections": sections}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, config_path=SHARED_CONFIG, check=check)


if __name__ == "__main__":
    run_cli(render)
