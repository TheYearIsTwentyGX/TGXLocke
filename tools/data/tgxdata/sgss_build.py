"""Builds Sacred Gold and Storm Silver (and their Classic variants) as overlays on HeartGold and SoulSilver.

The hack has no source tree, so the build starts from the already built HeartGold and SoulSilver
data and applies Drayano's documentation (tgxdata/sgss.py) to it, file by file, into a whole game.
``hack_build.diff_patch`` then turns each whole file into the smallest patch over the base game,
as for Renegade Platinum (docs/multi-gen.md).

What each document changes:

- Pokemon Changes.txt: abilities, base stats, types, base experience, a growth rate, extra TM and
  HM compatibility and level-up moves, as deltas on HeartGold's (its () {} [] notation). Its
  preface: Cut, Strength and Rock Smash's new numbers, and "all Black and White upgrades to moves"
  (read from PokeAPI, black-white against heartgold-soulsilver).
- Evolution Changes.txt: trade evolutions become item evolutions, five new evolution items.
- Pokemon Locations.txt: every wild table but Headbutt's, per version.
- Trainer Pokemon.txt (JD48096761's list, which ships with the mirror): every trainer's team; the
  important ones with items, abilities and moves. Bosses follow, with the battles the hack adds.
- Item Locations.txt and Special Events.txt: TM, evolution and key item placements; gifts, statics,
  roamers and the legendaries.

The Classic variant (Patching Guide.txt) drops every change "made directly to Pokémon": stats,
types, abilities, TM compatibility and level-up moves. Everything else is the Complete game's.
"""

import difflib
import json
import re
import shutil
from collections import OrderedDict, defaultdict

from . import overlay as O
from . import sgss as S
from . import sgss_curated as C
from .hack_build import diff_patch, _merge_diff, _same
from .pokeapi import PokeAPI
from .renegade_build import apportion

PATCHABLE = ["species", "learnsets", "tutors", "locations", "encounters", "special_encounters", "items", "item_locations",
             "trainers", "bosses"]
SHARED = ["types", "moves", "abilities", "machines", "sets"]
GAMES = OrderedDict([
    ("sacred_gold", ("heartgold", "Pokémon Sacred Gold")),
    ("storm_silver", ("soulsilver", "Pokémon Storm Silver")),
])
GROWTH = {600000: "erratic", 800000: "fast", 1000000: "medium_fast", 1059860: "medium_slow", 1250000: "slow", 1640000: "fluctuating"}
TIMES = ("morning", "day", "night")
NATDEX = "flag:national_dex"
URL = "https://www.pokecommunity.com/threads/pok%C3%A9mon-sacred-gold-storm-silver.266327/"


def snake(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower().replace("’", "").replace("'", "").replace("é", "e")).strip("_")


def jcopy(x):
    return json.loads(json.dumps(x), object_pairs_hook=OrderedDict)


def no_natdex(req):
    return [r for r in req if r != NATDEX]


