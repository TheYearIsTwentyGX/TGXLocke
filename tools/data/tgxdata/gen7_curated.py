"""What no Gen 7 source states in a usable form: places in story order and their gates, the forms
kept as their own species, which battles are bosses and where Bulbapedia shows each team, the
specials' names, gates and notes, badges, Poké Ride gates and the key items.

Facts are from Bulbapedia's pages (pinned in gen7_bulbapedia.lock.json) and nuzlocke.app's route
and league files (nuzlocke.data). build_gen7.py checks every entry against the sources it reads and
stops when one names something they don't have.
"""

GAMES = {
    "sun": {"vg": "sun_moon", "name": "Pokémon Sun", "counterpart": "moon", "tag": "Su", "slot": 0},
    "moon": {"vg": "sun_moon", "name": "Pokémon Moon", "counterpart": "sun", "tag": "M", "slot": 1},
    "ultra_sun": {"vg": "ultra_sun_ultra_moon", "name": "Pokémon Ultra Sun", "counterpart": "ultra_moon", "tag": "US", "slot": 0},
    "ultra_moon": {"vg": "ultra_sun_ultra_moon", "name": "Pokémon Ultra Moon", "counterpart": "ultra_sun", "tag": "UM", "slot": 1},
}
# A Bulbapedia {{Party}} game code → the games it covers.
PARTY_GAMES = {"SM": {"sun", "moon"}, "USUM": {"ultra_sun", "ultra_moon"}, "Su": {"sun"}, "M": {"moon"}, "US": {"ultra_sun"},
               "UM": {"ultra_moon"}, "SMUSUM": {"sun", "moon", "ultra_sun", "ultra_moon"}}
STARTERS = ["rowlet", "litten", "popplio"]
PLAYERS = [{"id": "elio", "name": "Elio", "gender": "male"}, {"id": "selene", "name": "Selene", "gender": "female"}]
EVIL_TEAM = "Team Skull and the Aether Foundation"

# ------------------------------------------------------------------ species forms
# Forms kept as their own species: those that differ outside battle in type, stats or ability and
# that the games' wild tables, gifts or trainers use. Cosmetic and battle-only forms (Totem-sized,
# Minior's cores, Wishiwashi's School Form, Zygarde's 10% and Complete Formes, Shellos's seas,
# Basculin's stripes) fold into the base species, as do Rotom's appliances and Necrozma's fusions.
# (id, base species, PKHeX form index, PokeAPI pokemon id, name, version groups)
_ALOLA = ["rattata", "raticate", "raichu", "sandshrew", "sandslash", "vulpix", "ninetales", "diglett", "dugtrio",
          "meowth", "persian", "geodude", "graveler", "golem", "grimer", "muk", "exeggutor", "marowak"]
_ALOLA_API = [10091, 10092, 10100, 10101, 10102, 10103, 10104, 10105, 10106, 10107, 10108, 10109, 10110, 10111, 10112, 10113, 10114, 10115]
BOTH = ("sun_moon", "ultra_sun_ultra_moon")
FORMS = [(f"{s}_alola", s, 1, api, None, BOTH) for s, api in zip(_ALOLA, _ALOLA_API)] + [
    ("oricorio_pom_pom", "oricorio", 1, 10123, "Oricorio (Pom-Pom)", BOTH),
    ("oricorio_pau", "oricorio", 2, 10124, "Oricorio (Pa'u)", BOTH),
    ("oricorio_sensu", "oricorio", 3, 10125, "Oricorio (Sensu)", BOTH),
    ("lycanroc_midnight", "lycanroc", 1, 10126, "Lycanroc (Midnight)", BOTH),
    ("lycanroc_dusk", "lycanroc", 2, 10152, "Lycanroc (Dusk)", ("ultra_sun_ultra_moon",)),
]
POKEAPI_FORM_IDS = [f[3] for f in FORMS]
# Base species whose default form has its own name in these games.
BASE_FORM_NAMES = {"oricorio": "Oricorio (Baile)", "lycanroc": "Lycanroc (Midday)"}
# Bulbapedia's form words (catch rows, cards) → a form id suffix; words not listed fold into the base.
FORM_WORDS = {"alolan": "alola", "-alola": "alola", "alola": "alola", "a": "alola", "pom-pom style": "pom_pom", "pa'u style": "pau",
              "sensu style": "sensu", "midnight form": "midnight", "dusk form": "dusk", "-midnight": "midnight", "-dusk": "dusk"}

# ------------------------------------------------------------------ badges and rides
# The Z-Crystals of the trials and grand trials stand in for badges: each marks a cleared trial.
BADGES = {
    "sun_moon": [("normalium", "Normalium Z", "Ilima", "ilima_trial"), ("fightinium", "Fightinium Z", "Hala", "hala"),
                 ("waterium", "Waterium Z", "Lana", "lana_trial"), ("firium", "Firium Z", "Kiawe", "kiawe_trial"),
                 ("grassium", "Grassium Z", "Mallow", "mallow_trial"), ("rockium", "Rockium Z", "Olivia", "olivia"),
                 ("electrium", "Electrium Z", "Sophocles", "sophocles_trial"), ("ghostium", "Ghostium Z", "Acerola", "acerola_trial"),
                 ("darkinium", "Darkinium Z", "Nanu", "nanu"), ("groundium", "Groundium Z", "Hapu", "hapu"),
                 ("dragonium", "Dragonium Z", "Vast Poni Canyon", "kommo_o_trial")],
    "ultra_sun_ultra_moon": [("normalium", "Normalium Z", "Ilima", "ilima_trial"), ("fightinium", "Fightinium Z", "Hala", "hala"),
                             ("waterium", "Waterium Z", "Lana", "lana_trial"), ("firium", "Firium Z", "Kiawe", "kiawe_trial"),
                             ("grassium", "Grassium Z", "Mallow", "mallow_trial"), ("rockium", "Rockium Z", "Olivia", "olivia"),
                             ("electrium", "Electrium Z", "Sophocles", "sophocles_trial"), ("ghostium", "Ghostium Z", "Acerola", "acerola_trial"),
                             ("darkinium", "Darkinium Z", "Nanu", "nanu"), ("dragonium", "Dragonium Z", "Vast Poni Canyon", "kommo_o_trial"),
                             ("fairium", "Fairium Z", "Mina", "mina_trial"), ("groundium", "Groundium Z", "Hapu", "hapu")],
}
# Poké Ride: no HMs in Alola. Each ride is a field move, unlocked by the story (Bulbapedia, Poké Ride).
RIDES = {
    "tauros_charge": ("badge:fightinium", "Tauros Charge, from Hala after the grand trial: smashes rocks."),
    "stoutland_search": ("badge:fightinium", "Stoutland Search, from Mallow at Paniola Ranch: finds hidden items."),
    "lapras_paddle": ("badge:waterium", "Lapras Paddle, from Lana after her trial: travel on water."),
    "charizard_glide": ("badge:firium", "Charizard Glide, from Kiawe after his trial: fly to visited places."),
    "mudsdale_gallop": ("badge:rockium", "Mudsdale Gallop, from Hapu on Route 12: crosses rocky ground."),
    "sharpedo_jet": ("badge:electrium", "Sharpedo Jet, from Grimsley on Route 15: fast travel on water, breaks rocks at sea."),
    "machamp_shove": ("badge:darkinium", "Machamp Shove, from Hapu's grandmother on Poni Island: pushes boulders."),
}
SURF = "field_move:lapras_paddle"
ROD = "item:fishing_rod"

