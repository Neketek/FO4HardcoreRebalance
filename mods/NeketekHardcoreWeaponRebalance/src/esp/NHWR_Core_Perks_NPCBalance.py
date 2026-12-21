"""Builder for NHWR_Core_Perks_NPCBalance.esp (neutralizes hidden vanilla/DLC NPC damage-scaling perks).

Values: src/configs/esp/NHWR_Core_Perks_NPCBalance.yml. Vanilla PERK records (Fallout4 + DLCNukaWorld) are read on
demand; flat damage multipliers (EP 35 / EP 36 / EP 93) are stripped while preserving optional flavor entry points
such as zero-spread aim on LegendaryAccuracyPerk and pistol range on CourserGunslinger.
"""

from __future__ import annotations

from src.common.esp import EspPaths, ParsedEsp, build_esp, run_cli
from src.common.esp_constants import EP_WEAPON_RANGE, EP_WEAPON_SPREAD
from src.common.esp_perks import PerkBuilder

KEEP_EP_BY_NAME: dict[str, int] = {
    "weapon_spread": EP_WEAPON_SPREAD,
    "weapon_range": EP_WEAPON_RANGE,
}


class Builder(PerkBuilder):
    masters = ("Fallout4.esm", "DLCNukaWorld.esm")

    def groups(self) -> list[tuple[str, list[bytes]]]:
        for entry in self.cfg["perks"]:
            keep_eps = [KEEP_EP_BY_NAME[name] for name in entry.get("keep_eps", ())]
            self.perk(
                entry["edid"],
                entry.get("name"),
                entry.get("desc", ""),
                [],
                keep_eps=keep_eps,
            )
        return self.perk_groups()

    def verify(self, esp: ParsedEsp) -> None:
        super().verify(esp)
        perks_by_edid = {rec.edid: rec for rec in esp.records("PERK")}
        for entry in self.cfg["perks"]:
            rec = perks_by_edid[entry["edid"]]
            expected_eps = [KEEP_EP_BY_NAME[name] for name in entry.get("keep_eps", ())]
            actual_eps = [data[0] for tag, data in rec.subs if tag == "DATA" and len(data) == 3]
            assert actual_eps == expected_eps, f"{rec.edid}: expected EPs {expected_eps}, got {actual_eps}"


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
