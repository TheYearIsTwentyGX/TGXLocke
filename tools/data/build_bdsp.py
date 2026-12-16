#!/usr/bin/env python3
"""Builds data/games/{brilliant_diamond,shining_pearl} and data/shared/brilliant_diamond_shining_pearl.

    python3 -I tools/data/tgxdata/bdsp.py    # once: caches the pinned sources (resumable)
    python3 -I tools/data/build_bdsp.py      # offline from then on

Run after build_dp.py and build_gen7.py: places, areas and gates are Diamond and Pearl's built data, and ids and
sprites are Generation VII's. Everything the games themselves decide comes from dumps of their tables
(``tgxdata/bdsp.py`` lists the sources):

- species, learnsets, TM and tutor compatibility, evolutions, the TM list, items and the gifts, statics and trades
  from PKHeX; the second learnset source is PokeAPI, and moves are PokeAPI's, rewound to BDSP;
- every wild table from the games' FieldEncountTable (time of day, swarm, Poké Radar, Surf, the rods, honey trees,
  the Great Marsh and Trophy Garden daily Pokémon), checked zone by zone against Diamond and Pearl's tables, against
  PKHeX's slots and against Bulbapedia's BDSP tables;
- the Grand Underground's Hideaways from the games' UgEncount tables, checked against Bulbapedia's Hideaway pages;
- bosses from nuzlocke.app's ``leagues/bdsp.txt`` (order, ids) matched to Bulbapedia's BDSP parties;
- item placements from Bulbapedia's item lists (their BD and SP flags).

The output is contract v2 (docs/data-schema.md). Standard library only.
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

from tgxdata import bdsp as D  # noqa: E402
from tgxdata import bdsp_curated as C  # noqa: E402
from tgxdata import dp_encounters as N  # noqa: E402
from tgxdata import dp_wiki as DW  # noqa: E402
from tgxdata.pokeapi import tail_id  # noqa: E402
from tgxdata.smogon import build_sets  # noqa: E402
from tgxdata.typechart import chart, types as chart_types  # noqa: E402
from tgxdata.wikitext import named, plain, sections, heading_path, templates  # noqa: E402

REPO = HERE.parent.parent
OUT = REPO / "data"
VG = "brilliant_diamond_shining_pearl"
SHARED = f"shared/{VG}"
SPRITES = "shared/gen7"  # Generation VII's store (PokeAPI's sprites at the same pin): the BDSP folders there are webp, with no icons
SCHEMA_VERSION = 2
GEN = 8
GAMES = OrderedDict([("brilliant_diamond", {"name": "Pokémon Brilliant Diamond", "flag": "bd", "counterpart": "shining_pearl", "version": 1}),
                     ("shining_pearl", {"name": "Pokémon Shining Pearl", "flag": "sp", "counterpart": "brilliant_diamond", "version": 2})])
GAME_TYPES = ["normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel", "fire", "water", "grass", "electric",
              "psychic", "ice", "dragon", "dark", "fairy"]
GROWTH = ["medium_fast", "erratic", "fluctuating", "medium_slow", "fast", "slow"]
EGG_GROUPS = [None, "monster", "water_1", "bug", "flying", "field", "fairy", "grass", "human_like", "water_3", "mineral", "amorphous",
              "water_2", "ditto", "dragon", "undiscovered"]
STATS = ["hp", "atk", "def", "spe", "spa", "spd"]
LAND_RATES = [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1]
SURF_RATES = [60, 30, 5, 4, 1]
OLD_RATES = [60, 30, 5, 4, 1]
ROD_RATES = [40, 40, 15, 4, 1]
TIMES = ("morning", "day", "night")
DAILY_SLOTS = (6, 7)  # the two 5% slots the Great Marsh's and the Trophy Garden's daily Pokémon replace
POUCHES = {"General": "items", "Balls": "poke_balls", "Battle": "battle_items", "Key": "key_items", "Medicine": "medicine",
           "Berry": "berries", "Treasure": "items", "Machine": "tm_case"}
PHYSICAL = {"physical", "special", "status"}


def dump(path, obj):
    import build
    build.dump(path, obj)


def header(kind, game=None):
    h = OrderedDict(schema_version=SCHEMA_VERSION, kind=kind)
    if game:
        h["game"] = game
    return h


def slug(s):
    s = (s or "").replace("♀", "_f").replace("♂", "_m").replace("é", "e").replace("É", "e")
    s = s.replace("’", "").replace("'", "").replace(".", "").replace(":", "")
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower().replace("é", "e").replace("♀", "f").replace("♂", "m"))


def text(s):
    return re.sub(r"\s+", " ", (s or "").replace("­", "")).strip()


def flavor(entries, vgs, key="flavor_text"):
    for vg in vgs:
        for e in entries:
            if e["language"]["name"] == "en" and e.get("version_group", {}).get("name") == vg:
                return text(e[key])
    return ""


def cs_list(src, name):
    m = re.search(r"\b" + name + r"\s*=>[^\[]*\[(.*?)\]", src, re.S)
    if not m:
        raise SystemExit(f"PKHeX: no list {name}")
    return [int(x) for x in re.findall(r"\d+", re.sub(r"//[^\n]*", "", m.group(1)))]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


class Build:
    def __init__(self):
        self.warnings, self.report = [], OrderedDict()
        self.pk = D.PKHeX()
        self.api = D.pokeapi()
        self.bp = D.Bulbapedia()
        self.nz = D.nzdata()
        self.fet = D.field_tables()
        self.ug = D.underground()
        self.zones = D.zone_codes()
        g = OUT / "games"
        self.dp = {k: load(g / "diamond" / f"{k}.json") for k in ("locations", "encounters", "special_encounters", "items", "species")}
        self.gen7 = {k: load(g / "ultra_sun" / f"{k}.json") for k in ("species", "items")}
        self.gen7_shared = {k: load(OUT / "shared" / "ultra_sun_ultra_moon" / f"{k}.json") for k in ("moves", "abilities", "natures")}
        self.vg_order = {name: self.api.repo.json(self.api.path("version-group", i))["order"] for name, i in self.api.index("version-group").items()}

    def warn(self, msg):
        self.warnings.append(msg)

    def j(self, endpoint, ident):
        return self.api.repo.json(self.api.path(endpoint, ident))

    # ------------------------------------------------------------ ids
    def load_ids(self):
        names = [n.replace("’", "'") for n in self.pk.lines("text/other/en/text_Species_en.txt")]
        g7 = {}
        for x in self.gen7["species"]["species"]:
            g7.setdefault(x["dex"], x)  # the base form comes first
        self.species_by_num, self.species_name = {}, {}
        for n in range(1, D.NATIONAL + 1):
            sid = g7[n]["id"]
            if norm(names[n]) != norm(g7[n]["name"]):
                raise SystemExit(f"species {n}: PKHeX {names[n]!r}, Gen 7 {g7[n]['name']!r}")
            self.species_by_num[n], self.species_name[sid] = sid, g7[n]["name"]
        self.species_num = {s: n for n, s in self.species_by_num.items()}

        g7m = {m["num"]: m for m in self.gen7_shared["moves"]["moves"]}
        self.gen7_moves = g7m
        self.move_names = [n.replace("’", "'") for n in self.pk.lines("text/other/en/text_Moves_en.txt")]
        self.move_by_num = {n: (g7m[n]["id"] if n in g7m else slug(self.move_names[n])) for n in range(1, D.MOVES + 1)}
        self.move_num = {m: n for n, m in self.move_by_num.items()}
        self.usable = set(D.usable_moves(self.pk))

        g7a = {a["num"]: a for a in self.gen7_shared["abilities"]["abilities"]}
        self.gen7_abilities = g7a
        self.ability_names = [n.replace("’", "'") for n in self.pk.lines("text/other/en/text_Abilities_en.txt")]

        g7i = {i["num"]: i for i in self.gen7["items"]["items"]}
        dpi = {norm(i["name"]): i for i in self.dp["items"]["items"]}
        self.item_names = [n.replace("’", "'") for n in self.pk.lines("text/items/text_Items_en.txt")]
        src = self.pk.text("PKHeX.Core/Items/ItemStorage8BDSP.cs")
        unreleased = set(cs_list(src, "Unreleased"))
        self.item_pouch = OrderedDict()
        for pouch, pocket in POUCHES.items():
            for n in cs_list(src, pouch):
                if n not in unreleased:
                    self.item_pouch.setdefault(n, (pouch, pocket))
        self.item_by_num, self.gen7_items, self.dp_items = {}, g7i, dpi
        seen = set()
        self.tm_nums = {n: i + 1 for i, n in enumerate(cs_list(src, "Machine"))}
        for n in sorted(self.item_pouch):
            name = self.item_names[n]
            if n in C.ITEM_ID_BY_NUM:
                iid = C.ITEM_ID_BY_NUM[n]
            elif n in self.tm_nums:  # TMs 93-100 reuse the HMs' numbers (two have no English name in PKHeX's list)
                iid = f"tm{self.tm_nums[n]:02d}"
                self.item_names[n] = f"TM{self.tm_nums[n]:02d}"
            elif n in g7i and norm(g7i[n]["name"]) == norm(name):
                iid = g7i[n]["id"]
            elif norm(name) in dpi:
                iid = dpi[norm(name)]["id"]
            else:
                iid = slug(name)
            if iid in seen:
                raise SystemExit(f"item id {iid} twice")
            seen.add(iid)
            self.item_by_num[n] = iid

    def ability_id(self, n):
        return self.gen7_abilities[n]["id"] if n in self.gen7_abilities else slug(self.ability_names[n])

    def item_id_of(self, name):
        k = norm(name)
        for n, iid in self.item_by_num.items():
            if norm(self.item_names[n]) == k or norm(iid) == k:
                return iid
        return None

    # ------------------------------------------------------------ shared
    def build_shared(self):
        order = self.vg_order[D.VERSION_GROUP]
        vgs = [D.VERSION_GROUP, "sword-shield", "ultra-sun-ultra-moon"]
        moves, changed = [], []
        for n in sorted(self.usable):
            d = self.j("move", n)
            vals = {"power": d["power"], "accuracy": d["accuracy"], "pp": d["pp"], "type": d["type"]["name"], "effect_chance": d["effect_chance"]}
            for p in sorted(d.get("past_values", []), key=lambda p: -self.vg_order[p["version_group"]["name"]]):
                if self.vg_order[p["version_group"]["name"]] > order:  # the values in force before that version group
                    for k in ("power", "accuracy", "pp", "effect_chance"):
                        if p.get(k) is not None:
                            vals[k] = p[k]
                    if p.get("type"):
                        vals["type"] = p["type"]["name"]
            mid = self.move_by_num[n]
            rec = OrderedDict(id=mid, num=n, name=self.move_names[n], type=vals["type"], category=d["damage_class"]["name"],
                              power=vals["power"] if vals["power"] is not None else (0 if d["damage_class"]["name"] == "status" else 1),
                              accuracy=vals["accuracy"] or 0, pp=vals["pp"], priority=d["priority"])
            if n in self.gen7_moves:
                old = self.gen7_moves[n]
                rec.update(target=old["target"], effect=old["effect"], effect_chance=vals["effect_chance"] or 0, flags=old["flags"])
                if any(rec[k] != old[k] for k in ("type", "power", "accuracy", "pp", "category")):
                    changed.append(mid)
            else:
                rec.update(target={"selected-pokemon": "selected", "user": "user", "all-opponents": "adjacent_foes"}.get(d["target"]["name"], d["target"]["name"].replace("-", "_")),
                           effect=mid, effect_chance=vals["effect_chance"] or 0, flags=[])
            rec["description"] = flavor(d["flavor_text_entries"], vgs) or (self.gen7_moves[n]["description"] if n in self.gen7_moves else "")
            moves.append(rec)
        self.moves = moves
        self.move_by_id = {m["id"]: m for m in moves}
        self.report["moves usable in BDSP (PKHeX's dummied-move flags)"] = len(moves)
        self.report["moves changed since Ultra Sun and Ultra Moon (PokeAPI)"] = changed

        max_ab = max(int.from_bytes(p[o:o + 2], "little") for p in self.pk.personal()[1:D.NATIONAL + 1] for o in (0x18, 0x1A, 0x1C))
        self.abilities = []
        for n in range(1, max_ab + 1):
            d = self.j("ability", n)
            self.abilities.append(OrderedDict(id=self.ability_id(n), num=n, name=self.ability_names[n],
                                              description=flavor(d["flavor_text_entries"], vgs)
                                              or (self.gen7_abilities[n]["description"] if n in self.gen7_abilities else "")))
        self.natures = self.gen7_shared["natures"]["natures"]
        names = [n for n in self.pk.lines("text/other/en/text_Natures_en.txt") if n.strip()][:25]
        if [n["name"] for n in self.natures] != names:
            raise SystemExit("BDSP's nature names differ from Generation VII's")
        self.types = [OrderedDict(id=t, name=t.capitalize(), num=i) for i, t in enumerate(chart_types("gen6_plus"))]

        # TMs: PKHeX's machine table (100 TMs; the eight HMs became TMs 93-100), checked against PokeAPI's.
        src = self.pk.text("PKHeX.Core/PersonalInfo/Info/PersonalInfo8BDSP.cs")
        tm_moves = cs_list(src, "MachineMoves")
        if len(tm_moves) != 100:
            raise SystemExit(f"PKHeX lists {len(tm_moves)} TMs")
        self.type_tutor_moves = [self.move_by_num[m] for m in (338, 307, 308, 434)]  # Frenzy Plant, Blast Burn, Hydro Cannon, Draco Meteor
        if "TypeTutorMoves" not in src:
            raise SystemExit("PKHeX: no type tutor list")
        self.machines = [OrderedDict(item=f"tm{i + 1:02d}", kind="tm", number=i + 1, move=self.move_by_num[m]) for i, m in enumerate(tm_moves)]
        api_rows = {}
        for n in sorted(self.usable):
            for m in self.j("move", n).get("machines", []):
                if m["version_group"]["name"] == D.VERSION_GROUP:
                    api_rows[self.j("machine", tail_id(m["machine"]["url"]))["item"]["name"]] = self.move_by_num[n]
        diff = [r["item"] for r in self.machines if api_rows.get(r["item"]) != r["move"]]
        self.report["TMs: PokeAPI = PKHeX"] = f"{100 - len(diff)}/100" + (f" (differ: {diff})" if diff else "")
        if diff:
            raise SystemExit(f"TMs differ between PKHeX and PokeAPI: {diff}")
        for m in self.machines:
            if self.move_by_num[self.move_num[m["move"]]] not in self.move_by_id:
                raise SystemExit(f"TM move {m['move']} is not usable")
        self.build_items()

    def build_items(self):
        api_ids = D.api_item_ids(self.api, self.pk)
        vgs = [D.VERSION_GROUP, "sword-shield", "ultra-sun-ultra-moon", "diamond-pearl"]
        tm_nums = self.tm_nums
        items = []
        for n, iid in self.item_by_num.items():
            pouch, pocket = self.item_pouch[n]
            name = self.item_names[n]
            if n in tm_nums:
                iid = f"tm{tm_nums[n]:02d}"
                self.item_by_num[n] = iid
                name = f"TM{tm_nums[n]:02d}"
            d = self.j("item", api_ids[n]) if n in api_ids else None
            price = 0
            if d:
                price = next((p["purchase_price"] for p in d.get("prices", []) if p["version_group"]["name"] in vgs and p["purchase_price"]),
                             d.get("cost") or 0)
            desc = flavor(d["flavor_text_entries"], vgs, "text") if d else ""
            g7 = self.gen7_items.get(n)
            dp = self.dp_items.get(norm(name))
            if not desc:
                desc = (g7["description"] if g7 and g7["id"] == iid else "") or (dp["description"] if dp else "")
            rec = OrderedDict(id=iid, num=n, name=name, price=price, pocket=pocket, key_item=pocket in ("key_items", "tm_case"), description=desc)
            for src_rec in (dp, g7):
                if src_rec and src_rec.get("unlocks") and src_rec["id"] == iid:
                    rec["unlocks"] = src_rec["unlocks"]
                    break
            items.append(rec)
        by = {i["id"]: i for i in items}
        for m in self.machines:
            it = by[m["item"]]
            it["machine"] = OrderedDict(kind="tm", number=m["number"], move=m["move"])
            it["description"] = it["description"] or self.move_by_id[m["move"]]["description"]
        self.items, self.item_by_id = items, by
        self.item_norm = {norm(i["name"]): i["id"] for i in items}
        self.item_norm.update({norm(i["id"]): i["id"] for i in items})

    def write_shared(self, d):
        dump(d / "types.json", OrderedDict(**header("types"), era="gen6_plus", types=self.types, chart=chart("gen6_plus")))
        dump(d / "moves.json", OrderedDict(**header("moves"), moves=self.moves,
                                           notes=("The moves BDSP lets a Pokémon use (PKHeX's dummied-move flags leave out the rest), with "
                                                  "PokeAPI's values rewound to BDSP; names from PKHeX's text. Moves of Generation VII and before "
                                                  "keep their ids, targets, effects and flags; later moves carry PokeAPI's target and no flags.")))
        dump(d / "machines.json", OrderedDict(**header("machines"), machines=self.machines,
                                              notes="100 reusable TMs and no HMs: TMs 93-100 are the old HMs, used outside battle through the Pokétch's Hidden Moves (PKHeX's machine table, checked against PokeAPI)."))
        dump(d / "abilities.json", OrderedDict(**header("abilities"), abilities=self.abilities))
        dump(d / "natures.json", OrderedDict(**header("natures"), natures=self.natures, notes="Same 25 natures as Generations III to VII."))

    # ------------------------------------------------------------ species
    def build_species(self):
        table, evos = self.pk.personal(), self.pk.evolutions()
        out = []
        for n in range(1, D.NATIONAL + 1):
            p = table[n]
            if int.from_bytes(p[0x3C:0x3E], "little") != n:
                raise SystemExit(f"personal entry {n} is species {int.from_bytes(p[0x3C:0x3E], 'little')}")
            out.append(self.species_record(self.species_by_num[n], n, p, evos[n]))
        prev = {}
        for x in out:
            for e in x["evolutions"]:
                prev.setdefault(e["to"], x["id"])

        def root(s):
            while s in prev:
                s = prev[s]
            return s

        for x in out:
            x["evolves_from"] = prev.get(x["id"])
            x["family"] = root(x["id"])
        self.species = out
        self.species_by_id = {x["id"]: x for x in out}
        # Cross-check: Generation VII's built species (stats, types, abilities) where BDSP should agree.
        g7 = {x["id"]: x for x in self.gen7["species"]["species"]}
        diff = Counter()
        for x in out:
            o = g7[x["id"]]
            for k in ("types", "base_stats", "abilities", "egg_groups", "growth_rate", "catch_rate"):
                if x[k] != o[k]:
                    diff[k] += 1
        self.report["species differing from Ultra Sun's (by field)"] = dict(diff)

    def species_record(self, sid, dex, p, evos):
        types = list(OrderedDict.fromkeys(GAME_TYPES[t] for t in (p[6], p[7])))
        u16 = lambda o: int.from_bytes(p[o:o + 2], "little")  # noqa: E731
        abil = [self.ability_id(a) for a in OrderedDict.fromkeys((u16(0x18), u16(0x1A))) if a]
        ha = self.ability_id(u16(0x1C)) if u16(0x1C) else None
        g = p[0x12]
        female = None if g == 255 else 0.0 if g == 0 else 100.0 if g == 254 else {31: 12.5, 63: 25.0, 127: 50.0, 191: 75.0, 225: 87.5}.get(
            g, round(g * 100 / 256 * 2) / 2)
        held = OrderedDict()
        for k, off in (("common", 0x0C), ("rare", 0x0E), ("very_rare", 0x10)):
            v = u16(off)
            if v:
                if v not in self.item_by_num:
                    self.warn(f"{sid}: held item {v} ({self.item_names[v]}) is not in BDSP's bag")
                    continue
                held[k] = self.item_by_num[v]
        ev = u16(0x0A)
        evy = OrderedDict()
        for i, k in enumerate(STATS):
            v = (ev >> (2 * i)) & 3
            if v:
                evy[k] = v
        rec = OrderedDict(id=sid, dex=dex, name=self.species_name[sid], types=types,
                          base_stats=OrderedDict((k, p[{"hp": 0, "atk": 1, "def": 2, "spa": 4, "spd": 5, "spe": 3}[k]])
                                                 for k in ("hp", "atk", "def", "spa", "spd", "spe")),
                          abilities=abil)
        if ha and ha not in abil:
            rec["hidden_ability"] = ha
        eggs = list(OrderedDict.fromkeys(EGG_GROUPS[e] for e in (p[0x16], p[0x17])))
        rec.update(growth_rate=GROWTH[p[0x15]], catch_rate=p[8], base_exp=u16(0x22),
                   ev_yield=OrderedDict((k, evy[k]) for k in ("hp", "atk", "def", "spa", "spd", "spe") if k in evy),
                   female_percent=female, gender_ratio_byte=g, egg_groups=eggs, egg_cycles=p[0x13], base_friendship=p[0x14],
                   safari_flee_rate=0, held_items=held, evolutions=[e for e in (self.evolution(e) for e in evos) if e])
        return rec

    def evolution(self, e):
        kind, arg, sp, form, level = e
        if not sp or sp > D.NATIONAL:
            return None
        to = self.species_by_num[sp]
        rec = OrderedDict(to=to)
        item = lambda: self.item_by_num[arg]  # noqa: E731
        lv = {"method": "level", "level": level} if level else {"method": "level"}
        if kind == 1:
            rec["method"] = "friendship"
        elif kind == 2:
            rec.update(method="friendship", condition="day")
        elif kind == 3:
            rec.update(method="friendship", condition="night")
        elif kind == 4:
            rec.update(lv)
        elif kind == 5:
            rec["method"] = "trade"
        elif kind == 6:
            rec.update(method="trade_item", item=item())
        elif kind == 8:
            rec.update(method="item", item=item())
        elif kind in (9, 10, 11, 12, 13, 15, 23, 24, 25, 26, 27):
            rec.update(lv)
            rec["condition"] = {9: "atk_gt_def", 10: "atk_eq_def", 11: "atk_lt_def", 12: "personality_silcoon", 13: "personality_cascoon",
                                15: "shedinja_spare_slot_and_ball", 23: "male", 24: "female", 25: "magnetic_field", 26: "moss_rock",
                                27: "ice_rock"}[kind]
        elif kind == 14:
            rec.update(lv)
        elif kind == 16:
            rec.update(method="beauty", beauty=arg or 170)
        elif kind in (17, 18):
            rec.update(method="item", item=item(), condition="male" if kind == 17 else "female")
        elif kind in (19, 20):
            rec.update(method="level", item=item(), condition="day" if kind == 19 else "night")
        elif kind == 21:
            rec.update(method="level", condition="knows_" + self.move_by_num[arg])
        elif kind == 22:
            rec.update(method="level", condition="party_" + self.species_by_num[arg])
        elif kind == 29:
            rec.update(method="friendship", condition="knows_type_" + GAME_TYPES[arg])
        else:
            raise SystemExit(f"unmapped evolution type {kind} -> {to}")
        return rec

    # ------------------------------------------------------------ learnsets
    def build_learnsets(self):
        table, lvl, egg = self.pk.personal(), self.pk.learnsets(), self.pk.egg_moves()
        machine_of = {m["move"]: m["item"] for m in self.machines}
        egg_of = {self.species_by_num[n]: [self.move_by_num[m] for m in egg[n]] if n < len(egg) else [] for n in range(1, D.NATIONAL + 1)}
        out = OrderedDict()
        for x in self.species:
            n, p = x["dex"], table[x["dex"]]
            tms = [f"tm{k + 1:02d}" for k in range(100) if p[0x28 + (k >> 3)] & (1 << (k & 7))]
            tutor = [m for k, m in enumerate(self.type_tutor_moves) if p[0x38] & (1 << k)]
            rec = OrderedDict(level_up=[[lv, self.move_by_num[m]] for lv, m in lvl[n]], machines=tms, tutor=tutor)
            stage, eggs = x["id"], egg_of[x["id"]]
            if not eggs:
                chain, s = [], x["evolves_from"]
                while s:
                    chain.insert(0, s)
                    s = self.species_by_id[s]["evolves_from"]
                for cand in chain:
                    if egg_of[cand]:
                        eggs, stage = egg_of[cand], cand
                        break
            rec["egg"] = eggs
            if stage != x["id"] and eggs:
                rec["egg_moves_from"] = stage
            for _lv, m in rec["level_up"]:
                if m not in self.move_by_id:
                    raise SystemExit(f"{x['id']} learns {m}, which BDSP does not use")
            out[x["id"]] = rec
        self.learnsets = out
        # The second source: PokeAPI's learnsets for the version group.
        api_move = {name: n for name, n in self.api.index("move").items()}
        same = Counter()
        diffs = []
        for sid, rec in out.items():
            p = self.j("pokemon", self.species_num[sid])
            rows = defaultdict(set)
            for m in p["moves"]:
                for v in m["version_group_details"]:
                    if v["version_group"]["name"] == D.VERSION_GROUP:
                        rows[v["move_learn_method"]["name"]].add((v["level_learned_at"], self.move_by_num[api_move[m["move"]["name"]]]))
            if not any(rows.values()):
                diffs.append(f"{sid}: none in PokeAPI")
                continue
            same["species"] += 1
            if sorted(rows["level-up"]) == sorted({(lv, mv) for lv, mv in rec["level_up"]}):
                same["level_up"] += 1
            else:
                diffs.append(f"{sid} level-up")
            if {machine_of.get(mv) for _, mv in rows["machine"]} - {None} == set(rec["machines"]):
                same["tm"] += 1
            else:
                diffs.append(f"{sid} TMs")
            if {mv for _, mv in rows["egg"]} == set(rec["egg"] if "egg_moves_from" not in rec else []):
                same["egg"] += 1
            else:
                diffs.append(f"{sid} egg")
            if {mv for _, mv in rows["tutor"]} == set(rec["tutor"]):
                same["tutor"] += 1
            else:
                diffs.append(f"{sid} tutor")
        self.report["learnsets: PokeAPI = PKHeX (species compared; level-up, TM, egg, tutor equal)"] = dict(same)
        self.report["learnset differences, PokeAPI vs PKHeX"] = diffs
        self.learnset_diffs = diffs

    def default_moves(self, sid, level):
        known = []
        for lv, mv in self.learnsets[sid]["level_up"]:
            if lv <= level:
                if mv in known:
                    known.remove(mv)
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
                                   source={"pkhex": "PersonalInfo8BDSP.TypeTutorMoves", "bulbapedia": "Move Tutor"}))
        left = set(by_move) - set(C.TUTORS)
        if left:
            raise SystemExit(f"tutor moves with no tutor: {sorted(left)}")
        self.tutors = out

    # ------------------------------------------------------------ places
    def build_places(self):
        dp = {l["id"]: l for l in self.dp["locations"]["locations"]}
        self.locations = []
        for pid, req, extra in C.PLACES:
            if extra.get("new"):
                info = C.NEW_PLACES[pid]
                areas = info.get("areas") or [(a, n) for _, a, n in [(h[0], h[1], h[2]) for h in C.HIDEAWAYS]]
                l = OrderedDict(id=pid, name=info["name"], region="sinnoh", kind=info["kind"], requires=list(req),
                                postgame=bool(extra.get("postgame")), encounter_areas=[],
                                areas=[OrderedDict(id=a, name=n, map=None, has_wild_encounters=False) for a, n in areas])
                for a in l["areas"]:
                    if a["id"] in C.HIDEAWAY_REQUIRES:
                        a["requires"] = list(C.HIDEAWAY_REQUIRES[a["id"]])
            else:
                if pid not in dp:
                    raise SystemExit(f"place {pid} is not a Diamond and Pearl place")
                l = copy.deepcopy(dp[pid])
                l["requires"] = list(req)
                l.pop("order", None)
                for a in l["areas"]:
                    a["has_wild_encounters"] = False
            self.locations.append(l)
        self.loc_by_id = {l["id"]: l for l in self.locations}
        self.area_place = {a["id"]: l["id"] for l in self.locations for a in l["areas"]}
        self.area_by_id = {a["id"]: a for l in self.locations for a in l["areas"]}

    def requires_for(self, area, extra=()):
        place = self.area_place[area]
        out = []
        for r in list(self.loc_by_id[place]["requires"]) + list(self.area_by_id[area].get("requires", [])) + list(extra):
            if r not in out:
                out.append(r)
        return out

    # ------------------------------------------------------------ wild tables
    @staticmethod
    def agg(slots, rates):
        """[(species num, min, max)] by slot -> {num: [rate, min, max]} (slot order kept for ties)."""
        out = OrderedDict()
        for (sp, lo, hi), r in zip(slots, rates):
            if not sp:
                continue
            a = out.setdefault(sp, [0, lo, hi])
            a[0] += r
            a[1], a[2] = min(a[1], lo), max(a[2], hi)
        return out

    @staticmethod
    def slots(mons):
        return [(m["monsNo"], m["minlv"], m["maxlv"]) for m in mons]

    def method(self, key, conditions, rate, agg, area, extra=(), note=None):
        rec = N.method_record(key, conditions, rate, OrderedDict((self.species_by_num[sp], a) for sp, a in agg.items()), note)
        rec["requires"] = self.requires_for(area, list(C.METHOD_REQUIRES.get(key, [])) + list(extra))
        return rec

    def zone_table(self, version, zones):
        tabs = {t["zoneID"]: t for t in self.fet[version]["table"] if t["zoneID"] >= 0}
        neg = [t for t in self.fet[version]["table"] if t["zoneID"] < 0]
        picked = []
        for z in zones:
            if z == -1:
                picked += neg
            elif z in tabs:
                picked.append(tabs[z])
            else:
                raise SystemExit(f"{version}: no table for zone {z}")
        strip = lambda t: {k: v for k, v in t.items() if k not in ("zoneID", "AnnoonTable", "FormProb", "Nazo")}  # noqa: E731
        first = strip(picked[0])
        for t in picked[1:]:
            if strip(t) != first:
                raise SystemExit(f"{version}: zones {zones} of one area have different tables")
        return picked[0]

    def land_tables(self, t, area):
        base = self.slots(t["ground_mons"])
        if not any(s[0] for s in base):
            return []
        rate = t["encRate_gr"]

        def timed(slots):
            out = {}
            for tm in TIMES:
                s = list(slots)
                if tm != "morning":
                    s[2:4] = self.slots(t["day" if tm == "day" else "night"])
                out[tm] = self.agg(s, LAND_RATES)
            return out

        methods = []
        b = timed(base)
        same = all(b[x] == b["morning"] for x in TIMES)
        for tm in (["morning"] if same else TIMES):
            methods.append(self.method("land", [] if same else [f"time:{tm}"], rate, b[tm], area))
        for kind, field, idx, extra in (("swarm", "tairyo", (0, 1), ["flag:national_dex"]), ("radar", "swayGrass", (4, 5, 10, 11), ["item:poke_radar"])):
            rep = self.slots(t[field])
            if not any(s[0] for s in rep):
                continue
            s = list(base)
            for i, r in zip(idx, rep):
                s[i] = r
            v = timed(s)
            if all(set(v[x]) <= set(b[x]) for x in TIMES):  # a reshuffle of the base species adds nothing to look for
                continue
            vsame = all(v[x] == v["morning"] for x in TIMES)
            for tm in (["morning"] if vsame else TIMES):
                methods.append(self.method("land", ([] if vsame else [f"time:{tm}"]) + [kind], rate, v[tm], area, extra))
        return methods

    def water_tables(self, t, area):
        out = []
        for key, field, rate_key, rates in (("surf", "water_mons", "encRate_wat", SURF_RATES), ("old_rod", "boro_mons", "encRate_turi_boro", OLD_RATES),
                                            ("good_rod", "ii_mons", "encRate_turi_ii", ROD_RATES), ("super_rod", "sugoi_mons", "encRate_sugoi", ROD_RATES)):
            s = self.slots(t[field])
            if any(x[0] for x in s):
                out.append(self.method(key, [], t[rate_key], self.agg(s, rates), area))
        return out

    def build_encounters(self):
        self.enc, self.daily_species = {}, set()
        for game, info in GAMES.items():
            v = info["flag"]
            enc = OrderedDict()
            claimed = set()
            for area, zones in C.AREA_ZONES.items():
                if area not in self.area_place:
                    raise SystemExit(f"AREA_ZONES names {area}, which is no area here")
                t = self.zone_table(v, zones)
                claimed |= set(zones)
                methods = self.land_tables(t, area) + self.water_tables(t, area)
                methods += self.daily_tables(v, t, area)
                if methods:
                    enc[area] = OrderedDict(area=area, location=self.area_place[area], variant="default", requires=[], methods=methods)
            left = sorted({t["zoneID"] for t in self.fet[v]["table"]
                           if any(m["monsNo"] for f in ("ground_mons", "water_mons", "boro_mons", "ii_mons", "sugoi_mons") for m in t[f])}
                          - claimed - set(C.UNUSED_ZONES))
            if left:
                raise SystemExit(f"{v}: zones with Pokémon no area claims: {left}")
            self.daily_species |= {s["species"] for r in enc.values() for m in r["methods"] if any(c.startswith("daily:") for c in m.get("conditions", []))
                                   for s in m["species"]}
            self.add_honey(v, enc)
            self.add_feebas(v, enc)
            self.add_hideaways(info["version"], enc)
            self.enc[game] = enc
        for l in self.locations:
            got = {a for g in self.enc.values() for a, r in g.items() if r["location"] == l["id"]}
            for a in l["areas"]:
                a["has_wild_encounters"] = a["id"] in got
            l["encounter_areas"] = [a["id"] for a in l["areas"] if a["has_wild_encounters"]]
        order = {l["id"]: i for i, l in enumerate(self.locations)}
        for game in self.enc:
            self.enc[game] = OrderedDict(sorted(self.enc[game].items(), key=lambda kv: (order[kv[1]["location"]], kv[0])))

    def daily_tables(self, v, t, area):
        """The Great Marsh's daily Pokémon (``safari``: 32 before the National Pokédex, 32 after) and the Trophy Garden's
        (``urayama``): one species a day takes two 5% slots, at their levels. Equal shares: approximate."""
        f = self.fet[v]
        lv = [t["ground_mons"][i] for i in DAILY_SLOTS]
        lo, hi = min(m["minlv"] for m in lv), max(m["maxlv"] for m in lv)

        def pool(nums, cond, extra):
            share = OrderedDict((n, [1, lo, hi]) for n in dict.fromkeys(nums))
            return self.method("land", cond, t["encRate_gr"], N.apportion(share), area, extra, N.DAILY_NOTE)

        if area.startswith("great_marsh_"):
            nums = [x["MonsNo"] for x in f["safari"]]
            if len(nums) != 64:
                raise SystemExit(f"{v}: the Great Marsh pool has {len(nums)} entries, not 64")
            return [pool(nums[:32], ["daily:great_marsh"], []),
                    pool(nums[32:], ["daily:great_marsh", "story:national_dex"], ["flag:national_dex"])]
        if area == "trophy_garden":
            return [pool([x["monsNo"] for x in f["urayama"]], ["daily:trophy_garden"], ["flag:national_dex"])]
        return []

    def add_honey(self, v, enc):
        """Honey trees: the games' ``mistu`` groups weighted by ``honeytree``'s odds for a normal and a Munchlax tree; the
        share where nothing comes is left out and the rest apportioned to 100, as for Diamond and Pearl. Levels are
        Bulbapedia's (Honey Tree), whose rates are checked against these."""
        f = self.fet[v]
        cols = ("Normal", "Rare", "SuperRare")
        odds = {"normal": [f["honeytree"][i]["Normal"] for i in range(4)], "munchlax": [f["honeytree"][i]["Rare"] for i in range(4)]}
        rows = self.wiki_rows("Honey Tree")
        lv = [(r["min"], r["max"]) for r in rows if r["species"] != "None" and r["min"]]
        lo, hi = min(x[0] for x in lv), max(x[1] for x in lv)
        self.honey = {}
        for kind, o in odds.items():
            share = OrderedDict()
            for g in f["mistu"]:
                for c, w in zip(cols, o[:3]):
                    if w:
                        share.setdefault(g[c], 0)
                        share[g[c]] += g["Rate"] * w
            # Bulbapedia lists each version's odds with the empty share (``None``): compare before it is dropped.
            flag = {"bd": "bd", "sp": "sp"}[v]
            mark = "Munchlax" if kind == "munchlax" else "normal"
            wiki = self.honey_wiki(rows, flag, kind)
            mine = {self.species_by_num[sp]: w / 100 for sp, w in share.items()}
            if {k: round(x, 2) for k, x in mine.items()} != {k: round(x, 2) for k, x in wiki.items()}:
                raise SystemExit(f"{v} {mark} honey tree: games {mine}, Bulbapedia {wiki}")
            self.honey[kind] = N.apportion(OrderedDict((sp, [w, lo, hi]) for sp, w in share.items()))
        self.report[f"{v}: honey trees = Bulbapedia (species and rates)"] = "yes"
        for z, area in C.HONEY_ZONES.items():
            if area not in self.area_place:
                raise SystemExit(f"honey tree area {area} is no area here")
            rec = enc.setdefault(area, OrderedDict(area=area, location=self.area_place[area], variant="default", requires=[], methods=[]))
            for kind, cond in (("normal", []), ("munchlax", ["munchlax_tree"])):
                rec["methods"].append(self.method("honey_tree", cond, None, self.honey[kind], area))

    def honey_wiki(self, rows, flag, kind):
        """The Honey Tree page lists a normal tree's odds, then a Munchlax tree's, each closed by ``None``."""
        groups, cur = [], []
        for r in rows:
            if r["raw_method"] != "Honey":
                continue
            cur.append(r)
            if r["species"] == "None":
                groups.append(cur)
                cur = []
        if len(groups) != 2:
            raise SystemExit(f"Honey Tree: {len(groups)} groups of BDSP rows, not 2")
        g = groups[0 if kind == "normal" else 1]
        return {self.bp_species(r["species"]): r["rates"]["day"] for r in g if r["species"] != "None" and r["versions"][flag]}

    def add_feebas(self, v, enc):
        """Feebas: the tiles of Mt. Coronet B1F, a variant of that area as in Diamond and Pearl. Levels are PKHeX's slots."""
        area = C.FEEBAS_AREA
        zone = C.AREA_ZONES[area][0]
        lv = [(lo, hi) for loc, typ, slots in self.pk.wild(v) if loc == zone for sp, _f, lo, hi in slots if sp == 349]
        if not lv:
            raise SystemExit(f"{v}: PKHeX has no Feebas at zone {zone}")
        lo, hi = min(x[0] for x in lv), max(x[1] for x in lv)
        methods = []
        for rod in ("old_rod", "good_rod", "super_rod"):
            methods.append(OrderedDict(method=rod, requires=self.requires_for(area, C.METHOD_REQUIRES[rod]), encounter_rate=None,
                                       species=[OrderedDict(species="feebas", rate=100, min_level=lo, max_level=hi)]))
        enc[area + "#feebas"] = OrderedDict(
            area=area, location=self.area_place[area], variant="feebas_tiles", requires=[],
            special_tiles={"species": "feebas", "tiles": 4, "chance_percent": 50},
            notes="4 random water tiles of Mt. Coronet B1F (fixed per save) are Feebas tiles. Fishing on one with any rod gives Feebas, "
                  "half the time; otherwise the default table applies (Bulbapedia, Feebas).",
            methods=methods)

    def add_hideaways(self, version, enc):
        """The Grand Underground's Hideaways (``UgEncount_*``): per Hideaway, one table per story stage with the Pokémon that
        stage adds (equal shares, approximate), and the rare Pokémon (``UgSpecialPokemon``, their own odds)."""
        marks, tables, special = self.ug
        by_room = {m["id"]: m for m in marks}
        for room, area, _page in C.HIDEAWAYS:
            rows = tables[by_room[room]["FileName"]]
            stages = defaultdict(list)
            for r in rows:
                if r["version"] == 1 or r["version"] == version + 1:
                    stages[r["zukanflag"]].append(r["monsno"])
            methods = []
            for stage in sorted(stages):
                cond, req = C.HIDEAWAY_STAGES[stage]
                lo = C.HIDEAWAY_LEVELS[C.HIDEAWAY_STAGE_BADGES[stage]][0]
                share = OrderedDict((n, [1, lo, C.HIDEAWAY_LEVELS[9][1]]) for n in dict.fromkeys(stages[stage]))
                methods.append(self.method("hideaway", [cond] if cond else [], None, N.apportion(share), area, req, C.HIDEAWAY_NOTE))
            rare = [(s["monsno"], s["Dspecialrate" if version == 1 else "Pspecialrate"]) for s in special if s["id"] == room]
            rare = [(n, w) for n, w in rare if w]
            if rare:
                share = OrderedDict((n, [w, C.HIDEAWAY_LEVELS[1][0], C.HIDEAWAY_LEVELS[9][1]]) for n, w in rare)
                rec = self.method("hideaway", ["rare"], None, N.apportion(share), area, (), C.HIDEAWAY_RARE_NOTE)
                rec.pop("approximate")  # the games' own relative odds
                methods.append(rec)
            enc[area] = OrderedDict(area=area, location=C.GRAND_UNDERGROUND, variant="default", requires=[], methods=methods)

    # ------------------------------------------------------------ Bulbapedia tables
    def wiki_rows(self, page, gen8_only=True):
        """``{{Catch/entrybdsp}}`` rows: ``ndex|name|BD|SP|method|levels|morning|day|night`` (``all=`` for one rate)."""
        t = self.bp.text(page)
        secs = sections(t)
        marks = templates(t, r"catch/(?:header|div|footer)")
        rows = []
        for _, args, pos in templates(t, r"catch/entrybdsp"):
            path = heading_path(t, pos, secs)
            if gen8_only and any("Generation IV" in p for p in path):
                continue
            pa = [a for a in args if not re.match(r"^\s*[A-Za-z0-9_]+\s*=", a)]
            kw = named(args)
            if len(pa) < 5:
                continue
            mark = [m for m in marks if m[2] < pos][-1:] or [("header", [], 0)]
            div = plain(mark[0][1][1]) if mark[0][0].lower().endswith("div") and len(mark[0][1]) > 1 else ""
            levels = [int(x) for x in re.findall(r"\d+", plain(pa[5])) if x] if len(pa) > 5 else []
            raw_rates = [kw["all"]] * 3 if "all" in kw else pa[6:9]
            pct = [DW._pct(r) for r in raw_rates] + [None] * 3
            yes = lambda s: s.strip().lower() == "yes"  # noqa: E731
            rows.append(OrderedDict(species=plain(pa[1]), versions={"bd": yes(pa[2]), "sp": yes(pa[3])}, raw_method=plain(pa[4]), div=div,
                                    path=path, min=min(levels) if levels else None, max=max(levels) if levels else None,
                                    rates=dict(zip(TIMES, pct[:3]))))
        return rows

    def bp_species(self, name):
        k = norm(name)
        if not hasattr(self, "_sp_norm"):
            self._sp_norm = {norm(x["name"]): x["id"] for x in self.species}
            self._sp_norm.update({norm(x["id"]): x["id"] for x in self.species})
        if k not in self._sp_norm:
            raise SystemExit(f"no species named {name!r}")
        return self._sp_norm[k]

    WIKI_METHOD = {"Grass": "land", "Cave": "land", "Surf": "surf", "Fish Old": "old_rod", "Fish Good": "good_rod", "Fish Super": "super_rod",
                   "Swarm": "land", "Poké Radar": "land", "Backlot": "land"}

    def crosscheck_wild(self):
        """Each place's species per game and method (swarm and Poké Radar sets apart) against Bulbapedia's BDSP tables."""
        explained = C.WILD_EXPLAINED
        mine = defaultdict(set)
        for game, enc in self.enc.items():
            for rec in enc.values():
                if rec["variant"] != "default":
                    continue
                base = {(m["method"], s["species"]) for m in rec["methods"] if not set(m.get("conditions", [])) & {"swarm", "radar"} for s in m["species"]}
                for m in rec["methods"]:
                    if m["method"] in ("honey_tree", "hideaway"):
                        continue
                    conds = m.get("conditions", [])  # the daily pools are plain rows on the wiki
                    kind = "swarm" if "swarm" in conds else "radar" if "radar" in conds else "plain"
                    for s in m["species"]:
                        if kind == "plain" or (m["method"], s["species"]) not in base:
                            mine[(rec["location"], game, m["method"], kind)].add(s["species"])
        wiki = defaultdict(set)
        for place, pages in C.PLACE_PAGES.items():
            if place == C.GRAND_UNDERGROUND:
                continue
            for page in pages:
                for r in self.wiki_rows(page):
                    key = self.WIKI_METHOD.get(r["raw_method"]) or ("land" if re.fullmatch(r"B?\d+F|Building", r["raw_method"]) else None)
                    if not key or r["species"] == "None":
                        continue
                    kind = "swarm" if r["raw_method"] == "Swarm" else "radar" if r["raw_method"] == "Poké Radar" else "plain"
                    for game, info in GAMES.items():
                        if r["versions"][info["flag"]]:
                            wiki[(place, game, key, kind)].add(self.bp_species(r["species"]))
        bad, why = [], []
        keys = sorted(set(mine) | set(wiki))
        for key in keys:
            a, w = mine.get(key, set()), wiki.get(key, set())
            if a == w:
                continue
            reason = explained.get((key[0], key[2])) or explained.get((key[0], "*"))
            (why if reason else bad).append((key, sorted(a - w), sorted(w - a), reason))
        self.report["wild cross-check vs Bulbapedia: sets compared, explained, unexplained"] = (len(keys), len(why), len(bad))
        self.report["wild differences explained"] = [f"{k}: {r}" for k, _, _, r in why]
        return bad

    def crosscheck_pkhex(self):
        """Species and levels of each zone's tables against PKHeX's slot lists (1 grass, 2 surf, 3-5 the rods)."""
        typ = {1: "land", 2: "surf", 3: "old_rod", 4: "good_rod", 5: "super_rod"}
        bad, n = [], 0
        for game, info in GAMES.items():
            v = info["flag"]
            pk = defaultdict(set)
            for loc, t, slots in self.pk.wild(v):
                if t in typ:
                    pk[(loc, typ[t])] |= {self.species_by_num[sp] for sp, _f, _lo, _hi in slots if sp}
            for area, zones in C.AREA_ZONES.items():
                rec = self.enc[game].get(area)
                if area + "#feebas" in self.enc[game]:
                    rec = OrderedDict(rec, methods=rec["methods"] + self.enc[game][area + "#feebas"]["methods"])
                for z in zones:
                    if z < 0:
                        continue
                    for m in set(typ.values()):
                        mine = {s["species"] for x in (rec["methods"] if rec else []) if x["method"] == m
                                and not any(c.startswith("daily:") for c in x.get("conditions", [])) for s in x["species"]}
                        theirs = pk.get((z, m), set())
                        if m == "land":  # the daily pools are their own tables here
                            theirs = theirs - (self.daily_species - mine)
                        mine -= {sp for (a, mm, sp) in C.PKHEX_EXPLAINED if a == area and mm == m}
                        if not mine and not theirs:
                            continue
                        n += 1
                        if mine != theirs:
                            bad.append(f"{v} zone {z} ({area}) {m}: here only {sorted(mine - theirs)}, PKHeX only {sorted(theirs - mine)}")
        self.report["wild cross-check vs PKHeX slots: zone tables compared, differing"] = (n, len(bad))
        return bad

    def crosscheck_dp(self):
        """How many tables equal Diamond and Pearl's (same method, conditions, species, rates and levels)."""
        dp = {}
        for r in self.dp["encounters"]["encounters"]:
            for m in r["methods"]:
                if any(c.startswith("dual_slot") for c in m.get("conditions", [])):
                    continue
                dp[(r["area"], r["variant"], m["method"], tuple(m.get("conditions", [])))] = [(s["species"], s["rate"], s["min_level"], s["max_level"]) for s in m["species"]]
        same, diff = 0, []
        for r in self.enc["brilliant_diamond"].values():
            for m in r["methods"]:
                if m["method"] == "hideaway":
                    continue
                key = (r["area"], r["variant"], m["method"], tuple(m.get("conditions", [])))
                mine = [(s["species"], s["rate"], s["min_level"], s["max_level"]) for s in m["species"]]
                if sorted(dp.get(key) or []) == sorted(mine):
                    same += 1
                else:
                    diff.append(f"{key[0]} {key[2]} {list(key[3])}")
        self.report["Brilliant Diamond tables equal to Diamond's"] = f"{same} of {same + len(diff)}"
        self.report["tables differing from Diamond's"] = diff

    def crosscheck_hideaways(self):
        """Each Hideaway's species per game against its Bulbapedia page."""
        bad, n = [], 0
        for room, area, page in C.HIDEAWAYS:
            rows = self.wiki_rows(page, gen8_only=False)
            for game, info in GAMES.items():
                mine = {s["species"] for m in self.enc[game][area]["methods"] for s in m["species"]}
                wiki = {self.bp_species(r["species"]) for r in rows if r["versions"][info["flag"]] and r["species"] != "None"}
                n += 1
                known = {sp for (a, sp) in C.HIDEAWAY_EXPLAINED if a == area}
                if mine - known != wiki - known:
                    bad.append(f"{game} {area}: here only {sorted(mine - wiki)}, Bulbapedia only {sorted(wiki - mine)}")
        self.report["Hideaways vs Bulbapedia: compared, differing"] = (n, len(bad))
        return bad

    # ------------------------------------------------------------ specials
    def pkhex_statics(self):
        src = self.pk.text("PKHeX.Core/Legality/Encounters/Data/Gen8/Encounters8b.cs")
        out = []
        for m in re.finditer(r"new\((BDSP|BD  |  SP)\)\s*\{([^}]*)\}", src):
            f = dict(re.findall(r"(\w+)\s*=\s*([\w.]+)", m.group(2)))
            out.append({"ver": m.group(1).strip(), "species": int(f["Species"]), "level": int(f["Level"]),
                        "location": int(f["Location"]) if f.get("Location", "").isdigit() else None, "roaming": f.get("IsRoaming") == "true",
                        "fateful": f.get("FatefulEncounter") == "true"})
        trades = []
        for m in re.finditer(r"new\(TradeNames, (\d+), BDSP\)\s*\{([^}]*)\}", src):
            f = dict(re.findall(r"(\w+)\s*=\s*([\w.]+)", m.group(2)))
            ivs = [int(x) for x in re.search(r"IVs = new\(([\d,\s]+)\)", m.group(2)).group(1).split(",")]
            trades.append({"index": int(m.group(1)), "species": int(f["Species"]), "level": int(f["Level"]), "nature": f["Nature"].split(".")[-1].lower(),
                           "ivs": OrderedDict(zip(("hp", "atk", "def", "spe", "spa", "spd"), ivs))})
        return out, trades

    def build_specials(self, game):
        dp = {r["id"]: r for r in self.dp["special_encounters"]["special_encounters"]}
        for r in load(OUT / "games" / "pearl" / "special_encounters.json")["special_encounters"]:
            dp.setdefault(r["id"], r)
        statics, trades = self.pkhex_statics()
        ver = {"brilliant_diamond": "BD", "shining_pearl": "SP"}[game]
        pk = defaultdict(list)
        for s in statics:
            if s["ver"] in ("BDSP", ver):
                pk[self.species_by_num[s["species"]]].append(s)
        names = self.pk.lines("legality/gen8/text_tradebdsp_en.txt")
        trade_of = {self.species_by_num[t["species"]]: t for t in trades}
        out, used = [], set()
        for base, over in C.SPECIALS:
            if over.get("only") and over["only"] != game:
                continue
            r = copy.deepcopy(dp[base]) if base else OrderedDict()
            for k, v in over.items():
                if k != "only":
                    r[k] = v
            if not r.get("event_only"):
                r.pop("event_only", None)
            sp = r.get("species") or (r.get("species_options") or [None])[0]
            if r["type"] == "trade":
                t = trade_of[r["species"]]
                r["level"] = t["level"]
                r["nickname"] = names[t["index"]]
                r["nature"], r["ivs"] = t["nature"], t["ivs"]
                r["notes"] = f"{r['notes'].split(' trades ')[0]} trades {names[t['index']]} for your {self.species_name[r['requested_species']]}; it arrives at Lv{t['level']}."
                used.add(r["species"])
            else:
                lv = [s["level"] for s in pk.get(sp, [])]
                if r["type"] != "fossil" and r["type"] != "starter" and r.get("level") not in lv:
                    raise SystemExit(f"special {r['id']}: level {r.get('level')}, PKHeX {lv}")
                if r["type"] == "fossil" and 1 not in lv:
                    raise SystemExit(f"fossil {r['id']}: PKHeX has no Lv1 {sp}")
                for x in r.get("species_options") or [sp]:
                    used.add(x)
            if r["type"] == "roamer":
                self.roamer_areas(r)
            self.check_place(r)
            out.append(r)
        for sp, area, only, slate in C.RAMANAS:
            if only and only != game:
                continue
            lv = [s["level"] for s in pk[sp] if s["location"] in (506, 507)]
            if not lv:
                raise SystemExit(f"Ramanas Park {sp}: PKHeX has no static")
            out.append(OrderedDict(id=f"static_{sp}", type="static", name=self.species_name[sp], location=C.RAMANAS_PARK, area=area, species=sp,
                                   level=lv[0], legendary=True, requires=["flag:national_dex"],
                                   notes=f"{C.RAMANAS_NOTE}Here: the {slate}.", source=_pk_src()))
            used.add(sp)
        left = sorted({self.species_by_num[s["species"]] for s in statics if s["ver"] in ("BDSP", ver) and s["species"] not in C.SPECIALS_SKIPPED} - used)
        if left:
            raise SystemExit(f"{game}: PKHeX statics with no record: {left}")
        return out

    def roamer_areas(self, r):
        """Roaming routes: the games' ``mvpoke`` zones, as areas."""
        zone_area = {z: a for a, zs in C.AREA_ZONES.items() for z in zs}
        zone_area.update({z: a for z, a in C.HONEY_ZONES.items()})
        areas = [zone_area[m["zoneID"]] for m in self.fet["bd"]["mvpoke"] if m["zoneID"] in zone_area]
        missing = [m["zoneID"] for m in self.fet["bd"]["mvpoke"] if m["zoneID"] not in zone_area]
        if missing:
            raise SystemExit(f"roaming zones with no area: {missing}")
        areas = list(dict.fromkeys(areas))
        r["roam_areas"] = areas
        r["roam_locations"] = list(dict.fromkeys(self.area_place[a] for a in areas))

    def check_place(self, r):
        if r.get("location") and r["location"] not in self.loc_by_id:
            raise SystemExit(f"special {r['id']}: unknown place {r['location']}")
        if r.get("area") and r["area"] not in self.area_by_id:
            raise SystemExit(f"special {r['id']}: unknown area {r['area']}")


