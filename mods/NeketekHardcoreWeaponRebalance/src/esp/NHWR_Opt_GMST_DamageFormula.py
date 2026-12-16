"""Builder for NHWR_Opt_GMST_DamageFormula.esp (16 armor DR curve GMSTs).

Factor/Exp are the shared ``damage_factor`` / ``scaling_exp`` anchors from root balance.yml.
"""

from __future__ import annotations

from typing import Any

from src.common.balance import DEFAULT_DAMAGE_FACTOR, DEFAULT_SCALING_EXP
from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_gmst import GmstBuilder


class Builder(GmstBuilder):
    def gmst_value(self, entry: dict[str, Any]) -> float:
        return {"factor": DEFAULT_DAMAGE_FACTOR, "exp": DEFAULT_SCALING_EXP}[entry["kind"]]


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
