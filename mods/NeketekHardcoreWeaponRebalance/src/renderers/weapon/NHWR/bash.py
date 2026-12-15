"""Renderer for F4SE/Plugins/RobCo_Patcher/weapon/NHWR/bash.ini."""

from __future__ import annotations

from typing import Any

from src.common.robco import PatchPaths, render_patch, run_cli


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    tiers = cfg["tiers"]
    sections = []
    for sec in cfg["sections"]:
        rules = [{**r, "bash_damage": tiers[r["tier"]]} for r in sec["rules"]]
        sections.append({"title": sec["title"], "rules": rules})
    return {**cfg, "sections": sections}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
