Neketek Hardcore Weapon Rebalance (RobCo Patcher Edition)
=========================================================
Pure Vanilla + DLC kinetic-energy weapon, melee, creature/robot, explosive, shotgun spread,
and perk overhaul for Fallout 4 (Base Game + Automatron + Far Harbor + Nuka-World), designed
to pair with Neketek Hardcore Health Rebalance (100-250 HP humans, 2.5x headshots, 1x torso,
0.75x limbs).

For third-party mod patches (Munitions, Dak's Explosive Pack, DegenerateDak melee & custom
shotgun mods), install the companion mod: Neketek Hardcore Weapons Rebalance Patches.

Core Formulas
-------------
- Firearm Caliber Damage:  Ammo = 26 + round(0.025 * KE_Joules)   [1 dmg per 40 J + 26 floor]
    * Shotgun Shells (12ga): x1.5 ammo multiplier to counteract per-pellet DR mitigation
      against high armor (12ga = 159 ammo / 169 shotgun).
- Ballistic Weapon Base:   Pistols = +0   |   Rifles / Assault Rifles / Shotguns = +10
    * 10mm Pistol   = 45 dmg;        10mm SMG     = 55 dmg
    * 5.56mm Rifle  = 80 dmg;        .308 Rifle   = 126 dmg
- Receiver & Caliber-Conversion OMODs: Universal attach-point coverage (ap_gun_receiver /
  ap_gun_Bolt / ap_Receiver) zeroes magic damage multipliers so damage comes strictly from
  caliber + weapon class (fire rate, recoil, range, spread, capacity, and AP remain intact).
- Energy Weapons:
    * Standard Laser (MFC / WeaponTypeLaser):  70 Energy (Pistol/Base) / 80 Energy (Rifle)  [~= 5.56mm]
    * Rapid Laser (Fusion Core Gatling Laser): 60 Energy
    * Alien Blaster:                           70 Energy
    * Standard Plasma (Cartridge / Plasma):    58+58 = 116 (Pistol/Base) / 63+63 = 126 (Rifle) [~= .308]
- Playable Melee & Unarmed:  3.0x Base Damage (scales with STR [1 + 0.1*STR], Perks, and 1.5x Power Attacks)
    * Universal QuickkeyMelee 3.0x fallback automatically covers mod-added melee weapons while
      excluding grenades/throwables and robot/creature attacks.
- Shotgun Spread: Vanilla 12 deg Aim Models tightened to 4.5 / 6.0 deg with 0.75x ADS (3.4 deg).

What's Included (Core Vanilla + DLC Only)
-----------------------------------------
1.  F4SE\Plugins\RobCo_Patcher\ammo\Neketek Hardcore Weapon Rebalance\NHWR_Ammo.ini
    - Kinetic-energy caliber damage for all Vanilla + DLC ballistic/physical ammos (12ga x1.5).
2.  F4SE\Plugins\RobCo_Patcher\weapon\Neketek Hardcore Weapon Rebalance\NHWR_Weapons.ini
    - Ballistic weapon base (+0 Pistols, +10 Rifles/ARs/Shotguns), out-of-range dropoff,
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
    - Universal attach-point (ap_gun_receiver / ap_gun_Bolt / ap_Receiver) + caliber-conversion
      and energy-barrel damage normalization.
11. NeketekHardcoreWeaponRebalance_Perks.esp (ESL-flagged, 60 PERK records, zero scripts)
    - Original tactical perk overhaul built directly from vanilla Fallout 4 + DLC PERK records.

Installation Notes
------------------
- Hard Requirements:
  * Fallout 4 + Automatron (DLCRobot.esm), Far Harbor (DLCCoast.esm), Nuka-World (DLCNukaWorld.esm)
  * F4SE, Address Library, RobCo Patcher
    (iEnableAmmoPatching=1, iEnableWeaponPatching=1, iEnableObjectModificationPatching=1,
     iEnableNPCPatching=1, iEnableExplosionPatching=1, iEnableAimModelPatching=1)
  * Neketek Hardcore Health Rebalance (required — all damage values are calibrated to its
    100-250 HP pool and 2.5x headshot modifiers)
