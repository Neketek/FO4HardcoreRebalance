"""
Purpose: Rebuild NeketekHardcoreWeaponRebalance_Perks.esp (60 original tactical PERK records across 16 perk lines, ESL 0x0200, zero scripts).
Prereqs: .agent/scripts/.cache/vanilla_perks.pkl (run extract_vanilla_perks.py first).
Outputs: <mod_root>/NeketekHardcoreWeaponRebalance_Perks.esp (run verify_perks_esp.py afterwards).
Usage:   python .agent/scripts/build_perks_esp.py
"""
from pathlib import Path
import pickle, struct, os

SCRIPT_DIR = Path(__file__).resolve().parent
MOD_DIR    = SCRIPT_DIR.parents[1]
CACHE_PATH = SCRIPT_DIR / '.cache' / 'vanilla_perks.pkl'
OUT_ESP    = MOD_DIR / 'NeketekHardcoreWeaponRebalance_Perks.esp'

# Our plugin masters:
#   00 = Fallout4.esm
#   01 = DLCCoast.esm
#   02 = DLCNukaWorld.esm
MASTERS = ['Fallout4.esm', 'DLCCoast.esm', 'DLCNukaWorld.esm']

# Map cache esm_idx (0=FO4, 1=DLCRobot, 2=DLCCoast, 3=DLCNukaWorld) -> our master idx
ESM_REMAP = {0: 0, 2: 1, 3: 2}

def remap_fid(fid: int, src_esm_idx: int) -> int:
    top = (fid >> 24) & 0xFF
    loc = fid & 0xFFFFFF
    if src_esm_idx == 0:
        return loc
    if top == 0:
        return loc
    # Local form inside DLCCoast (src=2) or DLCNukaWorld (src=3)
    return (ESM_REMAP[src_esm_idx] << 24) | loc

def pack_sub(tag: str, data: bytes) -> bytes:
    assert len(data) <= 0xFFFF
    return tag.encode('latin1') + struct.pack('<H', len(data)) + data

def pack_rec(rtype: str, flags: int, formid: int, version: int, subs: list[bytes]) -> bytes:
    body = b''.join(subs)
    return rtype.encode('latin1') + struct.pack('<IIIIHH', len(body), flags, formid, 0, version, 0) + body

# CTDA helper (Fallout 4 CTDA = 32 bytes):
#   0: op (uint8) -> 0x00 Equal, 0x01 Equal|OR, 0x20 NotEqual, 0x40 Greater, 0x60 GreaterOrEqual, 0x80 Less, 0xA0 LessOrEqual
#   1..3: pad (3 bytes)
#   4: compVal (float32)
#   8: funcIdx (uint16) -> 14=GetValue, 70=GetIsSex, 74=GetGlobalValue, 77=GetRandomPercent, 430=GetHealthPercentage, 448=HasPerk, 560=HasKeyword, 597=GetEquippedItemType, 682=WornHasKeyword
#   10: pad (uint16)
#   12: param1 (uint32)
#   16: param2 (uint32)
#   20: runOn (uint32) -> 0=Subject
#   24: ref (uint32) -> 0
#   28: param3 (int32) -> -1 (0xFFFFFFFF)
def make_ctda(op: int, func: int, p1: int, comp: float, p2: int = 0, run_on: int = 0) -> bytes:
    return pack_sub('CTDA', struct.pack('<B3xfHHIIIIi', op, comp, func, 0, p1, p2, run_on, 0, -1))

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

def ctda_solo() -> bytes:
    return make_ctda(0x00, 74, 0x00145867, 0.0)  # PlayerHasActiveCompanion == 0

def ctda_sex(sex: int) -> bytes:
    # 0=Male, 1=Female
    return make_ctda(0x00, 70, sex, 1.0)

def ctda_unarmed_equipped() -> list[bytes]:
    # Pure AND using 100% verified WornHasKeyword (fn=682): TRUE for bare fists AND unarmed weapons,
    # FALSE whenever holding any gun or melee weapon!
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
    # Clean (B OR C) ending with op=0x00 so A AND (B OR C) evaluates cleanly
    return [
        ctda_worn_kw(0x0004A0A4, 1.0, True),   # WeaponTypeMelee1H (OR)
        ctda_worn_kw(0x0004A0A5, 1.0, False),  # WeaponTypeMelee2H (end of OR group)
    ]

