"""Hand-written Unova knowledge for Black, White, Black 2 and White 2.

Every number (levels, parties, rates) comes from the pinned sources in ``gen5.py``; this module
holds what no source states as data: the story order of places and bosses, their gates, which
nuzlocke.app league section is which boss, the specials' names and notes, and where the key
items and HMs are given. Facts are from playing knowledge checked against Bulbapedia (each HM's
and the Super Rod's acquisition table, the Hidden Grotto article, the fossil pages), cited where
they decide a gate.

Gen 5 lets any HM be used outside battle without a badge, so a field move needs only its HM.
"""

# --------------------------------------------------------------------- games

GAMES = {
    "black": {"name": "Pokémon Black", "vg": "black_white", "counterpart": "white", "version": "black"},
    "white": {"name": "Pokémon White", "vg": "black_white", "counterpart": "black", "version": "white"},
    "black_2": {"name": "Pokémon Black 2", "vg": "black_2_white_2", "counterpart": "white_2", "version": "black-2"},
    "white_2": {"name": "Pokémon White 2", "vg": "black_2_white_2", "counterpart": "black_2", "version": "white-2"},
}

PLAYERS = {
    "black_white": [{"id": "hilbert", "name": "Hilbert", "gender": "male"}, {"id": "hilda", "name": "Hilda", "gender": "female"}],
    "black_2_white_2": [{"id": "nate", "name": "Nate", "gender": "male"}, {"id": "rosa", "name": "Rosa", "gender": "female"}],
}

STARTERS = ["snivy", "tepig", "oshawott"]
# nuzlocke.app tags a starter-dependent party line with the player's starter's type.
STARTER_TYPE = {"grass": "snivy", "fire": "tepig", "water": "oshawott"}

BADGES = {
    "black_white": [
        ("trio", "Trio Badge", "Chili, Cress or Cilan", "striaton_trio"),
        ("basic", "Basic Badge", "Lenora", "lenora"),
        ("insect", "Insect Badge", "Burgh", "burgh"),
        ("bolt", "Bolt Badge", "Elesa", "elesa"),
        ("quake", "Quake Badge", "Clay", "clay"),
        ("jet", "Jet Badge", "Skyla", "skyla"),
        ("freeze", "Freeze Badge", "Brycen", "brycen"),
        ("legend", "Legend Badge", "Drayden or Iris", "opelucid_leader"),
    ],
    "black_2_white_2": [
        ("basic", "Basic Badge", "Cheren", "cheren"),
        ("toxic", "Toxic Badge", "Roxie", "roxie"),
        ("insect", "Insect Badge", "Burgh", "burgh"),
        ("bolt", "Bolt Badge", "Elesa", "elesa"),
        ("quake", "Quake Badge", "Clay", "clay"),
        ("jet", "Jet Badge", "Skyla", "skyla"),
        ("legend", "Legend Badge", "Drayden", "drayden"),
        ("wave", "Wave Badge", "Marlon", "marlon"),
    ],
}

HMS = {"cut": "hm01", "fly": "hm02", "surf": "hm03", "strength": "hm04", "waterfall": "hm05", "dive": "hm06"}

# Where each HM, the Super Rod and the gating key items are received (Bulbapedia's HM01-HM06 and
# Super Rod acquisition tables): (item, place, requires, hint).
KEY_GIFTS = {
    "black_white": [
        ("hm01", "striaton_city", ["badge:trio"], "Received HM01 in Striaton City"),
        ("hm04", "nimbasa_city", ["badge:insect"], "Received HM04 in Nimbasa City"),
        ("hm02", "driftveil_city", ["badge:quake"], "Received HM02 in Driftveil City"),
        ("hm03", "twist_mountain", ["badge:jet"], "Received HM03 in Twist Mountain"),
        ("hm05", "route_18", ["field_move:surf"], "Received HM05 on Route 18"),
        ("hm06", "undella_town", ["boss:ghetsis"], "Received HM06 in Undella Town"),
        ("super_rod", "nuvema_town", ["boss:ghetsis"], "Received the Super Rod from Looker after defeating Ghetsis"),
    ],
    "black_2_white_2": [
        ("hm01", "virbank_city", ["badge:basic"], "Received HM01 in Virbank City"),
        ("hm04", "castelia_sewers", ["badge:toxic"], "Received HM04 in the Castelia Sewers"),
        ("hm02", "route_5", ["badge:bolt"], "Received HM02 on Route 5"),
        ("hm03", "route_6", ["badge:quake"], "Received HM03 on Route 6"),
        ("hm06", "undella_town", ["badge:jet"], "Received HM06 in Undella Town"),
        ("hm05", "victory_road", ["badge:wave"], "Received HM05 at Victory Road"),
        ("super_rod", "nuvema_town", ["flag:champion"], "Received the Super Rod from Cedric Juniper"),
        ("light_stone", "dragonspiral_tower", ["flag:champion"], "The Light Stone (White 2), from N after the Hall of Fame"),
        ("dark_stone", "dragonspiral_tower", ["flag:champion"], "The Dark Stone (Black 2), from N after the Hall of Fame"),
        ("lunar_wing", "strange_house", ["flag:champion"], "The Lunar Wing, an item in the Strange House (its script is the house's, not Marvelous Bridge's) after the Hall of Fame"),
    ],
}

KEY_ITEM_UNLOCKS = {
    "super_rod": "Fishing, and fishing in rippling water",
    "light_stone": "Reshiram at Dragonspiral Tower (White 2)",
    "dark_stone": "Zekrom at Dragonspiral Tower (Black 2)",
    "lunar_wing": "Cresselia on Marvelous Bridge",
}

# --------------------------------------------------------------------- places
# (id, name, kind, PokeAPI locations, requires, postgame). A place folds every area of its
# PokeAPI locations. Gates are what the story needs to reach the place; surfing and fishing gate
# their own tables (encounter_methods).

POST_BW = ["boss:ghetsis"]
POST_B2 = ["flag:champion"]

