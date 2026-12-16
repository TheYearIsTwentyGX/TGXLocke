"""Sword and Shield: the facts no source states in a usable form, written down by hand.

Places in story order with their gates, which PokeAPI areas each place holds, which battles are
bosses, the specials' gates and notes, the key items, and the game notes and rule hints. Every
number (levels, rates, teams, stats) still comes from the pinned sources (tgxdata/gen8.py); the
build checks each name here against them and fails on one it cannot find. Facts are from
Bulbapedia (the pages pinned in gen8_bulbapedia.lock.json) unless a comment says otherwise.
"""

GAMES = {
    "sword": {"vg": "sword_shield", "name": "Pokémon Sword", "counterpart": "shield", "tag": "Sw", "slot": 0},
    "shield": {"vg": "sword_shield", "name": "Pokémon Shield", "counterpart": "sword", "tag": "Sh", "slot": 1},
}
# Bulbapedia's {{Party|game=…}} tags → the games they mean.
PARTY_GAMES = {"SwSh": {"sword", "shield"}, "Sw": {"sword"}, "Sh": {"shield"}}
STARTERS = ["grookey", "scorbunny", "sobble"]
PLAYERS = [{"id": "victor", "name": "Victor", "gender": "male"}, {"id": "gloria", "name": "Gloria", "gender": "female"}]
EVIL_TEAM = "Macro Cosmos"

# ------------------------------------------------------------------ species forms
# Forms kept as their own species: those that differ outside battle in type, stats, ability or
# moves and that the games' wild tables, gifts, trades or trainers use. Cosmetic and battle-only
# forms (Gigantamax, Zen Mode, Eiscue's and Morpeko's modes, Alcremie's sweets, Pikachu's caps,
# Sinistea's authenticity, Rotom's appliances, Zacian's and Zamazenta's Crowned forms) fold into
# the base species. The Isle of Armor and Crown Tundra forms (Urshifu, Calyrex's riders) are left
# to the base too: the DLC is not modelled.
# id → (base species, PKHeX form index, PokeAPI pokemon name, name)
_GALAR = ["ponyta", "rapidash", "slowpoke", "slowbro", "slowking", "farfetchd", "weezing", "mr_mime", "articuno", "zapdos",
          "moltres", "corsola", "zigzagoon", "linoone", "darumaka", "yamask", "stunfisk"]
_ALOLA = ["raichu", "sandshrew", "sandslash", "vulpix", "ninetales", "diglett", "dugtrio", "meowth", "persian", "exeggutor", "marowak"]
FORMS = {}
for _s in _ALOLA:
    FORMS[f"{_s}_alola"] = (_s, 1, f"{_s.replace('_', '-')}-alola", None)
for _s in _GALAR:
    FORMS[f"{_s}_galar"] = (_s, 2 if _s == "slowbro" else 1, f"{_s.replace('_', '-')}-galar", None)
FORMS["meowth_galar"] = ("meowth", 2, "meowth-galar", None)
FORMS["darmanitan_galar"] = ("darmanitan", 2, "darmanitan-galar-standard", None)
FORMS.update({
    "lycanroc_midnight": ("lycanroc", 1, "lycanroc-midnight", "Lycanroc (Midnight)"),
    "lycanroc_dusk": ("lycanroc", 2, "lycanroc-dusk", "Lycanroc (Dusk)"),
    "toxtricity_low_key": ("toxtricity", 1, "toxtricity-low-key", "Toxtricity (Low Key)"),
    "meowstic_female": ("meowstic", 1, "meowstic-female", "Meowstic (Female)"),
    "indeedee_female": ("indeedee", 1, "indeedee-female", "Indeedee (Female)"),
})
POKEAPI_FORMS = {fid: f[2] for fid, f in FORMS.items()}
# Base species whose default form has its own name in these games.
BASE_FORM_NAMES = {"lycanroc": "Lycanroc (Midday)", "toxtricity": "Toxtricity (Amped)", "meowstic": "Meowstic (Male)",
                   "indeedee": "Indeedee (Male)"}

