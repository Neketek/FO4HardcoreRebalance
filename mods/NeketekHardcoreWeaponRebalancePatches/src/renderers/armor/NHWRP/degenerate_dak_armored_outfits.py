"""Renderer for F4SE/Plugins/RobCo_Patcher/armor/NHWRP/degenerate_dak_armored_outfits.ini."""

from __future__ import annotations

from src.common.armor import transform_armored_outfits
from src.common.robco import PatchPaths, render_patch, run_cli


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform_armored_outfits, check=check)


if __name__ == "__main__":
    run_cli(render)
