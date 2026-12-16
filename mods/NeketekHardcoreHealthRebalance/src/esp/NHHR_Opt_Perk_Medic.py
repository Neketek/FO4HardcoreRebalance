"""Builder for NHHR_Opt_Perk_Medic.esp (base Stimpak/RadAway ALCH overrides + 4-rank Medic + Medicine Bobblehead).

Values: src/configs/esp/NHHR_Opt_Perk_Medic.yml. Medic ranks are expressed as duration/magnitude multipliers on
the overridden base Stimpak (5.0 %/s x 4 s) and RadAway (50 Rads/s x 4 s) so changing the base keeps ranks consistent.
"""

from __future__ import annotations

import struct
from typing import Any

from src.common.esp import (
    EspBuilder,
    EspPaths,
    ParsedEsp,
    build_esp,
    ctda_has_perk,
    pack_rec,
    pack_subs,
    run_cli,
    zstr,
)
from src.common.esp_spells import (
    HAS_MAGIC_EFFECT_KEYWORD,
    Effect,
    attribute_requirement,
    ctda_has_effect_keyword,
    effect_subs,
    perk_header_subs,
)

# Vanilla Fallout4.esm FormIDs
ALCH_STIMPAK = 0x00023736  # Stimpak
ALCH_RADAWAY = 0x00023742  # RadAway
MGEF_STIM_HEAL = 0x0021DDB8  # RestoreHealthStimpak
MGEF_COMPANION_RADS = 0x00018A86  # RestoreRadsCompanion
MGEF_CONDITION_LIMBS = (
    0x0005C529,  # RestoreConditionHead
    0x0005C52C,  # RestoreConditionLeftArm
    0x0005C52D,  # RestoreConditionLeftLeg
    0x0005C52A,  # RestoreConditionRightArm
    0x0005C52B,  # RestoreConditionRightLeg
    0x0005C52E,  # RestoreConditionTorso
)
MGEF_RADAWAY = 0x00023738  # RestoreRadsChem
MGEF_IMMUNODEFICIENCY = 0x00249F2F  # HC_ImmunodeficiencyDescription
KW_STIMPAK = 0x0004C948  # ChemTypeStimpack
KW_RADAWAY = 0x0006FA1B  # ChemTypeRadaway

# Perk entry points: Mod Spell Magnitude / Mod Spell Duration, function Multiply, tab Spell
EP_MOD_SPELL_MAG = 0x1D
EP_MOD_SPELL_DUR = 0x1E
FN_MULTIPLY = 3
TAB_SPELL = 3

MEDIC_SNAM = bytes.fromhex("32761a00")  # vanilla Medic icon
STIMPAK_LIMB_CTDA = bytes.fromhex("009b1b000000803f4a00000046080000000000000000000000000000ffffffff")
RADAWAY_SURVIVAL_CTDA = bytes.fromhex("009b1b000000803f4a0000008a080000000000000000000000000000ffffffff")

# Vanilla ALCH subrecords preserved verbatim (only FULL/DESC are ASCII, and effect values are overridden)
STIMPAK_HEAD = [
    ("EDID", zstr("Stimpak")),
    ("OBND", bytes.fromhex("fbfff3ff000006000b000200")),
    ("PTRN", bytes.fromhex("5e8d2400")),
    ("FULL", zstr("Stimpak")),
    ("KSIZ", struct.pack("<I", 2)),
    ("KWDA", bytes.fromhex("3d4c1800eb4a0f00")),
    ("MODL", zstr("Props\\Stimpack01.nif")),
    (
        "MODT",
        bytes.fromhex(
            "0400000005000000000000000300000000000000fa74baa364647300b7d70ce1"
            "2318bcc064647300b7d70ce13df1692064647300b7d70ce1cde992d864647300"
            "1cdb88c5ce353c09646473001cdb88c5"
        ),
    ),
    ("YNAM", bytes.fromhex("479c2400")),
    ("DATA", bytes.fromhex("cdcccc3d")),
    ("ENIT", bytes.fromhex("30000000010001000000000000000000f2ba0200")),
]
RADAWAY_HEAD = [
    ("EDID", zstr("RadAway")),
    ("OBND", bytes.fromhex("f6fff9ff0000110008000500")),
    ("PTRN", bytes.fromhex("5bf41e00")),
    ("FULL", zstr("RadAway")),
    ("KSIZ", struct.pack("<I", 3)),
    ("KWDA", bytes.fromhex("0b820700519f24007a9f2400")),
    ("MODL", zstr("Props\\RadAway.nif")),
    (
        "MODT",
        bytes.fromhex(
            "04000000040000000000000002000000000000000461221964647300b7d70ce1"
            "dd0d247a64647300b7d70ce1c3e4f19a64647300b7d70ce1cde992d864647300"
            "1cdb88c5"
        ),
    ),
    ("YNAM", bytes.fromhex("469c2400")),
    ("CUSD", bytes.fromhex("66370200")),
]


