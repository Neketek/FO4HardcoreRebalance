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
- **Damage curve math (`src/common/balance.py`):**
  - `calc_fo4_final_damage(raw, dr, ap_fraction=0.0)` and `invert_fo4_raw_damage(target_final, dr, ap_fraction=0.0)` implement the vanilla FO4 curve (`damage_factor=0.15`, `scaling_exp=0.365`, `max_coeff=0.99`, `max_dr=230`).
  - `max_dr = 230` represents Assault Marine / Heavy Metal chest ×3 DirectHit (or summed vanilla armor) without Toughness/Refractor.
- **Ammo KE scaling (`src/common/ammo.py`):**
  - `round(1.0 * KE^0.5 * damage_mult) + damage_offset` (`damage_mult=1.0`, `damage_offset=5`, overridable per caliber); weapon bases add `+6` pistol / `+7` rifle (`+35` Gauss Rifle).
- **Explosives scaling (`NHWR_Core_Perks_ExplosiveScaling.esp`):**
  - Global hidden perk (`NHWR_ExplosiveDamageScale`) distributed to the Player and all NPCs/creatures/robots/turrets via `npc_explosive_perks.ini`: `EP 124` (`Mod Incoming Explosion Damage`) `×2.0`, paired with `EP 99` (`Mod Explosive Damage`) `×0.5` gated on `HasLegendary_Weapon_ExplosiveBullets` (`001E73BC`) so Explosive legendary guns stay `1.0×`. Legacy per-explosion `explosives.ini` / `NHWR_Core_Explosives.esp` are disabled.
- **Power Armor piece health (`NHWR`):**
  - Split by slot via `ArmorTypePower` + slot keyword (`power_armor_health.ini`): Helmet `3.0×`, Arms & Legs `2.0×`, Torso `1.0×`.
- **Reload speed perks (no native Entry Point):**
  - FO4 has no native `Mod Reload Speed` PERK Entry Point. Implement reload speed bonuses via `PRKE type 1` conditional Ability `SPEL` applying `MGEF 0x00127560` (`AbFortifyReloadSpeedMult` -> AV `0x2D3`).

## Binary ESL `.esp` Builder Conventions
- **Framework:** each plugin is `src/esp/<Name>.py` (a `Builder(EspBuilder)` from `src/common/esp.py`) + `src/configs/esp/<Name>.yml`; all format/engine constants and `VanillaForm` refs live in `src/common/esp_constants.py` (no magic numbers or `bytes.fromhex()` vanilla payload copies); shared helpers live in `esp_gmst.py`, `esp_perks.py`, `esp_spells.py`, `vanilla.py` / `strings.py` (fingerprint-cached in gitignored `.cache/vanilla/`, auto-invalidating on OG ↔ Next-Gen/AE updates). Build with `uv run scripts/build_esps.py [--check] [--refresh-cache] [--only <Name>]`.
- Header: ESL (`0x0200`), HEDR `0.95`, `numRecords` = records + GRUPs (TES4 excluded), one `MAST`+`DATA` pair per master (`masters:` list in the YAML overrides the class default); `INTV` is emitted unless the builder sets `include_intv = False`.
- RobCo Patcher cannot patch `ENCH` (enchantment) records or perk entry points; those live in ESL builders (`src/esp/<Name>.py` + `src/configs/esp/<Name>.yml`).
- Never emit `NPC_` overrides or Papyrus scripts.
- Unlocalized `.esp` files overriding localized `.esm` records must emit null-terminated ASCII strings (not string table indices); resolve vanilla localized names with `src.common.strings.localized_string`.
- Preserve existing FormIDs across rebuilds (e.g., `NHWR_Core_Perks_NPCMelee.esp`: `0x01000800` Human, `0x01000802` Synth, `0x01000803` Super Mutant; Feral Ghouls intentionally excluded).
- Condition functions: `HasPerk` 448, `HasKeyword` 560, `HasMagicEffectKeyword` 693 (spell tabs), `GetBaseActorValue` 277 (perk attribute requirement, run-on reference player `0x14`).
- After rebuilding any plugin run `uv run scripts/build_esps.py --check`, `uv run analysis/validate/verify_esps.py`, and `uv run analysis/validate/verify_vanilla_forms.py`.
