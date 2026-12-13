"""
Purpose: Rebuild and binary-verify NeketekHardcoreWeaponRebalance_Core_Perks_NPCMelee.esp (4 hidden non-playable NPC melee perks for Humans, Feral Ghouls, Synths, and Super Mutants; ESL 0x0200, zero scripts).
Prereqs: None (self-contained; distributed via RobCo Patcher NHWR_NPCMeleePerks.ini).
Outputs: <mod_root>/NeketekHardcoreWeaponRebalance_Core_Perks_NPCMelee.esp
Usage:   python .agent/scripts/build_npc_melee_perks_esp.py
"""
from pathlib import Path
import struct

MOD_DIR = Path(__file__).resolve().parents[2]
OUT_ESP = MOD_DIR / "NeketekHardcoreWeaponRebalance_Core_Perks_NPCMelee.esp"

# Vanilla Fallout4.esm WeaponType keywords (covers all vanilla, DLC & modded melee/unarmed)
KW_UNARMED = 0x0005240E  # WeaponTypeUnarmed (also present on UnarmedFeralGhoul, UnarmedSuperMutant, SynthMelee)
KW_MELEE1H = 0x0004A0A4  # WeaponTypeMelee1H
KW_MELEE2H = 0x0004A0A5  # WeaponTypeMelee2H

def pack_sub(tag: str, data: bytes) -> bytes:
    assert len(tag) == 4 and len(data) <= 0xFFFF
    return tag.encode("latin1") + struct.pack("<H", len(data)) + data

def pack_rec(sig: str, flags: int, fid: int, ver: int, subs: list[bytes]) -> bytes:
    body = b"".join(subs)
    return sig.encode("latin1") + struct.pack("<IIIIHH", len(body), flags, fid, 0, ver, 0) + body

def ctda_has_kw(kw: int, is_or: bool = False) -> bytes:
    # 32-byte FO4 CTDA: op=0x01 (Equal|OR) or 0x00 (Equal), comp=1.0, func=560 (HasKeyword)
    op = 0x01 if is_or else 0x00
    return pack_sub("CTDA", struct.pack("<B3xfHHIIIIi", op, 1.0, 560, 0, kw, 0, 0, 0, -1))

KW_MELEE_ONLY = [
    ctda_has_kw(KW_MELEE1H, is_or=True),
    ctda_has_kw(KW_MELEE2H, is_or=False),
]

KW_MELEE_AND_UNARMED = [
    ctda_has_kw(KW_UNARMED, is_or=True),
    ctda_has_kw(KW_MELEE1H, is_or=True),
    ctda_has_kw(KW_MELEE2H, is_or=False),
]

def ep_float(ep: int, val: float, kw_conds: list[bytes]) -> list[bytes]:
    # Entry Point type=2, fn=3 (Multiply Value), tabs=3 (Attacker=0, Weapon=1, Target=2)
    return [
        pack_sub("PRKE", struct.pack("<BBB", 2, 0, 0)),
        pack_sub("DATA", struct.pack("<BBB", ep, 3, 3)),
        pack_sub("PRKC", struct.pack("<B", 1)),  # Weapon tab
        *kw_conds,
        pack_sub("EPFT", struct.pack("<B", 1)),
        pack_sub("EPFD", struct.pack("<f", val)),
        pack_sub("PRKF", b""),
    ]

# (FormID, EDID, FULL, DESC, DmgMult [1H/2H melee only], TargetDRMult [1H/2H melee + unarmed])
# Unarmed base damage is controlled directly in NHWR_CreatureRobotMelee.ini; perks only grant AP to unarmed.
# Note: top byte 0x01 because Fallout4.esm is master index 0x00 (ESL local IDs 00000800..00000803)
SPECS = [
    (0x01000800, "NHWR_NPCMelee_Human", "NPC Melee Training (Human)",
     "Hidden NPC melee bonus: +85% melee weapon damage; melee & unarmed ignore 20% armor.", 1.85, 0.80),
    (0x01000801, "NHWR_NPCMelee_Ghoul", "NPC Melee Ferocity (Ghoul)",
     "Hidden NPC melee bonus: +90% melee weapon damage; melee & unarmed ignore 15% armor.", 1.90, 0.85),
    (0x01000802, "NHWR_NPCMelee_Synth", "NPC Melee Precision (Synth)",
     "Hidden NPC melee bonus: +100% melee weapon damage; melee & unarmed ignore 25% armor.", 2.00, 0.75),
    (0x01000803, "NHWR_NPCMelee_SuperMutant", "NPC Melee Might (Super Mutant)",
     "Hidden NPC melee bonus: +150% melee weapon damage; melee & unarmed ignore 30% armor.", 2.50, 0.70),
]

