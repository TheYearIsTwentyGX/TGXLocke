"""Scarlet and Violet: the facts no source states in a usable form, written down by hand.

Places in the recommended order with their gates, which battles are bosses and what each needs
first, the specials' gates and notes, the key items, and the game notes and rule hints. Every
number (levels, rates, teams, stats) still comes from the pinned sources (tgxdata/gen9.py); the
build checks each name here against them and fails on one it cannot find. Facts are from
Bulbapedia (the pages pinned in gen9_bulbapedia.lock.json) unless a comment says otherwise.

Paldea is open: the three stories (8 Gyms, 5 Titans, 5 Team Star bases) can be played in any
order, so game.json says ``free_order`` and a run may reorder the line. The order here is only the
recommended one, by level (nuzlocke.app's ``routes/sc.txt``, with the Elite Four before Area Zero
as the game requires). Gates are the only constraints on a run's own order: the Elite Four need
all eight badges, Arven's last battle all five Titans, Clavell all five Team Star bosses, and
Area Zero all three stories.
"""

GAMES = {
    "scarlet": {"vg": "scarlet_violet", "name": "Pokémon Scarlet", "counterpart": "violet", "tag": "S", "slot": 0},
    "violet": {"vg": "scarlet_violet", "name": "Pokémon Violet", "counterpart": "scarlet", "tag": "V", "slot": 1},
}
# Bulbapedia's {{Party|game=…}} tags → the games they mean.
PARTY_GAMES = {"SV": {"scarlet", "violet"}, "Sc": {"scarlet"}, "S": {"scarlet"}, "V": {"violet"}, "Vi": {"violet"}}
STARTERS = ["sprigatito", "fuecoco", "quaxly"]
# nuzlocke.app's league file names a rival's team by the player's starter's type.
NZ_STARTER = {"grass": "sprigatito", "fire": "fuecoco", "water": "quaxly"}
PLAYERS = [{"id": "florian", "name": "Florian", "gender": "male"}, {"id": "juliana", "name": "Juliana", "gender": "female"}]
EVIL_TEAM = "Team Star"

# ------------------------------------------------------------------ species forms
# Forms kept as their own species: those that differ outside battle in type, stats or ability and
# that the game's wild tables, gifts or trainers use. Cosmetic and battle-only forms (Vivillon's
# patterns, Tatsugiri, Maushold, Dudunsparce, Squawkabilly's colours, Palafin's Hero Form, Eiscue,
# Gimmighoul's Roaming Form, Koraidon's and Miraidon's ride forms) fold into the base species, and
# so do the legendaries' formes and the DLC forms (Ursaluna's Bloodmoon, Ogerpon's masks,
# Terapagos), which the base game doesn't have.
# id → (base species, PKHeX form index, PokeAPI pokemon name, name)
_ALOLA = ["raichu", "sandshrew", "sandslash", "vulpix", "ninetales", "diglett", "dugtrio", "meowth", "persian", "geodude", "graveler",
          "golem", "grimer", "muk", "exeggutor"]
_GALAR = ["meowth", "slowpoke", "slowbro", "slowking", "weezing", "articuno", "zapdos", "moltres"]
_HISUI = ["growlithe", "arcanine", "voltorb", "electrode", "typhlosion", "qwilfish", "sneasel", "samurott", "lilligant", "zorua",
          "zoroark", "braviary", "sliggoo", "goodra", "avalugg", "decidueye"]
FORMS = {}
for _s in _ALOLA:
    FORMS[f"{_s}_alola"] = (_s, 1, f"{_s}-alola", None)
for _s in _GALAR:
    FORMS[f"{_s}_galar"] = (_s, 2 if _s in ("meowth", "slowbro") else 1, f"{_s}-galar", None)
for _s in _HISUI:
    FORMS[f"{_s}_hisui"] = (_s, 1, f"{_s}-hisui", None)
