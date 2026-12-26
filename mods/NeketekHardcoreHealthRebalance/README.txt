Neketek Hardcore Health Rebalance (RobCo Patcher Edition)
=========================================================

Runtime health and resistance normalization across Fallout 4 + Automatron, Far Harbor, and
Nuka-World via RobCo Patcher. Removes level-based HP bloat so humans sit at 120-160 HP (player HP
scales strictly with Endurance and perks), with clean innate DR/ER tiers calibrated for Fallout 4's
vanilla damage curve and summed global armor (plus optional DirectHit support).

*** Important — Unleveled Damage Scaling & Difficulty ***
Because NHHR removes level-based HP scaling (120-160 HP humans), weapon damage must also be
unleveled — otherwise high-level vanilla weapons and stacked damage perks will one-shot everything.
*********************************************************

- Recommended: Pair with Neketek Hardcore Weapon Rebalance (or any unleveled damage overhaul like
  True Damage + its perk module) at 1.0x outgoing / 1.0x incoming damage.
- Playing Standalone (Vanilla Weapons & Perks): Set both outgoing and incoming damage to 0.34x-0.35x
  to match v1.4.1's higher HP pool (~355-470 HP) across all races. GCM-free slider mods (not
  personally tested):
  * Simple Damage Tweaks — lightweight MCM damage sliders (supports Survival).
  * SKK Dynamic Damage Manager (+ optional MCM Settings Menu) — Holotape or MCM 0.1x-10x sliders.
  * Create Your Own Difficulty Rebalance — zero-script FOMOD presets.

Author's Note
-------------
Something between SCOURGE, True Damage, and Better Locational Damage without the quirks that
bothered me. If something feels overpowered, check if it's logical — Ada with dual Gatling Lasers or
automatic weapons are OP, and that's the point; if you want a harder run, don't use OP stuff. These
mods give you the tools to challenge yourself.

Not my first modding rodeo, just my first public release — also a testbed for agentic coding
workflows.

Bug reports and balance suggestions are welcome, though updates will slow down now that I've found
zen.

Source Code & Balance Configs (GitHub): https://github.com/Neketek/FO4HardcoreRebalance

Installation & Requirements
---------------------------
- Hard Requirements: Fallout 4 + Automatron, Far Harbor, Nuka-World, F4SE, Address Library, and
  RobCo Patcher (iEnableNPCPatching=1, iEnableRacePatching=1). No other hard requirements.
- Soft Requirement: An unleveled damage overhaul such as Neketek Hardcore Weapon Rebalance (see the
  Important section above if playing standalone).
- Load Order: All plugins are ESL-flagged (zero NPC edits, zero scripts). Load NHHR_Core_GMST.esp
  near the bottom so nothing overrides the 4 health GMSTs.
- Difficulty: Balanced around 1.0x outgoing / 1.0x incoming (Normal or symmetric custom
  multipliers). Vanilla Very Hard or unmodified Survival skew lethality; standalone players see the
  0.34x-0.35x note above.

Incompatibilities
-----------------
*** Potential Incompatibility — Game Configuration Menu (GCM) ***
GCM + RobCo Patcher stat recalculation can break Player Endurance HP scaling on reload. Remove GCM
(or disable its "Apply settings on load" option), or set iEnableReCalculateStatsWithSaveLoad=0 in
F4SE\Plugins\RobCo_Patcher.ini, and ensure GCM does not overwrite NHHR_Core_GMST.esp's 4 health
GMSTs.
*****************************************************************

- Other Health / Race Overhauls: Do not combine with SCOURGE, Hardcore Health Overhaul, or other
  mods patching NPC/Race Health, DR, or ER.

Recommendations & Companion Mods
--------------------------------
- Neketek Hardcore Weapon Rebalance (Strongly Recommended) — companion unleveled weapon & perk
  overhaul calibrated directly to these HP/DR pools.
- Neketek Hardcore Weapon Rebalance Patches — third-party compatibility patches for NHWR.
- DirectHit (Optional) — locational armor and Power Armor health negation (use NHWR's included 3.0x
  DirectHit.ini).

================================================================================
TECHNICAL DETAILS
================================================================================

