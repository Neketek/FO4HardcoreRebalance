"""Shared Jinja2 documentation renderer producing 1-to-1 README.txt and NEXUS_DESCRIPTION.bbcode.txt.

Each active mod defines ``mods/<ModSlug>/src/configs/docs.yml`` containing its prose,
installation/incompatibility/recommendation blocks, and technical detail layout. Shared author
messaging is loaded from root ``authors_note.yml``, and live balance values/tables (61-race HP/DR/ER,
ballistic calibers, energy/plasma tiers, PA durability, perks, Munitions tables, shotgun spreads,
and armored outfits) are pulled directly as raw data from the mod's YAML configs and formatted
in Jinja2 templates/filters so data stays pure data and formatting stays in the presentation layer.
"""

from __future__ import annotations

import configparser
from dataclasses import dataclass
from pathlib import Path
import re
import textwrap
from typing import Any

import jinja2

from src.common.ammo import resolve_ammo_formula, transform_ammo_config
from src.common.balance import load_ammo_formula, load_balance_basis, load_weapon_base
from src.common.paths import REPO_ROOT, ModInfo, resolve_mods
from src.common.robco import format_human_range, load_config
from src.common.weapons import load_weapon_context

DOCS_TEMPLATES_DIR = REPO_ROOT / "src" / "templates" / "docs"
AUTHORS_NOTE_PATH = REPO_ROOT / "authors_note.yml"

_CODE_RE = re.compile(r"`([^`]+)`")
_LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")
_BOLD_RE = re.compile(r"\*\*([^\n*]+?)\*\*")
_ITALIC_RE = re.compile(r"(?<![\w*])\*(?!\s)([^\n*]+?)(?<!\s)\*(?![\w*])")


@dataclass(frozen=True)
class DocsOutput:
    mod: ModInfo
    readme_path: Path
    nexus_path: Path
    readme_ok: bool
    nexus_ok: bool


def _replace_inline(text: str, *, mode: str) -> str:
    """Convert lightweight Markdown inline markup to plain text or Nexus BBCode.

    Supported inline forms:
      - `` `code` `` -> plain ``code`` | BBCode ``[code]code[/code]``
      - ``[label](https://...)`` -> plain ``label`` | BBCode ``[url=...]label[/url]``
      - ``**bold**`` -> plain ``bold`` | BBCode ``[b]bold[/b]``
      - ``*italic*`` -> plain ``italic`` | BBCode ``[i]italic[/i]`` (leaves math ``a * b`` intact)
    """
    code_tokens: list[str] = []

    def _stash_code(match: re.Match[str]) -> str:
        inner = match.group(1)
        idx = len(code_tokens)
        code_tokens.append(f"[code]{inner}[/code]" if mode == "bbcode" else inner)
        return f"\x00CODE{idx}\x00"

    out = _CODE_RE.sub(_stash_code, str(text))
    if mode == "bbcode":
        out = _LINK_RE.sub(r"[url=\2]\1[/url]", out)
        out = _BOLD_RE.sub(r"[b]\1[/b]", out)
        out = _ITALIC_RE.sub(r"[i]\1[/i]", out)
    else:
        out = _LINK_RE.sub(r"\1", out)
        out = _BOLD_RE.sub(r"\1", out)
        out = _ITALIC_RE.sub(r"\1", out)

    for idx, token in enumerate(code_tokens):
        out = out.replace(f"\x00CODE{idx}\x00", token)
    return out


def format_plain(text: str) -> str:
    """Render inline Markdown to clean plain text for README.txt."""
    return _replace_inline(text, mode="plain")


def format_bbcode(text: str) -> str:
    """Render inline Markdown to Nexus Mods BBCode."""
    return _replace_inline(text, mode="bbcode")


