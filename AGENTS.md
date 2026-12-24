# Neketek Hardcore Fallout Overhaul — Project Rules

## Monorepo Layout & Environment
- This monorepo unifies four Fallout 4 mods:
  - `NHHR`: `mods/NeketekHardcoreHealthRebalance/` (Nexus #112502)
  - `NHWR`: `mods/NeketekHardcoreWeaponRebalance/` (Nexus #112504)
  - `NHWRP`: `mods/NeketekHardcoreWeaponRebalancePatches/` (Nexus #112508)
  - `NDTR`: `mods/NeketekDamageThresholdRebalance/` (**ARCHIVED / On Hold** — CommonLibF4 F4SE C++ plugin + INI)
- **Archived `NDTR` Addon Rule:** Base `NHHR`, `NHWR`, and `NHWRP` are balanced for Fallout 4's vanilla damage curve (`0.15 / 0.365`) with summed global armor. `NDTR` is shelved; at best it will later become an optional addon shipping its own override configs & ESPs for `NHHR` and `NHWR`. **Do not create those override files while `NDTR` is archived** — instead, track all missing overrides in `mods/NeketekDamageThresholdRebalance/ARCHIVED.md` and keep the user informed whenever `NHHR`/`NHWR` changes add to or affect the missing overrides list (or if the user considers re-enabling `NDTR`).
- Shared modules live in `src/common/` (`paths.py`, `robco.py`, `balance.py`, `ammo.py`, `weapons.py`, `armor.py`, `explosives.py`, `packaging.py`, plus the ESP framework `esp.py`, `esp_constants.py`, `esp_gmst.py`, `esp_perks.py`, `esp_spells.py`, `vanilla.py`, `strings.py`), root orchestration scripts in `scripts/` (`render_all.py`, `build_esps.py`, `format_cpp.py`, `package.py`, `deploy_local.py`, `release.py`), analysis tooling in `analysis/`, shared balance anchors in `balance.yml`, and local MO2 deploy config in `deploy.yml`.
- Always use the single root `uv` environment (`uv run ...` from the monorepo root). `src/` is installed editably via `hatchling` — never add `sys.path` hacks.

## Strict Mod Separation
- **NHWR is strictly Vanilla + DLC only:** Never reference third-party plugins in `NHWR`. All third-party compatibility patches belong in `NHWRP` (pure RobCo INIs, zero ESPs, zero hard masters).
- **Late-loader RobCo patches (`z_` prefix):** For RobCo patches where load order matters (overriding records also targeted by another INI — primarily in separate patch modules like `NHWRP` overriding `weapon/NHWR/weapons.ini`), place them in a `z_`-prefixed directory (e.g., `weapon/z_NHWRP/<normal_name>.ini`) or give the INI a `z_`-prefixed filename so RobCo Patcher always loads them last. Patches without load-order conflicts (e.g., `ammo/NHWRP/`, `aimModel/NHWRP/`, `armor/NHWRP/`) do not need a `z_` prefix.
- **Never mix mods in compute or patch configs:** Each mod owns its own `*.compute.config.yml` and RobCo YAML configs independently.

## RobCo Config, Template & Comment Hygiene
- **Never edit rendered `.ini` files directly:** Every `F4SE/Plugins/RobCo_Patcher/<rel>.ini` is generated from `src/configs/<rel>.yml` + `src/templates/<rel>.j2` via `src/renderers/<rel>.py`. Edit the YAML config and run `uv run scripts/render_all.py`. (`F4SE/Plugins/DirectHit.ini` is the only static F4SE INI.)
- **No hardcoded balance numbers in `.j2` templates:** Keep all balance values and formulas in configs or `src/compute/` scripts. Only modify `.j2` templates for structural changes.
- **No per-entry math in comments/notes:** State a formula once if needed, then set clean values — never write step-by-step arithmetic derivations on individual YAML/INI entries.
- **Always comment raw FormIDs:** Every `Plugin|FormID` in `src/configs/**/*.yml` (exclusions, keywords, races, weapons, etc.) must include an inline `# <EDID> (<Name>)` comment.
- **Group paired entries in one YAML:** When a creature/entity needs coordinated weapon and NPC patches (e.g., unarmed creatures), keep them grouped in one YAML config (`creature_melee_attack.yml`) and let renderers extract their respective sections.
- **Ammo INI tables:** Keep ammo comments/tables strictly `KE (J) -> Ammo Damage` only.

## ESP Builders
- **Mirrored trio per plugin (same stem):** every shipped `<Name>.esp` is generated from `mods/<ModSlug>/src/configs/esp/<Name>.yml` (all tunable values: magnitudes, HP, percentages, level requirements, perk names/descriptions, header description) + `mods/<ModSlug>/src/esp/<Name>.py` (structure only: a `Builder(EspBuilder)` subclass on the shared base in `src/common/esp.py`). Tweaking a value means editing the YAML and running `uv run scripts/build_esps.py [--mod X] [--only <Name>]`; edit the `.py` only for structural changes. Never edit `.esp` files by hand.
- **Gate with `--check`:** `uv run scripts/build_esps.py --check` rebuilds in memory and compares bytes with the committed `.esp` files (like `render_all.py --check`). When refactoring a builder, first reproduce the committed bytes exactly, then change values.
- **Raw FormIDs & values:** every raw FormID in `src/configs/esp/*.yml` carries an inline `# <EDID> (<Name>)` comment (`# <EDID>` for constants in builders). Derive shared numbers from `balance.yml` via `src.common.balance` instead of repeating them.
- **No magic constants or hex blobs in ESP code:** put format/engine constants and `VanillaForm` references in `src/common/esp_constants.py` (never inline magic numbers or `bytes.fromhex()` vanilla payload copies). Vanilla payloads (`ALCH`, `ENCH`, `PERK`, `SPEL`, `BPTD`, `MSTT`) are read from the installed game at build time via `src.common.vanilla` / `src.common.strings` (`FO4_DATA_DIR`), cached locally in gitignored `.cache/vanilla/` keyed by `game_fingerprint()` so OG ↔ Next-Gen/AE updates auto-regenerate the cache (use `--refresh-cache` to force). Never commit parsed game data.
- **Verify vanilla FormIDs:** run `uv run analysis/validate/verify_vanilla_forms.py` to check every `VanillaForm` constant, every vanilla FormID in `src/configs/esp/*.yml`, and zero `bytes.fromhex()` regressions.
- **Build process:** `scripts/deploy_local.py` renders INIs, builds ESPs, renders mod docs, packages, then deploys (`--no-render` / `--no-esp` / `--no-docs` to skip steps; `--dry-run` is strictly read-only).

## Balance Anchors & Compute Architecture
- Shared balance anchors (`human_health_max`, `max_dr`, `damage_factor`, `scaling_exp`, `max_coeff`, `round_step`, `frag_hp_rel`) live in root `balance.yml` and are loaded via `src/common/balance.py`.
- Per-mod compute relation configs live flat in `mods/<ModSlug>/src/configs/*.compute.config.yml` and feed `mods/<ModSlug>/src/compute/*.py`.
- Round computed final balance values up to multiples of `round_step` (`5`) using `src.common.balance.round_value`.
- Balance NPC/enemy damage against `human_health_max` and `max_dr` (Assault Marine / Heavy Metal chest ×3 DirectHit, without Toughness/Refractor). Balance explosives and creatures on a perkless basis; balance armed humanoids using dedicated NPC perks (never reuse player perks with player-specific side effects).
- **Player perk philosophy & descriptions:** Remove flat outgoing gun-damage multipliers from player perks (damage comes from caliber/hardware; melee multipliers, explosive multipliers, and trimmed `+1%` magazine bonuses remain allowed; convert survival/companion damage perks into defensive or stealth utility). Keep in-game Perk Chart descriptions concise without parenthetical math derivations (e.g., `+15% damage`, not `+15% damage (2.15x total)`).

## Code Quality & `analysis/`
- **Always run Ruff on Python edits:** After creating or editing any Python file under `src/`, `scripts/`, `analysis/`, or `mods/*/src/` (including `src/esp/`), run `uv run ruff check` and `uv run ruff format --check` (`line-length = 120`).
- **Always run `clang-format` on C++ edits:** After creating or editing any C++ file under `mods/*/src/`, run `uv run scripts/format_cpp.py` (uses root `.clang-format`: `Attach` braces, 120-column limit, 4-space indent) and verify with `uv run scripts/format_cpp.py --check`.
- **Reusable analysis scripts:** Save extractors, record decompilers/dumpers, balance calculators, and validators in `analysis/<category>/` (`extract/`, `decompile/`, `balance/`, `validate/`; add a new category subdirectory when none fits) — never in scratch/tmp. Every script must start with a docstring containing `Purpose:`, `Prereqs:`, `Outputs:`, and `Usage:` (`uv run analysis/<category>/<script>.py`), resolve repo paths via `src.common.paths` and the game via `src.common.vanilla.GAME_DATA_DIR` (`FO4_DATA_DIR`), and print to stdout without saving parsed game data.

## ESPs, Packaging, Changelogs & Nexus Descriptions
- **ESLs & Git LFS:** All `.esp` files must stay ESL-flagged (`0x0200`), HEDR `0.95`, zero `NPC_` edits, zero Papyrus scripts, generated by their builders (see ESP Builders), and tracked via Git LFS (`.gitattributes`).
- **Packaging (`mods/<ModSlug>/package.yml`):** Supports explicit paths and glob patterns (`src/common/packaging.py`). Update `package.yml` whenever adding or renaming shipped files.
- **1-to-1 Mod Documentation (`scripts/render_docs.py`):** Never hand-edit `README.txt` or `NEXUS_DESCRIPTION.bbcode.txt` — edit `authors_note.yml`, `mods/<ModSlug>/src/configs/docs.yml`, or `mods/<ModSlug>/src/docs_context.py` and run `uv run scripts/render_docs.py` (`--check` gated in `scripts/release.py`). Use inline `[font=Courier New]` (never block `[code]`), bullet lists (never wide ASCII tables), and collapsible `[spoiler]` blocks with visible headers (`spoiler:` in `docs.yml`) for large optional technical sections in Nexus BBCode.
- **Commit & Tag Discipline:** Do not commit or tag automatically while iterating on balance or fixes — wait for explicit user approval (deploy/playtest first unless asked to commit).
- **Release Versioning, Git Tagging, Changelogs & Nexus Descriptions:**
  - **Unified version:** All three mods (`NHHR`, `NHWR`, `NHWRP`) share a single monorepo release version, while maintaining separate per-mod changelogs (`mods/<ModSlug>/changelogs/<ModName>_<version>.changelog.txt`) and separate Nexus descriptions (`mods/<ModSlug>/NEXUS_DESCRIPTION.bbcode.txt`).
  - When asked to **package for release**:
    1. Update each mod's `NEXUS_DESCRIPTION.bbcode.txt` and save its plain-text, Nexus-ready changelog to `mods/<ModSlug>/changelogs/<ModName>_<version>.changelog.txt` (put **Update Instructions** at the top, keep changes compressed and high-level without duplicating exact numbers/stat tables/FormIDs already covered in the description — explicitly direct readers to the mod description for exact value changes and full breakdowns — and present the changelogs to the user in plain-text code blocks).
    2. Run `uv run scripts/release.py <version> --clean` (use `--dry-run` to preview), which cleans `dist/`, validates all INIs/ESPs/Ruff/validators, commits pending release changes, creates Git tag `v<version>`, packages all three mods' `.zip`, `.changelog.txt`, and `.description.bbcode.txt` side-by-side in `dist/`, and verifies every packaged `.esp` is a real binary `TES4` file.
  - Outside of a release packaging request, never modify `mods/<ModSlug>/NEXUS_DESCRIPTION.bbcode.txt` automatically — only edit it when explicitly requested.
- **NHHR Coupling:** Keep `race/NHHR/races.yml` and `npc/NHHR/npcs.yml` in sync (every normalized race zeroed in `races.ini`, Player `00000007` last in `npcs.ini`) and preserve the GCM incompatibility note in `README.txt` and `NEXUS_DESCRIPTION.bbcode.txt`.
