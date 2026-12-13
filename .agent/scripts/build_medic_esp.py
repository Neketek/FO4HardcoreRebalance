"""
Purpose: Rebuild and binary-verify NeketekHardcoreHealthRebalance_Opt_Perk_Medic.esp (rebalances Medic ranks 1-4 to 35%/45%/50%/55% Stimpak & RadAway over 6s/8s/9s/10s with reduced level requirements 1/12/24/36, and updates PerkBobbleheadMedicine to a clean x1.10 multiplier; ESL 0x0200, zero scripts).
Prereqs: None (self-contained; exact Fallout4.esm FormIDs and vanilla subrecord bytes embedded).
Outputs: <mod_root>/NeketekHardcoreHealthRebalance_Opt_Perk_Medic.esp
Usage:   python -B .agent/scripts/build_medic_esp.py
"""
from pathlib import Path
import struct

MOD_DIR = Path(__file__).resolve().parents[2]
OUT_ESP = MOD_DIR / "NeketekHardcoreHealthRebalance_Opt_Perk_Medic.esp"

# Exact Fallout4.esm FormIDs (verified directly from Fallout4.esm)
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

# Base Stimpak: 6.0 %/s x 5s = 30%; Base RadAway: 60.0 Rads/s x 5s = 300 Rads (30%)
# Each rank: (fid, edid, min_lvl, next_fid, gate_perk_fid, target_pct, target_dur_s, desc)
MEDIC_SPECS = [
    (
        PERK_MEDIC_01, "Medic01", 0, PERK_MEDIC_02, PERK_MEDIC_02, 35, 6,
        "Stimpaks restore 35% of lost Health and RadAway removes 35% of radiation over 6 seconds.",
    ),
    (
        PERK_MEDIC_02, "Medic02", 12, PERK_MEDIC_03, PERK_MEDIC_03, 45, 8,
        "Stimpaks restore 45% of lost Health and RadAway removes 45% of radiation over 8 seconds.",
    ),
    (
        PERK_MEDIC_03, "Medic03", 24, PERK_MEDIC_04, PERK_MEDIC_04, 50, 9,
        "Stimpaks restore 50% of lost Health and RadAway removes 50% of radiation over 9 seconds.",
    ),
    (
        PERK_MEDIC_04, "Medic04", 36, PERK_MEDIC_01, None, 55, 10,
        "Stimpaks restore 55% of lost Health and RadAway removes 55% of radiation over 10 seconds.",
    ),
]

BOBBLEHEAD_MULT = 1.10


def pack_sub(tag: str, data: bytes) -> bytes:
    assert len(tag) == 4 and len(data) <= 0xFFFF
    return tag.encode("latin1") + struct.pack("<H", len(data)) + data


def pack_rec(sig: str, flags: int, fid: int, ver: int, payload: bytes) -> bytes:
    return sig.encode("latin1") + struct.pack("<IIIIHH", len(payload), flags, fid, 0, ver, 0) + payload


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
    dur_mult = target_dur_s / 5.0
    mag_mult = (target_pct / target_dur_s) / 6.0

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
    perk_recs = [build_medic_perk(*spec) for spec in MEDIC_SPECS]
    perk_recs.append(build_bobblehead_perk())

    perk_body = b"".join(perk_recs)
    perk_grup = b"GRUP" + struct.pack("<I4sIIHH", 24 + len(perk_body), b"PERK", 0, 0, 0, 0) + perk_body

    num_records = 1 + len(perk_recs)
    tes4_subs = [
        pack_sub("HEDR", struct.pack("<fII", 0.95, num_records, 0x00000800)),
        pack_sub("CNAM", b"Neketek\x00"),
        pack_sub(
            "SNAM",
            b"Neketek Hardcore Health Rebalance - Medic Perk Rebalance (35/45/50/55% over 6/8/9/10s, lv 1/12/24/36, Bobblehead x1.10; ESL-flagged, zero scripts).\x00",
        ),
        pack_sub("MAST", b"Fallout4.esm\x00"),
        pack_sub("DATA", struct.pack("<Q", 0)),
        pack_sub("INTV", struct.pack("<I", 1)),
    ]
    tes4_rec = pack_rec("TES4", 0x00000200, 0x00000000, 131, b"".join(tes4_subs))

    OUT_ESP.write_bytes(tes4_rec + perk_grup)

    # Full binary self-verification
    raw = OUT_ESP.read_bytes()
    assert raw[:4] == b"TES4"
    t_sz, t_fl, _ = struct.unpack_from("<III", raw, 4)
    assert t_fl == 0x00000200, f"Expected ESL 0x0200, got 0x{t_fl:X}"

    pos = 24 + t_sz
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
        final_dur = 5.0 * dur_stim[0]
        final_stim = (6.0 * mag_stim[0]) * final_dur
        final_rad  = (60.0 * mag_rad[0]) * (5.0 * dur_rad[0])
        assert abs(final_dur - target_dur_s) < 1e-4, f"{edid}: dur={final_dur}"
        assert abs(final_stim - target_pct) < 1e-3, f"{edid}: stim={final_stim}"
        assert abs(final_rad - target_pct * 10) < 1e-2, f"{edid}: rad={final_rad}"
        lvl_disp = 1 if s_lvl == 0 else s_lvl
        print(
            f"  PERK 0x{fid:08X} {edid:22s} | Lv {lvl_disp:2d} | {final_stim:5.1f}% Stim / {final_rad:5.0f} Rads over {final_dur:4.1f}s ({6.0*mag_stim[0]:.2f}%/s)"
        )

    b_edid, _, _, b_ents = seen[PERK_BOBBLE_MED]
    assert b_edid == "PerkBobbleheadMedicine" and len(b_ents) == 1
    assert b_ents[0][0] == EP_MOD_SPELL_MAG and b_ents[0][1] == FN_MULTIPLY and b_ents[0][2] == KW_STIMPAK
    assert abs(b_ents[0][3] - BOBBLEHEAD_MULT) < 1e-5
    print(f"  PERK 0x{PERK_BOBBLE_MED:08X} {b_edid:22s} | Stimpak mag x{b_ents[0][3]:.2f} (+10% at all ranks)")
    print(f"\nBuilt {OUT_ESP} ({len(raw):,d} bytes, ESL 0x0200, {len(seen)} PERK)")
    print("ALL BINARY ESP ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
