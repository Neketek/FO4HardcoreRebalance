Neketek Hardcore Weapon Rebalance (RobCo Patcher Edition)
=========================================================

Pure Vanilla + DLC kinetic-energy weapon, melee, creature/robot, explosive, shotgun spread,
and perk overhaul for Fallout 4 (Base Game + Automatron + Far Harbor + Nuka-World), designed
to pair with Neketek Hardcore Health Rebalance (200-350 HP humans, 2.5x headshots, 1x torso,
0.75x limbs).

For third-party mod patches (Munitions, Dak's Explosive Pack, DegenerateDak melee & custom
shotgun mods), install the companion mod: Neketek Hardcore Weapons Rebalance Patches.

Core Formulas
-------------
- Firearm Caliber Damage:  Ammo = 26 + round(0.025 * KE_Joules)   [1 dmg per 40 J + 26 floor]
    * Shotgun Shells (12ga): x1.5 ammo multiplier to counteract per-pellet DR mitigation
      against high armor (12ga = 159 ammo).
- Ballistic Weapon Base:   Pistols = +5   |   Rifles / Assault Rifles / Shotguns = +10
- Ballistic Receivers (Natural Small-Base Scaling): Vanilla and modded ballistic receivers
  are left unpatched! Because Fallout 4 applies OMOD MUL+ADD only to Weapon Base Damage
  (never Ammo), the small +5 Pistol / +10 Rifle base naturally gives subtle, realistic
  differences across every vanilla & modded gun with zero per-mod patches:
    * Pistols (Base 5):  Auto -0.8 to -1.3 | Hardened +1.3 | Powerful +2.5 | Advanced +3.8 to +5
    * Rifles  (Base 10): Auto -1.5 to -2.5 | Hardened +2.5 | Powerful +5.0 | Advanced +7.5 to +10
  Caliber-conversion OMODs (Ammo property) remain normalized so caliber swaps don't
  double-dip on top of the new caliber's damage.
- Energy Weapons (Hardware-Scaled Capacitors & Barrels):
    * Energy capacitors and barrels remain unpatched — Overcharged capacitors and Sniper /
      Charging barrels meaningfully boost output while Automatic barrels trade per-shot
      damage for rate of fire. Base values:
    * Standard Laser (MFC / WeaponTypeLaser):  70 Energy (Pistol/Base) / 80 Energy (Rifle)  [~= 5.56mm]
    * Rapid Laser (Fusion Core Gatling Laser): 60 Energy
    * Alien Blaster:                           70 Energy
    * Standard Plasma (Cartridge / Plasma):    58+58 = 116 (Pistol/Base) / 63+63 = 126 (Rifle) [~= .308]
- Playable Melee & Unarmed:  3.0x Base Damage (scales with STR [1 + 0.1*STR], Perks, and 1.5x Power Attacks)
    * Universal QuickkeyMelee 3.0x fallback automatically covers mod-added melee weapons while
      excluding grenades/throwables and robot/creature attacks.
- Shotgun Spread: Vanilla 12 deg Aim Models tightened to 4.5 / 6.0 deg with 0.75x ADS (3.4 deg).
- Power Armor Durability: 3.0x base piece health across all vanilla, DLC, and modded Power Armor
  (ArmorTypePower) so plates withstand kinetic-energy calibers (e.g. T-45: 150 limbs / 600 torso).
- DirectHit 3.0x Dynamic Armor Scaling & Power Armor Negation (F4SE\Plugins\DirectHit.ini):
  Because DirectHit evaluates localized single-piece armor instead of full-body sums, our included
  DirectHit.ini sets fArmorMultiplier=3.0, fArmorTypedMultiplier=3.0, and iPowerArmorNegation=1.
  This scales 100% of vanilla, DLC, and modded armors — including Light/Sturdy/Heavy tiers,
  material upgrades, linings, and Ballistic Weave — universally on impact (Pip-Boy still shows
  familiar 1x numbers while combat applies the 3.0x formula cleanly; easy to edit in DirectHit.ini).