class Build:
    def __init__(self, B, gid, offline=True):
        self.B, self.gid = B, gid
        self.base_id, self.title = GAMES[gid]
        self.out = B.OUT
        self.docs = S.read_docs(offline)
        self.lock = json.loads(S.LOCK.read_text())
        self.api = PokeAPI(self.lock["pokeapi"]["commit"], offline=offline)
        res = O.Resolver(self.out)
        r = res.resolve(self.base_id)
        self.base_game = r.game
        self.base = {k: res.file(r, k) for k in PATCHABLE + SHARED}
        self.warnings, self.doc_errors, self.notes = [], [], []
        self.files = {}

    # ------------------------------------------------------------------ helpers

    def rec(self, logical):
        array = O.RECORD_KEYS[logical][0] if logical not in O.MAP_FILES else O.MAP_FILES[logical]
        return jcopy(self.base[logical][array])

    def doc(self, logical, body):
        h = OrderedDict((k, self.base[logical][k]) for k in ("schema_version", "kind") if k in self.base[logical])
        h["schema_version"] = 2
        if "game" in self.base[logical]:
            h["game"] = self.gid
        h.update(body)
        self.files[logical] = h

    def prepare(self):
        self.species = self.rec("species")
        self.family = {s["id"]: s["family"] for s in self.species}
        self.moves_base = self.rec("moves")
        items = self.rec("items") + [{"id": i, "name": v[0]} for i, v in C.NEW_ITEMS.items()]
        self.names = S.Names(self.species, self.moves_base, items, self.rec("abilities"))
        self.locations = self.rec("locations")
        self.loc_by_id = {l["id"]: l for l in self.locations}
        self.area_loc = {a["id"]: l["id"] for l in self.locations for a in l["areas"]}
        self.area_rec = {a["id"]: a for l in self.locations for a in l["areas"]}
        self.loc_by_name = {S.key(l["name"]): l["id"] for l in self.locations}
        self.machine_move = {m["item"]: m["move"] for m in self.base["machines"]["machines"]}
        self.item_ids = {i["id"] for i in items}

    def main_area(self, loc):
        areas = self.loc_by_id[loc]["areas"]
        return next((a["id"] for a in areas if a["id"] == loc), areas[0]["id"])

    def area_requires(self, loc, area):
        return list(OrderedDict.fromkeys(self.loc_by_id[loc]["requires"] + (self.area_rec.get(area, {}).get("requires") or [])))

    # ------------------------------------------------------------------ moves

    def version_group_order(self):
        if not hasattr(self, "_vg"):
            self._vg = {n: self.api.resource("version-group", n)["order"] for n in self.api.index("version-group")}
        return self._vg

    def move_at(self, r, vg_name):
        vg = self.version_group_order()
        vals = {k: r[k] for k in ("power", "accuracy", "pp")}
        for pv in sorted(r.get("past_values") or [], key=lambda p: -vg[p["version_group"]["name"]]):
            if vg[pv["version_group"]["name"]] > vg[vg_name]:
                for k in vals:
                    if pv.get(k) is not None:
                        vals[k] = pv[k]
        return vals

    def build_moves(self):
        """Pokemon Changes.txt:20: "All Black and White upgrades to moves have been added where possible".
        Read as: power, accuracy and PP as Black and White have them where they differ from HeartGold's
        (PokeAPI's past values); not types (Curse stays ???) and not variable powers (Beat Up, Punishment)."""
        out, self.bw_changes = [], OrderedDict()
        idx = self.api.index("move")
        for m in self.moves_base:
            rec = OrderedDict(m)
            name = C.POKEAPI_MOVE_NAMES.get(m["id"], m["id"].replace("_", "-"))
            if name not in idx:
                raise SystemExit(f"PokeAPI has no move {name!r} ({m['id']})")
            r = self.api.resource("move", name)
            hg, bw = self.move_at(r, "heartgold-soulsilver"), self.move_at(r, "black-white")
            for k in ("power", "accuracy", "pp"):
                if hg[k] == bw[k] or bw[k] is None or hg[k] is None:
                    continue
                if k == "power" and rec.get("power") in (0, 1):
                    continue  # a variable-power move: HeartGold's data has no fixed power to change
                if k == "accuracy" and not rec.get("accuracy"):
                    continue
                if rec.get(k) != hg[k]:
                    self.doc_errors.append(f"PokeAPI: {m['id']} {k} is {hg[k]} in HeartGold, pokeheartgold says {rec.get(k)}; kept")
                    continue
                self.bw_changes.setdefault(m["id"], OrderedDict())[k] = (rec[k], bw[k])
                rec[k] = bw[k]
            for k, v in C.MOVE_EDITS.get(m["id"], {}).items():
                rec[k] = v
            out.append(rec)
        self.moves = out
        body = OrderedDict((k, v) for k, v in self.base["moves"].items() if k not in ("schema_version", "kind", "game", "moves"))
        body["moves"] = out
        self.doc("moves", body)

    # ------------------------------------------------------------------ species and learnsets

    def build_species(self, variant):
        pc = S.parse_pokemon_changes(self.docs["Pokemon Changes.txt"])
        by_id = OrderedDict((s["id"], jcopy(s)) for s in self.species)
        base_ls = self.rec("learnsets")
        self.level_up = {sid: [list(x) for x in ls["level_up"]] for sid, ls in base_ls.items()}
        self.compat = defaultdict(set)
        self.species_notes = []
        if variant == "complete":
            for e in pc:
                ctx = f"Pokemon Changes.txt:{e['line']}"
                sid = self.names.sp(e["name"], ctx)
                if not sid:
                    continue
                s = by_id[sid]
                for field, value, line in e["fields"]:
                    where = f"Pokemon Changes.txt:{line}"
                    if e["form"] == "plant":
                        pass  # Wormadam's Plant Cloak is the species' own record
                    elif e["form"]:
                        # Rotom's forms take Black and White's types (Changelog.txt 1.0.5); forms are not modelled.
                        self.species_notes.append(f"{where}: {e['name']}'s {e['form']} form: {value} (forms are not modelled)")
                        continue
                    if field == "Ability":
                        self.apply_ability(s, value, where)
                    elif field == "Stat Change":
                        s["base_stats"].update(S.stat_changes(value, line))
                    elif field == "Type Change":
                        new = value.split(">>")[1]
                        s["types"] = [t.strip().lower() for t in new.split("/")]
                    elif field == "Base Experience":
                        s["base_exp"] = int(value.split(">>")[1])
                    elif field == "Max Experience":
                        s["growth_rate"] = GROWTH[int(value.split(">>")[1].replace(",", ""))]
                    elif field == "TM":
                        for item, mname in S.tm_changes(value, line):
                            if self.machine_move.get(item) != self.names.mv(mname, where):
                                self.doc_errors.append(f"{where}: {item} teaches {self.machine_move.get(item)}, the doc says {mname}")
                            self.compat[sid].add(item)
                    elif field == "Level Up Moves":
                        if "secret" in value:
                            self.species_notes.append(f"{where}: {e['name']}'s level-up moves: \"It's a secret!\" (left as HeartGold's)")
                            continue
                        self.apply_level_up(sid, S.level_up_changes(value, line), where)
                    elif field == "Item Change":
                        # Luvdisc's Heart Scale 50% -> 100%: one held item always; the schema's common slot is 50%.
                        self.species_notes.append(f"{where}: {e['name']}: wild held item {value} (the 50% slot is kept)")
                    else:
                        raise SystemExit(f"{where}: unknown field {field!r}")
        self.apply_evolutions(by_id)
        self.species_out = list(by_id.values())
        self.sp_by_id = by_id
        return self.species_out

    def apply_ability(self, s, value, where):
        parts = [p.strip() for p in value.split(",")]
        for p in parts:
            m = re.fullmatch(r"(.+?)(?: \{([12])\})?", p)
            ab = self.names.ab(m.group(1), where)
            if not ab:
                continue
            if m.group(2):
                slot = int(m.group(2)) - 1
                if slot < len(s["abilities"]):
                    s["abilities"][slot] = ab
                else:
                    s["abilities"].append(ab)
            elif ab not in s["abilities"]:
                if len(s["abilities"]) >= 2:
                    self.doc_errors.append(f"{where}: {s['id']} already has two abilities ({s['abilities']}); {ab} takes the second")
                    s["abilities"][1] = ab
                else:
                    s["abilities"].append(ab)

    def apply_level_up(self, sid, changes, where):
        """Level Up Moves, read against HeartGold's own list: {N} replaces the move it
        learned at N, [N] moves a move it already learns to N, [{N}] does both, and a
        bare (N) adds a move (or moves it, where a line lists its whole set)."""
        orig = [tuple(x) for x in self.level_up[sid]]
        out = {i: list(x) for i, x in enumerate(orig)}
        added = []
        changes = [(m, self.names.mv(m, where), lv, op) for m, lv, op in changes]
        moved = {mid for _, mid, _, op in changes if op != "replace"}  # these keep their entry, at a new level
        for mname, mid, lv, op in changes:
            if not mid:
                continue
            have = [i for i, x in enumerate(orig) if x[1] == mid and i in out]
            if op in ("replace", "shift_replace"):
                at = [i for i, x in enumerate(orig) if x[0] == lv and x[1] not in moved and x[1] != mid]
                if op == "replace" and not any(x[0] == lv for x in orig):
                    self.doc_errors.append(f"{where}: {sid} learns nothing at {lv} to replace with {mname}; added")
                for i in at[:1]:
                    out.pop(i, None)
            if have:  # a move it learns twice (at 1 and later) moves its later entry
                out[have[-1]][0] = lv
            else:
                if op in ("shift", "shift_replace"):
                    self.doc_errors.append(f"{where}: {sid} does not learn {mname} to move it to {lv}; added")
                added.append([lv, mid])
        seen, uniq = set(), []
        for x in sorted(list(out.values()) + added, key=lambda x: x[0]):
            if (x[0], x[1]) not in seen:
                seen.add((x[0], x[1]))
                uniq.append(x)
        self.level_up[sid] = uniq

    def apply_evolutions(self, by_id):
        """Evolution Changes.txt: every trade evolution is an item you use, like a stone."""
        def swap(sid, fn):
            evos = by_id[sid]["evolutions"]
            new = [fn(e) for e in evos]
            by_id[sid]["evolutions"] = new
        for sid in C.USE_TRADE_ITEM:
            swap(sid, lambda e: OrderedDict(to=e["to"], method="item", item=e["item"]) if e["method"] == "trade_item" else e)
        for sid in C.COVENANT_ORB:
            swap(sid, lambda e: OrderedDict(to=e["to"], method="item", item="covenant_orb") if e["method"] == "trade" else e)
        for sid in C.VOLTAIC_ORE:
            swap(sid, lambda e: OrderedDict(to=e["to"], method="item", item="voltaic_ore") if e.get("condition") == "magnetic_field" else e)
        swap("eevee", lambda e: OrderedDict(to=e["to"], method="item", item=C.EEVEE_ITEMS[e["to"]]) if e["to"] in C.EEVEE_ITEMS else e)
        left = [(sid, e) for sid, s in by_id.items() for e in s["evolutions"] if e["method"] in ("trade", "trade_item")]
        if left:
            raise SystemExit(f"Evolution Changes.txt: trade evolutions left: {left}")

    def build_learnsets(self, variant):
        base = self.rec("learnsets")
        order = [m["item"] for m in self.base["machines"]["machines"]]
        out = OrderedDict()
        for sid, ls in base.items():
            ls = OrderedDict(ls)
            ls["level_up"] = self.level_up[sid]
            if self.compat[sid]:
                ls["machines"] = sorted(set(ls["machines"]) | self.compat[sid], key=order.index)
            out[sid] = ls
        self.learnsets = out
        return out

    # ------------------------------------------------------------------ encounters

    def wild_targets(self, name, line):
        if name in C.WILD_AREAS:
            return C.WILD_AREAS[name]
        m = re.fullmatch(r"(.+?) \[ (.+) \]", name)
        k = snake(m.group(1)) + "_" + snake(m.group(2)) if m else snake(name)
        if k in self.enc_areas:
            return [k]
        if k in self.loc_by_id:
            cands = [a["id"] for a in self.loc_by_id[k]["areas"] if a["id"] in self.enc_areas]
            if len(cands) == 1:
                return cands
        raise SystemExit(f"Pokemon Locations.txt:{line}: cannot place {name!r} (tried {k})")

    def build_encounters(self):
        areas, merged = S.parse_wild(self.docs["Pokemon Locations.txt"])
        self.notes += merged
        base = self.rec("encounters")
        self.enc_areas = {e["area"] for e in base}
        by_area = {e["area"]: e for e in base if e.get("variant", "default") == "default"}
        self.methods_req = {m["id"]: m["requires"] for m in self.base_game["encounter_methods"]}
        done = OrderedDict()
        for a in areas:
            for area in self.wild_targets(a["name"], a["line"]):
                if area in done:
                    raise SystemExit(f"Pokemon Locations.txt:{a['line']}: {area} listed twice")
                done[area] = self.wild_record(a, area, by_area.get(area))
        out = []
        self.uncovered = []
        for e in base:
            if e["area"] in done and e.get("variant", "default") == "default":
                out.append(done.pop(e["area"]))
                continue
            e = jcopy(e)
            for m in e["methods"]:
                m["requires"] = no_natdex(m["requires"])
            if any(m["method"] != "headbutt" for m in e["methods"]):
                self.uncovered.append(e["area"])
            out.append(e)
        out += list(done.values())
        self.encounters = out
        return out

    def wild_record(self, a, area, base_rec):
        ctx = f"Pokemon Locations.txt:{a['line']} {a['name']}"
        v = self.gid
        lv = a["levels"].get(v) or a["levels"].get(None)
        loc = self.area_loc[area]
        base_methods = list(base_rec["methods"]) if base_rec else []

        def req_for(method):
            same = [m for m in base_methods if m["method"] == method and not any(
                c.startswith(("radio:", "swarm")) for c in (m.get("conditions") or []))]
            if same:
                return no_natdex(same[0]["requires"])
            return list(OrderedDict.fromkeys(self.area_requires(loc, area) + self.methods_req.get(method, [])))

        def rate_of(method):
            return next((m.get("encounter_rate") for m in base_methods if m["method"] == method and m.get("encounter_rate") is not None), None)

        def base_levels(method):
            sp = [s for m in base_methods if m["method"] == method for s in m["species"]]
            return (min(s["min_level"] for s in sp), max(s["max_level"] for s in sp)) if sp else None

        def table(row):
            out = []
            for n, r in S.rated(row["body"], v, row["line"]):
                sid = self.names.sp(n, f"Pokemon Locations.txt:{row['line']}")
                if sid:
                    out.append([sid, r])
            return out

        def mk(method, conditions, sp, levels, line, extra_req=()):
            total = sum(r for _, r in sp)
            approx = False
            if total != 100:
                self.doc_errors.append(f"Pokemon Locations.txt:{line}: {a['name']} {method} rates sum to {total}; rescaled to 100")
                sp = list(zip([s for s, _ in sp], apportion([r for _, r in sp], 100)))
                approx = True
            merged = OrderedDict()
            for sid, r in sp:
                merged[sid] = merged.get(sid, 0) + r
            m = OrderedDict(method=method)
            if conditions:
                m["conditions"] = conditions
            m["requires"] = list(OrderedDict.fromkeys(req_for(method) + list(extra_req)))
            rate = rate_of(method)
            if rate is not None:
                m["encounter_rate"] = rate
            if levels is None:
                raise SystemExit(f"{ctx}: no levels for {method}")
            lo, hi = levels
            m["species"] = [OrderedDict(species=s, rate=r, min_level=lo, max_level=hi)
                            for s, r in sorted(merged.items(), key=lambda x: -x[1]) if r]
            if approx:
                m["approximate"] = True
            return m

        rows = a["rows"]
        land = [r for r in rows if r["method"] == "land"]
        water_only = not land
        star = any(r["waterfall"] for r in land)
        wf = ["field_move:waterfall"] if star else []
        methods = []
        by_time = OrderedDict()
        for r in land:
            for t in (r["times"] or TIMES):
                if t in by_time:
                    raise SystemExit(f"{ctx}: two land lists for {t}")
                by_time[t] = r
        if land:
            tabs = {t: table(r) for t, r in by_time.items()}
            if len(by_time) == 3 and len({json.dumps(tabs[t]) for t in TIMES}) == 1:
                methods.append(mk("land", None, tabs["morning"], lv, by_time["morning"]["line"], wf))
            else:
                for t in TIMES:
                    if t in by_time:
                        methods.append(mk("land", [f"time:{t}"], tabs[t], lv, by_time[t]["line"], wf))
            first = tabs[next(iter(by_time))]
        water = OrderedDict()
        for r in rows:
            if r["method"] in ("surf", "old_rod", "good_rod", "super_rod", "rock_smash"):
                if r["method"] in water:
                    raise SystemExit(f"{ctx}: two {r['method']} lists")
                water[r["method"]] = r
        for method, r in water.items():
            if method == "surf":
                levels = lv if water_only and lv else (base_levels("surf") or lv)
            else:
                levels = base_levels(method) or lv
            methods.append(mk(method, None, table(r), levels, r["line"]))
        # the radio: the sound's Pokémon take four 10% slots; the rest is the first land list, scaled
        for r in rows:
            if not r["method"].startswith("radio:"):
                continue
            names = [n.strip() for n in S.for_version(r["body"], v)]
            ids = [x for x in (self.names.sp(n, f"Pokemon Locations.txt:{r['line']}") for n in names) if x]
            if not land:
                raise SystemExit(f"{ctx}: a radio list with no land list")
            share = apportion([1] * len(ids), C.RADIO_SHARE)
            rest = apportion([x for _, x in first], 100 - C.RADIO_SHARE)
            sp = [[s, x] for s, x in zip(ids, share)] + [[s, x] for (s, _), x in zip(first, rest)]
            m = mk("land", [r["method"]], sp, lv, r["line"], wf)
            m["approximate"] = True
            m["notes"] = ("The doc lists only the sound's Pokémon. HeartGold gives them four 10% slots (40%); the rest is "
                          "the area's first land list scaled to 60%, so the rates are approximate.")
            methods.append(m)
        # a swarm: the swarm species takes HeartGold's share for that method
        for r in rows:
            if r["method"] != "swarm":
                continue
            for part in S.for_version(r["body"], v):
                pm = re.fullmatch(r"(.+?)(?: \((Fish|Surf)\))?", part.strip())
                sid = self.names.sp(pm.group(1), f"Pokemon Locations.txt:{r['line']}")
                kind = pm.group(2)
                base_sw = [m for m in base_methods if m.get("conditions") == ["swarm"]]
                targets = [m["method"] for m in base_sw]
                if kind == "Fish":
                    targets = [t for t in targets if t.endswith("_rod")] or [t for t in ("old_rod", "good_rod", "super_rod") if t in water]
                elif kind == "Surf":
                    targets = [t for t in targets if t == "surf"] or ["surf"]
                elif not targets:
                    targets = ["land"] if land else ["surf"]
                for t in targets:
                    bm = next((m for m in base_sw if m["method"] == t), None)
                    normal = {s["species"] for m in base_methods if m["method"] == t and not m.get("conditions") for s in m["species"]}
                    share = None
                    if bm:
                        share = max((s["rate"] for s in bm["species"] if s["species"] not in normal), default=None)
                    share = min(share or C.LAND_SWARM_SHARE, 100)
                    if t == "land":
                        rest_t, levels = first, lv
                    else:
                        if t not in water:
                            continue
                        rest_t = table(water[t])
                        levels = next(m for m in methods if m["method"] == t and not m.get("conditions"))["species"][0]
                        levels = (levels["min_level"], levels["max_level"])
                    rest = apportion([x for _, x in rest_t], 100 - share)
                    sp = [[sid, share]] + [[s, x] for (s, _), x in zip(rest_t, rest)]
                    m = mk(t, ["swarm"], sp, levels, r["line"], wf if t == "land" else ())
                    m["approximate"] = True
                    m["notes"] = (f"The doc names only the swarm's Pokémon; it takes HeartGold's swarm share ({share}%) "
                                  "and the rest is the normal list scaled, so the rates are approximate.")
                    methods.append(m)
        # HeartGold's tables the doc does not cover: Headbutt trees (never documented), and water where it lists none
        have = {m["method"] for m in methods}
        for m in base_methods:
            if m["method"] == "headbutt" or (m["method"] not in have and not any(
                    c.startswith(("radio:", "swarm")) for c in (m.get("conditions") or []))):
                m = jcopy(m)
                m["requires"] = no_natdex(m["requires"])
                m.pop("slots", None)
                if m["method"] != "headbutt":
                    self.notes.append(f"{ctx}: {area} keeps HeartGold's {m['method']} table (the doc lists none)")
                methods.append(m)
        rec = OrderedDict(area=area, location=loc, variant="default", requires=list(base_rec["requires"]) if base_rec else [],
                          methods=methods)
        return rec

    # ------------------------------------------------------------------ trainers

    def label_key(self, s):
        k = S.key(s)
        for a, b in C.LABEL_PREFIXES.items():
            if k.startswith(a):
                k = b + k[len(a):]
        return C.LABEL_ALIASES.get(k, k)

    def base_label(self, t):
        return self.label_key(f"{t['class_name'].rstrip('♀♂')} {t['name']}")

    def section_place(self, name, line):
        if name in C.SECTIONS:
            loc, area = C.SECTIONS[name]
            return loc, area or self.main_area(loc)
        head, _, sub = name.partition(" ~ ")
        loc = self.loc_by_name.get(S.key(head)) or (snake(head) if snake(head) in self.loc_by_id else None)
        if loc is None:
            raise SystemExit(f"Trainer Pokemon.txt:{line}: cannot place section {name!r}")
        area = None
        if sub.endswith("Gym"):
            area = next((a["id"] for a in self.loc_by_id[loc]["areas"] if a["id"].endswith("_gym")), None)
        return loc, area or self.main_area(loc)

    def classes(self):
        if not hasattr(self, "_classes"):
            cl = {t["class_name"] for t in self.rec("trainers")} | {"PKMN Trainer", "Team Rocket", "Rocket Boss", "Elite Four", "Kimono Girl"}
            self._classes = sorted(cl, key=len, reverse=True)
        return self._classes

    def split_label(self, label):
        for cls in self.classes():
            if label.startswith(cls + " "):
                return ("Pokémon Trainer" if cls == "PKMN Trainer" else cls), label[len(cls) + 1:]
        return label.split(" ", 1)[0], label.split(" ", 1)[-1]

    def build_trainers(self):
        secs = S.parse_trainers(self.docs["Trainer Pokemon.txt"])
        base = [t for t in self.rec("trainers") if t["id"] not in C.DROP_TRAINERS]
        rematch_ids = {v["trainer"] for b in self.base["bosses"]["bosses"] if b.get("rematch") for v in b["variants"]}
        unused = OrderedDict((t["id"], t) for t in base)
        out = OrderedDict((t["id"], None) for t in base)
        self.doc_teams = defaultdict(list)
        self.new_trainers, self.matched = [], set()
        for sec in secs:
            name = sec["section"]
            loc, area = self.section_place(name, sec["line"])
            teams = list(sec["teams"])
            kimono = [t for t in teams if t["label"].startswith("Kimono Girl ")]
            if kimono:  # the Kimono Girls fight one after another: HeartGold has them as one trainer
                teams = [t for t in teams if t not in kimono] + [{
                    "label": "Kimono Girls", "flags": set(), "rematch": False, "line": kimono[0]["line"],
                    "party": [p for t in kimono for p in t["party"]]}]
            for team in teams:
                label, count = team["label"], 1
                cm = re.fullmatch(r"(.+?) \(x(\d+)\)", label)
                if cm:
                    label, count = cm.group(1), int(cm.group(2))
                party = [(self.names.sp(n, f"Trainer Pokemon.txt:{team['line']}"), lv) for n, lv in team["party"]]
                party = [(s, lv) for s, lv in party if s]
                if not party:
                    continue
                lk = self.label_key(label)
                fams = {self.family.get(s) for s, _ in party}
                want_loc = C.TRAINER_LOCATIONS.get((name, label), loc)
                second = team["rematch"] or name.endswith("Round 2")  # HeartGold's rematch teams
                details = self.details_for(sec, team, label)
                for _ in range(count):
                    if team["rematch"]:
                        cands = [t for t in unused.values() if self.base_label(t) == lk and t["id"] in rematch_ids]
                    else:
                        cands = [t for t in unused.values() if self.base_label(t) == lk and t["location"] == want_loc
                                 and (t["id"] in rematch_ids) == second]
                    if not cands and not team["rematch"]:
                        # the hack renamed the class (Bird Keeper Peter is an Ace Trainer) or the list misspells the name
                        tname = S.key(self.split_label(label)[1])
                        cands = [t for t in unused.values() if t["location"] == want_loc and (t["id"] in rematch_ids) == second
                                 and difflib.SequenceMatcher(None, S.key(t["name"]), tname).ratio() >= 0.8
                                 and t["class_name"] not in ("Team Rocket", "Rival")]
                        if cands:
                            self.notes.append(f"Trainer Pokemon.txt:{team['line']}: {team['label']} is HeartGold's "
                                              f"{cands[0]['class_name']} {cands[0]['name']} ({cands[0]['id']})")
                    best = max(cands, key=lambda t: (len(fams & {self.family.get(p["species"]) for p in t["party"]}),
                                                     -list(unused).index(t["id"])), default=None)
                    if best is not None:
                        unused.pop(best["id"])
                        self.matched.add(best["id"])
                        rec = self.trainer_record(best, party, details, team)
                        out[best["id"]] = rec
                    else:
                        cls, tname = self.split_label(label)
                        tid = self.new_trainer_id(label, want_loc, out)
                        tmpl = OrderedDict(id=tid, name=tname, class_name=cls, location=want_loc, area=area,
                                           double_battle=cls in C.DOUBLE_CLASSES, is_boss=False, items=[])
                        rec = self.trainer_record(tmpl, party, details, team)
                        out[tid] = rec
                        self.new_trainers.append(tid)
                    self.doc_teams[(name, label)].append(rec["id"])
        # Trainer Pokemon.txt logs every fight ("Decided to log all the trainer fights", :12): a HeartGold trainer
        # it does not list, in a place it covers, is gone; elsewhere (places the list skips) it stays.
        covered = {self.section_place(sec["section"], sec["line"])[0] for sec in secs} | set(C.TRAINER_LOCATIONS.values())
        kept, dropped = [], []
        for tid, t in unused.items():
            if t["location"] in covered:
                dropped.append(tid)
                del out[tid]
                continue
            out[tid] = jcopy(t)
            kept.append(tid)
        self.kept_trainers, self.dropped_trainers = kept, dropped
        self.trainers = [t for t in out.values() if t is not None]
        return self.trainers

    def new_trainer_id(self, label, loc, existing):
        base = f"{snake(label)}_{loc}"
        tid, n = base, 2
        while tid in existing:
            tid, n = f"{base}_{n}", n + 1
        return tid

    def details_for(self, sec, team, label):
        name = self.split_label(label)[1]
        keys = {self.label_key(label), S.key(name), S.key(label)}
        blocks = [d for d in sec["details"] if self.label_key(d["label"]) in keys or S.key(d["label"]) in keys]
        if not blocks:
            return None
        same = [t for t in sec["teams"] if t["label"] == team["label"]]
        if len(blocks) == len(same) and len(same) > 1:
            return blocks[same.index(team)]["rows"]
        return [r for b in blocks for r in b["rows"]]

    def trainer_record(self, tmpl, party, details, team):
        rec = OrderedDict((k, v) for k, v in tmpl.items() if k not in ("party", "max_level"))
        iv = next((p.get("iv") for p in tmpl.get("party") or [] if p.get("iv") is not None), 0)
        mons, used = [], set()
        levels = []
        for sid, lv in party:
            d = None
            if details:
                rows = [(j, r) for j, r in enumerate(details) if j not in used and self.names.species.get(S.key(r["sp"])) == sid]
                hit = [(j, r) for j, r in rows if int(r["lv"]) == lv] or rows[:1]
                if hit:
                    j, d = hit[0]
                    used.add(j)
                    if int(d["lv"]) != lv:  # the detail row carries the set, so its level wins (nuzlocke.data agrees for Pryce)
                        self.doc_errors.append(f"Trainer Pokemon.txt:{team['line']}: {team['label']}'s {sid} is Lv{lv} in the list and Lv{d['lv']} in its detail row; the detail row's level is used")
                        lv = int(d["lv"])
                else:
                    self.doc_errors.append(f"Trainer Pokemon.txt:{team['line']}: {team['label']}'s {sid} Lv{lv} has no detail row")
            levels.append(lv)
            mons.append(self.party_mon(sid, lv, d, iv))
        rec["max_level"] = max(levels)
        rec["party"] = mons
        return rec

    def party_mon(self, sid, lv, d, iv):
        m = OrderedDict(species=sid, level=lv)
        sp = self.sp_by_id[sid]
        if d:
            ctx = f"Trainer Pokemon.txt:{d['line']}"
            m["moves"] = [x for x in (self.names.mv(n.strip(), ctx) for n in d["moves"].split(",")) if x]
            m["moves_custom"] = True
            m["iv"] = iv
            m["ability"] = self.names.ab(d["ability"].strip(), ctx)
            if m["ability"] and m["ability"] not in sp["abilities"]:
                self.doc_errors.append(f"{ctx}: {sid} cannot have {m['ability']} ({sp['abilities']}); kept as listed")
            if d["item"].strip() != "None":
                m["held_item"] = self.names.it(d["item"].strip(), ctx)
        else:
            m["moves"] = self.default_moves(sid, lv)
            m["moves_custom"] = False
            m["iv"] = iv
            m["ability"] = sp["abilities"][0] if sp["abilities"] else None
        return m

    def default_moves(self, sid, level):
        seen = []
        for lv, mv in self.learnsets[sid]["level_up"]:
            if lv <= level:
                if mv in seen:
                    seen.remove(mv)
                seen.append(mv)
        return seen[-4:]

    # ------------------------------------------------------------------ bosses and timeline

    def build_bosses(self):
        trainers = {t["id"]: t for t in self.trainers}
        out = []
        for b in self.rec("bosses"):
            for v in b["variants"]:
                if v["trainer"] not in self.matched:
                    raise SystemExit(f"boss {b['id']}: HeartGold's {v['trainer']} matched no doc team")
            if b["id"] in C.NZSAV:
                if C.NZSAV[b["id"]] is None:
                    b.pop("nzsav", None)
                else:
                    b["nzsav"] = C.NZSAV[b["id"]]
            b.update(C.BOSS_FLAGS.get(b["id"], {}))
            out.append(b)
        starters = self.base_game["starters"]
        for bid, name, kind, (section, labels), after, flags, nz in C.NEW_BOSSES:
            variants = []
            if isinstance(labels, dict):
                for player, label in labels.items():
                    ids = self.doc_teams[(section, label)]
                    if len(ids) != 1:
                        raise SystemExit(f"{bid}: expected one {label} team in {section}, got {ids}")
                    variants.append(OrderedDict(player_starter=None, player=player, trainer=ids[0]))
            else:
                ids = self.doc_teams[(section, labels)]
                if len(ids) == 1:
                    variants.append(OrderedDict(player_starter=None, trainer=ids[0]))
                elif len(ids) == 3:
                    for st in starters:
                        want = C.RIVAL_STARTER[st]
                        tid = next(t for t in ids if want in {self.family[p["species"]] for p in trainers[t]["party"]})
                        variants.append(OrderedDict(player_starter=st, trainer=tid))
                else:
                    raise SystemExit(f"{bid}: {labels} in {section}: {ids}")
            t0 = trainers[variants[0]["trainer"]]
            rec = OrderedDict(id=bid, name=name, kind=kind, location=t0["location"], area=t0["area"])
            rec.update(flags)
            if nz:
                rec["nzsav"] = nz
            rec["variants"] = variants
            rec["_after"] = after
            out.append(rec)
        for b in out:
            for v in b["variants"]:
                t = trainers[v["trainer"]]
                t["is_boss"] = True
                v["max_level"] = t["max_level"]
                v["party_size"] = len(t["party"])
            b["level_cap"] = max(v["max_level"] for v in b["variants"])
        self.bosses = out
        return out

    def build_timeline(self):
        base = [(e["type"], e["id"]) for e in self.base_game["timeline"]]
        cut = base.index(("boss", "lance")) + 1
        tl = base[:cut] + list(C.KANTO)
        tl += [e for e in base[cut:] if e not in tl]
        if sorted(tl) != sorted(base):
            raise SystemExit(f"SGSS timeline: {sorted(set(tl) ^ set(base))}")
        for b in self.bosses:
            after = b.pop("_after", None)
            if not after:
                continue
            tl.insert(tl.index(after) + 1, ("boss", b["id"]))
        tl = [OrderedDict(type=t, id=i, order=(n + 1) * 10) for n, (t, i) in enumerate(tl)]
        order = {(e["type"], e["id"]): e["order"] for e in tl}
        for b in self.bosses:
            b["order"] = order[("boss", b["id"])]
            b.move_to_end("variants")
        self.bosses.sort(key=lambda b: b["order"])
        locs = []
        for l in self.locations:
            l = jcopy(l)
            l["order"] = order[("location", l["id"])]
            if l["id"] in C.LOCATION_REQUIRES:
                l["requires"] = list(C.LOCATION_REQUIRES[l["id"]])
            locs.append(l)
        self.locations_out = locs
        self.loc_req = {l["id"]: l["requires"] for l in locs}
        self.timeline = tl

    # ------------------------------------------------------------------ special encounters

    def special_rec(self, sid, typ, species, level, loc, area, req, notes, extra, source="Special Events.txt"):
        area = area or self.main_area(loc)
        if self.area_loc.get(area) != loc:
            raise SystemExit(f"special {sid}: area {area} is not in {loc}")
        rec = OrderedDict(id=sid, type=typ, name=self.special_name(typ, species), location=loc, area=area)
        if isinstance(species, list):
            rec["species_options"] = species
        else:
            rec["species"] = species
        rec["level"] = level
        rec["requires"] = list(OrderedDict.fromkeys(self.loc_req[loc] + (self.area_rec[area].get("requires") or []) + req))
        rec["notes"] = notes
        rec.update(extra)
        rec["source"] = {"doc": source}
        return rec

    def special_name(self, typ, species):
        if isinstance(species, list):
            return " / ".join(self.sp_by_id[s]["name"] for s in species)
        n = self.sp_by_id[species]["name"]
        return f"{n} Egg" if typ == "egg" else n

    def build_special(self):
        base = OrderedDict((s["id"], s) for s in self.rec("special_encounters"))
        out = []
        for sid, edit in C.KEEP_SPECIALS.items():
            if sid not in base:
                continue
            s = jcopy(base[sid])
            s["requires"] = no_natdex(s["requires"]) + [r for r in edit.get("add_requires", []) if r not in s["requires"]]
            for k, val in edit.items():
                if k != "add_requires":
                    s[k] = val
            if sid in ("lugia", "ho_oh") and s["level"] == 45:
                s["level"] = C.FIRST_LEGEND_LEVEL
                s["notes"] = (s.get("notes") or "") + " Sacred Gold and Storm Silver: the first of the two is Lv50 (Special Events.txt)."
            out.append(s)
        for sid, typ, species, level, loc, area, req, notes, extra in C.SPECIALS:
            out.append(self.special_rec(sid, typ, species, level, loc, area, req, notes, extra))
        roam, other = C.LATI[self.gid]
        out.append(OrderedDict(id=f"roamer_{roam}", type="roamer", name=self.sp_by_id[roam]["name"], location=None, area=None,
                               species=roam, level=35, requires=["flag:champion"],
                               notes="Roams Kanto once Steven appears at the Vermilion fan club, after you collect the Poké Doll "
                                     "(Special Events.txt: Latias, Latios).",
                               roam_locations=C.KANTO_ROAM, roam_areas=[self.main_area(l) for l in C.KANTO_ROAM], legendary=True,
                               source={"doc": "Special Events.txt"}))
        out.append(self.special_rec(other, "static", other, 40, "vermilion_city", "vermilion", ["flag:champion"],
                                    "Show Steven the caught roamer in Pewter, have the Enigma Crystal polished into the Soul Dew in "
                                    "Goldenrod, then read Vermilion's plaque (Special Events.txt: Latias, Latios). One chance.",
                                    {"legendary": True}))
        for item, species in C.FOSSILS.items():
            out.append(self.special_rec(f"fossil_{item}", "fossil", species, 20, "goldenrod_city", "goldenrod_bike_shop", [],
                                        "A man in Goldenrod's archaeological building (the old Bike Shop) gives one of each "
                                        "fossil; they are revived in Goldenrod (Item Locations.txt: Fossil Locations). Lv20 as "
                                        "HeartGold's revived fossils.", {"obtained_at": "goldenrod_city"}, "Item Locations.txt"))
        if "fossil_old_amber" in base:
            s = jcopy(base["fossil_old_amber"])
            s.update(location="goldenrod_city", area="goldenrod_bike_shop", requires=list(self.loc_req["goldenrod_city"]))
            s["notes"] = "The Old Amber is found as in HeartGold; revived in Goldenrod (Item Locations.txt: Fossil Locations)."
            out.append(s)
        lorder = {l["id"]: l["order"] for l in self.locations_out}
        out.sort(key=lambda s: lorder.get(s.get("location"), 0))
        self.special = out
        return out

    # ------------------------------------------------------------------ items

    def build_items(self):
        items = self.rec("items")
        for iid, (name, desc) in C.NEW_ITEMS.items():
            items.append(OrderedDict(id=iid, name=name, price=0, pocket="items", key_item=False, description=desc))
        self.items = items
        self.item_by_id = {i["id"]: i for i in items}
        return items

    def placement(self, item, method, loc, area, hint, extra, doc):
        area = area or self.main_area(loc)
        if self.area_loc.get(area) != loc:
            raise SystemExit(f"{doc}: {item}: area {area} is not in {loc}")
        rec = OrderedDict(item=item, quantity=None if method == "mart" else 1, method=method, location=loc, area=area)
        if method == "mart":
            rec["price"] = self.item_by_id[item]["price"]
        rec["requires"] = list(OrderedDict.fromkeys(self.area_requires(loc, area) + extra))
        rec["hint"] = hint
        rec["source"] = {"doc": doc}
        return rec

    def build_item_locations(self):
        out = [jcopy(x) for x in self.rec("item_locations")]
        for x in out:
            x["requires"] = no_natdex(x["requires"])
        # the location gates moved with the hack's requires (Sinjoh Ruins)
        for x in out:
            if x["location"] in C.LOCATION_REQUIRES:
                x["requires"] = list(C.LOCATION_REQUIRES[x["location"]])

        def apply(item, change, doc):
            nonlocal out
            mode = change[0]
            if mode == "only":
                out = [x for x in out if x["item"] != item]
            elif mode in ("remove", "remove_add"):
                out = [x for x in out if not (x["item"] == item and x["location"] in change[1])]
            elif mode == "remove_mart":
                out = [x for x in out if not (x["item"] == item and x["location"] in change[1] and x["method"] == "mart")]
            adds = change[2] if mode == "remove_add" else (change[1] if mode in ("only", "also") else [])
            for method, loc, area, hint, extra in adds:
                out.append(self.placement(item, method, loc, area, hint, extra, doc))

        for tm, change in C.TM_CHANGES.items():
            apply(tm, change, "Item Locations.txt (Technical Machine Locations)")
        for tm, coins in C.TM_COINS.items():
            for x in out:
                if x["item"] == tm and x["method"] == "game_corner":
                    x["coins"] = coins
        for key, change in C.ITEM_CHANGES.items():
            iid = self.names.it(key, "sgss_curated.ITEM_CHANGES")
            if iid:
                apply(iid, change, "Item Locations.txt")
        for key, (method, loc, area, hint, extra) in C.PLATES.items():
            iid = self.names.items.get(S.key(key))
            if not iid:  # HeartGold's item table has no Mind Plate (item 307)
                self.warnings.append(f"Special Events.txt (Plates): {key} is not in HeartGold's items; left out")
            else:
                out = [x for x in out if x["item"] != iid]
                out.append(self.placement(iid, method, loc, area, hint, extra, "Special Events.txt (Plates)"))
        self.check_tm_doc()
        lorder = {l["id"]: l["order"] for l in self.locations_out}
        out.sort(key=lambda x: lorder.get(x["location"], 0))
        self.item_locations = out
        return out

    def check_tm_doc(self):
        """Every TM line of Item Locations.txt names its move as HeartGold's machine does, and has a placement rule."""
        il = S.parse_item_locations(self.docs["Item Locations.txt"])
        for name, text, line in il["Technical Machine Locations"]:
            m = re.fullmatch(r"TM(\d\d) (.+)", name)
            tm, mv = f"tm{m.group(1)}", self.names.mv(m.group(2), f"Item Locations.txt:{line}")
            if self.machine_move.get(tm) != mv:
                self.doc_errors.append(f"Item Locations.txt:{line}: {tm} is {self.machine_move.get(tm)}, the doc says {m.group(2)}")
            if text.strip() != "No change." and tm not in C.TM_CHANGES:
                raise SystemExit(f"Item Locations.txt:{line}: {tm} changes ({text}) but sgss_curated.TM_CHANGES has no rule")

    # ------------------------------------------------------------------ obtainability and write

    def obtainable(self):
        got = set()
        for e in self.encounters:
            for m in e["methods"]:
                got |= {s["species"] for s in m["species"]}
        for s in self.special:
            if not s.get("event_only"):
                got |= set(s.get("species_options") or [s["species"]])
            got |= {p["species"] for p in s.get("pool") or []}
        got.add("phione")  # bred from Manaphy
        fams = {self.family[s] for s in got}
        return {s["id"] for s in self.species_out if s["family"] in fams}

    def write_whole(self):
        sp = jcopy(self.species_out)
        got = self.obtainable()
        for s in sp:
            s["obtainable"] = s["id"] in got
            s["version_exclusive"] = None  # Forum Post.txt:8: "all 493 are available in both"
        self.doc("species", OrderedDict(species=sp))
        self.doc("learnsets", OrderedDict(learnsets=self.learnsets))
        self.doc("encounters", OrderedDict(encounters=self.encounters))
        self.doc("trainers", OrderedDict(trainers=self.trainers))
        self.doc("bosses", OrderedDict(bosses=self.bosses))
        self.doc("locations", OrderedDict(regions=self.base["locations"]["regions"], locations=self.locations_out))
        self.doc("special_encounters", OrderedDict(special_encounters=self.special))
        self.doc("items", OrderedDict(items=self.items))
        self.doc("item_locations", OrderedDict(item_locations=self.item_locations))
        self.doc("tutors", OrderedDict((k, v) for k, v in self.base["tutors"].items() if k not in ("schema_version", "kind", "game")))

    def game_json(self, counts):
        src = self.lock["sacred_gold_storm_silver"]
        g = OrderedDict(schema_version=2, kind="game", game=self.gid, id=self.gid, name=self.title, status="preview")
        g["hack"] = OrderedDict(
            base=self.base_id, version=src["version"], url=URL,
            credits=f"Sacred Gold and Storm Silver by Drayano. Data from his documentation (v{src['version']}) and JD48096761's "
                    "trainer list, mirrored verbatim by zhenga8533's Sacred Gold and Storm Silver Wiki; base game data from "
                    "pret's pokeheartgold.")
        flags = jcopy(self.base_game["story_flags"])
        for f in flags:
            if f["id"] == "national_dex":
                f.pop("implies", None)
                f["description"] = ("The National Pokédex comes with the Pokédex (Forum Post.txt:8): swarms and the radio's "
                                    "Meridian and Pastoral Sounds are on from the start.")
        g["story_flags"] = flags
        g["timeline"] = self.timeline
        g["counts"] = counts
        g["notes"] = ("Wild tables are Pokemon Locations.txt's: Headbutt trees and the Safari Zone are HeartGold's (the doc "
                      "leaves them out), the Meridian and Pastoral Sounds (the Hoenn and Sinnoh Sounds) and swarms take "
                      "HeartGold's shares with the rest of the list scaled (approximate). In-game trades and the Game Corner's "
                      "Pokémon were changed but are not documented, so they are left out; the Covenant Orb, given after any "
                      "trade, is placed at HeartGold's first trade in Violet City. Arceus, the hack's goal, needs every other "
                      "species and all sixteen Plates and has no documented level, so it is not an encounter. Trainer natures "
                      "are not documented; IVs are HeartGold's. No Fairy type: that is mikelan98's separate patch "
                      "(Patching Guide.txt).")
        g["sources"] = [
            OrderedDict(id="sgss_docs", url=src["url"], commit=src["commit"],
                        role=f"authoritative: Drayano's v{src['version']} documentation and JD48096761's trainer list "
                             "(data/documentation/*.txt, sha256 in sources.lock.json)"),
            OrderedDict(id="pokeapi", url=self.lock["pokeapi"]["url"], commit=self.lock["pokeapi"]["commit"],
                        role="Black and White's move numbers (\"all Black and White upgrades to moves\")"),
            OrderedDict(id="nuzlocke_data", url=self.lock["nuzlocke_data"]["url"], commit=self.lock["nuzlocke_data"]["commit"],
                        role="cross-check only: nuzlocke.app's sssg boss ids (nzsav), boss teams, route species and stats"),
            *self.base_game["sources"],
        ]
        return g