rec_blobs = []
for fid, edid, full, desc, dmg_mult, dr_mult in SPECS:
    subs = [
        pack_sub("EDID", edid.encode("ascii") + b"\x00"),
        pack_sub("FULL", full.encode("ascii") + b"\x00"),
        pack_sub("DESC", desc.encode("ascii") + b"\x00"),
        # PERK DATA (5 bytes): isTrait=0, level=0, numRanks=1, playable=0, hidden=1
        pack_sub("DATA", struct.pack("<BBBBB", 0, 0, 1, 0, 1)),
        *ep_float(35, dmg_mult, KW_MELEE_ONLY),         # EP 35 = Mod Attack Damage (1H/2H melee weapons only)
        *ep_float(37, dr_mult,  KW_MELEE_AND_UNARMED),  # EP 37 = Mod Target DR / AP (1H/2H melee + unarmed)
    ]
    rec_blobs.append(pack_rec("PERK", 0x00000000, fid, 131, subs))

grup_body = b"".join(rec_blobs)
grup_blob = b"GRUP" + struct.pack("<I4sIIHH", 24 + len(grup_body), b"PERK", 0, 0, 0, 0) + grup_body

tes4_subs = [
    pack_sub("HEDR", struct.pack("<fII", 0.95, 1 + len(rec_blobs), 0x00000804)),
    pack_sub("CNAM", b"Neketek\x00"),
    pack_sub("SNAM", b"Neketek Hardcore Weapon Rebalance - Hidden NPC Melee Damage & Armor Penetration Perks (ESL-flagged, zero scripts).\x00"),
    pack_sub("MAST", b"Fallout4.esm\x00"),
    pack_sub("DATA", struct.pack("<Q", 0)),
    pack_sub("INTV", struct.pack("<I", 1)),
]
tes4_blob = pack_rec("TES4", 0x00000200, 0x00000000, 131, tes4_subs)

OUT_ESP.write_bytes(tes4_blob + grup_blob)

# Binary self-verification
raw = OUT_ESP.read_bytes()
assert raw[:4] == b"TES4"
t_sz, t_fl, _ = struct.unpack_from("<III", raw, 4)
assert t_fl == 0x00000200, f"Expected ESL 0x0200, got 0x{t_fl:X}"
pos = 24 + t_sz
assert raw[pos:pos+4] == b"GRUP" and raw[pos+8:pos+12] == b"PERK"
g_sz = struct.unpack_from("<I", raw, pos+4)[0]
assert pos + g_sz == len(raw)

p = pos + 24
verified = []
while p < len(raw):
    assert raw[p:p+4] == b"PERK"
    rsz, rfl, rfid = struct.unpack_from("<III", raw, p+4)
    rec = raw[p+24:p+24+rsz]
    q = 0; ed = ""; eps = []; cur_ep = None; in_ef = False
    while q < len(rec):
        st = rec[q:q+4].decode("latin1")
        sl = struct.unpack_from("<H", rec, q+4)[0]; q += 6
        sd = rec[q:q+sl]; q += sl
        if st == "EDID": ed = sd.rstrip(b"\0").decode("ascii")
        elif st == "PRKE":
            assert not in_ef; in_ef = True
            cur_ep = {"ep": None, "kws": [], "val": None}
            eps.append(cur_ep)
        elif st == "DATA" and in_ef and sl == 3:
            cur_ep["ep"] = sd[0]
        elif st == "CTDA" and in_ef:
            cur_ep["kws"].append(struct.unpack_from("<I", sd, 12)[0])
        elif st == "PRKF": assert in_ef; in_ef = False
        elif st == "EPFD": cur_ep["val"] = round(struct.unpack("<f", sd)[0], 2)
    assert q == len(rec) and not in_ef and len(eps) == 2
    assert eps[0]["ep"] == 35 and eps[0]["kws"] == [KW_MELEE1H, KW_MELEE2H]
    assert eps[1]["ep"] == 37 and eps[1]["kws"] == [KW_UNARMED, KW_MELEE1H, KW_MELEE2H]
    verified.append((f"0x{rfid:08X}", ed, [eps[0]["val"], eps[1]["val"]]))
    p += 24 + rsz

assert len(verified) == 4
print(f"Built {OUT_ESP} ({len(raw)} bytes, ESL 0x0200, {len(verified)} PERKs)")
for v in verified:
    print(" ", v)
print("ALL BINARY ESP ASSERTIONS PASSED!")
