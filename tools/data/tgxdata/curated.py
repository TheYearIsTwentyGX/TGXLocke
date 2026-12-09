"""Hand-curated FRLG knowledge that the decomp cannot express on its own.

Everything numeric (levels, rates, parties, prices) still comes from the decomp;
this module only supplies *meaning*: progression order, gates, how a gift is
obtained, which boss is which. Facts that come from outside the decomp are
marked with a `source` (usually Bulbapedia) in the generated JSON.
"""

# ----------------------------------------------------------------- requirements
# Requirement tokens (see docs/data-schema.md, "Requirement tokens").
BADGES = ["boulder", "cascade", "thunder", "rainbow", "soul", "marsh", "volcano", "earth"]
BADGE_LEADERS = ["brock", "misty", "lt_surge", "erika", "koga", "sabrina", "blaine", "giovanni"]

STORY_FLAGS = [
    {"id": "champion", "name": "Entered the Hall of Fame", "description": "Beat the Elite Four and Champion for the first time."},
    {"id": "national_dex", "name": "National Pokédex", "description": "Professor Oak upgrades the Pokédex after the Hall of Fame (requires 60 Kanto species seen). Pre-National-Dex, evolutions into species past #151 are cancelled."},
    {"id": "sevii_1_3", "name": "Tri-Pass (Sevii Islands 1–3)", "description": "Bill takes you to One Island after the Volcano Badge; the Tri-Pass opens One, Two and Three Island.", "implies": ["badge:volcano"]},
    {"id": "sevii_4_7", "name": "Rainbow Pass (Sevii Islands 4–7)", "description": "Celio trades the Tri-Pass for the Rainbow Pass after you are Champion, have the National Dex and delivered the Ruby.", "implies": ["flag:champion", "flag:national_dex", "item:rainbow_pass"]},
    {"id": "sevii_quest_complete", "name": "Delivered the Sapphire", "description": "Giving Celio the Sapphire links the network machine; it removes the Cerulean Cave guard and releases the roaming legendary.", "implies": ["flag:sevii_4_7"]},
    {"id": "tanoby_key_solved", "name": "Tanoby Key puzzle solved", "description": "Solving the Strength boulder puzzle in the Tanoby Key (Sevault Canyon) opens the Tanoby Chambers' Unown.", "implies": ["flag:sevii_4_7", "field_move:strength"]},
    {"id": "event", "name": "Event distribution only", "description": "Requires a Mystery Gift / e-Reader / event ticket that is no longer distributed (Aurora Ticket, MysticTicket, Altering Cave variants). Unobtainable in normal play.", "unobtainable": True},
]

