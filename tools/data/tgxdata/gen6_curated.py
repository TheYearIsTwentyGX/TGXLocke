"""Hand-written knowledge for X, Y, Omega Ruby and Alpha Sapphire.

Every number (levels, parties, rates) comes from the pinned sources in ``gen6.py``; this module
holds what no source states as data: the story order of places and bosses, their gates, which
nuzlocke.app league section is which boss and which Bulbapedia page has its party, the specials'
names, gates and notes, and where the HMs, rods and key items are given. The story order is
nuzlocke.app's route lists (``routes/x.txt``, ``routes/or.txt``), checked against the party
locations on Bulbapedia's character pages. HM badges and places are Bulbapedia's HM table
(Generation VI: Kalos and Hoenn); rods are its Old, Good and Super Rod pages.

Gen 6 needs a Badge to use an HM outside battle, so a field move needs its HM and its Badge.
"""

# --------------------------------------------------------------------- games

GAMES = {
    "x": {"name": "Pokémon X", "vg": "x_y", "counterpart": "y", "version": "x", "nzsav": "x"},
    "y": {"name": "Pokémon Y", "vg": "x_y", "counterpart": "x", "version": "y", "nzsav": "y"},
    "omega_ruby": {"name": "Pokémon Omega Ruby", "vg": "omega_ruby_alpha_sapphire", "counterpart": "alpha_sapphire",
                   "version": "omega-ruby", "nzsav": "or"},
    "alpha_sapphire": {"name": "Pokémon Alpha Sapphire", "vg": "omega_ruby_alpha_sapphire", "counterpart": "omega_ruby",
                       "version": "alpha-sapphire", "nzsav": "as"},
}

REGION = {"x_y": ("kalos", "Kalos"), "omega_ruby_alpha_sapphire": ("hoenn", "Hoenn")}

PLAYERS = {
    "x_y": [{"id": "calem", "name": "Calem", "gender": "male"}, {"id": "serena", "name": "Serena", "gender": "female"}],
    "omega_ruby_alpha_sapphire": [{"id": "brendan", "name": "Brendan", "gender": "male"}, {"id": "may", "name": "May", "gender": "female"}],
}

STARTERS = {"x_y": ["chespin", "fennekin", "froakie"], "omega_ruby_alpha_sapphire": ["treecko", "torchic", "mudkip"]}
# nuzlocke.app tags a starter-dependent party line with the player's starter's type.
STARTER_TYPE = {"x_y": {"grass": "chespin", "fire": "fennekin", "water": "froakie"},
                "omega_ruby_alpha_sapphire": {"grass": "treecko", "fire": "torchic", "water": "mudkip"}}

BADGES = {
    "x_y": [
        ("bug", "Bug Badge", "Viola", "viola"),
        ("cliff", "Cliff Badge", "Grant", "grant"),
        ("rumble", "Rumble Badge", "Korrina", "korrina"),
        ("plant", "Plant Badge", "Ramos", "ramos"),
        ("voltage", "Voltage Badge", "Clemont", "clemont"),
        ("fairy", "Fairy Badge", "Valerie", "valerie"),
        ("psychic", "Psychic Badge", "Olympia", "olympia"),
        ("iceberg", "Iceberg Badge", "Wulfric", "wulfric"),
    ],
    "omega_ruby_alpha_sapphire": [
        ("stone", "Stone Badge", "Roxanne", "roxanne"),
        ("knuckle", "Knuckle Badge", "Brawly", "brawly"),
        ("dynamo", "Dynamo Badge", "Wattson", "wattson"),
        ("heat", "Heat Badge", "Flannery", "flannery"),
        ("balance", "Balance Badge", "Norman", "norman"),
        ("feather", "Feather Badge", "Winona", "winona"),
        ("mind", "Mind Badge", "Tate and Liza", "tate_and_liza"),
        ("rain", "Rain Badge", "Wallace", "wallace"),
    ],
}

# field move → (HM, Badge that allows it outside battle). Bulbapedia, HM (Generation VI).
HMS = {
    "x_y": {"cut": ("hm01", "bug"), "fly": ("hm02", "plant"), "surf": ("hm03", "rumble"), "strength": ("hm04", "cliff"),
            "waterfall": ("hm05", "iceberg")},
    "omega_ruby_alpha_sapphire": {"cut": ("hm01", "stone"), "fly": ("hm02", "feather"), "surf": ("hm03", "balance"),
                                  "strength": ("hm04", "heat"), "waterfall": ("hm05", "rain"), "rock_smash": ("hm06", "dynamo"),
                                  "dive": ("hm07", "mind")},
}

POST = ["flag:champion"]
DELTA = ["flag:delta_episode"]

STORY_FLAGS = {
    "x_y": [
        {"id": "champion", "name": "Champion", "implies": ["badge:iceberg"],
         "description": "Beat Diantha. Kiloude City, the Friend Safari, Terminus Cave and the roaming bird open."},
        {"id": "event", "name": "Event", "implies": [], "unobtainable": True,
         "description": "A Mystery Gift or event Pokémon that normal play cannot obtain."},
    ],
    "omega_ruby_alpha_sapphire": [
        {"id": "champion", "name": "Champion", "implies": ["badge:rain"],
         "description": "Beat Steven. The Battle Resort, Beldum and the Johto starters open."},
        {"id": "delta_episode", "name": "Delta Episode", "implies": ["flag:champion"],
         "description": "Finish the Delta Episode: Rayquaza at Sky Pillar and Deoxys. The Unova starters and more Mirage spots open."},
        {"id": "regis_unlocked", "name": "Sealed Chamber", "implies": ["badge:mind"],
         "description": "Read the Braille in the Sealed Chamber (Route 134, with Dive) to open the Desert Ruins, Island Cave and Ancient Tomb."},
        {"id": "event", "name": "Event", "implies": [], "unobtainable": True,
         "description": "A Mystery Gift, an event ticket or another cartridge's Pokémon that normal play cannot obtain."},
    ],
}

# Where HMs, rods and gating key items are received: (item, place, requires, hint).
KEY_GIFTS = {
    "x_y": [
        ("hm01", "parfum_palace", [], "Received HM01 at Parfum Palace"),
        ("old_rod", "ambrette_town", [], "From the Fisherman in the Ambrette Aquarium"),
        ("tm94", "ambrette_town", [], "TM94 Rock Smash, from a girl outside the Ambrette Aquarium"),
        ("hm04", "cyllage_city", ["badge:cliff"], "Received HM04 in Cyllage City"),
        ("mega_ring", "tower_of_mastery", ["badge:rumble"], "The Mega Ring, from Gurkinn at the Tower of Mastery"),
        ("hm03", "shalour_city", ["badge:rumble"], "Received HM03 in Shalour City"),
        ("good_rod", "coumarine_city", ["badge:rumble"], "From a Fisherman at Coumarine's marina"),
        ("hm02", "coumarine_city", ["badge:plant"], "Received HM02 in Coumarine City"),
        ("super_rod", "route_16", ["badge:fairy"], "From a Fisherman in Route 16's Fishing Shack"),
        ("hm05", "route_19", ["boss:lysandre_hq_2"], "Received HM05 on Route 19"),
        ("poke_flute", "parfum_palace", [], "The Poké Flute, at Parfum Palace (wakes the Route 7 Snorlax)"),
    ],
    "omega_ruby_alpha_sapphire": [
        ("hm01", "rustboro_city", ["badge:stone"], "Received HM01 in Rustboro City"),
        ("old_rod", "dewford_town", ["badge:stone"], "From the Fisherman east of the Dewford Gym"),
        ("hm06", "mauville_city", ["badge:dynamo"], "Received HM06 in Mauville City"),
        ("hm04", "route_112", ["badge:dynamo"], "Received HM04 on Route 112"),
        ("go_goggles", "lavaridge_town", ["badge:heat"], "The Go-Goggles, from the rival in Lavaridge Town"),
        ("hm03", "petalburg_city", ["badge:balance"], "Received HM03 in Petalburg City"),
        ("good_rod", "route_118", ["badge:balance"], "From a Fisherman on Route 118's eastern shore"),
        ("devon_scope", "route_120", ["badge:balance"], "The Devon Scope, from Steven on Route 120"),
        ("hm02", "route_119", ["badge:balance"], "Received HM02 on Route 119"),
        ("super_rod", "mossdeep_city", ["badge:feather"], "From the Fisherman east of the Mossdeep Gym"),
        ("hm07", "mossdeep_city", ["badge:mind"], "Received HM07 in Mossdeep City"),
        ("mega_bracelet", "southern_island", ["badge:balance"], "The Mega Bracelet, from Steven at Southern Island"),
        ("eon_flute", "sootopolis_city", ["boss:leader_seafloor_cavern"], "The Eon Flute, from Steven once Groudon or Kyogre is dealt with (soaring in the sky, Mirage spots)"),
        ("hm05", "sootopolis_city", ["badge:rain"], "Received HM05 in the Sootopolis Gym"),
        ("basement_key", "new_mauville", ["badge:dynamo"], "The Basement Key, from Wattson"),
    ],
}

