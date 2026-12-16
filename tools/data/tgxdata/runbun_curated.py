"""Hand-written Run & Bun knowledge: where the documents' names sit on Emerald's maps, and the story order.

Everything numeric comes from the hack's own files and documents (tgxdata/runbun.py). This file
says where things are and in what order, and each entry names its source:

- **Story order** (``ORDER``): the order of ``Trainer Battles.txt``, which lists every battle in
  the order the hack is played, checked against nuzlocke.app's ``emrunbun`` route list
  (domtronn/nuzlocke.data ``routes/emrunbun.txt``). The two agree on every boss.
- **Level caps**: ``Mechanic Changes.txt``'s list (``CAP_LABELS`` names the boss each line is).
- **Bosses**: the battles ``Trainer Battles.txt`` marks ``[Boss]`` (every boss in the cap list),
  plus Wally at Victory Road and the Elite Four. nuzlocke.app's boss ids are kept for save import.
- **Rival variants**: May's three teams per battle are keyed by the starter in her lead line
  (Treecko, Torchic or Mudkip line); nuzlocke.app's ``leagues/emrunbun.txt`` labels the same
  teams "vs grass/fire/water team", which gives the player's starter for each.

runbun_build.py checks every name here against the data and fails on one it cannot place.
"""

from collections import OrderedDict

STARTERS = ["turtwig", "chimchar", "piplup"]  # nuzlocke.app routes/emrunbun.txt "Starter|turtwig,chimchar,piplup"
# The player's starter -> the line May leads with (nuzlocke.app: torchic "vs grass", mudkip "vs fire", treecko "vs water").
RIVAL_LINE = OrderedDict([("turtwig", ["torchic", "combusken", "blaziken"]),
                          ("chimchar", ["mudkip", "marshtomp", "swampert"]),
                          ("piplup", ["treecko", "grovyle", "sceptile"])])

# --------------------------------------------------------------------------- Trainer Battles.txt sections

