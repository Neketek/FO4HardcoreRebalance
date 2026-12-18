"""
Purpose: Inspect BPTD body part names, skeleton nodes, damage multipliers, and LIMB_ENUM
         partType values for HumanBodyPartData, PowerArmorBodyPartData, and Turret BPTDs.
Prereqs: Fallout 4 install (FO4_DATA_DIR, default D:\\Modding\\StockGame\\Fallout 4\\Data); read-only.
Outputs: Formatted table of body parts and LIMB_ENUM indices to stdout.
Usage:   uv run analysis/extract/inspect_bptd_limbs.py
"""

from __future__ import annotations

import struct
import sys

from src.common.strings import localized_string
from src.common.vanilla import vanilla_records

TARGETS = ("HumanBodyPartData", "PowerArmorBodyPartData", "DefaultBodyPartData", "TurretTripodBodyPartData")


def main() -> int:
    seen_types: dict[int, set[str]] = {}
    for rec in vanilla_records("BPTD"):
        is_target = rec["edid"] in TARGETS
        if is_target:
            print(f"=== {rec['esm']}|{rec['fid']:08X} {rec['edid']} ===")
        part_name = ""
        node_name = ""
        for tag, data in rec["subs"]:
            if tag == "BPTN":
                if len(data) == 4:
                    part_name = localized_string(rec["esm"], struct.unpack("<I", data)[0])
                else:
                    part_name = data.rstrip(b"\0").decode("latin1")
            elif tag == "BPNN":
                node_name = data.rstrip(b"\0").decode("latin1")
            elif tag == "BPND":
                dmg_mult, _, av_fid = struct.unpack_from("<fII", data, 0)
                flags = data[64]
                part_type = data[65]
                pa_av = struct.unpack_from("<I", data, 87)[0] if len(data) >= 91 else 0
                seen_types.setdefault(part_type, set()).add(f"{rec['edid']}:{part_name}({node_name})")
                if is_target:
                    print(
                        f"  partType={part_type:2d} (0x{part_type:02X})  dmgMult={dmg_mult:4.2f}  "
                        f"flags=0x{flags:02X}  av=0x{av_fid:08X}  paAV=0x{pa_av:08X}  "
                        f"BPTN={part_name!r:18s}  BPNN={node_name!r}"
                    )
        if is_target:
            print()

    print("=== ALL DISTINCT BPND partType VALUES ACROSS ALL VANILLA + DLC BPTDs ===")
    for pt in sorted(seen_types):
        samples = sorted(seen_types[pt])
        preview = ", ".join(samples[:6]) + (f" (+{len(samples) - 6} more)" if len(samples) > 6 else "")
        print(f"  partType={pt:2d} (0x{pt:02X}): {preview}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
