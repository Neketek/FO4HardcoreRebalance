"""
Purpose: Verify every VanillaForm constant in src/common/esp_constants.py, every vanilla FormID in
         mods/*/src/configs/esp/*.yml, and every vanilla/DLC Plugin|FormID (plus inline # EDID comment) in
         active RobCo YAML configs against the installed Fallout 4 ESMs, and guard against bytes.fromhex()
         regressions in ESP builder code.
Prereqs: Fallout 4 install (FO4_DATA_DIR, default D:\\Modding\\StockGame\\Fallout 4\\Data).
Outputs: Verification report to stdout (exit code 0 on pass).
Usage:   uv run analysis/validate/verify_vanilla_forms.py [--refresh-cache]
"""

from __future__ import annotations

import argparse
import re
import sys
from typing import Any

from src.common.esp_constants import (
    ESL_LOCAL_MAX,
    ESL_LOCAL_MIN,
    FORMID_LOCAL_MASK,
    FORMID_MASTER_SHIFT,
    VANILLA_FORMS,
)
from src.common.paths import REPO_ROOT, discover_mods
from src.common.robco import load_config
from src.common.strings import string_tables
from src.common.vanilla import clear_vanilla_cache, game_fingerprint, vanilla_record, vanilla_records

HEX_FORMID_RE = re.compile(r"0x([0-9A-Fa-f]{6,8})\b")
ROBCO_FORMID_RE = re.compile(r"\b(Fallout4\.esm|DLCRobot\.esm|DLCCoast\.esm|DLCNukaWorld\.esm)\|([0-9A-Fa-f]{8})\b")
VANILLA_SIGS = (
    "ALCH",
    "AMDL",
    "AMMO",
    "ARMO",
    "AVIF",
    "DMGT",
    "ENCH",
    "EQUP",
    "EXPL",
    "GLOB",
    "GMST",
    "KYWD",
    "LVLI",
    "MGEF",
    "NPC_",
    "OMOD",
    "PERK",
    "RACE",
    "SPEL",
    "WEAP",
)
FORMID_KEYS = {
    "ability",
    "avif",
    "carry_weight",
    "companion_global",
    "effect",
    "energy",
    "form_id",
    "formid",
    "heal_rate",
    "max_health",
    "perk",
    "physical",
    "poison_damage_type",
}


def _all_vanilla_by_plugin_and_local() -> dict[tuple[str, int], tuple[str, str]]:
    """Build ``(esm_name, local_24bit_fid) -> (sig, edid)`` across all referenced vanilla signatures."""
    index: dict[tuple[str, int], tuple[str, str]] = {}
    for sig in VANILLA_SIGS:
        for rec in vanilla_records(sig):
            index[(rec["esm"], rec["fid"] & FORMID_LOCAL_MASK)] = (sig, rec["edid"])
    return index


def _walk_yaml_formids(node: Any, out: list[tuple[int, str | None]]) -> None:
    """Collect ``(formid, expected_edid_or_None)`` pairs from parsed ESP YAML config structures."""
    if isinstance(node, dict):
        edid = node.get("edid") if isinstance(node.get("edid"), str) else None
        for key, val in node.items():
            if key in FORMID_KEYS and isinstance(val, int) and not isinstance(val, bool):
                out.append((val, edid if key in ("formid", "form_id", "perk") else None))
            else:
                _walk_yaml_formids(val, out)
    elif isinstance(node, list):
        for item in node:
            _walk_yaml_formids(item, out)


def verify_constants() -> int:
    for form in VANILLA_FORMS:
        rec = vanilla_record(form.sig, form, plugin=form.plugin)
        assert rec["edid"] == form.edid, (
            f"VanillaForm mismatch for 0x{int(form):08X} ({form.plugin} {form.sig}): "
            f"expected EDID {form.edid!r}, got {rec['edid']!r}"
        )
    return len(VANILLA_FORMS)


