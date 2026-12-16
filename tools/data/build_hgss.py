#!/usr/bin/env python3
"""Builds data/games/{heartgold,soulsilver} and data/shared/heartgold_soulsilver from pret/pokeheartgold (pinned).

    python3 -I tools/data/tgxdata/hgss.py    # once: caches the pinned files (resumable)
    python3 -I tools/data/build_hgss.py      # offline from then on

Run after build_platinum.py: Platinum's moves, abilities and species names are reused (the build
checks every move's battle data against HGSS's own waza_tbl.narc) and identical sprites point
into shared/platinum/sprites, so each image ships once. The output is contract v2
(docs/data-schema.md); docs/multi-gen.md lists what is modelled and what is not.
Standard library only.
"""

import csv
import hashlib
import io
import json
import re
import struct
import sys
from collections import OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from tgxdata import gen4_trainers as G4  # noqa: E402
from tgxdata import hgss_curated as C  # noqa: E402
from tgxdata.hgss import Source  # noqa: E402
from tgxdata.remote import PinnedRepo  # noqa: E402
from tgxdata.smogon import build_sets  # noqa: E402
from tgxdata.sprites import read_indexed, write_indexed  # noqa: E402
from tgxdata.typechart import chart  # noqa: E402

REPO = HERE.parent.parent
OUT = REPO / "data"
SHARED = "shared/heartgold_soulsilver"
SCHEMA_VERSION = 2
VERSIONS = {"heartgold": "HEARTGOLD", "soulsilver": "SOULSILVER"}

# Slot rates (src/field/encounter_check.c EncounterSlot_WildMonSlotRoll_*).
LAND_RATES = [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1]
SURF_RATES = [60, 30, 5, 4, 1]
FISH_RATES = [40, 30, 15, 10, 5]  # every rod
ROCK_SMASH_RATES = [80, 20]
HEADBUTT_RATES = [50, 15, 15, 10, 5, 5]
# The radio's Hoenn and Sinnoh Sound replace land slots 2-3 and 4-5 (EncSlotArray_Update_HoennSinnohSounds);
# a land swarm replaces slots 0-1, a surf swarm slot 0, a fishing swarm the rod's slots below
# (EncSlots_Update_*Swarm); at night the Good Rod's slot 3 and the Super Rod's slot 1 become nightFish.
SOUND_SLOTS = ((2, 3), (4, 5))
FISH_SWARM_SLOTS = {"old_rod": (2,), "good_rod": (0, 2, 3), "super_rod": (0, 1, 2, 3, 4)}
NIGHT_FISH_SLOT = {"good_rod": 3, "super_rod": 1}
SWARM_KIND = {0: "land", 1: "surf", 2: "fish"}

TYPE_ORDER = ["normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel", "mystery",
              "fire", "water", "grass", "electric", "psychic", "ice", "dragon", "dark"]
STATS = {"hp": "hp", "atk": "atk", "def": "def", "spatk": "spa", "spdef": "spd", "speed": "spe"}
GROWTH = {"MEDIUM_FAST": "medium_fast", "ERRATIC": "erratic", "FLUCTUATING": "fluctuating", "MEDIUM_SLOW": "medium_slow",
          "FAST": "fast", "SLOW": "slow"}
POCKETS = {"POCKET_ITEMS": "items", "POCKET_BALLS": "poke_balls", "POCKET_TMHMS": "tm_case", "POCKET_BERRIES": "berries",
           "POCKET_KEY_ITEMS": "key_items", "POCKET_MEDICINE": "medicine", "POCKET_MAIL": "mail", "POCKET_BATTLE_ITEMS": "battle_items"}


def dump(path, obj):
    """Same layout as build.py's dump: one record per line inside top-level arrays and maps."""
    import build
    build.dump(path, obj)


def header(kind, game=None):
    h = OrderedDict(schema_version=SCHEMA_VERSION, kind=kind)
    if game:
        h["game"] = game
    return h


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def const_id(const, prefix):
    return const[len(prefix):].lower() if const.startswith(prefix) else const.lower()


def text(s):
    if isinstance(s, list):
        s = "".join(s)
    return re.sub(r"\s+", " ", (s or "").replace("\\n", " ").replace("\\r", " ").replace("\\f", " ")).strip()


def apportion(weights, total):
    """Whole-number shares of ``total`` in proportion to ``weights`` (largest remainder; ties keep order)."""
    s = sum(weights.values())
    exact = OrderedDict((k, w * total / s) for k, w in sorted(weights.items(), key=lambda kv: -kv[1]))
    out = OrderedDict((k, int(v)) for k, v in exact.items())
    left = total - sum(out.values())
    for k in sorted(exact, key=lambda k: -(exact[k] - int(exact[k])))[:left]:
        out[k] += 1
    return out


def defines(src, prefix):
    """#define PREFIX_X n → {PREFIX_X: n} (decimal or hex)."""
    return {k: int(v, 0) for k, v in re.findall(rf"^#define ({prefix}\w+)\s+(0x[0-9A-Fa-f]+|\d+)\b", src, re.M)}


def version_pick(v, version):
    """pokeheartgold's JSON gives version-specific values as {"HEARTGOLD": a, "SOULSILVER": b} (headbutt: gold/silver)."""
    if isinstance(v, dict):
        if version in v:
            return v[version]
        alt = {"HEARTGOLD": "gold", "SOULSILVER": "silver"}[version]
        if alt in v:
            return v[alt]
    return v


def method(key, conditions, requires, rate, slots):
    agg = OrderedDict()
    for s in slots:
        a = agg.setdefault(s["species"], {"species": s["species"], "rate": 0, "min_level": s["min_level"], "max_level": s["max_level"]})
        a["rate"] += s["rate"]
        a["min_level"] = min(a["min_level"], s["min_level"])
        a["max_level"] = max(a["max_level"], s["max_level"])
    rec = OrderedDict(method=key)
    if conditions:
        rec["conditions"] = list(conditions)
    rec.update(requires=list(requires), encounter_rate=rate, species=sorted(agg.values(), key=lambda a: -a["rate"]), slots=slots)
    return rec


