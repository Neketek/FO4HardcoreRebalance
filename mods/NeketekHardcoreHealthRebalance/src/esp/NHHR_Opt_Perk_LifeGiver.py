"""Builder for NHHR_Opt_Perk_LifeGiver.esp (tripled Life Giver max-HP bonus, rank 3 slow regeneration).

Values: src/configs/esp/NHHR_Opt_Perk_LifeGiver.yml. Vanilla SPIT and perk SNAM are read from the installed game.
"""

from __future__ import annotations

import struct
from typing import Any

from src.common.esp import EspBuilder, EspPaths, ParsedEsp, build_esp, pack_rec, pack_subs, run_cli
from src.common.esp_constants import RECORD_VERSION_CURRENT
from src.common.esp_spells import (
    Effect,
    ability_entry_subs,
    attribute_requirement,
    perk_header_subs,
    spel_record,
)
from src.common.vanilla import vanilla_record, vanilla_sub


class Builder(EspBuilder):
    def description_fields(self) -> dict[str, Any]:
        hp = self.cfg["hp_bonus_per_rank"]
        count = len(self.cfg["ranks"])
        return {
            **super().description_fields(),
            "hp": hp,
            "bonuses": "/".join(f"+{hp:g}" for _ in range(count)),
            "total_hp": f"{hp * count:g}",
        }

    def spell_effects(self, rank: dict[str, Any]) -> list[Effect]:
        fx = self.cfg["effects"]
        effects = [Effect(fx["max_health"], self.cfg["hp_bonus_per_rank"])]
        if rank.get("regen"):
            effects.insert(0, Effect(fx["heal_rate"], self.cfg["heal_rate_rank3"]))
        return effects

    def groups(self) -> list[tuple[str, list[bytes]]]:
        ranks = self.cfg["ranks"]
        req = self.cfg["requirement"]
        requirement = attribute_requirement(req["avif"], req["minimum"])
        snam = vanilla_sub(vanilla_record("PERK", ranks[0]["perk"]["formid"]), "SNAM")
        spells = [
            spel_record(
                r["spell"]["formid"],
                r["spell"]["edid"],
                "Life Giver",
                vanilla_sub(vanilla_record("SPEL", r["spell"]["formid"]), "SPIT"),
                self.spell_effects(r),
            )
            for r in ranks
        ]
        perks = []
        for index, rank in enumerate(ranks):
            perk = rank["perk"]
            next_fid = ranks[(index + 1) % len(ranks)]["perk"]["formid"]
            subs = perk_header_subs(
                perk["edid"],
                "Life Giver",
                self.fmt(rank["desc"]),
                requirement,
                perk["level"],
                len(ranks),
                snam,
                next_fid,
            )
            subs.extend(ability_entry_subs(rank["spell"]["formid"], 0))
            perks.append(pack_rec("PERK", 0, perk["formid"], RECORD_VERSION_CURRENT, pack_subs(subs)))
        return [("SPEL", spells), ("PERK", perks)]

    def verify(self, esp: ParsedEsp) -> None:
        hp = self.cfg["hp_bonus_per_rank"]
        for rank in self.cfg["ranks"]:
            rec = esp.by_fid("SPEL")[rank["spell"]["formid"]]
            efits = [struct.unpack("<fII", d)[0] for d in rec.all("EFIT")]
            assert efits[-1] == hp
            assert len(efits) == (2 if rank.get("regen") else 1)
        assert len(esp.records("PERK")) == len(self.cfg["ranks"])


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