KEY_ITEM_UNLOCKS = {
    "old_rod": "Fishing (Old Rod tables)", "good_rod": "Fishing (Good Rod tables)", "super_rod": "Fishing (Super Rod tables)",
    "eon_flute": "Soaring in the sky and the Mirage spots", "devon_scope": "The invisible Kecleon", "poke_flute": "The sleeping Snorlax on Route 7",
    "mega_ring": "Mega Evolution", "mega_bracelet": "Mega Evolution", "go_goggles": "The Route 111 desert",
    "tm94": "Rock Smash (a reusable TM in X and Y)",
}

# --------------------------------------------------------------------- places
# (id, name, kind, PokeAPI locations, Bulbapedia page or None, requires, postgame).

X_EARLY = ["badge:bug"]
PLACES = {
    "x_y": [
        ("vaniville_town", "Vaniville Town", "town", [], "Vaniville Town", [], False),
        ("route_1", "Route 1", "route", [], "Kalos Route 1", [], False),
        ("aquacorde_town", "Aquacorde Town", "town", ["aquacorde-town"], "Aquacorde Town", [], False),
        ("route_2", "Route 2", "route", ["kalos-route-2"], "Kalos Route 2", [], False),
        ("santalune_forest", "Santalune Forest", "forest", ["santalune-forest"], "Santalune Forest", [], False),
        ("route_3", "Route 3", "route", ["kalos-route-3"], "Kalos Route 3", [], False),
        ("santalune_city", "Santalune City", "city", [], "Santalune City", [], False),
        ("route_22", "Route 22", "route", ["kalos-route-22"], "Kalos Route 22", [], False),
        ("route_4", "Route 4", "route", ["kalos-route-4"], "Kalos Route 4", X_EARLY, False),
        ("lumiose_city", "Lumiose City", "city", ["lumiose-city"], "Lumiose City", X_EARLY, False),
        ("route_5", "Route 5", "route", ["kalos-route-5"], "Kalos Route 5", X_EARLY, False),
        ("camphrier_town", "Camphrier Town", "town", [], "Camphrier Town", X_EARLY, False),
        ("route_6", "Route 6", "route", ["kalos-route-6"], "Kalos Route 6", X_EARLY, False),
        ("parfum_palace", "Parfum Palace", "building", ["parfum-palace"], "Parfum Palace", X_EARLY, False),
        ("route_7", "Route 7", "route", ["kalos-route-7"], "Kalos Route 7", X_EARLY, False),
        ("connecting_cave", "Connecting Cave", "cave", ["connecting-cave"], "Connecting Cave", X_EARLY, False),
        ("route_8", "Route 8", "route", ["kalos-route-8"], "Kalos Route 8", X_EARLY, False),
        ("ambrette_town", "Ambrette Town", "town", ["ambrette-town"], "Ambrette Town", X_EARLY, False),
        ("route_9", "Route 9", "route", ["kalos-route-9"], "Kalos Route 9", X_EARLY, False),
        ("glittering_cave", "Glittering Cave", "cave", ["glittering-cave"], "Glittering Cave", X_EARLY, False),
        ("cyllage_city", "Cyllage City", "city", ["cyllage-city"], "Cyllage City", X_EARLY, False),
        ("route_10", "Route 10", "route", ["kalos-route-10"], "Kalos Route 10", ["badge:cliff"], False),
        ("geosenge_town", "Geosenge Town", "town", [], "Geosenge Town", ["badge:cliff"], False),
        ("route_11", "Route 11", "route", ["kalos-route-11"], "Kalos Route 11", ["badge:cliff"], False),
        ("reflection_cave", "Reflection Cave", "cave", ["reflection-cave"], "Reflection Cave", ["badge:cliff"], False),
        ("shalour_city", "Shalour City", "city", ["shalour-city"], "Shalour City", ["badge:cliff"], False),
        ("tower_of_mastery", "Tower of Mastery", "building", ["tower-of-mastery"], "Tower of Mastery", ["badge:cliff"], False),
        ("route_12", "Route 12", "route", ["kalos-route-12"], "Kalos Route 12", ["badge:rumble"], False),
        ("azure_bay", "Azure Bay", "sea", ["azure-bay"], "Azure Bay", ["badge:rumble", "field_move:surf"], False),
        ("coumarine_city", "Coumarine City", "city", ["coumarine-city"], "Coumarine City", ["badge:rumble"], False),
        ("route_13", "Route 13", "route", ["kalos-route-13"], "Kalos Route 13", ["badge:plant"], False),
        ("kalos_power_plant", "Kalos Power Plant", "building", [], "Kalos Power Plant", ["badge:plant"], False),
        ("route_14", "Route 14", "route", ["kalos-route-14"], "Kalos Route 14", ["badge:voltage"], False),
        ("laverre_city", "Laverre City", "city", ["laverre-city"], "Laverre City", ["badge:voltage"], False),
        ("poke_ball_factory", "Poké Ball Factory", "building", [], "Poké Ball Factory", ["badge:fairy"], False),
        ("route_15", "Route 15", "route", ["kalos-route-15"], "Kalos Route 15", ["badge:fairy"], False),
        ("lost_hotel", "Lost Hotel", "building", ["lost-hotel"], "Lost Hotel", ["badge:fairy"], False),
        ("dendemille_town", "Dendemille Town", "town", [], "Dendemille Town", ["badge:fairy"], False),
        ("route_16", "Route 16", "route", ["kalos-route-16"], "Kalos Route 16", ["badge:fairy"], False),
        ("frost_cavern", "Frost Cavern", "cave", ["frost-cavern"], "Frost Cavern", ["badge:fairy"], False),
        ("route_17", "Route 17", "route", ["kalos-route-17"], "Kalos Route 17", ["badge:fairy"], False),
        ("anistar_city", "Anistar City", "city", [], "Anistar City", ["badge:fairy"], False),
        ("lysandre_labs", "Lysandre Labs", "building", [], "Lysandre Labs", ["badge:psychic"], False),
        ("team_flare_secret_hq", "Team Flare Secret HQ", "building", ["team-flare-secret-hq"], "Team Flare Secret HQ", ["badge:psychic"], False),
        ("route_18", "Route 18", "route", ["kalos-route-18"], "Kalos Route 18", ["boss:lysandre_hq_2"], False),
        ("couriway_town", "Couriway Town", "town", ["couriway-town"], "Couriway Town", ["boss:lysandre_hq_2"], False),
        ("route_19", "Route 19", "route", ["kalos-route-19"], "Kalos Route 19", ["boss:lysandre_hq_2"], False),
        ("snowbelle_city", "Snowbelle City", "city", [], "Snowbelle City", ["boss:lysandre_hq_2"], False),
        ("route_20", "Route 20", "forest", ["kalos-route-20"], "Kalos Route 20", ["boss:lysandre_hq_2"], False),
        ("pokemon_village", "Pokémon Village", "town", ["pokemon-village"], "Pokémon Village", ["boss:lysandre_hq_2"], False),
        ("route_21", "Route 21", "route", ["kalos-route-21"], "Kalos Route 21", ["badge:iceberg"], False),
        ("victory_road", "Victory Road", "cave", ["kalos-victory-road"], "Victory Road (Kalos)", ["badge:iceberg"], False),
        ("pokemon_league", "Pokémon League", "building", [], "Pokémon League (Kalos)", ["badge:iceberg"], False),
        ("kiloude_city", "Kiloude City", "city", [], "Kiloude City", POST, True),
        ("terminus_cave", "Terminus Cave", "cave", ["terminus-cave"], "Terminus Cave", POST, True),
        ("unknown_dungeon", "Unknown Dungeon", "cave", ["unknown-dungeon"], "Unknown Dungeon", POST + ["field_move:surf"], True),
        ("sea_spirits_den", "Sea Spirit's Den", "cave", ["sea-spirits-den"], "Sea Spirit's Den", POST + ["field_move:surf"], True),
        ("friend_safari", "Friend Safari", "safari", [], "Friend Safari", POST, True),
    ],
    "omega_ruby_alpha_sapphire": [
        ("littleroot_town", "Littleroot Town", "town", [], "Littleroot Town", [], False),
        ("route_101", "Route 101", "route", ["hoenn-route-101"], "Hoenn Route 101", [], False),
        ("oldale_town", "Oldale Town", "town", [], "Oldale Town", [], False),
        ("route_103", "Route 103", "route", ["hoenn-route-103"], "Hoenn Route 103", [], False),
        ("route_102", "Route 102", "route", ["hoenn-route-102"], "Hoenn Route 102", [], False),
        ("petalburg_city", "Petalburg City", "city", ["petalburg-city"], "Petalburg City", [], False),
        ("route_104", "Route 104", "route", ["hoenn-route-104"], "Hoenn Route 104", [], False),
        ("petalburg_woods", "Petalburg Woods", "forest", ["petalburg-woods"], "Petalburg Woods", [], False),
        ("rustboro_city", "Rustboro City", "city", ["rustboro-city"], "Rustboro City", [], False),
        ("route_116", "Route 116", "route", ["hoenn-route-116"], "Hoenn Route 116", ["badge:stone"], False),
        ("rusturf_tunnel", "Rusturf Tunnel", "cave", ["rusturf-tunnel"], "Rusturf Tunnel", ["badge:stone"], False),
        ("route_105", "Route 105", "sea", ["hoenn-route-105"], "Hoenn Route 105", ["badge:stone"], False),
        ("route_106", "Route 106", "sea", ["hoenn-route-106"], "Hoenn Route 106", ["badge:stone"], False),
        ("dewford_town", "Dewford Town", "town", ["dewford-town"], "Dewford Town", ["badge:stone"], False),
        ("granite_cave", "Granite Cave", "cave", ["granite-cave"], "Granite Cave", ["badge:stone"], False),
        ("route_107", "Route 107", "sea", ["hoenn-route-107"], "Hoenn Route 107", ["badge:knuckle"], False),
        ("route_108", "Route 108", "sea", ["hoenn-route-108"], "Hoenn Route 108", ["badge:knuckle"], False),
        ("route_109", "Route 109", "sea", ["hoenn-route-109"], "Hoenn Route 109", ["badge:knuckle"], False),
        ("slateport_city", "Slateport City", "city", ["slateport-city"], "Slateport City", ["badge:knuckle"], False),
        ("route_110", "Route 110", "route", ["hoenn-route-110"], "Hoenn Route 110", ["badge:knuckle"], False),
        ("mauville_city", "Mauville City", "city", ["mauville-city"], "Mauville City", ["badge:knuckle"], False),
        ("route_117", "Route 117", "route", ["hoenn-route-117"], "Hoenn Route 117", ["badge:knuckle"], False),
        ("verdanturf_town", "Verdanturf Town", "town", ["verdanturf-town"], "Verdanturf Town", ["badge:knuckle"], False),
        ("route_111", "Route 111", "route", ["hoenn-route-111"], "Hoenn Route 111", ["badge:dynamo"], False),
        ("route_112", "Route 112", "route", ["hoenn-route-112"], "Hoenn Route 112", ["badge:dynamo"], False),
        ("fiery_path", "Fiery Path", "cave", ["fiery-path"], "Fiery Path", ["badge:dynamo"], False),
        ("route_113", "Route 113", "route", ["hoenn-route-113"], "Hoenn Route 113", ["badge:dynamo"], False),
        ("fallarbor_town", "Fallarbor Town", "town", ["fallarbor-town"], "Fallarbor Town", ["badge:dynamo"], False),
        ("route_114", "Route 114", "route", ["hoenn-route-114"], "Hoenn Route 114", ["badge:dynamo"], False),
        ("meteor_falls", "Meteor Falls", "cave", ["meteor-falls"], "Meteor Falls", ["badge:dynamo"], False),
        ("route_115", "Route 115", "route", ["hoenn-route-115"], "Hoenn Route 115", ["badge:dynamo"], False),
        ("mt_chimney", "Mt. Chimney", "cave", ["mt-chimney"], "Mt. Chimney", ["badge:dynamo"], False),
        ("jagged_pass", "Jagged Pass", "route", ["jagged-pass"], "Jagged Pass", ["badge:dynamo"], False),
        ("lavaridge_town", "Lavaridge Town", "town", ["lavaridge-town"], "Lavaridge Town", ["badge:dynamo"], False),
        ("route_118", "Route 118", "route", ["hoenn-route-118"], "Hoenn Route 118", ["badge:balance"], False),
        ("southern_island", "Southern Island", "event", ["southern-island"], "Southern Island", ["badge:balance"], False),
        ("route_119", "Route 119", "route", ["hoenn-route-119"], "Hoenn Route 119", ["badge:balance", "field_move:surf"], False),
        ("fortree_city", "Fortree City", "city", ["fortree-city"], "Fortree City", ["badge:balance", "field_move:surf"], False),
        ("route_120", "Route 120", "route", ["hoenn-route-120"], "Hoenn Route 120", ["badge:feather"], False),
        ("route_121", "Route 121", "route", ["hoenn-route-121"], "Hoenn Route 121", ["badge:feather"], False),
        ("safari_zone", "Safari Zone", "safari", ["hoenn-safari-zone"], "Hoenn Safari Zone", ["badge:feather"], False),
        ("route_122", "Route 122", "sea", ["hoenn-route-122"], "Hoenn Route 122", ["badge:feather", "field_move:surf"], False),
        ("mt_pyre", "Mt. Pyre", "cave", ["mt-pyre"], "Mt. Pyre", ["badge:feather", "field_move:surf"], False),
        ("route_123", "Route 123", "route", ["hoenn-route-123"], "Hoenn Route 123", ["badge:feather"], False),
        ("lilycove_city", "Lilycove City", "city", ["lilycove-city"], "Lilycove City", ["badge:feather"], False),
        ("team_hideout", "Team Magma or Aqua Hideout", "building", ["team-magma-hideout", "team-aqua-hideout"], None,
         ["badge:feather"], False),
        ("route_124", "Route 124", "sea", ["hoenn-route-124"], "Hoenn Route 124", ["badge:feather", "field_move:surf"], False),
        ("mossdeep_city", "Mossdeep City", "city", ["mossdeep-city"], "Mossdeep City", ["badge:feather", "field_move:surf"], False),
        ("route_125", "Route 125", "sea", ["hoenn-route-125"], "Hoenn Route 125", ["badge:feather", "field_move:surf"], False),
        ("shoal_cave", "Shoal Cave", "cave", ["shoal-cave"], "Shoal Cave", ["badge:feather", "field_move:surf"], False),
        ("route_127", "Route 127", "sea", ["hoenn-route-127"], "Hoenn Route 127", ["badge:mind", "field_move:surf"], False),
        ("route_128", "Route 128", "sea", ["hoenn-route-128"], "Hoenn Route 128", ["badge:mind", "field_move:surf"], False),
        ("seafloor_cavern", "Seafloor Cavern", "cave", ["seafloor-cavern"], "Seafloor Cavern",
         ["badge:mind", "field_move:dive", "field_move:strength", "field_move:rock_smash"], False),
        ("route_126", "Route 126", "sea", ["hoenn-route-126"], "Hoenn Route 126", ["badge:mind", "field_move:surf"], False),
        ("sootopolis_city", "Sootopolis City", "city", ["sootopolis-city"], "Sootopolis City", ["badge:mind", "field_move:dive"], False),
        ("cave_of_origin", "Cave of Origin", "cave", ["cave-of-origin"], "Cave of Origin", ["badge:mind", "field_move:dive"], False),
        ("route_129", "Route 129", "sea", ["hoenn-route-129"], "Hoenn Route 129", ["badge:mind", "field_move:surf"], False),
        ("route_130", "Route 130", "sea", ["hoenn-route-130"], "Hoenn Route 130", ["badge:mind", "field_move:surf"], False),
        ("route_131", "Route 131", "sea", ["hoenn-route-131"], "Hoenn Route 131", ["badge:mind", "field_move:surf"], False),
        ("pacifidlog_town", "Pacifidlog Town", "town", ["pacifidlog-town"], "Pacifidlog Town", ["badge:mind", "field_move:surf"], False),
        ("route_132", "Route 132", "sea", ["hoenn-route-132"], "Hoenn Route 132", ["badge:mind", "field_move:surf"], False),
        ("route_133", "Route 133", "sea", ["hoenn-route-133"], "Hoenn Route 133", ["badge:mind", "field_move:surf"], False),
        ("route_134", "Route 134", "sea", ["hoenn-route-134"], "Hoenn Route 134", ["badge:mind", "field_move:surf"], False),
        ("sealed_chamber", "Sealed Chamber", "cave", ["sealed-chamber"], "Sealed Chamber", ["badge:mind", "field_move:dive"], False),
        ("new_mauville", "New Mauville", "building", ["new-mauville"], "New Mauville", ["field_move:surf", "item:basement_key"], False),
        ("scorched_slab", "Scorched Slab", "cave", ["scorched-slab"], "Scorched Slab", ["badge:feather", "field_move:surf"], False),
        ("sea_mauville", "Sea Mauville", "building", ["sea-mauville"], "Sea Mauville", ["badge:balance", "field_move:surf"], False),
        ("ever_grande_city", "Ever Grande City", "city", ["ever-grande-city"], "Ever Grande City",
         ["badge:rain", "field_move:surf", "field_move:waterfall"], False),
        ("victory_road", "Victory Road", "cave", ["hoenn-victory-road"], "Victory Road (Hoenn)",
         ["badge:rain", "field_move:surf", "field_move:waterfall", "field_move:strength", "field_move:rock_smash"], False),
        ("pokemon_league", "Pokémon League", "building", ["hoenn-pokemon-league"], None, ["badge:rain", "field_move:waterfall"], False),
        ("desert_ruins", "Desert Ruins", "cave", ["desert-ruins"], "Desert Ruins", ["flag:regis_unlocked", "item:go_goggles", "field_move:rock_smash"], False),
        ("island_cave", "Island Cave", "cave", ["island-cave"], "Island Cave", ["flag:regis_unlocked", "field_move:surf"], False),
        ("ancient_tomb", "Ancient Tomb", "cave", ["ancient-tomb"], "Ancient Tomb", ["flag:regis_unlocked", "field_move:surf"], False),
        ("soaring_in_the_sky", "Soaring in the sky", "event", ["soaring-in-the-sky"], "Soaring in the sky", ["item:eon_flute"], False),
        ("mirage_island", "Mirage Island", "event", ["mirage-spot-island"], "Mirage Island", ["item:eon_flute"], False),
        ("mirage_forest", "Mirage Forest", "event", ["mirage-spot-forest"], "Mirage Forest", ["item:eon_flute"], False),
        ("mirage_cave", "Mirage Cave", "event", ["mirage-spot-cave"], "Mirage Caves", ["item:eon_flute"], False),
        ("mirage_mountain", "Mirage Mountain", "event", ["mirage-spot-mountain"], "Mirage Mountains", ["item:eon_flute"], False),
        ("battle_resort", "Battle Resort", "city", ["battle-resort"], "Battle Resort", POST, True),
        ("sky_pillar", "Sky Pillar", "building", ["sky-pillar"], "Sky Pillar", POST, True),
        ("mossdeep_space_center", "Mossdeep Space Center", "building", ["mossdeep-space-center"], "Mossdeep Space Center", POST, True),
        ("trackless_forest", "Trackless Forest", "event", ["trackless-forest"], "Trackless Forest", DELTA + ["item:eon_flute"], True),
        ("pathless_plain", "Pathless Plain", "event", ["pathless-plain"], "Pathless Plain", DELTA + ["item:eon_flute"], True),
        ("nameless_cavern", "Nameless Cavern", "event", ["nameless-cavern"], "Nameless Cavern", DELTA + ["item:eon_flute"], True),
        ("fabled_cave", "Fabled Cave", "event", ["fabled-cave"], "Fabled Cave", DELTA + ["item:eon_flute"], True),
        ("gnarled_den", "Gnarled Den", "event", ["gnarled-den"], "Gnarled Den", DELTA + ["item:eon_flute"], True),
        ("crescent_isle", "Crescent Isle", "event", ["crescent-isle"], "Crescent Isle", DELTA + ["item:eon_flute"], True),
    ],
}

