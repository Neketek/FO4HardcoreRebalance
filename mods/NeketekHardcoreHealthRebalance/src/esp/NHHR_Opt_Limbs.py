"""Builder for NHHR_Opt_Limbs.esp (vanilla BPTD locational damage multipliers).

Values and part-name categories: src/configs/esp/NHHR_Opt_Limbs.yml. Vanilla BPTD records and their English part
names (localized BPTN strings) are read from the game install on demand.
"""

from __future__ import annotations

import struct
from typing import Any

from src.common.esp import EspBuilder, EspPaths, ParsedEsp, build_esp, pack_rec, pack_sub, run_cli, zstr
from src.common.esp_constants import ASCII_PRINTABLE_MAX, ASCII_PRINTABLE_MIN
from src.common.strings import localized_string
from src.common.vanilla import vanilla_records


class Builder(EspBuilder):
    include_intv = False

    def target_multiplier(self, edid: str, part: str, node: str, vanilla: float) -> float:
        """New BPND damage multiplier for one body part (returns `vanilla` when the part is left alone)."""
        cfg, names = self.cfg, self.cfg["part_names"]
        special = cfg["special_cases"].get(edid, {})
        if special.get("head_only"):
            return max(vanilla, cfg["head_min"]) if part == "Head" else vanilla
        if part in names["head"]:
            return max(vanilla, cfg["head_min"])
        if part in names["special_head"]:
            return max(vanilla, cfg["special_head_min"])
        if part in names["special_eye"]:
            return max(vanilla, cfg["special_eye_min"])
        if part in names["preserve"]:
            return vanilla
        if part in names["limb"]:
            return cfg["limb"]
        if part in names["body"]:
            return max(vanilla, cfg["body_min"])
        return vanilla

    def rebuild_record(self, rec: dict[str, Any]) -> bytes | None:
        """Rewrite one vanilla BPTD (ASCII BPTN names, new BPND multipliers); None when nothing changes."""
        subs, out, changed = rec["subs"], [], False
        part, node = "", ""
        for index, (tag, data) in enumerate(subs):
            if tag == "BPTN":
                node = next(
                    (d.rstrip(b"\0").decode("latin1") for t, d in subs[index + 1 : index + 6] if t == "BPNN"), ""
                )
                part = localized_string(rec["esm"], struct.unpack("<I", data)[0])
                out.append(pack_sub("BPTN", zstr(part)))
            elif tag == "BPND":
                vanilla = round(struct.unpack_from("<f", data, 0)[0], 2)
                new = self.target_multiplier(rec["edid"], part, node, vanilla)
                changed = changed or abs(new - vanilla) > 1e-4
                out.append(pack_sub(tag, struct.pack("<f", new) + data[4:]))
            else:
                if tag == "BPNN":
                    node = data.rstrip(b"\0").decode("latin1")
                out.append(pack_sub(tag, data))
        return pack_rec("BPTD", rec["flags"], rec["fid"], rec["ver"], b"".join(out)) if changed else None

    def groups(self) -> list[tuple[str, list[bytes]]]:
        skip = set(self.cfg["skip_edids"])
        rebuilt = (self.rebuild_record(r) for r in vanilla_records("BPTD") if r["edid"] not in skip)
        return [("BPTD", [rec for rec in rebuilt if rec is not None])]

    def verify(self, esp: ParsedEsp) -> None:
        for rec in esp.records("BPTD"):
            for raw in rec.all("BPTN"):
                text = raw[:-1].decode("ascii")
                assert (
                    raw.endswith(b"\x00")
                    and text
                    and all(ASCII_PRINTABLE_MIN <= ord(c) < ASCII_PRINTABLE_MAX for c in text)
                ), raw


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