- Revised Armor Damage Formula (NeketekHardcoreWeaponRebalance_Opt_GMST_DamageFormula.esp):
  Steepens Fallout 4's flat vanilla resistance curve (Factor 0.15 / Exp 0.365) to Factor 0.344 /
  Exp 0.65 across all 8 resistance channels (Physical, Energy, Fire, Frost, Poison, Rads, Shock,
  and Limb; 16 GMSTs). Preserves 50% mitigation when DR == Damage (0.344^0.65 = 0.50), reduces
  diminishing returns on heavy armor against small arms, and lets heavy calibers punch cleanly
  through light armor. DirectHit calls the native engine calculation, so it integrates seamlessly.

What's Included (Core Vanilla + DLC Only)
-----------------------------------------
1.  F4SE\Plugins\RobCo_Patcher\ammo\Neketek Hardcore Weapon Rebalance\NHWR_Ammo.ini
    - Kinetic-energy caliber damage for all Vanilla + DLC ballistic/physical ammos (12ga x1.5).
2.  F4SE\Plugins\RobCo_Patcher\weapon\Neketek Hardcore Weapon Rebalance\NHWR_Weapons.ini
    - Ballistic weapon base (+5 Pistols, +10 Rifles/ARs/Shotguns), out-of-range dropoff,
      shotgun 0.75x ADS tightening, and Vanilla Laser & Plasma balance.
3.  F4SE\Plugins\RobCo_Patcher\weapon\Neketek Hardcore Weapon Rebalance\NHWR_Weapons_Exotics.ini
    - Loads after NHWR_Weapons.ini: Minigun (pure 54 from 5mm), Flamer (9 -> 18 Energy/tick),
      Cryolator (20 -> 25 Energy/tick), Junk Jet (40 -> 65), Acid Soaker (5 -> 20 Poison).
