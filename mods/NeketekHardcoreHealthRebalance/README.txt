Neketek Hardcore Health Rebalance (RobCo Patcher Edition)
=========================================================
*** POTENTIAL INCOMPATIBILITY — GAME CONFIGURATION MENU (GCM) ***
Using GCM alongside RobCo Patcher's stat recalculation can break Player Endurance health
scaling on reload. Either remove GCM (or disable its "Apply settings on load"), or set
iEnableReCalculateStatsWithSaveLoad=0 in F4SE\Plugins\RobCo_Patcher.ini.
*****************************************************************

Runtime health and resistance normalization for Fallout 4 (Base Game + Automatron + Far Harbor + Nuka-World),
balanced on a vanilla-aligned 1x scale (SCOURGE + True Damage style) for Neketek Hardcore Weapon Rebalance
using Fallout 4's vanilla damage curve (with optional DirectHit locational armor support).

What's Included
---------------
1. F4SE\Plugins\RobCo_Patcher\race\NHHR\races.ini
   - Zeroes innate RACE Health, Damage Resistance (DR), and Energy Resistance (ER) across all vanilla + DLC
     races (including PowerArmorRace and mod-added humanoid races via keywords).
   - Equipped armor and Power Armor stats are unaffected.
   - LibertyPrimeRace and DLC03VRDataRetrieverRace are intentionally untouched for quest safety.

2. F4SE\Plugins\RobCo_Patcher\npc\NHHR\npcs.ini
   - Strips PCLevelMult (sets fixed level 50) and disables AutoCalcStats globally (excluding the Player).
   - Normalizes Health, DR, and ER across all 61 vanilla + DLC humans, ghouls, super mutants, creatures,
     robots, turrets, vertibirds, Synth Coursers (including CompanionX6-88), named bosses (Lorenzo Cabot,
     Shipbreaker, Red Death), and the Player around a 120-160 HP human anchor.
   - Innate DR/ER follows a clean vanilla-curve tier ladder calibrated to summed global armor (0 = soft flesh/unarmored,
     15-20 = tough hides & skin-only HP tanks, 25-40 = light metal/synths/thin chitin, 40-70 = medium carapaces,
     standard robots & huge bosses, 65-115 = heavy military bots & apex predators, 120-160 = Vertibird gunship hull;
     standard robots & turrets stay weak to energy at 0-15 ER, while Assaultrons & Sentry Bots carry 45-65 ER).
   - Automatically catches mod-added humans, ghouls, ferals, super mutants, deathclaws, mirelurks, radscorpions,
     mole rats, and gen-1 synths via RobCo Patcher keyword matching.

3. NHHR_Core_GMST.esp (ESL-flagged, zero NPC edits)
   - Sets 4 Game Settings so leveling up never adds bullet-sponge health:
       * fNPCHealthLevelBonus   = 0.0  (vanilla: 5.0)
       * fAVDHealthStartEndMult = 5.0  (vanilla: 5.0 -> +5 HP per Endurance)
       * fHealthEnduranceMult   = 0.0  (vanilla: 0.5 -> 0 HP per level-up)
       * fHealthEnduranceOffset = 0.0  (vanilla: 2.5 -> 0 HP per level-up)
   - Player Health Formula: 50 + (END * 5) + Perks
       * 1 END  =  55 HP
       * 10 END = 100 HP
       * 10 END + Life Giver Rank 3 (+60) = 160 HP

