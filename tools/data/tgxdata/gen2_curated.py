"""Hand-written Gold, Silver and Crystal knowledge: progression, gates, gift and static notes, bosses.

Numbers (levels, rates, parties, prices) always come from the decomp; this module only says
what the decomp can't: the order a player meets places in, which item or HM opens them, what
a scripted Pokémon is, and which trainers are bosses. Sources for the human facts: Bulbapedia
(Johto and Kanto location pages, "Bug-Catching Contest", "Swarm", "Roaming Pokémon").

Values that differ by game are dicts keyed by game id; `pick()` resolves them.
"""

GAMES = ("gold", "silver", "crystal")


def pick(value, game):
    if isinstance(value, dict) and value and set(value) <= set(GAMES) | {"gs"}:
        if game in value:
            return value[game]
        if game in ("gold", "silver") and "gs" in value:
            return value["gs"]
        return None
    return value


REGION_NAMES = {"johto": "Johto", "kanto": "Kanto"}

STARTERS = ["chikorita", "cyndaquil", "totodile"]

# Rival constants name the rival's starter (RIVAL1_1_CHIKORITA): the one strong against the player's.
RIVAL_STARTER_TO_PLAYER = {"CHIKORITA": "totodile", "CYNDAQUIL": "chikorita", "TOTODILE": "cyndaquil"}

JOHTO_BADGES = ["zephyr", "hive", "plain", "fog", "storm", "mineral", "glacier", "rising"]
KANTO_BADGES = ["boulder", "cascade", "thunder", "rainbow", "soul", "marsh", "volcano", "earth"]
BADGES = JOHTO_BADGES + KANTO_BADGES
BADGE_LEADERS = ["Falkner", "Bugsy", "Whitney", "Morty", "Chuck", "Jasmine", "Pryce", "Clair",
                 "Brock", "Misty", "Lt. Surge", "Erika", "Janine", "Sabrina", "Blaine", "Blue"]

# Field moves: decomp *Function -> HM. The badge each needs is read from engine/events/overworld.asm.
FIELD_MOVES = {"cut": "hm01", "fly": "hm02", "surf": "hm03", "strength": "hm04", "flash": "hm05",
               "whirlpool": "hm06", "waterfall": "hm07"}
# TM field moves: no badge, only the TM (Rock Smash is TM08 from Route 36, Headbutt TM02 from Ilex Forest).
TM_FIELD_MOVES = {"rock_smash": "tm08", "headbutt": "tm02"}

METHOD_REQUIRES = {
    "land": [], "surf": ["field_move:surf"], "headbutt": ["field_move:headbutt"], "rock_smash": ["field_move:rock_smash"],
    "old_rod": ["item:old_rod"], "good_rod": ["item:good_rod"], "super_rod": ["item:super_rod"],
}

ALL_BADGES = [f"badge:{b}" for b in BADGES]
JOHTO_ALL = [f"badge:{b}" for b in JOHTO_BADGES]

STORY_FLAGS = [
    {"id": "champion", "name": "Champion", "description": "Beat Lance at the Indigo Plateau. Elm then gives the S.S. Ticket to Kanto.",
     "implies": JOHTO_ALL},
    {"id": "expn_card", "name": "EXPN Card", "description": "The Lavender Radio Tower's EXPN Card, given after the Power Plant's Machine Part is returned. "
                                                            "It tunes the Poké Flute channel that wakes Snorlax."},
    {"id": "event", "name": "Event", "unobtainable": True,
     "description": "A distribution event normal play can't reach (the GS Ball that opens Celebi's shrine)."},
]