What's Included
---------------
All plugins are ESL-flagged with zero NPC edits and zero Papyrus scripts. Plugins prefixed with Core
should stay enabled for intended balance; plugins prefixed with Opt can be toggled freely.

1. F4SE\Plugins\RobCo_Patcher\race\NHHR\races.ini
  * Zeroes innate RACE Health, Damage Resistance (DR), and Energy Resistance (ER) across all vanilla
    + DLC races (including PowerArmorRace and mod-added humanoid races via keywords). Equipped armor
    and Power Armor stats are unaffected.
  * Keeps a 75 HP (0 DR / 0 ER) safety floor on SynthGen2RaceValentine (002261A4) to prevent a
    vanilla engine bug from dropping cell-reloaded enemies to 0 HP (see Engine Quirks below).
  * LibertyPrimeRace and DLC03VRDataRetrieverRace are intentionally untouched for quest safety.
2. F4SE\Plugins\RobCo_Patcher\npc\NHHR\npcs.ini
  * Strips PCLevelMult (sets fixed level 50) and disables AutoCalcStats globally (excluding the
    Player).
  * Normalizes Health, DR, and ER across all 62 vanilla + DLC races (humans, ghouls, super mutants,
    creatures, robots, turrets, vertibirds), Synth Coursers (including CompanionX6-88 & Chase),
    named bosses (Lorenzo Cabot, Shipbreaker, Red Death), and the Player around a 120-160 HP human
    anchor.
  * Automatically subtracts 75 HP from Nick Valentine (00002F24) and the few leveled NPCs that keep
    their own stats (such as Vertibirds and workshop turrets) so their total in-game HP stays exact.
  * Innate DR/ER follows a clean vanilla-curve tier ladder calibrated to summed global armor (0 =
    soft flesh/unarmored, 15-20 = tough hides & skin-only HP tanks, 25-40 = light metal/synths/thin
    chitin, 40-75 = medium carapaces, standard robots, fortified turrets & huge bosses, 65-115 =
    heavy military bots & apex predators, 265-350 DR / 190-250 ER = Vertibird heavy gunship hull;
    standard robots stay weak to energy at 0-15 ER, while fortified turrets carry 25-50 ER and
    Assaultrons & Sentry Bots carry 45-65 ER).
  * Automatically catches mod-added humans, ghouls, ferals, super mutants, deathclaws, mirelurks,
    radscorpions, mole rats, and gen-1 synths via RobCo Patcher keyword matching.
3. NHHR_Core_GMST.esp (Core ESL, zero NPC edits)
  * Sets 4 Game Settings so leveling up never adds bullet-sponge health: fNPCHealthLevelBonus = 0.0
    (vanilla 5.0), fAVDHealthStartEndMult = 5.0 (+5 HP/END), fHealthEnduranceMult = 0.0 (vanilla
    0.5), fHealthEnduranceOffset = 0.0 (vanilla 2.5).
  * Player Health Formula: 50 + (END * 5) + Perks -> 55 HP at 1 END, 100 HP at 10 END, 160 HP with
    Life Giver Rank 3.
4. NHHR_Core_Companions.esp (Core ESL, zero NPC edits)
  * Downscales Dogmeat's vanilla level-scaling health bonus (abDogmeatHealthBonus, 00215CD3): +5 /
    +10 / +15 / +20 / +25 HP across levels 10 / 20 / 30 / 40 / 50 -> 90 HP cap (vanilla: +25..+125
    -> 190 HP).
  * Vanilla abCompanionResistAdjust on Codsworth & Nick Valentine is left untouched because its +40
    DR/ER fits Fallout 4's vanilla damage curve.
