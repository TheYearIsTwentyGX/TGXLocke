"""Hand-curated Brilliant Diamond and Shining Pearl facts no source states as data.

BDSP remakes Diamond and Pearl on the same maps, so places, areas, gates, the story order and the bosses
are Diamond and Pearl's (``dp_curated``) wherever they are the same, and only what differs is listed here:

- **Zones.** The games' encounter tables are keyed by zone (``D05R0101``, Mt. Coronet 1F); ``AREA_ZONES``
  names the zones each Diamond and Pearl area is. The build checks every zone of one area has the same
  table and that no zone with a table is left out, and compares each table with Diamond and Pearl's.
- **No HMs.** Field moves are TMs 93-100 (Cut, Fly, Surf, Strength, Defog, Rock Smash, Waterfall, Rock
  Climb), used through the Pokétch's Hidden Moves app with the same badges as before.
- **New places.** The Grand Underground (the Explorer Kit, from Eterna City) with its Hideaways, and Ramanas
  Park (postgame, the old Pal Park). The Hideaways' Pokémon are an opt-in rule (``hideaway`` tables).
- **No dual-slot tables** (no GBA slot). Swarms, the Poké Radar, the Great Marsh's and the Trophy Garden's
  daily Pokémon and the honey trees work as in Diamond and Pearl.
"""

from . import dp_curated as DP

B, FM, BOSS = DP.B, DP.FM, DP.BOSS

PLAYERS = DP.PLAYERS
STARTERS = DP.STARTERS
STARTER_OF_TYPE = DP.STARTER_OF_TYPE
BADGES = DP.BADGES
BADGE_LEADERS = DP.BADGE_LEADERS

# Field moves: the badge each needs, as in Diamond and Pearl, and the TM that replaced its HM (PKHeX's machine table).
FIELD_MOVES = DP.FIELD_MOVES
FIELD_MOVE_BADGE = DP.FIELD_MOVE_BADGE
TM_FOR = {"cut": "tm93", "fly": "tm94", "surf": "tm95", "strength": "tm96", "defog": "tm97", "rock_smash": "tm98",
          "waterfall": "tm99", "rock_climb": "tm100"}

STORY_FLAGS = [
    {"id": "champion", "name": "Entered the Hall of Fame",
     "description": "Beat the Elite Four and Cynthia. Opens the post-game: the Battle Zone's routes, Sendoff Spring and Turnback Cave, "
                    "Stark Mountain and Ramanas Park once the Pokédex is upgraded."},
    {"id": "national_dex", "name": "National Pokédex",
     "description": "Professor Oak upgrades the Pokédex after the Hall of Fame once all 150 Sinnoh Pokédex species are seen. "
                    "It turns on swarms, the Poké Radar's wider tables, the Grand Underground's last Pokémon and Ramanas Park.",
     "implies": ["flag:champion"]},
    {"id": "event", "name": "Event item", "unobtainable": True,
     "description": "A Mystery Gift key item (Azure Flute, Member Card, Oak's Letter, Secret Key) that normal play cannot obtain."},
]

METHOD_REQUIRES = {
    "land": [],
    "surf": ["field_move:surf"],
    "old_rod": ["item:old_rod"],
    "good_rod": ["item:good_rod"],
    "super_rod": ["item:super_rod"],
    "honey_tree": [],
    "hideaway": ["item:explorer_kit"],
}

# ---------------------------------------------------------------- places

GRAND_UNDERGROUND = "grand_underground"
RAMANAS_PARK = "ramanas_park"


def _places():
    out = []
    for pid, req, extra in DP.PLACES:
        out.append((pid, list(req), dict(extra)))
        if pid == "eterna_city":
            out.append((GRAND_UNDERGROUND, [B("coal"), BOSS("mars_valley_windworks"), "item:explorer_kit"], {"new": True}))
        if pid == "fullmoon_island":  # the sailor in Canalave City sails there once the Pokédex is upgraded: no event item
            out[-1] = (pid, ["flag:national_dex"], {"postgame": True})
        if pid == "resort_area":
            out.append((RAMANAS_PARK, ["flag:national_dex"], {"new": True, "postgame": True}))
    return out


PLACES = _places()

# The places this build adds (Diamond and Pearl have no such place): name, kind, areas [(id, name)].
NEW_PLACES = {
    GRAND_UNDERGROUND: {"name": "Grand Underground", "kind": "cave"},
    RAMANAS_PARK: {"name": "Ramanas Park", "kind": "building", "areas": [("ramanas_park_pure_space", "Pure Space"),
                                                                         ("ramanas_park_strange_space", "Strange Space")]},
}

