"""Shared Fallout 4 balance basis loader, formulas, and rounding utilities."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from src.common.paths import REPO_ROOT

BALANCE_CONFIG = REPO_ROOT / "balance.yml"


@dataclass(frozen=True)
class BalanceBasis:
    human_health_min: float
    human_health_max: float
    max_dr: float
    damage_factor: float
    scaling_exp: float
    max_coeff: float
    round_step: int
    frag_hp_rel: float


@dataclass(frozen=True)
class AmmoFormulaDefaults:
    ke_mult: float
    ke_exp: float
    damage_mult: float
    damage_offset: int

    def as_dict(self) -> dict[str, int | float]:
        return {
            "ke_mult": self.ke_mult,
            "ke_exp": self.ke_exp,
            "damage_mult": self.damage_mult,
            "damage_offset": self.damage_offset,
        }


@dataclass(frozen=True)
class WeaponBaseDamage:
    pistol: int
    rifle: int

    def as_dict(self) -> dict[str, int]:
        return {"pistol": self.pistol, "rifle": self.rifle}


def _load_balance_yaml(config_path: Path = BALANCE_CONFIG) -> dict[str, Any]:
    if not config_path.is_file():
        raise FileNotFoundError(f"Balance config not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as fh:
        cfg: dict[str, Any] = yaml.safe_load(fh)
    if not isinstance(cfg, dict):
        raise ValueError(f"Expected YAML mapping in {config_path}")
    return cfg


def load_balance_basis(config_path: Path = BALANCE_CONFIG) -> BalanceBasis:
    """Load shared Fallout 4 combat balance basis from root balance.yml."""
    cfg = _load_balance_yaml(config_path)
    return BalanceBasis(
        human_health_min=float(cfg["human_health_min"]),
        human_health_max=float(cfg["human_health_max"]),
        max_dr=float(cfg["max_dr"]),
        damage_factor=float(cfg["damage_factor"]),
        scaling_exp=float(cfg["scaling_exp"]),
        max_coeff=float(cfg.get("max_coeff", 0.99)),
        round_step=int(cfg["round_step"]),
        frag_hp_rel=float(cfg.get("frag_hp_rel", 1.1)),
    )


def load_ammo_formula(config_path: Path = BALANCE_CONFIG) -> AmmoFormulaDefaults:
    """Load shared kinetic-energy ammo formula defaults from root balance.yml."""
    cfg = _load_balance_yaml(config_path)
    raw = cfg.get("ammo_formula")
    if not isinstance(raw, dict):
        raise ValueError(f"Expected 'ammo_formula' mapping in {config_path}")
    return AmmoFormulaDefaults(
        ke_mult=float(raw["ke_mult"]),
        ke_exp=float(raw["ke_exp"]),
        damage_mult=float(raw["damage_mult"]),
        damage_offset=int(raw["damage_offset"]),
    )


def load_weapon_base(config_path: Path = BALANCE_CONFIG) -> WeaponBaseDamage:
    """Load shared ballistic weapon base damages from root balance.yml."""
    cfg = _load_balance_yaml(config_path)
    raw = cfg.get("weapon_base")
    if not isinstance(raw, dict):
        raise ValueError(f"Expected 'weapon_base' mapping in {config_path}")
    return WeaponBaseDamage(
        pistol=int(raw["pistol"]),
        rifle=int(raw["rifle"]),
    )


_DEFAULT_BASIS = load_balance_basis()
DEFAULT_HUMAN_HEALTH_MIN = _DEFAULT_BASIS.human_health_min
DEFAULT_HUMAN_HEALTH_MAX = _DEFAULT_BASIS.human_health_max
DEFAULT_MAX_DR = _DEFAULT_BASIS.max_dr
DEFAULT_DAMAGE_FACTOR = _DEFAULT_BASIS.damage_factor
DEFAULT_SCALING_EXP = _DEFAULT_BASIS.scaling_exp
DEFAULT_MAX_COEFF = _DEFAULT_BASIS.max_coeff
DEFAULT_ROUND_STEP = _DEFAULT_BASIS.round_step
DEFAULT_FRAG_HP_REL = _DEFAULT_BASIS.frag_hp_rel


def round_value(original: float, step: int = DEFAULT_ROUND_STEP) -> int:
    """Round up int(original) to the next multiple of step."""
    s = max(1, int(step))
    val = int(original)
    if val <= 0:
        return 0
    return (val // s) * s + s if (val % s) != 0 else val


def calc_fo4_final_damage(
    raw_damage: float,
    effective_resist: float,
    *,
    factor: float = DEFAULT_DAMAGE_FACTOR,
    exp: float = DEFAULT_SCALING_EXP,
    max_coeff: float = DEFAULT_MAX_COEFF,
) -> float:
    """Compute post-armor Fallout 4 damage for a single projectile."""
    if raw_damage <= 0:
        return 0.0
    if effective_resist <= 0:
        return float(raw_damage)
    coeff = min(max_coeff, (raw_damage * factor / effective_resist) ** exp)
    return float(raw_damage) * coeff


def invert_fo4_raw_damage(
    target_final_damage: float,
    effective_resist: float,
    *,
    factor: float = DEFAULT_DAMAGE_FACTOR,
    exp: float = DEFAULT_SCALING_EXP,
    max_coeff: float = DEFAULT_MAX_COEFF,
) -> float:
    """Solve for the raw damage needed to deal target_final_damage through effective_resist."""
    if target_final_damage <= 0:
        return 0.0
    if effective_resist <= 0:
        return float(target_final_damage)
    d_curve = (target_final_damage * ((effective_resist / factor) ** exp)) ** (1.0 / (1.0 + exp))
    d_cap = target_final_damage / max_coeff
    return max(d_curve, d_cap)
