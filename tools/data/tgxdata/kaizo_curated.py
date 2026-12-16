"""Hand-written Emerald Kaizo knowledge: what the recompiled tree cannot say by itself.

The tree gives every number. This file gives the boss list (which battles are bosses, their
order and nuzlocke.app ids), the gifts and statics the hack changed (so ``build_special`` can
describe them), and the names the game prints the same for several moves.
"""

from collections import OrderedDict

from .hoenn_curated import PLAYER_RIVAL, STARTERS

NAME = "Pokémon Emerald Kaizo"
STATUS = "complete"
VERSION = "1.1"
AUTHOR = "SinisterHoodedFigure"
THREAD = "https://www.pokecommunity.com/threads/pokemon-emerald-kaizo.395830/"

# ---------------------------------------------------------------------------------------------- moves

TYPE_NAMES = {"bug": "Bug", "dark": "Dark", "dragon": "Dragon", "electric": "Electric", "fighting": "Fighting", "fire": "Fire",
              "flying": "Flying", "ghost": "Ghost", "grass": "Grass", "ground": "Ground", "ice": "Ice", "poison": "Poison",
              "psychic": "Psychic", "rock": "Rock", "steel": "Steel", "water": "Water"}


def move_name(mid, printed):
    """The game prints "Hidden Power" and "Weather Ball" for each typed copy; the type tells them apart here."""
    for stem, label in (("hidden_power_", "Hidden Power"), ("weather_ball_", "Weather Ball")):
        if mid.startswith(stem) and mid[len(stem):] in TYPE_NAMES:
            return f"{label} ({TYPE_NAMES[mid[len(stem):]]})"
    return printed


# ---------------------------------------------------------------------------------------------- gifts and statics

GIFTS = [
    {"map": "MAP_MOSSDEEP_CITY_STEVENS_HOUSE", "species": "jirachi", "id": "jirachi", "type": "gift", "name": "Jirachi",
     "requires": ["flag:champion"],
     "notes": "Kaizo: the Poké Ball Steven leaves in his Mossdeep house after the Hall of Fame holds Jirachi instead of Beldum "
              "(MossdeepCity_StevensHouse_EventScript_GiveJirachi)."},
]

STATICS = [
    {"map": "MAP_AQUA_HIDEOUT_B1F", "species": "celebi", "id": "celebi_aqua_hideout", "name": "Celebi (Aqua Hideout)", "legendary": True,
     "requires": [], "notes": "Kaizo: one of the hideout's fake item balls is a level 100 Celebi. One battle; it does not come back."},
    {"map": "MAP_AQUA_HIDEOUT_B1F", "species": "mewtwo", "id": "mewtwo_aqua_hideout", "name": "Mewtwo (Aqua Hideout)", "legendary": True,
     "requires": [], "notes": "Kaizo: the other fake item ball is a level 100 Mewtwo. One battle; it does not come back."},
    {"map": "MAP_NEW_MAUVILLE_INSIDE", "species": "entei", "id": "entei_new_mauville", "name": "Entei (New Mauville)", "legendary": True,
     "requires": [], "notes": "Kaizo: New Mauville's fake item balls are the three legendary beasts at level 100. One battle each."},
    {"map": "MAP_NEW_MAUVILLE_INSIDE", "species": "raikou", "id": "raikou_new_mauville", "name": "Raikou (New Mauville)", "legendary": True,
     "requires": [], "notes": "Kaizo: New Mauville's fake item balls are the three legendary beasts at level 100. One battle each."},
    {"map": "MAP_NEW_MAUVILLE_INSIDE", "species": "suicune", "id": "suicune_new_mauville", "name": "Suicune (New Mauville)", "legendary": True,
     "requires": [], "notes": "Kaizo: New Mauville's fake item balls are the three legendary beasts at level 100. One battle each."},
    # The same objects again elsewhere. Each copy shares its hide flag with the original, so the
    # legendary is one battle in all: whichever copy is met first, the others vanish.
    {"map": "MAP_SAFARI_ZONE_SOUTHEAST", "species": "celebi", "id": "celebi_safari_zone", "name": "Celebi (Safari Zone)", "legendary": True,
     "requires": [], "notes": "Kaizo: the same level 100 Celebi as the Aqua Hideout's (one flag): battling either removes both."},
    {"map": "MAP_DESERT_UNDERPASS", "species": "mewtwo", "id": "mewtwo_desert_underpass", "name": "Mewtwo (Desert Underpass)", "legendary": True,
     "requires": [], "notes": "Kaizo: the same level 100 Mewtwo as the Aqua Hideout's (one flag): battling either removes both."},
    {"map": "MAP_MAGMA_HIDEOUT_3F_2R", "species": "entei", "id": "entei_magma_hideout", "name": "Entei (Magma Hideout)", "legendary": True,
     "requires": [], "notes": "Kaizo: the same level 100 Entei as New Mauville's (one flag): battling either removes both."},
    {"map": "MAP_BATTLE_FRONTIER_OUTSIDE_WEST", "species": "suicune", "id": "suicune_battle_frontier", "name": "Suicune (Battle Frontier)",
     "legendary": True, "requires": [],
     "notes": "Kaizo: the same level 100 Suicune as New Mauville's (one flag): battling either removes both."},
]