def _pk_src():
    return {"pkhex": "Encounters8b.cs", "bulbapedia": "Ramanas Park"}


class Bosses:
    """Boss battles: nuzlocke.app's ``leagues/bdsp.txt`` (order, ids, starter variants) matched to Bulbapedia's BDSP parties."""

    def __init__(self, b):
        self.b = b
        self._parties = {}

    def parties(self, title):
        from tgxdata.wikitext import parties
        if title not in self._parties:
            self._parties[title] = [p for p in parties(self.b.bp.text(title)) if norm(plain(p["head"].get("game", ""))) == "bdsp"]
        return self._parties[title]

    @staticmethod
    def level(m):
        return int(re.findall(r"\d+", m["level"] or "0")[0])

    def api_species(self, name):
        s = name.replace("-", "_")
        if s in self.b.species_by_id:
            return s
        return self.b.bp_species(name)

    def move(self, name):
        k = norm(name)
        for m in self.b.moves:
            if norm(m["name"]) == k or norm(m["id"]) == k:
                return m["id"]
        raise SystemExit(f"move {name!r} has no id")

    def ability(self, name):
        k = norm(name)
        return next((a["id"] for a in self.b.abilities if norm(a["name"]) == k), None)

    def bp_member(self, m):
        sid = self.b.bp_species(m["species"])
        lvl = self.level(m)
        moves = [self.move(x) for x in m["moves"]]
        rec = OrderedDict(species=sid, level=lvl, moves=moves or self.b.default_moves(sid, lvl), moves_custom=bool(moves), iv=None)
        rec["ability"] = self.ability(m["ability"]) if m.get("ability") else None
        g = (m.get("gender") or "").lower()
        rec["gender"] = "male" if g in ("male", "♂", "m") else "female" if g in ("female", "♀", "f") else None
        rec["nature"] = None
        held = plain(m.get("held") or "")
        if held and held != "None":
            iid = self.b.item_norm.get(norm(held))
            if iid:
                rec["held_item"] = iid
            else:
                self.b.warn(f"Bulbapedia held item {held!r} has no id")
        return rec

    def match(self, party, pages):
        want = Counter((self.api_species(p["species"]), p["level"]) for p in party)
        cands = [(t, x) for t in pages for x in self.parties(t)]
        key = lambda x: Counter((self.b.bp_species(m["species"]), self.level(m)) for m in x["pokemon"])  # noqa: E731
        single = [[c] for c in cands if key(c[1]) == want]
        if single:
            return single
        return [[a, c] for i, a in enumerate(cands) for c in cands[i + 1:] if key(a[1]) + key(c[1]) == want]

    def build(self):
        from tgxdata import dp as DPS
        D.nz_text(self.b.nz, "leagues/bdsp.txt")  # sha256-checked against the lock
        leagues = OrderedDict((sid, (name, party)) for sid, name, party in DPS.league(self.b.nz, "bdsp"))
        trainers, bosses, diffs, unmatched = OrderedDict(), [], [], []
        for bid, name, kind, place, sec, opts in C.BOSSES:
            if place not in self.b.loc_by_id:
                raise SystemExit(f"boss {bid}: unknown place {place}")
            if sec not in leagues:
                raise SystemExit(f"boss {bid}: no --{sec} in leagues/bdsp.txt")
            _, party = leagues[sec]
            party = [dict(p, level=C.NZ_LEVEL_FIX.get(bid, {}).get(i, p["level"])) for i, p in enumerate(party)]
            tags = {p["starter"] for p in party if p["starter"]}
            variants_src = [(None, party)] if not tags else [
                (C.STARTER_OF_TYPE[t], [p for p in party if not p["starter"] or p["starter"] == t]) for t in ("grass", "fire", "water")]
            variants = []
            for starter, pty in variants_src:
                hits = self.match(pty, opts.get("pages", []))
                if not hits:
                    unmatched.append(f"{bid} ({sec}, {starter})")
                    continue
                group = hits[0]
                members = [self.bp_member(m) for _, x in group for m in x["pokemon"]]
                nz = {self.api_species(p["species"]): sorted(self.move(mv) for mv in p["moves"]) for p in pty}
                once = Counter(m["species"] for m in members)
                for mm in members:
                    if once[mm["species"]] == 1 and mm["moves_custom"] and nz.get(mm["species"]) and nz[mm["species"]] != sorted(mm["moves"]):
                        diffs.append(f"{bid} {mm['species']}: Bulbapedia {mm['moves']}, nuzlocke.app {nz[mm['species']]}")
                tid = "_".join(x for x in (bid, starter) if x)
                trainers[tid] = OrderedDict(
                    id=tid, name=name.split(" (")[0], class_id=kind, class_name=C.CLASS_NAME[kind], location=place,
                    area=opts.get("gym") if opts.get("gym") in self.b.area_by_id else self.b.loc_by_id[place]["areas"][0]["id"],
                    double_battle=bool(opts.get("double")), is_boss=True, items=[], max_level=max(m["level"] for m in members), party=members,
                    source={"bulbapedia": ", ".join(t for t, _ in group), "nuzlocke_data": f"leagues/bdsp.txt --{sec}"})
                variants.append(OrderedDict(player_starter=starter, trainer=tid, max_level=trainers[tid]["max_level"], party_size=len(members)))
            if not variants:
                continue
            rec = OrderedDict(id=bid, name=name, kind=kind, location=place, area=trainers[variants[0]["trainer"]]["area"])
            if opts.get("badge"):
                rec["badge"] = opts["badge"]
            rec["nzsav"] = sec
            rec["level_cap"] = max(v["max_level"] for v in variants)
            rec["variants"] = variants
            if opts.get("notes"):
                rec["notes"] = opts["notes"]
            bosses.append(rec)
        total = sum(len(b["variants"]) for b in bosses) + len(unmatched)
        self.b.report["boss variants matched to a Bulbapedia BDSP party"] = f"{total - len(unmatched)} of {total}"
        self.b.report["boss move differences, Bulbapedia vs nuzlocke.app"] = diffs
        if unmatched:
            raise SystemExit(f"bosses with no Bulbapedia party matching nuzlocke.app's: {unmatched}")
        return list(trainers.values()), bosses


