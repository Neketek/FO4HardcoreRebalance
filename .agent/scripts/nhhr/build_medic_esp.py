"""
Purpose: Rebuild and binary-verify NHHR_Opt_Perk_Medic.esp (self-contained optional plugin: overrides base Stimpak & RadAway ALCH records to 20% over 4s [5%/s & 50 Rads/s], rebalances Medic ranks 1-4 to 30%(6s) / 40%(8s) / 50%(10s) / 50%(5s, 2x speed) with level reqs 1/12/24/36, and updates PerkBobbleheadMedicine to a clean x1.10 multiplier; ESL 0x0200, zero scripts).
Prereqs: None (self-contained; exact Fallout4.esm FormIDs and vanilla subrecord bytes embedded).
Outputs: <mod_root>/NHHR_Opt_Perk_Medic.esp
Usage:   uv run .agent/scripts/nhhr/build_medic_esp.py
"""
from pathlib import Path
import struct

REPO_ROOT = Path(__file__).resolve().parents[3]
MOD_DIR = REPO_ROOT / "mods" / "NeketekHardcoreHealthRebalance"
OUT_ESP = MOD_DIR / "NHHR_Opt_Perk_Medic.esp"

# Exact Fallout4.esm FormIDs (verified directly from Fallout4.esm)
ALCH_STIMPAK    = 0x00023736  # Stimpak
ALCH_RADAWAY    = 0x00023742  # RadAway

MGEF_STIM_HEAL  = 0x0021DDB8  # RestoreHealthStimpak
MGEF_COMP_RADS  = 0x00018A86  # RestoreRadsCompanion
MGEF_COND_HEAD  = 0x0005C529  # RestoreConditionHead
MGEF_COND_LARM  = 0x0005C52C  # RestoreConditionLeftArm
MGEF_COND_LLEG  = 0x0005C52D  # RestoreConditionLeftLeg
MGEF_COND_RARM  = 0x0005C52A  # RestoreConditionRightArm
MGEF_COND_RLEG  = 0x0005C52B  # RestoreConditionRightLeg
MGEF_COND_TORSO = 0x0005C52E  # RestoreConditionTorso
MGEF_RADAWAY    = 0x00023738  # RestoreRadsChem
MGEF_HC_IMMUNO  = 0x00249F2F  # HC_ImmunodeficiencyDescription

PERK_MEDIC_01   = 0x0004C926  # Medic01
PERK_MEDIC_02   = 0x0006FA1C  # Medic02
PERK_MEDIC_03   = 0x0006FA1D  # Medic03
PERK_MEDIC_04   = 0x00065E35  # Medic04
PERK_BOBBLE_MED = 0x00061681  # PerkBobbleheadMedicine

KW_STIMPAK      = 0x0004C948  # ChemTypeStimpack
KW_RADAWAY      = 0x0006FA1B  # ChemTypeRadaway

# Entry point constants
EP_MOD_SPELL_MAG = 0x1D
EP_MOD_SPELL_DUR = 0x1E
FN_MULTIPLY      = 3
TAB_COUNT_SPELL  = 3

# Exact vanilla Medic PERK header metadata (INT >= 2, icon SNAM 0x001A7632)
MEDIC_CTDA = struct.pack(
    "<B3sfH2sIIIIi", 0x60, b"\x00\x00\x00", 2.0, 0x0115, b"\x00\x00", 0x000002C6, 0, 2, 0x00000014, -1
)
MEDIC_SNAM = bytes.fromhex("32761a00")

# Exact vanilla ALCH CTDA bytes (preserved verbatim from Fallout4.esm)
STIM_LIMB_CTDA = bytes.fromhex("009b1b000000803f4a00000046080000000000000000000000000000ffffffff")
RAD_HC_CTDA    = bytes.fromhex("009b1b000000803f4a0000008a080000000000000000000000000000ffffffff")

# Overridden base Stimpak (5.0 %/s x 4s = 20%) & RadAway (50.0 Rads/s x 4s = 200 Rads / 20%)
BASE_DUR_S     = 4
BASE_STIM_RATE = 5.0
BASE_RAD_RATE  = 50.0