FORMS.update({
    "tauros_paldea_combat": ("tauros", 1, "tauros-paldea-combat-breed", "Tauros (Paldean, Combat Breed)"),
    "tauros_paldea_blaze": ("tauros", 2, "tauros-paldea-blaze-breed", "Tauros (Paldean, Blaze Breed)"),
    "tauros_paldea_aqua": ("tauros", 3, "tauros-paldea-aqua-breed", "Tauros (Paldean, Aqua Breed)"),
    "wooper_paldea": ("wooper", 1, "wooper-paldea", "Wooper (Paldean)"),
    "basculin_white_striped": ("basculin", 2, "basculin-white-striped", "Basculin (White-Striped)"),
    "oricorio_pom_pom": ("oricorio", 1, "oricorio-pom-pom", "Oricorio (Pom-Pom)"),
    "oricorio_pau": ("oricorio", 2, "oricorio-pau", "Oricorio (Pa'u)"),
    "oricorio_sensu": ("oricorio", 3, "oricorio-sensu", "Oricorio (Sensu)"),
    "lycanroc_midnight": ("lycanroc", 1, "lycanroc-midnight", "Lycanroc (Midnight)"),
    "lycanroc_dusk": ("lycanroc", 2, "lycanroc-dusk", "Lycanroc (Dusk)"),
    "toxtricity_low_key": ("toxtricity", 1, "toxtricity-low-key", "Toxtricity (Low Key)"),
    "meowstic_female": ("meowstic", 1, "meowstic-female", "Meowstic (Female)"),
    "indeedee_female": ("indeedee", 1, "indeedee-female", "Indeedee (Female)"),
    "oinkologne_female": ("oinkologne", 1, "oinkologne-female", "Oinkologne (Female)"),
    "basculegion_female": ("basculegion", 1, "basculegion-female", "Basculegion (Female)"),
})
POKEAPI_FORMS = {fid: f[2] for fid, f in FORMS.items()}
# Base species whose default form has its own name in these games.
BASE_FORM_NAMES = {"lycanroc": "Lycanroc (Midday)", "toxtricity": "Toxtricity (Amped)", "meowstic": "Meowstic (Male)",
                   "indeedee": "Indeedee (Male)", "oricorio": "Oricorio (Baile)", "basculin": "Basculin (Red-Striped)",
                   "oinkologne": "Oinkologne (Male)", "basculegion": "Basculegion (Male)", "tauros": "Tauros (Kantonian)"}
# Bulbapedia's form words → the form id's suffix.
FORM_WORDS = {"alolan form": "alola", "galarian form": "galar", "hisuian form": "hisui", "paldean form": "paldea",
              "combat breed": "paldea_combat", "blaze breed": "paldea_blaze", "aqua breed": "paldea_aqua",
              "white-striped form": "white_striped", "pom-pom style": "pom_pom", "pa'u style": "pau", "sensu style": "sensu",
              "midnight form": "midnight", "dusk form": "dusk", "low key form": "low_key", "female": "female"}

# ------------------------------------------------------------------ badges, field moves, gates
# (badge id, name, leader, boss id), in the recommended order.
BADGES = [("bug", "Bug Badge", "Katy", "katy"), ("grass", "Grass Badge", "Brassius", "brassius"),
          ("electric", "Electric Badge", "Iono", "iono"), ("water", "Water Badge", "Kofu", "kofu"),
          ("normal", "Normal Badge", "Larry", "larry"), ("ghost", "Ghost Badge", "Ryme", "ryme"),
          ("psychic", "Psychic Badge", "Tulip", "tulip"), ("ice", "Ice Badge", "Grusha", "grusha")]