def build_timeline(b):
    after = defaultdict(list)
    for x, (bid, _, _, place, _, opts) in zip(b.bosses, C.BOSSES):
        after[opts.get("after", place)].append(x["id"])
    tl = []
    for l in b.locations:
        tl.append({"type": "location", "id": l["id"]})
        for x in after.pop(l["id"], []):
            tl.append({"type": "boss", "id": x})
    if after:
        raise SystemExit(f"bosses after unknown places: {dict(after)}")
    for i, t in enumerate(tl):
        t["order"] = (i + 1) * 10
    order = {(t["type"], t["id"]): t["order"] for t in tl}
    for l in b.locations:
        l["order"] = order[("location", l["id"])]
    for x in b.bosses:
        x["order"] = order[("boss", x["id"])]
    b.bosses.sort(key=lambda x: x["order"])
    b.timeline = tl


def item_rows(b, game):
    """Bulbapedia's ``{{Itemlist}}`` rows with this game's flag (``BD=``/``SP=``) on each place's pages."""
    flag = GAMES[game]["flag"]
    out, skipped = [], Counter()
    for place, pages in C.PLACE_PAGES.items():
        l = b.loc_by_id.get(place)
        if not l:
            continue
        for page in pages:
            for _, args, _pos in templates(b.bp.text(page), r"Itemlist"):
                nm = {k.lower(): v for k, v in named(args).items()}
                if nm.get(flag) != "yes":
                    continue
                pos = [a for a in args if not re.match(r"^\s*(?:sprite|size|display|[A-Za-z]{1,2})\s*=", a)]
                desc = pos[1] if len(pos) > 1 else ""
                item, qty = DW.item_of(pos, nm)
                item = C.ITEM_ALIASES.get(item, item)
                iid = None if item in C.ITEM_SKIP else b.item_norm.get(norm(item or ""))
                if iid is None:
                    skipped[item or "(none)"] += 1
                    continue
                lines = DW.bullets(desc)
                for line in lines:
                    hidden = bool(re.search(r"\(hidden\)", line, re.I))
                    req = list(l["requires"])
                    for x in DW.requirements(line) + C.ITEM_REQUIRES.get(iid, []):
                        if x not in req:
                            req.append(x)
                    rec = OrderedDict(item=iid, quantity=qty if len(lines) == 1 else 1,
                                      method="hidden" if hidden else ("gift" if DW.GIFT.match(plain(line)) else "item_ball"),
                                      location=place, area=l["areas"][0]["id"], requires=req)
                    hint = plain(line)
                    if hint:
                        rec["hint"] = hint[:300]
                    rec["source"] = {"bulbapedia": page}
                    out.append(rec)
    for iid, place, req, hint, src in C.EXTRA_GIFTS:
        l = b.loc_by_id[place]
        out.append(OrderedDict(item=iid, quantity=1, method="gift", location=place, area=l["areas"][0]["id"],
                               requires=list(dict.fromkeys(list(l["requires"]) + req)), hint=hint, source={"bulbapedia": src}))
    order = {l["id"]: i for i, l in enumerate(b.locations)}
    out.sort(key=lambda r: order[r["location"]])
    b.report[f"{game}: item rows skipped (not BDSP bag items)"] = dict(skipped)
    return out


