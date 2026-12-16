# TGXLocke design: Trail map

The tracker is drawn as a **route line**: the run's places, in progression order, threaded on one vertical line like a transit map. Each stop's node shows its encounter state. Bosses are wider stops, capsules carrying their level cap. The line turns leaf green up to the furthest stop the player has dealt with.

That line is the one memorable element. Everything else stays quiet: a cool lichen ground, pine ink, one typeface, and colour spent only on meaning.

Why a route line: a Nuzlocke run is a sequence of places, and the order is what makes the rules work. "First encounter per area" and "next level cap" are both questions about where you are on the line. The structure carries information, so it is not decoration.

Code: `ui/theme/` holds the tokens below, and `ui/components/` holds the patterns.

## Principles

1. **The line is the interface.** Show progress by position on the line, not with progress bars or percentage rings.
2. **Shape before colour.** Every encounter state has its own node shape, so the line still reads in greyscale and for colour-blind players.
3. **Colour means something.** Leaf green means you have it, berry red means it died, gold means the level cap. No gradients, no tinted decoration, and no colour used only for brand.
4. **Thumb first.** Primary actions sit in the bottom half of the screen: the nav bar, the picker's status buttons, the full-width create buttons. The exception is the Discard and Save pair on a sheet that holds a draft, which stays at the sheet's top where the form can't scroll it away. Logging an encounter takes three taps: the row, the species, then Captured.
5. **Big numbers, small words.** The one number that matters (the next level cap, or a level) is set huge in condensed type. Labels are short, in sentence case.

## Palette

Source: `ui/theme/Color.kt`, which defines `LockeColors` and `LightLocke`/`DarkLocke`. Read the colours through `Locke.colors`. Material's `colorScheme` is mapped from these colours, so stock M3 components fit in.

| Token | Light | Dark | Use |
|---|---|---|---|
| ground | `#ECF0EA` lichen | `#0D1712` forest night | screen background |
| surface | `#F7F9F5` | `#15211A` | rows, sheets, panels |
| surfaceRaised | `#FFFFFF` | `#1D2B23` | the selected run, segment track, sheet status bar |
| ink | `#13251C` pine | `#E1EBE3` | text |
| inkMuted | `#55665B` | `#9AAB9F` | secondary text, open nodes |
| line | `#C9D3CB` | `#2E3E34` | the route line, field outlines |
| lineStrong | = ink | = ink | selected pills, upcoming boss capsules |
| leaf | `#2E7A4C` | `#7DD29A` | Captured, the travelled line, primary actions |
| leafSoft | `#D3EBD9` | `#1F3D2A` | selected species and starter |
| tide | `#2A6A8E` | `#82C2E3` | Received |
| ochre | `#9A5B22` | `#E0A46A` | Traded |
| gold / goldInk | `#D4A21C` / `#7D5A00` | `#EBC35C` | Shiny, the level cap, warnings (goldInk is for gold text on light) |
| berry | `#B0263F` | `#F28196` | Dead, destructive actions |
| slate | `#7C877F` | `#7F8C84` | Missed, Released |

Type colours (`PokemonType.color()`) are toned down from the games' set so they sit on lichen and pine. They are lightened by 18% in dark mode. They appear only in the dex token, type chips and move dots.

The design avoids violet in its own palette. Violet appears only where a Pokémon type calls for it (Poison, Ghost, Dragon).

## Type

Source: `ui/theme/Type.kt`. The one face is **Archivo**, a variable font bundled at `res/font/archivo.ttf` under the OFL (`docs/licenses/Archivo-OFL.txt`). Its two axes are weight (100–900) and width (62–125). It is used at four widths, the way route signage is:

| Family | Width | Weights | Roles |
|---|---|---|---|
| `ArchivoWide` | 118 | 600–800 | headlines, place names, Pokémon names (`headline*`, `titleLarge/Medium`) |
| `ArchivoText` | 100 | 400–700 | reading text (`body*`, `titleSmall`) |
| `ArchivoNarrow` | 85 | 500–700 | labels, chips, buttons (`label*`) |
| `ArchivoCondensed` | 62 | 600–900 | numerals: level cap, levels, counts (`display*`) |

The scale is about 1.25, with a deliberate jump at display size:

- display: 88, 56, 36
- headline: 30, 24, 20
- title: 19, 16, 14
- body: 16, 14, 12
- label: 15, 13, 11

Labels and displays use tabular figures (`tnum`). Rules:

