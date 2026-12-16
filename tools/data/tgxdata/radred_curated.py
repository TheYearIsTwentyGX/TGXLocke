"""Hand-curated facts for Radical Red that the sources do not state in machine-readable form.

Everything here cites where it comes from: the official v4.1 documents (sheets in sources.lock.json),
dex.radicalred.net's data.js (the "dex"), or the ROM extraction (mbro2010/RadicalRed).
"""

# ---------------------------------------------------------------- progression

# The game's level-cap milestones, in order (dex `caps`, the same table as the ROM's level_caps.json).
# Content in the dex is keyed by "phase" k: it opens once milestone k-1 is beaten. Each milestone is
# a gate token here, so phase k is gated on MILESTONES[k-1].
MILESTONES = [
    # (dex cap name, gate token, boss id that clears it)
    ("Brock", "badge:boulder", "brock"),
    ("Archer-1", "boss:archer_mt_moon", "archer_mt_moon"),
    ("Misty", "badge:cascade", "misty"),
    ("Surge", "badge:thunder", "lt_surge"),
    ("Erika", "badge:rainbow", "erika"),
    ("Giovanni-1", "boss:giovanni_rocket_hideout", "giovanni_rocket_hideout"),
    ("Archer-2", "boss:archer_ariana_silph", "archer_ariana_silph"),
    ("Giovanni-2", "boss:giovanni_silph", "giovanni_silph"),
    ("Sabrina", "badge:marsh", "sabrina"),
    ("Koga", "badge:soul", "koga"),
    ("May", "boss:may", "may"),
    ("Blaine", "badge:volcano", "blaine"),
    ("Archer-3", "boss:archer_cerulean_cave", "archer_cerulean_cave"),
    ("Giovanni-3", "boss:giovanni_cerulean_cave", "giovanni_cerulean_cave"),
    ("Clair", "badge:earth", "clair"),
    ("Brendan", "boss:brendan_route_23", "brendan_route_23"),
    ("Elite-4", "flag:champion", "champion"),
    ("Post-Game", None, None),
]


def phase_gate(phase):
    """The gate for content that opens at a dex phase (nothing before Brock)."""
    return [] if phase <= 0 else [MILESTONES[phase - 1][1]]


# ---------------------------------------------------------------- places

