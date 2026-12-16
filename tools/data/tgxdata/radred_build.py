"""Builds Radical Red (Normal) and its Hardcore variant as overlays on FireRed.

Radical Red has no source tree. The build reads the dex's data.js (tgxdata/radred.py), keeps
FireRed's places where the hack kept the map, and writes whole files that
``hack_build.diff_patch`` turns into patches over FireRed (docs/multi-gen.md):

- types: Gen 6's chart with Fairy, checked against the dex's own matchup table;
- moves, abilities, items: the expansion's records (as the Emerald hacks have them) where the hack
  kept the move, with the dex's numbers (power, accuracy, PP, type, split, priority), plus the
  hack's own moves, abilities and items;
- species: every Pokédex entry and form the dex lists (in-battle forms left out), with the dex's
  stats, types, abilities, evolutions and wild held items, the ROM's catch rates and gender ratios,
  and the expansion's growth rates, egg data and sprites (the hack's own forms use their base
  form's sprite);
- learnsets, TMs and tutors from the dex, cross-checked against the community wiki;
- places, wild tables, raid dens, gifts, statics, trades, items and tutors from the dex's areas,
  each gated on the level-cap stage at which it opens;
- every trainer with its Normal and Hardcore teams, bosses with the enforced level caps.

The Hardcore variant differs only in trainers and bosses (teams and caps).
"""

import json
import re
import shutil
import unicodedata
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

from . import overlay as O
from . import radred as R
from . import radred_curated as C
from . import radred_xcheck as X
from . import typechart
from .expansion import BATTLE_ONLY
from .hack_build import diff_patch, _merge_diff, _same

GAME, HARDCORE = "radical_red", "radical_red_hardcore"
BASE = "firered"
EXPANSION = ("emerald_imperium", "inclement_emerald")  # their resolved records: ids, flags, sprites
PATCHABLE = ["species", "learnsets", "tutors", "locations", "encounters", "special_encounters", "items", "item_locations",
             "trainers", "bosses"]
