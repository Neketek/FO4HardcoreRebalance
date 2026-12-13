"""
Purpose: Rebuild and binary-verify NeketekHardcoreHealthRebalance_Opt_Limbs.esp (50 BPTD records: Head/Inhibitor/Spouts 2.5x, Eyes/Stinger 2.0x, Torso 1.0x, Limbs 0.75x, ASCII BPTN strings, ESL 0x0200).
Prereqs: .agent/scripts/.cache/vanilla_bptds.pkl (run extract_vanilla_bptds.py first) + existing _Limbs.esp (or sibling HHO ESP) for English BPTN strings.
Outputs: <mod_root>/NeketekHardcoreHealthRebalance_Opt_Limbs.esp
Usage:   python .agent/scripts/build_limbs_esp.py
"""
from pathlib import Path
import pickle, struct, zlib
from collections import defaultdict

SCRIPT_DIR = Path(__file__).resolve().parent
MOD_DIR    = SCRIPT_DIR.parents[1]
MODS_ROOT  = MOD_DIR.parent
CACHE_PATH = SCRIPT_DIR / ".cache" / "vanilla_bptds.pkl"
HHO_ESP    = MODS_ROOT / "Hardcore Health Overhaul" / "HardcoreHealthOverhaul.esp"
OUT_ESP    = MOD_DIR / "NeketekHardcoreHealthRebalance_Opt_Limbs.esp"

def read_subs(d):
    i, n, ns = 0, len(d), None
    while i + 6 <= n:
        st = d[i:i+4].decode('latin1'); sz = struct.unpack_from('<H', d, i+4)[0]; i += 6
        if st == 'XXXX': ns = struct.unpack_from('<I', d, i)[0]; i += sz; continue
        if ns is not None: sz, ns = ns, None
        yield st, d[i:i+sz]; i += sz

def extract_english_names(esp_path: Path) -> dict:
    """Extract English BPTN strings per (edid, bpnn) from an unlocalized reference ESP."""
    names = {}
    raw = esp_path.read_bytes()
    def walk(s, e):
        p = s
        while p + 24 <= e:
            rt = raw[p:p+4].decode('latin1'); sz = struct.unpack_from('<I', raw, p+4)[0]
            if rt == 'GRUP':
                walk(p+24, p+sz); p += sz
            else:
                fl, fid = struct.unpack_from('<II', raw, p+8)
                if rt == 'BPTD':
                    b = raw[p+24:p+24+sz]
                    if fl & 0x40000: b = zlib.decompress(b[4:])
                    sl = list(read_subs(b))
                    edid = next((sd.rstrip(b'\0').decode('latin1') for st, sd in sl if st == 'EDID'), '')
                    cn = ''
                    for st, sd in sl:
                        if st == 'BPTN': cn = sd.rstrip(b'\0').decode('latin1', errors='replace')
                        elif st == 'BPNN':
                            nd = sd.rstrip(b'\0').decode('latin1', errors='replace')
                            names[(edid, nd)] = cn
                p += 24 + sz
    walk(0, len(raw))
    return names

# Use existing Limbs ESP as primary ASCII string source (self-contained), fallback to HHO if present
name_src = OUT_ESP if OUT_ESP.exists() else HHO_ESP
hho_names = extract_english_names(name_src)

SKIP_EDIDS = {
    'DefaultBodyPartData',
    'LibertyPrimeBodyPartData',
    'VertibirdBodyPartData',
    'EyeBotBodyPartData',
    'DLC04_SwarmBodyPartData',
    'DLC01_TurretBubbleBodyPartData',
    'DLC04_AnimatronicAlienBodyPartData',
    'MrHandyCreateABotBodyPartData',
}

LIMB_NAMES = {
    'Left Arm', 'Right Arm', 'Mid Arm', 'LeftArm', 'RightArm',
    'Left Leg', 'Right Leg', 'Left Legs', 'Right Legs', 'Legs', 'Back Leg', 'LeftLeg', 'RightLeg',
    'Left Foot', 'Right Foot', 'Left foot', 'LeftFoot', 'RightFoot', 'LFoot', 'RFoot',
    'RaiderLeftFoot', 'RaiderRightFoot',
    'Left Claw', 'Right Claw', 'Shoulder Left', 'Shoulder Right',
    'Left Wing', 'Right Wing', 'Left Wings', 'Right Wings',
    'Tail',
}
HEAD_NAMES = {'Head', 'Left Head', 'Right Head', 'Face'}
BODY_NAMES = {'Torso', 'Body'}

