"""Renderer for F4SE/Plugins/RobCo_Patcher/explosion/NHWRP/degenerate_dak_explosive_pack.ini."""

from __future__ import annotations

if __package__:
    from ...common import PatchPaths, render_patch, run_cli
else:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from common import PatchPaths, render_patch, run_cli


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, check=check)


if __name__ == "__main__":
    run_cli(render)
