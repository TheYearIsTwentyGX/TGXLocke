# TGXLocke feature inventory

Sources: `domtronn/nuzlocke.app` source (routes, store, settings, states), live `nuzlocke.app/api/route/lg.json` and `/api/league/lg.fire.json`, `pret/pokefirered` tree, and PokeAPI. Items marked (inferred) come from component file names, not read code. Section 2 (rule variants, FRLG mechanics, competitor comparison) is from general knowledge, not fetched this session; I did not browse competing trackers.

## 1. What nuzlocke.app does today

**Saves / game management**
- **P0** Multiple runs: each save has id, name (max 26 chars), game, created/updated timestamps, per-save settings and an attempts counter. The load screen sorts by last updated.
- **P0** New game: pick a game (filter by generation or ROM hacks) and a difficulty variant where the game has one; name defaults to "<Game> Nuzlocke".
- **P0** Delete save with confirmation.
- **P2** "Randomize" on creation pre-fills every route with a random encounter (meant for overworld-encounter games).
- **P2** ROM hack support via patch files overriding items, moves, abilities, stats and types (Radical Red, Run & Bun, etc.).

**Route / encounter tracker (main screen)**
- **P0** One ordered list in game-progression order, mixing route rows and boss cards. One encounter slot per location.
- **P0** Fields per encounter: Pokémon, nickname, status, nature, a hidden flag and death details. It does not record ability, held item, level, gender or moves.
- **P0** Statuses: Captured, Received (gift), Shiny, Traded, Missed, Dead, Trash. Available = Captured/Received/Traded/Shiny; Unavailable = Missed/Dead/Trash, which greys the row and removes the Pokémon from the team.
- **P0** Encounter suggestions: the Pokémon picker is pre-filtered to that route's species. For LG this is a flat species list with no rates, methods or levels.
- **P0** Starter row with a starter-type selector (fire/water/grass) that switches rival teams (`lg.fire.json`, `lg.water.json`, `lg.grass.json`).
- **P0** Evolve button; split evolutions open a chooser.
- **P0** Add-to-team / remove-from-team from the row (team capped at 6).
- **P1** Custom locations: insert after any row, rename, delete.
- **P1** Hide a location: wipes its data and removes it from the run; reset from Settings.
- **P1** Search by route, boss, species, nickname or status. Filters: Nuzlocke (all), Routes (all/upcoming/planned/missed), Bosses (all or by group: gym-leader, rival, evil-team, and likely elite-four), Upcoming.
- **P1** Planned encounters: a Pokémon set with no status counts as "planned".
- **P1** Hidden/"Reveal" encounters: blurred until tapped (used by Randomize).
- **P1** External info link per route and Pokémon.
- **P2** Jump-to-boss/route navigation, progress modal (inferred), status-change particle animations.

**Death handling**
- **P0** Marking Dead opens a death modal (inferred from the form files): killed by boss, trainer or wild encounter; opposing Pokémon; location; capture level and defeat level; generated epitaph text.
- **P0** Permadeath setting: once Dead, status is locked.
- **P1** Graveyard page: gravestones with epitaphs and a fog effect.

**Dupes clause**
- **P0** Three modes: Off, Highlight, Hide (dupes removed from suggestions).
- **P0** Matching is by evolution line, across Captured/Received/Traded/Dead/Trash. Shiny status is exempt, which acts as a built-in shiny clause.
- **P1** "Missed Dupes" toggle: missed encounters also count as dupes.
- **Done (TGXLocke extra)** Lockout warnings: open slots and new families as a bipartite matching; a catch that lowers the most encounters still possible is flagged on the route row and in the picker (`domain/logic/EncounterLockout.kt`, see `docs/design.md`, Encounter lockout).

**Bosses / level caps**
- **P0** Inline boss cards for gyms, rivals, evil team and (not seen in the truncated data) the Elite Four. Each shows the full team: level, moves (type, power, category, effect), ability, held item, types, base stats.
- **P0** Level caps setting: Off / Gyms / Gym & Rival / Everything.
- **P1** Team Size Caps setting: shows the boss's team size as a restriction.
- **P1** Mark boss as beaten and record the team used (`__teams`); the box can then filter by badge (inferred for the marking UI).
- **P1** Boss advice (inferred from `utils/advice`): per-boss type weaknesses, damage estimates, physical/special split and recommended team from your box.
- **P2** Compare view: your Pokémon vs the boss's, stats and moves (inferred).

