"""Builds data/shared/gen1 and data/games/{red,blue,yellow} from pret/pokered and pret/pokeyellow.

Run through tools/data/build_gen1.py, with build.py passed in as `B` for its shared helpers (dump,
nice, pokemondb_slug, OUT, CACHE). The output follows docs/data-schema.md (contract v2); the Gen 1
specifics are documented there.

Ids: species and moves share their numbers with later generations (1-151, 1-165), so they take the
ids and display names already in data/shared/gen2 and data/games/crystal (written by build.py).
Items keep their Gen 1 constants, lowercased (TMs and HMs become tm01-tm50 and hm01-hm05).
"""

import hashlib
import json
import re
import shutil
from collections import OrderedDict, defaultdict

from . import gen1_curated as C
from .gen1 import Gen1Decomp, build_gen1_sprites
from .gen2 import title, weights_to_percent
from .gen2_build import gen2_role, _aggregate
from .smogon import build_sets, norm
from .typechart import chart as era_chart
from .world import camel_words

SCHEMA_VERSION = 2
GAMES = {"red": ("pokered", "Pokémon Red"), "blue": ("pokered", "Pokémon Blue"), "yellow": ("pokeyellow", "Pokémon Yellow")}
COUNTERPART = {"red": "blue", "blue": "red", "yellow": None}
VERSION_GROUP = {"red": "red_blue", "blue": "red_blue", "yellow": "yellow"}
SHARED = "shared/gen1"
PHYSICAL = {"normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost"}
# Smogon formats a cartridge run can learn from: no tradebacks, Stadium, cups or 1v1.
SMOGON_FORMATS = {"ubers", "ou", "uu", "nu", "pu", "zu", "lc"}
# Gen 1 effects whose chance is fixed by the effect itself (engine/battle/effects.asm).
EFFECT_CHANCE = {"BURN_SIDE_EFFECT1": 10, "FREEZE_SIDE_EFFECT1": 10, "PARALYZE_SIDE_EFFECT1": 10, "BURN_SIDE_EFFECT2": 30,
                 "FREEZE_SIDE_EFFECT2": 30, "PARALYZE_SIDE_EFFECT2": 30, "FLINCH_SIDE_EFFECT1": 10, "FLINCH_SIDE_EFFECT2": 30,
                 "POISON_SIDE_EFFECT1": 20, "POISON_SIDE_EFFECT2": 40, "CONFUSION_SIDE_EFFECT": 10, "ATTACK_DOWN_SIDE_EFFECT": 33,
                 "DEFENSE_DOWN_SIDE_EFFECT": 33, "SPEED_DOWN_SIDE_EFFECT": 33, "SPECIAL_DOWN_SIDE_EFFECT": 33}
PRIORITY = {"QUICK_ATTACK": 1, "COUNTER": -1}
NAME_FIXES = [(r"\bPokecenter\b", "Pokémon Center"), (r"\bPokemon\b", "Pokémon"), (r"\bMt\b", "Mt."), (r"\bSs\b", "S.S."),
              (r"\bReds\b", "Red's"), (r"\bBlues\b", "Blue's"), (r"\bOaks\b", "Oak's"), (r"\bBills\b", "Bill's"),
              (r"\bMr Fujis\b", "Mr. Fuji's"), (r"\bMr Psychics\b", "Mr. Psychic's"), (r"\bMelanies\b", "Melanie's"),
              (r"\bCopycats\b", "Copycat's"), (r"\bWardens\b", "Warden's"), (r"\bLoreleis\b", "Lorelei's"), (r"\bBrunos\b", "Bruno's"),
              (r"\bAgathas\b", "Agatha's"), (r"\bLances\b", "Lance's"), (r"\bChampions\b", "Champion's"), (r"\bCaptains\b", "Captain's"),
              (r"\bDigletts\b", "Diglett's"), (r"\bGrandpas\b", "Grandpa's"), (r"\bRaters\b", "Rater's"), (r"\bDaycare\b", "Day-Care"),
              (r"\bSilph Co\b", "Silph Co."), (r"\bB(\d)f\b", r"B\1F"), (r"\b(\d+)f\b", r"\1F")]
ITEM_NAME_FIXES = {"s_s_ticket": "S.S. Ticket", "exp_all": "Exp. All", "pp_up": "PP Up", "hp_up": "HP Up", "x_accuracy": "X Accuracy",
                   "oaks_parcel": "Oak's Parcel", "thunder_stone": "Thunderstone", "nugget": "Nugget", "max_elixer": "Max Elixer",
                   "elixer": "Elixer", "surfboard": "Surfboard"}


def header(game, kind):
    h = OrderedDict(schema_version=SCHEMA_VERSION, kind=kind)
    if game:
        h["game"] = game
    return h


def type_id(const):
    return C.TYPE_CONST.get(const, const.lower())


# ---------------------------------------------------------------- shared/gen1

