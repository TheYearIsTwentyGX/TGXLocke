"""Hand-written knowledge for Blaze Black 2 and Volt White 2 Redux: how the docs' place, table and trainer
names map onto Black 2 and White 2's locations, which battles are bosses, and the gifts, statics and
trades. Every entry cites the document line it reads (``redux.py`` pins the files); the build checks
each name against the parsed docs, so a doc revision that renames something stops the build.
"""

from collections import OrderedDict

# --------------------------------------------------------------------------- games

GAMES = OrderedDict([
    ("blaze_black_2_redux", {"base": "black_2", "version": "B", "name": "Pokémon Blaze Black 2 Redux", "short": "BB2"}),
    ("volt_white_2_redux", {"base": "white_2", "version": "W", "name": "Pokémon Volt White 2 Redux", "short": "VW2"}),
])
CHALLENGE = {g: f"{g}_challenge" for g in GAMES}

# --------------------------------------------------------------------------- places

# Locations Redux adds: Anville Town (Gift Pokemon.txt's Hoenn starters; Black 2 has no wild table there). The Virbank
# Complex's Outer and Inner areas ("Wild Area Changes.txt:22", split "to allow for an extra encounter") are Black 2's.
NEW_LOCATIONS = [
    # id, name, kind, after (location id in the timeline), requires, postgame
    ("anville_town", "Anville Town", "town", "route_16", ["badge:insect"], False),
]
RENAME = {"nature_preserve": "Nature Preserve"}
# "Clay Tunnel has been opened early, no longer requiring the player to have beaten the Pokémon League"
# (Important and General Information.txt:58); nuzlocke.app's route list places it after Route 6.
MOVE_LOCATIONS = {"clay_tunnel": ("route_6", ["badge:quake"], False)}

