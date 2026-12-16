"""Hand-curated HeartGold and SoulSilver facts the decomp does not state as data: story order, gates, bosses.

Everything numeric (species, levels, rates, parties, prices) comes from pret/pokeheartgold through
``hgss.py``. What is here is the progression a run follows, written the way the Platinum and Gen 2
builds write theirs:

- ``LOCATIONS`` lists places in story order. Each names the map sections (``MAPSEC_*`` in
  ``src/data/map_headers.h``) it covers, or single maps (``MAP_*``) taken out of another section.
  A section a run never visits is listed in ``EXCLUDED_MAPSECS``; the build fails on one that is
  neither placed nor excluded.
- Gates are coarse: a place needs what the story needs to reach it the first time, and an area (a
  map) inside it adds what that floor needs. Field moves need the badges ``src/field_move.c``
  checks. Human context: Bulbapedia's HGSS walkthrough and location pages.

Values that differ by game are dicts keyed by game id; ``pick()`` resolves them.
"""

GAMES = ("heartgold", "soulsilver")


def pick(value, game):
    if isinstance(value, dict) and value and set(value) <= set(GAMES):
        return value.get(game)
    return value


REGION_NAMES = {"johto": "Johto", "kanto": "Kanto", "event": "Event"}

PLAYERS = [{"id": "ethan", "name": "Ethan", "gender": "male"}, {"id": "lyra", "name": "Lyra", "gender": "female"}]
STARTERS = ["chikorita", "cyndaquil", "totodile"]
# Silver takes the starter strong against the player's.
RIVAL_STARTER = {"chikorita": "cyndaquil", "cyndaquil": "totodile", "totodile": "chikorita"}

JOHTO_BADGES = ["zephyr", "hive", "plain", "fog", "storm", "mineral", "glacier", "rising"]
KANTO_BADGES = ["boulder", "cascade", "thunder", "rainbow", "soul", "marsh", "volcano", "earth"]
BADGES = JOHTO_BADGES + KANTO_BADGES
BADGE_LEADERS = ["Falkner", "Bugsy", "Whitney", "Morty", "Chuck", "Jasmine", "Pryce", "Clair",
                 "Brock", "Misty", "Lt. Surge", "Erika", "Janine", "Sabrina", "Blaine", "Blue"]
BADGE_BOSS = dict(zip(BADGES, ["falkner", "bugsy", "whitney", "morty", "chuck", "jasmine", "pryce", "clair",
                               "brock", "misty", "lt_surge", "erika", "janine", "sabrina", "blaine", "blue"]))

# Field moves: the badge src/field_move.c checks for each (FieldMove_Check*), and its HM.
FIELD_MOVE_BADGE = {"cut": "hive", "fly": "storm", "surf": "fog", "strength": "plain", "rock_smash": "zephyr",
                    "waterfall": "rising", "rock_climb": "earth", "whirlpool": "glacier"}
HM_FOR = {"cut": "hm01", "fly": "hm02", "surf": "hm03", "strength": "hm04", "whirlpool": "hm05", "rock_smash": "hm06",
          "waterfall": "hm07", "rock_climb": "hm08"}
FIELD_MOVES = ["rock_smash", "cut", "strength", "surf", "fly", "whirlpool", "waterfall", "rock_climb"]

B = lambda n: f"badge:{n}"  # noqa: E731
FM = lambda n: f"field_move:{n}"  # noqa: E731
BOSS = lambda n: f"boss:{n}"  # noqa: E731

# Headbutt is a move tutor's in HGSS (Ilex Forest, free), not a TM: Ilex Forest opens once Proton leaves
# the Slowpoke Well. It is written as a field move with that gate, as Gen 2 writes TM02.
HEADBUTT = {"requires": [BOSS("proton_slowpoke_well")], "badge": None, "hm": None,
            "notes": "The Ilex Forest move tutor teaches Headbutt for free."}

JOHTO_ALL = [B(b) for b in JOHTO_BADGES]
ALL_BADGES = [B(b) for b in BADGES]

STORY_FLAGS = [
    {"id": "champion", "name": "Champion", "implies": JOHTO_ALL,
     "description": "Beat Lance at the Indigo Plateau. Professor Elm then gives the S.S. Ticket to Kanto."},
    {"id": "national_dex", "name": "National Pokédex", "implies": ["flag:champion"],
     "description": "Professor Oak upgrades the Pokédex at Olivine's port, before the first S.S. Aqua sailing after the Hall "
                    "of Fame (NatDexFlagAction then EnableMassOutbreaks, scr_seq_0152_P01R0101.s). It turns on mass outbreaks "
                    "(swarms), the radio's Hoenn and Sinnoh Sound, and the Bug-Catching Contest's weekday Pokémon."},
    {"id": "expn_card", "name": "Poké Flute channel",
     "description": "The Lavender Radio Tower's director gives the EXPN Card once the Power Plant's Machine Part is "
                    "returned; its Poké Flute channel wakes Snorlax."},
    {"id": "event", "name": "Event", "unobtainable": True,
     "description": "A distribution event normal play can't reach: the GS Ball (Celebi), the Enigma Stone's "
                    "Sinjoh Ruins (Arceus), the Pokéwalker's event courses."},
]

METHOD_REQUIRES = {
    "land": [], "surf": [FM("surf")], "rock_smash": [FM("rock_smash")], "headbutt": [FM("headbutt")],
    "old_rod": ["item:old_rod"], "good_rod": ["item:good_rod"], "super_rod": ["item:super_rod"], "safari": [],
}

# Story stages, cumulative: what every place from there on needs.
ILEX = [BOSS("proton_slowpoke_well")]
GOLDENROD = ILEX + [FM("cut")]
ECRUTEAK = GOLDENROD + ["item:squirtbottle"]
CIANWOOD = ECRUTEAK + [FM("surf")]
BLACKTHORN = ECRUTEAK + [B("glacier")]
KANTO = ["flag:champion"]
# Route 27, Tohjo Falls and Route 26 lead to the League: Surf, Whirlpool and Waterfall, then the eight Johto badges.
LEAGUE = CIANWOOD + [FM("whirlpool"), FM("waterfall")] + JOHTO_ALL

