"""
Purpose: Rebuild all 6 modular Core Perk ESLs for Neketek Hardcore Weapon Rebalance (57 PERK records + 1 SPEL AbPerkNerdRage across Ranged, Melee, Stealth, Explosives, Combat, and DLCFactions; ESL 0x0200, zero scripts).
Prereqs: .agent/scripts/.cache/vanilla_perks.pkl (run extract_vanilla_perks.py first).
Outputs: <mod_root>/NHWR_Core_Perks_{Ranged,Melee,Stealth,Explosives,Combat,DLCFactions}.esp (run verify_perks_esp.py afterwards).
Usage:   python .agent/scripts/build_perks_esp.py
"""
from pathlib import Path
import pickle, struct

REPO_ROOT  = Path(__file__).resolve().parents[3]
MOD_DIR    = REPO_ROOT / 'mods' / 'NeketekHardcoreWeaponRebalance'
CACHE_PATH = REPO_ROOT / '.agent' / 'scripts' / '.cache' / 'vanilla_perks.pkl'

# Map cache esm_idx (0=FO4, 1=DLCRobot, 2=DLCCoast, 3=DLCNukaWorld) -> plugin master idx
# Base-game Core ESLs use ['Fallout4.esm']; DLCFactions uses ['Fallout4.esm', 'DLCCoast.esm', 'DLCNukaWorld.esm'].
DLC_MASTERS = ['Fallout4.esm', 'DLCCoast.esm', 'DLCNukaWorld.esm']
ESM_REMAP   = {0: 0, 2: 1, 3: 2}

def remap_fid(fid: int, src_esm_idx: int) -> int:
    top = (fid >> 24) & 0xFF
    loc = fid & 0xFFFFFF
    if src_esm_idx == 0 or top == 0:
        return loc
    return (ESM_REMAP[src_esm_idx] << 24) | loc

def pack_sub(tag: str, data: bytes) -> bytes:
    assert len(data) <= 0xFFFF
    return tag.encode('latin1') + struct.pack('<H', len(data)) + data

def pack_rec(rtype: str, flags: int, formid: int, version: int, subs: list[bytes]) -> bytes:
    body = b''.join(subs)
    return rtype.encode('latin1') + struct.pack('<IIIIHH', len(body), flags, formid, 0, version, 0) + body

# CTDA helper (Fallout 4 CTDA = 32 bytes):
#   0: op (uint8) -> 0x00 Equal, 0x01 Equal|OR, 0x20 NotEqual, 0x40 Greater, 0x60 GreaterOrEqual, 0x80 Less, 0xA0 LessOrEqual
#   4: compVal (float32), 8: funcIdx (uint16), 12: param1 (uint32), 16: param2 (uint32), 20: runOn (uint32), 24: ref (uint32), 28: param3 (int32=-1)
def make_ctda(op: int, func: int, p1: int, comp: float, p2: int = 0, run_on: int = 0) -> bytes:
    return pack_sub('CTDA', struct.pack('<B3xfHHIIIIi', op, comp, func, 0, p1, p2, run_on, 0, -1))

def ctda_has_perk(perk_fid: int, want: float = 1.0) -> bytes:
    return make_ctda(0x00, 448, perk_fid, want)

def ctda_not_has_perk(next_fid: int) -> bytes:
    return make_ctda(0x00, 448, next_fid, 0.0)

def ctda_has_kw(kw: int, eq: float = 1.0, is_or: bool = False) -> bytes:
    return make_ctda(0x01 if is_or else 0x00, 560, kw, eq)

def ctda_worn_kw(kw: int, eq: float = 1.0, is_or: bool = False) -> bytes:
    return make_ctda(0x01 if is_or else 0x00, 682, kw, eq)

def ctda_rand_le(pct: float) -> bytes:
    return make_ctda(0xA0, 77, 0, pct)

def ctda_hp_le(frac: float) -> bytes:
    return make_ctda(0xA0, 430, 0, frac)

def ctda_sex(sex: int) -> bytes:
    # 0=Male, 1=Female
    return make_ctda(0x00, 70, sex, 1.0)

def ctda_unarmed_equipped() -> list[bytes]:
    return [
        ctda_worn_kw(0x00092A86, 0.0, False),  # not WeaponTypeBallistic
        ctda_worn_kw(0x00092A84, 0.0, False),  # not WeaponTypeLaser
        ctda_worn_kw(0x00092A85, 0.0, False),  # not WeaponTypePlasma
        ctda_worn_kw(0x0004A0A3, 0.0, False),  # not WeaponTypeHeavyGun
        ctda_worn_kw(0x0004A0A0, 0.0, False),  # not WeaponTypePistol
        ctda_worn_kw(0x0004A0A1, 0.0, False),  # not WeaponTypeRifle
        ctda_worn_kw(0x0004A0A4, 0.0, False),  # not WeaponTypeMelee1H
        ctda_worn_kw(0x0004A0A5, 0.0, False),  # not WeaponTypeMelee2H
    ]

def ctda_melee_equipped() -> list[bytes]:
    return [
        ctda_worn_kw(0x0004A0A4, 1.0, True),   # WeaponTypeMelee1H (OR)
        ctda_worn_kw(0x0004A0A5, 1.0, False),  # WeaponTypeMelee2H (end of OR group)
    ]

