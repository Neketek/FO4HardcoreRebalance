"""Builder for NHWR_Core_Perks_Combat.esp (general combat, Survival, companion & magazine perks).

Covers Bloody Mess, Black Widow/Lady Killer, Nerd Rage!, Better Criticals, Concentrated Fire, Gun-Fu,
Robotics Expert R2 bugfix, Survival Adrenaline, Companion affinity perks, and Astoundingly Awesome Tales.
Values: src/configs/esp/NHWR_Core_Perks_Combat.yml. Vanilla records are read from the game install on demand.
"""

from __future__ import annotations

import struct

from src.common.esp import EspPaths, build_esp, pack_rec, pack_sub, run_cli, zstr
from src.common.esp_constants import (
    EP_CRITICAL_DAMAGE,
    EP_FN_ADD,
    EP_FN_MULTIPLY,
    EP_FN_SET,
    EP_INCOMING_DAMAGE,
    EP_LIMB_DAMAGE,
    EP_MOD_SPELL_DUR,
    EP_OUTGOING_DAMAGE,
    EP_PERSUASION_CHANCE,
    EP_STEALTH_DETECTION,
    EP_STEALTH_MOVEMENT,
    EP_VATS_AP_COST,
    EP_VATS_CONCENTRATED_FIRE_BONUS,
    EP_VATS_GUN_FU_CRIT_TARGETS,
    EP_VATS_HIT_CHANCE,
    FN_GET_COMBAT_TARGETS,
    KW_ACTOR_TYPE_BEHEMOTH,
    KW_ACTOR_TYPE_FERAL_GHOUL,
    KW_ACTOR_TYPE_GLOWING_ONE,
    KW_ACTOR_TYPE_NPC,
    KW_ACTOR_TYPE_SUPER_MUTANT,
    KW_ACTOR_TYPE_SYNTH,
    MGEF_NERD_RAGE_SLOW_TIME,
    MGEF_RESIST_DAMAGE,
    MGEF_RESIST_ENERGY,
    OP_GE,
    PRKC_OWNER,
    PRKC_TARGET,
    PRKC_WEAPON_OR_SPELL,
    TABS_OWNER_ONLY,
    TABS_OWNER_WEAPON,
    TABS_OWNER_WEAPON_TARGET,
)
from src.common.esp_perks import (
    PerkBuilder,
    block_entry_point,
    clean_trailing_or,
    cond,
    cond_has_keyword,
    cond_health_le,
    cond_sex,
    ep_float,
    next_rank_conds,
    split_prke_blocks,
)
from src.common.vanilla import vanilla_records

DANSE_ENEMY_KEYWORDS = (
    KW_ACTOR_TYPE_FERAL_GHOUL,
    KW_ACTOR_TYPE_GLOWING_ONE,
    KW_ACTOR_TYPE_SUPER_MUTANT,
    KW_ACTOR_TYPE_BEHEMOTH,
    KW_ACTOR_TYPE_SYNTH,
)