def wrap_plain(
    text: str,
    width: int = 100,
    *,
    initial_indent: str = "",
    subsequent_indent: str = "",
) -> str:
    """Format inline Markdown to plain text and word-wrap while preserving explicit newlines."""
    plain = format_plain(text)
    paragraphs = plain.split("\n")
    wrapped: list[str] = []
    for idx, para in enumerate(paragraphs):
        cur_initial = initial_indent if idx == 0 else subsequent_indent
        if not para.strip():
            wrapped.append("")
            continue
        wrapped.append(
            textwrap.fill(
                para,
                width=width,
                initial_indent=cur_initial,
                subsequent_indent=subsequent_indent,
                break_long_words=False,
                break_on_hyphens=False,
            )
        )
    return "\n".join(wrapped)


def format_ascii_table(table: dict[str, Any]) -> str:
    """Format a structured table dict into a column-aligned ASCII pipe table."""
    columns = [format_plain(str(c)) for c in table["columns"]]
    rows = [[format_plain(str(cell)) for cell in row] for row in table["rows"]]
    aligns = list(table.get("align", [])) + ["l"] * len(columns)

    widths = [len(col) for col in columns]
    for row in rows:
        for idx, cell in enumerate(row):
            if idx < len(widths):
                widths[idx] = max(widths[idx], len(cell))

    def _pad(val: str, width: int, align: str) -> str:
        return val.rjust(width) if align == "r" else val.ljust(width)

    header = "| " + " | ".join(_pad(col, widths[i], "l") for i, col in enumerate(columns)) + " |"
    sep_cells: list[str] = []
    for i, w in enumerate(widths):
        if aligns[i] == "r":
            sep_cells.append("-" * (w + 1) + ":")
        else:
            sep_cells.append("-" * (w + 2))
    separator = "|" + "|".join(sep_cells) + "|"
    body = ["| " + " | ".join(_pad(row[i], widths[i], aligns[i]) for i in range(len(columns))) + " |" for row in rows]
    return "\n".join([header, separator, *body])


# ---------------------------------------------------------------------------
# Presentation filters (keep numeric/list data pure in Python & YAML)
# ---------------------------------------------------------------------------


def fmt_num(val: int | float) -> str:
    """Format an integer-valued float as '160' and fractional floats cleanly as '2.5'."""
    if isinstance(val, int) or float(val).is_integer():
        return str(int(val))
    return f"{float(val):g}"


def fmt_comma(val: int | float) -> str:
    """Format an integer with thousands separators (e.g. 1200 -> '1,200')."""
    return f"{int(round(float(val))):,}"


def fmt_fixed(val: int | float, decimals: int = 1) -> str:
    """Format a number to a fixed decimal width (e.g. 3 -> '3.0')."""
    return f"{float(val):.{decimals}f}"


def fmt_mult(val: int | float, decimals: int | None = None) -> str:
    """Format a multiplier (e.g. 2.5 -> '2.5x'; pass decimals=1 to force '1.0x')."""
    if decimals is not None:
        return f"{float(val):.{decimals}f}x"
    return f"{fmt_num(val)}x"


def fmt_series(
    values: list[int | float],
    prefix: str = "",
    sep: str = "/",
    suffix: str = "",
    item_suffix: str = "",
) -> str:
    """Join a numeric progression into a formatted string (e.g. [20, 40, 60] -> '+20 / +40 / +60')."""
    return sep.join(f"{prefix}{fmt_num(v)}{item_suffix}" for v in values) + suffix


def fmt_span(
    values: list[int | float],
    prefix: str = "",
    sep: str = "-",
    suffix: str = "",
    second_prefix: str = "",
) -> str:
    """Format first..last bounds of a numeric list (e.g. [100..200] -> '+100-200%')."""
    lo, hi = values[0], values[-1]
    return f"{prefix}{fmt_num(lo)}{sep}{second_prefix}{fmt_num(hi)}{suffix}"


# ---------------------------------------------------------------------------
# Live config data loaders (pure structured data; no display formatting baked in)
# ---------------------------------------------------------------------------


def _load_authors_note() -> dict[str, Any]:
    return load_config(AUTHORS_NOTE_PATH)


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


