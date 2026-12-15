---
name: fo4-overhaul-release-workflow
description: >-
  Runbook for regenerating compute tables, rendering RobCo patches, linting with Ruff,
  running mod validators, deploying cleanly to local MO2 folders, and packaging versioned
  release zips and changelogs for NHHR, NHWR, and NHWRP. Use when building, verifying,
  deploying, or releasing any mod in NeketekHardcoreFalloutOverhaul.
---

# Neketek Hardcore Fallout Overhaul — Build, Validate & Release Workflow

Run all commands from the monorepo root (`NeketekHardcoreFalloutOverhaul/`), or pass `uv --directory NeketekHardcoreFalloutOverhaul ...` from the parent workspace.

## 1. Recompute Balance Tables (when `balance.yml` or `*.compute.config.yml` changed)
Run the relevant compute scripts to inspect tables and verify numbers before updating RobCo YAML configs:
- `NHHR` health table: `uv run python mods/NeketekHardcoreHealthRebalance/src/compute/health_table.py`
- `NHWR` creature melee: `uv run python mods/NeketekHardcoreWeaponRebalance/src/compute/creature_melee.py`
- `NHWR` melee weapons: `uv run python mods/NeketekHardcoreWeaponRebalance/src/compute/melee_weapons.py`
- `NHWR` explosives: `uv run python mods/NeketekHardcoreWeaponRebalance/src/compute/explosives.py`
- `NHWRP` explosives: `uv run python mods/NeketekHardcoreWeaponRebalancePatches/src/compute/explosives.py`

## 2. Render RobCo Patches & Verify Clean Sync
```powershell
uv run scripts/render_all.py
uv run scripts/render_all.py --check
```
Target a single mod or file when iterating:
```powershell
uv run scripts/render_all.py --mod NHWR
uv run scripts/render_all.py --mod NHWR --only melee
```

## 3. Lint & Format Check (Required after any non-agent Python edit)
```powershell
uv run ruff check
uv run ruff format --check
```

## 4. Run All Mod Validators
```powershell
uv run .agent/scripts/nhhr/validate_nhhr.py
uv run .agent/scripts/nhwr/validate_nhwr.py
uv run .agent/scripts/nhwr/verify_perks_esp.py
uv run .agent/scripts/nhwrp/validate_patches.py
```

## 5. Deploy to Local MO2 Folders (Debug / Playtest)
`scripts/deploy_local.py` renders, packages into `dist/`, clears each target folder under `../mods/` (preserving `meta.ini` per `deploy.yml`), and extracts the clean package:
```powershell
uv run scripts/deploy_local.py --dry-run
uv run scripts/deploy_local.py
# Or single mod:
uv run scripts/deploy_local.py --mod NHWR
```

## 6. Package Release Zips & Changelogs
1. Update/create `mods/<ModSlug>/changelogs/<ModName>_<version>.changelog.txt` (plain text, Nexus-ready) and show it to the user in a plain-text code block.
2. Build versioned archives in `dist/`:
   ```powershell
   uv run scripts/package.py --mod NHHR --version <ver>
   uv run scripts/package.py --mod NHWR --version <ver>
   uv run scripts/package.py --mod NHWRP --version <ver>
   ```
3. Verify each archive contains only the intended files defined in `mods/<ModSlug>/package.yml` (globs expanded) and that any `.esp` files are full binary `TES4` files (not Git LFS pointers).

## Environment Notes (Windows)
- **Git & StockGame ESMs:** On this machine, `git` reads `~/.gitconfig-lego` and ESM extractors read `D:\Modding\StockGame\Fallout 4\Data\*.esm`. Try running sandboxed first; if denied by path permissions, retry the single command with `BypassSandbox: true`.
- **PowerShell 5.1 quoting:** Avoid nested `\"` inside inline `python -c` commands; use single-quoted `%` formatting or a short script file instead.