ALL_BADGES = [f"badge:{b[0]}" for b in BADGES]
# No HMs in Paldea. Koraidon's (Miraidon's) abilities come back one by one as Arven feeds it the
# Herba Mystica each Titan guards (Bulbapedia, Titan Pokémon and Koraidon): Dash, Swim, High Jump,
# Glide and Climb. Only Swim gates places here: the Paldean Seas need it.
TITANS = ["titan_stony_cliff", "titan_open_sky", "titan_lurking_steel", "titan_quaking_earth", "titan_false_dragon"]
FIELD_MOVES = {
    "dash": (["boss:titan_stony_cliff"], "Dash: run faster on your ride. After the Stony Cliff Titan."),
    "swim": (["boss:titan_open_sky"], "Swim: ride across water. After the Open Sky Titan."),
    "high_jump": (["boss:titan_lurking_steel"], "High Jump: jump higher on your ride. After the Lurking Steel Titan."),
    "glide": (["boss:titan_quaking_earth"], "Glide: glide from heights. After the Quaking Earth Titan."),
    "climb": (["boss:titan_false_dragon"], "Climb: climb cliffs. After the False Dragon Titan."),
}
SWIM = "field_move:swim"
STAR_BOSSES = ["giacomo", "mela", "atticus", "ortega", "eri"]
# The Way Home opens once all three stories are done: Nemona's champion battle, Arven's at the
# lighthouse and Penny's (Bulbapedia, The Way Home).
WAY_HOME = ["boss:nemona_champion", "boss:arven_lighthouse", "boss:penny"]
# Tera Raid Battles by star rating: what opens each (Bulbapedia, Tera Raid Battle: Encounters).
# 1★ and 2★ from the beginning, 3★ after three badges, 4★ after six, 5★ after the ending credits
# (the Way Home), 6★ after the Academy Ace Tournament and ten 4★ or 5★ raids.
RAID_STARS = {1: [], 2: [], 3: ["badges:3"], 4: ["badges:6"], 5: ["boss:ai_professor"], 6: ["boss:ai_professor"]}
RAID_NOTES = {6: "Also needs the Academy Ace Tournament won and ten 4★ or 5★ raids cleared."}

# ------------------------------------------------------------------ places
# pid → (name, kind, region, Bulbapedia page or None, PKHeX met locations, requires, postgame)
_S, _E, _W, _N, _SEA = "south_province", "east_province", "west_province", "north_province", "paldean_sea"
REGIONS = {_S: "South Province", _E: "East Province", _W: "West Province", _N: "North Province", _SEA: "Paldean Sea",
           "area_zero": "Area Zero", "paldea": "Paldea"}
PLACES = {
    "cabo_poco": ("Cabo Poco", "town", _S, "Cabo Poco", [], [], False),
    "poco_path": ("Poco Path", "route", _S, "Poco Path", [70], [], False),
    "inlet_grotto": ("Inlet Grotto", "cave", _S, "Inlet Grotto", [64], [], False),
    "south_province_area_one": ("South Province (Area One)", "route", _S, "South Province (Area One)", [6], [], False),
    "mesagoza": ("Mesagoza", "city", _S, "Mesagoza", [8], [], False),
    "tera_raids": ("Tera Raid Battles", "event", "paldea", None, [], [], False),
    "south_province_area_two": ("South Province (Area Two)", "route", _S, "South Province (Area Two)", [12], [], False),
    "south_province_area_four": ("South Province (Area Four)", "route", _S, "South Province (Area Four)", [14], [], False),
    "cortondo": ("Cortondo", "town", _S, "Cortondo", [], [], False),
    "south_province_area_three": ("South Province (Area Three)", "route", _S, "South Province (Area Three)", [20], [], False),
    "artazon": ("Artazon", "town", _S, "Artazon", [], [], False),
    "south_province_area_five": ("South Province (Area Five)", "route", _S, "South Province (Area Five)", [18], [], False),
    "east_province_area_one": ("East Province (Area One)", "route", _E, "East Province (Area One)", [34], [], False),
    "west_province_area_one": ("West Province (Area One)", "route", _W, "West Province (Area One)", [22], [], False),
    "segin_squads_base": ("Segin Squad's Base", "building", _W, None, [], [], False),
    "levincia": ("Levincia", "city", _E, "Levincia", [], [], False),
    "east_province_area_two": ("East Province (Area Two)", "route", _E, "East Province (Area Two)", [36], [], False),
    "schedar_squads_base": ("Schedar Squad's Base", "building", _E, None, [], [], False),
    "east_province_area_three": ("East Province (Area Three)", "route", _E, "East Province (Area Three)", [32], [], False),
    "west_province_area_two": ("West Province (Area Two)", "route", _W, "West Province (Area Two)", [26], [], False),
    "cascarrafa": ("Cascarrafa", "city", _W, "Cascarrafa", [], [], False),
    "tagtree_thicket": ("Tagtree Thicket", "forest", _E, "Tagtree Thicket", [30], [], False),
    "navi_squads_base": ("Navi Squad's Base", "building", _E, None, [], [], False),
    "west_province_area_three": ("West Province (Area Three)", "route", _W, "West Province (Area Three)", [28], [], False),
    "medali": ("Medali", "town", _W, "Medali", [], [], False),
    "glaseado_mountain": ("Glaseado Mountain", "mountain", _N, "Glaseado Mountain", [38], [], False),
    "dalizapa_passage": ("Dalizapa Passage", "cave", _N, "Dalizapa Passage", [69], [], False),
    "montenevera": ("Montenevera", "town", _N, "Montenevera", [94], [], False),
    "south_province_area_six": ("South Province (Area Six)", "route", _S, "South Province (Area Six)", [16], [], False),
    "asado_desert": ("Asado Desert", "route", _W, "Asado Desert", [24], [], False),
    "alfornada_cavern": ("Alfornada Cavern", "cave", _S, "Alfornada Cavern", [67], [], False),
    "alfornada": ("Alfornada", "town", _S, "Alfornada", [], [], False),
    "north_province_area_three": ("North Province (Area Three)", "route", _N, "North Province (Area Three)", [44], [], False),
    "ruchbah_squads_base": ("Ruchbah Squad's Base", "building", _N, None, [], [], False),
    "casseroya_lake": ("Casseroya Lake", "lake", _N, "Casseroya Lake", [40], [], False),
    "north_province_area_one": ("North Province (Area One)", "route", _N, "North Province (Area One)", [46], [], False),
    "north_province_area_two": ("North Province (Area Two)", "route", _N, "North Province (Area Two)", [48], [], False),
    "caph_squads_base": ("Caph Squad's Base", "building", _N, None, [], [], False),
    "socarrat_trail": ("Socarrat Trail", "route", _W, "Socarrat Trail", [109], [], False),
    "west_paldean_sea": ("West Paldean Sea", "sea", _SEA, "West Paldean Sea", [58], [SWIM], False),
    "south_paldean_sea": ("South Paldean Sea", "sea", _SEA, "South Paldean Sea", [56], [SWIM], False),
    "east_paldean_sea": ("East Paldean Sea", "sea", _SEA, "East Paldean Sea", [60], [SWIM], False),
    "north_paldean_sea": ("North Paldean Sea", "sea", _SEA, "North Paldean Sea", [62], [SWIM], False),
    "pokemon_league": ("Pokémon League", "building", _S, "Pokémon League (Paldea)", [10], [], False),
    "area_zero": ("Area Zero", "cave", "area_zero", "Area Zero", [124], WAY_HOME, False),
}
ORDER = list(PLACES)