# Bulbapedia pages for places whose own page the PLACES row leaves out: the version's team's hideout.
PLACE_PAGES = {("omega_ruby", "team_hideout"): "Team Magma Hideout", ("alpha_sapphire", "team_hideout"): "Team Aqua Hideout",
               ("omega_ruby", "pokemon_league"): None, ("alpha_sapphire", "pokemon_league"): None}
PLACE_NAMES = {("omega_ruby", "team_hideout"): "Team Magma Hideout", ("alpha_sapphire", "team_hideout"): "Team Aqua Hideout"}

# Places whose wild tables or specials only one version has.
VERSION_PLACES = {}

# --------------------------------------------------------------------- bosses
# (id, name, kind, place, nzsav ids, options). nzsav names nuzlocke.app's league section(s): one per
# version where they differ (the first version first), and per starter through the section's
# starter tags. ``bp`` lists the Bulbapedia pages whose {{Party}} blocks are the second source (a
# double battle's team may be two parties). Options: badge, optional, postgame, rematch, double,
# notes, names (by player id: the rival is the other character), after (a boss id: this one's timeline
# stop follows that boss rather than its place's first visit, for a gym in a city you pass early or a
# postgame fight).

def _rival(player_names):
    return {"by_player": player_names}


BOSSES = {
    "x_y": [
        ("shauna_aquacorde", "Shauna (Aquacorde Town)", "rival", "aquacorde_town", ["sh1"], {"bp": ["Shauna"]}),
        ("sycamore_lab", "Professor Sycamore", "mini_boss", "lumiose_city", ["sy1"], {"bp": ["Professor Sycamore"],
            "notes": "At his lab in Lumiose City; afterwards he gives you one of Bulbasaur, Charmander or Squirtle."}),
        ("viola", "Viola", "gym_leader", "santalune_city", ["1"], {"badge": "bug", "bp": ["Viola"]}),
        ("tierno_route_5", "Tierno (Route 5)", "rival", "route_5", ["ti1"], {"bp": ["Tierno"]}),
        ("trevor_tierno_route_7", "Trevor and Tierno (Route 7)", "rival", "route_7", ["tnt"], {"bp": ["Trevor", "Tierno"], "double": True,
            "notes": "A Multi Battle beside Shauna."}),
        ("grant", "Grant", "gym_leader", "cyllage_city", ["2"], {"badge": "cliff", "bp": ["Grant"]}),
        ("korrina_geosenge", "Korrina (Geosenge Town)", "mini_boss", "geosenge_town", ["3a"], {"bp": ["Korrina"], "optional": True,
            "notes": "She challenges you on roller skates, one Lucario after another."}),
        ("rival_tower_of_mastery", "Rival (Tower of Mastery)", "rival", "tower_of_mastery", ["se1"], {"bp": ["Serena (game)"],
            "names": {"calem": "Serena (Tower of Mastery)", "serena": "Calem (Tower of Mastery)"}}),
        ("korrina", "Korrina", "gym_leader", "shalour_city", ["3"], {"badge": "rumble", "bp": ["Korrina"]}),
        ("korrina_tower", "Korrina (Tower of Mastery)", "mini_boss", "tower_of_mastery", ["3b"], {"bp": ["Korrina"],
            "notes": "Her Mega Lucario, after the gym; then she gives you a Lucario."}),
        ("rival_coumarine", "Rival (Coumarine City)", "rival", "coumarine_city", ["se2"], {"bp": ["Serena (game)"],
            "names": {"calem": "Serena (Coumarine City)", "serena": "Calem (Coumarine City)"}}),
        ("ramos", "Ramos", "gym_leader", "coumarine_city", ["4"], {"badge": "plant", "bp": ["Ramos"]}),
        ("aliana_power_plant", "Aliana (Kalos Power Plant)", "evil_team", "kalos_power_plant", ["al1"], {"bp": ["Aliana"]}),
        ("clemont", "Clemont", "gym_leader", "lumiose_city", ["5"], {"badge": "voltage", "bp": ["Clemont"],
            "after": "aliana_power_plant"}),
        ("rival_route_14", "Rival (Route 14)", "rival", "route_14", ["se3"], {"bp": ["Serena (game)"],
            "names": {"calem": "Serena (Route 14)", "serena": "Calem (Route 14)"}}),
        ("valerie", "Valerie", "gym_leader", "laverre_city", ["6"], {"badge": "fairy", "bp": ["Valerie"]}),
        ("celosia_bryony_factory", "Celosia and Bryony (Poké Ball Factory)", "evil_team", "poke_ball_factory", ["cnb"],
            {"bp": ["Celosia", "Bryony"], "double": True, "notes": "A Multi Battle beside your rival."}),
        ("mable_frost_cavern", "Mable (Frost Cavern)", "evil_team", "frost_cavern", ["m1"], {"bp": ["Mable"]}),
        ("rival_anistar", "Rival (Anistar City)", "rival", "anistar_city", ["se4"], {"bp": ["Serena (game)"],
            "names": {"calem": "Serena (Anistar City)", "serena": "Calem (Anistar City)"}}),
        ("olympia", "Olympia", "gym_leader", "anistar_city", ["7"], {"badge": "psychic", "bp": ["Olympia"]}),
        ("aliana_labs", "Aliana (Lysandre Labs)", "evil_team", "lysandre_labs", ["al2"], {"bp": ["Aliana"], "optional": True}),
        ("celosia_labs", "Celosia (Lysandre Labs)", "evil_team", "lysandre_labs", ["c"], {"bp": ["Celosia"], "optional": True}),
        ("bryony_labs", "Bryony (Lysandre Labs)", "evil_team", "lysandre_labs", ["b"], {"bp": ["Bryony"], "optional": True}),
        ("mable_labs", "Mable (Lysandre Labs)", "evil_team", "lysandre_labs", ["m2"], {"bp": ["Mable"],
            "notes": "She gives the Elevator Key after the battle."}),
        ("xerosic", "Xerosic", "evil_team", "lysandre_labs", ["x"], {"bp": ["Xerosic"]}),
        ("lysandre_labs", "Lysandre (Lysandre Labs)", "evil_team", "lysandre_labs", ["l1"], {"bp": ["Lysandre"]}),
        ("lysandre_hq", "Lysandre (Team Flare Secret HQ)", "evil_team", "team_flare_secret_hq", ["l2"], {"bp": ["Lysandre"]}),
        ("lysandre_hq_2", "Lysandre (after the legendary)", "evil_team", "team_flare_secret_hq", ["l3"], {"bp": ["Lysandre"],
            "notes": "Right after you catch Xerneas or Yveltal; his Gyarados Mega Evolves."}),
        ("sycamore_couriway", "Professor Sycamore (Couriway Town)", "mini_boss", "couriway_town", ["sy2"], {"bp": ["Professor Sycamore"],
            "optional": True}),
        ("shauna_route_19", "Shauna (Route 19)", "rival", "route_19", ["sh2"], {"bp": ["Shauna"], "optional": True}),
        ("tierno_route_19", "Tierno (Route 19)", "rival", "route_19", ["ti2"], {"bp": ["Tierno"], "optional": True}),
        ("trevor_route_19", "Trevor (Route 19)", "rival", "route_19", ["trv"], {"bp": ["Trevor"], "optional": True}),
        ("wulfric", "Wulfric", "gym_leader", "snowbelle_city", ["8"], {"badge": "iceberg", "bp": ["Wulfric"]}),
        ("rival_victory_road", "Rival (Victory Road)", "rival", "victory_road", ["se5"], {"bp": ["Serena (game)"],
            "names": {"calem": "Serena (Victory Road)", "serena": "Calem (Victory Road)"}}),
        ("malva", "Malva", "elite_four", "pokemon_league", ["e1"], {"bp": ["Malva"]}),
        ("siebold", "Siebold", "elite_four", "pokemon_league", ["e2"], {"bp": ["Siebold"]}),
        ("wikstrom", "Wikstrom", "elite_four", "pokemon_league", ["e3"], {"bp": ["Wikstrom"]}),
        ("drasna", "Drasna", "elite_four", "pokemon_league", ["e4"], {"bp": ["Drasna"]}),
        ("diantha", "Diantha", "champion", "pokemon_league", ["c1"], {"bp": ["Diantha"]}),
        ("az", "AZ", "mini_boss", "lumiose_city", ["c2"], {"bp": ["AZ"], "optional": True, "postgame": True, "after": "diantha",
            "notes": "After the Hall of Fame, in Lumiose City, at the end of the credits."}),
    ],
    "omega_ruby_alpha_sapphire": [
        ("rival_route_103", "Rival (Route 103)", "rival", "route_103", ["r1"], {"bp": ["Brendan (game)"],
            "names": {"brendan": "May (Route 103)", "may": "Brendan (Route 103)"}}),
        ("roxanne", "Roxanne", "gym_leader", "rustboro_city", ["1"], {"badge": "stone", "bp": ["Roxanne"]}),
        ("brawly", "Brawly", "gym_leader", "dewford_town", ["2"], {"badge": "knuckle", "bp": ["Brawly"]}),
        ("rival_route_110", "Rival (Route 110)", "rival", "route_110", ["r2"], {"bp": ["Brendan (game)"],
            "names": {"brendan": "May (Route 110)", "may": "Brendan (Route 110)"}}),
        ("wally_mauville", "Wally (Mauville City)", "rival", "mauville_city", ["w1"], {"bp": ["Wally"]}),
        ("wattson", "Wattson", "gym_leader", "mauville_city", ["3"], {"badge": "dynamo", "bp": ["Wattson"]}),
        ("admin_meteor_falls", "Tabitha or Shelly, and a grunt (Meteor Falls)", "evil_team", "meteor_falls", ["ruby1", "saph1"],
            {"bp": ["Tabitha", "Shelly"], "double": True, "names": {"omega_ruby": "Tabitha and a grunt (Meteor Falls)",
                                                                    "alpha_sapphire": "Shelly and a grunt (Meteor Falls)"},
             "notes": "A Multi Battle beside your rival; nuzlocke.app lists the admin's and the grunt's Pokémon as one team."}),
        ("admin_mt_chimney", "Tabitha or Shelly (Mt. Chimney)", "evil_team", "mt_chimney", ["ruby2", "saph2"], {"bp": ["Tabitha", "Shelly"],
            "names": {"omega_ruby": "Tabitha (Mt. Chimney)", "alpha_sapphire": "Shelly (Mt. Chimney)"}}),
        ("leader_mt_chimney", "Maxie or Archie (Mt. Chimney)", "evil_team", "mt_chimney", ["max1", "arc1"], {"bp": ["Maxie", "Archie"],
            "names": {"omega_ruby": "Maxie (Mt. Chimney)", "alpha_sapphire": "Archie (Mt. Chimney)"}}),
        ("flannery", "Flannery", "gym_leader", "lavaridge_town", ["4"], {"badge": "heat", "bp": ["Flannery"]}),
        ("norman", "Norman", "gym_leader", "petalburg_city", ["5"], {"badge": "balance", "bp": ["Norman"], "after": "flannery"}),
        ("admin_southern_island", "Courtney or Matt, and a grunt (Southern Island)", "evil_team", "southern_island", ["ruby3", "saph3"],
            {"bp": ["Courtney", "Matt"], "double": True, "names": {"omega_ruby": "Courtney and a grunt (Southern Island)",
                                                                   "alpha_sapphire": "Matt and a grunt (Southern Island)"},
             "notes": "A Multi Battle beside Steven."}),
        ("admin_weather_institute", "Tabitha or Shelly (Weather Institute)", "evil_team", "route_119", ["ruby4", "saph4"],
            {"bp": ["Tabitha", "Shelly"], "names": {"omega_ruby": "Tabitha (Weather Institute)", "alpha_sapphire": "Shelly (Weather Institute)"}}),
        ("rival_route_119", "Rival (Route 119)", "rival", "route_119", ["r3"], {"bp": ["Brendan (game)"],
            "names": {"brendan": "May (Route 119)", "may": "Brendan (Route 119)"}}),
        ("aarune", "Aarune", "mini_boss", "fortree_city", ["aarune"], {"bp": ["Aarune"], "optional": True,
            "notes": "The Secret Base guild leader, in Fortree City."}),
        ("winona", "Winona", "gym_leader", "fortree_city", ["6"], {"badge": "feather", "bp": ["Winona"]}),
        ("admin_mt_pyre", "Courtney or Matt (Mt. Pyre)", "evil_team", "mt_pyre", ["ruby5", "saph5"], {"bp": ["Courtney", "Matt"],
            "names": {"omega_ruby": "Courtney (Mt. Pyre)", "alpha_sapphire": "Matt (Mt. Pyre)"}}),
        ("rival_lilycove", "Rival (Lilycove City)", "rival", "lilycove_city", ["r4"], {"bp": ["Brendan (game)"],
            "names": {"brendan": "May (Lilycove City)", "may": "Brendan (Lilycove City)"}}),
        ("admin_hideout", "Courtney or Matt (Team Hideout)", "evil_team", "team_hideout", ["ruby6", "saph6"], {"bp": ["Courtney", "Matt"],
            "names": {"omega_ruby": "Courtney (Team Magma Hideout)", "alpha_sapphire": "Matt (Team Aqua Hideout)"}}),
        ("tate_and_liza", "Tate and Liza", "gym_leader", "mossdeep_city", ["7"], {"badge": "mind", "bp": ["Tate and Liza"], "double": True}),
        ("leader_seafloor_cavern", "Maxie or Archie (Seafloor Cavern)", "evil_team", "seafloor_cavern", ["max2", "arc2"],
            {"bp": ["Maxie", "Archie"], "names": {"omega_ruby": "Maxie (Seafloor Cavern)", "alpha_sapphire": "Archie (Seafloor Cavern)"}}),
        ("wallace", "Wallace", "gym_leader", "sootopolis_city", ["8"], {"badge": "rain", "bp": ["Wallace"]}),
        ("wally_victory_road", "Wally (Victory Road)", "rival", "victory_road", ["w2"], {"bp": ["Wally"]}),
        ("sidney", "Sidney", "elite_four", "pokemon_league", ["e1"], {"bp": ["Sidney"]}),
        ("phoebe", "Phoebe", "elite_four", "pokemon_league", ["e2"], {"bp": ["Phoebe"]}),
        ("glacia", "Glacia", "elite_four", "pokemon_league", ["e3"], {"bp": ["Glacia"]}),
        ("drake", "Drake", "elite_four", "pokemon_league", ["e4"], {"bp": ["Drake"]}),
        ("steven", "Steven", "champion", "pokemon_league", ["c"], {"bp": ["Steven Stone"]}),
        ("zinnia_granite_cave", "Zinnia (Granite Cave)", "mini_boss", "granite_cave", ["z1"], {"bp": ["Zinnia"], "postgame": True, "after": "steven",
            "notes": "The Delta Episode."}),
        ("zinnia_sky_pillar", "Zinnia (Sky Pillar)", "mini_boss", "sky_pillar", ["z2"], {"bp": ["Zinnia"], "postgame": True,
            "notes": "The Delta Episode, before Rayquaza."}),
    ],
}

