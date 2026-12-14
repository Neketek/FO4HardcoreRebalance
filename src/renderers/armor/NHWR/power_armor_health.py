"""Renderer for F4SE/Plugins/RobCo_Patcher/armor/NHWR/power_armor_health.ini."""

from __future__ import annotations

from typing import Any

if __package__:
    from ...common import PatchPaths, render_patch, run_cli
else:
    from pathlib import Path
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from common import PatchPaths, render_patch, run_cli


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    mult = cfg["health_mult"]
    scaled_sets = [
        {
            **s,
            "scaled_limbs": round(s["vanilla_limbs"] * mult),
            "scaled_torso": round(s["vanilla_torso"] * mult),
        }
        for s in cfg.get("reference_sets", [])
    ]
    return {**cfg, "scaled_sets": scaled_sets}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
