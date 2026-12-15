"""Spot checks for the Emerald ROM hacks (Emerald Imperium, Inclement Emerald), run by validate.py.

Each check names its source. The hacks document little in their repositories:

- Emerald Imperium: its README (feature list) and the hack's own source files.
- Inclement Emerald: its README only links a PokéCommunity thread, which refuses automated
  reads. The checks use the hack's own source files and in-game text, and nuzlocke.app's
  community route list for the hack (domtronn/nuzlocke.data routes/incem.txt at commit
  6d9e77bea6ab1b43810fff760d90dfd729eb94af, 2023-03-03), quoted below for the places checked.
"""

# nuzlocke.app's incem.txt, the lines for the places checked (species as that file spells them).
INCEM = {
    "route_101": "zigzagoon,poochyena,wurmple,zorua,lillipup,bonsly,audino,beautifly,dustox,swadloon",
    "route_102": "lotad,seedot,bidoof,tympole,gothita,gothorita,ralts,surskit,masquerain,audino,kirlia,bibarel,azumarill,corphish,crawdaunt,goldeen,seaking",
    "petalburg_woods": "shroomish,slakoth,phantump,pidgey,pidgeotto,paras,buneary,pichu,silcoon,cascoon,kakuna,beedrill,metapod,butterfree,"
                       "venipede,pansage,panpour,pansear,morelull,bounsweet,oddish,bellsprout,yanma,croagunk,misdreavus,murkrow,emolga,dewpider,"
                       "audino,pikachu,aipom,cherubi,poliwag,poliwhirl,poliwrath,politoed,slowpoke,slowbro,exeggcute,venonat,trevenant",
    "seaspray_cave": "tynamo,psyduck,zubat,golbat,wooper,quagsire,woobat,stunfisk,eelektrik,wishiwashi,krabby,kingler,binacle,dwebble",
    "dewford_manor": "gastly,solosis,litwick,rattata,hoothoot,mime-jr",
    "granite_cave": "geodude,zubat,makuhita,aron,abra,axew,timburr,mawile,sableye,onix,carbink,cubone,bronzor,nosepass,dwebble,beldum",
    "ashen_woods": "salandit,salazzle,growlithe,pinsir,heracross,scyther,trumbeak,camerupt,noctowl,audino,toucannon",
}
# incem.txt's gifts and statics: place -> species it lists there that a script hands out.
INCEM_SPECIAL = {"littleroot_town": {"cosmog", "chikorita", "cyndaquil", "totodile"}, "mossdeep_city": {"meltan"},
                 "lavaridge_town": {"wynaut"}, "ember_path": {"moltres"}, "meteor_falls": {"jirachi"},
                 "cave_of_origin": {"diancie"}, "shoal_cave": {"articuno"}, "altering_cave": {"mewtwo"},
                 "verdanturf_town": {"happiny"}, "fortree_city": {"karrablast"}, "rustboro_city": {"pawniard"}}
INCEM_BOSSES = ["g1", "r1", "1", "2", "g2", "aa1", "r2", "w1", "3", "mt1", "mm1", "mc1", "4", "5", "as1", "r3", "6", "am1", "mtc", "mtm",
                "r4", "am2", "7", "mt2", "mmc", "as2", "aa2", "8", "w2", "e1", "e2", "e3", "e4", "c"]


def _species_at(D, loc):
    out = set()
    for e in D["enc"]:
        if e["location"] in (loc, f"{loc}_underwater"):
            for m in e["methods"]:
                out |= {s["species"] for s in m["species"]}
    return out


def _party(D, trainer):
    return [(m["species"], m["level"]) for m in D["trainers"][trainer]["party"]]


