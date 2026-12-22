"""Builder for NHWR_Core_Perks_Ranged.esp (Gunslinger / Rifleman / Commando / Heavy Gunner + reload ability SPELs).

Values: src/configs/esp/NHWR_Core_Perks_Ranged.yml. Vanilla PERK records are read from the game install on demand.
"""

from __future__ import annotations

from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_constants import (
    DEFAULT_NEXT_OBJECT_ID,
    EP_FN_MULTIPLY,
    EP_VATS_AP_COST,
    EP_VATS_HIT_CHANCE,
    EP_WEAPON_RANGE,
    EP_WEAPON_SPREAD,
    MGEF_RELOAD_SPEED_MULT,
    PRKC_OWNER,
    PRKC_WEAPON_OR_SPELL,
    TABS_OWNER_ONLY,
    TABS_OWNER_WEAPON,
    TABS_OWNER_WEAPON_TARGET,
)
from src.common.esp_perks import (
    WEAPON_TAB_CONDS,
    WORN_WEAPON_CONDS,
    PerkBuilder,
    ep_float,
    next_rank_conds,
    prke_ability,
)

ALLOCATED_RELOAD_SPELLS = 4  # 0x800..0x803 (one reload ability SPEL per weapon family)


class Builder(PerkBuilder):
    next_object_id = DEFAULT_NEXT_OBJECT_ID + ALLOCATED_RELOAD_SPELLS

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
                rank_conds = next_rank_conds(fids, i)
                conds = {PRKC_OWNER: rank_conds, PRKC_WEAPON_OR_SPELL: WEAPON_TAB_CONDS[weapons]}
                vats_conds = {PRKC_OWNER: rank_conds + WORN_WEAPON_CONDS[weapons]}
                effects = (
                    (prke_ability(spel["formid"]) if i == 0 else [])
                    + ep_float(EP_WEAPON_SPREAD, EP_FN_MULTIPLY, TABS_OWNER_WEAPON, 1.0 - r["accuracy"] / 100.0, conds)
                    + ep_float(EP_VATS_HIT_CHANCE, EP_FN_MULTIPLY, TABS_OWNER_ONLY, 1.0 + r["vats"] / 100.0, vats_conds)
                    + ep_float(EP_VATS_AP_COST, EP_FN_MULTIPLY, TABS_OWNER_WEAPON_TARGET, 1.0 - r["ap"] / 100.0, conds)
                    + ep_float(EP_WEAPON_RANGE, EP_FN_MULTIPLY, TABS_OWNER_WEAPON, 1.0 + r["range"] / 100.0, conds)
                )
                self.perk(
                    r["edid"],
                    fam["name"],
                    fam["desc"].format_map(r),
                    effects,
                    level=r.get("level"),
                    num_ranks=len(ranks),
                )
        return self.perk_groups()


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