# (id, name, entries, region, requires, kind, extra). An entry is a LANDMARK_* suffix (every map of
# that landmark) or a MAP_* constant (that map). MAP_ entries are claimed before landmarks, so a
# location can take maps out of a landmark (the Rocket HQ out of Mahogany Town).
S = ["field_move:surf"]
LOCATIONS = [
    ("new_bark_town", "New Bark Town", ["NEW_BARK_TOWN"], "johto", [], "town", {}),
    ("route_29", "Route 29", ["ROUTE_29"], "johto", [], "route", {}),
    ("cherrygrove_city", "Cherrygrove City", ["CHERRYGROVE_CITY"], "johto", [], "city", {}),
    ("route_30", "Route 30", ["ROUTE_30"], "johto", [], "route", {}),
    ("route_31", "Route 31", ["ROUTE_31"], "johto", [], "route", {}),
    ("dark_cave", "Dark Cave", ["DARK_CAVE"], "johto", [], "cave", {}),
    ("violet_city", "Violet City", ["VIOLET_CITY"], "johto", [], "city", {}),
    ("sprout_tower", "Sprout Tower", ["SPROUT_TOWER"], "johto", [], "building", {}),
    ("route_32", "Route 32", ["ROUTE_32"], "johto", [], "route", {}),
    ("ruins_of_alph", "Ruins of Alph", ["RUINS_OF_ALPH"], "johto", [], "building", {}),
    ("union_cave", "Union Cave", ["UNION_CAVE"], "johto", [], "cave", {}),
    ("route_33", "Route 33", ["ROUTE_33"], "johto", [], "route", {}),
    ("azalea_town", "Azalea Town", ["AZALEA_TOWN"], "johto", [], "town", {}),
    ("slowpoke_well", "Slowpoke Well", ["SLOWPOKE_WELL"], "johto", [], "cave", {}),
    ("ilex_forest", "Ilex Forest", ["ILEX_FOREST"], "johto", [], "forest", {}),
    ("route_34", "Route 34", ["ROUTE_34"], "johto", [], "route", {}),
    ("goldenrod_city", "Goldenrod City", ["GOLDENROD_CITY"], "johto", [], "city", {}),
    ("goldenrod_underground", "Goldenrod Underground",
     ["MAP_GOLDENROD_UNDERGROUND", "MAP_GOLDENROD_UNDERGROUND_SWITCH_ROOM_ENTRANCES", "MAP_GOLDENROD_UNDERGROUND_WAREHOUSE",
      "MAP_GOLDENROD_DEPT_STORE_B1F"], "johto", [], "building", {}),
    ("route_35", "Route 35", ["ROUTE_35"], "johto", [], "route", {}),
    ("national_park", "National Park", ["NATIONAL_PARK"], "johto", [], "route", {}),
    ("route_36", "Route 36", ["ROUTE_36"], "johto", [], "route", {}),
    ("route_37", "Route 37", ["ROUTE_37"], "johto", [], "route", {}),
    ("ecruteak_city", "Ecruteak City", ["ECRUTEAK_CITY"], "johto", [], "city", {}),
    ("burned_tower", "Burned Tower", ["BURNED_TOWER"], "johto", [], "building", {}),
    ("route_38", "Route 38", ["ROUTE_38"], "johto", [], "route", {}),
    ("route_39", "Route 39", ["ROUTE_39"], "johto", [], "route", {}),
    ("olivine_city", "Olivine City", ["OLIVINE_CITY"], "johto", [], "city", {}),
    ("olivine_lighthouse", "Olivine Lighthouse", ["LIGHTHOUSE"], "johto", [], "building", {}),
    ("battle_tower", "Battle Tower", ["BATTLE_TOWER"], "johto", [], "building", {"games": ["crystal"]}),
    ("route_40", "Route 40", ["ROUTE_40"], "johto", S, "sea", {}),
    ("route_41", "Route 41", ["ROUTE_41"], "johto", S, "sea", {}),
    ("whirl_islands", "Whirl Islands", ["WHIRL_ISLANDS"], "johto", S, "cave", {}),
    ("cianwood_city", "Cianwood City", ["CIANWOOD_CITY"], "johto", S, "city", {}),
    ("route_42", "Route 42", ["ROUTE_42"], "johto", [], "route", {}),
    ("mt_mortar", "Mt. Mortar", ["MT_MORTAR"], "johto", [], "cave", {}),
    ("mahogany_town", "Mahogany Town", ["MAHOGANY_TOWN"], "johto", [], "town", {}),
    ("route_43", "Route 43", ["ROUTE_43"], "johto", [], "route", {}),
    ("lake_of_rage", "Lake of Rage", ["LAKE_OF_RAGE"], "johto", [], "route", {}),
    ("team_rocket_base", "Team Rocket HQ", ["MAP_TEAM_ROCKET_BASE_B1F", "MAP_TEAM_ROCKET_BASE_B2F", "MAP_TEAM_ROCKET_BASE_B3F"],
     "johto", [], "building", {}),
    ("radio_tower", "Radio Tower", ["RADIO_TOWER"], "johto", [], "building", {}),
    ("tin_tower", "Tin Tower", ["TIN_TOWER"], "johto", {"gs": ["item:rainbow_wing"], "crystal": ["item:clear_bell"]}, "building", {}),
    ("route_44", "Route 44", ["ROUTE_44"], "johto", ["badge:glacier"], "route", {}),
    ("ice_path", "Ice Path", ["ICE_PATH"], "johto", ["badge:glacier"], "cave", {}),
    ("blackthorn_city", "Blackthorn City", ["BLACKTHORN_CITY"], "johto", ["badge:glacier"], "city", {}),
    ("dragons_den", "Dragon's Den", ["DRAGONS_DEN"], "johto", ["badge:glacier", "field_move:surf"], "cave", {}),
    ("route_45", "Route 45", ["ROUTE_45"], "johto", ["badge:glacier"], "route", {}),
    ("route_46", "Route 46", ["ROUTE_46"], "johto", [], "route", {}),
    ("route_27", "Route 27", ["ROUTE_27"], "johto", S, "route", {}),
    ("tohjo_falls", "Tohjo Falls", ["TOHJO_FALLS"], "johto", S + ["field_move:waterfall"], "cave", {}),
    ("route_26", "Route 26", ["ROUTE_26"], "johto", S + ["field_move:waterfall"], "route", {}),
    ("victory_road", "Victory Road", ["VICTORY_ROAD"], "johto", JOHTO_ALL, "cave", {}),
    ("indigo_plateau", "Indigo Plateau", ["INDIGO_PLATEAU"], "johto", JOHTO_ALL, "building", {}),
    # Kanto, after the Champion: the S.S. Aqua from Olivine to Vermilion.
    ("fast_ship", "S.S. Aqua", ["FAST_SHIP"], "kanto", ["flag:champion", "item:s_s_ticket"], "building", {}),
    ("vermilion_city", "Vermilion City", ["VERMILION_CITY"], "kanto", ["flag:champion"], "city", {}),
    ("route_6", "Route 6", ["ROUTE_6"], "kanto", ["flag:champion"], "route", {}),
    ("underground_path", "Underground Path", ["UNDERGROUND_PATH"], "kanto", ["flag:champion"], "building", {}),
    ("route_5", "Route 5", ["ROUTE_5"], "kanto", ["flag:champion"], "route", {}),
    ("saffron_city", "Saffron City", ["SAFFRON_CITY"], "kanto", ["flag:champion"], "city", {}),
    ("route_7", "Route 7", ["ROUTE_7"], "kanto", ["flag:champion"], "route", {}),
    ("celadon_city", "Celadon City", ["CELADON_CITY"], "kanto", ["flag:champion"], "city", {}),
    ("route_8", "Route 8", ["ROUTE_8"], "kanto", ["flag:champion"], "route", {}),
    ("lavender_town", "Lavender Town", ["LAVENDER_TOWN"], "kanto", ["flag:champion"], "town", {}),
    ("lav_radio_tower", "Kanto Radio Tower", ["LAV_RADIO_TOWER"], "kanto", ["flag:champion"], "building", {}),
    ("route_10", "Route 10", ["ROUTE_10"], "kanto", ["flag:champion"], "route", {}),
    ("rock_tunnel", "Rock Tunnel", ["ROCK_TUNNEL"], "kanto", ["flag:champion"], "cave", {}),
    ("route_9", "Route 9", ["ROUTE_9"], "kanto", ["flag:champion"], "route", {}),
    ("power_plant", "Power Plant", ["POWER_PLANT"], "kanto", ["flag:champion"], "building", {}),
    ("cerulean_city", "Cerulean City", ["CERULEAN_CITY"], "kanto", ["flag:champion"], "city", {}),
    ("route_24", "Route 24", ["ROUTE_24"], "kanto", ["flag:champion"], "route", {}),
    ("route_25", "Route 25", ["ROUTE_25"], "kanto", ["flag:champion"], "route", {}),
    ("route_4", "Route 4", ["ROUTE_4"], "kanto", ["flag:champion"], "route", {}),
    ("mt_moon", "Mt. Moon", ["MT_MOON"], "kanto", ["flag:champion"], "cave", {}),
    ("route_3", "Route 3", ["ROUTE_3"], "kanto", ["flag:champion"], "route", {}),
    ("pewter_city", "Pewter City", ["PEWTER_CITY"], "kanto", ["flag:champion"], "city", {}),
    ("route_2", "Route 2", ["ROUTE_2"], "kanto", ["flag:champion"], "route", {}),
    ("diglett_s_cave", "Diglett's Cave", ["DIGLETTS_CAVE"], "kanto", ["flag:champion"], "cave", {}),
    ("route_11", "Route 11", ["ROUTE_11"], "kanto", ["flag:champion"], "route", {}),
    ("route_12", "Route 12", ["ROUTE_12"], "kanto", ["flag:champion"], "route", {}),
    ("route_13", "Route 13", ["ROUTE_13"], "kanto", ["flag:champion"], "route", {}),
    ("route_14", "Route 14", ["ROUTE_14"], "kanto", ["flag:champion"], "route", {}),
    ("route_15", "Route 15", ["ROUTE_15"], "kanto", ["flag:champion"], "route", {}),
    ("fuchsia_city", "Fuchsia City", ["FUCHSIA_CITY"], "kanto", ["flag:champion"], "city", {}),
    ("route_16", "Route 16", ["ROUTE_16"], "kanto", ["flag:champion"], "route", {}),
    ("route_17", "Route 17", ["ROUTE_17"], "kanto", ["flag:champion", "item:bicycle"], "route", {}),
    ("route_18", "Route 18", ["ROUTE_18"], "kanto", ["flag:champion"], "route", {}),
    ("route_19", "Route 19", ["ROUTE_19"], "kanto", ["flag:champion"], "sea", {}),
    ("route_20", "Route 20", ["ROUTE_20"], "kanto", ["flag:champion", "field_move:surf"], "sea", {}),
    ("seafoam_islands", "Seafoam Islands", ["SEAFOAM_ISLANDS"], "kanto", ["flag:champion", "field_move:surf"], "cave", {}),
    ("cinnabar_island", "Cinnabar Island", ["CINNABAR_ISLAND"], "kanto", ["flag:champion", "field_move:surf"], "town", {}),
    ("route_21", "Route 21", ["ROUTE_21"], "kanto", ["flag:champion", "field_move:surf"], "sea", {}),
    ("pallet_town", "Pallet Town", ["PALLET_TOWN"], "kanto", ["flag:champion"], "town", {}),
    ("route_1", "Route 1", ["ROUTE_1"], "kanto", ["flag:champion"], "route", {}),
    ("viridian_city", "Viridian City", ["VIRIDIAN_CITY"], "kanto", ["flag:champion"], "city", {}),
    ("route_22", "Route 22", ["ROUTE_22"], "kanto", ["flag:champion"], "route", {}),
    ("route_23", "Route 23", ["ROUTE_23"], "kanto", ["flag:champion"], "route", {}),
    ("route_28", "Route 28", ["ROUTE_28"], "kanto", ["flag:champion"], "route", {}),
    ("silver_cave", "Mt. Silver", ["SILVER_CAVE"], "kanto", ["flag:champion"] + ALL_BADGES, "cave", {}),
]

