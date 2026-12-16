"""Hand-curated Diamond and Pearl facts no source states as data: story order, gates, which fights are bosses.

Places reuse the ids of Platinum's (``platinum_curated.LOCATIONS``) wherever the place is the same, so a
run's notes, the Dex's "where to find" and the app's place screens read alike across the two games. What
differs from Platinum, from Bulbapedia's walkthrough and nuzlocke.app's route list (``routes/dp.txt``):

- **Gym order.** Diamond and Pearl's order is Roark, Gardenia, Maylene, Crasher Wake, **Fantina**, Byron,
  Candice, Volkner; Platinum's is Roark, Gardenia, **Fantina**, Maylene, Wake. (Fantina is the third
  leader in Platinum and the fifth in Diamond and Pearl; her teams are level 24-26 there and 32-36 here.)
  Badges keep their names, so the field-move badges are Platinum's.
- **Story.** No Distortion World and no Battle Frontier; the Battle Zone has only the Resort Area's water (Fight and Survival Areas have no wild tables).
  Team Galactic's commanders fight in different places and Mars and Jupiter at Spear Pillar are one double battle.
- **Gates** are coarse: the badge or HM the story needs to reach a place the first time.
"""

import re

REGION_NAMES = {"sinnoh": "Sinnoh", "event": "Event"}

PLAYERS = [{"id": "lucas", "name": "Lucas", "gender": "male"}, {"id": "dawn", "name": "Dawn", "gender": "female"}]
STARTERS = ["turtwig", "chimchar", "piplup"]
# nuzlocke.app's leagues name the player's starter by type in the rival's team column.
STARTER_OF_TYPE = {"grass": "turtwig", "fire": "chimchar", "water": "piplup"}

# Diamond and Pearl's gym order: Fantina is fifth.
BADGES = ["coal", "forest", "cobble", "fen", "relic", "mine", "icicle", "beacon"]
BADGE_LEADERS = ["roark", "gardenia", "maylene", "wake", "fantina", "byron", "candice", "volkner"]

# Field moves: the badge that allows each outside battle and its HM, as in Platinum (the badges did not change).
FIELD_MOVES = ["rock_smash", "cut", "fly", "defog", "surf", "strength", "rock_climb", "waterfall"]
FIELD_MOVE_BADGE = {"rock_smash": "coal", "cut": "forest", "defog": "relic", "fly": "cobble", "surf": "fen",
                    "strength": "mine", "rock_climb": "icicle", "waterfall": "beacon"}
HM_FOR = {"cut": "hm01", "fly": "hm02", "surf": "hm03", "strength": "hm04", "defog": "hm05", "rock_smash": "hm06",
          "waterfall": "hm07", "rock_climb": "hm08"}

STORY_FLAGS = [
    {"id": "champion", "name": "Entered the Hall of Fame",
     "description": "Beat the Elite Four and Cynthia. Opens the post-game: Sendoff Spring and Turnback Cave, the Pokémon's "
                    "legendary forms of Dialga and Palkia at Spear Pillar, and the Snowpoint Temple's Regis once the Pokédex is upgraded."},
    {"id": "national_dex", "name": "National Pokédex",
     "description": "Professor Oak upgrades the Pokédex after the Hall of Fame once all 150 Sinnoh Pokédex species are seen. "
                    "It turns on swarms, the dual-slot tables (a Gen 3 cartridge in the DS) and the Poké Radar's wider tables.",
     "implies": ["flag:champion"]},
    {"id": "event", "name": "Event item", "unobtainable": True,
     "description": "A Mystery Gift key item (Member Card, Oak's Letter, Azure Flute, Secret Key) that normal play cannot obtain."},
]

METHOD_REQUIRES = {
    "land": [],
    "surf": ["field_move:surf"],
    "old_rod": ["item:old_rod"],
    "good_rod": ["item:good_rod"],
    "super_rod": ["item:super_rod"],
    "honey_tree": [],
}

B = lambda n: f"badge:{n}"  # noqa: E731
FM = lambda n: f"field_move:{n}"  # noqa: E731
BOSS = lambda n: f"boss:{n}"  # noqa: E731