# ------------------------------------------------------------------ bosses
# (id, name, kind, place, nzsav, (page, heading words, trainer names) or ("titan", page, heading), options).
# Options: badge, games, after (the place the battle follows in the timeline, when not its own
# place), requires (the boss's own gates), before_gym (fought on the way to the player's n-th Gym,
# whichever it is), optional, notes.
N = "Nemona"
_NEMONA_MID = ("Nemona waits outside your {n} Gym, whichever that is, and battles before it. Losing is allowed: the story goes on "
               "either way. She Terastallizes her starter.")
BOSSES = [
    ("nemona_cabo_poco", "Nemona (Cabo Poco)", "rival", "cabo_poco", "r0", (N, ("Scarlet and Violet", "First battle"), (N,)),
     {"optional": True, "notes": "On the beach below her house, with the starters just picked. Losing is allowed."}),
    ("nemona_south_province", "Nemona (South Province)", "rival", "south_province_area_one", "r00",
     (N, ("Scarlet and Violet", "Second battle"), (N,)), {"optional": True, "notes": "On the way to Mesagoza, near Los Platos. Losing is allowed."}),
    ("katy", "Katy", "gym_leader", "cortondo", "1", ("Katy", ("Gym battle",), ("Katy",)), {"badge": "bug"}),
    ("titan_stony_cliff", "Klawf, the Stony Cliff Titan", "titan", "south_province_area_three", "t1",
     ("titan", "Titan Pokémon", "The Stony Cliff Titan"), {"notes": "Fought twice: the second time with Arven. Dash comes after."}),
    ("brassius", "Brassius", "gym_leader", "artazon", "2", ("Brassius", ("Gym battle",), ("Brassius",)), {"badge": "grass"}),
    ("titan_open_sky", "Bombirdier, the Open Sky Titan", "titan", "west_province_area_one", "t2",
     ("titan", "Titan Pokémon", "The Open Sky Titan"), {"notes": "Fought twice: the second time with Arven. Swim comes after."}),
    ("giacomo", "Giacomo", "evil_team", "segin_squads_base", "giacomo", ("Giacomo", ("First battle",), ("Giacomo",)),
     {"notes": "Team Star's Dark Crew: beat 30 grunts' Pokémon in ten minutes with Let's Go, then Giacomo and his Starmobile."}),
    ("nemona_third_gym", "Nemona (third Gym)", "rival", "levincia", "r1", (N, ("Scarlet and Violet", "Third battle"), (N,)),
     {"before_gym": 3, "optional": True, "notes": _NEMONA_MID.format(n="third")}),
    ("iono", "Iono", "gym_leader", "levincia", "3", ("Iono", ("Gym battle",), ("Iono",)), {"badge": "electric"}),
    ("mela", "Mela", "evil_team", "schedar_squads_base", "mela", ("Mela", ("First battle",), ("Mela",)),
     {"notes": "Team Star's Fire Crew: beat 30 grunts' Pokémon in ten minutes with Let's Go, then Mela and her Starmobile."}),
    ("titan_lurking_steel", "Orthworm, the Lurking Steel Titan", "titan", "east_province_area_three", "t3",
     ("titan", "Titan Pokémon", "The Lurking Steel Titan"), {"notes": "Fought twice: the second time with Arven. High Jump comes after."}),
    ("kofu", "Kofu", "gym_leader", "cascarrafa", "4", ("Kofu", ("Gym battle",), ("Kofu",)), {"badge": "water"}),
    ("atticus", "Atticus", "evil_team", "navi_squads_base", "atticus", ("Atticus", ("First battle",), ("Atticus",)),
     {"notes": "Team Star's Poison Crew: beat 30 grunts' Pokémon in ten minutes with Let's Go, then Atticus and his Starmobile."}),
    ("nemona_fifth_gym", "Nemona (fifth Gym)", "rival", "medali", "r2", (N, ("Scarlet and Violet", "Fourth battle"), (N,)),
     {"before_gym": 5, "optional": True, "notes": _NEMONA_MID.format(n="fifth")}),
    ("larry", "Larry", "gym_leader", "medali", "5", ("Larry", ("Gym battle",), ("Larry",)), {"badge": "normal"}),
    ("ryme", "Ryme", "gym_leader", "montenevera", "6", ("Ryme", ("Gym battle",), ("Ryme",)), {"badge": "ghost", "notes": "A Double Battle."}),
    ("titan_quaking_earth", "The Quaking Earth Titan", "titan", "asado_desert", None,
     ("titan", "Titan Pokémon", "The Quaking Earth Titan"),
     {"nzsav": {"scarlet": "t4s", "violet": "t4v"}, "names": {"scarlet": "Great Tusk, the Quaking Earth Titan",
                                                              "violet": "Iron Treads, the Quaking Earth Titan"},
      "notes": "Fought twice: the second time with Arven. Glide comes after."}),
    ("nemona_seventh_gym", "Nemona (seventh Gym)", "rival", "alfornada", "r3", (N, ("Scarlet and Violet", "Fifth battle"), (N,)),
     {"before_gym": 7, "optional": True, "notes": _NEMONA_MID.format(n="seventh")}),
    ("tulip", "Tulip", "gym_leader", "alfornada", "7", ("Tulip", ("Gym battle",), ("Tulip",)), {"badge": "psychic"}),
    ("grusha", "Grusha", "gym_leader", "glaseado_mountain", "8", ("Grusha", ("Gym battle",), ("Grusha",)),
     {"badge": "ice", "after": "alfornada", "notes": "At the Glaseado Gym, on Glaseado Mountain."}),
    ("ortega", "Ortega", "evil_team", "ruchbah_squads_base", "ortega", ("Ortega", ("First battle",), ("Ortega",)),
     {"notes": "Team Star's Fairy Crew: beat 30 grunts' Pokémon in ten minutes with Let's Go, then Ortega and his Starmobile."}),
    ("titan_false_dragon", "Tatsugiri, the False Dragon Titan", "titan", "casseroya_lake", "t5",
     ("titan", "Titan Pokémon", "The False Dragon Titan"),
     {"notes": "Dondozo twice (the second time with Arven), then Tatsugiri, with the party healed in between. Climb comes after."}),
    ("eri", "Eri", "evil_team", "caph_squads_base", "eri", ("Eri", ("First battle",), ("Eri",)),
     {"notes": "Team Star's Fighting Crew: beat 30 grunts' Pokémon in ten minutes with Let's Go, then Eri and her Starmobile."}),
    ("rika", "Rika", "elite_four", "pokemon_league", "e1", ("Rika", ("Champion Assessment",), ("Rika",)),
     {"requires": ["badges:8"], "notes": "The Champion Assessment opens with all eight badges, after an interview."}),
    ("poppy", "Poppy", "elite_four", "pokemon_league", "e2", ("Poppy", ("Champion Assessment",), ("Poppy",)), {"requires": ["boss:rika"]}),
    ("larry_elite_four", "Larry (Elite Four)", "elite_four", "pokemon_league", "e3", ("Larry", ("Champion Assessment",), ("Larry",)),
     {"requires": ["boss:poppy"]}),
    ("hassel", "Hassel", "elite_four", "pokemon_league", "e4", ("Hassel", ("Champion Assessment",), ("Hassel",)),
     {"requires": ["boss:larry_elite_four"]}),
    ("geeta", "Geeta", "champion", "pokemon_league", "ec", ("Geeta", ("Paldea battles",), ("Geeta",)), {"requires": ["boss:hassel"]}),
    ("nemona_champion", "Nemona (Champion)", "rival", "mesagoza", "ec2", (N, ("Scarlet and Violet", "Sixth battle"), (N,)),
     {"after": "pokemon_league", "requires": ["boss:geeta"], "notes": "The end of Victory Road, on the Academy's battle court."}),
    ("arven_lighthouse", "Arven (lighthouse)", "rival", "poco_path", "arv", ("Arven", ("Scarlet and Violet", "Second battle"), ("Arven",)),
     {"after": "pokemon_league", "requires": [f"boss:{t}" for t in TITANS],
      "notes": "The end of Path of Legends, at the lighthouse on Poco Path."}),
    ("clavell", "Clavell", "evil_team", "mesagoza", "clive", ("Clavell", ("Scarlet and Violet", "First battle"), ("Clavell",)),
     {"after": "pokemon_league", "requires": [f"boss:{b}" for b in STAR_BOSSES],
      "notes": "Starfall Street's finale, at the Academy: Clavell's team changes with your starter."}),
    ("penny", "Penny", "evil_team", "mesagoza", "penny", ("Penny", ("Scarlet and Violet", "First battle and Multi Battle partner"), ("Penny",)),
     {"after": "pokemon_league", "requires": ["boss:clavell"], "notes": "Starfall Street's finale: Cassiopeia is Penny."}),
    ("ai_professor", "The AI professor", "champion", "area_zero", None, (None, ("First battle",), None),
     {"pages": {"scarlet": ("Professor Sada", "AI Sada"), "violet": ("Professor Turo", "AI Turo")},
      "names": {"scarlet": "AI Sada", "violet": "AI Turo"},
      "notes": "The Way Home's finale, in the Zero Lab at the bottom of Area Zero. The Paradise Protection Protocol (your ride "
               "against Koraidon or Miraidon) follows, with your ride's battle form."}),
]
CLASS_NAME = {"gym_leader": "Gym Leader", "elite_four": "Elite Four", "champion": "Champion", "rival": "Pokémon Trainer",
              "evil_team": "Team Star Boss", "titan": "Titan"}