PLACES = {
    "black_white": [
        ("nuvema_town", "Nuvema Town", "town", ["nuvema-town"], [], False),
        ("route_1", "Route 1", "route", ["unova-route-1"], [], False),
        ("accumula_town", "Accumula Town", "town", ["accumula-town"], [], False),
        ("route_2", "Route 2", "route", ["unova-route-2"], [], False),
        ("striaton_city", "Striaton City", "city", ["striaton-city"], [], False),
        ("dreamyard", "Dreamyard", "building", ["dreamyard"], [], False),
        ("route_3", "Route 3", "route", ["unova-route-3"], ["badge:trio"], False),
        ("wellspring_cave", "Wellspring Cave", "cave", ["wellspring-cave"], ["badge:trio"], False),
        ("nacrene_city", "Nacrene City", "city", ["nacrene-city"], ["badge:trio"], False),
        ("pinwheel_forest", "Pinwheel Forest", "forest", ["pinwheel-forest"], ["badge:basic"], False),
        ("skyarrow_bridge", "Skyarrow Bridge", "route", ["skyarrow-bridge"], ["badge:basic"], False),
        ("castelia_city", "Castelia City", "city", ["castelia-city"], ["badge:basic"], False),
        ("route_4", "Route 4", "route", ["unova-route-4"], ["badge:insect"], False),
        ("desert_resort", "Desert Resort", "route", ["desert-resort"], ["badge:insect"], False),
        ("relic_castle", "Relic Castle", "building", ["relic-castle"], ["badge:insect"], False),
        ("nimbasa_city", "Nimbasa City", "city", ["nimbasa-city"], ["badge:insect"], False),
        ("route_16", "Route 16", "route", ["unova-route-16"], ["badge:insect"], False),
        ("lostlorn_forest", "Lostlorn Forest", "forest", ["lostlorn-forest"], ["badge:insect"], False),
        ("route_5", "Route 5", "route", ["unova-route-5"], ["badge:bolt"], False),
        ("driftveil_drawbridge", "Driftveil Drawbridge", "route", ["driftveil-drawbridge"], ["badge:bolt"], False),
        ("driftveil_city", "Driftveil City", "city", ["driftveil-city"], ["badge:bolt"], False),
        ("cold_storage", "Cold Storage", "building", ["cold-storage"], ["badge:bolt"], False),
        ("route_6", "Route 6", "route", ["unova-route-6"], ["badge:quake"], False),
        ("mistralton_cave", "Mistralton Cave", "cave", ["mistralton-cave", "guidance-chamber"], ["badge:quake"], False),
        ("chargestone_cave", "Chargestone Cave", "cave", ["chargestone-cave"], ["badge:quake"], False),
        ("mistralton_city", "Mistralton City", "city", ["mistralton-city"], ["badge:quake"], False),
        ("route_7", "Route 7", "route", ["unova-route-7"], ["badge:jet"], False),
        ("celestial_tower", "Celestial Tower", "building", ["celestial-tower"], ["badge:jet"], False),
        ("twist_mountain", "Twist Mountain", "cave", ["twist-mountain"], ["badge:jet"], False),
        ("icirrus_city", "Icirrus City", "city", ["icirrus-city"], ["badge:jet"], False),
        ("dragonspiral_tower", "Dragonspiral Tower", "building", ["dragonspiral-tower"], ["badge:freeze"], False),
        ("route_8", "Route 8", "route", ["unova-route-8"], ["badge:freeze"], False),
        ("moor_of_icirrus", "Moor of Icirrus", "route", ["moor-of-icirrus"], ["badge:freeze"], False),
        ("tubeline_bridge", "Tubeline Bridge", "route", ["tubeline-bridge"], ["badge:freeze"], False),
        ("route_9", "Route 9", "route", ["unova-route-9"], ["badge:freeze"], False),
        ("opelucid_city", "Opelucid City", "city", ["opelucid-city"], ["badge:freeze"], False),
        ("route_17", "Route 17", "sea", ["unova-route-17"], ["field_move:surf"], False),
        ("route_18", "Route 18", "route", ["unova-route-18"], ["field_move:surf"], False),
        ("p2_laboratory", "P2 Laboratory", "building", ["p2-laboratory"], ["field_move:surf"], False),
        ("route_10", "Route 10", "route", ["unova-route-10"], ["badge:legend"], False),
        ("victory_road", "Victory Road", "cave", ["unova-victory-road", "trial-chamber"], ["badge:legend"], False),
        ("pokemon_league", "Pokémon League", "building", ["unova-pokemon-league"], ["badge:legend"], False),
        ("ns_castle", "N's Castle", "building", ["ns-castle"], ["badge:legend"], False),
        # After Ghetsis: the east of Unova opens.
        ("route_11", "Route 11", "route", ["unova-route-11"], POST_BW, True),
        ("village_bridge", "Village Bridge", "route", ["village-bridge"], POST_BW, True),
        ("route_12", "Route 12", "route", ["unova-route-12"], POST_BW, True),
        ("lacunosa_town", "Lacunosa Town", "town", ["lacunosa-town"], POST_BW, True),
        ("route_13", "Route 13", "route", ["unova-route-13"], POST_BW, True),
        ("giant_chasm", "Giant Chasm", "cave", ["giant-chasm"], POST_BW, True),
        ("undella_town", "Undella Town", "town", ["undella-town"], POST_BW, True),
        ("undella_bay", "Undella Bay", "sea", ["undella-bay"], POST_BW + ["field_move:surf"], True),
        ("route_14", "Route 14", "route", ["unova-route-14"], POST_BW, True),
        ("abundant_shrine", "Abundant Shrine", "route", ["abundant-shrine"], POST_BW, True),
        ("black_city", "Black City", "city", ["black-city"], POST_BW, True),
        ("white_forest", "White Forest", "forest", ["white-forest"], POST_BW, True),
        ("route_15", "Route 15", "route", ["unova-route-15"], POST_BW, True),
        ("marvelous_bridge", "Marvelous Bridge", "route", ["marvelous-bridge"], POST_BW, True),
        ("challengers_cave", "Challenger's Cave", "cave", ["challengers-cave"], POST_BW, True),
        ("anville_town", "Anville Town", "town", ["anville-town"], POST_BW, True),
        ("liberty_garden", "Liberty Garden", "event", ["liberty-garden"], ["flag:event"], True),
    ],
    "black_2_white_2": [
        ("aspertia_city", "Aspertia City", "city", ["aspertia-city"], [], False),
        ("route_19", "Route 19", "route", ["unova-route-19"], [], False),
        ("floccesy_town", "Floccesy Town", "town", ["floccesy-town"], [], False),
        ("route_20", "Route 20", "route", ["unova-route-20"], [], False),
        ("floccesy_ranch", "Floccesy Ranch", "route", ["floccesy-ranch"], [], False),
        ("virbank_city", "Virbank City", "city", ["virbank-city"], ["badge:basic"], False),
        ("virbank_complex", "Virbank Complex", "building", ["virbank-complex"], ["badge:basic"], False),
        ("pokestar_studios", "Pokéstar Studios", "building", ["pokestar-studios"], ["badge:toxic"], False),
        ("castelia_city", "Castelia City", "city", ["castelia-city"], ["badge:toxic"], False),
        ("castelia_sewers", "Castelia Sewers", "cave", ["castelia-sewers"], ["badge:toxic"], False),
        ("relic_passage", "Relic Passage", "cave", ["relic-passage"], ["badge:insect", "field_move:strength"], False),
        ("route_4", "Route 4", "route", ["unova-route-4"], ["badge:insect"], False),
        ("desert_resort", "Desert Resort", "route", ["desert-resort"], ["badge:insect"], False),
        ("relic_castle", "Relic Castle", "building", ["relic-castle"], ["badge:insect"], False),
        ("join_avenue", "Join Avenue", "building", ["join-avenue"], ["badge:insect"], False),
        ("nimbasa_city", "Nimbasa City", "city", ["nimbasa-city"], ["badge:insect"], False),
        ("route_16", "Route 16", "route", ["unova-route-16"], ["badge:insect"], False),
        ("lostlorn_forest", "Lostlorn Forest", "forest", ["lostlorn-forest"], ["badge:insect"], False),
        ("route_5", "Route 5", "route", ["unova-route-5"], ["badge:bolt"], False),
        ("driftveil_drawbridge", "Driftveil Drawbridge", "route", ["driftveil-drawbridge"], ["badge:bolt"], False),
        ("driftveil_city", "Driftveil City", "city", ["driftveil-city"], ["badge:bolt"], False),
        ("pokemon_world_tournament", "Pokémon World Tournament", "building", [], ["badge:quake"], False),
        ("route_6", "Route 6", "route", ["unova-route-6"], ["badge:quake"], False),
        ("mistralton_cave", "Mistralton Cave", "cave", ["mistralton-cave", "guidance-chamber"], ["badge:quake"], False),
        ("chargestone_cave", "Chargestone Cave", "cave", ["chargestone-cave"], ["badge:quake"], False),
        ("mistralton_city", "Mistralton City", "city", ["mistralton-city"], ["badge:quake"], False),
        ("route_7", "Route 7", "route", ["unova-route-7"], ["badge:jet"], False),
        ("celestial_tower", "Celestial Tower", "building", ["celestial-tower"], ["badge:jet"], False),
        ("lentimas_town", "Lentimas Town", "town", ["lentimas-town"], ["badge:jet"], False),
        ("reversal_mountain", "Reversal Mountain", "cave", ["reversal-mountain"], ["badge:jet"], False),
        ("strange_house", "Strange House", "building", ["strange-house"], ["badge:jet"], False),
        ("undella_town", "Undella Town", "town", ["undella-town"], ["badge:jet"], False),
        ("undella_bay", "Undella Bay", "sea", ["undella-bay"], ["badge:jet", "field_move:surf"], False),
        ("route_13", "Route 13", "route", ["unova-route-13"], ["badge:jet"], False),
        ("lacunosa_town", "Lacunosa Town", "town", ["lacunosa-town"], ["badge:jet"], False),
        ("route_12", "Route 12", "route", ["unova-route-12"], ["badge:jet"], False),
        ("village_bridge", "Village Bridge", "route", ["village-bridge"], ["badge:jet"], False),
        ("route_11", "Route 11", "route", ["unova-route-11"], ["badge:jet"], False),
        ("route_9", "Route 9", "route", ["unova-route-9"], ["badge:jet"], False),
        ("opelucid_city", "Opelucid City", "city", ["opelucid-city"], ["badge:jet"], False),
        ("route_21", "Route 21", "sea", ["unova-route-21"], ["badge:legend", "field_move:surf"], False),
        ("seaside_cave", "Seaside Cave", "cave", ["seaside-cave"], ["badge:legend"], False),
        ("humilau_city", "Humilau City", "city", ["humilau-city"], ["badge:legend"], False),
        ("route_22", "Route 22", "route", ["unova-route-22"], ["badge:wave"], False),
        ("plasma_frigate", "Plasma Frigate", "building", ["plasma-frigate"], ["badge:wave"], False),
        ("giant_chasm", "Giant Chasm", "cave", ["giant-chasm"], ["badge:wave"], False),
        ("route_23", "Route 23", "route", ["unova-route-23"], ["badge:wave", "boss:ghetsis"], False),
        ("victory_road", "Victory Road", "cave", ["unova-victory-road-2", "unova-victory-road"], ["badge:wave", "boss:ghetsis"], False),
        ("pokemon_league", "Pokémon League", "building", ["unova-pokemon-league"], ["badge:wave", "boss:ghetsis"], False),
        # After the Hall of Fame.
        ("nuvema_town", "Nuvema Town", "town", ["nuvema-town"], POST_B2, True),
        ("route_1", "Route 1", "route", ["unova-route-1"], POST_B2, True),
        ("accumula_town", "Accumula Town", "town", ["accumula-town"], POST_B2, True),
        ("route_2", "Route 2", "route", ["unova-route-2"], POST_B2, True),
        ("striaton_city", "Striaton City", "city", ["striaton-city"], POST_B2, True),
        ("dreamyard", "Dreamyard", "building", ["dreamyard"], POST_B2, True),
        ("route_3", "Route 3", "route", ["unova-route-3"], POST_B2, True),
        ("wellspring_cave", "Wellspring Cave", "cave", ["wellspring-cave"], POST_B2, True),
        ("nacrene_city", "Nacrene City", "city", ["nacrene-city"], POST_B2, True),
        ("pinwheel_forest", "Pinwheel Forest", "forest", ["pinwheel-forest"], POST_B2, True),
        ("route_14", "Route 14", "route", ["unova-route-14"], POST_B2, True),
        ("abundant_shrine", "Abundant Shrine", "route", ["abundant-shrine"], POST_B2, True),
        ("route_15", "Route 15", "route", ["unova-route-15"], POST_B2, True),
        ("marvelous_bridge", "Marvelous Bridge", "route", ["marvelous-bridge"], POST_B2, True),
        ("route_8", "Route 8", "route", ["unova-route-8"], POST_B2, True),
        ("icirrus_city", "Icirrus City", "city", ["icirrus-city"], POST_B2, True),
        ("moor_of_icirrus", "Moor of Icirrus", "route", ["moor-of-icirrus"], POST_B2, True),
        ("dragonspiral_tower", "Dragonspiral Tower", "building", ["dragonspiral-tower"], POST_B2, True),
        ("twist_mountain", "Twist Mountain", "cave", ["twist-mountain"], POST_B2, True),
        ("clay_tunnel", "Clay Tunnel", "cave", ["clay-tunnel"], POST_B2, True),
        ("underground_ruins", "Underground Ruins", "cave", ["underground-ruins", "rocky-mountain-room", "glacier-room", "iron-room"], POST_B2, True),
        ("route_17", "Route 17", "sea", ["unova-route-17"], POST_B2 + ["field_move:surf"], True),
        ("route_18", "Route 18", "route", ["unova-route-18"], POST_B2 + ["field_move:surf"], True),
        ("p2_laboratory", "P2 Laboratory", "building", ["p2-laboratory"], POST_B2 + ["field_move:surf"], True),
        ("nature_preserve", "Nature Preserve", "forest", ["nature-sanctuary"], POST_B2, True),
        ("cave_of_being", "Cave of Being", "cave", ["cave-of-being"], POST_B2, True),
        ("abyssal_ruins", "Abyssal Ruins", "cave", ["abyssal-ruins"], POST_B2 + ["field_move:dive"], True),
    ],
}

