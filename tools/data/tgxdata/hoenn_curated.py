"""Hand-curated Ruby, Sapphire and Emerald knowledge that the decomps cannot express.

The FRLG equivalent is curated.py. As there, every number (levels, rates, parties,
prices) comes from the decomp: this module only supplies meaning (progression
order, gates, what a gift is, which boss is which). Each fact below was checked
against the pinned pokeemerald / pokeruby scripts where a script decides it; the
comment says which when it is not obvious.

Entries that differ between games carry a `games` set ("ruby", "sapphire",
"emerald"); an entry without one applies to all three.
"""

RS = {"ruby", "sapphire"}
E = {"emerald"}

# ----------------------------------------------------------------- badges and field moves
BADGES = ["stone", "knuckle", "dynamo", "heat", "balance", "feather", "mind", "rain"]
BADGE_LEADERS = {
    "emerald": ["roxanne", "brawly", "wattson", "flannery", "norman", "winona", "tate_and_liza", "juan"],
    "ruby": ["roxanne", "brawly", "wattson", "flannery", "norman", "winona", "tate_and_liza", "wallace"],
}
BADGE_LEADERS["sapphire"] = BADGE_LEADERS["ruby"]
# Hoenn HMs. The badge for each comes from the decomp: a field move's index in FIELD_MOVE_*
# is its badge's index (src/party_menu.c: FlagGet(FLAG_BADGE01_GET + fieldMove)).
FIELD_MOVES = ["cut", "flash", "rock_smash", "strength", "surf", "fly", "dive", "waterfall"]
HM_FOR = {"cut": "hm01", "fly": "hm02", "surf": "hm03", "strength": "hm04", "flash": "hm05",
          "rock_smash": "hm06", "waterfall": "hm07", "dive": "hm08"}
# The badge each field move needs outside battle (pokeemerald: src/field_control_avatar.c for Surf/Dive/Waterfall,
# the fldeff_*.c and party_menu.c checks for the rest; the same in pokeruby).
FIELD_MOVE_BADGE = {"cut": "stone", "flash": "knuckle", "rock_smash": "dynamo", "strength": "heat", "surf": "balance",
                    "fly": "feather", "dive": "mind", "waterfall": "rain"}
STARTERS = ["treecko", "torchic", "mudkip"]
# The player characters, picked at a new game; each one's rival is the other.
PLAYERS = [{"id": "brendan", "name": "Brendan", "gender": "male"}, {"id": "may", "name": "May", "gender": "female"}]
PLAYER_RIVAL = (("brendan", "MAY"), ("may", "BRENDAN"))

STORY_FLAGS = {
    "champion": {"id": "champion", "name": "Entered the Hall of Fame",
                 "description": "Beat the Elite Four and the Champion. Opens the S.S. Tidal (Norman gives the S.S. Ticket), "
                                "and in Emerald the Battle Frontier, the Safari Zone extension and the Desert Underpass."},
    "national_dex": {"id": "national_dex", "name": "National Pokédex",
                     "description": "Emerald: Professor Birch upgrades the Pokédex after the Hall of Fame (data/scripts/hall_of_fame.inc).",
                     "implies": ["flag:champion"]},
    "hoenn_dex_complete": {"id": "hoenn_dex_complete", "name": "Hoenn Pokédex complete",
                           "description": "Caught all 200 Hoenn Pokédex species (HasAllHoennMons). Emerald: Birch then offers a Johto starter.",
                           "implies": ["flag:national_dex"]},
    "regis_unlocked": {"id": "regis_unlocked", "name": "Sealed Chamber puzzle solved",
                       "description": "Dive into the Sealed Chamber (Route 134) and read its Braille with Relicanth first and Wailord last in the party. "
                                      "This opens the Desert Ruins, Island Cave and Ancient Tomb.",
                       "implies": ["field_move:dive"]},
    "mirage_island": {"id": "mirage_island", "name": "Mirage Island visible",
                      "description": "Mirage Island (Route 130) appears only on days when the daily random value matches the low 16 bits of a party Pokémon's "
                                     "personality: rare and out of the player's control. Its grass holds Wynaut."},
    "event": {"id": "event", "name": "Event distribution only",
              "description": "Requires an event ticket or Mystery Gift no longer distributed (Eon Ticket, Aurora Ticket, MysticTicket, Old Sea Map, "
                             "Altering Cave variants). Unobtainable in normal play.", "unobtainable": True},
}
STORY_FLAG_ORDER = {
    "emerald": ["champion", "national_dex", "hoenn_dex_complete", "regis_unlocked", "mirage_island", "event"],
    "ruby": ["champion", "regis_unlocked", "mirage_island", "event"],
}
STORY_FLAG_ORDER["sapphire"] = STORY_FLAG_ORDER["ruby"]

METHOD_REQUIRES = {
    "land": [],
    "surf": ["field_move:surf"],
    "rock_smash": ["field_move:rock_smash"],
    "old_rod": ["item:old_rod"],
    "good_rod": ["item:good_rod"],
    "super_rod": ["item:super_rod"],
}

REGION_NAMES = {"hoenn": "Hoenn", "battle_frontier": "Battle Frontier (post-game)", "event": "Event-only"}

