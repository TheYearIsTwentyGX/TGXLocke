"""Hand-curated Platinum facts the decomp does not state as data: story order, coarse gates, bosses.

Everything numeric (species, levels, rates, parties) comes from pret/pokeplatinum through
``platinum.py``. What is here is the progression a run follows, written the way the Hoenn and
Kanto builds write theirs:

- ``LOCATIONS`` lists places in story order. Each names the pokeplatinum ``locationName`` groups
  (``LocationNames_Text_<Group>``) it covers; small buildings with their own name fold into the
  town around them. A group a run never visits is listed in ``EXCLUDED_GROUPS``.
- Gates are coarse: a place needs the badge or HM the story needs to reach it the first time,
  and an area (a map) inside it adds what that floor needs. Source: Bulbapedia's walkthrough for
  human context; the map scripts for the HM gifts and field-move badges (``src/field_move_tasks.c``).
"""

REGION_NAMES = {"sinnoh": "Sinnoh", "battle_zone": "Battle Zone", "event": "Event"}

PLAYERS = [{"id": "lucas", "name": "Lucas", "gender": "male"}, {"id": "dawn", "name": "Dawn", "gender": "female"}]
STARTERS = ["turtwig", "chimchar", "piplup"]

# Platinum's gym order (Fantina is third, Maylene fourth).
BADGES = ["coal", "forest", "relic", "cobble", "fen", "mine", "icicle", "beacon"]
BADGE_LEADERS = ["roark", "gardenia", "fantina", "maylene", "wake", "byron", "candice", "volkner"]

# Field moves: the badge that allows each outside battle (src/field_move_tasks.c) and its HM.
FIELD_MOVES = ["rock_smash", "cut", "fly", "defog", "surf", "strength", "rock_climb", "waterfall"]
FIELD_MOVE_BADGE = {"rock_smash": "coal", "cut": "forest", "defog": "relic", "fly": "cobble", "surf": "fen",
                    "strength": "mine", "rock_climb": "icicle", "waterfall": "beacon"}
HM_FOR = {"cut": "hm01", "fly": "hm02", "surf": "hm03", "strength": "hm04", "defog": "hm05", "rock_smash": "hm06",
          "waterfall": "hm07", "rock_climb": "hm08"}

STORY_FLAGS = [
    {"id": "champion", "name": "Entered the Hall of Fame",
     "description": "Beat the Elite Four and Cynthia. Opens the Battle Zone (Fight Area, Survival Area, Resort Area) "
                    "once Professor Rowan has upgraded the Pokédex."},
    {"id": "national_dex", "name": "National Pokédex",
     "description": "Professor Oak upgrades the Pokédex after the Hall of Fame once all 210 Sinnoh Pokédex species are seen. "
                    "It turns on swarms, the dual-slot tables (a Gen 3 cartridge in the DS) and the Battle Zone ferry.",
     "implies": ["flag:champion"]},
    {"id": "event", "name": "Event item", "unobtainable": True,
     "description": "A Mystery Gift key item (Member Card, Oak's Letter, Azure Flute) that normal play cannot obtain."},
]

# Encounter methods and what each needs everywhere (rods are key items; surf is the field move).
METHOD_REQUIRES = {
    "land": [],
    "surf": ["field_move:surf"],
    "old_rod": ["item:old_rod"],
    "good_rod": ["item:good_rod"],
    "super_rod": ["item:super_rod"],
    "honey_tree": [],
}

# Honey trees: per-slot rates within a group (GetTreeEncounterSlot, src/overlay005/honey_tree.c).
HONEY_SLOT_RATES = [40, 20, 20, 10, 5, 5]
GREAT_MARSH_MAPS = [f"great_marsh_{i}" for i in range(1, 7)]
FEEBAS_MAP = "mt_coronet_b1f"  # MapHeader_HasFeebasTiles, src/map_header.c

# The base table is morning; day and night replace land slots 2 and 3 (src/wild_encounters.c).
TIME_SLOTS = (2, 3)
SWARM_SLOTS = (0, 1)
RADAR_SLOTS = (4, 5, 10, 11)
DUAL_SLOTS = (8, 9)
DUAL_SLOT_GAMES = ("ruby", "sapphire", "emerald", "firered", "leafgreen")

