"""
Purpose: List vanilla/DLC records of one signature (PERK, BPTD, MSTT, ...) with FormID, EditorID and subrecord tags.
         Replaces the old per-type extract_vanilla_*.py scripts; parses the ESMs on demand via src.common.vanilla.
Prereqs: Fallout 4 install (FO4_DATA_DIR, default D:\\Modding\\StockGame\\Fallout 4\\Data); nothing is cached to disk.
Outputs: Records to stdout only (text table, or JSON with --json).
Usage:   uv run analysis/extract/list_vanilla_records.py --label PERK [--esm Fallout4.esm] [--grep text] [--json]
"""

from __future__ import annotations

import argparse
import json
import sys

from src.common.vanilla import ESMS, GAME_DATA_DIR, vanilla_records


def decode_name(subs: list[tuple[str, bytes]]) -> str:
    """FULL as text when it is an inline string, else the localized string id."""
    full = next((d for t, d in subs if t == "FULL"), None)
    if full is None:
        return ""
    if len(full) == 4:
        return f"<string id {int.from_bytes(full, 'little'):08X}>"
    return full.rstrip(b"\x00").decode("latin1")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1].strip())
    parser.add_argument("--label", required=True, help="Record signature / top-level GRUP label, e.g. PERK")
    parser.add_argument("--esm", action="append", help=f"Restrict to one ESM (repeatable); choices: {', '.join(ESMS)}")
    parser.add_argument("--grep", help="Case-insensitive substring match on EDID, FormID or FULL text")
    parser.add_argument("--json", action="store_true", help="Emit JSON (subrecord payloads as hex)")
    args = parser.parse_args()

    wanted_esms = {e.lower() for e in args.esm} if args.esm else None
    needle = args.grep.lower() if args.grep else None
    rows = []
    for rec in vanilla_records(args.label.upper()):
        if wanted_esms and rec["esm"].lower() not in wanted_esms:
            continue
        name = decode_name(rec["subs"])
        if needle and needle not in f"{rec['edid']} {rec['fid']:08X} {name}".lower():
            continue
        rows.append((rec, name))

    if args.json:
        payload = [
            {
                "esm": rec["esm"],
                "formid": f"{rec['fid']:08X}",
                "edid": rec["edid"],
                "name": name,
                "flags": rec["flags"],
                "version": rec["ver"],
                "subs": [{"tag": t, "size": len(d), "hex": d.hex()} for t, d in rec["subs"]],
            }
            for rec, name in rows
        ]
        json.dump(payload, sys.stdout, indent=2)
        print()
    else:
        for rec, name in rows:
            tags = " ".join(sorted({t for t, _ in rec["subs"]}))
            print(f"{rec['esm']:16s} {rec['fid']:08X}  {rec['edid']:48s} {name}  [{tags}]")
        print(f"# {len(rows)} {args.label.upper()} record(s) from {GAME_DATA_DIR}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
