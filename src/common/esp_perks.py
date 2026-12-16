"""Shared PERK/SPEL plugin building blocks (perks rebuilt from vanilla records with replaced entry points).

A perk record is assembled from a vanilla record (parsed on demand by ``vanilla_records("PERK")``) as:

  vanilla header subrecords (FULL/DESC replaced, NNAM remapped)
  + optionally preserved non-entry-point PRKE blocks (quest stages / ability grants)
  + vanilla entry-point blocks selected by entry-point id (``keep_eps``)
  + freshly generated entry-point blocks (``ep_float`` / ``ep_spell`` / ``prke_ability``)
"""

from __future__ import annotations

from collections.abc import Iterable
import struct
from typing import Any

from src.common.esp import (
    EspBuilder,
    ParsedEsp,
    ctda,
    ctda_has_keyword,
    ctda_has_perk,
    pack_rec,
    pack_sub,
    pack_subs,
    zstr,
)
from src.common.esp_spells import ETYP_EITHER_HAND, VANILLA_ABILITY_SPIT
from src.common.vanilla import vanilla_records

# --------------------------------------------------------------------------------------
# Masters / FormID remapping
# --------------------------------------------------------------------------------------
FALLOUT4_MASTERS = ("Fallout4.esm",)
DLC_FACTION_MASTERS = ("Fallout4.esm", "DLCCoast.esm", "DLCNukaWorld.esm")
# vanilla_records esm_idx (0=Fallout4, 1=DLCRobot, 2=DLCCoast, 3=DLCNukaWorld) -> index in DLC_FACTION_MASTERS
DLC_MASTER_INDEX = {0: 0, 2: 1, 3: 2}

PERK_RECORD_VERSION = 131


def remap_fid(fid: int, esm_idx: int) -> int:
    """Map a vanilla-resolved FormID (plugin-index space of ``vanilla_records``) to DLC_FACTION_MASTERS indexes."""
    if esm_idx == 0 or (fid >> 24) & 0xFF == 0:
        return fid & 0xFFFFFF
    return (DLC_MASTER_INDEX[esm_idx] << 24) | (fid & 0xFFFFFF)


# --------------------------------------------------------------------------------------
# Vanilla constants (FormIDs shared by the perk builders)
# --------------------------------------------------------------------------------------
KW_WEAPON_PISTOL = 0x0004A0A0  # WeaponTypePistol
KW_WEAPON_RIFLE = 0x0004A0A1  # WeaponTypeRifle
KW_WEAPON_AUTOMATIC = 0x0004A0A2  # WeaponTypeAutomatic
KW_WEAPON_HEAVY = 0x0004A0A3  # WeaponTypeHeavyGun
KW_WEAPON_MELEE_1H = 0x0004A0A4  # WeaponTypeMelee1H
KW_WEAPON_MELEE_2H = 0x0004A0A5  # WeaponTypeMelee2H
KW_WEAPON_UNARMED = 0x0005240E  # WeaponTypeUnarmed
KW_WEAPON_BALLISTIC = 0x00092A86  # WeaponTypeBallistic
KW_WEAPON_LASER = 0x00092A84  # WeaponTypeLaser
KW_WEAPON_PLASMA = 0x00092A85  # WeaponTypePlasma
KW_HAS_SILENCER = 0x001E05D6  # HasSilencer

MGEF_RELOAD_SPEED_MULT = 0x00127560  # AbFortifyReloadSpeedMult
SPEL_PERK_DISARM = 0x001D604B  # PerkDisarm

# Condition function indexes
FN_GET_ACTOR_VALUE = 14
FN_GET_SEX = 70
FN_GET_RANDOM_PERCENT = 77
FN_GET_HEALTH_PERCENTAGE = 430
FN_GET_PERK_RANK = 448
FN_HAS_KEYWORD = 560
FN_WORN_HAS_KEYWORD = 682

# Condition comparison operators (CTDA type byte)
OP_EQ, OP_EQ_OR, OP_GE, OP_LT, OP_LE = 0x00, 0x01, 0x60, 0x80, 0xA0


# --------------------------------------------------------------------------------------
# CTDA subrecord helpers (each returns a packed CTDA subrecord)
# --------------------------------------------------------------------------------------
def cond(op: int, func: int, p1: int, comp: float, p2: int = 0, run_on: int = 0) -> bytes:
    return pack_sub("CTDA", ctda(op, comp, func, p1, p2, run_on))


