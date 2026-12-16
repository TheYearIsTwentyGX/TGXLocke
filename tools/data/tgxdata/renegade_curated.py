"""Hand-written Renegade Platinum knowledge: how the docs' names map onto Platinum's ids.

Everything numeric comes from the documentation (tgxdata/renegade.py). This file says where
things are: which Platinum areas a "Wild Pokemon.txt" heading covers, which location a
"Trainer Pokemon.txt" section is, the gifts and statics of "Special Events.txt" with their
gates, the battles the hack adds, and the metadata of the eleven moves it writes over old ones.
Each entry is checked against the Platinum data by renegade_build.py, which fails on a name it
cannot place.
"""

from collections import OrderedDict

# --------------------------------------------------------------------------- wild areas

# "Wild Pokemon.txt" heading -> Platinum encounter areas. A heading covers every area listed.
CORONET_4F = ["mt_coronet_4f_rooms_1_and_2", "mt_coronet_4f_room_3"]
OLD_CHATEAU = ["old_chateau", "old_chateau_back_east_room", "old_chateau_back_middle_east_room", "old_chateau_back_middle_room",
               "old_chateau_back_middle_west_room", "old_chateau_back_west_room", "old_chateau_corridor", "old_chateau_dining_area",
               "old_chateau_side_rooms"]
WILD_AREAS = {
    "Twinleaf Town": ["twinleaf_town"],
    "Lake Verity": ["lake_verity", "lake_verity_low_water"],
    "Route 204 ~ South": ["route_204_south"], "Route 204 ~ North": ["route_204_north"],
    "Oreburgh Gate ~ 1F": ["oreburgh_gate_1f"], "Oreburgh Gate ~ B1F": ["oreburgh_gate_b1f"],
    # pokeplatinum numbers the mine's floors from its entrance: the docs' 1F is its B1F.
    "Oreburgh Mine ~ 1F": ["oreburgh_mine_b1f"], "Oreburgh Mine ~ B1F": ["oreburgh_mine_b2f"],
    "Valley Windworks": ["valley_windworks_outside"],
    "Route 205 ~ South": ["route_205_south"], "Route 205 ~ North": ["route_205_north"],
    "Eterna Forest ~ Outside": ["eterna_forest_outside"],
    "Old Chateau": OLD_CHATEAU,
    "Route 211 ~ West": ["route_211_west"], "Route 211 ~ East": ["route_211_east"],
    "Mt. Coronet ~ Route 211 Entrance": ["mt_coronet_1f_north_room_1"],
    "Mt. Coronet ~ Tunnel to Route 211 Entrance": ["mt_coronet_1f_tunnel_room"],
    "Mt. Coronet ~ B1F": ["mt_coronet_b1f"],
    "Mt. Coronet ~ Route 216 Entrance": ["mt_coronet_1f_north_room_2"],
    "Mt. Coronet ~ Route 207 Entrance": ["mt_coronet_1f_south"],
    "Mt. Coronet ~ 2F": ["mt_coronet_2f"], "Mt. Coronet ~ 3F": ["mt_coronet_3f"],
    "Mt. Coronet ~ Snow Area": ["mt_coronet_outside_south"], "Mt. Coronet ~ Summit": ["mt_coronet_outside_north"],
    "Mt. Coronet ~ 4F": CORONET_4F, "Mt. Coronet ~ 5F": ["mt_coronet_5f"], "Mt. Coronet ~ 6F": ["mt_coronet_6f"],
    # The docs' 7F (the room before the summit) has no wild table of its own in pokeplatinum.
    "Mt. Coronet ~ 7F": [],
    "Wayward Cave": ["wayward_cave_1f", "wayward_cave_b1f"],
    "Route 212 ~ North": ["route_212_north"], "Route 212 ~ South": ["route_212_south"],
    "Lost Tower": [f"route_209_lost_tower_{n}f" for n in range(1, 6)],
    "Solaceon Ruins": None,  # every solaceon_ruins_* area (filled in by the builder)
    "Route 210 ~ South": ["route_210_south"], "Route 210 ~ North": ["route_210_north"],
    "Maniac Tunnel": ["maniac_tunnel", "ruin_maniac_cave_long", "ruin_maniac_cave_short"],
    "Great Marsh ~ Area 1/2": ["great_marsh_1", "great_marsh_2"], "Great Marsh ~ Area 3/4": ["great_marsh_3", "great_marsh_4"],
    "Great Marsh ~ Area 5/6": ["great_marsh_5", "great_marsh_6"],
    "Fuego Ironworks": ["fuego_ironworks_outside"],
    "Iron Island ~ Outside": ["iron_island"],
    "Iron Island ~ 1F, B1F": ["iron_island_1f", "iron_island_b1f_left_room", "iron_island_b1f_right_room"],
    "Iron Island ~ B2F, B3F": ["iron_island_b2f_left_room", "iron_island_b2f_right_room", "iron_island_b3f"],
    "Snowpoint Temple": [f"snowpoint_temple_{f}" for f in ("1f", "b1f", "b2f", "b3f", "b4f", "b5f")],
    "Turnback Cave": None,  # every turnback_cave_* area
    "Victory Road ~ 1F": ["victory_road_1f"], "Victory Road ~ 2F": ["victory_road_2f"], "Victory Road ~ B1F": ["victory_road_b1f"],
    "Victory Road ~ 1F Back 1": ["victory_road_1f_room_1"], "Victory Road ~ 1F Back 2": ["victory_road_1f_room_2"],
    "Victory Road ~ 1F Back 3": ["victory_road_1f_room_3"],
    "Stark Mountain ~ Outside": ["stark_mountain_outside"], "Stark Mountain ~ Entrance": ["stark_mountain_room_1"],
    "Stark Mountain ~ Interior": ["stark_mountain_room_2"],
}
# Every other heading is a single area whose id is the heading in snake case ("Route 201" -> route_201).