# ----------------------------------------------------------------- locations
# (id, display name, [MAPSEC_* or MAP_* entries], region, requires, kind, extra)
# The list order IS the progression order. A MAP_* entry assigns that one map; a
# MAPSEC_* entry assigns every map in the section not already assigned. Entries
# whose maps don't exist in a game are dropped; extra["games"] restricts a location.
# Underwater maps with wild tables are their own "(underwater)" locations; the ones
# without wild tables join their surface route. pokeruby names them MAP_UNDERWATER1–4
# (Routes 124, 126, 127, 128, by their dive connections).
SURF, DIVE = "field_move:surf", "field_move:dive"
LOCATIONS = [
    ("littleroot_town", "Littleroot Town", ["MAPSEC_LITTLEROOT_TOWN", "MAPSEC_INSIDE_OF_TRUCK"], "hoenn", [], "town", {}),
    ("route_101", "Route 101", ["MAPSEC_ROUTE_101"], "hoenn", [], "route", {}),
    ("oldale_town", "Oldale Town", ["MAPSEC_OLDALE_TOWN"], "hoenn", [], "town", {}),
    ("route_103", "Route 103", ["MAPSEC_ROUTE_103"], "hoenn", [], "route", {}),
    ("route_102", "Route 102", ["MAPSEC_ROUTE_102"], "hoenn", [], "route", {}),
    ("petalburg_city", "Petalburg City", ["MAPSEC_PETALBURG_CITY"], "hoenn", [], "city", {}),
    ("route_104", "Route 104", ["MAPSEC_ROUTE_104"], "hoenn", [], "route", {}),
    ("petalburg_woods", "Petalburg Woods", ["MAPSEC_PETALBURG_WOODS"], "hoenn", [], "forest", {}),
    ("rustboro_city", "Rustboro City", ["MAPSEC_RUSTBORO_CITY"], "hoenn", [], "city", {}),
    ("route_116", "Route 116", ["MAPSEC_ROUTE_116"], "hoenn", [], "route", {}),
    ("rusturf_tunnel", "Rusturf Tunnel", ["MAPSEC_RUSTURF_TUNNEL"], "hoenn", [], "cave", {}),
    ("route_115", "Route 115", ["MAPSEC_ROUTE_115"], "hoenn", [], "route", {}),
    # Mr. Briney sails once the Devon Goods are back (after Roxanne).
    ("route_105", "Route 105", ["MAP_UNDERWATER_ROUTE105", "MAPSEC_ROUTE_105"], "hoenn", ["badge:stone"], "sea", {}),
    ("route_106", "Route 106", ["MAPSEC_ROUTE_106"], "hoenn", ["badge:stone"], "sea", {}),
    ("dewford_town", "Dewford Town", ["MAPSEC_DEWFORD_TOWN"], "hoenn", ["badge:stone"], "town", {}),
    ("granite_cave", "Granite Cave", ["MAPSEC_GRANITE_CAVE"], "hoenn", ["badge:stone"], "cave", {}),
    ("route_107", "Route 107", ["MAPSEC_ROUTE_107"], "hoenn", ["badge:stone"], "sea", {}),
    ("route_108", "Route 108", ["MAPSEC_ROUTE_108"], "hoenn", ["badge:stone"], "sea", {}),
    ("route_109", "Route 109", ["MAPSEC_ROUTE_109"], "hoenn", ["badge:stone"], "sea", {}),
    ("slateport_city", "Slateport City", ["MAPSEC_SLATEPORT_CITY"], "hoenn", ["badge:stone"], "city", {}),
    ("route_110", "Route 110", ["MAPSEC_ROUTE_110"], "hoenn", ["badge:stone"], "route", {}),
    ("mauville_city", "Mauville City", ["MAPSEC_MAUVILLE_CITY"], "hoenn", ["badge:stone"], "city", {}),
    ("route_117", "Route 117", ["MAPSEC_ROUTE_117"], "hoenn", ["badge:stone"], "route", {}),
    ("verdanturf_town", "Verdanturf Town", ["MAPSEC_VERDANTURF_TOWN"], "hoenn", ["badge:stone"], "town", {}),
    ("route_118", "Route 118", ["MAPSEC_ROUTE_118"], "hoenn", ["badge:stone"], "route", {}),
    ("route_111", "Route 111", ["MAPSEC_ROUTE_111"], "hoenn", ["badge:stone"], "route", {}),
    ("route_112", "Route 112", ["MAPSEC_ROUTE_112"], "hoenn", ["badge:stone"], "route", {}),
    ("fiery_path", "Fiery Path", ["MAPSEC_FIERY_PATH"], "hoenn", ["badge:stone"], "cave", {}),
    ("route_113", "Route 113", ["MAPSEC_ROUTE_113"], "hoenn", ["badge:stone"], "route", {}),
    ("fallarbor_town", "Fallarbor Town", ["MAPSEC_FALLARBOR_TOWN"], "hoenn", ["badge:stone"], "town", {}),
    ("route_114", "Route 114", ["MAPSEC_ROUTE_114"], "hoenn", ["badge:stone"], "route", {}),
    ("meteor_falls", "Meteor Falls", ["MAPSEC_METEOR_FALLS"], "hoenn", ["badge:stone"], "cave", {}),
    ("mt_chimney", "Mt. Chimney", ["MAPSEC_MT_CHIMNEY"], "hoenn", ["badge:stone"], "cave", {}),
    ("jagged_pass", "Jagged Pass", ["MAPSEC_JAGGED_PASS"], "hoenn", ["badge:stone"], "route", {}),
    ("lavaridge_town", "Lavaridge Town", ["MAPSEC_LAVARIDGE_TOWN"], "hoenn", ["badge:stone"], "town", {}),
    # The Go-Goggles (from the rival after Flannery) open the Route 111 desert and Mirage Tower.
    ("mirage_tower", "Mirage Tower", ["MAPSEC_MIRAGE_TOWER"], "hoenn", ["item:go_goggles", "item:mach_bike"], "building", {"games": E}),
    ("route_119", "Route 119", ["MAPSEC_ROUTE_119"], "hoenn", ["badge:balance", SURF], "route", {}),
    ("fortree_city", "Fortree City", ["MAPSEC_FORTREE_CITY"], "hoenn", ["badge:balance", SURF], "city", {}),
    ("route_120", "Route 120", ["MAPSEC_ROUTE_120"], "hoenn", ["badge:balance", SURF], "route", {}),
    ("route_121", "Route 121", ["MAPSEC_ROUTE_121"], "hoenn", ["badge:balance", SURF], "route", {}),
    ("safari_zone", "Safari Zone", ["MAPSEC_SAFARI_ZONE"], "hoenn", ["badge:balance", SURF], "safari", {}),
    ("lilycove_city", "Lilycove City", ["MAPSEC_LILYCOVE_CITY"], "hoenn", ["badge:balance", SURF], "city", {}),
    ("mt_pyre", "Mt. Pyre", ["MAPSEC_MT_PYRE"], "hoenn", ["badge:balance", SURF], "cave", {}),
    ("route_122", "Route 122", ["MAPSEC_ROUTE_122"], "hoenn", ["badge:balance", SURF], "sea", {}),
    ("route_123", "Route 123", ["MAPSEC_ROUTE_123"], "hoenn", ["badge:balance", SURF], "route", {}),
    # Emerald: the Magma Emblem (Mt. Pyre summit) opens Magma Hideout in Jagged Pass; then Aqua Hideout in Lilycove.
    ("magma_hideout", "Magma Hideout", ["MAPSEC_MAGMA_HIDEOUT"], "hoenn", ["badge:balance", "item:magma_emblem"], "cave", {"games": E}),
    ("aqua_hideout", "Aqua Hideout", ["MAPSEC_AQUA_HIDEOUT"], "hoenn", ["badge:balance", SURF], "building", {"games": E}),
    # Ruby and Sapphire: one Lilycove hideout, Team Magma's in Ruby and Team Aqua's in Sapphire.
    ("team_hideout", "Team Magma Hideout", ["MAPSEC_EVIL_TEAM_HIDEOUT"], "hoenn", ["badge:balance", SURF], "building",
     {"games": {"ruby"}}),
    ("team_hideout", "Team Aqua Hideout", ["MAPSEC_EVIL_TEAM_HIDEOUT"], "hoenn", ["badge:balance", SURF], "building",
     {"games": {"sapphire"}}),
    ("route_124", "Route 124", ["MAPSEC_ROUTE_124"], "hoenn", ["badge:balance", SURF], "sea", {}),
    ("route_124_underwater", "Route 124 (underwater)", ["MAP_UNDERWATER_ROUTE124", "MAP_UNDERWATER1"], "hoenn",
     ["badge:mind", SURF, DIVE], "sea", {}),
    ("mossdeep_city", "Mossdeep City", ["MAPSEC_MOSSDEEP_CITY"], "hoenn", ["badge:balance", SURF], "city", {}),
    ("route_125", "Route 125", ["MAP_UNDERWATER_ROUTE125", "MAPSEC_ROUTE_125"], "hoenn", ["badge:balance", SURF], "sea", {}),
    ("shoal_cave", "Shoal Cave", ["MAPSEC_SHOAL_CAVE"], "hoenn", ["badge:balance", SURF], "cave", {}),
    ("route_127", "Route 127", ["MAP_UNDERWATER_ROUTE127", "MAP_UNDERWATER3", "MAPSEC_ROUTE_127"], "hoenn", ["badge:balance", SURF], "sea", {}),
    ("route_128", "Route 128", ["MAP_UNDERWATER_ROUTE128", "MAP_UNDERWATER4", "MAPSEC_ROUTE_128"], "hoenn", ["badge:balance", SURF], "sea", {}),
    ("seafloor_cavern", "Seafloor Cavern", ["MAPSEC_SEAFLOOR_CAVERN", "MAPSEC_UNDERWATER_SEAFLOOR_CAVERN", "MAP_UNDERWATER_SEAFLOOR_CAVERN"], "hoenn",
     ["badge:mind", SURF, DIVE, "field_move:strength", "field_move:rock_smash"], "cave", {}),
    ("route_126", "Route 126", ["MAPSEC_ROUTE_126"], "hoenn", ["badge:balance", SURF], "sea", {}),
    ("route_126_underwater", "Route 126 (underwater)", ["MAP_UNDERWATER_ROUTE126", "MAP_UNDERWATER2"], "hoenn",
     ["badge:mind", SURF, DIVE], "sea", {}),
    ("sootopolis_city", "Sootopolis City", ["MAPSEC_SOOTOPOLIS_CITY", "MAPSEC_UNDERWATER_SOOTOPOLIS"], "hoenn",
     ["badge:mind", SURF, DIVE], "city", {}),
    ("cave_of_origin", "Cave of Origin", ["MAPSEC_CAVE_OF_ORIGIN"], "hoenn", ["badge:mind", SURF, DIVE], "cave", {}),
    # Emerald: Rayquaza is woken mid-story and caught any time after the Sootopolis crisis
    # (SkyPillar_Top: VAR_SKY_PILLAR_STATE >= 2). Ruby/Sapphire: Sky Pillar opens after the Hall of Fame.
    ("sky_pillar", "Sky Pillar", ["MAPSEC_SKY_PILLAR"], "hoenn", ["badge:mind", SURF, DIVE, "item:mach_bike"], "building", {"games": E}),
    ("route_129", "Route 129", ["MAP_UNDERWATER_ROUTE129", "MAPSEC_ROUTE_129"], "hoenn", ["badge:mind", SURF], "sea", {}),
    ("route_130", "Route 130", ["MAPSEC_ROUTE_130"], "hoenn", ["badge:mind", SURF], "sea", {}),
    ("route_131", "Route 131", ["MAPSEC_ROUTE_131"], "hoenn", ["badge:mind", SURF], "sea", {}),
    ("pacifidlog_town", "Pacifidlog Town", ["MAPSEC_PACIFIDLOG_TOWN"], "hoenn", ["badge:mind", SURF], "town", {}),
    ("route_132", "Route 132", ["MAPSEC_ROUTE_132"], "hoenn", ["badge:mind", SURF], "sea", {}),
    ("route_133", "Route 133", ["MAPSEC_ROUTE_133"], "hoenn", ["badge:mind", SURF], "sea", {}),
    ("route_134", "Route 134", ["MAPSEC_ROUTE_134"], "hoenn", ["badge:mind", SURF], "sea", {}),
    ("abandoned_ship", "Abandoned Ship", ["MAPSEC_ABANDONED_SHIP"], "hoenn", ["badge:stone", SURF], "building", {}),
    # Side areas open before the League: the Regis' chambers (they need the Sealed Chamber braille and a
    # Relicanth and Wailord), Scorched Slab, New Mauville and Altering Cave.
    ("sealed_chamber", "Sealed Chamber", ["MAPSEC_SEALED_CHAMBER", "MAPSEC_UNDERWATER_SEALED_CHAMBER"], "hoenn",
     ["badge:mind", SURF, DIVE], "cave", {}),
    ("desert_ruins", "Desert Ruins", ["MAPSEC_DESERT_RUINS"], "hoenn", ["flag:regis_unlocked", "item:go_goggles", "field_move:rock_smash"], "cave", {}),
    ("island_cave", "Island Cave", ["MAPSEC_ISLAND_CAVE"], "hoenn", ["flag:regis_unlocked", SURF], "cave", {}),
    ("ancient_tomb", "Ancient Tomb", ["MAPSEC_ANCIENT_TOMB"], "hoenn", ["flag:regis_unlocked", SURF, "field_move:flash"], "cave", {}),
    ("scorched_slab", "Scorched Slab", ["MAPSEC_SCORCHED_SLAB"], "hoenn", ["badge:balance", SURF], "cave", {}),
    ("new_mauville", "New Mauville", ["MAPSEC_NEW_MAUVILLE"], "hoenn", ["badge:balance", SURF, "item:basement_key"], "building", {}),
    # Emerald: north of Route 103 across the water.
    ("altering_cave", "Altering Cave", ["MAPSEC_ALTERING_CAVE"], "hoenn", ["badge:balance", SURF], "cave", {"games": E}),
    ("ever_grande_city", "Ever Grande City", ["MAPSEC_EVER_GRANDE_CITY"], "hoenn", ["badge:rain", SURF, "field_move:waterfall"], "city", {}),
    ("victory_road", "Victory Road", ["MAPSEC_VICTORY_ROAD"], "hoenn",
     ["badge:rain", SURF, "field_move:waterfall", "field_move:strength", "field_move:rock_smash"], "cave", {}),
    # Post-game
    ("sky_pillar", "Sky Pillar", ["MAPSEC_SKY_PILLAR"], "hoenn", ["flag:champion", SURF, "item:mach_bike"], "building", {"games": RS}),
    ("ss_tidal", "S.S. Tidal", ["MAP_SS_TIDAL_CORRIDOR", "MAP_SS_TIDAL_LOWER_DECK", "MAP_SS_TIDAL_ROOMS"], "hoenn",
     ["flag:champion"], "building", {}),
    ("desert_underpass", "Desert Underpass", ["MAPSEC_DESERT_UNDERPASS"], "hoenn", ["flag:champion"], "cave", {"games": E}),
    ("terra_cave", "Terra Cave", ["MAPSEC_TERRA_CAVE"], "hoenn", ["flag:champion", SURF], "cave", {"games": E}),
    ("marine_cave", "Marine Cave", ["MAPSEC_MARINE_CAVE", "MAPSEC_UNDERWATER_MARINE_CAVE"], "hoenn", ["flag:champion", SURF, DIVE], "cave", {"games": E}),
    ("battle_tower", "Battle Tower", ["MAPSEC_BATTLE_TOWER"], "hoenn", ["flag:champion"], "building", {"games": RS}),
    ("battle_frontier", "Battle Frontier", ["MAPSEC_BATTLE_FRONTIER"], "battle_frontier", ["flag:champion"], "building", {"games": E}),
    ("artisan_cave", "Artisan Cave", ["MAPSEC_ARTISAN_CAVE"], "battle_frontier", ["flag:champion", SURF], "cave", {"games": E}),
    # Event-only islands
    ("southern_island", "Southern Island", ["MAPSEC_SOUTHERN_ISLAND"], "event", ["flag:event"], "event", {}),
    ("faraway_island", "Faraway Island", ["MAPSEC_FARAWAY_ISLAND"], "event", ["flag:event"], "event", {"games": E}),
    ("birth_island", "Birth Island", ["MAPSEC_BIRTH_ISLAND"], "event", ["flag:event"], "event", {"games": E}),
    ("navel_rock", "Navel Rock", ["MAPSEC_NAVEL_ROCK"], "event", ["flag:event"], "event", {"games": E}),
]
POSTGAME_LOCATIONS = {"ss_tidal", "desert_underpass", "terra_cave", "marine_cave", "battle_tower", "battle_frontier", "artisan_cave"}
POSTGAME_BY_GAME = {"ruby": {"sky_pillar"}, "sapphire": {"sky_pillar"}, "emerald": set()}

