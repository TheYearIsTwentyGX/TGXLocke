#!/usr/bin/env python3
"""Builds data/games/{black,white,black_2,white_2}, the Challenge Mode overlays and data/shared/gen5.

    python3 -I tools/data/tgxdata/gen5.py    # once: caches the pinned sources (resumable)
    python3 -I tools/data/build_gen5.py      # offline from then on

Sources (tgxdata/gen5.py says what each is used for): pokebw2's ROM data for species, moves,
abilities, items, Black 2 and White 2's learnsets, trainers, Hidden Grottoes, trades and sprites;
the B2W2 ROM's own copy of Black and White's species records (res/pokemon/black_white.json);
PokeAPI for every game's wild tables and Black and White's learnsets and the TM list; pokeblack's
trainer archives and nuzlocke.app's league files for Black and White's bosses. The output is
contract v2 (docs/data-schema.md). Standard library only.
"""

import hashlib
import json
import re
import sys
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from tgxdata import gen5 as G  # noqa: E402
from tgxdata import gen5_curated as C  # noqa: E402
from tgxdata import gen5_field as F  # noqa: E402
from tgxdata.hack_build import diff_patch  # noqa: E402
from tgxdata.pokeapi import tail_id  # noqa: E402
from tgxdata.smogon import build_sets  # noqa: E402
from tgxdata.sprites import read_indexed, write_indexed  # noqa: E402
from tgxdata.typechart import chart, types as chart_types  # noqa: E402

REPO = HERE.parent.parent
OUT = REPO / "data"
SHARED = "shared/gen5"
SCHEMA_VERSION = 2
STATS = {"hp": "hp", "attack": "atk", "defense": "def", "special_attack": "spa", "special_defense": "spd", "speed": "spe"}
GENDER = {"GENDER_RATIO_MALE_ONLY": (0.0, 0), "GENDER_RATIO_FEMALE_ONLY": (100.0, 254), "GENDER_RATIO_GENDERLESS": (None, 255)}
NAME_FIXES = {"nidoran_f": "Nidoran♀", "nidoran_m": "Nidoran♂", "mr_mime": "Mr. Mime", "mime_jr": "Mime Jr.", "farfetchd": "Farfetch'd",
              "ho_oh": "Ho-Oh", "porygon_z": "Porygon-Z"}
POCKETS = {"BAG_POCKET_ITEMS": "items", "BAG_POCKET_MEDICINE": "medicine", "BAG_POCKET_TMS_HMS": "tm_case", "BAG_POCKET_BERRIES": "berries",
           "BAG_POCKET_KEY_ITEMS": "key_items", "BAG_POCKET_FREE_SPACE": "items"}
# PokeAPI's Gen 5 encounter methods → the contract's.
METHODS = {"walk": "land", "dark-grass": "dark_grass", "grass-spots": "rustling_grass", "cave-spots": "dust_cloud",
           "bridge-spots": "shadows", "surf": "surf", "surf-spots": "rippling_water", "super-rod": "super_rod",
           "super-rod-spots": "fishing_bubbles"}
METHOD_ORDER = list(METHODS.values())
SEASONS = ["spring", "summer", "autumn", "winter"]
METHOD_NOTES = {
    "dark_grass": "Dark grass: taller grass where a wild battle can be a double.",
    "rustling_grass": "Rustling grass: a phenomenon that appears at random as you walk (more often with a Repel on); step in to battle.",
    "dust_cloud": "Dust clouds: a cave phenomenon; about half of them hold an item instead of a Pokémon.",
    "shadows": "Flying shadows: on Driftveil Drawbridge and Marvelous Bridge; some drop a feather instead.",
    "rippling_water": "Rippling water: a phenomenon on water; surf into it.",
    "fishing_bubbles": "Fishing in rippling water: cast the Super Rod into a phenomenon spot.",
}
CLASS_NAME = {"gym_leader": "Leader", "elite_four": "Elite Four", "champion": "Champion", "rival": "Pokémon Trainer", "mini_boss": "Pokémon Trainer", "evil_team": "Team Plasma"}
# Bosses whose timeline slot follows a place other than their own (curated order, gen5_curated).
AFTER = {
    "black_white": {"striaton_trio": "dreamyard", "clay": "cold_storage", "cheren_victory_road": "route_11",
                    "shauntal_rematch": "liberty_garden", "grimsley_rematch": "liberty_garden", "caitlin_rematch": "liberty_garden",
                    "marshal_rematch": "liberty_garden", "alder": "liberty_garden"},
    "black_2_white_2": {"cheren": "floccesy_ranch"},
}


def dump(path, obj):
    import build
    build.dump(path, obj)


def header(kind, game=None):
    h = OrderedDict(schema_version=SCHEMA_VERSION, kind=kind)
    if game:
        h["game"] = game
    return h


def const_id(const, prefix):
    return const[len(prefix):].lower() if const.startswith(prefix) else const.lower()


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower().replace("♀", "f").replace("♂", "m"))


def text(s):
    return re.sub(r"\s+", " ", (s or "").replace("\\n", " ")).strip()


def lines(src):
    """A generated/*.txt list: constants in order, '= n' restarting the count."""
    out, n = {}, 0
    for line in src.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if "=" in line:
            line, num = (x.strip() for x in line.split("="))
            n = int(num, 0)
        out[line] = n
        n += 1
    return out


def aggregate(details):
    agg = OrderedDict()
    for d in details:
        a = agg.setdefault(d["species"], {"species": d["species"], "rate": 0, "min_level": d["min_level"], "max_level": d["max_level"]})
        a["rate"] += d["rate"]
        a["min_level"] = min(a["min_level"], d["min_level"])
        a["max_level"] = max(a["max_level"], d["max_level"])
    return sorted(agg.values(), key=lambda a: (-a["rate"], a["species"]))


