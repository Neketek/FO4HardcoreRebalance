# Neketek Damage Threshold Rebalance (NDTR) — Archived / Addon Roadmap

> **Status: ARCHIVED (On Hold)**
> Base `NHHR`, `NHWR`, and `NHWRP` are now balanced around **Fallout 4's vanilla damage curve (`Factor = 0.15, Exp = 0.365`) with summed global armor** — `NDTR` is not required and is shelved until further notice.

## Intended Role If Revived
At best, `NDTR` will ship as a **standalone optional addon** on top of `NHHR` + `NHWR`.
- Base `NHHR` and `NHWR` must remain balanced for the vanilla damage curve.
- `NDTR` itself must contain **all override configs (RobCo INIs) and override ESPs** needed to override `NHHR` and `NHWR` when `NDTR` is enabled.
- **Do not create these override files while `NDTR` is archived** — keep this list updated whenever base `NHHR`/`NHWR` configs or ESPs diverge further from DT balance so nothing is missed if `NDTR` is turned back on.

## Missing Override Files (Required Before Re-Enabling `NDTR`)

1. **`NHHR` Creature & NPC DR/ER Override (RobCo INI — missing)**
   - **Why needed:** Base `NHHR` (`mods/NeketekHardcoreHealthRebalance/src/configs/npc/NHHR/npcs.yml` + `health_table.compute.config.yml`) now uses vanilla summed-armor DR/ER tiers (`0 / 15–20 / 25–40 / 40–75 / 65–115 / 265–350`, including fortified turrets at `35–75` DR / `25–50` ER and Vertibirds at `265–350` DR / `190–250` ER). Under 1:1 DT, those values are far too high (e.g., Protectrons at `65` DT would block `.308`; Vertibirds at `350` DT would block everything).
   - **What to override:** Ship an `NDTR`-owned RobCo NPC INI loading after `NHHR/npcs.ini` restoring DT-calibrated innate DR/ER tiers (`0 / 5 / 15 / 20–30 / 45`).
   - **Reference snapshot:** Git commits `735d212` / `fa3960e` (`mods/NeketekHardcoreHealthRebalance/src/configs/npc/NHHR/npcs.yml` & `health_table.compute.config.yml`).

2. **`NHHR` Companion Resistance Override (`abCompanionResistAdjust` — missing)**
   - **Why needed:** Base `NHHR_Core_Companions.esp` disabled `abCompanionResistAdjust` (`companion_resist.enabled: false`), leaving Codsworth & Nick Valentine on vanilla `+10`/tier (`+40` DR/ER at Lv50). Under 1:1 DT, `+40` ER makes Codsworth near-immune to lasers (`45` DT).
   - **What to override:** Ship an `NDTR` ESL overriding `SPEL` `0x00225F7C` (`abCompanionResistAdjust`) back down to `+1.25`/tier (`+5` DR/ER at Lv50).
   - **Reference snapshot:** Git commit `fa3960e` (`mods/NeketekHardcoreHealthRebalance/src/configs/esp/NHHR_Core_Companions.yml`).

3. **`NHWR` Unarmored & Defensive Perks Override (`NHWR_Core_Perks_Unarmored.esp` & `NHWR_Core_Perks_DLCFactions.esp` — missing)**
   - **Why needed:** Base `NHWR_Core_Perks_Unarmored.esp` uses vanilla summed-armor magnitudes (`Toughness`: `+20/+40/+60/+80/+100` DR & ER unarmored, `+10..+50` armored; `Rooted`: `+25/+50` DR/ER; `Refractor` is `-5%..-25%` incoming Energy damage and needs no DT override), and `NHWR_Core_Perks_DLCFactions.esp` sets `Protector of Acadia` (`DLC03_ArcadiaProtector`) to `+100` DR & ER for 30s. Under 1:1 DT, `+50` to `+100` flat DT makes the player nearly untouchable by small/medium arms.
   - **What to override:** Ship an `NDTR` ESL overriding `Toughness`, `Rooted`, and `DLC03_ArcadiaProtector` back to DT-calibrated values (`Toughness` `+6/+12/+18/+24/+30` DR & ER unarmored / `+3..+15` armored; `Rooted` `+10/+20`; `Protector of Acadia` `+30` DR & ER).
   - **Reference snapshot:** Git commit `fa3960e` (`mods/NeketekHardcoreWeaponRebalance/src/configs/esp/NHWR_Core_Perks_Unarmored.yml`).

