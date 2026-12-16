"""Spot checks for Blaze Black 2 Redux and Volt White 2 Redux and their Challenge Modes, run by validate.py.

Each check cites the line of Drayano's v1.4.1 documentation it reads (the files pinned as ``bbvw2_redux`` in
sources.lock.json), so a regression in build_redux.py fails validation.

The second source is nuzlocke.app's community lists for the hack (domtronn/nuzlocke.data ``routes/blazevolt2.txt``
and ``leagues/blazevolt2.txt``, sha-pinned beside the docs). Checked when the cache has them (``redux.py``
fetches them); what they show:

- Places: of the 58 places it lists with Pokémon, 56 have every species it names here too. It files the Relic
  Castle's lower floors (reached from the PWT) under Relic Passage, and lists the Sinnoh starters in Anville Town
  as well as Driftveil City, where Gift Pokemon.txt puts the Hoenn trio. Its one list serves both versions, so
  Volt White 2 lacks its Route 4 Mandibuzz (Braviary there).
- Normal Mode bosses: every team it lists equals the docs' (species and levels), apart from form names.
- Challenge Mode bosses: its Brycen (Delibird for Cryogonal) and Burgh (Yanmega, Scyther and Durant) teams are an
  older revision than v1.4.1's; it files the battles that share a team between modes (Colress, Rood, Zinzolin,
  Charles, the Subway Bosses, the weather trainers) under one id at Normal Mode levels.
"""

from collections import Counter

# Trainer Changes.txt:96-108 and :118-139: the docs' level guides (Normal Mode; Challenge Mode, bosses only).
NORMAL_GUIDE = {"cheren": 13, "roxie": 20, "burgh": 27, "elesa": 36, "clay": 43, "skyla": 52, "drayden": 60, "marlon": 64,
                "ghetsis": 68, "shauntal": 74, "grimsley": 74, "caitlin": 74, "marshal": 74, "iris": 75}
CHALLENGE_GUIDE = {"hugh_floccesy": 11, "roxanne": 13, "cheren": 14, "brawly": 20, "roxie": 21, "brycen": 23, "wattson": 29,
                   "burgh": 29, "colress_route_4": 30, "lenora": 33, "ingo_emmet": 36, "flannery": 37, "elesa": 38, "charles": 39,
                   "rood": 41, "norman": 44, "clay": 45, "hugh_route_6": 47, "juan": 54, "skyla": 55,
                   "bianca_reversal_mountain": 56, "hugh_undella": 58, "zinzolin_lacunosa": 60, "benga": 62, "winona": 63,
                   "drayden": 64, "zinzolin_opelucid": 64, "tate_liza": 67, "marlon": 68, "zinzolin_frigate": 68,
                   "zinzolin_giant_chasm": 70, "colress_giant_chasm": 70, "ghetsis": 72, "lance": 76, "hugh_victory_road": 77,
                   "shauntal": 78, "grimsley": 78, "caitlin": 78, "marshal": 78, "iris": 79}
# Where the guide and the teams disagree, the teams win; these are the docs' own slips, listed so a new one fails.
GUIDE_SLIPS = {"normal": {"drayden"}, "challenge": {"wattson", "lenora", "hugh_route_6"}}


def _party(D, tid):
    return [(m["species"], m["level"]) for m in D["trainers"][tid]["party"]]


def _table(D, area, method, cond=()):
    for e in D["enc"]:
        if e["area"] == area:
            for m in e["methods"]:
                if m["method"] == method and tuple(m.get("conditions", ())) == tuple(cond):
                    return {s["species"]: s["rate"] for s in m["species"]}, m
    return None, None