# PokeAPI's Victory Road and Reversal Mountain areas are "unknown-area-NN": named by their order.
AREA_NAMES = {
    "unova-victory-road-outside": "Victory Road (outside)",
    "unova-victory-road-4f-middle-room": "Victory Road 4F (middle room)",
    "unova-victory-road-1f-unknown-room": "Victory Road 1F (side room)",
    "unova-victory-road-7f": "Victory Road 7F",
    "trial-chamber-area": "Trial Chamber",
    "guidance-chamber-area": "Guidance Chamber",
    "reversal-mountain-b1f": "Reversal Mountain B1F",
    "nature-sanctuary-area": "Nature Preserve",
}

# --------------------------------------------------------------------- bosses
# (id, name, kind, place, nzsav ids, options). nzsav names the nuzlocke.app league section(s) the
# team is read from: one per version where they differ (black first), and per starter through the
# section's starter tags. Options: optional, postgame, double, notes, trainers (pokebw2 file
# prefixes the party is looked for in, B2W2), challenge (the Challenge Mode section).

BOSSES = {
    "black_white": [
        ("bianca_nuvema", "Bianca (Nuvema Town)", "rival", "nuvema_town", ["b1"], {}),
        ("cheren_nuvema", "Cheren (Nuvema Town)", "rival", "nuvema_town", ["c1"], {}),
        ("n_accumula", "N (Accumula Town)", "evil_team", "accumula_town", ["n1"], {}),
        ("bianca_route_2", "Bianca (Route 2)", "rival", "route_2", ["b2"], {}),
        ("cheren_striaton", "Cheren (Trainers' School)", "rival", "striaton_city", ["c2"], {"optional": True}),
        ("striaton_trio", "Chili, Cress or Cilan", "gym_leader", "striaton_city", ["1"], {"badge": "trio",
            "notes": "The leader is the one whose type beats your starter: Chili (Fire) if you chose Snivy, Cress (Water) for Tepig, Cilan (Grass) for Oshawott."}),
        ("cheren_route_3", "Cheren (Route 3)", "rival", "route_3", ["c3"], {}),
        ("n_nacrene", "N (Nacrene City)", "evil_team", "nacrene_city", ["n2"], {}),
        ("lenora", "Lenora", "gym_leader", "nacrene_city", ["2"], {"badge": "basic"}),
        ("burgh", "Burgh", "gym_leader", "castelia_city", ["3"], {"badge": "insect"}),
        ("bianca_castelia", "Bianca (Castelia City)", "rival", "castelia_city", ["b3"], {}),
        ("cheren_route_4", "Cheren (Route 4)", "rival", "route_4", ["c4"], {}),
        ("n_nimbasa", "N (Nimbasa City)", "evil_team", "nimbasa_city", ["n3"], {}),
        ("elesa", "Elesa", "gym_leader", "nimbasa_city", ["4"], {"badge": "bolt"}),
        ("cheren_route_5", "Cheren (Route 5)", "rival", "route_5", ["c5"], {}),
        ("clay", "Clay", "gym_leader", "driftveil_city", ["5"], {"badge": "quake"}),
        ("bianca_driftveil", "Bianca (Driftveil City)", "rival", "driftveil_city", ["b4"], {}),
        ("n_chargestone", "N (Chargestone Cave)", "evil_team", "chargestone_cave", ["n4"], {}),
        ("skyla", "Skyla", "gym_leader", "mistralton_city", ["6"], {"badge": "jet"}),
        ("cheren_route_7", "Cheren (Route 7)", "rival", "route_7", ["c55"], {}),
        ("brycen", "Brycen", "gym_leader", "icirrus_city", ["7"], {"badge": "freeze"}),
        ("bianca_route_8", "Bianca (Route 8)", "rival", "route_8", ["b5"], {}),
        ("opelucid_leader", "Drayden or Iris", "gym_leader", "opelucid_city", ["8a", "8b"], {"badge": "legend",
            "names": {"black": "Drayden", "white": "Iris"}}),
        ("cheren_route_10", "Cheren (Route 10)", "rival", "route_10", ["c6"], {}),
        ("shauntal", "Shauntal", "elite_four", "pokemon_league", ["e1"], {}),
        ("grimsley", "Grimsley", "elite_four", "pokemon_league", ["e2"], {}),
        ("caitlin", "Caitlin", "elite_four", "pokemon_league", ["e3"], {}),
        ("marshal", "Marshal", "elite_four", "pokemon_league", ["e4"], {}),
        ("n_castle", "N (N's Castle)", "champion", "ns_castle", ["n5a", "n5b"], {
            "notes": "N has beaten Alder and is the Champion. His legendary is Zekrom in Black, Reshiram in White; yours is the other, caught just before at Lv50."}),
        ("ghetsis", "Ghetsis", "evil_team", "ns_castle", ["gh"], {"notes": "Right after N, with no chance to heal in between."}),
        ("cheren_victory_road", "Cheren (Victory Road)", "rival", "victory_road", ["c7"], {"optional": True, "postgame": True}),
        ("cynthia", "Cynthia", "mini_boss", "undella_town", ["cc"], {"optional": True, "postgame": True,
            "notes": "At her villa in Undella Town, in spring, summer and autumn; once a day."}),
        ("shauntal_rematch", "Shauntal (rematch)", "elite_four", "pokemon_league", ["e5"], {"postgame": True, "rematch": True}),
        ("grimsley_rematch", "Grimsley (rematch)", "elite_four", "pokemon_league", ["e6"], {"postgame": True, "rematch": True}),
        ("caitlin_rematch", "Caitlin (rematch)", "elite_four", "pokemon_league", ["e7"], {"postgame": True, "rematch": True}),
        ("marshal_rematch", "Marshal (rematch)", "elite_four", "pokemon_league", ["e8"], {"postgame": True, "rematch": True}),
        ("alder", "Alder", "champion", "pokemon_league", ["c"], {"postgame": True, "rematch": True,
            "notes": "After the Elite Four rematch: Alder takes back the Champion's room."}),
    ],
    "black_2_white_2": [
        ("hugh_aspertia", "Hugh (Aspertia City)", "rival", "aspertia_city", ["r1"], {"trainers": ["rival"]}),
        ("hugh_floccesy", "Hugh (Floccesy Ranch)", "rival", "floccesy_ranch", ["r2"], {"trainers": ["rival"]}),
        ("cheren", "Cheren", "gym_leader", "aspertia_city", ["1n"], {"badge": "basic", "trainers": ["leader_cheren"], "challenge": "1c"}),
        ("roxie", "Roxie", "gym_leader", "virbank_city", ["2n"], {"badge": "toxic", "trainers": ["leader_roxie"], "challenge": "2c"}),
        ("burgh", "Burgh", "gym_leader", "castelia_city", ["3n"], {"badge": "insect", "trainers": ["leader_burgh"], "challenge": "3c"}),
        ("colress_route_4", "Colress (Route 4)", "evil_team", "route_4", ["col1"], {"trainers": ["colress"]}),
        ("elesa", "Elesa", "gym_leader", "nimbasa_city", ["4n"], {"badge": "bolt", "trainers": ["leader_elesa"], "challenge": "4c"}),
        ("clay", "Clay", "gym_leader", "driftveil_city", ["5n"], {"badge": "quake", "trainers": ["leader_clay"], "challenge": "5c"}),
        ("hugh_tournament", "Hugh (Pokémon World Tournament)", "rival", "pokemon_world_tournament", ["r3"], {"nz_only": "Hugh, third battle",
            "notes": "The Driftveil Tournament's first round, which the story sends you to after Clay."}),
        ("cheren_tournament", "Cheren (Pokémon World Tournament)", "rival", "pokemon_world_tournament", ["ch"], {"nz_only": "Cheren, Pokémon World Tournament"}),
        ("colress_tournament", "Colress (Pokémon World Tournament)", "evil_team", "pokemon_world_tournament", ["col2"], {"nz_only": "Colress, Pokémon World Tournament"}),
        ("skyla", "Skyla", "gym_leader", "mistralton_city", ["6n"], {"badge": "jet", "trainers": ["leader_skyla"], "challenge": "6c"}),
        ("hugh_undella", "Hugh (Undella Town)", "rival", "undella_town", ["r4"], {"trainers": ["rival"]}),
        ("zinzolin_lacunosa", "Zinzolin and a grunt (Lacunosa Town)", "evil_team", "lacunosa_town", ["zinz1"], {"trainers": ["team_plasma"],
            "double": True, "notes": "A double battle beside Cheren."}),
        ("drayden", "Drayden", "gym_leader", "opelucid_city", ["7n"], {"badge": "legend", "trainers": ["leader_drayden"], "challenge": "7c"}),
        ("zinzolin_opelucid", "Zinzolin (Opelucid City)", "evil_team", "opelucid_city", ["zinz2"], {"trainers": ["team_plasma_zinzolin"]}),
        ("shadow_opelucid", "Shadow Triad (Opelucid City)", "evil_team", "opelucid_city", ["shad"], {"trainers": ["team_plasma_shadow"]}),
        ("marlon", "Marlon", "gym_leader", "humilau_city", ["8n"], {"badge": "wave", "trainers": ["leader_marlon"], "challenge": "8c"}),
        ("zinzolin_frigate", "Zinzolin and a grunt (Plasma Frigate)", "evil_team", "plasma_frigate", ["zinz3"], {"trainers": ["team_plasma"],
            "double": True, "notes": "A double battle beside Hugh."}),
        ("zinzolin_giant_chasm", "Zinzolin (Giant Chasm)", "evil_team", "giant_chasm", ["zinz4"], {"trainers": ["team_plasma_zinzolin"]}),
        ("colress_giant_chasm", "Colress (Plasma Frigate)", "evil_team", "giant_chasm", ["col3"], {"trainers": ["team_plasma_colress"]}),
        ("ghetsis", "Ghetsis", "evil_team", "giant_chasm", ["ghetsis"], {"trainers": ["team_plasma_ghetsis"]}),
        ("hugh_victory_road", "Hugh (Victory Road)", "rival", "victory_road", ["r5"], {"trainers": ["rival"]}),
        ("shauntal", "Shauntal", "elite_four", "pokemon_league", ["e1n"], {"trainers": ["elite_four_shauntal"], "challenge": "e1c"}),
        ("grimsley", "Grimsley", "elite_four", "pokemon_league", ["e2n"], {"trainers": ["elite_four_grimsley"], "challenge": "e2c"}),
        ("caitlin", "Caitlin", "elite_four", "pokemon_league", ["e3n"], {"trainers": ["elite_four_caitlin"], "challenge": "e3c"}),
        ("marshal", "Marshal", "elite_four", "pokemon_league", ["e4n"], {"trainers": ["elite_four_marshal"], "challenge": "e4c"}),
        ("iris", "Iris", "champion", "pokemon_league", ["cn"], {"trainers": ["champion_iris"], "challenge": "cc"}),
    ],
}