4.  F4SE\Plugins\RobCo_Patcher\weapon\Neketek Hardcore Weapon Rebalance\NHWR_Weapons_TurretRobotRanged.ini
    - Loads after NHWR_Weapons.ini: normalizes 117 turret, Vertibird, and robot ranged weapons
      (including Codsworth's flamethrower & Nuka-World CompanionAmmo10mm robot bug fixes).
5.  F4SE\Plugins\RobCo_Patcher\weapon\Neketek Hardcore Weapon Rebalance\NHWR_Bash.ini
    - Unified ranged bash tiers across Ballistic, Laser, Plasma, and Heavy guns (15 / 25 / 35).
6.  F4SE\Plugins\RobCo_Patcher\weapon\Neketek Hardcore Weapon Rebalance\NHWR_Melee.ini
    - Universal QuickkeyMelee 3.0x fallback + explicit 3.0x Vanilla & DLC melee/unarmed weapons.
7.  F4SE\Plugins\RobCo_Patcher\weapon\Neketek Hardcore Weapon Rebalance\NHWR_CreatureRobotMelee.ini
    + F4SE\Plugins\RobCo_Patcher\npc\Neketek Hardcore Weapon Rebalance\NHWR_CreatureMelee_NPCs.ini
    - De-levels and rebalances all 103 Vanilla + DLC creature & robot melee weapons (zeroes
      level-scaled NPC UnarmedDamage [000002DF] across 43 races).
8.  F4SE\Plugins\RobCo_Patcher\explosion\Neketek Hardcore Weapon Rebalance\NHWR_Explosives.ini
    - Buffs Vanilla Missile Launcher warhead (135 -> 250); grenades, mines & Fat Man untouched.
9.  F4SE\Plugins\RobCo_Patcher\aimModel\Neketek Hardcore Weapon Rebalance\NHWR_ShotgunSpread.ini
    - Tightens Vanilla CombatShotgun_AM & DoubleBarrelShotgun_AM from 12/12 deg to 4.5/6.0 deg.
10. F4SE\Plugins\RobCo_Patcher\objectModification\Neketek Hardcore Weapon Rebalance\NHWR_Receivers.ini
    - Normalizes caliber-conversion (Ammo) attackDamage modifiers while leaving vanilla &
      modded ballistic receivers (scaling off +5/+10) and energy capacitors/barrels intact.
11. F4SE\Plugins\RobCo_Patcher\armor\Neketek Hardcore Weapon Rebalance\NHWR_PowerArmorHealth.ini
    - Triples base piece health (3.0x) on all vanilla, DLC & modded Power Armor (ArmorTypePower)
      to compensate for higher kinetic-energy weapon damage (T-45: 150 limbs / 600 torso).
12. F4SE\Plugins\RobCo_Patcher\armor\Neketek Hardcore Weapon Rebalance\NHWR_ArmoredOutfits.ini
    - Tags all 29 playable vanilla + DLC full-body armored outfits (DR >= 15 or ER >= 20, e.g.
      Railroad Coats, Silver Shroud, Minuteman General, Maxson's, Kellogg's, Courser, Mechanist,
      Longfellow, Operators/Pack/Western armored suits) with ObjectTypeArmor (000F4AE9) so the
      unarmored-only Toughness & Refractor perks exclude them consistently with DirectHit's 3.0x
      armor scaling. Plain clothes, Vault Suits, Grognak's Costume, Hazmat Suit, hats & glasses
      remain unarmored.
13. F4SE\Plugins\DirectHit.ini
    - Pre-configured DirectHit config (fArmorMultiplier=3.0, fArmorTypedMultiplier=3.0,
      iPowerArmorNegation=1) — universally scales all vanilla, DLC & modded armor + material
      upgrades on impact and blocks health bleed-through while Power Armor plates are intact.
14. Core Perk Overhaul ESLs (6 modular ESL-flagged plugins, 57 PERK + 1 SPEL, zero scripts):
    - NeketekHardcoreWeaponRebalance_Core_Perks_Ranged.esp (20 PERKs: Gunslinger, Rifleman, Commando, Heavy Gunner)
    - NeketekHardcoreWeaponRebalance_Core_Perks_Melee.esp (10 PERKs: Big Leagues, Iron Fist)
    - NeketekHardcoreWeaponRebalance_Core_Perks_Stealth.esp (6 PERKs: Ninja, Mister Sandman)
    - NeketekHardcoreWeaponRebalance_Core_Perks_Explosives.esp (4 PERKs: Demolition Expert)
    - NeketekHardcoreWeaponRebalance_Core_Perks_Combat.esp (13 PERKs + AbPerkNerdRage SPEL: Bloody Mess, Black Widow/Lady Killer, Nerd Rage!)
    - NeketekHardcoreWeaponRebalance_Core_Perks_DLCFactions.esp (4 PERKs: Ace Operator, Pack Alpha, Crusader/Inquisitor of Atom)
15. NeketekHardcoreWeaponRebalance_Core_Perks_Unarmored.esp (ESL-flagged, 2 SPEL + 10 PERK records, zero scripts)
    - Rebalances Toughness and Refractor (level reqs 1/5/10/15/20) to +16/32/48/64/80 DR/ER while
      unarmored, halved to +8/16/24/32/40 while wearing armor (modular pieces, 29 full-body armored
      outfits, Ballistic Weave, or Power Armor/frame) via WornHasKeyword conditions on AbPerkToughness
      & AbPerkRefractor.
16. NeketekHardcoreWeaponRebalance_Opt_Vehicles.esp (ESL-flagged, 75 MSTT records, zero scripts)
    - Reinforces all 75 destructible vanilla vehicles (48 Cars: 500 -> 1000 HP; 27 Vans, Pickups
      & Trucks: 800-1200 -> 1800 HP) and adds 30% Physical & 25% Energy resistance (DAMC) so
      vehicles serve as viable cover instead of exploding from 1-2 kinetic-energy rifle shots.
17. NeketekHardcoreWeaponRebalance_Opt_GMST_DamageFormula.esp (ESL-flagged, 16 GMST records, zero scripts)
    - Revises all 8 damage-resistance curve GMST pairs (Physical, Energy, Fire, Frost, Poison,
      Rads, Shock, Limb) from vanilla (0.15 / 0.365) to (0.344 / 0.65) for stronger small-arms
      mitigation on heavy armor and cleaner high-caliber punch-through on light armor.
18. NeketekHardcoreWeaponRebalance_Core_Perks_NPCMelee.esp (ESL-flagged, 4 hidden PERK records, zero scripts)
    + F4SE\Plugins\RobCo_Patcher\npc\Neketek Hardcore Weapon Rebalance\NHWR_NPCMeleePerks.ini
    - Grants non-player melee/unarmed damage & armor penetration perks (no disarm, no Player effect):
      Humans/Non-Feral Ghouls (+85% dmg / 20% AP), Feral Ghouls & Glowing Ones (+90% / 15% AP),
      Synths & Coursers (+100% / 25% AP), Super Mutants (+150% / 30% AP).
19. NeketekHardcoreWeaponRebalance_Opt_GMST_Experience.esp (ESL-flagged, optional, 2 GMST records, zero scripts)
    - Overrides fXPModBase = 2.0 (vanilla: 1.0, 2x base XP) and fXPModMult = 0.05 (vanilla: 0.03,
      5% XP bonus per Intelligence point).
20. NeketekHardcoreWeaponRebalance_Opt_Perk_Rooted.esp (ESL-flagged, optional, 2 PERK records, zero scripts)
    - Description-only fix for Rooted Ranks 1 & 2 to accurately mention both Damage and Energy Resistance
      (vanilla AbPerkRooted already grants +25/+50 DR & ER while standing still; zero gameplay changes).

Installation Notes
------------------
- Hard Requirements:
  * Fallout 4 + Automatron (DLCRobot.esm), Far Harbor (DLCCoast.esm), Nuka-World (DLCNukaWorld.esm)
  * F4SE, Address Library, RobCo Patcher
    (iEnableAmmoPatching=1, iEnableWeaponPatching=1, iEnableArmorPatching=1,
     iEnableObjectModificationPatching=1, iEnableNPCPatching=1, iEnableExplosionPatching=1,
     iEnableAimModelPatching=1)
  * Neketek Hardcore Health Rebalance (required — all damage values are calibrated to its
    200-350 HP pool and 2.5x headshot modifiers)
  * DirectHit (required — load this mod BELOW DirectHit so our included DirectHit.ini sets
    fArmorMultiplier=3.0, fArmorTypedMultiplier=3.0 & iPowerArmorNegation=1, and DISABLE any
    separate "DirectHit - Armor x2/x3/x4" submod to prevent double-stacking!)
- Enable all 6 NeketekHardcoreWeaponRebalance_Core_Perks_*.esp plugins (Ranged, Melee, Stealth, Explosives,
  Combat, DLCFactions), NeketekHardcoreWeaponRebalance_Core_Perks_Unarmored.esp,
  NeketekHardcoreWeaponRebalance_Core_Perks_NPCMelee.esp, NeketekHardcoreWeaponRebalance_Opt_Vehicles.esp,
  NeketekHardcoreWeaponRebalance_Opt_GMST_DamageFormula.esp, and (optionally)
  NeketekHardcoreWeaponRebalance_Opt_GMST_Experience.esp in MO2's Plugins tab (all ESL-flagged;
  only _Core_Perks_DLCFactions.esp requires DLCCoast.esm and DLCNukaWorld.esm — all other ESLs require
  Fallout4.esm only; load below other perk/vehicle/GMST mods).
