"""
Purpose: Validate NHHR race/NPC RobCo INIs (RobCo keys, FormIDs, race zeroing coverage, Player-last rule) and
         the ESL flag + structure of every NHHR plugin.
Prereqs: None (keys are cross-checked against RobCo_Patcher.dll if the sibling "RobCo Patcher" mod exists).
Outputs: Validation report to stdout (exit code 0 on pass).
Usage:   uv run analysis/validate/validate_nhhr.py
"""

from __future__ import annotations

from pathlib import Path
import re
import sys

from src.common.esp import verify_structure
from src.common.paths import MODS_DIR, REPO_ROOT, resolve_mods

MOD_DIR = resolve_mods(["NHHR"])[0].root
SIBLING_MODS_DIR = REPO_ROOT.parent / "mods"
RACE_INI = MOD_DIR / "F4SE" / "Plugins" / "RobCo_Patcher" / "race" / "NHHR" / "races.ini"
NPC_INI = MOD_DIR / "F4SE" / "Plugins" / "RobCo_Patcher" / "npc" / "NHHR" / "npcs.ini"
DLL_PATH = SIBLING_MODS_DIR / "RobCo Patcher" / "F4SE" / "Plugins" / "RobCo_Patcher.dll"

VALID_PLUGINS = {"Fallout4.esm", "DLCRobot.esm", "DLCCoast.esm", "DLCNukaWorld.esm"}
VALID_AVIFS = {"Fallout4.esm|000002D4", "Fallout4.esm|000002E3", "Fallout4.esm|000002EB"}
FORM_RE = re.compile(r"^[A-Za-z0-9_\-. ]+\|[0-9A-Fa-f]{8}$")
NUM_OR_RANGE_RE = re.compile(r"^(\d+(?:\.\d+)?)(?:~(\d+(?:\.\d+)?))?$")
FORM_LIST_KEYS = (
    "filterByRaces",
    "filterByRacesExcluded",
    "filterByKeywordsOr",
    "filterByNpcs",
    "filterByNpcsExcluded",
)


def load_dll_strings() -> set[str] | None:
    if not DLL_PATH.exists():
        return None
    return {m.group(0).decode("ascii") for m in re.finditer(rb"[A-Za-z_][A-Za-z0-9_]{3,40}", DLL_PATH.read_bytes())}


def validate_form(tok: str, ctx: str) -> None:
    assert FORM_RE.match(tok), f"{ctx}: bad form token '{tok}'"
    plug = tok.split("|")[0]
    assert plug in VALID_PLUGINS, f"{ctx}: unexpected plugin '{plug}'"


def validate_ini(path: Path, dll_strings: set[str] | None) -> tuple[set[str], str | None]:
    rules = 0
    races_seen: set[str] = set()
    last_rule_npcs = None
    for idx, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("//"):
            continue
        rules += 1
        ctx = f"{path.name}:{idx}"
        for part in line.split(":"):
            assert "=" in part, f"{ctx}: missing '=' in '{part}'"
            key, val = part.split("=", 1)
            if dll_strings is not None:
                assert key in dll_strings, f"{ctx}: key '{key}' NOT FOUND in RobCo_Patcher.dll!"
            if key in FORM_LIST_KEYS:
                for tok in val.split(","):
                    validate_form(tok, ctx)
                    if key == "filterByRaces":
                        races_seen.add(tok)
                if key == "filterByNpcs":
                    last_rule_npcs = val
            elif key == "changeAVIFS":
                for item in val.split(","):
                    assert "=" in item, f"{ctx}: bad changeAVIFS item '{item}'"
                    av, vstr = item.split("=", 1)
                    assert av in VALID_AVIFS, f"{ctx}: unexpected AVIF '{av}'"
                    m = NUM_OR_RANGE_RE.match(vstr)
                    assert m, f"{ctx}: bad AVIF value '{vstr}'"
                    lo = float(m.group(1))
                    hi = float(m.group(2)) if m.group(2) is not None else lo
                    assert lo <= hi, f"{ctx}: min > max in '{vstr}'"
            elif key == "levelRange":
                m = NUM_OR_RANGE_RE.match(val)
                assert m and m.group(2) is not None, f"{ctx}: bad levelRange '{val}'"
                assert float(m.group(1)) <= float(m.group(2)), f"{ctx}: levelRange min > max '{val}'"
            elif key == "setPcLevelMult":
                assert val in ("false=50", "false=1", "true=1"), f"{ctx}: unexpected setPcLevelMult '{val}'"
            elif key == "setAutoCalcStats":
                assert val in ("false", "true", "yes", "no"), f"{ctx}: unexpected setAutoCalcStats '{val}'"
            else:
                raise AssertionError(f"{ctx}: unhandled key '{key}'")
    print(f"OK {path.name}: {rules} rules validated, {len(races_seen)} unique races")
    return races_seen, last_rule_npcs


def check_esp(esp_path: Path) -> None:
    raw = esp_path.read_bytes()
    esp = verify_structure(raw)
    print(f"OK {esp_path.name}: {len(raw):,} bytes, ESL=0x{esp.flags:04X}, {len(esp.records())} records")


def main() -> int:
    dll_strings = load_dll_strings()
    if dll_strings is None:
        print(f"NOTE: {DLL_PATH.relative_to(MODS_DIR.parent.parent)} not found, skipping RobCo key cross-check")
    race_ini_races, _ = validate_ini(RACE_INI, dll_strings)
    npc_ini_races, last_npcs = validate_ini(NPC_INI, dll_strings)

    unzeroed = npc_ini_races - race_ini_races
    assert not unzeroed, f"Races in NPC INI NOT zeroed in Race INI: {unzeroed}"
    print(f"Race coverage check PASSED! Extra zeroed in Race INI: {race_ini_races - npc_ini_races}")
    assert last_npcs == "Fallout4.esm|00000007", f"Expected Player (00000007) as last rule, got {last_npcs}"
    print("Player last-rule check PASSED!")

    for esp in sorted(MOD_DIR.glob("*.esp")):
        check_esp(esp)
    print("\nHEALTH REBALANCE VALIDATION PASSED 100%!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