# Landmarks with no player-reachable story maps (link rooms, the mobile centre) are left out.
EXCLUDED_LANDMARKS = {"LANDMARK_SPECIAL", "LANDMARK_GIFT", "LANDMARK_EVENT"}
EXCLUDED_MAPS = {"MAP_POKECOM_CENTER_ADMIN_OFFICE_MOBILE"}

POSTGAME = {l[0] for l in LOCATIONS if l[3] == "kanto"}

AREA_REQUIRES = {
    "MAP_UNION_CAVE_B2F": ["field_move:surf"],
    "MAP_SLOWPOKE_WELL_B2F": ["field_move:strength"],
    "MAP_DARK_CAVE_BLACKTHORN_ENTRANCE": ["badge:glacier"],
    "MAP_MOUNT_MORTAR_2F_INSIDE": ["field_move:waterfall"],
    "MAP_MOUNT_MORTAR_B1F": ["field_move:strength"],
    "MAP_WHIRL_ISLAND_LUGIA_CHAMBER": ["field_move:whirlpool"],
    "MAP_WHIRL_ISLAND_B1F": ["field_move:whirlpool"],
    "MAP_WHIRL_ISLAND_B2F": ["field_move:whirlpool"],
    "MAP_ROUTE_10_NORTH": [],
    "MAP_SILVER_CAVE_ROOM_2": ["field_move:flash"],
    "MAP_SILVER_CAVE_ROOM_3": ["field_move:flash", "field_move:waterfall"],
    "MAP_SILVER_CAVE_ITEM_ROOMS": ["field_move:flash"],
    "MAP_ICE_PATH_B2F_BLACKTHORN_SIDE": ["field_move:strength"],
}

