"""Hand-curated facts for Sacred Gold and Storm Silver: what the docs say in prose, mapped onto
HeartGold and SoulSilver's ids. Each entry cites the document line it comes from, or says it is
an inference (and why).
"""

# --------------------------------------------------------------------------- moves

# Pokemon Changes.txt:17-20 and Changelog.txt:20 (1.0.5: "Strength has been taken up to 75 power").
MOVE_EDITS = {
    "cut": {"type": "grass", "power": 60},
    "strength": {"type": "rock", "power": 75, "effect": "lower_attack_hit", "effect_chance": 10},
    "rock_smash": {"power": 60, "effect_chance": 30},
}
# PokeAPI's names for HeartGold's spellings.
POKEAPI_MOVE_NAMES = {"faint_attack": "feint-attack", "hi_jump_kick": "high-jump-kick", "smelling_salt": "smelling-salts",
                      "smoke_screen": "smokescreen", "selfdestruct": "self-destruct",
                      "softboiled": "soft-boiled"}

# --------------------------------------------------------------------------- evolutions

# Evolution Changes.txt:11-13: trade evolutions become "use" item evolutions (the trade item itself,
# or the Covenant Orb when there was none); :16-19: the Voltaic Ore for the Magnetic Field ones.
USE_TRADE_ITEM = ["clamperl", "dusclops", "electabuzz", "magmar", "onix", "poliwhirl", "porygon", "porygon2", "rhydon",
                  "scyther", "seadra", "slowpoke"]
COVENANT_ORB = ["kadabra", "machoke", "graveler", "haunter"]
VOLTAIC_ORE = ["magneton", "nosepass"]
# Evolution Changes.txt:26-31
EEVEE_ITEMS = {"espeon": "aubade_orb", "umbreon": "serenade_orb", "leafeon": "woodland_ore", "glaceon": "chilled_ore"}

NEW_ITEMS = {
    "covenant_orb": ("Covenant Orb", "Use it on Kadabra, Machoke, Graveler or Haunter to evolve them (Evolution Changes.txt)."),
    "voltaic_ore": ("Voltaic Ore", "Use it on Magneton or Nosepass to evolve them (Evolution Changes.txt)."),
    "aubade_orb": ("Aubade Orb", "Use it on Eevee to evolve it into Espeon (Evolution Changes.txt)."),
    "serenade_orb": ("Serenade Orb", "Use it on Eevee to evolve it into Umbreon (Evolution Changes.txt)."),
    "woodland_ore": ("Woodland Ore", "Use it on Eevee to evolve it into Leafeon (Evolution Changes.txt)."),
    "chilled_ore": ("Chilled Ore", "Use it on Eevee to evolve it into Glaceon (Evolution Changes.txt)."),
}

# --------------------------------------------------------------------------- wild areas

# Pokemon Locations.txt area names -> HeartGold areas, where the name is not the area's own.
# Inferred from the floors and the methods each list has (pokeheartgold names the maps differently).
WILD_AREAS = {
    "Dark Cave [ Violet Side ]": ["dark_cave_route_31_side"],
    "Dark Cave [ Blackthorn Side ]": ["dark_cave_route_45_side"],
    # Slowpoke Well's entrance has no table; the doc's 1F and B1F are pokeheartgold's B1F and B2F.
    "Slowpoke Well [ 1F ]": ["slowpoke_well_b1f"],
    "Slowpoke Well [ B1F ]": ["slowpoke_well_b2f"],
    # Mt. Mortar: 1F has the water and the swarm (as 1f_entrance), 1F-2 is land only (1f_back),
    # 1F-3 is the highest-level floor with water (2f).
    "Mt. Mortar [ 1F ]": ["mount_mortar_1f_entrance"],
    "Mt. Mortar [ 1F-2 ]": ["mount_mortar_1f_back"],
    "Mt. Mortar [ 1F-3 ]": ["mount_mortar_2f"],
    "Mt. Mortar [ B1F ]": ["mount_mortar_b1f"],
    "Diglett’s Cave": ["diglett_cave"],
    "Mt. Moon [ 1F ]": ["mount_moon"],
    "Mt. Moon [ 2F ]": ["mount_moon_square_entrance"],
    "Mt. Moon [ Outside ]": ["mount_moon_square"],
    # Route 2: two encounter maps. North is the part the hack's Kanto reaches first, from Diglett's Cave;
    # which map is which is an inference.
    "Route 2 [ North ]": ["route_2"],
    "Route 2 [ South ]": ["route_2_east"],
    "Route 16": ["route_16_east"],
    "Bell Tower / Tin Tower [ 2F, 3F ]": ["bell_tower_2f", "bell_tower_3f"],
    "Bell Tower / Tin Tower [ 4F, 5F, 6F ]": ["bell_tower_4f", "bell_tower_5f", "bell_tower_6f"],
    "Bell Tower / Tin Tower [ 7F, 8F, 9F ]": ["bell_tower_7f", "bell_tower_8f", "bell_tower_9f"],
    "Bell Tower / Tin Tower [ 10F ]": ["bell_tower_10f"],
    "Cerulean Cave [ B2F ]": ["cerulean_cave_b1f"],
    # Mt. Silver: by floor and by whether the list has water (an inference: the doc's room names are its own).
    "Mt. Silver [ Outside ]": ["mount_silver"],
    "Mt. Silver [ 1F – Entrance Room ]": ["mount_silver_cave_1f"],
    "Mt. Silver [ 1F – Side Room ]": ["mount_silver_cave_expert_belt_chamber"],
    "Mt. Silver [ 1F – Back Room ]": ["mount_silver_cave_moltres_chamber"],
    "Mt. Silver [ 2F – Spiral Cave ]": ["mount_silver_cave_2f"],
    "Mt. Silver [ Outside – Snowy Area ]": ["mount_silver_cave_upper_mountainside"],
    "Mt. Silver [ Outside – Mountainous Area ]": ["mount_silver_cave_lower_mountainside"],
    "Mt. Silver [ 3F – Final Cave ]": ["mount_silver_cave_3f"],
}

