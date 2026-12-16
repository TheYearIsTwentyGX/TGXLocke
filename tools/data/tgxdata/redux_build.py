"""Builds Blaze Black 2 Redux and Volt White 2 Redux (and each one's Challenge Mode) as overlays on Black 2 and White 2.

The hack has no source tree, so the build starts from the already built Black 2 and White 2 data and applies
Drayano's documentation (v1.4.1, ``redux.py`` pins it) file by file into a whole game. ``hack_build.diff_patch``
then turns each whole file into the smallest patch over the base game, as for Renegade Platinum.

What each document changes:

- Pokemon Changes.txt: every species' level-up moves; abilities (three per species: two regular and the hidden
  one); the Complete patch's base stats and types; happiness, catch rates, EV yields, growth rates and the rest;
  extra TM, HM and tutor compatibility. The docs' baseline ("stats updated to match Gen VIII, Sword and Shield",
  "TM learnsets modified to match Sword and Shield's Moves and TRs", wild held items as in Sword and Shield) is
  read from PokeAPI at its pinned commit.
- Type Changes.txt and Important and General Information.txt: Fairy is added, and the chart is Gen 6's.
- Move Changes.txt: the 26 replaced moves, the five type changes and every other change "from vanilla Gen V".
- Evolution Changes.txt: trade evolutions become item (Link Cable) or level evolutions, and the rest.
- Wild Area Changes.txt: every wild table (species, levels and rates by method, season and sub-area), and the
  Hidden Grotto Guide.
- Trainer Changes.txt: every trainer's team, with the bosses' Challenge Mode teams and each section's
  Challenge Mode level shift.
- Item Changes.txt, Trade Changes.txt, Gift Pokemon.txt, Legendary Locations.txt: TM and item placements,
  the three trades, the gifts and statics (``redux_curated``).

Only the Complete patch is modelled; the Classic patch (no custom stats, types or abilities) and Easy Mode are not.
"""

import json
import math
import re
import shutil
from collections import OrderedDict, defaultdict

from . import overlay as O
from . import redux as R
from . import redux_curated as C
from . import typechart
from .hack_build import diff_patch, _merge_diff, _same
from .pokeapi import PokeAPI

PATCHABLE = ["species", "learnsets", "tutors", "locations", "encounters", "special_encounters", "items", "item_locations",
             "trainers", "bosses"]
SHARED = ["types", "moves", "abilities", "machines", "sets"]
SWSH = "sword-shield"
STAT_NAMES = {"hp": "hp", "attack": "atk", "defense": "def", "special-attack": "spa", "special-defense": "spd", "speed": "spe"}
GEN = {f"generation-{r}": i for i, r in enumerate(["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix"], start=1)}
DEFAULT_FORMES = {"Normal Forme", "Plant Forme", "Land Forme", "Regular Forme"}
GENDER_BYTE = {0.0: 0, 12.5: 31, 25.0: 63, 50.0: 127, 75.0: 191, 87.5: 225, 100.0: 254}
LAND_TERRAINS = {"Grass", "Cave", "Sand", "Sewer", "Floor", "Rooms", "Swamps", "Bridge", "Roof"}
EVOLUTION_ITEMS = {"fire_stone", "water_stone", "thunder_stone", "thunderstone", "leaf_stone", "moon_stone", "sun_stone",
                   "shiny_stone", "dusk_stone", "dawn_stone", "ice_stone", "link_cable", "old_sea_map", "kings_rock",
                   "metal_coat", "dragon_scale", "up_grade", "protector", "electirizer", "magmarizer", "dubious_disc",
                   "reaper_cloth", "razor_claw", "razor_fang", "prism_scale", "deep_sea_tooth", "deep_sea_scale"}


def snake(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower().replace("é", "e").replace("'", "")).strip("_")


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


def deep(x):
    return json.loads(json.dumps(x), object_pairs_hook=OrderedDict)