# Weapon keyword sets for PRKC weapon tab
KW_PISTOL_NONAUTO = [ctda_has_kw(0x0004A0A0, 1.0), ctda_has_kw(0x0004A0A2, 0.0), ctda_has_kw(0x0004A0A3, 0.0)]
KW_AUTO           = [ctda_has_kw(0x0004A0A2, 1.0), ctda_has_kw(0x0004A0A3, 0.0)]
KW_RIFLE_NONAUTO  = [ctda_has_kw(0x0004A0A1, 1.0), ctda_has_kw(0x0004A0A2, 0.0), ctda_has_kw(0x0004A0A3, 0.0)]
KW_HEAVY          = [ctda_has_kw(0x0004A0A3, 1.0)]
KW_UNARMED        = [ctda_has_kw(0x0005240E, 1.0)]
KW_MELEE          = [ctda_has_kw(0x0004A0A4, 1.0, True), ctda_has_kw(0x0004A0A5, 1.0, True)]
KW_RANGED_NOT_MEL = [ctda_has_kw(0x0004A0A4, 0.0), ctda_has_kw(0x0004A0A5, 0.0), ctda_has_kw(0x0005240E, 0.0)]
KW_SILENCED       = [ctda_has_kw(0x001E05D6, 1.0)]  # HasSilencer

# Build a single PRKE..PRKF Entry Point block (type=2)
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
    """Return header subrecords (EDID, FULL, DESC, CTDA reqs, DATA, NNAM, FNAM, etc.) with English FULL/DESC and remapped NNAM."""
    out = []
    preserved_prkes = []
    i = 0
    n = len(vanilla_subs)
    in_prke = False
    cur_prke_block = []
    cur_prke_type = None
    while i < n:
        st, sd = vanilla_subs[i]
        if st == 'PRKE':
            in_prke = True
            cur_prke_type = sd[0]
            cur_prke_block = [(st, sd)]
        elif in_prke:
            cur_prke_block.append((st, sd))
            if st == 'PRKF':
                if keep_non_ep_prke and cur_prke_type in (0, 1):
                    # Remap FormID inside type=1 (Ability) DATA if needed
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
        i += 1
    return out + preserved_prkes

def keep_specific_vanilla_eps(vanilla_subs, keep_eps: set[int]):
    """Copy specific vanilla PRKE blocks verbatim (e.g. BloodyMess04 EP136, Sandman01 sleep kills, DemoExpert02/03/04, BigLeagues04 EP50)."""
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

# Load merged vanilla+DLC perks by EDID
raw_perks = pickle.load(open(CACHE_PATH, 'rb'))
by_edid = {}
for p in raw_perks:
    by_edid[p['edid']] = p

def build_perk(edid: str, full: str, desc: str, effect_subs: list[bytes], keep_non_ep: bool = False, keep_eps: set[int] = None) -> bytes:
    p = by_edid[edid]
    fid = remap_fid(p['fid'], p['esm_idx'])
    hdr = strip_header_subs(p['subs'], p['esm_idx'], full, desc, keep_non_ep_prke=keep_non_ep)
    kept = keep_specific_vanilla_eps(p['subs'], keep_eps) if keep_eps else []
    return pack_rec('PERK', p['flags'], fid, p['ver'], hdr + kept + effect_subs)

records = []

