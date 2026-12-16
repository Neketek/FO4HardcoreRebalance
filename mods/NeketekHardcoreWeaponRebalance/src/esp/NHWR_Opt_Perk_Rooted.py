"""Builder for NHWR_Opt_Perk_Rooted.esp (Rooted01/02 description fix; all vanilla effects preserved).

Values: src/configs/esp/NHWR_Opt_Perk_Rooted.yml. Vanilla PERK subrecords are read from the installed game at build
time; only FULL, DESC, and the melee/unarmed damage multiplier (EPFD) are replaced.
"""

from __future__ import annotations

import struct

from src.common.esp import EspBuilder, EspPaths, ParsedEsp, build_esp, pack_rec, pack_sub, run_cli, zstr
from src.common.vanilla import vanilla_record


class Builder(EspBuilder):
    def groups(self) -> list[tuple[str, list[bytes]]]:
        records = []
        for perk in self.cfg["perks"]:
            van = vanilla_record("PERK", perk["form_id"])
            fill = {
                "FULL": zstr(perk["name"]),
                "DESC": zstr(perk["desc"]),
                "EPFD": struct.pack("<f", perk["melee_damage_mult"]),
            }
            payload = b"".join(pack_sub(tag, fill.get(tag, data)) for tag, data in van["subs"])
            records.append(pack_rec("PERK", van["flags"], van["fid"], van["ver"], payload))
        return [("PERK", records)]

    def verify(self, esp: ParsedEsp) -> None:
        perks = esp.by_fid("PERK")
        assert set(perks) == {p["form_id"] for p in self.cfg["perks"]}
        for perk in self.cfg["perks"]:
            assert perk["desc"] in perks[perk["form_id"]].first("DESC").decode("ascii")


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