EVIL_TEAM = "Team Plasma"

# --------------------------------------------------------------------- specials
# Gifts, statics and trades PokeAPI lists are read from it; this table names them, gates them and
# adds what PokeAPI lacks. Key: (PokeAPI method, species, PokeAPI area or None).
# Values: id, name, requires, options (choice_group, legendary, event_only, notes, type override).

SPECIAL = {
    "black_white": {
        ("gift", "snivy"): ("starter", "Starter", [], {"type": "starter", "choice_group": "starter",
            "notes": "From Professor Juniper, in your room in Nuvema Town."}),
        ("gift", "pansage"): ("gift_monkey", "Elemental monkey", [], {"choice_group": "gift_monkey",
            "notes": "A girl at the Dreamyard's entrance gives the monkey strong against your starter's weakness: Pansear if you chose Snivy, Panpour for Tepig, Pansage for Oshawott."}),
        ("gift", "omanyte"): None, ("gift", "kabuto"): None, ("gift", "aerodactyl"): None, ("gift", "lileep"): None,
        ("gift", "anorith"): None, ("gift", "cranidos"): None, ("gift", "shieldon"): None,
        ("gift", "tirtouga"): ("fossil_relic_castle", "Relic Castle fossil", ["badge:insect"], {"type": "fossil", "choice_group": "relic_fossil",
            "notes": "In the Relic Castle you choose the Cover Fossil (Tirtouga) or the Plume Fossil (Archen); the Nacrene Museum revives it at Lv25. The other Fossils of Black and White need the National Pokédex (Twist Mountain) or a trade."}),
        ("gift", "archen"): ("fossil_relic_castle", "Relic Castle fossil", ["badge:insect"], {"type": "fossil", "choice_group": "relic_fossil",
            "notes": "In the Relic Castle you choose the Cover Fossil (Tirtouga) or the Plume Fossil (Archen); the Nacrene Museum revives it at Lv25. The other Fossils of Black and White need the National Pokédex (Twist Mountain) or a trade."}),
        ("gift", "zorua"): ("zorua_event", "Zorua", ["flag:event"], {"event_only": True,
            "notes": "Only from an event: a Zoroark or Zorua brought from the 2010 movie Celebi."}),
        ("gift", "magikarp"): ("magikarp_marvelous_bridge", "Magikarp", POST_BW, {"notes": "Given on Marvelous Bridge after the Hall of Fame."}),
        ("gift-egg", "larvesta"): ("larvesta_egg", "Larvesta egg", ["field_move:surf"], {"type": "egg",
            "notes": "From a Pokémon Breeder's house on Route 18; hatches at Lv1."}),
        ("static", "foongus"): None, ("static", "amoonguss"): None,
        ("static", "musharna"): ("musharna", "Musharna", POST_BW, {"notes": "In the Dreamyard's basement, on Fridays, after Ghetsis."}),
        ("static", "virizion"): ("virizion", "Virizion", POST_BW, {"legendary": True, "notes": "Rumination Field, deep in Pinwheel Forest (needs Cut and Strength)."}),
        ("static", "cobalion"): ("cobalion", "Cobalion", POST_BW, {"legendary": True, "notes": "Guidance Chamber, in Mistralton Cave (needs Strength)."}),
        ("static", "terrakion"): ("terrakion", "Terrakion", POST_BW, {"legendary": True, "notes": "Trial Chamber, in Victory Road, after Cobalion."}),
        ("static", "volcarona"): ("volcarona", "Volcarona", POST_BW, {"notes": "The Relic Castle's lowest floor (Lv70), after Ghetsis."}),
        ("static", "zoroark"): ("zoroark", "Zoroark", ["flag:event"], {"event_only": True,
            "notes": "Lostlorn Forest's Zoroark appears only for a Zorua from the 2010 movie event."}),
        ("static", "reshiram", "ns-castle-throne-room"): ("tao_dragon", "Reshiram or Zekrom", ["badge:legend"], {"legendary": True,
            "notes": "Reshiram in Black, Zekrom in White, at N's Castle (Lv50). The battle cannot be fled and the game repeats it until it is caught."}),
        ("static", "zekrom", "ns-castle-throne-room"): ("tao_dragon", "Reshiram or Zekrom", ["badge:legend"], {"legendary": True,
            "notes": "Reshiram in Black, Zekrom in White, at N's Castle (Lv50). The battle cannot be fled and the game repeats it until it is caught."}),
        ("static", "reshiram", "dragonspiral-tower-7f"): ("tao_dragon_retry", "Reshiram or Zekrom (second chance)", POST_BW, {"legendary": True,
            "notes": "If it fainted at N's Castle, it waits at the top of Dragonspiral Tower after Ghetsis."}),
        ("static", "zekrom", "dragonspiral-tower-7f"): ("tao_dragon_retry", "Reshiram or Zekrom (second chance)", POST_BW, {"legendary": True,
            "notes": "If it fainted at N's Castle, it waits at the top of Dragonspiral Tower after Ghetsis."}),
        ("static", "kyurem"): ("kyurem", "Kyurem", POST_BW, {"legendary": True, "notes": "Deep in Giant Chasm (Lv75), after Ghetsis."}),
        ("static", "victini"): ("victini", "Victini", ["flag:event"], {"legendary": True, "event_only": True, "notes": "Needs the Liberty Pass, an event item."}),
        ("static", "landorus-incarnate"): ("landorus", "Landorus", POST_BW, {"legendary": True,
            "notes": "Abundant Shrine, only with Tornadus and Thundurus in the party: one of them comes from the other version, by trade."}),
    },
    "black_2_white_2": {
        ("gift", "snivy"): ("starter", "Starter", [], {"type": "starter", "choice_group": "starter",
            "notes": "From Bianca, at the Aspertia City lookout."}),
        ("gift", "dratini"): ("floccesy_dragon", "Dratini or Gible", POST_B2, {"notes": "Floccesy Town, after the Hall of Fame: Gible in Black 2, Dratini in White 2 (Lv1, with its Hidden Ability)."}),
        ("gift", "gible"): ("floccesy_dragon", "Dratini or Gible", POST_B2, {"notes": "Floccesy Town, after the Hall of Fame: Gible in Black 2, Dratini in White 2 (Lv1, with its Hidden Ability)."}),
        ("gift", "eevee"): ("eevee", "Eevee", ["badge:toxic"], {"notes": "Castelia City: a man in a building near the Pokémon Center gives Eevee (Lv10)."}),
        ("gift", "zorua"): ("zorua", "Zorua", ["badge:quake"], {"notes": "Driftveil City, from Rood of the former Team Plasma (Lv25)."}),
        ("gift", "deerling"): ("deerling", "Deerling", ["badge:quake"], {"notes": "From the Weather Institute on Route 6, in the current season's form."}),
        ("gift", "magikarp"): ("magikarp_marvelous_bridge", "Magikarp", POST_B2, {"notes": "Given on Marvelous Bridge."}),
        ("gift", "tirtouga"): ("fossil_nacrene", "Nacrene fossil", POST_B2, {"type": "fossil", "choice_group": "nacrene_fossil",
            "notes": "In Nacrene City you choose the Cover Fossil (Tirtouga) or the Plume Fossil (Archen); the Nacrene Museum revives it at Lv25. The other Fossils come from Twist Mountain and Join Avenue."}),
        ("gift", "archen"): ("fossil_nacrene", "Nacrene fossil", POST_B2, {"type": "fossil", "choice_group": "nacrene_fossil",
            "notes": "In Nacrene City you choose the Cover Fossil (Tirtouga) or the Plume Fossil (Archen); the Nacrene Museum revives it at Lv25. The other Fossils come from Twist Mountain and Join Avenue."}),
        ("gift", "omanyte"): None, ("gift", "kabuto"): None, ("gift", "aerodactyl"): None, ("gift", "lileep"): None, ("gift", "anorith"): None,
        ("gift", "cranidos"): None, ("gift", "shieldon"): None,
        ("gift-egg", "happiny"): ("happiny_egg", "Happiny egg", POST_B2, {"type": "egg", "notes": "From a Hiker at the Nacrene City gate on Route 3; hatches at Lv1."}),
        ("static", "foongus"): None, ("static", "amoonguss"): None,
        ("static", "braviary"): ("route_4_bird", "Braviary or Mandibuzz", POST_B2, {"notes": "Route 4, after the Hall of Fame: Mandibuzz in Black 2, Braviary in White 2 (Lv25)."}),
        ("static", "mandibuzz"): ("route_4_bird", "Braviary or Mandibuzz", POST_B2, {"notes": "Route 4, after the Hall of Fame: Mandibuzz in Black 2, Braviary in White 2 (Lv25)."}),
        ("static", "volcarona"): ("volcarona", "Volcarona", ["badge:quake"], {"notes": "The Relic Castle's lowest floor (Lv35), through the Relic Passage."}),
        ("static", "crustle"): ("crustle", "Crustle", ["badge:legend"], {"notes": "Two Crustle block Seaside Cave's exit (Lv42); one counts."}),
        ("static", "jellicent-male"): ("jellicent", "Jellicent", ["badge:jet", "field_move:surf"], {"notes": "In Undella Bay, in a spot that appears from spring to autumn (Lv40)."}),
        ("static", "cobalion"): ("cobalion", "Cobalion", ["badge:jet"], {"legendary": True, "notes": "Route 13 (Lv45)."}),
        ("static", "virizion"): ("virizion", "Virizion", ["badge:jet"], {"legendary": True, "notes": "Route 11 (Lv45)."}),
        ("static", "terrakion"): ("terrakion", "Terrakion", ["badge:wave"], {"legendary": True, "notes": "Route 22 (Lv45)."}),
        ("static", "uxie"): ("uxie", "Uxie", POST_B2, {"legendary": True, "notes": "Nacrene City, after the Cave of Being event (Lv65)."}),
        ("static", "mesprit"): ("mesprit", "Mesprit", POST_B2, {"legendary": True, "notes": "Celestial Tower's top, after the Cave of Being event (Lv65)."}),
        ("static", "azelf"): ("azelf", "Azelf", POST_B2, {"legendary": True, "notes": "Route 23, after the Cave of Being event (Lv65)."}),
        ("static", "heatran"): ("heatran", "Heatran", POST_B2, {"legendary": True, "notes": "Reversal Mountain's basement, after the Hall of Fame (Lv68)."}),
        ("static", "regirock"): ("regirock", "Regirock", POST_B2, {"legendary": True, "notes": "Underground Ruins (Lv65)."}),
        ("static", "registeel"): ("registeel", "Registeel", POST_B2, {"legendary": True, "key_version": "black_2",
            "notes": "Underground Ruins (Lv65), behind the Iron Key: Black 2 unlocks it after the Hall of Fame; White 2 needs it sent from Black 2 through Unova Link."}),
        ("static", "regice"): ("regice", "Regice", POST_B2, {"legendary": True, "key_version": "white_2",
            "notes": "Underground Ruins (Lv65), behind the Iceberg Key: White 2 unlocks it after the Hall of Fame; Black 2 needs it sent from White 2 through Unova Link."}),
        ("static", "regigigas"): ("regigigas", "Regigigas", ["flag:event"], {"legendary": True, "event_only": True,
            "notes": "Twist Mountain, only with Regirock, Regice and Registeel in the party, which needs both versions' keys."}),
        ("static", "cresselia"): ("cresselia", "Cresselia", POST_B2 + ["item:lunar_wing"], {"legendary": True, "notes": "Marvelous Bridge (Lv68)."}),
        ("static", "latios"): ("latios_latias", "Latios or Latias", POST_B2, {"legendary": True,
            "notes": "The Dreamyard, after the Hall of Fame: Latios in Black 2, Latias in White 2 (Lv68)."}),
        ("static", "latias"): ("latios_latias", "Latios or Latias", POST_B2, {"legendary": True,
            "notes": "The Dreamyard, after the Hall of Fame: Latios in Black 2, Latias in White 2 (Lv68)."}),
        ("static", "zekrom"): ("tao_dragon", "Zekrom or Reshiram", POST_B2 + ["item:dark_stone"], {"legendary": True,
            "notes": "Dragonspiral Tower's top (Lv70): Zekrom in Black 2 with the Dark Stone, Reshiram in White 2 with the Light Stone, both from N."}),
        ("static", "reshiram"): ("tao_dragon", "Zekrom or Reshiram", POST_B2 + ["item:light_stone"], {"legendary": True,
            "notes": "Dragonspiral Tower's top (Lv70): Zekrom in Black 2 with the Dark Stone, Reshiram in White 2 with the Light Stone, both from N."}),
        ("static", "kyurem"): ("kyurem", "Kyurem", POST_B2, {"legendary": True, "notes": "Giant Chasm's deepest cave (Lv70), after the Hall of Fame."}),
        ("static", "haxorus"): ("haxorus", "Haxorus", POST_B2, {"notes": "Nature Preserve (Lv60), reached by flying there."}),
    },
}

