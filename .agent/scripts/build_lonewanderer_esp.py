"""
Purpose: Rebuild and binary-verify NeketekHardcoreHealthRebalance_Core_Perk_LoneWanderer.esp (remakes Lone Wanderer across all 4 ranks to grant +25/+50/+75/+100 Max HP and +50/+100/+150/+200 Carry Weight while solo, removing vanilla incoming DR, flat damage, and R4 AP bonuses; level reqs 1/10/20/30; ESL 0x0200, zero scripts).
Prereqs: None (self-contained; exact Fallout4.esm + DLCCoast.esm FormIDs and vanilla subrecord bytes embedded).
Outputs: <mod_root>/NeketekHardcoreHealthRebalance_Core_Perk_LoneWanderer.esp
Usage:   python .agent/scripts/build_lonewanderer_esp.py
"""
from pathlib import Path
import struct

MOD_DIR = Path(__file__).resolve().parents[2]
OUT_ESP = MOD_DIR / "NeketekHardcoreHealthRebalance_Core_Perk_LoneWanderer.esp"

# Masters: 00 = Fallout4.esm, 01 = DLCCoast.esm
MASTERS = ["Fallout4.esm", "DLCCoast.esm"]

# Exact FormIDs (verified directly from Fallout4.esm & DLCCoast.esm)
ETYP_EITHER_HAND    = 0x00013F44  # EitherHand
MGEF_FORTIFY_HEALTH = 0x0004A0D2  # AbFortifyHealth
MGEF_FORTIFY_CARRY  = 0x0004B24F  # AbFortifyCarryWeight
GLOB_HAS_COMPANION  = 0x00145867  # PlayerHasActiveCompanion

SPEL_LW_ABILITY     = 0x00248901  # AbPerkLoneWandererCarryWeight

PERK_LW_01          = 0x001D246B  # LoneWanderer01 (Fallout4.esm)
PERK_LW_02          = 0x001D246D  # LoneWanderer02 (Fallout4.esm)
PERK_LW_03          = 0x001D246E  # LoneWanderer03 (Fallout4.esm)
PERK_LW_04          = 0x010365F8  # DLC03_LoneWanderer04 (DLCCoast.esm -> master 01)

RANK_TIERS = [
    # (rank_fid, hp_bonus, carry_bonus)
    (PERK_LW_01, 25.0,  50.0),
    (PERK_LW_02, 50.0, 100.0),
    (PERK_LW_03, 75.0, 150.0),
    (PERK_LW_04, 100.0, 200.0),
]

# Exact vanilla Ability SPIT (36 bytes) & Lone Wanderer CHA >= 3 CTDA + icon SNAM
VANILLA_ABILITY_SPIT = bytes.fromhex(
    "000000000000000004000000000000000000000000000000000000000000000000000000"
)
LW_CHA_CTDA = struct.pack(
    "<B3sfH2sIIIIi", 0x60, b"\x00\x00\x00", 3.0, 277, b"\x00\x00", 0x000002C5, 0, 2, 0x00000014, -1
)
LW_SNAM = bytes.fromhex("ab1c2100")

PERK_SPECS = [
    (
        PERK_LW_01, "LoneWanderer01", 0, PERK_LW_02, SPEL_LW_ABILITY,
        "Who needs friends, anyway? When adventuring without a companion, gain +25 maximum Health and +50 carry weight.",
    ),
    (
        PERK_LW_02, "LoneWanderer02", 10, PERK_LW_03, None,
        "When adventuring without a companion, gain +50 maximum Health and +100 carry weight.",
    ),
    (
        PERK_LW_03, "LoneWanderer03", 20, PERK_LW_04, None,
        "When adventuring without a companion, gain +75 maximum Health and +150 carry weight.",
    ),
    (
        PERK_LW_04, "DLC03_LoneWanderer04", 30, PERK_LW_01, None,
        "When adventuring without a companion, gain +100 maximum Health and +200 carry weight.",
    ),
]


def pack_sub(tag: str, data: bytes) -> bytes:
    assert len(tag) == 4 and len(data) <= 0xFFFF
    return tag.encode("latin1") + struct.pack("<H", len(data)) + data


def pack_rec(sig: str, flags: int, fid: int, ver: int, payload: bytes) -> bytes:
    return sig.encode("latin1") + struct.pack("<IIIIHH", len(payload), flags, fid, 0, ver, 0) + payload


