# Architecture

## Layers

```
ui (Compose, ViewModels)  ->  domain/logic (pure rules)  ->  domain/model
          |                                                    ^
          v                                                    |
   domain/repo interfaces  <-  data (DataStore store, game data source)
```

- **domain/model** has two halves:
  - Static game data (`GameModels.kt`), shaped after `docs/data-schema.md`.
  - User data (`RunModels.kt`, `Ruleset.kt`), which is `@Serializable` and is the export format.
- **domain/logic** is pure Kotlin with no Android imports. Every edit takes a `Run` and returns a new one, or `Edit.Rejected(reason)` when a rule refuses it: permadeath, a full team. The reason is a sentence fit to show the player. That makes the rules unit-testable against the real LeafGreen data (the `data` fixture in `app/src/test`, read from the repo's `data/` folder).
- **ui**:
  - `RunViewModel(runId)` turns the stored run into a `RunState`: the run, its game data, the built route, a slot-to-place index and the next level cap. It also carries `lockout`, the encounter-lockout analysis, computed lazily from the route (under 1ms on the full LeafGreen route; `EncounterLockoutTest` measures it). Rebuilding is cheap, and the state is rebuilt on every change.
  - Screens send edits as lambdas (`vm.edit { run, now -> … }`). The view model applies each one atomically through `RunRepository.update` and surfaces any rejection as a snackbar.
- **DI** is manual. `AppContainer` is built once in `TgxLockeApp` and reaches view models through `LocalAppContainer`.

## Why DataStore, not Room

A run is one document: a few KB of JSON holding its encounters, team, wins, custom places and rules. The screens always want the whole run, never a query across runs. Export and import need exactly that document too. So the store is a single `DataStore<AppState>` with a kotlinx.serialization `Serializer` (`data/store/AppStateStore.kt`):

- **One format.** What is stored, exported and imported is the same `@Serializable` model. There are no entity, DAO or mapper layers to keep in sync.
- **Atomic edits.** `updateData` serialises read-modify-write, which is what `RunRepository.update` needs.
- **No KSP.** Room needs KSP, and KSP versions are tied to the Kotlin compiler. That is one more pin to keep matched against AGP 9's built-in Kotlin.
- **Schema evolution.** `ignoreUnknownKeys` plus defaulted fields handle additive changes. A breaking change bumps `RunCodec.VERSION`, and needs a migration step in `AppStateSerializer.readFrom`.

Revisit this if runs grow past a few hundred KB, or if the app needs cross-run queries, such as stats across every run ever played.

## Format version, journal, undo and backups

- **Format version.** `AppState.formatVersion` is 1 for anything written before it existed and `RunMigrations.CURRENT` (2) now. `AppStateSerializer.migrate` runs `RunMigrations.toCurrent` over each run on read, and `RunCodec.decode` does the same for imported files (`RunFile.version` follows `CURRENT`). Version 2 added `Run.journal` and `Run.attemptHistory`; the migration backfills a "Run started" entry and one unrecorded `AttemptRecord` per earlier attempt. Tests: `StoreMigrationTest`, `JournalTest`.
- **Journal.** It is a pure diff of a run before and after an edit (`Journal.diff`), appended by `Journal.record` at one choke point, `RunViewModel.edit`. No screen writes journal entries, and undoing an edit rolls its entries back with it.
- **Undo.** `UndoHistory` keeps recent before/after pairs per run in memory (`AppContainer.undo`). An undo applies only if the run still equals the step's `after`, so it never clobbers a later change made elsewhere.
- **Backups.** `BackupManager` (`data/store/BackupManager.kt`) writes JSON snapshots of the whole `AppState` to `filesDir/backups`, keeps the newest 10, and is started from `TgxLockeApp`. `BackupPolicy` decides when (debounce, minimum gap). Snapshots are also taken before deleting or importing a run and before a restore. Restore returns all runs or one run.
- **Tests and the app container.** `TgxLockeApp` collects the store (backups), so tests must reuse `ApplicationProvider.getApplicationContext<TgxLockeApp>().container` rather than build a second `AppContainer`: DataStore refuses two active instances on one file.

## Game data

`GameDataRepository.load(gameId)` returns a `GameData`, built from the generated JSON (`docs/data-schema.md`):

- **Packaging.** The `bundleGameData` Gradle task syncs `data/games/<id>/**` and `data/shared/**` into `build/generated/gameData`. That folder is registered as a generated assets dir for every variant, so the APK holds the contract's own paths (`games/firered/species.json`, `shared/gen3/moves.json`, `shared/gen3/sprites/icon/bulbasaur-5810b98f.png`; sprites are content-addressed and shared by every game). `-Ptgx.games` picks the games to bundle; by default every folder under `data/games/` whose `game.json` says `status: "complete"` is bundled (today the five Gen 3 games), along with `data/registry.json`.
- **Overlays.** A ROM hack's files are its base game's plus patch files (`docs/multi-gen.md`). `OverlayResolver` (`data/json/OverlayResolver.kt`) resolves the `hack.base` chain, merge-patches `game.json`, and applies each layer's patches to a file as a `JsonElement` tree before DTO decoding. A mainline game has no layers and is stream-decoded as before. Bundling follows `hack.base`, so a hack brings its base.
- **Loading.** `JsonGameDataRepository` reads through a `GameDataSource`: `AssetGameDataSource` in the app, `FileGameDataSource` over the repo's `data/` in tests. It decodes a game's 14 files in parallel on `Dispatchers.Default` with kotlinx.serialization (`data/json/Dtos.kt`, unknown keys ignored). It caches the result per game id and shares an in-flight parse with concurrent callers. `TgxLockeApp` starts the parse at launch, so the run screen usually finds it cached. On the JVM, LeafGreen parses in about 180ms cold and about 20ms warm (`JsonGameDataRepositoryTest`).
- **Game list.** `GameDataRepository.games()` is the one list of games: `data/registry.json` (every game the app knows, by generation) joined with each bundled `game.json`. `GameCatalog` (`domain/model/GameCatalog.kt`, pure) does the join. Each `Game` has a `status`: `COMPLETE` (bundled, playable), `PREVIEW` (bundled, not verified), or `COMING_SOON` (registry only). A bundled game the registry lacks still appears, under its generation. The New run picker groups by generation, `Game.nameOf` words the version-exclusive note ("Only in Pokémon LeafGreen"), and `Game.nzsav` maps nuzlocke.app saves, so no screen names a game. A run stores its `gameId`, and everything downstream (route, Dex, Movesets, NatureGrades) reads that run's `GameData`.
- **Mapping** (`GameDataMapper`, pure):
  - `species.json` maps to `Species`, with `female_percent` going to `GenderRule`, plus base stats and sprite paths.
  - `encounters.json` methods map to `Area.wild`. Each entry's `requires` is the method's gate, plus the table's, plus the area's own (Seafoam B3F needs Strength). The location's gate stays on `Location.requires`. Tables gated by an `unobtainable` story flag (Altering Cave's Mystery Gift sets) are dropped.
  - `special_encounters.json` maps to `SpecialEncounter`, with `species` or `species_options` as `speciesOptions`.
  - `bosses.json` variants map through `trainers.json` parties to `BossVariant`.
  - `learnsets.json` machines map through `shared/gen3/machines.json` to move ids.
  - `types.json` gives `GameData.typeChart`, and its rows give `GameData.types` (Fairy only where the chart has it).
  - The `???` type has no `PokemonType`, so Curse is shown as Ghost.
  - `game.json` gives `Game.mechanics`: the version group's defaults (`VersionGroups`), then the base game's for a hack, then the file's own `mechanics` block. Every rule that differs by generation reads it (`docs/multi-gen.md`).
  - Encounter method objects map to `WildEncounter`s with `conditions` (a non-default `variant` becomes `variant:<id>`); odds are grouped by `EncounterTable(method, conditions)`.
- **Sprites.** `DexToken` draws `Species.iconSprite`, or `frontSprite` from 48dp up, through `SpriteCache` (`ui/components/Sprites.kt`). Each sprite is cropped to its opaque pixels and scaled nearest-neighbour by a whole number.
