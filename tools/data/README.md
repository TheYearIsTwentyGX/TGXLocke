# tools/data: game data pipeline

This pipeline generates `data/` (the bundled game data) from the pret decompilations: pokefirered (FireRed, LeafGreen), pokeemerald (Emerald), pokeruby (Ruby, Sapphire), pokegold (Gold, Silver), pokecrystal (Crystal), pokeplatinum (Platinum) and pokeheartgold (HeartGold, SoulSilver); Gen 5 comes from pokebw2 (the Black 2 and White 2 decompilation), Black's trainer archives and PokeAPI. It uses only the Python 3 standard library, plus the system C preprocessor (`cpp`, from any GCC or Clang) for the Emerald hacks, whose pokeemerald-expansion sources lean on macros. No code from a hack is run.

```sh
python3 -I tools/data/fetch.py --pokemondb   # once; needs network. Caches into the shared source cache (see below)
python3 -I tools/data/build.py               # offline and deterministic; rewrites data/shared and data/games
python3 -I tools/data/validate.py            # integrity checks, spot checks, pokemondb.net learnset cross-check
```

**The source cache** is shared by every checkout and worktree: `~/.cache/tgxlocke/data` by default, or wherever `TGX_DATA_CACHE` points (`TGX_DATA_CACHE=tools/data/.cache` keeps a per-checkout cache, which `.gitignore` still covers). Every source is pinned by commit and sha256 in `sources.lock.json` (and Bulbapedia pages by revision in the `*_bulbapedia.lock.json` files), so a file cached once is the same file for every branch, and a new worktree needs no download. `tgxdata/cachedir.py` resolves the path; every fetcher and builder reads it, and `check.py` passes it to the builders it runs. A full fetch is about 1.5 GB. Fetch what your builder needs while developing (its fetcher below), and run `check.py --fetch` before opening a PR.

- `fetch.py` downloads the decomp tarballs (the seven pret decomps and the two Emerald hacks) and Smogon's ADV, GSC and RBY sets (pkmn/smogon `data/sets/gen3.json`, `gen2.json` and `gen1.json`), each at the commit pinned in `sources.lock.json`, and verifies their sha256. With `--pokemondb`, it also caches the pokemondb.net learnset pages (`/moves/3` for Gen 3, `/moves/2` for Gen 2, `/moves/1` for Gen 1), with a 2 s delay between requests, for the cross-check.
- `build.py` fails loudly in three cases: the decomp contains a gift or static script that `curated.py` (or `hoenn_curated.py`) doesn't describe, a map section isn't assigned to a location, or a boss trainer is missing. It also fails if a Hoenn decomp disagrees with `shared/gen3`. Its last step moves every game's sprites into its generation's content-addressed store (`data/shared/gen3/sprites/`, `data/shared/gen2/sprites/`) (`tgxdata/sprite_store.py`), so identical sprites ship once.
- `validate.py` validates every game under `data/games`, resolving ROM hacks over their base through `tgxdata/overlay.py` (the same semantics as the app's `OverlayResolver`). `--overlay-dir app/src/test/resources/fixtures` also validates the synthetic test hacks. Encounter rates are checked per (method, conditions) table. It exits non-zero if an integrity check or spot check fails. pokemondb mismatches are only reported. The cross-check runs for both FireRed and LeafGreen, and FireRed has its own spot checks (version exclusives, Game Corner prizes, trades, Deoxys's forme), and so do Ruby, Sapphire and Emerald (`tgxdata/hoenn_checks.py`), Gold, Silver and Crystal (`tgxdata/gen2_checks.py`), Red, Blue and Yellow (`tgxdata/gen1_checks.py`), HeartGold and SoulSilver (`tgxdata/hgss_checks.py`), the Emerald hacks (`tgxdata/hack_checks.py`), Renegade Platinum (`tgxdata/renegade_checks.py`), Sacred Gold and Storm Silver (`tgxdata/sgss_checks.py`), Radical Red (`tgxdata/radred_checks.py`), Run & Bun (`tgxdata/runbun_checks.py`), Emerald Kaizo (`tgxdata/kaizo_checks.py`) the Gen 5 games (`tgxdata/gen5_checks.py`, with the `/moves/5` cross-check) the Gen 6 games (`tgxdata/gen6_checks.py`, with the `/moves/6` cross-check) the Gen 7 games (`tgxdata/gen7_checks.py`), Sword and Shield (`tgxdata/gen8_checks.py`, with the `/moves/8` cross-check, TRs included), Scarlet and Violet (`tgxdata/gen9_checks.py`, with the `/moves/9` cross-check, the DLC TMs left out), Diamond and Pearl (`tgxdata/dp_checks.py`, with the `/moves/4` cross-check) and Brilliant Diamond and Shining Pearl (`tgxdata/bdsp_checks.py`, with the `/moves/8` cross-check). It also checks `data/registry.json`, which is hand-maintained and which `build.py` never touches.

