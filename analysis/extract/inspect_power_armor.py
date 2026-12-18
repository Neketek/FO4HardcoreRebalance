"""
Purpose: Inspect Power Armor GMSTs, ARMO piece base stats (DR/ER/Health), and model-tier OMODs
         across Fallout4.esm and DLC ESMs to guide Power Armor DT and durability balance.
Prereqs: Fallout 4 install (FO4_DATA_DIR, default D:\\Modding\\StockGame\\Fallout 4\\Data); read-only.
Outputs: Formatted Power Armor GMST, ARMO, and OMOD tables to stdout.
Usage:   uv run analysis/extract/inspect_power_armor.py
"""

from __future__ import annotations

import struct
import sys

from src.common.vanilla import vanilla_records

KW_ARMOR_TYPE_POWER = 0x0004D8A1
DMGT_ENERGY = 0x00060A81
SLOT_KWS = {
    0x00182CD5: "Helm",
    0x0018DFCE: "Torso",
    0x0018DFC6: "Arm",
    0x0018DFCD: "Leg",
}


def decode_gmst(edid: str, subs: list[tuple[str, bytes]]) -> str:
    data = next((d for t, d in subs if t == "DATA"), b"")
    if not data:
        return "<empty>"
    if edid.startswith("f") and len(data) == 4:
        return f"{struct.unpack('<f', data)[0]:.4g}"
    if edid.startswith("i") and len(data) == 4:
        return str(struct.unpack("<i", data)[0])
    if edid.startswith("b") and len(data) == 4:
        return str(struct.unpack("<I", data)[0] != 0)
    return data.hex()


def decode_armo(subs: list[tuple[str, bytes]]) -> tuple[set[int], int, int, int, float]:
    kws: set[int] = set()
    dr = 0
    er = 0
    health = 0
    weight = 0.0
    for tag, data in subs:
        if tag == "KWDA":
            for off in range(0, len(data) - 3, 4):
                kws.add(struct.unpack_from("<I", data, off)[0])
        elif tag == "DATA" and len(data) >= 12:
            # FO4 ARMO DATA: value (int32), weight (float32), health (uint32)
            _val, weight, health = struct.unpack_from("<ifI", data, 0)
        elif tag == "FNAM" and len(data) >= 2:
            # FO4 ARMO FNAM: armorRating (uint16), ...
            dr = struct.unpack_from("<H", data, 0)[0]
        elif tag == "DAMA":
            for off in range(0, len(data) - 7, 8):
                fid, val = struct.unpack_from("<II", data, off)
                if fid == DMGT_ENERGY:
                    er += val
    return kws, dr, er, health, weight


def main() -> int:
    print("=== 1. POWER ARMOR & ARMOR DURABILITY GMSTs ===")
    gmsts = vanilla_records("GMST")
    for rec in sorted(gmsts, key=lambda r: r["edid"].lower()):
        el = rec["edid"].lower()
        if any(tok in el for tok in ("powerarmor", "armor", "durab")):
            if rec["edid"][:1] in ("f", "i", "b"):
                val = decode_gmst(rec["edid"], rec["subs"])
                print(f"  {rec['esm']:16s}|{rec['fid']:08X}  {rec['edid']:46s} = {val}")

    print("\n=== 2. POWER ARMOR ARMO PIECES (ArmorTypePower) ===")
    armos = vanilla_records("ARMO")
    pa_rows = []
    for rec in armos:
        kws, dr, er, health, weight = decode_armo(rec["subs"])
        if KW_ARMOR_TYPE_POWER not in kws:
            continue
        slot = next((name for kw, name in SLOT_KWS.items() if kw in kws), "Other")
        pa_rows.append((rec, slot, dr, er, health, weight))

    for rec, slot, dr, er, health, weight in sorted(pa_rows, key=lambda x: (x[0]["esm_idx"], x[0]["edid"])):
        print(
            f"  {rec['esm']:16s}|{rec['fid']:08X}  {slot:5s}  "
            f"{rec['edid']:44s}  DR={dr:3d}  ER={er:3d}  HP={health:4d}  Wt={weight:5.1f}"
        )
    print(f"# {len(pa_rows)} Power Armor ARMO record(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