5. NHHR_Opt_Limbs.esp (Optional ESL, zero NPC edits)
  * Built directly from vanilla Fallout 4 + DLC Body Part Data (BPTD) records (preserving vanilla
    limb health, dismemberment, and gore), modifying only the 52 BPTD records where damage
    multipliers improve combat:
  * Head / Face / Combat Inhibitors / Mirelurk Queen Spouts = 2.5x (never reduced below vanilla);
    Mr. Handy Eyes / Radscorpion Stinger = 2.0x; Body / Torso = 1.0x (buffs armored 0.33x-0.5x
    torsos up to 1.0x); Arms / Legs / Feet / Claws / Wings / Tails = 0.75x.
  * Vanilla weakpoints already higher or equal (Sentry Bot Fusion Cores 5.0x, Deathclaw Belly 2.0x,
    Mr. Handy Thruster 2.0x, Eyebot Back Panel 3.0x) and armored shells (0.1x-0.25x) are preserved;
    unchanged records (Vertibird, EyeBot, Swarm, Liberty Prime, Animatronic Alien) are omitted.
    Fully compatible with DirectHit and Bastion.
6. NHHR_Core_Perk_LoneWanderer.esp (Core ESL, zero scripts) — Complete 4-rank Lone Wanderer remake
   (see Perk Changes).
7. NHHR_Opt_Perk_LifeGiver.esp (Optional ESL, zero scripts) — Keeps vanilla +20 / +40 / +60 Max HP
   with reduced 0.1%/s Rank 3 regen (see Perk Changes).
8. NHHR_Opt_Perk_Medic.esp (Optional ESL, zero scripts) — Self-contained Stimpak, RadAway, Medic &
   Medicine Bobblehead rebalance (see Perk Changes).

Engine Quirks & Cell-Reload Note
--------------------------------
- The Bethesda Bug: When evaluating leveled NPCs, Fallout 4 pre-fills their race from race array[0]
  — which happens to be Nick Valentine's race (SynthGen2RaceValentine, 002261A4) — so leveled
  placeholders temporarily share Nick's race stats. On cell unload/reload (such as leaving and
  re-entering an exterior area), a native Fallout 4 engine bug sometimes reads Health from that
  placeholder instead of the enemy's real template.
- Why 002261A4 Keeps 75 HP: If 002261A4 is zeroed alongside level scaling, affected enemies drop to
  0 HP on cell reload. Keeping a 75 HP floor on 002261A4 in races.ini (and subtracting 75 HP from
  Nick Valentine and the handful of leveled NPCs that keep their own stats in npcs.ini) prevents 0
  HP enemies while keeping all initial spawns and overrides exact.
- If an Enemy Looks Too Weak After Reloading a Cell: Simply reload a save — RobCo Patcher's
  iEnableReCalculateStatsWithSaveLoad=1 immediately recalculates and restores full HP on all nearby
  actors.
- For Patch Authors: Never use Fallout4.esm|002261A4 in filterByRaces= inside an npc/ RobCo INI (it
  matches all leveled NPCs, not just Nick). Target Nick via filterByNpcs=Fallout4.esm|00002F24.

HP, DR & ER Reference
---------------------
Player
- Formula: 50 + (END * 5) + Perks (0 HP per level-up)
- Base Range: 55 HP (1 END) to 100 HP (10 END)
- With Life Giver (Opt ESL): +20 / +40 / +60 HP (up to 160 HP at 10 END)
- With Lone Wanderer (Core ESL): +10 / +20 / +30 / +40 HP while solo

Humanoids & Super Mutants
- Humans & Non-Feral Ghouls: 120-160 HP | 0 DR | 0 ER
- Children (Human & Ghoul): 40-50 HP | 0 DR | 0 ER
- Feral Ghouls: 255-340 HP | 0 DR | 15 ER
- Feral Ghoul Glowing Ones: 470-625 HP | 15 DR | 25-30 ER
- Super Mutants: 300-400 HP | 15-20 DR | 15-20 ER (stacks with worn Super Mutant armor)
- Mutant Hounds (FEV Hounds): 205-275 HP | 15-20 DR | 15-20 ER
- Super Mutant Behemoths: 2640-3520 HP | 15-20 DR | 15-20 ER

