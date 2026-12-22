"""Shared manifest packaging and safe local MO2 deployment utilities."""

from __future__ import annotations

import glob
import os
from pathlib import Path
import shutil
import stat
from typing import Any
import zipfile

import yaml

from src.common.fomod import build_fomod_bundle, has_fomod
from src.common.paths import DEPLOY_CONFIG, DIST_DIR, REPO_ROOT, ModInfo


def load_manifest(mod: ModInfo) -> tuple[str, list[Path]]:
    """Read and validate mods/<ModSlug>/package.yml."""
    if not mod.package_config.is_file():
        raise FileNotFoundError(f"Package manifest not found: {mod.package_config}")

    with mod.package_config.open("r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)

    if not isinstance(cfg, dict) or not cfg.get("mod_name") or not cfg.get("files"):
        raise ValueError(f"{mod.package_config} must define non-empty 'mod_name' and 'files'")

    mod_name = str(cfg["mod_name"])
    mod_root = mod.root.resolve()
    files: list[Path] = []
    seen: set[Path] = set()

    for raw_entry in cfg["files"]:
        entry = str(raw_entry)
        rel = Path(entry)
        if rel.is_absolute():
            raise ValueError(f"Manifest path must be relative: {entry}")

        if glob.has_magic(entry):
            matches = sorted(p for p in mod_root.glob(entry) if p.is_file())
            if not matches:
                raise FileNotFoundError(f"Manifest glob matched no files ({mod.slug}): {entry}")
            for match in matches:
                resolved = match.resolve()
                if mod_root not in resolved.parents:
                    raise ValueError(f"Manifest path escapes mod root: {entry}")
                if resolved not in seen:
                    seen.add(resolved)
                    files.append(resolved)
        else:
            resolved = (mod_root / rel).resolve()
            if mod_root not in resolved.parents:
                raise ValueError(f"Manifest path escapes mod root: {entry}")
            if not resolved.is_file():
                raise FileNotFoundError(f"Manifest file missing ({mod.slug}): {entry}")
            if resolved in seen:
                raise ValueError(f"Duplicate entry in manifest ({mod.slug}): {entry}")
            seen.add(resolved)
            files.append(resolved)

    return mod_name, files


def package_mod(
    mod: ModInfo,
    *,
    version: str = "",
    out_zip: Path | None = None,
    verbose: bool = True,
    fomod: bool | None = None,
) -> tuple[Path, int]:
    """Package files declared in mod.package_config into a release zip archive.

    When ``fomod`` is ``None`` (default), automatically builds a MO2/Vortex FOMOD zip if
    ``mods/<ModSlug>/src/configs/fomod.yml`` exists. Pass ``fomod=False`` for flat local MO2 deploys.
    """
    mod_name, files = load_manifest(mod)

    if out_zip is None:
        suffix = f"-v{version.lstrip('v')}" if version else ""
        out_zip = DIST_DIR / f"{mod_name}{suffix}.zip"

    use_fomod = has_fomod(mod) if fomod is None else fomod
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    mod_root = mod.root.resolve()
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        if use_fomod:
            bundle = build_fomod_bundle(mod, files, version=version)
            zf.writestr("fomod/info.xml", bundle.info_xml.encode("utf-8"))
            zf.writestr("fomod/ModuleConfig.xml", bundle.module_config_xml.encode("utf-8"))
            if verbose:
                print("  + fomod/info.xml")
                print("  + fomod/ModuleConfig.xml")
            for src_path, arcname in bundle.archive_entries:
                zf.write(src_path, arcname)
                if verbose:
                    print(f"  + {arcname}")
            return out_zip, len(bundle.archive_entries) + 2

        for p in files:
            arcname = p.relative_to(mod_root).as_posix()
            zf.write(p, arcname)
            if verbose:
                print(f"  + {arcname}")

    return out_zip, len(files)


def copy_release_sidecars(
    mod: ModInfo,
    *,
    version: str,
    out_dir: Path,
) -> tuple[list[Path], list[Path]]:
    """Copy versioned changelog and Nexus description next to the release zip.

    Returns (copied_paths, missing_source_paths).
    """
    ver = version.lstrip("v")
    if not ver:
        return [], []

    out_dir.mkdir(parents=True, exist_ok=True)
    pairs = [
        (
            mod.root / "changelogs" / f"{mod.mod_name}_{ver}.changelog.txt",
            out_dir / f"{mod.mod_name}-v{ver}.changelog.txt",
        ),
        (
            mod.root / "NEXUS_DESCRIPTION.bbcode.txt",
            out_dir / f"{mod.mod_name}-v{ver}.description.bbcode.txt",
        ),
    ]
    copied: list[Path] = []
    missing: list[Path] = []
    for src, dst in pairs:
        if src.is_file():
            shutil.copy2(src, dst)
            copied.append(dst)
        else:
            missing.append(src)
    return copied, missing


def load_deploy_config(config_path: Path = DEPLOY_CONFIG) -> tuple[Path, set[str]]:
    """Load target MO2 mods root and preserved filenames from deploy.yml."""
    if not config_path.is_file():
        raise FileNotFoundError(f"Deploy config not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as fh:
        cfg: dict[str, Any] = yaml.safe_load(fh)

    if not isinstance(cfg, dict) or not cfg.get("mo2_mods_dir"):
        raise ValueError(f"{config_path} must define 'mo2_mods_dir'")

    raw_dir = Path(str(cfg["mo2_mods_dir"]))
    mo2_mods_dir = raw_dir.resolve() if raw_dir.is_absolute() else (REPO_ROOT / raw_dir).resolve()
    preserve = {str(name).lower() for name in cfg.get("preserve_files", [])}
    return mo2_mods_dir, preserve


def _handle_remove_readonly(func: Any, path: str, _exc: BaseException) -> None:
    """Clear read-only attribute on Windows (e.g. legacy .git pack files) and retry removal."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def clean_dist(dist_dir: Path = DIST_DIR, *, dry_run: bool = False) -> list[str]:
    """Remove all files and subdirectories inside dist/ (keeping dist/ itself). Returns removed names."""
    resolved = dist_dir.resolve()
    repo_resolved = REPO_ROOT.resolve()
    if resolved == repo_resolved or repo_resolved not in resolved.parents:
        raise ValueError(f"Refusing to clean path outside monorepo: {resolved}")
    if not resolved.is_dir():
        return []

    removed: list[str] = []
    for child in sorted(resolved.iterdir(), key=lambda p: p.name.lower()):
        removed.append(child.name)
        if not dry_run:
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child, onexc=_handle_remove_readonly)
            else:
                try:
                    child.unlink()
                except PermissionError:
                    os.chmod(child, stat.S_IWRITE)
                    child.unlink()
    return removed


def clear_and_unzip(
    zip_path: Path,
    target_dir: Path,
    *,
    expected_parent: Path,
    preserve: set[str],
    dry_run: bool = False,
) -> tuple[list[str], list[str]]:
    """Safely clear target_dir (keeping preserved files) and extract zip_path into it.

    Returns (removed_names, extracted_names).
    """
    resolved_parent = expected_parent.resolve()
    resolved_target = target_dir.resolve()
    repo_resolved = REPO_ROOT.resolve()

    if resolved_target.parent != resolved_parent:
        raise ValueError(f"Refusing to clear {resolved_target}: not a direct child of {resolved_parent}")
    if resolved_target == repo_resolved or repo_resolved in resolved_target.parents:
        raise ValueError(f"Refusing to clear path inside monorepo: {resolved_target}")
    if resolved_target in repo_resolved.parents:
        raise ValueError(f"Refusing to clear ancestor of monorepo: {resolved_target}")

    removed: list[str] = []
    if resolved_target.exists():
        for child in sorted(resolved_target.iterdir(), key=lambda p: p.name.lower()):
            if child.name.lower() in preserve:
                continue
            removed.append(child.name)
            if not dry_run:
                if child.is_dir() and not child.is_symlink():
                    shutil.rmtree(child, onexc=_handle_remove_readonly)
                else:
                    try:
                        child.unlink()
                    except PermissionError:
                        os.chmod(child, stat.S_IWRITE)
                        child.unlink()
    elif not dry_run:
        resolved_target.mkdir(parents=True, exist_ok=True)

    extracted: list[str] = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            dest = (resolved_target / info.filename).resolve()
            if dest != resolved_target and resolved_target not in dest.parents:
                raise ValueError(f"Refusing zip-slip entry {info.filename!r} in {zip_path}")
            extracted.append(info.filename)
        if not dry_run:
            zf.extractall(resolved_target)

    return removed, extracted
