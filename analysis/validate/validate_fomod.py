"""
Purpose: Validate every active mod's FOMOD installer config (mods/<ModSlug>/src/configs/fomod.yml):
         confirm Jinja2 interpolation, XML well-formedness, manifest file coverage, zero duplicate
         option claims, non-empty 00_Core, and valid source/destination archive paths.
Prereqs: None (reads only repo configs and package manifests).
Outputs: Validation report to stdout (exit code 0 on pass, 1 on any failure).
Usage:   uv run analysis/validate/validate_fomod.py [--mod NHHR NHWR ...]
"""

from __future__ import annotations

import argparse
import sys

from src.common.fomod import build_fomod_bundle, has_fomod
from src.common.packaging import load_manifest
from src.common.paths import resolve_mods


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n")[1].strip(), formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--mod", nargs="*", default=None, help="Mod selectors (alias or slug); default: all mods")
    args = parser.parse_args()

    mods = resolve_mods(args.mod)
    checked = 0
    failures: list[str] = []

    for mod in mods:
        if not has_fomod(mod):
            print(f"  SKIP {mod.alias:5s} ({mod.slug}): no fomod.yml")
            continue
        checked += 1
        try:
            _, manifest_files = load_manifest(mod)
            bundle = build_fomod_bundle(mod, manifest_files, version="0.0.0-check")
            print(
                f"  OK   {mod.alias:5s} ({mod.slug}): "
                f"{len(bundle.core_files)} core + {len(bundle.optional_files)} optional = "
                f"{len(bundle.archive_entries)} payload files + 2 FOMOD XMLs"
            )
        except (FileNotFoundError, ValueError, KeyError) as exc:
            failures.append(f"{mod.alias}: {exc}")
            print(f"  FAIL {mod.alias:5s}: {exc}")

    if failures:
        print(f"\n{len(failures)} FOMOD FAILURE(S):")
        for line in failures:
            print(" ", line)
        return 1

    print(f"\nALL {checked} FOMOD CONFIG(S) VALIDATED!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