# Section heading -> the map its trainers stand on. A battle can override it (BATTLE_MAPS).
SECTION_MAPS = OrderedDict([
    ("Route 103", "MAP_ROUTE103"), ("Route 102", "MAP_ROUTE102"), ("Route 104 (South)", "MAP_ROUTE104"),
    ("Route 106", "MAP_ROUTE106"), ("Route 109", "MAP_ROUTE109"), ("Route 110 (South)", "MAP_ROUTE110"),
    ("Slateport Museum", "MAP_SLATEPORT_CITY_OCEANIC_MUSEUM_2F"), ("Dewford Gym", "MAP_DEWFORD_TOWN_GYM"),
    ("Petalburg Woods", "MAP_PETALBURG_WOODS"), ("Route 104 (North)", "MAP_ROUTE104"), ("Route 116", "MAP_ROUTE116"),
    ("Rustboro Gym", "MAP_RUSTBORO_CITY_GYM"), ("Rusturf Tunnel", "MAP_RUSTURF_TUNNEL"), ("Route 117", "MAP_ROUTE117"),
    ("Route 111 (South)", "MAP_ROUTE111"), ("Route 110 (North)", "MAP_ROUTE110"), ("Mauville", "MAP_MAUVILLE_CITY"),
    ("Mauville's Gym", "MAP_MAUVILLE_CITY_GYM"), ("Route 110 (Cycling Road)", "MAP_ROUTE110"), ("Route 103 (East)", "MAP_ROUTE103"),
    ("Petalburg Gym", "MAP_PETALBURG_CITY_GYM"), ("Winstrate House (Route 111)", "MAP_ROUTE111_WINSTRATE_FAMILYS_HOUSE"),
    ("Route 111 (Desert), permanent Sandstorm", "MAP_ROUTE111"), ("Route 111 (North)", "MAP_ROUTE111"),
    ("Route 113", "MAP_ROUTE113"), ("Fallarbor", "MAP_FALLARBOR_TOWN"), ("Route 114", "MAP_ROUTE114"), ("Route 115", "MAP_ROUTE115"),
    ("Route 112 (North)", "MAP_ROUTE112"), ("Route 112 (South)", "MAP_ROUTE112"), ("Mt. Chimney", "MAP_MT_CHIMNEY"),
    ("Jagged Pass", "MAP_JAGGED_PASS"), ("Lavaridge Gym", "MAP_LAVARIDGE_TOWN_GYM_1F"),
    ("Seashore House (Route 109)", "MAP_ROUTE109_SEASHORE_HOUSE"),
    ("Route 105 (Optionals)", "MAP_ROUTE105"), ("Route 106 (Optionals)", "MAP_ROUTE106"), ("Route 107 (Optionals)", "MAP_ROUTE107"),
    ("Route 108 (Optionals)", "MAP_ROUTE108"), ("Abandoned Ship (Optionals)", "MAP_ABANDONED_SHIP_DECK"),
    ("Route 109 (Optionals)", "MAP_ROUTE109"), ("Route 118", "MAP_ROUTE118"),
    ("Route 119 (West), permanent Rain", "MAP_ROUTE119"), ("Weather Institute", "MAP_ROUTE119_WEATHER_INSTITUTE_2F"),
    ("Route 119 (East), permanent Rain and Electric Terrain", "MAP_ROUTE119"),
    ("Route 120 (North)", "MAP_ROUTE120"), ("Fortree Gym", "MAP_FORTREE_CITY_GYM"), ("Route 120 (South)", "MAP_ROUTE120"),
    ("Route 121", "MAP_ROUTE121"), ("Lilycove", "MAP_LILYCOVE_CITY"), ("Mt. Pyre", "MAP_MT_PYRE_EXTERIOR"),
    ("Magma Hideout", "MAP_MAGMA_HIDEOUT_1F"), ("Aqua Hideout", "MAP_AQUA_HIDEOUT_B1F"),
    ("Route 124 (North)", "MAP_ROUTE124"), ("Route 124 (North) (Optionals)", "MAP_ROUTE124"), ("Route 125 (Optionals)", "MAP_ROUTE125"),
    ("Mossdeep Gym", "MAP_MOSSDEEP_CITY_GYM"), ("Mossdeep Space Center", "MAP_MOSSDEEP_CITY_SPACE_CENTER_1F"),
    ("Route 124 (South)", "MAP_ROUTE124"), ("Route 126", "MAP_ROUTE126"), ("Route 126 (Optionals)", "MAP_ROUTE126"),
    ("Route 127", "MAP_ROUTE127"), ("Route 127 (Optionals)", "MAP_ROUTE127"), ("Route 128", "MAP_ROUTE128"),
    ("Route 128 (Optionals)", "MAP_ROUTE128"), ("Seafloor Cavern, permanent Aurora Veil", "MAP_SEAFLOOR_CAVERN_ROOM1"),
    ("Route 129, erratic weather", "MAP_ROUTE129"), ("Route 130, rain", "MAP_ROUTE130"), ("Route 130 (Optionals)", "MAP_ROUTE130"),
    ("Route 131", "MAP_ROUTE131"), ("Route 131 (Optionals)", "MAP_ROUTE131"), ("Route 132 (Optionals)", "MAP_ROUTE132"),
    ("Route 133 (Optionals)", "MAP_ROUTE133"), ("Route 134 (Optionals)", "MAP_ROUTE134"),
    ("Sootopolis Gym (1F)", "MAP_SOOTOPOLIS_CITY_GYM_1F"), ("Victory Road (1F)", "MAP_VICTORY_ROAD_1F"),
    ("Route 123", "MAP_ROUTE123"), ("Meteor Falls", "MAP_METEOR_FALLS_1F_1R"),
    ("Route 110 (Trick House Door)", "MAP_ROUTE110_TRICK_HOUSE_ENTRANCE"),
    # Gabby and Ty move between Routes 111, 118 and 120; the doc lists their six battles together.
    ("Reporters", "MAP_ROUTE111"),
    ("Pokémon League", "MAP_EVER_GRANDE_CITY_POKEMON_LEAGUE_1F"),
])
# (section, battle title, nth battle with that title in the section, 1-based) -> map, where it is not the section's.
BATTLE_MAPS = {
    ("Mt. Pyre", "Aqua Leader Archie", 1): "MAP_MT_PYRE_SUMMIT",
    ("Magma Hideout", "Magma Admin Tabitha", 1): "MAP_MAGMA_HIDEOUT_4F",
    ("Magma Hideout", "Magma Leader Maxie", 1): "MAP_MAGMA_HIDEOUT_4F",
    ("Aqua Hideout", "Aqua Admin Matt", 1): "MAP_AQUA_HIDEOUT_B2F",
    ("Mossdeep Space Center", "Magma Leader Maxie", 1): "MAP_MOSSDEEP_CITY_SPACE_CENTER_2F",
    ("Mossdeep Space Center", "Magma Admin Tabitha", 1): "MAP_MOSSDEEP_CITY_SPACE_CENTER_2F",
    ("Seafloor Cavern, permanent Aurora Veil", "Aqua Admin Shelly", 1): "MAP_SEAFLOOR_CAVERN_ROOM9",
    ("Seafloor Cavern, permanent Aurora Veil", "Aqua Leader Archie", 1): "MAP_SEAFLOOR_CAVERN_ROOM9",
    ("Pokémon League", "Elite Four Sidney", 1): "MAP_EVER_GRANDE_CITY_SIDNEYS_ROOM",
    ("Pokémon League", "Elite Four Sidney", 2): "MAP_EVER_GRANDE_CITY_SIDNEYS_ROOM",
    ("Pokémon League", "Elite Four Phoebe", 1): "MAP_EVER_GRANDE_CITY_PHOEBES_ROOM",
    ("Pokémon League", "Elite Four Phoebe", 2): "MAP_EVER_GRANDE_CITY_PHOEBES_ROOM",
    ("Pokémon League", "Elite Four Glacia", 1): "MAP_EVER_GRANDE_CITY_GLACIAS_ROOM",
    ("Pokémon League", "Elite Four Glacia", 2): "MAP_EVER_GRANDE_CITY_GLACIAS_ROOM",
    ("Pokémon League", "Elite Four Drake", 1): "MAP_EVER_GRANDE_CITY_DRAKES_ROOM",
    ("Pokémon League", "Elite Four Drake", 2): "MAP_EVER_GRANDE_CITY_DRAKES_ROOM",
    ("Pokémon League", "Champion Wallace", 1): "MAP_EVER_GRANDE_CITY_CHAMPIONS_ROOM",
}
# Battles that are not opponents: Steven's team in the Space Center is your partner's (a multi battle).
ALLIES = {("Mossdeep Space Center", "Pokemon Trainer Steven", 1)}

