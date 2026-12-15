# Agent Instructions — Neketek Hardcore Fallout Overhaul (Monorepo)

## Repository Layout
This monorepo (`NeketekHardcoreFalloutOverhaul`) unifies all three mods in Neketek's Fallout 4 hardcore combat overhaul suite:
- `mods/NeketekHardcoreHealthRebalance/` (`NHHR`, Nexus [#112502](https://www.nexusmods.com/fallout4/mods/112502))
- `mods/NeketekHardcoreWeaponRebalance/` (`NHWR`, Nexus [#112504](https://www.nexusmods.com/fallout4/mods/112504))
- `mods/NeketekHardcoreWeaponRebalancePatches/` (`NHWRP`, Nexus [#112508](https://www.nexusmods.com/fallout4/mods/112508))

Shared code and tooling live at the monorepo root:
- `src/common/` — shared RobCo renderer core (`robco.py`), mod path discovery (`paths.py`), ammo KE curve (`ammo.py`), armor tagging (`armor.py`), and manifest packaging / safe local MO2 deployment (`packaging.py`).
- `scripts/` — `render_all.py`, `package.py`, `deploy_local.py`.
- `deploy.yml` — local MO2 mods root (`../mods`) and preserved filenames (`meta.ini`).
- `.agent/scripts/` — committed ESP builders, ESM extractors, validators, and balance calculators (`fo4_dmg_calc.py`, `nhhr/`, `nhwr/`, `nhwrp/`, plus gitignored `.cache/`).

## RobCo Patcher Template, Config, Packaging & Local Deploy Workflow (`uv`)
- **Single root `uv` environment:** Run all commands from the monorepo root (`uv sync`, `uv run ...`). Root `src/` is installed editably via `hatchling`, so `from src.common... import ...` works from any script with no `sys.path` hacks.
- **Mirrored 1:1 layout per mod:** Every RobCo patch at `mods/<ModSlug>/F4SE/Plugins/RobCo_Patcher/<rel>.ini` is rendered from `mods/<ModSlug>/src/configs/<rel>.yml` + `mods/<ModSlug>/src/templates/<rel>.j2` via `mods/<ModSlug>/src/renderers/<rel>.py`. (`F4SE/Plugins/DirectHit.ini` in NHWR is a static F4SE DLL config.)
- **Never edit rendered `.ini` files directly:** Treat all `F4SE/Plugins/RobCo_Patcher/**/*.ini` files as generated artifacts (still tracked in Git for diff review and `--check`).
- **Do not modify `src/templates/**/*.j2` unless structurally necessary:** For all balance/value tweaks, modify **only** `mods/<ModSlug>/src/configs/**/*.yml`. Never hardcode numeric balance values inside `.j2` templates — keep all balance numbers and formulas in configs or `src/compute/` scripts, and keep per-entry comments concise (no per-entry calculation math).
- **Always comment raw FormIDs in YAML configs:** Every `Plugin|FormID` entry in `src/configs/**/*.yml` (especially exclusions, keywords, races, and weapons) must carry an inline `# <EDID> (<Name>)` comment.
- **Render & check:**
  - `uv run scripts/render_all.py` (all 3 mods) or `--mod NHHR|NHWR|NHWRP` / `--only <stem>`
  - `uv run scripts/render_all.py --check`
- **Packaging (`mods/<ModSlug>/package.yml`):** `scripts/package.py` packages strictly the explicit file list in each mod's `package.yml` into `dist/<mod_name>[-v<version>].zip`. Whenever adding or renaming an INI/ESP, update that mod's `package.yml`.
- **Local MO2 debug deployment (`scripts/deploy_local.py`):** Renders, packages into `dist/`, clears the target MO2 mod directory (`../mods/<mod_name>/`, preserving `meta.ini`), and unzips the clean package into it. Use `--dry-run` to preview or `--mod <alias>` to deploy a single mod.
- **Code formatting & linting (`ruff`):** After creating or editing any non-agent Python script (`src/`, `scripts/`, `mods/*/src/`), always run `uv run ruff check` and `uv run ruff format --check` (`line-length = 120`, `.agent` excluded).

## Working With `.agent/scripts/`
1. **Inspect first:** Reuse or extend existing scripts under `.agent/scripts/` (`fo4_dmg_calc.py`, `nhhr/`, `nhwr/`, `nhwrp/`) before writing new ones.
2. **Save reusable scripts here:** Put new builders, validators, extractors, or calculators in `.agent/scripts/<mod_alias>/` (or `.agent/scripts/` if cross-mod) — never in scratch/tmp.
3. **Standardized top-of-file docstring (required):** Every `.py` file in `.agent/scripts/` must start with `Purpose:`, `Prereqs:`, `Outputs:`, and `Usage:`.
4. **Portable paths:** Resolve `REPO_ROOT = Path(__file__).resolve().parents[3]` (from `.agent/scripts/<alias>/`), `MOD_DIR = REPO_ROOT / "mods" / "<ModSlug>"`, shared binary ESM caches in `REPO_ROOT / ".agent" / "scripts" / ".cache"`, and game ESMs via `os.environ.get("FO4_DATA_DIR", r"D:\Modding\StockGame\Fallout 4\Data")`.
5. **Commit scripts, ignore caches only:** Only `.agent/scripts/.cache/`, `__pycache__/`, and `*.pyc` are gitignored.
6. **Validate after every edit:**
   - `uv run .agent/scripts/nhhr/validate_nhhr.py`
   - `uv run .agent/scripts/nhwr/validate_nhwr.py`
   - `uv run .agent/scripts/nhwr/verify_perks_esp.py`
   - `uv run .agent/scripts/nhwrp/validate_patches.py`

## Cross-Mod & Per-Mod Invariants
- **RobCo Patcher rules:** Never combine two positive `filterBy*` keys on a single Weapon INI line (`RobCo_Patcher.dll` evaluates them as `OR`, not `AND`). Use 3-digit local FormIDs (`00000XXX`) for ESL-flagged plugins and 6-digit (`00XXXXXX`) for full ESP/ESMs. Keep ammo INI comments/tables strictly `KE (J) -> Ammo Damage` only.
- **ESLs & Git LFS:** All ESPs must remain ESL-flagged (`0x0200`), HEDR `0.95`, zero `NPC_` edits, zero Papyrus scripts, and tracked via **Git LFS** (`.gitattributes`).
- **Health Rebalance (`NHHR`):** Keep `race/NHHR/races.yml` and `npc/NHHR/npcs.yml` in sync (every normalized race must be zeroed in `races.ini`, and Player `00000007` must stay the last rule in `npcs.ini`). Preserve the GCM potential incompatibility note in `README.txt` and `NEXUS_DESCRIPTION.bbcode.txt`.
- **Weapon Rebalance (`NHWR`):** Pure Vanilla + DLC only — never reference third-party plugins here; put all third-party compatibility patches in `NeketekHardcoreWeaponRebalancePatches`.
- **Weapon Rebalance Patches (`NHWRP`):** Zero ESPs / zero hard masters — pure RobCo Patcher INIs grouped by mod author.
- **Release Changelog Policy:** Whenever creating/packaging a new version, save a plain-text, Nexus-ready changelog in `mods/<ModSlug>/changelogs/<ModName>_<version>.changelog.txt` and present it to the user in a plain-text code block.
- **Nexus Description Policy:** Do **NOT** modify `mods/<ModSlug>/NEXUS_DESCRIPTION.bbcode.txt` automatically when making mod changes — only edit it when the user explicitly asks.
