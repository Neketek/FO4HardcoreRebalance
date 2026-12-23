"""Renderer for F4SE/Plugins/RobCo_Patcher/leveledList/NHWR/dlc_far_harbor.ini."""

from __future__ import annotations

from src.common.leveled_list import transform_leveled_list
from src.common.robco import PatchPaths, render_patch, run_cli


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform_leveled_list, check=check)


if __name__ == "__main__":
    run_cli(render)
