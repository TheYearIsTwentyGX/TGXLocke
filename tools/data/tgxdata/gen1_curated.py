"""Hand-written Red, Blue and Yellow knowledge: progression, gates, gift and static notes, bosses.

Numbers (levels, rates, parties, prices) always come from the decomps; this module only says
what they can't: the order a player meets places in, which item or HM opens them, what a
scripted Pokémon is, and which trainers are bosses. Sources for the human facts: Bulbapedia's
Kanto location pages and "Walkthrough:Pokémon Red and Blue" / "Walkthrough:Pokémon Yellow",
and nuzlocke.app's route and league lists for the boss order and import ids
(domtronn/nuzlocke.data `routes/red.txt`, `routes/yel.txt`, `leagues/rb.txt`, `leagues/yel.txt`
at commit baf5df5a).

Values that differ by game are dicts keyed by game id (`rb` for Red and Blue); `pick()` resolves them.
"""

GAMES = ("red", "blue", "yellow")


def pick(value, game):
    if isinstance(value, dict) and value and set(value) <= set(GAMES) | {"rb"}:
        if game in value:
            return value[game]
        if game in ("red", "blue") and "rb" in value:
            return value["rb"]
        return None
    return value


REGION_NAMES = {"kanto": "Kanto"}

STARTERS = {"rb": ["bulbasaur", "charmander", "squirtle"], "yellow": ["pikachu"]}

BADGES = ["boulder", "cascade", "thunder", "rainbow", "soul", "marsh", "volcano", "earth"]
BADGE_LEADERS = ["Brock", "Misty", "Lt. Surge", "Erika", "Koga", "Sabrina", "Blaine", "Giovanni"]

# Field moves -> HM; the badge each needs is read from engine/menus/start_sub_menus.asm.
FIELD_MOVES = {"cut": "hm01", "fly": "hm02", "surf": "hm03", "strength": "hm04", "flash": "hm05"}

METHOD_REQUIRES = {
    "land": [], "surf": ["field_move:surf"], "safari": [],
    "old_rod": ["item:old_rod"], "good_rod": ["item:good_rod"], "super_rod": ["item:super_rod"],
}

ALL_BADGES = [f"badge:{b}" for b in BADGES]

STORY_FLAGS = [
    {"id": "champion", "name": "Champion", "description": "Beat the Champion at the Indigo Plateau. Cerulean Cave opens.",
     "implies": ALL_BADGES},
]

# Yellow: the rival's Eevee evolves by the outcome of his first two battles (scripts/OaksLab.asm,
# scripts/Route22.asm). A run picks one; rival boss variants name it in `rival_path`.
RIVAL_PATHS = {
    "yellow": {
        "name": "Rival's Eevee",
        "description": "Your rival's Eevee evolves by how his first two battles went.",
        "options": [
            {"id": "jolteon", "name": "Jolteon", "description": "You beat him in Oak's Lab and on Route 22."},
            {"id": "flareon", "name": "Flareon", "description": "You beat him in Oak's Lab, then lost or skipped Route 22."},
            {"id": "vaporeon", "name": "Vaporeon", "description": "You lost to him in Oak's Lab."},
        ],
    },
}
# RIVAL_STARTER_JOLTEON/FLAREON/VAPOREON are 1, 2, 3 (constants/pokemon_constants.asm).
YELLOW_PATH_ORDER = ["jolteon", "flareon", "vaporeon"]

S = ["field_move:surf"]
CUT = ["field_move:cut"]
FLUTE = ["field_move:cut", "item:poke_flute"]

