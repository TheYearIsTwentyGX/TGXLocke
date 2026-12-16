"""Hand-written Pokémon Unbound knowledge: Borrius in story order, gates, bosses, specials.

Sources for each fact:
- the story order of places and bosses: nuzlocke.app's ``routes/unbound_exp.txt`` (domtronn/
  nuzlocke.data, pinned), with the boss sheets' own locations where they name one;
- the gym order and level caps: the trainer documentation's "LEVEL CAPS" tab (Vanilla and
  "Difficult Expert Insane" columns); the Unbound fan wiki's "Gym Leader" page agrees;
- the HMs and where they are given: the Location Guide v2.1.1.1, "TM & HM" tab;
- the rods: unboundwiki.com's key-item pages (Old Rod on Route 7, Good Rod in Epidimy Town,
  Super Rod in Seaport City);
- gifts, statics, trades and Game Corner prizes: the Location Guide's "Gift & Static Encounters"
  and "In-game trades & Game Corner" tabs;
- which unnamed maps of the Unbound dex's ``encounters.json`` belong to which place: matched by
  species against the Location Guide's columns (``UNNAMED_MAPS``).
"""

from collections import OrderedDict

# ------------------------------------------------------------------ badges and caps

# (badge id = boss id, leader name, gym town). Badge names are not in any source; the app shows
# "<Leader>'s Badge".
GYMS = [
    ("mirskle", "Mirskle", "dresco_town"),
    ("vega", "Vega", "crater_town"),
    ("alice", "Alice", "blizzard_city"),
    ("mel", "Mel", "fallshore_city"),
    ("galavan", "Galavan", "dehara_city"),
    ("big_mo", "Big Mo", "antisis_city"),
    ("tessy", "Tessy", "polder_town"),
    ("benjamin", "Benjamin", "redwood_village"),
]

# The trainer documentation's LEVEL CAPS tab: the cap while this boss is the next one to beat.
# Key: the boss whose defeat raises the cap. Values: (Vanilla, Difficult/Expert/Insane).
CAP_STEPS = [
    ("mirskle", 15, 20),
    ("vega", 22, 26),
    ("alice", 29, 32),
    ("mel", 33, 36),
    ("maxima", 37, 40),
    ("galavan", 43, 45),
    ("big_mo", 51, 52),
    ("tessy", 55, 57),
    ("benjamin", 60, 61),
    ("jax", 66, 75),  # "ELITE FOUR": the cap through the League
]

# ------------------------------------------------------------------ places