# =============================================================================
# 1. GUNSLINGER (5 ranks)
# =============================================================================
GS_FIDS = [0x0004A09F, 0x0004A0A9, 0x0004A0AA, 0x0006FA1E, 0x00065E24]
GS_SPEC = [
    ('Gunslinger01', GS_FIDS[1], 1.20, 0.85, 0.90, None, None,
     "Non-automatic pistols have +20% range, 15% better accuracy, and cost 10% less AP in V.A.T.S."),
    ('Gunslinger02', GS_FIDS[2], 1.35, 0.75, 0.85, 1.15, None,
     "Non-automatic pistols have +35% range, 25% better accuracy, cost 15% less AP in V.A.T.S., and deal +15% limb crippling damage."),
    ('Gunslinger03', GS_FIDS[3], 1.50, 0.65, 0.80, 1.30, None,
     "Non-automatic pistols have +50% range, 35% better accuracy, cost 20% less AP in V.A.T.S., and deal +30% limb crippling damage."),
    ('Gunslinger04', GS_FIDS[4], 1.70, 0.55, 0.80, 1.45, 10.0,
     "Non-automatic pistols have +70% range, 45% better accuracy, deal +45% limb crippling damage, and hits have a chance to disarm opponents."),
    ('Gunslinger05', None,       2.00, 0.45, 0.75, 1.60, 15.0,
     "Non-automatic pistols have +100% range, 55% better accuracy, cost 25% less AP in V.A.T.S., deal +60% limb crippling damage, and have a higher chance to disarm opponents."),
]
for ed, nxt, rng, spr, ap, limb, dis, desc in GS_SPEC:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    ef = []
    ef += ep_float(141, 3, 2, rng, {0: c0, 1: KW_PISTOL_NONAUTO})
    ef += ep_float(134, 3, 2, spr, {0: c0, 1: KW_PISTOL_NONAUTO})
    ef += ep_float(79,  3, 3, ap,  {0: c0, 1: KW_PISTOL_NONAUTO})
    if limb:
        ef += ep_float(115, 3, 3, limb, {0: c0, 2: KW_PISTOL_NONAUTO})
    if dis:
        ef += ep_spell(51, 3, 0x001D604B, {0: c0 + [ctda_rand_le(dis)], 1: KW_PISTOL_NONAUTO})
    records.append(build_perk(ed, "Gunslinger", desc, ef))

# =============================================================================
# 2. COMMANDO (5 ranks)
# =============================================================================
CM_FIDS = [0x0004A0C5, 0x0004A0C6, 0x0004A0C7, 0x0006FA24, 0x00065E0D]
CM_SPEC = [
    ('Commando01', CM_FIDS[1], 0.85, 0.90, None, None, None,
     "Automatic weapons have 15% better accuracy and cost 10% less AP in V.A.T.S."),
    ('Commando02', CM_FIDS[2], 0.75, 0.85, 1.15, None, None,
     "Automatic weapons have 25% better accuracy, cost 15% less AP in V.A.T.S., and deal +15% limb crippling damage."),
    ('Commando03', CM_FIDS[3], 0.65, 0.80, 1.30, 0.90, None,
     "Automatic weapons have 35% better accuracy, cost 20% less AP in V.A.T.S., deal +30% limb crippling damage, and ignore 10% of target armor."),
    ('Commando04', CM_FIDS[4], 0.55, 0.80, 1.45, 0.85, 4.0,
     "Automatic weapons have 45% better accuracy, deal +45% limb crippling damage, ignore 15% of target armor, and gain a chance to stagger opponents."),
    ('Commando05', None,       0.45, 0.75, 1.60, 0.75, 7.0,
     "Automatic weapons have 55% better accuracy, cost 25% less AP in V.A.T.S., deal +60% limb crippling damage, ignore 25% of target armor, and have a higher chance to stagger opponents."),
]
for ed, nxt, spr, ap, limb, dr, stag, desc in CM_SPEC:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    ef = []
    ef += ep_float(134, 3, 2, spr, {0: c0, 1: KW_AUTO})
    ef += ep_float(79,  3, 3, ap,  {0: c0, 1: KW_AUTO})
    if limb:
        ef += ep_float(115, 3, 3, limb, {0: c0, 2: KW_AUTO})
    if dr:
        ef += ep_float(37, 3, 3, dr, {0: c0, 1: KW_AUTO})
    if stag:
        ef += ep_spell(51, 3, 0x001D33D6, {0: c0 + [ctda_rand_le(stag)], 1: KW_AUTO})
    records.append(build_perk(ed, "Commando", desc, ef))

