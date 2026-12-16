"""Builder for NHWR_Core_Perks_Explosives.esp (Demolition Expert).

Values: src/configs/esp/NHWR_Core_Perks_Explosives.yml. Vanilla PERK records are read from the game install on demand.
"""

from __future__ import annotations

from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_constants import EP_EXPLOSIVE_DAMAGE, EP_FN_MULTIPLY, PRKC_OWNER, TABS_OWNER_WEAPON
from src.common.esp_perks import PerkBuilder, ep_float, next_rank_conds


class Builder(PerkBuilder):
    def groups(self) -> list[tuple[str, list[bytes]]]:
        perk = self.cfg["demolition_expert"]
        fids = self.rank_fids([r["edid"] for r in perk["ranks"]])
        for i, r in enumerate(perk["ranks"]):
            effects = (
                ep_float(
                    EP_EXPLOSIVE_DAMAGE,
                    EP_FN_MULTIPLY,
                    TABS_OWNER_WEAPON,
                    r["damage"],
                    {PRKC_OWNER: next_rank_conds(fids, i)},
                )
                if "damage" in r
                else []
            )
            self.perk(r["edid"], perk["name"], r["desc"], effects, level=r.get("level"), keep_eps=r.get("keep_eps", ()))
        return self.perk_groups()


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