# id, name, kind, gate, [encounters.json map names (or (group, num) for unnamed maps)], postgame
PLACES = [
    ("frozen_heights", "Frozen Heights", "town", [], []),
    ("route_1", "Route 1", "route", [], ["ROUTE_1"]),
    ("bellin_town", "Bellin Town", "town", [], []),
    ("icicle_cave", "Icicle Cave", "cave", [], ["ICICLE_CAVE_1F", "ICICLE_CAVE_B1F", "ICICLE_CAVE_B2F", "ICICLE_CAVE_B3F",
                                              "ICICLE_CAVE_B3F_ALT", "ICICLE_CAVE_B4F", "ICICLE_CAVE_1F_BACK", "ICICLE_CAVE_CLEARING"]),
    ("route_2", "Route 2", "route", [], ["ROUTE_2"]),
    ("dresco_town", "Dresco Town", "town", [], ["DRESCO_TOWN"]),
    ("route_3", "Route 3", "route", ["badge:mirskle"], ["ROUTE_3"]),
    ("flower_paradise", "Flower Paradise", "route", ["badge:mirskle"], ["FLOWER_PARADISE_A", "FLOWER_PARADISE_B", "FLOWER_PARADISE_C"]),
    ("route_4", "Route 4", "route", ["badge:mirskle"], ["ROUTE_4"]),
    ("grim_woods", "Grim Woods", "forest", ["badge:mirskle"], ["GRIM_WOODS"]),
    ("cinder_volcano", "Cinder Volcano", "cave", ["badge:mirskle"],
     ["CINDER_VOLCANO_F1", "CINDER_VOLCANO_2F", "CINDER_VOLCANO_3F_1", (1, 48), (1, 49), "CINDER_VOLCANO_4F_2", (45, 5),
      "CINDER_VOLCANO_SHADOW_1F", "CINDER_VOLCANO_SHADOW_B1F", "CINDER_VOLCANO_SHADOW_B2F", "CINDER_VOLCANO_SHADOW_STORAGE_1",
      "CINDER_VOLCANO_SHADOW_STORAGE_2"]),
    ("route_5", "Route 5", "route", ["badge:mirskle"], ["ROUTE_5"]),
    ("crater_town", "Crater Town", "town", ["badge:mirskle"], []),
    ("kbt_expressway", "KBT Expressway", "cave", ["badge:mirskle"], [(46, n) for n in range(10)]),
    ("valley_cave", "Valley Cave", "cave", ["badge:vega", "boss:zeph_cinder_volcano"], ["VALLEY_CAVE_A", "VALLEY_CAVE_B", "VALLEY_CAVE_C", "VALLEY_CAVE_D"]),
    ("route_6", "Route 6", "route", ["badge:vega", "boss:zeph_cinder_volcano"], ["ROUTE_6"]),
    ("route_7", "Route 7", "route", ["badge:vega", "boss:zeph_cinder_volcano"], ["ROUTE_7"]),
    ("frost_mountain", "Frost Mountain", "cave", ["badge:vega", "boss:zeph_cinder_volcano"], ["FROST_MOUNTAIN_1F", "FROST_MOUNTAIN_2F", "FROST_MOUNTAIN_3F"]),
    ("route_8", "Route 8", "route", ["badge:vega", "boss:zeph_cinder_volcano"], ["ROUTE_8"]),
    ("blizzard_city", "Blizzard City", "city", ["badge:vega", "boss:zeph_cinder_volcano"], []),
    ("frozen_forest", "Frozen Forest", "forest", ["badge:alice"], ["FROZEN_FOREST"]),
    ("fallshore_city", "Fallshore City", "city", ["badge:alice"], ["FALLSHORE_CITY"]),
    ("route_11", "Route 11", "route", ["badge:mel"], ["ROUTE_11"]),
    ("epidimy_town", "Epidimy Town", "town", ["badge:mel"], ["EPIDIMY_TOWN"]),
    ("route_10", "Route 10", "route", ["badge:mel"], ["ROUTE_10"]),
    ("auburn_waterway", "Auburn Waterway", "route", ["badge:mel"], ["AUBURN_WATERWAY_A", "AUBURN_WATERWAY_B"]),
    ("route_9", "Route 9", "route", ["badge:mel"], ["ROUTE_9", "AUTL_WOODS_EAST", "AUTL_WOODS_WEST"]),
    ("tehl_town", "Tehl Town", "town", ["badge:mel"], ["TEHL_TOWN"]),
    ("tarmigan_town", "Tarmigan Town", "town", ["badge:mel", "boss:ivory_route_9"], ["TARMIGAN_TOWN"]),
    ("thundercap_mountain", "Thundercap Mt.", "cave", ["badge:mel", "boss:ivory_route_9"],
     ["THUNDERCAP_MT_1F", "THUNDERCAP_MT_2F", "THUNDERCAP_MT_3F_1", "THUNDERCAP_MT_3F_1_BACK", "THUNDERCAP_MT_3F_2", "THUNDERCAP_MT_3F_3",
      (53, 7), (53, 8), "THUNDERCAP_MT_4F_2", (53, 11), "THUNDERCAP_MT_EXT"]),
    ("route_12", "Route 12", "route", ["badge:mel", "boss:maxima"], ["ROUTE_12"]),
    ("dehara_city", "Dehara City", "city", ["badge:mel", "boss:maxima"], ["DEHARA_CITY"]),
    ("ruins_of_void", "Ruins of Void", "cave", ["badge:galavan"],
     ["RUINS_OF_VOID_EXT", "RUINS_OF_VOID_B3F", "RUINS_OF_VOID_B3F_ALT", (1, 110), (1, 111), (1, 112), (1, 113), (1, 115), (1, 116),
      (1, 117), "ROV_POST_GAME_AKLOVE", (32, 2)]),
    ("route_15", "Route 15", "sea", ["badge:galavan"], ["ROUTE_15"]),
    ("route_13", "Route 13", "sea", ["badge:galavan"], ["ROUTE_13_A", "ROUTE_13_B"]),
    ("route_14", "Route 14", "route", ["badge:galavan"], ["ROUTE_14_A", "ROUTE_14_B", "ROUTE_14_C", (32, 0), (32, 1)]),
    ("lost_tunnel", "Lost Tunnel", "cave", ["badge:galavan"], ["LOST_TUNNEL_B1F", (2, 59)]),
    ("great_desert", "Great Desert", "route", ["badge:galavan"], ["GREAT_DESERT_A", "GREAT_DESERT_B", "GREAT_DESERT_C"]),
    ("gurun_town", "Gurun Town", "town", ["badge:galavan"], ["GURUN_TOWN"]),
    ("vivill_woods", "Vivill Woods", "forest", ["badge:galavan"], ["VIVILL_WOODS"]),
    ("vivill_town", "Vivill Town", "town", ["badge:galavan"], ["VIVILL_TOWN", "VIVILL_WAREHOUSE_RESEARCH_ROOM"]),
    ("route_16", "Route 16", "route", ["badge:galavan", "boss:aklove_vivill"], ["ROUTE_16", (32, 5)]),
    ("antisis_city", "Antisis City", "city", ["badge:galavan", "boss:aklove_vivill"], ["ANTISIS_CITY"]),
    ("antisis_sewers", "Antisis Sewers", "cave", ["badge:galavan", "boss:aklove_vivill"], ["ANTISIS_SEWERS_NORTH", "ANTISIS_SEWERS_SOUTH", "ANTISIS_SEWERS_ROOM"]),
    ("icy_hole", "Icy Hole", "cave", ["badge:big_mo"], ["ICY_HOLE_1F", "ICY_HOLE_B1F"]),
    ("seaport_city", "Seaport City", "city", ["badge:big_mo"], ["SEAPORT_CITY"]),
    ("route_17", "Route 17", "sea", ["badge:big_mo"], ["ROUTE_17", "UNDERWATER_ROUTE_17"]),
    ("polder_town", "Polder Town", "town", ["badge:big_mo"], ["POLDER_TOWN"]),
    ("cootes_bog", "Cootes Bog", "route", ["badge:tessy"], ["COOTES_BOG"]),
    ("magnolia_town", "Magnolia Town", "town", ["badge:tessy"], []),
    ("crystal_peak", "Crystal Peak", "cave", ["badge:tessy"],
     ["CRYSTAL_PEAK_BOG_ENTRANCE", "CRYSTAL_PEAK_B1F_LEFT", "CRYSTAL_PEAK_1F_MAIN_ROOM", "CRYSTAL_PEAK_1F_LEFT_ROOM", (56, 4), (56, 5),
      "CRYSTAL_PEAK_CUBE_ENTRANCE", "CRYSTAL_PEAK_CLIFFSIDE", (56, 8), "CRYSTAL_PEAK_3F", (56, 10), "CRYSTAL_PEAK_5F"]),
    ("magnolia_fields", "Magnolia Fields", "route", ["badge:tessy", "boss:aklove_crystal_peak"], ["MAGNOLIA_FIELDS"]),
    ("redwood_village", "Redwood Village", "town", ["badge:tessy", "boss:aklove_crystal_peak"], ["REDWOOD_VILLAGE"]),
    ("route_18", "Route 18", "route", ["badge:benjamin"], ["ROUTE_18_A", "ROUTE_18_B"]),
    ("victory_road", "Victory Road", "cave", ["badge:benjamin"],
     ["VICTORY_ROAD_CAVE_A", "VICTORY_ROAD_CAVE_B", "VICTORY_ROAD_VOLCANO", "VICTORY_ROAD_CAVE_C", "VICTORY_ROAD_GRASSY",
      "VICTORY_ROAD_CAVE_D", "VICTORY_ROAD_MOUNTAINSIDE", "VICTORY_ROAD_ICE_CAVE_A", "VICTORY_ROAD_ICE_CAVE_B"]),
    ("pokemon_league", "Pokémon League", "building", ["badge:benjamin"], []),
    # post-game
    ("tomb_of_borrius", "Tomb of Borrius", "cave", ["flag:champion"], ["TOMB_OF_BORRIUS_1F", (1, 84), "TOMB_OF_BORRIUS_B3F", (1, 86), (1, 87),
                                                                       (1, 88), (1, 89), "TOMB_OF_BORRIUS_1F_BACK"]),
    ("rift_cave", "Rift Cave", "cave", ["flag:champion"], [(1, 33), (1, 34), "RIFT_CAVE_B1F", (1, 36)]),
    ("redwood_forest", "Redwood Forest", "forest", ["flag:champion"], ["REDWOOD_FOREST"]),
    ("cliff_cave", "Cliff Cave", "cave", ["flag:champion"], ["CLIFF_CAVE_1F", "CLIFF_CAVE_2F", "CLIFF_CAVE_3F"]),
    ("cube_corp", "Cube Corp.", "building", ["flag:champion"], ["CUBE_CORP"]),
    ("distortion_world", "Distortion World", "cave", ["flag:champion"], ["DISTORTION_WORLD_1", "DISTORTION_WORLD_2", "DISTORTION_WORLD_3"]),
]

