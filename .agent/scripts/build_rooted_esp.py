"""
Purpose: Rebuild and binary-verify NeketekHardcoreWeaponRebalance_Opt_Perk_Rooted.esp (description-only fix on Rooted01 & Rooted02 to accurately mention both Damage and Energy Resistance, preserving all vanilla effects byte-for-byte; ESL 0x0200, zero scripts).
Prereqs: None (self-contained; exact Fallout4.esm subrecord bytes embedded).
Outputs: <mod_root>/NeketekHardcoreWeaponRebalance_Opt_Perk_Rooted.esp
Usage:   python .agent/scripts/build_rooted_esp.py
"""
from pathlib import Path
import struct

MOD_DIR = Path(__file__).resolve().parents[2]
OUT_ESP = MOD_DIR / "NeketekHardcoreWeaponRebalance_Opt_Perk_Rooted.esp"

# Exact vanilla Fallout4.esm Rooted01 & Rooted02 subrecords (only FULL and DESC replaced with ASCII)
ROOTED_RECS = [
    (
        0x001D247F,
        [
            ("EDID", b"Rooted01\x00"),
            ("FULL", b"Rooted\x00"),
            ("DESC", b"You're part tree! While standing still, you gain +25 Damage and Energy Resistance and your melee and unarmed attacks deal 25% more damage.\x00"),
            ("CTDA", bytes.fromhex("607273410000104115010000c2020000000000000000000000000000ffffffff")),
            ("DATA", bytes.fromhex("0000030100")),
            ("SNAM", bytes.fromhex("3d622100")),
            ("NNAM", bytes.fromhex("80241d00")),
            ("PRKE", bytes.fromhex("010000")),
            ("DATA", bytes.fromhex("81241d00")),
            ("PRKF", b""),
            ("PRKE", bytes.fromhex("020000")),
            ("DATA", bytes.fromhex("230303")),
            ("PRKC", bytes.fromhex("00")),
            ("CTDA", bytes.fromhex("009b1b0000000000c001000080241d00000000000000000000000000ffffffff")),
            ("CTDA", bytes.fromhex("009b1b00000000001900000000000000000000000000000000000000ffffffff")),
            ("PRKC", bytes.fromhex("01")),
            ("CTDA", bytes.fromhex("019b1b000000803f300200000e240500000000000000000000000000ffffffff")),
            ("CTDA", bytes.fromhex("019b1b000000803f30020000a4a00400000000000000000000000000ffffffff")),
            ("CTDA", bytes.fromhex("019b1b000000803f30020000a5a00400000000000000000000000000ffffffff")),
            ("EPFT", bytes.fromhex("01")),
            ("EPFB", bytes.fromhex("0000")),
            ("EPFD", bytes.fromhex("0000a03f")),
            ("PRKF", b""),
        ],
    ),
    (
        0x001D2480,
        [
            ("EDID", b"Rooted02\x00"),
            ("FULL", b"Rooted\x00"),
            ("DESC", b"While standing still, you now gain +50 Damage and Energy Resistance and your melee and unarmed attacks deal 50% more damage.\x00"),
            ("CTDA", bytes.fromhex("607273410000104115010000c2020000000000000000000000000000ffffffff")),
            ("DATA", bytes.fromhex("0016030100")),
            ("SNAM", bytes.fromhex("3d622100")),
            ("NNAM", bytes.fromhex("82241d00")),
            ("PRKE", bytes.fromhex("020000")),
            ("DATA", bytes.fromhex("230303")),
            ("PRKC", bytes.fromhex("00")),
            ("CTDA", bytes.fromhex("009b1b00000000001900000000000000000000000000000000000000ffffffff")),
            ("PRKC", bytes.fromhex("01")),
            ("CTDA", bytes.fromhex("019b1b000000803f300200000e240500000000000000000000000000ffffffff")),
            ("CTDA", bytes.fromhex("019b1b000000803f30020000a4a00400000000000000000000000000ffffffff")),
            ("CTDA", bytes.fromhex("019b1b000000803f30020000a5a00400000000000000000000000000ffffffff")),
            ("EPFT", bytes.fromhex("01")),
            ("EPFB", bytes.fromhex("0000")),
            ("EPFD", bytes.fromhex("0000c03f")),
            ("PRKF", b""),
        ],
    ),
]


def pack_sub(tag: str, data: bytes) -> bytes:
    return tag.encode("latin1") + struct.pack("<H", len(data)) + data


def pack_rec(sig: str, flags: int, fid: int, ver: int, payload: bytes) -> bytes:
    return sig.encode("latin1") + struct.pack("<IIIIHH", len(payload), flags, fid, 0, ver, 0) + payload


def main() -> None:
    rec_blobs = [
        pack_rec("PERK", 0x00000000, fid, 131, b"".join(pack_sub(st, sd) for st, sd in subs))
        for fid, subs in ROOTED_RECS
    ]
    perk_body = b"".join(rec_blobs)
    perk_grup = b"GRUP" + struct.pack("<I4sIIHH", 24 + len(perk_body), b"PERK", 0, 0, 0, 0) + perk_body

    tes4_subs = [
        pack_sub("HEDR", struct.pack("<fII", 0.95, 1 + len(rec_blobs), 0x00000800)),
        pack_sub("CNAM", b"Neketek\x00"),
        pack_sub("SNAM", b"Neketek Hardcore Weapon Rebalance - Optional Rooted description fix (mentions both DR and ER; ESL-flagged, zero scripts).\x00"),
        pack_sub("MAST", b"Fallout4.esm\x00"),
        pack_sub("DATA", struct.pack("<Q", 0)),
        pack_sub("INTV", struct.pack("<I", 1)),
    ]
    tes4_rec = pack_rec("TES4", 0x00000200, 0x00000000, 131, b"".join(tes4_subs))

    OUT_ESP.write_bytes(tes4_rec + perk_grup)

    # Binary self-verification
    raw = OUT_ESP.read_bytes()
    assert raw[:4] == b"TES4"
    t_sz, t_fl, _ = struct.unpack_from("<III", raw, 4)
    assert t_fl == 0x00000200
    pos = 24 + t_sz
    assert raw[pos:pos+4] == b"GRUP" and raw[pos+8:pos+12] == b"PERK"
    g_sz = struct.unpack_from("<I", raw, pos+4)[0]
    assert pos + g_sz == len(raw)

    p = pos + 24
    seen = []
    while p < len(raw):
        assert raw[p:p+4] == b"PERK"
        rsz, rfl, rfid = struct.unpack_from("<III", raw, p+4)
        rec = raw[p+24:p+24+rsz]
        p += 24 + rsz
        q = 0; ed = ""; desc = ""; in_ef = False
        while q < len(rec):
            st = rec[q:q+4].decode("ascii")
            sl = struct.unpack_from("<H", rec, q+4)[0]; q += 6
            sd = rec[q:q+sl]; q += sl
            if st == "EDID": ed = sd.rstrip(b"\x00").decode("ascii")
            elif st == "DESC": desc = sd.rstrip(b"\x00").decode("ascii")
            elif st == "PRKE": assert not in_ef; in_ef = True
            elif st == "PRKF": assert in_ef; in_ef = False
        assert q == len(rec) and not in_ef and "Damage and Energy Resistance" in desc
        seen.append((f"0x{rfid:08X}", ed, desc))

    assert len(seen) == 2
    print(f"Built {OUT_ESP} ({len(raw):,d} bytes, ESL 0x0200, {len(seen)} PERKs)")
    for fid, ed, desc in seen:
        print(f"  {fid} {ed:10s} | {desc}")
    print("ALL BINARY ESP ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
