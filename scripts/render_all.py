#!/usr/bin/env python3
"""Render all RobCo Patcher INI files across the monorepo.

Usage:
  uv run scripts/render_all.py
  uv run scripts/render_all.py --check
  uv run scripts/render_all.py --mod NHWR NHWRP
  uv run scripts/render_all.py --only npcs ammo
"""

from __future__ import annotations

import argparse
import sys

from src.common.paths import resolve_mods
from src.common.robco import render_mods


def main() -> None:
    parser = argparse.ArgumentParser(description="Render all RobCo Patcher INI files across monorepo mods.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify all rendered INIs on disk match templates/configs without writing.",
    )
    parser.add_argument(
        "--mod",
        nargs="+",
        default=None,
        help="Optional mod filter(s): folder slug, abbreviation (NHHR/NHWR/NHWRP), or full mod_name.",
    )
    parser.add_argument(
        "--only",
        nargs="+",
        default=None,
        help="Optional patch filter: stem (e.g. 'npcs') or relative key (e.g. 'npc/NHHR/npcs').",
    )
    args = parser.parse_args()

    try:
        mods = resolve_mods(args.mod)
        total, failed = render_mods(mods, check=args.check, only=args.only)
    except (FileNotFoundError, ValueError, ImportError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    if args.check:
        if failed:
            print(f"\n{failed} file(s) out of date. Run 'uv run scripts/render_all.py' to regenerate.", file=sys.stderr)
            sys.exit(1)
        print(f"\nAll {total} RobCo Patcher INI file(s) across {len(mods)} mod(s) are up to date.")
    else:
        print(f"\nRendered {total} RobCo Patcher INI file(s) across {len(mods)} mod(s).")


if __name__ == "__main__":
    main()