# ------------------------------------------------------------------ specials
# PKHeX's gifts and statics (Encounters9.cs) in the base game: PKHeX species → (id, name, type, place, requires, options).
# Former Titans come back after the credits, Koraidon and Miraidon's battle form after the Way Home, the
# Treasures of Ruin behind their shrines' stakes. Gimmighoul's chests are fixed spawns, in their places' tables.
_POST = ["boss:ai_professor"]
SPECIALS = {
    906: ("starter", "Starter", "starter", "cabo_poco", [], {"choice_group": "starter",
                                                             "notes": "From Director Clavell at your house in Cabo Poco."}),
    909: ("starter", None, None, None, None, None),
    912: ("starter", None, None, None, None, None),
    734: ("yungoos_inlet_grotto", "Yungoos", "static", "inlet_grotto", [],
          {"notes": "The Yungoos at Inlet Grotto, fought on the way to Koraidon (Miraidon): Lv2, only a Poké Ball to throw."}),
    1007: ("ride_legendary", "Koraidon", "gift", "area_zero", _POST,
           {"legendary": True, "notes": "Your ride, in its battle form, after the Way Home (Lv72). Not in your party before then."}),
    1008: ("ride_legendary", "Miraidon", "gift", "area_zero", _POST,
           {"legendary": True, "notes": "Your ride, in its battle form, after the Way Home (Lv72). Not in your party before then."}),
    1001: ("wo_chien", "Wo-Chien", "static", "south_province_area_one", [],
           {"legendary": True, "notes": "At the Grasswither Shrine, once its eight purple stakes are pulled."}),
    1002: ("chien_pao", "Chien-Pao", "static", "west_province_area_one", [],
           {"legendary": True, "notes": "At the Icerend Shrine, once its eight yellow stakes are pulled."}),
    1003: ("ting_lu", "Ting-Lu", "static", "socarrat_trail", [],
           {"legendary": True, "notes": "At the Groundblight Shrine, once its eight green stakes are pulled."}),
    1004: ("chi_yu", "Chi-Yu", "static", "north_province_area_two", [],
           {"legendary": True, "notes": "At the Firescourge Shrine, once its eight orange stakes are pulled."}),
    950: ("former_titan_klawf", "Former Titan Klawf", "static", "south_province_area_three", _POST,
          {"notes": "Back at its spot after the credits: one chance."}),
    962: ("former_titan_bombirdier", "Former Titan Bombirdier", "static", "west_province_area_one", _POST,
          {"notes": "Back at its spot after the credits: one chance."}),
    968: ("former_titan_orthworm", "Former Titan Orthworm", "static", "east_province_area_three", _POST,
          {"notes": "Back at its spot after the credits: one chance."}),
    984: ("former_titan_quaking_earth", "Former Titan Great Tusk", "static", "asado_desert", _POST,
          {"notes": "Back at its spot after the credits: one chance."}),
    990: ("former_titan_quaking_earth", "Former Titan Iron Treads", "static", "asado_desert", _POST,
          {"notes": "Back at its spot after the credits: one chance."}),
    978: ("former_titan_tatsugiri", "Former Titan Tatsugiri", "static", "casseroya_lake", _POST,
          {"notes": "Back on its island after the credits (Lv57): one chance. Three decoy Tatsugiri (Lv45) wait there too."}),
}
# PKHeX statics left out: in the DLC, an event or another game.
SKIP_STATIC_LOCATIONS = {130, 131}  # Salvatore's Galarian Meowth, in the staff quarters: a post-game gift whose place isn't modelled

