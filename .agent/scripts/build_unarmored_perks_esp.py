"""
Purpose: Rebuild and binary-verify NeketekHardcoreWeaponRebalance_UnarmoredPerks.esp (rebalances Toughness & Refractor to +16/+32/+48/+64/+80 DR/ER while unarmored, halved to +8/+16/+24/+32/+40 while wearing armor, armored outfits, Ballistic Weave, or Power Armor; level reqs 1/5/10/15/20; ESL 0x0200, zero scripts).
Prereqs: None (self-contained; exact Fallout4.esm FormIDs and vanilla subrecord bytes embedded).
Outputs: <mod_root>/NeketekHardcoreWeaponRebalance_UnarmoredPerks.esp
Usage:   python .agent/scripts/build_unarmored_perks_esp.py
"""
from pathlib import Path
import struct

MOD_DIR = Path(__file__).resolve().parents[2]
OUT_ESP = MOD_DIR / "NeketekHardcoreWeaponRebalance_UnarmoredPerks.esp"

# Exact Fallout4.esm FormIDs (verified directly from Fallout4.esm)
ETYP_EITHER_HAND = 0x00013F44  # EitherHand

# Armor detection keywords via WornHasKeyword (fn=682):
KW_OBJECT_TYPE_ARMOR = 0x000F4AE9  # Modular armor, helmets, Cage/Spike + 29 full-body outfits via NHWR_ArmoredOutfits.ini
KW_ARMOR_TYPE_POWER  = 0x0004D8A1  # Power Armor pieces and bare Power Armor Frames
KW_BALLISTIC_WEAVE   = 0x0020DE45  # dn_HasRailroad_ClothingArmor (Ballistic Weave Mk1-Mk5)

ARMOR_KEYWORDS = [
    KW_OBJECT_TYPE_ARMOR,
    KW_ARMOR_TYPE_POWER,
    KW_BALLISTIC_WEAVE,
]

# Ability SPEL & MGEF FormIDs
SPEL_TOUGHNESS = 0x0004A0AD  # AbPerkToughness
MGEF_TOUGHNESS = 0x0004A0AC  # AbFortifyResistDamage
SPEL_REFRACTOR = 0x000CA9A0  # AbPerkRefractor
MGEF_REFRACTOR = 0x000559A4  # AbFortifyResistEnergy

# Exact vanilla Ability SPIT subrecord (36 bytes, identical for both abilities)
VANILLA_ABILITY_SPIT = bytes.fromhex(
    "000000000000000004000000000000000000000000000000000000000000000000000000"
)

# Exact vanilla Toughness01..05 and Refractor01..05 metadata (END >= 1 / PER >= 7)
TOUGHNESS_CTDA = bytes.fromhex("607273410000803f15010000c4020000000000000200000014000000ffffffff")
TOUGHNESS_SNAM = bytes.fromhex("fc721a00")
REFRACTOR_CTDA = bytes.fromhex("607273410000e04015010000c3020000000000000200000014000000ffffffff")
REFRACTOR_SNAM = bytes.fromhex("3f622100")

UNARMORED_MAGS = [16.0, 32.0, 48.0, 64.0, 80.0]
ARMORED_MAGS   = [8.0,  16.0, 24.0, 32.0, 40.0]

TOUGHNESS_PERKS = [
    (
        0x0004A0AB, "Toughness01", 0, 0x0004A0AE, SPEL_TOUGHNESS,
        "If nothing else, you can take a beating! Gain +16 Damage Resistance while unarmored, or half when armored.",
    ),
    (
        0x0004A0AE, "Toughness02", 5, 0x0004A0AF, None,
        "Gain +32 Damage Resistance while unarmored, or half when armored.",
    ),
    (
        0x0004A0AF, "Toughness03", 10, 0x00065E5D, None,
        "Gain +48 Damage Resistance while unarmored, or half when armored.",
    ),
    (
        0x00065E5D, "Toughness04", 15, 0x00065E5E, None,
        "Gain +64 Damage Resistance while unarmored, or half when armored.",
    ),
    (
        0x00065E5E, "Toughness05", 20, 0x0004A0AB, None,
        "Gain +80 Damage Resistance while unarmored, or half when armored.",
    ),
]

REFRACTOR_PERKS = [
    (
        0x000CA99D, "Refractor01", 0, 0x000CA99E, SPEL_REFRACTOR,
        "You must be part mirror! Gain +16 Energy Resistance while unarmored, or half when armored.",
    ),
    (
        0x000CA99E, "Refractor02", 5, 0x000CA99F, SPEL_REFRACTOR,
        "Gain +32 Energy Resistance while unarmored, or half when armored.",
    ),
    (
        0x000CA99F, "Refractor03", 10, 0x00065E4B, SPEL_REFRACTOR,
        "Gain +48 Energy Resistance while unarmored, or half when armored.",
    ),
    (
        0x00065E4B, "Refractor04", 15, 0x00065E4C, SPEL_REFRACTOR,
        "Gain +64 Energy Resistance while unarmored, or half when armored.",
    ),
    (
        0x00065E4C, "Refractor05", 20, 0x000CA99D, SPEL_REFRACTOR,
        "Gain +80 Energy Resistance while unarmored, or half when armored.",
    ),
]