# Sections that hold no place a player visits in a run: link rooms, contest halls,
# secret bases, Trainer Hill (like FRLG's Trainer Tower, its trainers are generated).
EXCLUDED_MAPSECS = {"MAPSEC_DYNAMIC", "MAPSEC_SECRET_BASE", "MAPSEC_TRAINER_HILL"}
# Maps a game never loads (they keep wild tables in the decomp).
UNUSED_MAPS = {
    "emerald": {"MAP_CAVE_OF_ORIGIN_UNUSED_RUBY_SAPPHIRE_MAP1", "MAP_CAVE_OF_ORIGIN_UNUSED_RUBY_SAPPHIRE_MAP2",
                "MAP_CAVE_OF_ORIGIN_UNUSED_RUBY_SAPPHIRE_MAP3"},
    "ruby": set(), "sapphire": set(),
}

AREA_NAMES = {
    "MAP_INSIDE_OF_TRUCK": "Moving truck",
    "MAP_UNDERWATER1": "Route 124 (underwater)", "MAP_UNDERWATER2": "Route 126 (underwater)",
    "MAP_UNDERWATER3": "Route 127 (underwater)", "MAP_UNDERWATER4": "Route 128 (underwater)",
    "MAP_SAFARI_ZONE_NORTHEAST": "Safari Zone northeast", "MAP_SAFARI_ZONE_NORTHWEST": "Safari Zone northwest",
    "MAP_SAFARI_ZONE_SOUTHWEST": "Safari Zone southwest", "MAP_SAFARI_ZONE_SOUTH": "Safari Zone south",
    "MAP_SAFARI_ZONE_NORTH": "Safari Zone north", "MAP_SAFARI_ZONE_SOUTHEAST": "Safari Zone southeast",
    "MAP_SHOAL_CAVE_LOW_TIDE_ENTRANCE_ROOM": "Shoal Cave entrance room",
    "MAP_SHOAL_CAVE_LOW_TIDE_INNER_ROOM": "Shoal Cave inner room",
    "MAP_SHOAL_CAVE_LOW_TIDE_STAIRS_ROOM": "Shoal Cave stairs room",
    "MAP_SHOAL_CAVE_LOW_TIDE_LOWER_ROOM": "Shoal Cave lower room",
    "MAP_SHOAL_CAVE_LOW_TIDE_ICE_ROOM": "Shoal Cave ice room",
    "MAP_SHOAL_CAVE_HIGH_TIDE_ENTRANCE_ROOM": "Shoal Cave entrance room (high tide)",
    "MAP_SHOAL_CAVE_HIGH_TIDE_INNER_ROOM": "Shoal Cave inner room (high tide)",
}
# Emerald renamed the Safari maps: its NORTH is Ruby/Sapphire's NORTHEAST (Acro Bike), and NORTHEAST and
# SOUTHEAST are the post-game extension with the Johto Pokémon.
AREA_NAMES_BY_GAME = {"emerald": {"MAP_SAFARI_ZONE_NORTHEAST": "Safari Zone northeast (extension)",
                                  "MAP_SAFARI_ZONE_SOUTHEAST": "Safari Zone southeast (extension)"}}
