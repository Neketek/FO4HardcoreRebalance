"""Live documentation context builder for Neketek Hardcore Weapon Rebalance Patches (NHWRP)."""

from __future__ import annotations

from typing import Any

from src.common.ammo import resolve_ammo_formula, transform_ammo_config
from src.common.docs_format import fmt_comma
from src.common.paths import ModInfo
from src.common.robco import load_config
from src.common.weapons import load_weapon_context


def _build_munitions_table(
    mun_ammo: dict[str, Any],
    mun_formula: dict[str, Any],
) -> tuple[dict[str, Any], list[tuple[int, int, str, str, int, int]]]:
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
    all_rows = [[label, fmt_comma(ke), fmt_comma(dmg)] for _, _, _, label, ke, dmg in firearm_rows]
    all_rows.extend([[label, fmt_comma(ke), fmt_comma(dmg)] for label, ke, dmg in special_rows])
    table = {
        "columns": ["Caliber", "KE (J)", "Ammo Damage"],
        "align": ["l", "r", "r"],
        "rows": all_rows,
    }
    return table, firearm_rows


def _build_shotgun_spread_table(spread_cfg: dict[str, Any]) -> dict[str, Any]:
    rows: list[list[str]] = []
    for sec in spread_cfg["sections"]:
        mod_title = sec["title"].rsplit(" (", 1)[0]
        for entry in sec["entries"]:
            plugin = entry["aim_models"][0].split("|", 1)[0]
            min_c = float(entry["min_cone_degrees"])
            max_c = float(entry["max_cone_degrees"])
            orig = entry.get("note", "").split("->")[0].strip()
            cone_str = f"{orig} deg -> {min_c:.1f}/{max_c:.1f} deg" if orig else f"{min_c:.1f}/{max_c:.1f} deg"
            rows.append([mod_title, f"{entry['name']} ({plugin})", cone_str, f"{min_c * 0.75:.1f} deg"])
    return {
        "columns": ["Mod", "Aim Model (Plugin)", "Cone Min/Max (Orig -> Mod)", "ADS (0.75x)"],
        "align": ["l", "l", "l", "r"],
        "rows": rows,
    }


def build_context(mod: ModInfo, _shared: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Load live NHWRP Munitions calibers, energy tiers, custom shotgun spreads, and outfits."""
    mun_ammo_cfg = load_config(mod.configs_dir / "ammo" / "NHWRP" / "munitions_ammo.yml")
    mun_formula = resolve_ammo_formula(mun_ammo_cfg)
    mun_ammo = transform_ammo_config(mun_ammo_cfg)
    mun_energy_cfg = load_config(mod.configs_dir / "weapon" / "z_NHWRP" / "munitions_energy.yml")
    mun_ctx = load_weapon_context(extra_tiers=mun_energy_cfg.get("energy_tiers"))
    spread_cfg = load_config(mod.configs_dir / "aimModel" / "NHWRP" / "degenerate_dak_shotgun_spread.yml")
    outfits_cfg = load_config(mod.configs_dir / "armor" / "NHWRP" / "degenerate_dak_armored_outfits.yml")

    munitions_table, firearm_rows = _build_munitions_table(mun_ammo, mun_formula)
    outfit_items = [
        f"**{g['name']}** (`{g['armors'][0].split('|', 1)[0]}`): {g['note']}" for g in outfits_cfg["groups"]
    ]

    return {
        "munitions": {
            "ammo_count": len(munitions_table["rows"]),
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
            "nhwrp_shotgun_spread": _build_shotgun_spread_table(spread_cfg),
        },
    }