# Weapon keyword sets for PRKC weapon tab (HasKeyword 560)
KW_PISTOL_NONAUTO = [ctda_has_kw(0x0004A0A0, 1.0), ctda_has_kw(0x0004A0A2, 0.0), ctda_has_kw(0x0004A0A3, 0.0)]
KW_AUTO           = [ctda_has_kw(0x0004A0A2, 1.0), ctda_has_kw(0x0004A0A3, 0.0)]
KW_RIFLE_NONAUTO  = [ctda_has_kw(0x0004A0A1, 1.0), ctda_has_kw(0x0004A0A2, 0.0), ctda_has_kw(0x0004A0A3, 0.0)]
KW_HEAVY          = [ctda_has_kw(0x0004A0A3, 1.0)]
KW_UNARMED        = [ctda_has_kw(0x0005240E, 1.0)]
KW_MELEE          = [ctda_has_kw(0x0004A0A4, 1.0, True), ctda_has_kw(0x0004A0A5, 1.0, True)]
KW_RANGED_NOT_MEL = [ctda_has_kw(0x0004A0A4, 0.0), ctda_has_kw(0x0004A0A5, 0.0), ctda_has_kw(0x0005240E, 0.0)]
KW_SILENCED       = [ctda_has_kw(0x001E05D6, 1.0)]  # HasSilencer

# Equipped weapon keyword sets for Ability SPELs (WornHasKeyword 682, pure AND)
WORN_PISTOL_NONAUTO = [ctda_worn_kw(0x0004A0A0, 1.0), ctda_worn_kw(0x0004A0A2, 0.0), ctda_worn_kw(0x0004A0A3, 0.0)]
WORN_RIFLE_NONAUTO  = [ctda_worn_kw(0x0004A0A1, 1.0), ctda_worn_kw(0x0004A0A2, 0.0), ctda_worn_kw(0x0004A0A3, 0.0)]
WORN_AUTO           = [ctda_worn_kw(0x0004A0A2, 1.0), ctda_worn_kw(0x0004A0A3, 0.0)]
WORN_HEAVY          = [ctda_worn_kw(0x0004A0A3, 1.0)]

# Vanilla Quick Hands reload speed MGEF (AbFortifyReloadSpeedMult -> ReloadSpeedMult 0x2D3) & Ability SPIT
MGEF_RELOAD_SPEED_MULT = 0x00127560
ETYP_EITHER_HAND       = 0x00013F44
VANILLA_ABILITY_SPIT   = bytes.fromhex("000000000000000004000000000000000000000000000000000000000000000000000000")

def prke_ability(spel_fid: int) -> list[bytes]:
    return [
        pack_sub('PRKE', struct.pack('<BBB', 1, 0, 0)),
        pack_sub('DATA', struct.pack('<I', spel_fid)),
        pack_sub('PRKF', b''),
    ]

def build_reload_ability_spel(spel_fid: int, edid: str, full: str, rank_fids: list[int], worn_conds: list[bytes]) -> bytes:
    """Build a 5-rank conditional Ability SPEL granting +10/20/30/40/50% reload speed for a weapon class."""
    subs = [
        pack_sub('EDID', edid.encode('ascii') + b'\x00'),
        pack_sub('OBND', b'\x00' * 12),
        pack_sub('FULL', full.encode('ascii') + b'\x00'),
        pack_sub('ETYP', struct.pack('<I', ETYP_EITHER_HAND)),
        pack_sub('DESC', b'\x00'),
        pack_sub('SPIT', VANILLA_ABILITY_SPIT),
    ]
    for idx, pct in enumerate((10, 20, 30, 40, 50)):
        subs.append(pack_sub('EFID', struct.pack('<I', MGEF_RELOAD_SPEED_MULT)))
        subs.append(pack_sub('EFIT', struct.pack('<fII', pct / 100.0, 0, 0)))
        subs.append(ctda_has_perk(rank_fids[idx], 1.0))
        if idx + 1 < len(rank_fids):
            subs.append(ctda_not_has_perk(rank_fids[idx + 1]))
        subs.extend(worn_conds)
    return pack_rec('SPEL', 0, spel_fid, 131, subs)

def ep_float(ep: int, fn: int, tabs: int, val: float, conds: dict[int, list[bytes]], prio: int = 0) -> list[bytes]:
    out = [
        pack_sub('PRKE', struct.pack('<BBB', 2, 0, prio)),
        pack_sub('DATA', struct.pack('<BBB', ep, fn, tabs)),
    ]
    for tab_idx in sorted(conds.keys()):
        if conds[tab_idx]:
            out.append(pack_sub('PRKC', struct.pack('<B', tab_idx)))
            out.extend(conds[tab_idx])
    out.append(pack_sub('EPFT', struct.pack('<B', 1)))
    out.append(pack_sub('EPFD', struct.pack('<f', val)))
    out.append(pack_sub('PRKF', b''))
    return out

def ep_spell(ep: int, tabs: int, spell_fid: int, conds: dict[int, list[bytes]], prio: int = 0) -> list[bytes]:
    out = [
        pack_sub('PRKE', struct.pack('<BBB', 2, 0, prio)),
        pack_sub('DATA', struct.pack('<BBB', ep, 10, tabs)),
    ]
    for tab_idx in sorted(conds.keys()):
        if conds[tab_idx]:
            out.append(pack_sub('PRKC', struct.pack('<B', tab_idx)))
            out.extend(conds[tab_idx])
    out.append(pack_sub('EPFT', struct.pack('<B', 5)))
    out.append(pack_sub('EPFD', struct.pack('<I', spell_fid)))
    out.append(pack_sub('PRKF', b''))
    return out