- If you previously used True Damage (including its Perk Module), disable True Damage so its
  scaling/perks do not conflict.
- Difficulty Note: Balanced around 1.0x outgoing / 1.0x incoming damage (Normal difficulty, or
  symmetric multipliers configured in Game Configuration Menu). Vanilla Very Hard (0.5x outgoing)
  or unmodified Survival (0.75x / 4.0x) will skew intended shots-to-kill.
- Recommended Companion Mods:
  * Neketek Hardcore Weapons Rebalance Patches — Patches for Munitions, Dak's Explosive Pack,
    and DegenerateDak melee & custom shotgun mods.

Vanilla & DLC Caliber Table (NHWR_Ammo.ini)
-------------------------------------------
(Ballistic weapons add their +5 Pistol / +10 Rifle & Shotgun base from NHWR_Weapons.ini; Minigun base = 0.)

| Source   | Caliber            | KE (J) | Ammo Damage |
|----------|--------------------|-------:|------------:|
| Vanilla  | .38 Round          |    340 |          34 |
| Vanilla  | .45 Round          |    500 |          38 |
| Vanilla  | 10mm Round         |    750 |          45 |
| Vanilla  | 5mm Round          |  1,100 |          54 |
| Vanilla  | .44 Round          |  1,320 |          59 |
| Vanilla  | 5.56mm Round       |  1,740 |          70 |
| DLC (NW) | 7.62mm Round       |  2,120 |          79 |
| DLC (FH) | .45-70 Round       |  3,190 |         106 |
| Vanilla  | .308 Round         |  3,590 |         116 |
| Vanilla  | Railway Spike      |  4,500 |         138 |
| Vanilla  | 12 Gauge (x1.5)    |  3,200 |         159 |
| DLC (FH) | Harpoon            |  7,500 |         214 |
| Vanilla  | 2mm EC (Gauss)     | 15,000 |         401 |
| Vanilla  | .50 Caliber BMG    | 16,800 |         446 |
| Vanilla  | Cannonball         | 25,000 |         651 |