# (id, name, entries, region, requires, kind, extra). An entry is an indoor-group name (every map in
# that group, from constants/map_constants.asm's end_indoor_group) or a MAP_ constant (that map).
# MAP_ entries are claimed first, so a location can take maps out of a group.
LOCATIONS = [
    ("pallet_town", "Pallet Town", ["PALLET_TOWN"], "kanto", [], "town", {}),
    ("route_1", "Route 1", ["ROUTE_1"], "kanto", [], "route", {}),
    ("viridian_city", "Viridian City", ["VIRIDIAN_CITY"], "kanto", [], "city", {}),
    ("route_22", "Route 22", ["ROUTE_22"], "kanto", [], "route", {}),
    ("route_2", "Route 2", ["ROUTE_2", "MAP_VIRIDIAN_FOREST_SOUTH_GATE", "MAP_VIRIDIAN_FOREST_NORTH_GATE", "MAP_ROUTE_2_GATE",
                            "MAP_ROUTE_2_TRADE_HOUSE", "MAP_DIGLETTS_CAVE_ROUTE_2"], "kanto", [], "route", {}),
    ("viridian_forest", "Viridian Forest", ["VIRIDIAN_FOREST"], "kanto", [], "forest", {}),
    ("pewter_city", "Pewter City", ["PEWTER_CITY"], "kanto", [], "city", {}),
    ("route_3", "Route 3", ["ROUTE_3"], "kanto", [], "route", {}),
    ("mt_moon", "Mt. Moon", ["MT_MOON", "MAP_MT_MOON_POKECENTER"], "kanto", [], "cave", {}),
    ("route_4", "Route 4", ["ROUTE_4"], "kanto", [], "route", {}),
    ("cerulean_city", "Cerulean City", ["CERULEAN_CITY"], "kanto", [], "city", {}),
    ("route_24", "Route 24", ["ROUTE_24"], "kanto", [], "route", {}),
    ("route_25", "Route 25", ["ROUTE_25", "SEA_COTTAGE"], "kanto", [], "route", {}),
    ("route_5", "Route 5", ["ROUTE_5", "MAP_ROUTE_5_GATE", "MAP_UNDERGROUND_PATH_ROUTE_5", "MAP_DAYCARE"], "kanto", [], "route", {}),
    ("underground_path", "Underground Path", ["UNDERGROUND_PATH", "MAP_UNDERGROUND_PATH_ROUTE_6", "MAP_UNDERGROUND_PATH_ROUTE_7",
                                              "MAP_UNDERGROUND_PATH_ROUTE_8"], "kanto", [], "building", {}),
    ("route_6", "Route 6", ["ROUTE_6", "MAP_ROUTE_6_GATE"], "kanto", [], "route", {}),
    ("vermilion_city", "Vermilion City", ["VERMILION_CITY"], "kanto", [], "city", {}),
    ("ss_anne", "S.S. Anne", ["SS_ANNE"], "kanto", ["item:s_s_ticket"], "building", {}),
    ("route_11", "Route 11", ["ROUTE_11"], "kanto", [], "route", {}),
    ("digletts_cave", "Diglett's Cave", ["DIGLETTS_CAVE"], "kanto", [], "cave", {}),
    ("route_9", "Route 9", ["ROUTE_9"], "kanto", CUT, "route", {}),
    ("route_10", "Route 10", ["ROUTE_10"], "kanto", CUT, "route", {}),
    ("rock_tunnel", "Rock Tunnel", ["ROCK_TUNNEL"], "kanto", CUT, "cave", {}),
    ("lavender_town", "Lavender Town", ["LAVENDER_TOWN"], "kanto", CUT, "town", {}),
    ("route_8", "Route 8", ["ROUTE_8", "MAP_ROUTE_8_GATE"], "kanto", CUT, "route", {}),
    ("route_7", "Route 7", ["ROUTE_7", "MAP_ROUTE_7_GATE"], "kanto", CUT, "route", {}),
    ("celadon_city", "Celadon City", ["CELADON_CITY"], "kanto", CUT, "city", {}),
    ("rocket_hideout", "Rocket Hideout", ["ROCKET_HQ"], "kanto", CUT, "building", {}),
    ("pokemon_tower", "Pokémon Tower", ["POKEMON_TOWER"], "kanto", CUT, "building", {}),
    ("route_12", "Route 12", ["ROUTE_12"], "kanto", FLUTE, "route", {}),
    ("route_13", "Route 13", ["ROUTE_13"], "kanto", FLUTE, "route", {}),
    ("route_14", "Route 14", ["ROUTE_14"], "kanto", FLUTE, "route", {}),
    ("route_15", "Route 15", ["ROUTE_15"], "kanto", FLUTE, "route", {}),
    ("route_16", "Route 16", ["ROUTE_16"], "kanto", FLUTE, "route", {}),
    ("route_17", "Route 17", ["ROUTE_17"], "kanto", FLUTE + ["item:bicycle"], "route", {}),
    ("route_18", "Route 18", ["ROUTE_18"], "kanto", FLUTE, "route", {}),
    ("fuchsia_city", "Fuchsia City", ["FUCHSIA_CITY"], "kanto", FLUTE, "city", {}),
    ("safari_zone", "Safari Zone", ["SAFARI_ZONE"], "kanto", FLUTE, "safari", {}),
    ("saffron_city", "Saffron City", ["SAFFRON_CITY"], "kanto", CUT, "city", {}),
    ("silph_co", "Silph Co.", ["SILPH_CO"], "kanto", CUT, "building", {}),
    ("power_plant", "Power Plant", ["POWER_PLANT"], "kanto", CUT + S, "building", {}),
    ("route_19", "Route 19", ["ROUTE_19"], "kanto", FLUTE + S, "sea", {}),
    ("route_20", "Route 20", ["ROUTE_20"], "kanto", FLUTE + S, "sea", {}),
    ("seafoam_islands", "Seafoam Islands", ["SEAFOAM_ISLANDS"], "kanto", FLUTE + S, "cave", {}),
    ("cinnabar_island", "Cinnabar Island", ["CINNABAR_ISLAND"], "kanto", S, "town", {}),
    ("pokemon_mansion", "Pokémon Mansion", ["POKEMON_MANSION"], "kanto", S, "building", {}),
    ("route_21", "Route 21", ["ROUTE_21"], "kanto", S, "sea", {}),
    ("route_23", "Route 23", ["ROUTE_23"], "kanto", ALL_BADGES + S, "route", {}),
    ("victory_road", "Victory Road", ["VICTORY_ROAD"], "kanto", ALL_BADGES + S + ["field_move:strength"], "cave", {}),
    ("indigo_plateau", "Indigo Plateau", ["INDIGO_PLATEAU", "POKEMON_LEAGUE"], "kanto", ALL_BADGES + S + ["field_move:strength"], "building", {}),
    ("cerulean_cave", "Cerulean Cave", ["CERULEAN_CAVE"], "kanto", ["flag:champion"] + S, "cave", {}),
]

