"""Builder for NHWR_Core_Perks_Melee.esp (Big Leagues / Iron Fist).

Values: src/configs/esp/NHWR_Core_Perks_Melee.yml. Vanilla PERK records are read from the game install on demand.
"""

from __future__ import annotations

from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_perks import (
    SPEL_PERK_DISARM,
    WEAPON_TAB_CONDS,
    WORN_EQUIPPED_CONDS,
    PerkBuilder,
    cond_random_le,
    ep_float,
    ep_spell,
    next_rank_conds,
)

EP_OUTGOING_DAMAGE = 35  # Mod Attack Damage
EP_INCOMING_DAMAGE = 36  # Mod Incoming Damage
EP_ARMOR_PENETRATION = 37  # Mod Target Damage Resistance
EP_VATS_AP_COST = 79  # Mod Action Point Cost (V.A.T.S.)
EP_ADD_SPELL_ON_HIT = 51  # Apply Combat Hit Spell


class Builder(PerkBuilder):
    def groups(self) -> list[tuple[str, list[bytes]]]:
        for fam in self.cfg["families"]:
            fids = self.rank_fids([r["edid"] for r in fam["ranks"]])
            tab = WEAPON_TAB_CONDS[fam["weapons"]]
            for i, r in enumerate(fam["ranks"]):
                c0 = next_rank_conds(fids, i)
                effects = (
                    ep_float(EP_OUTGOING_DAMAGE, 3, 3, 1.0 + r["damage"] / 100.0, {0: c0, 1: tab})
                    + ep_float(EP_ARMOR_PENETRATION, 3, 3, 1.0 - r["armor_pen"] / 100.0, {0: c0, 1: tab})
                    + ep_float(
                        EP_INCOMING_DAMAGE,
                        3,
                        3,
                        1.0 - r["incoming"] / 100.0,
                        {0: c0 + WORN_EQUIPPED_CONDS[fam["equipped"]]},
                    )
                    + ep_float(EP_VATS_AP_COST, 3, 3, 1.0 - r["ap"] / 100.0, {0: c0, 1: tab})
                )
                if r["disarm"]:
                    effects += ep_spell(
                        EP_ADD_SPELL_ON_HIT, 3, SPEL_PERK_DISARM, {0: c0 + [cond_random_le(float(r["disarm"]))], 1: tab}
                    )
                desc = fam["texts"][r.get("text", "base")].format_map(r)
                self.perk(r["edid"], fam["name"], desc, effects, keep_eps=r.get("keep_eps", ()))
        return self.perk_groups()


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
