"""Builder for NHWR_Core_Perks_DLCFactions.esp (DLC faction & DLC SPECIAL perks).

Covers Ace Operator, Pack Alpha, Crusader/Inquisitor of Atom, Protector/Destroyer of Acadia, Awareness R2, and
Steady Aim R1-R3. Values: src/configs/esp/NHWR_Core_Perks_DLCFactions.yml. Vanilla records (Fallout4 + DLC) are read
on demand and remapped to this plugin's masters (Fallout4, DLCCoast, DLCNukaWorld).
"""

from __future__ import annotations

import struct

from src.common.esp import EspPaths, build_esp, pack_rec, pack_sub, run_cli, zstr
from src.common.esp_constants import (
    AV_RADS,
    EP_ARMOR_PENETRATION,
    EP_FN_MULTIPLY,
    EP_INCOMING_DAMAGE,
    EP_INCOMING_SPELL_MAGNITUDE,
    EP_LIMB_DAMAGE,
    EP_OUTGOING_DAMAGE,
    EP_STEALTH_DETECTION,
    EP_VATS_AP_COST,
    EP_VATS_HIT_CHANCE,
    EP_WEAPON_SPREAD,
    FN_GET_ACTOR_VALUE,
    FN_IS_IN_IRON_SIGHTS,
    FN_LAST_HIT_DAMAGE_TYPE,
    KW_WEAPON_SHOTGUN,
    OP_EQ,
    OP_GE,
    OP_LT,
    PRKC_OWNER,
    PRKC_WEAPON_OR_SPELL,
    TABS_OWNER_ONLY,
    TABS_OWNER_WEAPON,
    TABS_OWNER_WEAPON_TARGET,
)
from src.common.esp_perks import (
    DLC_FACTION_MASTERS,
    WEAPON_TAB_CONDS,
    PerkBuilder,
    cond,
    cond_has_keyword,
    ep_float,
    next_rank_conds,
    remap_fid,
)
from src.common.vanilla import vanilla_records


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
                EP_INCOMING_SPELL_MAGNITUDE,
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

        self.acadia_perks()
        self.awareness()
        self.steady_aim()
        return self.perk_groups()

    def acadia_perks(self) -> None:
        prot = self.cfg["protector_acadia"]
        self.perk(prot["perk_edid"], prot["name"], prot["desc"], [], keep_non_ep=True)
        van_spel = next(s for s in vanilla_records("SPEL") if s["edid"] == prot["spell_edid"])
        spel_fid = remap_fid(van_spel["fid"], van_spel["esm_idx"], self.active_masters)
        resist = float(prot["resist"])
        subs: list[bytes] = []
        efit_count = 0
        for tag, data in van_spel["subs"]:
            if tag == "FULL":
                data = zstr(prot["name"])
            elif tag == "DESC":
                data = zstr("")
            elif tag == "EFIT":
                _, area, dur = struct.unpack("<fII", data)
                data = struct.pack("<fII", resist, area, dur)
                efit_count += 1
            subs.append(pack_sub(tag, data))
        assert efit_count == 2, f"Expected 2 EFITs in {prot['spell_edid']}, got {efit_count}"
        self.spel_records.append(pack_rec("SPEL", van_spel["flags"], spel_fid, van_spel["ver"], b"".join(subs)))
        self.spel_fids.append(spel_fid)

        dest = self.cfg["destroyer_acadia"]
        self.perk(dest["perk_edid"], dest["name"], dest["desc"], [], keep_non_ep=True)
        dest_effects = (
            ep_float(EP_ARMOR_PENETRATION, EP_FN_MULTIPLY, TABS_OWNER_WEAPON_TARGET, dest["armor_pen"], {})
            + ep_float(EP_LIMB_DAMAGE, EP_FN_MULTIPLY, TABS_OWNER_WEAPON_TARGET, dest["limb"], {})
            + ep_float(EP_INCOMING_DAMAGE, EP_FN_MULTIPLY, TABS_OWNER_WEAPON_TARGET, dest["incoming"], {})
        )
        self.perk(dest["bonus_edid"], dest["name"], "", dest_effects)
        self.mesg(dest["msg_edid"], dest["msg_desc"], full=dest["msg_title"])

    def awareness(self) -> None:
        aw = self.cfg["awareness"]
        self.perk(
            aw["edid"],
            aw["name"],
            aw["desc"],
            ep_float(EP_VATS_HIT_CHANCE, EP_FN_MULTIPLY, TABS_OWNER_ONLY, aw["vats"], {}),
        )

    def steady_aim(self) -> None:
        sa = self.cfg["steady_aim"]
        fids = self.rank_fids([r["edid"] for r in sa["ranks"]])
        hipfire = [cond(OP_EQ, FN_IS_IN_IRON_SIGHTS, 0, 0.0)]
        not_shotgun = [cond_has_keyword(KW_WEAPON_SHOTGUN, 0.0)]
        for i, r in enumerate(sa["ranks"]):
            conds = {PRKC_OWNER: next_rank_conds(fids, i) + hipfire, PRKC_WEAPON_OR_SPELL: not_shotgun}
            effects = ep_float(EP_WEAPON_SPREAD, EP_FN_MULTIPLY, TABS_OWNER_WEAPON, r["spread"], conds)
            self.perk(r["edid"], sa["name"], r["desc"], effects, level=r.get("level"), num_ranks=len(sa["ranks"]))


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