# Trainer classes the doc's titles start with, longest first (the rest of the title is the name).
CLASSES = ["Pokemon Trainer", "Team Aqua Grunt", "Team Magma Grunt", "Aqua Leader", "Magma Leader", "Aqua Admin", "Magma Admin",
           "Elite Four", "Champion", "Leader", "Leaders", "Winstrate", "Interviewer", "Youngster", "Bug Catcher", "Bug Maniac", "Lass",
           "Fisherman", "Triathlete", "Sailor", "Battle Girl", "Black Belt", "Rich Boy", "Twins", "School Kid", "Hiker", "Ruin Maniac",
           "Pokemon Breeder", "Psychic", "Sr. And Jr.", "Camper", "Picnicker", "Aroma Lady", "Guitarist", "Cool Trainer", "Pokéfan",
           "Ninja Boy", "Bird Keeper", "Kindler", "Pokémaniac", "Beauty", "Swimmer♂", "Swimmer♀", "Sis And Bro", "Young Couple",
           "Expert", "Gentleman", "Hex Maniac", "Lady", "Old Couple", "Dragon Tamer", "Parasol Lady", "Tuber", "Collector", "Dumbass",
           "Pokemon Ranger", "Fisherman", "Swimmer"]

# --------------------------------------------------------------------------- bosses

E, R, G = "evil_team", "rival", "gym_leader"
# (id, name, kind, section, battle titles (fought one after the other), extra, nuzlocke.app id)
# A rival entry's titles are the doc's three variants, told apart by the starter line May leads with.
MINI_BOSS_NOTE = ("A boss the hack adds, not a rival: filed with the rivals here because the app has no group for it "
                  "(nuzlocke.app lists it as a mini-boss).")