EVIL_TEAM = {"x": "Team Flare", "y": "Team Flare", "omega_ruby": "Team Magma", "alpha_sapphire": "Team Aqua"}

# --------------------------------------------------------------------- specials
# Gifts and statics PokeAPI lists: key (PokeAPI method, species, PokeAPI area or None) → (id, name,
# requires, options) or None to leave out. Options: choice_group, legendary, event_only, type,
# versions (the games that have it), notes.

SPECIAL = {
    "x_y": {
        ("gift", "chespin"): ("starter", "Starter", [], {"type": "starter", "choice_group": "starter",
            "notes": "From Tierno, Shauna and Trevor in Aquacorde Town: Chespin, Fennekin or Froakie (Lv5)."}),
        ("gift", "bulbasaur"): ("kanto_starter", "Kanto starter", ["badge:bug"], {"choice_group": "kanto_starter",
            "notes": "Professor Sycamore gives one of Bulbasaur, Charmander or Squirtle (Lv10, holding its Mega Stone's partner: Venusaurite, Charizardite X or Y, or Blastoisinite comes later) after his battle in Lumiose City."}),
        ("gift", "lucario"): ("lucario", "Lucario", ["badge:rumble"], {"notes": "From Korrina at the Tower of Mastery (Lv32, holding the Lucarionite), after her Mega Lucario battle."}),
        ("gift", "lapras"): ("lapras", "Lapras", ["badge:rumble"], {"notes": "From a man at the Route 12 entrance (Lv30)."}),
        ("gift", "tyrunt"): ("fossil_glittering_cave", "Glittering Cave fossil", [], {"type": "fossil", "choice_group": "glittering_fossil",
            "notes": "In Glittering Cave you choose the Jaw Fossil (Tyrunt) or the Sail Fossil (Amaura); the Fossil Lab in Ambrette Town revives it at Lv20. The older Fossils are found with Rock Smash and are not modelled."}),
        ("gift", "amaura"): ("fossil_glittering_cave", "Glittering Cave fossil", [], {"type": "fossil", "choice_group": "glittering_fossil",
            "notes": "In Glittering Cave you choose the Jaw Fossil (Tyrunt) or the Sail Fossil (Amaura); the Fossil Lab in Ambrette Town revives it at Lv20. The older Fossils are found with Rock Smash and are not modelled."}),
        ("static", "snorlax"): ("snorlax", "Snorlax", ["item:poke_flute"], {"notes": "Asleep under the Route 7 bridge (Lv15); wake it with the Poké Flute from Parfum Palace."}),
        ("static", "xerneas"): ("cover_legendary", "Xerneas or Yveltal", ["boss:lysandre_hq"], {"legendary": True,
            "notes": "Xerneas in X, Yveltal in Y (Lv50), deep in Team Flare's Secret HQ. The battle repeats until it is caught."}),
        ("static", "yveltal"): ("cover_legendary", "Xerneas or Yveltal", ["boss:lysandre_hq"], {"legendary": True,
            "notes": "Xerneas in X, Yveltal in Y (Lv50), deep in Team Flare's Secret HQ. The battle repeats until it is caught."}),
        ("static", "zygarde-50"): ("zygarde", "Zygarde", POST, {"legendary": True, "notes": "Deep in Terminus Cave (Lv70), after the Hall of Fame."}),
        ("static", "mewtwo"): ("mewtwo", "Mewtwo", POST, {"legendary": True,
            "notes": "In the Unknown Dungeon behind the Pokémon Village (Lv70), after the Hall of Fame. It holds the Mewtwonite for your version."}),
        ("static", "articuno"): None, ("static", "zapdos"): None, ("static", "moltres"): None,  # the roaming bird, below
    },
    "omega_ruby_alpha_sapphire": {
        ("gift", "treecko"): None,  # Bulbapedia's Route 101 rows: the starter, below
        ("gift", "chikorita"): ("johto_starter", "Johto starter", POST, {"choice_group": "johto_starter",
            "notes": "From Professor Birch after the Hall of Fame, when you speak to Zinnia: Chikorita, Cyndaquil or Totodile (Lv5)."}),
        ("gift", "turtwig"): ("sinnoh_starter", "Sinnoh starter", DELTA, {"choice_group": "sinnoh_starter",
            "notes": "From Professor Birch after the second Hall of Fame: Turtwig, Chimchar or Piplup (Lv5)."}),
        ("gift", "snivy"): ("unova_starter", "Unova starter", DELTA, {"choice_group": "unova_starter",
            "notes": "From Professor Birch after the Delta Episode: Snivy, Tepig or Oshawott (Lv5)."}),
        ("gift", "pikachu"): ("cosplay_pikachu", "Cosplay Pikachu", ["badge:knuckle"], {
            "notes": "From the Contest Spectacular hall after your first contest (Lv20), whichever hall you enter first."}),
        ("gift", "beldum"): ("beldum", "Beldum", POST, {"notes": "Left in Steven's house in Mossdeep City after the Hall of Fame (Lv1, holding the Metagrossite)."}),
        ("gift", "castform"): ("castform", "Castform", ["badge:balance"], {"notes": "From a scientist at the Weather Institute on Route 119 (Lv30), after the admin battle there."}),
        ("gift", "camerupt"): ("battle_resort_gift", "Camerupt or Sharpedo", POST, {
            "notes": "In the Battle Resort, from Maxie's former grunt (Camerupt) or Archie's (Sharpedo) (Lv40, holding its Mega Stone)."}),
        ("gift", "sharpedo"): ("battle_resort_gift", "Camerupt or Sharpedo", POST, {
            "notes": "In the Battle Resort, from Maxie's former grunt (Camerupt) or Archie's (Sharpedo) (Lv40, holding its Mega Stone)."}),
        ("gift", "latias"): ("eon_pokemon", "Latios or Latias", ["badge:balance"], {"legendary": True,
            "notes": "Joins you at Southern Island during the story (Lv30, holding its Mega Stone): Latios in Omega Ruby, Latias in Alpha Sapphire."}),
        ("gift", "latios"): ("eon_pokemon", "Latios or Latias", ["badge:balance"], {"legendary": True,
            "notes": "Joins you at Southern Island during the story (Lv30, holding its Mega Stone): Latios in Omega Ruby, Latias in Alpha Sapphire."}),
        ("static", "latias"): ("eon_ticket", "Latias or Latios (Eon Ticket)", ["flag:event"], {"legendary": True, "event_only": True,
            "notes": "The other Eon Pokémon waits at Southern Island only with the Eon Ticket, a 2014-2015 event."}),
        ("static", "latios"): ("eon_ticket", "Latias or Latios (Eon Ticket)", ["flag:event"], {"legendary": True, "event_only": True,
            "notes": "The other Eon Pokémon waits at Southern Island only with the Eon Ticket, a 2014-2015 event."}),
        ("gift-egg", "togepi"): ("togepi_egg", "Togepi egg", ["badge:mind"], {"type": "egg",
            "notes": "From the old woman by the Lavaridge hot springs, after Groudon or Kyogre is dealt with; hatches at Lv1."}),
        ("gift-egg", "wynaut"): ("wynaut_egg", "Wynaut egg", ["badge:heat"], {"type": "egg",
            "notes": "From the old woman by the Lavaridge hot springs; hatches at Lv1."}),
        ("static", "voltorb"): ("new_mauville_voltorb", "Voltorb (New Mauville)", [], {"notes": "Three Voltorb lie on New Mauville's floor as items (Lv25); one counts."}),
        ("static", "electrode"): ("hideout_electrode", "Electrode (Team Hideout)", [], {"notes": "Two Electrode pose as items in the hideout (Lv40); one counts."}),
        ("devon-scope", "kecleon"): ("kecleon", "Kecleon", ["item:devon_scope"], {
            "notes": "Invisible Kecleon block Routes 119 and 120 and hide elsewhere (Lv30 to 45); the Devon Scope reveals them. One counts."}),
        ("static", "groudon"): ("cover_legendary", "Groudon or Kyogre", ["boss:leader_seafloor_cavern"], {"legendary": True,
            "notes": "In the Cave of Origin (Lv45): Groudon in Omega Ruby, Kyogre in Alpha Sapphire. The battle repeats until it is caught."}),
        ("static", "kyogre"): ("cover_legendary", "Groudon or Kyogre", ["boss:leader_seafloor_cavern"], {"legendary": True,
            "notes": "In the Cave of Origin (Lv45): Groudon in Omega Ruby, Kyogre in Alpha Sapphire. The battle repeats until it is caught."}),
        ("static", "rayquaza"): ("rayquaza", "Rayquaza", DELTA, {"legendary": True, "notes": "At the top of Sky Pillar in the Delta Episode (Lv70); the battle repeats until it is caught."}),
        ("static", "deoxys-normal"): ("deoxys", "Deoxys", DELTA, {"legendary": True, "notes": "In space, at the end of the Delta Episode (Lv80)."}),
        ("static", "heatran"): ("heatran", "Heatran", ["boss:leader_seafloor_cavern"], {"legendary": True,
            "notes": "Scorched Slab's deepest room (Lv50), after Groudon or Kyogre is dealt with."}),
        ("static", "regirock"): ("regirock", "Regirock", [], {"legendary": True, "notes": "In the Desert Ruins (Lv40)."}),
        ("static", "regice"): ("regice", "Regice", [], {"legendary": True, "notes": "In Island Cave (Lv40)."}),
        ("static", "registeel"): ("registeel", "Registeel", ["field_move:fly"], {"legendary": True, "notes": "In the Ancient Tomb (Lv40)."}),
        ("static", "regigigas"): ("regigigas", "Regigigas", POST, {"legendary": True,
            "notes": "In Island Cave (Lv50), with Regirock, Regice and Registeel in the party, nicknamed and holding particular items."}),
        ("static", "ho-oh"): ("sea_mauville_bird", "Ho-Oh or Lugia", POST, {"legendary": True,
            "notes": "In Sea Mauville (Lv50): Ho-Oh in Omega Ruby with the Clear Bell, Lugia in Alpha Sapphire with the Tidal Bell, both given after the Hall of Fame."}),
        ("static", "lugia"): ("sea_mauville_bird", "Ho-Oh or Lugia", POST, {"legendary": True,
            "notes": "In Sea Mauville (Lv50): Ho-Oh in Omega Ruby with the Clear Bell, Lugia in Alpha Sapphire with the Tidal Bell, both given after the Hall of Fame."}),
        ("static", "spiritomb"): None,  # Sea Mauville's Spiritomb needs StreetPass's Odd Keystone
        ("static", "raikou"): ("johto_beasts", "Raikou, Entei or Suicune", [], {"legendary": True,
            "notes": "Trackless Forest, a Mirage spot after the Delta Episode (Lv50): which one waits depends on the minute you arrive (Raikou :00-19, Entei :20-39, Suicune :40-59). Each can be caught; one counts."}),
        ("static", "entei"): ("johto_beasts", "Raikou, Entei or Suicune", [], {"legendary": True,
            "notes": "Trackless Forest, a Mirage spot after the Delta Episode (Lv50): which one waits depends on the minute you arrive (Raikou :00-19, Entei :20-39, Suicune :40-59). Each can be caught; one counts."}),
        ("static", "suicune"): ("johto_beasts", "Raikou, Entei or Suicune", [], {"legendary": True,
            "notes": "Trackless Forest, a Mirage spot after the Delta Episode (Lv50): which one waits depends on the minute you arrive (Raikou :00-19, Entei :20-39, Suicune :40-59). Each can be caught; one counts."}),
        ("static", "cobalion"): ("swords_of_justice", "Cobalion, Terrakion or Virizion", [], {"legendary": True,
            "notes": "Pathless Plain, a Mirage spot after the Delta Episode (Lv50): which one appears depends on the weekday."}),
        ("static", "terrakion"): ("swords_of_justice", "Cobalion, Terrakion or Virizion", [], {"legendary": True,
            "notes": "Pathless Plain, a Mirage spot after the Delta Episode (Lv50): which one appears depends on the weekday."}),
        ("static", "virizion"): ("swords_of_justice", "Cobalion, Terrakion or Virizion", [], {"legendary": True,
            "notes": "Pathless Plain, a Mirage spot after the Delta Episode (Lv50): which one appears depends on the weekday."}),
        ("static", "uxie"): ("lake_guardians", "Uxie, Mesprit or Azelf", [], {"legendary": True,
            "notes": "Nameless Cavern, a Mirage spot after the Delta Episode (Lv50): which one appears depends on the hour."}),
        ("static", "mesprit"): ("lake_guardians", "Uxie, Mesprit or Azelf", [], {"legendary": True,
            "notes": "Nameless Cavern, a Mirage spot after the Delta Episode (Lv50): which one appears depends on the hour."}),
        ("static", "azelf"): ("lake_guardians", "Uxie, Mesprit or Azelf", [], {"legendary": True,
            "notes": "Nameless Cavern, a Mirage spot after the Delta Episode (Lv50): which one appears depends on the hour."}),
        ("static", "reshiram"): ("tao_dragon", "Reshiram or Zekrom", [], {"legendary": True,
            "notes": "Fabled Cave (Lv50), with a Lv100 Pokémon in the party: Reshiram in Omega Ruby, Zekrom in Alpha Sapphire."}),
        ("static", "zekrom"): ("tao_dragon", "Reshiram or Zekrom", [], {"legendary": True,
            "notes": "Fabled Cave (Lv50), with a Lv100 Pokémon in the party: Reshiram in Omega Ruby, Zekrom in Alpha Sapphire."}),
        ("static", "kyurem"): ("kyurem", "Kyurem", [], {"legendary": True, "notes": "Gnarled Den (Lv50), with Reshiram or Zekrom in the party."}),
        ("static", "cresselia"): ("cresselia", "Cresselia", [], {"legendary": True, "notes": "Crescent Isle, a Mirage spot after the Delta Episode (Lv50)."}),
        # Soaring in the sky: each needs another legendary in the party, some from the other version.
        ("static", "dialga"): ("creation_trio", "Dialga or Palkia", ["flag:event"], {"legendary": True, "event_only": True,
            "notes": "A Dimensional Rift while soaring (Lv50), with Uxie, Mesprit and Azelf in the party: Palkia in Omega Ruby, Dialga in Alpha Sapphire. The three lake guardians come one a visit, by the hour, so this needs a long postgame; it is left out of the route."}),
        ("static", "palkia"): ("creation_trio", "Dialga or Palkia", ["flag:event"], {"legendary": True, "event_only": True,
            "notes": "A Dimensional Rift while soaring (Lv50), with Uxie, Mesprit and Azelf in the party: Palkia in Omega Ruby, Dialga in Alpha Sapphire. The three lake guardians come one a visit, by the hour, so this needs a long postgame; it is left out of the route."}),
        ("static", "giratina-altered"): ("giratina", "Giratina", ["flag:event"], {"legendary": True, "event_only": True,
            "notes": "A Dimensional Rift while soaring on Sundays (Lv50), with Dialga or Palkia in the party."}),
        ("static", "tornadus-incarnate"): ("forces_of_nature", "Tornadus or Thundurus", DELTA, {"legendary": True,
            "notes": "A storm cloud while soaring (Lv50): Tornadus in Omega Ruby, Thundurus in Alpha Sapphire."}),
        ("static", "thundurus-incarnate"): ("forces_of_nature", "Tornadus or Thundurus", DELTA, {"legendary": True,
            "notes": "A storm cloud while soaring (Lv50): Tornadus in Omega Ruby, Thundurus in Alpha Sapphire."}),
        ("static", "landorus-incarnate"): ("landorus", "Landorus", ["flag:event"], {"legendary": True, "event_only": True,
            "notes": "A storm cloud while soaring, with Tornadus and Thundurus in the party: one of them comes only from the other version."}),
    },
}

