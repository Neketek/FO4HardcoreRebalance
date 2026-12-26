---
name: fo4-overhaul-bug-hunting
description: >-
  Systematic bug-hunting and audit runbook for NeketekHardcoreFalloutOverhaul active mods (NHHR,
  NHWR, NHWRP), their ESL plugins, RobCo Patcher INIs, installed MO2 third-party plugins, balance
  configs, and generated docs. Use when auditing for bugs, investigating unexpected in-game damage
  or perk behavior, verifying third-party weapon/OMOD compatibility, or doing a pre-release sweep.
---

# Neketek Hardcore Fallout Overhaul — Bug-Hunting Runbook

## Core Audit Principles
- **Active mods only:** Audit `NHHR`, `NHWR`, and `NHWRP`; exclude archived mods (`archived: true` in `package.yml`, e.g., `NDTR`) unless explicitly requested.
- **Zero false positives:** Never flag a suspected bug from comments, filenames, or assumptions alone. Verify every candidate directly against installed vanilla/DLC ESMs (`FO4_DATA_DIR`), built `.esp` binaries, installed MO2 plugins (`../mods/`), or strings in the installed `RobCo_Patcher.dll`.
- **Audit before editing:** During a bug sweep, present a severity-ranked report of verified issues and wait for user confirmation before modifying files or committing.
- **Self-inflicted bug focus:** Prioritize bugs introduced or exposed by our plugins/INIs/configs over unrelated vanilla game bugs; report mid-save ability-spell caveats honestly so the user can decide between a workaround or requiring a new save.
- **Prefer simple fixes:** Favor clean, self-contained fixes (e.g., neutralizing a hidden vanilla perk in an ESL, or adding a targeted override in `weapon/z_NHWRP/`) over brittle global patches.
- **Avoid PowerShell quoting traps:** Put multi-line audit scripts in the conversation scratch directory and run via `uv run python <script.py>` from the monorepo root instead of complex inline `python -c "..."` strings.

## 1. Fallout 4 Engine & Vanilla/DLC ESM Sweep
- **Hidden NPC damage-scaling perks:** Scan `PERK` records applied to creatures, bosses, and Coursers (`crDamage*`, `crRangedDmgPerk`, `Courser*`, `LegendaryAccuracyPerk`, `crMirelurkSpawnDamage50`, `DLC04_*`) for unwanted damage multipliers.
  - When neutralizing a perk in `NHWR_Core_Perks_NPCBalance.esp`, byte-diff against the ESM to confirm all `PRKE type 0` (quest stage), `PRKE type 1` (ability), header `CTDA`s, and non-damage utility entry points (e.g., `EP_WEAPON_RANGE`, `EP_WEAPON_SPREAD`) are preserved.
  - Verify every NPC/weapon relying on `crRangedDmg` AV (e.g., `WeapBloatfly`) receives an explicit flat weapon damage fallback in `weapons_turret_robot_ranged.yml`.
- **Leftover `WEAP.DAMA` typed damage:** Setting `attackDamage=0` on a ballistic weapon/turret does **not** clear `DAMA` subrecords (e.g., `TurretMountedShotgun01` `0022B18B` carried `+18 DAMA dtPhysical`). Scan patched ballistic weapons for non-empty `DAMA` and remove unwanted entries with `damageTypesToRemove=<Plugin|FormID>` (use `changeDamageTypes=...=0` only when preserving vanilla `DAMA=0` such as `DLC03VRBeam`).
- **Unarmed & NPC melee double-stacking:**
  - Verify `RACE.UNWP` (unarmed weapon) + `NPC_ AV UnarmedDamage (0x2DF)` in ESMs so races sharing `UnarmedHuman` (`SynthGen1/2Race`) don't stack twice and races with dedicated unarmed weapons (`SuperMutantRace`) carry `0` `0x2DF`.
  - Exclude named melee bosses carrying their own vanilla melee multiplier perks (e.g., `DLC04Oswald` `0001763B`) from `npc_melee_perks.yml`.
