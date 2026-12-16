"""Builds data/games/{ruby,sapphire,emerald} from pret/pokeruby and pret/pokeemerald.

Called from build.py's main() after the FRLG games, with that module passed in as
`B` for its shared helpers (dump, header, clean_text, nice, text_hint, OUT). The
output follows docs/data-schema.md exactly as the FRLG games do; the Hoenn-only
additions are documented there too.
"""

import json
import re
from collections import OrderedDict, defaultdict

from . import hoenn_curated as C
from .decomp import const_to_id, designated_entries, titlecase
from .hoenn import HoennDecomp, HoennPokemonData, HoennWorld, build_hoenn_sprites
from .pokemon import item_id, species_id
from .world import camel_words, map_id

# game id -> (decomp lock key, version define, display name, status)
GAMES = {
    "ruby": ("pokeruby", "RUBY", "Pokémon Ruby", "complete"),
    "sapphire": ("pokeruby", "SAPPHIRE", "Pokémon Sapphire", "complete"),
    "emerald": ("pokeemerald", "EMERALD", "Pokémon Emerald", "complete"),
}
COUNTERPART = {"ruby": "sapphire", "sapphire": "ruby", "emerald": None}

HOENN_NAME_FIXES = [(r"\bStevens\b", "Steven's"), (r"\bBirchs\b", "Birch's"), (r"\bMr Brineys\b", "Mr. Briney's"),
                    (r"\bMr Briney\b", "Mr. Briney"), (r"\bWallys\b", "Wally's"), (r"\bSidneys\b", "Sidney's"),
                    (r"\bPhoebes\b", "Phoebe's"), (r"\bGlacias\b", "Glacia's"), (r"\bDrakes\b", "Drake's"),
                    (r"\bFossil Maniacs\b", "Fossil Maniac's"), (r"\bSs Tidal\b", "S.S. Tidal"), (r"\bSS Tidal\b", "S.S. Tidal"),
                    (r"\bTrick Masters\b", "Trick Master's"), (r"\bCaptains\b", "Captain's"), (r"\bCozmos\b", "Cozmo's"),
                    (r"\bLanettes\b", "Lanette's"), (r"\bMays\b", "May's"), (r"\bBrendans\b", "Brendan's"),
                    (r"\bWinstrates\b", "Winstrates'"), (r"\bGame Freaks\b", "Game Freak's")]


def pick(value, game):
    """A curated value that may differ per game: {game: v}, with Sapphire falling back to Ruby."""
    if isinstance(value, dict) and set(value) <= {"ruby", "sapphire", "emerald"}:
        return value.get(game, value.get("ruby") if game == "sapphire" else None)
    return value