class Build:
    def __init__(self, B, gid, offline=True):
        self.B, self.out, self.gid = B, B.OUT, gid
        self.meta = C.GAMES[gid]
        self.version = self.meta["version"]
        self.base_id = self.meta["base"]
        self.docs = R.read_docs(offline)
        lock = json.loads(R.LOCK.read_text())
        self.lock = lock
        self.api = PokeAPI(lock["pokeapi"]["commit"], offline=offline)
        res = O.Resolver(self.out)
        r = res.resolve(self.base_id)
        self.base_game = r.game
        self.base = {k: res.file(r, k) for k in PATCHABLE + SHARED}
        self.warnings, self.doc_errors = [], []
        self.files = {}

    # ------------------------------------------------------------------ helpers

    def rec(self, logical):
        array = O.RECORD_KEYS[logical][0] if logical not in O.MAP_FILES else O.MAP_FILES[logical]
        return deep(self.base[logical][array])

    def doc(self, logical, body):
        h = OrderedDict((k, self.base[logical][k]) for k in ("schema_version", "kind") if k in self.base[logical])
        h["schema_version"] = 2
        if "game" in self.base[logical]:
            h["game"] = self.gid
        h.update(body)
        self.files[logical] = h

    def keep_header(self, logical, *drop):
        return OrderedDict((k, v) for k, v in self.base[logical].items() if k not in ("schema_version", "kind", "game") + drop)

    def remap(self, m):
        return R.MOVE_REPLACEMENTS.get(m, m)

    def mv(self, name, ctx):
        m = self.names.mv(name.strip().rstrip("*"), ctx)
        return self.remap(m) if m else None

    def in_version(self, sub):
        v = C.VERSION_SUBS.get(sub)
        return v is None or v == self.version

    # ------------------------------------------------------------------ names

    def prepare(self):
        self.species = self.rec("species")
        self.sp_by_id = {s["id"]: s for s in self.species}
        self.moves_base = self.rec("moves")
        new_moves = [{"id": m, "name": " ".join(w.capitalize() for w in m.split("_"))} for m in C.NEW_MOVES]
        new_moves.append({"id": "power_up_punch", "name": "Power-Up Punch"})
        items = self.rec("items") + [{"id": i, "name": v["name"]} for i, v in C.NEW_ITEMS.items()]
        self.names = R.Names(self.species, self.moves_base + new_moves, items, self.rec("abilities"))
        self.family = {s["id"]: s["family"] for s in self.species}
        self.locations = self.rec("locations")
        self.loc_by_id = {l["id"]: l for l in self.locations}
        self.loc_by_name = {R.key(l["name"]): l["id"] for l in self.locations}

    # ------------------------------------------------------------------ shared: types, moves, machines, abilities

    def build_types(self):
        base = self.base["types"]
        types = list(base["types"]) + [OrderedDict(id="fairy", name="Fairy", num=17)]
        # Important and General Information.txt: the Fairy type with "the changes to the Steel type introduced in
        # Gen VI" (Steel no longer resists Ghost and Dark): Gen 6's chart.
        g6 = typechart.chart("gen6_plus")
        order = [t["id"] for t in types]
        chart = OrderedDict((a, OrderedDict((d, float(g6[a][d])) for d in order)) for a in order)
        body = self.keep_header("types", "types", "chart", "era")
        body["era"] = "gen6_plus"
        body["types"] = types
        body["chart"] = chart
        self.doc("types", body)

    def new_move(self, mid, slot):
        r = self.api.resource("move", mid.replace("_", "-"))
        target, effect, flags = C.NEW_MOVES[mid]
        flav = [f for f in r.get("flavor_text_entries", []) if f["language"]["name"] == "en"]
        pick = next((f for f in flav if f["version_group"]["name"] == SWSH), flav[-1] if flav else None)
        name = next((n["name"] for n in r["names"] if n["language"]["name"] == "en"), mid)
        rec = OrderedDict(id=mid, num=slot["num"], name=name, type=r["type"]["name"], category=r["damage_class"]["name"],
                          power=r["power"] or 0, accuracy=r["accuracy"] or 0, pp=r["pp"], priority=r["priority"],
                          target=target, effect=effect, effect_chance=r["effect_chance"] or 0, flags=list(flags),
                          description=re.sub(r"\s+", " ", pick["flavor_text"]).strip() if pick else "")
        return rec

    def build_moves(self):
        mc = R.parse_move_changes(self.docs["Move Changes.txt"])
        out = []
        for m in self.moves_base:
            if m["id"] in R.MOVE_REPLACEMENTS:
                out.append(self.new_move(R.MOVE_REPLACEMENTS[m["id"]], m))
            else:
                out.append(OrderedDict(m))
        by = {R.key(m["name"]): m for m in out}
        by.update({R.key(m["id"]): m for m in out})
        for name, t in mc["types"].items():
            by[R.key(name)]["type"] = t
        self.move_mods = 0
        for raw, mods in mc["modifications"].items():
            name = raw.rstrip("*").strip()
            if raw.endswith("*") and not raw.endswith("**"):
                continue  # "*Not currently implemented ... due limitations with the Gen V engine" (Move Changes.txt:640)
            if self.names.moves.get(R.key(name)) in R.MOVE_REPLACEMENTS:
                self.doc_errors.append(f"Move Changes.txt: {name} is modified, but Redux replaced it with "
                                       f"{R.MOVE_REPLACEMENTS[self.names.moves[R.key(name)]]}; the change is moot")
                continue
            m = by.get(R.key(name))
            if m is None:
                raise SystemExit(f"Move Changes.txt: unknown move {raw!r}")
            for k, (old, new) in mods.items():
                new = new.rstrip("*").strip()  # footnote marks ("50**", Move Changes.txt:266)
                if k == "power":
                    m["power"] = int(new)
                elif k == "accuracy":
                    m["accuracy"] = 0 if new == "Never Miss" else int(new.rstrip("%"))  # 0: never misses, as in Black 2's data
                elif k == "pp":
                    m["pp"] = int(new)
                elif k == "priority":
                    m["priority"] = int(new)
                elif k == "type":
                    m["type"] = new.lower()
                elif k == "effect":
                    if "+1 Priority" in new:
                        m["priority"] = 1  # Esper Wing: "+1 Priority like Quick Attack"
                    pct = re.search(r"(\d+)%", new)
                    if pct:
                        m["effect_chance"] = int(pct.group(1))
                self.move_mods += 1
        self.moves = out
        self.move_ids = {m["id"] for m in out}
        body = self.keep_header("moves", "moves")
        body["moves"] = out
        self.doc("moves", body)

    def build_machines(self):
        self.tm_rows = R.parse_tms(self.docs["Item Changes.txt"])
        changed = {}
        for tm, old, new, loc, ch, line in self.tm_rows:
            ctx = f"Item Changes.txt:{line}"
            if new:
                changed[tm] = self.names.mv(new, ctx)
        out = []
        for m in self.rec("machines"):
            m = OrderedDict(m)
            m["move"] = changed.get(m["item"]) or self.remap(m["move"])
            out.append(m)
        for tm, old, new, loc, ch, line in self.tm_rows:
            want = self.names.mv(new or old, f"Item Changes.txt:{line}")
            got = next(m["move"] for m in out if m["item"] == tm)
            if want and self.remap(want) != got:
                self.doc_errors.append(f"Item Changes.txt:{line}: {tm} is {got}, the table says {new or old}")
        self.changed_tms = set(changed)
        self.machines = out
        self.machine_move = {m["item"]: m["move"] for m in out}
        body = self.keep_header("machines", "machines")
        body["machines"] = out
        self.doc("machines", body)

    def build_abilities(self):
        self.doc("abilities", self.keep_header("abilities"))

    def build_sets(self):
        """Smogon's BW sets, without the options that use a move Redux replaced."""
        base = self.base["sets"]
        species, dropped = OrderedDict(), 0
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
        body = self.keep_header("sets", "species")
        body["notes"] = (base.get("notes", "") + " Redux: sets with a move the hack replaced are left out "
                         f"({dropped} sets); the rest are Smogon's Black and White sets, for vanilla Gen 5.").strip()
        body["species"] = species
        self.doc("sets", body)

    # ------------------------------------------------------------------ species and learnsets

    def swsh(self, dex):
        p = self.api.resource("pokemon", dex)
        types = [t["type"]["name"] for t in sorted(p["types"], key=lambda t: t["slot"])]
        for pt in sorted(p.get("past_types") or [], key=lambda x: GEN[x["generation"]["name"]]):
            if GEN[pt["generation"]["name"]] >= 8:
                types = [t["type"]["name"] for t in sorted(pt["types"], key=lambda t: t["slot"])]
                break
        stats = {STAT_NAMES[s["stat"]["name"]]: s["base_stat"] for s in p["stats"]}
        for ps in sorted(p.get("past_stats") or [], key=lambda x: GEN[x["generation"]["name"]]):
            if GEN[ps["generation"]["name"]] >= 8:
                stats.update({STAT_NAMES[s["stat"]["name"]]: s["base_stat"] for s in ps["stats"]})
                break
        held = {}
        for h in p.get("held_items") or []:
            for vd in h["version_details"]:
                if vd["version"]["name"] == "sword":
                    held[snake(h["item"]["name"])] = vd["rarity"]
        learn, anywhere = defaultdict(set), set()
        for mv in p["moves"]:
            mid = snake(mv["move"]["name"])
            for vd in mv["version_group_details"]:
                if vd["version_group"]["name"] == SWSH:
                    learn[vd["move_learn_method"]["name"]].add(mid)
                if vd["move_learn_method"]["name"] in ("machine", "tutor"):
                    anywhere.add(mid)
        return types, stats, held, learn, anywhere

    def build_species(self):
        pc = R.parse_pokemon_changes(self.docs["Pokemon Changes.txt"])
        item_ids = {i["id"] for i in self.rec("items")} | set(C.NEW_ITEMS)
        out, self.level_up, self.compat = [], {}, defaultdict(set)
        self.tutor_extra, self.special_extra, self.all_machines = defaultdict(set), defaultdict(set), set()
        self.swsh_learn, self.any_learn = {}, {}
        self.stat_mismatch = []
        for s in self.species:
            s = deep(s)
            types, stats, held, learn, anywhere = self.swsh(s["dex"])
            self.swsh_learn[s["id"]], self.any_learn[s["id"]] = learn, anywhere
            s["types"] = [t for i, t in enumerate(types) if t not in types[:i]]
            s["base_stats"] = OrderedDict((k, stats[k]) for k in ("hp", "atk", "def", "spa", "spd", "spe"))
            # wild held items as in Sword: 50% common, 5% rare, 1% very rare (Gen 5's three slots)
            hi = OrderedDict()
            for it, rar in sorted(held.items(), key=lambda x: -x[1]):
                iid = self.names.items.get(R.key(it))
                if iid not in item_ids:
                    continue  # "Pokémon who may hold an item ... that doesn't exist in Black 2 and White 2 will not hold anything"
                slot = "common" if rar >= 50 else "rare" if rar >= 5 else "very_rare"
                hi.setdefault(slot, iid)
            s["held_items"] = hi
            entry = pc.get(s["dex"])
            if entry is None:
                raise SystemExit(f"Pokemon Changes.txt has no entry for #{s['dex']} {s['id']}")
            ctx = f"Pokemon Changes.txt:{entry['line']} {entry['name']}"
            for field, var, forme, body, line in entry["blocks"]:
                if var == "classic" or (forme and forme not in DEFAULT_FORMES):
                    continue
                if field == "Ability":
                    old, new = R.old_new(body, line)
                    parts = [x.strip() for x in new.split("/")]
                    ab = [self.names.ab(x.rstrip("*"), ctx) if x not in ("-", "None") else None for x in parts]
                    regular = [a for a in ab[:2] if a]
                    s["abilities"] = list(OrderedDict.fromkeys(regular))
                    s["hidden_ability"] = ab[2] if len(ab) > 2 else None
                elif field == "Base Stats":
                    old, new = R.old_new(body, line)
                    if old:
                        o = R.stats_of(old, line)
                        if o != dict(s["base_stats"]):
                            self.stat_mismatch.append(f"Pokemon Changes.txt:{line}: {s['id']} 'Old' {o} vs Sword and Shield {dict(s['base_stats'])}")
                    s["base_stats"] = OrderedDict((k, v) for k, v in R.stats_of(new, line).items())
                elif field == "Type":
                    _, new = R.old_new(body, line)
                    s["types"] = list(OrderedDict.fromkeys(t.strip().lower() for t in new.split("/")))
                elif field == "Base Happiness":
                    s["base_friendship"] = int(R.old_new(body, line)[1])
                elif field == "Catch Rate":
                    s["catch_rate"] = int(R.old_new(body, line)[1])
                elif field == "Base Experience":
                    s["base_exp"] = int(R.old_new(body, line)[1])
                elif field == "EVs":
                    new = R.old_new(body, line)[1]
                    s["ev_yield"] = OrderedDict((R.STAT_KEYS[k], int(v)) for v, k in re.findall(r"(\d+) (HP|Atk|Def|SAtk|SDef|Spd)", new) if int(v))
                elif field == "Growth Rate":
                    m = re.search(r"'([a-z ]+)'", body[0])
                    s["growth_rate"] = {"fast": "fast", "medium fast": "medium_fast", "medium slow": "medium_slow", "slow": "slow",
                                        "erratic": "erratic", "fluctuating": "fluctuating"}[m.group(1)]
                elif field == "Gender Ratio":
                    new = R.old_new(body, line)[1]
                    f = float(re.search(r"([\d.]+)% Female", new).group(1))
                    s["female_percent"] = f
                    s["gender_ratio_byte"] = GENDER_BYTE[f]
                elif field == "Held Item":
                    m = re.fullmatch(r"Now holds an? (.+?) with a 100% rate\.", body[0].strip())
                    iid = self.names.it(m.group(1), ctx)
                    s["held_items"] = OrderedDict(common=iid, rare=iid)
                elif field == "Held Item Removed":
                    what = re.fullmatch(r"No longer found carrying (?:an? |any )?(.+?)\.", body[0]).group(1)
                    if what == "Berries":
                        drop = {k for k, v in s["held_items"].items() if v.endswith("_berry")}
                    else:
                        iid = self.names.it(what, ctx)
                        drop = {k for k, v in s["held_items"].items() if v == iid}
                    for k in drop:
                        del s["held_items"][k]
                elif field == "Level Up":
                    lu = []
                    for lv, mname in R.level_up_of(body, line):
                        mid = self.mv(mname, ctx)
                        if mid:
                            lu.append([lv, mid])
                    self.level_up[s["id"]] = lu
                elif field == "Moves":
                    for b in body:
                        kind, item, mname = R.compat_of(b, line)
                        if kind == "all":
                            self.all_machines.add(s["id"])
                            continue
                        mid = self.mv(mname, ctx)
                        if kind == "machine":
                            if self.machine_move.get(item) != mid:
                                self.doc_errors.append(f"{ctx}: {item} is {self.machine_move.get(item)}, not {mname}")
                            self.compat[s["id"]].add(item)
                        elif mid == "draco_meteor":
                            self.special_extra[s["id"]].add(mid)
                        else:
                            self.tutor_extra[s["id"]].add(mid)
                elif field == "Evolution":
                    pass  # the same changes as Evolution Changes.txt, which apply_evolutions reads
                else:
                    raise SystemExit(f"{ctx}: unknown field {field!r}")
            if s["id"] not in self.level_up:
                raise SystemExit(f"{ctx}: no level-up moves")
            out.append(s)
        for dex, name, old, new, line in R.parse_type_changes(self.docs["Type Changes.txt"]):
            s = next(x for x in out if x["dex"] == dex)
            if s["types"] != new:
                self.doc_errors.append(f"Type Changes.txt:{line}: {name} is {s['types']} after Pokemon Changes.txt, the table says {new}")
        self.apply_evolutions(out)
        self.species_out = out
        self.sp_by_species = {s["id"]: s for s in out}

    def apply_evolutions(self, species):
        by_id = {s["id"]: s for s in species}
        seen = set()
        self.evolution_changes = 0
        for dex, name, kind, target, value, line in R.parse_evolution_changes(self.docs["Evolution Changes.txt"]):
            ctx = f"Evolution Changes.txt:{line}"
            sid, tid = self.names.sp(name, ctx), self.names.sp(target, ctx)
            if not sid or not tid:
                continue
            evos = by_id[sid]["evolutions"]
            if kind == "item":
                new = OrderedDict(to=tid, method="item", item=self.names.it(value, ctx))
            elif kind in ("level", "extra_level"):
                new = OrderedDict(to=tid, method="level", level=value)
            elif kind == "gender_level":
                new = OrderedDict(to=tid, method="level", level=value[0], condition=value[1])
            elif kind == "friendship":
                new = OrderedDict(to=tid, method="friendship")
            elif kind == "move":
                new = OrderedDict(to=tid, method="level", condition=f"knows_{self.mv(value, ctx)}")
            elif kind == "party":
                new = OrderedDict(to=tid, method="level", condition=f"party_{self.names.sp(value, ctx)}")
            else:
                raise SystemExit(f"{ctx}: {kind}")
            order = [e["to"] for e in evos]
            if kind == "extra_level" or (sid, tid) in seen:
                evos.append(new)  # "in addition to its normal evolution method", or a second rule for the same target
            else:
                evos[:] = [e for e in evos if e["to"] != tid] + [new]
            evos.sort(key=lambda e: order.index(e["to"]) if e["to"] in order else 99)
            seen.add((sid, tid))
            self.evolution_changes += 1

    def build_learnsets(self):
        base = self.rec("learnsets")
        out = OrderedDict()
        for s in self.species_out:
            sid = s["id"]
            ls = OrderedDict(level_up=self.level_up[sid])
            learn, anywhere = self.swsh_learn[sid], self.any_learn[sid]
            in_swsh = bool(learn)
            b = base[sid]
            mach = []
            for m in self.machines:
                it, mv = m["item"], m["move"]
                if sid in self.all_machines or it in self.compat[sid]:
                    ok = True
                elif it.startswith("hm"):
                    ok = it in b["machines"]
                elif in_swsh:
                    # "TM learnsets modified to match Sword and Shield's Moves and TRs" (Pokemon Changes.txt)
                    ok = mv in learn.get("machine", ())
                elif it in self.changed_tms:
                    ok = mv in anywhere  # not in Sword and Shield: any game's TM or tutor for the new move
                else:
                    ok = it in b["machines"]  # not in Sword and Shield: Black 2's compatibility
                if ok:
                    mach.append(it)
            ls["machines"] = mach
            ls["tutor"] = list(OrderedDict.fromkeys([self.remap(x) for x in b["tutor"]] + sorted(self.tutor_extra[sid])))
            ls["egg"] = list(OrderedDict.fromkeys(self.remap(x) for x in b["egg"]))
            if "egg_moves_from" in b:
                ls["egg_moves_from"] = b["egg_moves_from"]
            st = [self.remap(x) for x in (b.get("special_tutor") or [])]
            st += sorted(self.special_extra[sid] - set(st))
            if st:
                ls["special_tutor"] = st
            out[sid] = ls
        self.learnsets = out

    # ------------------------------------------------------------------ places and encounters

    def build_locations(self):
        wild = R.parse_wild(self.docs["Wild Area Changes.txt"])
        self.wild = wild
        for line, sp, label in wild["moved"]:
            self.doc_errors.append(f"Wild Area Changes.txt:{line}: {sp} sits under the left column but makes both columns "
                                   f"100% only in the right one; read as {label}")
        base_areas = {a["id"]: (l["id"], a) for l in self.locations for a in l["areas"]}
        new_areas = defaultdict(OrderedDict)  # location -> area id -> record
        self.area_of_table = {}
        for a in wild["areas"]:
            if a["name"] not in C.WILD_AREAS:
                raise SystemExit(f"Wild Area Changes.txt:{a['line']}: no place for {a['name']!r}")
            loc, area, aname, seasons = C.WILD_AREAS[a["name"]]
            last = None
            for t in a["tables"]:
                if t["terrain"] in ("Special Event", "Hidden Grotto"):
                    continue
                tokens = [x for x in [t["kind"]] + (t["qual"] or "").split(", ") if x]
                sub = [x for x in tokens if x not in C.METHOD_TOKENS and x != "Event Encounter"]
                if t["terrain"] == "Roof":
                    continue  # Dragonspiral Tower's roof: the version dragons, special encounters
                tseasons = seasons
                place_sub = None
                for x in sub:
                    if x in C.SEASON_QUALS:
                        tseasons = C.SEASON_QUALS[x]
                    elif R.key(x) == R.key(self.loc_by_id[loc]["name"]) or R.key(x) == R.key(a["name"]):
                        pass
                    else:
                        place_sub = x
                if area is None:
                    keyname = place_sub if place_sub is not None else last
                    if (a["name"], keyname) not in C.SUB_AREAS:
                        raise SystemExit(f"Wild Area Changes.txt:{t['line']}: no sub-area {keyname!r} in {a['name']!r}")
                    aid, an, req = C.SUB_AREAS[(a["name"], keyname)]
                    last = keyname
                else:
                    if place_sub is not None:
                        raise SystemExit(f"Wild Area Changes.txt:{t['line']}: unexpected sub-area {place_sub!r} in {a['name']!r}")
                    aid, an, req = area, aname, []
                if aid not in new_areas[loc]:
                    rec = OrderedDict(id=aid, name=an, map=base_areas[aid][1].get("map") if aid in base_areas else None,
                                      has_wild_encounters=True)
                    if req:
                        rec["requires"] = list(req)
                    new_areas[loc][aid] = rec
                self.area_of_table[id(t)] = (loc, aid, tseasons)
        out = []
        for l in self.locations:
            l = deep(l)
            if l["id"] in C.RENAME:
                l["name"] = C.RENAME[l["id"]]
            if l["id"] in C.MOVE_LOCATIONS:
                _, req, post = C.MOVE_LOCATIONS[l["id"]]
                l["requires"], l["postgame"] = list(req), post
            if l["id"] in new_areas:
                doc_ids = set(new_areas[l["id"]])
                dropped = [a["id"] for a in l["areas"] if a.get("has_wild_encounters") and a["id"] not in doc_ids]
                if dropped:
                    self.warnings.append(f"{l['id']}: Black 2's wild areas {dropped} have no Redux table; left out")
                kept = [a for a in l["areas"] if not a.get("has_wild_encounters") and a["id"] not in doc_ids]
                l["areas"] = list(new_areas[l["id"]].values()) + kept
                l["encounter_areas"] = list(new_areas[l["id"]])
            elif l.get("encounter_areas"):
                self.warnings.append(f"{l['id']}: Wild Area Changes.txt has no tables; Black 2's are left out")
                l["areas"] = [dict(a, has_wild_encounters=False) for a in l["areas"]]
                l["encounter_areas"] = []
            out.append(l)
        for lid, name, kind, after, req, post in C.NEW_LOCATIONS:
            rec = OrderedDict(id=lid, name=name, region="unova", kind=kind, requires=list(req), postgame=post,
                              encounter_areas=[], areas=[OrderedDict(id=lid, name=name, map=None, has_wild_encounters=False)])
            out.insert(next(i for i, l in enumerate(out) if l["id"] == after) + 1, rec)
        self.locations_out = out
        self.loc_by_id = {l["id"]: l for l in out}
        self.area_loc = {a["id"]: l["id"] for l in out for a in l["areas"]}

    def method_of(self, t):
        tokens = [x for x in [t["kind"]] + (t["qual"] or "").split(", ") if x]
        mtok = next((x for x in tokens if x in C.METHOD_TOKENS), "Normal")
        if t["terrain"] in ("Surf", "Fish"):
            return C.WATER[(t["terrain"], "Dark Spot" if mtok.startswith("Dark Spot") else "Normal")]
        if t["terrain"] not in LAND_TERRAINS:
            raise SystemExit(f"Wild Area Changes.txt:{t['line']}: unknown terrain {t['terrain']!r}")
        if mtok in ("Normal", "Dark Spot"):
            return "land"
        return C.METHOD_TOKENS[mtok]

    def build_encounters(self):
        methods_req = {m["id"]: m["requires"] for m in self.base_game["encounter_methods"]}
        notes = {"rustling_grass": "Rustling grass: a phenomenon; walk into the shaking grass.",
                 "dust_cloud": "Dust cloud: a phenomenon in caves; walk into it.",
                 "shadows": "A flying Pokémon's shadow on a bridge: a phenomenon; walk into it.",
                 "rippling_water": "Rippling water: a phenomenon on water; surf into it.",
                 "fishing_bubbles": "Fishing in rippling water: cast the Super Rod into a phenomenon spot.",
                 "dark_grass": "Dark grass: double battles can happen here."}
        tables = OrderedDict()  # (loc, area) -> OrderedDict((method, conditions) -> method record)
        self.rescaled = 0
        for a in self.wild["areas"]:
            for t in a["tables"]:
                if id(t) not in self.area_of_table:
                    continue
                loc, aid, seasons = self.area_of_table[id(t)]
                method = self.method_of(t)
                ctx = f"Wild Area Changes.txt:{t['line']}"
                rows = []
                for spn, lo, hi, rate, line in t["rows"]:
                    if not rate.isdigit():
                        continue  # a special encounter listed in the table (Volcarona): redux_curated has it
                    sid = self.names.sp(spn, f"Wild Area Changes.txt:{line}")
                    if sid:
                        rows.append((sid, lo, hi, int(rate)))
                if not rows:
                    continue
                merged = OrderedDict()
                for sid, lo, hi, r in rows:
                    if sid in merged:
                        m = merged[sid]
                        merged[sid] = (min(m[0], lo), max(m[1], hi), m[2] + r)
                    else:
                        merged[sid] = (lo, hi, r)
                total = sum(v[2] for v in merged.values())
                rates = [v[2] for v in merged.values()]
                approx = total != 100
                if approx:
                    self.rescaled += 1
                    self.doc_errors.append(f"{ctx}: {a['name']} {t['label']} rates sum to {total}; rescaled to 100")
                    rates = apportion(rates, 100)
                for season in (seasons or [None]):
                    cond = [f"season:{season}"] if season else None
                    m = OrderedDict(method=method)
                    if cond:
                        m["conditions"] = cond
                    m["requires"] = list(methods_req.get(method, []))
                    if approx:
                        m["approximate"] = True
                    note = notes.get(method)
                    if approx:
                        note = ((note + " ") if note else "") + f"The docs' rates sum to {total}%; scaled to 100."
                    if note:
                        m["notes"] = note
                    m["species"] = [OrderedDict(species=sid, rate=r, min_level=v[0], max_level=v[1])
                                    for (sid, v), r in sorted(zip(merged.items(), rates), key=lambda x: -x[1]) if r > 0]
                    key = (method, tuple(cond or ()))
                    slot = tables.setdefault((loc, aid), OrderedDict())
                    if key in slot:
                        raise SystemExit(f"{ctx}: a second {method} {cond} table for {aid}")
                    slot[key] = m
        out = []
        for (loc, aid), ms in tables.items():
            area = next(x for x in self.loc_by_id[loc]["areas"] if x["id"] == aid)
            out.append(OrderedDict(area=aid, location=loc, variant="default", requires=list(area.get("requires", [])),
                                   methods=list(ms.values())))
        self.encounters = out

    # ------------------------------------------------------------------ trainers and bosses

    def trainer_name(self, label):
        lab = label.strip()
        if lab.isupper():
            words = lab.title().replace(" And ", " and ")
            for pre in ("Leader ", "Champion ", "Subway Bosses "):
                if words.startswith(pre):
                    return words[len(pre):]
            return words
        parts = lab.split()
        for sep in (" & ", " and "):
            if sep in lab:
                head, tail = lab.split(sep, 1)
                return f"{head.split()[-1]}{sep}{tail}"
        return parts[-1]

    def trainer_class(self, label):
        lab = label.strip()
        if lab.isupper():
            if lab.startswith("LEADER "):
                return "Leader"
            if lab.startswith("CHAMPION "):
                return "Champion"
            return "Pokémon Trainer"
        name = self.trainer_name(lab)
        cls = lab[: len(lab) - len(name)].strip()
        return cls or "Pokémon Trainer"

    def party_mon(self, p, boss, ctx):
        sid = self.names.sp(p["sp"], ctx)
        if sid in (None,):
            return None
        m = OrderedDict(species=sid, level=p["lv"])
        for n in p["moves"]:
            if n.startswith('"'):  # Psychic Micki's Banette knows "Grab" (Trainer Changes.txt:1806), no move
                self.doc_errors.append(f"{ctx}: {p['sp']} knows {n}, which is no move; left out")
        moves = [x for x in (self.mv(n, ctx) for n in p["moves"] if not n.startswith('"')) if x]
        m["moves"] = list(OrderedDict.fromkeys(moves))[:4]
        m["moves_custom"] = True
        # "Stronger Trainers have their Pokémon's IV's set to 30/31 across the board" (Trainer Changes.txt:16)
        m["iv"] = 30 if boss else None
        m["ability"] = self.names.ab(p["ability"].rstrip("*").strip(), ctx)
        m["gender"] = None
        m["nature"] = None
        if p["item"]:
            m["held_item"] = self.names.it(p["item"], ctx)
        return m

    def build_trainers(self):
        secs = R.parse_trainers(self.docs["Trainer Changes.txt"])
        self.sections = secs
        normal, challenge = OrderedDict(), OrderedDict()   # id -> record
        self.doc_ids = defaultdict(list)    # (section, label, sub, mode) -> [(starter, id)]
        self.challenge_shift = {}           # id -> level shift for trainers with no Challenge team
        used = set()
        for sec in secs:
            name = sec["section"]
            if name in C.SKIP_SECTIONS:
                continue
            if name not in C.SECTIONS:
                raise SystemExit(f"Trainer Changes.txt:{sec['line']}: cannot place section {name!r}")
            loc = C.SECTIONS[name]
            pending = defaultdict(list)  # (label, sub) -> normal ids awaiting a Challenge pair, in order
            for tr in sec["trainers"]:
                if not self.in_version(tr["sub"]):
                    continue
                if any(p["sp"] in C.PROP_SPECIES for v in tr["variants"] for p in v["party"]):
                    self.warnings.append(f"Trainer Changes.txt:{tr['line']}: {tr['label']} uses Pokéstar props; left out")
                    continue
                if tr["by_version"]:
                    tr = dict(tr, label=tr["by_version"][self.version])
                for v in tr["variants"]:
                    if not v["party"]:
                        continue
                    ctx = f"Trainer Changes.txt:{tr['line']}"
                    party = []
                    for p in v["party"]:
                        fix = C.DOC_FIXES.get((name, tr["label"], p["sp"], p["lv"]))
                        if fix is not None:
                            p = dict(p, lv=fix)
                        mon = self.party_mon(p, tr["boss"], ctx)
                        if mon:
                            party.append(mon)
                    key = (tr["label"], tr["sub"])
                    pair_label = C.CHALLENGE_PAIRS.get(tr["label"], tr["label"])
                    if tr["mode"] == "challenge" and pending.get((pair_label, tr["sub"])):
                        tid = pending[(pair_label, tr["sub"])].pop(0)
                    else:
                        base_id = f"{snake(tr['label'])}_{loc}" + (f"_{v['starter']}" if v["starter"] else "")
                        tid, n = base_id, 2
                        while tid in used:
                            tid, n = f"{base_id}_{n}", n + 1
                        used.add(tid)
                        if tr["mode"] == "normal":
                            pending[key].append(tid)
                    rec = OrderedDict(id=tid, name=self.trainer_name(tr["label"]), class_id=snake(self.trainer_class(tr["label"])),
                                      class_name=self.trainer_class(tr["label"]), location=loc, area=None,
                                      double_battle=tr["battle"] in ("double", "triple", "rotation", "tag"), is_boss=False,
                                      items=[], max_level=max(p["level"] for p in party), party=party)
                    note = {"triple": "A triple battle.", "rotation": "A rotation battle.", "tag": "A tag battle: you fight with a partner."}.get(tr["battle"])
                    if name in C.POSTGAME_SECTIONS:
                        note = ((note + " ") if note else "") + "After the Hall of Fame."
                    if note:
                        rec["notes"] = note
                    rec["source"] = OrderedDict(doc=f"Trainer Changes.txt:{tr['line']}")
                    self.doc_ids[(name, tr["label"], tr["sub"], tr["mode"])].append((v["starter"], tid))
                    if tr["mode"] == "challenge":
                        challenge[tid] = rec
                    else:
                        normal[tid] = rec
                        if tr["mode"] is None:
                            self.challenge_shift[tid] = tr["shift"] or 0
        # Black 2's first Hugh battle (Aspertia City) is not in the docs: its teams stay, with Redux's abilities.
        for t in self.rec("trainers"):
            if t["id"] in ("rival", "rival_2", "rival_3"):
                t = deep(t)
                for p in t["party"]:
                    p["ability"] = (self.sp_by_species[p["species"]]["abilities"] or [None])[0]
                    p["moves"] = [self.remap(m) for m in p["moves"]]
                t["notes"] = "Not in Redux's Trainer Changes.txt; Black 2's team, with Redux's abilities."
                normal[t["id"]] = t
                self.challenge_shift[t["id"]] = 1  # Aspertia City's section: "+1 on Challenge mode"
        self.trainers = list(normal.values())
        self.challenge_teams = challenge

    def challenge_trainers(self):
        """Challenge Mode: the bosses' own teams, and every other team's levels raised by its section's shift."""
        out = []
        for t in self.trainers:
            if t["id"] in self.challenge_teams:
                rec = deep(self.challenge_teams[t["id"]])
                rec["is_boss"] = t["is_boss"]
                out.append(rec)
                continue
            rec = deep(t)
            k = self.challenge_shift.get(t["id"], 0)
            if k:
                for p in rec["party"]:
                    p["level"] = min(100, p["level"] + k)
                rec["max_level"] = max(p["level"] for p in rec["party"])
            out.append(rec)
        ids = {t["id"] for t in out}
        for tid, rec in self.challenge_teams.items():
            if tid not in ids:  # a Challenge-only battle (Lance)
                out.append(deep(rec))
        return out

    def find_team(self, section, label, sub, mode):
        hits = []
        for (s, l, sb, md), ids in self.doc_ids.items():
            if s == section and l == label and (sub is None or sb == sub) and md in mode:
                hits += ids
        return hits

    def boss_record(self, spec, trainers, challenge):
        bid, name, kind, section, label, sub, extra, nzn, nzc, anchor = spec
        base = {b["id"]: b for b in self.rec("bosses")}
        modes = ("challenge", None) if challenge else ("normal", None)
        ids = self.find_team(section, label, sub, modes)
        if challenge and not ids:
            ids = self.find_team(section, label, sub, ("normal",))
        if challenge:  # a Challenge team keeps its Normal counterpart's id
            ids = [(st, tid) for st, tid in ids if tid in trainers]
        if not ids:
            raise SystemExit(f"boss {bid}: no {label!r} team in {section!r} (sub {sub!r})")
        variants = [OrderedDict(player_starter=st, trainer=tid) for st, tid in ids]
        if len({v["player_starter"] for v in variants}) != len(variants):
            raise SystemExit(f"boss {bid}: several teams for one player: {ids}")
        t0 = trainers[ids[0][1]]
        if bid in base:
            rec = OrderedDict((k, v) for k, v in base[bid].items() if k not in ("variants", "level_cap", "order", "nzsav"))
            rec["location"] = t0["location"]
        else:
            rec = OrderedDict(id=bid, name=name, kind=kind, location=t0["location"], area=None)
        rec["kind"] = kind
        rec.update(extra)
        if kind == "mini_boss":
            rec.pop("badge", None)
            rec.pop("gym", None)
        nz = nzc if challenge else nzn
        if nz:
            rec["nzsav"] = nz
        for v in variants:
            t = trainers[v["trainer"]]
            t["is_boss"] = True
            v["max_level"] = t["max_level"]
            v["party_size"] = len(t["party"])
        rec["level_cap"] = max(v["max_level"] for v in variants)
        rec["variants"] = variants
        rec["_after"] = anchor
        return rec

    def build_bosses(self, trainers, challenge):
        trainers = {t["id"]: t for t in trainers}
        base = self.rec("bosses")
        out = []
        for b in base:
            if b["id"] in C.KEEP_BOSSES:
                b = deep(b)
                for v in b["variants"]:
                    v["max_level"] = trainers[v["trainer"]]["max_level"]
                b["level_cap"] = max(v["max_level"] for v in b["variants"])
                b["nzsav"] = "r0_c" if challenge else "r0_n"
                b["notes"] = "Redux's documents give no team for this battle; this is Black 2's team."
                b["_after"] = None
                out.append(b)
        specs = list(C.BOSSES)
        specs += [(f"weather_{bid}", name, "mini_boss", "Victory Road", label, "Weather Trainers and Lance", {"optional": True},
                   nz, nz, ("location", "victory_road")) for bid, name, label, nz in C.WEATHER_TRAINERS]
        if challenge:
            specs += C.CHALLENGE_ONLY_BOSSES
        for spec in specs:
            out.append(self.boss_record(spec, trainers, challenge))
        for b in out:
            for v in b["variants"]:
                trainers[v["trainer"]]["is_boss"] = True
        return out

    # ------------------------------------------------------------------ timeline

    def build_timeline(self, bosses):
        tl = [OrderedDict(type=e["type"], id=e["id"]) for e in self.base_game["timeline"]
              if not (e["type"] == "boss" and e["id"] in C.DROP_BOSSES)]
        for lid, _, _, after, _, _ in C.NEW_LOCATIONS:
            at = next(i for i, e in enumerate(tl) if (e["type"], e["id"]) == ("location", after))
            tl.insert(at + 1, OrderedDict(type="location", id=lid))
        for lid, (after, _, _) in C.MOVE_LOCATIONS.items():
            tl = [e for e in tl if (e["type"], e["id"]) != ("location", lid)]
            at = next(i for i, e in enumerate(tl) if (e["type"], e["id"]) == ("location", after))
            tl.insert(at + 1, OrderedDict(type="location", id=lid))
        placed = set()
        have = {(e["type"], e["id"]) for e in tl}
        for b in bosses:
            after = b.pop("_after", None)
            if ("boss", b["id"]) in have and not after:
                continue
            tl = [e for e in tl if (e["type"], e["id"]) != ("boss", b["id"])]
            if not after:
                raise SystemExit(f"boss {b['id']} has no place in the timeline")
            j = next(i for i, e in enumerate(tl) if (e["type"], e["id"]) == after) + 1
            while j < len(tl) and tl[j]["type"] == "boss" and tl[j]["id"] in placed:
                j += 1
            tl.insert(j, OrderedDict(type="boss", id=b["id"]))
            placed.add(b["id"])
        for i, e in enumerate(tl):
            e["order"] = (i + 1) * 10
        order = {(e["type"], e["id"]): e["order"] for e in tl}
        for b in bosses:
            b["order"] = order[("boss", b["id"])]
            b.move_to_end("variants")
        bosses.sort(key=lambda b: b["order"])
        return tl, order

    def place_locations(self, order):
        for l in self.locations_out:
            l["order"] = order[("location", l["id"])]

    # ------------------------------------------------------------------ special encounters

    def vpick(self, x):
        return x[self.version] if isinstance(x, dict) else x

    def special(self, sid, typ, species, level, loc, area, req, notes, extra, source):
        if loc not in self.loc_by_id:
            raise SystemExit(f"special {sid}: unknown location {loc}")
        if area is not None and self.area_loc.get(area) != loc:
            raise SystemExit(f"special {sid}: area {area} is not in {loc}")
        species = self.vpick(species)
        rec = OrderedDict(id=sid, type=typ)
        if isinstance(species, list):
            rec["name"] = " / ".join(self.sp_by_species[s]["name"] for s in species)
            rec["species_options"] = species
        else:
            rec["name"] = self.sp_by_species[species]["name"]
            rec["species"] = species
        rec["level"] = level
        rec["location"], rec["area"] = loc, area
        rec["requires"] = list(OrderedDict.fromkeys(self.loc_by_id[loc]["requires"] + list(req)))
        if typ == "fossil":
            rec["obtained_at"] = loc
        rec.update(extra)
        rec["notes"] = notes
        rec["source"] = OrderedDict(doc=source)
        return rec

    def build_special(self):
        out = []
        for sid, typ, sp, lv, loc, area, req, notes, extra, src in C.GIFTS:
            out.append(self.special(sid, typ, sp, lv, loc, area, req, notes, extra, src))
        for sid, sp, lv, loc, area, req, notes, extra, src in C.STATICS:
            if sid == "jellicent":
                notes = "Male in Blaze Black 2." if self.version == "B" else "Female in Volt White 2."
            out.append(self.special(sid, "static", sp, lv, loc, area, req, notes, extra, src))
        for sid, sp, loc, req, notes, src in C.EGGS:
            out.append(self.special(sid, "egg", sp, 1, loc, None, req, notes, {}, src))
        for sid, sp, wanted, loc, nature, ability, item, ivs, notes, src in C.TRADES:
            extra = OrderedDict(requested_species=wanted, nickname=None, ot_name=None, ot_id=None, held_item=item,
                                ivs=ivs, ability=ability, nature=nature)
            out.append(self.special(sid, "trade", sp, None, loc, None, [], notes, extra, src))
        for g in self.wild["grottoes"]:
            if g["name"] not in C.GROTTOES:
                raise SystemExit(f"Wild Area Changes.txt:{g['line']}: no place for grotto {g['name']!r}")
            loc, gid = C.GROTTOES[g["name"]]
            ctx = f"Wild Area Changes.txt:{g['line']}"
            opts = []
            for bucket in ("common", "uncommon", "rare"):
                for n in g[bucket]:
                    s = self.names.sp(re.sub(r"\s*\(.*?\)\s*$", "", n), ctx)
                    if s and s not in opts:
                        opts.append(s)
            parts = [f"{b.capitalize()}: " + ", ".join(self.sp_by_species[self.names.sp(re.sub(r'\s*\(.*?\)\s*$', '', n), ctx)]['name']
                                                      for n in g[b]) for b in ("common", "uncommon", "rare") if g[b]]
            note = "Hidden Grotto. " + "; ".join(parts) + "."
            if g["guaranteed"]:
                note += " " + " ".join(g["guaranteed"])
            out.append(self.special(gid, "hidden_grotto", opts, None, loc, None, [], note, {}, f"Wild Area Changes.txt:{g['line']}"))
        lorder = {l["id"]: l["order"] for l in self.locations_out}
        out.sort(key=lambda s: lorder.get(s.get("location"), 0))
        self.special_out = out

    # ------------------------------------------------------------------ items

    def place(self, text):
        t = re.sub(r"\s*\*+$", "", text.strip())
        t = re.sub(r" (Pokémon Center|Poké Mart|Marketplace)$", "", t)
        if t in C.ITEM_PLACES:
            return C.ITEM_PLACES[t]
        gym = re.fullmatch(r"(.+?) Gym", t)
        if gym:
            t = gym.group(1)
        loc = self.loc_by_name.get(R.key(t)) or (snake(t) if snake(t) in self.loc_by_id else None)
        return loc

    def build_items(self):
        items = []
        for it in self.rec("items"):
            it = OrderedDict(it)
            if it["id"] in R.ITEM_REPLACEMENTS:
                nid = R.ITEM_REPLACEMENTS[it["id"]]
                nv = C.NEW_ITEMS[nid]
                rest = {k: v for k, v in it.items() if k not in ("id", "name", "price", "pocket", "key_item", "description", "unlocks")}
                it = OrderedDict(id=nid, **rest)
                it.update(name=nv["name"], price=nv["price"], pocket=nv["pocket"], key_item=nv["key_item"], description=nv["description"])
            if it.get("machine") and self.machine_move.get(it["id"]) != it["machine"]["move"]:
                mv = self.machine_move[it["id"]]
                it["machine"] = OrderedDict(it["machine"], move=mv)
                it["description"] = next(m for m in self.moves if m["id"] == mv)["description"]
            items.append(it)
        have = {i["id"] for i in items}
        for nid, nv in C.NEW_ITEMS.items():
            if nid not in have:  # an item Black 2 lacks (its God Stone is not in the data): a new record
                items.append(OrderedDict(id=nid, num=None, name=nv["name"], price=nv["price"], pocket=nv["pocket"],
                                         key_item=nv["key_item"], description=nv["description"]))
        self.items = items
        self.item_ids = {i["id"] for i in items}

    def build_item_locations(self):
        lreq = {l["id"]: l["requires"] for l in self.locations_out}
        # Redux moves items and TMs around, and the docs do not list the placements the ROM's field data gives Black 2, so only
        # the curated ones (the HMs and key items) carry over; the docs' TMs and evolution items are added below.
        base = [x for x in self.rec("item_locations") if "pokebw2" not in x.get("source", {})]
        out = [OrderedDict(x) for x in base if x["item"] != "super_rod" and x["item"] in self.item_ids]
        gym_badge = {b["boss"]: b["id"] for b in self.base_game["badges"]}
        for tm, old, new, where, changed, line in self.tm_rows:
            if tm.startswith("hm"):
                continue
            loc = self.place(where)
            if loc is None:
                self.warnings.append(f"Item Changes.txt:{line}: cannot place {tm} at {where!r}")
                continue
            req = list(lreq[loc])
            leader = C.GYM_TMS.get(tm)
            how = "gift" if leader else "item_ball"
            if leader:
                req.append(f"badge:{gym_badge[leader]}")
            out.append(OrderedDict(item=tm, quantity=1, method=how, location=loc, area=None,
                                   requires=list(OrderedDict.fromkeys(req)), hint=f"{where}" + (" (from the Gym Leader)" if leader else ""),
                                   source=OrderedDict(doc=f"Item Changes.txt:{line}")))
        have = {(x["item"], x["location"]) for x in out}
        for where, name, qty, hidden, line in R.parse_item_locations(self.docs["Item Changes.txt"]):
            nm = name.rstrip("*").strip()
            if nm.startswith("Choice between") or re.match(r"(TM|HM)\d\d", nm):
                continue
            iid = self.names.items.get(R.key(nm))
            if iid not in EVOLUTION_ITEMS and iid != "super_rod":
                continue
            loc = self.place(where)
            if loc is None or (iid, loc) in have:
                continue
            req = list(lreq[loc])
            rec = OrderedDict(item=iid, quantity=qty, method="hidden" if hidden else "item_ball", location=loc, area=None,
                              requires=req, hint=f"{where}" + (" (hidden)" if hidden else ""),
                              source=OrderedDict(doc=f"Item Changes.txt:{line}"))
            if iid == "super_rod":
                rec["method"] = "gift"
                rec["hint"] = "Route 20: Redux gives the Super Rod at the start (Black 2 waits for the Hall of Fame)."
            out.append(rec)
            have.add((iid, loc))
        lorder = {l["id"]: l["order"] for l in self.locations_out}
        out.sort(key=lambda x: lorder.get(x["location"], 0))
        self.item_locations = out

    # ------------------------------------------------------------------ obtainability and write

    def obtainable(self):
        got = set()
        for e in self.encounters:
            for m in e["methods"]:
                got |= {s["species"] for s in m["species"]}
        for s in self.special_out:
            if s.get("event_only"):
                continue
            got |= set(s.get("species_options") or [s["species"]])
        got.add("phione")  # bred from Manaphy
        if "nincada" in got:
            got.add("shedinja")  # left behind when Nincada evolves with a spare slot and a Poké Ball
        fams = {self.family[s] for s in got}
        return {s["id"] for s in self.species_out if s["family"] in fams}

    def write_whole(self):
        sp = deep(self.species_out)
        got = self.obtainable()
        self.unobtainable = [s["id"] for s in sp if s["id"] not in got]
        for s in sp:
            s["obtainable"] = s["id"] in got
            s["version_exclusive"] = None
        self.doc("species", OrderedDict(species=sp))
        self.doc("learnsets", OrderedDict(learnsets=self.learnsets))
        self.doc("encounters", OrderedDict(encounters=self.encounters))
        self.doc("trainers", OrderedDict(trainers=self.trainers))
        self.doc("bosses", OrderedDict(bosses=self.bosses))
        self.doc("locations", OrderedDict(regions=self.base["locations"]["regions"], locations=self.locations_out))
        self.doc("special_encounters", OrderedDict(special_encounters=self.special_out))
        self.doc("items", OrderedDict(items=self.items))
        self.doc("item_locations", OrderedDict(item_locations=self.item_locations))
        tutors = self.keep_header("tutors")
        for t in tutors["tutors"]:
            t["move"] = self.remap(t["move"])
        self.doc("tutors", tutors)

    def game_json(self, counts):
        src = self.lock["bbvw2_redux"]
        g = OrderedDict(schema_version=2, kind="game", game=self.gid, id=self.gid, name=self.meta["name"], status="preview")
        g["hack"] = OrderedDict(base=self.base_id, version=src["version"], url=src["url"],
                                credits="Blaze Black 2 and Volt White 2 Redux by Drayano and AphexCubed. Data from their "
                                        "documentation (v1.4.1), mirrored verbatim by zhenga8533's Redux wiki; base game data "
                                        "from Black 2 and White 2.")
        g["mechanics"] = OrderedDict(type_chart="gen6_plus")
        g["timeline"] = self.timeline
        g["counts"] = counts
        g["notes"] = ("A preview: the learnsets have one source, Redux's own documents. Only the Complete patch is modelled "
                      "(not Classic), and Normal Mode; Easy Mode is not. Wild rates that do not sum to 100 in the documents "
                      "are scaled and marked approximate. Postgame battles are trainers, not bosses.")
        g["sources"] = [
            OrderedDict(id="bbvw2_redux_docs", url=src["url"], commit=src["commit"],
                        role="authoritative: Drayano's v1.4.1 documentation (data/documentation/*.txt, sha256 in sources.lock.json)"),
            OrderedDict(id="pokeapi", url=self.lock["pokeapi"]["url"], commit=self.lock["pokeapi"]["commit"],
                        role="the docs' Sword and Shield baseline: base stats, types, wild held items, TM compatibility; the new moves"),
            OrderedDict(id="nuzlocke_data", url=self.lock["nuzlocke_data"]["url"], commit=self.lock["nuzlocke_data"]["commit"],
                        role="cross-check: nuzlocke.app's Redux route and boss lists (routes/blazevolt2*.txt, leagues/blazevolt2.txt)"),
            *[s for s in self.base_game["sources"] if s.get("id") not in ("nuzlocke_data",)],
        ]
        return g