# Wild Area Changes.txt's area headings -> (location, area id, area name, season conditions or None).
WILD_AREAS = {
    "Aspertia City": ("aspertia_city", "aspertia_city", "Aspertia City", None),
    "Route 19": ("route_19", "route_19", "Route 19", None),
    "Route 20 - Spring": ("route_20", "route_20", "Route 20", ["spring"]),
    "Route 20 - Summer": ("route_20", "route_20", "Route 20", ["summer"]),
    "Route 20 - Autumn": ("route_20", "route_20", "Route 20", ["autumn"]),
    "Route 20 - Winter": ("route_20", "route_20", "Route 20", ["winter"]),
    "Floccesy Ranch": ("floccesy_ranch", "floccesy_ranch_outer", "Floccesy Ranch", None),
    "Virbank City": ("virbank_city", "virbank_city", "Virbank City", None),
    "Virbank Complex - Outside": ("virbank_complex", "virbank_complex_outer", "Outer Complex", None),
    "Virbank Complex - Inside": ("virbank_complex", "virbank_complex_inner", "Inner Complex", None),
    "Castelia City": ("castelia_city", "castelia_city", "Castelia City", None),
    "Castelia Sewers": ("castelia_sewers", "castelia_sewers", "Castelia Sewers", None),
    "Relic Passage - Castelia": ("relic_passage", "relic_passage_castelia_sewers_entrance", "Castelia side", None),
    "Route 4": ("route_4", "route_4", "Route 4", None),
    "Desert Resort": ("desert_resort", None, None, None),
    "Relic Castle - Upper Floors": ("relic_castle", None, None, None),
    "Route 5": ("route_5", "route_5", "Route 5", None),
    "Route 16": ("route_16", "route_16", "Route 16", None),
    "Lostlorn Forest": ("lostlorn_forest", "lostlorn_forest", "Lostlorn Forest", None),
    "Driftveil Drawbridge": ("driftveil_drawbridge", "driftveil_drawbridge", "Driftveil Drawbridge", None),
    "Route 6 - Spring, Summer, Autumn": ("route_6", "route_6", "Route 6", ["spring", "summer", "autumn"]),
    "Route 6 - Winter": ("route_6", "route_6", "Route 6", ["winter"]),
    "Clay Tunnel - All Areas": ("clay_tunnel", "clay_tunnel", "Clay Tunnel", None),
    "Relic Passage - Driftveil Side": ("relic_passage", "relic_passage_pwt_entrance", "Driftveil side", None),
    "Relic Passage - Center (Main) Room": ("relic_passage", "relic_passage_relic_castle_entrance", "Center room", None),
    "Relic Castle - Lower Floors": ("relic_castle", None, None, None),
    "Mistralton Cave": ("mistralton_cave", None, None, None),
    "Chargestone Cave": ("chargestone_cave", None, None, None),
    "Route 7 - Spring, Summer, Autumn": ("route_7", "route_7", "Route 7", ["spring", "summer", "autumn"]),
    "Route 7 - Winter": ("route_7", "route_7", "Route 7", ["winter"]),
    "Celestial Tower": ("celestial_tower", None, None, None),
    "Reversal Mountain - Outside": ("reversal_mountain", "reversal_mountain_outside", "Outside", None),
    "Reversal Mountain - Inside": ("reversal_mountain", None, None, None),
    "Strange House": ("strange_house", None, None, None),
    "Undella Town": ("undella_town", "undella_town", "Undella Town", None),
    "Undella Bay": ("undella_bay", "undella_bay", "Undella Bay", None),
    "Route 14": ("route_14", "route_14", "Route 14", None),
    "Abundant Shrine": ("abundant_shrine", "abundant_shrine", "Abundant Shrine", None),
    "Seaside Cave - Upper Floor": ("seaside_cave", "seaside_cave_1f", "Upper floor", None),
    "Seaside Cave - Lower Floor": ("seaside_cave", "seaside_cave_b1f", "Lower floor", None),
    "Route 13": ("route_13", "route_13", "Route 13", None),
    "Route 12": ("route_12", "route_12", "Route 12", None),
    "Village Bridge": ("village_bridge", "village_bridge", "Village Bridge", None),
    "Route 11": ("route_11", "route_11", "Route 11", None),
    "Route 9": ("route_9", "route_9", "Route 9", None),
    "Route 21": ("route_21", "route_21", "Route 21", None),
    "Humilau City": ("humilau_city", "humilau_city", "Humilau City", None),
    "Route 22": ("route_22", "route_22", "Route 22", None),
    "Giant Chasm - Route 13": ("giant_chasm", "giant_chasm_outside", "Route 13 side", None),
    "Giant Chasm - Entrance Cave": ("giant_chasm", "giant_chasm", "Entrance cave", None),
    "Giant Chasm - Plasma Airship Area": ("giant_chasm", "giant_chasm_forest", "Plasma airship area", None),
    "Giant Chasm - Kyurems Cave": ("giant_chasm", "giant_chasm_forest_cave", "Kyurem's cave", None),
    "Route 23": ("route_23", "route_23", "Route 23", None),
    "Victory Road - Ruined Area": ("victory_road", "victory_road_ruined_area", "Ruined area", None),
    "Victory Road - Lower Mountainside": ("victory_road", "victory_road_lower_mountainside", "Lower mountainside", None),
    "Victory Road - Forest": ("victory_road", "victory_road_forest", "Forest", None),
    "Victory Road - Connecting Caves I": ("victory_road", None, None, None),
    "Victory Road - Upper Mountainside": ("victory_road", "victory_road_upper_mountainside", "Upper mountainside", None),
    "Victory Road - Connecting Caves II": ("victory_road", None, None, None),
    "Victory Road - N's Castle, Entrance": ("victory_road", "victory_road_ns_castle_entrance", "N's Castle entrance", None),
    "Route 8 - Moor of Icirrus": ("moor_of_icirrus", "moor_of_icirrus", "Moor of Icirrus", None),
    "Icirrus City": ("icirrus_city", "icirrus_city", "Icirrus City", None),
    "Dragonspiral Tower - Spring/Summer/Autumn": ("dragonspiral_tower", "dragonspiral_tower_outside", "Outside", ["spring", "summer", "autumn"]),
    "Dragonspiral Tower - Winter": ("dragonspiral_tower", "dragonspiral_tower_outside", "Outside", ["winter"]),
    "Dragonspiral Tower - Indoors": ("dragonspiral_tower", None, None, None),
    "Twist Mountain": ("twist_mountain", None, None, None),
    "Underground Ruins - All Areas": ("underground_ruins", None, None, None),
    "Marvellous Bridge": ("marvelous_bridge", "marvelous_bridge", "Marvelous Bridge", None),
    "Route 15": ("route_15", "route_15", "Route 15", None),
    "Pinwheel Forest - Inside": ("pinwheel_forest", "pinwheel_forest_inside", "Inside", None),
    "Pinwheel Forest - Outside": ("pinwheel_forest", "pinwheel_forest_outside", "Outside", None),
    "Route 3": ("route_3", "route_3", "Route 3", None),
    "Wellspring Cave - Both Floors": ("wellspring_cave", "wellspring_cave", "Wellspring Cave", None),
    "Striation City": ("striaton_city", "striaton_city", "Striaton City", None),
    "Dreamyard - All Areas": ("dreamyard", None, None, None),
    "Route 2": ("route_2", "route_2", "Route 2", None),
    "Route 1": ("route_1", "route_1", "Route 1", None),
    "Route 17": ("route_17", "route_17", "Route 17", None),
    "Route 18": ("route_18", "route_18", "Route 18", None),
    "P2 Laboratory": ("p2_laboratory", "p2_laboratory", "P2 Laboratory", None),
    "The Nature Preserve": ("nature_preserve", "nature_sanctuary", "Nature Preserve", None),
}
# For headings with sub-areas: the label's sub-area token -> (area id, area name, area requires).
SUB_AREAS = {
    ("Desert Resort", "Outside"): ("desert_resort", "Outside", []),
    ("Desert Resort", "Inside"): ("desert_resort_entrance", "Inside", []),
    ("Relic Castle - Upper Floors", "1F"): ("relic_castle_1f", "Upper floors 1F", []),
    ("Relic Castle - Upper Floors", "B1F"): ("relic_castle_b1f", "Upper floors B1F", []),
    # the lower floors are reached through the Relic Passage from the PWT (Gift Pokemon.txt: Volcarona,
    # "Relic Passage, accessed from the PWT. Back chambers.")
    ("Relic Castle - Lower Floors", "Room Left of Pots"): ("relic_castle_room_left_of_pots", "Room left of the pots", ["badge:quake"]),
    ("Relic Castle - Lower Floors", "Room Right of Pots"): ("relic_castle_room_right_of_pots", "Room right of the pots", ["badge:quake"]),
    ("Relic Castle - Lower Floors", "Furthest Room Right"): ("relic_castle_furthest_room_right", "Furthest room right", ["badge:quake"]),
    ("Relic Castle - Lower Floors", "Furthest Room Left"): ("relic_castle_furthest_room_left", "Furthest room left", ["badge:quake"]),
    ("Relic Castle - Lower Floors", "Room with Pots"): ("relic_castle_room_with_pots", "Room with the pots", ["badge:quake"]),
    ("Relic Castle - Lower Floors", "Volcarona Room"): ("relic_castle_volcarona_room", "Volcarona's room", ["badge:quake"]),
    ("Mistralton Cave", "1F"): ("mistralton_cave", "1F", []),
    ("Mistralton Cave", "2F"): ("mistralton_cave_2f", "2F", []),
    ("Mistralton Cave", "3F"): ("guidance_chamber", "3F (the Guidance Chamber)", []),
    ("Chargestone Cave", "1F"): ("chargestone_cave_1f", "1F", []),
    ("Chargestone Cave", "B1F"): ("chargestone_cave_b1f", "B1F", []),
    ("Chargestone Cave", "B2F"): ("chargestone_cave_b2f", "B2F", []),
    ("Celestial Tower", "2F"): ("celestial_tower_2f", "2F", []),
    ("Celestial Tower", "3F"): ("celestial_tower_3f", "3F", []),
    ("Celestial Tower", "4F"): ("celestial_tower_4f", "4F", []),
    ("Celestial Tower", "Roof"): ("celestial_tower_roof", "Roof", []),
    ("Reversal Mountain - Inside", "1F"): ("reversal_mountain_1f", "Inside 1F", []),
    ("Reversal Mountain - Inside", "B1F"): ("reversal_mountain_b1f", "Inside B1F", []),
    ("Strange House", "Type One"): ("strange_house_rooms_1", "Rooms (type one)", []),
    ("Strange House", "Type Two"): ("strange_house_rooms_2", "Rooms (type two)", []),
    ("Victory Road - Connecting Caves I", "Main"): ("victory_road_caves_1_main", "Connecting caves I", []),
    ("Victory Road - Connecting Caves I", "Dark"): ("victory_road_caves_1_dark", "Connecting caves I (dark)", []),
    ("Victory Road - Connecting Caves II", "Dragons"): ("victory_road_caves_2_dragons", "Connecting caves II (dragons)", []),
    ("Victory Road - Connecting Caves II", "Top"): ("victory_road_caves_2_top", "Connecting caves II (top)", []),
    ("Dragonspiral Tower - Indoors", "First Room"): ("dragonspiral_tower_1f", "Indoors, first room", []),
    ("Dragonspiral Tower - Indoors", "Second Room"): ("dragonspiral_tower_2f", "Indoors, second room", []),
    ("Twist Mountain", None): ("twist_mountain", "Twist Mountain", []),
    ("Twist Mountain", "Ice Room"): ("twist_mountain_ice_room", "Ice room", []),
    ("Underground Ruins - All Areas", None): ("underground_ruins", "Underground Ruins", []),
    ("Underground Ruins - All Areas", "Regi Rooms"): ("underground_ruins_regi_rooms", "Regi rooms", []),
    ("Dreamyard - All Areas", "Surface"): ("dreamyard", "Surface", []),
    ("Dreamyard - All Areas", None): ("dreamyard", "Surface", []),
    ("Dreamyard - All Areas", "Basement"): ("dreamyard_b1f", "Basement", []),
}
# Table qualifiers that are not sub-areas: the table belongs to the heading's area, under these seasons.
SEASON_QUALS = {"Bay (Winter)": ["winter"], "Undella Bay": ["spring", "summer", "autumn"]}
# The tokens of a label that name its method; the rest are the terrain and the sub-area.
METHOD_TOKENS = {"Normal": None, "Doubles": "dark_grass", "Shaking Spots": "rustling_grass", "Dust Cloud": "dust_cloud",
                 "Dark Spot": None, "Dark Spots": "shadows"}