class HoennGameBuild:
    # Curated gifts and statics, matched by map and species; a hack built from a recompiled tree adds its own.
    GIFTS = C.GIFTS
    STATICS = C.STATICS

    def __init__(self, B, game, root, lock, emerald_decomp):
        self.B = B
        self.game = game
        self.lock_key, self.version, self.title, self.status = GAMES[game]
        self.lock = lock
        self.d = HoennDecomp(root, self.version)
        self.p = HoennPokemonData(self.d)
        self.w = HoennWorld(self.d)
        self.emerald = emerald_decomp
        self.out = B.OUT / "games" / game
        self.warnings = []

    def nice(self, name):
        name = self.B.nice(name)
        for a, b in HOENN_NAME_FIXES:
            name = re.sub(a, b, name)
        return name

    # -- prepare --------------------------------------------------------------
    def prepare(self):
        unused = C.UNUSED_MAPS[self.game]
        self.wild = [t for t in self.w.wild_tables() if t["map"] not in unused]
        self.events = self.w.script_events()
        # pokeemerald's scripts and marts name machines by move (ITEM_TM_FIRE_BLAST); the item table says ITEM_TM38.
        self.item_alias = alias = {f"ITEM_{i[:2].upper()}_{m.upper()}": f"ITEM_{i.upper()}" for i, m in self.p.tmhm_order()}
        for e in self.events["item"]:
            e["item"] = alias.get(e["item"], e["item"])
        for m in self.events["mart"]:
            m["items"] = [alias.get(x, x) for x in m["items"]]
        natures = json.loads((self.B.OUT / "shared" / "gen3" / "natures.json").read_text(encoding="utf-8"))["natures"]
        self.nature_ids = [n["id"] for n in natures]

    def check_shared(self, shared_moves, shared_machines):
        """shared/gen3 is shared only if this decomp agrees with it (moves' battle data, TM/HM moves)."""
        allowed = {"nature_power"}  # accuracy 95 in RSE, 0 in FRLG; it never rolls (it calls another move)
        theirs = self.p.move_battle_data()
        for m in shared_moves:
            t = theirs.get(m["id"])
            if t is None:
                raise SystemExit(f"{self.game}: move {m['id']} missing from the decomp")
            diff = [k for k in t if t[k] != m[k]]
            if diff and m["id"] not in allowed:
                raise SystemExit(f"{self.game}: shared/gen3 move {m['id']} differs in {diff}")
        mine = dict(self.p.tmhm_order())
        for mc in shared_machines:
            if mine.get(mc["item"]) != mc["move"]:
                raise SystemExit(f"{self.game}: {mc['item']} is {mine.get(mc['item'])}, shared/gen3 says {mc['move']}")

    # -- locations ------------------------------------------------------------
    def build_locations(self):
        maps = self.w.maps
        groups = self.d.json("data/maps/map_groups.json")
        map_order = {}
        for g in groups["group_order"]:
            for name in groups[g]:
                map_order[name] = len(map_order)
        by_mapsec = defaultdict(list)
        for const, m in maps.items():
            by_mapsec[m["region_map_section"]].append(const)
        wild_maps = {t["map"] for t in self.wild}
        unused = C.UNUSED_MAPS[self.game]
        area_req = C.AREA_REQUIRES[self.game]
        self.map_to_loc, assigned, locs = {}, set(), []
        postgame_extra = C.POSTGAME_BY_GAME[self.game]
        for lid, name, entries, region, req, kind, extra in C.LOCATIONS:
            if extra.get("games") and self.game not in extra["games"]:
                continue
            areas = []
            for entry in entries:
                consts = ([entry] if entry in maps else []) if entry.startswith("MAP_") else \
                    sorted(by_mapsec.get(entry, []), key=lambda c: map_order[maps[c]["name"]])
                for const in consts:
                    if const in assigned or const in unused:
                        continue
                    assigned.add(const)
                    self.map_to_loc[const] = lid
                    a = OrderedDict(id=map_id(const), name=C.AREA_NAMES_BY_GAME.get(self.game, {}).get(const) or C.AREA_NAMES.get(const) or self.nice(camel_words(maps[const]["name"])),
                                    map=const, has_wild_encounters=const in wild_maps)
                    if area_req.get(const):
                        a["requires"] = area_req[const]
                    if const in C.AREA_NOTES:
                        a["notes"] = C.AREA_NOTES[const]
                    areas.append(a)
            if not areas:
                raise SystemExit(f"{self.game}: location {lid} has no maps")
            locs.append(OrderedDict(id=lid, name=name, region=region, kind=kind, requires=list(req),
                                    postgame=region == "event" or lid in C.POSTGAME_LOCATIONS or lid in postgame_extra,
                                    encounter_areas=[a["id"] for a in areas if a["has_wild_encounters"]], areas=areas))
        leftover = sorted(c for c, m in maps.items() if c not in assigned and c not in unused and m["region_map_section"] not in C.EXCLUDED_MAPSECS)
        if leftover:
            raise SystemExit(f"{self.game}: maps not assigned to a location: {leftover}")
        self.locations = locs
        self.loc_by_id = {l["id"]: l for l in locs}
        self.loc_order = {l["id"]: i for i, l in enumerate(locs)}

    def area_of(self, const):
        return map_id(const)

    def loc_of(self, const):
        return self.map_to_loc.get(const)

    def area_name(self, const):
        for l in self.locations:
            for a in l["areas"]:
                if a["map"] == const:
                    return a["name"]
        return map_id(const)

    def requires_for(self, const, extra=()):
        loc = self.loc_by_id.get(self.loc_of(const))
        req = list(loc["requires"]) if loc else []
        for r in C.AREA_REQUIRES[self.game].get(const, []) + list(extra):
            if r not in req:
                req.append(r)
        return req

    # -- encounters -----------------------------------------------------------
    def build_encounters(self):
        seen = defaultdict(int)
        out = []
        underwater = {l["id"] for l in self.locations if l["id"].endswith("_underwater")}
        for t in self.wild:
            const = t["map"]
            seen[const] += 1
            n = seen[const]
            loc = self.loc_of(const)
            if loc is None:
                raise SystemExit(f"{self.game}: wild table on unassigned map {const}")
            entry = OrderedDict(area=self.area_of(const), location=loc, variant="default", requires=[])
            if const == "MAP_ALTERING_CAVE" and n > 1:
                entry["variant"] = f"mystery_gift_{n}"
                entry["requires"] = ["flag:event"]
                entry["notes"] = "Only after a Mystery Gift Altering Cave event changes the cave's species set."
            methods = []
            for key in ("land", "surf", "rock_smash", "old_rod", "good_rod", "super_rod"):
                if key not in t["methods"]:
                    continue
                m = t["methods"][key]
                req = list(C.METHOD_REQUIRES[key])
                rec = OrderedDict(method=key)
                if key == "surf" and loc in underwater:
                    req.append("field_move:dive")
                    rec["notes"] = "Underwater: the seaweed encounters while diving."
                if key == "land":
                    req += C.LAND_REQUIRES.get(const, [])
                    if const in C.LAND_NOTES:
                        rec["notes"] = C.LAND_NOTES[const]
                rec.update(requires=req, encounter_rate=m["encounter_rate"], species=_aggregate(m["slots"]), slots=m["slots"])
                methods.append(rec)
            entry["methods"] = methods
            out.append(entry)
            if const == "MAP_ROUTE119" and n == 1:
                out.append(self.feebas_table(const, loc))
        self.encounters = out

    def feebas_table(self, const, loc):
        f = self.w.feebas()
        methods = []
        for rod in ("old_rod", "good_rod", "super_rod"):
            slots = [OrderedDict(slot=0, species="feebas", min_level=f["min_level"], max_level=f["max_level"], rate=100)]
            methods.append(OrderedDict(method=rod, requires=list(C.METHOD_REQUIRES[rod]), encounter_rate=None,
                                       species=_aggregate(slots), slots=slots))
        return OrderedDict(area=self.area_of(const), location=loc, variant="feebas_tiles", requires=[],
                           special_tiles={"species": "feebas", "tiles": f["spots"], "chance_percent": f["chance_percent"]},
                           notes=f"{f['spots']} random water tiles of Route 119 (fixed per save, moved by the Dewford trend phrase) are Feebas tiles. "
                                 f"Fishing on one with any rod gives Feebas {f['chance_percent']}% of the time; otherwise the default table "
                                 "applies. Slots here list only Feebas (CheckFeebas, src/wild_encounter.c).",
                           methods=methods)

    # -- species --------------------------------------------------------------
    def obtainable(self):
        s = set()
        for t in self.wild:
            if t["map"] == "MAP_ALTERING_CAVE" and t is not next(x for x in self.wild if x["map"] == t["map"]):
                continue
            for m in t["methods"].values():
                s |= {x["species"] for x in m["slots"]}
        s.add("feebas")
        for g in self.events["givemon"] + self.events["egg"] + self.events["static"]:
            sp = g["species"]
            sp = species_id(sp) if sp.startswith("SPECIES_") else sp
            # Johto starters need the full Hoenn dex: they don't count as obtainable for a run.
            if sp not in ("chikorita", "cyndaquil", "totodile"):
                s.add(sp)
        s |= set(C.STARTERS)
        s |= {t["species"] for t in self.w.trades_raw()}
        s |= set(self.w.roamer()["species"])
        return s

    def build_species(self, obtain):
        sp = self.p.species()
        by_id = {s["id"]: s for s in sp}
        prev = {}
        for s in sp:
            for e in s["evolutions"]:
                prev.setdefault(e["to"], s["id"])

        def root(sid):
            while sid in prev:
                sid = prev[sid]
            return sid

        mine = {root(x) for x in obtain[self.game]}
        other = COUNTERPART[self.game]
        theirs = {root(x) for x in obtain[other]} if other else None
        sprites = build_hoenn_sprites(self.d, self.p.species_consts, self.out / "sprites", self.emerald)
        for s in sp:
            s["egg_groups"] = ["undiscovered" if g == "no_eggs_discovered" else g for g in s["egg_groups"]]
            s["evolves_from"] = prev.get(s["id"])
            s["family"] = root(s["id"])
            f = s["family"]
            if theirs is None:
                s["version_exclusive"] = None
            elif f in mine and f not in theirs:
                s["version_exclusive"] = self.game
            elif f in theirs and f not in mine:
                s["version_exclusive"] = other
            else:
                s["version_exclusive"] = None
            s["obtainable"] = f in mine
            s["pokemondb_url"] = f"https://pokemondb.net/pokedex/{self.B.pokemondb_slug(s['id'])}"
            s["sprites"] = {k: f"games/{self.game}/sprites/{v}" for k, v in sprites[s["id"]].items()}
        self.species = sp
        self.species_by_id = by_id

    # -- learnsets ------------------------------------------------------------
    def build_learnsets(self):
        lu, tm, egg = self.p.level_up(), self.p.tmhm(), self.p.egg_moves()
        tut, _ = self.p.tutor()
        out = OrderedDict()
        for s in self.species:
            sid = s["id"]
            chain, x = [sid], sid
            while self.species_by_id[x]["evolves_from"]:
                x = self.species_by_id[x]["evolves_from"]
                chain.append(x)
            egg_src = next((c for c in reversed(chain) if c in egg), None)
            rec = OrderedDict(level_up=[[lvl, mv] for lvl, mv in lu.get(sid, [])], machines=tm.get(sid, []),
                              tutor=tut.get(sid, []), egg=egg.get(egg_src, []) if egg_src else [])
            if egg_src and egg_src != sid:
                rec["egg_moves_from"] = egg_src
            out[sid] = rec
        self.learnsets = out

    # -- special encounters -----------------------------------------------------
    def build_special(self):
        out = []
        g = self.game
        st = C.STARTER
        out.append(OrderedDict(id=st["id"], type="starter", name=st["name"], location="route_101", area="route101",
                               species_options=st["species_options"], level=st["level"], choice_group=st["choice_group"],
                               requires=[], notes=st["notes"], source={"decomp": "special ChooseStarter (data/maps/Route101/scripts.inc)"}))
        team = C.TEAM[g]
        for ev in self.events["givemon"] + self.events["egg"]:
            sp = species_id(ev["species"]) if ev["species"].startswith("SPECIES_") else ev["species"]
            cur = next((c for c in self.GIFTS if c["map"] == ev["map"] and c["species"] == sp), None)
            if not cur:
                raise SystemExit(f"{g}: uncurated gift {sp} ({ev['label']}) on {ev['map']}")
            rec = OrderedDict(id=cur["id"], type=cur["type"], name=cur["name"], location=self.loc_of(ev["map"]), area=self.area_of(ev["map"]),
                              species=sp, level=ev["level"] if isinstance(ev.get("level"), int) else cur.get("level"))
            if "choice_group" in cur:
                rec["choice_group"] = cur["choice_group"]
            if "obtained_at" in cur:
                rec["obtained_at"] = pick(cur["obtained_at"], g)
            rec["requires"] = self.requires_for(ev["map"], cur.get("requires", []))
            rec["notes"] = pick(cur["notes"], g).replace("{team}", team)
            rec["source"] = {"decomp": ev["label"]}
            out.append(rec)
        seen_labels = set()
        statics = sorted(self.events["static"] + self.events["static_event"], key=lambda e: (self.loc_order[self.loc_of(e["map"])], e["label"]))
        per_id = defaultdict(list)
        for ev in statics:
            key = (self.loc_of(ev["map"]), ev["label"], ev["species"])
            if key in seen_labels:
                continue  # pokeruby: both hideout map sets run the same Electrode script
            seen_labels.add(key)
            cands = [c for c in self.STATICS if c["map"] == ev["map"] and c["species"] == ev["species"]]
            cur = next((c for c in cands if c.get("label") and re.search(c["label"], ev["label"])), None) or \
                next((c for c in cands if not c.get("label")), None)
            if not cur:
                raise SystemExit(f"{g}: uncurated static {ev['species']} ({ev['label']}) on {ev['map']}")
            per_id[cur["id"]].append((ev, cur))
        for sid, evs in per_id.items():
            for i, (ev, cur) in enumerate(evs, 1):
                rec = OrderedDict(id=sid if len(evs) == 1 else f"{sid}_{i}", type="static",
                                  name=cur["name"] if len(evs) == 1 else f"{cur['name']} #{i}",
                                  location=self.loc_of(ev["map"]), area=self.area_of(ev["map"]), species=ev["species"], level=ev["level"],
                                  requires=self.requires_for(ev["map"], cur.get("requires", [])))
                for k in ("legendary", "uncatchable", "event_only"):
                    if cur.get(k):
                        rec[k] = cur[k]
                notes = pick(cur.get("notes"), g)
                n_obj = sum(1 for o in self.w.maps[ev["map"]].get("object_events") or []
                            if o.get("script") not in (None, "0x0") and ev["label"] in self.d.reachable(o["script"]))
                if n_obj > 1:
                    notes = f"{notes} {n_obj} of them on this map share this script."
                if notes:
                    rec["notes"] = notes
                rec["source"] = {"decomp": ev["label"]}
                out.append(rec)
        # roamers
        r = self.w.roamer()
        roam_locs = sorted({self.loc_of(m) for m in r["maps"]}, key=lambda l: self.loc_order[l])
        for sp in r["species"]:
            rec = OrderedDict(id=f"roamer_{sp}", type="roamer", name=f"Roaming {titlecase(sp.upper())}", location=None,
                              roam_locations=roam_locs, roam_areas=[map_id(m) for m in r["maps"]], species=sp, level=r["level"])
            if len(r["species"]) > 1:
                rec["choice_group"] = "eon_roamer"
            rec.update(requires=["flag:champion"], legendary=True, notes=pick(C.ROAMER_NOTES, g), source={"decomp": "src/roamer.c"})
            out.append(rec)
        # trades
        table = {t["key"]: t for t in self.w.trades_raw()}
        for ev in self.events["trade"]:
            td = table[ev["trade"]]
            abil = self.species_by_id[td["species"]]["abilities"]
            nick = titlecase(td["nickname"])
            out.append(OrderedDict(id="trade_" + td["species"], type="trade",
                                   name=f"Trade: {nick} ({self.species_by_id[td['species']]['name']})",
                                   location=self.loc_of(ev["map"]), area=self.area_of(ev["map"]), species=td["species"], level=None,
                                   requested_species=td["requested"], nickname=nick, ot_name=titlecase(td["ot_name"]), ot_id=td["ot_id"],
                                   held_item=td["held_item"], ivs=dict(zip(["hp", "atk", "def", "spe", "spa", "spd"], td["ivs"])),
                                   ability=abil[min(td["ability_num"], len(abil) - 1)], nature=self.nature_ids[td["personality"] % 25],
                                   requires=self.requires_for(ev["map"]), notes=C.TRADE_NOTES,
                                   source={"decomp": ("src/data/trade.h " if g == "emerald" else "src/trade.c gIngameTrades ") + ev["trade"]}))
        out.sort(key=lambda x: self.loc_order.get(x["location"], len(self.loc_order)))
        ids = [x["id"] for x in out]
        dup = {i for i in ids if ids.count(i) > 1}
        if dup:
            raise SystemExit(f"{g}: duplicate special ids {dup}")
        self.special = out

    # -- items ----------------------------------------------------------------
    POCKETS = {"POCKET_ITEMS": "items", "POCKET_POKE_BALLS": "poke_balls", "POCKET_TM_HM": "tm_case",
               "POCKET_BERRIES": "berry_pouch", "POCKET_KEY_ITEMS": "key_items"}

    def build_items(self):
        items_json = self.w.items_json
        tmhm = dict(self.p.tmhm_order())
        consts = self.d.consts()
        catalog = []
        for const, it in sorted(items_json.items(), key=lambda kv: consts.get(kv[0], 9999)):
            if const == "ITEM_NONE" or it["english"] in ("????????", ""):
                continue
            iid = item_id(const)
            rec = OrderedDict(id=iid, num=consts.get(const), name=titlecase(it["english"]), price=it["price"],
                              pocket=self.POCKETS.get(it["pocket"], it["pocket"].lower()), key_item=it["pocket"] == "POCKET_KEY_ITEMS",
                              description=self.B.clean_text(it.get("description_english", "")))
            if iid in tmhm:
                rec["machine"] = {"kind": iid[:2], "number": int(iid[2:]), "move": tmhm[iid]}
            if iid in C.KEY_ITEMS:
                rec["unlocks"] = C.KEY_ITEMS[iid]
            catalog.append(rec)
        self.items = catalog
        item_ids = {i["id"] for i in catalog}
        placements, seen = [], set()
        coins = self.game_corner_coins()
        for e in self.events["item"]:
            loc = self.loc_of(e["map"])
            if loc is None or e["item"] == "ITEM_NONE" or not e["item"].startswith("ITEM_"):
                continue
            iid = item_id(e["item"])
            key = (e["map"], iid, e["kind"], e.get("x"), e.get("y"), e["label"] if e["kind"] != "gift" else None)
            if key in seen:
                continue
            seen.add(key)
            method = e["kind"]
            rec = OrderedDict(item=iid, quantity=e["quantity"], method=method, location=loc, area=self.area_of(e["map"]))
            if (e["label"], iid) in coins:
                rec["method"] = "game_corner"
                rec["coins"] = coins[(e["label"], iid)]
            hint = self.text_hint(e.get("text"))
            if hint:
                rec["hint"] = hint
            rec["requires"] = self.requires_for(e["map"])
            if e["kind"] == "hidden":
                rec["coords"] = [e["x"], e["y"]]
            rec["source"] = {"decomp": e["label"]}
            placements.append(rec)
        for mrt in self.events["mart"]:
            loc = self.loc_of(mrt["map"])
            if loc is None:
                continue
            for it in mrt["items"]:
                iid = item_id(it)
                key = (mrt["map"], iid, "mart")
                if key in seen:
                    continue
                seen.add(key)
                placements.append(OrderedDict(item=iid, quantity=None, method="mart", location=loc, area=self.area_of(mrt["map"]),
                                              price=items_json[it]["price"], requires=self.requires_for(mrt["map"]), source={"decomp": mrt["mart"]}))
        placements += self.frontier_exchange()
        for pl in placements:
            assert pl["item"] in item_ids, pl
        placements.sort(key=lambda r: (self.loc_order[r["location"]], r["area"], r["method"], r["item"]))
        self.placements = placements

    def frontier_exchange(self):
        """Emerald's Battle Frontier Exchange Service Corner: items bought with Battle Points.

        Written as method "mart" with a `bp` price instead of `price` (each prize script sets
        VAR_0x8008 to the BP cost and VAR_0x8009 to the item).
        """
        const = "MAP_BATTLE_FRONTIER_EXCHANGE_SERVICE_CORNER"
        if const not in self.w.maps:
            return []
        out = []
        for label, lines in self.d.script_blocks().items():
            if not label.startswith("BattleFrontier_ExchangeServiceCorner_EventScript_"):
                continue
            bp = next((int(m.group(1)) for x in lines if (m := re.match(r"setvar VAR_0x8008,\s*(\d+)$", x))), None)
            item = next((m.group(1) for x in lines if (m := re.match(r"setvar VAR_0x8009,\s*(ITEM_\w+)$", x))), None)
            if bp and item:
                out.append(OrderedDict(item=item_id(item), quantity=None, method="mart", location=self.loc_of(const), area=self.area_of(const),
                                       price=None, bp=bp, requires=self.requires_for(const), source={"decomp": label}))
        return out

    def text_hint(self, label):
        # pokeruby's text labels are addresses (Route104_Text_1C55B9): no hint from those.
        if not label or re.search(r"_Text_\w*[0-9A-F]{5,}", label):
            return None
        hint = self.B.text_hint(label)
        return self.nice(hint) if hint else None

    def game_corner_coins(self):
        """(script label, item) -> coin price for the Mauville Game Corner prize counter.

        The prize scripts check `checkcoins` against a price, then `removecoins N` and give the item.
        """
        out = {}
        # pokeemerald names its prices with file-level `.set TM_PSYCHIC_COINS, 3500`.
        consts = dict(re.findall(r"^\s*\.set\s+(\w+)\s*,\s*(\d+)", self.d.read("data/maps/MauvilleCity_GameCorner/scripts.inc"), re.M))
        for label, lines in self.d.script_blocks().items():
            if not label.startswith("MauvilleCity_GameCorner_"):
                continue
            m = next((re.match(r"removecoins (\w+)", x) for x in lines if re.match(r"removecoins \w+", x)), None)
            price = (int(m.group(1)) if m.group(1).isdigit() else int(consts[m.group(1)]) if m.group(1) in consts else None) if m else None
            item = next((re.search(r"(ITEM_\w+)", x).group(1) for x in lines if x.startswith(("giveitem", "additem")) and "ITEM_" in x), None)
            if price and item:
                out[(label, item_id(self.item_alias.get(item, item)))] = price
        return out

    # -- tutors ---------------------------------------------------------------
    def build_tutors(self):
        _, order = self.p.tutor()
        out = []
        for t in self.events["tutor"]:
            mv = const_to_id(t["tutor"], "MOVETUTOR_")
            out.append(OrderedDict(move=mv, one_time=True, location=self.loc_of(t["map"]), area=self.area_of(t["map"]),
                                   requires=self.requires_for(t["map"]),
                                   notes=C.TUTOR_NOTES.get(mv) or f"One-time tutor ({self.area_name(t['map'])}); teaches one Pokémon, once per save.",
                                   source={"decomp": t["label"]}))
        norm = {m.replace("_", ""): m for m in order}
        lounge = "MAP_BATTLE_FRONTIER_LOUNGE7"
        for t in self.w.battle_frontier_tutors():
            mv = norm.get(t["move_name"].lower())
            if not mv:
                raise SystemExit(f"{self.game}: Battle Frontier tutor {t['move_name']} is not a tutor move")
            out.append(OrderedDict(move=mv, one_time=False, location=self.loc_of(lounge), area=self.area_of(lounge),
                                   requires=self.requires_for(lounge), cost={"bp": t["bp"]}, notes=C.FRONTIER_TUTOR_NOTES,
                                   source={"decomp": t["label"]}))
        missing = set(order) - {t["move"] for t in out}
        if missing:
            raise SystemExit(f"{self.game}: tutor moves without a location: {missing}")
        out.sort(key=lambda t: (not t["one_time"], order.index(t["move"])))
        self.tutors = out

    # -- trainers & bosses ----------------------------------------------------
    def boss_specs(self):
        return C.bosses(self.game)

    def build_trainers(self):
        raw = self.w.trainers(self.p.species_names(), self.p.level_up(), self.species_by_id)
        where = defaultdict(list)
        for e in self.events["trainer"]:
            if e["trainer"] in raw and e["map"] not in where[e["trainer"]] and self.loc_of(e["map"]):
                where[e["trainer"]].append(e["map"])
        boss_consts = set()
        for b in self.boss_specs():
            boss_consts |= {v[2] for v in b[4]} if isinstance(b[4], list) else {b[4]}
        out = []
        for const, t in raw.items():
            maps_ = sorted(where.get(const, []), key=lambda m: (self.loc_order[self.loc_of(m)], m))
            if not maps_:
                continue
            for mon in t["party"]:
                mon["nature"] = self.nature_ids[mon.pop("nature_index")]
            rec = OrderedDict(id=t["id"], name=t["name"], class_id=t["class"], class_name=t["class_name"])
            rec.update(location=self.loc_of(maps_[0]), area=self.area_of(maps_[0]), double_battle=t["double_battle"],
                       is_boss=const in boss_consts, items=t["items"], max_level=max(m["level"] for m in t["party"]), party=t["party"])
            if len(maps_) > 1:
                rec["other_areas"] = [self.area_of(m) for m in maps_[1:]]
            out.append(rec)
        out.sort(key=lambda r: (self.loc_order[r["location"]], r["area"], r["id"]))
        self.trainers = out
        self.trainer_by_const = {"TRAINER_" + r["id"].upper(): r for r in out}

    def build_bosses(self):
        bosses = []
        for bid, name, kind, loc, tr, extra in self.boss_specs():
            specs = tr if isinstance(tr, list) else [(None, None, tr)]
            variants, area = [], None
            for starter, player, const in specs:
                t = self.trainer_by_const.get(const)
                if not t:
                    raise SystemExit(f"{self.game}: boss trainer {const} ({bid}) not found on any map")
                areas = [t["area"]] + t.get("other_areas", [])
                here = [a for a in areas if self.loc_of("MAP_" + a.upper()) == loc]
                if not here:
                    raise SystemExit(f"{self.game}: boss {bid}: {const} is not battled in {loc} ({areas})")
                area = area or here[0]
                v = OrderedDict(player_starter=starter)
                if player:
                    v["player"] = player
                v.update(trainer=t["id"], max_level=t["max_level"], party_size=len(t["party"]))
                variants.append(v)
            rec = OrderedDict(id=bid, name=name, kind=kind, location=loc, area=area)
            for k in ("badge", "gym", "optional", "postgame", "rematch"):
                if k in extra:
                    rec[k] = extra[k]
            if bid in C.NZSAV_BOSS[self.game]:
                rec["nzsav"] = C.NZSAV_BOSS[self.game][bid]
            rec["level_cap"] = max(v["max_level"] for v in variants)
            rec["variants"] = variants
            bosses.append(rec)
        unknown = set(C.NZSAV_BOSS[self.game]) - {b["id"] for b in bosses}
        if unknown:
            raise SystemExit(f"{self.game}: NZSAV_BOSS names unknown bosses {unknown}")
        self.bosses = bosses

    def build_timeline(self):
        after = C.BOSS_AFTER[self.game]
        boss_after = defaultdict(list)
        for b in self.bosses:
            boss_after[after.get(b["id"], b["location"])].append(b["id"])
        timeline = []
        for l in self.locations:
            timeline.append({"type": "location", "id": l["id"]})
            for b in boss_after.pop(l["id"], []):
                timeline.append({"type": "boss", "id": b})
        if boss_after:
            raise SystemExit(f"{self.game}: bosses placed after unknown locations: {dict(boss_after)}")
        for i, t in enumerate(timeline):
            t["order"] = (i + 1) * 10
        order = {(t["type"], t["id"]): t["order"] for t in timeline}
        for l in self.locations:
            l["order"] = order[("location", l["id"])]
        for b in self.bosses:
            b["order"] = order[("boss", b["id"])]
        self.timeline = timeline

    # -- write ------------------------------------------------------------------
    def write(self):
        B, g = self.B, self.game
        dump, header = B.dump, B.header
        dump(self.out / "species.json", OrderedDict(**header(g, "species"), species=self.species))
        dump(self.out / "learnsets.json", OrderedDict(**header(g, "learnsets"), learnsets=self.learnsets))
        dump(self.out / "tutors.json", OrderedDict(**header(g, "tutors"), tutors=self.tutors))
        regions = [r for r in C.REGION_NAMES if any(l["region"] == r for l in self.locations)]
        dump(self.out / "locations.json", OrderedDict(**header(g, "locations"), regions=[{"id": r, "name": C.REGION_NAMES[r]} for r in regions],
                                                      locations=self.locations))
        dump(self.out / "encounters.json", OrderedDict(**header(g, "encounters"), encounters=self.encounters))
        dump(self.out / "special_encounters.json", OrderedDict(**header(g, "special_encounters"), special_encounters=self.special))
        dump(self.out / "items.json", OrderedDict(**header(g, "items"), items=self.items))
        dump(self.out / "item_locations.json", OrderedDict(**header(g, "item_locations"), item_locations=self.placements))
        dump(self.out / "trainers.json", OrderedDict(**header(g, "trainers"), trainers=self.trainers))
        dump(self.out / "bosses.json", OrderedDict(**header(g, "bosses"), bosses=self.bosses))
        field_moves = OrderedDict()
        for fm in C.FIELD_MOVES:
            badge = C.FIELD_MOVE_BADGE[fm]
            field_moves[fm] = {"requires": [f"item:{C.HM_FOR[fm]}", f"badge:{badge}"], "badge": badge, "hm": C.HM_FOR[fm]}
        leaders = C.BADGE_LEADERS[g]
        src = self.lock[self.lock_key]
        game = OrderedDict(**header(g, "game"))
        game.update(
            id=g, name=self.title, generation=3, region="hoenn", status=self.status, shared_data="shared/gen3", counterpart=COUNTERPART[g],
            evil_team={"ruby": "Team Magma", "sapphire": "Team Aqua", "emerald": "Teams Magma and Aqua"}[g],
            starters=list(C.STARTERS),
            players=C.PLAYERS,
            badges=[{"id": b, "num": i + 1, "name": b.capitalize() + " Badge", "leader": leaders[i],
                     "boss": next(x["id"] for x in self.bosses if x.get("badge") == b)} for i, b in enumerate(C.BADGES)],
            field_moves=field_moves,
            story_flags=[C.STORY_FLAGS[f] for f in C.STORY_FLAG_ORDER[g]],
            encounter_methods=[{"id": k, "requires": v} for k, v in C.METHOD_REQUIRES.items()],
            timeline=self.timeline,
            files={"species": "species.json", "learnsets": "learnsets.json", "tutors": "tutors.json", "locations": "locations.json",
                   "encounters": "encounters.json", "special_encounters": "special_encounters.json", "items": "items.json",
                   "item_locations": "item_locations.json", "trainers": "trainers.json", "bosses": "bosses.json", "sprites": "sprites/"},
            counts={"species": len(self.species), "locations": len(self.locations), "encounter_tables": len(self.encounters),
                    "special_encounters": len(self.special), "items": len(self.items), "item_locations": len(self.placements),
                    "trainers": len(self.trainers), "bosses": len(self.bosses), "tutors": len(self.tutors)},
            sources=[
                {"id": self.lock_key, "url": src["url"], "commit": src["commit"], "role": "authoritative for all numeric data, scripts, sprites"},
                {"id": "bulbapedia", "url": "https://bulbapedia.bulbagarden.net/",
                 "role": "human context only: gift/static notes, progression gates (tools/data/tgxdata/hoenn_curated.py)"},
            ],
        )
        dump(self.out / "game.json", game)