def counts_of(files):
    return OrderedDict(species=len(files["species"]["species"]), locations=len(files["locations"]["locations"]),
                       encounter_tables=len(files["encounters"]["encounters"]),
                       special_encounters=len(files["special_encounters"]["special_encounters"]), items=len(files["items"]["items"]),
                       item_locations=len(files["item_locations"]["item_locations"]), trainers=len(files["trainers"]["trainers"]),
                       bosses=len(files["bosses"]["bosses"]), tutors=len(files["tutors"].get("tutors", [])))


def write_overlay(B, gid, base_id, files, own_fields, only=None):
    res = O.Resolver(B.OUT)
    r = res.resolve(base_id)
    out = B.OUT / "games" / gid
    if out.exists():
        shutil.rmtree(out)
    (out / "patches").mkdir(parents=True)
    patches, ops = OrderedDict(), OrderedDict()
    for logical in PATCHABLE + SHARED:
        if logical not in files or (only and logical not in only):
            continue
        have = res.file(r, logical)
        if have is not None and _same(have, files[logical], logical):
            continue
        patch = diff_patch(logical, have, files[logical])
        if patch is None:
            continue
        B.dump(out / "patches" / f"{logical}.json", patch)
        patches[logical] = f"patches/{logical}.json"
        ops[logical] = "replace" if "replace" in patch else "upsert"
    own = OrderedDict(own_fields)
    base_game = r.game
    for k in ("timeline", "counts", "sources"):
        if k in own and base_game.get(k) == own[k]:
            del own[k]
        elif k in own and isinstance(own[k], dict):
            own[k] = _merge_diff(base_game[k], own[k])
    own["patches"] = patches
    B.dump(out / "game.json", own)
    print(f"{gid}: patches " + ", ".join(f"{k}={v}" for k, v in ops.items()))