# Pokemon Locations.txt:15-17: the radio's two sounds and the swarms. HeartGold puts the sound's
# Pokémon in four 10% slots (40% in all); the doc lists the species only.
RADIO_SHARE = 40
LAND_SWARM_SHARE = 40

# --------------------------------------------------------------------------- trainers

# Trainer Pokemon.txt section -> (location, area) where the name alone does not place it.
SECTIONS = {
    "Pokemon League ~ Round 1": ("pokemon_league", None),
    "Pokemon League ~ Round 2": ("pokemon_league", None),
    "S.S. Aqua ~ First Voyage": ("ss_aqua", "ss_aqua_1f"),
    "S.S. Aqua ~ Vermilion to Olivine": ("ss_aqua", "ss_aqua_1f"),
    "S.S. Aqua ~ Olivine to Vermilion": ("ss_aqua", "ss_aqua_1f"),
    "Route 2 ~ North": ("route_2", "route_2"),
    "Route 2 ~ South": ("route_2", "route_2"),
    "Route 20 ~ East": ("route_20", "route_20"),
    "Route 20 ~ West": ("route_20", "route_20"),
    "Seafoam Islands ~ Seafoam Islands Gym": ("seafoam_islands", "seafoam_islands_cinnabar_gym"),
    "Saffron City ~ Saffron City Dojo": ("saffron_city", "saffron_fighting_dojo"),
    "Fuchsia City ~ Safari Zone Gate": ("safari_zone", "safari_zone_gate"),
    "Olivine Lighthouse": ("olivine_lighthouse", "olivine_lighthouse_1f"),
    # Goldenrod City's section is the Underground warehouse during the takeover (the rival, the grunts and
    # the burglars HeartGold has in the Goldenrod Tunnel).
    "Goldenrod City": ("goldenrod_tunnel", "goldenrod_tunnel_warehouse"),
}
# A doc team fought somewhere other than its section's place.
TRAINER_LOCATIONS = {}
LABEL_PREFIXES = {"pkmntrainer": "pokemontrainer"}
LABEL_ALIASES = {"leaderclaire": "leaderclair", "rival": "rivalrival", "kimonogirls": "kimonogirlkimonogirls"}
DOUBLE_CLASSES = {"Twins", "Double Team", "Young Couple"}
# HeartGold trainers the hack has no use for: Giovanni waits in the Radio Tower instead of
# Tohjo Falls' hidden room (Celebi's GS Ball event is gone; Special Events.txt: Celebi).
DROP_TRAINERS = {"rocket_boss_giovanni"}

# The rival takes the starter strong against yours (HeartGold's rival_* bosses say the same).
RIVAL_STARTER = {"chikorita": "cyndaquil", "cyndaquil": "totodile", "totodile": "chikorita"}

# id, name, kind, (section, label or labels by player), after (timeline entry), flags, nzsav. nuzlocke.app lists the
# Goldenrod Tunnel battle under each character (lyra, ethan); the boss carries lyra and the import maps ethan onto it.
NEW_BOSSES = [
    ("lyra_ethan_goldenrod_tunnel", "Lyra or Ethan (Goldenrod Tunnel)", "rival",
     ("Goldenrod Tunnel", {"ethan": "PKMN Trainer Lyra", "lyra": "PKMN Trainer Ethan"}), ("location", "goldenrod_tunnel"), {}, "lyra"),
    ("ariana_route_47", "Executive Ariana (Route 47)", "evil_team", ("Route 47", "Executive Ariana"), ("location", "route_47"), {}, "ariana1"),
    ("petrel_cliff_cave", "Executive Petrel (Cliff Cave)", "evil_team", ("Cliff Cave", "Executive Petrel"), ("location", "cliff_cave"), {}, "petrel1"),
    ("archer_safari_zone_gate", "Executive Archer (Safari Zone Gate)", "evil_team", ("Fuchsia City ~ Safari Zone Gate", "Executive Archer"),
     ("location", "safari_zone"), {}, "archer"),
    ("giovanni_radio_tower", "Giovanni (Radio Tower)", "evil_team", ("Radio Tower", "Rocket Boss Giovanni"), ("boss", "archer"), {}, "evg"),
    ("rival_cerulean_cave", "Rival (Cerulean Cave)", "rival", ("Cerulean Cave", "Rival"), ("location", "cerulean_cave"),
     {"optional": True, "postgame": True}, None),
]
# nuzlocke.app's sssg list (leagues/sssg.txt) where it differs from HeartGold's ids.
NZSAV = {
    "rival_cherrygrove": "r0", "rival_azalea": "rn1", "rival_burned_tower": "rn2", "rival_goldenrod_tunnel": "r1",
    "rival_victory_road": "r2", "rival_mt_moon": "r3", "rival_indigo_plateau": None,
    "petrel_rocket_hq": "petrel2", "ariana_rocket_hq": "ariana2", "petrel_radio_tower": "petrel3",
    "ariana_radio_tower": "ariana3", "archer": "archer2",
    "falkner": "1", "bugsy": "2", "whitney": "3", "morty": "4", "chuck": "5", "jasmine": "6", "pryce": "7", "clair": "8",
}
# Trainer Pokemon.txt:13: the League rival "(MW)" is a Monday and Wednesday rematch (Lv78): postgame.
BOSS_FLAGS = {"rival_indigo_plateau": {"postgame": True}}