class Gen5:
    def __init__(self):
        self.warnings = []
        self.tutor_data = {}
        self.report = OrderedDict()
        self.lock = G.lock()
        self.r = G.bw2()
        self.api = G.pokeapi()
        self.blk = G.black()
        self.nz = G.nzdata()

    def warn(self, msg):
        self.warnings.append(msg)

    def bw2(self, path):
        return self.r.json(path)

    # ------------------------------------------------------------ constants
    def load_constants(self):
        g = lambda name: lines(self.r.read_text(f"generated/{name}.txt"))  # noqa: E731
        self.species_num = {const_id(c, "SPECIES_"): n for c, n in g("species").items() if 1 <= n <= G.NATIONAL}
        self.species_by_num = {n: s for s, n in self.species_num.items()}
        self.move_num = {const_id(c, "MOVE_"): n for c, n in g("moves").items() if 1 <= n <= G.MOVES}
        self.move_by_num = {n: m for m, n in self.move_num.items()}
        self.item_num = {const_id(c, "ITEM_"): n for c, n in g("items").items() if n > 0}
        self.item_by_num = {n: i for i, n in self.item_num.items()}
        self.ability_num = {const_id(c, "ABILITY_"): n for c, n in g("abilities").items() if n > 0}
        self.nature_num = {const_id(c, "NATURE_"): n for c, n in g("natures").items()}
        self.natures_by_num = {n: k for k, n in self.nature_num.items()}
        self.field_b2 = F.BW2Field(self.r)

    def species_id(self, const):
        sid = const_id(const, "SPECIES_")
        if sid not in self.species_num:
            raise SystemExit(f"unknown species {const}")
        return sid

    def move(self, const):
        mid = const_id(const, "MOVE_")
        if mid not in self.move_num:
            raise SystemExit(f"unknown move {const}")
        return mid

    def item(self, const):
        if const in (None, "ITEM_NONE", 0):
            return None
        iid = const_id(const, "ITEM_")
        if iid not in self.item_num:
            raise SystemExit(f"unknown item {const}")
        return iid

    def ability(self, const):
        if const in (None, "ABILITY_NONE"):
            return None
        aid = const_id(const, "ABILITY_")
        if aid not in self.ability_num:
            raise SystemExit(f"unknown ability {const}")
        return aid

    def api_species(self, name):
        """PokeAPI's kebab species (or form) name → our id."""
        base = {"basculin-red-striped": "basculin", "basculin-blue-striped": "basculin", "landorus-incarnate": "landorus",
                "jellicent-male": "jellicent", "tornadus-incarnate": "tornadus", "thundurus-incarnate": "thundurus",
                "darmanitan-standard": "darmanitan", "deerling-spring": "deerling", "meloetta-aria": "meloetta",
                "keldeo-ordinary": "keldeo", "wormadam-plant": "wormadam", "giratina-altered": "giratina",
                "shaymin-land": "shaymin", "deoxys-normal": "deoxys"}.get(name, name)
        sid = {"nidoran-f": "nidoran_f", "nidoran-m": "nidoran_m", "mr-mime": "mr_mime", "mime-jr": "mime_jr",
               "porygon-z": "porygon_z", "ho-oh": "ho_oh"}.get(base, base.replace("-", "_"))
        while sid not in self.species_num and "_" in sid:  # a form PokeAPI names (frillish-male): its species
            sid = sid.rsplit("_", 1)[0]
        if sid not in self.species_num:
            raise SystemExit(f"PokeAPI species {name!r} has no id")
        return sid

    def api_move(self, name):
        mid = {"feint-attack": "faint_attack", "high-jump-kick": "hi_jump_kick", "smelling-salts": "smelling_salt",
               "thunder-punch": "thunder_punch", "solar-beam": "solar_beam", "vice-grip": "vice_grip"}.get(name, name.replace("-", "_"))
        if mid not in self.move_num:
            by_norm = {norm(m): m for m in self.move_num}
            mid = by_norm.get(norm(name))
        if not mid:
            raise SystemExit(f"PokeAPI move {name!r} has no id")
        return mid

    # ------------------------------------------------------------ shared
    def build_shared(self):
        moves = []
        for mid, n in sorted(self.move_num.items(), key=lambda kv: kv[1]):
            d = self.bw2(f"res/moves/{mid}/data.json")
            cat = const_id(d["category"], "MOVE_CATEGORY_")
            moves.append(OrderedDict(
                id=mid, num=n, name=NAMES_MOVES.get(mid, d["name"]), type=const_id(d["type"], "TYPE_"),
                category="status" if cat == "status" else cat, power=d["power"],
                accuracy=0 if d["accuracy"] > 100 else d["accuracy"], pp=d["pp"], priority=d["priority"],
                target=const_id(d["target"], "MOVE_TARGET_"), effect=const_id(d["effect"], "BATTLE_EFFECT_"),
                effect_chance=(d.get("inflicts") or {}).get("chance", 0),
                flags=[const_id(f, "MOVE_FLAG_") for f in d.get("flags", [])], description=text(d.get("description"))))
        self.moves = moves
        self.move_by_id = {m["id"]: m for m in moves}

        self.abilities = []
        for aid, n in sorted(self.ability_num.items(), key=lambda kv: kv[1]):
            d = self.bw2(f"res/abilities/{aid}.json")
            self.abilities.append(OrderedDict(id=aid, num=n, name=d["name"], description=text(d.get("description"))))
        self.ability_by_id = {a["id"]: a for a in self.abilities}

        natures = json.loads((OUT / "shared" / "platinum" / "natures.json").read_text(encoding="utf-8"))["natures"]
        names = [self.bw2(f"res/natures/{nid}.json")["name"] for nid, _ in sorted(self.nature_num.items(), key=lambda kv: kv[1])]
        if [n["name"] for n in natures] != names:
            raise SystemExit("Gen 5's nature names differ from shared/platinum/natures.json")
        self.natures = natures

        era = "gen2_5"
        self.types = [OrderedDict(id=t, name=t.capitalize(), num=i) for i, t in enumerate(chart_types(era))]
        for m in moves:
            if m["type"] not in chart_types(era):
                raise SystemExit(f"move {m['id']} has type {m['type']}, not in the Gen 2-5 chart")

        items = []
        for iid, n in sorted(self.item_num.items(), key=lambda kv: kv[1]):
            path = f"res/items/{iid}/data.json"
            if not self.r.has(path):
                continue
            d = self.bw2(path)
            if not d.get("name") or d["name"] in ("???",):
                continue
            pocket = POCKETS.get(d.get("field_pocket"), "items")
            if iid.startswith(("tm", "hm")) and re.fullmatch(r"(tm|hm)\d\d", iid):
                pocket = "tm_case"
            elif d.get("battle_pocket") and "BATTLE_POCKET_BALLS" in d.get("battle_pocket", []):
                pocket = "poke_balls"
            rec = OrderedDict(id=iid, num=n, name=d["name"], price=d.get("price", 0) * 10, pocket=pocket,  # the ROM keeps a tenth of the price
                              key_item=bool(d.get("important")), description=text(d.get("description")))
            if iid in C.KEY_ITEM_UNLOCKS:
                rec["unlocks"] = C.KEY_ITEM_UNLOCKS[iid]
            items.append(rec)
        self.items = items
        self.item_by_id = {i["id"]: i for i in items}

        # The TM/HM list: PokeAPI's machines for each version group, which must agree.
        per_vg = {}
        for vg, api_vg in G.VERSION_GROUPS.items():
            rows = []
            for i in range(1, G.MOVES + 1):
                mv = self.api.repo.json(self.api.path("move", i))
                for m in mv.get("machines", []):
                    if m["version_group"]["name"] == api_vg:
                        mach = self.api.repo.json(self.api.path("machine", tail_id(m["machine"]["url"])))
                        iid = mach["item"]["name"].replace("-", "")
                        rows.append(OrderedDict(item=iid, kind=iid[:2], number=int(iid[2:]), move=self.api_move(mv["name"])))
            rows.sort(key=lambda m: (m["kind"] == "hm", m["number"]))
            per_vg[vg] = rows
        if per_vg["black_white"] != per_vg["black_2_white_2"]:
            raise SystemExit("Black and White's TM/HM list differs from Black 2 and White 2's")
        self.machines = per_vg["black_white"]
        if len(self.machines) != 101:
            raise SystemExit(f"expected 95 TMs and 6 HMs, got {len(self.machines)}")
        self.machine_move = {m["item"]: m["move"] for m in self.machines}
        for m in self.machines:
            it = self.item_by_id.get(m["item"])
            if it:
                it["machine"] = OrderedDict(kind=m["kind"], number=m["number"], move=m["move"])

    def write_shared(self, d):
        dump(d / "types.json", OrderedDict(**header("types"), era="gen2_5", types=self.types, chart=chart("gen2_5")))
        dump(d / "moves.json", OrderedDict(**header("moves"), moves=self.moves))
        dump(d / "machines.json", OrderedDict(**header("machines"), machines=self.machines,
                                              notes="TMs are reusable from Generation V on. The same 95 TMs and 6 HMs in all four games."))
        dump(d / "abilities.json", OrderedDict(**header("abilities"), abilities=self.abilities))
        dump(d / "natures.json", OrderedDict(**header("natures"), natures=self.natures,
                                             notes="Same 25 natures as Gen 3 and 4 (checked against pokebw2's nature names)."))

    # ------------------------------------------------------------ species
    def build_species(self):
        raw = {sid: self.bw2(f"res/pokemon/{sid}/data.json") for sid in self.species_num}
        self.raw_species = raw
        bw1 = self.bw2("res/pokemon/black_white.json")["species"]
        self.species = {}
        self.raw_hidden = {}
        for vg in G.VERSION_GROUPS:
            out = []
            for sid in sorted(raw, key=self.species_num.get):
                d = dict(raw[sid])
                if vg == "black_white":
                    for k, v in bw1.get("SPECIES_" + sid.upper(), {}).items():
                        d[k] = v
                out.append(self.species_record(sid, d))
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
            self.species[vg] = out
        diffs = [a["id"] for a, b in zip(self.species["black_white"], self.species["black_2_white_2"]) if a != b]
        self.report["species differing between BW and B2W2 records"] = len(diffs)

    def species_record(self, sid, d):
        bs = {STATS[k]: v for k, v in d["base_stats"].items()}
        types = list(OrderedDict.fromkeys(const_id(t, "TYPE_") for t in d["types"]))
        abil = [a for a in OrderedDict.fromkeys(self.ability(a) for a in d["abilities"]) if a]
        gr = d["gender_ratio"]
        if isinstance(gr, int):
            female, byte = round(gr * 100 / 256 * 2) / 2 if gr not in (31, 63, 127, 191) else {31: 12.5, 63: 25.0, 127: 50.0, 191: 75.0}[gr], gr
        else:
            female, byte = GENDER[gr]
        held = OrderedDict()
        for k in ("common", "rare", "very_rare"):
            v = self.item((d.get("held_items") or {}).get(k))
            if v:
                held[k] = v
        rec = OrderedDict(
            id=sid, dex=self.species_num[sid], name=NAME_FIXES.get(sid, d["name"]), types=types,
            base_stats=OrderedDict((k, bs[k]) for k in ("hp", "atk", "def", "spa", "spd", "spe")),
            abilities=abil)
        ha = self.ability(d.get("hidden_ability"))
        self.raw_hidden[sid] = ha or abil[0]  # what slot 3 gives; the same in both version groups
        if ha and ha not in abil:  # a species with no Hidden Ability repeats a regular one in the slot
            rec["hidden_ability"] = ha
        rec.update(
            growth_rate=const_id(d["growth_rate"], "GROWTH_"), catch_rate=d["catch_rate"], base_exp=d["base_exp"],
            ev_yield={STATS[k]: v for k, v in d["ev_yields"].items() if v}, female_percent=female, gender_ratio_byte=byte,
            egg_groups=list(OrderedDict.fromkeys(const_id(g, "EGG_GROUP_").replace("none", "undiscovered").replace("ditto", "ditto")
                                                 for g in d["egg_groups"])),
            egg_cycles=d["hatch_cycles"], base_friendship=d["base_friendship"], safari_flee_rate=d.get("flee_rate", 0),
            held_items=held, evolutions=[e for e in (self.evolution(e) for e in d.get("evolutions", [])) if e])
        return rec

    def evolution(self, e):
        kind, p = e["method"][len("EVO_METHOD_"):], e.get("param")
        to = self.species_id(e["species"])
        if kind == "SHEDINJA_MADE":
            return None
        rec = OrderedDict(to=to)
        cond = {"LEVEL_FEMALE": "female", "LEVEL_MALE": "male", "LEVEL_ATK_LT_DEF": "atk_lt_def", "LEVEL_ATK_GT_DEF": "atk_gt_def",
                "LEVEL_ATK_EQ_DEF": "atk_eq_def", "LEVEL_MAGNETIC_FIELD": "magnetic_field", "LEVEL_MOSS_ROCK": "moss_rock",
                "LEVEL_ICE_ROCK": "ice_rock", "SHEDINJA": "shedinja_spare_slot_and_ball", "FRIENDSHIP_DAY": "day",
                "FRIENDSHIP_NIGHT": "night", "HELD_ITEM_DAY": "day", "HELD_ITEM_NIGHT": "night", "ITEM_MALE": "male",
                "ITEM_FEMALE": "female", "LEVEL_PERSONALITY_LOW": "personality_silcoon", "LEVEL_PERSONALITY_HIGH": "personality_cascoon"}
        if kind in ("LEVEL", "LEVEL_FEMALE", "LEVEL_MALE", "LEVEL_ATK_LT_DEF", "LEVEL_ATK_GT_DEF", "LEVEL_ATK_EQ_DEF", "SHEDINJA",
                    "LEVEL_PERSONALITY_LOW", "LEVEL_PERSONALITY_HIGH"):
            rec.update(method="level", level=p)
        elif kind in ("LEVEL_MAGNETIC_FIELD", "LEVEL_MOSS_ROCK", "LEVEL_ICE_ROCK"):
            rec["method"] = "level"
        elif kind.startswith("FRIENDSHIP"):
            rec["method"] = "friendship"
        elif kind == "TRADE":
            rec["method"] = "trade"
        elif kind == "TRADE_WITH_ITEM":
            rec.update(method="trade_item", item=self.item(p))
        elif kind == "TRADE_WITH_SPECIES":
            rec.update(method="trade", condition="trade_for_" + {"escavalier": "shelmet", "accelgor": "karrablast"}[to])
        elif kind in ("ITEM", "ITEM_MALE", "ITEM_FEMALE"):
            rec.update(method="item", item=self.item(p))
        elif kind in ("HELD_ITEM_DAY", "HELD_ITEM_NIGHT"):
            rec.update(method="level", item=self.item(p))
        elif kind == "KNOWS_MOVE":
            rec.update(method="level", condition="knows_" + self.move(p))
        elif kind == "SPECIES_IN_PARTY":
            rec.update(method="level", condition="party_" + self.species_id(p))
        elif kind == "BEAUTY":
            rec.update(method="beauty", beauty=p)
        else:
            raise SystemExit(f"unmapped evolution {e}")
        if kind in cond:
            rec["condition"] = cond[kind]
        return rec

    # ------------------------------------------------------------ learnsets
    def build_learnsets(self):
        self.learnsets = {}
        api_vg = G.VERSION_GROUPS
        api_moves = {}
        for vg, avg in api_vg.items():
            per = {}
            for sid, n in self.species_num.items():
                p = self.api.repo.json(self.api.path("pokemon", n))
                rows = defaultdict(list)
                for m in p["moves"]:
                    for v in m["version_group_details"]:
                        if v["version_group"]["name"] == avg:
                            rows[v["move_learn_method"]["name"]].append((v["level_learned_at"], self.api_move(m["move"]["name"]), v.get("order")))
                per[sid] = rows
            api_moves[vg] = per
        machine_of = {mv: it for it, mv in self.machine_move.items()}

        # Black 2 and White 2: the ROM's learnsets (pokebw2), egg moves from the line's base stage.
        b2 = OrderedDict()
        egg_of = {}
        for x in self.species["black_2_white_2"]:
            d = self.raw_species[x["id"]]["learnset"]
            egg_of[x["id"]] = [self.move(m) for m in d.get("egg_moves", [])]
        for x in self.species["black_2_white_2"]:
            d = self.raw_species[x["id"]]["learnset"]
            rec = OrderedDict(level_up=[[lv, self.move(m)] for lv, m in d.get("by_level", [])],
                              machines=sorted({t.lower() for t in d.get("by_tm", [])}, key=lambda i: (i[:2] == "hm", i)),
                              tutor=[self.move(m) for m in d.get("by_tutor", [])])
            stage = x["family"]
            for cand in self.chain(x["id"], "black_2_white_2"):
                if egg_of.get(cand):
                    stage = cand
                    break
            rec["egg"] = egg_of.get(stage, [])
            if stage != x["id"] and rec["egg"]:
                rec["egg_moves_from"] = stage
            special = [mv for lv, mv, _ in api_moves["black_2_white_2"][x["id"]].get("tutor", []) if mv not in rec["tutor"]]
            if special:
                rec["special_tutor"] = sorted(set(special), key=special.index)
            b2[x["id"]] = rec
        self.learnsets["black_2_white_2"] = b2

        # Cross-check: PokeAPI's B2W2 level-up and TM learnsets against the ROM's, to show how far PokeAPI's BW ones can be trusted.
        lv_same = tm_same = 0
        for sid, rec in b2.items():
            rows = api_moves["black_2_white_2"][sid]
            if sorted(tuple(x) for x in rec["level_up"]) == sorted((lv, mv) for lv, mv, _ in rows.get("level-up", [])):
                lv_same += 1
            if set(rec["machines"]) == {machine_of[mv] for _, mv, _ in rows.get("machine", []) if mv in machine_of}:
                tm_same += 1
        self.report["B2W2 learnsets: PokeAPI = ROM (level-up, TM/HM)"] = f"{lv_same}/{len(b2)}, {tm_same}/{len(b2)}"

        # Black and White: PokeAPI's black-white version group.
        bw = OrderedDict()
        for x in self.species["black_white"]:
            rows = api_moves["black_white"][x["id"]]
            lvl = sorted(((lv, mv, o or 0) for lv, mv, o in rows.get("level-up", [])), key=lambda t: (t[0], t[2]))
            rec = OrderedDict(level_up=[[lv, mv] for lv, mv, _ in lvl],
                              machines=sorted({machine_of[mv] for _, mv, _ in rows.get("machine", []) if mv in machine_of},
                                              key=lambda i: (i[:2] == "hm", i)),
                              tutor=[])
            rec["egg"] = sorted({mv for _, mv, _ in rows.get("egg", [])}, key=lambda m: self.move_num[m])
            stage = x["id"]
            if not rec["egg"]:
                for cand in self.chain(x["id"], "black_white"):
                    eggs = sorted({mv for _, mv, _ in api_moves["black_white"][cand].get("egg", [])}, key=lambda m: self.move_num[m])
                    if eggs:
                        rec["egg"], stage = eggs, cand
                        break
            if stage != x["id"] and rec["egg"]:
                rec["egg_moves_from"] = stage
            special = sorted({mv for _, mv, _ in rows.get("tutor", [])}, key=lambda m: self.move_num[m])
            if special:
                rec["special_tutor"] = special
            bw[x["id"]] = rec
        self.learnsets["black_white"] = bw

    def chain(self, sid, vg):
        """sid's pre-evolutions, root first."""
        by = {x["id"]: x for x in self.species[vg]}
        out = []
        s = by[sid]["evolves_from"]
        while s:
            out.insert(0, s)
            s = by[s]["evolves_from"]
        return out

    def default_moves(self, vg, sid, level):
        """Gen 5's default trainer moveset: the last four level-up moves learned by ``level``."""
        known = []
        for lv, mv in self.learnsets[vg][sid]["level_up"]:
            if lv <= level and mv not in known:
                known.append(mv)
        return known[-4:]

    # ------------------------------------------------------------ places and wild tables
    def build_places(self, game):
        vg = C.GAMES[game]["vg"]
        version = C.GAMES[game]["version"]
        region = self.api.repo.json(self.api.path("region", 5))
        loc_id = {l["name"]: tail_id(l["url"]) for l in region["locations"]}
        locations, encounters, specials_raw = [], [], []
        used = set()
        for i, (pid, name, kind, api_locs, requires, postgame) in enumerate(C.PLACES[vg]):
            areas, enc_areas = [], []
            for al in api_locs:
                used.add(al)
                loc = self.api.repo.json(self.api.path("location", loc_id[al]))
                for a in sorted(loc["areas"], key=lambda a: tail_id(a["url"])):
                    la = self.api.repo.json(self.api.path("location-area", tail_id(a["url"])))
                    aid = self.area_id(a["name"])
                    tables, specials = self.area_tables(la, version, pid, aid)
                    specials_raw += specials
                    if tables:
                        encounters.append(OrderedDict(area=aid, location=pid, variant="default", requires=[], methods=tables))
                        enc_areas.append(aid)
                    here = any(vd["version"]["name"] == version for pe in la["pokemon_encounters"] for vd in pe["version_details"])
                    if here or len(loc["areas"]) == 1:  # a map only the other games use (BW's Victory Road floors in B2W2) is left out
                        areas.append(OrderedDict(id=aid, name=C.AREA_NAMES.get(a["name"], self.area_name(name, a["name"], al)),
                                                 map=a["name"], has_wild_encounters=bool(tables)))
            locations.append(OrderedDict(id=pid, name=name, region="unova" if kind != "event" else "event", kind=kind,
                                         requires=list(requires), postgame=postgame, encounter_areas=enc_areas, areas=areas))
        # Every Unova place with wild Pokémon in this game is placed.
        for l in region["locations"]:
            if l["name"] in used:
                continue
            loc = self.api.repo.json(self.api.path("location", tail_id(l["url"])))
            for a in loc["areas"]:
                la = self.api.repo.json(self.api.path("location-area", tail_id(a["url"])))
                if any(vd["version"]["name"] == version for pe in la["pokemon_encounters"] for vd in pe["version_details"]):
                    raise SystemExit(f"{game}: PokeAPI place {l['name']} ({a['name']}) has Pokémon but is not in gen5_curated.PLACES")
        for after, pid, name, kind, games in C.EXTRA_PLACES.get(vg, []):
            if games and game not in games:
                continue
            i = next(n for n, l in enumerate(locations) if l["id"] == after)
            locations.insert(i + 1, OrderedDict(id=pid, name=name, region="unova", kind=kind, requires=list(locations[i]["requires"]),
                                                postgame=locations[i]["postgame"], encounter_areas=[], areas=[]))
        return locations, encounters, specials_raw

    def area_id(self, api_area):
        s = api_area.removeprefix("unova-").removesuffix("-area").replace("-", "_")
        return s

    def area_name(self, place, api_area, api_loc):
        rest = api_area.removeprefix(api_loc).strip("-")
        if rest in ("", "area"):
            return place
        m = re.fullmatch(r"unknown-area-(\d+)", rest)
        if m:
            return f"{place} (area {m.group(1)})"
        return f"{place} {rest.replace('-', ' ').title().replace('B1F', 'B1F')}".replace(" Hidden Grotto", ", Hidden Grotto")

    def area_tables(self, la, version, pid, aid):
        """The wild tables of one PokeAPI area for one version, and its gifts, statics and trades."""
        by_method = defaultdict(list)
        specials = []
        for pe in la["pokemon_encounters"]:
            sp = pe["pokemon"]["name"]
            for vd in pe["version_details"]:
                if vd["version"]["name"] != version:
                    continue
                for e in vd["encounter_details"]:
                    m = e["method"]["name"]
                    conds = [c["name"] for c in e["condition_values"]]
                    if m in METHODS:
                        seasons = [c.removeprefix("season-") for c in conds if c.startswith("season-")]
                        other = [c for c in conds if not c.startswith("season-")]
                        if other:
                            raise SystemExit(f"{aid}: unhandled condition {other}")
                        by_method[METHODS[m]].append({"species": self.api_species(sp), "rate": e["chance"], "min_level": e["min_level"],
                                                       "max_level": e["max_level"], "seasons": seasons or SEASONS})
                    elif m in ("gift", "gift-egg", "static", "npc-trade", "hidden-grotto"):
                        specials.append({"method": m, "species": sp, "level": e["min_level"], "conds": conds, "area": la["name"],
                                         "location": pid, "area_id": aid})
                    else:
                        raise SystemExit(f"{aid}: unhandled method {m}")
        tables = []
        for method in METHOD_ORDER:
            rows = by_method.get(method)
            if not rows:
                continue
            per_season = OrderedDict((s, aggregate([r for r in rows if s in r["seasons"]])) for s in SEASONS)
            distinct = []
            for s, t in per_season.items():
                if t not in [d[1] for d in distinct]:
                    distinct.append((s, t))
            if len(distinct) == 1:
                groups = [([], distinct[0][1])]
            else:
                groups = [([f"season:{s}"], t) for s, t in per_season.items()]
            for conds, t in groups:
                if not t:  # no table that season (Icirrus's grass is under snow in winter)
                    continue
                total = sum(x["rate"] for x in t)
                rec = OrderedDict(method=method)
                if conds:
                    rec["conditions"] = conds
                rec["requires"] = list(self.method_requires[method])
                rec["encounter_rate"] = None
                rec["species"] = t
                if total != 100:
                    rec["approximate"] = True
                    rec["notes"] = f"PokeAPI's slots for this table add up to {total}%; the rates are scaled to 100."
                    for x, share in zip(t, apportion([x["rate"] for x in t], 100)):
                        x["rate"] = share
                    self.report.setdefault("tables scaled to 100", []).append(f"{aid} {method} {' '.join(conds)} ({total})")
                if method in METHOD_NOTES:
                    rec["notes"] = (rec.get("notes", "") + " " + METHOD_NOTES[method]).strip()
                del rec["encounter_rate"]
                tables.append(rec)
        return tables, specials

    method_requires = {"land": [], "dark_grass": [], "rustling_grass": [], "dust_cloud": [], "shadows": [],
                       "surf": ["field_move:surf"], "rippling_water": ["field_move:surf"],
                       "super_rod": ["item:super_rod"], "fishing_bubbles": ["item:super_rod"]}

    # ------------------------------------------------------------ specials
    def build_specials(self, game, raw, locations):
        vg = C.GAMES[game]["vg"]
        cur = C.SPECIAL[vg]
        loc_req = {l["id"]: l["requires"] for l in locations}
        out = OrderedDict()
        trades = {}
        if vg == "black_2_white_2":
            for f in G.listdir(self.r, "res/field/trades"):
                if f.endswith(".json") and "schema" not in f:
                    trades.setdefault(f[:-5], self.bw2(f"res/field/trades/{f}"))
        for s in raw:
            m = s["method"]
            if m == "hidden-grotto":
                continue
            sid = self.api_species(s["species"])
            if m == "npc-trade":
                self.trade(game, vg, s, sid, out, trades, loc_req)
                continue
            key3 = (m, s["species"], s["area"])
            if key3 in cur:
                spec = cur[key3]
            elif (m, s["species"]) in cur:
                spec = cur[(m, s["species"])]
            elif (m, sid) in cur:
                spec = cur[(m, sid)]
            else:
                spec = self.alias(cur, m, sid)
            if spec is None:
                continue
            xid, name, req, opts = spec
            rec = out.get(xid)
            if rec is None:
                typ = opts.get("type") or {"gift": "gift", "gift-egg": "egg", "static": "static"}[m]
                rec = OrderedDict(id=xid, type=typ, name=name, location=s["location"], area=s["area_id"], species=sid, level=s["level"])
                if opts.get("choice_group"):
                    rec["choice_group"] = opts["choice_group"]
                rec["requires"] = sorted(set(loc_req.get(s["location"], []) + list(req)))
                for k in ("legendary", "event_only", "uncatchable"):
                    if opts.get(k):
                        rec[k] = True
                if opts.get("key_version", game) != game:  # the other version's Key System key: Unova Link only
                    rec["event_only"] = True
                    rec["requires"] = sorted(set(rec["requires"] + ["flag:event"]))
                rec["notes"] = opts.get("notes", "")
                rec["source"] = {"pokeapi": f"location-area {s['area']} ({m})"}
                out[xid] = rec
            elif sid != rec.get("species") and sid not in rec.get("species_options", []):
                opts_l = rec.pop("species_options", None) or [rec.pop("species")]
                rec["species_options"] = opts_l + [sid]
                rec.move_to_end("species_options", last=False)
                for k in ("level", "choice_group", "requires", "legendary", "event_only", "notes", "source"):
                    if k in rec:
                        rec.move_to_end(k)
        # Reorder the keys: species or species_options right after area.
        fixed = []
        for rec in out.values():
            r2 = OrderedDict()
            for k in ("id", "type", "name", "location", "area", "species", "species_options"):
                if k in rec:
                    r2[k] = rec[k]
            for k, v in rec.items():
                if k not in r2:
                    r2[k] = v
            fixed.append(r2)
        for games, xid, name, typ, sp, lvl, loc, req, opts in C.EXTRA_SPECIALS:
            if game not in games:
                continue
            rec = OrderedDict(id=xid, type=typ, name=name, location=loc, species=sp, level=lvl, requires=list(req))
            if typ == "roamer":
                rec["roam_locations"] = opts["roam"]
                rec["roam_areas"] = opts["roam"]
            if opts.get("legendary"):
                rec["legendary"] = True
            rec["notes"] = opts["notes"]
            rec["source"] = {"curated": "gen5_curated.EXTRA_SPECIALS"}
            fixed.append(rec)
        if vg == "black_2_white_2":
            fixed += self.grottoes(game, loc_req)
        order = {l["id"]: i for i, l in enumerate(locations)}
        fixed.sort(key=lambda r: order.get(r.get("location"), 10 ** 6))
        return fixed

    # One curated entry covers a whole choice: the other starters and monkeys share the first one's.
    CHOICES = {"tepig": "snivy", "oshawott": "snivy", "pansear": "pansage", "panpour": "pansage"}

    def alias(self, cur, m, sid):
        if (m, self.CHOICES.get(sid)) in cur:
            return cur[(m, self.CHOICES[sid])]
        for (mm, sp, *rest), v in cur.items():
            if mm == m and sp == sid and not rest:
                return v
        raise SystemExit(f"PokeAPI {m} {sid} has no entry in gen5_curated.SPECIAL")

    def trade(self, game, vg, s, sid, out, trades, loc_req):
        wanted = next((c.removeprefix("trade-") for c in s["conds"] if c.startswith("trade-")), None)
        xid = f"trade_{sid}"
        if xid in out:
            return
        gates = (C.TRADE_GATES_B2 if vg == "black_2_white_2" else C.TRADE_GATES_BW).get(sid)
        if gates is None:
            raise SystemExit(f"{game}: trade for {sid} has no gate in gen5_curated")
        rec = OrderedDict(id=xid, type="trade", name=f"Trade for {self.species_name(sid)}", location=s["location"], area=s["area_id"],
                          species=sid, level=s["level"], requested_species=self.api_species(wanted) if wanted else None)
        t = trades.get(sid)
        if t and vg == "black_2_white_2":
            if self.species_id(t["wanted_species"]) != rec["requested_species"]:
                raise SystemExit(f"{game}: trade {sid}: PokeAPI asks for {wanted}, the ROM for {t['wanted_species']}")
            raw = self.raw_species[sid]
            abil = [self.ability(a) for a in raw["abilities"]]
            rec.update(nickname=t["nickname"], ot_name=t["trainer_name"], ot_id=t["trainer_id"] & 0xFFFF,
                       held_item=self.item(t.get("held_item")),
                       ivs=OrderedDict((STATS[k], v) for k, v in t["ivs"].items()),
                       ability=(abil + [None, None])[t["ability_slot"]] or abil[0] if t["ability_slot"] < 2 else self.ability(raw.get("hidden_ability")),
                       nature=const_id(t["nature"], "NATURE_"))
            if t["level"] != s["level"]:
                raise SystemExit(f"{game}: trade {sid}: PokeAPI level {s['level']}, ROM {t['level']}")
        rec["requires"] = sorted(set(loc_req.get(s["location"], []) + gates))
        rec["notes"] = "Season: summer only." if "season-summer" in s["conds"] else ""
        rec["source"] = {"pokeapi": f"location-area {s['area']} (npc-trade)"} | ({"pokebw2": f"res/field/trades/{sid}.json"} if t and vg == "black_2_white_2" else {})
        out[xid] = rec

    def grottoes(self, game, loc_req):
        version = {"black_2": "black2", "white_2": "white2"}[game]
        out = []
        for f in G.listdir(self.r, "res/field/hidden_hollows"):
            if not f.endswith(".json") or "schema" in f:
                continue
            name = f[:-5]
            place = C.GROTTO_PLACES.get(name)
            if place is None:
                raise SystemExit(f"Hidden Grotto {name} has no place in gen5_curated.GROTTO_PLACES")
            d = self.bw2(f"res/field/hidden_hollows/{f}")
            species, lo, hi = [], 100, 0
            for grp in d["pokemon"][version]:
                for sp, a, b in zip(grp["species"], grp["min_level"], grp["max_level"]):
                    if sp == "SPECIES_NONE":
                        continue
                    sid = self.species_id(sp)
                    if sid not in species:
                        species.append(sid)
                    lo, hi = min(lo, a), max(hi, b)
            rec = OrderedDict(id=f"grotto_{name}", type="hidden_grotto", name="Hidden Grotto" + (" (second)" if name.endswith("_b") else ""),
                              location=place, area=None, species_options=species, level=lo,
                              requires=list(loc_req.get(place, [])),
                              notes=(f"Lv{lo}-{hi}, with its Hidden Ability. One Pokémon or item at a time; once taken, the grotto refills "
                                     "with a 5% chance every 256 steps (Bulbapedia, Hidden Grotto), so treat it as one encounter. "
                                     "Gender and form follow the grotto's table."),
                              source={"pokebw2": f"res/field/hidden_hollows/{f}"})
            out.append(rec)
        return out

    def species_name(self, sid):
        return self.species["black_white"][self.species_num[sid] - 1]["name"]

    # ------------------------------------------------------------ bosses
    def load_trainer_sources(self):
        self.leagues = {vg: OrderedDict() for vg in G.VERSION_GROUPS}
        for vg, name in (("black_white", "bw"), ("black_2_white_2", "b2w2")):
            for sec, title, party in G.league(self.nz, name):
                self.leagues[vg].setdefault(sec, (title, party))  # bw.txt lists c2 twice, identically
        self.boss_stems = set()
        self.b2_trainers = OrderedDict()
        for f in G.listdir(self.r, "res/trainers/data"):
            if f.endswith(".json") and "schema" not in f and f != "message_order.json":
                self.b2_trainers[f[:-5]] = self.bw2(f"res/trainers/data/{f}")
        self.black_trainers = G.black_trainers(self.blk)

    def nz_species(self, name):
        return self.api_species(name)

    def nz_variants(self, vg, sec):
        title, party = self.leagues[vg][sec]
        tags = {p["starter"] for p in party if p["starter"]}
        if not tags:
            return [(None, party)]
        return [(C.STARTER_TYPE[t], [p for p in party if not p["starter"] or p["starter"] == t]) for t in ("grass", "fire", "water")]

    def match_bw(self, party):
        want = Counter((self.nz_species(p["species"]), p["level"]) for p in party)
        hits = []
        for t in self.black_trainers:
            got = Counter((self.species_by_num.get(m["species"]), m["level"]) for m in t["party"])
            if got == want:
                hits.append(t)
        if hits:
            return hits
        # nuzlocke.data is sometimes a level off (Cheren's second team) or a stage behind (Bianca's Munna in
        # Driftveil is a Musharna): the same families, each within one level.
        fam = {x["id"]: x["family"] for x in self.species["black_white"]}
        key = lambda pair: (fam.get(pair[0], pair[0]), pair[1])
        want_sp = sorted(want.elements(), key=key)
        for t in self.black_trainers:
            got_sp = sorted(((self.species_by_num.get(m["species"]), m["level"]) for m in t["party"]), key=key)
            if [fam.get(s) for s, _ in got_sp] == [fam.get(s) for s, _ in want_sp] and all(abs(a[1] - b[1]) <= 1 for a, b in zip(got_sp, want_sp)):
                hits.append(t)
                self.report.setdefault("Black and White bosses nuzlocke.data gives a level or a stage off (the ROM's are used)", []).append(
                    f"trainer {t['index']}: nz {want_sp}, ROM {got_sp}")
        return hits

    def match_b2(self, party, prefixes, challenge=False):
        want = Counter((self.nz_species(p["species"]), p["level"]) for p in party)
        want_sp = Counter(self.nz_species(p["species"]) for p in party)
        cands = [(k, t) for k, t in self.b2_trainers.items() if any(k == p or k.startswith(p + "_") for p in prefixes)]
        single, pair = [], []
        for k, t in cands:
            got = Counter((self.species_id(m["species"]), m["level"]) for m in t["party"])
            got_sp = Counter(self.species_id(m["species"]) for m in t["party"])
            if (got_sp == want_sp) if challenge else (got == want):
                single.append([(k, t)])
        if single:
            return single
        for i, (k1, t1) in enumerate(cands):
            for k2, t2 in cands[i + 1:]:
                got = Counter((self.species_id(m["species"]), m["level"]) for m in t1["party"] + t2["party"])
                if got == want:
                    pair.append([(k1, t1), (k2, t2)])
        return pair

    def b2_pids(self, vg, stem, t):
        """Each party member's personality value, as TrainerUtil_LoadParty computes it (see ``gen5_field``)."""
        const = "TRAINER_" + stem.upper()
        party = [{"species_num": self.species_num[self.species_id(m["species"])], "level": m["level"],
                  "difficulty": m.get("difficulty", 0), "gender_ability": (m.get("gender", 0) & 0xF) | ((m.get("ability", 0) & 0xF) << 4)}
                 for m in t["party"]]
        ratios = {n: self.species[vg][n - 1]["gender_ratio_byte"] for n in {m["species_num"] for m in party}}
        return F.trainer_party_pids(self.field_b2.trainer_nums[const], self.field_b2.class_nums[t["class"]],
                                    self.field_b2.class_sex[t["class"]] == 1, party, ratios)

    def members_b2(self, vg, stem, t):
        """A trainer record's party with the natures (and the sex a two-sex species rolls) the personality values give."""
        out = []
        for m, pid in zip(t["party"], self.b2_pids(vg, stem, t)):
            rec = self.party_member_b2(vg, m)
            rec["nature"] = F.nature_of(pid, self.natures_by_num)
            ratio = self.species[vg][self.species_num[rec["species"]] - 1]["gender_ratio_byte"]
            rec["gender"] = F.gender_of(pid, ratio)
            out.append(rec)
        return out

    def party_member_b2(self, vg, m):
        sid = self.species_id(m["species"])
        moves = [self.move(x) for x in m.get("moves", []) if x != "MOVE_NONE"]
        rec = OrderedDict(species=sid, level=m["level"])
        rec["moves"] = moves or self.default_moves(vg, sid, m["level"])
        rec["moves_custom"] = bool(moves)
        rec["iv"] = m.get("difficulty", 0) * 31 // 255
        rec["ability"] = self.slot_ability(vg, sid, m.get("ability", 0))
        rec["gender"] = self.gender(vg, sid, m.get("gender", 0))
        rec["nature"] = None
        item = self.item(m.get("item"))
        if item:
            rec["held_item"] = item
        return rec

    def party_member_bw(self, m, nz):
        vg = "black_white"
        sid = self.species_by_num[m["species"]]
        moves = [self.move_by_num[x] for x in m.get("moves", [])]
        rec = OrderedDict(species=sid, level=m["level"])
        rec["moves"] = moves or self.default_moves(vg, sid, m["level"])
        rec["moves_custom"] = bool(moves)
        rec["iv"] = m["iv"]
        ab = self.slot_ability(vg, sid, m["ability"])
        if ab is None and nz and nz.get("ability"):
            cand = nz["ability"].replace("-", "_")
            if cand in self.species_abilities(vg, sid):
                ab = cand
        rec["ability"] = ab
        rec["gender"] = self.gender(vg, sid, m["gender"])
        rec["nature"] = None
        if m.get("item"):
            rec["held_item"] = self.item_by_num[m["item"]]
        return rec

    def species_abilities(self, vg, sid):
        x = self.species[vg][self.species_num[sid] - 1]
        return x["abilities"] + ([x["hidden_ability"]] if x.get("hidden_ability") else [])

    def slot_ability(self, vg, sid, slot):
        x = self.species[vg][self.species_num[sid] - 1]
        if slot == 3:
            return x.get("hidden_ability") or self.raw_hidden[sid]
        if slot in (1, 2):
            ab = x["abilities"]
            return ab[min(slot - 1, len(ab) - 1)]
        return x["abilities"][0] if len(x["abilities"]) == 1 else None

    def gender(self, vg, sid, g):
        x = self.species[vg][self.species_num[sid] - 1]
        if x["female_percent"] is None:
            return None
        if x["female_percent"] == 0:
            return "male"
        if x["female_percent"] == 100:
            return "female"
        return {1: "male", 2: "female"}.get(g)

    def nz_member(self, vg, p):
        sid = self.nz_species(p["species"])
        rec = OrderedDict(species=sid, level=p["level"], moves=[self.api_move(m) for m in p["moves"]] or self.default_moves(vg, sid, p["level"]),
                          moves_custom=bool(p["moves"]), iv=None, ability=(p["ability"] or "").replace("-", "_") or None, gender=None, nature=None)
        if p.get("item"):
            rec["held_item"] = p["item"].replace("-", "_")
        return rec

    def build_bosses(self, game, locations):
        vg = C.GAMES[game]["vg"]
        black_first = game in ("black", "black_2")
        trainers, bosses = OrderedDict(), []
        diffs = []
        for bid, name, kind, place, nz_ids, opts in C.BOSSES[vg]:
            sec = nz_ids[0] if len(nz_ids) == 1 or black_first else nz_ids[1]
            variants = []
            for starter, party in self.nz_variants(vg, sec):
                if vg == "black_white":
                    hits = self.match_bw(party)
                    if not hits:
                        raise SystemExit(f"{game}: {bid} ({sec}, {starter}) has no matching trainer in Black's archive")
                    t = hits[0]
                    tid = f"trainer_{t['index']}"
                    members = [self.party_member_bw(m, next((p for p in party if self.nz_species(p["species"]) == self.species_by_num[m["species"]]), None))
                               for m in t["party"]]
                    for m, p in zip(sorted(members, key=lambda m: m["species"]), sorted(party, key=lambda p: self.nz_species(p["species"]))):
                        nzm = [self.api_move(x) for x in p["moves"]]
                        if m["moves_custom"] and nzm and sorted(nzm) != sorted(m["moves"]):
                            diffs.append(f"{bid} {m['species']}: ROM {m['moves']}, nuzlocke.app {nzm}")
                    double, items = t["double"], [self.item_by_num[i] for i in t["items"]]
                    source = {"pokeblack": f"files/a/0/9/3 #{t['index']}", "nuzlocke_data": f"leagues/bw.txt --{sec}"}
                elif opts.get("nz_only"):
                    # Not in the trainer files (the Pokémon World Tournament keeps its own): nuzlocke.data's team,
                    # whose species and levels match Bulbapedia's.
                    tid = f"{bid}_{starter}"
                    members = [self.nz_member(vg, p) for p in party]
                    double, items = False, []
                    source = {"nuzlocke_data": f"leagues/b2w2.txt --{sec}", "bulbapedia": opts["nz_only"]}
                else:
                    hits = self.match_b2(party, opts.get("trainers", []))
                    if not hits:
                        raise SystemExit(f"{game}: {bid} ({sec}, {starter}) has no matching trainer in pokebw2 among {opts.get('trainers')}")
                    group = hits[0]
                    tid = "_and_".join(k for k, _ in group)
                    members = [m for k, t in group for m in self.members_b2(vg, k, t)]
                    self.boss_stems.update(k for k, _ in group)
                    double = any(t["battle_style"] != "BTL_STYLE_SINGLE" for _, t in group) or len(group) > 1
                    items = [self.item(i) for _, t in group for i in t.get("items", []) if self.item(i)]
                    source = {"pokebw2": ", ".join(f"res/trainers/data/{k}.json" for k, _ in group), "nuzlocke_data": f"leagues/b2w2.txt --{sec}"}
                if tid not in trainers:
                    trainers[tid] = OrderedDict(
                        id=tid, name=name.split(" (")[0] if not opts.get("names") else opts["names"][game],
                        class_id=kind, class_name=CLASS_NAME[kind], location=place, area=None, double_battle=double, is_boss=True,
                        items=items, max_level=max(m["level"] for m in members), party=members, source=source)
                variants.append(OrderedDict(player_starter=starter, trainer=tid, max_level=trainers[tid]["max_level"],
                                            party_size=len(members)))
            nm = opts.get("names", {}).get(game, name)
            rec = OrderedDict(id=bid, name=nm, kind=kind, location=place, area=None)
            if opts.get("badge"):
                rec["badge"] = opts["badge"]
                rec["gym"] = place
            for k in ("optional", "postgame", "rematch"):
                if opts.get(k):
                    rec[k] = True
            rec["nzsav"] = sec
            rec["level_cap"] = max(v["max_level"] for v in variants)
            rec["variants"] = variants
            if opts.get("notes"):
                rec["notes"] = opts["notes"]
            bosses.append(rec)
        self.report[f"{game}: boss moves differing ROM vs nuzlocke.app"] = len(diffs)
        if diffs:
            self.report[f"{game}: boss move differences"] = diffs
        return list(trainers.values()), bosses

    def challenge(self, game, trainers, bosses):
        """Challenge Mode (Black 2 and White 2): the leaders', Elite Four's and Champion's Challenge teams.

        The team is the ROM's Challenge record (``<leader>_2``: an extra Pokémon and held items);
        the levels and moves are nuzlocke.app's Challenge sections, which include the level boost
        Challenge Mode applies when the battle starts. The build checks that both name the same
        species. Other trainers' boosts are not in the data: their Normal teams stay, with a note."""
        vg = "black_2_white_2"
        by_boss = {b[0]: b for b in C.BOSSES[vg]}
        tr = {t["id"]: json.loads(json.dumps(t)) for t in trainers}
        out_bosses = json.loads(json.dumps(bosses))
        offsets = {}
        for b in out_bosses:
            opts = by_boss[b["id"]][5]
            sec = opts.get("challenge")
            if not sec:
                b["notes"] = ((b.get("notes") or "") + " Challenge Mode raises this team's levels too; the data has only its Normal Mode team.").strip()
                continue
            title, party = self.leagues[vg][sec]
            # The Challenge record is another record of the same trainer (`_2` for a leader, `_3` for the Elite
            # Four and Iris, whose `_2` is the rematch) with the same species, a few levels under the boosted ones.
            normal = b["variants"][0]["trainer"]
            top = max(p["level"] for p in party)
            hits = [h for h in self.match_b2(party, opts["trainers"], challenge=True)
                    if h[0][0] != normal and 0 <= top - max(m["level"] for m in h[0][1]["party"]) <= 6]
            if len(hits) != 1:
                raise SystemExit(f"{game}: Challenge {b['id']} ({sec}) matches {len(hits)} records")
            (k, rom), = hits[0]
            members = [self.nz_member(vg, p) for p in party]
            rom_by = defaultdict(list)
            for m, pid in zip(rom["party"], self.b2_pids(vg, k, rom)):
                rom_by[self.species_id(m["species"])].append((m, pid))
            for m in members:
                r, pid = rom_by[m["species"]].pop(0)
                # The personality value is drawn from the record's own level, before Challenge Mode raises it.
                m["nature"] = F.nature_of(pid, self.natures_by_num)
                offsets.setdefault(b["id"], set()).add(m["level"] - r["level"])
                m["iv"] = r.get("difficulty", 0) * 31 // 255
                ab = self.slot_ability(vg, m["species"], r.get("ability", 0))
                if ab:
                    m["ability"] = ab
                m["gender"] = F.gender_of(pid, self.species[vg][self.species_num[m["species"]] - 1]["gender_ratio_byte"])
                item = self.item(r.get("item"))
                if item:
                    m["held_item"] = item
                elif "held_item" in m:
                    del m["held_item"]
            tid = b["variants"][0]["trainer"]
            t = tr[tid]
            t.update(party=members, max_level=max(m["level"] for m in members),
                     items=[self.item(i) for i in rom.get("items", []) if self.item(i)],
                     source={"pokebw2": f"res/trainers/data/{k}.json", "nuzlocke_data": f"leagues/b2w2.txt --{sec}"})
            t["notes"] = "Challenge Mode team: the ROM's Challenge record, at the levels Challenge Mode gives it."
            for v in b["variants"]:
                v["max_level"], v["party_size"] = t["max_level"], len(members)
            b["level_cap"] = t["max_level"]
            b["nzsav"] = sec
        self.report[f"{game} Challenge: level boost over the ROM record, by boss"] = {k: sorted(v) for k, v in offsets.items()}
        return list(tr.values()), out_bosses

    # ------------------------------------------------------------ every trainer, item and tutor (Black 2 and White 2)
    def field_place(self, vg, game, locations, name, dropped):
        """The place id a zone's place name stands for, or None (and the drop is counted) when it has none in this game."""
        known = {l["name"]: l["id"] for l in locations}
        ids = {l["id"] for l in locations}
        fold = C.FIELD_PLACES.get(vg, {})
        if name in fold:
            pid = fold[name]
            if pid in ids:
                return pid
            dropped[name] += 1
            return None
        if name in known:
            return known[name]
        raise SystemExit(f"{game}: zone place {name!r} has no place in gen5_curated.PLACES, EXTRA_PLACES or FIELD_PLACES")

    def hint_of(self, label):
        """A readable hint from a script label (``Route4_14_Npc_AttackStatAdvice`` → "Attack stat advice")."""
        tail = re.sub(r"^.*?_(Npc|Trigger|Init|Event|Bg)_", "", label)
        words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", tail).strip().lower()
        return words[:1].upper() + words[1:]

    def field_b2_data(self, game, locations):
        vg = C.GAMES[game]["vg"]
        f = self.field_b2
        loc_req = {l["id"]: l["requires"] for l in locations}
        item_ids = {i["id"]: i for i in self.items}
        dropped = Counter()
        place = lambda zone: self.field_place(vg, game, locations, f.place_name(zone), dropped)  # noqa: E731
        # trainers
        trainers, seen = [], set()
        skipped = Counter()
        for zone, const in f.npc_trainers() + f.script_trainers():
            stem = f.trainer_file(const)
            if stem in seen:
                continue
            seen.add(stem)
            pid = place(zone)
            if pid is None:
                continue
            if stem in self.boss_stems:
                continue
            t = f.trainer(const)
            if t["class"].startswith(C.BOSS_CLASS_PREFIXES):
                skipped["boss-class records (rematches and story battles)"] += 1
                continue
            if not t["party"]:
                skipped["no party"] += 1
                continue
            members = self.members_b2(vg, stem, t)
            rec = OrderedDict(id=stem, name=t["name"], class_id=t["class"].removeprefix("TRAINER_CLASS_").lower(),
                              class_name=f.class_name(t["class"]), location=pid, area=None,
                              double_battle=t["battle_style"] != "BTL_STYLE_SINGLE", is_boss=False,
                              items=[self.item(i) for i in t.get("items", []) if self.item(i)],
                              max_level=max(m["level"] for m in members), party=members,
                              source={"pokebw2": f"res/trainers/data/{stem}.json", "zone": f"res/field/events/{zone}.json"})
            trainers.append(rec)
        # item placements
        out, taken = [], set()
        key_items = {k[0] for k in C.KEY_GIFTS[vg]}

        def add(item, qty, method, zone, source, **extra):
            pid = place(zone)
            if pid is None:
                return
            if item not in item_ids:
                skipped[f"{method}: item {item!r} not in the item list"] += 1
                return
            rec = OrderedDict(item=item, quantity=qty, method=method, location=pid, area=None, requires=list(loc_req[pid]))
            rec.update(extra)
            rec["source"] = source
            out.append(rec)

        placed_balls = set()
        for zone, label, item, qty in f.balls():
            # A ball's script label names it; the same label in two zones of one place (Route 4's TM28) is one ball.
            if (place(zone), label) in placed_balls:
                continue
            placed_balls.add((place(zone), label))
            add(item, qty, "item_ball", zone, {"pokebw2": f"res/field/events/{zone}.json {label}"})
        for zone, label, item, qty, xy in f.hidden_items():
            add(item, qty, "hidden", zone, {"pokebw2": f"res/field/events/{zone}.json {label}"}, **({"coords": xy} if xy else {}))
        for zone, entry, item, qty in f.gifts():
            pid = place(zone)
            if pid is None or item in key_items or item in C.GIFT_IGNORED or (item, pid) in taken:
                continue
            taken.add((item, pid))
            add(item, qty, "gift", zone, {"pokebw2": f"res/field/scripts/{f.zones[zone]['scripts'].removeprefix('SCRIPTS_').lower()}.s {entry}"},
                hint=self.hint_of(entry))
        # marts
        shops = json.loads(self.r.read_text("res/field/shops/shops.json"))
        tiers = shops["badge_marts"]
        stocked = set()
        for zone, sid, kind in f.shops():
            pid = place(zone)
            if pid is None or sid in (253, 254):
                continue
            if sid == 255:
                listing = [(c, f"Stock grows with your badges (tier {n + 1} of {len(tiers)})") for n, tier in enumerate(tiers) for c in tier
                           if not any(c in earlier for earlier in tiers[:n])]
            else:
                listing = [(c, None) for c in shops["marts"][sid]]
            for const, hint in listing:
                item = self.item(const)
                if (item, pid) in stocked or item not in item_ids:
                    continue
                stocked.add((item, pid))
                price = item_ids[item].get("price")
                extra = {"hint": hint} if hint else {}
                add(item, None, "mart", zone, {"pokebw2": f"res/field/shops/shops.json {'badge_marts' if sid == 255 else f'marts[{sid}]'}"},
                    price=price, **extra)
        order = {l["id"]: n for n, l in enumerate(locations)}
        out.sort(key=lambda r: order[r["location"]])
        self.report[f"{game}: zone places dropped (records)"] = dict(dropped)
        self.report[f"{game}: trainers left out"] = dict(skipped)
        return trainers, out

    def tutors(self, game, locations):
        vg = C.GAMES[game]["vg"]
        loc_req = {l["id"]: l["requires"] for l in locations}
        learnable = {m for ls in self.learnsets[vg].values() for m in ls.get("tutor", []) + ls.get("special_tutor", [])}
        out = []
        src = {"bulbapedia": "Move Tutor, " + ("Black 2 and White 2" if vg == "black_2_white_2" else "Black and White")}
        for move, pid, req, notes in C.FREE_TUTORS[vg]:
            if move not in self.move_num or pid not in loc_req:
                raise SystemExit(f"{game}: tutor {move} at {pid}")
            out.append(OrderedDict(move=move, one_time=False, location=pid, area=None, requires=sorted(set(loc_req[pid] + req)), notes=notes,
                                   source=src))
        if vg == "black_2_white_2":
            for pid, (color, moves) in C.SHARD_TUTORS_B2.items():
                for move, n in moves:
                    if move not in learnable:
                        self.warn(f"{game}: shard tutor move {move} is on no species' tutor list")
                    out.append(OrderedDict(move=move, one_time=False, location=pid, area=None, requires=list(loc_req[pid]),
                                           cost={"shards": {color: n}}, notes=f"{n} {color.title()} Shards.", source=src))
        return out

    # ------------------------------------------------------------ items
    def item_locations(self, game, locations):
        vg = C.GAMES[game]["vg"]
        loc_req = {l["id"]: l["requires"] for l in locations}
        out = []
        for item, place, req, hint in C.KEY_GIFTS[vg]:
            if item == "light_stone" and game != "white_2" or item == "dark_stone" and game != "black_2":
                continue
            if place not in loc_req:
                raise SystemExit(f"{game}: {item} given at unknown place {place}")
            out.append(OrderedDict(item=item, quantity=1, method="gift", location=place, area=None,
                                   requires=sorted(set(loc_req[place] + req)), hint=hint, source={"curated": "gen5_curated.KEY_GIFTS (Bulbapedia)"}))
        return out

    # ------------------------------------------------------------ timeline
    def timeline(self, vg, locations, bosses):
        after = AFTER.get(vg, {})
        by_place = defaultdict(list)
        for b in bosses:
            by_place[after.get(b["id"], b["location"])].append(b)
        tl, n = [], 0
        for l in locations:
            n += 10
            l["order"] = n
            tl.append(OrderedDict(type="location", id=l["id"], order=n))
            for b in by_place.pop(l["id"], []):
                n += 10
                b["order"] = n
                tl.append(OrderedDict(type="boss", id=b["id"], order=n))
        if by_place:
            raise SystemExit(f"bosses at unknown places: {dict(by_place)}")
        bosses.sort(key=lambda b: b["order"])
        return tl

    # ------------------------------------------------------------ sprites and sets
    def build_sprites(self, store):
        out = {}
        for sid in self.species_num:
            rec = OrderedDict()
            for kind, f, size in (("front", "front_single.png", 96), ("icon", "icon.png", 32)):
                path = f"res/pokemon/{sid}/{f}"
                w, h, px, pal = read_indexed(self.r.cached(path))
                (store / kind).mkdir(parents=True, exist_ok=True)
                tmp = store / kind / f"{sid}.tmp.png"
                write_indexed(tmp, size, size, [row[:size] for row in px[:size]], pal)
                data = tmp.read_bytes()
                tmp.unlink()
                name = f"{sid}-{hashlib.sha256(data).hexdigest()[:8]}.png"
                (store / kind / name).write_bytes(data)
                rec[kind] = f"{SHARED}/sprites/{kind}/{name}"
            out[sid] = rec
        return out

    def build_sets_file(self, d):
        raw = G.smogon()
        known = {norm(i["name"]) for i in self.items}
        for name, formats in raw.items():
            for fmt in formats.values():
                for set_name, st in fmt.items():
                    if "item" in st:
                        items = st["item"] if isinstance(st["item"], list) else [st["item"]]
                        keep = [i for i in items if norm(i) in known or i == "No Item"]
                        for i in items:
                            if i not in keep:
                                self.warn(f"sets: {name} ({set_name}) item {i!r} dropped, no such item in Gen 5")
                        if keep:
                            st["item"] = keep
                        else:
                            del st["item"]
        species = [x for x in self.species["black_2_white_2"]]
        sets, warnings = build_sets(raw, species, self.moves, self.abilities, self.items, self.natures)
        self.warnings += warnings
        src = self.lock["smogon_sets_gen5"]
        dump(d / "sets.json", OrderedDict(**header("sets"), source={"name": "Smogon BW sets via pkmn/smogon", "url": src["url"],
                                                                    "commit": src["commit"], "path": src["path"], "license": src["license"]},
                                          species=sets))
        self.n_sets = sum(len(v) for v in sets.values())

    # ------------------------------------------------------------ games
    def game_json(self, game, locations, encounters, specials, bosses, trainers, timeline, items, item_locs):
        vg = C.GAMES[game]["vg"]
        badges = [OrderedDict(id=i, num=n + 1, name=nm, leader=(leader if vg != "black_white" or i != "legend" else
                                                                ("Drayden" if game == "black" else "Iris")), boss=boss)
                  for n, (i, nm, leader, boss) in enumerate(C.BADGES[vg])]
        field = OrderedDict((fm, OrderedDict(requires=[f"item:{hm}"], badge=None, hm=hm)) for fm, hm in C.HMS.items())
        if vg == "black_white":
            flags = [OrderedDict(id="champion", name="End of the story", implies=[f"badge:{b[0]}" for b in C.BADGES[vg]],
                                 description="Beat N and Ghetsis at N's Castle. The east of Unova opens."),
                     OrderedDict(id="event", name="Event", implies=[], unobtainable=True,
                                 description="A Mystery Gift or event item that normal play cannot obtain (the Liberty Pass, the movie Celebi).")]
        else:
            flags = [OrderedDict(id="champion", name="Champion", implies=[f"badge:{b[0]}" for b in C.BADGES[vg]],
                                 description="Beat Iris at the Pokémon League. The west of Unova and the Key System open."),
                     OrderedDict(id="event", name="Event", implies=[], unobtainable=True,
                                 description="A Mystery Gift, or a key or item only another cartridge can give.")]
        methods = [OrderedDict(id=m, requires=self.method_requires[m]) for m in METHOD_ORDER]
        src = self.lock
        g = OrderedDict(**header("game", game), id=game, name=C.GAMES[game]["name"], generation=5, region="unova", status="complete",
                        version_group=vg, shared_data=SHARED, counterpart=C.GAMES[game]["counterpart"], evil_team=C.EVIL_TEAM,
                        starters=C.STARTERS, players=C.PLAYERS[vg], badges=badges, field_moves=field, story_flags=flags,
                        encounter_methods=methods, timeline=timeline,
                        files=OrderedDict(species="species.json", learnsets="learnsets.json", tutors="tutors.json", locations="locations.json",
                                          encounters="encounters.json", special_encounters="special_encounters.json", items="items.json",
                                          item_locations="item_locations.json", trainers="trainers.json", bosses="bosses.json",
                                          sprites=f"../../{SHARED}/sprites/"),
                        counts=OrderedDict(species=len(self.species[vg]), locations=len(locations),
                                           encounter_tables=sum(len(e["methods"]) for e in encounters), special_encounters=len(specials),
                                           items=len(items), item_locations=len(item_locs), trainers=len(trainers), bosses=len(bosses), tutors=len(self.tutor_data[game])),
                        notes=GAME_NOTES[vg],
                        sources=[
                            {"id": "pokebw2", "url": src["pokebw2"]["url"], "commit": src["pokebw2"]["commit"],
                             "role": "Black 2 and White 2's ROM data: species (and Black and White's species records), moves, abilities, items, "
                                     "B2W2 learnsets, every trainer (and its natures), item balls, hidden items, gifts, Poké Marts, Hidden Grottoes, trades, sprites"},
                            {"id": "pokeapi", "url": src["pokeapi"]["url"], "commit": src["pokeapi"]["commit"],
                             "role": "wild tables (methods, seasons, versions), gifts, statics and trades; Black and White's learnsets; the TM list"},
                            {"id": "pokeblack", "url": src["pokeblack"]["url"], "commit": src["pokeblack"]["commit"],
                             "role": "Black and White's boss parties (trainer archives a/0/9/2, a/0/9/3)"},
                            {"id": "nuzlocke_data", "url": src["nuzlocke_data"]["url"], "commit": src["nuzlocke_data"]["commit"],
                             "role": "which battles are bosses, their order and nuzlocke.app ids; Challenge Mode levels; second source"},
                            {"id": "smogon_sets", "url": src["smogon_sets_gen5"]["url"], "commit": src["smogon_sets_gen5"]["commit"],
                             "role": "recommended sets (data/sets/gen5.json)"},
                            {"id": "bulbapedia", "url": "https://bulbapedia.bulbagarden.net", "role": "facts for gates and spot checks; the move tutors' lists and shard prices "
                                                                                      "(CC BY-NC-SA; cited, not copied)"},
                        ])
        return g

    def write_game(self, game, data):
        d = OUT / "games" / game
        if d.exists():
            import shutil
            shutil.rmtree(d)
        d.mkdir(parents=True)
        vg = C.GAMES[game]["vg"]
        (locations, encounters, specials, trainers, bosses, timeline, item_locs) = data
        dump(d / "species.json", OrderedDict(**header("species", game), species=self.game_species[game]))
        dump(d / "learnsets.json", OrderedDict(**header("learnsets", game), learnsets=self.learnsets[vg]))
        dump(d / "tutors.json", OrderedDict(**header("tutors", game), tutors=self.tutor_data[game]))
        dump(d / "locations.json", OrderedDict(**header("locations", game), regions=[{"id": "unova", "name": "Unova"}, {"id": "event", "name": "Event"}],
                                               locations=locations))
        dump(d / "encounters.json", OrderedDict(**header("encounters", game), encounters=encounters))
        dump(d / "special_encounters.json", OrderedDict(**header("special_encounters", game), special_encounters=specials))
        dump(d / "items.json", OrderedDict(**header("items", game), items=self.items))
        dump(d / "item_locations.json", OrderedDict(**header("item_locations", game), item_locations=item_locs))
        dump(d / "trainers.json", OrderedDict(**header("trainers", game), trainers=trainers))
        dump(d / "bosses.json", OrderedDict(**header("bosses", game), bosses=bosses))
        dump(d / "game.json", self.game_json(game, locations, encounters, specials, bosses, trainers, timeline, self.items, item_locs))

    def finish_species(self, built, sprites):
        """version_exclusive and obtainable, from both versions of a pair, then sprites."""
        pools = {}
        for game, (locations, encounters, specials, *_rest) in built.items():
            got = set(C.STARTERS)
            for e in encounters:
                for m in e["methods"]:
                    got |= {s["species"] for s in m["species"]}
            for r in specials:
                if r.get("event_only"):
                    continue
                got |= {r["species"]} if r.get("species") else set(r.get("species_options", []))
            pools[game] = got
        self.game_species = {}
        for game in built:
            vg = C.GAMES[game]["vg"]
            other = C.GAMES[game]["counterpart"]
            recs = json.loads(json.dumps(self.species[vg]))
            fam = {x["id"]: x["family"] for x in recs}
            mine = {fam[s] for s in pools[game]}
            theirs = {fam[s] for s in pools[other]}
            for x in recs:
                x["version_exclusive"] = game if x["family"] in mine and x["family"] not in theirs else (
                    other if x["family"] in theirs and x["family"] not in mine else None)
                x["obtainable"] = x["family"] in mine
                slug = {"nidoran_f": "nidoran-f", "nidoran_m": "nidoran-m", "mr_mime": "mr-mime", "ho_oh": "ho-oh", "mime_jr": "mime-jr",
                        "porygon_z": "porygon-z"}.get(x["id"], x["id"].replace("_", "-"))
                x["pokemondb_url"] = f"https://pokemondb.net/pokedex/{slug}"
                x["sprites"] = sprites[x["id"]]
            self.game_species[game] = recs


