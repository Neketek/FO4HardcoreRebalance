#!/usr/bin/env python3
"""Build all binary ESL plugins across the monorepo from their mirrored configs.

Usage:
  uv run scripts/build_esps.py
  uv run scripts/build_esps.py --check
  uv run scripts/build_esps.py --mod NHWR
  uv run scripts/build_esps.py --only NHWR_Opt_Vehicles
"""

from __future__ import annotations

import argparse
import sys

from src.common.esp import build_mods
from src.common.paths import resolve_mods


def main() -> None:
    parser = argparse.ArgumentParser(description="Build all ESP plugins across monorepo mods.")
    parser.add_argument("--check", action="store_true", help="Verify ESPs on disk match a fresh build.")
    parser.add_argument("--mod", nargs="+", default=None, help="Mod filter(s): slug, alias, or mod_name.")
    parser.add_argument("--only", nargs="+", default=None, help="ESP stem filter (e.g. NHWR_Opt_Vehicles).")
    args = parser.parse_args()

    try:
        mods = resolve_mods(args.mod)
        total, failed = build_mods(mods, check=args.check, only=args.only)
    except (FileNotFoundError, ValueError, ImportError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    if args.check:
        if failed:
            print(f"\n{failed} ESP(s) out of date. Run 'uv run scripts/build_esps.py' to rebuild.", file=sys.stderr)
            sys.exit(1)
        print(f"\nAll {total} ESP(s) across {len(mods)} mod(s) are up to date.")
    else:
        print(f"\nBuilt {total} ESP(s) across {len(mods)} mod(s).")


if __name__ == "__main__":
    main()
