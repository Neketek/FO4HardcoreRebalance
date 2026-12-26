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
- **Directory layout & late-loader ordering:** The top-level folder inside `F4SE/Plugins/RobCo_Patcher/` **must** be the record type (`aimModel/`, `ammo/`, `armor/`, `explosion/`, `npc/`, `objectModification/`, `race/`, `weapon/`), with the mod abbreviation subfolder underneath (`<record_type>/<MOD_ABBR>/<stem>.ini`). For late-loader patches where load order matters (overriding records also targeted by another INI — primarily in separate patch modules like `NHWRP` overriding `weapon/NHWR/`), use a `z_`-prefixed directory (e.g., `weapon/z_NHWRP/<normal_name>.ini`) or a `z_`-prefixed filename; standalone patches without load-order conflicts do not need `z_`.
- **Filter logic (`AND` vs `OR` & per-patcher keys):**
  - Never combine two positive `filterBy*` keys on the same Weapon INI line — `RobCo_Patcher.dll` evaluates them as **`OR`**, not `AND`.
  - Multiple keywords inside a single `filterByKeywords=A,B` key **are** evaluated as **`AND`** (used for Power Armor slot targeting: `ArmorTypePower,ma_PA_Helmet|ma_PA_Torso|ma_PA_Arm|ma_PA_Leg`).
  - **`filterByRacesExcluded` is `race/`-only (NOT supported in `npc/`):** `RobCo_Patcher.dll`'s `npc/` patcher silently ignores `filterByRacesExcluded` (causing a rule with only `filterByRacesExcluded` + `filterByNpcsExcluded=Player` to match every non-Player NPC in the game). Additionally, `npc/` `filterByKeywordsExcluded` only falls back to `race->HasKeyword()` when `*(uint64_t*)(npc + 0x98) == 0` (non-templated NPCs); use explicit `filterByRaces=` for reliable race targeting across templated NPCs. All mod validators verify keys per-patcher via `load_robco_patcher_keys()`.
  - **NEVER put `Fallout4.esm|002261A4` (`SynthGen2RaceValentine`) in `npc/` `filterByRaces=`:** `002261A4` is index `[0]` in `Fallout4.esm`'s `GRUP RACE`, so at `kDataLoaded` `Fallout4.exe` assigns it as a runtime placeholder `TESNPC::formRace` (`+0x1B8`) on all ~1,200+ `LVLN`-templated (`useTraits=True`) NPCs of every species. Keep `002261A4` in `race/NHHR/races.ini` only, target Nick Valentine (`00002F24`) and partial-template (`useStats=False` / `useSpellList=False`) `LVLN` NPCs explicitly via `filterByNpcs=`. Enforced by `FORBIDDEN_NPC_FILTER_RACES`. See the `fo4-robco-npc-debugging` skill for the full mechanics, ESM audit pattern, and `RobCo_Patcher.log` debugging runbook.
- **Level scaling vs random range:**
  - `min~max` **with** `levelRange=A~B` performs deterministic linear interpolation by level.
  - `min~max` **without** `levelRange` picks a random value in range per record.
- **Clearing `WEAP.DAMA` entries:** Use `damageTypesToRemove=<Plugin|FormID>` to strip unwanted vanilla typed damage (e.g., `TurretMountedShotgun01` `+18 dtPhysical`) rather than leaving a zero-value entry; reserve `changeDamageTypes=...=0` for records whose vanilla `DAMA` is `0` (e.g., `DLC03VRBeam`).
- **FormID formatting:**
  - ESL-flagged plugins (`FE xxx`): 3-digit local FormID (`00000XXX`, masked `& 0xFFF`).
  - Full ESP/ESM plugins: 6-digit FormID (`00XXXXXX`).

## Fallout 4 Combat & Scaling Mechanics
- **Unarmed creature scaling:**
  - Engine formula: `Base Melee Damage = WEAP.attackDamage + NPC AV UnarmedDamage (000002DF)`.
  - Unarmed creatures/robots set `WEAP.attackDamage = dmg_min` and scale `0~(dmg_max - dmg_min)` on `UnarmedDamage (000002DF)` across `levelRange` in `npc_creature_unarmed_attack.ini`.
  - Dedicated equipped weapons (e.g., Behemoth Fire Hydrant, Swan Anchor, Assaultron Blades) scale on `WEAP` only in `creature_melee_attack.ini`.