# Location ids are pokeplatinum's locationName groups in snake_case unless named here.
# (id, groups, region, requires, kind, extra); extra: postgame, area_requires {map: [...]}, name
# (default: the first group's name). A boss's "gym" names the map it is fought on.
B = lambda n: f"badge:{n}"  # noqa: E731
FM = lambda n: f"field_move:{n}"  # noqa: E731
BOSS = lambda n: f"boss:{n}"  # noqa: E731  beaten that boss: Team Galactic's story events

# Galactic gates, from the map scripts: the Route 205 grunts leave once Mars is beaten at Valley
# Windworks (valley_windworks_building: SetFlag FLAG_HIDE_ROUTE_205_SOUTH_GRUNTS); Cycling Road
# (Route 206) needs the Bicycle, which the Cycle Shop gives after Jupiter leaves the Eterna building;
# Spear Pillar opens after Galactic HQ, the Distortion World after Spear Pillar.
WINDWORKS = BOSS("mars_valley_windworks")

LOCATIONS = [
    ("twinleaf_town", ["TwinleafTown"], "sinnoh", [], "town", {}),
    ("route_201", ["Route201"], "sinnoh", [], "route", {}),
    ("lake_verity", ["VerityLakefront", "LakeVerity", "VerityCavern"], "sinnoh", [], "route",
     {"name": "Lake Verity", "area_requires": {"lake_verity_low_water": [B("mine")], "verity_cavern": [B("mine")]}}),
    ("sandgem_town", ["SandgemTown"], "sinnoh", [], "town", {}),
    ("route_202", ["Route202"], "sinnoh", [], "route", {}),
    ("jubilife_city", ["JubilifeCity", "JubilifeTV", "TrainersSchool", "PoketchCo", "GlobalTerminal"], "sinnoh", [], "city", {}),
    ("route_203", ["Route203"], "sinnoh", [], "route", {}),
    ("oreburgh_gate", ["OreburghGate"], "sinnoh", [], "cave", {"area_requires": {"oreburgh_gate_b1f": [FM("rock_smash")]}}),
    ("oreburgh_city", ["OreburghCity", "MiningMuseum"], "sinnoh", [], "city", {}),
    ("oreburgh_mine", ["OreburghMine"], "sinnoh", [], "cave", {}),
    ("route_204", ["Route204"], "sinnoh", [B("coal")], "route", {"area_requires": {"route_204_north": [FM("rock_smash")]}}),
    ("ravaged_path", ["RavagedPath"], "sinnoh", [B("coal"), FM("rock_smash")], "cave", {}),
    ("floaroma_town", ["FloaromaTown", "FlowerShop"], "sinnoh", [B("coal")], "town", {}),
    ("floaroma_meadow", ["FloaromaMeadow"], "sinnoh", [B("coal")], "route", {}),
    ("valley_windworks", ["ValleyWindworks"], "sinnoh", [B("coal")], "building", {}),
    ("route_205", ["Route205"], "sinnoh", [B("coal")], "route", {"area_requires": {"route_205_north": [WINDWORKS]}}),
    ("eterna_forest", ["EternaForest"], "sinnoh", [B("coal"), WINDWORKS], "forest", {}),
    ("eterna_city", ["EternaCity", "TeamGalacticEternaBuilding", "CycleShop"], "sinnoh", [B("coal"), WINDWORKS], "city", {}),
    ("old_chateau", ["OldChateau"], "sinnoh", [B("forest"), FM("cut")], "building", {}),
    ("route_211", ["Route211"], "sinnoh", [B("coal"), WINDWORKS], "route", {"area_requires": {"route_211_east": [FM("strength")]}}),
    ("route_206", ["Route206"], "sinnoh", [B("forest"), "item:bicycle"], "route", {}),
    ("wayward_cave", ["WaywardCave"], "sinnoh", [B("forest"), "item:bicycle"], "cave", {}),
    ("route_207", ["Route207"], "sinnoh", [B("forest"), "item:bicycle"], "route", {}),
    ("mt_coronet", ["MtCoronet"], "sinnoh", [B("forest")], "cave",
     {"area_requires": {"mt_coronet_b1f": [FM("surf")], "mt_coronet_1f_north_room_1": [FM("strength")],
                        "mt_coronet_1f_north_room_2": [FM("strength")], "mt_coronet_outside_north": [FM("strength")],
                        "mt_coronet_2f": [B("icicle")], "mt_coronet_3f": [B("icicle")], "mt_coronet_4f_rooms_1_and_2": [B("icicle")],
                        "mt_coronet_4f_room_3": [FM("rock_climb")], "mt_coronet_5f": [B("icicle")], "mt_coronet_6f": [B("icicle")],
                        "mt_coronet_outside_south": [B("icicle")]}}),
    ("route_208", ["Route208"], "sinnoh", [B("forest")], "route", {}),
    ("hearthome_city", ["HearthomeCity", "AmitySquare", "ContestHall", "PoffinHouse"], "sinnoh", [B("forest")], "city", {}),
    ("route_209", ["Route209"], "sinnoh", [B("relic")], "route", {}),
    ("solaceon_town", ["SolaceonTown", "PokemonDayCare"], "sinnoh", [B("relic")], "town", {}),
    ("solaceon_ruins", ["SolaceonRuins"], "sinnoh", [B("relic")], "cave", {}),
    ("route_210", ["Route210", "Cafe"], "sinnoh", [B("relic")], "route", {"area_requires": {"route_210_north": [B("fen"), "item:secretpotion"]}}),
    ("route_215", ["Route215"], "sinnoh", [B("relic")], "route", {}),
    ("veilstone_city", ["VeilstoneCity", "VeilstoneStore", "GameCorner"], "sinnoh", [B("relic")], "city", {}),
    ("route_214", ["Route214"], "sinnoh", [B("cobble")], "route", {}),
    ("maniac_tunnel", ["ManiacTunnel", "RuinManiacCave"], "sinnoh", [B("cobble")], "cave", {}),
    ("valor_lakefront", ["ValorLakefront", "Restaurant", "SeabreakPath"], "sinnoh", [B("cobble")], "route", {}),
    ("route_213", ["Route213", "GrandLake", "FootstepHouse"], "sinnoh", [B("cobble")], "route", {}),
    ("pastoria_city", ["PastoriaCity"], "sinnoh", [B("cobble")], "city", {}),
    ("great_marsh", ["GreatMarsh"], "sinnoh", [B("cobble")], "safari", {}),
    ("route_212", ["Route212", "PokemonMansion"], "sinnoh", [B("cobble")], "route", {}),
    ("trophy_garden", ["TrophyGarden"], "sinnoh", [B("cobble")], "route", {}),
    ("celestic_town", ["CelesticTown"], "sinnoh", [B("fen")], "town", {}),
    ("route_219", ["Route219"], "sinnoh", [B("fen"), FM("surf")], "sea", {}),
    ("route_220", ["Route220"], "sinnoh", [B("fen"), FM("surf")], "sea", {}),
    ("route_221", ["Route221"], "sinnoh", [B("fen"), FM("surf")], "route", {}),
    ("route_218", ["Route218"], "sinnoh", [B("fen")], "route", {}),
    ("canalave_city", ["CanalaveCity", "CanalaveLibrary"], "sinnoh", [B("fen")], "city", {}),
    ("iron_island", ["IronIsland"], "sinnoh", [B("mine")], "cave", {}),
    ("lake_valor", ["LakeValor", "ValorCavern"], "sinnoh", [B("mine")], "route", {}),
    ("fuego_ironworks", ["FuegoIronworks"], "sinnoh", [B("mine"), FM("surf")], "building", {}),
    ("route_216", ["Route216"], "sinnoh", [B("mine")], "route", {}),
    ("route_217", ["Route217"], "sinnoh", [B("mine")], "route", {}),
    ("acuity_lakefront", ["AcuityLakefront"], "sinnoh", [B("mine")], "route", {}),
    ("snowpoint_city", ["SnowpointCity"], "sinnoh", [B("mine")], "city", {}),
    ("lake_acuity", ["LakeAcuity", "AcuityCavern"], "sinnoh", [B("icicle")], "route", {}),
    ("galactic_hq", ["GalacticHQ"], "sinnoh", [B("icicle")], "building", {}),
    ("spear_pillar", ["SpearPillar"], "sinnoh", [B("icicle"), FM("strength"), BOSS("cyrus_galactic_hq")], "building", {}),
    ("distortion_world", ["DistortionWorld"], "sinnoh", [B("icicle"), BOSS("jupiter_spear_pillar")], "event", {}),
    ("route_222", ["Route222"], "sinnoh", [B("icicle")], "route", {}),
    ("sunyshore_city", ["SunyshoreCity", "SunyshoreMarket", "VistaLighthouse"], "sinnoh", [B("icicle")], "city", {}),
    ("route_223", ["Route223"], "sinnoh", [B("beacon"), FM("surf"), FM("waterfall")], "sea", {}),
    ("victory_road", ["VictoryRoad"], "sinnoh", [B("beacon"), FM("surf"), FM("waterfall")], "cave",
     {"area_requires": {"victory_road_1f_room_1": [FM("rock_smash"), FM("strength"), FM("rock_climb")],
                        "victory_road_1f_room_2": [FM("rock_smash"), FM("strength"), FM("rock_climb")],
                        "victory_road_1f_room_3": [FM("rock_smash"), FM("strength"), FM("rock_climb")],
                        "victory_road_b1f": [FM("rock_smash"), FM("strength"), FM("rock_climb")]}}),
    ("pokemon_league", ["PokemonLeague"], "sinnoh", [B("beacon"), FM("surf"), FM("waterfall")], "building", {}),
    # After the Hall of Fame.
    ("sendoff_spring", ["SpringPath", "SendoffSpring", "TurnbackCave"], "sinnoh", ["flag:champion", FM("rock_climb")], "cave",
     {"postgame": True, "name": "Sendoff Spring"}),
    ("snowpoint_temple", ["SnowpointTemple"], "sinnoh", ["flag:national_dex"], "cave", {"postgame": True}),
    ("route_224", ["Route224"], "sinnoh", ["flag:champion", FM("surf")], "route", {"postgame": True}),
    ("fight_area", ["FightArea", "BattleFrontier", "BattleTower", "BattleFactory", "BattleHall", "BattleCastle", "BattleArcade"],
     "battle_zone", ["flag:national_dex"], "city", {"postgame": True}),
    ("route_225", ["Route225"], "battle_zone", ["flag:national_dex"], "route", {"postgame": True}),
    ("route_226", ["Route226"], "battle_zone", ["flag:national_dex", FM("surf")], "route", {"postgame": True}),
    ("route_227", ["Route227"], "battle_zone", ["flag:national_dex", FM("rock_climb")], "route", {"postgame": True}),
    ("stark_mountain", ["StarkMountain"], "battle_zone", ["flag:national_dex", FM("rock_climb"), FM("strength")], "cave", {"postgame": True}),
    ("route_228", ["Route228"], "battle_zone", ["flag:national_dex", FM("rock_climb")], "route", {"postgame": True}),
    ("route_229", ["Route229"], "battle_zone", ["flag:national_dex", FM("rock_climb")], "route", {"postgame": True}),
    ("resort_area", ["ResortArea", "Villa"], "battle_zone", ["flag:national_dex"], "town", {"postgame": True}),
    ("route_230", ["Route230"], "battle_zone", ["flag:national_dex", FM("surf")], "sea", {"postgame": True}),
    ("survival_area", ["SurvivalArea", "Battleground"], "battle_zone", ["flag:national_dex"], "town", {"postgame": True}),
    ("fullmoon_island", ["FullmoonIsland"], "sinnoh", ["flag:champion"], "event", {"postgame": True}),
    ("iron_ruins", ["IronRuins", "IcebergRuins", "RockPeakRuins"], "sinnoh", ["flag:national_dex"], "event", {"postgame": True}),
    # Mystery Gift islands: the Member Card, Oak's Letter and Azure Flute were event-only.
    ("newmoon_island", ["NewmoonIsland"], "event", ["flag:event"], "event", {"postgame": True}),
    ("flower_paradise", ["FlowerParadise"], "event", ["flag:event"], "event", {"postgame": True}),
    ("hall_of_origin", ["HallOfOrigin"], "event", ["flag:event"], "event", {"postgame": True}),
]

