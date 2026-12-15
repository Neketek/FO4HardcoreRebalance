"""Shared Frag-relative explosives compute logic for NHWR and NHWRP."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from tabulate import tabulate

from src.common.balance import (
    DEFAULT_DAMAGE_FACTOR,
    DEFAULT_FRAG_HP_REL,
    DEFAULT_HUMAN_HEALTH_MAX,
    DEFAULT_MAX_DR,
    DEFAULT_ROUND_STEP,
    DEFAULT_SCALING_EXP,
    calc_fo4_final_damage,
    round_value,
)
from src.common.robco import load_config


def build_explosives_table(
    cfg: dict[str, Any],
    *,
    human_health_max: float = DEFAULT_HUMAN_HEALTH_MAX,
    frag_hp_rel: float | None = None,
    max_dr: float = DEFAULT_MAX_DR,
    factor: float = DEFAULT_DAMAGE_FACTOR,
    exp: float = DEFAULT_SCALING_EXP,
    round_step: int = DEFAULT_ROUND_STEP,
) -> dict[str, Any]:
    hp_rel = float(cfg.get("frag_hp_rel", DEFAULT_FRAG_HP_REL)) if frag_hp_rel is None else frag_hp_rel
    frag_damage = round_value(human_health_max * hp_rel, round_step)
    rows: list[dict[str, Any]] = []
    for entry in cfg["explosives"]:
        name = str(entry["name"])
        rel = float(entry["frag_rel"])
        dmg = round_value(frag_damage * rel, round_step)
        epicenter = calc_fo4_final_damage(dmg, max_dr, factor=factor, exp=exp)
        half_rad = calc_fo4_final_damage(dmg * 0.5, max_dr, factor=factor, exp=exp)
        htk_center = math.ceil(human_health_max / epicenter) if epicenter > 0 else 0
        rows.append(
            {
                "name": name,
                "frag_rel": rel,
                "damage": dmg,
                "final_epicenter": round(epicenter, 1),
                "final_half_radius": round(half_rad, 1),
                "htk_center": htk_center,
            }
        )

    rows.sort(key=lambda r: (r["damage"], r["name"]))

    return {
        "basis": {
            "human_health_max": human_health_max,
            "frag_hp_rel": hp_rel,
            "frag_damage": frag_damage,
            "max_dr": max_dr,
            "damage_factor": factor,
            "scaling_exp": exp,
            "round_step": round_step,
        },
        "explosives": rows,
    }


def run_explosives_cli(default_config: Path, default_json_out: Path) -> None:
    parser = argparse.ArgumentParser(description="Compute Frag-relative explosives damage table from human_health_max.")
    parser.add_argument("--config", type=Path, default=default_config)
    parser.add_argument("--human-hp", type=float, default=DEFAULT_HUMAN_HEALTH_MAX)
    parser.add_argument("--frag-hp-rel", type=float, default=None)
    parser.add_argument("--max-dr", type=float, default=DEFAULT_MAX_DR)
    parser.add_argument("--factor", type=float, default=DEFAULT_DAMAGE_FACTOR)
    parser.add_argument("--exp", type=float, default=DEFAULT_SCALING_EXP)
    parser.add_argument("--round-step", type=int, default=DEFAULT_ROUND_STEP)
    parser.add_argument("--json-out", type=Path, default=default_json_out)
    args = parser.parse_args()

    cfg = load_config(args.config)
    result = build_explosives_table(
        cfg,
        human_health_max=args.human_hp,
        frag_hp_rel=args.frag_hp_rel,
        max_dr=args.max_dr,
        factor=args.factor,
        exp=args.exp,
        round_step=args.round_step,
    )

    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")

    b = result["basis"]
    print(
        f"Basis: HumanHP={b['human_health_max']:g} | Frag={b['frag_hp_rel']:g}x HP -> {b['frag_damage']} | "
        f"MaxDR={b['max_dr']:g} | Formula=({b['damage_factor']}, {b['scaling_exp']}) | round_step={b['round_step']}\n"
    )

    display_rows = [
        {
            "Explosive": r["name"],
            "x Frag": f"{r['frag_rel']:.2f}x",
            "Damage": r["damage"],
            f"Center@{int(b['max_dr'])}DR": r["final_epicenter"],
            f"50%Rad@{int(b['max_dr'])}DR": r["final_half_radius"],
            f"HTK@{int(b['max_dr'])}DR": r["htk_center"],
        }
        for r in result["explosives"]
    ]
    print(tabulate(display_rows, headers="keys", tablefmt="github"))
    print(f"\nJSON dumped -> {args.json_out}")