Platinum has its own builder, which reads pret/pokeplatinum file by file through `tgxdata/remote.py` instead of a tarball:

```sh
python3 -I tools/data/tgxdata/platinum.py   # once; needs network. About 4,100 files at the pinned commit, cached under the source cache's remote/
python3 -I tools/data/build_platinum.py     # offline; rewrites data/games/platinum and data/shared/platinum only
```

Red, Blue and Yellow have their own builder too. It reads the pokered and pokeyellow tarballs that `fetch.py` pins, and borrows species and move names from the Gen 2 and 3 output, so run it after `build.py`:

```sh
python3 -I tools/data/build_gen1.py         # offline; rewrites data/games/{red,blue,yellow} and data/shared/gen1 only
```

HeartGold and SoulSilver have their own builder, which reads pret/pokeheartgold the same way and reuses Platinum's moves, abilities, names and sprites, so run it after `build_platinum.py`:

```sh
python3 -I tools/data/tgxdata/hgss.py       # once; needs network. About 3,900 files at the pinned commit, cached under the source cache's remote/
python3 -I tools/data/build_hgss.py         # offline; rewrites data/games/{heartgold,soulsilver} and data/shared/heartgold_soulsilver only
```

Black, White, Black 2 and White 2 have their own builder, which reads pokebw2 (the B2W2 decompilation), Black's trainer archives, PokeAPI and nuzlocke.data, and writes Black 2 and White 2's Challenge Mode as overlays:

```sh
python3 -I tools/data/tgxdata/gen5.py       # once; needs network. About 6,500 files (pokebw2 lists its folders through GitHub's contents API), cached under the source cache's remote/
python3 -I tools/data/build_gen5.py         # offline; rewrites data/games/{black,white,black_2,white_2,black_2_challenge,white_2_challenge} and data/shared/gen5 only
```

Diamond and Pearl have no usable decompilation (pret/pokediamond keeps its data in binary archives), so their builder derives from the *built* Platinum data (species, abilities, natures, types, the item catalogue, sprites and the map's areas, all copied) and reads what differs from pinned public sources: PokeAPI (wild tables with their time, swarm, Poké Radar and GBA-slot conditions; the `diamond-pearl` learnsets, machines and each move's `past_values`), Bulbapedia (item lists, honey trees, boss parties; every page pinned by revision id and sha256 in `dp_bulbapedia.lock.json`) and nuzlocke.data's `leagues/dp.txt`. Every build compares each place's wild species in PokeAPI with Bulbapedia's catch tables (`tgxdata/dp_xcheck.py`) and stops on a difference it does not explain. Run it after `build_platinum.py`:

```sh
python3 -I tools/data/tgxdata/dp.py         # once; needs network. PokeAPI files and Bulbapedia pages, cached under the source cache's remote/
python3 -I tools/data/build_dp.py           # offline; rewrites data/games/{diamond,pearl} and data/shared/diamond_pearl only
```

X, Y, Omega Ruby and Alpha Sapphire have no decompilation: their builder reads PokeAPI, Bulbapedia (pages pinned by revision in `gen6_bulbapedia.lock.json`) and nuzlocke.data, and starts from the built Gen 5 data. Run it after `build_gen5.py`:

```sh
python3 -I tools/data/tgxdata/gen6.py       # once; needs network. PokeAPI files, Bulbapedia pages, sprites and Smogon's gen6 sets, cached under the source cache's remote/
python3 -I tools/data/build_gen6.py         # offline; rewrites data/games/{x,y,omega_ruby,alpha_sapphire} and data/shared/{x_y,omega_ruby_alpha_sapphire,gen6} only
```

Sun, Moon, Ultra Sun and Ultra Moon have no decompilation either: their builder reads PKHeX's dumps of the games' tables (pinned commit), Bulbapedia (pages pinned by revision in `gen7_bulbapedia.lock.json`), PokeAPI, nuzlocke.data, and for the Ultra games the Project Pokémon trainer dump and SciresM's encounter dumps (pinned by sha256 in `sources.lock.json`). It does not read any other built game:

```sh
python3 -I tools/data/tgxdata/gen7.py       # once; needs network. PKHeX resources, Bulbapedia pages, the dumps, sprites and Smogon's gen7 sets, cached under the source cache's remote/
python3 -I tools/data/build_gen7.py         # offline; rewrites data/games/{sun,moon,ultra_sun,ultra_moon} and data/shared/{sun_moon,ultra_sun_ultra_moon,gen7} only
```