# ----------------------------------------------------------------- locations
# (id, display name, [mapsecs], region, requires, kind)
# Order of this list IS the progression order. Bosses are interleaved via TIMELINE.
# "region" groups: kanto, sevii_1_3, sevii_4_7, event.
LOCATIONS = [
    ("pallet_town", "Pallet Town", ["MAPSEC_PALLET_TOWN"], "kanto", [], "town"),
    ("route_1", "Route 1", ["MAPSEC_ROUTE_1"], "kanto", [], "route"),
    ("viridian_city", "Viridian City", ["MAPSEC_VIRIDIAN_CITY"], "kanto", [], "city"),
    ("route_22", "Route 22", ["MAPSEC_ROUTE_22"], "kanto", [], "route"),
    ("route_2", "Route 2", ["MAPSEC_ROUTE_2"], "kanto", [], "route"),
    ("viridian_forest", "Viridian Forest", ["MAPSEC_VIRIDIAN_FOREST"], "kanto", [], "forest"),
    ("pewter_city", "Pewter City", ["MAPSEC_PEWTER_CITY"], "kanto", [], "city"),
    ("route_3", "Route 3", ["MAPSEC_ROUTE_3"], "kanto", ["badge:boulder"], "route"),
    ("mt_moon", "Mt. Moon", ["MAPSEC_MT_MOON"], "kanto", ["badge:boulder"], "cave"),
    ("route_4", "Route 4", ["MAPSEC_ROUTE_4"], "kanto", ["badge:boulder"], "route"),
    ("cerulean_city", "Cerulean City", ["MAPSEC_CERULEAN_CITY"], "kanto", ["badge:boulder"], "city"),
    ("route_24", "Route 24", ["MAPSEC_ROUTE_24"], "kanto", ["badge:boulder"], "route"),
    ("route_25", "Route 25", ["MAPSEC_ROUTE_25"], "kanto", ["badge:boulder"], "route"),
    ("route_5", "Route 5", ["MAPSEC_ROUTE_5"], "kanto", ["badge:boulder"], "route"),
    ("underground_path_5_6", "Underground Path (Routes 5–6)", ["MAPSEC_UNDERGROUND_PATH"], "kanto", ["badge:boulder"], "building"),
    ("route_6", "Route 6", ["MAPSEC_ROUTE_6"], "kanto", ["badge:boulder"], "route"),
    ("vermilion_city", "Vermilion City", ["MAPSEC_VERMILION_CITY"], "kanto", ["badge:boulder"], "city"),
    ("ss_anne", "S.S. Anne", ["MAPSEC_S_S_ANNE"], "kanto", ["item:ss_ticket"], "building"),
    ("route_11", "Route 11", ["MAPSEC_ROUTE_11"], "kanto", ["badge:boulder"], "route"),
    ("digletts_cave", "Diglett's Cave", ["MAPSEC_DIGLETTS_CAVE"], "kanto", ["badge:boulder"], "cave"),
    ("route_9", "Route 9", ["MAPSEC_ROUTE_9"], "kanto", ["field_move:cut"], "route"),
    ("route_10", "Route 10", ["MAPSEC_ROUTE_10"], "kanto", ["field_move:cut"], "route"),
    ("rock_tunnel", "Rock Tunnel", ["MAPSEC_ROCK_TUNNEL"], "kanto", ["field_move:cut"], "cave"),
    ("lavender_town", "Lavender Town", ["MAPSEC_LAVENDER_TOWN"], "kanto", ["field_move:cut"], "town"),
    ("route_8", "Route 8", ["MAPSEC_ROUTE_8"], "kanto", ["field_move:cut"], "route"),
    ("underground_path_7_8", "Underground Path (Routes 7–8)", ["MAPSEC_UNDERGROUND_PATH_2"], "kanto", ["field_move:cut"], "building"),
    ("route_7", "Route 7", ["MAPSEC_ROUTE_7"], "kanto", ["field_move:cut"], "route"),
    ("celadon_city", "Celadon City", ["MAPSEC_CELADON_CITY"], "kanto", ["field_move:cut"], "city"),
    ("rocket_hideout", "Rocket Hideout", ["MAPSEC_ROCKET_HIDEOUT"], "kanto", ["field_move:cut"], "building"),
    ("pokemon_tower", "Pokémon Tower", ["MAPSEC_POKEMON_TOWER"], "kanto", ["field_move:cut"], "building"),
    ("route_12", "Route 12", ["MAPSEC_ROUTE_12"], "kanto", ["item:poke_flute"], "route"),
    ("route_13", "Route 13", ["MAPSEC_ROUTE_13"], "kanto", ["item:poke_flute"], "route"),
    ("route_14", "Route 14", ["MAPSEC_ROUTE_14"], "kanto", ["item:poke_flute"], "route"),
    ("route_15", "Route 15", ["MAPSEC_ROUTE_15"], "kanto", ["item:poke_flute"], "route"),
    ("route_16", "Route 16", ["MAPSEC_ROUTE_16"], "kanto", ["item:poke_flute"], "route"),
    ("route_17", "Route 17 (Cycling Road)", ["MAPSEC_ROUTE_17"], "kanto", ["item:poke_flute", "item:bicycle"], "route"),
    ("route_18", "Route 18", ["MAPSEC_ROUTE_18"], "kanto", ["item:poke_flute", "item:bicycle"], "route"),
    ("fuchsia_city", "Fuchsia City", ["MAPSEC_FUCHSIA_CITY"], "kanto", ["item:poke_flute"], "city"),
    ("safari_zone", "Safari Zone", ["MAPSEC_KANTO_SAFARI_ZONE"], "kanto", ["item:poke_flute"], "safari"),
    ("saffron_city", "Saffron City", ["MAPSEC_SAFFRON_CITY"], "kanto", ["item:tea"], "city"),
    ("silph_co", "Silph Co.", ["MAPSEC_SILPH_CO"], "kanto", ["item:tea"], "building"),
    ("route_19", "Route 19", ["MAPSEC_ROUTE_19"], "kanto", ["field_move:surf"], "sea"),
    ("route_20", "Route 20", ["MAPSEC_ROUTE_20"], "kanto", ["field_move:surf"], "sea"),
    ("seafoam_islands", "Seafoam Islands", ["MAPSEC_SEAFOAM_ISLANDS"], "kanto", ["field_move:surf"], "cave"),
    ("cinnabar_island", "Cinnabar Island", ["MAPSEC_CINNABAR_ISLAND"], "kanto", ["field_move:surf"], "town"),
    ("pokemon_mansion", "Pokémon Mansion", ["MAPSEC_POKEMON_MANSION"], "kanto", ["field_move:surf"], "building"),
    ("route_21", "Route 21", ["MAPSEC_ROUTE_21"], "kanto", ["field_move:surf"], "sea"),
    ("power_plant", "Power Plant", ["MAPSEC_POWER_PLANT"], "kanto", ["field_move:surf"], "building"),
    # Sevii Islands 1–3 (Tri-Pass, after Blaine)
    ("one_island", "One Island", ["MAPSEC_ONE_ISLAND"], "sevii_1_3", ["flag:sevii_1_3"], "town"),
    ("kindle_road", "Kindle Road", ["MAPSEC_KINDLE_ROAD"], "sevii_1_3", ["flag:sevii_1_3"], "route"),
    ("ember_spa", "Ember Spa", ["MAPSEC_EMBER_SPA"], "sevii_1_3", ["flag:sevii_1_3"], "building"),
    ("treasure_beach", "Treasure Beach", ["MAPSEC_TREASURE_BEACH"], "sevii_1_3", ["flag:sevii_1_3"], "route"),
    ("mt_ember", "Mt. Ember", ["MAPSEC_MT_EMBER"], "sevii_1_3", ["flag:sevii_1_3"], "cave"),
    ("two_island", "Two Island", ["MAPSEC_TWO_ISLAND"], "sevii_1_3", ["flag:sevii_1_3"], "town"),
    ("cape_brink", "Cape Brink", ["MAPSEC_CAPE_BRINK"], "sevii_1_3", ["flag:sevii_1_3", "field_move:surf"], "route"),
    ("three_island", "Three Island", ["MAPSEC_THREE_ISLAND"], "sevii_1_3", ["flag:sevii_1_3"], "town"),
    ("three_isle_port", "Three Isle Port", ["MAPSEC_THREE_ISLE_PORT"], "sevii_1_3", ["flag:sevii_1_3"], "route"),
    ("three_isle_path", "Three Isle Path", ["MAPSEC_THREE_ISLE_PATH"], "sevii_1_3", ["flag:sevii_1_3"], "cave"),
    ("bond_bridge", "Bond Bridge", ["MAPSEC_BOND_BRIDGE"], "sevii_1_3", ["flag:sevii_1_3"], "route"),
    ("berry_forest", "Berry Forest", ["MAPSEC_BERRY_FOREST"], "sevii_1_3", ["flag:sevii_1_3", "field_move:surf"], "forest"),
    # Victory Road and the League
    ("route_23", "Route 23", ["MAPSEC_ROUTE_23"], "kanto", ["badge:earth", "field_move:surf"], "route"),
    ("victory_road", "Victory Road", ["MAPSEC_KANTO_VICTORY_ROAD"], "kanto", ["badge:earth", "field_move:surf", "field_move:strength"], "cave"),
    ("indigo_plateau", "Indigo Plateau", ["MAPSEC_INDIGO_PLATEAU", "MAPSEC_POKEMON_LEAGUE"], "kanto", ["badge:earth", "field_move:strength"], "building"),
    # Post-game: Sevii Islands 4–7 (Rainbow Pass)
    ("four_island", "Four Island", ["MAPSEC_FOUR_ISLAND"], "sevii_4_7", ["flag:sevii_4_7"], "town"),
    ("icefall_cave", "Icefall Cave", ["MAPSEC_ICEFALL_CAVE"], "sevii_4_7", ["flag:sevii_4_7", "field_move:surf"], "cave"),
    ("five_island", "Five Island", ["MAPSEC_FIVE_ISLAND"], "sevii_4_7", ["flag:sevii_4_7"], "town"),
    ("five_isle_meadow", "Five Isle Meadow", ["MAPSEC_FIVE_ISLE_MEADOW"], "sevii_4_7", ["flag:sevii_4_7", "field_move:surf"], "route"),
    ("rocket_warehouse", "Rocket Warehouse", ["MAPSEC_ROCKET_WAREHOUSE"], "sevii_4_7", ["flag:sevii_4_7", "field_move:surf"], "building"),
    ("memorial_pillar", "Memorial Pillar", ["MAPSEC_MEMORIAL_PILLAR"], "sevii_4_7", ["flag:sevii_4_7", "field_move:surf"], "route"),
    ("water_labyrinth", "Water Labyrinth", ["MAPSEC_WATER_LABYRINTH"], "sevii_4_7", ["flag:sevii_4_7", "field_move:surf"], "sea"),
    ("resort_gorgeous", "Resort Gorgeous", ["MAPSEC_RESORT_GORGEOUS"], "sevii_4_7", ["flag:sevii_4_7", "field_move:surf"], "route"),
    ("lost_cave", "Lost Cave", ["MAPSEC_LOST_CAVE"], "sevii_4_7", ["flag:sevii_4_7", "field_move:surf"], "cave"),
    ("six_island", "Six Island", ["MAPSEC_SIX_ISLAND"], "sevii_4_7", ["flag:sevii_4_7"], "town"),
    ("water_path", "Water Path", ["MAPSEC_WATER_PATH"], "sevii_4_7", ["flag:sevii_4_7"], "route"),
    ("ruin_valley", "Ruin Valley", ["MAPSEC_RUIN_VALLEY"], "sevii_4_7", ["flag:sevii_4_7"], "route"),
    ("dotted_hole", "Dotted Hole", ["MAPSEC_DOTTED_HOLE"], "sevii_4_7", ["flag:sevii_4_7", "field_move:cut"], "cave"),
    ("green_path", "Green Path", ["MAPSEC_GREEN_PATH"], "sevii_4_7", ["flag:sevii_4_7"], "route"),
    ("outcast_island", "Outcast Island", ["MAPSEC_OUTCAST_ISLAND"], "sevii_4_7", ["flag:sevii_4_7", "field_move:surf"], "route"),
    ("pattern_bush", "Pattern Bush", ["MAPSEC_PATTERN_BUSH"], "sevii_4_7", ["flag:sevii_4_7"], "forest"),
    ("altering_cave", "Altering Cave", ["MAPSEC_ALTERING_CAVE"], "sevii_4_7", ["flag:sevii_4_7", "field_move:surf"], "cave"),
    ("seven_island", "Seven Island", ["MAPSEC_SEVEN_ISLAND"], "sevii_4_7", ["flag:sevii_4_7"], "town"),
    ("trainer_tower", "Trainer Tower", ["MAPSEC_TRAINER_TOWER", "MAPSEC_TRAINER_TOWER_2"], "sevii_4_7", ["flag:sevii_4_7"], "building"),
    ("canyon_entrance", "Sevault Canyon Entrance", ["MAPSEC_CANYON_ENTRANCE"], "sevii_4_7", ["flag:sevii_4_7"], "route"),
    ("sevault_canyon", "Sevault Canyon", ["MAPSEC_SEVAULT_CANYON"], "sevii_4_7", ["flag:sevii_4_7"], "route"),
    ("tanoby_key", "Tanoby Key", ["MAPSEC_TANOBY_KEY"], "sevii_4_7", ["flag:sevii_4_7"], "building"),
    ("tanoby_ruins", "Tanoby Ruins", ["MAPSEC_TANOBY_RUINS"], "sevii_4_7", ["flag:sevii_4_7", "field_move:surf"], "sea"),
    ("tanoby_chambers", "Tanoby Chambers", ["MAPSEC_MONEAN_CHAMBER", "MAPSEC_LIPTOO_CHAMBER", "MAPSEC_WEEPTH_CHAMBER", "MAPSEC_DILFORD_CHAMBER",
                                            "MAPSEC_SCUFIB_CHAMBER", "MAPSEC_RIXY_CHAMBER", "MAPSEC_VIAPOIS_CHAMBER"],
     "sevii_4_7", ["flag:tanoby_key_solved", "field_move:surf"], "cave"),
    ("cerulean_cave", "Cerulean Cave", ["MAPSEC_CERULEAN_CAVE"], "kanto", ["flag:sevii_quest_complete", "field_move:surf"], "cave"),
    # Event-only islands
    ("birth_island", "Birth Island", ["MAPSEC_BIRTH_ISLAND"], "event", ["flag:event"], "event"),
    ("navel_rock", "Navel Rock", ["MAPSEC_NAVEL_ROCK"], "event", ["flag:event"], "event"),
]
EXCLUDED_MAPSECS = {"MAPSEC_SPECIAL_AREA", "MAPSEC_SEVII_ISLE_6", "MAPSEC_SEVII_ISLE_7", "MAPSEC_SEVII_ISLE_8", "MAPSEC_SEVII_ISLE_9"}