class Builder(EspBuilder):
    # ---- derived values -------------------------------------------------------------------
    @property
    def base(self) -> dict[str, Any]:
        return self.cfg["base"]

    @property
    def rads_per_pct(self) -> float:
        return self.base["radaway_rads_per_second"] / self.base["stimpak_hp_per_second"]

    def description_fields(self) -> dict[str, Any]:
        ranks = self.cfg["ranks"]
        mult = self.cfg["bobblehead_mult"]
        return {
            **super().description_fields(),
            "base_pct": f"{self.base['stimpak_hp_per_second'] * self.base['duration']:g}",
            "base_duration": self.base["duration"],
            "pcts": "/".join(f"{r['heal_pct']:g}" for r in ranks),
            "durations": "/".join(f"{r['duration']:g}" for r in ranks),
            "levels": "/".join(str(r["level"] or 1) for r in ranks),
            "bobble_pct": f"{round((mult - 1) * 100):g}%",
        }

    def rank_multipliers(self, rank: dict[str, Any]) -> tuple[float, float]:
        """(duration multiplier, magnitude multiplier) relative to the overridden base chem effects."""
        dur_mult = rank["duration"] / float(self.base["duration"])
        mag_mult = (rank["heal_pct"] / rank["duration"]) / self.base["stimpak_hp_per_second"]
        return dur_mult, mag_mult

    # ---- ALCH overrides -------------------------------------------------------------------
    def stimpak(self) -> bytes:
        effects = [
            Effect(MGEF_STIM_HEAL, self.base["stimpak_hp_per_second"], 0, self.base["duration"]),
            Effect(MGEF_COMPANION_RADS, 200.0, 0, 5),
            *(Effect(mgef, 100.0, conditions=(STIMPAK_LIMB_CTDA,)) for mgef in MGEF_CONDITION_LIMBS),
        ]
        return pack_rec("ALCH", 0x20000000, ALCH_STIMPAK, 131, pack_subs([*STIMPAK_HEAD, *effect_subs(effects)]))

    def radaway(self) -> bytes:
        base_rads = int(self.base["radaway_rads_per_second"] * self.base["duration"])
        effects = [
            Effect(MGEF_RADAWAY, self.base["radaway_rads_per_second"], 0, self.base["duration"]),
            Effect(MGEF_IMMUNODEFICIENCY, 60.0, 0, 50, (RADAWAY_SURVIVAL_CTDA,)),
        ]
        subs = [
            *RADAWAY_HEAD,
            ("DESC", zstr(f"Removes {base_rads} Rads.")),
            ("DATA", bytes.fromhex("cdcccc3d")),
            ("ENIT", bytes.fromhex("50000000010001000000000000000000f4ba0200")),
            *effect_subs(effects),
        ]
        return pack_rec("ALCH", 0x20000000, ALCH_RADAWAY, 131, pack_subs(subs))

    # ---- perks ----------------------------------------------------------------------------
    @staticmethod
    def entry_point(ep: int, priority: int, epfb: int, keyword: int, mult: float, gate_perk: int | None):
        subs = [
            ("PRKE", struct.pack("<BBB", 2, 0, priority)),
            ("DATA", struct.pack("<BBB", ep, FN_MULTIPLY, TAB_SPELL)),
        ]
        if gate_perk is not None:
            subs += [("PRKC", b"\x00"), ("CTDA", ctda_has_perk(gate_perk, 0.0))]
        subs += [
            ("PRKC", b"\x01"),
            ("CTDA", ctda_has_effect_keyword(keyword)),
            ("EPFT", b"\x01"),
            ("EPFB", struct.pack("<H", epfb)),
            ("EPFD", struct.pack("<f", mult)),
            ("PRKF", b""),
        ]
        return subs

    def medic_perk(self, index: int) -> bytes:
        ranks = self.cfg["ranks"]
        rank = ranks[index]
        next_fid = ranks[(index + 1) % len(ranks)]["formid"]
        gate = ranks[index + 1]["formid"] if index + 1 < len(ranks) else None
        req = self.cfg["requirement"]
        desc = self.fmt(rank["desc"], rads=f"{rank['heal_pct'] * self.rads_per_pct:g}", **rank)
        subs = perk_header_subs(
            rank["edid"],
            "Medic",
            desc,
            attribute_requirement(req["avif"], req["minimum"]),
            rank["level"],
            len(ranks),
            MEDIC_SNAM,
            next_fid,
        )
        dur_mult, mag_mult = self.rank_multipliers(rank)
        subs += self.entry_point(EP_MOD_SPELL_DUR, 3, 0, KW_STIMPAK, dur_mult, gate)
        subs += self.entry_point(EP_MOD_SPELL_DUR, 2, 1, KW_RADAWAY, dur_mult, gate)
        subs += self.entry_point(EP_MOD_SPELL_MAG, 1, 2, KW_STIMPAK, mag_mult, gate)
        subs += self.entry_point(EP_MOD_SPELL_MAG, 0, 3, KW_RADAWAY, mag_mult, gate)
        return pack_rec("PERK", 0, rank["formid"], 131, pack_subs(subs))

    def bobblehead_perk(self) -> bytes:
        bobble = self.cfg["bobblehead"]
        subs = [
            ("EDID", zstr(bobble["edid"])),
            ("FULL", zstr(bobble["name"])),
            ("DESC", zstr(self.fmt(self.cfg["bobblehead_desc"]))),
            ("DATA", struct.pack("<BBBBB", 0, 0, 1, 0, 1)),  # not playable, hidden (vanilla)
            *self.entry_point(EP_MOD_SPELL_MAG, 0, 0, KW_STIMPAK, self.cfg["bobblehead_mult"], None),
        ]
        return pack_rec("PERK", 0x00000004, bobble["formid"], 131, pack_subs(subs))

    def groups(self) -> list[tuple[str, list[bytes]]]:
        perks = [self.medic_perk(i) for i in range(len(self.cfg["ranks"]))]
        return [("ALCH", [self.stimpak(), self.radaway()]), ("PERK", [*perks, self.bobblehead_perk()])]

    # ---- verification ---------------------------------------------------------------------
    @staticmethod
    def entry_multipliers(perk) -> dict[tuple[int, int], float]:
        """{(entry point, keyword): multiplier} for every entry point of a PERK record."""
        found, ep, kw = {}, 0, 0
        for tag, data in perk.subs:
            if tag == "DATA" and len(data) == 3:
                ep = data[0]
            elif tag == "CTDA" and struct.unpack_from("<H", data, 8)[0] == HAS_MAGIC_EFFECT_KEYWORD:
                kw = struct.unpack_from("<I", data, 12)[0]
            elif tag == "EPFD":
                found[(ep, kw)] = struct.unpack("<f", data)[0]
        return found

    def verify(self, esp: ParsedEsp) -> None:
        base, perks = self.base, esp.by_fid("PERK")
        stim = struct.unpack("<fII", esp.by_fid("ALCH")[ALCH_STIMPAK].first("EFIT"))
        assert stim == (base["stimpak_hp_per_second"], 0, base["duration"])
        for rank in self.cfg["ranks"]:
            mults = self.entry_multipliers(perks[rank["formid"]])
            duration = base["duration"] * mults[(EP_MOD_SPELL_DUR, KW_STIMPAK)]
            heal = base["stimpak_hp_per_second"] * mults[(EP_MOD_SPELL_MAG, KW_STIMPAK)] * duration
            rads = base["radaway_rads_per_second"] * mults[(EP_MOD_SPELL_MAG, KW_RADAWAY)] * duration
            assert abs(duration - rank["duration"]) < 1e-4, rank["edid"]
            assert abs(heal - rank["heal_pct"]) < 1e-3, rank["edid"]
            assert abs(rads - rank["heal_pct"] * self.rads_per_pct) < 1e-2, rank["edid"]
        bobble = self.entry_multipliers(perks[self.cfg["bobblehead"]["formid"]])
        assert abs(bobble[(EP_MOD_SPELL_MAG, KW_STIMPAK)] - self.cfg["bobblehead_mult"]) < 1e-5


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
