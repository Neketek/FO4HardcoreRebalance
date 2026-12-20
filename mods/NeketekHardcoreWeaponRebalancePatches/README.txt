Neketek Hardcore Weapon Rebalance Patches (RobCo Patcher Edition)
=================================================================

Modular RobCo Patcher compatibility patch collection extending Neketek Hardcore Weapon Rebalance
v2.0.0 to third-party mods that add ammo, energy calibers, custom-AimModel shotguns, and armored
outfits. All patches are pure RobCo Patcher INI files — zero ESPs, zero hard masters — so RobCo
Patcher simply skips records for any plugin not present in your load order. Even if you only use one
of the supported mods, you can safely install this entire patch pack.

Note (v2.0.0): Because NHHR & NHWR v2.0.0 run on a vanilla-aligned 1x scale (with melee scaled via
perks and explosives scaled globally via NHWR_Core_Perks_ExplosiveScaling.esp), third-party melee
weapon mods (e.g. DegenerateDak melee packs) and explosive mods (e.g. Dak's Explosive Pack,
Munitions explosives) work out of the box and no longer require override patches here.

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
- Hard Requirements: Neketek Hardcore Weapon Rebalance v2.0.0 (the only mod hard requirement), plus
  F4SE, Address Library, and RobCo Patcher (iEnableAmmoPatching=1, iEnableWeaponPatching=1,
  iEnableArmorPatching=1, iEnableAimModelPatching=1).
- Soft Requirement (Recommended): Neketek Hardcore Health Rebalance v2.0.0 — strongly recommended
  alongside NHWR, not a hard requirement.
- Install Order: Pure RobCo Patcher INI files with zero .esp plugins. Install cleanly (replacing the
  mod folder when updating from v1.x so removed melee/explosive INIs are cleared).
- Other Weapon Mods: Ballistic, energy, melee, explosive, and shotgun mods reusing vanilla Aim
  Models or standard keywords are already handled automatically by core NHWR + the Munitions patch.

Incompatibilities
-----------------
- None (Zero Plugin Conflicts): Ships pure RobCo Patcher INIs only; unloaded third-party plugins are
  safely skipped by RobCo Patcher.
- Other Munitions Damage Overhauls: Disable other RobCo patches that overwrite Munitions ammo damage
  (e.g. True Damage Munitions patches) so values do not conflict.

Recommendations & Companion Mods
--------------------------------
- Neketek Hardcore Weapon Rebalance (v2.0.0 — Hard Requirement): Core Vanilla + DLC weapon, ammo,
  explosive scaling, and perk overhaul that this patch pack extends.
- Neketek Hardcore Health Rebalance (v2.0.0 — Soft Requirement / Strongly Recommended): Core 120-160
  HP & vanilla-curve resistance rebalance designed to pair with NHWR.
- Munitions - An Ammo Expansion Project: Highly recommended if using modern or lore-friendly weapon
  mods — all 39 calibers and Munitions energy weapons are pre-calibrated here.

================================================================================
TECHNICAL DETAILS
================================================================================

Patched Mods (Optional — Grouped by Author)
-------------------------------------------
Codeblackcrash & DegenerateDak — Ammo & Energy Calibers
- Munitions - An Ammo Expansion Project (Munitions - An Ammo Expansion.esl) — Kinetic-energy caliber
  damage for all 39 Munitions ballistic/shotgun/special ammos (from .25 ACP [14] up to 20mm
  Anti-Materiel [722]) + SEC (38E), Electron Charge Pack (44E), and Plasma Core/Fuse (44P + 44E = 88
  total).

DegenerateDak (Commonwealth Weaponry) — Custom-AimModel Shotguns (4 mods)
Tightens non-vanilla shotgun Aim Models to match NHWR's close-quarters spread.
- The Assault Shotgun (Prototype AA12) (DakProtoAA12.esp)
- Lever Action Shotgun (Winchester 1887 Terminator Shotgun) (Dak1887.esp)
- The Marine Shotgun - Prototype SW Burst Shotgun (CWBurstShotgun.esp)
- Commonwealth Weaponry Shotgun Revolver (CWShotgunRevolver.esp)

DegenerateDak (Commonwealth Weaponry) — Armored Outfits Keyword Patch (4 mods)
Tags 13 armored outfits and headgear with ObjectTypeArmor (000F4AE9) so Toughness and Refractor
halve consistently when wearing them.
- The Minutemen Outfit Pack (Militia) (DakMinmenOutfits.esp) — 8 armored Militia outfits (Trench
  Coat, Recon, Officer, Grunt, Provisioner, Diplomat, Scout, Fatigues; tiny DR 1-4 masks/caps stay
  unarmored)
- Vintage Revolver - Smith and Wesson Schofield Model 3 (CWSchofeild.esp) — Gunslinger Duster
  (35/35) & Gunslinger Hat (10/10)
- The Light Machine Gun - Fallout New Vegas LMG (CW-NVLMG.esp) — Gnasher's Armor (34/15) & Gnasher's
  Welding Mask (12/0)
- The Wratchet - A Makeshift Tomahawk (CWWratchet.esp) — Armored Letterman's Jacket (12/22)

What's Included
---------------
1. Munitions (Codeblackcrash & DegenerateDak):
  * F4SE\Plugins\RobCo_Patcher\ammo\NHWRP\munitions_ammo.ini
  * F4SE\Plugins\RobCo_Patcher\weapon\NHWRP\munitions_energy.ini
2. DegenerateDak (Commonwealth Weaponry):
  * F4SE\Plugins\RobCo_Patcher\aimModel\NHWRP\degenerate_dak_shotgun_spread.ini
  * F4SE\Plugins\RobCo_Patcher\armor\NHWRP\degenerate_dak_armored_outfits.ini