SHARED = ["types", "moves", "abilities", "machines", "sets"]
STATS = ("hp", "atk", "def", "spe", "spa", "spd")  # the dex's (and the ROM's) order
SLOT_RATES = {
    "land": [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
    "surf": [60, 30, 5, 4, 1],
    "rock_smash": [60, 30, 5, 4, 1],
    "old_rod": [70, 30],
    "good_rod": [60, 20, 20],
    "super_rod": [40, 40, 15, 4, 1],
}
WILD_KEYS = {"wild-surf": "surf", "wild-smash": "rock_smash", "wild-oldRod": "old_rod", "wild-goodRod": "good_rod",
             "wild-superRod": "super_rod"}
METHOD_GATE = {"surf": ["field_move:surf"], "rock_smash": ["field_move:rock_smash"], "old_rod": ["item:old_rod"],
               "good_rod": ["item:good_rod"], "super_rod": ["item:super_rod"], "land": [], "raid": []}
RELATIVE = {101: -2, 102: -1, 103: 0, 104: -3}  # ROM: levels 101-104 are relative to the player's highest level
STARS = ["raid1", "raid2", "raid3", "raid4", "raid5", "raid6"]


def key(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", s.lower())


def snake(s):
    s = unicodedata.normalize("NFKD", s.replace("♀", " f").replace("♂", " m"))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[’'.:%]", "", s)
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def mode(xs):
    return Counter(xs).most_common(1)[0][0] if xs else 0


class Build:
    def __init__(self, B, offline=True):
        self.B = B
        self.d = R.dex(offline)
        self.rom = R.rom_extract(offline)
        self.lock = json.loads(R.LOCK.read_text())
        self.src = self.lock["radical_red"]
        res = O.Resolver(B.OUT)
        r = res.resolve(BASE)
        self.base_game = r.game
        self.base = {k: res.file(r, k) for k in PATCHABLE + SHARED}
        self.exp = {}
        for g in EXPANSION:
            rg = res.resolve(g)
            for k in ("species", "moves", "abilities", "items", "types", "learnsets"):
                self.exp.setdefault(k, []).append(res.file(rg, k))
        self.files = {}
        self.warnings = []
        self.caps = [v["cap"] for v in sorted(self.d["caps"].values(), key=lambda c: c["ID"])]
        self.cap_names = [n for n, v in sorted(self.d["caps"].items(), key=lambda kv: kv[1]["ID"])]
        if [m[0] for m in C.MILESTONES] != self.cap_names:
            raise SystemExit(f"the dex's level-cap milestones changed: {self.cap_names}")

    def doc(self, logical, body, game=GAME):
        base = self.base[logical]
        h = OrderedDict((k, base[k]) for k in ("schema_version", "kind") if k in base)
        h["schema_version"] = 2
        if "game" in base:
            h["game"] = game
        h.update(body)
        self.files[logical] = h
        return h

    # ------------------------------------------------------------------ names

    def exp_records(self, kind):
        out = OrderedDict()
        for f in self.exp[kind]:
            for x in f[kind]:
                out.setdefault(x["id"], x)
        return out

    def name_index(self, recs):
        idx = {}
        for r in recs.values():
            idx.setdefault(key(r["name"]), r["id"])
            idx.setdefault(key(r["id"]), r["id"])
        return idx

    # ------------------------------------------------------------------ types

    def build_types(self):
        exp = self.exp["types"][0]
        order = [t["id"] for t in exp["types"]]
        g6 = typechart.chart("gen6_plus")
        # The dex's matchup rows: one per attacking type, by defending type id; 0 normal, 5 half, 20 double, 1 none.
        dex_types = {t["ID"]: t["name"].lower() for t in self.d["types"].values()}
        code = {0: 1.0, 5: 0.5, 20: 2.0, 1: 0.0}
        for t in self.d["types"].values():
            a = t["name"].lower()
            for i, v in enumerate(t["matchup"]):
                if i in dex_types and dex_types[i] in g6 and g6[a][dex_types[i]] != code[v]:
                    raise SystemExit(f"type chart: the dex has {a} -> {dex_types[i]} x{code[v]}, Gen 6 has x{g6[a][dex_types[i]]}")
        self.type_ids = dex_types
        body = OrderedDict((k, v) for k, v in exp.items() if k not in ("schema_version", "kind", "game"))
        body["chart"] = OrderedDict((a, OrderedDict((d, float(g6[a][d])) for d in order)) for a in order)
        self.doc("types", body)

    # ------------------------------------------------------------------ moves

    def build_moves(self):
        exp = self.exp_records("moves")
        idx = self.name_index(exp)
        out, self.move_id = [], {}
        splits = {0: "physical", 1: "special", 2: "status"}
        for i, m in sorted(self.d["moves"].items()):
            name = m["name"]
            if name == "Placeholder" or i >= 848:  # 848-900 Z-Moves, 901+ Max Moves: never learned or used
                continue
            mid = C.MOVE_ALIASES.get(name) or idx.get(key(name))
            e = exp.get(mid) if mid else None
            if e is None:
                mid = snake(name)
            self.move_id[i] = mid
            rec = OrderedDict(id=mid, num=i, name=e["name"] if e else name, type=self.type_ids.get(m["type"]) or e["type"],  # Struggle: typeless (9)
                              category=splits[m["split"]], power=m["power"], accuracy=m["accuracy"], pp=m["pp"],
                              priority=m["priority"] - 256 if m["priority"] > 127 else m["priority"])
            rec["target"] = e["target"] if e else "selected"
            if e and e.get("effect"):
                rec["effect"] = e["effect"]
            rec["effect_chance"] = m["secondaryEffectChance"]
            rec["flags"] = e.get("flags", []) if e else []
            rec["description"] = m["description"]
            if e is None:
                rec["notes"] = "One of the hack's own moves."
            out.append(rec)
        dupes = [k for k, v in Counter(r["id"] for r in out).items() if v > 1]
        if dupes:
            raise SystemExit(f"moves: two dex moves map to one id: {dupes}")
        self.moves = out
        self.move_rec = {m["id"]: m for m in out}
        body = OrderedDict((k, v) for k, v in self.base["moves"].items() if k not in ("schema_version", "kind", "game", "moves"))
        body["moves"] = out
        self.doc("moves", body)

    def mv(self, i):
        return self.move_id.get(i)

    # ------------------------------------------------------------------ abilities

    def build_abilities(self):
        exp = self.exp_records("abilities")
        idx = self.name_index(exp)
        out, self.ability_id = [], {}
        # One dex ability can carry several names that work the same in this hack (Solid Rock, Filter and
        # Prism Armor); a species names one of them by index, so each name is its own record.
        seen = set()
        for i, a in sorted(self.d["abilities"].items()):
            for j, name in enumerate(a["names"]):
                aid = C.ABILITY_ALIASES.get(name) or idx.get(key(name))
                e = exp.get(aid) if aid else None
                if e is None:
                    aid = snake(name)
                self.ability_id[(i, j)] = aid
                if aid in seen:
                    continue
                seen.add(aid)
                rec = OrderedDict(id=aid, num=i, name=e["name"] if e else name, description=a["description"])
                if j:
                    rec["description"] = f"{a['description']} The same ability as {a['names'][0]} in this hack."
                out.append(rec)
        self.abilities = out
        body = OrderedDict((k, v) for k, v in self.base["abilities"].items() if k not in ("schema_version", "kind", "game", "abilities"))
        body["abilities"] = out
        self.doc("abilities", body)

    # ------------------------------------------------------------------ items

    def build_items(self):
        exp = self.exp_records("items")
        idx = self.name_index(exp)
        out, self.item_id = [], {}
        seen = set()
        for i, it in sorted(self.d["items"].items()):
            name = it["name"]
            if name.startswith("-") or name.startswith("Free Space") or name in ("Medicine", "Stat Scanner", "Locater", "Poke Rider"):
                continue
            iid = C.ITEM_ALIASES.get(name) or idx.get(key(name))
            e = exp.get(iid) if iid else None
            if e is None:
                iid = snake(name)
            self.item_id[i] = iid
            if iid in seen:
                continue
            seen.add(iid)
            if e:
                rec = OrderedDict(e)
                rec["description"] = it["description"]
            else:
                rec = OrderedDict(id=iid, num=i, name=name, price=0, pocket="items", key_item=False, description=it["description"])
            out.append(rec)
        # TMs and HMs as the hack numbers them (machines.json), and the key items the gates name
        have = {r["id"] for r in out}
        for m in self.machines:
            if m["item"] in have:
                for r in out:
                    if r["id"] == m["item"]:
                        r["machine"] = OrderedDict(kind=m["kind"], number=m["number"], move=m["move"])
                continue
            e = exp.get(m["item"])
            rec = OrderedDict(e) if e else OrderedDict(id=m["item"], name=m["item"].upper(), price=0, pocket="tm_case", key_item=False)
            rec["machine"] = OrderedDict(kind=m["kind"], number=m["number"], move=m["move"])
            rec["description"] = self.move_rec[m["move"]]["description"]
            out.append(rec)
            have.add(m["item"])
        for iid in ("old_rod", "good_rod", "super_rod", "poke_flute", "z_ring", "bicycle"):
            if iid not in have:
                e = exp.get(iid)
                if e is None:
                    raise SystemExit(f"items: no record for {iid}")
                out.append(OrderedDict(e))
                have.add(iid)
        self.items = out
        self.item_ids = have
        self.doc("items", OrderedDict(items=out))

    def it(self, i):
        return self.item_id.get(i) if i else None

    # ------------------------------------------------------------------ machines

    def build_machines(self):
        out = []
        for i, mv in sorted(self.d["tmMoves"].items()):
            mv = int(mv)
            if not mv:
                continue  # TM107, TM118 and HM08: in no place (the official TM table: "CANNOT BE FOUND")
            kind, num = ("tm", i + 1) if i < 120 else ("hm", i - 119)
            item = f"{kind}{num:02d}" if kind == "hm" or num < 100 else f"tm{num}"
            out.append(OrderedDict(item=item, kind=kind, number=num, move=self.mv(mv)))
        self.machines = out
        self.tm_item = {i: (f"tm{i + 1:02d}" if i + 1 < 100 else f"tm{i + 1}") if i < 120 else f"hm{i - 119:02d}"
                        for i, mv in self.d["tmMoves"].items() if int(mv)}
        body = OrderedDict((k, v) for k, v in self.base["machines"].items() if k not in ("schema_version", "kind", "game", "machines"))
        body["machines"] = out
        self.doc("machines", body)

    # ------------------------------------------------------------------ species

    def species_ids(self):
        """{dex species ID: species id or None (left out)}, plus the fallback of each left-out form."""
        exp = self.exp_records("species")
        self.exp_species = exp
        sid, dropped = {}, {}
        for i, s in self.d["species"].items():
            k = s["key"]
            if k in C.SPECIES_ALIASES:
                sid[i] = C.SPECIES_ALIASES[k]
                continue
            n = snake(k)
            if k in C.DROP_SPECIES or (n not in exp and BATTLE_ONLY.search(n.upper())):
                dropped[i] = n
                continue
            sid[i] = n
        for i, n in dropped.items():
            parts = n.split("_")
            while parts and "_".join(parts) not in set(sid.values()):
                parts.pop()
            sid[i] = None
            self.fallback[i] = "_".join(parts) if parts else None
        return sid

    def sp(self, i):
        """The species id for a dex species ID; a left-out form becomes its base form."""
        if not i:
            return None
        s = self.sid.get(i)
        return s if s else self.fallback.get(i)

    def build_species(self):
        self.fallback = {}
        self.sid = self.species_ids()
        rom = {s["id"]: s for s in self.rom["species"]}
        exp = self.exp_species
        out, self.dex_of = [], {}
        egg_names = {i: snake(n) for i, n in self.d["eggGroups"].items()}
        egg_names.update({k: v for k, v in {i: {"human_like": "human_like", "water_1": "water_1"}.get(n, n)
                                             for i, n in egg_names.items()}.items()})
        emitted = {}
        for i, s in sorted(self.d["species"].items()):
            sid = self.sid.get(i)
            if not sid:
                continue
            if sid in emitted:
                # a cosmetic form under the same name (Unown's letters, Burmy's cloaks, a female form): one entry,
                # with every form's evolutions (Burmy's cloaks evolve into different Wormadam)
                have = {e["to"] for e in emitted[sid]["evolutions"]}
                emitted[sid]["evolutions"] += [e for e in self.evolutions(s) if e["to"] not in have]
                continue
            base_id = sid[: -len("_sevii")] if sid.endswith("_sevii") else sid
            e = exp.get(sid) or exp.get(base_id)
            rec = OrderedDict()
            rec["id"] = sid
            rec["dex"] = s["dexID"]
            if exp.get(sid):
                rec["name"] = exp[sid]["name"]
            elif e:
                rec["name"] = f"{e['name']} (Sevii)" if sid.endswith("_sevii") else s["name"]
            else:
                rec["name"] = s["name"]
            types = [self.type_ids[t] for t in s["type"]]
            rec["types"] = [t for j, t in enumerate(types) if t not in types[:j]]
            rec["base_stats"] = OrderedDict((k, s["stats"][STATS.index(k)]) for k in ("hp", "atk", "def", "spa", "spd", "spe"))
            hidden, a1, a2 = (tuple(a) for a in s["abilities"])
            abil = [self.ability_id[a] for a in (a1, a2, hidden) if a[0]]
            rec["abilities"] = [a for j, a in enumerate(abil) if a not in abil[:j]]
            r = rom.get(i)
            rec["growth_rate"] = e["growth_rate"] if e else "medium_fast"
            rec["catch_rate"] = r["catchRate"] if r else (e["catch_rate"] if e else 45)
            rec["base_exp"] = e["base_exp"] if e else 0
            rec["ev_yield"] = e["ev_yield"] if e else {}
            g = r["genderRatio"] if r else (e["gender_ratio_byte"] if e else 127)
            rec["female_percent"] = None if g == 255 else 0.0 if g == 0 else 100.0 if g == 254 else round((g + 1) * 100 / 256, 1)
            rec["gender_ratio_byte"] = g
            rec["egg_groups"] = list(OrderedDict.fromkeys(egg_names[x] for x in s.get("eggGroup", []) if x))
            rec["egg_cycles"] = e["egg_cycles"] if e else 20
            rec["base_friendship"] = e["base_friendship"] if e else 50
            rec["safari_flee_rate"] = 0
            common, rare = (self.it(x) for x in (s.get("items") or [0, 0]))
            rec["held_items"] = OrderedDict((k, v) for k, v in (("common", common), ("rare", rare)) if v)
            rec["evolutions"] = self.evolutions(s)
            rec["evolves_from"] = None
            rec["family"] = None
            rec["version_exclusive"] = None
            rec["obtainable"] = True
            rec["pokemondb_url"] = e.get("pokemondb_url") if e else None
            rec["sprites"] = e["sprites"] if e and e.get("sprites") else {}  # Chillet: no art to reuse
            notes = []
            if not exp.get(sid) and e:
                notes.append(f"One of the hack's own forms; shown with {e['name']}'s sprite.")
            if not e:
                notes.append("One of the hack's own Pokémon; growth rate, egg cycles and EV yield are not in the sources, so they are left at defaults.")
            if notes:
                rec["notes"] = " ".join(notes)
            out.append(rec)
            emitted[sid] = rec
            self.dex_of[sid] = i
        by_id = {s["id"]: s for s in out}
        for s in out:
            for ev in s["evolutions"]:
                if ev["to"] in by_id and by_id[ev["to"]]["evolves_from"] is None:
                    by_id[ev["to"]]["evolves_from"] = s["id"]
        for s in out:
            root = s
            seen = set()
            while root["evolves_from"] and root["evolves_from"] not in seen:
                seen.add(root["id"])
                root = by_id[root["evolves_from"]]
            s["family"] = root["id"]
        self.species = out
        self.sp_rec = by_id

    def evolutions(self, s):
        out = []
        for method, param, target, extra in s.get("evolutions", []):
            to = self.sid.get(target)
            if not to or method == 254:  # 254: held-item forms (Megas, plates, masks), not evolutions
                continue
            ev = OrderedDict(to=to)
            if method in (1, 2, 3):
                ev["method"] = "friendship"
                if method != 1:
                    ev["condition"] = "day" if method == 2 else "night"
            elif method == 7:
                ev["method"] = "item"
                ev["item"] = self.it(param)
                if param == 101:  # the dex: the Dawn Stone evolution is by gender (254 female)
                    ev["condition"] = "female" if extra == 254 else "male"
            elif method == 17:
                ev["method"] = "friendship"
                ev["condition"] = f"knows_type_{self.type_ids[param]}"
            elif method == 26:
                ev["method"] = "level"
                ev["condition"] = f"knows_{self.mv(param)}"
            elif method == 27:
                ev["method"] = "level"
                ev["condition"] = f"party_{self.sp(param)}"
            else:
                ev["method"] = "level"
                ev["level"] = param
                cond = {8: "atk_gt_def", 9: "atk_eq_def", 10: "atk_lt_def", 11: "personality_silcoon", 12: "personality_cascoon",
                        14: "shedinja_spare_slot_and_ball", 16: "rain", 20: "male", 21: "female", 22: "night", 23: "day",
                        30: "nature_amped", 31: "nature_low_key"}.get(method)
                if method == 18:
                    cond = "dark_type_in_party" if self.type_ids[extra] == "dark" else f"type_in_party_{self.type_ids[extra]}"
                if method == 28:
                    cond = {1041: "day", 5144: "night"}.get(extra, "dusk")
                if cond:
                    ev["condition"] = cond
                elif method not in (4, 13):
                    raise SystemExit(f"{s['key']}: unknown evolution method {method}")
            out.append(ev)
        return out

    # ------------------------------------------------------------------ learnsets

    def build_learnsets(self):
        tutors = {i: int(m) for i, m in self.d["tutorMoves"].items() if int(m)}
        out = OrderedDict()
        for s in self.species:
            ds = self.d["species"][self.dex_of[s["id"]]]
            ls = OrderedDict()
            ls["level_up"] = [[lv, self.mv(m)] for m, lv in ds.get("levelupMoves", []) if self.mv(m)]
            ls["machines"] = [self.tm_item[i] for i in ds.get("tmMoves", []) if i in self.tm_item]
            ls["tutor"] = list(OrderedDict.fromkeys(self.mv(tutors[i]) for i in ds.get("tutorMoves", []) if i in tutors))
            ls["egg"] = list(OrderedDict.fromkeys(self.mv(m) for m in ds.get("eggMoves", []) if self.mv(m)))
            out[s["id"]] = ls
        self.learnsets = out
        self.doc("learnsets", OrderedDict(learnsets=out))

    # ------------------------------------------------------------------ places

    def area_phase(self, a):
        return min((int(p) for k, v in a.items() if k != "name" and k != "item-cheat" for p in v), default=None)

    def build_locations(self):
        base_locs = OrderedDict((l["id"], l) for l in self.base["locations"]["locations"])
        base_areas = {a["id"]: (l["id"], a) for l in base_locs.values() for a in l["areas"]}
        self.loc_phase, self.area_phase_of, first_idx = {}, {}, {}
        unknown = [a["name"] for a in self.d["areas"] if a["name"] not in C.AREAS]
        if unknown:
            raise SystemExit(f"dex areas with no place: {unknown}")
        for n, a in enumerate(self.d["areas"]):
            loc, area = C.AREAS[a["name"]]
            ph = self.area_phase(a)
            if ph is None:
                continue
            self.area_phase_of[area] = min(ph, self.area_phase_of.get(area, 99))
            if ph < self.loc_phase.get(loc, 99):
                self.loc_phase[loc] = ph
                first_idx[loc] = n
            elif ph == self.loc_phase.get(loc):
                first_idx[loc] = min(first_idx[loc], n)
        locs = []
        used_areas = defaultdict(list)
        for name, (loc, area) in C.AREAS.items():
            if area not in used_areas[loc]:
                used_areas[loc].append(area)
        for loc in sorted(self.loc_phase, key=lambda l: (self.loc_phase[l], first_idx[l])):
            ph = self.loc_phase[loc]
            if loc in base_locs:
                b = base_locs[loc]
                rec = OrderedDict(b)
                areas = [OrderedDict(a) for a in b["areas"] if a["id"] not in C.DROP_AREAS]
                have = {a["id"] for a in areas}
                for aid in used_areas[loc]:
                    if aid not in have:
                        if aid in base_areas:
                            areas.append(OrderedDict(base_areas[aid][1]))
                        else:
                            areas.append(OrderedDict(id=aid, name=C.NEW_AREAS[aid]))
                        have.add(aid)
                keep = [g for g in b["requires"] if g in C.KEEP_GATES]
            else:
                n = C.NEW_LOCATIONS[loc]
                rec = OrderedDict(id=loc, name=n["name"], region=n["region"], kind=n["kind"])
                areas = []
                for aid in n["areas"]:
                    if aid in base_areas:
                        areas.append(OrderedDict(base_areas[aid][1]))
                    else:
                        areas.append(OrderedDict(id=aid, name=C.NEW_AREAS[aid]))
                keep = ["field_move:surf"] if n["kind"] == "sea" else []
            if rec.get("region", "").startswith("sevii"):
                rec["region"] = "sevii_1_3"
            rec["requires"] = list(OrderedDict.fromkeys(C.phase_gate(ph) + keep))
            rec["postgame"] = ph >= 17
            for a in areas:
                a.pop("has_wild_encounters", None)
                aph = self.area_phase_of.get(a["id"])
                if aph is not None and aph > ph:
                    a["requires"] = C.phase_gate(aph)
                else:
                    a.pop("requires", None)
            rec["areas"] = areas
            locs.append(rec)
        missing = [l for l in base_locs if l not in self.loc_phase and l not in C.DROP_LOCATIONS]
        if missing:
            self.warnings.append(f"FireRed places with no content in the hack, left out: {missing}")
        self.locations = locs
        self.loc_by_id = {l["id"]: l for l in locs}
        self.area_loc = {a["id"]: l["id"] for l in locs for a in l["areas"]}

    # ------------------------------------------------------------------ encounters

    def table(self, method, slots, rates):
        sp = OrderedDict()
        for (s, lo, hi), r in zip(slots, rates):
            sid = self.sp(s)
            if not sid:
                continue
            x = sp.setdefault(sid, dict(rate=0, min_level=lo, max_level=hi))
            x["rate"] += r
            x["min_level"] = min(x["min_level"], lo)
            x["max_level"] = max(x["max_level"], hi)
        total = sum(x["rate"] for x in sp.values())
        if total != 100:
            raise SystemExit(f"{method}: rates sum to {total}")
        return [OrderedDict(species=k, rate=v["rate"], min_level=v["min_level"], max_level=v["max_level"])
                for k, v in sorted(sp.items(), key=lambda kv: -kv[1]["rate"])]

    def build_encounters(self):
        self.sheet_tables = {}
        X.wild(self.d, collect=self.sheet_tables)
        self.method_phase = {}
        for a in self.d["areas"]:
            for k, v in a.items():
                if k.startswith("wild-"):
                    self.method_phase[k] = min(self.method_phase.get(k, 99), *map(int, v))
        out = []
        by_area = OrderedDict()
        for a in self.d["areas"]:
            loc, area = C.AREAS[a["name"]]
            methods = []
            lph = self.loc_phase.get(loc, 0)
            aph = self.area_phase_of.get(area, lph)

            def gate(method, ph):
                g = list(METHOD_GATE[method])
                if ph > max(aph, lph):
                    g += C.phase_gate(ph)
                return g

            day, night = a.get("wild-day"), a.get("wild-night")
            if day or night:
                (dph, dslots), = day.items()
                (nph, nslots), = night.items()
                if dph != nph:
                    raise SystemExit(f"{a['name']}: day and night tables open at different stages")
                td, tn = self.table("land", dslots, SLOT_RATES["land"]), self.table("land", nslots, SLOT_RATES["land"])
                if td == tn:
                    methods.append(OrderedDict(method="land", requires=gate("land", int(dph)), species=td))
                else:
                    methods.append(OrderedDict(method="land", conditions=["time:day"], requires=gate("land", int(dph)), species=td))
                    methods.append(OrderedDict(method="land", conditions=["time:night"], requires=gate("land", int(nph)), species=tn))
            for k, method in WILD_KEYS.items():
                if k in a:
                    (ph, slots), = a[k].items()
                    methods.append(OrderedDict(method=method, requires=gate(method, int(ph)),
                                               species=self.table(method, slots, SLOT_RATES[method])))
            sheet = {k: v for (an, k), v in self.sheet_tables.items() if an == a["name"]}
            if sheet.get("wild-day") is not None and sheet.get("wild-day") == sheet.get("wild-night"):
                sheet["wild-land"] = sheet.pop("wild-day")
                del sheet["wild-night"]
            for k, slots in sheet.items():
                method = WILD_KEYS.get(k, "land")
                # The dex has no phase for these: the place's own, or the first one any table of this kind opens at.
                ph = max(aph, lph, self.method_phase.get(k, 0))
                m = OrderedDict(method=method)
                if k in ("wild-day", "wild-night"):
                    m["conditions"] = ["time:day" if k == "wild-day" else "time:night"]
                m["requires"] = gate(method, ph)
                m["species"] = self.table(method, [(sid, lo, hi) for _, sid, lo, hi in slots], [r for r, _, _, _ in slots])
                m["notes"] = ("From the official location documents; the Radical Red Pokédex has no table here, so when it "
                              "opens is inferred.")
                if (a["name"], k) in C.SHEET_TABLE_DOUBTS:
                    m["notes"] += " " + C.SHEET_TABLE_DOUBTS[(a["name"], k)]
                    m["approximate"] = True
                methods.append(m)
            raids = [(s, k, int(ph)) for k in STARS if k in a for ph, dens in a[k].items() for s, _ in dens]
            if raids:
                ph = min(p for _, _, p in raids)
                sp = list(OrderedDict.fromkeys(self.sp(s) for s, _, _ in raids if self.sp(s)))
                rates = [100 // len(sp) + (1 if j < 100 % len(sp) else 0) for j in range(len(sp))]
                stars = sorted({int(k[-1]) for _, k, _ in raids})
                lvl = self.caps[ph][0]
                methods.append(OrderedDict(
                    method="raid", requires=gate("raid", ph),
                    species=[OrderedDict(species=s, rate=r, min_level=lvl, max_level=lvl) for s, r in zip(sp, rates)],
                    notes=f"Raid den ({', '.join(f'{n}★' for n in stars)}). Which Pokémon appears changes every hour, and "
                          "the stars on offer grow with your badges; levels follow the stars. Shown at the level cap with equal "
                          "chances.",
                    approximate=True))
            if methods:
                if area in by_area:
                    by_area[area]["methods"] += methods
                else:
                    rec = OrderedDict(area=area, location=loc, variant="default", requires=[], methods=methods)
                    by_area[area] = rec
        for area, rec in by_area.items():
            ms = rec["methods"]
            seen = Counter((m["method"], tuple(m.get("conditions", []))) for m in ms)
            if any(v > 1 for v in seen.values()):
                raise SystemExit(f"{area}: two tables for one method")
            out.append(rec)
        self.encounters = out
        enc = defaultdict(list)
        for e in out:
            enc[e["location"]].append(e["area"])
        for l in self.locations:
            l["encounter_areas"] = [a["id"] for a in l["areas"] if a["id"] in enc[l["id"]]]

    # ------------------------------------------------------------------ specials

    def special_place(self, area_name):
        loc, area = C.AREAS[area_name]
        return loc, area

    def build_special(self):
        areas = {}
        for a in self.d["areas"]:
            areas.setdefault(a["name"], []).append(a)
        out = []
        for spec in C.SPECIALS:
            a = next(x for x in areas[spec["area"]] if spec["kind"] in x)
            entries = a[spec["kind"]]
            if "phase" in spec:
                ph = spec["phase"]
                mons = entries[ph] if ph in entries else entries[str(ph)]
            else:
                (ph, mons), = entries.items()
            ph = int(ph)
            loc, area = self.special_place(spec["area"])
            ids = list(OrderedDict.fromkeys(self.sp(m) for m in mons if self.sp(m)))
            rec = OrderedDict(id=spec["id"], type=spec["type"], name=spec["name"], location=loc, area=area)
            if spec.get("species"):
                rec["species"] = spec["species"]
            elif len(ids) == 1:
                rec["species"] = ids[0]
            else:
                rec["species_options"] = ids
            rec["level"] = spec.get("level")
            if spec.get("choice_group"):
                rec["choice_group"] = spec["choice_group"]
            if spec.get("cost"):
                rec["cost"] = spec["cost"]
            rec["requires"] = list(OrderedDict.fromkeys(C.phase_gate(ph) + spec.get("extra", [])))
            if spec.get("notes"):
                rec["notes"] = spec["notes"]
            if spec["type"] == "roamer":
                rec["location"], rec["area"] = "route_22", "route22"
            rec["source"] = {"doc": f"dex {spec['kind']} ({spec['area']}); official sheet Pokémon Locations & Raid Dens v4.1"}
            out.append(rec)
        names = {self.d["species"][i]["key"]: i for i in self.d["species"]}
        for t in C.TRADES:
            a = next(x for x in areas[t["area"]] if "fixed-trade" in x)
            (ph, mons), = a["fixed-trade"].items()
            got = self.sp(mons[0])
            want = self.sp(names[t["species"]])
            if got != want:
                raise SystemExit(f"trade at {t['area']}: the dex gives {got}, the official sheet {want}")
            loc, area = self.special_place(t["area"])
            rec = OrderedDict(id=f"trade_{got}", type="trade", name=f"Trade: {self.sp_rec[got]['name']}", location=loc, area=area,
                              species=got, level=None)
            if t["requested"]:
                rec["requested_species"] = self.sp(names[t["requested"]])
            rec["requires"] = C.phase_gate(int(ph))
            if t.get("notes"):
                rec["notes"] = t["notes"]
            rec["source"] = {"doc": f"dex fixed-trade ({t['area']}); official sheet Trades tab"}
            out.append(rec)
        self.special = out

    # ------------------------------------------------------------------ items and tutors

    def build_item_locations(self):
        out = []
        for a in self.d["areas"]:
            loc, area = C.AREAS[a["name"]]
            for k, method in (("item-standard", "item_ball"), ("item-hidden", "hidden"), ("item-shop", "mart")):
                for ph, items in a.get(k, {}).items():
                    req = C.phase_gate(int(ph))
                    if self.loc_phase.get(loc, 0) >= int(ph):
                        req = list(self.loc_by_id[loc]["requires"])
                    for i in items:
                        iid = self.it(i)
                        if not iid:
                            continue
                        rec = OrderedDict(item=iid, quantity=None if method == "mart" else 1, method=method, location=loc, area=area,
                                          requires=list(req))
                        if method == "item_ball":
                            rec["hint"] = "On the ground or from a person here"
                        out.append(rec)
        self.item_locations = out

    def build_tutors(self):
        tutors = {i: int(m) for i, m in self.d["tutorMoves"].items() if int(m)}
        out, seen = [], set()
        for a in self.d["areas"]:
            loc, area = C.AREAS[a["name"]]
            for ph, idx in a.get("tutors", {}).items():
                for i in idx:
                    if i not in tutors:
                        continue
                    mv = self.mv(tutors[i])
                    if (mv, loc) in seen:
                        continue
                    seen.add((mv, loc))
                    out.append(OrderedDict(move=mv, one_time=False, location=loc, area=area, requires=C.phase_gate(int(ph)),
                                           notes="Move tutor; teaches as often as you like for the price on the official sheet."))
        self.tutors = out

    # ------------------------------------------------------------------ trainers

    def trainer_ids(self):
        names = Counter(snake(t["name"]) for t in self.d["trainers"].values())
        ids = {}
        for i, t in sorted(self.d["trainers"].items()):
            n = snake(t["name"])
            ids[i] = n if names[n] == 1 else f"{n}_{i}"
        self.trainer_id = ids

    def mon(self, m, phase, hardcore, cleared):
        sid = self.sp(m["species"])
        ds = self.d["species"][m["species"]]
        rec = OrderedDict(species=sid)
        lv = m["level"]
        if lv in RELATIVE:
            off = RELATIVE[lv] - (0 if hardcore or cleared else 2)
            rec["level"] = max(1, self.caps[phase][1 if hardcore else 0] + off)
            rec["level_scaling"] = OrderedDict(relative_to="highest_party_level", offset=off)
        else:
            rec["level"] = lv
        rec["moves"] = [self.mv(x) for x in m.get("moves", []) if x and self.mv(x)]
        rec["iv"] = mode(m.get("IVs") or [0])
        hidden, a1, a2 = (tuple(a) if a[0] else None for a in ds["abilities"])  # the dex's order; a trainer's 0 is the hidden one
        pick = {0: hidden or a1, 1: a1, 2: a2 or a1}.get(m.get("ability", 1))  # 3: any of its abilities
        if pick:
            rec["ability"] = self.ability_id[pick]
        if m.get("nature") is not None:
            rec["nature"] = self.d["natures"][m["nature"]].lower()
        if m.get("item"):
            rec["held_item"] = self.it(m["item"])
        evs = m.get("EVs") or []
        if any(evs):
            rec["evs"] = OrderedDict((k, v) for k, v in zip(STATS, evs) if v)
        return rec

    def trainer_rec(self, i, hardcore):
        t = self.d["trainers"][i]
        loc, area = C.AREAS[t["areaName"]]
        phase = t["cap"]
        party = [self.mon(m, phase, hardcore, phase >= 17) for m in (t["hardcore"] if hardcore else t["normal"])]
        toks = t["name"].split()
        if "&" in toks:
            j = toks.index("&") - 1
            cls, name = " ".join(toks[:j]), " ".join(toks[j:])
        else:
            cls, name = " ".join(toks[:-1]), toks[-1]
        rec = OrderedDict(id=self.trainer_id[i], name=name, class_name=cls, location=loc, area=area, double_battle=False,
                          is_boss=False, items=[], max_level=max((p["level"] for p in party), default=0), party=party)
        if hardcore and t["hardcore"] != t["normal"]:
            rec["notes"] = "Hardcore team."
        return rec

    def build_trainers(self, hardcore):
        self.trainer_ids()
        boss_tr = {}
        for b in C.BOSSES:
            for i in list(b.get("trainers", [])) + list(b.get("rival", [])) + list(b.get("tag", [])):
                boss_tr[i] = b["id"]
        out = OrderedDict()
        for i in sorted(self.d["trainers"], key=lambda i: (self.d["trainers"][i]["cap"], i)):
            rec = self.trainer_rec(i, hardcore)
            rec["is_boss"] = i in boss_tr
            out[rec["id"]] = rec
        # the Silph Co. tag battle is one combined trainer (docs/data-schema.md)
        for b in C.BOSSES:
            if b.get("tag"):
                parts = [out[self.trainer_id[i]] for i in b["tag"]]
                tid = "_and_".join(p["id"] for p in parts)
                rec = OrderedDict(parts[0])
                rec["id"] = tid
                rec["name"] = " and ".join(p["name"] for p in parts)
                rec["class_name"] = parts[0]["class_name"]
                rec["double_battle"] = True
                rec["party"] = [m for p in parts for m in p["party"]]
                rec["max_level"] = max(m["level"] for m in rec["party"])
                rec["notes"] = b.get("notes", "")
                out[tid] = rec
        return list(out.values())

    def build_bosses(self, trainers, hardcore):
        tr = {t["id"]: t for t in trainers}
        out = []
        for b in C.BOSSES:
            ids = list(b.get("trainers") or b.get("rival") or b.get("tag"))
            first = self.d["trainers"][ids[0]]
            phase = first["cap"]
            loc, area = C.BOSS_PLACE.get(b["id"]) or C.AREAS[first["areaName"]]
            variants = []
            if b.get("rival"):
                for t, starters in C.STARTER_TYPE.items():
                    tid = self.trainer_id[b["rival"][C.RIVAL_FOR[t]]]
                    for s in starters:
                        variants.append(OrderedDict(player_starter=s, trainer=tid, max_level=tr[tid]["max_level"],
                                                    party_size=len(tr[tid]["party"])))
            elif b.get("tag"):
                tid = "_and_".join(self.trainer_id[i] for i in b["tag"])
                variants.append(OrderedDict(player_starter=None, trainer=tid, max_level=tr[tid]["max_level"],
                                            party_size=len(tr[tid]["party"])))
            else:
                for i in ids:
                    tid = self.trainer_id[i]
                    variants.append(OrderedDict(player_starter=None, trainer=tid, max_level=tr[tid]["max_level"],
                                                party_size=len(tr[tid]["party"])))
            for v in variants:
                tr[v["trainer"]]["is_boss"] = True
            rec = OrderedDict(id=b["id"], name=b["name"], kind=b["kind"], location=loc, area=area)
            if b.get("badge"):
                rec["badge"] = b["badge"]
            for f in ("optional", "rematch"):
                if b.get(f):
                    rec[f] = True
            if phase >= 17:
                rec["postgame"] = True
            rec["level_cap"] = max(v["max_level"] for v in variants)
            rec["enforced_level_cap"] = self.caps[phase][1 if hardcore else 0]
            rec["nzsav"] = b["nzsav"] + ("_hard" if hardcore else "")
            if len(ids) > 1 and not b.get("rival") and not b.get("tag"):  # several teams for one fight
                rec["alternate_teams"] = OrderedDict(rule="random", note=f"The game picks one of {len(ids)} teams at random.")
            rec["variants"] = variants
            notes = [b["notes"]] if b.get("notes") else []
            if b.get("ally"):
                notes.append(f"Ally: {self.d['trainers'][b['ally']]['name']}.")
            if notes:
                rec["notes"] = " ".join(notes)
            rec["_phase"] = phase
            out.append(rec)
        return out

    # ------------------------------------------------------------------ timeline

    def build_timeline(self, bosses):
        """Bosses in the official Trainer Order (C.BOSSES); each comes after every place of an earlier level-cap
        stage and after its own place. Places keep their stage order (the dex's story order within a stage)."""
        locs = [l["id"] for l in self.locations]
        done, seq = set(), []

        def emit_through(n):
            for l in locs[: n + 1]:
                if l not in done:
                    done.add(l)
                    seq.append(("location", l))

        for b in bosses:
            ph = b["_phase"]
            earlier = [n for n, l in enumerate(locs) if self.loc_phase[l] < ph]
            if earlier:
                emit_through(max(earlier))
            emit_through(locs.index(b["location"]))
            if b["id"] in C.BOSS_AFTER:
                emit_through(locs.index(C.BOSS_AFTER[b["id"]]))
            seq.append(("boss", b["id"]))
        emit_through(len(locs) - 1)
        tl = [OrderedDict(type=t, id=i, order=(n + 1) * 10) for n, (t, i) in enumerate(seq)]
        order = {(e["type"], e["id"]): e["order"] for e in tl}
        for l in self.locations:
            l["order"] = order[("location", l["id"])]
        for b in bosses:
            b["order"] = order[("boss", b["id"])]
        self.locations.sort(key=lambda l: l["order"])
        self.timeline = tl

    # ------------------------------------------------------------------ sets

    def build_sets(self):
        body = OrderedDict((k, v) for k, v in self.base["sets"].items() if k not in ("schema_version", "kind", "game", "species"))
        body["notes"] = ("Radical Red: no Smogon sets; its moves, abilities and learnsets differ from any generation's, so "
                         "recommended sets use the in-game heuristic.")
        body["species"] = OrderedDict()
        self.doc("sets", body)

    # ------------------------------------------------------------------ obtainability

    def obtainable(self):
        got = set()
        for e in self.encounters:
            for m in e["methods"]:
                got |= {s["species"] for s in m["species"]}
        for s in self.special:
            got |= set(s.get("species_options") or [s["species"]])
        fams = {self.sp_rec[s]["family"] for s in got if s in self.sp_rec}
        return {s["id"] for s in self.species if s["family"] in fams}


def build(B, offline=True):
    b = Build(B, offline)
    from . import radred_xcheck
    b.xcheck = radred_xcheck.run(b.d, b.rom, offline)
    b.build_types()
    b.build_moves()
    b.build_abilities()
    b.build_machines()
    b.build_items()
    b.build_species()
    b.build_learnsets()
    b.build_locations()
    b.build_encounters()
    b.build_special()
    b.build_item_locations()
    b.build_tutors()
    b.build_sets()
    whole = {}
    for hardcore, gid in ((False, GAME), (True, HARDCORE)):
        trainers = b.build_trainers(hardcore)
        bosses = b.build_bosses(trainers, hardcore)
        if not hardcore:
            b.build_timeline(bosses)
        else:
            order = {x["id"]: x["order"] for x in whole[GAME]["bosses"]["bosses"]}
            for x in bosses:
                x["order"] = order[x["id"]]
        for x in bosses:
            x.pop("_phase", None)
        b.doc("trainers", OrderedDict(trainers=trainers), gid)
        b.doc("bosses", OrderedDict(bosses=bosses), gid)
        if not hardcore:
            got = b.obtainable()
            sp = json.loads(json.dumps(b.species), object_pairs_hook=OrderedDict)
            for s in sp:
                s["obtainable"] = s["id"] in got
            b.doc("species", OrderedDict(species=sp))
            b.doc("locations", OrderedDict(regions=[r for r in b.base["locations"]["regions"] if r["id"] in ("kanto", "sevii_1_3")],
                                           locations=b.locations))
            b.doc("encounters", OrderedDict(encounters=b.encounters))
            b.doc("special_encounters", OrderedDict(special_encounters=b.special))
            b.doc("item_locations", OrderedDict(item_locations=b.item_locations))
            b.doc("tutors", OrderedDict(tutors=b.tutors))
        whole[gid] = {k: json.loads(json.dumps(v), object_pairs_hook=OrderedDict) for k, v in b.files.items()}
    for w in b.warnings:
        print("  warning:", w)
    write(B, b, whole)
    return b


def game_json(b, counts):
    src = b.src
    g = OrderedDict(schema_version=2, kind="game", game=GAME, id=GAME, name="Pokémon Radical Red", status="complete")
    g["starters"] = [s for t in ("grass", "fire", "water") for s in C.STARTER_TYPE[t]]
    badges = []
    for x in b.base_game["badges"]:
        x = OrderedDict(x)
        if x["id"] == "earth":
            x["leader"], x["boss"] = "clair", "clair"
        badges.append(x)
    g["badges"] = badges
    flags = [f for f in b.base_game["story_flags"] if f["id"] in ("champion",)]
    g["story_flags"] = flags
    g["encounter_methods"] = b.base_game["encounter_methods"] + [OrderedDict(id="raid", requires=[])]
    g["hack"] = OrderedDict(base=BASE, version=src["version"], url=src["hack_url"],
                            credits="Radical Red by soupercell, on the Complete Fire Red Upgrade engine. Data from the Radical Red "
                                    "Pokédex (dex.radicalred.net), checked against the official v4.1 documents, a ROM extraction "
                                    "and the radical-red-wiki; sprites from rh-hideout's pokeemerald-expansion.")
    g["mechanics"] = OrderedDict(category_split="per_move", type_chart="gen6_plus", damage_formula="gen6_plus", crit_multiplier=1.5,
                                 max_ev=252, badge_boosts={})
    g["timeline"] = b.timeline
    g["counts"] = counts
    g["sources"] = [
        OrderedDict(id="radical_red_dex", url=src["dex"]["url"], commit=src["dex"]["commit"],
                    role="primary: every species, move, learnset, wild table, gift, trainer and level cap (data.js, sha256 in sources.lock.json)"),
        OrderedDict(id="radical_red_docs", url="https://docs.google.com/spreadsheets/d/" + src["sheets"]["locations"]["id"],
                    role="the official v4.1 documents: wild tables, gifts, statics, trades, bosses and level caps (cross-checks)"),
        OrderedDict(id="radical_red_rom_extract", url=src["rom_extract"]["url"], commit=src["rom_extract"]["commit"],
                    role="read from the 4.1 ROM: stats, types, abilities, moves, catch rates, gender ratios, Hardcore teams, caps"),
        OrderedDict(id="radical_red_wiki", url=src["wiki"]["url"], commit=src["wiki"]["commit"],
                    role="cross-check of learnsets, TM and tutor compatibility"),
        *b.base_game["sources"],
    ]
    return g


def write(B, b, whole):
    res = O.Resolver(B.OUT)
    r = res.resolve(BASE)
    main = whole[GAME]
    counts = OrderedDict(species=len(main["species"]["species"]), locations=len(main["locations"]["locations"]),
                         encounter_tables=len(main["encounters"]["encounters"]),
                         special_encounters=len(main["special_encounters"]["special_encounters"]), items=len(main["items"]["items"]),
                         item_locations=len(main["item_locations"]["item_locations"]), trainers=len(main["trainers"]["trainers"]),
                         bosses=len(main["bosses"]["bosses"]), tutors=len(main["tutors"]["tutors"]),
                         moves=len(main["moves"]["moves"]), abilities=len(main["abilities"]["abilities"]))
    out = B.OUT / "games" / GAME
    if out.exists():
        shutil.rmtree(out)
    (out / "patches").mkdir(parents=True)
    patches, ops = OrderedDict(), OrderedDict()
    for logical in PATCHABLE + SHARED:
        patch = diff_patch(logical, res.file(r, logical), main[logical])
        if patch is None:
            continue
        B.dump(out / "patches" / f"{logical}.json", patch)
        patches[logical] = f"patches/{logical}.json"
        ops[logical] = "replace" if "replace" in patch else "upsert"
    g = game_json(b, counts)
    base_game = r.game
    own = OrderedDict((k, g[k]) for k in ("schema_version", "kind", "game", "id", "name", "status", "hack", "mechanics"))
    for k in ("starters", "badges", "story_flags", "encounter_methods", "timeline", "counts", "sources"):
        if base_game.get(k) != g[k]:
            own[k] = _merge_diff(base_game[k], g[k]) if isinstance(g[k], dict) else g[k]
    own["patches"] = patches
    B.dump(out / "game.json", own)
    print(f"{GAME}: patches " + ", ".join(f"{k}={v}" for k, v in ops.items()))
    # Hardcore: trainers and bosses over Radical Red
    res = O.Resolver(B.OUT)
    rr = res.resolve(GAME)
    hc = whole[HARDCORE]
    out = B.OUT / "games" / HARDCORE
    if out.exists():
        shutil.rmtree(out)
    (out / "patches").mkdir(parents=True)
    patches, ops = OrderedDict(), OrderedDict()
    for logical in ("trainers", "bosses"):
        have = res.file(rr, logical)
        if _same(have, hc[logical], logical):
            continue
        patch = diff_patch(logical, have, hc[logical])
        B.dump(out / "patches" / f"{logical}.json", patch)
        patches[logical] = f"patches/{logical}.json"
        ops[logical] = "replace" if "replace" in patch else "upsert"
    cg = OrderedDict(schema_version=2, kind="game", game=HARDCORE, id=HARDCORE, name="Pokémon Radical Red (Hardcore)",
                     status="complete",
                     hack=OrderedDict(base=GAME, notes="Hardcore mode: stronger boss teams, higher level caps for the early "
                                                       "gyms, and trainer levels that follow your highest-level Pokémon "
                                                       "without the Normal mode's 2-level allowance."),
                     patches=patches)
    B.dump(out / "game.json", cg)
    print(f"{HARDCORE}: patches " + ", ".join(f"{k}={v}" for k, v in ops.items()))
    print(f"{GAME}: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
