"""Renderer for F4SE/Plugins/RobCo_Patcher/objectModification/NHWR/receivers.ini."""

from __future__ import annotations

from typing import Any

from src.common.robco import PatchPaths, render_patch, run_cli


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    rules = []
    for r in cfg["rules"]:
        parts = [f"filterByPropertiesAnd={','.join(r['properties_and'])}"]
        if r.get("excluded_omods"):
            parts.append(f"filterByOModExcluded={','.join(r['excluded_omods'])}")
        float_expr = ",".join(f"{k}={v}" for k, v in r["float_properties"].items())
        parts.append(f"changeOModPropertiesFloat={float_expr}")
        rules.append({**r, "line": ":".join(parts)})
    return {**cfg, "rules": rules}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
