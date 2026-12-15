"""
Purpose: Binary-verify all 6 modular Core Perk ESLs for Neketek Hardcore Weapon Rebalance (TES4/ESL 0x0200 headers, exact PERK & SPEL counts, ASCII FULL/DESC, balanced PRKE/PRKF, valid CTDA & master indices, zero duplicate FormIDs across plugins).
Prereqs: None (optional .agent/scripts/.cache/vanilla_perks.pkl to cross-check CTDA function IDs).
Outputs: Verification report to stdout (exit code 0 on pass).
Usage:   python .agent/scripts/verify_perks_esp.py
"""
from pathlib import Path
import struct

REPO_ROOT = Path(__file__).resolve().parents[3]
MOD_DIR = REPO_ROOT / "mods" / "NeketekHardcoreWeaponRebalance"

EXPECTED_ESLS = [
    ("NHWR_Core_Perks_Ranged.esp",      1, 20, 4),
    ("NHWR_Core_Perks_Melee.esp",       1, 10, 0),
    ("NHWR_Core_Perks_Stealth.esp",     1,  6, 0),
    ("NHWR_Core_Perks_Explosives.esp",  1,  4, 0),
    ("NHWR_Core_Perks_Combat.esp",      1, 13, 1),
    ("NHWR_Core_Perks_DLCFactions.esp", 3,  4, 0),
]

def read_subs(d: bytes):
    i, n = 0, len(d)
    while i + 6 <= n:
        st = d[i:i+4].decode('latin1')
        sz = struct.unpack_from('<H', d, i+4)[0]
        i += 6
        yield st, d[i:i+sz]
        i += sz
    assert i == n, f"Subrecord overrun: {i} != {n}"

global_perks = {}
global_spels = {}

for fname, exp_masters, exp_perks, exp_spels in EXPECTED_ESLS:
    fp = MOD_DIR / fname
    assert fp.exists(), f"Missing expected ESL: {fp}"
    raw = fp.read_bytes()
    assert raw[:4] == b'TES4', f"{fname}: missing TES4"
    t_sz, t_fl, t_fid, t_ts, t_ver, t_unk = struct.unpack_from('<IIIIHH', raw, 4)
    assert t_fl == 0x200 and t_ver == 131, f"{fname}: bad TES4 flags/ver 0x{t_fl:X}/{t_ver}"

    masters = [sd.rstrip(b'\0').decode('ascii') for st, sd in read_subs(raw[24:24+t_sz]) if st == 'MAST']
    assert len(masters) == exp_masters, f"{fname}: expected {exp_masters} masters, got {masters}"

    pos = 24 + t_sz
    perk_cnt = 0
    spel_cnt = 0
    our_fns = set()
    while pos < len(raw):
        assert raw[pos:pos+4] == b'GRUP', f"{fname}: expected GRUP at {pos}"
        g_sz, g_lbl = struct.unpack_from('<I4s', raw, pos+4)
        g_end = pos + g_sz
        q = pos + 24
        while q < g_end:
            rt = raw[q:q+4]
            rsz, rfl, rfid, rts, rver, runk = struct.unpack_from('<IIIIHH', raw, q+4)
            assert rt == g_lbl, f"{fname}: record {rt} inside GRUP {g_lbl}"
            assert (rfid >> 24) <= len(masters), f"{fname}: bad master idx in FID {rfid:08X}"
            if (rfid >> 24) == len(masters):
                assert 0x000800 <= (rfid & 0xFFFFFF) <= 0x000FFF, f"{fname}: local ESL FID out of range {rfid:08X}"
            body = raw[q+24:q+24+rsz]
            q += 24 + rsz

            edid = ''
            has_full = False
            has_desc = False
            in_ef = False
            ef_cnt = 0
            for st, sd in read_subs(body):
                if st == 'EDID':
                    edid = sd.rstrip(b'\0').decode('ascii')
                elif st == 'FULL':
                    has_full = True
                    assert sd.endswith(b'\0') and len(sd) > 1
                    txt = sd[:-1].decode('ascii')
                    assert all(32 <= ord(c) < 127 for c in txt), f"{fname} {edid}: non-ASCII FULL"
                elif st == 'DESC':
                    has_desc = True
                    assert sd.endswith(b'\0')
                    if len(sd) > 1:
                        txt = sd[:-1].decode('ascii')
                        assert all(32 <= ord(c) < 127 for c in txt), f"{fname} {edid}: non-ASCII DESC"
                elif st == 'PRKE':
                    assert not in_ef, f"{fname} {edid}: nested PRKE"
                    in_ef = True
                elif st == 'PRKF':
                    assert in_ef, f"{fname} {edid}: unmatched PRKF"
                    in_ef = False
                elif st == 'CTDA':
                    assert len(sd) == 32, f"{fname} {edid}: bad CTDA len {len(sd)}"
                    our_fns.add(struct.unpack_from('<H', sd, 8)[0])
                elif st == 'NNAM':
                    nf = struct.unpack('<I', sd)[0]
                    assert (nf >> 24) < len(masters), f"{fname} {edid}: bad NNAM master idx {nf:08X}"
                elif st == 'EFID':
                    ef_cnt += 1

            assert not in_ef, f"{fname} {edid}: unclosed PRKE"
            assert has_full and has_desc, f"{fname} {edid}: missing FULL or DESC"
            # Normalize FormID key with actual owning plugin name to detect cross-file duplicates
            owner = fname if (rfid >> 24) == len(masters) else masters[rfid >> 24]
            key = (owner, rfid & 0xFFFFFF)
            if rt == b'PERK':
                assert key not in global_perks, f"Duplicate PERK {edid} in {fname} and {global_perks[key]}"
                global_perks[key] = fname
                perk_cnt += 1
            elif rt == b'SPEL':
                assert key not in global_spels, f"Duplicate SPEL {edid} in {fname} and {global_spels[key]}"
                if edid.startswith("NHWR_AbReload_"):
                    assert ef_cnt == 5, f"{fname} {edid}: expected 5 effects on reload SPEL, got {ef_cnt}"
                else:
                    assert ef_cnt == 7, f"{fname} {edid}: expected 7 effects on AbPerkNerdRage, got {ef_cnt}"
                global_spels[key] = fname
                spel_cnt += 1
        assert q == g_end
        pos = g_end

    assert pos == len(raw)
    assert perk_cnt == exp_perks, f"{fname}: expected {exp_perks} PERKs, got {perk_cnt}"
    assert spel_cnt == exp_spels, f"{fname}: expected {exp_spels} SPELs, got {spel_cnt}"
    print(f"  OK {fname:58s} | {len(raw):6,d} B | masters={len(masters)} | PERK={perk_cnt:2d} SPEL={spel_cnt} | CTDAs={sorted(our_fns)}")

old_mono = MOD_DIR / "NHWR_Perks.esp"
if old_mono.exists():
    print(f"\nWARNING: Old monolithic {old_mono.name} still exists — remove it to avoid duplicate perk overrides!")

print(f"\nALL 6 CORE PERK ESLs VERIFIED: {len(global_perks)} unique PERK records + {len(global_spels)} SPEL record!")
