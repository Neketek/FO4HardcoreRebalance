"""Compute the full NPC/creature HP, DR, and ER table from direct human base values.

Usage:
  uv run src/compute/health_table.py
  uv run src/compute/health_table.py --human-hp 470 --human-dr 5 --human-er 5
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from tabulate import tabulate

# -----------------------------------------------------------------------------
# DEFAULT HUMAN BASE VALUES
# -----------------------------------------------------------------------------
DEFAULT_HUMAN_HEALTH_MAX = 470
DEFAULT_HUMAN_DR_MAX = 5
DEFAULT_HUMAN_ER_MAX = 5
DEFAULT_MIN_RATIO = 0.75
DEFAULT_ROUND_STEP = 5
RELATION_STEP = 0.1

# -----------------------------------------------------------------------------
# RACE-TO-HUMAN RELATION TABLE (sorted asc by hp_rel; multiples of 0.1)
# Each entry: (name, tier, hp_rel, dr_rel, er_rel, leveled)
# -----------------------------------------------------------------------------
RACE_RELATIONS: list[tuple[str, str, float, float, float, bool]] = [
    ("Cats", "Small", 0.1, 0.0, 0.0, False),
    ("Rad Chickens & Rad Rabbits", "Small", 0.1, 0.0, 0.0, True),
    ("The Red Death", "Small", 0.1, 2.0, 2.0, False),
    ("Flying Ant Swarms", "Small", 0.2, 0.0, 0.0, False),
    ("Radroaches", "Small", 0.2, 0.0, 0.0, True),
    ("Alien (Zetan)", "Small", 0.3, 0.0, 0.0, False),
    ("Bloatflies", "Small", 0.3, 5.0, 9.0, True),
    ("Children (Human & Ghoul)", "Humanoid", 0.3, 0.0, 0.0, True),
    ("Bloodbugs", "Small", 0.4, 3.0, 7.0, True),
    ("Bloodworms", "Small", 0.4, 0.0, 0.0, True),
    ("Dogmeat", "Small", 0.4, 3.0, 3.0, False),
    ("Turrets (Bubble / Ceiling)", "Robot/Tech", 0.4, 10.0, 3.0, True),
    ("Eyebots", "Robot/Tech", 0.6, 10.0, 3.0, False),
    ("Mole Rats", "Small", 0.6, 5.0, 5.0, True),
    ("Rad-Rats", "Small", 0.6, 3.0, 3.0, True),
    ("Stingwings", "Small", 0.6, 5.0, 10.0, True),
    ("Rad-Ants", "Small", 0.7, 5.0, 10.0, True),
    ("Raider / Guard Dogs", "Small", 0.7, 3.0, 3.0, True),
    ("Animatronic Aliens", "Robot/Tech", 0.9, 10.0, 4.0, True),
    ("Mutated Wolves", "Small", 0.9, 3.0, 5.0, True),
    ("Synth Gen 1", "Robot/Tech", 0.9, 15.0, 5.0, True),
    ("Synth Gen 2", "Robot/Tech", 0.9, 30.0, 5.0, True),
    ("Turrets (Tripod / Mounted)", "Robot/Tech", 0.9, 20.0, 5.0, True),
    ("Turrets (Workshop / Settlement)", "Robot/Tech", 0.9, 15.0, 5.0, True),
    ("Vicious Dogs / Mongrels", "Small", 0.9, 3.0, 7.0, True),
    ("Humans & Non-Feral Ghouls", "Humanoid", 1.0, 0.0, 0.0, True),
    ("Lorenzo Cabot", "Special", 1.0, 5.0, 20.0, False),
    ("Brahmin", "Small", 1.1, 0.0, 0.0, True),
    ("Synth Coursers", "Humanoid", 1.1, 10.0, 10.0, True),
    ("Create-a-Bot Handys", "Robot/Tech", 1.3, 35.0, 14.0, True),
    ("Radstags", "Small", 1.3, 3.0, 5.0, True),
    ("Feral Ghouls", "Humanoid", 1.4, 3.0, 5.0, True),
    ("Protectrons", "Robot/Tech", 1.4, 40.0, 12.0, True),
    ("Brahmiluffs", "Medium", 1.7, 0.0, 0.0, False),
    ("Mr. Handys & Mr. Gutsies", "Robot/Tech", 1.7, 45.0, 9.0, True),
    ("Mutant Hounds", "Medium", 1.7, 6.0, 10.0, True),
    ("Robobrains", "Robot/Tech", 1.7, 36.0, 13.0, True),
    ("Feral Ghoul Glowing Ones", "Humanoid", 1.9, 5.0, 15.0, True),
    ("Assaultrons", "Robot/Tech", 2.1, 50.0, 15.0, True),
    ("Cave Crickets", "Medium", 2.1, 6.0, 10.0, True),
    ("Gulpers (Small / Young)", "Medium", 2.4, 3.0, 10.0, True),
    ("Standard Mirelurks", "Medium", 2.4, 13.0, 15.0, True),
    ("Super Mutants", "Humanoid", 2.5, 5.0, 5.0, True),
    ("Mirelurk Hunters", "Medium", 2.9, 17.0, 20.0, True),
    ("Synth Gorillas", "Medium", 3.0, 15.0, 20.0, True),
    ("Mirelurk Kings", "Medium", 3.4, 8.0, 17.0, True),
    ("Radscorpions", "Medium", 3.4, 20.0, 20.0, True),
    ("Ghoulrillas", "Heavy", 3.9, 7.0, 12.0, True),
    ("Anglers", "Heavy", 4.3, 12.0, 25.0, True),
    ("Gulpers (Adult / Devourer)", "Heavy", 5.0, 5.0, 15.0, True),
    ("Yao Guai", "Heavy", 5.4, 12.0, 12.0, True),
    ("Sentry Bots", "Robot/Tech", 5.7, 70.0, 15.0, True),
    ("Gatorclaws", "Apex", 8.6, 30.0, 30.0, True),
    ("Vertibirds", "Robot/Tech", 8.6, 65.0, 30.0, True),
    ("Deathclaws", "Apex", 10.0, 40.0, 40.0, True),
    ("Fog Crawlers", "Apex", 10.0, 40.0, 40.0, True),
    ("Quantum Deathclaw", "Apex", 10.0, 30.0, 40.0, False),
    ("Shipbreaker", "Apex", 11.4, 40.0, 40.0, False),
    ("Hermit Crabs", "Apex", 14.3, 30.0, 35.0, True),
    ("Super Mutant Behemoths", "Apex", 17.1, 20.0, 20.0, True),
    ("Mirelurk Queens", "Apex", 20.0, 20.0, 25.0, True),
]

DEFAULT_JSON_OUT = Path(__file__).resolve().parent / "health_table.json"


def _validate_relation_step(name: str, field: str, rel: float) -> None:
    scaled = rel / RELATION_STEP
    if abs(scaled - round(scaled)) > 1e-9:
        raise ValueError(f"{name}.{field}={rel} is not a multiple of {RELATION_STEP}")


def round_value(original: float, step: int = DEFAULT_ROUND_STEP) -> int:
    """Round up int(original) to the next multiple of step."""
    s = max(1, int(step))
    val = int(original)
    if val <= 0:
        return 0
    return (val // s) * s + s if (val % s) != 0 else val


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
    *,
    human_health_max: float = DEFAULT_HUMAN_HEALTH_MAX,
    human_dr_max: float = DEFAULT_HUMAN_DR_MAX,
    human_er_max: float = DEFAULT_HUMAN_ER_MAX,
    min_ratio: float = DEFAULT_MIN_RATIO,
    round_step: int = DEFAULT_ROUND_STEP,
) -> dict[str, Any]:
    human_health_min = human_health_max * min_ratio
    human_dr_min = human_dr_max * min_ratio
    human_er_min = human_er_max * min_ratio

    rows: list[dict[str, Any]] = []
    for name, tier, hp_rel, dr_rel, er_rel, leveled in RACE_RELATIONS:
        _validate_relation_step(name, "hp_rel", hp_rel)
        _validate_relation_step(name, "dr_rel", dr_rel)
        _validate_relation_step(name, "er_rel", er_rel)

        hp_bounds = calc_stat(human_health_max, human_health_min, hp_rel, leveled=leveled, step=round_step)
        dr_bounds = calc_stat(human_dr_max, human_dr_min, dr_rel, leveled=leveled, step=round_step)
        er_bounds = calc_stat(human_er_max, human_er_min, er_rel, leveled=leveled, step=round_step)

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
            "human_dr_max": human_dr_max,
            "human_dr_min": human_dr_min,
            "human_er_max": human_er_max,
            "human_er_min": human_er_min,
            "min_ratio": min_ratio,
            "round_step": round_step,
            "relation_step": RELATION_STEP,
        },
        "races": rows,
    }


def _fmt_stat(val: int | list[int]) -> str:
    if isinstance(val, list):
        return f"{val[0]}-{val[1]}"
    return str(val)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute and print human-basis health/DR/ER table.")
    parser.add_argument("--human-hp", type=float, default=DEFAULT_HUMAN_HEALTH_MAX)
    parser.add_argument("--human-dr", type=float, default=DEFAULT_HUMAN_DR_MAX)
    parser.add_argument("--human-er", type=float, default=DEFAULT_HUMAN_ER_MAX)
    parser.add_argument("--min-ratio", type=float, default=DEFAULT_MIN_RATIO)
    parser.add_argument("--round-step", type=int, default=DEFAULT_ROUND_STEP)
    parser.add_argument("--json-out", type=Path, default=DEFAULT_JSON_OUT)
    args = parser.parse_args()

    result = build_health_table(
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