def finish_species(b, game):
    g7 = {x["id"]: x for x in b.gen7["species"]["species"]}
    pools = {}
    for gm in GAMES:
        got = set(C.STARTERS)
        for rec in b.enc[gm].values():
            for m in rec["methods"]:
                if m["method"] == "hideaway":
                    continue
                got |= {s["species"] for s in m["species"]}
        got |= {r["species"] for r in b.specials[gm] if r.get("species") and not r.get("event_only")}
        pools[gm] = got
    evo = {x["id"]: [e["to"] for e in x["evolutions"]] for x in b.species}
    pre = defaultdict(set)
    for sid, tos in evo.items():
        for t in tos:
            pre[t].add(sid)

    def reach(pool):
        got, todo = set(), list(pool)
        while todo:
            sid = todo.pop()
            if sid not in got:
                got.add(sid)
                todo += pre[sid]
        todo = list(got)
        while todo:
            for t in evo.get(todo.pop(), []):
                if t not in got:
                    got.add(t)
                    todo.append(t)
        return got

    mine, theirs = reach(pools[game]), reach(pools[GAMES[game]["counterpart"]])
    out = []
    for x in copy.deepcopy(b.species):
        x["version_exclusive"] = game if x["id"] in mine and x["id"] not in theirs else (
            GAMES[game]["counterpart"] if x["id"] in theirs and x["id"] not in mine else None)
        x["obtainable"] = x["id"] in mine
        x["pokemondb_url"] = g7[x["id"]]["pokemondb_url"]
        x["sprites"] = g7[x["id"]]["sprites"]
        for path in x["sprites"].values():
            if not (OUT / path).is_file():
                raise SystemExit(f"{x['id']}: sprite {path} is missing")
        out.append(x)
    return out