# ------------------------------------------------------------------ badges, field moves, gates
# (badge id, name, leader, boss id) per game: Stow-on-Side and Circhester have a leader per version.
_BADGES = [("grass", "Grass Badge", "Milo", "milo"), ("water", "Water Badge", "Nessa", "nessa"), ("fire", "Fire Badge", "Kabu", "kabu"),
           None, ("fairy", "Fairy Badge", "Opal", "opal"), None, ("dark", "Dark Badge", "Piers", "piers"),
           ("dragon", "Dragon Badge", "Raihan", "raihan")]
_BY_GAME = {"sword": {3: ("fighting", "Fighting Badge", "Bea", "bea"), 5: ("rock", "Rock Badge", "Gordie", "gordie")},
            "shield": {3: ("ghost", "Ghost Badge", "Allister", "allister"), 5: ("ice", "Ice Badge", "Melony", "melony")}}
BADGES = {g: [b or _BY_GAME[g][i] for i, b in enumerate(_BADGES)] for g in GAMES}
# The level up to which wild Pokémon can be caught, by badges held (Bulbapedia, Badge): 0 badges → 20.
CATCH_LIMITS = [20, 25, 30, 35, 40, 45, 50, 55, 100]
# No HMs in Galar. The Rotom Bike's Water Mode, from the Route 9 doctor once Hop is beaten in Circhester
# (Bulbapedia, Rotom Bike), is the only field gate: it opens the lakes' water, Axew's Eye, the Lake
# of Outrage, Route 2's lake and lakeside, Circhester Bay and Outer Spikemuth.
WATER = "field_move:rotom_bike_water"
FIELD_MOVES = {"rotom_bike_water": (["boss:hop_circhester"], "The Rotom Bike's Water Mode: ride on water. From the doctor on Route 9, "
                                                             "after Hop's battle in Circhester.")}
NORTH = ["badge:fire"]  # the North Wild Area opens with the Fire Badge (Bulbapedia, Wild Area)
POST = ["flag:champion"]
# Weather the Wild Area only has after a milestone (Bulbapedia, Wild Area: Weather). Before it the
# zone shows the replacement weather instead, whose table is the one that applies.
WEATHER_REQUIRES = {"sandstorm": ["badge:fire"], "snowstorm": ["badge:fire"], "fog": ["flag:champion"]}
WEATHER_NOTES = {"sandstorm": "Sandstorms start once Hammerlocke is reached; before, the zone has harsh sunlight instead.",
                 "snowstorm": "Blizzards start once Hammerlocke is reached; before, the zone has snow instead.",
                 "fog": "Fog only comes after becoming Champion; before, the zone is clear."}
# Max Raid Battle dens by star rating: what opens each (Bulbapedia, Max Raid Battle). A rating also
# stops appearing later (1★ at four badges, 2★ at six); the tables don't model that.
RAID_STARS = {1: [], 2: ["badge:grass"], 3: ["badge:fire"], 4: ["badge:{6}"], 5: ["badge:dragon"]}

# ------------------------------------------------------------------ places
# pid → (name, kind, [(PokeAPI area, area id suffix or None, area name or None, extra requires)], requires, postgame)
_W = "wild_area"
# PokeAPI rows whose species the games' own slots contradict: (game, PokeAPI area, species) → the species PKHeX has.
WILD_FIXES = {
    ("shield", "rolling-fields-main", "lombre"): "lotad",  # Shield's rain table is Lotad and Wingull at Lv7-10
}

# PokeAPI tables the games don't have at that place: (PokeAPI area, method). Giant's Mirror has no surface-water slots in
# PKHeX's dump; PokeAPI's copy there is the Dusty Bowl's own water table, row for row (Lv41-45).
WILD_DROPS = {
    ("giants-mirror-main", "overworld-water"),
}

