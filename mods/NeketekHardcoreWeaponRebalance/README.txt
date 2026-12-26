Neketek Hardcore Weapon Rebalance (RobCo Patcher Edition)
=========================================================

In its core concept, the mod is simple: make everyone and everything suffer.

Pure Vanilla + DLC kinetic-energy weapon, creature/robot, Power Armor, V.A.T.S., explosive, and perk
overhaul (RobCo Patcher + ESL plugins, zero scripts). Built on a vanilla-aligned 1x scale alongside
Neketek Hardcore Health Rebalance (120-160 HP humans) for Fallout 4's vanilla damage curve and
summed armor (with optional DirectHit 3.0x support).

- Caliber Ballistics & Hardware Energy: Ammo KE drives firearm damage (+6/+7 small bases; 0 Minigun;
  +35 Gauss) so receivers scale naturally. Laser matches 5.56mm (60/64E; Gatling 54E); Plasma deals
  Laser-tier on each split (120/128 total).
- Mod-Friendly Melee & Explosives: Playable melee weapons and EXPL records stay untouched; melee
  scales via player (+100-200%) and NPC perks, while explosives scale globally via a 2.0x
  incoming-explosion perk (Explosive legendaries kept at 1.0x).
- Combat, V.A.T.S. & Optional Modules: Tighter shotguns (4.5/6.0 deg), slot-balanced Power Armor HP,
  deadlier V.A.T.S. (25% DR, 10% select speed), proficiency-focused perks, plus optional Action
  Boy/Girl, Combat Chems, Durable Vehicles, 2x XP, and per-DLC Commonwealth distribution.

Author's Note
-------------
Something between SCOURGE, True Damage, and Better Locational Damage without the quirks that
bothered me. If something feels overpowered, check if it's logical — Ada with dual Gatling Lasers or
automatic weapons are OP, and that's the point; if you want a harder run, don't use OP stuff. These
mods give you the tools to challenge yourself.

Tuned more arcadey than realistic — 20mm hits like a truck because it should. Vanilla's damage curve
with summed armor works well as-is (and lets me wear a hat without being forced into a helmet).
Early game is brutal and eases up with better gear, though one-shots still happen to humble your
ass. Want it a bit more forgiving? Use optional DirectHit with the included config.

Not my first modding rodeo, just my first public release — also a testbed for agentic coding
workflows.

Bug reports and balance suggestions are welcome, though updates will slow down now that I've found
zen.

Source Code & Balance Configs (GitHub): https://github.com/Neketek/FO4HardcoreRebalance

Installation & Requirements
---------------------------
- Hard Requirements: Fallout 4 + Automatron, Far Harbor, Nuka-World, F4SE, Address Library, and
  RobCo Patcher (iEnableAmmoPatching=1, iEnableWeaponPatching=1, iEnableArmorPatching=1,
  iEnableNPCPatching=1, iEnableAimModelPatching=1; plus iEnableLeveledListPatching=1 for optional
  DLC distribution). No other hard requirements.
- Soft Requirement: Neketek Hardcore Health Rebalance — companion health & resistance overhaul.
- Plugins: All plugins are ESL-flagged with zero scripts (Core plugins stay enabled; Opt plugins and
  DLC distribution INIs are optional).
- Difficulty: Balanced for 1.0x outgoing / 1.0x incoming (Normal or symmetric multipliers).

Incompatibilities
-----------------
- True Damage (& Perk Module): Disable completely.
- DirectHit Armor Multiplier Submods: Disable separate x2/x3/x4 RobCo submods if using NHWR's
  included 3.0x DirectHit.ini.
- Other Perk, Chem & V.A.T.S. Overhauls: Mods editing the same vanilla/DLC perks, combat chems
  (NHWR_Opt_Chems.esp), or V.A.T.S. GMSTs (fVATSPlayerDamageMult, fVATSTimeMultTargetSelect,
  fVATSStrangerMaxHPPerc, iVATSStrangerMaxHP) conflict with the corresponding NHWR_*.esp module.

Recommendations & Companion Mods
--------------------------------
- Neketek Hardcore Health Rebalance — companion health & resistance overhaul.
- Neketek Hardcore Weapon Rebalance Patches — third-party compatibility patches.
- Armor Options:
  * Default (Vanilla Summed Armor): Balanced directly for Fallout 4's vanilla damage curve (0.15 /
    0.365) — no extra armor plugin needed.
  * Optional — DirectHit (3.0x): Recommended for locational armor and Power Armor health negation.
    Load NHWR below DirectHit to use the included DirectHit.ini (fArmorMultiplier=3.0,
    fArmorTypedMultiplier=3.0, iPowerArmorNegation=1).

================================================================================
TECHNICAL DETAILS
================================================================================