BOSSES = [
    ("rival_route_103", "May (Route 103)", R, "Route 103", ["Pokemon Trainer May"], {"rival": True}, "r0"),
    ("grunt_route_104", "Aqua Grunt (Route 104)", E, "Route 104 (South)", ["Team Aqua Grunt"], {}, "aq1"),
    ("grunt_museum_1", "Aqua Grunt (Oceanic Museum, first)", E, "Slateport Museum", [("Team Aqua Grunt", 1)], {}, "aq2"),
    ("grunt_museum_2", "Aqua Grunt (Oceanic Museum, second)", E, "Slateport Museum", [("Team Aqua Grunt", 2)], {}, "aq3"),
    ("brawly", "Brawly", G, "Dewford Gym", ["Leader Brawly"], {"badge": "knuckle", "gym": 1}, "1"),
    ("roxanne", "Roxanne", G, "Rustboro Gym", ["Leader Roxanne"], {"badge": "stone", "gym": 2}, "2"),
    ("chelle_route_117", "Chelle (Route 117)", R, "Route 117", ["Pokemon Trainer Chelle"], {"notes": MINI_BOSS_NOTE}, "mb1"),
    ("wattson", "Wattson", G, "Mauville's Gym", ["Leader Wattson"], {"badge": "dynamo", "gym": 3}, "3"),
    ("rival_cycling_road", "May (Cycling Road)", R, "Route 110 (Cycling Road)", ["Pokemon Trainer May"], {"rival": True}, "r1"),
    ("norman", "Norman", G, "Petalburg Gym", ["Leader Norman"], {"badge": "balance", "gym": 4}, "4"),
    ("vito_fallarbor", "Winstrate Vito (Fallarbor Town)", R, "Fallarbor", ["Winstrate Vito"], {"notes": MINI_BOSS_NOTE}, "mb2"),
    ("maxie_mt_chimney", "Maxie (Mt. Chimney)", E, "Mt. Chimney", ["Magma Leader Maxie"], {}, "mg1"),
    ("flannery", "Flannery", G, "Lavaridge Gym", ["Leader Flannery"], {"badge": "heat", "gym": 5}, "5"),
    ("shelly_weather_institute", "Shelly (Weather Institute)", E, "Weather Institute", ["Aqua Admin Shelly"], {}, "aq4"),
    ("rival_route_119", "May (Route 119)", R, "Route 119 (East), permanent Rain and Electric Terrain", ["Pokemon Trainer May"],
     {"rival": True}, "r2"),
    ("winona", "Winona", G, "Fortree Gym", ["Leader Winona"], {"badge": "feather", "gym": 6}, "6"),
    ("rival_lilycove", "May (Lilycove City)", R, "Lilycove", ["Pokemon Trainer May"], {"rival": True}, "r3"),
    ("archie_mt_pyre", "Archie (Mt. Pyre)", E, "Mt. Pyre", ["Aqua Leader Archie"], {}, "aq5"),
    ("maxie_magma_hideout", "Maxie (Magma Hideout)", E, "Magma Hideout", ["Magma Leader Maxie"], {}, "mg2"),
    ("matt_aqua_hideout", "Matt (Aqua Hideout)", E, "Aqua Hideout", ["Aqua Admin Matt"], {}, "aq6"),
    ("tate_and_liza", "Tate & Liza", G, "Mossdeep Gym", ["Leader Tate", "Leader Liza"], {"badge": "mind", "gym": 7}, "7"),
    ("maxie_space_center", "Maxie & Tabitha (Space Center, with Steven)", E, "Mossdeep Space Center",
     ["Magma Leader Maxie", "Magma Admin Tabitha"], {"multi": True}, "mg3"),
    ("archie_seafloor_cavern", "Archie (Seafloor Cavern)", E, "Seafloor Cavern, permanent Aurora Veil", ["Aqua Leader Archie"], {}, "aq7"),
    ("juan", "Juan", G, "Sootopolis Gym (1F)", ["Leader Juan"], {"badge": "rain", "gym": 8}, "8"),
    ("wally_victory_road", "Wally (Victory Road)", R, "Victory Road (1F)", ["Pokemon Trainer Wally"], {}, "w1"),
    ("vito_victory_road", "Winstrate Vito (Victory Road)", R, "Victory Road (1F)", ["Winstrate Vito"], {"notes": MINI_BOSS_NOTE}, "mb3"),
    ("sidney", "Sidney", "elite_four", "Pokémon League", [("Elite Four Sidney", 1)], {}, "e1"),
    ("sidney_doubles", "Sidney (doubles)", "elite_four", "Pokémon League", [("Elite Four Sidney", 2)], {"doubles_choice": True}, "ed1"),
    ("phoebe", "Phoebe", "elite_four", "Pokémon League", [("Elite Four Phoebe", 1)], {}, "e2"),
    ("phoebe_doubles", "Phoebe (doubles)", "elite_four", "Pokémon League", [("Elite Four Phoebe", 2)], {"doubles_choice": True}, "ed2"),
    ("glacia", "Glacia", "elite_four", "Pokémon League", [("Elite Four Glacia", 1)], {}, "e3"),
    ("glacia_doubles", "Glacia (doubles)", "elite_four", "Pokémon League", [("Elite Four Glacia", 2)], {"doubles_choice": True}, "ed3"),
    ("drake", "Drake", "elite_four", "Pokémon League", [("Elite Four Drake", 1)], {}, "e4"),
    ("drake_doubles", "Drake (doubles)", "elite_four", "Pokémon League", [("Elite Four Drake", 2)], {"doubles_choice": True}, "ed4"),
    ("champion", "Champion Wallace", "champion", "Pokémon League", ["Champion Wallace"], {}, "ec"),
]
DOUBLES_CHOICE_NOTE = ("The League lets you face each Elite Four member in a single or a double battle, each with its own team "
                       "(Trainer Battles.txt lists both); nuzlocke.app notes you must pick doubles for at least two of the four.")

