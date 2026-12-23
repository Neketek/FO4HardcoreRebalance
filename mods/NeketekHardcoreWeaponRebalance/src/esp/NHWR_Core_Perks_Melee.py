"""Builder for NHWR_Core_Perks_Melee.esp (Big Leagues / Iron Fist).

Values: src/configs/esp/NHWR_Core_Perks_Melee.yml. Vanilla PERK records are read from the game install on demand.
"""

from __future__ import annotations

from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_constants import (
    EP_ADD_SPELL_ON_HIT,
    EP_ARMOR_PENETRATION,
    EP_FN_MULTIPLY,
    EP_INCOMING_DAMAGE,
    EP_OUTGOING_DAMAGE,
    EP_VATS_AP_COST,
    EP_VATS_HIT_CHANCE,
    PRKC_OWNER,
    PRKC_WEAPON_OR_SPELL,
    SPEL_PERK_DISARM,
    TABS_OWNER_ONLY,
    TABS_OWNER_WEAPON_TARGET,
)
from src.common.esp_perks import (
    WEAPON_TAB_CONDS,
    WORN_EQUIPPED_CONDS,
    PerkBuilder,
    cond_random_le,
    ep_float,
    ep_spell,
    next_rank_conds,
)


class Builder(PerkBuilder):
    def groups(self) -> list[tuple[str, list[bytes]]]:
        for fam in self.cfg["families"]:
            fids = self.rank_fids([r["edid"] for r in fam["ranks"]])
            tab = WEAPON_TAB_CONDS[fam["weapons"]]
            for i, r in enumerate(fam["ranks"]):
                c0 = next_rank_conds(fids, i)
                conds = {PRKC_OWNER: c0, PRKC_WEAPON_OR_SPELL: tab}
                worn_conds = {PRKC_OWNER: c0 + WORN_EQUIPPED_CONDS[fam["equipped"]]}
                vats_pct = r.get("vats", 0)
                vats_ep = (
                    ep_float(EP_VATS_HIT_CHANCE, EP_FN_MULTIPLY, TABS_OWNER_ONLY, 1.0 + vats_pct / 100.0, worn_conds)
                    if vats_pct
                    else []
                )
                effects = (
                    ep_float(
                        EP_OUTGOING_DAMAGE, EP_FN_MULTIPLY, TABS_OWNER_WEAPON_TARGET, 1.0 + r["damage"] / 100.0, conds
                    )
                    + ep_float(
                        EP_ARMOR_PENETRATION,
                        EP_FN_MULTIPLY,
                        TABS_OWNER_WEAPON_TARGET,
                        1.0 - r["armor_pen"] / 100.0,
                        conds,
                    )
                    + ep_float(
                        EP_INCOMING_DAMAGE,
                        EP_FN_MULTIPLY,
                        TABS_OWNER_WEAPON_TARGET,
                        1.0 - r["incoming"] / 100.0,
                        worn_conds,
                    )
                    + vats_ep
                    + ep_float(EP_VATS_AP_COST, EP_FN_MULTIPLY, TABS_OWNER_WEAPON_TARGET, 1.0 - r["ap"] / 100.0, conds)
                )
                if r["disarm"]:
                    effects += ep_spell(
                        EP_ADD_SPELL_ON_HIT,
                        TABS_OWNER_WEAPON_TARGET,
                        SPEL_PERK_DISARM,
                        {PRKC_OWNER: c0 + [cond_random_le(float(r["disarm"]))], PRKC_WEAPON_OR_SPELL: tab},
                    )
                desc = fam["texts"][r.get("text", "base")].format_map(r)
                self.perk(r["edid"], fam["name"], desc, effects, level=r.get("level"), keep_eps=r.get("keep_eps", ()))
        return self.perk_groups()


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
