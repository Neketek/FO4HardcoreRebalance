"""Monorepo path layout and per-mod discovery helpers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
MODS_DIR = REPO_ROOT / "mods"
DIST_DIR = REPO_ROOT / "dist"
DEPLOY_CONFIG = REPO_ROOT / "deploy.yml"
ANALYSIS_DIR = REPO_ROOT / "analysis"


@dataclass(frozen=True)
class ModInfo:
    slug: str
    mod_name: str
    alias: str
    root: Path
    package_config: Path
    src_dir: Path
    configs_dir: Path
    templates_dir: Path
    renderers_dir: Path
    esp_dir: Path
    esp_configs_dir: Path
    robco_out_dir: Path
    archived: bool = False


def _read_package_meta(package_config: Path) -> tuple[str, bool]:
    with package_config.open("r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    if not isinstance(cfg, dict) or not cfg.get("mod_name"):
        raise ValueError(f"{package_config} must define a non-empty 'mod_name'")
    return str(cfg["mod_name"]), bool(cfg.get("archived", False))


def _build_mod_info(mod_root: Path) -> ModInfo:
    resolved = mod_root.resolve()
    package_config = resolved / "package.yml"
    if not package_config.is_file():
        raise FileNotFoundError(f"Package manifest not found: {package_config}")
    slug = resolved.name
    alias = "".join(ch for ch in slug if ch.isupper()) or slug.upper()
    src_dir = resolved / "src"
    mod_name, archived = _read_package_meta(package_config)
    return ModInfo(
        slug=slug,
        mod_name=mod_name,
        alias=alias,
        root=resolved,
        package_config=package_config,
        src_dir=src_dir,
        configs_dir=src_dir / "configs",
        templates_dir=src_dir / "templates",
        renderers_dir=src_dir / "renderers",
        esp_dir=src_dir / "esp",
        esp_configs_dir=src_dir / "configs" / "esp",
        robco_out_dir=resolved / "F4SE" / "Plugins" / "RobCo_Patcher",
        archived=archived,
    )


def discover_mods() -> list[ModInfo]:
    """Return sorted ModInfo entries for every mod under mods/*/package.yml."""
    if not MODS_DIR.is_dir():
        return []
    mods: list[ModInfo] = []
    for pkg_cfg in sorted(MODS_DIR.glob("*/package.yml")):
        mods.append(_build_mod_info(pkg_cfg.parent))
    return mods


def resolve_mods(selectors: list[str] | None = None, *, include_archived: bool = False) -> list[ModInfo]:
    """Return active mods (skipping archived unless requested), or the subset matching selectors."""
    all_mods = discover_mods()
    if not all_mods:
        raise FileNotFoundError(f"No mods with package.yml found under {MODS_DIR}")
    if not selectors:
        return [mod for mod in all_mods if include_archived or not mod.archived]

    lookup: dict[str, ModInfo] = {}
    for mod in all_mods:
        lookup[mod.slug.lower()] = mod
        lookup[mod.alias.lower()] = mod
        lookup[mod.mod_name.lower()] = mod

    selected: list[ModInfo] = []
    seen: set[str] = set()
    for raw in selectors:
        mod = lookup.get(raw.strip().lower())
        if mod is None:
            available = ", ".join(f"{m.slug} ({m.alias})" for m in all_mods)
            raise ValueError(f"Unknown mod selector {raw!r}. Available: {available}")
        if mod.slug not in seen:
            seen.add(mod.slug)
            selected.append(mod)
    return selected


def mod_from_path(path: str | Path) -> ModInfo:
    """Resolve the owning ModInfo for any path inside mods/<ModSlug>/..."""
    resolved = Path(path).resolve()
    mods_root = MODS_DIR.resolve()
    try:
        rel = resolved.relative_to(mods_root)
    except ValueError as exc:
        raise ValueError(f"Path is not inside {mods_root}: {resolved}") from exc
    if not rel.parts:
        raise ValueError(f"Path must point inside a mod directory: {resolved}")
    return _build_mod_info(mods_root / rel.parts[0])