# Maps of encounters.json the Unbound dex leaves unnamed, and which stay out (no place matches them).
UNNAMED_LEFT_OUT = {
    (2, 26): "water and fishing table that matches Seaport City, Route 16 and Route 17 equally",
    (2, 27): "water and fishing table that matches Routes 2, 4 and 5 equally",
    (46, 10): "grass table (Cubone, Larvitar, Skarmory, …) the Location Guide lists nowhere",
}

# Areas whose own gate is later than their place's (an area id is the lowercased map name).
AREA_GATES = {
    "cinder_volcano_shadow_1f": ["badge:vega"],
    "cinder_volcano_shadow_b1f": ["badge:vega"],
    "cinder_volcano_shadow_b2f": ["badge:vega"],
    "cinder_volcano_shadow_storage_1": ["badge:vega"],
    "cinder_volcano_shadow_storage_2": ["badge:vega"],
    "rov_post_game_aklove": ["flag:champion"],
    "underwater_route_17": ["field_move:dive"],
    "route_14_32_0": ["field_move:dive"], "route_14_32_1": ["field_move:dive"], "ruins_of_void_32_2": ["field_move:dive"],
    "route_16_32_5": ["field_move:dive"],
    "victory_road_mountainside": ["field_move:rock_climb"],
}
AREA_NAMES = {
    "route_9": "Route 9", "autl_woods_east": "Autl Woods (east)", "autl_woods_west": "Autl Woods (west)",
    "vivill_warehouse_research_room": "Vivill Warehouse", "rov_post_game_aklove": "Ruins of Void (post-game)",
    "underwater_route_17": "Route 17 (underwater)", "cinder_volcano_f1": "Cinder Volcano 1F",
    # the unnamed underwater maps, placed by the Location Guide's "Underwater" lists (Relicanth only in the Ruins of Void's)
    "route_14_32_0": "Route 14 (underwater 1)", "route_14_32_1": "Route 14 (underwater 2)",
    "ruins_of_void_32_2": "Ruins of Void (underwater)", "route_16_32_5": "Route 16 (underwater)",
}