def _load_shared_nhhr_data() -> dict[str, Any]:
    """Load shared NHHR reference values (limbs & survivability perks) usable across all mods."""
    nhhr = resolve_mods(["NHHR"])[0]
    limbs_cfg = load_config(nhhr.esp_configs_dir / "NHHR_Opt_Limbs.yml")
    lw_cfg = load_config(nhhr.esp_configs_dir / "NHHR_Core_Perk_LoneWanderer.yml")
    lg_cfg = load_config(nhhr.esp_configs_dir / "NHHR_Opt_Perk_LifeGiver.yml")

    lg_per_rank = int(lg_cfg["hp_bonus_per_rank"])
    lg_hp = [lg_per_rank * (i + 1) for i in range(len(lg_cfg["ranks"]))]
    lw_hp = [int(r["hp"]) for r in lw_cfg["ranks"]]
    lw_cw = [int(r["carry"]) for r in lw_cfg["ranks"]]
    return {
        "limbs": {
            "head": float(limbs_cfg["head_min"]),
            "eye": float(limbs_cfg["special_eye_min"]),
            "body": float(limbs_cfg["body_min"]),
            "limb": float(limbs_cfg["limb"]),
        },
        "lg_hp": lg_hp,
        "lw_hp": lw_hp,
        "lw_cw": lw_cw,
    }