# =============================================================================
# 3. RIFLEMAN (5 ranks)
# =============================================================================
RF_FIDS = [0x0004A0B6, 0x0004A0B7, 0x0004A0B8, 0x0006FA20, 0x00065E52]
RF_SPEC = [
    ('Rifleman01', RF_FIDS[1], 0.90, 0.90, None, None,
     "Non-automatic rifles ignore 10% of target armor and have 10% better accuracy."),
    ('Rifleman02', RF_FIDS[2], 0.80, 0.80, 1.15, None,
     "Non-automatic rifles ignore 20% of target armor, have 20% better accuracy, and deal +15% limb crippling damage."),
    ('Rifleman03', RF_FIDS[3], 0.70, 0.70, 1.30, 1.15,
     "Non-automatic rifles ignore 30% of target armor, have 30% better accuracy, +15% range, and deal +30% limb crippling damage."),
    ('Rifleman04', RF_FIDS[4], 0.65, 0.65, 1.45, 1.25,
     "Non-automatic rifles ignore 35% of target armor, have 35% better accuracy, +25% range, and deal +45% limb crippling damage."),
    ('Rifleman05', None,       0.55, 0.55, 1.60, 1.35,
     "Non-automatic rifles ignore 45% of target armor, have 45% better accuracy, +35% range, and deal +60% limb crippling damage."),
]
for ed, nxt, dr, spr, limb, rng, desc in RF_SPEC:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    ef = []
    ef += ep_float(37,  3, 3, dr,  {0: c0, 1: KW_RIFLE_NONAUTO})
    ef += ep_float(134, 3, 2, spr, {0: c0, 1: KW_RIFLE_NONAUTO})
    if limb:
        ef += ep_float(115, 3, 3, limb, {0: c0, 2: KW_RIFLE_NONAUTO})
    if rng:
        ef += ep_float(141, 3, 2, rng, {0: c0, 1: KW_RIFLE_NONAUTO})
    records.append(build_perk(ed, "Rifleman", desc, ef))

# =============================================================================
# 4. HEAVY GUNNER (5 ranks)
# =============================================================================
HG_FIDS = [0x0004A0D6, 0x0004A0D7, 0x0004A0D8, 0x00065E2A, 0x00065E2B]
HG_SPEC = [
    ('HeavyGunner01', HG_FIDS[1], 0.80, 0.90, None, None, None,
     "Heavy guns have 20% better accuracy and ignore 10% of target armor."),
    ('HeavyGunner02', HG_FIDS[2], 0.65, 0.80, 1.20, None, None,
     "Heavy guns have 35% better accuracy, ignore 20% of target armor, and deal +20% limb crippling damage."),
    ('HeavyGunner03', HG_FIDS[3], 0.55, 0.70, 1.35, 0.85, None,
     "Heavy guns have 45% better accuracy, ignore 30% of target armor, deal +35% limb crippling damage, and cost 15% less AP in V.A.T.S."),
    ('HeavyGunner04', HG_FIDS[4], 0.45, 0.65, 1.50, 0.80, 8.0,
     "Heavy guns have 55% better accuracy, ignore 35% of target armor, deal +50% limb crippling damage, cost 20% less AP in V.A.T.S., and gain a chance to stagger opponents."),
    ('HeavyGunner05', None,       0.35, 0.55, 1.65, 0.75, 14.0,
     "Heavy guns have 65% better accuracy, ignore 45% of target armor, deal +65% limb crippling damage, cost 25% less AP in V.A.T.S., and have a high chance to stagger opponents."),
]
for ed, nxt, spr, dr, limb, ap, stag, desc in HG_SPEC:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    ef = []
    ef += ep_float(134, 3, 2, spr, {0: c0, 1: KW_HEAVY})
    ef += ep_float(37,  3, 3, dr,  {0: c0, 1: KW_HEAVY})
    if limb:
        ef += ep_float(115, 3, 3, limb, {0: c0, 2: KW_HEAVY})
    if ap:
        ef += ep_float(79, 3, 3, ap, {0: c0, 1: KW_HEAVY})
    if stag:
        ef += ep_spell(51, 3, 0x001D33D6, {0: c0 + [ctda_rand_le(stag)], 1: KW_HEAVY})
    records.append(build_perk(ed, "Heavy Gunner", desc, ef))

