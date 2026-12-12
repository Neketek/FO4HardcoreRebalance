Neketek Hardcore Weapons Rebalance Patches (RobCo Patcher Edition)
==================================================================

Modular RobCo Patcher compatibility patch pack extending Neketek Hardcore Weapon Rebalance
to third-party ammo, melee, explosive, and shotgun mods — zero ESPs, zero hard masters.
RobCo Patcher automatically skips rules for any plugin not present in your load order.

Hard Requirements
-----------------
- Neketek Hardcore Health Rebalance
- Neketek Hardcore Weapon Rebalance
- F4SE, Address Library, RobCo Patcher
  (iEnableAmmoPatching=1, iEnableWeaponPatching=1, iEnableArmorPatching=1,
   iEnableExplosionPatching=1, iEnableAimModelPatching=1)

Patched Mods (Optional — Grouped by Author)
-------------------------------------------
Codeblackcrash & DegenerateDak:
- Munitions - An Ammo Expansion Project (Munitions - An Ammo Expansion.esl)

DegenerateDak (Commonwealth Weaponry):
- Dak's Explosive Pack (CWThrowables.esp)
- The Weed Wacker (CWWeedWacker.esp)
- The Bush Knife - Kukri (CWBushKnife.esp)
- Paladin Sword - A Brotherhood of Steel Melee Weapon (CWBOSSword.esp)
- The Tool Pack - Garage Melee Weapons (CWToolPack.esp)
- The Rebar Axe (CWRebarAxe.esp)
- The Pickaxe (CWPickaxe.esp)
- The Wratchet - A Makeshift Tomahawk (CWWratchet.esp)
- Militia Sabre - A Minuteman Melee Weapon (CWMilitiaSabre.esp)
- The Hatchet (REDUX) (CWHatchetRedux.esp)
- The Chopper - A Raider Melee Weapon (CWChopper.esp)
- Makeshift Baton - A Scrappy Raider Tonfa (CWTonfa.esp)
- The Assault Shotgun (Prototype AA12) (DakProtoAA12.esp)
- Lever Action Shotgun (Winchester 1887 Terminator Shotgun) (Dak1887.esp)
- The Marine Shotgun - Prototype SW Burst Shotgun (CWBurstShotgun.esp)
- Commonwealth Weaponry Shotgun Revolver (CWShotgunRevolver.esp)
- The Minutemen Outfit Pack (Militia) (DakMinmenOutfits.esp)
- Vintage Revolver - Smith and Wesson Schofield Model 3 (CWSchofeild.esp)
- The Light Machine Gun - Fallout New Vegas LMG (CW-NVLMG.esp)

(Note: Other DegenerateDak ballistic, energy, and shotgun mods reusing vanilla Aim Models
or standard keywords — such as Service Rifle, M14, FAL, 10mm SMG, Hunting Shotgun, Police
Shotgun, Riot Shotgun, Varmint Shotgun, Auto-5, Saiga-12, Taurus Judge, Plasma Defender,
Laser RCW, etc. — are already rebalanced automatically by core NHWR + the Munitions patch.)

What's Included
---------------
1. Munitions (Codeblackcrash & DegenerateDak):
   - F4SE\Plugins\RobCo_Patcher\ammo\Neketek Hardcore Weapons Rebalance Patches\NHWRP_Munitions_Ammo.ini
   - F4SE\Plugins\RobCo_Patcher\weapon\Neketek Hardcore Weapons Rebalance Patches\NHWRP_Munitions_Energy.ini
   - F4SE\Plugins\RobCo_Patcher\explosion\Neketek Hardcore Weapons Rebalance Patches\NHWRP_Munitions_Explosives.ini
