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
from src.common.esp_constants import (
    ABILITY_SPIT,
    EMPTY_OBND,
    EP_FN_ADD_SPELL,
    EPFT_FLOAT,
    EPFT_FORMID,
    ETYP_EITHER_HAND,
    FN_GET_HEALTH_PERCENTAGE,
    FN_GET_RANDOM_PERCENT,
    FN_GET_SEX,
    FN_HAS_PERK,
    FN_WORN_HAS_KEYWORD,
    FORMID_LOCAL_MASK,
    FORMID_MASTER_MASK,
    FORMID_MASTER_SHIFT,
    KW_HAS_SILENCER,
    KW_QUICKKEY_GUN,
    KW_WEAPON_ALIEN_BLASTER,
    KW_WEAPON_ASSAULT_RIFLE,
    KW_WEAPON_AUTOMATIC,
    KW_WEAPON_BALLISTIC,
    KW_WEAPON_HEAVY,
    KW_WEAPON_LASER,
    KW_WEAPON_MELEE_1H,
    KW_WEAPON_MELEE_2H,
    KW_WEAPON_PISTOL,
    KW_WEAPON_PLASMA,
    KW_WEAPON_RIFLE,
    KW_WEAPON_SHOTGUN,
    KW_WEAPON_UNARMED,
    OP_EQ,
    OP_EQ_OR,
    OP_LE,
    PRKE_ABILITY,
    PRKE_ENTRY_POINT,
    RECORD_VERSION_CURRENT,
)
from src.common.vanilla import ESMS, vanilla_records

# --------------------------------------------------------------------------------------
# Masters / FormID remapping
# --------------------------------------------------------------------------------------
FALLOUT4_MASTERS = ("Fallout4.esm",)
DLC_FACTION_MASTERS = ("Fallout4.esm", "DLCCoast.esm", "DLCNukaWorld.esm")

PERK_RECORD_VERSION = RECORD_VERSION_CURRENT
FN_GET_PERK_RANK = FN_HAS_PERK


