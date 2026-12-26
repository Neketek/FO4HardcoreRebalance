"""Live documentation context builder for Neketek Hardcore Health Rebalance (NHHR)."""

from __future__ import annotations

from typing import Any

from src.common.docs_format import fmt_series
from src.common.paths import ModInfo
from src.common.robco import format_human_range, load_config

_SECTION_TITLES = {
    "2. HUMANS & GHOULS (BASE GAME + MOD-ADDED HUMANOID RACES)": "Humanoids & Super Mutants",
    "3. SUPER MUTANTS": "Humanoids & Super Mutants",
    "4. WASTELAND ANIMALS & APEX CREATURES": "Wasteland Animals & Apex Creatures",
    "5. INSECTS & ARACHNIDS": "Insects, Arachnids & Mirelurks",
    "6. MIRELURKS": "Insects, Arachnids & Mirelurks",
    "7. SYNTHS, ROBOTS, TURRETS & VERTIBIRDS": "Synths, Robots, Turrets & Vertibirds",
    "8. DLC AUTOMATRON (DLCRobot.esm)": "DLC — Automatron",
    "9. DLC FAR HARBOR (DLCCoast.esm)": "DLC — Far Harbor",
    "10. DLC NUKA-WORLD (DLCNukaWorld.esm)": "DLC — Nuka-World",
    "11. SPECIAL NPC OVERRIDES & PLAYER (MUST REMAIN LAST)": "Special NPCs & Bosses",
}

_ENTRY_SUFFIXES = {
    "Super Mutants": " *(stacks with worn Super Mutant armor)*",
    "Synth Gen 1": " *(stacks with worn Synth armor)*",
    "Synth Gen 2 (includes Nick Valentine & DiMA)": " *(stacks with worn Synth armor)*",
    "Synth Coursers (augmented Gen-3 humans)": " *(incl. CompanionX6-88 & Chase; stacks with Courser Uniform)*",
}

_ENTRY_LABELS = {
    "Standard Mirelurks (Softshell, Razorclaw, Killclaw)": "Mirelurks (Standard)",
    "Synth Gen 2 (includes Nick Valentine & DiMA)": "Synth Gen 2 (incl. Nick & DiMA)",
    "Turrets (Workshop / Settlement)": "Turrets (Workshop)",
    "Create-a-Bot Handys (Automatron)": "Create-a-Bot Handys",
    "Synth Gorillas (Institute / Workshop)": "Synth Gorillas",
    "Synth Coursers (augmented Gen-3 humans)": "Synth Coursers",
    "Lorenzo Cabot (artifact-enhanced)": "Lorenzo Cabot",
    "Shipbreaker (Far Harbor unique Fog Crawler boss)": "Shipbreaker (Far Harbor)",
    "The Red Death (Far Harbor tiny Mirelurk)": "The Red Death (Far Harbor)",
}


def shared_context(mod: ModInfo) -> dict[str, Any]:
    """Export NHHR limb multipliers and survivability perk bounds for cross-mod docs."""
    limbs_cfg = load_config(mod.esp_configs_dir / "NHHR_Opt_Limbs.yml")
    lw_cfg = load_config(mod.esp_configs_dir / "NHHR_Core_Perk_LoneWanderer.yml")
    lg_cfg = load_config(mod.esp_configs_dir / "NHHR_Opt_Perk_LifeGiver.yml")

    lg_per_rank = int(lg_cfg["hp_bonus_per_rank"])
    return {
        "limbs": {
            "head": float(limbs_cfg["head_min"]),
            "eye": float(limbs_cfg["special_eye_min"]),
            "body": float(limbs_cfg["body_min"]),
            "limb": float(limbs_cfg["limb"]),
        },
        "lg_hp": [lg_per_rank * (i + 1) for i in range(len(lg_cfg["ranks"]))],
        "lw_hp": [int(r["hp"]) for r in lw_cfg["ranks"]],
        "lw_cw": [int(r["carry"]) for r in lw_cfg["ranks"]],
    }


def _build_race_groups(
    npcs_cfg: dict[str, Any],
    *,
    player_base: int,
    end_mult: int,
    player_1_end: int,
    player_10_end: int,
    player_max: int,
    lg_hp: list[int],
    lw_hp: list[int],
    dog_bonus_max: int,
    dog_total: int,
) -> list[dict[str, Any]]:
    grouped: dict[str, list[str]] = {
        "Player": [
            f"**Formula:** {player_base} + (END * {end_mult}) + Perks (0 HP per level-up)",
            f"**Base Range:** {player_1_end} HP (1 END) to {player_10_end} HP (10 END)",
            f"**With Life Giver (Opt ESL):** {fmt_series(lg_hp, '+', ' / ')} HP (up to {player_max} HP at 10 END)",
            f"**With Lone Wanderer (Core ESL):** {fmt_series(lw_hp, '+', ' / ')} HP while solo",
        ]
    }
    for sec in npcs_cfg["sections"]:
        group_name = _SECTION_TITLES.get(sec["title"], sec["title"])
        bucket = grouped.setdefault(group_name, [])
        for entry in sec["entries"]:
            if not entry.get("enabled", True):
                continue
            raw_name = entry["name"]
            label = _ENTRY_LABELS.get(raw_name, raw_name)
            hp_str = format_human_range(entry["hp"])
            dr_str = format_human_range(entry["dr"])
            er_str = format_human_range(entry["er"])
            if raw_name == "Dogmeat":
                hp_display = f"{hp_str} HP (+{dog_bonus_max} HP at Lv 50 via NHHR_Core_Companions.esp = {dog_total} HP)"
            else:
                hp_display = f"{hp_str} HP"
            suffix = _ENTRY_SUFFIXES.get(raw_name, "")
            bucket.append(f"**{label}:** {hp_display} | {dr_str} DR | {er_str} ER{suffix}")
    return [{"title": k, "items": v} for k, v in grouped.items()]