# (id, name, entries, region, requires, kind, extra). An entry is a MAPSEC_* suffix (every map of that
# section) or a MAP_* constant (that map, claimed before sections). extra: area_requires {MAP: [...]},
# postgame, games (only in those games).
LOCATIONS = [
    ("new_bark_town", "New Bark Town", ["NEW_BARK_TOWN"], "johto", [], "town", {}),
    ("route_29", "Route 29", ["ROUTE_29"], "johto", [], "route", {}),
    ("cherrygrove_city", "Cherrygrove City", ["CHERRYGROVE_CITY"], "johto", [], "city", {}),
    ("route_30", "Route 30", ["ROUTE_30"], "johto", [], "route", {}),
    ("route_31", "Route 31", ["ROUTE_31"], "johto", [], "route", {}),
    ("dark_cave", "Dark Cave", ["DARK_CAVE"], "johto", [], "cave",
     {"area_requires": {"MAP_DARK_CAVE_ROUTE_45_SIDE": [B("glacier")]}}),
    ("violet_city", "Violet City", ["VIOLET_CITY"], "johto", [], "city", {}),
    ("sprout_tower", "Sprout Tower", ["SPROUT_TOWER"], "johto", [], "building", {}),
    ("route_32", "Route 32", ["ROUTE_32"], "johto", [B("zephyr")], "route", {}),
    ("ruins_of_alph", "Ruins of Alph", ["RUINS_OF_ALPH"], "johto", [], "building",
     {"area_requires": {"MAP_RUINS_OF_ALPH_UNDERGROUND_HALL_SINJOH_EVENT": ["flag:event"],
                        "MAP_RUINS_OF_ALPH_HALL_ENTRANCE_SINJOH_EVENT": ["flag:event"],
                        "MAP_RUINS_OF_ALPH_UNDERGROUND_HALL_SINJOH_EVENT_2": ["flag:event"]}}),
    ("union_cave", "Union Cave", ["UNION_CAVE"], "johto", [B("zephyr")], "cave", {"area_requires": {"MAP_UNION_CAVE_B2F": [FM("surf")]}}),
    ("route_33", "Route 33", ["ROUTE_33"], "johto", [B("zephyr")], "route", {}),
    ("azalea_town", "Azalea Town", ["AZALEA_TOWN"], "johto", [B("zephyr")], "town", {}),
    ("slowpoke_well", "Slowpoke Well", ["SLOWPOKE_WELL"], "johto", [B("zephyr")], "cave", {"area_requires": {"MAP_SLOWPOKE_WELL_B2F": [FM("strength")]}}),
    ("ilex_forest", "Ilex Forest", ["ILEX_FOREST"], "johto", ILEX, "forest", {}),
    ("route_34", "Route 34", ["ROUTE_34"], "johto", GOLDENROD, "route", {}),
    ("goldenrod_city", "Goldenrod City", ["GOLDENROD_CITY", "GLOBAL_TERMINAL"], "johto", GOLDENROD, "city", {}),
    ("goldenrod_tunnel", "Goldenrod Tunnel", ["GOLDENROD_TUNNEL", "MAP_GOLDENROD_TUNNEL_B2F", "MAP_GOLDENROD_TUNNEL_WAREHOUSE",
                                              "MAP_GOLDENROD_DEPARTMENT_STORE_BASEMENT"], "johto", GOLDENROD, "building",
     {"area_requires": {"MAP_GOLDENROD_TUNNEL_B2F": ["item:basement_key"], "MAP_GOLDENROD_TUNNEL_WAREHOUSE": ["item:basement_key"]}}),
    ("route_35", "Route 35", ["ROUTE_35"], "johto", GOLDENROD, "route", {}),
    ("pokeathlon_dome", "Pokéathlon Dome", ["POKEATHLON_DOME"], "johto", GOLDENROD, "building", {}),
    ("national_park", "National Park", ["NATIONAL_PARK"], "johto", GOLDENROD, "route", {}),
    ("route_36", "Route 36", ["ROUTE_36"], "johto", [B("zephyr")], "route", {}),
    ("route_37", "Route 37", ["ROUTE_37"], "johto", ECRUTEAK, "route", {}),
    ("ecruteak_city", "Ecruteak City", ["ECRUTEAK_CITY", "JUBILIFE_CITY"], "johto", ECRUTEAK, "city", {}),
    ("burned_tower", "Burned Tower", ["BURNED_TOWER"], "johto", ECRUTEAK, "building", {}),
    ("bellchime_trail", "Bellchime Trail", ["BELLCHIME_TRAIL"], "johto", ECRUTEAK, "route", {}),
    ("route_38", "Route 38", ["ROUTE_38"], "johto", ECRUTEAK, "route", {}),
    ("route_39", "Route 39", ["ROUTE_39"], "johto", ECRUTEAK, "route", {}),
    ("olivine_city", "Olivine City", ["OLIVINE_CITY"], "johto", ECRUTEAK, "city", {}),
    ("olivine_lighthouse", "Glitter Lighthouse", ["LIGHTHOUSE"], "johto", ECRUTEAK, "building", {}),
    ("route_40", "Route 40", ["ROUTE_40"], "johto", CIANWOOD, "sea", {}),
    ("battle_frontier", "Battle Frontier", ["BATTLE_FRONTIER", "FRONTIER_ACCESS", "BATTLE_TOWER", "BATTLE_FACTORY", "BATTLE_HALL",
                                            "BATTLE_CASTLE", "BATTLE_ARCADE"], "johto", CIANWOOD, "city", {}),
    ("route_41", "Route 41", ["ROUTE_41"], "johto", CIANWOOD, "sea", {}),
    ("whirl_islands", "Whirl Islands", ["WHIRL_ISLANDS"], "johto", CIANWOOD, "cave",
     {"area_requires": {"MAP_WHIRL_ISLANDS_B1F": [FM("whirlpool")], "MAP_WHIRL_ISLANDS_B2F": [FM("whirlpool")],
                        "MAP_WHIRL_ISLANDS_B3F": [FM("whirlpool")],
                        "MAP_WHIRL_ISLANDS_B3F_LUGIA_CAVE": {"heartgold": [FM("whirlpool"), "item:silver_wing"] + ALL_BADGES,
                                                             "soulsilver": [FM("whirlpool"), "item:tidal_bell"]}}}),
    ("cianwood_city", "Cianwood City", ["CIANWOOD_CITY"], "johto", CIANWOOD, "city", {}),
    ("route_47", "Route 47", ["ROUTE_47"], "johto", CIANWOOD, "route", {}),
    ("cliff_cave", "Cliff Cave", ["CLIFF_CAVE"], "johto", CIANWOOD, "cave", {}),
    ("cliff_edge_gate", "Cliff Edge Gate", ["CLIFF_EDGE_GATE"], "johto", CIANWOOD, "building", {}),
    ("route_48", "Route 48", ["ROUTE_48"], "johto", CIANWOOD, "route", {}),
    ("safari_zone", "Safari Zone", ["SAFARI_ZONE_GATE", "SAFARI_ZONE"], "johto", CIANWOOD, "safari", {}),
    ("route_42", "Route 42", ["ROUTE_42"], "johto", ECRUTEAK, "route", {}),
    ("mt_mortar", "Mt. Mortar", ["MT_MORTAR"], "johto", ECRUTEAK, "cave",
     {"area_requires": {"MAP_MOUNT_MORTAR_1F_BACK": [FM("waterfall")], "MAP_MOUNT_MORTAR_2F": [FM("waterfall")],
                        "MAP_MOUNT_MORTAR_B1F": [FM("strength")]}}),
    ("mahogany_town", "Mahogany Town", ["MAHOGANY_TOWN"], "johto", ECRUTEAK, "town", {}),
    ("route_43", "Route 43", ["ROUTE_43"], "johto", ECRUTEAK, "route", {}),
    ("lake_of_rage", "Lake of Rage", ["LAKE_OF_RAGE"], "johto", ECRUTEAK, "route", {}),
    ("team_rocket_hq", "Team Rocket HQ", ["TEAM_ROCKET_HQ"], "johto", ECRUTEAK + [B("mineral")], "building", {}),
    ("radio_tower", "Radio Tower", ["RADIO_TOWER"], "johto", ECRUTEAK + [B("glacier")], "building", {}),
    # HeartGold: the Kimono Girls' Clear Bell opens the tower to Ho-Oh. SoulSilver: the Rainbow Wing, from the old man in
    # Pewter City once all 16 badges are in hand (scr_seq_0750_T03.s).
    ("bell_tower", "Bell Tower", ["BELL_TOWER"], "johto",
     {"heartgold": ECRUTEAK + ["item:clear_bell"], "soulsilver": KANTO + ALL_BADGES + ["item:rainbow_wing"]}, "building", {}),
    ("route_44", "Route 44", ["ROUTE_44"], "johto", BLACKTHORN, "route", {}),
    ("ice_path", "Ice Path", ["ICE_PATH"], "johto", BLACKTHORN, "cave", {"area_requires": {"MAP_ICE_PATH_B2F": [FM("strength")]}}),
    ("blackthorn_city", "Blackthorn City", ["BLACKTHORN_CITY"], "johto", BLACKTHORN, "city", {}),
    ("dragons_den", "Dragon's Den", ["DRAGONS_DEN"], "johto", BLACKTHORN + [FM("surf")], "cave", {}),
    ("route_45", "Route 45", ["ROUTE_45"], "johto", BLACKTHORN, "route", {}),
    ("route_46", "Route 46", ["ROUTE_46"], "johto", [], "route", {}),
    ("route_27", "Route 27", ["ROUTE_27"], "johto", CIANWOOD + [FM("whirlpool")], "route", {}),
    ("tohjo_falls", "Tohjo Falls", ["TOHJO_FALLS"], "johto", CIANWOOD + [FM("whirlpool"), FM("waterfall")], "cave", {}),
    ("route_26", "Route 26", ["ROUTE_26"], "johto", CIANWOOD + [FM("whirlpool"), FM("waterfall")], "route", {}),
    ("victory_road", "Victory Road", ["VICTORY_ROAD_JK"], "johto", LEAGUE, "cave", {}),
    ("pokemon_league", "Pokémon League", ["POKEMON_LEAGUE", "INDIGO_PLATEAU"], "johto", LEAGUE, "building", {}),
    # Kanto, after the Hall of Fame: the S.S. Aqua from Olivine to Vermilion.
    ("ss_aqua", "S.S. Aqua", ["SS_AQUA"], "kanto", KANTO + ["item:s_s_ticket"], "building", {"postgame": True}),
    ("vermilion_city", "Vermilion City", ["VERMILION_CITY"], "kanto", KANTO, "city", {"postgame": True}),
    ("route_6", "Route 6", ["ROUTE_6"], "kanto", KANTO, "route", {"postgame": True}),
    ("route_5", "Route 5", ["ROUTE_5"], "kanto", KANTO, "route", {"postgame": True}),
    ("saffron_city", "Saffron City", ["SAFFRON_CITY"], "kanto", KANTO, "city", {"postgame": True}),
    ("route_7", "Route 7", ["ROUTE_7"], "kanto", KANTO, "route", {"postgame": True}),
    ("celadon_city", "Celadon City", ["CELADON_CITY"], "kanto", KANTO, "city", {"postgame": True}),
    ("route_8", "Route 8", ["ROUTE_8"], "kanto", KANTO, "route", {"postgame": True}),
    ("lavender_town", "Lavender Town", ["LAVENDER_TOWN"], "kanto", KANTO, "town", {"postgame": True}),
    ("route_10", "Route 10", ["ROUTE_10"], "kanto", KANTO, "route", {"postgame": True}),
    ("rock_tunnel", "Rock Tunnel", ["ROCK_TUNNEL"], "kanto", KANTO, "cave", {"postgame": True}),
    ("route_9", "Route 9", ["ROUTE_9"], "kanto", KANTO, "route", {"postgame": True}),
    ("power_plant", "Power Plant", ["POWER_PLANT"], "kanto", KANTO, "building", {"postgame": True}),
    ("cerulean_city", "Cerulean City", ["CERULEAN_CITY"], "kanto", KANTO, "city", {"postgame": True}),
    ("route_24", "Route 24", ["ROUTE_24"], "kanto", KANTO, "route", {"postgame": True}),
    ("route_25", "Route 25", ["ROUTE_25"], "kanto", KANTO, "route", {"postgame": True}),
    ("route_4", "Route 4", ["ROUTE_4"], "kanto", KANTO, "route", {"postgame": True}),
    ("mt_moon", "Mt. Moon", ["MT_MOON"], "kanto", KANTO, "cave", {"postgame": True}),
    ("route_3", "Route 3", ["ROUTE_3"], "kanto", KANTO, "route", {"postgame": True}),
    ("pewter_city", "Pewter City", ["PEWTER_CITY"], "kanto", KANTO, "city", {"postgame": True}),
    ("route_2", "Route 2", ["ROUTE_2"], "kanto", KANTO, "route", {"postgame": True,
                                                                   "area_requires": {"MAP_ROUTE_2_EAST": [FM("cut")]}}),
    ("viridian_forest", "Viridian Forest", ["VIRIDIAN_FOREST"], "kanto", KANTO, "forest", {"postgame": True}),
    ("diglett_s_cave", "Diglett's Cave", ["DIGLETTS_CAVE"], "kanto", KANTO, "cave", {"postgame": True}),
    ("route_11", "Route 11", ["ROUTE_11"], "kanto", KANTO, "route", {"postgame": True}),
    ("route_12", "Route 12", ["ROUTE_12"], "kanto", KANTO, "route", {"postgame": True}),
    ("route_13", "Route 13", ["ROUTE_13"], "kanto", KANTO, "route", {"postgame": True}),
    ("route_14", "Route 14", ["ROUTE_14"], "kanto", KANTO, "route", {"postgame": True}),
    ("route_15", "Route 15", ["ROUTE_15"], "kanto", KANTO, "route", {"postgame": True}),
    ("fuchsia_city", "Fuchsia City", ["FUCHSIA_CITY"], "kanto", KANTO, "city", {"postgame": True}),
    ("route_16", "Route 16", ["ROUTE_16"], "kanto", KANTO, "route", {"postgame": True}),
    ("route_17", "Route 17", ["ROUTE_17"], "kanto", KANTO + ["item:bicycle"], "route", {"postgame": True}),
    ("route_18", "Route 18", ["ROUTE_18"], "kanto", KANTO, "route", {"postgame": True}),
    ("route_19", "Route 19", ["ROUTE_19"], "kanto", KANTO, "sea", {"postgame": True}),
    ("route_20", "Route 20", ["ROUTE_20"], "kanto", KANTO + [FM("surf")], "sea", {"postgame": True}),
    ("seafoam_islands", "Seafoam Islands", ["SEAFOAM_ISLANDS"], "kanto", KANTO + [FM("surf")], "cave", {"postgame": True}),
    ("cinnabar_island", "Cinnabar Island", ["CINNABAR_ISLAND"], "kanto", KANTO + [FM("surf")], "town", {"postgame": True}),
    ("route_21", "Route 21", ["ROUTE_21"], "kanto", KANTO + [FM("surf")], "sea", {"postgame": True}),
    ("pallet_town", "Pallet Town", ["PALLET_TOWN"], "kanto", KANTO, "town", {"postgame": True}),
    ("route_1", "Route 1", ["ROUTE_1"], "kanto", KANTO, "route", {"postgame": True}),
    ("viridian_city", "Viridian City", ["VIRIDIAN_CITY"], "kanto", KANTO, "city", {"postgame": True}),
    ("route_22", "Route 22", ["ROUTE_22"], "kanto", KANTO, "route", {"postgame": True}),
    ("route_28", "Route 28", ["ROUTE_28"], "kanto", KANTO + ALL_BADGES, "route", {"postgame": True}),
    ("mt_silver", "Mt. Silver", ["MT_SILVER", "MT_SILVER_CAVE"], "kanto", KANTO + ALL_BADGES, "cave",
     {"postgame": True, "area_requires": {"MAP_MOUNT_SILVER_CAVE_2F": [FM("waterfall")], "MAP_MOUNT_SILVER_CAVE_3F": [FM("waterfall")],
                                          "MAP_MOUNT_SILVER_CAVE_SUMMIT": [FM("waterfall")],
                                          "MAP_MOUNT_SILVER_CAVE_MOLTRES_CHAMBER": [FM("rock_climb")]}}),
    ("cerulean_cave", "Cerulean Cave", ["CERULEAN_CAVE"], "kanto", KANTO + [FM("surf"), BOSS("red")], "cave", {"postgame": True}),
    # After Red: Mr. Pokémon's orbs open the Embedded Tower on Route 47.
    ("embedded_tower", "Embedded Tower", ["EMBEDDED_TOWER"], "johto", CIANWOOD + [BOSS("red")], "cave", {"postgame": True}),
    ("sinjoh_ruins", "Sinjoh Ruins", ["SINJOH_RUINS"], "event", ["flag:event"], "event", {"postgame": True}),
]