- Sentence case everywhere. Never all caps, and no letter-spaced eyebrow labels above headings.
- Don't accent one word of a heading with colour or italics.
- A number that matters goes in `display*`, and its label sits beside it in `labelLarge`, muted.

## Shape

Source: `ui/theme/Shape.kt`. The radius follows hierarchy, not one value everywhere:

| Token | Radius | For |
|---|---|---|
| `sheet` | 28 top | bottom sheets: things you hold |
| `panel` | 20 | run rows on the run list |
| `slot` | 16 | team rows, buttons, species rows, boss rows |
| `field` | 12 | text fields, the nature picker |
| `chip`/`node` | full | filter pills, segments, route nodes, capsules |

Two shapes carry meaning:

- The **gravestone** (`PartyTab.kt`): 48dp shoulders over a 6dp base, used only for the graveyard.
- The **dashed slot**: an open team slot.

## Encounter states (the node vocabulary)

`StatusNode` in `ui/components/Tokens.kt`:

| State | Node |
|---|---|
| Not yet (no species) | hollow ring, muted |
| Planned (species set, no status) | ink ring with a centre dot |
| Captured / Received / Traded | filled with leaf, tide or ochre |
| Shiny | filled gold with a four-point sparkle cut out |
| Missed | slate ring with a slash |
| Dead | berry disc with a white cross |
| Released (Trash) | slate disc with a bar |

The status sits beside the species as a `StatusLabel` in the same colour. A row whose status is unavailable (Missed, Dead or Released) is drawn at 60% opacity.

## Components and patterns

- **Route line rows** (`RouteTab.kt`). The node column is 56dp wide, with the line at x = 28dp, 4dp wide.
  - A place's first slot is the title row (68dp minimum, 22dp node, place name in `titleMedium`). Extra slots (rods, gifts, statics, trades) are sub-rows (52dp, 14dp node) labelled "Old Rod: …".
  - Long-press a place to rename it, add a place after it, or hide it.
  - In a game whose story is free (Scarlet and Violet), the place's menu also has "Move up" and "Move down", and a boss stop gets a long-press menu with the same two. A move that would break a gate is refused with a snackbar naming what is missing ("Sea needs Titan first."). A boss placed by gym count (Nemona) has no menu.
- **Bosses tab reorder** (`BossesTab.kt`). In a free-story game, a "Reorder" pill leads the filter row (it reads "Done" while on). Reorder mode adds a line under the pills ("The recommended order…" or "Your own order. The level cap follows it.", with a "Back to recommended" text button) and a column of up and down chevrons at the end of each row the player can move. Arrows step within the current filter. Renders: `docs/screenshots/story-order-{bosses,route}-{light,dark}.png`.
  - Boss stops sit on a `surface` band with a `CapCapsule`. The capsule is gold for the next cap, leafSoft once the boss is beaten, and ink while it is upcoming.
- **Run header** (`RunHeader.kt`). The run name, in wide type, is the run switcher. Below it is the next level cap as an 88sp condensed gold numeral, with "Level cap" and the boss beside it, then a one-line tally. Custom rules show in a small panel.
- **Dex token** (`DexToken`). The species' FRLG sprite on a `surfaceRaised` disc, ringed by its types (split half and half for dual types; the ring is 7.5% of the size, 2–4dp). Under 48dp it draws the 32px party icon, which is made for small sizes; from 48dp up, the 64px front sprite. Sprites are pixel art: cropped to their opaque pixels, scaled by a whole number with nearest-neighbour sampling (never smoothed), and centred. With no species it is a dashed ring with "?".
- **Encounter sheet** (`sheets/EncounterSheet.kt`).
  - An empty slot opens on the picker. The order is: gate pills ("Need Old Rod", tap to mark it as obtained), the search field, then species rows sorted reachable first and dupes last. Each row shows its method, rate, "% now" (odds after dupes) and levels.
  - Choosing a species raises the status bar. A wide primary button picks the slot's natural status (Captured, Received for gifts and the starter, Traded for trades), next to Missed. Under them are text buttons for the other statuses and "Plan it". One tap logs the encounter and closes the sheet.
  - A filled slot opens on its details: status pills, team, evolve and death actions, nickname, levels, gender, ability, nature, held item and four moves, under a Discard and Save header.
  - The typed-in details are a draft until Save. An empty slot has no draft, so its picker has a plain title and no header buttons. A status tap or an evolution while editing keeps the draft: fields the player changed stay, the rest follow the saved Pokémon (`Drafts.rebase`).
