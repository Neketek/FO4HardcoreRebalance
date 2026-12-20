# Neketek Hardcore Fallout Overhaul

Source monorepo for Neketek's Fallout 4 hardcore combat overhaul suite — config-driven [RobCo Patcher](https://www.nexusmods.com/fallout4/mods/69798) INIs, binary ESL plugin builders, and 1-to-1 rendered documentation.

## Goals

1. Develop solid Fallout 4 mods tailored to what I personally enjoy playing.
2. Test the capabilities of agentic/semantic programming and learn new workflows in this direction.

## Mods

See each mod's dedicated `README.txt` for gameplay details, installation, and balance tables:

| Alias | Directory | Docs | Nexus |
|:-----:|-----------|------|-------|
| **NHHR** | `mods/NeketekHardcoreHealthRebalance` | [README.txt](mods/NeketekHardcoreHealthRebalance/README.txt) | [Nexus #112502](https://www.nexusmods.com/fallout4/mods/112502) |
| **NHWR** | `mods/NeketekHardcoreWeaponRebalance` | [README.txt](mods/NeketekHardcoreWeaponRebalance/README.txt) | [Nexus #112504](https://www.nexusmods.com/fallout4/mods/112504) |
| **NHWRP** | `mods/NeketekHardcoreWeaponRebalancePatches` | [README.txt](mods/NeketekHardcoreWeaponRebalancePatches/README.txt) | [Nexus #112508](https://www.nexusmods.com/fallout4/mods/112508) |
| **NDTR** | `mods/NeketekDamageThresholdRebalance` | [ARCHIVED.md](mods/NeketekDamageThresholdRebalance/ARCHIVED.md) *(On Hold)* | — |

## Concepts & Structure

- **Data-driven configs:** Shared combat anchors live in `balance.yml`; shared author messaging lives in `authors_note.yml`; every mod owns its own YAML configs under `mods/<Mod>/src/configs/`.
- **Mirrored RobCo renderers:** Every `F4SE/Plugins/RobCo_Patcher/<rel>.ini` is rendered from `src/configs/<rel>.yml` + `src/templates/<rel>.j2` via `src/renderers/<rel>.py` (`--check` verifies zero drift).
- **Config-driven ESL builders:** Every shipped `.esp` (ESL-flagged, zero NPC edits, zero scripts, Git LFS) is built from `src/configs/esp/<Name>.yml` + `src/esp/<Name>.py`, reading vanilla payloads on demand from `FO4_DATA_DIR`.
- **1-to-1 docs pipeline:** `README.txt` and `NEXUS_DESCRIPTION.bbcode.txt` are rendered together from `src/configs/docs.yml`, live mod configs (`src/docs_context.py`), and shared templates in `src/templates/docs/`.

```text
├── balance.yml          # Shared balance anchors (human HP bounds, ammo formula, weapon base)
├── authors_note.yml     # Shared Author's Note and repo URL rendered into mod docs
├── deploy.yml           # Local MO2 deployment target
├── analysis/            # extract/, decompile/, balance/, validate/ tooling
├── mods/<Mod>/src/      # configs/, templates/, renderers/, compute/, esp/, docs_context.py
├── scripts/             # render_all.py, render_docs.py, build_esps.py, deploy_local.py, release.py
└── src/                 # Shared common/ framework and shared templates/docs/
```

## Quick Start

Requires **Python 3.12+**, **[uv](https://docs.astral.sh/uv/)**, **Git LFS**, and a **Fallout 4 install** (`FO4_DATA_DIR`) when rebuilding ESLs from vanilla records.

```powershell
git lfs pull; uv sync
uv run scripts/render_all.py --check    # Verify RobCo Patcher INIs
uv run scripts/render_docs.py --check   # Verify README.txt & Nexus BBCode descriptions
uv run scripts/build_esps.py --check    # Byte-verify ESL plugins against configs
uv run ruff check; uv run ruff format --check
uv run scripts/deploy_local.py          # Build, package & deploy active mods to MO2
uv run scripts/release.py 2.0.0 --dry-run
```

## License

Licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE).