def _nz(game, D, fact):
    try:
        from . import redux as R
        nz = R.read_nz(offline=True)
    except Exception:  # the cache lacks nuzlocke.app's files: skip, as other cross-checks do
        return
    league = R.parse_nz_league(nz["leagues/blazevolt2.txt"])
    challenge = game.endswith("_challenge")
    same, compared = 0, 0
    for b in D["bosses"]:
        nzid = b.get("nzsav")
        if nzid not in league or (challenge and not nzid.endswith("_c")):
            continue
        compared += 1
        theirs = {(s.split(">")[0].replace("-", "_").split("_")[0] if s.startswith(("rotom", "darmanitan")) else s.replace("-", "_"), lv)
                  for s, lv, _ in league[nzid]}
        ours = {(sp, lv) for v in b["variants"] for sp, lv in _party(D, v["trainer"])}
        same += theirs == ours
    if challenge:
        fact(f"nuzlocke.app's Challenge teams (leagues/blazevolt2.txt, *_c) equal the docs' for {same}/{compared} bosses; "
             "its Brycen and Burgh are an older revision", same == compared - 2)
    else:
        fact(f"nuzlocke.app's Normal teams (leagues/blazevolt2.txt) equal the docs' for {same}/{compared} bosses", same == compared)
        places, _ = R.parse_nz_routes(nz["routes/blazevolt2.txt"])
        names = {R.key(l["name"]): l["id"] for l in D["locs"]}
        ok, total, odd = 0, 0, []
        for name, sp, line in places:
            lid = names.get(R.key(name))
            if not lid or not sp:
                continue
            ours = {s["species"] for e in D["enc"] if e["location"] == lid for m in e["methods"] for s in m["species"]}
            ours |= {x for s in D["special"] if s.get("location") == lid for x in (s.get("species_options") or [s.get("species")])}
            theirs = {s.replace("-", "_").split("_")[0] if s.startswith(("basculin", "deerling", "unown", "darmanitan", "rotom"))
                      else s.replace("-", "_") for s in sp}
            total += 1
            if theirs <= ours:
                ok += 1
            else:
                odd.append(name)
        fact(f"nuzlocke.app's routes/blazevolt2.txt: {ok}/{total} places have every species it lists "
             f"(not: {', '.join(odd)})", total >= 58 and set(odd) <= {"Relic Passage", "Anville Town", "Route 4"})