4. NHHR_Core_Companions.esp (ESL-flagged, core, zero NPC edits)
   - Downscales Dogmeat's vanilla level-scaling health bonus to match NHHR's flat health scale:
       * abDogmeatHealthBonus (00215CD3 — Dogmeat): +5 / +10 / +15 / +20 / +25 HP across levels
         10 / 20 / 30 / 40 / 50 -> 90 HP cap (vanilla: +25..+125 -> 190 HP).
     (Vanilla abCompanionResistAdjust on Codsworth & Nick Valentine is left untouched because its
     +40 DR/ER fits Fallout 4's vanilla damage curve.)

5. NHHR_Opt_Limbs.esp (ESL-flagged, zero NPC edits)
   - Built directly from vanilla Fallout 4 + DLC Body Part Data (BPTD) records (preserving vanilla limb health,
     dismemberment, and gore), modifying only the 50 BPTD records where damage multipliers improve combat:
       * Head / Face / Combat Inhibitors / Mirelurk Queen Spouts = 2.5x (never reduced below vanilla)
       * Mr. Handy Eyes / Radscorpion Stinger                    = 2.0x
       * Body / Torso                                            = 1.0x (buffs armored 0.33x-0.5x torsos up to 1.0x)
       * Arms / Legs / Feet / Claws / Wings / Tails              = 0.75x
       * Vanilla weakpoints already higher or equal (Sentry Bot Fusion Cores 5.0x, Deathclaw Belly 2.0x,
         Mr. Handy Thruster 2.0x, Eyebot Back Panel 3.0x) and armored shells (0.1x-0.25x) are preserved.
       * Unchanged records (Vertibird, EyeBot, Swarm, Liberty Prime, Animatronic Alien) are omitted.
   - Fully compatible with DirectHit and Bastion.

6. NHHR_Core_Perk_LoneWanderer.esp (ESL-flagged, core, zero scripts)
   - Complete remake of Lone Wanderer across all 4 ranks (Fallout4.esm + DLCCoast.esm, level reqs
     1 / 10 / 20 / 30): replaces vanilla incoming DR, flat damage, and R4 AP bonuses with pure
     +10 / +20 / +30 / +40 Max HP and +50 / +100 / +150 / +200 Carry Weight while adventuring
     without a companion (via AbPerkLoneWandererCarryWeight SPEL:00248901).

7. NHHR_Opt_Perk_LifeGiver.esp (ESL-flagged, optional, zero scripts)
   - Keeps vanilla's +20 / +40 / +60 Max HP bonus (aligned to the 160 HP cap) while lowering Rank 3
     out-of-combat health regeneration from 0.5% to 0.1% Max HP/s, preserving vanilla level
     requirements (1 / 8 / 20).

8. NHHR_Opt_Perk_Medic.esp (ESL-flagged, optional, zero scripts)
   - Self-contained Stimpak, RadAway & Medic rebalance (INT 2, level reqs 1 / 6 / 12 / 18):
     lowers unperked Stimpak & RadAway base effects to 20% over 4s (5%/s & 50 Rads/s, preserving limb
     healing and Survival debuffs) and scales Medic cleanly to 50% (2 Stimpaks = full heal) with a 2x
     speed capstone:
       * Base (no perk): 20% HP / 200 Rads over  4s ( 5.00%/s)
       * Rank 1 (Lv  1): 30% HP / 300 Rads over  6s ( 5.00%/s)
       * Rank 2 (Lv  6): 40% HP / 400 Rads over  8s ( 5.00%/s)
       * Rank 3 (Lv 12): 50% HP / 500 Rads over 10s ( 5.00%/s)
       * Rank 4 (Lv 18): 50% HP / 500 Rads over  5s (10.00%/s, twice as fast)
   - Also updates the Medicine Bobblehead (PerkBobbleheadMedicine) from vanilla's hardcoded
     per-rank flat bonuses to a clean +10% (x1.10) Stimpak multiplier at all ranks.

Installation & Notes
--------------------
- Requirements: F4SE, Address Library, RobCo Patcher (iEnableNPCPatching=1 and iEnableRacePatching=1).
- Place NHHR_Core_GMST.esp near the bottom of your plugin load order so nothing
  overwrites the 4 health GMSTs (if using Game Configuration Menu, ensure GCM does not overwrite them).
- Installing mid-save:
  * To refresh the Player's max HP on an existing save, open the console and toggle Endurance:
      player.setav endurance <different_number>
      player.setav endurance <your_original_endurance>
  * Newly spawned NPCs get the new stats immediately; already-loaded NPCs update after cell respawn.
  * To refresh an already-loaded Dogmeat mid-save for NHHR_Core_Companions.esp, select Dogmeat
    in console and toggle level:
      setlevel 1   (unpause briefly)   ->   setlevel 50
- Difficulty Note: Balanced around 1.0x outgoing / 1.0x incoming damage (Normal difficulty, or
  symmetric multipliers configured in Game Configuration Menu). Vanilla Very Hard (0.5x outgoing)
  or unmodified Survival (0.75x / 4.0x) will skew intended lethality.
- Recommended Companion Mods:
  * Neketek Hardcore Weapon Rebalance (v2.0.0) — Kinetic-energy caliber, energy, creature/robot,
    bash, and perk overhaul designed specifically for this 120-160 HP & 2.5x headshot pool.
  * DirectHit (Optional) — Locational armor and destructible Power Armor health negation
    (use NHWR's included 3.0x DirectHit.ini so locational armor matches vanilla summed armor).

Author's Note
-------------
I spent the better part of a week tailoring values, trying different approaches, and ended up with
something between SCOURGE, True Damage, and Better Locational Damage without the issues that bothered
me in them. While I expect some additional tweaks will be made, primarily during my own gameplay, I
don't feel like there will be a lot of them. Still, if you notice that something feels stupidly
balanced, think first if it's logical — for example, Ada with two Gatling Lasers. I mean, she is
ridiculous, but that's the point. In such cases, please consider that you can make it harder by
simply not going the most OP route — in this specific case, by building her as a melee bot or just
not using Gatlings. Or another example: if you think automatic weapons are OP, the short answer is
yes, because they are — then simply use bolt-action rifles. Overall, these mods give you the ability
to challenge yourself, and the challenge will be challenging.

That's all folks — I still take bug reports and balance suggestions, though I'll be updating less
because it seems I found zen.

Credits & Inspiration
---------------------
- Hardcore Health Overhaul (ItsYaBoyBrandyBoy) — Core health, resistance, and player scaling philosophy.
- Better Locational Damage & RobCo Patcher (Zzyxzz) — Runtime patching framework and RobCo NPC/Race patching patterns.
- SCOURGE (GELUXRUM) — Vanilla-scale race/boss categorization and modular health-normalization inspiration.

Locational Damage Modifiers Comparison (Vanilla -> Modified)
------------------------------------------------------------
Only changed values are listed below ("-" means unchanged from vanilla Fallout 4).
Unchanged BPTD records (Vertibird, EyeBot, Swarm, Liberty Prime, Animatronic Alien) are omitted from the plugin.

| Body Part Data        | Head (Vanilla -> Mod) | Body (Vanilla -> Mod) | Limbs (Vanilla -> Mod) | Special Parts (Vanilla -> Mod) |
|-----------------------|-----------------------|-----------------------|------------------------|--------------------------------|
| Alien                 | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| Assaultron            | 0.33x -> 2.5x         | -                     | 1x -> 0.75x            | Combat Inhibitor: 1x -> 2.5x |
| Bloatfly              | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| Bloodbug              | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| Brahmin               | 0.5x -> 2.5x          | -                     | 1x -> 0.75x            | - |
| Cat                   | 1x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| Deathclaw             | 1x -> 2.5x            | 0.33x -> 1x           | 0.5x-1x -> 0.75x       | - |
| DLC03_Angler          | 1.25x -> 2.5x         | -                     | 1x -> 0.75x            | - |
| DLC03_FogCrawler      | 1.25x -> 2.5x         | -                     | 1x -> 0.75x            | - |
| DLC03_Gulper          | 1.5x -> 2.5x          | -                     | 1x -> 0.75x            | - |
| DLC03_HermitCrab      | 1.5x -> 2.5x          | -                     | 0.5x-1x -> 0.75x       | - |
| DLC03_MutatedWolf     | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| DLC03_RadChicken      | 1x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| DLC03_RadRabbit       | 1x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| DLC03_TurretDefender  | -                     | 0.5x -> 1x            | -                      | Combat Inhibitor: 0.1x -> 2.5x |
| DLC03RoboBrain        | 0.8x -> 2.5x          | -                     | 1x -> 0.75x            | Combat Inhibitor: 1x -> 2.5x |
| DLC04_Bloodworm       | 2x -> 2.5x            | -                     | -                      | - |
| DLC04_CaveCricket     | 1x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| DLC04_RadAnt          | 1x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| DLC04_RadRat          | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| Dogmeat               | 1x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| FeralGhoul            | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| FeralGhoulGlowingOne  | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| FEVHound              | 1.25x -> 2.5x         | -                     | 1x -> 0.75x            | - |
| Gorilla               | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| Human                 | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| Mirelurk              | 2x -> 2.5x            | -                     | 0.5x-1x -> 0.75x       | - |
| MirelurkHunter        | 1.5x -> 2.5x          | -                     | 0.33x-1x -> 0.75x      | - |
| MirelurkKing          | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| MirelurkQueen         | 1x -> 2.5x            | 0.5x -> 1x            | 0.5x-1x -> 0.75x       | Spouts: 1x -> 2.5x |
| Molerat               | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| MrHandy               | -                     | -                     | 1x -> 0.75x            | Eyes (L/M/R): 1.25x -> 2x; Combat Inhibitor: 2x -> 2.5x |
| PowerArmor            | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| Protectron            | 0.33x -> 2.5x         | -                     | 1x -> 0.75x            | Combat Inhibitor: 1x -> 2.5x |
| RadRoach              | 1x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| Radscorpion           | 2x -> 2.5x            | -                     | 0.5x-1x -> 0.75x       | Stinger: 1x -> 2x |
| RadStag               | 1.25x-2x -> 2.5x      | -                     | 1x -> 0.75x            | - |
| RaiderDog             | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| RoboBrain             | 0.8x -> 2.5x          | -                     | 1x -> 0.75x            | Combat Inhibitor: 1x -> 2.5x |
| SentryBot             | 0.8x -> 2.5x          | -                     | 1x -> 0.75x            | - |
| Stingwing             | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| SuperMutant           | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| SupermutantBehemoth   | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| Synth (Gen 1)         | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| SynthGen2             | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| TurretBubble          | -                     | 0.5x -> 1x            | -                      | Combat Inhibitor: 0.1x -> 2.5x |
| TurretTripod          | -                     | -                     | 1x -> 0.75x            | Combat Inhibitor: 1x -> 2.5x |
| TurretWorkshop        | -                     | -                     | 1x -> 0.75x            | Combat Inhibitor: 1x -> 2.5x |
| ViciousDog            | 2x -> 2.5x            | -                     | 1x -> 0.75x            | - |
| YaoGuai               | 1.25x -> 2.5x         | -                     | 1x -> 0.75x            | - |
