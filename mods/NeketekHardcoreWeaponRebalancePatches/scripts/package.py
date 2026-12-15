#!/usr/bin/env python3
"""Release Packager.

Packages strictly the list of files declared in config/package.yml into a
clean, MO2/Vortex/Nexus-ready zip archive.

Usage:
  uv run scripts/package.py             -> dist/<mod_name>.zip
  uv run scripts/package.py 1.1.1       -> dist/<mod_name>-v1.1.1.zip
"""

from __future__ import annotations

import argparse
from pathlib import Path
import zipfile

import yaml

MOD_DIR = Path(__file__).resolve().parents[1]
PACKAGE_CONFIG = MOD_DIR / "config" / "package.yml"


def load_manifest() -> tuple[str, list[Path]]:
    if not PACKAGE_CONFIG.is_file():
        raise FileNotFoundError(f"Package manifest not found: {PACKAGE_CONFIG}")

    with PACKAGE_CONFIG.open("r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)

    if not isinstance(cfg, dict) or not cfg.get("mod_name") or not cfg.get("files"):
        raise ValueError(f"{PACKAGE_CONFIG} must define non-empty 'mod_name' and 'files'")

    mod_name = str(cfg["mod_name"])
    mod_root = MOD_DIR.resolve()
    files: list[Path] = []
    seen: set[Path] = set()

    for entry in cfg["files"]:
        rel = Path(entry)
        if rel.is_absolute():
            raise ValueError(f"Manifest path must be relative: {entry}")
        resolved = (mod_root / rel).resolve()
        if mod_root not in resolved.parents:
            raise ValueError(f"Manifest path escapes mod root: {entry}")
        if not resolved.is_file():
            raise FileNotFoundError(f"Manifest file missing: {entry}")
        if resolved in seen:
            raise ValueError(f"Duplicate entry in manifest: {entry}")
        seen.add(resolved)
        files.append(resolved)

    return mod_name, files


def main() -> None:
    parser = argparse.ArgumentParser(description="Package mod release files listed in config/package.yml.")
    parser.add_argument("version", nargs="?", default="", help="Optional version tag (e.g. 1.1.1)")
    parser.add_argument("-o", "--out", type=Path, default=None, help="Optional custom output zip path")
    args = parser.parse_args()

    mod_name, files = load_manifest()

    if args.out:
        out_zip = args.out
    else:
        suffix = f"-v{args.version.lstrip('v')}" if args.version else ""
        out_zip = MOD_DIR / "dist" / f"{mod_name}{suffix}.zip"

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    mod_root = MOD_DIR.resolve()
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in files:
            arcname = p.relative_to(mod_root).as_posix()
            zf.write(p, arcname)
            print(f"  + {arcname}")

    print(f"\nPackaged {len(files)} files -> {out_zip} ({out_zip.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