WATER = {("Surf", "Normal"): "surf", ("Surf", "Dark Spot"): "rippling_water", ("Fish", "Normal"): "super_rod",
         ("Fish", "Dark Spot"): "fishing_bubbles"}

# --------------------------------------------------------------------------- trainers

# Trainer Changes.txt's sections -> location (an area within it where the doc's sub-heading names one).
SECTIONS = {
    "Route 20": "route_20", "Floccesy Ranch": "floccesy_ranch", "Floccesy Town": "floccesy_town",
    "Aspertia City": "aspertia_city", "Virbank Complex": "virbank_complex", "Virbank City": "virbank_city",
    "Route 4 - Pre-Burgh/Castelia Side": "route_4", "Castelia City - Battle Company": "castelia_city",
    "Castelia Sewers": "castelia_sewers", "Liberty Garden": "castelia_city", "Relic Passage - Castelia Side": "relic_passage",
    "Castelia City": "castelia_city", "Route 4 - Post-Burgh": "route_4", "Desert Resort": "desert_resort",
    "Relic Castle": "relic_castle", "Nimbasa City": "nimbasa_city", "Route 16": "route_16", "Lostlorn Forest": "lostlorn_forest",
    "Route 5": "route_5", "Amusement Park": "nimbasa_city", "Driftveil City": "driftveil_city", "Route 6": "route_6",
    "Clay Tunnel": "clay_tunnel", "PWT - Plasma Frigate (First Visit)": "pokemon_world_tournament",
    "Chargestone Cave": "chargestone_cave", "Relic Passage - Driftveil Side": "relic_passage", "Mistralton Cave": "mistralton_cave",
    "Route 7": "route_7", "Celestial Tower": "celestial_tower", "Twist Mountain - Mistralton Side": "twist_mountain",
    "Mistralton City": "mistralton_city", "Reversal Mountain": "reversal_mountain", "Strange House": "strange_house",
    "Undella Town": "undella_town", "Undella Bay": "undella_bay", "Route 14": "route_14", "Abundant Shrine": "abundant_shrine",
    "Route 13": "route_13", "Lacunosa Town": "lacunosa_town", "Route 12": "route_12", "Village Bridge": "village_bridge",
    "Route 11": "route_11", "Opelucid City": "opelucid_city", "Route 9": "route_9", "Seaside Cave": "seaside_cave",
    "Route 21": "route_21", "Route 22": "route_22", "Humilau City": "humilau_city",
    "Route 21 - Plasma Frigate (Second Visit)": "plasma_frigate", "Giant Chasm - Plasma Frigate (Third Visit)": "giant_chasm",
    "Route 23": "route_23", "Victory Road": "victory_road", "The Pokémon League": "pokemon_league",
    "PWT - Postgame": "pokemon_world_tournament", "The Pokémon League - Second Matches": "pokemon_league",
    "Undella Town - Postgame": "undella_town", "P2 Laboratory - Plasma Frigate (Postgame)": "p2_laboratory",
    "Icirrus City - Postgame": "icirrus_city", "Nature Preserve": "nature_preserve", "Striation City": "striaton_city",
    "Wellspring Cave": "wellspring_cave", "N's Castle": "victory_road", "Nacrene City - Postgame": "nacrene_city",
}
# Sections left out, with why.
SKIP_SECTIONS = {
    "Black Tower & White Treehollow - Postgame": "Black City and White Forest are not modelled",
    "Faraway Island": "Faraway Island (Red) is not a place in the data",
}
# Sections and trainers that follow the postgame.
POSTGAME_SECTIONS = {"PWT - Postgame", "The Pokémon League - Second Matches", "Undella Town - Postgame",
                     "P2 Laboratory - Plasma Frigate (Postgame)", "Icirrus City - Postgame", "Nature Preserve",
                     "Striation City", "Wellspring Cave", "N's Castle", "Nacrene City - Postgame"}
# Teams the docs give with Pokémon that are props, not species: Colress's Pokéstar Studios creations
# (Trainer Changes.txt:1840, "F-00", "MT", "UFO").
PROP_SPECIES = {"F-00", "MT", "MT2", "UFO"}
# Version sub-headings: trainers under them exist in one version only.
VERSION_SUBS = {"Blaze Black 2 Redux": "B", "Volt White 2 Redux": "W"}

# A Challenge Mode team under another name than its Normal Mode counterpart: on Challenge Mode Lenora fights
# alongside Hawes (Trainer Changes.txt:1001, "LENORA AND HAWES - [Challenge mode]").
CHALLENGE_PAIRS = {"LENORA AND HAWES": "LENORA"}

# Documentation slips the build corrects, each with its evidence.
DOC_FIXES = {
    # Trainer Changes.txt:315: Hugh's Pansage is "lv.19" in a team of Lv8-10 Pokémon; nuzlocke.app's league
    # (leagues/blazevolt2.txt, r1_n) and the Challenge Mode level guide (Lv11 for this battle) say Lv9.
    ("Floccesy Ranch", "HUGH", "Pansage", 19): 9,
}

# --------------------------------------------------------------------------- bosses

