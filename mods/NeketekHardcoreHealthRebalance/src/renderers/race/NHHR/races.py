"""Renderer for F4SE/Plugins/RobCo_Patcher/race/NHHR/races.ini."""

from __future__ import annotations

from typing import Any

from src.common.robco import PatchPaths, render_patch, run_cli


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    zero_expr = ",".join(f"{av}=0" for av in cfg["zero_avifs"])
    return {**cfg, "zero_avifs_expr": zero_expr}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
