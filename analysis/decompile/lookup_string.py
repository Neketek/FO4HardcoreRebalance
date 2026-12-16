"""
Purpose: Look up localized string IDs (FULL/DESC/... string ids in localized plugins) in the game's .STRINGS /
         .DLSTRINGS / .ILSTRINGS tables, read from loose Data/Strings or from the game's BA2 archives.
Prereqs: Fallout 4 install (FO4_DATA_DIR, default D:\\Modding\\StockGame\\Fallout 4\\Data); nothing is written to disk.
Outputs: "<id> [<table>] <text>" lines to stdout.
Usage:   uv run analysis/decompile/lookup_string.py 0001F669 00012345 [--plugin Fallout4] [--lang en] [--table strings]
         uv run analysis/decompile/lookup_string.py --grep "Plasma" [--table all]
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from src.common.strings import TABLES, load_table, parse_table
from src.common.vanilla import GAME_DATA_DIR


def main() -> int:
    parser = argparse.ArgumentParser(description="Look up localized string IDs in the game's string tables.")
    parser.add_argument("ids", nargs="*", help="Hex string IDs")
    parser.add_argument("--grep", help="Case-insensitive text search instead of ID lookup")
    parser.add_argument("--plugin", default="Fallout4", help="String table plugin prefix (default Fallout4)")
    parser.add_argument("--lang", default="en", help="Language suffix (default en)")
    parser.add_argument("--table", default="all", choices=[*TABLES, "all"], help="Table to search (default all)")
    parser.add_argument(
        "--ba2", type=Path, default=None, help=f"BA2 to read from (default: Interface/Main under {GAME_DATA_DIR})"
    )
    args = parser.parse_args()
    if not args.ids and not args.grep:
        parser.error("give string IDs or --grep")

    wanted = {int(i, 16) for i in args.ids}
    needle = args.grep.lower() if args.grep else None
    found = 0
    for table in TABLES if args.table == "all" else [args.table]:
        data = load_table(args.plugin, args.lang, table, args.ba2)
        if data is None:
            print(f"# {args.plugin}_{args.lang}.{TABLES[table]} not found (loose or in BA2)", file=sys.stderr)
            continue
        for sid, text in parse_table(data, table).items():
            if (wanted and sid in wanted) or (needle and needle in text.lower()):
                print(f"{sid:08X} [{table}] {text!r}")
                found += 1
    return 0 if found else 1


if __name__ == "__main__":
    sys.exit(main())