# =============================================================================
# 5. IRON FIST (5 ranks - Boosted melee/unarmed, NO paralyze!)
# =============================================================================
IF_FIDS = [0x0001DAFE, 0x0001DAFF, 0x0001DB00, 0x00065E42, 0x00065E43]
IF_SPEC = [
    ('IronFist01', IF_FIDS[1], 1.25, 0.90, 0.90, None, None, None,
     "Unarmed attacks deal +25% damage, ignore 10% of target armor, and you take 10% less incoming damage while fighting unarmed."),
    ('IronFist02', IF_FIDS[2], 1.50, 0.80, 0.85, 10.0, None, None,
     "Unarmed attacks deal +50% damage, ignore 20% armor, reduce incoming damage by 15% while unarmed, and gain a chance to disarm opponents."),
    ('IronFist03', IF_FIDS[3], 1.75, 0.70, 0.80, 10.0, 1.30, None,
     "Unarmed attacks deal +75% damage, ignore 30% armor, reduce incoming damage by 20% while unarmed, and deal +30% limb crippling damage."),
    ('IronFist04', IF_FIDS[4], 2.00, 0.60, 0.75, 15.0, 1.45, 0.80,
     "Unarmed attacks deal +100% damage, ignore 40% armor, reduce incoming damage by 25% while unarmed, deal +45% limb crippling damage, and cost 20% less AP in V.A.T.S."),
    ('IronFist05', None,       2.25, 0.50, 0.70, 15.0, 1.60, 0.75,
     "Unarmed attacks deal +125% damage, ignore 50% armor, reduce incoming damage by 30% while unarmed, deal +60% limb crippling damage, and cost 25% less AP in V.A.T.S."),
]
for ed, nxt, dmg, dr, inc, dis, limb, ap, desc in IF_SPEC:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    ef = []
    ef += ep_float(35, 3, 3, dmg, {0: c0, 1: KW_UNARMED})
    ef += ep_float(37, 3, 3, dr,  {0: c0, 1: KW_UNARMED})
    ef += ep_float(36, 3, 3, inc, {0: c0 + ctda_unarmed_equipped()})
    if dis:
        ef += ep_spell(51, 3, 0x001D604B, {0: c0 + [ctda_rand_le(dis)], 1: KW_UNARMED})
    if limb:
        ef += ep_float(115, 3, 3, limb, {0: c0, 2: KW_UNARMED})
    if ap:
        ef += ep_float(79, 3, 3, ap, {0: c0, 1: KW_UNARMED})
    records.append(build_perk(ed, "Iron Fist", desc, ef))

# =============================================================================
# 6. BIG LEAGUES (5 ranks - Boosted melee, Sweep kept, NO fly/cripple cheese!)
# =============================================================================
BL_FIDS = [0x0004A0B5, 0x000E36FC, 0x000E36FD, 0x000E36FE, 0x00065E05]
BL_SPEC = [
    ('BigLeagues01', BL_FIDS[1], 1.25, 0.90, 0.95, None, None, False,
     "Melee weapons deal +25% damage, ignore 10% of target armor, and you take 5% less incoming damage while wielding a melee weapon."),
    ('BigLeagues02', BL_FIDS[2], 1.50, 0.80, 0.90, 10.0, None, False,
     "Melee weapons deal +50% damage, ignore 20% armor, reduce incoming damage by 10% while wielding melee, and gain a chance to disarm opponents."),
    ('BigLeagues03', BL_FIDS[3], 1.75, 0.70, 0.85, 15.0, 1.30, False,
     "Melee weapons deal +75% damage, ignore 30% armor, reduce incoming damage by 15% while wielding melee, deal +30% limb crippling damage, and have a higher chance to disarm."),
    ('BigLeagues04', BL_FIDS[4], 2.00, 0.60, 0.80, 15.0, 1.45, True,
     "Melee weapons deal +100% damage, ignore 40% armor, reduce incoming damage by 20% while wielding melee, deal +45% limb crippling damage, and hit all targets in front of you."),
    ('BigLeagues05', None,       2.25, 0.50, 0.75, 15.0, 1.60, False,
     "Melee weapons deal +125% damage, ignore 50% armor, reduce incoming damage by 25% while wielding melee, and deal +60% limb crippling damage."),
]
for ed, nxt, dmg, dr, inc, dis, limb, keep_sweep, desc in BL_SPEC:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    ef = []
    ef += ep_float(35, 3, 3, dmg, {0: c0, 1: KW_MELEE})
    ef += ep_float(37, 3, 3, dr,  {0: c0, 1: KW_MELEE})
    ef += ep_float(36, 3, 3, inc, {0: c0 + ctda_melee_equipped()})
    if dis:
        ef += ep_spell(51, 3, 0x001D604B, {0: c0 + [ctda_rand_le(dis)], 1: KW_MELEE})
    if limb:
        ef += ep_float(115, 3, 3, limb, {0: c0, 2: KW_MELEE})
    records.append(build_perk(ed, "Big Leagues", desc, ef, keep_eps=({50} if keep_sweep else None)))