def build_context(mod: ModInfo, shared: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Load live NHHR ESP values and race HP/DR/ER reference groups."""
    nhhr_shared = shared["nhhr"]
    npcs_cfg = load_config(mod.configs_dir / "npc" / "NHHR" / "npcs.yml")
    races_cfg = load_config(mod.configs_dir / "race" / "NHHR" / "races.yml")
    gmst_cfg = load_config(mod.esp_configs_dir / "NHHR_Core_GMST.yml")
    comp_cfg = load_config(mod.esp_configs_dir / "NHHR_Core_Companions.yml")
    lw_cfg = load_config(mod.esp_configs_dir / "NHHR_Core_Perk_LoneWanderer.yml")
    lg_cfg = load_config(mod.esp_configs_dir / "NHHR_Opt_Perk_LifeGiver.yml")
    medic_cfg = load_config(mod.esp_configs_dir / "NHHR_Opt_Perk_Medic.yml")

    gmst_map = {g["edid"]: float(g["value"]) for g in gmst_cfg["gmsts"]}
    player_base = int(npcs_cfg["player"]["hp"])
    end_mult = int(gmst_map["fAVDHealthStartEndMult"])
    lg_hp = nhhr_shared["lg_hp"]
    lw_hp = nhhr_shared["lw_hp"]
    lw_cw = nhhr_shared["lw_cw"]
    lw_levels = [max(1, int(r["level"])) for r in lw_cfg["ranks"]]
    lg_levels = [max(1, int(r["perk"]["level"])) for r in lg_cfg["ranks"]]

    player_1_end = player_base + end_mult
    player_10_end = player_base + 10 * end_mult
    player_max = player_10_end + lg_hp[-1]

    dog_per_tier = int(comp_cfg["dogmeat_health"]["hp_per_tier"])
    dog_tiers = [dog_per_tier * (i + 1) for i in range(5)]
    dog_bonus_max = dog_tiers[-1]
    dog_base = next(
        (int(e["hp"]) for s in npcs_cfg["sections"] for e in s["entries"] if e["name"] == "Dogmeat"),
        65,
    )
    dog_total = dog_base + dog_bonus_max

    medic_base_dur = int(medic_cfg["base"]["duration"])
    medic_base_rate = float(medic_cfg["base"]["stimpak_hp_per_second"])
    medic_base_rad_rate = float(medic_cfg["base"]["radaway_rads_per_second"])
    medic_bobble_mult = float(medic_cfg["bobblehead_mult"])
    medic_ranks = [
        {
            "rank": idx,
            "level": max(1, int(r["level"])),
            "heal_pct": int(r["heal_pct"]),
            "rads": int(r["heal_pct"]) * 10,
            "duration": int(r["duration"]),
            "rate": int(r["heal_pct"]) / int(r["duration"]),
        }
        for idx, r in enumerate(medic_cfg["ranks"], start=1)
    ]

    unique_races = {
        race
        for sec in npcs_cfg["sections"]
        for entry in sec["entries"]
        if entry.get("enabled", True)
        for race in entry.get("races", ())
    }

    placeholder_hp = int(races_cfg["placeholder_race"]["hp"])

    return {
        "race_count": len(unique_races),
        "placeholder_hp": placeholder_hp,
        "esp": {
            "gmst": gmst_map,
            "player_base": player_base,
            "end_mult": end_mult,
            "player_1_end": player_1_end,
            "player_10_end": player_10_end,
            "player_max": player_max,
            "dogmeat_tiers": dog_tiers,
            "dogmeat_bonus_max": dog_bonus_max,
            "dogmeat_total": dog_total,
            "lw_hp": lw_hp,
            "lw_cw": lw_cw,
            "lw_levels": lw_levels,
            "lw_ranks": [
                {"rank": i + 1, "level": lw_levels[i], "hp": lw_hp[i], "carry": lw_cw[i]} for i in range(len(lw_hp))
            ],
            "lg_hp": lg_hp,
            "lg_levels": lg_levels,
            "lg_regen": float(lg_cfg["heal_rate_rank3"]),
            "medic_base_pct": int(round(medic_base_rate * medic_base_dur)),
            "medic_base_rads": int(round(medic_base_rad_rate * medic_base_dur)),
            "medic_base_dur": medic_base_dur,
            "medic_base_rate": medic_base_rate,
            "medic_levels": [max(1, int(r["level"])) for r in medic_cfg["ranks"]],
            "medic_bobble_pct": int(round((medic_bobble_mult - 1.0) * 100)),
            "medic_bobble_mult": medic_bobble_mult,
            "medic_ranks": medic_ranks,
            "limbs": nhhr_shared["limbs"],
        },
        "groups": {
            "nhhr_races": _build_race_groups(
                npcs_cfg,
                player_base=player_base,
                end_mult=end_mult,
                player_1_end=player_1_end,
                player_10_end=player_10_end,
                player_max=player_max,
                lg_hp=lg_hp,
                lw_hp=lw_hp,
                dog_bonus_max=dog_bonus_max,
                dog_total=dog_total,
            ),
        },
        "tables": {},
    }