# ------------------------------------------------------------------ items
KEY_ITEM_NAMES = {"Tera Orb", "Scarlet Book", "Violet Book", "Picnic Set", "Rotom Phone", "Exp. Share", "Glimmering Charm", "Catching Charm"}
KEY_ITEM_UNLOCKS = {"tera_orb": "Terastallization and Tera Raid Battles"}
# (item, place, requires, hint)
KEY_GIFTS = [
    ("tera_orb", "mesagoza", [], "From Nemona at Mesagoza's gate, on the way to the Academy."),
]
# Bulbapedia's TM-list place names that are not a place here, → the place that holds them.
TM_PLACE_ALIASES = {"Naranja Academy": "mesagoza", "Uva Academy": "mesagoza", "Los Platos": "south_province_area_one",
                    "Porto Marinada": "west_province_area_two", "Zapapico": "west_province_area_three",
                    "Great Crater of Paldea": "area_zero", "Zero Lab": "area_zero", "Glaseado Gym": "glaseado_mountain",
                    "Lighthouse": "poco_path", "Pokémon League (Paldea)": "pokemon_league", "Pokémon League": "pokemon_league"}

# Boss teams where nuzlocke.app's league file differs from Bulbapedia, and why Bulbapedia's is kept.
LEAGUE_EXPLAINED = {
    "titan_false_dragon": "nuzlocke.app lists Tatsugiri alone; the Titan battle is Tatsugiri commanding Dondozo, and Bulbapedia "
                          "gives both (Dondozo Lv56, Tatsugiri Lv57).",
    "poppy": "nuzlocke.app gives her Tinkaton Lv58; Bulbapedia gives Lv59, her ace one level above the rest of her team.",
}

