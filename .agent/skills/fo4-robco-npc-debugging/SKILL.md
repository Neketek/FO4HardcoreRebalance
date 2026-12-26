---
name: fo4-robco-npc-debugging
description: >-
  Fallout 4 TESNPC LVLN-template engine quirks (the 002261A4 SynthGen2RaceValentine runtime
  placeholder race trap), RobCo_Patcher.dll npc/ filter and save-load mechanics, static ESM
  template-chain auditing, and live RobCo_Patcher.log / console debugging runbook. Use when
  investigating wrong in-game NPC Health/DR/ER/UnarmedDamage or missing/wrong NPC perks,
  authoring npc/ RobCo INIs, auditing LVLN-templated NPCs, or tracing RobCo_Patcher.dll behavior.
---

# Fallout 4 & RobCo Patcher — NPC Template & Runtime Debugging

## 1. The `002261A4` (`SynthGen2RaceValentine`) Placeholder Race Trap

### Root Cause (Engine Behavior at `kDataLoaded`)
- `Fallout4.esm|002261A4` (`SynthGen2RaceValentine`) is **index `[0]`** of `Fallout4.esm`'s `GRUP RACE` array.
- During `TESNPC::InitItemImpl()` at `kDataLoaded` (when RobCo Patcher executes), `Fallout4.exe` overwrites the in-memory `TESNPC::formRace` (`+0x1B8`) with `002261A4` on **every `TESNPC` whose `Use Traits` template chain (`ACBS[14:16] & 0x0001`, via `TPTA[0]` or `TPLT`) resolves to a `LVLN` (`TESLevCharacter`)** — regardless of the `RNAM` race stored on disk in the `.esm`/`.esp`.
- Only **one** real combat NPC in the entire game genuinely uses `002261A4`: `CompanionNickValentine` (`Fallout4.esm|00002F24`). (The other 7 non-templated records are intercom voices and static Far Harbor corpses.)

### Three Failure Modes
1. **Massive False Positives (`filterByRaces=Fallout4.esm|002261A4`):**
   - Putting `002261A4` in `filterByRaces=` inside **any** `npc/` INI matches **all ~1,305+ non-Synth `LVLN`-templated NPCs** of every species (Humans, Settlers, Vertibirds, Turrets, Robots, Super Mutants, Deathclaws, DLC creatures, and mod bosses).
   - Example bug: `BoS202_LvlVertibird` (`00183342`) got overwritten with Synth Gen 2 stats (`320 HP / 40 DR`) instead of Vertibird stats, and `CompanionNickValentine` / non-Synth templated NPCs silently picked up Synth perks or wrong unarmed scaling.
2. **Silent Missed Targets (Partial-Template `LVLN` NPCs):**
   - Because `LVLN`-templated `TESNPC`s have runtime `formRace == 002261A4`, `filterByRaces=<TrueRace>` **never matches them**.
   - Most `LVLN`-templated NPCs set `useStats=True` and `useSpellList=True`, so at spawn time they inherit patched stats/perks from the resolved concrete `Enc*` NPC (masking the miss).
   - **Partial-template `LVLN` NPCs do NOT inherit** and will stay vanilla or unpatched unless explicitly targeted by `filterByNpcs=`:
     - **`useStats=False` (`!(tflags & 0x0002)`):** Keeps own `PRPS` (`Health`, `DR`, `ER`, `UnarmedDamage`). Breaks `NHHR` (`npcs.ini`) and `NHWR` (`npc_creature_unarmed_attack.ini`). Known vanilla+DLC combat cases (10 total; plus `DN102_CoweringGunner` `000FFF69` scripted dying NPC with `-35` PRPS Health): `BoS202_LvlVertibird` (`00183342`), `DNPrime_LvlVertibird` (`00187CFD`), `WorkshopTurretTripod` (`000B3036`), `WorkshopTurretTripodMounted` (`001167A8`), `RR101TourBot` (`001081A4`), `LvlPrewarCultistGuard` (`000BEBA2`), `CZ_RuleBreakerMale` (`00118E93`), `BoSR04Scribe` (`00221253`), `LvlSynth_Institute_Boss` (`001681CB`), `DLC03_ADV017_MutantWolf` (`DLCCoast.esm|0004BA66`).
     - **`useSpellList=False` (`!(tflags & 0x0008)`):** Keeps own `PRKR`/`SPLO` perks. Breaks `NHWR` (`npc_melee_perks.ini`). Includes 39 vanilla+DLC combat NPCs (e.g., `WorkshopNPC` `00020593` & settler variants, `DLC03FarHarborM01MirelurkQueen` `DLCCoast.esm|0000F10B`, `DLC03MQ06_LvlFogCrawler/Angler/Gulper`, `LvlMoleratMS19`, `LvlMutantHoundLegendary`, `DLC04_LvlSupermutantBoss_Rage`, `DLC04_LvlRaiderBoss_Sabine`).