AREA_NAMES = {
    "MAP_NATIONAL_PARK_BUG_CONTEST": "National Park (Bug-Catching Contest)",
    "MAP_DARK_CAVE_VIOLET_ENTRANCE": "Violet entrance", "MAP_DARK_CAVE_BLACKTHORN_ENTRANCE": "Blackthorn entrance",
    "MAP_TEAM_ROCKET_BASE_B1F": "B1F", "MAP_TEAM_ROCKET_BASE_B2F": "B2F", "MAP_TEAM_ROCKET_BASE_B3F": "B3F",
    "MAP_MOUNT_MORTAR_1F_OUTSIDE": "1F (outside)", "MAP_MOUNT_MORTAR_1F_INSIDE": "1F (inside)",
    "MAP_MOUNT_MORTAR_2F_INSIDE": "2F", "MAP_MOUNT_MORTAR_B1F": "B1F",
    "MAP_ROUTE_10_NORTH": "Route 10 north", "MAP_ROUTE_10_SOUTH": "Route 10 south",
}

# Notes on wild tables, by (map, method).
TABLE_NOTES = {
    ("MAP_RUINS_OF_ALPH_INNER_CHAMBER", "land"): "Unown only appear once a chamber's puzzle is solved; each puzzle unlocks its own letters.",
    ("MAP_NATIONAL_PARK", "land"): "The everyday National Park table. The Bug-Catching Contest (Tuesday, Thursday, Saturday) has its own Pokémon: see the contest entry.",
}

