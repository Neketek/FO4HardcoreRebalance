"""
Purpose: Validate race/NHHR/races.ini, npc/NHHR/npcs.ini (RobCo keys, FormIDs, race zeroing coverage, Player-last rule) and ESL 0x0200 headers on all mod ESPs.
Prereqs: None (auto-checks RobCo_Patcher.dll keys if sibling RobCo Patcher mod exists).
Outputs: Validation report to stdout (exit code 0 on pass).
Usage:   uv run .agent/scripts/validate_nhhr.py
"""
from pathlib import Path
import re, struct

REPO_ROOT = Path(__file__).resolve().parents[3]
MOD_DIR   = REPO_ROOT / "mods" / "NeketekHardcoreHealthRebalance"
MODS_ROOT = REPO_ROOT.parent / "mods"
RACE_INI  = MOD_DIR / r"F4SE\Plugins\RobCo_Patcher\race\NHHR\races.ini"
NPC_INI   = MOD_DIR / r"F4SE\Plugins\RobCo_Patcher\npc\NHHR\npcs.ini"
DLL_PATH  = MODS_ROOT / r"RobCo Patcher\F4SE\Plugins\RobCo_Patcher.dll"

dll_strings = None
if DLL_PATH.exists():
    dll = DLL_PATH.read_bytes()
    dll_strings = set(m.group(0).decode('ascii') for m in re.finditer(rb'[A-Za-z_][A-Za-z0-9_]{3,40}', dll))

VALID_PLUGINS = {'Fallout4.esm', 'DLCRobot.esm', 'DLCCoast.esm', 'DLCNukaWorld.esm'}
VALID_AVIFS = {'Fallout4.esm|000002D4', 'Fallout4.esm|000002E3', 'Fallout4.esm|000002EB'}
FORM_RE = re.compile(r'^[A-Za-z0-9_\-. ]+\|[0-9A-Fa-f]{8}$')
NUM_OR_RANGE_RE = re.compile(r'^(\d+(?:\.\d+)?)(?:~(\d+(?:\.\d+)?))?$')

def validate_form(tok: str, ctx: str):
    assert FORM_RE.match(tok), f"{ctx}: bad form token '{tok}'"
    plug, _ = tok.split('|')
    assert plug in VALID_PLUGINS, f"{ctx}: unexpected plugin '{plug}'"

def validate_ini(path: Path):
    lines = path.read_text(encoding='utf-8').splitlines()
    rules = 0
    races_seen = set()
    last_rule_npcs = None
    for idx, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith('//'):
            continue
        rules += 1
        ctx = f"{path.name}:{idx}"
        parts = line.split(':')
        for part in parts:
            assert '=' in part, f"{ctx}: missing '=' in '{part}'"
            key, val = part.split('=', 1)
            if dll_strings is not None:
                assert key in dll_strings, f"{ctx}: key '{key}' NOT FOUND in RobCo_Patcher.dll!"
            if key in ('filterByRaces', 'filterByRacesExcluded', 'filterByKeywordsOr', 'filterByNpcs', 'filterByNpcsExcluded'):
                for tok in val.split(','):
                    validate_form(tok, ctx)
                    if key == 'filterByRaces':
                        races_seen.add(tok)
                if key == 'filterByNpcs':
                    last_rule_npcs = val
            elif key == 'changeAVIFS':
                for item in val.split(','):
                    assert '=' in item, f"{ctx}: bad changeAVIFS item '{item}'"
                    av, vstr = item.split('=', 1)
                    assert av in VALID_AVIFS, f"{ctx}: unexpected AVIF '{av}'"
                    m = NUM_OR_RANGE_RE.match(vstr)
                    assert m, f"{ctx}: bad AVIF value '{vstr}'"
                    lo = float(m.group(1))
                    hi = float(m.group(2)) if m.group(2) is not None else lo
                    assert lo <= hi, f"{ctx}: min > max in '{vstr}'"
            elif key == 'levelRange':
                m = NUM_OR_RANGE_RE.match(val)
                assert m and m.group(2) is not None, f"{ctx}: bad levelRange '{val}'"
                assert float(m.group(1)) <= float(m.group(2)), f"{ctx}: levelRange min > max '{val}'"
            elif key == 'setPcLevelMult':
                assert val in ('false=50', 'false=1', 'true=1'), f"{ctx}: unexpected setPcLevelMult '{val}'"
            elif key == 'setAutoCalcStats':
                assert val in ('false', 'true', 'yes', 'no'), f"{ctx}: unexpected setAutoCalcStats '{val}'"
            else:
                raise AssertionError(f"{ctx}: unhandled key '{key}'")
    print(f"OK {path.name}: {rules} rules validated, {len(races_seen)} unique races")
    return races_seen, last_rule_npcs

def check_esl(esp_path: Path):
    raw = esp_path.read_bytes()
    assert raw[:4] == b'TES4', f"{esp_path.name}: missing TES4 header"
    _, flags = struct.unpack_from('<II', raw, 4)
    assert flags & 0x0200, f"{esp_path.name}: missing ESL flag (0x0200)"
    print(f"OK {esp_path.name}: {len(raw):,} bytes, ESL=0x{flags:04X}")

race_ini_races, _ = validate_ini(RACE_INI)
npc_ini_races, last_npcs = validate_ini(NPC_INI)

unzeroed = npc_ini_races - race_ini_races
assert not unzeroed, f"Races in NPC INI NOT zeroed in Race INI: {unzeroed}"
extra_zeroed = race_ini_races - npc_ini_races
print(f"Race coverage check PASSED! Extra zeroed in Race INI: {extra_zeroed}")
assert last_npcs == 'Fallout4.esm|00000007', f"Expected Player (00000007) as last rule, got {last_npcs}"
print("Player last-rule check PASSED!")

for esp in sorted(MOD_DIR.glob("*.esp")):
    check_esl(esp)
print("\nHEALTH REBALANCE VALIDATION PASSED 100%!")
