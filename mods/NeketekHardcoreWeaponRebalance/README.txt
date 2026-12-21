Neketek Hardcore Weapon Rebalance (RobCo Patcher Edition)
=========================================================

In its core concept, the mod is simple: make everyone and everything suffer.

Pure Vanilla + DLC kinetic-energy weapon, creature/robot, shotgun spread, Power Armor durability,
explosive scaling, and perk overhaul for Fallout 4 (Base Game + Automatron + Far Harbor +
Nuka-World). As of v2.0.0, the suite runs on a vanilla-aligned 1x scale (SCOURGE + True Damage
style) paired with Neketek Hardcore Health Rebalance (120-160 HP humans, 2.5x headshots, 1x torso,
0.75x limbs) using Fallout 4's vanilla damage curve with summed global armor (plus optional
DirectHit 3.0x locational armor support).

- Caliber-Driven Ballistics: Firearm damage comes from ammunition kinetic energy with per-caliber
  multipliers for shotguns and heavy rounds, paired with small weapon bases (+6 Pistols, +7
  Rifles/Shotguns, 0 Minigun, +35 Gauss Rifle) so receivers stay meaningful without 2x damage
  swings.
- Hardware-Driven Energy & Plasma: Standard Laser weapons match 5.56mm (50E Pistol / 54E Rifle;
  Gatling Laser 44E), while Plasma deals Laser-tier damage on each split (50P + 50E Pistol / 54P +
  54E Rifle) so split damage stays competitive against armor.
- Mod-Friendly Melee & Explosives: Playable melee weapons and EXPL records stay untouched for broad
  third-party mod compatibility — melee scales via buffed player/NPC perks (+100-200% player,
  +100-150% humanoid NPCs), while NHWR_Core_Perks_ExplosiveScaling.esp weakens explosive resistance
  across every actor (2.0x incoming explosion damage; Explosive legendary guns cancelled back to
  1.0x).
- Tuned Combat Feel: Tight close-quarters shotgun spread (4.5/6.0 deg, 3.4 deg ADS), slot-balanced
  Power Armor durability (Helmet 3.0x, Torso 1.0x, Arms & Legs 2.0x), proficiency-focused ranged
  perks, optional durable vehicles (NHWR_Opt_Vehicles.esp), and optional XP boost
  (NHWR_Opt_GMST_Experience.esp).

Author's Note
-------------
I spent the better part of a week tailoring values, trying different approaches, and ended up with
something between SCOURGE, True Damage, and Better Locational Damage without the issues that
bothered me in them. While I expect some additional tweaks will be made, primarily during my own
gameplay, I don't feel like there will be a lot of them. Still, if you notice that something feels
stupidly balanced, think first if it's logical — for example, Ada with two Gatling Lasers. I mean,
she is ridiculous, but that's the point. In such cases, please consider that you can make it harder
by simply not going the most OP route — in this specific case, by building her as a melee bot or
just not using Gatlings. Or another example: if you think automatic weapons are OP, the short answer
is yes, because they are — then simply use bolt-action rifles. Overall, these mods give you the
ability to challenge yourself, and the challenge will be challenging.

I tried a lot of values and ended up using a more arcadey approach to balancing — less realistic,
but overall more fun. For example, 20mm is doing a ton of damage, because it should feel that way.
Another thing I found is that there's no reason to modify the vanilla damage formula: yes, it's
weird, but it works, and it works well for the values we have in-game. I tried DirectHit, which I
recommend and even include a config for, and I tried writing my own Damage Threshold + DirectHit
abomination, but in the end I'm using standard damage logic with shared armor because I can wear a
hat this way without feeling forced to wear a helmet — less realistic overall, but allows for more
fun. With this mod, the early game is expected to be somewhat brutal, gradually easing up as you
progress to better equipment, while never staying 100% safe for the player. One-shots will happen —
that's intended, to humble your ass. If you feel like the game is too hard, try DirectHit; it makes
things reasonably less difficult.

For a bit of context, this isn't my first modding rodeo — I've just never released anything before.
I also picked this project to test and learn agentic/semantic programming and see how it works for
me as a software engineer with years of experience.

That's all folks — I still take bug reports and balance suggestions, though I'll be updating less
because it seems I found zen.