# Swarms: who phones about them, by map.
SWARM_NOTES = {
    "MAP_DARK_CAVE_VIOLET_ENTRANCE": "Dunsparce swarm: Hiker Anthony (Route 33) phones about it.",
    "MAP_ROUTE_35": "Yanma swarm: Bug Catcher Arnie (Route 35) phones about it.",
    "MAP_ROUTE_32": "Qwilfish swarm: Fisher Ralph (Route 32) phones about it.",
    "MAP_ROUTE_44": "Remoraid swarm: Fisher Wilton (Route 44) phones about it.",
}

HEADBUTT_NOTE = ("Headbutt trees: each tree is a common or a rare tree for your Trainer ID. The default table is the "
                 "common trees', 'Rare tree' the rare ones'. A tree may also have nothing in it.")

# ---------------------------------------------------------------- special encounters
# Gifts and statics found by map scripts, keyed by (map file, SPECIES). Anything the scan finds
# that is not here (or in IGNORED_SCRIPTS) fails the build.
GIFTS = {
    ("VioletPokecenter1F", "TOGEPI"): dict(id="togepi_egg", type="egg", name="Togepi egg", requires=["badge:zephyr"],
                                           notes="Elm's aide hands over the Mystery Egg after the Zephyr Badge; it hatches into Togepi at Lv5."),
    ("Route35GoldenrodGate", "SPEAROW"): dict(id="kenya", type="gift", name="Kenya (mail delivery)", uncatchable=True,
                                              notes="Kenya, a Spearow carrying mail for the man on Route 31. It is a delivery, not a gift, "
                                                    "so it never counts as an encounter."),
    ("BillsFamilysHouse", "EEVEE"): dict(id="eevee", type="gift", name="Eevee from Bill", requires=[],
                                         notes="Bill gives Eevee at his family's house in Goldenrod once he is back from Ecruteak."),
    ("MountMortarB1F", "TYROGUE"): dict(id="tyrogue", type="gift", name="Tyrogue from the Karate King",
                                        notes="Beat the Karate King, deep in Mt. Mortar, and he gives Tyrogue."),
    ("DragonShrine", "DRATINI"): dict(id="dratini", type="gift", name="Dratini from the Dragon Shrine",
                                      notes="Pass the elder's quiz in the Dragon Shrine. Its moves depend on your answers."),
    ("ManiasHouse", "SHUCKLE"): dict(id="shuckle", type="gift", name="Shuckle (Shuckie)",
                                     notes="Mania asks you to keep his Shuckle, Shuckie, holding a Berry. He asks for it back later, "
                                           "and keeps it if you return it."),
    ("DayCare", "ODD_EGG"): dict(id="odd_egg", type="egg", name="Odd Egg",
                                 notes="The Day-Care man's Odd Egg hatches into one baby Pokémon at random (shiny 1 time in 8 to 1 in 2 by species)."),
}