# locationName groups no run visits as a place: link rooms, unused maps, event islands.
EXCLUDED_GROUPS = {"MysteryZone", "BattlePark", "ForeignBuilding",
                   "PalPark", "RotomsRoom"}

# Bosses in story order: (id, name, kind, location, trainer or [(starter, trainer)], extra).
# Barry's team follows the player's starter (pokeplatinum names each file by it: rival_route_201_chimchar
# is the Barry with Piplup a Chimchar player meets); the other player character never battles you.
def _barry(at):
    return [(s, f"rival_{at}_{s}") for s in STARTERS]


BOSSES = [
    ("rival_route_201", "Barry (Route 201)", "rival", "route_201", _barry("route_201"), {}),
    ("rival_route_203", "Barry (Route 203)", "rival", "route_203", _barry("route_203"), {}),
    ("roark", "Roark", "gym_leader", "oreburgh_city", "leader_roark", {"badge": "coal", "gym": "oreburgh_city_gym"}),
    ("mars_valley_windworks", "Commander Mars (Valley Windworks)", "evil_team", "valley_windworks", "commander_mars_valley_windworks", {}),
    ("gardenia", "Gardenia", "gym_leader", "eterna_city", "leader_gardenia", {"badge": "forest", "gym": "eterna_city_gym"}),
    ("jupiter_eterna", "Commander Jupiter (Eterna City)", "evil_team", "eterna_city", "commander_jupiter_team_galactic_eterna_building", {}),
    ("fantina", "Fantina", "gym_leader", "hearthome_city", "leader_fantina", {"badge": "relic", "gym": "hearthome_city_gym_leader_room"}),
    ("rival_route_209", "Barry (Route 209)", "rival", "route_209", _barry("route_209"), {}),
    ("maylene", "Maylene", "gym_leader", "veilstone_city", "leader_maylene", {"badge": "cobble", "gym": "veilstone_city_gym"}),
    ("rival_pastoria_city", "Barry (Pastoria City)", "rival", "pastoria_city", _barry("pastoria_city"), {}),
    ("wake", "Crasher Wake", "gym_leader", "pastoria_city", "leader_wake", {"badge": "fen", "gym": "pastoria_city_gym"}),
    ("cyrus_celestic", "Cyrus (Celestic Town)", "evil_team", "celestic_town", "galactic_boss_cyrus_celestic_town_ruins", {"gym": "celestic_town_cave"}),
    ("rival_canalave_city", "Barry (Canalave City)", "rival", "canalave_city", _barry("canalave_city"), {}),
    ("byron", "Byron", "gym_leader", "canalave_city", "leader_byron", {"badge": "mine", "gym": "canalave_city_gym"}),
    ("saturn_valor_cavern", "Commander Saturn (Lake Valor)", "evil_team", "lake_valor", "commander_saturn_valor_cavern", {"gym": "valor_cavern"}),
    ("mars_lake_verity", "Commander Mars (Lake Verity)", "evil_team", "lake_verity", "commander_mars_lake_verity", {}),
    ("candice", "Candice", "gym_leader", "snowpoint_city", "leader_candice", {"badge": "icicle", "gym": "snowpoint_city_gym"}),
    ("saturn_galactic_hq", "Commander Saturn (Galactic HQ)", "evil_team", "galactic_hq", "commander_saturn_galactic_hq", {}),
    ("cyrus_galactic_hq", "Cyrus (Galactic HQ)", "evil_team", "galactic_hq", "galactic_boss_cyrus_galactic_hq", {}),
    ("mars_spear_pillar", "Commander Mars (Spear Pillar)", "evil_team", "spear_pillar", "commander_mars_spear_pillar", {}),
    ("jupiter_spear_pillar", "Commander Jupiter (Spear Pillar)", "evil_team", "spear_pillar", "commander_jupiter_spear_pillar", {}),
    ("cyrus_distortion_world", "Cyrus (Distortion World)", "evil_team", "distortion_world", "galactic_boss_cyrus_distortion_world", {}),
    ("volkner", "Volkner", "gym_leader", "sunyshore_city", "leader_volkner", {"badge": "beacon", "gym": "sunyshore_city_gym_room_3"}),
    ("rival_pokemon_league", "Barry (Pokémon League)", "rival", "pokemon_league", _barry("pokemon_league"), {}),
    ("aaron", "Aaron", "elite_four", "pokemon_league", "elite_four_aaron", {"gym": "pokemon_league_aaron_room"}),
    ("bertha", "Bertha", "elite_four", "pokemon_league", "elite_four_bertha", {"gym": "pokemon_league_bertha_room"}),
    ("flint", "Flint", "elite_four", "pokemon_league", "elite_four_flint", {"gym": "pokemon_league_flint_room"}),
    ("lucian", "Lucian", "elite_four", "pokemon_league", "elite_four_lucian", {"gym": "pokemon_league_lucian_room"}),
    ("cynthia", "Cynthia", "champion", "pokemon_league", "champion_cynthia", {"gym": "pokemon_league_champion_room"}),
]

