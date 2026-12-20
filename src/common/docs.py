"""Shared Jinja2 documentation renderer producing 1-to-1 README.txt and NEXUS_DESCRIPTION.bbcode.txt.

Each active mod defines ``mods/<ModSlug>/src/configs/docs.yml`` (prose, layout, and static tables)
and optionally ``mods/<ModSlug>/src/docs_context.py`` (live balance data loaders). Shared author
messaging lives in root ``authors_note.yml`` and shared formatting filters in ``docs_format.py``.
"""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
from pathlib import Path
import re
from types import ModuleType
from typing import Any

import jinja2

from src.common.balance import load_ammo_formula, load_balance_basis, load_weapon_base
from src.common.docs_format import DOC_FILTERS
from src.common.paths import REPO_ROOT, ModInfo, resolve_mods
from src.common.robco import load_config

DOCS_TEMPLATES_DIR = REPO_ROOT / "src" / "templates" / "docs"
AUTHORS_NOTE_PATH = REPO_ROOT / "authors_note.yml"


@dataclass(frozen=True)
class DocsOutput:
    mod: ModInfo
    readme_path: Path
    nexus_path: Path
    readme_ok: bool
    nexus_ok: bool


def _load_context_module(mod: ModInfo) -> ModuleType | None:
    """Dynamically import ``mods/<ModSlug>/src/docs_context.py`` if present."""
    ctx_file = mod.src_dir / "docs_context.py"
    if not ctx_file.is_file():
        return None
    module_name = f"_nhfo_docs_context_{mod.slug}"
    spec = importlib.util.spec_from_file_location(module_name, ctx_file)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load docs context module from {ctx_file}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_shared_mod_contexts() -> dict[str, dict[str, Any]]:
    """Collect cross-mod shared summary data from any active mod's ``shared_context(mod)`` hook."""
    shared: dict[str, dict[str, Any]] = {}
    for mod in resolve_mods():
        module = _load_context_module(mod)
        if module is not None and hasattr(module, "shared_context"):
            shared[mod.alias.lower()] = module.shared_context(mod)
    return shared


def _build_live_context(mod: ModInfo, shared: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Assemble shared balance anchors, cross-mod shared summaries, and mod-specific live context."""
    basis = load_balance_basis()
    ctx: dict[str, Any] = {
        "mod": mod,
        "balance": {
            "human_health_min": basis.human_health_min,
            "human_health_max": basis.human_health_max,
            "ammo_formula": load_ammo_formula().as_dict(),
            "weapon_base": load_weapon_base().as_dict(),
        },
        **shared,
        "groups": {},
        "tables": {},
    }
    module = _load_context_module(mod)
    if module is not None and hasattr(module, "build_context"):
        mod_ctx = module.build_context(mod, shared)
        ctx.update(mod_ctx)
    return ctx


def _interpolate_node(node: Any, env: jinja2.Environment, ctx: dict[str, Any]) -> Any:
    """Recursively render Jinja2 expressions in string leaves and expand table/group/item refs."""
    if isinstance(node, str):
        if "{{" not in node and "{%" not in node:
            return node
        return env.from_string(node).render(**ctx)
    if isinstance(node, list):
        return [_interpolate_node(item, env, ctx) for item in node]
    if isinstance(node, dict):
        resolved = {k: _interpolate_node(v, env, ctx) for k, v in node.items()}
        if "table_ref" in resolved:
            ref = str(resolved["table_ref"])
            if ref not in ctx["tables"]:
                raise ValueError(f"Unknown table_ref {ref!r} (available: {sorted(ctx['tables'])})")
            resolved = {**ctx["tables"][ref], **resolved}
        if "groups_ref" in resolved:
            ref = str(resolved["groups_ref"])
            if ref not in ctx["groups"]:
                raise ValueError(f"Unknown groups_ref {ref!r} (available: {sorted(ctx['groups'])})")
            resolved = {**resolved, "groups": ctx["groups"][ref]}
        if "items_ref" in resolved:
            ref = str(resolved["items_ref"])
            cur: Any = ctx
            for part in ref.split("."):
                cur = cur[part]
            resolved = {**resolved, "items": list(cur)}
        return resolved
    return node


def _get_docs_jinja_env() -> jinja2.Environment:
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(DOCS_TEMPLATES_DIR)),
        undefined=jinja2.StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    env.filters.update(DOC_FILTERS)
    return env


def _normalize_output(text: str) -> str:
    text = text.replace("\r\n", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def render_mod_docs(
    mod: ModInfo,
    *,
    check: bool = False,
    shared_contexts: dict[str, dict[str, Any]] | None = None,
) -> DocsOutput:
    """Render (or verify) README.txt and NEXUS_DESCRIPTION.bbcode.txt for one mod."""
    docs_cfg_path = mod.configs_dir / "docs.yml"
    if not docs_cfg_path.is_file():
        raise FileNotFoundError(f"Mod documentation config not found: {docs_cfg_path}")

    raw_doc = load_config(docs_cfg_path)
    authors_note = load_config(AUTHORS_NOTE_PATH)
    shared = _load_shared_mod_contexts() if shared_contexts is None else shared_contexts
    live_ctx = _build_live_context(mod, shared)
    env = _get_docs_jinja_env()

    doc = _interpolate_node(raw_doc, env, live_ctx)
    note_keys = doc.get("authors_note_sections", [])
    render_ctx = {
        "doc": doc,
        "authors_note_title": authors_note.get("title", "Author's Note"),
        "authors_note_paragraphs": [authors_note["sections"][key] for key in note_keys],
        "github_url": authors_note.get("github_url", ""),
    }

    readme_text = _normalize_output(env.get_template("readme.txt.j2").render(**render_ctx))
    nexus_text = _normalize_output(env.get_template("nexus_description.bbcode.txt.j2").render(**render_ctx))

    readme_path = mod.root / "README.txt"
    nexus_path = mod.root / "NEXUS_DESCRIPTION.bbcode.txt"

    if check:
        readme_ok = (
            readme_path.is_file() and readme_path.read_text(encoding="utf-8").replace("\r\n", "\n") == readme_text
        )
        nexus_ok = nexus_path.is_file() and nexus_path.read_text(encoding="utf-8").replace("\r\n", "\n") == nexus_text
        return DocsOutput(
            mod=mod, readme_path=readme_path, nexus_path=nexus_path, readme_ok=readme_ok, nexus_ok=nexus_ok
        )

    readme_path.write_text(readme_text, encoding="utf-8", newline="\n")
    nexus_path.write_text(nexus_text, encoding="utf-8", newline="\n")
    return DocsOutput(mod=mod, readme_path=readme_path, nexus_path=nexus_path, readme_ok=True, nexus_ok=True)


def render_all_docs(mods: list[ModInfo], *, check: bool = False) -> tuple[int, int]:
    """Render or verify README.txt and NEXUS_DESCRIPTION.bbcode.txt for all given mods."""
    shared = _load_shared_mod_contexts()
    total_files = 0
    failed = 0
    for mod in mods:
        if not (mod.configs_dir / "docs.yml").is_file():
            continue
        res = render_mod_docs(mod, check=check, shared_contexts=shared)
        for path, ok in ((res.readme_path, res.readme_ok), (res.nexus_path, res.nexus_ok)):
            total_files += 1
            rel = path.relative_to(REPO_ROOT).as_posix()
            if check:
                status = "OK" if ok else "OUT OF DATE"
                print(f"[{status}] {rel}")
                if not ok:
                    failed += 1
            else:
                print(f"[RENDERED] {rel}")
    return total_files, failed
