"""Live documentation context builder for Neketek Hardcore Weapon Rebalance (NHWR)."""

from __future__ import annotations

import configparser
from typing import Any

from src.common.ammo import resolve_ammo_formula, transform_ammo_config
from src.common.docs_format import fmt_comma
from src.common.paths import ModInfo
from src.common.robco import load_config
from src.common.weapons import load_weapon_context

_SOURCE_LABELS = {
    "Fallout4.esm": "Vanilla",
    "DLCCoast.esm": "DLC (FH)",
    "DLCNukaWorld.esm": "DLC (NW)",
    "DLCRobot.esm": "DLC (Auto)",
}

_CALIBER_NAME_OVERRIDES = {
    "12 Gauge Shotgun Shell": "12 Gauge",
    "2mm Electromagnetic Cartridge": "2mm EC (Gauss)",
    "DLCCoast - .45-70 Round": ".45-70 Round",
    "DLCCoast - Harpoon": "Harpoon",
    "DLCNukaWorld - 7.62x39mm Handmade Round": "7.62mm Round",
}


def _load_directhit_ini(mod: ModInfo) -> dict[str, Any]:
    ini_path = mod.root / "F4SE" / "Plugins" / "DirectHit.ini"
    parser = configparser.ConfigParser(inline_comment_prefixes=(";", "#"))
    parser.read(ini_path, encoding="utf-8")
    settings = parser["Settings"]
    return {
        "armor_mult": float(settings["fArmorMultiplier"]),
        "armor_typed_mult": float(settings["fArmorTypedMultiplier"]),
        "pa_negation": int(settings["iPowerArmorNegation"]),
    }


def _build_caliber_table(ammo_transformed: dict[str, Any], ammo_formula: dict[str, Any]) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    for sec in ammo_transformed["sections"]:
        for entry in sec["entries"]:
            if not entry.get("id"):
                continue
            plugin = entry["ammos"][0].split("|", 1)[0]
            source = _SOURCE_LABELS.get(plugin, plugin)
            base_name = _CALIBER_NAME_OVERRIDES.get(entry["name"], entry["name"])
            mult = float(entry.get("damage_mult", ammo_formula["damage_mult"]))
            label = f"{base_name} (x{mult:g})" if mult != 1.0 else base_name
            entries.append(
                {
                    "source": source,
                    "label": label,
                    "ke": int(entry["ke_joules"]),
                    "damage": int(entry["damage"]),
                }
            )
    entries.sort(key=lambda e: (e["damage"], e["ke"]))
    return {
        "columns": ["Source", "Caliber", "KE (J)", "Ammo Damage"],
        "align": ["l", "l", "r", "r"],
        "rows": [[e["source"], e["label"], fmt_comma(e["ke"]), fmt_comma(e["damage"])] for e in entries],
    }


