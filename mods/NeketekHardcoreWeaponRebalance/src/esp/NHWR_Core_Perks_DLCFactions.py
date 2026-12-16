"""Builder for NHWR_Core_Perks_DLCFactions.esp (Ace Operator, Pack Alpha, Crusader / Inquisitor of Atom).

Values: src/configs/esp/NHWR_Core_Perks_DLCFactions.yml. Vanilla PERK records (Fallout4 + DLC) are read on demand;
FormIDs are remapped to this plugin's masters (Fallout4, DLCCoast, DLCNukaWorld).
"""

from __future__ import annotations

from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_perks import (
    DLC_FACTION_MASTERS,
    FN_GET_ACTOR_VALUE,
    OP_EQ,
    OP_GE,
    OP_LT,
    WEAPON_TAB_CONDS,
    PerkBuilder,
    cond,
    ep_float,
)

AV_RADS = 0x000002E1  # Rads
FN_LAST_HIT_DAMAGE_TYPE = 736  # last-hit damage type check

EP_STEALTH_DETECTION = 47  # Mod Detection
EP_WEAPON_SPREAD = 134  # Mod Weapon Spread (accuracy)
EP_VATS_AP_COST = 79  # Mod Action Point Cost (V.A.T.S.)
EP_OUTGOING_DAMAGE = 35  # Mod Attack Damage
EP_INCOMING_DAMAGE = 36  # Mod Incoming Damage
EP_INCOMING_TYPED_DAMAGE = 41  # Mod Incoming Damage (by damage type)


class Builder(PerkBuilder):
    masters = DLC_FACTION_MASTERS

    def groups(self) -> list[tuple[str, list[bytes]]]:
        silenced = {1: WEAPON_TAB_CONDS["silenced"]}
        ace = self.cfg["ace_operator"]
        self.perk(
            ace["edid"],
            ace["name"],
            ace["desc"],
            ep_float(EP_STEALTH_DETECTION, 3, 2, ace["detection"], {})
            + ep_float(EP_WEAPON_SPREAD, 3, 2, ace["accuracy"], silenced)
            + ep_float(EP_VATS_AP_COST, 3, 3, ace["ap"], silenced),
        )

        pack = self.cfg["pack_alpha"]
        poison = cond(OP_EQ, FN_LAST_HIT_DAMAGE_TYPE, pack["poison_damage_type"], 1.0)
        self.perk(
            pack["edid"],
            pack["name"],
            pack["desc"],
            ep_float(EP_INCOMING_DAMAGE, 3, 3, pack["incoming"], {})
            + ep_float(EP_OUTGOING_DAMAGE, 3, 3, pack["damage"], {1: WEAPON_TAB_CONDS["unarmed_or_melee"]})
            + ep_float(EP_INCOMING_TYPED_DAMAGE, 3, 2, pack["poison"], {1: [poison]}),
        )

        atom = self.cfg["atom_perks"]
        effects: list[bytes] = []
        for band in atom["bands"]:
            conds = [cond(OP_GE, FN_GET_ACTOR_VALUE, AV_RADS, float(band["lo"]))]
            if "hi" in band:
                conds.append(cond(OP_LT, FN_GET_ACTOR_VALUE, AV_RADS, float(band["hi"])))
            effects += ep_float(EP_OUTGOING_DAMAGE, 3, 3, band["mult"], {0: conds}, prio=band["prio"])
        for perk in atom["perks"]:
            self.perk(perk["edid"], perk["name"], atom["desc"], effects)
        return self.perk_groups()


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
