"""Builder for NHHR_Opt_Perk_Medic.esp (base Stimpak/RadAway ALCH overrides + 4-rank Medic + Medicine Bobblehead).

Values: src/configs/esp/NHHR_Opt_Perk_Medic.yml. Base Stimpak/RadAway subrecords (meshes, keywords, sounds, limb &
Survival effects) and vanilla Medic SNAM are read from the installed game at build time so game updates propagate.
"""

from __future__ import annotations

import struct
from typing import Any

from src.common.esp import EspBuilder, EspPaths, ParsedEsp, build_esp, ctda_has_perk, pack_rec, pack_subs, run_cli, zstr
from src.common.esp_constants import (
    ALCH_RADAWAY,
    ALCH_STIMPAK,
    EP_FN_MULTIPLY,
    EP_MOD_SPELL_DUR,
    EP_MOD_SPELL_MAG,
    EPFT_FLOAT,
    FN_HAS_MAGIC_EFFECT_KEYWORD,
    KW_CHEM_RADAWAY,
    KW_CHEM_STIMPAK,
    MGEF_RADAWAY,
    MGEF_STIM_HEAL,
    PERK_HIDDEN_FLAG,
    PRKC_OWNER,
    PRKC_WEAPON_OR_SPELL,
    PRKE_ENTRY_POINT,
    RECORD_VERSION_CURRENT,
    TABS_SPELL,
)
from src.common.esp_spells import attribute_requirement, ctda_has_effect_keyword, perk_header_subs
from src.common.vanilla import vanilla_record, vanilla_sub


