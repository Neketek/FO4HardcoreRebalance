"""
Purpose: Rebuild and binary-verify NeketekHardcoreHealthRebalance_Opt_Perk_Cannibal.esp (rebalances SPEL:0005B2E0 PerkCannibalHeal to R1 5/s x 10s = 50 HP, R2 5/s x 15s = 75 HP, R3 10/s x 15s = 150 HP; ESL 0x0200).
Prereqs: None (self-contained; exact Fallout4.esm FormIDs and SPIT bytes embedded).
Outputs: <mod_root>/NeketekHardcoreHealthRebalance_Opt_Perk_Cannibal.esp
Usage:   python .agent/scripts/build_cannibal_esp.py
"""
from pathlib import Path
import struct

MOD_DIR = Path(__file__).resolve().parents[2]
OUT_ESP = MOD_DIR / "NeketekHardcoreHealthRebalance_Opt_Perk_Cannibal.esp"

# Exact Fallout4.esm FormIDs (verified directly from Fallout4.esm)
SPEL_CANNIBAL_HEAL = 0x0005B2E0  # PerkCannibalHeal
MGEF_RESTORE_FOOD  = 0x00023735  # RestoreHealthFood
ETYP_EITHER_HAND   = 0x00013F44  # EitherHand
PERK_CANNIBAL_02   = 0x001D1A62  # Cannibal02
PERK_CANNIBAL_03   = 0x001D1A63  # Cannibal03

# Exact vanilla SPIT subrecord (36 bytes) from Fallout4.esm SPEL:0005B2E0
VANILLA_SPIT = bytes.fromhex(
    "000000000000000000000000000000000100000000000000000000000000000000000000"
)

def pack_sub(tag: str, data: bytes) -> bytes:
    assert len(tag) == 4 and len(data) <= 0xFFFF
    return tag.encode("latin1") + struct.pack("<H", len(data)) + data

def pack_rec(sig: str, flags: int, fid: int, ver: int, payload: bytes) -> bytes:
    return sig.encode("latin1") + struct.pack("<IIIIHH", len(payload), flags, fid, 0, ver, 0) + payload

def pack_efit(mag: float, area: int, dur: int) -> bytes:
    return struct.pack("<fII", mag, area, dur)

def pack_ctda_hasperk(perk_fid: int, want: float) -> bytes:
    # 32-byte FO4 CTDA: op(1)=0x00 (Equal, AND), pad(3), comp(f), func(H)=448 (HasPerk), pad(2), p1(I), p2(I), runOn(I)=0 (Subject), ref(I)=0, unk(i)=-1
    return struct.pack("<B3sfH2sIIIIi", 0x00, b"\x00\x00\x00", want, 448, b"\x00\x00", perk_fid, 0, 0, 0, -1)

# Build SPEL:0005B2E0 PerkCannibalHeal payload
#   Rank 1 (no R2, no R3):  5 HP/s x 10s =  50 HP
#   Rank 2 (has R2, no R3): 5 HP/s x 15s =  75 HP
#   Rank 3 (has R3):       10 HP/s x 15s = 150 HP
spel_subs = [
    pack_sub("EDID", b"PerkCannibalHeal\x00"),
    pack_sub("OBND", b"\x00" * 12),
    pack_sub("FULL", b"Cannibal\x00"),
    pack_sub("ETYP", struct.pack("<I", ETYP_EITHER_HAND)),
    pack_sub("DESC", b"\x00"),
    pack_sub("SPIT", VANILLA_SPIT),
    # Effect 1: Rank 1 -> 5 HP/s x 10s = 50 HP
    pack_sub("EFID", struct.pack("<I", MGEF_RESTORE_FOOD)),
    pack_sub("EFIT", pack_efit(5.0, 0, 10)),
    pack_sub("CTDA", pack_ctda_hasperk(PERK_CANNIBAL_02, 0.0)),
    pack_sub("CTDA", pack_ctda_hasperk(PERK_CANNIBAL_03, 0.0)),
    # Effect 2: Rank 2 -> 5 HP/s x 15s = 75 HP
    pack_sub("EFID", struct.pack("<I", MGEF_RESTORE_FOOD)),
    pack_sub("EFIT", pack_efit(5.0, 0, 15)),
    pack_sub("CTDA", pack_ctda_hasperk(PERK_CANNIBAL_02, 1.0)),
    pack_sub("CTDA", pack_ctda_hasperk(PERK_CANNIBAL_03, 0.0)),
    # Effect 3: Rank 3 -> 10 HP/s x 15s = 150 HP
    pack_sub("EFID", struct.pack("<I", MGEF_RESTORE_FOOD)),
    pack_sub("EFIT", pack_efit(10.0, 0, 15)),
    pack_sub("CTDA", pack_ctda_hasperk(PERK_CANNIBAL_03, 1.0)),
]

