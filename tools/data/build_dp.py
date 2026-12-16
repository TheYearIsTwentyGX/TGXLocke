#!/usr/bin/env python3
"""Builds data/games/{diamond,pearl} and data/shared/diamond_pearl.

    python3 -I tools/data/tgxdata/dp.py      # once: caches the pinned sources (resumable)
    python3 -I tools/data/build_dp.py        # offline from then on

Run after build_platinum.py. Diamond and Pearl have no usable decompilation, so the shared half of the
data (species, abilities, natures, types, the item catalogue, sprites, map areas and their ids) is read
from the *built* Platinum data, and what differs is built from PokeAPI, Bulbapedia and nuzlocke.app's
data (``tgxdata/dp.py`` lists them). See docs/multi-gen.md. Standard library only.
"""

import copy
import json
import re
import shutil
import sys
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from tgxdata import dp as D  # noqa: E402
from tgxdata import dp_curated as C  # noqa: E402
from tgxdata import dp_encounters as N  # noqa: E402
from tgxdata import dp_xcheck as X  # noqa: E402
from tgxdata.pokeapi import tail_id  # noqa: E402

REPO = HERE.parent.parent
OUT = REPO / "data"
SHARED = "shared/diamond_pearl"
SCHEMA_VERSION = 2
GAMES = {"diamond": "Pokémon Diamond", "pearl": "Pokémon Pearl"}
COUNTERPART = {"diamond": "pearl", "pearl": "diamond"}


def dump(path, obj):
    import build
    build.dump(path, obj)


def header(kind, game=None):
    h = OrderedDict(schema_version=SCHEMA_VERSION, kind=kind)
    if game:
        h["game"] = game
    return h


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower().replace("♀", "f").replace("♂", "m"))


def title(s):
    return " ".join(w.upper() if re.fullmatch(r"b?\d+f|\d+", w) else w.capitalize() for w in s.replace("_", " ").replace("-", " ").split())