class Builder(EspBuilder):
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
        dur_mult = rank["duration"] / float(self.base["duration"])
        mag_mult = (rank["heal_pct"] / rank["duration"]) / self.base["stimpak_hp_per_second"]
        return dur_mult, mag_mult

    # ---- ALCH overrides (copied from installed game, replacing FULL/DESC and primary EFIT) --
    @staticmethod
    def override_alch(
        formid: int,
        full_name: str,
        target_mgef: int,
        rate: float,
        duration: int,
        *,
        desc_text: str | None = None,
    ) -> bytes:
        van = vanilla_record("ALCH", formid)
        subs: list[tuple[str, bytes]] = []
        current_mgef: int | None = None
        for tag, data in van["subs"]:
            if tag == "FULL":
                subs.append(("FULL", zstr(full_name)))
            elif tag == "DESC":
                if desc_text is not None:
                    subs.append(("DESC", zstr(desc_text)))
            elif tag == "DNAM":
                continue  # empty localized addiction name in vanilla (0x00000000)
            elif tag == "EFID":
                current_mgef = struct.unpack("<I", data)[0]
                subs.append((tag, data))
            elif tag == "EFIT" and current_mgef == int(target_mgef):
                subs.append(("EFIT", struct.pack("<fII", rate, 0, duration)))
            else:
                subs.append((tag, data))
        return pack_rec("ALCH", van["flags"], van["fid"], van["ver"], pack_subs(subs))

    # ---- perks ----------------------------------------------------------------------------
    @staticmethod
    def entry_point(ep: int, priority: int, epfb: int, keyword: int, mult: float, gate_perk: int | None):
        subs = [
            ("PRKE", struct.pack("<BBB", PRKE_ENTRY_POINT, 0, priority)),
            ("DATA", struct.pack("<BBB", ep, EP_FN_MULTIPLY, TABS_SPELL)),
        ]
        if gate_perk is not None:
            subs += [("PRKC", struct.pack("<B", PRKC_OWNER)), ("CTDA", ctda_has_perk(gate_perk, 0.0))]
        subs += [
            ("PRKC", struct.pack("<B", PRKC_WEAPON_OR_SPELL)),
            ("CTDA", ctda_has_effect_keyword(keyword)),
            ("EPFT", struct.pack("<B", EPFT_FLOAT)),
            ("EPFB", struct.pack("<H", epfb)),
            ("EPFD", struct.pack("<f", mult)),
            ("PRKF", b""),
        ]
        return subs

    def medic_perk(self, index: int, snam: bytes) -> bytes:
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
            snam,
            next_fid,
        )
        dur_mult, mag_mult = self.rank_multipliers(rank)
        subs += self.entry_point(EP_MOD_SPELL_DUR, 3, 0, KW_CHEM_STIMPAK, dur_mult, gate)
        subs += self.entry_point(EP_MOD_SPELL_DUR, 2, 1, KW_CHEM_RADAWAY, dur_mult, gate)
        subs += self.entry_point(EP_MOD_SPELL_MAG, 1, 2, KW_CHEM_STIMPAK, mag_mult, gate)
        subs += self.entry_point(EP_MOD_SPELL_MAG, 0, 3, KW_CHEM_RADAWAY, mag_mult, gate)
        return pack_rec("PERK", 0, rank["formid"], RECORD_VERSION_CURRENT, pack_subs(subs))

    def bobblehead_perk(self) -> bytes:
        bobble = self.cfg["bobblehead"]
        subs = [
            ("EDID", zstr(bobble["edid"])),
            ("FULL", zstr(bobble["name"])),
            ("DESC", zstr(self.fmt(self.cfg["bobblehead_desc"]))),
            ("DATA", struct.pack("<BBBBB", 0, 0, 1, 0, 1)),  # not playable, hidden (vanilla)
            *self.entry_point(EP_MOD_SPELL_MAG, 0, 0, KW_CHEM_STIMPAK, self.cfg["bobblehead_mult"], None),
        ]
        return pack_rec("PERK", PERK_HIDDEN_FLAG, bobble["formid"], RECORD_VERSION_CURRENT, pack_subs(subs))

    def groups(self) -> list[tuple[str, list[bytes]]]:
        base = self.base
        base_rads = int(base["radaway_rads_per_second"] * base["duration"])
        alchs = [
            self.override_alch(
                ALCH_STIMPAK, "Stimpak", MGEF_STIM_HEAL, base["stimpak_hp_per_second"], base["duration"]
            ),
            self.override_alch(
                ALCH_RADAWAY,
                "RadAway",
                MGEF_RADAWAY,
                base["radaway_rads_per_second"],
                base["duration"],
                desc_text=f"Removes {base_rads} Rads.",
            ),
        ]
        snam = vanilla_sub(vanilla_record("PERK", self.cfg["ranks"][0]["formid"]), "SNAM")
        perks = [self.medic_perk(i, snam) for i in range(len(self.cfg["ranks"]))]
        return [("ALCH", alchs), ("PERK", [*perks, self.bobblehead_perk()])]

    @staticmethod
    def entry_multipliers(perk) -> dict[tuple[int, int], float]:
        found, ep, kw = {}, 0, 0
        for tag, data in perk.subs:
            if tag == "DATA" and len(data) == 3:
                ep = data[0]
            elif tag == "CTDA" and struct.unpack_from("<H", data, 8)[0] == FN_HAS_MAGIC_EFFECT_KEYWORD:
                kw = struct.unpack_from("<I", data, 12)[0]
            elif tag == "EPFD":
                found[(ep, kw)] = struct.unpack("<f", data)[0]
        return found

    def verify(self, esp: ParsedEsp) -> None:
        base, perks = self.base, esp.by_fid("PERK")
        stim = struct.unpack("<fII", esp.by_fid("ALCH")[int(ALCH_STIMPAK)].first("EFIT"))
        assert stim == (base["stimpak_hp_per_second"], 0, base["duration"])
        for rank in self.cfg["ranks"]:
            mults = self.entry_multipliers(perks[rank["formid"]])
            duration = base["duration"] * mults[(EP_MOD_SPELL_DUR, int(KW_CHEM_STIMPAK))]
            heal = base["stimpak_hp_per_second"] * mults[(EP_MOD_SPELL_MAG, int(KW_CHEM_STIMPAK))] * duration
            rads = base["radaway_rads_per_second"] * mults[(EP_MOD_SPELL_MAG, int(KW_CHEM_RADAWAY))] * duration
            assert abs(duration - rank["duration"]) < 1e-4, rank["edid"]
            assert abs(heal - rank["heal_pct"]) < 1e-3, rank["edid"]
            assert abs(rads - rank["heal_pct"] * self.rads_per_pct) < 1e-2, rank["edid"]
        bobble = self.entry_multipliers(perks[self.cfg["bobblehead"]["formid"]])
        assert abs(bobble[(EP_MOD_SPELL_MAG, int(KW_CHEM_STIMPAK))] - self.cfg["bobblehead_mult"]) < 1e-5


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
