"""Builder for NHHR_Core_GMST.esp (4 Health/Endurance GMSTs). Values: src/configs/esp/NHHR_Core_GMST.yml."""

from __future__ import annotations

from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_gmst import GmstBuilder


class Builder(GmstBuilder):
    record_version = 95
    next_object_id = 0x801
    include_intv = False


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