PLACES = {
    "postwick": ("Postwick", "town", [("postwick-area", None, None, [])], [], False),
    "slumbering_weald": ("Slumbering Weald", "forest", [("slumbering-weald-main", None, None, []),
                                                        ("slumbering-weald-deep", "deep", "Slumbering Weald (deep, post-game)", POST)], [], False),
    "route_1": ("Route 1", "route", [("galar-route-1-area", None, None, [])], [], False),
    "wedgehurst": ("Wedgehurst", "town", [("wedgehurst-area", None, None, [])], [], False),
    "route_2": ("Route 2", "route", [("galar-route-2-main", None, None, []), ("galar-route-2-lake", "lake", "Route 2 (lake)", [WATER]),
                                     ("galar-route-2-lakeside", "lakeside", "Route 2 (lakeside)", [WATER])], [], False),
    "rolling_fields": ("Rolling Fields", _W, [("rolling-fields-main", None, None, []), ("rolling-fields-area-2", "2", "Rolling Fields (area 2)", [])],
                       [], False),
    "dappled_grove": ("Dappled Grove", _W, [("dappled-grove-area", None, None, [])], [], False),
    "west_lake_axewell": ("West Lake Axewell", _W, [("west-lake-axewell-area", None, None, [])], [], False),
    "watchtower_ruins": ("Watchtower Ruins", _W, [("watchtower-ruins-area", None, None, [])], [], False),
    "east_lake_axewell": ("East Lake Axewell", _W, [("east-lake-axewell-area", None, None, [])], [], False),
    "axews_eye": ("Axew's Eye", _W, [("axews-eye-area", None, None, [])], [WATER], False),
    "south_lake_miloch": ("South Lake Miloch", _W, [("south-lake-miloch-main", None, None, []),
                                                     ("south-lake-miloch-area-2", "2", "South Lake Miloch (area 2)", [])], [], False),
    "giants_seat": ("Giant's Seat", _W, [("giants-seat-area", None, None, [])], [], False),
    "north_lake_miloch": ("North Lake Miloch", _W, [("north-lake-miloch-area", None, None, [])], [], False),
    "motostoke": ("Motostoke", "city", [("motostoke-main", None, None, []), ("motostoke-gym", "stadium", "Motostoke Stadium", []),
                                        ("motostoke-pokemon-center", "pokemon_center", "Motostoke Pokémon Center", [])], [], False),
    "route_3": ("Route 3", "route", [("galar-route-3-east", None, None, []), ("galar-route-3-west", "west", "Route 3 (west)", [])], [], False),
    "galar_mine": ("Galar Mine", "cave", [("galar-mine-area", None, None, [])], [], False),
    "route_4": ("Route 4", "route", [("galar-route-4-area", None, None, [])], [], False),
    "turffield": ("Turffield", "town", [("turffield-area", None, None, []), ("turffield-gym", "stadium", "Turffield Stadium", [])], [], False),
    "route_5": ("Route 5", "route", [("galar-route-5-area", None, None, [])], [], False),
    "hulbury": ("Hulbury", "town", [("hulbury-area", None, None, [])], [], False),
    "galar_mine_no_2": ("Galar Mine No. 2", "cave", [("galar-mine-no-2-area", None, None, [])], [], False),
    "motostoke_outskirts": ("Motostoke Outskirts", "route", [("motostoke-outskirts-area", None, None, [])], [], False),
    "motostoke_riverbank": ("Motostoke Riverbank", _W, [("motostoke-riverbank-area", None, None, [])], NORTH, False),
    "bridge_field": ("Bridge Field", _W, [("bridge-field-area", None, None, [])], NORTH, False),
    "stony_wilderness": ("Stony Wilderness", _W, [("stony-wilderness-main", None, None, []),
                                                   ("stony-wilderness-area-2", "2", "Stony Wilderness (area 2)", []),
                                                   ("stony-wilderness-area-3", "3", "Stony Wilderness (area 3)", [])], NORTH, False),
    # PokeAPI files Dusty Bowl's second overworld table (Lv42-47) under "giants-mirror-area-2"; PKHeX's slots and the
    # levels put it in the Dusty Bowl.
    "dusty_bowl": ("Dusty Bowl", _W, [("dusty-bowl-area", None, None, []), ("giants-mirror-area-2", "2", "Dusty Bowl (area 2)", [])], NORTH, False),
    "giants_mirror": ("Giant's Mirror", _W, [("giants-mirror-main", None, None, [])], NORTH, False),
    "hammerlocke_hills": ("Hammerlocke Hills", _W, [("hammerlocke-hills-area", None, None, [])], NORTH, False),
    "giants_cap": ("Giant's Cap", _W, [("giants-cap-main", None, None, []), ("giants-cap-area-2", "2", "Giant's Cap (area 2)", []),
                                        ("giants-cap-area-3", "3", "Giant's Cap (area 3)", [])], NORTH, False),
    "lake_of_outrage": ("Lake of Outrage", _W, [("lake-of-outrage-area", None, None, [])], NORTH + [WATER], False),
    "hammerlocke": ("Hammerlocke", "city", [("hammerlocke-area", None, None, [])], NORTH, False),
    "route_6": ("Route 6", "route", [("galar-route-6-area", None, None, [])], NORTH, False),
    "stow_on_side": ("Stow-on-Side", "town", [("stow-on-side-area", None, None, [])], NORTH, False),
    "glimwood_tangle": ("Glimwood Tangle", "forest", [("glimwood-tangle-area", None, None, [])], NORTH, False),
    "ballonlea": ("Ballonlea", "town", [("ballonlea-gym", None, None, [])], NORTH, False),
    "route_7": ("Route 7", "route", [("galar-route-7-area", None, None, [])], NORTH, False),
    "route_8": ("Route 8", "route", [("galar-route-8-main", None, None, []),
                                     ("galar-route-8-steamdrift-way", "steamdrift_way", "Route 8 (Steamdrift Way)", [])], NORTH, False),
    "circhester": ("Circhester", "city", [("circhester-area", None, None, [])], NORTH, False),
    "route_9": ("Route 9", "route", [("galar-route-9-main", None, None, []),
                                     ("galar-route-9-circhester-bay", "circhester_bay", "Route 9 (Circhester Bay)", [WATER]),
                                     ("galar-route-9-outer-spikemuth", "outer_spikemuth", "Route 9 (Outer Spikemuth)", [WATER])], NORTH, False),
    "spikemuth": ("Spikemuth", "town", [("spikemuth-area", None, None, [])], NORTH, False),
    "route_10": ("Route 10", "route", [("galar-route-10-near-station", None, None, []), ("galar-route-10-main", "north", "Route 10 (north)", [])],
                 NORTH, False),
    "wyndon": ("Wyndon", "city", [("wyndon-area", None, None, [])], NORTH, False),
    "energy_plant": ("Energy Plant", "building", [("energy-plant-tower-summit", None, None, [])], NORTH, False),
    "battle_tower": ("Battle Tower", "building", [("galar-battle-tower-area", None, None, [])], POST, True),
}
ORDER = list(PLACES)

