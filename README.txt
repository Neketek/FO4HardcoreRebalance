Neketek Hardcore Health Rebalance (RobCo Patcher Edition)
=========================================================
*** POTENTIAL INCOMPATIBILITY — GAME CONFIGURATION MENU (GCM) ***
Using GCM alongside RobCo Patcher's stat recalculation can break Player Endurance health
scaling on reload. Either remove GCM (or disable its "Apply settings on load"), or set
iEnableReCalculateStatsWithSaveLoad=0 in F4SE\Plugins\RobCo_Patcher.ini.
*****************************************************************

Runtime health and resistance normalization for Fallout 4 (Base Game + Automatron + Far Harbor + Nuka-World),
based on Hardcore Health Overhaul v1.5.1 (Nexus #68655).

What's Included
---------------
1. F4SE\Plugins\RobCo_Patcher\race\Neketek Hardcore Health Rebalance\NHHR_Races.ini
   - Zeroes innate RACE Health, Damage Resistance (DR), and Energy Resistance (ER) across all vanilla + DLC
     races (including PowerArmorRace and mod-added humanoid races via keywords).
   - Equipped armor and Power Armor stats are unaffected.
   - LibertyPrimeRace and DLC03VRDataRetrieverRace are intentionally untouched for quest safety.

2. F4SE\Plugins\RobCo_Patcher\npc\Neketek Hardcore Health Rebalance\NHHR_NPCs.ini
   - Strips PCLevelMult (sets fixed level 50) and disables AutoCalcStats globally (excluding the Player).
   - Normalizes Health, DR, and ER across all vanilla + DLC humans, ghouls, super mutants, creatures, robots,
     turrets, vertibirds, Synth Coursers, named bosses (Lorenzo Cabot, Shipbreaker, Red Death), and the Player.
   - Robots, Turrets & Vertibirds use 2x HP with fixed max DR/ER (no weak low-tier resistance scaling) so
     armored metal targets stay tough against ballistic fire while remaining weak to energy weapons.
   - Automatically catches mod-added humans, ghouls, ferals, super mutants, deathclaws, mirelurks, radscorpions,
     mole rats, and gen-1 synths via RobCo Patcher keyword matching.

3. NeketekHardcoreHealthRebalance_Core_GMST.esp (ESL-flagged, zero NPC edits)
   - Sets 4 Game Settings so leveling up never adds bullet-sponge health:
       * fNPCHealthLevelBonus   = 0.0   (vanilla: 5.0)
       * fAVDHealthStartEndMult = 10.0  (vanilla: 5.0 -> +10 HP per Endurance)
       * fHealthEnduranceMult   = 0.0   (vanilla: 0.5 -> 0 HP per level-up)
       * fHealthEnduranceOffset = 0.0   (vanilla: 2.5 -> 0 HP per level-up)
   - Player Health Formula: 190 + (END * 10) + Perks
       * 1 END  = 200 HP
       * 10 END = 290 HP
       * 10 END + Life Giver Rank 3 (+180 with _Opt_Perk_LifeGiver.esp) = 470 HP

4. NeketekHardcoreHealthRebalance_Opt_Limbs.esp (ESL-flagged, zero NPC edits)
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

5. NeketekHardcoreHealthRebalance_Opt_Perk_Cannibal.esp (ESL-flagged, optional, zero scripts)
   - Rebalances PerkCannibalHeal (SPEL:0005B2E0) for our 200-350 HP pool by extending heal duration
     rather than burst magnitude (steady out-of-combat regen, no mid-firefight exploit):
       * Rank 1:  5 HP/s x 10s =  50 HP (vanilla: 25 HP)
       * Rank 2:  5 HP/s x 15s =  75 HP (vanilla: 25 HP)
       * Rank 3: 10 HP/s x 15s = 150 HP (vanilla: 50 HP)

6. NeketekHardcoreHealthRebalance_Opt_Perk_LifeGiver.esp (ESL-flagged, optional, zero scripts)
   - Triples Life Giver's Max HP bonus (AbPerkLifeGiver01..03) from +20/+20/+20 to +60/+60/+60
     (+180 Max HP total; END 3 -> 400 HP, END 10 -> 470 HP), lowers Rank 3 out-of-combat health
     regeneration from 0.5% to 0.1% Max HP/s (~0.4-0.5 HP/s), and preserves vanilla level
     requirements (1 / 8 / 20), with updated in-game Perk Chart descriptions.

7. NeketekHardcoreHealthRebalance_Core_Perk_LoneWanderer.esp (ESL-flagged, core, zero scripts)
   - Complete remake of Lone Wanderer across all 4 ranks (Fallout4.esm + DLCCoast.esm, level reqs
     1 / 10 / 20 / 30): replaces vanilla incoming DR, flat damage, and R4 AP bonuses with pure
     +25 / +50 / +75 / +100 Max HP and +50 / +100 / +150 / +200 Carry Weight while adventuring
     without a companion (via AbPerkLoneWandererCarryWeight SPEL:00248901).

8. NeketekHardcoreHealthRebalance_Opt_Perk_Medic.esp (ESL-flagged, optional, zero scripts)
   - Rebalances Medic (INT 2, reduced level reqs 1 / 12 / 24 / 36) so Stimpaks and RadAway scale
     more moderately over longer durations instead of turning into a 3-second full-heal burst
     (keeping food and Cannibal relevant):
       * Rank 1 (Lv  1): 35% HP / 350 Rads over  6s (5.83%/s)
       * Rank 2 (Lv 12): 45% HP / 450 Rads over  8s (5.63%/s)
       * Rank 3 (Lv 24): 50% HP / 500 Rads over  9s (5.56%/s)
       * Rank 4 (Lv 36): 55% HP / 550 Rads over 10s (5.50%/s)
   - Also updates the Medicine Bobblehead (PerkBobbleheadMedicine) from vanilla's hardcoded
     per-rank flat bonuses to a clean +10% (x1.10) Stimpak multiplier at all ranks.

Installation & Notes
--------------------
- Requirements: F4SE, Address Library, RobCo Patcher (iEnableNPCPatching=1 and iEnableRacePatching=1).
- Place NeketekHardcoreHealthRebalance_Core_GMST.esp near the bottom of your plugin load order so nothing
  overwrites the 4 health GMSTs (if using Game Configuration Menu, ensure GCM does not overwrite them).
- Installing mid-save:
  * To refresh the Player's max HP on an existing save, open the console and toggle Endurance:
      player.setav endurance <different_number>
      player.setav endurance <your_original_endurance>
  * Newly spawned NPCs get the new stats immediately; already-loaded NPCs update after cell respawn.
- Difficulty Note: Balanced around 1.0x outgoing / 1.0x incoming damage (Normal difficulty, or
  symmetric multipliers configured in Game Configuration Menu). Vanilla Very Hard (0.5x outgoing)
  or unmodified Survival (0.75x / 4.0x) will skew intended lethality.
- Recommended Companion Mods:
  * Neketek Hardcore Weapon Rebalance — Kinetic-energy caliber, energy, melee, creature/robot,
    explosive, bash, and perk overhaul designed specifically for this 200-350 HP & 2.5x headshot pool.
  * DirectHit (with ~3x-3.5x armor scaling via DirectHit.ini OR the Armor x3/x4 RobCo submod —
    do not stack both!) — Strongly recommended so localized armor pieces (helmets, chest plates,
    Power Armor) provide meaningful ballistic/energy protection against high-lethality weapons
    while exposed limbs/unarmored targets stay deadly.

Credits & Inspiration
---------------------
- Hardcore Health Overhaul (ItsYaBoyBrandyBoy) — Core health, resistance, and player scaling philosophy & values.
- Better Locational Damage & RobCo Patcher (Zzyxzz) — Runtime patching framework and RobCo NPC/Race patching patterns.
- SCOURGE (GELUXRUM) — Race/boss categorization and modular health-normalization inspiration.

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