# Dex area name -> (location id, area id). Locations and areas reuse FireRed's ids where the map is
# the same one. NEW_LOCATIONS and NEW_AREAS define the rest. Areas the hack added, or whose FireRed
# counterpart is not certain, get their own ids rather than a guess at a FireRed map.
AREAS = {
    "Pallet Town Player's House 1F": ("pallet_town", "pallet_town_players_house_1f"),
    "Pallet Town": ("pallet_town", "pallet_town"),
    "Pallet Town Rival's House": ("pallet_town", "pallet_town_rivals_house"),
    "Pallet Town Oak's Lab": ("pallet_town", "pallet_town_professor_oaks_lab"),
    "Route 1": ("route_1", "route1"),
    "Viridian City": ("viridian_city", "viridian_city"),
    "Viridian City Poke Center": ("viridian_city", "viridian_city_pokemon_center_1f"),
    "Viridian City Trainer School": ("viridian_city", "viridian_city_school"),
    "Viridian City Poke Mart": ("viridian_city", "viridian_city_mart"),
    "Route 21 North": ("route_21_north", "route21_north"),
    "Route 22": ("route_22", "route22"),
    "Route 2": ("route_2", "route2"),
    "Viridian Forest": ("viridian_forest", "viridian_forest"),
    "Viridian Forest Heart": ("viridian_forest", "viridian_forest_heart"),
    "Diglett's Cave 1F": ("digletts_cave", "digletts_cave_1f"),
    "Pewter City": ("pewter_city", "pewter_city"),
    "Pewter City Poke Mart": ("pewter_city", "pewter_city_mart"),
    "Pewter City Museum 1F": ("pewter_city", "pewter_city_museum_1f"),
    "Pewter City Museum 2F": ("pewter_city", "pewter_city_museum_2f"),
    "Pewter City Gym": ("pewter_city", "pewter_city_gym"),
    "Route 3": ("route_3", "route3"),
    "Route 4": ("route_4", "route4"),
    "Route 4 Poke Center": ("route_4", "route4_pokemon_center_1f"),
    "Mt. Moon 1F": ("mt_moon", "mt_moon_1f"),
    "Mt. Moon B1F": ("mt_moon", "mt_moon_b1f"),
    "Mt. Moon B2F": ("mt_moon", "mt_moon_b2f"),
    "Cerulean City": ("cerulean_city", "cerulean_city"),
    "Cerulean City Central House": ("cerulean_city", "cerulean_city_house1"),
    "Cerulean City North House": ("cerulean_city", "cerulean_city_house4"),
    "Cerulean City Bike Shop": ("cerulean_city", "cerulean_city_bike_shop"),
    "Cerulean City Poke Mart": ("cerulean_city", "cerulean_city_mart"),
    "Cerulean City Move Maniac House": ("cerulean_city", "cerulean_city_house2"),
    "Route 24": ("route_24", "route24"),
    "Route 25": ("route_25", "route25"),
    "Route 25 Bill's House": ("route_25", "route25_sea_cottage"),
    "Route 5": ("route_5", "route5"),
    "Route 5 Daycare": ("route_5", "route5_pokemon_day_care"),
    "Underground Path Route 5 Entrance": ("underground_path_5_6", "underground_path_north_entrance"),
    "Underground Path Vertical": ("underground_path_5_6", "underground_path_north_south_tunnel"),
    "Route 6": ("route_6", "route6"),
    "Vermilion City": ("vermilion_city", "vermilion_city"),
    "Vermilion City Fisherman's House": ("vermilion_city", "vermilion_city_house1"),
    "Vermilion City Pokemon Fan Club": ("vermilion_city", "vermilion_city_pokemon_fan_club"),
    "Vermilion City Central House": ("vermilion_city", "vermilion_city_house2"),
    "Vermilion City Poke Mart": ("vermilion_city", "vermilion_city_mart"),
    "Diglett's Cave B1F": ("digletts_cave", "digletts_cave_b1f"),
    "Route 2 House": ("route_2", "route2_house"),
    "Route 11": ("route_11", "route11"),
    "Route 11 Gatehouse 2F": ("route_11", "route11_east_entrance_2f"),
    "S.S. Anne Port": ("ss_anne", "ssanne_exterior"),
    "S.S. Anne 1F": ("ss_anne", "ssanne_1f_corridor"),
    "S.S. Anne 1F Room 1": ("ss_anne", "ssanne_1f_room1"),
    "S.S. Anne 1F Room 2": ("ss_anne", "ssanne_1f_room2"),
    "S.S. Anne 1F Room 3": ("ss_anne", "ssanne_1f_room3"),
    "S.S. Anne 1F Room 4": ("ss_anne", "ssanne_1f_room4"),
    "S.S. Anne 1F Room 5": ("ss_anne", "ssanne_1f_room5"),
    "S.S. Anne 1F Room 6": ("ss_anne", "ssanne_1f_room6"),
    "S.S. Anne 1F Room 7": ("ss_anne", "ssanne_1f_room7"),
    "S.S. Anne B1F": ("ss_anne", "ssanne_b1f_corridor"),
    "S.S. Anne B1F Room 1": ("ss_anne", "ssanne_b1f_room1"),
    "S.S. Anne B1F Room 2": ("ss_anne", "ssanne_b1f_room2"),
    "S.S. Anne B1F Room 3": ("ss_anne", "ssanne_b1f_room3"),
    "S.S. Anne B1F Room 4": ("ss_anne", "ssanne_b1f_room4"),
    "S.S. Anne B1F Room 5": ("ss_anne", "ssanne_b1f_room5"),
    "S.S. Anne Kitchen": ("ss_anne", "ssanne_kitchen"),
    "S.S. Anne 2F": ("ss_anne", "ssanne_2f_corridor"),
    "S.S. Anne 2F Room 1": ("ss_anne", "ssanne_2f_room1"),
    "S.S. Anne 2F Room 2": ("ss_anne", "ssanne_2f_room2"),
    "S.S. Anne 2F Room 3": ("ss_anne", "ssanne_2f_room3"),
    "S.S. Anne 2F Room 4": ("ss_anne", "ssanne_2f_room4"),
    "S.S. Anne 2F Room 5": ("ss_anne", "ssanne_2f_room5"),
    "S.S. Anne 2F Room 6": ("ss_anne", "ssanne_2f_room6"),
    "S.S. Anne Captain's Quarters": ("ss_anne", "ssanne_captains_office"),
    "Cerulean City Gym": ("cerulean_city", "cerulean_city_gym"),
    "Route 2 Gatehouse": ("route_2", "route2_east_building"),
    "Route 9": ("route_9", "route9"),
    "Route 10": ("route_10", "route10"),
    "Route 10 Poke Center": ("route_10", "route10_pokemon_center_1f"),
    "Rock Tunnel 1F": ("rock_tunnel", "rock_tunnel_1f"),
    "Rock Tunnel B1F": ("rock_tunnel", "rock_tunnel_b1f"),
    "Lavender Town Mr. Fuji's House": ("lavender_town", "lavender_town_volunteer_pokemon_house"),
    "Lavender Town EXP Farm": ("lavender_town", "lavender_town_house1"),
    "Lavender Town Poke Mart": ("lavender_town", "lavender_town_mart"),
    "Pokemon Tower 2F": ("pokemon_tower", "pokemon_tower_2f"),
    "Pokemon Tower 3F": ("pokemon_tower", "pokemon_tower_3f"),
    "Pokemon Tower 4F": ("pokemon_tower", "pokemon_tower_4f"),
    "Pokemon Tower 5F": ("pokemon_tower", "pokemon_tower_5f"),
    "Pokemon Tower 6F": ("pokemon_tower", "pokemon_tower_6f"),
    "Route 12": ("route_12", "route12"),
    "Route 12 Gatehouse 2F": ("route_12", "route12_north_entrance_2f"),
    "Route 8": ("route_8", "route8"),
    "Underground Path Horizontal": ("underground_path_7_8", "underground_path_east_west_tunnel"),
    "Route 7": ("route_7", "route7"),
    "Celadon City": ("celadon_city", "celadon_city"),
    "Celadon City Department Store 2F": ("celadon_city", "celadon_city_department_store_2f"),
    "Celadon City Department Store 3F": ("celadon_city", "celadon_city_department_store_3f"),
    "Celadon City Department Store 4F": ("celadon_city", "celadon_city_department_store_4f"),
    "Celadon City Department Store 5F": ("celadon_city", "celadon_city_department_store_5f"),
    "Celadon City Department Store 6F": ("celadon_city", "celadon_city_department_store_roof"),
    "Celadon City Mansion 1F": ("celadon_city", "celadon_city_condominiums_1f"),
    "Celadon City Mansion 2F": ("celadon_city", "celadon_city_condominiums_2f"),
    "Celadon City Mansion Roof House": ("celadon_city", "celadon_city_condominiums_roof_room"),
    "Celadon City Restaurant": ("celadon_city", "celadon_city_restaurant"),
    "Celadon City Hotel": ("celadon_city", "celadon_city_hotel"),
    "Route 16": ("route_16", "route16"),
    "Route 16 Fly HM House": ("route_16", "route16_house"),
    "Saffron City": ("saffron_city", "saffron_city"),
    "Saffron City Poke Mart": ("saffron_city", "saffron_city_mart"),
    "Saffron City Trainer Fan Club": ("saffron_city", "saffron_city_pokemon_trainer_fan_club"),
    "Saffron City Mr. Psychic's House": ("saffron_city", "saffron_city_mr_psychics_house"),
    "Saffron City Fighting Dojo": ("saffron_city", "saffron_city_dojo"),
    "Vermilion City Gym": ("vermilion_city", "vermilion_city_gym"),
    "Celadon City Gym": ("celadon_city", "celadon_city_gym"),
    "Celadon City Game Corner": ("celadon_city", "celadon_city_game_corner"),
    "Rocket Hideout B1F": ("rocket_hideout", "rocket_hideout_b1f"),
    "Rocket Hideout B2F": ("rocket_hideout", "rocket_hideout_b2f"),
    "Rocket Hideout B3F": ("rocket_hideout", "rocket_hideout_b3f"),
    "Rocket Hideout B4F": ("rocket_hideout", "rocket_hideout_b4f"),
    "Celadon City Game Corner Exchange": ("celadon_city", "celadon_city_game_corner_prize_room"),
    "Pokemon Tower 7F": ("pokemon_tower", "pokemon_tower_7f"),
    "Route 16 Gatehouse 2F": ("route_16", "route16_north_entrance_2f"),
    "Silph Co. 1F": ("silph_co", "silph_co_1f"),
    "Silph Co. 2F": ("silph_co", "silph_co_2f"),
    "Silph Co. 3F": ("silph_co", "silph_co_3f"),
    "Silph Co. 4F": ("silph_co", "silph_co_4f"),
    "Silph Co. 5F": ("silph_co", "silph_co_5f"),
    "Silph Co. 6F": ("silph_co", "silph_co_6f"),
    "Silph Co. 7F": ("silph_co", "silph_co_7f"),
    "Silph Co. 8F": ("silph_co", "silph_co_8f"),
    "Silph Co. 9F": ("silph_co", "silph_co_9f"),
    "Silph Co. 10F": ("silph_co", "silph_co_10f"),
    "Silph Co. 11F": ("silph_co", "silph_co_11f"),
    "Saffron City Gian's House 1F": ("saffron_city", "saffron_city_copycats_house_1f"),
    "Saffron City Gian's House 2F": ("saffron_city", "saffron_city_copycats_house_2f"),
    "Saffron City Western House": ("saffron_city", "saffron_city_house"),
    "Saffron City Gym": ("saffron_city", "saffron_city_gym"),
    "Route 12 Fisherman's House": ("route_12", "route12_fishing_house"),
    "Route 13": ("route_13", "route13"),
    "Route 14": ("route_14", "route14"),
    "Route 15": ("route_15", "route15"),
    "Route 15 Gatehouse 2F": ("route_15", "route15_west_entrance_2f"),
    "Route 17": ("route_17", "route17"),
    "Route 18": ("route_18", "route18"),
    "Route 18 Gatehouse 2F": ("route_18", "route18_east_entrance_2f"),
    "Fuchsia City": ("fuchsia_city", "fuchsia_city"),
    "Safari Zone": ("safari_zone", "safari_zone_area_1"),
    "Safari Zone Area 1": ("safari_zone", "safari_zone_area_1"),
    "Safari Zone Area 2": ("safari_zone", "safari_zone_area_2"),
    "Safari Zone Area 3": ("safari_zone", "safari_zone_area_3"),
    "Safari Zone Area 4": ("safari_zone", "safari_zone_area_4"),
    "Safari Zone Secret House": ("safari_zone", "safari_zone_secret_house"),
    "Fuchsia City Poke Mart": ("fuchsia_city", "fuchsia_city_mart"),
    "Fuchsia City Warden's House": ("fuchsia_city", "fuchsia_city_wardens_house"),
    "Fuchsia City Fishing Guru's House": ("fuchsia_city", "fuchsia_city_house3"),
    "Route 19": ("route_19", "route19"),
    "Fuchsia City Gym": ("fuchsia_city", "fuchsia_city_gym"),
    "Safari Zone Moltres' Den": ("safari_zone", "safari_zone_moltres_den"),
    "Power Plant": ("power_plant", "power_plant"),
    "Route 20": ("route_20", "route20"),
    # The dex's five Seafoam floors are FireRed's 1F to B4F: the official sheet calls them 1F-B4F, and
    # the dex's B5F holds Articuno, which FireRed keeps on B4F.
    "Seafoam Islands B1F": ("seafoam_islands", "seafoam_islands_1f"),
    "Seafoam Islands B2F": ("seafoam_islands", "seafoam_islands_b1f"),
    "Seafoam Islands B3F": ("seafoam_islands", "seafoam_islands_b2f"),
    "Seafoam Islands B4F": ("seafoam_islands", "seafoam_islands_b3f"),
    "Seafoam Islands B5F": ("seafoam_islands", "seafoam_islands_b4f"),
    "Cinnabar Island Poke Mart": ("cinnabar_island", "cinnabar_island_mart"),
    "Cinnabar Island Lab": ("cinnabar_island", "cinnabar_island_pokemon_lab_entrance"),
    "Cinnabar Island Lab Meeting Room": ("cinnabar_island", "cinnabar_island_pokemon_lab_lounge"),
    "Cinnabar Island Lab RnD Room": ("cinnabar_island", "cinnabar_island_pokemon_lab_research_room"),
    "Cinnabar Island Lab Testing Room": ("cinnabar_island", "cinnabar_island_pokemon_lab_experiment_room"),
    "Route 21 South": ("route_21_south", "route21_south"),
    "Cinnabar Island": ("cinnabar_island", "cinnabar_island"),
    "Pokemon Mansion 1F": ("pokemon_mansion", "pokemon_mansion_1f"),
    "Pokemon Mansion 2F": ("pokemon_mansion", "pokemon_mansion_2f"),
    "Pokemon Mansion 3F": ("pokemon_mansion", "pokemon_mansion_3f"),
    "Pokemon Mansion B1F": ("pokemon_mansion", "pokemon_mansion_b1f"),
    "Cinnabar Island Gym": ("cinnabar_island", "cinnabar_island_gym"),
    "Cerulean Cave 1F": ("cerulean_cave", "cerulean_cave_1f"),
    "Cerulean Cave 2F": ("cerulean_cave", "cerulean_cave_2f"),
    "Cerulean Cave B1F": ("cerulean_cave", "cerulean_cave_b1f"),
    "Viridian City Gym": ("viridian_city", "viridian_city_gym"),
    "Silph Co. B1F": ("silph_co_basement", "silph_co_b1f"),
    "Silph Co. Raging Bolt's Office": ("silph_co_basement", "silph_co_raging_bolts_office"),
    "Pokemon Mansion 4F": ("pokemon_mansion_4f", "pokemon_mansion_4f"),
    "Pokemon Mansion Gouging Fire's Room": ("pokemon_mansion_4f", "pokemon_mansion_gouging_fires_room"),
    "Route 23": ("route_23", "route23"),
    "Victory Road 1F": ("victory_road", "victory_road_1f"),
    "Victory Road 2F": ("victory_road", "victory_road_2f"),
    "Victory Road 3F": ("victory_road", "victory_road_3f"),
    "Indigo Plateau League Approach": ("indigo_plateau", "indigo_plateau_exterior"),
    "Pokemon League Lobby": ("indigo_plateau", "indigo_plateau_pokemon_center_1f"),
    "Pokemon League": ("indigo_plateau", "pokemon_league_champions_room"),
    "One Island": ("one_island", "one_island"),
    "Pokemon Tower 8F": ("pokemon_tower_upper", "pokemon_tower_8f"),
    "Pokemon Tower 9F": ("pokemon_tower_upper", "pokemon_tower_9f"),
    "Rock Tunnel Magearna's Chamber": ("magearnas_chamber", "rock_tunnel_magearnas_chamber"),
    "Seafoam Islands Kyogre's Chamber": ("kyogres_chamber", "seafoam_islands_kyogres_chamber"),
    "One Island Poke Center": ("one_island", "one_island_pokemon_center_1f"),
    "Treasure Beach": ("treasure_beach", "one_island_treasure_beach"),
    "Kindle Road": ("kindle_road", "one_island_kindle_road"),
    "Ember Spa": ("ember_spa", "one_island_kindle_road_ember_spa"),
    "Mt Ember Exterior": ("mt_ember", "mt_ember_exterior"),
    "Mt Ember Interior": ("mt_ember", "mt_ember_interior"),
    "Mt Ember Interior 2": ("mt_ember", "mt_ember_interior"),
    "Mt Ember Interior 3": ("mt_ember", "mt_ember_interior"),
    "Mt Ember Interior 4": ("mt_ember", "mt_ember_interior"),
    "Mt Ember Summit": ("mt_ember", "mt_ember_summit"),
    "Two Island": ("two_island", "two_island"),
    "Two Island Game Corner": ("two_island", "two_island_joyful_game_corner"),
    "Two Island House": ("two_island", "two_island_house"),
    "Cape Brink": ("cape_brink", "two_island_cape_brink"),
    "Cape Brink House": ("cape_brink", "two_island_cape_brink_house"),
    "Three Isle Port": ("three_isle_port", "three_island_port"),
    "Three Isle Path": ("three_isle_path", "three_island_dunsparce_tunnel"),
    "Three Island": ("three_island", "three_island"),
    "Three Island Poke Mart": ("three_island", "three_island_mart"),
    "Bond Bridge": ("bond_bridge", "three_island_bond_bridge"),
    "Berry Forest": ("berry_forest", "three_island_berry_forest"),
}

