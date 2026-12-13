"""
Purpose: Rebuild and binary-verify NeketekHardcoreHealthRebalance_Opt_Perk_LifeGiver.esp (triples Life Giver HP bonus to +60 / +60 / +60 = +180 Max HP across ranks 1-3, lowers R3 out-of-combat HealRate to 0.1%/s [~0.5 HP/s at 470-500 HP], preserves 1/8/20 level reqs, with updated PERK descriptions; ESL 0x0200, zero scripts).
Prereqs: None (self-contained; exact Fallout4.esm FormIDs and vanilla subrecord bytes embedded).
Outputs: <mod_root>/NeketekHardcoreHealthRebalance_Opt_Perk_LifeGiver.esp
Usage:   python .agent/scripts/build_lifegiver_esp.py
"""
from pathlib import Path
import struct

MOD_DIR = Path(__file__).resolve().parents[2]
OUT_ESP = MOD_DIR / "NeketekHardcoreHealthRebalance_Opt_Perk_LifeGiver.esp"

# Exact Fallout4.esm FormIDs (verified directly from Fallout4.esm)
ETYP_EITHER_HAND     = 0x00013F44  # EitherHand
MGEF_FORTIFY_HEALTH  = 0x0004A0D2  # AbFortifyHealth
MGEF_FORTIFY_HEAL    = 0x0004D8A8  # AbFortifyHealRate

SPEL_LIFEGIVER_01    = 0x0004A0D3  # AbPerkLifeGiver01
SPEL_LIFEGIVER_02    = 0x001D2464  # AbPerkLifeGiver02
SPEL_LIFEGIVER_03    = 0x001D2466  # AbPerkLifeGiver03

PERK_LIFEGIVER_01    = 0x0004A0CF  # LifeGiver01
PERK_LIFEGIVER_02    = 0x001D2465  # LifeGiver02
PERK_LIFEGIVER_03    = 0x001D2467  # LifeGiver03

HP_BONUS_PER_RANK = 60.0  # 3x vanilla (+20 -> +60 per rank, +180 total)
HEAL_RATE_R3      = 0.1   # 0.1% Max HP/s out-of-combat (~0.4-0.5 HP/s at 400-500 HP; vanilla: 0.5%)

# Exact vanilla Ability SPIT subrecord (36 bytes)
VANILLA_ABILITY_SPIT = bytes.fromhex(
    "000000000000000004000000000000000000000000000000000000000000000000000000"
)

# Exact vanilla LifeGiver PERK metadata (END >= 3, icon SNAM 0x001A7647)
LIFEGIVER_CTDA = struct.pack(
    "<B3sfH2sIIIIi", 0x60, b"\x00\x00\x00", 3.0, 277, b"\x00\x00", 0x000002C4, 0, 2, 0x00000014, -1
)
LIFEGIVER_SNAM = bytes.fromhex("47761a00")

SPEL_SPECS = [
    (SPEL_LIFEGIVER_01, "AbPerkLifeGiver01", "Life Giver", [(MGEF_FORTIFY_HEALTH, HP_BONUS_PER_RANK)]),
    (SPEL_LIFEGIVER_02, "AbPerkLifeGiver02", "Life Giver", [(MGEF_FORTIFY_HEALTH, HP_BONUS_PER_RANK)]),
    (
        SPEL_LIFEGIVER_03, "AbPerkLifeGiver03", "Life Giver",
        [(MGEF_FORTIFY_HEAL, HEAL_RATE_R3), (MGEF_FORTIFY_HEALTH, HP_BONUS_PER_RANK)],
    ),
]

PERK_SPECS = [
    (
        PERK_LIFEGIVER_01, "LifeGiver01", 0, PERK_LIFEGIVER_02, SPEL_LIFEGIVER_01,
        "You embody wellness! Instantly gain +60 maximum Health.",
    ),
    (
        PERK_LIFEGIVER_02, "LifeGiver02", 8, PERK_LIFEGIVER_03, SPEL_LIFEGIVER_02,
        "You instantly gain another +60 maximum Health.",
    ),
    (
        PERK_LIFEGIVER_03, "LifeGiver03", 20, PERK_LIFEGIVER_01, SPEL_LIFEGIVER_03,
        "You instantly gain another +60 maximum Health, and slowly regenerate lost Health.",
    ),
]


def pack_sub(tag: str, data: bytes) -> bytes:
    assert len(tag) == 4 and len(data) <= 0xFFFF
    return tag.encode("latin1") + struct.pack("<H", len(data)) + data


def pack_rec(sig: str, flags: int, fid: int, ver: int, payload: bytes) -> bytes:
    return sig.encode("latin1") + struct.pack("<IIIIHH", len(payload), flags, fid, 0, ver, 0) + payload