def spot_checks(game, D, check, land_species, all_wild):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    sp, bosses = D["species"], {b["id"]: b for b in D["bosses"]}
    special = D["special"]
    starter = next(x for x in special if x["type"] == "starter")
    ch = D["types"]["chart"]
    mech = D["g"].get("mechanics") or {}

    if game.startswith("emerald_imperium"):
        easy = game.endswith("_easy")
        fact("README 'Pokemon from Generation 1-9 included': a species from every generation (Bulbasaur 1 ... Fidough 926)",
             all(x in sp for x in ("bulbasaur", "chikorita", "treecko", "turtwig", "snivy", "chespin", "rowlet", "grookey", "fidough")))
        fact("README 'Many typing changes on Pokemon': Luxray is Electric/Dark (gSpeciesInfo)", sp["luxray"]["types"] == ["electric", "dark"])
        fact("README 'Brand new Megas ... the Sinnoh starters, Luxray': their Mega Stones are items, the Megas are not dex entries",
             {"luxrite", "torterrite", "infernapite"} <= {p["item"] for p in D["placements"]} | set(D["items"])
             and not any(s.endswith("_mega") for s in sp))
        fact("src/starter_choose.c: Turtwig, Chimchar, Piplup at Lv5", starter["species_options"] == ["turtwig", "chimchar", "piplup"]
             and starter["level"] == 5)
        fact("Gen 6+ rules (expansion config): Fairy in the chart, Dragon can't touch it, per-move split",
             ch["dragon"]["fairy"] == 0 and ch["fairy"]["dragon"] == 2 and mech.get("category_split") == "per_move"
             and D["moves"]["shadow_ball"]["category"] == "special" and D["moves"]["bite"]["category"] == "physical")
        rox = _party(D, "roxanne_1")
        d = 2 if easy else 0
        fact(f"src/data/trainer_parties.h sParty_Roxanne1: Rhyhorn {14 - d}, Paldean Wooper, Gligar, Nosepass {15 - d}"
             + (" (README 'Easy mode': bosses 2 levels lower)" if easy else ""),
             rox == [("rhyhorn", 14 - d), ("wooper_paldea", 15 - d), ("gligar", 15 - d), ("nosepass", 15 - d)])
        nose = D["trainers"]["roxanne_1"]["party"][3]
        fact("Roxanne's Nosepass: Sturdy, Impish, Berry Juice", (nose["ability"], nose["nature"], nose.get("held_item")) == ("sturdy", "impish", "berry_juice"))
        fact("src/caps.c level caps: Roxanne 15, Norman 59, Juan 82, Champions 85",
             [bosses[b].get("enforced_level_cap") for b in ("roxanne", "norman", "juan", "champion")] == [15, 59, 82, 85])
        fact("Tate & Liza: one double battle against two trainers (trainerbattle_two_trainers)",
             D["trainers"][bosses["tate_and_liza"]["variants"][0]["trainer"]]["double_battle"]
             and len(D["trainers"]["tate_and_liza"]["party"]) == len(D["trainers"]["tate"]["party"]) + len(D["trainers"]["liza"]["party"]))
        fact("Elite Four rooms: Sidney, Phoebe, Glacia each draw one of two teams; Cynthia has Drake's room",
             all(len(bosses[b]["variants"]) == 2 for b in ("sidney", "phoebe", "glacia")) and "cynthia" in bosses and "drake" not in bosses)
        fact("Champion's Room: Steven and Wallace together", bosses["champion"]["name"] == "Champions Steven & Wallace")
        fact("Dawn is a second rival (Route 104, Route 111, Lilycove, Ever Grande)",
             {"dawn_route_104", "dawn_route_111", "dawn_lilycove", "dawn_ever_grande"} <= set(bosses))
        fact("Route 101 land: Shinx among 12 species (src/data/wild_encounters.json)", "shinx" in land_species(D, "route101"))
        fact("No Smogon sets: the app falls back to its in-game heuristic", not D["sets"])
    else:
        strict = game.endswith("_strict")
        fact("src/starter_choose.c: 21 starters, every region's trio from Kanto to Alola", len(starter["species_options"]) == 21
             and starter["species_options"][:3] == ["bulbasaur", "charmander", "squirtle"]
             and starter["species_options"][-3:] == ["rowlet", "litten", "popplio"])
        fact("Rivals: 42 variants (21 starters x Brendan/May) on each fight", len(bosses["rival_rustboro"]["variants"]) == 42)
        caps = [bosses[b].get("enforced_level_cap") for b in ("roxanne", "norman", "juan", "drake")]
        fact("GetLevelCap " + ("levelCapsStrict: Roxanne 14, Norman 45, Juan 70, E4 80" if strict else "levelCapsMore: Roxanne 16, Norman 54, Juan 92, E4 95"),
             caps == ([14, 45, 70, 80] if strict else [16, 54, 92, 95]))
        fact("Boss levels follow the player's highest level (ItemCustomMoves offsets), shown at the cap",
             all("level_scaling" in m for m in D["trainers"]["roxanne_1"]["party"])
             and max(m["level"] for m in D["trainers"]["roxanne_1"]["party"]) == (14 if strict else 16))
        fact("Gen 6+ rules (expansion): Fairy in the chart, Steel resists it, per-move split",
             ch["fairy"]["steel"] == 0.5 and ch["dragon"]["fairy"] == 0 and mech.get("category_split") == "per_move"
             and D["moves"]["moonblast"]["category"] == "special")
        fact("Honey encounters (HoneyWildEncounter): Audino on Route 101, needs Honey",
             any(m["method"] == "honey" and "item:honey" in m["requires"] and any(s["species"] == "audino" for s in m["species"])
                 for e in D["enc"] if e["area"] == "route101" for m in e["methods"]))
        for loc, line in INCEM.items():
            theirs = {x.replace("-", "_") for x in line.split(",")}
            fact(f"nuzlocke.app incem.txt: every {loc} species is in our tables", theirs <= _species_at(D, loc))
        got = {x["location"]: set() for x in special if x.get("location")}
        for x in special:
            if x.get("location"):
                got[x["location"]] |= {x["species"]} if x.get("species") else set(x.get("species_options", []))
        fact("nuzlocke.app incem.txt gifts and statics: Cosmog, Meltan, Wynaut, Moltres, Jirachi, Diancie, Articuno, Mewtwo, trades",
             all(v <= got.get(k, set()) for k, v in INCEM_SPECIAL.items()))
        fact("nuzlocke.app incem.txt boss ids: all 34 map to a boss", sorted(b["nzsav"] for b in D["bosses"] if b.get("nzsav")) == sorted(INCEM_BOSSES))
        fact("Meteor Falls: Courtney and a Grunt, a multi battle with the rival beside you (multi_2_vs_2)",
             "multi battle: your rival" in D["trainers"]["courtney_meteor_falls_and_grunt_meteor_falls"]["notes"]
             and D["trainers"]["courtney_meteor_falls_and_grunt_meteor_falls"]["double_battle"])
        fact("Seven new places (Seaspray Cave, Dewford Meadow and Manor, Verdanturf Glade, Sandstrewn Ruins, Ember Path, Ashen Woods)",
             {"seaspray_cave", "dewford_meadow", "dewford_manor", "verdanturf_meadow", "sandstrewn_ruins", "ember_path", "ashen_woods"}
             <= {l["id"] for l in D["locs"]})
    return c