# The starter choice, for versions where PokeAPI or Bulbapedia names it differently.
STARTER_SPECIAL = {
    "omega_ruby_alpha_sapphire": ("route_101", "Starter", "From Professor Birch's bag on Route 101: Treecko, Torchic or Mudkip (Lv5)."),
}

# The roaming bird of X and Y, by starter (PokeAPI's roaming-kalos and sea-spirits-den rows).
ROAMING_BIRD = {"chespin": "articuno", "fennekin": "zapdos", "froakie": "moltres"}

# Specials PokeAPI has no record of. (games, id, name, type, species or options, level, place, requires, options)
EXTRA_SPECIALS = [
    (("omega_ruby", "alpha_sapphire"), "starter", "Starter", "starter", ["treecko", "torchic", "mudkip"], 5, "route_101", [],
     {"choice_group": "starter", "notes": "From Professor Birch's bag on Route 101: Treecko, Torchic or Mudkip (Lv5)."}),
]

# Mega Stones: the game note (items.json carries every stone).
MEGA_NOTE = {
    "x_y": ("Mega Evolution: once Gurkinn gives the Mega Ring at the Tower of Mastery, a Pokémon holding its Mega Stone can Mega Evolve once a battle. "
            "Mega Stones are items (some in X only or Y only); most are found after the Hall of Fame. A Mega Evolution is not a new encounter."),
    "omega_ruby_alpha_sapphire": ("Mega Evolution: once Steven gives the Mega Bracelet at Southern Island, a Pokémon holding its Mega Stone can Mega Evolve once a battle. "
                                  "Mega Stones are items, many found after the Hall of Fame or the Delta Episode. A Mega Evolution is not a new encounter. "
                                  "Groudon and Kyogre's Primal Reversion needs the Red or Blue Orb."),
}