REGION_NAMES = {
    "kanto": "Kanto",
    "sevii_1_3": "Sevii Islands 1–3",
    "sevii_4_7": "Sevii Islands 4–7 (post-game)",
    "event": "Event-only",
}
POSTGAME_LOCATIONS = {"cerulean_cave"}  # in addition to everything in sevii_4_7 / event

# Area display-name overrides (map const -> name) and extra area-level requirements.
AREA_NAMES = {
    "MAP_SAFARI_ZONE_CENTER": "Safari Zone Center",
    "MAP_SAFARI_ZONE_EAST": "Safari Zone Area 1 (East)",
    "MAP_SAFARI_ZONE_NORTH": "Safari Zone Area 2 (North)",
    "MAP_SAFARI_ZONE_WEST": "Safari Zone Area 3 (West)",
    "MAP_ROUTE21_NORTH": "Route 21 (North)",
    "MAP_ROUTE21_SOUTH": "Route 21 (South)",
    "MAP_SIX_ISLAND_ALTERING_CAVE": "Altering Cave",
    "MAP_THREE_ISLAND_DUNSPARCE_TUNNEL": "Three Isle Path (Dunsparce Tunnel)",
}
AREA_REQUIRES = {
    "MAP_FOUR_ISLAND_ICEFALL_CAVE_BACK": ["field_move:waterfall"],
    "MAP_SEAFOAM_ISLANDS_B3F": ["field_move:strength"],
    "MAP_SEAFOAM_ISLANDS_B4F": ["field_move:strength"],
    "MAP_MT_EMBER_RUBY_PATH_1F": ["field_move:strength", "field_move:rock_smash"],
    "MAP_MT_EMBER_RUBY_PATH_B1F": ["field_move:strength", "field_move:rock_smash"],
    "MAP_MT_EMBER_RUBY_PATH_B2F": ["field_move:strength", "field_move:rock_smash"],
    "MAP_MT_EMBER_RUBY_PATH_B3F": ["field_move:strength", "field_move:rock_smash"],
    "MAP_MT_EMBER_RUBY_PATH_B4F": ["field_move:strength", "field_move:rock_smash"],
    "MAP_MT_EMBER_RUBY_PATH_B5F": ["field_move:strength", "field_move:rock_smash"],
    "MAP_MT_EMBER_RUBY_PATH_B1F_STAIRS": ["field_move:strength", "field_move:rock_smash"],
    "MAP_MT_EMBER_RUBY_PATH_B2F_STAIRS": ["field_move:strength", "field_move:rock_smash"],
    "MAP_MT_EMBER_SUMMIT_PATH_1F": ["field_move:strength", "field_move:rock_smash"],
    "MAP_MT_EMBER_SUMMIT_PATH_2F": ["field_move:strength", "field_move:rock_smash"],
    "MAP_MT_EMBER_SUMMIT_PATH_3F": ["field_move:strength", "field_move:rock_smash"],
    "MAP_MT_EMBER_SUMMIT": ["field_move:strength", "field_move:rock_smash"],
}
# Areas whose *land* encounters need something beyond reaching the area.
LAND_REQUIRES = {
    # Without the Silph Scope the ghosts cannot be identified, so they cannot be caught.
    "MAP_POKEMON_TOWER_3F": ["item:silph_scope"],
    "MAP_POKEMON_TOWER_4F": ["item:silph_scope"],
    "MAP_POKEMON_TOWER_5F": ["item:silph_scope"],
    "MAP_POKEMON_TOWER_6F": ["item:silph_scope"],
    "MAP_POKEMON_TOWER_7F": ["item:silph_scope"],
}
METHOD_REQUIRES = {
    "land": [],
    "surf": ["field_move:surf"],
    "rock_smash": ["field_move:rock_smash"],
    "old_rod": ["item:old_rod"],
    "good_rod": ["item:good_rod"],
    "super_rod": ["item:super_rod"],
}