# Area-level gates, in addition to the location's.
_SAFARI = {
    # Pokéblock feeders aside, Safari areas 2 and 3 are behind bike-only paths.
    "MAP_SAFARI_ZONE_NORTHWEST": ["item:mach_bike"],
    "MAP_SAFARI_ZONE_NORTHEAST": ["item:acro_bike"],
}
AREA_REQUIRES = {
    "emerald": {**_SAFARI,
                # Emerald's extension opens at the Hall of Fame (hall_of_fame.inc clears FLAG_HIDE_SAFARI_ZONE_SOUTH_EAST_EXPANSION).
                "MAP_SAFARI_ZONE_SOUTHEAST": ["flag:champion"], "MAP_SAFARI_ZONE_NORTHEAST": ["flag:champion"],
                "MAP_SAFARI_ZONE_NORTH": ["item:acro_bike"],
                "MAP_METEOR_FALLS_STEVENS_CAVE": ["flag:champion", SURF, "field_move:waterfall"]},
    "ruby": dict(_SAFARI), "sapphire": dict(_SAFARI),
}
for _g in AREA_REQUIRES:
    AREA_REQUIRES[_g].update({
        "MAP_METEOR_FALLS_1F_2R": [SURF, "field_move:waterfall"],
        "MAP_METEOR_FALLS_B1F_1R": [SURF, "field_move:waterfall"],
        "MAP_METEOR_FALLS_B1F_2R": [SURF, "field_move:waterfall"],
        "MAP_ABANDONED_SHIP_HIDDEN_FLOOR_CORRIDORS": ["badge:mind", DIVE],
        "MAP_SHOAL_CAVE_LOW_TIDE_ICE_ROOM": ["field_move:strength"],
        "MAP_GRANITE_CAVE_STEVENS_ROOM": [],
        "MAP_NEW_MAUVILLE_INSIDE": ["item:basement_key"],
    })
