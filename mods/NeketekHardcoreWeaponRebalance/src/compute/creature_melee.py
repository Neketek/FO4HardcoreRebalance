"""Compute creature and robot melee damage from target hits-to-kill vs a max-armored human.

Reads target HTK ranges from src/configs/creature_melee.compute.config.yml and the shared combat
basis from root balance.yml.

For unarmed creatures/robots:
  Base Melee Damage = WEAP.attackDamage (dmg_min) + NPC AV UnarmedDamage (0 ~ dmg_max - dmg_min)

For creatures/robots with dedicated equipped melee weapons:
  Damage is set directly in weapon/NHWR/creature_melee_attack.yml (dmg_mid).

Usage:
  uv run mods/NeketekHardcoreWeaponRebalance/src/compute/creature_melee.py
  uv run mods/NeketekHardcoreWeaponRebalance/src/compute/creature_melee.py --human-hp 470 --max-dr 165
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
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

DEFAULT_CONFIG = mod_from_path(__file__).configs_dir / "creature_melee.compute.config.yml"
DEFAULT_JSON_OUT = Path(__file__).resolve().parent / "creature_melee.json"


def build_creature_melee_table(
    cfg: dict[str, Any],
    *,
    human_health_max: float = DEFAULT_HUMAN_HEALTH_MAX,
    max_dr: float = DEFAULT_MAX_DR,
    factor: float = DEFAULT_DAMAGE_FACTOR,
    exp: float = DEFAULT_SCALING_EXP,
    round_step: int = DEFAULT_ROUND_STEP,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for entry in cfg["creatures"]:
        name = str(entry["name"])
        tier = str(entry["tier"])
        kind = str(entry["kind"])
        htk_min, htk_max = float(entry["htk"][0]), float(entry["htk"][1])
        if htk_min <= 0 or htk_max < htk_min:
            raise ValueError(f"{name}: invalid HTK range [{htk_min}, {htk_max}]")

        raw_min_exact = invert_fo4_raw_damage(human_health_max / htk_max, max_dr, factor=factor, exp=exp)
        raw_max_exact = invert_fo4_raw_damage(human_health_max / htk_min, max_dr, factor=factor, exp=exp)

        dmg_min = round_value(raw_min_exact, round_step)
        dmg_max = round_value(raw_max_exact, round_step)
        dmg_mid = round_value((raw_min_exact + raw_max_exact) / 2.0, round_step)

        weap_dmg = dmg_min if kind == "unarmed" else dmg_mid
        av_bonus_max = (dmg_max - dmg_min) if kind == "unarmed" else 0
        eff_lo = weap_dmg
        eff_hi = dmg_max if kind == "unarmed" else dmg_mid

        final_lo = calc_fo4_final_damage(eff_lo, max_dr, factor=factor, exp=exp)
        final_hi = calc_fo4_final_damage(eff_hi, max_dr, factor=factor, exp=exp)
        htk_armored_max = math.ceil(human_health_max / final_lo) if final_lo > 0 else 0
        htk_armored_min = math.ceil(human_health_max / final_hi) if final_hi > 0 else 0

        rows.append(
            {
                "name": name,
                "tier": tier,
                "kind": kind,
                "htk_target": [entry["htk"][0], entry["htk"][1]],
                "dmg_min": dmg_min,
                "dmg_max": dmg_max,
                "dmg_mid": dmg_mid,
                "weap_dmg": weap_dmg,
                "av_bonus_max": av_bonus_max,
                "final_vs_max_dr": [round(final_lo, 1), round(final_hi, 1)],
                "htk_at_max_dr": [htk_armored_min, htk_armored_max],
            }
        )

    rows.sort(key=lambda r: (r["dmg_max"], r["dmg_min"], r["name"]))

    return {
        "basis": {
            "human_health_max": human_health_max,
            "max_dr": max_dr,
            "damage_factor": factor,
            "scaling_exp": exp,
            "round_step": round_step,
        },
        "creatures": rows,
    }


def _fmt_range(lo: int | float, hi: int | float) -> str:
    if lo == hi:
        return f"{lo:g}"
    return f"{lo:g}-{hi:g}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute creature & robot melee damage table from target HTK.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--human-hp", type=float, default=DEFAULT_HUMAN_HEALTH_MAX)
    parser.add_argument("--max-dr", type=float, default=DEFAULT_MAX_DR)
    parser.add_argument("--factor", type=float, default=DEFAULT_DAMAGE_FACTOR)
    parser.add_argument("--exp", type=float, default=DEFAULT_SCALING_EXP)
    parser.add_argument("--round-step", type=int, default=DEFAULT_ROUND_STEP)
    parser.add_argument("--json-out", type=Path, default=DEFAULT_JSON_OUT)
    args = parser.parse_args()

    cfg = load_config(args.config)
    result = build_creature_melee_table(
        cfg,
        human_health_max=args.human_hp,
        max_dr=args.max_dr,
        factor=args.factor,
        exp=args.exp,
        round_step=args.round_step,
    )

    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")

    b = result["basis"]
    print(
        f"Basis: HumanHP={b['human_health_max']:g} | MaxDR={b['max_dr']:g} (no Toughness/Refractor) | "
        f"Formula=({b['damage_factor']}, {b['scaling_exp']}) | round_step={b['round_step']}\n"
    )

    display_rows = [
        {
            "Creature / Bot": r["name"],
            "Kind": r["kind"],
            "Target HTK": _fmt_range(r["htk_target"][0], r["htk_target"][1]),
            "WEAP": r["weap_dmg"],
            "AV Bonus": f"0~{r['av_bonus_max']}" if r["kind"] == "unarmed" else "-",
            "Total Dmg": _fmt_range(r["weap_dmg"], r["weap_dmg"] + r["av_bonus_max"]),
            f"HTK@{int(b['max_dr'])}DR": _fmt_range(r["htk_at_max_dr"][0], r["htk_at_max_dr"][1]),
        }
        for r in result["creatures"]
    ]
    print(tabulate(display_rows, headers="keys", tablefmt="github"))
    print(f"\nJSON dumped -> {args.json_out}")


if __name__ == "__main__":
    main()
