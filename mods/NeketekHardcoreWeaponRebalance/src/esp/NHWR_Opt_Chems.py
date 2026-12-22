"""Builder for NHWR_Opt_Chems.esp (optional combat chem rebalance + Fury/Calmex/Psycho perk reworks).

Values: src/configs/esp/NHWR_Opt_Chems.yml. Vanilla & DLC KYWD/MGEF/ALCH/PERK records are read from the
installed game on demand and remapped to this plugin's masters (Fallout4, DLCCoast, DLCNukaWorld).
"""

from __future__ import annotations

import math
import struct
from typing import Any

from src.common.esp import EspPaths, ParsedEsp, build_esp, pack_rec, pack_sub, run_cli, zstr
from src.common.esp_constants import (
    AV_ENERGY_RESIST,
    DEFAULT_NEXT_OBJECT_ID,
    EP_CRITICAL_DAMAGE,
    EP_FN_ADD,
    EP_FN_MULTIPLY,
    EP_LIMB_DAMAGE,
    EP_OUTGOING_DAMAGE,
    EP_STEALTH_DETECTION,
    EP_STEALTH_MOVEMENT,
    KW_CHEM_EFFECT,
    PRKC_WEAPON_OR_SPELL,
    RECORD_VERSION_CURRENT,
    TABS_OWNER_WEAPON,
    TABS_OWNER_WEAPON_TARGET,
)
from src.common.esp_perks import (
    DLC_FACTION_MASTERS,
    WEAPON_TAB_CONDS,
    PerkBuilder,
    ep_float,
    remap_fid,
)
from src.common.strings import localized_string
from src.common.vanilla import vanilla_records

ALLOCATED_LOCAL_FORMS = 4  # 0x800..0x801 ER MGEFs, 0x802..0x803 Dispel KYWDs
MGEF_DATA_PRIMARY_AV_OFFSET = 68
ALCH_ENIT_ADDICTION_OFFSET = 8
ALCH_ENIT_SOUND_OFFSET = 16
ALCH_SINGLE_FID_SUBS = frozenset({"PTRN", "YNAM", "ZNAM"})