def _build_nhhr_context(mod: ModInfo, shared_nhhr: dict[str, Any]) -> dict[str, Any]:
    npcs_cfg = load_config(mod.configs_dir / "npc" / "NHHR" / "npcs.yml")
    gmst_cfg = load_config(mod.esp_configs_dir / "NHHR_Core_GMST.yml")
    comp_cfg = load_config(mod.esp_configs_dir / "NHHR_Core_Companions.yml")
    lw_cfg = load_config(mod.esp_configs_dir / "NHHR_Core_Perk_LoneWanderer.yml")
    lg_cfg = load_config(mod.esp_configs_dir / "NHHR_Opt_Perk_LifeGiver.yml")
    medic_cfg = load_config(mod.esp_configs_dir / "NHHR_Opt_Perk_Medic.yml")

    gmst_map = {g["edid"]: float(g["value"]) for g in gmst_cfg["gmsts"]}
    player_base = int(npcs_cfg["player"]["hp"])
    end_mult = int(gmst_map["fAVDHealthStartEndMult"])
    lg_hp = shared_nhhr["lg_hp"]
    lw_hp = shared_nhhr["lw_hp"]
    lw_cw = shared_nhhr["lw_cw"]
    lw_levels = [max(1, int(r["level"])) for r in lw_cfg["ranks"]]
    lg_levels = [max(1, int(r["perk"]["level"])) for r in lg_cfg["ranks"]]

    player_1_end = player_base + end_mult
    player_10_end = player_base + 10 * end_mult
    player_max = player_10_end + lg_hp[-1]

    dog_per_tier = int(comp_cfg["dogmeat_health"]["hp_per_tier"])
    dog_tiers = [dog_per_tier * (i + 1) for i in range(5)]
    dog_bonus_max = dog_tiers[-1]
    dog_base = 65
    for sec in npcs_cfg["sections"]:
        for entry in sec["entries"]:
            if entry["name"] == "Dogmeat":
                dog_base = int(entry["hp"])
                break
    dog_total = dog_base + dog_bonus_max

    medic_base_dur = int(medic_cfg["base"]["duration"])
    medic_base_rate = float(medic_cfg["base"]["stimpak_hp_per_second"])
    medic_base_rad_rate = float(medic_cfg["base"]["radaway_rads_per_second"])
    medic_base_pct = int(round(medic_base_rate * medic_base_dur))
    medic_base_rads = int(round(medic_base_rad_rate * medic_base_dur))
    medic_bobble_mult = float(medic_cfg["bobblehead_mult"])
    medic_bobble_pct = int(round((medic_bobble_mult - 1.0) * 100))
    medic_levels = [max(1, int(r["level"])) for r in medic_cfg["ranks"]]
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

    # Build live 61-race groups directly from npcs.yml.
    section_titles = {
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
    entry_suffixes = {
        "Super Mutants": " *(stacks with worn Super Mutant armor)*",
        "Synth Gen 1": " *(stacks with worn Synth armor)*",
        "Synth Gen 2 (includes Nick Valentine & DiMA)": " *(stacks with worn Synth armor)*",
        "Synth Coursers (augmented Gen-3 humans)": " *(incl. CompanionX6-88; stacks with Courser Uniform)*",
    }
    entry_labels = {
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

    grouped: dict[str, list[str]] = {
        "Player": [
            f"**Formula:** {player_base} + (END * {end_mult}) + Perks (0 HP per level-up)",
            f"**Base Range:** {player_1_end} HP (1 END) to {player_10_end} HP (10 END)",
            f"**With Life Giver (Opt ESL):** {fmt_series(lg_hp, '+', ' / ')} HP (up to {player_max} HP at 10 END)",
            f"**With Lone Wanderer (Core ESL):** {fmt_series(lw_hp, '+', ' / ')} HP while solo",
        ]
    }
    for sec in npcs_cfg["sections"]:
        group_name = section_titles.get(sec["title"], sec["title"])
        bucket = grouped.setdefault(group_name, [])
        for entry in sec["entries"]:
            if not entry.get("enabled", True):
                continue
            raw_name = entry["name"]
            label = entry_labels.get(raw_name, raw_name)
            hp_str = format_human_range(entry["hp"])
            dr_str = format_human_range(entry["dr"])
            er_str = format_human_range(entry["er"])
            if raw_name == "Dogmeat":
                hp_display = f"{hp_str} HP (+{dog_bonus_max} HP at Lv 50 via NHHR_Core_Companions.esp = {dog_total} HP)"
            else:
                hp_display = f"{hp_str} HP"
            suffix = entry_suffixes.get(raw_name, "")
            bucket.append(f"**{label}:** {hp_display} | {dr_str} DR | {er_str} ER{suffix}")

    return {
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
            "medic_base_pct": medic_base_pct,
            "medic_base_rads": medic_base_rads,
            "medic_base_dur": medic_base_dur,
            "medic_base_rate": medic_base_rate,
            "medic_levels": medic_levels,
            "medic_bobble_pct": medic_bobble_pct,
            "medic_bobble_mult": medic_bobble_mult,
            "medic_ranks": medic_ranks,
            "limbs": shared_nhhr["limbs"],
        },
        "groups": {
            "nhhr_races": [{"title": k, "items": v} for k, v in grouped.items()],
        },
        "tables": {},
    }


def _build_nhwr_context(mod: ModInfo) -> dict[str, Any]:
    ammo_cfg = load_config(mod.configs_dir / "ammo" / "NHWR" / "ammo.yml")
    ammo_formula = resolve_ammo_formula(ammo_cfg)
    ammo_transformed = transform_ammo_config(ammo_cfg)
    weapon_ctx = load_weapon_context()
    exotics_cfg = load_config(mod.configs_dir / "weapon" / "NHWR" / "weapons_exotics.yml")
    pa_cfg = load_config(mod.configs_dir / "armor" / "NHWR" / "power_armor_health.yml")
    outfits_cfg = load_config(mod.configs_dir / "armor" / "NHWR" / "armored_outfits.yml")
    spread_cfg = load_config(mod.configs_dir / "aimModel" / "NHWR" / "shotgun_spread.yml")
    dh = _load_directhit_ini(mod)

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

    source_labels = {
        "Fallout4.esm": "Vanilla",
        "DLCCoast.esm": "DLC (FH)",
        "DLCNukaWorld.esm": "DLC (NW)",
        "DLCRobot.esm": "DLC (Auto)",
    }
    name_overrides = {
        "12 Gauge Shotgun Shell": "12 Gauge",
        "2mm Electromagnetic Cartridge": "2mm EC (Gauss)",
        "DLCCoast - .45-70 Round": ".45-70 Round",
        "DLCCoast - Harpoon": "Harpoon",
        "DLCNukaWorld - 7.62x39mm Handmade Round": "7.62mm Round",
    }
    caliber_entries: list[dict[str, Any]] = []
    for sec in ammo_transformed["sections"]:
        for entry in sec["entries"]:
            if not entry.get("id"):
                continue
            plugin = entry["ammos"][0].split("|", 1)[0]
            source = source_labels.get(plugin, plugin)
            base_name = name_overrides.get(entry["name"], entry["name"])
            mult = float(entry.get("damage_mult", ammo_formula["damage_mult"]))
            label = f"{base_name} (x{mult:g})" if mult != 1.0 else base_name
            caliber_entries.append(
                {
                    "source": source,
                    "label": label,
                    "ke": int(entry["ke_joules"]),
                    "damage": int(entry["damage"]),
                }
            )
    caliber_entries.sort(key=lambda e: (e["damage"], e["ke"]))
    caliber_table = {
        "columns": ["Source", "Caliber", "KE (J)", "Ammo Damage"],
        "align": ["l", "l", "r", "r"],
        "rows": [[e["source"], e["label"], fmt_comma(e["ke"]), fmt_comma(e["damage"])] for e in caliber_entries],
    }

    exotic_by_name = {entry["name"]: entry for entry in exotics_cfg["entries"]}
    pa_slots = {s["name"].lower(): float(s["health_mult"]) for s in pa_cfg["slots"]}
    armored_outfit_count = sum(len(g["armors"]) for g in outfits_cfg["groups"])

    xp_map = {g["edid"]: float(g["value"]) for g in xp_cfg["gmsts"]}
    exp_mult = float(exp_scale_cfg["perk"]["explosive_mult"])
    frag_scaled = int(round(150 * exp_mult))
    demo_max_mult = float(explosives_cfg["demolition_expert"]["ranks"][-1]["damage"])
    frag_demo_max = int(round(frag_scaled * demo_max_mult))

    iron_fist = melee_cfg["families"][0]
    big_leagues = melee_cfg["families"][1]
    npc_melee_map = {p["edid"]: p for p in npc_melee_cfg["perks"]}
    npc_melee_dmgs = [
        int(round((npc_melee_map[edid]["dmg_mult"] - 1) * 100))
        for edid in ("NHWR_NPCMelee_Human", "NHWR_NPCMelee_Synth", "NHWR_NPCMelee_SuperMutant")
    ]
    unarmored_arm = [int(x) for x in unarmored_cfg["unarmored_magnitudes"]]
    unarmored_unarm = [2 * x for x in unarmored_arm]
    rooted_vals = [int(x) for x in unarmored_cfg["rooted"]["dr_er"]]

    gs_ranks = ranged_cfg["families"][0]["ranks"]
    rf_ranks = ranged_cfg["families"][1]["ranks"]
    ninja_ranks = stealth_cfg["ninja"]["ranks"]
    sandman_ranks = stealth_cfg["mister_sandman"]["ranks"]
    bm_ranks = combat_cfg["bloody_mess"]["ranks"]
    bw_ranks = combat_cfg["seducers"][0]["ranks"]
    nr_ranks = combat_cfg["nerd_rage"]["ranks"]
    demo_ranks = explosives_cfg["demolition_expert"]["ranks"]

    spread_entry = spread_cfg["sections"][0]["entries"][0]
    spread_min = float(spread_entry["min_cone_degrees"])
    spread_max = float(spread_entry["max_cone_degrees"])
    spread_ads = round(spread_min * 0.75, 1)

    return {
        "ammo_formula": ammo_formula,
        "weapon": {
            "ammo": weapon_ctx.ammo,
            "base": weapon_ctx.base,
            "tier": weapon_ctx.tier,
            "total": weapon_ctx.total,
            "gauss_base": int(exotic_by_name["Gauss Rifle"]["attack_damage"]),
            "gauss_total": weapon_ctx.ammo["2mm_ec"] + int(exotic_by_name["Gauss Rifle"]["attack_damage"]),
            "50bmg_total": weapon_ctx.ammo["50bmg"] + weapon_ctx.base["rifle"],
            "flamer": int(exotic_by_name["Flamer"]["typed_damage"]["energy"]),
            "cryolator": int(exotic_by_name["Cryolator"]["typed_damage"]["energy"]),
            "junk_jet": int(exotic_by_name["Junk Jet"]["attack_damage"]),
            "acid_soaker": int(exotic_by_name["[Nuka-World] Acid Soaker"]["typed_damage"]["poison"]),
        },
        "pa": pa_slots,
        "directhit": dh,
        "spread": {
            "min": spread_min,
            "max": spread_max,
            "ads": spread_ads,
        },
        "armored_outfit_count": armored_outfit_count,
        "esp": {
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
                "frag_demo_max": frag_demo_max,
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
                "full": unarmored_unarm,
                "half": unarmored_arm,
                "rooted_levels": [max(1, int(p["level"])) for p in unarmored_cfg["rooted"]["perks"]],
                "rooted": rooted_vals,
            },
        },
        "groups": {},
        "tables": {
            "nhwr_calibers": caliber_table,
        },
    }


