"""Shared helpers for mirrored RobCo Patcher Jinja2 renderers."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Any

import jinja2
import yaml

MOD_DIR = Path(__file__).resolve().parents[2]
SRC_DIR = MOD_DIR / "src"
CONFIGS_DIR = SRC_DIR / "configs"
TEMPLATES_DIR = SRC_DIR / "templates"
RENDERERS_DIR = SRC_DIR / "renderers"
ROBCO_OUT_DIR = MOD_DIR / "F4SE" / "Plugins" / "RobCo_Patcher"


@dataclass(frozen=True)
class PatchPaths:
    rel_key: str
    config_path: Path
    template_rel: str
    output_path: Path


def resolve_paths(renderer_file: str | Path) -> PatchPaths:
    """Derive mirrored config, template, and RobCo INI paths from a renderer path."""
    rel = Path(renderer_file).resolve().relative_to(RENDERERS_DIR)
    template_rel = rel.with_suffix(".j2").as_posix()
    config_path = CONFIGS_DIR / rel.with_suffix(".yml")
    output_path = ROBCO_OUT_DIR / Path(template_rel).with_suffix(".ini")
    return PatchPaths(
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


def get_jinja_env() -> jinja2.Environment:
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(TEMPLATES_DIR)),
        undefined=jinja2.StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    env.filters["robco_range"] = format_range
    env.filters["human_range"] = format_human_range
    env.filters["comma"] = lambda items: ",".join(str(x) for x in items)
    return env


def render_patch(
    renderer_file: str | Path,
    transform: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
    *,
    check: bool = False,
) -> tuple[PatchPaths, bool]:
    """Render one RobCo Patcher INI from its mirrored config & template.

    Returns (paths, up_to_date_or_written):
      - When check=False: writes output and returns True.
      - When check=True: compares against disk without writing; returns True if identical.
    """
    paths = resolve_paths(renderer_file)
    context = load_config(paths.config_path)
    if transform is not None:
        context = transform(context)
    context = {
        **context,
        "_meta": {
            "config": paths.config_path.relative_to(MOD_DIR).as_posix(),
            "template": f"src/templates/{paths.template_rel}",
            "output": paths.output_path.relative_to(MOD_DIR).as_posix(),
        },
    }

    env = get_jinja_env()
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


def run_cli(render_fn: Callable[..., tuple[PatchPaths, bool]]) -> None:
    parser = argparse.ArgumentParser(description="Render a single RobCo Patcher INI.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify the rendered INI on disk matches the template/config without writing.",
    )
    args = parser.parse_args()
    paths, ok = render_fn(check=args.check)
    rel_out = paths.output_path.relative_to(MOD_DIR).as_posix()
    if args.check:
        status = "OK" if ok else "OUT OF DATE"
        print(f"[{status}] {rel_out}")
        if not ok:
            sys.exit(1)
    else:
        print(f"[RENDERED] {rel_out}")
