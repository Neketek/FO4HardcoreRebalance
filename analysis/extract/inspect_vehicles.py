"""
Purpose: Inspect all destructible vehicle MSTT records (and any MSTT carrying DAMC) across
         Fallout4.esm and DLC ESMs: DEST health, destruction stage thresholds (DSTD), and
         existing DAMC resistance entries.
Prereqs: Fallout 4 install (FO4_DATA_DIR, default D:\\Modding\\StockGame\\Fallout 4\\Data); read-only.
Outputs: Formatted vehicle DEST/DSTD/DAMC audit to stdout.
Usage:   uv run analysis/extract/inspect_vehicles.py
"""

from __future__ import annotations

import struct
import sys

from src.common.vanilla import vanilla_records

VEHICLE_PREFIXES = ("car", "vaulttecvan", "truck", "pickuptruck", "bus", "apc", "tank", "tractor", "van")

DMGT_NAMES = {
    0x00060A80: "dtElectrical",
    0x00060A81: "dtEnergy",
    0x00060A82: "dtFire",
    0x00060A83: "dtCryo",
    0x00060A84: "dtPoison",
    0x00060A85: "dtRadiation",
    0x00060A87: "dtPhysical",
}


def decode_dest(subs: list[tuple[str, bytes]]) -> tuple[int, int, list[tuple[int, int, int]]]:
    hp = 0
    stage_count = 0
    stages: list[tuple[int, int, int]] = []
    for tag, data in subs:
        if tag == "DEST" and len(data) >= 8:
            hp, stage_count = struct.unpack_from("<iB", data, 0)
        elif tag == "DSTD" and len(data) >= 4:
            # FO4 DSTD: health_pct (uint8), index (uint8), dmg_stage (uint8), flags (uint8)
            pct, idx, dmg_stage, flags = struct.unpack_from("<BBBB", data, 0)
            stages.append((pct, idx, flags))
    return hp, stage_count, stages


def decode_damc(subs: list[tuple[str, bytes]]) -> list[str]:
    out: list[str] = []
    for tag, data in subs:
        if tag != "DAMC":
            continue
        for off in range(0, len(data) - 7, 8):
            fid, val = struct.unpack_from("<II", data, off)
            out.append(f"{DMGT_NAMES.get(fid, f'0x{fid:08X}')}={val}")
    return out


def main() -> int:
    mstts = vanilla_records("MSTT")

    print("=== 1. DESTRUCTIBLE VEHICLE MSTT RECORDS (Vanilla + DLC) ===")
    veh = [
        r
        for r in mstts
        if any(t == "DEST" for t, _ in r["subs"]) and any(kw in r["edid"].lower() for kw in VEHICLE_PREFIXES)
    ]
    for r in sorted(veh, key=lambda x: (x["esm_idx"], x["edid"])):
        hp, cnt, stages = decode_dest(r["subs"])
        damc = decode_damc(r["subs"])
        stage_s = ", ".join(f"{pct}%(idx={idx},f=0x{fl:02x})" for pct, idx, fl in stages)
        damc_s = ", ".join(damc) if damc else "none"
        print(f"  {r['esm']:16s}|{r['fid']:08X} {r['edid']:42s} HP={hp:5d} stages={cnt} [{stage_s}] DAMC=[{damc_s}]")

    print(f"\nTotal matched destructible vehicle MSTTs: {len(veh)}")

    print("\n=== 2. ALL DESTRUCTIBLE MSTT RECORDS WITH HP >= 200 (not matched above) ===")
    matched_fids = {(r["esm"], r["fid"]) for r in veh}
    other_big = []
    for r in mstts:
        if (r["esm"], r["fid"]) in matched_fids or not any(t == "DEST" for t, _ in r["subs"]):
            continue
        hp, cnt, stages = decode_dest(r["subs"])
        if hp >= 200:
            other_big.append((r, hp, cnt, stages))
    for r, hp, cnt, stages in sorted(other_big, key=lambda x: (x[0]["esm_idx"], x[0]["edid"])):
        stage_s = ", ".join(f"{pct}%(idx={idx},f=0x{fl:02x})" for pct, idx, fl in stages)
        print(f"  {r['esm']:16s}|{r['fid']:08X} {r['edid']:42s} HP={hp:5d} stages={cnt} [{stage_s}]")

    print("\n=== 3. ALL VANILLA RECORDS WITH DAMC SUBRECORDS (MSTT/ACTI/CONT/STAT/FURN/DOOR) ===")
    for sig in ("MSTT", "ACTI", "CONT", "STAT", "FURN", "DOOR"):
        recs = vanilla_records(sig)
        with_damc = [r for r in recs if any(t == "DAMC" for t, _ in r["subs"])]
        print(f"  {sig}: {len(with_damc)} record(s)")
        for r in with_damc[:15]:
            hp, _, _ = decode_dest(r["subs"])
            damc = decode_damc(r["subs"])
            print(f"    {r['esm']:16s}|{r['fid']:08X} {r['edid']:42s} HP={hp:5d} DAMC=[{', '.join(damc)}]")

    return 0


if __name__ == "__main__":
    sys.exit(main())
