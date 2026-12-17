"""
Purpose: Audit all Vanilla + DLC Fallout 4 ARMO records with DR/ER against NDTR's BipedSlot
         mapping (constants.h / armor_eval.cpp) to find unmapped biped slots, leaked armor DR/ER,
         and special race/PA slot layouts.
Prereqs: Fallout 4 install (FO4_DATA_DIR, default D:\\Modding\\StockGame\\Fallout 4\\Data); read-only.
Outputs: Summary of slot bit usage and any ARMO records with unmapped or unusual slots to stdout.
Usage:   uv run analysis/validate/audit_armor_slots.py
"""

from __future__ import annotations

from collections import Counter
import struct
import sys

from src.common.vanilla import vanilla_records

SLOT_NAMES = {
    30: "30:HairTop",
    31: "31:HairLong",
    32: "32:Head",
    33: "33:Body",
    34: "34:LHand",
    35: "35:RHand",
    36: "36:[U]Torso",
    37: "37:[U]LArm",
    38: "38:[U]RArm",
    39: "39:[U]LLeg",
    40: "40:[U]RLeg",
    41: "41:[A]Torso",
    42: "42:[A]LArm",
    43: "43:[A]RArm",
    44: "44:[A]LLeg",
    45: "45:[A]RLeg",
    46: "46:Headband",
    47: "47:Eyes",
    48: "48:Beard",
    49: "49:Mouth",
    50: "50:Neck",
    51: "51:Ring",
    52: "52:Scalp",
    53: "53:Decap",
    54: "54:Unnamed",
    55: "55:Unnamed",
    56: "56:Unnamed",
    57: "57:Unnamed",
    58: "58:Unnamed",
    59: "59:Shield",
    60: "60:Pipboy",
    61: "61:FX",
}


def slot_bit(editor_slot: int) -> int:
    return 1 << (editor_slot - 30)


MASK_HEAD = (
    slot_bit(30)
    | slot_bit(31)
    | slot_bit(32)
    | slot_bit(46)
    | slot_bit(47)
    | slot_bit(48)
    | slot_bit(49)
    | slot_bit(50)
)
MASK_BODY = slot_bit(33)
MASK_TORSO = slot_bit(41)
MASK_LARM = slot_bit(34) | slot_bit(42)
MASK_RARM = slot_bit(35) | slot_bit(43)
MASK_LLEG = slot_bit(44)
MASK_RLEG = slot_bit(45)
MASK_EXPLICIT = MASK_HEAD | MASK_TORSO | MASK_LARM | MASK_RARM | MASK_LLEG | MASK_RLEG
MASK_ALL_NDTR = MASK_BODY | MASK_EXPLICIT


def decode_slots(mask: int) -> str:
    return ", ".join(SLOT_NAMES.get(30 + b, f"{30 + b}") for b in range(32) if mask & (1 << b))


def decode_armo(rec: dict) -> tuple[int, int, int, int, int]:
    """Returns (bod2_slots, rating_dr, energy_er, health, race_fid)."""
    bod2 = 0
    rating = 0
    er = 0
    health = 0
    race = 0
    for tag, data in rec["subs"]:
        if tag == "BOD2" and len(data) >= 4:
            bod2 = struct.unpack_from("<I", data, 0)[0]
        elif tag == "FNAM" and len(data) >= 2:
            rating = struct.unpack_from("<H", data, 0)[0]
        elif tag == "DATA" and len(data) >= 12:
            _val, _weight, health = struct.unpack_from("<IfI", data, 0)
        elif tag == "DAMA":
            for off in range(0, len(data) - 7, 8):
                fid, amt = struct.unpack_from("<II", data, off)
                if fid == 0x00060A81:
                    er += amt
        elif tag == "RNAM" and len(data) == 4:
            race = struct.unpack("<I", data)[0]
    return bod2, rating, er, health, race


