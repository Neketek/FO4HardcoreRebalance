"""Builder for NHWR_Core_Perks_Stealth.esp (Mister Sandman / Ninja).

Values: src/configs/esp/NHWR_Core_Perks_Stealth.yml. Vanilla PERK records are read from the game install on demand.
"""

from __future__ import annotations

from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_constants import (
    EP_CRITICAL_DAMAGE,
    EP_FN_ADD,
    EP_FN_MULTIPLY,
    EP_SNEAK_ATTACK_MULT,
    EP_WEAPON_SPREAD,
    PRKC_OWNER,
    PRKC_WEAPON_OR_SPELL,
    TABS_OWNER_WEAPON,
    TABS_OWNER_WEAPON_TARGET,
)
from src.common.esp_perks import WEAPON_TAB_CONDS, PerkBuilder, ep_float, next_rank_conds


class Builder(PerkBuilder):
    def groups(self) -> list[tuple[str, list[bytes]]]:
        sandman = self.cfg["mister_sandman"]
        fids = self.rank_fids([r["edid"] for r in sandman["ranks"]])
        for i, r in enumerate(sandman["ranks"]):
            conds = {PRKC_OWNER: next_rank_conds(fids, i), PRKC_WEAPON_OR_SPELL: WEAPON_TAB_CONDS["silenced"]}
            effects = ep_float(EP_WEAPON_SPREAD, EP_FN_MULTIPLY, TABS_OWNER_WEAPON, r["accuracy"], conds)
            if "crit" in r:
                effects += ep_float(EP_CRITICAL_DAMAGE, EP_FN_ADD, TABS_OWNER_WEAPON_TARGET, r["crit"], conds)
            self.perk(
                r["edid"],
                sandman["name"],
                r["desc"],
                effects,
                level=r.get("level"),
                keep_eps=r.get("keep_eps", ()),
            )

        ninja = self.cfg["ninja"]
        fids = self.rank_fids([r["edid"] for r in ninja["ranks"]])
        for i, r in enumerate(ninja["ranks"]):
            c0 = next_rank_conds(fids, i)
            effects = ep_float(
                EP_SNEAK_ATTACK_MULT,
                EP_FN_ADD,
                TABS_OWNER_WEAPON_TARGET,
                r["ranged"],
                {PRKC_OWNER: c0, PRKC_WEAPON_OR_SPELL: WEAPON_TAB_CONDS["ranged_not_melee"]},
                prio=1,
            ) + ep_float(
                EP_SNEAK_ATTACK_MULT,
                EP_FN_ADD,
                TABS_OWNER_WEAPON_TARGET,
                r["melee"],
                {PRKC_OWNER: c0, PRKC_WEAPON_OR_SPELL: WEAPON_TAB_CONDS["unarmed_or_melee"]},
                prio=0,
            )
            self.perk(r["edid"], ninja["name"], r["desc"], effects, level=r.get("level"))
        return self.perk_groups()


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
