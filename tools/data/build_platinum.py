#!/usr/bin/env python3
"""Builds data/games/platinum and data/shared/platinum from pret/pokeplatinum (pinned).

    python3 -I tools/data/tgxdata/platinum.py   # once: caches the pinned files (resumable)
    python3 -I tools/data/build_platinum.py     # offline from then on

The output is contract v2 (docs/data-schema.md). Platinum is a preview: see the "Gaps" list in
docs/multi-gen.md for what it does not model yet. Standard library only.
"""

import hashlib
import json
import re
import sys
from collections import OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from tgxdata import gen4_trainers as G4  # noqa: E402
from tgxdata import platinum_curated as C  # noqa: E402
from tgxdata.platinum import Source  # noqa: E402
from tgxdata.remote import PinnedRepo  # noqa: E402
from tgxdata.smogon import build_sets  # noqa: E402
from tgxdata.sprites import read_indexed, write_indexed  # noqa: E402
from tgxdata.typechart import chart  # noqa: E402

REPO = HERE.parent.parent
OUT = REPO / "data"
GAME = "platinum"
SHARED = "shared/platinum"
SCHEMA_VERSION = 2
# The daily pools fill the day's two slots evenly, so their rates are rounded whole numbers.
DAILY_POOL_NOTE = "One of this pool is the day's Pokémon; the rates are rounded to whole numbers."

LAND_RATES = [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1]
WATER_RATES = {"surf": [60, 30, 5, 4, 1], "old_rod": [60, 30, 5, 4, 1], "good_rod": [40, 40, 15, 4, 1], "super_rod": [40, 40, 15, 4, 1]}
POCKETS = {"POCKET_ITEMS": "items", "POCKET_BALLS": "poke_balls", "POCKET_TMHMS": "tm_case", "POCKET_BERRIES": "berries",
           "POCKET_KEY_ITEMS": "key_items", "POCKET_MEDICINE": "medicine", "POCKET_MAIL": "mail", "POCKET_BATTLE_ITEMS": "battle_items"}
TARGETS = {"RANGE_SINGLE_TARGET": "selected", "RANGE_USER": "user", "RANGE_ADJACENT_OPPONENTS": "both", "RANGE_ALL_ADJACENT": "foes_and_ally",
           "RANGE_RANDOM_OPPONENT": "random", "RANGE_OPPONENT_SIDE": "opponents_field", "RANGE_USER_SIDE": "user", "RANGE_FIELD": "user",
           "RANGE_SINGLE_TARGET_SPECIAL": "depends", "RANGE_ALLY": "selected", "RANGE_USER_OR_ALLY": "selected", "RANGE_SINGLE_TARGET_USER_SIDE": "selected"}
FLAGS = {"MOVE_FLAG_MAKES_CONTACT": "makes_contact", "MOVE_FLAG_CAN_PROTECT": "protect_affected", "MOVE_FLAG_CAN_MIRROR_MOVE": "mirror_move_affected",
         "MOVE_FLAG_CAN_MAGIC_COAT": "magic_coat_affected", "MOVE_FLAG_CAN_SNATCH": "snatch_affected", "MOVE_FLAG_TRIGGERS_KINGS_ROCK": "kings_rock_affected"}
FEMALE = {"GENDER_RATIO_MALE_ONLY": (0.0, 0), "GENDER_RATIO_FEMALE_12_5": (12.5, 31), "GENDER_RATIO_FEMALE_25": (25.0, 63),
          "GENDER_RATIO_FEMALE_50": (50.0, 127), "GENDER_RATIO_FEMALE_75": (75.0, 191), "GENDER_RATIO_FEMALE_ONLY": (100.0, 254),
          "GENDER_RATIO_NO_GENDER": (None, 255)}
STATS = {"hp": "hp", "attack": "atk", "defense": "def", "special_attack": "spa", "special_defense": "spd", "speed": "spe"}
NAME_FIXES = {"mime_jr": "Mime Jr.", "porygon_z": "Porygon-Z", "ho_oh": "Ho-Oh", "mr_mime": "Mr. Mime", "nidoran_f": "Nidoran♀",
              "nidoran_m": "Nidoran♂", "farfetchd": "Farfetch'd"}
UPPER_WORDS = {"hq", "tv", "ss", "hp", "pp", "tm", "hm"}


def dump(path, obj):
    """Same layout as build.py's dump: one record per line inside top-level arrays and maps."""
    import build
    build.dump(path, obj)


def header(kind, game=GAME):
    h = OrderedDict(schema_version=SCHEMA_VERSION, kind=kind)
    if game:
        h["game"] = game
    return h


def const_id(const, prefix):
    return const[len(prefix):].lower() if const.startswith(prefix) else const.lower()


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def words(map_name):
    """'mt_coronet_1f_south' -> 'Mt. Coronet 1F South'."""
    out = []
    for w in map_name.split("_"):
        if re.fullmatch(r"b?\d+f", w) or w in UPPER_WORDS:
            out.append(w.upper())
        elif w == "mt":
            out.append("Mt.")
        elif w == "pokecenter":
            out.append("Pokémon Center")
        elif w == "pokemon":
            out.append("Pokémon")
        else:
            out.append(w.capitalize())
    return " ".join(out)


def text(s):
    if isinstance(s, list):
        s = "".join(s)
    return re.sub(r"\s+", " ", (s or "").replace("\\n", " ")).strip()


def apportion(weights, total):
    """Whole-number shares of ``total`` in proportion to ``weights`` (largest remainder; ties keep order)."""
    s = sum(weights.values())
    exact = OrderedDict((k, w * total / s) for k, w in sorted(weights.items(), key=lambda kv: -kv[1]))
    out = OrderedDict((k, int(v)) for k, v in exact.items())
    left = total - sum(out.values())
    for k in sorted(exact, key=lambda k: -(exact[k] - int(exact[k])))[:left]:
        out[k] += 1
    return out