WINDWORKS = BOSS("mars_valley_windworks")

# Places in Diamond and Pearl's order: (platinum location id, requires, extra). ``extra``: ``name``,
# ``postgame``, ``area_requires`` (replaces Platinum's), ``kind``, ``region``, ``pages`` (the Bulbapedia
# pages that list the place's items and wild Pokémon). A place that is Platinum's alone is simply absent.
PLACES = [
    ("twinleaf_town", [], {}),
    ("route_201", [], {}),
    ("lake_verity", [], {"area_requires": {"lake_verity_low_water": [B("mine")], "verity_cavern": [B("mine")]}}),
    ("sandgem_town", [], {}),
    ("route_202", [], {}),
    ("jubilife_city", [], {}),
    ("route_203", [], {}),
    ("oreburgh_gate", [], {"area_requires": {"oreburgh_gate_b1f": [FM("rock_smash")]}}),
    ("oreburgh_city", [], {}),
    ("oreburgh_mine", [], {}),
    ("route_204", [B("coal")], {"area_requires": {"route_204_north": [FM("rock_smash")]}}),
    ("ravaged_path", [B("coal"), FM("rock_smash")], {}),
    ("floaroma_town", [B("coal")], {}),
    ("floaroma_meadow", [B("coal")], {}),
    ("valley_windworks", [B("coal")], {}),
    ("route_205", [B("coal")], {"area_requires": {"route_205_north": [WINDWORKS]}}),
    ("eterna_forest", [B("coal"), WINDWORKS], {}),
    ("eterna_city", [B("coal"), WINDWORKS], {}),
    ("old_chateau", [B("forest"), FM("cut")], {}),
    ("route_211", [B("coal"), WINDWORKS], {"area_requires": {"route_211_east": [FM("strength")]}}),
    ("route_206", [B("forest"), "item:bicycle"], {}),
    ("wayward_cave", [B("forest"), "item:bicycle"], {}),
    ("route_207", [B("forest"), "item:bicycle"], {}),
    ("mt_coronet", [B("forest")], {"area_requires": {
        "mt_coronet_b1f": [FM("surf")], "mt_coronet_1f_north_room_1": [FM("strength")],
        "mt_coronet_1f_north_room_2": [FM("strength")], "mt_coronet_outside_north": [FM("strength")],
        "mt_coronet_2f": [B("icicle")], "mt_coronet_3f": [B("icicle")], "mt_coronet_4f_rooms_1_and_2": [B("icicle")],
        "mt_coronet_4f_room_3": [FM("rock_climb")], "mt_coronet_5f": [B("icicle")], "mt_coronet_6f": [B("icicle")],
        "mt_coronet_outside_south": [B("icicle")]}}),
    ("route_208", [B("forest")], {}),
    ("hearthome_city", [B("forest")], {}),
    ("route_209", [B("forest")], {}),
    ("solaceon_town", [B("forest")], {}),
    ("solaceon_ruins", [B("forest")], {}),
    ("route_210", [B("forest")], {"area_requires": {"route_210_north": [B("fen"), "item:secretpotion"]}}),
    ("route_215", [B("forest")], {}),
    ("veilstone_city", [B("forest")], {}),
    ("route_214", [B("cobble")], {}),
    ("maniac_tunnel", [B("cobble")], {}),
    ("valor_lakefront", [B("cobble")], {}),
    ("route_213", [B("cobble")], {}),
    ("pastoria_city", [B("cobble")], {}),
    ("great_marsh", [B("cobble")], {}),
    ("route_212", [B("cobble")], {}),
    ("trophy_garden", [B("cobble")], {}),
    ("celestic_town", [B("fen")], {}),
    ("route_219", [B("fen"), FM("surf")], {}),
    ("route_220", [B("fen"), FM("surf")], {}),
    ("route_221", [B("fen"), FM("surf")], {}),
    ("route_218", [B("fen")], {}),
    ("canalave_city", [B("fen")], {}),
    ("iron_island", [B("relic")], {}),
    ("lake_valor", [B("relic")], {}),
    ("fuego_ironworks", [B("relic"), FM("surf")], {}),
    ("route_216", [B("relic")], {}),
    ("route_217", [B("relic")], {}),
    ("acuity_lakefront", [B("relic")], {}),
    ("snowpoint_city", [B("relic")], {}),
    ("lake_acuity", [B("icicle")], {}),
    ("galactic_hq", [B("icicle")], {}),
    ("spear_pillar", [B("icicle"), FM("strength"), BOSS("cyrus_galactic_hq")], {}),
    ("route_222", [B("icicle")], {}),
    ("sunyshore_city", [B("icicle")], {}),
    ("route_223", [B("beacon"), FM("surf"), FM("waterfall")], {}),
    ("victory_road", [B("beacon"), FM("surf"), FM("waterfall")], {"area_requires": {
        "victory_road_1f_room_1": [FM("rock_smash"), FM("strength"), FM("rock_climb")],
        "victory_road_1f_room_2": [FM("rock_smash"), FM("strength"), FM("rock_climb")],
        "victory_road_1f_room_3": [FM("rock_smash"), FM("strength"), FM("rock_climb")],
        "victory_road_b1f": [FM("rock_smash"), FM("strength"), FM("rock_climb")]}}),
    ("pokemon_league", [B("beacon"), FM("surf"), FM("waterfall")], {}),
    # Postgame. Routes 224-230 are Sinnoh's own here (Platinum's Battle Zone is not in Diamond and Pearl).
    ("sendoff_spring", ["flag:champion", FM("rock_climb")], {"postgame": True}),
    ("snowpoint_temple", ["flag:national_dex"], {"postgame": True}),
    ("route_224", ["flag:champion", FM("surf")], {"postgame": True}),
    ("route_225", ["flag:champion", FM("surf")], {"postgame": True}),
    ("route_226", ["flag:champion", FM("surf")], {"postgame": True}),
    ("route_227", ["flag:champion", FM("surf"), FM("rock_climb")], {"postgame": True}),
    ("stark_mountain", ["flag:champion", FM("rock_climb"), FM("strength")], {"postgame": True}),
    ("route_228", ["flag:champion", FM("rock_climb")], {"postgame": True}),
    ("route_229", ["flag:champion", FM("rock_climb")], {"postgame": True}),
    ("route_230", ["flag:champion", FM("surf")], {"postgame": True}),
    ("resort_area", ["flag:champion", FM("rock_climb")], {"postgame": True}),
    ("fullmoon_island", ["flag:event"], {"postgame": True}),
    ("newmoon_island", ["flag:event"], {"postgame": True, "region": "event"}),
    ("flower_paradise", ["flag:event"], {"postgame": True, "region": "event"}),
    ("hall_of_origin", ["flag:event"], {"postgame": True, "region": "event"}),
]