Vanilla & DLC Melee / Unarmed Table (NHWR_Melee.ini — 3.0x Base)
----------------------------------------------------------------
Values show Base Damage (Vanilla -> Modified) and light hit at STR 5 (1.5x, no perks).

| Source     | Weapon                  | Class       | Base (Vanilla -> Mod) | Hit @ STR 5 |
|------------|-------------------------|-------------|-----------------------|------------:|
| Vanilla    | Ripper                  | 1H Auto     | 4 -> 12               |     18/tick |
| Vanilla    | Switchblade             | 1H Fast     | 8 -> 24               |          36 |
| Vanilla    | Combat Knife            | 1H Fast     | 9 -> 27               |          41 |
| Vanilla    | Walking Cane            | 1H          | 10 -> 30              |          45 |
| Vanilla    | Hancock's Knife (Comp)  | 1H          | 10 -> 30              |          45 |
| Vanilla    | Security Baton          | 1H          | 11 -> 33              |          50 |
| Vanilla    | Lead Pipe               | 1H          | 11 -> 33              |          50 |
| Vanilla    | Rolling Pin             | 1H          | 11 -> 33              |          50 |
| Vanilla    | Tire Iron               | 1H          | 12 -> 36              |          54 |
| Vanilla    | Pipe Wrench             | 1H          | 13 -> 39              |          59 |
| Vanilla    | Shishkebab (Phys+Eng)   | 1H          | 13+13 -> 39+39 (78)   |         117 |
| Vanilla    | Board                   | 1H/2H Anim  | 14 -> 42              |          63 |
| Vanilla    | Machete                 | 1H          | 14 -> 42              |          63 |
| Vanilla    | Chinese Officer Sword   | 1H          | 16 -> 48              |          72 |
| Vanilla    | Revolutionary Sword     | 1H          | 16 -> 48              |          72 |
| Vanilla    | Pool Cue                | 2H          | 13 -> 39              |          59 |
| Vanilla    | Strong's Sledge (Comp)  | 2H          | 15 -> 45              |          68 |
| Vanilla    | Baseball Bat            | 2H          | 16 -> 48              |          72 |
| Vanilla    | Sledgehammer            | 2H          | 23 -> 69              |         104 |
| Vanilla    | Grognak's Axe           | 2H          | 25 -> 75              |         113 |
| Vanilla    | Super Sledge            | 2H          | 40 -> 120             |         180 |
| Vanilla    | Bare Fists (UnarmedHuman)| Unarmed     | 8 -> 16               |          24 |
| Vanilla    | Boxing Glove            | Unarmed     | 9 -> 27               |          41 |
| Vanilla    | Knuckles                | Unarmed     | 10 -> 30              |          45 |
| Vanilla    | Power Fist              | Unarmed     | 20 -> 60              |          90 |
| Vanilla    | Deathclaw Gauntlet      | Unarmed     | 25 -> 75              |         113 |
| Automatron | Mr. Handy Buzz Blade    | 2H Auto     | 5 -> 15               |     23/tick |
| Automatron | Assaultron Blade        | 1H          | 17 -> 51              |          77 |
| Far Harbor | Meat Hook               | Unarmed     | 20 -> 60              |          90 |
| Far Harbor | Pole Hook               | 2H          | 30 -> 90              |         135 |
| Nuka-World | Commie Whacker          | 1H          | 10 -> 30              |          45 |
| Nuka-World | Pack Board              | 1H/2H Anim  | 14 -> 42              |          63 |
| Nuka-World | Pack Baseball Bat       | 2H          | 16 -> 48              |          72 |
| Nuka-World | Disciples Blade         | 1H Fast     | 20 -> 60              |          90 |
| Nuka-World | Pack Sledgehammer       | 2H          | 23 -> 69              |         104 |