def write_sets(b, d):
    raw = D.smogon()
    wrapped = {name: {"ou": sets} for name, sets in raw.items()}
    sets, warnings = build_sets(wrapped, b.species, b.moves, b.abilities, b.items, b.natures)
    b.warnings += warnings
    src = D.pin()["smogon_sets"]
    dump(d / "sets.json", OrderedDict(**header("sets"), source={"name": "Smogon BDSP OU sets via pkmn/smogon", "url": src["url"],
                                                                "commit": src["commit"], "path": src["path"], "license": src["license"]},
                                      species=sets))
    b.report["Smogon sets"] = sum(len(v) for v in sets.values())


def game_json(b, game, counts):
    lk, pin = D.lock(), D.pin()
    fm = OrderedDict()
    for f in C.FIELD_MOVES:
        badge = C.FIELD_MOVE_BADGE[f]
        fm[f] = OrderedDict(requires=[f"item:{C.TM_FOR[f]}", f"badge:{badge}"], badge=badge, hm=None)
    g = OrderedDict(**header("game", game))
    g.update(
        id=game, name=GAMES[game]["name"], generation=GEN, region="sinnoh", status="complete", version_group=VG, shared_data=SHARED,
        counterpart=GAMES[game]["counterpart"], evil_team="Team Galactic", starters=list(C.STARTERS), players=C.PLAYERS,
        badges=[OrderedDict(id=x, num=i + 1, name=x.capitalize() + " Badge", leader=C.BADGE_LEADERS[i],
                            boss=next(y["id"] for y in b.bosses if y.get("badge") == x)) for i, x in enumerate(C.BADGES)],
        field_moves=fm, story_flags=C.STORY_FLAGS,
        encounter_methods=[OrderedDict(id=k, requires=v) for k, v in C.METHOD_REQUIRES.items()],
        mechanics=OrderedDict(breeding=OrderedDict(location="solaceon_town", label="the Solaceon Town Pokémon Nursery", requires=[])),
        timeline=b.timeline,
        files=OrderedDict(species="species.json", learnsets="learnsets.json", tutors="tutors.json", locations="locations.json",
                          encounters="encounters.json", special_encounters="special_encounters.json", items="items.json",
                          item_locations="item_locations.json", trainers="trainers.json", bosses="bosses.json", sprites=f"../../{SPRITES}/sprites/"),
        counts=counts,
        notes=["Field moves are TMs 93-100, used outside battle through the Pokétch's Hidden Moves app with the badge Diamond and Pearl asked for.",
               "The Grand Underground's Hideaways count as encounters only with the Hideaways rule on; their rates are approximate."],
        rule_hints=C.RULE_HINTS,
        sources=[
            {"id": "pkhex", "url": pin["pkhex"]["url"], "commit": pin["pkhex"]["commit"],
             "role": "the games' own tables, as PKHeX dumps them: species, learnsets, TM and tutor compatibility, evolutions, items, "
                     "move and item names, the wild slots (cross-check), gifts, statics and trades"},
            {"id": "field_encount", "url": pin["field_encount"]["url"], "commit": pin["field_encount"]["commit"],
             "role": "every wild table (FieldEncountTable_d and _p): grass, time of day, swarms, the Poké Radar, Surf, the rods, honey trees, "
                     "the Great Marsh and Trophy Garden daily Pokémon, roaming routes"},
            {"id": "underground", "url": pin["underground"]["url"], "commit": pin["underground"]["commit"],
             "role": "the Grand Underground's Hideaway tables (UgEncount, UgRandMark, UgSpecialPokemon)"},
            {"id": "zone_ids", "url": pin["zone_ids"]["url"], "commit": pin["zone_ids"]["commit"], "role": "the games' zone codes"},
            {"id": "bulbapedia", "url": "https://bulbapedia.bulbagarden.net/",
             "role": "the second wild-table source, Hideaways, honey-tree levels, item lists and boss parties, at the revisions in "
                     "tools/data/bdsp_bulbapedia.lock.json (CC BY-NC-SA; facts, cited)"},
            {"id": "pokeapi", "url": lk["pokeapi"]["url"], "commit": lk["pokeapi"]["commit"],
             "role": "move data (rewound to BDSP), item and ability text, the TM list's check, the second learnset source"},
            {"id": "nuzlocke_data", "url": lk["nuzlocke_data"]["url"], "commit": lk["nuzlocke_data"]["commit"],
             "role": "which battles are bosses, their order and nuzlocke.app ids (leagues/bdsp.txt)"},
            {"id": "smogon_sets", "url": pin["smogon_sets"]["url"], "commit": pin["smogon_sets"]["commit"], "role": "recommended sets (BDSP OU)"},
            {"id": "diamond_pearl", "url": "data/games/diamond", "role": "places, areas, gates and boss order shared with Diamond and Pearl"},
            {"id": "gen7", "url": "data/games/ultra_sun", "role": "ids and sprites (Generation VII's store)"},
        ])
    return g