def strip_header_subs(vanilla_subs: list[tuple[str, bytes]], src_esm_idx: int, full_str: str, desc_str: str, keep_non_ep_prke: bool = False):
    out = []
    preserved_prkes = []
    in_prke = False
    cur_prke_block = []
    cur_prke_type = None
    for st, sd in vanilla_subs:
        if st == 'PRKE':
            in_prke = True
            cur_prke_type = sd[0]
            cur_prke_block = [(st, sd)]
        elif in_prke:
            cur_prke_block.append((st, sd))
            if st == 'PRKF':
                if keep_non_ep_prke and cur_prke_type in (0, 1):
                    for pst, psd in cur_prke_block:
                        if pst == 'DATA' and cur_prke_type == 1 and len(psd) == 4:
                            rf = remap_fid(struct.unpack('<I', psd)[0], src_esm_idx)
                            preserved_prkes.append(pack_sub('DATA', struct.pack('<I', rf)))
                        else:
                            preserved_prkes.append(pack_sub(pst, psd))
                in_prke = False
        else:
            if st == 'FULL':
                out.append(pack_sub('FULL', full_str.encode('ascii') + b'\x00'))
            elif st == 'DESC':
                out.append(pack_sub('DESC', desc_str.encode('ascii') + b'\x00'))
            elif st == 'NNAM' and len(sd) == 4:
                nf = remap_fid(struct.unpack('<I', sd)[0], src_esm_idx)
                out.append(pack_sub('NNAM', struct.pack('<I', nf)))
            else:
                out.append(pack_sub(st, sd))
    return out + preserved_prkes

def keep_specific_vanilla_eps(vanilla_subs, keep_eps: set[int]):
    out = []
    in_prke = False
    blk = []
    blk_ep = None
    for st, sd in vanilla_subs:
        if st == 'PRKE':
            in_prke = True; blk = [(st, sd)]; blk_ep = None
        elif in_prke:
            blk.append((st, sd))
            if st == 'DATA' and len(sd) == 3 and blk_ep is None:
                blk_ep = sd[0]
            if st == 'PRKF':
                if blk_ep in keep_eps:
                    for bst, bsd in blk:
                        out.append(pack_sub(bst, bsd))
                in_prke = False
    return out

def write_esl(filename: str, summary: str, masters: list[str], perk_recs: list[bytes], spel_recs: list[bytes] = None, next_obj_id: int = 0x00000800) -> None:
    spel_recs = spel_recs or []
    grups = []
    num_records = 0
    if spel_recs:
        sbody = b''.join(spel_recs)
        grups.append(b'GRUP' + struct.pack('<I4sIIHH', 24 + len(sbody), b'SPEL', 0, 0, 0, 0) + sbody)
        num_records += 1 + len(spel_recs)
    if perk_recs:
        pbody = b''.join(perk_recs)
        grups.append(b'GRUP' + struct.pack('<I4sIIHH', 24 + len(pbody), b'PERK', 0, 0, 0, 0) + pbody)
        num_records += 1 + len(perk_recs)

    tes4_subs = [
        pack_sub('HEDR', struct.pack('<fII', 0.95, num_records, next_obj_id)),
        pack_sub('CNAM', b'Neketek\x00'),
        pack_sub('SNAM', summary.encode('ascii') + b'\x00'),
    ]
    for m in masters:
        tes4_subs.append(pack_sub('MAST', m.encode('ascii') + b'\x00'))
        tes4_subs.append(pack_sub('DATA', b'\x00' * 8))
    tes4_subs.append(pack_sub('INTV', struct.pack('<I', 1)))

    tes4_rec = pack_rec('TES4', 0x00000200, 0x00000000, 131, tes4_subs)
    out_path = MOD_DIR / filename
    out_bytes = tes4_rec + b''.join(grups)
    out_path.write_bytes(out_bytes)
    print(f"Wrote {len(out_bytes):6,d} bytes ({len(perk_recs):2d} PERK, {len(spel_recs)} SPEL) -> {filename}")

# Load merged vanilla+DLC perks by EDID
raw_perks = pickle.load(open(CACHE_PATH, 'rb'))
by_edid = {p['edid']: p for p in raw_perks}

def build_perk(edid: str, full: str, desc: str, effect_subs: list[bytes], keep_non_ep: bool = False, keep_eps: set[int] = None) -> bytes:
    p = by_edid[edid]
    fid = remap_fid(p['fid'], p['esm_idx'])
    hdr = strip_header_subs(p['subs'], p['esm_idx'], full, desc, keep_non_ep_prke=keep_non_ep)
    kept = keep_specific_vanilla_eps(p['subs'], keep_eps) if keep_eps else []
    return pack_rec('PERK', p['flags'], fid, p['ver'], hdr + kept + effect_subs)

# =============================================================================
# GROUP 1: RANGED (Gunslinger, Commando, Rifleman, Heavy Gunner) — 20 PERKs + 4 Reload SPELs
# =============================================================================
ranged_recs = []
ranged_spels = []