# FireRed's Route 21 is one location with two areas; the hack opens its north grass from the start
# (dex phase 0) and the south sea only after Koga, so they are two places here.
NEW_LOCATIONS = {
    "route_21_north": dict(name="Route 21 (north)", kind="route", region="kanto", areas=["route21_north"]),
    "route_21_south": dict(name="Route 21 (south)", kind="sea", region="kanto", areas=["route21_south"]),
    "silph_co_basement": dict(name="Silph Co. basement", kind="building", region="kanto",
                              areas=["silph_co_b1f", "silph_co_raging_bolts_office"]),
    "pokemon_mansion_4f": dict(name="Pokémon Mansion 4F", kind="building", region="kanto",
                               areas=["pokemon_mansion_4f", "pokemon_mansion_gouging_fires_room"]),
    "pokemon_tower_upper": dict(name="Pokémon Tower 8F and 9F", kind="building", region="kanto",
                                areas=["pokemon_tower_8f", "pokemon_tower_9f"]),
    "magearnas_chamber": dict(name="Rock Tunnel, Magearna's chamber", kind="cave", region="kanto",
                              areas=["rock_tunnel_magearnas_chamber"]),
    "kyogres_chamber": dict(name="Seafoam Islands, Kyogre's chamber", kind="cave", region="kanto",
                            areas=["seafoam_islands_kyogres_chamber"]),
}