- **Guarded sheets** (`sheets/GuardedSheet.kt`). The encounter, death and end-attempt sheets hold drafts. Renders: `docs/screenshots/sheet-{edit,edit-scrolled,death,end-attempt}-{light,dark}.png`.
  - **Header** (`SheetHeader`). A row that stays put while the form scrolls: *Discard* on the left, the title, and the one committing action on the right. There is no second button at the bottom. Discard closes at once, without asking, and turns berry when there is something to lose. *Save* is muted until something changed. *Mark as dead* and *End attempt* are berry and always live, since their defaults are the common case.
  - **Focus.** A tap on anything but a text field, empty space included, drops text focus before the control acts, so the keyboard stays down after a picker closes. Every text field in a guarded sheet needs `Modifier.textFieldTap()`.
  - **Leaving.** With unsaved changes (`Drafts.isDirty`), a swipe down, a scrim tap or Back stops and asks "Discard changes?" (Discard in berry, Keep editing as the way out). With nothing to lose they close at once. Lists inside a sheet never drag it: scrolling past the top of a form stays in the form, and only a drag on the handle or the sheet's top moves it. Run settings asks the same way before leaving an unsaved run name. Render: `docs/screenshots/discard-{light,dark}.png`.
- **Move picker** (`sheets/MovePicker.kt`). A move slot opens a sheet listing every move the Pokémon could know, each once, with its ways of learning it ("Lv 22, TM"): level-up moves reached by now (latest first), upcoming ones (drawn quieter), pre-evolution moves, then TM/HM, tutor and egg moves. Searching also finds any other move; text matching none can be kept as typed.
- **Death sheet**. It records the cause (Boss, Trainer, Wild or Other), the opponent, the place, the level and an epitaph. The epitaph writes itself until the player edits it. Its button is berry-coloured.
- **Boss alternates** (`BossDetailScreen.kt`, `BossesTab.kt`). A boss with several teams for one player (`alternate_teams`) gets a panel under the level cap: "Team 3 of 4" in leaf, that team's top level in `displaySmall`, a `PillSegments` switcher and one sentence on how the game picks (the data's note, then "Pick the one you want to prepare for."). Who to bring, the matchups and the damage calculator follow the pick. The cap reads "Highest level of the 4 teams"; only a rule known in advance lets a pick narrow it (`LevelCaps`). The bosses tab says "4 possible teams" under the boss. Mini-bosses are a group of their own (a filter chip on the bosses tab and the route's boss filter) and count toward the level cap only under "Every boss". Renders: `docs/screenshots/{boss-alternates,bosses-mini-boss}-{light,dark}.png`.
- **Pills** (`FilterPill`, `PillSegments`). Unselected pills are outlined in surface; the selected pill is filled pine (lineStrong) with ground-coloured text. They are never tinted primary.
- **Settings rows** (`ToggleRow`, `ChoiceRow`, `ActionRow`, `GroupHeading`). The whole row is the touch target (56dp minimum). Group headings use leaf `titleMedium` and have no divider lines.

## Team cards and the Pokémon screen

Code: `ui/party/PartyTab.kt`, `ui/party/PokemonScreen.kt`, `ui/party/LevelControls.kt`. Logic: `domain/logic/QuickLevel.kt`. Renders: `docs/screenshots/{party,pokemon,pokemon-dead}-{light,dark}.png`.

- **Level figure.** A level is a condensed numeral. With caps on, the next cap follows it as a small gold "/14". The numeral turns gold at or over a soft cap, berry over a hard cap.
- **Quick level button.** Each team card ends in a 48dp ring with "+1". A tap levels up; a long press takes a level back. A hard cap refuses a step past the cap (the ring is drawn muted, and a tap says why). A soft cap allows it, and the Undo snackbar says it went over. When the next level teaches a move or reaches an evolution level, the card says so in leaf: "Learns Vine Whip at 10". Levelling writes no journal entry, so the timeline isn't flooded.
- **Pokémon screen.** A tap on a team, box or graveyard card opens it read-only. Order: header (name, species, "Dex entry"), sprite with types, status and where it was met, the level set big against the cap, a berry panel if it died, then *Traits* (nature with its stat change, ability with its description, gender, held item), *Moves*, *Learns next* (the next three level-up moves), *Evolution*, *Base stats* and its own *Journal*. The bottom bar is for the thumb: Edit (the encounter sheet), −1, and a leaf "Level up to 14", with what that level brings above it. A dead Pokémon's bar has Edit only, and its cap, upcoming moves and evolution are left out.

## Nature grades

Code: `ui/components/NatureGradeMarks.kt`, read in `PokemonScreen.kt`, `EncounterSheet.kt` (`NaturePicker`), `PartyTab.kt` and `SpeciesScreen.kt`. Logic: `domain/logic/NatureGrades.kt`. Renders: `docs/screenshots/{pokemon,pokemon-branches,sheet-nature-picker,party,ref-species,ref-species-eevee}-{light,dark}.png`.

Each nature gets a grade (Great, Good, Neutral, Poor, Bad) and a one-line reason, graded against the line's final evolution: an Abra is graded as Alakazam. A line that branches gets one verdict per final form it can reach in this game ("As Vileplume", "As Bellossom"); Espeon and Umbreon are not branches in FRLG. The grade of a branched Pokémon is its best branch, since the player can still choose.

- **Mark.** Shape first: chevrons up for good (two for Great, one for Good), a flat bar for Neutral, chevrons down for bad (one for Poor, two for Bad). Colour follows: leaf for Great and Good, inkMuted for Neutral, goldInk for Poor (a warning), berry for Bad. The word always sits beside the mark.
- **Chip** (`NatureGradeChip`). The mark and the word on a 10% wash of the grade's colour, outlined at 45%, in the `chip` shape.
- **Pokémon screen.** Under the nature and its stat change ("+Spd −SpAtk"), a chip and the reason per branch, with "As Pidgeot" above the reason when the Pokémon will evolve.
- **Nature picker.** All 25 natures, best first, each with its stat change under the name and the mark and grade at the right ("Great as Vaporeon" when branched). The closed field shows the chosen nature's chip; neutral natures get none.
- **Team card.** Only Bad is flagged, quietly: the two-chevron mark and "Jolly, bad nature" in berry `labelSmall` under the place.
- **Species page.** *Best natures* after base stats: the Great natures per final form, with their stat change, and a muted note when the Gen 3 split matters ("Water is special in Gen 3, so Gyarados's physical attacks are Normal and Ground moves.").
- **Stat names.** HP, Atk, Def, SpAtk, SpDef, Spd in labels; full words (Attack, Special Attack, Speed) in sentences. The data ids (`spa`, `spd`, `spe`) are unchanged.

## Recommended moves

Code: `ui/reference/RecommendedMoves.kt`, on the species page (after *Best natures*) and the Pokémon screen (after *Learns next*; not for the dead). Logic: `domain/logic/Movesets.kt`, `StoryTiming.kt`. Renders: `docs/screenshots/{ref-species-moves-abra,ref-species-moves-gengar-smogon,ref-species-moves-snorlax-smogon,pokemon-moves}-{light,dark}.png`.

Recommendations are for the line's final form(s), "As Alakazam" above them when the Pokémon will evolve, and one block per branch.

- **Switch.** *In-game pick* against *Smogon ADV*, as `PillSegments`; the Smogon side only appears when Smogon has sets. Several sets get a scrolling row of `FilterPill`s ("Calm Mind Sweeper, OU").
- **In-game pick.** Built from moves the line learns in this game: the strongest STAB per type on the side it attacks from (the Gen 3 split is by type), then coverage for what those miss, then a setup or status move when it has fewer than four attacks. Moves only reachable late are marked down; egg moves are left out. The right column says why ("STAB", "Hits Rock and Ice super-effectively").
- **Move row.** Type dot, name, then how to get it: "Lv 36 as Kadabra, before it evolves", "TM29: Saffron City, Mr. Psychic's House, gift from Mr Psychic", "Tutor in Fuchsia City, one time only", "Egg move: breed it at the Four Island Day-Care". Other ways sit under it in `labelSmall` ("Also TM29"). The right column says when: "After Erika", "From the start", or "By luck" for Pickup-only TM10.
- **Not in this game.** A move the line can't learn here keeps its place, muted, with a berry "Not in <game>" (the run's game, e.g. LeafGreen or FireRed) beside it, and the closest move it can learn: "Try Thunderbolt: TM24 …". With none, it says so. Smogon's options the line can't learn are named in berry under the row.
- **Run Pokémon.** Moves it knows get a leaf tick and "Known". The next one it can get leads the block in leaf: "Next: Psychic at Lv 36", "Next: Ice Beam (TM13, already got)".
- **Footnote.** Muted, under the panel: how the in-game pick is made, or that a Smogon set is for level 100 battles.