# Map sections no run visits as a place: link rooms, unused maps, Pal Park, Rotom's room.
EXCLUDED_MAPSECS = {"MYSTERY_ZONE", "PAL_PARK", "ROTOMS_ROOM", "FIGHT_AREA", "BATTLE_PARK"}

# Bosses in story order: (id, name, kind, location, trainer spec, extra). A spec is a trainer constant, a
# list of constants (a combined record: fought back to back), or "RIVAL" with the battle's map: the
# three Silver trainers there, keyed by the player's starter. extra: badge, gym (map), optional,
# postgame, rematch, nzsav, after (timeline: after that location), notes.
BOSSES = [
    ("rival_cherrygrove", "Rival (Cherrygrove City)", "rival", "cherrygrove_city", ("RIVAL", "MAP_CHERRYGROVE"), {"nzsav": "r1", "after": "route_30"}),
    ("elder_li", "Elder Li", "rival", "sprout_tower", "TRAINER_ELDER_LI", {"nzsav": "li", "optional": True}),
    ("falkner", "Falkner", "gym_leader", "violet_city", "TRAINER_LEADER_FALKNER_FALKNER", {"badge": "zephyr", "gym": "MAP_VIOLET_GYM", "after": "sprout_tower"}),
    ("proton_slowpoke_well", "Executive Proton (Slowpoke Well)", "evil_team", "slowpoke_well", "TRAINER_EXECUTIVE_PROTON_PROTON", {"nzsav": "proton1"}),
    ("bugsy", "Bugsy", "gym_leader", "azalea_town", "TRAINER_LEADER_BUGSY_BUGSY", {"badge": "hive", "gym": "MAP_AZALEA_GYM", "after": "slowpoke_well"}),
    ("rival_azalea", "Rival (Azalea Town)", "rival", "azalea_town", ("RIVAL", "MAP_AZALEA"), {"nzsav": "r2", "after": "slowpoke_well"}),
    ("whitney", "Whitney", "gym_leader", "goldenrod_city", "TRAINER_LEADER_WHITNEY", {"badge": "plain", "gym": "MAP_GOLDENROD_GYM", "after": "goldenrod_tunnel"}),
    ("rival_burned_tower", "Rival (Burned Tower)", "rival", "burned_tower", ("RIVAL", "MAP_BURNED_TOWER_1F"), {"nzsav": "r3"}),
    ("morty", "Morty", "gym_leader", "ecruteak_city", "TRAINER_LEADER_MORTY_MORTY", {"badge": "fog", "gym": "MAP_ECRUTEAK_GYM", "after": "burned_tower"}),
    ("eusine", "Eusine", "rival", "cianwood_city", "TRAINER_MYSTERY_MAN_EUSINE", {"nzsav": "eusine", "optional": True}),
    ("chuck", "Chuck", "gym_leader", "cianwood_city", "TRAINER_LEADER_CHUCK_CHUCK", {"badge": "storm", "gym": "MAP_CIANWOOD_GYM"}),
    ("jasmine", "Jasmine", "gym_leader", "olivine_city", "TRAINER_LEADER_JASMINE_JASMINE", {"badge": "mineral", "gym": "MAP_OLIVINE_GYM", "after": "safari_zone"}),
    ("petrel_rocket_hq", "Executive Petrel (Rocket HQ)", "evil_team", "team_rocket_hq", "TRAINER_EXECUTIVE_PETREL_PETREL_2", {"nzsav": "petrel1"}),
    ("ariana_rocket_hq", "Executive Ariana (Rocket HQ)", "evil_team", "team_rocket_hq", "TRAINER_EXECUTIVE_ARIANA_ARIANA_2",
     {"nzsav": "ariana1", "notes": "A multi battle: you and Lance against Ariana and a Grunt."}),
    ("pryce", "Pryce", "gym_leader", "mahogany_town", "TRAINER_LEADER_PRYCE_PRYCE", {"badge": "glacier", "gym": "MAP_MAHOGANY_GYM_LEADER_ROOM", "after": "team_rocket_hq"}),
    ("petrel_radio_tower", "Executive Petrel (Radio Tower)", "evil_team", "radio_tower", "TRAINER_EXECUTIVE_PETREL_PETREL", {"nzsav": "petrel2"}),
    ("proton_radio_tower", "Executive Proton (Radio Tower)", "evil_team", "radio_tower", "TRAINER_EXECUTIVE_PROTON_PROTON_2", {"nzsav": "proton2"}),
    ("rival_goldenrod_tunnel", "Rival (Goldenrod Tunnel)", "rival", "goldenrod_tunnel", ("RIVAL", "MAP_GOLDENROD_TUNNEL_B2F"), {"nzsav": "r4", "after": "radio_tower"}),
    ("ariana_radio_tower", "Executive Ariana (Radio Tower)", "evil_team", "radio_tower", "TRAINER_EXECUTIVE_ARIANA_ARIANA", {"nzsav": "ariana2", "after": "radio_tower"}),
    ("archer", "Executive Archer", "evil_team", "radio_tower", "TRAINER_EXECUTIVE_ARCHER_ARCHER", {"nzsav": "archer", "after": "radio_tower"}),
    ("kimono_girls", "Kimono Girls", "rival", "ecruteak_city",
     ["TRAINER_KIMONO_GIRL_ZUKI", "TRAINER_KIMONO_GIRL_NAOKO", "TRAINER_KIMONO_GIRL_MIKI", "TRAINER_KIMONO_GIRL_SAYO", "TRAINER_KIMONO_GIRL_KUNI"],
     {"nzsav": "kimono", "after": "radio_tower", "gym": "MAP_ECRUTEAK_DANCE_THEATER"}),
    ("clair", "Clair", "gym_leader", "blackthorn_city", "TRAINER_LEADER_CLAIR_CLAIR", {"badge": "rising", "gym": "MAP_BLACKTHORN_GYM", "after": "ice_path"}),
    ("rival_victory_road", "Rival (Victory Road)", "rival", "victory_road", ("RIVAL", "MAP_VICTORY_ROAD_3F"), {"nzsav": "r5"}),
    ("will", "Will", "elite_four", "pokemon_league", "TRAINER_ELITE_FOUR_WILL_WILL", {"gym": "MAP_POKEMON_LEAGUE_WILL_ROOM", "nzsav": "e1"}),
    ("koga", "Koga", "elite_four", "pokemon_league", "TRAINER_ELITE_FOUR_KOGA_KOGA", {"gym": "MAP_POKEMON_LEAGUE_KOGA_ROOM", "nzsav": "e2"}),
    ("bruno", "Bruno", "elite_four", "pokemon_league", "TRAINER_ELITE_FOUR_BRUNO_BRUNO", {"gym": "MAP_POKEMON_LEAGUE_BRUNO_ROOM", "nzsav": "e3"}),
    ("karen", "Karen", "elite_four", "pokemon_league", "TRAINER_ELITE_FOUR_KAREN_KAREN", {"gym": "MAP_POKEMON_LEAGUE_KAREN_ROOM", "nzsav": "e4"}),
    ("lance", "Lance", "champion", "pokemon_league", "TRAINER_CHAMPION_LANCE", {"gym": "MAP_POKEMON_LEAGUE_LANCE_ROOM", "nzsav": "c"}),
    # Kanto
    ("lt_surge", "Lt. Surge", "gym_leader", "vermilion_city", "TRAINER_LEADER_LT_SURGE_LT__SURGE", {"badge": "thunder", "gym": "MAP_VERMILION_GYM", "nzsav": "k1"}),
    ("sabrina", "Sabrina", "gym_leader", "saffron_city", "TRAINER_LEADER_SABRINA_SABRINA", {"badge": "marsh", "gym": "MAP_SAFFRON_GYM", "nzsav": "k2"}),
    ("erika", "Erika", "gym_leader", "celadon_city", "TRAINER_LEADER_ERIKA_ERIKA", {"badge": "rainbow", "gym": "MAP_CELADON_GYM", "nzsav": "k3"}),
    ("misty", "Misty", "gym_leader", "cerulean_city", "TRAINER_LEADER_MISTY_MISTY", {"badge": "cascade", "gym": "MAP_CERULEAN_GYM", "nzsav": "k5", "after": "route_25"}),
    ("rival_mt_moon", "Rival (Mt. Moon)", "rival", "mt_moon", ("RIVAL", "MAP_MOUNT_MOON"), {"nzsav": "r6"}),
    ("brock", "Brock", "gym_leader", "pewter_city", "TRAINER_LEADER_BROCK_BROCK", {"badge": "boulder", "gym": "MAP_PEWTER_GYM", "nzsav": "k6"}),
    ("janine", "Janine", "gym_leader", "fuchsia_city", "TRAINER_LEADER_JANINE_JANINE", {"badge": "soul", "gym": "MAP_FUCHSIA_GYM", "nzsav": "k4"}),
    ("blaine", "Blaine", "gym_leader", "seafoam_islands", "TRAINER_LEADER_BLAINE_BLAINE", {"badge": "volcano", "gym": "MAP_SEAFOAM_ISLANDS_CINNABAR_GYM", "nzsav": "k7"}),
    ("blue", "Blue", "gym_leader", "viridian_city", "TRAINER_LEADER_BLUE_BLUE", {"badge": "earth", "gym": "MAP_VIRIDIAN_GYM", "nzsav": "k8", "after": "route_22"}),
    ("rival_indigo_plateau", "Rival (Indigo Plateau)", "rival", "pokemon_league", ("RIVAL", "MAP_POKEMON_LEAGUE_ENTRANCE"),
     {"optional": True, "rematch": True, "notes": "Weekly, at the Indigo Plateau entrance, once Mt. Moon's battle is done."}),
    ("red", "Red", "champion", "mt_silver", "TRAINER_PKMN_TRAINER_RED_RED", {"gym": "MAP_MOUNT_SILVER_CAVE_SUMMIT", "nzsav": "red", "optional": True}),
]