3. **Cell-Reload Zero-HP / Stale-HP Bug (`ActorValueStorage::baseValues` Prepend):**
   - When an already-spawned actor unloads and reloads into a cell (e.g., exiting an interior back into `Commonwealth`), `Fallout4.exe` queries **`baseForm->GetBaseActorValue(Health)`** on the **unexpanded placed `LVLN`-templated `TESNPC`** (not its resolved `Enc*` template) and prepends `(0000031C WaitingForPlayer = 0.0, 000002D4 Health = <val>)` to the front of `ActorValueStorage::baseValues`, ahead of the actor's real resolved Health (`DR`/`ER` are unaffected).
   - Because `Fallout4.exe` discards disk `PRPS` and sets `formRace = 002261A4` on `useStats=True` `LVLN` `TESNPC`s, zeroing `002261A4` in `races.ini` + zeroing `fNPCHealthLevelBonus`/`fHealthEnduranceMult` leaves unpatched `Lvl*` records returning **`0.0 HP`** on cell reload! (Previously masked when `002261A4` was in `npcs.ini`, which silently clobbered cell-reloaded enemies to Synth Gen 2 HP.)
   - Reloading a save temporarily hides the bug because `RobCo_Patcher.dll`'s `iEnableReCalculateStatsWithSaveLoad=1` (added in RobCo `v2.9.0` for this exact engine quirk on save load) runs `SetBaseActorValue(Endurance, GetBaseActorValue(Endurance))`, triggering `Actor::UpdateHealth` from the resolved `Enc*` template — until the cell reloads again.

### Required Fix Pattern & Guardrails
- **Keep a non-zero Health safety floor on `002261A4` in `race/NHHR/races.yml`** (`placeholder_race.hp: 75`, `DR=0, ER=0`): prevents any `LVLN`-templated NPC (vanilla, DLC, or third-party) from ever dropping to `0 HP` on cell reload without needing a bulk FormID list or crushing third-party `useStats=False` bosses. Reloading a save restores exact `Enc*` HP via `iEnableReCalculateStatsWithSaveLoad=1`.
- **NEVER put `002261A4` in `npc/` `filterByRaces=`** — enforced by `FORBIDDEN_NPC_FILTER_RACES` in `src/common/robco.py` and checked by `validate_nhhr.py`, `validate_nhwr.py`, and `validate_patches.py`.
- **Auto-offset Nick Valentine and `useStats=False` `LVLN` NPCs in `NHHR`:**
  - List them under `placeholder_npcs:` in `npcs.yml`; `npcs.py` reads `placeholder_race.hp` from `races.yml`, subtracts it automatically, and emits them in Section 12 right before Player so they override any earlier `filterByKeywordsOr=` match and land on exact target HP (`PRPS + 75`).
- **Target Nick Valentine and partial-template `LVLN` NPCs explicitly via `filterByNpcs=` in `NHWR`:**
  - `NHWR` (`validate_nhwr.py`) enforces **one positive filter per line** to prevent accidental `OR` rules; emit separate `filterByNpcs=` rules (e.g., `1b`/`4b`/`5b`/`6b` in `npc_melee_perks.yml`, `extra_npcs:` in `creature_melee_attack.yml` -> `npc_creature_unarmed_attack.py`).

## 2. Verified `RobCo_Patcher.dll` `npc/` Engine Mechanics
- **Per-patcher key isolation:** `filterByRacesExcluded` exists **only** in `race/`, NOT `npc/`. `RobCo_Patcher.dll` silently ignores unknown keys — a `npc/` rule with only `filterByRacesExcluded` + `filterByNpcsExcluded=Player` will match every non-Player NPC in the game. Always verify keys per patcher via `load_robco_patcher_keys()`.
- **Positive filter `OR` evaluation:** Across distinct positive categories (`filterByNpcs`, `filterByClass`, `filterByRaces`, `filterByKeywords`/`Or`, `filterByFactions`/`Or`), `npc/` evaluates them as **`OR`** (union), then applies `filterByNpcsExcluded` / `filterByKeywordsExcluded` / `filterByFactionsExcluded` afterward.
- **`filterByKeywordsExcluded` template caveat:** Only falls back to `race->HasKeyword()` when `*(uint64_t*)(npc + 0x98) == 0` (non-templated NPCs). Do not rely on keyword exclusions alone to exclude templated NPCs.
- **Save-baked actors (`iEnableReCalculateStatsWithSaveLoad=1`):** Runs `SetBaseActorValue(Endurance, GetBaseActorValue(Endurance))` on loaded `ProcessLists` actors at `kPostLoadGame`, triggering `Actor::UpdateHealth` from the resolved template (which temporarily clears duplicate cell-reload `baseValues` entries) — it does **not** re-read modified `TESNPC::PRPS` for already-spawned (`FFxxxxxx`) concrete actors baked into an existing save, and does **not** run on cell transitions. Always test base-form edits on freshly spawned actors and verify cell unload/reload transitions.

## 3. Fast Debugging Runbook

