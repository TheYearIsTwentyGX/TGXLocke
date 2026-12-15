# tools/data: game data pipeline

This pipeline generates `data/` (the bundled game data) from the pret decompilations: pokefirered (FireRed, LeafGreen), pokeemerald (Emerald) and pokeruby (Ruby, Sapphire). It uses only the Python 3 standard library.

```sh
python3 -I tools/data/fetch.py --pokemondb   # once; needs network. Caches into tools/data/.cache/ (gitignored)
python3 -I tools/data/build.py               # offline and deterministic; rewrites data/shared and data/games
python3 -I tools/data/validate.py            # integrity checks, spot checks, pokemondb.net learnset cross-check
```

- `fetch.py` downloads the three decomp tarballs and Smogon's ADV sets (pkmn/smogon `data/sets/gen3.json`), each at the commit pinned in `sources.lock.json`, and verifies their sha256. With `--pokemondb`, it also caches 24 pokemondb.net learnset pages, with a 2 s delay between requests, for the cross-check.
- `build.py` fails loudly in three cases: the decomp contains a gift or static script that `curated.py` (or `hoenn_curated.py`) doesn't describe, a map section isn't assigned to a location, or a boss trainer is missing. It also fails if a Hoenn decomp disagrees with `shared/gen3`. Its last step moves every game's sprites into the content-addressed store `data/shared/gen3/sprites/` (`tgxdata/sprite_store.py`), so identical sprites ship once.
- `validate.py` validates every game under `data/games`, resolving ROM hacks over their base through `tgxdata/overlay.py` (the same semantics as the app's `OverlayResolver`). `--overlay-dir app/src/test/resources/fixtures` also validates the synthetic test hacks. Encounter rates are checked per (method, conditions) table. It exits non-zero if an integrity check or spot check fails. pokemondb mismatches are only reported. The cross-check runs for both FireRed and LeafGreen, and FireRed has its own spot checks (version exclusives, Game Corner prizes, trades, Deoxys's forme), and so do Ruby, Sapphire and Emerald (`tgxdata/hoenn_checks.py`). It also checks `data/registry.json`, which is hand-maintained and which `build.py` never touches.

To move to a newer decomp, update `commit`, `tarball` and `sha256` in `sources.lock.json`, then run fetch, build and validate, and review the diff in `data/`.

## Layout

| File | Role |
|---|---|
| `tgxdata/decomp.py` | Version-aware preprocessor (`#if defined(LEAFGREEN)`, `.ifdef`), C initializer parsing, constants, script-label graph |
| `tgxdata/pokemon.py` | Species, moves, learnsets, abilities, natures, type chart |
| `tgxdata/world.py` | Wild tables, map-script event scan, Game Corner, trainer parties (incl. Gen 3 personality → nature/ability) |
| `tgxdata/sprites.py` | Front sprites and icons, re-encoded as 4-bit PNGs |
| `tgxdata/smogon.py` | Smogon ADV sets → `shared/gen3/sets.json`, mapped onto our ids |
| `tgxdata/curated.py` | Hand-written knowledge: progression order, gates, gift/static notes, bosses |
| `tgxdata/hoenn.py` | pokeemerald and pokeruby readers: their file layouts, pokeruby's Latin-1 files and `.set` aliases, Hoenn sprites |
| `tgxdata/hoenn_curated.py` | Hand-written Hoenn knowledge, per game where Ruby, Sapphire and Emerald differ |
| `tgxdata/hoenn_build.py` | Builds `data/games/{ruby,sapphire,emerald}` (called from `build.py`) |
| `tgxdata/hoenn_checks.py` | Hoenn spot checks for `validate.py` |
| `tgxdata/sprite_store.py` | Content-addressed sprite store shared by every game |
| `tgxdata/overlay.py` | ROM-hack overlays: merge patch and patch-file ops, mirroring the app's `OverlayResolver` (`docs/multi-gen.md`) |
| `tgxdata/remote.py` | Pinned GitHub file fetcher: raw files at a commit, rate-limited, cached under `.cache/remote/`, 404s remembered |
| `tgxdata/pokeapi.py` | PokeAPI over its static mirror (PokeAPI/api-data at the commit in `sources.lock.json`): resources, indexes, per-generation type charts |
| `tgxdata/typechart.py` | The Gen 1, Gen 2–5 and Gen 6+ type charts, checked against PokeAPI by `tests/test_typechart.py` |
| `tests/` | stdlib unittest: `python3 -I -m unittest discover -s tools/data/tests -t tools/data`. `golden/` holds the pinned PokeAPI type charts and the damage-formula goldens (`damage_reference.py`, a port of @smogon/calc's mechanics) |
| `build.py` | Assembles and writes JSON (`data/games`, `data/shared`; not `data/registry.json`) |
| `validate.py` | Checks |

The output format is specified in [`docs/data-schema.md`](../../docs/data-schema.md).