# Gifts and statics, matched against the map scripts by (map, species). Starter is separate.
STARTER = {"id": "starter", "name": "Starter Pokémon", "location": "route_201", "area": "route_201", "level": 5,
           "choice_group": "starter",
           "notes": "Professor Rowan's briefcase at Route 201 (Lake Verity's edge): Turtwig, Chimchar or Piplup at Lv5."}
GIFTS = [
    {"id": "gift_togepi_egg", "type": "gift_egg", "name": "Togepi Egg", "map": "eterna_city", "species": "togepi",
     "level": 1, "notes": "Cynthia gives the Egg in Eterna City after Gardenia; it hatches at Lv1."},
    {"id": "gift_eevee", "type": "gift", "name": "Eevee", "map": "hearthome_city_northwest_house", "species": "eevee",
     "notes": "Bebe in Hearthome City (next to the Pokémon Center) gives an Eevee once you have the Pokédex."},
    {"id": "gift_porygon", "type": "gift", "name": "Porygon", "map": "veilstone_city_northeast_house", "species": "porygon",
     "requires": ["flag:national_dex"], "notes": "A scientist in Veilstone City gives a Porygon once you have the National Pokédex."},
    {"id": "gift_riolu_egg", "type": "gift_egg", "name": "Riolu Egg", "map": "iron_island_b2f_left_room", "species": "riolu",
     "level": 1, "notes": "Riley gives the Egg after the Iron Island tag battle; it hatches at Lv1."},
]
STATICS = [
    {"id": "static_drifloon", "name": "Drifloon", "map": "valley_windworks_outside", "species": "drifloon",
     "notes": "Appears at the Valley Windworks gate on Fridays once Team Galactic is gone."},
    {"id": "static_spiritomb", "name": "Spiritomb", "map": "route_209", "species": "spiritomb",
     "requires": ["flag:national_dex"], "notes": "The Hallowed Tower on Route 209, after the Odd Keystone is placed and 32 people "
                                                  "are greeted in the Underground."},
    {"id": "static_dialga", "name": "Dialga", "map": "spear_pillar_dialga", "species": "dialga", "legendary": True,
     "requires": ["flag:champion"], "notes": "Spear Pillar after the Hall of Fame, with the Adamant Orb."},
    {"id": "static_palkia", "name": "Palkia", "map": "spear_pillar_palkia", "species": "palkia", "legendary": True,
     "requires": ["flag:champion"], "notes": "Spear Pillar after the Hall of Fame, with the Lustrous Orb."},
    {"id": "static_heatran", "name": "Heatran", "map": "stark_mountain_room_3", "species": "heatran", "legendary": True,
     "requires": ["flag:national_dex"], "notes": "Stark Mountain's innermost room, after Buck returns to the Battleground."},
    {"id": "static_rotom", "name": "Rotom", "map": "old_chateau_back_middle_west_room", "species": "rotom",
     "requires": ["flag:national_dex"], "notes": "The TV in the Old Chateau, at night, after the National Pokédex."},
    {"id": "static_azelf", "name": "Azelf", "map": "valor_cavern", "species": "azelf", "legendary": True,
     "requires": [BOSS("cyrus_distortion_world")], "notes": "Valor Cavern at Lake Valor, after the Distortion World."},
    {"id": "static_uxie", "name": "Uxie", "map": "acuity_cavern", "species": "uxie", "legendary": True,
     "requires": [BOSS("cyrus_distortion_world")], "notes": "Acuity Cavern at Lake Acuity, after the Distortion World."},
    {"id": "static_giratina_turnback", "name": "Giratina (Turnback Cave)", "map": "turnback_cave_giratina_room", "species": "giratina",
     "legendary": True, "notes": "Only if Giratina fainted or fled in the Distortion World: it returns here after the Hall of Fame."},
    {"id": "static_regigigas", "name": "Regigigas", "map": "snowpoint_temple_b5f", "species": "regigigas", "legendary": True,
     "requires": ["flag:national_dex"], "notes": "Snowpoint Temple's lowest floor, with Regirock, Regice and Registeel in the party."},
    {"id": "static_registeel", "name": "Registeel", "map": "iron_ruins", "species": "registeel", "legendary": True,
     "notes": "Iron Ruins (Route 228 side of Iron Island), opened by Regigigas in the party."},
    {"id": "static_regice", "name": "Regice", "map": "iceberg_ruins", "species": "regice", "legendary": True,
     "notes": "Iceberg Ruins on Route 217, opened by Regigigas in the party."},
    {"id": "static_regirock", "name": "Regirock", "map": "rock_peak_ruins", "species": "regirock", "legendary": True,
     "notes": "Rock Peak Ruins on Route 228, opened by Regigigas in the party."},
    {"id": "static_giratina", "name": "Giratina (Origin Forme)", "map": "distortion_world_giratina_room", "species": "giratina",
     "legendary": True, "notes": "The Distortion World before Cyrus; if it faints, it returns after the Hall of Fame at Turnback Cave."},
    {"id": "static_darkrai", "name": "Darkrai", "map": "newmoon_island_forest", "species": "darkrai", "legendary": True, "event_only": True,
     "notes": "Newmoon Island, reached with the Member Card from a Mystery Gift event."},
    {"id": "static_shaymin", "name": "Shaymin", "map": "flower_paradise", "species": "shaymin", "legendary": True, "event_only": True,
     "notes": "Flower Paradise, opened by Oak's Letter from a Mystery Gift event."},
    {"id": "static_arceus", "name": "Arceus", "map": "hall_of_origin", "species": "arceus", "legendary": True, "event_only": True,
     "notes": "The Hall of Origin, reached with the Azure Flute from an event."},
]