# Each rank: (fid, edid, min_lvl, next_fid, gate_perk_fid, target_pct, target_dur_s, desc)
MEDIC_SPECS = [
    (
        PERK_MEDIC_01, "Medic01", 0, PERK_MEDIC_02, PERK_MEDIC_02, 30, 6,
        "Stimpaks restore 30% of lost Health and RadAway removes 300 Rads over 6 seconds.",
    ),
    (
        PERK_MEDIC_02, "Medic02", 12, PERK_MEDIC_03, PERK_MEDIC_03, 40, 8,
        "Stimpaks restore 40% of lost Health and RadAway removes 400 Rads over 8 seconds.",
    ),
    (
        PERK_MEDIC_03, "Medic03", 24, PERK_MEDIC_04, PERK_MEDIC_04, 50, 10,
        "Stimpaks restore 50% of lost Health and RadAway removes 500 Rads over 10 seconds.",
    ),
    (
        PERK_MEDIC_04, "Medic04", 36, PERK_MEDIC_01, None, 50, 5,
        "Stimpaks and RadAway heal and remove radiation twice as fast (50% HP / 500 Rads over 5 seconds).",
    ),
]

BOBBLEHEAD_MULT = 1.10


def pack_sub(tag: str, data: bytes) -> bytes:
    assert len(tag) == 4 and len(data) <= 0xFFFF
    return tag.encode("latin1") + struct.pack("<H", len(data)) + data


def pack_rec(sig: str, flags: int, fid: int, ver: int, payload: bytes) -> bytes:
    return sig.encode("latin1") + struct.pack("<IIIIHH", len(payload), flags, fid, 0, ver, 0) + payload


def pack_efit(mag: float, area: int, dur: int) -> bytes:
    return struct.pack("<fII", mag, area, dur)


def build_stimpak_alch() -> bytes:
    # Exact Fallout4.esm ALCH 0x00023736 subrecords, with unlocalized FULL and RestoreHealthStimpak 5.0%/s x 4s
    subs = [
        pack_sub("EDID", b"Stimpak\x00"),
        pack_sub("OBND", bytes.fromhex("fbfff3ff000006000b000200")),
        pack_sub("PTRN", bytes.fromhex("5e8d2400")),
        pack_sub("FULL", b"Stimpak\x00"),
        pack_sub("KSIZ", struct.pack("<I", 2)),
        pack_sub("KWDA", bytes.fromhex("3d4c1800eb4a0f00")),
        pack_sub("MODL", b"Props\\Stimpack01.nif\x00"),
        pack_sub(
            "MODT",
            bytes.fromhex(
                "0400000005000000000000000300000000000000fa74baa364647300b7d70ce1"
                "2318bcc064647300b7d70ce13df1692064647300b7d70ce1cde992d864647300"
                "1cdb88c5ce353c09646473001cdb88c5"
            ),
        ),
        pack_sub("YNAM", bytes.fromhex("479c2400")),
        pack_sub("DATA", bytes.fromhex("cdcccc3d")),
        pack_sub("ENIT", bytes.fromhex("30000000010001000000000000000000f2ba0200")),
        # Primary player heal effect: 5.0 %/s x 4s = 20%
        pack_sub("EFID", struct.pack("<I", MGEF_STIM_HEAL)),
        pack_sub("EFIT", pack_efit(BASE_STIM_RATE, 0, BASE_DUR_S)),
        # Preserved vanilla companion & limb-heal effects
        pack_sub("EFID", struct.pack("<I", MGEF_COMP_RADS)),
        pack_sub("EFIT", pack_efit(200.0, 0, 5)),
    ]
    for cond_mgef in (
        MGEF_COND_HEAD,
        MGEF_COND_LARM,
        MGEF_COND_LLEG,
        MGEF_COND_RARM,
        MGEF_COND_RLEG,
        MGEF_COND_TORSO,
    ):
        subs.extend([
            pack_sub("EFID", struct.pack("<I", cond_mgef)),
            pack_sub("EFIT", pack_efit(100.0, 0, 0)),
            pack_sub("CTDA", STIM_LIMB_CTDA),
        ])
    return pack_rec("ALCH", 0x20000000, ALCH_STIMPAK, 131, b"".join(subs))