# ----------------------------------------------------------------- key items that gate things
# item id -> short description of what it unlocks (locations come from the decomp).
KEY_ITEMS = {
    "oaks_parcel": "Deliver to Oak to receive the Pokédex and Poké Balls.",
    "ss_ticket": "Board the S.S. Anne (HM01 Cut).",
    "bicycle": "Ride Cycling Road (Routes 17–18).",
    "old_rod": "Fish: Old Rod encounters.",
    "good_rod": "Fish: Good Rod encounters.",
    "super_rod": "Fish: Super Rod encounters.",
    "coin_case": "Required for the Celadon Game Corner and its prizes.",
    "itemfinder": "Finds hidden items.",
    "silph_scope": "Identify the ghosts in Pokémon Tower (needed to catch them).",
    "lift_key": "Rocket Hideout elevator.",
    "poke_flute": "Wake the Snorlax on Routes 12 and 16.",
    "tea": "Saffron City gate guards let you through.",
    "card_key": "Opens Silph Co. doors.",
    "gold_teeth": "Return to the Safari Zone Warden for HM04 Strength.",
    "secret_key": "Opens Cinnabar Gym.",
    "helix_fossil": "Revive into Omanyte at Cinnabar Lab.",
    "dome_fossil": "Revive into Kabuto at Cinnabar Lab.",
    "old_amber": "Revive into Aerodactyl at Cinnabar Lab.",
    "tri_pass": "Ferry to One, Two and Three Island.",
    "rainbow_pass": "Ferry to every Sevii Island.",
    "ruby": "Sevii quest item (Mt. Ember).",
    "sapphire": "Sevii quest item (Dotted Hole / Rocket Warehouse).",
    "town_map": "Map.",
    "vs_seeker": "Trainer rematches.",
    "fame_checker": "Flavour.",
    "teachy_tv": "Flavour.",
    "berry_pouch": "Berry storage.",
    "tm_case": "TM storage.",
}