## Encounter lockout

Code: `ui/components/LockoutMarks.kt`, read in `RouteTab.kt`, `EncounterSheet.kt` and `RunHeader.kt`. Logic: `domain/logic/EncounterLockout.kt`. Renders: `docs/screenshots/lockout-{route,pool,picker}-{light,dark}.png`, `lockout-header-light.png`.

Under the dupes clause, catching one family can leave a later place with nothing new. The warning is advice, so it is gold, not berry, and its shape carries the meaning: a small gold **triangle**, point up, beside a sentence in `goldInk`. It is the same register as "Needs a nickname".

- **Route row, named place.** When a catch would empty a named place the row says so: "Catching Sandshrew here leaves Route 9 with no new encounters. Do Route 9 first." Up to three lines, hung from the triangle. When several places would be emptied, they all want the same family, so the advice is "Do one of them first." A row down to one new family says so in a muted label ("Only Sandshrew is new here"), and a row with nothing new left says "Nothing new left here".
- **Route row, shared pool.** When the costs only thin a pool that several places share (water Pokémon that the water-only places need, say), the row gets one quieter line: a **hollow** triangle and muted `labelSmall`, "Costs a later encounter: Tentacool, Krabby or 2 more". One name per family, at most three. It gives no reason or advice, to keep the line calm. The named-place warning wins when a row has both.
- **Picker.** A costly species carries the triangle (hollow for a pool cost) and what it costs under its detail ("Leaves Route 9 with no new encounters", or "Places further on need it" when it thins a shared pool, such as water Pokémon that the water-only places need). When any species in the slot is costly, the others get a leaf tick and "Safe" beside the name, as "Dupe" sits in berry. When nothing is costly, nothing is marked.
- **Header.** One muted line under the tally: "Up to N new encounters still possible", the maximum the analysis finds. It is shown only while the dupes clause is on.

