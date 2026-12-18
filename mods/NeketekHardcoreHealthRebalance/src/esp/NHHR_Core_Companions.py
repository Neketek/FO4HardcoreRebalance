"""Builder for NHHR_Core_Companions.esp (scales level-conditioned companion DR/ER and Dogmeat HP spells).

Values: src/configs/esp/NHHR_Core_Companions.yml. Vanilla SPEL subrecords (SPIT, ETYP, EFID, level CTDAs) are
read from the installed game at build time so game updates propagate with zero NPC record edits.
"""

from __future__ import annotations

import struct
from typing import Any

from src.common.esp import EspBuilder, EspPaths, ParsedEsp, build_esp, pack_rec, pack_subs, run_cli, zstr
from src.common.esp_constants import (
    MGEF_FORTIFY_HEALTH,
    MGEF_RESIST_DAMAGE,
    MGEF_RESIST_ENERGY,
    SPEL_COMPANION_RESIST_ADJUST,
    SPEL_DOGMEAT_HEALTH_BONUS,
)
from src.common.vanilla import vanilla_record


class Builder(EspBuilder):
    def description_fields(self) -> dict[str, Any]:
        cr = self.cfg["companion_resist"]
        dh = self.cfg["dogmeat_health"]
        parts: list[str] = []
        if cr.get("enabled", True):
            parts.append(f"abCompanionResistAdjust +{cr['dr_per_tier']:g} DR / +{cr['er_per_tier']:g} ER per tier")
        if dh.get("enabled", True):
            parts.append(f"abDogmeatHealthBonus +{dh['hp_per_tier']:g} HP per tier")
        return {
            **super().description_fields(),
            "summary": ", ".join(parts),
            "dr_per_tier": f"{cr['dr_per_tier']:g}",
            "er_per_tier": f"{cr['er_per_tier']:g}",
            "hp_per_tier": f"{dh['hp_per_tier']:g}",
        }

    @staticmethod
    def override_spell(formid: int, full_name: str, mgef_magnitudes: dict[int, float]) -> bytes:
        van = vanilla_record("SPEL", formid)
        subs: list[tuple[str, bytes]] = []
        current_mgef: int | None = None
        for tag, data in van["subs"]:
            if tag == "FULL":
                subs.append(("FULL", zstr(full_name)))
            elif tag == "DESC":
                subs.append(("DESC", b"\x00"))
            elif tag == "EFID":
                current_mgef = struct.unpack("<I", data)[0]
                subs.append((tag, data))
            elif tag == "EFIT" and current_mgef in mgef_magnitudes:
                _mag, area, dur = struct.unpack("<fII", data)
                subs.append(("EFIT", struct.pack("<fII", mgef_magnitudes[current_mgef], area, dur)))
            else:
                subs.append((tag, data))
        return pack_rec("SPEL", van["flags"], van["fid"], van["ver"], pack_subs(subs))

    def groups(self) -> list[tuple[str, list[bytes]]]:
        cr = self.cfg["companion_resist"]
        dh = self.cfg["dogmeat_health"]
        spells: list[bytes] = []
        if cr.get("enabled", True):
            spells.append(
                self.override_spell(
                    SPEL_COMPANION_RESIST_ADJUST,
                    cr["full"],
                    {
                        int(MGEF_RESIST_DAMAGE): float(cr["dr_per_tier"]),
                        int(MGEF_RESIST_ENERGY): float(cr["er_per_tier"]),
                    },
                )
            )
        if dh.get("enabled", True):
            spells.append(
                self.override_spell(
                    SPEL_DOGMEAT_HEALTH_BONUS,
                    dh["full"],
                    {int(MGEF_FORTIFY_HEALTH): float(dh["hp_per_tier"])},
                )
            )
        return [("SPEL", spells)]

    def verify(self, esp: ParsedEsp) -> None:
        cr = self.cfg["companion_resist"]
        dh = self.cfg["dogmeat_health"]
        spels = esp.by_fid("SPEL")

        expected_fids: set[int] = set()
        if cr.get("enabled", True):
            expected_fids.add(int(SPEL_COMPANION_RESIST_ADJUST))
            resist_rec = spels[int(SPEL_COMPANION_RESIST_ADJUST)]
            resist_efids = [struct.unpack("<I", d)[0] for d in resist_rec.all("EFID")]
            resist_mags = [struct.unpack("<fII", d)[0] for d in resist_rec.all("EFIT")]
            assert len(resist_efids) == len(resist_mags) == 10
            for efid, mag in zip(resist_efids, resist_mags, strict=True):
                want = float(cr["dr_per_tier"]) if efid == int(MGEF_RESIST_DAMAGE) else float(cr["er_per_tier"])
                assert abs(mag - want) < 1e-5

        if dh.get("enabled", True):
            expected_fids.add(int(SPEL_DOGMEAT_HEALTH_BONUS))
            dog_rec = spels[int(SPEL_DOGMEAT_HEALTH_BONUS)]
            dog_mags = [struct.unpack("<fII", d)[0] for d in dog_rec.all("EFIT")]
            assert len(dog_mags) == 5
            assert all(abs(m - float(dh["hp_per_tier"])) < 1e-5 for m in dog_mags)

        assert set(spels) == expected_fids


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
