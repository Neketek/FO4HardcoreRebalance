"""Builder for NHWR_Opt_Perk_ActionBoy.esp (optional Action Boy / Action Girl Max AP + AP regen overhaul).

Values: src/configs/esp/NHWR_Opt_Perk_ActionBoy.yml. Vanilla/DLC PERK and SPEL records are read from the
installed game (DLCCoast.esm overrides base-game Ranks 1-2 and adds Rank 3).
"""

from __future__ import annotations

import struct
from typing import Any

from src.common.esp import EspPaths, ParsedEsp, build_esp, ctda_has_perk, run_cli
from src.common.esp_constants import MGEF_FORTIFY_ACTION_POINT_RATE, MGEF_FORTIFY_ACTION_POINTS
from src.common.esp_perks import PerkBuilder
from src.common.esp_spells import Effect, spel_record
from src.common.vanilla import vanilla_record, vanilla_records, vanilla_sub


class Builder(PerkBuilder):
    masters = ("Fallout4.esm", "DLCCoast.esm")

    @staticmethod
    def vanilla_perk(edid: str) -> dict[str, Any]:
        """Return the winning (last-loaded) vanilla/DLC PERK record so DLCCoast 3-rank overrides are preserved."""
        return next(p for p in reversed(vanilla_records("PERK")) if p["edid"] == edid)

    def description_fields(self) -> dict[str, Any]:
        ranks = self.cfg["ranks"]
        return {
            **super().description_fields(),
            "ap_list": "+" + "/".join(str(int(r["max_ap"])) for r in ranks),
            "regen_list": "+" + "/".join(str(int(r["regen_pct"])) for r in ranks) + "%",
            "levels": "/".join(str(max(1, int(r["level"]))) for r in ranks),
        }

    def _rank_conditions(self, rank_pairs: list[tuple[int, int]], index: int) -> tuple[bytes, ...]:
        """Mutually exclusive conditions for rank `index` across both Action Boy and Action Girl."""
        conds: list[bytes] = []
        if index > 0:
            boy_fid, girl_fid = rank_pairs[index]
            conds.append(ctda_has_perk(boy_fid, 1.0, is_or=True))
            conds.append(ctda_has_perk(girl_fid, 1.0))
        for higher_boy, higher_girl in rank_pairs[index + 1 :]:
            conds.append(ctda_has_perk(higher_boy, 0.0))
            conds.append(ctda_has_perk(higher_girl, 0.0))
        return tuple(conds)

    def _build_ability(self, rank_pairs: list[tuple[int, int]]) -> bytes:
        spell = self.cfg["ability_spell"]
        base_rate = float(self.cfg["base_ap_regen_rate"])
        spit = vanilla_sub(vanilla_record("SPEL", spell["formid"]), "SPIT")
        effects: list[Effect] = []
        # Keep AP-rate effects at indices 0..2 matching vanilla DLCCoast.esm AbPerkActionBoyGirl so mid-save
        # installs/upgrades never bind a saved effect index to the wrong ActorValue MGEF, then append Max AP effects.
        for idx, rank in enumerate(self.cfg["ranks"]):
            conds = self._rank_conditions(rank_pairs, idx)
            rate_bonus = base_rate * (float(rank["regen_pct"]) / 100.0)
            effects.append(Effect(MGEF_FORTIFY_ACTION_POINT_RATE, rate_bonus, conditions=conds))
        for idx, rank in enumerate(self.cfg["ranks"]):
            ap_bonus = float(rank["max_ap"])
            if ap_bonus > 0:
                conds = self._rank_conditions(rank_pairs, idx)
                effects.append(Effect(MGEF_FORTIFY_ACTION_POINTS, ap_bonus, conditions=conds))
        return spel_record(spell["formid"], spell["edid"], spell["name"], spit, effects)

    def groups(self) -> list[tuple[str, list[bytes]]]:
        ranks = self.cfg["ranks"]
        rank_pairs = [(self.perk_fid(r["boy_edid"]), self.perk_fid(r["girl_edid"])) for r in ranks]
        self.spel_records.append(self._build_ability(rank_pairs))
        self.spel_fids.append(self.cfg["ability_spell"]["formid"])

        for rank in ranks:
            desc = self.fmt(rank["desc"], **rank)
            self.perk(
                rank["boy_edid"],
                "Action Boy",
                desc,
                [],
                level=rank["level"],
                num_ranks=len(ranks),
                keep_non_ep=True,
            )
            self.perk(
                rank["girl_edid"],
                "Action Girl",
                desc,
                [],
                level=rank["level"],
                num_ranks=len(ranks),
                keep_non_ep=True,
            )
        return self.perk_groups()

    def verify(self, esp: ParsedEsp) -> None:
        super().verify(esp)
        ranks = self.cfg["ranks"]
        base_rate = float(self.cfg["base_ap_regen_rate"])
        (ability,) = esp.records("SPEL")
        efids = [struct.unpack("<I", d)[0] for d in ability.all("EFID")]
        efits = [round(struct.unpack("<fII", d)[0], 4) for d in ability.all("EFIT")]
        expected_efids = [MGEF_FORTIFY_ACTION_POINT_RATE] * len(ranks) + [
            MGEF_FORTIFY_ACTION_POINTS for r in ranks if float(r["max_ap"]) > 0
        ]
        expected_efits = [round(base_rate * float(r["regen_pct"]) / 100.0, 4) for r in ranks] + [
            round(float(r["max_ap"]), 4) for r in ranks if float(r["max_ap"]) > 0
        ]
        assert efids == expected_efids, f"EFID mismatch: {efids}"
        assert efits == expected_efits, f"EFIT mismatch: {efits}"

        # Verify 3-rank NNAM loops for both genders
        perks = esp.by_fid("PERK")
        for key in ("boy_edid", "girl_edid"):
            fids = [self.perk_fid(r[key]) for r in ranks]
            for idx, fid in enumerate(fids):
                rec = perks[fid]
                assert rec.first("DATA")[2] == len(ranks), rec.edid
                nnam = struct.unpack("<I", rec.first("NNAM"))[0]
                assert nnam == fids[(idx + 1) % len(fids)], f"{rec.edid}: bad NNAM 0x{nnam:08X}"


def build(*, check: bool = False) -> tuple[EspPaths, bool]:
    return build_esp(__file__, Builder, check=check)


if __name__ == "__main__":
    run_cli(build)