## Reference screens (Dex tab, Pokémon, place)

Code: `ui/reference/`. Logic: `domain/logic/Pokedex.kt`, `LocationReference.kt`, `ItemReference.kt`.

- **Dex tab** (fourth tab, a ring-and-band icon). Two panes under a pill switch: *Pokémon* (search, an "In <game>" pill (the run's game), type pills) and *TMs and items* (TMs, HMs, Encounter keys, Key items, Hidden items). Every list is grouped under the places the entries can be had, in story order, with Pickup ("Anywhere: Pickup") and unplaced key items last. Headers stick and carry a count ("1 of 3 got"); "Hide finished places" drops the done ones. An entry with sources in several places is listed under each, with that place's own source line ("Department Store 2F, mart ¥2,000"), and shares one got-it mark. A TM row expands in place to every way to get it. The ring at the right of a row is the "got it" mark: hollow = not yet, leaf with a tick = have, the same shape language as the route's nodes. Marking an item stores `item:<id>` in the run's `obtained`, so it also opens the gates on the route.
- **Pokémon screen** (from the Dex, an encounter picker row's info button, a run Pokémon's "Dex entry", a boss's party, an evolution row or a place's table). Order: types and abilities, "next move" (only when a run Pokémon of that species has a level), base stats, evolution, where to catch it, then the moves in four tabs. Base stats and rates are bars, never rings. Move rows carry type dot, Gen 3 category, then power, accuracy and PP in condensed figures; column heads sit once above the list.
- **Place screen** (route row's info button, or "Encounter table" in its long-press menu). One panel per method per area. Gates are outlined chips: gold "Needs …" while unmet, leaf "Have …" once met, and an unmet method is drawn at reduced strength with no odds. The *Now* column is the first-encounter odds after the dupes clause removes claimed families and re-scales the rest.
- Linking: screens open each other through `LocalReferenceNav`, which the nav host provides per run.

## Strategy and safety screens

Code: `ui/analysis`, `ui/bosses`, `ui/calc`, `ui/journal`, `ui/settings/BackupsScreen.kt`, `ui/components/UndoSnackbar.kt`. Logic: `TeamAnalysis.kt`, `BossPrep.kt`, `DamageCalc.kt`, `Journal.kt`, `AttemptHistory.kt`, `UndoHistory.kt`, `BackupPolicy.kt`. Renders: `docs/screenshots/{analysis,analysis-box,boss-brock,boss-misty,calc,journal,journal-attempts,backups}-{light,dark}.png`.

- **Team analysis** (party tab button). A *Team* / *Team and box* pill switch. A summary panel leads with two big figures: shared weaknesses and types nobody hits super-effectively. Below, the defensive matrix: one row per attacking type, one column per Pokémon (sprite ring). Cells are shapes first, then colour: a red `2×`, a pale `½`, a deep green `¼`, a solid `0` for an immunity. The count of weak members sits beside the type, red from two up. "Hits super-effectively" is a wrap of type pills with a count, outlined red when nobody covers the type. Coverage comes from known moves, and falls back to STAB types, which the member row says ("From moves" / "From types").
- **Boss detail.** Level cap as a big figure. *Who to bring* with a Team / Team and box switch, a verdict per member (good, even, risky), and a "Leave behind" line. Each boss Pokémon is a card: types, ability, held item, moves (type dot, category, power, accuracy), the speed estimate worded "about N" and labelled as an estimate in the footnote, and "Your best answers" with the multiplier, faster or slower, and your `Spd N`. A damaging move opens the damage calculator.
- **Damage calculator.** Result first (range, % of HP, KO chance, a one-line explanation of why), then attacker, move, defender and conditions. IVs and EVs are three-way pill choices (0, 15, 31 and 0, 100, 252), not free numbers. It opens as a sheet from a boss move or the boss detail screen's "Damage calculator" button, preloaded with the boss as one side.
- **Journal** (run settings, party tab). A *Timeline* / *Attempts* switch. The timeline is a vertical line of `StatusNode`-style markers (catch dot, death cross, evolution arrow, shiny star, boss tick, attempt diamond), grouped by attempt, with a filter row (All, Catches, Deaths, Bosses). Times read "Yesterday, 15:00" or "7 Dec, 14:00". Attempts shows a card per attempt with how far it got, the team at the end, who fell, and the cause of the wipe in red. An attempt from before history was kept reads "Not recorded".
- **Backups** (App settings → Safety). A "Back up now" button and a card per snapshot with when, which runs, and why it was taken (automatic, saved by you, before a delete, before an import, before a restore).
- **Undo.** A snackbar with an Undo action after any edit. The same step is in run settings.

## Motion

Source: `ui/theme/Motion.kt`. There is one signature moment, and everything else answers the player's input.

- **Stamp.** When an encounter is logged, edited or ends in death, its node springs from 0.2× to 1× (damping 0.42, stiffness medium-low), with a slight overshoot, like a rubber stamp. Logging also fires a `Confirm` haptic, and death fires `Reject`.
- **Short transitions.**
  - Pills and segments cross-fade their colours over 160ms on an emphasized easing.
  - Screens slide 1/6 of their width while fading over 260ms.
  - The status bar and the filter rows expand in place.
- **No ambient motion.** Nothing animates on scroll, idles or loops.
- **Reduced motion.** When the system animator scale is 0, `LocalReducedMotion` is true. The stamp is then skipped and screen transitions become plain fades.

## Writing

- Name actions by what happens: "Mark as dead", "Save", "Start run", "End attempt", "Add a place after this".
- Confirmations name the consequence and offer a calm way out: "Keep it".
- Empty states say what to do next: "The box is empty. Pokémon you catch beyond six land here."
- Use "Released" in the UI for nuzlocke.app's Trash status. The model keeps `TRASH`.

## Light and dark

Both themes are first-class. Choose one in Settings (Match system, Light or Dark). The window background is set in `values/` and `values-night/` themes so the first frame matches.

## Game picker (New run)

`ui/runs/GamePicker.kt`. Games are grouped by generation under a `titleSmall` heading with the region muted beside it; generations with a playable game come first. A playable game is a `slot`-radius card: an 8dp stripe in the game's accent (a palette token named in `data/registry.json`: leaf, tide, ochre, berry, gold or slate), the name in `titleMedium`, the region muted, and a ring at the right that fills with the accent when selected (the same hollow-to-filled language as the route nodes), with a 2dp accent outline. A game with no data yet is a dashed pill, muted and not selectable, under one "Coming soon" label per generation. ROM hacks are one group, "ROM hacks", after the playable generations: one card to a row because their names run long, with the base game in place of the region ("Emerald hack"). The starter picker below puts three starters to a row, so a hack with many (Inclement Emerald has 21) shows one region's trio per row. Renders: `docs/screenshots/new-run-inclement_emerald-{light,dark}.png`. FireRed is ochre and LeafGreen leaf; the accent is the only per-game colour, and it appears only here.