def write_game(b, game):
    o = OUT / "games" / game
    if o.exists():
        shutil.rmtree(o)
    o.mkdir(parents=True)
    specials = b.specials[game]
    placements = item_rows(b, game)
    species = finish_species(b, game)
    encounters = list(b.enc[game].values())
    locs = copy.deepcopy(b.locations)
    counts = OrderedDict(species=len(species), locations=len(locs), encounter_tables=sum(len(e["methods"]) for e in encounters),
                         special_encounters=len(specials), items=len(b.items), item_locations=len(placements),
                         trainers=len(b.trainers), bosses=len(b.bosses), tutors=len(b.tutors))
    dump(o / "species.json", OrderedDict(**header("species", game), species=species))
    dump(o / "learnsets.json", OrderedDict(**header("learnsets", game), learnsets=b.learnsets))
    dump(o / "tutors.json", OrderedDict(**header("tutors", game), tutors=b.tutors))
    regions = [{"id": "sinnoh", "name": "Sinnoh"}] + ([{"id": "event", "name": "Event"}] if any(l["region"] == "event" for l in locs) else [])
    dump(o / "locations.json", OrderedDict(**header("locations", game), regions=regions, locations=locs))
    dump(o / "encounters.json", OrderedDict(**header("encounters", game), encounters=encounters))
    dump(o / "special_encounters.json", OrderedDict(**header("special_encounters", game), special_encounters=specials))
    dump(o / "items.json", OrderedDict(**header("items", game), items=b.items))
    dump(o / "item_locations.json", OrderedDict(**header("item_locations", game), item_locations=placements))
    dump(o / "trainers.json", OrderedDict(**header("trainers", game), trainers=b.trainers))
    dump(o / "bosses.json", OrderedDict(**header("bosses", game), bosses=b.bosses))
    dump(o / "game.json", game_json(b, game, counts))
    return counts


