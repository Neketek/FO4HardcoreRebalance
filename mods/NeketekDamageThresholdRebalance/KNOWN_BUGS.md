# Neketek Damage Threshold Rebalance (NDTR) — Known Bugs & Limitations

Tracked unverified runtime targets and engine-level limitations.

## Unverified Runtime Targets

### 1. Anniversary Edition (`1.11.x`) `Actor::DoHitMe` Call-Site Offset
- **Where:** `src/callsite_patcher.cpp` (`ResolveDoHitMeAddress`), `src/constants.h` (`Hook::kDoHitMeCallOffset_NG = 0x8F7`)
- **Details:** On OG (`1.10.163`), `Actor::DoHitMe` resolves directly via Address Library ID `881215`. On NG (`1.10.980/984`), it decodes the `E8 rel32` call at `+0x8F7` inside caller ID `2229323`. On AE (`1.11.137+`), if Bethesda's recompile shifted instructions inside `2229323`, `+0x8F7` may no longer point to the `call Actor::DoHitMe` instruction.
- **Current behavior:** Safely checks `opcode == 0xE8` and logs a warning before falling back to immediate DT (degrading per-pellet locational DT and Power Armor health negation rather than crashing).
- **Next step:** Verify the offset on an AE `1.11.x` binary or replace `+0x8F7` with a direct NG/AE Address Library ID or caller pattern scan once an AE install is available to test.

## Engine & Architecture Limitations

### 2. Magic Effects & Ground Hazards Use Global Summed Resistance (`a_hitData == nullptr`)
- **Where:** `src/damage_hook.cpp` (`CalcDamageFactor_GlobalHook`, `EvaluateImmediateFactor`)
- **Details:** `ActiveEffect` / `EITM` / `HAZD` damage (Molotov burning pools, Plasma/Pulse grenade energy bursts, Flamer burn DoTs, spell hits) calls `CombatFormulas::CalcDamageFactor` without a `HitData*` or `RE::Actor*` pointer. Consequently:
  1. It evaluates global `totalResist * fDTRatio` (summed across all worn armor pieces) rather than 6-part average armor DT.
  2. If a modded Magic Effect uses an unused vanilla elemental AV (`FireResist`, `ElectricResist`, `FrostResist`), NDTR cannot read the target's `EnergyResist` AV because no victim pointer is available, so it uses whatever value the engine passed (typically `0` on vanilla armor).
- **Note:** Magic-effect / hazard bleed-through past Power Armor health negation is intentional and documented in `README.txt`.

### 3. Pure Mapped-Elemental Hits Without Physical or `dtEnergy` Cannot Infer AP
- **Where:** `src/damage_hook.cpp` (`EvaluateImmediateFactor`, `Actor_DoHitMe_Hook`)
- **Details:** Hybrid weapons with `dtElectrical`/`dtFire`/`dtCryo` alongside Physical damage (e.g. Pulse Slug shotguns with piercing receivers) inherit the hit's Physical AP scale on live hits, and weapons with `dtEnergy` use Energy AP. However, a weapon dealing **only** `dtElectrical`/`dtFire`/`dtCryo` (no Physical and no `dtEnergy`, or hitting a target with `0` DR) has no non-zero resistance AV from which to infer AP and falls back to `AP = 0.00` against `totalER`.

## Pending In-Game Verification

### 4. Explosion Power Armor Durability Degradation (`PADMG`)
- **Where:** `src/damage_hook.cpp` (`Actor_DoHitMe_Hook`)
- **Details:** Direct hits with `healthDamage = 0` are verified live to degrade PA piece durability (`PADMG = 1.00`), and explosion logging tracks all 6 PA pieces (`kPartBit_All`). Confirm in-game with Frag Grenades / Molotovs in Power Armor that vanilla `Actor::DoHitMe` degrades PA pieces as expected on `kExplosion` hits when `healthDamage` is negated to `0.00`.