# Rematches after the Hall of Fame (rematch: true, optional): the Elite Four and Lance at full strength,
# and every gym leader by phone (their _2 teams). They sit after Red on the timeline.
REMATCHES = [
    ("will_rematch", "Will (rematch)", "elite_four", "pokemon_league", "TRAINER_ELITE_FOUR_WILL_WILL_2", "MAP_POKEMON_LEAGUE_WILL_ROOM"),
    ("koga_rematch", "Koga (rematch)", "elite_four", "pokemon_league", "TRAINER_ELITE_FOUR_KOGA_KOGA_2", "MAP_POKEMON_LEAGUE_KOGA_ROOM"),
    ("bruno_rematch", "Bruno (rematch)", "elite_four", "pokemon_league", "TRAINER_ELITE_FOUR_BRUNO_BRUNO_2", "MAP_POKEMON_LEAGUE_BRUNO_ROOM"),
    ("karen_rematch", "Karen (rematch)", "elite_four", "pokemon_league", "TRAINER_ELITE_FOUR_KAREN_KAREN_2", "MAP_POKEMON_LEAGUE_KAREN_ROOM"),
    ("lance_rematch", "Lance (rematch)", "champion", "pokemon_league", "TRAINER_CHAMPION_LANCE_2", "MAP_POKEMON_LEAGUE_LANCE_ROOM"),
] + [(f"{b}_rematch", f"{n} (rematch)", "gym_leader", None, None, None) for b, n in zip(BADGE_BOSS.values(), BADGE_LEADERS)]
REMATCH_TRAINER = {"falkner": "TRAINER_LEADER_FALKNER_FALKNER_2", "bugsy": "TRAINER_LEADER_BUGSY_BUGSY_2",
                   "whitney": "TRAINER_LEADER_WHITNEY_2", "morty": "TRAINER_LEADER_MORTY_MORTY_2", "chuck": "TRAINER_LEADER_CHUCK_CHUCK_2",
                   "jasmine": "TRAINER_LEADER_JASMINE_JASMINE_2", "pryce": "TRAINER_LEADER_PRYCE_PRYCE_2", "clair": "TRAINER_LEADER_CLAIR_CLAIR_2",
                   "brock": "TRAINER_LEADER_BROCK_BROCK_2", "misty": "TRAINER_LEADER_MISTY_MISTY_2", "lt_surge": "TRAINER_LEADER_LT_SURGE_LT__SURGE_2",
                   "erika": "TRAINER_LEADER_ERIKA_ERIKA_2", "janine": "TRAINER_LEADER_JANINE_JANINE_2", "sabrina": "TRAINER_LEADER_SABRINA_SABRINA_2",
                   "blaine": "TRAINER_LEADER_BLAINE_BLAINE_2", "blue": "TRAINER_LEADER_BLUE_BLUE_2"}