# ------------------------------------------------------------------ bosses
# (id, name, kind, place, nzsav, (page, heading words, trainer names), options). Options: badge,
# games (only those games), after (the place the battle follows in the timeline), notes, optional.
HOP = "Hop/Sword and Shield"
BOSSES = [
    ("hop_postwick", "Hop (Postwick)", "rival", "postwick", "r1", (HOP, ("First battle",), ("Hop",)), {"optional": True,
     "notes": "Losing is allowed: the story goes on either way."}),
    ("hop_route_2", "Hop (Route 2)", "rival", "route_2", "r2", (HOP, ("Second battle",), ("Hop",)), {"optional": True,
     "notes": "Losing is allowed: the story goes on either way."}),
    ("hop_motostoke", "Hop (Motostoke)", "rival", "motostoke", "r3", (HOP, ("Third battle",), ("Hop",)), {}),
    ("bede_galar_mine", "Bede (Galar Mine)", "rival", "galar_mine", "b1", ("Bede", ("Sword and Shield", "First battle"), ("Bede",)), {}),
    ("milo", "Milo", "gym_leader", "turffield", "1", ("Milo", ("Gym battle",), ("Milo",)), {"badge": "grass", "after": "route_4"}),
    ("hop_route_5", "Hop (Route 5)", "rival", "route_5", "r4", (HOP, ("Fourth battle",), ("Hop",)), {}),
    ("nessa", "Nessa", "gym_leader", "hulbury", "2", ("Nessa", ("Sword and Shield", "Gym battle"), ("Nessa",)), {"badge": "water"}),
    ("bede_galar_mine_no_2", "Bede (Galar Mine No. 2)", "rival", "galar_mine_no_2", "b2", ("Bede", ("Sword and Shield", "Second battle"), ("Bede",)), {}),
    ("marnie_motostoke", "Marnie (Motostoke)", "rival", "motostoke_outskirts", "m1", ("Marnie", ("Sword and Shield", "First battle"), ("Marnie",)),
     {"notes": "At the Budew Drop Inn in Motostoke."}),
    ("kabu", "Kabu", "gym_leader", "motostoke", "3", ("Kabu", ("Sword and Shield", "Gym battle"), ("Kabu",)),
     {"badge": "fire", "after": "motostoke_outskirts"}),
    ("hop_stow_on_side", "Hop (Stow-on-Side)", "rival", "stow_on_side", "r5", (HOP, ("Fifth battle",), ("Hop",)), {}),
    ("bea", "Bea", "gym_leader", "stow_on_side", "4a", ("Bea", ("Sword and Shield", "Stow-on-Side Stadium"), ("Bea",)),
     {"badge": "fighting", "games": ("sword",)}),
    ("allister", "Allister", "gym_leader", "stow_on_side", "4b", ("Allister", ("Sword and Shield", "Stow-on-Side Stadium"), ("Allister",)),
     {"badge": "ghost", "games": ("shield",)}),
    ("bede_stow_on_side", "Bede (Stow-on-Side)", "rival", "stow_on_side", "b3", ("Bede", ("Sword and Shield", "Third battle"), ("Bede",)), {}),
    ("opal", "Opal", "gym_leader", "ballonlea", "5", ("Opal", ("Sword and Shield", "Gym battle"), ("Opal",)), {"badge": "fairy"}),
    ("hop_route_7", "Hop (Route 7)", "rival", "route_7", "r6", (HOP, ("Sixth battle",), ("Hop",)), {}),
    ("gordie", "Gordie", "gym_leader", "circhester", "6a", ("Gordie", ("Pokémon Sword", "Gym battle"), ("Gordie",)),
     {"badge": "rock", "games": ("sword",)}),
    ("melony", "Melony", "gym_leader", "circhester", "6b", ("Melony", ("Sword and Shield", "Gym battle"), ("Melony",)),
     {"badge": "ice", "games": ("shield",)}),
    ("hop_circhester", "Hop (Circhester)", "rival", "circhester", "r7", (HOP, ("Seventh battle",), ("Hop",)), {}),
    ("marnie_spikemuth", "Marnie (Route 9)", "rival", "route_9", "m2", ("Marnie", ("Sword and Shield", "Second battle"), ("Marnie",)),
     {"notes": "In Outer Spikemuth, at the end of Route 9."}),
    ("piers", "Piers", "gym_leader", "spikemuth", "7", ("Piers", ("Sword and Shield", "Gym battle"), ("Piers",)),
     {"badge": "dark", "notes": "No Dynamax: Spikemuth has no Power Spot."}),
    ("raihan", "Raihan", "gym_leader", "hammerlocke", "8", ("Raihan", ("Sword and Shield", "Gym battle"), ("Raihan",)),
     {"badge": "dragon", "after": "spikemuth", "notes": "A Double Battle."}),
    ("marnie_semifinal", "Marnie (semi-finals)", "elite_four", "wyndon", "e1", ("Marnie", ("Sword and Shield", "Third battle"), ("Marnie",)),
     {"notes": "Champion Cup semi-finals at Wyndon Stadium."}),
    ("hop_semifinal", "Hop (semi-finals)", "elite_four", "wyndon", "e2", (HOP, ("Eighth battle",), ("Hop",)),
     {"notes": "Champion Cup semi-finals at Wyndon Stadium."}),
    ("oleana", "Oleana", "evil_team", "wyndon", "oleana", ("Oleana", ("Sword and Shield",), ("Oleana",)), {"notes": "At the top of Rose Tower."}),
    ("bede_final", "Bede (finals)", "elite_four", "wyndon", "e3", ("Bede", ("Sword and Shield", "Fourth battle"), ("Bede",)),
     {"notes": "Champion Cup finals: Bede in Opal's place as Ballonlea's Gym Leader."}),
    ("nessa_final", "Nessa (finals)", "elite_four", "wyndon", "e4", ("Nessa", ("Sword and Shield", "Second battle"), ("Nessa",)),
     {"notes": "Champion Cup finals."}),
    ("bea_final", "Bea (finals)", "elite_four", "wyndon", "e5a", ("Bea", ("Sword and Shield", "Champion Cup Finals"), ("Bea",)),
     {"games": ("sword",), "notes": "Champion Cup finals."}),
    ("allister_final", "Allister (finals)", "elite_four", "wyndon", "e5b", ("Allister", ("Sword and Shield", "Champion Cup"), ("Allister",)),
     {"games": ("shield",), "notes": "Champion Cup finals."}),
    ("raihan_final", "Raihan (finals)", "elite_four", "wyndon", "e6", ("Raihan", ("Sword and Shield", "Second battle"), ("Raihan",)),
     {"notes": "Champion Cup finals, as a Double Battle."}),
    ("rose", "Rose", "evil_team", "energy_plant", "rose", ("Rose", ("Sword and Shield",), ("Rose",)),
     {"notes": "At the Energy Plant in Hammerlocke, on the Darkest Day; Eternatus follows."}),
    ("leon", "Leon", "champion", "wyndon", "ca", ("Leon", ("Sword and Shield", "Championship Match"), ("Leon",)),
     {"after": "energy_plant", "notes": "The Championship Match at Wyndon Stadium. His team changes with your starter."}),
]
CLASS_NAME = {"gym_leader": "Gym Leader", "elite_four": "Champion Cup", "champion": "Champion", "rival": "Pokémon Trainer",
              "evil_team": "Macro Cosmos"}

