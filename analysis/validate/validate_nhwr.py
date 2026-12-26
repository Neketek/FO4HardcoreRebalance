"""
Purpose: Validate all NHWR RobCo INIs (pure Vanilla+DLC plugin check, no multi-positive-filter OR bugs, rule
         counts) and the ESL flag + structure of every NHWR plugin.
Prereqs: None.
Outputs: Validation report to stdout (exit code 0 on pass).
Usage:   uv run analysis/validate/validate_nhwr.py
"""

from __future__ import annotations

import re
import sys

from src.common.esp import verify_structure
from src.common.paths import REPO_ROOT, resolve_mods
from src.common.robco import FORBIDDEN_NPC_FILTER_RACES, load_robco_patcher_keys

MOD_DIR = resolve_mods(["NHWR"])[0].root
OWN_PLUGS = {p.name for p in MOD_DIR.glob("*.esp")}
VANILLA_PLUGS = {"Fallout4.esm", "DLCRobot.esm", "DLCCoast.esm", "DLCNukaWorld.esm"} | OWN_PLUGS
PLUGIN_RE = re.compile(r"([A-Za-z0-9 _\-\(\)]+\.(?:esm|esp|esl))\|([0-9A-Fa-f]{8})")
ROBCO_ROOT = MOD_DIR / "F4SE" / "Plugins" / "RobCo_Patcher"
DLL_PATH = REPO_ROOT.parent / "mods" / "RobCo Patcher" / "F4SE" / "Plugins" / "RobCo_Patcher.dll"


def main() -> int:
    errors: list[str] = []
    patcher_keys = load_robco_patcher_keys(DLL_PATH)
    ini_files = sorted((MOD_DIR / "F4SE").rglob("*.ini"))

    print(f"=== {MOD_DIR.name} ({len(ini_files)} INI files) ===")
    for fp in ini_files:
        if fp.name.lower() == "meta.ini":
            continue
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
            if not s or s.startswith(("//", ";", "[")):
                continue
            rules += 1
            if not is_robco:
                continue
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
                plug = m.group(1).strip()
                plugs.add(plug)
                if plug not in VANILLA_PLUGS:
                    errors.append(f"{rel}:{idx} non-vanilla plugin '{plug}' in pure Vanilla+DLC core mod!")
        print(f"  {rel!s:84s} | {rules:2d} rules | plugins={sorted(plugs)}")

    print("\n=== ESL Plugins ===")
    for esp in sorted(MOD_DIR.glob("*.esp")):
        raw = esp.read_bytes()
        try:
            parsed = verify_structure(raw)
        except AssertionError as exc:
            errors.append(f"{esp.name}: {exc}")
            continue
        print(f"  OK {esp.name:52s} | {len(raw):7,d} bytes | ESL=0x{parsed.flags:04X}")

    if errors:
        print("\nERRORS:")
        for e in errors:
            print(" ", e)
        return 1

    print("\nWEAPON REBALANCE VALIDATION PASSED 100%!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