# =============================================================================
# 7. BLOODY MESS (4 ranks - Limb crippling + vanilla gore/chain-explosion)
# =============================================================================
BM_FIDS = [0x0004A0BB, 0x001D2453, 0x001D2454, 0x001F418E]
BM_SPEC = [
    ('BloodyMessPerk01', BM_FIDS[1], 1.15, True,  None,
     "+15% limb crippling damage in combat, and enemies may randomly explode into gory red paste."),
    ('BloodyMessPerk02', BM_FIDS[2], 1.30, False, None,
     "You now deal +30% limb crippling damage in combat."),
    ('BloodyMessPerk03', BM_FIDS[3], 1.45, False, None,
     "You now deal +45% limb crippling damage in combat."),
    ('BloodyMessPerk04', None,       1.60, False, {136},
     "You now deal +60% limb crippling damage, and when an enemy explodes, nearby enemies may suffer the same fate."),
]
for ed, nxt, limb, keep_non_ep, keep_eps, desc in BM_SPEC:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    ef = ep_float(115, 3, 3, limb, {0: c0})
    records.append(build_perk(ed, "Bloody Mess", desc, ef, keep_non_ep=keep_non_ep, keep_eps=keep_eps))

# =============================================================================
# 8. LONE WANDERER (3 ranks modified; Far Harbor R4 stays vanilla untouched!)
# =============================================================================
records.append(build_perk(
    'LoneWanderer01', "Lone Wanderer",
    "When adventuring without a companion, you take 10% less damage and carry weight increases by 50.",
    ep_float(36, 3, 3, 0.90, {0: [ctda_solo(), ctda_not_has_perk(0x001D246D)]}),
    keep_non_ep=True
))
records.append(build_perk(
    'LoneWanderer02', "Lone Wanderer",
    "When adventuring without a companion, you take 20% less damage and carry weight increases by 100.",
    ep_float(36, 3, 3, 0.80, {0: [ctda_solo()]})
))
records.append(build_perk(
    'LoneWanderer03', "Lone Wanderer",
    "When adventuring without a companion, sprinting costs 20% less AP and V.A.T.S. attacks cost 15% less AP.",
    ep_float(96, 3, 1, 0.80, {0: [ctda_solo()]}) + ep_float(79, 3, 3, 0.85, {0: [ctda_solo()]})
))

# =============================================================================
# 9. BLACK WIDOW & LADY KILLER (3 ranks each)
# =============================================================================
for title, base_ed, fids, target_sex, sex_word in [
    ("Black Widow", "BlackWidow", [0x0004A0D4, 0x00065E31, 0x00065E32], 0, "Men"),
    ("Lady Killer", "LadyKiller", [0x00019AA3, 0x00065E33, 0x00065E34], 1, "Women"),
]:
    specs = [
        (f"{base_ed}01", fids[1], 0.05, 0.10, 10.0,
         f"+5% V.A.T.S. hit chance overall; {sex_word} are easier to persuade in dialogue and take +10% critical damage."),
        (f"{base_ed}02", fids[2], 0.10, 0.20, 20.0,
         f"+10% V.A.T.S. hit chance overall; {sex_word} are even easier to persuade and pacify, and take +20% critical damage."),
        (f"{base_ed}03", None,    0.15, 0.30, 30.0,
         f"+15% V.A.T.S. hit chance overall; {sex_word} are much easier to persuade and pacify, and take +30% critical damage."),
    ]
    for ed, nxt, vats, crit, pers, desc in specs:
        c0 = [ctda_not_has_perk(nxt)] if nxt else []
        ef = []
        ef += ep_float(95,  2, 2, pers, {0: c0, 1: [ctda_sex(target_sex)]})
        ef += ep_float(122, 2, 2, vats, {0: c0})
        ef += ep_float(2,   2, 3, crit, {0: c0, 2: [ctda_sex(target_sex)]})
        records.append(build_perk(ed, title, desc, ef))

