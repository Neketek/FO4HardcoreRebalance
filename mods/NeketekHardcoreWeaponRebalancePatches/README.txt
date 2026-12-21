Neketek Hardcore Weapon Rebalance Patches (RobCo Patcher Edition)
=================================================================

Modular RobCo Patcher compatibility patch collection extending Neketek Hardcore Weapon Rebalance to
third-party mods that add ammo, energy calibers, custom-AimModel shotguns, special weapons, and
armored outfits. All patches are pure RobCo Patcher INI files — zero ESPs, zero hard masters — so
RobCo Patcher simply skips records for any plugin not present in your load order. Even if you only
use one of the supported mods, you can safely install this entire patch pack.

Note (v2.0.0): Because NHWR v2.0.0 runs on a vanilla-aligned 1x scale (with melee scaled via perks
and explosives scaled globally via NHWR_Core_Perks_ExplosiveScaling.esp), third-party melee weapon
mods (e.g. DegenerateDak melee packs) and explosive mods (e.g. Dak's Explosive Pack, Munitions
explosives) work out of the box and no longer require override patches here.

Source Code & Balance Configs (GitHub): https://github.com/Neketek/FO4HardcoreRebalance

Installation & Requirements
---------------------------
- Hard Requirements: Neketek Hardcore Weapon Rebalance (the only mod hard requirement), plus F4SE,
  Address Library, and RobCo Patcher (iEnableAmmoPatching=1, iEnableWeaponPatching=1,
  iEnableArmorPatching=1, iEnableAimModelPatching=1).
- Install Order: Pure RobCo Patcher INI files with zero .esp plugins. Install cleanly (replacing the
  mod folder when updating from older versions so removed or moved INIs are cleared).
- Other Weapon Mods: Ballistic, energy, melee, explosive, and shotgun mods reusing vanilla Aim
  Models or standard keywords are already handled automatically by core NHWR + the Munitions patch.

Incompatibilities
-----------------
- None (Zero Plugin Conflicts): Ships pure RobCo Patcher INIs only; unloaded third-party plugins are
  safely skipped by RobCo Patcher.
- Other Munitions Damage Overhauls: Disable other RobCo patches that overwrite Munitions ammo damage
  (e.g. True Damage Munitions patches) so values do not conflict.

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

DegenerateDak (Commonwealth Weaponry) — Late Special Weapon Overrides (2 mods)
Placed under weapon/z_NHWRP/ so these late patches load alphabetically after NHWR/weapons.ini,
fixing special weapons whose non-standard ammo/keyword combinations are broken by NHWR's standard
rules.
- Vintage Riot Shotgun - Browning Auto 5 and Gamma Shotgun (CWAuto5.esp) — Restores Gamma Shotgun &
  Unique physical base damage (42) after NHWR/weapons.ini (fires AmmoGammaCell with 0 ammo damage
  while carrying WeaponTypeBallistic + WeaponTypeShotgun)
- The .22 PDW (Calico M100) (CWCalico.esp) — Restores Lone Star unique (00CWCalicoUnique) base
  energy damage to 4 after NHWR/weapons.ini (fires AmmoFusionCore with +9 flat legendary energy and
  3x/5x receiver multipliers, preventing Gatling-Laser-tier 53/141/229E scaling -> balanced
  13/21/29E)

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
  * F4SE\Plugins\RobCo_Patcher\weapon\z_NHWRP\munitions_energy.ini (late patch — runs after
    weapon\NHWR\)
2. DegenerateDak (Commonwealth Weaponry):
  * F4SE\Plugins\RobCo_Patcher\aimModel\NHWRP\degenerate_dak_shotgun_spread.ini
  * F4SE\Plugins\RobCo_Patcher\armor\NHWRP\degenerate_dak_armored_outfits.ini
  * F4SE\Plugins\RobCo_Patcher\weapon\z_NHWRP\degenerate_dak_weapons.ini (late patch — runs after
    weapon\NHWR\ to fix special weapons broken by standard rules)

Munitions Caliber Table
-----------------------
Formula: Ammo = round(1.0 * KE_Joules^0.5 * damage_mult) + 5 (defaults: x1.0, +5).

| Caliber                        | KE (J) | Ammo Damage |
|--------------------------------|-------:|------------:|
| .25 ACP                        |     90 |          14 |
| .22 LR [ANCHOR]                |    160 |          18 |
| .32 ACP                        |    180 |          18 |
| 5.7x28mm                       |    350 |          24 |
| .455 Webley (x1.2)             |    340 |          27 |
| 9x19mm Parabellum              |    480 |          27 |
| 7.62x25mm Tokarev              |    540 |          28 |
| .40 S&W                        |    540 |          28 |
| Gyrojet Round                  |    650 |          30 |
| 9x39mm Subsonic                |    690 |          31 |
| .30 Carbine                    |  1,310 |          41 |
| .357 Magnum (x1.35)            |    740 |          42 |
| 5.45x39mm                      |  1,350 |          42 |
| .44-40 WCF (x1.3)              |    850 |          43 |
| 4.7mm Caseless                 |  1,430 |          43 |
| .223 Remington                 |  1,690 |          46 |
| .50 Caliber Black Powder Ball  |  1,720 |          46 |
| .410 Gauge Shell (x1.5)        |  1,100 |          55 |
| .30-30 Winchester (x1.1)       |  2,580 |          61 |
| .280 British (x1.1)            |  2,700 |          62 |
| 12.7mm / .50 AE (x1.3)         |  1,960 |          63 |
| 6.5mm Creedmoor (x1.15)        |  3,070 |          69 |
| .303 British (x1.15)           |  3,110 |          69 |
| 20 Gauge Shell (x1.5)          |  2,200 |          75 |
| 14mm Heavy Pistol (x1.25)      |  3,200 |          76 |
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