EXCLUDED_MAPS = {"MAP_TRADE_CENTER", "MAP_COLOSSEUM", "MAP_HALL_OF_FAME"}
POSTGAME = {"cerulean_cave"}

AREA_REQUIRES = {
    "MAP_POKEMON_TOWER_3F": ["item:silph_scope"], "MAP_POKEMON_TOWER_4F": ["item:silph_scope"],
    "MAP_POKEMON_TOWER_5F": ["item:silph_scope"], "MAP_POKEMON_TOWER_6F": ["item:silph_scope"],
    "MAP_POKEMON_TOWER_7F": ["item:silph_scope"],
    "MAP_CINNABAR_GYM": ["item:secret_key"],
    "MAP_SILPH_CO_11F": ["item:card_key"],
    "MAP_SEAFOAM_ISLANDS_B3F": ["field_move:strength"], "MAP_SEAFOAM_ISLANDS_B4F": ["field_move:strength"],
}

AREA_NAMES = {
    "MAP_SAFARI_ZONE_CENTER": "Center", "MAP_SAFARI_ZONE_EAST": "Area 1 (east)", "MAP_SAFARI_ZONE_NORTH": "Area 2 (north)",
    "MAP_SAFARI_ZONE_WEST": "Area 3 (west)", "MAP_UNDERGROUND_PATH_NORTH_SOUTH": "North–south path",
    "MAP_UNDERGROUND_PATH_WEST_EAST": "West–east path",
}

# Extra gates on single tables, by (map, method). The ghosts on Pokémon Tower 3F-7F are
# unidentified (and can't be caught) without the Silph Scope: the area gate above covers it.
TABLE_NOTES = {
    ("MAP_POKEMON_TOWER_3F", "land"): "Without the Silph Scope every Pokémon here is an unidentified ghost you can't catch.",
}
SAFARI_NOTE = ("Safari Zone: no battling. You throw Safari Balls, Bait or Rocks, and the Pokémon may run. "
               "500 steps and 30 Safari Balls a visit, for ¥500.")