- **Damage curve math (`src/common/balance.py`):**
  - `calc_fo4_final_damage(raw, dr, ap_fraction=0.0)` and `invert_fo4_raw_damage(target_final, dr, ap_fraction=0.0)` implement the vanilla FO4 curve (`damage_factor=0.15`, `scaling_exp=0.365`, `max_coeff=0.99`, `max_dr=165`).
  - `max_dr = 165` represents Assault Marine / Heavy Metal chest 55 × 3.0 DirectHit (or summed vanilla armor) without Toughness/Refractor.
- **Ammo KE scaling (`src/common/ammo.py`):**
  - `round(1.0 * KE^0.5 * damage_mult) + damage_offset` (`damage_mult=1.0`, `damage_offset=5`, overridable per caliber); weapon bases add `+6` pistol / `+7` rifle (`+35` Gauss Rifle).
- **Explosives scaling (`NHWR_Core_Perks_ExplosiveScaling.esp`):**
  - Global hidden perk (`NHWR_ExplosiveDamageScale`) distributed to the Player and all NPCs/creatures/robots/turrets via `npc_explosive_perks.ini`: `EP 124` (`Mod Incoming Explosion Damage`) `×2.0`, paired with `EP 99` (`Mod Explosive Damage`) `×0.5` gated on `HasLegendary_Weapon_ExplosiveBullets` (`001E73BC`) so Explosive legendary guns stay `1.0×`. Legacy per-explosion `explosives.ini` / `NHWR_Core_Explosives.esp` are disabled.
- **Power Armor piece health (`NHWR`):**
  - Split by slot via `ArmorTypePower` + slot keyword (`power_armor_health.ini`): Helmet `3.0×`, Arms & Legs `2.0×`, Torso `1.0×`.
- **Reload speed perks (no native Entry Point):**
  - FO4 has no native `Mod Reload Speed` PERK Entry Point. Implement reload speed bonuses via `PRKE type 1` conditional Ability `SPEL` applying `MGEF 0x00127560` (`AbFortifyReloadSpeedMult` -> AV `0x2D3`).
- **OMOD `DATA` binary property enums:**
  - Properties are 24-byte structs at the end of `OMOD.DATA`. For `vt=1` (Float) and `vt=6` (FormID+Float): `fn=0` = `SET`, `fn=1` = `MUL+ADD` (`×(1 + val)`), `fn=2` = `ADD` (`+val`). Key `pid`s: `0` `Speed`, `28` `AttackDamage`, `31` `Keywords`, `77` `DamageTypeValues`.