# Mechanic Changes.txt's cap list: label -> the boss it caps (the cap holds until that boss is beaten).
CAP_LABELS = OrderedDict([
    ("Route 104 Aqua Grunt", "grunt_route_104"), ("Museum Aqua Grunts", "grunt_museum_2"), ("Leader Brawly", "brawly"),
    ("Leader Roxanne", "roxanne"), ("Route 117 Chelle", "chelle_route_117"), ("Leader Wattson", "wattson"),
    ("Cycling Road Rival", "rival_cycling_road"), ("Leader Norman", "norman"), ("Fallarbor Town Vito", "vito_fallarbor"),
    ("Mt. Chimney Maxie", "maxie_mt_chimney"), ("Leader Flannery", "flannery"), ("Weather Institute Shelly", "shelly_weather_institute"),
    ("Route 119 Rival", "rival_route_119"), ("Leader Winona", "winona"), ("Lilycove City Rival", "rival_lilycove"),
    ("Mt. Pyre Archie", "archie_mt_pyre"), ("Magma Hideout Maxie", "maxie_magma_hideout"), ("Aqua Hideout Matt", "matt_aqua_hideout"),
    ("Leaders Tate & Liza", "tate_and_liza"), ("Seafloor Cavern Archie", "archie_seafloor_cavern"), ("Leader Juan", "juan"),
    ("Victory Road Vito", "vito_victory_road"), ("Champion Wallace", "champion"),
])

# --------------------------------------------------------------------------- story order and gates