SURF_NOTE = "Surfing: one table for the whole map's water."
GOOD_ROD_NOTE = "The Good Rod's two Pokémon are the same everywhere."
OLD_ROD_NOTE = "The Old Rod hooks a Lv5 Magikarp everywhere."
SUPER_ROD_NOTE = {"rb": "The Super Rod's fishing group for this map: each Pokémon in it is equally likely.",
                  "yellow": "Yellow's Super Rod: four slots per map, 40/30/20/10%."}

# ---------------------------------------------------------------- special encounters
# Gifts by (map label, SPECIES). Anything the scan of `call GivePokemon` finds that is not here
# fails the build. `species` None: the script gives a chosen species (`wCurPartySpecies`).
GIFTS = {
    ("MtMoonPokecenter", "MAGIKARP"): dict(id="magikarp", type="gift", name="Magikarp salesman", cost={"money": 500},
                                           notes="A man in the Mt. Moon Pokémon Center sells you a Magikarp for ¥500, once."),
    ("CeladonMansionRoofHouse", "EEVEE"): dict(id="eevee", type="gift", name="Eevee",
                                               notes="A Poké Ball in the room behind Celadon Mansion's roof (reached by the back stairs)."),
    ("SilphCo7F", "LAPRAS"): dict(id="lapras", type="gift", name="Lapras", requires=["item:card_key"],
                                  notes="A Silph Co. employee on 7F gives it after the Rockets take over the building."),
    ("FightingDojo", None): dict(id="fighting_dojo", type="gift", name="Hitmonlee or Hitmonchan", choice_group="fighting_dojo",
                                 species_options=["hitmonlee", "hitmonchan"],
                                 notes="Beat the Karate Master in Saffron's Fighting Dojo and pick one; the other stays."),
    ("CinnabarLabFossilRoom", None): dict(id="fossils", type="fossil", name="Fossil", species_options=[],
                                          notes="Cinnabar Lab revives a fossil. Mt. Moon's Dome or Helix Fossil (pick one) and the "
                                                "Old Amber from Pewter Museum."),
    ("CeruleanMelaniesHouse", "BULBASAUR"): dict(id="bulbasaur", type="gift", name="Bulbasaur from Melanie",
                                                 notes="Melanie in Cerulean City gives her Bulbasaur once Pikachu is happy enough with you."),
    ("Route24", "CHARMANDER"): dict(id="charmander", type="gift", name="Charmander", requires=[],
                                    notes="A boy on Route 24 gives his abandoned Charmander."),
    ("VermilionCity", "SQUIRTLE"): dict(id="squirtle", type="gift", name="Squirtle from Officer Jenny", requires=["badge:thunder"],
                                        notes="Officer Jenny in Vermilion gives Squirtle once you have the Thunder Badge."),
}

# Fossil records: the build splits the Cinnabar Lab gift into these.
FOSSILS = [
    dict(id="mt_moon_fossil", species_options=["omanyte", "kabuto"], choice_group="mt_moon_fossil", obtained_at="mt_moon",
         name="Helix or Dome Fossil", notes="Pick the Helix Fossil (Omanyte) or the Dome Fossil (Kabuto) after the Super Nerd on "
                                            "Mt. Moon B2F; Cinnabar Lab revives it."),
    dict(id="old_amber", species="aerodactyl", obtained_at="pewter_city", name="Old Amber (Aerodactyl)",
         notes="The Old Amber from the back of Pewter Museum (Cut); Cinnabar Lab revives it."),
]
FOSSIL_ITEMS = {"HELIX_FOSSIL": "OMANYTE", "DOME_FOSSIL": "KABUTO", "OLD_AMBER": "AERODACTYL"}