# ----------------------------------------------------------------- non-wild encounters
# Every givemon / setwildbattle / giveegg / trade found by the decomp scan must be
# described here (the build fails otherwise), keyed by script label.
GIFTS = {
    "PalletTown_ProfessorOaksLab_EventScript_ChoseStarter": {
        "id": "starter", "type": "starter", "location": "pallet_town", "choice_group": "starter",
        "species_options": ["bulbasaur", "charmander", "squirtle"],
        "name": "Starter Pokémon", "notes": "Choose one of three from Professor Oak.",
    },
    "Route4_PokemonCenter_1F_EventScript_TryBuyMagikarp": {
        "id": "magikarp_salesman", "type": "gift", "location": "route_4", "name": "Magikarp salesman",
        "cost": {"money": 500}, "notes": "Bought from a man in the Route 4 Pokémon Center (Mt. Moon side) for ¥500.",
    },
    "CeladonCity_Condominiums_RoofRoom_EventScript_EeveeBall": {
        "id": "eevee", "type": "gift", "location": "celadon_city", "name": "Eevee",
        "notes": "Poké Ball on the table in the Celadon Condominiums roof room (back entrance).",
    },
    "SaffronCity_Dojo_EventScript_GiveHitmon": {
        "id": "fighting_dojo", "type": "gift", "location": "saffron_city", "choice_group": "fighting_dojo",
        "species_options": ["hitmonlee", "hitmonchan"], "name": "Fighting Dojo reward",
        "notes": "Beat the Karate Master; take Hitmonlee or Hitmonchan (only one).",
    },
    "SilphCo_7F_EventScript_LaprasGuy": {
        "id": "lapras", "type": "gift", "location": "silph_co", "name": "Lapras",
        "notes": "From a Silph employee on 7F after beating the rival there.",
    },
    "CinnabarIsland_PokemonLab_ExperimentRoom_EventScript_GiveOmanyte": {
        "id": "fossil_helix", "type": "fossil", "location": "cinnabar_island", "choice_group": "mt_moon_fossil", "name": "Omanyte (Helix Fossil)",
        "requires": ["item:helix_fossil"], "obtained_at": "mt_moon",
        "notes": "Helix Fossil picked in Mt. Moon B2F (choose Helix OR Dome), revived at the Cinnabar Lab.",
    },
    "CinnabarIsland_PokemonLab_ExperimentRoom_EventScript_GiveKabuto": {
        "id": "fossil_dome", "type": "fossil", "location": "cinnabar_island", "choice_group": "mt_moon_fossil", "name": "Kabuto (Dome Fossil)",
        "requires": ["item:dome_fossil"], "obtained_at": "mt_moon",
        "notes": "Dome Fossil picked in Mt. Moon B2F (choose Helix OR Dome), revived at the Cinnabar Lab.",
    },
    "CinnabarIsland_PokemonLab_ExperimentRoom_EventScript_GiveAerodactyl": {
        "id": "fossil_amber", "type": "fossil", "location": "cinnabar_island", "name": "Aerodactyl (Old Amber)",
        "requires": ["item:old_amber"], "obtained_at": "pewter_city",
        "notes": "Old Amber from the Pewter Museum back entrance (needs Cut), revived at the Cinnabar Lab.",
    },
    "FiveIsland_WaterLabyrinth_EventScript_TryGiveEgg": {
        "id": "togepi_egg", "type": "egg", "location": "water_labyrinth", "name": "Togepi Egg", "level": 5,
        "notes": "From the old man in the Water Labyrinth if your lead Pokémon has max friendship. Hatches at Lv5.",
    },
}