# (location, bosses fought after it). Locations left out keep Emerald's order after these.
ORDER = [
    ("littleroot_town", []), ("route_101", []), ("oldale_town", []), ("route_103", ["rival_route_103"]),
    ("route_102", []), ("petalburg_city", []), ("route_104", ["grunt_route_104"]),
    ("dewford_town", []), ("route_106", []), ("granite_cave", []), ("route_109", []), ("slateport_city", []),
    ("route_110", ["grunt_museum_1", "grunt_museum_2", "brawly"]),
    ("petalburg_woods", []), ("rustboro_city", []), ("route_116", ["roxanne"]),
    ("rusturf_tunnel", []), ("verdanturf_town", []), ("route_117", ["chelle_route_117"]),
    ("mauville_city", ["wattson", "rival_cycling_road", "norman"]),
    ("route_111", []), ("route_113", []), ("fallarbor_town", ["vito_fallarbor"]), ("desert_underpass", []),
    ("route_114", []), ("meteor_falls", []), ("route_115", []), ("route_112", []), ("fiery_path", []),
    ("mt_chimney", ["maxie_mt_chimney"]), ("jagged_pass", []), ("lavaridge_town", ["flannery"]),
    ("route_134", []), ("new_mauville", []), ("route_105", []), ("route_107", []), ("route_108", []), ("abandoned_ship", []),
    ("route_118", []), ("altering_cave", []), ("mirage_tower", []),
    ("route_119", ["shelly_weather_institute", "rival_route_119"]), ("route_120", []), ("fortree_city", ["winona"]),
    ("scorched_slab", []), ("route_121", []), ("safari_zone", []), ("lilycove_city", ["rival_lilycove"]),
    ("route_122", []), ("mt_pyre", ["archie_mt_pyre"]), ("magma_hideout", ["maxie_magma_hideout"]),
    ("aqua_hideout", ["matt_aqua_hideout"]), ("route_124", []), ("route_125", []),
    ("mossdeep_city", ["tate_and_liza", "maxie_space_center"]), ("shoal_cave", []), ("route_124_underwater", []),
    ("route_126", []), ("route_126_underwater", []), ("route_127", []), ("route_128", []),
    ("seafloor_cavern", ["archie_seafloor_cavern"]), ("cave_of_origin", []), ("route_129", []), ("route_130", []),
    ("route_131", []), ("sootopolis_city", ["juan"]), ("ever_grande_city", []), ("pacifidlog_town", []), ("route_132", []), ("route_133", []),
    ("sky_pillar", []), ("victory_road", ["wally_victory_road", "vito_victory_road", "sidney", "sidney_doubles", "phoebe",
                                          "phoebe_doubles", "glacia", "glacia_doubles", "drake", "drake_doubles", "champion"]),
    ("route_123", []),
]
# Gates: each location in ORDER is gated on the last boss before it (its badge, or the boss itself),
# plus Emerald's own item and field-move gates. These replace Emerald's gates outright.
GATE_OVERRIDES = {
    # Desert Underpass holds the fossils (Pokémon Locations "Other"); nuzlocke.app lists it after Fallarbor.
    "desert_underpass": [],
    # Mirage Tower holds one random fossil (Pokémon Locations "Other"); the desert needs no Go-Goggles in the doc's order.
    "mirage_tower": ["item:mach_bike"],
    # Route 123's trainers come after Victory Road in Trainer Battles.txt and in nuzlocke.app.
    "route_123": ["badge:rain", "field_move:surf"],
}
POSTGAME_FALSE = {"desert_underpass"}
# Emerald's land gates that Run & Bun's order contradicts: the desert's trainers come before Flannery's Go-Goggles.
LAND_REQUIRES_DROP = {"MAP_ROUTE111"}
# Land gates Run & Bun adds. Route 115's grass holds Lv. 90 Pokémon; the sheet's items in that part of the route are
# "from the Meteor Falls northern exit (requires Surf and Waterfall)" (Item Locations: Held Items, Mega Stones).
LAND_REQUIRES_ADD = {"MAP_ROUTE115": (["field_move:surf", "field_move:waterfall"],
                                      "Lv. 90 grass, reached from Meteor Falls' northern exit (Surf and Waterfall), as the "
                                      "Item Locations sheet words the items beside it. The gate is inferred.")}

# --------------------------------------------------------------------------- the sheets: places in free text