Wasteland Animals & Apex Creatures
- Deathclaws: 2040-2720 HP | 65-85 DR | 55-70 ER
- Yao Guai: 1200-1600 HP | 15-20 DR | 15-20 ER
- Radstags: 160-210 HP | 0 DR | 10 ER
- Brahmin: 135-180 HP | 0 DR | 0 ER
- Mole Rats: 75-100 HP | 0 DR | 0 ER
- Raider / Guard Dogs: 85-115 HP | 0 DR | 0 ER
- Vicious Dogs / Mongrels: 110-145 HP | 0 DR | 10 ER
- Dogmeat: 65 HP (+25 HP at Lv 50 via NHHR_Core_Companions.esp = 90 HP) | 0 DR | 0 ER
- Synth Gorillas: 360-480 HP | 30-40 DR | 15 ER
- Cats: 20 HP | 0 DR | 0 ER
- Alien (Zetan): 50 HP | 0 DR | 0 ER

Insects, Arachnids & Mirelurks
- Radroaches: 25-35 HP | 0 DR | 0 ER
- Bloatflies: 40-50 HP | 0 DR | 0 ER
- Bloodbugs: 50-65 HP | 0 DR | 0 ER
- Stingwings: 75-100 HP | 15 DR | 15 ER
- Radscorpions: 410-545 HP | 40-50 DR | 40-50 ER
- Mirelurks (Standard): 290-385 HP | 40-50 DR | 40-50 ER
- Mirelurk Hunters: 350-465 HP | 40-50 DR | 40-50 ER
- Mirelurk Kings: 410-545 HP | 15-20 DR | 15-20 ER
- Mirelurk Queens: 3000-4000 HP | 45-60 DR | 45-60 ER

Synths, Robots, Turrets & Vertibirds
- Synth Gen 1: 210-280 HP | 25-30 DR | 0 ER (stacks with worn Synth armor)
- Synth Gen 2 (incl. Nick & DiMA): 240-320 HP | 30-40 DR | 0 ER (stacks with worn Synth armor)
- Eyebots: 100 HP | 30 DR | 0 ER
- Protectrons: 290-385 HP | 50-65 DR | 15 ER
- Mr. Handys & Mr. Gutsies: 325-435 HP | 50-65 DR | 15 ER
- Assaultrons: 375-500 HP | 65-85 DR | 45-60 ER
- Sentry Bots: 1800-2400 HP | 90-115 DR | 50-65 ER
- Turrets (Tripod / Mounted): 220-290 HP | 60-75 DR | 40-50 ER
- Turrets (Bubble / Ceiling): 100-130 HP | 35-45 DR | 25-30 ER
- Turrets (Workshop): 220-290 HP | 45-60 DR | 30-40 ER
- Vertibirds: 4200-5600 HP | 265-350 DR | 190-250 ER

DLC — Automatron
- Robobrains (Automatron & Far Harbor): 325-435 HP | 50-65 DR | 15 ER
- Create-a-Bot Handys: 280-370 HP | 50-65 DR | 15 ER

DLC — Far Harbor
- Anglers: 520-690 HP | 15 DR | 30-35 ER
- Fog Crawlers: 1200-1600 HP | 75-95 DR | 60-80 ER
- Hermit Crabs: 1720-2290 HP | 50-65 DR | 50-65 ER
- Gulpers (Small / Young): 290-385 HP | 15-20 DR | 15-20 ER
- Gulpers (Adult / Devourer): 600-800 HP | 15-20 DR | 15-20 ER
- Mutated Wolves: 110-145 HP | 0 DR | 10 ER
- Rad Chickens & Rad Rabbits: 15-20 HP | 0 DR | 0 ER

DLC — Nuka-World
- Bloodworms: 50-65 HP | 0 DR | 0 ER
- Cave Crickets: 255-340 HP | 30-35 DR | 30-35 ER
- Flying Ant Swarms: 35 HP | 0 DR | 0 ER
- Rad-Rats: 75-100 HP | 0 DR | 0 ER
- Rad-Ants: 85-115 HP | 15 DR | 15 ER
- Quantum Deathclaw: 2720 HP | 85 DR | 100 ER
- Gatorclaws: 1035-1380 HP | 55-70 DR | 45-60 ER
- Brahmiluffs: 275 HP | 0 DR | 0 ER
- Ghoulrillas: 470-625 HP | 15-20 DR | 15-20 ER
- Animatronic Aliens: 110-145 HP | 25-30 DR | 0 ER