def write_overlay(B, gid, base_gid, whole, game, res):
    out = B.OUT / "games" / gid
    if out.exists():
        shutil.rmtree(out)
    (out / "patches").mkdir(parents=True)
    r = res.resolve(base_gid)
    patches, ops = OrderedDict(), OrderedDict()
    for logical in PATCHABLE + SHARED:
        if logical not in whole:
            continue
        have = res.file(r, logical)
        if have is not None and _same(have, whole[logical], logical):
            continue
        patch = diff_patch(logical, have, whole[logical])
        if patch is None:
            continue
        B.dump(out / "patches" / f"{logical}.json", patch)
        patches[logical] = f"patches/{logical}.json"
        ops[logical] = "replace" if "replace" in patch else "upsert"
    game["patches"] = patches
    B.dump(out / "game.json", game)
    print(f"{gid}: patches " + ", ".join(f"{k}={v}" for k, v in ops.items()))


def build(B, offline=True):
    builds = []
    for gid, (base_gid, title) in GAMES.items():
        b = Build(B, gid, offline)
        b.prepare()
        b.build_moves()
        whole = {}
        for variant in ("complete", "classic"):
            b.build_species(variant)
            b.build_learnsets(variant)
            if variant == "complete":
                b.build_encounters()
                b.build_trainers()
                b.build_bosses()
                b.build_timeline()
                b.build_special()
                b.build_items()
                b.build_item_locations()
            b.write_whole()
            whole[variant] = {k: jcopy(v) for k, v in b.files.items()}
        b.names.check()
        main = whole["complete"]
        counts = OrderedDict(species=len(main["species"]["species"]), locations=len(main["locations"]["locations"]),
                             encounter_tables=len(main["encounters"]["encounters"]),
                             special_encounters=len(main["special_encounters"]["special_encounters"]),
                             items=len(main["items"]["items"]), item_locations=len(main["item_locations"]["item_locations"]),
                             trainers=len(main["trainers"]["trainers"]), bosses=len(main["bosses"]["bosses"]),
                             tutors=len(main["tutors"]["tutors"]))
        res = O.Resolver(B.OUT)
        g = b.game_json(counts)
        base_game = res.resolve(base_gid).game
        own = OrderedDict((k, g[k]) for k in ("schema_version", "kind", "game", "id", "name", "status", "hack"))
        for k in ("story_flags", "timeline", "counts", "notes", "sources"):
            if base_game.get(k) != g[k]:
                own[k] = _merge_diff(base_game[k], g[k]) if isinstance(g[k], dict) else g[k]
        write_overlay(B, gid, base_gid, main, own, res)
        cl_id = f"{gid}_classic"
        cg = OrderedDict(schema_version=2, kind="game", game=cl_id, id=cl_id, name=f"{title} (Classic)", status="preview",
                         hack=OrderedDict(base=gid, notes="The Classic patch: every change but those made directly to Pokémon "
                                                          "(stats, types, abilities, TM compatibility, level-up moves; "
                                                          "Patching Guide.txt). Evolutions change in both."))
        cl = {k: v for k, v in whole["classic"].items() if k in ("species", "learnsets")}
        write_overlay(B, cl_id, gid, cl, cg, O.Resolver(B.OUT))
        print(f"{gid}: {', '.join(f'{k}={v}' for k, v in counts.items())}; {len(b.new_trainers)} trainers added, "
              f"{len(b.kept_trainers)} HeartGold trainers the docs do not list kept; {len(b.bw_changes)} moves take Black "
              f"and White's numbers; wild areas the doc does not cover: {len(b.uncovered)}")
        builds.append(b)
    b = builds[0]
    if b.doc_errors:
        print(f"sacred_gold: {len(b.doc_errors)} documentation inconsistencies (kept as the docs say):")
        for e in b.doc_errors:
            print("  doc:", e)
    for w in b.warnings:
        print("  warning:", w)
    return builds