# =============================================================================
# 10. MISTER SANDMAN (3 ranks - Silenced spread, limb dmg & crit dmg + sleep kill)
# =============================================================================
MS_FIDS = [0x0004B258, 0x001D2490, 0x001D2491]
MS_SPEC = [
    ('MisterSandman01', MS_FIDS[1], 0.85, 1.15, None, {14, 29, 35},
     "You can instantly kill a sleeping person. Silenced weapons have 15% better accuracy and deal +15% limb crippling damage."),
    ('MisterSandman02', MS_FIDS[2], 0.75, 1.30, 0.15, None,
     "Silenced weapons have 25% better accuracy, deal +30% limb crippling damage, and deal +15% critical damage."),
    ('MisterSandman03', None,       0.65, 1.45, 0.30, None,
     "Silenced weapons have 35% better accuracy, deal +45% limb crippling damage, and deal +30% critical damage."),
]
for ed, nxt, spr, limb, crit, keep_eps, desc in MS_SPEC:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    ef = []
    ef += ep_float(134, 3, 2, spr,  {0: c0, 1: KW_SILENCED})
    ef += ep_float(115, 3, 3, limb, {0: c0, 2: KW_SILENCED})
    if crit:
        ef += ep_float(2, 2, 3, crit, {0: c0, 1: KW_SILENCED})
    records.append(build_perk(ed, "Mister Sandman", desc, ef, keep_eps=keep_eps))

# =============================================================================
# 11. NINJA (3 ranks - Ranged 2.15/2.3/2.5x, Melee 4/6/8x [fixes vanilla 2H bug])
# =============================================================================
NJ_FIDS = [0x0004D8A6, 0x000E3704, 0x000E3705]
NJ_SPEC = [
    ('Ninja01', NJ_FIDS[1], 0.15, 1.0,
     "Ranged sneak attacks deal 2.15x normal damage and melee sneak attacks deal 4x normal damage."),
    ('Ninja02', NJ_FIDS[2], 0.30, 3.0,
     "Ranged sneak attacks deal 2.3x normal damage and melee sneak attacks deal 6x normal damage."),
    ('Ninja03', None,       0.50, 5.0,
     "Ranged sneak attacks deal 2.5x normal damage and melee sneak attacks deal 8x normal damage."),
]
for ed, nxt, r_add, m_add, desc in NJ_SPEC:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    ef = []
    ef += ep_float(18, 2, 3, r_add, {0: c0, 1: KW_RANGED_NOT_MEL}, prio=1)
    ef += ep_float(18, 2, 3, m_add, {0: c0, 1: KW_MELEE}, prio=0)
    records.append(build_perk(ed, "Ninja", desc, ef))

# =============================================================================
# 12. DEMOLITION EXPERT (4 ranks - +10/20/30/40% explosive dmg + vanilla utility)
# =============================================================================
DE_FIDS = [0x0004C923, 0x0004C924, 0x0004C925, 0x00065E13]
DE_SPEC = [
    ('DemolitionExpert01', DE_FIDS[1], 1.10, None,
     "Your explosives do 10% more damage, and you can craft explosives at any Chemistry Station."),
    ('DemolitionExpert02', DE_FIDS[2], 1.20, {133},
     "Your explosives do 20% more damage, and grenades gain a throwing arc."),
    ('DemolitionExpert03', DE_FIDS[3], 1.30, {100},
     "Your explosives do 30% more damage and affect a larger area."),
    ('DemolitionExpert04', None,       1.40, {144},
     "Your explosives do 40% more damage. Mines and grenades shot in V.A.T.S. detonate for double damage."),
]
for ed, nxt, mult, keep_eps, desc in DE_SPEC:
    c0 = [ctda_not_has_perk(nxt)] if nxt else []
    ef = ep_float(99, 3, 2, mult, {0: c0})
    records.append(build_perk(ed, "Demolition Expert", desc, ef, keep_eps=keep_eps))

# =============================================================================
# 13. NERD RAGE! (3 ranks - Replaces +20/30/40% dmg with incoming DR & VATS AP)
# =============================================================================
NR_FIDS = [0x0004D886, 0x00065E37, 0x00065E38]
NR_SPEC = [
    ('NerdRage01', NR_FIDS[1], 0.85, 0.85, True,
     "When your Health drops below 20%, time slows, you gain +20 DR, take 15% less incoming damage, and V.A.T.S. attacks cost 15% less AP."),
    ('NerdRage02', NR_FIDS[2], 0.75, 0.75, False,
     "When your Health drops below 20%, time slows longer, you gain +30 DR, take 25% less incoming damage, and V.A.T.S. attacks cost 25% less AP."),
    ('NerdRage03', None,       0.65, 0.65, False,
     "When your Health drops below 20%, you gain +40 DR, take 35% less incoming damage, V.A.T.S. attacks cost 35% less AP, and kills restore some lost Health."),
]
for ed, nxt, inc, ap, keep_non_ep, desc in NR_SPEC:
    c0 = ([ctda_not_has_perk(nxt)] if nxt else []) + [ctda_hp_le(0.2)]
    ef = ep_float(36, 3, 3, inc, {0: c0}) + ep_float(79, 3, 3, ap, {0: c0})
    records.append(build_perk(ed, "Nerd Rage!", desc, ef, keep_non_ep=keep_non_ep))

