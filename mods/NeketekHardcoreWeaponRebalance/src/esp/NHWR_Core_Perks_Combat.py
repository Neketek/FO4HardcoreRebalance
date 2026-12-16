"""Builder for NHWR_Core_Perks_Combat.esp (Bloody Mess, Black Widow / Lady Killer, Nerd Rage! + AbPerkNerdRage).

Values: src/configs/esp/NHWR_Core_Perks_Combat.yml. Vanilla PERK records are read from the game install on demand.
"""

from __future__ import annotations

from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_perks import PerkBuilder, cond_health_le, cond_sex, ep_float, next_rank_conds

EP_CRITICAL_DAMAGE = 2  # Mod Critical Damage
EP_INCOMING_DAMAGE = 36  # Mod Incoming Damage
EP_VATS_AP_COST = 79  # Mod Action Point Cost (V.A.T.S.)
EP_PERSUASION_CHANCE = 95  # Mod Speech Challenge Success
EP_LIMB_DAMAGE = 115  # Mod Limb Damage
EP_VATS_HIT_CHANCE = 122  # Mod V.A.T.S. Hit Chance

MGEF_NERD_RAGE_SLOW_TIME = 0x001D4AB5  # PerkNerdRageSlowTime
MGEF_RESIST_DAMAGE = 0x0004A0AC  # AbFortifyResistDamage
MGEF_RESIST_ENERGY = 0x000559A4  # AbFortifyResistEnergy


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
            effects = ep_float(EP_LIMB_DAMAGE, 3, 3, r["limb"], {0: next_rank_conds(fids, i)})
            self.perk(
                r["edid"],
                perk["name"],
                r["desc"],
                effects,
                keep_non_ep=r.get("keep_non_ep", False),
                keep_eps=r.get("keep_eps", ()),
            )

    def seducer(self, fam: dict) -> None:
        fids = self.rank_fids([r["edid"] for r in fam["ranks"]])
        sex = [cond_sex(fam["sex"])]
        for i, r in enumerate(fam["ranks"]):
            c0 = next_rank_conds(fids, i)
            effects = (
                ep_float(EP_PERSUASION_CHANCE, 2, 2, r["persuasion"], {0: c0, 1: sex})
                + ep_float(EP_VATS_HIT_CHANCE, 2, 2, r["vats"], {0: c0})
                + ep_float(EP_CRITICAL_DAMAGE, 2, 3, r["crit"], {0: c0, 2: sex})
            )
            self.perk(r["edid"], fam["name"], r["desc"].format(target=fam["target"]), effects)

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
            effects = ep_float(EP_INCOMING_DAMAGE, 3, 3, r["incoming"], {0: c0}) + ep_float(
                EP_VATS_AP_COST, 3, 3, r["ap"], {0: c0}
            )
            self.perk(r["edid"], perk["name"], r["desc"], effects, keep_non_ep=r.get("keep_non_ep", False))


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