class Shared:
    """The Gen 1 shared data (types, moves, machines, sets), built from Red and checked against Blue and Yellow."""

    def __init__(self, B, decomps):
        self.B = B
        self.d = decomps["red"]
        gen2_moves = json.loads((B.OUT / "shared" / "gen2" / "moves.json").read_text(encoding="utf-8"))["moves"]
        self.g2_move = {m["num"]: m for m in gen2_moves}
        crystal = json.loads((B.OUT / "games" / "crystal" / "species.json").read_text(encoding="utf-8"))["species"]
        self.species_by_dex = {s["dex"]: s for s in crystal}
        self.move_ids = {k: self.g2_move[n]["id"] for n, k in self.d.move_consts().items()}
        for g, d in decomps.items():
            if d.moves() != self.d.moves():
                diff = [(a["const"], b["const"]) for a, b in zip(d.moves(), self.d.moves()) if a != b]
                raise SystemExit(f"{g}: Gen 1 move data differs from Red's: {diff[:5]}")
            if d.type_matchups() != self.d.type_matchups():
                raise SystemExit(f"{g}: Gen 1 type chart differs from Red's")
            if d.tmhm_moves() != self.d.tmhm_moves():
                raise SystemExit(f"{g}: Gen 1 TM/HM list differs from Red's")

    def move_id(self, const):
        if const not in self.move_ids:
            raise SystemExit(f"unknown Gen 1 move {const}")
        return self.move_ids[const]

    def build(self):
        out = self.B.OUT / SHARED
        d = self.d
        tconsts = d.enum("constants/type_constants.asm")
        types = sorted(((type_id(k), v) for k, v in tconsts.items() if isinstance(v, int) and type_id(k) in C.TYPES), key=lambda x: x[1])
        assert [t for t, _ in types] == C.TYPES, types
        real = [t for t, _ in types]
        matrix = {a: {dd: 1.0 for dd in real} for a in real}
        for a, dd, mult in d.type_matchups():
            matrix[type_id(a)][type_id(dd)] = mult
        ref = era_chart("gen1")
        for a in real:
            for dd in real:
                if matrix[a][dd] != ref[a][dd]:
                    raise SystemExit(f"Gen 1 type chart: {a} vs {dd} is {matrix[a][dd]} in the decomp, {ref[a][dd]} in typechart.gen1")
        self.B.dump(out / "types.json", OrderedDict(
            **header(None, "types"),
            types=[{"id": t, "name": t.capitalize(), "num": v, "category": "physical" if t in PHYSICAL else "special"} for t, v in types],
            chart={a: matrix[a] for a in real}, foresight_exceptions=[],
            notes="chart[attacker][defender] = damage multiplier. Dual types multiply. The Gen 1 chart: Ghost does nothing to Psychic, "
                  "Bug and Poison are super effective on each other, Ice is neutral on Fire. No Dark or Steel."))
        moves = []
        for i, m in enumerate(d.moves()):
            num = i + 1
            g2 = self.g2_move[num]
            t = type_id(m["type"])
            cat = "status" if m["power"] == 0 else ("physical" if t in PHYSICAL else "special")
            moves.append(OrderedDict(id=g2["id"], num=num, name=g2["name"], type=t, category=cat, power=m["power"], accuracy=m["accuracy"],
                                     pp=m["pp"], priority=PRIORITY.get(m["const"], 0),
                                     effect=m["effect"].removesuffix("_EFFECT").lower(),
                                     effect_chance=EFFECT_CHANCE.get(m["effect"], 0), description=g2["description"]))
        self.moves = moves
        self.B.dump(out / "moves.json", OrderedDict(**header(None, "moves"), moves=moves,
                    notes="Gen 1 battle data from pokered (Yellow agrees). category follows the type. Gen 1 has no move descriptions: "
                          "description is Gen 2's text for the move."))
        tms, hms = d.tmhm_moves()
        machines = [OrderedDict(item=f"tm{n:02d}", kind="tm", number=n, move=self.move_id(m)) for n, m in enumerate(tms, 1)]
        machines += [OrderedDict(item=f"hm{n:02d}", kind="hm", number=n, move=self.move_id(m)) for n, m in enumerate(hms, 1)]
        self.machines = machines
        self.B.dump(out / "machines.json", OrderedDict(**header(None, "machines"), machines=machines))

    def build_sets(self, lock, species, items):
        src = lock["smogon_sets_gen1"]
        path = self.B.CACHE / "smogon" / f"gen1-{src['commit']}.json"
        if not path.exists():
            raise SystemExit(f"missing {path}; run tools/data/fetch.py first")
        raw = json.loads(path.read_text(encoding="utf-8"))
        raw = {k: {f: s for f, s in v.items() if f in SMOGON_FORMATS} for k, v in raw.items()}
        raw = {k: v for k, v in raw.items() if v}
        sets, warnings = build_sets(raw, species, self.moves, [], items, [])
        cat = {m["id"]: m["category"] for m in self.moves}
        for sp_sets in sets.values():
            for s in sp_sets:
                s["role"] = gen2_role(s, cat)
        self.B.dump(self.B.OUT / SHARED / "sets.json", OrderedDict(
            **header(None, "sets"),
            source={"name": "Smogon RBY sets via pkmn/smogon", "url": src["url"], "commit": src["commit"], "path": src["path"], "license": src["license"]},
            notes="Competitive sets, not in-game advice: treat them as a strong signal. moves[] is one list per slot; more than one id is a "
                  "choice. Gen 1 has no natures, abilities or items; Smogon maxes every stat's DVs and stat experience. role comes from "
                  "the moves' categories (by type). Only the cartridge formats are kept (no tradebacks, Stadium, cups or 1v1).",
            species=sets))
        print(f"gen1 sets: {len(sets)} species, {sum(len(v) for v in sets.values())} sets")
        for w in warnings:
            print("  warning:", w)


# ---------------------------------------------------------------- per game