# (boss id, name, kind, section, doc label, sub or None, extra fields, nz Normal id, nz Challenge id,
#  timeline anchor: ("location" | "boss", id) it follows; None keeps Black 2's place)
BOSSES = [
    ("hugh_floccesy", "Hugh", "rival", "Floccesy Ranch", "HUGH", None, {}, "r1_n", "r1_c", None),
    ("roxanne", "Roxanne", "mini_boss", "Aspertia City", "ROXANNE", "Trainer School", {"optional": True}, "o1_n", "o1_c", ("boss", "hugh_floccesy")),
    ("cheren", "Cheren", "gym_leader", "Aspertia City", "LEADER CHEREN", None, {}, "1_n", "1_c", None),
    ("brawly", "Brawly", "mini_boss", "Virbank City", "BRAWLY", None, {"optional": True}, "o2_n", "o2_c", ("location", "virbank_city")),
    ("roxie", "Roxie", "gym_leader", "Virbank City", "LEADER ROXIE", None, {}, "2_n", "2_c", None),
    ("brycen", "Brycen", "gym_leader", "Virbank City", "BRYCEN", None, {}, "3_n", "3_c", ("boss", "roxie")),
    ("wattson", "Wattson", "mini_boss", "Castelia City", "WATTSON", None, {"optional": True}, "o3_n", "o3_c", ("location", "castelia_city")),
    ("burgh", "Burgh", "gym_leader", "Castelia City", "LEADER BURGH", None, {}, "4_n", "4_c", None),
    ("colress_route_4", "Colress", "evil_team", "Route 4 - Post-Burgh", "COLRESS", None, {}, "col1", "col1", None),
    ("lenora", "Lenora", "mini_boss", "Nimbasa City", "LENORA", None, {}, "5_n", "5_c", ("location", "nimbasa_city")),
    ("ingo_emmet", "Ingo and Emmet", "mini_boss", "Nimbasa City", "SUBWAY BOSSES INGO AND EMMET", None, {"optional": True}, "emin", "emin", ("boss", "lenora")),
    ("flannery", "Flannery", "mini_boss", "Nimbasa City", "FLANNERY", None, {"optional": True}, "o4_n", "o4_c", ("location", "anville_town")),
    ("elesa", "Elesa", "gym_leader", "Amusement Park", "LEADER ELESA", None, {}, "6_n", "6_c", ("location", "lostlorn_forest")),
    ("charles", "Charles", "mini_boss", "Route 5", "CHARLES", None, {}, "charles", "charles", ("boss", "elesa")),
    ("rood", "Rood", "evil_team", "Driftveil City", "ROOD", None, {}, "rood", "rood", ("location", "driftveil_city")),
    ("norman", "Norman", "mini_boss", "Driftveil City", "NORMAN", None, {"optional": True}, "o5_n", "o5_c", ("boss", "rood")),
    ("clay", "Clay", "gym_leader", "Driftveil City", "LEADER CLAY", None, {}, "7_n", "7_c", None),
    ("hugh_route_6", "Hugh", "rival", "Route 6", "HUGH", None, {}, "r2", "r2", ("location", "route_6")),
    ("juan", "Juan", "mini_boss", "Mistralton City", "JUAN", None, {"optional": True}, "o6_n", "o6_c", ("location", "mistralton_city")),
    ("skyla", "Skyla", "gym_leader", "Mistralton City", "LEADER SKYLA", None, {}, "8_n", "8_c", None),
    ("bianca_reversal_mountain", "Bianca", "rival", "Reversal Mountain", "BIANCA", None, {}, "bianca_n", "bianca_c", ("location", "reversal_mountain")),
    ("hugh_undella", "Hugh", "rival", "Undella Town", "HUGH", None, {}, "r3_n", "r3_c", None),
    ("zinzolin_lacunosa", "Zinzolin", "evil_team", "Lacunosa Town", "ZINZOLIN", None, {}, "zinz1", "zinz1", None),
    ("benga", "Benga", "mini_boss", "Route 12", "BENGA", None, {}, "benga_n", "benga_c", ("location", "route_12")),
    ("winona", "Winona", "mini_boss", "Opelucid City", "WINONA", None, {"optional": True}, "o7_n", "o7_c", ("location", "opelucid_city")),
    ("drayden", "Drayden", "gym_leader", "Opelucid City", "LEADER DRAYDEN", None, {}, "9_n", "9_c", None),
    ("zinzolin_opelucid", "Zinzolin", "evil_team", "Opelucid City", "ZINZOLIN", None, {}, "zinz2", "zinz2", None),
    ("tate_liza", "Tate and Liza", "mini_boss", "Humilau City", "TATE AND LIZA", None, {"optional": True}, "o8_n", "o8_c", ("location", "humilau_city")),
    ("marlon", "Marlon", "gym_leader", "Humilau City", "LEADER MARLON", None, {}, "10_n", "10_c", None),
    ("zinzolin_frigate", "Zinzolin", "evil_team", "Route 21 - Plasma Frigate (Second Visit)", "ZINZOLIN", None, {}, "zinz3_n", "zinz3_c", None),
    ("zinzolin_giant_chasm", "Zinzolin", "evil_team", "Giant Chasm - Plasma Frigate (Third Visit)", "ZINZOLIN", None, {}, "zinz4_n", "zinz4_c", None),
    ("colress_giant_chasm", "Colress", "evil_team", "Giant Chasm - Plasma Frigate (Third Visit)", "COLRESS", None, {}, "col3_n", "col3_c", None),
    ("ghetsis", "Ghetsis", "evil_team", "Giant Chasm - Plasma Frigate (Third Visit)", "GHETSIS", None, {}, "ghetsis_n", "ghetsis_c", None),
    ("hugh_victory_road", "Hugh", "rival", "Victory Road", "HUGH", None, {}, "r4_n", "r4_c", None),
    ("shauntal", "Shauntal", "elite_four", "The Pokémon League", "SHAUNTAL", None, {}, "e1_n", "e1_c", None),
    ("grimsley", "Grimsley", "elite_four", "The Pokémon League", "GRIMSLEY", None, {}, "e2_n", "e2_c", None),
    ("caitlin", "Caitlin", "elite_four", "The Pokémon League", "CAITLIN", None, {}, "e3_n", "e3_c", None),
    ("marshal", "Marshal", "elite_four", "The Pokémon League", "MARSHAL", None, {}, "e4_n", "e4_c", None),
    ("iris", "Iris", "champion", "The Pokémon League", "CHAMPION IRIS", None, {}, "champ_n", "champ_c", None),
]
# Challenge Mode only: "Speak to/battle Lance at the end of Victory Road. (On Challenge Mode only, you are required
# to battle him.)" (Legendary Locations.txt:105; Trainer Changes.txt:3321).
CHALLENGE_ONLY_BOSSES = [
    ("lance", "Lance", "mini_boss", "Victory Road", "LANCE", "Weather Trainers and Lance", {}, None, "o9_c", ("location", "victory_road")),
]
# Victory Road's weather trainers: "Mandatory nature of these fights depends on your chosen difficulty"
# (Trainer Changes.txt:3285); nuzlocke.app lists them as optional fights.
WEATHER_TRAINERS = [
    ("caroll", "Hail Trainer Caroll", "Hail Trainer Caroll", "o9_hail"),
    ("elmer", "Sun Trainer Elmer", "Sun Trainer Elmer", "o9_sun"),
    ("porta", "Rain Trainer Porta", "Rain Trainer Porta", "o9_rain"),
    ("sterling", "Sand Trainer Sterling", "Sand Trainer Sterling", "o9_sand"),
]
# Black 2's bosses that Redux has no battle for: the Driftveil tournament (the PWT section has only grunts) and
# the Shadow Triad's Opelucid battle as a boss (the docs list it as an uncrowned trainer).
DROP_BOSSES = {"hugh_tournament", "cheren_tournament", "colress_tournament", "shadow_opelucid"}
# Black 2's bosses the docs give no team for: they keep the vanilla team (with a note).
KEEP_BOSSES = {"hugh_aspertia"}
# Hugh's battles are keyed by the player's starter; his team answers it ("(If you picked Oshawott)").