class Builder(PerkBuilder):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.mgef_records: list[bytes] = []

    def groups(self) -> list[tuple[str, list[bytes]]]:
        self.bloody_mess()
        for fam in self.cfg["seducers"]:
            self.seducer(fam)
        self.nerd_rage()
        self.better_criticals()
        self.concentrated_fire()
        self.gun_fu()
        self.robotics_expert_fix()
        self.adrenaline()
        self.companions()
        self.magazines()
        groups = self.perk_groups()
        if self.mgef_records:
            groups.insert(0, ("MGEF", self.mgef_records))
        return groups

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
                + ep_float(EP_VATS_HIT_CHANCE, EP_FN_MULTIPLY, TABS_OWNER_ONLY, 1.0 + r["vats"], {PRKC_OWNER: c0})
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

    def better_criticals(self) -> None:
        perk = self.cfg["better_criticals"]
        fids = self.rank_fids([r["edid"] for r in perk["ranks"]])
        for i, r in enumerate(perk["ranks"]):
            effects = ep_float(
                EP_CRITICAL_DAMAGE,
                EP_FN_ADD,
                TABS_OWNER_WEAPON_TARGET,
                r["crit"],
                {PRKC_OWNER: next_rank_conds(fids, i)},
            )
            self.perk(r["edid"], perk["name"], r["desc"], effects, level=r.get("level"))

    def concentrated_fire(self) -> None:
        perk = self.cfg["concentrated_fire"]
        fids = self.rank_fids([r["edid"] for r in perk["ranks"]])
        for i, r in enumerate(perk["ranks"]):
            effects = ep_float(
                EP_VATS_CONCENTRATED_FIRE_BONUS,
                EP_FN_SET,
                TABS_OWNER_WEAPON_TARGET,
                r["accuracy"],
                {PRKC_OWNER: next_rank_conds(fids, i)},
            )
            self.perk(r["edid"], perk["name"], r["desc"], effects, level=r.get("level"))

    def gun_fu(self) -> None:
        perk = self.cfg["gun_fu"]
        fids = self.rank_fids([r["edid"] for r in perk["ranks"]])
        for i, r in enumerate(perk["ranks"]):
            c0 = next_rank_conds(fids, i)
            effects = ep_float(
                EP_VATS_GUN_FU_CRIT_TARGETS,
                EP_FN_SET,
                TABS_OWNER_WEAPON,
                float(r["crit_target"]),
                {PRKC_OWNER: c0},
            ) + ep_float(
                EP_VATS_AP_COST,
                EP_FN_MULTIPLY,
                TABS_OWNER_WEAPON_TARGET,
                1.0 - r["ap"] / 100.0,
                {PRKC_OWNER: c0},
            )
            self.perk(r["edid"], perk["name"], r["desc"], effects, level=r.get("level"))

    def robotics_expert_fix(self) -> None:
        fix = self.cfg["robotics_expert_fix"]
        self.perk(fix["edid"], fix["name"], fix["desc"], [])

    def adrenaline(self) -> None:
        adr = self.cfg["adrenaline"]
        step, n_ranks = int(adr["reduction_per_rank"]), int(adr["ranks"])
        effects: list[bytes] = []
        for rank in range(n_ranks):
            mult = 1.0 - (rank + 1) * step / 100.0
            effects += ep_float(EP_INCOMING_DAMAGE, EP_FN_MULTIPLY, TABS_OWNER_WEAPON_TARGET, mult, {}, rank=rank)
        self.perk(adr["edid"], adr["name"], adr["desc"], effects)

        mgefs = {m["edid"]: m for m in vanilla_records("MGEF") if m["esm"] == "Fallout4.esm"}
        for rank in range(n_ranks):
            pct = (rank + 1) * step
            van = mgefs[f"HC_AdrenalineDescriptionEffect_{pct:02d}"]
            label = adr["status_label"].format(pct=pct)
            subs = [
                pack_sub(tag, zstr(label) if tag == "FULL" else (zstr("") if tag == "DNAM" else data))
                for tag, data in van["subs"]
            ]
            self.mgef_records.append(pack_rec("MGEF", van["flags"], van["fid"], van["ver"], b"".join(subs)))
        self.mesg(adr["tutorial_msg_edid"], adr["tutorial_msg_desc"])

    def companions(self) -> None:
        comp = self.cfg["companions"]

        danse = comp["danse"]
        danse_conds = [
            cond_has_keyword(kw, is_or=(idx < len(DANSE_ENEMY_KEYWORDS) - 1))
            for idx, kw in enumerate(DANSE_ENEMY_KEYWORDS)
        ]
        self.perk(
            danse["edid"],
            danse["name"],
            danse["desc"],
            ep_float(
                EP_INCOMING_DAMAGE,
                EP_FN_MULTIPLY,
                TABS_OWNER_WEAPON_TARGET,
                danse["incoming"],
                {PRKC_WEAPON_OR_SPELL: danse_conds},
            ),
        )

        preston = comp["preston"]
        self.perk(
            preston["edid"],
            preston["name"],
            preston["desc"],
            ep_float(
                EP_INCOMING_DAMAGE,
                EP_FN_MULTIPLY,
                TABS_OWNER_WEAPON_TARGET,
                preston["incoming"],
                {PRKC_OWNER: [cond(OP_GE, FN_GET_COMBAT_TARGETS, 0, float(preston["min_enemies"]))]},
            ),
            keep_non_ep=True,
        )

        deacon = comp["deacon"]
        self.perk(
            deacon["edid"],
            deacon["name"],
            deacon["desc"],
            ep_float(EP_STEALTH_DETECTION, EP_FN_MULTIPLY, TABS_OWNER_WEAPON, deacon["detection"], {})
            + ep_float(EP_STEALTH_MOVEMENT, EP_FN_MULTIPLY, TABS_OWNER_WEAPON, deacon["detection"], {}),
            keep_eps=[EP_MOD_SPELL_DUR],
        )

    def magazines(self) -> None:
        mags = self.cfg["magazines"]
        packed_mult = struct.pack("<f", float(mags["damage_mult"]))
        for entry in mags["entries"]:
            van = self.vanilla_perk(entry["edid"])
            _, blocks = split_prke_blocks(van["subs"])
            effects: list[bytes] = []
            for block in blocks:
                assert block_entry_point(block) == EP_OUTGOING_DAMAGE, entry["edid"]
                for tag, data in clean_trailing_or(block):
                    if tag == "EPFD":
                        data = packed_mult
                    effects.append(pack_sub(tag, data))
            self.perk(entry["edid"], entry["name"], entry["desc"], effects)


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