# Emerald cut Cave of Origin to 1F -> B1F and left Ruby and Sapphire's three floors between them
# unused. The hack links them again (1F -> map 1 -> map 2 -> map 3 -> B1F) and gives them wild
# tables, so they are areas here, named by floor as the hack's encounter sheet names them.
REUSED_MAPS = {
    "MAP_CAVE_OF_ORIGIN_UNUSED_RUBY_SAPPHIRE_MAP1": "Cave Of Origin B1F",
    "MAP_CAVE_OF_ORIGIN_UNUSED_RUBY_SAPPHIRE_MAP2": "Cave Of Origin B2F",
    "MAP_CAVE_OF_ORIGIN_UNUSED_RUBY_SAPPHIRE_MAP3": "Cave Of Origin B3F",
    "MAP_CAVE_OF_ORIGIN_B1F": "Cave Of Origin B4F",
}

# Tables where the hack's encounter sheet (the wild-tables spreadsheet that the ROM dump and
# nuzlocke.app both copy) disagrees with the game's data. The build keeps the game's table and says
# so in the method's notes; kaizo_xcheck checks that these, and only these, differ.
SHEET_DIFFERS = {
    ("petalburg_city", "super_rod"): "The hack's encounter sheet has Whiscash here in place of Seaking. The rates and "
                                     "levels shown are the game's.",
    ("route104", "super_rod"): "The hack's encounter sheet has Golduck, Whiscash and Seaking here. The game's table is "
                               "Magikarp and Gyarados, at level 65.",
    ("route106", "good_rod"): "The hack's encounter sheet has Shellder at 60% and Spheal at 20%. The rates shown are "
                              "the game's.",
    ("route106", "super_rod"): "The hack's encounter sheet has Cloyster at 15% and Sealeo at 5%, and no Dewgong. The "
                               "rates shown are the game's.",
    ("route120", "surf"): "The hack's encounter sheet has Crawdaunt at 1% in place of Golduck. The rates shown are the "
                          "game's.",
    ("route122", "super_rod"): "The hack's encounter sheet gives level 65. The game's table is level 50.",
    ("cave_of_origin_unused_ruby_sapphire_map2", "land"): "The hack's encounter sheet has only Duskull here, at levels "
                                                          "5 to 66. The rates and levels shown are the game's.",
    ("sky_pillar_5f", "land"): "The hack's encounter sheet gives Xatu level 16. The game's table is level 36.",
}

# Trainers whose script the scan finds on a map where no object can start it: the hack hides
# Route 106's Douglas and Kyla for good (FLAG_HIDE_MT_CHIMNEY_TEAM_MAGMA), and their trainer slots
# became May's Rustboro battles.
UNREACHABLE = {("TRAINER_MAY_RUSTBORO_TREECKO", "MAP_ROUTE106"), ("TRAINER_MAY_RUSTBORO_TORCHIC", "MAP_ROUTE106")}

# ---------------------------------------------------------------------------------------------- bosses


def rival(stem):
    """Emerald's rival battle: variants for Brendan as the player (his rival is May), then May (rival Brendan)."""
    return [(st, player, f"TRAINER_{r}_{stem}_{st.upper()}") for player, r in PLAYER_RIVAL for st in STARTERS]


ADDED = "A battle the hack adds, not a rival: filed with the rivals here, as the data has no other kind for it."
TRICK_HOUSE_6 = "Optional: the Trick House's sixth puzzle (seven badges) holds three level 100 trainers. Not a level cap."
TRICK_HOUSE_8 = "Optional: the Trick House's last puzzle (after the Champion) holds three level 100 trainers."