STATICS = {
    "Route12_EventScript_Snorlax": {"id": "snorlax_route_12", "location": "route_12", "requires": ["item:poke_flute"], "name": "Snorlax (Route 12)"},
    "Route16_EventScript_Snorlax": {"id": "snorlax_route_16", "location": "route_16", "requires": ["item:poke_flute"], "name": "Snorlax (Route 16)"},
    "PowerPlant_EventScript_Electrode1": {"id": "electrode_power_plant_1", "location": "power_plant", "requires": [], "name": "Electrode (Power Plant, fake item 1)"},
    "PowerPlant_EventScript_Electrode2": {"id": "electrode_power_plant_2", "location": "power_plant", "requires": [], "name": "Electrode (Power Plant, fake item 2)"},
    "PowerPlant_EventScript_Zapdos": {"id": "zapdos", "location": "power_plant", "requires": [], "name": "Zapdos", "legendary": True},
    "SeafoamIslands_B4F_EventScript_Articuno": {"id": "articuno", "location": "seafoam_islands", "requires": ["field_move:strength"], "name": "Articuno", "legendary": True},
    "MtEmber_Summit_EventScript_Moltres": {"id": "moltres", "location": "mt_ember", "requires": ["field_move:strength", "field_move:rock_smash"], "name": "Moltres", "legendary": True},
    "CeruleanCave_B1F_EventScript_Mewtwo": {"id": "mewtwo", "location": "cerulean_cave", "requires": [], "name": "Mewtwo", "legendary": True},
    "ThreeIsland_BerryForest_EventScript_Lostelle": {"id": "hypno_berry_forest", "location": "berry_forest", "requires": [], "name": "Hypno (Berry Forest)",
                                                    "notes": "Lostelle's kidnapper. Story battle; it can be caught."},
    "PokemonTower_6F_EventScript_MarowakGhost": {"id": "marowak_ghost", "location": "pokemon_tower", "requires": ["item:silph_scope"], "name": "Marowak's ghost",
                                                "uncatchable": True, "notes": "Scripted battle; cannot be caught (balls are dodged)."},
    "BirthIsland_Exterior_EventScript_Deoxys": {"id": "deoxys", "location": "birth_island", "requires": ["flag:event"], "name": "Deoxys", "legendary": True,
                                               "event_only": True, "notes": "Needs the Aurora Ticket event item."},
    "NavelRock_Base_EventScript_Lugia": {"id": "lugia", "location": "navel_rock", "requires": ["flag:event"], "name": "Lugia", "legendary": True,
                                        "event_only": True, "notes": "Needs the MysticTicket event item."},
    "NavelRock_Summit_EventScript_HoOh": {"id": "ho_oh", "location": "navel_rock", "requires": ["flag:event"], "name": "Ho-Oh", "legendary": True,
                                         "event_only": True, "notes": "Needs the MysticTicket event item."},
}

