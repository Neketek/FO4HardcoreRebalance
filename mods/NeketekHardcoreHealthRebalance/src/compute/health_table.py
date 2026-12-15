"""Compute the full NPC/creature HP, DR, and ER table from direct human base values.

Reads race relations and table parameters from src/configs/health_table.compute.config.yml and
the shared human_health_max / round_step basis from root balance.yml.

Usage:
  uv run mods/NeketekHardcoreHealthRebalance/src/compute/health_table.py
  uv run mods/NeketekHardcoreHealthRebalance/src/compute/health_table.py --human-hp 470
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from tabulate import tabulate

from src.common.balance import DEFAULT_HUMAN_HEALTH_MAX, DEFAULT_ROUND_STEP, round_value
from src.common.paths import mod_from_path
from src.common.robco import load_config

DEFAULT_CONFIG = mod_from_path(__file__).configs_dir / "health_table.compute.config.yml"
DEFAULT_JSON_OUT = Path(__file__).resolve().parent / "health_table.json"


def _validate_relation_step(name: str, field: str, rel: float, step: float) -> None:
    scaled = rel / step
    if abs(scaled - round(scaled)) > 1e-9:
        raise ValueError(f"{name}.{field}={rel} is not a multiple of {step}")


def calc_stat(
    human_max: float,
    human_min: float,
    relation: float,
    *,
    leveled: bool,
    step: int = DEFAULT_ROUND_STEP,
) -> tuple[int, int]:
    """Compute (min_val, max_val) using round_value(..., step)."""
    if relation <= 0 or human_max <= 0:
        return 0, 0
    max_val = round_value(human_max * relation, step)
    if not leveled:
        return max_val, max_val
    min_val = min(round_value(human_min * relation, step), max_val)
    return min_val, max_val


def _collapse(bounds: tuple[int, int]) -> int | list[int]:
    return bounds[0] if bounds[0] == bounds[1] else [bounds[0], bounds[1]]


def build_health_table(
    cfg: dict[str, Any],
    *,
    human_health_max: float = DEFAULT_HUMAN_HEALTH_MAX,
    human_dr_max: float | None = None,
    human_er_max: float | None = None,
    min_ratio: float | None = None,
    round_step: int = DEFAULT_ROUND_STEP,
) -> dict[str, Any]:
    dr_max = float(cfg["human_dr_max"]) if human_dr_max is None else human_dr_max
    er_max = float(cfg["human_er_max"]) if human_er_max is None else human_er_max
    ratio = float(cfg["min_ratio"]) if min_ratio is None else min_ratio
    rel_step = float(cfg["relation_step"])

    human_health_min = human_health_max * ratio
    human_dr_min = dr_max * ratio
    human_er_min = er_max * ratio

    rows: list[dict[str, Any]] = []
    for entry in cfg["races"]:
        name = str(entry["name"])
        tier = str(entry["tier"])
        hp_rel = float(entry["hp"])
        dr_rel = float(entry["dr"])
        er_rel = float(entry["er"])
        leveled = bool(entry["leveled"])

        _validate_relation_step(name, "hp_rel", hp_rel, rel_step)
        _validate_relation_step(name, "dr_rel", dr_rel, rel_step)
        _validate_relation_step(name, "er_rel", er_rel, rel_step)

        hp_bounds = calc_stat(human_health_max, human_health_min, hp_rel, leveled=leveled, step=round_step)
        dr_bounds = calc_stat(dr_max, human_dr_min, dr_rel, leveled=leveled, step=round_step)
        er_bounds = calc_stat(er_max, human_er_min, er_rel, leveled=leveled, step=round_step)

        rows.append(
            {
                "name": name,
                "tier": tier,
                "relations": {"hp": hp_rel, "dr": dr_rel, "er": er_rel},
                "leveled": leveled,
                "hp_min": hp_bounds[0],
                "hp_max": hp_bounds[1],
                "hp": _collapse(hp_bounds),
                "dr": _collapse(dr_bounds),
                "er": _collapse(er_bounds),
            }
        )

    rows.sort(key=lambda r: (r["relations"]["hp"], r["hp_max"], r["name"]))

    return {
        "basis": {
            "human_health_max": human_health_max,
            "human_health_min": human_health_min,
            "human_dr_max": dr_max,
            "human_dr_min": human_dr_min,
            "human_er_max": er_max,
            "human_er_min": human_er_min,
            "min_ratio": ratio,
            "round_step": round_step,
            "relation_step": rel_step,
        },
        "races": rows,
    }


def _fmt_stat(val: int | list[int]) -> str:
    if isinstance(val, list):
        return f"{val[0]}-{val[1]}"
    return str(val)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute and print human-basis health/DR/ER table.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--human-hp", type=float, default=DEFAULT_HUMAN_HEALTH_MAX)
    parser.add_argument("--human-dr", type=float, default=None)
    parser.add_argument("--human-er", type=float, default=None)
    parser.add_argument("--min-ratio", type=float, default=None)
    parser.add_argument("--round-step", type=int, default=DEFAULT_ROUND_STEP)
    parser.add_argument("--json-out", type=Path, default=DEFAULT_JSON_OUT)
    args = parser.parse_args()

    cfg = load_config(args.config)
    result = build_health_table(
        cfg,
        human_health_max=args.human_hp,
        human_dr_max=args.human_dr,
        human_er_max=args.human_er,
        min_ratio=args.min_ratio,
        round_step=args.round_step,
    )

    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")

    b = result["basis"]
    print(
        f"Basis: HP={b['human_health_min']:g}-{b['human_health_max']:g} | "
        f"DR={b['human_dr_min']:g}-{b['human_dr_max']:g} | "
        f"ER={b['human_er_min']:g}-{b['human_er_max']:g} | "
        f"rel_step={b['relation_step']} | round_step={b['round_step']}\n"
    )

    display_rows = [
        {
            "Race / NPC": r["name"],
            "Tier": r["tier"],
            "HP (x)": f"{r['relations']['hp']:.1f}",
            "HP": _fmt_stat(r["hp"]),
            "DR (x)": f"{r['relations']['dr']:.1f}",
            "DR": _fmt_stat(r["dr"]),
            "ER (x)": f"{r['relations']['er']:.1f}",
            "ER": _fmt_stat(r["er"]),
        }
        for r in result["races"]
    ]
    print(tabulate(display_rows, headers="keys", tablefmt="github"))
    print(f"\nJSON dumped -> {args.json_out}")


if __name__ == "__main__":
    main()