2. DegenerateDak (Commonwealth Weaponry):
   - F4SE\Plugins\RobCo_Patcher\weapon\Neketek Hardcore Weapons Rebalance Patches\NHWRP_DegenerateDak_Melee.ini
   - F4SE\Plugins\RobCo_Patcher\explosion\Neketek Hardcore Weapons Rebalance Patches\NHWRP_DegenerateDak_ExplosivePack.ini
   - F4SE\Plugins\RobCo_Patcher\weapon\Neketek Hardcore Weapons Rebalance Patches\NHWRP_DegenerateDak_ExplosivePack.ini
   - F4SE\Plugins\RobCo_Patcher\aimModel\Neketek Hardcore Weapons Rebalance Patches\NHWRP_DegenerateDak_ShotgunSpread.ini
   - F4SE\Plugins\RobCo_Patcher\armor\Neketek Hardcore Weapons Rebalance Patches\NHWRP_DegenerateDak_ArmoredOutfits.ini

================================================================================
1. MUNITIONS PATCH TABLES (Codeblackcrash & DegenerateDak)
================================================================================

Munitions Caliber Table (NHWRP_Munitions_Ammo.ini)
--------------------------------------------------
Formula: Ammo = 26 + round(0.025 * KE_Joules); Shotgun Shells x1.5 pellet-vs-DR boost.

| Caliber              | KE (J) | Ammo Damage |
|----------------------|-------:|------------:|
| .25 Round            |     90 |          28 |
| .22 Round [ANCHOR]   |    160 |          30 |
| .32 Round            |    180 |          30 |
| .455 Round           |    340 |          34 |
| 5.7mm Round          |    350 |          35 |
| 9mm Round            |    480 |          38 |
| 7.62mm Tokarev       |    540 |          40 |
| .40 Round            |    540 |          40 |
| Gyrojet Round        |    650 |          42 |
| 9x39mm Round         |    690 |          43 |
| .357 Round           |    740 |          44 |
| .44-40 Round         |    850 |          47 |
| .30 Carbine          |  1,310 |          59 |
| 5.45mm Round         |  1,350 |          60 |
| 4.7mm Caseless       |  1,430 |          62 |
| .223 Round           |  1,690 |          68 |
| .50 Caliber Ball     |  1,720 |          69 |
| 12.7mm Round         |  1,960 |          75 |
| .410 Gauge (x1.5)    |  1,100 |          81 |
| .30-30 Round         |  2,580 |          90 |
| .280 Round           |  2,700 |          94 |
| 6.5mm Round          |  3,070 |         103 |
| .303 Round           |  3,110 |         104 |
| 14mm Round           |  3,200 |         106 |
| 7.62mm Rimmed        |  3,580 |         116 |
| 8mm Round (7.92)     |  3,720 |         119 |
| .30-06 Round         |  3,800 |         121 |
| 20 Gauge (x1.5)      |  2,200 |         122 |
| .300 Magnum          |  4,750 |         145 |
| .500 Express         |  7,940 |         224 |
| 8 Gauge (x1.5)       |  5,500 |         246 |
| 4 Gauge (x1.5)       |  8,500 |         357 |
| 20mm Round           | 42,000 |        1076 |
| BB Pellet            |     10 |           8 |
| Dart                 |     25 |          15 |
| Nail                 |     90 |          22 |
| Needler Cartridge    |    120 |          25 |
| Arrow                |    110 |          45 |
| Crossbow Bolt        |    165 |          55 |

Munitions Energy & Launcher Explosives (NHWRP_Munitions_Energy.ini + Explosives.ini)
------------------------------------------------------------------------------------
- Small Energy Cell Lasers (excludes WeaponTypePlasma): 45 Energy (~= 10mm)
- Electron Charge Pack (Laser RCW):                     60 Energy
- Heavy/Rapid Plasma (Plasma Core / Plasma Fuse):       40 Ballistic + 40 Energy = 80 Total
- 25mm Grenade Explosion:                               67 -> 95
- 40mm Grenade Explosion:                               107 -> 140
- Munitions Rocket Explosion:                           65 -> 220

================================================================================
2. DEGENERATEDAK PATCH TABLES (Commonwealth Weaponry)
================================================================================