def pack_sub(tag: str, data: bytes) -> bytes:
    assert len(tag) == 4 and len(data) <= 0xFFFF
    return tag.encode("latin1") + struct.pack("<H", len(data)) + data


def pack_rec(sig: str, flags: int, fid: int, ver: int, payload: bytes) -> bytes:
    return sig.encode("latin1") + struct.pack("<IIIIHH", len(payload), flags, fid, 0, ver, 0) + payload


def pack_ctda(func: int, p1: int, want: float, op: int = 0x00) -> bytes:
    # 32-byte FO4 CTDA: op(1) [0x00=Eq+AND, 0x01=Eq+OR], pad(3), comp(f), func(H), pad(2), p1(I), p2(I), runOn(I)=0 (Subject), ref(I)=0, unk(i)=-1
    return struct.pack("<B3sfH2sIIIIi", op, b"\x00\x00\x00", want, func, b"\x00\x00", p1, 0, 0, 0, -1)


def build_ability_spel(spel_fid: int, edid: str, full: str, mgef_fid: int, rank_fids: list[int]) -> bytes:
    subs = [
        pack_sub("EDID", edid.encode("ascii") + b"\x00"),
        pack_sub("OBND", b"\x00" * 12),
        pack_sub("FULL", full.encode("ascii") + b"\x00"),
        pack_sub("ETYP", struct.pack("<I", ETYP_EITHER_HAND)),
        pack_sub("DESC", b"\x00"),
        pack_sub("SPIT", VANILLA_ABILITY_SPIT),
    ]
    # 5 Unarmored rank effects (100%): HasPerk_rank AND !Armor AND !PA AND !Weave
    for idx, mag in enumerate(UNARMORED_MAGS):
        subs.append(pack_sub("EFID", struct.pack("<I", mgef_fid)))
        subs.append(pack_sub("EFIT", struct.pack("<fII", mag, 0, 0)))
        if idx > 0:
            subs.append(pack_sub("CTDA", pack_ctda(448, rank_fids[idx], 1.0, 0x00)))
        if idx + 1 < len(rank_fids):
            subs.append(pack_sub("CTDA", pack_ctda(448, rank_fids[idx + 1], 0.0, 0x00)))
        for kw in ARMOR_KEYWORDS:
            subs.append(pack_sub("CTDA", pack_ctda(682, kw, 0.0, 0x00)))

    # 5 Armored rank effects (50%): HasPerk_rank AND (Armor OR PA OR Weave)
    # In Creation Engine, OR (0x01) binds tighter than AND (0x00); last keyword uses 0x00 to close the OR group.
    for idx, mag in enumerate(ARMORED_MAGS):
        subs.append(pack_sub("EFID", struct.pack("<I", mgef_fid)))
        subs.append(pack_sub("EFIT", struct.pack("<fII", mag, 0, 0)))
        if idx > 0:
            subs.append(pack_sub("CTDA", pack_ctda(448, rank_fids[idx], 1.0, 0x00)))
        if idx + 1 < len(rank_fids):
            subs.append(pack_sub("CTDA", pack_ctda(448, rank_fids[idx + 1], 0.0, 0x00)))
        for k_idx, kw in enumerate(ARMOR_KEYWORDS):
            op = 0x01 if k_idx < len(ARMOR_KEYWORDS) - 1 else 0x00
            subs.append(pack_sub("CTDA", pack_ctda(682, kw, 1.0, op)))

    return pack_rec("SPEL", 0x00000000, spel_fid, 131, b"".join(subs))


def build_perk_rec(
    fid: int, edid: str, full: str, desc: str, ctda_raw: bytes,
    min_level: int, snam_raw: bytes, next_fid: int, ability_fid: int | None
) -> bytes:
    subs = [
        pack_sub("EDID", edid.encode("ascii") + b"\x00"),
        pack_sub("FULL", full.encode("ascii") + b"\x00"),
        pack_sub("DESC", desc.encode("ascii") + b"\x00"),
        pack_sub("CTDA", ctda_raw),
        pack_sub("DATA", struct.pack("<BBBBB", 0, min_level, 5, 1, 0)),
        pack_sub("SNAM", snam_raw),
        pack_sub("NNAM", struct.pack("<I", next_fid)),
    ]
    if ability_fid is not None:
        subs.append(pack_sub("PRKE", b"\x01\x00\x00"))
        subs.append(pack_sub("DATA", struct.pack("<I", ability_fid)))
        subs.append(pack_sub("PRKF", b""))
    return pack_rec("PERK", 0x00000000, fid, 131, b"".join(subs))


