#!/usr/bin/env python3
"""
Purpose: Calculate Vanilla + DLC kinetic-energy caliber damage (5 + round(3.0 * KE^0.5), shotguns 1.5x) and unarmored shots-to-kill.
Prereqs: None (self-contained).
Outputs: Formatted caliber damage & STK table to stdout.
Usage:   python .agent/scripts/calc_calibers.py

Core Formula:
  Firearm Ammo  = 5 + round(3.0 * KE_Joules^0.5)   [square-root KE curve + 5 floor]
  Shotgun Shell = round(Firearm Ammo * 1.5)        [counteracts per-pellet DR mitigation]
  Weapon Base   = +5 Pistols  |  +10 Rifles / ARs / Shotguns  |  +100 Gauss Rifle  |  0 Minigun
  Headshot BPM  = 2.5x
"""

import math

PISTOL_BASE = 5
RIFLE_BASE  = 10
HEAD_MULT   = 2.5

# (Source, Name, KE_Joules, Class, IsFirearm, IsShotgun)
CALIBERS = [
    ("Vanilla",   ".38 Round",         340,   "Pistol",  True,  False),
    ("Vanilla",   ".45 Round",         500,   "Pistol",  True,  False),
    ("Vanilla",   "10mm Round",        750,   "Pistol",  True,  False),
    ("Vanilla",   "5mm Round",        1100,   "Minigun", True,  False),
    ("Vanilla",   ".44 Round",        1320,   "Pistol",  True,  False),
    ("Vanilla",   "5.56mm Round",     1740,   "Rifle",   True,  False),
    ("DLC (NW)",  "7.62mm Round",     2120,   "Rifle",   True,  False),
    ("DLC (FH)",  ".45-70 Round",     3190,   "Rifle",   True,  False),
    ("Vanilla",   ".308 Round",       3590,   "Rifle",   True,  False),
    ("Vanilla",   "Railway Spike",    4500,   "Rifle",   True,  False),
    ("Vanilla",   "12 Gauge Shell",   3200,   "Shotgun", True,  True),
    ("DLC (FH)",  "Harpoon",          7500,   "Rifle",   True,  False),
    ("Vanilla",   "2mm EC (Gauss)",  15000,   "Rifle",   True,  False),
    ("Vanilla",   ".50 BMG",         16800,   "Rifle",   True,  False),
    ("Vanilla",   "Cannonball",      25000,   "Heavy",   True,  False),
]

def calc_ammo(ke: float, is_firearm: bool = True, is_shotgun: bool = False) -> int:
    base = (5 + round(3.0 * (ke ** 0.5))) if is_firearm else max(1, round(3.0 * (ke ** 0.5)))
    return round(base * 1.5) if is_shotgun else base

def stk(hp: float, dmg: float, mult: float = 1.0) -> int:
    return math.ceil(hp / (dmg * mult))

if __name__ == "__main__":
    print(f"{'Source':10s} | {'Caliber':16s} | {'KE (J)':>7s} | {'Ammo':>4s} | {'Total':>5s} | {'200HP':>7s} | {'350HP':>7s} | {'500HP':>7s} | {'1500HP':>8s}")
    print("-" * 92)
    for src, name, ke, cls, is_f, is_sg in CALIBERS:
        ammo = calc_ammo(ke, is_f, is_sg)
        wbase = PISTOL_BASE if cls == "Pistol" else (0 if cls in ("Minigun", "Heavy") else RIFLE_BASE)
        tot = ammo + wbase
        print(
            f"{src:10s} | {name:16s} | {ke:7d} | {ammo:4d} | {tot:5d} | "
            f"{stk(200, tot):2d}B/{stk(200, tot, HEAD_MULT):2d}H | "
            f"{stk(350, tot):2d}B/{stk(350, tot, HEAD_MULT):2d}H | "
            f"{stk(500, tot):2d}B/{stk(500, tot, HEAD_MULT):2d}H | "
            f"{stk(1500, tot):3d}B/{stk(1500, tot, HEAD_MULT):2d}H"
        )
