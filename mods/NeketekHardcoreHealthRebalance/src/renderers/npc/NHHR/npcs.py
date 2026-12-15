"""Renderer for F4SE/Plugins/RobCo_Patcher/npc/NHHR/npcs.ini."""

from __future__ import annotations

from typing import Any

if __package__:
    from ...common import PatchPaths, format_human_range, format_range, render_patch, run_cli
else:
    from pathlib import Path
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from common import PatchPaths, format_human_range, format_range, render_patch, run_cli


def _build_rule(entry: dict[str, Any], avifs: dict[str, str]) -> str:
    parts: list[str] = []
    if entry.get("excluded_npcs"):
        parts.append(f"filterByNpcsExcluded={','.join(entry['excluded_npcs'])}")
    if entry.get("npcs"):
        parts.append(f"filterByNpcs={','.join(entry['npcs'])}")
    if entry.get("races"):
        parts.append(f"filterByRaces={','.join(entry['races'])}")
    if entry.get("excluded_races"):
        parts.append(f"filterByRacesExcluded={','.join(entry['excluded_races'])}")
    if entry.get("keywords_or"):
        parts.append(f"filterByKeywordsOr={','.join(entry['keywords_or'])}")
    if entry.get("level_range"):
        parts.append(f"levelRange={format_range(entry['level_range'])}")

    av_items: list[str] = []
    if "hp" in entry:
        av_items.append(f"{avifs['health']}={format_range(entry['hp'])}")
    if "dr" in entry:
        av_items.append(f"{avifs['dr']}={format_range(entry['dr'])}")
    if "er" in entry:
        av_items.append(f"{avifs['er']}={format_range(entry['er'])}")
    for av_form, av_val in entry.get("extra_avifs", {}).items():
        av_items.append(f"{av_form}={format_range(av_val)}")

    parts.append(f"changeAVIFS={','.join(av_items)}")
    return ":".join(parts)


def _build_comment(entry: dict[str, Any]) -> str:
    if not entry.get("enabled", True):
        return entry["name"]
    hp_s = format_human_range(entry["hp"])
    dr_s = format_human_range(entry["dr"])
    er_s = format_human_range(entry["er"])
    stats = f"{hp_s} HP, {dr_s} DR, {er_s} ER"
    note = f" ({entry['note']})" if entry.get("note") else ""
    return f"{entry['name']}: {stats}{note}"


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    avifs = cfg["avifs"]
    sections = []
    for sec in cfg["sections"]:
        entries = []
        for entry in sec["entries"]:
            enabled = entry.get("enabled", True)
            entries.append(
                {
                    "comment": _build_comment(entry),
                    "prefix": "" if enabled else "//",
                    "rule": _build_rule(entry, avifs),
                }
            )
        sections.append({"title": sec["title"], "note": sec.get("note"), "entries": entries})

    player = cfg["player"]
    player_rule = _build_rule(
        {"npcs": [player["npc"]], "hp": player["hp"], "dr": player["dr"], "er": player["er"]},
        avifs,
    )
    return {**cfg, "sections": sections, "player_rule": player_rule}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