Core Formulas & Mechanics (v2.0.0 — 1x Vanilla Scale)
-----------------------------------------------------
- Firearm Caliber Damage: Ammo = round(1.0 * KE_Joules^0.5 * damage_mult) + damage_offset (defaults:
  damage_mult = 1.0, damage_offset = 15, overridable per caliber: .44 x1.5, .45-70 x1.15, .308 x1.2,
  12ga x1.5, Railway x1.3, Harpoon x3.15, 2mm EC x3, .50 BMG x3.4, Cannonball x3.5).
- Ballistic Weapon Base: Pistols = +6 | Rifles / Assault Rifles / Shotguns = +7 | Minigun = 0 |
  Gauss Rifle = +35 | Harpoon Gun = +50.
- Ballistic Receivers (Natural Small-Base Scaling): Vanilla and modded ballistic receivers
  (including caliber conversions) stay unpatched so OMOD MUL+ADD applies subtly to the +6/+7 base
  without 2x damage swings or breaking special launcher barrel conversions.
- Energy Weapons (Hardware-Scaled Capacitors & Barrels): Capacitors and barrels stay vanilla so
  Overcharged / Sniper / Auto mods scale naturally. Standard Laser = 60E (Pistol/Base) / 64E
  (Rifle), Gatling Laser = 54E, Alien Blaster = 60E, Standard Plasma = 60P + 60E (120) Pistol / 64P
  + 64E (128) Rifle.
- Playable Melee: Left at vanilla base values (scaled via Big Leagues / Iron Fist +100-200% and NPC
  melee perks +100-150%) for broad compatibility with third-party melee weapon mods.
- Global Explosive Scaling: Vanilla EXPL records stay untouched for compatibility with third-party
  explosive mods. Instead, NHWR_Core_Perks_ExplosiveScaling.esp + npc_explosive_perks.ini weakens
  resistance against explosives across every actor (Player, NPCs, creatures, robots, turrets &
  Vertibirds) via a 2.0x incoming explosion damage perk (effective Frag -> 300, stacking with
  Demolition Expert R4 up to 3.5x -> 525; Explosive legendary guns are cancelled back to 1.0x, and
  Padded/Dense/Explosive Shielding armor mods still mitigate multiplicatively).
- Destructible Vehicles (NHWR_Opt_Vehicles.esp): Raises vehicle durability (1,200 HP Cars, 2,000 HP
  Vans/Trucks, 30% Physical / 25% Energy resistance) so cars provide viable cover under v2.0.0
  weapon damage without exploding from a few stray hits.
- Shotgun Spread: Vanilla 12 deg Aim Models tightened to 4.5 / 6.0 deg with 0.75x ADS (3.4 deg).
- Power Armor Durability (power_armor_health.ini): Slot-specific piece health across vanilla, DLC,
  and modded Power Armor (ArmorTypePower): Helmet 3.0x, Torso 1.0x, Arms 2.0x, Legs 2.0x (brings
  T-45/T-51/T-60/X-01 helmets to 0.75x Torso HP and limbs to 0.50x Torso HP, ~0.67x effective
  durability with 0.75x limb damage).

V.A.T.S. Rebalance
------------------
Removes vanilla V.A.T.S. god-mode DR while supporting dedicated V.A.T.S. builds without flat damage
inflation.

- V.A.T.S. Incoming Damage (NHWR_Core_GMST_VATS.esp, Core): Raises fVATSPlayerDamageMult from
  vanilla 0.10 (90% damage reduction) to 0.75 (25% damage reduction / 75% incoming damage), removing
  panic-button immunity during V.A.T.S. attacks.
- V.A.T.S. Target-Selection Speed (NHWR_Core_GMST_VATS.esp, Core): Raises fVATSTimeMultTargetSelect
  from vanilla 0.04 (4% speed) to 0.1 (10% real-time speed) so target selection stays readable while
  keeping pressure up and shifting real incoming-damage risk to V.A.T.S. playback.
- Mysterious Stranger Trigger Thresholds (NHWR_Core_GMST_VATS.esp, Core): Raises
  fVATSStrangerMaxHPPerc from vanilla 0.40 (40%) to 0.75 (75% remaining HP) and iVATSStrangerMaxHP
  from vanilla 150 to 5,000 so Mysterious Stranger can actually trigger against high-HP enemies and
  bosses under NHHR/NHWR's higher lethality (vanilla appearance odds stay unchanged).
- Weapon Proficiency V.A.T.S. Bonuses (NHWR_Core_Perks_Ranged.esp & NHWR_Core_Perks_Melee.esp):
  Gunslinger, Rifleman, Commando, and Heavy Gunner grant +1/2/3/4/5% V.A.T.S. hit chance and
  -1/2/3/4/5% V.A.T.S. AP cost across 5 ranks; Iron Fist and Big Leagues grant -5/10/15/20/25%
  V.A.T.S. AP cost.
