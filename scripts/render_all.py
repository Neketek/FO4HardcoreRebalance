#!/usr/bin/env python3
"""Render all RobCo Patcher INI files from src/configs/*.yml + src/templates/*.j2.

Discovers and invokes every per-template renderer module under src/renderers/.

Usage:
  uv run scripts/render_all.py
  uv run scripts/render_all.py --check
  uv run scripts/render_all.py --only munitions_ammo
"""

from __future__ import annotations

import argparse
import importlib
from pathlib import Path
import sys

MOD_DIR = Path(__file__).resolve().parents[1]
RENDERERS_DIR = MOD_DIR / "src" / "renderers"

if str(MOD_DIR) not in sys.path:
    sys.path.insert(0, str(MOD_DIR))


def discover_renderers() -> list[tuple[str, str]]:
    """Return sorted (rel_key, dotted_module_name) pairs for all patch renderers."""
    found: list[tuple[str, str]] = []
    for py_file in sorted(RENDERERS_DIR.rglob("*.py")):
        if py_file.name in ("__init__.py", "common.py"):
            continue
        rel = py_file.relative_to(RENDERERS_DIR).with_suffix("")
        rel_key = rel.as_posix()
        mod_name = "src.renderers." + ".".join(rel.parts)
        found.append((rel_key, mod_name))
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description="Render all RobCo Patcher INI files.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify all rendered INIs on disk match templates/configs without writing.",
    )
    parser.add_argument(
        "--only",
        nargs="+",
        default=None,
        help="Optional filter: patch stem (e.g. 'munitions_ammo') or relative key (e.g. 'weapon/NHWRP/degenerate_dak_explosive_pack').",
    )
    args = parser.parse_args()

    renderers = discover_renderers()
    if not renderers:
        print("No renderer modules found under src/renderers/", file=sys.stderr)
        sys.exit(1)

    if args.only:
        wanted = set(args.only)
        selected = [
            (key, mod)
            for key, mod in renderers
            if key in wanted or Path(key).name in wanted
        ]
        if not selected:
            print(f"No renderers matched --only {args.only}", file=sys.stderr)
            sys.exit(1)
        renderers = selected

    failed = 0
    for rel_key, mod_name in renderers:
        module = importlib.import_module(mod_name)
        paths, ok = module.render(check=args.check)
        rel_out = paths.output_path.relative_to(MOD_DIR).as_posix()
        if args.check:
            status = "OK" if ok else "OUT OF DATE"
            print(f"[{status}] {rel_out}")
            if not ok:
                failed += 1
        else:
            print(f"[RENDERED] {rel_out}")

    if args.check:
        if failed:
            print(f"\n{failed} file(s) out of date. Run 'uv run scripts/render_all.py' to regenerate.", file=sys.stderr)
            sys.exit(1)
        print(f"\nAll {len(renderers)} RobCo Patcher INI file(s) are up to date.")
    else:
        print(f"\nRendered {len(renderers)} RobCo Patcher INI file(s).")


if __name__ == "__main__":
    main()
