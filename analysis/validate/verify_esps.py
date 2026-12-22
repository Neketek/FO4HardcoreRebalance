"""
Purpose: Binary-verify every shipped .esp in mods/*/ (TES4 ESL 0x0200 flag, HEDR version/record count, masters, GRUP
         bounds, FormID master indices & ESL local range, duplicate FormIDs per mod, ASCII strings) and keep the
         exact PERK/SPEL count, PRKE/PRKF, CTDA and effect-count expectations of the NHWR Core perk plugins.
Prereqs: None (reads only the repo's plugins; no game data needed).
Outputs: Verification report to stdout (exit code 0 on pass, 1 on any failure).
Usage:   uv run analysis/validate/verify_esps.py [--mod NHWR ...]
"""

from __future__ import annotations

import argparse
from pathlib import Path
import struct
import sys

from src.common.esp import ParsedEsp, Record, verify_structure
from src.common.paths import resolve_mods

TES4_RECORD_VERSION = 131
ESL_LOCAL_RANGE = range(0x800, 0x1000)
# Subrecords carrying plugin strings that must be plain printable ASCII (zero-terminated).
ASCII_SUBS = ("EDID", "FULL", "DESC", "CNAM", "SNAM", "NNAM_TEXT")

# NHWR Core perk plugins: file -> (masters, PERK count, SPEL count)
EXPECTED_PERK_PLUGINS: dict[str, tuple[int, int, int]] = {
    "NHWR_Core_Perks_Ranged.esp": (1, 20, 4),
    "NHWR_Core_Perks_Melee.esp": (1, 10, 0),
    "NHWR_Core_Perks_Stealth.esp": (1, 6, 0),
    "NHWR_Core_Perks_Explosives.esp": (1, 4, 0),
    "NHWR_Core_Perks_ExplosiveScaling.esp": (1, 1, 0),
    "NHWR_Core_Perks_Combat.esp": (1, 34, 1),
    "NHWR_Core_Perks_DLCFactions.esp": (3, 11, 1),
    "NHWR_Core_Perks_Unarmored.esp": (1, 12, 3),
    "NHWR_Core_Perks_NPCMelee.esp": (1, 3, 0),
    "NHWR_Core_Perks_NPCBalance.esp": (2, 25, 0),
    "NHWR_Opt_Perk_ActionBoy.esp": (2, 6, 1),
}
HIDDEN_PERK_PLUGINS = {"NHWR_Core_Perks_NPCBalance.esp"}
RELOAD_SPEL_PREFIX = "NHWR_AbReload_"
RELOAD_SPEL_EFFECTS = 5
COMBAT_SPEL_EFFECTS = 7


def check_ascii(fname: str, rec: Record, tag: str, data: bytes) -> None:
    assert data.endswith(b"\0"), f"{fname} {rec.edid}: {tag} not zero-terminated"
    text = data[:-1].decode("latin1")
    assert all(32 <= ord(c) < 127 for c in text), f"{fname} {rec.edid}: non-ASCII {tag}"


def check_record(fname: str, esp: ParsedEsp, rec: Record, *, perk_plugin: bool) -> None:
    n_masters = len(esp.masters)
    assert (rec.fid >> 24) <= n_masters, f"{fname} {rec.edid}: bad master index in FormID {rec.fid:08X}"
    if (rec.fid >> 24) == n_masters:
        assert (rec.fid & 0xFFFFFF) in ESL_LOCAL_RANGE, (
            f"{fname} {rec.edid}: local ESL FormID out of range {rec.fid:08X}"
        )
    for tag in ("EDID", "FULL", "DESC"):
        for data in rec.all(tag):
            if tag == "DESC" and len(data) == 1:
                continue
            check_ascii(fname, rec, tag, data)
    if rec.sig in ("MGEF", "ALCH"):
        for data in rec.all("DNAM"):
            if len(data) == 1 and data == b"\0":
                continue
            check_ascii(fname, rec, "DNAM", data)

    in_perk_entry = False
    effects = 0
    for idx, (tag, data) in enumerate(rec.subs):
        if tag == "PRKE":
            assert not in_perk_entry, f"{fname} {rec.edid}: nested PRKE"
            in_perk_entry = True
        elif tag == "PRKF":
            assert in_perk_entry, f"{fname} {rec.edid}: unmatched PRKF"
            in_perk_entry = False
        elif tag == "CTDA":
            assert len(data) == 32, f"{fname} {rec.edid}: bad CTDA length {len(data)}"
            if data[0] & 1:
                next_is_ctda = idx + 1 < len(rec.subs) and rec.subs[idx + 1][0] == "CTDA"
                assert next_is_ctda, f"{fname} {rec.edid}: trailing OR flag on final CTDA"
        elif tag == "NNAM" and rec.sig == "PERK":
            nxt = struct.unpack("<I", data)[0]
            assert (nxt >> 24) < n_masters or nxt == 0, f"{fname} {rec.edid}: bad NNAM master index {nxt:08X}"
        elif tag == "EFID":
            effects += 1
    assert not in_perk_entry, f"{fname} {rec.edid}: unclosed PRKE"

    if perk_plugin:
        if fname not in HIDDEN_PERK_PLUGINS and rec.sig != "MESG":
            assert rec.first("FULL"), f"{fname} {rec.edid}: missing FULL"
        if rec.sig in ("PERK", "SPEL", "MESG"):
            assert rec.first("DESC") is not None, f"{fname} {rec.edid}: missing DESC"
        if rec.sig == "SPEL" and fname in ("NHWR_Core_Perks_Ranged.esp", "NHWR_Core_Perks_Combat.esp"):
            want = RELOAD_SPEL_EFFECTS if rec.edid.startswith(RELOAD_SPEL_PREFIX) else COMBAT_SPEL_EFFECTS
            assert effects == want, f"{fname} {rec.edid}: expected {want} effects on SPEL, got {effects}"