# ------------------------------------------------------------------ places
MELEMELE, AKALA, ULAULA, PONI, POST = [], ["badge:fightinium"], ["badge:rockium"], ["badge:darkinium"], ["flag:champion"]
# pid → (name, kind, Bulbapedia page or None, sub-headings of its Pokémon section to read (None: all), requires, postgame)
PLACES = {
    "iki_town": ("Iki Town", "town", "Iki Town", None, MELEMELE, False),
    "route_1": ("Route 1", "route", "Alola Route 1", ("Route 1 proper",), MELEMELE, False),
    "hauoli_outskirts": ("Hau'oli Outskirts", "route", "Alola Route 1", ("Hau'oli Outskirts",), MELEMELE, False),
    "trainers_school": ("Trainers' School", "building", "Trainers' School (Alola)", None, MELEMELE, False),
    "hauoli_city": ("Hau'oli City", "city", "Hau'oli City", None, MELEMELE, False),
    "route_2": ("Route 2", "route", "Alola Route 2", None, MELEMELE, False),
    "hauoli_cemetery": ("Hau'oli Cemetery", "landmark", "Hau'oli Cemetery", None, MELEMELE, False),
    "verdant_cavern": ("Verdant Cavern", "dungeon", "Verdant Cavern", None, MELEMELE, False),
    "route_3": ("Route 3", "route", "Alola Route 3", None, MELEMELE, False),
    "melemele_meadow": ("Melemele Meadow", "landmark", "Melemele Meadow", None, MELEMELE, False),
    "seaward_cave": ("Seaward Cave", "dungeon", "Seaward Cave", None, MELEMELE, False),
    "kalae_bay": ("Kala'e Bay", "landmark", "Kala'e Bay", None, MELEMELE, False),
    "ten_carat_hill": ("Ten Carat Hill", "dungeon", "Ten Carat Hill", None, MELEMELE, False),
    "melemele_sea": ("Melemele Sea", "water", "Melemele Sea", None, [SURF], False),
    "heahea_city": ("Heahea City", "city", "Heahea City", None, AKALA, False),
    "heahea_beach": ("Heahea Beach", "landmark", "Heahea Beach", None, AKALA, False),
    "route_4": ("Route 4", "route", "Alola Route 4", None, AKALA, False),
    "paniola_town": ("Paniola Town", "town", "Paniola Town", None, AKALA, False),
    "paniola_ranch": ("Paniola Ranch", "landmark", "Paniola Ranch", None, AKALA, False),
    "route_5": ("Route 5", "route", "Alola Route 5", None, AKALA, False),
    "brooklet_hill": ("Brooklet Hill", "landmark", "Brooklet Hill", None, AKALA, False),
    "route_6": ("Route 6", "route", "Alola Route 6", None, AKALA, False),
    "royal_avenue": ("Royal Avenue", "landmark", "Royal Avenue", None, AKALA, False),
    "route_7": ("Route 7", "route", "Alola Route 7", None, AKALA, False),
    "wela_volcano_park": ("Wela Volcano Park", "landmark", "Wela Volcano Park", None, AKALA, False),
    "route_8": ("Route 8", "route", "Alola Route 8", None, AKALA, False),
    "dividing_peak_tunnel": ("Dividing Peak Tunnel", "dungeon", "Dividing Peak Tunnel", None, AKALA, False),
    "lush_jungle": ("Lush Jungle", "dungeon", "Lush Jungle", None, AKALA, False),
    "diglett_tunnel": ("Diglett's Tunnel", "dungeon", "Diglett's Tunnel", None, AKALA, False),
    "route_9": ("Route 9", "route", "Alola Route 9", None, AKALA, False),
    "konikoni_city": ("Konikoni City", "city", "Konikoni City", None, AKALA, False),
    "memorial_hill": ("Memorial Hill", "landmark", "Memorial Hill", None, AKALA, False),
    "akala_outskirts": ("Akala Outskirts", "route", "Akala Outskirts", None, AKALA, False),
    "ruins_of_life": ("Ruins of Life", "landmark", "Ruins of Life", None, AKALA, False),
    "hano_beach": ("Hano Beach", "landmark", "Hano Beach", None, AKALA, False),
    "malie_city": ("Malie City", "city", "Malie City", None, ULAULA, False),
    "malie_garden": ("Malie Garden", "landmark", "Malie Garden", None, ULAULA, False),
    "route_10": ("Route 10", "route", "Alola Route 10", None, ULAULA, False),
    "mount_hokulani": ("Mount Hokulani", "landmark", "Mount Hokulani", None, ULAULA, False),
    "hokulani_observatory": ("Hokulani Observatory", "building", "Hokulani Observatory", None, ULAULA, False),
    "route_11": ("Route 11", "route", "Alola Route 11", None, ULAULA, False),
    "route_12": ("Route 12", "route", "Alola Route 12", None, ULAULA, False),
    "blush_mountain": ("Blush Mountain", "landmark", "Blush Mountain", None, ULAULA, False),
    "ulaula_beach": ("Ula'ula Beach", "landmark", "Ula'ula Beach", None, ULAULA, False),
    "route_13": ("Route 13", "route", "Alola Route 13", None, ULAULA, False),
    "tapu_village": ("Tapu Village", "town", "Tapu Village", None, ULAULA, False),
    "route_15": ("Route 15", "route", "Alola Route 15", None, ULAULA, False),
    "aether_house": ("Aether House", "building", "Aether House", None, ULAULA, False),
    "route_14": ("Route 14", "route", "Alola Route 14", None, ULAULA, False),
    "thrifty_megamart": ("Thrifty Megamart", "building", "Thrifty Megamart (Abandoned Site)", None, ULAULA, False),
    "po_town": ("Po Town", "town", "Po Town", None, ULAULA, False),
    "route_16": ("Route 16", "route", "Alola Route 16", None, ULAULA, False),
    "ulaula_meadow": ("Ula'ula Meadow", "landmark", "Ula'ula Meadow", None, ULAULA, False),
    "route_17": ("Route 17", "route", "Alola Route 17", None, ULAULA, False),
    "haina_desert": ("Haina Desert", "landmark", "Haina Desert", None, ULAULA, False),
    "aether_paradise": ("Aether Paradise", "building", "Aether Paradise", None, ULAULA, False),
    "seafolk_village": ("Seafolk Village", "town", "Seafolk Village", None, PONI, False),
    "poni_wilds": ("Poni Wilds", "route", "Poni Wilds", None, PONI, False),
    "ancient_poni_path": ("Ancient Poni Path", "route", "Ancient Poni Path", None, PONI, False),
    "poni_breaker_coast": ("Poni Breaker Coast", "landmark", "Poni Breaker Coast", None, PONI, False),
    "exeggutor_island": ("Exeggutor Island", "landmark", "Exeggutor Island", None, PONI, False),
    "vast_poni_canyon": ("Vast Poni Canyon", "dungeon", "Vast Poni Canyon", None, PONI, False),
    "altar_of_the_sunne": ("Altar of the Sunne", "landmark", "Altar of the Sunne", None, PONI, False),
    "altar_of_the_moone": ("Altar of the Moone", "landmark", "Altar of the Moone", None, PONI, False),
    "ultra_deep_sea": ("Ultra Deep Sea", "landmark", "Ultra Deep Sea", None, PONI, False),
    "ultra_megalopolis": ("Ultra Megalopolis", "city", "Megalo Tower", None, PONI, False),
    "mount_lanakila": ("Mount Lanakila", "dungeon", "Mount Lanakila", None, PONI, False),
    "pokemon_league": ("Pokémon League", "building", "Pokémon League (Alola)", None, PONI, False),
    "lake_of_the_sunne": ("Lake of the Sunne", "landmark", "Lake of the Sunne", None, POST, True),
    "lake_of_the_moone": ("Lake of the Moone", "landmark", "Lake of the Moone", None, POST, True),
    "poni_grove": ("Poni Grove", "route", "Poni Grove", None, POST, True),
    "poni_plains": ("Poni Plains", "route", "Poni Plains", None, POST, True),
    "poni_meadow": ("Poni Meadow", "landmark", "Poni Meadow", None, POST, True),
    "resolution_cave": ("Resolution Cave", "dungeon", "Resolution Cave", None, POST, True),
    "poni_coast": ("Poni Coast", "route", "Poni Coast", None, POST, True),
    "poni_gauntlet": ("Poni Gauntlet", "route", "Poni Gauntlet", None, POST, True),
    "sandy_cave": ("Sandy Cave", "dungeon", "Sandy Cave", None, POST, True),
    "ruins_of_conflict": ("Ruins of Conflict", "landmark", "Ruins of Conflict", None, POST, True),
    "ruins_of_abundance": ("Ruins of Abundance", "landmark", "Ruins of Abundance", None, POST, True),
    "ruins_of_hope": ("Ruins of Hope", "landmark", "Ruins of Hope", None, POST, True),
    "ultra_space_wilds": ("Ultra Space Wilds", "landmark", "Ultra Space Wilds", None, POST, True),
}
# Story order per version group (nuzlocke.app's route lists, Bulbapedia's walkthroughs).
ORDER = {
    "sun_moon": [
        "iki_town", "route_1", "hauoli_outskirts", "trainers_school", "hauoli_city", "route_2", "hauoli_cemetery", "verdant_cavern",
        "route_3", "melemele_meadow", "seaward_cave", "kalae_bay", "ten_carat_hill",
        "heahea_city", "route_4", "paniola_town", "paniola_ranch", "route_5", "brooklet_hill", "melemele_sea", "route_6", "royal_avenue",
        "route_7", "wela_volcano_park", "route_8", "lush_jungle", "diglett_tunnel", "route_9", "konikoni_city", "memorial_hill",
        "akala_outskirts", "ruins_of_life", "hano_beach",
        "malie_city", "malie_garden", "route_10", "mount_hokulani", "hokulani_observatory", "route_11", "route_12", "blush_mountain",
        "ulaula_beach", "route_13", "tapu_village", "route_15", "aether_house", "route_14", "thrifty_megamart", "po_town", "route_16",
        "ulaula_meadow", "route_17", "haina_desert", "aether_paradise",
        "seafolk_village", "poni_wilds", "ancient_poni_path", "poni_breaker_coast", "exeggutor_island", "vast_poni_canyon",
        "altar_of_the_sunne", "altar_of_the_moone", "ultra_deep_sea", "mount_lanakila", "pokemon_league",
        "lake_of_the_sunne", "lake_of_the_moone", "poni_grove", "poni_plains", "poni_meadow", "resolution_cave", "poni_coast",
        "poni_gauntlet", "ruins_of_conflict", "ruins_of_abundance", "ruins_of_hope",
    ],
    "ultra_sun_ultra_moon": [
        "route_1", "iki_town", "hauoli_outskirts", "trainers_school", "hauoli_city", "route_2", "hauoli_cemetery", "verdant_cavern",
        "route_3", "melemele_meadow", "seaward_cave", "kalae_bay", "ten_carat_hill",
        "heahea_city", "heahea_beach", "route_4", "paniola_town", "paniola_ranch", "route_5", "brooklet_hill", "melemele_sea", "route_6",
        "royal_avenue", "route_7", "wela_volcano_park", "dividing_peak_tunnel", "route_8", "lush_jungle", "diglett_tunnel", "route_9",
        "konikoni_city", "memorial_hill", "akala_outskirts", "ruins_of_life", "hano_beach",
        "malie_city", "malie_garden", "route_10", "mount_hokulani", "hokulani_observatory", "route_11", "route_12", "blush_mountain",
        "ulaula_beach", "route_13", "tapu_village", "route_15", "aether_house", "route_14", "thrifty_megamart", "po_town", "route_16",
        "ulaula_meadow", "route_17", "haina_desert", "aether_paradise",
        "seafolk_village", "poni_wilds", "ancient_poni_path", "poni_breaker_coast", "vast_poni_canyon", "ultra_megalopolis",
        "exeggutor_island", "mount_lanakila", "pokemon_league",
        "lake_of_the_sunne", "lake_of_the_moone", "poni_grove", "poni_plains", "poni_meadow", "resolution_cave", "poni_coast",
        "poni_gauntlet", "sandy_cave", "ruins_of_conflict", "ruins_of_abundance", "ruins_of_hope", "ultra_space_wilds",
    ],
}
# Places only one version of a pair has.
VERSION_PLACES = {"altar_of_the_sunne": {"sun"}, "altar_of_the_moone": {"moon"},
                  "lake_of_the_sunne": {"sun", "ultra_sun"}, "lake_of_the_moone": {"moon", "ultra_moon"}}