def build_spel(fid: int, edid: str, full: str, effects: list[tuple[int, float]]) -> bytes:
    subs = [
        pack_sub("EDID", edid.encode("ascii") + b"\x00"),
        pack_sub("OBND", b"\x00" * 12),
        pack_sub("FULL", full.encode("ascii") + b"\x00"),
        pack_sub("ETYP", struct.pack("<I", ETYP_EITHER_HAND)),
        pack_sub("DESC", b"\x00"),
        pack_sub("SPIT", VANILLA_ABILITY_SPIT),
    ]
    for mgef_fid, mag in effects:
        subs.append(pack_sub("EFID", struct.pack("<I", mgef_fid)))
        subs.append(pack_sub("EFIT", struct.pack("<fII", mag, 0, 0)))
    return pack_rec("SPEL", 0x00000000, fid, 131, b"".join(subs))


def build_perk(fid: int, edid: str, min_lvl: int, next_fid: int, ability_fid: int, desc: str) -> bytes:
    subs = [
        pack_sub("EDID", edid.encode("ascii") + b"\x00"),
        pack_sub("FULL", b"Life Giver\x00"),
        pack_sub("DESC", desc.encode("ascii") + b"\x00"),
        pack_sub("CTDA", LIFEGIVER_CTDA),
        pack_sub("DATA", struct.pack("<BBBBB", 0, min_lvl, 3, 1, 0)),
        pack_sub("SNAM", LIFEGIVER_SNAM),
        pack_sub("NNAM", struct.pack("<I", next_fid)),
        pack_sub("PRKE", b"\x01\x00\x00"),
        pack_sub("DATA", struct.pack("<I", ability_fid)),
        pack_sub("PRKF", b""),
    ]
    return pack_rec("PERK", 0x00000000, fid, 131, b"".join(subs))


def main() -> None:
    spel_recs = [build_spel(*spec) for spec in SPEL_SPECS]
    spel_body = b"".join(spel_recs)
    spel_grup = b"GRUP" + struct.pack("<I4sIIHH", 24 + len(spel_body), b"SPEL", 0, 0, 0, 0) + spel_body

    perk_recs = [build_perk(*spec) for spec in PERK_SPECS]
    perk_body = b"".join(perk_recs)
    perk_grup = b"GRUP" + struct.pack("<I4sIIHH", 24 + len(perk_body), b"PERK", 0, 0, 0, 0) + perk_body

    num_records = (1 + len(spel_recs)) + (1 + len(perk_recs))
    tes4_subs = [
        pack_sub("HEDR", struct.pack("<fII", 0.95, num_records, 0x00000800)),
        pack_sub("CNAM", b"Neketek\x00"),
        pack_sub("SNAM", b"Neketek Hardcore Health Rebalance - Life Giver Perk Rebalance (+60/+60/+60 = +180 Max HP; ESL-flagged, zero scripts).\x00"),
        pack_sub("MAST", b"Fallout4.esm\x00"),
        pack_sub("DATA", struct.pack("<Q", 0)),
        pack_sub("INTV", struct.pack("<I", 1)),
    ]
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
            rec = raw[p+24:p+24+rsz]
            p += 24 + rsz
            q = 0
            edid = ""
            desc_str = ""
            perk_lvl = None
            effects = []
            cur_efid = None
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
                elif st == "EFID":
                    cur_efid = struct.unpack("<I", sd)[0]
                elif st == "EFIT":
                    mag, area, dur = struct.unpack("<fII", sd)
                    effects.append((cur_efid, mag, area, dur))
            assert q == len(rec)
            if rt == "SPEL":
                seen_spels[rfid] = (edid, effects)
            elif rt == "PERK":
                assert "+60 maximum Health" in desc_str
                assert perk_lvl in (0, 8, 20)
                seen_perks[rfid] = (edid, perk_lvl, desc_str)
        assert p == g_end
        pos = g_end
    assert pos == len(raw)
    assert set(seen_spels.keys()) == {SPEL_LIFEGIVER_01, SPEL_LIFEGIVER_02, SPEL_LIFEGIVER_03}
    assert seen_spels[SPEL_LIFEGIVER_01][1] == [(MGEF_FORTIFY_HEALTH, 60.0, 0, 0)]
    assert seen_spels[SPEL_LIFEGIVER_02][1] == [(MGEF_FORTIFY_HEALTH, 60.0, 0, 0)]
    assert seen_spels[SPEL_LIFEGIVER_03][1][0][0] == MGEF_FORTIFY_HEAL and abs(seen_spels[SPEL_LIFEGIVER_03][1][0][1] - HEAL_RATE_R3) < 1e-6
    assert seen_spels[SPEL_LIFEGIVER_03][1][1] == (MGEF_FORTIFY_HEALTH, 60.0, 0, 0)
    assert len(seen_perks) == 3

    print(f"Built {OUT_ESP} ({len(raw):,d} bytes, ESL 0x0200, {len(seen_spels)} SPEL + {len(seen_perks)} PERK)")
    for fid, (edid, efs) in seen_spels.items():
        ef_s = ", ".join(f"0x{m:08X}={mag:g}" for m, mag, _, _ in efs)
        print(f"  SPEL 0x{fid:08X} {edid:18s} | {ef_s}")
    for fid, (edid, lvl, desc) in seen_perks.items():
        lvl_disp = 1 if lvl == 0 else lvl
        print(f"  PERK 0x{fid:08X} {edid:12s} | Lv {lvl_disp:2d} | {desc}")
    print("ALL BINARY ESP ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