# Version-specific specials PokeAPI has no record of. (games, id, name, type, species, level, place, requires, options)
EXTRA_SPECIALS = [
    (("black",), "tornadus", "Roaming Tornadus", "roamer", "tornadus", 40, None, POST_BW, {"legendary": True,
        "roam": ["route_1", "route_2", "route_3", "route_4", "route_5", "route_6", "route_7", "route_8", "route_9", "route_10",
                 "route_11", "route_12", "route_13", "route_14", "route_15", "route_16", "route_17", "route_18"],
        "notes": "Released by a cutscene on Route 7 after the Hall of Fame; roams Unova's routes. Its HP and status persist between battles."}),
    (("white",), "thundurus", "Roaming Thundurus", "roamer", "thundurus", 40, None, POST_BW, {"legendary": True,
        "roam": ["route_1", "route_2", "route_3", "route_4", "route_5", "route_6", "route_7", "route_8", "route_9", "route_10",
                 "route_11", "route_12", "route_13", "route_14", "route_15", "route_16", "route_17", "route_18"],
        "notes": "Released by a cutscene on Route 7 after the Hall of Fame; roams Unova's routes. Its HP and status persist between battles."}),
]

# The in-game trades PokeAPI lists, by the species received: who asks for what. Black 2 and White 2's
# come from pokebw2's res/field/trades (nickname, OT, IVs, nature, item); Black and White's are
# PokeAPI's only.
TRADE_PLACES_B2 = {"petilil": "route_4", "cottonee": "route_4", "gigalith": "route_7", "tangrowth": "humilau_city",
                   "rotom": "route_15", "ambipom": "accumula_town", "alakazam": "accumula_town"}
