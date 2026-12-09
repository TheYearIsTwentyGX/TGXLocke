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
  - `RunViewModel(runId)` turns the stored run into a `RunState`: the run, its game data, the built route, a slot-to-place index and the next level cap. Rebuilding is cheap, and the state is rebuilt on every change.
  - Screens send edits as lambdas (`vm.edit { run, now -> … }`). The view model applies each one atomically through `RunRepository.update` and surfaces any rejection as a snackbar.
- **DI** is manual. `AppContainer` is built once in `TgxLockeApp` and reaches view models through `LocalAppContainer`.

## Why DataStore, not Room

A run is one document: a few KB of JSON holding its encounters, team, wins, custom places and rules. The screens always want the whole run, never a query across runs. Export and import need exactly that document too. So the store is a single `DataStore<AppState>` with a kotlinx.serialization `Serializer` (`data/store/AppStateStore.kt`):

- **One format.** What is stored, exported and imported is the same `@Serializable` model. There are no entity, DAO or mapper layers to keep in sync.
- **Atomic edits.** `updateData` serialises read-modify-write, which is what `RunRepository.update` needs.
- **No KSP.** Room needs KSP, and KSP versions are tied to the Kotlin compiler. That is one more pin to keep matched against AGP 9's built-in Kotlin.
- **Schema evolution.** `ignoreUnknownKeys` plus defaulted fields handle additive changes. A breaking change bumps `RunCodec.VERSION`, and needs a migration step in `AppStateSerializer.readFrom`.

Revisit this if runs grow past a few hundred KB, or if the app needs cross-run queries, such as stats across every run ever played.

## Game data

`GameDataRepository.load(gameId)` returns a `GameData`, built from the generated JSON (`docs/data-schema.md`):

- **Packaging.** The `bundleGameData` Gradle task syncs `data/games/<id>/**` and `data/shared/**` into `build/generated/gameData`. That folder is registered as a generated assets dir for every variant, so the APK holds the contract's own paths (`games/leafgreen/species.json`, `shared/gen3/moves.json`, `games/leafgreen/sprites/icon/bulbasaur.png`). Only the games in `-Ptgx.games` are bundled (default `leafgreen`; FireRed is a preview).
- **Loading.** `JsonGameDataRepository` reads through a `GameDataSource`: `AssetGameDataSource` in the app, `FileGameDataSource` over the repo's `data/` in tests. It decodes a game's 14 files in parallel on `Dispatchers.Default` with kotlinx.serialization (`data/json/Dtos.kt`, unknown keys ignored). It caches the result per game id and shares an in-flight parse with concurrent callers. `TgxLockeApp` starts the parse at launch, so the run screen usually finds it cached. On the JVM, LeafGreen parses in about 180ms cold and about 20ms warm (`JsonGameDataRepositoryTest`).
- **Mapping** (`GameDataMapper`, pure):
  - `species.json` maps to `Species`, with `female_percent` going to `GenderRule`, plus base stats and sprite paths.
  - `encounters.json` methods map to `Area.wild`. Each entry's `requires` is the method's gate, plus the table's, plus the area's own (Seafoam B3F needs Strength). The location's gate stays on `Location.requires`. Tables gated by an `unobtainable` story flag (Altering Cave's Mystery Gift sets) are dropped.
  - `special_encounters.json` maps to `SpecialEncounter`, with `species` or `species_options` as `speciesOptions`.
  - `bosses.json` variants map through `trainers.json` parties to `BossVariant`.
  - `learnsets.json` machines map through `shared/gen3/machines.json` to move ids.
  - `types.json` gives `GameData.typeChart`.
  - The `???` type has no `PokemonType`, so Curse is shown as Ghost.
- **Sprites.** `DexToken` draws `Species.iconSprite`, or `frontSprite` from 48dp up, through `SpriteCache` (`ui/components/Sprites.kt`). Each sprite is cropped to its opaque pixels and scaled nearest-neighbour by a whole number.
