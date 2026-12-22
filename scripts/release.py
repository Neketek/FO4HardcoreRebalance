#!/usr/bin/env python3
"""Unified Release Orchestrator.

Automates the full monorepo release workflow for NHHR, NHWR, and NHWRP under a
single shared SemVer version (`v<ver>`):

  1. Validate SemVer version and confirm Git tag `v<ver>` does not already exist.
  2. Verify every mod has its release changelog (`changelogs/<ModName>_<ver>.changelog.txt`)
     and Nexus description (`NEXUS_DESCRIPTION.bbcode.txt`).
  3. Run all verification gates (RobCo `--check`, docs `--check`, ESP `--check`, Ruff lint/format,
     and all 5 validators under `analysis/validate/`).
  4. Commit pending release changes (if any) and create annotated Git tag `v<ver>`.
  5. Package all three mods into `dist/`, placing `<ModName>-v<ver>.zip`,
     `<ModName>-v<ver>.changelog.txt`, and `<ModName>-v<ver>.description.bbcode.txt`
     side-by-side, and verify every packaged `.esp` is a real binary TES4 plugin.

Note: This script never pushes to the remote; push manually with:
  git push && git push --tags

Usage:
  uv run scripts/release.py 2.0.0 --dry-run
  uv run scripts/release.py 2.0.0 --clean
  uv run scripts/release.py 2.0.0 --message "Release v2.0.0: 1x DR/ER rebalance"
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

from src.common.fomod import has_fomod
from src.common.packaging import clean_dist, copy_release_sidecars, package_mod
from src.common.paths import REPO_ROOT, resolve_mods

SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$")

VERIFICATION_COMMANDS: list[tuple[str, list[str]]] = [
    ("RobCo INI check", [sys.executable, "scripts/render_all.py", "--check"]),
    ("Mod docs check", [sys.executable, "scripts/render_docs.py", "--check"]),
    ("ESP binary check", [sys.executable, "scripts/build_esps.py", "--check"]),
    ("Ruff lint", ["ruff", "check"]),
    ("Ruff format", ["ruff", "format", "--check"]),
    ("C++ clang-format", [sys.executable, "scripts/format_cpp.py", "--check"]),
    ("Validate NHHR", [sys.executable, "analysis/validate/validate_nhhr.py"]),
    ("Validate NHWR", [sys.executable, "analysis/validate/validate_nhwr.py"]),
    ("Validate NHWRP", [sys.executable, "analysis/validate/validate_patches.py"]),
    ("Verify ESPs", [sys.executable, "analysis/validate/verify_esps.py"]),
    ("Verify vanilla FormIDs", [sys.executable, "analysis/validate/verify_vanilla_forms.py"]),
    ("Validate FOMODs", [sys.executable, "analysis/validate/validate_fomod.py"]),
]


def _run(cmd: list[str], *, capture: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=REPO_ROOT,
        text=True,
        capture_output=capture,
        check=False,
    )


def _git_output(args: list[str]) -> subprocess.CompletedProcess[str]:
    return _run(["git", *args], capture=True)


def _verify_zip_esps(zip_path: Path) -> int:
    """Confirm every .esp inside zip_path starts with the TES4 header (not a Git LFS pointer)."""
    esp_count = 0
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.filename.lower().endswith(".esp"):
                esp_count += 1
                magic = zf.read(info.filename)[:4]
                if magic != b"TES4":
                    raise RuntimeError(
                        f"{zip_path.name}: {info.filename} is not a valid TES4 binary (header={magic!r})"
                    )
    return esp_count


def _verify_zip_fomod(zip_path: Path) -> None:
    """Confirm a FOMOD zip contains valid fomod/info.xml + ModuleConfig.xml referencing real zip entries."""
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
        for req in ("fomod/info.xml", "fomod/ModuleConfig.xml"):
            if req not in names:
                raise RuntimeError(f"{zip_path.name}: missing {req}")
            ET.fromstring(zf.read(req).decode("utf-8"))
        root = ET.fromstring(zf.read("fomod/ModuleConfig.xml").decode("utf-8"))
        for folder_el in root.findall(".//folder"):
            src = folder_el.attrib["source"].replace("\\", "/").rstrip("/")
            if not any(n.startswith(f"{src}/") for n in names):
                raise RuntimeError(f"{zip_path.name}: FOMOD folder {src!r} has no files in archive")
        for file_el in root.findall(".//file"):
            src = file_el.attrib["source"].replace("\\", "/")
            if src not in names:
                raise RuntimeError(f"{zip_path.name}: FOMOD file {src!r} missing from archive")


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate, commit, tag, and package a unified monorepo release.")
    parser.add_argument("version", help="Unified SemVer release version (e.g. 2.0.0 or v2.0.0).")
    parser.add_argument(
        "--message",
        "-m",
        default="",
        help="Optional Git commit/tag message (defaults to 'Release v<version>').",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run all preflight checks and show planned actions without committing, tagging, or writing dist/.",
    )
    parser.add_argument(
        "--skip-checks",
        action="store_true",
        help="Skip render/ESP/Ruff/validator verification gates.",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Clean all existing files from dist/ before packaging release artifacts.",
    )
    args = parser.parse_args()

    ver = args.version.lstrip("v")
    if not SEMVER_RE.match(ver):
        print(f"Error: invalid SemVer version {args.version!r} (expected e.g. 2.0.0).", file=sys.stderr)
        sys.exit(1)

    tag = f"v{ver}"
    message = args.message.strip() or f"Release {tag}"
    mods = resolve_mods()

    print(f"=== Step 1: Preflight ({tag}) ===")
    tag_check = _git_output(["rev-parse", "--verify", f"refs/tags/{tag}"])
    if tag_check.returncode == 0:
        print(f"Error: Git tag {tag} already exists.", file=sys.stderr)
        sys.exit(1)
    print(f"  [OK] Tag {tag} is available")

    missing_docs: list[Path] = []
    for mod in mods:
        changelog = mod.root / "changelogs" / f"{mod.mod_name}_{ver}.changelog.txt"
        desc = mod.root / "NEXUS_DESCRIPTION.bbcode.txt"
        for doc in (changelog, desc):
            if not doc.is_file() or not doc.read_text(encoding="utf-8").strip():
                missing_docs.append(doc)
            else:
                print(f"  [OK] {doc.relative_to(REPO_ROOT).as_posix()}")

    if missing_docs:
        print("\nError: missing or empty release document(s):", file=sys.stderr)
        for doc in missing_docs:
            print(f"  - {doc.relative_to(REPO_ROOT).as_posix()}", file=sys.stderr)
        sys.exit(1)

    if not args.skip_checks:
        print("\n=== Step 2: Verification Gates ===")
        for label, cmd in VERIFICATION_COMMANDS:
            print(f"  -> {label}...")
            res = _run(cmd, capture=True)
            if res.returncode != 0:
                print(f"\nFAIL: {label} exited with code {res.returncode}", file=sys.stderr)
                if res.stdout:
                    print(res.stdout, file=sys.stderr)
                if res.stderr:
                    print(res.stderr, file=sys.stderr)
                sys.exit(res.returncode)
            print(f"  [OK] {label}")
    else:
        print("\n=== Step 2: Verification Gates (SKIPPED) ===")

    print("\n=== Step 3: Git Commit & Tag ===")
    status = _git_output(["status", "--porcelain"])
    if status.returncode != 0:
        print(status.stderr, file=sys.stderr)
        sys.exit(status.returncode)

    dirty_lines = [line for line in status.stdout.splitlines() if line.strip()]
    if args.dry_run:
        if dirty_lines:
            print(f"  [DRY-RUN] Would stage and commit {len(dirty_lines)} changed path(s): {message!r}")
        else:
            print("  [DRY-RUN] Working tree is clean; would tag current HEAD")
        print(f"  [DRY-RUN] Would create annotated tag {tag}")
        print("\n=== Step 4: Package Release Artifacts (DRY-RUN) ===")
        if args.clean:
            removed = clean_dist(dry_run=True)
            print(f"  [DRY-RUN] Would clean {len(removed)} item(s) from dist/")
        for mod in mods:
            print(f"  [DRY-RUN] Would package {mod.mod_name}-{tag}.zip + changelog + description -> dist/")
        print("\nDry run passed cleanly.")
        return

    if dirty_lines:
        add_res = _run(["git", "add", "-A"])
        if add_res.returncode != 0:
            sys.exit(add_res.returncode)
        commit_res = _run(["git", "commit", "-m", message])
        if commit_res.returncode != 0:
            sys.exit(commit_res.returncode)
    else:
        print("  Working tree is already clean; tagging current HEAD.")

    tag_res = _run(["git", "tag", "-a", tag, "-m", message])
    if tag_res.returncode != 0:
        sys.exit(tag_res.returncode)
    print(f"  [OK] Created tag {tag}")

    print("\n=== Step 4: Package Release Artifacts ===")
    if args.clean:
        removed = clean_dist()
        print(f"  Cleaned {len(removed)} item(s) from dist/")
    artifacts: list[Path] = []
    for mod in mods:
        print(f"--- {mod.mod_name} ({mod.slug}) ---")
        out_zip, count = package_mod(mod, version=ver, verbose=False)
        esp_count = _verify_zip_esps(out_zip)
        if has_fomod(mod):
            _verify_zip_fomod(out_zip)
        fomod_tag = ", FOMOD" if has_fomod(mod) else ""
        print(f"  + {out_zip.name} ({count} files, {esp_count} TES4 ESPs{fomod_tag}, {out_zip.stat().st_size:,} bytes)")
        artifacts.append(out_zip)

        copied, missing = copy_release_sidecars(mod, version=ver, out_dir=out_zip.parent)
        if missing:
            print(f"Error: missing sidecar(s): {missing}", file=sys.stderr)
            sys.exit(1)
        for path in copied:
            print(f"  + {path.name}")
            artifacts.append(path)

    print(f"\n=== Release {tag} Ready ({len(artifacts)} files in dist/) ===")
    print("Next step (when ready to publish): git push && git push --tags")


if __name__ == "__main__":
    main()