# PokeAPI location names that are not Platinum-style ``route_N`` or ``<name>``.
API_PLACE = {
    "sinnoh-victory-road": "victory_road", "sinnoh-pokemon-league": "pokemon_league", "lost-tower": "route_209",
    "ruin-maniac-cave": "maniac_tunnel", "turnback-cave": "sendoff_spring", "sendoff-spring": "sendoff_spring",
    "sinnoh-hall-of-origin-1": "hall_of_origin", "galactic-hq": "galactic_hq",
}
# PokeAPI lists these but they are not places with wild tables of their own.
NOT_IN_DP = {"sinnoh-pokemart", "roaming-sinnoh"}

# PokeAPI area -> Platinum's area id where the two name the same place by a direction or a floor.
AREA_OVERRIDES = {
    "sinnoh-route-204-south-towards-jubilife-city": "route_204_south",
    "sinnoh-route-204-north-towards-floaroma-town": "route_204_north",
    "sinnoh-route-205-south-towards-floaroma-town": "route_205_south",
    "sinnoh-route-205-east-towards-eterna-city": "route_205_north",
    "sinnoh-route-210-south-towards-solaceon-town": "route_210_south",
    "sinnoh-route-210-west-towards-celestic-town": "route_210_north",
    "sinnoh-route-211-west-towards-eterna-city": "route_211_west",
    "sinnoh-route-211-east-towards-celestic-town": "route_211_east",
    "sinnoh-route-212-north-towards-hearthome-city": "route_212_north",
    "sinnoh-route-212-east-towards-pastoria-city": "route_212_south",
    "lake-verity-before-galactic-intervention": "lake_verity",
    "lake-verity-after-galactic-intervention": "lake_verity_low_water",
    **{f"lost-tower-{n}f": f"route_209_lost_tower_{n}f" for n in range(1, 6)},
}
# Names for areas this build adds (the rest are the PokeAPI area name in title case).
AREA_NAMES = {
    "oreburgh_mine_1f": "Oreburgh Mine 1F",
    "sendoff_spring_pillar_1": "Turnback Cave: pillar 1", "sendoff_spring_pillar_2": "Turnback Cave: pillar 2",
    "sendoff_spring_pillar_3": "Turnback Cave: pillar 3", "sendoff_spring_before_pillar_1": "Turnback Cave: before pillar 1",
    "sendoff_spring_between_pillars_1_and_2": "Turnback Cave: between pillars 1 and 2",
    "sendoff_spring_between_pillars_2_and_3": "Turnback Cave: between pillars 2 and 3",
    "sendoff_spring_after_pillar_3": "Turnback Cave: after pillar 3",
    "maniac_tunnel_0_9_different_unown_caught": "Ruin Maniac Cave: 0-9 Unown caught",
    "maniac_tunnel_10_25_different_unown_caught": "Ruin Maniac Cave: 10-25 Unown caught",
    "maniac_tunnel_26_plus_different_unown_caught": "Ruin Maniac Cave: 26 or more Unown caught",
    "lake_verity_before_galactic_intervention": "Lake Verity (before Team Galactic)",
    "lake_verity_after_galactic_intervention": "Lake Verity (after Team Galactic)",
    "stark_mountain": "Stark Mountain (outside)", "stark_mountain_entrance": "Stark Mountain entrance",
    "stark_mountain_inside": "Stark Mountain (inside)",
}
# Gates of the areas this build adds, in addition to the place's (Platinum's ids are in PLACES' ``area_requires``).
NEW_AREA_REQUIRES = {
    "mt_coronet_b1f": [FM("surf")],
    "mt_coronet_4f_small_room": [FM("rock_climb")],
    "mt_coronet_exterior_snowfall": [B("icicle")], "mt_coronet_exterior_blizzard": [B("icicle")],
    "mt_coronet_1f_route_216": [B("icicle")],
    "sendoff_spring_pillar_1": [], "victory_road_inside": [FM("rock_smash"), FM("strength")],
    "lake_verity_low_water": ["boss:mars_lake_verity"],
}