SPEL_RELOAD_GUNSLINGER = 0x01000800
SPEL_RELOAD_RIFLEMAN   = 0x01000801
SPEL_RELOAD_COMMANDO   = 0x01000802
SPEL_RELOAD_HEAVYGUN   = 0x01000803

# 1a. GUNSLINGER (5 ranks — precision proficiency: 10..50% acc, VATS AP & reload speed, +20..100% range)
GS_FIDS = [0x0004A09F, 0x0004A0A9, 0x0004A0AA, 0x0006FA1E, 0x00065E24]
ranged_spels.append(build_reload_ability_spel(SPEL_RELOAD_GUNSLINGER, "NHWR_AbReload_Gunslinger", "Gunslinger Reload", GS_FIDS, WORN_PISTOL_NONAUTO))
for ed, nxt, acc_p, ap_p, rng_p, rld_p in [
    ('Gunslinger01', GS_FIDS[1], 10, 10,  20, 10),
    ('Gunslinger02', GS_FIDS[2], 20, 20,  40, 20),
    ('Gunslinger03', GS_FIDS[3], 30, 30,  60, 30),
    ('Gunslinger04', GS_FIDS[4], 40, 40,  80, 40),
    ('Gunslinger05', None,       50, 50, 100, 50),
]:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    desc = f"Non-automatic pistols have {acc_p}% better accuracy, cost {ap_p}% less AP in V.A.T.S., have +{rng_p}% range, and reload {rld_p}% faster."
    ef = (
        prke_ability(SPEL_RELOAD_GUNSLINGER)
        + ep_float(134, 3, 2, 1.0 - acc_p / 100.0, {0: c0, 1: KW_PISTOL_NONAUTO})
        + ep_float(79,  3, 3, 1.0 - ap_p  / 100.0, {0: c0, 1: KW_PISTOL_NONAUTO})
        + ep_float(141, 3, 2, 1.0 + rng_p / 100.0, {0: c0, 1: KW_PISTOL_NONAUTO})
    )
    ranged_recs.append(build_perk(ed, "Gunslinger", desc, ef))

# 1b. RIFLEMAN (5 ranks — precision proficiency: 10..50% acc, VATS AP, range & reload speed)
RF_FIDS = [0x0004A0B6, 0x0004A0B7, 0x0004A0B8, 0x0006FA20, 0x00065E52]
ranged_spels.append(build_reload_ability_spel(SPEL_RELOAD_RIFLEMAN, "NHWR_AbReload_Rifleman", "Rifleman Reload", RF_FIDS, WORN_RIFLE_NONAUTO))
for ed, nxt, acc_p, ap_p, rng_p, rld_p in [
    ('Rifleman01', RF_FIDS[1], 10, 10, 10, 10),
    ('Rifleman02', RF_FIDS[2], 20, 20, 20, 20),
    ('Rifleman03', RF_FIDS[3], 30, 30, 30, 30),
    ('Rifleman04', RF_FIDS[4], 40, 40, 40, 40),
    ('Rifleman05', None,       50, 50, 50, 50),
]:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    desc = f"Non-automatic rifles have {acc_p}% better accuracy, cost {ap_p}% less AP in V.A.T.S., have +{rng_p}% range, and reload {rld_p}% faster."
    ef = (
        prke_ability(SPEL_RELOAD_RIFLEMAN)
        + ep_float(134, 3, 2, 1.0 - acc_p / 100.0, {0: c0, 1: KW_RIFLE_NONAUTO})
        + ep_float(79,  3, 3, 1.0 - ap_p  / 100.0, {0: c0, 1: KW_RIFLE_NONAUTO})
        + ep_float(141, 3, 2, 1.0 + rng_p / 100.0, {0: c0, 1: KW_RIFLE_NONAUTO})
    )
    ranged_recs.append(build_perk(ed, "Rifleman", desc, ef))

# 1c. COMMANDO (5 ranks — volume proficiency: 10..50% acc, VATS AP, range & reload speed)
CM_FIDS = [0x0004A0C5, 0x0004A0C6, 0x0004A0C7, 0x0006FA24, 0x00065E0D]
ranged_spels.append(build_reload_ability_spel(SPEL_RELOAD_COMMANDO, "NHWR_AbReload_Commando", "Commando Reload", CM_FIDS, WORN_AUTO))
for ed, nxt, acc_p, ap_p, rng_p, rld_p in [
    ('Commando01', CM_FIDS[1], 10, 10, 10, 10),
    ('Commando02', CM_FIDS[2], 20, 20, 20, 20),
    ('Commando03', CM_FIDS[3], 30, 30, 30, 30),
    ('Commando04', CM_FIDS[4], 40, 40, 40, 40),
    ('Commando05', None,       50, 50, 50, 50),
]:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    desc = f"Automatic weapons have {acc_p}% better accuracy, cost {ap_p}% less AP in V.A.T.S., have +{rng_p}% range, and reload {rld_p}% faster."
    ef = (
        prke_ability(SPEL_RELOAD_COMMANDO)
        + ep_float(134, 3, 2, 1.0 - acc_p / 100.0, {0: c0, 1: KW_AUTO})
        + ep_float(79,  3, 3, 1.0 - ap_p  / 100.0, {0: c0, 1: KW_AUTO})
        + ep_float(141, 3, 2, 1.0 + rng_p / 100.0, {0: c0, 1: KW_AUTO})
    )
    ranged_recs.append(build_perk(ed, "Commando", desc, ef))