STATICS = {
    ("LakeOfRage", "GYARADOS"): dict(id="red_gyarados", name="Red Gyarados", requires=["field_move:surf"],
                                     notes="Always shiny. It leaves the Red Scale."),
    ("UnionCaveB2F", "LAPRAS"): dict(id="lapras", name="Lapras", requires=["field_move:surf"],
                                     notes="Only on Fridays, in the B2F lake; it comes back every Friday until caught."),
    ("Route36", "SUDOWOODO"): dict(id="sudowoodo", name="Sudowoodo", requires=["item:squirtbottle"],
                                   notes="The odd tree blocking Route 36. Water it with the SquirtBottle from the Goldenrod Flower Shop."),
    ("VermilionCity", "SNORLAX"): dict(id="snorlax", name="Snorlax", requires=["flag:expn_card"],
                                       notes="Sleeps outside Diglett's Cave. Play the Poké Flute channel (EXPN Card) beside it."),
    ("TinTowerRoof", "HO_OH"): dict(id="ho_oh", name="Ho-Oh", legendary=True, requires=["item:rainbow_wing"],
                                    notes={"gold": "Gold's mascot, at the top of Tin Tower.", "silver": "Silver's Lv70 Ho-Oh, at the top of Tin Tower.",
                                           "crystal": "At the top of Tin Tower, after Suicune and the Rainbow Wing."}),
    ("WhirlIslandLugiaChamber", "LUGIA"): dict(id="lugia", name="Lugia", legendary=True, requires=["item:silver_wing", "field_move:whirlpool"],
                                               notes={"gold": "Gold's Lv70 Lugia, in the deepest Whirl Islands chamber.",
                                                      "silver": "Silver's mascot, in the deepest Whirl Islands chamber.",
                                                      "crystal": "In the deepest Whirl Islands chamber; needs the Silver Wing from Pewter City."}),
    ("TinTower1F", "SUICUNE"): dict(id="suicune", name="Suicune", legendary=True, requires=["item:clear_bell"],
                                    notes="Crystal: after chasing it across Johto, Suicune waits in Tin Tower once you have the Clear Bell."),
    ("TeamRocketBaseB2F", "ELECTRODE"): dict(id="electrode", name="Electrode", notes="The generator Electrode in the Rocket HQ."),
    ("TeamRocketBaseB1F", "VOLTORB"): dict(id="rocket_trap_voltorb", name="Voltorb (fake item)",
                                           notes="A Poké Ball on B1F that is a Pokémon in disguise."),
    ("TeamRocketBaseB1F", "GEODUDE"): dict(id="rocket_trap_geodude", name="Geodude (fake item)",
                                           notes="A Poké Ball on B1F that is a Pokémon in disguise."),
    ("TeamRocketBaseB1F", "KOFFING"): dict(id="rocket_trap_koffing", name="Koffing (fake item)",
                                           notes="A Poké Ball on B1F that is a Pokémon in disguise."),
    ("IlexForest", "CELEBI"): dict(id="celebi", name="Celebi", legendary=True, event_only=True, requires=["flag:event"],
                                   notes="Only with the GS Ball, a distribution event: it opens the Ilex Forest shrine."),
}

# Script labels the scan must not treat as encounters (labels starting "Unused" are skipped too:
# pokegold's BurnedTowerB1F has an unreferenced Entei battle).
IGNORED_SCRIPTS = {
    ("Route29", "RATTATA"): "the catching tutorial: the guide catches it, not you",
}

ROAMER_NOTES = ("Released when you visit the Burned Tower's basement; roams Johto's land routes until caught. "
                "It flees on its first turn, keeping the damage and status you deal.")

BUG_CONTEST = dict(id="bug_contest", type="bug_contest", name="Bug-Catching Contest", location="national_park",
                   map="MAP_NATIONAL_PARK_BUG_CONTEST",
                   notes="Tuesday, Thursday and Saturday in the National Park. You get Park Balls, catch one Pokémon and keep it "
                         "whether or not you win. It is its own encounter, apart from the park's everyday grass.")

TRADE_NOTES = "An in-game trade. You give the requested Pokémon; the one you get keeps its OT and grows faster."

# ---------------------------------------------------------------- bosses
# (id, name, kind, location, trainer spec, extra). A spec is a trainer constant or ("RIVAL1_1", ...)
# for a rival keyed by the player's starter.
NZ_GYM = {"falkner": "1", "bugsy": "2", "whitney": "3", "morty": "4", "chuck": "5", "jasmine": "6", "pryce": "7", "clair": "8",
          "lt_surge": "k1", "sabrina": "k2", "erika": "k3", "janine": "k4", "misty": "k5", "brock": "k6", "blaine": "k7", "blue": "k8"}