DegenerateDak Melee Weapons (NHWRP_DegenerateDak_Melee.ini — 3.0x Base)
-----------------------------------------------------------------------
| Mod                                                | Plugin             | Weapon                           | Class   | Base (Orig -> Mod) | Hit @ STR 5 |
|----------------------------------------------------|--------------------|----------------------------------|---------|--------------------|------------:|
| The Weed Wacker                                    | CWWeedWacker.esp   | Weed Wacker                      | 2H Auto | 3 -> 9             |     14/tick |
| The Weed Wacker                                    | CWWeedWacker.esp   | Rip And Tear [Unique]            | 2H Auto | 3 -> 9             |     14/tick |
| The Bush Knife - Kukri                             | CWBushKnife.esp    | Bush Knife / Kukri               | 1H      | 14 -> 42           |          63 |
| The Bush Knife - Kukri                             | CWBushKnife.esp    | Bush Knife / Kukri [Unique]      | 1H      | 14 -> 42           |          63 |
| Paladin Sword - A Brotherhood of Steel Melee Weap. | CWBOSSword.esp     | Paladin Sword                    | 1H      | 18 -> 54           |          81 |
| Paladin Sword - A Brotherhood of Steel Melee Weap. | CWBOSSword.esp     | Paladin Sword [Unique]           | 1H      | 18 -> 54           |          81 |
| The Tool Pack - Garage Melee Weapons               | CWToolPack.esp     | Screwdriver Shiv                 | 1H Fast | 10 -> 30           |          45 |
| The Tool Pack - Garage Melee Weapons               | CWToolPack.esp     | Claw Hammer                      | 1H      | 13 -> 39           |          59 |
| The Tool Pack - Garage Melee Weapons               | CWToolPack.esp     | Claw Hammer [Unique]             | 1H      | 13 -> 39           |          59 |
| The Tool Pack - Garage Melee Weapons               | CWToolPack.esp     | Heavy Wrench                     | 2H      | 21 -> 63           |          95 |
| The Rebar Axe                                      | CWRebarAxe.esp     | Rebar Axe                        | 2H      | 20 -> 60           |          90 |
| The Rebar Axe                                      | CWRebarAxe.esp     | Scrap Heap [Unique]              | 2H      | 20 -> 60           |          90 |
| The Pickaxe                                        | CWPickaxe.esp      | Pickaxe                          | 2H      | 23 -> 69           |         104 |
| The Pickaxe                                        | CWPickaxe.esp      | Pickaxe [Unique]                 | 2H      | 23 -> 69           |         104 |
| The Wratchet - A Makeshift Tomahawk                | CWWratchet.esp     | Wratchet Tomahawk                | 1H      | 14 -> 42           |          63 |
| The Wratchet - A Makeshift Tomahawk                | CWWratchet.esp     | Wratchet Tomahawk [Unique]       | 1H      | 16 -> 48           |          72 |
| Militia Sabre - A Minuteman Melee Weapon           | CWMilitiaSabre.esp | Militia Sabre                    | 1H      | 16 -> 48           |          72 |
| Militia Sabre - A Minuteman Melee Weapon           | CWMilitiaSabre.esp | Militia Sabre [Unique]           | 1H      | 17 -> 51           |          77 |
| The Hatchet (REDUX)                                | CWHatchetRedux.esp | Hatchet                          | 1H      | 16 -> 48           |          72 |
| The Hatchet (REDUX)                                | CWHatchetRedux.esp | Hatchet [Unique]                 | 1H      | 16 -> 48           |          72 |
| The Chopper - A Raider Melee Weapon                | CWChopper.esp      | Chopper                          | 1H      | 13 -> 39           |          59 |
| The Chopper - A Raider Melee Weapon                | CWChopper.esp      | Chopper [Unique]                 | 1H      | 14 -> 42           |          63 |
| Makeshift Baton - A Scrappy Raider Tonfa           | CWTonfa.esp        | Makeshift Baton / Tonfa          | Unarmed | 13 -> 39           |          59 |
| Makeshift Baton - A Scrappy Raider Tonfa           | CWTonfa.esp        | Makeshift Baton / Tonfa [Unique] | Unarmed | 13 -> 39           |          59 |