- **Global explosive scaling side effects:** Verify `NHWR_Core_Perks_ExplosiveScaling.esp` pairs `EP_INCOMING_EXPLOSION_DAMAGE` (`124`) with a counter-multiplier on `EP_EXPLOSIVE_DAMAGE` (`99`) gated on `HasLegendary_Weapon_ExplosiveBullets` (`001E73BC`) so Explosive legendary guns stay `1.0x`.

## 2. Third-Party MO2 Plugin & OMOD Audit (`../mods/`)
- **Non-standard ammo/keyword collisions with `NHWR/weapons.ini`:**
  - *Zero-damage ammo + ballistic keywords:* Third-party weapons carrying `WeaponTypeBallistic`/`Shotgun` while firing 0-damage exotic ammo (`CWAuto5.esp` Gamma Shotgun firing `AmmoGammaCell`) get crushed to `+6`/`+7` base damage.
  - *Broad energy ammo rule + huge OMOD multipliers:* Weapons matched by `filterByAmmos` (e.g., `AmmoFusionCore` -> `44E`) whose vanilla base was tiny (`1E`) and whose workbench OMODs use large `MUL+ADD` multipliers (`CWCalico.esp` *Lone Star* `3x`/`5x` receivers -> `53` stock / `141` Hardened / `229` Powerful).
- **Verify OMOD `DATA` properties accurately before flagging:**
  - In FO4 OMOD `DATA` (24-byte properties at the end of `DATA`): for `vt=1` (Float) and `vt=6` (FormID+Float), `fn=0` = `SET`, `fn=1` = `MUL+ADD` (`×(1 + val)`), `fn=2` = `ADD` (`+val`).
  - Always check **both** damage (`pid=28` `AttackDamage`, `pid=77` `DamageTypeValues`) **and** fire rate (`pid=0` `Speed`) before calling a high multiplier a bug (e.g., `AttachPack.esp|000EFB2E` Heavy Charging Barrel has `dtEnergy +4.8` paired with `Speed -0.85` -> intentional slow cannon like vanilla Charging Barrels).
  - Check **both** stock attachments (what `player.additem` spawns with) and upgradable workbench OMODs matching the weapon's `ma_*` keyword (`MNAM`).
- **Missing base `WeaponType*` keywords:** Before flagging a third-party `WEAP` missing `WeaponTypePistol`/`Rifle`/`Shotgun`, inspect its Grip/Stock OMODs (`pid=31` `Keywords`) to see if keywords are injected at runtime.
- **OMOD global receiver patching hazard:** Avoid global `objectModification` receiver patches that can break special barrel conversions (e.g., Harpoon Flechette/Barbed or `SET`-damage barrels).

## 3. RobCo Patcher INI & Ordering Audit
- **Key validation:** Confirm every RobCo INI key exists in the installed `RobCo_Patcher.dll` (checked by `validate_nhwr.py` and `validate_patches.py`).
- **Multi-positive filter trap:** Never combine two positive `filterBy*` keys on the same Weapon rule (`RobCo_Patcher.dll` evaluates them as `OR`).
- **Late-loader ordering (`z_` prefix):** Any RobCo patch where load order matters (overriding records also targeted by another INI — primarily in separate patch modules like `NHWRP` overriding `weapon/NHWR/weapons.ini`) must live in a `z_`-prefixed directory (e.g., `weapon/z_NHWRP/<normal_name>.ini`) or use a `z_`-prefixed filename so it loads last under every directory/path comparator (note ASCII `'P'` `0x50` < `'\\'` `0x5C`, while `'z'` `0x7A` > `'N'`/`'n'`). Only needed where load order matters; standalone non-overlapping patches (`ammo/NHWRP/`, `aimModel/NHWRP/`, `armor/NHWRP/`) stay unprefixed.
- **Sync & duplication:** Check for duplicate FormIDs, comment-value drift, and `races.yml` vs `npcs.yml` coupling (`Player 00000007` last in `npcs.ini`).
- **`LVLN`-templated NPC & `002261A4` audit:** Never put `Fallout4.esm|002261A4` (`SynthGen2RaceValentine`) in `npc/` `filterByRaces=`, and explicitly cover `useStats=False` / `useSpellList=False` `LVLN`-templated NPCs via `filterByNpcs=`; see `fo4-robco-npc-debugging` for the static ESM template-chain audit and live `RobCo_Patcher.log` trace runbook.