# Teal Mask and Indigo Disk places the TM list names without its {{sup/9|TM}}/{{sup/9|ID}} marker.
DLC_PLACES = {"Blueberry Academy", "Savanna Biome", "Coastal Biome", "Canyon Biome", "Polar Biome", "Terarium", "Kitakami",
              "Mossui Town", "Oni Mountain", "Kitakami Road", "Area Zero Underdepths"}

GAME_NOTES = (
    "Paldea is open: the three stories (8 Gyms, 5 Titans, 5 Team Star bases) can be played in any order. The line follows the "
    "recommended order by level; reorder it to your own plan (Bosses: Reorder), and a boss beaten out of order moves up to where "
    "you fought it. The level cap is the next unbeaten boss in your order. Nemona battles before your third, fifth and seventh Gym, "
    "whichever they are. Each place is one encounter. Its wild Pokémon are given per biome (grass, forest, lake and so on), split "
    "into the ones walking on land or flying and the ones on or under water; a table splits by time of day only where the "
    "spawns differ. Rates are Bulbapedia's spawn weights within a biome, so they are approximate. Fixed spawns (a Pokémon always "
    "standing at the same spot) are their own table. Tera Raid Battles are one place with a table per star rating, and only count "
    "when the run's rules allow them. Outbreaks and the Pokémon's sizes are not modelled. The Teal Mask and the Indigo Disk are "
    "not modelled; their species stay in the Pokédex, unobtainable. Trainers: the bosses only.")