# Areas a ride opens: (version group, place, words of the area's name) → requirements.
AREA_REQUIRES = [
    (None, "route_1", "blocked by rocks", ["field_move:tauros_charge"]),
    (None, "ten_carat_hill", "Farthest Hollow", ["field_move:machamp_shove"]),
    (None, "vast_poni_canyon", "Caves", []),
]
# Extra Bulbapedia pages the build reads (bosses and items found off the place pages).
# Where each TM is found or bought, for the TMs the place pages' item lists do not have (marts, the TM shop).
TM_PAGE = "List of TM locations in Generation VII"
# Buildings the TM list names, by the place they stand in.
TM_PLACE_ALIASES = {"Hano Grand Resort": "hano_beach", "Shady House": "po_town", "Thrifty Megamart": "thrifty_megamart"}
EXTRA_PAGES = ["Shady House", "Kantonian Gym", TM_PAGE]

# ------------------------------------------------------------------ bosses
# (id, name, kind, place, nzsav, source, options). Sources:
#   ("party", page, heading words, trainer names): the {{Party}} teams in sections whose heading path
#       has every word; one team per starter when the caption names the player's choice;
#   ("totem", page, {game: (species, level, heading or None)}): a Totem Pokémon and its allies, from
#       the {{Pokémon}} cards of the section whose first card is that Totem;
#   ("card", page, species, level): one {{Pokémon}} card (Ultra Necrozma).
# Options: badge, optional, postgame, games (only those games), notes, size (team size, when a
# trainer has two teams in one section), after (the place the battle follows in the timeline).
SM, USUM = "Pokémon Sun and Moon", "Pokémon Ultra Sun and Ultra Moon"
BOSSES = {
    "sun_moon": [
        ("hau_iki_town", "Hau (Iki Town)", "rival", "iki_town", "r1", ("party", "Iki Town", (SM, "First battle"), ("Hau",)), {}),
        ("hau_festival", "Hau (Iki Town festival)", "rival", "iki_town", "r2", ("party", "Iki Town", (SM, "Festival battle"), ("Hau",)),
         {"after": "trainers_school"}),
        ("ilima", "Ilima", "mini_boss", "hauoli_city", "1", ("party", "Hau'oli City", (SM, "Marina"), ("Ilima",)), {}),
        ("ilima_trial", "Ilima's trial", "gym_leader", "verdant_cavern", "1a",
         ("totem", "Verdant Cavern", {"sun": ("Gumshoos", 12, "Sun"), "moon": ("Raticate", 12, "Moon")}), {"badge": "normalium"}),
        ("hau_route_3", "Hau (Route 3)", "rival", "route_3", "r3", ("party", "Alola Route 3", (SM,), ("Hau",)), {}),
        ("hala", "Hala", "gym_leader", "iki_town", "2", ("party", "Iki Town", (SM, "Grand trial"), ("Hala",)),
         {"badge": "fightinium", "after": "seaward_cave", "notes": "Grand trial."}),
        ("dexio_sina", "Dexio or Sina", "rival", "heahea_city", "dsa", ("party", "Heahea City", (SM, "First visit"), ("Dexio", "Sina")),
         {"names": {"sun": "Dexio", "moon": "Sina"}, "optional": True}),
        ("hau_paniola", "Hau (Paniola Town)", "rival", "paniola_town", "r4", ("party", "Paniola Town", (SM,), ("Hau",)), {}),
        ("gladion_route_5", "Gladion (Route 5)", "rival", "route_5", "g1", ("party", "Alola Route 5", (SM,), ("Gladion",)), {}),
        ("lana_trial", "Lana's trial", "gym_leader", "brooklet_hill", "3",
         ("totem", "Brooklet Hill", {"*": ("Wishiwashi", 20, SM)}), {"badge": "waterium"}),
        ("kiawe_trial", "Kiawe's trial", "gym_leader", "wela_volcano_park", "4",
         ("totem", "Wela Volcano Park", {"*": ("Salazzle", 22, None)}), {"badge": "firium"}),
        ("mallow_trial", "Mallow's trial", "gym_leader", "lush_jungle", "6",
         ("totem", "Lush Jungle", {"*": ("Lurantis", 24, SM)}), {"badge": "grassium"}),
        ("hau_diglett_tunnel", "Hau (Diglett's Tunnel)", "rival", "diglett_tunnel", None, ("party", "Diglett's Tunnel", (SM,), ("Hau",)), {}),
        ("plumeria_akala", "Plumeria (Akala Outskirts)", "evil_team", "akala_outskirts", "p1",
         ("party", "Akala Outskirts", (SM,), ("Plumeria",)), {}),
        ("olivia", "Olivia", "gym_leader", "ruins_of_life", "7", ("party", "Ruins of Life", (SM,), ("Olivia",)),
         {"badge": "rockium", "notes": "Grand trial."}),
        ("hau_malie", "Hau (Malie City)", "rival", "malie_city", "r5", ("party", "Malie City", (SM, "Malie City proper"), ("Hau",)), {}),
        ("molayne", "Molayne", "mini_boss", "mount_hokulani", "mol", ("party", "Mount Hokulani", (SM,), ("Molayne",)), {}),
        ("sophocles_trial", "Sophocles' trial", "gym_leader", "hokulani_observatory", "8",
         ("totem", "Hokulani Observatory", {"*": ("Vikavolt", 29, SM)}), {"badge": "electrium"}),
        ("guzma_malie_garden", "Guzma (Malie Garden)", "evil_team", "malie_garden", "gz1", ("party", "Malie Garden", (SM,), ("Guzma",)), {}),
        ("acerola_trial", "Acerola's trial", "gym_leader", "thrifty_megamart", "9",
         ("totem", "Thrifty Megamart (Abandoned Site)", {"*": ("Mimikyu", 33, SM)}), {"badge": "ghostium"}),
        ("plumeria_route_15", "Plumeria (Route 15)", "evil_team", "route_15", "p2", ("party", "Alola Route 15", (SM,), ("Plumeria",)),
         {"after": "route_14"}),
        ("guzma_shady_house", "Guzma (Shady House)", "evil_team", "po_town", "gz2", ("party", "Shady House", (SM,), ("Guzma",)), {}),
        ("gladion_aether_house", "Gladion (Aether House)", "rival", "aether_house", "g3", ("party", "Aether House", (SM,), ("Gladion",)),
         {"after": "route_17"}),
        ("nanu", "Nanu", "gym_leader", "malie_city", "10", ("party", "Malie City", (SM, "Malie City proper"), ("Nanu",)),
         {"badge": "darkinium", "after": "route_17", "notes": "Grand trial, at the police station in Po Town's shadow: Nanu waits in Malie City."}),
        ("faba", "Faba", "evil_team", "aether_paradise", "f1", ("party", "Aether Paradise", (SM, "1F: Entrance"), ("Faba",)), {"size": 1}),
        ("guzma_aether", "Guzma (Aether Paradise)", "evil_team", "aether_paradise", "gz3", ("party", "Aether Paradise", (SM, "Exterior"), ("Guzma",)), {}),
        ("lusamine", "Lusamine", "evil_team", "aether_paradise", "l1",
         ("party", "Aether Paradise", (SM, "Lusamine's Mansion: Trophy Room"), ("Lusamine",)), {}),
        ("hapu", "Hapu", "gym_leader", "vast_poni_canyon", "11", ("party", "Vast Poni Canyon", (SM, "Grand trial"), ("Hapu",)),
         {"badge": "groundium", "notes": "Grand trial."}),
        ("kommo_o_trial", "Vast Poni Canyon trial", "gym_leader", "vast_poni_canyon", "12",
         ("totem", "Vast Poni Canyon", {"*": ("Kommo-o", 45, None)}), {"badge": "dragonium"}),
        ("lusamine_ultra_space", "Lusamine (Ultra Space)", "evil_team", "ultra_deep_sea", "l2", ("party", "Ultra Deep Sea", (SM,), ("Lusamine",)), {}),
        ("gladion_lanakila", "Gladion (Mount Lanakila)", "rival", "mount_lanakila", "g4", ("party", "Mount Lanakila", (SM, "Base"), ("Gladion",)), {}),
        ("hau_lanakila", "Hau (Mount Lanakila)", "rival", "mount_lanakila", "r6", ("party", "Mount Lanakila", (SM, "Peak"), ("Hau",)), {}),
        ("hala_e4", "Hala (Elite Four)", "elite_four", "pokemon_league", "e1",
         ("party", "Pokémon League (Alola)", ("Hala's/Molayne's chamber", SM, "Initial battle"), ("Hala",)), {}),
        ("olivia_e4", "Olivia (Elite Four)", "elite_four", "pokemon_league", "e2",
         ("party", "Pokémon League (Alola)", ("Olivia's chamber", SM, "Initial battle"), ("Olivia",)), {}),
        ("acerola_e4", "Acerola (Elite Four)", "elite_four", "pokemon_league", "e3",
         ("party", "Pokémon League (Alola)", ("Acerola's chamber", SM, "Initial battle"), ("Acerola",)), {}),
        ("kahili", "Kahili", "elite_four", "pokemon_league", "e4",
         ("party", "Pokémon League (Alola)", ("Kahili's chamber", SM, "Initial battle"), ("Kahili",)), {}),
        ("kukui", "Kukui", "champion", "pokemon_league", "c",
         ("party", "Pokémon League (Alola)", ("Champion's chamber", "Initial battle", SM), ("Kukui",)),
         {"notes": "Alola has no Champion yet: Professor Kukui challenges you for the title, his starter strong against yours."}),
    ],
    "ultra_sun_ultra_moon": [
        ("hau_route_1", "Hau (Route 1)", "rival", "route_1", "r1", ("party", "Alola Route 1", (USUM, "Route 1 proper"), ("Hau",)), {}),
        ("hau_festival", "Hau (Iki Town festival)", "rival", "iki_town", "r2", ("party", "Iki Town", (USUM, "Festival battle"), ("Hau",)), {}),
        ("ilima", "Ilima", "mini_boss", "hauoli_city", "1", ("party", "Hau'oli City", (USUM, "Shopping District"), ("Ilima",)), {}),
        ("ilima_trial", "Ilima's trial", "gym_leader", "verdant_cavern", "1a",
         ("totem", "Verdant Cavern", {"ultra_sun": ("Gumshoos", 12, "Ultra Sun"), "ultra_moon": ("Raticate", 12, "Ultra Moon")}),
         {"badge": "normalium"}),
        ("ultra_recon_seaward", "Dulse or Soliera (Seaward Cave)", "rival", "seaward_cave", "ultra1a",
         ("party", "Seaward Cave", (), ("Dulse", "Soliera")), {"names": {"ultra_sun": "Dulse (Seaward Cave)", "ultra_moon": "Soliera (Seaward Cave)"}}),
        ("hau_route_3", "Hau (Route 3)", "rival", "route_3", "r3", ("party", "Alola Route 3", (USUM,), ("Hau",)), {"after": "kalae_bay"}),
        ("hala", "Hala", "gym_leader", "iki_town", "2", ("party", "Iki Town", (USUM, "Grand trial"), ("Hala",)),
         {"badge": "fightinium", "after": "kalae_bay", "notes": "Grand trial."}),
        ("dexio_sina", "Dexio or Sina", "rival", "heahea_city", "dsa", ("party", "Heahea City", (USUM, "First visit"), ("Dexio", "Sina")),
         {"names": {"ultra_sun": "Dexio", "ultra_moon": "Sina"}, "optional": True}),
        ("hau_paniola", "Hau (Paniola Town)", "rival", "paniola_town", "r4", ("party", "Paniola Town", (USUM,), ("Hau",)), {}),
        ("gladion_route_5", "Gladion (Route 5)", "rival", "route_5", "g1", ("party", "Alola Route 5", (USUM,), ("Gladion",)), {}),
        ("lana_trial", "Lana's trial", "gym_leader", "brooklet_hill", "3",
         ("totem", "Brooklet Hill", {"*": ("Araquanid", 20, USUM)}), {"badge": "waterium"}),
        ("ultra_recon_paniola", "Dulse or Soliera (Paniola Ranch)", "rival", "paniola_ranch", "ultra2a",
         ("party", "Paniola Ranch", (USUM,), ("Dulse", "Soliera")),
         {"names": {"ultra_sun": "Dulse (Paniola Ranch)", "ultra_moon": "Soliera (Paniola Ranch)"}, "after": "brooklet_hill"}),
        ("kiawe_trial", "Kiawe's trial", "gym_leader", "wela_volcano_park", "4",
         ("totem", "Wela Volcano Park", {"*": ("Marowak", 22, None)}), {"badge": "firium"}),
        ("mallow_trial", "Mallow's trial", "gym_leader", "lush_jungle", "5",
         ("totem", "Lush Jungle", {"*": ("Lurantis", 24, USUM)}), {"badge": "grassium"}),
        ("hau_diglett_tunnel", "Hau (Diglett's Tunnel)", "rival", "diglett_tunnel", None, ("party", "Diglett's Tunnel", (USUM,), ("Hau",)), {}),
        ("plumeria_akala", "Plumeria (Akala Outskirts)", "evil_team", "akala_outskirts", "p1",
         ("party", "Akala Outskirts", (USUM,), ("Plumeria",)), {}),
        ("olivia", "Olivia", "gym_leader", "ruins_of_life", "6", ("party", "Ruins of Life", (USUM,), ("Olivia",)),
         {"badge": "rockium", "notes": "Grand trial."}),
        ("hau_malie", "Hau (Malie City)", "rival", "malie_city", "r5", ("party", "Malie City", (USUM, "Malie City proper"), ("Hau",)), {}),
        ("ryuki", "Ryuki", "mini_boss", "malie_city", "ryuki", ("party", "Kantonian Gym", ("Pre–Hall of Fame",), ("Ryuki",)),
         {"optional": True, "notes": "At the Kantonian Gym in Malie City."}),
        ("sophocles_trial", "Sophocles' trial", "gym_leader", "hokulani_observatory", "7",
         ("totem", "Hokulani Observatory", {"*": ("Togedemaru", 33, USUM)}), {"badge": "electrium"}),
        ("guzma_malie_garden", "Guzma (Malie Garden)", "evil_team", "malie_garden", "gz1", ("party", "Malie Garden", (USUM,), ("Guzma",)), {}),
        ("acerola_trial", "Acerola's trial", "gym_leader", "thrifty_megamart", "8",
         ("totem", "Thrifty Megamart (Abandoned Site)", {"*": ("Mimikyu", 35, USUM)}), {"badge": "ghostium"}),
        ("plumeria_route_15", "Plumeria (Route 15)", "evil_team", "route_15", "p2", ("party", "Alola Route 15", (USUM,), ("Plumeria",)),
         {"after": "route_14"}),
        ("guzma_shady_house", "Guzma (Shady House)", "evil_team", "po_town", "gz2", ("party", "Shady House", (USUM,), ("Guzma",)), {}),
        ("gladion_aether_house", "Gladion (Aether House)", "rival", "aether_house", "g2", ("party", "Aether House", (USUM,), ("Gladion",)),
         {"after": "route_17"}),
        ("nanu", "Nanu", "gym_leader", "malie_city", "9", ("party", "Malie City", (USUM, "Malie City proper"), ("Nanu",)),
         {"badge": "darkinium", "after": "route_17", "notes": "Grand trial."}),
        ("faba", "Faba", "evil_team", "aether_paradise", "f1", ("party", "Aether Paradise", (USUM, "1F: Entrance"), ("Faba",)), {"size": 1}),
        ("guzma_aether", "Guzma (Aether Paradise)", "evil_team", "aether_paradise", "gz3", ("party", "Aether Paradise", (USUM, "Exterior"), ("Guzma",)), {}),
        ("ultra_recon_aether", "Dulse or Soliera (Aether Paradise)", "rival", "aether_paradise", "ultra3a",
         ("party", "Aether Paradise", (USUM, "Lusamine's Mansion: Entrance Room"), ("Dulse", "Soliera")),
         {"names": {"ultra_sun": "Dulse (Aether Paradise)", "ultra_moon": "Soliera (Aether Paradise)"}}),
        ("lusamine", "Lusamine", "evil_team", "aether_paradise", "l",
         ("party", "Aether Paradise", (USUM, "Lusamine's Mansion: Trophy Room"), ("Lusamine",)), {}),
        ("ultra_recon_canyon", "Dulse or Soliera (Vast Poni Canyon)", "rival", "vast_poni_canyon", "ultra4a",
         ("party", "Vast Poni Canyon", (USUM,), ("Dulse", "Soliera")),
         {"names": {"ultra_sun": "Dulse (Vast Poni Canyon)", "ultra_moon": "Soliera (Vast Poni Canyon)"}}),
        ("kommo_o_trial", "Vast Poni Canyon trial", "gym_leader", "vast_poni_canyon", "11",
         ("totem", "Vast Poni Canyon", {"*": ("Kommo-o", 49, None)}), {"badge": "dragonium"}),
        ("ultra_necrozma", "Ultra Necrozma", "mini_boss", "ultra_megalopolis", "10a", ("card", "Megalo Tower", "Necrozma", 60),
         {"notes": "At the top of Megalo Tower. It can't be caught; a loss sends you back to the Pokémon Center."}),
        ("mina_captain", "Mina", "mini_boss", "seafolk_village", "12_1", ("party", "Seafolk Village", ("Mina's Houseboat", "Trial"), ("Mina",)),
         {"after": "ultra_megalopolis", "notes": "Mina's trial, after Necrozma: battle her, then the other captains around Alola for their petals, before her Totem."}),
        ("ilima_captain", "Ilima (Mina's trial)", "mini_boss", "hauoli_cemetery", "12_2", ("party", "Hau'oli Cemetery", (USUM,), ("Ilima",)),
         {"after": "ultra_megalopolis"}),
        ("mallow_lana_captain", "Mallow or Lana (Mina's trial)", "mini_boss", "lush_jungle", "12_3a",
         ("party", "Lush Jungle", (), ("Mallow", "Lana")),
         {"names": {"ultra_sun": "Mallow (Mina's trial)", "ultra_moon": "Lana (Mina's trial)"}, "after": "ultra_megalopolis", "first_per_game": True}),
        ("kiawe_captain", "Kiawe (Mina's trial)", "mini_boss", "wela_volcano_park", "12_4", ("party", "Wela Volcano Park", (USUM, "Totem's Den"), ("Kiawe",)),
         {"after": "ultra_megalopolis"}),
        ("sophocles_captain", "Sophocles (Mina's trial)", "mini_boss", "hokulani_observatory", "12_5",
         ("party", "Hokulani Observatory", (), ("Sophocles",)), {"after": "ultra_megalopolis", "games": ("ultra_sun",)}),
        ("nanu_captain", "Nanu (Mina's trial)", "mini_boss", "aether_house", "12_6", ("party", "Aether House", (USUM,), ("Nanu",)),
         {"after": "ultra_megalopolis", "games": ("ultra_moon",)}),
        ("mina_trial", "Mina's trial", "gym_leader", "seafolk_village", "12",
         ("totem", "Seafolk Village", {"*": ("Ribombee", 55, None)}), {"badge": "fairium", "after": "ultra_megalopolis"}),
        ("hapu", "Hapu", "gym_leader", "exeggutor_island", "13", ("party", "Exeggutor Island", (USUM,), ("Hapu",)),
         {"badge": "groundium", "notes": "Grand trial."}),
        ("gladion_lanakila", "Gladion (Mount Lanakila)", "rival", "mount_lanakila", "g3", ("party", "Mount Lanakila", (USUM, "Base"), ("Gladion",)), {}),
        ("molayne_e4", "Molayne", "elite_four", "pokemon_league", "e1",
         ("party", "Pokémon League (Alola)", ("Hala's/Molayne's chamber", USUM, "Initial battle"), ("Molayne",)), {}),
        ("olivia_e4", "Olivia (Elite Four)", "elite_four", "pokemon_league", "e2",
         ("party", "Pokémon League (Alola)", ("Olivia's chamber", USUM, "Initial battle"), ("Olivia",)), {}),
        ("acerola_e4", "Acerola (Elite Four)", "elite_four", "pokemon_league", "e3",
         ("party", "Pokémon League (Alola)", ("Acerola's chamber", USUM, "Initial battle"), ("Acerola",)), {}),
        ("kahili", "Kahili", "elite_four", "pokemon_league", "e4",
         ("party", "Pokémon League (Alola)", ("Kahili's chamber", USUM, "Initial battle"), ("Kahili",)), {}),
        ("hau_champion", "Hau (Champion)", "champion", "pokemon_league", "c",
         ("party", "Pokémon League (Alola)", ("Champion's chamber", "Initial battle", USUM), ("Hau",)),
         {"notes": "Alola has no Champion yet: Hau challenges you for the title, his starter the one yours is strong against."}),
    ],
}
CLASS_NAME = {"gym_leader": "Totem Pokémon", "elite_four": "Elite Four", "champion": "Champion", "rival": "Pokémon Trainer",
              "mini_boss": "Captain", "evil_team": "Team Skull"}

