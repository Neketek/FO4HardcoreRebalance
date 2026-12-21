#!/usr/bin/env python3
"""Release Packager.

Packages strictly the list of files declared in each mod's package.yml into
clean, MO2/Vortex/Nexus-ready zip archives under dist/.

Usage:
  uv run scripts/package.py
  uv run scripts/package.py --clean --version 2.1.0
  uv run scripts/package.py --mod NHHR --version 1.4.0
  uv run scripts/package.py --mod NHWR -o custom/path.zip
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from src.common.packaging import clean_dist, copy_release_sidecars, package_mod
from src.common.paths import resolve_mods


def main() -> None:
    parser = argparse.ArgumentParser(description="Package mod release files listed in each mod's package.yml.")
    parser.add_argument(
        "--mod",
        nargs="+",
        default=None,
        help="Optional mod filter(s): folder slug, abbreviation (NHHR/NHWR/NHWRP), or full mod_name.",
    )
    parser.add_argument(
        "--version",
        default="",
        help="Optional version tag appended as -v<version> (e.g. 1.4.0).",
    )
    parser.add_argument(
        "-o",
        "--out",
        type=Path,
        default=None,
        help="Optional custom output zip path (only valid when packaging a single mod).",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Clean all existing files from dist/ before packaging.",
    )
    args = parser.parse_args()

    try:
        mods = resolve_mods(args.mod)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    if args.out is not None and len(mods) != 1:
        print("Error: --out can only be used when packaging a single mod (--mod <name>).", file=sys.stderr)
        sys.exit(1)

    if args.clean:
        removed = clean_dist()
        print(f"Cleaned {len(removed)} item(s) from dist/.\n")

    for mod in mods:
        print(f"=== {mod.mod_name} ({mod.slug}) ===")
        out_zip, count = package_mod(mod, version=args.version, out_zip=args.out)
        print(f"Packaged {count} file(s) -> {out_zip} ({out_zip.stat().st_size:,} bytes)")
        if args.version:
            copied, missing = copy_release_sidecars(mod, version=args.version, out_dir=out_zip.parent)
            for path in copied:
                print(f"  + sidecar -> {path}")
            for path in missing:
                print(f"  ! missing sidecar source: {path}", file=sys.stderr)
        print()


if __name__ == "__main__":
    main()