# ------------------------------------------------------------------ specials
# Gifts, statics and trades: PokeAPI's static, gift and npc-trade rows, and the one-off overworld
# Pokémon outside the Wild Area. (place, species) → (id, name, type, extra requires, options);
# "*" as the species matches any. Each is checked against PKHeX's gift, static and trade lists.
SPECIALS = {
    ("postwick", "grookey"): ("starter", "Starter", "starter", [], {"choice_group": "starter", "notes": "From Leon, at Hop's house in Postwick."}),
    ("route_5", "toxel"): ("toxel", "Toxel", "gift", [], {"notes": "From the Pokémon Nursery worker on Route 5, after Hop's battle: Lv1, with a perfect Attack IV."}),
    ("route_6", "dracozolt"): ("fossil", "Fossil Pokémon", "fossil", [],
                               {"choice_group": "fossil", "notes": "Cara Liss on Route 6 joins two fossil halves (Fossilized Bird, Fish, Drake or Dino); "
                                                                   "the halves are dug up by the Digging Duo in Bridge Field or found as items. "
                                                                   "Sword finds the Bird and Drake more, Shield the Fish and Dino."}),
    ("battle_tower", "type_null"): ("type_null", "Type: Null", "gift", [], {"notes": "From a Macro Cosmos employee at the Battle Tower, after the Champion Cup."}),
    ("wedgehurst", "slowpoke_galar"): ("slowpoke_galar", "Galarian Slowpoke", "static", [],
                                       {"notes": "Outside the Wedgehurst station, from game version 1.2.0 (the Isle of Armor update, free)."}),
    ("motostoke", "*"): ("motostoke_gym_mission", "Motostoke gym mission", "static", [],
                         {"notes": "Kabu's gym mission: catch or defeat wild Pokémon in the Stadium for points; Vulpix, Litwick and Sizzlipede."}),
    ("energy_plant", "eternatus"): ("eternatus", "Eternatus", "static", [],
                                    {"legendary": True, "notes": "Caught on the Darkest Day, after Rose, at the top of the Energy Plant: it can't be lost."}),
    ("energy_plant", "zacian"): ("zacian", "Zacian", "static", POST, {"legendary": True, "notes": "Post-game, after Sordward and Shielbert: at the Energy Plant."}),
    ("energy_plant", "zamazenta"): ("zamazenta", "Zamazenta", "static", POST, {"legendary": True, "notes": "Post-game, after Sordward and Shielbert: at the Energy Plant."}),
}
SPECIAL_ALIASES = {"scorbunny": "grookey", "sobble": "grookey", "arctozolt": "dracozolt", "dracovish": "dracozolt", "arctovish": "dracozolt"}
# PKHeX gifts with no PokeAPI row.
EXTRA_SPECIALS = [
    (("sword", "shield"), "charmander", "Charmander", "gift", "charmander", 5, "postwick", POST,
     {"notes": "From Leon at his house in Postwick, in the post-game: it can Gigantamax."}),
]
# Rows left out: they need another game's save or a Mystery Gift.
LEFT_OUT = {"meetup-spot-area": "Pikachu and Eevee at the Meetup Spot need save data from Let's Go, Pikachu! or Let's Go, Eevee!"}

