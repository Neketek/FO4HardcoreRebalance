#!/usr/bin/env python3
"""
Purpose: Calculate Fallout 4 / DirectHit damage, blocked %, and hits-to-kill for any resistance type
         (DR/ER/elemental), armor mult, natural resist, BPM, AP, pellets, and GMST curve.
Prereqs: None (CLI & importable module; defaults match the NHWR damage-formula GMST plugin Factor=0.344,
         Exp=0.65; pass --factor 0.15 --exp 0.365 for vanilla).
Outputs: Formatted damage/HTK table to stdout.
Usage:   uv run analysis/balance/fo4_dmg_calc.py -d 126 -r 42 -m 3 -n 0 --bpm 1.0

Formula (Fallout 4 & DirectHitRD.dll CombatUtilities::CalculateDamageFactor):
  EffectiveResist = ((ArmorResist * ArmorMult) + NaturalResist) * (1 - ArmorPen)
  DamageCoeff     = 1.0 if EffectiveResist <= 0 else min(0.99, (PerProjDmg * Factor / EffectiveResist) ** Exp)
  FinalDamage     = RawDamage * DamageCoeff * BodyPartMult
"""

import argparse
import math

F_DAMAGE_FACTOR = 0.344
F_SCALING_EXP = 0.65
F_MAX_COEFF = 0.99


def calc_damage_coeff(
    per_proj_damage: float,
    effective_resist: float,
    factor: float = F_DAMAGE_FACTOR,
    exp: float = F_SCALING_EXP,
) -> float:
    if per_proj_damage <= 0:
        return 0.0
    if effective_resist <= 0:
        return 1.0
    return min(F_MAX_COEFF, (per_proj_damage * factor / effective_resist) ** exp)


def calc_hit(
    damage: float,
    armor_resist: float,
    armor_mult: float = 1.0,
    natural_resist: float = 0.0,
    body_part_mult: float = 1.0,
    armor_pen: float = 0.0,
    projectiles: int = 1,
    factor: float = F_DAMAGE_FACTOR,
    exp: float = F_SCALING_EXP,
) -> dict:
    eff_resist = max(0.0, ((armor_resist * armor_mult) + natural_resist) * (1.0 - armor_pen))
    per_proj = damage / max(1, projectiles)
    coeff = calc_damage_coeff(per_proj, eff_resist, factor=factor, exp=exp)
    blocked_pct = (1.0 - coeff) * 100.0
    after_armor = damage * coeff
    blocked_dmg = damage - after_armor
    final_dmg = after_armor * body_part_mult
    raw_with_bpm = damage * body_part_mult
    blocked_with_bpm = raw_with_bpm - final_dmg
    return {
        "raw_damage": damage,
        "armor_resist": armor_resist,
        "armor_mult": armor_mult,
        "natural_resist": natural_resist,
        "armor_pen": armor_pen,
        "effective_resist": eff_resist,
        "body_part_mult": body_part_mult,
        "projectiles": projectiles,
        "damage_coeff": coeff,
        "pass_through_pct": coeff * 100.0,
        "blocked_pct": blocked_pct,
        "after_armor_dmg": after_armor,
        "blocked_dmg": blocked_dmg,
        "final_dmg": final_dmg,
        "raw_with_bpm": raw_with_bpm,
        "blocked_with_bpm": blocked_with_bpm,
    }


def hits_to_kill(final_dmg: float, hp: float) -> str:
    if final_dmg <= 0:
        return "inf"
    return str(math.ceil(hp / final_dmg))


def format_table(rows: list[tuple[str, dict]], hp_targets: list[float]) -> str:
    headers = [
        "Scenario",
        "Raw",
        "BaseRes",
        "Mult",
        "NatRes",
        "EffRes",
        "BPM",
        "Blocked%",
        "Blocked",
        "FinalDmg",
    ] + [f"HTK({int(h)})" for h in hp_targets]

    table = [headers]
    for label, r in rows:
        row = [
            label,
            f"{r['raw_damage']:.1f}",
            f"{r['armor_resist']:.1f}",
            f"{r['armor_mult']:.2g}x",
            f"{r['natural_resist']:.1f}",
            f"{r['effective_resist']:.1f}",
            f"{r['body_part_mult']:.2g}x",
            f"{r['blocked_pct']:.1f}%",
            f"{r['blocked_with_bpm']:.1f}",
            f"{r['final_dmg']:.1f}",
        ] + [hits_to_kill(r["final_dmg"], h) for h in hp_targets]
        table.append(row)

    widths = [max(len(str(row[i])) for row in table) for i in range(len(headers))]
    lines = []
    for idx, row in enumerate(table):
        line = " | ".join(
            str(cell).ljust(widths[i]) if i == 0 else str(cell).rjust(widths[i]) for i, cell in enumerate(row)
        )
        lines.append(line)
        if idx == 0:
            lines.append("-+-".join("-" * w for w in widths))
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description="Fallout 4 / DirectHit Damage Calculator")
    p.add_argument("-d", "--damage", type=float, nargs="+", required=True, help="Incoming raw damage value(s)")
    p.add_argument(
        "-r", "--resist", type=float, nargs="+", required=True, help="Base armor resistance value(s) (DR/ER/etc.)"
    )
    p.add_argument(
        "-m", "--mult", type=float, nargs="+", default=[1.0], help="DirectHit armor multiplier(s) (default: 1.0)"
    )
    p.add_argument(
        "-n", "--natural", type=float, default=0.0, help="Unmultiplied natural/innate/perk resistance (default: 0)"
    )
    p.add_argument(
        "-b", "--bpm", type=float, default=1.0, help="Body part multiplier (default: 1.0; head=2.5, limbs=0.75)"
    )
    p.add_argument("--ap", type=float, default=0.0, help="Armor penetration fraction (e.g. 0.30 for 30%% ignore)")
    p.add_argument("--proj", type=int, default=1, help="Projectile count (e.g. 8 for shotguns)")
    p.add_argument(
        "--factor", type=float, default=F_DAMAGE_FACTOR, help="Damage factor GMST (NHWR: 0.344, vanilla: 0.15)"
    )
    p.add_argument(
        "--exp", type=float, default=F_SCALING_EXP, help="Armor reduction exponent GMST (NHWR: 0.65, vanilla: 0.365)"
    )
    p.add_argument(
        "--hp",
        type=float,
        nargs="+",
        default=[200.0, 250.0, 350.0],
        help="HP pools for hits-to-kill (default: 200 250 350)",
    )
    p.add_argument("--labels", type=str, nargs="*", default=None, help="Optional labels matching --resist entries")
    args = p.parse_args()

    rows = []
    for dmg in args.damage:
        for i, res in enumerate(args.resist):
            base_label = args.labels[i] if args.labels and i < len(args.labels) else f"Res {res:g}"
            for mult in args.mult:
                label = base_label if len(args.mult) == 1 else f"{base_label} ({mult:g}x)"
                r = calc_hit(
                    damage=dmg,
                    armor_resist=res,
                    armor_mult=mult,
                    natural_resist=args.natural,
                    body_part_mult=args.bpm,
                    armor_pen=args.ap,
                    projectiles=args.proj,
                    factor=args.factor,
                    exp=args.exp,
                )
                rows.append((label, r))

    print(format_table(rows, args.hp))


if __name__ == "__main__":
    main()
