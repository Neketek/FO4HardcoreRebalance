"""Builder for NHWR_Core_Perks_NPCMelee.esp (5 hidden NPC & creature melee damage / armor penetration perks).

Values: src/configs/esp/NHWR_Core_Perks_NPCMelee.yml.
"""

from __future__ import annotations

import struct

from src.common.esp import (
    EspBuilder,
    EspPaths,
    ParsedEsp,
    build_esp,
    ctda_has_keyword,
    pack_rec,
    pack_sub,
    run_cli,
    zstr,
)
from src.common.esp_constants import (
    DEFAULT_NEXT_OBJECT_ID,
    EP_ARMOR_PENETRATION,
    EP_FN_MULTIPLY,
    EP_OUTGOING_DAMAGE,
    EPFT_FLOAT,
    KW_HANDY_WEAPON_PINCHER,
    KW_HANDY_WEAPON_SAW,
    KW_WEAPON_MELEE_1H,
    KW_WEAPON_MELEE_2H,
    KW_WEAPON_UNARMED,
    PRKC_WEAPON_OR_SPELL,
    PRKE_ENTRY_POINT,
    RECORD_VERSION_CURRENT,
    TABS_OWNER_WEAPON_TARGET,
)

# Condition chains (Equal|OR on all but the last entry).
KW_MELEE_ONLY = [ctda_has_keyword(KW_WEAPON_MELEE_1H, is_or=True), ctda_has_keyword(KW_WEAPON_MELEE_2H)]
KW_ALL_MELEE_AND_UNARMED = [
    ctda_has_keyword(KW_HANDY_WEAPON_SAW, is_or=True),
    ctda_has_keyword(KW_HANDY_WEAPON_PINCHER, is_or=True),
    ctda_has_keyword(KW_WEAPON_UNARMED, is_or=True),
    *KW_MELEE_ONLY,
]

ALLOCATED_LOCAL_PERKS = 6  # 0x800..0x805 (0x801 reserved/retired Ghoul perk)


def entry_point(ep: int, value: float, conditions: list[bytes]) -> list[bytes]:
    """Multiply-Value entry point (Attacker/Weapon/Target tabs) gated on weapon keywords."""
    return [
        pack_sub("PRKE", struct.pack("<BBB", PRKE_ENTRY_POINT, 0, 0)),
        pack_sub("DATA", struct.pack("<BBB", ep, EP_FN_MULTIPLY, TABS_OWNER_WEAPON_TARGET)),
        pack_sub("PRKC", struct.pack("<B", PRKC_WEAPON_OR_SPELL)),
        *(pack_sub("CTDA", c) for c in conditions),
        pack_sub("EPFT", struct.pack("<B", EPFT_FLOAT)),
        pack_sub("EPFD", struct.pack("<f", value)),
        pack_sub("PRKF", b""),
    ]


class Builder(EspBuilder):
    next_object_id = DEFAULT_NEXT_OBJECT_ID + ALLOCATED_LOCAL_PERKS

    def groups(self) -> list[tuple[str, list[bytes]]]:
        records = []
        for perk in self.cfg["perks"]:
            subs = [
                pack_sub("EDID", zstr(perk["edid"])),
                pack_sub("FULL", zstr(perk["name"])),
                pack_sub("DESC", zstr(perk["desc"])),
                # PERK DATA: isTrait=0, level=0, numRanks=1, playable=0, hidden=1
                pack_sub("DATA", struct.pack("<BBBBB", 0, 0, 1, 0, 1)),
            ]
            if "dmg_mult" in perk:
                subs.extend(entry_point(EP_OUTGOING_DAMAGE, perk["dmg_mult"], KW_MELEE_ONLY))
            subs.extend(entry_point(EP_ARMOR_PENETRATION, perk["dr_mult"], KW_ALL_MELEE_AND_UNARMED))
            records.append(pack_rec("PERK", 0, perk["form_id"], RECORD_VERSION_CURRENT, b"".join(subs)))
        return [("PERK", records)]

    def verify(self, esp: ParsedEsp) -> None:
        perks = esp.by_fid("PERK")
        assert set(perks) == {p["form_id"] for p in self.cfg["perks"]}
        for perk in self.cfg["perks"]:
            rec = perks[perk["form_id"]]
            assert rec.edid == perk["edid"]
            values = [round(struct.unpack("<f", d)[0], 4) for d in rec.all("EPFD")]
            expected = [round(perk["dmg_mult"], 4)] if "dmg_mult" in perk else []
            expected.append(round(perk["dr_mult"], 4))
            assert values == expected


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
