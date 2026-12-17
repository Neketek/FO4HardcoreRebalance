"""
Purpose: Audit all Vanilla + DLC Fallout 4 companions (stats, spells, perks, worn outfits, and weapons),
         find every NPC/RACE carrying hidden Health/DR/ER spells (such as abCompanionResistAdjust), and
         list all Flamer / Flamethrower & Companion weapons across the ESMs.
Prereqs: Fallout 4 install (FO4_DATA_DIR, default D:\\Modding\\StockGame\\Fallout 4\\Data); read-only.
Outputs: Formatted companion, hidden-resist-spell, and flamer weapon audit to stdout.
Usage:   uv run analysis/extract/inspect_companions.py
"""

from __future__ import annotations

import struct
import sys

from src.common.vanilla import vanilla_records

COMPANION_KEYWORDS = (
    "codsworth",
    "dogmeat",
    "prestongarvey",
    "companion",
    "curie",
    "danse",
    "hancock",
    "strong",
    "valentine",
    "piper",
    "cait",
    "maccready",
    "deacon",
    "x6-88",
    "longfellow",
    "gage",
    "dlc01companionada",
)

AVIF_NAMES = {
    0x000002D4: "Health",
    0x000002DF: "UnarmedDamage",
    0x000002E3: "DamageResist",
    0x000002EB: "EnergyResist",
    0x000002EA: "RadResist",
    0x000002E6: "PoisonResist",
}

DMGT_NAMES = {
    0x00060A81: "Energy",
    0x00060A82: "Fire",
    0x00060A83: "Cryo",
    0x00060A84: "Poison",
    0x00060A85: "Radiation",
    0x00060A87: "Physical",
}

TARGET_MGEF_AVS = {0x000002D4, 0x000002E3, 0x000002EB}


def build_index(label: str) -> dict[int, dict]:
    return {rec["fid"]: rec for rec in vanilla_records(label)}


def decode_prps(subs: list[tuple[str, bytes]]) -> list[str]:
    out: list[str] = []
    for tag, data in subs:
        if tag != "PRPS":
            continue
        for off in range(0, len(data) - 7, 8):
            fid, val = struct.unpack_from("<If", data, off)
            if fid in AVIF_NAMES:
                out.append(f"{AVIF_NAMES[fid]}={val:g}")
    return out


def spell_stat_effects(
    rec: dict,
    mgefs: dict[int, dict],
) -> list[str]:
    effects: list[str] = []
    cur_efid: int | None = None
    for tag, data in rec["subs"]:
        if tag == "EFID" and len(data) == 4:
            cur_efid = struct.unpack("<I", data)[0]
        elif tag == "EFIT" and len(data) >= 12 and cur_efid is not None:
            mag, _area, dur = struct.unpack_from("<fII", data, 0)
            mgef = mgefs.get(cur_efid)
            if not mgef:
                continue
            mdata = next((d for t, d in mgef["subs"] if t == "DATA"), None)
            av_fid = struct.unpack_from("<I", mdata, 56)[0] if mdata and len(mdata) >= 64 else 0
            edid_l = mgef["edid"].lower()
            if av_fid in TARGET_MGEF_AVS or any(
                k in edid_l for k in ("resistdamage", "resistenergy", "fortifyhealth", "damageresist", "energyresist")
            ):
                effects.append(f"{mgef['edid']}={mag:g}(dur={dur})")
    return effects


def decode_weap(rec: dict) -> str:
    dnam = next((d for t, d in rec["subs"] if t == "DNAM"), None)
    ammo_fid = struct.unpack_from("<I", dnam, 0)[0] if dnam and len(dnam) >= 4 else 0
    # FO4 WEAP DNAM: attackDamage (uint16) is at offset 0x16 (22) or in CRDT/DAMA; also check DNAM size
    atk = struct.unpack_from("<H", dnam, 22)[0] if dnam and len(dnam) >= 24 else 0
    dama_parts: list[str] = []
    for tag, data in rec["subs"]:
        if tag == "DAMA":
            for off in range(0, len(data) - 7, 8):
                dt_fid, amt = struct.unpack_from("<II", data, off)
                dama_parts.append(f"{DMGT_NAMES.get(dt_fid, f'0x{dt_fid:08X}')}={amt}")
    dama_s = ", ".join(dama_parts) if dama_parts else "none"
    return f"{rec['esm']}|{rec['fid']:08X} {rec['edid']:44s} atk={atk:3d} typed=[{dama_s}] ammo=0x{ammo_fid:08X}"


def main() -> int:
    npcs = vanilla_records("NPC_")
    races = build_index("RACE")
    spels = build_index("SPEL")
    mgefs = build_index("MGEF")
    weaps = build_index("WEAP")

    print("=== 1. ALL NPCs CARRYING abCompanionResistAdjust (0x00225F7C) ===")
    for rec in sorted(npcs, key=lambda r: (r["esm_idx"], r["edid"])):
        splos = [struct.unpack("<I", d)[0] for t, d in rec["subs"] if t == "SPLO" and len(d) == 4]
        if 0x00225F7C in splos:
            rnam = next((struct.unpack("<I", d)[0] for t, d in rec["subs"] if t == "RNAM" and len(d) == 4), 0)
            race = races.get(rnam)
            print(f"  {rec['esm']}|{rec['fid']:08X} {rec['edid']:36s} race={race['edid'] if race else hex(rnam)}")

    print("\n=== 2. ALL NPC/RACE SPELLS MODIFYING HEALTH / DR / ER ===")
    spell_users: dict[int, list[str]] = {}
    for rec in npcs:
        for t, d in rec["subs"]:
            if t == "SPLO" and len(d) == 4:
                spell_users.setdefault(struct.unpack("<I", d)[0], []).append(f"NPC:{rec['edid']}")
    for rec in races.values():
        for t, d in rec["subs"]:
            if t == "SPLO" and len(d) == 4:
                spell_users.setdefault(struct.unpack("<I", d)[0], []).append(f"RACE:{rec['edid']}")

    for sfid, users in sorted(spell_users.items()):
        srec = spels.get(sfid)
        if not srec:
            continue
        effs = spell_stat_effects(srec, mgefs)
        if effs:
            sample = ", ".join(users[:8]) + (f" (+{len(users) - 8} more)" if len(users) > 8 else "")
            print(f"  {srec['esm']}|{sfid:08X} {srec['edid']:34s} -> {', '.join(effs[:4])}")
            print(f"      used by ({len(users)}): {sample}")

    print("\n=== 3. ALL COMPANION WEAPONS (Comp* / Follower*) ===")
    comp_weaps = [
        w for w in weaps.values() if w["edid"].lower().startswith(("comp", "dlc01comp", "dlc03comp", "dlc04comp"))
    ]
    for w in sorted(comp_weaps, key=lambda r: (r["esm_idx"], r["edid"])):
        print(" ", decode_weap(w))

    print("\n=== 4. ALL FLAMER / FLAMETHROWER WEAPONS ===")
    flamers = [w for w in weaps.values() if "flamer" in w["edid"].lower() or "flamethrower" in w["edid"].lower()]
    for w in sorted(flamers, key=lambda r: (r["esm_idx"], r["edid"])):
        print(" ", decode_weap(w))

    return 0


if __name__ == "__main__":
    sys.exit(main())