Special NPCs & Bosses
- Synth Coursers: 240-320 HP | 30-40 DR | 25-30 ER (incl. CompanionX6-88 & Chase; stacks with
  Courser Uniform)
- Lorenzo Cabot: 160 HP | 20 DR | 50 ER
- Shipbreaker (Far Harbor): 1825 HP | 105 DR | 85 ER
- The Red Death (Far Harbor): 20 HP | 5 DR | 5 ER

Perk Changes
------------
- Lone Wanderer (NHHR_Core_Perk_LoneWanderer.esp, CHA 3, levels 1 / 10 / 20 / 30): Complete 4-rank
  remake while adventuring without a companion (Dogmeat still counts as solo; requires Fallout4.esm
  + DLCCoast.esm). Core plugin because vanilla Lone Wanderer adds +25% flat weapon/explosive damage
  and -30% incoming damage reduction; replaces them via AbPerkLoneWandererCarryWeight (00248901)
  with:
  * Rank 1 (Lv 1): +10 Max HP, +50 Carry Weight
  * Rank 2 (Lv 10): +20 Max HP, +100 Carry Weight
  * Rank 3 (Lv 20): +30 Max HP, +150 Carry Weight
  * Rank 4 (Lv 30): +40 Max HP, +200 Carry Weight
- Life Giver (NHHR_Opt_Perk_LifeGiver.esp, END 3, levels 1 / 8 / 20): Keeps vanilla's +20 / +40 /
  +60 Max HP bonus (aligned to the 160 HP cap) while lowering Rank 3 out-of-combat health
  regeneration from 0.5% to 0.1% Max HP/s so it slowly tops off chip damage without trivializing
  healing items.
- Medic (NHHR_Opt_Perk_Medic.esp, INT 2, levels 1 / 6 / 12 / 18): Rebalances base Stimpak and
  RadAway healing/rad-removal effects (20% HP / 200 Rads over 4s, preserving limb healing and
  Survival debuffs) alongside Medic so healing caps at 50% (2 Stimpaks = full heal) with a 2x speed
  capstone without invalidating food or Cannibal. Also converts the Medicine Bobblehead
  (PerkBobbleheadMedicine) from vanilla's hardcoded per-rank bonuses to a clean +10% (x1.10) Stimpak
  multiplier at all ranks:
  * Base (no perk): 20% HP / 200 Rads over 4s (5.00%/s)
  * Rank 1 (Lv 1): 30% HP / 300 Rads over 6s (5.00%/s)
  * Rank 2 (Lv 6): 40% HP / 400 Rads over 8s (5.00%/s)
  * Rank 3 (Lv 12): 50% HP / 500 Rads over 10s (5.00%/s)
  * Rank 4 (Lv 18): 50% HP / 500 Rads over 5s (10.00%/s, twice as fast)

Locational Damage Modifiers Comparison (Vanilla -> Modified)
------------------------------------------------------------
Only changed values are listed below. Unchanged BPTD records (Vertibird, EyeBot, Swarm, Liberty
Prime, Animatronic Alien) are omitted from the plugin.

