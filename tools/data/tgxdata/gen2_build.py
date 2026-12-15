"""Builds data/shared/gen2 and data/games/{gold,silver,crystal} from pret/pokegold and pret/pokecrystal.

Called from build.py's main() after the Gen 3 games, with that module passed in as `B` for
its shared helpers (dump, nice, pokemondb_slug, OUT, CACHE). The output follows
docs/data-schema.md (contract v2); the Gen 2 specifics are documented there.

Ids: species and moves share their numbers with Gen 3 (1-251), so they take the Gen 3 ids
from data/shared/gen3 and data/games/emerald, which build.py writes first. Items keep their
Gen 2 constants, lowercased (TMs and HMs become tm01-tm50 and hm01-hm07).
"""

import json
import re
from collections import OrderedDict, defaultdict

from . import gen2_curated as C
from .gen2 import Gen2Decomp, _label_blocks, build_gen2_sprites, gb_text, map_events, title, weights_to_percent
from .smogon import build_sets, norm
from .typechart import chart as era_chart
from .world import camel_words

SCHEMA_VERSION = 2
GAMES = {"gold": ("pokegold", "Pokémon Gold"), "silver": ("pokegold", "Pokémon Silver"), "crystal": ("pokecrystal", "Pokémon Crystal")}
COUNTERPART = {"gold": "silver", "silver": "gold", "crystal": None}
VERSION_GROUP = {"gold": "gold_silver", "silver": "gold_silver", "crystal": "crystal"}
SHARED = "shared/gen2"
TIMES = [("morn", "time:morning"), ("day", "time:day"), ("nite", "time:night")]
PHYSICAL = {"normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel"}

NAME_FIXES = [(r"\bPokecenter\b", "Pokémon Center"), (r"\bElms\b", "Elm's"), (r"\bManias\b", "Mania's"), (r"\bKyles\b", "Kyle's"),
              (r"\bTims\b", "Tim's"), (r"\bEmys\b", "Emy's"), (r"\bOaks\b", "Oak's"), (r"\bMr Pokemons\b", "Mr. Pokémon's"),
              (r"\bEarls\b", "Earl's"), (r"\bBills Familys\b", "Bill's Family's"), (r"\bBills\b", "Bill's"), (r"\bKurts\b", "Kurt's"),
              (r"\bPokefan\b", "Pokéfan"), (r"\bDept\b", "Dept."), (r"\bMt\b", "Mt."), (r"\bMount\b", "Mt."), (r"\bTrainer Houses?\b", "Trainer House"),
              (r"\bPlayers\b", "Player's"), (r"\bRivals\b", "Rival's"), (r"\bDaycare\b", "Day-Care"), (r"\bDay Care\b", "Day-Care"),
              (r"\bCopycats\b", "Copycat's"), (r"\bMr Psychics\b", "Mr. Psychic's"), (r"\bMr Fujis\b", "Mr. Fuji's"), (r"\bBlues\b", "Blue's"),
              (r"\bSs\b", "S.S."), (r"\bPoke\b", "Poké"), (r"\bDiglets\b", "Diglett's"), (r"\bDigletts\b", "Diglett's"),
              (r"\bLances\b", "Lance's"), (r"\bWills\b", "Will's"), (r"\bKogas\b", "Koga's"), (r"\bBrunos\b", "Bruno's"), (r"\bKarens\b", "Karen's"),
              (r"\bOlivine Good Rod House\b", "Good Rod House"), (r"\bFamilys\b", "Family's"), (r"\bOf\b", "of"),
              (r"\bDragons Den\b", "Dragon's Den"), (r"\bReds\b", "Red's"), (r"\bMove Deleters\b", "Move Deleter's"),
              (r"\bDay of Week Siblings\b", "Day-of-Week Siblings'"), (r"\bSisters\b", "Sister's"), (r"\bPoké Seers\b", "Seer's"),
              (r"\bGuide Gents\b", "Guide Gent's"), (r"\bWise Trios\b", "Wise Trio's"), (r"\bLav Radio Tower\b", "Kanto Radio Tower"),
              (r"\bSilph Co\b", "Silph Co."), (r"\bHo Oh\b", "Ho-Oh"), (r"\bNeighbors\b", "Neighbor's")]

# Gen 2's own spellings, which run words together: the item names as the English games print them.
ITEM_NAME_FIXES = {"s_s_ticket": "S.S. Ticket", "secretpotion": "SecretPotion", "squirtbottle": "SquirtBottle", "gs_ball": "GS Ball",
                   "exp_share": "Exp. Share", "pp_up": "PP Up", "hp_up": "HP Up", "x_accuracy": "X Accuracy",
                   "brightpowder": "BrightPowder", "psncureberry": "PsnCureBerry", "przcureberry": "PrzCureBerry",
                   "tinymushroom": "TinyMushroom", "silverpowder": "SilverPowder", "twistedspoon": "TwistedSpoon",
                   "blackglasses": "BlackGlasses", "nevermeltice": "NeverMeltIce", "miracleberry": "MiracleBerry",
                   "mysteryberry": "MysteryBerry", "slowpoketail": "SlowpokeTail", "ragecandybar": "RageCandyBar",
                   "energypowder": "EnergyPowder", "thunderstone": "Thunderstone", "litebluemail": "LiteBlueMail",
                   "portraitmail": "PortraitMail", "bluesky_mail": "BlueSky Mail", "polkadot_bow": "PolkaDot Bow",
                   "blackbelt_i": "BlackBelt", "max_elixer": "Max Elixer"}

# Items given in places the player reaches before they can use them; the gate is when the gift happens.
ITEM_REQUIRES = {"s_s_ticket": ["flag:champion"]}


def header(game, kind):
    h = OrderedDict(schema_version=SCHEMA_VERSION, kind=kind)
    if game:
        h["game"] = game
    return h


def type_id(const):
    return C.TYPE_CONST.get(const, const.lower())


# ---------------------------------------------------------------- shared/gen2