- Accuracy, Crits & Multi-Target Perks (NHWR_Core_Perks_Combat.esp &
  NHWR_Core_Perks_DLCFactions.esp): Better Criticals trimmed to +15/30/50% crit damage; Concentrated
  Fire gives +5/10/15% consecutive V.A.T.S. accuracy (fixing Bethesda's broken R2 damage bug and
  removing R3 damage); Gun-Fu shifts to -5/10/15% V.A.T.S. AP cost and guaranteed crits starting on
  your 5th / 4th / 3rd target; Black Widow / Lady Killer V.A.T.S. accuracy fixed to apply to all
  body parts (+5/10/15%); Awareness R2 keeps +5% V.A.T.S. hit chance only.
- Action Boy / Action Girl (NHWR_Opt_Perk_ActionBoy.esp, Optional — requires DLCCoast.esm): 3 ranks
  (Lv 1 / 8 / 16) granting +50/75/100% AP regeneration plus +25/+50 Max AP at Ranks 2-3 to support
  pure V.A.T.S. builds.

What's Included (Core Vanilla + DLC Only)
-----------------------------------------
1. F4SE\Plugins\RobCo_Patcher\ammo\NHWR\ammo.ini — Kinetic-energy caliber damage for all Vanilla +
   DLC ballistic/physical ammos (with per-caliber damage_mult and +15 default offset).
2. F4SE\Plugins\RobCo_Patcher\weapon\NHWR\weapons.ini — Ballistic weapon base (+6 Pistols, +7
   Rifles/ARs/Shotguns), out-of-range dropoff, shotgun 0.75x ADS tightening, and Vanilla Laser &
   Plasma balance.
3. F4SE\Plugins\RobCo_Patcher\weapon\NHWR\weapons_exotics.ini — Minigun (0 base -> pure 48 from
   5mm), Gauss Rifle (+35 base on 382 2mm EC -> 417), Harpoon Gun (+50 base on 288 Harpoon -> 338),
   Flamer (17E/tick), Cryolator (18E/tick), Junk Jet (50), Acid Soaker (15 Poison).
4. F4SE\Plugins\RobCo_Patcher\weapon\NHWR\weapons_turret_robot_ranged.ini — Normalizes turret,
   Vertibird, Bloatfly, and robot ranged weapons (synced robot/turret laser tiers: 35 / 42 / 48 / 54
   / 60 / 64E; fire-rate-balanced robot flamers: Mr. Handy & Codsworth 3E/tick, Protectron 5E/tick,
   Sentry Bot heavy burst flamer 35E; Nuka-World CompanionAmmo10mm robot fixes; plus Liberty Prime &
   DiMA VR beam restorations).
5. F4SE\Plugins\RobCo_Patcher\weapon\NHWR\bash.ini — Unified ranged bash tiers across Ballistic,
   Laser, Plasma, and Heavy guns (5 / 8 / 12).
6. F4SE\Plugins\RobCo_Patcher\weapon\NHWR\creature_melee_attack.ini +
   npc\NHWR\npc_creature_unarmed_attack.ini — Rebalances all Vanilla + DLC creature & robot melee
   weapons and scales level-based NPC UnarmedDamage (000002DF) cleanly around 160 HP and endgame
   armor.
7. F4SE\Plugins\RobCo_Patcher\aimModel\NHWR\shotgun_spread.ini — Tightens Vanilla CombatShotgun_AM &
   DoubleBarrelShotgun_AM from 12/12 deg to 4.5/6.0 deg.
8. F4SE\Plugins\RobCo_Patcher\armor\NHWR\power_armor_health.ini — Slot-specific base piece health
   multipliers on all vanilla, DLC & modded Power Armor (Helmet 3.0x, Torso 1.0x, Arms 2.0x, Legs
   2.0x).
9. F4SE\Plugins\RobCo_Patcher\armor\NHWR\armored_outfits.ini — Tags 51 playable vanilla + DLC
   armored outfits and DLC armored helmets with ObjectTypeArmor (000F4AE9) so Toughness halves
   consistently when wearing them, and strips Bethesda's stray ObjectTypeArmor tag from Wraparound
   Goggles, Gunner Guard Outfit, and Athletic Outfit so plain clothes, underarmors, Vault Suits,
   Grognak's Costume, Hazmat Suit, hats & glasses stay unarmored.
10. F4SE\Plugins\RobCo_Patcher\leveledList\NHWR\dlc_automatron.ini, dlc_far_harbor.ini,
    dlc_nuka_world.ini (Optional) — Pure RobCo leveled-list patches distributing Automatron, Far
    Harbor, and Nuka-World weapon, melee, ammo, armor, rare Nuka-Cola, and Calmex Silk sub-lists
    independently across Commonwealth NPCs, vendors, and loot (zero ESPs, zero uniques).