NEW_AREAS = {
    "viridian_forest_heart": "Viridian Forest heart",
    "digletts_cave_1f": "Diglett's Cave 1F",
    "safari_zone_area_1": "Safari Zone area 1",
    "safari_zone_area_2": "Safari Zone area 2",
    "safari_zone_area_3": "Safari Zone area 3",
    "safari_zone_area_4": "Safari Zone area 4",
    "safari_zone_moltres_den": "Safari Zone, Moltres' den",
    "silph_co_b1f": "Silph Co. B1F",
    "silph_co_raging_bolts_office": "Raging Bolt's office",
    "pokemon_mansion_4f": "Pokémon Mansion 4F",
    "pokemon_mansion_gouging_fires_room": "Gouging Fire's room",
    "pokemon_tower_8f": "Pokémon Tower 8F",
    "pokemon_tower_9f": "Pokémon Tower 9F",
    "rock_tunnel_magearnas_chamber": "Magearna's chamber",
    "seafoam_islands_kyogres_chamber": "Kyogre's chamber",
    "mt_ember_interior": "Mt. Ember interior",
}

# FireRed areas the hack replaced with its own (FireRed's four Safari Zone areas, Mt. Ember's paths).
DROP_AREAS = {"safari_zone_center", "safari_zone_east", "safari_zone_north", "safari_zone_west",
              "mt_ember_summit_path_1f", "mt_ember_summit_path_2f", "mt_ember_summit_path_3f",
              "mt_ember_ruby_path_1f", "mt_ember_ruby_path_b1f", "mt_ember_ruby_path_b2f", "mt_ember_ruby_path_b3f",
              "mt_ember_ruby_path_b1f_stairs", "mt_ember_ruby_path_b2f_stairs", "mt_ember_ruby_path_b4f",
              "mt_ember_ruby_path_b5f", "route21_north", "route21_south"}

