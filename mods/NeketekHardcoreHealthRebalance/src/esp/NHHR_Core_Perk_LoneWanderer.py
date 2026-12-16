"""Builder for NHHR_Core_Perk_LoneWanderer.esp (4-rank Lone Wanderer remake: solo max HP + carry weight).

Values: src/configs/esp/NHHR_Core_Perk_LoneWanderer.yml.
"""

from __future__ import annotations

import struct
from typing import Any

from src.common.esp import EspBuilder, EspPaths, ParsedEsp, build_esp, ctda, pack_rec, pack_subs, run_cli
from src.common.esp_spells import (
    VANILLA_ABILITY_SPIT,
    Effect,
    ability_entry_subs,
    attribute_requirement,
    has_perk_conditions,
    perk_header_subs,
    spel_record,
)

LW_SNAM = bytes.fromhex("ab1c2100")  # vanilla Lone Wanderer icon
GET_GLOBAL_VALUE = 74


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
        solo = ctda(0x00, 0.0, GET_GLOBAL_VALUE, self.cfg["companion_global"])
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
        ability = spel_record(
            spell["formid"], spell["edid"], spell["name"], VANILLA_ABILITY_SPIT, self.ability_effects()
        )
        perks = []
        for index, rank in enumerate(ranks):
            subs = perk_header_subs(
                rank["edid"],
                spell["name"],
                self.fmt(rank["desc"], **rank),
                requirement,
                rank["level"],
                len(ranks),
                LW_SNAM,
                ranks[(index + 1) % len(ranks)]["perk"],
            )
            if rank.get("ability"):
                subs.extend(ability_entry_subs(spell["formid"], 4))
            perks.append(pack_rec("PERK", 0, rank["perk"], 131, pack_subs(subs)))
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