REMATCH_NOTES = {"elite_four": "The Elite Four and Lance at full strength, after the Hall of Fame (from the second visit).",
                 "gym_leader": "A phone rematch: register the leader in the Pokégear after the Hall of Fame; they battle at the Fighting Dojo or their gym on set days."}

# Key items that open places or methods (items.json `unlocks`).
KEY_ITEMS = {
    "old_rod": "method:old_rod", "good_rod": "method:good_rod", "super_rod": "method:super_rod",
    "squirtbottle": "Wakes the Sudowoodo blocking Route 36's way to Route 37 and Ecruteak.",
    "secretpotion": "Cures the Glitter Lighthouse's Ampharos, so Jasmine returns to her gym.",
    "s_s_ticket": "Boards the S.S. Aqua from Olivine to Vermilion (Kanto).",
    "pass": "Rides the Magnet Train between Goldenrod and Saffron.",
    "card_key": "Opens the Radio Tower's shutters during the Rocket takeover.",
    "basement_key": "Opens the Goldenrod Tunnel's warehouse.",
    "clear_bell": "HeartGold: the Kimono Girls' gift; it opens the Bell Tower to Ho-Oh.",
    "tidal_bell": "SoulSilver: the Kimono Girls' gift; it calls Lugia at the Whirl Islands.",
    "rainbow_wing": "Ho-Oh at the top of the Bell Tower.",
    "silver_wing": "Lugia in the Whirl Islands' deepest chamber.",
    "red_orb": "Groudon in the Embedded Tower (SoulSilver).", "blue_orb": "Kyogre in the Embedded Tower (HeartGold).",
    "jade_orb": "Rayquaza in the Embedded Tower, with Groudon and Kyogre in the party.",
    "machine_part": "Restores the Power Plant.", "lost_item": "The Copycat's doll; she gives the Pass for it.",
    "red_scale": "Trade it to Mr. Pokémon for the Exp. Share.", "mystery_egg": "Mr. Pokémon's egg, for Professor Elm.",
    "coin_case": "Holds Game Corner coins.", "bicycle": "Cycling Road (Routes 16 to 18).",
    "gb_sounds": "Plays Gen 2 music.", "enigma_stone": "Latias or Latios's roaming starts with it.",
}