def apportion(weights, total):
    s = sum(weights)
    exact = [w * total / s for w in weights]
    out = [int(x) for x in exact]
    for i in sorted(range(len(exact)), key=lambda i: -(exact[i] - out[i]))[:total - sum(out)]:
        out[i] += 1
    return out


NAMES_MOVES = {}

GAME_NOTES = {
    "black_white": ("Seasons change every month; where a table differs by season it is given four times, one per season. "
                    "Rustling grass, dust clouds, rippling water and flying shadows are phenomena: their own tables, from spots that appear at random. "
                    "Fishing needs the Super Rod, which Looker gives after Ghetsis. TMs are reusable. Trainers: the bosses only; item placements: the HMs, "
                    "the Super Rod and the key items that gate specials (Black's zone headers do not name the overworld routes, so its maps' trainers and items are not placed). "
                    "The move tutors are modelled. "
                    "Black City and White Forest's residents depend on Entralink and are not modelled."),
    "black_2_white_2": ("Seasons change every month; where a table differs by season it is given four times, one per season. "
                        "Rustling grass, dust clouds, rippling water and flying shadows are phenomena: their own tables, from spots that appear at random. "
                        "Hidden Grottoes are special encounters, one per grotto. Fishing needs the Super Rod, which Cedric Juniper gives after the Hall of Fame. "
                        "TMs are reusable. Every trainer a map places is listed with its party and natures; every item ball, hidden item, gift and Poké Mart of the ROM's field data is "
                        "placed (hidden items give their map coordinates; a badge mart's stock grows with your badges). Mass outbreaks, the Pokémon World Tournament's other battles, "
                        "Join Avenue and the Funfest Missions are not modelled."),
}