# Diamond and Pearl area -> the zones (PKHeX location ids, ``ZoneID.cs``) whose tables it is. Zones of one area
# have identical tables (the build checks); the -1 zones are Turnback Cave's unnumbered rooms, the same table again.
AREA_ZONES = {
    "canalave_city": [24], "eterna_city": [54], "pastoria_city": [110], "sunyshore_city": [142], "pokemon_league": [167],
    "oreburgh_mine_1f": [195], "oreburgh_mine_b1f": [196], "valley_windworks_outside": [197], "eterna_forest": [200],
    "fuego_ironworks_outside": [201],
    "mt_coronet_1f_route_207": [203], "mt_coronet_2f": [204], "mt_coronet_3f": [205], "mt_coronet_exterior_snowfall": [206],
    "mt_coronet_exterior_blizzard": [207], "mt_coronet_4f": [208], "mt_coronet_4f_small_room": [209], "mt_coronet_5f": [210],
    "mt_coronet_6f": [211], "mt_coronet_1f_from_exterior": [212], "mt_coronet_1f_route_216": [213], "mt_coronet_1f_route_211": [214],
    "mt_coronet_b1f": [215],
    "great_marsh_1": [219], "great_marsh_2": [220], "great_marsh_3": [221], "great_marsh_4": [222], "great_marsh_5": [223],
    "great_marsh_6": [224],
    "solaceon_ruins_2f": [225], "solaceon_ruins_1f": [227], "solaceon_ruins_b1f_a": [228], "solaceon_ruins_b1f_b": [229],
    "solaceon_ruins_b1f_c": [230], "solaceon_ruins_b2f_a": [231], "solaceon_ruins_b2f_b": [232], "solaceon_ruins_b2f_c": [233],
    "solaceon_ruins_b3f_a": [234], "solaceon_ruins_b3f_b": [235], "solaceon_ruins_b3f_c": [236], "solaceon_ruins_b3f_d": [237],
    "solaceon_ruins_b3f_e": [238], "solaceon_ruins_b4f_a": [239], "solaceon_ruins_b4f_b": [240], "solaceon_ruins_b4f_c": [241],
    "solaceon_ruins_b4f_d": [242], "solaceon_ruins_b5f": [243],
    "victory_road_1f": [244], "victory_road_2f": [245], "victory_road_b1f": [246], "victory_road_inside_b1f": [247],
    "victory_road_inside": [248], "victory_road_inside_exit": [249],
    "ravaged_path": [252], "oreburgh_gate_1f": [255], "oreburgh_gate_b1f": [256],
    "stark_mountain": [259], "stark_mountain_entrance": [260], "stark_mountain_inside": [261],
    "sendoff_spring": [263],
    "sendoff_spring_pillar_1": [264], "sendoff_spring_pillar_2": [265], "sendoff_spring_pillar_3": [266],
    "sendoff_spring_before_pillar_1": [267, 268, 269, 270, 271, 272],
    "sendoff_spring_between_pillars_1_and_2": [273, 274, 275], "sendoff_spring_after_pillar_3": [276, 277, 278, -1],
    "sendoff_spring_between_pillars_2_and_3": [279, 280, 281, 282, 283, 284],
    "snowpoint_temple_1f": [286], "snowpoint_temple_b1f": [287], "snowpoint_temple_b2f": [288], "snowpoint_temple_b3f": [289],
    "snowpoint_temple_b4f": [290], "snowpoint_temple_b5f": [291],
    "wayward_cave_1f": [292], "wayward_cave_b1f": [293],
    "maniac_tunnel_0_9_different_unown_caught": [294], "maniac_tunnel_10_25_different_unown_caught": [295],
    "maniac_tunnel_26_plus_different_unown_caught": [296],
    "trophy_garden": [297],
    "iron_island": [298], "iron_island_1f": [299], "iron_island_b1f_left_room": [300], "iron_island_b1f_right_room": [301],
    "iron_island_b2f_right_room": [302], "iron_island_b2f_left_room": [303], "iron_island_b3f": [304],
    "old_chateau_entrance": [306], "old_chateau_dining_room": [307], "old_chateau_2f": [308], "old_chateau_2f_private_room": [309],
    "old_chateau_2f_leftmost_room": [310], "old_chateau_2f_left_room": [311], "old_chateau_2f_middle_room": [312],
    "old_chateau_2f_right_room": [313], "old_chateau_2f_rightmost_room": [314],
    "lake_verity": [323], "lake_verity_low_water": [324], "lake_valor": [327], "lake_acuity": [330],
    "valor_lakefront": [347], "acuity_lakefront": [351],
    "route_201": [354], "route_202": [355], "route_203": [356], "route_204_south": [357], "route_204_north": [358],
    "route_205_south": [359], "route_205_north": [361], "route_206": [362], "route_207": [364], "route_208": [365], "route_209": [367],
    "route_209_lost_tower_1f": [368], "route_209_lost_tower_2f": [369], "route_209_lost_tower_3f": [370],
    "route_209_lost_tower_4f": [371], "route_209_lost_tower_5f": [372],
    "route_210_south": [373], "route_210_north": [375], "route_211_west": [377], "route_211_east": [378],
    "route_212_north": [379], "route_212_south": [383], "route_213": [385], "route_214": [392], "route_215": [394], "route_216": [395],
    "route_217": [397], "route_218": [400], "route_219": [403], "route_221": [404], "route_222": [407], "route_224": [411],
    "route_225": [412], "route_227": [414], "route_228": [416], "route_229": [420],
    "twinleaf_town": [422], "celestic_town": [456], "resort_area": [473],
    "route_220": [485], "route_223": [486], "route_226": [487], "route_230": [489],
}