# Move tutors (Bulbapedia "Move Tutor"): Diamond and Pearl have two, and no shard tutors.
TUTORS = {
    "draco_meteor": ("route_210", None, "Grandma Wilma's house teaches it to a Dragon-type with maximum friendship."),
    "frenzy_plant": ("route_228", None, "Teaches the move of a fully evolved first partner's type (Grass) at maximum friendship, as often as you like."),
    "blast_burn": ("route_228", None, "Teaches the move of a fully evolved first partner's type (Fire) at maximum friendship, as often as you like."),
    "hydro_cannon": ("route_228", None, "Teaches the move of a fully evolved first partner's type (Water) at maximum friendship, as often as you like."),
}
TUTOR_REQUIRES = {}

# Bulbapedia pages per place: the place's own page (items and wild Pokémon sections), and the pages of
# buildings and caves inside it whose items and tables Bulbapedia keeps apart.
def _route(n):
    return f"Sinnoh Route {n}"


PLACE_PAGES = {
    "newmoon_island": ["Newmoon Island"],
    "flower_paradise": ["Flower Paradise"],
    "hall_of_origin": ["Hall of Origin"],
    "twinleaf_town": ["Twinleaf Town"],
    "route_201": [_route(201)],
    "lake_verity": ["Lake Verity"],
    "sandgem_town": ["Sandgem Town"],
    "route_202": [_route(202)],
    "jubilife_city": ["Jubilife City"],
    "route_203": [_route(203)],
    "oreburgh_gate": ["Oreburgh Gate"],
    "oreburgh_city": ["Oreburgh City"],
    "oreburgh_mine": ["Oreburgh Mine"],
    "route_204": [_route(204)],
    "ravaged_path": ["Ravaged Path"],
    "floaroma_town": ["Floaroma Town"],
    "floaroma_meadow": ["Floaroma Meadow"],
    "valley_windworks": ["Valley Windworks"],
    "route_205": [_route(205)],
    "eterna_forest": ["Eterna Forest"],
    "eterna_city": ["Eterna City"],
    "old_chateau": ["Old Chateau"],
    "route_211": [_route(211)],
    "route_206": [_route(206)],
    "wayward_cave": ["Wayward Cave"],
    "route_207": [_route(207)],
    "mt_coronet": ["Mt. Coronet"],
    "route_208": [_route(208)],
    "hearthome_city": ["Hearthome City"],
    "route_209": [_route(209), "Lost Tower"],
    "solaceon_town": ["Solaceon Town"],
    "solaceon_ruins": ["Solaceon Ruins"],
    "route_210": [_route(210)],
    "route_215": [_route(215)],
    "veilstone_city": ["Veilstone City"],
    "route_214": [_route(214)],
    "maniac_tunnel": ["Maniac Tunnel"],
    "valor_lakefront": ["Valor Lakefront"],
    "route_213": [_route(213)],
    "pastoria_city": ["Pastoria City"],
    "great_marsh": ["Great Marsh"],
    "route_212": [_route(212)],
    "trophy_garden": ["Trophy Garden"],
    "celestic_town": ["Celestic Town"],
    "route_219": [_route(219)],
    "route_220": [_route(220)],
    "route_221": [_route(221)],
    "route_218": [_route(218)],
    "canalave_city": ["Canalave City"],
    "iron_island": ["Iron Island"],
    "lake_valor": ["Lake Valor"],
    "fuego_ironworks": ["Fuego Ironworks"],
    "route_216": [_route(216)],
    "route_217": [_route(217)],
    "acuity_lakefront": ["Acuity Lakefront"],
    "snowpoint_city": ["Snowpoint City"],
    "lake_acuity": ["Lake Acuity"],
    "galactic_hq": ["Team Galactic HQ"],
    "spear_pillar": ["Spear Pillar"],
    "route_222": [_route(222)],
    "sunyshore_city": ["Sunyshore City"],
    "route_223": [_route(223)],
    "victory_road": ["Victory Road (Sinnoh)"],
    "pokemon_league": ["Pokémon League (Sinnoh)"],
    "sendoff_spring": ["Sendoff Spring", "Turnback Cave"],
    "snowpoint_temple": ["Snowpoint Temple"],
    "route_224": [_route(224)],
    "route_225": [_route(225)],
    "route_226": [_route(226)],
    "route_227": [_route(227)],
    "stark_mountain": ["Stark Mountain"],
    "route_228": [_route(228)],
    "route_229": [_route(229)],
    "route_230": [_route(230)],
    "resort_area": ["Resort Area"],
    "fullmoon_island": ["Fullmoon Island"],
}