# (id, name, kind, location, trainer constant or [(starter, player, const)], extra)
BOSSES = [
    ("rival_route_103", "Rival (Route 103)", "rival", "route_103", rival("ROUTE_103"), {}),
    ("red_route_104", "Red (Route 104)", "rival", "route_104", "TRAINER_RED_ROUTE_104", {"notes": ADDED}),
    ("rival_rustboro", "Rival (Rustboro City)", "rival", "rustboro_city", rival("RUSTBORO"),
     {"optional": True, "notes": "Optional in nuzlocke.app's Emerald Kaizo list."}),
    ("roxanne", "Roxanne", "gym_leader", "rustboro_city", "TRAINER_ROXANNE_1", {"badge": "stone", "gym": 1}),
    ("brawly", "Brawly", "gym_leader", "dewford_town", "TRAINER_BRAWLY_1", {"badge": "knuckle", "gym": 2}),
    ("wally_mauville", "Wally (Mauville City)", "rival", "mauville_city", "TRAINER_WALLY_MAUVILLE",
     {"optional": True, "notes": "Wally's Ralts is level 70 but knows no attacking move (Pain Split, Teleport, Encore, "
                                  "Will-O-Wisp). Not a level cap."}),
    ("rival_route_110", "Rival (Route 110)", "rival", "route_110", rival("ROUTE_110"), {}),
    ("wattson", "Wattson", "gym_leader", "mauville_city", "TRAINER_WATTSON_1", {"badge": "dynamo", "gym": 3}),
    ("red_route_113", "Red (Route 113)", "rival", "route_113", "TRAINER_RED_ROUTE_113", {"notes": ADDED}),
    ("tabitha_mt_chimney", "Tabitha (Mt. Chimney)", "evil_team", "mt_chimney", "TRAINER_TABITHA_MT_CHIMNEY", {}),
    ("maxie_mt_chimney", "Maxie (Mt. Chimney)", "evil_team", "mt_chimney", "TRAINER_MAXIE_MT_CHIMNEY", {}),
    ("flannery", "Flannery", "gym_leader", "lavaridge_town", "TRAINER_FLANNERY_1", {"badge": "heat", "gym": 4}),
    ("norman", "Norman", "gym_leader", "petalburg_city", "TRAINER_NORMAN_1", {"badge": "balance", "gym": 5}),
    ("shelly_weather_institute", "Shelly (Weather Institute)", "evil_team", "route_119", "TRAINER_SHELLY_WEATHER_INSTITUTE", {}),
    ("rival_route_119", "Rival (Route 119)", "rival", "route_119", rival("ROUTE_119"), {}),
    ("winona", "Winona", "gym_leader", "fortree_city", "TRAINER_WINONA_1", {"badge": "feather", "gym": 6}),
    ("rival_lilycove", "Rival (Lilycove City)", "rival", "lilycove_city",
     [(st, player, f"TRAINER_{r}_LILYCOVE_{st.upper()}") for player, r in PLAYER_RIVAL for st in STARTERS], {}),
    ("matt_mt_pyre", "Matt (Mt. Pyre)", "evil_team", "mt_pyre", "TRAINER_MATT_MT_PYRE", {}),
    ("courtney_magma_hideout", "Courtney (Magma Hideout)", "evil_team", "magma_hideout", "TRAINER_COURTNEY_MAGMA_HIDEOUT", {}),
    ("maxie_magma_hideout", "Maxie (Magma Hideout)", "evil_team", "magma_hideout", "TRAINER_MAXIE_MAGMA_HIDEOUT", {}),
    ("matt_aqua_hideout", "Matt (Aqua Hideout)", "evil_team", "aqua_hideout", "TRAINER_MATT", {}),
    ("tate_and_liza", "Tate & Liza", "gym_leader", "mossdeep_city", "TRAINER_TATE_AND_LIZA_1", {"badge": "mind", "gym": 7}),
    ("red_trick_house", "Red (Trick House)", "rival", "route_110", "TRAINER_RED_TRICK_HOUSE", {"optional": True, "notes": TRICK_HOUSE_6}),
    ("brendan_trick_house", "Brendan (Trick House)", "rival", "route_110", "TRAINER_BRENDAN_TRICK_HOUSE", {"optional": True, "notes": TRICK_HOUSE_6}),
    ("may_trick_house", "May (Trick House)", "rival", "route_110", "TRAINER_MAY_TRICK_HOUSE", {"optional": True, "notes": TRICK_HOUSE_6}),
    ("courtney_space_center", "Courtney (Space Center)", "evil_team", "mossdeep_city", "TRAINER_COURTNEY_SPACE_CENTER", {}),
    ("maxie_space_center", "Maxie (Space Center, with Tabitha)", "evil_team", "mossdeep_city", "TRAINER_MAXIE_MOSSDEEP", {}),
    ("tabitha_space_center", "Tabitha (Space Center, with Maxie)", "evil_team", "mossdeep_city", "TRAINER_TABITHA_MOSSDEEP", {}),
    ("shelly_seafloor_cavern", "Shelly (Seafloor Cavern)", "evil_team", "seafloor_cavern", "TRAINER_SHELLY_SEAFLOOR_CAVERN", {}),
    ("archie_seafloor_cavern", "Archie (Seafloor Cavern)", "evil_team", "seafloor_cavern", "TRAINER_ARCHIE", {}),
    ("wallace_sootopolis_gym", "Wallace (Sootopolis Gym)", "gym_leader", "sootopolis_city", "TRAINER_WALLACE",
     {"gym": 8, "notes": "Kaizo: Wallace waits in the gym's basement, fought before Juan. No badge of his own."}),
    ("juan", "Juan", "gym_leader", "sootopolis_city", "TRAINER_JUAN_1", {"badge": "rain", "gym": 8}),
    ("wally_victory_road", "Wally (Victory Road)", "rival", "victory_road", "TRAINER_WALLY_VR_1", {}),
    ("red_victory_road", "Red (Victory Road)", "rival", "victory_road", "TRAINER_RED_VICTORY_ROAD", {"optional": True, "notes": ADDED}),
    ("vito_victory_road", "Vito (Victory Road)", "rival", "victory_road", "TRAINER_VITO", {"optional": True, "notes": ADDED}),
    ("sidney", "Sidney", "elite_four", "ever_grande_city", "TRAINER_SIDNEY", {}),
    ("phoebe", "Phoebe", "elite_four", "ever_grande_city", "TRAINER_PHOEBE", {}),
    ("glacia", "Glacia", "elite_four", "ever_grande_city", "TRAINER_GLACIA", {}),
    ("drake", "Drake", "elite_four", "ever_grande_city", "TRAINER_DRAKE", {}),
    ("champion", "Champion Steven", "champion", "ever_grande_city", "TRAINER_STEVEN_CHAMPION", {}),
    ("steven_trick_house", "Steven (Trick House)", "rival", "route_110", "TRAINER_STEVEN_TRICK_HOUSE",
     {"optional": True, "postgame": True, "notes": TRICK_HOUSE_8}),
    ("wallace_trick_house", "Wallace (Trick House)", "rival", "route_110", "TRAINER_WALLACE_TRICK_HOUSE",
     {"optional": True, "postgame": True, "notes": TRICK_HOUSE_8}),
    ("vito_trick_house", "Vito (Trick House)", "rival", "route_110", "TRAINER_VITO_TRICK_HOUSE",
     {"optional": True, "postgame": True, "notes": TRICK_HOUSE_8}),
    ("maxie_terra_cave", "Maxie (Terra Cave)", "evil_team", "terra_cave", "TRAINER_MAXIE_TERRA_CAVE", {"optional": True, "postgame": True}),
    ("archie_marine_cave", "Archie (Marine Cave)", "evil_team", "marine_cave", "TRAINER_ARCHIE_MARINE_CAVE", {"optional": True, "postgame": True}),
    ("shf_meteor_falls", "SHF (Meteor Falls)", "champion", "meteor_falls", "TRAINER_SHF",
     {"optional": True, "postgame": True,
      "notes": "The hack's superboss, named for its author, in Steven's cave in Meteor Falls (where Emerald has Steven). "
               "Added in 1.1: its team is from the game's data alone, as no guide lists it yet."}),
]