def target_mult(edid: str, part_name: str, node_name: str, van: float) -> tuple[str, float]:
    # Heads & primary weakpoints = 2.5x; Eyes/Stinger = 2.0x; Body >= 1.0x; Limbs = 0.75x
    if edid == 'DLC04_BloodwormBodyPartData':
        if part_name == 'Head': return ('head', max(van, 2.5))
        return ('other', van)
    if edid == 'DLC04_AnimatronicAlienBodyPartData':
        if node_name == 'Hand': return ('limb', 0.75)
        return ('body', max(van, 1.0))

    if part_name in HEAD_NAMES:
        return ('head', max(van, 2.5))
    if part_name in ('Combat Inhibitor', 'Spouts'):
        return ('special', max(van, 2.5))
    if part_name in ('Mid Eye', 'Left Eye', 'Right Eye', 'Stinger'):
        return ('special', max(van, 2.0))
    if part_name in ('Fusion Cores', 'Thruster', 'Belly', 'Shell'):
        return ('special', van)  # preserve vanilla 5x Fusion Cores, 2x Belly/Thruster, 0.1-0.25x Shells
    if part_name in LIMB_NAMES:
        return ('limb', 0.75)
    if part_name in BODY_NAMES:
        return ('body', max(van, 1.0))
    return ('other', van)

def pack_sub(tag: str, data: bytes) -> bytes:
    if len(data) <= 0xFFFF:
        return tag.encode('latin1') + struct.pack('<H', len(data)) + data
    return (b'XXXX' + struct.pack('<HI', 4, len(data))
            + tag.encode('latin1') + struct.pack('<H', 0) + data)

def pack_rec(rtype: str, flags: int, formid: int, version: int, subs: list[bytes]) -> bytes:
    body = b''.join(subs)
    return rtype.encode('latin1') + struct.pack('<IIIIHH', len(body), flags, formid, 0, version, 0) + body

def fmt_vals(vals):
    u = sorted(set(round(v, 2) for v in vals))
    if not u: return "-"
    return f"{u[0]:g}x" if len(u) == 1 else f"{u[0]:g}x-{u[-1]:g}x"

assert CACHE_PATH.exists(), f"Missing cache {CACHE_PATH}. Run extract_vanilla_bptds.py first."
bptds = pickle.load(open(CACHE_PATH, 'rb'))
out_recs = []
table_rows = []
masters_used = ['Fallout4.esm', 'DLCRobot.esm', 'DLCCoast.esm', 'DLCNukaWorld.esm']

for r in bptds:
    edid = r['edid']
    if edid in SKIP_EDIDS:
        continue

    subs = r['subs']
    new_subs = []
    changed_any = False

    cats_v = defaultdict(list)
    cats_m = defaultdict(list)
    specials = defaultdict(lambda: ([], []))

    cur_en = ''
    cur_node = ''
    for i, (st, sd) in enumerate(subs):
        if st == 'BPTN':
            node_ahead = ''
            for j in range(i + 1, min(i + 6, len(subs))):
                if subs[j][0] == 'BPNN':
                    node_ahead = subs[j][1].rstrip(b'\0').decode('latin1', errors='replace')
                    break
                if subs[j][0] == 'BPTN':
                    break
            en = hho_names.get((edid, node_ahead))
            assert en is not None, f"Missing English BPTN for ({edid}, {node_ahead})"
            cur_en = en
            cur_node = node_ahead
            new_subs.append(pack_sub('BPTN', en.encode('latin1') + b'\x00'))
        elif st == 'BPNN':
            cur_node = sd.rstrip(b'\0').decode('latin1', errors='replace')
            new_subs.append(pack_sub(st, sd))
        elif st == 'BPND':
            van = round(struct.unpack_from('<f', sd, 0)[0], 2)
            cat, mod = target_mult(edid, cur_en, cur_node, van)
            if abs(mod - van) > 1e-4:
                changed_any = True
                if cat == 'special':
                    specials[cur_en][0].append(van)
                    specials[cur_en][1].append(mod)
                elif cat in ('head', 'body', 'limb'):
                    cats_v[cat].append(van)
                    cats_m[cat].append(mod)
            new_sd = struct.pack('<f', mod) + sd[4:]
            new_subs.append(pack_sub(st, new_sd))
        else:
            new_subs.append(pack_sub(st, sd))

    if not changed_any:
        continue

    out_recs.append(pack_rec('BPTD', r['flags'], r['fid'], r['ver'], new_subs))
    nice = edid.replace('BodyPartData', '').replace('PartData', '')
    h_str = f"{fmt_vals(cats_v['head'])} -> {fmt_vals(cats_m['head'])}" if cats_v['head'] else "-"
    b_str = f"{fmt_vals(cats_v['body'])} -> {fmt_vals(cats_m['body'])}" if cats_v['body'] else "-"
    l_str = f"{fmt_vals(cats_v['limb'])} -> {fmt_vals(cats_m['limb'])}" if cats_v['limb'] else "-"
    sp_str = "; ".join(f"{k}: {fmt_vals(vs)} -> {fmt_vals(ms)}" for k, (vs, ms) in specials.items()) or "-"
    table_rows.append((nice, h_str, b_str, l_str, sp_str))