def main() -> None:
    spel_recs = [
        build_ability_spel(
            SPEL_TOUGHNESS, "AbPerkToughness", "Toughness", MGEF_TOUGHNESS,
            [p[0] for p in TOUGHNESS_PERKS],
        ),
        build_ability_spel(
            SPEL_REFRACTOR, "AbPerkRefractor", "Refractor", MGEF_REFRACTOR,
            [p[0] for p in REFRACTOR_PERKS],
        ),
    ]
    spel_body = b"".join(spel_recs)
    spel_grup = b"GRUP" + struct.pack("<I4sIIHH", 24 + len(spel_body), b"SPEL", 0, 0, 0, 0) + spel_body

    perk_recs = []
    for fid, edid, min_lvl, next_fid, ab_fid, desc in TOUGHNESS_PERKS:
        perk_recs.append(build_perk_rec(fid, edid, "Toughness", desc, TOUGHNESS_CTDA, min_lvl, TOUGHNESS_SNAM, next_fid, ab_fid))
    for fid, edid, min_lvl, next_fid, ab_fid, desc in REFRACTOR_PERKS:
        perk_recs.append(build_perk_rec(fid, edid, "Refractor", desc, REFRACTOR_CTDA, min_lvl, REFRACTOR_SNAM, next_fid, ab_fid))
    perk_body = b"".join(perk_recs)
    perk_grup = b"GRUP" + struct.pack("<I4sIIHH", 24 + len(perk_body), b"PERK", 0, 0, 0, 0) + perk_body

    num_records = (1 + len(spel_recs)) + (1 + len(perk_recs))
    tes4_subs = [
        pack_sub("HEDR", struct.pack("<fII", 0.95, num_records, 0x00000800)),
        pack_sub("CNAM", b"Neketek\x00"),
        pack_sub("SNAM", b"Neketek Hardcore Weapon Rebalance - Toughness & Refractor (+16/32/48/64/80 unarmored, half when armored; ESL-flagged, zero scripts).\x00"),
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
            effects = []
            cur_ef = None
            desc_str = ""
            perk_lvl = None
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
                    cur_ef = {"efid": struct.unpack("<I", sd)[0], "conds": []}
                    effects.append(cur_ef)
                elif st == "EFIT":
                    mag, area, dur = struct.unpack("<fII", sd)
                    cur_ef["mag"], cur_ef["area"], cur_ef["dur"] = mag, area, dur
                elif st == "CTDA" and cur_ef is not None:
                    assert len(sd) == 32
                    op, _, comp, fn, _, p1, p2, runon, ref, unk = struct.unpack("<B3sfH2sIIIIi", sd)
                    assert op in (0x00, 0x01) and runon == 0 and ref == 0 and unk == -1
                    cur_ef["conds"].append((op, fn, p1, comp))
            assert q == len(rec)
            if rt == "SPEL":
                assert len(effects) == 10
                # First 5: Unarmored (16..80), all 3 WornHasKeyword == 0 with op=0x00 (AND)
                for ef, exp_mag in zip(effects[:5], UNARMORED_MAGS):
                    assert ef["mag"] == exp_mag and ef["area"] == 0 and ef["dur"] == 0
                    worn = [(op, p1, comp) for op, fn, p1, comp in ef["conds"] if fn == 682]
                    assert worn == [(0x00, kw, 0.0) for kw in ARMOR_KEYWORDS], f"Bad unarmored conds on {edid}: {worn}"
                # Next 5: Armored (8..40), 3 WornHasKeyword == 1 with OR-group (0x01, 0x01, 0x00)
                for ef, exp_mag in zip(effects[5:], ARMORED_MAGS):
                    assert ef["mag"] == exp_mag and ef["area"] == 0 and ef["dur"] == 0
                    worn = [(op, p1, comp) for op, fn, p1, comp in ef["conds"] if fn == 682]
                    expected_or = [
                        (0x01, KW_OBJECT_TYPE_ARMOR, 1.0),
                        (0x01, KW_ARMOR_TYPE_POWER, 1.0),
                        (0x00, KW_BALLISTIC_WEAVE, 1.0),
                    ]
                    assert worn == expected_or, f"Bad armored OR conds on {edid}: {worn}"
                seen_spels[rfid] = (edid, effects)
            elif rt == "PERK":
                assert "while unarmored, or half when armored." in desc_str
                assert perk_lvl in (0, 5, 10, 15, 20), f"Unexpected level {perk_lvl} on {edid}"
                seen_perks[rfid] = (edid, perk_lvl, desc_str)
        assert p == g_end
        pos = g_end
    assert pos == len(raw)
    assert set(seen_spels.keys()) == {SPEL_TOUGHNESS, SPEL_REFRACTOR}
    assert len(seen_perks) == 10

    print(f"Built {OUT_ESP} ({len(raw):,d} bytes, ESL 0x0200, {len(seen_spels)} SPEL + {len(seen_perks)} PERK)")
    for fid, (edid, efs) in seen_spels.items():
        un_s = "/".join(f"+{int(e['mag'])}" for e in efs[:5])
        ar_s = "/".join(f"+{int(e['mag'])}" for e in efs[5:])
        print(f"  SPEL 0x{fid:08X} {edid:16s} | Unarmored: {un_s} | Armored: {ar_s}")
    for fid, (edid, lvl, desc) in seen_perks.items():
        lvl_disp = 1 if lvl == 0 else lvl
        print(f"  PERK 0x{fid:08X} {edid:12s} | Lv {lvl_disp:2d} | {desc}")
    print("ALL BINARY ESP ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