def bosses(game):
    b = [
        ("rival_cherrygrove", "Rival", "rival", "cherrygrove_city", "RIVAL1_1", {"nzsav": "r1"}),
        ("falkner", "Falkner", "gym_leader", "violet_city", "FALKNER1", {"badge": "zephyr", "gym": True}),
        ("bugsy", "Bugsy", "gym_leader", "azalea_town", "BUGSY1", {"badge": "hive", "gym": True}),
        ("rival_azalea", "Rival", "rival", "azalea_town", "RIVAL1_2", {"nzsav": "r2"}),
        ("whitney", "Whitney", "gym_leader", "goldenrod_city", "WHITNEY1", {"badge": "plain", "gym": True}),
        ("rival_burned_tower", "Rival", "rival", "burned_tower", "RIVAL1_3", {"nzsav": "r3"}),
        ("morty", "Morty", "gym_leader", "ecruteak_city", "MORTY1", {"badge": "fog", "gym": True}),
        ("chuck", "Chuck", "gym_leader", "cianwood_city", "CHUCK1", {"badge": "storm", "gym": True}),
        ("eusine", "Eusine", "mini_boss", "cianwood_city", "EUSINE", {"optional": True, "nzsav": "eusine", "games": ["crystal"]}),
        ("jasmine", "Jasmine", "gym_leader", "olivine_city", "JASMINE1", {"badge": "mineral", "gym": True}),
        ("executive_rocket_hq_b3f", "Rocket Executive (HQ B3F)", "evil_team", "team_rocket_base", "EXECUTIVEM_4", {"nzsav": "petrel1"}),
        ("executive_rocket_hq_b2f", "Rocket Executive (HQ B2F)", "evil_team", "team_rocket_base", "EXECUTIVEF_2", {"nzsav": "ariana1"}),
        ("pryce", "Pryce", "gym_leader", "mahogany_town", "PRYCE1", {"badge": "glacier", "gym": True}),
        ("executive_radio_tower_4f", "Rocket Executive (Radio Tower 4F)", "evil_team", "radio_tower", "EXECUTIVEM_2", {"nzsav": "proton"}),
        ("executive_radio_tower_director", "Rocket Executive (fake Director)", "evil_team", "radio_tower", "EXECUTIVEM_3", {"nzsav": "petrel2"}),
        ("rival_goldenrod_underground", "Rival", "rival", "goldenrod_underground", "RIVAL1_4", {"nzsav": "r4"}),
        ("executive_radio_tower_5f", "Rocket Executive (Radio Tower 5F)", "evil_team", "radio_tower", "EXECUTIVEF_1", {"nzsav": "ariana2"}),
        ("executive_radio_tower_final", "Rocket Executive (Director's office)", "evil_team", "radio_tower", "EXECUTIVEM_1", {"nzsav": "archer"}),
        ("clair", "Clair", "gym_leader", "blackthorn_city", "CLAIR1", {"badge": "rising", "gym": True}),
        ("rival_victory_road", "Rival", "rival", "victory_road", "RIVAL1_5", {"nzsav": "r5"}),
        ("will", "Will", "elite_four", "indigo_plateau", "WILL1", {"nzsav": "e1"}),
        ("koga", "Koga", "elite_four", "indigo_plateau", "KOGA1", {"nzsav": "e2"}),
        ("bruno", "Bruno", "elite_four", "indigo_plateau", "BRUNO1", {"nzsav": "e3"}),
        ("karen", "Karen", "elite_four", "indigo_plateau", "KAREN1", {"nzsav": "e4"}),
        ("lance", "Lance", "champion", "indigo_plateau", "LANCE", {"nzsav": "c"}),
        ("lt_surge", "Lt. Surge", "gym_leader", "vermilion_city", "LT_SURGE1", {"badge": "thunder", "gym": True, "postgame": True}),
        ("sabrina", "Sabrina", "gym_leader", "saffron_city", "SABRINA1", {"badge": "marsh", "gym": True, "postgame": True}),
        ("erika", "Erika", "gym_leader", "celadon_city", "ERIKA1", {"badge": "rainbow", "gym": True, "postgame": True}),
        ("misty", "Misty", "gym_leader", "cerulean_city", "MISTY1", {"badge": "cascade", "gym": True, "postgame": True}),
        ("rival_mt_moon", "Rival", "rival", "mt_moon", "RIVAL2_1", {"postgame": True, "nzsav": "r6"}),
        ("brock", "Brock", "gym_leader", "pewter_city", "BROCK1", {"badge": "boulder", "gym": True, "postgame": True}),
        ("janine", "Janine", "gym_leader", "fuchsia_city", "JANINE1", {"badge": "soul", "gym": True, "postgame": True}),
        ("blaine", "Blaine", "gym_leader", "seafoam_islands", "BLAINE1", {"badge": "volcano", "gym": True, "postgame": True}),
        ("blue", "Blue", "gym_leader", "viridian_city", "BLUE1", {"badge": "earth", "gym": True, "postgame": True}),
        ("rival_indigo_plateau", "Rival", "rival", "indigo_plateau", "RIVAL2_2", {"postgame": True, "optional": True, "rematch": True}),
        ("red", "Red", "champion", "silver_cave", "RED1", {"postgame": True, "optional": True, "nzsav": "red"}),
    ]
    for x in b:
        if x[0] in NZ_GYM:
            x[5]["nzsav"] = NZ_GYM[x[0]]
    return [x for x in b if game in x[5].get("games", [game])]