def remap_fid(fid: int, esm_idx: int, masters: tuple[str, ...] = DLC_FACTION_MASTERS) -> int:
    """Map a vanilla-resolved FormID (plugin-index space of ``vanilla_records``) to ``masters`` indexes."""
    if esm_idx == 0 or (fid >> FORMID_MASTER_SHIFT) & FORMID_MASTER_MASK == 0:
        return fid & FORMID_LOCAL_MASK
    master_idx = masters.index(ESMS[esm_idx])
    return (master_idx << FORMID_MASTER_SHIFT) | (fid & FORMID_LOCAL_MASK)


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
        cond_has_keyword(KW_WEAPON_MELEE_2H),
    ],
    "unarmed_or_melee": [
        cond_has_keyword(KW_WEAPON_UNARMED, is_or=True),
        cond_has_keyword(KW_WEAPON_MELEE_1H, is_or=True),
        cond_has_keyword(KW_WEAPON_MELEE_2H),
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
# Unarmed negates weapon-class keywords instead of `ObjectTypeWeapon == 0 OR WeaponTypeUnarmed == 1` because
# grenades/mines carry ObjectTypeWeapon in the throwable slot and would disable DR for bare-fisted players.
WORN_EQUIPPED_CONDS: dict[str, list[bytes]] = {
    "unarmed": [
        cond_worn_keyword(kw, 0.0)
        for kw in (
            KW_WEAPON_BALLISTIC,
            KW_WEAPON_LASER,
            KW_WEAPON_PLASMA,
            KW_WEAPON_ALIEN_BLASTER,
            KW_WEAPON_HEAVY,
            KW_WEAPON_PISTOL,
            KW_WEAPON_RIFLE,
            KW_WEAPON_ASSAULT_RIFLE,
            KW_WEAPON_SHOTGUN,
            KW_WEAPON_MELEE_1H,
            KW_WEAPON_MELEE_2H,
            KW_QUICKKEY_GUN,
        )
    ],
    "melee": [cond_worn_keyword(KW_WEAPON_MELEE_1H, is_or=True), cond_worn_keyword(KW_WEAPON_MELEE_2H)],
}


# --------------------------------------------------------------------------------------
# Entry-point blocks
# --------------------------------------------------------------------------------------
def _ep_header(ep: int, fn: int, tabs: int, prio: int, conds: dict[int, list[bytes]], *, rank: int = 0) -> list[bytes]:
    out = [
        pack_sub("PRKE", struct.pack("<BBB", PRKE_ENTRY_POINT, rank, prio)),
        pack_sub("DATA", struct.pack("<BBB", ep, fn, tabs)),
    ]
    for tab in sorted(conds):
        if conds[tab]:
            out.append(pack_sub("PRKC", struct.pack("<B", tab)))
            out.extend(conds[tab])
    return out


def ep_float(
    ep: int,
    fn: int,
    tabs: int,
    value: float,
    conds: dict[int, list[bytes]],
    prio: int = 0,
    *,
    rank: int = 0,
) -> list[bytes]:
    """Entry point with a float EPFD (EP_FN_MULTIPLY / EP_FN_ADD...). ``conds`` maps PRKC tab -> CTDAs."""
    return [
        *_ep_header(ep, fn, tabs, prio, conds, rank=rank),
        pack_sub("EPFT", struct.pack("<B", EPFT_FLOAT)),
        pack_sub("EPFD", struct.pack("<f", value)),
        pack_sub("PRKF", b""),
    ]


def ep_spell(ep: int, tabs: int, spell_fid: int, conds: dict[int, list[bytes]], prio: int = 0) -> list[bytes]:
    """Entry point that casts a spell (EP_FN_ADD_SPELL)."""
    return [
        *_ep_header(ep, EP_FN_ADD_SPELL, tabs, prio, conds),
        pack_sub("EPFT", struct.pack("<B", EPFT_FORMID)),
        pack_sub("EPFD", struct.pack("<I", spell_fid)),
        pack_sub("PRKF", b""),
    ]


def prke_ability(spel_fid: int) -> list[bytes]:
    """Non-entry-point PRKE block granting an ability spell."""
    return [
        pack_sub("PRKE", struct.pack("<BBB", PRKE_ABILITY, 0, 0)),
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


def clean_trailing_or(subs: list[tuple[str, bytes]]) -> list[tuple[str, bytes]]:
    """Clear Bethesda's stray trailing OR flag on any CTDA not immediately followed by another CTDA."""
    out: list[tuple[str, bytes]] = []
    for idx, (tag, data) in enumerate(subs):
        if tag == "CTDA" and (data[0] & 1):
            next_is_ctda = idx + 1 < len(subs) and subs[idx + 1][0] == "CTDA"
            if not next_is_ctda:
                data = bytes([data[0] & ~1]) + data[1:]
        out.append((tag, data))
    return out


class PerkBuilder(EspBuilder):
    """Base for PERK(+SPEL) plugins rebuilt from vanilla perks. Subclasses call ``self.perk(...)`` in ``groups()``."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.perk_records: list[bytes] = []
        self.spel_records: list[bytes] = []
        self.mesg_records: list[bytes] = []
        self.perk_texts: dict[int, tuple[str | None, str]] = {}  # fid -> (FULL or None, DESC)
        self.mesg_texts: dict[int, tuple[str | None, str]] = {}  # fid -> (FULL or None, DESC)
        self.perk_levels: dict[int, int] = {}  # fid -> minLevel (DATA[1])
        self.spel_fids: list[int] = []

    # -- vanilla access -------------------------------------------------------------
    def vanilla_perk(self, edid: str) -> dict[str, Any]:
        matches = [p for p in vanilla_records("PERK") if p["edid"] == edid and p["esm"] in self.active_masters]
        return matches[-1]

    @property
    def active_masters(self) -> tuple[str, ...]:
        return tuple(self.cfg.get("masters", self.masters))

    def perk_fid(self, edid: str) -> int:
        p = self.vanilla_perk(edid)
        return remap_fid(p["fid"], p["esm_idx"], self.active_masters)

    def rank_fids(self, edids: list[str]) -> list[int]:
        return [self.perk_fid(e) for e in edids]

    # -- record builders ------------------------------------------------------------
    def perk(
        self,
        edid: str,
        full: str | None,
        desc: str,
        effects: list[bytes],
        *,
        level: int | None = None,
        num_ranks: int | None = None,
        keep_non_ep: bool = False,
        keep_eps: Iterable[int] = (),
    ) -> None:
        """Rebuild vanilla perk ``edid`` with new FULL/DESC and ``effects`` appended after kept vanilla blocks.

        Pass ``full=None`` for hidden NPC perks without a display name (omits any localized FULL subrecord).
        """
        p = self.vanilla_perk(edid)
        esm_idx, keep = p["esm_idx"], set(keep_eps)
        header, blocks = split_prke_blocks(p["subs"])
        subs: list[bytes] = []
        for tag, data in header:
            if tag == "FULL":
                if full is None:
                    continue
                data = zstr(full)
            elif tag == "DESC":
                data = zstr(desc)
            elif tag == "DATA" and len(data) >= 3:
                lvl_byte = bytes([level]) if level is not None else data[1:2]
                ranks_byte = bytes([num_ranks]) if num_ranks is not None else data[2:3]
                data = data[:1] + lvl_byte + ranks_byte + data[3:]
            elif tag == "NNAM" and len(data) == 4:
                data = struct.pack("<I", remap_fid(struct.unpack("<I", data)[0], esm_idx, self.active_masters))
            subs.append(pack_sub(tag, data))
        if keep_non_ep:  # quest-stage (0) and ability (1) blocks, with ability spell FormIDs remapped
            for block in blocks:
                if block[0][1][0] not in (0, 1):
                    continue
                for tag, data in block:
                    if tag == "DATA" and block[0][1][0] == 1 and len(data) == 4:
                        data = struct.pack("<I", remap_fid(struct.unpack("<I", data)[0], esm_idx, self.active_masters))
                    subs.append(pack_sub(tag, data))
        for block in blocks:
            if block_entry_point(block) in keep:
                subs.extend(pack_sub(tag, data) for tag, data in clean_trailing_or(block))
        fid = remap_fid(p["fid"], esm_idx, self.active_masters)
        self.perk_records.append(pack_rec("PERK", p["flags"], fid, p["ver"], b"".join(subs + effects)))
        self.perk_texts[fid] = (full, desc)
        if level is not None:
            self.perk_levels[fid] = level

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
            ("OBND", EMPTY_OBND),
            ("FULL", zstr(full)),
            ("ETYP", struct.pack("<I", etyp)),
            ("DESC", b"\x00"),
            ("SPIT", ABILITY_SPIT),
        ]
        payload = pack_subs(subs)
        for mgef, magnitude, conds in effects:
            payload += pack_sub("EFID", struct.pack("<I", mgef)) + pack_sub(
                "EFIT", struct.pack("<fII", magnitude, 0, 0)
            )
            payload += b"".join(conds)
        self.spel_records.append(pack_rec("SPEL", 0, fid, PERK_RECORD_VERSION, payload))
        self.spel_fids.append(fid)

    def mesg(self, edid: str, desc: str, *, full: str | None = None) -> None:
        """Rebuild vanilla MESG ``edid`` with ASCII DESC (and optional ASCII FULL)."""
        matches = [m for m in vanilla_records("MESG") if m["edid"] == edid and m["esm"] in self.active_masters]
        van = matches[-1]
        subs: list[bytes] = []
        for tag, data in van["subs"]:
            if tag == "DESC":
                data = zstr(desc)
            elif tag == "FULL" and full is not None:
                data = zstr(full)
            subs.append(pack_sub(tag, data))
        fid = remap_fid(van["fid"], van["esm_idx"], self.active_masters)
        self.mesg_records.append(pack_rec("MESG", van["flags"], fid, van["ver"], b"".join(subs)))
        self.mesg_texts[fid] = (full, desc)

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
        if self.mesg_records:
            groups.append(("MESG", self.mesg_records))
        return groups

    def verify(self, esp: ParsedEsp) -> None:
        perks = esp.by_fid("PERK")
        assert len(perks) == len(self.perk_records) == len(self.perk_texts), "PERK count mismatch"
        assert len(esp.records("SPEL")) == len(self.spel_records), "SPEL count mismatch"
        mesgs = esp.by_fid("MESG")
        assert len(mesgs) == len(self.mesg_records) == len(self.mesg_texts), "MESG count mismatch"
        for fid, (full, desc) in self.perk_texts.items():
            rec = perks[fid]
            if full is not None:
                assert rec.first("FULL") == zstr(full), rec.edid
            else:
                assert rec.first("FULL") is None, rec.edid
            assert rec.first("DESC") == zstr(desc), rec.edid
            if fid in self.perk_levels:
                assert rec.first("DATA")[1] == self.perk_levels[fid], rec.edid
        for fid, (full, desc) in self.mesg_texts.items():
            rec = mesgs[fid]
            if full is not None:
                assert rec.first("FULL") == zstr(full), rec.edid
            assert rec.first("DESC") == zstr(desc), rec.edid
        for fid in self.spel_fids:
            assert fid in esp.by_fid("SPEL"), hex(fid)
