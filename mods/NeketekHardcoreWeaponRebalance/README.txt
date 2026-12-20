Neketek Hardcore Weapon Rebalance (RobCo Patcher Edition)
=========================================================

Pure Vanilla + DLC kinetic-energy weapon, creature/robot, shotgun spread, Power Armor durability,
and perk overhaul for Fallout 4 (Base Game + Automatron + Far Harbor + Nuka-World), balanced on a
vanilla-aligned 1x scale (SCOURGE + True Damage style) for Neketek Hardcore Health Rebalance
(120-160 HP humans, 2.5x headshots, 1x torso, 0.75x limbs) using Fallout 4's vanilla damage curve
(with optional DirectHit locational armor support).

For third-party mod patches (Munitions & DegenerateDak custom shotguns/armored outfits), install
the companion mod: Neketek Hardcore Weapon Rebalance Patches.

Core Formulas (v2.0.0 — 1x Vanilla Scale)
-----------------------------------------
- Firearm Caliber Damage:  Ammo = round(1.0 * KE_Joules^0.5 * damage_mult) + damage_offset
    * Defaults: damage_mult = 1.0, damage_offset = 5 (overridable per caliber for large-caliber
      bonuses and shotgun pellet-vs-DR multipliers: e.g. .308 x1.2, 12ga x1.5, Harpoon x2.0,
      2mm EC x3.0, .50 BMG x3.4, Cannonball x3.5).
- Ballistic Weapon Base:   Pistols = +6   |   Rifles / Assault Rifles / Shotguns = +7   |   Minigun = 0   |   Gauss = +35
- Ballistic Receivers (Natural Small-Base Scaling): Vanilla and modded ballistic receivers are left
  unpatched so OMOD MUL+ADD applies subtly to the +6/+7 base without 2x damage jumps.
  Caliber-conversion OMODs (Ammo property) are zeroed so caliber swaps never double-dip.
- Energy Weapons (Hardware-Scaled Capacitors & Barrels):
    * Energy capacitors and barrels remain vanilla so Overcharged / Sniper / Auto mods scale naturally.
    * Standard Laser (MFC / WeaponTypeLaser):  50 Energy (Pistol/Base) / 54 Energy (Rifle)  [~= 5.56mm]
    * Rapid Laser (Fusion Core Gatling Laser): 44 Energy
    * Alien Blaster:                           50 Energy
    * Standard Plasma (Cartridge / Plasma):    50P + 50E = 100 (Pistol/Base) / 54P + 54E = 108 (Rifle)
      (each split matches the corresponding Laser tier so split Physical + Energy damage stays
      competitive against armor)
- Playable Melee & Explosives:
    * Playable Melee: Left at vanilla base values (scaled via Big Leagues / Iron Fist +100..200%
      and NPC melee perks +100..150%) for broad compatibility with third-party melee weapon mods.
    * Explosives: Vanilla EXPL records stay untouched (broad compatibility with third-party explosive
      mods). Instead, NHWR_Core_Perks_ExplosiveScaling.esp + npc_explosive_perks.ini weakens
      resistance against explosives across every actor (Player, NPCs, creatures, robots, turrets &
      Vertibirds) via a 2.0x incoming explosion damage perk — making grenades, mines, traps, car
      blasts, and modded explosives significantly deadlier (effective Frag -> 300, stacking with
      Demolition Expert up to 3.5x -> 525; Explosive legendary guns are cancelled back to 1.0x, and
      anti-explosive armor mods like Padded/Dense/Explosive Shielding still mitigate multiplicatively).
- Destructible Vehicles (Optional ESL):
    * NHWR_Opt_Vehicles.esp raises destructible vehicle durability (1,200 HP Cars, 2,000 HP
      Vans/Trucks, 30% Physical / 25% Energy resistance) so cars provide viable cover under
      v2.0.0 ballistic/energy weapon damage without exploding from a few stray hits.