# Statics: map objects with a species and level, and scripted battles (`ld [wCurOpponent]` with a species).
STATICS = {
    ("Route12", "SNORLAX"): dict(id="snorlax_route_12", name="Snorlax (Route 12)", requires=["item:poke_flute"],
                                 notes="Asleep across Route 12. Wake it with the Poké Flute."),
    ("Route16", "SNORLAX"): dict(id="snorlax_route_16", name="Snorlax (Route 16)", requires=["item:poke_flute"],
                                 notes="Asleep across Route 16. Wake it with the Poké Flute."),
    ("PowerPlant", "VOLTORB"): dict(id="power_plant_voltorb", name="Voltorb (fake item)",
                                    notes="A Poké Ball on the floor that is a Voltorb in disguise."),
    ("PowerPlant", "ELECTRODE"): dict(id="power_plant_electrode", name="Electrode (fake item)",
                                      notes="A Poké Ball on the floor that is an Electrode in disguise."),
    ("PowerPlant", "ZAPDOS"): dict(id="zapdos", name="Zapdos", legendary=True, notes="At the back of the Power Plant."),
    ("SeafoamIslandsB4F", "ARTICUNO"): dict(id="articuno", name="Articuno", legendary=True,
                                            notes="In the deepest room of the Seafoam Islands: push boulders to slow the currents."),
    ("VictoryRoad2F", "MOLTRES"): dict(id="moltres", name="Moltres", legendary=True, notes="On Victory Road 2F."),
    ("CeruleanCaveB1F", "MEWTWO"): dict(id="mewtwo", name="Mewtwo", legendary=True, notes="At the bottom of Cerulean Cave."),
    ("PokemonTower6F", "RESTLESS_SOUL"): dict(id="marowak_ghost", name="Ghost (Marowak)", uncatchable=True,
                                              species="MAROWAK", requires=["item:silph_scope"],
                                              notes="Cubone's mother's ghost. It can't be caught; the Silph Scope reveals it."),
}

# Scripted wild battles that aren't encounters.
IGNORED_SCRIPTS = {
    ("ViridianCity", "WEEDLE"): "the old man's catching demonstration",
    ("ViridianCity", "RATTATA"): "the old man's catching demonstration (Yellow)",
    ("PalletTown", "STARTER"): "Oak catching Pikachu (Yellow); it becomes your starter",
}

TRADE_NOTES = "An in-game trade. You give the requested Pokémon; the one you get keeps its OT and grows faster."

# ---------------------------------------------------------------- bosses
# (id, name, kind, location, map, trainer spec, extra). The spec is (CLASS, numbers) and, for a
# rival, how its parties split: "starter" (Red and Blue: by the rival's starter in the party) or
# "path" (Yellow: party number - base = RIVAL_STARTER_* value). Map is where the battle happens.
NZ_GYM = {"brock": "1", "misty": "2", "lt_surge": "3", "erika": "4", "koga": "5", "sabrina": "6", "blaine": "7", "giovanni": "8"}


