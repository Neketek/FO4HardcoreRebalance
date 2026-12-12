#!/usr/bin/env python3
"""
Release Packager — Neketek Hardcore Weapon Rebalance

Builds a clean, MO2/Vortex/Nexus-ready zip archive containing ONLY game files:
  - F4SE/** (DirectHit.ini + RobCo Patcher INIs)
  - *.esp   (ESL-flagged plugins)

Excludes all dev/repo/doc files (.git, .agent, scripts, dist, meta.ini, README.txt, LICENSE, etc.)
to avoid false root-file conflicts in Mod Organizer 2.

Usage:
  python scripts/package.py             -> dist/Neketek Hardcore Weapon Rebalance.zip
  python scripts/package.py 1.0.0       -> dist/Neketek Hardcore Weapon Rebalance-v1.0.0.zip
"""

import argparse
from pathlib import Path
import zipfile

MOD_DIR = Path(__file__).resolve().parents[1]
MOD_NAME = "Neketek Hardcore Weapon Rebalance"
INCLUDE_ESPS = True


def collect_release_files() -> list[Path]:
    files: list[Path] = []
    f4se_dir = MOD_DIR / "F4SE"
    if f4se_dir.is_dir():
        for p in sorted(f4se_dir.rglob("*")):
            if p.is_file() and p.suffix.lower() not in (".bak", ".orig"):
                files.append(p)
    if INCLUDE_ESPS:
        for p in sorted(MOD_DIR.glob("*.esp")):
            if p.is_file():
                files.append(p)
    return files


def main():
    parser = argparse.ArgumentParser(description=f"Package {MOD_NAME} for release.")
    parser.add_argument("version", nargs="?", default="", help="Optional version tag (e.g. 1.0.0)")
    parser.add_argument("-o", "--out", type=Path, default=None, help="Optional custom output zip path")
    args = parser.parse_args()

    files = collect_release_files()
    assert files, "No release files found!"

    if args.out:
        out_zip = args.out
    else:
        suffix = f"-v{args.version.lstrip('v')}" if args.version else ""
        out_zip = MOD_DIR / "dist" / f"{MOD_NAME}{suffix}.zip"

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in files:
            arcname = p.relative_to(MOD_DIR).as_posix()
            zf.write(p, arcname)
            print(f"  + {arcname}")

    print(f"\nPackaged {len(files)} files -> {out_zip} ({out_zip.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
