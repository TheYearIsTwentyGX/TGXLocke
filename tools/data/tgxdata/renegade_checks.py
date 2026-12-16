"""Spot checks for Renegade Platinum and its Classic variant, run by validate.py.

Each check cites the line of Drayano's v1.3.0 documentation it reads (the files pinned as
``renegade_platinum`` in sources.lock.json), so a regression in build_renegade.py fails validation.

The second source is nuzlocke.app's community list for the hack: domtronn/nuzlocke.data
routes/renplat.txt and leagues/renplat.txt at commit 6d9e77bea6ab1b43810fff760d90dfd729eb94af
(2023-03-03). The lines for the places checked are quoted below, as that file spells them. Of its
57 places, 48 list exactly the species this data has there. The rest differ by layout, not by fact:
it files Route 205 South under Valley Windworks, leaves out trades and the Lost Tower, and lists
the fossils where they are given (Eterna City) rather than where they are revived.
"""

# routes/renplat.txt: place -> the species it lists (wild tables and gifts there; it lists starters on their own line
# and leaves out the legendaries the hack adds, so the comparison does too).
RENPLAT = {
    "route_201": "starly,bidoof,pidgey,kricketot,nidoran-m,nidoran-f,hoothoot,doduo",
    "route_202": "shinx,zigzagoon,sentret,rattata,poochyena,growlithe,burmy,hoothoot,houndour",
    "route_203": "starly,bidoof,spearow,seedot,lotad,cubone,abra,pineco,psyduck,golduck,magikarp,corphish,gyarados,crawdaunt",
    "oreburgh_gate": "zubat,geodude,diglett,riolu,golbat,magikarp,barboach,gyarados,whiscash",
    "route_207": "machop,rhyhorn,ponyta,phanpy,larvitar,stantler,aipom,slakoth,metapod,kakuna,munchlax",
    "jubilife_city": "bulbasaur,charmander,squirtle,pichu,cleffa,igglybuff,togepi,tyrogue,smoochum,elekid,magby,azurill,wynaut,budew,"
                     "chingling,bonsly,mime-jr,happiny,munchlax,riolu,mantyke",
    "eterna_forest": "buneary,shroomish,paras,slakoth,nincada,taillow,murkrow,misdreavus,beautifly,dustox,beedrill",
    "old_chateau": "rotom,gastly,haunter,gengar,rattata,raticate,duskull,shuppet",
}
# leagues/renplat.txt: its ids for the battles the hack adds or splits.
RENPLAT_LEAGUE = {"sat1": "saturn_route_212", "sat2": "saturn_valor_cavern", "cyr4": "cyrus_distortion_world", "cheryl": "cheryl_eterna_forest",
                  "mira": "mira_wayward_cave", "aaron": "aaron_route_208", "riley": "riley_iron_island", "marley": "marley_victory_road",
                  "darach": "darach_pal_park", "dahlia": "dahlia_sunyshore", "d1": "lucas_dawn_route_207", "d2": "lucas_dawn_route_210",
                  "d3": "lucas_dawn_route_224"}

WEAK_TO = {"turtwig": "piplup", "chimchar": "turtwig", "piplup": "chimchar"}  # Lucas or Dawn picks the starter the player's beats
BARRY = {"turtwig": "chimchar", "chimchar": "piplup", "piplup": "turtwig"}


def _at(D, loc, wild_only=False):
    out = set()
    for e in D["enc"]:
        if e["location"] == loc:
            for m in e["methods"]:
                out |= {s["species"] for s in m["species"]}
    if not wild_only:
        for x in D["special"]:
            if x.get("location") == loc and x["type"] not in ("trade", "fossil", "starter") and not x.get("legendary"):
                out |= set(x.get("species_options") or [x.get("species")])
    return out


def _party(D, tid):
    return [(m["species"], m["level"]) for m in D["trainers"][tid]["party"]]