# --------------------------------------------------------------------------- trainer sections

# "Trainer Pokemon.txt" section -> (Platinum location, area or None for the location's main area).
SECTIONS = {
    "Jubilife City ~ Trainer School": ("jubilife_city", "trainers_school"),
    "Oreburgh City ~ Oreburgh Gate": ("oreburgh_gate", "oreburgh_gate_1f"),
    "Oreburgh City ~ Oreburgh Mine": ("oreburgh_mine", "oreburgh_mine_b1f"),
    "Oreburgh City ~ Oreburgh Gym": ("oreburgh_city", "oreburgh_city_gym"),
    "Eterna City ~ Eterna Gym": ("eterna_city", "eterna_city_gym"),
    "Eterna City ~ Team Galactic Building": ("eterna_city", None),
    "Hearthome City ~ Hearthome Gym": ("hearthome_city", "hearthome_city_gym"),
    "Veilstone City ~ Veilstone Gym": ("veilstone_city", "veilstone_city_gym"),
    "Pastoria City ~ Pastoria Gym": ("pastoria_city", "pastoria_city_gym"),
    "Canalave City ~ Canalave Gym": ("canalave_city", "canalave_city_gym"),
    "Snowpoint City ~ Snowpoint Gym": ("snowpoint_city", "snowpoint_city_gym"),
    "Sunyshore City ~ Sunyshore Gym": ("sunyshore_city", "sunyshore_city_gym_room_1"),
    "Lost Tower": ("route_209", "route_209_lost_tower_1f"),
    "Seven Stars Restaurant": ("valor_lakefront", "restaurant"),
    "Pal Park": ("route_221", None),
    "Battleground": ("survival_area", "battleground"),
    "Pokémon League ~ Round 1": ("pokemon_league", None),
    "Pokémon League ~ Round 2": ("pokemon_league", None),
    "Mt. Coronet ~ 3F": ("mt_coronet", "mt_coronet_3f"), "Mt. Coronet ~ 4F": ("mt_coronet", "mt_coronet_4f_rooms_1_and_2"),
    "Mt. Coronet ~ 6F": ("mt_coronet", "mt_coronet_6f"), "Mt. Coronet ~ 7F": ("mt_coronet", "mt_coronet_6f"),
    "Mt. Coronet ~ Tunnel to Route 211 Entrance": ("mt_coronet", "mt_coronet_1f_tunnel_room"),
    "Victory Road ~ East": ("victory_road", "victory_road_1f"),
    "Stark Mountain ~ Outside": ("stark_mountain", "stark_mountain_outside"),
    "Stark Mountain ~ Entrance": ("stark_mountain", "stark_mountain_room_1"),
    "Stark Mountain ~ Interior": ("stark_mountain", "stark_mountain_room_2"),
}
# Sections left out: the reporters and others who wait in Pokémon Centers for rematches only.
SKIP_SECTIONS = {"Pokémon Center"}
# Teams the docs list that the player does not battle: Barry fights beside the player at Spear
# Pillar and in the Fight Area; Cyrus's Dialga and Palkia line in the Distortion World is the
# scripted legendary pair (0 IVs), not a trainer battle.
ALLY_TEAMS = {("Spear Pillar", "PKMN Trainer Barry"), ("Fight Area", "PKMN Trainer Barry")}
SCRIPTED_SPECIES = {"palkia", "dialga"}