### Step 1 — In-Game Console Isolation (`player.placeatme` A/B Test)
When an NPC has wrong HP, DR/ER, damage, or perks in-game:
1. Click the actor in console and record RefID (`FFxxxxxx` vs placed), BaseID, `getav health`, `getav damageresist`, `getav energyresist`, and `hasperk <FormID>`.
2. Spawn **both** the reported BaseID and a known non-templated `Enc*` BaseID of the same race:
   ```text
   player.placeatme <SuspectedBaseID>   ; e.g. 00183342 (BoS202_LvlVertibird)
   player.placeatme <ConcreteBaseID>    ; e.g. 00109488 (EncVertibird01Template)
   ```
3. Interpret immediately:
   - **Both wrong:** INI rule missing/not loaded, load-order override, or race `DATA` not zeroed.
   - **Existing world actor wrong, fresh `player.placeatme` right:** Save-baked actor (not a broken INI).
   - **Concrete right, templated wrong:** `LVLN`-template / `002261A4` runtime-race mismatch -> go to Steps 2 & 3.

### Step 2 — Live `RobCo_Patcher.log` Trace (Definitive Ground Truth)
1. Check `iEnablelog` in `../mods/RobCo Patcher/F4SE/Plugins/RobCo_Patcher.ini` and check whether `C:\Users\neket\OneDrive\Documents\My Games\Fallout4\F4SE\RobCo_Patcher.log` already contains `[debug]` entries matching the current deployed INIs.
2. If `iEnablelog=1` is already enabled and the log is current, inspect it directly — no relaunch needed.
3. If `iEnablelog=0` (or the log is stale) **and** the issue is complicated and cannot be solved statically, set `iEnablelog=1` and ask the user to launch Fallout 4 **to the main menu only** (no need to load a save — RobCo runs at `kDataLoaded`), then exit.
4. Inspect `C:\Users\neket\OneDrive\Documents\My Games\Fallout4\F4SE\RobCo_Patcher.log` (note OneDrive Documents redirection; `read_file` works directly, while shell grepping on OneDrive needs `BypassSandbox: true`). Search for the BaseID or EDID (`NPC_ <FormID> [<EDID>]: changed ...` / `added perk ...`) to see the **exact** sequence of INI rules that patched (or skipped) the record.
5. Leave `iEnablelog=1` enabled unless the user asks to disable it (`+0.18 s` one-time startup, ~5 MB overwritten fresh per launch, zero in-game FPS impact).

### Step 3 — Static ESM Template-Chain Audit
Run a read-only Python check from `NeketekHardcoreFalloutOverhaul/` whenever adding new NPC stats/perks or auditing DLC/third-party plugins (`NHWRP`):
- Load `vanilla_records("NPC_")` and `vanilla_records("LVLN")` from `src.common.vanilla` (each record dict uses `r["fid"]`, `r["edid"]`, and `r["subs"]` as `list[tuple[str, bytes]]`).
- Parse `ACBS` (20 bytes): `tflags = struct.unpack_from("<H", acbs, 14)[0]`.
  - Bit `0x0001` (`Use Traits`): resolve template via `TPTA` slot `0` (`struct.unpack_from("<13I", tpta)[0]`) with fallback to `TPLT` (`uint32`). Walk chains of `NPC_` templates while `tflags & 0x0001` until terminating on a `LVLN` or a non-`Use Traits` `NPC_`.
  - Flag any `NPC_` whose `Use Traits` chain hits a `LVLN` **and** has:
    - `!(tflags & 0x0002)` (`useStats=False`) -> must be explicitly targeted in `NHHR` (`npcs.yml`) and `NHWR` (`creature_melee_attack.yml` `extra_npcs:` if applicable).
    - `!(tflags & 0x0008)` (`useSpellList=False`) -> must be explicitly targeted in `NHWR` (`npc_melee_perks.yml`) if it is a combatant.
- Verify the target's true species by inspecting its `RNAM` (and/or the concrete `NPC_`s inside the referenced `LVLN`'s `LVLO` entries).

### Step 4 — Binary Verification (`RobCo_Patcher.dll`)
If runtime logs contradict docs or assumptions, inspect `../mods/RobCo Patcher/F4SE/Plugins/RobCo_Patcher.dll` directly using MSVC `dumpbin.exe /disasm /range:<va_start>,<va_end>` rather than speculating about DLL behavior.

## 4. Verification Checklist After Fixing `npc/` Rules
1. Render and check drift: `uv run scripts/render_all.py` and `uv run scripts/render_all.py --check`.
2. Run validators & lint:
   - `uv run analysis/validate/validate_nhhr.py`
   - `uv run analysis/validate/validate_nhwr.py`
   - `uv run analysis/validate/validate_patches.py`
   - `uv run analysis/validate/verify_vanilla_forms.py`
   - `uv run ruff check` and `uv run ruff format --check`
3. Deploy cleanly after ensuring Fallout 4 is closed (running FO4 locks `.esp` files with `WinError 32`):
   - `uv run scripts/deploy_local.py --mod NHHR NHWR --no-docs --no-esp` (drop `--no-*` if ESPs/docs also changed).
4. Confirm in-game with `player.placeatme <BaseID>`.
