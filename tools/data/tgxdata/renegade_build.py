"""Builds Renegade Platinum (and its Classic variant) as overlays on Platinum.

The hack has no source tree, so the build starts from the already built Platinum data (the
files under data/games/platinum and data/shared/platinum) and applies Drayano's documentation
to it, file by file, into a whole game. ``hack_build.diff_patch`` then turns each whole file
into the smallest patch over Platinum, exactly as for the Emerald hacks (docs/multi-gen.md).

What each document changes:

- Pokemon Changes.txt: every species' level-up moves, its abilities, and the custom base stats,
  types, happiness, catch rates and EV yields; extra TM, HM and tutor compatibility. The doc's
  baseline ("base stats, types and wild held items match Ultra Sun and Ultra Moon") is read
  from PokeAPI at its pinned commit, as is TM compatibility for the six changed TMs.
- Type Changes.txt: Fairy replaces the ??? type, with Gen 6's Fairy matchups; the docs name no other
  chart change, so the rest stays Gen 4's (Steel still resists Ghost and Dark).
- Move Changes.txt: every move's numbers as in Ultra Sun and Ultra Moon (PokeAPI), the eleven
  replaced moves, and the custom modifications.
- Evolution Changes.txt: trade evolutions become item or level evolutions, and the rest.
- Wild Pokemon.txt: every wild table (rates per species, level ranges per method).
- Trainer Pokemon.txt: every trainer's team; the important ones with items, natures, abilities
  and moves. Bosses follow, including the battles the hack adds (renegade_curated.NEW_BOSSES).
- Item Changes.txt, Trade Changes.txt, Special Events.txt, NPC Changes.txt: TM and key item
  placements, prices, trades, gifts and statics, and the move tutors (all on Route 212, free).

The Classic variant (the docs' "Classic version" patch) drops the changes marked (Complete).
"""

import json
import math
import re
import shutil
from collections import OrderedDict, defaultdict
from pathlib import Path

from . import overlay as O
from . import renegade as R
from . import renegade_curated as C
from . import typechart
from .hack_build import diff_patch, _merge_diff, _same
from .pokeapi import PokeAPI

GAME, CLASSIC = "renegade_platinum", "renegade_platinum_classic"
BASE = "platinum"
PATCHABLE = ["species", "learnsets", "tutors", "locations", "encounters", "special_encounters", "items", "item_locations",
             "trainers", "bosses"]
SHARED = ["types", "moves", "abilities", "machines", "sets"]
USUM = "ultra-sun-ultra-moon"
STAT_NAMES = {"hp": "hp", "attack": "atk", "defense": "def", "special-attack": "spa", "special-defense": "spd", "speed": "spe"}
GEN = {f"generation-{r}": i for i, r in enumerate(["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix"], start=1)}


