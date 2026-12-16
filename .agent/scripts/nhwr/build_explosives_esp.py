"""
Purpose: Rebuild and binary-verify NHWR_Core_Explosives.esp (scales Energy ENCH records for Plasma Grenade/Mine [0x002458BF] and Pulse Grenade/Mine [0x00246087] to match NHWR's Frag Grenade anchor from balance.yml; ESL 0x0200, zero scripts).
Prereqs: Root balance.yml loaded via src.common.balance (run via `uv run` from monorepo root).
Outputs: <mod_root>/NHWR_Core_Explosives.esp
Usage:   uv run .agent/scripts/nhwr/build_explosives_esp.py
"""
from pathlib import Path
import struct

from src.common.balance import (
    DEFAULT_FRAG_HP_REL,
    DEFAULT_HUMAN_HEALTH_MAX,
    DEFAULT_ROUND_STEP,
    round_value,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
MOD_DIR = REPO_ROOT / "mods" / "NeketekHardcoreWeaponRebalance"
OUT_ESP = MOD_DIR / "NHWR_Core_Explosives.esp"

# Exact Fallout4.esm FormIDs & ENIT bytes (verified directly from Fallout4.esm)
ENCH_PLASMA_ENERGY = 0x002458BF  # EnchPlasmaGrenadeEnergyDmg (EITM on plasmaGrenadeExplosion 0x0017B3B2)
ENCH_PULSE_ENERGY  = 0x00246087  # EnchPulseGrenadeEnergyDmg (EITM on pulseGrenadeExplosion 0x0015B07E)
MGEF_PLASMA_ENERGY = 0x002458BD  # dtPlasmaEffectChanceAlways

VANILLA_OBND = bytes(12)
VANILLA_ENIT = bytes.fromhex(
    "000000000000000001000000000000000100000006000000000000000000000000000000"
)

FRAG_DAMAGE = round_value(DEFAULT_HUMAN_HEALTH_MAX * DEFAULT_FRAG_HP_REL, DEFAULT_ROUND_STEP)

# (fid, edid, frag_rel, full_name)
ENCH_SPECS = [
    (ENCH_PLASMA_ENERGY, "EnchPlasmaGrenadeEnergyDmg", 1.00, "Energy Dmg"),
    (ENCH_PULSE_ENERGY,  "EnchPulseGrenadeEnergyDmg",  1.00, "Energy Dmg"),
]


def pack_sub(tag: str, data: bytes) -> bytes:
    assert len(tag) == 4 and len(data) <= 0xFFFF
    return tag.encode("latin1") + struct.pack("<H", len(data)) + data


def pack_rec(sig: str, flags: int, fid: int, ver: int, payload: bytes) -> bytes:
    return sig.encode("latin1") + struct.pack("<IIIIHH", len(payload), flags, fid, 0, ver, 0) + payload


def build_energy_ench(fid: int, edid: str, energy_dmg: int, full_name: str) -> bytes:
    subs = [
        pack_sub("EDID", edid.encode("ascii") + b"\x00"),
        pack_sub("OBND", VANILLA_OBND),
        pack_sub("FULL", full_name.encode("ascii") + b"\x00"),
        pack_sub("ENIT", VANILLA_ENIT),
        pack_sub("EFID", struct.pack("<I", MGEF_PLASMA_ENERGY)),
        pack_sub("EFIT", struct.pack("<fII", float(energy_dmg), 0, 1)),
    ]
    return pack_rec("ENCH", 0x00000000, fid, 131, b"".join(subs))


def main() -> None:
    targets = [
        (fid, edid, round_value(FRAG_DAMAGE * frag_rel, DEFAULT_ROUND_STEP), full_name)
        for fid, edid, frag_rel, full_name in ENCH_SPECS
    ]
    ench_recs = [build_energy_ench(fid, edid, dmg, full_name) for fid, edid, dmg, full_name in targets]
    ench_body = b"".join(ench_recs)
    ench_grup = b"GRUP" + struct.pack("<I4sIIHH", 24 + len(ench_body), b"ENCH", 0, 0, 0, 0) + ench_body

    num_records = 1 + len(ench_recs)
    tes4_subs = [
        pack_sub("HEDR", struct.pack("<fII", 0.95, num_records, 0x00000800)),
        pack_sub("CNAM", b"Neketek\x00"),
        pack_sub(
            "SNAM",
            f"Neketek Hardcore Weapon Rebalance - Core Explosives Energy ENCH overrides (Plasma & Pulse Grenade/Mine {FRAG_DAMAGE} Energy; ESL-flagged, zero scripts).".encode("ascii") + b"\x00",
        ),
        pack_sub("MAST", b"Fallout4.esm\x00"),
        pack_sub("DATA", struct.pack("<Q", 0)),
        pack_sub("INTV", struct.pack("<I", 1)),
    ]
    tes4_rec = pack_rec("TES4", 0x00000200, 0x00000000, 131, b"".join(tes4_subs))

    OUT_ESP.write_bytes(tes4_rec + ench_grup)

    # Full binary self-verification
    raw = OUT_ESP.read_bytes()
    assert raw[:4] == b"TES4"
    t_sz, t_fl, _ = struct.unpack_from("<III", raw, 4)
    assert t_fl == 0x00000200, f"Expected ESL 0x0200, got 0x{t_fl:X}"

    pos = 24 + t_sz
    assert raw[pos:pos + 4] == b"GRUP"
    g_sz = struct.unpack_from("<I", raw, pos + 4)[0]
    assert raw[pos + 8:pos + 12] == b"ENCH"
    g_end = pos + g_sz
    assert g_end == len(raw)

    seen = {}
    p = pos + 24
    while p < g_end:
        assert raw[p:p + 4] == b"ENCH"
        rsz, rfl, rfid = struct.unpack_from("<III", raw, p + 4)
        assert rfl == 0x00000000
        rec = raw[p + 24:p + 24 + rsz]
        p += 24 + rsz
        q = 0
        edid = full = ""
        enit = b""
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
            elif st == "ENIT":
                enit = sd
            elif st == "EFID":
                cur_efid = struct.unpack("<I", sd)[0]
            elif st == "EFIT":
                mag, area, dur = struct.unpack("<fII", sd)
                effects.append((cur_efid, mag, area, dur))
                cur_efid = None
        assert q == len(rec)
        seen[rfid] = (edid, full, enit, effects)
    assert p == g_end
    assert set(seen.keys()) == {ENCH_PLASMA_ENERGY, ENCH_PULSE_ENERGY}

    for fid, edid, dmg, full_name in targets:
        s_edid, s_full, s_enit, s_effs = seen[fid]
        assert s_edid == edid and s_full == full_name and s_enit == VANILLA_ENIT
        assert s_effs == [(MGEF_PLASMA_ENERGY, float(dmg), 0, 1)]
        print(f"  ENCH 0x{fid:08X} {s_edid:28s} | {s_effs[0][1]:5.1f} Energy (MGEF 0x{MGEF_PLASMA_ENERGY:08X}, dur={s_effs[0][3]}s)")

    print(f"\nBuilt {OUT_ESP} ({len(raw):,d} bytes, ESL 0x0200, {len(seen)} ENCH)")
    print("ALL BINARY ESP ASSERTIONS PASSED!")


if __name__ == "__main__":
    main()
