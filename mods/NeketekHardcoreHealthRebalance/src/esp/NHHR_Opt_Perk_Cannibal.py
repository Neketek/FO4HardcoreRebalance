"""Builder for NHHR_Opt_Perk_Cannibal.esp (PerkCannibalHeal SPEL: longer, steadier corpse-eating heal).

Values: src/configs/esp/NHHR_Opt_Perk_Cannibal.yml. Vanilla SPIT payload is read from the installed game at build time.
"""

from __future__ import annotations

import struct
from typing import Any

from src.common.esp import EspBuilder, EspPaths, ParsedEsp, build_esp, run_cli
from src.common.esp_spells import Effect, has_perk_conditions, spel_record
from src.common.vanilla import vanilla_record, vanilla_sub


class Builder(EspBuilder):
    def description_fields(self) -> dict[str, Any]:
        ranks = self.cfg["ranks"]
        return {
            **super().description_fields(),
            "totals": " / ".join(f"{r['hp_per_second'] * r['duration']:g}" for r in ranks),
            "durations": " / ".join(f"{r['duration']}s" for r in ranks),
        }

    def effects(self) -> list[Effect]:
        ranks = self.cfg["ranks"]
        perks = [r["perk"] for r in ranks]
        return [
            Effect(
                self.cfg["spell"]["effect"],
                rank["hp_per_second"],
                0,
                rank["duration"],
                has_perk_conditions(perks, index),
            )
            for index, rank in enumerate(ranks)
        ]

    def groups(self) -> list[tuple[str, list[bytes]]]:
        spell = self.cfg["spell"]
        spit = vanilla_sub(vanilla_record("SPEL", spell["formid"]), "SPIT")
        return [("SPEL", [spel_record(spell["formid"], spell["edid"], spell["name"], spit, self.effects())])]

    def verify(self, esp: ParsedEsp) -> None:
        (rec,) = esp.records("SPEL")
        efits = [struct.unpack("<fII", d) for d in rec.all("EFIT")]
        assert efits == [(r["hp_per_second"], 0, r["duration"]) for r in self.cfg["ranks"]]


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