def overlay(base, game, title, files):
    """A Challenge Mode game: an overlay on its version with trainers and bosses patched."""
    d = OUT / "games" / game
    if d.exists():
        import shutil
        shutil.rmtree(d)
    (d / "patches").mkdir(parents=True)
    patches = OrderedDict()
    for name, (old, new) in files.items():
        p = diff_patch(name, OrderedDict(**header(name, base), **old), OrderedDict(**header(name, game), **new))
        if p is None:
            continue
        dump(d / "patches" / f"{name}.json", p)
        patches[name] = f"patches/{name}.json"
    g = OrderedDict(schema_version=SCHEMA_VERSION, kind="game", id=game, name=title, status="complete",
                    hack=OrderedDict(base=base, mode=True, credits="Challenge Mode, unlocked by the Key System (native to Black 2)."),
                    patches=patches)
    dump(d / "game.json", g)


def main():
    b = Gen5()
    b.load_constants()
    b.build_shared()
    shared = OUT / "shared" / "gen5"
    if shared.exists():
        import shutil
        shutil.rmtree(shared)
    shared.mkdir(parents=True)
    b.write_shared(shared)
    b.build_species()
    b.build_learnsets()
    b.load_trainer_sources()
    built = OrderedDict()
    for game in C.GAMES:
        vg = C.GAMES[game]["vg"]
        locations, encounters, raw = b.build_places(game)
        specials = b.build_specials(game, raw, locations)
        trainers, bosses = b.build_bosses(game, locations)
        timeline = b.timeline(vg, locations, bosses)
        item_locs = b.item_locations(game, locations)
        if vg == "black_2_white_2":
            extra_trainers, field_items = b.field_b2_data(game, locations)
            trainers += extra_trainers
            item_locs += field_items
        b.tutor_data[game] = b.tutors(game, locations)
        built[game] = (locations, encounters, specials, trainers, bosses, timeline, item_locs)
    sprites = b.build_sprites(shared / "sprites")
    b.finish_species(built, sprites)
    for game, data in built.items():
        b.write_game(game, data)
    for game, title in (("black_2", "Pokémon Black 2 (Challenge Mode)"), ("white_2", "Pokémon White 2 (Challenge Mode)")):
        trainers, bosses = built[game][3], built[game][4]
        ct, cb = b.challenge(game, trainers, bosses)
        overlay(game, f"{game}_challenge", title, {
            "trainers": ({"trainers": trainers}, {"trainers": ct}),
            "bosses": ({"bosses": bosses}, {"bosses": cb}),
        })
    b.build_sets_file(shared)
    for game in built:
        c = json.loads((OUT / "games" / game / "game.json").read_text())["counts"]
        print(f"{game}: " + ", ".join(f"{k}={v}" for k, v in c.items()))
    print(f"sets: {b.n_sets}")
    for k, v in b.report.items():
        print(f"  {k}: {v}")
    for w in b.warnings:
        print("  warning:", w)


if __name__ == "__main__":
    main()
