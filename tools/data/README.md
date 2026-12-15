# tools/data: game data pipeline

This pipeline generates `data/` (the bundled game data) from the pret/pokefirered decompilation. It uses only the Python 3 standard library.

```sh
python3 -I tools/data/fetch.py --pokemondb   # once; needs network. Caches into tools/data/.cache/ (gitignored)
python3 -I tools/data/build.py               # offline and deterministic; rewrites data/shared and data/games
python3 -I tools/data/validate.py            # integrity checks, spot checks, pokemondb.net learnset cross-check
```

- `fetch.py` downloads the decomp tarball and Smogon's ADV sets (pkmn/smogon `data/sets/gen3.json`), each at the commit pinned in `sources.lock.json`, and verifies their sha256. With `--pokemondb`, it also caches 24 pokemondb.net learnset pages, with a 2 s delay between requests, for the cross-check.
- `build.py` fails loudly in three cases: the decomp contains a gift or static script that `curated.py` doesn't describe, a map section isn't assigned to a location, or a boss trainer is missing.
- `validate.py` exits non-zero if an integrity check or spot check fails. pokemondb mismatches are only reported. The cross-check runs for both FireRed and LeafGreen, and FireRed has its own spot checks (version exclusives, Game Corner prizes, trades, Deoxys's forme). It also checks `data/registry.json`, which is hand-maintained and which `build.py` never touches.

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
| `build.py` | Assembles and writes JSON (`data/games`, `data/shared`; not `data/registry.json`) |
| `validate.py` | Checks |

The output format is specified in [`docs/data-schema.md`](../../docs/data-schema.md).
