"""Builder for NHWR_Core_Perks_Unarmored.esp (Toughness / Refractor unarmored scaling + Rooted DR/ER rebalance).

Values: src/configs/esp/NHWR_Core_Perks_Unarmored.yml. Vanilla SPEL SPIT/effects and PERK requirement CTDA/SNAM are
read from the installed game at build time.
"""

from __future__ import annotations

import struct

from src.common.esp import (
    EspBuilder,
    EspPaths,
    ParsedEsp,
    build_esp,
    ctda,
    pack_rec,
    pack_sub,
    pack_subs,
    run_cli,
    zstr,
)
from src.common.esp_constants import (
    FN_WORN_HAS_KEYWORD,
    KW_ARMOR_TYPE_POWER,
    KW_OBJECT_TYPE_ARMOR,
    KW_RAILROAD_CLOTHING_ARMOR,
    OP_EQ,
    RECORD_VERSION_CURRENT,
)
from src.common.esp_spells import (
    Effect,
    ability_entry_subs,
    has_perk_conditions,
    perk_header_subs,
    spel_record,
)
from src.common.vanilla import vanilla_record, vanilla_sub

ARMOR_KEYWORDS = (KW_OBJECT_TYPE_ARMOR, KW_ARMOR_TYPE_POWER, KW_RAILROAD_CLOTHING_ARMOR)


class Builder(EspBuilder):
    def description_fields(self) -> dict:
        totals = "/".join(str(int(2 * m)) for m in self.cfg["unarmored_magnitudes"])
        rooted_totals = "/".join(str(int(m)) for m in self.cfg["rooted"]["dr_er"])
        return {**super().description_fields(), "totals": totals, "rooted_totals": rooted_totals}

    @property
    def half_magnitudes(self) -> list[float]:
        return [float(m) for m in self.cfg["unarmored_magnitudes"]]

    def ability(self, fam: dict) -> bytes:
        ranks = [p["form_id"] for p in fam["perks"]]
        spit = vanilla_sub(vanilla_record("SPEL", fam["ability"]), "SPIT")
        unarmored_conds = tuple(ctda(OP_EQ, 0.0, FN_WORN_HAS_KEYWORD, kw) for kw in ARMOR_KEYWORDS)
        effects: list[Effect] = []
        for armored_gate in (False, True):
            for idx, mag in enumerate(self.half_magnitudes):
                conds = has_perk_conditions(ranks, idx, adjacent_only=True)
                if armored_gate:
                    conds = (*conds, *unarmored_conds)
                effects.append(Effect(fam["effect"], mag, conditions=conds))
        return spel_record(fam["ability"], fam["ability_edid"], fam["name"], spit, effects)

    def perk(self, fam: dict, idx: int, req_ctda: bytes, snam: bytes) -> bytes:
        perks = fam["perks"]
        perk = perks[idx]
        subs = perk_header_subs(
            perk["edid"],
            fam["name"],
            perk["desc"],
            req_ctda,
            perk["level"],
            len(perks),
            snam,
            perks[(idx + 1) % len(perks)]["form_id"],
        )
        if perk.get("grants_ability", True):
            subs.extend(ability_entry_subs(fam["ability"], 0))
        return pack_rec("PERK", 0, perk["form_id"], RECORD_VERSION_CURRENT, pack_subs(subs))

    def rooted_ability(self) -> bytes:
        rooted = self.cfg["rooted"]
        van = vanilla_record("SPEL", rooted["ability"])
        r1, r2 = (float(m) for m in rooted["dr_er"])
        targets = [r1, r1, r2, r2]
        efit_idx = 0
        subs: list[tuple[str, bytes]] = []
        for tag, data in van["subs"]:
            if tag == "FULL":
                subs.append((tag, zstr(rooted["name"])))
            elif tag == "DESC":
                subs.append((tag, zstr("")))
            elif tag == "EFIT":
                _, area, dur = struct.unpack("<fII", data)
                subs.append((tag, struct.pack("<fII", targets[efit_idx], area, dur)))
                efit_idx += 1
            else:
                subs.append((tag, data))
        assert efit_idx == len(targets), f"Expected {len(targets)} EFITs in AbPerkRooted, got {efit_idx}"
        return pack_rec("SPEL", van["flags"], van["fid"], van["ver"], pack_subs(subs))

    def rooted_perks(self) -> list[bytes]:
        rooted = self.cfg["rooted"]
        records = []
        for perk in rooted["perks"]:
            van = vanilla_record("PERK", perk["form_id"])
            level = perk.get("level")
            fill = {
                "FULL": zstr(rooted["name"]),
                "DESC": zstr(perk["desc"]),
                "EPFD": struct.pack("<f", perk["melee_damage_mult"]),
            }
            subs: list[bytes] = []
            seen_header_data = False
            for tag, data in van["subs"]:
                if tag == "DATA" and not seen_header_data and level is not None and len(data) >= 2:
                    data = data[:1] + bytes([level]) + data[2:]
                    seen_header_data = True
                else:
                    data = fill.get(tag, data)
                subs.append(pack_sub(tag, data))
            records.append(pack_rec("PERK", van["flags"], van["fid"], van["ver"], b"".join(subs)))
        return records

    def groups(self) -> list[tuple[str, list[bytes]]]:
        families = self.cfg["families"]
        perks = []
        for fam in families:
            van_first = vanilla_record("PERK", fam["perks"][0]["form_id"])
            req_ctda, snam = vanilla_sub(van_first, "CTDA"), vanilla_sub(van_first, "SNAM")
            perks.extend(self.perk(fam, i, req_ctda, snam) for i in range(len(fam["perks"])))
        perks.extend(self.rooted_perks())
        spells = [self.ability(f) for f in families] + [self.rooted_ability()]
        return [("SPEL", spells), ("PERK", perks)]

    def verify(self, esp: ParsedEsp) -> None:
        rooted = self.cfg["rooted"]
        family_spels = {f["ability"] for f in self.cfg["families"]}
        spels = esp.by_fid("SPEL")
        assert set(spels) == family_spels | {rooted["ability"]}
        expected_perks = sum(len(f["perks"]) for f in self.cfg["families"]) + len(rooted["perks"])
        assert len(esp.records("PERK")) == expected_perks
        for fid in family_spels:
            mags = [struct.unpack("<fII", d)[0] for d in spels[fid].all("EFIT")]
            assert mags == self.half_magnitudes * 2
        r1, r2 = (float(m) for m in rooted["dr_er"])
        rooted_mags = [struct.unpack("<fII", d)[0] for d in spels[rooted["ability"]].all("EFIT")]
        assert rooted_mags == [r1, r1, r2, r2]
        perks = esp.by_fid("PERK")
        for perk in rooted["perks"]:
            rec = perks[perk["form_id"]]
            assert perk["desc"] in rec.first("DESC").decode("ascii")
            if "level" in perk:
                assert rec.first("DATA")[1] == perk["level"]


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