- Enable NeketekHardcoreWeaponRebalance_Perks.esp in MO2's Plugins tab (ESL-flagged; requires
  Fallout4.esm, DLCCoast.esm, and DLCNukaWorld.esm; load below other perk-editing mods).
- If you previously used True Damage (including its Perk Module), disable True Damage so its
  scaling/perks do not conflict.
- Difficulty Note: Balanced around 1.0x outgoing / 1.0x incoming damage (Normal difficulty, or
  symmetric multipliers configured in Game Configuration Menu). Vanilla Very Hard (0.5x outgoing)
  or unmodified Survival (0.75x / 4.0x) will skew intended shots-to-kill.
- Recommended Companion Mods:
  * Neketek Hardcore Weapons Rebalance Patches — Patches for Munitions, Dak's Explosive Pack,
    and DegenerateDak melee & custom shotgun mods.
  * DirectHit + DirectHit Armor x3/x4 submod — Strongly recommended so localized armor pieces
    (helmets, chest plates, Power Armor) provide meaningful protection against high-lethality
    calibers and melee while unarmored hits remain fast and deadly.

Vanilla & DLC Caliber Table (NHWR_Ammo.ini)
-------------------------------------------
| Source   | Caliber            | KE (J) | Ammo | Pistol | Rifle / Shotgun |
|----------|--------------------|-------:|-----:|-------:|----------------:|
| Vanilla  | .38 Round          |    340 |   34 |     34 |              44 |
| Vanilla  | .45 Round          |    500 |   38 |     38 |              48 |
| Vanilla  | 10mm Round         |    750 |   45 |     45 |              55 |
| Vanilla  | 5mm Round          |  1,100 |   54 |     54 |        54 / 64* |
| Vanilla  | .44 Round          |  1,320 |   59 |     59 |              69 |
| Vanilla  | 5.56mm Round       |  1,740 |   70 |     70 |              80 |
| DLC (NW) | 7.62mm Round       |  2,120 |   79 |     79 |              89 |
| DLC (FH) | .45-70 Round       |  3,190 |  106 |    106 |             116 |
| Vanilla  | .308 Round         |  3,590 |  116 |    116 |             126 |
| Vanilla  | Railway Spike      |  4,500 |  138 |    138 |             148 |
| Vanilla  | 12 Gauge (x1.5)    |  3,200 |  159 |    159 |             169 |
| DLC (FH) | Harpoon            |  7,500 |  214 |    214 |             224 |
| Vanilla  | 2mm EC (Gauss)     | 15,000 |  401 |    401 |             411 |
| Vanilla  | .50 Caliber BMG    | 16,800 |  446 |    446 |             456 |
| Vanilla  | Cannonball         | 25,000 |  651 |    651 |             661 |
(*Minigun base zeroed in NHWR_Weapons_Exotics.ini -> pure 54 dmg per 5mm round.)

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
| Vanilla    | Bare Fists (+4 Race)    | Unarmed     | 0+4 -> 8+4 (12)       |          18 |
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
| Small Pests     | Vanilla    | Radroach                             | 2-7               |       18 | 2-18             |
| Small Pests     | Nuka-World | Rad-Ant                              | 12-77             |       22 | 7-22             |
| Small Pests     | Nuka-World | Flying Ant Swarm                     | 100-250 (inflated)|       25 | 25               |
| Small Pests     | Nuka-World | Rad-Rat                              | 50-200 (inflated) |       25 | 25               |
| Small Pests     | Nuka-World | Bloodworm                            | 5-75              |       28 | 28               |
| Small Pests     | Vanilla    | Mole Rat                             | 1-35              |       28 | 28               |
| Small Pests     | Vanilla    | Bloodbug                             | 8-60              |       32 | 32               |
| Small Pests     | Vanilla    | Stingwing (+ venom)                  | 20-70             |       35 | 35               |
| Small Pests     | Nuka-World | Cave Cricket                         | 60-130 (inflated) |       38 | 38-76 (2.0x)     |
| Pack / Ghouls   | Vanilla/FH | Vicious Dog / Mutated Wolf           | 5-80              |       40 | 40               |
| Pack / Ghouls   | Vanilla    | Dogmeat / Raider Attack Dog          | 15-35             |       40 | 40-80 (2.0x)     |
| Pack / Ghouls   | Vanilla    | Radstag                              | 5-80              |       45 | 23-68 (1.5x)     |
| Pack / Ghouls   | Vanilla    | Brahmin                              | 4                 |       45 | 45               |
| Pack / Ghouls   | Vanilla    | Feral Ghoul                          | 20-105            |       45 | 45               |
| Pack / Ghouls   | Vanilla    | Mutant Hound                         | 35-50             |       50 | 50-75 (1.5x)     |
| Pack / Ghouls   | Vanilla    | Glowing One (+ rads)                 | 55-105            |       65 | 65               |
| Pack / Ghouls   | Nuka-World | Brahmiluff                           | 75                |       75 | 75               |
| Heavy / Apex    | Vanilla    | Mirelurk                             | 25-150            |       65 | 65               |
| Heavy / Apex    | Vanilla    | Mirelurk King                        | 35-75             |       75 | 75               |
| Heavy / Apex    | Vanilla    | Radscorpion (+ venom)                | 30-115            |       75 | 75               |
| Heavy / Apex    | Far Harbor | Gulper                               | 70-130            |       75 | 75-113 (1.5x)    |
| Heavy / Apex    | Vanilla    | Mirelurk Hunter                      | 40-135            |       80 | 80               |
| Heavy / Apex    | Far Harbor | Angler                               | 90-140            |       80 | 80-160 (2.0x)    |
| Heavy / Apex    | Vanilla/NW | Synth Gorilla / Ghoulrilla           | 50                |       90 | 90-135 (1.5x)    |
| Heavy / Apex    | Vanilla    | Yao Guai                             | 50-200            |      100 | 100              |
| Heavy / Apex    | Vanilla/NW | Deathclaw / Quantum / Gatorclaw      | 60-175            |      120 | 120-240 (2.0x)   |
| Heavy / Apex    | Far Harbor | Fog Crawler                          | 60-140            |      130 | 130              |
| Heavy / Apex    | Vanilla    | Behemoth Unarmed                     | 50                |      130 | 130-195 (1.5x)   |
| Heavy / Apex    | Far Harbor | Hermit Crab                          | 85-185            |      140 | 140-210 (1.5x)   |
| Heavy / Apex    | Vanilla    | Swan's Anchor Hammer                 | 50                |      150 | 150              |
| Heavy / Apex    | Vanilla    | Behemoth Fire Hydrant Bat            | 125               |      180 | 180-270 (1.5x)   |
| Heavy / Apex    | Vanilla    | Mirelurk Queen                       | 150               |      180 | 108-270 (1.5x)   |
| Humanoid Unarm. | Vanilla    | Human / Ghoul Unarmed                | 8                 |       12 | 6-18 (+STR)      |
| Humanoid Unarm. | Vanilla    | Synth Gen 1/2 Melee                  | 15                |       45 | 45-68            |
| Humanoid Unarm. | Vanilla    | Super Mutant Unarmed                 | 5                 |       55 | 55-83 (1.5x)     |
| Humanoid Unarm. | Vanilla    | Power Armor Hydraulic Unarmed        | 10                |       55 | 55-110 (2.0x)    |
| Robots          | Vanilla    | Protectron Unarmed                   | 5                 |       45 | 45               |
| Robots          | Nuka-World | N.I.R.A. Claws                       | 20                |       45 | 45               |
| Robots          | Vanilla/AT | Mr. Handy Pinchers                   | 5-20              |       45 | 45               |
| Robots          | Automatron | Robobrain Unarmed                    | 25                |       55 | 55               |
| Robots          | Vanilla/AT | Mr. Handy Buzzsaws                   | 20                |       60 | 60               |
| Robots          | Vanilla    | Mr. Gutsy Military Saws              | 25                |       75 | 75               |
| Robots          | Vanilla    | Assaultron Unarmed / Claws           | 45-75             |       75 | 38-75            |
| Robots          | Vanilla/AT | Assaultron Blades                    | 50-75             |      105 | 53-105           |
| Robots          | Vanilla    | Sentry Bot Bash                      | 25                |      120 | 120              |
| Automatron Arms | Automatron | Protectron Claw / Baton / Vice       | 12 / 13 / 15      | 45/48/52 | 45-52            |
| Automatron Arms | Automatron | Stun Baton (Energy)                  | 0+18E             |    0+54E | 54 Energy        |
| Automatron Arms | Automatron | Hook / Skull / Saw / Axe             | 22/25/30/31       |65/70/80/82| 65-82           |
| Automatron Arms | Automatron | Assaultron Claw / Hammer / Const.    | 32 / 34 / 36      | 85/88/92 | 85-92            |
| Automatron Arms | Automatron | Drill / Assaultron Blade             | 38 / 50           | 96 / 105 | 96-105           |
| Automatron Arms | Automatron | Shishkebab Arm (Phys + Energy)       | 35+20E            |   65+45E | 110 Total        |
| Automatron Arms | Automatron | Hammer Saw                           | 52                |      115 | 115              |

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

