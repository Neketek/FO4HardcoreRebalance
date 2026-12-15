# Neketek Hardcore Fallout Overhaul

Unified source monorepo for Neketek's Fallout 4 hardcore combat overhaul suite — powered by [RobCo Patcher](https://www.nexusmods.com/fallout4/mods/69798), [DirectHit](https://www.nexusmods.com/fallout4/mods/75098), and Jinja2-rendered YAML patch configs.

## Mods Included

| Alias | Mod | Scope | Nexus |
|:-----:|-----|-------|-------|
| **NHHR** | `mods/NeketekHardcoreHealthRebalance` | Normalized human & creature health, level-scaled DR/ER, Power Armor piece health, and core GMST/perk ESLs | [Nexus #112502](https://www.nexusmods.com/fallout4/mods/112502) |
| **NHWR** | `mods/NeketekHardcoreWeaponRebalance` | Kinetic-energy ammo scaling, DirectHit-calibrated melee/explosives/creatures, recoil, and perk overhauls (Vanilla + DLC only) | [Nexus #112504](https://www.nexusmods.com/fallout4/mods/112504) |
| **NHWRP** | `mods/NeketekHardcoreWeaponRebalancePatches` | Pure RobCo Patcher compatibility patches for third-party weapon, ammo, and throwable mods (zero ESPs / zero hard masters) | [Nexus #112508](https://www.nexusmods.com/fallout4/mods/112508) |

## Repository Structure

```text
├── balance.yml          # Shared combat balance anchors (470 HP, 165 DR, DirectHit curve)
├── deploy.yml           # Local MO2 deployment target configuration
├── mods/                # Per-mod YAML configs, Jinja2 templates, renderers, compute scripts, ESLs & packages
├── scripts/             # render_all.py, package.py, deploy_local.py
└── src/common/          # Shared RobCo renderer, balance math, ammo/armor/explosive formulas & packager
```

## Development Quick Start

Requires **Python 3.12+**, **[uv](https://docs.astral.sh/uv/)**, and **Git LFS** (all `.esp` plugins are tracked via LFS).

```powershell
# Pull LFS binaries and install dependencies
git lfs pull
uv sync

# Render all RobCo Patcher INIs from YAML configs and verify clean sync
uv run scripts/render_all.py
uv run scripts/render_all.py --check

# Lint & format check
uv run ruff check
uv run ruff format --check

# Build release zip archives into dist/
uv run scripts/package.py --mod NHHR --version 1.4.0

# Render, package, and deploy cleanly to local MO2 folders (see deploy.yml)
uv run scripts/deploy_local.py
```

## License

Licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE).