def cond_has_perk(perk_fid: int, want: float = 1.0) -> bytes:
    return pack_sub("CTDA", ctda_has_perk(perk_fid, want))


def cond_not_has_perk(perk_fid: int) -> bytes:
    return cond_has_perk(perk_fid, 0.0)


def cond_has_keyword(kw: int, want: float = 1.0, *, is_or: bool = False) -> bytes:
    return pack_sub("CTDA", ctda_has_keyword(kw, want, is_or=is_or))


def cond_worn_keyword(kw: int, want: float = 1.0, *, is_or: bool = False) -> bytes:
    return cond(OP_EQ_OR if is_or else OP_EQ, FN_WORN_HAS_KEYWORD, kw, want)


def cond_random_le(pct: float) -> bytes:
    return cond(OP_LE, FN_GET_RANDOM_PERCENT, 0, pct)


def cond_health_le(fraction: float) -> bytes:
    return cond(OP_LE, FN_GET_HEALTH_PERCENTAGE, 0, fraction)


def cond_sex(sex: int) -> bytes:
    """0 = Male, 1 = Female."""
    return cond(OP_EQ, FN_GET_SEX, sex, 1.0)


def cond_next_rank_missing(next_fid: int | None) -> list[bytes]:
    """Rank gating: this rank's entry applies only while the next rank is not owned."""
    return [cond_not_has_perk(next_fid)] if next_fid else []


def next_rank_conds(rank_fids: list[int], idx: int) -> list[bytes]:
    return cond_next_rank_missing(rank_fids[idx + 1] if idx + 1 < len(rank_fids) else None)


# Weapon-class keyword condition sets. HasKeyword sets gate PRKC weapon tabs; Worn sets gate ability SPEL effects.
_PISTOL, _RIFLE, _AUTO, _HEAVY = KW_WEAPON_PISTOL, KW_WEAPON_RIFLE, KW_WEAPON_AUTOMATIC, KW_WEAPON_HEAVY
_WEAPON_CLASS_KEYWORDS: dict[str, list[tuple[int, float]]] = {
    "pistol_nonauto": [(_PISTOL, 1.0), (_AUTO, 0.0), (_HEAVY, 0.0)],
    "rifle_nonauto": [(_RIFLE, 1.0), (_AUTO, 0.0), (_HEAVY, 0.0)],
    "auto": [(_AUTO, 1.0), (_HEAVY, 0.0)],
    "heavy": [(_HEAVY, 1.0)],
}
WEAPON_TAB_CONDS: dict[str, list[bytes]] = {
    **{name: [cond_has_keyword(kw, want) for kw, want in kws] for name, kws in _WEAPON_CLASS_KEYWORDS.items()},
    "unarmed": [cond_has_keyword(KW_WEAPON_UNARMED)],
    "melee": [
        cond_has_keyword(KW_WEAPON_MELEE_1H, is_or=True),
        cond_has_keyword(KW_WEAPON_MELEE_2H, is_or=True),
    ],
    "unarmed_or_melee": [
        cond_has_keyword(KW_WEAPON_UNARMED, is_or=True),
        cond_has_keyword(KW_WEAPON_MELEE_1H, is_or=True),
        cond_has_keyword(KW_WEAPON_MELEE_2H, is_or=True),
    ],
    "ranged_not_melee": [
        cond_has_keyword(KW_WEAPON_MELEE_1H, 0.0),
        cond_has_keyword(KW_WEAPON_MELEE_2H, 0.0),
        cond_has_keyword(KW_WEAPON_UNARMED, 0.0),
    ],
    "silenced": [cond_has_keyword(KW_HAS_SILENCER)],
}
WORN_WEAPON_CONDS: dict[str, list[bytes]] = {
    name: [cond_worn_keyword(kw, want) for kw, want in kws] for name, kws in _WEAPON_CLASS_KEYWORDS.items()
}
# Equipped-weapon gates for "while unarmed / while wielding melee" damage reduction.
WORN_EQUIPPED_CONDS: dict[str, list[bytes]] = {
    "unarmed": [
        cond_worn_keyword(kw, 0.0)
        for kw in (
            KW_WEAPON_BALLISTIC,
            KW_WEAPON_LASER,
            KW_WEAPON_PLASMA,
            KW_WEAPON_HEAVY,
            KW_WEAPON_PISTOL,
            KW_WEAPON_RIFLE,
            KW_WEAPON_MELEE_1H,
            KW_WEAPON_MELEE_2H,
        )
    ],
    "melee": [cond_worn_keyword(KW_WEAPON_MELEE_1H, is_or=True), cond_worn_keyword(KW_WEAPON_MELEE_2H)],
}