# ------------------------------------------------------------------ field moves and key items

# field move -> (HM item, the place its giver is, gate of that gift, hint): the Location Guide's "TM & HM" tab.
HMS = OrderedDict([
    ("cut", ("hm01", "kbt_expressway", ["boss:zeph_cinder_volcano"], "Storyline: after the first battle with Zeph in Cinder Volcano")),
    ("fly", ("hm02", "fallshore_city", ["badge:mel"], "Storyline: after beating the fourth gym")),
    ("surf", ("hm03", "route_12", ["badge:mel", "boss:maxima"], "Storyline: after obtaining the Key Stone")),
    ("strength", ("hm04", "epidimy_town", ["badge:mel"], "Epidimy Town")),
    ("dive", ("hm05", "seaport_city", ["badge:big_mo"], "Seaport City")),
    ("rock_smash", ("hm06", "blizzard_city", ["badge:vega"], "Blizzard City")),
    ("waterfall", ("hm07", "polder_town", ["badge:tessy"], "Reward for defeating the Gym Leader")),
    ("rock_climb", ("hm08", "route_16", ["badge:galavan"], "Route 16")),
])
RODS = [
    ("old_rod", "route_7", "From a fisherman in the house south-east of the Frost Mountain entrance"),
    ("good_rod", "epidimy_town", "From the fisherman in the house south-west of the Pokémon Center"),
    ("super_rod", "seaport_city", "From the fisherman outside the boathouse, east of the Pokémon Center"),
]

# ------------------------------------------------------------------ bosses