# Bug-Catching Contest (files/data/mushi/mushi_encount.csv, BugContest_InitEncounters in src/overlay_bug_contest.c):
# set 0 before the National Pokédex; after it, Tuesday, Thursday and Saturday each have their own set.
# Maps whose wild table is a placeholder: the Bug-Catching Contest is its own special slot (mushi_encount.csv).
PLACEHOLDER_WILD_MAPS = {"MAP_NATIONAL_PARK_BUG_CATCHING_CONTEST"}
BUG_CONTEST_SETS = [(0, "Bug-Catching Contest", []), (1, "Bug-Catching Contest (Tuesday)", ["flag:national_dex"]),
                    (2, "Bug-Catching Contest (Thursday)", ["flag:national_dex"]), (3, "Bug-Catching Contest (Saturday)", ["flag:national_dex"])]
BUG_CONTEST_NOTES = ("Tuesday, Thursday and Saturday in the National Park. You get 20 Park Balls, catch one Pokémon and keep it "
                     "whether or not you win. It is its own encounter, apart from the park's everyday grass.")
SAFARI_NOTE = ("The base Safari Zone tables only. Placing objects (Plains, Forest, Water…) in an area adds bonus Pokémon after "
               "days pass, and Baoba's area layout can be changed: neither is modelled.")
HEADBUTT_NOTE = ("Headbutt trees: each tree is a common or a rare tree for your Trainer ID. The default table is the "
                 "common trees', 'Rare tree' the rare ones'. Some maps also have secret trees ('Secret tree').")
SWARM_NOTE = "One swarm a day, on one of 20 routes, once the National Pokédex is in hand (src/unk_02097F6C.c sSwarmMapLUT)."

MSG_ITEM_NAMES = 222        # msg_0222: item names, by item number
MSG_ITEM_DESCRIPTIONS = 221
MSG_LOCATION_NAMES = 279    # by MAPSEC number
MSG_TRAINER_CLASSES = 730   # by TRAINERCLASS number
MSG_TRADE_NAMES = 200       # nicknames 0-12, then their OT names (NPC_TRADE_OT_NUM)

STARTER = {"map": "MAP_NEW_BARK_ELMS_LAB_1F", "level": 5, "check": "ChooseStarter",
           "notes": "Professor Elm's lab. Silver steals the starter strong against yours."}

