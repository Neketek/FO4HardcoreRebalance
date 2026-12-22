"""Config-driven FOMOD installer generator for MO2 and Vortex release zips.

Each mod opting into a FOMOD installer defines ``mods/<ModSlug>/src/configs/fomod.yml``.
Descriptions may use the same Jinja2 expressions and ``DOC_FILTERS`` available in ``docs.yml``
(loaded via ``src.common.docs``) so FOMOD text never drifts from mod configs.

Every file declared in ``package.yml`` that is not assigned to an optional FOMOD plugin is placed
under ``00_Core/`` and installed unconditionally via ``<requiredInstallFiles>``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

import jinja2

from src.common.docs import _build_live_context, _get_docs_jinja_env, _interpolate_node, _load_shared_mod_contexts
from src.common.docs_format import format_plain
from src.common.paths import REPO_ROOT, ModInfo
from src.common.robco import load_config

FOMOD_TEMPLATES_DIR = REPO_ROOT / "src" / "templates" / "fomod"
CORE_DIR_NAME = "00_Core"
VALID_GROUP_TYPES = frozenset({"SelectAny", "SelectAll", "SelectExactlyOne", "SelectAtMostOne", "SelectAtLeastOne"})
VALID_PLUGIN_TYPES = frozenset({"Required", "Recommended", "Optional", "NotUsable", "CouldBeUsable"})


@dataclass(frozen=True)
class FomodBundle:
    """Rendered XML payloads plus ``(source_disk_path, zip_arcname)`` pairs for a FOMOD release zip."""

    info_xml: str
    module_config_xml: str
    archive_entries: list[tuple[Path, str]]
    core_files: list[str]
    optional_files: list[str]


def fomod_config_path(mod: ModInfo) -> Path:
    return mod.configs_dir / "fomod.yml"


def has_fomod(mod: ModInfo) -> bool:
    return fomod_config_path(mod).is_file()


def _get_fomod_jinja_env() -> jinja2.Environment:
    return jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(FOMOD_TEMPLATES_DIR)),
        undefined=jinja2.StrictUndefined,
        autoescape=jinja2.select_autoescape(["xml", "j2"]),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )


def _norm_rel(path_str: str) -> str:
    return Path(path_str).as_posix().lstrip("/")


def _to_win_path(posix_rel: str) -> str:
    return posix_rel.replace("/", "\\")


def build_fomod_bundle(
    mod: ModInfo,
    manifest_files: list[Path],
    *,
    version: str = "",
    shared_contexts: dict[str, dict[str, Any]] | None = None,
) -> FomodBundle:
    """Resolve ``fomod.yml`` against ``manifest_files`` and render validated FOMOD XMLs."""
    cfg_path = fomod_config_path(mod)
    if not cfg_path.is_file():
        raise FileNotFoundError(f"FOMOD config not found: {cfg_path}")

    raw_cfg = load_config(cfg_path)
    shared = _load_shared_mod_contexts() if shared_contexts is None else shared_contexts
    live_ctx = _build_live_context(mod, shared)
    docs_env = _get_docs_jinja_env()
    cfg: dict[str, Any] = _interpolate_node(raw_cfg, docs_env, live_ctx)

    mod_root = mod.root.resolve()
    manifest_by_rel: dict[str, Path] = {p.relative_to(mod_root).as_posix(): p for p in manifest_files}

    claimed: dict[str, str] = {}  # manifest rel -> option folder
    archive_entries: list[tuple[Path, str]] = []
    optional_files: list[str] = []
    rendered_steps: list[dict[str, Any]] = []

    for step in cfg.get("steps", []):
        rendered_groups: list[dict[str, Any]] = []
        for group in step.get("groups", []):
            gtype = str(group["type"])
            if gtype not in VALID_GROUP_TYPES:
                raise ValueError(f"{cfg_path}: invalid FOMOD group type {gtype!r}")
            rendered_plugins: list[dict[str, Any]] = []
            for plugin in group.get("plugins", []):
                ptype = str(plugin.get("type", "Optional"))
                if ptype not in VALID_PLUGIN_TYPES:
                    raise ValueError(f"{cfg_path}: invalid FOMOD plugin type {ptype!r}")
                folder = str(plugin.get("folder", "")).strip().strip("/\\")
                raw_files = [str(f) for f in plugin.get("files", [])]
                if raw_files and not folder:
                    raise ValueError(f"{cfg_path}: plugin {plugin['name']!r} declares files without a 'folder'")
                if folder == CORE_DIR_NAME:
                    raise ValueError(
                        f"{cfg_path}: plugin {plugin['name']!r} cannot use reserved folder {CORE_DIR_NAME}"
                    )

                mapped_files: list[dict[str, str]] = []
                for rf in raw_files:
                    rel = _norm_rel(rf)
                    if rel not in manifest_by_rel:
                        raise FileNotFoundError(
                            f"{cfg_path}: FOMOD option {plugin['name']!r} references {rel!r}, "
                            f"which is not in {mod.package_config.name}"
                        )
                    if rel in claimed:
                        raise ValueError(
                            f"{cfg_path}: {rel!r} is claimed by multiple FOMOD options ({claimed[rel]!r}, {folder!r})"
                        )
                    claimed[rel] = folder
                    arc_source = f"{folder}/{rel}"
                    archive_entries.append((manifest_by_rel[rel], arc_source))
                    optional_files.append(rel)
                    mapped_files.append({"win_source": _to_win_path(arc_source), "win_dest": _to_win_path(rel)})

                rendered_plugins.append(
                    {
                        "name": format_plain(str(plugin["name"])),
                        "description": format_plain(str(plugin["description"])).strip(),
                        "type": ptype,
                        "mapped_files": mapped_files,
                    }
                )
            rendered_groups.append({"name": str(group["name"]), "type": gtype, "plugins": rendered_plugins})
        rendered_steps.append({"name": str(step["name"]), "groups": rendered_groups})

    core_files: list[str] = []
    for rel, src_path in sorted(manifest_by_rel.items()):
        if rel not in claimed:
            core_files.append(rel)
            archive_entries.append((src_path, f"{CORE_DIR_NAME}/{rel}"))

    if not core_files:
        raise ValueError(f"{cfg_path}: {CORE_DIR_NAME} has zero files after assigning optional FOMOD modules")

    xml_env = _get_fomod_jinja_env()
    info_xml = xml_env.get_template("info.xml.j2").render(
        name=str(cfg.get("name", mod.mod_name)),
        author=str(cfg.get("author", "Neketek")),
        version=version.lstrip("v") or str(cfg.get("version", "dev")),
        website=str(cfg.get("website", "")),
        description=format_plain(str(cfg.get("description", ""))).strip(),
    )
    module_config_xml = xml_env.get_template("ModuleConfig.xml.j2").render(
        module_name=str(cfg.get("module_name", cfg.get("name", mod.mod_name))),
        core_dir=CORE_DIR_NAME,
        steps=rendered_steps,
    )

    bundle = FomodBundle(
        info_xml=info_xml,
        module_config_xml=module_config_xml,
        archive_entries=sorted(archive_entries, key=lambda pair: pair[1]),
        core_files=core_files,
        optional_files=sorted(optional_files),
    )
    verify_fomod_bundle(bundle, mod_label=mod.slug)
    return bundle


def verify_fomod_bundle(bundle: FomodBundle, *, mod_label: str = "") -> None:
    """Validate XML well-formedness, unresolved template syntax, and archive path integrity."""
    prefix = f"{mod_label}: " if mod_label else ""
    for label, xml_text in (("fomod/info.xml", bundle.info_xml), ("fomod/ModuleConfig.xml", bundle.module_config_xml)):
        if "{{" in xml_text or "}}" in xml_text or "{%" in xml_text:
            raise ValueError(f"{prefix}{label} contains unresolved Jinja2 syntax")
        try:
            ET.fromstring(xml_text)
        except ET.ParseError as exc:
            raise ValueError(f"{prefix}{label} is not valid XML: {exc}") from exc

    arcnames = {arc for _, arc in bundle.archive_entries}
    if len(arcnames) != len(bundle.archive_entries):
        raise ValueError(f"{prefix}duplicate archive entry detected in FOMOD bundle")

    root = ET.fromstring(bundle.module_config_xml)
    for folder_el in root.findall(".//folder"):
        src = folder_el.attrib["source"].replace("\\", "/").rstrip("/")
        if not any(a.startswith(f"{src}/") for a in arcnames):
            raise ValueError(f"{prefix}ModuleConfig.xml references empty/missing folder {src!r}")
    for file_el in root.findall(".//file"):
        src = file_el.attrib["source"].replace("\\", "/")
        if src not in arcnames:
            raise ValueError(f"{prefix}ModuleConfig.xml references missing file {src!r}")