# ------------------------------------------------------------------ specials
# Bulbapedia's "special" catch rows (gifts, trades, fossils, the Ditto) and the statics no catch row
# lists, keyed by (version group, species id). (id, name, type, gates, options). Gates are added to
# the place's. Each is checked against PKHeX's encounter tables (species and level).
SPECIALS = {
    ("*", "rowlet"): ("starter", "Starter", "starter", [], {"choice_group": "starter",
                                                           "notes": "From Professor Kukui (Iki Town in Sun and Moon, Route 1 in Ultra Sun and Ultra Moon)."}),
    ("*", "machop"): ("trade_machop", "Trade for Machop", "trade", [], {}),
    ("*", "hawlucha"): ("trade_hawlucha", "Trade for Hawlucha", "trade", [], {}),
    ("*", "bounsweet"): ("trade_bounsweet", "Trade for Bounsweet", "trade", [], {}),
    ("*", "noibat"): ("trade_noibat", "Trade for Noibat", "trade", [], {}),
    ("*", "poliwhirl"): ("trade_poliwhirl", "Trade for Poliwhirl", "trade", [], {}),
    ("*", "barboach"): ("trade_barboach", "Trade for Barboach", "trade", [], {}),
    ("*", "happiny"): ("trade_happiny", "Trade for Happiny", "trade", [], {}),
    ("*", "arbok"): ("trade_arbok", "Trade for Arbok", "trade", [], {}),
    ("*", "graveler_alola"): ("trade_graveler", "Trade for Graveler", "trade", [], {"notes": "Evolves into Golem as soon as it is traded."}),
    ("*", "phantump"): ("trade_phantump", "Trade for Phantump", "trade", [], {"notes": "Evolves into Trevenant as soon as it is traded."}),
    ("*", "steenee"): ("trade_steenee", "Trade for Steenee", "trade", [], {}),
    ("*", "shellos"): ("trade_shellos", "Trade for Shellos", "trade", [], {}),
    ("*", "talonflame"): ("trade_talonflame", "Trade for Talonflame", "trade", [], {}),
    ("*", "tauros"): ("trade_tauros", "Trade for Tauros", "trade", [], {}),
    ("*", "cranidos"): ("fossil", "Fossil", "fossil", ["badge:grassium"], {"choice_group": "fossil",
                                                                          "notes": "Fossils bought at the Route 8 Fossil Restoration Center, restored there. The range depends on the version."}),
    ("*", "porygon"): ("porygon", "Porygon", "gift", ["flag:champion"], {"notes": "From a scientist at the Aether House after the Hall of Fame (after Episode RR in Ultra Sun and Ultra Moon)."}),
    ("*", "type_null"): ("type_null", "Type: Null", "gift", ["flag:champion"], {"notes": "From Gladion after the Hall of Fame."}),
    ("*", "aerodactyl"): ("aerodactyl", "Aerodactyl", "gift", [], {"notes": "From a man in Seafolk Village."}),
    ("*", "cosmog"): ("cosmog", "Cosmog", "gift", [], {"legendary": True, "notes": "From Lillie after the Hall of Fame."}),
    ("*", "zygarde"): ("zygarde", "Zygarde", "gift", [], {"legendary": True,
                                                           "notes": "Assembled at the Route 16 Aether Base from Zygarde Cores and Cells found across Alola (10% or 50% Forme)."}),
    ("*", "ditto"): ("ditto", "Ditto", "static", [], {"notes": "The Ditto Five: one on Route 9 and four in Konikoni City, each with a fixed nature."}),
    ("*", "bewear"): ("bewear", "Bewear", "static", [], {"notes": "Once, in Hau'oli City's Shopping District, as part of a side quest."}),
    ("*", "hypno"): ("hypno", "Hypno", "static", [], {"notes": "One of three in Hau'oli City's Shopping District, as part of a side quest."}),
    ("*", "pikachu"): ("pikachu", "Pikachu", "gift", ["flag:champion"], {"notes": "From a woman in Heahea City who wears a Pikachu cap."}),
    ("ultra_sun_ultra_moon", "poipole"): ("poipole", "Poipole", "gift", ["boss:ultra_necrozma"],
                                          {"notes": "From the Ultra Recon Squad at Megalo Tower, after Ultra Necrozma."}),
    ("*", "gumshoos"): ("totem_sticker", "Totem-sized Pokémon", "gift", ["flag:champion"],
                        {"choice_group": "totem_sticker", "notes": "At the Hano Grand Resort by Hano Beach, for Totem Stickers found across Alola."}),
}
# Advice for choosing rules, shown beside the ruleset (game.json rule_hints).
RULE_HINTS = [
    "The Exp. Share is a key item that gives the whole party experience. It can be switched off in the Bag; many Nuzlocke runs keep it off, "
    "or count it as part of the challenge.",
    "SOS calls and the Island Scan are off unless the rules turn them on (Encounters): most runs count only a place's first wild Pokémon, "
    "not the allies it calls.",
    "Z-Moves need the Z-Ring and a Z-Crystal; they are not battle items, so a no-items rule normally allows them.",
    "Totem Pokémon get a stat boost and call allies, so a trial is often a two-on-one battle.",
]
# Gift rows left out: only an event could unlock them.
EVENT_ONLY = {"magearna": "Needs a QR code from an event."}
# Fossils, Zygarde forms and the Totem Sticker rewards fold into one record per choice.
SPECIAL_ALIASES = {"litten": "rowlet", "popplio": "rowlet",
                   "omanyte": "cranidos", "kabuto": "cranidos", "lileep": "cranidos", "anorith": "cranidos", "shieldon": "cranidos",
                   "tirtouga": "cranidos", "archen": "cranidos", "tyrunt": "cranidos", "amaura": "cranidos",
                   "raticate_alola": "gumshoos", "marowak_alola": "gumshoos", "araquanid": "gumshoos", "lurantis": "gumshoos",
                   "salazzle": "gumshoos", "vikavolt": "gumshoos", "togedemaru": "gumshoos", "mimikyu": "gumshoos", "ribombee": "gumshoos",
                   "kommo_o": "gumshoos"}