- Shotgun Spread: Vanilla 12 deg Aim Models tightened to 4.5 / 6.0 deg with 0.75x ADS (3.4 deg).
- Power Armor Durability: Slot-specific piece health across vanilla, DLC, and modded Power Armor
  (ArmorTypePower): Helmet 3.0x, Torso 1.0x, Arms 2.0x, Legs 2.0x (brings T-45/T-51/T-60/X-01
  helmets to 0.75x Torso HP and limbs to 0.50x Torso HP, ~0.67x effective durability with 0.75x
  limb damage).
- Armor Damage Mechanics:
    * Base (Default): Balanced for Fallout 4's vanilla damage curve (0.15 / 0.365) with summed
      global armor — no extra F4SE armor plugin required.
    * Optional — DirectHit (3.0x): Currently the best available option for locational armor and
      destructible Power Armor health negation. DirectHit is optional, and NHWR ships a
      pre-configured DirectHit.ini (fArmorMultiplier=3.0, fArmorTypedMultiplier=3.0,
      iPowerArmorNegation=1) matching summed vanilla armor.
    * Future / Unreleased — Neketek Damage Threshold Rebalance (NDTR): An unreleased Damage
      Threshold + locational armor addon that may serve as a future replacement; until then,
      DirectHit (with the included config) is the recommended locational armor option.

What's Included (Core Vanilla + DLC Only)
-----------------------------------------
1.  F4SE\Plugins\RobCo_Patcher\ammo\NHWR\ammo.ini
    - Kinetic-energy caliber damage for all Vanilla + DLC ballistic/physical ammos (with per-caliber
      damage_mult and +5 default offset).
2.  F4SE\Plugins\RobCo_Patcher\weapon\NHWR\weapons.ini
    - Ballistic weapon base (+6 Pistols, +7 Rifles/ARs/Shotguns), out-of-range dropoff,
      shotgun 0.75x ADS tightening, and Vanilla Laser & Plasma balance.
3.  F4SE\Plugins\RobCo_Patcher\weapon\NHWR\weapons_exotics.ini
    - Minigun (0 base -> pure 38 from 5mm), Gauss Rifle (+35 base on 372 2mm EC -> 407),
      Flamer (17 Energy/tick), Cryolator (18 Energy/tick), Junk Jet (50), Acid Soaker (15 Poison).
4.  F4SE\Plugins\RobCo_Patcher\weapon\NHWR\weapons_turret_robot_ranged.ini
    - Normalizes turret, Vertibird, and robot ranged weapons (including fire-rate-balanced robot flamers:
      Mr. Handy & Codsworth 3 E/tick, Protectron 5 E/tick, Sentry Bot heavy burst flamer 35 E; plus
      Nuka-World CompanionAmmo10mm robot bug fixes).
5.  F4SE\Plugins\RobCo_Patcher\weapon\NHWR\bash.ini
    - Unified ranged bash tiers across Ballistic, Laser, Plasma, and Heavy guns (5 / 8 / 12).
6.  F4SE\Plugins\RobCo_Patcher\weapon\NHWR\creature_melee_attack.ini
    + F4SE\Plugins\RobCo_Patcher\npc\NHWR\npc_creature_unarmed_attack.ini
    - Rebalances all Vanilla + DLC creature & robot melee weapons and scales level-based NPC
      UnarmedDamage (000002DF) cleanly around 160 HP and endgame armor.
7.  F4SE\Plugins\RobCo_Patcher\aimModel\NHWR\shotgun_spread.ini
    - Tightens Vanilla CombatShotgun_AM & DoubleBarrelShotgun_AM from 12/12 deg to 4.5/6.0 deg.
8.  F4SE\Plugins\RobCo_Patcher\objectModification\NHWR\receivers.ini
    - Zeroes attackDamage on caliber-conversion (Ammo) OMODs while leaving vanilla & modded
      ballistic receivers and energy capacitors/barrels intact.
9.  F4SE\Plugins\RobCo_Patcher\armor\NHWR\power_armor_health.ini
    - Slot-specific base piece health multipliers on all vanilla, DLC & modded Power Armor
      (Helmet 3.0x, Torso 1.0x, Arms 2.0x, Legs 2.0x).