class Shared:
    """Everything HeartGold and SoulSilver share: types, moves, machines, abilities, natures, species, learnsets, items."""

    def __init__(self, src: Source):
        self.s = src
        self.warnings = []
        self.lock = json.loads((HERE / "sources.lock.json").read_text())
        self.dir = OUT / "shared" / "heartgold_soulsilver"
        pt = OUT / "shared" / "platinum"
        if not (pt / "moves.json").exists():
            raise SystemExit("build Platinum first (build_platinum.py): HGSS reuses its move and ability text")
        self.pt_moves = {m["id"]: m for m in json.loads((pt / "moves.json").read_text(encoding="utf-8"))["moves"]}
        self.pt_abilities = json.loads((pt / "abilities.json").read_text(encoding="utf-8"))["abilities"]
        self.pt_natures = json.loads((pt / "natures.json").read_text(encoding="utf-8"))["natures"]
        self.pt_species = {x["id"]: x for x in json.loads((OUT / "games" / "platinum" / "species.json").read_text(encoding="utf-8"))["species"]}
        self.pt_items = {i["id"]: i for i in json.loads((OUT / "games" / "platinum" / "items.json").read_text(encoding="utf-8"))["items"]}

    # -- constants ------------------------------------------------------------
    def load_constants(self):
        s = self.s
        self.move_num = defines(s.text("include/constants/moves.h"), "MOVE_")
        self.species_num = defines(s.text("include/constants/species.h"), "SPECIES_")
        self.item_num = defines(s.text("include/constants/items.h"), "ITEM_")
        self.ability_num = defines(s.text("include/constants/abilities.h"), "ABILITY_")
        pt_move_by_norm = {norm(k): k for k in self.pt_moves}
        self.move_by_const = {}
        first = {}
        for c, n in self.move_num.items():  # moves.h also defines MOVE_ATTRIBUTE_* and friends: the first name per number wins
            first.setdefault(n, c)
        for n, c in sorted(first.items()):
            if not 1 <= n <= self.move_num["MOVE_SHADOW_FORCE"]:
                continue
            mid = pt_move_by_norm.get(norm(c[5:]))
            if not mid:
                raise SystemExit(f"move {c} has no Platinum id")
            self.move_by_const[c] = mid
        self.move_by_numid = {self.move_num[c]: mid for c, mid in self.move_by_const.items()}
        self.species_by_const = {}
        pt_sp = {norm(k): k for k in self.pt_species}
        firsts = {}
        for c, n in self.species_num.items():
            firsts.setdefault(n, c)
        for n, c in sorted(firsts.items()):
            if 1 <= n <= 493:
                sid = pt_sp.get(norm(c[8:]))
                if not sid:
                    raise SystemExit(f"species {c} has no Platinum id")
                self.species_by_const[c] = sid
        self.species_by_num = {self.species_num[c]: sid for c, sid in self.species_by_const.items()}
        self.dex = {sid: n for n, sid in self.species_by_num.items()}

    def move(self, const):
        mid = self.move_by_const.get(const)
        if not mid:
            raise SystemExit(f"unknown move {const}")
        return mid

    def species_id(self, const):
        if isinstance(const, int):
            return self.species_by_num[const]
        sid = self.species_by_const.get(const if const.startswith("SPECIES_") else "SPECIES_" + const)
        if not sid:
            raise SystemExit(f"unknown species {const}")
        return sid

    def item(self, const):
        if const in (None, "ITEM_NONE", 0):
            return None
        iid = self.item_by_const.get(const)
        if not iid:
            raise SystemExit(f"unknown item {const}")
        return iid

    # -- moves, types, machines, abilities, natures -----------------------------
    def build_moves(self):
        """Platinum's move records, checked against HGSS's waza_tbl.narc (same battle data in both)."""
        tbl = self.s.narc("files/poketool/waza/waza_tbl.narc")
        moves = []
        for num in sorted(self.move_by_numid):
            mid = self.move_by_numid[num]
            m = dict(self.pt_moves[mid])
            rec = tbl[num]
            power, mtype, acc, pp, chance = rec[3], rec[4], rec[5], rec[6], rec[7]
            cls = ["physical", "special", "status"][rec[2]]
            mine = (TYPE_ORDER[mtype], cls, power, acc, pp)
            theirs = (m["type"], m["category"], m["power"], m["accuracy"], m["pp"])
            if mine != theirs:
                # HGSS keeps Platinum's battle data; any change is taken from HGSS and reported.
                self.warnings.append(f"move {mid}: HGSS {mine} differs from Platinum {theirs}")
                m.update(type=mine[0], category=cls, power=power, accuracy=acc, pp=pp, effect_chance=chance)
            moves.append(OrderedDict(m))
        if len(moves) != 467:
            raise SystemExit(f"expected 467 moves, got {len(moves)}")
        self.moves = moves
        self.move_ids = {m["id"] for m in moves}

        src = self.s.text("src/item.c")
        body = re.search(r"sTMHMMoves\[\] = \{(.*?)\};", src, re.S).group(1)
        consts = re.findall(r"\b(MOVE_\w+)", body)
        if len(consts) != 100:
            raise SystemExit(f"expected 100 TM/HM moves, got {len(consts)}")
        self.machines = []
        for i, c in enumerate(consts):
            kind, n = ("tm", i + 1) if i < 92 else ("hm", i - 91)
            self.machines.append(OrderedDict(item=f"{kind}{n:02d}", kind=kind, number=n, move=self.move(c)))
        self.machine_move = {m["item"]: m["move"] for m in self.machines}
        self.types = json.loads((OUT / "shared" / "platinum" / "types.json").read_text(encoding="utf-8"))["types"]
        self.abilities = self.pt_abilities
        self.ability_by_norm = {norm(a["id"]): a["id"] for a in self.abilities}
        self.natures = self.pt_natures

    def ability(self, const):
        aid = self.ability_by_norm.get(norm(const_id(const, "ABILITY_")))
        if not aid:
            raise SystemExit(f"unknown ability {const}")
        return aid

    # -- items --------------------------------------------------------------------
    def build_items(self):
        """items.h numbers each item; item_data.csv holds price and pocket in the same order; names and
        descriptions are the item text banks. Platinum's ids are reused where the constant matches."""
        names = self.s.msg(C.MSG_ITEM_NAMES)
        descs = self.s.msg(C.MSG_ITEM_DESCRIPTIONS)
        rows = list(csv.DictReader(io.StringIO(self.s.text("files/itemtool/itemdata/item_data.csv"))))
        row_by_const = {r["item"]: r for r in rows}
        pt_by_norm = {norm(k): k for k in self.pt_items}
        self.item_by_const, catalog = {}, []
        last = self.item_num["ITEM_ENIGMA_STONE"]
        for c, n in sorted(self.item_num.items(), key=lambda kv: kv[1]):
            if not (1 <= n <= last) or c.startswith(("ITEM_UNUSED", "ITEM_VAR", "ITEM_MIN", "ITEM_NATURAL")) or c not in row_by_const:
                continue
            iid = pt_by_norm.get(norm(c[5:])) or re.sub(r"_+", "_", c[5:].lower())
            m = re.fullmatch(r"ITEM_(TM|HM)(\d+)", c)
            if m:
                iid = f"{m.group(1).lower()}{int(m.group(2)):02d}"
            self.item_by_const[c] = iid
            r = row_by_const[c]
            name = text(names[n]) if n < len(names) else c
            pocket = r["fieldPocket"]
            rec = OrderedDict(id=iid, num=n, name=name, price=int(r["price"]), pocket=POCKETS.get(pocket, const_id(pocket, "POCKET_")),
                              key_item=pocket == "POCKET_KEY_ITEMS", description=text(descs[n]) if n < len(descs) else "")
            if iid in self.machine_move:
                rec["machine"] = {"kind": iid[:2], "number": int(iid[2:]), "move": self.machine_move[iid]}
            if iid in C.KEY_ITEMS:
                rec["unlocks"] = C.KEY_ITEMS[iid]
            catalog.append(rec)
        ids = [i["id"] for i in catalog]
        if len(ids) != len(set(ids)):
            raise SystemExit("duplicate item ids")
        missing = set(C.KEY_ITEMS) - set(ids)
        if missing:
            raise SystemExit(f"KEY_ITEMS names unknown items: {sorted(missing)}")
        self.items = catalog
        self.item_ids = set(ids)
        self.item_by_name = {norm(i["name"]): i["id"] for i in catalog}

    # -- species and learnsets ------------------------------------------------------
    def build_species(self):
        raw = self.s.json("files/poketool/personal/personal.json")["baseStats"]
        evo = {e["baseSpecies"]: e["evos"] for e in self.s.json("files/poketool/personal/evo.json")["evoTable"]}
        out = []
        for num in range(1, 494):
            d = raw[num]
            sid = self.species_by_num[num]
            if "SPECIES_" + d["species"] not in self.species_by_const or self.species_by_const["SPECIES_" + d["species"]] != sid:
                raise SystemExit(f"personal.json row {num} is {d['species']}")
            pt = self.pt_species[sid]
            ratio = d["genderRatio"]
            female, byte = {2.0: (None, 255), 0.0: (0.0, 0), 1.0: (100.0, 254), 0.125: (12.5, 31), 0.25: (25.0, 63),
                            0.5: (50.0, 127), 0.75: (75.0, 191)}[ratio]
            abil = [self.ability(a) for a in OrderedDict.fromkeys(d["abilities"]) if a != "ABILITY_NONE"]
            held = OrderedDict()
            for k, v in zip(("common", "rare"), d["items"]):
                if v != "ITEM_NONE":
                    held[k] = self.item(v)
            rec = OrderedDict(id=sid, dex=num, name=pt["name"], types=list(OrderedDict.fromkeys(const_id(t, "TYPE_") for t in d["types"])),
                              base_stats=OrderedDict((STATS[k], d[k]) for k in ("hp", "atk", "def", "spatk", "spdef", "speed")),
                              abilities=abil, growth_rate=GROWTH[d["growthRate"]], catch_rate=d["catchRate"], base_exp=d["expYield"],
                              ev_yield={STATS[k]: d[f"{k}_yield"] for k in ("hp", "atk", "def", "spatk", "spdef", "speed") if d[f"{k}_yield"]},
                              female_percent=female, gender_ratio_byte=byte,
                              egg_groups=list(OrderedDict.fromkeys("undiscovered" if g in ("EGG_GROUP_NONE", "EGG_GROUP_UNDISCOVERED")
                                                                   else const_id(g, "EGG_GROUP_") for g in d["eggGroups"])),
                              egg_cycles=d["eggCycles"], base_friendship=d["friendship"], safari_flee_rate=0, held_items=held,
                              evolutions=[self.evolution(e) for e in evo.get("SPECIES_" + d["species"], []) if e["method"] != "EVO_NONE"])
            rec["_tms"] = [f"tm{t:02d}" for t in d["tms"]] + [f"hm{h:02d}" for h in d["hms"]]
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

    EVO_COND = {"EVO_LEVEL_FEMALE": "female", "EVO_LEVEL_MALE": "male", "EVO_LEVEL_SHEDINJA": "shedinja_spare_slot_and_ball",
                "EVO_LEVEL_ATK_LT_DEF": "atk_lt_def", "EVO_LEVEL_ATK_GT_DEF": "atk_gt_def", "EVO_LEVEL_ATK_EQ_DEF": "atk_eq_def",
                "EVO_LEVEL_PID_LO": "personality_silcoon", "EVO_LEVEL_PID_HI": "personality_cascoon",
                "EVO_LEVEL_PID_LOW": "personality_silcoon", "EVO_LEVEL_PID_HIGH": "personality_cascoon",
                "EVO_FRIENDSHIP_DAY": "day", "EVO_FRIENDSHIP_NIGHT": "night", "EVO_HAPPINESS_DAY": "day", "EVO_HAPPINESS_NIGHT": "night",
                "EVO_ITEM_MALE": "male", "EVO_ITEM_FEMALE": "female", "EVO_STONE_MALE": "male", "EVO_STONE_FEMALE": "female",
                "EVO_CORONET": "magnetic_field", "EVO_ETERNA": "moss_rock", "EVO_ROUTE217": "ice_rock",
                "EVO_ITEM_DAY": "day", "EVO_ITEM_NIGHT": "night"}

    def evolution(self, e):
        kind, p, to = e["method"], e.get("param"), self.species_id(e["target"])
        rec = OrderedDict(to=to)
        if kind in ("EVO_LEVEL", "EVO_LEVEL_FEMALE", "EVO_LEVEL_MALE", "EVO_LEVEL_NINJASK", "EVO_LEVEL_SHEDINJA", "EVO_LEVEL_ATK_LT_DEF",
                    "EVO_LEVEL_ATK_GT_DEF", "EVO_LEVEL_ATK_EQ_DEF", "EVO_LEVEL_PID_LO", "EVO_LEVEL_PID_HI", "EVO_LEVEL_PID_LOW",
                    "EVO_LEVEL_PID_HIGH"):
            rec.update(method="level", level=p)
        elif kind.startswith(("EVO_FRIENDSHIP", "EVO_HAPPINESS")):  # EVO_FRIENDSHIP_DAY/NIGHT carry a condition
            rec["method"] = "friendship"
        elif kind == "EVO_TRADE":
            rec["method"] = "trade"
        elif kind in ("EVO_TRADE_ITEM", "EVO_TRADE_WITH_HELD_ITEM"):
            rec.update(method="trade_item", item=self.item(p))
        elif kind in ("EVO_STONE", "EVO_ITEM", "EVO_STONE_MALE", "EVO_STONE_FEMALE", "EVO_ITEM_MALE", "EVO_ITEM_FEMALE",
                      "EVO_USE_ITEM", "EVO_USE_ITEM_MALE", "EVO_USE_ITEM_FEMALE"):
            rec.update(method="item", item=self.item(p))
        elif kind in ("EVO_ITEM_DAY", "EVO_ITEM_NIGHT"):
            rec.update(method="level", item=self.item(p))
        elif kind in ("EVO_HAS_MOVE", "EVO_LEVEL_KNOW_MOVE"):
            rec.update(method="level", condition="knows_" + self.move(p))
        elif kind in ("EVO_OTHER_PARTY_MON", "EVO_LEVEL_SPECIES_IN_PARTY"):
            rec.update(method="level", condition="party_" + self.species_id(p))
        elif kind == "EVO_BEAUTY":
            rec.update(method="beauty", beauty=p)
        elif kind in ("EVO_CORONET", "EVO_ETERNA", "EVO_ROUTE217"):
            rec["method"] = "level"
        else:
            raise SystemExit(f"unmapped evolution {kind}")
        if kind in self.EVO_COND:
            rec["condition"] = self.EVO_COND[kind]
        return rec

    def build_learnsets(self):
        """Level-up moves (wotbl.narc: u16 move | level << 9, 0xFFFF ends) and egg moves (kowaza.narc:
        20000 + species, then its moves); TM/HM compatibility from personal.json; tutors from waza_oshie.json."""
        wot = self.s.narc("files/poketool/personal/wotbl.narc")
        egg_raw = self.s.narc("files/data/kowaza.narc")[0]
        eggs, cur = defaultdict(list), None
        for (v,) in struct.iter_unpack("<H", egg_raw[:len(egg_raw) // 2 * 2]):
            if v == 0xFFFF:
                break
            if v > 20000:
                cur = self.species_by_num.get(v - 20000)
            elif cur:
                eggs[cur].append(self.move_by_numid[v])
        tutor_names = {}
        tutors = defaultdict(list)
        for t in self.s.json("files/fielddata/wazaoshie/waza_oshie.json")["tutor"]:
            sid = self.species_id(t["mon"]) if t["mon"] in self.species_by_const else None
            if sid:
                tutors[sid] = [self.move("MOVE_" + m[len("TUTOR_"):]) for m in t["moves"]]
        out = OrderedDict()
        for x in self.species:
            sid = x["id"]
            lu = []
            for (v,) in struct.iter_unpack("<H", wot[x["dex"]][:len(wot[x["dex"]]) // 2 * 2]):
                if v == 0xFFFF:
                    break
                lu.append([v >> 9, self.move_by_numid[v & 0x1FF]])
            chain, s_ = [sid], sid
            while self.species_by_id[s_]["evolves_from"]:
                s_ = self.species_by_id[s_]["evolves_from"]
                chain.append(s_)
            egg_src = next((c for c in reversed(chain) if eggs.get(c)), None)
            rec = OrderedDict(level_up=lu, machines=x.pop("_tms"), tutor=tutors.get(sid, []), egg=list(eggs.get(egg_src, [])))
            if egg_src and egg_src != sid:
                rec["egg_moves_from"] = egg_src
            out[sid] = rec
        self.learnsets = out

    def write(self):
        d = self.dir
        dump(d / "types.json", OrderedDict(**header("types"), era="gen2_5", types=self.types, chart=chart("gen2_5")))
        dump(d / "moves.json", OrderedDict(**header("moves"), moves=self.moves))
        dump(d / "machines.json", OrderedDict(**header("machines"), machines=self.machines))
        dump(d / "abilities.json", OrderedDict(**header("abilities"), abilities=self.abilities))
        dump(d / "natures.json", OrderedDict(**header("natures"), natures=self.natures,
                                             notes="Same 25 natures as Gen 3 and Platinum."))

    def write_sets(self, items):
        """Smogon DPP sets (pkmn/smogon data/sets/gen4.json), checked against HGSS's own moves and items."""
        src = self.lock["smogon_sets"]
        raw = PinnedRepo("pkmn/smogon", src["commit"]).json("data/sets/gen4.json")
        known = {norm(i["name"]) for i in items}
        for name, formats in raw.items():
            for fmt in formats.values():
                for set_name, st in fmt.items():
                    if "item" in st:
                        its = st["item"] if isinstance(st["item"], list) else [st["item"]]
                        keep = [i for i in its if norm(i) in known or i == "No Item"]
                        if keep:
                            st["item"] = keep
                        else:
                            del st["item"]
        sets, warnings = build_sets(raw, self.species, self.moves, self.abilities, items, self.natures)
        dump(self.dir / "sets.json", OrderedDict(
            **header("sets"),
            source={"name": "Smogon DPP sets via pkmn/smogon", "url": src["url"], "commit": src["commit"], "path": "data/sets/gen4.json",
                    "license": src["license"]},
            notes="Competitive sets, not in-game advice: treat them as a strong signal. moves[] is one list per slot; "
                  "more than one id is a choice. hidden_power_<type> is Hidden Power of that type.",
            species=sets))
        self.n_sets = len(sets)
        self.warnings += [f"sets: {w}" for w in warnings]


# =====================================================================================================
# One game
# =====================================================================================================

def words(map_const):
    """MAP_UNION_CAVE_B2F -> 'Union Cave B2F'."""
    out = []
    for w in map_const[4:].split("_"):
        if re.fullmatch(r"[BF]?\d+[FR]?|B\d+F|\d+F|[A-Z]\d*", w) and not w.isalpha() or w in ("HQ", "SS", "TM", "B1F", "B2F", "B3F", "B4F", "B5F"):
            out.append(w)
        elif w == "POKECENTER":
            out.append("Pokémon Center")
        elif w == "POKEMART":
            out.append("Poké Mart")
        else:
            out.append(w.capitalize())
    s = " ".join(out)
    return s.replace("Mount ", "Mt. ").replace(" S ", "'s ").replace("Pokemon", "Pokémon")


class Game:
    def __init__(self, S: Shared, game):
        self.S, self.s, self.game = S, S.s, game
        self.version = VERSIONS[game]
        self.out = OUT / "games" / game
        self.warnings = []
        self.lock = S.lock

    # -- maps -------------------------------------------------------------------
    def load_maps(self):
        s = self.s
        h = s.text("src/data/map_headers.h")
        self.headers = OrderedDict()
        for name, body in re.findall(r"\[(MAP_\w+)\] = \{(.*?)\n\s*\},", h, re.S):
            self.headers[name] = dict(re.findall(r"\.(\w+) = ([^,]+),", body))
        self.map_num = defines(s.text("include/constants/maps.h"), "MAP_")
        enc_idx = {k: int(v, 10) for k, v in re.findall(r"#define (ENCDATA_\w+)\s+ENCDATA\(_(\d+)\)", s.text("include/encounter_tables_narc.h"))}
        self.enc_data = s.json("files/fielddata/encountdata/gs_enc_data.json")["encounters"]
        self.map_enc, self.map_script, self.map_events = {}, {}, {}
        for m, f in self.headers.items():
            bank = f.get("wildEncounterBank", "").strip()
            if bank in enc_idx:
                self.map_enc[m] = self.enc_data[enc_idx[bank]]
            sc = re.match(r"scr_seq_(\d+_\w+)_bin", f.get("scriptsBank", "").strip())
            if sc:
                self.map_script[m] = f"files/fielddata/script/scr_seq/scr_seq_{sc.group(1)}.s"
            ev = re.match(r"NARC_zone_event_(\d+_\w+)_bin", f.get("eventsBank", "").strip())
            if ev:
                self.map_events[m] = f"files/fielddata/eventdata/zone_event/{ev.group(1)}.json"

    def script(self, m):
        p = self.map_script.get(m)
        return self.s.text(p) if p and self.s.has(p) else ""

    def events(self, m):
        p = self.map_events.get(m)
        return self.s.json(p) if p and self.s.has(p) else {}

    # -- locations --------------------------------------------------------------
    def build_locations(self):
        g = self.game
        secs = defaultdict(list)
        for m, f in self.headers.items():
            secs[f.get("mapsec", "").strip().replace("MAPSEC_", "")].append(m)
        claimed_maps = {e for _, _, es, *_ in C.LOCATIONS for e in es if e.startswith("MAP_")}
        placed_secs = {e for _, _, es, *_ in C.LOCATIONS for e in es if not e.startswith("MAP_")}
        missing = set(secs) - placed_secs - C.EXCLUDED_MAPSECS - {""}
        missing = {x for x in missing if set(secs[x]) - claimed_maps}
        if missing:
            raise SystemExit(f"map sections neither placed nor excluded: {sorted(missing)}")
        self.map_to_loc, locs = {}, []
        for lid, name, entries, region, req, kind, extra in C.LOCATIONS:
            maps = []
            for e in entries:
                if e.startswith("MAP_"):
                    if e not in self.headers:
                        raise SystemExit(f"{lid}: unknown map {e}")
                    maps.append(e)
                else:
                    if e not in secs:
                        raise SystemExit(f"{lid}: no maps in MAPSEC_{e}")
                    maps += [m for m in secs[e] if m not in claimed_maps]
            area_req = {k: C.pick(v, g) for k, v in extra.get("area_requires", {}).items()}
            for k in area_req:
                if k not in maps:
                    raise SystemExit(f"{lid}: area_requires names {k}, not one of its maps")
            areas = []
            for m in maps:
                self.map_to_loc[m] = lid
                a = OrderedDict(id=self.area_id(m), name=words(m), map=m, has_wild_encounters=False)
                if area_req.get(m):
                    a["requires"] = list(area_req[m])
                areas.append(a)
            own = self.area_id(maps[0]) if maps else lid
            areas.sort(key=lambda a: (a["id"] != lid and a["id"] != own, a["id"]))
            locs.append(OrderedDict(id=lid, name=name, region=region, kind=kind, requires=list(C.pick(req, g)), postgame=bool(extra.get("postgame")),
                                    encounter_areas=[], areas=areas))
        self.locations = locs
        self.loc_by_id = {l["id"]: l for l in locs}
        self.loc_order = {l["id"]: i for i, l in enumerate(locs)}
        self.area_by_map = {a["map"]: a for l in locs for a in l["areas"]}

    @staticmethod
    def area_id(m):
        return m[4:].lower()

    def requires_for(self, m, extra=()):
        loc = self.loc_by_id[self.map_to_loc[m]]
        out = list(loc["requires"])
        for r in self.area_by_map[m].get("requires", []) + list(extra):
            if r not in out:
                out.append(r)
        return out

    # -- encounters -------------------------------------------------------------
    def sp(self, v):
        v = version_pick(v, self.version)
        return None if v in (None, "SPECIES_NONE") else self.S.species_id(v)

    def lv(self, v):
        v = version_pick(v, self.version)
        if isinstance(v, dict):
            return version_pick(v["min"], self.version), version_pick(v["max"], self.version)
        return v, v

    def build_encounters(self):
        src = self.s.text("src/unk_02097F6C.c")
        body = re.search(r"sSwarmMapLUT\[SWARM_MAP_COUNT\]\[2\] = \{(.*?)\};", src, re.S).group(1)
        self.swarm_maps = {m: SWARM_KIND[int(k)] for m, k in re.findall(r"\{\s*(MAP_\w+),\s*(\d+)\s*\}", body)}
        for m in self.swarm_maps:
            if m not in self.map_to_loc:
                raise SystemExit(f"swarm map {m} is not placed")
        out = []
        for m in self.map_to_loc:
            methods = []
            if m in self.map_enc and m not in C.PLACEHOLDER_WILD_MAPS:
                methods += self.wild_tables(m, self.map_enc[m])
            methods += self.headbutt_tables(m)
            if methods:
                out.append(OrderedDict(area=self.area_id(m), location=self.map_to_loc[m], variant="default", requires=[], methods=methods))
        out += self.safari_tables()
        out.sort(key=lambda e: (self.loc_order[e["location"]], e["area"]))
        for e in out:
            loc = self.loc_by_id[e["location"]]
            next(a for a in loc["areas"] if a["id"] == e["area"])["has_wild_encounters"] = True
        for l in self.locations:
            l["encounter_areas"] = [a["id"] for a in l["areas"] if a["has_wild_encounters"]]
        self.encounters = out

    def wild_tables(self, m, e):
        out = []
        land = e["land"]
        natdex = ["flag:national_dex"]
        if land["rate"] and any(self.sp(x["species"]["day"]) for x in land["mons"]):
            lvls = [self.lv(x["level"])[0] for x in land["mons"]]
            by_time = {t: [self.sp(x["species"][t]) for x in land["mons"]] for t in ("morn", "day", "nite")}

            def slots(spp):
                return [OrderedDict(slot=i, species=x, min_level=lvls[i], max_level=lvls[i], rate=LAND_RATES[i]) for i, x in enumerate(spp) if x]

            req = self.requires_for(m, C.METHOD_REQUIRES["land"])
            if by_time["morn"] == by_time["day"] == by_time["nite"]:
                out.append(method("land", [], req, land["rate"], slots(by_time["day"])))
            else:
                for cond, t in (("time:morning", "morn"), ("time:day", "day"), ("time:night", "nite")):
                    out.append(method("land", [cond], req, land["rate"], slots(by_time[t])))
            base = by_time["day"]
            for key, cond in (("hoenn", "radio:hoenn_sound"), ("sinnoh", "radio:sinnoh_sound")):
                t = list(base)
                for pair, sp_ in zip(SOUND_SLOTS, e[key]):
                    for i in pair:
                        if self.sp(sp_):
                            t[i] = self.sp(sp_)
                if t != base:
                    out.append(method("land", [cond], self.requires_for(m, natdex), land["rate"], slots(t)))
            if self.swarm_maps.get(m) == "land" and self.sp(e.get("landSwarm")):
                t = list(base)
                t[0] = t[1] = self.sp(e["landSwarm"])
                out.append(method("land", ["swarm"], self.requires_for(m, natdex), land["rate"], slots(t)))
        surf = e["surf"]
        if surf["rate"] and any(self.sp(x["species"]) for x in surf["mons"]):
            rows = [(self.sp(x["species"]), *self.lv(x["level"])) for x in surf["mons"]]

            def sslots(rows):
                return [OrderedDict(slot=i, species=x, min_level=lo, max_level=hi, rate=SURF_RATES[i]) for i, (x, lo, hi) in enumerate(rows) if x]

            req = self.requires_for(m, C.METHOD_REQUIRES["surf"])
            out.append(method("surf", [], req, surf["rate"], sslots(rows)))
            if self.swarm_maps.get(m) == "surf" and self.sp(e.get("surfSwarm")):
                r2 = list(rows)
                r2[0] = (self.sp(e["surfSwarm"]), *rows[0][1:])
                out.append(method("surf", ["swarm"], req + natdex, surf["rate"], sslots(r2)))
        rs = e["rock_smash"]
        if rs["rate"] and any(self.sp(x["species"]) for x in rs["mons"]):
            sl = [OrderedDict(slot=i, species=self.sp(x["species"]), min_level=self.lv(x["level"])[0], max_level=self.lv(x["level"])[1],
                              rate=ROCK_SMASH_RATES[i]) for i, x in enumerate(rs["mons"]) if self.sp(x["species"])]
            out.append(method("rock_smash", [], self.requires_for(m, C.METHOD_REQUIRES["rock_smash"]), rs["rate"], sl))
        for rod in ("old_rod", "good_rod", "super_rod"):
            f = e["fishing"][rod]
            if not f["rate"] or not any(self.sp(x["species"]) for x in f["mons"]):
                continue
            rows = [(self.sp(x["species"]), *self.lv(x["level"])) for x in f["mons"]]

            def fslots(rows):
                return [OrderedDict(slot=i, species=x, min_level=lo, max_level=hi, rate=FISH_RATES[i]) for i, (x, lo, hi) in enumerate(rows) if x]

            req = self.requires_for(m, C.METHOD_REQUIRES[rod])
            out.append(method(rod, [], req, f["rate"], fslots(rows)))
            night = self.sp(e.get("nightFish"))
            if rod in NIGHT_FISH_SLOT and night and rows[NIGHT_FISH_SLOT[rod]][0] != night:
                r2 = list(rows)
                i = NIGHT_FISH_SLOT[rod]
                r2[i] = (night, *rows[i][1:])
                out.append(method(rod, ["time:night"], req, f["rate"], fslots(r2)))
            if self.swarm_maps.get(m) == "fish" and self.sp(e.get("fishSwarm")):
                r2 = list(rows)
                for i in FISH_SWARM_SLOTS[rod]:
                    r2[i] = (self.sp(e["fishSwarm"]), *rows[i][1:])
                out.append(method(rod, ["swarm"], req + natdex, f["rate"], fslots(r2)))
        return out

    def headbutt_tables(self, m):
        tables = self.s.json("files/arc/headbutt.json")["tables"]
        num = self.map_num.get(m)
        if num is None or num >= len(tables):
            return []
        t = tables[num]
        out = []
        req = self.requires_for(m, ["field_move:headbutt"])
        for key, cond in (("CommonMons", []), ("RareMons", ["tree:rare"]), ("SecretMons", ["tree:secret"])):
            rows = t.get(key) or []
            sl = [OrderedDict(slot=i, species=self.sp(x["species"]), min_level=x["minLevel"], max_level=x["maxLevel"], rate=HEADBUTT_RATES[i])
                  for i, x in enumerate(rows) if self.sp(x["species"])]
            if sl and sum(x["rate"] for x in sl) == 100:
                out.append(method("headbutt", cond, req, None, sl))
            elif sl:
                self.warnings.append(f"headbutt {m} {key}: slots sum to {sum(x['rate'] for x in sl)}")
        return out

    SAFARI_AREAS = ["plains", "meadow", "savannah", "peak", "rocky_beach", "wetland", "forest", "swamp", "marshland", "wasteland", "mountain", "desert"]

    def safari_tables(self):
        """The Safari Zone's base tables, one area per area type (files/arc/safari_enc.json; LCRandom() % 10, so every slot is 10%)."""
        loc = self.loc_by_id["safari_zone"]
        out = []
        for e in self.s.json("files/arc/safari_enc.json")["encounters"]:
            kind = e["area"].replace("SAFARI_ZONE_AREA_", "").lower()
            aid = f"safari_zone_{kind}"
            loc["areas"].append(OrderedDict(id=aid, name=f"Safari Zone ({kind.replace('_', ' ').capitalize()})", map=None,
                                            has_wild_encounters=True))
            methods = []
            for key, meth in (("land", "land"), ("surf", "surf"), ("oldrod", "old_rod"), ("goodrod", "good_rod"), ("superrod", "super_rod")):
                d = e.get(key)
                if not d or not d.get("mons"):
                    continue
                mons = d["mons"]
                tables = {t: [(self.sp(x["species"]), x["level"]) for x in mons[t]] for t in ("morn", "day", "nite")}
                req = list(OrderedDict.fromkeys(list(loc["requires"]) + list(C.METHOD_REQUIRES[meth])))

                def sl(rows):
                    return [OrderedDict(slot=i, species=x, min_level=lv, max_level=lv, rate=10) for i, (x, lv) in enumerate(rows) if x]

                if tables["morn"] == tables["day"] == tables["nite"]:
                    methods.append(method(meth, [], req, None, sl(tables["day"])))
                else:
                    for cond, t in (("time:morning", "morn"), ("time:day", "day"), ("time:night", "nite")):
                        methods.append(method(meth, [cond], req, None, sl(tables[t])))
            out.append(OrderedDict(area=aid, location="safari_zone", variant="default", requires=[], methods=methods, notes=C.SAFARI_NOTE))
        return out

    # -- special encounters ---------------------------------------------------------------
    MON_CMD = re.compile(r"^\s*(GiveMon|GiveEgg|WildBattle)\s+(SPECIES_\w+),\s*(\d+|MAPLOC)", re.M)

    def build_special(self):
        g = self.game
        out = []
        st = C.STARTER
        if C.STARTER["check"] not in self.script(st["map"]):
            raise SystemExit("starter: ChooseStarter not in Elm's lab script")
        out.append(OrderedDict(id="starter", type="starter", name="Starter", location=self.map_to_loc[st["map"]], area=self.area_id(st["map"]),
                               species_options=list(C.STARTERS), level=st["level"], choice_group="starter", requires=[], notes=st["notes"],
                               source={"decomp": f"{self.map_script[st['map']]} (ChooseStarter); src/scrcmd.c starter level"}))
        curated = set()
        for c in C.SPECIALS:
            if g not in c.get("games", C.GAMES):
                continue
            m = c["map"]
            body = self.script(m)
            if c["check"] not in body:
                raise SystemExit(f"special {c['id']}: {c['check']!r} not in {self.map_script.get(m)}")
            level = C.pick(c.get("level"), g)
            if level is None:
                hit = re.search(r",\s*(\d+)", c["check"])
                level = int(hit.group(1))
            rec = OrderedDict(id=c["id"], type=c["type"], name=C.pick(c["name"], g), location=self.map_to_loc[m], area=self.area_id(m))
            if c.get("species_options"):
                rec["species_options"] = list(c["species_options"])
                for x in c["species_options"]:
                    curated.add((m, x))
            else:
                rec["species"] = C.pick(c["species"], g)
                curated.add((m, rec["species"]))
            rec["level"] = level
            if c.get("choice_group"):
                rec["choice_group"] = c["choice_group"]
            for k in ("legendary", "event_only"):
                if c.get(k):
                    rec[k] = True
            rec["requires"] = self.requires_for(m, C.pick(c.get("requires", []), g))
            rec["notes"] = C.pick(c["notes"], g)
            rec["source"] = {"decomp": f"{self.map_script[m]} ({c['check']})"}
            out.append(rec)
        ignored = {(m, x) for m, x, _ in C.IGNORED_SCRIPT_MONS}
        for c in C.SPECIALS:  # the other version's record covers a shared script (the Embedded Tower's rooms)
            for gg in C.GAMES:
                for x in c.get("species_options") or [C.pick(c["species"], gg)]:
                    ignored.add((c["map"], x))
        uncurated = []
        for m in self.map_to_loc:
            for cmd, const, _ in self.MON_CMD.findall(self.script(m)):
                if const == "SPECIES_NONE":
                    continue
                sid = self.S.species_id(const)
                if (m, sid) not in curated and (m, sid) not in ignored:
                    uncurated.append(f"{cmd} {sid} on {m}")
        if uncurated:
            raise SystemExit("uncurated gifts or statics: " + "; ".join(sorted(set(uncurated))))
        out += self.roamers() + self.trades() + self.fossils() + self.prizes() + self.bug_contest()
        out.sort(key=lambda r: self.loc_order[r["location"] or r["roam_locations"][0]])
        ids = [r["id"] for r in out]
        if len(ids) != len(set(ids)):
            raise SystemExit(f"duplicate special ids: {sorted(i for i in ids if ids.count(i) > 1)}")
        self.special = out

    def roamers(self):
        src = self.s.text("src/field_roamer.c")
        body = re.search(r"sRoamerLocations\[ROAMER_LOC_COUNT\] = \{(.*?)\};", src, re.S).group(1)
        maps = re.findall(r"\b(MAP_\w+)", body)
        johto, kanto = maps[:16], maps[16:]
        if len(johto) != 16 or len(kanto) != 25:
            raise SystemExit(f"roamer routes: {len(johto)} Johto, {len(kanto)} Kanto")
        out = []
        for r in C.ROAMERS:
            if self.game not in r.get("games", C.GAMES):
                continue
            const = "SPECIES_" + r["species"].upper()
            hit = re.search(rf"species = {const};\s*level = (\d+);", src)
            if not hit:
                raise SystemExit(f"roamer {const} not in field_roamer.c")
            ms = johto if r["region"] == "johto" else kanto
            for m in ms:
                if m not in self.map_to_loc:
                    raise SystemExit(f"roamer route {m} is not placed")
            out.append(OrderedDict(id=r["id"], type="roamer", name=r["name"], location=None,
                                   roam_locations=list(OrderedDict.fromkeys(self.map_to_loc[m] for m in ms)), roam_areas=[self.area_id(m) for m in ms],
                                   species=r["species"], level=int(hit.group(1)), requires=list(r["requires"]), legendary=True, notes=r["notes"],
                                   source={"decomp": "src/field_roamer.c Save_CreateRoamerByID, sRoamerLocations"}))
        return out

    def trades(self):
        files = self.s.narc("files/a/1/1/2")
        names = self.s.msg(C.MSG_TRADE_NAMES)
        abil_by_num = {n: c for c, n in self.S.ability_num.items()}
        natures = [n["id"] for n in self.S.natures]
        out = []
        for m in self.map_to_loc:
            body = self.script(m)
            for n in sorted({int(x) for x in re.findall(r"LoadNPCTrade (\d+)", body)}):
                if "NPCTradeGetReqSpecies" not in body:
                    continue  # Olivine Gym's Steelix swap is not a trade the player starts
                if any(r["id"].endswith(f"#{n}") for r in out) or n in {r.get("_n") for r in out}:
                    continue  # the Power Plant's trade is scripted on both its broken and repaired maps
                v = struct.unpack("<21i", files[n][:84])
                sid, ask = self.S.species_by_num[v[0]], self.S.species_by_num[v[19]]
                sp = self.S.species_by_id[sid]
                pid = v[14] & 0xFFFFFFFF
                item_const = next((c for c, k in self.S.item_num.items() if k == v[15]), None)
                rec = OrderedDict(id=f"trade_{sid}", type="trade", name=f"Trade: {names[n]} ({sp['name']})", location=self.map_to_loc[m],
                                  area=self.area_id(m), species=sid, level=None, requested_species=ask, nickname=names[n],
                                  ot_name=names[n + 13], ot_id=v[8], held_item=self.S.item(item_const) if v[15] else None,
                                  ivs=OrderedDict(hp=v[1], atk=v[2], **{"def": v[3]}, spe=v[4], spa=v[5], spd=v[6]),
                                  ability=self.S.ability(abil_by_num[v[7]]), nature=G4.nature(pid, natures),
                                  gender=G4.gender(pid, sp["gender_ratio_byte"]), requires=self.requires_for(m),
                                  notes=f"{names[n + 13]} trades {names[n]} for your {self.S.species_by_id[ask]['name']}. {C.TRADE_NOTES}",
                                  source={"decomp": f"files/a/1/1/2 member {n}; {self.map_script[m]} (LoadNPCTrade {n})"})
                rec["_n"] = n
                out.append(rec)
        for r in out:
            del r["_n"]
        return out

    def fossils(self):
        out = []
        museum = "MAP_PEWTER_MUSEUM_OF_SCIENCE"
        if "GiveMon VAR_UNK_407F, 20" not in self.script(museum):
            raise SystemExit("fossil revival not in the Pewter museum script")
        src = self.s.text("src/field/rock_smash_item.c")
        for item, sid, where, games in C.FOSSILS:
            if self.game not in games:
                continue
            if "ITEM_" + item.upper() not in src:
                raise SystemExit(f"fossil {item} not in rock_smash_item.c")
            name = next(i["name"] for i in self.S.items if i["id"] == item)
            out.append(OrderedDict(id=f"fossil_{item}", type="fossil", name=f"{self.S.species_by_id[sid]['name']} ({name})",
                                   location=self.map_to_loc[museum], area=self.area_id(museum), species=sid, level=20, obtained_at=where,
                                   requires=self.requires_for(museum, ["field_move:rock_smash"]),
                                   notes=f"Found by smashing rocks in {self.loc_by_id[where]['name']} (rarely); revived at the Pewter Museum of Science at Lv20.",
                                   source={"decomp": "src/field/rock_smash_item.c; " + self.map_script[museum]}))
        return out

    def prizes(self):
        out = []
        for m, species, coins in C.GAME_CORNER:
            sid = C.pick(species, self.game)
            body = self.script(m)
            if f"TakeCoins {coins}" not in body or "GiveMon VAR_TEMP_x4002, 15" not in body:
                raise SystemExit(f"Game Corner prize {sid} ({coins}) not in {self.map_script[m]}")
            out.append(OrderedDict(id=f"prize_{sid}", type="game_corner", name=f"{self.S.species_by_id[sid]['name']} (Game Corner)",
                                   location=self.map_to_loc[m], area=self.area_id(m), species=sid, level=15, cost={"coins": coins},
                                   requires=self.requires_for(m, ["item:coin_case"]), notes=f"{coins} coins at the prize counter.",
                                   source={"decomp": f"{self.map_script[m]} (GiveMon VAR_TEMP_x4002, 15; TakeCoins {coins})"}))
        return out

    def bug_contest(self):
        rows = list(csv.DictReader(io.StringIO(self.s.text("files/data/mushi/mushi_encount.csv"))))
        if len(rows) != 40:
            raise SystemExit(f"expected 4 x 10 Bug-Catching Contest rows, got {len(rows)}")
        m = "MAP_NATIONAL_PARK"
        out = []
        for set_no, name, need in C.BUG_CONTEST_SETS:
            block = rows[set_no * 10:(set_no + 1) * 10]
            pool, prev = OrderedDict(), 100
            for r in block:  # a slot is taken when the roll (0-99) is at least its threshold, in order
                sid = self.S.species_id(r["species"])
                share = prev - int(r["rate"])
                prev = int(r["rate"])
                p = pool.setdefault(sid, {"species": sid, "rate": 0, "min_level": int(r["lvlmin"]), "max_level": int(r["lvlmax"])})
                p["rate"] += share
                p["min_level"] = min(p["min_level"], int(r["lvlmin"]))
                p["max_level"] = max(p["max_level"], int(r["lvlmax"]))
            if prev != 0 or sum(p["rate"] for p in pool.values()) != 100:
                raise SystemExit(f"bug contest set {set_no}: rates do not reach 100")
            out.append(OrderedDict(id=f"bug_contest_{set_no}" if set_no else "bug_contest", type="bug_contest", name=name,
                                   location=self.map_to_loc[m], area=self.area_id(m), species_options=list(pool), level=None,
                                   pool=[OrderedDict(p) for p in pool.values()], choice_group="bug_contest",
                                   requires=self.requires_for(m, need), notes=C.BUG_CONTEST_NOTES,
                                   source={"decomp": "files/data/mushi/mushi_encount.csv; src/overlay_bug_contest.c"}))
        return out

    # -- items ----------------------------------------------------------------------
    def build_items(self):
        S = self.S
        by_num = {i["num"]: i["id"] for i in S.items}
        ball = self.s.text("files/fielddata/script/scr_seq/scr_seq_0141.s")
        ball_items = {}
        for n, item, qty in re.findall(r"scr_seq_0141_(\d+):\s*SetVar VAR_SPECIAL_x8008, (\d+)\s*SetVar VAR_SPECIAL_x8009, (\d+)", ball):
            ball_items[int(n)] = (by_num[int(item)], int(qty))
        std = defines(self.s.text("include/constants/std_script.h"), "std_itemball_")
        hid_const = defines(self.s.text("include/constants/hidden_items.h"), "HIDDENITEM_")
        hid_table = {int(idx): (item, int(q)) for item, q, idx in
                     re.findall(r"\{\s*(ITEM_\w+),\s*(\d+),\s*\d+,\s*\d+,\s*(\d+)\s*\}", self.s.text("src/data/fieldmap/hidden_items.h"))}
        out = []
        for m in self.map_to_loc:
            ev = self.events(m)
            for o in ev.get("objects", []):
                sid = str(o.get("scriptId"))
                if sid.startswith("std_itemball_"):
                    item, qty = ball_items[std[sid] - 7000]
                    out.append(OrderedDict(item=item, quantity=qty, method="item_ball", location=self.map_to_loc[m], area=self.area_id(m),
                                           requires=self.requires_for(m), source={"decomp": f"{sid} (scr_seq_0141.s)"}))
            for b in ev.get("bgs", []):
                sid = str(b.get("scriptId"))
                if sid.startswith("std_hiddenitem_"):
                    const = "HIDDENITEM_" + sid[len("std_hiddenitem_"):].upper()
                    if const not in hid_const or hid_const[const] not in hid_table:
                        self.warnings.append(f"hidden item {sid} on {m} not in the table")
                        continue
                    item, qty = hid_table[hid_const[const]]
                    out.append(OrderedDict(item=S.item(item), quantity=qty, method="hidden", location=self.map_to_loc[m], area=self.area_id(m),
                                           requires=self.requires_for(m), coords=[b["x"], b["z"]], source={"decomp": sid}))
        out += self.gift_items() + self.marts() + self.game_corner_items()
        for p in out:
            if p["item"] not in S.item_ids:
                raise SystemExit(f"placement of unknown item {p['item']}")
        out.sort(key=lambda r: (self.loc_order[r["location"]], r["area"], r["method"], r["item"]))
        self.placements = out

    GIVE = re.compile(r"^\s*(?:GiveItemNoCheck|GiveItem) (ITEM_\w+), (\d+)", re.M)

    def gift_items(self):
        out, seen = [], set()
        boss_at = {}
        for b in self.bosses:
            boss_at.setdefault(b["area"], b)
        for m in sorted(self.map_to_loc, key=lambda m: (self.loc_order[self.map_to_loc[m]], m)):
            body = self.script(m)
            found = [(c, int(q)) for c, q in self.GIVE.findall(body)]
            for hit in re.finditer(r"SetVar VAR_SPECIAL_x8004, (ITEM_\w+)\s*\n\s*SetVar VAR_SPECIAL_x8005, (\d+)\s*\n(?:.*\n){0,4}?\s*CallStd std_(?:give|obtain)_item", body):
                found.append((hit.group(1), int(hit.group(2))))
            # GoToIfNoItemSpace loads the item and count for the std give script that follows it
            for hit in re.finditer(r"GoToIfNoItemSpace (ITEM_\w+), (\d+), \w+\s*\n(?:.*\n){0,6}?\s*CallStd std_(?:give|obtain)_item", body):
                found.append((hit.group(1), int(hit.group(2))))
            for const, qty in found:
                if const in ("ITEM_NONE",) or const not in self.S.item_by_const:
                    continue
                iid = self.S.item(const)
                only = C.VERSION_GIFTS.get((iid, m), C.VERSION_GIFTS.get((iid, None)))
                if (iid, m) in seen or (only and only != self.game):
                    continue
                seen.add((iid, m))
                need = []
                boss = boss_at.get(self.area_id(m))
                if boss and boss.get("badge") and iid.startswith("tm"):
                    need.append(f"badge:{boss['badge']}")
                rec = OrderedDict(item=iid, quantity=qty, method="gift", location=self.map_to_loc[m], area=self.area_id(m), requires=self.requires_for(m, need))
                if boss and iid.startswith("tm"):
                    rec["hint"] = f"Received from {boss['name']}"
                rec["source"] = {"decomp": f"{self.map_script[m]} ({const})"}
                out.append(rec)
        for iid, m, game, check, need in C.NUMBERED_GIFTS:
            if game != self.game:
                continue
            if check not in self.script(m):
                raise SystemExit(f"numbered gift {iid}: {check!r} not in {self.map_script[m]}")
            out.append(OrderedDict(item=iid, quantity=1, method="gift", location=self.map_to_loc[m], area=self.area_id(m),
                                   requires=self.requires_for(m, need), source={"decomp": f"{self.map_script[m]} ({check})"}))
        return out

    def marts(self):
        src = self.s.text("src/scrcmd_mart.c")
        arrays = {name: re.findall(r"\bITEM_\w+", body) for name, body in re.findall(r"const u16 (_\w+)\[\] = \{(.*?)\};", src, re.S)}
        special = re.findall(r"\b(_\w+)\b", re.search(r"const u16 \*_0210FA3C\[\] = \{(.*?)\};", src, re.S).group(1))
        tiers = [(c, int(t)) for c, t in re.findall(r"\{ (ITEM_\w+),\s*(\d+) \}", re.search(r"_020FBF22\[\] = \{(.*?)\};", src, re.S).group(1))]
        min_badges = {1: 0, 2: 1, 3: 3, 4: 5, 5: 7, 6: 8}  # ScrCmd_MartBuy: badge count -> tier
        prices = {i["id"]: i["price"] for i in self.S.items}
        out = []
        for m in self.map_to_loc:
            body = self.script(m)
            for n, std in re.findall(r"SetVar VAR_SPECIAL_x8004, (\d+)\s*\n\s*CallStd std_(pokemart|special_mart)\b", body):
                if std == "pokemart":
                    stock = [(self.S.item(c), [f"badge:{C.JOHTO_BADGES[min_badges[t] - 1]}"] if min_badges[t] else [], "_020FBF22") for c, t in tiers]
                else:
                    name = special[int(n)]
                    stock = [(self.S.item(c), [], name) for c in arrays[name]]
                for iid, need, label in stock:
                    out.append(OrderedDict(item=iid, quantity=None, method="mart", location=self.map_to_loc[m], area=self.area_id(m),
                                           price=prices[iid], requires=self.requires_for(m, need), source={"decomp": f"src/scrcmd_mart.c {label}"}))
        return out

    def game_corner_items(self):
        out = []
        for m in ("MAP_GOLDENROD_GAME_CORNER", "MAP_CELADON_PRIZE_CORNER"):
            body = self.script(m)
            for const, coins in re.findall(r"GoToIfNoItemSpace (ITEM_\w+), 1, \w+\n(?:.*\n){0,20}?\s*TakeCoins (\d+)", body):
                out.append(OrderedDict(item=self.S.item(const), quantity=1, method="game_corner", location=self.map_to_loc[m], area=self.area_id(m),
                                       coins=int(coins), requires=self.requires_for(m, ["item:coin_case"]),
                                       source={"decomp": f"{self.map_script[m]} (TakeCoins {coins})"}))
        return out

    # -- tutors -------------------------------------------------------------------------
    def build_tutors(self):
        src = self.s.text("src/field/scrcmd_move_tutor.c")
        out = []
        for move, cost, npc in re.findall(r"\{\s*(MOVE_\w+),\s*(\d+),\s*(MOVE_TUTOR_NPC_\w+)\s*\}", src):
            m = C.TUTOR_MAP[npc]
            rec = OrderedDict(move=self.S.move(move), one_time=False, location=self.map_to_loc[m], area=self.area_id(m), requires=self.requires_for(m))
            if int(cost):
                rec["cost"] = {"bp": int(cost)}
                rec["notes"] = f"Frontier Access move tutor; {cost} BP each time."
            else:
                rec["notes"] = "Free, in Ilex Forest."
            rec["source"] = {"decomp": "src/field/scrcmd_move_tutor.c sTutorMoves"}
            out.append(rec)
        m = "MAP_BLACKTHORN_MOVE_TUTOR_HOUSE"
        body = self.script(m)
        S = self.S
        finals = lambda ids: [x for x in ids if x in S.species_by_id]  # noqa: E731
        dragons = [x["id"] for x in S.species if "dragon" in x["types"]]
        for move, species, note in (
                ("draco_meteor", dragons, "Taught to a Dragon-type with maximum friendship."),
                ("blast_burn", finals(["charizard", "typhlosion", "blaziken", "infernape"]), C.ULTIMATE_NOTE),
                ("hydro_cannon", finals(["blastoise", "feraligatr", "swampert", "empoleon"]), C.ULTIMATE_NOTE),
                ("frenzy_plant", finals(["venusaur", "meganium", "sceptile", "torterra"]), C.ULTIMATE_NOTE)):
            if "MOVE_" + move.upper() not in body:
                raise SystemExit(f"{move} tutor not in {self.map_script[m]}")
            out.append(OrderedDict(move=move, one_time=False, location=self.map_to_loc[m], area=self.area_id(m), requires=self.requires_for(m),
                                   species=species, notes=note, source={"decomp": self.map_script[m]}))
        out.sort(key=lambda t: (self.loc_order[t["location"]], t["move"]))
        self.tutors = out
        self.learnsets = json.loads(json.dumps(S.learnsets))
        for t in out:
            for sid in t.get("species", []):
                ls = self.learnsets[sid].setdefault("special_tutor", [])
                if t["move"] not in ls:
                    ls.append(t["move"])

    # -- trainers and bosses -------------------------------------------------------------
    def load_trainer_tables(self):
        s = self.s
        self.trainer_raw = s.json("files/poketool/trainer/trainers.json")["trainers"]
        self.trainer_num = defines(s.text("include/constants/trainers.h"), "TRAINER_")
        self.trainer_const = {n: c for c, n in self.trainer_num.items()}
        self.class_num = defines(s.text("include/constants/trainer_class.h"), "TRAINERCLASS_")
        body = re.search(r"sTrainerGenders\[\] = \{(.*?)\};", s.text("src/trainer_data.c"), re.S).group(1)
        self.class_gender = ["female" if g == "TRAINER_FEMALE" else "male" for g in re.findall(r"\b(TRAINER_(?:MALE|FEMALE|DOUBLE))\b", body)]
        self.class_names = [text(n).replace("₧₦", "Pokémon") for n in s.msg(C.MSG_TRAINER_CLASSES)]
        self.trainers_by_id = OrderedDict()

    def default_moves(self, sid, level):
        out = []
        for lvl, mv in self.learnsets[sid]["level_up"]:
            if lvl <= level:
                if mv in out:
                    out.remove(mv)
                out.append(mv)
        return out[-4:]

    def trainer(self, const, loc, area, boss):
        num = self.trainer_num[const]
        t = self.trainer_raw[num]
        tid = const_id(const, "TRAINER_")
        cls = t["class"]
        cnum = self.class_num[cls]
        S = self.S
        mons = []
        for p in t["party"]:
            sid = S.species_id(p["species"])
            mons.append(dict(iv_scale=p["difficulty"], level=p["level"], species_num=S.dex[sid], ratio_byte=S.species_by_id[sid]["gender_ratio_byte"],
                             gender_override=G4.HGSS_GENDER_OVERRIDE[p["genderOverride"]], ability_override=G4.HGSS_ABILITY_OVERRIDE[p["abilityOverride"]]))
        pids = G4.hgss_personalities(num, cnum, self.class_gender[cnum], mons)
        party = []
        natures = [n["id"] for n in S.natures]
        for p, mon, pid in zip(t["party"], mons, pids):
            sid = S.species_id(p["species"])
            sp = S.species_by_id[sid]
            custom = bool(p.get("moves"))
            moves = [S.move(x) for x in p["moves"] if x != "MOVE_NONE"] if custom else self.default_moves(sid, p["level"])
            rec = OrderedDict(species=sid, level=p["level"], moves=moves, moves_custom=custom, iv=G4.ivs(p["difficulty"]),
                              ability=G4.ability(pid, sp["abilities"]), gender=G4.gender(pid, sp["gender_ratio_byte"]), nature=G4.nature(pid, natures))
            if S.item(p.get("item")):
                rec["held_item"] = S.item(p["item"])
            party.append(rec)
        name = re.sub(r"\{\w+\}", "", t["name"]).strip()
        rec = OrderedDict(id=tid, name=name)
        if cls == "TRAINERCLASS_RIVAL":
            rec.update(name="Rival", rom_name=name)
        return OrderedDict(**rec, class_id=const_id(cls, "TRAINERCLASS_"), class_name=self.class_names[cnum] if cnum < len(self.class_names) else cls,
                           location=loc, area=area, double_battle=bool(t.get("double")), is_boss=boss,
                           items=[S.item(i) for i in t.get("items", []) if i != "ITEM_NONE"], max_level=max(m["level"] for m in party), party=party)

    def rival_set(self, m):
        """The rival trainers a map's script battles, keyed by the player's starter (the rival's ace says which)."""
        consts = re.findall(r"TrainerBattle (TRAINER_(?:RIVAL_SILVER|PASSERBY_BOY)\w*)", self.script(m))
        if len(consts) != 3:
            raise SystemExit(f"{m}: expected 3 rival battles, found {consts}")
        fam_of = {x: C.RIVAL_STARTER[x] for x in C.STARTERS}
        inv = {v: k for k, v in fam_of.items()}
        out = []
        for c in consts:
            ace = self.S.species_id(self.trainer_raw[self.trainer_num[c]]["party"][-1]["species"])
            fam = self.S.species_by_id[ace]["family"]
            if fam not in inv:
                raise SystemExit(f"{c}: ace {ace} is no starter")
            out.append((inv[fam], c))
        return sorted(out, key=lambda x: C.STARTERS.index(x[0]))

    def build_bosses(self):
        g = self.game
        bosses = []
        specs = [(bid, name, kind, C.pick(loc, g), tr, extra) for bid, name, kind, loc, tr, extra in C.BOSSES]
        for bid, name, kind, loc, tr, mapc in C.REMATCHES:
            if tr is None:  # a gym leader's phone rematch: same place as the first battle
                first = next(x for x in C.BOSSES if x[0] == bid[:-len("_rematch")])
                loc, mapc, tr = first[3], first[5]["gym"], C.REMATCH_TRAINER[first[0]]
            specs.append((bid, name, kind, loc, tr, {"gym": mapc, "optional": True, "postgame": True, "rematch": True,
                                                     "after": "mt_silver", "notes": C.REMATCH_NOTES.get(kind, C.REMATCH_NOTES["elite_four"])}))
        for bid, name, kind, loc, tr, extra in specs:
            if loc not in self.loc_by_id:
                raise SystemExit(f"boss {bid}: unknown location {loc}")
            gym = extra.get("gym")
            if isinstance(tr, tuple):
                variants_src = self.rival_set(tr[1])
                gym = tr[1]
            elif isinstance(tr, list):
                variants_src = [(None, tr)]
            else:
                variants_src = [(None, tr)]
            if gym and self.map_to_loc.get(gym) != loc:
                raise SystemExit(f"boss {bid}: {gym} is not in {loc}")
            area = self.area_id(gym) if gym else self.loc_by_id[loc]["areas"][0]["id"]
            variants = []
            for starter, t in variants_src:
                if isinstance(t, list):  # back-to-back battles, one record (the Kimono Girls)
                    recs = [self.trainers_by_id.get(const_id(c, "TRAINER_")) or self.trainer(c, loc, area, True) for c in t]
                    for r in recs:
                        self.trainers_by_id[r["id"]] = r
                    combo = OrderedDict(recs[0])
                    combo.update(id=bid, name=name, party=[p for r in recs for p in r["party"]], max_level=max(r["max_level"] for r in recs),
                                 rom_name=", ".join(r["name"] for r in recs))
                    for r in recs:
                        del self.trainers_by_id[r["id"]]
                    self.trainers_by_id[bid] = combo
                    tid, rec = bid, combo
                else:
                    tid = const_id(t, "TRAINER_")
                    rec = self.trainers_by_id.get(tid) or self.trainer(t, loc, area, True)
                    self.trainers_by_id[tid] = rec
                variants.append(OrderedDict(player_starter=starter, trainer=tid, max_level=rec["max_level"], party_size=len(rec["party"])))
            b = OrderedDict(id=bid, name=name, kind=kind, location=loc, area=area)
            if extra.get("badge"):
                b["badge"] = extra["badge"]
                b["gym"] = True
            post = extra.get("postgame") or self.loc_by_id[loc]["postgame"] or kind in () or loc in ("vermilion_city",)
            for k in ("optional", "rematch"):
                if extra.get(k):
                    b[k] = True
            if post or self.loc_by_id[loc]["region"] == "kanto":
                b["postgame"] = True
            if extra.get("nzsav"):
                b["nzsav"] = extra["nzsav"]
            b["level_cap"] = max(v["max_level"] for v in variants)
            b["variants"] = variants
            if extra.get("notes"):
                b["notes"] = extra["notes"]
            b["_after"] = extra.get("after")
            bosses.append(b)
        self.bosses = bosses

    TRAINER_OBJ = re.compile(r"std_trainer(?:_2)?\((TRAINER_\w+)\)")
    TRAINER_BATTLE = re.compile(r"^\s*(?:TrainerBattle|MultiBattle)\s+(.*)$", re.M)

    def build_trainers(self):
        placed = OrderedDict()
        for m in sorted(self.map_to_loc, key=lambda m: (self.loc_order[self.map_to_loc[m]], m)):
            consts = []
            for o in self.events(m).get("objects", []):
                consts += self.TRAINER_OBJ.findall(str(o.get("scriptId")))
            for args in self.TRAINER_BATTLE.findall(self.script(m)):
                consts += re.findall(r"\bTRAINER_\w+", args)
            for c in consts:
                if c in self.trainer_num and self.trainer_num[c] < len(self.trainer_raw) and self.trainer_raw[self.trainer_num[c]]["party"]:
                    placed.setdefault(c, m)
        boss_consts = {const_id(c, "TRAINER_") for c in self.trainers_by_id}
        for c, m in placed.items():
            tid = const_id(c, "TRAINER_")
            if tid in self.trainers_by_id or any(tid == b for b in boss_consts):
                continue
            if c.startswith("TRAINER_KIMONO_GIRL_") and c != "TRAINER_KIMONO_GIRL_MICKEY":
                continue  # inside the Kimono Girls' combined record
            self.trainers_by_id[tid] = self.trainer(c, self.map_to_loc[m], self.area_id(m), False)
        order = {const_id(c, "TRAINER_"): i for i, c in enumerate(placed)}
        self.trainers = sorted(self.trainers_by_id.values(), key=lambda t: (self.loc_order[t["location"]], order.get(t["id"], 1 << 30), t["id"]))

    def build_timeline(self):
        after = defaultdict(list)
        for b in self.bosses:
            after[b.pop("_after") or b["location"]].append(b["id"])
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

    # -- species --------------------------------------------------------------------------
    def obtainable(self):
        got = set(C.STARTERS)
        for e in self.encounters:
            for m in e["methods"]:
                got |= {s["species"] for s in m["slots"]}
        for x in self.special:
            if x.get("event_only"):
                continue
            if x.get("species"):
                got.add(x["species"])
            got |= set(x.get("species_options", []))
        return {self.S.species_by_id[x]["family"] for x in got}

    def write(self, species):
        o = self.out
        o.mkdir(parents=True, exist_ok=True)
        dump(o / "species.json", OrderedDict(**header("species", self.game), species=species))
        dump(o / "learnsets.json", OrderedDict(**header("learnsets", self.game), learnsets=self.learnsets))
        dump(o / "tutors.json", OrderedDict(**header("tutors", self.game), tutors=self.tutors))
        regions = [r for r in C.REGION_NAMES if any(l["region"] == r for l in self.locations)]
        dump(o / "locations.json", OrderedDict(**header("locations", self.game), regions=[{"id": r, "name": C.REGION_NAMES[r]} for r in regions],
                                               locations=self.locations))
        dump(o / "encounters.json", OrderedDict(**header("encounters", self.game), encounters=self.encounters))
        dump(o / "special_encounters.json", OrderedDict(**header("special_encounters", self.game), special_encounters=self.special))
        dump(o / "items.json", OrderedDict(**header("items", self.game), items=self.S.items))
        dump(o / "item_locations.json", OrderedDict(**header("item_locations", self.game), item_locations=self.placements))
        dump(o / "trainers.json", OrderedDict(**header("trainers", self.game), trainers=self.trainers))
        dump(o / "bosses.json", OrderedDict(**header("bosses", self.game), bosses=self.bosses))
        fm = OrderedDict()
        for f in C.FIELD_MOVES:
            b = C.FIELD_MOVE_BADGE[f]
            fm[f] = {"requires": [f"item:{C.HM_FOR[f]}", f"badge:{b}"], "badge": b, "hm": C.HM_FOR[f]}
        fm["headbutt"] = {"requires": list(C.HEADBUTT["requires"]), "badge": None, "hm": None}
        src = self.lock["pokeheartgold"]
        game = OrderedDict(**header("game", self.game))
        game.update(
            id=self.game, name=f"Pokémon {'HeartGold' if self.game == 'heartgold' else 'SoulSilver'}", generation=4, region="johto",
            status="complete", version_group="heartgold_soulsilver", shared_data=SHARED,
            counterpart="soulsilver" if self.game == "heartgold" else "heartgold", evil_team="Team Rocket", starters=list(C.STARTERS),
            players=C.PLAYERS,
            badges=[{"id": b, "num": i + 1, "name": b.capitalize() + " Badge", "leader": C.BADGE_LEADERS[i],
                     "boss": next(x["id"] for x in self.bosses if x.get("badge") == b and not x.get("rematch"))} for i, b in enumerate(C.BADGES)],
            field_moves=fm, story_flags=C.STORY_FLAGS,
            encounter_methods=[{"id": k, "requires": v} for k, v in C.METHOD_REQUIRES.items() if k != "safari"],
            timeline=self.timeline,
            files={"species": "species.json", "learnsets": "learnsets.json", "tutors": "tutors.json", "locations": "locations.json",
                   "encounters": "encounters.json", "special_encounters": "special_encounters.json", "items": "items.json",
                   "item_locations": "item_locations.json", "trainers": "trainers.json", "bosses": "bosses.json",
                   "sprites": f"../../{SHARED}/sprites/"},
            counts={"species": len(species), "locations": len(self.locations), "encounter_tables": len(self.encounters),
                    "special_encounters": len(self.special), "items": len(self.S.items), "item_locations": len(self.placements),
                    "trainers": len(self.trainers), "bosses": len(self.bosses), "tutors": len(self.tutors)},
            notes=" ".join([C.SWARM_NOTE, C.HEADBUTT_NOTE, C.SAFARI_NOTE, C.POKEWALKER_NOTE]),
            sources=[
                {"id": "pokeheartgold", "url": src["url"], "commit": src["commit"], "role": "authoritative for all numeric data, scripts, sprites"},
                {"id": "smogon_sets", "url": self.lock["smogon_sets"]["url"], "commit": self.lock["smogon_sets"]["commit"],
                 "role": "recommended sets (data/sets/gen4.json)"},
                {"id": "bulbapedia", "url": "https://bulbapedia.bulbagarden.net/",
                 "role": "human context only: progression order, gates, gift notes (tools/data/tgxdata/hgss_curated.py)"},
            ],
        )
        dump(o / "game.json", game)


# -- sprites ------------------------------------------------------------------------------------
def build_sprites(S, store, pt_store):
    """Front sprites (pokegra NNNN/male|female/front.png, first 80x80 frame) and icons (poke_icon_NNN.png, first
    32x32 frame), content-addressed. An image identical to Platinum's points at Platinum's file."""
    out = {}
    pt_files = {}
    for kind in ("front", "icon"):
        for f in (pt_store / kind).glob("*.png"):
            pt_files[(kind, f.name)] = f
    for x in S.species:
        sid, n = x["id"], x["dex"]
        rec = OrderedDict()
        front = f"files/poketool/pokegra/pokegra/{n:04d}/male/front.png"
        if not S.s.has(front) or not S.s.r.cached(front).stat().st_size:  # empty: the female image is the only one
            front = f"files/poketool/pokegra/pokegra/{n:04d}/female/front.png"
        icon = f"files/poketool/icongra/poke_icon/poke_icon_{n + 7:08d}.png"
        for kind, path, size in (("front", front, 80), ("icon", icon, 32)):
            if not S.s.has(path):
                S.warnings.append(f"no {kind} sprite for {sid} ({path})")
                continue
            w, h, px, pal = read_indexed(S.s.r.cached(path))
            (store / kind).mkdir(parents=True, exist_ok=True)
            tmp = store / kind / f"{sid}.tmp.png"
            write_indexed(tmp, size, size, [row[:size] for row in px[:size]], pal)
            data = tmp.read_bytes()
            tmp.unlink()
            name = f"{sid}-{hashlib.sha256(data).hexdigest()[:8]}.png"
            if (kind, name) in pt_files:
                rec[kind] = f"shared/platinum/sprites/{kind}/{name}"
            else:
                (store / kind / name).write_bytes(data)
                rec[kind] = f"{SHARED}/sprites/{kind}/{name}"
        out[sid] = rec
    return out


def main():
    src = Source(offline=True)
    S = Shared(src)
    if S.dir.exists():
        import shutil
        shutil.rmtree(S.dir)
    S.dir.mkdir(parents=True)
    S.load_constants()
    S.build_moves()
    S.build_items()
    S.build_species()
    S.build_learnsets()
    S.write()
    sprites = build_sprites(S, S.dir / "sprites", OUT / "shared" / "platinum" / "sprites")
    games = {}
    for g in VERSIONS:
        G = Game(S, g)
        G.load_maps()
        G.build_locations()
        G.build_encounters()
        G.build_special()
        G.load_trainer_tables()
        G.build_tutors()
        G.build_bosses()
        G.build_items()
        G.build_trainers()
        G.build_timeline()
        games[g] = G
    fams = {g: G.obtainable() for g, G in games.items()}
    for g, G in games.items():
        other = "soulsilver" if g == "heartgold" else "heartgold"
        species = []
        for x in S.species:
            rec = OrderedDict(x)
            f = x["family"]
            rec["version_exclusive"] = g if (f in fams[g] and f not in fams[other]) else other if (f in fams[other] and f not in fams[g]) else None
            rec["obtainable"] = f in fams[g]
            slug = {"nidoran_f": "nidoran-f", "nidoran_m": "nidoran-m", "mr_mime": "mr-mime", "ho_oh": "ho-oh", "mime_jr": "mime-jr",
                    "porygon_z": "porygon-z"}.get(x["id"], x["id"].replace("_", "-"))
            rec["pokemondb_url"] = f"https://pokemondb.net/pokedex/{slug}"
            rec["sprites"] = sprites[x["id"]]
            species.append(rec)
        if G.out.exists():
            import shutil
            shutil.rmtree(G.out)
        G.write(species)
        counts = json.loads((G.out / "game.json").read_text())["counts"]
        print(f"{g}: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
        for w in G.warnings:
            print("  warning:", w)
    S.write_sets(S.items)
    print(f"sets={S.n_sets}")
    for w in S.warnings:
        print("  warning:", w)


if __name__ == "__main__":
    main()
