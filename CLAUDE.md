# TGXLocke

A native Android Nuzlocke run tracker, the equivalent of nuzlocke.app. Red, Blue, Yellow, LeafGreen, FireRed, Ruby, Sapphire, Emerald, Gold, Silver, Crystal, Diamond, Pearl, Platinum, HeartGold, SoulSilver, Black, White, Black 2 and White 2 are complete, with Black 2 and White 2's Challenge Mode as overlays (`hack.mode`, listed with Generation V). X and Y are complete, and Omega Ruby and Alpha Sapphire are in as a preview (built from PokeAPI, Bulbapedia and nuzlocke.data by `tools/data/build_gen6.py`; their wild tables have one full source). Sun, Moon, Ultra Sun and Ultra Moon are complete (built from PKHeX's dumps of the games' tables, Bulbapedia and PokeAPI by `tools/data/build_gen7.py`, with SOS and Island Scan tables as an opt-in ruleset toggle). Sword and Shield are complete (built from PKHeX's dumps, PokeAPI's weather tables and Bulbapedia by `tools/data/build_gen8.py`; the Wild Area is one place per zone, and Max Raid dens are an opt-in ruleset toggle; the DLC is not modelled). So are Scarlet and Violet (built from PKHeX's dumps, Bulbapedia's spawn lists and PokeAPI by `tools/data/build_gen9.py`; the story is free, `free_order`, with the run's own order through `StoryOrder`; wild tables by biome and time, and Tera Raids are an opt-in ruleset toggle; the DLC is not modelled). So are Brilliant Diamond and Shining Pearl (built from PKHeX's dumps, the games' encounter tables and Bulbapedia over the built Diamond and Pearl data by `tools/data/build_bdsp.py`, with the Grand Underground's Hideaways as an opt-in ruleset toggle). So are four Emerald ROM hacks: Emerald Imperium and Inclement Emerald, each with a difficulty variant (overlays on Emerald, built from the hacks' source by `tools/data/tgxdata/hack_build.py`), Run & Bun (built from its data files and documents by `tools/data/tgxdata/runbun_build.py`), and Emerald Kaizo (built from a recompilation of 1.1 and cross-checked against a 1.0 ROM dump by `tools/data/tgxdata/kaizo_build.py`). So are Renegade Platinum with its Classic variant (an overlay on Platinum, built from Drayano's documentation by `tools/data/tgxdata/renegade_build.py`), and Radical Red with its Hardcore mode (an overlay on FireRed, built from the Radical Red Pokédex and cross-checked against the official documents by `tools/data/tgxdata/radred_build.py`). Blaze Black 2 and Volt White 2 Redux, each with its Challenge Mode, are in as a preview (overlays on Black 2 and White 2, built from Drayano's documentation by `tools/data/tgxdata/redux_build.py`; learnsets have one source). Unbound and its Difficult and Insane variants are in as a preview (an overlay on FireRed, built from the CFRU and DPE engine source and the trainer sheets by `tools/data/tgxdata/unbound_build.py`; learnsets have one source, so it is not bundled yet). Everything game-specific is keyed by game id, so other games slot in without changing the run model.

## Build

There is no system Java. Source the env first, in the same shell as Gradle:

```bash
. ./env.sh            # JAVA_HOME (~/.local/jdk), ANDROID_HOME (~/Android/Sdk)
./gradlew test assembleDebug
```

- APK: `app/build/outputs/apk/debug/app-debug.apk`.
- No emulator or system image is installed. To look at the UI, render it on the JVM with Robolectric: `./gradlew :app:testDebugUnitTest -Pscreenshots --tests '*ScreenshotTest*'` writes PNGs of the route, party and bosses tabs (light and dark) to `app/build/screenshots/`. Without `-Pscreenshots` those tests skip.
- The phone is the only device. Put builds on the user's phone with the TGXCode `install_on_phone` tool.
- If Gradle fails with `Cannot invoke "java.util.List.get(int)" because "path" is null`, a dependency is missing from the cache and the configuration cache is masking the error. Run once with `--no-configuration-cache` to see the real failure.
- Toolchain pins (AGP 9.3.1, Kotlin 2.4.10, Gradle 9.5.0, compileSdk 37) match `~/Projects/tgxcode-mobile`. AGP 9 has built-in Kotlin: never apply `org.jetbrains.kotlin.android` or `android { kotlinOptions }`.

## Layout

Everything lives in the `:app` module, `com.twentygx.tgxlocke`:

- `domain/model`: game data models (shaped after `docs/data-schema.md`), plus the run, ruleset and settings models (serializable user data). `Mechanics.kt` and `VersionGroups.kt` hold what differs by generation (stat model, split, type chart era, damage formula, which of abilities/natures/genders/held items exist, badge boosts, day-care); see `docs/multi-gen.md`.
- `domain/logic`: every rule, as pure functions over `Run` and `GameData`. This covers `Pokedex`/`WhereToFind`/`Learnsets` (Dex search, catch spots, learnsets, next move), `LocationReference` (per-method encounter tables with gates and post-dupes odds, special-encounter treatment) and `ItemReference` (TM/HM sources, key items), plus `RouteBuilder` (timeline → places and slots), `Encounters` (gates, dupes, picker candidates and odds), `RunEdits` (encounter, party and run edits returning `Edit.Ok`/`Edit.Rejected`), `QuickLevel` (the party's +1/−1 under the cap rule), `Drafts` (edit-sheet drafts: dirty check, rebase), `LevelCaps`, `RouteFilters`, `RunCodec` (export format), `Movesets` (recommended sets per final evolution: Smogon's checked against this game, plus an in-game pick, each move with its sources), `StoryTiming` (when a place, item or level becomes reachable, worded "After Erika") and `NatureGrades` (each nature graded against the line's final evolution(s), from stats, FRLG moves and Smogon's ADV sets in `shared/gen3/sets.json`).
- `domain/repo`: the `GameDataRepository` and `RunRepository` interfaces.
- `data/json`: the JSON-backed `GameDataRepository`. `JsonGameDataRepository` decodes the bundled `data/` files (DTOs in `Dtos.kt`), and `GameDataMapper` maps them onto the domain models. The Gradle task `bundleGameData` copies `data/games/<id>` and `data/shared` into generated assets, so `data/` stays the only checked-in copy. It bundles every game under `data/games/` whose `game.json` says `complete` (the Gen 2, 3 and 4 games and the hacks) plus `data/registry.json`; pass `-Ptgx.games=…` to choose. Sprites live once per generation in `data/shared/gen<N>/sprites/` (content-addressed, see `docs/data-schema.md`), so `shared/**` carries every game's sprites.
- **Data is generated.** Everything under `data/` except `data/registry.json` is written by the builders in `tools/data`. Never hand-edit it: change the builder or its curated table, rebuild, and run `python3 -I tools/data/check.py` (rebuilds everything into a temp directory and diffs it against `data/`; `--fetch` first on a fresh checkout; see `tools/data/README.md`). It must report byte-identical. Fetched sources are cached once for every worktree in `~/.cache/tgxlocke/data` (set `TGX_DATA_CACHE` to move it; `tools/data/tgxdata/cachedir.py`), so don't re-download into each checkout.
- Tests load the real JSON from the repo's `data/` folder. The fixture is `data` in `app/src/test/.../domain/Fixtures.kt`. There is no fake slice.
- `domain/model/GameCatalog.kt`: the one game list. `GameDataRepository.games()` joins the hand-maintained `data/registry.json` with each bundled `game.json`; a `Game` has a `status` (`COMPLETE`, `PREVIEW`, `COMING_SOON`), an accent token and its nuzlocke.app key. The New run picker (`ui/runs/GamePicker.kt`) groups it by generation. Never name a game in code or UI strings: use `data.game.name` or `Game.nameOf`.
- `data/json/OverlayResolver.kt`: ROM hacks are a base game plus patch files (`hack.base`, `patches`); the resolver merges them before decoding, and `tools/data/tgxdata/overlay.py` mirrors it for `validate.py`. Test fixture: `app/src/test/resources/fixtures/games/tiny_hack` (`HackFixtures.kt`). The real hacks are tested in `EmeraldHacksTest`.
- `data/store`: the DataStore-backed `RunRepository`. See `docs/architecture.md`.
- `di/AppContainer.kt`: manual DI. Swap the game data source here.
- `ui/`: Compose screens by feature (`route`, `party`, `bosses`, `reference`, `runs`, `settings`, `sheets`), plus `components` and `theme`. `reference` holds the Dex tab, Pokémon and place screens.

## Conventions

- **Design:** read `docs/design.md` before touching UI. Take colours from `Locke.colors` and type from `MaterialTheme.typography` (the Archivo widths). Encounter state is shown by `StatusNode` shapes. Use sentence case everywhere.
- **Data contract:** `docs/data-schema.md` is authoritative for game data. Ids are its snake_case strings, and gates are its tokens (`item:old_rod`, `badge:boulder`, `field_move:surf`, `flag:national_dex`). Map new JSON fields onto `domain/model/GameModels.kt` rather than inventing parallel ids.
- **Rules live in `domain/logic`, with a unit test.** A ruleset toggle must change behaviour through the logic layer. A UI-only check is not enough.
- **Never assume Gen 3.** Read `data.game.mechanics`: `categoryOf(move)` for physical or special, `data.types` for the types in this game, and its flags before showing natures, abilities, genders or held items.
- **Slot keys:**
  - A place's id: the location id, or the area id in one-per-area mode.
  - `<place>#<rod>` for a rod's own slot.
  - `special:<choice_group or id>` for a special encounter in its own slot.
  - `starter` for the starter.
  - Changing the sub-area mode changes keys. Existing encounters stay in the run (party and box read `run.encounters`) but leave the route line.
- **Feature scope:** `docs/feature-research.md` (nuzlocke.app parity plus the FRLG extras).