10. F4SE\Plugins\RobCo_Patcher\armor\NHWR\armored_outfits.ini
    - Tags 29 playable vanilla + DLC full-body armored outfits with ObjectTypeArmor (000F4AE9) so
      Toughness & Refractor halve consistently when wearing them. Plain clothes, Vault Suits,
      Grognak's Costume, Hazmat Suit, hats & glasses remain unarmored.
11. F4SE\Plugins\DirectHit.ini
    - Optional pre-configured 3.0x DirectHit config (fArmorMultiplier=3.0, fArmorTypedMultiplier=3.0,
      iPowerArmorNegation=1) if running DirectHit for locational armor (harmless if DirectHit is not
      installed).
12. Core Perk Overhaul ESLs (9 modular ESL-flagged plugins, zero scripts):
    - NHWR_Core_Perks_Ranged.esp (Gunslinger, Rifleman, Commando, Heavy Gunner — Lv 1/5/10/15/20)
    - NHWR_Core_Perks_Melee.esp (Big Leagues, Iron Fist — Lv 1/5/10/15/20)
    - NHWR_Core_Perks_Stealth.esp (Ninja, Mister Sandman — Lv 1/8/16)
    - NHWR_Core_Perks_Explosives.esp (Demolition Expert — Lv 1/6/12/18)
    - NHWR_Core_Perks_ExplosiveScaling.esp + F4SE\Plugins\RobCo_Patcher\npc\NHWR\npc_explosive_perks.ini
      (Weakens resistance against explosives across Player + all NPCs, creatures, robots & turrets
      via 2.0x incoming explosion damage; cancels Explosive legendary bullets back to 1.0x)
    - NHWR_Core_Perks_Combat.esp (Bloody Mess Lv 1/6/12/18; Black Widow/Lady Killer & Nerd Rage! Lv 1/8/16)
    - NHWR_Core_Perks_DLCFactions.esp (Ace Operator, Pack Alpha, Crusader/Inquisitor of Atom)
    - NHWR_Core_Perks_Unarmored.esp (Toughness & Refractor +20..100 unarmored / +10..50 armored Lv 1/5/10/15/20;
      Rooted +25/+50 DR & ER standing still Lv 1/10)
    - NHWR_Core_Perks_NPCMelee.esp + F4SE\Plugins\RobCo_Patcher\npc\NHWR\npc_melee_perks.ini
      (Humans +100% / 30% AP, Synths +125% / 40% AP, Super Mutants +150% / 50% AP)
13. Optional ESLs (ESL-flagged, zero scripts):
    - NHWR_Opt_GMST_Experience.esp (fXPModBase = 2.0, fXPModMult = 0.05)
    - NHWR_Opt_Vehicles.esp (1,200 HP Cars, 2,000 HP Vans/Trucks, 30% Physical / 25% Energy resistance)

Installation Notes
------------------
- Hard Requirements:
  * Fallout 4 + Automatron (DLCRobot.esm), Far Harbor (DLCCoast.esm), Nuka-World (DLCNukaWorld.esm)
  * F4SE, Address Library, RobCo Patcher
    (iEnableAmmoPatching=1, iEnableWeaponPatching=1, iEnableArmorPatching=1,
     iEnableObjectModificationPatching=1, iEnableNPCPatching=1, iEnableAimModelPatching=1)
  * Neketek Hardcore Health Rebalance v2.0.0
- Optional Companion Mods:
  * DirectHit — Optional locational armor and destructible Power Armor health negation (currently
    the best available option until Neketek Damage Threshold Rebalance (NDTR) is ever released).
    Load NHWR below DirectHit to use the included 3.0x DirectHit.ini, and disable any separate
    "DirectHit - Armor x2/x3/x4" RobCo submod to avoid double-scaling.