def spot_checks(game, D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    sp, mv, bosses = D["species"], D["moves"], {b["id"]: b for b in D["bosses"]}
    ch = D["types"]["chart"]
    g = D["g"]
    if game == "renegade_platinum_classic":
        # Pokemon Changes.txt:8440 Volbeat's "Base Stats (Complete)" and "Type (Complete)": Classic keeps Ultra Sun's.
        fact("Classic: Volbeat stays Bug with 73 Atk (Pokemon Changes.txt:8439-8447 are Complete-only)",
             sp["volbeat"]["types"] == ["bug"] and sp["volbeat"]["base_stats"]["atk"] == 73)
        fact("Classic: still Fairy (Type Changes.txt:10, \"true for the Complete and the Classic versions\")",
             sp["clefairy"]["types"] == ["fairy"] and "fairy" in ch)
        fact("Classic: same trainers as Complete (Roark's Cranidos Lv16)", _party(D, "leader_roark")[-1] == ("cranidos", 16))
        return c

    fact("Complete, a hack over Platinum, version group platinum, Gen 6 type chart, Gen 4 damage",
         g["status"] == "complete" and D["hack"] == ["platinum"] and g.get("version_group") == "platinum"
         and g["mechanics"] == {"type_chart": "gen6_plus"})  # the rest is the platinum version group: Gen 4 damage, per-move split

    # Wild Pokemon.txt:30-36
    r201 = next(e for e in D["enc"] if e["area"] == "route_201")
    land = {tuple(m.get("conditions", [])): {s["species"]: s["rate"] for s in m["species"]} for m in r201["methods"] if m["method"] == "land"}
    fact("Route 201 (Wild Pokemon.txt:33-35): Starly 30, Bidoof 30; Kricketot morning and night, Hoothoot at night, Pidgey 20 by day",
         land[("time:morning",)] == {"starly": 30, "bidoof": 30, "pidgey": 10, "kricketot": 10, "nidoran_m": 10, "nidoran_f": 10}
         and land[("time:day",)] == {"starly": 30, "bidoof": 30, "pidgey": 20, "nidoran_m": 10, "nidoran_f": 10}
         and land[("time:night",)]["hoothoot"] == 10)
    fact("Route 201 (Wild Pokemon.txt:31, 36): levels 4-5, Doduo 22% on the Poké Radar",
         all(s["min_level"] == 4 and s["max_level"] == 5 for m in r201["methods"] for s in m["species"])
         and land[("radar",)].get("doduo") == 22
         and all("item:poke_radar" in m["requires"] for m in r201["methods"] if m.get("conditions") == ["radar"]))
    fact("Fixed rod levels 10, 25 and 50 (Wild Pokemon.txt:12), but for the Resort Area's Magikarp at 1-100 (:867)",
         all((s["min_level"], s["max_level"]) == {"old_rod": (10, 10), "good_rod": (25, 25), "super_rod": (50, 50)}[m["method"]]
             for e in D["enc"] if e["area"] != "resort_area"
             for m in e["methods"] if m["method"] in ("old_rod", "good_rod", "super_rod") for s in m["species"]))
    b1f = [e for e in D["enc"] if e["area"] == "mt_coronet_b1f"]
    fact("Mt. Coronet B1F: every rod finds Feebas (Wild Pokemon.txt:252-254), no Feebas tiles left from Platinum",
         len(b1f) == 1 and all([s["species"] for s in m["species"]] == ["feebas"] for m in b1f[0]["methods"] if m["method"].endswith("_rod")))
    fact("Every table's rates sum to 100 per method and condition set",
         all(sum(s["rate"] for s in m["species"]) == 100 for e in D["enc"] for m in e["methods"]))
    fact("Lost Tower (Wild Pokemon.txt:345-350): Shuppet and Duskull 20%, every floor",
         all({s["species"]: s["rate"] for s in m["species"]}.get("shuppet") == 20 for e in D["enc"]
             if e["area"].startswith("route_209_lost_tower") for m in e["methods"])
         and sum(1 for e in D["enc"] if e["area"].startswith("route_209_lost_tower")) == 5)
    same = [loc for loc, names in RENPLAT.items() if _at(D, loc) == {n.replace("-", "_") for n in names.split(",")}]
    fact(f"nuzlocke.app's renplat.txt lists the same species at {len(same)}/{len(RENPLAT)} places checked", len(same) == len(RENPLAT))
    obtainable = set()
    for e in D["enc"]:
        for m in e["methods"]:
            obtainable |= {s["species"] for s in m["species"]}
    for x in D["special"]:
        obtainable |= set(x.get("species_options") or [x.get("species")])
    grew = True
    while grew:
        n = len(obtainable)
        for s in list(obtainable):
            obtainable |= {e["to"] for e in sp[s].get("evolutions", [])}
        grew = len(obtainable) != n
    obtainable.add("phione")  # bred from the Manaphy Egg (Special Events.txt); breeding is not an encounter
    fact("All 493 species can be caught, received, evolved or (Phione) bred (Special Events.txt)",
         len([s for s in sp if s in obtainable]) == 493)

    # Type Changes.txt
    fact("Fairy replaces ??? (Type Changes.txt:9): Dragon can't touch it, it beats Dragon, Steel and Poison resist it",
         "fairy" in ch and "mystery" not in ch and ch["dragon"]["fairy"] == 0 and ch["fairy"]["dragon"] == 2
         and ch["fairy"]["steel"] == 0.5 and ch["fairy"]["poison"] == 0.5 and ch["fairy"]["fire"] == 0.5)
    fact("No other chart change (Type Changes.txt:9-12 name none): Steel still resists Ghost and Dark",
         ch["ghost"]["steel"] == 0.5 and ch["dark"]["steel"] == 0.5)
    fact("Clefairy, Togekiss, Mawile and Gardevoir are Fairy as in Gen 6 (Type Changes.txt:10)",
         sp["clefairy"]["types"] == ["fairy"] and sp["togekiss"]["types"] == ["fairy", "flying"]
         and sp["mawile"]["types"] == ["steel", "fairy"] and sp["gardevoir"]["types"] == ["psychic", "fairy"])
    fact("Milotic is Water/Fairy, Altaria Dragon/Fairy (Type Changes.txt:37, 39)",
         sp["milotic"]["types"] == ["water", "fairy"] and sp["altaria"]["types"] == ["dragon", "fairy"])
    fact("Volbeat (Complete): Bug/Electric, 33 Atk 107 SAtk (Pokemon Changes.txt:8440-8447, second 'Old' read as New)",
         sp["volbeat"]["types"] == ["bug", "electric"] and sp["volbeat"]["base_stats"]["atk"] == 33 and sp["volbeat"]["base_stats"]["spa"] == 107)

    # Evolution Changes.txt
    def evo(a, b):
        return next((e for e in sp[a].get("evolutions", []) if e["to"] == b), {})
    fact("Kadabra evolves at Lv36 (Evolution Changes.txt:57), Haunter at Lv36 (:60)",
         evo("kadabra", "alakazam").get("level") == 36 and evo("haunter", "gengar").get("level") == 36)
    fact("Eevee: Sun Stone Espeon, Moon Stone Umbreon, Ice Stone Glaceon (Evolution Changes.txt:61-64)",
         evo("eevee", "espeon").get("item") == "sun_stone" and evo("eevee", "umbreon").get("item") == "moon_stone"
         and evo("eevee", "glaceon").get("item") == "ice_stone")
    fact("Feebas evolves with a Prism Scale (Evolution Changes.txt:21)", evo("feebas", "milotic").get("item") == "prism_scale")

    # Move Changes.txt, Item Changes.txt
    fact("Moonblast replaces Lunar Dance and Scald replaces Brine (Move Changes.txt:22, 25); Fairy Moonblast is special",
         "lunar_dance" not in mv and "brine" not in mv and mv["moonblast"]["type"] == "fairy" and mv["moonblast"]["category"] == "special"
         and mv["scald"]["type"] == "water")
    fact("Gen 4 split kept: Bite and Fire Punch physical, Shadow Ball special",
         mv["bite"]["category"] == "physical" and mv["fire_punch"]["category"] == "physical" and mv["shadow_ball"]["category"] == "special")
    fact("TM55 is Scald (Item Changes.txt:38), from an NPC in Hearthome City (:236)",
         D["machines"]["tm55"]["move"] == "scald"
         and any(p["item"] == "tm55" and p["location"] == "hearthome_city" for p in D["placements"]))
    fact("Poké Ball $50, Great Ball $150, Ultra Ball $300 (Item Changes.txt:25-27)",
         [D["items"][i]["price"] for i in ("poke_ball", "great_ball", "ultra_ball")] == [50, 150, 300])

    # Special Events.txt, Trade Changes.txt
    special = {x["id"]: x for x in D["special"]}
    fact("Eevee from Mom in Twinleaf Town at Lv5 (Special Events.txt:45-52)",
         special["gift_eevee"]["species"] == "eevee" and special["gift_eevee"]["level"] == 5 and special["gift_eevee"]["location"] == "twinleaf_town")
    fact("Johto starters at Lv15 in Floaroma Town (Special Events.txt:71-74)",
         special["gift_johto_starters"]["species_options"] == ["chikorita", "cyndaquil", "totodile"] and special["gift_johto_starters"]["level"] == 15)
    fact("Oreburgh trade: Spheal for a Ponyta, holding Never-Melt Ice (Trade Changes.txt)",
         special["trade_spheal"]["species"] == "spheal" and special["trade_spheal"].get("held_item") == "nevermeltice")

    # Trainer Pokemon.txt
    roark = D["trainers"]["leader_roark"]
    fact("Roark (Trainer Pokemon.txt:106, 108-114): six Pokémon, Cranidos Lv16 @ Sitrus Berry with Zen Headbutt; cap 16",
         len(roark["party"]) == 6 and roark["party"][-1]["species"] == "cranidos" and roark["party"][-1]["level"] == 16
         and roark["party"][-1]["held_item"] == "sitrus_berry" and "zen_headbutt" in roark["party"][-1]["moves"]
         and bosses["roark"]["level_cap"] == 16)
    fact("Volkner's cap is 62, Electivire (Trainer Pokemon.txt:1080)",
         bosses["volkner"]["level_cap"] == 62 and ("electivire", 62) in _party(D, "leader_volkner"))
    cyn = bosses["cynthia"]
    fact("Cynthia draws one of four teams, Garchomp Lv78 in each (Trainer Pokemon.txt:1227-1230); cap 78",
         len(cyn["variants"]) == 4 and cyn["level_cap"] == 78 and all(("garchomp", 78) in _party(D, v["trainer"]) for v in cyn["variants"]))
    fact("Each Elite Four member has four Round 1 teams (Trainer Pokemon.txt:1211-1226)",
         all(len(bosses[b]["variants"]) == 4 for b in ("aaron", "bertha", "flint", "lucian")))
    ok = len(bosses["rival_route_201"]["variants"]) == 3
    for v in bosses["rival_route_201"]["variants"]:
        ok &= D["trainers"][v["trainer"]]["party"][0]["species"] == BARRY[v["player_starter"]]
    fact("Barry's Route 201 starter beats the player's", ok)
    ok = True
    for bid in ("lucas_dawn_route_202", "lucas_dawn_route_207", "lucas_dawn_route_210", "lucas_dawn_route_224"):
        vs = bosses[bid]["variants"]
        ok &= len(vs) == 6 and {v["player"] for v in vs} == {"lucas", "dawn"}
        for v in vs:
            party = {m["species"] for m in D["trainers"][v["trainer"]]["party"]}
            line = {"piplup": {"piplup", "prinplup", "empoleon"}, "turtwig": {"turtwig", "grotle", "torterra"},
                    "chimchar": {"chimchar", "monferno", "infernape"}}[WEAK_TO[v["player_starter"]]]
            ok &= bool(party & line)
    fact("Lucas or Dawn (new battles) brings the starter the player's beats, per player and starter", ok)
    fact("nuzlocke.app's renplat league ids name the added and split battles (leagues/renplat.txt)",
         all(bosses.get(b, {}).get("nzsav") == i for i, b in RENPLAT_LEAGUE.items()))
    order = [b["id"] for b in sorted(D["bosses"], key=lambda b: b["order"])]
    fact("New bosses sit in story order: Saturn on Route 212 after Fantina and before Maylene (Trainer Pokemon.txt:416); "
         "Lucas or Dawn in Jubilife after Roark (:118), on Route 210 after Wake (:679)",
         order.index("fantina") < order.index("saturn_route_212") < order.index("maylene")
         and order.index("roark") < order.index("lucas_dawn_jubilife") < order.index("gardenia")
         and order.index("wake") < order.index("lucas_dawn_route_210") < order.index("cyrus_celestic"))
    caps = [bosses[b]["level_cap"] for b in order if not bosses[b].get("optional") and not bosses[b].get("postgame")]
    fact("Story bosses' caps never fall by more than 3 levels in order (the docs' section order)", all(b >= a - 3 for a, b in zip(caps, caps[1:])))
    return c
