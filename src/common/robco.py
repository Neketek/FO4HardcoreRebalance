"""Shared helpers for mirrored RobCo Patcher Jinja2 renderers."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
import importlib.util
from pathlib import Path
import re
import struct
import sys
from typing import Any

import jinja2
import yaml

from src.common.paths import REPO_ROOT, ModInfo, mod_from_path


@dataclass(frozen=True)
class PatchPaths:
    mod: ModInfo
    rel_key: str
    config_path: Path
    template_rel: str
    output_path: Path


def resolve_paths(renderer_file: str | Path) -> PatchPaths:
    """Derive mirrored config, template, and RobCo INI paths from a renderer path."""
    resolved = Path(renderer_file).resolve()
    mod = mod_from_path(resolved)
    rel = resolved.relative_to(mod.renderers_dir)
    template_rel = rel.with_suffix(".j2").as_posix()
    config_path = mod.configs_dir / rel.with_suffix(".yml")
    output_path = mod.robco_out_dir / Path(template_rel).with_suffix(".ini")
    return PatchPaths(
        mod=mod,
        rel_key=rel.with_suffix("").as_posix(),
        config_path=config_path,
        template_rel=template_rel,
        output_path=output_path,
    )


def load_config(config_path: Path) -> dict[str, Any]:
    with config_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Expected YAML mapping in {config_path}")
    return data


def format_range(value: int | float | list[int | float]) -> str:
    """Format scalar as 'X' or 2-element list as 'min~max' (collapsing equal bounds to 'X')."""
    if isinstance(value, (list, tuple)):
        if len(value) != 2:
            raise ValueError(f"Range must have exactly 2 elements, got {value!r}")
        if value[0] == value[1]:
            return str(value[0])
        return f"{value[0]}~{value[1]}"
    return str(value)


def format_human_range(value: int | float | list[int | float]) -> str:
    """Format scalar as 'X' or 2-element list as 'min-max' (collapsing equal bounds to 'X')."""
    if isinstance(value, (list, tuple)):
        if len(value) != 2:
            raise ValueError(f"Range must have exactly 2 elements, got {value!r}")
        if value[0] == value[1]:
            return str(value[0])
        return f"{value[0]}-{value[1]}"
    return str(value)


def format_damage_types(typed_damage: dict[str, int | float], dt_map: dict[str, str]) -> str:
    """Format RobCo changeDamageTypes expression from YAML damage_types mapping."""
    return ",".join(f"{dt_map[k]}={v}" for k, v in typed_damage.items())


def get_jinja_env(templates_dir: Path) -> jinja2.Environment:
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(templates_dir)),
        undefined=jinja2.StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    env.filters["robco_range"] = format_range
    env.filters["human_range"] = format_human_range
    env.filters["comma"] = lambda items: ",".join(str(x) for x in items)
    return env


def _prune_empty_dirs(directory: Path, stop_at: Path) -> None:
    """Remove empty parent directories created for a disabled patch up to (not including) stop_at."""
    current = directory.resolve()
    limit = stop_at.resolve()
    while current != limit and limit in current.parents:
        try:
            current.rmdir()
        except OSError:
            break
        current = current.parent


def render_patch(
    renderer_file: str | Path,
    transform: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
    *,
    config_path: str | Path | None = None,
    check: bool = False,
) -> tuple[PatchPaths, bool]:
    """Render one RobCo Patcher INI from its mirrored config & template.

    Configs with ``enabled: false`` are skipped and any existing output INI is removed.
    Pass config_path to read from a shared YAML config instead of the default mirrored path.

    Returns (paths, up_to_date_or_written):
      - When check=False: writes (or removes if disabled) output and returns True.
      - When check=True: compares against disk without writing; returns True if identical (or absent when disabled).
    """
    paths = resolve_paths(renderer_file)
    effective_config = Path(config_path).resolve() if config_path is not None else paths.config_path
    context = load_config(effective_config)
    if not context.get("enabled", True):
        if check:
            return paths, not paths.output_path.exists()
        if paths.output_path.is_file():
            paths.output_path.unlink()
            _prune_empty_dirs(paths.output_path.parent, paths.mod.robco_out_dir)
        return paths, True
    if transform is not None:
        context = transform(context)
    context = {
        **context,
        "_meta": {
            "config": effective_config.relative_to(paths.mod.root).as_posix(),
            "template": f"src/templates/{paths.template_rel}",
            "output": paths.output_path.relative_to(paths.mod.root).as_posix(),
        },
    }

    env = get_jinja_env(paths.mod.templates_dir)
    rendered = env.get_template(paths.template_rel).render(**context)
    rendered = rendered.replace("\r\n", "\n")
    if not rendered.endswith("\n"):
        rendered += "\n"

    if check:
        if not paths.output_path.is_file():
            return paths, False
        existing = paths.output_path.read_text(encoding="utf-8").replace("\r\n", "\n")
        return paths, existing == rendered

    paths.output_path.parent.mkdir(parents=True, exist_ok=True)
    paths.output_path.write_text(rendered, encoding="utf-8", newline="\n")
    return paths, True


def discover_renderers(mod: ModInfo) -> list[tuple[str, Path]]:
    """Return sorted (rel_key, renderer_path) pairs for all patch renderers in a mod."""
    if not mod.renderers_dir.is_dir():
        return []
    found: list[tuple[str, Path]] = []
    for py_file in sorted(mod.renderers_dir.rglob("*.py")):
        if py_file.name in ("__init__.py", "common.py"):
            continue
        rel_key = py_file.relative_to(mod.renderers_dir).with_suffix("").as_posix()
        found.append((rel_key, py_file))
    return found


def render_mods(
    mods: list[ModInfo],
    *,
    check: bool = False,
    only: list[str] | None = None,
) -> tuple[int, int]:
    """Run discovered RobCo renderers across the given mods.

    Returns (total_rendered_or_checked, failed_count).
    """
    tasks: list[tuple[ModInfo, str, Path]] = []
    for mod in mods:
        for rel_key, py_file in discover_renderers(mod):
            tasks.append((mod, rel_key, py_file))

    if not tasks:
        raise FileNotFoundError("No renderer modules found under selected mod(s).")

    if only:
        wanted = set(only)
        tasks = [
            (mod, rel_key, py_file)
            for mod, rel_key, py_file in tasks
            if rel_key in wanted or Path(rel_key).name in wanted or f"{mod.slug}/{rel_key}" in wanted
        ]
        if not tasks:
            raise ValueError(f"No renderers matched --only {only}")

    failed = 0
    for mod, rel_key, py_file in tasks:
        module_name = f"_nhfo_renderer_{mod.slug}_{rel_key.replace('/', '_')}"
        spec = importlib.util.spec_from_file_location(module_name, py_file)
        if spec is None or spec.loader is None:
            raise ImportError(f"Could not load renderer module from {py_file}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        paths, ok = module.render(check=check)
        rel_out = paths.output_path.relative_to(REPO_ROOT).as_posix()
        if check:
            status = ("DISABLED" if not paths.output_path.is_file() else "OK") if ok else "OUT OF DATE"
            print(f"[{status}] {rel_out}")
            if not ok:
                failed += 1
        elif not paths.output_path.is_file():
            print(f"[DISABLED] {rel_out}")
        else:
            print(f"[RENDERED] {rel_out}")

    return len(tasks), failed


def run_cli(render_fn: Callable[..., tuple[PatchPaths, bool]]) -> None:
    parser = argparse.ArgumentParser(description="Render a single RobCo Patcher INI.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify the rendered INI on disk matches the template/config without writing.",
    )
    args = parser.parse_args()
    paths, ok = render_fn(check=args.check)
    rel_out = paths.output_path.relative_to(REPO_ROOT).as_posix()
    if args.check:
        status = ("DISABLED" if not paths.output_path.is_file() else "OK") if ok else "OUT OF DATE"
        print(f"[{status}] {rel_out}")
        if not ok:
            sys.exit(1)
    elif not paths.output_path.is_file():
        print(f"[DISABLED] {rel_out}")
    else:
        print(f"[RENDERED] {rel_out}")


# Fallout4.esm|002261A4 (SynthGen2RaceValentine) is the first RACE record in Fallout4.esm; the engine assigns it as
# a runtime placeholder formRace on ALL ~1,200+ LVLN-templated TESNPCs at kDataLoaded. Never match it via
# filterByRaces= in npc/ INIs — target CompanionNickValentine (Fallout4.esm|00002F24) via filterByNpcs= instead.
FORBIDDEN_NPC_FILTER_RACES: frozenset[str] = frozenset({"Fallout4.esm|002261A4"})

_PATCHER_SIGNATURES: tuple[tuple[str, str], ...] = (
    ("npc", "filterByNpcs"),
    ("race", "filterByRacesExcluded"),
    ("weapon", "filterByWeapons"),
    ("armor", "filterByArmors"),
    ("ammo", "filterByAmmos"),
    ("aimModel", "filterByAimModels"),
    ("leveledList", "filterByLLs"),
    ("explosion", "filterByExplosions"),
    ("objectModification", "filterByOMod"),
    ("ingestible", "filterByAlchs"),
    ("misc", "filterByMiscs"),
    ("formList", "filterByFormLists"),
    ("projectile", "filterByProjectiles"),
    ("constructibleObject", "filterByCobjs"),
)


def load_robco_patcher_keys(dll_path: Path) -> dict[str, set[str]] | None:
    """Extract per-patcher supported INI keys from RobCo_Patcher.dll via .text RIP-relative xrefs.

    Returns ``{record_type_dir: {key, ...}}`` (e.g. ``npc``, ``race``, ``weapon``) or ``None`` if the DLL is absent.
    Prevents keys that only exist in another patcher (such as ``filterByRacesExcluded``, which exists in ``race/``
    but is silently ignored in ``npc/``) from slipping past validation.
    """
    if not dll_path.is_file():
        return None
    dll = dll_path.read_bytes()
    e_lfanew = struct.unpack_from("<I", dll, 0x3C)[0]
    num_sec = struct.unpack_from("<H", dll, e_lfanew + 6)[0]
    opt_size = struct.unpack_from("<H", dll, e_lfanew + 20)[0]
    sec_off = e_lfanew + 24 + opt_size
    secs: list[tuple[str, int, int, int, int]] = []
    for i in range(num_sec):
        o = sec_off + i * 40
        name = dll[o : o + 8].rstrip(b"\0").decode("ascii", errors="ignore")
        vsize, vaddr, rsize, roff = struct.unpack_from("<IIII", dll, o + 8)
        secs.append((name, vaddr, vsize, roff, rsize))

    def foff_to_rva(foff: int) -> int | None:
        for _, va, _, ra, rs in secs:
            if ra <= foff < ra + rs:
                return va + (foff - ra)
        return None

    text_va, _, text_ra, text_rs = next((va, vs, ra, rs) for n, va, vs, ra, rs in secs if n == ".text")
    text = dll[text_ra : text_ra + text_rs]

    key_rvas: dict[int, str] = {}
    for m in re.finditer(rb"([A-Za-z][A-Za-z0-9_]+)\\s\*=", dll):
        rva = foff_to_rva(m.start())
        if rva is not None:
            key_rvas[rva] = m.group(1).decode("ascii")

    calls: list[tuple[int, str]] = []
    for i in range(len(text) - 7):
        if text[i] in (0x48, 0x4C) and text[i + 1] == 0x8D and (text[i + 2] & 0xC7) == 0x05:
            disp = struct.unpack_from("<i", text, i + 3)[0]
            target = (text_va + i + 7) + disp
            if target in key_rvas:
                calls.append((text_va + i, key_rvas[target]))

    clusters: list[list[tuple[int, str]]] = []
    for rva, key in calls:
        if not clusters or rva - clusters[-1][-1][0] > 0x1800:
            clusters.append([(rva, key)])
        else:
            clusters[-1].append((rva, key))

    patcher_keys: dict[str, set[str]] = {}
    shared_keys: set[str] = set()
    for cluster in clusters:
        keys = {k for _, k in cluster}
        matched = next((label for label, sig in _PATCHER_SIGNATURES if sig in keys), None)
        if matched is not None:
            patcher_keys.setdefault(matched, set()).update(keys)
        elif "filterByEditorIDContains" in keys:
            shared_keys.update(keys)

    for keys in patcher_keys.values():
        keys.update(shared_keys)
    return patcher_keys
