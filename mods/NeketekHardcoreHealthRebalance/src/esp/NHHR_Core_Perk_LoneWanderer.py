"""Builder for NHHR_Core_Perk_LoneWanderer.esp (4-rank Lone Wanderer remake: solo max HP + carry weight).

Values: src/configs/esp/NHHR_Core_Perk_LoneWanderer.yml. Vanilla SPIT and perk SNAM are read from the installed game.
"""

from __future__ import annotations

import struct
from typing import Any

from src.common.esp import EspBuilder, EspPaths, ParsedEsp, build_esp, ctda, pack_rec, pack_subs, run_cli
from src.common.esp_constants import FN_GET_GLOBAL_VALUE, OP_EQ, RECORD_VERSION_CURRENT
from src.common.esp_spells import (
    Effect,
    ability_entry_subs,
    attribute_requirement,
    has_perk_conditions,
    perk_header_subs,
    spel_record,
)
from src.common.vanilla import vanilla_record, vanilla_sub

ABILITY_PRIORITY = 4


class Builder(EspBuilder):
    def description_fields(self) -> dict[str, Any]:
        ranks = self.cfg["ranks"]
        return {
            **super().description_fields(),
            "hp_list": "+" + "/".join(f"{r['hp']:g}" for r in ranks),
            "carry_list": "+" + "/".join(f"{r['carry']:g}" for r in ranks),
        }

    def ability_effects(self) -> list[Effect]:
        fx = self.cfg["effects"]
        ranks = self.cfg["ranks"]
        perks = [r["perk"] for r in ranks]
        solo = ctda(OP_EQ, 0.0, FN_GET_GLOBAL_VALUE, self.cfg["companion_global"])
        effects = []
        for index, rank in enumerate(ranks):
            conds = (solo, *has_perk_conditions(perks, index, adjacent_only=True))
            effects.append(Effect(fx["max_health"], rank["hp"], conditions=conds))
            effects.append(Effect(fx["carry_weight"], rank["carry"], conditions=conds))
        return effects

    def groups(self) -> list[tuple[str, list[bytes]]]:
        spell = self.cfg["ability_spell"]
        ranks = self.cfg["ranks"]
        req = self.cfg["requirement"]
        requirement = attribute_requirement(req["avif"], req["minimum"])
        spit = vanilla_sub(vanilla_record("SPEL", spell["formid"]), "SPIT")
        snam = vanilla_sub(vanilla_record("PERK", ranks[0]["perk"]), "SNAM")
        ability = spel_record(spell["formid"], spell["edid"], spell["name"], spit, self.ability_effects())
        perks = []
        for index, rank in enumerate(ranks):
            subs = perk_header_subs(
                rank["edid"],
                spell["name"],
                self.fmt(rank["desc"], **rank),
                requirement,
                rank["level"],
                len(ranks),
                snam,
                ranks[(index + 1) % len(ranks)]["perk"],
            )
            if rank.get("ability"):
                subs.extend(ability_entry_subs(spell["formid"], ABILITY_PRIORITY))
            perks.append(pack_rec("PERK", 0, rank["perk"], RECORD_VERSION_CURRENT, pack_subs(subs)))
        return [("SPEL", [ability]), ("PERK", perks)]

    def verify(self, esp: ParsedEsp) -> None:
        (ability,) = esp.records("SPEL")
        efits = [struct.unpack("<fII", d)[0] for d in ability.all("EFIT")]
        expected = [v for r in self.cfg["ranks"] for v in (r["hp"], r["carry"])]
        assert efits == expected
        assert len(esp.records("PERK")) == len(self.cfg["ranks"])


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