# Boss pages: the Diamond and Pearl sections of each trainer's page hold the parties.
BOSS_PAGES = ["Roark", "Gardenia", "Maylene", "Crasher Wake", "Fantina", "Byron", "Candice", "Volkner", "Aaron", "Bertha",
              "Flint", "Lucian", "Cynthia", "Barry (game)/Diamond and Pearl", "Mars", "Jupiter", "Saturn", "Cyrus"]


def bulbapedia_titles():
    out = [t for ts in PLACE_PAGES.values() for t in ts] + BOSS_PAGES + ["Honey tree", "Move Tutor"]
    return list(dict.fromkeys(out))


# Bosses in story order of the place they appear: (id, name, kind, place, nuzlocke.app league id, options).
# Options: ``badge``, ``gym`` (the area), ``after`` (a place: the fight follows that place's first visit),
# ``pages`` (Bulbapedia pages that list the party), ``double``, ``notes``.
BOSSES = [
    ("rival_route_203", "Barry (Route 203)", "rival", "route_203", "b1", {"pages": ["Barry (game)/Diamond and Pearl"]}),
    ("roark", "Roark", "gym_leader", "oreburgh_city", "1", {"badge": "coal", "gym": "oreburgh_city_gym", "pages": ["Roark"]}),
    ("mars_valley_windworks", "Commander Mars (Valley Windworks)", "evil_team", "valley_windworks", "mars1", {"pages": ["Mars"]}),
    ("gardenia", "Gardenia", "gym_leader", "eterna_city", "2", {"badge": "forest", "gym": "eterna_city_gym", "pages": ["Gardenia"]}),
    ("jupiter_eterna", "Commander Jupiter (Eterna City)", "evil_team", "eterna_city", "jup1", {"pages": ["Jupiter"]}),
    ("rival_hearthome_city", "Barry (Hearthome City)", "rival", "hearthome_city", "b2", {"pages": ["Barry (game)/Diamond and Pearl"]}),
    ("maylene", "Maylene", "gym_leader", "veilstone_city", "3", {"badge": "cobble", "gym": "veilstone_city_gym", "pages": ["Maylene"]}),
    ("wake", "Crasher Wake", "gym_leader", "pastoria_city", "4", {"badge": "fen", "gym": "pastoria_city_gym", "pages": ["Crasher Wake"]}),
    ("rival_pastoria_city", "Barry (Pastoria City)", "rival", "pastoria_city", "b3", {"pages": ["Barry (game)/Diamond and Pearl"]}),
    ("fantina", "Fantina", "gym_leader", "hearthome_city", "5", {"badge": "relic", "gym": "hearthome_city_gym_leader_room", "after": "trophy_garden",
                                                                  "pages": ["Fantina"],
                                                                  "notes": "The fifth gym: Hearthome's gym opens to its leader only after the Pastoria gym (Platinum puts Fantina third)."}),
    ("rival_canalave_city", "Barry (Canalave City)", "rival", "canalave_city", "b4", {"pages": ["Barry (game)/Diamond and Pearl"]}),
    ("byron", "Byron", "gym_leader", "canalave_city", "6", {"badge": "mine", "gym": "canalave_city_gym", "pages": ["Byron"]}),
    ("saturn_valor_cavern", "Commander Saturn (Lake Valor)", "evil_team", "lake_valor", "sat1", {"gym": "valor_cavern", "pages": ["Saturn"]}),
    ("mars_lake_verity", "Commander Mars (Lake Verity)", "evil_team", "lake_verity", "mars2", {"after": "lake_valor", "pages": ["Mars"]}),
    ("candice", "Candice", "gym_leader", "snowpoint_city", "7", {"badge": "icicle", "gym": "snowpoint_city_gym", "pages": ["Candice"]}),
    ("saturn_galactic_hq", "Commander Saturn (Galactic HQ)", "evil_team", "galactic_hq", "sat2", {"pages": ["Saturn"]}),
    ("cyrus_galactic_hq", "Cyrus (Galactic HQ)", "evil_team", "galactic_hq", "cyr1", {"pages": ["Cyrus"]}),
    ("mars_jupiter_spear_pillar", "Commanders Mars and Jupiter (Spear Pillar)", "evil_team", "spear_pillar", "mnj",
     {"double": True, "pages": ["Mars", "Jupiter"]}),
    ("cyrus_spear_pillar", "Cyrus (Spear Pillar)", "evil_team", "spear_pillar", "cyr2", {"pages": ["Cyrus"]}),
    ("volkner", "Volkner", "gym_leader", "sunyshore_city", "8", {"badge": "beacon", "gym": "sunyshore_city_gym_room_3", "pages": ["Volkner"]}),
    ("rival_pokemon_league", "Barry (Pokémon League)", "rival", "pokemon_league", "b5", {"pages": ["Barry (game)/Diamond and Pearl"]}),
    ("aaron", "Aaron", "elite_four", "pokemon_league", "e1", {"gym": "pokemon_league_aaron_room", "pages": ["Aaron"]}),
    ("bertha", "Bertha", "elite_four", "pokemon_league", "e2", {"gym": "pokemon_league_bertha_room", "pages": ["Bertha"]}),
    ("flint", "Flint", "elite_four", "pokemon_league", "e3", {"gym": "pokemon_league_flint_room", "pages": ["Flint"]}),
    ("lucian", "Lucian", "elite_four", "pokemon_league", "e4", {"gym": "pokemon_league_lucian_room", "pages": ["Lucian"]}),
    ("cynthia", "Cynthia", "champion", "pokemon_league", "c", {"gym": "pokemon_league_champion_room", "pages": ["Cynthia"]}),
]
CLASS_NAME = {"rival": "Rival", "gym_leader": "Gym Leader", "evil_team": "Team Galactic", "elite_four": "Elite Four", "champion": "Champion"}

