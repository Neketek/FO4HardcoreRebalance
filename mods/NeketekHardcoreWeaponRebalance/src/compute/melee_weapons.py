"""Compute playable melee & unarmed weapon base damage from target HTK vs a max-armored human.

Reads weapon HTK targets and NPC perk parameters from src/configs/melee_weapons.compute.config.yml
and the shared combat basis from root balance.yml.

Usage:
  uv run mods/NeketekHardcoreWeaponRebalance/src/compute/melee_weapons.py
  uv run mods/NeketekHardcoreWeaponRebalance/src/compute/melee_weapons.py --human-hp 470 --max-dr 165
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import median
from typing import Any

from tabulate import tabulate

from src.common.balance import (
    DEFAULT_DAMAGE_FACTOR,
    DEFAULT_HUMAN_HEALTH_MAX,
    DEFAULT_MAX_DR,
    DEFAULT_ROUND_STEP,
    DEFAULT_SCALING_EXP,
    calc_fo4_final_damage,
    invert_fo4_raw_damage,
    round_value,
)
from src.common.paths import mod_from_path
from src.common.robco import load_config

DEFAULT_CONFIG = mod_from_path(__file__).configs_dir / "melee_weapons.compute.config.yml"
DEFAULT_JSON_OUT = Path(__file__).resolve().parent / "melee_weapons.json"


def build_melee_weapons_table(
    cfg: dict[str, Any],
    *,
    human_health_max: float = DEFAULT_HUMAN_HEALTH_MAX,
    max_dr: float = DEFAULT_MAX_DR,
    perk_dmg_mult: float | None = None,
    perk_ap: float | None = None,
    factor: float = DEFAULT_DAMAGE_FACTOR,
    exp: float = DEFAULT_SCALING_EXP,
    round_step: int = DEFAULT_ROUND_STEP,
) -> dict[str, Any]:
    p_mult = float(cfg["perk_dmg_mult"]) if perk_dmg_mult is None else perk_dmg_mult
    p_ap = float(cfg["perk_ap"]) if perk_ap is None else perk_ap
    sm_mult = float(cfg["super_mutant_perk_mult"])
    sm_ap = float(cfg["super_mutant_perk_ap"])

    eff_dr = max_dr * (1.0 - p_ap)
    sm_eff_dr = max_dr * (1.0 - sm_ap)
    rows: list[dict[str, Any]] = []
    mults_for_fallback: list[float] = []

    for entry in cfg["weapons"]:
        name = str(entry["name"])
        category = str(entry["category"])
        vanilla_dmg = int(entry["vanilla"])
        target_htk = float(entry["htk"])
        split_energy = bool(entry.get("split_energy", False))
        if target_htk <= 0:
            raise ValueError(f"{name}: target_htk must be > 0, got {target_htk}")

        final_needed = human_health_max / target_htk
        if split_energy:
            half_total_raw = invert_fo4_raw_damage(final_needed / 2.0, eff_dr, factor=factor, exp=exp)
            phys_base = round_value(half_total_raw / p_mult, round_step)
            energy_base = phys_base
            total_base = phys_base + energy_base
            final_per_hit = 2.0 * calc_fo4_final_damage(phys_base * p_mult, eff_dr, factor=factor, exp=exp)
            sm_final = 2.0 * calc_fo4_final_damage(phys_base * sm_mult, sm_eff_dr, factor=factor, exp=exp)
        else:
            total_raw = invert_fo4_raw_damage(final_needed, eff_dr, factor=factor, exp=exp)
            phys_base = round_value(total_raw / p_mult, round_step)
            energy_base = 0
            total_base = phys_base
            final_per_hit = calc_fo4_final_damage(phys_base * p_mult, eff_dr, factor=factor, exp=exp)
            sm_final = calc_fo4_final_damage(phys_base * sm_mult, sm_eff_dr, factor=factor, exp=exp)

        actual_htk = math.ceil(human_health_max / final_per_hit) if final_per_hit > 0 else 0
        sm_htk = math.ceil(human_health_max / sm_final) if sm_final > 0 else 0
        vs_vanilla = round(total_base / vanilla_dmg, 2) if vanilla_dmg > 0 else 0.0
        if category not in ("Auto-Melee",) and "Bare Fists" not in name:
            mults_for_fallback.append(total_base / vanilla_dmg)

        rows.append(
            {
                "name": name,
                "category": category,
                "vanilla_damage": vanilla_dmg,
                "target_htk": target_htk,
                "split_energy": split_energy,
                "phys_base": phys_base,
                "energy_base": energy_base,
                "total_base": total_base,
                "vs_vanilla": vs_vanilla,
                "final_at_basis": round(final_per_hit, 1),
                "htk_at_basis": actual_htk,
                "super_mutant_final": round(sm_final, 1),
                "super_mutant_htk": sm_htk,
            }
        )

    rows.sort(key=lambda r: (r["total_base"], -r["target_htk"], r["name"]))

    return {
        "basis": {
            "human_health_max": human_health_max,
            "max_dr": max_dr,
            "perk_dmg_mult": p_mult,
            "perk_ap": p_ap,
            "effective_dr": round(eff_dr, 2),
            "damage_factor": factor,
            "scaling_exp": exp,
            "round_step": round_step,
            "median_vs_vanilla": round(median(mults_for_fallback), 2) if mults_for_fallback else 0.0,
        },
        "weapons": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute playable melee & unarmed weapon base damage from target HTK.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--human-hp", type=float, default=DEFAULT_HUMAN_HEALTH_MAX)
    parser.add_argument("--max-dr", type=float, default=DEFAULT_MAX_DR)
    parser.add_argument("--perk-mult", type=float, default=None)
    parser.add_argument("--perk-ap", type=float, default=None)
    parser.add_argument("--factor", type=float, default=DEFAULT_DAMAGE_FACTOR)
    parser.add_argument("--exp", type=float, default=DEFAULT_SCALING_EXP)
    parser.add_argument("--round-step", type=int, default=DEFAULT_ROUND_STEP)
    parser.add_argument("--json-out", type=Path, default=DEFAULT_JSON_OUT)
    args = parser.parse_args()

    cfg = load_config(args.config)
    result = build_melee_weapons_table(
        cfg,
        human_health_max=args.human_hp,
        max_dr=args.max_dr,
        perk_dmg_mult=args.perk_mult,
        perk_ap=args.perk_ap,
        factor=args.factor,
        exp=args.exp,
        round_step=args.round_step,
    )

    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")

    b = result["basis"]
    sm_mult = float(cfg["super_mutant_perk_mult"])
    sm_ap = float(cfg["super_mutant_perk_ap"])
    print(
        f"Basis: HumanHP={b['human_health_max']:g} | MaxDR={b['max_dr']:g} | "
        f"HumanNPC={b['perk_dmg_mult']:g}x/{b['perk_ap'] * 100:g}%AP (EffDR={b['effective_dr']:g}) | "
        f"SM={sm_mult:g}x/{sm_ap * 100:g}%AP | round_step={b['round_step']}\n"
    )

    display_rows = [
        {
            "Weapon": r["name"],
            "Category": r["category"],
            "Vanilla": r["vanilla_damage"],
            "Target HTK": f"{r['target_htk']:g}",
            "Base Dmg": f"{r['phys_base']}+{r['energy_base']}E" if r["split_energy"] else str(r["phys_base"]),
            "vs Vanilla": f"{r['vs_vanilla']:.2f}x",
            "Human Final": r["final_at_basis"],
            "Human HTK": r["htk_at_basis"],
            "SM Final": r["super_mutant_final"],
            "SM HTK": r["super_mutant_htk"],
        }
        for r in result["weapons"]
    ]
    print(tabulate(display_rows, headers="keys", tablefmt="github"))
    print(f"\nMedian vs Vanilla (non-auto, non-fists): {b['median_vs_vanilla']:.2f}x")
    print(f"JSON dumped -> {args.json_out}")


if __name__ == "__main__":
    main()
