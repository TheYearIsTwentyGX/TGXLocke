#!/usr/bin/env python3
"""Builds data/games/{sun,moon,ultra_sun,ultra_moon}, data/shared/{sun_moon,ultra_sun_ultra_moon} and data/shared/gen7 (sprites).

    python3 -I tools/data/tgxdata/gen7.py    # once: caches the pinned sources (resumable)
    python3 -I tools/data/build_gen7.py      # offline from then on

Sources (tgxdata/gen7.py says what each is used for): PKHeX's dumps of the games' tables for
species, forms, learnsets, TM and tutor compatibility, evolutions and the gifts, statics, Island
Scan Pokémon and trades it knows; Bulbapedia's place pages (pinned revisions) for wild tables, day
and night, SOS allies, Island Scan days, gifts and trades, item placements and the boss teams;
PokeAPI for move data (rewound to Generation VII), text and the second learnset source; the
Project Pokémon trainer dump and SciresM's encounter dumps as cross-checks for Ultra Sun and Ultra
Moon; nuzlocke.app's files for boss ids and a further check. The output is contract v2
(docs/data-schema.md). Standard library only.
"""

import hashlib
import html
import json
import re
import sys
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from tgxdata import gen7 as G  # noqa: E402
from tgxdata import gen7_curated as C  # noqa: E402
from tgxdata import gen7_wiki as W  # noqa: E402
from tgxdata.pokeapi import GENERATIONS, tail_id  # noqa: E402
from tgxdata.smogon import build_sets  # noqa: E402
from tgxdata.typechart import chart, types as chart_types  # noqa: E402

REPO = HERE.parent.parent
OUT = REPO / "data"
SHARED = "shared/gen7"  # the sprites; moves, abilities, natures, types, TMs and sets are per version group, in shared/<vg>
SCHEMA_VERSION = 2
GEN = 7
TYPES = chart_types("gen6_plus")
# The games' own type numbers, as the personal table and the evolution table use them.
GAME_TYPES = ["normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel", "fire", "water", "grass", "electric",
              "psychic", "ice", "dragon", "dark", "fairy"]
GROWTH = ["medium_fast", "erratic", "fluctuating", "medium_slow", "fast", "slow"]
EGG_GROUPS = [None, "monster", "water_1", "bug", "flying", "field", "fairy", "grass", "human_like", "water_3", "mineral", "amorphous",
              "water_2", "ditto", "dragon", "undiscovered"]
STATS = ["hp", "atk", "def", "spe", "spa", "spd"]
TARGETS = {"selected-pokemon": "selected", "user": "user", "all-opponents": "adjacent_foes", "all-other-pokemon": "all_adjacent",
           "random-opponent": "random", "users-field": "user_side", "opponents-field": "foe_side", "entire-field": "field",
           "user-or-ally": "user_or_ally", "ally": "ally", "user-and-allies": "user_and_allies", "all-pokemon": "all",
           "specific-move": "selected", "selected-pokemon-me-first": "selected", "all-allies": "allies", "fainting-pokemon": "user"}
# Bulbapedia's catch-row methods → the contract's, with their base gates.
METHODS = {"Grass": "land", "Brown grass": "land", "Cave": "land", "Walking": "land", "Long grass": "tall_grass",
           "Yellow flowers": "yellow_flowers", "Red flowers": "red_flowers", "Sand": "sand", "Surf": "surf", "Fish": "fishing_rod",
           "Rustling grass": "rustling_grass", "Rustling bush": "rustling_bush", "Rustling tree": "rustling_tree",
           "Dirt cloud": "dust_cloud", "Sand cloud": "sand_cloud", "Shadow": "shadows", "Water splashes": "water_splashes",
           "Chase": "chase", "Berry pile": "berry_pile"}
METHOD_ORDER = ["land", "tall_grass", "yellow_flowers", "red_flowers", "sand", "surf", "fishing_rod", "fishing_bubbles",
                "rustling_grass", "rustling_bush", "rustling_tree", "dust_cloud", "sand_cloud", "shadows", "water_splashes", "chase",
                "berry_pile", "sos", "island_scan"]
METHOD_REQUIRES = {"surf": [C.SURF], "water_splashes": [C.SURF], "fishing_rod": [C.ROD], "fishing_bubbles": [C.ROD]}
METHOD_NOTES = {
    "tall_grass": "Long grass.",
    "fishing_bubbles": "Fishing at a bubbling spot: more Pokémon bite, and the rarer ones more often.",
    "rustling_grass": "Ambush: rustling grass; walk into it.",
    "rustling_bush": "Ambush: a rustling bush; walk into it.",
    "rustling_tree": "Ambush: a rustling tree; a Pokémon drops out when you walk under it.",
    "dust_cloud": "Ambush: a dirt cloud; walk into it.",
    "sand_cloud": "Ambush: a sand cloud; walk into it.",
    "shadows": "Ambush: a flying Pokémon's shadow; walk into it.",
    "water_splashes": "Ambush: water splashes; ride into them.",
    "chase": "A Pokémon that flees when you come near (Wimpod): corner it to battle.",
    "berry_pile": "A pile of Berries under a Berry tree: a Pokémon may be hiding in it.",
    "sos": ("SOS calls: allies called in by the wild Pokémon of this area. Each caller's allies are weighted by how often the caller "
            "appears, so the rates are an estimate. A Pokémon calls more often at low health or with an Adrenaline Orb."),
    "island_scan": "Island Scan: one Pokémon per island per weekday, found by the QR Scanner (100 points). It knows an egg move.",
}
CLASS_GYM = "Totem Pokémon"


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
    return re.sub(r"[^a-z0-9]", "", html.unescape(s or "").lower().replace("é", "e").replace("♀", "f").replace("♂", "m"))


def text(s):
    return re.sub(r"\s+", " ", (s or "").replace("­", "")).strip()


def english(names):
    return next((n["name"] for n in names if n["language"]["name"] == "en"), None)


def flavor(entries, vgs, key="flavor_text"):
    for vg in vgs:
        for e in entries:
            if e["language"]["name"] == "en" and e.get("version_group", {}).get("name") == vg:
                return text(e[key])
    return ""


def apportion(weights, total):
    s = sum(weights)
    exact = [w * total / s for w in weights]
    out = [int(x) for x in exact]
    for i in sorted(range(len(exact)), key=lambda i: -(exact[i] - out[i]))[:total - sum(out)]:
        out[i] += 1
    # a rare SOS ally (Bagon's Salamence, 0.5%) keeps 1%, taken from the largest share
    for i, w in enumerate(weights):
        if w > 0 and out[i] == 0:
            out[i] = 1
            out[max(range(len(out)), key=lambda j: out[j])] -= 1
    return out


def cs_list(src, name):
    """A ``ReadOnlySpan<ushort> name => [...]`` list from PKHeX's C# source."""
    m = re.search(name + r"\s*=>\s*\[(.*?)\]", src, re.S)
    if not m:
        raise SystemExit(f"PKHeX: no list {name}")
    return [int(x) for x in re.findall(r"\d+", re.sub(r"//[^\n]*", "", m.group(1)))]