# The boss sheets' sections, in story order. Each: id, name, kind, place, sheet tab, a piece of the
# section's title (the rival's: its location) found in exactly one section of the tab, nuzlocke.app
# id (Difficult; Expert adds _exp), extra fields.
RIVAL_STARTER = {"gible": "gible", "beldum": "beldum", "larvitar": "larvitar"}  # "PLAYER CHOSE X"
BOSSES = [
    dict(id="rival_frozen_heights", name="Axelrod", kind="rival", place="frozen_heights", tab="Rival", section="Frozen Heights", nzsav="r1"),
    dict(id="rival_icicle_cave", name="Axelrod", kind="rival", place="icicle_cave", tab="Rival", section="Icicle Cave 2F", nzsav="r2"),
    dict(id="mirskle", name="Mirskle", kind="gym_leader", place="dresco_town", tab="Gym Leaders", section="1. Mirskle", nzsav="1", badge="mirskle"),
    dict(id="marlon_cinder_volcano", name="Marlon and a Shadow Grunt", kind="evil_team", place="cinder_volcano", tab="Team Shadow Bosses",
         section="(Cinder Volcano 1F", nzsav="sh1",
         notes="A tag battle beside Jax."),
    dict(id="vega", name="Vega", kind="gym_leader", place="crater_town", tab="Gym Leaders", section="2. Vega", nzsav="2", badge="vega"),
    dict(id="ivory_cinder_volcano", name="Ivory", kind="evil_team", place="cinder_volcano", tab="Team Shadow Bosses",
         section="(Post-Crater Gym", nzsav="sh2"),
    dict(id="zeph_cinder_volcano", name="Zeph", kind="evil_team", place="cinder_volcano", tab="Team Shadow Bosses",
         section="immidiately after Ivory", nzsav="sh3", notes="Right after Ivory."),
    dict(id="rival_frost_mountain", name="Axelrod", kind="rival", place="frost_mountain", tab="Rival", section="Frost Mountain", nzsav="r3"),
    dict(id="alice", name="Alice", kind="gym_leader", place="blizzard_city", tab="Gym Leaders", section="3. Alice", nzsav="3", badge="alice"),
    dict(id="mel", name="Mel", kind="gym_leader", place="fallshore_city", tab="Gym Leaders", section="4. Mel", nzsav="4", badge="mel"),
    dict(id="ivory_route_9", name="Ivory and a Shadow Grunt", kind="evil_team", place="route_9", tab="Team Shadow Bosses",
         section="(Route 9 Barrier", nzsav="sh4", notes="A tag battle beside Jax."),
    dict(id="maxima", name="Maxima", kind="gym_leader", place="tarmigan_town", tab="Gym Leaders", section="Successor Maxima", nzsav="mb1",
         notes="Successor Maxima, in Tarmigan Mansion: not a gym, but the level cap rises after her."),
    dict(id="marlon_thundercap", name="Marlon", kind="evil_team", place="thundercap_mountain", tab="Team Shadow Bosses",
         section="(Zapdos Capture", nzsav="sh5"),
    dict(id="rival_route_12", name="Axelrod", kind="rival", place="route_12", tab="Rival", section="Route 12", nzsav="r4"),
    dict(id="galavan", name="Galavan", kind="gym_leader", place="dehara_city", tab="Gym Leaders", section="5. Galavan", nzsav="5", badge="galavan"),
    dict(id="vega_cinder_volcano", name="Vega", kind="evil_team", place="cinder_volcano", tab="Team Light Of Ruin Bosses",
         section="after Cube Space", nzsav="lr1", notes="Team Light of Ruin; a tag battle beside Marlon."),
    dict(id="zeph_shadow_base", name="Zeph", kind="evil_team", place="cinder_volcano", tab="Team Shadow Bosses",
         section="(Shadow Base infiltration", nzsav="sh6", notes="In the Shadow Base."),
    dict(id="aklove_vivill", name="Aklove", kind="evil_team", place="vivill_town", tab="Team Light Of Ruin Bosses",
         section="(Vivill Hideout", nzsav="lr2", notes="Team Light of Ruin's hideout under Vivill Town."),
    dict(id="big_mo", name="Big Mo", kind="gym_leader", place="antisis_city", tab="Gym Leaders", section="6. Big Mo", nzsav="6", badge="big_mo"),
    dict(id="tessy", name="Tessy", kind="gym_leader", place="polder_town", tab="Gym Leaders", section="7. Tessy", nzsav="7", badge="tessy"),
    dict(id="rival_cootes_bog", name="Axelrod", kind="rival", place="cootes_bog", tab="Rival", section="Cootes Bog", nzsav="r5"),
    dict(id="ivory_crystal_peak", name="Ivory", kind="evil_team", place="crystal_peak", tab="Team Light Of Ruin Bosses",
         section="Admin Ivory 3 (Crystal Peak", nzsav="lr3", notes="Fought beside the rival's Pokémon."),
    dict(id="aklove_crystal_peak", name="Aklove", kind="evil_team", place="crystal_peak", tab="Team Light Of Ruin Bosses",
         section="Leader Aklove (Crystal Peak", nzsav="lr4", notes="A tag battle beside the rival."),
    dict(id="marlon_crystal_peak", name="Marlon", kind="evil_team", place="crystal_peak", tab="Team Shadow Bosses",
         section="after Aklove's defeat", nzsav="sh7", notes="A tag battle beside the rival.", optional=True),
    dict(id="benjamin", name="Benjamin", kind="gym_leader", place="redwood_village", tab="Gym Leaders", section="8. Benjamin", nzsav="8", badge="benjamin"),
    dict(id="moleman", name="Moleman", kind="elite_four", place="pokemon_league", tab="Pokemon League", section="Elite Four Moleman", nzsav="e1"),
    dict(id="elias", name="Elias", kind="elite_four", place="pokemon_league", tab="Pokemon League", section="Elite Four Elias", nzsav="e2"),
    dict(id="arabella", name="Arabella", kind="elite_four", place="pokemon_league", tab="Pokemon League", section="Elite Four Arabella", nzsav="e3"),
    dict(id="penny", name="Penny", kind="elite_four", place="pokemon_league", tab="Pokemon League", section="Elite Four Penny", nzsav="e4"),
    dict(id="jax", name="Jax", kind="champion", place="pokemon_league", tab="Pokemon League", section="Pokemon Trainer Jax", nzsav="c"),
    dict(id="aklove_ruins_of_void", name="Aklove", kind="evil_team", place="ruins_of_void", tab="Team Light Of Ruin Bosses",
         section="Leader Aklove (Ruins of Void", nzsav="lr5", postgame=True, optional=True,
         notes="Post-game mission to rescue the kidnapped mother; a tag battle beside Jax."),
]
# Bosses fought where the timeline must already have passed a later place.
BOSS_AFTER = {"vega_cinder_volcano": "dehara_city", "zeph_shadow_base": "dehara_city", "aklove_ruins_of_void": "distortion_world"}

