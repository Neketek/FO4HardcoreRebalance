"""
Purpose: Rebuild and binary-verify NeketekHardcoreWeaponRebalance_Opt_Vehicles.esp (75 MSTT vehicles: 48 Cars 1000 HP, 27 Vans/Trucks 1800 HP, DAMC 30% Phys / 25% Energy resist, ASCII FULL names, ESL 0x0200).
Prereqs: .agent/scripts/.cache/vanilla_vehicles.pkl (run extract_vanilla_vehicles.py first).
Outputs: <mod_root>/NeketekHardcoreWeaponRebalance_Opt_Vehicles.esp
Usage:   python .agent/scripts/build_vehicles_esp.py
"""
from pathlib import Path
import pickle, struct

SCRIPT_DIR = Path(__file__).resolve().parent
MOD_DIR    = SCRIPT_DIR.parents[1]
CACHE_PATH = SCRIPT_DIR / ".cache" / "vanilla_vehicles.pkl"
OUT_ESP    = MOD_DIR / "NeketekHardcoreWeaponRebalance_Opt_Vehicles.esp"

DT_PHYSICAL = 0x00060A87
DT_ENERGY   = 0x00060A81

PHYS_RES = 30
ENER_RES = 25

CAR_HP   = 1000
TRUCK_HP = 1800

def pack_sub(tag: str, data: bytes) -> bytes:
    if len(data) <= 0xFFFF:
        return tag.encode("latin1") + struct.pack("<H", len(data)) + data
    return (b"XXXX" + struct.pack("<HI", 4, len(data))
            + tag.encode("latin1") + struct.pack("<H", 0) + data)

def pack_rec(sig: str, flags: int, fid: int, ver: int, payload: bytes) -> bytes:
    return sig.encode("latin1") + struct.pack("<IIIIHH", len(payload), flags, fid, 0, ver, 0) + payload

assert CACHE_PATH.exists(), f"Missing cache {CACHE_PATH}. Run extract_vanilla_vehicles.py first."
with open(CACHE_PATH, "rb") as f:
    van = pickle.load(f)

vehicles = [
    m for m in van
    if m["esm"] == "Fallout4.esm"
    and any(m["edid"].lower().startswith(p) for p in ("car", "truck", "pickuptruck", "vaulttecvan"))
]
vehicles.sort(key=lambda x: x["fid"])

damc_bytes = struct.pack("<IIII", DT_PHYSICAL, PHYS_RES, DT_ENERGY, ENER_RES)

rec_blobs = []
car_cnt = 0
truck_cnt = 0
full_samples = set()

for m in vehicles:
    el = m["edid"].lower()
    if el.startswith("car"):
        new_hp = CAR_HP
        full_bytes = b"Car\x00"
        car_cnt += 1
    elif el.startswith("vaulttecvan"):
        new_hp = TRUCK_HP
        full_bytes = b"Van\x00"
        truck_cnt += 1
    else:
        new_hp = TRUCK_HP
        full_bytes = b"Truck\x00"
        truck_cnt += 1

    payload = bytearray()
    inserted_damc = False
    for tag, val in m["subs"]:
        if tag == "FULL":
            full_samples.add(full_bytes)
            payload += pack_sub(tag, full_bytes)
        elif tag == "DEST":
            assert len(val) >= 8, f"Unexpected DEST len {len(val)} on {m['edid']}"
            new_dest = struct.pack("<i", new_hp) + val[4:]
            payload += pack_sub("DEST", new_dest)
            payload += pack_sub("DAMC", damc_bytes)
            inserted_damc = True
        elif tag == "DAMC":
            continue
        else:
            payload += pack_sub(tag, val)
    assert inserted_damc, f"No DEST found on {m['edid']}"
    rec_blobs.append(pack_rec("MSTT", m["flags"], m["fid"], m["ver"], bytes(payload)))

grup_body = b"".join(rec_blobs)
grup_hdr = b"GRUP" + struct.pack("<I", 24 + len(grup_body)) + b"MSTT" + struct.pack("<III", 0, 0, 0)
grup_blob = grup_hdr + grup_body

num_records = len(rec_blobs) + 1
tes4_payload = bytearray()
tes4_payload += pack_sub("HEDR", struct.pack("<fII", 0.95, num_records, 0x00000800))
tes4_payload += pack_sub("CNAM", b"Neketek\x00")
tes4_payload += pack_sub("SNAM", b"Neketek Hardcore Weapon Rebalance - Vehicle Health & Resistance (1000 HP Cars, 1800 HP Vans/Trucks, 30% Physical / 25% Energy Resistance).\x00")
tes4_payload += pack_sub("MAST", b"Fallout4.esm\x00")
tes4_payload += pack_sub("DATA", struct.pack("<Q", 0))
tes4_payload += pack_sub("INTV", struct.pack("<I", 1))
tes4_blob = pack_rec("TES4", 0x00000200, 0, 131, bytes(tes4_payload))

OUT_ESP.write_bytes(tes4_blob + grup_blob)
print(f"Built {OUT_ESP} ({OUT_ESP.stat().st_size:,} bytes | Cars: {car_cnt} | Vans/Trucks: {truck_cnt} | Total: {len(rec_blobs)} MSTTs)")

b = OUT_ESP.read_bytes()
assert b[:4] == b"TES4"
t_sz, t_fl, t_fid = struct.unpack_from("<III", b, 4)
assert t_fl == 0x00000200
pos = 24 + t_sz
assert b[pos:pos+4] == b"GRUP" and b[pos+8:pos+12] == b"MSTT"
g_sz = struct.unpack_from("<I", b, pos+4)[0]
assert pos + g_sz == len(b)

p = pos + 24
verified = 0
while p < len(b):
    assert b[p:p+4] == b"MSTT"
    rsz, rfl, rfid = struct.unpack_from("<III", b, p+4)
    rec = b[p+24:p+24+rsz]
    q = 0; seen_dest = False; seen_damc = False; edid = ""
    while q < len(rec):
        ss = rec[q:q+4].decode("latin1")
        sl = struct.unpack_from("<H", rec, q+4)[0]; q += 6
        val = rec[q:q+sl]; q += sl
        if ss == "EDID": edid = val.rstrip(b"\x00").decode()
        elif ss == "FULL": assert val in (b"Car\x00", b"Truck\x00", b"Van\x00")
        elif ss == "DEST":
            hp = struct.unpack_from("<i", val, 0)[0]
            assert hp in (CAR_HP, TRUCK_HP)
            seen_dest = True
        elif ss == "DAMC":
            assert struct.unpack("<IIII", val) == (DT_PHYSICAL, PHYS_RES, DT_ENERGY, ENER_RES)
            seen_damc = True
    assert q == len(rec) and seen_dest and seen_damc
    verified += 1
    p += 24 + rsz

assert verified == 75
print(f"BINARY VERIFICATION PASSED 100%! ({verified} MSTT records verified)")