def build_radaway_alch() -> bytes:
    # Exact Fallout4.esm ALCH 0x00023742 subrecords, with unlocalized FULL/DESC and RestoreRadsChem 50 Rads/s x 4s
    base_rads = int(BASE_RAD_RATE * BASE_DUR_S)
    subs = [
        pack_sub("EDID", b"RadAway\x00"),
        pack_sub("OBND", bytes.fromhex("f6fff9ff0000110008000500")),
        pack_sub("PTRN", bytes.fromhex("5bf41e00")),
        pack_sub("FULL", b"RadAway\x00"),
        pack_sub("KSIZ", struct.pack("<I", 3)),
        pack_sub("KWDA", bytes.fromhex("0b820700519f24007a9f2400")),
        pack_sub("MODL", b"Props\\RadAway.nif\x00"),
        pack_sub(
            "MODT",
            bytes.fromhex(
                "04000000040000000000000002000000000000000461221964647300b7d70ce1"
                "dd0d247a64647300b7d70ce1c3e4f19a64647300b7d70ce1cde992d864647300"
                "1cdb88c5"
            ),
        ),
        pack_sub("YNAM", bytes.fromhex("469c2400")),
        pack_sub("CUSD", bytes.fromhex("66370200")),
        pack_sub("DESC", f"Removes {base_rads} Rads.".encode("ascii") + b"\x00"),
        pack_sub("DATA", bytes.fromhex("cdcccc3d")),
        pack_sub("ENIT", bytes.fromhex("50000000010001000000000000000000f4ba0200")),
        # Primary rad removal effect: 50.0 Rads/s x 4s = 200 Rads (20%)
        pack_sub("EFID", struct.pack("<I", MGEF_RADAWAY)),
        pack_sub("EFIT", pack_efit(BASE_RAD_RATE, 0, BASE_DUR_S)),
        # Preserved vanilla Survival immunodeficiency description effect
        pack_sub("EFID", struct.pack("<I", MGEF_HC_IMMUNO)),
        pack_sub("EFIT", pack_efit(60.0, 0, 50)),
        pack_sub("CTDA", RAD_HC_CTDA),
    ]
    return pack_rec("ALCH", 0x20000000, ALCH_RADAWAY, 131, b"".join(subs))


def ctda_has_perk(perk_fid: int, equal_val: float) -> bytes:
    # HasPerk (0x01C0) == equal_val on Subject (runOn=0)
    return struct.pack(
        "<B3sfH2sIIIIi", 0x00, b"\x00\x00\x00", equal_val, 0x01C0, b"\x00\x00", perk_fid, 0, 0, 0, -1
    )


def ctda_has_keyword(kw_fid: int) -> bytes:
    # HasKeyword (0x02B5) == 1.0 on Spell/Effect tab (runOn=0)
    return struct.pack(
        "<B3sfH2sIIIIi", 0x00, b"\x00\x00\x00", 1.0, 0x02B5, b"\x00\x00", kw_fid, 0, 0, 0, -1
    )


def build_ep_entry(ep: int, prio: int, epfb_id: int, kw_fid: int, mult: float, gate_perk_fid: int | None) -> list[bytes]:
    subs = [
        pack_sub("PRKE", struct.pack("<BBB", 2, 0, prio)),
        pack_sub("DATA", struct.pack("<BBB", ep, FN_MULTIPLY, TAB_COUNT_SPELL)),
    ]
    if gate_perk_fid is not None:
        subs.append(pack_sub("PRKC", b"\x00"))
        subs.append(pack_sub("CTDA", ctda_has_perk(gate_perk_fid, 0.0)))
    subs.extend([
        pack_sub("PRKC", b"\x01"),
        pack_sub("CTDA", ctda_has_keyword(kw_fid)),
        pack_sub("EPFT", b"\x01"),
        pack_sub("EPFB", struct.pack("<H", epfb_id)),
        pack_sub("EPFD", struct.pack("<f", mult)),
        pack_sub("PRKF", b""),
    ])
    return subs


