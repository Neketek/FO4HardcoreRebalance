# Neketek Hardcore Fallout Overhaul

Unified source monorepo for Neketek's Fallout 4 hardcore combat overhaul suite — powered by [RobCo Patcher](https://www.nexusmods.com/fallout4/mods/69798), CommonLibF4 F4SE C++ (`NDTR`), config-driven ESL builders, and Jinja2-rendered YAML patch configs.

## Mods Included

| Alias | Mod | Scope | Nexus |
|:-----:|-----|-------|-------|
| **NHHR** | `mods/NeketekHardcoreHealthRebalance` | Normalized human & creature health (`120–160 HP`), vanilla-curve summed-armor DR/ER tiers, and core GMST/perk ESLs | [Nexus #112502](https://www.nexusmods.com/fallout4/mods/112502) |
| **NHWR** | `mods/NeketekHardcoreWeaponRebalance` | Vanilla-scale (`1×`) kinetic-energy ammo, Laser/Plasma, creature/robot, shotgun spread, vehicle durability, and perk overhauls (Vanilla + DLC only) | [Nexus #112504](https://www.nexusmods.com/fallout4/mods/112504) |
| **NHWRP** | `mods/NeketekHardcoreWeaponRebalancePatches` | Pure RobCo Patcher compatibility patches for third-party ammo, energy, shotgun AimModel, and armored outfit mods (zero ESPs / zero hard masters) | [Nexus #112508](https://www.nexusmods.com/fallout4/mods/112508) |
| **NDTR** | `mods/NeketekDamageThresholdRebalance` | **[Archived — On Hold]** Potential standalone optional addon (CommonLibF4 F4SE plugin: FNV-style DT, locational armor, PA negation; tested on Steam OG only — see `ARCHIVED.md` for missing `NHHR`/`NHWR` overrides) | — |

## Repository Structure

```text
├── balance.yml          # Shared combat balance anchors (160 HP, 55 DR, 1x vanilla scale)
├── deploy.yml           # Local MO2 deployment target configuration
├── analysis/            # extract/ decompile/ balance/ validate/ - game-data inspection, calculators & validators
├── mods/                # Per-mod YAML configs, Jinja2 templates, renderers, compute scripts, ESP builders, C++ source & packages
│   └── <Mod>/src/       # configs/ (YAML values), templates/, renderers/, compute/, esp/ (or C++ for NDTR)
├── scripts/             # render_all.py, build_esps.py, format_cpp.py, package.py, deploy_local.py, release.py
└── src/common/          # Shared RobCo renderer, ESP builder framework, balance math, formulas & packager
```

## Development Quick Start

Requires **Python 3.12+**, **[uv](https://docs.astral.sh/uv/)**, **Git LFS** (all `.esp` plugins are tracked via LFS), a **Fallout 4 install** (`FO4_DATA_DIR`) to rebuild plugins that transform vanilla records, and **CMake + MSVC + vcpkg** to build `NDTR`.

```powershell
# Pull LFS binaries and install dependencies
git lfs pull
uv sync

# Render all RobCo Patcher INIs from YAML configs and verify clean sync
uv run scripts/render_all.py
uv run scripts/render_all.py --check

# Rebuild the ESL plugins from their YAML configs (values) + builders (structure); --check compares bytes
uv run scripts/build_esps.py
uv run scripts/build_esps.py --check

# Lint & format check (Python + C++)
uv run ruff check
uv run ruff format --check
uv run scripts/format_cpp.py --check

# Render, build ESPs, package, and deploy cleanly to local MO2 folders (see deploy.yml)
uv run scripts/deploy_local.py

# Preview or execute a unified versioned release (validates, commits, tags, packages dist/ zips + sidecars)
uv run scripts/release.py 2.0.0 --dry-run
uv run scripts/release.py 2.0.0
```

## License

Licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE).