# --------------------------------------------------------------------------- timeline

# Kanto, as the hack forces it (Forum Post.txt:19 "the Kanto region also forces you to take a certain
# route"): the order of Trainer Pokemon.txt's sections, which the leaders' levels confirm
# (Brock 61, Misty 62, Lt. Surge 63, Janine 64, Erika 65, Sabrina 66, Blaine 68, Blue 70).
KANTO = [
    ("location", "ss_aqua"), ("location", "vermilion_city"), ("location", "route_6"), ("location", "diglett_s_cave"),
    ("location", "route_2"), ("location", "route_3"), ("location", "pewter_city"), ("boss", "brock"),
    ("location", "mt_moon"), ("boss", "rival_mt_moon"), ("location", "route_4"), ("location", "cerulean_city"),
    ("location", "route_9"), ("location", "route_24"), ("location", "route_25"), ("boss", "misty"), ("location", "route_5"),
    ("boss", "lt_surge"), ("location", "route_10"), ("location", "rock_tunnel"), ("location", "power_plant"),
    ("location", "lavender_town"), ("location", "route_8"), ("location", "route_11"), ("location", "route_12"),
    ("location", "route_13"), ("location", "route_14"), ("location", "route_15"), ("location", "fuchsia_city"),
    ("boss", "janine"), ("location", "route_18"), ("location", "route_17"), ("location", "route_16"),
    ("location", "celadon_city"), ("boss", "erika"), ("location", "route_7"), ("location", "saffron_city"),
    ("boss", "sabrina"), ("location", "route_19"), ("location", "route_20"), ("location", "seafoam_islands"),
    ("location", "cinnabar_island"), ("boss", "blaine"), ("location", "route_21"), ("location", "pallet_town"),
    ("location", "route_1"), ("location", "viridian_city"), ("location", "route_22"), ("boss", "blue"),
    ("location", "viridian_forest"), ("location", "route_28"), ("location", "mt_silver"), ("boss", "red"),
    ("boss", "rival_indigo_plateau"),
]

# Sinjoh Ruins: reached through Cynthia with the Red Chain from the Power Plant's manager
# (Special Events.txt: Uxie, Mesprit and Azelf), not by an event.
LOCATION_REQUIRES = {"sinjoh_ruins": ["flag:champion", "flag:expn_card"]}

# --------------------------------------------------------------------------- special encounters

BADGES16 = ["badge:earth"]
# HeartGold specials the docs leave as they were ("unchanged", "exactly the same"), with the level
# changes Special Events.txt gives. Trades and Game Corner prizes are left out: the docs say both
# were changed (Forum Post.txt:15-16) but list neither.
KEEP_SPECIALS = {
    "starter": {}, "roamer_raikou": {}, "roamer_entei": {}, "togepi_egg": {}, "primo_eggs": {}, "spiky_eared_pichu": {},
    "bug_contest": {}, "bug_contest_1": {}, "bug_contest_2": {}, "bug_contest_3": {},
    "lapras": {"level": 25, "notes": "Union Cave B2F on Fridays, once you have the Fog Badge; Lv25 (Special Events.txt: Lapras)."},
    "sudowoodo": {"level": 25}, "red_gyarados": {"level": 40}, "shuckle": {}, "tentacool": {},
    "tyrogue": {"held_item": "fist_plate"},
    "electrode_1": {}, "electrode_2": {}, "electrode_3": {}, "suicune": {},
    "articuno": {"level": 60}, "zapdos": {"level": 60, "add_requires": BADGES16},
    "mewtwo": {"level": 75}, "lugia": {}, "ho_oh": {},
}
# Lugia and Ho-Oh: "the first one you encounter is now Level 50 instead of Level 45".
FIRST_LEGEND_LEVEL = 50