# --------------------------------------------------------------------------- specials

# (id, type, species or [options], level, location, area or None, requires, notes, extra fields, source line)
# Gift Pokemon.txt, Trade Changes.txt, Legendary Locations.txt and Wild Area Changes.txt's special tables.
GIFTS = [
    ("starter", "starter", ["snivy", "tepig", "oshawott"], 5, "aspertia_city", None, [],
     "From Bianca at the Aspertia City lookout, holding an Oran Berry, always with its first ability.", {"choice_group": "starter"}, "Gift Pokemon.txt:19"),
    ("elemental_monkey", "gift", ["pansage", "panpour", "pansear"], 5, "floccesy_town", None, [],
     "From the Mart assistant: the monkey your starter beats (Tepig: Pansage, Snivy: Panpour, Oshawott: Pansear).",
     {"choice_group": "elemental_monkey"}, "Gift Pokemon.txt:31"),
    ("floccesy_egg", "egg", ["pichu", "igglybuff", "teddiursa", "slugma", "tyrogue", "smoochum", "elekid", "magby", "carvanha",
                             "spheal", "budew", "munna", "blitzle", "vanillite", "litwick", "elgyem", "cubchoo"], 1,
     "floccesy_ranch", None, [], "From the Day-Care woman past Hugh's battle; hatches into one of 17 at random.", {}, "Gift Pokemon.txt:45"),
    ("kanto_starter", "gift", ["bulbasaur", "charmander", "squirtle"], 5, "virbank_city", None, ["badge:basic"],
     "From the Juggler in the house by the Gym. Each knows an event move.", {"choice_group": "kanto_starter"}, "Gift Pokemon.txt:58"),
    ("meditite_egg", "egg", "meditite", 1, "virbank_city", None, ["boss:brawly"], "From Brawly after his battle.", {}, "Gift Pokemon.txt:68"),
    ("eevee", "gift", "eevee", 10, "castelia_city", None, ["badge:toxic"],
     "From Amanita in Fennel's office (Easy and Normal Mode; postgame on Challenge Mode).", {}, "Gift Pokemon.txt:79"),
    ("johto_starter", "gift", ["chikorita", "cyndaquil", "totodile"], 5, "castelia_city", None, ["badge:toxic"],
     "From the Juggler on the Battle Company's top floor.", {"choice_group": "johto_starter"}, "Gift Pokemon.txt:90"),
    ("battle_company_egg", "egg", ["bonsly", "mime_jr", "glameow", "stunky"], 1, "castelia_city", None, ["badge:toxic"],
     "From the Janitor after every Battle Company trainer; hatches into one of four at random.", {}, "Gift Pokemon.txt:99"),
    ("roark_fossil", "fossil", ["omanyte", "kabuto", "lileep", "anorith", "cranidos", "shieldon", "tirtouga", "archen"], 25,
     "relic_castle", None, ["badge:insect"], "Roark, at the Desert Resort entrance of the Relic Castle, offers a random fossil; the scientist beside him revives it.",
     {"choice_group": "roark_fossil"}, "Gift Pokemon.txt:111"),
    ("hoenn_starter", "gift", ["treecko", "torchic", "mudkip"], 5, "anville_town", None, ["badge:insect"],
     "From the Juggler in Anville Town's south-western house.", {"choice_group": "hoenn_starter"}, "Gift Pokemon.txt:126"),
    ("sinnoh_starter", "gift", ["turtwig", "chimchar", "piplup"], 5, "driftveil_city", None, ["badge:bolt"],
     "From the Juggler in Driftveil City's south-western house.", {"choice_group": "sinnoh_starter"}, "Gift Pokemon.txt:135"),
    ("zorua", "gift", "zorua", 30, "driftveil_city", None, ["boss:rood"], "N's Zorua, from Rood at the Plasma safehouse.", {}, "Gift Pokemon.txt:144"),
    ("corsola", "gift", "corsola", 30, "route_6", None, ["badge:quake"],
     "From the scientist at the back of the Season Research Lab: shiny, with Regenerator.", {}, "Gift Pokemon.txt:154"),
]
STATICS = [
    # id, species, level, location, area, requires, notes, extra, source
    ("stantler", "stantler", 30, "route_5", None, ["badge:bolt"], "Guaranteed in the Hidden Grotto Bianca shows you.", {}, "Gift Pokemon.txt:179"),
    ("route_4_bird", {"B": "mandibuzz", "W": "braviary"}, 30, "route_4", None, ["badge:insect"], "A special encounter on Route 4.", {}, "Wild Area Changes.txt:441"),
    ("volcarona", "volcarona", 40, "relic_castle", "relic_castle_volcarona_room", ["badge:quake"], "Deep in the Relic Castle, reached from the PWT's Relic Passage.", {"legendary": False}, "Gift Pokemon.txt:186"),
    ("crustle", "crustle", 50, "seaside_cave", "seaside_cave_1f", ["badge:legend"], "Blocking the way in Seaside Cave.", {}, "Wild Area Changes.txt:1180"),
    ("jellicent", "jellicent", 45, "undella_bay", "undella_bay", ["field_move:surf"], "Blaze Black 2: male; Volt White 2: female.", {}, "Wild Area Changes.txt:1096"),
    ("lapras", "lapras", 50, "village_bridge", "village_bridge", ["field_move:surf"], "Swimming in the water behind the bridge.", {}, "Gift Pokemon.txt:193"),
    ("rotom", "rotom", 50, "opelucid_city", None, ["badge:jet"], "In the back room of Shopping Mall Nine (Route 9), among the appliances.", {}, "Gift Pokemon.txt:200"),
    ("cobalion", "cobalion", 50, "route_13", "route_13", [], "In a small grove.", {"legendary": True}, "Wild Area Changes.txt:1270"),
    ("virizion", "virizion", 50, "route_11", "route_11", [], "Jumps down in front of you.", {"legendary": True}, "Wild Area Changes.txt:1350"),
    ("terrakion", "terrakion", 50, "route_22", "route_22", ["boss:marlon"], "After Marlon.", {"legendary": True}, "Wild Area Changes.txt:1460"),
    ("kyurem", "kyurem", 75, "giant_chasm", "giant_chasm_forest_cave", ["flag:champion"], "In the Giant Chasm, after the Hall of Fame.", {"legendary": True}, "Wild Area Changes.txt:1580"),
    ("tao_dragon", {"B": "zekrom", "W": "reshiram"}, 75, "dragonspiral_tower", None, ["flag:champion"],
     "Atop Dragonspiral Tower, after beating N at his castle; the other dragon follows from the stone Kyurem earns.", {"legendary": True}, "Wild Area Changes.txt:2000"),
    ("tao_dragon_2", {"B": "reshiram", "W": "zekrom"}, 75, "dragonspiral_tower", None, ["flag:champion"],
     "Atop Dragonspiral Tower, with the stone the old lady in Opelucid gives for Kyurem.", {"legendary": True}, "Legendary Locations.txt:420"),
    ("arceus", "arceus", 80, "nature_preserve", "nature_sanctuary", ["flag:champion"], "At the end of Looker's postgame quest, with the Azure Flute.", {"legendary": True}, "Wild Area Changes.txt:2503"),
    # Legendary Locations.txt: no levels given
    ("articuno", "articuno", None, "giant_chasm", "giant_chasm_outside", ["flag:champion"], "Outside the Giant Chasm, after Bronius's story.", {"legendary": True}, "Legendary Locations.txt:41"),
    ("zapdos", "zapdos", None, "chargestone_cave", None, ["flag:champion"], "In Chargestone Cave, after Bronius's story.", {"legendary": True}, "Legendary Locations.txt:44"),
    ("moltres", "moltres", None, "reversal_mountain", None, ["flag:champion"], "On a ledge outside Reversal Mountain, after Bronius's story.", {"legendary": True}, "Legendary Locations.txt:47"),
    ("mewtwo", "mewtwo", None, "wellspring_cave", None, ["flag:champion"], "In the basement of Wellspring Cave, after beating Blue.", {"legendary": True}, "Legendary Locations.txt:62"),
    ("raikou", "raikou", None, "chargestone_cave", None, ["flag:champion"], "Around Chargestone Cave, after meeting Morty on Route 3.", {"legendary": True}, "Legendary Locations.txt:89"),
    ("entei", "entei", None, "route_23", None, ["flag:champion"], "On a ledge behind a house, after meeting Morty on Route 3.", {"legendary": True}, "Legendary Locations.txt:92"),
    ("suicune", "suicune", None, "route_13", None, ["flag:champion"], "On a cliff overlooking the route, after meeting Morty on Route 3.", {"legendary": True}, "Legendary Locations.txt:95"),
    ("lugia", "lugia", None, "route_17", None, ["flag:champion"], "In the rapids, with the Silver Wing (from Lance) and the bell from Jasmine.", {"legendary": True}, "Legendary Locations.txt:113"),
    ("ho_oh", "ho_oh", None, "aspertia_city", None, ["flag:champion"], "On the Aspertia lookout, with the Rainbow Wing (from Lance) and the bell from Jasmine.", {"legendary": True}, "Legendary Locations.txt:116"),
    ("regirock", "regirock", None, "underground_ruins", "underground_ruins_regi_rooms", ["flag:champion"], "All three Regis can be caught in either version.", {"legendary": True}, "Legendary Locations.txt:142"),
    ("regice", "regice", None, "underground_ruins", "underground_ruins_regi_rooms", ["flag:champion"], "All three Regis can be caught in either version.", {"legendary": True}, "Legendary Locations.txt:142"),
    ("registeel", "registeel", None, "underground_ruins", "underground_ruins_regi_rooms", ["flag:champion"], "All three Regis can be caught in either version.", {"legendary": True}, "Legendary Locations.txt:142"),
    ("latias", "latias", None, "route_15", None, ["flag:champion"], "By the Pokémon Transfer Lab, after seeing the twins in Anville Town. Holds a Soul Dew.", {"legendary": True}, "Legendary Locations.txt:158"),
    ("latios", "latios", None, "route_18", None, ["flag:champion"], "After seeing the twins in Anville Town. Holds a Soul Dew.", {"legendary": True}, "Legendary Locations.txt:161"),
    ("kyogre", "kyogre", None, "abyssal_ruins", None, ["flag:champion"], "At the top of the Abyssal Ruins, with the Blue Orb from Cress.", {"legendary": True}, "Legendary Locations.txt:175"),
    ("groudon", "groudon", None, "desert_resort", None, ["flag:champion"], "In the Desert Resort's sands, with the Red Orb from Chili.", {"legendary": True}, "Legendary Locations.txt:178"),
    ("rayquaza", "rayquaza", None, "celestial_tower", "celestial_tower_roof", ["flag:champion"], "Ring the bell atop the Celestial Tower with the Jade Orb from Cilan.", {"legendary": True}, "Legendary Locations.txt:181"),
    ("jirachi", "jirachi", None, "dreamyard", None, ["flag:champion"], "In the Dreamyard, where the vanilla game's Lati was.", {"legendary": True}, "Legendary Locations.txt:195"),
    ("deoxys", "deoxys", None, "giant_chasm", None, ["flag:champion"], "In the Giant Chasm, after the old man at the Nacrene Museum.", {"legendary": True}, "Legendary Locations.txt:210"),
    ("uxie", "uxie", None, "nacrene_city", None, ["flag:champion"], "In front of the Nacrene Museum, after the Cave of Being.", {"legendary": True}, "Legendary Locations.txt:224"),
    ("mesprit", "mesprit", None, "celestial_tower", "celestial_tower_roof", ["flag:champion"], "Atop the Celestial Tower, after the Cave of Being.", {"legendary": True}, "Legendary Locations.txt:227"),
    ("azelf", "azelf", None, "route_23", None, ["flag:champion"], "By the Strength puzzle, after the Cave of Being.", {"legendary": True}, "Legendary Locations.txt:230"),
    ("dialga", "dialga", None, "mistralton_cave", None, ["flag:champion"], "In Mistralton Cave, during Looker's postgame quest.", {"legendary": True}, "Legendary Locations.txt:263"),
    ("palkia", "palkia", None, "route_18", None, ["flag:champion"], "On Route 18, during Looker's postgame quest.", {"legendary": True}, "Legendary Locations.txt:266"),
    ("heatran", "heatran", None, "reversal_mountain", "reversal_mountain_b1f", ["flag:champion"], "With the Magma Stone from Route 18.", {"legendary": True}, "Legendary Locations.txt:285"),
    ("regigigas", "regigigas", None, "twist_mountain", None, ["flag:champion"], "After the three Regis.", {"legendary": True}, "Legendary Locations.txt:296"),
    ("cresselia", "cresselia", None, "marvelous_bridge", None, ["flag:champion"], "After clearing the Strange House (the Lunar Wing).", {"legendary": True}, "Legendary Locations.txt:314"),
    ("darkrai", "darkrai", None, "strange_house", None, ["flag:champion"], "With Cresselia leading the party, after catching it.", {"legendary": True}, "Legendary Locations.txt:317"),
    ("shaymin", "shaymin", None, "pinwheel_forest", None, ["flag:champion"], "In the Rumination Field, after the postgame walk with Cheren.", {"legendary": True}, "Legendary Locations.txt:348"),
    ("victini", "victini", None, "castelia_city", None, ["badge:toxic"], "In Liberty Garden's lighthouse, past a strong trainer; reachable from Castelia.", {"legendary": True}, "Legendary Locations.txt:365"),
    ("tornadus", "tornadus", None, "moor_of_icirrus", None, ["flag:champion"], "After the Forces of Nature scatter at the Abundant Shrine.", {"legendary": True}, "Legendary Locations.txt:399"),
    ("thundurus", "thundurus", None, "dragonspiral_tower", "dragonspiral_tower_outside", ["flag:champion"], "After the Forces of Nature scatter at the Abundant Shrine.", {"legendary": True}, "Legendary Locations.txt:402"),
    ("landorus", "landorus", None, "abundant_shrine", None, ["flag:champion"], "After Tornadus and Thundurus and the family on Route 7.", {"legendary": True}, "Legendary Locations.txt:405"),
    ("meloetta", "meloetta", None, "accumula_town", None, ["flag:champion"], "In the house up the hill behind the Pokémon Center.", {"legendary": True}, "Legendary Locations.txt:463"),
    ("genesect", "genesect", None, "p2_laboratory", None, ["flag:champion"], "In the P2 Laboratory.", {"legendary": True}, "Legendary Locations.txt:475"),
    # Places the data does not have (Faraway Island, the Entralink, Unity Tower, Pledge Grove): at the place you leave
    # from, with the place in the notes.
    ("mew", "mew", None, "virbank_city", None, ["flag:champion"], "On the new Faraway Island, by boat from Virbank City with N's map (Blaine reads it on Route 15).", {"legendary": True}, "Legendary Locations.txt:74"),
    ("celebi", "celebi", None, "striaton_city", None, ["flag:champion"], "In the Entree Forest at the back of the Entralink (C-Gear: Wireless, Entralink), after Erika's tip in Striaton City.", {"legendary": True}, "Legendary Locations.txt:131"),
    ("giratina", "giratina", None, "opelucid_city", None, ["flag:champion"], "In Unity Tower, after Dialga and Palkia.", {"legendary": True}, "Legendary Locations.txt:269"),
    ("keldeo", "keldeo", None, "moor_of_icirrus", None, ["flag:champion"], "In Pledge Grove, past the Darmanitan, after the Shadow Triad in Icirrus City.", {"legendary": True}, "Legendary Locations.txt:452"),
]
EGGS = [
    ("manaphy_egg", "manaphy", "route_3", ["flag:champion"], "A special Egg at the Route 3 gate.", "Legendary Locations.txt:332"),
]
# Trade Changes.txt: (id, species, requested, location, nature, ability, item, ivs, notes, line)
TRADES = [
    ("trade_togepi", "togepi", "meowth", "route_4", "timid", "serene_grace", "metronome",
     {"hp": 30, "atk": 0, "def": 30, "spa": 30, "spd": 30, "spe": 30}, "From the Lass (Blaze Black 2) or Youngster (Volt White 2).", "Trade Changes.txt:21"),
    ("trade_ditto", "ditto", "feebas", "route_7", "hardy", "imposter", "metal_powder",
     {k: 31 for k in ("hp", "atk", "def", "spa", "spd", "spe")}, "From the Hiker in the house on Route 7.", "Trade Changes.txt:35"),
    ("trade_phione", "phione", "lumineon", "humilau_city", "bashful", "hydration", "lucky_egg",
     {k: 31 for k in ("hp", "atk", "def", "spa", "spd", "spe")}, "From the Rough-Neck in Humilau City.", "Trade Changes.txt:49"),
]
# Black 2's trades Redux keeps: "The Curtis/Yancy trades remain unchanged" (Trade Changes.txt:12) are Unova Link
# trades, not modelled; Black 2's NPC trades are replaced by the three above.

