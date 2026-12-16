"""Shared GMST plugin builder (NHHR/NHWR Game Setting ESLs)."""

from __future__ import annotations

import struct
from typing import Any, ClassVar

from src.common.esp import EspBuilder, ParsedEsp, pack_rec, pack_subs, zstr
from src.common.esp_constants import RECORD_VERSION_CURRENT


class GmstBuilder(EspBuilder):
    """Build a GMST-only plugin from ``gmsts: [{formid, edid, value}]`` in the mirrored config.

    The description may reference any GMST value by editor ID, e.g. ``{fXPModBase}``.
    """

    record_version: ClassVar[int] = RECORD_VERSION_CURRENT

    def gmst_value(self, entry: dict[str, Any]) -> float:
        return float(entry["value"])

    def description_fields(self) -> dict[str, Any]:
        return {**super().description_fields(), **{e["edid"]: self.gmst_value(e) for e in self.cfg["gmsts"]}}

    def groups(self) -> list[tuple[str, list[bytes]]]:
        records = []
        for entry in self.cfg["gmsts"]:
            payload = pack_subs([("EDID", zstr(entry["edid"])), ("DATA", struct.pack("<f", self.gmst_value(entry)))])
            records.append(pack_rec("GMST", 0, entry["formid"], self.record_version, payload))
        return [("GMST", records)]

    def verify(self, esp: ParsedEsp) -> None:
        by_fid = esp.by_fid("GMST")
        assert len(by_fid) == len(self.cfg["gmsts"]), "GMST count mismatch"
        for entry in self.cfg["gmsts"]:
            rec = by_fid[entry["formid"]]
            assert rec.edid == entry["edid"]
            got = struct.unpack("<f", rec.first("DATA") or b"")[0]
            assert abs(got - self.gmst_value(entry)) < 1e-6, f"{entry['edid']}: {got}"