# 1d. HEAVY GUNNER (5 ranks — heavy proficiency: 10..50% acc, VATS AP, range & reload speed)
HG_FIDS = [0x0004A0D6, 0x0004A0D7, 0x0004A0D8, 0x00065E2A, 0x00065E2B]
ranged_spels.append(build_reload_ability_spel(SPEL_RELOAD_HEAVYGUN, "NHWR_AbReload_HeavyGunner", "Heavy Gunner Reload", HG_FIDS, WORN_HEAVY))
for ed, nxt, acc_p, ap_p, rng_p, rld_p in [
    ('HeavyGunner01', HG_FIDS[1], 10, 10, 10, 10),
    ('HeavyGunner02', HG_FIDS[2], 20, 20, 20, 20),
    ('HeavyGunner03', HG_FIDS[3], 30, 30, 30, 30),
    ('HeavyGunner04', HG_FIDS[4], 40, 40, 40, 40),
    ('HeavyGunner05', None,       50, 50, 50, 50),
]:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    desc = f"Heavy guns have {acc_p}% better accuracy, cost {ap_p}% less AP in V.A.T.S., have +{rng_p}% range, and reload {rld_p}% faster."
    ef = (
        prke_ability(SPEL_RELOAD_HEAVYGUN)
        + ep_float(134, 3, 2, 1.0 - acc_p / 100.0, {0: c0, 1: KW_HEAVY})
        + ep_float(79,  3, 3, 1.0 - ap_p  / 100.0, {0: c0, 1: KW_HEAVY})
        + ep_float(141, 3, 2, 1.0 + rng_p / 100.0, {0: c0, 1: KW_HEAVY})
    )
    ranged_recs.append(build_perk(ed, "Heavy Gunner", desc, ef))

write_esl(
    'NHWR_Core_Perks_Ranged.esp',
    'Core ranged proficiency perks (Gunslinger, Rifleman, Commando, Heavy Gunner; reload speed +10..50%, ESL-flagged, zero scripts).',
    ['Fallout4.esm'],
    ranged_recs,
    ranged_spels,
    next_obj_id=0x00000804,
)

# =============================================================================
# GROUP 2: MELEE & UNARMED (Iron Fist, Big Leagues) — 10 PERKs
# =============================================================================
melee_recs = []

# 2a. IRON FIST (5 ranks — +25..125% dmg, 10..50% AP, -10..30% incoming dmg, -10..50% VATS AP, 5/10% disarm R4-5)
IF_FIDS = [0x0001DAFE, 0x0001DAFF, 0x0001DB00, 0x00065E42, 0x00065E43]
for ed, nxt, dmg_p, pen_p, inc_p, ap_p, dis_p in [
    ('IronFist01', IF_FIDS[1],  25, 10, 10, 10,  0),
    ('IronFist02', IF_FIDS[2],  50, 20, 15, 20,  0),
    ('IronFist03', IF_FIDS[3],  75, 30, 20, 30,  0),
    ('IronFist04', IF_FIDS[4], 100, 40, 25, 40,  5),
    ('IronFist05', None,       125, 50, 30, 50, 10),
]:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    if dis_p:
        desc = f"Unarmed attacks deal +{dmg_p}% damage, ignore {pen_p}% armor, cost {ap_p}% less AP in V.A.T.S., reduce incoming damage by {inc_p}% while unarmed, and have a {dis_p}% chance to disarm."
    else:
        desc = f"Unarmed attacks deal +{dmg_p}% damage, ignore {pen_p}% armor, cost {ap_p}% less AP in V.A.T.S., and reduce incoming damage by {inc_p}% while unarmed."
    ef = (
        ep_float(35, 3, 3, 1.0 + dmg_p / 100.0, {0: c0, 1: KW_UNARMED})
        + ep_float(37, 3, 3, 1.0 - pen_p / 100.0, {0: c0, 1: KW_UNARMED})
        + ep_float(36, 3, 3, 1.0 - inc_p / 100.0, {0: c0 + ctda_unarmed_equipped()})
        + ep_float(79, 3, 3, 1.0 - ap_p  / 100.0, {0: c0, 1: KW_UNARMED})
    )
    if dis_p:
        ef += ep_spell(51, 3, 0x001D604B, {0: c0 + [ctda_rand_le(float(dis_p))], 1: KW_UNARMED})
    melee_recs.append(build_perk(ed, "Iron Fist", desc, ef))