def _build_nhwrp_context(mod: ModInfo) -> dict[str, Any]:
    mun_ammo_cfg = load_config(mod.configs_dir / "ammo" / "NHWRP" / "munitions_ammo.yml")
    mun_formula = resolve_ammo_formula(mun_ammo_cfg)
    mun_ammo = transform_ammo_config(mun_ammo_cfg)
    mun_energy_cfg = load_config(mod.configs_dir / "weapon" / "NHWRP" / "munitions_energy.yml")
    mun_ctx = load_weapon_context(extra_tiers=mun_energy_cfg.get("energy_tiers"))
    spread_cfg = load_config(mod.configs_dir / "aimModel" / "NHWRP" / "degenerate_dak_shotgun_spread.yml")
    outfits_cfg = load_config(mod.configs_dir / "armor" / "NHWRP" / "degenerate_dak_armored_outfits.yml")

    firearm_rows: list[tuple[int, int, str, str, int, int]] = []
    special_rows: list[tuple[str, int, int]] = []
    for sec in mun_ammo["sections"]:
        for entry in sec["entries"]:
            dmg = int(entry["damage"])
            ke = int(entry["ke_joules"])
            name = entry["name"]
            if "damage_override" in entry:
                note = f" ({entry['note'].split()[0]})" if entry.get("note") else ""
                special_rows.append((f"{name}{note}", ke, dmg))
            else:
                mult = float(entry.get("damage_mult", mun_formula["damage_mult"]))
                label = f"{name} (x{mult:g})" if mult != 1.0 else name
                firearm_rows.append((dmg, ke, name, label, ke, dmg))

    firearm_rows.sort(key=lambda r: (r[0], r[1]))
    all_mun_rows = [[label, fmt_comma(ke), fmt_comma(dmg)] for _, _, _, label, ke, dmg in firearm_rows]
    all_mun_rows.extend([[label, fmt_comma(ke), fmt_comma(dmg)] for label, ke, dmg in special_rows])

    munitions_table = {
        "columns": ["Caliber", "KE (J)", "Ammo Damage"],
        "align": ["l", "r", "r"],
        "rows": all_mun_rows,
    }

    spread_rows: list[list[str]] = []
    for sec in spread_cfg["sections"]:
        mod_title = sec["title"].rsplit(" (", 1)[0]
        for entry in sec["entries"]:
            plugin = entry["aim_models"][0].split("|", 1)[0]
            min_c = float(entry["min_cone_degrees"])
            max_c = float(entry["max_cone_degrees"])
            orig = entry.get("note", "").split("->")[0].strip()
            cone_str = f"{orig} deg -> {min_c:.1f}/{max_c:.1f} deg" if orig else f"{min_c:.1f}/{max_c:.1f} deg"
            ads_str = f"{min_c * 0.75:.1f} deg"
            spread_rows.append([mod_title, f"{entry['name']} ({plugin})", cone_str, ads_str])

    spread_table = {
        "columns": ["Mod", "Aim Model (Plugin)", "Cone Min/Max (Orig -> Mod)", "ADS (0.75x)"],
        "align": ["l", "l", "l", "r"],
        "rows": spread_rows,
    }

    outfit_items = [
        f"**{g['name']}** (`{g['armors'][0].split('|', 1)[0]}`): {g['note']}" for g in outfits_cfg["groups"]
    ]

    return {
        "munitions": {
            "ammo_count": len(all_mun_rows),
            "min_caliber_name": firearm_rows[0][2],
            "min_caliber_dmg": firearm_rows[0][5],
            "max_caliber_name": firearm_rows[-1][2],
            "max_caliber_dmg": firearm_rows[-1][5],
            "sec_laser": mun_ctx.tier["sec_laser"],
            "rapid_laser": mun_ctx.tier["rapid_laser"],
            "heavy_plasma": mun_ctx.tier["heavy_plasma"],
            "heavy_plasma_total": mun_ctx.total["heavy_plasma"],
        },
        "outfits": {
            "mod_count": len(outfits_cfg["groups"]),
            "item_count": sum(len(g["armors"]) for g in outfits_cfg["groups"]),
            "items": outfit_items,
        },
        "groups": {},
        "tables": {
            "nhwrp_munitions_ammo": munitions_table,
            "nhwrp_shotgun_spread": spread_table,
        },
    }