Source Code & Balance Configs (GitHub): https://github.com/Neketek/FO4HardcoreRebalance

Installation & Requirements
---------------------------
- Hard Requirements (Runtime): Fallout 4 + Automatron (DLCRobot.esm), Far Harbor (DLCCoast.esm),
  Nuka-World (DLCNukaWorld.esm), F4SE, Address Library, and RobCo Patcher (iEnableAmmoPatching=1,
  iEnableWeaponPatching=1, iEnableArmorPatching=1, iEnableNPCPatching=1, iEnableAimModelPatching=1).
  No other mods are hard-required.
- Soft Requirement: Neketek Hardcore Health Rebalance — companion mod that rebalances health &
  resistances around these damage values.
- Plugins: Enable all 10 NHWR_Core_Perks_*.esp ESL plugins (_DLCFactions.esp requires DLCCoast.esm &
  DLCNukaWorld.esm; _NPCBalance.esp requires DLCNukaWorld.esm; all others require Fallout4.esm only)
  plus optional plugins (NHWR_Opt_GMST_Experience.esp, NHWR_Opt_Vehicles.esp) as desired.
- Installing or Updating Mid-Save:
  * Replace the mod folder cleanly when updating from older versions so removed ESPs and INIs
    (NHWR_Core_Explosives.esp, NHWR_Opt_Perk_Rooted.esp, NHWR_Opt_GMST_DamageFormula.esp, melee.ini,
    explosives.ini, receivers.ini) are cleared.
  * RobCo Patcher applies NHWR_ExplosiveDamageScale automatically on new saves and to all NPCs; on
    an existing save, add it to the Player once via console: player.addperk <FE_xx_800> (replace
    <FE_xx> with NHWR_Core_Perks_ExplosiveScaling.esp's ESL load-order index).
- Difficulty Note: Balanced around 1.0x outgoing / 1.0x incoming damage (Normal difficulty, or
  symmetric multipliers configured via a difficulty mod).

Incompatibilities
-----------------
- True Damage (and its Perk Module): Disable completely so caliber scaling and perk overhauls do not
  conflict.
- DirectHit Armor x2/x3/x4 RobCo Submods: If using optional DirectHit with NHWR's included 3.0x
  DirectHit.ini, disable any separate DirectHit Armor multiplier RobCo submod to avoid
  double-scaling.
- Other Perk Overhauls: Mods modifying the same vanilla perks (Gunslinger, Rifleman, Commando, Heavy
  Gunner, Iron Fist, Big Leagues, Ninja, Mister Sandman, Demolition Expert, Bloody Mess, Black
  Widow/Lady Killer, Nerd Rage!, Toughness, Refractor, Rooted, or DLC faction perks) will conflict
  with the corresponding NHWR_Core_Perks_*.esp module.

Recommendations & Companion Mods
--------------------------------
- Neketek Hardcore Health Rebalance — companion mod that rebalances health & resistances around
  these damage values.
- Neketek Hardcore Weapon Rebalance Patches — compatibility patches for third-party mods.
- Armor Formula Options:
  * Default — Vanilla Damage Curve (Summed Armor): Balanced directly for Fallout 4's vanilla damage
    curve (0.15 / 0.365) and summed global armor — no extra F4SE armor plugin required.
  * Optional — DirectHit (3.0x): Currently the best available option for locational armor and
    destructible Power Armor health negation. Load NHWR below DirectHit to use the included
    DirectHit.ini (fArmorMultiplier=3.0, fArmorTypedMultiplier=3.0, iPowerArmorNegation=1) matching
    summed vanilla armor.
  * Future / Unreleased — Neketek Damage Threshold Rebalance (NDTR): An unreleased Damage Threshold
    + locational armor addon that may serve as a future replacement; until then, DirectHit (with the
    included config) is the recommended locational armor option.

================================================================================
TECHNICAL DETAILS
================================================================================

Core Formulas & Mechanics (v2.0.0 — 1x Vanilla Scale)
-----------------------------------------------------
- Firearm Caliber Damage: Ammo = round(1.0 * KE_Joules^0.5 * damage_mult) + damage_offset (defaults:
  damage_mult = 1.0, damage_offset = 5, overridable per caliber for magnum/large-caliber bonuses and
  shotgun pellet-vs-DR multipliers: .44 x1.5, .45-70 x1.15, .308 x1.2, 12ga x1.5, Railway x1.3,
  Harpoon x2, 2mm EC x3, .50 BMG x3.4, Cannonball x3.5).
- Ballistic Weapon Base: Pistols = +6 | Rifles / Assault Rifles / Shotguns = +7 | Minigun = 0 |
  Gauss Rifle = +35.
- Ballistic Receivers (Natural Small-Base Scaling): Vanilla and modded ballistic receivers
  (including caliber conversions) stay unpatched so OMOD MUL+ADD applies subtly to the +6/+7 base
  without 2x damage swings or breaking special launcher barrel conversions.
- Energy Weapons (Hardware-Scaled Capacitors & Barrels): Capacitors and barrels stay vanilla so
  Overcharged / Sniper / Auto mods scale naturally. Standard Laser = 50E (Pistol/Base) / 54E
  (Rifle), Gatling Laser = 44E, Alien Blaster = 50E, Standard Plasma = 50P + 50E (100) Pistol / 54P
  + 54E (108) Rifle.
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

What's Included (Core Vanilla + DLC Only)
-----------------------------------------
1. F4SE\Plugins\RobCo_Patcher\ammo\NHWR\ammo.ini — Kinetic-energy caliber damage for all Vanilla +
   DLC ballistic/physical ammos (with per-caliber damage_mult and +5 default offset).
2. F4SE\Plugins\RobCo_Patcher\weapon\NHWR\weapons.ini — Ballistic weapon base (+6 Pistols, +7
   Rifles/ARs/Shotguns), out-of-range dropoff, shotgun 0.75x ADS tightening, and Vanilla Laser &
   Plasma balance.
3. F4SE\Plugins\RobCo_Patcher\weapon\NHWR\weapons_exotics.ini — Minigun (0 base -> pure 38 from
   5mm), Gauss Rifle (+35 base on 372 2mm EC -> 407), Flamer (17E/tick), Cryolator (18E/tick), Junk
   Jet (50), Acid Soaker (15 Poison).
4. F4SE\Plugins\RobCo_Patcher\weapon\NHWR\weapons_turret_robot_ranged.ini — Normalizes turret,
   Vertibird, Bloatfly, and robot ranged weapons (synced robot/turret laser tiers: 25 / 32 / 38 / 44
   / 50 / 54E; fire-rate-balanced robot flamers: Mr. Handy & Codsworth 3E/tick, Protectron 5E/tick,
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
   armored outfits and DLC armored helmets with ObjectTypeArmor (000F4AE9) so Toughness & Refractor
   halve consistently when wearing them. Plain clothes, Vault Suits, Grognak's Costume, Hazmat Suit,
   hats & glasses remain unarmored.
10. F4SE\Plugins\DirectHit.ini — Optional pre-configured 3.0x DirectHit config
    (fArmorMultiplier=3.0, fArmorTypedMultiplier=3.0, iPowerArmorNegation=1); harmless if DirectHit
    is not installed.
11. Core Perk Overhaul ESLs (10 modular ESL-flagged plugins, zero scripts):
  * NHWR_Core_Perks_Ranged.esp — Gunslinger, Rifleman, Commando, Heavy Gunner (Lv 1 / 5 / 10 / 15 /
    20).
  * NHWR_Core_Perks_Melee.esp — Big Leagues, Iron Fist (Lv 1 / 5 / 10 / 15 / 20).
  * NHWR_Core_Perks_Stealth.esp — Ninja, Mister Sandman (Lv 1 / 8 / 16).
  * NHWR_Core_Perks_Explosives.esp — Demolition Expert (Lv 1 / 6 / 12 / 18).
  * NHWR_Core_Perks_ExplosiveScaling.esp + npc\NHWR\npc_explosive_perks.ini — Weakens explosive
    resistance across Player + all NPCs, creatures, robots & turrets (2.0x incoming explosion
    damage; Explosive legendary bullets cancelled back to 1.0x).
  * NHWR_Core_Perks_Combat.esp — Bloody Mess (Lv 1 / 6 / 12 / 18), Black Widow / Lady Killer & Nerd
    Rage! (Lv 1 / 8 / 16).
  * NHWR_Core_Perks_DLCFactions.esp — Ace Operator, Pack Alpha, Crusader / Inquisitor of Atom.
  * NHWR_Core_Perks_Unarmored.esp — Toughness & Refractor (+20/40/60/80/100 unarmored /
    +10/20/30/40/50 armored, Lv 1 / 5 / 10 / 15 / 20); Rooted (+25 / +50 DR & ER standing still, Lv
    1 / 10).
  * NHWR_Core_Perks_NPCMelee.esp + npc\NHWR\npc_melee_perks.ini — Humans +100% / 30% AP, Synths
    +125% / 40% AP, Super Mutants +150% / 50% AP.
  * NHWR_Core_Perks_NPCBalance.esp — Neutralizes 22 hidden vanilla/DLC NPC damage-scaling perks
    (crMirelurkSpawnDamage50, crDamage075-25, crRangedDmgPerk, Courser damage multipliers while
    keeping range, LegendaryAccuracyPerk 1.5x damage while keeping zero-spread accuracy, Kellogg &
    Nuka-World boss multipliers).
12. Optional ESLs (2 ESL-flagged plugins, zero scripts):
  * NHWR_Opt_GMST_Experience.esp — fXPModBase = 2.0 (2x base XP), fXPModMult = 0.05 (5% per
    Intelligence instead of 3%).
  * NHWR_Opt_Vehicles.esp — 1,200 HP Cars, 2,000 HP Vans/Trucks, 30% Physical / 25% Energy
    resistance.

Vanilla & DLC Caliber Table
---------------------------
Formula: Ammo = round(1.0 * KE^0.5 * damage_mult) + 5. Ballistic weapons add +6 Pistol / +7 Rifle &
Shotgun base from weapons.ini (Minigun = 0; Gauss Rifle = +35 -> 407 total; .50 BMG Rifle = 453
total).

| Source   | Caliber                | KE (J) | Ammo Damage |
|----------|------------------------|-------:|------------:|
| Vanilla  | .38 Round              |    340 |          23 |
| Vanilla  | .45 Round              |    500 |          27 |
| Vanilla  | 10mm Round             |    750 |          32 |
| Vanilla  | 5mm Round              |  1,100 |          38 |
| Vanilla  | 5.56mm Round           |  1,740 |          47 |
| DLC (NW) | 7.62mm Round           |  2,120 |          51 |
| Vanilla  | .44 Round (x1.5)       |  1,320 |          59 |
| DLC (FH) | .45-70 Round (x1.15)   |  3,190 |          70 |
| Vanilla  | .308 Round (x1.2)      |  3,590 |          77 |
| Vanilla  | 12 Gauge (x1.5)        |  3,200 |          90 |
| Vanilla  | Railway Spike (x1.3)   |  4,500 |          92 |
| DLC (FH) | Harpoon (x2)           |  7,500 |         178 |
| Vanilla  | 2mm EC (Gauss) (x3)    | 15,000 |         372 |
| Vanilla  | .50 Caliber BMG (x3.4) | 16,800 |         446 |
| Vanilla  | Cannonball (x3.5)      | 25,000 |         558 |

Laser, Plasma & Exotic Base Damage
----------------------------------
Energy capacitors and barrels remain vanilla so Overcharged / Sniper / Auto mods scale naturally.

- Standard Laser (Pistol / Base): 50 Energy
- Standard Laser (Rifle): 54 Energy
- Gatling Laser (Fusion Core): 44 Energy
- Alien Blaster: 50 Energy
- Standard Plasma (Pistol / Base): 50 Physical + 50 Energy (100 total)
- Standard Plasma (Rifle): 54 Physical + 54 Energy (108 total)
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
- Gunslinger (5 ranks): 10/20/30/40/50% better accuracy, -10/20/30/40/50% VATS AP cost,
  +20/40/60/80/100% range, 10/20/30/40/50% faster reload speed.
- Rifleman / Commando / Heavy Gunner (5 ranks each): 10/20/30/40/50% better accuracy,
  -10/20/30/40/50% VATS AP cost, +10/20/30/40/50% range, 10/20/30/40/50% faster reload speed.

Melee & Unarmed (NHWR_Core_Perks_Melee.esp — Lv 1 / 5 / 10 / 15 / 20)
- Iron Fist (5 ranks): +100/+125/+150/+175/+200% unarmed damage, 10/20/30/40/50% armor penetration,
  -10/20/30/40/50% VATS AP cost, -10/15/20/25/30% incoming damage while unarmed, 5/10% disarm chance
  at R4-5 (no paralyze).
- Big Leagues (5 ranks): +100/+125/+150/+175/+200% melee damage, 10/20/30/40/50% armor penetration,
  -10/20/30/40/50% VATS AP cost, -5/10/15/20/25% incoming damage while wielding melee, 5/10% disarm
  chance at R4-5, sweep attack at R4 (no goofy launch/fly).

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

DLC Factions (NHWR_Core_Perks_DLCFactions.esp)
- Ace Operator (Nuka-World): 10% harder to detect in shadows, 10% better silenced accuracy, -10%
  silenced VATS AP cost.
- Pack Alpha (Nuka-World): -10% incoming damage, +10% melee and unarmed damage.
- Crusader / Inquisitor of Atom (Far Harbor): Up to +10% weapon damage at 900+ Rads.

Unarmored, Rooted & NPC Perks (NHWR_Core_Perks_Unarmored.esp, NHWR_Core_Perks_NPCMelee.esp, NHWR_Core_Perks_NPCBalance.esp)
- Toughness & Refractor (5 ranks, Lv 1 / 5 / 10 / 15 / 20): +20/40/60/80/100 DR/ER while unarmored,
  or half (+10/20/30/40/50) while wearing armor, armored outfits, Ballistic Weave, or Power Armor.
- Rooted (Ranks 1-2, Lv 1 / 10; vanilla Rank 3 disarm untouched): +25 / +50 DR and ER while standing
  still (preserving vanilla +25% / +50% melee and unarmed damage, with accurate DR+ER Perk Chart
  descriptions).
- NPC Melee Perks (npc_melee_perks.ini): Non-player melee fighters receive tailored 1H/2H melee
  damage bonuses and melee/unarmed armor penetration (Humans +100% / 30% AP, Synths +125% / 40% AP,
  Super Mutants +150% / 50% AP — no disarm, no player effect).
- NPC Damage Normalization (NHWR_Core_Perks_NPCBalance.esp): Neutralizes 22 hidden vanilla/DLC NPC
  damage-scaling perks (crMirelurkSpawnDamage50, crDamage075/125/15/20/25, crRangedDmgPerk,
  CourserGunslinger/CourserCommando damage multipliers, LegendaryAccuracyPerk 1.5x damage while
  preserving zero-spread aim, crDamageKellogg, and Nuka-World boss multipliers) so every enemy tier
  deals consistent NHWR-balanced caliber and creature damage.

Defensive Builds
----------------
1. Armored Build: Heavy armor or Power Armor paired with Toughness and Refractor. You get strong
   summed armor protection (up to ~140-170+ total DR/ER on full Heavy Combat / Heavy Metal / Assault
   Marine sets, or localized 3.0x protection / PA health negation with optional DirectHit), plus
   half of Toughness/Refractor (+10 to +50 DR/ER) on top.
2. Unarmored Build: Plain clothing (no armor pieces, armored coats, Ballistic Weave, or Power Armor)
   relying on Toughness and Refractor for their full +20 to +100 DR/ER bonus — matching sturdy
   combat armor without armor weight or wearing a helmet.
3. Shared Survivability Perks: Both builds benefit heavily from Life Giver (+20/+40/+60 HP via
   Health Rebalance), Lone Wanderer (+10/+20/+30/+40 HP and +50/+100/+150/+200 carry weight while
   solo via Health Rebalance), Rooted (+25 / +50 DR/ER standing still), Medic, and vanilla Cannibal.

Credits & Inspiration
---------------------
- Better Locational Damage & RobCo Patcher (Zzyxzz) — Runtime patching framework and ammo/weapon
  patching patterns.
- True Damage (Scrivener07 / DankRafft & community) — Caliber-based weapon damage inspiration.
