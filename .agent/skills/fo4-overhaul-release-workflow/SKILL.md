---
name: fo4-overhaul-release-workflow
description: >-
  Runbook for regenerating compute tables, rendering RobCo patches, building ESL plugins from configs,
  linting with Ruff, running mod validators, deploying cleanly to local MO2 folders, and packaging versioned
  release zips and changelogs for NHHR, NHWR, and NHWRP. Use when building, verifying,
  deploying, or releasing any mod in NeketekHardcoreFalloutOverhaul.
---

# Neketek Hardcore Fallout Overhaul — Build, Validate & Release Workflow

Run all commands from the monorepo root (`NeketekHardcoreFalloutOverhaul/`), or pass `uv --directory NeketekHardcoreFalloutOverhaul ...` from the parent workspace.

## 1. Recompute Balance Tables (when `balance.yml` or `*.compute.config.yml` changed)
Run the active compute scripts to inspect tables and verify numbers before updating RobCo YAML configs:
- `NHHR` health table: `uv run python mods/NeketekHardcoreHealthRebalance/src/compute/health_table.py`
- `NHWR` creature melee: `uv run python mods/NeketekHardcoreWeaponRebalance/src/compute/creature_melee.py`
- *(Legacy disabled v1.x compute scripts kept archived: `NHWR/src/compute/{melee_weapons,explosives}.py`, `NHWRP/src/compute/explosives.py`.)*

## 2. Render RobCo Patches & Mod Docs & Verify Clean Sync
```powershell
uv run scripts/render_all.py
uv run scripts/render_all.py --check
uv run scripts/render_docs.py
uv run scripts/render_docs.py --check
```
Target a single mod or file when iterating:
```powershell
uv run scripts/render_all.py --mod NHWR
uv run scripts/render_all.py --mod NHWR --only melee
uv run scripts/render_docs.py --mod NHWR
```
Edit `authors_note.yml` or `mods/<ModSlug>/src/configs/docs.yml` (never `README.txt` or `NEXUS_DESCRIPTION.bbcode.txt` by hand), then run `uv run scripts/render_docs.py` to keep both files 1-to-1 in sync.

## 3. Build ESL Plugins from Configs
All `.esp` files are generated; edit `mods/<ModSlug>/src/configs/esp/<Name>.yml` (values) or `mods/<ModSlug>/src/esp/<Name>.py` (structure), then rebuild. Plugins that transform vanilla records read the game install on demand (`FO4_DATA_DIR`; run those commands with network/outside-sandbox file access if the sandbox blocks the game folder).
```powershell
uv run scripts/build_esps.py                      # all mods
uv run scripts/build_esps.py --mod NHHR           # one mod
uv run scripts/build_esps.py --only NHWR_Opt_Vehicles
uv run scripts/build_esps.py --check              # byte-compare with committed ESPs (must be [OK] unless you changed values)
uv run scripts/build_esps.py --refresh-cache      # clear .cache/vanilla/ and re-parse installed ESMs
```

## 4. Lint & Format Check (Required after any Python or C++ edit)
```powershell
uv run ruff check
uv run ruff format --check
uv run scripts/format_cpp.py --check
```

## 5. Run All Validators
```powershell
uv run analysis/validate/validate_nhhr.py
uv run analysis/validate/validate_nhwr.py
uv run analysis/validate/validate_patches.py
uv run analysis/validate/verify_esps.py
uv run analysis/validate/verify_vanilla_forms.py
```

## 6. Deploy to Local MO2 Folders (Debug / Playtest)
`scripts/deploy_local.py` renders INIs, builds ESPs, renders mod docs, packages into `dist/`, clears each target folder under `../mods/` (preserving `meta.ini` per `deploy.yml`), and extracts the clean package (`--no-render` / `--no-esp` / `--no-docs` skip steps; `--dry-run` performs read-only `--check` passes without modifying workspace or MO2 files):
```powershell
uv run scripts/deploy_local.py --dry-run
uv run scripts/deploy_local.py
# Or single mod:
uv run scripts/deploy_local.py --mod NHWR
```

## 7. Package Release Zips, Changelogs & Nexus Descriptions
All three mods (`NHHR`, `NHWR`, `NHWRP`) share a single release version `<ver>`, while keeping separate per-mod changelogs and Nexus descriptions.
1. Update `authors_note.yml` / each mod's `mods/<ModSlug>/src/configs/docs.yml` as needed and run `uv run scripts/render_docs.py` to regenerate `README.txt` and `NEXUS_DESCRIPTION.bbcode.txt` 1-to-1.
2. Create each mod's `mods/<ModSlug>/changelogs/<ModName>_<ver>.changelog.txt` (plain text, Nexus-ready, compressed and high-level with **Update Instructions** first; separate sections, subsections, and bullets with blank lines so there are no dense walls of text; do not duplicate exact numbers, per-rank tables, FormIDs, or entry-point walls already documented in `NEXUS_DESCRIPTION.bbcode.txt` — explicitly refer readers to the mod description for exact value changes and full breakdowns) and show them to the user in plain-text code blocks.
3. Run the unified release script (cleans `dist/` with `--clean`, validates all INIs/ESPs/Ruff/validators, commits, creates annotated tag `v<ver>`, packages all 3 mods + sidecars into `dist/`, and verifies every packaged `.esp` is a real `TES4` binary):
   ```powershell
   uv run scripts/release.py <ver> --clean --dry-run
   uv run scripts/release.py <ver> --clean
   ```
   This writes `<ModName>-v<ver>.zip`, `<ModName>-v<ver>.changelog.txt`, and `<ModName>-v<ver>.description.bbcode.txt` side-by-side in `dist/` for all three mods.
4. Push when ready: `git push` and `git push --tags`.

## Environment Notes (Windows)
- **Git & StockGame ESMs:** On this machine, `git` reads `~/.gitconfig-lego` and ESM extractors read `D:\Modding\StockGame\Fallout 4\Data\*.esm`. Try running sandboxed first; if denied by path permissions, retry the single command with `BypassSandbox: true`.
- **PowerShell 5.1 quoting:** Avoid nested `\"` inside inline `python -c` commands; use single-quoted `%` formatting or a short script file instead.
- **No BOMs:** Never rewrite TOML/YAML with `Set-Content -Encoding utf8` (PS 5.1 adds a UTF-8 BOM that breaks `pyproject.toml`); use the file-edit tools. Editing `pyproject.toml` makes `uv` rebuild the editable install, which needs network access (run that one command outside the sandbox).
