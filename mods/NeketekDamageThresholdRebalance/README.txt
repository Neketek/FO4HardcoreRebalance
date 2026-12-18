Neketek Damage Threshold Rebalance (NDTR)
=========================================

Pure CommonLibF4 F4SE plugin replacing Fallout 4's non-linear armor resistance curve for
Physical and Energy damage with a Fallout: New Vegas-style Damage Threshold (DT) formula,
built-in standalone locational armor, and destructible Power Armor health negation.

Damage Formula
--------------
  baseDT      = innate * fInnateDTRatio + armor * fArmorDTRatio + powerArmor * fPowerArmorDTRatio
                                                                  (hit part, or 6-part avg on explosions)
              = totalResist * fDTRatio                            (bLocationalArmor=0 / magic-effect fallback)
  effectiveDT = baseDT * (1 - AP)
  cap         = fPowerArmorMaxReductionCap (intact PA plating) or fMaxReductionCap (regular/unarmored)
  DMGT        = max(incoming_damage * (1 - cap), incoming_damage - effectiveDT)
  HDMG        = DMGT * limb_multiplier * (1 - pa_negate_fraction)

- Preserves Fallout 4 armor penetration (Piercing magazines, Big Leagues, Iron Fist, etc.).
- Evaluates DT accurately per pellet/beam for multi-pellet shotguns, single-projectile shotgun slugs,
  and laser beam splitters against the finalized hit limb (plus V.A.T.S. damage previews).
- Explosions evaluate worn armor DT as the average across all 6 combat body parts (for both regular
  armor and Power Armor) plus innate DT, rather than summing all 6 worn pieces.
- Maps unused vanilla elemental damage types (dtElectrical, dtFire, dtCryo) onto Energy DT (ER)
  for compatibility with modded pulse/incendiary/cryo weapons; keeps exotic types (dtPoison,
  dtRadiation*) on the vanilla damage formula and preserves them on hybrid hits.

Key Features
------------
- Zero ESPs, zero Papyrus scripts, zero armor or NPC patching required.
- Single universal DLL targeting Fallout 4 OG (1.10.163), NG (1.10.980/984), and AE (1.11.x)
  (tested only on Steam OG 1.10.163; NG and AE are untested).
- Built-in locational armor (Head, Torso, Left/Right Arm, Left/Right Leg) with equal multi-slot
  splitting so full-body outfits and underarmor match Pip-Boy totals rather than duplicating full
  chest DR onto every limb:
  * Covers all vanilla/DLC armor & underarmor slots (30-50, 52), treats Power Armor frames as
    5-part body+limb underarmor, and ignores 50:Neck collar slots on headless coats.
  * Modded items occupying only non-vanilla custom slots (51, 54-58, etc.) are ignored on
    locational hits rather than leaking into innate DT.
  * Enchantment/effect DR & ER bonuses (e.g. Bolstering, Vanguard, PA paint) fold into global
    innate DT just like Toughness, Refractor, and chems.
- Destructible Power Armor health negation:
  * Applies to Physical and Energy/Elemental (DT-governed) damage while keeping totalDamage intact
    so pieces still degrade; exotic HitData channels (Poison/Radiation) stay on vanilla resistances.
  * Direct limb hits: an intact breakable PA piece covering the hit limb negates 100% of wearer
    health damage while degrading piece durability until broken.
  * Explosions: intact breakable PA pieces negate initial blast health damage proportionally across
    all 6 body parts (6/6 intact = 100% negated; missing or broken pieces leak (6 - intact) / 6,
    e.g. missing helmet 5/6 leaks 1/6) while the blast still degrades PA durability.
  * Automatically skipped on actors carrying PowerArmorPreventArmorDamageKeyword (0x001EDF43 —
    e.g. Paladin Danse or unbreakable-PA mods) so they keep full PA DT without being invincible.
- Magic-effect & hazard bleed-through (intended behavior):
  * Secondary explosive enchantments and ground hazards (Molotov fire pools, Plasma/Pulse grenade
    energy bursts, Nuka grenade radiation, incendiary/bleed/acid hazards) run through Fallout 4's
    Magic Effect pipeline outside HitData. Intact Power Armor blocks the initial kinetic blast,
    while heat, EMP/energy surge, radiation, and chemical hazards still bleed through via global DT
    and the bleed-through floor (fMaxReductionCap).