# Doc label prefixes -> Platinum "class_name name" prefixes, where the spellings differ.
LABEL_PREFIXES = {"pkmntrainer": "pokemontrainer"}
# Whole-label typos in the docs.
LABEL_ALIASES = {"leaderbryon": "leaderbyron"}
# Doc teams whose Platinum trainer is elsewhere than the doc section: (section, label) -> Platinum location.
TRAINER_LOCATIONS = {("Hearthome City ~ Hearthome Gym", "PKMN Trainer Barry"): "route_209"}
DOUBLE_CLASSES = {"Twins", "Young Couple", "Interviewers", "Double Team", "Belle & Pa", "Sis and Bro"}

# --------------------------------------------------------------------------- bosses

# The battles Renegade Platinum adds, placed after a Platinum timeline entry:
# id, name, kind, (location, area), trainer label in its section, section, after (type, id), extra flags, nzsav
NEW_BOSSES = [
    ("lucas_dawn_route_202", "Lucas or Dawn (Route 202)", "rival", "Route 202", ("location", "route_202"), {}, None),
    # Trainer Pokemon.txt:118 lists this Jubilife City section after the Oreburgh Gym (:104): the fight on the way back
    # north after Roark, not on the first visit.
    ("lucas_dawn_jubilife", "Lucas or Dawn (Jubilife City)", "rival", "Jubilife City", ("boss", "roark"), {}, None),
    ("cheryl_eterna_forest", "Cheryl (Eterna Forest)", "mini_boss", "Eterna Forest", ("location", "eterna_forest"), {"optional": True}, "cheryl"),
    ("lucas_dawn_route_207", "Lucas or Dawn (Route 207)", "rival", "Route 207", ("location", "route_207"), {}, "d1"),
    ("mira_wayward_cave", "Mira (Wayward Cave)", "mini_boss", "Wayward Cave", ("location", "wayward_cave"), {"optional": True}, "mira"),
    ("aaron_route_208", "Aaron (Route 208)", "mini_boss", "Route 208", ("location", "route_208"), {"optional": True}, "aaron"),
    # Trainer Pokemon.txt:416 lists Route 212 North right after the Hearthome Gym, and Saturn's Lv34 sits between
    # Fantina's 33 and Maylene's 39 (nuzlocke.app's renplat.txt has the same order); Platinum's timeline reaches
    # the rest of Route 212 from Pastoria.
    ("saturn_route_212", "Saturn (Route 212)", "evil_team", "Route 212 ~ North", ("boss", "rival_route_209"), {}, "sat1"),
    # Route 210 North (Trainer Pokemon.txt:679) comes after the Pastoria Gym (:661): the SecretPotion clears the Psyduck.
    ("lucas_dawn_route_210", "Lucas or Dawn (Route 210)", "rival", "Route 210 ~ North", ("boss", "wake"), {}, "d2"),
    ("darach_pal_park", "Darach (Pal Park)", "mini_boss", "Pal Park", ("location", "route_221"), {"optional": True}, "darach"),
    ("riley_iron_island", "Riley (Iron Island)", "mini_boss", "Iron Island", ("location", "iron_island"), {"optional": True}, "riley"),
    ("dahlia_sunyshore", "Dahlia (Sunyshore City)", "mini_boss", "Sunyshore City", ("location", "sunyshore_city"), {"optional": True}, "dahlia"),
    ("marley_victory_road", "Marley (Victory Road)", "mini_boss", "Victory Road ~ East", ("location", "victory_road"), {"optional": True}, "marley"),
    ("lucas_dawn_route_224", "Lucas or Dawn (Route 224)", "rival", "Route 224", ("location", "route_224"), {"postgame": True}, "d3"),
    ("buck_route_227", "Buck (Route 227)", "mini_boss", "Route 227", ("location", "route_227"), {"optional": True, "postgame": True}, None),
    ("mars_stark_mountain", "Mars (Stark Mountain)", "evil_team", "Stark Mountain ~ Entrance", ("location", "stark_mountain"),
     {"postgame": True}, None),
    ("jupiter_stark_mountain", "Jupiter (Stark Mountain)", "evil_team", "Stark Mountain ~ Entrance", ("location", "stark_mountain"),
     {"postgame": True}, None),
    ("steven_oreburgh", "Steven (Oreburgh City)", "mini_boss", "Oreburgh City", ("location", "pokemon_league"), {"optional": True, "postgame": True}, None),
]
# Who each new boss's trainer label is.
NEW_BOSS_LABELS = {
    "cheryl_eterna_forest": ["PKMN Trainer Cheryl"], "mira_wayward_cave": ["PKMN Trainer Mira"],
    "aaron_route_208": ["Elite Four Aaron"], "saturn_route_212": ["Commander Saturn"], "riley_iron_island": ["PKMN Trainer Riley"],
    "marley_victory_road": ["PKMN Trainer Marley"], "buck_route_227": ["PKMN Trainer Buck"],
    "darach_pal_park": ["Castle Valet Darach"], "dahlia_sunyshore": ["Arcade Star Dahlia"],
    "mars_stark_mountain": ["Commander Mars"], "jupiter_stark_mountain": ["Commander Jupiter"], "steven_oreburgh": ["PKMN Trainer Steven"],
}
# nuzlocke.app's renplat league ids (domtronn/nuzlocke.data leagues/renplat.txt) for Platinum's bosses.
NZSAV = {
    "roark": "1", "gardenia": "2", "fantina": "3", "maylene": "4", "wake": "5", "byron": "6", "candice": "7", "volkner": "8",
    "rival_route_201": "b1", "rival_route_203": "b2", "rival_route_209": "b3", "rival_pastoria_city": "b4",
    "rival_canalave_city": "b5", "rival_pokemon_league": "b6",
    "mars_valley_windworks": "mars1", "jupiter_eterna": "jup1", "cyrus_celestic": "cyr1", "mars_lake_verity": "mars2",
    "cyrus_galactic_hq": "cyr2", "saturn_galactic_hq": "sat3", "mars_spear_pillar": "mnj", "saturn_valor_cavern": "sat2",
    # cyr3 is the scripted Palkia and Dialga pair; cyr4 is Cyrus's own team
    "cyrus_distortion_world": "cyr4",
    "aaron": "e1a", "bertha": "e2a", "flint": "e3a", "lucian": "e4a", "cynthia": "ca",
}
# Lucas or Dawn has the starter weak to the player's (Barry has the strong one).
WEAK_TO = {"turtwig": "piplup", "chimchar": "turtwig", "piplup": "chimchar"}

