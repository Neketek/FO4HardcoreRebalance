"""Renderer for F4SE/Plugins/RobCo_Patcher/ammo/NHWRP/munitions_ammo.ini."""

from __future__ import annotations

from src.common.ammo import transform_ammo_config
from src.common.robco import PatchPaths, render_patch, run_cli


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform_ammo_config, check=check)


if __name__ == "__main__":
    run_cli(render)