Perk Overhaul Summary (NeketekHardcoreWeaponRebalance_Perks.esp)
----------------------------------------------------------------
- Gunslinger (5 ranks): +20/35/50/70/100% range, -15/25/35/45/55% spread, -10/15/20/20/25% VATS AP,
  +0/15/30/45/60% limb crippling damage, disarm chance at R4-5.
- Commando (5 ranks): -15/25/35/45/55% spread, -10/15/20/20/25% VATS AP, +0/15/30/45/60% limb damage,
  0/0/10/15/25% armor penetration, stagger chance at R4-5.
- Rifleman (5 ranks): 10/20/30/35/45% armor penetration, -10/20/30/35/45% spread, +0/15/30/45/60%
  limb damage, +0/0/15/25/35% range.
- Heavy Gunner (5 ranks): -20/35/45/55/65% spread, 10/20/30/35/45% armor penetration, +0/20/35/50/65%
  limb damage, -0/0/15/20/25% VATS AP, stagger chance at R4-5.
- Iron Fist (5 ranks): +25/50/75/100/125% unarmed damage, 10/20/30/40/50% armor penetration,
  -10/15/20/25/30% incoming damage while unarmed, disarm at R2+, +30/45/60% limb damage at R3-5,
  -20/25% VATS AP at R4-5 (no paralyze).