# --------------------------------------------------------------------------- moves

# The eleven moves written over old ones. Numbers come from PokeAPI (Ultra Sun and Ultra Moon)
# and Move Changes.txt; these are the Gen 4 engine facts the docs imply: the effect the move
# runs, its target and flags.
NEW_MOVES = OrderedDict([
    ("draining_kiss", dict(effect="recover_half_damage_dealt", target="selected", flags=["makes_contact", "protect_affected", "mirror_move_affected"])),
    ("scald", dict(effect="thaw_and_burn_hit", target="selected", flags=["protect_affected", "mirror_move_affected"])),
    ("icicle_crash", dict(effect="flinch_hit", target="selected", flags=["protect_affected", "mirror_move_affected"])),
    ("drill_run", dict(effect="high_critical", target="selected", flags=["makes_contact", "protect_affected", "mirror_move_affected", "kings_rock_affected"])),
    ("moonblast", dict(effect="lower_sp_atk_hit", target="selected", flags=["protect_affected", "mirror_move_affected"])),
    ("dazzling_gleam", dict(effect="hit", target="both", flags=["protect_affected", "mirror_move_affected"])),
    ("disarming_voice", dict(effect="bypass_accuracy", target="both", flags=["protect_affected", "mirror_move_affected"])),
    ("bulldoze", dict(effect="speed_down_hit", target="foes_and_ally", flags=["protect_affected", "mirror_move_affected"])),
    ("play_rough", dict(effect="lower_attack_hit", target="selected", flags=["makes_contact", "protect_affected", "mirror_move_affected"])),
    ("hurricane", dict(effect="hit", target="selected", flags=["protect_affected", "mirror_move_affected"])),
    ("wild_charge", dict(effect="recoil_quarter", target="selected", flags=["makes_contact", "protect_affected", "mirror_move_affected", "kings_rock_affected"])),
])
# Move Changes.txt "Effect:" lines -> the Gen 4 effect id.
EFFECT_TEXT = {"High Critical Ratio": "high_critical", "May Raise Attack (10%)": "raise_attack_hit", "No Effect": "hit",
               "Burn (30%) + Self thaw": "thaw_and_burn_hit"}