TRADE_NOTES = "In-game trade: the received Pokémon has the same level as the one you hand over (src/trade_scene.c)."

ROAMERS = {
    # player's starter -> roamer (src/roamer.c GetRoamerSpecies)
    "notes": "Released when the Sapphire is delivered to Celio (special InitRoamer). Roams Kanto routes; Lv50; flees every turn.",
}

# ----------------------------------------------------------------- tutors
# Each FRLG move tutor teaches its move once per save file (FLAG_TUTOR_*); the
# location comes from the decomp. Only add a note here when it is verified.
TUTOR_NOTES = {}
ULTIMATE_TUTOR = {
    "location": "cape_brink", "area": "two_island_cape_brink_house",
    "moves": {"frenzy_plant": ["venusaur"], "blast_burn": ["charizard"], "hydro_cannon": ["blastoise"]},
    "one_time": False,
    "notes": "The old woman at Cape Brink teaches the fully-evolved Kanto starters their ultimate move, requires max friendship. Repeatable.",
    "source": "src/party_menu.c (FRLG starter move tutor) + Bulbapedia",
}

# ----------------------------------------------------------------- bosses / timeline
# The TIMELINE interleaves locations and bosses in progression order. Bosses are
# listed by group key; `variants` maps the PLAYER'S starter to a trainer constant.
RIVAL_FOR_PLAYER = {"bulbasaur": "CHARMANDER", "charmander": "SQUIRTLE", "squirtle": "BULBASAUR"}


def rival_variants(stem):
    return {p: f"TRAINER_{stem}_{r}" for p, r in RIVAL_FOR_PLAYER.items()}


