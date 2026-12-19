"""Renderer for F4SE/Plugins/RobCo_Patcher/weapon/NHWR/melee.ini."""

from __future__ import annotations

from typing import Any

from src.common.robco import PatchPaths, render_patch, run_cli


def transform(cfg: dict[str, Any]) -> dict[str, Any]:
    mult = float(cfg["melee_mult"])
    energy_dt = cfg["damage_types"]["energy"]
    rendered_energy_sync = []

    for entry in cfg.get("typed_energy_sync", []):
        edmg = round(int(entry["vanilla_energy"]) * mult)
        line = f"filterByWeapons={','.join(entry['weapons'])}:changeDamageTypes={energy_dt}={edmg}"
        rendered_energy_sync.append(
            {
                "comment": f"{entry['name']} ({edmg} Energy)",
                "line": line,
            }
        )

    return {**cfg, "rendered_energy_sync": rendered_energy_sync}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