# The sheets name some Pokémon differently from the species' names.
SHEET_SPECIES = {
    "Meowstic M": "meowstic", "Meowstic F": "meowstic_female", "Rotom Fan": "rotom_fan", "Rotom Mow": "rotom_mow",
    "Rotom Heat": "rotom_heat", "Rotom Wash": "rotom_wash", "Rotom Frost": "rotom_frost", "Landorus Therian": "landorus_therian",
    "Thundurus Therian": "thundurus_therian", "Tornadus Therian": "tornadus_therian", "Hoopa Unbound": "hoopa_unbound",
    "Lycanroc Midnight": "lycanroc_midnight", "Lycanroc Dusk": "lycanroc_dusk", "Midnight Lycanroc": "lycanroc_midnight",
    "Dusk Lycanroc": "lycanroc_dusk", "Wormadam Trash": "wormadam_trash_cloak", "Wormadam Sandy": "wormadam_sandy_cloak",
    "Oricorio Pom-Pom": "oricorio_pom_pom", "Oricorio Pa'u": "oricorio_pau", "Oricorio Sensu": "oricorio_sensu",
    "Necrozma Dusk Mane": "necrozma_dusk_mane", "Necrozma Dawn Wings": "necrozma_dawn_wings", "Toxtricity Low Key": "toxtricity_low_key",
    "Urshifu Rapid Strike": "urshifu_rapid_strike", "Zygarde 10%": "zygarde_10", "Indeedee F": "indeedee_female",
    "Indeedee M": "indeedee", "Basculin Blue": "basculin_blue_striped", "Pumpkaboo Super": "pumpkaboo", "Gourgeist Super": "gourgeist",
    "Darmanitan Galarian": "darmanitan_galar", "Mr. Rime": "mr_rime", "Mime Jr.": "mime_jr", "Mr. Mime": "mr_mime",
    "Type: Null": "type_null", "Porygon-Z": "porygon_z", "Kommo-o": "kommo_o", "Hakamo-o": "hakamo_o", "Jangmo-o": "jangmo_o",
    "Farfetch'd": "farfetchd", "Sirfetch'd": "sirfetchd", "Flabébé": "flabebe", "Nidoran♀": "nidoran_f", "Nidoran♂": "nidoran_m",
    "Tapu Fini": "tapu_fini", "Tapu Lele": "tapu_lele", "Tapu Koko": "tapu_koko", "Tapu Bulu": "tapu_bulu",
    "Ho-Oh": "ho_oh", "Galarian Mr. Mime": "mr_mime_galar", "Eternal Floette": "floette_eternal", "Calyrex Shadow": "calyrex_shadow",
    "Calyrex Ice": "calyrex_ice", "Giratina Origin": "giratina_origin", "Shaymin Sky": "shaymin_sky", "Kyurem Black": "kyurem_black",
    "Kyurem White": "kyurem_white", "Deoxys Speed": "deoxys_speed", "Deoxys Attack": "deoxys_attack", "Deoxys Defense": "deoxys_defense",
    "Aegislash": "aegislash", "Polteageist": "polteageist", "Sinistea": "sinistea",
}
REGIONAL = {"Alolan": "alola", "Galarian": "galar", "Hisuian": "hisui"}

# ------------------------------------------------------------------ specials

STARTERS = ["larvitar", "gible", "beldum"]
STARTER_LEVEL = 5