class Builder(PerkBuilder):
    masters = DLC_FACTION_MASTERS
    next_object_id = DEFAULT_NEXT_OBJECT_ID + ALLOCATED_LOCAL_FORMS

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.kywd_records: list[bytes] = []
        self.mgef_records: list[bytes] = []
        self.alch_records: list[bytes] = []
        self._mgef_fids: dict[str, int] = {}
        self._kywd_fids: dict[str, int] = {}

    def _van_by_edid(self, sig: str) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for rec in vanilla_records(sig):
            if rec["esm"] in self.active_masters:
                out[rec["edid"]] = rec
        return out

    def _build_stack_keywords(self, van_kywds: dict[str, dict[str, Any]]) -> None:
        for entry in self.cfg["stack_keywords"]:
            tmpl = van_kywds[entry["template"]]
            subs = [pack_sub(tag, zstr(entry["edid"]) if tag == "EDID" else data) for tag, data in tmpl["subs"]]
            fid = int(entry["formid"])
            self.kywd_records.append(pack_rec("KYWD", 0, fid, RECORD_VERSION_CURRENT, b"".join(subs)))
            self._kywd_fids[entry["edid"]] = fid

    def _build_energy_mgefs(self, van_mgefs: dict[str, dict[str, Any]]) -> None:
        for entry in self.cfg["energy_mgefs"]:
            tmpl = van_mgefs[entry["template"]]
            stack_kw = self._kywd_fids[entry["stack_keyword"]]
            kw_ids = [int(KW_CHEM_EFFECT), stack_kw]
            subs: list[bytes] = []
            for tag, data in tmpl["subs"]:
                if tag == "EDID":
                    data = zstr(entry["edid"])
                elif tag == "FULL":
                    data = zstr(entry["full"])
                elif tag == "DNAM":
                    data = zstr(entry["dnam"])
                elif tag == "KSIZ":
                    data = struct.pack("<I", len(kw_ids))
                elif tag == "KWDA":
                    data = struct.pack(f"<{len(kw_ids)}I", *kw_ids)
                elif tag == "DATA":
                    data = (
                        data[:MGEF_DATA_PRIMARY_AV_OFFSET]
                        + struct.pack("<I", int(AV_ENERGY_RESIST))
                        + data[MGEF_DATA_PRIMARY_AV_OFFSET + 4 :]
                    )
                subs.append(pack_sub(tag, data))
            fid = int(entry["formid"])
            self.mgef_records.append(pack_rec("MGEF", 0, fid, RECORD_VERSION_CURRENT, b"".join(subs)))
            self._mgef_fids[entry["edid"]] = fid

    def _build_mgef_texts(self, van_mgefs: dict[str, dict[str, Any]]) -> None:
        for entry in self.cfg["mgef_texts"]:
            van = van_mgefs[entry["edid"]]
            fid = remap_fid(van["fid"], van["esm_idx"], self.active_masters)
            subs = [
                pack_sub(
                    tag,
                    zstr(entry["full"]) if tag == "FULL" else (zstr(entry["dnam"]) if tag == "DNAM" else data),
                )
                for tag, data in van["subs"]
            ]
            self.mgef_records.append(pack_rec("MGEF", van["flags"], fid, van["ver"], b"".join(subs)))

    def _build_perks(self) -> None:
        perks = self.cfg["perks"]

        psycho = perks["psycho"]
        psycho_effects = ep_float(
            EP_OUTGOING_DAMAGE,
            EP_FN_MULTIPLY,
            TABS_OWNER_WEAPON_TARGET,
            float(psycho["melee_mult"]),
            {PRKC_WEAPON_OR_SPELL: WEAPON_TAB_CONDS["unarmed_or_melee"]},
        ) + ep_float(
            EP_LIMB_DAMAGE,
            EP_FN_MULTIPLY,
            TABS_OWNER_WEAPON_TARGET,
            float(psycho["limb_mult"]),
            {},
        )
        self.perk(psycho["edid"], psycho.get("name"), psycho["desc"], psycho_effects)

        calmex = perks["calmex"]
        calmex_effects = (
            ep_float(EP_STEALTH_DETECTION, EP_FN_MULTIPLY, TABS_OWNER_WEAPON, float(calmex["detection"]), {})
            + ep_float(EP_STEALTH_MOVEMENT, EP_FN_MULTIPLY, TABS_OWNER_WEAPON, float(calmex["detection"]), {})
            + ep_float(EP_CRITICAL_DAMAGE, EP_FN_ADD, TABS_OWNER_WEAPON_TARGET, float(calmex["crit"]), {})
        )
        self.perk(calmex["edid"], calmex["name"], calmex["desc"], calmex_effects)

        fury = perks["fury"]
        fury_effects = ep_float(
            EP_OUTGOING_DAMAGE,
            EP_FN_MULTIPLY,
            TABS_OWNER_WEAPON_TARGET,
            float(fury["melee_mult"]),
            {PRKC_WEAPON_OR_SPELL: WEAPON_TAB_CONDS["unarmed_or_melee"]},
        )
        self.perk(fury["edid"], fury["name"], fury["desc"], fury_effects)

    def _remap_alch_sub(self, tag: str, data: bytes, esm_idx: int) -> bytes:
        if tag in ALCH_SINGLE_FID_SUBS and len(data) == 4:
            raw = struct.unpack("<I", data)[0]
            return struct.pack("<I", remap_fid(raw, esm_idx, self.active_masters)) if raw else data
        if tag == "KWDA" and data:
            fids = struct.unpack(f"<{len(data) // 4}I", data)
            return struct.pack(f"<{len(fids)}I", *(remap_fid(f, esm_idx, self.active_masters) for f in fids))
        if tag == "ENIT" and len(data) == 20:
            addict = struct.unpack_from("<I", data, ALCH_ENIT_ADDICTION_OFFSET)[0]
            sound = struct.unpack_from("<I", data, ALCH_ENIT_SOUND_OFFSET)[0]
            if addict:
                addict = remap_fid(addict, esm_idx, self.active_masters)
            if sound:
                sound = remap_fid(sound, esm_idx, self.active_masters)
            return (
                data[:ALCH_ENIT_ADDICTION_OFFSET]
                + struct.pack("<I", addict)
                + data[ALCH_ENIT_ADDICTION_OFFSET + 4 : ALCH_ENIT_SOUND_OFFSET]
                + struct.pack("<I", sound)
            )
        return data

    def _build_alchs(self, van_alchs: dict[str, dict[str, Any]], van_mgefs: dict[str, dict[str, Any]]) -> None:
        mgef_edid_by_fid: dict[int, str] = {}
        for edid, rec in van_mgefs.items():
            mgef_edid_by_fid[remap_fid(rec["fid"], rec["esm_idx"], self.active_masters)] = edid
        for edid, fid in self._mgef_fids.items():
            mgef_edid_by_fid[fid] = edid

        for entry in self.cfg["chems"]:
            van = van_alchs[entry["edid"]]
            esm, esm_idx = van["esm"], van["esm_idx"]
            overrides = entry.get("effects", {})
            removes = set(entry.get("remove_effects", ()))
            series = {k: list(v) for k, v in entry.get("effect_series", {}).items()}
            series_idx: dict[str, int] = {k: 0 for k in series}

            # Split header vs per-EFID effect blocks
            header: list[tuple[str, bytes]] = []
            effect_blocks: list[list[tuple[str, bytes]]] = []
            cur_block: list[tuple[str, bytes]] | None = None
            for tag, data in van["subs"]:
                if tag == "EFID":
                    cur_block = [(tag, data)]
                    effect_blocks.append(cur_block)
                elif cur_block is not None:
                    cur_block.append((tag, data))
                else:
                    header.append((tag, data))

            subs: list[bytes] = []
            for tag, data in header:
                if tag == "FULL":
                    subs.append(pack_sub("FULL", zstr(entry["name"])))
                elif tag == "DESC":
                    subs.append(pack_sub("DESC", zstr(entry["desc"])))
                elif tag == "DNAM":
                    sid = struct.unpack("<I", data)[0] if len(data) == 4 else 0
                    if sid:
                        subs.append(pack_sub("DNAM", zstr(localized_string(esm, sid))))
                    # Empty addiction display name (SID 0) is omitted in unlocalized plugins.
                else:
                    subs.append(pack_sub(tag, self._remap_alch_sub(tag, data, esm_idx)))

            for block in effect_blocks:
                raw_efid = struct.unpack("<I", block[0][1])[0]
                efid = remap_fid(raw_efid, esm_idx, self.active_masters)
                medid = mgef_edid_by_fid.get(efid, "")
                if medid in removes:
                    continue
                for tag, data in block:
                    if tag == "EFID":
                        subs.append(pack_sub("EFID", struct.pack("<I", efid)))
                    elif tag == "EFIT":
                        mag, area, dur = struct.unpack("<fII", data)
                        if medid in overrides:
                            ov = overrides[medid]
                            mag = float(ov.get("mag", mag))
                            dur = int(ov.get("dur", dur))
                        elif medid in series:
                            idx = series_idx[medid]
                            mag = float(series[medid][idx])
                            series_idx[medid] = idx + 1
                        subs.append(pack_sub("EFIT", struct.pack("<fII", mag, area, dur)))
                    else:
                        subs.append(pack_sub(tag, data))

            for extra in entry.get("add_effects", ()):
                efid = self._mgef_fids[extra["edid"]]
                subs.append(pack_sub("EFID", struct.pack("<I", efid)))
                subs.append(pack_sub("EFIT", struct.pack("<fII", float(extra["mag"]), 0, int(extra["dur"]))))

            for k, vals in series.items():
                assert series_idx[k] == len(vals), f"{entry['edid']}: consumed {series_idx[k]}/{len(vals)} for {k}"

            alch_fid = remap_fid(van["fid"], esm_idx, self.active_masters)
            self.alch_records.append(pack_rec("ALCH", van["flags"], alch_fid, van["ver"], b"".join(subs)))

    def groups(self) -> list[tuple[str, list[bytes]]]:
        van_kywds = self._van_by_edid("KYWD")
        van_mgefs = self._van_by_edid("MGEF")
        van_alchs = self._van_by_edid("ALCH")
        self._build_stack_keywords(van_kywds)
        self._build_energy_mgefs(van_mgefs)
        self._build_mgef_texts(van_mgefs)
        self._build_alchs(van_alchs, van_mgefs)
        self._build_perks()
        groups = [
            ("KYWD", self.kywd_records),
            ("MGEF", self.mgef_records),
            ("ALCH", self.alch_records),
            *self.perk_groups(),
        ]
        return groups

    def verify(self, esp: ParsedEsp) -> None:
        super().verify(esp)
        assert len(esp.records("KYWD")) == len(self.cfg["stack_keywords"])
        assert len(esp.records("MGEF")) == len(self.cfg["energy_mgefs"]) + len(self.cfg["mgef_texts"])
        assert len(esp.records("ALCH")) == len(self.cfg["chems"])

        alchs = {r.edid: r for r in esp.records("ALCH")}
        for entry in self.cfg["chems"]:
            rec = alchs[entry["edid"]]
            assert rec.first("FULL") == zstr(entry["name"]), entry["edid"]
            assert rec.first("DESC") == zstr(entry["desc"]), entry["edid"]

        # Spot-check key numeric invariants across Med-X, Psycho, Overdrive, Buffout, Jet Fuel, Agile Sludgepak
        def alch_effects(edid: str) -> list[tuple[int, float, int]]:
            rec = alchs[edid]
            efids = [struct.unpack("<I", d)[0] for d in rec.all("EFID")]
            efits = [struct.unpack("<fII", d) for d in rec.all("EFIT")]
            return [(fid, mag, dur) for fid, (mag, _, dur) in zip(efids, efits, strict=True)]

        medx_er = self._mgef_fids["NHWR_FortifyEnergyResistMedX"]
        psycho_er = self._mgef_fids["NHWR_FortifyEnergyResistPsycho"]
        assert any(fid == medx_er and math.isclose(mag, 100.0) and dur == 300 for fid, mag, dur in alch_effects("MedX"))
        assert any(
            fid == psycho_er and math.isclose(mag, 50.0) and dur == 300 for fid, mag, dur in alch_effects("Psycho")
        )
        assert any(
            fid == psycho_er and math.isclose(mag, 75.0) and dur == 15 for fid, mag, dur in alch_effects("PsychoJet")
        )
        assert any(
            fid == psycho_er and math.isclose(mag, 35.0) and dur == 480 for fid, mag, dur in alch_effects("Psychotats")
        )
        assert len(alch_effects("Overdrive")) == 2  # ExtraDamage25Overdrive removed, Crit + Addiction remain
        agile_mags = [mag for fid, mag, _ in alch_effects("DLC03_Sludgepak_Agile") if (fid & 0xFFFFFF) == 0x04B4B8]
        assert agile_mags == [1.5, 3.0, 4.5, 6.0], agile_mags


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