# 2b. BIG LEAGUES (5 ranks — +25..125% dmg, 10..50% AP, -5..25% incoming dmg, -10..50% VATS AP, 5/10% disarm R4-5, R4 Sweep)
BL_FIDS = [0x0004A0B5, 0x000E36FC, 0x000E36FD, 0x000E36FE, 0x00065E05]
for ed, nxt, dmg_p, pen_p, inc_p, ap_p, dis_p, keep_sweep in [
    ('BigLeagues01', BL_FIDS[1],  25, 10,  5, 10,  0, False),
    ('BigLeagues02', BL_FIDS[2],  50, 20, 10, 20,  0, False),
    ('BigLeagues03', BL_FIDS[3],  75, 30, 15, 30,  0, False),
    ('BigLeagues04', BL_FIDS[4], 100, 40, 20, 40,  5, True),
    ('BigLeagues05', None,       125, 50, 25, 50, 10, False),
]:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    if keep_sweep:
        desc = f"Melee weapons deal +{dmg_p}% damage, ignore {pen_p}% armor, cost {ap_p}% less AP in V.A.T.S., reduce incoming damage by {inc_p}%, hit all targets in front of you, and have a {dis_p}% chance to disarm."
    elif dis_p:
        desc = f"Melee weapons deal +{dmg_p}% damage, ignore {pen_p}% armor, cost {ap_p}% less AP in V.A.T.S., reduce incoming damage by {inc_p}%, and have a {dis_p}% chance to disarm."
    else:
        desc = f"Melee weapons deal +{dmg_p}% damage, ignore {pen_p}% armor, cost {ap_p}% less AP in V.A.T.S., and reduce incoming damage by {inc_p}% while wielding melee."
    ef = (
        ep_float(35, 3, 3, 1.0 + dmg_p / 100.0, {0: c0, 1: KW_MELEE})
        + ep_float(37, 3, 3, 1.0 - pen_p / 100.0, {0: c0, 1: KW_MELEE})
        + ep_float(36, 3, 3, 1.0 - inc_p / 100.0, {0: c0 + ctda_melee_equipped()})
        + ep_float(79, 3, 3, 1.0 - ap_p  / 100.0, {0: c0, 1: KW_MELEE})
    )
    if dis_p:
        ef += ep_spell(51, 3, 0x001D604B, {0: c0 + [ctda_rand_le(float(dis_p))], 1: KW_MELEE})
    melee_recs.append(build_perk(ed, "Big Leagues", desc, ef, keep_eps=({50} if keep_sweep else None)))

write_esl(
    'NHWR_Core_Perks_Melee.esp',
    'Core melee & unarmed proficiency perks (Big Leagues, Iron Fist; ESL-flagged, zero scripts).',
    ['Fallout4.esm'],
    melee_recs,
)

# =============================================================================
# GROUP 3: STEALTH (Mister Sandman, Ninja) — 6 PERKs
# =============================================================================
stealth_recs = []

# 3a. MISTER SANDMAN (3 ranks — sleep kill + silenced accuracy & crit dmg; NO limb dmg)
MS_FIDS = [0x0004B258, 0x001D2490, 0x001D2491]
for ed, nxt, spr, crit, keep_eps, desc in [
    ('MisterSandman01', MS_FIDS[1], 0.85, None, {14, 29, 35},
     "You can instantly kill a sleeping person, and silenced weapons have 15% better accuracy."),
    ('MisterSandman02', MS_FIDS[2], 0.75, 0.15, None,
     "Silenced weapons have 25% better accuracy and deal +15% critical damage."),
    ('MisterSandman03', None,       0.65, 0.30, None,
     "Silenced weapons have 35% better accuracy and deal +30% critical damage."),
]:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    ef = ep_float(134, 3, 2, spr, {0: c0, 1: KW_SILENCED})
    if crit:
        ef += ep_float(2, 2, 3, crit, {0: c0, 1: KW_SILENCED})
    stealth_recs.append(build_perk(ed, "Mister Sandman", desc, ef, keep_eps=keep_eps))

# 3b. NINJA (3 ranks — Ranged 2.15/2.3/2.5x, Melee 4/6/8x [fixes vanilla 2H bug])
NJ_FIDS = [0x0004D8A6, 0x000E3704, 0x000E3705]
for ed, nxt, r_add, m_add, desc in [
    ('Ninja01', NJ_FIDS[1], 0.15, 1.0,
     "Ranged sneak attacks deal 2.15x normal damage and melee sneak attacks deal 4x normal damage."),
    ('Ninja02', NJ_FIDS[2], 0.30, 3.0,
     "Ranged sneak attacks deal 2.3x normal damage and melee sneak attacks deal 6x normal damage."),
    ('Ninja03', None,       0.50, 5.0,
     "Ranged sneak attacks deal 2.5x normal damage and melee sneak attacks deal 8x normal damage."),
]:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    ef = (
        ep_float(18, 2, 3, r_add, {0: c0, 1: KW_RANGED_NOT_MEL}, prio=1)
        + ep_float(18, 2, 3, m_add, {0: c0, 1: KW_MELEE}, prio=0)
    )
    stealth_recs.append(build_perk(ed, "Ninja", desc, ef))

write_esl(
    'NHWR_Core_Perks_Stealth.esp',
    'Core stealth perks (Ninja, Mister Sandman; ESL-flagged, zero scripts).',
    ['Fallout4.esm'],
    stealth_recs,
)

# =============================================================================
# GROUP 4: EXPLOSIVES (Demolition Expert) — 4 PERKs
# =============================================================================
explosives_recs = []