# Wild Area Changes.txt's Hidden Grotto Guide headings -> (location, Black 2's grotto special id it replaces or None).
GROTTOES = {
    "Route 5": ("route_5", "grotto_route_5"),
    "Lostlorn Forest": ("lostlorn_forest", "grotto_lostlorn_forest"),
    "Route 6 - Driftveil Entrance": ("route_6", "grotto_route_6"),
    "Route 6 - Mistralton Cave Entrance": ("route_6", "grotto_route_6_b"),
    "Floccesy Ranch": ("floccesy_ranch", "grotto_floccesy_ranch"),
    "Route 7": ("route_7", "grotto_route_7"),
    "Abundant Shrine - Entrance": ("abundant_shrine", "grotto_abundant_shrine"),
    "Abundant Shrine - Back Pond near Shrine": ("abundant_shrine", "grotto_abundant_shrine_b"),
    "Route 13 - Near Cobalion's Grove": ("route_13", "grotto_route_13"),
    "Route 9": ("route_9", "grotto_route_9"),
    "Route 22": ("route_22", "grotto_route_22"),
    "Giant Chasm": ("giant_chasm", "grotto_giant_chasm"),
    "Route 13 - Outside Giant Chasm": ("route_13", "grotto_route_13_b"),
    "Route 23": ("route_23", "grotto_route_23"),
    "Pinwheel Forest - Deep in the Woods": ("pinwheel_forest", "grotto_pinwheel_forest"),
    "Pinwheel Forest - Challenger's Rock": ("pinwheel_forest", "grotto_pinwheel_forest_b"),
    "Route 3 - In the Dark, Doubles Grass": ("route_3", "grotto_route_3"),
    "Route 3 - Over the Clear, Blue Pond": ("route_3", "grotto_route_3_b"),
    "Route 2": ("route_2", "grotto_route_2"),
    "Route 18": ("route_18", "grotto_route_18"),
}