AREA_NOTES = {
    "MAP_SHOAL_CAVE_LOW_TIDE_ENTRANCE_ROOM": "Shoal Cave floods twice a day (real-time clock: high tide 3–9 and 15–21). "
                                             "The tide swaps the entrance and inner rooms' layout, not their wild tables, "
                                             "so these encounters apply at either tide; only which tiles are water changes.",
    "MAP_ROUTE119": "Six random water tiles of Route 119 are Feebas tiles; see the feebas_tiles table.",
}
# Land encounters that need more than reaching the area.
LAND_REQUIRES = {
    "MAP_ROUTE111": ["item:go_goggles"],      # the desert sandstorm: only the desert has wild grass
    "MAP_ROUTE130": ["flag:mirage_island"],   # Mirage Island's grass (Wynaut)
}
LAND_NOTES = {
    "MAP_ROUTE130": "Land encounters are Mirage Island's grass, which only appears on rare days.",
    "MAP_ROUTE111": "The desert needs the Go-Goggles, from the rival after the Heat Badge.",
}

# ----------------------------------------------------------------- key items
KEY_ITEMS = {
    "mach_bike": "Cracked floors and steep sand slopes: Granite Cave, Sky Pillar, Mirage Tower, Safari Zone area 2.",
    "acro_bike": "Bunny hops and thin rails: Safari Zone area 3, Route 119 islands.",
    "devon_scope": "Reveals the invisible Kecleon on Routes 119 and 120 (and the one blocking the Fortree Gym).",
    "go_goggles": "Cross the Route 111 desert sandstorm (Desert Ruins, Mirage Tower in Emerald).",
    "basement_key": "Opens New Mauville (Voltorb, Electrode, Magnemite).",
    "storage_key": "Opens the Abandoned Ship's storage room (Scanner).",
    "scanner": "Return to Captain Stern for a Deep Sea Tooth or Scale.",
    "magma_emblem": "Emerald: opens the Magma Hideout in Jagged Pass.",
    "devon_goods": "Return to Devon in Rustboro; Mr. Briney then sails to Dewford.",
    "letter": "Deliver to Steven in Granite Cave.",
    "ss_ticket": "Board the S.S. Tidal (after the Hall of Fame).",
    "old_rod": "Fish: Old Rod encounters.",
    "good_rod": "Fish: Good Rod encounters.",
    "super_rod": "Fish: Super Rod encounters.",
    "coin_case": "Play the Mauville Game Corner.",
    "pokeblock_case": "Make and carry Pokéblocks (Beauty for Feebas, Safari Zone feeders).",
    "root_fossil": "Revive into Lileep at Devon Corp.",
    "claw_fossil": "Revive into Anorith at Devon Corp.",
    "eon_ticket": "Event item: ferry to Southern Island (Latias/Latios).",
    "aurora_ticket": "Event item: ferry to Birth Island (Deoxys).",
    "mystic_ticket": "Event item: ferry to Navel Rock (Lugia, Ho-Oh).",
    "old_sea_map": "Event item: ferry to Faraway Island (Mew).",
    "red_orb": "Plot item (Mt. Pyre).",
    "blue_orb": "Plot item (Mt. Pyre).",
    "wailmer_pail": "Water berry trees.",
    "itemfinder": "Finds hidden items.",
}

# ----------------------------------------------------------------- non-wild encounters
# Matched against the decomp scan by (map, species); `label` (a substring) picks one
# script when a map has several for the same species. The build fails on any gift,
# egg or static the scan finds that no entry here describes.
STARTER = {"id": "starter", "type": "starter", "location": "littleroot_town", "area_map": "MAP_ROUTE101", "location_override": "route_101",
           "choice_group": "starter", "species_options": STARTERS, "level": 5, "name": "Starter Pokémon",
           "notes": "Chosen from Professor Birch's bag on Route 101 (special ChooseStarter): Treecko, Torchic or Mudkip, Lv5."}

GIFTS = [
    {"map": "MAP_LAVARIDGE_TOWN", "species": "wynaut", "id": "wynaut_egg", "type": "egg", "level": 5, "name": "Wynaut Egg",
     "notes": "From the old lady by the Lavaridge hot springs if your party has room. Hatches at Lv5."},
    {"map": "MAP_RUSTBORO_CITY_DEVON_CORP_2F", "species": "lileep", "id": "fossil_root", "type": "fossil", "name": "Lileep (Root Fossil)",
     "choice_group": "desert_fossil", "requires": ["item:root_fossil"],
     "obtained_at": {"emerald": "mirage_tower", "ruby": "route_111", "sapphire": "route_111"},
     "notes": {"emerald": "Root Fossil picked at the top of Mirage Tower (Root OR Claw; the tower then collapses), revived at Devon Corp.",
               "ruby": "Root Fossil picked in the Route 111 desert (Root OR Claw), revived at Devon Corp."}},
    {"map": "MAP_RUSTBORO_CITY_DEVON_CORP_2F", "species": "anorith", "id": "fossil_claw", "type": "fossil", "name": "Anorith (Claw Fossil)",
     "choice_group": "desert_fossil", "requires": ["item:claw_fossil"],
     "obtained_at": {"emerald": "mirage_tower", "ruby": "route_111", "sapphire": "route_111"},
     "notes": {"emerald": "Claw Fossil picked at the top of Mirage Tower (Root OR Claw; the tower then collapses), revived at Devon Corp.",
               "ruby": "Claw Fossil picked in the Route 111 desert (Root OR Claw), revived at Devon Corp."}},
    {"map": "MAP_ROUTE119_WEATHER_INSTITUTE_2F", "species": "castform", "id": "castform", "type": "gift", "name": "Castform",
     "notes": "From a scientist after you drive Team {team} out of the Weather Institute."},
    {"map": "MAP_MOSSDEEP_CITY_STEVENS_HOUSE", "species": "beldum", "id": "beldum", "type": "gift", "name": "Beldum",
     "requires": ["flag:champion"],
     "notes": "Poké Ball left in Steven's house in Mossdeep after the Hall of Fame (MossdeepCity_StevensHouse: FLAG_SYS_GAME_CLEAR)."},
    {"map": "MAP_LITTLEROOT_TOWN_PROFESSOR_BIRCHS_LAB", "species": "chikorita", "id": "johto_starter_chikorita", "type": "gift",
     "name": "Chikorita (Johto starter)", "choice_group": "johto_starter", "requires": ["flag:hoenn_dex_complete"],
     "notes": "Emerald: after the National Dex upgrade, Birch offers one Johto starter once all 200 Hoenn species are caught (HasAllHoennMons). Lv5."},
    {"map": "MAP_LITTLEROOT_TOWN_PROFESSOR_BIRCHS_LAB", "species": "cyndaquil", "id": "johto_starter_cyndaquil", "type": "gift",
     "name": "Cyndaquil (Johto starter)", "choice_group": "johto_starter", "requires": ["flag:hoenn_dex_complete"],
     "notes": "Emerald: after the National Dex upgrade, Birch offers one Johto starter once all 200 Hoenn species are caught (HasAllHoennMons). Lv5."},
    {"map": "MAP_LITTLEROOT_TOWN_PROFESSOR_BIRCHS_LAB", "species": "totodile", "id": "johto_starter_totodile", "type": "gift",
     "name": "Totodile (Johto starter)", "choice_group": "johto_starter", "requires": ["flag:hoenn_dex_complete"],
     "notes": "Emerald: after the National Dex upgrade, Birch offers one Johto starter once all 200 Hoenn species are caught (HasAllHoennMons). Lv5."},
]