def _aggregate(slots):
    agg = OrderedDict()
    for s in slots:
        a = agg.setdefault(s["species"], {"species": s["species"], "rate": 0, "min_level": s["min_level"], "max_level": s["max_level"]})
        a["rate"] += s["rate"]
        a["min_level"] = min(a["min_level"], s["min_level"])
        a["max_level"] = max(a["max_level"], s["max_level"])
    return sorted(agg.values(), key=lambda a: -a["rate"])


def build_hoenn(B, lock, shared_moves, shared_machines):
    """Build Ruby, Sapphire and Emerald into data/games. Returns the builds by game id."""
    roots = {}
    for key in ("pokeemerald", "pokeruby"):
        root = B.CACHE / "src" / f"{key}-{lock[key]['commit']}"
        if not root.exists():
            raise SystemExit(f"missing {root}; run tools/data/fetch.py first")
        roots[key] = root
    emerald = HoennDecomp(roots["pokeemerald"], "EMERALD")
    builds = {g: HoennGameBuild(B, g, roots[GAMES[g][0]], lock, emerald) for g in GAMES}
    for b in builds.values():
        b.check_shared(shared_moves, shared_machines)
        b.prepare()
        b.build_locations()
    obtain = {g: b.obtainable() for g, b in builds.items()}
    for g, b in builds.items():
        b.build_species(obtain)
        b.build_learnsets()
        b.build_encounters()
        b.build_special()
        b.build_items()
        b.build_tutors()
        b.build_trainers()
        b.build_bosses()
        b.build_timeline()
        b.write()
        print(f"{g}: " + ", ".join(f"{k}={v}" for k, v in json.loads((b.out / 'game.json').read_text())["counts"].items()))
        for w in b.warnings:
            print("  warning:", w)
    return builds
