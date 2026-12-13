# Agent Instructions — Neketek Hardcore Health Rebalance

## Why `.agent/scripts/` Exists
All reusable build, extraction, validation, and calculation scripts for this mod live inside `.agent/scripts/` and are **committed directly to Git** so the mod stays reproducible across sessions without relying on temporary scratch folders.

## How to Work With `.agent/scripts/`
1. **Inspect first:** Before writing any new script, list `.agent/scripts/` and read the top-of-file docstrings to reuse or extend existing tools.
2. **Save new reusable scripts here:** Whenever you need to create a new builder, validator, extractor, or balance calculator, save it inside `.agent/scripts/` — never in scratch/tmp.
3. **Standardized top-of-file docstring (required):** Every `.py` file in `.agent/scripts/` must start with a short, agent-optimized header:
   ```python
   """
   Purpose: <one-line description of what the script does>
   Prereqs: <required caches, env vars, or None>
   Outputs: <files created/modified or stdout>
   Usage:   python .agent/scripts/<script_name>.py [args]
   """
   ```
4. **Keep paths portable:** Resolve the mod root with `Path(__file__).resolve().parents[2]`, store temporary binary ESM caches in `Path(__file__).resolve().parent / ".cache"`, and read game ESMs via `os.environ.get("FO4_DATA_DIR", r"D:\Modding\StockGame\Fallout 4\Data")`.
5. **Commit scripts, ignore caches only:** Never add `.agent/scripts/*.py` to `.gitignore`. Only `.agent/scripts/.cache/`, `__pycache__/`, and `*.pyc` are ignored.
6. **Validate after every edit:** Always run `python .agent/scripts/validate_nhhr.py` after changing any INI or rebuilding any ESP.

## Mod-Specific Invariants
- Keep `NHHR_Races.ini` and `NHHR_NPCs.ini` in sync (every race normalized in `NHHR_NPCs.ini` must have its innate Health/DR/ER zeroed in `NHHR_Races.ini`, and Player `00000007` must stay the last rule in `NHHR_NPCs.ini`).
- All ESPs must remain ESL-flagged (`0x0200`), HEDR `0.95`, zero `NPC_` edits, zero Papyrus scripts, and tracked via **Git LFS** (`.gitattributes`).
- Keep the Game Configuration Menu (GCM) potential incompatibility note in `README.txt` and `NEXUS_DESCRIPTION.bbcode.txt`.
- **Release Changelog Policy:** Whenever creating/packaging a new version, save a plain-text, Nexus-ready changelog in `changelogs/<ModName>_<version>.changelog.txt` (e.g. `changelogs/Neketek Hardcore Health Rebalance_1.2.0.changelog.txt`) and commit it to Git to preserve release history (`scripts/package.py` uses an allowlist so `changelogs/` is never packed into release zips).
- **Nexus Description Policy (https://www.nexusmods.com/fallout4/mods/112502):** Do **NOT** modify `NEXUS_DESCRIPTION.bbcode.txt` automatically when making mod changes — only edit it when the user explicitly asks.
