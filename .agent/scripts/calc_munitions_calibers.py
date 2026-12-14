#!/usr/bin/env python3
"""
Purpose: Compute kinetic-energy ammo damage (40 + round(0.025 * KE), shotguns 1.5x, non-firearms round(0.025 * KE)) for all 39 Munitions calibers.
Prereqs: None (self-contained).
Outputs: Formatted Munitions caliber damage table to stdout.
Usage:   python .agent/scripts/calc_munitions_calibers.py
"""

# (Name, KE_Joules, IsFirearm, IsShotgun)
MUNITIONS_CALIBERS = [
    (".25 ACP",           90,   True,  False),
    (".22 LR",           160,   True,  False),
    (".32 ACP",          180,   True,  False),
    (".455 Webley",      340,   True,  False),
    ("5.7x28mm",         350,   True,  False),
    ("9x19mm",           480,   True,  False),
    ("7.62mm Tokarev",   540,   True,  False),
    (".40 S&W",          540,   True,  False),
    ("Gyrojet",          650,   True,  False),
    ("9x39mm",           690,   True,  False),
    (".357 Magnum",      740,   True,  False),
    (".44-40 WCF",       850,   True,  False),
    (".30 Carbine",     1310,   True,  False),
    ("5.45x39mm",       1350,   True,  False),
    ("4.7mm Caseless",  1430,   True,  False),
    (".223 Rem",        1690,   True,  False),
    (".50 Ball",        1720,   True,  False),
    ("12.7mm / .50 AE", 1960,   True,  False),
    (".30-30 Win",      2580,   True,  False),
    (".280 British",    2700,   True,  False),
    ("6.5mm",           3070,   True,  False),
    (".303 British",    3110,   True,  False),
    ("14mm Heavy",      3200,   True,  False),
    ("7.62x54mmR",      3580,   True,  False),
    ("8mm Mauser",      3720,   True,  False),
    (".30-06",          3800,   True,  False),
    (".300 Win Mag",    4750,   True,  False),
    (".500 Express",    7940,   True,  False),
    ("20mm AT",        42000,   True,  False),
    (".410 Gauge",      1100,   True,  True),
    ("20 Gauge",        2200,   True,  True),
    ("8 Gauge",         5500,   True,  True),
    ("4 Gauge",         8500,   True,  True),
    ("BB Pellet",         10,   False, False),
    ("Dart",              25,   False, False),
    ("Nail",              90,   False, False),
    ("Arrow",            110,   False, False),
    ("Needler",          120,   False, False),
    ("Crossbow Bolt",    165,   False, False),
]

def calc_ammo(ke: float, is_firearm: bool, is_shotgun: bool) -> int:
    base = (40 + round(ke * 0.025)) if is_firearm else max(1, round(ke * 0.025))
    return round(base * 1.5) if is_shotgun else base

if __name__ == "__main__":
    print(f"{'Caliber':18s} | {'KE (J)':>7s} | {'Ammo Damage':>11s}")
    print("-" * 42)
    for name, ke, is_f, is_sg in MUNITIONS_CALIBERS:
        print(f"{name:18s} | {ke:7d} | {calc_ammo(ke, is_f, is_sg):11d}")