# Zones whose tables the games hold but no player meets: none so far (a zone with Pokémon that no area claims fails the build).
UNUSED_ZONES = {}

# Feebas: the tiles are Mt. Coronet B1F's, as in Diamond and Pearl (Bulbapedia, Feebas; PKHeX lists Feebas at zone 215).
FEEBAS_AREA = "mt_coronet_b1f"

# Honey trees: PKHeX's honey-tree zones -> areas. Floaroma Meadow (253) has no wild table of its own.
HONEY_ZONES = {359: "route_205_south", 361: "route_205_north", 362: "route_206", 364: "route_207", 365: "route_208", 367: "route_209",
               373: "route_210_south", 375: "route_210_north", 378: "route_211_east", 379: "route_212_north", 383: "route_212_south",
               385: "route_213", 392: "route_214", 394: "route_215", 400: "route_218", 404: "route_221", 407: "route_222",
               197: "valley_windworks_outside", 199: "eterna_forest", 201: "fuego_ironworks_outside", 253: "floaroma_meadow"}

# ---------------------------------------------------------------- Grand Underground

# Hideaway rooms (UgRandMark ids) -> (area id, name, Bulbapedia page). Room 1 is the tutorial's Spacious Cave and room 20
# Diglett's hideaway (Diglett only, levels 2-3): neither is a place a run visits.
HIDEAWAYS = [
    (2, "spacious_cave", "Spacious Cave"), (3, "grassland_cave", "Grassland Cave"), (4, "fountainspring_cave", "Fountainspring Cave"),
    (5, "rocky_cave", "Rocky Cave"), (6, "volcanic_cave", "Volcanic Cave"), (7, "swampy_cave", "Swampy Cave"),
    (8, "dazzling_cave", "Dazzling Cave"), (9, "whiteout_cave", "Whiteout Cave"), (10, "icy_cave", "Icy Cave"),
    (11, "riverbank_cave", "Riverbank Cave"), (12, "sandsear_cave", "Sandsear Cave"), (13, "still_water_cavern", "Still-Water Cavern"),
    (14, "sunlit_cavern", "Sunlit Cavern"), (15, "big_bluff_cavern", "Big Bluff Cavern"), (16, "stargleam_cavern", "Stargleam Cavern"),
    (17, "glacial_cavern", "Glacial Cavern"), (18, "bogsunk_cavern", "Bogsunk Cavern"), (19, "typhlo_cavern", "Typhlo Cavern"),
]
# Caverns are reached by the Grand Underground's deeper paths (Bulbapedia, Grand Underground): Strength, Rock Climb or Surf.
HIDEAWAY_REQUIRES = {"still_water_cavern": [FM("surf")], "sunlit_cavern": [FM("strength")], "big_bluff_cavern": [FM("rock_climb")],
                     "stargleam_cavern": [FM("rock_climb")], "glacial_cavern": [FM("rock_climb")], "bogsunk_cavern": [FM("surf")],
                     "typhlo_cavern": [FM("strength")]}

