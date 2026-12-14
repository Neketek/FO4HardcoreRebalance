"""Renderer for F4SE/Plugins/RobCo_Patcher/weapon/NHWRP/degenerate_dak_explosive_pack.ini."""

from __future__ import annotations

from typing import Any

if __package__:
    from ...common import PatchPaths, render_patch, run_cli
else:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from common import PatchPaths, render_patch, run_cli


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    rendered = []
    for entry in cfg["entries"]:
        parts = [f"filterByWeapons={','.join(entry['weapons'])}"]
        if "attack_damage" in entry:
            parts.append(f"attackDamage={entry['attack_damage']}")
        if entry.get("keywords_to_add"):
            parts.append(f"keywordsToAdd={','.join(entry['keywords_to_add'])}")
        rendered.append(
            {
                "name": entry["name"],
                "note": entry.get("note", ""),
                "line": ":".join(parts),
            }
        )
    return {**cfg, "rendered_entries": rendered}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