STATICS = [
    {"map": "MAP_ROUTE119", "species": "kecleon", "id": "kecleon_route_119", "name": "Kecleon (Route 119)", "requires": ["item:devon_scope"],
     "notes": "Invisible Kecleon blocking the path; the Devon Scope reveals it. Can be caught."},
    {"map": "MAP_ROUTE120", "species": "kecleon", "label": r"Steven|Route120_EventScript_15189D", "id": "kecleon_route_120_steven", "name": "Kecleon (Route 120 bridge)",
     "requires": [], "notes": "Steven shows you the Devon Scope on this Kecleon, then gives you the Scope. Can be caught."},
    {"map": "MAP_ROUTE120", "species": "kecleon", "id": "kecleon_route_120", "name": "Kecleon (Route 120)", "requires": ["item:devon_scope"],
     "notes": "Invisible Kecleon on Route 120; the Devon Scope reveals them. Can be caught."},
    {"map": "MAP_NEW_MAUVILLE_INSIDE", "species": "voltorb", "id": "voltorb_new_mauville", "name": "Voltorb (New Mauville, fake items)",
     "requires": [], "notes": "Item balls that are Voltorb. Each one is a separate battle."},
    {"map": "MAP_AQUA_HIDEOUT_B1F", "species": "electrode", "id": "electrode_hideout", "name": "Electrode (hideout, fake items)",
     "requires": [], "notes": "Item balls in the hideout's B1F that are Electrode. Each one is a separate battle."},
    {"map": "MAP_MAGMA_HIDEOUT_B1F", "species": "electrode", "id": "electrode_hideout", "name": "Electrode (hideout, fake items)",
     "requires": [], "notes": "Item balls in the hideout's B1F that are Electrode. Each one is a separate battle."},
    {"map": "MAP_BATTLE_FRONTIER_OUTSIDE_EAST", "species": "sudowoodo", "id": "sudowoodo", "name": "Sudowoodo (Battle Frontier)",
     "requires": ["item:wailmer_pail"], "notes": "The odd tree in the Battle Frontier; water it with the Wailmer Pail. Lv40."},
    {"map": "MAP_CAVE_OF_ORIGIN_B4F", "species": "groudon", "id": "groudon", "name": "Groudon", "legendary": True, "requires": [],
     "notes": "Ruby: awakened by the Red Orb, waiting at the bottom of the Cave of Origin. Lv45."},
    {"map": "MAP_CAVE_OF_ORIGIN_B4F", "species": "kyogre", "id": "kyogre", "name": "Kyogre", "legendary": True, "requires": [],
     "notes": "Sapphire: awakened by the Blue Orb, waiting at the bottom of the Cave of Origin. Lv45."},
    {"map": "MAP_TERRA_CAVE_END", "species": "groudon", "id": "groudon", "name": "Groudon", "legendary": True, "requires": [],
     "notes": "Emerald post-game: a man in the Weather Institute reports droughts; Terra Cave's entrance appears on the reported route."},
    {"map": "MAP_MARINE_CAVE_END", "species": "kyogre", "id": "kyogre", "name": "Kyogre", "legendary": True, "requires": [],
     "notes": "Emerald post-game: a man in the Weather Institute reports heavy rain; Marine Cave is under the reported route (Dive)."},
    {"map": "MAP_SKY_PILLAR_TOP", "species": "rayquaza", "id": "rayquaza", "name": "Rayquaza", "legendary": True, "requires": [],
     "notes": {"emerald": "Back at the top of Sky Pillar after it settles the Sootopolis crisis. Lv70.",
               "ruby": "Post-game, at the top of Sky Pillar (Mach Bike for the cracked floors). Lv70."}},
    {"map": "MAP_DESERT_RUINS", "species": "regirock", "id": "regirock", "name": "Regirock", "legendary": True, "requires": [],
     "notes": "Open the Desert Ruins by solving the Sealed Chamber, then use Rock Smash as the Braille says."},
    {"map": "MAP_ISLAND_CAVE", "species": "regice", "id": "regice", "name": "Regice", "legendary": True, "requires": [],
     "notes": "Island Cave (Route 105): wait two minutes in front of the Braille wall."},
    {"map": "MAP_ANCIENT_TOMB", "species": "registeel", "id": "registeel", "name": "Registeel", "legendary": True, "requires": [],
     "notes": "Ancient Tomb (Route 120): use Fly in the middle of the chamber."},
    {"map": "MAP_SOUTHERN_ISLAND_INTERIOR", "species": "latias", "id": "latias_southern_island", "name": "Latias (Southern Island)",
     "legendary": True, "event_only": True, "requires": [], "notes": "Needs the Eon Ticket event item."},
    {"map": "MAP_SOUTHERN_ISLAND_INTERIOR", "species": "latios", "id": "latios_southern_island", "name": "Latios (Southern Island)",
     "legendary": True, "event_only": True, "requires": [], "notes": "Needs the Eon Ticket event item."},
    {"map": "MAP_BIRTH_ISLAND_EXTERIOR", "species": "deoxys", "id": "deoxys", "name": "Deoxys", "legendary": True, "event_only": True,
     "requires": [], "notes": "Needs the Aurora Ticket event item."},
    {"map": "MAP_FARAWAY_ISLAND_INTERIOR", "species": "mew", "id": "mew", "name": "Mew", "legendary": True, "event_only": True,
     "requires": [], "notes": "Needs the Old Sea Map event item."},
    {"map": "MAP_NAVEL_ROCK_BOTTOM", "species": "lugia", "id": "lugia", "name": "Lugia", "legendary": True, "event_only": True,
     "requires": [], "notes": "Needs the MysticTicket event item."},
    {"map": "MAP_NAVEL_ROCK_TOP", "species": "ho_oh", "id": "ho_oh", "name": "Ho-Oh", "legendary": True, "event_only": True,
     "requires": [], "notes": "Needs the MysticTicket event item."},
]