def bosses(game):
    y = game == "yellow"
    b = [
        ("rival_oaks_lab", "Rival", "rival", "pallet_town", "MAP_OAKS_LAB",
         ("RIVAL1", [1] if y else [1, 2, 3], None if y else "starter"), {"nzsav": "r1"}),
        ("rival_route_22", "Rival", "rival", "route_22", "MAP_ROUTE_22",
         ("RIVAL1", [2] if y else [4, 5, 6], None if y else "starter"), {"nzsav": "r2", "optional": True}),
        ("brock", "Brock", "gym_leader", "pewter_city", "MAP_PEWTER_GYM", ("BROCK", [1], None), {"badge": "boulder", "gym": True}),
        ("jessie_james_mt_moon", "Jessie & James", "evil_team", "mt_moon", "MAP_MT_MOON_B2F", ("ROCKET", [42], None),
         {"nzsav": "jj1", "games": ["yellow"]}),
        ("rival_cerulean", "Rival", "rival", "cerulean_city", "MAP_CERULEAN_CITY",
         ("RIVAL1", [3] if y else [7, 8, 9], None if y else "starter"), {"nzsav": "r3"}),
        ("misty", "Misty", "gym_leader", "cerulean_city", "MAP_CERULEAN_GYM", ("MISTY", [1], None), {"badge": "cascade", "gym": True}),
        ("rival_ss_anne", "Rival", "rival", "ss_anne", "MAP_SS_ANNE_2F",
         ("RIVAL2", [1] if y else [1, 2, 3], None if y else "starter"), {"nzsav": "r4"}),
        ("lt_surge", "Lt. Surge", "gym_leader", "vermilion_city", "MAP_VERMILION_GYM", ("LT_SURGE", [1], None),
         {"badge": "thunder", "gym": True}),
        ("erika", "Erika", "gym_leader", "celadon_city", "MAP_CELADON_GYM", ("ERIKA", [1], None), {"badge": "rainbow", "gym": True}),
        ("jessie_james_rocket_hideout", "Jessie & James", "evil_team", "rocket_hideout", "MAP_ROCKET_HIDEOUT_B4F",
         ("ROCKET", [43], None), {"nzsav": "jj2", "games": ["yellow"]}),
        ("giovanni_rocket_hideout", "Giovanni", "evil_team", "rocket_hideout", "MAP_ROCKET_HIDEOUT_B4F", ("GIOVANNI", [1], None),
         {"nzsav": "g1"}),
        ("rival_pokemon_tower", "Rival", "rival", "pokemon_tower", "MAP_POKEMON_TOWER_2F",
         ("RIVAL2", [2, 3, 4] if y else [4, 5, 6], "path" if y else "starter"), {"nzsav": "r5"}),
        ("jessie_james_pokemon_tower", "Jessie & James", "evil_team", "pokemon_tower", "MAP_POKEMON_TOWER_7F",
         ("ROCKET", [44], None), {"nzsav": "jj3", "games": ["yellow"]}),
        ("rival_silph_co", "Rival", "rival", "silph_co", "MAP_SILPH_CO_7F",
         ("RIVAL2", [5, 6, 7] if y else [7, 8, 9], "path" if y else "starter"), {"nzsav": "r6"}),
        ("jessie_james_silph_co", "Jessie & James", "evil_team", "silph_co", "MAP_SILPH_CO_11F",
         ("ROCKET", [45], None), {"nzsav": "jj4", "games": ["yellow"]}),
        ("giovanni_silph_co", "Giovanni", "evil_team", "silph_co", "MAP_SILPH_CO_11F", ("GIOVANNI", [2], None), {"nzsav": "g2"}),
        ("sabrina", "Sabrina", "gym_leader", "saffron_city", "MAP_SAFFRON_GYM", ("SABRINA", [1], None), {"badge": "marsh", "gym": True}),
        ("koga", "Koga", "gym_leader", "fuchsia_city", "MAP_FUCHSIA_GYM", ("KOGA", [1], None), {"badge": "soul", "gym": True}),
        ("blaine", "Blaine", "gym_leader", "cinnabar_island", "MAP_CINNABAR_GYM", ("BLAINE", [1], None), {"badge": "volcano", "gym": True}),
        ("giovanni", "Giovanni", "gym_leader", "viridian_city", "MAP_VIRIDIAN_GYM", ("GIOVANNI", [3], None), {"badge": "earth", "gym": True}),
        ("rival_route_22_late", "Rival", "rival", "route_22", "MAP_ROUTE_22",
         ("RIVAL2", [8, 9, 10] if y else [10, 11, 12], "path" if y else "starter"), {"nzsav": "r7"}),
        ("lorelei", "Lorelei", "elite_four", "indigo_plateau", "MAP_LORELEIS_ROOM", ("LORELEI", [1], None), {"nzsav": "e1"}),
        ("bruno", "Bruno", "elite_four", "indigo_plateau", "MAP_BRUNOS_ROOM", ("BRUNO", [1], None), {"nzsav": "e2"}),
        ("agatha", "Agatha", "elite_four", "indigo_plateau", "MAP_AGATHAS_ROOM", ("AGATHA", [1], None), {"nzsav": "e3"}),
        ("lance", "Lance", "elite_four", "indigo_plateau", "MAP_LANCES_ROOM", ("LANCE", [1], None), {"nzsav": "e4"}),
        ("champion", "Champion", "champion", "indigo_plateau", "MAP_CHAMPIONS_ROOM",
         ("RIVAL3", [1, 2, 3], "path" if y else "starter"), {"nzsav": "c"}),
    ]
    for x in b:
        if x[0] in NZ_GYM:
            x[6]["nzsav"] = NZ_GYM[x[0]]
    return [x for x in b if game in x[6].get("games", [game])]


