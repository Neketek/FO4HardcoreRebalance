"""
Purpose: Validate all Weapon Rebalance INIs (pure Vanilla+DLC plugin check, zero multi-positive-filter RobCo OR bugs, rule counts) and ESL 0x0200 headers on all mod ESPs.
Prereqs: None.
Outputs: Validation report to stdout (exit code 0 on pass).
Usage:   python .agent/scripts/validate_nhwr.py
"""
from pathlib import Path
import re, struct, sys

REPO_ROOT = Path(__file__).resolve().parents[3]
MOD_DIR = REPO_ROOT / "mods" / "NeketekHardcoreWeaponRebalance"
OWN_PLUGS = {p.name for p in MOD_DIR.glob("*.esp")}
VANILLA_PLUGS = {'Fallout4.esm', 'DLCRobot.esm', 'DLCCoast.esm', 'DLCNukaWorld.esm'} | OWN_PLUGS
PLUGIN_RE = re.compile(r'([A-Za-z0-9 _\-\(\)]+\.(?:esm|esp|esl))\|([0-9A-Fa-f]{8})')

errors = []
robco_root = MOD_DIR / "F4SE" / "Plugins" / "RobCo_Patcher"
ini_files = sorted((MOD_DIR / "F4SE").rglob("*.ini"))

print(f"=== {MOD_DIR.name} ({len(ini_files)} INI files) ===")
for fp in ini_files:
    if fp.name.lower() == "meta.ini":
        continue
    rel = fp.relative_to(MOD_DIR)
    is_robco = robco_root in fp.parents
    rules = 0
    plugs = set()
    for idx, raw in enumerate(fp.read_text(encoding='utf-8').splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith('//') or s.startswith(';') or s.startswith('['):
            continue
        rules += 1
        if is_robco:
            pos_f = [p.split('=')[0] for p in s.split(':') if p.startswith('filterBy') and 'Excluded' not in p]
            if len(pos_f) > 1:
                errors.append(f"{rel}:{idx} multi positive filters (RobCo evaluates as OR!): {pos_f}")
            for m in PLUGIN_RE.finditer(s):
                plug = m.group(1).strip()
                plugs.add(plug)
                if plug not in VANILLA_PLUGS:
                    errors.append(f"{rel}:{idx} non-vanilla plugin '{plug}' in pure Vanilla+DLC core mod!")
    print(f"  {str(rel):84s} | {rules:2d} rules | plugins={sorted(plugs)}")

print("\n=== ESL Plugins ===")
for esp in sorted(MOD_DIR.glob("*.esp")):
    raw = esp.read_bytes()
    assert raw[:4] == b'TES4', f"{esp.name}: missing TES4 header"
    _, flags = struct.unpack_from('<II', raw, 4)
    if not (flags & 0x0200):
        errors.append(f"{esp.name}: missing ESL flag (0x0200)")
    print(f"  OK {esp.name:52s} | {len(raw):7,d} bytes | ESL=0x{flags:04X}")

if errors:
    print("\nERRORS:")
    for e in errors:
        print(" ", e)
    sys.exit(1)

print("\nWEAPON REBALANCE VALIDATION PASSED 100%!")