# Gifts and statics, checked against the map's script (``check``: text the script must contain). A species is a
# per-game dict where the versions differ; ``games`` limits a record to some games. Levels come from the check.
SPECIALS = [
    dict(id="togepi_egg", type="egg", name="Togepi egg", map="MAP_VIOLET_POKEMART", species="togepi", level=1, check="GiveTogepiEgg",
         requires=[BOSS("falkner")], notes="Professor Elm's aide gives the Mystery Egg's follow-up after Falkner; it hatches into Togepi at Lv1."),
    dict(id="eevee", type="gift", name="Eevee (Bill)", map="MAP_GOLDENROD_BILLS_HOUSE", species="eevee", check="GiveMon SPECIES_EEVEE, 5",
         notes="Bill's gift in his Goldenrod home, once you have a free party slot."),
    dict(id="tyrogue", type="gift", name="Tyrogue (Kiyo)", map="MAP_MOUNT_MORTAR_B1F", species="tyrogue", check="GiveMon SPECIES_TYROGUE, 10",
         notes="Beat Karate King Kiyo deep in Mt. Mortar."),
    dict(id="shuckle", type="gift", name="Shuckle (Kirk's loan)", map="MAP_CIANWOOD_KIRKS_HOUSE", species="shuckle", level=20, check="GiveLoanMon 6, 20",
         notes="Kirk lends his Shuckie (Berry Juice). It stays yours once its friendship is high, or after you have had it a while."),
    dict(id="tentacool", type="gift", name="Tentacool (Cianwood)", map="MAP_CIANWOOD_POKECENTER_1F", species="tentacool", check="GiveMon SPECIES_TENTACOOL, 15",
         notes="Given in the Cianwood Pokémon Center to a trainer with only one Pokémon in the party."),
    dict(id="dratini", type="gift", name="Dratini (Dragon's Den)", map="MAP_DRAGONS_DEN_SHRINE", species="dratini", check="GiveMon SPECIES_DRATINI, 15",
         requires=[BOSS("clair")], notes="The Elder's quiz in the Dragon Shrine, after Clair; it knows Extremespeed if every answer is kind."),
    dict(id="sudowoodo", type="static", name="Sudowoodo", map="MAP_ROUTE_36", species="sudowoodo", check="WildBattle SPECIES_SUDOWOODO, 20",
         requires=["item:squirtbottle"], notes="Blocks Route 36; water it with the SquirtBottle."),
    dict(id="lapras", type="static", name="Lapras (Union Cave)", map="MAP_UNION_CAVE_B2F", species="lapras", check="WildBattle SPECIES_LAPRAS, 20",
         notes="Fridays only, in Union Cave's deepest pool."),
    dict(id="red_gyarados", type="static", name="Red Gyarados", map="MAP_LAKE_OF_RAGE", species="gyarados", check="WildBattle SPECIES_GYARADOS, 30",
         requires=[FM("surf")], notes="Shiny. Surf out to it on the Lake of Rage; the Red Scale is left behind."),
    dict(id="electrode_1", type="static", name="Electrode #1", map="MAP_TEAM_ROCKET_HEADQUARTERS_B2F", species="electrode",
         check="WildBattle SPECIES_ELECTRODE, 23", notes="One of three Electrode powering the Rocket HQ generator."),
    dict(id="electrode_2", type="static", name="Electrode #2", map="MAP_TEAM_ROCKET_HEADQUARTERS_B2F", species="electrode",
         check="WildBattle SPECIES_ELECTRODE, 23", notes="One of three Electrode powering the Rocket HQ generator."),
    dict(id="electrode_3", type="static", name="Electrode #3", map="MAP_TEAM_ROCKET_HEADQUARTERS_B2F", species="electrode",
         check="WildBattle SPECIES_ELECTRODE, 23", notes="One of three Electrode powering the Rocket HQ generator."),
    dict(id="ho_oh", type="static", name="Ho-Oh", map="MAP_BELL_TOWER_ROOF", species="ho_oh", level={"heartgold": 45, "soulsilver": 70},
         check="SetVar VAR_TEMP_x400A, 250", legendary=True,
         requires={"heartgold": ["item:rainbow_wing", BOSS("kimono_girls")], "soulsilver": ["item:rainbow_wing"]},
         notes={"heartgold": "HeartGold's mascot, Lv45, at the top of the Bell Tower once the Kimono Girls have danced.",
                "soulsilver": "Lv70 in SoulSilver: the Rainbow Wing comes from the old man in Pewter City once all 16 badges are in hand."}),
    dict(id="lugia", type="static", name="Lugia", map="MAP_WHIRL_ISLANDS_B3F_LUGIA_CAVE", species="lugia", level={"heartgold": 70, "soulsilver": 45},
         check="SetVar VAR_TEMP_x400A, 249", legendary=True,
         requires={"heartgold": ["item:silver_wing"], "soulsilver": ["item:silver_wing", "item:tidal_bell", BOSS("kimono_girls")]},
         notes={"heartgold": "Lv70 in HeartGold: the Silver Wing comes from the old man in Pewter City once all 16 badges are in hand.",
                "soulsilver": "SoulSilver's mascot, Lv45, called with the Tidal Bell once the Kimono Girls have danced."}),
    dict(id="suicune", type="static", name="Suicune", map="MAP_ROUTE_25", species="suicune", check="WildBattle SPECIES_SUICUNE, 40", legendary=True,
         requires=["flag:champion"], notes="Waits at Route 25 (Cerulean Cape) after the chase with Eusine: it flees from you in Johto first."),
    dict(id="snorlax", type="static", name="Snorlax", map="MAP_ROUTE_11", species="snorlax", check="WildBattle SPECIES_SNORLAX, 50",
         requires=["flag:expn_card"], choice_group="snorlax",
         notes="Asleep at Diglett's Cave's Route 11 entrance; the Poké Flute channel (EXPN Card) wakes it."),
    dict(id="snorlax_route_12", type="static", name="Snorlax (Route 12)", map="MAP_ROUTE_12", species="snorlax", check="WildBattle SPECIES_SNORLAX, 50",
         requires=["flag:expn_card"], choice_group="snorlax",
         notes="The same Snorlax returns on Route 12 after a Hall of Fame entry if it was knocked out (scr_seq_0825_T10R0701.s)."),
    dict(id="articuno", type="static", name="Articuno", map="MAP_SEAFOAM_ISLANDS_B4F", species="articuno", check="WildBattle SPECIES_ARTICUNO, 50",
         legendary=True, requires=[FM("strength")], notes="Deep in the Seafoam Islands."),
    dict(id="zapdos", type="static", name="Zapdos", map="MAP_ROUTE_10", species="zapdos", check="WildBattle SPECIES_ZAPDOS, 50",
         legendary=True, requires=[FM("surf")], notes="Outside the Power Plant, by the river."),
    dict(id="moltres", type="static", name="Moltres", map="MAP_MOUNT_SILVER_CAVE_MOLTRES_CHAMBER", species="moltres", check="WildBattle SPECIES_MOLTRES, 50",
         legendary=True, notes="Mt. Silver's hidden chamber, past a Rock Climb wall."),
    dict(id="mewtwo", type="static", name="Mewtwo", map="MAP_CERULEAN_CAVE_B1F", species="mewtwo", check="WildBattle SPECIES_MEWTWO, 70",
         legendary=True, notes="The bottom of Cerulean Cave."),
    dict(id="groudon", type="static", name="Groudon", map="MAP_EMBEDDED_TOWER_GROUDON_ROOM", species="groudon", check="WildBattle SPECIES_GROUDON, 50",
         legendary=True, games=("soulsilver",), requires=["item:red_orb"], notes="SoulSilver: Mr. Pokémon's Red Orb, after Red, calls it in the Embedded Tower."),
    dict(id="kyogre", type="static", name="Kyogre", map="MAP_EMBEDDED_TOWER_KYOGRE_ROOM", species="kyogre", check="WildBattle SPECIES_KYOGRE, 50",
         legendary=True, games=("heartgold",), requires=["item:blue_orb"], notes="HeartGold: Mr. Pokémon's Blue Orb, after Red, calls it in the Embedded Tower."),
    dict(id="rayquaza", type="static", name="Rayquaza", map="MAP_EMBEDDED_TOWER_RAYQUAZA_ROOM", species="rayquaza", check="WildBattle SPECIES_RAYQUAZA, 50",
         legendary=True, requires=["item:jade_orb"],
         notes="Professor Oak's Jade Orb, with both Groudon and Kyogre in the party: the other version's weather Pokémon must be traded in."),
    dict(id="latios_latias_enigma", type="static", name={"heartgold": "Latios (Enigma Stone)", "soulsilver": "Latias (Enigma Stone)"},
         map="MAP_PEWTER", species={"heartgold": "latios", "soulsilver": "latias"}, level=40, check="WildBattle VAR_TEMP_x400A, 40",
         legendary=True, event_only=True, requires=["flag:event"],
         notes="Steven in Pewter City, for the event-only Enigma Stone."),
    dict(id="kanto_starter", type="gift", name="Kanto starter (Professor Oak)", map="MAP_PALLET_TOWN_OAKS_LAB",
         species_options=["bulbasaur", "charmander", "squirtle"], level=5, check="GiveMon VAR_SPECIAL_x8004, 5", choice_group="kanto_starter",
         requires=[BOSS("red")], notes="Professor Oak offers one of the three after you beat Red."),
    dict(id="hoenn_starter", type="gift", name="Hoenn starter (Steven)", map="MAP_SAFFRON_SILPH_CO_HQ",
         species_options=["treecko", "torchic", "mudkip"], level=5, check="GiveMon VAR_SPECIAL_x8004, 5", choice_group="hoenn_starter",
         requires=["item:lost_item", BOSS("red")],
         notes="Steven, at Silph Co., once you have met him in Vermilion City (after the Lost Item) and beaten Red; pick one."),
    dict(id="primo_eggs", type="egg", name="Primo's eggs", map="MAP_VIOLET_POKECENTER_1F", species_options=["mareep", "wooper", "slugma"],
         level=1, check="GiveEgg SPECIES_MAREEP", event_only=True, requires=["flag:event"],
         notes="Primo gives an egg for each of three passwords that were published outside the game."),
    dict(id="spiky_eared_pichu", type="gift", name="Spiky-eared Pichu", map="MAP_ILEX_FOREST", species="pichu", level=30,
         check="EVENT_SPIKY_EARED_PICHU", event_only=True, requires=["flag:event"],
         notes="Only with the event Pichu in the lead at the Ilex Forest shrine."),
    dict(id="celebi", type="static", name="Celebi", map="MAP_ILEX_FOREST", species="celebi", level=30, check="EVENT_CELEBI",
         legendary=True, event_only=True, requires=["flag:event"], notes="The event-only GS Ball or event Celebi at the Ilex Forest shrine."),
    dict(id="arceus_gift", type="gift", name="Dialga, Palkia or Giratina (Sinjoh Ruins)", map="MAP_SINJOH_RUINS_MYSTRI_STAGE",
         species_options=["dialga", "palkia", "giratina"], level=1, check="GiveMon SPECIES_DIALGA, 1", event_only=True, requires=["flag:event"],
         notes="Needs the event-only Arceus in the party."),
]
# Script battles and gifts that are not run-relevant specials: (map, species, why).
IGNORED_SCRIPT_MONS = [
    ("MAP_BURNED_TOWER_B1F", "suicune", "the beasts flee during the cutscene; Suicune is caught on Route 25"),
    ("MAP_SINJOH_RUINS_MYSTRI_STAGE", "palkia", "part of arceus_gift"), ("MAP_SINJOH_RUINS_MYSTRI_STAGE", "giratina", "part of arceus_gift"),
    ("MAP_VIOLET_POKECENTER_1F", "wooper", "part of primo_eggs"), ("MAP_VIOLET_POKECENTER_1F", "slugma", "part of primo_eggs"),
]

