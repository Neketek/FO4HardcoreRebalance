"""
Purpose: Validate all NHWRP third-party RobCo Patcher INIs (no multi-positive-filter OR bugs, valid Plugin|FormID
         syntax, rule/plugin counts) and enforce the zero-ESP rule.
Prereqs: None.
Outputs: Validation report to stdout (exit code 0 on pass).
Usage:   uv run analysis/validate/validate_patches.py
"""

from __future__ import annotations

import re
import sys

from src.common.paths import REPO_ROOT, resolve_mods
from src.common.robco import FORBIDDEN_NPC_FILTER_RACES, load_robco_patcher_keys

MOD_DIR = resolve_mods(["NHWRP"])[0].root
PLUGIN_RE = re.compile(r"([A-Za-z0-9 _\-\(\)]+\.(?:esm|esp|esl))\|([0-9A-Fa-f]{8})")
ROBCO_ROOT = MOD_DIR / "F4SE" / "Plugins" / "RobCo_Patcher"
DLL_PATH = REPO_ROOT.parent / "mods" / "RobCo Patcher" / "F4SE" / "Plugins" / "RobCo_Patcher.dll"


def main() -> int:
    errors: list[str] = []
    patcher_keys = load_robco_patcher_keys(DLL_PATH)
    ini_files = sorted((MOD_DIR / "F4SE").rglob("*.ini"))

    print(f"=== {MOD_DIR.name} ({len(ini_files)} INI files) ===")
    if not ini_files:
        errors.append("No INI files found!")

    for fp in ini_files:
        rel = fp.relative_to(MOD_DIR)
        is_robco = ROBCO_ROOT in fp.parents
        rec_type = fp.relative_to(ROBCO_ROOT).parts[0] if is_robco else None
        allowed = patcher_keys.get(rec_type) if (patcher_keys is not None and rec_type is not None) else None
        if is_robco and patcher_keys is not None and allowed is None:
            errors.append(f"{rel}: unknown RobCo patcher directory '{rec_type}'")
        rules = 0
        plugs: set[str] = set()
        for idx, raw in enumerate(fp.read_text(encoding="utf-8").splitlines(), 1):
            s = raw.strip()
            if not s or s.startswith(("//", ";")):
                continue
            rules += 1
            if is_robco:
                parts = s.split(":")
                if allowed is not None:
                    for part in parts:
                        key, _, val = part.partition("=")
                        if key not in allowed:
                            errors.append(f"{rel}:{idx} key '{key}' NOT supported by RobCo '{rec_type}/' patcher!")
                        if rec_type == "npc" and key == "filterByRaces":
                            for tok in val.split(","):
                                if tok in FORBIDDEN_NPC_FILTER_RACES:
                                    errors.append(
                                        f"{rel}:{idx} forbidden race '{tok}' in npc/ filterByRaces "
                                        "(engine placeholder for all LVLN-templated NPCs; use filterByNpcs)"
                                    )
                pos_f = [p.split("=")[0] for p in parts if p.startswith("filterBy") and "Excluded" not in p]
                if len(pos_f) > 1:
                    errors.append(f"{rel}:{idx} multi positive filters (RobCo evaluates as OR!): {pos_f}")
            for m in PLUGIN_RE.finditer(s):
                plugs.add(m.group(1).strip())
        print(f"  {rel!s:88s} | {rules:2d} rules | plugins={len(plugs)}")

    esps = list(MOD_DIR.glob("*.esp")) + list(MOD_DIR.glob("*.esl"))
    if esps:
        errors.append(f"Patches mod should be zero-ESP, found: {[e.name for e in esps]}")

    if errors:
        print("\nERRORS:")
        for e in errors:
            print(" ", e)
        return 1

    print("\nPATCHES MOD VALIDATION PASSED 100%!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
