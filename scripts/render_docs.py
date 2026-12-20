#!/usr/bin/env python3
"""Render 1-to-1 README.txt and NEXUS_DESCRIPTION.bbcode.txt files across active mods.

Usage:
  uv run scripts/render_docs.py
  uv run scripts/render_docs.py --check
  uv run scripts/render_docs.py --mod NHWR NHWRP
"""

from __future__ import annotations

import argparse
import sys

from src.common.docs import render_all_docs
from src.common.paths import resolve_mods


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Render README.txt and NEXUS_DESCRIPTION.bbcode.txt from per-mod docs.yml configs."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify README.txt and NEXUS_DESCRIPTION.bbcode.txt match their templates/configs without writing.",
    )
    parser.add_argument(
        "--mod",
        nargs="+",
        default=None,
        help="Optional mod filter(s): folder slug, abbreviation (NHHR/NHWR/NHWRP), or full mod_name.",
    )
    args = parser.parse_args()

    try:
        mods = resolve_mods(args.mod)
        total, failed = render_all_docs(mods, check=args.check)
    except (FileNotFoundError, ValueError, KeyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    if args.check:
        if failed:
            print(
                f"\n{failed} documentation file(s) out of date. Run 'uv run scripts/render_docs.py' to regenerate.",
                file=sys.stderr,
            )
            sys.exit(1)
        print(f"\nAll {total} documentation file(s) across {len(mods)} mod(s) are up to date.")
    else:
        print(f"\nRendered {total} documentation file(s) across {len(mods)} mod(s).")


if __name__ == "__main__":
    main()