11. F4SE\Plugins\DirectHit.ini — Optional pre-configured 3.0x DirectHit config
    (fArmorMultiplier=3.0, fArmorTypedMultiplier=3.0, iPowerArmorNegation=1); harmless if DirectHit
    is not installed.
12. Core ESLs (11 modular ESL-flagged plugins, zero scripts):
  * NHWR_Core_GMST_VATS.esp — fVATSPlayerDamageMult = 0.75 (25% V.A.T.S. damage reduction vs vanilla
    90%), fVATSTimeMultTargetSelect = 0.1 (10% target-select world speed vs vanilla 4%),
    fVATSStrangerMaxHPPerc = 0.75 (75% HP threshold vs vanilla 40%), iVATSStrangerMaxHP = 5,000 (vs
    vanilla 150).
  * NHWR_Core_Perks_Ranged.esp — Gunslinger, Rifleman, Commando, Heavy Gunner (Lv 1 / 5 / 10 / 15 /
    20).
  * NHWR_Core_Perks_Melee.esp — Big Leagues, Iron Fist (Lv 1 / 5 / 10 / 15 / 20).
  * NHWR_Core_Perks_Stealth.esp — Ninja, Mister Sandman (Lv 1 / 8 / 16).
  * NHWR_Core_Perks_Explosives.esp — Demolition Expert (Lv 1 / 6 / 12 / 18).
  * NHWR_Core_Perks_ExplosiveScaling.esp + npc\NHWR\npc_explosive_perks.ini — Weakens explosive
    resistance across Player + all NPCs, creatures, robots & turrets (2.0x incoming explosion
    damage; Explosive legendary bullets cancelled back to 1.0x).
  * NHWR_Core_Perks_Combat.esp — Bloody Mess (Lv 1 / 6 / 12 / 18), Black Widow / Lady Killer, Nerd
    Rage!, Better Criticals, Concentrated Fire & Gun-Fu (Lv 1 / 8 / 16), Robotics Expert R2 bugfix,
    Survival Adrenaline, Companion affinity perks (Danse, Preston, Deacon), and Astoundingly Awesome
    Tales damage issues.
  * NHWR_Core_Perks_DLCFactions.esp — Ace Operator, Pack Alpha, Crusader / Inquisitor of Atom,
    Protector & Destroyer of Acadia, Awareness R2, and Steady Aim (Lv 1 / 8 / 16).
  * NHWR_Core_Perks_Unarmored.esp — Toughness (+20/40/60/80/100 DR & ER unarmored / +10/20/30/40/50
    armored, Lv 1 / 5 / 10 / 15 / 20); Refractor (-5/10/15/20/25% incoming Energy damage, Lv 1 / 5 /
    10 / 15 / 20); Rooted (+25 / +50 DR & ER standing still, Lv 1 / 10).
  * NHWR_Core_Perks_NPCMelee.esp + npc\NHWR\npc_melee_perks.ini — Humans +100% / 50% AP, Synths
    +125% / 50% AP, Super Mutants +150% / 60% AP, general creatures/ferals/robots 50% AP, apex/boss
    creatures & heavy robots 25% AP.
  * NHWR_Core_Perks_NPCBalance.esp — Neutralizes 25 hidden vanilla/DLC NPC damage-scaling perks
    (crMirelurkSpawnDamage50, crDamage075-25, crRangedDmgPerk, Courser damage multipliers while
    keeping range, LegendaryAccuracyPerk 1.5x damage while keeping zero-spread accuracy, Kellogg,
    Nuka-World boss, and radiant Minutemen/Militia multipliers).
13. Optional ESLs (4 ESL-flagged plugins, zero scripts):
  * NHWR_Opt_Chems.esp — Combat chem rebalance: Psycho family melee/limb + DR & ER, Med-X +100 DR &
    ER, Overdrive crit-only, Buffout family STR/END shift, Calmex stealth/crit, Jet Fuel & Agile
    Sludgepak AP regen, and Fury Big Leagues/Unarmed bugfix (requires DLCCoast.esm &
    DLCNukaWorld.esm).
  * NHWR_Opt_GMST_Experience.esp — fXPModBase = 2.0 (2x base XP), fXPModMult = 0.05 (5% per
    Intelligence instead of 3%).
  * NHWR_Opt_Perk_ActionBoy.esp — Action Boy / Action Girl (3 ranks, Lv 1 / 8 / 16): +50/75/100%
    faster AP regeneration and +25/+50 Max AP at Ranks 2-3 (requires DLCCoast.esm).
  * NHWR_Opt_Vehicles.esp — 1,200 HP Cars, 2,000 HP Vans/Trucks, 30% Physical / 25% Energy
    resistance.