# FireRed locations the hack does not have: Sevii Islands 4 to 7, Tanoby and the event islands. The
# dex lists no area there and the official location sheet has none.
DROP_LOCATIONS = {"four_island", "icefall_cave", "five_island", "five_isle_meadow", "rocket_warehouse", "memorial_pillar",
                  "water_labyrinth", "resort_gorgeous", "lost_cave", "six_island", "water_path", "ruin_valley", "dotted_hole",
                  "green_path", "outcast_island", "pattern_bush", "altering_cave", "seven_island", "trainer_tower",
                  "canyon_entrance", "sevault_canyon", "tanoby_key", "tanoby_ruins", "tanoby_chambers", "birth_island",
                  "navel_rock", "route_21"}

# FireRed's own gates that still hold physically in the hack (water). Every other gate comes from
# the dex phase of the place's content.
KEEP_GATES = {"field_move:surf"}

# ---------------------------------------------------------------- bosses

# Bosses, in the official "Trainer Order" tab's order (Default Mode Bosses v4.1). `trainers` are dex
# trainer ids: one per variant, or a tuple for a tag battle. `rival` marks the starter-keyed rival
# teams (dex ids in the order Squirtle, Bulbasaur, Charmander team, which the player gets for picking
# a grass, fire or water starter respectively). `nzsav` is the boss's id in nuzlocke.app's radred
# league (domtronn/nuzlocke.data leagues/radred.txt).
# Wild tables only the official sheet has, whose numbers look doubtful: (dex area, key) -> why.
SHEET_TABLE_DOUBTS = {
    ("Route 11", "wild-surf"): "Its levels (5-40, all Tentacool) are vanilla FireRed's, unlike every other surf table here; "
                               "it may be a leftover in the documents.",
}

# The official trainer order lists 59 for these three rematches (Hardcore: "59/68"); the dex opens them with Koga's 68.
REMATCH_CAP_NOTE = ("Its team scales to your highest level. The official trainer order gives the cap as 59 (Hardcore: 59 or 68); "
                    "this uses the cap once the rematch opens after Sabrina.")

BOSSES = [
    dict(id="rival_oaks_lab", name="Rival (Oak's Lab)", kind="rival", rival=(326, 327, 328), nzsav="r1"),
    dict(id="rival_route_22_early", name="Rival (Route 22)", kind="rival", rival=(329, 330, 331), nzsav="r2", optional=True),
    dict(id="brendan_viridian_forest", name="Brendan (Viridian Forest)", kind="rival", trainers=[44], nzsav="b1"),
    dict(id="falkner", name="Falkner", kind="gym_leader", trainers=[45], nzsav="mb1",
         notes="A Johto leader in the Pewter Museum; no badge."),
    dict(id="brock", name="Brock", kind="gym_leader", badge="boulder", trainers=[414], nzsav="1"),
    dict(id="archer_mt_moon", name="Archer (Mt. Moon)", kind="evil_team", trainers=[46], nzsav="ev1"),
    dict(id="rival_cerulean", name="Rival (Cerulean City)", kind="rival", rival=(332, 333, 334), nzsav="r3"),
    dict(id="bugsy", name="Bugsy (Route 25)", kind="gym_leader", trainers=[47], nzsav="mb2", optional=True,
         notes="A Johto leader; no badge. He has a stronger team after Erika."),
    dict(id="misty", name="Misty", kind="gym_leader", badge="cascade", trainers=[415], nzsav="2"),
    dict(id="brendan_ss_anne", name="Brendan (S.S. Anne)", kind="rival", trainers=[50], nzsav="b2"),
    dict(id="whitney", name="Whitney (Route 11)", kind="gym_leader", trainers=[49], nzsav="mb3", optional=True,
         notes="A Johto leader; no badge."),
    dict(id="lt_surge", name="Lt. Surge", kind="gym_leader", badge="thunder", trainers=[416], nzsav="3"),
    dict(id="morty", name="Morty (Lavender Town)", kind="gym_leader", trainers=[52], nzsav="mb4", optional=True,
         notes="A Johto leader in Mr. Fuji's house; no badge."),
    dict(id="erika", name="Erika", kind="gym_leader", badge="rainbow", trainers=[417], nzsav="4"),
    dict(id="bugsy_rematch", name="Bugsy (Route 25, rematch)", kind="gym_leader", trainers=[8], nzsav="mb2b", optional=True,
         rematch=True),
    dict(id="giovanni_rocket_hideout", name="Giovanni (Rocket Hideout)", kind="evil_team", trainers=[348], nzsav="ev2"),
    dict(id="rival_silph", name="Rival (Silph Co.)", kind="rival", rival=(432, 433, 434), nzsav="r4"),
    dict(id="archer_ariana_silph", name="Archer and Ariana (Silph Co.)", kind="evil_team", tag=(53, 54), ally=55, nzsav="ev3",
         notes="A tag battle: Brendan fights beside you."),
    dict(id="giovanni_silph", name="Giovanni (Silph Co.)", kind="evil_team", trainers=[349], nzsav="evg2"),
    dict(id="chuck", name="Chuck (Fighting Dojo)", kind="gym_leader", trainers=[317], nzsav="mb5", optional=True,
         notes="A Johto leader in the Saffron Fighting Dojo; no badge."),
    dict(id="sabrina", name="Sabrina", kind="gym_leader", badge="marsh", trainers=[420], nzsav="5"),
    dict(id="brendan_safari_zone", name="Brendan (Safari Zone entrance)", kind="rival", trainers=[57], nzsav="b3"),
    dict(id="brock_rematch", name="Brock (rematch)", kind="gym_leader", trainers=[56], nzsav="1r", rematch=True, notes=REMATCH_CAP_NOTE),
    dict(id="misty_rematch", name="Misty (rematch)", kind="gym_leader", trainers=[48], nzsav="2r", rematch=True, notes=REMATCH_CAP_NOTE),
    dict(id="lt_surge_rematch", name="Lt. Surge (rematch)", kind="gym_leader", trainers=[51], nzsav="3r", rematch=True, notes=REMATCH_CAP_NOTE),
    dict(id="erika_rematch", name="Erika (rematch)", kind="gym_leader", trainers=[65], nzsav="4r", rematch=True, optional=True),
    dict(id="koga", name="Koga", kind="gym_leader", badge="soul", trainers=[418], nzsav="6"),
    dict(id="pryce", name="Pryce (Seafoam Islands)", kind="gym_leader", trainers=[58, 59, 60], nzsav="mb6a", optional=True,
         notes="A Johto leader; no badge. The game picks one of three teams."),
    dict(id="may", name="May (Cinnabar Island)", kind="rival", trainers=[61], nzsav="m1"),
    dict(id="jasmine", name="Jasmine (Cinnabar Lab)", kind="gym_leader", trainers=[62, 63, 64], nzsav="mb7a", optional=True,
         notes="A Johto leader; no badge. The game picks one of three teams."),
    dict(id="blaine", name="Blaine", kind="gym_leader", badge="volcano", trainers=[419], nzsav="7"),
    dict(id="archer_cerulean_cave", name="Archer (Cerulean Cave)", kind="evil_team", trainers=[67], nzsav="ev4"),
    dict(id="ariana_cerulean_cave", name="Ariana (Cerulean Cave)", kind="evil_team", trainers=[68], nzsav="ev5"),
    dict(id="giovanni_cerulean_cave", name="Giovanni (Cerulean Cave)", kind="evil_team", trainers=[69], ally=39, nzsav="ev6",
         notes="A double battle: Lance fights beside you."),
    dict(id="clair", name="Clair", kind="gym_leader", badge="earth", trainers=[74], nzsav="8",
         notes="The Viridian City gym leader in this hack."),
    dict(id="rival_route_22_late", name="Rival (Route 22)", kind="rival", rival=(435, 436, 437), nzsav="r5"),
    dict(id="brendan_route_23", name="Brendan (Route 23)", kind="rival", trainers=[26], nzsav="b4"),
    dict(id="lorelei", name="Lorelei", kind="elite_four", trainers=[77, 78], nzsav="e1a",
         notes="The game picks one of two teams."),
    dict(id="bruno", name="Bruno", kind="elite_four", trainers=[80, 81], nzsav="e2a", notes="The game picks one of two teams."),
    dict(id="agatha", name="Agatha", kind="elite_four", trainers=[83, 84], nzsav="e3a", notes="The game picks one of two teams."),
    dict(id="lance", name="Lance", kind="elite_four", trainers=[86, 87], nzsav="e4a", notes="The game picks one of two teams."),
    dict(id="champion", name="Champion", kind="champion", rival=(438, 439, 440), nzsav="ec"),
]