def _load_esp_context(mod: ModInfo) -> dict[str, Any]:
    vehicles_cfg = load_config(mod.esp_configs_dir / "NHWR_Opt_Vehicles.yml")
    xp_cfg = load_config(mod.esp_configs_dir / "NHWR_Opt_GMST_Experience.yml")
    exp_scale_cfg = load_config(mod.esp_configs_dir / "NHWR_Core_Perks_ExplosiveScaling.yml")
    melee_cfg = load_config(mod.esp_configs_dir / "NHWR_Core_Perks_Melee.yml")
    npc_melee_cfg = load_config(mod.esp_configs_dir / "NHWR_Core_Perks_NPCMelee.yml")
    unarmored_cfg = load_config(mod.esp_configs_dir / "NHWR_Core_Perks_Unarmored.yml")
    ranged_cfg = load_config(mod.esp_configs_dir / "NHWR_Core_Perks_Ranged.yml")
    stealth_cfg = load_config(mod.esp_configs_dir / "NHWR_Core_Perks_Stealth.yml")
    explosives_cfg = load_config(mod.esp_configs_dir / "NHWR_Core_Perks_Explosives.yml")
    combat_cfg = load_config(mod.esp_configs_dir / "NHWR_Core_Perks_Combat.yml")
    npc_balance_cfg = load_config(mod.esp_configs_dir / "NHWR_Core_Perks_NPCBalance.yml")

    xp_map = {g["edid"]: float(g["value"]) for g in xp_cfg["gmsts"]}
    exp_mult = float(exp_scale_cfg["perk"]["explosive_mult"])
    frag_scaled = int(round(150 * exp_mult))
    demo_ranks = explosives_cfg["demolition_expert"]["ranks"]
    demo_max_mult = float(demo_ranks[-1]["damage"])

    iron_fist, big_leagues = melee_cfg["families"][0], melee_cfg["families"][1]
    npc_melee_map = {p["edid"]: p for p in npc_melee_cfg["perks"]}
    npc_melee_dmgs = [
        int(round((npc_melee_map[edid]["dmg_mult"] - 1) * 100))
        for edid in ("NHWR_NPCMelee_Human", "NHWR_NPCMelee_Synth", "NHWR_NPCMelee_SuperMutant")
    ]
    unarmored_arm = [int(x) for x in unarmored_cfg["unarmored_magnitudes"]]

    gs_ranks = ranged_cfg["families"][0]["ranks"]
    rf_ranks = ranged_cfg["families"][1]["ranks"]
    ninja_ranks = stealth_cfg["ninja"]["ranks"]
    sandman_ranks = stealth_cfg["mister_sandman"]["ranks"]
    bm_ranks = combat_cfg["bloody_mess"]["ranks"]
    bw_ranks = combat_cfg["seducers"][0]["ranks"]
    nr_ranks = combat_cfg["nerd_rage"]["ranks"]

    return {
        "vehicles": {
            "car_hp": int(vehicles_cfg["car_hp"]),
            "truck_hp": int(vehicles_cfg["truck_hp"]),
            "phys_res": int(vehicles_cfg["phys_res"]),
            "ener_res": int(vehicles_cfg["ener_res"]),
        },
        "xp": {
            "base": xp_map["fXPModBase"],
            "mult": xp_map["fXPModMult"],
            "mult_pct": int(round(xp_map["fXPModMult"] * 100)),
        },
        "explosive_scaling": {
            "mult": exp_mult,
            "frag_scaled": frag_scaled,
            "max_stack_mult": exp_mult * demo_max_mult,
            "frag_demo_max": int(round(frag_scaled * demo_max_mult)),
        },
        "ranged": {
            "levels": [max(1, int(r["level"])) for r in rf_ranks],
            "acc": [int(r["accuracy"]) for r in rf_ranks],
            "ap": [int(r["ap"]) for r in rf_ranks],
            "range": [int(r["range"]) for r in rf_ranks],
            "gs_range": [int(r["range"]) for r in gs_ranks],
            "reload": [int(r["reload"]) for r in rf_ranks],
        },
        "melee": {
            "levels": [max(1, int(r["level"])) for r in iron_fist["ranks"]],
            "dmg": [int(r["damage"]) for r in iron_fist["ranks"]],
            "ap": [int(r["armor_pen"]) for r in iron_fist["ranks"]],
            "vats_ap": [int(r["ap"]) for r in iron_fist["ranks"]],
            "unarmed_inc": [int(r["incoming"]) for r in iron_fist["ranks"]],
            "melee_inc": [int(r["incoming"]) for r in big_leagues["ranks"]],
        },
        "npc_melee": {
            "dmgs": npc_melee_dmgs,
            "human_dmg": npc_melee_dmgs[0],
            "human_ap": int(round((1 - npc_melee_map["NHWR_NPCMelee_Human"]["dr_mult"]) * 100)),
            "synth_dmg": npc_melee_dmgs[1],
            "synth_ap": int(round((1 - npc_melee_map["NHWR_NPCMelee_Synth"]["dr_mult"]) * 100)),
            "sm_dmg": npc_melee_dmgs[2],
            "sm_ap": int(round((1 - npc_melee_map["NHWR_NPCMelee_SuperMutant"]["dr_mult"]) * 100)),
        },
        "stealth": {
            "levels": [max(1, int(r["level"])) for r in ninja_ranks],
            "ninja_ranged": [2.0 + float(r["ranged"]) for r in ninja_ranks],
            "ninja_melee": [3.0 + float(r["melee"]) for r in ninja_ranks],
            "sandman_acc": [round((1 - float(r["accuracy"])) * 100) for r in sandman_ranks],
            "sandman_crit": [round(float(r.get("crit", 0)) * 100) for r in sandman_ranks],
        },
        "explosives": {
            "levels": [max(1, int(r["level"])) for r in demo_ranks],
            "dmg": [round((float(r["damage"]) - 1) * 100) for r in demo_ranks if "damage" in r],
        },
        "combat": {
            "bm_levels": [max(1, int(r["level"])) for r in bm_ranks],
            "bm_limb": [round((float(r["limb"]) - 1) * 100) for r in bm_ranks],
            "bw_levels": [max(1, int(r["level"])) for r in bw_ranks],
            "bw_vats": [round(float(r["vats"]) * 100) for r in bw_ranks],
            "bw_crit": [round(float(r["crit"]) * 100) for r in bw_ranks],
            "nr_levels": [max(1, int(r["level"])) for r in nr_ranks],
            "nr_resist": [int(r["resist"]) for r in nr_ranks],
            "nr_inc": [round((1 - float(r["incoming"])) * 100) for r in nr_ranks],
            "nr_ap": [round((1 - float(r["ap"])) * 100) for r in nr_ranks],
        },
        "unarmored": {
            "levels": [max(1, int(p["level"])) for p in unarmored_cfg["families"][0]["perks"]],
            "full": [2 * x for x in unarmored_arm],
            "half": unarmored_arm,
            "rooted_levels": [max(1, int(p["level"])) for p in unarmored_cfg["rooted"]["perks"]],
            "rooted": [int(x) for x in unarmored_cfg["rooted"]["dr_er"]],
        },
        "npc_balance": {
            "perk_count": len(npc_balance_cfg["perks"]),
        },
    }


