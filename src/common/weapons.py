"""Shared weapon base and derived energy-tier propagation for NHWR and NHWRP renderers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.common.ammo import load_ammo_damages
from src.common.balance import load_weapon_base
from src.common.paths import resolve_mods
from src.common.robco import load_config


@dataclass(frozen=True)
class WeaponTierContext:
    ammo: dict[str, int]
    base: dict[str, int]
    tiers: dict[str, tuple[int, int]]  # tier_name -> (attack_damage, energy_damage)
    tier: dict[str, int]  # tier_name -> energy (scalar) or per-split damage (plasma)
    total: dict[str, int]  # tier_name -> physical + energy total


def _resolve_tier_defs(
    raw_tiers: dict[str, dict[str, Any]],
    ammo: dict[str, int],
    base: dict[str, int],
    seed_tiers: dict[str, tuple[int, int]] | None = None,
    seed_scalar: dict[str, int] | None = None,
) -> tuple[dict[str, tuple[int, int]], dict[str, int], dict[str, int]]:
    tiers: dict[str, tuple[int, int]] = dict(seed_tiers or {})
    scalar: dict[str, int] = dict(seed_scalar or {})

    for name, spec in raw_tiers.items():
        if not isinstance(spec, dict):
            raise ValueError(f"Energy tier {name!r} must be a YAML mapping, got {spec!r}")
        if "split" in spec:
            ref = str(spec["split"])
            if ref not in scalar:
                raise ValueError(f"Energy tier {name!r} references unknown split tier {ref!r}")
            per_split = scalar[ref] + int(spec.get("offset", 0))
            tiers[name] = (per_split, per_split)
            scalar[name] = per_split
            continue

        value = 0
        has_source = False
        if "ammo" in spec:
            ref = str(spec["ammo"])
            if ref not in ammo:
                raise ValueError(f"Energy tier {name!r} references unknown ammo id {ref!r}")
            value += ammo[ref]
            has_source = True
        if "tier" in spec:
            ref = str(spec["tier"])
            if ref not in scalar:
                raise ValueError(f"Energy tier {name!r} references unknown tier {ref!r}")
            value += scalar[ref]
            has_source = True
        if "base" in spec:
            ref = str(spec["base"])
            if ref not in base:
                raise ValueError(f"Energy tier {name!r} references unknown weapon_base {ref!r}")
            value += base[ref]
            has_source = True
        if not has_source:
            raise ValueError(f"Energy tier {name!r} must define 'ammo', 'tier', 'base', or 'split'")
        value += int(spec.get("offset", 0))
        tiers[name] = (0, value)
        scalar[name] = value

    total = {name: phys + eng for name, (phys, eng) in tiers.items()}
    return tiers, scalar, total


def load_weapon_context(
    *,
    extra_tiers: dict[str, dict[str, Any]] | None = None,
    weapons_config_path: Path | None = None,
) -> WeaponTierContext:
    """Build live ammo/base/energy-tier context from balance.yml + NHWR ammo.yml + NHWR weapons.yml."""
    ammo = load_ammo_damages()
    base = load_weapon_base().as_dict()
    if weapons_config_path is None:
        nhwr = resolve_mods(["NHWR"])[0]
        weapons_config_path = nhwr.configs_dir / "weapon" / "NHWR" / "weapons.yml"
    nhwr_weapons_cfg = load_config(weapons_config_path)
    base_tiers = nhwr_weapons_cfg.get("energy_tiers", {})
    tiers, scalar, total = _resolve_tier_defs(base_tiers, ammo, base)
    if extra_tiers:
        tiers, scalar, total = _resolve_tier_defs(
            extra_tiers,
            ammo,
            base,
            seed_tiers=tiers,
            seed_scalar=scalar,
        )
    return WeaponTierContext(ammo=ammo, base=base, tiers=tiers, tier=scalar, total=total)


def resolve_rule_damage(
    item: dict[str, Any],
    ctx: WeaponTierContext,
) -> tuple[int | None, dict[str, int | float] | None]:
    """Resolve (attack_damage, typed_damage) from base_ref / tier_ref or explicit fields."""
    if "base_ref" in item:
        if "attack_damage" in item or "tier_ref" in item:
            raise ValueError(f"Rule cannot combine base_ref with attack_damage/tier_ref: {item!r}")
        ref = str(item["base_ref"])
        if ref not in ctx.base:
            raise ValueError(f"Unknown weapon_base ref {ref!r}")
        return ctx.base[ref], item.get("typed_damage")

    if "tier_ref" in item:
        if "attack_damage" in item or "typed_damage" in item:
            raise ValueError(f"Rule cannot combine tier_ref with explicit damage fields: {item!r}")
        ref = str(item["tier_ref"])
        if ref not in ctx.tiers:
            raise ValueError(f"Unknown energy tier_ref {ref!r}")
        phys, eng = ctx.tiers[ref]
        typed = {"energy": eng} if eng > 0 else None
        return phys, typed

    return item.get("attack_damage"), item.get("typed_damage")


class _StrKeyLookup:
    """Allow str.format('{ammo[556]}') to resolve all-digit keys as strings."""

    def __init__(self, mapping: dict[str, int]) -> None:
        self._mapping = mapping

    def __getitem__(self, key: object) -> int:
        return self._mapping[str(key)]


def format_weapon_text(text: str, ctx: WeaponTierContext) -> str:
    """Interpolate {ammo[id]}, {base[kind]}, {tier[name]}, and {total[name]} placeholders."""
    if "{" not in text:
        return text
    return text.format(
        ammo=_StrKeyLookup(ctx.ammo),
        base=_StrKeyLookup(ctx.base),
        tier=_StrKeyLookup(ctx.tier),
        total=_StrKeyLookup(ctx.total),
    )