It prints its cross-checks: learnsets (PKHeX against PokeAPI, per tab), TMs, specials against PKHeX's gift and static lists, the boss teams against nuzlocke.app's leagues and, in the Ultra games, the trainer dump, each place's wild species against PKHeX's slots, and the Ultra games' wild tables against SciresM's dump (where the dump has the same species with the rates swapped, and exactly one of its tables matches, the dump's rates are used and reported).

Sword and Shield read PKHeX's dumps (the same pinned commit), PokeAPI (wild tables per weather with rates, move data), Bulbapedia (pages pinned by revision in `gen8_bulbapedia.lock.json`) and nuzlocke.data's league. They take Ultra Sun's built ids (species, moves, abilities, items), so `build_gen7.py` runs first:

```sh
python3 -I tools/data/tgxdata/gen8.py       # once; needs network. PKHeX resources, Bulbapedia pages, PokeAPI areas and forms, sprites and Smogon's gen8 sets, cached under the source cache's remote/
python3 -I tools/data/build_gen8.py         # offline; rewrites data/games/{sword,shield} and data/shared/{sword_shield,gen8} only
```

It prints its cross-checks: learnsets (PKHeX against PokeAPI, per tab), TMs and TRs, specials against PKHeX's static, gift and trade lists, the boss teams against nuzlocke.app's league, each place's wild species against PKHeX's slots, and the curated corrections it applied (`WILD_FIXES`, `WILD_DROPS` in `gen8_curated.py`).

Scarlet and Violet read PKHeX's dumps (the same pinned commit: species, learnsets, evolutions, TMs, wild slots, fixed spawns, Tera Raids, statics), Bulbapedia (pages pinned by revision in `gen9_bulbapedia.lock.json`: the wild spawn lists by biome and time, bosses with Tera Types, TM places), PokeAPI (move data, a second learnset source) and nuzlocke.data's league and route files. They take Sword's and Ultra Sun's built ids, so `build_gen8.py` runs first:

```sh
python3 -I tools/data/tgxdata/gen9.py       # once; needs network
python3 -I tools/data/build_gen9.py         # offline; rewrites data/games/{scarlet,violet} and data/shared/{scarlet_violet,gen9} only
```

It prints its cross-checks: learnsets and TMs (PKHeX against PokeAPI), the boss teams against nuzlocke.app's league (differences must be in `LEAGUE_EXPLAINED`), the Titans against PKHeX, each place's wild species against PKHeX's slots (a species PKHeX lacks stops the build) and the wild levels narrowed to PKHeX's range.

Brilliant Diamond and Shining Pearl's builder reads PKHeX's dumps (pinned commit), the games' FieldEncountTable and Grand Underground tables (pinned in `sources.lock.json` under `bdsp`), Bulbapedia (pages pinned by revision in `bdsp_bulbapedia.lock.json`), PokeAPI and nuzlocke.data, and reuses the built Diamond and Pearl data (places, story order, bosses) and Ultra Sun's sprites, so run it after `build_dp.py` and `build_gen7.py`:

```sh
python3 -I tools/data/tgxdata/bdsp.py       # once; needs network. PKHeX files, the encounter tables, Bulbapedia pages, PokeAPI moves and items, Smogon's SS sets
python3 -I tools/data/build_bdsp.py         # offline; rewrites data/games/{brilliant_diamond,shining_pearl} and data/shared/brilliant_diamond_shining_pearl only
```

It prints its cross-checks: learnsets (PKHeX against PokeAPI), TMs, every wild table against Bulbapedia's catch tables and PKHeX's slots, the Hideaways against Bulbapedia, honey trees, specials against PKHeX's lists, the bosses against Bulbapedia and nuzlocke.app's league, and how many tables are the same as Diamond and Pearl's.

Renegade Platinum has no source tree: its builder applies Drayano's documentation (v1.3.0, pinned in `sources.lock.json` as `renegade_platinum`) to the built Platinum data, with Ultra Sun's numbers from PokeAPI as the docs' baseline, and writes both versions as overlays. Run it after `build_platinum.py`:

```sh
python3 -I tools/data/tgxdata/renegade.py   # once; needs network. The 11 docs (sha-checked) and the PokeAPI files, cached under the source cache's remote/
python3 -I tools/data/build_renegade.py     # offline; rewrites data/games/renegade_platinum and renegade_platinum_classic only
```

Sacred Gold and Storm Silver have no source tree either: their builder applies Drayano's documentation (v1.0.5, pinned in `sources.lock.json` as `sacred_gold_storm_silver`) to the built HeartGold and SoulSilver data, with Black and White's move numbers from PokeAPI, and writes each version and its Classic variant as overlays. Run it after `build_hgss.py`:

```sh
python3 -I tools/data/tgxdata/sgss.py       # once; needs network. The 9 docs (sha-checked), nuzlocke.data's lists and the wiki's Pokédex pages
python3 -I tools/data/build_sgss.py         # offline; rewrites data/games/{sacred_gold,storm_silver}{,_classic} only
```

It prints the documents' inconsistencies it resolved (and how) and the wild areas the docs do not cover.

Radical Red has no source tree either: its builder applies the Radical Red Pokédex (`data.js`) to the built FireRed data, with the expansion records from the Emerald hacks, and cross-checks it against the official v4.1 documents, a ROM extraction and a wiki (all pinned as `radical_red`). Run it after `build.py` and the Emerald hacks:

```sh
python3 -I tools/data/tgxdata/radred.py     # once; needs network. data.js, the sheets as CSV, the ROM JSON, the wiki and nuzlocke.data (sha-checked)
python3 -I tools/data/build_radred.py       # offline; cross-checks, then rewrites data/games/radical_red and radical_red_hardcore only
```

Run & Bun is built with the Emerald hacks (`build.py`, `build_hacks.py`) from a tree `tgxdata/runbun.py` synthesizes: rh-hideout's pokeemerald-expansion 1.3.0 with dekzeh/runandbundex's data files in place. Its documents, sheets, damage calculators and nuzlocke.data lists are pinned as `run_and_bun`. To rebuild only it:

```sh
python3 -I tools/data/fetch.py              # once, if not already: it caches the Emerald Imperium tree whose Legends: Arceus art Run & Bun borrows
python3 -I tools/data/tgxdata/runbun.py     # once; needs network. Docs, sheets (pinned by their cells), the dex files, both calculators, nuzlocke.data
python3 -I tools/data/build_runbun.py       # offline; rewrites data/games/run_and_bun only
```

Blaze Black 2 and Volt White 2 Redux are built the same way: the builder applies Drayano's documentation (v1.4.1, pinned in `sources.lock.json` as `bbvw2_redux`) to the built Black 2 and White 2 data, with Sword and Shield's numbers from PokeAPI as the docs' baseline, and writes both versions and their Challenge Modes as overlays. Run it after `build_gen5.py`:

```sh
python3 -I tools/data/tgxdata/redux.py      # once; needs network. The 12 docs and nuzlocke.app's lists (sha-checked) and the PokeAPI files, cached under the source cache's remote/
python3 -I tools/data/build_redux.py        # offline; rewrites data/games/{blaze_black_2,volt_white_2}_redux[_challenge] only
```

Emerald Kaizo is a binary hack, but a recompilation of 1.1 in pret's pokeemerald layout is public (CreamElDudJafar/Pokemon-Emerald-Kaizo). Its builder reads it with Emerald's Hoenn readers under `UPDATE1_1`, builds 1.0 too, cross-checks both against the 1.0 ROM dump, Kaizo Dex and nuzlocke.data, and diffs 1.1 into an overlay on Emerald. All sources are pinned as `emerald_kaizo`. Run it after `build.py`:

```sh
python3 -I tools/data/tgxdata/kaizo.py      # once; needs network. The recompilation and ROM dump tarballs, Kaizo Dex and nuzlocke.data files (sha-checked)
python3 -I tools/data/build_kaizo.py        # offline; cross-checks, then rewrites data/games/emerald_kaizo only
```

Unbound is built from its engine's source: Skeli's CFRU and DPE (Unbound branches), the Unbound Pokédex's ROM reads, the 2.1.1.1 trainer sheets and Location Guide, the 2.0.3.2 pastes and nuzlocke.data, all pinned as `unbound`. Run it after `build.py` and the Emerald hacks:

```sh
python3 -I tools/data/tgxdata/unbound.py    # once; needs network. Source files, sheets as CSV, pastes, nuzlocke.data (sha-checked)
python3 -I tools/data/build_unbound.py      # offline; cross-checks, then rewrites data/games/unbound, unbound_difficult and unbound_insane only
```

**Is `data/` what the builders write?** One command rebuilds everything into a temp directory, in the order above, and diffs it against `data/`:

```sh
python3 -I tools/data/check.py            # offline; exits 0 when byte-identical, 1 when files differ, 2 when a builder fails
python3 -I tools/data/check.py --fetch    # fetch every pinned source into the source cache first (network; resumable; a few thousand files)
```

It runs `build.py` (the Gen 1–3 bases, the Emerald hacks and Run & Bun, which `build.py` builds too), then `build_platinum.py`, `build_dp.py`, `build_gen1.py`, `build_hgss.py`, `build_sgss.py`, `build_gen5.py`, `build_redux.py`, `build_gen6.py`, `build_gen7.py`, `build_bdsp.py`, `build_gen8.py`, `build_gen9.py`, `build_renegade.py`, `build_radred.py`, `build_unbound.py` and `build_kaizo.py`, each from an empty `data/` (only `data/registry.json`, which is hand-maintained, is copied in). The repo is never written to. Run it after changing any builder, curated table or `data/` file; a hand edit of generated data is a diff here, and the fix is to change the builder. Allow several minutes.

`build.py` deletes only the games it builds and `shared/gen3`, so the builders don't undo each other. See `docs/multi-gen.md` for what Platinum models and what it doesn't.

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
| `tgxdata/gen2.py` | pokegold and pokecrystal readers: asm macros, `_GOLD`/`_SILVER` build blocks and `checkver` run-time branches, wild/fishing/Headbutt tables, map events, trainer parties, Gen 2 sprites |
| `tgxdata/gen2_curated.py` | Hand-written Johto and Kanto knowledge: location order, gates, gifts and statics, bosses, per game where they differ |
| `tgxdata/gen2_build.py` | Builds `data/shared/gen2` and `data/games/{gold,silver,crystal}` (called from `build.py`) |
| `tgxdata/gen2_checks.py` | Gen 2 spot checks for `validate.py` |
| `tgxdata/gen1.py` | pokered and pokeyellow readers: maps and their objects, wild and fishing tables, trainer parties and special moves, trades, prizes, hidden items, Gen 1 sprites and SGB palettes |
| `tgxdata/gen1_curated.py` | Hand-written Kanto knowledge for Gen 1: location order, gates, gifts and statics, bosses (Yellow's rival paths) |
| `tgxdata/gen1_build.py` | Builds `data/shared/gen1` and `data/games/{red,blue,yellow}` (called from `build_gen1.py`) |
| `tgxdata/gen1_checks.py` | Gen 1 spot checks for `validate.py` |
| `tgxdata/cdata.py` | A small C reader for pokeemerald-expansion trees: designated initializers and constant expressions, after the system `cpp` expands the source |
| `tgxdata/expansion.py` | pokeemerald-expansion readers, for the modern layout (Imperium) and the old one (Inclement): species, forms, moves, abilities, learnsets, evolutions, items, trainer parties |
| `tgxdata/hack_build.py` | Builds the Emerald hacks and their difficulty variants (`HACKS`), then turns each into an overlay on its base (`overlay_hacks`) |
| `tgxdata/hack_checks.py` | Emerald hack spot checks for `validate.py`, each naming its source |
| `build_hacks.py` | Rebuilds only the Emerald hacks over an already built `data/` (the quick loop while working on one); `build.py` builds them too |
| `tgxdata/sprite_store.py` | Content-addressed sprite store, one per generation |
| `tgxdata/overlay.py` | ROM-hack overlays: merge patch and patch-file ops, mirroring the app's `OverlayResolver` (`docs/multi-gen.md`) |
| `tgxdata/remote.py` | Pinned GitHub file fetcher: raw files at a commit, rate-limited, cached under the source cache's `remote/`, 404s remembered |
| `tgxdata/pokeapi.py` | PokeAPI over its static mirror (PokeAPI/api-data at the commit in `sources.lock.json`): resources, indexes, per-generation type charts |
| `tgxdata/typechart.py` | The Gen 1, Gen 2–5 and Gen 6+ type charts, checked against PokeAPI by `tests/test_typechart.py` |
| `tgxdata/platinum.py` | pokeplatinum: the files a build needs (`needed`), `fetch()`, and read access to the cache (`Source`) |
| `tgxdata/platinum_curated.py` | Hand-written Platinum knowledge: places in story order with their gates, bosses, gifts and statics, item gifts |
| `tgxdata/platinum_checks.py` | Platinum spot checks for `validate.py` |
| `tgxdata/dp.py` | Diamond and Pearl sources: PokeAPI, nuzlocke.data, Bulbapedia pages pinned by revision (`dp_bulbapedia.lock.json`); `fetch()` |
| `tgxdata/dp_curated.py` | Hand-written Diamond and Pearl knowledge: places in D/P order with gates, badge order, bosses and where they fall on the timeline, tutors, specials, item places |
| `tgxdata/dp_encounters.py` | PokeAPI's per-slot encounter records turned into Platinum-shaped tables (time, swarm, Poké Radar and GBA-slot variants), the daily pools, honey trees |
| `tgxdata/dp_wiki.py` | Bulbapedia readers: item lists and Generation IV catch tables |
| `tgxdata/dp_xcheck.py` | PokeAPI against Bulbapedia, per place and method; `EXPLAINED` lists the known differences |
| `tgxdata/dp_checks.py` | Diamond and Pearl spot checks for `validate.py` |
| `build_dp.py` | Builds Diamond and Pearl and `data/shared/diamond_pearl` from the built Platinum data |
| `tgxdata/hgss.py` | pokeheartgold: the files a build needs, `fetch()`, and read access to the cache (`Source`: JSON, text, message banks, NARCs) |
| `tgxdata/hgss_curated.py` | Hand-written HGSS knowledge: places in story order with their gates, bosses and rematches, specials, roamers, version-only gifts |
| `tgxdata/hgss_checks.py` | HeartGold and SoulSilver spot checks for `validate.py` |
| `build_hgss.py` | Builds `data/games/{heartgold,soulsilver}` and `data/shared/heartgold_soulsilver` |
| `tgxdata/gen5.py` | Gen 5 sources: pokebw2 (files and cached folder listings), Black's trainer archives (NARC reader), nuzlocke.data's leagues, PokeAPI, Smogon's gen5 sets; `fetch()` |
| `tgxdata/gen5_curated.py` | Hand-written Gen 5 knowledge: places in story order with their gates, bosses, HM places, specials, grottoes' places, field-zone folds, extra places and the tutor tables |
| `tgxdata/gen5_field.py` | Black 2 and White 2's field data: trainer placement, item balls, hidden items, gifts and shops from the zones' events and scripts, and the trainer personality (nature) algorithm |
| `tgxdata/gen5_checks.py` | Black, White, Black 2, White 2 and Challenge Mode spot checks for `validate.py` |
| `build_gen5.py` | Builds the four Gen 5 games, the Challenge Mode overlays and `data/shared/gen5` |
| `tgxdata/gen6.py` | Gen 6 sources: PokeAPI, Bulbapedia pages (pinned by revision), nuzlocke.data's leagues, PokeAPI's sprites, Smogon's gen6 sets; `fetch()` |
| `tgxdata/gen6_curated.py` | Hand-written Gen 6 knowledge: places in story order with their gates, bosses (and where they fall on the timeline), key gifts, specials, rule hints, status |
| `tgxdata/gen6_checks.py` | X, Y, Omega Ruby and Alpha Sapphire spot checks for `validate.py`, with the `/moves/6` cross-check |
| `build_gen6.py` | Builds the four Gen 6 games and `data/shared/{x_y,omega_ruby_alpha_sapphire,gen6}` |
| `tgxdata/gen7.py` | Gen 7 sources: PKHeX's resources (personal, learnset, egg, evolution and wild tables, text, the gift and static lists), Bulbapedia pages (pinned by revision), pinned files (Project Pokémon's trainer dump, SciresM's encounter dumps), sprites, Smogon's gen7 sets; `fetch()` |
| `tgxdata/gen7_wiki.py` | Bulbapedia wikitext readers for Gen 7: `{{Catch/entry7}}` rows (day and night, SOS allies, Island Scan days), `{{Party}}` and Pokémon cards, item lists and the Alola TM table |
| `tgxdata/gen7_curated.py` | Hand-written Gen 7 knowledge: places in story order with their gates, the Z-Crystals as badges, Poké Rides, bosses (Totems, captains, kahunas, Hau and the champion variants), key gifts, specials' gates, rule hints |
| `tgxdata/gen7_checks.py` | Sun, Moon, Ultra Sun and Ultra Moon spot checks for `validate.py` |
| `build_gen7.py` | Builds the four Gen 7 games and `data/shared/{sun_moon,ultra_sun_ultra_moon,gen7}` |
| `tgxdata/bdsp.py` | Brilliant Diamond and Shining Pearl sources: PKHeX files, the FieldEncountTable and Grand Underground tables, Bulbapedia pages pinned by revision (`bdsp_bulbapedia.lock.json`), PokeAPI moves and items, Smogon's SS sets; `fetch()` |
| `tgxdata/bdsp_curated.py` | Hand-written BDSP knowledge over Diamond and Pearl's: new places, the Hideaways and their stages, specials, the TM field moves, rule hints |
| `tgxdata/bdsp_checks.py` | Brilliant Diamond and Shining Pearl spot checks for `validate.py` |
| `build_bdsp.py` | Builds Brilliant Diamond and Shining Pearl and `data/shared/brilliant_diamond_shining_pearl` from the built Diamond and Pearl data |
| `tgxdata/gen8.py` | Gen 8 sources: PKHeX's Sword and Shield resources (personal, learnset, egg, evolution and wild tables), PokeAPI areas and forms, Bulbapedia pages (pinned by revision), sprites, Smogon's gen8 sets; `fetch()` |
| `tgxdata/gen8_curated.py` | Hand-written Gen 8 knowledge: places in story order (the Wild Area's zones), gates (badges, Water Mode, weather, raid stars), bosses, key gifts, specials, corrections to PokeAPI's tables, rule hints |
| `tgxdata/gen8_checks.py` | Sword and Shield spot checks for `validate.py` |
| `tgxdata/gen9.py` | Gen 9 sources: PKHeX's Scarlet and Violet resources (personal, learnsets, evolutions, wild, fixed and Tera Raid tables, statics), Bulbapedia pages (pinned by revision), PokeAPI, sprites, Smogon's gen9 sets; `fetch()` |
| `tgxdata/gen9_wiki.py` | Reads Bulbapedia's `{{Catch/entry9}}` spawn rows (biome, terrain, time weights, versions) and the TM list |
| `tgxdata/gen9_curated.py` | Hand-written Gen 9 knowledge: places in the recommended order with their PKHeX locations, gates (ride abilities, badge counts, raid stars), bosses (`before_gym`, `requires`), specials, explained league differences, rule hints |
| `tgxdata/gen9_checks.py` | Scarlet and Violet spot checks for `validate.py` |
| `build_gen8.py` | Builds Sword and Shield and `data/shared/{sword_shield,gen8}` |
| `tgxdata/gen4_trainers.py` | The Gen 4 trainer personality (`TrainerData_BuildParty`): nature, ability and gender |
| `tgxdata/renegade.py` | Renegade Platinum's docs: pinned and sha-checked reads, `fetch()`, a parser per document, and the name lookups that fail on an unknown name |
| `tgxdata/renegade_curated.py` | Hand-written Renegade Platinum knowledge: doc places and trainer sections onto Platinum's areas, the added battles and their order, nuzlocke.app ids, the new moves and items, gifts and statics with their gates |
| `tgxdata/renegade_build.py` | Builds Renegade Platinum and its Classic variant over Platinum, then diffs each into an overlay |
| `tgxdata/renegade_checks.py` | Renegade Platinum spot checks for `validate.py`, each citing a doc line, plus nuzlocke.app's `renplat` list as a second source |
| `build_renegade.py` | Builds `data/games/renegade_platinum` and `renegade_platinum_classic` |
| `tgxdata/redux.py` | Redux's docs: pinned and sha-checked reads, `fetch()`, a parser per document, and the name lookups that fail on an unknown name |
| `tgxdata/redux_curated.py` | Hand-written Redux knowledge: doc places and trainer sections onto Black 2's areas, bosses with nuzlocke.app ids, mini-bosses and Challenge Mode's Lance, gifts, statics, trades and TM places |
| `tgxdata/redux_build.py` | Builds both Redux versions and their Challenge Modes over Black 2 and White 2, then diffs each into an overlay |
| `tgxdata/redux_checks.py` | Redux spot checks for `validate.py`, each citing a doc line, plus nuzlocke.app's `blazevolt2` lists as a second source |
| `build_redux.py` | Builds `data/games/blaze_black_2_redux`, `volt_white_2_redux` and their `_challenge` variants |
| `tgxdata/sgss.py` | Sacred Gold and Storm Silver's docs: pinned and sha-checked reads, `fetch()`, a parser per document, nuzlocke.data's lists and the wiki's generated pages, and the name lookups that fail on an unknown name |
| `tgxdata/sgss_curated.py` | Hand-written Sacred Gold and Storm Silver knowledge: doc places and trainer sections onto HeartGold's areas, the added battles and Kanto's order, nuzlocke.app ids, the move edits and new items, specials and item changes with their gates |
| `tgxdata/sgss_build.py` | Builds Sacred Gold, Storm Silver and their Classic variants over HeartGold and SoulSilver, then diffs each into an overlay |
| `tgxdata/sgss_checks.py` | Sacred Gold and Storm Silver spot checks for `validate.py`, each citing a doc line, plus nuzlocke.app's lists as a second source |
| `build_sgss.py` | Builds `data/games/sacred_gold`, `storm_silver` and their `_classic` variants |
| `tgxdata/radred.py` | Radical Red's sources: pinned and sha-checked reads of the dex, the sheets, the ROM extraction, the wiki and nuzlocke.data, and `fetch()` |
| `tgxdata/radred_curated.py` | Hand-written Radical Red knowledge: dex places onto FireRed's areas, milestones and their gates, bosses in the official order, starters by type, gifts, statics and trades with their notes |
| `tgxdata/radred_xcheck.py` | Radical Red's cross-checks: wild tables against the sheet, learnsets against the wiki, boss teams against both trainer docs, species and caps against the ROM |
| `tgxdata/radred_build.py` | Builds Radical Red and its Hardcore mode over FireRed, then diffs each into an overlay |
| `tgxdata/radred_checks.py` | Radical Red spot checks for `validate.py`, each citing a line of the official documents |
| `build_radred.py` | Builds `data/games/radical_red` and `radical_red_hardcore` |
| `tgxdata/runbun.py` | Run & Bun's sources: pinned reads of the docs, sheets (xlsx), dex files and calculators, `fetch()`, the synthesized tree, and parsers for Trainer Battles.txt, the cap list and the calculators' sets |
| `tgxdata/runbun_curated.py` | Hand-written Run & Bun knowledge: doc sections onto Emerald's maps, the bosses in the hack's order with nuzlocke.app ids, gates, specials |
| `tgxdata/runbun_build.py` | Builds Run & Bun over the synthesized tree (a `HackBuild` with the docs' trainers, bosses, items and specials), cross-checking the wild tables against the sheet and every set against both calculators |
| `tgxdata/runbun_checks.py` | Run & Bun spot checks for `validate.py`, each citing its source, plus nuzlocke.app's `emrunbun` lists |
| `build_runbun.py` | Builds `data/games/run_and_bun` |
| `tgxdata/kaizo.py` | Emerald Kaizo's sources: pinned and sha-checked reads of the recompilation, the ROM dump, Kaizo Dex and nuzlocke.data, and `fetch()` |
| `tgxdata/kaizo_curated.py` | Hand-written Emerald Kaizo knowledge: bosses with nuzlocke.app ids and timeline places, the hack's gifts and statics, Cave of Origin's linked floors, the tables where the encounter sheet disagrees |
| `tgxdata/kaizo_xcheck.py` | Emerald Kaizo's cross-checks: the 1.0 build against the ROM dump (species, moves, learnsets, trainers), wild tables against the encounter sheet, 1.1 trainers against Kaizo Dex, bosses and routes against nuzlocke.app; every difference explained or the build fails |
| `tgxdata/kaizo_build.py` | Builds Emerald Kaizo from the recompilation (a `HoennGameBuild`), then diffs it into an overlay on Emerald |
| `tgxdata/kaizo_checks.py` | Emerald Kaizo spot checks for `validate.py`, each citing its source |
| `build_kaizo.py` | Builds `data/games/emerald_kaizo` |
| `tgxdata/unbound.py` | Unbound's sources: pinned and sha-checked reads of CFRU, DPE, the dex, the sheets, the pastes and nuzlocke.data, and `fetch()` |
| `tgxdata/unbound_curated.py` | Hand-written Unbound knowledge: maps onto places, gates, bosses in story order with their sheet sections and nuzlocke.app ids, caps, specials, TM and HM places |
| `tgxdata/unbound_xcheck.py` | Unbound's cross-checks: wild tables against the Location Guide, boss teams against the pastes and nuzlocke.app |
| `tgxdata/unbound_build.py` | Builds Unbound and its Difficult and Insane variants over FireRed, then diffs each into an overlay |
| `tgxdata/unbound_checks.py` | Unbound spot checks for `validate.py`, each citing its source |
| `build_unbound.py` | Builds `data/games/unbound`, `unbound_difficult` and `unbound_insane` |
| `build_gen1.py` | Builds `data/games/{red,blue,yellow}` and `data/shared/gen1` (types, moves, machines, Smogon RBY sets, sprites) |
| `build_platinum.py` | Builds `data/games/platinum` and `data/shared/platinum` (types, moves, machines, abilities, natures, Smogon DPP sets, sprites) |
| `tests/` | stdlib unittest: `python3 -I -m unittest discover -s tools/data/tests -t tools/data`. `golden/` holds the pinned PokeAPI type charts and the damage-formula goldens (`damage_reference.py`, a port of @smogon/calc's mechanics) |
| `build.py` | Assembles and writes JSON (`data/games`, `data/shared`; not `data/registry.json`) |
| `validate.py` | Checks |

The output format is specified in [`docs/data-schema.md`](../../docs/data-schema.md).