# Statics with no catch row (Bulbapedia's "Special encounters" sections): (games, id, name, type, species, level, place, gates, options).
EXTRA_SPECIALS = [
    (("sun", "moon", "ultra_sun", "ultra_moon"), "tapu_koko", "Tapu Koko", "static", "tapu_koko", 60, "ruins_of_conflict", ["flag:champion"],
     {"legendary": True, "notes": "Post-game, at the Ruins of Conflict."}),
    (("sun", "moon", "ultra_sun", "ultra_moon"), "tapu_lele", "Tapu Lele", "static", "tapu_lele", 60, "ruins_of_life", ["flag:champion"],
     {"legendary": True, "notes": "Post-game, at the Ruins of Life."}),
    (("sun", "moon", "ultra_sun", "ultra_moon"), "tapu_bulu", "Tapu Bulu", "static", "tapu_bulu", 60, "ruins_of_abundance", ["flag:champion"],
     {"legendary": True, "notes": "Post-game, at the Ruins of Abundance."}),
    (("sun", "moon", "ultra_sun", "ultra_moon"), "tapu_fini", "Tapu Fini", "static", "tapu_fini", 60, "ruins_of_hope", ["flag:champion"],
     {"legendary": True, "notes": "Post-game, at the Ruins of Hope."}),
    (("sun",), "solgaleo", "Solgaleo", "static", "solgaleo", 55, "altar_of_the_sunne", [],
     {"legendary": True, "notes": "At the Altar of the Sunne, before the Elite Four: Cosmog's evolution."}),
    (("moon",), "lunala", "Lunala", "static", "lunala", 55, "altar_of_the_moone", [],
     {"legendary": True, "notes": "At the Altar of the Moone, before the Elite Four: Cosmog's evolution."}),
    (("ultra_sun",), "solgaleo", "Solgaleo", "static", "solgaleo", 60, "iki_town", ["boss:ilima_captain"],
     {"legendary": True, "notes": "Nebby, back from Necrozma: on the Mahalo Trail's plank bridge above Iki Town, once Ilima is beaten at Hau'oli Cemetery during Mina's trial."}),
    (("ultra_moon",), "lunala", "Lunala", "static", "lunala", 60, "iki_town", ["boss:ilima_captain"],
     {"legendary": True, "notes": "Nebby, back from Necrozma: on the Mahalo Trail's plank bridge above Iki Town, once Ilima is beaten at Hau'oli Cemetery during Mina's trial."}),
    (("sun", "moon"), "necrozma", "Necrozma", "static", "necrozma", 75, "ten_carat_hill", ["flag:champion"],
     {"legendary": True, "notes": "Post-game, in Ten Carat Hill's Farthest Hollow."}),
    (("ultra_sun", "ultra_moon"), "necrozma", "Necrozma", "static", "necrozma", 65, "mount_lanakila", ["flag:champion"],
     {"legendary": True, "notes": "Post-game, at the summit: catchable after the Hall of Fame."}),
    (("sun", "moon", "ultra_sun", "ultra_moon"), "eevee_egg", "Eevee egg", "egg", "eevee", 1, "paniola_ranch", [],
     {"notes": "From the Pokémon Nursery's helpers at Paniola Ranch."}),
    (("sun",), "ultra_beasts", "Ultra Beasts", "static", None, 55, "aether_paradise", ["flag:champion"],
     {"species_options": ["nihilego", "buzzwole", "xurkitree", "kartana", "guzzlord"], "legendary": True,
      "notes": "Post-game, after Looker's missions: Nihilego, Buzzwole, Xurkitree, Kartana and Guzzlord, one at a time around Alola."}),
    (("moon",), "ultra_beasts", "Ultra Beasts", "static", None, 55, "aether_paradise", ["flag:champion"],
     {"species_options": ["nihilego", "pheromosa", "xurkitree", "celesteela", "guzzlord"], "legendary": True,
      "notes": "Post-game, after Looker's missions: Nihilego, Pheromosa, Xurkitree, Celesteela and Guzzlord, one at a time around Alola."}),
    # PKHeX's statics in the Ultra Beasts' own worlds (locations 190-220), reached by Ultra Warp Ride.
    (("ultra_sun",), "ultra_beasts", "Ultra Beasts", "static", None, 60, "ultra_space_wilds", ["flag:champion"],
     {"species_options": ["nihilego", "buzzwole", "xurkitree", "kartana", "guzzlord"], "legendary": True,
      "notes": "Post-game: one each in its own world beyond an Ultra Wormhole (Ultra Warp Ride)."}),
    (("ultra_moon",), "ultra_beasts", "Ultra Beasts", "static", None, 60, "ultra_space_wilds", ["flag:champion"],
     {"species_options": ["nihilego", "pheromosa", "xurkitree", "celesteela", "guzzlord"], "legendary": True,
      "notes": "Post-game: one each in its own world beyond an Ultra Wormhole (Ultra Warp Ride)."}),
    # PKHeX's Ultra Space Wilds statics (location 222), the legendaries only.
    (("ultra_sun",), "ultra_space_legends", "Ultra Wormhole legendaries", "static", None, 60, "ultra_space_wilds", ["flag:champion"],
     {"species_options": ["articuno", "zapdos", "moltres", "mewtwo", "raikou", "suicune", "ho_oh", "regirock", "regice", "registeel",
                          "latios", "groudon", "rayquaza", "uxie", "mesprit", "azelf", "dialga", "heatran", "giratina", "cresselia",
                          "cobalion", "terrakion", "virizion", "tornadus", "reshiram", "landorus", "kyurem", "xerneas"],
      "legendary": True, "notes": "Post-game: through Ultra Wormholes by Solgaleo's Ultra Warp Ride. Which one appears depends on the wormhole."}),
    (("ultra_moon",), "ultra_space_legends", "Ultra Wormhole legendaries", "static", None, 60, "ultra_space_wilds", ["flag:champion"],
     {"species_options": ["articuno", "zapdos", "moltres", "mewtwo", "entei", "suicune", "lugia", "regirock", "regice", "registeel",
                          "latias", "kyogre", "rayquaza", "uxie", "mesprit", "azelf", "palkia", "giratina", "regigigas", "cresselia",
                          "cobalion", "terrakion", "virizion", "thundurus", "zekrom", "landorus", "kyurem", "yveltal"],
      "legendary": True, "notes": "Post-game: through Ultra Wormholes by Lunala's Ultra Warp Ride. Which one appears depends on the wormhole."}),
    (("ultra_sun",), "blacephalon", "Blacephalon", "static", "blacephalon", 60, "poni_grove", [],
     {"legendary": True, "notes": "Post-game, after the Ultra Beasts' quest: in Poni Grove."}),
    (("ultra_moon",), "stakataka", "Stakataka", "static", "stakataka", 60, "poni_grove", [],
     {"legendary": True, "notes": "Post-game, after the Ultra Beasts' quest: in Poni Grove."}),
]