# ------------------------------------------------------------------ items
# Bulbapedia item names that are key items worth placing, and what they open.
KEY_ITEM_NAMES = {"Rotom Bike", "Fishing Rod", "Dynamax Band", "Exp. Share", "Camping Gear", "Catching Charm"}
KEY_ITEM_UNLOCKS = {"fishing_rod": "Fishing at the bubbling spots", "rotom_bike": "Faster travel; Water Mode (Route 9) crosses water",
                    "dynamax_band": "Dynamax and Max Raid Battles"}
# (item, place, requires, hint)
KEY_GIFTS = [
    ("fishing_rod", "postwick", [], "In the Bag from the start."),
    ("dynamax_band", "route_2", [], "From Professor Magnolia at her house on Route 2, the morning after Leon endorses you."),
    ("rotom_bike", "route_5", [], "From a doctor on Route 5, once the Team Yell grunts bothering him are beaten. Water Mode comes on Route 9."),
]
# Where the TM list's buildings and spots are.
TM_PLACE_ALIASES = {}

GAME_NOTES = (
    "The Wild Area is split into its zones, each one encounter: Rolling Fields, Dappled Grove and the rest. A zone's Pokémon depend "
    "on its weather, so each table is given per weather (one table when every weather agrees). Overworld Pokémon are seen walking "
    "around; random encounters come from the rustling tall grass. Wanderers are strong Pokémon that walk the zones, listed with equal "
    "odds since each has its own spawn. Before Hammerlocke is reached there are no sandstorms or blizzards (harsh sunlight and snow "
    "replace them); fog only comes after becoming Champion. After the Hall of Fame the Wild Area's Pokémon are Lv60; the tables "
    "here are the levels before. Max Raid dens are their own method, by star rating, and only count when the run's rules allow them: "
    "their rates average the zone's dens and both pools of each, so they are approximate. Wild Pokémon above the badges' catch "
    "limit (Lv20 with none, then 25, 30, 35, 40, 45, 50, 55, any with eight) can be fought but not caught. "
    "The Isle of Armor and the Crown Tundra are not modelled. Trainers: the bosses only.")