# DEMOLITION EXPERT (R1 crafting only [no dmg boost]; R2-R4 +25/50/75% explosive dmg + vanilla utility)
DE_FIDS = [0x0004C923, 0x0004C924, 0x0004C925, 0x00065E13]
for ed, nxt, mult, keep_eps, desc in [
    ('DemolitionExpert01', DE_FIDS[1], None, None,
     "You can craft explosives at any Chemistry Station."),
    ('DemolitionExpert02', DE_FIDS[2], 1.25, {133},
     "Your explosives do 25% more damage, and grenades gain a throwing arc."),
    ('DemolitionExpert03', DE_FIDS[3], 1.50, {100},
     "Your explosives do 50% more damage and affect a larger area."),
    ('DemolitionExpert04', None,       1.75, {144},
     "Your explosives do 75% more damage. Mines and grenades shot in V.A.T.S. detonate for double damage."),
]:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    ef = ep_float(99, 3, 2, mult, {0: c0}) if mult else []
    explosives_recs.append(build_perk(ed, "Demolition Expert", desc, ef, keep_eps=keep_eps))

write_esl(
    'NHWR_Core_Perks_Explosives.esp',
    'Core explosives perk (Demolition Expert: R1 crafting unlock, R2-R4 +25/50/75% dmg; ESL-flagged, zero scripts).',
    ['Fallout4.esm'],
    explosives_recs,
)

# =============================================================================
# GROUP 5: COMBAT (Bloody Mess, Black Widow / Lady Killer, Nerd Rage!) — 13 PERKs + 1 SPEL
# =============================================================================
combat_recs = []

# 5a. BLOODY MESS (4 ranks — sole limb-crippling perk + vanilla gore & R4 chain explosion)
BM_FIDS = [0x0004A0BB, 0x001D2453, 0x001D2454, 0x001F418E]
for ed, nxt, limb, keep_non_ep, keep_eps, desc in [
    ('BloodyMessPerk01', BM_FIDS[1], 1.15, True,  None,
     "+15% limb crippling damage in combat, and enemies may randomly explode into gory red paste."),
    ('BloodyMessPerk02', BM_FIDS[2], 1.30, False, None,
     "You now deal +30% limb crippling damage in combat."),
    ('BloodyMessPerk03', BM_FIDS[3], 1.45, False, None,
     "You now deal +45% limb crippling damage in combat."),
    ('BloodyMessPerk04', None,       1.60, False, {136},
     "You now deal +60% limb crippling damage, and when an enemy explodes, nearby enemies may suffer the same fate."),
]:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    ef = ep_float(115, 3, 3, limb, {0: c0})
    combat_recs.append(build_perk(ed, "Bloody Mess", desc, ef, keep_non_ep=keep_non_ep, keep_eps=keep_eps))

# 5b. BLACK WIDOW & LADY KILLER (3 ranks each)
for title, base_ed, fids, target_sex, sex_word in [
    ("Black Widow", "BlackWidow", [0x0004A0D4, 0x00065E31, 0x00065E32], 0, "Men"),
    ("Lady Killer", "LadyKiller", [0x00019AA3, 0x00065E33, 0x00065E34], 1, "Women"),
]:
    for ed, nxt, vats, crit, pers, desc in [
        (f"{base_ed}01", fids[1], 0.05, 0.10, 10.0,
         f"+5% V.A.T.S. hit chance overall; {sex_word} are easier to persuade in dialogue and take +10% critical damage."),
        (f"{base_ed}02", fids[2], 0.10, 0.20, 20.0,
         f"+10% V.A.T.S. hit chance overall; {sex_word} are even easier to persuade and pacify, and take +20% critical damage."),
        (f"{base_ed}03", None,    0.15, 0.30, 30.0,
         f"+15% V.A.T.S. hit chance overall; {sex_word} are much easier to persuade and pacify, and take +30% critical damage."),
    ]:
        c0 = [ctda_not_has_perk(nxt)] if nxt else []
        ef = (
            ep_float(95,  2, 2, pers, {0: c0, 1: [ctda_sex(target_sex)]})
            + ep_float(122, 2, 2, vats, {0: c0})
            + ep_float(2,   2, 3, crit, {0: c0, 2: [ctda_sex(target_sex)]})
        )
        combat_recs.append(build_perk(ed, title, desc, ef))

# 5c. NERD RAGE! (3 ranks below 20% HP: +25/50/75 DR & ER via AbPerkNerdRage, -5/15/25% incoming dmg & VATS AP, vanilla slow-time + R3 heal)
NR_FIDS = [0x0004D886, 0x00065E37, 0x00065E38]
for ed, nxt, inc, ap, keep_non_ep, desc in [
    ('NerdRage01', NR_FIDS[1], 0.95, 0.95, True,
     "When your Health drops below 20%, time slows, you gain +25 DR and ER, take 5% less incoming damage, and V.A.T.S. attacks cost 5% less AP."),
    ('NerdRage02', NR_FIDS[2], 0.85, 0.85, False,
     "When your Health drops below 20%, time slows longer, you gain +50 DR and ER, take 15% less incoming damage, and V.A.T.S. attacks cost 15% less AP."),
    ('NerdRage03', None,       0.75, 0.75, False,
     "When your Health drops below 20%, you gain +75 DR and ER, take 25% less incoming damage, V.A.T.S. attacks cost 25% less AP, and kills restore some lost Health."),
]:
    c0 = ([ctda_not_has_perk(nxt)] if nxt else []) + [ctda_hp_le(0.2)]
    ef = ep_float(36, 3, 3, inc, {0: c0}) + ep_float(79, 3, 3, ap, {0: c0})
    combat_recs.append(build_perk(ed, "Nerd Rage!", desc, ef, keep_non_ep=keep_non_ep))