POKEWALKER_NOTE = ("The Pokéwalker's routes give Pokémon outside the game (and only once a route is unlocked); they are not "
                   "modelled as encounters.")

# Roamers (src/field_roamer.c Save_CreateRoamerByID): Raikou and Entei roam Johto, Latias or Latios Kanto.
ROAMERS = [
    dict(id="roamer_raikou", name="Roaming Raikou", species="raikou", region="johto", requires=["boss:rival_burned_tower"],
         notes="Released in the Burned Tower basement; roams Johto's routes. Its HP and status persist between battles."),
    dict(id="roamer_entei", name="Roaming Entei", species="entei", region="johto", requires=["boss:rival_burned_tower"],
         notes="Released in the Burned Tower basement; roams Johto's routes. Its HP and status persist between battles."),
    dict(id="roamer_latias", name="Roaming Latias", species="latias", region="kanto", games=("heartgold",), requires=["item:lost_item"],
         notes="Steven sets it loose in Vermilion City once the Copycat's Lost Item is found; it roams Kanto's routes."),
    dict(id="roamer_latios", name="Roaming Latios", species="latios", region="kanto", games=("soulsilver",), requires=["item:lost_item"],
         notes="Steven sets it loose in Vermilion City once the Copycat's Lost Item is found; it roams Kanto's routes."),
]

# Game Corner Pokémon (scr_seq_0910_T25SP0101.s, scr_seq_0804_T07R0501.s): (map, species by game, coins), all Lv15.
GAME_CORNER = [
    ("MAP_GOLDENROD_GAME_CORNER", "abra", 200), ("MAP_GOLDENROD_GAME_CORNER", {"heartgold": "ekans", "soulsilver": "sandshrew"}, 700),
    ("MAP_GOLDENROD_GAME_CORNER", "dratini", 2100),
    ("MAP_CELADON_PRIZE_CORNER", "mr_mime", 3333), ("MAP_CELADON_PRIZE_CORNER", "eevee", 6666), ("MAP_CELADON_PRIZE_CORNER", "porygon", 9999),
]

# Fossils (src/field/rock_smash_item.c): Rock Smash rocks in the Ruins of Alph and Cliff Cave, revived at the
# Pewter Museum of Science (GiveMon VAR_UNK_407F, 20).
FOSSILS = [
    ("helix_fossil", "omanyte", "ruins_of_alph", ("heartgold",)), ("dome_fossil", "kabuto", "ruins_of_alph", ("soulsilver",)),
    ("old_amber", "aerodactyl", "ruins_of_alph", GAMES),
    ("claw_fossil", "anorith", "cliff_cave", ("heartgold",)), ("root_fossil", "lileep", "cliff_cave", ("soulsilver",)),
]

TRADE_NOTES = "The traded Pokémon arrives at your Pokémon's level (NPCTrade, src/npc_trade.c)."

# Tutors: the Frontier Access house (src/field/scrcmd_move_tutor.c sTutorMoves, paid in Battle Points), Headbutt in
# Ilex Forest (free), Draco Meteor and the ultimate starter moves in Blackthorn City.
TUTOR_MAP = {"MOVE_TUTOR_NPC_FRONTIER_TOP_LEFT": "MAP_FRONTIER_ACCESS_MOVE_TUTOR_HOUSE",
             "MOVE_TUTOR_NPC_FRONTIER_TOP_RIGHT": "MAP_FRONTIER_ACCESS_MOVE_TUTOR_HOUSE",
             "MOVE_TUTOR_NPC_FRONTIER_BOTTOM_RIGHT": "MAP_FRONTIER_ACCESS_MOVE_TUTOR_HOUSE",
             "MOVE_TUTOR_NPC_HEADBUTT": "MAP_ILEX_FOREST"}
ULTIMATE_NOTE = "Taught once a fully evolved starter has maximum friendship."

# Gifts a script gives behind GetGameVersion: (item, map or None for anywhere) -> the only game that gets it.
VERSION_GIFTS = {
    ("clear_bell", None): "heartgold", ("tidal_bell", None): "soulsilver",
    ("red_orb", None): "soulsilver", ("blue_orb", None): "heartgold",
    ("rainbow_wing", "MAP_GOLDENROD_RADIO_TOWER_OBSERVATION_DECK"): "heartgold",
    ("silver_wing", "MAP_GOLDENROD_RADIO_TOWER_OBSERVATION_DECK"): "soulsilver",
    ("rainbow_wing", "MAP_PEWTER"): "soulsilver", ("silver_wing", "MAP_PEWTER"): "heartgold",
}

# Gifts a script gives by item number rather than name: (item, map, game, script text, requires).
NUMBERED_GIFTS = [
    ("blue_orb", "MAP_ROUTE_30_MR_POKEMON_HOUSE", "heartgold", "SetVar VAR_SPECIAL_x8004, 535", [BOSS("red")]),
    ("red_orb", "MAP_ROUTE_30_MR_POKEMON_HOUSE", "soulsilver", "SetVar VAR_SPECIAL_x8004, 534", [BOSS("red")]),
]