class Gen1GameBuild:
    def __init__(self, B, game, d, shared, lock):
        self.B, self.game, self.d, self.S, self.lock = B, game, d, shared, lock
        self.lock_key, self.title = GAMES[game]
        self.out = B.OUT / "games" / game
        self.warnings = []
        self.y = game == "yellow"

    def nice(self, name):
        name = self.B.nice(name)
        for a, b in NAME_FIXES:
            name = re.sub(a, b, name)
        return name

    # -- prepare ----------------------------------------------------------------
    def prepare(self):
        d = self.d
        self.maps = d.maps()
        self.label_to_map = {v["label"]: k for k, v in self.maps.items()}
        self.objects = {c: d.map_objects(m["label"]) for c, m in self.maps.items()}
        self.scripts = {c: d.script_text(m["label"]) for c, m in self.maps.items()}
        self.dex_species = d.species_by_dex()
        self.sid = {c: self.S.species_by_dex[i + 1]["id"] for i, c in enumerate(self.dex_species)}
        self.items_raw = d.items()
        self.item_ids = {const: self.item_id(const) for _, const, _, _, _ in self.items_raw}
        tms, hms = d.tmhm_moves()
        self.item_ids.update({f"TM_{m}": f"tm{i:02d}" for i, m in enumerate(tms, 1)})
        self.item_ids.update({f"HM_{m}": f"hm{i:02d}" for i, m in enumerate(hms, 1)})

    def item_id(self, const):
        tms, hms = self.d.tmhm_moves()
        if const.startswith("TM_") and const[3:] in tms:
            return f"tm{tms.index(const[3:]) + 1:02d}"
        if const.startswith("HM_") and const[3:] in hms:
            return f"hm{hms.index(const[3:]) + 1:02d}"
        return const.lower()

    def species(self, const):
        if const not in self.sid:
            raise SystemExit(f"{self.game}: unknown species {const}")
        return self.sid[const]

    def species_name(self, const):
        return self.S.species_by_dex[self.dex_species.index(const) + 1]["name"]

    # -- locations ----------------------------------------------------------------
    def build_locations(self):
        maps = self.maps
        by_group = defaultdict(list)
        for const, m in maps.items():
            by_group[m["group"]].append(const)
        self.wild = self.d.wild()
        self.fishing = self.fishing_maps()
        wild_maps = set(self.wild) | set(self.fishing)
        self.map_to_loc, assigned, locs = {}, set(), []
        explicit = {e[4:] for l in C.LOCATIONS for e in l[2] if e.startswith("MAP_")}
        for lid, name, entries, region, req, kind, extra in C.LOCATIONS:
            areas = []
            for entry in entries:
                if entry.startswith("MAP_"):
                    consts = [entry[4:]] if entry[4:] in maps else []
                else:
                    consts = [c for c in by_group.get(entry, []) if c not in explicit]
                for const in consts:
                    if const in assigned or "MAP_" + const in C.EXCLUDED_MAPS:
                        continue
                    assigned.add(const)
                    self.map_to_loc[const] = lid
                    a = OrderedDict(id=self.area_of(const), name=C.AREA_NAMES.get("MAP_" + const) or self.nice(camel_words(maps[const]["label"])),
                                    map="MAP_" + const, has_wild_encounters=const in wild_maps)
                    if C.AREA_REQUIRES.get("MAP_" + const):
                        a["requires"] = C.AREA_REQUIRES["MAP_" + const]
                    areas.append(a)
            if not areas:
                raise SystemExit(f"{self.game}: location {lid} has no maps")
            locs.append(OrderedDict(id=lid, name=name, region=region, kind=kind, requires=list(C.pick(req, self.game) or []),
                                    postgame=lid in C.POSTGAME, encounter_areas=[a["id"] for a in areas if a["has_wild_encounters"]], areas=areas))
        leftover = sorted(c for c in maps if c not in assigned and "MAP_" + c not in C.EXCLUDED_MAPS and not c.startswith("UNUSED_MAP"))
        if leftover:
            raise SystemExit(f"{self.game}: maps not assigned to a location: {leftover}")
        stray = sorted(c for c in wild_maps if c not in assigned)
        if stray:
            raise SystemExit(f"{self.game}: wild maps not assigned to a location: {stray}")
        self.locations = locs
        self.loc_by_id = {l["id"]: l for l in locs}
        self.loc_order = {l["id"]: i for i, l in enumerate(locs)}

    @staticmethod
    def area_of(const):
        return const.lower()

    def loc_of(self, const):
        return self.map_to_loc.get(const)

    def requires_for(self, const, extra=()):
        loc = self.loc_by_id.get(self.loc_of(const))
        req = list(loc["requires"]) if loc else []
        for r in C.AREA_REQUIRES.get("MAP_" + const, []) + list(extra):
            if r not in req:
                req.append(r)
        return req

    def fishing_maps(self):
        """Maps you can fish in: the Super Rod's own list (`SuperRodData` / `SuperRodFishingSlots`), which names
        every map with fishable water. The Old and Good Rods work on any water, the same everywhere."""
        return [m for m in self.d.super_rod() if m in self.maps]

    # -- encounters ------------------------------------------------------------------
    def build_encounters(self):
        d = self.d
        pct = weights_to_percent(d.wild_probabilities())
        assert pct == [20, 20, 15, 10, 10, 10, 5, 5, 4, 1], pct
        tables = defaultdict(list)
        for const, t in self.wild.items():
            for kind, (rate, rows) in t.items():
                key = "surf" if kind == "water" else ("safari" if const.startswith("SAFARI_ZONE") else "land")
                slots = [OrderedDict(slot=j, species=self.species(sp), min_level=lvl, max_level=lvl, rate=pct[j]) for j, (lvl, sp) in enumerate(rows)]
                tables[const].append(self.method(key, rate, slots, const))
        good = d.good_rod()
        sup = d.super_rod()
        for const in self.fishing:
            tables[const].append(self.method("old_rod", None, [OrderedDict(slot=0, species="magikarp", min_level=5, max_level=5, rate=100)], const))
            gp = weights_to_percent([1] * len(good))
            tables[const].append(self.method("good_rod", None, [OrderedDict(slot=j, species=self.species(sp), min_level=lvl, max_level=lvl, rate=gp[j])
                                                               for j, (lvl, sp) in enumerate(good)], const))
            rows = sup[const]
            sp_ = weights_to_percent([w for w, _, _ in rows])
            tables[const].append(self.method("super_rod", None, [OrderedDict(slot=j, species=self.species(s), min_level=lvl, max_level=lvl, rate=r)
                                                                for j, ((_, lvl, s), r) in enumerate(zip(rows, sp_))], const))
        out = []
        order = {"land": 0, "safari": 0, "surf": 1, "old_rod": 2, "good_rod": 3, "super_rod": 4}
        for const in self.maps:
            if const not in tables:
                continue
            ms = sorted(tables[const], key=lambda m: order[m["method"]])
            out.append(OrderedDict(area=self.area_of(const), location=self.loc_of(const), variant="default", requires=[], methods=ms))
        out.sort(key=lambda e: (self.loc_order[e["location"]], [a["id"] for a in self.loc_by_id[e["location"]]["areas"]].index(e["area"])))
        self.encounters = out

    def method(self, key, rate, slots, const):
        rec = OrderedDict(method=key)
        rec["requires"] = list(C.METHOD_REQUIRES[key]) + [r for r in C.AREA_REQUIRES.get("MAP_" + const, []) if r not in C.METHOD_REQUIRES[key]]
        if rate is not None:
            rec["encounter_rate"] = rate
        rec["species"] = _aggregate(slots)
        rec["slots"] = slots
        notes = []
        if ("MAP_" + const, key) in C.TABLE_NOTES:
            notes.append(C.TABLE_NOTES[("MAP_" + const, key)])
        notes.append({"safari": C.SAFARI_NOTE, "surf": C.SURF_NOTE, "old_rod": C.OLD_ROD_NOTE, "good_rod": C.GOOD_ROD_NOTE,
                      "super_rod": C.pick(C.SUPER_ROD_NOTE, self.game)}.get(key, ""))
        notes = [n for n in notes if n]
        if notes:
            rec["notes"] = " ".join(notes)
        return rec

    # -- special encounters -------------------------------------------------------------
    def build_special(self):
        g = self.game
        out = []
        starters = C.pick(C.STARTERS, g)
        lab = self.scripts["OAKS_LAB"] + "\n" + self.scripts["PALLET_TOWN"]
        lv = re.findall(r"ld a, (\d+)\s*\n\s*ld \[wCurEnemyLevel\], a", lab)
        if not lv:
            raise SystemExit(f"{g}: starter level not found in OaksLab/PalletTown")
        out.append(OrderedDict(id="starter", type="starter", name="Starter", location="pallet_town", area="oaks_lab",
                               species_options=list(starters), level=int(lv[0]), choice_group="starter", requires=[],
                               notes=("Pikachu, caught by Professor Oak on Route 1. It follows you and won't evolve." if self.y else
                                      "Professor Oak's three Pokémon, in his lab in Pallet Town."),
                               source={"decomp": "scripts/OaksLab.asm" + (", scripts/PalletTown.asm" if self.y else "")}))
        # gifts: `lb bc, SPECIES, level` / `ld c, level` before `call GivePokemon`
        given = set()
        for const, text in self.scripts.items():
            label = self.maps[const]["label"]
            for m in re.finditer(r"call GivePokemon", text):
                before = text[max(0, m.start() - 400):m.start()]
                mm = list(re.finditer(r"lb bc, (\w+), (\d+)", before))
                if mm and before.rfind("lb bc") > before.rfind("ld c,"):
                    sp, lvl = mm[-1].group(1), int(mm[-1].group(2))
                else:
                    sp, lvl = None, int(re.findall(r"ld c, (\d+)", before)[-1])
                cur = C.GIFTS.get((label, sp))
                if not cur:
                    raise SystemExit(f"{g}: uncurated gift {(label, sp)}")
                if (label, sp) in given:
                    continue
                given.add((label, sp))
                if cur["type"] == "fossil":
                    for f in C.FOSSILS:
                        rec = OrderedDict(id=f["id"], type="fossil", name=f["name"], location=self.loc_of(const), area=self.area_of(const))
                        if "species" in f:
                            rec["species"] = f["species"]
                        else:
                            rec["species_options"] = f["species_options"]
                            rec["choice_group"] = f["choice_group"]
                        rec.update(level=lvl, obtained_at=f["obtained_at"], requires=self.requires_for(const), notes=f["notes"],
                                   source={"decomp": f"scripts/{label}.asm (GivePokemon, wFossilMon)"})
                        out.append(rec)
                    continue
                rec = OrderedDict(id=cur["id"], type=cur["type"], name=cur["name"], location=self.loc_of(const), area=self.area_of(const))
                if sp:
                    rec["species"] = self.species(sp)
                else:
                    rec["species_options"] = cur["species_options"]
                    rec["choice_group"] = cur["choice_group"]
                rec["level"] = lvl
                if cur.get("cost"):
                    rec["cost"] = cur["cost"]
                rec["requires"] = self.requires_for(const, cur.get("requires", []))
                rec["notes"] = cur["notes"]
                rec["source"] = {"decomp": f"scripts/{label}.asm (GivePokemon)"}
                out.append(rec)
        # statics: map objects with a species and level, and scripted wild battles
        found = []
        for const, objs in self.objects.items():
            for o in objs:
                a = o["args"]
                if len(a) == 2 and a[0] in self.sid and not a[0].startswith("OPP_"):
                    found.append((const, a[0], int(a[1]), f"data/maps/objects/{self.maps[const]['label']}.asm {o['text']}"))
        for const, text in self.scripts.items():
            for m in re.finditer(r"ld a, (\w+)\s*\n\s*ld \[wCurOpponent\], a\s*\n\s*ld a, (\d+)\s*\n\s*ld \[wCurEnemyLevel\], a", text):
                found.append((const, m.group(1), int(m.group(2)), f"scripts/{self.maps[const]['label']}.asm"))
            for m in re.finditer(r"ld a, (\d+)\s*\n\s*ld \[wCurEnemyLevel\], a\s*\n\s*ld a, (\w+)\s*\n\s*ld \[wCurOpponent\], a", text):
                found.append((const, m.group(2), int(m.group(1)), f"scripts/{self.maps[const]['label']}.asm"))
        statics = defaultdict(list)
        for const, sp, lvl, src in found:
            key = (self.maps[const]["label"], sp)
            if key in C.IGNORED_SCRIPTS or (const == "OAKS_LAB"):
                continue
            cur = C.STATICS.get(key)
            if not cur:
                raise SystemExit(f"{g}: uncurated static {key} ({src})")
            statics[cur["id"]].append((const, sp, lvl, src, cur))
        for sid_, lst in statics.items():
            for i, (const, sp, lvl, src, cur) in enumerate(lst, 1):
                n = len(lst)
                rec = OrderedDict(id=sid_ if n == 1 else f"{sid_}_{i}", type="static", name=cur["name"] if n == 1 else f"{cur['name']} #{i}",
                                  location=self.loc_of(const), area=self.area_of(const), species=self.species(cur.get("species", sp)), level=lvl,
                                  requires=self.requires_for(const, cur.get("requires", [])))
                for k in ("legendary", "uncatchable"):
                    if cur.get(k):
                        rec[k] = cur[k]
                rec["notes"] = cur["notes"]
                rec["source"] = {"decomp": src}
                out.append(rec)
        out += self.trades()
        out += self.prize_mons()
        out.sort(key=lambda x: self.loc_order.get(x["location"], len(self.loc_order)))
        ids = [x["id"] for x in out]
        dup = {i for i in ids if ids.count(i) > 1}
        if dup:
            raise SystemExit(f"{g}: duplicate special ids {dup}")
        self.special = out

    def trades(self):
        table = self.d.trades()
        consts = self.d.trade_constants()
        out = []
        for const, text in self.scripts.items():
            for m in re.finditer(r"(?:ld a, (TRADE_FOR_\w+)|xor a ; (TRADE_FOR_\w+))", text):
                tc = m.group(1) or m.group(2)
                give, get, nick = table[consts.index(tc)]
                sp = self.species(get)
                out.append(OrderedDict(id="trade_" + sp, type="trade", name=f"Trade: {nick.title()} ({self.species_name(get)})",
                                       location=self.loc_of(const), area=self.area_of(const), species=sp, level=None,
                                       requested_species=self.species(give), nickname=nick.title(), requires=self.requires_for(const),
                                       notes=C.TRADE_NOTES, source={"decomp": f"data/events/trades.asm {tc}"}))
        return out

    def prize_mons(self):
        mons, _ = self.d.prizes()
        const = "GAME_CORNER_PRIZE_ROOM"
        return [OrderedDict(id=f"game_corner_{self.species(sp)}", type="game_corner", name=f"{self.species_name(sp)} (Game Corner prize)",
                            location=self.loc_of(const), area=self.area_of(const), species=self.species(sp), level=lvl, cost={"coins": coins},
                            requires=self.requires_for(const, ["item:coin_case"]), notes=f"A Celadon Game Corner prize for {coins} coins.",
                            source={"decomp": "data/events/prizes.asm, data/events/prize_mon_levels.asm"})
                for sp, coins, lvl in mons]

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
        evos = d.evos_moves()
        out, prev = [], {}
        for c in self.dex_species:
            for ev in evos[c][0]:
                prev.setdefault(self.species(ev[-1]), self.species(c))

        def root(sid):
            while sid in prev:
                sid = prev[sid]
            return sid

        mine = {root(x) for x in obtain[self.game]}
        other = COUNTERPART[self.game]
        theirs = {root(x) for x in obtain[other]} if other else None
        sprites = build_gen1_sprites(d, self.dex_species, [self.species(c) for c in self.dex_species], self.out / "sprites")
        for i, c in enumerate(self.dex_species):
            sid = self.species(c)
            g2 = self.S.species_by_dex[i + 1]
            b = base[c]
            st = b["stats"]
            rec = OrderedDict(id=sid, dex=i + 1, name=g2["name"], types=list(OrderedDict.fromkeys(type_id(t) for t in b["types"])),
                              base_stats=OrderedDict(hp=st["hp"], atk=st["atk"], **{"def": st["def"]}, spa=st["spc"], spd=st["spc"], spe=st["spe"]),
                              abilities=[], growth_rate=C.GROWTH[b["growth"]], catch_rate=b["catch_rate"], base_exp=b["base_exp"], ev_yield={},
                              female_percent=None, gender_ratio_byte=255, egg_groups=[], egg_cycles=0, base_friendship=0, held_items={},
                              evolutions=[self.evolution(ev) for ev in evos[c][0]], evolves_from=prev.get(sid), family=root(sid))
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
            return OrderedDict(to=to, method="trade")
        raise SystemExit(f"{self.game}: unknown evolution {ev}")

    # -- learnsets ----------------------------------------------------------------------------
    def level_up(self, const):
        b = self.d.base_stats()[const]
        return [(1, m) for m in b["level1"]] + self.d.evos_moves()[const][1]

    def build_learnsets(self):
        base = self.d.base_stats()
        tms, hms = self.d.tmhm_moves()
        out = OrderedDict()
        for c in self.dex_species:
            machines = []
            for mv in base[c]["tmhm"]:
                if mv in tms:
                    machines.append(f"tm{tms.index(mv) + 1:02d}")
                elif mv in hms:
                    machines.append(f"hm{hms.index(mv) + 1:02d}")
                else:
                    raise SystemExit(f"{self.game}: {c} learns {mv}, not a TM or HM")
            machines.sort(key=lambda x: (x[:2] == "hm", x))
            out[self.species(c)] = OrderedDict(level_up=[[lvl, self.S.move_id(m)] for lvl, m in self.level_up(c)], machines=machines,
                                               tutor=[], egg=[])
        self.learnsets = out

    # -- items ----------------------------------------------------------------------------------
    def build_items(self):
        emerald = json.loads((self.B.OUT / "games" / "emerald" / "items.json").read_text(encoding="utf-8"))["items"]
        g3_names = {norm(i["name"]): i["name"] for i in emerald}
        machine_move = {m["item"]: m["move"] for m in self.S.machines}
        tm_prices = self.d.tm_prices()
        catalog = []
        for num, const, raw_name, price, key in self.items_raw:
            iid = self.item_ids[const]
            if iid in machine_move:
                name = iid.upper()
            else:
                name = ITEM_NAME_FIXES.get(iid) or g3_names.get(norm(raw_name)) or title(raw_name)
            if raw_name.startswith("?") or iid in ("surfboard",):
                continue
            pocket = "key_items" if key else ("poke_balls" if iid.endswith("_ball") else ("tm_case" if iid in machine_move else "items"))
            if iid.startswith("tm"):
                price = tm_prices[int(iid[2:]) - 1]
            rec = OrderedDict(id=iid, num=num, name=name, price=price, pocket=pocket, key_item=key, description="")
            if iid in machine_move:
                mv = machine_move[iid]
                rec["machine"] = {"kind": iid[:2], "number": int(iid[2:]), "move": mv}
                rec["description"] = next(m["description"] for m in self.S.moves if m["id"] == mv)
            if iid in C.KEY_ITEMS:
                rec["unlocks"] = C.KEY_ITEMS[iid]
            catalog.append(rec)
        # TMs and HMs aren't in the item table proper: they are numbered past the items.
        have = {r["id"] for r in catalog}
        for m in self.S.machines:
            if m["item"] not in have:
                n = int(m["item"][2:])
                catalog.append(OrderedDict(id=m["item"], num=(0xC3 + n) if m["kind"] == "hm" else (0xC8 + n), name=m["item"].upper(),
                                           price=tm_prices[n - 1] if m["kind"] == "tm" else 0, pocket="tm_case", key_item=m["kind"] == "hm",
                                           description=next(x["description"] for x in self.S.moves if x["id"] == m["move"]),
                                           machine={"kind": m["kind"], "number": n, "move": m["move"]}))
        self.items = catalog
        ids = {i["id"] for i in catalog}
        prices = {i["id"]: i["price"] for i in catalog}
        placements, seen = [], set()

        def add(rec):
            key = (rec["area"], rec["item"], rec["method"], rec.get("coords") and tuple(rec["coords"]), rec["source"]["decomp"])
            if key not in seen:
                seen.add(key)
                placements.append(rec)

        for const, objs in self.objects.items():
            if not self.loc_of(const):
                continue
            for o in objs:
                a = o["args"]
                if o["sprite"] == "SPRITE_POKE_BALL" and len(a) == 1 and a[0] in self.item_ids:
                    add(OrderedDict(item=self.item_ids[a[0]], quantity=1, method="item_ball", location=self.loc_of(const), area=self.area_of(const),
                                    requires=self.requires_for(const, C.ITEM_REQUIRES.get(self.item_ids[a[0]], [])), source={"decomp": f"data/maps/objects/{self.maps[const]['label']}.asm {o['text']}"}))
        for const, x, y, item in self.d.hidden_items():
            if not self.loc_of(const) or item not in self.item_ids:
                continue
            add(OrderedDict(item=self.item_ids[item], quantity=1, method="hidden", location=self.loc_of(const), area=self.area_of(const),
                            requires=self.requires_for(const, ["item:itemfinder"] if False else []), coords=[x, y],
                            source={"decomp": "data/events/hidden_events.asm"}))
        for const, text in self.scripts.items():
            if not self.loc_of(const):
                continue
            for m in re.finditer(r"lb bc, (\w+), (\d+)\s*\n\s*call GiveItem", text):
                if m.group(1) not in self.item_ids:
                    continue
                iid = self.item_ids[m.group(1)]
                add(OrderedDict(item=iid, quantity=int(m.group(2)), method="gift", location=self.loc_of(const), area=self.area_of(const),
                                requires=self.requires_for(const, C.ITEM_REQUIRES.get(iid, [])),
                                source={"decomp": f"scripts/{self.maps[const]['label']}.asm (GiveItem)"}))
        # gifts given through other scripts: the gym TMs (`ld a, TM_x` + `ld [wGymLeaderNo]`-free), the HM and item NPCs
        for const, text in self.scripts.items():
            if not self.loc_of(const):
                continue
            for m in re.finditer(r"lb bc, ((?:TM|HM)_\w+|[A-Z_]+), (\d+)\s*\n(?:\s*[^\n]*\n){1,2}?\s*call GiveItem", text):
                if m.group(1) not in self.item_ids:
                    continue
                iid = self.item_ids[m.group(1)]
                add(OrderedDict(item=iid, quantity=int(m.group(2)), method="gift", location=self.loc_of(const), area=self.area_of(const),
                                requires=self.requires_for(const, C.ITEM_REQUIRES.get(iid, [])),
                                source={"decomp": f"scripts/{self.maps[const]['label']}.asm (GiveItem)"}))
        # Professor Oak's aides give an item once the Pokédex has enough species caught.
        for const, text in self.scripts.items():
            for m in re.finditer(r"ld a, (\d+)\s*\n\s*ldh \[hOaksAideRequirement\], a\s*\n\s*ld a, (\w+)\s*\n\s*ldh \[hOaksAideRewardItem\]", text):
                add(OrderedDict(item=self.item_ids[m.group(2)], quantity=1, method="gift", location=self.loc_of(const), area=self.area_of(const),
                                requires=self.requires_for(const), hint=f"Professor Oak's aide gives it once you've caught {m.group(1)} kinds of Pokémon.",
                                source={"decomp": f"scripts/{self.maps[const]['label']}.asm (OaksAideScript)"}))
        marts = self.d.marts()
        for label, stock in marts.items():
            const = next((c for c, t in self.scripts.items() if re.search(rf"\b{label}\b", t)), None)
            if not const or not self.loc_of(const):
                continue
            for item in stock:
                iid = self.item_ids[item]
                add(OrderedDict(item=iid, quantity=None, method="mart", location=self.loc_of(const), area=self.area_of(const), price=prices[iid],
                                requires=self.requires_for(const), source={"decomp": label}))
        _, tms = self.d.prizes()
        const = "GAME_CORNER_PRIZE_ROOM"
        for tm, coins in tms:
            add(OrderedDict(item=self.item_ids[tm], quantity=1, method="game_corner", location=self.loc_of(const), area=self.area_of(const),
                            coins=coins, requires=self.requires_for(const, ["item:coin_case"]), source={"decomp": "data/events/prizes.asm"}))
        for pl in placements:
            assert pl["item"] in ids, pl
        placements.sort(key=lambda r: (self.loc_order[r["location"]], r["area"], r["method"], r["item"]))
        self.placements = placements

    # -- trainers & bosses --------------------------------------------------------------------
    def build_trainers(self):
        d = self.d
        parties, notes = d.trainer_parties()
        class_names = d.trainer_class_names()
        where = defaultdict(list)
        for const, objs in self.objects.items():
            if not self.loc_of(const):
                continue
            for o in objs:
                a = o["args"]
                if len(a) == 2 and a[0].startswith("OPP_"):
                    key = (a[0][4:], int(a[1]))
                    if key not in parties:
                        raise SystemExit(f"{self.game}: unknown trainer {key} on {const}")
                    if const not in where[key]:
                        where[key].append(const)
        self.boss_trainers = {}
        for b in C.bosses(self.game):
            cls, nums, _ = b[5]
            const = b[4][4:]
            for n in nums:
                if (cls, n) not in parties:
                    raise SystemExit(f"{self.game}: boss {b[0]} trainer {cls} #{n} has no party")
                if const not in where[(cls, n)]:
                    where[(cls, n)].insert(0, const)
                self.boss_trainers[(cls, n)] = b[0]
        lone, team = (d.lone_moves() if not self.y else (None, None))
        special = d.special_trainer_moves() if self.y else {}
        gym_no = {}
        if not self.y:
            for const, text in self.scripts.items():
                m = re.search(r"ld a, \$(\d)\s*\n\s*ld \[wGymLeaderNo\], a", text)
                if m:
                    for o in self.objects[const]:
                        if len(o["args"]) == 2 and o["args"][0] in {f"OPP_{c}" for c in ("BROCK", "MISTY", "LT_SURGE", "ERIKA", "KOGA", "SABRINA", "BLAINE", "GIOVANNI")}:
                            gym_no[(o["args"][0][4:], int(o["args"][1]))] = int(m.group(1))
        out = []
        self.trainer_by_key = {}
        for (cls, n), maps_ in where.items():
            party_raw = parties[(cls, n)]
            maps_ = sorted(maps_, key=lambda m: (self.loc_order[self.loc_of(m)], m)) if (cls, n) not in self.boss_trainers else maps_
            party = []
            for lvl, sp in party_raw:
                moves = self.default_moves(sp, lvl)
                party.append(OrderedDict(species=self.species(sp), level=lvl, moves=moves, moves_custom=False, iv=8,
                                         dvs=OrderedDict(atk=9, def_=8, spe=8, spc=8)))
            custom = []
            if (cls, n) in gym_no:
                idx, mv = lone[gym_no[(cls, n)] - 1]
                custom.append((idx, 2, mv))
            if team and cls in team:
                custom.append((4, 2, team[cls]))
            if not self.y and cls == "RIVAL3":
                custom.append((0, 2, "SKY_ATTACK"))
                starter = party_raw[-1][1]
                custom.append((5, 2, {"BULBASAUR": "MEGA_DRAIN", "CHARMANDER": "FIRE_BLAST"}.get(self.root_const(starter), "BLIZZARD")))
            for mon, slot, mv in special.get((cls, n), []):
                custom.append((mon - 1, slot - 1, mv))
            for idx, slot, mv in custom:
                if idx < len(party):
                    p = party[idx]
                    ms = list(p["moves"]) + [None] * (4 - len(p["moves"]))
                    ms[slot] = self.S.move_id(mv)
                    p["moves"] = [m for m in ms if m]
                    p["moves_custom"] = True
            for p in party:
                p["dvs"] = OrderedDict((k.rstrip("_"), v) for k, v in p["dvs"].items())
            tid = f"{cls.lower()}_{n}"
            boss = self.boss_trainers.get((cls, n))
            name = (class_names.get(cls) or title(cls)).title()
            if cls.startswith("RIVAL"):
                name = "Rival"
            elif boss and boss.startswith("jessie_james"):
                name = "Jessie & James"
            elif cls in ("BROCK", "MISTY", "LT_SURGE", "ERIKA", "KOGA", "SABRINA", "BLAINE", "GIOVANNI", "LORELEI", "BRUNO", "AGATHA", "LANCE"):
                name = {"LT_SURGE": "Lt. Surge"}.get(cls, cls.title())
            rec = OrderedDict(id=tid, name=name, class_id=cls.lower(), class_name=self.class_name(cls, class_names))
            if cls.startswith("RIVAL"):
                rec["rom_name"] = "BLUE"
            rec.update(location=self.loc_of(maps_[0]), area=self.area_of(maps_[0]), double_battle=False, is_boss=boss is not None, items=[],
                       max_level=max(p["level"] for p in party), party=party)
            if len(maps_) > 1:
                rec["other_areas"] = [self.area_of(m) for m in maps_[1:]]
            rec["source"] = {"decomp": f"data/trainers/parties.asm {cls} #{n}" + (f" ({notes[(cls, n)]})" if notes.get((cls, n)) else "")}
            out.append(rec)
            self.trainer_by_key[(cls, n)] = rec
        out.sort(key=lambda r: (self.loc_order[r["location"]], r["area"], r["class_id"], int(r["id"].rsplit("_", 1)[1])))
        self.trainers = out

    def class_name(self, cls, names):
        n = names.get(cls, cls)
        n = {"RIVAL1": "Rival", "RIVAL2": "Rival", "RIVAL3": "Champion", "PROF.OAK": "Prof. Oak"}.get(cls, n)
        n = n.replace("JR.TRAINER♂", "Jr. Trainer♂").replace("JR.TRAINER♀", "Jr. Trainer♀").replace("POKéMANIAC", "PokéManiac")
        return n if n != n.upper() else " ".join(w.capitalize() for w in n.split()).replace("Lt. Surge", "Lt. Surge")

    def root_const(self, const):
        prev = {}
        for c in self.dex_species:
            for ev in self.d.evos_moves()[c][0]:
                prev.setdefault(ev[-1], c)
        while const in prev:
            const = prev[const]
        return const

    def default_moves(self, const, level):
        """Gen 1's WriteMonMoves: the base-stats level-1 moves, then each level-up move up to `level`,
        a new one pushing out the oldest once four are known."""
        moves = []
        for lvl, m in self.level_up(const):
            if lvl > level:
                break
            mid = self.S.move_id(m)
            if mid in moves:
                continue
            if len(moves) == 4:
                moves.pop(0)
            moves.append(mid)
        return moves

    def build_bosses(self):
        bosses = []
        for bid, name, kind, loc, map_const, (cls, nums, split), extra in C.bosses(self.game):
            variants = []
            for n in nums:
                t = self.trainer_by_key[(cls, n)]
                v = OrderedDict(player_starter=None, trainer=t["id"], max_level=t["max_level"], party_size=len(t["party"]))
                if split == "starter":
                    rival_starter = self.species(self.root_const(self.d.trainer_parties()[0][(cls, n)][-1][1]))
                    v["player_starter"] = C.RIVAL_STARTER_TO_PLAYER[rival_starter]
                elif split == "path":
                    base = C.PATH_BASE[(cls, nums[0])]
                    del v["player_starter"]
                    v = OrderedDict(player_starter=None, rival_path=C.YELLOW_PATH_ORDER[n - base - 1], **v)
                variants.append(v)
            if split == "starter":
                variants.sort(key=lambda v: C.pick(C.STARTERS, self.game).index(v["player_starter"]))
                if sorted(v["player_starter"] for v in variants) != sorted(C.pick(C.STARTERS, self.game)):
                    raise SystemExit(f"{self.game}: rival {bid} variants {variants}")
            if split == "path" and [v["rival_path"] for v in variants] != C.YELLOW_PATH_ORDER:
                raise SystemExit(f"{self.game}: rival {bid} paths {variants}")
            area = self.area_of(map_const[4:])
            if self.loc_of(map_const[4:]) != loc:
                raise SystemExit(f"{self.game}: boss {bid}: {map_const} is not in {loc}")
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

    def field_moves(self):
        text = self.d.read("engine/menus/start_sub_menus.asm")
        out = OrderedDict()
        for fm, hm in C.FIELD_MOVES.items():
            m = re.search(rf"^\.{fm}\s*\n\s*bit BIT_(\w+)BADGE", text, re.M)
            if not m:
                raise SystemExit(f"{self.game}: no badge check for {fm}")
            badge = m.group(1).lower()
            out[fm] = {"requires": [f"item:{hm}", f"badge:{badge}"], "badge": badge, "hm": hm}
        return out

    # -- write --------------------------------------------------------------------------------
    def write(self):
        B, g = self.B, self.game
        dump = B.dump
        dump(self.out / "species.json", OrderedDict(**header(g, "species"), species=self.species_list))
        dump(self.out / "learnsets.json", OrderedDict(**header(g, "learnsets"), learnsets=self.learnsets))
        dump(self.out / "tutors.json", OrderedDict(**header(g, "tutors"), tutors=[]))
        dump(self.out / "locations.json", OrderedDict(**header(g, "locations"), regions=[{"id": "kanto", "name": "Kanto"}], locations=self.locations))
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
        game.update(id=g, name=self.title, generation=1, region="kanto", status="complete", shared_data=SHARED, counterpart=COUNTERPART[g],
                    version_group=VERSION_GROUP[g], starters=list(C.pick(C.STARTERS, g)))
        if g in C.RIVAL_PATHS:
            game["rival_paths"] = C.RIVAL_PATHS[g]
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
                    "trainers": len(self.trainers), "bosses": len(self.bosses), "tutors": 0},
            sources=[
                {"id": self.lock_key, "url": src["url"], "commit": src["commit"], "role": "authoritative for all numeric data, scripts, sprites"},
                {"id": "bulbapedia", "url": "https://bulbapedia.bulbagarden.net/",
                 "role": "human context only: gift/static notes, progression gates (tools/data/tgxdata/gen1_curated.py)"},
            ],
        )
        dump(self.out / "game.json", game)