RULE_HINTS = [
    "Paldea is open: a common rule is to take the first Pokémon met in each place, whatever its biome or the time.",
    "Tera Raid Battles are off unless the rules turn them on (Encounters). With them on, a common rule allows one raid per star "
    "rating as its own encounter.",
    "The Exp. Share is always on in Scarlet and Violet.",
    "Terastallization: decide whether your own Pokémon may Terastallize. Gym Leaders, the Elite Four and Geeta Terastallize their "
    "ace (its Tera Type is on the boss card).",
    "The level cap follows your own order: reorder the bosses before you set out, or let beating one out of order move it up.",
    "Let's Go auto battles can knock out a wild Pokémon before you meet it: decide whether that spends the place's encounter.",
]

# ------------------------------------------------------------------ Bulbapedia pages
BOSS_PAGES = ["Nemona", "Arven", "Penny", "Clavell", "Katy", "Brassius", "Iono", "Kofu", "Larry", "Ryme", "Tulip", "Grusha",
              "Giacomo", "Mela", "Atticus", "Ortega", "Eri", "Rika", "Poppy", "Hassel", "Geeta", "Professor Sada", "Professor Turo",
              "Titan Pokémon"]
GATE_PAGES = ["Tera Raid Battle", "Koraidon (Pokémon)"]
TM_PAGE = "List of TMs in Pokémon Scarlet and Violet"
BIOME_PAGE = "Template:Catch/div/9"  # the biome names of the wild tables' dividers


def place_pages():
    return sorted({p[3] for p in PLACES.values() if p[3]})


def bulbapedia_pages():
    return place_pages() + BOSS_PAGES + GATE_PAGES + [TM_PAGE, BIOME_PAGE]


# Smogon set names that are neither our species name nor its id: Smogon name -> our species name.
SMOGON_NAMES = {"Indeedee-F": "Indeedee (Female)", "Meowstic-F": "Meowstic (Female)", "Oinkologne-F": "Oinkologne (Female)",
                "Basculegion-F": "Basculegion (Female)", "Tauros-Paldea-Combat": "Tauros (Paldean, Combat Breed)",
                "Tauros-Paldea-Blaze": "Tauros (Paldean, Blaze Breed)", "Tauros-Paldea-Aqua": "Tauros (Paldean, Aqua Breed)"}