def _build_live_context(mod: ModInfo) -> dict[str, Any]:
    basis = load_balance_basis()
    shared_nhhr = _load_shared_nhhr_data()
    ctx: dict[str, Any] = {
        "mod": mod,
        "balance": {
            "human_health_min": basis.human_health_min,
            "human_health_max": basis.human_health_max,
            "ammo_formula": load_ammo_formula().as_dict(),
            "weapon_base": load_weapon_base().as_dict(),
        },
        "nhhr": shared_nhhr,
        "groups": {},
        "tables": {},
    }
    if mod.alias == "NHHR":
        ctx.update(_build_nhhr_context(mod, shared_nhhr))
    elif mod.alias == "NHWR":
        ctx.update(_build_nhwr_context(mod))
    elif mod.alias == "NHWRP":
        ctx.update(_build_nhwrp_context(mod))
    return ctx


def _interpolate_node(node: Any, env: jinja2.Environment, ctx: dict[str, Any]) -> Any:
    """Recursively render Jinja2 expressions inside string leaves and expand table_ref / groups_ref."""
    if isinstance(node, str):
        if "{{" not in node and "{%" not in node:
            return node
        return env.from_string(node).render(**ctx)
    if isinstance(node, list):
        return [_interpolate_node(item, env, ctx) for item in node]
    if isinstance(node, dict):
        resolved = {k: _interpolate_node(v, env, ctx) for k, v in node.items()}
        if "table_ref" in resolved:
            ref = str(resolved["table_ref"])
            if ref not in ctx["tables"]:
                raise ValueError(f"Unknown table_ref {ref!r} (available: {sorted(ctx['tables'])})")
            resolved = {**ctx["tables"][ref], **resolved}
        if "groups_ref" in resolved:
            ref = str(resolved["groups_ref"])
            if ref not in ctx["groups"]:
                raise ValueError(f"Unknown groups_ref {ref!r} (available: {sorted(ctx['groups'])})")
            resolved = {**resolved, "groups": ctx["groups"][ref]}
        if "items_ref" in resolved:
            ref = str(resolved["items_ref"])
            parts = ref.split(".")
            cur: Any = ctx
            for part in parts:
                cur = cur[part]
            resolved = {**resolved, "items": list(cur)}
        return resolved
    return node


