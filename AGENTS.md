# Neketek Hardcore Fallout Overhaul — Project Rules

## Monorepo Layout & Environment
- Four Fallout 4 mods under `mods/`:
  - `NHHR`: `mods/NeketekHardcoreHealthRebalance/` (Nexus #112502)
  - `NHWR`: `mods/NeketekHardcoreWeaponRebalance/` (Nexus #112504)
  - `NHWRP`: `mods/NeketekHardcoreWeaponRebalancePatches/` (Nexus #112508)
  - `NDTR`: `mods/NeketekDamageThresholdRebalance/` (**ARCHIVED / On Hold** — CommonLibF4 F4SE C++ plugin + INI)
- **Archived `NDTR` Rule:** Base `NHHR`/`NHWR`/`NHWRP` are balanced for vanilla damage (`0.15 / 0.365`) with summed armor. Do not create `NDTR` override configs/ESPs while archived; track missing overrides in `mods/NeketekDamageThresholdRebalance/ARCHIVED.md` and notify the user whenever `NHHR`/`NHWR` changes affect them.
- Shared modules in `src/common/`, orchestration in `scripts/`, tooling in `analysis/`, shared anchors in `balance.yml`, local deploy config in `deploy.yml`. Always use the root `uv` env (`uv run ...`); `src/` is installed editably via `hatchling` (no `sys.path` hacks).

## Mod Separation & RobCo Patcher Hygiene
- **`NHWR` is Vanilla + DLC only:** Never reference third-party plugins in `NHWR`. Third-party patches belong in `NHWRP` (pure RobCo INIs, zero ESPs, zero hard masters).
- **Late-loader (`z_` prefix):** Place RobCo INIs that override another INI (e.g., `NHWRP` overriding `weapon/NHWR/weapons.ini`) in a `z_`-prefixed folder or filename; omit `z_` when there are no load-order conflicts.
- **No cross-mod mixing:** Keep `*.compute.config.yml` and RobCo YAML configs independent per mod.
- **Never hand-edit rendered `.ini` files:** Generate via `src/configs/` + `src/templates/` + `src/renderers/` and `uv run scripts/render_all.py` (`F4SE/Plugins/DirectHit.ini` is the only static F4SE INI).
- **Templates & comments:** No hardcoded balance numbers in `.j2` templates; no per-entry math derivations in comments; add inline `# <EDID> (<Name>)` on every `Plugin|FormID`; keep paired weapon+NPC creature patches in one YAML (`creature_melee_attack.yml`); keep ammo INI tables strictly `KE (J) -> Ammo Damage`.

## ESP Builders
- **Mirrored trio:** Every `<Name>.esp` is built from `mods/<ModSlug>/src/configs/esp/<Name>.yml` (values) + `mods/<ModSlug>/src/esp/<Name>.py` (`EspBuilder` structure) via `uv run scripts/build_esps.py [--mod X] [--only <Name>]`. Never hand-edit `.esp` files. Gate refactors with `--check`.
- **No magic numbers or hex blobs:** Put constants and `VanillaForm` refs in `src/common/esp_constants.py` (never `bytes.fromhex()`). Add `# <EDID> (<Name>)` on raw FormIDs in ESP YAMLs (`# <EDID>` in builders). Derive shared values from `balance.yml`.
- **Vanilla game cache:** Vanilla payloads are read from `FO4_DATA_DIR` via `src.common.vanilla`/`strings` and cached in gitignored `.cache/vanilla/` keyed by `game_fingerprint()` (`--refresh-cache` to rebuild; never commit parsed game data). Verify with `uv run analysis/validate/verify_vanilla_forms.py`.
- **Plugin invariants:** All `.esp` files must be ESL (`0x0200`), HEDR `0.95`, zero `NPC_` edits, zero Papyrus scripts, and Git LFS tracked.

## Balance & Perks
- Shared anchors live in `balance.yml` (`src/common/balance.py`), feeding per-mod `*.compute.config.yml` + `src/compute/*.py`. Round computed values up to `round_step` (`5`) via `round_value`.
- Balance enemies against `human_health_max` + `max_dr`; keep explosives & creatures perkless; scale armed humanoids via dedicated NPC perks (never player perks).
- **Player perks:** Remove flat outgoing gun-damage multipliers (melee, explosive, and `+1%` magazine bonuses allowed; convert survival/companion damage perks to defensive/stealth utility). Keep Perk Chart descriptions concise without parenthetical math.
- **NHHR Coupling:** Keep `race/NHHR/races.yml` and `npc/NHHR/npcs.yml` synced (every normalized race zeroed, Player `00000007` last) and preserve the GCM incompatibility note.

## Code Quality & `analysis/`
- **Python:** Run `uv run ruff check` and `uv run ruff format --check` (`line-length = 120`) after Python edits.
- **C++:** Run `uv run scripts/format_cpp.py` and `--check` after C++ edits.
- **Reusable analysis scripts:** Put in `analysis/<category>/` (`extract/`, `decompile/`, `balance/`, `validate/`) — never scratch/tmp — with a `Purpose:`/`Prereqs:`/`Outputs:`/`Usage:` docstring, using `src.common.paths` & `GAME_DATA_DIR`, printing to stdout without saving game data.

## Docs, Packaging, Deploy & Releases
- **Packaging & deploy:** Update `mods/<ModSlug>/package.yml` when adding/renaming shipped files. Deploy cleanly to MO2 via `uv run scripts/deploy_local.py` (`--no-render`/`--no-esp`/`--no-docs`, `--dry-run` read-only).
- **1-to-1 Mod Docs:** Never hand-edit `README.txt` or `NEXUS_DESCRIPTION.bbcode.txt`; edit `authors_note.yml`, `docs.yml`, or `docs_context.py` and run `uv run scripts/render_docs.py`. In Nexus BBCode, use inline `[font=Courier New]` (no `[code]`), bullet lists (no wide ASCII tables), and collapsible `[spoiler]` blocks. Outside a release request, never modify `NEXUS_DESCRIPTION.bbcode.txt` unless asked.
- **Commit & Tag Discipline:** Never commit or tag automatically during iteration — wait for explicit user approval.
- **Unified Releases (`NHHR`, `NHWR`, `NHWRP`):** All three mods share one version with separate changelogs (`mods/<ModSlug>/changelogs/<ModName>_<ver>.changelog.txt`) and Nexus descriptions. When asked to package for release:
  1. Update docs/descriptions and write concise, well-spaced plain-text changelogs: put **Update Instructions** first, keep **Changes** compressed and high-level (direct readers to the mod description for exact values; never repeat stat tables or FormID walls), separate sections/subsections/bullets with blank lines so there are no walls of text, and show changelogs in plain-text code blocks.
  2. Run `uv run scripts/release.py <ver> --clean` (preview with `--dry-run`) to validate all gates, commit, tag `v<ver>`, package `.zip` + `.changelog.txt` + `.description.bbcode.txt` into `dist/`, and verify every `.esp` is a real `TES4` binary.
