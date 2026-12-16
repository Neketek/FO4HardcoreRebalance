"""Builder for NHWR_Core_Perks_DLCFactions.esp (Ace Operator, Pack Alpha, Crusader / Inquisitor of Atom).

Values: src/configs/esp/NHWR_Core_Perks_DLCFactions.yml. Vanilla PERK records (Fallout4 + DLC) are read on demand;
FormIDs are remapped to this plugin's masters (Fallout4, DLCCoast, DLCNukaWorld).
"""

from __future__ import annotations

from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_constants import (
    AV_RADS,
    EP_FN_MULTIPLY,
    EP_INCOMING_DAMAGE,
    EP_INCOMING_TYPED_DAMAGE,
    EP_OUTGOING_DAMAGE,
    EP_STEALTH_DETECTION,
    EP_VATS_AP_COST,
    EP_WEAPON_SPREAD,
    FN_GET_ACTOR_VALUE,
    FN_LAST_HIT_DAMAGE_TYPE,
    OP_EQ,
    OP_GE,
    OP_LT,
    PRKC_OWNER,
    PRKC_WEAPON_OR_SPELL,
    TABS_OWNER_WEAPON,
    TABS_OWNER_WEAPON_TARGET,
)
from src.common.esp_perks import DLC_FACTION_MASTERS, WEAPON_TAB_CONDS, PerkBuilder, cond, ep_float


class Builder(PerkBuilder):
    masters = DLC_FACTION_MASTERS

    def groups(self) -> list[tuple[str, list[bytes]]]:
        silenced = {PRKC_WEAPON_OR_SPELL: WEAPON_TAB_CONDS["silenced"]}
        ace = self.cfg["ace_operator"]
        self.perk(
            ace["edid"],
            ace["name"],
            ace["desc"],
            ep_float(EP_STEALTH_DETECTION, EP_FN_MULTIPLY, TABS_OWNER_WEAPON, ace["detection"], {})
            + ep_float(EP_WEAPON_SPREAD, EP_FN_MULTIPLY, TABS_OWNER_WEAPON, ace["accuracy"], silenced)
            + ep_float(EP_VATS_AP_COST, EP_FN_MULTIPLY, TABS_OWNER_WEAPON_TARGET, ace["ap"], silenced),
        )

        pack = self.cfg["pack_alpha"]
        poison = cond(OP_EQ, FN_LAST_HIT_DAMAGE_TYPE, pack["poison_damage_type"], 1.0)
        self.perk(
            pack["edid"],
            pack["name"],
            pack["desc"],
            ep_float(EP_INCOMING_DAMAGE, EP_FN_MULTIPLY, TABS_OWNER_WEAPON_TARGET, pack["incoming"], {})
            + ep_float(
                EP_OUTGOING_DAMAGE,
                EP_FN_MULTIPLY,
                TABS_OWNER_WEAPON_TARGET,
                pack["damage"],
                {PRKC_WEAPON_OR_SPELL: WEAPON_TAB_CONDS["unarmed_or_melee"]},
            )
            + ep_float(
                EP_INCOMING_TYPED_DAMAGE,
                EP_FN_MULTIPLY,
                TABS_OWNER_WEAPON,
                pack["poison"],
                {PRKC_WEAPON_OR_SPELL: [poison]},
            ),
        )

        atom = self.cfg["atom_perks"]
        effects: list[bytes] = []
        for band in atom["bands"]:
            conds = [cond(OP_GE, FN_GET_ACTOR_VALUE, AV_RADS, float(band["lo"]))]
            if "hi" in band:
                conds.append(cond(OP_LT, FN_GET_ACTOR_VALUE, AV_RADS, float(band["hi"])))
            effects += ep_float(
                EP_OUTGOING_DAMAGE,
                EP_FN_MULTIPLY,
                TABS_OWNER_WEAPON_TARGET,
                band["mult"],
                {PRKC_OWNER: conds},
                prio=band["prio"],
            )
        for perk in atom["perks"]:
            self.perk(perk["edid"], perk["name"], atom["desc"], effects)
        return self.perk_groups()


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