TRADE_GATES_B2 = {"petilil": ["badge:insect"], "cottonee": ["badge:insect"], "gigalith": ["badge:jet"], "tangrowth": ["badge:legend"],
                  "rotom": POST_B2, "ambipom": POST_B2, "alakazam": POST_B2}
TRADE_GATES_BW = {"cottonee": ["badge:trio"], "petilil": ["badge:trio"], "basculin": ["badge:bolt"], "emolga": ["badge:jet"],
                  "rotom": POST_BW, "munchlax": POST_BW}

# Hidden Grottoes (B2W2): pokebw2's file → our place. Bulbapedia's Hidden Grotto article: an empty
# grotto refills with a 5% chance per 256 steps (more with Grotto Pass Powers).
GROTTO_PLACES = {
    "floccesy_ranch": "floccesy_ranch", "route_5": "route_5", "lostlorn_forest": "lostlorn_forest", "route_6": "route_6",
    "route_6_b": "route_6", "route_7": "route_7", "route_13": "route_13", "route_13_b": "route_13", "route_9": "route_9",
    "giant_chasm": "giant_chasm", "route_22": "route_22", "route_23": "route_23", "abundant_shrine": "abundant_shrine",
    "abundant_shrine_b": "abundant_shrine", "pinwheel_forest_b": "pinwheel_forest", "pinwheel_forest": "pinwheel_forest",
    "route_3": "route_3", "route_3_b": "route_3", "route_2": "route_2", "route_18": "route_18",
}


