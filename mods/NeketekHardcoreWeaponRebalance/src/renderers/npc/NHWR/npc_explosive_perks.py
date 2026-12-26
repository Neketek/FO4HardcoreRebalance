"""Renderer for F4SE/Plugins/RobCo_Patcher/npc/NHWR/npc_explosive_perks.ini."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.common.esp_constants import FORMID_LOCAL_MASK
from src.common.paths import mod_from_path
from src.common.robco import PatchPaths, load_config, render_patch, run_cli


def _load_perk_meta(plugin_name: str) -> dict[str, str]:
    esp_cfg_path = mod_from_path(__file__).esp_configs_dir / f"{Path(plugin_name).stem}.yml"
    perk = load_config(esp_cfg_path)["perk"]
    local_fid = int(perk["form_id"]) & FORMID_LOCAL_MASK
    mult = float(perk["explosive_mult"])
    return {
        "form_id": f"{local_fid:08X}",
        "edid": str(perk["edid"]),
        "explosive_mult": f"{mult:g}",
    }


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    plugin = cfg["perk_plugin"]
    perk_meta = _load_perk_meta(plugin)
    perk_form = f"{plugin}|{perk_meta['form_id']}"
    rendered_rules = []

    for rule in cfg["rules"]:
        parts: list[str] = []
        if rule.get("npcs"):
            parts.append(f"filterByNpcs={','.join(rule['npcs'])}")
        if rule.get("races"):
            parts.append(f"filterByRaces={','.join(rule['races'])}")
        if rule.get("keywords_or"):
            parts.append(f"filterByKeywordsOr={','.join(rule['keywords_or'])}")
        if rule.get("excluded_npcs"):
            parts.append(f"filterByNpcsExcluded={','.join(rule['excluded_npcs'])}")
        if rule.get("excluded_keywords"):
            parts.append(f"filterByKeywordsExcluded={','.join(rule['excluded_keywords'])}")
        parts.append(f"perksToAdd={perk_form}")
        rendered_rules.append({"comment": rule["comment"], "line": ":".join(parts)})

    return {**cfg, "perk_meta": perk_meta, "rendered_rules": rendered_rules}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