- Enable all 9 NHWR_Core_Perks_*.esp plugins (only _DLCFactions.esp requires DLCCoast.esm &
  DLCNukaWorld.esm; all others require Fallout4.esm only) plus optional plugins as desired.
  (Installing mid-save: RobCo adds NHWR_ExplosiveDamageScale automatically on new saves; on an
  existing save, add it to the Player once via console: player.addperk <FE_xx_800>.)
- Disable True Damage (including its Perk Module) so scaling and perks do not conflict.
- Difficulty Note: Balanced around 1.0x outgoing / 1.0x incoming damage (Normal difficulty, or
  symmetric multipliers configured in Game Configuration Menu).

Vanilla & DLC Caliber Table (ammo/NHWR/ammo.ini)
------------------------------------------------
(Ballistic weapons add +6 Pistol / +7 Rifle & Shotgun base from weapons.ini; Minigun = 0, Gauss = +35.)

| Source   | Caliber               | KE (J) | Ammo Damage |
|----------|-----------------------|-------:|------------:|
| Vanilla  | .38 Round             |    340 |          23 |
| Vanilla  | .45 Round             |    500 |          27 |
| Vanilla  | 10mm Round            |    750 |          32 |
| Vanilla  | 5mm Round             |  1,100 |          38 |
| Vanilla  | .44 Round             |  1,320 |          41 |
| Vanilla  | 5.56mm Round          |  1,740 |          47 |
| DLC (NW) | 7.62mm Round          |  2,120 |          51 |
| DLC (FH) | .45-70 Round (x1.15)  |  3,190 |          70 |
| Vanilla  | .308 Round (x1.2)     |  3,590 |          77 |
| Vanilla  | 12 Gauge (x1.5)       |  3,200 |          90 |
| Vanilla  | Railway Spike (x1.3)  |  4,500 |          92 |
| DLC (FH) | Harpoon (x2)          |  7,500 |         178 |
| Vanilla  | 2mm EC (x3)           | 15,000 |         372 |
| Vanilla  | .50 Caliber BMG (x3.4)| 16,800 |         446 |
| Vanilla  | Cannonball (x3.5)     | 25,000 |         558 |

Creature & Robot Melee Summary (creature_melee_attack.ini + npc_creature_unarmed_attack.ini)
--------------------------------------------------------------------------------------------
Unarmed creatures/robots scale from dmg_min (WEAP) to dmg_max (+ UnarmedDamage AV); dedicated boss
and robot melee weapons use fixed values:
- Tiny Pests (Radroach, Rad-Ant, Swarm, Rad-Rat, Bloodworm, Mole Rat, Bloodbug, Stingwing): 10-25
- Small (Dogs/Wolves, Cave Cricket, Brahmin, Radstag, Feral Ghoul, Glowing One): 15-45
- Medium & Heavy (Mutant Hound, Brahmiluff, Mirelurks, Radscorpion, Gulper, Angler, Gorillas, Yao Guai): 40-95
- Apex & Bosses: Deathclaw/Gatorclaw/Fog Crawler 105-125, Hermit Crab/Behemoth Unarmed 115-145,
  Mirelurk Queen 145-165, Swan's Anchor 150, Behemoth Hydrant 165
- Humanoid / PA Unarmed: Human 5, PA Hydraulic 20, Synth 30, Super Mutant 45
- Robots: Pinchers 30, Protectron 40-55, Robobrain 45-55, Buzzsaws 55, Gutsy Saws 65,
  Assaultron Claws 55-70, Assaultron Blades 95, Sentry Bot Bash 95-115, Automatron Arms 45-90

Perk Overhaul Summary
---------------------
- Ranged (NHWR_Core_Perks_Ranged.esp — Lv 1/5/10/15/20):
  * Gunslinger / Rifleman / Commando / Heavy Gunner (5 ranks): +10/20/30/40/50% accuracy, -10..50% VATS AP,
    +10..50% reload speed, +10..50% range (+20..100% for Gunslinger).