Requirements & Compatibility
----------------------------
- Fallout 4 (tested only on Steam OG 1.10.163; targets NG 1.10.980/984 and AE 1.11.x via Address Library, untested)
- F4SE
- Address Library for F4SE Plugins
- Disable DirectHit when bLocationalArmor=1 (NDTR replaces DirectHit's locational armor & PA negation).
- Disable any Physical/Energy armor-curve GMST overrides when using NDTR.
- Designed to pair with Neketek Hardcore Health Rebalance v2.0.0+ and Neketek Hardcore Weapon
  Rebalance v2.0.0+.

Configuration (F4SE/Plugins/NeketekDamageThresholdRebalance.ini)
----------------------------------------------------------------
[General]
  bEnable=1                 ; 1 = enable Damage Threshold formula, 0 = vanilla Fallout 4 formula
  bDebugLog=0               ; 1 = log every live hit to Documents\My Games\Fallout4\F4SE\NeketekDamageThresholdRebalance.log

[DamageThreshold]
  fDTRatio=1.0              ; fallback DR/ER -> DT multiplier (bLocationalArmor=0 / magic effects)
  fInnateDTRatio=1.0        ; innate/perk/chem DR/ER -> DT multiplier
  fArmorDTRatio=1.0         ; worn armor piece DR/ER -> DT multiplier
  fMaxReductionCap=0.80     ; max DT reduction fraction (0.80 = 20% minimum bleed-through)

[LocationalArmor]
  bLocationalArmor=1          ; 1 = built-in locational armor (disable DirectHit when enabled)
  bSplitMultiSlot=1           ; 1 = split multi-slot armor equally across covered body parts
  bUnderarmorCoversLimbs=1    ; 1 = underarmor (Slot 33) covers torso + limbs (0 = torso only)

[PowerArmor]
  bPowerArmorNegation=1       ; 1 = intact destructible PA pieces negate health damage until broken
  fPowerArmorDTRatio=1.0      ; Power Armor piece & frame DR/ER -> DT multiplier (1.0 = 1:1)
  fPowerArmorMaxReductionCap=0.80 ; max DT reduction fraction on intact PA plating (0.80 = 20% bleed-through)
  fPlayerPADamageMult=2.0     ; Player PA durability wear multiplier (vanilla NPC PA wears at 3.0x)
  fNPCPADamageMult=1.0        ; NPC PA durability wear multiplier (vanilla NPC GMST is already 3.0x)

Debug Log Legend (bDebugLog=1)
------------------------------
  A="..." (0xFormID) IDR=.. IER=.. ADR=.. AER=.. [PD|ED|ED:Elec|ED:Fire|ED:Cryo|Other]DMG=.. DT=.. AP=.. DMGT=.. [<Part>]LMB=.. HDMG=.. PADMG=..
  - IDR / IER : Innate DR / ER (race, perks, chems)
  - ADR / AER : Worn Armor DR / ER (hit body part, or 6-part average on [EXPLOSION] hits)
  - [...]DMG  : Incoming per-hit damage before DT (PD, ED, mapped elemental ED:Elec/Fire/Cryo, or vanilla Other)
  - DT / AP   : Base Damage Threshold and armor penetration fraction (0.00-1.00)
  - DMGT      : Damage through DT before body-part multiplier
  - [Part]LMB : Hit body part (or Global for explosions) and engine limb/weakspot multiplier
  - HDMG      : Final health damage dealt to actor
  - PADMG     : Power Armor durability damage taken (hit piece on direct hits, full suit on [EXPLOSION])
  - Suffixes  : [EXPLOSION], [MELEE], [BASH], [SNEAK], [CRIT], [BLOCK], [PA-NEGATE] (full / 6/6 PA),
                [PA-NEGATE k/6] (partial explosion PA), [PA-UNBREAKABLE] (unbreakable-PA keyword),
                [NO-PENDING] (pipeline miss; also emits a [warning] line with aggressor/weapon/flags/dmgTypes)
  - Anomalies : One-time-per-FormID [info] line when an unmapped custom-slot armor is ignored, plus
                [warning] lines on worn-armor > sheet-AV mismatches or non-finite HitData damage.