# Where a boss sits when the dex's areaName is not its battle place.
BOSS_PLACE = {
    "pryce": ("seafoam_islands", "seafoam_islands_b2f"),  # the official Trainer Order: "PRYCE @ SEAFOAM ISLANDS"
    "brendan_safari_zone": ("fuchsia_city", "fuchsia_city"),
    "lorelei": ("indigo_plateau", "pokemon_league_loreleis_room"),
    "bruno": ("indigo_plateau", "pokemon_league_brunos_room"),
    "agatha": ("indigo_plateau", "pokemon_league_agathas_room"),
    "lance": ("indigo_plateau", "pokemon_league_lances_room"),
    "champion": ("indigo_plateau", "pokemon_league_champions_room"),
}

# A place a boss comes after in the timeline although both open at the same level-cap stage: the
# Mansion's Secret Key opens Blaine's gym.
BOSS_AFTER = {"blaine": "pokemon_mansion"}

# The starter types, for the rival variants: the rival takes the starter that beats yours.
STARTER_TYPE = {
    "grass": ["bulbasaur", "chikorita", "treecko", "turtwig", "snivy", "chespin", "rowlet", "grookey", "sprigatito"],
    "fire": ["charmander", "cyndaquil", "torchic", "chimchar", "tepig", "fennekin", "litten", "scorbunny", "fuecoco"],
    "water": ["squirtle", "totodile", "mudkip", "piplup", "oshawott", "froakie", "popplio", "sobble", "quaxly"],
}
# dex rival tuples are (Squirtle team, Bulbasaur team, Charmander team): the rival with Charmander
# faces a grass starter, and so on.
RIVAL_FOR = {"water": 1, "fire": 0, "grass": 2}

# ---------------------------------------------------------------- name aliases

# The dex's names are the ROM's, cut to its name lengths ("Disarm Cry"); these map them onto the
# expansion's ids. Anything not here and not matched by name is one of the hack's own (a new id).
MOVE_ALIASES = {"Drain Kiss": "draining_kiss", "Disarm Cry": "disarming_voice", "Flower Guard": "flower_shield",
                "Prism Laser": "prismatic_laser", "Crafty Guard": "crafty_shield", "Inferno Parade": "infernal_parade",
                "Soupercell Slam": "supercell_slam"}
ABILITY_ALIASES = {"Neutralize Gas": "neutralizing_gas", "Electromrphosis": "electromorphosis", "Wandering Soul": "wandering_spirit"}
ITEM_ALIASES = {"Health Wing": "health_feather", "Muscle Wing": "muscle_feather", "Resist Wing": "resist_feather",
                "Genius Wing": "genius_feather", "Clever Wing": "clever_feather", "Swift Wing": "swift_feather",
                "Pretty Wing": "pretty_feather", "Leek Stick": "leek", "Charzardite X": "charizardite_x",
                "Charzardite Y": "charizardite_y", "Blastoisnite": "blastoisinite", "Kangaskanite": "kangaskhanite",
                "Aerodactlite": "aerodactylite", "Houndoomnite": "houndoominite", "Rusty Sword": "rusted_sword",
                "Rusty Shield": "rusted_shield", "Fight Memory": "fighting_memory", "Necrozium Z": "ultranecrozium_z",
                "Alorichium Z": "aloraichium_z", "Pikshunium Z": "pikashunium_z", "Galar Cuff": "galarica_cuff",
                "Galar Crown": "galarica_wreath", "Dream Patch": "ability_patch", "Link Cable": "linking_cord",
                "Whip Dream": "whipped_dream", "Jacoba Berry": "jaboca_berry", "Marang Berry": "maranga_berry",
                "Necrozmizer": "n_solarizer"}
