#!/usr/bin/env python3
"""Builds data/games/{x,y,omega_ruby,alpha_sapphire}, data/shared/{x_y,omega_ruby_alpha_sapphire} and data/shared/gen6.

    python3 -I tools/data/tgxdata/gen6.py    # once: caches and pins the sources (resumable)
    python3 -I tools/data/build_gen6.py      # offline from then on

No 3DS game has a decompilation, so every fact comes from two pinned sources that are checked
against each other (tgxdata/gen6.py says what each is used for):

- species, moves, abilities, items, TMs and learnsets: PokeAPI, rewound to Generation VI
  (``past_values``, ``past_types``, ``past_stats``, ``past_abilities``);
- X and Y's wild tables: PokeAPI's, checked place by place against Bulbapedia's;
- Omega Ruby and Alpha Sapphire's wild tables: Bulbapedia's (PokeAPI has the hordes and only a
  few other tables), checked against PokeAPI's where it has them;
- bosses: nuzlocke.app's league files (which battles, their order and ids), each team matched
  to its Bulbapedia party by species and levels; moves, abilities, items and genders are
  Bulbapedia's where it gives them.

The output is contract v2 (docs/data-schema.md). Standard library only.
"""

import hashlib
import json
import re
import struct
import sys
import unicodedata
import zlib
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from tgxdata import gen6 as G  # noqa: E402
from tgxdata import gen6_curated as C  # noqa: E402
from tgxdata.pokeapi import GENERATIONS, tail_id  # noqa: E402
from tgxdata.smogon import build_sets  # noqa: E402
from tgxdata.sprites import write_indexed  # noqa: E402
from tgxdata.typechart import chart, types as chart_types  # noqa: E402
from tgxdata.wikitext import named, parties, plain, sections, heading_path, templates  # noqa: E402

REPO = HERE.parent.parent
OUT = REPO / "data"
SPRITES = "shared/gen6"
GEN5 = OUT / "shared" / "gen5"
SCHEMA_VERSION = 2
GEN = 6
STATS = {"hp": "hp", "attack": "atk", "defense": "def", "special-attack": "spa", "special-defense": "spd", "speed": "spe"}
NAME_FIXES = {"nidoran_f": "Nidoran♀", "nidoran_m": "Nidoran♂"}
SPECIES_IDS = {"nidoran-f": "nidoran_f", "nidoran-m": "nidoran_m", "mr-mime": "mr_mime", "mime-jr": "mime_jr",
               "porygon-z": "porygon_z", "ho-oh": "ho_oh"}
GENDER_BYTE = {-1: (None, 255), 0: (0.0, 0), 1: (12.5, 31), 2: (25.0, 63), 4: (50.0, 127), 6: (75.0, 191), 7: (87.5, 225), 8: (100.0, 254)}
HELD = {50: "common", 5: "rare", 1: "very_rare", 100: "common"}
TARGETS = {"selected-pokemon": "selected", "user": "user", "all-opponents": "adjacent_foes", "all-other-pokemon": "all_adjacent",
           "entire-field": "field", "users-field": "user_side", "opponents-field": "foe_side", "specific-move": "depends",
           "random-opponent": "random_foe", "user-and-allies": "user_party", "ally": "ally", "user-or-ally": "user_or_ally",
           "all-pokemon": "all", "selected-pokemon-me-first": "selected", "all-allies": "user_party", "fainting-pokemon": "user"}
MEDICINE = {"healing", "status-cures", "revival", "pp-recovery", "vitamins"}
KEY = {"plot-advancement", "gameplay", "event-items", "data-cards", "apricorn-box"}
BALLS = {"standard-balls", "special-balls", "apricorn-balls"}

# PokeAPI's Gen 6 methods → the contract's. Friend Safari, berry trees and the roaming bird are handled apart.
API_METHODS = {"walk": "land", "horde": "horde", "yellow-flowers": "yellow_flowers", "red-flowers": "red_flowers",
               "purple-flowers": "purple_flowers", "rough-terrain": "rough_terrain", "surf": "surf", "old-rod": "old_rod",
               "good-rod": "good_rod", "super-rod": "super_rod", "rock-smash": "rock_smash", "ceiling-ambush": "ceiling",
               "rustling-bush-ambush": "rustling_bush", "ground-ambush": "dirt", "sky-ambush": "sky", "trash-can-ambush": "trash_can",
               "seaweed": "seaweed"}
# Bulbapedia's method column → the contract's.
BP_METHODS = {"grass": "land", "cave": "land", "swamp": "swamp", "snow": "snow", "tall grass": "tall_grass", "horde encounter": "horde",
              "yellow flowers": "yellow_flowers", "red flowers": "red_flowers", "purple flowers": "purple_flowers",
              "terrain": "rough_terrain", "surf": "surf", "fish old": "old_rod", "fish good": "good_rod", "fish super": "super_rod",
              "rock smash": "rock_smash", "ceiling": "ceiling", "rustling bush": "rustling_bush", "dirt": "dirt", "sky": "sky",
              "shaking trash cans": "trash_can", "seaweed": "seaweed", "dive": "seaweed", "sand": "sand"}
METHOD_ORDER = ["land", "tall_grass", "swamp", "snow", "sand", "yellow_flowers", "red_flowers", "purple_flowers", "rough_terrain", "horde", "surf",
                "seaweed", "old_rod", "good_rod", "super_rod", "rock_smash", "ceiling", "rustling_bush", "dirt", "sky", "trash_can"]
METHOD_NOTES = {
    "tall_grass": "Long grass: you can't run through it, and in Omega Ruby and Alpha Sapphire you sneak through it to find hidden Pokémon.",
    "swamp": "Swamp: wading through the marsh.",
    "snow": "Deep snow: walking through the snow.",
    "yellow_flowers": "Yellow flowers: walking through a patch of yellow flowers.",
    "red_flowers": "Red flowers: walking through a patch of red flowers.",
    "purple_flowers": "Purple flowers: walking through a patch of purple flowers.",
    "rough_terrain": "Rough terrain: walking on rocky ground or dirt.",
    "horde": "Horde Encounter: five wild Pokémon at once (about 5% of walking encounters). Any one of them can be the area's catch.",
    "seaweed": "Underwater, in dark seaweed (needs Dive).",
    "sand": "Walking on the desert sand (needs the Go-Goggles).",
    "ceiling": "Drops from the ceiling: a Pokémon that falls on you as you walk past its shadow.",
    "rustling_bush": "Rustling bush: a bush that shakes; walk into it.",
    "dirt": "Dirt clouds: a Pokémon that bursts out of the ground.",
    "sky": "Swoops down from above: a Pokémon that dives at you from the sky.",
    "trash_can": "Shaking trash cans: one Pokémon a day from each can that shakes. Which cans shake depends on the weekday.",
}
WILD_DIVS = {"normal", "horde", "long_grass", "underwater", "rock_smash", "floor"}
# Bulbapedia's names for what PokeAPI calls rough terrain in X and Y.
TERRAIN = {"Tall grass": "tall_grass", "Swamp": "swamp", "Snow": "snow"}
CLASS_NAME = {"gym_leader": "Leader", "elite_four": "Elite Four", "champion": "Champion", "rival": "Pokémon Trainer",
              "mini_boss": "Pokémon Trainer", "evil_team": "Team Flare"}


def dump(path, obj):
    import build
    build.dump(path, obj)


def header(kind, game=None):
    h = OrderedDict(schema_version=SCHEMA_VERSION, kind=kind)
    if game:
        h["game"] = game
    return h


def snake(name):
    return name.replace("-", "_")


def norm(s):
    s = unicodedata.normalize("NFKD", (s or "").replace("♀", "f").replace("♂", "m"))
    return re.sub(r"[^a-z0-9]", "", s.encode("ascii", "ignore").decode().lower())


def text(s):
    return re.sub(r"\s+", " ", (s or "").replace("­", "")).strip()


def apportion(weights, total):
    s = sum(weights)
    exact = [w * total / s for w in weights]
    out = [int(x) for x in exact]
    for i in sorted(range(len(exact)), key=lambda i: -(exact[i] - out[i]))[:total - sum(out)]:
        out[i] += 1
    return out


def aggregate(rows):
    agg = OrderedDict()
    for d in rows:
        a = agg.setdefault(d["species"], {"species": d["species"], "rate": 0, "min_level": d["min_level"], "max_level": d["max_level"]})
        a["rate"] += d["rate"]
        a["min_level"] = min(a["min_level"], d["min_level"])
        a["max_level"] = max(a["max_level"], d["max_level"])
    return sorted(agg.values(), key=lambda a: (-a["rate"], a["species"]))


def flavor(entries, vg, key="flavor_text"):
    for e in entries:
        if e["language"]["name"] == "en" and e.get("version_group", {}).get("name") == vg:
            return text(e[key])
    return None


def english(names):
    return next((n["name"] for n in names if n["language"]["name"] == "en"), None)


# ------------------------------------------------------------------ PNG (sprites)