# Where nuzlocke.app's party and Bulbapedia's differ in a level, Bulbapedia's pinned page is followed (its Diamond and
# Pearl table agrees with its BDSP one for these, which kept the battles): boss id -> {position in nuzlocke.app's team: level}.
NZ_LEVEL_FIX = {
    "saturn_galactic_hq": {2: 38},          # Bronzor: nuzlocke.app has 35, as for the first battle
    "mars_jupiter_spear_pillar": {4: 41},   # Jupiter's Golbat: 41, not 42
    "cynthia": {2: 63},                     # Lucario: 63, not 64
}

# Key items the item lists place on a page other than the place they belong to, or that need a gate.
ITEM_PLACE = {}  # (item) -> place
ITEM_REQUIRES = {"poke_radar": ["flag:national_dex"]}
# Bulbapedia item ids that differ from the catalogue's, and ids to skip (Underground goods, BDSP-only items).
ITEM_ALIASES = {"bike": "bicycle", "secret_medicine": "secretpotion", "paralyze_heal": "parlyz_heal", "x_sp_atk": "x_special",
                "lunar_feather": "lunar_wing"}
ITEM_SKIP = {"running_shoes", "guidebook", "move_trap", "bubble_trap", "leaf_trap", "prism_sphere", "red_sphere", "blue_sphere",
             "digger_drill", "plain_table", "wooden_chair", "small_bookshelf", "buneary_doll", "turtwig_doll", "chimchar_doll",
             "piplup_doll", "pretty_gem", "shiny_gem", "mystic_gem", "glitter_gem"}