def main() -> int:
    armos = vanilla_records("ARMO")
    slot_counts: Counter[int] = Counter()
    unmapped_with_resist: list[tuple[dict, int, int, int, int]] = []
    underarmor_u_slots: list[tuple[dict, int, int, int, int]] = []
    extra_slots_only: list[tuple[dict, int, int, int, int]] = []

    mask_u = slot_bit(36) | slot_bit(37) | slot_bit(38) | slot_bit(39) | slot_bit(40)

    for rec in armos:
        bod2, dr, er, hp, race = decode_armo(rec)
        if dr == 0 and er == 0 and hp == 0:
            continue
        for b in range(32):
            if bod2 & (1 << b):
                slot_counts[30 + b] += 1
        if (bod2 & MASK_ALL_NDTR) == 0:
            unmapped_with_resist.append((rec, bod2, dr, er, hp))
        if bod2 & mask_u:
            underarmor_u_slots.append((rec, bod2, dr, er, hp))
        if bod2 & ~(MASK_ALL_NDTR | mask_u):
            extra_slots_only.append((rec, bod2, dr, er, hp))

    print("=== 1. BIPED SLOT USAGE ACROSS ALL ARMO WITH DR/ER/HP ===")
    for slot in sorted(slot_counts):
        mapped = "MAPPED" if (slot_bit(slot) & MASK_ALL_NDTR) else "UNMAPPED"
        print(f"  {SLOT_NAMES.get(slot, str(slot)):14s} : {slot_counts[slot]:4d}  [{mapped}]")

    def fmt_row(rec: dict, bod2: int, dr: int, er: int, hp: int) -> str:
        return (
            f"  {rec['esm']:16s}|{rec['fid']:08X} {rec['edid']:40s} "
            f"DR={dr:4d} ER={er:4d} HP={hp:4d} slots=[{decode_slots(bod2)}]"
        )

    print(f"\n=== 2. ARMO WITH DR/ER/HP BUT 0 MATCHED NDTR SLOTS ({len(unmapped_with_resist)}) ===")
    for rec, bod2, dr, er, hp in unmapped_with_resist[:60]:
        print(fmt_row(rec, bod2, dr, er, hp))

    print(f"\n=== 3. ARMO USING [U] UNDERARMOR SLOTS 36-40 ({len(underarmor_u_slots)}) ===")
    for rec, bod2, dr, er, hp in underarmor_u_slots[:60]:
        print(fmt_row(rec, bod2, dr, er, hp))

    print(f"\n=== 4. ARMO USING SLOTS OUTSIDE 30-50 ({len(extra_slots_only)}) ===")
    for rec, bod2, dr, er, hp in extra_slots_only[:60]:
        print(fmt_row(rec, bod2, dr, er, hp))

    neck_body = [
        (rec, *decode_armo(rec)[:4])
        for rec in armos
        if (decode_armo(rec)[0] & slot_bit(50)) and (decode_armo(rec)[0] & slot_bit(33))
    ]
    print(f"\n=== 5. ARMO WITH BOTH 33:Body AND 50:Neck ({len(neck_body)}) ===")
    for rec, bod2, dr, er, hp in neck_body[:40]:
        if dr > 0 or er > 0:
            print(fmt_row(rec, bod2, dr, er, hp))

    neck_only = [
        (rec, *decode_armo(rec)[:4])
        for rec in armos
        if (decode_armo(rec)[0] & slot_bit(50)) and not (decode_armo(rec)[0] & slot_bit(33))
    ]
    print(f"\n=== 6. ARMO WITH 50:Neck AND NO 33:Body ({len(neck_only)}) ===")
    for rec, bod2, dr, er, hp in neck_only[:40]:
        if dr > 0 or er > 0:
            print(fmt_row(rec, bod2, dr, er, hp))

    hands_no_a_slots = [
        (rec, *decode_armo(rec)[:4])
        for rec in armos
        if (decode_armo(rec)[0] & (slot_bit(34) | slot_bit(35)))
        and not (decode_armo(rec)[0] & (slot_bit(41) | slot_bit(42) | slot_bit(43) | slot_bit(44) | slot_bit(45)))
    ]
    print(f"\n=== 7. ARMO WITH 34/35:Hand AND NO 41-45:[A] SLOTS ({len(hands_no_a_slots)}) ===")
    for rec, bod2, dr, er, hp in hands_no_a_slots[:40]:
        if dr > 0 or er > 0:
            print(fmt_row(rec, bod2, dr, er, hp))

    prps_resist = []
    dama_phys = []
    for rec in armos:
        for tag, data in rec["subs"]:
            if tag == "PRPS":
                for off in range(0, len(data) - 7, 8):
                    fid, val = struct.unpack_from("<If", data, off)
                    if fid in (0x000002E3, 0x000002EB) and val != 0:
                        prps_resist.append((rec, fid, val))
            elif tag == "DAMA":
                for off in range(0, len(data) - 7, 8):
                    fid, amt = struct.unpack_from("<II", data, off)
                    if fid == 0x00060A87 and amt != 0:
                        dama_phys.append((rec, amt))
    print(f"\n=== 8. ARMO WITH DR/ER IN PRPS ({len(prps_resist)}) OR dtPhysical IN DAMA ({len(dama_phys)}) ===")
    for rec, fid, val in prps_resist[:20]:
        print(f"  PRPS {rec['esm']:16s}|{rec['fid']:08X} {rec['edid']:40s} av=0x{fid:08X} val={val:g}")
    for rec, amt in dama_phys[:20]:
        print(f"  DAMA {rec['esm']:16s}|{rec['fid']:08X} {rec['edid']:40s} dtPhysical={amt}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