def spot_checks(game, D, check):
    c = []

    def fact(name, cond):
        c.append((name, bool(cond)))
        check(cond, f"[{game}] spot check failed: {name}")

    sp, mv, bosses, g = D["species"], D["moves"], {b["id"]: b for b in D["bosses"]}, D["g"]
    ch = D["types"]["chart"]
    blaze = game.startswith("blaze")
    challenge = game.endswith("_challenge")

    if challenge:
        fact("Challenge Mode: an overlay on the Redux game, listed with the ROM hacks (no hack.mode)",
             D["hack"][-1] == game.removesuffix("_challenge") and not g["hack"].get("mode"))
        fact("Cheren's Challenge team (Trainer Changes.txt:422-428): six Pokémon, Munchlax Lv14 @ Oran Berry; cap 14",
             len(_party(D, bosses["cheren"]["variants"][0]["trainer"])) == 6 and bosses["cheren"]["level_cap"] == 14
             and ("munchlax", 14) in _party(D, bosses["cheren"]["variants"][0]["trainer"]))
        fact("Lenora fights alongside Hawes, a double battle (Trainer Changes.txt:1011-1017)",
             ("gigalith", 31) in _party(D, bosses["lenora"]["variants"][0]["trainer"])
             and D["trainers"][bosses["lenora"]["variants"][0]["trainer"]]["double_battle"])
        fact("Lance is required at the end of Victory Road, Lv76 (Trainer Changes.txt:3321; Legendary Locations.txt:105)",
             "lance" in bosses and not bosses["lance"].get("optional") and bosses["lance"]["level_cap"] == 76
             and bosses["ghetsis"]["order"] < bosses["lance"]["order"] < bosses["shauntal"]["order"])
        fact("Shared teams gain the section's shift: Route 20's first Youngster +1 (Trainer Changes.txt:221)",
             all(p["level"] >= 4 for t in D["trainers"].values() if t["location"] == "route_20" for p in t["party"]))
        off = {b for b, lv in CHALLENGE_GUIDE.items() if bosses[b]["level_cap"] != lv}
        fact(f"Caps follow the docs' Challenge guide (Trainer Changes.txt:118-169) but for its own slips {sorted(GUIDE_SLIPS['challenge'])}",
             off == GUIDE_SLIPS["challenge"])
        fact("Subway Bosses Lv36: Nimbasa's '+2 on Challenge mode' (Trainer Changes.txt:1004) applies to them",
             bosses["ingo_emmet"]["level_cap"] == 36)
        _nz(game, D, fact)
        return c

    fact("A preview overlay on Black 2 or White 2 with the Gen 6 chart (Important and General Information.txt:37)",
         g["status"] == "preview" and D["hack"] == [("black_2" if blaze else "white_2")] and g["mechanics"] == {"type_chart": "gen6_plus"})
    fact("Fairy is a type; Steel no longer resists Ghost or Dark; Fairy beats Dragon (Important and General Information.txt:37)",
         "fairy" in ch and ch["ghost"]["steel"] == 1 and ch["dark"]["steel"] == 1 and ch["fairy"]["dragon"] == 2 and ch["dragon"]["fairy"] == 0)
    fact("Clefairy and Togekiss are Fairy as of X and Y (Pokemon Changes.txt:12)",
         sp["clefairy"]["types"] == ["fairy"] and sp["togekiss"]["types"] == ["fairy", "flying"])
    fact("Charizard is Fire/Dragon, Defiant / Blaze, hidden Solar Power (Pokemon Changes.txt:270-279)",
         sp["charizard"]["types"] == ["fire", "dragon"] and sp["charizard"]["abilities"] == ["defiant", "blaze"]
         and sp["charizard"]["hidden_ability"] == "solar_power")
    fact("Venusaur: 80/87/85/103/100/80 (Pokemon Changes.txt:144-146)",
         list(sp["venusaur"]["base_stats"].values()) == [80, 87, 85, 103, 100, 80])
    fact("Bulbasaur: Solar Power / Overgrow, hidden Chlorophyll (Pokemon Changes.txt:69-71); Vine Whip at 4",
         sp["bulbasaur"]["abilities"] == ["solar_power", "overgrow"] and sp["bulbasaur"]["hidden_ability"] == "chlorophyll"
         and [4, "vine_whip"] in D["learn"]["bulbasaur"]["level_up"])
    fact("Sword and Shield baseline where the docs change nothing: Clefable 95 SAtk, Alakazam 95 SDef (Pokemon Changes.txt:17)",
         list(sp["clefable"]["base_stats"].values()) == [95, 70, 73, 95, 90, 60] and sp["alakazam"]["base_stats"]["spd"] == 95)
    fact("26 moves replaced (Move Changes.txt:27-52): Sand Tomb is Accelerock, Submission is Play Rough",
         "sand_tomb" not in mv and "submission" not in mv and mv["accelerock"]["type"] == "rock"
         and mv["play_rough"]["type"] == "fairy" and mv["play_rough"]["category"] == "physical")
    fact("Charm is Fairy, Cut is Grass, Rock Climb is Rock with 80 power, 95 accuracy (Move Changes.txt:60-73)",
         mv["charm"]["type"] == "fairy" and mv["cut"]["type"] == "grass" and mv["rock_climb"]["type"] == "rock"
         and mv["rock_climb"]["power"] == 80 and mv["rock_climb"]["accuracy"] == 95)
    fact("TM19 is Giga Drain at Village Bridge (Item Changes.txt:1189); TM51 Wave Crash from Marlon (:1221)",
         D["machines"]["tm19"]["move"] == "giga_drain" and D["machines"]["tm51"]["move"] == "wave_crash"
         and any(p["item"] == "tm19" and p["location"] == "village_bridge" for p in D["placements"])
         and any(p["item"] == "tm51" and "badge:wave" in p["requires"] for p in D["placements"]))
    fact("The Super Rod is on Route 20 from the start (Item Changes.txt:121)",
         any(p["item"] == "super_rod" and p["location"] == "route_20" and not p["requires"] for p in D["placements"]))

    def evo(a, b):
        return next((e for e in sp[a].get("evolutions", []) if e["to"] == b), {})
    fact("Kadabra and Haunter evolve with a Link Cable (Evolution Changes.txt:34, 41); Eevee into Espeon with a Sun Stone (:50)",
         evo("kadabra", "alakazam").get("item") == "link_cable" and evo("haunter", "gengar").get("item") == "link_cable"
         and evo("eevee", "espeon").get("item") == "sun_stone")
    fact("Shelmet evolves with a Reaper Cloth, or with Karrablast in the party (Evolution Changes.txt:115-116)",
         {(e["method"], e.get("item"), e.get("condition")) for e in sp["shelmet"]["evolutions"]}
         == {("item", "reaper_cloth", None), ("level", None, "party_karrablast")})

    r19, _ = _table(D, "route_19", "land")
    fact("Route 19 grass (Wild Area Changes.txt:56-66): Patrat and Purrloin 20%, Starly 10%, Lv3-5",
         r19 and r19.get("patrat") == 20 and r19.get("purrloin") == 20 and r19.get("starly") == 10)
    r20 = {tuple(m.get("conditions", ())) for e in D["enc"] if e["area"] == "route_20" for m in e["methods"] if m["method"] == "land"}
    fact("Route 20 has a grass table per season (Wild Area Changes.txt:90, 129, 168, 207)",
         r20 == {("season:spring",), ("season:summer",), ("season:autumn",), ("season:winter",)})
    surf, m = _table(D, "route_20", "rippling_water", ("season:spring",))
    fact("A lone row read into its column: Route 20's surfing Dragonair is the dark spots' (Wild Area Changes.txt:115-118)",
         surf and "dragonair" in surf and not m.get("approximate"))
    fact("Every table sums to 100; the docs' tables that do not are scaled and marked approximate",
         all(sum(s["rate"] for s in m["species"]) == 100 for e in D["enc"] for m in e["methods"]))
    fact("The Virbank Complex's inner area has dark grass (Wild Area Changes.txt:338)",
         _table(D, "virbank_complex_inner", "dark_grass")[0] is not None)

    special = {x["id"]: x for x in D["special"]}
    fact("Hoenn starters in Anville Town, Sinnoh's in Driftveil City (Gift Pokemon.txt:126-140)",
         special["hoenn_starter"]["location"] == "anville_town" and special["sinnoh_starter"]["location"] == "driftveil_city")
    fact("Route 4's version bird: Mandibuzz in Blaze Black 2, Braviary in Volt White 2 (Wild Area Changes.txt:441-442)",
         special["route_4_bird"]["species"] == ("mandibuzz" if blaze else "braviary"))
    fact("Togepi for a Meowth, holding a Metronome (Trade Changes.txt:20-30)",
         special["trade_togepi"]["species"] == "togepi" and special["trade_togepi"]["requested_species"] == "meowth"
         and special["trade_togepi"]["held_item"] == "metronome")
    fact("All 649 species can be caught, received or evolved (Important and General Information.txt)",
         all(s["obtainable"] for s in sp.values()))

    cheren = bosses["cheren"]
    fact("Cheren (Trainer Changes.txt:416-420): four Pokémon, Lillipup Lv13 @ Oran Berry; cap 13",
         _party(D, cheren["variants"][0]["trainer"]) == [("minccino", 11), ("pidove", 11), ("lillipup", 13), ("munchlax", 11)]
         and cheren["level_cap"] == 13)
    fact("Iris (Trainer Changes.txt:3450-3456): Dragonite Lv73 with Multiscale; cap 75",
         bosses["iris"]["level_cap"] == 75 and D["trainers"][bosses["iris"]["variants"][0]["trainer"]]["party"][0]["ability"] == "multiscale")
    hugh = bosses["hugh_floccesy"]
    fact("Hugh at Floccesy Ranch has a team per starter (Trainer Changes.txt:303-320), cap 10 (Pansage's 'lv.19' read as 9)",
         {v["player_starter"] for v in hugh["variants"]} == {"snivy", "tepig", "oshawott"} and hugh["level_cap"] == 10)
    off = {b for b, lv in NORMAL_GUIDE.items() if bosses[b]["level_cap"] != lv}
    fact(f"Caps follow the docs' Normal guide (Trainer Changes.txt:96-108) but for its own slip {sorted(GUIDE_SLIPS['normal'])}",
         off == GUIDE_SLIPS["normal"])
    fact("Optional fights are mini-bosses: the Hoenn leaders, the Subway Bosses, the weather trainers",
         all(bosses[b]["kind"] == "mini_boss" and bosses[b].get("optional") for b in ("roxanne", "ingo_emmet", "weather_caroll")))
    fact("No Lance outside Challenge Mode (Legendary Locations.txt:105)", "lance" not in bosses)
    n_castle = [t for t in D["trainers"].values() if t["location"] == "victory_road" and t["name"] == "N"]
    fact("N's Castle: only this version's N (Trainer Changes.txt:3787-3800)",
         len([t for t in n_castle if t["max_level"] == 100]) == 1)
    _nz(game, D, fact)
    return c