EFFECT_CHANCE = {"May Raise Attack (10%)": 10, "No Effect": 0, "High Critical Ratio": 0}

# Platinum move ids -> PokeAPI names, where the later name differs.
POKEAPI_MOVE_NAMES = {"faint_attack": "feint-attack", "hi_jump_kick": "high-jump-kick", "smelling_salt": "smelling-salts",
                      "vice_grip": "vice-grip", "self_destruct": "self-destruct", "selfdestruct": "self-destruct",
                      "smokescreen": "smokescreen", "smoke_screen": "smokescreen", "softboiled": "soft-boiled"}

# --------------------------------------------------------------------------- items

# The items Renegade Platinum adds in place of unused ones (Item Changes.txt "Replaced Items").
NEW_ITEMS = OrderedDict([
    ("ice_stone", dict(name="Ice Stone", pocket="items", key_item=False, price=2100,
                       description="A peculiar stone that can make certain species of Pokémon evolve. It has an unmistakable snowflake pattern.")),
    ("red_orb", dict(name="Red Orb", pocket="key_items", key_item=True, price=0,
                     description="A shiny red orb said to have a legend tied to it. Show it at Stark Mountain's portal to meet Groudon.")),
    ("blue_orb", dict(name="Blue Orb", pocket="key_items", key_item=True, price=0,
                      description="A shiny blue orb said to have a legend tied to it. Show it at Mt. Coronet's portal to meet Kyogre.")),
    ("jade_orb", dict(name="Jade Orb", pocket="key_items", key_item=True, price=0,
                      description="A shiny green orb said to have a legend tied to it. Show it at the Pokémon League's portal to meet Rayquaza.")),
    ("prism_scale", dict(name="Prism Scale", pocket="items", key_item=False, price=500,
                         description="A mysterious scale that causes Feebas to evolve. It shines in rainbow colors.")),
    ("silver_wing", dict(name="Silver Wing", pocket="key_items", key_item=True, price=0,
                         description="A strange, silvery feather. Take it to Route 220's portal to meet Lugia.")),
    ("rainbow_wing", dict(name="Rainbow Wing", pocket="key_items", key_item=True, price=0,
                          description="A mystical feather of rainbow colors. Take it to the Lost Tower's portal to meet Ho-Oh.")),
    ("tea", dict(name="Tea", pocket="key_items", key_item=True, price=0, description="A thermos of tea from Pal Park.")),
    ("gs_ball", dict(name="GS Ball", pocket="key_items", key_item=True, price=0,
                     description="A mysterious ball from the Celestic Town shrine. It stirs Celebi in Eterna Forest.")),
    ("mysterious_invitation", dict(name="Mysterious Invitation", pocket="key_items", key_item=True, price=0,
                                   description="An invitation from the Battleground nurse. It opens the portal in Oreburgh Gate to Mewtwo.")),
])

# Free-text location names in Item Changes.txt -> (location, area or None).
PLACE_ALIASES = {
    "amity square": ("hearthome_city", None), "lost tower": ("route_209", "route_209_lost_tower_1f"), "veilstone dept. store": ("veilstone_city", None),
    "veilstone city dept. store": ("veilstone_city", None), "veilstone game corner prize": ("veilstone_city", None),
    "game corner": ("veilstone_city", None), "eterna galactic building": ("eterna_city", None),
    "eterna galactic bldg": ("eterna_city", None), "galactic eterna building": ("eterna_city", None),
    "galactic warehouse": ("veilstone_city", None), "galactic hq": ("galactic_hq", None), "veilstone galactic hq": ("galactic_hq", None),
    "pokémon mansion": ("route_212", "pokemon_mansion"), "hotel grand lake": ("route_213", None),
    "hotel grand lake (route 213)": ("route_213", None), "eterna forest outside": ("eterna_forest", "eterna_forest_outside"),
    "oreburgh gym": ("oreburgh_city", "oreburgh_city_gym"), "eterna gym": ("eterna_city", "eterna_city_gym"),
    "veilstone gym": ("veilstone_city", "veilstone_city_gym"), "pastoria gym": ("pastoria_city", "pastoria_city_gym"),
    "canalave gym": ("canalave_city", "canalave_city_gym"), "sunyshore gym": ("sunyshore_city", "sunyshore_city_gym_room_3"),
    "distortion world": ("distortion_world", None), "pal park": ("route_221", None), "fight area": ("fight_area", None),
    "pokémon league": ("pokemon_league", None), "pokémon center basement": ("jubilife_city", None),
    "survival area - battleground": ("survival_area", "battleground"), "hearthome city - foreign building": ("hearthome_city", None),
    "mt. coronet (route 211 entrance)": ("mt_coronet", "mt_coronet_1f_north_room_1"),
}
# Gym leaders' TM gifts need their badge (Item Changes.txt names the giver).
LEADER_BADGE = {"Roark": "coal", "Gardenia": "forest", "Fantina": "relic", "Maylene": "cobble", "Wake": "fen", "Byron": "mine",
                "Candice": "icicle", "Volkner": "beacon"}