def snake(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def pokeapi_moves_needed(api):
    """PokeAPI move names for every Platinum move kept, plus the eleven new moves."""
    base = json.loads((Path(__file__).resolve().parents[3] / "data/shared/platinum/moves.json").read_text())["moves"]
    names = [C.POKEAPI_MOVE_NAMES.get(m["id"], m["id"].replace("_", "-")) for m in base if m["id"] not in R.MOVE_REPLACEMENTS]
    names += [m.replace("_", "-") for m in C.NEW_MOVES]
    idx = api.index("move")
    missing = [n for n in names if n not in idx]
    if missing:
        raise SystemExit(f"PokeAPI has no move named {missing}")
    return names


class Build:
    def __init__(self, B, offline=True):
        self.B = B
        self.out = B.OUT
        self.docs = R.read_docs(offline)
        lock = json.loads(R.LOCK.read_text())
        self.api = PokeAPI(lock["pokeapi"]["commit"], offline=offline)
        self.lock = lock
        res = O.Resolver(self.out)
        r = res.resolve(BASE)
        self.base_game = r.game
        self.base = {k: res.file(r, k) for k in PATCHABLE + SHARED}
        self.warnings, self.doc_errors = [], []
        self.files = {}

    # ------------------------------------------------------------------ helpers

    def rec(self, logical):
        array = O.RECORD_KEYS[logical][0] if logical not in O.MAP_FILES else O.MAP_FILES[logical]
        return json.loads(json.dumps(self.base[logical][array]))

    def doc(self, logical, body):
        h = OrderedDict((k, self.base[logical][k]) for k in ("schema_version", "kind") if k in self.base[logical])
        h["schema_version"] = 2
        if "game" in self.base[logical]:
            h["game"] = GAME
        h.update(body)
        self.files[logical] = h

    def pokemon(self, dex):
        return self.api.resource("pokemon", dex)

    # ------------------------------------------------------------------ names

    def prepare(self):
        self.species = self.rec("species")
        self.sp_by_id = {s["id"]: s for s in self.species}
        self.moves_base = self.rec("moves")
        new_move_recs = [{"id": m, "name": " ".join(w.capitalize() for w in m.split("_"))} for m in C.NEW_MOVES]
        items = self.rec("items") + [{"id": i, "name": v["name"]} for i, v in C.NEW_ITEMS.items()]
        self.names = R.Names(self.species, self.moves_base + new_move_recs, items, self.rec("abilities"))
        self.family = {s["id"]: s["family"] for s in self.species}
        self.locations = self.rec("locations")
        self.loc_by_id = {l["id"]: l for l in self.locations}
        self.area_loc = {a["id"]: l["id"] for l in self.locations for a in l["areas"]}
        self.loc_by_name = {R.key(l["name"]): l["id"] for l in self.locations}

    def remap_move(self, m):
        return R.MOVE_REPLACEMENTS.get(m, m)

    # ------------------------------------------------------------------ shared: types, moves, machines, abilities

    def build_types(self):
        base = self.base["types"]
        types = []
        for t in base["types"]:
            if t["id"] == "mystery":
                types.append(OrderedDict(id="fairy", name="FAIRY", num=t["num"]))
            else:
                types.append(t)
        # Type Changes.txt:9 adds Fairy in place of ??? and states no other chart change, so the rest stays Gen 4's
        # (Steel still resists Ghost and Dark); Fairy's own matchups are Gen 6's.
        g6, g4 = typechart.chart("gen6_plus"), typechart.chart("gen2_5")
        order = [t["id"] for t in types]
        chart = OrderedDict((a, OrderedDict((d, float((g6 if "fairy" in (a, d) else g4)[a][d])) for d in order)) for a in order)
        body = OrderedDict((k, v) for k, v in base.items() if k not in ("schema_version", "kind", "game", "types", "chart"))
        body["era"] = "gen6_plus"
        body["types"] = types
        body["chart"] = chart
        self.doc("types", body)

    def version_group_order(self):
        if not hasattr(self, "_vg"):
            self._vg = {name: self.api.resource("version-group", name)["order"] for name in self.api.index("version-group")}
        return self._vg

    def usum_move(self, name):
        """PokeAPI's numbers for a move as Ultra Sun and Ultra Moon have them (past_values name the
        values a move had before the version group they list)."""
        r = self.api.resource("move", name)
        vg = self.version_group_order()
        usum = vg[USUM]
        vals = {k: r[k] for k in ("power", "accuracy", "pp", "priority", "effect_chance")}
        vals["type"] = r["type"]["name"]
        for pv in sorted(r.get("past_values") or [], key=lambda p: -vg[p["version_group"]["name"]]):
            if vg[pv["version_group"]["name"]] > usum:
                for k in ("power", "accuracy", "pp", "effect_chance"):
                    if pv.get(k) is not None:
                        vals[k] = pv[k]
                if pv.get("type"):
                    vals["type"] = pv["type"]["name"]
        vals["damage_class"] = r["damage_class"]["name"]
        vals["name"] = next((n["name"] for n in r["names"] if n["language"]["name"] == "en"), name)
        flav = [f for f in r.get("flavor_text_entries", []) if f["language"]["name"] == "en"]
        pick = next((f for f in flav if f["version_group"]["name"] == USUM), flav[-1] if flav else None)
        vals["description"] = re.sub(r"\s+", " ", pick["flavor_text"]).strip() if pick else ""
        return vals

    def build_moves(self):
        mc = R.parse_move_changes(self.docs["Move Changes.txt"])
        out = []
        by_num = {}
        for m in self.moves_base:
            if m["id"] in R.MOVE_REPLACEMENTS:
                new = R.MOVE_REPLACEMENTS[m["id"]]
                u = self.usum_move(new.replace("_", "-"))
                meta = C.NEW_MOVES[new]
                rec = OrderedDict(id=new, num=m.get("num"), name=u["name"], type=u["type"], category=u["damage_class"],
                                  power=u["power"] or 0, accuracy=u["accuracy"] or 0, pp=u["pp"], priority=u["priority"],
                                  target=meta["target"], effect=meta["effect"], effect_chance=u["effect_chance"] or 0,
                                  flags=meta["flags"], description=u["description"])
                if rec["num"] is None:
                    del rec["num"]
                out.append(rec)
                continue
            rec = OrderedDict(m)
            u = self.usum_move(C.POKEAPI_MOVE_NAMES.get(m["id"], m["id"].replace("_", "-")))
            for k in ("power", "accuracy"):
                if u[k] is not None and rec.get(k) not in (None, 0, 1):
                    rec[k] = u[k]
            for k in ("pp", "priority"):
                if u[k] is not None:
                    rec[k] = u[k]
            if u["effect_chance"] is not None and rec.get("effect_chance"):
                rec["effect_chance"] = u["effect_chance"]
            out.append(rec)
        names = {R.key(m["name"]): m for m in out}
        names.update({R.key(m["id"]): m for m in out})
        for mname, t in mc["types"].items():
            names[R.key(mname)]["type"] = t
        for mname, mods in mc["modifications"].items():
            m = names.get(R.key(mname)) or names.get(R.key(self.names.mv(mname, "Move Changes.txt") or ""))
            if m is None:
                raise SystemExit(f"Move Changes.txt: unknown move {mname!r}")
            for k, v in mods.items():
                if k == "power":
                    m["power"] = int(v)
                elif k == "accuracy":
                    m["accuracy"] = int(v.rstrip("%"))
                elif k == "pp":
                    m["pp"] = int(v)
                elif k == "type":
                    m["type"] = v.lower()
                    if m["category"] != "status":
                        m["category"] = "physical" if mname in ("Cut", "Rock Climb") else m["category"]
                elif k == "effect":
                    m["effect"] = C.EFFECT_TEXT[v]
                    if v in C.EFFECT_CHANCE:
                        m["effect_chance"] = C.EFFECT_CHANCE[v]
        self.moves = out
        self.move_ids = {m["id"] for m in out}
        body = OrderedDict((k, v) for k, v in self.base["moves"].items() if k not in ("schema_version", "kind", "game", "moves"))
        body["moves"] = out
        self.doc("moves", body)

    def build_machines(self):
        tm_moves = R.parse_tm_moves(self.docs["Item Changes.txt"])
        out = []
        for m in self.rec("machines"):
            m = OrderedDict(m)
            if m["item"] in tm_moves:
                m["move"] = self.names.mv(tm_moves[m["item"]], "Item Changes.txt Modified TMs")
            else:
                m["move"] = self.remap_move(m["move"])
            out.append(m)
        self.machines = out
        self.machine_move = {m["item"]: m["move"] for m in out}
        body = OrderedDict((k, v) for k, v in self.base["machines"].items() if k not in ("schema_version", "kind", "game", "machines"))
        body["machines"] = out
        self.doc("machines", body)

    def build_abilities(self):
        self.doc("abilities", OrderedDict((k, v) for k, v in self.base["abilities"].items() if k not in ("schema_version", "kind", "game")))

    # ------------------------------------------------------------------ species and learnsets

    def usum_species(self, dex):
        p = self.pokemon(dex)
        types = [t["type"]["name"] for t in sorted(p["types"], key=lambda t: t["slot"])]
        for pt in sorted(p.get("past_types") or [], key=lambda x: GEN[x["generation"]["name"]]):
            if GEN[pt["generation"]["name"]] >= 7:
                types = [t["type"]["name"] for t in sorted(pt["types"], key=lambda t: t["slot"])]
                break
        stats = {STAT_NAMES[s["stat"]["name"]]: s["base_stat"] for s in p["stats"]}
        for ps in sorted(p.get("past_stats") or [], key=lambda x: GEN[x["generation"]["name"]]):
            if GEN[ps["generation"]["name"]] >= 7:
                stats.update({STAT_NAMES[s["stat"]["name"]]: s["base_stat"] for s in ps["stats"]})
                break
        held = {}
        for h in p.get("held_items") or []:
            for vd in h["version_details"]:
                if vd["version"]["name"] == "ultra-sun":
                    held[snake(h["item"]["name"])] = vd["rarity"]
        learn = defaultdict(set)
        for mv in p["moves"]:
            for vd in mv["version_group_details"]:
                if vd["version_group"]["name"] == USUM:
                    learn[vd["move_learn_method"]["name"]].add(snake(mv["move"]["name"]))
        return types, stats, held, learn

    def build_species(self, variant):
        pc = R.parse_pokemon_changes(self.docs["Pokemon Changes.txt"])
        item_ids = {i["id"] for i in self.rec("items")} | set(C.NEW_ITEMS)
        out, self.level_up, self.compat = [], {}, defaultdict(set)
        self.tutor_extra, self.special_extra = defaultdict(set), defaultdict(set)
        self.usum_learn = {}
        for s in self.species:
            s = json.loads(json.dumps(s), object_pairs_hook=OrderedDict)
            types, stats, held, learn = self.usum_species(s["dex"])
            self.usum_learn[s["id"]] = learn
            s["types"] = [t for i, t in enumerate(types) if t not in types[:i]]
            s["base_stats"] = OrderedDict((k, stats[k]) for k in ("hp", "atk", "def", "spa", "spd", "spe"))
            # wild held items as Ultra Sun has them: 50% common, 5% rare (Platinum has those two slots)
            hi = OrderedDict()
            for it, rar in sorted(held.items(), key=lambda x: -x[1]):
                iid = self.names.items.get(R.key(it))  # PokeAPI's up-grade is Platinum's upgrade, and so on
                if iid not in item_ids:
                    continue
                slot = "common" if rar >= 50 else "rare"
                hi.setdefault(slot, iid)
            s["held_items"] = hi
            s["egg_cycles"] = 0  # "All Pokémon now have an egg cycle of 0"
            entry = pc.get(s["dex"])
            if entry is None:
                raise SystemExit(f"Pokemon Changes.txt has no entry for #{s['dex']} {s['id']}")
            ctx = f"Pokemon Changes.txt:{entry['line']} {entry['name']}"
            for field, var, forme, body, line in entry["blocks"]:
                if var and var != variant:
                    continue
                if forme and forme not in C.__dict__.get("DEFAULT_FORMES", R.DEFAULT_FORMES):
                    continue
                if field == "Ability":
                    _, new = R.old_new(body, line)
                    s["abilities"] = [a for a in (self.names.ab(x.strip(), ctx) for x in new.split("/") if x.strip() != "None") if a]
                elif field == "Base Stats":
                    _, new = R.old_new(body, line)
                    s["base_stats"] = OrderedDict((k, v) for k, v in R.stats_of(new, line).items())
                elif field == "Type":
                    _, new = R.old_new(body, line)
                    s["types"] = [t.strip().lower() for t in new.split("/")]
                elif field == "Base Happiness":
                    s["base_friendship"] = int(R.old_new(body, line)[1])
                elif field == "Catch Rate":
                    s["catch_rate"] = int(R.old_new(body, line)[1])
                elif field == "Base Experience":
                    s["base_exp"] = int(R.old_new(body, line)[1])
                elif field == "EVs":
                    new = R.old_new(body, line)[1]
                    s["ev_yield"] = OrderedDict((R.STAT_KEYS[k], int(v)) for v, k in re.findall(r"(\d+) (HP|Atk|Def|SAtk|SDef|Spd)", new) if int(v))
                elif field == "Level Up":
                    lu = []
                    for lv, mname in R.level_up_of(body, line):
                        mid = self.names.mv(mname, ctx)
                        if mid:
                            lu.append([lv, mid])
                    self.level_up[s["id"]] = lu
                elif field == "Moves":
                    for b in body:
                        kind, item, mname, complete_only = R.compat_of(b, line)
                        if complete_only and variant != "complete":
                            continue
                        mid = self.names.mv(mname, ctx)
                        if kind == "machine":
                            if self.machine_move.get(item) != mid:
                                self.doc_errors.append(f"{ctx}: {item} is {self.machine_move.get(item)}, not {mname}")
                            self.compat[s["id"]].add(item)
                        elif mid == "draco_meteor":
                            self.special_extra[s["id"]].add(mid)
                        else:
                            self.tutor_extra[s["id"]].add(mid)
            # Rotom keeps Electric/Ghost; its forms take other types we do not model.
            if s["id"] not in self.level_up:
                raise SystemExit(f"{ctx}: no level-up moves")
            out.append(s)
        if variant == "complete":
            for dex, name, old, new, line in R.parse_type_changes(self.docs["Type Changes.txt"]):
                s = next(x for x in out if x["dex"] == dex)
                if s["types"] != new:
                    self.doc_errors.append(f"Type Changes.txt:{line}: {name} is {s['types']} after Pokemon Changes.txt, the table says {new}")
        self.apply_evolutions(out)
        self.species_out = out
        return out

    def apply_evolutions(self, species):
        by_id = {s["id"]: s for s in species}
        for name, kind, target, value, line in R.parse_evolution_changes(self.docs["Evolution Changes.txt"]):
            ctx = f"Evolution Changes.txt:{line}"
            sid, tid = self.names.sp(name, ctx), self.names.sp(target, ctx)
            if not sid or not tid:
                continue
            evos = by_id[sid]["evolutions"]
            cur = [e for e in evos if e["to"] == tid]
            rest = [e for e in evos if e["to"] != tid]
            if kind == "item":
                item = self.names.it(value, ctx)
                new = OrderedDict(to=tid, method="item", item=item)
            elif kind in ("level", "level_new"):
                new = OrderedDict(to=tid, method="level", level=value)
            elif kind == "stone_only":
                new = OrderedDict(to=tid, method="item", item=self.names.it(value, ctx))
            elif kind == "friendship":
                new = OrderedDict(to=tid, method="friendship")
            # a trade evolution becomes the new method; others are replaced outright
            by_id[sid]["evolutions"] = rest + [new] if cur or kind != "item" else rest + [new]
            order = [e["to"] for e in evos]
            by_id[sid]["evolutions"].sort(key=lambda e: order.index(e["to"]) if e["to"] in order else 99)

    def build_learnsets(self, variant):
        base = self.rec("learnsets")
        plat_compat = defaultdict(set)
        for sid, ls in base.items():
            for it in ls["machines"]:
                plat_compat[it].add(sid)
        tm_moves = R.parse_tm_moves(self.docs["Item Changes.txt"])
        doc_only = {"tm62", "tm88"}  # "my best generous guess": Pokemon Changes.txt lists every Pokémon
        usum_any = {"tm55", "tm57", "tm83", "tm85"}
        out = OrderedDict()
        for s in self.species_out:
            sid = s["id"]
            ls = OrderedDict()
            ls["level_up"] = self.level_up[sid]
            learn = self.usum_learn[sid]
            mach = []
            for m in self.machines:
                it, mv = m["item"], m["move"]
                if it in doc_only:
                    ok = it in self.compat[sid]
                elif it in usum_any:
                    ok = mv in learn.get("machine", ()) or mv in learn.get("tutor", ()) or it in self.compat[sid]
                elif it.startswith("hm"):
                    ok = sid in plat_compat[it] or it in self.compat[sid]
                else:
                    ok = sid in plat_compat[it] or mv in learn.get("machine", ()) or it in self.compat[sid]
                if ok:
                    mach.append(it)
            ls["machines"] = mach
            b = base[sid]
            ls["tutor"] = list(OrderedDict.fromkeys([self.remap_move(x) for x in b["tutor"]] + sorted(self.tutor_extra[sid])))
            ls["egg"] = list(OrderedDict.fromkeys(self.remap_move(x) for x in b["egg"]))
            if "egg_moves_from" in b:
                ls["egg_moves_from"] = b["egg_moves_from"]
            st = list(b.get("special_tutor") or []) + sorted(self.special_extra[sid] - set(b.get("special_tutor") or []))
            if st:
                ls["special_tutor"] = st
            out[sid] = ls
        self.learnsets = out
        return out

    # ------------------------------------------------------------------ encounters

    def wild_areas(self, name):
        if name in C.WILD_AREAS:
            v = C.WILD_AREAS[name]
            if v is None:
                stem = {"Solaceon Ruins": "solaceon_ruins_", "Turnback Cave": "turnback_cave_"}[name]
                return [a for a in self.area_loc if a.startswith(stem) and a in self.enc_areas]
            return v
        return [snake(name.replace("é", "e"))]

    def build_encounters(self):
        wild = R.parse_wild(self.docs["Wild Pokemon.txt"])
        base = self.rec("encounters")
        self.enc_areas = {e["area"] for e in base}
        by_area = OrderedDict()
        for e in base:
            by_area.setdefault(e["area"], []).append(e)
        methods_req = {m["id"]: m["requires"] for m in self.base_game["encounter_methods"]}
        done, seen = {}, defaultdict(int)
        for a in wild:
            seen[a["name"]] += 1
            areas = self.wild_areas(a["name"])
            if seen[a["name"]] > 1:
                # Turnback Cave is listed twice with the same tables; the second copy adds nothing.
                continue
            if not areas:
                self.warnings.append(f"Wild Pokemon.txt:{a['line']}: {a['name']} has no wild area in pokeplatinum; left out")
                continue
            for area in areas:
                if area not in self.area_loc:
                    raise SystemExit(f"Wild Pokemon.txt:{a['line']}: {a['name']} -> unknown area {area}")
                done[area] = self.wild_record(a, area, by_area.get(area, []), methods_req)
        out, covered = [], set(done)
        for e in base:
            if e["area"] in covered:
                if e.get("variant", "default") == "default" and e["area"] in done:
                    out.append(done.pop(e["area"]))
                continue  # the docs replace every table of the area, the Feebas tiles included
            out.append(e)
        for area, rec in done.items():  # an area pokeplatinum has no table for (water only, say)
            out.append(rec)
        self.encounters = out
        self.unchanged_areas = sorted({e["area"] for e in out} - {r["area"] for r in out if r.get("_rp")})
        for r in out:
            r.pop("_rp", None)
        if self.unchanged_areas:
            raise SystemExit(f"wild areas the docs do not cover: {self.unchanged_areas}")
        return out

    def wild_record(self, a, area, base_recs, methods_req):
        ctx = f"Wild Pokemon.txt:{a['line']} {a['name']}"
        base_methods = defaultdict(list)
        for r in base_recs:
            for m in r["methods"]:
                base_methods[m["method"]].append(m)
        tables = OrderedDict()
        for method, cond, mons, line in a["rows"]:
            sp = []
            for n, rate in mons:
                sid = self.names.sp(n, f"Wild Pokemon.txt:{line}")
                if sid:
                    sp.append([sid, rate])
            tables[(method, cond)] = (sp, line)
        methods = []
        land = [tables.get(("land", f"time:{t}")) for t in ("morning", "day", "night")]
        lv = a["levels"]

        def mk(method, conditions, sp, line, levels):
            total = sum(r for _, r in sp)
            if total != 100:
                self.doc_errors.append(f"Wild Pokemon.txt:{line}: {a['name']} {method} rates sum to {total}; rescaled to 100")
                sp = list(zip([s for s, _ in sp], apportion([r for _, r in sp], 100)))
            merged = OrderedDict()
            for sid, r in sp:
                merged[sid] = merged.get(sid, 0) + r
            bm = base_methods.get(method) or []
            m = OrderedDict(method=method)
            if conditions:
                m["conditions"] = conditions
            req = (bm[0]["requires"] if bm else methods_req.get(method, []))
            if method == "land" and conditions == ["radar"]:
                req = ["item:poke_radar"]
            m["requires"] = list(req)
            rate = next((x.get("encounter_rate") for x in bm if x.get("encounter_rate") is not None), None)
            if rate is not None:
                m["encounter_rate"] = rate
            lo, hi = levels
            m["species"] = [OrderedDict(species=s, rate=r, min_level=lo, max_level=hi)
                            for s, r in sorted(merged.items(), key=lambda x: -x[1])]
            return m

        if any(land):
            if land[0] and land[1] and land[2] and land[0][0] == land[1][0] == land[2][0]:
                methods.append(mk("land", None, land[0][0], land[0][1], lv["land"]))
            else:
                for t, tab in zip(("morning", "day", "night"), land):
                    if tab:
                        methods.append(mk("land", [f"time:{t}"], tab[0], tab[1], lv["land"]))
            radar = tables.get(("land", "radar"))
            if radar and land[0]:
                # The docs list only the radar's own species and their share (22%); the rest of the
                # table is the morning table, scaled to the remaining share.
                share = sum(r for _, r in radar[0])
                rest = apportion([r for _, r in land[0][0]], 100 - share)
                sp = radar[0] + [[s, r] for (s, _), r in zip(land[0][0], rest) if r]
                rm = mk("land", ["radar"], sp, radar[1], lv["land"])
                rm["approximate"] = True
                rm["notes"] = ("The docs list only the radar's own Pokémon and their 22% share; the rest is the morning table "
                               "scaled to what is left, so those rates are approximate.")
                methods.append(rm)
        for method in ("surf", "old_rod", "good_rod", "super_rod", "honey_tree"):
            tab = tables.get((method, None))
            if not tab:
                continue
            if method == "surf":
                levels = lv["surf"]
            elif method == "honey_tree":
                levels = lv["honey_tree"]
            else:
                levels = lv.get("rods") or R.ROD_LEVELS[method]
            methods.append(mk(method, None, tab[0], tab[1], levels))
        rec = OrderedDict(area=area, location=self.area_loc[area], variant="default", requires=[], methods=methods)
        rec["_rp"] = True
        return rec

    # ------------------------------------------------------------------ trainers and bosses

    def label_key(self, s):
        k = R.key(s)
        for a, b in C.LABEL_PREFIXES.items():
            if k.startswith(a):
                k = b + k[len(a):]
        return C.LABEL_ALIASES.get(k, k)

    def plat_label(self, t):
        cls = t["class_name"].rstrip("♀♂")
        return self.label_key(f"{cls} {t['name']}")

    def build_trainers(self):
        secs = R.parse_trainers(self.docs["Trainer Pokemon.txt"])
        base = self.rec("trainers")
        self.base_trainers = OrderedDict((t["id"], t) for t in base)
        self.trainer_ab = {}
        unused = OrderedDict((t["id"], t) for t in base)
        out = OrderedDict((t["id"], None) for t in base)
        self.doc_teams = defaultdict(list)  # (section, label) -> [(trainer id, team)]
        new = []
        for sec in secs:
            name = sec["section"]
            if name in C.SKIP_SECTIONS:
                continue
            loc, area = self.section_place(name, sec["line"])
            for team in sec["teams"]:
                if (name, team["label"]) in C.ALLY_TEAMS:
                    continue
                party = []
                for spn, lv in team["party"]:
                    sid = self.names.sp(spn, f"Trainer Pokemon.txt:{team['line']}")
                    party.append((sid, lv))
                if any(s in C.SCRIPTED_SPECIES for s, _ in party):
                    continue
                lk = self.label_key(team["label"])
                fams = {self.family.get(s) for s, _ in party}
                want_loc = C.TRAINER_LOCATIONS.get((name, team["label"]), loc)
                rematch = name.endswith("Round 2")
                cands = [t for t in unused.values() if self.plat_label(t) == lk and t["location"] == want_loc
                         and t["id"].endswith("_rematch") == rematch]
                best = max(cands, key=lambda t: (len(fams & {self.family.get(p["species"]) for p in t["party"]}), -list(unused).index(t["id"])),
                           default=None)
                details = self.details_for(sec, team)
                if best is not None:
                    unused.pop(best["id"])
                    rec = self.trainer_record(best, party, details, team)
                    out[best["id"]] = rec
                else:
                    tid = self.new_trainer_id(team["label"], loc, out)
                    like = next((out[x] for x in self.doc_teams.get((name, team["label"]), []) if out.get(x)), None)
                    cls = self.trainer_class(team["label"])
                    tmpl = OrderedDict(id=tid, name=self.trainer_name(team["label"]), class_name=cls, location=loc,
                                       area=like["area"] if like else (area or self.main_area(loc)),
                                       double_battle=like["double_battle"] if like else cls in C.DOUBLE_CLASSES, is_boss=False, items=[])
                    rec = self.trainer_record(tmpl, party, details, team)
                    out[tid] = rec
                    new.append(tid)
                self.doc_teams[(name, team["label"])].append(rec["id"])
        # Platinum trainers the docs do not list keep their Platinum teams (their moves remapped).
        kept = []
        lost_bosses = [t for t in unused if self.base_trainers[t]["is_boss"]]
        if lost_bosses:
            raise SystemExit(f"Platinum boss trainers no doc team matched: {lost_bosses}")
        for tid, t in unused.items():
            rec = json.loads(json.dumps(t), object_pairs_hook=OrderedDict)
            for p in rec["party"]:
                p["moves"] = [self.remap_move(m) for m in p["moves"]]
            out[tid] = rec
            kept.append(tid)
        self.kept_trainers = kept
        self.new_trainers = new
        self.trainers = [t for t in out.values() if t is not None]
        return self.trainers

    def section_place(self, name, line):
        if name in C.SECTIONS:
            return C.SECTIONS[name]
        head = name.split(" ~ ")[0]
        loc = self.loc_by_name.get(R.key(head)) or (snake(head) if snake(head) in self.loc_by_id else None)
        if loc is None:
            raise SystemExit(f"Trainer Pokemon.txt:{line}: cannot place section {name!r}")
        area = None
        if " ~ " in name:
            sub = snake(name.replace(" ~ ", " "))
            area = sub if sub in self.area_loc else None
        return loc, area

    def main_area(self, loc):
        return next((a["id"] for a in self.loc_by_id[loc]["areas"] if a["id"] == loc), self.loc_by_id[loc]["areas"][0]["id"])

    def trainer_name(self, label):
        for cls in self.classes():
            if label.startswith(cls + " "):
                return label[len(cls) + 1:]
        return label.split(" ", 1)[-1]

    def trainer_class(self, label):
        for cls in self.classes():
            if label.startswith(cls + " "):
                return "Pokémon Trainer" if cls == "PKMN Trainer" else cls
        return label.split(" ", 1)[0]

    def classes(self):
        if not hasattr(self, "_classes"):
            cl = {t["class_name"] for t in self.rec("trainers")} | {"PKMN Trainer", "Galactic Grunt", "Galactic Boss", "Commander",
                                                                     "Elite Four", "Schoolkid", "Interviewers"}
            self._classes = sorted(cl, key=len, reverse=True)
        return self._classes

    def new_trainer_id(self, label, loc, existing):
        base = f"{snake(label)}_{loc}"
        tid, n = base, 2
        while tid in existing:
            tid, n = f"{base}_{n}", n + 1
        return tid

    def details_for(self, sec, team):
        blocks = [d for d in sec["details"] if self.label_key(d["label"]) == self.label_key(team["label"])]
        if not blocks:
            return None
        same = [t for t in sec["teams"] if self.label_key(t["label"]) == self.label_key(team["label"])]
        if len(blocks) == len(same) and len(same) > 1:
            return blocks[same.index(team)]["rows"]
        # one block covering every team of this trainer (a rival's starter variants)
        rows = [r for b in blocks for r in b["rows"]]
        return rows

    def trainer_record(self, tmpl, party, details, team):
        rec = OrderedDict((k, v) for k, v in tmpl.items() if k not in ("party", "max_level"))
        mons, used = [], set()
        for i, (sid, lv) in enumerate(party):
            d = None
            if details:
                for j, r in enumerate(details):
                    if j in used:
                        continue
                    if self.names.species.get(R.key(r["sp"])) == sid and int(r["lv"]) == lv:
                        d = r
                        used.add(j)
                        break
                if d is None:
                    self.doc_errors.append(f"Trainer Pokemon.txt:{team['line']}: {team['label']}'s {sid} Lv{lv} has no detail row")
            mons.append(self.party_mon(sid, lv, d))
        rec["max_level"] = max(lv for _, lv in party)
        rec["party"] = mons
        if team.get("sub") == "With Rock Climb":
            rec["notes"] = "Reached with Rock Climb."
        return rec

    def party_mon(self, sid, lv, d):
        m = OrderedDict(species=sid, level=lv)
        sp = self.sp_by_species[sid]
        if d:
            ctx = f"Trainer Pokemon.txt:{d['line']}"
            # a few detailed sets still name a move Renegade Platinum wrote over (Sand Tomb); the game runs its replacement
            m["moves"] = [self.remap_move(x) for x in (self.names.mv(n.strip(), ctx) for n in d["moves"].split(",")) if x]
            m["moves_custom"] = True
            m["iv"] = int(d["iv"]) if d["iv"] else 31
            ab = re.sub(r"\s*\(!\)$", "", d["ability"]).strip()
            m["ability"] = self.names.ab(ab, ctx)
            m["nature"] = None if d["nature"] == "?" else d["nature"].lower()
            if d["item"] != "None":
                m["held_item"] = self.names.it(d["item"], ctx)
        else:
            m["moves"] = self.default_moves(sid, lv)
            m["moves_custom"] = False
            m["iv"] = 0
            m["ability"] = sp["abilities"][0] if sp["abilities"] else None  # trainers always use the first ability
            m["nature"] = None
        if m.get("nature") is None:
            del m["nature"]
        return m

    def default_moves(self, sid, level):
        seen = []
        for lv, mv in self.learnsets[sid]["level_up"]:
            if lv <= level:
                if mv in seen:
                    seen.remove(mv)
                seen.append(mv)
        return seen[-4:]

    def build_bosses(self):
        base = self.rec("bosses")
        trainers = {t["id"]: t for t in self.trainers}
        out = []
        for b in base:
            b = json.loads(json.dumps(b), object_pairs_hook=OrderedDict)
            if b["id"] in ("aaron", "bertha", "flint", "lucian", "cynthia"):
                tid = b["variants"][0]["trainer"]
                label = {"cynthia": "Champion Cynthia"}.get(b["id"], f"Elite Four {b['id'].capitalize()}")
                ids = self.doc_teams[("Pokémon League ~ Round 1", label)]
                if len(ids) != 4 or tid not in ids:
                    raise SystemExit(f"{b['id']}: expected four Round 1 teams, got {ids}")
                b["variants"] = [OrderedDict(player_starter=None, trainer=t) for t in ids]
                b["alternate_teams"] = OrderedDict(rule="random", note="Each first-round challenge draws one of four teams at random (Trainer Pokemon.txt).")
            out.append(b)
        # the battles the hack adds
        starters = self.base_game["starters"]
        for bid, name, kind, section, after, flags, nz in C.NEW_BOSSES:
            if bid.startswith("lucas_dawn"):
                variants = []
                for player, foe in (("lucas", "PKMN Trainer Dawn"), ("dawn", "PKMN Trainer Lucas")):
                    ids = self.doc_teams[(section, foe)]
                    for st in starters:
                        want = C.WEAK_TO[st]
                        tid = next((t for t in ids if want in {self.family[p["species"]] for p in trainers[t]["party"]}), None)
                        if tid is None:
                            raise SystemExit(f"{bid}: no {foe} team with {want} in {section}")
                        variants.append(OrderedDict(player_starter=st, player=player, trainer=tid))
            else:
                variants = []
                for label in C.NEW_BOSS_LABELS[bid]:
                    ids = self.doc_teams[(section, label)]
                    if len(ids) != 1:
                        raise SystemExit(f"{bid}: expected one {label} team in {section}, got {ids}")
                    variants.append(OrderedDict(player_starter=None, trainer=ids[0]))
            t0 = trainers[variants[0]["trainer"]]
            rec = OrderedDict(id=bid, name=name, kind=kind, location=t0["location"], area=t0["area"])
            rec.update(flags)
            if nz:
                rec["nzsav"] = nz
            rec["variants"] = variants
            rec["_after"] = after
            out.append(rec)
        for b in out:
            if b["id"] in C.NZSAV:
                b["nzsav"] = C.NZSAV[b["id"]]
            for v in b["variants"]:
                t = trainers[v["trainer"]]
                t["is_boss"] = True
                v["max_level"] = t["max_level"]
                v["party_size"] = len(t["party"])
            b["level_cap"] = max(v["max_level"] for v in b["variants"])
        self.bosses = out
        return out

    # ------------------------------------------------------------------ timeline

    def build_timeline(self):
        tl = [OrderedDict(type=e["type"], id=e["id"]) for e in self.base_game["timeline"]]
        for b in self.bosses:
            after = b.pop("_after", None)
            if not after:
                continue
            at = next(i for i, e in enumerate(tl) if (e["type"], e["id"]) == after)
            # after that location and any bosses already placed right after it
            j = at + 1
            while j < len(tl) and tl[j]["type"] == "boss":
                j += 1
            tl.insert(j, OrderedDict(type="boss", id=b["id"]))
        for i, e in enumerate(tl):
            e["order"] = (i + 1) * 10
        order = {(e["type"], e["id"]): e["order"] for e in tl}
        for b in self.bosses:
            b["order"] = order[("boss", b["id"])]
            b.move_to_end("variants")
        self.bosses.sort(key=lambda b: b["order"])
        locs = []
        for l in self.locations:
            l = json.loads(json.dumps(l), object_pairs_hook=OrderedDict)
            l["order"] = order[("location", l["id"])]
            locs.append(l)
        self.locations_out = locs
        self.timeline = tl

    # ------------------------------------------------------------------ special encounters

    def build_special(self):
        base = OrderedDict((s["id"], s) for s in self.rec("special_encounters"))
        out = [json.loads(json.dumps(base[k]), object_pairs_hook=OrderedDict) for k in base if k in C.KEEP_SPECIALS]
        for sid, typ, species, level, loc, area, req, notes, extra in C.SPECIALS:
            if loc not in self.loc_by_id:
                raise SystemExit(f"special {sid}: unknown location {loc}")
            area = area or self.main_area(loc)
            if self.area_loc.get(area) != loc:
                raise SystemExit(f"special {sid}: area {area} is not in {loc}")
            rec = OrderedDict(id=sid, type=typ, name=self.special_name(typ, species))
            rec["location"], rec["area"] = loc, area
            if isinstance(species, list):
                rec["species_options"] = species
            else:
                rec["species"] = species
            rec["level"] = level
            rec["requires"] = list(OrderedDict.fromkeys(self.loc_by_id[loc]["requires"] + req))
            rec["notes"] = notes
            rec.update(extra)
            rec["source"] = {"doc": "Special Events.txt"}
            out.append(rec)
        for t in R.parse_trades(self.docs["Trade Changes.txt"]):
            ctx = f"Trade Changes.txt:{t['line']}"
            loc = self.loc_by_name[R.key(t["location"])]
            sp = self.names.sp(t["species"], ctx)
            old = next((s for s in base.values() if s["type"] == "trade" and s["location"] == loc), None)
            rec = OrderedDict(id=f"trade_{sp}", type="trade", name=f"Trade: {self.sp_by_species[sp]['name']}",
                              location=loc, area=old["area"] if old else self.main_area(loc), species=sp, level=None,
                              requires=list(self.loc_by_id[loc]["requires"]),
                              notes=f"Trade a {t['requested']} for {t['nickname']} the {self.sp_by_species[sp]['name']}.",
                              requested_species=self.names.sp(t["requested"], ctx), nickname=t["nickname"],
                              held_item=self.names.it(t["item"], ctx), ivs=t["ivs"], nature=t["nature"].lower(),
                              source={"doc": "Trade Changes.txt"})
            out.append(rec)
        lorder = {l["id"]: l["order"] for l in self.locations_out}
        out.sort(key=lambda s: lorder.get(s.get("location"), 0))
        self.special = out
        return out

    def special_name(self, typ, species):
        if isinstance(species, list):
            names = [self.sp_by_species[s]["name"] for s in species]
            if typ == "gift_egg":
                return "Baby Pokémon Egg"
            if typ == "fossil":
                return "Fossils"
            return " / ".join(names)
        n = self.sp_by_species[species]["name"]
        return f"{n} Egg" if typ == "gift_egg" else n

    # ------------------------------------------------------------------ items

    def place(self, text, ctx):
        """Item Changes.txt's place names -> (location, area)."""
        t = re.sub(r"\s*\((?:Buyable|Hidden)\)\s*$", "", text.strip())
        k = t.lower()
        if k in C.PLACE_ALIASES:
            loc, area = C.PLACE_ALIASES[k]
        else:
            head = re.sub(r"\s*\(.*?\)\s*", " ", t).split(" - ")[0].strip()
            loc = self.loc_by_name.get(R.key(head))
            if loc is None and R.key(head).startswith("route"):
                loc = snake(head)
            if loc not in self.loc_by_id:
                loc = None
            area = None
            m = re.search(r"\((North|South|East|West)\)", t)
            if loc and m and f"{loc}_{m.group(1).lower()}" in self.area_loc:
                area = f"{loc}_{m.group(1).lower()}"
        if loc is None:
            self.warnings.append(f"{ctx}: cannot place {text!r}")
            return None, None
        return loc, area or self.main_area(loc)

    def build_items(self):
        items = []
        for it in self.rec("items"):
            it = OrderedDict(it)
            if it["id"] in R.ITEM_REPLACEMENTS:
                nid = R.ITEM_REPLACEMENTS[it["id"]]
                nv = C.NEW_ITEMS[nid]
                it = OrderedDict(id=nid, **{k: v for k, v in it.items() if k not in ("id", "name", "price", "pocket", "key_item", "description", "unlocks")})
                it.update(name=nv["name"], price=nv["price"], pocket=nv["pocket"], key_item=nv["key_item"], description=nv["description"])
            if it["id"] in ("poke_ball", "great_ball", "ultra_ball"):
                it["price"] = {"poke_ball": 50, "great_ball": 150, "ultra_ball": 300}[it["id"]]
            if re.fullmatch(r"tm\d\d", it["id"]):
                it["price"] = 0
            if it.get("machine") and self.machine_move.get(it["id"]) not in (None, it["machine"]["move"]):
                mv = self.machine_move[it["id"]]
                it["machine"] = OrderedDict(it["machine"], move=mv)
                it["description"] = next(m for m in self.moves if m["id"] == mv)["description"]
            items.append(it)
        self.items = items
        self.item_ids = {i["id"] for i in items}
        return items

    def build_item_locations(self):
        text = self.docs["Item Changes.txt"]
        base = self.rec("item_locations")
        plates = {i for i in self.item_ids if i.endswith("_plate")}
        removed = set(R.ITEM_REPLACEMENTS)
        out = [OrderedDict(x) for x in base if not re.fullmatch(r"(tm|hm)\d\d", x["item"]) and x["item"] not in plates and x["item"] not in removed]
        lreq = {l["id"]: l["requires"] for l in self.locations_out}
        # TMs and HMs: Item Changes.txt's table is every placement ("No TMs are available within Poké Marts")
        for tm, mname, where, how, changed, line in R.parse_tm_locations(text):
            ctx = f"Item Changes.txt:{line}"
            mid = self.names.mv(mname, ctx)
            if mid and self.machine_move.get(tm) != mid:
                self.doc_errors.append(f"{ctx}: {tm} teaches {self.machine_move.get(tm)}, the table says {mname}")
            loc, area = self.place(where, ctx)
            if not loc:
                continue
            req = list(lreq[loc])
            giver = re.match(r"Gift from (\w+)", how)
            if giver and giver.group(1) in C.LEADER_BADGE:
                req.append(f"badge:{C.LEADER_BADGE[giver.group(1)]}")
            rec = OrderedDict(item=tm, quantity=1, method="gift" if how.startswith("Gift") else "item_ball",
                              location=loc, area=area, requires=list(OrderedDict.fromkeys(req)), hint=f"{how} ({where})",
                              source={"doc": f"Item Changes.txt line {line}"})
            out.append(rec)
        # key items Renegade Platinum moved (*) or added (**)
        for name, where, how, marker, line in R.parse_key_items(text):
            if not marker:
                continue
            ctx = f"Item Changes.txt:{line}"
            iid = self.names.it(name, ctx)
            if not iid:
                continue
            out = [x for x in out if x["item"] != iid]
            loc, area = self.place(where, ctx)
            if not loc:
                continue
            req = list(lreq[loc]) + C.KEY_ITEM_GATES.get(name, [])
            out.append(OrderedDict(item=iid, quantity=1, method="hidden" if "hidden" in how else ("item_ball" if "ground" in how else "gift"),
                                   location=loc, area=area, requires=list(OrderedDict.fromkeys(req)), hint=how,
                                   source={"doc": f"Item Changes.txt line {line}"}))
        # the plates, from each type's Master Trainer after the Hall of Fame
        for m in re.finditer(r"^(\w+ Plate)\s{2,}(.+?)\s*$", text.split("Plate Locations", 1)[1].split("Key Items", 1)[0], re.M):
            ctx = "Item Changes.txt Plate Locations"
            iid = self.names.it(m.group(1), ctx)
            loc, area = self.place(m.group(2).split(" - ")[0], ctx)
            if iid and loc:
                out.append(OrderedDict(item=iid, quantity=1, method="gift", location=loc, area=area,
                                       requires=list(OrderedDict.fromkeys(lreq[loc] + ["flag:champion"])),
                                       hint=f"Beat the {m.group(1).split()[0]}-plate Master Trainer ({m.group(2)})",
                                       source={"doc": "Item Changes.txt Plate Locations"}))
        # held and evolution items the table places where Platinum had none
        have = {(x["item"], x["location"]) for x in out}
        for name, places, line in R.parse_item_locations(text):
            ctx = f"Item Changes.txt:{line}"
            iid = self.names.it(name, ctx)
            if not iid:
                continue
            for p in places:
                if p.startswith("attached to") or p.startswith("Trade for") or "Game Corner" in p:
                    continue
                loc, area = self.place(p, ctx)
                if not loc or (iid, loc) in have:
                    continue
                if "(Buyable)" in p:
                    price = 10000 if loc == "snowpoint_city" else next((i["price"] for i in self.items if i["id"] == iid), None)
                    rec = OrderedDict(item=iid, quantity=None, method="mart", location=loc, area=area, price=price)
                elif "(Hidden)" in p:
                    rec = OrderedDict(item=iid, quantity=1, method="hidden", location=loc, area=area)
                elif "NPC" in p or "Gift" in p:
                    rec = OrderedDict(item=iid, quantity=1, method="gift", location=loc, area=area)
                else:
                    rec = OrderedDict(item=iid, quantity=1, method="item_ball", location=loc, area=area)
                rec["requires"] = list(lreq[loc])
                rec["hint"] = p
                rec["source"] = {"doc": f"Item Changes.txt line {line}"}
                out.append(rec)
                have.add((iid, loc))
        lorder = {l["id"]: l["order"] for l in self.locations_out}
        located = [x for x in out if x.get("location")]
        located.sort(key=lambda x: lorder.get(x["location"], 0))
        self.item_locations = located + [x for x in out if not x.get("location")]
        return self.item_locations

    def build_tutors(self):
        out = []
        for t in self.rec("tutors"):
            t = OrderedDict(t)
            t["move"] = self.remap_move(t["move"])
            if "cost" in t and t["location"] in ("route_212", "snowpoint_city", "survival_area"):
                # NPC Changes.txt: every shard tutor now waits in the Route 212 house, free.
                t["location"], t["area"] = "route_212", "route_212_house"
                t["requires"] = list(self.loc_by_id["route_212"]["requires"])
                del t["cost"]
                t["notes"] = "Move tutor in the Route 212 house; free (NPC Changes.txt)."
            out.append(t)
        seen, uniq = set(), []
        for t in out:
            k = (t["move"], t["location"])
            if k not in seen:
                seen.add(k)
                uniq.append(t)
        self.tutors = uniq
        return uniq

    def build_sets(self):
        """Smogon's DPP sets, as Platinum has them, without options that use a replaced move."""
        base = self.base["sets"]
        species = OrderedDict()
        dropped = 0
        for sid, sets in base["species"].items():
            keep = []
            for s in sets:
                moves = [[m for m in slot if m not in R.MOVE_REPLACEMENTS] for slot in s["moves"]]
                if all(moves):
                    keep.append(OrderedDict(s, moves=moves))
                else:
                    dropped += 1
            if keep:
                species[sid] = keep
        body = OrderedDict((k, v) for k, v in base.items() if k not in ("schema_version", "kind", "game", "species"))
        body["notes"] = (base.get("notes", "") + " Renegade Platinum: sets with a move the hack replaced are left out "
                         f"({dropped} sets); the rest are Smogon's DPP sets, for Gen 4 mechanics.").strip()
        body["species"] = species
        self.doc("sets", body)

    # ------------------------------------------------------------------ obtainability

    def obtainable(self):
        got = set()
        for e in self.encounters:
            for m in e["methods"]:
                got |= {s["species"] for s in m["species"]}
        for s in self.special:
            if s.get("event_only"):
                continue
            got |= set(s.get("species_options") or [s["species"]])
        got.add("phione")  # bred from Manaphy (Special Events.txt)
        fams = {self.family[s] for s in got}
        return {s["id"] for s in self.species_out if s["family"] in fams}

    # ------------------------------------------------------------------ write

    def write_whole(self, variant):
        sp = json.loads(json.dumps(self.species_out), object_pairs_hook=OrderedDict)
        got = self.obtainable()
        for s in sp:
            s["obtainable"] = s["id"] in got
            s["version_exclusive"] = None
        self.doc("species", OrderedDict(species=sp))
        self.doc("learnsets", OrderedDict(learnsets=self.learnsets))
        self.doc("encounters", OrderedDict(encounters=self.encounters))
        self.doc("trainers", OrderedDict(trainers=self.trainers))
        self.doc("bosses", OrderedDict(bosses=self.bosses))
        loc_body = OrderedDict(regions=self.base["locations"]["regions"], locations=self.locations_out)
        self.doc("locations", loc_body)
        self.doc("special_encounters", OrderedDict(special_encounters=self.special))
        self.doc("items", OrderedDict(items=self.items))
        self.doc("item_locations", OrderedDict(item_locations=self.item_locations))
        self.doc("tutors", OrderedDict(tutors=self.tutors))

    def game_json(self, counts):
        src = self.lock["renegade_platinum"]
        g = OrderedDict(schema_version=2, kind="game", game=GAME, id=GAME, name="Pokémon Renegade Platinum", status="complete")
        g["hack"] = OrderedDict(base=BASE, version=src["version"], url="https://www.pokecommunity.com/threads/pok%C3%A9mon-renegade-platinum.389702/",
                                credits="Renegade Platinum by Drayano. Data from his documentation (v1.3.0), mirrored verbatim by "
                                        "zhenga8533's Renegade Platinum Wiki; base game data from pret's pokeplatinum.")
        g["mechanics"] = OrderedDict(type_chart="gen6_plus")
        g["timeline"] = self.timeline
        g["counts"] = counts
        g["sources"] = [
            OrderedDict(id="renegade_platinum_docs", url=src["url"], commit=src["commit"],
                        role="authoritative: Drayano's v1.3.0 documentation (data/documentation/*.txt, sha256 in sources.lock.json)"),
            OrderedDict(id="pokeapi", url=self.lock["pokeapi"]["url"], commit=self.lock["pokeapi"]["commit"],
                        role="the docs' Ultra Sun and Ultra Moon baseline: base stats, types, wild held items, move numbers, TM compatibility"),
            *self.base_game["sources"],
        ]
        return g

    def write(self, variant, gid):
        out = self.out / "games" / gid
        if out.exists():
            shutil.rmtree(out)
        (out / "patches").mkdir(parents=True)
        return out


def apportion(weights, total):
    """Integers proportional to weights that sum to total (largest remainder)."""
    s = sum(weights)
    if s == 0:
        return [0] * len(weights)
    raw = [w * total / s for w in weights]
    out = [math.floor(r) for r in raw]
    for i in sorted(range(len(raw)), key=lambda i: -(raw[i] - out[i]))[: total - sum(out)]:
        out[i] += 1
    return out


def build(B, offline=True):
    b = Build(B, offline)
    b.prepare()
    b.build_types()
    b.build_moves()
    b.build_machines()
    b.build_abilities()
    b.build_sets()
    whole = {}
    for variant, gid in (("complete", GAME), ("classic", CLASSIC)):
        b.build_species(variant)
        b.sp_by_species = {s["id"]: s for s in b.species_out}
        b.build_learnsets(variant)
        if variant == "complete":
            b.build_encounters()
            b.build_trainers()
            b.build_bosses()
            b.build_timeline()
            b.build_special()
            b.build_items()
            b.build_item_locations()
            b.build_tutors()
        b.write_whole(variant)
        whole[gid] = {k: json.loads(json.dumps(v), object_pairs_hook=OrderedDict) for k, v in b.files.items()}
    b.names.check()
    b.doc_errors = R.TYPOS + b.doc_errors
    if b.doc_errors:
        print(f"renegade_platinum: {len(b.doc_errors)} documentation inconsistencies (kept as the docs say):")
        for e in b.doc_errors:
            print("  doc:", e)
    for w in b.warnings:
        print("  warning:", w)
    # write the overlays
    res = O.Resolver(B.OUT)
    r = res.resolve(BASE)
    main = whole[GAME]
    counts = OrderedDict(species=len(main["species"]["species"]), locations=len(main["locations"]["locations"]),
                         encounter_tables=len(main["encounters"]["encounters"]),
                         special_encounters=len(main["special_encounters"]["special_encounters"]), items=len(main["items"]["items"]),
                         item_locations=len(main["item_locations"]["item_locations"]), trainers=len(main["trainers"]["trainers"]),
                         bosses=len(main["bosses"]["bosses"]), tutors=len(main["tutors"]["tutors"]))
    out = b.write("complete", GAME)
    patches, ops = OrderedDict(), OrderedDict()
    for logical in PATCHABLE + SHARED:
        patch = diff_patch(logical, res.file(r, logical), main[logical])
        if patch is None:
            continue
        B.dump(out / "patches" / f"{logical}.json", patch)
        patches[logical] = f"patches/{logical}.json"
        ops[logical] = "replace" if "replace" in patch else "upsert"
    g = b.game_json(counts)
    base_game = r.game
    own = OrderedDict((k, g[k]) for k in ("schema_version", "kind", "game", "id", "name", "status", "hack", "mechanics"))
    for k in ("timeline", "counts", "sources"):
        if base_game.get(k) != g[k]:
            own[k] = _merge_diff(base_game[k], g[k]) if isinstance(g[k], dict) else g[k]
    own["patches"] = patches
    B.dump(out / "game.json", own)
    print(f"{GAME}: patches " + ", ".join(f"{k}={v}" for k, v in ops.items()))
    # the Classic variant: a hack over Renegade Platinum that differs only in species and learnsets
    res = O.Resolver(B.OUT)
    rr = res.resolve(GAME)
    cl = whole[CLASSIC]
    out = b.write("classic", CLASSIC)
    patches, ops = OrderedDict(), OrderedDict()
    for logical in PATCHABLE + SHARED:
        if logical not in cl:
            continue
        have = res.file(rr, logical)
        if have is not None and _same(have, cl[logical], logical):
            continue
        patch = diff_patch(logical, have, cl[logical])
        if patch is None:
            continue
        B.dump(out / "patches" / f"{logical}.json", patch)
        patches[logical] = f"patches/{logical}.json"
        ops[logical] = "replace" if "replace" in patch else "upsert"
    cg = OrderedDict(schema_version=2, kind="game", game=CLASSIC, id=CLASSIC, name="Pokémon Renegade Platinum (Classic)", status="complete",
                     hack=OrderedDict(base=GAME, notes="The Classic patch: base stats, types and abilities as in Ultra Sun and Ultra Moon, "
                                                       "without the changes marked (Complete) in Pokemon Changes.txt."),
                     patches=patches)
    B.dump(out / "game.json", cg)
    print(f"{CLASSIC}: patches " + ", ".join(f"{k}={v}" for k, v in ops.items()))
    print(f"{GAME}: {', '.join(f'{k}={v}' for k, v in counts.items())}; {len(b.new_trainers)} trainers added, "
          f"{len(b.kept_trainers)} Platinum trainers the docs do not list kept")
    return b
