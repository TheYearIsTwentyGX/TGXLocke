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
- **domain/logic** is pure Kotlin with no Android imports. Every edit takes a `Run` and returns a new one, or `Edit.Rejected(reason)` when a rule refuses it: permadeath, a full team. The reason is a sentence fit to show the player. That makes the rules unit-testable against `FakeLeafGreen.data` (`app/src/test`).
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

`GameDataRepository.load(gameId)` returns a `GameData`. It is backed today by `FakeGameDataRepository`, which serves `FakeLeafGreen`. That file is a generated slice of `data/games/leafgreen` at schema v1, so its ids, gates, areas, specials and boss variants are the real ones.

Wiring in the real JSON takes four steps:

1. Bundle `data/` as assets, for example with a `sourceSets.main.assets.srcDir` pointing at the repo's `data/`.
2. Write `JsonGameDataRepository`, which decodes the files listed in `game.json.files`. It maps:
   - `species.json` to `Species`, with `female_percent` going to `GenderRule.fromFemalePercent`.
   - `encounters.json` methods to `Area.wild`, with each method's `requires` plus the table's `requires`.
   - `special_encounters.json` to `SpecialEncounter`, with `species` or `species_options` as `speciesOptions`.
   - `bosses.json` variants, through `trainers.json` parties, to `BossVariant`.
   - `learnsets.json` machines, through `shared/gen3/machines.json`, to move ids.
3. Cache parsed `GameData` per game id. Parsing is suspend and runs off the main thread.
4. Swap it into `AppContainer`. Keep `FakeLeafGreen` for tests.
