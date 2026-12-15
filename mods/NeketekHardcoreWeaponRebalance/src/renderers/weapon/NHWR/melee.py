"""Renderer for F4SE/Plugins/RobCo_Patcher/weapon/NHWR/melee.ini."""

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
    mult = float(cfg["melee_mult"])
    energy_dt = cfg["damage_types"]["energy"]
    rendered_sections = []

    for sec in cfg["sections"]:
        groups = []
        for grp in sec["groups"]:
            entries = []
            for entry in grp["entries"]:
                if "damage_override" in entry:
                    dmg = int(entry["damage_override"])
                    detail = f"{dmg}"
                else:
                    dmg = round(entry["vanilla_damage"] * mult)
                    detail = f"{entry['vanilla_damage']} -> {dmg}"

                parts = [
                    f"filterByWeapons={','.join(entry['weapons'])}",
                    f"attackDamage={dmg}",
                ]

                if "vanilla_energy" in entry:
                    edmg = round(entry["vanilla_energy"] * mult)
                    parts.append(f"changeDamageTypes={energy_dt}={edmg}")
                    detail = (
                        f"{entry['vanilla_damage']} Phys + {entry['vanilla_energy']} Energy -> "
                        f"{dmg} Phys + {edmg} Energy = {dmg + edmg} Base"
                    )

                note = f"; {entry['note']}" if entry.get("note") else ""
                entries.append(
                    {
                        "comment": f"{entry['name']} ({detail}{note})",
                        "line": ":".join(parts),
                    }
                )
            groups.append({"title": grp["title"], "entries": entries})
        rendered_sections.append({"title": sec["title"], "groups": groups})

    return {**cfg, "rendered_sections": rendered_sections}


def render(*, check: bool = False) -> tuple[PatchPaths, bool]:
    return render_patch(__file__, transform, check=check)


if __name__ == "__main__":
    run_cli(render)
