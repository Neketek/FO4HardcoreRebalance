# Agent Instructions — Neketek Hardcore Weapon Rebalance Patches

## Why `.agent/scripts/` Exists
All reusable validation and balance-calculation scripts for this compatibility patch pack live inside `.agent/scripts/` and are **committed directly to Git** so the mod stays reproducible across sessions without relying on temporary scratch folders.

## How to Work With `.agent/scripts/`
1. **Inspect first:** Before writing any new script, list `.agent/scripts/` and read the top-of-file docstrings to reuse or extend existing tools.
2. **Save new reusable scripts here:** Whenever you need to create a new validator, extractor, or caliber/patch generator for third-party mods, save it inside `.agent/scripts/` — never in scratch/tmp.
3. **Standardized top-of-file docstring (required):** Every `.py` file in `.agent/scripts/` must start with a short, agent-optimized header:
   ```python
   """
   Purpose: <one-line description of what the script does>
   Prereqs: <required caches, env vars, or None>
   Outputs: <files created/modified or stdout>
   Usage:   python .agent/scripts/<script_name>.py [args]
   """
   ```
4. **Keep paths portable:** Resolve the mod root with `Path(__file__).resolve().parents[2]` and store temporary caches in `Path(__file__).resolve().parent / ".cache"`.
5. **Commit scripts, ignore caches only:** Never add `.agent/scripts/*.py` to `.gitignore`. Only `.agent/scripts/.cache/`, `__pycache__/`, and `*.pyc` are ignored.
6. **Validate after every edit:** Always run `python .agent/scripts/validate_patches.py` after changing any patch INI.

## RobCo Patcher Template, Config & Packaging Workflow (`uv`)
- **Mirrored 1:1 layout:** Every RobCo patch at `F4SE/Plugins/RobCo_Patcher/<rel>.ini` is rendered from `src/configs/<rel>.yml` + `src/templates/<rel>.j2` via `src/renderers/<rel>.py`.
- **Never edit rendered `.ini` files directly:** Always treat `F4SE/Plugins/RobCo_Patcher/**/*.ini` as generated build artifacts (still committed to Git for MO2).
- **Do not modify `src/templates/**/*.j2` unless necessary:** Only edit templates when adding new RobCo syntax or structural mechanics. For all balance/value tweaks, modify **only** `src/configs/**/*.yml`.
- **Always comment raw FormIDs in YAML configs:** Every `Plugin|FormID` entry in `src/configs/**/*.yml` (especially exclusions, keywords, and mod FormIDs) must carry an inline `# <EDID> (<Name>)` comment so intent stays readable.
- **Render & validate after config edits:** Run `uv run scripts/render_all.py`, verify with `uv run scripts/render_all.py --check`, then run `uv run .agent/scripts/validate_patches.py`.
- **Packaging (`config/package.yml`):** `scripts/package.py` packages strictly the explicit file list in `config/package.yml`. Whenever adding or renaming a patch INI, update `config/package.yml`, then run `uv run scripts/package.py <version>`.
- **Code formatting & linting (`ruff`):** After generating or editing any non-agent Python script (`src/`, `scripts/`), always run `uv run ruff check` and `uv run ruff format --check` (`line-length = 120`, `.agent` excluded).

## Mod-Specific Invariants
- **Zero ESPs / zero hard masters:** All compatibility patches here are pure RobCo Patcher INIs grouped by mod author (e.g., `NHWRP_Munitions_*.ini`, `NHWRP_DegenerateDak_*.ini`).
- **RobCo Patcher rules:** Never combine two positive `filterBy*` keys on one Weapon INI line (`OR`, not `AND`). Use 3-digit local FormIDs (`00000XXX`) for ESL-flagged plugins and 6-digit (`00XXXXXX`) for full ESP/ESMs. Keep ammo comments/tables strictly `KE (J) -> Ammo Damage` only.
- **Release Changelog Policy:** Whenever creating/packaging a new version, save a plain-text, Nexus-ready changelog in `changelogs/<ModName>_<version>.changelog.txt` (e.g. `changelogs/Neketek Hardcore Weapon Rebalance Patches_1.1.0.changelog.txt`) and commit it to Git to preserve release history (`scripts/package.py` uses an allowlist so `changelogs/` is never packed into release zips).
- **Nexus Description Policy (https://www.nexusmods.com/fallout4/mods/112508):** Do **NOT** modify `NEXUS_DESCRIPTION.bbcode.txt` automatically when making mod changes — only edit it when the user explicitly asks.