# --------------------------------------------------------------------------- items

# Item Changes.txt's place headings (and TM table places) -> location.
ITEM_PLACES = {
    "Castellia City Gym": "castelia_city", "Castelia Gardens": "castelia_city", "Shopping Mall Nine": "route_9",
    "Marine Tube": "humilau_city", "Team Plasma Frigate": "plasma_frigate", "Plasma Frigate": "plasma_frigate",
    "PWT": "pokemon_world_tournament", "Driftveil City Marketplace": "driftveil_city", "Lentimas Town": "lentimas_town",
    "Liberty Garden": "castelia_city", "Pokéstar Studios": "pokestar_studios", "Join Avenue": "join_avenue",
    "Marvellous Bridge": "marvelous_bridge", "Striation City": "striaton_city", "Nature Preserve": "nature_preserve",
    "Route 8": "route_8", "Moor of Icirrus": "moor_of_icirrus", "Cave of Being": "cave_of_being",
}
# Gym TMs: the badge they come with (Trainer Changes.txt's leader headings: "{TM83 Work Up}").
GYM_TMS = {"tm83": "cheren", "tm09": "roxie", "tm81": "burgh", "tm72": "elesa", "tm26": "clay", "tm62": "skyla",
           "tm02": "drayden", "tm51": "marlon"}

