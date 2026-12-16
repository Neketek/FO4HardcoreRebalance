"""Builder for NHWR_Core_Perks_Unarmored.esp (Toughness / Refractor: full bonus unarmored, half when armored).

Values: src/configs/esp/NHWR_Core_Perks_Unarmored.yml. Each ability SPEL carries two effect banks per rank: a base
"half" bank (always active) and an equal "unarmored" bank gated on !armor, !power armor, !ballistic weave.
"""

from __future__ import annotations

import struct

from src.common.esp import (
    EspBuilder,
    EspPaths,
    ParsedEsp,
    build_esp,
    ctda,
    ctda_has_perk,
    pack_rec,
    pack_sub,
    run_cli,
    zstr,
)

ETYP_EITHER_HAND = 0x00013F44  # EitherHand
FUNC_WORN_HAS_KEYWORD = 682

ARMOR_KEYWORDS = [
    0x000F4AE9,  # ObjectTypeArmor
    0x0004D8A1,  # ArmorTypePower
    0x0020DE45,  # dn_HasRailroad_ClothingArmor
]

# Vanilla ability SPIT (36 bytes, identical for both abilities).
VANILLA_ABILITY_SPIT = bytes.fromhex("000000000000000004000000000000000000000000000000000000000000000000000000")

# Vanilla perk metadata (END >= 1 / PER >= 7 requirement and perk-chart SNAM).
PERK_CTDA = {
    "Toughness": bytes.fromhex("607273410000803f15010000c4020000000000000200000014000000ffffffff"),
    "Refractor": bytes.fromhex("607273410000e04015010000c3020000000000000200000014000000ffffffff"),
}
PERK_SNAM = {
    "Toughness": bytes.fromhex("fc721a00"),
    "Refractor": bytes.fromhex("3f622100"),
}


class Builder(EspBuilder):
    hedr_counts_groups = True

    def description_fields(self) -> dict:
        totals = "/".join(str(int(2 * m)) for m in self.cfg["unarmored_magnitudes"])
        return {**super().description_fields(), "totals": totals}

    @property
    def half_magnitudes(self) -> list[float]:
        return [float(m) for m in self.cfg["unarmored_magnitudes"]]

    def ability(self, fam: dict) -> bytes:
        ranks = [p["form_id"] for p in fam["perks"]]
        subs = [
            pack_sub("EDID", zstr(fam["ability_edid"])),
            pack_sub("OBND", bytes(12)),
            pack_sub("FULL", zstr(fam["name"])),
            pack_sub("ETYP", struct.pack("<I", ETYP_EITHER_HAND)),
            pack_sub("DESC", b"\x00"),
            pack_sub("SPIT", VANILLA_ABILITY_SPIT),
        ]
        for armored_gate in (False, True):
            for idx, mag in enumerate(self.half_magnitudes):
                subs.append(pack_sub("EFID", struct.pack("<I", fam["effect"])))
                subs.append(pack_sub("EFIT", struct.pack("<fII", mag, 0, 0)))
                if idx > 0:
                    subs.append(pack_sub("CTDA", ctda_has_perk(ranks[idx])))
                if idx + 1 < len(ranks):
                    subs.append(pack_sub("CTDA", ctda_has_perk(ranks[idx + 1], 0.0)))
                if armored_gate:
                    subs.extend(pack_sub("CTDA", ctda(0, 0.0, FUNC_WORN_HAS_KEYWORD, kw)) for kw in ARMOR_KEYWORDS)
        return pack_rec("SPEL", 0, fam["ability"], 131, b"".join(subs))

    def perk(self, fam: dict, idx: int) -> bytes:
        perks = fam["perks"]
        perk = perks[idx]
        subs = [
            pack_sub("EDID", zstr(perk["edid"])),
            pack_sub("FULL", zstr(fam["name"])),
            pack_sub("DESC", zstr(perk["desc"])),
            pack_sub("CTDA", PERK_CTDA[fam["name"]]),
            pack_sub("DATA", struct.pack("<BBBBB", 0, perk["level"], 5, 1, 0)),
            pack_sub("SNAM", PERK_SNAM[fam["name"]]),
            pack_sub("NNAM", struct.pack("<I", perks[(idx + 1) % len(perks)]["form_id"])),
        ]
        if perk.get("grants_ability", True):
            subs += [
                pack_sub("PRKE", b"\x01\x00\x00"),
                pack_sub("DATA", struct.pack("<I", fam["ability"])),
                pack_sub("PRKF", b""),
            ]
        return pack_rec("PERK", 0, perk["form_id"], 131, b"".join(subs))

    def groups(self) -> list[tuple[str, list[bytes]]]:
        families = self.cfg["families"]
        return [
            ("SPEL", [self.ability(f) for f in families]),
            ("PERK", [self.perk(f, i) for f in families for i in range(len(f["perks"]))]),
        ]

    def verify(self, esp: ParsedEsp) -> None:
        assert {r.fid for r in esp.records("SPEL")} == {f["ability"] for f in self.cfg["families"]}
        assert len(esp.records("PERK")) == sum(len(f["perks"]) for f in self.cfg["families"])
        for rec in esp.records("SPEL"):
            mags = [struct.unpack("<fII", d)[0] for d in rec.all("EFIT")]
            assert mags == self.half_magnitudes * 2


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