def store_sprites(B, games):
    """Move each Gen 1 game's sprites into data/shared/gen1/sprites/<kind>/<species>-<sha8>.png (as sprite_store.py does for Gens 2-3)."""
    store = B.OUT / SHARED / "sprites"
    before, written = 0, set()
    for g in games:
        gdir = B.OUT / "games" / g
        sp_path = gdir / "species.json"
        doc = json.loads(sp_path.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
        for s in doc["species"]:
            for kind, rel in list(s["sprites"].items()):
                data = (B.OUT / rel).read_bytes()
                before += 1
                name = f"{s['id']}-{hashlib.sha256(data).hexdigest()[:8]}.png"
                dest = store / kind / name
                if not dest.exists():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(data)
                elif dest.read_bytes() != data:
                    raise SystemExit(f"sprite store collision at {dest}")
                written.add(dest)
                s["sprites"][kind] = f"{SHARED}/sprites/{kind}/{name}"
        B.dump(sp_path, doc)
        gpath = gdir / "game.json"
        game = json.loads(gpath.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
        game["files"]["sprites"] = f"../../{SHARED}/sprites/"
        B.dump(gpath, game)
        shutil.rmtree(gdir / "sprites")
    return before, len(written)


def build_gen1(B, lock):
    """Build shared/gen1 and Red, Blue and Yellow into data/. Returns the builds by game id."""
    roots = {}
    for key in ("pokered", "pokeyellow"):
        root = B.CACHE / "src" / f"{key}-{lock[key]['commit']}"
        if not root.exists():
            raise SystemExit(f"missing {root}; run tools/data/fetch.py first")
        roots[key] = root
    decomps = {g: Gen1Decomp(roots[GAMES[g][0]], g) for g in GAMES}
    shared = Shared(B, decomps)
    shared.build()
    builds = {g: Gen1GameBuild(B, g, decomps[g], shared, lock) for g in GAMES}
    for b in builds.values():
        b.prepare()
        b.build_locations()
        b.build_encounters()
        b.build_special()
    obtain = {g: b.obtainable() for g, b in builds.items()}
    for g, b in builds.items():
        b.build_species(obtain)
        b.build_learnsets()
        b.build_items()
        b.build_trainers()
        b.build_bosses()
        b.build_timeline()
        b.write()
        print(f"{g}: " + ", ".join(f"{k}={v}" for k, v in json.loads((b.out / 'game.json').read_text())["counts"].items()))
        for w in b.warnings:
            print("  warning:", w)
    shared.build_sets(lock, builds["red"].species_list, builds["red"].items)
    before, after = store_sprites(B, list(GAMES))
    print(f"gen1 sprites: {before} files across games -> {after} in {SHARED}/sprites")
    return builds