bptd_body = b''.join(out_recs)
bptd_grup = b'GRUP' + struct.pack('<I4sIIHH', 24 + len(bptd_body), b'BPTD', 0, 0, 0, 0) + bptd_body

tes4_subs = [
    pack_sub('HEDR', struct.pack('<fII', 0.95, 1 + len(out_recs), 0x00000800)),
    pack_sub('CNAM', b'Neketek\x00'),
    pack_sub('SNAM', b'Vanilla-based locational limb damage modifiers (Arms/Legs 0.75x, Body 1.0x, Head 2.5x) for Neketek Hardcore Health Rebalance (ESL-flagged, zero NPC edits).\x00'),
]
for m in masters_used:
    tes4_subs.append(pack_sub('MAST', m.encode('ascii') + b'\x00'))
    tes4_subs.append(pack_sub('DATA', b'\x00' * 8))

tes4_rec = pack_rec('TES4', 0x00000200, 0x00000000, 131, tes4_subs)
esp_bytes = tes4_rec + bptd_grup
OUT_ESP.write_bytes(esp_bytes)

# Verify binary integrity & printable English BPTN strings on every record
raw_v = OUT_ESP.read_bytes()
assert raw_v[:4] == b'TES4'
t_sz, t_fl, t_fid, t_ts, t_ver, t_unk = struct.unpack_from('<IIIIHH', raw_v, 4)
assert t_fl == 0x200 and t_ver == 131
gp = 24 + t_sz
assert raw_v[gp:gp+4] == b'GRUP'
g_sz, g_lbl = struct.unpack_from('<I4s', raw_v, gp+4)
assert g_lbl == b'BPTD' and gp + g_sz == len(raw_v)
q = gp + 24
rec_cnt = 0
bptn_cnt = 0
while q < len(raw_v):
    rt = raw_v[q:q+4]
    rsz = struct.unpack_from('<I', raw_v, q+4)[0]
    assert rt == b'BPTD'
    for st, sd in read_subs(raw_v[q+24:q+24+rsz]):
        if st == 'BPTN':
            assert sd.endswith(b'\x00') and len(sd) > 1
            txt = sd[:-1].decode('ascii')
            assert all(32 <= ord(c) < 127 for c in txt), f"Non-printable BPTN: {sd!r}"
            bptn_cnt += 1
    q += 24 + rsz
    rec_cnt += 1
assert q == len(raw_v) and rec_cnt == len(out_recs)
print(f"VERIFIED: {len(esp_bytes)} bytes, {rec_cnt} BPTD records, {bptn_cnt} English BPTN strings, ESL=0x200, HEDR=0.95!\n")

for row in sorted(table_rows, key=lambda x: x[0].lower()):
    print(f"| {row[0]:24s} | {row[1]:14s} | {row[2]:13s} | {row[3]:17s} | {row[4]} |")
