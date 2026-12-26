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

    def gmst_value(self, entry: dict[str, Any]) -> int | float:
        edid = str(entry["edid"])
        if edid.startswith(("i", "u")):
            return int(entry["value"])
        if edid.startswith("f"):
            return float(entry["value"])
        raise ValueError(f"Unsupported GMST type prefix for {edid!r}")

    @staticmethod
    def _gmst_fmt(edid: str) -> str:
        if edid.startswith("i"):
            return "<i"
        if edid.startswith("u"):
            return "<I"
        if edid.startswith("f"):
            return "<f"
        raise ValueError(f"Unsupported GMST type prefix for {edid!r}")

    def description_fields(self) -> dict[str, Any]:
        return {**super().description_fields(), **{e["edid"]: self.gmst_value(e) for e in self.cfg["gmsts"]}}

    def groups(self) -> list[tuple[str, list[bytes]]]:
        records = []
        for entry in self.cfg["gmsts"]:
            edid = str(entry["edid"])
            val = self.gmst_value(entry)
            payload = pack_subs([("EDID", zstr(edid)), ("DATA", struct.pack(self._gmst_fmt(edid), val))])
            records.append(pack_rec("GMST", 0, entry["formid"], self.record_version, payload))
        return [("GMST", records)]

    def verify(self, esp: ParsedEsp) -> None:
        by_fid = esp.by_fid("GMST")
        assert len(by_fid) == len(self.cfg["gmsts"]), "GMST count mismatch"
        for entry in self.cfg["gmsts"]:
            edid = str(entry["edid"])
            rec = by_fid[entry["formid"]]
            assert rec.edid == edid
            expected = self.gmst_value(entry)
            got = struct.unpack(self._gmst_fmt(edid), rec.first("DATA") or b"")[0]
            if isinstance(expected, int):
                assert got == expected, f"{edid}: {got} != {expected}"
            else:
                assert abs(got - expected) < 1e-6, f"{edid}: {got}"