# New items: Item Changes.txt:17-21 ("Red Scarf -> Ice Stone", "Oval Stone -> Link Cable", "God Stone -> Old Sea Map").
NEW_ITEMS = {
    "ice_stone": {"name": "Ice Stone", "price": 2100, "pocket": "items", "key_item": False,
                  "description": "A peculiar stone that can make certain species of Pokémon evolve. It has an unmistakable snowflake pattern."},
    "link_cable": {"name": "Link Cable", "price": 2100, "pocket": "items", "key_item": False,
                   "description": "Evolves Pokémon that used to evolve by trading, used like an evolution stone."},
    "old_sea_map": {"name": "Old Sea Map", "price": 0, "pocket": "key_items", "key_item": True,
                    "description": "A faded sea chart that shows the way to a certain island (Faraway Island)."},
}

# --------------------------------------------------------------------------- moves

# The 26 moves Redux adds (Move Changes.txt:28-55): the fields PokeAPI does not give in the contract's terms.
NEW_MOVES = {
    "accelerock": ("selected", "priority_hit", ["contact", "protect", "mirror_move"]),
    "boomburst": ("all_adjacent", "hit", ["protect", "mirror_move", "sound"]),
    "breaking_swipe": ("adjacent_foes", "lower_attack_hit", ["contact", "protect", "mirror_move"]),
    "brutal_swing": ("all_adjacent", "hit", ["contact", "protect", "mirror_move"]),
    "dazzling_gleam": ("adjacent_foes", "hit", ["protect", "mirror_move"]),
    "disarming_voice": ("adjacent_foes", "bypass_accuracy", ["protect", "mirror_move", "sound"]),
    "draining_kiss": ("selected", "drain_hit", ["contact", "protect", "mirror_move"]),
    "dual_wingbeat": ("selected", "double_hit", ["contact", "protect", "mirror_move"]),
    "esper_wing": ("selected", "priority_hit", ["protect", "mirror_move"]),
    "fire_lash": ("selected", "lower_defense_hit", ["contact", "protect", "mirror_move"]),
    "infestation": ("selected", "bind_hit", ["contact", "protect", "mirror_move"]),
    "headlong_rush": ("selected", "lower_defenses_hit", ["contact", "protect", "mirror_move"]),
    "high_horsepower": ("selected", "hit", ["contact", "protect", "mirror_move"]),
    "lunge": ("selected", "lower_attack_hit", ["contact", "protect", "mirror_move"]),
    "moonblast": ("selected", "lower_sp_attack_hit", ["protect", "mirror_move"]),
    "mystical_fire": ("selected", "lower_sp_attack_hit", ["protect", "mirror_move"]),
    "nuzzle": ("selected", "paralyze_hit", ["contact", "protect", "mirror_move"]),
    "play_rough": ("selected", "lower_attack_hit", ["contact", "protect", "mirror_move"]),
    "power_up_punch": ("selected", "raise_attack_hit", ["contact", "protect", "mirror_move", "punch"]),
    "psychic_fangs": ("selected", "break_screens_hit", ["contact", "protect", "mirror_move", "bite"]),
    "psyshield_bash": ("selected", "raise_defenses_hit", ["contact", "protect", "mirror_move"]),
    "raging_fury": ("random_foe", "rampage", ["protect", "mirror_move"]),
    "scorching_sands": ("selected", "burn_hit", ["protect", "mirror_move"]),
    "smart_strike": ("selected", "bypass_accuracy", ["contact", "protect", "mirror_move"]),
    "triple_axel": ("selected", "triple_hit", ["contact", "protect", "mirror_move"]),
    "wave_crash": ("selected", "recoil_hit", ["contact", "protect", "mirror_move"]),
}
# PokeAPI's names where they differ from ours.
POKEAPI_MOVE_NAMES = {"faint_attack": "feint-attack", "hi_jump_kick": "high-jump-kick", "smelling_salt": "smelling-salts",
                      "vice_grip": "vise-grip", "selfdestruct": "self-destruct", "softboiled": "soft-boiled",
                      "conversion_2": "conversion-2", "u_turn": "u-turn", "v_create": "v-create", "x_scissor": "x-scissor",
                      "will_o_wisp": "will-o-wisp", "double_edge": "double-edge", "mud_slap": "mud-slap", "lock_on": "lock-on",
                      "wake_up_slap": "wake-up-slap", "power_up_punch": "power-up-punch", "solar_beam": "solar-beam",
                      "thunder_punch": "thunder-punch", "dynamic_punch": "dynamic-punch", "ancient_power": "ancient-power",
                      "extreme_speed": "extreme-speed", "dragon_breath": "dragon-breath", "poison_powder": "poison-powder",
                      "sand_attack": "sand-attack", "thunder_shock": "thunder-shock", "bubble_beam": "bubble-beam",
                      "double_slap": "double-slap", "sonic_boom": "sonic-boom", "smokescreen": "smokescreen",
                      "feather_dance": "feather-dance", "grass_whistle": "grass-whistle", "dynamicpunch": "dynamic-punch"}
