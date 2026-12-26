"""Renderer for F4SE/Plugins/RobCo_Patcher/npc/NHHR/npcs.ini."""

from __future__ import annotations

from typing import Any

from src.common.paths import mod_from_path
from src.common.robco import PatchPaths, format_human_range, format_range, load_config, render_patch, run_cli


def _offset_hp(hp: int | float | list[int | float], offset: int) -> int | float | list[int | float]:
    if isinstance(hp, list):
        return [v - offset for v in hp]
    return hp - offset


def _build_rule(entry: dict[str, Any], avifs: dict[str, str]) -> str:
    parts: list[str] = []
    if entry.get("excluded_npcs"):
        parts.append(f"filterByNpcsExcluded={','.join(entry['excluded_npcs'])}")
    if entry.get("npcs"):
        parts.append(f"filterByNpcs={','.join(entry['npcs'])}")
    if entry.get("races"):
        parts.append(f"filterByRaces={','.join(entry['races'])}")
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


def _build_comment(entry: dict[str, Any], *, placeholder_hp: int = 0) -> str:
    if not entry.get("enabled", True):
        return entry["name"]
    hp_s = format_human_range(entry["hp"])
    dr_s = format_human_range(entry["dr"])
    er_s = format_human_range(entry["er"])
    if placeholder_hp:
        prps_s = format_human_range(_offset_hp(entry["hp"], placeholder_hp))
        stats = f"{hp_s} HP (PRPS {prps_s} + {placeholder_hp} race floor), {dr_s} DR, {er_s} ER"
        return f"{entry['name']} [002261A4 override]: {stats}"
    stats = f"{hp_s} HP, {dr_s} DR, {er_s} ER"
    note = f" ({entry['note']})" if entry.get("note") else ""
    return f"{entry['name']}: {stats}{note}"


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    avifs = cfg["avifs"]
    races_cfg = load_config(mod_from_path(__file__).configs_dir / "race" / "NHHR" / "races.yml")
    placeholder_hp = int(races_cfg["placeholder_race"]["hp"])

    sections = []
    placeholder_entries = []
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
            if enabled and entry.get("placeholder_npcs"):
                ph_entry = {
                    "npcs": entry["placeholder_npcs"],
                    "hp": _offset_hp(entry["hp"], placeholder_hp),
                    "dr": entry["dr"],
                    "er": entry["er"],
                }
                if entry.get("level_range"):
                    ph_entry["level_range"] = entry["level_range"]
                placeholder_entries.append(
                    {
                        "comment": _build_comment(entry, placeholder_hp=placeholder_hp),
                        "prefix": "",
                        "rule": _build_rule(ph_entry, avifs),
                    }
                )
        sections.append({"title": sec["title"], "note": sec.get("note"), "entries": entries})

    player = cfg["player"]
    player_rule = _build_rule(
        {"npcs": [player["npc"]], "hp": player["hp"], "dr": player["dr"], "er": player["er"]},
        avifs,
    )
    return {
        **cfg,
        "sections": sections,
        "placeholder_hp": placeholder_hp,
        "placeholder_entries": placeholder_entries,
        "player_rule": player_rule,
    }


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