# --------------------------------------------------------------------- field data (trainers, items, shops, tutors)

# A zone's place name (Black 2 and White 2's res/field/places) → one of our places. A name that is already one of our
# places' names maps to it; these are the rest. ``None`` drops the zone's records (the build reports each drop). A gate or
# a link building is folded into the place it opens onto (its warps say which); Entralink, Anville Town and N's Castle
# have nothing the app shows (Anville Town is a Gen 4 leftover with one gift; N's Castle's zones are Black and White's
# and are unused in Black 2 and White 2, where Ghetsis is fought in Giant Chasm).
FIELD_PLACES = {
    "black_2_white_2": {
        "Aspertia Gate": "route_19", "Virbank Gate": "route_20", "Castelia Gate": "castelia_city", "Bridge Gate": "castelia_city",
        "Skyarrow Bridge": "castelia_city", "Marine Tube": "castelia_city", "Guidance Chamber": "mistralton_cave",
        "Musical Theater": "nimbasa_city", "Gear Station": "nimbasa_city", "PWT": "pokemon_world_tournament",
        "Shopping Mall": "shopping_mall_nine", "Black City": "black_city", "White Forest": "white_forest",
        "Entralink": None, "Anville Town": None, "N's Castle": None,
    },
}

# Places Black 2 and White 2 have that PokeAPI has no Pokémon for: (after place, id, name, kind, games or None for both).
# A new place takes the gates of the place it follows.
EXTRA_PLACES = {
    "black_2_white_2": [
        ("route_9", "shopping_mall_nine", "Shopping Mall Nine", "building", None),
        ("route_15", "black_city", "Black City", "city", ("black_2",)),
        ("route_15", "white_forest", "White Forest", "forest", ("white_2",)),
    ],
}