# id, type, species or [options], level, location, area or None, requires, notes, extra
SPECIALS = [
    ("eevee_cynthia", "gift", "eevee", 5, "route_30", "route_30", [],
     "Cynthia gives an Eevee outside Mr. Pokémon's house the first time you get there (Special Events.txt: Eevee).", {}),
    ("kanto_starter", "gift", ["bulbasaur", "charmander", "squirtle"], 5, "violet_city", "violet_pokecenter_1f", [],
     "Answer the Juggler's four questions in Violet City's Pokémon Center and pick one (Special Events.txt: Starters).",
     {"choice_group": "kanto_starter"}),
    ("hoenn_starter", "gift", ["treecko", "torchic", "mudkip"], 5, "azalea_town", "azalea_pokecenter_1f", [],
     "Answer the quiz in Azalea Town's Pokémon Center and pick one (Special Events.txt: Starters).", {"choice_group": "hoenn_starter"}),
    ("sinnoh_starter", "gift", ["turtwig", "chimchar", "piplup"], 5, "goldenrod_city", "goldenrod_pokecenter_1f", [],
     "Answer the Juggler's quiz in Goldenrod City's Pokémon Center and pick one (Special Events.txt: Starters).",
     {"choice_group": "sinnoh_starter"}),
    ("rotom", "static", "rotom", 20, "new_bark_town", "new_bark_player_house_1f", ["badge:plain"],
     "Thump the TV in your house once you have the Plain Badge (Special Events.txt: Rotom).", {}),
    ("spiritomb", "static", "spiritomb", 20, "azalea_town", "azalea", ["boss:rival_azalea"],
     "Throw the Odd Keystone Cynthia gives you on the way to Goldenrod into Slowpoke Well, from the top of its ladder "
     "(Special Events.txt: Spiritomb). The S.S. Aqua's captain gives more keystones after the Earth Badge.", {}),
    ("castform", "gift", "castform", 25, "ecruteak_city", "ecruteak_pokecenter_1f", [],
     "Bill's gift in Ecruteak City's Pokémon Center, in place of his Eevee; holds a Mystic Water (Special Events.txt: Castform).",
     {"held_item": "mystic_water"}),
    ("pikachu_cianwood", "gift", "pikachu", None, "cianwood_city", "cianwood", [],
     "The girl on Cianwood's beach gives her Surfing and Flying Pikachu if the Pokémon following you has maximum "
     "happiness (Special Events.txt). The doc gives no level.", {}),
    ("riolu_egg", "egg", "riolu", 1, "mahogany_town", "mahogany_east_house", [],
     "Riley gives an Egg in a Mahogany Town house; it hatches into Riolu (Special Events.txt: Riolu).", {}),
    ("dragonair", "gift", "dragonair", 45, "dragons_den", "dragons_den_shrine", ["boss:clair"],
     "The Dragon's Den elder's Dragonair, with ExtremeSpeed and a Draco Plate, in place of HeartGold's Dratini "
     "(Special Events.txt: Dragonair).", {"held_item": "draco_plate"}),
    ("pseudo_legend", "static", ["dragonite", "tyranitar", "salamence", "metagross", "garchomp"], 60, "tohjo_falls", "tohjo_falls",
     BADGES16, "Tune the radio in Tohjo Falls once you have the Earth Badge and pick a channel: that Pokémon appears, "
     "shiny (Special Events.txt: Pseudo-Legend Encounters).", {"choice_group": "pseudo_legend"}),
    ("johto_starters_elm", "gift", ["chikorita", "cyndaquil", "totodile"], 5, "saffron_city", "saffron_silph_co_hq", [],
     "Professor Elm in Silph Co. gives the two Johto starters you did not pick (Special Events.txt: Starters).", {}),
    ("kanto_starters_oak", "gift", ["bulbasaur", "charmander", "squirtle"], 5, "route_12", "route_12_fishing_brother_house", [],
     "Show Professor Oak your Kanto starter and he gives the other two (Special Events.txt: Starters).", {}),
    ("hoenn_starters_steven", "gift", ["treecko", "torchic", "mudkip"], 5, "pewter_city", "pewter", [],
     "Show Steven your Hoenn starter and he gives the other two (Special Events.txt: Starters).", {}),
    ("sinnoh_starters_cynthia", "gift", ["turtwig", "chimchar", "piplup"], 5, "goldenrod_city", "goldenrod_bike_shop", ["flag:champion"],
     "After the Elite Four, show Cynthia your Sinnoh starter in the archaeological building and she gives the other two "
     "(Special Events.txt: Starters).", {}),
    ("snorlax", "static", "snorlax", 60, "route_11", "route_11", ["flag:expn_card"],
     "Snorlax sits just right of Diglett's Cave on Route 11; wake it with the Poké Flute channel (Special Events.txt: Snorlax).", {}),
    ("regirock", "static", "regirock", 40, "mt_mortar", "mount_mortar_b1f", ["flag:champion"],
     "After the Hall of Fame, take Oak's Lock Capsule to Cynthia in Goldenrod (Special Events.txt: Regirock, Regice, Registeel).",
     {"legendary": True}),
    ("regice", "static", "regice", 40, "ice_path", "ice_path_b2f", ["flag:champion"],
     "After the Hall of Fame, take Oak's Lock Capsule to Cynthia in Goldenrod (Special Events.txt).", {"legendary": True}),
    ("registeel", "static", "registeel", 40, "dark_cave", "dark_cave_route_45_side", ["flag:champion"],
     "After the Hall of Fame, take Oak's Lock Capsule to Cynthia in Goldenrod (Special Events.txt).", {"legendary": True}),
    ("lake_trio", "static", ["uxie", "mesprit", "azelf"], 50, "sinjoh_ruins", "sinjoh_ruins_mystri_stage", [],
     "All three wait on the Mystri Stage once Cynthia takes you to the Sinjoh Ruins with the Power Plant's Red Chain "
     "(Special Events.txt: Uxie, Mesprit, Azelf). Each is its own encounter.", {"legendary": True}),
    ("creation_trio", "static", ["dialga", "palkia", "giratina"], 70, "sinjoh_ruins", "sinjoh_ruins_mystri_stage", BADGES16,
     "With the lake trio caught and the Earth Badge, stand at the stage's center (Special Events.txt). Each is its own encounter.",
     {"legendary": True}),
    ("mew", "static", "mew", 45, "viridian_forest", "viridian_forest", BADGES16,
     "Follow Mew through Viridian Forest until it stops to battle (Special Events.txt: Mew).", {"legendary": True}),
    ("deoxys", "static", "deoxys", 60, "route_3", "route_3", BADGES16,
     "Stand among Route 3's meteors between midnight and 4am (Special Events.txt: Deoxys).", {"legendary": True}),
    ("heatran", "static", "heatran", 70, "cinnabar_island", "cinnabar_island", BADGES16 + ["field_move:rock_climb"],
     "Pick up the Magma Stone at the top of Cinnabar Island (Special Events.txt: Heatran).", {"legendary": True}),
    ("moltres", "static", "moltres", 60, "cinnabar_island", "cinnabar_island", BADGES16 + ["field_move:rock_climb"],
     "In the Cinnabar Gym once Heatran is caught (Special Events.txt: Moltres).", {"legendary": True}),
    ("celebi", "static", "celebi", 45, "ilex_forest", "ilex_forest", BADGES16 + ["item:azure_flute"],
     "Use the Azure Flute at Ilex Forest's shrine; one chance only (Special Events.txt: Celebi). Trade Heatran's Magma Stone "
     "for the flute in Lavender Town.", {"legendary": True}),
    ("jirachi", "static", "jirachi", 45, "mt_mortar", "mount_mortar_b1f", BADGES16 + ["item:azure_flute", "field_move:rock_climb"],
     "At the back of Mt. Mortar; wake it with the Azure Flute and wish for a battle (Special Events.txt: Jirachi).", {"legendary": True}),
    ("shaymin", "static", "shaymin", 45, "national_park", "national_park", BADGES16 + ["item:azure_flute"],
     "In National Park's grass once the Flower Shop girl mentions it; play the Azure Flute (Special Events.txt: Shaymin).",
     {"legendary": True}),
    ("cresselia", "static", "cresselia", 50, "mt_moon", "mount_moon_square", BADGES16,
     "After a nightmare in your bed in New Bark Town, in Mt. Moon's pond when the Clefairy are not dancing "
     "(Special Events.txt: Cresselia).", {"legendary": True}),
    ("darkrai", "static", "darkrai", 50, "new_bark_town", "new_bark_player_house_2f", BADGES16,
     "Sleep in your bed with Cresselia's Lunar Wing (Special Events.txt: Darkrai).", {"legendary": True}),
    ("manaphy_egg", "egg", "manaphy", 1, "route_40", "route_40", BADGES16,
     "A Kimono Girl on Route 40's beach gives a Manaphy Egg after the Earth Badge (Special Events.txt: Manaphy).", {}),
    ("regigigas", "static", "regigigas", 75, "mt_silver", "mount_silver_cave_moltres_chamber", BADGES16 + ["field_move:rock_climb"],
     "In Moltres's old room on Mt. Silver; break the tablet with Regirock, Regice and Registeel in your party "
     "(Special Events.txt: Regigigas).", {"legendary": True}),
    ("groudon", "static", "groudon", 50, "embedded_tower", "embedded_tower_groudon_room", ["boss:red"],
     "After Red, Mr. Pokémon gives the Red Orb in either version; Groudon, then Kyogre, then Rayquaza appear in the "
     "Embedded Tower. The doc gives Groudon's and Kyogre's levels as unchanged (Special Events.txt).", {"legendary": True}),
    ("kyogre", "static", "kyogre", 50, "embedded_tower", "embedded_tower_kyogre_room", ["boss:red"],
     "After Groudon: the Red Orb turns into the Blue Orb (Special Events.txt).", {"legendary": True}),
    ("rayquaza", "static", "rayquaza", 75, "embedded_tower", "embedded_tower_rayquaza_room", ["boss:red"],
     "After Kyogre: the Blue Orb turns into the Jade Orb (Special Events.txt).", {"legendary": True}),
]
# Latias in Sacred Gold, Latios in Storm Silver roam Kanto at Lv35; the other waits at Vermilion's
# plaque at Lv40 with the Soul Dew (Special Events.txt: Latias, Latios).
LATI = {"sacred_gold": ("latias", "latios"), "storm_silver": ("latios", "latias")}
KANTO_ROAM = ["route_1", "route_3", "route_4", "route_5", "route_6", "route_7", "route_8", "route_9", "route_10", "route_11",
              "route_12", "route_13", "route_14", "route_15", "route_16", "route_17", "route_18", "route_21", "route_22",
              "route_24", "route_25", "route_26", "route_27", "route_28"]
