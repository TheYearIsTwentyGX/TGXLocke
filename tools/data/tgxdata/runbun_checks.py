"""Spot checks for Run & Bun 1.07, run by validate.py.

Each check cites the source it reads, all pinned as ``run_and_bun`` in sources.lock.json:

- the official documentation (Google Drive folder, version 1.07): Mechanic Changes.txt, Trainer Battles.txt and
  "Learnset, Evolution Methods and Abilities.txt", cited by file and line; and the Pokémon Locations and
  Item Locations sheets, cited by sheet and tab;
- dekzeh/runandbundex (the hack's own data files): src/data/wild_encounters.json and the species headers;
- dekzeh/calc and SylmarDev/syl-rnb-calc (both MIT): every trainer set, src/js/data/sets/gen8.js;
- nuzlocke.app's community lists, domtronn/nuzlocke.data routes/emrunbun.txt and leagues/emrunbun.txt at commit
  baf5df5a00b5f0772a9e5c9867ec9fe6b2891278 (2023-04-19). Quoted below as that file spells them.

Measured when this file was written (see <cache>/run_and_bun/build_report.json):
- 95 of the sheet's 96 wild tables equal the wild file; Route 119's surf table differs (noted on that table).
- 1621 of the doc's 1851 trainer Pokémon align with dekzeh/calc, 1623 with the fork. 88 trainers have a Pokémon the
  calculators lack (optional water routes, Route 134, the Abandoned Ship, Gabby & Ty, May's first battle); they say so.
- All 35 of nuzlocke.app's league entries list the same species and levels as this data (by species, ignoring
  the form names it leaves out, such as Zygarde_50_Power_Construct as zygarde-50); its Space Center entry lists
  Maxie's half of the multi battle.
- 59 of nuzlocke.app's 71 route lines list the same species (by species) as this data. The rest differ by layout
  (its Granite Cave is one floor, its Lavaridge egg is vanilla Wynaut) or predate 1.07.
"""

# routes/emrunbun.txt: place -> the species it lists (wild tables and gifts; forms by species).
EMRUNBUN = {
    "route_101": "lillipup,bunnelby,buneary,skitty,zigzagoon-galar,poochyena,starly,pidgey,litleo,deerling",
    "oldale_town": "ponyta,growlithe,houndour,fletchling,sizzlipede,salandit,litleo",
    "route_103": "gossifleur,bounsweet,exeggcute,budew,seedot,lotad,deerling,tentacool,skrelp,chinchou,tentacruel,dragalge,lanturn,ludicolo",
    "route_102": "starly,pidgey,rookidee,fletchling,natu,abra,ralts,surskit,psyduck,remoraid,carvanha,golduck,octillery,floatzel",
    "route_104": "paras,weedle,scatterbug,blipbug,sizzlipede,ekans,salandit,venipede,combee,yanma,ledyba,horsea,remoraid,buizel,krabby,"
                 "clauncher,gyarados,starmie,sharpedo,kingdra",
    "route_106": "spheal,chewtle,shellder,staryu,sealeo,walrein,drednaw,starmie,wailord",
}
# leagues/emrunbun.txt: the ids of its 35 battles, which this data's bosses carry as nzsav.
EMRUNBUN_LEAGUE = {"aq1", "aq2", "aq3", "aq4", "aq5", "aq6", "aq7", "mg1", "mg2", "mg3", "r0", "r1", "r2", "r3", "w1", "mb1", "mb2", "mb3",
                   "1", "2", "3", "4", "5", "6", "7", "8", "e1", "e2", "e3", "e4", "ed1", "ed2", "ed3", "ed4", "ec"}

# Mechanic Changes.txt:59-81, the level cap list: boss -> cap.
CAPS = {"grunt_route_104": 12, "grunt_museum_1": 17, "brawly": 21, "roxanne": 25, "chelle_route_117": 32, "wattson": 35,
        "rival_cycling_road": 38, "norman": 42, "vito_fallarbor": 48, "maxie_mt_chimney": 54, "flannery": 57,
        "shelly_weather_institute": 65, "rival_route_119": 66, "winona": 69, "rival_lilycove": 73, "archie_mt_pyre": 76,
        "maxie_magma_hideout": 79, "matt_aqua_hideout": 81, "tate_and_liza": 85, "archie_seafloor_cavern": 89, "juan": 91,
        "vito_victory_road": 95, "champion": 99}