- Big Leagues (5 ranks): +25/50/75/100/125% melee damage, 10/20/30/40/50% armor penetration,
  -5/10/15/20/25% incoming damage while wielding melee, disarm at R2+, +30/45/60% limb damage at R3-5,
  sweep attack at R4 (no launch/fly).
- Bloody Mess (4 ranks): +15/30/45/60% limb crippling damage + vanilla gore & R4 chain explosion.
- Lone Wanderer (R1-3; R4 vanilla +25 AP): -10/20% incoming damage, +50/100 carry weight,
  R3: -20% sprint AP & -15% VATS AP while solo.
- Black Widow / Lady Killer (3 ranks): +5/10/15% VATS hit chance, +10/20/30% crit damage vs opposite sex,
  plus vanilla dialogue persuasion & intimidation.
- Mister Sandman (3 ranks): Instant sleep kills, -15/25/35% silenced spread, +15/30/45% silenced limb
  damage, +0/15/30% silenced crit damage.
- Ninja (3 ranks): Ranged sneak 2.15x / 2.3x / 2.5x; Melee sneak 4x / 6x / 8x (fixes vanilla 2H melee bug).
- Demolition Expert (4 ranks): +10/20/30/40% explosive damage + vanilla crafting, throwing arc,
  +25% blast radius, and VATS mine/grenade double damage.
- Nerd Rage! (3 ranks): Vanilla slow-time, DR & R3 heal-on-kill; below 20% HP gain -15/25/35% incoming
  damage and -15/25/35% VATS AP cost.
- Ace Operator (Nuka-World): +10% stealth in shadows, -25% silenced spread, -15% silenced VATS AP.
- Pack Alpha (Nuka-World): -15% incoming damage, +25% melee & unarmed damage.
- Crusader / Inquisitor of Atom (Far Harbor): Rad-based weapon damage capped smoothly at +25% max.

Credits & Inspiration
---------------------
- Better Locational Damage & RobCo Patcher (Zzyxzz) — Runtime patching framework, ammo/weapon
  category architecture, and 10mm baseline inspiration.
- True Damage (Scrivener07 / DankRafft & community) — Caliber-based weapon damage inspiration.