def decode_png(data):
    """Any non-interlaced 8-bit (or indexed ≤8-bit) PNG → (w, h, rows of RGBA tuples)."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    i, idat, plte, trns = 8, b"", None, None
    while i < len(data):
        n, t = struct.unpack(">I4s", data[i:i + 8])
        body = data[i + 8:i + 8 + n]
        if t == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
        elif t == b"PLTE":
            plte = [tuple(body[j:j + 3]) for j in range(0, len(body), 3)]
        elif t == b"tRNS":
            trns = body
        elif t == b"IDAT":
            idat += body
        i += 12 + n
    if interlace:
        raise SystemExit("interlaced PNG")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    bpp = max(1, channels * depth // 8)
    stride = (w * channels * depth + 7) // 8
    raw = zlib.decompress(idat)
    rows, prev, p = [], bytearray(stride), 0
    for _ in range(h):
        f, line = raw[p], bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b, c = prev[x], prev[x - bpp] if x >= bpp else 0
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + b) & 255
            elif f == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line))
        prev = line
    out = []
    for line in rows:
        px = []
        if ctype == 3:
            per = 8 // depth
            for x in range(w):
                v = (line[x // per] >> (8 - depth * (x % per + 1))) & ((1 << depth) - 1)
                alpha = trns[v] if trns and v < len(trns) else 255
                px.append(plte[v] + (alpha,))
        elif ctype == 6:
            px = [tuple(line[x * 4:x * 4 + 4]) for x in range(w)]
        elif ctype == 2:
            px = [tuple(line[x * 3:x * 3 + 3]) + (255,) for x in range(w)]
        elif ctype == 4:
            px = [(line[x * 2],) * 3 + (line[x * 2 + 1],) for x in range(w)]
        else:
            px = [(line[x],) * 3 + (255,) for x in range(w)]
        out.append(px)
    return w, h, out


def to_indexed(rgba, size, max_colors=15):
    """RGBA rows → a size×size 4-bit image: index 0 transparent, the opaque colours merged down to 15."""
    h, w = len(rgba), len(rgba[0])
    opaque = [(x, y) for y in range(h) for x in range(w) if rgba[y][x][3] >= 128]
    if opaque:
        x0, x1 = min(x for x, _ in opaque), max(x for x, _ in opaque)
        y0, y1 = min(y for _, y in opaque), max(y for _, y in opaque)
    else:
        x0 = x1 = y0 = y1 = 0
    # Centre the opaque box horizontally; keep the feet on the bottom edge if the image is taller.
    ox = (x0 + x1 + 1) // 2 - size // 2
    oy = (y0 + y1 + 1) // 2 - size // 2 if h > size else 0
    if h > size:
        oy = max(0, min(oy, h - size))
    counts = Counter(rgba[y][x][:3] for x, y in opaque)
    colors = [[c, n] for c, n in counts.most_common()]
    while len(colors) > max_colors:  # merge the closest pair, weighted
        best = None
        for i in range(len(colors)):
            for j in range(i + 1, len(colors)):
                d = sum((a - b) ** 2 for a, b in zip(colors[i][0], colors[j][0])) * min(colors[i][1], colors[j][1])
                if best is None or d < best[0]:
                    best = (d, i, j)
        _, i, j = best
        (ca, na), (cb, nb) = colors[i], colors[j]
        colors[i] = [tuple((a * na + b * nb) // (na + nb) for a, b in zip(ca, cb)), na + nb]
        del colors[j]
    pal = [(0, 0, 0)] + [c for c, _ in colors]

    def index(c):
        return 1 + min(range(len(colors)), key=lambda k: sum((a - b) ** 2 for a, b in zip(colors[k][0], c)))

    cache = {}
    px = []
    for y in range(size):
        row = []
        for x in range(size):
            sx, sy = x + ox if w > size or ox < 0 else x + ox, y + oy
            if 0 <= sx < w and 0 <= sy < h and rgba[sy][sx][3] >= 128:
                c = rgba[sy][sx][:3]
                if c not in cache:
                    cache[c] = index(c)
                row.append(cache[c])
            else:
                row.append(0)
        px.append(row)
    return px, pal


class Gen6:
    def __init__(self):
        self.warnings = []
        self.report = OrderedDict()
        self.lock = G.lock()
        self.api = G.pokeapi()
        self.nz = G.nzdata()
        self.bp = G.Bulbapedia()
        self.vg_order = {}
        for name, i in self.api.index("version-group").items():
            self.vg_order[name] = self.api.repo.json(self.api.path("version-group", i))["order"]

    def warn(self, msg):
        self.warnings.append(msg)

    def j(self, endpoint, ident):
        return self.api.repo.json(self.api.path(endpoint, ident))

    # ------------------------------------------------------------ ids
    def load_ids(self):
        self.species_num, self.api_species_name = {}, {}
        for n in range(1, G.NATIONAL + 1):
            name = self.j("pokemon-species", n)["name"]
            sid = SPECIES_IDS.get(name, snake(name))
            self.species_num[sid] = n
            self.api_species_name[name] = sid
        self.species_by_num = {n: s for s, n in self.species_num.items()}
        self.gen5_moves = json.loads((GEN5 / "moves.json").read_text(encoding="utf-8"))["moves"]
        self.move_by_num = {m["num"]: m["id"] for m in self.gen5_moves}
        for n in range(len(self.gen5_moves) + 1, G.MOVES + 1):
            self.move_by_num[n] = snake(self.j("move", n)["name"])
        self.move_num = {m: n for n, m in self.move_by_num.items()}
        self.api_move_num = {name: n for name, n in self.api.index("move").items() if n <= G.MOVES}

    def api_species(self, name):
        """PokeAPI's (or nuzlocke.app's) kebab species or form name → our id."""
        if name in self.api_species_name:
            return self.api_species_name[name]
        sid = SPECIES_IDS.get(name, snake(name))
        while sid not in self.species_num and "_" in sid:  # a form (meowstic-female, zygarde-50): its species
            sid = sid.rsplit("_", 1)[0]
        if sid not in self.species_num:
            raise SystemExit(f"species {name!r} has no id")
        return sid

    def api_move(self, name):
        n = self.api_move_num.get(name)
        if n is None:
            raise SystemExit(f"PokeAPI move {name!r} is not a Gen 6 move")
        return self.move_by_num[n]

    def rewind(self, past, current, key, gen=GEN):
        """A pokemon's ``past_*`` list: the earliest entry still in force at ``gen``, else ``current``."""
        cands = sorted((p for p in past if GENERATIONS[p["generation"]["name"]] >= gen), key=lambda p: GENERATIONS[p["generation"]["name"]])
        return cands[0][key] if cands else current

    # ------------------------------------------------------------ shared
    def build_shared(self):
        vg = "x-y"
        order = self.vg_order[vg]
        g5 = {m["num"]: m for m in self.gen5_moves}
        moves = []
        changed = []
        for n in range(1, G.MOVES + 1):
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
            cat = d["damage_class"]["name"]
            # The contract's power: 0 for a status move, 1 for a damaging move whose power varies (Guillotine, Low Kick).
            power = vals["power"] if vals["power"] is not None else (0 if cat == "status" else 1)
            rec = OrderedDict(id=mid, num=n, name=english(d["names"]), type=vals["type"], category=cat,
                              power=power, accuracy=vals["accuracy"] or 0, pp=vals["pp"], priority=d["priority"])
            if n in g5:
                old = g5[n]
                rec.update(target=old["target"], effect=old["effect"], effect_chance=vals["effect_chance"] or 0, flags=old["flags"])
                diff = [k for k in ("type", "power", "accuracy", "pp", "category") if rec[k] != old[k]]
                if diff:
                    changed.append(f"{mid} ({', '.join(f'{k} {old[k]}→{rec[k]}' for k in diff)})")
            else:
                meta = d.get("meta") or {}
                plain_hit = (meta.get("category", {}).get("name") == "damage" and not d["stat_changes"] and not meta.get("drain")
                             and not meta.get("healing") and not meta.get("flinch_chance") and not meta.get("crit_rate")
                             and meta.get("min_hits") is None and d["priority"] == 0)
                rec.update(target=TARGETS[d["target"]["name"]], effect="hit" if plain_hit else mid,
                           effect_chance=vals["effect_chance"] or 0, flags=[])
            rec["description"] = flavor(d["flavor_text_entries"], vg) or (g5[n]["description"] if n in g5 else "")
            moves.append(rec)
        self.moves = moves
        self.move_by_id = {m["id"]: m for m in moves}
        self.report["moves changed since Generation V (PokeAPI)"] = len(changed)

        g5a = json.loads((GEN5 / "abilities.json").read_text(encoding="utf-8"))["abilities"]
        g5a = {a["num"]: a for a in g5a}
        self.abilities = []
        for n in range(1, G.ABILITIES + 1):
            d = self.j("ability", n)
            aid = g5a[n]["id"] if n in g5a else snake(d["name"])
            self.abilities.append(OrderedDict(id=aid, num=n, name=english(d["names"]),
                                              description=flavor(d["flavor_text_entries"], vg) or (g5a[n]["description"] if n in g5a else "")))
        self.ability_by_num = {a["num"]: a["id"] for a in self.abilities}
        self.ability_api = {self.j("ability", a["num"])["name"]: a["id"] for a in self.abilities}

        self.natures = json.loads((GEN5 / "natures.json").read_text(encoding="utf-8"))["natures"]
        self.types = [OrderedDict(id=t, name=t.capitalize(), num=i) for i, t in enumerate(chart_types("gen6_plus"))]
        for m in moves:
            if m["type"] not in chart_types("gen6_plus"):
                raise SystemExit(f"move {m['id']} has type {m['type']}")

        items = []
        for name, i in sorted(self.api.index("item").items(), key=lambda kv: kv[1]):
            if not (i <= G.ITEM_MAX or i in G.ITEM_EXTRA):
                continue
            d = self.j("item", i)
            idx = [g["game_index"] for g in d["game_indices"] if g["generation"]["name"] == "generation-vi"]
            if not idx and i not in G.ITEM_EXTRA:
                continue
            cat = d["category"]["name"]
            iid = snake(name)
            if not english(d["names"]):
                continue
            if cat == "all-machines":
                pocket = "tm_case"
            elif cat in BALLS:
                pocket = "poke_balls"
            elif name.endswith("-berry"):
                pocket = "berries"
            elif cat in MEDICINE:
                pocket = "medicine"
            elif cat in KEY:
                pocket = "key_items"
            else:
                pocket = "items"
            desc = flavor(d["flavor_text_entries"], vg, "text") or flavor(d["flavor_text_entries"], "omega-ruby-alpha-sapphire", "text") or ""
            items.append(OrderedDict(id=iid, num=idx[0] if idx else 686, name=english(d["names"]), price=next((x["purchase_price"] for x in d.get("prices", []) if x["version_group"]["name"] == vg and x["purchase_price"]), 0), pocket=pocket,
                                     key_item=pocket in ("key_items", "tm_case"), description=desc))
            if iid in C.KEY_ITEM_UNLOCKS:
                items[-1]["unlocks"] = C.KEY_ITEM_UNLOCKS[iid]
        self.items = items
        self.item_by_id = {i["id"]: i for i in items}
        self.item_by_norm = {norm(i["name"]): i["id"] for i in items}

        self.machines = {}
        for vg_id, api_vg in G.VERSION_GROUPS.items():
            rows = []
            for n in range(1, G.MOVES + 1):
                for m in self.j("move", n).get("machines", []):
                    if m["version_group"]["name"] == api_vg:
                        iid = self.j("machine", tail_id(m["machine"]["url"]))["item"]["name"]
                        rows.append(OrderedDict(item=iid, kind=iid[:2], number=int(iid[2:]), move=self.move_by_num[n]))
            rows.sort(key=lambda m: (m["kind"] == "hm", m["number"]))
            want = {"x_y": 105, "omega_ruby_alpha_sapphire": 107}[vg_id]
            if len(rows) != want or len({r["item"] for r in rows}) != want:
                raise SystemExit(f"{vg_id}: expected {want} TMs and HMs, got {len(rows)}")
            self.machines[vg_id] = rows
        self.report["TM/HM differences, XY → ORAS"] = [f"{a['item']} {a['move']}→{b['move']}" for a, b in
                                                      zip(self.machines["x_y"], self.machines["omega_ruby_alpha_sapphire"]) if a != b] + \
            [r["item"] + " " + r["move"] for r in self.machines["omega_ruby_alpha_sapphire"][len(self.machines["x_y"]):]]

    def items_for(self, vg):
        out = json.loads(json.dumps(self.items))
        by = {i["id"]: i for i in out}
        for m in self.machines[vg]:
            by[m["item"]]["machine"] = OrderedDict(kind=m["kind"], number=m["number"], move=m["move"])
        return out

    def write_shared(self, vg):
        d = OUT / "shared" / vg
        if d.exists():
            import shutil
            shutil.rmtree(d)
        d.mkdir(parents=True)
        dump(d / "types.json", OrderedDict(**header("types"), era="gen6_plus", types=self.types, chart=chart("gen6_plus")))
        dump(d / "moves.json", OrderedDict(**header("moves"), moves=self.moves,
                                           notes="Generation VI values (PokeAPI, past values rewound). Moves 1-559 keep Generation V's "
                                                 "ids, targets, effects and flags; the 62 new moves carry PokeAPI's target, no flags, and "
                                                 "effect 'hit' when they only deal damage."))
        tms = sum(1 for m in self.machines[vg] if m["kind"] == "tm")
        dump(d / "machines.json", OrderedDict(**header("machines"), machines=self.machines[vg],
                                              notes=f"TMs are reusable. {tms} TMs and {len(self.machines[vg]) - tms} HMs (PokeAPI)."))
        dump(d / "abilities.json", OrderedDict(**header("abilities"), abilities=self.abilities))
        dump(d / "natures.json", OrderedDict(**header("natures"), natures=self.natures, notes="Same 25 natures as Generations III to V."))
        return d

    # ------------------------------------------------------------ species
    def build_species(self):
        b2 = {x["id"]: x for x in json.loads((OUT / "games" / "black_2" / "species.json").read_text(encoding="utf-8"))["species"]}
        self.vocab_growth, self.vocab_egg = {}, {}
        self.raw_hidden = {}
        out = []
        happy = Counter()
        for sid, n in sorted(self.species_num.items(), key=lambda kv: kv[1]):
            p, s = self.j("pokemon", n), self.j("pokemon-species", n)
            types = [t["type"]["name"] for t in sorted(self.rewind(p.get("past_types", []), p["types"], "types"), key=lambda t: t["slot"])]
            stats = {STATS[x["stat"]["name"]]: x["base_stat"] for x in p["stats"]}
            stats.update({STATS[x["stat"]["name"]]: x["base_stat"] for x in self.rewind(p.get("past_stats", []), [], "stats")})
            slots = {a["slot"]: a for a in p["abilities"]}
            for past in sorted((x for x in p.get("past_abilities", []) if GENERATIONS[x["generation"]["name"]] >= GEN),
                               key=lambda x: -GENERATIONS[x["generation"]["name"]]):
                for a in past["abilities"]:
                    slots[a["slot"]] = a
            regular = [self.ability_api[slots[k]["ability"]["name"]] for k in (1, 2) if k in slots and slots[k].get("ability")]
            regular = list(OrderedDict.fromkeys(regular))
            hidden = slots.get(3, {}).get("ability")
            hidden = self.ability_api[hidden["name"]] if hidden else None
            self.raw_hidden[sid] = hidden or regular[0]
            if n <= 649:
                rec = json.loads(json.dumps(b2[sid]))
                for k in ("evolves_from", "family", "version_exclusive", "obtainable", "pokemondb_url", "sprites"):
                    rec.pop(k, None)
                old = (rec["types"], rec["base_stats"], rec["abilities"], rec.get("hidden_ability"))
                self.vocab_growth.setdefault(s["growth_rate"]["name"], rec["growth_rate"])
                for g, mine in zip(sorted(x["name"] for x in s["egg_groups"]), sorted(rec["egg_groups"])):
                    self.vocab_egg.setdefault(g, mine)
                happy[(s["base_happiness"], rec["base_friendship"])] += 1
            else:
                female, byte = GENDER_BYTE[s["gender_rate"]]
                rec = OrderedDict(id=sid, dex=n, name=english(s["names"]), types=[], base_stats={}, abilities=[],
                                  growth_rate=s["growth_rate"]["name"], catch_rate=s["capture_rate"], base_exp=p["base_experience"],
                                  ev_yield={STATS[x["stat"]["name"]]: x["effort"] for x in p["stats"] if x["effort"]},
                                  female_percent=female, gender_ratio_byte=byte, egg_groups=[g["name"] for g in s["egg_groups"]],
                                  egg_cycles=s["hatch_counter"], base_friendship=s["base_happiness"], safari_flee_rate=0,
                                  held_items={}, evolutions=[])
                old = None
            rec["types"] = types
            rec["base_stats"] = OrderedDict((k, stats[k]) for k in ("hp", "atk", "def", "spa", "spd", "spe"))
            rec["abilities"] = regular
            rec.pop("hidden_ability", None)
            if hidden and hidden not in regular:
                rec["hidden_ability"] = hidden
            # keep the key order: hidden_ability right after abilities
            keys = list(rec.keys())
            if "hidden_ability" in rec:
                keys.remove("hidden_ability")
                keys.insert(keys.index("abilities") + 1, "hidden_ability")
            rec = OrderedDict((k, rec[k]) for k in keys)
            if old and (old[0], old[1]) != (rec["types"], rec["base_stats"]):
                self.report.setdefault("species with Gen 6 types or stats", []).append(sid)
            out.append(rec)
        # Generation V's item ids (pokebw2's) in the old species' evolutions → Generation VI's (PokeAPI's), by name.
        g5_items = json.loads((OUT / "games" / "black_2" / "items.json").read_text(encoding="utf-8"))["items"]
        item_of = {i["id"]: self.item_by_norm.get(norm(i["name"])) for i in g5_items}
        for rec in out:
            for e in rec["evolutions"]:
                if e.get("item") and e["item"] not in self.item_by_id:
                    if not item_of.get(e["item"]):
                        raise SystemExit(f"{rec['id']}: evolution item {e['item']} has no Generation VI id")
                    e["item"] = item_of[e["item"]]
        # New species: Gen 6's vocabulary, from the pairs the old species share.
        for rec in out:
            if rec["dex"] > 649:
                rec["growth_rate"] = self.vocab_growth[rec["growth_rate"]]
                rec["egg_groups"] = [self.vocab_egg[g] for g in rec["egg_groups"]]
                if rec["base_friendship"] == 50 and happy[(50, 70)] > happy[(50, 50)]:
                    rec["base_friendship"] = 70  # PokeAPI gives Gen 8's 50; Gens 3-7 used 70
        self.report["base friendship PokeAPI→Gen 5 pairs"] = {f"{a}→{b}": c for (a, b), c in happy.items() if a != b}
        # Evolutions of the new species, and Eevee → Sylveon, from PokeAPI's chains.
        by = {r["id"]: r for r in out}
        seen = set()
        for rec in out:
            if rec["dex"] <= 649 and rec["id"] != "eevee":
                continue
            chain = self.j("evolution-chain", tail_id(self.j("pokemon-species", rec["dex"])["evolution_chain"]["url"]))
            if chain["id"] in seen:
                continue
            seen.add(chain["id"])
            stack = [chain["chain"]]
            while stack:
                node = stack.pop()
                src = self.api_species(node["species"]["name"])
                for nxt in node["evolves_to"]:
                    to = self.api_species(nxt["species"]["name"])
                    if self.species_num[to] > 721:
                        continue
                    if self.species_num[to] > 649 or src == "eevee" and to == "sylveon":
                        for e in self.evolutions(src, to, nxt["evolution_details"]):
                            by[src]["evolutions"].append(e)
                    stack.append(nxt)
        # Held items, per version group (PokeAPI's first version of the pair).
        self.species = {}
        for vg in G.VERSION_GROUPS:
            version = {"x_y": "x", "omega_ruby_alpha_sapphire": "omega-ruby"}[vg]
            recs = json.loads(json.dumps(out), object_pairs_hook=OrderedDict)
            for rec in recs:
                p = self.j("pokemon", rec["dex"])
                held = OrderedDict()
                for h in p["held_items"]:
                    for vd in h["version_details"]:
                        if vd["version"]["name"] == version:
                            iid = snake(h["item"]["name"])
                            if iid in self.item_by_id:
                                held.setdefault(HELD.get(vd["rarity"], "rare"), iid)
                rec["held_items"] = held
            prev = {}
            for x in recs:
                for e in x["evolutions"]:
                    prev.setdefault(e["to"], x["id"])

            def root(s):
                while s in prev:
                    s = prev[s]
                return s

            for x in recs:
                x["evolves_from"] = prev.get(x["id"])
                x["family"] = root(x["id"])
            self.species[vg] = recs

    def evolutions(self, src, to, details):
        out = []
        for d in details:
            trig = d["trigger"]["name"]
            rec = OrderedDict(to=to)
            cond = None
            if trig == "level-up":
                if d.get("min_happiness") or d.get("min_affection"):
                    rec["method"] = "friendship"
                else:
                    rec["method"] = "level"
                    if d.get("min_level"):
                        rec["level"] = d["min_level"]
                if d.get("held_item"):
                    rec["item"] = snake(d["held_item"]["name"])
                if d.get("known_move_type"):
                    cond = "knows_type_" + d["known_move_type"]["name"]
                elif d.get("known_move"):
                    cond = "knows_" + self.api_move(d["known_move"]["name"])
                elif d.get("needs_overworld_rain"):
                    cond = "rain"
                elif d.get("turn_upside_down"):
                    cond = "upside_down"
                elif d.get("party_type"):
                    cond = d["party_type"]["name"] + "_type_in_party"
                elif d.get("time_of_day"):
                    cond = d["time_of_day"]
                elif d.get("gender"):
                    cond = {1: "female", 2: "male"}[d["gender"]]
            elif trig == "use-item":
                rec.update(method="item", item=snake(d["item"]["name"]))
                if d.get("gender"):
                    cond = {1: "female", 2: "male"}[d["gender"]]
            elif trig == "trade":
                if d.get("held_item"):
                    rec.update(method="trade_item", item=snake(d["held_item"]["name"]))
                else:
                    rec["method"] = "trade"
            else:
                raise SystemExit(f"{src} → {to}: unmapped trigger {trig}")
            if d.get("location"):
                continue  # Gen 4 and 5 places (Magnezone, Leafeon): the old species already carry Gen 6's own conditions
            if cond:
                rec["condition"] = cond
            if rec not in out:
                out.append(rec)
        if not out:
            raise SystemExit(f"{src} → {to}: no evolution")
        return out

    # ------------------------------------------------------------ learnsets
    def build_learnsets(self):
        self.learnsets = {}
        for vg, avg in G.VERSION_GROUPS.items():
            machine_of = {m["move"]: m["item"] for m in self.machines[vg]}
            rows = {}
            for sid, n in self.species_num.items():
                r = defaultdict(list)
                for m in self.j("pokemon", n)["moves"]:
                    for v in m["version_group_details"]:
                        if v["version_group"]["name"] == avg:
                            r[v["move_learn_method"]["name"]].append((v["level_learned_at"], self.api_move(m["move"]["name"]), v.get("order") or 0))
                rows[sid] = r
            by = {x["id"]: x for x in self.species[vg]}
            out = OrderedDict()
            for x in self.species[vg]:
                r = rows[x["id"]]
                lvl = sorted(set(r.get("level-up", [])), key=lambda t: (t[0], t[2]))
                rec = OrderedDict(level_up=[[lv, mv] for lv, mv, _ in lvl],
                                  machines=sorted({machine_of[mv] for _, mv, _ in r.get("machine", []) if mv in machine_of},
                                                  key=lambda i: (i[:2] == "hm", i)),
                                  tutor=sorted({mv for _, mv, _ in r.get("tutor", [])}, key=lambda m: self.move_num[m]))
                rec["egg"] = sorted({mv for _, mv, _ in r.get("egg", [])}, key=lambda m: self.move_num[m])
                stage = x["id"]
                if not rec["egg"]:
                    s = by[x["id"]]["evolves_from"]
                    chain = []
                    while s:
                        chain.insert(0, s)
                        s = by[s]["evolves_from"]
                    for cand in chain:
                        eggs = sorted({mv for _, mv, _ in rows[cand].get("egg", [])}, key=lambda m: self.move_num[m])
                        if eggs:
                            rec["egg"], stage = eggs, cand
                            break
                if stage != x["id"] and rec["egg"]:
                    rec["egg_moves_from"] = stage
                out[x["id"]] = rec
            self.learnsets[vg] = out
            empty = [s for s, r in out.items() if not r["level_up"]]
            if empty:
                self.report[f"{vg}: species with no level-up moves"] = empty

    def default_moves(self, vg, sid, level):
        known = []
        for lv, mv in self.learnsets[vg][sid]["level_up"]:
            if lv <= level and mv not in known:
                known.append(mv)
        return known[-4:]

    # ------------------------------------------------------------ sprites
    def build_sprites(self):
        store = OUT / SPRITES / "sprites"
        if store.exists():
            import shutil
            shutil.rmtree(store)
        g5 = {x["id"]: x["sprites"] for x in json.loads((OUT / "games" / "black_2" / "species.json").read_text(encoding="utf-8"))["species"]}
        repo = G.sprites()
        out = {}
        for sid, n in self.species_num.items():
            if n <= 649:
                out[sid] = g5[sid]
                continue
            rec = OrderedDict()
            for kind, path, size in (("front", f"sprites/pokemon/{n}.png", 96),
                                     ("icon", f"sprites/pokemon/versions/generation-vii/icons/{n}.png", 32)):
                w, h, rgba = decode_png(repo.cached(path).read_bytes())
                px, pal = to_indexed(rgba, size)
                (store / kind).mkdir(parents=True, exist_ok=True)
                tmp = store / kind / f"{sid}.tmp.png"
                write_indexed(tmp, size, size, px, pal)
                data = tmp.read_bytes()
                tmp.unlink()
                name = f"{sid}-{hashlib.sha256(data).hexdigest()[:8]}.png"
                (store / kind / name).write_bytes(data)
                rec[kind] = f"{SPRITES}/sprites/{kind}/{name}"
            out[sid] = rec
        self.sprites = out
        self.report["sprite bytes added (shared/gen6)"] = sum(f.stat().st_size for f in store.rglob("*.png"))

    # ------------------------------------------------------------ sets
    def build_sets_file(self, vg, d):
        raw = G.smogon()
        known = {norm(i["name"]) for i in self.items}
        for name, formats in raw.items():
            for fmt in formats.values():
                for set_name, st in fmt.items():
                    if "item" in st:
                        items = st["item"] if isinstance(st["item"], list) else [st["item"]]
                        keep = [i for i in items if norm(i) in known or i == "No Item"]
                        if keep:
                            st["item"] = keep
                        else:
                            del st["item"]
        sets, warnings = build_sets(raw, self.species[vg], self.moves, self.abilities, self.items, self.natures)
        if vg == "x_y":
            skipped = [w for w in warnings if "no matching species" in w]
            self.warnings += [w for w in warnings if w not in skipped]
            self.report["Smogon sets skipped (species not in Gen 6: CAP, formes)"] = len(skipped)
        src = self.lock["gen6"]["smogon_sets"]
        dump(d / "sets.json", OrderedDict(**header("sets"), source={"name": "Smogon XY and ORAS sets via pkmn/smogon", "url": src["url"],
                                                                    "commit": src["commit"], "path": src["path"], "license": src["license"]},
                                          species=sets))
        self.n_sets = sum(len(v) for v in sets.values())

    # ------------------------------------------------------------ Bulbapedia wild rows
    def species_by_name(self, name):
        if not hasattr(self, "_sp_norm"):
            self._sp_norm = {norm(x["name"]): x["id"] for x in self.species["x_y"]}
        sid = self._sp_norm.get(norm(plain(name)))
        if not sid:
            raise SystemExit(f"Bulbapedia species {name!r} has no id")
        return sid

    def bp_rows(self, title, vg):
        """A page's Generation VI catch rows: [{area, div, method, raw_method, species, versions, min, max, rate, approx, args}]."""
        s = self.bp.text(title)
        tpl = "entry6" if vg == "x_y" else "entryoras"
        secs = sections(s)
        marks = templates(s, r"catch/(?:header|div|footer)")
        rows = []
        for _, args, pos in templates(s, r"catch/" + tpl):
            pa = [a for a in args if not re.match(r"^\s*[A-Za-z0-9_]+\s*=", a)]
            if len(pa) == 6 and named(args).get("all"):  # one rate for every version
                pa.append(named(args)["all"])
            if len(pa) < 7:
                self.report.setdefault("Bulbapedia rows too short (skipped)", []).append(f"{title}: {'|'.join(args)[:80]}")
                continue
            mark = [m for m in marks if m[2] < pos][-1:] or [("header", [], 0)]
            div = plain(mark[0][1][1]) if mark[0][0].lower().endswith("div") and len(mark[0][1]) > 1 else ""
            path = heading_path(s, pos, secs)
            for anchor in ("Generation VI", "Pokémon", "Wild Pokémon"):
                if anchor in path:
                    path = path[len(path) - path[::-1].index(anchor):]
                    break
            else:
                path = []
            raw_method = plain(pa[4])
            kind = self.div_kind(div)
            if kind == "floor":
                path = path + [div]
            method = BP_METHODS.get(raw_method.lower())
            if method is None and re.fullmatch(r"B?\d*F(?:-B?\d+F)?", raw_method):
                method = "land"  # a floor name in the method column (Sky Pillar)
            if kind in ("horde", "long_grass", "underwater", "rock_smash") and method:
                method = {"horde": "horde", "long_grass": "tall_grass", "underwater": "seaweed", "rock_smash": "rock_smash"}[kind]
            rate_s = pa[6]
            m = re.match(r"\{\{tt\|([^|}]*)", rate_s)
            rate_s = plain(m.group(1) if m else rate_s.split("<")[0])
            mr = re.fullmatch(r"(~?)(\d+)%", rate_s.strip())
            lv = [int(x) for x in re.findall(r"\d+", plain(pa[5]))]
            named_args = named(args)
            rows.append({"area": " ".join(path).strip(), "div": div, "method": method, "raw_method": raw_method,
                         "species": self.species_by_name(pa[1]), "versions": [pa[2].strip().lower() == "yes", pa[3].strip().lower() == "yes"],
                         "min": min(lv) if lv else None, "max": max(lv) if lv else None,
                         "rate": int(mr.group(2)) if mr else None, "approx": bool(mr and mr.group(1)), "rate_text": rate_s,
                         "tradenum": named_args.get("tradenum")})
        return rows

    @staticmethod
    def div_kind(div):
        d = div.lower()
        if "hidden pokémon" in d or "dexnav" in d:
            return "dexnav"
        if "swarm" in d:
            return "swarm"
        if re.fullmatch(r"slot \d", d):
            return "safari"
        if "horde" in d:
            return "horde"
        if d == "long grass":
            return "long_grass"
        if d == "underwater":
            return "underwater"
        if d == "rock smash":
            return "rock_smash"
        if re.search(r"special|gift|partner|trade", d):
            return "special"
        if re.fullmatch(r"(?:b?\d+f(?:-b?\d+f)?|entrance|basement)", d):
            return "floor"
        return "normal"

    # ------------------------------------------------------------ places and wild tables
    def method_requires(self, vg, method):
        rod = {"old_rod": ["item:old_rod"], "good_rod": ["item:good_rod"], "super_rod": ["item:super_rod"]}
        if method in rod:
            return rod[method]
        return {"surf": ["field_move:surf"], "seaweed": ["field_move:dive"], "sand": ["item:go_goggles"],
                "rock_smash": ["item:tm94"] if vg == "x_y" else ["field_move:rock_smash"]}.get(method, [])

    def table(self, vg, method, species, ctx, source, conds=None):
        total = sum(x["rate"] for x in species)
        rec = OrderedDict(method=method)
        if conds:
            rec["conditions"] = conds
        rec["requires"] = self.method_requires(vg, method)
        rec["species"] = species
        notes = []
        if total != 100:
            rec["approximate"] = True
            notes.append(f"{source}'s rates for this table add up to {total}%; they are scaled to 100.")
            for x, share in zip(species, apportion([max(1, x["rate"]) for x in species], 100)):
                x["rate"] = share
            self.report.setdefault(f"{vg}: tables scaled to 100", []).append(f"{ctx} {method} ({total})")
        if method in METHOD_NOTES:
            notes.append(METHOD_NOTES[method])
        if notes:
            rec["notes"] = " ".join(notes)
        return rec

    def api_area_rows(self, la, version):
        """One PokeAPI area's rows for a version: ({method: [row]}, [special], {slot: [species]})."""
        by_method, specials, safari = defaultdict(list), [], defaultdict(list)
        for pe in la["pokemon_encounters"]:
            sp = pe["pokemon"]["name"]
            for vd in pe["version_details"]:
                if vd["version"]["name"] != version:
                    continue
                for e in vd["encounter_details"]:
                    m = e["method"]["name"]
                    conds = [c["name"] for c in e["condition_values"]]
                    slot = [c for c in conds if c.startswith("friend-safari-slot")]
                    if slot:
                        safari[slot[0]].append(self.api_species(sp))
                    elif m in ("gift", "gift-egg", "static", "devon-scope"):
                        specials.append({"method": m, "species": sp, "level": e["min_level"], "conds": conds, "area": la["name"]})
                    elif m == "berry-trees":
                        continue
                    elif m in API_METHODS:
                        other = [c for c in conds if not c.startswith("trash-can")]
                        if other:
                            raise SystemExit(f"{la['name']}: unhandled condition {other}")
                        by_method[API_METHODS[m]].append({"species": self.api_species(sp), "rate": e["chance"],
                                                          "min_level": e["min_level"], "max_level": e["max_level"]})
                    else:
                        raise SystemExit(f"{la['name']}: unhandled method {m}")
        return by_method, specials, safari

    def area_id(self, api_area, api_loc, pid, i, n):
        if n == 1:
            return pid
        rest = api_area.removeprefix(api_loc).strip("-")
        m = re.fullmatch(r"unknown-area-(\d+)", rest)
        return f"{pid}_{i + 1}" if m else f"{pid}_{snake(rest)}"

    def area_name(self, name, api_area, api_loc, i, n):
        if n == 1:
            return name
        rest = api_area.removeprefix(api_loc).strip("-")
        if re.fullmatch(r"unknown-area-(\d+)", rest):
            return f"{name} (part {i + 1})"
        return f"{name} ({rest.replace('-', ' ').replace('b1f', 'B1F').replace('b2f', 'B2F').replace('b3f', 'B3F').replace('b4f', 'B4F').replace('1f', '1F').replace('3f', '3F').replace('5f', '5F')})"

    def build_places(self, game):
        vg = C.GAMES[game]["vg"]
        version = G.VERSIONS[game]
        vi = 0 if game in ("x", "omega_ruby") else 1
        region = self.j("region", G.REGIONS[vg])
        loc_id = {l["name"]: tail_id(l["url"]) for l in region["locations"]}
        locations, encounters, specials_raw, trades = [], [], [], []
        used = set()
        safari_api = defaultdict(set)
        xcheck = []
        for pid, name, kind, api_locs, page, requires, postgame in C.PLACES[vg]:
            name = C.PLACE_NAMES.get((game, pid), name)
            page = C.PLACE_PAGES.get((game, pid), page)
            areas, enc_areas = [], []
            api_tables = defaultdict(lambda: defaultdict(list))  # area → method → rows
            api_area_meta = []
            for al in api_locs:
                used.add(al)
                loc = self.j("location", loc_id[al])
                las = sorted(loc["areas"], key=lambda a: tail_id(a["url"]))
                for i, a in enumerate(las):
                    la = self.j("location-area", tail_id(a["url"]))
                    rows, specials, safari = self.api_area_rows(la, version)
                    aid = self.area_id(a["name"], al, pid, i, len(las)) if len(api_locs) == 1 else self.area_id(a["name"], "", pid, i, 2)
                    for s in specials:
                        s.update(location=pid, area_id=aid)
                    specials_raw += specials
                    for k, v in safari.items():
                        safari_api[k] |= set(v)
                    for m, r in rows.items():
                        api_tables[aid][m] += r
                    here = any(vd["version"]["name"] == version for pe in la["pokemon_encounters"] for vd in pe["version_details"])
                    if here or len(las) == 1:
                        api_area_meta.append((aid, self.area_name(name, a["name"], al, i, len(las)) if len(api_locs) == 1 else name, a["name"]))
            bp = self.bp_rows(page, vg) if page else []
            for r in bp:
                if r["raw_method"] == "Trade" and r["versions"][vi] and r["tradenum"] and r["tradenum"].strip("0"):
                    trades.append((pid, r))
            mine = [r for r in bp if r["versions"][vi]]
            if vg == "x_y":
                # PokeAPI's tables; Bulbapedia's species per method as the check.
                for aid, aname, amap in api_area_meta:
                    rough = api_tables[aid].get("rough_terrain")
                    if rough:
                        said = Counter(r["raw_method"] for r in mine if r["species"] in {x["species"] for x in rough} and r["raw_method"] in TERRAIN)
                        if said:
                            m = TERRAIN[said.most_common(1)[0][0]]
                            api_tables[aid][m] = api_tables[aid].pop("rough_terrain")
                            self.report.setdefault(f"{game}: PokeAPI rough terrain read as Bulbapedia's", []).append(f"{aid} → {m}")
                    tables = [self.table(vg, m, aggregate(api_tables[aid][m]), aid, "PokeAPI") for m in METHOD_ORDER if api_tables[aid].get(m)]
                    if tables:
                        encounters.append(OrderedDict(area=aid, location=pid, variant="default", requires=[], methods=tables))
                        enc_areas.append(aid)
                    areas.append(OrderedDict(id=aid, name=aname, map=amap, has_wild_encounters=bool(tables)))
                if pid != "friend_safari":
                    xcheck.append(self.compare(pid, {m: {s["species"] for a in api_tables.values() for s in a.get(m, [])} for m in METHOD_ORDER},
                                               mine))
            else:
                areas, enc_areas, encs, notes = self.oras_tables(game, vg, pid, name, mine, api_tables, api_area_meta)
                encounters += encs
                xcheck.append(self.compare(pid, {m: {s["species"] for a in api_tables.values() for s in a.get(m, [])} for m in METHOD_ORDER},
                                           mine, oras=True))
            dexnav = sorted({r["species"] for r in mine if self.div_kind(r["div"]) == "dexnav" or (r["rate"] is None and r["method"])}, key=self.species_num.get)
            loc = OrderedDict(id=pid, name=name, region=C.REGION[vg][0] if kind != "event" else "event", kind=kind,
                              requires=list(requires), postgame=postgame, encounter_areas=enc_areas, areas=areas)
            if dexnav and vg != "x_y":
                loc["notes"] = ("Only as hidden Pokémon (DexNav): " + ", ".join(self.species_name(s) for s in dexnav) +
                                ". They are not in the wild tables.")
            locations.append(loc)
        for l in region["locations"]:
            if l["name"] in used or l["name"] in ("roaming-kalos", "kalos-berry-fields", "friend-safari"):
                continue
            loc = self.j("location", tail_id(l["url"]))
            for a in loc["areas"]:
                la = self.j("location-area", tail_id(a["url"]))
                if any(vd["version"]["name"] == version for pe in la["pokemon_encounters"] for vd in pe["version_details"]):
                    raise SystemExit(f"{game}: PokeAPI place {l['name']} ({a['name']}) has Pokémon but is not in gen6_curated.PLACES")
        if vg == "x_y":
            fs = self.j("location", loc_id["friend-safari"])
            for a in fs["areas"]:
                _, _, safari = self.api_area_rows(self.j("location-area", tail_id(a["url"])), version)
                for k, v in safari.items():
                    safari_api[k] |= set(v)
            rl = self.j("location", loc_id["roaming-kalos"])
            for a in rl["areas"]:
                _, sp, _ = self.api_area_rows(self.j("location-area", tail_id(a["url"])), version)
                self.roamers = sp
        self.safari_api = safari_api
        same = sum(1 for c in xcheck if c is None)
        self.report[f"{game}: places whose wild species agree, PokeAPI vs Bulbapedia"] = f"{same}/{len(xcheck)}"
        diffs = [c for c in xcheck if c]
        if diffs:
            self.report[f"{game}: wild species differences"] = diffs
        return locations, encounters, specials_raw, trades

    def compare(self, pid, api, bp_rows, oras=False):
        """Species per method, PokeAPI vs Bulbapedia; None when they agree on every method both have (ORAS: hordes and every table PokeAPI has)."""
        cls = lambda m: "land" if m in ("land", "tall_grass", "swamp", "snow", "sand", "rough_terrain") else m  # noqa: E731
        bp = defaultdict(set)
        for r in bp_rows:
            if r["method"] and self.div_kind(r["div"]) in WILD_DIVS and r["rate"] is not None:
                bp[cls(r["method"])].add(r["species"])
        a = defaultdict(set)
        for m, s in api.items():
            if s:
                a[cls(m)] |= s
        out = []
        for m in sorted(set(a) | set(bp)):
            if oras and m not in a:
                continue
            if a.get(m, set()) != bp.get(m, set()):
                out.append(f"{m}: PokeAPI-only {sorted(a.get(m, set()) - bp.get(m, set()))}, Bulbapedia-only {sorted(bp.get(m, set()) - a.get(m, set()))}")
        return f"{pid}: " + "; ".join(out) if out else None

    def oras_tables(self, game, vg, pid, name, rows, api_tables, api_meta):
        """Bulbapedia's tables, one area per page section; PokeAPI's table where Bulbapedia has none for a method."""
        normal = [r for r in rows if r["method"] and self.div_kind(r["div"]) in WILD_DIVS and r["rate"] is not None and r["min"] is not None]
        labels = list(OrderedDict.fromkeys(r["area"] for r in normal)) or [""]
        areas, enc_areas, encs = [], [], []
        for i, label in enumerate(labels):
            aid = pid if len(labels) == 1 else f"{pid}_{snake(re.sub(r'[^a-z0-9]+', '-', label.lower()).strip('-'))}"
            aname = name if len(labels) == 1 else f"{name} ({label})"
            by, raw = defaultdict(list), defaultdict(lambda: defaultdict(list))
            for r in normal:
                if r["area"] == label:
                    by[r["method"]].append({"species": r["species"], "rate": r["rate"], "min_level": r["min"], "max_level": r["max"]})
                    raw[r["method"]][r["raw_method"]].append((r["species"], r["rate"]))
            for m, groups in raw.items():
                # Bulbapedia repeats a horde table under each terrain it happens in (grass and long grass): one copy.
                if m == "horde" and len(groups) > 1 and len({tuple(sorted(g)) for g in groups.values()}) == 1:
                    keep = next(iter(groups))
                    by[m] = [x for x, r in zip(by[m], [r for r in normal if r["area"] == label and r["method"] == m]) if r["raw_method"] == keep]
            tables = [self.table(vg, m, aggregate(by[m]), aid, "Bulbapedia") for m in METHOD_ORDER if by.get(m)]
            if len(labels) == 1:
                have = {t["method"] for t in tables}
                for m in METHOD_ORDER:
                    api_rows = [x for a in api_tables.values() for x in a.get(m, [])]
                    if m not in have and api_rows:
                        t = self.table(vg, m, aggregate(api_rows), aid, "PokeAPI")
                        t["notes"] = (t.get("notes", "") + " From PokeAPI: Bulbapedia has no such table here.").strip()
                        tables.append(t)
                        self.report.setdefault(f"{game}: PokeAPI tables used where Bulbapedia has none", []).append(f"{pid} {m}")
                tables.sort(key=lambda t: METHOD_ORDER.index(t["method"]))
            if tables:
                encs.append(OrderedDict(area=aid, location=pid, variant="default", requires=[], methods=tables))
                enc_areas.append(aid)
            areas.append(OrderedDict(id=aid, name=aname, map=api_meta[i][2] if i < len(api_meta) else None, has_wild_encounters=bool(tables)))
        if len(labels) > 1 and any(api_tables.values()):
            self.report.setdefault(f"{game}: places with several Bulbapedia sections (PokeAPI rows used as a check only)", []).append(pid)
        return areas, enc_areas, encs, None

    def species_name(self, sid):
        return self.species["x_y"][self.species_num[sid] - 1]["name"]


    # ------------------------------------------------------------ specials
    CHOICES = {"fennekin": "chespin", "froakie": "chespin", "charmander": "bulbasaur", "squirtle": "bulbasaur",
               "cyndaquil": "chikorita", "totodile": "chikorita", "chimchar": "turtwig", "piplup": "turtwig",
               "tepig": "snivy", "oshawott": "snivy", "torchic": "treecko", "mudkip": "treecko"}

    def build_specials(self, game, raw, trades, locations):
        vg = C.GAMES[game]["vg"]
        cur = C.SPECIAL[vg]
        loc_req = {l["id"]: l["requires"] for l in locations}
        out = OrderedDict()
        for s in raw:
            m, sid = s["method"], self.api_species(s["species"])
            key = next((k for k in ((m, s["species"]), (m, sid), (m, self.CHOICES.get(sid))) if k in cur), None)
            if key is None:
                raise SystemExit(f"{game}: PokeAPI {m} {s['species']} ({s['area']}) has no entry in gen6_curated.SPECIAL")
            spec = cur[key]
            if spec is None:
                continue
            xid, name, req, opts = spec
            rec = out.get(xid)
            if rec is None:
                typ = opts.get("type") or {"gift": "gift", "gift-egg": "egg", "static": "static", "devon-scope": "static"}[m]
                rec = OrderedDict(id=xid, type=typ, name=name, location=s["location"], area=s["area_id"], species=sid, level=s["level"])
                if opts.get("choice_group"):
                    rec["choice_group"] = opts["choice_group"]
                rec["requires"] = sorted(set(loc_req.get(s["location"], []) + list(req)))
                for k in ("legendary", "event_only", "uncatchable"):
                    if opts.get(k):
                        rec[k] = True
                rec["notes"] = opts.get("notes", "")
                rec["source"] = {"pokeapi": f"location-area {s['area']} ({m})"}
                out[xid] = rec
            elif sid != rec.get("species") and sid not in rec.get("species_options", []):
                opts_l = rec.pop("species_options", None) or [rec.pop("species")]
                rec["species_options"] = opts_l + [sid]
        fixed = []
        for rec in out.values():
            r2 = OrderedDict((k, rec[k]) for k in ("id", "type", "name", "location", "area", "species", "species_options") if k in rec)
            r2.update((k, v) for k, v in rec.items() if k not in r2)
            fixed.append(r2)
        for games, xid, name, typ, sp, lvl, loc, req, opts in C.EXTRA_SPECIALS:
            if game not in games:
                continue
            rec = OrderedDict(id=xid, type=typ, name=name, location=loc, area=loc)
            rec["species_options" if isinstance(sp, list) else "species"] = sp
            rec.update(level=lvl)
            if opts.get("choice_group"):
                rec["choice_group"] = opts["choice_group"]
            rec.update(requires=sorted(set(loc_req[loc] + list(req))), notes=opts["notes"],
                       source={"curated": "gen6_curated.EXTRA_SPECIALS", "bulbapedia": opts.get("bulbapedia", "")})
            fixed.append(rec)
        seen = set()
        for pid, r in trades:
            sid = r["species"]
            if sid in seen:
                continue
            seen.add(sid)
            want = self.species_by_num[int(r["tradenum"])]
            fixed.append(OrderedDict(id=f"trade_{sid}", type="trade", name=f"Trade for {self.species_name(sid)}", location=pid, area=None,
                                     species=sid, level=r["min"], requested_species=want, requires=list(loc_req[pid]),
                                     notes=f"An in-game trade: your {self.species_name(want)} for {self.species_name(sid)}.",
                                     source={"bulbapedia": "catch table, Trade row"}))
        if vg == "x_y":
            fixed += self.xy_specials(game, loc_req)
        areas = {l["id"]: {a["id"] for a in l["areas"]} for l in locations}
        for r in fixed:
            if r.get("location") and r.get("area") not in areas[r["location"]]:
                r["area"] = r["location"] if r["location"] in areas[r["location"]] else None  # Bulbapedia's sections are the areas here
        order = {l["id"]: i for i, l in enumerate(locations)}
        fixed.sort(key=lambda r: order.get(r.get("location"), 10 ** 6))
        return fixed

    def xy_specials(self, game, loc_req):
        out = []
        # The roaming bird: one per starter, roaming Kalos after the Hall of Fame, then waiting in the Sea Spirit's Den.
        by_starter = {}
        for s in self.roamers:
            st = next(c.removeprefix("starter-") for c in s["conds"] if c.startswith("starter-"))
            by_starter[st] = (self.api_species(s["species"]), s["level"])
        if {k: v[0] for k, v in by_starter.items()} != C.ROAMING_BIRD:
            raise SystemExit(f"roaming birds: PokeAPI {by_starter}, curated {C.ROAMING_BIRD}")
        routes = [l for l in loc_req if l.startswith("route_")]
        for st, (sp, lvl) in by_starter.items():
            out.append(OrderedDict(id=f"roaming_{sp}", type="roamer", name=self.species_name(sp), location=None, area=None, species=sp,
                                   level=lvl, roam_locations=routes, roam_areas=[], condition={"player_starter": st},
                                   requires=list(C.POST), legendary=True,
                                   notes=(f"With {self.species_name(st)} as your starter: after the Hall of Fame it flies across Kalos's routes; "
                                          "after you have met it 11 times it waits in the Sea Spirit's Den (Lv70)."),
                                   source={"pokeapi": "location-area roaming-kalos-area, sea-spirits-den-area"}))
        # The Friend Safari: three species of one type per friend.
        api = set().union(*self.safari_api.values())
        page = self.bp_rows("Friend Safari", "x_y")
        bp = {r["species"] for r in page}
        if api != bp:
            self.report["Friend Safari: PokeAPI vs Bulbapedia"] = f"PokeAPI-only {sorted(api - bp)}, Bulbapedia-only {sorted(bp - api)}"
        opts = sorted(api | bp, key=self.species_num.get)
        out.append(OrderedDict(id="friend_safari", type="static", name="Friend Safari", location="friend_safari", area=None,
                               species_options=opts, level=30, requires=list(loc_req["friend_safari"]), approximate=True,
                               notes=("Each friend registered on your 3DS opens a safari of one type with two or three of these species "
                                      "(Lv30), chosen by their friend code. Which ones you can meet depends on your friends, so this is "
                                      "every species any safari can hold."),
                               source={"pokeapi": "location friend-safari", "bulbapedia": "Friend Safari"}))
        return out

    # ------------------------------------------------------------ bosses
    def bp_parties(self, title, vg):
        if not hasattr(self, "_parties"):
            self._parties = {}
        if title not in self._parties:
            self._parties[title] = parties(self.bp.text(title))
        tags = ("xy", "xandy") if vg == "x_y" else ("oras", "omegaruby", "alphasapphire")
        short = {"x", "y"} if vg == "x_y" else {"or", "as"}

        def ours(p):
            g = norm(plain(p["head"].get("game", "")))
            return g in short or any(t in g for t in tags)

        return [p for p in self._parties[title] if ours(p)]

    def bp_member(self, vg, m):
        sid = self.species_by_name(m["species"])
        lvl = int(re.findall(r"\d+", m["level"] or "0")[0])
        moves = []
        for name in m["moves"]:
            mid = self.move_norm.get(norm(name))
            if not mid:
                raise SystemExit(f"Bulbapedia move {name!r} has no id")
            moves.append(mid)
        rec = OrderedDict(species=sid, level=lvl, moves=moves or self.default_moves(vg, sid, lvl), moves_custom=bool(moves), iv=None)
        ab = m.get("ability")
        rec["ability"] = self.ability_norm.get(norm(ab)) if ab else None
        g = (m.get("gender") or "").lower()
        rec["gender"] = "male" if g in ("male", "♂", "m") else "female" if g in ("female", "♀", "f") else None
        rec["nature"] = None
        if m.get("held"):
            iid = self.item_by_norm.get(norm(m["held"]))
            if iid:
                rec["held_item"] = iid
            else:
                self.warn(f"Bulbapedia held item {m['held']!r} has no id")
        return rec

    def nz_member(self, vg, p):
        sid = self.api_species(p["species"])
        rec = OrderedDict(species=sid, level=p["level"], moves=[self.api_move(m) for m in p["moves"]] or self.default_moves(vg, sid, p["level"]),
                          moves_custom=bool(p["moves"]), iv=None, ability=self.ability_api.get(p["ability"]) if p["ability"] else None,
                          gender=None, nature=None)
        if p.get("item"):
            iid = snake(p["item"])
            if iid in self.item_by_id:
                rec["held_item"] = iid
        return rec

    def match(self, vg, party, pages):
        want = Counter((self.api_species(p["species"]), p["level"]) for p in party)
        cands = [(t, x) for t in pages for x in self.bp_parties(t, vg)]
        key = lambda x: Counter((self.species_by_name(m["species"]), int(re.findall(r"\d+", m["level"] or "0")[0])) for m in x["pokemon"])  # noqa: E731
        single = [[c] for c in cands if key(c[1]) == want]
        if single:
            return single
        pairs = []
        for i, a in enumerate(cands):
            for b in cands[i + 1:]:
                if key(a[1]) + key(b[1]) == want:
                    pairs.append([a, b])
        return pairs

    def load_leagues(self):
        self.leagues = {}
        for vg, name in (("x_y", "xy"), ("omega_ruby_alpha_sapphire", "oras")):
            self.leagues[vg] = OrderedDict((sec, (title, party)) for sec, title, party in G.league(self.nz, name))
        self.move_norm = {norm(m["name"]): m["id"] for m in self.moves}
        self.move_norm.update({norm(m["id"]): m["id"] for m in self.moves})
        self.ability_norm = {norm(a["name"]): a["id"] for a in self.abilities}

    def nz_variants(self, vg, sec):
        title, party = self.leagues[vg][sec]
        tags = {p["starter"] for p in party if p["starter"]}
        if not tags:
            return [(None, party)]
        return [(C.STARTER_TYPE[vg][t], [p for p in party if not p["starter"] or p["starter"] == t]) for t in ("grass", "fire", "water")]

    def build_bosses(self, game, locations):
        vg = C.GAMES[game]["vg"]
        first = game in ("x", "omega_ruby")
        place_name = {l["id"]: l["name"] for l in locations}
        players = [p["id"] for p in C.PLAYERS[vg]]
        trainers, bosses, diffs, unmatched, placed = OrderedDict(), [], [], [], []
        for bid, name, kind, place, nz_ids, opts in C.BOSSES[vg]:
            sec = nz_ids[0] if len(nz_ids) == 1 or first else nz_ids[1]
            names = opts.get("names", {})
            by_player = names and set(names) <= set(players)
            label = names.get(game, name) if not by_player else name
            variants = []
            for starter, party in self.nz_variants(vg, sec):
                pick = C.BOSS_BP_PICK[vg].get(bid)
                if pick:
                    hits = [[(pick[0], x)] for x in self.bp_parties(pick[0], vg) if any(pick[1] in h for h in x["path"])][:1]
                    if not hits:
                        raise SystemExit(f"{bid}: no Bulbapedia party under {pick[1]!r}")
                else:
                    hits = self.match(vg, party, opts.get("bp", []))
                if hits:
                    group = hits[0]
                    members = [self.bp_member(vg, m) for _, x in group for m in x["pokemon"]]
                    for _, x in group:
                        loc = plain(x["head"].get("locationname") or x["head"].get("location", ""))
                        placed.append(f"{bid}: Bulbapedia '{loc}', here {place_name[place]}")
                    nz = {self.api_species(p["species"]): [self.api_move(mv) for mv in p["moves"]] for p in party}
                    for mm in members:
                        if mm["moves_custom"] and nz.get(mm["species"]) and sorted(nz[mm["species"]]) != sorted(mm["moves"]):
                            diffs.append(f"{bid} {mm['species']}: Bulbapedia {mm['moves']}, nuzlocke.app {nz[mm['species']]}")
                    source = {"bulbapedia": ", ".join(t for t, _ in group), "nuzlocke_data": f"leagues/{'xy' if vg == 'x_y' else 'oras'}.txt --{sec}"}
                    double = opts.get("double", False) or len(group) > 1
                else:
                    unmatched.append(f"{bid} ({sec}, {starter})")
                    members = [self.nz_member(vg, p) for p in party]
                    source = {"nuzlocke_data": f"leagues/{'xy' if vg == 'x_y' else 'oras'}.txt --{sec}"}
                    double = opts.get("double", False)
                for player in (players if by_player else [None]):
                    tname = (names[player] if player else label).split(" (")[0]
                    tid = "_".join(x for x in (norm(tname) if player else None, bid, starter) if x)
                    if tid not in trainers:
                        trainers[tid] = OrderedDict(
                            id=tid, name=tname, class_id=kind,
                            class_name=C.EVIL_TEAM[game] if kind == "evil_team" else CLASS_NAME[kind], location=place, area=None,
                            double_battle=double, is_boss=True, items=[], max_level=max(m["level"] for m in members), party=members,
                            source=source)
                    v = OrderedDict(player_starter=starter)
                    if player:
                        v["player"] = player
                    v.update(trainer=tid, max_level=trainers[tid]["max_level"], party_size=len(members))
                    variants.append(v)
            rec = OrderedDict(id=bid, name=label, kind=kind, location=place, area=None)
            if opts.get("badge"):
                rec["badge"] = opts["badge"]
                rec["gym"] = place
            for k in ("optional", "postgame"):
                if opts.get(k):
                    rec[k] = True
            rec["nzsav"] = sec
            rec["level_cap"] = max(v["max_level"] for v in variants)
            rec["variants"] = variants
            note = " ".join(x for x in (opts.get("notes"), (C.BOSS_BP_PICK[vg].get(bid) or (None, None, None))[2]) if x)
            if note:
                rec["notes"] = note
            bosses.append(rec)
        self.report[f"{game}: boss teams matched to a Bulbapedia party"] = f"{sum(1 for b in bosses for v in b['variants']) - len(unmatched)} variants; unmatched {unmatched}"
        self.report[f"{game}: boss moves differing Bulbapedia vs nuzlocke.app"] = len(diffs)
        if diffs:
            self.report[f"{game}: boss move differences"] = diffs
        self.placed = placed
        unexplained = [u for u in unmatched if u.split(" ")[0] not in C.BOSS_NZ_ONLY.get(vg, {})]
        if unexplained:
            raise SystemExit(f"{game}: bosses with no matching Bulbapedia party: {unexplained}")
        for b in bosses:
            if any(u.startswith(b["id"] + " ") for u in unmatched):
                b["notes"] = (b.get("notes", "") + " " + C.BOSS_NZ_ONLY[vg][b["id"]]).strip()
        return list(trainers.values()), bosses

    # ------------------------------------------------------------ items, timeline
    def item_locations(self, game, locations):
        vg = C.GAMES[game]["vg"]
        loc_req = {l["id"]: l["requires"] for l in locations}
        out = []
        for item, place, req, hint in C.KEY_GIFTS[vg]:
            if place not in loc_req:
                raise SystemExit(f"{game}: {item} given at unknown place {place}")
            if item not in self.item_by_id:
                raise SystemExit(f"{game}: unknown item {item}")
            out.append(OrderedDict(item=item, quantity=1, method="gift", location=place, area=None,
                                   requires=sorted(set(loc_req[place] + req)), hint=hint, source={"curated": "gen6_curated.KEY_GIFTS (Bulbapedia)"}))
        return out

    def timeline(self, vg, locations, bosses):
        # A boss follows its place's first visit, unless the curated table says it comes after another
        # boss: a gym in a city you pass through early (Clemont in Lumiose City), or a postgame fight.
        after = {bid: opts["after"] for bid, _, _, _, _, opts in C.BOSSES[vg] if opts.get("after")}
        by_place, by_boss = defaultdict(list), defaultdict(list)
        for b in bosses:
            (by_boss[after[b["id"]]] if b["id"] in after else by_place[b["location"]]).append(b)
        tl, n = [], 0

        def place_boss(b):
            nonlocal n
            n += 10
            b["order"] = n
            tl.append(OrderedDict(type="boss", id=b["id"], order=n))
            for later in by_boss.pop(b["id"], []):
                place_boss(later)

        for l in locations:
            n += 10
            l["order"] = n
            tl.append(OrderedDict(type="location", id=l["id"], order=n))
            for b in by_place.pop(l["id"], []):
                place_boss(b)
        if by_place or by_boss:
            raise SystemExit(f"bosses at unknown places or after unknown bosses: {dict(by_place)} {dict(by_boss)}")
        bosses.sort(key=lambda b: b["order"])
        return tl

    # ------------------------------------------------------------ games
    def game_json(self, game, status, locations, encounters, specials, bosses, trainers, timeline, item_locs):
        vg = C.GAMES[game]["vg"]
        badges = [OrderedDict(id=i, num=n + 1, name=nm, leader=leader, boss=boss) for n, (i, nm, leader, boss) in enumerate(C.BADGES[vg])]
        field = OrderedDict((fm, OrderedDict(requires=[f"item:{hm}", f"badge:{badge}"], badge=badge, hm=hm)) for fm, (hm, badge) in C.HMS[vg].items())
        used = []
        for e in encounters:
            for m in e["methods"]:
                if m["method"] not in used:
                    used.append(m["method"])
        methods = [OrderedDict(id=m, requires=self.method_requires(vg, m)) for m in METHOD_ORDER if m in used]
        for m in methods:
            if m["id"] in METHOD_NOTES:
                m["notes"] = METHOD_NOTES[m["id"]]
        src = self.lock
        g = OrderedDict(**header("game", game), id=game, name=C.GAMES[game]["name"], generation=6, region=C.REGION[vg][0], status=status,
                        version_group=vg, shared_data=f"shared/{vg}", counterpart=C.GAMES[game]["counterpart"], evil_team=C.EVIL_TEAM[game],
                        starters=C.STARTERS[vg], players=C.PLAYERS[vg], badges=badges, field_moves=field, story_flags=C.STORY_FLAGS[vg],
                        encounter_methods=methods, timeline=timeline,
                        files=OrderedDict(species="species.json", learnsets="learnsets.json", tutors="tutors.json", locations="locations.json",
                                          encounters="encounters.json", special_encounters="special_encounters.json", items="items.json",
                                          item_locations="item_locations.json", trainers="trainers.json", bosses="bosses.json",
                                          sprites=f"../../{SPRITES}/sprites/"),
                        counts=OrderedDict(species=len(self.species[vg]), locations=len(locations),
                                           encounter_tables=sum(len(e["methods"]) for e in encounters), special_encounters=len(specials),
                                           items=len(self.items), item_locations=len(item_locs), trainers=len(trainers), bosses=len(bosses), tutors=0),
                        notes=" ".join([GAME_NOTES[vg], C.MEGA_NOTE[vg]]),
                        rule_hints=C.RULE_HINTS[vg],
                        sources=[
                            {"id": "pokeapi", "url": src["pokeapi"]["url"], "commit": src["pokeapi"]["commit"],
                             "role": ("species, moves, abilities, items, TMs and learnsets (rewound to Generation VI); gifts and statics; "
                                      + ("the wild tables" if vg == "x_y" else "the hordes and the few other tables it has, as a check on Bulbapedia's"))},
                            {"id": "bulbapedia", "url": "https://bulbapedia.bulbagarden.net",
                             "role": ("each place's wild table at a pinned revision (tools/data/gen6_bulbapedia.lock.json): "
                                      + ("the check on PokeAPI's" if vg == "x_y" else "the wild tables")
                                      + "; the bosses' parties; in-game trades. CC BY-NC-SA: facts only, cited")},
                            {"id": "nuzlocke_data", "url": src["nuzlocke_data"]["url"], "commit": src["nuzlocke_data"]["commit"],
                             "role": "which battles are bosses, their order and nuzlocke.app ids; the second source for their teams"},
                            {"id": "pokeapi_sprites", "url": src["gen6"]["pokeapi_sprites"]["url"], "commit": src["gen6"]["pokeapi_sprites"]["commit"],
                             "role": "fronts and box icons of species 650-721 (Black and White-style fronts by the Smogon sprite project); 1-649 reuse Generation V's"},
                            {"id": "smogon_sets", "url": src["gen6"]["smogon_sets"]["url"], "commit": src["gen6"]["smogon_sets"]["commit"],
                             "role": "recommended sets (data/sets/gen6.json)"},
                        ])
        return g

    def finish_species(self, built):
        pools = {}
        for game, (locations, encounters, specials, *_rest) in built.items():
            vg = C.GAMES[game]["vg"]
            got = set(C.STARTERS[vg])
            for e in encounters:
                for m in e["methods"]:
                    got |= {s["species"] for s in m["species"]}
            for r in specials:
                if r.get("event_only") or r.get("approximate"):  # the Friend Safari: which species depends on your friends
                    continue
                got |= {r["species"]} if r.get("species") else set(r.get("species_options", []))
            pools[game] = got
        self.game_species = {}
        for game in built:
            vg = C.GAMES[game]["vg"]
            other = C.GAMES[game]["counterpart"]
            recs = json.loads(json.dumps(self.species[vg]), object_pairs_hook=OrderedDict)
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
                x["sprites"] = self.sprites[x["id"]]
            self.game_species[game] = recs

    def write_game(self, game, status, data):
        d = OUT / "games" / game
        if d.exists():
            import shutil
            shutil.rmtree(d)
        d.mkdir(parents=True)
        vg = C.GAMES[game]["vg"]
        locations, encounters, specials, trainers, bosses, timeline, item_locs = data
        region, rname = C.REGION[vg]
        dump(d / "species.json", OrderedDict(**header("species", game), species=self.game_species[game]))
        dump(d / "learnsets.json", OrderedDict(**header("learnsets", game), learnsets=self.learnsets[vg]))
        dump(d / "tutors.json", OrderedDict(**header("tutors", game), tutors=[]))
        dump(d / "locations.json", OrderedDict(**header("locations", game), regions=[{"id": region, "name": rname}, {"id": "event", "name": "Event"}],
                                               locations=locations))
        dump(d / "encounters.json", OrderedDict(**header("encounters", game), encounters=encounters))
        dump(d / "special_encounters.json", OrderedDict(**header("special_encounters", game), special_encounters=specials))
        dump(d / "items.json", OrderedDict(**header("items", game), items=self.items_for(vg)))
        dump(d / "item_locations.json", OrderedDict(**header("item_locations", game), item_locations=item_locs))
        dump(d / "trainers.json", OrderedDict(**header("trainers", game), trainers=trainers))
        dump(d / "bosses.json", OrderedDict(**header("bosses", game), bosses=bosses))
        dump(d / "game.json", self.game_json(game, status, locations, encounters, specials, bosses, trainers, timeline, item_locs))