class Build:
    def __init__(self, src: Source):
        self.s = src
        self.warnings = []
        self.shared = OUT / "shared" / "platinum"
        self.out = OUT / "games" / GAME
        self.lock = json.loads((HERE / "sources.lock.json").read_text())

    # -- shared ---------------------------------------------------------------
    def build_shared(self):
        s = self.s
        # items first: moves and species name items by their file stems
        self.items_raw = OrderedDict()
        for p in sorted(p for p in s.paths if p.startswith("res/items/data/") and p.endswith(".json")):
            self.items_raw[p.rsplit("/", 1)[1][:-5]] = s.json(p)
        self.item_by_norm = {norm(i): i for i in self.items_raw}

        moves, self.move_by_norm = [], {}
        type_ids = set()
        for mid in s.dirs("res/moves/", "data.json"):
            m = s.json(f"res/moves/{mid}/data.json")
            if mid in ("none",) or not m.get("name") or m["name"] in ("-", "—"):
                continue
            t = const_id(m["type"], "TYPE_")
            type_ids.add(t)
            cat = {"CLASS_PHYSICAL": "physical", "CLASS_SPECIAL": "special", "CLASS_STATUS": "status"}[m["class"]]
            eff = m.get("effect") or {}
            rec = OrderedDict(id=mid, name=m["name"], type=t, category=cat, power=m.get("power", 0), accuracy=m.get("accuracy", 0),
                              pp=m["pp"], priority=m.get("priority", 0), target=TARGETS.get(m.get("range"), "selected"),
                              effect=const_id(eff.get("type", "BATTLE_EFFECT_HIT"), "BATTLE_EFFECT_"), effect_chance=eff.get("chance", 0),
                              flags=[FLAGS[f] for f in m.get("flags", []) if f in FLAGS], description=text(m.get("description")))
            moves.append(rec)
            self.move_by_norm[norm(mid)] = mid
        self.moves = moves
        self.move_ids = {m["id"] for m in moves}

        era = "gen2_5"
        ch = chart(era)
        names = s.text("pokemon_type_names")
        type_names = {norm(v): v for v in names.values() if v}
        types = []
        for i, t in enumerate(ch):
            types.append(OrderedDict(id=t, name=type_names.get(t, t.capitalize()), num=i))
        if "mystery" in type_ids:
            types.append(OrderedDict(id="mystery", name="???", num=len(types)))
        self.types = types

        self.machines = []
        for iid, it in self.items_raw.items():
            if re.fullmatch(r"(tm|hm)\d\d", iid):
                mv = self.move(it["teachesMove"])
                self.machines.append(OrderedDict(item=iid, kind=iid[:2], number=int(iid[2:]), move=mv))
        self.machines.sort(key=lambda m: (m["kind"] == "hm", m["number"]))
        self.machine_move = {m["item"]: m["move"] for m in self.machines}

        ab_names = list(s.text("ability_names").values())
        ab_desc = list(s.text("ability_descriptions").values())
        self.abilities = []
        for i, n in enumerate(ab_names):
            if i == 0 or not n or n.strip() in ("-", ""):
                continue
            self.abilities.append(OrderedDict(id=re.sub(r"[^a-z0-9]+", "_", n.lower()).strip("_"), num=i, name=n,
                                              description=text(ab_desc[i]) if i < len(ab_desc) else None))
        self.ability_by_norm = {norm(a["id"]): a["id"] for a in self.abilities}

        natures = json.loads((OUT / "shared" / "gen3" / "natures.json").read_text(encoding="utf-8"))
        pl_names = list(s.text("nature_names").values())
        if [n["name"] for n in natures["natures"]] != pl_names[:25]:
            raise SystemExit("Platinum's nature names differ from shared/gen3/natures.json")
        self.natures = natures["natures"]

    def move(self, const):
        mid = self.move_by_norm.get(norm(const_id(const, "MOVE_")))
        if not mid:
            raise SystemExit(f"unknown move {const}")
        return mid

    def item(self, const):
        if const in (None, "ITEM_NONE"):
            return None
        iid = self.item_by_norm.get(norm(const_id(const, "ITEM_")))
        if not iid:
            raise SystemExit(f"unknown item {const}")
        return iid

    def ability(self, const):
        aid = self.ability_by_norm.get(norm(const_id(const, "ABILITY_")))
        if not aid:
            raise SystemExit(f"unknown ability {const}")
        return aid

    def write_shared(self):
        dump(self.shared / "types.json", OrderedDict(**header("types", None), era="gen2_5", types=self.types, chart=chart("gen2_5")))
        dump(self.shared / "moves.json", OrderedDict(**header("moves", None), moves=self.moves))
        dump(self.shared / "machines.json", OrderedDict(**header("machines", None), machines=self.machines))
        dump(self.shared / "abilities.json", OrderedDict(**header("abilities", None), abilities=self.abilities))
        dump(self.shared / "natures.json", OrderedDict(**header("natures", None), natures=self.natures,
                                                        notes="Same 25 natures as Gen 3 (checked against Platinum's nature names)."))

    # -- species --------------------------------------------------------------
    def build_species(self):
        s = self.s
        order = [l.strip() for l in s.r.read_text("generated/species.txt").splitlines() if l.strip()]
        self.dex = {const_id(c, "SPECIES_"): i for i, c in enumerate(order) if c not in ("SPECIES_NONE",) and i <= 493}
        self.species_by_norm = {norm(k): k for k in self.dex}
        gen3 = {x["id"]: x["name"] for x in json.loads((OUT / "games" / "emerald" / "species.json").read_text(encoding="utf-8"))["species"]}
        raw = {}
        for sid in s.dirs("res/pokemon/", "data.json"):
            if sid in self.dex:
                raw[sid] = s.json(f"res/pokemon/{sid}/data.json")
        self.raw_species = raw
        out = []
        for sid in sorted(raw, key=self.dex.get):
            d = raw[sid]
            bs = {STATS[k]: v for k, v in d["base_stats"].items()}
            types = list(OrderedDict.fromkeys(const_id(t, "TYPE_") for t in d["types"]))
            abil = [self.ability(a) for a in OrderedDict.fromkeys(d["abilities"]) if a != "ABILITY_NONE"]
            female, byte = FEMALE[d["gender_ratio"]]
            name = gen3.get(sid) or NAME_FIXES.get(sid) or d["pokedex_data"]["en"]["name"].title()
            held = {k: self.item(v) for k, v in d.get("held_items", {}).items() if v not in (None, "ITEM_NONE")}
            rec = OrderedDict(id=sid, dex=self.dex[sid], name=name, types=types,
                              base_stats=OrderedDict((k, bs[k]) for k in ("hp", "atk", "def", "spa", "spd", "spe")),
                              abilities=abil, growth_rate=const_id(d["exp_rate"], "EXP_RATE_"), catch_rate=d["catch_rate"],
                              base_exp=d["base_exp_reward"], ev_yield={STATS[k]: v for k, v in d["ev_yields"].items() if v},
                              female_percent=female, gender_ratio_byte=byte,
                              egg_groups=list(OrderedDict.fromkeys("undiscovered" if g == "EGG_GROUP_NONE" else const_id(g, "EGG_GROUP_")
                                                                   for g in d["egg_groups"])),
                              egg_cycles=d["hatch_cycles"], base_friendship=d["base_friendship"], safari_flee_rate=d.get("safari_flee_rate", 0),
                              held_items=held, evolutions=[self.evolution(e) for e in d.get("evolutions", [])])
            out.append(rec)
        by_id = {x["id"]: x for x in out}
        prev = {}
        for x in out:
            for e in x["evolutions"]:
                prev.setdefault(e["to"], x["id"])

        def root(sid):
            while sid in prev:
                sid = prev[sid]
            return sid

        for x in out:
            x["evolves_from"] = prev.get(x["id"])
            x["family"] = root(x["id"])
        self.species = out
        self.species_by_id = by_id

    def species_id(self, const):
        sid = self.species_by_norm.get(norm(const_id(const, "SPECIES_")))
        if not sid:
            raise SystemExit(f"unknown species {const}")
        return sid

    def evolution(self, e):
        kind, *params, to = e
        to = self.species_id(to)
        rec = OrderedDict(to=to)
        p = params[0] if params else None
        lvl = {"EVO_LEVEL", "EVO_LEVEL_FEMALE", "EVO_LEVEL_MALE", "EVO_LEVEL_NINJASK", "EVO_LEVEL_SHEDINJA", "EVO_LEVEL_ATK_LT_DEF",
               "EVO_LEVEL_ATK_GT_DEF", "EVO_LEVEL_ATK_EQ_DEF", "EVO_LEVEL_PID_LOW", "EVO_LEVEL_PID_HIGH"}
        cond = {"EVO_LEVEL_FEMALE": "female", "EVO_LEVEL_MALE": "male", "EVO_LEVEL_SHEDINJA": "shedinja_spare_slot_and_ball",
                "EVO_LEVEL_ATK_LT_DEF": "atk_lt_def", "EVO_LEVEL_ATK_GT_DEF": "atk_gt_def", "EVO_LEVEL_ATK_EQ_DEF": "atk_eq_def",
                "EVO_LEVEL_PID_LOW": "personality_silcoon", "EVO_LEVEL_PID_HIGH": "personality_cascoon",
                "EVO_LEVEL_HAPPINESS_DAY": "day", "EVO_LEVEL_HAPPINESS_NIGHT": "night", "EVO_USE_ITEM_MALE": "male",
                "EVO_USE_ITEM_FEMALE": "female", "EVO_LEVEL_MOSS_ROCK": "moss_rock", "EVO_LEVEL_ICE_ROCK": "ice_rock",
                "EVO_LEVEL_MAGNETIC_FIELD": "magnetic_field", "EVO_LEVEL_WITH_HELD_ITEM_DAY": "day", "EVO_LEVEL_WITH_HELD_ITEM_NIGHT": "night"}
        if kind in lvl:
            rec.update(method="level", level=p)
        elif kind.startswith("EVO_LEVEL_HAPPINESS"):
            rec["method"] = "friendship"
        elif kind == "EVO_TRADE":
            rec["method"] = "trade"
        elif kind == "EVO_TRADE_WITH_HELD_ITEM":
            rec.update(method="trade_item", item=self.item(p))
        elif kind.startswith("EVO_USE_ITEM"):
            rec.update(method="item", item=self.item(p))
        elif kind.startswith("EVO_LEVEL_WITH_HELD_ITEM"):
            rec.update(method="level", item=self.item(p))
        elif kind == "EVO_LEVEL_KNOW_MOVE":
            rec.update(method="level", condition="knows_" + self.move(p))
        elif kind == "EVO_LEVEL_SPECIES_IN_PARTY":
            rec.update(method="level", condition="party_" + self.species_id(p))
        elif kind == "EVO_LEVEL_BEAUTY":
            rec.update(method="beauty", beauty=p)
        elif kind in cond:
            rec["method"] = "level"
        else:
            raise SystemExit(f"unmapped evolution {kind}")
        if kind in cond:
            rec["condition"] = cond[kind]
        return rec

    def build_learnsets(self):
        out = OrderedDict()
        for x in self.species:
            ls = self.raw_species[x["id"]].get("learnset") or {}
            chain, sid = [x["id"]], x["id"]
            while self.species_by_id[sid]["evolves_from"]:
                sid = self.species_by_id[sid]["evolves_from"]
                chain.append(sid)
            egg_src = next((c for c in reversed(chain) if (self.raw_species[c].get("learnset") or {}).get("egg_moves")), None)
            egg = [self.move(m) for m in self.raw_species[egg_src]["learnset"]["egg_moves"]] if egg_src else []
            rec = OrderedDict(level_up=[[lvl, self.move(m)] for lvl, m in ls.get("by_level", [])],
                              machines=[t.lower() for t in ls.get("by_tm", [])],
                              tutor=[self.move(m) for m in ls.get("by_tutor", [])], egg=egg)
            if egg_src and egg_src != x["id"]:
                rec["egg_moves_from"] = egg_src
            out[x["id"]] = rec
        self.learnsets = out

    # -- places ---------------------------------------------------------------
    def build_locations(self):
        s = self.s
        names = s.text("location_names")
        maps = {}
        for m in s.dirs("res/field/maps/", "header.json"):
            maps[m] = s.json(f"res/field/maps/{m}/header.json")["locationName"].replace("LocationNames_Text_", "")
        groups = defaultdict(list)
        for m, g in sorted(maps.items()):
            groups[g].append(m)
        covered = {g for _, gs, *_ in C.LOCATIONS for g in gs}
        missing = set(groups) - covered - C.EXCLUDED_GROUPS
        if missing:
            raise SystemExit(f"locationName groups neither placed nor excluded: {sorted(missing)}")
        self.wild = {}
        for m in maps:
            p = f"res/field/maps/{m}/encounters.json"
            if p in s.r_paths:
                e = s.json(p)
                if self.has_wild(e):
                    self.wild[m] = e
        self.map_to_loc, locs = {}, []
        for lid, gs, region, req, kind, extra in C.LOCATIONS:
            areas = []
            for g in gs:
                if g not in groups:
                    raise SystemExit(f"{lid}: no maps named {g}")
                for m in groups[g]:
                    self.map_to_loc[m] = lid
                    a = OrderedDict(id=m, name=words(m), map=m, has_wild_encounters=m in self.wild)
                    if m in extra.get("area_requires", {}):
                        a["requires"] = extra["area_requires"][m]
                    areas.append(a)
            for m in extra.get("area_requires", {}):
                if m not in {a["id"] for a in areas}:
                    raise SystemExit(f"{lid}: area_requires names {m}, not one of its maps")
            name = extra.get("name") or names[f"LocationNames_Text_{gs[0]}"]
            areas.sort(key=lambda a: (a["id"] != lid, a["id"]))  # the place's own map first, then by name
            locs.append(OrderedDict(id=lid, name=name, region=region, kind=kind, requires=list(req), postgame=bool(extra.get("postgame")),
                                    encounter_areas=[a["id"] for a in areas if a["has_wild_encounters"]], areas=areas))
        self.locations = locs
        self.loc_by_id = {l["id"]: l for l in locs}
        self.loc_order = {l["id"]: i for i, l in enumerate(locs)}
        self.area_req = {a["id"]: a.get("requires", []) for l in locs for a in l["areas"]}

    @staticmethod
    def has_wild(e):
        land = e.get("land_rate", 0) and any(x["species"] != "SPECIES_NONE" for x in e["land_encounters"])
        water = any(e.get(f"{k}_rate", 0) and any(x["species"] != "SPECIES_NONE" for x in e[f"{k}_encounters"]) for k in WATER_RATES)
        return bool(land or water)

    def requires_for(self, m, extra=()):
        loc = self.loc_by_id[self.map_to_loc[m]]
        out = list(loc["requires"])
        for r in self.area_req.get(m, []) + list(extra):
            if r not in out:
                out.append(r)
        return out

    # -- encounters -----------------------------------------------------------
    def build_encounters(self):
        out = []
        for m in sorted(self.wild, key=lambda m: (self.loc_order[self.map_to_loc[m]], m)):
            e = self.wild[m]
            methods = []
            if e.get("land_rate"):
                methods += self.land_tables(e)
            for key, rates in WATER_RATES.items():
                rate = e.get(f"{key}_rate", 0)
                rows = e[f"{key}_encounters"]
                if not rate or all(r["species"] == "SPECIES_NONE" for r in rows):
                    continue
                slots = [OrderedDict(slot=i, species=self.species_id(r["species"]), min_level=r["level_min"], max_level=r["level_max"], rate=rates[i])
                         for i, r in enumerate(rows) if r["species"] != "SPECIES_NONE"]
                methods.append(self.method(key, [], list(C.METHOD_REQUIRES[key]), rate, slots))
            out.append(OrderedDict(area=m, location=self.map_to_loc[m], variant="default", requires=[], methods=methods))
        self.encounters = out
        self.special_tables()

    def special_tables(self):
        """Honey trees, the Great Marsh and Trophy Garden daily Pokémon, and the Mt. Coronet Feebas tiles."""
        out = self.encounters
        by_area = {e["area"]: e for e in out if e["variant"] == "default"}

        def record(m):
            if m not in by_area:
                rec = OrderedDict(area=m, location=self.map_to_loc[m], variant="default", requires=[], methods=[])
                out.append(rec)
                by_area[m] = rec
                loc = self.loc_by_id[self.map_to_loc[m]]
                next(a for a in loc["areas"] if a["id"] == m)["has_wild_encounters"] = True
                loc["encounter_areas"] = [a["id"] for a in loc["areas"] if a["has_wild_encounters"]]
            return by_area[m]

        # Honey trees (src/overlay005/honey_tree.c): one table per tree kind, aggregated over the
        # encounter groups and slots, given that something appears (the "nothing" roll is dropped).
        src = self.s.r.read_text("src/overlay005/honey_tree.c")
        body = re.search(r"sHoneyTreeMapHeaderIDs\[NUM_HONEY_TREES\] = \{(.*?)\};", src, re.S).group(1)
        tree_maps = [h.lower() for h in re.findall(r"MAP_HEADER_(\w+)", body)]
        groups = self.s.json("res/field/maps/encounters_honey_tree.json")
        tables = {(): {"common": 70, "uncommon": 20}, ("munchlax_tree",): {"common": 20, "uncommon": 70, "rare": 1}}
        honey = {}
        for cond, weights in tables.items():
            share = defaultdict(float)
            for g, w in weights.items():
                for i, sp in enumerate(groups[g]):
                    share[self.species_id(sp)] += w * C.HONEY_SLOT_RATES[i]
            honey[cond] = apportion(share, 100)
        for m in tree_maps:
            if m not in self.map_to_loc:
                raise SystemExit(f"honey tree on unplaced map {m}")
            for cond, rates in honey.items():
                slots = [OrderedDict(slot=i, species=sp, min_level=5, max_level=15, rate=r) for i, (sp, r) in enumerate(rates.items())]
                record(m)["methods"].append(self.method("honey_tree", list(cond), self.requires_for(m, C.METHOD_REQUIRES["honey_tree"]),
                                                        None, slots))
        self.honey_tree_maps = tree_maps

        # Daily Pokémon: slots 6 and 7 (10% of the grass) become one species a day, drawn from a pool
        # (src/overlay006/great_marsh_daily_encounters.c, trophy_garden_daily_encounters.c). Each pool
        # is its own table: the chance a given species is the day's one.
        marsh = self.s.json("res/field/maps/encounters_great_marsh_lookout.json")
        trophy = self.s.json("res/field/maps/trophy_garden/encounters.json")["daily_encounters"]
        pools = [(m, ["daily:great_marsh"], [], marsh["before_national_dex"]) for m in C.GREAT_MARSH_MAPS]
        pools += [(m, ["daily:great_marsh", "story:national_dex"], ["flag:national_dex"], marsh["after_national_dex"]) for m in C.GREAT_MARSH_MAPS]
        pools += [("trophy_garden", ["daily:trophy_garden"], ["flag:national_dex"], trophy)]
        for m, cond, need, pool in pools:
            e = self.wild[m]
            lv = [r["level"] for r in e["land_encounters"][6:8]]
            share = defaultdict(float)
            for sp in pool:
                share[self.species_id(sp)] += 1
            rates = apportion(share, 100)
            slots = [OrderedDict(slot=i, species=sp, min_level=min(lv), max_level=max(lv), rate=r) for i, (sp, r) in enumerate(rates.items())]
            record(m)["methods"].append(self.method("land", cond, self.requires_for(m, list(C.METHOD_REQUIRES["land"]) + need),
                                                    e["land_rate"], slots, approximate_note=DAILY_POOL_NOTE))

        # Feebas (src/overlay006/feebas_fishing.c): four water tiles of Mt. Coronet B1F, fixed per save.
        m = C.FEEBAS_MAP
        methods = []
        for rod in ("old_rod", "good_rod", "super_rod"):
            slots = [OrderedDict(slot=0, species="feebas", min_level=10, max_level=20, rate=100)]
            methods.append(self.method(rod, [], self.requires_for(m, C.METHOD_REQUIRES[rod]), None, slots))
        out.append(OrderedDict(area=m, location=self.map_to_loc[m], variant="feebas_tiles", requires=[],
                               special_tiles={"species": "feebas", "tiles": 4, "chance_percent": 50},
                               notes="4 random water tiles of Mt. Coronet B1F (fixed per save) are Feebas tiles. Fishing on one with any "
                                     "rod gives Feebas, Lv10-20, half the time; otherwise the default table applies "
                                     "(PlayerAvatar_IsFacingFeebasTile, src/overlay006/feebas_fishing.c).",
                               methods=methods))
        out.sort(key=lambda e: (self.loc_order[e["location"]], e["area"], e["variant"] != "default"))

    def land_tables(self, e):
        base = [(r["species"], r["level"]) for r in e["land_encounters"]]

        def swap(slots, species):
            t = list(base)
            for i, sp in zip(slots, species):
                if sp != "SPECIES_NONE":
                    t[i] = (sp, t[i][1])
            return t

        def slots(t):
            return [OrderedDict(slot=i, species=self.species_id(sp), min_level=lvl, max_level=lvl, rate=LAND_RATES[i])
                    for i, (sp, lvl) in enumerate(t) if sp != "SPECIES_NONE"]

        rate = e["land_rate"]
        req = list(C.METHOD_REQUIRES["land"])
        out = []
        day, night = swap(C.TIME_SLOTS, e["day"]), swap(C.TIME_SLOTS, e["night"])
        if day == base and night == base:
            out.append(self.method("land", [], req, rate, slots(base)))
        else:
            for cond, t in (("time:morning", base), ("time:day", day), ("time:night", night)):
                out.append(self.method("land", [cond], req, rate, slots(t)))
        extras = [(["swarm"], C.SWARM_SLOTS, e["swarms"], ["flag:national_dex"]),
                  (["radar"], C.RADAR_SLOTS, e["radar"], ["item:poke_radar"])]
        extras += [([f"dual_slot:{g}"], C.DUAL_SLOTS, e[g], ["flag:national_dex"]) for g in C.DUAL_SLOT_GAMES]
        for cond, idx, species, need in extras:
            t = swap(idx, species)
            if t != base:
                out.append(self.method("land", cond, req + need, rate, slots(t)))
        return out

    @staticmethod
    def method(key, conditions, requires, rate, slots, approximate_note=None):
        agg = OrderedDict()
        for s in slots:
            a = agg.setdefault(s["species"], {"species": s["species"], "rate": 0, "min_level": s["min_level"], "max_level": s["max_level"]})
            a["rate"] += s["rate"]
            a["min_level"] = min(a["min_level"], s["min_level"])
            a["max_level"] = max(a["max_level"], s["max_level"])
        rec = OrderedDict(method=key)
        if conditions:
            rec["conditions"] = conditions
        rec.update(requires=requires, encounter_rate=rate, species=sorted(agg.values(), key=lambda a: -a["rate"]), slots=slots)
        if approximate_note:
            rec["approximate"] = True
            rec["notes"] = approximate_note
        return rec

    # -- special encounters -----------------------------------------------------
    SCRIPT_MON = re.compile(r"^\s*(GivePokemon|GiveEgg|StartLegendaryBattle|StartWildBattle|StartGiratinaOriginBattle|StartFatefulEncounter)\s+(SPECIES_\w+)(?:,\s*(\d+))?", re.M)

    def script_events(self):
        ev = []
        for m in self.map_to_loc:
            p = f"res/field/maps/{m}/scripts.s"
            if p not in self.s.r_paths:
                continue
            for hit in self.SCRIPT_MON.finditer(self.s.r.read_text(p)):
                ev.append({"map": m, "cmd": hit.group(1), "species": self.species_id(hit.group(2)),
                           "level": int(hit.group(3)) if hit.group(3) else None})
        return ev

    def build_special(self):
        st = C.STARTER
        out = [OrderedDict(id=st["id"], type="starter", name=st["name"], location=st["location"], area=st["area"],
                           species_options=list(C.STARTERS), level=st["level"], choice_group=st["choice_group"], requires=[],
                           notes=st["notes"], source={"decomp": "res/field/maps/route_201/scripts.s (GivePokemon VAR_0x8000, 5)"})]
        seen = set()
        uncurated = []
        for ev in self.script_events():
            key = (ev["map"], ev["species"])
            if key in seen:
                continue
            seen.add(key)
            gift = ev["cmd"] in ("GivePokemon", "GiveEgg")
            table = C.GIFTS if gift else C.STATICS
            cur = next((c for c in table if c["map"] == ev["map"] and c["species"] == ev["species"]), None)
            if not cur:
                uncurated.append(f"{ev['cmd']} {ev['species']} on {ev['map']}")
                continue
            rec = OrderedDict(id=cur["id"], type=cur.get("type", "static"), name=cur["name"], location=self.map_to_loc[ev["map"]],
                              area=ev["map"], species=ev["species"], level=ev["level"] or cur.get("level"))
            for k in ("legendary", "event_only"):
                if cur.get(k):
                    rec[k] = True
            rec["requires"] = self.requires_for(ev["map"], cur.get("requires", []))
            rec["notes"] = cur["notes"]
            rec["source"] = {"decomp": f"res/field/maps/{ev['map']}/scripts.s ({ev['cmd']})"}
            out.append(rec)
        if uncurated:
            raise SystemExit("uncurated gifts or statics: " + "; ".join(uncurated))
        out += self.roamers() + self.trades() + self.fossils()
        missing = {c["id"] for c in C.GIFTS + C.STATICS} - {r["id"] for r in out}
        if missing:
            raise SystemExit(f"curated specials not found in the scripts: {sorted(missing)}")
        out.sort(key=lambda r: self.loc_order[r["location"] or r["roam_locations"][0]])
        self.special = out

    def roamers(self):
        src = self.s.r.read_text("src/roaming_pokemon.c")
        areas = [m.lower() for m in re.findall(r"\[RI_\w+\] = MAP_HEADER_(\w+),", src)]
        for m in areas:
            if m not in self.map_to_loc:
                raise SystemExit(f"roamer route {m} is not placed")
        locs = list(OrderedDict.fromkeys(self.map_to_loc[m] for m in areas))
        out = []
        for r in C.ROAMERS:
            hit = re.search(rf"case {r['slot']}:\s*species = (SPECIES_\w+);\s*level = (\d+);", src)
            if not hit:
                raise SystemExit(f"roamer {r['slot']} not in roaming_pokemon.c")
            out.append(OrderedDict(id=r["id"], type="roamer", name=r["name"], location=None, roam_locations=locs, roam_areas=areas,
                                   species=self.species_id(hit.group(1)), level=int(hit.group(2)), requires=list(r["requires"]),
                                   legendary=True, notes=r["notes"],
                                   source={"decomp": f"src/roaming_pokemon.c RoamingPokemon_ActivateSlot ({r['slot']})"}))
        return out

    def trades(self):
        out = []
        natures = [n["id"] for n in self.natures]
        for m in self.map_to_loc:
            sc = f"res/field/maps/{m}/scripts.s"
            if sc not in self.s.r_paths:
                continue
            for const in sorted(set(re.findall(r"\bNPC_TRADE_(\w+)", self.s.r.read_text(sc)))):
                t = self.s.json(f"res/npc_trades/{const.lower()}.json")
                sid = self.species_id(t["species"])
                sp, pid = self.species_by_id[sid], t["personality"]
                out.append(OrderedDict(
                    id=f"trade_{sid}", type="trade", name=f"Trade: {t['name']} ({sp['name']})", location=self.map_to_loc[m], area=m,
                    species=sid, level=None, requested_species=self.species_id(t["requestedSpecies"]), nickname=t["name"],
                    ot_name=t["otName"], ot_id=t["otID"], held_item=self.item(t.get("heldItem")),
                    ivs={"hp": t["hpIV"], "atk": t["atkIV"], "def": t["defIV"], "spe": t["speedIV"], "spa": t["spAtkIV"], "spd": t["spDefIV"]},
                    ability=G4.ability(pid, sp["abilities"]), nature=G4.nature(pid, natures), gender=G4.gender(pid, sp["gender_ratio_byte"]),
                    requires=self.requires_for(m),
                    notes=f"{t['otName']} trades {t['name']} for your {self.species_by_id[self.species_id(t['requestedSpecies'])]['name']}; "
                          f"it arrives at your Pokémon's level (NPCTrade_CreateMon, src/overlay006/npc_trade.c).",
                    source={"decomp": f"res/npc_trades/{const.lower()}.json"}))
        if len(out) != 4:
            raise SystemExit(f"expected Platinum's 4 in-game trades, found {len(out)}")
        return out

    def fossils(self):
        out = []
        for item, sid, natdex, note in C.FOSSILS:
            if item not in self.item_by_norm.values():
                raise SystemExit(f"unknown fossil {item}")
            name = self.items_raw[item]["name"]
            need = ["item:explorer_kit"] + (["flag:national_dex"] if natdex else [])
            out.append(OrderedDict(id=f"fossil_{item}", type="fossil", name=f"{self.species_by_id[sid]['name']} ({name})", location="oreburgh_city",
                                   area="mining_museum", species=sid, level=20, obtained_at="underground",
                                   requires=self.requires_for("mining_museum", need),
                                   notes=f"Dug up in the Underground and revived at the Oreburgh Mining Museum at Lv20. {note}".strip(),
                                   source={"decomp": "src/underground/mining.c sMiningTreasures; res/field/maps/mining_museum/scripts.s"}))
        return out

    # -- items ----------------------------------------------------------------
    def build_items(self):
        catalog = []
        for iid, it in self.items_raw.items():
            if iid in ("none",) or not it.get("name") or it["name"] in ("???", "-"):
                continue
            pocket = it.get("fieldPocket", "POCKET_ITEMS")
            rec = OrderedDict(id=iid, name=it["name"], price=it.get("price", 0), pocket=POCKETS.get(pocket, const_id(pocket, "POCKET_")),
                              key_item=pocket == "POCKET_KEY_ITEMS", description=text(it.get("description")))
            if iid in self.machine_move:
                rec["machine"] = {"kind": iid[:2], "number": int(iid[2:]), "move": self.machine_move[iid]}
            if iid in C.KEY_ITEMS:
                rec["unlocks"] = C.KEY_ITEMS[iid]
            catalog.append(rec)
        self.items = catalog
        ids = {i["id"] for i in catalog}
        by_camel = {norm(m): m for m in self.map_to_loc}
        placements = []
        self.label_map = {}  # script label -> the map whose events.json places that object
        for m in self.map_to_loc:
            ev = f"res/field/maps/{m}/events.json"
            if ev in self.s.r_paths:
                for o in self.s.json(ev).get("object_events", []):
                    if o.get("script"):
                        self.label_map.setdefault(o["script"], m)
        vis = self.s.r.read_text("res/field/scripts/visible_items.s")
        for label, body in re.findall(r"^(VisibleItems_\w+):\n((?:[ \t]+.*\n)+)", vis, re.M):
            m_item = re.search(r"SetVar VAR_0x8008, (ITEM_\w+)", body)
            m_qty = re.search(r"SetVar VAR_0x8009, (\d+)", body)
            m = self.label_map.get(label) or by_camel.get(norm(label.split("_")[1]))
            if not m_item or not m:
                continue
            iid = self.item(m_item.group(1))
            placements.append(OrderedDict(item=iid, quantity=int(m_qty.group(1)) if m_qty else 1, method="item_ball",
                                          location=self.map_to_loc[m], area=m, requires=self.requires_for(m),
                                          source={"decomp": f"res/field/scripts/visible_items.s {label}"}))
        names = {i["id"]: i["name"] for i in catalog}
        placements += self.hidden_items() + self.gift_items(names) + self.marts() + self.prizes()
        for p in placements:
            if p["item"] not in ids:
                raise SystemExit(f"placement of unknown item {p['item']}")
        placements.sort(key=lambda r: (self.loc_order[r["location"]], r["area"], r["method"], r["item"]))
        self.placements = placements

    def hidden_items(self):
        """bg_events with a hidden_item flag (events.json); the flag names the item in gHiddenItems."""
        table = {}
        for item, qty, flag in re.findall(r"HIDDEN_ITEM_ENTRY\((ITEM_\w+),\s*(\d+),\s*\d+,\s*(FLAG_\w+)\)",
                                          self.s.r.read_text("include/data/field/hidden_items.h")):
            table[flag] = (self.item(item), int(qty))
        out = []
        for m in self.map_to_loc:
            ev = f"res/field/maps/{m}/events.json"
            if ev not in self.s.r_paths:
                continue
            for bg in self.s.json(ev).get("bg_events", []):
                flag = bg.get("hidden_item")
                if not flag:
                    continue
                if flag not in table:
                    self.warnings.append(f"hidden item {flag} on {m} not in hidden_items.h")
                    continue
                item, qty = table[flag]
                out.append(OrderedDict(item=item, quantity=qty, method="hidden", location=self.map_to_loc[m], area=m,
                                       requires=self.requires_for(m), coords=[bg["x"], bg["z"]], source={"decomp": flag}))
        return out

    @staticmethod
    def script_gifts(body):
        """(ITEM_X, count) a map script gives: SetVar VAR_0x8004 names the item (often in an earlier label than the
        CommonScript_AddItemQuantity call, with the count in VAR_0x8005 just before it), or AddItem ITEM_X, n."""
        if "AddItem" not in body:
            return []
        out = []
        for hit in re.finditer(r"^\s*SetVar VAR_0x8004, (ITEM_\w+)$", body, re.M):
            qty = re.search(r"^\s*SetVar VAR_0x8005, (\d+)$", body[hit.end():hit.end() + 2500], re.M)
            out.append((hit.group(1), int(qty.group(1)) if qty else 1))
        out += [(i, int(n)) for i, n in re.findall(r"^\s*AddItem (ITEM_\w+), (\d+),", body, re.M)]
        return out

    def gift_items(self, names):
        """NPC gifts: the scripts load the item and count into VAR_0x8004/5 before CommonScript_AddItemQuantity.
        A gift in a boss's room is from that boss; ITEM_GIFTS words the other key givers."""
        boss_at = {b["area"]: b for b in self.bosses}
        curated = {(iid, self.map_to_loc.get(m, m)): giver for iid, m, giver in C.ITEM_GIFTS}
        out, seen = [], set()
        for m in sorted(self.map_to_loc, key=lambda m: (self.loc_order[self.map_to_loc[m]], m)):
            sc = f"res/field/maps/{m}/scripts.s"
            if sc not in self.s.r_paths:
                continue
            for const, qty in self.script_gifts(self.s.r.read_text(sc)):
                iid = self.item(const)
                loc = self.map_to_loc[m]
                if (iid, m) in seen:
                    continue
                seen.add((iid, m))
                need = list(C.ITEM_GIFT_REQUIRES.get(iid, []))
                boss = boss_at.get(m)
                giver = curated.get((iid, loc)) or (boss["name"] if boss and iid.startswith("tm") else None)
                if boss and boss.get("badge") and iid.startswith("tm"):
                    need.append(f"badge:{boss['badge']}")
                rec = OrderedDict(item=iid, quantity=int(qty), method="gift", location=loc, area=m, requires=self.requires_for(m, need))
                if giver:
                    rec["hint"] = f"Received {names[iid]} from {giver}"
                rec["source"] = {"decomp": f"res/field/maps/{m}/scripts.s (SetVar VAR_0x8004, {const})"}
                out.append(rec)
        found = {(r["item"], r["location"]) for r in out}
        for iid, m, giver in C.ITEM_GIFTS:
            if (iid, self.map_to_loc[m]) not in found:
                raise SystemExit(f"curated item gift {iid} at {m} is not in the scripts")
        return out

    def marts(self):
        """Poké Marts (src/scrcmd_shop.c, include/data/mart_items.h): the common stock grows with the badge count;
        specialty and Veilstone Department Store stocks are fixed lists."""
        h = self.s.r.read_text("include/data/mart_items.h")
        arrays = {name: re.findall(r"\bITEM_\w+", body) for name, body in re.findall(r"const u16 (\w+)\[\] = \{(.*?)\};", h, re.S)}
        special = dict(re.findall(r"\[(MART_SPECIALTIES_ID_\w+)\] = (\w+)", h))
        common = [(self.item(i), int(n, 16)) for i, n in re.findall(r"\{ (ITEM_\w+), (0x[0-9a-fA-F]+) \}", h)]
        # requiredBadges level -> fewest badges that reach it (ScrCmd_PokeMartCommon)
        min_badges = {1: 0, 2: 1, 3: 3, 4: 5, 5: 7, 6: 8}
        prices = {i["id"]: i["price"] for i in self.items}
        out = []
        for m in self.map_to_loc:
            sc = f"res/field/maps/{m}/scripts.s"
            if sc not in self.s.r_paths:
                continue
            body = self.s.r.read_text(sc)
            stock = []
            if "PokeMartCommon" in body:
                for iid, level in common:
                    n = min_badges[level]
                    stock.append((iid, [f"badge:{C.BADGES[n - 1]}"] if n else [], "PokeMartCommonItems"))
            for sid in re.findall(r"PokeMartSpecialties\w* (MART_SPECIALTIES_ID_\w+)", body):
                for c in arrays[special[sid]]:
                    stock.append((self.item(c), [], special[sid]))
            for iid, need, src in stock:
                out.append(OrderedDict(item=iid, quantity=None, method="mart", location=self.map_to_loc[m], area=m, price=prices[iid],
                                       requires=self.requires_for(m, need), source={"decomp": f"include/data/mart_items.h {src}"}))
        return out

    def prizes(self):
        src = self.s.r.read_text("src/scrcmd_game_corner_prize.c")
        m = C.GAME_CORNER_PRIZE_MAP
        return [OrderedDict(item=self.item(i), quantity=1, method="game_corner", location=self.map_to_loc[m], area=m, coins=int(c),
                            requires=self.requires_for(m, ["item:coin_case"]),
                            source={"decomp": "src/scrcmd_game_corner_prize.c sGameCornerPrizeData"})
                for i, c in re.findall(r"\{ (ITEM_\w+), (\d+) \}", src)]

    def build_tutors(self):
        """Shard tutors (res/pokemon/move_tutors.json, paid in shards per src/overlay005/scrcmd_move_tutor.c),
        plus Grandma Wilma's Draco Meteor and the Route 228 starter moves."""
        out = []
        for t in self.s.json("res/pokemon/move_tutors.json"):
            m = C.TUTOR_MAPS[t["location"]]
            cost = OrderedDict((f"{c}_shard", t[f"{c}Cost"]) for c in ("red", "blue", "yellow", "green") if t[f"{c}Cost"])
            words = ", ".join(f"{n} {self.items_raw[k]['name']}{'s' if n > 1 else ''}" for k, n in cost.items())
            out.append(OrderedDict(move=self.move(t["move"]), one_time=False, location=self.map_to_loc[m], area=m, requires=self.requires_for(m),
                                   cost=cost, notes=f"Move tutor; costs {words} each time.",
                                   source={"decomp": f"res/pokemon/move_tutors.json ({t['location']})"}))
        finals = lambda ids: [x for x in ids if x in self.species_by_id]  # noqa: E731
        dragons = [x["id"] for x in self.species if "dragon" in x["types"]]
        for move, m, species, note in (
                ("draco_meteor", "route_210_grandma_wilma_house", dragons, "Grandma Wilma teaches it to a Dragon-type with maximum friendship."),
                ("blast_burn", "route_228_north_house", finals(["charizard", "typhlosion", "blaziken", "infernape"]), C.ULTIMATE_NOTE),
                ("hydro_cannon", "route_228_north_house", finals(["blastoise", "feraligatr", "swampert", "empoleon"]), C.ULTIMATE_NOTE),
                ("frenzy_plant", "route_228_north_house", finals(["venusaur", "meganium", "sceptile", "torterra"]), C.ULTIMATE_NOTE)):
            if move.upper() not in self.s.r.read_text(f"res/field/maps/{m}/scripts.s"):
                raise SystemExit(f"{move} tutor not in {m}")
            out.append(OrderedDict(move=move, one_time=False, location=self.map_to_loc[m], area=m, requires=self.requires_for(m),
                                   species=species, notes=note, source={"decomp": f"res/field/maps/{m}/scripts.s"}))
        out.sort(key=lambda t: (self.loc_order[t["location"]], t["move"]))
        self.tutors = out
        for t in out:  # the species-limited tutors, as FRLG's Cape Brink moves are listed
            for sid in t.get("species", []):
                ls = self.learnsets[sid].setdefault("special_tutor", [])
                if t["move"] not in ls:
                    ls.append(t["move"])

    # -- trainers and bosses ----------------------------------------------------
    def default_moves(self, sid, level):
        lu = [mv for lvl, mv in self.learnsets[sid]["level_up"] if lvl <= level]
        out = []
        for mv in lu:
            if mv in out:
                out.remove(mv)
            out.append(mv)
        return out[-4:]

    def load_trainer_tables(self):
        """Trainer and class numbers (the PID seed uses both) and each class's gender and name."""
        r = self.s.r

        def lines(path):
            out = [l.strip() for l in r.read_text(path).splitlines()]
            while out and not out[-1]:
                out.pop()
            return out

        self.trainer_num = {c: i for i, c in enumerate(lines("generated/trainers.txt"))}
        self.class_num = {c: i for i, c in enumerate(lines("generated/trainer_classes.txt"))}
        genders = dict(re.findall(r"\[(TRAINER_CLASS_\w+)\]\s*=\s*(GENDER_\w+)", r.read_text("include/data/trainer_class_genders.h")))
        missing = set(self.class_num) - set(genders) - {"TRAINER_CLASS_MAX"}
        if missing:
            raise SystemExit(f"trainer classes without a gender: {sorted(missing)}")
        self.class_gender = {c: "female" if g == "GENDER_FEMALE" else "male" for c, g in genders.items()}
        self.class_names = [n.replace("₧₦", "Pokémon") for n in self.s.text("trainer_class_names").values()]

    def build_bosses(self):
        self.trainers_by_id, bosses = OrderedDict(), []
        for bid, name, kind, loc, tr, extra in C.BOSSES:
            specs = tr if isinstance(tr, list) else [(None, tr)]
            if loc not in self.loc_by_id:
                raise SystemExit(f"boss {bid}: unknown location {loc}")
            area = extra.get("gym") if extra.get("gym") in self.map_to_loc else self.loc_by_id[loc]["areas"][0]["id"]
            variants = []
            for starter, tid in specs:
                t = self.trainers_by_id.get(tid) or self.trainer(tid, loc, area, boss=True)
                self.trainers_by_id[tid] = t
                variants.append(OrderedDict(player_starter=starter, trainer=tid, max_level=t["max_level"], party_size=len(t["party"])))
            rec = OrderedDict(id=bid, name=name, kind=kind, location=loc, area=area)
            if "badge" in extra:
                rec["badge"] = extra["badge"]
            rec["level_cap"] = max(v["max_level"] for v in variants)
            rec["variants"] = variants
            bosses.append(rec)
        self.bosses = bosses

    TRAINER_BATTLE = re.compile(r"^\s*Start(?:Trainer|Tag|First)Battle\b(.*)$", re.M)

    def build_trainers(self):
        """Every trainer a run can fight: each map's trainer objects (events.json) and the trainers its
        script starts a battle with. Bosses keep their curated place; rematches (Vs. Seeker tables)
        and the Battle Zone facilities are not placed on a map and are left out."""
        placed = OrderedDict()
        for m in sorted(self.map_to_loc, key=lambda m: (self.loc_order[self.map_to_loc[m]], m)):
            consts = []
            ev = f"res/field/maps/{m}/events.json"
            if ev in self.s.r_paths:
                consts += [o["trainer"]["id"] for o in self.s.json(ev).get("object_events", []) if o.get("trainer")]
            sc = f"res/field/maps/{m}/scripts.s"
            if sc in self.s.r_paths:
                body = self.s.r.read_text(sc)
                for args in self.TRAINER_BATTLE.findall(body):
                    consts += re.findall(r"\bTRAINER_\w+", args)
                for var in re.findall(r"^\s*StartTrainerBattle (VAR_\w+)", body, re.M):  # SetVar VAR_0x8007, TRAINER_X first
                    consts += re.findall(rf"^\s*SetVar {var}, (TRAINER_\w+)", body, re.M)
            for c in consts:
                if c in ("TRAINER_NONE",) or c not in self.trainer_num:
                    continue
                placed.setdefault(const_id(c, "TRAINER_"), m)
        boss_ids = set(self.trainers_by_id)
        for tid, m in placed.items():
            if tid in boss_ids or f"res/trainers/data/{tid}.json" not in self.s.r_paths:
                continue
            self.trainers_by_id[tid] = self.trainer(tid, self.map_to_loc[m], m, boss=False)
        order = {tid: i for i, tid in enumerate(placed)}
        self.trainers = sorted(self.trainers_by_id.values(), key=lambda t: (self.loc_order[t["location"]], order.get(t["id"], 1 << 30), t["id"]))
        self.n_trainers_placed = len(placed)

    def trainer(self, tid, loc, area, boss):
        p = f"res/trainers/data/{tid}.json"
        if p not in self.s.r_paths:
            raise SystemExit(f"no trainer file {p}")
        t = self.s.json(p)
        const = "TRAINER_" + tid.upper()
        if const not in self.trainer_num:
            raise SystemExit(f"{tid}: not in generated/trainers.txt")
        cls_const = t["class"]
        num, cls = self.trainer_num[const], self.class_num[cls_const]
        party = []
        for mon in t["party"]:
            sid = self.species_id(mon["species"])
            sp = self.species_by_id[sid]
            custom = bool(mon.get("moves"))
            moves = [self.move(m) for m in mon["moves"] if m != "MOVE_NONE"] if custom else self.default_moves(sid, mon["level"])
            iv_scale = mon.get("iv_scale", 0)
            pid = G4.personality(num, cls, self.class_gender[cls_const], iv_scale, mon["level"], self.dex[sid])
            rec = OrderedDict(species=sid, level=mon["level"], moves=moves, moves_custom=custom, iv=G4.ivs(iv_scale),
                              ability=G4.ability(pid, sp["abilities"]), gender=G4.gender(pid, sp["gender_ratio_byte"]),
                              nature=G4.nature(pid, [n["id"] for n in self.natures]))
            if mon.get("form"):
                rec["form"] = mon["form"]
            if self.item(mon.get("item")):
                rec["held_item"] = self.item(mon["item"])
            party.append(rec)
        rec = OrderedDict(id=tid, name=t["name"])
        if cls_const == "TRAINER_CLASS_RIVAL":  # the decomp's placeholder; the game shows Barry
            rec.update(name="Barry", rom_name=t["name"])
        return OrderedDict(**rec, class_id=const_id(cls_const, "TRAINER_CLASS_"), class_name=self.class_names[cls],
                           location=loc, area=area, double_battle=t.get("double_battle", False), is_boss=boss,
                           items=[self.item(i) for i in t.get("items", []) if i != "ITEM_NONE"],
                           max_level=max(m["level"] for m in party), party=party)

    def build_timeline(self):
        after = defaultdict(list)
        for b in self.bosses:
            after[C.BOSS_AFTER.get(b["id"], b["location"])].append(b["id"])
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
        self.timeline = tl

    # -- obtainability and sprites ------------------------------------------------
    def finish_species(self):
        got = set(C.STARTERS)
        for e in self.encounters:
            for m in e["methods"]:
                got |= {s["species"] for s in m["slots"]}
        got |= {r["species"] for r in self.special if "species" in r and not r.get("event_only")}
        fams = {self.species_by_id[x]["family"] for x in got}
        store = self.shared / "sprites"
        for x in self.species:
            x["version_exclusive"] = None
            x["obtainable"] = x["family"] in fams
            slug = {"nidoran_f": "nidoran-f", "nidoran_m": "nidoran-m", "mr_mime": "mr-mime", "ho_oh": "ho-oh", "mime_jr": "mime-jr",
                    "porygon_z": "porygon-z"}.get(x["id"], x["id"].replace("_", "-"))
            x["pokemondb_url"] = f"https://pokemondb.net/pokedex/{slug}"
            x["sprites"] = self.sprites(x["id"], store)

    def sprites(self, sid, store):
        out = OrderedDict()
        front = f"res/pokemon/{sid}/male_front.png"
        if front not in self.s.r_paths:
            front = f"res/pokemon/{sid}/female_front.png"
        for kind, path, size in (("front", front, 80), ("icon", f"res/pokemon/{sid}/icon.png", 32)):
            if not self.s.r.has(path):
                self.warnings.append(f"no {kind} sprite for {sid}")
                continue
            w, h, px, pal = read_indexed(self.s.r.cached(path))
            tmp = store / kind / f"{sid}.tmp.png"
            write_indexed(tmp, size, size, [row[:size] for row in px[:size]], pal)
            data = tmp.read_bytes()
            tmp.unlink()
            dest = store / kind / f"{sid}-{hashlib.sha256(data).hexdigest()[:8]}.png"
            dest.write_bytes(data)
            out[kind] = f"{SHARED}/sprites/{kind}/{dest.name}"
        return out

    # -- smogon ---------------------------------------------------------------
    def build_sets(self):
        src = self.lock["smogon_sets"]
        r = PinnedRepo("pkmn/smogon", src["commit"])
        raw = r.json("data/sets/gen4.json")
        # Drop item choices with no Platinum item of that name ("Mail": the game has only named Mail kinds).
        known = {norm(i["name"]) for i in self.items}
        for name, formats in raw.items():
            for fmt in formats.values():
                for set_name, st in fmt.items():
                    if "item" in st:
                        items = st["item"] if isinstance(st["item"], list) else [st["item"]]
                        keep = [i for i in items if norm(i) in known or i == "No Item"]
                        for i in items:
                            if i not in keep:
                                self.warnings.append(f"sets: {name} ({set_name}) item {i!r} dropped, no such item in Platinum")
                        if keep:
                            st["item"] = keep
                        else:
                            del st["item"]
        sets, warnings = build_sets(raw, self.species, self.moves, self.abilities, self.items, self.natures)
        dump(self.shared / "sets.json", OrderedDict(
            **header("sets", None),
            source={"name": "Smogon DPP sets via pkmn/smogon", "url": src["url"], "commit": src["commit"], "path": "data/sets/gen4.json",
                    "license": src["license"]},
            notes="Competitive sets, not in-game advice: treat them as a strong signal. moves[] is one list per slot; "
                  "more than one id is a choice. hidden_power_<type> is Hidden Power of that type.",
            species=sets))
        self.n_sets = len(sets)
        self.warnings += [f"sets: {w}" for w in warnings]

    # -- write ------------------------------------------------------------------
    def write(self):
        o = self.out
        dump(o / "species.json", OrderedDict(**header("species"), species=self.species))
        dump(o / "learnsets.json", OrderedDict(**header("learnsets"), learnsets=self.learnsets))
        dump(o / "tutors.json", OrderedDict(**header("tutors"), tutors=self.tutors))
        regions = [r for r in C.REGION_NAMES if any(l["region"] == r for l in self.locations)]
        dump(o / "locations.json", OrderedDict(**header("locations"), regions=[{"id": r, "name": C.REGION_NAMES[r]} for r in regions],
                                               locations=self.locations))
        dump(o / "encounters.json", OrderedDict(**header("encounters"), encounters=self.encounters))
        dump(o / "special_encounters.json", OrderedDict(**header("special_encounters"), special_encounters=self.special))
        dump(o / "items.json", OrderedDict(**header("items"), items=self.items))
        dump(o / "item_locations.json", OrderedDict(**header("item_locations"), item_locations=self.placements))
        dump(o / "trainers.json", OrderedDict(**header("trainers"), trainers=self.trainers))
        dump(o / "bosses.json", OrderedDict(**header("bosses"), bosses=self.bosses))
        fm = OrderedDict()
        for f in C.FIELD_MOVES:
            b = C.FIELD_MOVE_BADGE[f]
            fm[f] = {"requires": [f"item:{C.HM_FOR[f]}", f"badge:{b}"], "badge": b, "hm": C.HM_FOR[f]}
        src = self.lock["pokeplatinum"]
        game = OrderedDict(**header("game"))
        game.update(
            id=GAME, name="Pokémon Platinum", generation=4, region="sinnoh", status="complete", version_group="platinum",
            shared_data=SHARED, counterpart=None, evil_team="Team Galactic", starters=list(C.STARTERS), players=C.PLAYERS,
            badges=[{"id": b, "num": i + 1, "name": b.capitalize() + " Badge", "leader": C.BADGE_LEADERS[i],
                     "boss": next(x["id"] for x in self.bosses if x.get("badge") == b)} for i, b in enumerate(C.BADGES)],
            field_moves=fm, story_flags=C.STORY_FLAGS,
            encounter_methods=[{"id": k, "requires": v} for k, v in C.METHOD_REQUIRES.items()],
            timeline=self.timeline,
            files={"species": "species.json", "learnsets": "learnsets.json", "tutors": "tutors.json", "locations": "locations.json",
                   "encounters": "encounters.json", "special_encounters": "special_encounters.json", "items": "items.json",
                   "item_locations": "item_locations.json", "trainers": "trainers.json", "bosses": "bosses.json",
                   "sprites": f"../../{SHARED}/sprites/"},
            counts={"species": len(self.species), "locations": len(self.locations), "encounter_tables": len(self.encounters),
                    "special_encounters": len(self.special), "items": len(self.items), "item_locations": len(self.placements),
                    "trainers": len(self.trainers), "bosses": len(self.bosses), "tutors": len(self.tutors)},
            sources=[
                {"id": "pokeplatinum", "url": src["url"], "commit": src["commit"], "role": "authoritative for all numeric data, scripts, sprites"},
                {"id": "smogon_sets", "url": self.lock["smogon_sets"]["url"], "commit": self.lock["smogon_sets"]["commit"],
                 "role": "recommended sets (data/sets/gen4.json)"},
                {"id": "bulbapedia", "url": "https://bulbapedia.bulbagarden.net/",
                 "role": "human context only: progression order, gates, gift notes (tools/data/tgxdata/platinum_curated.py)"},
            ],
        )
        dump(o / "game.json", game)


def main():
    src = Source(offline=True)
    src.r_paths = set(src.paths)
    b = Build(src)
    for d in (b.out, b.shared):
        if d.exists():
            import shutil
            shutil.rmtree(d)
    b.build_shared()
    b.write_shared()
    b.build_species()
    b.build_learnsets()
    b.build_locations()
    b.build_encounters()
    b.build_special()
    b.load_trainer_tables()
    b.build_bosses()
    b.build_items()
    b.build_trainers()
    b.build_timeline()
    b.build_tutors()
    b.finish_species()
    b.build_sets()
    b.write()
    counts = json.loads((b.out / "game.json").read_text())["counts"]
    print("platinum: " + ", ".join(f"{k}={v}" for k, v in counts.items()) + f", sets={b.n_sets}")
    for w in b.warnings:
        print("  warning:", w)


if __name__ == "__main__":
    main()