def pack_ctda(func: int, p1: int, want: float, op: int = 0x00) -> bytes:
    return struct.pack("<B3sfH2sIIIIi", op, b"\x00\x00\x00", want, func, b"\x00\x00", p1, 0, 0, 0, -1)


def build_ability_spel() -> bytes:
    subs = [
        pack_sub("EDID", b"AbPerkLoneWandererCarryWeight\x00"),
        pack_sub("OBND", b"\x00" * 12),
        pack_sub("FULL", b"Lone Wanderer\x00"),
        pack_sub("ETYP", struct.pack("<I", ETYP_EITHER_HAND)),
        pack_sub("DESC", b"\x00"),
        pack_sub("SPIT", VANILLA_ABILITY_SPIT),
    ]
    rank_fids = [t[0] for t in RANK_TIERS]
    for idx, (_, hp_val, carry_val) in enumerate(RANK_TIERS):
        conds = [pack_ctda(74, GLOB_HAS_COMPANION, 0.0)]  # GetGlobalValue(PlayerHasActiveCompanion) == 0
        if idx > 0:
            conds.append(pack_ctda(448, rank_fids[idx], 1.0))      # HasPerk(current rank) == 1
        if idx + 1 < len(rank_fids):
            conds.append(pack_ctda(448, rank_fids[idx + 1], 0.0))  # HasPerk(next rank) == 0

        for mgef_fid, mag in ((MGEF_FORTIFY_HEALTH, hp_val), (MGEF_FORTIFY_CARRY, carry_val)):
            subs.append(pack_sub("EFID", struct.pack("<I", mgef_fid)))
            subs.append(pack_sub("EFIT", struct.pack("<fII", mag, 0, 0)))
            for c in conds:
                subs.append(pack_sub("CTDA", c))
    return pack_rec("SPEL", 0x00000000, SPEL_LW_ABILITY, 131, b"".join(subs))


def build_perk_rec(fid: int, edid: str, min_lvl: int, next_fid: int, ability_fid: int | None, desc: str) -> bytes:
    subs = [
        pack_sub("EDID", edid.encode("ascii") + b"\x00"),
        pack_sub("FULL", b"Lone Wanderer\x00"),
        pack_sub("DESC", desc.encode("ascii") + b"\x00"),
        pack_sub("CTDA", LW_CHA_CTDA),
        pack_sub("DATA", struct.pack("<BBBBB", 0, min_lvl, 4, 1, 0)),
        pack_sub("SNAM", LW_SNAM),
        pack_sub("NNAM", struct.pack("<I", next_fid)),
    ]
    if ability_fid is not None:
        subs.append(pack_sub("PRKE", b"\x01\x00\x04"))
        subs.append(pack_sub("DATA", struct.pack("<I", ability_fid)))
        subs.append(pack_sub("PRKF", b""))
    return pack_rec("PERK", 0x00000000, fid, 131, b"".join(subs))