def build_medic_perk(
    fid: int, edid: str, min_lvl: int, next_fid: int, gate_perk_fid: int | None,
    target_pct: int, target_dur_s: int, desc: str,
) -> bytes:
    dur_mult = target_dur_s / float(BASE_DUR_S)
    mag_mult = (target_pct / target_dur_s) / BASE_STIM_RATE

    subs = [
        pack_sub("EDID", edid.encode("ascii") + b"\x00"),
        pack_sub("FULL", b"Medic\x00"),
        pack_sub("DESC", desc.encode("ascii") + b"\x00"),
        pack_sub("CTDA", MEDIC_CTDA),
        pack_sub("DATA", struct.pack("<BBBBB", 0, min_lvl, 4, 1, 0)),
        pack_sub("SNAM", MEDIC_SNAM),
        pack_sub("NNAM", struct.pack("<I", next_fid)),
    ]
    # Pure-AND entries (no OR flags): 2 for Duration + 2 for Magnitude (Stimpak & RadAway)
    subs.extend(build_ep_entry(EP_MOD_SPELL_DUR, 3, 0, KW_STIMPAK, dur_mult, gate_perk_fid))
    subs.extend(build_ep_entry(EP_MOD_SPELL_DUR, 2, 1, KW_RADAWAY, dur_mult, gate_perk_fid))
    subs.extend(build_ep_entry(EP_MOD_SPELL_MAG, 1, 2, KW_STIMPAK, mag_mult, gate_perk_fid))
    subs.extend(build_ep_entry(EP_MOD_SPELL_MAG, 0, 3, KW_RADAWAY, mag_mult, gate_perk_fid))
    return pack_rec("PERK", 0x00000000, fid, 131, b"".join(subs))


def build_bobblehead_perk() -> bytes:
    subs = [
        pack_sub("EDID", b"PerkBobbleheadMedicine\x00"),
        pack_sub("FULL", b"Medicine Bobblehead\x00"),
        pack_sub("DESC", b"Stimpaks permanently restore 10% more lost health.\x00"),
        pack_sub("DATA", struct.pack("<BBBBB", 0, 0, 1, 0, 1)),  # playable=0, hidden=1 (exact vanilla)
    ]
    subs.extend(build_ep_entry(EP_MOD_SPELL_MAG, 0, 0, KW_STIMPAK, BOBBLEHEAD_MULT, None))
    return pack_rec("PERK", 0x00000004, PERK_BOBBLE_MED, 131, b"".join(subs))