Creature & Robot Melee Table (NHWR_CreatureRobotMelee.ini + NHWR_CreatureMelee_NPCs.ini)
----------------------------------------------------------------------------------------
NHWR_CreatureMelee_NPCs.ini zeroes broken level-scaled NPC UnarmedDamage (000002DF = 0) across
43 races so every creature & robot hits deterministically for the exact values below (x ATKD).

| Category        | Source     | Creature / Robot Weapon              | Vanilla (WEAP+AV) | Modified | Heavy/ATKD Range |
|-----------------|------------|--------------------------------------|-------------------|---------:|------------------|
| Tiny Pests      | Vanilla    | Radroach                             | 2-7               |       25 | 3-25             |
| Tiny Pests      | Nuka-World | Rad-Ant                              | 12-77             |       35 | 12-35            |
| Tiny Pests      | Nuka-World | Flying Ant Swarm                     | 100-250 (inflated)|       35 | 35               |
| Tiny Pests      | Nuka-World | Rad-Rat                              | 50-200 (inflated) |       35 | 35               |
| Tiny Pests      | Nuka-World | Bloodworm                            | 5-75              |       45 | 45               |
| Tiny Pests      | Vanilla    | Mole Rat                             | 1-35              |       45 | 45               |
| Tiny Pests      | Vanilla    | Bloodbug                             | 8-60              |       55 | 55               |
| Tiny Pests      | Vanilla    | Stingwing (+ venom)                  | 20-70             |       55 | 55               |
| Small Guys      | Nuka-World | Cave Cricket                         | 60-130 (inflated) |       75 | 75-150 (2.0x)    |
| Small Guys      | Vanilla/FH | Vicious Dog / Mutated Wolf           | 5-80              |       80 | 80               |
| Small Guys      | Vanilla    | Dogmeat / Raider Attack Dog          | 15-35             |       80 | 80-160 (2.0x)    |
| Small Guys      | Vanilla    | Radstag                              | 5-80              |       85 | 43-128 (1.5x)    |
| Small Guys      | Vanilla    | Brahmin                              | 4                 |       85 | 85               |
| Small Guys      | Vanilla    | Feral Ghoul (15% AP perk)            | 20-105            |       85 | 85               |
| Small Guys      | Vanilla    | Glowing One (15% AP perk)            | 55-105            |      125 | 125 (+ rads)     |
| Medium Guys     | Vanilla    | Mutant Hound                         | 35-50             |      145 | 145-218 (1.5x)   |
| Medium Guys     | Nuka-World | Brahmiluff                           | 75                |      150 | 150              |
| Medium Guys     | Vanilla    | Mirelurk                             | 25-150            |      150 | 150              |
| Medium Guys     | Vanilla    | Mirelurk King                        | 35-75             |      160 | 160              |
| Medium Guys     | Vanilla    | Radscorpion (+ venom)                | 30-115            |      160 | 160              |
| Medium Guys     | Far Harbor | Gulper                               | 70-130            |      160 | 160-240 (1.5x)   |
| Medium Guys     | Vanilla    | Mirelurk Hunter                      | 40-135            |      165 | 165              |
| Medium Guys     | Far Harbor | Angler                               | 90-140            |      165 | 165-330 (2.0x)   |
| Medium Guys     | Vanilla/NW | Synth Gorilla / Ghoulrilla           | 50                |      175 | 175-263 (1.5x)   |
| Medium Guys     | Vanilla    | Yao Guai                             | 50-200            |      185 | 185              |
| Big Guys / Boss | Vanilla/NW | Deathclaw / Quantum / Gatorclaw      | 60-175            |      275 | 275-550 (2.0x)   |
| Big Guys / Boss | Far Harbor | Fog Crawler                          | 60-140            |      280 | 280              |
| Big Guys / Boss | Vanilla    | Behemoth Unarmed                     | 50                |      300 | 300-450 (1.5x)   |
| Big Guys / Boss | Far Harbor | Hermit Crab                          | 85-185            |      300 | 300-450 (1.5x)   |
| Big Guys / Boss | Vanilla    | Swan's Anchor Hammer                 | 50                |      340 | 340              |
| Big Guys / Boss | Vanilla    | Behemoth Fire Hydrant Bat            | 125               |      380 | 380-570 (1.5x)   |
| Big Guys / Boss | Vanilla    | Mirelurk Queen                       | 150               |      380 | 228-570 (1.5x)   |
| Humanoid Unarm. | Vanilla    | Human / Ghoul NPC Fists (20% AP)     | 8                 | 16+24=40 | 40               |
| Humanoid Unarm. | Vanilla    | Synth Gen 1/2 Unarmed (25% AP)       | 15                |       90 | 90               |
| Humanoid Unarm. | Vanilla    | Super Mutant Unarmed (30% AP)        | 5                 |      140 | 140              |
| Humanoid Unarm. | Vanilla    | Power Armor Hydraulic Unarmed        | 10                |       55 | 55-110 (2.0x)    |
| Robots (Small)  | Vanilla/AT | Mr. Handy Pinchers / N.I.R.A. Claws  | 5-20              |       85 | 85               |
| Robots (Medium) | Vanilla    | Protectron Unarmed                   | 5                 |      140 | 140              |
| Robots (Medium) | Automatron | Robobrain Unarmed                    | 25                |      150 | 150              |
| Robots (Medium) | Vanilla/AT | Mr. Handy Buzzsaws                   | 20                |      155 | 155              |
| Robots (Medium) | Vanilla    | Mr. Gutsy Military Saws              | 25                |      170 | 170              |
| Robots (Medium) | Vanilla    | Assaultron Unarmed / Claws           | 45-75             |      170 | 85-170           |
| Robots (Big)    | Vanilla/AT | Assaultron Blades                    | 50-75             |      260 | 130-260          |
| Robots (Big)    | Vanilla    | Sentry Bot Bash                      | 25                |      285 | 285              |
| Automatron Arms | Automatron | Protectron Claw / Baton / Vice       | 12 / 13 / 15      |140/145/150| 140-150         |
| Automatron Arms | Automatron | Stun Baton (Energy)                  | 0+18E             |   0+150E | 150 Energy       |
| Automatron Arms | Automatron | Hook / Skull / Saw / Axe             | 22/25/30/31       |160-180   | 160-180          |
| Automatron Arms | Automatron | Assaultron Claw / Hammer / Const.    | 32 / 34 / 36      |180/185/210| 180-210         |
| Automatron Arms | Automatron | Drill / Assaultron Blade             | 38 / 50           | 220 / 260| 220-260          |
| Automatron Arms | Automatron | Shishkebab Arm (Phys + Energy)       | 35+20E            |  115+85E | 200 Total        |
| Automatron Arms | Automatron | Hammer Saw                           | 52                |      250 | 250              |