class Gen7:
    def __init__(self):
        self.warnings = []
        self.report = OrderedDict()
        self.lock = G.lock()
        self.pin = G.pin()
        self.pk = G.PKHeX()
        self.api = G.pokeapi()
        self.bp = G.Bulbapedia()
        self.nz = G.nzdata()
        self.files = G.PinnedFiles()
        self.vg_order = {}
        for name, i in self.api.index("version-group").items():
            self.vg_order[name] = self.api.repo.json(self.api.path("version-group", i))["order"]

    def warn(self, msg):
        self.warnings.append(msg)

    def j(self, endpoint, ident):
        return self.api.repo.json(self.api.path(endpoint, ident))

    # ------------------------------------------------------------ ids
    def load_ids(self):
        gen6 = OUT / "shared" / "x_y"  # Generation VI's ids, so a species, move, ability or item keeps its id across games
        names = [n.replace("’", "'") for n in self.pk.lines("text/other/en/text_Species_en.txt")]
        self.species_num, self.species_name = OrderedDict(), {}
        b2 = {x["dex"]: x for x in json.loads((OUT / "games" / "x" / "species.json").read_text(encoding="utf-8"))["species"]}
        for n in range(1, G.NATIONAL["ultra_sun_ultra_moon"] + 1):
            sid = b2[n]["id"] if n in b2 else slug(names[n])
            if n in b2 and slug(names[n]) != sid and norm(names[n]) != norm(b2[n]["name"]):
                raise SystemExit(f"species {n}: PKHeX {names[n]!r}, Gen 6 {sid!r}")
            self.species_num[sid] = n
            self.species_name[sid] = b2[n]["name"] if n in b2 else names[n]
        self.species_by_num = {n: s for s, n in self.species_num.items()}
        self.form_of = {}  # (dex, form index) → form id
        for fid, base, idx, _api, name, _vgs in C.FORMS:
            self.form_of[(self.species_num[base], idx)] = fid
            self.species_name[fid] = name or f"{self.species_name[base]} (Alolan)"
        for base, name in C.BASE_FORM_NAMES.items():
            self.species_name[base] = name

        g5m = {m["num"]: m for m in json.loads((gen6 / "moves.json").read_text(encoding="utf-8"))["moves"]}
        self.gen5_moves = g5m
        mnames = [n.replace("’", "'") for n in self.pk.lines("text/other/en/text_Moves_en.txt")]
        self.move_by_num = {}
        for n in range(1, G.MOVES + 1):
            self.move_by_num[n] = g5m[n]["id"] if n in g5m else slug(mnames[n])
        self.move_names = mnames
        self.move_num = {m: n for n, m in self.move_by_num.items()}
        self.api_move_num = {name: n for name, n in self.api.index("move").items() if n <= G.MOVES}

        g5a = {a["num"]: a for a in json.loads((gen6 / "abilities.json").read_text(encoding="utf-8"))["abilities"]}
        anames = [n.replace("’", "'") for n in self.pk.lines("text/other/en/text_Abilities_en.txt")]
        self.ability_by_num = {n: (g5a[n]["id"] if n in g5a else slug(anames[n])) for n in range(1, G.ABILITIES + 1)}
        self.ability_names = anames
        self.gen5_abilities = g5a

        g5i = {i["num"]: i for i in json.loads((OUT / "games" / "x" / "items.json").read_text(encoding="utf-8"))["items"]}
        inames = [n.replace("’", "'") for n in self.pk.lines("text/items/text_Items_en.txt")]
        self.item_by_num, seen = {}, set()
        for n, name in enumerate(inames):
            if n == 0 or n > max(G.MAX_ITEM.values()) or not name.strip() or name.strip() in ("???", "(none)"):
                continue
            iid = g5i[n]["id"] if n in g5i and norm(g5i[n]["name"]) == norm(name) else slug(name)
            if iid in seen:  # the Z-Crystals are listed twice (held and bag): one record
                self.item_by_num[n] = iid
                continue
            seen.add(iid)
            self.item_by_num[n] = iid
        self.item_names = inames
        self.gen5_items = g5i

    def api_species(self, name):
        """PokeAPI's kebab species or form name → our id."""
        sid = slug(name.replace("-", " "))
        if sid in self.species_num:
            return sid
        for fid, base, _i, _a, _n, _v in C.FORMS:
            if name == f"{base.replace('_', '-')}-{fid.split('_', 1)[1].replace('_', '-')}":
                return fid
        while "_" in sid and sid not in self.species_num:
            sid = sid.rsplit("_", 1)[0]
        if sid not in self.species_num:
            raise SystemExit(f"PokeAPI species {name!r} has no id")
        return sid

    def api_move(self, name):
        n = self.api_move_num.get(name)
        if n is None:
            raise SystemExit(f"PokeAPI move {name!r} is not a Gen 7 move")
        return self.move_by_num[n]

    def bp_species(self, name, form=None, ndex=None):
        """A Bulbapedia species name (and form words) → our id."""
        name = W.clean(name).replace("’", "'")
        sid = None
        if ndex:
            n = int(re.sub(r"\D", "", ndex) or 0)
            sid = self.species_by_num.get(n)
            if re.search(r"\d+A$", ndex.strip()):
                form = "Alolan"
        if sid is None:
            by = {norm(v): k for k, v in self.species_name.items() if k in self.species_num}
            sid = by.get(norm(name)) or by.get(norm(name.split("(")[0]))
        if sid is None:
            raise SystemExit(f"Bulbapedia species {name!r} has no id")
        if form:
            for word in re.split(r",\s*", W.clean(form).lower()):
                suffix = C.FORM_WORDS.get(word.strip())
                if suffix and f"{sid}_{suffix}" in self.species_name:
                    return f"{sid}_{suffix}"
        return sid

    def move_by_name(self, name):
        n = norm(name)
        for i, m in enumerate(self.move_names):
            if i and norm(m) == n:
                return self.move_by_num[i]
        if slug(name) in self.move_by_num.values():  # a name the move had in Gen 7 (Vice Grip): the id kept it
            return slug(name)
        raise SystemExit(f"move {name!r} has no id")

    def item_by_name(self, name):
        n = norm(name)
        for i, m in enumerate(self.item_names):
            if i in self.item_by_num and norm(m) == n:
                return self.item_by_num[i]
        return None

    def ability_by_name(self, name):
        n = norm(name)
        for i, a in enumerate(self.ability_names):
            if 0 < i <= G.ABILITIES and norm(a) == n:
                return self.ability_by_num[i]
        return None

    # ------------------------------------------------------------ shared
    def build_shared(self):
        order = self.vg_order["ultra-sun-ultra-moon"]
        vgs = ["ultra-sun-ultra-moon", "sun-moon"]
        moves, changed, zmoves = [], [], []
        for n in range(1, G.MOVES + 1):
            d = self.j("move", n)
            if GENERATIONS[d["generation"]["name"]] == 7 and d["pp"] == 1:
                zmoves.append(self.move_by_num[n])
                continue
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
                              # as in Generations V and VI: 0 for a status move, 1 where the power varies (Guillotine, Low Kick)
                              power=vals["power"] if vals["power"] is not None else (0 if d["damage_class"]["name"] == "status" else 1),
                              accuracy=vals["accuracy"] or 0, pp=vals["pp"], priority=d["priority"])
            if n in self.gen5_moves:
                old = self.gen5_moves[n]
                rec.update(target=old["target"], effect=old["effect"], effect_chance=vals["effect_chance"] or 0, flags=old["flags"])
                diff = [k for k in ("type", "power", "accuracy", "pp", "category") if rec[k] != old[k]]
                if diff:
                    changed.append(mid)
            else:
                meta = d.get("meta") or {}
                plain_hit = ((meta.get("category") or {}).get("name") == "damage" and not d["stat_changes"] and not meta.get("drain")
                             and not meta.get("healing") and not meta.get("flinch_chance") and not meta.get("crit_rate")
                             and meta.get("min_hits") is None and d["priority"] == 0)
                rec.update(target=TARGETS[d["target"]["name"]], effect="hit" if plain_hit else mid,
                           effect_chance=vals["effect_chance"] or 0, flags=[])
            rec["description"] = flavor(d["flavor_text_entries"], vgs) or (self.gen5_moves[n]["description"] if n in self.gen5_moves else "")
            moves.append(rec)
        self.moves = moves
        self.move_by_id = {m["id"]: m for m in moves}
        self.zmoves = set(zmoves)
        self.report["Z-Moves left out of moves.json"] = len(zmoves)
        self.report["moves changed since Generation VI (PokeAPI)"] = len(changed)
        for m in moves:
            if m["type"] not in TYPES:
                raise SystemExit(f"move {m['id']} has type {m['type']}")

        self.abilities = []
        for n in range(1, G.ABILITIES + 1):
            d = self.j("ability", n)
            self.abilities.append(OrderedDict(id=self.ability_by_num[n], num=n, name=self.ability_names[n],
                                              description=flavor(d["flavor_text_entries"], vgs)
                                              or (self.gen5_abilities[n]["description"] if n in self.gen5_abilities else "")))
        self.natures = json.loads((OUT / "shared" / "x_y" / "natures.json").read_text(encoding="utf-8"))["natures"]
        names = [n for n in self.pk.lines("text/other/en/text_Natures_en.txt") if n.strip()][:25]
        if [n["name"] for n in self.natures] != names:
            raise SystemExit("Gen 7's nature names differ from shared/x_y/natures.json")
        self.types = [OrderedDict(id=t, name=t.capitalize(), num=i) for i, t in enumerate(TYPES)]

        # Items: PKHeX's names by the games' item numbers; PokeAPI (by its Gen 7 game index) for prices, pockets and text.
        api_items = {}
        for name, i in self.api.index("item").items():
            d = self.j("item", i)
            for g in d["game_indices"]:
                if g["generation"]["name"] == "generation-vii":
                    api_items.setdefault(g["game_index"], d)
        items, done = [], set()
        for n, iid in sorted(self.item_by_num.items()):
            if iid in done:
                continue
            done.add(iid)
            d = api_items.get(n)
            cat = d["category"]["name"] if d else ""
            pocket = {"standard-balls": "poke_balls", "special-balls": "poke_balls", "apricorn-balls": "poke_balls",
                      "all-machines": "tm_case"}.get(cat)
            if pocket is None:
                if iid.endswith("_berry"):
                    pocket = "berries"
                elif cat in ("healing", "status-cures", "revival", "pp-recovery", "vitamins"):
                    pocket = "medicine"
                elif cat in ("plot-advancement", "gameplay", "event-items") or self.item_names[n] in C.KEY_ITEM_NAMES:
                    pocket = "key_items"
                elif re.fullmatch(r"tm\d\d\d?", iid):
                    pocket = "tm_case"
                else:
                    pocket = "items"
            price = 0
            if d:
                price = next((p["purchase_price"] for p in d.get("prices", []) if p["version_group"]["name"] in vgs and p["purchase_price"]),
                             d.get("cost") or 0)
            desc = flavor(d["flavor_text_entries"], vgs, "text") if d else ""
            if not desc and n in self.gen5_items:
                desc = self.gen5_items[n]["description"]
            rec = OrderedDict(id=iid, num=n, name=self.item_names[n], price=price, pocket=pocket,
                              key_item=pocket in ("key_items", "tm_case"), description=desc)
            if iid in C.KEY_ITEM_UNLOCKS:
                rec["unlocks"] = C.KEY_ITEM_UNLOCKS[iid]
            items.append(rec)
        self.items = items
        self.item_by_id = {i["id"]: i for i in items}

        # TMs: PKHeX's machine table (the 100 TMs; no HMs in Alola), checked against PokeAPI's.
        src = self.pk.text("PKHeX.Core/PersonalInfo/Info/PersonalInfo7.cs")
        tm_moves = cs_list(src, "MachineMoves")[:100]
        self.bp_tutor_moves = cs_list(src, "BattlePointTutorMoves")
        self.type_tutor_moves = [520, 519, 518, 338, 307, 308, 434, 620]
        self.machines = [OrderedDict(item=f"tm{i + 1:02d}", kind="tm", number=i + 1, move=self.move_by_num[m]) for i, m in enumerate(tm_moves)]
        for vg_id, api_vg in G.VERSION_GROUPS.items():
            api_rows = {}
            for n in range(1, G.MOVES + 1):
                for m in self.j("move", n).get("machines", []):
                    if m["version_group"]["name"] == api_vg:
                        api_rows[self.j("machine", tail_id(m["machine"]["url"]))["item"]["name"]] = self.move_by_num[n]
            diff = [r["item"] for r in self.machines if api_rows.get(r["item"]) != r["move"]]
            self.report[f"TMs: PokeAPI {vg_id} = PKHeX"] = f"{100 - len(diff)}/100" + (f" (differ: {diff})" if diff else "")
        for m in self.machines:
            it = self.item_by_id.get(m["item"])
            if not it:
                raise SystemExit(f"no item {m['item']}")
            it["machine"] = OrderedDict(kind="tm", number=m["number"], move=m["move"])
            it["pocket"], it["key_item"] = "tm_case", True

    def write_shared(self, d):
        dump(d / "types.json", OrderedDict(**header("types"), era="gen6_plus", types=self.types, chart=chart("gen6_plus")))
        dump(d / "moves.json", OrderedDict(**header("moves"), moves=self.moves,
                                           notes=("Generation VII values (PokeAPI, past values rewound to Ultra Sun and Ultra Moon); names from "
                                                  "PKHeX's text. Moves 1-621 keep Generation VI's ids, targets, effects and flags; later moves "
                                                  "carry PokeAPI's target, no flags, and effect 'hit' when they only deal damage. Z-Moves are left "
                                                  "out: a Z-Crystal turns one of a Pokémon's moves into its Z-Move once per battle.")))
        dump(d / "machines.json", OrderedDict(**header("machines"), machines=self.machines,
                                              notes="TMs are reusable. 100 TMs and no HMs: Poké Ride replaces field moves (PKHeX's machine table, checked against PokeAPI)."))
        dump(d / "abilities.json", OrderedDict(**header("abilities"), abilities=self.abilities))
        dump(d / "natures.json", OrderedDict(**header("natures"), natures=self.natures, notes="Same 25 natures as Generations III to VI."))

    # ------------------------------------------------------------ species
    def personal_index(self, table, dex, form):
        if form == 0:
            return dex
        p = table[dex]
        start = int.from_bytes(p[0x1C:0x1E], "little")
        if form >= p[0x20] or not start:
            raise SystemExit(f"species {dex} has no form {form}")
        return start + form - 1

    def build_species(self):
        self.species, self.pidx, self.raw_hidden = {}, {}, {}
        evos, uu = self.pk.evolutions(), self.pk.personal("ultra_sun_ultra_moon")  # one evolution table, by Ultra Sun and Ultra Moon's index
        for vg in G.VERSION_GROUPS:
            table = self.pk.personal(vg)
            out, pidx = [], {}
            for n in range(1, G.NATIONAL[vg] + 1):
                sid = self.species_by_num[n]
                pidx[sid] = n
                out.append(self.species_record(vg, sid, n, table[n], evos[n]))
                for fid, base, idx, _api, _name, vgs in C.FORMS:
                    if base == sid and vg in vgs:
                        i = self.personal_index(table, n, idx)
                        pidx[fid] = i
                        out.append(self.species_record(vg, fid, n, table[i], evos[self.personal_index(uu, n, idx)]))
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
            self.pidx[vg] = pidx

    def species_record(self, vg, sid, dex, p, evos):
        types = list(OrderedDict.fromkeys(GAME_TYPES[t] for t in (p[6], p[7])))
        abil = [self.ability_by_num[a] for a in OrderedDict.fromkeys((p[0x18], p[0x19])) if a]
        ha = self.ability_by_num.get(p[0x1A])
        g = p[0x12]
        female = None if g == 255 else 0.0 if g == 0 else 100.0 if g == 254 else {31: 12.5, 63: 25.0, 127: 50.0, 191: 75.0, 225: 87.5}.get(
            g, round(g * 100 / 256 * 2) / 2)
        held = OrderedDict()
        for k, off in (("common", 0x0C), ("rare", 0x0E), ("very_rare", 0x10)):
            v = int.from_bytes(p[off:off + 2], "little")
            if v:
                held[k] = self.item_by_num[v]
        ev = int.from_bytes(p[0x0A:0x0C], "little")
        evy = OrderedDict()
        for i, k in enumerate(STATS):
            v = (ev >> (2 * i)) & 3
            if v:
                evy[k] = v
        rec = OrderedDict(id=sid, dex=dex, name=self.species_name[sid], types=types,
                          base_stats=OrderedDict((k, p[{"hp": 0, "atk": 1, "def": 2, "spa": 4, "spd": 5, "spe": 3}[k]])
                                                 for k in ("hp", "atk", "def", "spa", "spd", "spe")),
                          abilities=abil)
        self.raw_hidden[(vg, sid)] = ha or abil[0]
        if ha and ha not in abil:
            rec["hidden_ability"] = ha
        eggs = list(OrderedDict.fromkeys(EGG_GROUPS[e] for e in (p[0x16], p[0x17])))
        rec.update(growth_rate=GROWTH[p[0x15]], catch_rate=p[8], base_exp=int.from_bytes(p[0x22:0x24], "little"),
                   ev_yield=OrderedDict((k, evy[k]) for k in ("hp", "atk", "def", "spa", "spd", "spe") if k in evy),
                   female_percent=female, gender_ratio_byte=g, egg_groups=eggs, egg_cycles=p[0x13], base_friendship=p[0x14],
                   safari_flee_rate=0, held_items=held, evolutions=[e for e in (self.evolution(vg, e) for e in evos) if e])
        return rec

    def evolution(self, vg, e):
        kind, arg, sp, form, level = e
        if not sp:
            return None
        if sp > G.NATIONAL[vg]:
            return None
        to = self.form_of.get((sp, form)) or self.species_by_num[sp]
        if to in {f[0] for f in C.FORMS if vg not in f[5]}:
            return None
        rec = OrderedDict(to=to)
        item = lambda: self.item_by_num[arg]  # noqa: E731
        lv = {"method": "level", "level": level} if level else {"method": "level"}
        if kind == 1:
            rec["method"] = "friendship"
        elif kind == 2:
            rec.update(method="friendship", condition="day")
        elif kind == 3:
            rec.update(method="friendship", condition="night")
        elif kind in (4, 14):
            rec.update(lv)
        elif kind == 5:
            rec["method"] = "trade"
        elif kind == 6:
            rec.update(method="trade_item", item=item())
        elif kind == 7:
            rec.update(method="trade", condition="trade_for_" + {"escavalier": "shelmet", "accelgor": "karrablast"}[to])
        elif kind == 8:
            rec.update(method="item", item=item())
        elif kind in (9, 10, 11, 12, 13, 15, 23, 24, 25, 26, 27, 28, 31, 32, 33, 34, 39, 40):
            rec.update(lv)
            rec["condition"] = {9: "atk_gt_def", 10: "atk_eq_def", 11: "atk_lt_def", 12: "personality_silcoon", 13: "personality_cascoon",
                                15: "shedinja_spare_slot_and_ball", 23: "male", 24: "female", 34: "female", 25: "magnetic_field", 26: "moss_rock",
                                27: "ice_rock", 28: "upside_down", 31: "rain", 32: "day", 33: "night", 39: "at_mount_lanakila",
                                40: "dusk"}[kind]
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
            if level:
                rec["level"] = level
        elif kind == 29:
            rec.update(method="friendship", condition="knows_type_" + GAME_TYPES[arg])
        elif kind == 30:
            rec.update(lv)
            rec["condition"] = "dark_type_in_party" if GAME_TYPES[arg] == "dark" else f"type_{GAME_TYPES[arg]}_in_party"
        elif kind in (41, 42):  # the Kanto forms of Raichu, Exeggutor and Marowak: only in Ultra Space Wilds, which Sun and Moon lack
            if vg != "ultra_sun_ultra_moon":
                return None
            rec.update(lv if kind == 41 else {"method": "item", "item": item()})
            rec["condition"] = "at_ultra_space_wilds"
        elif kind in (36, 37, 38):
            rec.update(lv)
            if kind == 36:  # Cosmoem: Solgaleo in Sun and Ultra Sun, Lunala in Moon and Ultra Moon
                rec["_version"] = (arg - 30) % 2  # the game version (30 Sun … 33 Ultra Moon): first or second of the pair
            else:  # Rockruff: the version byte is set, but the form follows the time of day in either version
                rec["condition"] = "day" if kind == 37 else "night"
        else:
            raise SystemExit(f"unmapped evolution type {kind} → {to}")
        return rec

    # ------------------------------------------------------------ learnsets
    def build_learnsets(self):
        self.learnsets = {}
        machine_of = {m["move"]: m["item"] for m in self.machines}
        for vg, avg in G.VERSION_GROUPS.items():
            table = self.pk.personal(vg)
            lvl, egg = self.pk.learnsets(vg), self.pk.egg_moves(vg)
            pidx = self.pidx[vg]
            by = {x["id"]: x for x in self.species[vg]}
            egg_of = {sid: [self.move_by_num[m] for m in egg[i]] if i < len(egg) else [] for sid, i in pidx.items()}
            out = OrderedDict()
            for x in self.species[vg]:
                i = pidx[x["id"]]
                p = table[i]
                tms = [f"tm{k + 1:02d}" for k in range(100) if p[0x28 + (k >> 3)] & (1 << (k & 7))]
                tutor = [self.move_by_num[m] for k, m in enumerate(self.type_tutor_moves) if p[0x38] & (1 << k)]
                if vg == "ultra_sun_ultra_moon":
                    tutor += [self.move_by_num[m] for k, m in enumerate(self.bp_tutor_moves) if p[0x3C + (k >> 3)] & (1 << (k & 7))]
                rec = OrderedDict(level_up=[[lv, self.move_by_num[m]] for lv, m in lvl[i]], machines=tms, tutor=tutor)
                stage = x["id"]
                eggs = egg_of.get(x["id"], [])
                if not eggs:
                    for cand in self.chain(by, x["id"]):
                        if egg_of.get(cand):
                            eggs, stage = egg_of[cand], cand
                            break
                rec["egg"] = eggs
                if stage != x["id"] and eggs:
                    rec["egg_moves_from"] = stage
                out[x["id"]] = rec
            self.learnsets[vg] = out
            self.crosscheck_learnsets(vg, avg, out, machine_of)

    def chain(self, by, sid):
        out, s = [], by[sid]["evolves_from"]
        while s:
            out.insert(0, s)
            s = by[s]["evolves_from"]
        return out

    def crosscheck_learnsets(self, vg, avg, out, machine_of):
        """PokeAPI's learnsets for the version group against PKHeX's: the second source."""
        api_ids = {f[0]: f[3] for f in C.FORMS}
        lv_same = tm_same = egg_same = tutor_same = n = 0
        diffs = []
        for sid, rec in out.items():
            pid = api_ids.get(sid, self.species_num.get(sid))
            p = self.j("pokemon", pid)
            rows = defaultdict(set)
            for m in p["moves"]:
                for v in m["version_group_details"]:
                    if v["version_group"]["name"] == avg:
                        rows[v["move_learn_method"]["name"]].add((v["level_learned_at"], m["move"]["name"]))
            if not any(rows.values()):
                continue
            n += 1
            api_lv = sorted((lv, self.api_move(mv)) for lv, mv in rows["level-up"])
            ours = sorted((lv, mv) for lv, mv in rec["level_up"])
            if api_lv == ours:
                lv_same += 1
            elif len(diffs) < 12:
                diffs.append(sid)
            if {machine_of.get(self.api_move(mv)) for _, mv in rows["machine"]} - {None} == set(rec["machines"]):
                tm_same += 1
            if {self.api_move(mv) for _, mv in rows["egg"]} == set(rec["egg"] if "egg_moves_from" not in rec else []):
                egg_same += 1
            if {self.api_move(mv) for _, mv in rows["tutor"]} == set(rec["tutor"]):
                tutor_same += 1
        self.report[f"{vg} learnsets: PokeAPI = PKHeX (level-up, TM, egg, tutor) of {n}"] = f"{lv_same}, {tm_same}, {egg_same}, {tutor_same}"
        if diffs:
            self.report[f"{vg} level-up differences (first {len(diffs)})"] = diffs

    def default_moves(self, vg, sid, level):
        known = []
        for lv, mv in self.learnsets[vg][sid]["level_up"]:
            if lv <= level and mv not in known:
                known.append(mv)
        return known[-4:]

    # ------------------------------------------------------------ places and wild tables
    def vg_sections(self, page, vg):
        """``[(sub-heading or None, lines)]``: the page's Pokémon section for one version group. Empty headings are
        skipped, and a sub-heading met twice (the section and its version group's heading) is one."""
        out = OrderedDict()
        for path, lines in W.sections(self.bp.text(page)):
            if not path or path[0] != "Pokémon":
                continue
            rest = list(path[1:])
            if rest and "Demo" in rest[0]:
                continue
            if rest and re.search(r"sun and( ultra)? moon", rest[0], re.I):
                if ("Ultra" in rest[0]) != (vg == "ultra_sun_ultra_moon"):
                    continue
                rest = rest[1:]
            if any(l.strip() for l in lines):
                out.setdefault(rest[0] if rest else None, []).extend(lines)
        return list(out.items())

    @staticmethod
    def div_role(label):
        l = W.clean(label).lower()
        if not l:
            return "base"
        if l.startswith("exclusively from island scan"):
            return "scan"
        if l.startswith("special allies in weather"):
            return "weather"
        if l.startswith(("special", "gift pokémon", "first partner", "the ditto five", "pokémon-catching")) or "totem stickers" in l:
            return "special"
        if l.startswith("fishing at") and "(" in l:
            return "field"
        if l in ("fishing", "surfing", "long grass", "red flowers", "rustling bushes", "rustling trees") or l.startswith(
                ("ambush encounters", "pile of berries", "shadows of flying", "fishing at")):
            return "base"
        return "field"

    def build_places(self, game):
        vg, slot = C.GAMES[game]["vg"], C.GAMES[game]["slot"]
        locations, encounters, specials = [], [], []
        self.place_tables = getattr(self, "place_tables", {})
        for pid in C.ORDER[vg]:
            if game not in C.VERSION_PLACES.get(pid, {game}):
                continue
            name, kind, page, subs, requires, postgame = C.PLACES[pid]
            areas, enc_areas = [], []
            sections = [(s, l) for s, l in self.vg_sections(page, vg) if subs is None or s in subs] if page else []
            named_subs = [s for s, _ in sections if s]
            for sub, lines in sections:
                base_id = pid if not sub or len(named_subs) <= 1 and (subs or norm(name) in norm(sub) or sub.endswith("proper")) else f"{pid}_{slug(sub)}"
                base_name = name if base_id == pid else f"{name} ({sub})"
                built = self.section_tables(game, vg, slot, pid, base_id, base_name, lines, specials)
                for aid, aname, tables in built:
                    rec = OrderedDict(id=aid, name=aname, map=f"{page}#{sub}" if sub else page, has_wild_encounters=bool(tables))
                    req = sorted({r for v, p, words, reqs in C.AREA_REQUIRES if p == pid and words.lower() in aname.lower() for r in reqs})
                    if req:
                        rec["requires"] = req
                    if aid in {a["id"] for a in areas}:
                        raise SystemExit(f"{game}: duplicate area {aid}")
                    areas.append(rec)
                    if tables:
                        encounters.append(OrderedDict(area=aid, location=pid, variant="default", requires=req, methods=tables))
                        enc_areas.append(aid)
            if not areas:
                areas.append(OrderedDict(id=pid, name=name, map=page or name, has_wild_encounters=False))
            locations.append(OrderedDict(id=pid, name=name, region="alola", kind=kind, requires=list(requires), postgame=postgame,
                                         encounter_areas=enc_areas, areas=areas))
        return locations, encounters, specials

    def section_tables(self, game, vg, slot, pid, base_id, base_name, lines, specials):
        """One sub-area's areas: ``[(area id, name, tables)]``; its special rows go to ``specials``."""
        rows = defaultdict(list)  # area id → [(method, row)]
        names = OrderedDict([(base_id, base_name)])
        weather, area, role, n_fields, bubbles = [], base_id, "base", 0, False
        for r in W.catch_rows(lines):
            if r[0] == "header":
                continue
            if r[0] == "div":
                role = self.div_role(r[2])
                label = W.clean(r[2])
                bubbles = label.lower().startswith("fishing at")
                if role == "field":
                    n_fields += 1
                    area = f"{base_id}_{n_fields}"
                    names[area] = f"{base_name}, {label[0].lower()}{label[1:]}"
                else:
                    area = base_id
                continue
            e = r[1]
            if not e["versions"][slot]:
                continue
            method = e["method"]
            if role == "weather":
                for _d, ally, cond in W.allies(e["named"].get("allies", "")):
                    weather.append((cond or "In weather", self.bp_species(ally, ndex=_d)))
                continue
            if method not in METHODS or role == "special":
                specials.append({"page_place": pid, "area": area, "method": method, "row": e, "div": names.get(area)})
                continue
            if role == "scan":
                method = "island_scan"
            elif method == "Fish" and bubbles:
                method = "fishing_bubbles"
            rows[area].append((method, e))
        out = []
        for aid, aname in names.items():
            tables = self.area_tables(game, aid, rows.get(aid, []), weather)
            if aid == base_id and not tables and len(names) > 1:
                continue
            out.append((aid, aname, tables))
        return out

    def area_tables(self, game, aid, rows, weather):
        per = defaultdict(lambda: {"day": [], "night": []})
        sos = {"day": [], "night": []}
        scans = []
        for method, e in rows:
            sid = self.bp_species(e["name"], e["named"].get("form"), e["dex"])
            lo, hi = W.levels(e["levels"])
            if method == "island_scan":
                for day in W.days(e["rates"][1]) or ["any"]:
                    if (day, sid, lo, hi) not in scans:  # a row repeated on the page
                        scans.append((day, sid, lo, hi))
                continue
            rd, rn = (e["rates"][1], e["rates"][1]) if e["rates"][0] == "all" else (e["rates"][1], e["rates"][2])
            for t, raw in (("day", rd), ("night", rn)):
                rate = W.percent(raw)
                if rate is None:
                    continue
                if not isinstance(rate, (int, float)):
                    raise SystemExit(f"{game} {aid}: rate {raw!r} for {sid}")
                per[METHODS.get(method, method)][t].append({"species": sid, "rate": rate, "min_level": lo, "max_level": hi})
                if "alliesna" in e["named"]:
                    continue
                allies = [(d, n) for d, n, cond in W.allies(e["named"].get("allies", "")) if not cond] or [(e["dex"], None)]
                for d, n in allies:
                    ally = sid if n is None else self.bp_species(n, ndex=d)
                    sos[t].append({"species": ally, "rate": rate / len(allies), "min_level": lo, "max_level": hi,
                                   "_table": METHODS.get(method, method)})
        tables = []
        for method in METHOD_ORDER:
            if method == "sos":
                tables += self.timed_tables(aid, "sos", sos, weather)
            elif method == "island_scan":
                for day, sid, lo, hi in scans:
                    rec = OrderedDict(method="island_scan", conditions=[f"daily:{day}"], requires=[],
                                      species=[OrderedDict(species=sid, rate=100, min_level=lo, max_level=hi)], notes=METHOD_NOTES["island_scan"])
                    tables.append(rec)
            elif method in per:
                tables += self.timed_tables(aid, method, per[method], [])
        return tables

    def timed_tables(self, aid, method, by_time, weather):
        def agg(rows):
            out = OrderedDict()
            for r in rows:
                a = out.setdefault(r["species"], {"species": r["species"], "rate": 0, "min_level": r["min_level"], "max_level": r["max_level"]})
                a["rate"] += r["rate"]
                a["min_level"], a["max_level"] = min(a["min_level"], r["min_level"]), max(a["max_level"], r["max_level"])
            return list(out.values())

        day, night = agg(by_time["day"]), agg(by_time["night"])
        if not day and not night:
            return []
        same = sorted(map(lambda x: tuple(x.values()), day)) == sorted(map(lambda x: tuple(x.values()), night))
        groups = [([], day)] if same else [(["time:day"], day), (["time:night"], night)]
        out = []
        for conds, rows in groups:
            if not rows:
                continue
            total = sum(r["rate"] for r in rows)
            approximate = method == "sos" or total != 100
            if total != 100 or any(r["rate"] != int(r["rate"]) for r in rows):  # SOS shares can be fractions
                for r, share in zip(rows, apportion([r["rate"] for r in rows], 100)):
                    r["rate"] = share
                if method != "sos":
                    self.report.setdefault("tables scaled to 100", []).append(f"{aid} {method} {' '.join(conds)} ({total})")
            rows = [dict(r, rate=int(r["rate"])) for r in rows if r["rate"] > 0]
            rows.sort(key=lambda r: (-r["rate"], r["species"]))
            rec = OrderedDict(method=method)
            if conds:
                rec["conditions"] = conds
            rec["requires"] = list(METHOD_REQUIRES.get(method, []))
            rec["species"] = [OrderedDict(species=r["species"], rate=r["rate"], min_level=r["min_level"], max_level=r["max_level"]) for r in rows]
            if approximate:
                rec["approximate"] = True
            note = METHOD_NOTES.get(method, "")
            if method == "sos" and weather:
                by = OrderedDict()
                for cond, sid in weather:
                    by.setdefault(cond, []).append(self.species_name[sid])
                note += " " + " ".join(f"{c[0].upper()}{c[1:]}, any caller may also call {', '.join(v)}." for c, v in by.items())
            if note:
                rec["notes"] = note.strip()
            out.append(rec)
        return out

    # ------------------------------------------------------------ PKHeX's encounter lists (cross-check, trade details)
    def load_pkhex_encounters(self):
        """PKHeX's gifts, statics, Island Scan Pokémon and trades: ``{game: [{species, form, level, location, relearn, trade?…}]}``.
        A form that is not a number (``FormVivillon``, the player's own pattern) reads as 0."""
        ver = {"SM": ("sun", "moon"), "SN": ("sun",), "MN": ("moon",), "USUM": ("ultra_sun", "ultra_moon"), "US": ("ultra_sun",),
               "UM": ("ultra_moon",)}
        self.pk_static = defaultdict(list)
        for path in G.PKHEX_CODE[:2]:
            src = self.pk.text(path)
            for m in re.finditer(r"^\s*new\((?:TradeNames, \d+, )?\s*([A-Z]+)\s*\)\s*\{(.*?)\},?\s*(?://\s*(.*))?$", src, re.M):
                body = m.group(2)
                kv = dict(re.findall(r"(\w+)\s*=\s*([^,]+?(?:\([^)]*\))?)\s*(?:,|$)", body))
                if "Species" not in kv or "Level" not in kv:
                    continue
                rec = {"species": int(kv["Species"]), "form": int(kv.get("Form", "0")) if kv.get("Form", "0").isdigit() else 0, "level": int(kv["Level"]),
                       "location": int(kv.get("Location", "0")), "relearn": "Relearn" in kv and "FixedBall" not in kv,
                       "trade": "TradeNames" in m.group(0), "ability": kv.get("Ability"), "nature": kv.get("Nature"), "ivs": kv.get("IVs")}
                for g in ver[m.group(1)]:
                    self.pk_static[g].append(rec)

    # ------------------------------------------------------------ specials
    def build_specials(self, game, raw, locations):
        vg = C.GAMES[game]["vg"]
        loc_req = {l["id"]: l["requires"] for l in locations}
        areas = {a["id"] for l in locations for a in l["areas"]}
        out = OrderedDict()
        for s in raw:
            e = s["row"]
            sid = self.bp_species(e["name"], e["named"].get("form"), e["dex"])
            key = C.SPECIAL_ALIASES.get(sid, sid)
            if key in C.EVENT_ONLY:
                continue
            spec = C.SPECIALS.get(("*", key)) or C.SPECIALS.get((vg, key))
            if spec is None:
                raise SystemExit(f"{game}: special {s['method']} {sid} at {s['page_place']} has no entry in gen7_curated.SPECIALS")
            xid, name, typ, req, opts = spec
            lo, _hi = W.levels(e["levels"])
            rec = out.get(xid)
            if rec is None:
                # a place split by its fields (Route 1's) has no area of its own name: the special is the place's
                rec = OrderedDict(id=xid, type=typ, name=name, location=s["page_place"], area=s["area"] if s["area"] in areas else None,
                                  species=sid, level=lo)
                if opts.get("choice_group"):
                    rec["choice_group"] = opts["choice_group"]
                if typ == "trade":
                    rec["requested_species"] = self.bp_species(e["named"]["tradename"], ndex=e["named"].get("tradenum"))
                    self.trade_details(game, rec)
                rec["requires"] = sorted(set(loc_req[s["page_place"]] + list(req)))
                if opts.get("legendary"):
                    rec["legendary"] = True
                rec["notes"] = opts.get("notes", "")
                rec["source"] = {"bulbapedia": f"{C.PLACES[s['page_place']][2]} (Pokémon: {s['method']})"}
                out[xid] = rec
            elif sid != rec.get("species") and sid not in rec.get("species_options", []):
                opts_l = rec.pop("species_options", None) or [rec.pop("species")]
                rec["species_options"] = opts_l + [sid]
                rec["level"] = min(rec["level"], lo)
        fixed = []
        for rec in out.values():
            r2 = OrderedDict((k, rec[k]) for k in ("id", "type", "name", "location", "area", "species", "species_options") if k in rec)
            r2.update((k, v) for k, v in rec.items() if k not in r2)
            fixed.append(r2)
        for games, xid, name, typ, sp, lvl, loc, req, opts in C.EXTRA_SPECIALS:
            if game not in games:
                continue
            if loc not in loc_req:
                raise SystemExit(f"{game}: special {xid} at unknown place {loc}")
            rec = OrderedDict(id=xid, type=typ, name=name, location=loc, area=None)
            if sp:
                rec["species"] = sp
            else:
                rec["species_options"] = list(opts["species_options"])
            rec.update(level=lvl, requires=sorted(set(loc_req[loc] + list(req))))
            if opts.get("legendary"):
                rec["legendary"] = True
            rec["notes"] = opts["notes"]
            rec["source"] = {"curated": "gen7_curated.EXTRA_SPECIALS (Bulbapedia)"}
            fixed.append(rec)
        order = {l["id"]: i for i, l in enumerate(locations)}
        fixed.sort(key=lambda r: order.get(r["location"], 10 ** 6))
        self.check_specials(game, fixed)
        return fixed

    def trade_details(self, game, rec):
        """A trade's nature, ability and IVs, from PKHeX's trade list (matched by species and level)."""
        dex = self.species_num.get(rec["species"]) or self.species_num[next(f[1] for f in C.FORMS if f[0] == rec["species"])]
        hits = [t for t in self.pk_static[game] if t["trade"] and t["species"] == dex and t["level"] == rec["level"]]
        if len(hits) != 1:
            self.warn(f"{game}: trade {rec['species']} Lv{rec['level']} matches {len(hits)} PKHeX trades")
            return
        t = hits[0]
        x = next(s for s in self.species[C.GAMES[game]["vg"]] if s["id"] == rec["species"])
        ab = {"OnlyFirst": x["abilities"][0], "OnlySecond": x["abilities"][-1],
              "OnlyHidden": x.get("hidden_ability") or self.raw_hidden[(C.GAMES[game]["vg"], rec["species"])]}.get(t["ability"])
        if ab:
            rec["ability"] = ab
        if t["nature"]:
            rec["nature"] = t["nature"].split(".")[-1].lower()
        if t["ivs"]:
            vals = [int(v) for v in re.findall(r"-?\d+", t["ivs"])]
            rec["ivs"] = OrderedDict((k, v) for k, v in zip(("hp", "atk", "def", "spe", "spa", "spd"), vals) if v >= 0)

    # ------------------------------------------------------------ wild-table cross-checks
    def wild_species(self, name, form=0):
        return self.form_of.get((self.num_by_name[norm(name)], form)) or self.species_by_num[self.num_by_name[norm(name)]]

    def crosscheck_wild(self, game, locations, encounters):
        """Bulbapedia's tables against the games' own: every game's species per place against PKHeX's wild
        slots, and in Ultra Sun and Ultra Moon each table's species and rates against the encounter dump."""
        self.num_by_name = getattr(self, "num_by_name", None) or {norm(n): i for i, n in enumerate(self.pk.lines("text/other/en/text_Species_en.txt")) if i}
        loc_names = self.pk.lines("text/locations/gen7/text_sm_00000_en.txt")
        ours = defaultdict(set)
        for e in encounters:
            for t in e["methods"]:
                if t["method"] not in ("sos", "island_scan"):
                    ours[e["location"]] |= {r["species"] for r in t["species"]}
        pk = defaultdict(set)
        for loc, sos, slots in self.pk.wild(game):
            if not sos and loc < len(loc_names):
                # an even id is a place; the odd id after it its sub-name ("Route 1", "Hau'oli Outskirts")
                for n in {loc_names[loc], loc_names[loc + 1] if loc % 2 == 0 and loc + 1 < len(loc_names) else ""} - {""}:
                    pk[norm(n.replace("’", "'"))] |= {self.form_of.get((sp, f)) or self.species_by_num[sp] for sp, f, _lo, _hi in slots if sp}
        same, differ, missing = 0, [], []
        for l in locations:
            if l["id"] not in ours:
                continue
            theirs = pk.get(norm(l["name"]))
            if theirs is None:
                missing.append(l["id"])
            elif ours[l["id"]] <= theirs:
                same += 1
            else:
                differ.append(f"{l['id']} (+{sorted(ours[l['id']] - theirs)})")
        self.report[f"{game}: places whose wild species are all in PKHeX's slots for that place"] = (
            f"{same} of {same + len(differ)}" + (f"; not: {differ}" if differ else "") + (f"; no PKHeX place by that name: {missing}" if missing else ""))
        if game not in ("ultra_sun", "ultra_moon"):
            return
        dump = defaultdict(list)  # place name → [(time, {species: rate})]
        names = []
        for line in self.files.text(f"{game}_encounters.txt").splitlines():
            if line.startswith("Map:"):
                names = set()
                for part in line[4:].split(" / "):
                    full = re.sub(r"^\s*\d+ - ", "", part).replace("’", "'").strip()
                    names |= {norm(full), norm(full.split(" (")[0])}
                    m = re.search(r"\((.*)\)", full)
                    if m:
                        names.add(norm(m.group(1)))
                time = None
            elif line.startswith("Table "):
                time = "night" if "(Night)" in line else "day"
            elif line.startswith("Encounters ("):
                rates = defaultdict(int)
                for nm, form, rate in re.findall(r"([A-Za-zé.'’:\- ]+?)(?: \(Forme (\d+)\))? \((\d+)%\)", line.split(":", 1)[1]):
                    rates[self.wild_species(nm.strip(), int(form or 0))] += int(rate)
                for n in names:
                    dump[n].append((time, dict(rates)))
        found = total = 0
        unmatched, corrected = [], []
        for e in encounters:
            name = norm(next(l["name"] for l in locations if l["id"] == e["location"]))
            for t in e["methods"]:
                if t["method"] in ("sos", "island_scan") or t.get("approximate"):
                    continue
                total += 1
                time = "night" if "time:night" in t.get("conditions", []) else "day"
                rates = {r["species"]: r["rate"] for r in t["species"]}
                if any(tm == time and rt == rates for tm, rt in dump.get(name, [])):
                    found += 1
                    continue
                # The same species with the same rates swapped between them: the dump is read from the game's files, so its
                # assignment wins when it has exactly one such table.
                alt = {tuple(sorted(rt.items())) for tm, rt in dump.get(name, [])
                       if tm == time and set(rt) == set(rates) and sorted(rt.values()) == sorted(rates.values())}
                if len(alt) == 1:
                    new = dict(next(iter(alt)))
                    for r in t["species"]:
                        r["rate"] = new[r["species"]]
                    t["species"].sort(key=lambda r: (-r["rate"], r["species"]))
                    corrected.append(f"{e['area']} {t['method']} {time}: {rates} → {new}")
                    found += 1
                else:
                    unmatched.append(f"{e['area']} {t['method']} {time}")
        self.report[f"{game}: tables with the same species and rates in the encounter dump"] = (
            f"{found} of {total}" + (f"; not: {unmatched[:25]}" if unmatched else ""))
        if corrected:
            self.report[f"{game}: Bulbapedia rates corrected from the encounter dump"] = corrected

    def check_specials(self, game, specials):
        """Every gift, static and trade against PKHeX's lists (species and level)."""
        pk = Counter((t["species"], t["level"]) for t in self.pk_static[game])
        miss = []
        for r in specials:
            if r["type"] in ("egg",) or r["id"] in ("ultra_beasts", "ultra_space_legends"):
                continue
            for sid in [r["species"]] if r.get("species") else r["species_options"]:
                dex = self.species_num.get(sid) or self.species_num[next(f[1] for f in C.FORMS if f[0] == sid)]
                if not any(k[0] == dex and (k[1] == r["level"] or r.get("choice_group") == "totem_sticker" or r["id"] == "zygarde") for k in pk):
                    miss.append(f"{r['id']}:{sid} Lv{r['level']}")
        self.report[f"{game}: specials not in PKHeX's lists (species, level)"] = miss or 0

    # ------------------------------------------------------------ bosses
    def party_sections(self, page, hints):
        for path, lines in W.sections(self.bp.text(page)):
            if all(h in path for h in hints):
                yield path, lines

    def find_parties(self, game, page, hints, names, opts):
        out = []
        for path, lines in self.party_sections(page, hints):
            for p in W.parties(lines):
                if p["name"] in names and game in C.PARTY_GAMES.get(p["game"], set()):
                    if opts.get("size") and len(p["pokemon"]) != opts["size"]:
                        continue
                    out.append(p)
        return out

    def member(self, vg, c):
        sid = self.bp_species(c["species"], c.get("form"), c.get("ndex"))
        moves = [self.move_by_name(m) for m in c["moves"] if norm(m) not in ("", "none")]
        moves = [m for m in moves if m not in self.zmoves]
        rec = OrderedDict(species=sid, level=c["level"])
        rec["moves"] = moves or self.default_moves(vg, sid, c["level"])
        rec["moves_custom"] = bool(moves)
        rec["iv"] = None
        x = next(s for s in self.species[vg] if s["id"] == sid)
        ab = self.ability_by_name(c["ability"]) if c.get("ability") else None
        rec["ability"] = ab if ab in x["abilities"] + [x.get("hidden_ability")] else (x["abilities"][0] if len(x["abilities"]) == 1 else None)
        g = (c.get("gender") or "").lower()
        rec["gender"] = g if g in ("male", "female") else None
        rec["nature"] = None
        if c.get("held") and norm(c["held"]) not in ("", "none"):
            it = self.item_by_name(c["held"])
            if it is None:
                raise SystemExit(f"held item {c['held']!r} has no id")
            rec["held_item"] = it
        return rec

    def load_trainer_dump(self):
        """Project Pokémon's Ultra Sun and Ultra Moon trainer dump: ``[(index, class and name, [(species, level, nature, ivs, item, moves)])]``."""
        out, cur = [], None
        for line in self.files.text("usum_trainers.txt").splitlines():
            m = re.match(r"^(\d+) - (.*)$", line)
            if m:
                cur = (int(m.group(1)), m.group(2).strip(), [])
                out.append(cur)
                continue
            m = re.match(r"^(.+?) \(Lv\. (\d+)\)\s*(?:@(.*?))?\s*\(Nature: (\w+)\) \(Moves: (.*?)\) IVs: ([\d/]+)", line)
            if m and cur:
                cur[2].append((m.group(1).strip(), int(m.group(2)), m.group(4).lower(), [int(v) for v in m.group(6).split("/")],
                               (m.group(3) or "").strip(), [x for x in m.group(5).split("/") if x != "(None)"]))
        self.trainer_dump = out

    def enrich_usum(self, members, name, report):
        """Natures and IVs from the trainer dump, for a team matched by species and level; moves are compared."""
        want = Counter((self.species_name[m["species"]].split(" (")[0], m["level"]) for m in members)
        hits = [t for t in self.trainer_dump if name.split(" ")[0] in t[1] and Counter((p[0], p[1]) for p in t[2]) == want]
        if not hits:
            report["unmatched"].append(name)
            return
        t = hits[0]
        pool = list(t[2])
        for m in members:
            p = next(p for p in pool if p[0] == self.species_name[m["species"]].split(" (")[0] and p[1] == m["level"])
            pool.remove(p)
            m["nature"] = p[2] if p[2] in {n["id"] for n in self.natures} else None
            m["iv"] = p[3][0] if len(set(p[3])) == 1 else None
            if p[5] and m["moves_custom"] and sorted(norm(x) for x in p[5]) != sorted(norm(self.move_by_id[x]["name"]) for x in m["moves"]):
                report["moves differ"].append(f"{name} {m['species']}")
        report["matched"] += 1

    def build_bosses(self, game, locations):
        vg = C.GAMES[game]["vg"]
        trainers, bosses = OrderedDict(), []
        rep = {"matched": 0, "unmatched": [], "moves differ": []}
        for bid, name, kind, place, nz, source, opts in C.BOSSES[vg]:
            if opts.get("games") and game not in opts["games"]:
                continue
            variants = []
            nm = opts.get("names", {}).get(game, name)
            if source[0] == "party":
                _, page, hints, names = source
                parties = self.find_parties(game, page, hints, names, opts)
                if not parties:
                    raise SystemExit(f"{game}: boss {bid}: no {names} team on {page} under {hints}")
                if opts.get("first_per_game"):
                    parties = parties[:1]
                choices = [p["choice"] for p in parties]
                if any(choices):
                    have = {self.bp_species(c) for c in choices if c}
                    missing = [s for s in C.STARTERS if s not in have]
                    if choices.count(None) > len(missing):
                        raise SystemExit(f"{game}: boss {bid}: {choices.count(None)} teams without a starter")
                    groups = [(self.bp_species(c) if c else missing.pop(0), p) for c, p in zip(choices, parties)]
                else:
                    if len(parties) != 1:
                        raise SystemExit(f"{game}: boss {bid}: {len(parties)} teams on {page} under {hints}")
                    groups = [(None, parties[0])]
                for starter, p in groups:
                    tid = bid if starter is None else f"{bid}_{starter}"
                    members = [self.member(vg, c) for c in p["pokemon"]]
                    if vg == "ultra_sun_ultra_moon":
                        self.enrich_usum(members, p["name"], rep)
                    trainers[tid] = OrderedDict(id=tid, name=p["name"], class_id=kind, class_name=p["class"] or C.CLASS_NAME[kind],
                                                location=place, area=None, double_battle=False, is_boss=True, items=[],
                                                max_level=max(m["level"] for m in members), party=members,
                                                source={"bulbapedia": f"{page} ({' / '.join(hints) or 'Trainers'})"})
                    variants.append(OrderedDict(player_starter=starter, trainer=tid, max_level=trainers[tid]["max_level"], party_size=len(members)))
            else:
                cards, aura = self.totem_cards(game, source)
                members = [self.member(vg, c) for c in cards]
                tid = bid
                trainers[tid] = OrderedDict(id=tid, name=nm, class_id=kind, class_name=C.CLASS_NAME[kind] if source[0] == "card" else CLASS_GYM,
                                            location=place, area=None, double_battle=False, is_boss=True, items=[],
                                            max_level=max(m["level"] for m in members), party=members,
                                            source={"bulbapedia": f"{source[1]} (Totem Pokémon)" if source[0] == "totem" else source[1]})
                if aura:
                    trainers[tid]["notes"] = aura
                variants.append(OrderedDict(player_starter=None, trainer=tid, max_level=trainers[tid]["max_level"], party_size=len(members)))
            rec = OrderedDict(id=bid, name=nm, kind=kind, location=place, area=None)
            if opts.get("badge"):
                rec["badge"] = opts["badge"]
                rec["gym"] = place
            for k in ("optional", "postgame"):
                if opts.get(k):
                    rec[k] = True
            if nz:
                rec["nzsav"] = nz
            rec["level_cap"] = max(v["max_level"] for v in variants)
            rec["variants"] = variants
            notes = opts.get("notes", "")
            if source[0] == "totem":
                notes = (notes + " " + trainers[variants[0]["trainer"]].get("notes", "")).strip()
            if notes:
                rec["notes"] = notes
            rec["_after"] = opts.get("after")
            bosses.append(rec)
        if vg == "ultra_sun_ultra_moon":
            self.report[f"{game}: boss teams matched in Project Pokémon's trainer dump"] = (
                f"{rep['matched']} of {rep['matched'] + len(rep['unmatched'])}" + (f"; unmatched {rep['unmatched']}" if rep["unmatched"] else ""))
            if rep["moves differ"]:
                self.report[f"{game}: boss moves differing from the trainer dump"] = rep["moves differ"]
        self.crosscheck_league(game, bosses, trainers)
        return list(trainers.values()), bosses

    def crosscheck_league(self, game, bosses, trainers):
        """Each boss's teams against nuzlocke.app's league file, by nzsav id: a team matches when one of
        the boss's variants has the same species at the same levels (nuzlocke.app keeps one variant)."""
        vg = C.GAMES[game]["vg"]
        name = "usum" if vg == "ultra_sun_ultra_moon" else "sm"
        known = {x["id"] for x in self.species[vg]}

        def sid(nm):  # "dugtrio-alola>dugtrio-alola", "lycanroc-midnight" (a form our ids leave to the base), "tapu-koko"
            s = slug(nm.split(">")[0])
            while s not in known and "_" in s:
                s = s.rsplit("_", 1)[0]
            return s

        league = defaultdict(list)
        for sec, _, party in G.league(self.nz, name):
            # a member with a starter type is only in the team of the player who chose that type
            for t in sorted({m["starter"] for m in party if m["starter"]}) or [None]:
                league[sec].append(sorted((sid(m["species"]), m["level"]) for m in party if m["starter"] in (None, t)))
        matched, unmatched = 0, []
        for b in bosses:
            if not b.get("nzsav") or b["nzsav"] not in league:
                continue
            ours = [sorted((m["species"], m["level"]) for m in trainers[v["trainer"]]["party"]) for v in b["variants"]]
            if any(t in ours for t in league[b["nzsav"]]):
                matched += 1
            else:
                unmatched.append(b["id"])
        self.report[f"{game}: boss teams matching nuzlocke.app's league (species and levels)"] = (
            f"{matched} of {matched + len(unmatched)}" + (f"; differ: {unmatched}" if unmatched else ""))

    def totem_cards(self, game, source):
        if source[0] == "card":
            _, page, species, level = source
            for path, lines in W.sections(self.bp.text(page)):
                for c in W.cards(lines):
                    if c["species"] == species and c["level"] == level:
                        return [c], None
            raise SystemExit(f"{game}: no {species} Lv{level} card on {page}")
        _, page, spec = source
        species, level, hint = spec.get(game) or spec["*"]
        for path, lines in W.sections(self.bp.text(page)):
            if hint and hint not in path:
                continue
            cards = W.cards(lines)
            if cards and cards[0]["caption"].startswith("Totem") and norm(cards[0]["species"]) == norm(species) and cards[0]["level"] == level:
                raw = "\n".join(lines)
                m = re.search(r"Aura:\s*(.*?)'''", raw)
                aura = None
                if m:
                    stats = re.findall(r"\{\{stat\|([^|}]+)", m.group(1))
                    boost = re.match(r"\s*(\+\d)", m.group(1))
                    aura = f"The Totem's aura raises its {', '.join(stats)} by {boost.group(1)[1:] if boost else 1}; it calls its allies one at a time."
                return [c for c in cards if c["caption"].startswith(("Totem", "Ally"))], aura
        raise SystemExit(f"{game}: no Totem {species} Lv{level} on {page} (heading {hint})")

    # ------------------------------------------------------------ items
    def item_locations(self, game, locations):
        tag = C.GAMES[game]["tag"]
        loc_req = {l["id"]: l["requires"] for l in locations}
        page_place = {}
        for l in locations:
            page_place.setdefault(C.PLACES[l["id"]][2], l["id"])
        out, seen = [], set()
        for page, pid in page_place.items():
            if not page:
                continue
            for path, lines in W.sections(self.bp.text(page)):
                if not path or path[0] != "Items":
                    continue
                for row in W.itemlists(lines):
                    if tag not in row["games"]:
                        continue
                    m = re.search(r"\{\{TM\|(\d+)", row["raw_display"])
                    if m:
                        iid = f"tm{int(m.group(1)):02d}"
                    elif row["item"].endswith(" Z") or row["item"] in C.KEY_ITEM_NAMES:
                        iid = self.item_by_name(row["item"])
                    else:
                        continue
                    if not iid or iid not in self.item_by_id:
                        self.warn(f"{game}: item {row['item']!r} at {pid} has no id")
                        continue
                    if (iid, pid) in seen:
                        continue
                    seen.add((iid, pid))
                    out.append(OrderedDict(item=iid, quantity=1, method="gift" if row["where"].lower().startswith(("from ", "given")) else "item_ball",
                                           location=pid, area=None, requires=list(loc_req[pid]), hint=row["where"],
                                           source={"bulbapedia": f"{page} (Items)"}))
        for item, place, req, hint in C.KEY_GIFTS:
            if item not in self.item_by_id:
                continue
            if (item, place) in seen:  # Bulbapedia lists it there: add the gift's own gate
                for o in out:
                    if (o["item"], o["location"]) == (item, place):
                        o["requires"] = sorted(set(o["requires"] + req))
                continue
            out.append(OrderedDict(item=item, quantity=1, method="gift", location=place, area=None, requires=sorted(set(loc_req[place] + req)),
                                   hint=hint, source={"curated": "gen7_curated.KEY_GIFTS (Bulbapedia)"}))
        # The TMs the place pages do not list (bought in marts and the TM shop): the Generation VII TM list.
        vg = C.GAMES[game]["vg"]
        tms = {o["item"] for o in out if o["item"].startswith("tm")}
        by_page = {C.PLACES[l["id"]][2]: l["id"] for l in locations if C.PLACES[l["id"]][2]}
        unplaced = []
        alola = "\n".join(l for path, lines in W.sections(self.bp.text(C.TM_PAGE)) if path[:1] == ("Alola",) for l in lines)  # not Let's Go's Kanto
        for num, row in sorted(W.tm_locations(alola).items()):
            iid = f"tm{num:02d}"
            if iid in tms:
                continue
            where, links, price = row[vg]
            pid = next((by_page[t] for t in links if t in by_page), None) or next(
                (v for k, v in C.TM_PLACE_ALIASES.items() if k in links and v in loc_req), None)
            if pid is None:
                unplaced.append(f"{iid} ({where})")
                continue
            rec = OrderedDict(item=iid, quantity=1, method="mart" if price else "item_ball", location=pid, area=None,
                              requires=list(loc_req[pid]), hint=where)
            if price:
                rec["price"] = price
            rec["source"] = {"bulbapedia": f"{C.TM_PAGE}"}
            out.append(rec)
            tms.add(iid)
        self.report[f"{game}: TMs placed"] = f"{len(tms)}/100" + (f"; not at a place in the data: {unplaced}" if unplaced else "")
        return out

    # ------------------------------------------------------------ timeline
    def timeline(self, locations, bosses):
        by_place = defaultdict(list)
        for b in bosses:
            by_place[b.pop("_after") or b["location"]].append(b)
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
            raise SystemExit(f"bosses at unknown places: {list(by_place)}")
        bosses.sort(key=lambda b: b["order"])
        return tl

    # ------------------------------------------------------------ sprites and sets
    def build_sprites(self, store):
        sp = G.sprites()
        api_ids = {f[0]: f[3] for f in C.FORMS}
        out = {}
        for sid in list(self.species_num) + [f[0] for f in C.FORMS]:
            pid = api_ids.get(sid, self.species_num.get(sid))
            rec = OrderedDict()
            for kind, path in (("front", f"sprites/pokemon/{pid}.png"), ("icon", f"sprites/pokemon/versions/generation-vii/icons/{pid}.png")):
                data = sp.get(path)
                (store / kind).mkdir(parents=True, exist_ok=True)
                name = f"{sid}-{hashlib.sha256(data).hexdigest()[:8]}.png"
                (store / kind / name).write_bytes(data)
                rec[kind] = f"{SHARED}/sprites/{kind}/{name}"
            out[sid] = rec
        return out

    def build_sets_file(self, d, vg):
        raw = G.smogon()
        vg_items = [i for i in self.items if i["num"] <= G.MAX_ITEM[vg]]
        known = {norm(i["name"]) for i in vg_items}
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
                    if "moves" in st:  # a Z-Move named as a move: not a move here
                        st["moves"] = [m for m in st["moves"]]
        sets, warnings = build_sets(raw, self.species[vg], self.moves, self.abilities, vg_items, self.natures)
        if vg == "ultra_sun_ultra_moon":  # one list of the sets left out: the same in both pairs but for the Ultra games' additions
            self.warnings += warnings
        src = self.pin["smogon_sets"]
        dump(d / "sets.json", OrderedDict(**header("sets"), source={"name": "Smogon SM sets via pkmn/smogon", "url": src["url"],
                                                                    "commit": src["commit"], "path": src["path"], "license": src["license"]},
                                          species=sets))
        self.n_sets[vg] = sum(len(v) for v in sets.values())

    # ------------------------------------------------------------ games
    def finish_species(self, built, sprites):
        pools = {}
        for game, (locations, encounters, specials, *_rest) in built.items():
            got = set(C.STARTERS)
            for e in encounters:
                for m in e["methods"]:
                    got |= {s["species"] for s in m["species"]}
            for r in specials:
                got |= {r["species"]} if r.get("species") else set(r.get("species_options", []))
            pools[game] = got
        # What a game can have: its encounters, their pre-evolutions (by breeding), then everything they evolve into in
        # this version (Cosmoem becomes Solgaleo only in Sun and Ultra Sun).
        records, reach = {}, {}
        for game in built:
            slot = C.GAMES[game]["slot"]
            recs = json.loads(json.dumps(self.species[C.GAMES[game]["vg"]]))
            for x in recs:
                x["evolutions"] = [e for e in x["evolutions"] if e.pop("_version", slot) == slot]
            evo = {x["id"]: [e["to"] for e in x["evolutions"]] for x in recs}
            pre = defaultdict(set)
            for sid, tos in evo.items():
                for t in tos:
                    pre[t].add(sid)
            got, todo = set(), list(pools[game])
            while todo:  # backwards first
                sid = todo.pop()
                if sid not in got:
                    got.add(sid)
                    todo += pre[sid]
            todo = list(got)
            while todo:
                sid = todo.pop()
                for t in evo.get(sid, []):
                    if t not in got:
                        got.add(t)
                        todo.append(t)
            records[game], reach[game] = recs, got
        self.game_species = {}
        for game in built:
            other = C.GAMES[game]["counterpart"]
            recs = records[game]
            mine, theirs = reach[game], reach[other]
            for x in recs:
                x["version_exclusive"] = game if x["id"] in mine and x["id"] not in theirs else (
                    other if x["id"] in theirs and x["id"] not in mine else None)
                x["obtainable"] = x["id"] in mine
                base = next((f[1] for f in C.FORMS if f[0] == x["id"]), x["id"])
                url = {"nidoran_f": "nidoran-f", "nidoran_m": "nidoran-m", "mr_mime": "mr-mime", "ho_oh": "ho-oh", "mime_jr": "mime-jr",
                       "porygon_z": "porygon-z", "type_null": "type-null", "jangmo_o": "jangmo-o", "hakamo_o": "hakamo-o",
                       "kommo_o": "kommo-o", "tapu_koko": "tapu-koko", "tapu_lele": "tapu-lele", "tapu_bulu": "tapu-bulu",
                       "tapu_fini": "tapu-fini"}.get(base, base.replace("_", "-"))
                x["pokemondb_url"] = f"https://pokemondb.net/pokedex/{url}"
                x["sprites"] = sprites[x["id"]]
            # a version-only evolution leaves its other half unreachable: drop dangling references
            ids = {x["id"] for x in recs}
            for x in recs:
                x["evolutions"] = [e for e in x["evolutions"] if e["to"] in ids]
            self.game_species[game] = recs

    def game_json(self, game, locations, encounters, specials, bosses, trainers, timeline, item_locs):
        vg = C.GAMES[game]["vg"]
        by_id = {b["id"]: b for b in bosses}
        badges = [OrderedDict(id=i, num=n + 1, name=nm, leader=leader, boss=boss if boss in by_id else None)
                  for n, (i, nm, leader, boss) in enumerate(C.BADGES[vg])]
        field = OrderedDict((ride, OrderedDict(requires=[gate], badge=gate.split(":")[1], hm=None)) for ride, (gate, _) in C.RIDES.items())
        flags = [OrderedDict(id="champion", name="Champion", implies=[f"badge:{b[0]}" for b in C.BADGES[vg]],
                             description="Become Alola's first Champion at the Pokémon League. The post-game opens: Poni Island's last places, "
                                         "the Tapu, the Ultra Beasts."),
                 OrderedDict(id="event", name="Event", implies=[], unobtainable=True,
                             description="A Mystery Gift or event item that normal play cannot obtain (Magearna's QR code, the event Marshadow).")]
        methods = [OrderedDict(id=m, requires=list(METHOD_REQUIRES.get(m, []))) for m in METHOD_ORDER]
        src, lk = self.pin, self.lock
        g = OrderedDict(**header("game", game), id=game, name=C.GAMES[game]["name"], generation=GEN, region="alola", status="complete",
                        version_group=vg, shared_data=f"shared/{vg}", counterpart=C.GAMES[game]["counterpart"], evil_team=C.EVIL_TEAM,
                        starters=C.STARTERS, players=C.PLAYERS, badges=badges, field_moves=field, story_flags=flags,
                        encounter_methods=methods,
                        mechanics=OrderedDict(breeding=OrderedDict(location="paniola_ranch", label="the Paniola Ranch Pokémon Nursery",
                                                                   requires=list(C.PLACES["paniola_ranch"][4]))),
                        timeline=timeline,
                        files=OrderedDict(species="species.json", learnsets="learnsets.json", tutors="tutors.json", locations="locations.json",
                                          encounters="encounters.json", special_encounters="special_encounters.json", items="items.json",
                                          item_locations="item_locations.json", trainers="trainers.json", bosses="bosses.json",
                                          sprites=f"../../{SHARED}/sprites/"),
                        counts=OrderedDict(species=len(self.species[vg]), locations=len(locations),
                                           encounter_tables=sum(len(e["methods"]) for e in encounters), special_encounters=len(specials),
                                           items=sum(i["num"] <= G.MAX_ITEM[vg] for i in self.items), item_locations=len(item_locs), trainers=len(trainers), bosses=len(bosses), tutors=0),
                        notes=C.GAME_NOTES[vg],
                        rule_hints=C.RULE_HINTS,
                        sources=[
                            {"id": "pkhex", "url": src["pkhex"]["url"], "commit": src["pkhex"]["commit"],
                             "role": "the games' own tables, as PKHeX dumps them: species, forms, learnsets, TM and tutor compatibility, "
                                     "evolutions, item and move names; its gift, static, Island Scan and trade lists (cross-check, trade details)"},
                            {"id": "bulbapedia", "url": "https://bulbapedia.bulbagarden.net",
                             "role": "wild tables (sub-areas, day and night, SOS allies, Island Scan days), gifts and trades, item placements and "
                                     "boss teams, at the revisions in tools/data/gen7_bulbapedia.lock.json (CC BY-NC-SA; facts, cited)"},
                            {"id": "pokeapi", "url": lk["pokeapi"]["url"], "commit": lk["pokeapi"]["commit"],
                             "role": "move data (rewound to Generation VII) and text; the second learnset source; the TM list's check"},
                        ] + ([{"id": "projectpokemon", "url": "https://projectpokemon.org/research/usum/",
                               "role": "Ultra Sun and Ultra Moon's trainer dump: boss natures and IVs, cross-check"},
                              {"id": "sciresm_encounters", "url": "https://gist.github.com/SciresM",
                               "role": "Ultra Sun and Ultra Moon's encounter-table dumps (gists pinned by revision and sha256 in "
                                       "tools/data/sources.lock.json): the second source for each wild table's species and rates"}]
                             if vg == "ultra_sun_ultra_moon" else []) + [
                            {"id": "nuzlocke_data", "url": lk["nuzlocke_data"]["url"], "commit": lk["nuzlocke_data"]["commit"],
                             "role": "which battles are bosses, their order and nuzlocke.app ids"},
                            {"id": "pokeapi_sprites", "url": src["pokeapi_sprites"]["url"], "commit": src["pokeapi_sprites"]["commit"],
                             "role": "front sprites and Generation VII box icons"},
                            {"id": "smogon_sets", "url": src["smogon_sets"]["url"], "commit": src["smogon_sets"]["commit"],
                             "role": "recommended sets (data/sets/gen7.json)"},
                        ])
        return g

    def write_game(self, game, data):
        d = OUT / "games" / game
        if d.exists():
            import shutil
            shutil.rmtree(d)
        d.mkdir(parents=True)
        vg = C.GAMES[game]["vg"]
        locations, encounters, specials, trainers, bosses, timeline, item_locs = data
        items = [i for i in json.loads(json.dumps(self.items)) if i["num"] <= G.MAX_ITEM[vg]]
        dump(d / "species.json", OrderedDict(**header("species", game), species=self.game_species[game]))
        dump(d / "learnsets.json", OrderedDict(**header("learnsets", game), learnsets=self.learnsets[vg]))
        dump(d / "tutors.json", OrderedDict(**header("tutors", game), tutors=[]))
        dump(d / "locations.json", OrderedDict(**header("locations", game), regions=[{"id": "alola", "name": "Alola"}], locations=locations))
        dump(d / "encounters.json", OrderedDict(**header("encounters", game), encounters=encounters))
        dump(d / "special_encounters.json", OrderedDict(**header("special_encounters", game), special_encounters=specials))
        dump(d / "items.json", OrderedDict(**header("items", game), items=items))
        dump(d / "item_locations.json", OrderedDict(**header("item_locations", game), item_locations=item_locs))
        dump(d / "trainers.json", OrderedDict(**header("trainers", game), trainers=trainers))
        dump(d / "bosses.json", OrderedDict(**header("bosses", game), bosses=bosses))
        dump(d / "game.json", self.game_json(game, locations, encounters, specials, bosses, trainers, timeline, item_locs))


def main():
    b = Gen7()
    b.load_ids()
    b.build_shared()
    import shutil
    shared = OUT / SHARED
    for d in [shared] + [OUT / "shared" / vg for vg in G.VERSION_GROUPS]:
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
    for vg in G.VERSION_GROUPS:
        b.write_shared(OUT / "shared" / vg)
    b.build_species()
    b.build_learnsets()
    b.load_pkhex_encounters()
    b.load_trainer_dump()
    built = OrderedDict()
    for game in C.GAMES:
        locations, encounters, raw = b.build_places(game)
        specials = b.build_specials(game, raw, locations)
        trainers, bosses = b.build_bosses(game, locations)
        timeline = b.timeline(locations, bosses)
        item_locs = b.item_locations(game, locations)
        b.crosscheck_wild(game, locations, encounters)
        built[game] = (locations, encounters, specials, trainers, bosses, timeline, item_locs)
    sprites = b.build_sprites(shared / "sprites")
    b.finish_species(built, sprites)
    for game, data in built.items():
        b.write_game(game, data)
    b.n_sets = {}
    for vg in G.VERSION_GROUPS:
        b.build_sets_file(OUT / "shared" / vg, vg)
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