Vanilla & DLC Caliber Table
---------------------------
Formula: Ammo = round(1.0 * KE^0.5 * damage_mult) + 15. Ballistic weapons add +6 Pistol / +7 Rifle &
Shotgun base from weapons.ini (Minigun = 0; Gauss Rifle = +35 -> 417 total; Harpoon Gun = +50 -> 338
total; .50 BMG Rifle = 463 total).

| Source   | Caliber                | KE (J) | Ammo Damage |
|----------|------------------------|-------:|------------:|
| Vanilla  | .38 Round              |    340 |          33 |
| Vanilla  | .45 Round              |    500 |          37 |
| Vanilla  | 10mm Round             |    750 |          42 |
| Vanilla  | 5mm Round              |  1,100 |          48 |
| Vanilla  | 5.56mm Round           |  1,740 |          57 |
| DLC (NW) | 7.62mm Round           |  2,120 |          61 |
| Vanilla  | .44 Round (x1.5)       |  1,320 |          69 |
| DLC (FH) | .45-70 Round (x1.15)   |  3,190 |          80 |
| Vanilla  | .308 Round (x1.2)      |  3,590 |          87 |
| Vanilla  | 12 Gauge (x1.5)        |  3,200 |         100 |
| Vanilla  | Railway Spike (x1.3)   |  4,500 |         102 |
| DLC (FH) | Harpoon (x3.15)        |  7,500 |         288 |
| Vanilla  | 2mm EC (Gauss) (x3)    | 15,000 |         382 |
| Vanilla  | .50 Caliber BMG (x3.4) | 16,800 |         456 |
| Vanilla  | Cannonball (x3.5)      | 25,000 |         568 |

Laser, Plasma & Exotic Base Damage
----------------------------------
Energy capacitors and barrels remain vanilla so Overcharged / Sniper / Auto mods scale naturally.

- Standard Laser (Pistol / Base): 60 Energy
- Standard Laser (Rifle): 64 Energy
- Gatling Laser (Fusion Core): 54 Energy
- Alien Blaster: 60 Energy
- Standard Plasma (Pistol / Base): 60 Physical + 60 Energy (120 total)
- Standard Plasma (Rifle): 64 Physical + 64 Energy (128 total)
- Flamer: 17 Energy / tick
- Cryolator: 18 Energy / tick (+ freeze)
- Junk Jet: 50 Physical
- Acid Soaker (Nuka-World): 15 Poison (+ acid DoT)

Creature & Robot Melee Summary
------------------------------
Unarmed creatures/robots scale from dmg_min (WEAP) to dmg_max (+ UnarmedDamage AV) via
creature_melee_attack.ini and npc_creature_unarmed_attack.ini; dedicated boss and robot melee
weapons use fixed values.

- Tiny Pests (Radroach, Rad-Ant, Swarm, Rad-Rat, Bloodworm, Mole Rat, Bloodbug, Stingwing): 10-25
- Small (Dogs/Wolves, Cave Cricket, Brahmin, Radstag, Feral Ghoul, Glowing One): 15-45
- Medium & Heavy (Mutant Hound, Brahmiluff, Mirelurks, Radscorpion, Gulper, Angler, Gorillas, Yao
  Guai): 40-95
- Apex & Bosses: Deathclaw/Gatorclaw/Fog Crawler 105-125, Hermit Crab/Behemoth Unarmed 115-145,
  Mirelurk Queen 145-165, Swan's Anchor 150, Behemoth Hydrant 165
- Humanoid / PA Unarmed: Human 5 (Player) / 13 (NPC), PA Hydraulic 20, Synth 30, Super Mutant 45
- Robots: Pinchers 30, Protectron 40-55, Robobrain 45-55, Buzzsaws 55, Gutsy Saws 65, Assaultron
  Claws 55-70, Assaultron Blades 95, Sentry Bot Bash 95-115, Automatron Arms 45-90

Perk Overhaul Reference
-----------------------
Ranged Proficiency (NHWR_Core_Perks_Ranged.esp — Lv 1 / 5 / 10 / 15 / 20)
- Gunslinger (5 ranks): 10/20/30/40/50% better accuracy, +1/2/3/4/5% VATS hit chance, -1/2/3/4/5%
  VATS AP cost, +20/40/60/80/100% range, 10/20/30/40/50% faster reload speed.
- Rifleman / Commando / Heavy Gunner (5 ranks each): 10/20/30/40/50% better accuracy, +1/2/3/4/5%
  VATS hit chance, -1/2/3/4/5% VATS AP cost, +10/20/30/40/50% range, 10/20/30/40/50% faster reload
  speed.