# UgEncount ``zukanflag``: the story stage that adds a Pokémon (Bulbapedia, Grand Underground: "Obtaining TM96 Strength,
# TM97 Defog, earning the Icicle Badge, obtaining TM99 Waterfall, obtaining the National Pokédex").
# stage -> (condition token, requires, lowest level: the badge count the stage needs at the earliest, from the badge table).
HIDEAWAY_STAGES = {
    1: (None, []),
    2: ("story:strength", ["item:tm96"]),
    3: ("story:defog", ["item:tm97"]),
    4: ("story:icicle_badge", [B("icicle")]),
    5: ("story:waterfall", ["item:tm99"]),
    6: ("story:national_dex", ["flag:national_dex"]),
}
# Wild levels by badges (Bulbapedia, Grand Underground): badges -> (min, max); 9 = the Elite Four beaten.
HIDEAWAY_LEVELS = {1: (16, 20), 2: (25, 29), 3: (29, 33), 4: (33, 37), 5: (36, 40), 6: (39, 43), 7: (42, 46), 8: (50, 55), 9: (58, 63)}
# The fewest badges a stage can be reached with, in this build's gates: Strength at the Lost Tower after Gardenia, Defog in the
# Great Marsh after Maylene, the Icicle Badge, Waterfall after Volkner, the National Pokédex after the Elite Four.
HIDEAWAY_STAGE_BADGES = {1: 1, 2: 2, 3: 3, 4: 7, 5: 8, 6: 9}
HIDEAWAY_NOTE = ("Which Pokémon a Hideaway shows is drawn per visit from these, weighted by the Hideaway's type preferences; "
                 "each is given an equal share here, so the rates are approximate. Levels rise with badges (16-20 at one badge, 58-63 after the Elite Four).")
HIDEAWAY_RARE_NOTE = ("A rare Pokémon can take the place of the Hideaway's usual ones; these are its relative odds (the games' "
                      "UgSpecialPokemon table).")

# ---------------------------------------------------------------- gifts, statics, trades, roamers

# (Diamond and Pearl's record to start from, or None; what differs here). Species, levels and places are PKHeX's
# (``Encounters8b.cs``, its location ids named in the comments), read against Bulbapedia's place pages. A record's
# ``level`` must equal PKHeX's (the build checks); trades take PKHeX's level, nature and IVs.
_PK = {"pkhex": "Encounters8b.cs"}
_FOSSIL = "Dug up in the Grand Underground and revived at the Oreburgh Mining Museum at Lv1."
_NON_SINNOH = ("Fossils of Pokémon from outside Sinnoh are found in the Grand Underground only once Dialga or Palkia has been "
               "defeated or caught at Spear Pillar (Bulbapedia, Grand Underground).")
