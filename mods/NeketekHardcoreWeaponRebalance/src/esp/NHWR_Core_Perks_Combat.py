"""Builder for NHWR_Core_Perks_Combat.esp (Bloody Mess, Black Widow / Lady Killer, Nerd Rage! + AbPerkNerdRage).

Values: src/configs/esp/NHWR_Core_Perks_Combat.yml. Vanilla PERK records are read from the game install on demand.
"""

from __future__ import annotations

from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_constants import (
    EP_CRITICAL_DAMAGE,
    EP_FN_ADD,
    EP_FN_MULTIPLY,
    EP_INCOMING_DAMAGE,
    EP_LIMB_DAMAGE,
    EP_PERSUASION_CHANCE,
    EP_VATS_AP_COST,
    EP_VATS_HIT_CHANCE,
    KW_ACTOR_TYPE_NPC,
    MGEF_NERD_RAGE_SLOW_TIME,
    MGEF_RESIST_DAMAGE,
    MGEF_RESIST_ENERGY,
    PRKC_OWNER,
    PRKC_TARGET,
    PRKC_WEAPON_OR_SPELL,
    TABS_OWNER_WEAPON,
    TABS_OWNER_WEAPON_TARGET,
)
from src.common.esp_perks import PerkBuilder, cond_has_keyword, cond_health_le, cond_sex, ep_float, next_rank_conds


class Builder(PerkBuilder):
    def groups(self) -> list[tuple[str, list[bytes]]]:
        self.bloody_mess()
        for fam in self.cfg["seducers"]:
            self.seducer(fam)
        self.nerd_rage()
        return self.perk_groups()

    def bloody_mess(self) -> None:
        perk = self.cfg["bloody_mess"]
        fids = self.rank_fids([r["edid"] for r in perk["ranks"]])
        for i, r in enumerate(perk["ranks"]):
            effects = ep_float(
                EP_LIMB_DAMAGE,
                EP_FN_MULTIPLY,
                TABS_OWNER_WEAPON_TARGET,
                r["limb"],
                {PRKC_OWNER: next_rank_conds(fids, i)},
            )
            self.perk(
                r["edid"],
                perk["name"],
                r["desc"],
                effects,
                level=r.get("level"),
                keep_non_ep=r.get("keep_non_ep", False),
                keep_eps=r.get("keep_eps", ()),
            )

    def seducer(self, fam: dict) -> None:
        fids = self.rank_fids([r["edid"] for r in fam["ranks"]])
        sex = [cond_sex(fam["sex"])]
        npc_sex = [cond_has_keyword(KW_ACTOR_TYPE_NPC), *sex]
        for i, r in enumerate(fam["ranks"]):
            c0 = next_rank_conds(fids, i)
            effects = (
                ep_float(
                    EP_PERSUASION_CHANCE,
                    EP_FN_ADD,
                    TABS_OWNER_WEAPON,
                    r["persuasion"],
                    {PRKC_OWNER: c0, PRKC_WEAPON_OR_SPELL: sex},
                )
                + ep_float(EP_VATS_HIT_CHANCE, EP_FN_ADD, TABS_OWNER_WEAPON, r["vats"], {PRKC_OWNER: c0})
                + ep_float(
                    EP_CRITICAL_DAMAGE,
                    EP_FN_ADD,
                    TABS_OWNER_WEAPON_TARGET,
                    r["crit"],
                    {PRKC_OWNER: c0, PRKC_TARGET: npc_sex},
                )
            )
            self.perk(r["edid"], fam["name"], r["desc"].format(target=fam["target"]), effects, level=r.get("level"))

    def nerd_rage(self) -> None:
        perk, spel = self.cfg["nerd_rage"], self.cfg["nerd_rage"]["spell"]
        fids = self.rank_fids([r["edid"] for r in perk["ranks"]])
        low_health = [cond_health_le(perk["health_threshold"])]
        effects = [(MGEF_NERD_RAGE_SLOW_TIME, 0.0, low_health)]
        for i, r in enumerate(perk["ranks"]):
            conds = self.ranked_spel_conds(fids, i, low_health)
            effects += [(mgef, r["resist"], conds) for mgef in (MGEF_RESIST_DAMAGE, MGEF_RESIST_ENERGY)]
        self.ability_spel(spel["formid"], spel["edid"], spel["full"], effects)
        for i, r in enumerate(perk["ranks"]):
            c0 = next_rank_conds(fids, i) + low_health
            effects = ep_float(
                EP_INCOMING_DAMAGE, EP_FN_MULTIPLY, TABS_OWNER_WEAPON_TARGET, r["incoming"], {PRKC_OWNER: c0}
            ) + ep_float(EP_VATS_AP_COST, EP_FN_MULTIPLY, TABS_OWNER_WEAPON_TARGET, r["ap"], {PRKC_OWNER: c0})
            self.perk(
                r["edid"],
                perk["name"],
                r["desc"],
                effects,
                level=r.get("level"),
                keep_non_ep=r.get("keep_non_ep", False),
            )


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
