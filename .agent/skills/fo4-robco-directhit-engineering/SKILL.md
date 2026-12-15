---
name: fo4-robco-directhit-engineering
description: >-
  Verified Fallout 4 engine mechanics, RobCo_Patcher.dll rule constraints, DirectHit DR
  inversion formulas, creature/weapon/explosive scaling rules, and binary ESL .esp builder
  conventions. Use when authoring or debugging RobCo templates/configs, balance formulas,
  or binary .esp plugins in NeketekHardcoreFalloutOverhaul.
---

# Fallout 4, RobCo Patcher & DirectHit Engineering Reference

## RobCo_Patcher.dll Verified Constraints
- **Directory layout:** The top-level folder inside `F4SE/Plugins/RobCo_Patcher/` **must** be the record type (`aimModel/`, `ammo/`, `armor/`, `explosion/`, `npc/`, `objectModification/`, `race/`, `weapon/`), with the mod abbreviation subfolder underneath (`<record_type>/<MOD_ABBR>/<stem>.ini`).
- **Filter logic (`AND` vs `OR`):**
  - Never combine two positive `filterBy*` keys on the same Weapon INI line — `RobCo_Patcher.dll` evaluates them as **`OR`**, not `AND`.
  - Multiple keywords inside a single `filterByKeywords=A,B` key **are** evaluated as **`AND`** (used for Power Armor slot targeting: `ArmorTypePower,ma_PA_Helmet|ma_PA_Torso|ma_PA_Arm|ma_PA_Leg`).
- **Level scaling vs random range:**
  - `min~max` **with** `levelRange=A~B` performs deterministic linear interpolation by level.
  - `min~max` **without** `levelRange` picks a random value in range per record.
- **FormID formatting:**
  - ESL-flagged plugins (`FE xxx`): 3-digit local FormID (`00000XXX`, masked `& 0xFFF`).
  - Full ESP/ESM plugins: 6-digit FormID (`00XXXXXX`).

## Fallout 4 Combat & Scaling Mechanics
- **Unarmed creature scaling:**
  - Engine formula: `Base Melee Damage = WEAP.attackDamage + NPC AV UnarmedDamage (000002DF)`.
  - Unarmed creatures/robots set `WEAP.attackDamage = dmg_min` and scale `0~(dmg_max - dmg_min)` on `UnarmedDamage (000002DF)` across `levelRange` in `npc_creature_unarmed_attack.ini`.
  - Dedicated equipped weapons (e.g., Behemoth Fire Hydrant, Swan Anchor, Assaultron Blades) scale on `WEAP` only in `creature_melee_attack.ini`.
- **DirectHit DR damage math (`src/common/balance.py`):**
  - `calc_fo4_final_damage(raw, dr, ap_fraction=0.0)` and `invert_fo4_raw_damage(target_final, dr, ap_fraction=0.0)` implement the DirectHit curve (`damage_factor=0.344`, `scaling_exp=0.65`, `max_coeff=0.99`, `max_dr=165`).
  - `max_dr = 165` represents Assault Marine / Heavy Metal chest ×3 DirectHit without Toughness/Refractor.
- **Ammo KE scaling (`src/common/ammo.py`):**
  - `3.0 * KE^0.5 + floor` (`floor = 5`); Gauss 2mm EC adds `+100` base energy damage.
- **Explosives scaling (`src/common/explosives.py`):**
  - Anchored to `frag_damage = round_value(human_health_max * frag_hp_rel, round_step)` (`470 * 1.1 -> 520`), perkless basis (1-shot at epicenter vs `max_dr`, survivable with radius falloff). All other explosives scale relative to Frag.
- **Power Armor piece health (`NHHR`):**
  - Split by slot via `ArmorTypePower` + slot keyword: Arms & Legs `5.0x`, Helmet `3.0x`, Torso `2.0x`.
- **Reload speed perks (no native Entry Point):**
  - FO4 has no native `Mod Reload Speed` PERK Entry Point. Implement reload speed bonuses via `PRKE type 1` conditional Ability `SPEL` applying `MGEF 0x00127560` (`AbFortifyReloadSpeedMult` -> AV `0x2D3`).

## Binary ESL `.esp` Builder Conventions
- Header flags: ESL (`0x0200`), HEDR version `0.95`.
- Never emit `NPC_` overrides or Papyrus scripts.
- Unlocalized `.esp` files overriding localized `.esm` records must emit null-terminated ASCII strings (not string table indices).
- Preserve existing FormIDs across rebuilds (e.g., `NHWR_Core_Perks_NPCMelee.esp`: `0x01000800` Human, `0x01000802` Synth, `0x01000803` Super Mutant; Feral Ghouls intentionally excluded).
- Always run `uv run .agent/scripts/nhwr/verify_perks_esp.py` after rebuilding any perk `.esp`.
