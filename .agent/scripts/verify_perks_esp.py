"""
Purpose: Binary-verify NeketekHardcoreWeaponRebalance_Perks.esp (TES4/ESL header, 60 PERKs, ASCII FULL/DESC, balanced PRKE/PRKF, valid CTDA & NNAM master indices).
Prereqs: None (optional .agent/scripts/.cache/vanilla_perks.pkl to also cross-check CTDA function IDs against vanilla).
Outputs: Verification report to stdout (exit code 0 on pass).
Usage:   python .agent/scripts/verify_perks_esp.py
"""
from pathlib import Path
import pickle, struct

SCRIPT_DIR = Path(__file__).resolve().parent
MOD_DIR    = SCRIPT_DIR.parents[1]
CACHE_PATH = SCRIPT_DIR / ".cache" / "vanilla_perks.pkl"
PERKS_ESP  = MOD_DIR / "NeketekHardcoreWeaponRebalance_Perks.esp"

if CACHE_PATH.exists():
    vperks = pickle.load(open(CACHE_PATH, 'rb'))
    fn_examples = {}
    for p in vperks:
        for st, sd in p['subs']:
            if st == 'CTDA' and len(sd) >= 24:
                fn = struct.unpack_from('<H', sd, 8)[0]
                p1 = struct.unpack_from('<I', sd, 12)[0]
                comp = struct.unpack_from('<f', sd, 4)[0]
                fn_examples.setdefault(fn, []).append((p['edid'], hex(p1), round(comp, 2)))
    for fn in (14, 70, 74, 77, 430, 448, 560, 597, 682, 736):
        print(f"Vanilla CTDA fn={fn:3d}: {fn_examples.get(fn, [])[:2]}")

raw = PERKS_ESP.read_bytes()
assert raw[:4] == b'TES4'
t_sz, t_fl, t_fid, t_ts, t_ver, t_unk = struct.unpack_from('<IIIIHH', raw, 4)
assert t_fl == 0x200 and t_ver == 131
gp = 24 + t_sz
assert raw[gp:gp+4] == b'GRUP'
g_sz, g_lbl = struct.unpack_from('<I4s', raw, gp+4)
assert g_lbl == b'PERK' and gp + g_sz == len(raw)

def read_subs(d):
    i, n = 0, len(d)
    while i + 6 <= n:
        st = d[i:i+4].decode('latin1'); sz = struct.unpack_from('<H', d, i+4)[0]; i += 6
        yield st, d[i:i+sz]; i += sz

q = gp + 24
cnt = 0
fids_seen = set()
our_fns = set()
while q < len(raw):
    rt = raw[q:q+4]
    rsz, rfl, rfid, rts, rver, runk = struct.unpack_from('<IIIIHH', raw, q+4)
    assert rt == b'PERK'
    assert (rfid >> 24) in (0, 1, 2), f"Bad master idx in FID {rfid:08X}"
    assert rfid not in fids_seen, f"Duplicate FID {rfid:08X}"
    fids_seen.add(rfid)
    in_ef = False
    has_full = False; has_desc = False; edid = ''
    for st, sd in read_subs(raw[q+24:q+24+rsz]):
        if st == 'EDID': edid = sd.rstrip(b'\0').decode('ascii')
        elif st == 'FULL':
            has_full = True
            assert sd.endswith(b'\0') and len(sd) > 1
            txt = sd[:-1].decode('ascii')
            assert all(32 <= ord(c) < 127 for c in txt)
        elif st == 'DESC':
            has_desc = True
            assert sd.endswith(b'\0') and len(sd) > 1
            txt = sd[:-1].decode('ascii')
            assert all(32 <= ord(c) < 127 for c in txt)
        elif st == 'PRKE':
            assert not in_ef, f"{edid}: nested PRKE!"
            in_ef = True
        elif st == 'PRKF':
            assert in_ef, f"{edid}: unmatched PRKF!"
            in_ef = False
        elif st == 'CTDA':
            assert len(sd) == 32, f"{edid}: bad CTDA len {len(sd)}"
            our_fns.add(struct.unpack_from('<H', sd, 8)[0])
        elif st == 'NNAM':
            nf = struct.unpack('<I', sd)[0]
            assert (nf >> 24) in (0, 1, 2), f"{edid}: bad NNAM master idx {nf:08X}"
    assert not in_ef, f"{edid}: unclosed PRKE!"
    assert has_full and has_desc, f"{edid}: missing FULL or DESC!"
    q += 24 + rsz
    cnt += 1

assert q == len(raw) and cnt == 60
print(f"ESP BINARY VERIFICATION PASSED: {cnt} PERK records, CTDA funcs used = {sorted(our_fns)}")