BOSSES = [
    # id, name, kind, location, trainer(s), extra
    ("rival_oaks_lab", "Rival (Oak's Lab)", "rival", "pallet_town", rival_variants("RIVAL_OAKS_LAB"), {}),
    ("rival_route_22_early", "Rival (Route 22, optional)", "rival", "route_22", rival_variants("RIVAL_ROUTE22_EARLY"), {"optional": True}),
    ("brock", "Brock", "gym_leader", "pewter_city", "TRAINER_LEADER_BROCK", {"badge": "boulder", "gym": 1}),
    ("rival_cerulean", "Rival (Cerulean City)", "rival", "cerulean_city", rival_variants("RIVAL_CERULEAN"), {}),
    ("misty", "Misty", "gym_leader", "cerulean_city", "TRAINER_LEADER_MISTY", {"badge": "cascade", "gym": 2}),
    ("rival_ss_anne", "Rival (S.S. Anne)", "rival", "ss_anne", rival_variants("RIVAL_SS_ANNE"), {}),
    ("lt_surge", "Lt. Surge", "gym_leader", "vermilion_city", "TRAINER_LEADER_LT_SURGE", {"badge": "thunder", "gym": 3}),
    ("erika", "Erika", "gym_leader", "celadon_city", "TRAINER_LEADER_ERIKA", {"badge": "rainbow", "gym": 4}),
    ("giovanni_rocket_hideout", "Giovanni (Rocket Hideout)", "evil_team", "rocket_hideout", "TRAINER_BOSS_GIOVANNI", {}),
    ("rival_pokemon_tower", "Rival (Pokémon Tower)", "rival", "pokemon_tower", rival_variants("RIVAL_POKEMON_TOWER"), {}),
    ("koga", "Koga", "gym_leader", "fuchsia_city", "TRAINER_LEADER_KOGA", {"badge": "soul", "gym": 5}),
    ("rival_silph_co", "Rival (Silph Co.)", "rival", "silph_co", rival_variants("RIVAL_SILPH"), {}),
    ("giovanni_silph_co", "Giovanni (Silph Co.)", "evil_team", "silph_co", "TRAINER_BOSS_GIOVANNI_2", {}),
    ("sabrina", "Sabrina", "gym_leader", "saffron_city", "TRAINER_LEADER_SABRINA", {"badge": "marsh", "gym": 6}),
    ("blaine", "Blaine", "gym_leader", "cinnabar_island", "TRAINER_LEADER_BLAINE", {"badge": "volcano", "gym": 7}),
    ("giovanni_viridian_gym", "Giovanni (Viridian Gym)", "gym_leader", "viridian_city", "TRAINER_LEADER_GIOVANNI", {"badge": "earth", "gym": 8}),
    ("rival_route_22_late", "Rival (Route 22)", "rival", "route_22", rival_variants("RIVAL_ROUTE22_LATE"), {}),
    ("lorelei", "Lorelei", "elite_four", "indigo_plateau", "TRAINER_ELITE_FOUR_LORELEI", {}),
    ("bruno", "Bruno", "elite_four", "indigo_plateau", "TRAINER_ELITE_FOUR_BRUNO", {}),
    ("agatha", "Agatha", "elite_four", "indigo_plateau", "TRAINER_ELITE_FOUR_AGATHA", {}),
    ("lance", "Lance", "elite_four", "indigo_plateau", "TRAINER_ELITE_FOUR_LANCE", {}),
    ("champion", "Champion (Rival)", "champion", "indigo_plateau", rival_variants("CHAMPION_FIRST"), {}),
    ("rocket_admin_warehouse_1", "Rocket Admin (Rocket Warehouse)", "evil_team", "rocket_warehouse", "TRAINER_TEAM_ROCKET_ADMIN", {"postgame": True}),
    ("rocket_admin_warehouse_2", "Rocket Admin (Rocket Warehouse)", "evil_team", "rocket_warehouse", "TRAINER_TEAM_ROCKET_ADMIN_2", {"postgame": True}),
    ("lorelei_rematch", "Lorelei (rematch)", "elite_four", "indigo_plateau", "TRAINER_ELITE_FOUR_LORELEI_2", {"postgame": True, "rematch": True}),
    ("bruno_rematch", "Bruno (rematch)", "elite_four", "indigo_plateau", "TRAINER_ELITE_FOUR_BRUNO_2", {"postgame": True, "rematch": True}),
    ("agatha_rematch", "Agatha (rematch)", "elite_four", "indigo_plateau", "TRAINER_ELITE_FOUR_AGATHA_2", {"postgame": True, "rematch": True}),
    ("lance_rematch", "Lance (rematch)", "elite_four", "indigo_plateau", "TRAINER_ELITE_FOUR_LANCE_2", {"postgame": True, "rematch": True}),
    ("champion_rematch", "Champion (rematch)", "champion", "indigo_plateau", rival_variants("CHAMPION_REMATCH"), {"postgame": True, "rematch": True}),
]

# Timeline: after which location row each boss appears (bosses not listed here go
# right after their own location row, in BOSSES order).
BOSS_AFTER = {
    "lt_surge": "ss_anne",                   # the gym needs Cut (HM01 from the S.S. Anne)
    "sabrina": "silph_co",                   # Saffron Gym opens once Silph Co. is freed
    "rival_route_22_late": "berry_forest",   # after Giovanni, on the way to Route 23
    "giovanni_viridian_gym": "berry_forest",
    "rocket_admin_warehouse_1": "rocket_warehouse",
    "lorelei_rematch": "cerulean_cave",
    "bruno_rematch": "cerulean_cave",
    "agatha_rematch": "cerulean_cave",
    "lance_rematch": "cerulean_cave",
    "champion_rematch": "cerulean_cave",
}

# Version exclusives are *derived* by the build (species obtainable in one version's
# wild tables / gifts / statics / prizes / trades but not the other's, closed over
# evolution families). validate.py spot-checks well-known ones.