def check_gates(b):
    """Every ``item:`` gate names a BDSP item that some placement gives, and every ``boss:`` gate a boss."""
    tokens = set()
    for l in b.locations:
        tokens |= set(l["requires"]) | {r for a in l["areas"] for r in a.get("requires", [])}
    for enc in b.enc.values():
        tokens |= {r for rec in enc.values() for m in rec["methods"] for r in m["requires"]}
    for sp in b.specials.values():
        tokens |= {r for x in sp for r in x.get("requires", [])}
    tokens |= {f"item:{C.TM_FOR[f]}" for f in C.FIELD_MOVES}
    given = {r["item"] for g in GAMES for r in item_rows(b, g)}
    bosses = {x["id"] for x in b.bosses}
    bad = [t for t in sorted(tokens) if (t.startswith("item:") and (t[5:] not in b.item_by_id or t[5:] not in given))
           or (t.startswith("boss:") and t[5:] not in bosses)]
    if bad:
        raise SystemExit(f"gates with no item placement or boss: {bad}")


def main():
    b = Build()
    b.load_ids()
    b.build_shared()
    b.build_species()
    b.build_learnsets()
    b.build_tutors()
    b.build_places()
    b.build_encounters()
    bad = b.crosscheck_wild() + b.crosscheck_pkhex() + b.crosscheck_hideaways()
    b.crosscheck_dp()
    for x in bad:
        print("  MISMATCH", x)
    if bad:
        sys.exit("wild tables disagree with a second source: fix the data or explain the difference in bdsp_curated")
    b.specials = {g: b.build_specials(g) for g in GAMES}
    b.trainers, b.bosses = Bosses(b).build()
    build_timeline(b)
    shared = OUT / SHARED
    if shared.exists():
        shutil.rmtree(shared)
    shared.mkdir(parents=True)
    b.write_shared(shared)
    write_sets(b, shared)
    check_gates(b)
    for game in GAMES:
        counts = write_game(b, game)
        print(f"{game}: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
    for k, v in b.report.items():
        print(f"  {k}: {v if not isinstance(v, (list, dict)) or len(v) < 15 else (len(v), list(v)[:15])}")
    for w in b.warnings:
        print("  warning:", w)


if __name__ == "__main__":
    main()
