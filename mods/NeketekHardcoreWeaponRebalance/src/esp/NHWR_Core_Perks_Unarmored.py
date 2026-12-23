"""Builder for NHWR_Core_Perks_Unarmored.esp (Toughness DR/ER unarmored scaling, Refractor Energy mitigation, Rooted).

Values: src/configs/esp/NHWR_Core_Perks_Unarmored.yml. Vanilla SPEL SPIT/effects and PERK requirement CTDA/SNAM are
read from the installed game at build time.
"""

from __future__ import annotations

import math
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
    DMGT_ENERGY,
    EP_FN_MULTIPLY,
    EP_INCOMING_TYPED_DAMAGE,
    EP_INCOMING_TYPED_SPELL_MAG,
    FN_LAST_HIT_DAMAGE_TYPE,
    FN_WORN_HAS_KEYWORD,
    KW_ARMOR_TYPE_POWER,
    KW_OBJECT_TYPE_ARMOR,
    KW_RAILROAD_CLOTHING_ARMOR,
    MGEF_RESIST_DAMAGE,
    MGEF_RESIST_ENERGY,
    OP_EQ,
    PRKC_DAMAGE_TYPE,
    PRKC_OWNER,
    RECORD_VERSION_CURRENT,
    TABS_TYPED_DAMAGE,
)
from src.common.esp_perks import (
    block_entry_point,
    clean_trailing_or,
    cond,
    ep_float,
    next_rank_conds,
    split_prke_blocks,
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
TOUGHNESS_EFFECTS = (MGEF_RESIST_DAMAGE, MGEF_RESIST_ENERGY)


class Builder(EspBuilder):
    def description_fields(self) -> dict:
        totals = "/".join(str(int(2 * m)) for m in self.cfg["toughness"]["magnitudes"])
        refractor_totals = "/".join(str(int(p["energy_reduction"])) for p in self.cfg["refractor"]["perks"])
        rooted_totals = "/".join(str(int(m)) for m in self.cfg["rooted"]["dr_er"])
        return {
            **super().description_fields(),
            "totals": totals,
            "refractor_totals": refractor_totals,
            "rooted_totals": rooted_totals,
        }

    @property
    def half_magnitudes(self) -> list[float]:
        return [float(m) for m in self.cfg["toughness"]["magnitudes"]]

    def toughness_ability(self) -> bytes:
        tough = self.cfg["toughness"]
        ranks = [p["form_id"] for p in tough["perks"]]
        spit = vanilla_sub(vanilla_record("SPEL", tough["ability"]), "SPIT")
        unarmored_conds = tuple(ctda(OP_EQ, 0.0, FN_WORN_HAS_KEYWORD, kw) for kw in ARMOR_KEYWORDS)
        effects: list[Effect] = []
        # Keep indices 0..9 as AbFortifyResistDamage (1-to-1 with vanilla 0..4 and v2.1.0 0..9)
        # and append AbFortifyResistEnergy at 10..19 so mid-save updates never shift DR onto ER.
        for mgef in TOUGHNESS_EFFECTS:
            for armored_gate in (False, True):
                for idx, mag in enumerate(self.half_magnitudes):
                    conds = has_perk_conditions(ranks, idx, adjacent_only=True)
                    if armored_gate:
                        conds = (*conds, *unarmored_conds)
                    effects.append(Effect(mgef, mag, conditions=conds))
        return spel_record(tough["ability"], tough["ability_edid"], tough["name"], spit, effects)

    def toughness_perks(self) -> list[bytes]:
        tough = self.cfg["toughness"]
        perks = tough["perks"]
        van_first = vanilla_record("PERK", perks[0]["form_id"])
        req_ctda, snam = vanilla_sub(van_first, "CTDA"), vanilla_sub(van_first, "SNAM")
        records = []
        for idx, perk in enumerate(perks):
            subs = perk_header_subs(
                perk["edid"],
                tough["name"],
                perk["desc"],
                req_ctda,
                perk["level"],
                len(perks),
                snam,
                perks[(idx + 1) % len(perks)]["form_id"],
            )
            if perk.get("grants_ability", True):
                subs.extend(ability_entry_subs(tough["ability"], 0))
            records.append(pack_rec("PERK", 0, perk["form_id"], RECORD_VERSION_CURRENT, pack_subs(subs)))
        return records

    def refractor_ability(self) -> bytes:
        ref = self.cfg["refractor"]
        spit = vanilla_sub(vanilla_record("SPEL", ref["ability"]), "SPIT")
        return spel_record(ref["ability"], ref["ability_edid"], ref["name"], spit, [])

    def refractor_perks(self) -> list[bytes]:
        ref = self.cfg["refractor"]
        perks = ref["perks"]
        fids = [p["form_id"] for p in perks]
        van_first = vanilla_record("PERK", perks[0]["form_id"])
        req_ctda, snam = vanilla_sub(van_first, "CTDA"), vanilla_sub(van_first, "SNAM")
        energy_cond = [cond(OP_EQ, FN_LAST_HIT_DAMAGE_TYPE, DMGT_ENERGY, 1.0)]
        records = []
        for idx, perk in enumerate(perks):
            header = pack_subs(
                perk_header_subs(
                    perk["edid"],
                    ref["name"],
                    perk["desc"],
                    req_ctda,
                    perk["level"],
                    len(perks),
                    snam,
                    perks[(idx + 1) % len(perks)]["form_id"],
                )
            )
            mult = 1.0 - perk["energy_reduction"] / 100.0
            conds = {PRKC_OWNER: next_rank_conds(fids, idx), PRKC_DAMAGE_TYPE: energy_cond}
            effects = b"".join(
                ep_float(EP_INCOMING_TYPED_DAMAGE, EP_FN_MULTIPLY, TABS_TYPED_DAMAGE, mult, conds)
                + ep_float(EP_INCOMING_TYPED_SPELL_MAG, EP_FN_MULTIPLY, TABS_TYPED_DAMAGE, mult, conds)
            )
            records.append(pack_rec("PERK", 0, perk["form_id"], RECORD_VERSION_CURRENT, header + effects))
        return records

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
            for tag, data in clean_trailing_or(van["subs"]):
                if tag == "DATA" and not seen_header_data and level is not None and len(data) >= 2:
                    data = data[:1] + bytes([level]) + data[2:]
                    seen_header_data = True
                else:
                    data = fill.get(tag, data)
                subs.append(pack_sub(tag, data))
            records.append(pack_rec("PERK", van["flags"], van["fid"], van["ver"], b"".join(subs)))
        return records

    def groups(self) -> list[tuple[str, list[bytes]]]:
        spells = [self.toughness_ability(), self.refractor_ability(), self.rooted_ability()]
        perks = self.toughness_perks() + self.refractor_perks() + self.rooted_perks()
        return [("SPEL", spells), ("PERK", perks)]

    def verify(self, esp: ParsedEsp) -> None:
        tough, ref, rooted = self.cfg["toughness"], self.cfg["refractor"], self.cfg["rooted"]
        spels = esp.by_fid("SPEL")
        assert set(spels) == {tough["ability"], ref["ability"], rooted["ability"]}
        expected_perks = len(tough["perks"]) + len(ref["perks"]) + len(rooted["perks"])
        assert len(esp.records("PERK")) == expected_perks

        tough_rec = spels[tough["ability"]]
        tough_mags = [struct.unpack("<fII", d)[0] for d in tough_rec.all("EFIT")]
        tough_efids = [struct.unpack("<I", d)[0] for d in tough_rec.all("EFID")]
        n_dr = 2 * len(self.half_magnitudes)
        assert tough_mags == self.half_magnitudes * 4
        assert tough_efids == [MGEF_RESIST_DAMAGE] * n_dr + [MGEF_RESIST_ENERGY] * n_dr

        assert spels[ref["ability"]].all("EFIT") == []

        r1, r2 = (float(m) for m in rooted["dr_er"])
        rooted_mags = [struct.unpack("<fII", d)[0] for d in spels[rooted["ability"]].all("EFIT")]
        assert rooted_mags == [r1, r1, r2, r2]

        perks = esp.by_fid("PERK")
        for perk in ref["perks"]:
            rec = perks[perk["form_id"]]
            assert perk["desc"] in rec.first("DESC").decode("ascii")
            assert rec.first("DATA")[1] == perk["level"]
            _, blocks = split_prke_blocks(rec.subs)
            assert [block_entry_point(b) for b in blocks] == [EP_INCOMING_TYPED_DAMAGE, EP_INCOMING_TYPED_SPELL_MAG]
            want = 1.0 - perk["energy_reduction"] / 100.0
            vals = [struct.unpack("<f", d)[0] for d in rec.all("EPFD")]
            assert len(vals) == 2 and all(math.isclose(v, want, rel_tol=1e-6) for v in vals)

        for perk in rooted["perks"]:
            rec = perks[perk["form_id"]]
            assert perk["desc"] in rec.first("DESC").decode("ascii")
            if "level" in perk:
                assert rec.first("DATA")[1] == perk["level"]


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
