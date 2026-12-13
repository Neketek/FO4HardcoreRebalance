"""
Purpose: Rebuild and binary-verify NeketekHardcoreHealthRebalance_Core_GMST.esp (4 Health/Endurance GMSTs, ESL 0x0200).
Prereqs: None (self-contained).
Outputs: <mod_root>/NeketekHardcoreHealthRebalance_Core_GMST.esp
Usage:   python .agent/scripts/build_gmst_esp.py
"""
from pathlib import Path
import struct

MOD_DIR = Path(__file__).resolve().parents[2]
OUT_ESP = MOD_DIR / "NeketekHardcoreHealthRebalance_Core_GMST.esp"

def subrec(tag: str, payload: bytes) -> bytes:
    assert len(tag) == 4 and len(payload) <= 0xFFFF
    return tag.encode('ascii') + struct.pack('<H', len(payload)) + payload

def record(rtype: str, flags: int, formid: int, version: int, subs: list[bytes]) -> bytes:
    body = b''.join(subs)
    header = rtype.encode('ascii') + struct.pack('<IIIIHH', len(body), flags, formid, 0, version, 0)
    return header + body

def make_gmst(formid: int, edid: str, fval: float) -> bytes:
    subs = [
        subrec('EDID', edid.encode('ascii') + b'\x00'),
        subrec('DATA', struct.pack('<f', fval)),
    ]
    return record('GMST', 0x00000000, formid, 95, subs)

# Build GMST records
gmst_recs = [
    make_gmst(0x00023BB9, 'fNPCHealthLevelBonus', 0.0),
    make_gmst(0x000E6EAC, 'fAVDHealthStartEndMult', 10.0),
    make_gmst(0x000E6F16, 'fHealthEnduranceOffset', 0.0),
    make_gmst(0x01000800, 'fHealthEnduranceMult', 0.0),
]

gmst_body = b''.join(gmst_recs)
gmst_grup = b'GRUP' + struct.pack('<I4sIIHH', 24 + len(gmst_body), b'GMST', 0, 0, 0, 0) + gmst_body

# Build TES4 header (ESL-flagged: 0x00000200, HEDR version 0.95 for universal FO4 compatibility)
tes4_subs = [
    subrec('HEDR', struct.pack('<fII', 0.95, 5, 0x00000801)),
    subrec('CNAM', b'Neketek\x00'),
    subrec('SNAM', b'Health & Endurance GMSTs for Neketek Hardcore Health Rebalance (ESL-flagged, zero NPC edits).\x00'),
    subrec('MAST', b'Fallout4.esm\x00'),
    subrec('DATA', b'\x00' * 8),
]
tes4_rec = record('TES4', 0x00000200, 0x00000000, 131, tes4_subs)

esp_bytes = tes4_rec + gmst_grup
OUT_ESP.write_bytes(esp_bytes)
print(f"Wrote {len(esp_bytes)} bytes to {OUT_ESP}")

# Immediately parse back and verify byte-exact structure
raw = OUT_ESP.read_bytes()
assert raw[:4] == b'TES4'
t_sz, t_fl, t_fid, t_ts, t_ver, t_unk = struct.unpack_from('<IIIIHH', raw, 4)
assert t_fl == 0x200, f"Expected ESL flag 0x200, got {hex(t_fl)}"
assert t_ver == 131
p = 24
while p < 24 + t_sz:
    st = raw[p:p+4].decode('ascii')
    ssz = struct.unpack_from('<H', raw, p+4)[0]
    sd = raw[p+6:p+6+ssz]
    if st == 'HEDR':
        hv, nr, noid = struct.unpack('<fII', sd)
        print(f"  TES4.HEDR: ver={hv:.2f}, numRecords={nr}, nextObjectID=0x{noid:08X}")
    p += 6 + ssz

assert p == 24 + t_sz
assert raw[p:p+4] == b'GRUP'
g_sz, g_lbl, g_type, g_ts, g_v, g_u = struct.unpack_from('<I4sIIHH', raw, p+4)
assert g_lbl == b'GMST' and g_type == 0
assert p + g_sz == len(raw), f"GRUP end {p+g_sz} != file len {len(raw)}"
q = p + 24
count = 0
while q < len(raw):
    rt = raw[q:q+4].decode('ascii')
    rsz, rfl, rfid, rts, rver, runk = struct.unpack_from('<IIIIHH', raw, q+4)
    assert rt == 'GMST'
    rbody = raw[q+24:q+24+rsz]
    rp = 0
    edid, fval = None, None
    while rp < len(rbody):
        st = rbody[rp:rp+4].decode('ascii')
        ssz = struct.unpack_from('<H', rbody, rp+4)[0]
        sd = rbody[rp+6:rp+6+ssz]
        if st == 'EDID': edid = sd.rstrip(b'\x00').decode('ascii')
        elif st == 'DATA': fval = struct.unpack('<f', sd)[0]
        rp += 6 + ssz
    assert rp == len(rbody)
    print(f"    GMST 0x{rfid:08X}: {edid} = {fval}")
    q += 24 + rsz
    count += 1
assert q == len(raw) and count == 4
print("ALL BINARY ESP ASSERTIONS PASSED!")