# Roamers (src/roaming_pokemon.c RoamingPokemon_ActivateSlot gives species and level; the routes are
# its RI_* map table). Darkrai's slot is a Diamond and Pearl leftover that Platinum never activates.
ROAMERS = [
    {"id": "roamer_mesprit", "name": "Roaming Mesprit", "slot": "ROAMING_SLOT_MESPRIT", "requires": [BOSS("cyrus_distortion_world")],
     "notes": "Starts roaming after the Distortion World, once you meet it at Lake Verity's Verity Cavern."},
    {"id": "roamer_cresselia", "name": "Roaming Cresselia", "slot": "ROAMING_SLOT_CRESSELIA", "requires": ["flag:champion"],
     "notes": "Flees Fullmoon Island after you find it there (post-game, Canalave's sailor) and roams Sinnoh."},
    {"id": "roamer_articuno", "name": "Roaming Articuno", "slot": "ROAMING_SLOT_ARTICUNO", "requires": ["flag:national_dex"],
     "notes": "Professor Oak in Eterna City releases the Kanto birds after the National Pokédex."},
    {"id": "roamer_zapdos", "name": "Roaming Zapdos", "slot": "ROAMING_SLOT_ZAPDOS", "requires": ["flag:national_dex"],
     "notes": "Professor Oak in Eterna City releases the Kanto birds after the National Pokédex."},
    {"id": "roamer_moltres", "name": "Roaming Moltres", "slot": "ROAMING_SLOT_MOLTRES", "requires": ["flag:national_dex"],
     "notes": "Professor Oak in Eterna City releases the Kanto birds after the National Pokédex."},
]