class Shared:
    """The Gen 2 shared data (types, moves, machines, sets), built once from Crystal and checked against Gold/Silver."""

    def __init__(self, B, decomps):
        self.B = B
        self.d = decomps["crystal"]
        gen3_moves = json.loads((B.OUT / "shared" / "gen3" / "moves.json").read_text(encoding="utf-8"))["moves"]
        self.move_by_num = {m["num"]: m for m in gen3_moves}
        emerald = json.loads((B.OUT / "games" / "emerald" / "species.json").read_text(encoding="utf-8"))["species"]
        self.species_by_dex = {s["dex"]: s for s in emerald}
        consts = self.d.enum("constants/move_constants.asm")
        self.move_ids = {k: self.move_by_num[v]["id"] for k, v in consts.items() if isinstance(v, int) and 1 <= v <= 251}
        for g, d in decomps.items():
            if d.moves() != self.d.moves():
                diff = [(a["const"], b["const"]) for a, b in zip(d.moves(), self.d.moves()) if a != b]
                raise SystemExit(f"{g}: Gen 2 move data differs from Crystal's: {diff[:5]}")
            if d.type_matchups() != self.d.type_matchups():
                raise SystemExit(f"{g}: Gen 2 type chart differs from Crystal's")

    def move_id(self, const):
        if const not in self.move_ids:
            raise SystemExit(f"unknown Gen 2 move {const}")
        return self.move_ids[const]

    def build(self, lock):
        out = self.B.OUT / SHARED
        d = self.d
        tconsts = d.enum("constants/type_constants.asm")
        types = [(type_id(k), v) for k, v in tconsts.items() if isinstance(v, int) and k not in ("BIRD",) and k.isupper()
                 and not k.startswith(("NUM_", "TYPES_", "UNUSED_")) and type_id(k) in C.TYPES]
        seen, ordered = set(), []
        for t, v in sorted(types, key=lambda x: x[1]):
            if t not in seen:
                seen.add(t)
                ordered.append((t, v))
        real = [t for t, _ in ordered if t != "mystery"]
        matrix = {a: {dd: 1.0 for dd in real} for a in real}
        foresight = []
        for a, dd, mult, fs in d.type_matchups():
            a, dd = type_id(a), type_id(dd)
            matrix[a][dd] = mult
            if fs:
                foresight.append({"attack": a, "defend": dd})
        ref = era_chart("gen2_5")
        for a in real:
            for dd in real:
                if matrix[a][dd] != ref[a][dd]:
                    raise SystemExit(f"Gen 2 type chart: {a} vs {dd} is {matrix[a][dd]} in the decomp, {ref[a][dd]} in typechart.gen2_5")
        self.B.dump(out / "types.json", OrderedDict(
            **header(None, "types"),
            types=[{"id": t, "name": "???" if t == "mystery" else t.capitalize(), "num": v,
                    "category": None if t == "mystery" else ("physical" if t in PHYSICAL else "special")} for t, v in ordered],
            chart={a: matrix[a] for a in real}, foresight_exceptions=foresight,
            notes="chart[attacker][defender] = damage multiplier. Dual types multiply. 'mystery' (???) is only used by Curse and has no matchups."))
        prio = d.move_priorities()
        descs = d.move_descriptions()
        moves = []
        for i, m in enumerate(d.moves()):
            num = i + 1
            g3 = self.move_by_num[num]
            t = type_id(m["type"])
            cat = "status" if m["power"] == 0 else ("physical" if t in PHYSICAL else "special")
            moves.append(OrderedDict(id=g3["id"], num=num, name=g3["name"], type=t, category=cat, power=m["power"], accuracy=m["accuracy"],
                                     pp=m["pp"], priority=prio.get(m["effect"], 1) - 1, effect=m["effect"].removeprefix("EFFECT_").lower(),
                                     effect_chance=m["effect_chance"], description=descs[i]))
        self.moves = moves
        self.B.dump(out / "moves.json", OrderedDict(**header(None, "moves"), moves=moves,
                    notes="Gen 2 battle data from pokecrystal (Gold and Silver agree). category follows the type, as in Gens 1-3."))
        consts = d.consts()
        machines = []
        for n in range(1, 51):
            machines.append(OrderedDict(item=f"tm{n:02d}", kind="tm", number=n, move=self.move_id(consts[f"TM{n:02d}_MOVE"])))
        for n in range(1, 8):
            machines.append(OrderedDict(item=f"hm{n:02d}", kind="hm", number=n, move=self.move_id(consts[f"HM{n:02d}_MOVE"])))
        self.machines = machines
        self.B.dump(out / "machines.json", OrderedDict(**header(None, "machines"), machines=machines))
        self.lock = lock

    def build_sets(self, lock, species, items):
        src = lock["smogon_sets_gen2"]
        path = self.B.CACHE / "smogon" / f"gen2-{src['commit']}.json"
        if not path.exists():
            raise SystemExit(f"missing {path}; run tools/data/fetch.py first")
        raw = json.loads(path.read_text(encoding="utf-8"))
        # 1v1 is not a format a run plays; drop it before mapping.
        raw = {k: {f: s for f, s in v.items() if f != "1v1"} for k, v in raw.items()}
        raw = {k: v for k, v in raw.items() if v}
        sets, warnings = build_sets(raw, species, self.moves, [], items, [])
        cat = {m["id"]: m["category"] for m in self.moves}
        for sp_sets in sets.values():
            for s in sp_sets:
                s["role"] = gen2_role(s, cat)
        self.B.dump(self.B.OUT / SHARED / "sets.json", OrderedDict(
            **header(None, "sets"),
            source={"name": "Smogon GSC sets via pkmn/smogon", "url": src["url"], "commit": src["commit"], "path": src["path"], "license": src["license"]},
            notes="Competitive sets, not in-game advice: treat them as a strong signal. moves[] is one list per slot; more than one id is a "
                  "choice. hidden_power_<type> is Hidden Power of that type. Gen 2 has no natures or abilities; EVs are stat experience "
                  "shown on the modern scale (252 = maxed). role comes from the moves' categories (by type in Gen 2).",
            species=sets))
        print(f"gen2 sets: {len(sets)} species, {sum(len(v) for v in sets.values())} sets")
        for w in warnings:
            print("  warning:", w)


def gen2_role(s, cat):
    """physical, special, mixed or defensive from the set's attacking moves: Gen 2 sets have no natures, and
    Smogon's GSC EVs are all maxed, so the moves (whose category follows their type) are what tell."""
    phys = spec = 0
    for slot in s["moves"]:
        kinds = {("special" if m.startswith("hidden_power") else cat.get(m)) for m in slot}
        if kinds == {"physical"}:
            phys += 1
        elif kinds == {"special"}:
            spec += 1
    if phys >= 2 and spec >= 2:
        return "mixed"
    if phys >= 2 and phys > spec:
        return "physical"
    if spec >= 2 and spec > phys:
        return "special"
    if phys and spec:
        return "mixed"
    return "physical" if phys else "special" if spec else "defensive"


# ---------------------------------------------------------------- per game