4. **`NHWR` Power Armor Limb Durability Override (`power_armor_health.ini` — missing / needs review)**
   - **Why needed:** Base `NHWR` (`mods/NeketekHardcoreWeaponRebalance/src/configs/armor/NHWR/power_armor_health.yml`) applies `3.0×` HP on PA Helmets (`0.75×` Torso HP) and `2.0×` HP on Arms/Legs (`0.50×` Torso HP) for the vanilla curve. Under `NDTR`'s PA health negation + `fPlayerPADamageMult=2.0`, boosted helmet/limb HP makes PA pieces more durable unless compensated.
   - **What to override:** Either ship an `NDTR` RobCo armor override resetting PA piece `healthMult` (or recalibrate `fPlayerPADamageMult` / `fNPCPADamageMult` in `NeketekDamageThresholdRebalance.ini` to account for `3.0×` Helmet / `2.0×` limb HP).

5. **`NHWR` Optional Chem DR/ER Override (`NHWR_Opt_Chems.esp` — missing)**
   - **Why needed:** Optional `NHWR_Opt_Chems.esp` sets Med-X to `+100` DR/ER and Psycho / Psycho Jet / Psychotats to `+50 / +75 / +35` DR/ER for Fallout 4's vanilla damage curve. Under 1:1 DT, `+50` to `+100` flat DT from a chem makes the player immune to most firearms.
   - **What to override:** If `NHWR_Opt_Chems.esp` is used alongside `NDTR`, ship an `NDTR` ESL overriding Med-X / Psycho / Psycho Jet / Psychotats DR & ER magnitudes down to DT-calibrated values (e.g. `+30` Med-X, `+15 / +20 / +10` Psycho family).

6. **`NHWR` NPC & Creature Melee Armor Penetration Override (`NHWR_Core_Perks_NPCMelee.esp` — needs review)**
   - **Why needed:** Base `NHWR_Core_Perks_NPCMelee.esp` grants `50%` melee/unarmed AP to Humans, Synths, and general creatures/robots, `60%` AP to Super Mutants, and `25%` AP to apex/boss creatures & heavy robots for Fallout 4's vanilla damage curve (`0.15 / 0.365`). Under 1:1 DT, `50%–60%` AP directly halves DT on every melee swing, which may let low-tier creatures/humanoids bypass heavy armor DT more aggressively than intended.
   - **What to override:** Re-evaluate and override `NHWR_Core_Perks_NPCMelee.esp` `dr_mult` values in an `NDTR` ESL if revived.

7. **`NHWR` / `NHWRP` Ammo & Energy Base Offset Override (`ammo_formula.damage_offset` — needs review)**
   - **Why needed:** Base `balance.yml` raised `ammo_formula.damage_offset` from `5` to `15` (and cascaded `+10` damage into `ammo.ini`, `munitions_ammo.ini`, and derived Laser/Plasma/turret/robot energy tiers) so low-caliber rounds stay viable against Fallout 4's vanilla summed-DR curve without DirectHit. Under 1:1 DT, `+10` flat damage directly defeats `10` extra points of DT across all low/mid calibers and energy weapons.
   - **What to override:** Re-evaluate ammo/energy `damage_offset` (e.g. restore `+5` via an `NDTR` late-loading RobCo ammo + weapon override, or recalibrate `NDTR` armor DT scaling) if revived.

## Other Open Notes Before Re-Enabling
- **Runtime testing:** `NDTR` has only been tested on **Steam OG (`1.10.163`)**; Next-Gen (`1.10.980/984`) and Anniversary Edition (`1.11.x`) remain untested (see [KNOWN_BUGS.md](KNOWN_BUGS.md)).
- **Release/deploy exclusion:** `package.yml` is marked `archived: true`, so `scripts/release.py`, `scripts/package.py`, and `scripts/deploy_local.py` automatically skip `NDTR` unless explicitly targeted with `--mod NDTR`. Remove `archived: true` if `NDTR` is ever promoted to an active release.