# Bosses met after a later location than their own (timeline placement).
BOSS_AFTER = {
    "rival_cherrygrove": "route_30",       # on the way back from Mr. Pokémon
    "falkner": "sprout_tower",
    "bugsy": "slowpoke_well",
    "rival_azalea": "slowpoke_well",
    "whitney": "goldenrod_underground",
    "rival_burned_tower": "burned_tower",
    "morty": "burned_tower",
    "chuck": "cianwood_city",
    "jasmine": "cianwood_city",            # back in Olivine with the SecretPotion
    "pryce": "team_rocket_base",
    "rival_goldenrod_underground": "radio_tower",
    "executive_radio_tower_4f": "radio_tower",
    "executive_radio_tower_director": "radio_tower",
    "executive_radio_tower_5f": "radio_tower",
    "executive_radio_tower_final": "radio_tower",
    "clair": "dragons_den",
    "rival_indigo_plateau": "route_28",
    "blue": "route_22",
}

KEY_ITEMS = {
    "squirtbottle": "Wakes the Sudowoodo blocking Route 36.",
    "secretpotion": "Cures the Olivine Lighthouse's Ampharos, so Jasmine returns to her gym.",
    "s_s_ticket": "Boards the S.S. Aqua from Olivine to Vermilion (Kanto).",
    "pass": "Rides the Magnet Train between Goldenrod and Saffron.",
    "card_key": "Opens the Radio Tower's shutters during the Rocket takeover.",
    "basement_key": "Opens the Goldenrod Underground warehouse.",
    "rainbow_wing": "Opens Tin Tower, where Ho-Oh waits.",
    "silver_wing": "Calms the Whirl Islands, where Lugia waits.",
    "clear_bell": "Opens Tin Tower in Crystal, where Suicune waits.",
    "coin_case": "Holds Game Corner coins: Goldenrod and Celadon prizes.",
    "old_rod": "Fishing: the Old Rod tables.", "good_rod": "Fishing: the Good Rod tables.", "super_rod": "Fishing: the Super Rod tables.",
    "bicycle": "Cycling Road (Routes 17 and 18).",
    "machine_part": "Restores the Power Plant.",
    "lost_item": "The Copycat's doll; she gives the Pass for it.",
    "red_scale": "Trade it to Mr. Pokémon for the Exp. Share.",
    "mystery_egg": "Mr. Pokémon's egg, for Professor Elm.",
    "gs_ball": "Event only: opens the Ilex Forest shrine (Celebi).",
}

PLAYERS = {"crystal": [{"id": "chris", "name": "Chris", "gender": "male"}, {"id": "kris", "name": "Kris", "gender": "female"}]}

EGG_GROUPS = {"EGG_MONSTER": "monster", "EGG_WATER_1": "water_1", "EGG_BUG": "bug", "EGG_INSECT": "bug", "EGG_FLYING": "flying",
              "EGG_GROUND": "field", "EGG_FAIRY": "fairy", "EGG_PLANT": "grass", "EGG_HUMANSHAPE": "human_like",
              "EGG_WATER_3": "water_3", "EGG_MINERAL": "mineral", "EGG_INDETERMINATE": "amorphous", "EGG_WATER_2": "water_2",
              "EGG_DITTO": "ditto", "EGG_DRAGON": "dragon", "EGG_NONE": "undiscovered"}

GENDER = {"GENDER_F0": (0.0, 0), "GENDER_F12_5": (12.5, 31), "GENDER_F25": (25.0, 63), "GENDER_F50": (50.0, 127),
          "GENDER_F75": (75.0, 191), "GENDER_F100": (100.0, 254), "GENDER_UNKNOWN": (None, 255)}
# Gen 2: a Pokémon is female when its Attack DV is at most this (by gender ratio).
FEMALE_MAX_ATK_DV = {"GENDER_F12_5": 1, "GENDER_F25": 3, "GENDER_F50": 7, "GENDER_F75": 11}

GROWTH = {"GROWTH_MEDIUM_FAST": "medium_fast", "GROWTH_SLIGHTLY_FAST": "slightly_fast", "GROWTH_SLIGHTLY_SLOW": "slightly_slow",
          "GROWTH_MEDIUM_SLOW": "medium_slow", "GROWTH_FAST": "fast", "GROWTH_SLOW": "slow"}

TYPES = ["normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel", "mystery",
         "fire", "water", "grass", "electric", "psychic", "ice", "dragon", "dark"]
TYPE_CONST = {"BIRD": None, "CURSE_TYPE": "mystery", "PSYCHIC_TYPE": "psychic"}