# id, type, name, place, species or options, level, gate (in addition to the place's), extra
SPECIALS = [
    dict(id="starter", type="starter", name="Starter", place="frozen_heights", options=STARTERS, level=5, choice_group="starter",
         notes="Professor Log's lab."),
    dict(id="litleo_route_2", type="gift", name="Litleo", place="route_2", species="litleo", level=None,
         notes="For beating every trainer on the Challenge Road."),
    dict(id="binacle_route_2", type="static", name="Binacle", place="route_2", species="binacle", level=None, notes="Daily."),
    dict(id="sandygast_route_3", type="static", name="Sandygast", place="route_3", species="sandygast", level=None,
         notes="On the beach, Mondays and Tuesdays."),
    dict(id="unova_starter", type="gift", name="Unova starter", place="route_5", options=["snivy", "tepig", "oshawott"], level=None,
         choice_group="unova_starter", notes="Its level follows your badge count."),
    dict(id="clefairy_crater_town", type="static", name="Clefairy", place="crater_town", species="clefairy", level=None,
         notes="Daily, behind a bookshelf in the Pokémon Center."),
    dict(id="carbink_kbt_expressway", type="static", name="Carbink", place="kbt_expressway", species="carbink", level=None,
         extra=["flag:champion"], notes="Behind the collapsed doors; needs the ADM."),
    dict(id="crabominable_frozen_forest", type="static", name="Crabominable", place="frozen_forest", species="crabominable", level=None,
         notes="Thursdays, and once in the Nine Tails of Snow mission."),
    dict(id="vulpix_alola_egg", type="egg", name="Alolan Vulpix egg", place="blizzard_city", species="vulpix_alola", level=1,
         notes="Reward for the Nine Tails of Snow mission."),
    dict(id="togepi_egg", type="egg", name="Togepi egg", place="fallshore_city", species="togepi", level=1),
    dict(id="lombre_fallshore", type="static", name="Lombre", place="fallshore_city", species="lombre", level=None,
         notes="Daily, in the gym."),
    dict(id="elekid_egg", type="egg", name="Elekid egg", place="epidimy_town", species="elekid", level=1,
         notes="Reward for The Rogue Electivire mission."),
    dict(id="sinnoh_starter", type="gift", name="Sinnoh starter", place="dehara_city", options=["turtwig", "chimchar", "piplup"], level=None,
         choice_group="sinnoh_starter", notes="Its level follows your badge count."),
    dict(id="sandygast_dehara", type="static", name="Sandygast", place="dehara_city", species="sandygast", level=None,
         notes="On the beach, Sundays and Wednesdays."),
    dict(id="voltorb_dehara", type="static", name="Voltorb or Electrode", place="dehara_city", options=["voltorb", "electrode"], level=None,
         choice_group="dehara_gym_trap", notes="Daily, in the gym."),
    dict(id="maractus_great_desert", type="static", name="Maractus", place="great_desert", species="maractus", level=None, notes="Daily."),
    dict(id="rufflet_great_desert", type="static", name="Rufflet or Vullaby", place="great_desert", options=["rufflet", "vullaby"], level=None,
         choice_group="great_desert_bird", notes="Mondays and Thursdays."),
    dict(id="paras_vivill", type="static", name="Paras", place="vivill_woods", species="paras", level=None, notes="Daily."),
    dict(id="foongus_vivill", type="static", name="Foongus or Morelull", place="vivill_woods", options=["foongus", "morelull"], level=None,
         choice_group="vivill_mushroom", notes="Daily."),
    dict(id="kecleon_route_16", type="static", name="Kecleon", place="route_16", species="kecleon", level=None, extra=["item:devon_scope"],
         notes="Daily; needs the Devon Scope."),
    dict(id="trubbish_antisis", type="static", name="Trubbish or Garbodor", place="antisis_city", options=["trubbish", "garbodor"], level=None,
         choice_group="antisis_trash"),
    dict(id="grimer_alola_egg", type="egg", name="Alolan Grimer egg", place="antisis_city", species="grimer_alola", level=1,
         notes="Reward for the Supply and Demand mission."),
    dict(id="shellder_route_17", type="static", name="Shellder", place="route_17", species="shellder", level=None, notes="Daily."),
    dict(id="sharpedo_route_17", type="static", name="Sharpedo", place="route_17", species="sharpedo", level=None, extra=["field_move:dive"],
         notes="Underwater, in the Shark Bait mission."),
    dict(id="alola_starter", type="gift", name="Alola starter", place="seaport_city", options=["rowlet", "litten", "popplio"], level=None,
         choice_group="alola_starter", notes="Its level follows your badge count."),
    dict(id="pichu_seaport", type="gift", name="Spiky-eared Pichu", place="seaport_city", species="pichu", level=None,
         notes="At the Breeder's School; needs a Pichu."),
    dict(id="ditto_seaport", type="gift", name="Ditto", place="seaport_city", species="ditto", level=None,
         notes="Reward for the Armoured Magma mission."),
    dict(id="mimikyu_seaport", type="static", name="Mimikyu", place="seaport_city", species="mimikyu", level=None,
         notes="Daily, in the warehouse, after the Home for a Hobo mission."),
    dict(id="feebas_polder", type="gift", name="Feebas", place="polder_town", species="feebas", level=None,
         notes="Reward for the Fisher Master mission."),
    dict(id="rotom_polder", type="gift", name="Rotom", place="polder_town", species="rotom", level=None,
         notes="Reward for the Too Much TV mission."),
    dict(id="feraligatr_cootes_bog", type="static", name="Feraligatr", place="cootes_bog", species="feraligatr", level=None,
         notes="In the Protector of the Swamp mission."),
    dict(id="magnolia_cafe_egg", type="egg", name="Magnolia Café egg", place="magnolia_town",
         options=["bulbasaur", "charmander", "squirtle", "chespin", "fennekin"], level=1, choice_group="magnolia_cafe_egg",
         cost={"money": 50000},
         notes="One egg a day, bought for ₽50,000-100,000; Kanto or Kalos starters (Froakie after the League)."),
    dict(id="snorlax_redwood", type="static", name="Snorlax", place="redwood_forest", species="snorlax", level=None),
    dict(id="zoroark_redwood", type="static", name="Zoroark", place="redwood_forest", species="zoroark", level=None,
         notes="Daily, after chasing the illusions."),
    dict(id="borrius_starter_post_game", type="gift", name="Borrius starter", place="frozen_heights", options=STARTERS, level=None,
         extra=["flag:champion"], choice_group="borrius_starter_post_game", notes="In the rival's house, after the League."),
]
TRADES = [
    ("dresco_town", "sandshrew_alola", "ducklett"),
    ("blizzard_city", "onix", "electrode"),
    ("epidimy_town", "lickitung", "hitmontop"),
    ("tarmigan_town", "manectric", "pachirisu"),
    ("vivill_town", "shiinotic", "amoonguss"),
    ("redwood_village", "zweilous", "lampent"),
]
GAME_CORNER = [("emolga", 500), ("hawlucha", 1000), ("eevee", 1500), ("klefki", 3000), ("axew", 5000), ("porygon", 9999)]
GAME_CORNER_PLACE = "dehara_city"