def main() -> None:
    spel_rec = build_ability_spel()
    spel_grup = b"GRUP" + struct.pack("<I4sIIHH", 24 + len(spel_rec), b"SPEL", 0, 0, 0, 0) + spel_rec

    perk_recs = [build_perk_rec(*spec) for spec in PERK_SPECS]
    perk_body = b"".join(perk_recs)
    perk_grup = b"GRUP" + struct.pack("<I4sIIHH", 24 + len(perk_body), b"PERK", 0, 0, 0, 0) + perk_body

    num_records = (1 + 1) + (1 + len(perk_recs))
    tes4_subs = [
        pack_sub("HEDR", struct.pack("<fII", 0.95, num_records, 0x00000800)),
        pack_sub("CNAM", b"Neketek\x00"),
        pack_sub("SNAM", b"Neketek Hardcore Health Rebalance - Lone Wanderer Remake (+25/50/75/100 HP & +50/100/150/200 Carry Weight while solo; ESL-flagged, zero scripts).\x00"),
    ]
    for m in MASTERS:
        tes4_subs.append(pack_sub("MAST", m.encode("ascii") + b"\x00"))
        tes4_subs.append(pack_sub("DATA", struct.pack("<Q", 0)))
    tes4_subs.append(pack_sub("INTV", struct.pack("<I", 1)))
    tes4_rec = pack_rec("TES4", 0x00000200, 0x00000000, 131, b"".join(tes4_subs))

    OUT_ESP.write_bytes(tes4_rec + spel_grup + perk_grup)

    # Full binary self-verification
    raw = OUT_ESP.read_bytes()
    assert raw[:4] == b"TES4"
    t_sz, t_fl, _ = struct.unpack_from("<III", raw, 4)
    assert t_fl == 0x00000200, f"Expected ESL 0x0200, got 0x{t_fl:X}"

    pos = 24 + t_sz
    seen_spels = {}
    seen_perks = {}
    while pos < len(raw):
        assert raw[pos:pos+4] == b"GRUP"
        g_sz = struct.unpack_from("<I", raw, pos+4)[0]
        g_lbl = raw[pos+8:pos+12].decode("ascii")
        g_end = pos + g_sz
        p = pos + 24
        while p < g_end:
            rt = raw[p:p+4].decode("ascii")
            assert rt == g_lbl
            rsz, rfl, rfid = struct.unpack_from("<III", raw, p+4)
            assert (rfid >> 24) in (0, 1)
            rec = raw[p+24:p+24+rsz]
            p += 24 + rsz
            q = 0
            edid = ""
            desc_str = ""
            perk_lvl = None
            effects = []
            cur_ef = None
            has_prke = False
            while q < len(rec):
                st = rec[q:q+4].decode("ascii")
                sl = struct.unpack_from("<H", rec, q+4)[0]
                q += 6
                sd = rec[q:q+sl]
                q += sl
                if st == "EDID":
                    edid = sd.rstrip(b"\x00").decode("ascii")
                elif st == "DESC":
                    desc_str = sd.rstrip(b"\x00").decode("ascii")
                elif st == "DATA" and rt == "PERK" and sl == 5:
                    perk_lvl = sd[1]
                elif st == "PRKE":
                    has_prke = True
                elif st == "EFID":
                    cur_ef = {"efid": struct.unpack("<I", sd)[0], "conds": []}
                    effects.append(cur_ef)
                elif st == "EFIT":
                    mag, area, dur = struct.unpack("<fII", sd)
                    cur_ef["mag"], cur_ef["area"], cur_ef["dur"] = mag, area, dur
                elif st == "CTDA" and cur_ef is not None:
                    assert len(sd) == 32
                    op, _, comp, fn, _, p1, p2, runon, ref, unk = struct.unpack("<B3sfH2sIIIIi", sd)
                    assert op == 0 and runon == 0 and ref == 0 and unk == -1
                    cur_ef["conds"].append((fn, p1, comp))
            assert q == len(rec)
            if rt == "SPEL":
                assert len(effects) == 8
                for ef in effects:
                    assert (74, GLOB_HAS_COMPANION, 0.0) in ef["conds"]
                seen_spels[rfid] = (edid, effects)
            elif rt == "PERK":
                assert "without a companion" in desc_str
                assert perk_lvl in (0, 10, 20, 30)
                if rfid == PERK_LW_01:
                    assert has_prke
                else:
                    assert not has_prke
                seen_perks[rfid] = (edid, perk_lvl, desc_str)
        assert p == g_end
        pos = g_end
    assert pos == len(raw)
    assert set(seen_spels.keys()) == {SPEL_LW_ABILITY}
    assert set(seen_perks.keys()) == {PERK_LW_01, PERK_LW_02, PERK_LW_03, PERK_LW_04}

    print(f"Built {OUT_ESP} ({len(raw):,d} bytes, ESL 0x0200, {len(seen_spels)} SPEL + {len(seen_perks)} PERK)")
    for fid, (edid, efs) in seen_spels.items():
        hp_mags = [int(e["mag"]) for e in efs if e["efid"] == MGEF_FORTIFY_HEALTH]
        cw_mags = [int(e["mag"]) for e in efs if e["efid"] == MGEF_FORTIFY_CARRY]
        print(f"  SPEL 0x{fid:08X} {edid} | HP={hp_mags} | Carry={cw_mags}")
    for fid, (edid, lvl, desc) in seen_perks.items():
        lvl_disp = 1 if lvl == 0 else lvl
        print(f"  PERK 0x{fid:08X} {edid:20s} | Lv {lvl_disp:2d} | {desc}")
    print("ALL BINARY ESP ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