ROAMER_NOTES = {
    "emerald": "After the Hall of Fame, the TV asks your favourite colour: red releases Latias, blue releases Latios (the other "
               "is the Southern Island event Pokémon). Lv40; roams Hoenn's routes and flees every turn.",
    "ruby": "Released after the Hall of Fame. Lv40; roams Hoenn's routes and flees every turn.",
}
TRADE_NOTES = "In-game trade: the received Pokémon keeps the level it has in the trade table (CreateInGameTradePokemon uses the level of the Pokémon you give)."

TEAM = {"ruby": "Magma", "sapphire": "Aqua", "emerald": "Aqua"}

# ----------------------------------------------------------------- tutors
TUTOR_NOTES = {}
FRONTIER_TUTOR_NOTES = ("Battle Frontier move tutor (Lounge 7): teaches for Battle Points, repeatable. "
                        "Cost in BP is in `cost`.")

# ----------------------------------------------------------------- bosses
# Player's starter -> trainer constant suffix. Rival trainers are named for the PLAYER's
# starter: TRAINER_MAY_ROUTE_103_MUDKIP has Treecko (the rival's pick when you take Mudkip).
# pokeruby numbers them instead: _1/_2/_3 = you chose Mudkip, _4.. Treecko, _7.. Torchic.
RS_RIVAL_INDEX = {"mudkip": 0, "treecko": 3, "torchic": 6}


def e_rival(stem):
    """Emerald rival battle: variants for Brendan as the player (his rival is May), then May (rival Brendan)."""
    out = []
    for player, rival in PLAYER_RIVAL:
        for st in STARTERS:
            out.append((st, player, f"TRAINER_{rival}_{stem}_{st.upper()}"))
    return out


def rs_rival(n):
    """pokeruby route rival battles, n = 1 (Route 103), 2 (Route 110), 3 (Route 119)."""
    out = []
    for player, rival in PLAYER_RIVAL:
        for st in STARTERS:
            out.append((st, player, f"TRAINER_{rival}_{RS_RIVAL_INDEX[st] + n}"))
    return out


def lilycove_rival():
    return [(st, player, f"TRAINER_{rival}_LILYCOVE_{st.upper()}") for player, rival in PLAYER_RIVAL for st in STARTERS]


# (id, name, kind, location, trainer constant or [(starter, player, const)], extra)
_GYMS = [
    ("roxanne", "Roxanne", "rustboro_city", "stone", 1),
    ("brawly", "Brawly", "dewford_town", "knuckle", 2),
    ("wattson", "Wattson", "mauville_city", "dynamo", 3),
    ("flannery", "Flannery", "lavaridge_town", "heat", 4),
    ("norman", "Norman", "petalburg_city", "balance", 5),
    ("winona", "Winona", "fortree_city", "feather", 6),
    ("tate_and_liza", "Tate & Liza", "mossdeep_city", "mind", 7),
]


def _gym(game):
    out = []
    for bid, name, loc, badge, n in _GYMS:
        const = f"TRAINER_{bid.upper()}" + ("_1" if game == "emerald" else "")
        out.append((bid, name, "gym_leader", loc, const, {"badge": badge, "gym": n}))
    if game == "emerald":
        out.append(("juan", "Juan", "gym_leader", "sootopolis_city", "TRAINER_JUAN_1", {"badge": "rain", "gym": 8}))
    else:
        out.append(("wallace", "Wallace", "gym_leader", "sootopolis_city", "TRAINER_WALLACE", {"badge": "rain", "gym": 8}))
    return {b[0]: b for b in out}