## Binary ESL `.esp` Builder Conventions
- **Framework:** each plugin is `src/esp/<Name>.py` (a `Builder(EspBuilder)` from `src/common/esp.py`) + `src/configs/esp/<Name>.yml`; all format/engine constants and `VanillaForm` refs live in `src/common/esp_constants.py` (no magic numbers or `bytes.fromhex()` vanilla payload copies); shared helpers live in `esp_gmst.py`, `esp_perks.py`, `esp_spells.py`, `vanilla.py` / `strings.py` (fingerprint-cached in gitignored `.cache/vanilla/`, auto-invalidating on OG ↔ Next-Gen/AE updates). Build with `uv run scripts/build_esps.py [--check] [--refresh-cache] [--only <Name>]`.
- Header: ESL (`0x0200`), HEDR `0.95`, `numRecords` = records + GRUPs (TES4 excluded), one `MAST`+`DATA` pair per master (`masters:` list in the YAML overrides the class default); `INTV` is emitted unless the builder sets `include_intv = False`.
- RobCo Patcher cannot patch `ENCH` (enchantment) records or perk entry points; those live in ESL builders (`src/esp/<Name>.py` + `src/configs/esp/<Name>.yml`).
- Never emit `NPC_` overrides or Papyrus scripts.
- Unlocalized `.esp` files overriding localized `.esm` records must emit null-terminated ASCII strings (not string table indices); resolve vanilla localized names with `src.common.strings.localized_string`.
- Preserve existing FormIDs across rebuilds (e.g., `NHWR_Core_Perks_NPCMelee.esp`: `0x01000800` Human, `0x01000802` Synth, `0x01000803` Super Mutant; Feral Ghouls intentionally excluded).
- Condition functions: `HasPerk` 448, `HasKeyword` 560, `HasMagicEffectKeyword` 693 (spell tabs), `GetBaseActorValue` 277 (perk attribute requirement, run-on reference player `0x14`).
- **Hidden NPC perks & master remapping:** `PerkBuilder` supports `full=None` (omits localized `FULL`) and dynamic master remapping via `active_masters` (`masters:` in YAML, e.g., `NHWR_Core_Perks_NPCBalance.esp` with `Fallout4.esm` + `DLCNukaWorld.esm`). Never set `is_or=True` on the final `CTDA` of a `PRKC` tab chain.
- **V.A.T.S. Hit Chance (`EP 122` vs `EP 123`):** `EP 122` (`0x7A`, 2 tabs) only modifies **headshot** chance; use `EP 123` (`0x7B`, `TABS_OWNER_ONLY = 1`, `EP_FN_MULTIPLY`) for overall V.A.T.S. hit chance across all body parts.
- **Typed Incoming Damage Mitigation (`EP 94` + `EP 113`):** Pair `EP 94` (`Mod Typed Incoming Damage`, `TABS_TYPED_DAMAGE = 4`) with `EP 113` (`Mod Typed Incoming Spell Magnitude`, `TABS_TYPED_DAMAGE = 4`), gating `PRKC_DAMAGE_TYPE` (`3`) on `FN_LAST_HIT_DAMAGE_TYPE` (`736`) `== 1.0` with `p1 = DMGT_*` (e.g., `DMGT_ENERGY` `0x00060A81`), so both weapon hits and energy hazards/spells are mitigated.
- **`WornHasKeyword` Throwable-Slot Trap (Unarmed Checks):** `WornHasKeyword` (`682`) checks **all** equipped slots (main hand, throwables, armor). Never gate bare-fisted perks on `WornHasKeyword(ObjectTypeWeapon) == 0 OR WornHasKeyword(WeaponTypeUnarmed) == 1`: bare fists aren't worn (`WeaponTypeUnarmed == 0`), while 13+ vanilla/DLC grenades & mines carry `ObjectTypeWeapon` and break bare-handed perks whenever any grenade is equipped (also avoid `GetWeaponAnimType == 0` for passive DR because holstered guns can evaluate as `0`). Negate weapon-class keywords including `QuickkeyGun` (`0x0010C485`) to catch novelty DLC guns (`AcidSoaker`, `ThirstZapper`, `PaddleBall`).
- **Multi-Rank, DLC-Extended Perks & `MGEF.DNAM` Localization:** Single-record multi-rank perks (`HC_AdrenalinePerk`, `DATA[2] = 10`) select ranks via the `PRKE` `rank` byte (`ep_float(..., rank=r)`). `PerkBuilder.vanilla_perk()` picks the winning override within `active_masters` so DLC 3-rank `NNAM` loops (`ActionBoy`, `SteadyAim`, `Awareness`) stay intact without pulling absent DLC masters. On overridden `.esm` `MGEF` records in unlocalized `.esp` files, replace **both** `FULL` and `DNAM` with ASCII `zstr(...)` (`zstr("")` for empty `DNAM` — never keep vanilla's 4-byte `0x00000000` string ID).
- **Mid-Save `PRKE_ABILITY` Lifecycle:** Creation Engine attaches/removes a perk's `PRKE_ABILITY` (`type 1`) spell only on `AddPerk` / `RemovePerk`. Editing an existing vanilla `SPEL` in place (or emptying its effects, e.g., `AbPerkRefractor`) updates mid-save automatically; removing a `PRKE_ABILITY` block without neutralizing its `SPEL` leaves already-granted spells active mid-save, and adding a brand-new `SPEL` won't attach to already-owned perks without re-adding the perk.
- After rebuilding any plugin run `uv run scripts/build_esps.py --check`, `uv run analysis/validate/verify_esps.py`, and `uv run analysis/validate/verify_vanilla_forms.py`.