# Item Locations.txt "Fossil Locations": one of each fossil from a man in Goldenrod's archaeological
# building (the old Bike Shop); revived in Goldenrod. The Old Amber is found as in HeartGold.
FOSSILS = {"helix_fossil": "omanyte", "dome_fossil": "kabuto", "root_fossil": "lileep", "claw_fossil": "anorith",
           "skull_fossil": "cranidos", "armor_fossil": "shieldon"}

# --------------------------------------------------------------------------- items

# Item Locations.txt "Technical Machine Locations". mode: also (HeartGold's placements stay),
# only (these are the placements), remove (drop HeartGold's at these locations).
# Each placement: (method, location, area or None, hint, extra requires)
GC = "goldenrod_city"
D5 = "goldenrod_department_store_5f"
CEL = ("celadon_city", "celadon_department_store_3f")
MAH = ("mahogany_town", "mahogany_souvenir_shop")
TM_CHANGES = {
    "tm01": ("also", [("mart", "saffron_city", "saffron_pokemart", "Saffron City mart", [])]),
    "tm02": ("only", [("gift", "radio_tower", "goldenrod_radio_tower_1f", "Goldenrod lottery prize", [])]),
    "tm03": ("also", [("gift", "route_32", "route_32_pokecenter_1f", "From a Fisherman in Route 32's Pokémon Center", [])]),
    "tm04": ("only", [("gift", GC, "goldenrod_pokecenter_1f", "From a man in Goldenrod City's Pokémon Center", [])]),
    "tm06": ("only", [("gift", "cliff_cave", "cliff_cave", "After beating Petrel in Cliff Cave", ["boss:petrel_cliff_cave"])]),
    "tm07": ("also", [("mart", *MAH, "Mahogany Town shop", [])]),
    "tm08": ("only", [("gift", GC, "goldenrod_pokecenter_1f", "From a man in Goldenrod City's Pokémon Center", [])]),
    "tm10": ("only", [("gift", "ruins_of_alph", "ruins_of_alph_research_center", "For catching 7 kinds of Unown", [])]),
    "tm11": ("also", [("mart", *MAH, "Mahogany Town shop", [])]),
    "tm12": ("remove", ["burned_tower"]),
    "tm13": ("also", [("item_ball", "ice_path", None, "Ice Path", [])]),
    "tm18": ("also", [("mart", *MAH, "Mahogany Town shop", [])]),
    "tm19": ("also", [("item_ball", "route_39", "route_39", "Route 39", [])]),
    "tm23": ("also", [("mart", "pewter_city", "pewter_pokemart", "Pewter City mart", [])]),
    "tm24": ("also", [("item_ball", "olivine_city", "olivine", "The small shore right of Glitter Lighthouse", ["field_move:surf"])]),
    "tm26": ("only", [("mart", *CEL, "Celadon City", [])]),
    "tm28": ("remove_add", ["celadon_city"], [("mart", GC, D5, "Goldenrod City", [])]),
    "tm29": ("also", [("item_ball", "ruins_of_alph", "ruins_of_alph", "Bottom right of the Ruins of Alph", [])]),
    "tm30": ("also", [("mart", "lavender_town", "lavender_pokemart", "Lavender Town mart", [])]),
    "tm31": ("only", [("gift", "route_36", "route_36", "From a man on Route 36", [])]),
    "tm34": ("only", [("gift", "azalea_town", "azalea_pokecenter_1f", "From a man in Azalea Town's Pokémon Center", [])]),
    "tm35": ("also", [("item_ball", "bellchime_trail", "bellchime_tower", "Bellchime Trail", [])]),
    "tm37": ("also", [("mart", *MAH, "Mahogany Town shop", [])]),
    "tm40": ("also", [("item_ball", "route_34", "route_34", "Route 34", [])]),
    "tm45": ("also", [("mart", "vermilion_city", "vermilion_pokemart", "Vermilion City mart", [])]),
    "tm46": ("remove_add", ["team_rocket_hq"], [("gift", "azalea_town", "azalea", "From a man in Azalea Town", [])]),
    "tm47": ("only", [("item_ball", "olivine_lighthouse", None, "Glitter Lighthouse", [])]),
    "tm48": ("also", [("mart", *MAH, "Mahogany Town shop", [])]),
    "tm50": ("also", [("item_ball", "burned_tower", "burned_tower_b1f", "Burned Tower basement", [])]),
    "tm51": ("also", [("mart", GC, D5, "Goldenrod City", [])]),
    "tm53": ("only", [("gift", "route_39", "route_39", "From the dancing girl on Route 39 (show her a Bellossom)", []),
                      ("mart", *CEL, "Celadon City", [])]),
    "tm55": ("remove_add", ["celadon_city"], [("mart", GC, D5, "Goldenrod Mart", [])]),
    "tm57": ("remove", ["olivine_city"]),
    "tm59": ("also", [("mart", "cerulean_city", "cerulean_pokemart", "Cerulean City mart", [])]),
    "tm61": ("only", [("gift", "ecruteak_city", "ecruteak_pokemart", "From Fantina in Ecruteak's mart", [])]),
    "tm62": ("only", [("item_ball", "route_39", "route_39", "Route 39", [])]),
    "tm63": ("only", [("item_ball", "route_40", "route_40", "Route 40", [])]),
    "tm65": ("only", [("item_ball", "ecruteak_city", "ecruteak", "Ecruteak City", [])]),
    "tm70": ("remove_add", ["goldenrod_city"], [("gift", "route_10", "route_10_pokecenter_1f", "Free gift in Route 10's Pokémon Center", [])]),
    "tm71": ("only", [("gift", "pokemon_league", "indigo_plateau", "From a man at Indigo Plateau", []), ("mart", *CEL, "Celadon City", [])]),
    "tm73": ("only", [("gift", "olivine_lighthouse", None, "From Volkner in Glitter Lighthouse", [])]),
    "tm76": ("only", [("item_ball", "mt_mortar", "mount_mortar_1f_entrance", "On the ground in Mt. Mortar's middle entrance", [])]),
    "tm80": ("also", [("item_ball", "ruins_of_alph", "ruins_of_alph", "Ruins of Alph, behind the LIGHT door", [])]),
    "tm81": ("only", [("gift", "ilex_forest", "ilex_forest", "From a Bug Catcher in Ilex Forest", []), ("mart", *CEL, "Celadon City", [])]),
    "tm83": ("remove_mart", ["goldenrod_city"]),
    "tm84": ("also", [("gift", "route_47", "route_47", "After battling Ariana on Route 47", ["boss:ariana_route_47"])]),
    "tm86": ("only", [("gift", "ilex_forest", "ilex_forest", "From Gardenia in Ilex Forest", []), ("mart", GC, D5, "Goldenrod Dept. Store", [])]),
    "tm89": ("also", [("mart", "viridian_city", "viridian_pokemart", "Viridian City mart", [])]),
    "tm92": ("also", [("gift", "ecruteak_city", "ecruteak", "From a clown in Ecruteak City", [])]),
}
# "Reduced to 4,000 Coins in Goldenrod Game Corner"
TM_COINS = {"tm13": 4000, "tm24": 4000, "tm35": 4000}

