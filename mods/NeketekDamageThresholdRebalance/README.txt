Neketek Damage Threshold Rebalance (NDTR)
=========================================

Pure CommonLibF4 F4SE plugin replacing Fallout 4's non-linear armor resistance curve for
Physical and Energy damage with a Fallout: New Vegas-style Damage Threshold (DT) formula,
built-in standalone locational armor, and destructible Power Armor health negation.

Damage Formula
--------------
  baseDT      = innate * fInnateDTRatio + armor * fArmorDTRatio   (locational hits)
              = totalResist * fDTRatio                            (explosions / global hits)
  effectiveDT = baseDT * (1 - AP)
  DMGT        = max(incoming_damage * (1 - fMaxReductionCap), incoming_damage - effectiveDT)
  HDMG        = DMGT * limb_multiplier   (0 while intact destructible PA negates health damage)

- Preserves Fallout 4 armor penetration (Piercing magazines, Big Leagues, Iron Fist, etc.).
- Evaluates DT accurately per pellet/beam for shotguns and laser beam splitters against the
  finalized hit limb (plus V.A.T.S. damage previews).
- Leaves Poison, Radiation, Fire, Cryo, and other non-DR/ER damage types completely vanilla.

Key Features
------------
- Zero ESPs, zero Papyrus scripts, zero armor or NPC patching required.
- Single universal DLL supporting Fallout 4 OG (1.10.163), NG (1.10.980/984), and AE (1.11.x).
- Built-in locational armor (Head, Torso, Left/Right Arm, Left/Right Leg) with equal multi-slot
  splitting so full-body outfits and underarmor match Pip-Boy totals rather than duplicating full
  chest DR onto every limb.
- Destructible Power Armor health negation (intact pieces absorb health damage while degrading
  durability until broken).

Requirements & Compatibility
----------------------------
- Fallout 4 (OG 1.10.163, NG 1.10.980/984, or AE 1.11.x)
- F4SE
- Address Library for F4SE Plugins
- Disable DirectHit when bLocationalArmor=1 (NDTR replaces DirectHit's locational armor & PA negation).
- Disable NHWR_Opt_GMST_DamageFormula.esp when using NDTR for Physical & Energy damage.
- Designed to pair with Neketek Hardcore Health Rebalance v2.0.0+ and Neketek Hardcore Weapon
  Rebalance v2.0.0+.

Configuration (F4SE/Plugins/NeketekDamageThresholdRebalance.ini)
----------------------------------------------------------------
[General]
  bEnable=1                 ; 1 = enable Damage Threshold formula, 0 = vanilla Fallout 4 formula
  bDebugLog=0               ; 1 = log every live hit to Documents\My Games\Fallout4\F4SE\NeketekDamageThresholdRebalance.log

[DamageThreshold]
  fDTRatio=1.0              ; fallback DR/ER -> DT multiplier (global/explosion hits)
  fInnateDTRatio=1.0        ; innate/perk/chem DR/ER -> DT multiplier
  fArmorDTRatio=1.0         ; worn armor piece DR/ER -> DT multiplier
  fMaxReductionCap=0.80     ; max DT reduction fraction (0.80 = 20% minimum bleed-through)

[LocationalArmor]
  bLocationalArmor=1        ; 1 = built-in locational armor (disable DirectHit when enabled)
  bSplitMultiSlot=1         ; 1 = split multi-slot armor equally across covered body parts
  bUnderarmorCoversLimbs=1  ; 1 = underarmor (Slot 33) covers torso + limbs (0 = torso only)
  bPowerArmorNegation=1     ; 1 = intact destructible PA pieces negate health damage until broken

Debug Log Legend (bDebugLog=1)
------------------------------
  A="..." (0xFormID) IDR=.. IER=.. ADR=.. AER=.. [PD|ED]DMG=.. DT=.. AP=.. DMGT=.. [<Part>]LMB=.. HDMG=.. PADMG=..
  - IDR / IER : Innate DR / ER (race, perks, chems)
  - ADR / AER : Locational worn Armor DR / ER at the hit body part
  - [PD|ED]DMG: Incoming per-pellet Physical or Energy damage before DT
  - DT / AP   : Base Damage Threshold and armor penetration fraction (0.00-1.00)
  - DMGT      : Damage through DT before body-part multiplier
  - [Part]LMB : Hit body part and engine limb/weakspot multiplier
  - HDMG      : Final health damage dealt to actor
  - PADMG     : Power Armor piece durability damage taken on that hit
