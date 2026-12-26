"""
Purpose: Validate NHHR race/NPC RobCo INIs (RobCo keys, FormIDs, race zeroing + 002261A4 safety floor,
         Player-last rule) and the ESL flag + structure of every NHHR plugin.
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
from src.common.robco import FORBIDDEN_NPC_FILTER_RACES, load_config, load_robco_patcher_keys

MOD_DIR = resolve_mods(["NHHR"])[0].root
SIBLING_MODS_DIR = REPO_ROOT.parent / "mods"
RACE_INI = MOD_DIR / "F4SE" / "Plugins" / "RobCo_Patcher" / "race" / "NHHR" / "races.ini"
NPC_INI = MOD_DIR / "F4SE" / "Plugins" / "RobCo_Patcher" / "npc" / "NHHR" / "npcs.ini"
RACES_YML = MOD_DIR / "src" / "configs" / "race" / "NHHR" / "races.yml"
DLL_PATH = SIBLING_MODS_DIR / "RobCo Patcher" / "F4SE" / "Plugins" / "RobCo_Patcher.dll"

VALID_PLUGINS = {"Fallout4.esm", "DLCRobot.esm", "DLCCoast.esm", "DLCNukaWorld.esm"}
VALID_AVIFS = {"Fallout4.esm|000002D4", "Fallout4.esm|000002E3", "Fallout4.esm|000002EB"}
PLACEHOLDER_RACE = "Fallout4.esm|002261A4"
PLAYER_NPC = "Fallout4.esm|00000007"
FORM_RE = re.compile(r"^[A-Za-z0-9_\-. ]+\|[0-9A-Fa-f]{8}$")
NUM_OR_RANGE_RE = re.compile(r"^(-?\d+(?:\.\d+)?)(?:~(-?\d+(?:\.\d+)?))?$")
FORM_LIST_KEYS = (
    "filterByRaces",
    "filterByRacesExcluded",
    "filterByKeywordsOr",
    "filterByNpcs",
    "filterByNpcsExcluded",
)


def validate_form(tok: str, ctx: str) -> None:
    assert FORM_RE.match(tok), f"{ctx}: bad form token '{tok}'"
    plug = tok.split("|")[0]
    assert plug in VALID_PLUGINS, f"{ctx}: unexpected plugin '{plug}'"


def validate_ini(path: Path, allowed_keys: set[str] | None) -> tuple[set[str], str | None]:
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
            if allowed_keys is not None:
                assert key in allowed_keys, (
                    f"{ctx}: key '{key}' NOT supported by RobCo '{path.parent.parent.name}/' patcher!"
                )
            if key in FORM_LIST_KEYS:
                for tok in val.split(","):
                    validate_form(tok, ctx)
                    if key == "filterByRaces":
                        if path.parent.parent.name == "npc":
                            assert tok not in FORBIDDEN_NPC_FILTER_RACES, (
                                f"{ctx}: forbidden race '{tok}' in npc/ filterByRaces (engine placeholder for "
                                "all LVLN-templated NPCs; use filterByNpcs=Fallout4.esm|00002F24 for Nick Valentine)"
                            )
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
    patcher_keys = load_robco_patcher_keys(DLL_PATH)
    if patcher_keys is None:
        print(f"NOTE: {DLL_PATH.relative_to(MODS_DIR.parent.parent)} not found, skipping RobCo key cross-check")
    race_ini_races, _ = validate_ini(RACE_INI, patcher_keys["race"] if patcher_keys else None)
    npc_ini_races, last_npcs = validate_ini(NPC_INI, patcher_keys["npc"] if patcher_keys else None)

    unzeroed = npc_ini_races - race_ini_races
    assert not unzeroed, f"Races in NPC INI NOT normalized in Race INI: {unzeroed}"
    assert PLACEHOLDER_RACE in race_ini_races, f"Expected {PLACEHOLDER_RACE} safety floor in {RACE_INI.name}"
    races_cfg = load_config(RACES_YML)
    ph_hp = int(races_cfg["placeholder_race"]["hp"])
    assert ph_hp > 0, f"placeholder_race.hp must be > 0 to prevent 0 HP cell-reload bug, got {ph_hp}"
    extra_races = race_ini_races - npc_ini_races
    print(f"Race coverage check PASSED! (002261A4 floor = {ph_hp} HP; extra normalized: {extra_races})")

    assert last_npcs == PLAYER_NPC, f"Expected Player ({PLAYER_NPC}) as last rule, got {last_npcs}"
    print("Player last-rule check PASSED!")

    for esp in sorted(MOD_DIR.glob("*.esp")):
        check_esp(esp)
    print("\nHEALTH REBALANCE VALIDATION PASSED 100%!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