SAGE = ("sprout_tower", "sprout_tower_3f", "From Sprout Tower's head sage, after Elder Li", ["boss:elder_li"])
# Item Locations.txt "Evolutionary Item Locations", "Key Item Locations" and "Other Item Locations".
# item: (mode, [(method, location, area or None, hint, extra requires)])
ITEM_CHANGES = {
    "aubade_orb": ("only", [("gift", *SAGE), ("item_ball", "route_42", "route_42", "Route 42", [])]),
    "chilled_ore": ("only", [("gift", *SAGE), ("item_ball", "ice_path", None, "Ice Path", [])]),
    "serenade_orb": ("only", [("gift", *SAGE), ("item_ball", "ruins_of_alph", "ruins_of_alph", "Behind the LIGHT wall in the Ruins of Alph", [])]),
    "woodland_ore": ("only", [("gift", *SAGE), ("item_ball", "ilex_forest", "ilex_forest", "Ilex Forest", [])]),
    "fire_stone": ("also", [("gift", *SAGE), ("mart", GC, "goldenrod", "Goldenrod City", [])]),
    "thunder_stone": ("also", [("gift", *SAGE), ("mart", GC, "goldenrod", "Goldenrod City", [])]),
    "water_stone": ("also", [("gift", *SAGE), ("mart", GC, "goldenrod", "Goldenrod City", [])]),
    "leaf_stone": ("also", [("mart", GC, "goldenrod", "Goldenrod City", [])]),
    "deep_sea_scale": ("also", [("hidden", "route_47", "route_47", "On the beach, nearer the Embedded Tower", [])]),
    "deep_sea_tooth": ("also", [("hidden", "route_47", "route_47", "On the beach, nearer the Cliff Cave exit", [])]),
    "dragon_scale": ("also", [("gift", "blackthorn_city", "blackthorn_pokecenter_1f", "Gift in Blackthorn City's Pokémon Center", [])]),
    "dubious_disc": ("only", [("item_ball", "team_rocket_hq", None, "Team Rocket's Hideout", [])]),
    "electirizer": ("only", [("item_ball", "route_44", "route_44", "Route 44", [])]),
    "kings_rock": ("also", [("gift", "mahogany_town", "mahogany_pokecenter_1f", "From a man in Mahogany's Pokémon Center", [])]),
    "magmarizer": ("only", [("item_ball", "ice_path", "ice_path_1f", "Ice Path, top floor", [])]),
    "metal_coat": ("only", [("gift", "olivine_city", None, "From a man in an Olivine City house", [])]),
    "oval_stone": ("only", [("item_ball", "route_34", "route_34", "Route 34", [])]),
    "protector": ("only", [("item_ball", "victory_road", "victory_road_1f", "Victory Road's first room", [])]),
    "razor_claw": ("only", [("gift", "cianwood_city", None, "From a man in a Cianwood house", [])]),
    "razor_fang": ("only", [("gift", "cianwood_city", None, "From a man in a Cianwood house", [])]),
    "reaper_cloth": ("only", [("item_ball", "dark_cave", "dark_cave_route_45_side", "Dark Cave, from the Blackthorn side", [])]),
    "up_grade": ("only", [("gift", "ruins_of_alph", "ruins_of_alph_research_center", "For catching 14 kinds of Unown", []),
                          ("gift", "safari_zone", "safari_zone_gate_pokecenter_1f", "From a man in the Safari Zone Gate's Pokémon Center",
                           ["boss:archer_safari_zone_gate"])]),
    # Item Locations.txt:110 "One is automatically received after finishing any in-game trade". The docs list no trades
    # (Forum Post.txt:16 says they moved), so this places it at HeartGold's first trade, the Violet City trade house.
    "covenant_orb": ("only", [("gift", "violet_city", "violet_bellsprout_onyx_trade_house",
                               "After any in-game trade (HeartGold's first is in Violet City's trade house)", [])]),
    "voltaic_ore": ("only", [("item_ball", "route_42", "route_42", "Route 42, by the Apricorn trees", []),
                             ("item_ball", "route_27", "route_27", "Route 27, past the whirlpool", [])]),
    "dawn_stone": ("only", [("item_ball", "route_35", "route_35", "Route 35", []), ("mart", "blackthorn_city", "blackthorn_pokemart", "Blackthorn City", [])]),
    "dusk_stone": ("only", [("item_ball", "mt_mortar", "mount_mortar_1f_back", "Mt. Mortar's second room", []),
                            ("mart", "blackthorn_city", "blackthorn_pokemart", "Blackthorn City", [])]),
    "shiny_stone": ("only", [("item_ball", "battle_frontier", None, "Battle Frontier entrance (open after the Mineral Badge)", ["badge:mineral"]),
                             ("mart", "blackthorn_city", "blackthorn_pokemart", "Blackthorn City", [])]),
    "moon_stone": ("also", [("gift", "olivine_city", "olivine", "Once a day from a man in Olivine at night", [])]),
    "sun_stone": ("also", [("gift", "olivine_city", "olivine", "Once a day from a man in Olivine by day", [])]),
    "old_rod": ("only", [("gift", "cherrygrove_city", "cherrygrove", "From the Guide Gent in Cherrygrove City", [])]),
    "good_rod": ("only", [("gift", "olivine_city", "olivine_cafe", "From a Fisherman in Olivine's diner", [])]),
    "super_rod": ("only", [("gift", "blackthorn_city", None, "From a Fisherman in Blackthorn City", [])]),
    "bicycle": ("only", [("gift", "new_bark_town", "new_bark_player_house_1f", "From your mother at the start", [])]),
    "gb_sounds": ("only", [("gift", "new_bark_town", "new_bark_player_house_1f", "From your mother at the start", [])]),
    "exp_share": ("only", [("gift", "violet_city", "violet_pokecenter_1f", "From a Scientist in Violet's Pokémon Center", [])]),
    "lucky_egg": ("also", [("gift", "route_30", "route_30_mr_pokemon_house", "From Mr. Pokémon for the Red Scale", ["item:red_scale"]),
                           ("gift", "ruins_of_alph", "ruins_of_alph_research_center", "For catching 21 kinds of Unown", [])]),
}
# Special Events.txt "Plates": where each of the sixteen is found.
PLATES = {
    "flame_plate": ("hidden", "bellchime_trail", "bellchime_tower", "A dirt pile between the trees on Bellchime Trail", []),
    "splash_plate": ("gift", "ss_aqua", "ss_aqua_1f", "Show the S.S. Aqua's guy a Phione, then a Manaphy", []),
    "icicle_plate": ("hidden", "sinjoh_ruins", "sinjoh_ruins_exterior", "A snow pile behind a wall outside the Sinjoh Ruins", []),
    "toxic_plate": ("hidden", "new_bark_town", "new_bark_elms_lab_1f", "Elm's lab bin, after the Hive Badge", ["badge:hive"]),
    "mind_plate": ("gift", "saffron_city", "saffron_mr_psychic_house", "Show a final-stage Psychic Pokémon in Mr. Psychic's house", []),
    "zap_plate": ("hidden", "power_plant", "route_10_power_plant_repaired", "The Power Plant's bookcase, once it runs again", ["flag:expn_card"]),
    "meadow_plate": ("gift", "route_39", "route_39", "From the dancing girl on Route 39 (show her a Bellossom)", []),
    "sky_plate": ("hidden", "mt_silver", "mount_silver_cave_summit", "A snow pile in front of Red", []),
    "earth_plate": ("item_ball", "diglett_s_cave", "diglett_cave", "Diglett's Cave, on a higher ledge", ["field_move:rock_climb"]),
    "insect_plate": ("hidden", "national_park", "national_park", "Where the trainer stood, during the Bug-Catching Contest", []),
    "stone_plate": ("hidden", "pewter_city", "pewter", "A dirt pile right of the Pewter Museum", []),
    "spooky_plate": ("gift", "lavender_town", "lavender", "From a woman in Lavender Town's cemetery", []),
    "dread_plate": ("gift", "olivine_lighthouse", None, "For 15 Poké Balls and a Destiny Knot, in Glitter Lighthouse", []),
    "iron_plate": ("gift", "route_38", "route_38_ecruteak_gatehouse", "From Steven in the Route 38 gatehouse", []),
}