# Ruleset hints: shown with the ruleset, not enforced.
RULE_HINTS = {
    "x_y": [
        "The Exp. Share (from Tierno on Route 5) gives the whole party experience and can't be split per Pokémon. Many Nuzlocke runs turn it off, or count it as part of the challenge.",
        "Hordes bring five Pokémon at once; most rulesets let you catch one of them as the area's encounter.",
    ],
    "omega_ruby_alpha_sapphire": [
        "The Exp. Share (from Mr. Stone in Rustboro) gives the whole party experience. Many Nuzlocke runs turn it off.",
        "Hordes bring five Pokémon at once; most rulesets let you catch one of them as the area's encounter.",
        "The DexNav can find a chosen species, with better IVs, egg moves and Hidden Abilities. Many rulesets ban it for the first encounter.",
    ],
}


def bulbapedia_titles():
    """Every Bulbapedia page the build reads."""
    out = []
    for vg, places in PLACES.items():
        out += [p[4] for p in places if p[4]]
    out += [t for t in PLACE_PAGES.values() if t]
    for vg, bosses in BOSSES.items():
        for b in bosses:
            out += b[5].get("bp", [])
    out += ["Serena (game)", "Calem (game)", "May (game)", "Brendan (game)"]
    return list(dict.fromkeys(out))


# Bosses whose nuzlocke.app team matches no Bulbapedia party: boss id → the note saying why its team is nuzlocke.app's.
BOSS_NZ_ONLY = {"x_y": {}, "omega_ruby_alpha_sapphire": {}}

# Bosses whose nuzlocke.app team is off: boss id → (Bulbapedia page, heading of the party to use, note).
BOSS_BP_PICK = {
    "x_y": {
        "korrina_tower": ("Korrina", "Mega Evolution battle",
                          "nuzlocke.app lists her Lucario at Lv25 (the Geosenge level); Bulbapedia's Tower of Mastery team, Lv32, is used."),
    },
    "omega_ruby_alpha_sapphire": {},
}

# X and Y meet the two-source bar (PokeAPI's tables checked against Bulbapedia's); Omega Ruby and
# Alpha Sapphire's wild tables have one full source, so they ship as a preview.
STATUS = {"x": "complete", "y": "complete", "omega_ruby": "preview", "alpha_sapphire": "preview"}
