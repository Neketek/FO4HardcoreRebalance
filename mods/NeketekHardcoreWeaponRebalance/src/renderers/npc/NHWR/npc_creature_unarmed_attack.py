"""Renderer for F4SE/Plugins/RobCo_Patcher/npc/NHWR/npc_creature_unarmed_attack.ini."""

from __future__ import annotations

from typing import Any

from src.common.paths import mod_from_path
from src.common.robco import PatchPaths, format_range, render_patch, run_cli

SHARED_CONFIG = mod_from_path(__file__).configs_dir / "weapon" / "NHWR" / "creature_melee_attack.yml"


def _build_rule(item: dict[str, Any], av_form: str, *, use_npcs: bool = False) -> str:
    if use_npcs:
        parts = [f"filterByNpcs={','.join(item['extra_npcs'])}"]
    else:
        parts = [f"filterByRaces={','.join(item['races'])}"]
        if item.get("excluded_npcs"):
            parts.append(f"filterByNpcsExcluded={','.join(item['excluded_npcs'])}")
    if item.get("level_range"):
        parts.append(f"levelRange={format_range(item['level_range'])}")
    parts.append(f"changeAVIFS={av_form}={format_range(item['unarmed_damage'])}")
    return ":".join(parts)


def _append_entries(entries: list[dict[str, str]], item: dict[str, Any], comment: str, av_form: str) -> None:
    entries.append({"comment": comment, "rule": _build_rule(item, av_form)})
    if item.get("extra_npcs"):
        entries.append(
            {
                "comment": f"{comment} (LVLN-templated / unique NPCs)",
                "rule": _build_rule(item, av_form, use_npcs=True),
            }
        )


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    av_form = cfg["unarmed_damage_av"]
    sections = []
    for sec in cfg["unarmed_sections"]:
        entries: list[dict[str, str]] = []
        for entry in sec["entries"]:
            if "variants" in entry:
                for variant in entry["variants"]:
                    _append_entries(entries, variant, variant["name"], av_form)
            elif "races" in entry and "unarmed_damage" in entry:
                note = f" ({entry['note']})" if entry.get("note") else ""
                _append_entries(entries, entry, f"{entry['name']}{note}", av_form)
        if entries:
            sections.append({"title": sec["title"], "entries": entries})
    return {**cfg, "sections": sections}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, config_path=SHARED_CONFIG, check=check)


if __name__ == "__main__":
    run_cli(render)