def build_one(B, gid, offline=True):
    b = Build(B, gid, offline)
    b.prepare()
    b.build_types()
    b.build_moves()
    b.build_machines()
    b.build_abilities()
    b.build_sets()
    b.build_species()
    b.build_learnsets()
    b.build_locations()
    b.build_encounters()
    b.build_trainers()
    b.bosses = b.build_bosses(b.trainers, challenge=False)
    b.timeline, order = b.build_timeline(b.bosses)
    b.place_locations(order)
    b.build_special()
    b.build_items()
    b.build_item_locations()
    b.write_whole()
    b.names.check()
    whole = {k: deep(v) for k, v in b.files.items()}
    counts = counts_of(whole)
    g = b.game_json(counts)
    own = OrderedDict((k, g[k]) for k in ("schema_version", "kind", "game", "id", "name", "status", "hack", "mechanics",
                                          "timeline", "counts", "notes", "sources"))
    write_overlay(B, gid, b.base_id, whole, own)
    # Challenge Mode: trainers and bosses over the Redux game, and the timeline with the Challenge-only battles
    cid = C.CHALLENGE[gid]
    ctrainers = b.challenge_trainers()
    cbosses = b.build_bosses(ctrainers, challenge=True)
    for t in ctrainers:
        t["is_boss"] = any(v["trainer"] == t["id"] for bo in cbosses for v in bo["variants"])
    ctl, corder = b.build_timeline(cbosses)
    cfiles = {"trainers": OrderedDict(whole["trainers"], trainers=ctrainers), "bosses": OrderedDict(whole["bosses"], bosses=cbosses)}
    cg = OrderedDict(schema_version=2, kind="game", game=cid, id=cid, name=f"{b.meta['name']} (Challenge Mode)", status="preview",
                     hack=OrderedDict(base=gid, notes="Challenge Mode: the bosses' own Challenge teams (Trainer "
                                      "Changes.txt's [Challenge mode] teams) and every other trainer's levels raised by its "
                                      "section's shift. Lance at the end of Victory Road is required."))
    if ctl != b.timeline:
        cg["timeline"] = ctl
    write_overlay(B, cid, gid, cfiles, cg, only={"trainers", "bosses"})
    return b


def build(B, offline=True):
    built = []
    for gid in C.GAMES:
        b = build_one(B, gid, offline)
        built.append(b)
        errs = b.doc_errors
        print(f"{gid}: {len(b.trainers)} trainers, {len(b.bosses)} bosses, {len(b.encounters)} wild tables "
              f"({b.rescaled} rescaled), {len(b.special_out)} special encounters; unobtainable: {b.unobtainable or 'none'}")
        if errs:
            print(f"  {len(errs)} documentation inconsistencies (kept as the docs say)")
        if b.stat_mismatch:
            print(f"  {len(b.stat_mismatch)} 'Old' base stats differ from Sword and Shield")
        for w in b.warnings:
            print("  warning:", w)
    return built