# Fossils, revived in Oreburgh's Mining Museum at Lv20 (mining_museum: GivePokemon ..., 20) once the
# Explorer Kit opens the Underground. src/underground/mining.c sMiningTreasures: before the National
# Pokédex only the Skull (odd trainer ID) or Armor (even) Fossil turns up; after it, the Kanto and
# Hoenn fossils too.
FOSSILS = [  # (item, species, needs the National Pokédex, note)
    ("skull_fossil", "cranidos", False, "Only with an odd trainer ID (the Armor Fossil with an even one)."),
    ("armor_fossil", "shieldon", False, "Only with an even trainer ID (the Skull Fossil with an odd one)."),
    ("old_amber", "aerodactyl", True, ""),
    ("helix_fossil", "omanyte", True, ""),
    ("dome_fossil", "kabuto", True, ""),
    ("root_fossil", "lileep", True, ""),
    ("claw_fossil", "anorith", True, ""),
]

# Key items that open encounter methods or places (items.json `unlocks`).
KEY_ITEMS = {"old_rod": "method:old_rod", "good_rod": "method:good_rod", "super_rod": "method:super_rod",
             "poke_radar": "condition:radar", "bicycle": "travel", "secretpotion": "place:route_210_north"}

# NPC gifts of key items and HMs found in the map scripts (item balls are read from visible_items.s).
ITEM_GIFTS = [  # (item, map, giver): the hint reads "Received <item> from <giver>"
    ("hm06", "oreburgh_gate_1f", "a Hiker"),
    ("hm01", "eterna_city", "Cynthia"),
    ("bicycle", "eterna_city", "the Cycle Shop owner"),
    ("hm03", "celestic_town", "Cynthia's grandmother"),
    ("hm04", "iron_island", "Riley"),
    ("hm07", "sunyshore_city", "Jasmine"),
    ("old_rod", "route_218_gate_to_jubilife_city", "a Fisherman"),
    ("good_rod", "route_209", "a Fisherman"),
    ("super_rod", "fight_area", "a Fisherman"),
    ("poke_radar", "sandgem_town_pokemon_research_lab", "Professor Rowan"),
    ("secretpotion", "valor_lakefront", "Cynthia"),
]
ITEM_GIFT_REQUIRES = {"bicycle": [BOSS("jupiter_eterna")], "hm02": [B("cobble")], "poke_radar": ["flag:national_dex"], "hm07": [B("beacon")], "hm03": [B("fen")], "hm04": [B("mine")],
                      "hm01": [B("forest")], "secretpotion": [B("fen")], "super_rod": ["flag:national_dex"]}

# Where the timeline puts each boss when it is not right after its own location.
BOSS_AFTER = {"mars_lake_verity": "lake_valor"}  # Lake Verity is first visited at the start

# Move tutors: where each TUTOR_LOCATION_* menu opens (ShowMoveTutorMoveSelectionMenu in the map scripts).
TUTOR_MAPS = {"TUTOR_LOCATION_ROUTE_212": "route_212_house", "TUTOR_LOCATION_SURVIVAL_AREA": "survival_area_north_house",
              "TUTOR_LOCATION_SNOWPOINT_CITY": "snowpoint_city_east_house"}
ULTIMATE_NOTE = "The Route 228 cabin teaches it to a fully evolved starter with maximum friendship."
GAME_CORNER_PRIZE_MAP = "veilstone_city_prize_exchange"