Explosives, Bash, Exotics, Turrets & Shotgun Spread Summary
-----------------------------------------------------------
- Launcher Explosives (NHWR_Explosives.ini): Vanilla Missile Launcher Warhead 135 -> 250.
- Ranged Weapon Bash (NHWR_Bash.ini): Pistols 15 (23 @ STR 5), Rifles/ARs/Shotguns 25 (38 @ STR 5),
  Heavy Guns 35 (53 @ STR 5) — unified across Ballistic, Laser, Plasma, and Heavy guns.
- Playable Exotics (NHWR_Weapons_Exotics.ini): Minigun 0 base (pure 54/5mm), Flamer 9 -> 18E/tick,
  Cryolator 20 -> 25E/tick, Junk Jet 40 -> 65, Acid Soaker 5 -> 20 Poison.
- Shotgun Spread (NHWR_ShotgunSpread.ini + NHWR_Weapons.ini): CombatShotgun_AM & DoubleBarrelShotgun_AM
  12/12 deg -> 4.5/6.0 deg with 0.75x ADS tightening (3.4 deg aimed).
- Turret & Robot Ranged (NHWR_Weapons_TurretRobotRanged.ini — 117 weapons): Zeroes extra base
  stacking on ballistic turrets/miniguns/nail guns, fixes Nuka-World CompanionAmmo10mm robot bug,
  normalizes robot/turret energy tiers (Eyebot 35E, Protectron 45/60E, Handy 55E, Turrets/Sentry 60E,
  Gutsy 70E, Automatron Sniper 80E, Flamers/Codsworth 18E [Sentry 25E], Cryo 22E).