_SLATE = "A Slate bought with Mysterious Shards from the Grand Underground opens the room (Bulbapedia, Ramanas Park). "
PURE, STRANGE = "ramanas_park_pure_space", "ramanas_park_strange_space"
SPECIALS = [
    ("starter", {"source": _PK}),
    ("roamer_mesprit", {"level": 50, "source": _PK}),
    ("roamer_cresselia", {"level": 50, "requires": ["flag:national_dex"], "event_only": False, "source": _PK,
                          "notes": "Roams Sinnoh after you meet it on Fullmoon Island, which the sailor in Canalave City sails to once "
                                   "the Pokédex is upgraded."}),
    ("trade_abra", {"source": _PK}), ("trade_chatot", {"source": _PK}), ("trade_haunter", {"source": _PK}),
    ("trade_magikarp", {"source": _PK}),
    ("fossil_skull_fossil", {"level": 1, "notes": _FOSSIL, "source": _PK}),
    ("fossil_armor_fossil", {"level": 1, "notes": _FOSSIL, "source": _PK}),
    ("fossil_old_amber", {"level": 1, "requires": ["item:explorer_kit", "boss:cyrus_spear_pillar"], "notes": _FOSSIL + " " + _NON_SINNOH, "source": _PK}),
    ("fossil_helix_fossil", {"level": 1, "requires": ["item:explorer_kit", "boss:cyrus_spear_pillar"], "notes": _FOSSIL + " " + _NON_SINNOH, "source": _PK}),
    ("fossil_dome_fossil", {"level": 1, "requires": ["item:explorer_kit", "boss:cyrus_spear_pillar"], "notes": _FOSSIL + " " + _NON_SINNOH, "source": _PK}),
    ("fossil_root_fossil", {"level": 1, "requires": ["item:explorer_kit", "boss:cyrus_spear_pillar"], "notes": _FOSSIL + " " + _NON_SINNOH, "source": _PK}),
    ("fossil_claw_fossil", {"level": 1, "requires": ["item:explorer_kit", "boss:cyrus_spear_pillar"], "notes": _FOSSIL + " " + _NON_SINNOH, "source": _PK}),
    ("static_drifloon", {"source": _PK}),
    ("static_rotom", {"source": _PK}),
    ("gift_eevee", {"source": {"pkhex": "Encounters8b.cs", "bulbapedia": "Hearthome City"}}),
    ("gift_happiny_egg", {"source": {"pkhex": "Encounters8b.cs", "bulbapedia": "Hearthome City"}}),
    ("gift_riolu_egg", {"source": {"pkhex": "Encounters8b.cs", "bulbapedia": "Iron Island"}}),
    ("static_spiritomb", {"requires": ["item:explorer_kit"], "source": _PK,
                          "notes": "The Hallowed Tower on Route 209, after the Odd Keystone is placed and 32 people are talked to in the Grand Underground."}),
    ("static_azelf", {"source": _PK}), ("static_uxie", {"source": _PK}),
    ("static_dialga", {"only": "brilliant_diamond", "notes": "Spear Pillar, after Cyrus (Brilliant Diamond only).", "source": _PK}),
    ("static_palkia", {"only": "shining_pearl", "notes": "Spear Pillar, after Cyrus (Shining Pearl only).", "source": _PK}),
    ("static_heatran", {"source": _PK}),
    ("static_regigigas", {"requires": ["flag:national_dex"], "event_only": False, "source": _PK,
                          "notes": "Snowpoint Temple's lowest floor, with Regirock, Regice and Registeel (from Ramanas Park) in the party."}),
    (None, {"id": "static_giratina", "type": "static", "name": "Giratina", "location": "sendoff_spring", "area": "turnback_cave_giratina_room",
            "species": "giratina", "level": 70, "legendary": True, "requires": ["flag:champion", "field_move:rock_climb"], "source": _PK,
            "notes": "The deepest room of Turnback Cave."}),
    ("static_darkrai", {"level": 50, "notes": "Newmoon Island, reached with the Member Card from a Mystery Gift event.", "source": _PK}),
    ("static_shaymin", {"notes": "Flower Paradise, opened by Oak's Letter from a Mystery Gift event.", "source": _PK}),
    ("static_arceus", {"notes": "The Hall of Origin, reached with the Azure Flute from an event.", "source": _PK}),
]
# Ramanas Park (PKHeX locations 506 Pure Space and 507 Strange Space): (species, area, only, slate).
RAMANAS = [
    ("regirock", PURE, None, "Discovery Slate"), ("regice", PURE, None, "Discovery Slate"), ("registeel", PURE, None, "Discovery Slate"),
    ("latias", PURE, None, "Soul Slate"), ("latios", PURE, None, "Soul Slate"),
    ("raikou", PURE, "brilliant_diamond", "Johto Slate"), ("entei", PURE, "brilliant_diamond", "Johto Slate"),
    ("suicune", PURE, "brilliant_diamond", "Johto Slate"),
    ("articuno", PURE, "shining_pearl", "Kanto Slate"), ("zapdos", PURE, "shining_pearl", "Kanto Slate"),
    ("moltres", PURE, "shining_pearl", "Kanto Slate"),
    ("mewtwo", STRANGE, None, "Genome Slate"), ("kyogre", STRANGE, None, "Oceanic Slate"), ("groudon", STRANGE, None, "Tectonic Slate"),
    ("rayquaza", STRANGE, None, "Stratospheric Slate"), ("ho_oh", STRANGE, "brilliant_diamond", "Rainbow Slate"),
    ("lugia", STRANGE, "shining_pearl", "Squall Slate"),
]
RAMANAS_NOTE = _SLATE
# PKHeX's statics with no record here: Mew and Jirachi (gifts for another game's save data, not normal play).
SPECIALS_SKIPPED = {151, 385}

# (area, method, species) -> why PKHeX's slot list for a zone lacks a species these tables have.
PKHEX_EXPLAINED = {
    ("mt_coronet_b1f", "old_rod", "feebas"): "PKHeX lists Feebas with the Super Rod only; Bulbapedia (Mount Coronet) gives every rod, 50% on a Feebas tile",
    ("mt_coronet_b1f", "good_rod", "feebas"): "PKHeX lists Feebas with the Super Rod only; Bulbapedia (Mount Coronet) gives every rod, 50% on a Feebas tile",
}