# Text in the sheets' location columns -> location id (longest match wins). "Slateport Harbor" and the like
# fall under their town.
PLACE_WORDS = OrderedDict([
    ("Littleroot", "littleroot_town"), ("Oldale", "oldale_town"), ("Petalburg Woods", "petalburg_woods"),
    ("Petalburg", "petalburg_city"), ("Rustboro", "rustboro_city"), ("Dewford", "dewford_town"), ("Granite Cave", "granite_cave"),
    ("Slateport", "slateport_city"), ("Mauville", "mauville_city"), ("New Mauville", "new_mauville"), ("Verdanturf", "verdanturf_town"),
    ("Rusturf Tunnel", "rusturf_tunnel"), ("Fallarbor", "fallarbor_town"), ("Fossil Maniac", "route_114"),
    ("Meteor Falls", "meteor_falls"), ("Lavaridge", "lavaridge_town"), ("Fiery Path", "fiery_path"), ("Jagged Pass", "jagged_pass"),
    ("Mt. Chimney", "mt_chimney"), ("Fortree", "fortree_city"), ("Lilycove", "lilycove_city"), ("Mt. Pyre", "mt_pyre"),
    ("Magma Hideout", "magma_hideout"), ("Aqua Hideout", "aqua_hideout"), ("Mossdeep", "mossdeep_city"), ("Shoal Cave", "shoal_cave"),
    ("Sootopolis", "sootopolis_city"), ("Pacifidlog", "pacifidlog_town"), ("Seafloor Cavern", "seafloor_cavern"),
    ("Cave of Origin", "cave_of_origin"), ("Victory Road", "victory_road"), ("Safari Zone", "safari_zone"),
    ("Abandoned Ship", "abandoned_ship"), ("Scorched Slab", "scorched_slab"), ("Weather Institute", "route_119"),
    ("Seashore House", "route_109"), ("Desert Underpass", "desert_underpass"), ("Mirage Tower", "mirage_tower"),
    ("Ever Grande", "ever_grande_city"), ("Sky Pillar", "sky_pillar"),
])
# A gift from a boss ("Given by Leader Wattson after you defeat him") -> that boss; matched on the giver's name.
GIVERS = OrderedDict([
    ("Leader Brawly", "brawly"), ("Leader Roxanne", "roxanne"), ("Leader Wattson", "wattson"), ("Leader Norman", "norman"),
    ("Leader Flannery", "flannery"), ("Leader Winona", "winona"), ("Leaders Tate & Liza", "tate_and_liza"), ("Leader Juan", "juan"),
    ("Rival Brendan/May", "rival_route_119"), ("Wally's father", "norman"), ("Winstrate Vito", "vito_victory_road"),
    ("events at the Mossdeep Space Center", "maxie_space_center"), ("driving Team Aqua away", "shelly_weather_institute"),
    ("fix the generator", "wattson"),
])
# "(requires X)" in the sheets -> gate tokens.
REQUIRE_WORDS = OrderedDict([
    ("Surf and Waterfall", ["field_move:surf", "field_move:waterfall"]), ("Waterfall and the Acro Bike", ["field_move:waterfall", "item:acro_bike"]),
    ("Surf", ["field_move:surf"]), ("Waterfall", ["field_move:waterfall"]), ("Dive", ["field_move:dive"]), ("Cut", ["field_move:cut"]),
    ("Mach Bike", ["item:mach_bike"]), ("Acro Bike", ["item:acro_bike"]), ("a Bike", ["item:mach_bike"]),
    ("Go-Goggles", ["item:go_goggles"]), ("3 badges", ["badge:dynamo"]),
])
# HM placements, worded after the sheet's "TMHMs and Move Tutors" tab; HM03's Seashore House trainers are
# listed after Flannery in Trainer Battles.txt (Lv. 58-59), so it is gated on her badge.
HM_PLACES = {
    "hm01": ("rustboro_city", ["badge:stone"]), "hm02": ("route_119", ["boss:rival_route_119"]),
    "hm03": ("route_109", ["badge:heat"]), "hm04": ("petalburg_city", ["badge:balance"]),
    "hm05": ("granite_cave", []), "hm06": ("rustboro_city", ["badge:stone"]),
    "hm07": ("sootopolis_city", ["boss:archie_seafloor_cavern"]), "hm08": ("mossdeep_city", ["boss:maxie_space_center"]),
}

# --------------------------------------------------------------------------- special encounters (Pokémon Locations "Other")

GAME_CORNER = OrderedDict([  # badge -> sheet's options; the reward is random among them
    ("knuckle", ["smoochum", "elekid", "magby"]), ("stone", ["tauros", "miltank"]), ("dynamo", ["throh", "sawk"]),
    ("balance", ["pinsir", "heracross"]), ("heat", ["larvitar", "beldum"]), ("feather", ["dratini", "bagon", "deino"]),
    ("mind", ["gible", "goomy", "jangmo_o", "dreepy"]), ("rain", ["mew", "celebi", "jirachi", "victini"]),
])
STATICS = [  # Item Locations and Pokémon Locations mention these one-off encounters
    # (id, name, location, species, level, requires, notes)
    ("electrode_hisuian_aqua_hideout", "Electrode (Hisuian), Aqua Hideout", "aqua_hideout", "electrode_hisuian", None, [],
     "A static Electrode (Hisuian) in the generator room (Item Locations, Heart Scales tab)."),
]
TRADES = [  # (location, requested options, offered options)
    ("rustboro_city", ["growlithe", "arcanine"], ["growlithe_hisuian", "arcanine_hisuian"]),
    ("fortree_city", ["weezing"], ["weezing_galarian"]),
    ("pacifidlog_town", ["zorua", "zoroark"], ["zorua_hisuian", "zoroark_hisuian"]),
]
ROAM_ROUTES = [110, 111, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134]
ROAMERS = ["latias", "latios", "cresselia", "tornadus", "thundurus", "landorus", "enamorus"]
FOSSILS = ["anorith", "lileep", "kabuto", "omanyte", "aerodactyl", "cranidos", "shieldon", "tirtouga", "archen", "tyrunt", "amaura"]
