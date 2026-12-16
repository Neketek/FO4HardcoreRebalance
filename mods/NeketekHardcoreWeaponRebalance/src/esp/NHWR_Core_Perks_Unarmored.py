"""Builder for NHWR_Core_Perks_Unarmored.esp (Toughness / Refractor: full bonus unarmored, half when armored).

Values: src/configs/esp/NHWR_Core_Perks_Unarmored.yml. Vanilla SPEL SPIT and PERK requirement CTDA/SNAM are read from
the installed game at build time.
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
    pack_subs,
    run_cli,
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
        return {**super().description_fields(), "totals": totals}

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

    def groups(self) -> list[tuple[str, list[bytes]]]:
        families = self.cfg["families"]
        perks = []
        for fam in families:
            van_first = vanilla_record("PERK", fam["perks"][0]["form_id"])
            req_ctda, snam = vanilla_sub(van_first, "CTDA"), vanilla_sub(van_first, "SNAM")
            perks.extend(self.perk(fam, i, req_ctda, snam) for i in range(len(fam["perks"])))
        return [("SPEL", [self.ability(f) for f in families]), ("PERK", perks)]

    def verify(self, esp: ParsedEsp) -> None:
        assert {r.fid for r in esp.records("SPEL")} == {f["ability"] for f in self.cfg["families"]}
        assert len(esp.records("PERK")) == sum(len(f["perks"]) for f in self.cfg["families"])
        for rec in esp.records("SPEL"):
            mags = [struct.unpack("<fII", d)[0] for d in rec.all("EFIT")]
            assert mags == self.half_magnitudes * 2


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