Perk Overhaul Summary (6 Modular _Core_Perks_*.esp ESLs)
--------------------------------------------------------
- Ranged (_Core_Perks_Ranged.esp — pure proficiency, no limb dmg/stagger/disarm):
  * Gunslinger (5 ranks): -10/20/30/40/50% spread & VATS AP, +20/40/60/80/100% range, 5/10/15/20/25% armor penetration.
  * Rifleman (5 ranks): -10/20/30/40/50% spread & VATS AP, +10/20/30/40/50% range, 5/10/15/20/25% armor penetration.
  * Commando (5 ranks): -10/20/30/40/50% spread & VATS AP, +10/20/30/40/50% range, 0/0/0/5/10% armor penetration.
  * Heavy Gunner (5 ranks): -10/20/30/40/50% spread & VATS AP, +10/20/30/40/50% range, 0/0/0/5/10% armor penetration.
- Melee (_Core_Perks_Melee.esp — no limb dmg):
  * Iron Fist (5 ranks): +25/50/75/100/125% unarmed damage, 10/20/30/40/50% armor penetration, -10/20/30/40/50% VATS AP,
    -10/15/20/25/30% incoming damage while unarmed, 5/10% disarm at R4-5.
  * Big Leagues (5 ranks): +25/50/75/100/125% melee damage, 10/20/30/40/50% armor penetration, -10/20/30/40/50% VATS AP,
    -5/10/15/20/25% incoming damage while wielding melee, 5/10% disarm at R4-5, sweep attack at R4.
- Stealth (_Core_Perks_Stealth.esp — no limb dmg):
  * Mister Sandman (3 ranks): Instant sleep kills, -15/25/35% silenced spread, +0/15/30% silenced crit damage.
  * Ninja (3 ranks): Ranged sneak 2.15x / 2.3x / 2.5x; Melee sneak 4x / 6x / 8x (fixes vanilla 2H melee bug).
- Explosives (_Core_Perks_Explosives.esp):
  * Demolition Expert (4 ranks): R1 crafting unlock (no dmg boost), R2-R4 +25/50/75% explosive damage + vanilla throwing arc,
    +25% blast radius, and VATS mine/grenade double damage.
- General Combat (_Core_Perks_Combat.esp):
  * Bloody Mess (4 ranks): Sole limb-crippling perk (+15/30/45/60% limb damage) + vanilla gore & R4 chain explosion.
  * Black Widow / Lady Killer (3 ranks): +5/10/15% VATS hit chance, +10/20/30% crit damage vs opposite sex,
    plus vanilla dialogue persuasion & intimidation.
  * Nerd Rage! (3 ranks, below 20% HP): Vanilla slow-time & R3 heal-on-kill, +25/50/75 DR & ER (AbPerkNerdRage),
    -5/15/25% incoming damage, and -5/15/25% VATS AP cost.
- DLC Factions (_Core_Perks_DLCFactions.esp):
  * Ace Operator (Nuka-World): +10% shadow stealth, -10% silenced spread, -10% silenced VATS AP.
  * Pack Alpha (Nuka-World): -10% incoming damage, +10% melee & unarmed damage.
  * Crusader / Inquisitor of Atom (Far Harbor): Rad-based weapon damage capped smoothly at +10% max (900+ Rads).

Credits & Inspiration
---------------------
- Better Locational Damage & RobCo Patcher (Zzyxzz) — Runtime patching framework, ammo/weapon
  category architecture, and 10mm baseline inspiration.
- True Damage (Scrivener07 / DankRafft & community) — Caliber-based weapon damage inspiration.