**Team / Box**
- **P0** Box page: cards for all available Pokémon; team of 6 with drag-and-drop.
- **P0** Evolve and kill from the box.
- **P1** Filter by type (with counts) or by badge-winning team; sort by any base stat, total or type.
- **P1** Team analysis modal: type coverage, weaknesses and summary (inferred).
- **P2** Minimal card toggle; mini team builder (inferred).

**Share / import / export**
- **P0** Export and import a save as a QR code or text code.
- **Done (TGXLocke)** Import a nuzlocke.app save file (`.nzsav`, FireRed and LeafGreen) as a new run, with a report of anything that did not map (`domain/logic/NzsavImport.kt`).
- **P2** Shareable hosted link (`/drop/[id]`).
- No accounts or cloud sync: everything lives in localStorage.

**Settings / themes**
- **P0** Per-save toggles: encounter suggestions, nickname clause, dupe clause, missed dupes, level caps, team size caps, permadeath.
- **P1** Light/dark mode; type-colour theme options.
- **P2** Greenscreen background (green/blue) for streamers.

**Other**
- **P2** Static per-game guides pages (boss summaries, links).
- Not present: Soul Link, custom rule text, a standalone Pokédex, learnsets, encounter rates, item/TM locations, a real randomizer mode (you just turn suggestions off).

## 2. Additions for a superior FRLG companion

**Encounter data depth**
- **P0** Per-location tables by method (grass, cave, surf, Old/Good/Super Rod, Rock Smash) with % rate and level range, split FR vs LG.
- **P0** "First encounter odds" after removing dupes, so the user sees real probabilities under dupes clause.
- **P0** Availability gating per method: e.g. rod obtained, Surf (HM03 + Soul Badge), Rock Smash (One Island), Silph Scope for Pokémon Tower ghosts, Poké Flute for Snorlax. Unreachable methods are greyed.
- **P0** Sub-areas: the user chooses per run whether Mt. Moon floors, Safari Zone areas (Center, 1, 2, 3), Pokémon Tower floors, Seafoam, Victory Road and Cerulean Cave are one encounter or one per area/floor.
- **P1** LG vs FR exclusives flagged. LG has Sandshrew, Vulpix, Bellsprout, Slowpoke, Staryu, Magmar, Pinsir and others; FR has Ekans, Oddish, Growlithe, Psyduck, Shellder, Electabuzz, Scyther and others.
- **P1** Sevii modelling: Islands 1–3 after Blaine; 4–7 and Cerulean Cave after E4 plus National Dex (60 owned) and the Ruby/Sapphire quest. Include Berry Forest, Altering Cave (Zubat only without events), Tanoby Ruins Unown (after the Tanoby Key puzzle), Mt. Ember, Icefall Cave, Lost Cave, Pattern Bush.
- **P1** National Dex evolution gate: Golbat→Crobat, Chansey→Blissey, Eevee→Espeon/Umbreon, Onix/Scyther/Seadra/Porygon trade-item evolutions are blocked pre-E4. Warn in the evolution picker.
- **P1** Trade-evolution toggle (Kadabra, Machoke, Graveler, Haunter): allowed, or "evolve at level X" house rule.

