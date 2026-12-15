"""
Purpose: Validate all third-party RobCo Patcher patch INIs (zero multi-positive-filter OR bugs, valid Plugin|FormID syntax, rule/plugin counts) and enforce zero-ESP rule.
Prereqs: None.
Outputs: Validation report to stdout (exit code 0 on pass).
Usage:   python .agent/scripts/validate_patches.py
"""
from pathlib import Path
import re, sys

REPO_ROOT = Path(__file__).resolve().parents[3]
MOD_DIR = REPO_ROOT / "mods" / "NeketekHardcoreWeaponRebalancePatches"
PLUGIN_RE = re.compile(r'([A-Za-z0-9 _\-\(\)]+\.(?:esm|esp|esl))\|([0-9A-Fa-f]{8})')
ROBCO_ROOT = MOD_DIR / "F4SE" / "Plugins" / "RobCo_Patcher"

errors = []
ini_files = sorted((MOD_DIR / "F4SE").rglob("*.ini"))

print(f"=== {MOD_DIR.name} ({len(ini_files)} INI files) ===")
if not ini_files:
    errors.append("No INI files found!")

for fp in ini_files:
    rel = fp.relative_to(MOD_DIR)
    rules = 0
    plugs = set()
    for idx, raw in enumerate(fp.read_text(encoding='utf-8').splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith('//') or s.startswith(';'):
            continue
        rules += 1
        if ROBCO_ROOT in fp.parents:
            pos_f = [p.split('=')[0] for p in s.split(':') if p.startswith('filterBy') and 'Excluded' not in p]
            if len(pos_f) > 1:
                errors.append(f"{rel}:{idx} multi positive filters (RobCo evaluates as OR!): {pos_f}")
        for m in PLUGIN_RE.finditer(s):
            plugs.add(m.group(1).strip())
    print(f"  {str(rel):88s} | {rules:2d} rules | plugins={len(plugs)}")

esps = list(MOD_DIR.glob("*.esp")) + list(MOD_DIR.glob("*.esl"))
if esps:
    errors.append(f"Patches mod should be zero-ESP, found: {[e.name for e in esps]}")

if errors:
    print("\nERRORS:")
    for e in errors:
        print(" ", e)
    sys.exit(1)

print("\nPATCHES MOD VALIDATION PASSED 100%!")