# nuzlocke.app's emkaizo ids (leagues/emkaizo.txt). Rival ids there are split by the rival's
# character (b0 Brendan, r0 May); the boss carries the May id and the import maps bN onto rN.
NZSAV = {
    "red_route_104": "red1", "rival_rustboro": "r0", "roxanne": "1", "brawly": "2", "wally_mauville": "w1", "wattson": "3",
    "rival_route_110": "r1", "red_route_113": "red2", "tabitha_mt_chimney": "mt1", "maxie_mt_chimney": "mtmax1",
    "flannery": "4", "norman": "5", "shelly_weather_institute": "as1", "rival_route_119": "r2", "winona": "6",
    "rival_lilycove": "r3", "matt_mt_pyre": "am1", "courtney_magma_hideout": "mc1", "maxie_magma_hideout": "mtmax2",
    "matt_aqua_hideout": "am2", "tate_and_liza": "7", "courtney_space_center": "mc2", "maxie_space_center": "mtmax3",
    "shelly_seafloor_cavern": "as2", "archie_seafloor_cavern": "aqarc", "wallace_sootopolis_gym": "8a", "juan": "8b",
    "wally_victory_road": "w2", "sidney": "e1", "phoebe": "e2", "glacia": "e3", "drake": "e4", "champion": "c",
}