# --------------------------------------------------------------------------------------
# Entry-point blocks
# --------------------------------------------------------------------------------------
def _ep_header(ep: int, fn: int, tabs: int, prio: int, conds: dict[int, list[bytes]]) -> list[bytes]:
    out = [pack_sub("PRKE", struct.pack("<BBB", 2, 0, prio)), pack_sub("DATA", struct.pack("<BBB", ep, fn, tabs))]
    for tab in sorted(conds):
        if conds[tab]:
            out.append(pack_sub("PRKC", struct.pack("<B", tab)))
            out.extend(conds[tab])
    return out


def ep_float(ep: int, fn: int, tabs: int, value: float, conds: dict[int, list[bytes]], prio: int = 0) -> list[bytes]:
    """Entry point with a float EPFD (function 3 = multiply, 2 = add, ...). ``conds`` maps PRKC tab -> CTDAs."""
    return [
        *_ep_header(ep, fn, tabs, prio, conds),
        pack_sub("EPFT", struct.pack("<B", 1)),
        pack_sub("EPFD", struct.pack("<f", value)),
        pack_sub("PRKF", b""),
    ]


def ep_spell(ep: int, tabs: int, spell_fid: int, conds: dict[int, list[bytes]], prio: int = 0) -> list[bytes]:
    """Entry point that casts a spell (function 10 = add leveled-list/spell)."""
    return [
        *_ep_header(ep, 10, tabs, prio, conds),
        pack_sub("EPFT", struct.pack("<B", 5)),
        pack_sub("EPFD", struct.pack("<I", spell_fid)),
        pack_sub("PRKF", b""),
    ]


def prke_ability(spel_fid: int) -> list[bytes]:
    """Non-entry-point PRKE block granting an ability spell."""
    return [
        pack_sub("PRKE", struct.pack("<BBB", 1, 0, 0)),
        pack_sub("DATA", struct.pack("<I", spel_fid)),
        pack_sub("PRKF", b""),
    ]


# --------------------------------------------------------------------------------------
# Vanilla PERK splitting
# --------------------------------------------------------------------------------------
def split_prke_blocks(
    subs: Iterable[tuple[str, bytes]],
) -> tuple[list[tuple[str, bytes]], list[list[tuple[str, bytes]]]]:
    """Split PERK subrecords into (header subs, PRKE..PRKF blocks)."""
    header: list[tuple[str, bytes]] = []
    blocks: list[list[tuple[str, bytes]]] = []
    block: list[tuple[str, bytes]] | None = None
    for tag, data in subs:
        if tag == "PRKE":
            block = [(tag, data)]
        elif block is not None:
            block.append((tag, data))
            if tag == "PRKF":
                blocks.append(block)
                block = None
        else:
            header.append((tag, data))
    return header, blocks


def block_entry_point(block: list[tuple[str, bytes]]) -> int | None:
    """Entry-point id (first byte of the block's 3-byte DATA), or None for non-entry-point blocks."""
    return next((d[0] for t, d in block if t == "DATA" and len(d) == 3), None)