def bosses(game):
    """The boss list for one game, in progression order (the timeline places them)."""
    g = _gym(game)
    e4 = [("sidney", "Sidney", "elite_four", "ever_grande_city", "TRAINER_SIDNEY", {}),
          ("phoebe", "Phoebe", "elite_four", "ever_grande_city", "TRAINER_PHOEBE", {}),
          ("glacia", "Glacia", "elite_four", "ever_grande_city", "TRAINER_GLACIA", {}),
          ("drake", "Drake", "elite_four", "ever_grande_city", "TRAINER_DRAKE", {})]
    if game == "emerald":
        return [
            ("rival_route_103", "Rival (Route 103)", "rival", "route_103", e_rival("ROUTE_103"), {}),
            ("rival_rustboro", "Rival (Rustboro City)", "rival", "rustboro_city", e_rival("RUSTBORO"), {}),
            g["roxanne"], g["brawly"],
            ("wally_mauville", "Wally (Mauville City)", "rival", "mauville_city", "TRAINER_WALLY_MAUVILLE", {}),
            ("rival_route_110", "Rival (Route 110)", "rival", "route_110", e_rival("ROUTE_110"), {}),
            g["wattson"],
            ("tabitha_mt_chimney", "Tabitha (Mt. Chimney)", "evil_team", "mt_chimney", "TRAINER_TABITHA_MT_CHIMNEY", {}),
            ("maxie_mt_chimney", "Maxie (Mt. Chimney)", "evil_team", "mt_chimney", "TRAINER_MAXIE_MT_CHIMNEY", {}),
            g["flannery"], g["norman"],
            ("shelly_weather_institute", "Shelly (Weather Institute)", "evil_team", "route_119", "TRAINER_SHELLY_WEATHER_INSTITUTE", {}),
            ("rival_route_119", "Rival (Route 119)", "rival", "route_119", e_rival("ROUTE_119"), {}),
            g["winona"],
            ("rival_lilycove", "Rival (Lilycove City)", "rival", "lilycove_city", lilycove_rival(), {}),
            ("tabitha_magma_hideout", "Tabitha (Magma Hideout)", "evil_team", "magma_hideout", "TRAINER_TABITHA_MAGMA_HIDEOUT", {}),
            ("maxie_magma_hideout", "Maxie (Magma Hideout)", "evil_team", "magma_hideout", "TRAINER_MAXIE_MAGMA_HIDEOUT", {}),
            ("matt_aqua_hideout", "Matt (Aqua Hideout)", "evil_team", "aqua_hideout", "TRAINER_MATT", {}),
            g["tate_and_liza"],
            ("maxie_space_center", "Maxie (Space Center, with Tabitha)", "evil_team", "mossdeep_city", "TRAINER_MAXIE_MOSSDEEP", {}),
            ("tabitha_space_center", "Tabitha (Space Center, with Maxie)", "evil_team", "mossdeep_city", "TRAINER_TABITHA_MOSSDEEP", {}),
            ("shelly_seafloor_cavern", "Shelly (Seafloor Cavern)", "evil_team", "seafloor_cavern", "TRAINER_SHELLY_SEAFLOOR_CAVERN", {}),
            ("archie_seafloor_cavern", "Archie (Seafloor Cavern)", "evil_team", "seafloor_cavern", "TRAINER_ARCHIE", {}),
            g["juan"],
            ("wally_victory_road", "Wally (Victory Road)", "rival", "victory_road", "TRAINER_WALLY_VR_1", {}),
            *e4,
            ("champion", "Champion Wallace", "champion", "ever_grande_city", "TRAINER_WALLACE", {}),
            ("steven_meteor_falls", "Steven (Meteor Falls)", "champion", "meteor_falls", "TRAINER_STEVEN", {"optional": True, "postgame": True}),
        ]
    magma = game == "ruby"
    admin, leader = ("Tabitha", "Maxie") if magma else ("Matt", "Archie")
    admin2 = "Courtney" if magma else "Shelly"
    team_hideout = "Magma Hideout" if magma else "Aqua Hideout"
    return [
        ("rival_route_103", "Rival (Route 103)", "rival", "route_103", rs_rival(1), {}),
        g["roxanne"], g["brawly"],
        ("wally_mauville", "Wally (Mauville City)", "rival", "mauville_city", "TRAINER_WALLY_2", {}),
        ("rival_route_110", "Rival (Route 110)", "rival", "route_110", rs_rival(2), {}),
        g["wattson"],
        (f"{admin.lower()}_mt_chimney", f"{admin} (Mt. Chimney)", "evil_team", "mt_chimney", f"TRAINER_{admin.upper()}_2", {}),
        (f"{leader.lower()}_mt_chimney", f"{leader} (Mt. Chimney)", "evil_team", "mt_chimney", f"TRAINER_{leader.upper()}_3", {}),
        g["flannery"], g["norman"],
        (f"{admin2.lower()}_weather_institute", f"{admin2} (Weather Institute)", "evil_team", "route_119", f"TRAINER_{admin2.upper()}_1", {}),
        ("rival_route_119", "Rival (Route 119)", "rival", "route_119", rs_rival(3), {}),
        g["winona"],
        ("rival_lilycove", "Rival (Lilycove City)", "rival", "lilycove_city", lilycove_rival(), {}),
        (f"{admin.lower()}_hideout", f"{admin} ({team_hideout})", "evil_team", "team_hideout", f"TRAINER_{admin.upper()}_1", {}),
        g["tate_and_liza"],
        (f"{admin2.lower()}_seafloor_cavern", f"{admin2} (Seafloor Cavern)", "evil_team", "seafloor_cavern", f"TRAINER_{admin2.upper()}_2", {}),
        (f"{leader.lower()}_seafloor_cavern", f"{leader} (Seafloor Cavern)", "evil_team", "seafloor_cavern", f"TRAINER_{leader.upper()}_2", {}),
        g["wallace"],
        ("wally_victory_road", "Wally (Victory Road)", "rival", "victory_road", "TRAINER_WALLY_1", {}),
        *e4,
        ("champion", "Champion Steven", "champion", "ever_grande_city", "TRAINER_STEVEN", {}),
    ]


# Bosses that come after a later location's row than their own location's.
BOSS_AFTER = {
    "emerald": {
        "norman": "lavaridge_town",             # Norman takes challengers after four badges
        "tabitha_magma_hideout": "magma_hideout", "maxie_magma_hideout": "magma_hideout",
        "matt_aqua_hideout": "aqua_hideout",
        "tate_and_liza": "mossdeep_city", "maxie_space_center": "mossdeep_city", "tabitha_space_center": "mossdeep_city",
        "juan": "sky_pillar",                   # the gym opens once Rayquaza settles Sootopolis
        "wally_victory_road": "victory_road",
        "sidney": "victory_road", "phoebe": "victory_road", "glacia": "victory_road", "drake": "victory_road", "champion": "victory_road",
        "steven_meteor_falls": "artisan_cave",
        "shelly_weather_institute": "route_119", "rival_route_119": "route_119",
        "winona": "route_120",                  # the gym's Kecleon needs the Devon Scope (Route 120)
        "wattson": "mauville_city", "rival_route_110": "route_110",
    },
    "ruby": {
        "norman": "lavaridge_town", "winona": "route_120", "wallace": "cave_of_origin",
        "wally_victory_road": "victory_road",
        "sidney": "victory_road", "phoebe": "victory_road", "glacia": "victory_road", "drake": "victory_road", "champion": "victory_road",
    },
}
BOSS_AFTER["sapphire"] = BOSS_AFTER["ruby"]


# nuzlocke.app's boss ids (domtronn/nuzlocke.data routes/{em,ruby,saph}.txt), so its saves' boss wins import.
# Gyms are their badge number there. Bosses it doesn't list (Maxie at Mt. Chimney and Tabitha at the Space
# Center in Emerald, where it lists one fight) have none.
_NZ_COMMON = {"roxanne": "1", "brawly": "2", "wattson": "3", "flannery": "4", "norman": "5", "winona": "6",
              "tate_and_liza": "7", "wally_mauville": "w1", "wally_victory_road": "w2",
              "sidney": "e1", "phoebe": "e2", "glacia": "e3", "drake": "e4"}
_NZ_RS = {**_NZ_COMMON, "wallace": "8", "champion": "c", "rival_route_103": "r1", "rival_route_110": "r2",
          "rival_route_119": "r3", "rival_lilycove": "r4"}
NZSAV_BOSS = {
    "emerald": {**_NZ_COMMON, "juan": "8", "champion": "c1", "steven_meteor_falls": "c2",
                "rival_route_103": "r1", "rival_rustboro": "r2", "rival_route_110": "r3", "rival_route_119": "r4",
                "rival_lilycove": "r5", "tabitha_mt_chimney": "mt1", "shelly_weather_institute": "as1",
                "tabitha_magma_hideout": "mt2", "maxie_magma_hideout": "mtmax", "matt_aqua_hideout": "am1",
                "maxie_space_center": "mtmaxt", "shelly_seafloor_cavern": "as2", "archie_seafloor_cavern": "aqarc"},
    "ruby": {**_NZ_RS, "tabitha_mt_chimney": "ruby1", "maxie_mt_chimney": "max1", "courtney_weather_institute": "ruby2",
             "tabitha_hideout": "ruby3", "courtney_seafloor_cavern": "ruby4", "maxie_seafloor_cavern": "max2"},
    "sapphire": {**_NZ_RS, "matt_mt_chimney": "saph1", "archie_mt_chimney": "arc1", "shelly_weather_institute": "saph2",
                 "matt_hideout": "saph3", "shelly_seafloor_cavern": "saph4", "archie_seafloor_cavern": "arc2"},
}