def _get_docs_jinja_env() -> jinja2.Environment:
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(DOCS_TEMPLATES_DIR)),
        undefined=jinja2.StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    env.filters["plain"] = format_plain
    env.filters["bbcode"] = format_bbcode
    env.filters["wrap_plain"] = wrap_plain
    env.filters["ascii_table"] = format_ascii_table
    env.filters["num"] = fmt_num
    env.filters["comma"] = fmt_comma
    env.filters["fixed"] = fmt_fixed
    env.filters["mult"] = fmt_mult
    env.filters["series"] = fmt_series
    env.filters["span"] = fmt_span
    return env


def _normalize_output(text: str) -> str:
    text = text.replace("\r\n", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def render_mod_docs(mod: ModInfo, *, check: bool = False) -> DocsOutput:
    """Render (or verify) README.txt and NEXUS_DESCRIPTION.bbcode.txt for one mod."""
    docs_cfg_path = mod.configs_dir / "docs.yml"
    if not docs_cfg_path.is_file():
        raise FileNotFoundError(f"Mod documentation config not found: {docs_cfg_path}")

    raw_doc = load_config(docs_cfg_path)
    authors_note = _load_authors_note()
    live_ctx = _build_live_context(mod)
    env = _get_docs_jinja_env()

    doc = _interpolate_node(raw_doc, env, live_ctx)
    note_keys = doc.get("authors_note_sections", [])
    note_paragraphs = [authors_note["sections"][key] for key in note_keys]
    render_ctx = {
        "doc": doc,
        "authors_note_title": authors_note.get("title", "Author's Note"),
        "authors_note_paragraphs": note_paragraphs,
        "github_url": authors_note.get("github_url", ""),
    }

    readme_text = _normalize_output(env.get_template("readme.txt.j2").render(**render_ctx))
    nexus_text = _normalize_output(env.get_template("nexus_description.bbcode.txt.j2").render(**render_ctx))

    readme_path = mod.root / "README.txt"
    nexus_path = mod.root / "NEXUS_DESCRIPTION.bbcode.txt"

    if check:
        readme_ok = (
            readme_path.is_file() and readme_path.read_text(encoding="utf-8").replace("\r\n", "\n") == readme_text
        )
        nexus_ok = nexus_path.is_file() and nexus_path.read_text(encoding="utf-8").replace("\r\n", "\n") == nexus_text
        return DocsOutput(
            mod=mod, readme_path=readme_path, nexus_path=nexus_path, readme_ok=readme_ok, nexus_ok=nexus_ok
        )

    readme_path.write_text(readme_text, encoding="utf-8", newline="\n")
    nexus_path.write_text(nexus_text, encoding="utf-8", newline="\n")
    return DocsOutput(mod=mod, readme_path=readme_path, nexus_path=nexus_path, readme_ok=True, nexus_ok=True)


def render_all_docs(mods: list[ModInfo], *, check: bool = False) -> tuple[int, int]:
    """Render or verify README.txt and NEXUS_DESCRIPTION.bbcode.txt for all given mods."""
    total_files = 0
    failed = 0
    for mod in mods:
        docs_cfg = mod.configs_dir / "docs.yml"
        if not docs_cfg.is_file():
            continue
        res = render_mod_docs(mod, check=check)
        for path, ok in ((res.readme_path, res.readme_ok), (res.nexus_path, res.nexus_ok)):
            total_files += 1
            rel = path.relative_to(REPO_ROOT).as_posix()
            if check:
                status = "OK" if ok else "OUT OF DATE"
                print(f"[{status}] {rel}")
                if not ok:
                    failed += 1
            else:
                print(f"[RENDERED] {rel}")
    return total_files, failed