# Key items whose placement Renegade Platinum moved or added, with the story gate beyond their place's.
KEY_ITEM_GATES = {"Blue Orb": ["flag:champion"], "Red Orb": ["flag:champion"], "Jade Orb": ["flag:champion"],
                  "GS Ball": [], "Silver Wing": ["flag:national_dex"], "Rainbow Wing": ["flag:national_dex"],
                  "Oak's Letter": ["flag:national_dex"], "Tea": ["flag:national_dex"], "Mysterious Invitation": ["flag:national_dex"],
                  "Member Card": ["flag:champion"], "Azure Flute": ["flag:champion"], "Super Rod": [], "Poké Radar": [],
                  "Bicycle": []}

# --------------------------------------------------------------------------- special encounters

DW = "boss:cyrus_distortion_world"
# Special Events.txt, one record per heading. (id, type, species or [options], level, location, area, extra requires, notes, extras)
SPECIALS = [
    ("gift_baby_egg", "gift_egg", ["pichu", "cleffa", "igglybuff", "togepi", "tyrogue", "smoochum", "elekid", "magby", "azurill", "wynaut",
                                   "budew", "chingling", "bonsly", "mime_jr", "happiny", "munchlax", "riolu", "mantyke"], 1,
     "jubilife_city", "trainers_school", [], "The Cowgirl in the Trainers' School gives an Egg that hatches into one of 18 baby Pokémon at random.", {}),
    ("gift_kanto_starters", "gift", ["bulbasaur", "charmander", "squirtle"], 5, "jubilife_city", None, [],
     "The Interviewer in the Pokémon Center gives Bulbasaur, Charmander and Squirtle, in that order, after a quiz and a battle.", {}),
    ("gift_sinnoh_starters", "gift", ["turtwig", "chimchar", "piplup"], 5, "sandgem_town", None, [],
     "Rowan's briefcase gives the two Sinnoh starters you did not choose.", {}),
    ("gift_eevee", "gift", "eevee", 5, "twinleaf_town", None, [], "Your mother offers Eevee once Lucas or Dawn sends you home.", {}),
    ("gift_hoenn_starters", "gift", ["treecko", "torchic", "mudkip"], 10, "oreburgh_city", None, [],
     "The Interviewer in the Pokémon Center gives Treecko, Torchic and Mudkip, in that order, after a quiz and a battle.", {}),
    ("gift_beldum", "gift", "beldum", 10, "oreburgh_city", None, [], "Steven offers a Beldum in the house near Oreburgh Mine.", {}),
    ("gift_johto_starters", "gift", ["chikorita", "cyndaquil", "totodile"], 15, "floaroma_town", None, [],
     "The Interviewer in the Pokémon Center gives Chikorita, Cyndaquil and Totodile, in that order, after a quiz and a battle.", {}),
    ("fossils", "fossil", ["omanyte", "kabuto", "aerodactyl", "lileep", "anorith", "cranidos", "shieldon"], 20, "oreburgh_city",
     "mining_museum", ["badge:coal", "boss:mars_valley_windworks"],
     "A scientist in the Underground Man's house in Eterna City gives every fossil; the Oreburgh Mining Museum revives them.",
     {"obtained_at": "eterna_city"}),
    ("gift_porygon", "gift", "porygon", 22, "eterna_city", None, ["boss:jupiter_eterna"],
     "The Poké Ball behind Jupiter in the Galactic building, after beating her.", {}),
    ("gift_lapras", "gift", "lapras", 35, "pastoria_city", None, [], "An old lady in Pastoria gives Lapras after her story.", {}),
    ("static_gengar", "static", "gengar", 20, "old_chateau", None, [], "The painting with glowing eyes; once only.", {}),
    ("static_rotom", "static", "rotom", 20, "old_chateau", "old_chateau_back_middle_west_room", [],
     "The TV in the back rooms, at any time of day; repeatable.", {}),
    ("static_spiritomb", "static", "spiritomb", 30, "route_209", None, ["item:odd_keystone"],
     "The Hallowed Tower once the Odd Keystone is placed.", {}),
    ("static_gabite", "static", "gabite", 25, "wayward_cave", "wayward_cave_b1f", [], "Up the stairs from the basement; once only.", {}),
    ("static_mew", "static", "mew", 40, "route_201", None, ["badge:cobble", "item:old_gateau"],
     "Shroomish on Route 203 (Oran Berry), Buneary on Route 209 (Sitrus Berry), Torchic in Pastoria (Old Gateau), then the Pachirisu on Route 201.",
     {"legendary": True}),
    ("static_celebi", "static", "celebi", 40, "eterna_forest", None, ["badge:fen", "item:gs_ball"],
     "Take the GS Ball from the Celestic Town shrine, then clear the eight red portals in Eterna Forest.", {"legendary": True}),
    ("static_jirachi", "static", "jirachi", 40, "solaceon_ruins", None, ["badge:cobble", "item:tm85"],
     "A wish chain: the Eterna Pokémon Center (TM85), a Fire-type in Solaceon, a Gyarados line in Pastoria, then the Solaceon Ruins sign with a Jigglypuff.",
     {"legendary": True}),
    ("static_mesprit", "static", "mesprit", 60, "lake_verity", "verity_cavern", [DW, "field_move:surf"],
     "Verity Cavern, after the Distortion World and speaking to Rowan.", {"legendary": True}),
    ("static_azelf", "static", "azelf", 60, "lake_valor", "valor_cavern", [DW, "field_move:surf"],
     "Valor Cavern, after the Distortion World and speaking to Rowan.", {"legendary": True}),
    ("static_uxie", "static", "uxie", 60, "lake_acuity", "acuity_cavern", [DW, "field_move:surf", "field_move:rock_climb"],
     "Acuity Cavern, after the Distortion World and speaking to Rowan.", {"legendary": True}),
    ("static_zapdos", "static", "zapdos", 60, "valley_windworks", None, [DW, "field_move:surf"],
     "A portal on the island behind the Windworks, after the Distortion World.", {"legendary": True}),
    ("static_raikou", "static", "raikou", 60, "route_208", None, [DW, "field_move:rock_climb"],
     "A portal on the Rock Climb ledge, after the Distortion World.", {"legendary": True}),
    ("static_entei", "static", "entei", 60, "route_211", "route_211_east", [DW, "field_move:rock_climb"],
     "A portal on the Rock Climb ledge, after the Distortion World.", {"legendary": True}),
    ("static_suicune", "static", "suicune", 60, "route_213", None, [DW, "field_move:rock_climb"],
     "A portal on the Rock Climb platform, after the Distortion World.", {"legendary": True}),
    ("static_articuno", "static", "articuno", 60, "mt_coronet", "mt_coronet_outside_north", [DW, "field_move:rock_climb"],
     "A portal near the summit, after the Distortion World.", {"legendary": True}),
    ("static_regice", "static", "regice", 60, "mt_coronet", "mt_coronet_1f_north_room_2", [DW],
     "A side cave by the Route 216 entrance, with Relicanth and Wailord in the party.", {"legendary": True}),
    ("static_registeel", "static", "registeel", 60, "iron_island", "iron_island_b3f", [DW],
     "A side cave on Iron Island, with Relicanth and Wailord in the party.", {"legendary": True}),
    ("static_giratina", "static", "giratina", 70, "distortion_world", "distortion_world_giratina_room", ["boss:jupiter_spear_pillar"],
     "Part of the story in the Distortion World.", {"legendary": True}),
    ("static_moltres", "static", "moltres", 60, "victory_road", None, [DW, "field_move:rock_climb"],
     "A portal in a side room of Victory Road, after the Distortion World.", {"legendary": True}),
    ("static_giratina_turnback", "static", "giratina", 70, "sendoff_spring", "turnback_cave_giratina_room", ["flag:champion"],
     "Only if Giratina was not caught in the Distortion World.", {"legendary": True}),
    ("static_dialga", "static", "dialga", 70, "spear_pillar", "spear_pillar_dialga", ["flag:champion", "item:adamant_orb"],
     "After the credits, with the Adamant Orb from Mt. Coronet.", {"legendary": True}),
    ("static_palkia", "static", "palkia", 70, "spear_pillar", "spear_pillar_palkia", ["flag:champion", "item:lustrous_orb"],
     "After Dialga, with the Lustrous Orb from Mt. Coronet.", {"legendary": True}),
    ("static_regigigas", "static", "regigigas", 70, "snowpoint_temple", "snowpoint_temple_b5f", ["flag:champion"],
     "With Regirock, Regice and Registeel in the party.", {"legendary": True}),
    ("static_deoxys", "static", "deoxys", 70, "veilstone_city", None, ["flag:champion"], "The meteorite pit, after the credits.", {"legendary": True}),
    ("static_lugia", "static", "lugia", 70, "route_220", None, ["flag:champion", "item:silver_wing"],
     "A portal on Route 220, with Articuno, Zapdos and Moltres in the party.", {"legendary": True}),
    ("static_ho_oh", "static", "ho_oh", 70, "route_209", "route_209_lost_tower_5f", ["flag:champion", "item:rainbow_wing"],
     "A portal at the top of the Lost Tower, with Raikou, Entei and Suicune in the party.", {"legendary": True}),
    ("static_kyogre", "static", "kyogre", 70, "mt_coronet", "mt_coronet_b1f", ["flag:champion", "item:blue_orb", "field_move:surf"],
     "A portal in Mt. Coronet's basement, after Steven's quests.", {"legendary": True}),
    ("static_rayquaza", "static", "rayquaza", 70, "pokemon_league", None, ["flag:champion", "item:jade_orb"],
     "A portal below the League's waterfall, after Steven's quests.", {"legendary": True}),
    ("static_mewtwo", "static", "mewtwo", 70, "oreburgh_gate", "oreburgh_gate_b1f", ["flag:champion", "item:mysterious_invitation", "field_move:surf"],
     "A portal at the back of Oreburgh Gate's basement, with the invitation from the Battleground.", {"legendary": True}),
    ("static_cresselia", "static", "cresselia", 68, "fullmoon_island", None, ["flag:champion"],
     "In the grove of Fullmoon Island.", {"legendary": True}),
    ("static_darkrai", "static", "darkrai", 68, "newmoon_island", "newmoon_island_forest", ["flag:champion", "item:member_card"],
     "Newmoon Island, after Cresselia and the Member Card.", {"legendary": True}),
    ("static_latias", "static", "latias", 68, "fullmoon_island", None, ["flag:champion", "item:soul_dew"],
     "Choose Red at the clearing, with the Soul Dew from Steven (Magma Stone quest).", {"legendary": True}),
    ("static_latios", "static", "latios", 68, "fullmoon_island", None, ["flag:champion", "item:soul_dew"],
     "Choose Blue at the clearing, with the Soul Dew from Steven (Magma Stone quest).", {"legendary": True}),
    ("static_heatran", "static", "heatran", 68, "stark_mountain", "stark_mountain_room_3", ["flag:national_dex", "boss:jupiter_stark_mountain"],
     "The furthest room of Stark Mountain, after the Stark Mountain events.", {"legendary": True}),
    ("static_groudon", "static", "groudon", 70, "stark_mountain", "stark_mountain_room_2", ["flag:champion", "item:red_orb"],
     "A portal in Stark Mountain's first interior room, after Steven's quests.", {"legendary": True}),
    ("static_regirock", "static", "regirock", 60, "route_228", None, [DW],
     "A cave near the top of Route 228, with Relicanth and Wailord in the party.", {"legendary": True}),
    ("static_shaymin", "static", "shaymin", 30, "flower_paradise", None, ["flag:champion", "item:oaks_letter", "boss:lucas_dawn_route_224"],
     "Flower Paradise, after Oak's Letter and the Route 224 tablet.", {"legendary": True}),
    ("static_arceus", "static", "arceus", 80, "hall_of_origin", None, ["flag:champion", "item:azure_flute"],
     "Spear Pillar's flute symbol, after the 16 Plates and a near-complete National Dex.", {"legendary": True}),
    ("gift_manaphy_egg", "gift_egg", "manaphy", 1, "route_212", "pokemon_mansion", ["flag:champion"],
     "An Egg offered after the story events at the Pokémon Mansion; Phione is bred from it.", {"legendary": True}),
]
# Platinum special encounters Renegade Platinum keeps unchanged (not in Special Events.txt).
KEEP_SPECIALS = {"starter", "static_drifloon"}