## 4. Binary ESL Plugin Audit
- Verify ESL flag (`0x0200`), HEDR `0.95`, zero `NPC_` edits, zero Papyrus scripts, valid master remapping (`active_masters` for non-standard master sets), and zero unresolved `{placeholder}` strings.
- Audit `PERK` records: `DATA[1]` level gates, `NNAM` rank chains (note if vanilla higher ranks remain untouched, e.g., `Rooted03`), `CTDA` `OR` flags (never leave trailing `is_or=True` on the final CTDA of a `PRKC` tab), and `PERK.DESC` text vs binary `EPFD` / `SPEL.EFIT` magnitudes.
- Audit `BPTD` plugins (`NHHR_Opt_Limbs.esp`) against vanilla ESMs to ensure every included record has real changes and matches docs 1-to-1.
- Verify **all** localized string subrecords on overridden `.esm` records — including `MGEF.DNAM` (must be 1-byte `b"\x00"` or printable ASCII, never a 4-byte localized string ID like `0x00000000`; gated by `verify_esps.py`).
- Cross-check perk entry-point IDs, tab counts, and rank mechanics: `EP 123` (`TABS_OWNER_ONLY = 1`) for overall V.A.T.S. hit chance (not headshot-only `EP 122`), `EP 94 + EP 113` paired for typed incoming damage mitigation, `PRKE` `rank` bytes on single-record multi-rank perks, DLC-extended `NNAM` loops (`ActionBoy`, `SteadyAim`, `Awareness`), and `PRKE_ABILITY` mid-save spell attachment/leak behavior.
- Validate `WornHasKeyword` weapon exclusion lists (e.g., `Iron Fist` unarmed DR) against every playable `WEAP` in ESMs + MO2 plugins and confirm throwables (`ObjectTypeWeapon` grenades/mines) cannot disable bare-handed effects.

## 5. Balance Basis, Tooling & Docs Drift Audit
- **Shared balance anchors:** Verify root `balance.yml` (`human_health_min/max`, `max_dr`, `damage_factor`, `scaling_exp`) and `analysis/balance/*.py` (e.g., `fo4_dmg_calc.py`) match the active in-game formula (`0.15 / 0.365`, `max_dr: 165`) — stale pre-v2.0 values (`0.344 / 0.65`, `max_dr: 55`) silently corrupt calculations.
- **Tooling safety:** Verify `--dry-run` modes (e.g., `scripts/deploy_local.py --dry-run`) run read-only `--check` passes and never mutate workspace files.
- **Docs accuracy:** Verify `README.txt` and `NEXUS_DESCRIPTION.bbcode.txt` match `docs.yml` + `docs_context.py` via `render_docs.py --check`, have no stale hardcoded counts or perk rank descriptions, and follow Nexus BBCode hygiene (inline `[font=Courier New]` instead of block `[code]`, bullet lists instead of wide ASCII tables).
- **Cross-mod template/INI comment drift:** Whenever a perk's mechanics or keyword dependencies change (e.g., Refractor moving off `ObjectTypeArmor`), grep all `.j2` templates, `.yml` configs, and `docs.yml` across **all active mods (`NHHR`, `NHWR`, `NHWRP`)** for stale references.
- **Run all gates:** `render_all.py --check`, `render_docs.py --check`, `build_esps.py --check`, `ruff check`, `ruff format --check`, `format_cpp.py --check`, and all 5 scripts in `analysis/validate/`.
