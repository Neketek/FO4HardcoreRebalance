"""Builder for NHWR_Opt_Vehicles.esp (destructible vanilla vehicle MSTTs: raised HP + DAMC resistances).

Values: src/configs/esp/NHWR_Opt_Vehicles.yml. Vanilla MSTT records are read from the game install on demand.
"""

from __future__ import annotations

import struct
from typing import Any

from src.common.esp import EspBuilder, EspPaths, ParsedEsp, build_esp, pack_rec, pack_sub, run_cli, zstr
from src.common.esp_constants import DEST_MIN_SIZE
from src.common.vanilla import vanilla_records


class Builder(EspBuilder):
    def vehicles(self) -> list[tuple[dict[str, Any], dict[str, Any]]]:
        """(vanilla MSTT, matching class config) for every destructible vehicle, sorted by FormID."""
        found = []
        for rec in vanilla_records("MSTT"):
            if rec["esm"] != "Fallout4.esm" or not any(tag == "DEST" for tag, _ in rec["subs"]):
                continue
            cls = next((c for c in self.cfg["classes"] if rec["edid"].lower().startswith(c["prefix"])), None)
            if cls is not None:
                found.append((rec, cls))
        return sorted(found, key=lambda item: item[0]["fid"])

    def groups(self) -> list[tuple[str, list[bytes]]]:
        dt = self.cfg["damage_types"]
        damc = struct.pack("<IIII", dt["physical"], self.cfg["phys_res"], dt["energy"], self.cfg["ener_res"])
        records = []
        for rec, cls in self.vehicles():
            payload = b""
            has_dest = False
            for tag, data in rec["subs"]:
                if tag == "FULL":
                    payload += pack_sub(tag, zstr(cls["name"]))
                elif tag == "DEST":
                    assert len(data) >= DEST_MIN_SIZE, f"Unexpected DEST length on {rec['edid']}"
                    payload += pack_sub("DEST", struct.pack("<i", cls["hp"]) + data[4:]) + pack_sub("DAMC", damc)
                    has_dest = True
                elif tag != "DAMC":
                    payload += pack_sub(tag, data)
            assert has_dest, f"No DEST on {rec['edid']}"
            records.append(pack_rec("MSTT", rec["flags"], rec["fid"], rec["ver"], payload))
        return [("MSTT", records)]

    def verify(self, esp: ParsedEsp) -> None:
        dt = self.cfg["damage_types"]
        expected_damc = (dt["physical"], self.cfg["phys_res"], dt["energy"], self.cfg["ener_res"])
        hp_values = {c["hp"] for c in self.cfg["classes"]}
        mstts = esp.records("MSTT")
        assert len(mstts) == len(self.vehicles())
        for rec in mstts:
            assert struct.unpack("<i", rec.first("DEST")[:4])[0] in hp_values
            assert struct.unpack("<IIII", rec.first("DAMC")) == expected_damc


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
