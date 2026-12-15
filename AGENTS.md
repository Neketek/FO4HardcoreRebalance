# Neketek Hardcore Fallout Overhaul — Project Rules

## Monorepo Layout & Environment
- This monorepo unifies three Fallout 4 mods:
  - `NHHR`: `mods/NeketekHardcoreHealthRebalance/` (Nexus #112502)
  - `NHWR`: `mods/NeketekHardcoreWeaponRebalance/` (Nexus #112504)
  - `NHWRP`: `mods/NeketekHardcoreWeaponRebalancePatches/` (Nexus #112508)
- Shared modules live in `src/common/` (`paths.py`, `robco.py`, `balance.py`, `ammo.py`, `armor.py`, `explosives.py`, `packaging.py`), root orchestration scripts in `scripts/` (`render_all.py`, `package.py`, `deploy_local.py`), shared balance anchors in `balance.yml`, and local MO2 deploy config in `deploy.yml`.
- Always use the single root `uv` environment (`uv run ...` from the monorepo root). `src/` is installed editably via `hatchling` — never add `sys.path` hacks.

## Strict Mod Separation
- **NHWR is strictly Vanilla + DLC only:** Never reference third-party plugins in `NHWR`. All third-party compatibility patches belong in `NHWRP` (pure RobCo INIs, zero ESPs, zero hard masters).
- **Never mix mods in compute or patch configs:** Each mod owns its own `*.compute.config.yml` and RobCo YAML configs independently.

## RobCo Config, Template & Comment Hygiene
- **Never edit rendered `.ini` files directly:** Every `F4SE/Plugins/RobCo_Patcher/<rel>.ini` is generated from `src/configs/<rel>.yml` + `src/templates/<rel>.j2` via `src/renderers/<rel>.py`. Edit the YAML config and run `uv run scripts/render_all.py`. (`F4SE/Plugins/DirectHit.ini` is the only static F4SE INI.)
- **No hardcoded balance numbers in `.j2` templates:** Keep all balance values and formulas in configs or `src/compute/` scripts. Only modify `.j2` templates for structural changes.
- **No per-entry math in comments/notes:** State a formula once if needed, then set clean values — never write step-by-step arithmetic derivations on individual YAML/INI entries.
- **Always comment raw FormIDs:** Every `Plugin|FormID` in `src/configs/**/*.yml` (exclusions, keywords, races, weapons, etc.) must include an inline `# <EDID> (<Name>)` comment.
- **Group paired entries in one YAML:** When a creature/entity needs coordinated weapon and NPC patches (e.g., unarmed creatures), keep them grouped in one YAML config (`creature_melee_attack.yml`) and let renderers extract their respective sections.
- **Ammo INI tables:** Keep ammo comments/tables strictly `KE (J) -> Ammo Damage` only.

## Balance Anchors & Compute Architecture
- Shared balance anchors (`human_health_max`, `max_dr`, `damage_factor`, `scaling_exp`, `max_coeff`, `round_step`, `frag_hp_rel`) live in root `balance.yml` and are loaded via `src/common/balance.py`.
- Per-mod compute relation configs live flat in `mods/<ModSlug>/src/configs/*.compute.config.yml` and feed `mods/<ModSlug>/src/compute/*.py`.
- Round computed final balance values up to multiples of `round_step` (`5`) using `src.common.balance.round_value`.
- Balance NPC/enemy damage against `human_health_max` and `max_dr` (Assault Marine / Heavy Metal chest ×3 DirectHit, without Toughness/Refractor). Balance explosives and creatures on a perkless basis; balance armed humanoids using dedicated NPC perks (never reuse player perks with player-specific side effects).

## Code Quality & `.agent/scripts/`
- **Always run Ruff on non-agent Python edits:** After creating or editing any Python file under `src/`, `scripts/`, or `mods/*/src/`, run `uv run ruff check` and `uv run ruff format --check` (`line-length = 120`, `.agent` excluded).
- **Reusable helper scripts:** Save ESP builders, ESM extractors, validators, and calculators in `.agent/scripts/<mod_alias>/` (or `.agent/scripts/` if cross-mod) — never in scratch/tmp. Every script must start with a docstring containing `Purpose:`, `Prereqs:`, `Outputs:`, and `Usage:`, and resolve paths via `REPO_ROOT = Path(__file__).resolve().parents[3]` and `os.environ.get("FO4_DATA_DIR", r"D:\Modding\StockGame\Fallout 4\Data")`. Only `.agent/scripts/.cache/`, `__pycache__/`, and `*.pyc` are gitignored.

## ESPs, Packaging, Changelogs & Nexus Descriptions
- **ESLs & Git LFS:** All `.esp` files must stay ESL-flagged (`0x0200`), HEDR `0.95`, zero `NPC_` edits, zero Papyrus scripts, and tracked via Git LFS (`.gitattributes`).
- **Packaging (`mods/<ModSlug>/package.yml`):** Supports explicit paths and glob patterns (`src/common/packaging.py`). Update `package.yml` whenever adding or renaming shipped files.
- **Release Changelog Policy:** Save plain-text, Nexus-ready changelogs to `mods/<ModSlug>/changelogs/<ModName>_<version>.changelog.txt` and present the changelog to the user in a plain-text code block.
- **Nexus Description Policy:** Never modify `mods/<ModSlug>/NEXUS_DESCRIPTION.bbcode.txt` automatically — only edit it when explicitly requested.
- **NHHR Coupling:** Keep `race/NHHR/races.yml` and `npc/NHHR/npcs.yml` in sync (every normalized race zeroed in `races.ini`, Player `00000007` last in `npcs.ini`) and preserve the GCM incompatibility note in `README.txt` and `NEXUS_DESCRIPTION.bbcode.txt`.
