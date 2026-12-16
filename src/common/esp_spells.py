"""Shared SPEL / effect / ability-perk record builders (NHHR spell- and ability-based plugins)."""

from __future__ import annotations

from dataclasses import dataclass
import struct

from src.common.esp import ctda, ctda_has_perk, pack_rec, pack_subs, zstr

ETYP_EITHER_HAND = 0x00013F44  # EitherHand
VANILLA_ABILITY_SPIT = bytes.fromhex("000000000000000004000000000000000000000000000000000000000000000000000000")


@dataclass(frozen=True)
class Effect:
    """One spell effect (EFID + EFIT + optional conditions)."""

    mgef: int
    magnitude: float
    area: int = 0
    duration: int = 0
    conditions: tuple[bytes, ...] = ()


def effect_subs(effects: list[Effect]) -> list[tuple[str, bytes]]:
    subs: list[tuple[str, bytes]] = []
    for eff in effects:
        subs.append(("EFID", struct.pack("<I", eff.mgef)))
        subs.append(("EFIT", struct.pack("<fII", eff.magnitude, eff.area, eff.duration)))
        subs.extend(("CTDA", cond) for cond in eff.conditions)
    return subs


def spel_record(fid: int, edid: str, full: str, spit: bytes, effects: list[Effect], *, version: int = 131) -> bytes:
    subs = [
        ("EDID", zstr(edid)),
        ("OBND", bytes(12)),
        ("FULL", zstr(full)),
        ("ETYP", struct.pack("<I", ETYP_EITHER_HAND)),
        ("DESC", b"\x00"),
        ("SPIT", spit),
        *effect_subs(effects),
    ]
    return pack_rec("SPEL", 0, fid, version, pack_subs(subs))


HAS_MAGIC_EFFECT_KEYWORD = 693


def ctda_has_effect_keyword(keyword_fid: int, want: float = 1.0) -> bytes:
    """Spell-tab condition: the spell/effect being modified has this keyword (HasMagicEffectKeyword)."""
    return ctda(0x00, want, HAS_MAGIC_EFFECT_KEYWORD, keyword_fid)


def attribute_requirement(avif: int, minimum: float) -> bytes:
    """Perk requirement CTDA: GetBaseActorValue(<attribute>) >= minimum on the player."""
    return ctda(0x60, minimum, 277, avif, 0, 2, 0x14)


def has_perk_conditions(ranks: list[int], index: int, *, adjacent_only: bool = False) -> tuple[bytes, ...]:
    """Conditions selecting rank `index`: HasPerk(rank)==1 (if not the first), then higher ranks ==0.

    With adjacent_only, only the next rank is excluded instead of every higher rank.
    """
    conds = [ctda_has_perk(ranks[index], 1.0)] if index > 0 else []
    higher = ranks[index + 1 : index + 2] if adjacent_only else ranks[index + 1 :]
    conds.extend(ctda_has_perk(perk, 0.0) for perk in higher)
    return tuple(conds)


def perk_header_subs(
    edid: str,
    full: str,
    desc: str,
    requirement: bytes,
    min_level: int,
    num_ranks: int,
    snam: bytes,
    next_fid: int,
) -> list[tuple[str, bytes]]:
    return [
        ("EDID", zstr(edid)),
        ("FULL", zstr(full)),
        ("DESC", zstr(desc)),
        ("CTDA", requirement),
        ("DATA", struct.pack("<BBBBB", 0, min_level, num_ranks, 1, 0)),
        ("SNAM", snam),
        ("NNAM", struct.pack("<I", next_fid)),
    ]


def ability_entry_subs(ability_fid: int, priority: int) -> list[tuple[str, bytes]]:
    """PRKE type 1 (Ability) entry granting a spell."""
    return [("PRKE", bytes([1, 0, priority])), ("DATA", struct.pack("<I", ability_fid)), ("PRKF", b"")]


__all__ = [
    "ETYP_EITHER_HAND",
    "HAS_MAGIC_EFFECT_KEYWORD",
    "VANILLA_ABILITY_SPIT",
    "Effect",
    "ability_entry_subs",
    "attribute_requirement",
    "ctda_has_effect_keyword",
    "effect_subs",
    "has_perk_conditions",
    "perk_header_subs",
    "spel_record",
]