GAME_NOTES = {
    "x_y": ("Wild tables are PokeAPI's, checked place by place against Bulbapedia's. Hordes are their own tables. "
            "Flowers, rough terrain and the ambushes (ceiling drops, rustling bushes, dirt clouds, swooping Pokémon, shaking trash cans) "
            "are separate tables. Rock Smash is TM94 here, not an HM. Trainers: the bosses only; their teams are matched between "
            "nuzlocke.app and Bulbapedia. Berry trees, the Battle Maison and Kiloude's postgame rival battles are not modelled."),
    "omega_ruby_alpha_sapphire": ("Preview: no source gives the full wild tables in a form that two can confirm, so they are Bulbapedia's, "
                                  "with PokeAPI's hordes as the check. Pokémon found only with the DexNav are listed in each place's "
                                  "notes, not in its tables. Trainers: the bosses only; their teams are matched between nuzlocke.app and "
                                  "Bulbapedia. Mirage spots other than the story's are statics; soaring in the sky's flocks are not modelled."),
}


def main():
    b = Gen6()
    b.load_ids()
    b.build_shared()
    b.build_species()
    b.build_learnsets()
    b.load_leagues()
    b.build_sprites()
    built = OrderedDict()
    for game in C.GAMES:
        vg = C.GAMES[game]["vg"]
        locations, encounters, raw, trades = b.build_places(game)
        specials = b.build_specials(game, raw, trades, locations)
        trainers, bosses = b.build_bosses(game, locations)
        timeline = b.timeline(C.GAMES[game]["vg"], locations, bosses)
        item_locs = b.item_locations(game, locations)
        built[game] = (locations, encounters, specials, trainers, bosses, timeline, item_locs)
        b.report[f"{game}: boss placement"] = b.placed
    b.finish_species(built)
    for vg in G.VERSION_GROUPS:
        d = b.write_shared(vg)
        b.build_sets_file(vg, d)
    for game, data in built.items():
        b.write_game(game, C.STATUS[game], data)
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