Munitions Caliber Table
-----------------------
Formula: Ammo = round(1.0 * KE_Joules^0.5 * damage_mult) + 5 (defaults: x1.0, +5).

| Caliber                        | KE (J) | Ammo Damage |
|--------------------------------|-------:|------------:|
| .25 ACP                        |     90 |          14 |
| .22 LR [ANCHOR]                |    160 |          18 |
| .32 ACP                        |    180 |          18 |
| .455 Webley                    |    340 |          23 |
| 5.7x28mm                       |    350 |          24 |
| 9x19mm Parabellum              |    480 |          27 |
| 7.62x25mm Tokarev              |    540 |          28 |
| .40 S&W                        |    540 |          28 |
| Gyrojet Round                  |    650 |          30 |
| 9x39mm Subsonic                |    690 |          31 |
| .357 Magnum                    |    740 |          32 |
| .44-40 WCF                     |    850 |          34 |
| .30 Carbine                    |  1,310 |          41 |
| 5.45x39mm                      |  1,350 |          42 |
| 4.7mm Caseless                 |  1,430 |          43 |
| .223 Remington                 |  1,690 |          46 |
| .50 Caliber Black Powder Ball  |  1,720 |          46 |
| 12.7mm / .50 AE                |  1,960 |          49 |
| .410 Gauge Shell (x1.5)        |  1,100 |          55 |
| .30-30 Winchester (x1.1)       |  2,580 |          61 |
| .280 British (x1.1)            |  2,700 |          62 |
| 6.5mm Creedmoor (x1.15)        |  3,070 |          69 |
| .303 British (x1.15)           |  3,110 |          69 |
| 14mm Heavy Pistol (x1.15)      |  3,200 |          70 |
| 20 Gauge Shell (x1.5)          |  2,200 |          75 |
| 7.62x54mmR Rimmed (x1.2)       |  3,580 |          77 |
| 7.92x57mm / 8mm Mauser (x1.2)  |  3,720 |          78 |
| .30-06 Springfield (x1.2)      |  3,800 |          79 |
| .300 Winchester Magnum (x1.35) |  4,750 |          98 |
| 8 Gauge Shell (x1.75)          |  5,500 |         135 |
| .500 Nitro Express (x2)        |  7,940 |         183 |
| 4 Gauge Shell (x2)             |  8,500 |         189 |
| 20mm Anti-Materiel (x3.5)      | 42,000 |         722 |
| BB Pellet                      |     10 |           3 |
| Dart                           |     25 |           5 |
| Nail                           |     90 |           7 |
| Needler Cartridge              |    120 |           8 |
| Arrow (broadhead)              |    110 |          15 |
| Crossbow Bolt (broadhead)      |    165 |          18 |

Munitions Energy Weapons
------------------------
- Small Energy Cell Lasers (excludes WeaponTypePlasma): 38 Energy (matches 10mm pistol total)
- Electron Charge Pack (Laser RCW / rapid laser): 44 Energy (matches Gatling Laser)
- Heavy / Rapid Plasma (Plasma Core & Plasma Fuse): 44 Ballistic + 44 Energy = 88 Total (matches
  rapid laser per split, synced with NHWR v2.0.0 Plasma)

DegenerateDak Custom Shotgun Spread Table
-----------------------------------------
| Mod                                                       | Aim Model (Plugin)                             | Cone Min/Max (Orig -> Mod) | ADS (0.75x) |
|-----------------------------------------------------------|------------------------------------------------|----------------------------|------------:|
| The Assault Shotgun (Prototype AA12)                      | 00DakAA12_AM (DakProtoAA12.esp)                | 12/12 deg -> 5.0/6.5 deg   |     3.8 deg |
| Lever Action Shotgun (Winchester 1887 Terminator Shotgun) | 00Dak1887Shotgun_AM (Dak1887.esp)              | 12/12 deg -> 4.5/6.0 deg   |     3.4 deg |
| The Marine Shotgun - Prototype SW Burst Shotgun           | 00CWBurstShotgun_AM (CWBurstShotgun.esp)       | 12/14 deg -> 5.0/7.0 deg   |     3.8 deg |
| Commonwealth Weaponry Shotgun Revolver                    | 00CWShotgunRevolver_AM (CWShotgunRevolver.esp) | 16/16 deg -> 6.5/8.0 deg   |     4.9 deg |

DegenerateDak Armored Outfits (+ObjectTypeArmor)
------------------------------------------------
Tags 13 armored outfits/headgear missing ObjectTypeArmor (000F4AE9) across 4 mods so Toughness &
Refractor halve consistently:
- The Minutemen Outfit Pack (Militia) (DakMinmenOutfits.esp): 8 full-body armored outfits (DR 6-16 /
  ER 8-14): Trench Coat, Recon, Officer, Grunt, Provisioner, Diplomat, Scout, Fatigues
- Vintage Revolver (S&W Schofield Model 3) (CWSchofeild.esp): Gunslinger Duster (35/35) & Gunslinger
  Hat (10/10)
- The Light Machine Gun (FNV LMG) (CW-NVLMG.esp): Gnasher's Armor (34/15) & Gnasher's Welding Mask
  (12/0)
- The Wratchet (Makeshift Tomahawk) (CWWratchet.esp): Armored Letterman's Jacket (12/22)

Credits & Inspiration
---------------------
- DegenerateDak & Commonwealth Weaponry team — Weapon and outfit mods.
- Codeblackcrash & DegenerateDak — Munitions - An Ammo Expansion Project.
- Zzyxzz — RobCo Patcher runtime framework.