Melee & Unarmed (NHWR_Core_Perks_Melee.esp — Lv 1 / 5 / 10 / 15 / 20)
- Iron Fist (5 ranks): +100/+125/+150/+175/+200% unarmed damage, 10/20/30/40/50% armor penetration,
  -5/10/15/20/25% VATS AP cost, -10/15/20/25/30% incoming damage while unarmed, 5/10% disarm chance
  at R4-5 (no paralyze).
- Big Leagues (5 ranks): +100/+125/+150/+175/+200% melee damage, 10/20/30/40/50% armor penetration,
  -5/10/15/20/25% VATS AP cost, -5/10/15/20/25% incoming damage while wielding melee, 5/10% disarm
  chance at R4-5 (no sweep attack or goofy launch/fly).

Stealth (NHWR_Core_Perks_Stealth.esp — Lv 1 / 8 / 16)
- Ninja (3 ranks): Ranged sneak 2.15x / 2.3x / 2.5x; melee/unarmed sneak 4x / 6x / 8x (fixes vanilla
  2H melee and unarmed bugs).
- Mister Sandman (3 ranks): Instant sleep kills, 15/25/35% better silenced accuracy, +0/15/30%
  silenced crit damage.

Explosives (NHWR_Core_Perks_Explosives.esp & NHWR_Core_Perks_ExplosiveScaling.esp)
- Demolition Expert (4 ranks, Lv 1 / 6 / 12 / 18): R1 unlocks explosive crafting (no damage boost);
  R2-R4 grant +25/50/75% explosive damage + vanilla throwing arc, +25% blast radius, and 2x VATS
  mine/grenade detonation.
- Global Explosive Scaling (hidden, Player + all NPCs/creatures/robots/turrets via
  npc_explosive_perks.ini): Weakens resistance against explosives across every actor (2.0x incoming
  explosion damage), keeping vanilla and modded grenades, mines, traps, and car blasts deadly
  without editing EXPL records; cancels Explosive legendary bullets back to 1.0x.

General Combat (NHWR_Core_Perks_Combat.esp)
- Bloody Mess (4 ranks, Lv 1 / 6 / 12 / 18): +15/30/45/60% limb crippling damage + vanilla gore and
  R4 chain explosion.
- Black Widow / Lady Killer (3 ranks, Lv 1 / 8 / 16): +5/10/15% VATS hit chance, +10/20/30% crit
  damage vs opposite-sex humanoids, plus vanilla persuasion and intimidation.
- Nerd Rage! (3 ranks, Lv 1 / 8 / 16, below 20% HP): Vanilla slow-time and R3 heal-on-kill,
  +10/20/30 DR and ER, -5/15/25% incoming damage, and -5/15/25% VATS AP cost.
- Better Criticals (3 ranks, Lv 1 / 8 / 16): +15/30/50% critical damage.
- Concentrated Fire (3 ranks, Lv 1 / 8 / 16): +5/10/15% consecutive VATS accuracy on the same body
  part (removes the vanilla +20% R3 damage bonus and fixes the vanilla R2 bug that gave +15% damage
  instead of +15% accuracy).
- Gun-Fu (3 ranks, Lv 1 / 8 / 16): -5/10/15% VATS AP cost and guaranteed Critical Hits starting on
  your 5th / 4th / 3rd VATS target (removes flat 2nd/3rd-target gun damage multipliers).
- Robotics Expert (Rank 2 bugfix): Removes Bethesda's undocumented +40% outgoing damage bug vs
  Robots & Synths while preserving hacking/incite.
- Survival Adrenaline (10 ranks): Converted from +5-50% outgoing damage to -5% incoming damage per
  rank (up to -50% at rank 10, with updated Pip-Boy status labels).
- Companion Affinity Perks: Danse (Know Your Enemy) -20% incoming damage from Feral Ghouls, Super
  Mutants & Synths; Preston (United We Stand) -20% incoming damage + +20 DR/ER against 3+ opponents;
  Deacon (Cloak & Dagger) +40% Stealth Boy duration and 20% harder to detect while sneaking.
- Astoundingly Awesome Tales (7 damage issues): Trimmed from +5% to +1% damage each.

DLC Factions & DLC SPECIAL Perks (NHWR_Core_Perks_DLCFactions.esp)
- Ace Operator (Nuka-World): 10% harder to detect in shadows, 10% better silenced accuracy, -10%
  silenced VATS AP cost.
- Pack Alpha (Nuka-World): -10% incoming damage, +10% melee and unarmed damage.
- Crusader / Inquisitor of Atom (Far Harbor): Up to +10% weapon damage at 900+ Rads.
- Protector of Acadia (Far Harbor): Below 20% HP, +100 DR and ER for 30 seconds (down from +1,000).
- Destroyer of Acadia (Far Harbor): Below 20% HP, attacks ignore 50% of target armor, deal +50% limb
  damage, and you take 25% less incoming damage for 30 seconds (replaces 4x damage).
