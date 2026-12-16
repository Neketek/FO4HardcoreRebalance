"""Builder for NHWR_Opt_Perk_Rooted.esp (Rooted01/02 description fix; all vanilla effects preserved byte-for-byte).

Values: src/configs/esp/NHWR_Opt_Perk_Rooted.yml. Subrecord blobs below are exact Fallout4.esm bytes; only FULL, DESC
and the melee/unarmed damage multiplier (EPFD) come from the config.
"""

from __future__ import annotations

import struct

from src.common.esp import EspBuilder, EspPaths, build_esp, pack_rec, pack_sub, run_cli, zstr

# Placeholders for config-driven subrecords.
FULL, DESC, EPFD = "FULL", "DESC", "EPFD"

CTDA_STANDING_STILL = bytes.fromhex("607273410000104115010000c2020000000000000000000000000000ffffffff")
CTDA_KW_UNARMED = bytes.fromhex("019b1b000000803f300200000e240500000000000000000000000000ffffffff")  # WeaponTypeUnarmed
CTDA_KW_MELEE1H = bytes.fromhex("019b1b000000803f30020000a4a00400000000000000000000000000ffffffff")  # WeaponTypeMelee1H
CTDA_KW_MELEE2H = bytes.fromhex("019b1b000000803f30020000a5a00400000000000000000000000000ffffffff")  # WeaponTypeMelee2H
CTDA_FN25 = bytes.fromhex("009b1b00000000001900000000000000000000000000000000000000ffffffff")
CTDA_HAS_ROOTED02 = bytes.fromhex("009b1b0000000000c001000080241d00000000000000000000000000ffffffff")  # Rooted02 check

MELEE_CONDITIONS = [
    ("PRKC", bytes.fromhex("01")),
    ("CTDA", CTDA_KW_UNARMED),
    ("CTDA", CTDA_KW_MELEE1H),
    ("CTDA", CTDA_KW_MELEE2H),
    ("EPFT", bytes.fromhex("01")),
    ("EPFB", bytes.fromhex("0000")),
    (EPFD, b""),
    ("PRKF", b""),
]

# FormID -> vanilla subrecord template.
TEMPLATES: dict[int, list[tuple[str, bytes]]] = {
    0x001D247F: [  # Rooted01
        ("EDID", zstr("Rooted01")),
        (FULL, b""),
        (DESC, b""),
        ("CTDA", CTDA_STANDING_STILL),
        ("DATA", bytes.fromhex("0000030100")),
        ("SNAM", bytes.fromhex("3d622100")),
        ("NNAM", bytes.fromhex("80241d00")),
        ("PRKE", bytes.fromhex("010000")),
        ("DATA", bytes.fromhex("81241d00")),
        ("PRKF", b""),
        ("PRKE", bytes.fromhex("020000")),
        ("DATA", bytes.fromhex("230303")),
        ("PRKC", bytes.fromhex("00")),
        ("CTDA", CTDA_HAS_ROOTED02),
        ("CTDA", CTDA_FN25),
        *MELEE_CONDITIONS,
    ],
    0x001D2480: [  # Rooted02
        ("EDID", zstr("Rooted02")),
        (FULL, b""),
        (DESC, b""),
        ("CTDA", CTDA_STANDING_STILL),
        ("DATA", bytes.fromhex("0016030100")),
        ("SNAM", bytes.fromhex("3d622100")),
        ("NNAM", bytes.fromhex("82241d00")),
        ("PRKE", bytes.fromhex("020000")),
        ("DATA", bytes.fromhex("230303")),
        ("PRKC", bytes.fromhex("00")),
        ("CTDA", CTDA_FN25),
        *MELEE_CONDITIONS,
    ],
}


class Builder(EspBuilder):
    def groups(self) -> list[tuple[str, list[bytes]]]:
        records = []
        for perk in self.cfg["perks"]:
            fill = {
                FULL: zstr(perk["name"]),
                DESC: zstr(perk["desc"]),
                EPFD: struct.pack("<f", perk["melee_damage_mult"]),
            }
            payload = b"".join(pack_sub(tag, fill.get(tag, data)) for tag, data in TEMPLATES[perk["form_id"]])
            records.append(pack_rec("PERK", 0, perk["form_id"], 131, payload))
        return [("PERK", records)]

    def verify(self, esp) -> None:
        perks = esp.by_fid("PERK")
        assert set(perks) == set(TEMPLATES)
        for perk in self.cfg["perks"]:
            assert perk["desc"] in perks[perk["form_id"]].first("DESC").decode("ascii")


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