class Build:
    def __init__(self):
        self.api = D.pokeapi()
        self.bp = D.Bulbapedia()
        self.nz = D.nzdata()
        self.warnings = []
        self.report = OrderedDict()
        P = REPO / "data" / "games" / "platinum"
        self.plat = {k: json.loads((P / f"{k}.json").read_text()) for k in (
            "species", "learnsets", "locations", "items", "tutors", "special_encounters", "bosses", "trainers", "item_locations", "game")}
        S = REPO / "data" / "shared" / "platinum"
        self.pshared = {k: json.loads((S / f"{k}.json").read_text()) for k in ("moves", "machines", "types", "natures", "abilities", "sets")}
        self.species = copy.deepcopy(self.plat["species"]["species"])
        self.species_by_id = {s["id"]: s for s in self.species}
        self.moves = copy.deepcopy(self.pshared["moves"]["moves"])
        self.move_by_id = {m["id"]: m for m in self.moves}
        self.move_norm = {norm(m["id"]): m["id"] for m in self.moves}
        self.move_norm.update({norm(m["name"]): m["id"] for m in self.moves})
        self.move_norm.update({norm(k): v for k, v in {"feint-attack": "faint_attack", "smelling-salts": "smelling_salt", "high-jump-kick": "hi_jump_kick"}.items()})
        self.items = copy.deepcopy(self.plat["items"]["items"])
        self.item_by_id = {i["id"]: i for i in self.items}
        self.item_norm = {norm(i["name"]): i["id"] for i in self.items}
        self.item_norm.update({norm(i["id"]): i["id"] for i in self.items})
        self.abilities = self.pshared["abilities"]["abilities"]
        self.ability_norm = {norm(a["name"]): a["id"] for a in self.abilities}
        self.natures = self.pshared["natures"]["natures"]
        self.vg_order = {v: self.api.repo.json(self.api.path("version-group", self.api.id_of("version-group", v)))["order"]
                         for v in ("diamond-pearl", "platinum")}

    def warn(self, msg):
        self.warnings.append(msg)

    # -- ids -------------------------------------------------------------------------------------------
    def sid(self, api_name):
        """PokeAPI's pokemon or species name -> a species id (forms collapse to their species)."""
        s = api_name.replace("-", "_")
        if s in self.species_by_id:
            return s
        head = api_name.split("-")[0]
        if head in self.species_by_id:
            return head
        raise SystemExit(f"no species for PokeAPI name {api_name!r}")

    MOVE_ALIAS = {"faint_attack": "feint-attack", "hi_jump_kick": "high-jump-kick", "smelling_salt": "smelling-salts"}

    def api_move_id(self, mid):
        if not hasattr(self, "_move_idx"):
            self._move_idx = {norm(k): v for k, v in self.api.index("move").items()}
        return self.api.id_of("move", self.MOVE_ALIAS[mid]) if mid in self.MOVE_ALIAS else self._move_idx[norm(mid)]

    def mid(self, api_name):
        k = norm(api_name)
        if k not in self.move_norm:
            raise SystemExit(f"no move for PokeAPI name {api_name!r}")
        return self.move_norm[k]

    def iid(self, api_name):
        k = norm(api_name)
        return self.item_norm.get(k)

    # -- shared --------------------------------------------------------------------------------------
    def rewound(self, move, field, group):
        """A move's value at a version group: PokeAPI's ``past_values`` entry lists the last group its old
        values applied to, so the earliest entry at or after the group that sets the field wins."""
        order = self.vg_order[group]
        best = None
        for p in move.get("past_values", []):
            vg = p["version_group"]["name"]
            vo = self.api.repo.json(self.api.path("version-group", self.api.id_of("version-group", vg)))["order"]
            val = p.get(field)
            if field == "type" and val:
                val = val["name"]
            if val is not None and vo >= order and (best is None or vo < best[0]):
                best = (vo, val)
        if best:
            return best[1]
        cur = move.get(field)
        return cur["name"] if field == "type" else cur

    PHYSICAL = {"normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel"}

    def build_moves(self):
        """Platinum's moves with the fields PokeAPI says differed in Diamond and Pearl."""
        changed = []
        for m in self.moves:
            a = self.api.repo.json(self.api.path("move", self.api_move_id(m["id"])))
            for field, key in (("power", "power"), ("accuracy", "accuracy"), ("pp", "pp"), ("type", "type"), ("effect_chance", "effect_chance")):
                dp, pt = self.rewound(a, field, "diamond-pearl"), self.rewound(a, field, "platinum")
                if dp != pt:
                    if field == "type":
                        m["type"] = dp
                        if m["category"] != "status":
                            m["category"] = "physical" if dp in self.PHYSICAL else "special"
                    else:
                        m[key] = dp if dp is not None else 0
                    changed.append(f"{m['id']}.{field}: {pt} -> {dp}")
        self.report["moves changed from Platinum"] = changed

    def build_machines(self):
        out = []
        for i in range(1, D.MOVES + 1):
            mv = self.api.repo.json(self.api.path("move", i))
            for m in mv.get("machines", []):
                if m["version_group"]["name"] == D.VERSION_GROUP:
                    item = self.api.repo.json(self.api.path("machine", tail_id(m["machine"]["url"])))["item"]["name"]  # tm01, hm01
                    out.append((item, self.mid(mv["name"])))
        out.sort(key=lambda t: (t[0][:2] == "hm", t[0]))
        plat = {m["item"]: m["move"] for m in self.pshared["machines"]["machines"]}
        self.machines = [OrderedDict(item=i, kind=i[:2], number=int(i[2:]), move=mv) for i, mv in out]
        diff = [f"{i}: Platinum {plat.get(i)}, here {mv}" for i, mv in out if plat.get(i) != mv]
        self.report["machines differing from Platinum"] = diff

    def write_shared(self):
        s = self.shared = OUT / SHARED
        s.mkdir(parents=True, exist_ok=True)
        for k in ("types", "natures", "abilities"):
            dump(s / f"{k}.json", self.pshared[k])
        dump(s / "moves.json", OrderedDict(**header("moves"), moves=self.moves))
        dump(s / "machines.json", OrderedDict(**header("machines"), machines=self.machines))
        sets = copy.deepcopy(self.pshared["sets"])
        dump(s / "sets.json", sets)

    # -- species and learnsets -----------------------------------------------------------------------
    def build_species(self):
        """Platinum's species with Diamond's and Pearl's wild held items."""
        held = {}
        for v in ("diamond", "pearl"):
            held[v] = {}
            for s in self.species:
                p = self.api.repo.json(self.api.path("pokemon", s["dex"]))
                out = {}
                for h in p["held_items"]:
                    for d in h["version_details"]:
                        if d["version"]["name"] == v:
                            iid = self.iid(h["item"]["name"])
                            if iid is None:
                                raise SystemExit(f"{s['id']}: held item {h['item']['name']!r} has no id")
                            out[iid] = d["rarity"]
                kinds = {}
                for iid, r in sorted(out.items(), key=lambda kv: -kv[1]):
                    kinds["common" if r >= 50 else "rare"] = iid if ("common" if r >= 50 else "rare") not in kinds else kinds["common" if r >= 50 else "rare"]
                held[v][s["id"]] = kinds
        self.held = held

    def build_learnsets(self):
        machine_of = {m["move"]: m["item"] for m in self.machines}
        rows = {}
        for s in self.species:
            r = defaultdict(list)
            for m in self.api.repo.json(self.api.path("pokemon", s["dex"]))["moves"]:
                for v in m["version_group_details"]:
                    if v["version_group"]["name"] == D.VERSION_GROUP:
                        r[v["move_learn_method"]["name"]].append((v["level_learned_at"], self.mid(m["move"]["name"])))
            rows[s["id"]] = r
        order = {m["id"]: i for i, m in enumerate(self.moves)}
        out = OrderedDict()
        for s in self.species:
            r = rows[s["id"]]
            lvl = list(OrderedDict.fromkeys(sorted(r.get("level-up", []), key=lambda t: t[0])))
            rec = OrderedDict(level_up=[[lv, mv] for lv, mv in lvl],
                              machines=sorted({machine_of[mv] for _, mv in r.get("machine", []) if mv in machine_of}, key=lambda i: (i[:2] == "hm", i)),
                              tutor=sorted({mv for _, mv in r.get("tutor", [])}, key=lambda m: order[m]))
            rec["egg"] = sorted({mv for _, mv in r.get("egg", [])}, key=lambda m: order[m])
            stage = s["id"]
            if not rec["egg"]:
                chain, cur = [], s["id"]
                while cur:
                    chain.insert(0, cur)
                    cur = self.species_by_id[cur]["evolves_from"]
                for cand in chain:
                    eggs = sorted({mv for _, mv in rows[cand].get("egg", [])}, key=lambda m: order[m])
                    if eggs:
                        rec["egg"], stage = eggs, cand
                        break
            if stage != s["id"] and rec["egg"]:
                rec["egg_moves_from"] = stage
            out[s["id"]] = rec
        self.learnsets = out
        self.report["species with no level-up moves"] = [s for s, r in out.items() if not r["level_up"]]

    def default_moves(self, sid, level):
        known = []
        for lv, mv in self.learnsets[sid]["level_up"]:
            if lv <= level and mv not in known:
                known.append(mv)
        return known[-4:]

    def build_tutors(self):
        by_move = defaultdict(list)
        for sid, r in self.learnsets.items():
            for mv in r["tutor"]:
                by_move[mv].append(sid)
        out = []
        for mv, (loc, area, notes) in C.TUTORS.items():
            out.append(OrderedDict(move=mv, one_time=False, location=loc, area=None, requires=list(C.TUTOR_REQUIRES.get(mv, [])),
                                   species=sorted(by_move[mv], key=lambda s: self.species_by_id[s]["dex"]), notes=notes,
                                   source={"bulbapedia": "Move Tutor", "pokeapi": "diamond-pearl learnsets (tutor)"}))
        left = set(by_move) - set(C.TUTORS)
        if left:
            raise SystemExit(f"tutor moves with no tutor: {sorted(left)}")
        self.tutors = out

    # -- places ----------------------------------------------------------------------------------------
    def build_places(self):
        plat = {l["id"]: l for l in self.plat["locations"]["locations"]}
        self.locations, self.area_ids = [], {}
        for pid, req, extra in C.PLACES:
            if pid not in plat:
                raise SystemExit(f"place {pid} is not a Platinum location")
            l = copy.deepcopy(plat[pid])
            l["requires"] = list(req)
            l["postgame"] = bool(extra.get("postgame"))
            l["region"] = extra.get("region", "sinnoh")
            if extra.get("name"):
                l["name"] = extra["name"]
            if extra.get("kind"):
                l["kind"] = extra["kind"]
            areq = extra.get("area_requires", {})
            for a in l["areas"]:
                a.pop("requires", None)
                a["has_wild_encounters"] = False
            self.locations.append(l)
            self.area_ids[pid] = {a["id"] for a in l["areas"]}
            l["_areq"] = areq
        self.loc_by_id = {l["id"]: l for l in self.locations}

    def place_of(self, api_loc):
        m = re.fullmatch(r"sinnoh-(?:sea-)?route-(\d+)", api_loc)
        if m:
            return f"route_{m.group(1)}"
        if api_loc in C.API_PLACE:
            return C.API_PLACE[api_loc]
        pid = api_loc.replace("-", "_")
        return pid if pid in self.loc_by_id else None

    def area_for(self, place, api_loc, api_area, plat_wild):
        """The place's area id for a PokeAPI area: Platinum's where the names agree, else a new one."""
        l = self.loc_by_id[place]
        have = {a["id"] for a in l["areas"]}
        if api_area in C.AREA_OVERRIDES:
            aid = C.AREA_OVERRIDES[api_area]
            if aid not in have and aid not in self.new_areas.get(place, {}):
                self.add_area(l, aid, title(aid.removeprefix(place + "_")))
            return aid
        suffix = api_area.removeprefix(api_loc + "-") if api_area != api_loc else "area"
        suffix = re.sub(r"^area-(\d)$", r"\1", suffix)
        cands = [place] if suffix == "area" else [f"{place}_{suffix.replace('-', '_')}", f"{place}_{suffix.replace('-', '_')}_room"]
        for c in cands:
            if c in have:
                return c
        if suffix == "area" and len(plat_wild) == 1:
            return plat_wild[0]
        aid = place if suffix == "area" else f"{place}_{suffix.replace('-', '_')}"
        self.add_area(l, aid, title(suffix) if suffix != "area" else l["name"])
        return aid

    def add_area(self, l, aid, name):
        if aid in {a["id"] for a in l["areas"]}:
            return
        l["areas"].append(OrderedDict(id=aid, name=name, map=None, has_wild_encounters=False))
        self.new_areas.setdefault(l["id"], {})[aid] = name

    def requires_for(self, place, area, method_extra=()):
        l = self.loc_by_id[place]
        out = list(l["requires"])
        for r in l["_areq"].get(area, []) + list(method_extra):
            if r not in out:
                out.append(r)
        return out

    # -- encounters -----------------------------------------------------------------------------------
    def load_api_areas(self):
        """[(place, api location, api area json)] for every Sinnoh area with D/P wild tables, in region order."""
        reg = self.api.repo.json(self.api.path("region", D.REGION))
        out = []
        for l in reg["locations"]:
            place = self.place_of(l["name"])
            loc = self.api.repo.json(self.api.path("location", tail_id(l["url"])))
            for a in loc["areas"]:
                la = self.api.repo.json(self.api.path("location-area", tail_id(a["url"])))
                if any(N.records(la, v) or self.honey_recs(la, v) for v in ("diamond", "pearl")):
                    out.append((place, l["name"], la))
        return out

    def build_encounters(self):
        self.new_areas = {}
        api_areas = self.api_areas = self.load_api_areas()
        plat_wild = self.plat_wild = {l["id"]: [a["id"] for a in l["areas"] if a["has_wild_encounters"]] for l in self.plat["locations"]["locations"]}
        skipped = [(p, n) for p, n, _ in api_areas if p is None]
        self.report["PokeAPI locations with wild tables not placed"] = sorted({n for _, n in skipped})
        self.enc = {"diamond": OrderedDict(), "pearl": OrderedDict()}
        self.api_tables = {}
        for place, api_loc, la in api_areas:
            if place is None:
                continue
            area = self.area_for(place, api_loc, la["name"], plat_wild.get(place, []))
            for v in ("diamond", "pearl"):
                recs = N.records(la, v)
                if not recs:
                    continue
                tabs = N.tables(recs, N.rates(la, v), f"{la['name']} {v}")
                self.api_tables[(v, area)] = tabs
                methods = []
                for m, kind in tabs:
                    m = copy.deepcopy(m)
                    m["species"] = [OrderedDict(s, species=self.sid(s["species"])) for s in m["species"]]
                    m["requires"] = self.requires_for(place, area, self.method_requires(m["method"], kind))
                    methods.append(self.merge_species(m))
                rec = OrderedDict(area=area, location=place, variant="default", requires=[], methods=methods)
                self.enc[v][area] = rec
                a = next(a for a in self.loc_by_id[place]["areas"] if a["id"] == area)
                a["has_wild_encounters"] = True
        for place in self.loc_by_id:
            l = self.loc_by_id[place]
            l["encounter_areas"] = [a["id"] for a in l["areas"] if a["has_wild_encounters"]]
        self.build_honey()
        for v in self.enc:
            self.enc[v] = OrderedDict(sorted(self.enc[v].items(), key=lambda kv: (self.loc_index(kv[1]["location"]), kv[0])))

    def loc_index(self, place):
        return [l["id"] for l in self.locations].index(place)

    @staticmethod
    def merge_species(m):
        """Forms of one species in a table (Burmy's cloaks, Unown) add up."""
        agg = OrderedDict()
        for s in m["species"]:
            if s["species"] not in agg:
                agg[s["species"]] = OrderedDict(s)
                continue
            a = agg[s["species"]]
            a["rate"] += s["rate"]
            a["min_level"] = min(a["min_level"], s["min_level"])
            a["max_level"] = max(a["max_level"], s["max_level"])
        m["species"] = list(agg.values())
        return m

    @staticmethod
    def method_requires(method, kind):
        req = list(C.METHOD_REQUIRES.get(method, []))
        if kind == "swarm" or kind.startswith("dual_slot") or kind == "daily:great_marsh:nd" or kind == "daily:trophy_garden":
            req.append("flag:national_dex")
        if kind == "radar":
            req.append("item:poke_radar")
        return req

    def build_honey(self):
        """Honey trees from Bulbapedia's Honey tree page: Diamond has Silcoon, Pearl Cascoon; "None" is dropped."""
        from tgxdata import dp_wiki as W
        rows = W.catch_rows(self.bp.text("Honey tree"))
        trees = self.honey_places()
        for v, flag in (("diamond", "d"), ("pearl", "p")):
            tabs = {}
            for r in rows:
                if r["raw_method"] != "Honey":
                    continue
                if not r["versions"][flag] or r["species"] == "None":
                    continue
                kind = "munchlax" if "Munchlax" in r["div"] and "Non" not in r["div"] else "normal"
                rate = r["rates"]["day"] if r["rates"]["day"] is not None else 0
                tabs.setdefault(kind, OrderedDict())[r["species"]] = [rate, r["min"], r["max"]]
            self.honey = {k: N.apportion(OrderedDict((sp, a) for sp, a in t.items())) for k, t in tabs.items()}
            for place, area in trees:
                rec = self.enc[v].get(area)
                if rec is None:
                    rec = OrderedDict(area=area, location=place, variant="default", requires=[], methods=[])
                    self.enc[v][area] = rec
                    next(a for a in self.loc_by_id[place]["areas"] if a["id"] == area)["has_wild_encounters"] = True
                for kind, cond in (("normal", []), ("munchlax", ["munchlax_tree"])):
                    agg = self.honey[kind]
                    m = N.method_record("honey_tree", cond, None, agg)
                    m["species"] = [OrderedDict(s, species=self.honey_sid(s["species"])) for s in m["species"]]
                    m["requires"] = self.requires_for(place, area)
                    rec["methods"].append(m)
        for place in self.loc_by_id:
            l = self.loc_by_id[place]
            l["encounter_areas"] = [a["id"] for a in l["areas"] if a["has_wild_encounters"]]

    def honey_sid(self, name):
        return self.sid(norm(name).replace("♀", "f"))

    def honey_recs(self, la, v="diamond"):
        return [1 for pe in la["pokemon_encounters"] for vd in pe["version_details"] if vd["version"]["name"] == v
                for e in vd["encounter_details"] if e["method"]["name"] == "honey-tree"]

    def honey_places(self):
        plat_wild = {}
        out = []
        for place, api_loc, la in self.api_areas:
            if place and self.honey_recs(la):
                out.append((place, self.area_for(place, api_loc, la["name"], self.plat_wild.get(place, []))))
        return out


    # -- Feebas -----------------------------------------------------------------------------------------
    def build_feebas(self):
        """PokeAPI's ``feebas-tile-fishing`` rows: the tiles are a variant of the Mt. Coronet B1F area, as in Platinum."""
        place = "mt_coronet"
        area = self.area_for(place, "mt-coronet", "mt-coronet-b1f", [])
        for v in ("diamond", "pearl"):
            lv = [(e["min"], e["max"]) for _, n, la in self.api_areas if n == "mt-coronet" and la["name"] == "mt-coronet-b1f"
                  for e in self.raw_records(la, v, "feebas-tile-fishing")]
            if not lv:
                raise SystemExit("no Feebas tiles in PokeAPI")
            methods = []
            for rod in ("old_rod", "good_rod", "super_rod"):
                methods.append(OrderedDict(method=rod, requires=self.requires_for(place, area, C.METHOD_REQUIRES[rod]), encounter_rate=None,
                                           species=[OrderedDict(species="feebas", rate=100, min_level=lv[0][0], max_level=lv[0][1])]))
            self.enc[v][area + "#feebas"] = OrderedDict(
                area=area, location=place, variant="feebas_tiles", requires=[],
                special_tiles={"species": "feebas", "tiles": 4, "chance_percent": 50},
                notes="4 random water tiles of Mt. Coronet B1F (fixed per save) are Feebas tiles. Fishing on one with any rod gives Feebas, "
                      "half the time; otherwise the default table applies (Bulbapedia, Feebas).",
                methods=methods)

    def raw_records(self, la, version, method):
        out = []
        for pe in la["pokemon_encounters"]:
            for vd in pe["version_details"]:
                if vd["version"]["name"] == version:
                    out += [{"min": e["min_level"], "max": e["max_level"]} for e in vd["encounter_details"] if e["method"]["name"] == method]
        return out

    # -- specials ----------------------------------------------------------------------------------------
    def build_special(self, game):
        plat = {r["id"]: r for r in self.plat["special_encounters"]["special_encounters"]}
        out = []
        for base, over in C.SPECIALS:
            if over.get("only") and over["only"] != game:
                continue
            r = copy.deepcopy(plat[base]) if base else OrderedDict()
            for k in ("source", "ivs", "ability", "nature", "gender", "ot_id", "ot_name", "held_item") if r.get("type") == "trade" else ("source",):
                r.pop(k, None)
            for k, v in over.items():
                if k != "only":
                    r[k] = v
            if r.get("area") and r["area"] not in {a["id"] for a in self.loc_by_id[r["location"]]["areas"]}:
                raise SystemExit(f"special {r['id']}: no area {r['area']} in {r['location']}")
            if r.get("location") and r["location"] not in self.loc_by_id:
                raise SystemExit(f"special {r['id']}: unknown place {r['location']}")
            if r["type"] == "roamer":
                r["roam_locations"] = [l for l in r["roam_locations"] if l in self.loc_by_id]
                have = {a["id"] for l in self.locations for a in l["areas"]}
                r["roam_areas"] = [a for a in r["roam_areas"] if a in have]
            out.append(r)
        self.special = out

    # -- items -------------------------------------------------------------------------------------------
    def item_id(self, raw):
        if raw is None or raw in C.ITEM_SKIP:
            return None
        k = C.ITEM_ALIASES.get(raw, raw)
        return self.item_norm.get(norm(k))

    def build_item_locations(self, game):
        flag = "d" if game == "diamond" else "p"
        from tgxdata import dp_wiki as W
        rows, skipped = [], Counter()
        for place, pages in C.PLACE_PAGES.items():
            if place not in self.loc_by_id:
                continue
            for page in pages:
                for r in W.item_rows(self.bp.text(page), page):
                    if not r["versions"][flag]:
                        continue
                    iid = self.item_id(r["item"])
                    if iid is None:
                        skipped[r["item"] or "(no item)"] += 1
                        continue
                    rows.append((place, iid, r))
        out = []
        for place, iid, r in rows:
            l = self.loc_by_id[place]
            area = l["areas"][0]["id"]
            req = list(l["requires"])
            for x in list(r["requires"]) + C.ITEM_REQUIRES.get(iid, []):
                if x not in req:
                    req.append(x)
            rec = OrderedDict(item=iid, quantity=r["qty"], method=r["method"], location=place, area=area, requires=req)
            if r["hint"]:
                rec["hint"] = r["hint"][:300]
            rec["source"] = {"bulbapedia": r["page"]}
            out.append(rec)
        for iid, place, req, hint, src in C.EXTRA_GIFTS:
            l = self.loc_by_id[place]
            out.append(OrderedDict(item=iid, quantity=1, method="gift", location=place, area=l["areas"][0]["id"],
                                   requires=list(dict.fromkeys(list(l["requires"]) + req)), hint=hint, source={"bulbapedia": src}))
        order = {l["id"]: i for i, l in enumerate(self.locations)}
        out.sort(key=lambda r: order[r["location"]])
        self.placements = out
        self.report[f"{game}: item rows skipped"] = dict(skipped)

    # -- bosses ------------------------------------------------------------------------------------------
    def bp_parties(self, title):
        if not hasattr(self, "_parties"):
            self._parties = {}
        if title not in self._parties:
            from tgxdata.wikitext import parties, plain
            self._parties[title] = [p for p in parties(self.bp.text(title))
                                    if norm(plain(p["head"].get("game", ""))) in ("dp", "dpt", "diamondandpearl")]
        return self._parties[title]

    def level_of(self, m):
        return int(re.findall(r"\d+", m["level"] or "0")[0])

    def species_by_name(self, name):
        k = norm(name)
        if not hasattr(self, "_sp_norm"):
            self._sp_norm = {norm(s["name"]): s["id"] for s in self.species}
            self._sp_norm.update({norm(s["id"]): s["id"] for s in self.species})
        if k not in self._sp_norm:
            raise SystemExit(f"no species named {name!r}")
        return self._sp_norm[k]

    def bp_member(self, m):
        from tgxdata.wikitext import plain
        sid = self.species_by_name(m["species"])
        lvl = self.level_of(m)
        moves = []
        for name in m["moves"]:
            mid = self.move_norm.get(norm(name))
            if not mid:
                raise SystemExit(f"Bulbapedia move {name!r} has no id")
            moves.append(mid)
        rec = OrderedDict(species=sid, level=lvl, moves=moves or self.default_moves(sid, lvl), moves_custom=bool(moves), iv=None)
        ab = m.get("ability")
        rec["ability"] = self.ability_norm.get(norm(ab)) if ab else None
        g = (m.get("gender") or "").lower()
        rec["gender"] = "male" if g in ("male", "♂", "m") else "female" if g in ("female", "♀", "f") else None
        rec["nature"] = None
        if m.get("held"):
            iid = self.item_norm.get(norm(plain(m["held"])))
            if iid:
                rec["held_item"] = iid
            else:
                self.warn(f"Bulbapedia held item {m['held']!r} has no id")
        return rec

    def nz_member(self, p):
        sid = self.sid(p["species"])
        rec = OrderedDict(species=sid, level=p["level"], moves=[self.mid(m) for m in p["moves"]] or self.default_moves(sid, p["level"]),
                          moves_custom=bool(p["moves"]), iv=None, ability=self.ability_api(p["ability"]) if p["ability"] else None,
                          gender=None, nature=None)
        if p.get("item"):
            iid = self.item_norm.get(norm(p["item"]))
            if iid:
                rec["held_item"] = iid
        return rec

    def ability_api(self, name):
        return self.ability_norm.get(norm(name))

    def match(self, party, pages):
        want = Counter((self.sid(p["species"]), p["level"]) for p in party)
        cands = [(t, x) for t in pages for x in self.bp_parties(t)]
        key = lambda x: Counter((self.species_by_name(m["species"]), self.level_of(m)) for m in x["pokemon"])  # noqa: E731
        single = [[c] for c in cands if key(c[1]) == want]
        if single:
            return single
        pairs = []
        for i, a in enumerate(cands):
            for b in cands[i + 1:]:
                if key(a[1]) + key(b[1]) == want:
                    pairs.append([a, b])
        return pairs

    def build_bosses(self):
        from tgxdata.wikitext import plain
        leagues = OrderedDict((sid, (name, party)) for sid, name, party in D.league(self.nz))
        players = [p["id"] for p in C.PLAYERS]
        trainers, bosses, diffs, unmatched, placed = OrderedDict(), [], [], [], []
        for bid, name, kind, place, sec, opts in C.BOSSES:
            if place not in self.loc_by_id:
                raise SystemExit(f"boss {bid}: unknown place {place}")
            _, party = leagues[sec]
            party = [dict(p, level=C.NZ_LEVEL_FIX.get(bid, {}).get(i, p["level"])) for i, p in enumerate(party)]
            tags = {p["starter"] for p in party if p["starter"]}
            variants_src = [(None, party)] if not tags else [
                (C.STARTER_OF_TYPE[t], [p for p in party if not p["starter"] or p["starter"] == t]) for t in ("grass", "fire", "water")]
            variants = []
            for starter, pty in variants_src:
                hits = self.match(pty, opts.get("pages", []))
                if hits:
                    group = hits[0]
                    members = [self.bp_member(m) for _, x in group for m in x["pokemon"]]
                    nz = {self.sid(p["species"]): [self.mid(mv) for mv in p["moves"]] for p in pty}
                    once = Counter(m["species"] for m in members)
                    for mm in members:
                        if once[mm["species"]] == 1 and mm["moves_custom"] and nz.get(mm["species"]) and sorted(nz[mm["species"]]) != sorted(mm["moves"]):
                            diffs.append(f"{bid} {mm['species']}: Bulbapedia {mm['moves']}, nuzlocke.app {nz[mm['species']]}")
                    source = {"bulbapedia": ", ".join(t for t, _ in group), "nuzlocke_data": f"leagues/dp.txt --{sec}"}
                else:
                    unmatched.append(f"{bid} ({sec}, {starter})")
                    members = [self.nz_member(p) for p in pty]
                    source = {"nuzlocke_data": f"leagues/dp.txt --{sec}"}
                tid = "_".join(x for x in (bid, starter) if x)
                if tid not in trainers:
                    trainers[tid] = OrderedDict(
                        id=tid, name=name.split(" (")[0], class_id=kind, class_name=C.CLASS_NAME[kind], location=place,
                        area=opts.get("gym") or self.loc_by_id[place]["areas"][0]["id"], double_battle=bool(opts.get("double")),
                        is_boss=True, items=[], max_level=max(m["level"] for m in members), party=members, source=source)
                variants.append(OrderedDict(player_starter=starter, trainer=tid, max_level=trainers[tid]["max_level"], party_size=len(members)))
            rec = OrderedDict(id=bid, name=name, kind=kind, location=place, area=trainers[variants[0]["trainer"]]["area"])
            if opts.get("badge"):
                rec["badge"] = opts["badge"]
            rec["nzsav"] = sec
            rec["level_cap"] = max(v["max_level"] for v in variants)
            rec["variants"] = variants
            if opts.get("notes"):
                rec["notes"] = opts["notes"]
            bosses.append(rec)
        self.report["boss variants matched to a Bulbapedia party"] = f"{sum(len(b['variants']) for b in bosses) - len(unmatched)} of {sum(len(b['variants']) for b in bosses)}; unmatched {unmatched}"
        self.report["boss move differences, Bulbapedia vs nuzlocke.app"] = diffs
        if unmatched:
            raise SystemExit(f"bosses with no Bulbapedia party matching nuzlocke.app's: {unmatched}")
        self.trainers, self.bosses = list(trainers.values()), bosses

    def build_timeline(self):
        after = defaultdict(list)
        for b, (bid, _, _, place, _, opts) in zip(self.bosses, C.BOSSES):
            after[opts.get("after", place)].append(b["id"])
        tl = []
        for l in self.locations:
            tl.append({"type": "location", "id": l["id"]})
            for b in after.pop(l["id"], []):
                tl.append({"type": "boss", "id": b})
        if after:
            raise SystemExit(f"bosses after unknown places: {dict(after)}")
        for i, t in enumerate(tl):
            t["order"] = (i + 1) * 10
        order = {(t["type"], t["id"]): t["order"] for t in tl}
        for l in self.locations:
            l["order"] = order[("location", l["id"])]
        for b in self.bosses:
            b["order"] = order[("boss", b["id"])]
        self.bosses.sort(key=lambda b: b["order"])
        self.timeline = tl

    # -- species, game, files ----------------------------------------------------------------------------
    def finish_species(self, game):
        got = set(C.STARTERS)
        for rec in self.enc[game].values():
            for m in rec["methods"]:
                got |= {s["species"] for s in m["species"]}
        got |= {r["species"] for r in self.special if "species" in r and not r.get("event_only")}
        fams = {self.species_by_id[x]["family"] for x in got}
        other = {s["species"] for rec in self.enc[COUNTERPART[game]].values() for m in rec["methods"] for s in m["species"]}
        mine = {s["species"] for rec in self.enc[game].values() for m in rec["methods"] for s in m["species"]}
        out = []
        for s in copy.deepcopy(self.species):
            s["held_items"] = self.held[game][s["id"]]
            fam_other = {x for x in other if self.species_by_id[x]["family"] == s["family"]}
            fam_mine = {x for x in mine if self.species_by_id[x]["family"] == s["family"]}
            s["version_exclusive"] = COUNTERPART[game] if fam_other and not fam_mine else None
            s["obtainable"] = s["family"] in fams
            s["sprites"] = {k: v for k, v in s["sprites"].items()}
            out.append(s)
        return out

    def write_game(self, game):
        o = OUT / "games" / game
        if o.exists():
            shutil.rmtree(o)
        o.mkdir(parents=True)
        self.build_special(game)
        self.build_item_locations(game)
        species = self.finish_species(game)
        regions = [r for r in ({"sinnoh": "Sinnoh", "event": "Event"}) if any(l["region"] == r for l in self.locations)]
        locs = copy.deepcopy(self.locations)
        for l in locs:
            areq = l.pop("_areq", {})
            for a in l["areas"]:
                req = areq.get(a["id"]) or C.NEW_AREA_REQUIRES.get(a["id"])
                if req:
                    a["requires"] = list(req)
        encounters = list(self.enc[game].values())
        fm = OrderedDict()
        for f in C.FIELD_MOVES:
            b = C.FIELD_MOVE_BADGE[f]
            fm[f] = {"requires": [f"item:{C.HM_FOR[f]}", f"badge:{b}"], "badge": b, "hm": C.HM_FOR[f]}
        src = D.lock()["pokeapi"]
        nz = D.lock()["nuzlocke_data"]
        game_rec = OrderedDict(**header("game"))
        game_rec.update(
            game=game, id=game, name=GAMES[game], generation=4, region="sinnoh", status="complete", version_group="diamond_pearl",
            shared_data=SHARED, counterpart=COUNTERPART[game], evil_team="Team Galactic", starters=list(C.STARTERS), players=C.PLAYERS,
            badges=[{"id": b, "num": i + 1, "name": b.capitalize() + " Badge", "leader": C.BADGE_LEADERS[i],
                     "boss": next(x["id"] for x in self.bosses if x.get("badge") == b)} for i, b in enumerate(C.BADGES)],
            field_moves=fm, story_flags=C.STORY_FLAGS,
            encounter_methods=[{"id": k, "requires": v} for k, v in C.METHOD_REQUIRES.items()],
            timeline=self.timeline,
            files={"species": "species.json", "learnsets": "learnsets.json", "tutors": "tutors.json", "locations": "locations.json",
                   "encounters": "encounters.json", "special_encounters": "special_encounters.json", "items": "items.json",
                   "item_locations": "item_locations.json", "trainers": "trainers.json", "bosses": "bosses.json",
                   "sprites": "../../shared/platinum/sprites/"},
            counts={"species": len(species), "locations": len(locs), "encounter_tables": len(encounters),
                    "special_encounters": len(self.special), "items": len(self.items), "item_locations": len(self.placements),
                    "trainers": len(self.trainers), "bosses": len(self.bosses), "tutors": len(self.tutors)},
            sources=[
                {"id": "pokeapi", "url": src["url"], "commit": src["commit"],
                 "role": "wild tables (with time, swarm, Poké Radar and GBA-slot conditions), learnsets, TMs and HMs, move changes from Platinum, held items"},
                {"id": "bulbapedia", "url": "https://bulbapedia.bulbagarden.net/",
                 "role": "item lists, the second wild-table source, honey trees, boss parties, tutors (pinned by revision in tools/data/dp_bulbapedia.lock.json)"},
                {"id": "nuzlocke_data", "url": f"https://github.com/{nz['repo']}", "commit": nz["commit"], "role": "boss order and teams (leagues/dp.txt)"},
                {"id": "platinum", "url": "data/games/platinum", "role": "species, abilities, natures, types, items, sprites and map areas shared with Platinum"},
            ])
        dump(o / "species.json", OrderedDict(**header("species", game), species=species))
        dump(o / "learnsets.json", OrderedDict(**header("learnsets", game), learnsets=self.learnsets))
        dump(o / "tutors.json", OrderedDict(**header("tutors", game), tutors=self.tutors))
        dump(o / "locations.json", OrderedDict(**header("locations", game), regions=[{"id": r, "name": n} for r, n in ({"sinnoh": "Sinnoh", "event": "Event"}).items() if r in regions], locations=locs))
        dump(o / "encounters.json", OrderedDict(**header("encounters", game), encounters=encounters))
        dump(o / "special_encounters.json", OrderedDict(**header("special_encounters", game), special_encounters=self.special))
        dump(o / "items.json", OrderedDict(**header("items", game), items=self.items))
        dump(o / "item_locations.json", OrderedDict(**header("item_locations", game), item_locations=self.placements))
        dump(o / "trainers.json", OrderedDict(**header("trainers", game), trainers=self.trainers))
        dump(o / "bosses.json", OrderedDict(**header("bosses", game), bosses=self.bosses))
        dump(o / "game.json", game_rec)
        return game_rec["counts"]