# Yellow's rival path parties: the base to subtract from the party number (RIVAL2 Tower = path + 1).
PATH_BASE = {("RIVAL2", 2): 1, ("RIVAL2", 5): 4, ("RIVAL2", 8): 7, ("RIVAL3", 1): 0}

# Red and Blue: the rival takes the starter strong against yours.
RIVAL_STARTER_TO_PLAYER = {"squirtle": "charmander", "bulbasaur": "squirtle", "charmander": "bulbasaur"}

# Bosses met after a later location than their own (timeline placement).
BOSS_AFTER = {
    "rival_oaks_lab": "pallet_town",
    "rival_route_22": "route_22",
    "brock": "pewter_city",
    "jessie_james_mt_moon": "mt_moon",
    "rival_cerulean": "cerulean_city",
    "misty": "route_25",
    "rival_ss_anne": "ss_anne",
    "lt_surge": "ss_anne",
    "erika": "celadon_city",
    "giovanni_rocket_hideout": "rocket_hideout",
    "jessie_james_rocket_hideout": "rocket_hideout",
    "rival_pokemon_tower": "pokemon_tower",
    "jessie_james_pokemon_tower": "pokemon_tower",
    "rival_silph_co": "silph_co",
    "jessie_james_silph_co": "silph_co",
    "giovanni_silph_co": "silph_co",
    "sabrina": "silph_co",
    "koga": "safari_zone",
    "blaine": "pokemon_mansion",
    "giovanni": "route_21",
    "rival_route_22_late": "route_21",
    "lorelei": "indigo_plateau", "bruno": "indigo_plateau", "agatha": "indigo_plateau", "lance": "indigo_plateau",
    "champion": "indigo_plateau",
}

KEY_ITEMS = {
    "oaks_parcel": "Deliver it to Professor Oak for the Pokédex; the Viridian Mart then sells Poké Balls.",
    "s_s_ticket": "Boards the S.S. Anne in Vermilion, where the captain gives HM01 Cut.",
    "bike_voucher": "Trade it at the Cerulean Bike Shop for a Bicycle.",
    "bicycle": "Cycling Road (Routes 17 and 18).",
    "silph_scope": "Identifies the Pokémon Tower ghosts, so you can catch them and reach Mr. Fuji.",
    "poke_flute": "Wakes the Snorlax on Routes 12 and 16.",
    "lift_key": "Runs the Rocket Hideout's elevator to Giovanni on B4F.",
    "card_key": "Opens Silph Co.'s locked doors.",
    "secret_key": "Opens the Cinnabar Gym.",
    "gold_teeth": "Return them to the Safari Zone Warden for HM04 Strength.",
    "coin_case": "Holds Game Corner coins: the Celadon prizes.",
    "old_rod": "Fishing: Magikarp.", "good_rod": "Fishing: Goldeen and Poliwag.", "super_rod": "Fishing: each spot's own Pokémon.",
    "helix_fossil": "Cinnabar Lab revives it as Omanyte.", "dome_fossil": "Cinnabar Lab revives it as Kabuto.",
    "old_amber": "Cinnabar Lab revives it as Aerodactyl.",
}

# Items behind a gate their area doesn't have: Giovanni drops the Silph Scope in the room the Lift Key
# opens (the key itself lies on B4F, by the stairs), and Mr. Fuji, at the top of the Tower, needs the scope.
ITEM_REQUIRES = {"silph_scope": ["item:lift_key"], "poke_flute": ["item:silph_scope"]}

GROWTH = {"GROWTH_MEDIUM_FAST": "medium_fast", "GROWTH_SLIGHTLY_FAST": "slightly_fast", "GROWTH_SLIGHTLY_SLOW": "slightly_slow",
          "GROWTH_MEDIUM_SLOW": "medium_slow", "GROWTH_FAST": "fast", "GROWTH_SLOW": "slow"}

TYPES = ["normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "fire", "water", "grass", "electric",
         "psychic", "ice", "dragon"]
TYPE_CONST = {"PSYCHIC_TYPE": "psychic"}
