"""
Purpose: Rebuild and binary-verify NeketekHardcoreWeaponRebalance_Opt_GMST_Experience.esp (optional XP GMSTs: fXPModBase=2.0, fXPModMult=0.05 [5% per INT], ESL 0x0200).
Prereqs: None (self-contained; exact Fallout4.esm FormIDs embedded).
Outputs: <mod_root>/NeketekHardcoreWeaponRebalance_Opt_GMST_Experience.esp
Usage:   python .agent/scripts/build_experience_gmst_esp.py
"""
from pathlib import Path
import struct

MOD_DIR = Path(__file__).resolve().parents[2]
OUT_ESP = MOD_DIR / "NeketekHardcoreWeaponRebalance_Opt_GMST_Experience.esp"

def pack_sub(tag: str, data: bytes) -> bytes:
    return tag.encode("latin1") + struct.pack("<H", len(data)) + data

def pack_rec(sig: str, flags: int, fid: int, ver: int, payload: bytes) -> bytes:
    return sig.encode("latin1") + struct.pack("<IIIIHH", len(payload), flags, fid, 0, ver, 0) + payload

# Exact Fallout4.esm GMST FormIDs (verified directly from Fallout4.esm)
GMSTS = [
    (0x000AA777, "fXPModBase", 2.0),   # Vanilla 1.0  -> 2.0  (2x base XP multiplier)
    (0x000AA776, "fXPModMult", 0.05),  # Vanilla 0.03 -> 0.05 (5% XP bonus per Intelligence)
]

rec_blobs = []
for fid, edid, val in GMSTS:
    payload = pack_sub("EDID", edid.encode("ascii") + b"\x00") + pack_sub("DATA", struct.pack("<f", val))
    rec_blobs.append(pack_rec("GMST", 0, fid, 131, payload))

grup_body = b"".join(rec_blobs)
grup_blob = b"GRUP" + struct.pack("<I", 24 + len(grup_body)) + b"GMST" + struct.pack("<III", 0, 0, 0) + grup_body

num_records = len(rec_blobs) + 1
tes4_payload = bytearray()
tes4_payload += pack_sub("HEDR", struct.pack("<fII", 0.95, num_records, 0x00000800))
tes4_payload += pack_sub("CNAM", b"Neketek\x00")
tes4_payload += pack_sub("SNAM", b"Neketek Hardcore Weapon Rebalance - Experience Game Settings (fXPModBase = 2.0, fXPModMult = 0.05).\x00")
tes4_payload += pack_sub("MAST", b"Fallout4.esm\x00")
tes4_payload += pack_sub("DATA", struct.pack("<Q", 0))
tes4_payload += pack_sub("INTV", struct.pack("<I", 1))
tes4_blob = pack_rec("TES4", 0x00000200, 0, 131, bytes(tes4_payload))

OUT_ESP.write_bytes(tes4_blob + grup_blob)

b = OUT_ESP.read_bytes()
assert b[:4] == b"TES4"
t_sz, t_fl, t_fid = struct.unpack_from("<III", b, 4)
assert t_fl == 0x00000200
pos = 24 + t_sz
assert b[pos:pos+4] == b"GRUP" and b[pos+8:pos+12] == b"GMST"
g_sz = struct.unpack_from("<I", b, pos+4)[0]
assert pos + g_sz == len(b)

p = pos + 24
verified = []
while p < len(b):
    assert b[p:p+4] == b"GMST"
    rsz, rfl, rfid = struct.unpack_from("<III", b, p+4)
    rec = b[p+24:p+24+rsz]
    q = 0; ed = ""; val = None
    while q < len(rec):
        ss = rec[q:q+4].decode("latin1")
        sl = struct.unpack_from("<H", rec, q+4)[0]; q += 6
        d = rec[q:q+sl]; q += sl
        if ss == "EDID": ed = d.rstrip(b"\0").decode("ascii")
        elif ss == "DATA": val = struct.unpack("<f", d)[0]
    assert q == len(rec)
    verified.append((f"0x{rfid:08X}", ed, round(val, 4)))
    p += 24 + rsz

assert len(verified) == len(GMSTS)
print(f"Built {OUT_ESP} ({len(b)} bytes, ESL 0x0200, {len(verified)} GMSTs)")
for v in verified:
    print(" ", v)