**Static / gift / special encounters (each a configurable slot)**
- **P0** Rule "gifts/statics are separate encounters vs consume the area's encounter", with per-item overrides.
- **P0** Gifts: starter, Magikarp salesman (Route 4 Pokémon Center), Celadon Eevee, Saffron Hitmonlee/Hitmonchan choice, Silph Co. Lapras, fossil choice (Helix/Dome) plus Old Amber, Togepi egg (post-game).
- **P0** Statics: two Snorlax, Electrode at the Power Plant, Hypno in Berry Forest, Articuno/Zapdos/Moltres, Mewtwo; roaming beast determined by starter (post-game).
- **P1** Game Corner prizes with LG-specific list and coin costs (Abra, Clefairy, Pinsir, Dratini, Porygon).
- **P1** In-game trades with what they require and LG-specific partners (Mr. Mime, Jynx, Farfetch'd, Nidoran variants, Lickitung, Electrode, Tangela, Seel).
- **P2** Event-only items (Lugia/Ho-Oh/Deoxys tickets) hidden by default.

**Rules engine**
- **P0** Rule presets (Classic, Hardcore, custom) with free-text custom rules shown on the run.
- **P0** Hardcore toggles: level caps enforced with a warning when a team member exceeds the next cap, no items in battle, Set mode, and no overlevelling.
- **P1** Clauses: Shiny, Static, Gift, Species/Dupes (line vs species), a Safari Zone policy, a "first encounter per rod" option, whiteout = run over vs box revival, and a limit on Pokémon Center visits.
- **P1** Attempts counter with run history: failed-run archive and cause of wipe.
- **P2** Soul Link (paired encounters, linked deaths, shared type restriction), Wedlocke, Monotype, and a randomizer mode (free species entry, no suggestions).

**Battle prep**
- **P0** All boss fights with exact FRLG teams: 8 gyms, the rival fights (per starter), Giovanni ×3, E4 + Champion, and the E4 rematch teams.
- **P1** Notable regular trainers per route (level, team), a route's max trainer level, and optional/missable trainers.
- **P1** Gen 3 damage calculator: type-based physical/special split, badge stat boosts, IV/EV/nature inputs.
- **P1** Speed-tier and "who outspeeds / who OHKOs" matrix vs the next boss.

**Pokémon data**
- **P0** FRLG-specific learnsets: level-up, TM/HM compatibility, the move tutors (15 one-time tutors plus the Cape Brink starter moves) and egg moves.
- **P0** TM/HM/key-item location list with checkboxes, including purchasable TMs (Celadon Dept. Store, Game Corner).
- **P0** Per-Pokémon record: level, ability (the Gen 3 slot), nature, gender, held item, four moves, met level.
- **P1** Evolution methods and levels, plus "next move learned at" hints.
- **P1** IV estimator from stats; Hidden Power type.
- **P2** Item checklist (hidden items via Itemfinder, Rare Candies, evolution stones, Leftovers under the Snorlax spots).

**App-level**
- **P0** Fully offline with bundled data; a Room database; JSON export/import as a file.
- **P1** Timeline/journal of events (catches, deaths, badges) and a shareable run-summary image.
- **P1** Undo and edit history; auto-backup.
- **P2** Read a `.sav` file to auto-sync party and box (as PKHeX and Ironmon-style trackers do).

## 3. Data sources

1. **`pret/pokefirered`** (ground truth; paths confirmed in the repo tree):
   - `src/data/wild_encounters.json`: per-map land, water, rock-smash and fishing tables with slot rates and rod groups, and FireRed/LeafGreen-suffixed labels.
   - `src/data/trainers.h` and `src/data/trainer_parties.h`: all trainers and bosses.
   - `src/data/pokemon/level_up_learnsets.h`, `tmhm_learnsets.h`, `tutor_learnsets.h`, `egg_moves.h`, `evolution.h`, `species_info.h`.
   - `src/data/ingame_trades.h`, `src/data/items.json`, `src/roamer.c`.
   - `data/scripts/item_ball_scripts.inc` and the per-map `data/maps/*/scripts.inc` for item/TM balls, gifts and statics; `data/maps/map_groups.json` for map names.
2. **PokeAPI**:
   - `https://pokeapi.co/api/v2/version-group/firered-leafgreen` (id 7; versions `firered` = 10, `leafgreen` = 11).
   - `/location-area/{name}` (e.g. `kanto-route-1-area`) for per-version encounters.
   - `/pokemon/{id}`, filtering moves by `version_group_details`.
   - `/machine/` for TM-to-move mapping.
   - Sprites from the `PokeAPI/sprites` repo (`sprites/pokemon/versions/generation-iii/firered-leafgreen/`).
3. **nuzlocke.app's own data**:
   - `https://nuzlocke.app/api/route/lg.json` for route and boss ordering.
   - `https://nuzlocke.app/api/league/lg.{fire,water,grass}.json` for boss teams.
   - The `domtronn/nuzlocke.data` repo holds the raw text sources.
   - Cross-check against pret: the LG data has typos ("Fuschia", "Erica") and lumps gifts/prizes into city rows.
4. **Bulbapedia** for human-curated lists: TM/HM locations, in-game trades, Game Corner prizes, Sevii and National Dex gating, version exclusives, plus the "Nuzlocke Challenge" page for rule variants.
5. **Serebii** FRLG section (`serebii.net/fireredleafgreen/`) as a second check on gifts, tutors and item locations; `smogon/damage-calc` (Gen 3 mode) for damage-formula reference.

Recommendation: generate the bundled dataset from pret at build time, using PokeAPI only for sprites, names and flavour text, and Bulbapedia/Serebii only for manual verification.