def _base(s):
    s = s.split(">")[0].replace("-", "_")
    return s.split("_")[0]


def _at(D, loc):
    out = set()
    for e in D["enc"]:
        if e["location"] == loc:
            for m in e["methods"]:
                out |= {s["species"] for s in m["species"]}
    for x in D["special"]:
        if x.get("location") == loc and x["type"] in ("gift", "static", "egg"):
            out |= set(x.get("species_options") or [x.get("species")])
    return out


def _party(D, tid):
    return [(m["species"], m["level"]) for m in D["trainers"][tid]["party"]]


def spot_checks(game, D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    sp, mv, g = D["species"], D["moves"], D["g"]
    bosses = {b["id"]: b for b in D["bosses"]}
    ch = D["types"]["chart"]

    def trainer_of(bid, starter=None):
        return next(v["trainer"] for v in bosses[bid]["variants"] if v["player_starter"] == starter)

    def evo(a, b):
        return next((e for e in sp[a].get("evolutions", []) if e["to"] == b), {})

    fact("A hack over Emerald, version 1.07, nuzlocke.app key emrunbun",
         D["hack"] == ["emerald"] and g["hack"]["version"] == "1.07" and g["version_group"] == "emerald")

    # Mechanic Changes.txt
    m = g["mechanics"]
    fact("Per-move split, Gen 6+ chart and damage (Mechanic Changes.txt:5, 'assume Generation 8 mechanics')",
         m["category_split"] == "per_move" and m["type_chart"] == "gen6_plus" and m["damage_formula"] == "gen6_plus"
         and mv["fire_punch"]["category"] == "physical" and mv["crunch"]["category"] == "physical"
         and mv["shadow_ball"]["category"] == "special")
    fact("Crits are 1.5x (Mechanic Changes.txt:16); EVs removed (:10); no badge stat boosts",
         m["crit_multiplier"] == 1.5 and m["max_ev"] == 0 and m["badge_boosts"] == {})
    fact("Fairy exists: Dragon can't touch it, it beats Dragon, Steel resists it; Steel no longer resists Ghost",
         "fairy" in ch and ch["dragon"]["fairy"] == 0 and ch["fairy"]["dragon"] == 2 and ch["fairy"]["steel"] == 0.5
         and ch["ghost"]["steel"] == 1 and sp["clefairy"]["types"] == ["fairy"])
    methods = {mm["method"] for e in D["enc"] for mm in e["methods"]}
    fact("No Old or Good Rod; the Super Rod table has up to 10 encounters (Mechanic Changes.txt:42)",
         "old_rod" not in methods and "good_rod" not in methods and "super_rod" in methods
         and all(len(mm["species"]) <= 10 for e in D["enc"] for mm in e["methods"] if mm["method"] == "super_rod")
         and not any(p["item"] in ("old_rod", "good_rod") for p in D["placements"]))
    fact("The Super Rod's place is assumed, and says so (no document gives it)",
         any(p["item"] == "super_rod" and "Assumed" in p.get("hint", "") and p.get("notes") for p in D["placements"]))

    # Wild tables: runandbundex src/data/wild_encounters.json, equal to the Pokémon Locations sheet's Route 101 row.
    r101 = [mm for e in D["enc"] if e["location"] == "route_101" for mm in e["methods"]]
    fact("Route 101 grass: Lillipup 20, Bunnelby 20, Buneary/Skitty/Galarian Zigzagoon/Poochyena 10, Starly/Pidgey/Litleo 5, "
         "Deerling 4 + Autumn 1, Lv2-3 (wild_encounters.json; Pokémon Locations)",
         len(r101) == 1 and r101[0]["method"] == "land"
         and {s["species"]: s["rate"] for s in r101[0]["species"]} == {
             "lillipup": 20, "bunnelby": 20, "buneary": 10, "skitty": 10, "zigzagoon_galarian": 10, "poochyena": 10,
             "starly": 5, "pidgey": 5, "litleo": 5, "deerling": 4, "deerling_autumn": 1}
         and all((s["min_level"], s["max_level"]) == (2, 3) for s in r101[0]["species"]))
    fact("Every table's rates sum to 100 per method",
         all(sum(s["rate"] for s in mm["species"]) == 100 for e in D["enc"] for mm in e["methods"]))
    surf119 = [mm for e in D["enc"] if e["location"] == "route_119" for mm in e["methods"] if mm["method"] == "surf"]
    fact("Route 119 surf: the wild file's rates, with a note giving the sheet's (Dragalge and Jellicent swapped)",
         len(surf119) == 1 and "Pokémon Locations" in surf119[0].get("notes", "")
         and {s["species"]: s["rate"] for s in surf119[0]["species"]}["jellicent"] == 30)
    same = [loc for loc, names in EMRUNBUN.items() if {_base(s) for s in _at(D, loc)} == {_base(n) for n in names.split(",")}]
    fact(f"nuzlocke.app's emrunbun.txt lists the same species at {len(same)}/{len(EMRUNBUN)} places checked", len(same) == len(EMRUNBUN))

    # Trainer Battles.txt and the cap list
    fact("Roxanne (Trainer Battles.txt:290-296): Bisharp 23, Zygarde 10% 23, Aurorus 24, Carracosta 24, Lunatone 25, Solrock 25",
         _party(D, trainer_of("roxanne")) == [("bisharp", 23), ("zygarde_10", 23), ("aurorus", 24), ("carracosta", 24),
                                              ("lunatone", 25), ("solrock", 25)])
    rox = D["trainers"][trainer_of("roxanne")]["party"]
    fact("Roxanne's Bisharp: Focus Sash, Naive, Defiant, Iron Head/Knock Off/Brick Break/Grass Knot (Trainer Battles.txt:291; dekzeh/calc)",
         rox[0]["held_item"] == "focus_sash" and rox[0]["nature"] == "naive" and rox[0]["ability"] == "defiant"
         and rox[0]["moves"] == ["iron_head", "knock_off", "brick_break", "grass_knot"] and rox[0]["iv"] == 31)
    fact("Brawly is the first gym (Knuckle Badge), Roxanne the second (Stone Badge): Trainer Battles.txt:173, :290",
         bosses["brawly"].get("badge") == "knuckle" and bosses["roxanne"].get("badge") == "stone"
         and [b["id"] for b in D["bosses"]].index("brawly") < [b["id"] for b in D["bosses"]].index("roxanne"))
    fact("The 23 level caps of Mechanic Changes.txt:59-81, as each boss's enforced cap",
         all(bosses[b]["enforced_level_cap"] == cap for b, cap in CAPS.items()))
    fact("Flannery is a double battle (Trainer Battles.txt:1068 '[Double]')",
         D["trainers"][trainer_of("flannery")]["double_battle"] is True)
    fact("Champion Wallace (Trainer Battles.txt:3164-3170): six Pokémon at Lv100 led by Kyogre @ Blue Orb; cap 99 (Mechanic Changes.txt:81)",
         _party(D, trainer_of("champion"))[0] == ("kyogre", 100)
         and D["trainers"][trainer_of("champion")]["party"][0]["held_item"] == "blue_orb"
         and all(lv == 100 for _, lv in _party(D, trainer_of("champion"))) and bosses["champion"]["enforced_level_cap"] == 99)
    rival = {s: _party(D, trainer_of("rival_route_103", s)) for s in ("turtwig", "chimchar", "piplup")}
    fact("May on Route 103 leads the Hoenn starter strong against yours (leagues/emrunbun.txt r0: torchic|grass, mudkip|fire, treecko|water)",
         rival == {"turtwig": [("torchic", 5)], "chimchar": [("mudkip", 5)], "piplup": [("treecko", 5)]})
    tl = D["trainers"][trainer_of("tate_and_liza")]
    fact("Tate & Liza fought back to back as one boss, eight Pokémon (Trainer Battles.txt, Mossdeep Gym)",
         tl["name"] == "Tate & Liza" and len(tl["party"]) == 8 and "one after the other" in tl.get("notes", ""))
    sc = D["trainers"][trainer_of("maxie_space_center")]
    fact("Space Center: Maxie and Tabitha in a multi battle beside Steven, whose team is in the note (Trainer Battles.txt:2200-2213)",
         sc["double_battle"] and len(sc["party"]) == 6 and "Steven" in sc.get("notes", "") and "Dialga Lv90" in sc["notes"])
    e4 = [b for b in D["bosses"] if b["kind"] == "elite_four"]
    fact("Elite Four: a singles and a doubles team each (Trainer Battles.txt:3132-3163); the doubles are optional, with the rule in a note",
         len(e4) == 8 and sum(1 for b in e4 if b.get("optional")) == 4 and all("at least two" in b.get("notes", "") for b in e4))
    fact("Every boss carries nuzlocke.app's league id (leagues/emrunbun.txt, 35 entries)",
         {b.get("nzsav") for b in D["bosses"]} == EMRUNBUN_LEAGUE)
    doc_only = {t["id"] for t in D["trainers"].values() if "calculators' trainer sets" in (t.get("notes") or "")}
    boss_trainers = {v["trainer"] for b in D["bosses"] for v in b["variants"]}
    fact("Every boss is checked against dekzeh/calc but May's Lv5 starter and Seafloor Archie's Aegislash, which say so",
         boss_trainers & doc_only == {trainer_of("rival_route_103", s) for s in ("turtwig", "chimchar", "piplup")}
         | {trainer_of("archie_seafloor_cavern")})

    # Learnset, Evolution Methods and Abilities.txt
    fact("Kadabra evolves at Lv36 (Learnset...txt:889), Haunter at Lv40 (:1273): no trade evolutions",
         evo("kadabra", "alakazam").get("level") == 36 and evo("haunter", "gengar").get("level") == 40)
    fact("Feebas evolves with a Prism Scale (Learnset...txt:4318)", evo("feebas", "milotic").get("item") == "prism_scale")

    # Item Locations and Pokémon Locations sheets
    fact("TM01 is Struggle Bug, found on Route 120 (Item Locations, TMHMs and Move Tutors)",
         D["machines"]["tm01"]["move"] == "struggle_bug"
         and any(p["item"] == "tm01" and p["location"] == "route_120" for p in D["placements"]))
    fact("Starters Turtwig, Chimchar, Piplup (Pokémon Locations; leagues/emrunbun.txt 'Starter')",
         next(x for x in D["special"] if x["type"] == "starter")["species_options"] == ["turtwig", "chimchar", "piplup"])
    fact("Castform Lv25 is a gift on Route 119; Kubfu Lv5 in Mossdeep (Pokémon Locations, Gifts)",
         any(x["type"] == "gift" and x.get("species") == "castform" and x["level"] == 25 and x["location"] == "route_119" for x in D["special"])
         and any(x["type"] == "gift" and x.get("species") == "kubfu" and x["level"] == 5 and x["location"] == "mossdeep_city" for x in D["special"]))
    gc = [x for x in D["special"] if x["type"] == "game_corner"]
    fact("Game Corner: one choice per badge, ending with Mew, Celebi, Jirachi or Victini after the eighth (Pokémon Locations)",
         len(gc) == 8 and any(x["species_options"] == ["mew", "celebi", "jirachi", "victini"] and "badge:rain" in x["requires"] for x in gc))
    fact("Seven roamers after Archie at the Seafloor Cavern; eleven fossils (Pokémon Locations)",
         sum(1 for x in D["special"] if x["type"] == "roamer" and "boss:archie_seafloor_cavern" in x["requires"]) == 7
         and sum(1 for x in D["special"] if x["type"] == "fossil") == 11)
    return c
