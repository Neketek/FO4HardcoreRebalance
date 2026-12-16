"""Builder for NHWR_Opt_GMST_Experience.esp (2 XP GMSTs). Values: src/configs/esp/NHWR_Opt_GMST_Experience.yml."""

from __future__ import annotations

from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_gmst import GmstBuilder


class Builder(GmstBuilder):
    pass


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