def main():
    b = Build()
    b.build_moves()
    b.build_machines()
    b.build_species()
    b.build_learnsets()
    b.build_tutors()
    b.build_places()
    b.build_encounters()
    b.build_feebas()
    compared, bad, explained = X.cross_check(b.enc, b.bp, norm)
    print(f"wild cross-check, PokeAPI vs Bulbapedia: {compared} place/method/condition sets compared, "
          f"{len(explained)} explained differences, {len(bad)} unexplained")
    for key, api_only, wiki_only, _ in bad:
        print("  MISMATCH", key, "PokeAPI only:", api_only, "Bulbapedia only:", wiki_only)
    if bad:
        sys.exit("wild tables differ from Bulbapedia: fix the data or explain the difference in dp_xcheck.EXPLAINED")
    b.build_bosses()
    b.build_timeline()
    if (OUT / SHARED).exists():
        shutil.rmtree(OUT / SHARED)
    b.write_shared()
    for game in GAMES:
        counts = b.write_game(game)
        print(f"{game}: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
    for k, v in b.report.items():
        print(k, v if not isinstance(v, (list, dict)) else (len(v), (v[:12] if isinstance(v, list) else list(v.items())[:12])))
    for w in b.warnings:
        print("  warning:", w)


if __name__ == "__main__":
    main()