def main() -> None:
    alch_recs = [build_stimpak_alch(), build_radaway_alch()]
    alch_body = b"".join(alch_recs)
    alch_grup = b"GRUP" + struct.pack("<I4sIIHH", 24 + len(alch_body), b"ALCH", 0, 0, 0, 0) + alch_body

    perk_recs = [build_medic_perk(*spec) for spec in MEDIC_SPECS]
    perk_recs.append(build_bobblehead_perk())
    perk_body = b"".join(perk_recs)
    perk_grup = b"GRUP" + struct.pack("<I4sIIHH", 24 + len(perk_body), b"PERK", 0, 0, 0, 0) + perk_body

    num_records = (1 + len(alch_recs)) + (1 + len(perk_recs))
    tes4_subs = [
        pack_sub("HEDR", struct.pack("<fII", 0.95, num_records, 0x00000800)),
        pack_sub("CNAM", b"Neketek\x00"),
        pack_sub(
            "SNAM",
            b"Neketek Hardcore Health Rebalance - Medic & Base Chem Rebalance (20%/4s base Stimpak/RadAway; Medic 30/40/50/50% over 6/8/10/5s, lv 1/12/24/36, Bobblehead x1.10; ESL-flagged, zero scripts).\x00",
        ),
        pack_sub("MAST", b"Fallout4.esm\x00"),
        pack_sub("DATA", struct.pack("<Q", 0)),
        pack_sub("INTV", struct.pack("<I", 1)),
    ]
    tes4_rec = pack_rec("TES4", 0x00000200, 0x00000000, 131, b"".join(tes4_subs))

    OUT_ESP.write_bytes(tes4_rec + alch_grup + perk_grup)

    # Full binary self-verification
    raw = OUT_ESP.read_bytes()
    assert raw[:4] == b"TES4"
    t_sz, t_fl, _ = struct.unpack_from("<III", raw, 4)
    assert t_fl == 0x00000200, f"Expected ESL 0x0200, got 0x{t_fl:X}"

    # Verify ALCH GRUP
    pos = 24 + t_sz
    assert raw[pos:pos + 4] == b"GRUP"
    ag_sz = struct.unpack_from("<I", raw, pos + 4)[0]
    assert raw[pos + 8:pos + 12] == b"ALCH"
    ag_end = pos + ag_sz

    seen_alch = {}
    p = pos + 24
    while p < ag_end:
        assert raw[p:p + 4] == b"ALCH"
        rsz, rfl, rfid = struct.unpack_from("<III", raw, p + 4)
        assert rfl == 0x20000000, f"ALCH 0x{rfid:08X}: unexpected flags 0x{rfl:08X}"
        rec = raw[p + 24:p + 24 + rsz]
        p += 24 + rsz
        q = 0
        edid = full = desc = ""
        effects = []
        cur_efid = None
        while q < len(rec):
            st = rec[q:q + 4].decode("ascii")
            sl = struct.unpack_from("<H", rec, q + 4)[0]
            q += 6
            sd = rec[q:q + sl]
            q += sl
            if st == "EDID":
                edid = sd.rstrip(b"\x00").decode("ascii")
            elif st == "FULL":
                full = sd.rstrip(b"\x00").decode("ascii")
            elif st == "DESC":
                desc = sd.rstrip(b"\x00").decode("ascii")
            elif st == "EFID":
                cur_efid = struct.unpack("<I", sd)[0]
            elif st == "EFIT":
                mag, area, dur = struct.unpack("<fII", sd)
                effects.append((cur_efid, mag, area, dur))
                cur_efid = None
        assert q == len(rec)
        seen_alch[rfid] = (edid, full, desc, effects)
    assert p == ag_end
    assert set(seen_alch.keys()) == {ALCH_STIMPAK, ALCH_RADAWAY}

    s_edid, s_full, _, s_effs = seen_alch[ALCH_STIMPAK]
    assert s_edid == "Stimpak" and s_full == "Stimpak" and len(s_effs) == 8
    assert s_effs[0] == (MGEF_STIM_HEAL, BASE_STIM_RATE, 0, BASE_DUR_S)
    print(
        f"  ALCH 0x{ALCH_STIMPAK:08X} {s_edid:22s} | Base  | {s_effs[0][1]*s_effs[0][3]:5.1f}% Stim over {s_effs[0][3]:4.1f}s ({s_effs[0][1]:.2f}%/s, 8 effects)"
    )

    r_edid, r_full, r_desc, r_effs = seen_alch[ALCH_RADAWAY]
    assert r_edid == "RadAway" and r_full == "RadAway" and r_desc == "Removes 200 Rads." and len(r_effs) == 2
    assert r_effs[0] == (MGEF_RADAWAY, BASE_RAD_RATE, 0, BASE_DUR_S)
    print(
        f"  ALCH 0x{ALCH_RADAWAY:08X} {r_edid:22s} | Base  | {r_effs[0][1]*r_effs[0][3]:5.0f} Rads over {r_effs[0][3]:4.1f}s ({r_effs[0][1]:.1f} Rads/s, 2 effects)"
    )

    # Verify PERK GRUP
    pos = ag_end
    assert raw[pos:pos + 4] == b"GRUP"
    g_sz = struct.unpack_from("<I", raw, pos + 4)[0]
    assert raw[pos + 8:pos + 12] == b"PERK"
    g_end = pos + g_sz
    assert g_end == len(raw)

    seen = {}
    p = pos + 24
    while p < g_end:
        assert raw[p:p + 4] == b"PERK"
        rsz, rfl, rfid = struct.unpack_from("<III", raw, p + 4)
        rec = raw[p + 24:p + 24 + rsz]
        p += 24 + rsz
        q = 0
        edid = ""
        desc_str = ""
        perk_lvl = None
        entries = []
        cur_ep = None
        cur_fn = None
        cur_kw = None
        while q < len(rec):
            st = rec[q:q + 4].decode("ascii")
            sl = struct.unpack_from("<H", rec, q + 4)[0]
            q += 6
            sd = rec[q:q + sl]
            q += sl
            if st == "EDID":
                edid = sd.rstrip(b"\x00").decode("ascii")
            elif st == "DESC":
                desc_str = sd.rstrip(b"\x00").decode("ascii")
            elif st == "DATA" and sl == 5:
                perk_lvl = sd[1]
            elif st == "DATA" and sl == 3:
                cur_ep, cur_fn, _ = struct.unpack("<BBB", sd)
            elif st == "CTDA":
                op, _, _, fidx, _, p1, _, _, _, _ = struct.unpack("<B3sfH2sIIIIi", sd)
                assert (op & 0x01) == 0, f"{edid}: unexpected OR flag in CTDA"
                if fidx == 0x02B5:
                    cur_kw = p1
            elif st == "EPFD":
                val = struct.unpack("<f", sd)[0]
                entries.append((cur_ep, cur_fn, cur_kw, val))
        assert q == len(rec)
        seen[rfid] = (edid, perk_lvl, desc_str, entries)
    assert p == g_end

    expected_fids = {PERK_MEDIC_01, PERK_MEDIC_02, PERK_MEDIC_03, PERK_MEDIC_04, PERK_BOBBLE_MED}
    assert set(seen.keys()) == expected_fids

    # Verify exact math on each Medic rank
    for fid, edid, min_lvl, _, _, target_pct, target_dur_s, _ in MEDIC_SPECS:
        s_edid, s_lvl, s_desc, ents = seen[fid]
        assert s_edid == edid and s_lvl == min_lvl
        assert len(ents) == 4
        dur_stim = [v for ep, fn, kw, v in ents if ep == EP_MOD_SPELL_DUR and fn == FN_MULTIPLY and kw == KW_STIMPAK]
        dur_rad  = [v for ep, fn, kw, v in ents if ep == EP_MOD_SPELL_DUR and fn == FN_MULTIPLY and kw == KW_RADAWAY]
        mag_stim = [v for ep, fn, kw, v in ents if ep == EP_MOD_SPELL_MAG and fn == FN_MULTIPLY and kw == KW_STIMPAK]
        mag_rad  = [v for ep, fn, kw, v in ents if ep == EP_MOD_SPELL_MAG and fn == FN_MULTIPLY and kw == KW_RADAWAY]
        assert len(dur_stim) == len(dur_rad) == len(mag_stim) == len(mag_rad) == 1
        final_dur = float(BASE_DUR_S) * dur_stim[0]
        final_stim = (BASE_STIM_RATE * mag_stim[0]) * final_dur
        final_rad  = (BASE_RAD_RATE * mag_rad[0]) * (float(BASE_DUR_S) * dur_rad[0])
        assert abs(final_dur - target_dur_s) < 1e-4, f"{edid}: dur={final_dur}"
        assert abs(final_stim - target_pct) < 1e-3, f"{edid}: stim={final_stim}"
        assert abs(final_rad - target_pct * 10) < 1e-2, f"{edid}: rad={final_rad}"
        lvl_disp = 1 if s_lvl == 0 else s_lvl
        print(
            f"  PERK 0x{fid:08X} {edid:22s} | Lv {lvl_disp:2d} | {final_stim:5.1f}% Stim / {final_rad:5.0f} Rads over {final_dur:4.1f}s ({BASE_STIM_RATE*mag_stim[0]:.2f}%/s)"
        )

    b_edid, _, _, b_ents = seen[PERK_BOBBLE_MED]
    assert b_edid == "PerkBobbleheadMedicine" and len(b_ents) == 1
    assert b_ents[0][0] == EP_MOD_SPELL_MAG and b_ents[0][1] == FN_MULTIPLY and b_ents[0][2] == KW_STIMPAK
    assert abs(b_ents[0][3] - BOBBLEHEAD_MULT) < 1e-5
    print(f"  PERK 0x{PERK_BOBBLE_MED:08X} {b_edid:22s} | Stimpak mag x{b_ents[0][3]:.2f} (+10% at all ranks)")
    print(f"\nBuilt {OUT_ESP} ({len(raw):,d} bytes, ESL 0x0200, {len(seen_alch)} ALCH + {len(seen)} PERK)")
    print("ALL BINARY ESP ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