# Trainer classes whose records are boss rematches or story battles, listed as bosses (or left to them): never placed as a
# plain trainer.
BOSS_CLASS_PREFIXES = ("TRAINER_CLASS_LEADER_", "TRAINER_CLASS_ELITE_FOUR", "TRAINER_CLASS_CHAMPION", "TRAINER_CLASS_PKMN_TRAINER_",
                       "TRAINER_CLASS_TEAM_PLASMA_SHADOW")

# Move tutors. (move, place, requires, cost, one_time, notes, source) Black 2 and White 2's: Bulbapedia's Move Tutor article
# (checked against the species' tutor lists in pokebw2 at build time); costs are shards, in the colour the tutor takes.
SHARD_TUTORS_B2 = {
    "driftveil_city": ("red", [("covet", 2), ("bug_bite", 2), ("drill_run", 4), ("bounce", 4), ("signal_beam", 4), ("iron_head", 4),
                               ("super_fang", 6), ("uproar", 6), ("seed_bomb", 6), ("dual_chop", 6), ("low_kick", 8), ("gunk_shot", 8),
                               ("fire_punch", 10), ("thunder_punch", 10), ("ice_punch", 10)]),
    "lentimas_town": ("blue", [("last_resort", 2), ("iron_defense", 2), ("magnet_rise", 4), ("magic_coat", 4), ("block", 6),
                               ("hyper_voice", 6), ("electroweb", 6), ("icy_wind", 6), ("iron_tail", 6), ("aqua_tail", 8),
                               ("earth_power", 8), ("zen_headbutt", 8), ("foul_play", 8), ("superpower", 10), ("gravity", 10),
                               ("dragon_pulse", 10), ("dark_pulse", 10)]),
    "humilau_city": ("yellow", [("bind", 2), ("snore", 2), ("heal_bell", 4), ("knock_off", 4), ("synthesis", 6), ("roost", 6),
                                ("sky_attack", 8), ("role_play", 8), ("heat_wave", 10), ("giga_drain", 10), ("drain_punch", 10),
                                ("pain_split", 10), ("tailwind", 10)]),
    "nacrene_city": ("green", [("worry_seed", 6), ("gastro_acid", 6), ("helping_hand", 8), ("after_you", 8), ("magic_room", 8),
                               ("wonder_room", 8), ("spite", 8), ("recycle", 10), ("trick", 10), ("stealth_rock", 10), ("outrage", 10),
                               ("endeavor", 12), ("sleep_talk", 12), ("skill_swap", 12), ("snatch", 12)]),
}
# (move, place, requires, notes)
FREE_TUTORS = {
    "black_white": [
        ("grass_pledge", "driftveil_city", [], "Free. A man in his house teaches it."),
        ("fire_pledge", "driftveil_city", [], "Free. A man in his house teaches it."),
        ("water_pledge", "driftveil_city", [], "Free. A man in his house teaches it."),
        ("frenzy_plant", "route_13", [], "Free. Only a friendly, fully evolved Grass first partner (Venusaur, Meganium, Sceptile, Torterra, Serperior)."),
        ("blast_burn", "route_13", [], "Free. Only a friendly, fully evolved Fire first partner (Charizard, Typhlosion, Blaziken, Infernape, Emboar)."),
        ("hydro_cannon", "route_13", [], "Free. Only a friendly, fully evolved Water first partner (Blastoise, Feraligatr, Swampert, Empoleon, Samurott)."),
        ("draco_meteor", "opelucid_city", [], "Free. Taught by the other game's Opelucid gym leader (Drayden in White, Iris in Black); "
                                              "maximum friendship is not needed."),
        ("relic_song", "castelia_city", ["flag:event"], "Free. Only an event Meloetta, at Café Sonata."),
        ("secret_sword", "moor_of_icirrus", ["flag:event"], "Free. Only an event Keldeo, with Cobalion, Terrakion and Virizion in the party."),
    ],
    "black_2_white_2": [
        ("draco_meteor", "opelucid_city", [], "Free. Drayden teaches it; maximum friendship is not needed."),
        ("grass_pledge", "pokemon_world_tournament", [], "Free. The tutor in the Pokémon World Tournament."),
        ("fire_pledge", "pokemon_world_tournament", [], "Free. The tutor in the Pokémon World Tournament."),
        ("water_pledge", "pokemon_world_tournament", [], "Free. The tutor in the Pokémon World Tournament."),
        ("frenzy_plant", "pokemon_world_tournament", [], "Free. Only a friendly, fully evolved Grass first partner."),
        ("blast_burn", "pokemon_world_tournament", [], "Free. Only a friendly, fully evolved Fire first partner."),
        ("hydro_cannon", "pokemon_world_tournament", [], "Free. Only a friendly, fully evolved Water first partner."),
        ("relic_song", "castelia_city", ["flag:event"], "Free. Only an event Meloetta, at Café Sonata."),
    ],
}

# Items an NPC "hands over" in a script that are not placements a player can use: Dream World and Join Avenue props,
# Entralink and Pass Powers, Poké Dolls from the Youngster's show, and the dropped-item shop items.
GIFT_IGNORED = {"dropped_item_male", "dropped_item_female", "prop_case", "pass_orb", "vs_recorder", "poke_doll", "last"}