# ------------------------------------------------------------------ items
# Key items given by a person, beside the TMs and Z-Crystals read from each place's item list:
# (item, place, gates, hint).
KEY_GIFTS = [
    ("fishing_rod", "brooklet_hill", ["badge:waterium"], "From Lana after her trial."),
]
# Bulbapedia item names that are key items worth placing (the TMs are placed too).
KEY_ITEM_NAMES = {"Fishing Rod", "Z-Ring", "Zygarde Cube", "Sun Flute", "Moon Flute", "Sparkling Stone", "Ride Pager"}
KEY_ITEM_UNLOCKS = {
    "fishing_rod": "Fishing, and the bubbling fishing spots",
    "z_ring": "Z-Moves, with a Z-Crystal held",
    "ride_pager": "Poké Ride, which opens the places a Ride Pokémon reaches (surfing, smashing rocks, crossing rough ground)",
    "zygarde_cube": "Zygarde's forms, from the Zygarde Cores and Cells",
}

GAME_NOTES = {
    "sun_moon": (
        "Day and night follow the 3DS clock (Moon runs twelve hours behind). Where a table differs by time it is given twice, Day and Night. "
        "SOS battles: a wild Pokémon may call an ally; each area's SOS table weights every caller's allies by how often the caller appears, "
        "and only counts when the run's rules allow it. Island Scan Pokémon (one per island per weekday, 100 QR points) are their own opt-in table. "
        "Trials and grand trials stand in for gyms: each Totem battle or kahuna battle gives a Z-Crystal, used here as its badge. "
        "Z-Moves are not separate moves: a Z-Crystal turns one of a Pokémon's moves into a Z-Move once per battle. "
        "Trainers: the bosses only."),
    "ultra_sun_ultra_moon": (
        "Day and night follow the 3DS clock (Ultra Moon runs twelve hours behind). Where a table differs by time it is given twice, Day and Night. "
        "SOS battles: a wild Pokémon may call an ally; each area's SOS table weights every caller's allies by how often the caller appears, "
        "and only counts when the run's rules allow it. Island Scan Pokémon (one per island per weekday, 100 QR points) are their own opt-in table. "
        "Trials and grand trials stand in for gyms: each Totem battle or kahuna battle gives a Z-Crystal, used here as its badge. "
        "Z-Moves are not separate moves: a Z-Crystal turns one of a Pokémon's moves into a Z-Move once per battle. "
        "Trainers: the bosses only. Ultra Space Wilds' wild Pokémon, Episode RR and the Battle Agency are not modelled."),
}


def bulbapedia_pages():
    """Every Bulbapedia page the build reads, in a stable order."""
    pages = [p[2] for p in PLACES.values() if p[2]]
    for vg in BOSSES.values():
        for b in vg:
            pages.append(b[5][1])
    return sorted(set(pages + EXTRA_PAGES))