# Species whose dex key does not normalise to the expansion's id.
SPECIES_ALIASES = {"Aegislash-Shield": "aegislash", "Screamtail": "scream_tail", "Terapagos-Terastal": "terapagos"}
# Forms the dex lists that are no Pokédex entry of their own (in-battle forms, Pikachu's costumes and
# caps, and the hack's in-battle Megas of its own forms). Data that names one uses its base form.
DROP_SPECIES = {"Pikachu-Cosplay", "Pikachu-Original", "Pikachu-Hoenn", "Pikachu-Sinnoh", "Pikachu-Unova", "Pikachu-Kalos",
                "Pikachu-Alola", "Pikachu-Partner", "Wishiwashi-Sevii-School", "Centiskorch-Sevii-Mega", "Aegislash-Blade",
                "Pikachu-Popstar", "Pikachu-Belle", "Pikachu-Rockstar", "Pikachu-Libre", "Pikachu-PhD", "Pikachu-Flying",
                "Pikachu-Surfing"}

# ---------------------------------------------------------------- gifts, statics, roamers, trades

# From the official "Pokémon Locations & Raid Dens v4.1" tabs (Gifts, Statics & Special Pokemon,
# Trades, Fossils, Egg Vendor & Game Corner), checked against the dex's fixed-* entries: every special
# here names the dex area and phase it comes from, and the build fails if the dex disagrees.
# Fields: dex area, dex kind, the dex species (key) list it must match, then the special itself.
SPECIALS = [
    dict(id="starter", type="starter", name="Starter Pokémon", area="Pallet Town Oak's Lab", kind="fixed-gift", level=5,
         choice_group="starter", notes="Choose one of 27 starters from Professor Oak."),
    dict(id="magikarp_salesman", type="gift", name="Magikarp salesman", area="Route 4 Poke Center", kind="fixed-gift", level=5,
         cost={"money": 500}, notes="Bought for ¥500 from a man in the Pokémon Center (a shiny one costs ¥75,000)."),
    dict(id="eevee_day_care", type="gift", name="Eevee (Day Care)", area="Route 5 Daycare", kind="fixed-gift", level=5,
         notes="Beat the man in a Hisui-themed battle."),
    dict(id="fossil_shards", type="fossil", name="Fossil Pokémon (shard trade)", area="Vermilion City Pokemon Fan Club",
         kind="fixed-gift", phase=2, choice_group="fossil_shards",
         notes="Trade a shard with the Hiker in the Fan Club for a fossil Pokémon; the fossils from Mt. Moon (Omanyte or "
               "Kabuto) are revived in the same building."),
    dict(id="aerodactyl_old_amber", type="fossil", name="Aerodactyl (Pewter Museum)", area="Vermilion City Pokemon Fan Club",
         kind="fixed-gift", phase=3, notes="The Old Amber from the Pewter Museum, revived in the Fan Club."),
    dict(id="starter_eggs", type="egg", name="Starter eggs (shard trade)", area="Celadon City Mansion 1F", kind="fixed-gift",
         level=1, notes="Trade a shard for a random starter egg of its colour's type, or a Yellow Shard for a costumed "
                        "Pikachu holding a Light Ball. One egg per shard."),
    dict(id="eevee_celadon", type="gift", name="Eevee (Celadon Mansion)", area="Celadon City Mansion Roof House",
         kind="fixed-gift", level=25, notes="The Poké Ball in the room on the mansion's top floor."),
    dict(id="tauros_dojo", type="gift", name="Paldean Tauros (Fighting Dojo)", area="Saffron City Fighting Dojo",
         kind="fixed-gift", level=35, choice_group="dojo_tauros", extra=["boss:chuck"],
         notes="Beat Chuck, then pick one of the two."),
    dict(id="lapras_silph", type="gift", name="Lapras (Silph Co.)", area="Silph Co. 7F", kind="fixed-gift", level=25,
         extra=["boss:rival_silph"], notes="Beat your rival, then talk to the man behind him."),
    dict(id="game_corner", type="gift", name="Game Corner Pokémon", area="Celadon City Game Corner Exchange", kind="fixed-gift",
         cost={"money": 100000}, notes="Sold for ¥100,000 each (¥200,000 shiny); the hidden ability is free to choose."),
    dict(id="finizen_misty", type="gift", name="Finizen (Misty)", area="Cerulean City Gym", kind="fixed-gift", phase=9, level=5,
         extra=["boss:misty_rematch"], notes="Beat Misty in her rematch."),
    dict(id="ogerpon_erika", type="gift", name="Ogerpon (Erika)", area="Celadon City Gym", kind="fixed-gift", level=5,
         extra=["boss:erika_rematch"], notes="Beat Erika in her rematch."),
    dict(id="kubfu", type="gift", name="Kubfu (Cerulean Cave)", area="Cerulean Cave 2F", kind="fixed-gift", level=30,
         notes="Beat Black Belt Ketchup after Team Rocket leaves; a rematch a day later gives a second one."),
    dict(id="snorlax_route_12", type="static", name="Snorlax (Route 12)", area="Route 12", kind="fixed-overworld", level=45,
         extra=["item:poke_flute"], notes="Blocks the path; wake it with the Poké Flute. Holds Leftovers."),
    dict(id="snorlax_route_16", type="static", name="Snorlax (Route 16)", area="Route 16", kind="fixed-overworld", level=45,
         extra=["item:poke_flute"], notes="Blocks the path; wake it with the Poké Flute. Holds Leftovers."),
    dict(id="virizion", type="static", name="Virizion", area="Viridian Forest Heart", kind="fixed-overworld", level=65,
         extra=["field_move:rock_smash"]),
    dict(id="cobalion", type="static", name="Cobalion", area="Mt. Moon B2F", kind="fixed-overworld", level=65,
         extra=["field_move:rock_smash"]),
    dict(id="terrakion", type="static", name="Terrakion", area="Rock Tunnel B1F", kind="fixed-overworld", level=65,
         extra=["field_move:rock_smash"]),
    dict(id="moltres", type="static", name="Moltres", area="Safari Zone Moltres' Den", kind="fixed-overworld", level=70,
         notes="Its Galarian form appears a day after Moltres is caught or knocked out."),
    dict(id="zapdos", type="static", name="Zapdos", area="Power Plant", kind="fixed-overworld", level=70,
         notes="Its Galarian form appears a day after Zapdos is caught or knocked out."),
    dict(id="keldeo", type="static", name="Keldeo", area="Seafoam Islands B2F", kind="fixed-overworld", level=70),
    dict(id="articuno", type="static", name="Articuno", area="Seafoam Islands B5F", kind="fixed-overworld", level=70,
         notes="Its Galarian form appears a day after Articuno is caught or knocked out."),
    dict(id="roamers", type="roamer", name="Roaming legendaries", area="Viridian City", kind="fixed-roaming", level=80,
         notes="They roam Kanto once you have the eighth badge and head to Route 22."),
    dict(id="raging_bolt", type="static", name="Raging Bolt", area="Silph Co. Raging Bolt's Office", kind="fixed-overworld",
         level=80, notes="In a secret area off Silph Co. 1F, open once the legendaries roam."),
    dict(id="gouging_fire", type="static", name="Gouging Fire", area="Pokemon Mansion Gouging Fire's Room", kind="fixed-overworld",
         level=80, notes="In a secret area off the Mansion's 3F, open once the legendaries roam."),
    dict(id="walking_wake", type="static", name="Walking Wake", area="Victory Road 2F", kind="fixed-overworld", level=80),
    dict(id="mewtwo", type="static", name="Mewtwo", area="Cerulean Cave B1F", kind="fixed-overworld", level=70,
         notes="After you beat the Champion."),
    dict(id="dragapult_clair", type="gift", name="Dragapult (Clair)", area="Viridian City Gym", kind="fixed-gift", level=100,
         extra=["item:z_ring"], notes="Beat Clair in her rematch; knows Spirit Shackle."),
    dict(id="drednaw_misty", type="gift", name="Drednaw (Misty)", area="Cerulean City Gym", kind="fixed-gift", phase=17, level=100,
         extra=["item:z_ring"], notes="Beat Misty in her post-game rematch; knows Shell Smash."),
    dict(id="cosmog", type="gift", name="Cosmog", area="Saffron City Gian's House 1F", kind="fixed-gift", level=50,
         extra=["item:z_ring"], notes="From the kid after his rematch, or for 50 BP at the One Island Battle Simulator."),
    dict(id="marshadow", type="static", name="Marshadow", area="Pokemon Tower 9F", kind="fixed-overworld", level=100,
         extra=["item:z_ring"], notes="After the Pokémon Tower gauntlet and Morty's rematch."),
    dict(id="magearna", type="static", name="Magearna", area="Rock Tunnel Magearna's Chamber", kind="fixed-overworld", level=90,
         extra=["item:z_ring"], notes="A secret room reached from the Power Plant's exit."),
    dict(id="kyogre", type="static", name="Kyogre", area="Seafoam Islands Kyogre's Chamber", kind="fixed-overworld", level=100,
         extra=["item:z_ring"], notes="Win the Sandshrew race on B2F, then beat Pryce in his rematch; needs the bike."),
    dict(id="pikachu_libre", type="gift", name="Pikachu (Treasure Beach)", area="Treasure Beach", kind="fixed-gift",
         species="pikachu", notes="Pikachu Libre, from Red after a four-win streak at the Battle Simulator. Always shiny."),
    dict(id="pinsir_bugsy", type="gift", name="Pinsir (Bugsy)", area="Kindle Road", kind="fixed-gift", level=100,
         notes="Beat Bugsy in his rematch; knows Extreme Speed."),
    dict(id="aerodactyl_archer", type="gift", name="Aerodactyl (Archer)", area="Mt Ember Summit", kind="fixed-gift", level=100,
         notes="Beat Archer in his rematch; knows Headlong Rush and Brave Bird."),
    dict(id="heatran", type="static", name="Heatran", area="Mt Ember Summit", kind="fixed-overworld", level=90,
         notes="After Archer's rematch."),
    dict(id="clefable_whitney", type="gift", name="Clefable (Whitney)", area="Two Island House", kind="fixed-gift", level=100,
         notes="Beat Whitney in her rematch; knows Light of Ruin."),
    dict(id="mew", type="gift", name="Mew", area="Berry Forest", kind="fixed-gift", level=100,
         notes="From Gatekeeper Owen after the Berry Forest gauntlet."),
]

# In-game trades: the Trades tab ("Looking for… / Reward"); the dex's fixed-trade entry is the reward.
TRADES = [
    dict(area="Cerulean City Central House", requested="Snom", species="Carnivine"),
    dict(area="Celadon City Restaurant", requested="Murkrow", species="Chatot"),
    dict(area="Underground Path Route 5 Entrance", requested="Carbink", species="Eiscue"),
    dict(area="Route 18 Gatehouse 2F", requested="Dedenne", species="Morpeko"),
    dict(area="Vermilion City Central House", requested="Pikipek", species="Farfetch’d-Galar"),
    dict(area="Cinnabar Island Lab Meeting Room", requested="Aegislash-Shield", species="Mimikyu"),
    dict(area="Route 11 Gatehouse 2F", requested="Florges", species="Floette-Eternal"),
    dict(area="Cinnabar Island Lab Testing Room", requested="Ursaluna", species="Ursaluna-Bloodmoon"),
    dict(area="Route 2 House", requested=None, species="Chillet",
         notes="The trade asks for a Furret; the official sheet lists the reward as \"?\"."),
]