spel_rec = pack_rec("SPEL", 0x00000000, SPEL_CANNIBAL_HEAL, 131, b"".join(spel_subs))
grup_blob = b"GRUP" + struct.pack("<I4sIIHH", 24 + len(spel_rec), b"SPEL", 0, 0, 0, 0) + spel_rec

tes4_subs = [
    pack_sub("HEDR", struct.pack("<fII", 0.95, 2, 0x00000800)),
    pack_sub("CNAM", b"Neketek\x00"),
    pack_sub("SNAM", b"Neketek Hardcore Health Rebalance - Cannibal Perk Heal Rebalance (50 / 75 / 150 HP over 10s / 15s / 15s; ESL-flagged).\x00"),
    pack_sub("MAST", b"Fallout4.esm\x00"),
    pack_sub("DATA", struct.pack("<Q", 0)),
    pack_sub("INTV", struct.pack("<I", 1)),
]
tes4_rec = pack_rec("TES4", 0x00000200, 0x00000000, 131, b"".join(tes4_subs))

OUT_ESP.write_bytes(tes4_rec + grup_blob)

# Binary self-verification
raw = OUT_ESP.read_bytes()
assert raw[:4] == b"TES4"
t_sz, t_fl, t_fid = struct.unpack_from("<III", raw, 4)
assert t_fl == 0x00000200, f"Expected ESL flag 0x0200, got 0x{t_fl:X}"
pos = 24 + t_sz
assert raw[pos:pos+4] == b"GRUP" and raw[pos+8:pos+12] == b"SPEL"
g_sz = struct.unpack_from("<I", raw, pos+4)[0]
assert pos + g_sz == len(raw)

p = pos + 24
assert raw[p:p+4] == b"SPEL"
rsz, rfl, rfid = struct.unpack_from("<III", raw, p+4)
assert rfid == SPEL_CANNIBAL_HEAL
rec = raw[p+24:p+24+rsz]
assert p + 24 + rsz == len(raw)

q = 0
effects = []
cur_ef = None
while q < len(rec):
    st = rec[q:q+4].decode("latin1")
    sl = struct.unpack_from("<H", rec, q+4)[0]; q += 6
    sd = rec[q:q+sl]; q += sl
    if st == "FULL":
        assert sd == b"Cannibal\x00"
    elif st == "EFID":
        cur_ef = {"efid": struct.unpack("<I", sd)[0], "conds": []}
        effects.append(cur_ef)
    elif st == "EFIT":
        mag, area, dur = struct.unpack("<fII", sd)
        cur_ef["mag"], cur_ef["area"], cur_ef["dur"] = mag, area, dur
    elif st == "CTDA":
        assert len(sd) == 32
        op, _, comp, fn, _, p1, p2, runon, ref, unk = struct.unpack("<B3sfH2sIIIIi", sd)
        assert fn == 448 and op == 0 and runon == 0
        cur_ef["conds"].append((f"0x{p1:08X}", comp))
assert q == len(rec)
assert len(effects) == 3

print(f"Built {OUT_ESP} ({len(raw)} bytes, ESL 0x0200)")
for i, ef in enumerate(effects, 1):
    tot = ef["mag"] * ef["dur"]
    print(f"  Rank {i}: EFID=0x{ef['efid']:08X} mag={ef['mag']:g}/s dur={ef['dur']}s (total {tot:g} HP) conds={ef['conds']}")
print("ALL BINARY ESP ASSERTIONS PASSED!")