# AbPerkNerdRage (SPEL:0004D884) — preserves vanilla slow-time/heal MGEF (001D4AB5), sets +25/50/75 DR (0004A0AC) & ER (000559A4)
VANILLA_ABILITY_SPIT = bytes.fromhex(
    "000000000000000004000000000000000000000000000000000000000000000000000000"
)
nr_spel_subs = [
    pack_sub('EDID', b'AbPerkNerdRage\x00'),
    pack_sub('OBND', b'\x00' * 12),
    pack_sub('FULL', b'Nerd Rage!\x00'),
    pack_sub('ETYP', struct.pack('<I', 0x00013F44)),
    pack_sub('DESC', b'\x00'),
    pack_sub('SPIT', VANILLA_ABILITY_SPIT),
    # Vanilla slow-time & R3 heal-on-kill trigger MGEF (001D4AB5)
    pack_sub('EFID', struct.pack('<I', 0x001D4AB5)),
    pack_sub('EFIT', struct.pack('<fII', 0.0, 0, 0)),
    ctda_hp_le(0.2),
]
for idx, (rank_fid, nxt_fid, res_mag) in enumerate([
    (NR_FIDS[0], NR_FIDS[1], 25.0),
    (NR_FIDS[1], NR_FIDS[2], 50.0),
    (NR_FIDS[2], None,       75.0),
]):
    conds = [ctda_has_perk(rank_fid, 1.0)]
    if nxt_fid is not None:
        conds.append(ctda_not_has_perk(nxt_fid))
    conds.append(ctda_hp_le(0.2))
    for mgef_fid in (0x0004A0AC, 0x000559A4):  # AbFortifyResistDamage, AbFortifyResistEnergy
        nr_spel_subs.append(pack_sub('EFID', struct.pack('<I', mgef_fid)))
        nr_spel_subs.append(pack_sub('EFIT', struct.pack('<fII', res_mag, 0, 0)))
        nr_spel_subs.extend(conds)

nr_spel_rec = pack_rec('SPEL', 0x00000000, 0x0004D884, 131, nr_spel_subs)

write_esl(
    'NHWR_Core_Perks_Combat.esp',
    'Core general combat perks (Bloody Mess, Black Widow/Lady Killer, Nerd Rage!; ESL-flagged, zero scripts).',
    ['Fallout4.esm'],
    combat_recs,
    spel_recs=[nr_spel_rec],
)

# =============================================================================
# GROUP 6: DLC FACTIONS (Ace Operator, Pack Alpha, Crusader/Inquisitor of Atom) — 4 PERKs
# =============================================================================
dlc_recs = []

# 6a. Ace Operator (Nuka-World — all bonuses capped at 10%)
dlc_recs.append(build_perk(
    'DLC04_PerkRaiderOperators', "Ace Operator",
    "You are 10% harder to detect in shadows, and silenced weapons have 10% better accuracy and cost 10% less AP in V.A.T.S.",
    ep_float(47,  3, 2, 0.90, {})
    + ep_float(134, 3, 2, 0.90, {1: KW_SILENCED})
    + ep_float(79,  3, 3, 0.90, {1: KW_SILENCED})
))

# 6b. Pack Alpha (Nuka-World — all bonuses capped at 10%)
dlc_recs.append(build_perk(
    'DLC04_PerkRaiderPack', "Pack Alpha",
    "You take 10% less incoming damage and deal 10% more damage with unarmed and melee attacks.",
    ep_float(36, 3, 3, 0.90, {})
    + ep_float(35, 3, 3, 1.10, {1: [ctda_has_kw(0x0005240E, 1.0, True), ctda_has_kw(0x0004A0A4, 1.0, True), ctda_has_kw(0x0004A0A5, 1.0, True)]})
    + ep_float(41, 3, 2, 0.90, {1: [make_ctda(0x00, 736, 0x00060A84, 1.0)]})
))

# 6c. Crusader / Inquisitor of Atom (Far Harbor — capped smoothly at +10% max at 900+ Rads)
for ed, title in [
    ('DLC03MQ06_CrusaderOfAtomPerk', "Crusader of Atom"),
    ('DLC03MQ06_InquisitorOfAtomPerk', "Inquisitor of Atom"),
]:
    ef = []
    bands = [
        (900, None, 1.10, 5),
        (700, 900,  1.08, 4),
        (500, 700,  1.06, 3),
        (300, 500,  1.04, 2),
        (100, 300,  1.02, 1),
    ]
    for lo, hi, mult, prio in bands:
        c0 = [make_ctda(0x60, 14, 0x000002E1, float(lo))]
        if hi is not None:
            c0.append(make_ctda(0x80, 14, 0x000002E1, float(hi)))
        ef += ep_float(35, 3, 3, mult, {0: c0}, prio=prio)
    dlc_recs.append(build_perk(
        ed, title,
        "The higher your radiation level, the more damage you deal (up to +10% at 900+ Rads).",
        ef
    ))

write_esl(
    'NHWR_Core_Perks_DLCFactions.esp',
    'Core DLC faction perks (Ace Operator, Pack Alpha, Crusader/Inquisitor of Atom; ESL-flagged, zero scripts).',
    DLC_MASTERS,
    dlc_recs,
)