Dak's Explosive Pack (NHWRP_DegenerateDak_ExplosivePack.ini — CWThrowables.esp)
-------------------------------------------------------------------------------
Dynamite (120), Military Dynamite (170), Impact (150), Makeshift (100), Incendiary (50+fire),
Sticky blast (150), and Smoke (10) are already aligned and left untouched.

| Item (CWThrowables.esp)          | Record | Change (Orig -> Mod)          | Notes                                     |
|----------------------------------|--------|-------------------------------|-------------------------------------------|
| Throwing Knife (Normal & Poison) | WEAP   | 52 -> 35                      | 88 headshot; scales w/ Big Leagues        |
| Throwing Axe (Normal & Poison)   | WEAP   | 96 -> 55                      | 138 headshot (1-shot); scales w/ Big L.   |
| Sticky Grenade                   | WEAP   | +WeaponTypeExplosive (04C922) | Fixes Demolition Expert perk scaling      |
| Nail Bomb (Blast + 24x Shrapnel) | EXPL   | 150 + 24x20 -> 100 + 24x12    | Keeps bleeding shrapnel without beating C4|
| Demolition Charge Mine           | EXPL   | 140 -> 260                    | Heavy planted anti-armor breaching charge |
| Dynamite Bundle (+ Time Bomb)    | EXPL   | 360 -> 240                    | 2x single Dynamite; below Nuka Grenade    |
| Military Dynamite Bundle         | EXPL   | 510 -> 300                    | Ties Nuka Grenade; below Fat Man (450)    |

DegenerateDak Custom Shotgun Spread (NHWRP_DegenerateDak_ShotgunSpread.ini)
---------------------------------------------------------------------------
| Mod                                                      | Aim Model (Plugin)                     | Cone Min/Max (Orig -> Mod) | ADS (0.75x) |
|----------------------------------------------------------|----------------------------------------|----------------------------|------------:|
| The Assault Shotgun (Prototype AA12)                     | 00DakAA12_AM (DakProtoAA12.esp)        | 12/12 deg -> 5.0/6.5 deg   |     3.8 deg |
| Lever Action Shotgun (Winchester 1887 Terminator Shotgun)| 00Dak1887Shotgun_AM (Dak1887.esp)      | 12/12 deg -> 4.5/6.0 deg   |     3.4 deg |
| The Marine Shotgun - Prototype SW Burst Shotgun          | 00CWBurstShotgun_AM (CWBurstShotgun)   | 12/14 deg -> 5.0/7.0 deg   |     3.8 deg |
| Commonwealth Weaponry Shotgun Revolver                   | 00CWShotgunRevolver_AM (CWShotgunRev.) | 16/16 deg -> 6.5/8.0 deg   |     4.9 deg |

DegenerateDak Armored Outfits (NHWRP_DegenerateDak_ArmoredOutfits.ini — +ObjectTypeArmor)
-----------------------------------------------------------------------------------------
Tags 13 armored outfits/headgear missing ObjectTypeArmor (000F4AE9) so unarmored-only Toughness &
Refractor exclude them consistently with DirectHit's 3.0x armor scaling:
- The Minutemen Outfit Pack (DakMinmenOutfits.esp): Militia Trench Coat, Recon, Officer, Grunt,
  Provisioner, Diplomat, Scout, and Fatigues outfits (8 items; tiny DR 1-4 masks/caps stay unarmored)
- Vintage Revolver (CWSchofeild.esp): Gunslinger Duster (35/35) & Gunslinger Hat (10/10)
- The Light Machine Gun (CW-NVLMG.esp): Gnasher's Armor (34/15) & Gnasher's Welding Mask (12/0)
- The Wratchet (CWWratchet.esp): Armored Letterman's Jacket (12/22)

Credits
-------
- DegenerateDak & Commonwealth Weaponry team — Weapon, melee, and explosive mods.
- Codeblackcrash & DegenerateDak — Munitions - An Ammo Expansion Project.
- Zzyxzz — RobCo Patcher runtime framework.
