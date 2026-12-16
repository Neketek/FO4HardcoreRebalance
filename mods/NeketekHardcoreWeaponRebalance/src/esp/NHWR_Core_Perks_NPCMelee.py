"""Builder for NHWR_Core_Perks_NPCMelee.esp (3 hidden NPC melee perks: +damage and armor penetration).

Values: src/configs/esp/NHWR_Core_Perks_NPCMelee.yml.
"""

from __future__ import annotations

import struct

from src.common.esp import EspBuilder, EspPaths, build_esp, ctda_has_keyword, pack_rec, pack_sub, run_cli, zstr

KW_UNARMED = 0x0005240E  # WeaponTypeUnarmed
KW_MELEE1H = 0x0004A0A4  # WeaponTypeMelee1H
KW_MELEE2H = 0x0004A0A5  # WeaponTypeMelee2H

EP_MOD_ATTACK_DAMAGE = 35
EP_MOD_TARGET_DR = 37
FN_MULTIPLY_VALUE = 3
TAB_WEAPON = 1

# Condition chains (Equal|OR on all but the last entry).
KW_MELEE_ONLY = [ctda_has_keyword(KW_MELEE1H, is_or=True), ctda_has_keyword(KW_MELEE2H)]
KW_MELEE_AND_UNARMED = [ctda_has_keyword(KW_UNARMED, is_or=True), *KW_MELEE_ONLY]


def entry_point(ep: int, value: float, conditions: list[bytes]) -> list[bytes]:
    """Multiply-Value entry point (Attacker/Weapon/Target tabs) gated on weapon keywords."""
    return [
        pack_sub("PRKE", struct.pack("<BBB", 2, 0, 0)),
        pack_sub("DATA", struct.pack("<BBB", ep, FN_MULTIPLY_VALUE, 3)),
        pack_sub("PRKC", struct.pack("<B", TAB_WEAPON)),
        *(pack_sub("CTDA", c) for c in conditions),
        pack_sub("EPFT", struct.pack("<B", 1)),
        pack_sub("EPFD", struct.pack("<f", value)),
        pack_sub("PRKF", b""),
    ]


class Builder(EspBuilder):
    next_object_id = 0x804

    def groups(self) -> list[tuple[str, list[bytes]]]:
        records = []
        for perk in self.cfg["perks"]:
            subs = [
                pack_sub("EDID", zstr(perk["edid"])),
                pack_sub("FULL", zstr(perk["name"])),
                pack_sub("DESC", zstr(perk["desc"])),
                # PERK DATA: isTrait=0, level=0, numRanks=1, playable=0, hidden=1
                pack_sub("DATA", struct.pack("<BBBBB", 0, 0, 1, 0, 1)),
                *entry_point(EP_MOD_ATTACK_DAMAGE, perk["dmg_mult"], KW_MELEE_ONLY),
                *entry_point(EP_MOD_TARGET_DR, perk["dr_mult"], KW_MELEE_AND_UNARMED),
            ]
            records.append(pack_rec("PERK", 0, perk["form_id"], 131, b"".join(subs)))
        return [("PERK", records)]

    def verify(self, esp) -> None:
        perks = esp.by_fid("PERK")
        assert set(perks) == {p["form_id"] for p in self.cfg["perks"]}
        for perk in self.cfg["perks"]:
            rec = perks[perk["form_id"]]
            assert rec.edid == perk["edid"]
            values = [round(struct.unpack("<f", d)[0], 4) for d in rec.all("EPFD")]
            assert values == [round(perk["dmg_mult"], 4), round(perk["dr_mult"], 4)]


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