def verify_yaml_configs(index: dict[tuple[str, int], tuple[str, str]]) -> tuple[int, int]:
    checked_vanilla = 0
    skipped_mod_owned = 0
    for mod in discover_mods():
        if not mod.esp_configs_dir.is_dir():
            continue
        for yml in sorted(mod.esp_configs_dir.glob("*.yml")):
            cfg = load_config(yml)
            masters = tuple(cfg.get("masters", ("Fallout4.esm",)))
            pairs: list[tuple[int, str | None]] = []
            _walk_yaml_formids(cfg, pairs)
            raw_hex = {int(m, 16) for m in HEX_FORMID_RE.findall(yml.read_text(encoding="utf-8"))}
            walked = {fid for fid, _ in pairs}
            assert raw_hex <= walked, (
                f"{yml.name}: uncategorized hex FormID(s) {[hex(x) for x in sorted(raw_hex - walked)]}"
            )
            for fid, expected_edid in pairs:
                master_idx = fid >> FORMID_MASTER_SHIFT
                local = fid & FORMID_LOCAL_MASK
                if master_idx >= len(masters) and ESL_LOCAL_MIN <= local <= ESL_LOCAL_MAX:
                    skipped_mod_owned += 1
                    continue
                assert master_idx < len(masters), f"{yml.name}: FormID 0x{fid:08X} master index out of range"
                plugin = masters[master_idx]
                hit = index.get((plugin, local))
                assert hit is not None, f"{yml.name}: vanilla FormID 0x{fid:08X} not found in {plugin}"
                _sig, actual_edid = hit
                if expected_edid is not None:
                    assert actual_edid == expected_edid, (
                        f"{yml.name}: FormID 0x{fid:08X} ({plugin}) EDID mismatch: "
                        f"expected {expected_edid!r}, got {actual_edid!r}"
                    )
                checked_vanilla += 1
    return checked_vanilla, skipped_mod_owned


def verify_robco_yaml_configs(index: dict[tuple[str, int], tuple[str, str]]) -> int:
    """Verify every vanilla/DLC Plugin|FormID and inline `# <EDID>` comment in active RobCo YAML configs."""
    checked = 0
    for mod in discover_mods():
        for yml in sorted(mod.configs_dir.rglob("*.yml")):
            if yml.parent.name == "esp" or yml.name == "docs.yml" or yml.name.endswith(".compute.config.yml"):
                continue
            cfg = load_config(yml)
            if not cfg.get("enabled", True):
                continue
            rel = yml.relative_to(REPO_ROOT).as_posix()
            for lineno, line in enumerate(yml.read_text(encoding="utf-8").splitlines(), 1):
                stripped = line.lstrip()
                if not stripped or stripped.startswith("#"):
                    continue
                code, _, comment = line.partition("#")
                for match in ROBCO_FORMID_RE.finditer(code):
                    esm, hx = match.group(1), match.group(2)
                    hit = index.get((esm, int(hx, 16)))
                    assert hit is not None, f"{rel}:{lineno}: vanilla FormID {esm}|{hx} not found in {esm}"
                    _sig, actual_edid = hit
                    comment_tok = comment.strip().split()[0] if comment.strip() else ""
                    assert comment_tok, f"{rel}:{lineno}: missing inline `# {actual_edid}` comment for {esm}|{hx}"
                    assert comment_tok.lower() == actual_edid.lower(), (
                        f"{rel}:{lineno}: {esm}|{hx} inline comment EDID mismatch: "
                        f"comment has {comment_tok!r}, ESM has {actual_edid!r}"
                    )
                    checked += 1
    return checked


def verify_no_hex_blobs() -> int:
    targets = sorted((REPO_ROOT / "src" / "common").glob("esp*.py"))
    for mod in discover_mods():
        if mod.esp_dir.is_dir():
            targets.extend(sorted(mod.esp_dir.glob("*.py")))
    offenders = [p.relative_to(REPO_ROOT).as_posix() for p in targets if "fromhex(" in p.read_text(encoding="utf-8")]
    assert not offenders, f"Hardcoded bytes.fromhex() blobs found in: {offenders}"
    return len(targets)


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify VanillaForm constants and ESP YAML FormIDs against the game.")
    parser.add_argument("--refresh-cache", action="store_true", help="Clear cached vanilla pickles before verifying.")
    args = parser.parse_args()
    if args.refresh_cache:
        removed = clear_vanilla_cache()
        string_tables.cache_clear()
        print(f"Cleared {removed} cached vanilla file(s).")

    fp, details = game_fingerprint()
    print(f"Game fingerprint: {fp}")
    for esm, (size, ver, count) in details.items():
        print(f"  {esm:18s} | {size:12,d} B | HEDR {ver:.2f} | {count:7,d} records")

    const_count = verify_constants()
    index = _all_vanilla_by_plugin_and_local()
    yaml_vanilla, yaml_local = verify_yaml_configs(index)
    robco_vanilla = verify_robco_yaml_configs(index)
    scanned = verify_no_hex_blobs()
    print(f"\nOK {const_count} VanillaForm constants verified against installed ESMs.")
    print(
        f"OK {yaml_vanilla} vanilla FormIDs in ESP YAML configs verified ({yaml_local} mod-owned ESL FormIDs skipped)."
    )
    print(f"OK {robco_vanilla} vanilla/DLC FormIDs and EDID comments in active RobCo YAML configs verified.")
    print(f"OK {scanned} ESP framework/builder modules verified free of bytes.fromhex() blobs.")
    print("\nALL VANILLA FORM ASSERTIONS PASSED!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
