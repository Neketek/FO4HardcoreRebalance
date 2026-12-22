#!/usr/bin/env python3
"""Local Debug Deployer for Mod Organizer 2.

Renders RobCo Patcher INIs and mod docs, builds the ESL plugins from their configs, packages each mod
into dist/<mod_name>.zip using its package.yml manifest, clears the existing MO2 mod folder (preserving
meta.ini or other files configured in deploy.yml), and unzips the package directly into MO2.

Usage:
  uv run scripts/deploy_local.py
  uv run scripts/deploy_local.py --mod NHWR
  uv run scripts/deploy_local.py --dry-run
  uv run scripts/deploy_local.py --no-render --no-esp --no-docs
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from src.common.docs import render_all_docs
from src.common.esp import build_mods
from src.common.packaging import clear_and_unzip, load_deploy_config, load_manifest, package_mod
from src.common.paths import resolve_mods
from src.common.robco import render_mods


def main() -> None:
    parser = argparse.ArgumentParser(description="Build and deploy mods into local MO2 mod folders for debugging.")
    parser.add_argument(
        "--mod",
        nargs="+",
        default=None,
        help="Optional mod filter(s): folder slug, abbreviation (NHHR/NHWR/NHWRP), or full mod_name.",
    )
    parser.add_argument(
        "--no-render",
        action="store_true",
        help="Skip rendering INIs before packaging and deploying.",
    )
    parser.add_argument(
        "--no-esp",
        action="store_true",
        help="Skip rebuilding ESL plugins (they are committed; rebuilding needs the game install for some).",
    )
    parser.add_argument(
        "--no-docs",
        action="store_true",
        help="Skip rendering README.txt and NEXUS_DESCRIPTION.bbcode.txt before packaging.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview checks, packaging, and MO2 clear/unzip actions without modifying workspace or MO2 files.",
    )
    parser.add_argument(
        "--target-root",
        type=Path,
        default=None,
        help="Override mo2_mods_dir from deploy.yml.",
    )
    args = parser.parse_args()

    try:
        mods = resolve_mods(args.mod)
        mo2_mods_dir, preserve = load_deploy_config()
        if args.target_root is not None:
            mo2_mods_dir = args.target_root.resolve()
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    if not mo2_mods_dir.is_dir():
        print(f"Error: MO2 mods root directory does not exist: {mo2_mods_dir}", file=sys.stderr)
        sys.exit(1)

    if not args.no_render:
        verb = "Checking" if args.dry_run else "Rendering"
        print(f"=== Step 1: {verb} RobCo Patcher INIs ===")
        total, failed = render_mods(mods, check=args.dry_run)
        if args.dry_run and failed:
            print(f"[DRY-RUN] {failed}/{total} INI file(s) would be updated.\n")
        else:
            print(f"{'Checked' if args.dry_run else 'Rendered'} {total} INI file(s).\n")

    if not args.no_esp:
        verb = "Checking" if args.dry_run else "Building"
        print(f"=== Step 2: {verb} ESL plugins ===")
        total, failed = build_mods(mods, check=args.dry_run)
        if args.dry_run and failed:
            print(f"[DRY-RUN] {failed}/{total} ESP file(s) would be rebuilt.\n")
        else:
            print(f"{'Checked' if args.dry_run else 'Built'} {total} ESP file(s).\n")

    if not args.no_docs:
        verb = "Checking" if args.dry_run else "Rendering"
        print(f"=== Step 3: {verb} Mod Documentation ===")
        total, failed = render_all_docs(mods, check=args.dry_run)
        if args.dry_run and failed:
            print(f"[DRY-RUN] {failed}/{total} documentation file(s) would be updated.\n")
        else:
            print(f"{'Checked' if args.dry_run else 'Rendered'} {total} documentation file(s).\n")

    print(f"=== Step 4: Packaging & Deploying to {mo2_mods_dir} ===")
    for mod in mods:
        target_dir = mo2_mods_dir / mod.mod_name
        if args.dry_run:
            _, manifest_files = load_manifest(mod)
            removed = (
                [
                    c.name
                    for c in sorted(target_dir.iterdir(), key=lambda p: p.name.lower())
                    if c.name.lower() not in preserve
                ]
                if target_dir.exists()
                else []
            )
            print(
                f"[DRY-RUN] {mod.mod_name}: would package {len(manifest_files)} file(s) -> {mod.mod_name}.zip | "
                f"clear {len(removed)} item(s), extract {len(manifest_files)} file(s) -> {target_dir}"
            )
            continue

        out_zip, count = package_mod(mod, verbose=False, fomod=False)
        removed, extracted = clear_and_unzip(
            out_zip,
            target_dir,
            expected_parent=mo2_mods_dir,
            preserve=preserve,
            dry_run=False,
        )
        print(
            f"{mod.mod_name}: packaged {count} file(s) -> {out_zip.name} | "
            f"cleared {len(removed)} item(s), extracted {len(extracted)} file(s) -> {target_dir}"
        )


if __name__ == "__main__":
    main()