# =============================================================================
# 14. DLC FACTION PERKS (Nuka-World & Far Harbor)
# =============================================================================
# Ace Operator (Nuka-World)
records.append(build_perk(
    'DLC04_PerkRaiderOperators', "Ace Operator",
    "You are 10% harder to detect in shadows, and silenced weapons have 25% better accuracy and cost 15% less AP in V.A.T.S.",
    ep_float(47,  3, 2, 0.90, {})
    + ep_float(134, 3, 2, 0.75, {1: KW_SILENCED})
    + ep_float(79,  3, 3, 0.85, {1: KW_SILENCED})
))

# Pack Alpha (Nuka-World)
records.append(build_perk(
    'DLC04_PerkRaiderPack', "Pack Alpha",
    "You take 15% less incoming damage and deal 25% more damage with unarmed and melee attacks.",
    ep_float(36, 3, 3, 0.85, {})
    + ep_float(35, 3, 3, 1.25, {1: [ctda_has_kw(0x0005240E, 1.0, True), ctda_has_kw(0x0004A0A4, 1.0, True), ctda_has_kw(0x0004A0A5, 1.0, True)]})
    + ep_float(41, 3, 2, 0.85, {1: [make_ctda(0x00, 736, 0x00060A84, 1.0)]})
))

# Crusader / Inquisitor of Atom (Far Harbor - capped smoothly at +25% max instead of +100%)
for ed, title in [
    ('DLC03MQ06_CrusaderOfAtomPerk', "Crusader of Atom"),
    ('DLC03MQ06_InquisitorOfAtomPerk', "Inquisitor of Atom"),
]:
    ef = []
    # 9 bands from 100..900+ rads -> 1.03, 1.06, 1.09, 1.12, 1.15, 1.18, 1.20, 1.22, 1.25
    bands = [
        (900, None, 1.25, 9),
        (800, 900,  1.22, 8),
        (700, 800,  1.20, 7),
        (600, 700,  1.18, 6),
        (500, 600,  1.15, 5),
        (400, 500,  1.12, 4),
        (300, 400,  1.09, 3),
        (200, 300,  1.06, 2),
        (100, 200,  1.03, 1),
    ]
    for lo, hi, mult, prio in bands:
        c0 = [make_ctda(0x60, 14, 0x000002E1, float(lo))]
        if hi is not None:
            c0.append(make_ctda(0x80, 14, 0x000002E1, float(hi)))
        ef += ep_float(35, 3, 3, mult, {0: c0}, prio=prio)
    records.append(build_perk(
        ed, title,
        "The higher your radiation level, the more damage you deal (up to +25% at 900+ Rads).",
        ef
    ))

# Pack GRUP PERK + TES4 ESL header
perk_body = b''.join(records)
perk_grup = b'GRUP' + struct.pack('<I4sIIHH', 24 + len(perk_body), b'PERK', 0, 0, 0, 0) + perk_body

tes4_subs = [
    pack_sub('HEDR', struct.pack('<fII', 0.95, 1 + len(records), 0x00000800)),
    pack_sub('CNAM', b'Neketek\x00'),
    pack_sub('SNAM', b'Tactical perk overhaul for Neketek Hardcore Weapon Rebalance (ESL-flagged, zero scripts).\x00'),
]
for m in MASTERS:
    tes4_subs.append(pack_sub('MAST', m.encode('ascii') + b'\x00'))
    tes4_subs.append(pack_sub('DATA', b'\x00' * 8))

tes4_rec = pack_rec('TES4', 0x00000200, 0x00000000, 131, tes4_subs)
esp_bytes = tes4_rec + perk_grup

with open(OUT_ESP, 'wb') as f:
    f.write(esp_bytes)

print(f"Wrote {len(esp_bytes)} bytes ({len(records)} PERK records) to {OUT_ESP}")