- Awareness Rank 2 (Nuka-World): +5% VATS hit chance (removes +5% VATS damage).
- Steady Aim (3 ranks, Nuka-World, Lv 1 / 8 / 16): 20/35/50% better hip-fire accuracy (removes +5%
  hip-fire damage on R3).

Unarmored, Rooted & NPC Perks (NHWR_Core_Perks_Unarmored.esp, NHWR_Core_Perks_NPCMelee.esp, NHWR_Core_Perks_NPCBalance.esp)
- Toughness (5 ranks, Lv 1 / 5 / 10 / 15 / 20): +20/40/60/80/100 DR and ER while unarmored, or half
  (+10/20/30/40/50) while wearing armor, armored outfits, Ballistic Weave, or Power Armor. Grants
  both resistances in a single perk because spending 10 perk points just to match medium armor felt
  like too much — 5 points is enough.
- Refractor (5 ranks, Lv 1 / 5 / 10 / 15 / 20): -5/10/15/20/25% incoming Energy damage (applies
  multiplicatively to both Energy weapons and Energy hazards/spells).
- Rooted (Ranks 1-2, Lv 1 / 10; vanilla Rank 3 disarm untouched): +25 / +50 DR and ER while standing
  still (preserving vanilla +25% / +50% melee and unarmed damage, with accurate DR+ER Perk Chart
  descriptions).
- NPC & Creature Melee Perks (npc_melee_perks.ini): Non-player melee fighters receive tailored 1H/2H
  melee damage bonuses and melee/unarmed armor penetration (Humans +100% / 50% AP, Synths +125% /
  50% AP, Super Mutants +150% / 60% AP; general creatures/ferals/robots 50% melee/unarmed AP,
  apex/boss creatures & heavy robots 25% melee/unarmed AP — ranged attacks, player, and disarm
  unaffected).
- NPC Damage Normalization (NHWR_Core_Perks_NPCBalance.esp): Neutralizes 25 hidden vanilla/DLC NPC
  damage-scaling perks (crMirelurkSpawnDamage50, crDamage075/125/15/20/25, crRangedDmgPerk,
  CourserGunslinger/CourserCommando damage multipliers, LegendaryAccuracyPerk 1.5x damage while
  preserving zero-spread aim, crDamageKellogg, Nuka-World boss multipliers, and radiant
  Minutemen/Militia health & damage multipliers) so every enemy tier deals consistent NHWR-balanced
  caliber and creature damage.

Optional Perks (NHWR_Opt_Perk_ActionBoy.esp)
- Action Boy / Action Girl (3 ranks, Lv 1 / 8 / 16, requires DLCCoast.esm): +50/75/100% faster AP
  regeneration plus +25/+50 Max AP at Ranks 2-3.

Optional Chem Rebalance (NHWR_Opt_Chems.esp)
--------------------------------------------
Optional ESL (requires DLCCoast.esm & DLCNukaWorld.esm). Removes flat firearm damage multipliers
from chems, brings defensive chems up to DR + ER parity, aligns AP regen chems with Action Boy, and
fixes vanilla's Fury melee bug. Jet, Ultra Jet, Mentats variants, X-Cell, Skeeto Spit, Resilient
Sludge Cocktail, Mysterious Serum, and Chemist duration scaling remain vanilla.

- Psycho Family (Psycho / Psycho Jet / Psychotats / Psychobuff): Replaces +25% all-weapon damage
  with +25% melee & unarmed damage and +25% limb crippling damage (no gun or explosive boost), plus
  balanced DR & ER (+50 Psycho, +75 Psycho Jet, +35 Psychotats; Psychobuff uses the Buffout tier
  below).
- Med-X: Buffed from +25 DR to +100 DR and +100 ER (keeps +250 Poison Resistance, 5 min).
- Overdrive: Removes the flat +25% damage bonus while keeping its +25% non-V.A.T.S. critical hit
  chance (8 min).
- Buffout Family: Shifts +15 flat HP into +3 STR and +3 END while keeping total HP unchanged —
  Buffout +5 STR / +5 END / +35 flat HP (+60 total); Bufftats, Psychobuff & Buffjet +6 STR / +6 END
  / +50 flat HP (+80 total).
- Calmex & Calmex Silk: Keeps +3 PER / +3 AGI (+3 LCK on Silk) and replaces +2x sneak damage with
  20% harder to detect while sneaking and +25% critical damage (8 min).
- Fury (Bugfix): Keeps +50% melee damage, +25 DR, and -5 PER, while fixing Bethesda's broken
  HasPerk(BigLeagues02) == 0 condition (which disabled Fury once you took Big Leagues R2+) and
  adding Unarmed weapon support.