class PerkBuilder(EspBuilder):
    """Base for PERK(+SPEL) plugins rebuilt from vanilla perks. Subclasses call ``self.perk(...)`` in ``groups()``."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.perk_records: list[bytes] = []
        self.spel_records: list[bytes] = []
        self.perk_texts: dict[int, tuple[str, str]] = {}  # fid -> (FULL, DESC)
        self.spel_fids: list[int] = []

    # -- vanilla access -------------------------------------------------------------
    @staticmethod
    def vanilla_perk(edid: str) -> dict[str, Any]:
        return next(p for p in vanilla_records("PERK") if p["edid"] == edid)

    def perk_fid(self, edid: str) -> int:
        p = self.vanilla_perk(edid)
        return remap_fid(p["fid"], p["esm_idx"])

    def rank_fids(self, edids: list[str]) -> list[int]:
        return [self.perk_fid(e) for e in edids]

    # -- record builders ------------------------------------------------------------
    def perk(
        self,
        edid: str,
        full: str,
        desc: str,
        effects: list[bytes],
        *,
        keep_non_ep: bool = False,
        keep_eps: Iterable[int] = (),
    ) -> None:
        """Rebuild vanilla perk ``edid`` with new FULL/DESC and ``effects`` appended after kept vanilla blocks."""
        p = self.vanilla_perk(edid)
        esm_idx, keep = p["esm_idx"], set(keep_eps)
        header, blocks = split_prke_blocks(p["subs"])
        subs: list[bytes] = []
        for tag, data in header:
            if tag == "FULL":
                data = zstr(full)
            elif tag == "DESC":
                data = zstr(desc)
            elif tag == "NNAM" and len(data) == 4:
                data = struct.pack("<I", remap_fid(struct.unpack("<I", data)[0], esm_idx))
            subs.append(pack_sub(tag, data))
        if keep_non_ep:  # quest-stage (0) and ability (1) blocks, with ability spell FormIDs remapped
            for block in blocks:
                if block[0][1][0] not in (0, 1):
                    continue
                for tag, data in block:
                    if tag == "DATA" and block[0][1][0] == 1 and len(data) == 4:
                        data = struct.pack("<I", remap_fid(struct.unpack("<I", data)[0], esm_idx))
                    subs.append(pack_sub(tag, data))
        for block in blocks:
            if block_entry_point(block) in keep:
                subs.extend(pack_sub(tag, data) for tag, data in block)
        fid = remap_fid(p["fid"], esm_idx)
        self.perk_records.append(pack_rec("PERK", p["flags"], fid, p["ver"], b"".join(subs + effects)))
        self.perk_texts[fid] = (full, desc)

    def ability_spel(
        self,
        fid: int,
        edid: str,
        full: str,
        effects: list[tuple[int, float, list[bytes]]],
        *,
        etyp: int = ETYP_EITHER_HAND,
    ) -> None:
        """Ability SPEL with (MGEF, magnitude, CTDAs) effects."""
        subs = [
            ("EDID", zstr(edid)),
            ("OBND", bytes(12)),
            ("FULL", zstr(full)),
            ("ETYP", struct.pack("<I", etyp)),
            ("DESC", b"\x00"),
            ("SPIT", VANILLA_ABILITY_SPIT),
        ]
        payload = pack_subs(subs)
        for mgef, magnitude, conds in effects:
            payload += pack_sub("EFID", struct.pack("<I", mgef)) + pack_sub(
                "EFIT", struct.pack("<fII", magnitude, 0, 0)
            )
            payload += b"".join(conds)
        self.spel_records.append(pack_rec("SPEL", 0, fid, PERK_RECORD_VERSION, payload))
        self.spel_fids.append(fid)

    def ranked_spel_conds(self, rank_fids: list[int], idx: int, extra: list[bytes]) -> list[bytes]:
        """Conditions for rank ``idx`` of a ranked ability: has this rank, lacks the next, plus ``extra``."""
        return [cond_has_perk(rank_fids[idx]), *next_rank_conds(rank_fids, idx), *extra]

    # -- EspBuilder plumbing --------------------------------------------------------
    def perk_groups(self) -> list[tuple[str, list[bytes]]]:
        groups = []
        if self.spel_records:
            groups.append(("SPEL", self.spel_records))
        if self.perk_records:
            groups.append(("PERK", self.perk_records))
        return groups

    def verify(self, esp: ParsedEsp) -> None:
        perks = esp.by_fid("PERK")
        assert len(perks) == len(self.perk_records) == len(self.perk_texts), "PERK count mismatch"
        assert len(esp.records("SPEL")) == len(self.spel_records), "SPEL count mismatch"
        for fid, (full, desc) in self.perk_texts.items():
            rec = perks[fid]
            assert rec.first("FULL") == zstr(full), rec.edid
            assert rec.first("DESC") == zstr(desc), rec.edid
        for fid in self.spel_fids:
            assert fid in esp.by_fid("SPEL"), hex(fid)
