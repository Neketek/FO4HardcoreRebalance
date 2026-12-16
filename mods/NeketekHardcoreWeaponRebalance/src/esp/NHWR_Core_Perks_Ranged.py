"""Builder for NHWR_Core_Perks_Ranged.esp (Gunslinger / Rifleman / Commando / Heavy Gunner + reload ability SPELs).

Values: src/configs/esp/NHWR_Core_Perks_Ranged.yml. Vanilla PERK records are read from the game install on demand.
"""

from __future__ import annotations

from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_perks import (
    MGEF_RELOAD_SPEED_MULT,
    WEAPON_TAB_CONDS,
    WORN_WEAPON_CONDS,
    PerkBuilder,
    ep_float,
    next_rank_conds,
    prke_ability,
)

EP_WEAPON_SPREAD = 134  # Mod Weapon Spread (accuracy)
EP_VATS_AP_COST = 79  # Mod Action Point Cost (V.A.T.S.)
EP_WEAPON_RANGE = 141  # Mod Weapon Range


class Builder(PerkBuilder):
    next_object_id = 0x804

    def groups(self) -> list[tuple[str, list[bytes]]]:
        for fam in self.cfg["families"]:
            ranks, weapons = fam["ranks"], fam["weapons"]
            fids = self.rank_fids([r["edid"] for r in ranks])
            spel = fam["reload_spell"]
            self.ability_spel(
                spel["formid"],
                spel["edid"],
                spel["full"],
                [
                    (
                        MGEF_RELOAD_SPEED_MULT,
                        r["reload"] / 100.0,
                        self.ranked_spel_conds(fids, i, WORN_WEAPON_CONDS[weapons]),
                    )
                    for i, r in enumerate(ranks)
                ],
            )
            for i, r in enumerate(ranks):
                conds = {0: next_rank_conds(fids, i), 1: WEAPON_TAB_CONDS[weapons]}
                effects = (
                    prke_ability(spel["formid"])
                    + ep_float(EP_WEAPON_SPREAD, 3, 2, 1.0 - r["accuracy"] / 100.0, conds)
                    + ep_float(EP_VATS_AP_COST, 3, 3, 1.0 - r["ap"] / 100.0, conds)
                    + ep_float(EP_WEAPON_RANGE, 3, 2, 1.0 + r["range"] / 100.0, conds)
                )
                self.perk(r["edid"], fam["name"], fam["desc"].format_map(r), effects)
        return self.perk_groups()


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