- Melee (NHWR_Core_Perks_Melee.esp — Lv 1/5/10/15/20):
  * Iron Fist / Big Leagues (5 ranks): +100/125/150/175/200% damage, 10/20/30/40/50% armor penetration,
    -10..50% VATS AP, incoming damage reduction (-10..30% unarmed / -5..25% melee), 5/10% disarm at R4-5,
    sweep attack on Big Leagues R4.
- Stealth (NHWR_Core_Perks_Stealth.esp — Lv 1/8/16):
  * Mister Sandman (3 ranks): Instant sleep kills, 15/25/35% silenced accuracy, +0/15/30% silenced crit dmg.
  * Ninja (3 ranks): Ranged sneak 2.15x / 2.3x / 2.5x; Melee sneak 4x / 6x / 8x.
- Explosives (NHWR_Core_Perks_Explosives.esp & NHWR_Core_Perks_ExplosiveScaling.esp):
  * Demolition Expert (4 ranks, Lv 1/6/12/18): R1 crafting unlock; R2-R4 +25/50/75% explosive dmg + vanilla utility.
  * Global Explosive Scaling (hidden, Player + all NPCs/creatures/robots/turrets via npc_explosive_perks.ini):
    Weakens resistance against explosives across every actor (2.0x incoming explosion damage); cancels Explosive
    legendary bullets back to 1.0x.
- General Combat (NHWR_Core_Perks_Combat.esp):
  * Bloody Mess (Lv 1/6/12/18): +15/30/45/60% limb damage + gore & R4 chain explosion.
  * Black Widow / Lady Killer (Lv 1/8/16): +5/10/15% VATS hit, +10/20/30% crit dmg vs opposite sex + persuasion.
  * Nerd Rage! (Lv 1/8/16, <20% HP): Slow-time, R3 heal-on-kill, +10/20/30 DR/ER, -5/15/25% incoming dmg & VATS AP.
- Unarmored & Rooted (NHWR_Core_Perks_Unarmored.esp):
  * Toughness & Refractor (Lv 1/5/10/15/20): +20/40/60/80/100 DR/ER unarmored, halved (+10..50) when armored.
  * Rooted (Lv 1/10): +25/+50 DR & ER standing still + vanilla +25%/+50% melee/unarmed damage.
- NPC Melee (NHWR_Core_Perks_NPCMelee.esp + npc_melee_perks.ini):
  * Hidden humanoid NPC melee bonuses: Humans +100% dmg / 30% AP, Synths +125% / 40% AP,
    Super Mutants +150% / 50% AP (no disarm, no player effect).
- DLC Factions (NHWR_Core_Perks_DLCFactions.esp):
  * Ace Operator (+10% shadow stealth, silenced accuracy & VATS AP), Pack Alpha (-10% incoming, +10% melee),
    Crusader/Inquisitor of Atom (up to +10% dmg at 900+ Rads).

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

I tried a lot of values and ended up using a more arcadey approach to balancing — less realistic, but
overall more fun. For example, 20mm is doing a ton of damage, because it should feel that way.
Another thing I found is that there's no reason to modify the vanilla damage formula: yes, it's
weird, but it works, and it works well for the values we have in-game. I tried DirectHit, which I
recommend and even include a config for, and I tried writing my own Damage Threshold + DirectHit
abomination, but in the end I'm using standard damage logic with shared armor because I can wear a
hat this way without feeling forced to wear a helmet — less realistic overall, but allows for more
fun. With this mod, the early game is expected to be somewhat brutal, gradually easing up as you
progress to better equipment, while never staying 100% safe for the player. One-shots will happen —
that's intended, to humble your ass. If you feel like the game is too hard, try DirectHit; it makes
things reasonably less difficult.

That's all folks — I still take bug reports and balance suggestions, though I'll be updating less
because it seems I found zen.

Credits & Inspiration
---------------------
- Better Locational Damage & RobCo Patcher (Zzyxzz) — Runtime patching framework and ammo/weapon patterns.
- True Damage (Scrivener07 / DankRafft & community) — Caliber-based weapon damage inspiration.