- Jet Fuel & Agile Sludgepak: Jet Fuel tuned to +25 Max AP and +50% AP regeneration for 5 minutes
  (down from +167% regen); Far Harbor's Agile Sludgepak trimmed to +25/50/75/100% AP regeneration
  across rad tiers (down from +83-333%).

Optional DLC Commonwealth Distribution (leveledList\NHWR\dlc_*.ini)
-------------------------------------------------------------------
Three independent optional RobCo Patcher INIs under leveledList\NHWR\ (zero ESPs, zero Bashed Patch
conflicts; requires iEnableLeveledListPatching=1). Each injects proper DLC leveled sub-lists (with
full attachment and armor-tier templates) into Commonwealth NPCs, vendors, ammo boxes, and loot
while keeping all uniques, quest rewards, Marine Armor, Tesla Rifle, Salvaged Assaultron Head,
Nuka-World novelty guns (Acid Soaker / Thirst Zapper / Paddle Ball), Vim!, and Sludgepaks exclusive
to their DLCs. Legendary lists are left untouched because Far Harbor & Nuka-World already inject
them via vanilla startup quests.

- Automatron (dlc_automatron.ini): Assaultron Blade & Mr. Handy Buzz Blade (mid/high Raiders, Lv 20+
  Gunners, melee loot & vendors) and Light/Medium/Heavy Robot Armor + Robot Helmets (Raider &
  piecemeal slots at Lv 4+ / helmets Lv 11+, LL_Armor_Any, and armor/helmet vendors; Medium/Heavy
  tiers gated internally at Lv 24 / Lv 39).
- Far Harbor (dlc_far_harbor.ini): Lever-Action Rifle (Raider Bosses, Long Guns, Boss chests,
  Vendors), Radium Rifle (Commonwealth Children of Atom at Lv 14+, Raider Auto/Bosses, high-tier
  Gunners, Long Guns, Boss chests, Vendors), Harpoon Gun (Heavy Weapon vendors & Boss chests), Meat
  Hook & Pole Hook (Raiders, loot, melee vendors), .45-70 (Lv 12+) & Harpoon (Lv 15+) ammo (vendors,
  ammo boxes, Raider loot, Scrounger), and Medium/Heavy Trapper Armor + headgear (Raider & piecemeal
  slots at Lv 1+, LL_Armor_Any, armor/helmet vendors; Heavy tier gated internally at Lv 30).
- Nuka-World (dlc_nuka_world.ini): Handmade Rifle (Lv 28+ Raider Veterans, Raider Auto/Bosses,
  high-tier Gunners, Long Guns, Boss chests, Vendors), Western Revolver (Triggermen, Short Guns,
  Boss chests, Vendors), Disciples Blade (mid/high Raiders, loot, melee vendors), 7.62mm ammo (Lv
  18+ vendors, ammo boxes, Raider loot, Scrounger), Disciples/Operators/Pack Raider Armor (Raider &
  piecemeal slots at Lv 6+, LL_Armor_Any, armor/helmet vendors; Heavy tier gated internally at Lv
  60), Rare Nuka-Cola flavors (Dark, Grape, Orange, Quartz, Victory, Wild in Nuka-Cola machines &
  drink vendors), and Calmex Silk (rare chem vendors at Lv 15+).

Build Recommendations
---------------------
1. Armored: Heavy armor or Power Armor + Toughness (+10 to +50 bonus DR/ER on top of ~140-170+
   summed DR/ER, or 3.0x locational protection with DirectHit).
2. Unarmored: Plain clothes (no armor, armored coats, Ballistic Weave, or Power Armor) + Toughness
   (+20 to +100 DR & ER — medium-armor protection with zero armor weight or helmet).
3. Pure V.A.T.S.: Single-shot guns / pistols with Gunslinger or Rifleman, Concentrated Fire, Gun-Fu,
   Better Criticals, and optional Action Boy / Action Girl (NHWR_Opt_Perk_ActionBoy.esp). Use cover
   — V.A.T.S. DR is 25% (vs vanilla 90%).
4. Shared Survivability: Refractor (-5/10/15/20/25% Energy damage), Life Giver (+20/+40/+60 HP),
   Lone Wanderer (+10/+20/+30/+40 HP / +50/+100/+150/+200 carry weight), Rooted (+25 / +50 DR/ER
   standing still), Medic, and vanilla Cannibal.

Credits & Inspiration
---------------------
- Better Locational Damage & RobCo Patcher (Zzyxzz) — Runtime patching framework and ammo/weapon
  patching patterns.
- True Damage (Scrivener07 / DankRafft & community) — Caliber-based weapon damage inspiration.