class Gen2GameBuild:
    def __init__(self, B, game, d, shared, lock):
        self.B, self.game, self.d, self.S, self.lock = B, game, d, shared, lock
        self.lock_key, self.title = GAMES[game]
        self.out = B.OUT / "games" / game
        self.warnings = []

    def nice(self, name):
        name = self.B.nice(name)
        for a, b in NAME_FIXES:
            name = re.sub(a, b, name)
        return name

    # -- prepare ----------------------------------------------------------------
    def prepare(self):
        d = self.d
        self.consts = d.consts()
        self.species_consts = d.species_consts()
        dex = self.S.species_by_dex
        self.sid = {c: dex[i + 1]["id"] for i, c in enumerate(self.species_consts)}
        self.maps = d.maps()
        self.events = {}
        self.objects = {}
        for const, m in self.maps.items():
            r = map_events(d, m["name"])
            ev, objs = r if r else ([], [])
            self.events[const] = ev
            self.objects[const] = objs
        self.items_raw = d.items()
        self.item_ids = {}
        for it in self.items_raw:
            self.item_ids[it["const"]] = self.item_id(it["const"])

    def item_id(self, const):
        if const.startswith("TM_") and const[3:] + "_TMNUM" in self.consts:
            return f"tm{self.consts[const[3:] + '_TMNUM']:02d}"
        if const.startswith("HM_") and const[3:] + "_TMNUM" in self.consts:
            return f"hm{self.consts[const[3:] + '_TMNUM'] - 50:02d}"
        return const.lower()

    def species(self, const):
        if const not in self.sid:
            raise SystemExit(f"{self.game}: unknown species {const}")
        return self.sid[const]

    # -- locations ----------------------------------------------------------------
    def build_locations(self):
        maps = self.maps
        by_landmark = defaultdict(list)
        for const, m in maps.items():
            by_landmark[m["landmark"]].append(const)
        self.wild_maps = self.wild_map_set()
        self.map_to_loc, assigned, locs = {}, set(), []
        explicit = {e for l in C.LOCATIONS for e in l[2] if e.startswith("MAP_")}
        for lid, name, entries, region, req, kind, extra in C.LOCATIONS:
            if extra.get("games") and self.game not in extra["games"]:
                continue
            areas = []
            for entry in entries:
                if entry.startswith("MAP_"):
                    consts = [entry] if entry in maps else []
                else:
                    consts = [c for c in by_landmark.get("LANDMARK_" + entry, []) if c not in explicit]
                for const in consts:
                    if const in assigned or const in C.EXCLUDED_MAPS or self.beta(const):
                        continue
                    assigned.add(const)
                    self.map_to_loc[const] = lid
                    a = OrderedDict(id=self.area_of(const), name=C.AREA_NAMES.get(const) or self.nice(camel_words(maps[const]["name"])),
                                    map=const, has_wild_encounters=const in self.wild_maps)
                    if C.AREA_REQUIRES.get(const):
                        a["requires"] = C.AREA_REQUIRES[const]
                    areas.append(a)
            if not areas:
                raise SystemExit(f"{self.game}: location {lid} has no maps")
            locs.append(OrderedDict(id=lid, name=name, region=region, kind=kind, requires=list(C.pick(req, self.game) or []),
                                    postgame=lid in C.POSTGAME, encounter_areas=[a["id"] for a in areas if a["has_wild_encounters"]], areas=areas))
        leftover = sorted(c for c, m in maps.items() if c not in assigned and c not in C.EXCLUDED_MAPS and not self.beta(c) and m["landmark"] not in C.EXCLUDED_LANDMARKS)
        if leftover:
            raise SystemExit(f"{self.game}: maps not assigned to a location: {leftover}")
        stray = sorted(c for c in self.wild_maps if c not in assigned)
        if stray:
            raise SystemExit(f"{self.game}: wild maps not assigned to a location: {stray}")
        self.locations = locs
        self.loc_by_id = {l["id"]: l for l in locs}
        self.loc_order = {l["id"]: i for i, l in enumerate(locs)}

    def beta(self, const):
        """Unused maps the decomp names *Beta (a second Pokémon Center floor, the closed Safari Zone): not reachable."""
        return self.maps[const]["name"].endswith("Beta") and not self.events.get(const)

    def area_of(self, const):
        return const.removeprefix("MAP_").lower()

    def loc_of(self, const):
        return self.map_to_loc.get(const)

    def requires_for(self, const, extra=()):
        loc = self.loc_by_id.get(self.loc_of(const))
        req = list(loc["requires"]) if loc else []
        for r in C.AREA_REQUIRES.get(const, []) + list(extra):
            if r not in req:
                req.append(r)
        return req

    # -- wild data ---------------------------------------------------------------------
    def wild_map_set(self):
        d = self.d
        s = set()
        for rel in ("data/wild/johto_grass.asm", "data/wild/kanto_grass.asm", "data/wild/swarm_grass.asm"):
            s |= {t["map"] for t in d.grass(rel)}
        for rel in ("data/wild/johto_water.asm", "data/wild/kanto_water.asm", "data/wild/swarm_water.asm"):
            s |= {t["map"] for t in d.water(rel)}
        sets, tree, rock = d.treemons()
        s |= {m for m, k in tree.items() if sets.get(k)} | set(rock)
        s |= {c for c in self.maps if self.fishing_group(c)}
        return {c for c in s if not self.beta(c)}

    def fishing_group(self, const):
        m = self.maps[const]
        if m["fishgroup"] in ("FISHGROUP_NONE", "0") or not self.has_water(const):
            return None
        return m["fishgroup"]

    def has_water(self, const):
        """Whether the map's blocks contain a water tile: a fish group alone doesn't mean there is water to fish in."""
        if not hasattr(self, "_blk"):
            d = self.d
            self._blk = {}
            blocks = _label_blocks(d.read("data/maps/blocks.asm"))
            for label, lines in blocks.items():
                m = re.match(r'INCBIN "(maps/\w+\.blk)"', lines[0]) if lines else None
                if m:
                    self._blk[label.removesuffix("_Blocks")] = m.group(1)
            self._coll = {}
        name = self.maps[const]["name"]
        blk = self._blk.get(name)
        tileset = self._tileset(const)
        if not blk or not tileset:
            return True
        if tileset not in self._coll:
            path = f"data/tilesets/{tileset}_collision.asm"
            water = set()
            if self.d.exists(path):
                i = 0
                for ln in self.d.lines(path):
                    if ln.startswith("tilecoll"):
                        if re.search(r"WATER|CURRENT|WHIRLPOOL", ln):
                            water.add(i)
                        i += 1
            self._coll[tileset] = water
        data = (self.d.root / blk).read_bytes()
        return any(b in self._coll[tileset] for b in data)

    def _tileset(self, const):
        if not hasattr(self, "_tilesets"):
            self._tilesets = {}
            for ln in self.d.lines("data/maps/maps.asm"):
                if ln.startswith("map "):
                    a = [x.strip() for x in ln[4:].split(",")]
                    self._tilesets[a[0]] = a[1].removeprefix("TILESET_").lower()
        return self._tilesets.get(self.maps[const]["name"])

    # -- encounters ------------------------------------------------------------------
    def build_encounters(self):
        d = self.d
        gp = d.grass_probabilities()
        wp = d.water_probabilities()
        assert sum(gp) == 100 and sum(wp) == 100, (gp, wp)
        tables = defaultdict(list)  # map -> [method rec]

        def land(t, swarm):
            slots_by_time = t["slots"]
            same = slots_by_time["morn"] == slots_by_time["day"] == slots_by_time["nite"] and len(set(t["rates"])) == 1
            times = [(None, "day")] if same else [(cond, k) for k, cond in TIMES]
            for i, (cond, key) in enumerate(times):
                slots = [OrderedDict(slot=j, species=self.species(sp), min_level=lvl, max_level=lvl, rate=gp[j])
                         for j, (lvl, sp) in enumerate(slots_by_time[key])]
                conds = (["swarm"] if swarm else []) + ([cond] if cond else [])
                rate = t["rates"][[k for k, _ in TIMES].index(key)]
                tables[t["map"]].append(self.method("land", conds, rate, slots, t["map"]))

        for rel in ("data/wild/johto_grass.asm", "data/wild/kanto_grass.asm"):
            for t in d.grass(rel):
                land(t, False)
        for t in d.grass("data/wild/swarm_grass.asm"):
            land(t, True)

        def surf(t, swarm):
            slots = [OrderedDict(slot=j, species=self.species(sp), min_level=lvl, max_level=lvl + 4, rate=wp[j]) for j, (lvl, sp) in enumerate(t["slots"])]
            tables[t["map"]].append(self.method("surf", ["swarm"] if swarm else [], t["rate"], slots, t["map"]))

        for rel in ("data/wild/johto_water.asm", "data/wild/kanto_water.asm"):
            for t in d.water(rel):
                surf(t, False)
        for t in d.water("data/wild/swarm_water.asm"):
            surf(t, True)

        fish, tgroups = d.fish()
        for const in self.maps:
            group = self.fishing_group(const)
            if not group:
                continue
            for rod in ("old_rod", "good_rod", "super_rod"):
                tables[const] += self.fishing_tables(fish[group][rod], tgroups, rod, [], const)
                swarm_group = group + "_SWARM"
                if swarm_group in fish:
                    tables[const] += self.fishing_tables(fish[swarm_group][rod], tgroups, rod, ["swarm"], const)

        sets, tree, rock = d.treemons()
        for const, s in tree.items():
            if not sets.get(s):
                continue  # TREEMON_SET_NONE: trees here hold nothing
            common, rare = sets[s]
            for rows, conds in ((common, []), (rare, ["tree:rare"])):
                tables[const].append(self.tree_table("headbutt", rows, conds, const))
        for const, s in rock.items():
            tables[const].append(self.tree_table("rock_smash", sets[s][0], [], const))

        out = []
        order = {"land": 0, "surf": 1, "headbutt": 2, "rock_smash": 3, "old_rod": 4, "good_rod": 5, "super_rod": 6}
        for const in self.maps:
            if const not in tables or self.beta(const):
                continue  # Gold and Silver still carry the unused Safari Zone's grass table
            loc = self.loc_of(const)
            ms = sorted(tables[const], key=lambda m: (order[m["method"]], "swarm" in m.get("conditions", []),
                                                      [c for c in [x for _, x in TIMES]].index(next((c for c in m.get("conditions", []) if c.startswith("time:")), "time:morning")),
                                                      m.get("conditions", [])))
            keys = [(m["method"], tuple(m.get("conditions", []))) for m in ms]
            if len(keys) != len(set(keys)):
                raise SystemExit(f"{self.game}: {const} has two tables for the same (method, conditions): {keys}")
            out.append(OrderedDict(area=self.area_of(const), location=loc, variant="default", requires=[], methods=ms))
        out.sort(key=lambda e: (self.loc_order[e["location"]], [a["id"] for a in self.loc_by_id[e["location"]]["areas"]].index(e["area"])))
        self.encounters = out

    def method(self, key, conds, rate, slots, const):
        rec = OrderedDict(method=key)
        if conds:
            rec["conditions"] = conds
        rec["requires"] = list(C.METHOD_REQUIRES[key])
        rec["encounter_rate"] = rate
        rec["species"] = _aggregate(slots)
        rec["slots"] = slots
        notes = []
        if (const, key) in C.TABLE_NOTES:
            notes.append(C.TABLE_NOTES[(const, key)])
        if "swarm" in conds:
            notes.append(C.SWARM_NOTES.get(const, "A swarm: only on the day a trainer on your phone reports it."))
        if key == "surf":
            notes.append("Surfing levels are the slot's level plus 0-4 (35/30/20/10/5%).")
        if notes:
            rec["notes"] = " ".join(notes)
        return rec

    def fishing_tables(self, rows, tgroups, rod, extra, const):
        """One table, or one per time of day when a `time_group` row resolves to different species by time."""
        pct = weights_to_percent([w for w, _, _ in rows])
        per_time = []
        for cond, key in [(c, k) for k, c in TIMES]:
            slots = []
            for j, ((w, sp, lvl), rate) in enumerate(zip(rows, pct)):
                if isinstance(sp, tuple):
                    day, nite = tgroups[sp[1]]
                    sp, lvl = nite if key == "nite" else day
                slots.append(OrderedDict(slot=j, species=self.species(sp), min_level=lvl, max_level=lvl, rate=rate))
            per_time.append((cond, slots))
        if all(slots == per_time[0][1] for _, slots in per_time):
            return [self.method(rod, list(extra), None, per_time[0][1], const)]
        return [self.method(rod, extra + [cond], None, slots, const) for cond, slots in per_time]

    def tree_table(self, key, rows, conds, const):
        weights = [r[0] for r in rows]
        if sum(weights) != 100:
            raise SystemExit(f"{self.game}: {key} table on {const} sums to {sum(weights)}")
        slots = [OrderedDict(slot=j, species=self.species(sp), min_level=lvl, max_level=lvl, rate=w) for j, (w, sp, lvl) in enumerate(rows)]
        rec = self.method(key, conds, None, slots, const)
        if key == "headbutt":
            rec["notes"] = C.HEADBUTT_NOTE
        return rec

    # -- special encounters -------------------------------------------------------------
    def build_special(self):
        g = self.game
        out = []
        evs = [(const, e) for const, es in self.events.items() for e in es if self.loc_of(const)]
        starters = [(c, e) for c, e in evs if e["kind"] == "givepoke" and self.maps[c]["name"] == "ElmsLab"]
        st_species = [self.species(e["args"][0]) for _, e in starters]
        if sorted(st_species) != sorted(C.STARTERS):
            raise SystemExit(f"{g}: starters {st_species}")
        c0 = starters[0][0]
        out.append(OrderedDict(id="starter", type="starter", name="Starter", location=self.loc_of(c0), area=self.area_of(c0),
                               species_options=list(C.STARTERS), level=int(starters[0][1]["args"][1]), choice_group="starter", requires=[],
                               notes="Professor Elm's three Pokémon, in his lab in New Bark Town. Each holds a Berry.",
                               source={"decomp": "ElmsLab: " + ", ".join(e["label"] for _, e in starters)}))
        static_seen = defaultdict(list)
        for const, e in evs:
            name = self.maps[const]["name"]
            kind = e["kind"]
            if kind == "givepoke" and name == "ElmsLab":
                continue
            if kind in ("givepoke", "giveegg") and "coins" in e:
                sp = self.species(e["args"][0])
                out.append(OrderedDict(id=f"game_corner_{self.loc_of(const)}_{sp}", type="game_corner",
                                       name=f"{self.S.species_by_dex[self.species_consts.index(e['args'][0]) + 1]['name']} (Game Corner prize)",
                                       location=self.loc_of(const), area=self.area_of(const), species=sp, level=int(e["args"][1]),
                                       cost={"coins": e["coins"]}, requires=self.requires_for(const, ["item:coin_case"]),
                                       notes=f"A Game Corner prize for {e['coins']} coins.", source={"decomp": e["label"]}))
                continue
            if kind in ("givepoke", "giveegg"):
                key = (name, e["args"][0])
                cur = C.GIFTS.get(key)
                if not cur:
                    raise SystemExit(f"{g}: uncurated gift {key} ({e['label']})")
                lvl = 5 if e["args"][1] == "EGG_LEVEL" else int(e["args"][1])
                out.append(self.gift_record(cur, const, self.species(e["args"][0]), lvl, e["label"]))
                continue
            if kind == "special" and e["args"][0] == "GiveShuckle":
                text = self.d.raw("engine/events/shuckle.asm")
                lvl = int(re.search(r"ld a, (\d+)", text[text.index("SHUCKLE"):]).group(1))
                out.append(self.gift_record(C.GIFTS[(name, "SHUCKLE")], const, "shuckle", lvl, "special GiveShuckle (engine/events/shuckle.asm)"))
                continue
            if kind == "special" and e["args"][0] == "GiveOddEgg":
                cur = C.GIFTS[(name, "ODD_EGG")]
                eggs = self.d.odd_eggs()
                opts = list(OrderedDict.fromkeys(self.species(s) for s, _ in eggs))
                rec = self.gift_record(cur, const, None, 5, "special GiveOddEgg (data/events/odd_eggs.asm)")
                del rec["species"]
                rec["species_options"] = opts
                rec["choice_group"] = "odd_egg"
                out.append(rec)
                continue
            if kind == "loadwildmon":
                key = (name, e["args"][0])
                if key in C.IGNORED_SCRIPTS or (e["label"] or "").startswith("Unused"):
                    continue
                cur = C.STATICS.get(key)
                if not cur:
                    raise SystemExit(f"{g}: uncurated static {key} ({e['label']})")
                static_seen[cur["id"]].append((const, e, cur))
                continue
            if kind == "trade":
                out.append(self.trade_record(const, e))
        for sid, lst in static_seen.items():
            for i, (const, e, cur) in enumerate(lst, 1):
                n = len(lst)
                rec = OrderedDict(id=sid if n == 1 else f"{sid}_{i}", type="static", name=cur["name"] if n == 1 else f"{cur['name']} #{i}",
                                  location=self.loc_of(const), area=self.area_of(const), species=self.species(e["args"][0]), level=int(e["args"][1]),
                                  requires=self.requires_for(const, cur.get("requires", [])))
                for k in ("legendary", "uncatchable", "event_only"):
                    if cur.get(k):
                        rec[k] = cur[k]
                rec["notes"] = C.pick(cur.get("notes"), g)
                rec["source"] = {"decomp": e["label"]}
                out.append(rec)
        out += self.roamers()
        out.append(self.bug_contest())
        out.sort(key=lambda x: self.loc_order.get(x["location"], len(self.loc_order)))
        ids = [x["id"] for x in out]
        dup = {i for i in ids if ids.count(i) > 1}
        if dup:
            raise SystemExit(f"{g}: duplicate special ids {dup}")
        self.special = out

    def gift_record(self, cur, const, species, level, label):
        rec = OrderedDict(id=cur["id"], type=cur["type"], name=cur["name"], location=self.loc_of(const), area=self.area_of(const),
                          species=species, level=level)
        if cur.get("uncatchable"):
            rec["uncatchable"] = True
        rec["requires"] = self.requires_for(const, cur.get("requires", []))
        rec["notes"] = C.pick(cur["notes"], self.game)
        rec["source"] = {"decomp": label}
        return rec

    def trade_record(self, const, e):
        table = self.d.npc_trades()
        t = table[e["args"][0]]
        sp = self.species(t["species"])
        a, b = (int(x.lstrip("$"), 16) for x in t["dvs"])
        dvs = OrderedDict(atk=a >> 4, def_=a & 15, spe=b >> 4, spc=b & 15)
        dvs = OrderedDict((k.rstrip("_"), v) for k, v in dvs.items())
        dvs["hp"] = ((dvs["atk"] & 1) << 3) | ((dvs["def"] & 1) << 2) | ((dvs["spe"] & 1) << 1) | (dvs["spc"] & 1)
        name = self.S.species_by_dex[self.species_consts.index(t["species"]) + 1]["name"]
        nick = t["nickname"].title()
        return OrderedDict(id="trade_" + sp, type="trade", name=f"Trade: {nick} ({name})", location=self.loc_of(const), area=self.area_of(const),
                           species=sp, level=None, requested_species=self.species(t["requested"]), nickname=nick, ot_name=t["ot_name"].title(),
                           ot_id=t["ot_id"], held_item=self.item_ids.get(t["item"], t["item"].lower()),
                           dvs=dvs, gender={"TRADE_GENDER_EITHER": None, "TRADE_GENDER_MALE": "male", "TRADE_GENDER_FEMALE": "female"}[t["gender"]],
                           requires=self.requires_for(const), notes=C.TRADE_NOTES, source={"decomp": f"data/events/npc_trades.asm {e['args'][0]}"})

    def roamers(self):
        text = self.d.raw("engine/overworld/wildmons.asm")
        body = text[text.index("InitRoamMons:"):]
        body = body[:body.index("CheckEncounterRoamMon")]
        species = re.findall(r"ld a, (\w+)\s*\n\s*ld \[wRoamMon\dSpecies\], a", body)
        level = int(re.search(r"ld a, (\d+)\s*\n\s*ld \[wRoamMon1Level\], a", body).group(1))
        maps = [m for m in self.d.roam_maps() if self.loc_of(m)]
        locs = sorted({self.loc_of(m) for m in maps}, key=lambda l: self.loc_order[l])
        out = []
        for sp in species:
            sid = self.species(sp)
            out.append(OrderedDict(id=f"roamer_{sid}", type="roamer", name=f"Roaming {sp.title()}", location=None, roam_locations=locs,
                                   roam_areas=[self.area_of(m) for m in maps], species=sid, level=level, requires=["badge:fog"], legendary=True,
                                   notes=C.ROAMER_NOTES, source={"decomp": "InitRoamMons (engine/overworld/wildmons.asm)"}))
        return out

    def bug_contest(self):
        b = C.BUG_CONTEST
        rows = self.d.contest_mons()
        if sum(r[0] for r in rows) != 100:
            raise SystemExit(f"{self.game}: Bug-Catching Contest rates sum to {sum(r[0] for r in rows)}")
        pool = [OrderedDict(species=self.species(sp), rate=p, min_level=lo, max_level=hi) for p, sp, lo, hi in rows]
        const = b["map"]
        return OrderedDict(id=b["id"], type=b["type"], name=b["name"], location=self.loc_of(const), area=self.area_of(const),
                           species_options=list(OrderedDict.fromkeys(p["species"] for p in pool)), level=None, pool=pool,
                           requires=self.requires_for(const), notes=b["notes"], source={"decomp": "data/wild/bug_contest_mons.asm"})

    # -- species ----------------------------------------------------------------------------
    def obtainable(self):
        s = set()
        for e in self.encounters:
            for m in e["methods"]:
                s |= {x["species"] for x in m["species"]}
        for x in self.special:
            if x.get("uncatchable") or x.get("event_only"):
                continue
            if x.get("species"):
                s.add(x["species"])
            s |= set(x.get("species_options", []))
        return s

    def build_species(self, obtain):
        d = self.d
        base = d.base_stats()
        evos = d.evos_attacks(self.species_consts)
        out, prev = [], {}
        for c in self.species_consts:
            for ev in evos[c][0]:
                prev.setdefault(self.species(ev[-1]), self.species(c))

        def root(sid):
            while sid in prev:
                sid = prev[sid]
            return sid

        mine = {root(x) for x in obtain[self.game]}
        other = COUNTERPART[self.game]
        theirs = {root(x) for x in obtain[other]} if other else None
        sprites = build_gen2_sprites(d, self.species_consts, [self.species(c) for c in self.species_consts], self.out / "sprites")
        for i, c in enumerate(self.species_consts):
            sid = self.species(c)
            g3 = self.S.species_by_dex[i + 1]
            b = base[c]
            fp, byte = C.GENDER[b["gender"]]
            held = OrderedDict()
            for k, it in zip(("common", "rare"), b["items"]):
                if it != "NO_ITEM":
                    held[k] = self.item_ids[it]
            rec = OrderedDict(id=sid, dex=i + 1, name=g3["name"], types=list(OrderedDict.fromkeys(type_id(t) for t in b["types"])),
                              base_stats=OrderedDict((k, b["stats"][k]) for k in ("hp", "atk", "def", "spa", "spd", "spe")), abilities=[],
                              growth_rate=C.GROWTH[b["growth"]], catch_rate=b["catch_rate"], base_exp=b["base_exp"], ev_yield={},
                              female_percent=fp, gender_ratio_byte=byte, egg_groups=list(OrderedDict.fromkeys(C.EGG_GROUPS[e] for e in b["egg_groups"])),
                              egg_cycles=b["egg_cycles"], base_friendship=70, held_items=held, evolutions=[self.evolution(ev) for ev in evos[c][0]],
                              evolves_from=prev.get(sid), family=root(sid))
            f = rec["family"]
            if theirs is None:
                rec["version_exclusive"] = None
            elif f in mine and f not in theirs:
                rec["version_exclusive"] = self.game
            elif f in theirs and f not in mine:
                rec["version_exclusive"] = other
            else:
                rec["version_exclusive"] = None
            rec["obtainable"] = f in mine
            rec["pokemondb_url"] = f"https://pokemondb.net/pokedex/{self.B.pokemondb_slug(sid)}"
            rec["sprites"] = {k: f"games/{self.game}/sprites/{v}" for k, v in sprites[sid].items()}
            out.append(rec)
        self.species_list = out
        self.species_by_id = {s["id"]: s for s in out}

    def evolution(self, ev):
        kind = ev[0]
        to = self.species(ev[-1])
        if kind == "EVOLVE_LEVEL":
            return OrderedDict(to=to, method="level", level=int(ev[1]))
        if kind == "EVOLVE_ITEM":
            return OrderedDict(to=to, method="item", item=self.item_ids[ev[1]])
        if kind == "EVOLVE_TRADE":
            if ev[1] in ("-1", "NO_ITEM"):
                return OrderedDict(to=to, method="trade")
            return OrderedDict(to=to, method="trade_item", item=self.item_ids[ev[1]])
        if kind == "EVOLVE_HAPPINESS":
            rec = OrderedDict(to=to, method="friendship")
            cond = {"TR_ANYTIME": None, "TR_MORNDAY": "day", "TR_NITE": "night"}[ev[1]]
            if cond:
                rec["condition"] = cond
            return rec
        if kind == "EVOLVE_STAT":
            return OrderedDict(to=to, method="level", level=int(ev[1]), condition=ev[2].lower())
        raise SystemExit(f"{self.game}: unknown evolution {ev}")

    # -- learnsets ----------------------------------------------------------------------------
    def build_learnsets(self):
        d = self.d
        base = d.base_stats()
        evos = d.evos_attacks(self.species_consts)
        egg = {self.species(k): [self.S.move_id(m) for m in v] for k, v in d.egg_moves(self.species_consts).items()}
        out = OrderedDict()
        self.tutor_moves = []
        for c in self.species_consts:
            sid = self.species(c)
            machines, tutor = [], []
            for mv in base[c]["tmhm"]:
                n = self.consts[mv + "_TMNUM"]
                if n <= 50:
                    machines.append(f"tm{n:02d}")
                elif n <= 57:
                    machines.append(f"hm{n - 50:02d}")
                else:
                    tutor.append(self.S.move_id(mv))
                    if self.S.move_id(mv) not in self.tutor_moves:
                        self.tutor_moves.append(self.S.move_id(mv))
            chain, x = [sid], sid
            while self.species_by_id[x]["evolves_from"]:
                x = self.species_by_id[x]["evolves_from"]
                chain.append(x)
            egg_src = next((s for s in reversed(chain) if s in egg), None)
            rec = OrderedDict(level_up=[[lvl, self.S.move_id(m)] for lvl, m in evos[c][1]], machines=machines, tutor=tutor,
                              egg=egg.get(egg_src, []) if egg_src else [])
            if egg_src and egg_src != sid:
                rec["egg_moves_from"] = egg_src
            out[sid] = rec
        self.learnsets = out

    def build_tutors(self):
        out = []
        if self.tutor_moves:
            const = "MAP_GOLDENROD_CITY"
            ev = [e for e in self.events[const] if e["kind"] == "takecoins"]
            text = self.d.map_file("GoldenrodCity")
            cost = int(re.search(r"takecoins (\d+)", text).group(1))
            if "EVENT_BEAT_ELITE_FOUR" not in text or not ev:
                raise SystemExit(f"{self.game}: the Goldenrod move tutor script changed")
            for mv in self.tutor_moves:
                out.append(OrderedDict(move=mv, one_time=False, location=self.loc_of(const), area=self.area_of(const),
                                       requires=self.requires_for(const, ["flag:champion", "item:coin_case"]), cost={"coins": cost},
                                       notes=f"The Goldenrod City move tutor, on Wednesdays and Saturdays after the Hall of Fame: one of his "
                                             f"three moves for {cost} coins, once a day.",
                                       source={"decomp": "MoveTutorScript (maps/GoldenrodCity.asm)"}))
        self.tutors = out

    # -- items ----------------------------------------------------------------------------------
    POCKETS = {"ITEM": "items", "BALL": "poke_balls", "KEY_ITEM": "key_items", "TM_HM": "tm_case"}

    def build_items(self):
        g3 = json.loads((self.B.OUT / "games" / "emerald" / "items.json").read_text(encoding="utf-8"))["items"]
        g3_names = {norm(i["name"]): i["name"] for i in g3}
        machine_move = {m["item"]: m["move"] for m in self.S.machines}
        catalog = []
        for it in self.items_raw:
            if not it["attr"] or not it["name"] or it["name"].startswith("TERU-SAMA"):
                continue
            iid = self.item_ids[it["const"]]
            raw_name = gb_text(it["name"])
            name = ITEM_NAME_FIXES.get(iid) or (iid.upper() if iid in machine_move else g3_names.get(norm(raw_name)) or title(it["name"]))
            pocket = it["attr"]["pocket"]
            rec = OrderedDict(id=iid, num=it["num"], name=name, price=it["attr"]["price"], pocket=self.POCKETS.get(pocket, pocket.lower()),
                              key_item=pocket == "KEY_ITEM", description=it["description"] if it["description"] != "?" else "")
            if iid in machine_move:
                mv = machine_move[iid]
                rec["machine"] = {"kind": iid[:2], "number": int(iid[2:]), "move": mv}
                rec["description"] = next(m["description"] for m in self.S.moves if m["id"] == mv)
            if iid in C.KEY_ITEMS:
                rec["unlocks"] = C.KEY_ITEMS[iid]
            catalog.append(rec)
        self.items = catalog
        ids = {i["id"] for i in catalog}
        prices = {i["id"]: i["price"] for i in catalog}
        marts = self.d.marts()
        placements, seen = [], set()
        for const in self.maps:
            loc = self.loc_of(const)
            if not loc:
                continue
            for e in self.events[const]:
                kind = e["kind"]
                if kind in ("itemball", "hiddenitem", "giveitem"):
                    item = e["args"][0]
                    if item not in self.item_ids:
                        continue
                    iid = self.item_ids[item]
                    if kind == "itemball" and e.get("orphan"):
                        continue
                    method = {"itemball": "item_ball", "hiddenitem": "hidden", "giveitem": "gift"}[kind]
                    qty = int(e["args"][1]) if kind != "hiddenitem" and len(e["args"]) > 1 and e["args"][1] else 1
                    key = (loc, iid, method, e["flag"]) if e.get("flag") else (const, iid, method, e["label"])
                    if key in seen:
                        continue
                    seen.add(key)
                    rec = OrderedDict(item=iid, quantity=qty, method=method, location=loc, area=self.area_of(const))
                    if "coins" in e:
                        rec["method"] = "game_corner"
                        rec["coins"] = e["coins"]
                    rec["requires"] = self.requires_for(const, ITEM_REQUIRES.get(iid, []) + (["item:coin_case"] if "coins" in e else []))
                    if kind == "hiddenitem" and e.get("coords"):
                        rec["coords"] = list(e["coords"])
                    rec["source"] = {"decomp": e["label"]}
                    placements.append(rec)
                elif kind == "pokemart" and e["args"][1] in marts:
                    for item in marts[e["args"][1]]:
                        iid = self.item_ids[item]
                        key = (const, iid, "mart")
                        if key in seen:
                            continue
                        seen.add(key)
                        placements.append(OrderedDict(item=iid, quantity=None, method="mart", location=loc, area=self.area_of(const),
                                                      price=prices[iid], requires=self.requires_for(const), source={"decomp": e["args"][1]}))
        for pl in placements:
            assert pl["item"] in ids, pl
        placements.sort(key=lambda r: (self.loc_order[r["location"]], r["area"], r["method"], r["item"]))
        self.placements = placements

    # -- trainers & bosses --------------------------------------------------------------------
    def build_trainers(self):
        d = self.d
        parties = d.trainer_parties()
        ids = d.trainer_ids()
        index = {(cls, const): n for (cls, n), const in ids.items()}
        class_names = d.trainer_class_names()
        dvs = d.trainer_dvs()
        base = d.base_stats()
        evos = d.evos_attacks(self.species_consts)
        where = defaultdict(list)
        for const in self.maps:
            if not self.loc_of(const):
                continue
            evs = self.events[const]
            trainer_classes = {e["args"][0] for e in evs if e["kind"] == "trainer"}
            for e in evs:
                if e["kind"] == "trainer" or (e["kind"] == "loadtrainer" and e["args"][0] not in trainer_classes):
                    key = (e["args"][0], e["args"][1])
                    if key not in index:
                        raise SystemExit(f"{self.game}: unknown trainer {key} on {const}")
                    if const not in where[key]:
                        where[key].append(const)
        boss_consts = set()
        for b in C.bosses(self.game):
            boss_consts.add(b[4])
        out, used_ids = [], set()
        self.trainer_by_const = {}
        for (cls, tconst), maps_ in where.items():
            n = index[(cls, tconst)]
            t = parties.get((cls, n))
            if not t:
                raise SystemExit(f"{self.game}: no party for {cls} {tconst}")
            maps_ = sorted(maps_, key=lambda m: (self.loc_order[self.loc_of(m)], m))
            tid = tconst.lower()
            if tid in used_ids:
                tid = f"{cls.lower()}_{tid}"
            used_ids.add(tid)
            dv = dvs[cls]
            party = []
            for mon in t["party"]:
                sp = self.species(mon["species"])
                custom = "moves" in mon
                moves = [self.S.move_id(m) for m in mon["moves"]] if custom else self.default_moves([(lvl, self.S.move_id(m)) for lvl, m in evos[mon["species"]][1]], mon["level"])
                p = OrderedDict(species=sp, level=mon["level"], moves=moves, moves_custom=custom, iv=round(sum(dv) / 4),
                                dvs=OrderedDict(atk=dv[0], def_=dv[1], spe=dv[2], spc=dv[3]), gender=self.gender(base[mon["species"]]["gender"], dv[0]))
                p["dvs"] = OrderedDict((k.rstrip("_"), v) for k, v in p["dvs"].items())
                if mon.get("item") and mon["item"] != "NO_ITEM":
                    p["held_item"] = self.item_ids[mon["item"]]
                party.append(p)
            name = t["name"].title() if t["name"] not in ("?", "") else "Rival"
            rec = OrderedDict(id=tid, name=name if not cls.startswith("RIVAL") else "Rival", class_id=cls.lower(), class_name=class_names.get(cls, title(cls)))
            if cls.startswith("RIVAL"):
                rec["rom_name"] = t["name"]
            rec.update(location=self.loc_of(maps_[0]), area=self.area_of(maps_[0]), double_battle=False,
                       is_boss=any(tconst == b or tconst.startswith(b + "_") for b in boss_consts), items=[],
                       max_level=max(m["level"] for m in party), party=party)
            if len(maps_) > 1:
                rec["other_areas"] = [self.area_of(m) for m in maps_[1:]]
            rec["source"] = {"decomp": f"data/trainers/parties.asm {cls} #{n} ({tconst})"}
            out.append(rec)
            self.trainer_by_const[tconst] = rec
        out.sort(key=lambda r: (self.loc_order[r["location"]], r["area"], r["id"]))
        self.trainers = out

    @staticmethod
    def default_moves(level_up, level):
        moves = []
        for lvl, m in level_up:
            if lvl > level:
                break
            if m in moves:
                continue
            moves.append(m)
        return moves[-4:]

    def gender(self, ratio, atk_dv):
        if ratio == "GENDER_UNKNOWN":
            return None
        if ratio == "GENDER_F0":
            return "male"
        if ratio == "GENDER_F100":
            return "female"
        return "female" if atk_dv <= C.FEMALE_MAX_ATK_DV[ratio] else "male"

    def build_bosses(self):
        bosses = []
        for bid, name, kind, loc, spec, extra in C.bosses(self.game):
            if spec.startswith(("RIVAL1_", "RIVAL2_")):
                consts = [(C.RIVAL_STARTER_TO_PLAYER[k.rsplit("_", 1)[1]], k) for k in self.trainer_by_const if k.startswith(spec + "_")]
                consts.sort(key=lambda x: C.STARTERS.index(x[0]))
                if len(consts) != 3:
                    raise SystemExit(f"{self.game}: rival {spec} has {len(consts)} variants")
            else:
                consts = [(None, spec)]
            variants, area = [], None
            for starter, const in consts:
                t = self.trainer_by_const.get(const)
                if not t:
                    raise SystemExit(f"{self.game}: boss trainer {const} ({bid}) is not battled on any map")
                areas = [t["area"]] + t.get("other_areas", [])
                here = [a for a in areas if self.loc_of("MAP_" + a.upper()) == loc]
                if not here:
                    raise SystemExit(f"{self.game}: boss {bid}: {const} is not battled in {loc} ({areas})")
                area = area or here[0]
                variants.append(OrderedDict(player_starter=starter, trainer=t["id"], max_level=t["max_level"], party_size=len(t["party"])))
            rec = OrderedDict(id=bid, name=name, kind=kind, location=loc, area=area)
            for k in ("badge", "gym", "optional", "postgame", "rematch", "nzsav"):
                if k in extra:
                    rec[k] = extra[k]
            rec["level_cap"] = max(v["max_level"] for v in variants)
            rec["variants"] = variants
            bosses.append(rec)
        self.bosses = bosses

    def build_timeline(self):
        boss_after = defaultdict(list)
        for b in self.bosses:
            boss_after[C.BOSS_AFTER.get(b["id"], b["location"])].append(b["id"])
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

    # -- field moves ----------------------------------------------------------------------------
    def field_moves(self):
        text = self.d.raw("engine/events/overworld.asm")
        badge_of = {}
        for fm in C.FIELD_MOVES:
            label = "".join(w.capitalize() for w in fm.split("_")) + "Function:"
            body = text[text.index(label):]
            m = re.search(r"ld de, ENGINE_(\w+)BADGE", body)
            badge_of[fm] = m.group(1).lower()
        out = OrderedDict()
        for fm, hm in C.FIELD_MOVES.items():
            out[fm] = {"requires": [f"item:{hm}", f"badge:{badge_of[fm]}"], "badge": badge_of[fm], "hm": hm}
        for fm, tm in C.TM_FIELD_MOVES.items():
            out[fm] = {"requires": [f"item:{tm}"], "badge": None, "hm": None, "tm": tm}
        return out

    # -- write --------------------------------------------------------------------------------
    def write(self):
        B, g = self.B, self.game
        dump = B.dump
        dump(self.out / "species.json", OrderedDict(**header(g, "species"), species=self.species_list))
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
        src = self.lock[self.lock_key]
        badges = []
        for i, b in enumerate(C.BADGES):
            boss = next(x["id"] for x in self.bosses if x.get("badge") == b)
            badges.append({"id": b, "num": i + 1, "name": b.capitalize() + " Badge", "leader": boss, "boss": boss})
        game = OrderedDict(**header(g, "game"))
        game.update(
            id=g, name=self.title, generation=2, region="johto", status="complete", shared_data=SHARED, counterpart=COUNTERPART[g],
            version_group=VERSION_GROUP[g],
            mechanics={"breeding": {"location": "route_34", "label": "the Route 34 Day-Care", "requires": []}},
            starters=list(C.STARTERS),
        )
        if g in C.PLAYERS:
            game["players"] = C.PLAYERS[g]
        game.update(
            badges=badges,
            field_moves=self.field_moves(),
            story_flags=C.STORY_FLAGS,
            encounter_methods=[{"id": k, "requires": v} for k, v in C.METHOD_REQUIRES.items()],
            timeline=self.timeline,
            files={"species": "species.json", "learnsets": "learnsets.json", "tutors": "tutors.json", "locations": "locations.json",
                   "encounters": "encounters.json", "special_encounters": "special_encounters.json", "items": "items.json",
                   "item_locations": "item_locations.json", "trainers": "trainers.json", "bosses": "bosses.json", "sprites": "sprites/"},
            counts={"species": len(self.species_list), "locations": len(self.locations), "encounter_tables": len(self.encounters),
                    "special_encounters": len(self.special), "items": len(self.items), "item_locations": len(self.placements),
                    "trainers": len(self.trainers), "bosses": len(self.bosses), "tutors": len(self.tutors)},
            sources=[
                {"id": self.lock_key, "url": src["url"], "commit": src["commit"], "role": "authoritative for all numeric data, scripts, sprites"},
                {"id": "bulbapedia", "url": "https://bulbapedia.bulbagarden.net/",
                 "role": "human context only: gift/static notes, progression gates (tools/data/tgxdata/gen2_curated.py)"},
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


def build_gen2(B, lock):
    """Build shared/gen2 and Gold, Silver and Crystal into data/. Returns the builds by game id."""
    roots = {}
    for key in ("pokegold", "pokecrystal"):
        root = B.CACHE / "src" / f"{key}-{lock[key]['commit']}"
        if not root.exists():
            raise SystemExit(f"missing {root}; run tools/data/fetch.py first")
        roots[key] = root
    decomps = {g: Gen2Decomp(roots[GAMES[g][0]], g) for g in GAMES}
    shared = Shared(B, decomps)
    shared.build(lock)
    builds = {g: Gen2GameBuild(B, g, decomps[g], shared, lock) for g in GAMES}
    for b in builds.values():
        b.prepare()
        b.build_locations()
        b.build_encounters()
        b.build_special()
    obtain = {g: b.obtainable() for g, b in builds.items()}
    for g, b in builds.items():
        b.build_species(obtain)
        b.build_learnsets()
        b.build_tutors()
        b.build_items()
        b.build_trainers()
        b.build_bosses()
        b.build_timeline()
        b.write()
        print(f"{g}: " + ", ".join(f"{k}={v}" for k, v in json.loads((b.out / 'game.json').read_text())["counts"].items()))
        for w in b.warnings:
            print("  warning:", w)
    shared.build_sets(lock, builds["crystal"].species_list, builds["crystal"].items)
    return builds