def verify_plugin(path: Path, seen: dict[tuple[str, int], str]) -> str:
    fname = path.name
    esp = verify_structure(path.read_bytes())
    assert esp.version == TES4_RECORD_VERSION, f"{fname}: bad TES4 record version {esp.version}"
    assert all(m.isascii() and m.lower().endswith((".esm", ".esp", ".esl")) for m in esp.masters), (
        f"{fname}: bad masters {esp.masters}"
    )
    perk_plugin = fname in EXPECTED_PERK_PLUGINS
    counts: dict[str, int] = {}
    for rec in esp.records():
        check_record(fname, esp, rec, perk_plugin=perk_plugin)
        counts[rec.sig] = counts.get(rec.sig, 0) + 1
        owner = fname if (rec.fid >> 24) == len(esp.masters) else esp.masters[rec.fid >> 24]
        key = (owner, rec.fid & 0xFFFFFF)
        assert key not in seen, f"Duplicate FormID {key[0]}|{key[1]:06X} ({rec.edid}) in {fname} and {seen[key]}"
        seen[key] = fname

    if perk_plugin:
        masters, perks, spels = EXPECTED_PERK_PLUGINS[fname]
        assert len(esp.masters) == masters, f"{fname}: expected {masters} masters, got {esp.masters}"
        assert counts.get("PERK", 0) == perks, f"{fname}: expected {perks} PERKs, got {counts.get('PERK', 0)}"
        assert counts.get("SPEL", 0) == spels, f"{fname}: expected {spels} SPELs, got {counts.get('SPEL', 0)}"
    summary = " ".join(f"{sig}={n}" for sig, n in sorted(counts.items()))
    return f"  OK {fname:44s} | {path.stat().st_size:7,d} B | masters={len(esp.masters)} | {summary}"


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n")[1].strip(), formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--mod", nargs="*", default=None, help="Mod selectors (alias or slug); default: all mods")
    args = parser.parse_args()

    mods = resolve_mods(args.mod)

    failures: list[str] = []
    total = 0
    seen: dict[tuple[str, int], str] = {}
    for mod in mods:
        esps = sorted(mod.root.glob("*.esp"))
        print(f"=== {mod.alias} ({mod.slug}): {len(esps)} ESP ===")
        for esp_path in esps:
            total += 1
            try:
                print(verify_plugin(esp_path, seen))
            except (AssertionError, struct.error, KeyError, StopIteration) as exc:
                failures.append(f"{esp_path.name}: {exc}")
                print(f"  FAIL {esp_path.name}: {exc}")
        if mod.alias == "NHWR":
            missing = [f for f in EXPECTED_PERK_PLUGINS if not (mod.root / f).exists()]
            failures += [f"missing expected perk plugin {f}" for f in missing]
            if (mod.root / "NHWR_Perks.esp").exists():
                failures.append("old monolithic NHWR_Perks.esp still exists (duplicate perk overrides)")

    if failures:
        print(f"\n{len(failures)} FAILURE(S):")
        for line in failures:
            print(" ", line)
        return 1
    print(f"\nALL {total} ESPs VERIFIED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