RULE_HINTS = [
    "Max Raid dens are off unless the rules turn them on (Encounters): a den can be reset for a new Pokémon, so most runs leave them out "
    "or allow one raid per zone as that zone's encounter.",
    "The Wild Area is one encounter per zone, not one for the whole Wild Area. A zone's weather changes daily; many runs take the first "
    "Pokémon met in a zone whatever the weather.",
    "Wild Pokémon above the badges' catch limit can't be caught: an encounter with one is usually a lost encounter or a free retry, by agreement.",
    "The Exp. Share is always on in Sword and Shield.",
    "Dynamax is allowed in gym battles unless the rules ban it; a common rule bans it in your own battles.",
]

# ------------------------------------------------------------------ Bulbapedia pages
BOSS_PAGES = ["Hop/Sword and Shield", "Bede", "Marnie", "Milo", "Nessa", "Kabu", "Bea", "Allister", "Opal", "Gordie", "Melony", "Piers", "Raihan",
              "Leon", "Rose", "Oleana"]
GATE_PAGES = ["Wild Area", "Rotom Bike", "Fishing Rod", "Max Raid Battle", "Badge"]
WALKTHROUGH = [f"Walkthrough:Pokémon Sword and Shield/Part {i}" for i in range(1, 19)]
TM_PAGE = "List of TMs and TRs in Pokémon Sword and Shield"
TR_PAGE = "TR"


def bulbapedia_pages():
    return BOSS_PAGES + GATE_PAGES + WALKTHROUGH + [TM_PAGE, TR_PAGE]

# Smogon set names that are neither our species name nor its id: Smogon name -> our species name.
SMOGON_NAMES = {"Indeedee-F": "Indeedee (Female)"}