# The Location Guide's legendary tab: its place names, and its group names.
LEGEND_PLACES = {
    "Frozen Height": "frozen_heights", "Thundercap Mt.": "thundercap_mountain", "Cinder Volcano": "cinder_volcano",
    "Ruins of Void": "ruins_of_void", "Route 18": "route_18", "Tomb of Borrius": "tomb_of_borrius", "Great Desert": "great_desert",
    "Frozen Forest": "frozen_forest", "Vivill Warehouse": "vivill_town", "Crystal Peak": "crystal_peak", "Tarmigan Town": "tarmigan_town",
    "Mission HQ": "fallshore_city", "Mision HQ": "fallshore_city", "Shadow Base": "cinder_volcano", "Route 12": "route_12",
    "Icy Hole": "icy_hole", "Distortion World": "distortion_world", "RoV (Underwater)": "ruins_of_void", "Victory Road": "victory_road",
    "Magnolia Fields": "magnolia_fields", "Flower Paradise": "flower_paradise", "Route 17": "route_17", "Dresco Town": "dresco_town",
    "Route 11": "route_11", "KBT Expressway": "kbt_expressway", "Crater Town": "crater_town", "Route 14": "route_14",
    "Vivill Woods": "vivill_woods", "Polder Town": "polder_town", "Redwood Village": "redwood_village", "Route 13": "route_13",
    "Rift Cave": "rift_cave", "Redwood Forest": "redwood_forest", "Route 2": "route_2", "Frost Mountain": "frost_mountain",
    "Route 9": "route_9", "Route 4": "route_4", "Antisis Sewers": "antisis_sewers", "Route 7": "route_7", "Dehara City": "dehara_city",
    "Pkm League": "pokemon_league", "Cave of Being": "rift_cave",
}
LEGEND_GROUPS = {
    "Swords of Justice": ["cobalion", "terrakion", "virizion"], "Tornadus, Thundurus": ["tornadus", "thundurus"],
    "Lugia + Ho-Oh": ["lugia", "ho_oh"], "Solgaleo/Lunala": ["solgaleo", "lunala"], "Type: Null": ["type_null"],
    "Eternal Floette": ["floette_eternal"], "Tapu Koko": ["tapu_koko"], "Tapu Lele": ["tapu_lele"], "Tapu Bulu": ["tapu_bulu"],
    "Tapu Fini": ["tapu_fini"], "Ho-Oh": ["ho_oh"],
}
# Roamers in the tab ("Roaming" in place of a location)
ROAM_PLACES = ["route_6", "route_7", "route_8", "route_9", "route_10", "route_11", "route_12", "route_16", "route_18"]

# The engine's map sections (swarms, raid dens, map evolutions) -> places. Raid dens "underwater" are
# the Route 17 seabed's, the only Dive spot with wild Pokémon in the story.
MAPSEC_PLACE = {p[0].upper(): p[0] for p in PLACES}
MAPSEC_PLACE.update({"UNDERWATER": "route_17"})

# The Location Guide's TM tab names some places its own way. Battle Tower TMs (bought with BP) and the
# legendaries on the islands and in the Dream Lab, which are not among the places here, are left out.
TM_PLACES = {"Dehara Dept.": "dehara_city", "Thundercap Mountain": "thundercap_mountain", "Autl Woods": "route_9"}
TM_LEFT_OUT = ("Battle Tower",)
LEGEND_LEFT_OUT = ("Newmoon Island", "Fullmoon Island", "Dream Lab", "Battleground", "")
