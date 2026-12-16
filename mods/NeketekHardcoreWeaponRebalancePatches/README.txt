Neketek Hardcore Weapon Rebalance Patches (RobCo Patcher Edition)
=================================================================

Modular RobCo Patcher compatibility patch pack extending Neketek Hardcore Weapon Rebalance v2.0.0
to third-party ammo, energy caliber, custom shotgun AimModel, and armored outfit mods — zero ESPs,
zero hard masters. RobCo Patcher automatically skips rules for any plugin not present in your load order.

Note (v2.0.0): Because NHHR & NHWR v2.0.0 run on a vanilla-aligned 1x scale, third-party melee
weapon mods and explosive mods (DegenerateDak melee packs, Dak's Explosive Pack, Munitions explosives)
work out of the box without override patches and have been removed from this pack.

Hard Requirements
-----------------
- Neketek Hardcore Health Rebalance v2.0.0
- Neketek Hardcore Weapon Rebalance v2.0.0
- F4SE, Address Library, RobCo Patcher
  (iEnableAmmoPatching=1, iEnableWeaponPatching=1, iEnableArmorPatching=1, iEnableAimModelPatching=1)

Patched Mods (Optional — Grouped by Author)
-------------------------------------------
Codeblackcrash & DegenerateDak:
- Munitions - An Ammo Expansion Project (Munitions - An Ammo Expansion.esl)

DegenerateDak (Commonwealth Weaponry):
- The Assault Shotgun (Prototype AA12) (DakProtoAA12.esp)
- Lever Action Shotgun (Winchester 1887 Terminator Shotgun) (Dak1887.esp)
- The Marine Shotgun - Prototype SW Burst Shotgun (CWBurstShotgun.esp)
- Commonwealth Weaponry Shotgun Revolver (CWShotgunRevolver.esp)
- The Minutemen Outfit Pack (Militia) (DakMinmenOutfits.esp)
- Vintage Revolver - Smith and Wesson Schofield Model 3 (CWSchofeild.esp)
- The Light Machine Gun - Fallout New Vegas LMG (CW-NVLMG.esp)
- The Wratchet - A Makeshift Tomahawk (CWWratchet.esp — Armored Letterman's Jacket keyword)

(Note: Other ballistic, energy, melee, explosive, and shotgun mods reusing vanilla Aim Models or
standard keywords are already handled automatically by core NHWR + the Munitions patch.)

What's Included
---------------
1. Munitions (Codeblackcrash & DegenerateDak):
   - F4SE\Plugins\RobCo_Patcher\ammo\NHWRP\munitions_ammo.ini
   - F4SE\Plugins\RobCo_Patcher\weapon\NHWRP\munitions_energy.ini
2. DegenerateDak (Commonwealth Weaponry):
   - F4SE\Plugins\RobCo_Patcher\aimModel\NHWRP\degenerate_dak_shotgun_spread.ini
   - F4SE\Plugins\RobCo_Patcher\armor\NHWRP\degenerate_dak_armored_outfits.ini

================================================================================
1. MUNITIONS PATCH TABLES (Codeblackcrash & DegenerateDak)
================================================================================

Munitions Caliber Table (ammo/NHWRP/munitions_ammo.ini)
-------------------------------------------------------
Formula: Ammo = 2 + round(1.0 * KE_Joules^0.5); Shotgun Shells x1.5 pellet-vs-armor compensation.

| Caliber              | KE (J) | Ammo Damage |
|----------------------|-------:|------------:|
| .25 ACP              |     90 |          11 |
| .22 LR [ANCHOR]      |    160 |          15 |
| .32 ACP              |    180 |          15 |
| .455 Webley          |    340 |          20 |
| 5.7x28mm             |    350 |          21 |
| 9x19mm Parabellum    |    480 |          24 |
| 7.62x25mm Tokarev    |    540 |          25 |
| .40 S&W              |    540 |          25 |
| Gyrojet Round        |    650 |          27 |
| 9x39mm Subsonic      |    690 |          28 |
| .357 Magnum          |    740 |          29 |
| .44-40 WCF           |    850 |          31 |
| .30 Carbine          |  1,310 |          38 |
| 5.45x39mm            |  1,350 |          39 |
| 4.7mm Caseless       |  1,430 |          40 |
| .223 Remington       |  1,690 |          43 |
| .50 Caliber Ball     |  1,720 |          43 |
| 12.7mm / .50 AE      |  1,960 |          46 |
| .410 Gauge (x1.5)    |  1,100 |          52 |
| .30-30 Winchester    |  2,580 |          53 |
| .280 British         |  2,700 |          54 |
| 6.5mm Creedmoor      |  3,070 |          57 |
| .303 British         |  3,110 |          58 |
| 14mm Heavy Pistol    |  3,200 |          59 |
| 7.62x54mmR Rimmed    |  3,580 |          62 |
| 7.92x57mm / 8mm      |  3,720 |          63 |
| .30-06 Springfield   |  3,800 |          64 |
| .300 Win. Magnum     |  4,750 |          71 |
| 20 Gauge (x1.5)      |  2,200 |          74 |
| .500 Nitro Express   |  7,940 |          91 |
| 8 Gauge (x1.5)       |  5,500 |         114 |
| 4 Gauge (x1.5)       |  8,500 |         141 |
| 20mm Anti-Materiel   | 42,000 |         207 |
| BB Pellet            |     10 |           3 |
| Dart                 |     25 |           5 |
| Nail                 |     90 |           7 |
| Needler Cartridge    |    120 |           8 |
| Arrow (broadhead)    |    110 |          15 |
| Crossbow Bolt        |    165 |          18 |

Munitions Energy Weapons (weapon/NHWRP/munitions_energy.ini)
------------------------------------------------------------
- Small Energy Cell Lasers (excludes WeaponTypePlasma): 29 Energy (matches 10mm)
- Electron Charge Pack (Laser RCW / rapid laser):       38 Energy (matches Gatling Laser)
- Heavy / Rapid Plasma (Plasma Core & Plasma Fuse):     38 Ballistic + 38 Energy = 76 Total
  (matches rapid laser per split, synced with NHWR v2.0.0 Plasma)

================================================================================
2. DEGENERATEDAK PATCH TABLES (Commonwealth Weaponry)
================================================================================

DegenerateDak Custom Shotgun Spread (aimModel/NHWRP/degenerate_dak_shotgun_spread.ini)
--------------------------------------------------------------------------------------
| Mod                                                      | Aim Model (Plugin)                     | Cone Min/Max (Orig -> Mod) | ADS (0.75x) |
|----------------------------------------------------------|----------------------------------------|----------------------------|------------:|
| The Assault Shotgun (Prototype AA12)                     | 00DakAA12_AM (DakProtoAA12.esp)        | 12/12 deg -> 5.0/6.5 deg   |     3.8 deg |
| Lever Action Shotgun (Winchester 1887 Terminator Shotgun)| 00Dak1887Shotgun_AM (Dak1887.esp)      | 12/12 deg -> 4.5/6.0 deg   |     3.4 deg |
| The Marine Shotgun - Prototype SW Burst Shotgun          | 00CWBurstShotgun_AM (CWBurstShotgun)   | 12/14 deg -> 5.0/7.0 deg   |     3.8 deg |
| Commonwealth Weaponry Shotgun Revolver                   | 00CWShotgunRevolver_AM (CWShotgunRev.) | 16/16 deg -> 6.5/8.0 deg   |     4.9 deg |

DegenerateDak Armored Outfits (armor/NHWRP/degenerate_dak_armored_outfits.ini — +ObjectTypeArmor)
-------------------------------------------------------------------------------------------------
Tags 13 armored outfits/headgear missing ObjectTypeArmor (000F4AE9) so Toughness & Refractor halve
consistently when wearing them:
- The Minutemen Outfit Pack (DakMinmenOutfits.esp): Militia Trench Coat, Recon, Officer, Grunt,
  Provisioner, Diplomat, Scout, and Fatigues outfits (8 items; tiny DR 1-4 masks/caps stay unarmored)
- Vintage Revolver (CWSchofeild.esp): Gunslinger Duster (35/35) & Gunslinger Hat (10/10)
- The Light Machine Gun (CW-NVLMG.esp): Gnasher's Armor (34/15) & Gnasher's Welding Mask (12/0)
- The Wratchet (CWWratchet.esp): Armored Letterman's Jacket (12/22)

Credits
-------
- DegenerateDak & Commonwealth Weaponry team — Weapon and outfit mods.
- Codeblackcrash & DegenerateDak — Munitions - An Ammo Expansion Project.
- Zzyxzz — RobCo Patcher runtime framework.
