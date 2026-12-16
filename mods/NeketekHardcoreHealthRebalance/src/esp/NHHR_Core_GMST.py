"""Builder for NHHR_Core_GMST.esp (4 Health/Endurance GMSTs). Values: src/configs/esp/NHHR_Core_GMST.yml."""

from __future__ import annotations

from src.common.esp import EspPaths, build_esp, run_cli
from src.common.esp_constants import DEFAULT_NEXT_OBJECT_ID, GMST_RECORD_VERSION_LEGACY
from src.common.esp_gmst import GmstBuilder


class Builder(GmstBuilder):
    record_version = GMST_RECORD_VERSION_LEGACY
    next_object_id = DEFAULT_NEXT_OBJECT_ID + 1  # 0x800 allocated to fHealthEnduranceMult
    include_intv = False


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
