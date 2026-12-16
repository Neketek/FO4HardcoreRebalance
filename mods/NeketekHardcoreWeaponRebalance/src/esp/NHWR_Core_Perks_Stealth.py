"""Builder for NHWR_Core_Perks_Stealth.esp (Mister Sandman / Ninja).

Values: src/configs/esp/NHWR_Core_Perks_Stealth.yml. Vanilla PERK records are read from the game install on demand.
"""

from __future__ import annotations

from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_perks import WEAPON_TAB_CONDS, PerkBuilder, ep_float, next_rank_conds

EP_WEAPON_SPREAD = 134  # Mod Weapon Spread (accuracy)
EP_CRITICAL_DAMAGE = 2  # Mod Critical Damage
EP_SNEAK_ATTACK_MULT = 18  # Mod Sneak Attack Mult


class Builder(PerkBuilder):
    def groups(self) -> list[tuple[str, list[bytes]]]:
        sandman = self.cfg["mister_sandman"]
        fids = self.rank_fids([r["edid"] for r in sandman["ranks"]])
        for i, r in enumerate(sandman["ranks"]):
            conds = {0: next_rank_conds(fids, i), 1: WEAPON_TAB_CONDS["silenced"]}
            effects = ep_float(EP_WEAPON_SPREAD, 3, 2, r["accuracy"], conds)
            if "crit" in r:
                effects += ep_float(EP_CRITICAL_DAMAGE, 2, 3, r["crit"], conds)
            self.perk(r["edid"], sandman["name"], r["desc"], effects, keep_eps=r.get("keep_eps", ()))

        ninja = self.cfg["ninja"]
        fids = self.rank_fids([r["edid"] for r in ninja["ranks"]])
        for i, r in enumerate(ninja["ranks"]):
            c0 = next_rank_conds(fids, i)
            effects = ep_float(
                EP_SNEAK_ATTACK_MULT, 2, 3, r["ranged"], {0: c0, 1: WEAPON_TAB_CONDS["ranged_not_melee"]}, prio=1
            ) + ep_float(EP_SNEAK_ATTACK_MULT, 2, 3, r["melee"], {0: c0, 1: WEAPON_TAB_CONDS["melee"]}, prio=0)
            self.perk(r["edid"], ninja["name"], r["desc"], effects)
        return self.perk_groups()


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