# Gifts the item lists omit: (item, place, requires, hint, source note).
EXTRA_GIFTS = [
    ("super_rod", "route_225", ["flag:champion"], "From the Fisherman near the Route 225 gate. Bulbapedia lists Diamond, Pearl and Platinum together "
                                                  "(Platinum's gate leads to the Fight Area); the Super Rod is a postgame item in Diamond and Pearl.",
     "Bulbapedia: Super Rod"),
]


# Gifts, statics, trades and roamers: (Platinum's record to start from, what differs here). Everything not listed is
# Platinum's alone (Togepi's Egg, Porygon, Giratina, the Regis' ruins, the birds, the Battle Zone's trade) or a Mystery
# Gift and not in a normal run. Levels and conditions are PokeAPI's, checked against Bulbapedia's place pages.
_PK = {"pokeapi": "location-area encounters (diamond, pearl)"}
SPECIALS = [
    ("starter", {"location": "lake_verity", "area": "lake_verity", "source": {"pokeapi": "Lake Verity gift (diamond, pearl)"},
                 "notes": "Professor Rowan's briefcase at Lake Verity: Turtwig, Chimchar or Piplup at Lv5."}),
    ("roamer_mesprit", {"requires": ["boss:cyrus_spear_pillar"], "source": _PK,
                        "notes": "Starts roaming after Team Galactic is beaten at Spear Pillar and you have met Mesprit at Lake Verity."}),
    ("roamer_cresselia", {"requires": ["flag:event"], "event_only": True, "source": _PK,
                          "notes": "Roams after the Darkrai event (Member Card, Newmoon Island) and Fullmoon Island: a Mystery Gift event."}),
    ("trade_abra", {"source": _PK}),
    ("trade_chatot", {"source": _PK}),
    ("trade_haunter", {"source": _PK}),
    ("trade_magikarp", {"location": "route_226", "source": _PK}),
    ("fossil_skull_fossil", {"source": _PK}), ("fossil_armor_fossil", {"source": _PK}), ("fossil_old_amber", {"source": _PK}),
    ("fossil_helix_fossil", {"source": _PK}), ("fossil_dome_fossil", {"source": _PK}), ("fossil_root_fossil", {"source": _PK}),
    ("fossil_claw_fossil", {"source": _PK}),
    ("static_drifloon", {"level": 22, "requires": ["boss:mars_valley_windworks"], "source": _PK,
                         "notes": "Appears at the Valley Windworks gate on Fridays once Mars is beaten."}),
    ("static_rotom", {"level": 15, "source": _PK}),
    ("gift_eevee", {"level": 5, "requires": ["flag:national_dex"], "source": {"bulbapedia": "Hearthome City", "pokeapi": "gift (diamond, pearl)"},
                    "notes": "Bebe in Hearthome City gives a Lv5 Eevee once you have the National Pokédex (Platinum gives a Lv20 one at once)."}),
    (None, {"id": "gift_happiny_egg", "type": "gift_egg", "name": "Happiny Egg", "location": "hearthome_city", "area": "hearthome_city",
            "species": "happiny", "level": 1, "requires": [], "source": {"bulbapedia": "Hearthome City", "pokeapi": "gift-egg (diamond, pearl)"},
            "notes": "A hiker in Hearthome City gives the Egg; it hatches at Lv1."}),
    ("gift_riolu_egg", {"source": {"bulbapedia": "Iron Island", "pokeapi": "gift-egg (diamond, pearl)"}}),
    ("static_spiritomb", {"requires": ["item:explorer_kit"], "source": _PK,
                          "notes": "The Hallowed Tower on Route 209, after the Odd Keystone is placed and 32 people are greeted in the Underground."}),
    ("static_azelf", {"requires": ["badge:mine", "boss:cyrus_spear_pillar"], "source": _PK,
                      "notes": "Valor Cavern at Lake Valor, after Team Galactic is beaten at Spear Pillar."}),
    ("static_uxie", {"requires": ["badge:icicle", "boss:cyrus_spear_pillar"], "source": _PK,
                     "notes": "Acuity Cavern at Lake Acuity, after Team Galactic is beaten at Spear Pillar."}),
    ("static_dialga", {"only": "diamond", "level": 47, "requires": ["badge:icicle", "field_move:strength", "boss:cyrus_spear_pillar"], "source": _PK,
                       "notes": "Spear Pillar, after Cyrus (Diamond only)."}),
    ("static_palkia", {"only": "pearl", "level": 47, "requires": ["badge:icicle", "field_move:strength", "boss:cyrus_spear_pillar"], "source": _PK,
                       "notes": "Spear Pillar, after Cyrus (Pearl only)."}),
    ("static_heatran", {"level": 70, "source": _PK,
                        "notes": "Stark Mountain's innermost room, after Buck returns to the Battleground."}),
    ("static_regigigas", {"level": 70, "event_only": True, "requires": ["flag:event"], "source": _PK,
                          "notes": "Snowpoint Temple's lowest floor needs Regirock, Regice and Registeel in the party, which Diamond and Pearl cannot "
                                   "catch (they are traded from the Hoenn games)."}),
    ("static_darkrai", {"level": 40, "source": _PK}), ("static_shaymin", {"level": 30, "source": _PK}),
    ("static_arceus", {"level": 80, "source": _PK}),
]
