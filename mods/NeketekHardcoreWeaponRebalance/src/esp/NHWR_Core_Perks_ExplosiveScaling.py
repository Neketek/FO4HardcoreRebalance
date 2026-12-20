"""Builder for NHWR_Core_Perks_ExplosiveScaling.esp (hidden global explosive damage perk).

Values: src/configs/esp/NHWR_Core_Perks_ExplosiveScaling.yml.
"""

from __future__ import annotations

import struct
from typing import Any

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
    EP_EXPLOSIVE_DAMAGE,
    EP_FN_MULTIPLY,
    EP_INCOMING_EXPLOSION_DAMAGE,
    EPFT_FLOAT,
    KW_HAS_LEGENDARY_EXPLOSIVE_BULLETS,
    PRKC_WEAPON_OR_SPELL,
    PRKE_ENTRY_POINT,
    RECORD_VERSION_CURRENT,
    TABS_OWNER_ONLY,
    TABS_OWNER_WEAPON,
)

ALLOCATED_LOCAL_PERKS = 1  # 0x800


def incoming_explosive_ep(mult: float) -> list[bytes]:
    """Unconditional Multiply-Value EP_INCOMING_EXPLOSION_DAMAGE (124, 1 tab) — works on Player & all NPCs."""
    return [
        pack_sub("PRKE", struct.pack("<BBB", PRKE_ENTRY_POINT, 0, 0)),
        pack_sub("DATA", struct.pack("<BBB", EP_INCOMING_EXPLOSION_DAMAGE, EP_FN_MULTIPLY, TABS_OWNER_ONLY)),
        pack_sub("EPFT", struct.pack("<B", EPFT_FLOAT)),
        pack_sub("EPFD", struct.pack("<f", mult)),
        pack_sub("PRKF", b""),
    ]


def legendary_bullet_counter_ep(mult: float) -> list[bytes]:
    """Counter-multiplier (1/mult) on EP_EXPLOSIVE_DAMAGE (99, 2 tabs) for Explosive legendary guns."""
    return [
        pack_sub("PRKE", struct.pack("<BBB", PRKE_ENTRY_POINT, 0, 0)),
        pack_sub("DATA", struct.pack("<BBB", EP_EXPLOSIVE_DAMAGE, EP_FN_MULTIPLY, TABS_OWNER_WEAPON)),
        pack_sub("PRKC", struct.pack("<B", PRKC_WEAPON_OR_SPELL)),
        pack_sub("CTDA", ctda_has_keyword(KW_HAS_LEGENDARY_EXPLOSIVE_BULLETS, want=1.0)),
        pack_sub("EPFT", struct.pack("<B", EPFT_FLOAT)),
        pack_sub("EPFD", struct.pack("<f", 1.0 / mult)),
        pack_sub("PRKF", b""),
    ]


class Builder(EspBuilder):
    next_object_id = DEFAULT_NEXT_OBJECT_ID + ALLOCATED_LOCAL_PERKS

    def description_fields(self) -> dict[str, Any]:
        mult = float(self.cfg["perk"]["explosive_mult"])
        return {**super().description_fields(), "explosive_mult": f"{mult:g}"}

    def groups(self) -> list[tuple[str, list[bytes]]]:
        perk = self.cfg["perk"]
        mult = float(perk["explosive_mult"])
        subs = [
            pack_sub("EDID", zstr(perk["edid"])),
            pack_sub("FULL", zstr(perk["name"])),
            pack_sub("DESC", zstr(self.fmt(perk["desc"]))),
            # PERK DATA: isTrait=0, level=0, numRanks=1, playable=0, hidden=1
            pack_sub("DATA", struct.pack("<BBBBB", 0, 0, 1, 0, 1)),
            *incoming_explosive_ep(mult),
            *legendary_bullet_counter_ep(mult),
        ]
        rec = pack_rec("PERK", 0, perk["form_id"], RECORD_VERSION_CURRENT, b"".join(subs))
        return [("PERK", [rec])]

    def verify(self, esp: ParsedEsp) -> None:
        perk = self.cfg["perk"]
        mult = float(perk["explosive_mult"])
        perks = esp.by_fid("PERK")
        assert set(perks) == {perk["form_id"]}
        rec = perks[perk["form_id"]]
        assert rec.edid == perk["edid"]
        ep_data = rec.all("DATA")
        assert len(ep_data) == 3  # PERK header DATA + 2 entry-point DATA blocks
        assert struct.unpack("<BBB", ep_data[1]) == (EP_INCOMING_EXPLOSION_DAMAGE, EP_FN_MULTIPLY, TABS_OWNER_ONLY)
        assert struct.unpack("<BBB", ep_data[2]) == (EP_EXPLOSIVE_DAMAGE, EP_FN_MULTIPLY, TABS_OWNER_WEAPON)
        assert rec.all("PRKC") == [struct.pack("<B", PRKC_WEAPON_OR_SPELL)]
        assert rec.all("CTDA") == [ctda_has_keyword(KW_HAS_LEGENDARY_EXPLOSIVE_BULLETS, want=1.0)]
        values = [round(struct.unpack("<f", d)[0], 4) for d in rec.all("EPFD")]
        assert values == [round(mult, 4), round(1.0 / mult, 4)]


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
