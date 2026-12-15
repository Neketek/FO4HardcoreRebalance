"""Renderer for F4SE/Plugins/RobCo_Patcher/objectModification/NHWR/receivers.ini."""

from __future__ import annotations

from typing import Any

from src.common.robco import PatchPaths, render_patch, run_cli


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    rules = [
        {
            **r,
            "float_expr": ",".join(f"{k}={v}" for k, v in r["float_properties"].items()),
        }
        for r in cfg["rules"]
    ]
    return {**cfg, "rules": rules}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