# Bosses that come after a later location's row than their own location's (as Emerald's, plus the hack's).
BOSS_AFTER = {
    "norman": "lavaridge_town",
    "matt_mt_pyre": "mt_pyre",
    "courtney_magma_hideout": "magma_hideout", "maxie_magma_hideout": "magma_hideout",
    "matt_aqua_hideout": "aqua_hideout",
    "tate_and_liza": "mossdeep_city", "courtney_space_center": "mossdeep_city",
    "maxie_space_center": "mossdeep_city", "tabitha_space_center": "mossdeep_city",
    "red_trick_house": "mossdeep_city", "brendan_trick_house": "mossdeep_city", "may_trick_house": "mossdeep_city",
    "wallace_sootopolis_gym": "sky_pillar", "juan": "sky_pillar",
    "wally_victory_road": "victory_road", "red_victory_road": "victory_road", "vito_victory_road": "victory_road",
    "sidney": "victory_road", "phoebe": "victory_road", "glacia": "victory_road", "drake": "victory_road", "champion": "victory_road",
    "steven_trick_house": "artisan_cave", "wallace_trick_house": "artisan_cave", "vito_trick_house": "artisan_cave",
    "maxie_terra_cave": "artisan_cave", "archie_marine_cave": "artisan_cave", "shf_meteor_falls": "artisan_cave",
    "shelly_weather_institute": "route_119", "rival_route_119": "route_119",
    "winona": "route_120",
    "wattson": "mauville_city", "rival_route_110": "route_110",
    "red_route_113": "route_113",
}

DEOXYS_NOTE = "Kaizo gives Deoxys its Attack Forme stats (src/pokemon.c sDeoxysBaseStats); the sprite is still the Normal Forme."


# ---------------------------------------------------------------------------------------------- game.json

def game_json(b, patches):
    """The overlay's game.json: a merge patch over Emerald's."""
    L = b.lock["emerald_kaizo"]
    d, dump, kdex, nz = L["decomp"], L["rom_dump"], L["kaizodex"], L["nuzlocke_data"]
    g = OrderedDict(schema_version=2, kind="game", game="emerald_kaizo", id="emerald_kaizo", name=NAME, status=STATUS)
    g["hack"] = OrderedDict(
        base="emerald", version=VERSION, url=THREAD,
        credits=f"Emerald Kaizo by {AUTHOR}. Data from CreamElDudJafar's and anastarawneh's recompilation of 1.1, checked "
                "against Isotarge's emerald-kaizo-db (a dump of the 1.0 ROM), willhoop's Kaizo Dex and nuzlocke.app.",
        notes="Gen 3 rules: the type decides physical or special, Emerald's chart and damage formula. The hack changes moves, "
              "stats, learnsets, every wild table and every trainer.")
    g["timeline"] = b.timeline
    g["counts"] = OrderedDict(species=len(b.species), locations=len(b.locations), encounter_tables=len(b.encounters),
                              special_encounters=len(b.special), items=len(b.items), item_locations=len(b.placements),
                              trainers=len(b.trainers), bosses=len(b.bosses), tutors=len(b.tutors))
    g["sources"] = [
        {"id": "emerald_kaizo_decomp", "url": d["url"], "commit": d["commit"],
         "role": "authoritative: every number, table, party and script, read with UPDATE1_1 defined (version 1.1)"},
        {"id": "emerald_kaizo_db", "url": dump["url"], "commit": dump["commit"],
         "role": "cross-check (version 1.0): species, learnsets, moves and trainers dumped from the ROM; the wild tables sheet"},
        {"id": "kaizodex", "url": kdex["url"], "commit": kdex["commit"], "role": "cross-check (version 1.1): trainer sets"},
        {"id": "nuzlocke_data", "url": nz["url"], "commit": nz["commit"],
         "role": "boss order and nuzlocke.app ids (emkaizo); cross-check for boss teams and route species"},
        {"id": "pokeemerald", "url": "https://github.com/pret/pokeemerald", "role": "the base game, and the sprites"},
    ]
    g["patches"] = patches
    return g