| Body Part Data       | Head (Vanilla -> Mod) | Body (Vanilla -> Mod) | Limbs (Vanilla -> Mod) | Special Parts (Vanilla -> Mod)                          |
|----------------------|-----------------------|-----------------------|------------------------|---------------------------------------------------------|
| Alien                | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| Assaultron           | 0.33x -> 2.5x         | -                     | 1x -> 0.75x            | Combat Inhibitor: 1x -> 2.5x                            |
| Bloatfly             | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| Bloodbug             | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| Brahmin              | 0.5x -> 2.5x          | -                     | 1x -> 0.75x            | -                                                       |
| Cat                  | 1x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| Deathclaw            | 1x -> 2.5x            | 0.33x -> 1x           | 0.5x-1x -> 0.75x       | -                                                       |
| DLC01_TurretBubble   | -                     | 0.5x -> 1x            | -                      | -                                                       |
| DLC03_Angler         | 1.25x -> 2.5x         | -                     | 1x -> 0.75x            | -                                                       |
| DLC03_FogCrawler     | 1.25x -> 2.5x         | -                     | 1x -> 0.75x            | -                                                       |
| DLC03_Gulper         | 1.5x -> 2.5x          | -                     | 1x -> 0.75x            | -                                                       |
| DLC03_HermitCrab     | 1.5x -> 2.5x          | -                     | 0.5x-1x -> 0.75x       | -                                                       |
| DLC03_MutatedWolf    | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| DLC03_RadChicken     | 1x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| DLC03_RadRabbit      | 1x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| DLC03_TurretDefender | -                     | 0.5x -> 1x            | -                      | Combat Inhibitor: 0.1x -> 2.5x                          |
| DLC03RoboBrain       | 0.8x -> 2.5x          | -                     | 1x -> 0.75x            | Combat Inhibitor: 1x -> 2.5x                            |
| DLC04_Bloodworm      | 2x -> 2.5x            | -                     | -                      | -                                                       |
| DLC04_CaveCricket    | 1x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| DLC04_RadAnt         | 1x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| DLC04_RadRat         | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| Dogmeat              | 1x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| FeralGhoul           | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| FeralGhoulGlowingOne | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| FEVHound             | 1.25x -> 2.5x         | -                     | 1x -> 0.75x            | -                                                       |
| Gorilla              | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| Human                | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| Mirelurk             | 2x -> 2.5x            | -                     | 0.5x-1x -> 0.75x       | -                                                       |
| MirelurkHunter       | 1.5x -> 2.5x          | -                     | 0.33x-1x -> 0.75x      | -                                                       |
| MirelurkKing         | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| MirelurkQueen        | 1x -> 2.5x            | 0.5x -> 1x            | 0.5x-1x -> 0.75x       | Spouts: 1x -> 2.5x                                      |
| Molerat              | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| MrHandy              | -                     | -                     | 1x -> 0.75x            | Eyes (L/M/R): 1.25x -> 2x; Combat Inhibitor: 2x -> 2.5x |
| MrHandyCreateABot    | 1x -> 2.5x            | -                     | 1x -> 0.75x            | Eyes (L/M/R): 1.25x -> 2x; Combat Inhibitor: 2x -> 2.5x |
| PowerArmor           | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| Protectron           | 0.33x -> 2.5x         | -                     | 1x -> 0.75x            | Combat Inhibitor: 1x -> 2.5x                            |
| RadRoach             | 1x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| Radscorpion          | 2x -> 2.5x            | -                     | 0.5x-1x -> 0.75x       | Stinger: 1x -> 2x                                       |
| RadStag              | 1.25x-2x -> 2.5x      | -                     | 1x -> 0.75x            | -                                                       |
| RaiderDog            | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| RoboBrain            | 0.8x -> 2.5x          | -                     | 1x -> 0.75x            | Combat Inhibitor: 1x -> 2.5x                            |
| SentryBot            | 0.8x -> 2.5x          | -                     | 1x -> 0.75x            | -                                                       |
| Stingwing            | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| SuperMutant          | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| SupermutantBehemoth  | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| Synth (Gen 1)        | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| SynthGen2            | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| TurretBubble         | -                     | 0.5x -> 1x            | -                      | Combat Inhibitor: 0.1x -> 2.5x                          |
| TurretTripod         | -                     | -                     | 1x -> 0.75x            | Combat Inhibitor: 1x -> 2.5x                            |
| TurretWorkshop       | -                     | -                     | 1x -> 0.75x            | Combat Inhibitor: 1x -> 2.5x                            |
| ViciousDog           | 2x -> 2.5x            | -                     | 1x -> 0.75x            | -                                                       |
| YaoGuai              | 1.25x -> 2.5x         | -                     | 1x -> 0.75x            | -                                                       |

Credits & Inspiration
---------------------
- Hardcore Health Overhaul (ItsYaBoyBrandyBoy) — Core health, resistance, and player scaling
  philosophy.
- Better Locational Damage & RobCo Patcher (Zzyxzz) — Runtime patching framework and RobCo NPC/Race
  patching patterns.
- SCOURGE (GELUXRUM) — Vanilla-scale race/boss categorization and modular health-normalization
  inspiration.
