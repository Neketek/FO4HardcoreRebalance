"""Builder for NHWR_Core_Explosives.esp (Plasma/Pulse grenade+mine Energy ENCH overrides).

Values: src/configs/esp/NHWR_Core_Explosives.yml. Energy damage = frag anchor (balance.yml) x per-record frag_rel.
Vanilla ENCH payloads (OBND, ENIT, EFID) are copied from the installed game at build time.
"""

from __future__ import annotations

import struct

from src.common.balance import DEFAULT_FRAG_HP_REL, DEFAULT_HUMAN_HEALTH_MAX, DEFAULT_ROUND_STEP, round_value
from src.common.esp import EspBuilder, EspPaths, ParsedEsp, build_esp, pack_rec, pack_subs, run_cli, zstr
from src.common.vanilla import vanilla_record


class Builder(EspBuilder):
    @property
    def frag_damage(self) -> int:
        return round_value(DEFAULT_HUMAN_HEALTH_MAX * DEFAULT_FRAG_HP_REL, DEFAULT_ROUND_STEP)

    def energy_damage(self, spec: dict) -> int:
        return round_value(self.frag_damage * spec["frag_rel"], DEFAULT_ROUND_STEP)

    def description_fields(self) -> dict:
        return {**super().description_fields(), "frag_damage": self.frag_damage}

    def groups(self) -> list[tuple[str, list[bytes]]]:
        records = []
        for spec in self.cfg["enchantments"]:
            van = vanilla_record("ENCH", spec["form_id"])
            subs = []
            for tag, data in van["subs"]:
                if tag == "FULL":
                    subs.append(("FULL", zstr(spec["name"])))
                elif tag == "EFIT":
                    subs.append(("EFIT", struct.pack("<fII", float(self.energy_damage(spec)), 0, 1)))
                else:
                    subs.append((tag, data))
            records.append(pack_rec("ENCH", van["flags"], van["fid"], van["ver"], pack_subs(subs)))
        return [("ENCH", records)]

    def verify(self, esp: ParsedEsp) -> None:
        enchs = esp.by_fid("ENCH")
        for spec in self.cfg["enchantments"]:
            rec = enchs[spec["form_id"]]
            assert rec.edid == spec["edid"]
            assert struct.unpack("<fII", rec.first("EFIT")) == (float(self.energy_damage(spec)), 0, 1)


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