# (Hideaway, species) -> why the games' table and the Hideaway's Bulbapedia page differ there.
HIDEAWAY_EXPLAINED = {
    ("spacious_cave", "rhydon"): "UgEncount_02 holds Rhydon at the National Pokédex stage; Bulbapedia's Spacious Cave page lists only Rhyhorn",
}

# ---------------------------------------------------------------- bosses

# Bulbapedia keeps every Barry battle on one page for BDSP.
BARRY = "Barry (game)"


def _bosses():
    out = []
    for bid, name, kind, place, sec, opts in DP.BOSSES:
        o = dict(opts)
        o["pages"] = [BARRY if p.startswith("Barry") else p for p in o.get("pages", [])]
        if bid == "fantina":
            o["notes"] = "The fifth gym, as in Diamond and Pearl: Hearthome's gym opens to its leader only after the Pastoria gym."
        out.append((bid, name, kind, place, sec, o))
    return out


BOSSES = _bosses()
CLASS_NAME = DP.CLASS_NAME
BOSS_PAGES = list(dict.fromkeys([p for b in BOSSES for p in b[5].get("pages", [])]))
# Where nuzlocke.app's party and Bulbapedia's differ in a level, Bulbapedia's pinned page is followed: boss -> {index: level}.
NZ_LEVEL_FIX = {}

# ---------------------------------------------------------------- items

# Item numbers whose ids keep Diamond and Pearl's (gates name them): the Bike and the Secret Medicine.
ITEM_ID_BY_NUM = {450: "bicycle", 464: "secretpotion"}
ITEM_REQUIRES = {"poke_radar": ["flag:national_dex"]}
# Bulbapedia ``{{Itemlist}}`` names -> the catalogue's ids, and names to skip (decorations, stickers, Underground goods).
ITEM_ALIASES = {"bike": "bicycle", "secret_medicine": "secretpotion", "x_sp_atk": "x_sp_atk", "lunar_feather": "lunar_wing",
                "paralyze_heal": "paralyze_heal", "poke_radar": "poke_radar"}
ITEM_SKIP = {"running_shoes", "guidebook", "none", "pretty_gem", "shiny_gem", "mystic_gem", "glitter_gem", "digger_drill",
             "explorer_kit_sticker"}
# Gifts the item lists omit: (item, place, requires, hint, source note).
EXTRA_GIFTS = [
    ("super_rod", "route_225", ["flag:champion"], "From the Fisherman near the Route 225 gate (a postgame item, as in Diamond and Pearl).",
     "Bulbapedia: Super Rod"),
]

# Move tutors: as in Diamond and Pearl (PKHeX's type-tutor bits name the same four moves).
TUTORS = DP.TUTORS
TUTOR_REQUIRES = {}

# ---------------------------------------------------------------- Bulbapedia

# (place, method or "*") -> why the place's species are not compared with Bulbapedia's there.
WILD_EXPLAINED = {
    ("mt_coronet", "old_rod"): "Feebas is the feebas_tiles variant here, not a base-table species",
    ("mt_coronet", "good_rod"): "Feebas is the feebas_tiles variant here, not a base-table species",
    ("mt_coronet", "super_rod"): "Feebas is the feebas_tiles variant here, not a base-table species",
}


def place_pages():
    out = dict(DP.PLACE_PAGES)
    out["mt_coronet"] = ["Mount Coronet"]  # Diamond and Pearl's pinned title is now a redirect
    out[GRAND_UNDERGROUND] = ["Grand Underground"] + [p for _, _, p in HIDEAWAYS]
    out[RAMANAS_PARK] = ["Ramanas Park"]
    return out


PLACE_PAGES = place_pages()
EXTRA_PAGES = ["Honey Tree", "Feebas (Pokémon)"]


def bulbapedia_pages():
    """Every Bulbapedia page the build reads, in a stable order."""
    pages = [p for ps in PLACE_PAGES.values() for p in ps] + BOSS_PAGES + EXTRA_PAGES
    return sorted(set(pages))


# Advice for choosing rules, shown beside the ruleset (game.json rule_hints).
RULE_HINTS = [
    "The Exp. Share is always on and can't be switched off, so the whole party gains experience; level caps are the usual check.",
    "The Grand Underground's Hideaways are off unless the rules turn them on (Encounters). Runs that count them often take one "
    "encounter per Hideaway.",
    "Field moves are used from the Pokétch once you have the TM and the badge, so no party member has to learn them.",
]