def _count_manifest(mod: ModInfo) -> dict[str, int]:
    """Compute shipped INI and ESL counts from active configs so manifest headers never drift."""
    robco_inis = 0
    for renderer in mod.renderers_dir.rglob("*.py"):
        if renderer.name.startswith("_"):
            continue
        cfg_path = mod.configs_dir / renderer.relative_to(mod.renderers_dir).with_suffix(".yml")
        if cfg_path.is_file() and not load_config(cfg_path).get("enabled", True):
            continue
        robco_inis += 1
    static_inis = 1 if (mod.root / "F4SE" / "Plugins" / "DirectHit.ini").is_file() else 0

    core_esps = 0
    opt_esps = 0
    for yml in mod.esp_configs_dir.glob("*.yml"):
        if not load_config(yml).get("enabled", True):
            continue
        if "_Core_" in yml.stem:
            core_esps += 1
        elif "_Opt_" in yml.stem:
            opt_esps += 1
    return {
        "ini_count": robco_inis + static_inis,
        "core_esp_count": core_esps,
        "opt_esp_count": opt_esps,
        "esp_count": core_esps + opt_esps,
    }


def build_context(mod: ModInfo, _shared: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Load live NHWR calibers, energy/exotic tiers, PA durability, DirectHit, and perk data."""
    ammo_cfg = load_config(mod.configs_dir / "ammo" / "NHWR" / "ammo.yml")
    ammo_formula = resolve_ammo_formula(ammo_cfg)
    ammo_transformed = transform_ammo_config(ammo_cfg)
    weapon_ctx = load_weapon_context()
    exotics_cfg = load_config(mod.configs_dir / "weapon" / "NHWR" / "weapons_exotics.yml")
    pa_cfg = load_config(mod.configs_dir / "armor" / "NHWR" / "power_armor_health.yml")
    outfits_cfg = load_config(mod.configs_dir / "armor" / "NHWR" / "armored_outfits.yml")
    spread_cfg = load_config(mod.configs_dir / "aimModel" / "NHWR" / "shotgun_spread.yml")

    exotic_by_name = {entry["name"]: entry for entry in exotics_cfg["entries"]}
    gauss_base = int(exotic_by_name["Gauss Rifle"]["attack_damage"])
    spread_entry = spread_cfg["sections"][0]["entries"][0]
    spread_min = float(spread_entry["min_cone_degrees"])
    spread_max = float(spread_entry["max_cone_degrees"])

    return {
        "ammo_formula": ammo_formula,
        "weapon": {
            "ammo": weapon_ctx.ammo,
            "base": weapon_ctx.base,
            "tier": weapon_ctx.tier,
            "total": weapon_ctx.total,
            "gauss_base": gauss_base,
            "gauss_total": weapon_ctx.ammo["2mm_ec"] + gauss_base,
            "50bmg_total": weapon_ctx.ammo["50bmg"] + weapon_ctx.base["rifle"],
            "flamer": int(exotic_by_name["Flamer"]["typed_damage"]["energy"]),
            "cryolator": int(exotic_by_name["Cryolator"]["typed_damage"]["energy"]),
            "junk_jet": int(exotic_by_name["Junk Jet"]["attack_damage"]),
            "acid_soaker": int(exotic_by_name["[Nuka-World] Acid Soaker"]["typed_damage"]["poison"]),
        },
        "pa": {s["name"].lower(): float(s["health_mult"]) for s in pa_cfg["slots"]},
        "directhit": _load_directhit_ini(mod),
        "spread": {
            "min": spread_min,
            "max": spread_max,
            "ads": round(spread_min * 0.75, 1),
        },
        "armored_outfit_count": sum(len(g["armors"]) for g in outfits_cfg["groups"]),
        "manifest": _count_manifest(mod),
        "esp": _load_esp_context(mod),
        "groups": {},
        "tables": {
            "nhwr_calibers": _build_caliber_table(ammo_transformed, ammo_formula),
        },
    }
