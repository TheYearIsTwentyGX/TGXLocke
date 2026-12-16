#!/usr/bin/env python3
"""Builds data/games/{sword,shield}, data/shared/sword_shield and the Sword and Shield sprites in data/shared/gen8.

    python3 -I tools/data/tgxdata/gen8.py    # once: caches the pinned sources (resumable)
    python3 -I tools/data/build_gen8.py      # offline from then on

Sources (tgxdata/gen8.py says what each is used for): PKHeX's dumps of the games' tables for
species, forms, learnsets, TM, TR and tutor compatibility, evolutions, and the gifts, statics and
trades; PokeAPI for every Galar place's wild tables (method, weather, rates), the Max Raid dens,
move data (rewound to Sword and Shield), text and the second learnset source; Bulbapedia (pinned
revisions) for the boss teams, the walkthrough's item lists and the TM and TR list; nuzlocke.app's
files for boss ids and a further check. PKHeX's wild slots check PokeAPI's species per place.
Places, gates and bosses are curated in tgxdata/gen8_curated.py. The output is contract v2
(docs/data-schema.md). Standard library only.

The Isle of Armor and the Crown Tundra are not built: their places, raids, tutors and bosses are
left out, though their species stay in species.json (the games' personal table has them).
"""

import hashlib
import json
import re
import sys
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from build_gen7 import (EGG_GROUPS, GAME_TYPES, GROWTH, STATS, TARGETS, apportion, cs_list, dump, english, flavor, header,  # noqa: E402
                        norm, slug, text)
from tgxdata import gen8 as G  # noqa: E402
from tgxdata import gen8_curated as C  # noqa: E402
from tgxdata import gen7_wiki as W  # noqa: E402
from tgxdata.pokeapi import GENERATIONS, tail_id  # noqa: E402
from tgxdata.smogon import build_sets  # noqa: E402
from tgxdata.typechart import chart, types as chart_types  # noqa: E402

REPO = HERE.parent.parent
OUT = REPO / "data"
SHARED = "shared/gen8"  # the sprites (shared with Brilliant Diamond and Shining Pearl: files are only added, never removed)
VG = G.VERSION_GROUP
SCHEMA_VERSION = 2
GEN = 8
TYPES = chart_types("gen6_plus")
GEN7_SHARED = OUT / "shared" / "ultra_sun_ultra_moon"
GEN7_GAME = OUT / "games" / "ultra_sun"

# PokeAPI's methods → the contract's.
METHODS = {"walk": "land", "overworld": "overworld", "overworld-flying": "overworld_flying", "overworld-dirt": "overworld_ground",
           "overworld-water": "overworld_water", "wanderer": "wanderer", "wanderer-water": "wanderer_water",
           "bubbling-spots": "fishing_bubbles", "berry-trees": "berry_tree", "max-raid": "max_raid"}
METHOD_ORDER = ["overworld", "land", "overworld_flying", "overworld_ground", "overworld_water", "fishing_bubbles", "berry_tree",
                "wanderer", "wanderer_water", "max_raid"]
SPECIAL_METHODS = {"static", "gift", "npc-trade"}
METHOD_REQUIRES = {"overworld_water": [C.WATER], "wanderer_water": [C.WATER]}
METHOD_NOTES = {
    "land": "Random encounters: the rustling tall grass ('!'), not seen until the battle starts.",
    "overworld": "Seen walking around before the battle.",
    "overworld_flying": "Seen flying overhead.",
    "overworld_ground": "Seen digging up out of the ground.",
    "overworld_water": "Seen on the water: the Rotom Bike's Water Mode reaches them.",
    "fishing_bubbles": "Fishing at a bubbling spot (the Fishing Rod is in the Bag from the start).",
    "berry_tree": "Shaking a Berry tree too long: a Pokémon drops out.",
    "wanderer": "Wanderers: strong Pokémon walking the area. Each has its own spawn, so they are listed with equal odds.",
    "wanderer_water": "Wanderers on the water (Water Mode needed). Each has its own spawn, so they are listed with equal odds.",
    "max_raid": ("Max Raid Battle dens: a den's Pokémon is fought with three partners and can then be caught. The rates average this "
                 "zone's dens and both their pools (common and rare), so they are approximate. A raid Pokémon caught above the "
                 "badges' catch limit has its level lowered to it."),
}
WEATHER = {"weather-normal": "normal", "weather-overcast": "overcast", "weather-raining": "raining", "weather-thunderstorm": "thunderstorm",
           "weather-intense-sun": "intense_sun", "weather-snowing": "snowing", "weather-snowstorm": "snowstorm",
           "weather-sandstorm": "sandstorm", "weather-fog": "fog"}
WEATHER_ORDER = list(WEATHER.values())
# PokeAPI labels most of the Wild Area's pre-Hall-of-Fame rows "max-den-rarity-special" (a mislabel: those are not raid rows).
PRE_HOF = {"story-progress-before-hall-of-fame", "max-den-rarity-special"}
POST_HOF = "story-progress-hall-of-fame"


class Gen8:
    def __init__(self):
        self.warnings = []
        self.report = OrderedDict()
        self.dropped_rows = Counter()  # (game, PokeAPI area, method) -> rows left out by C.WILD_DROPS
        self.lock = G.lock()
        self.pin = G.pin()
        self.pk = G.PKHeX()
        self.api = G.pokeapi()
        self.bp = G.bulbapedia()
        self.nz = G.nzdata()
        self.vg_order = {}
        for name, i in self.api.index("version-group").items():
            self.vg_order[name] = self.api.repo.json(self.api.path("version-group", i))["order"]

    def warn(self, msg):
        self.warnings.append(msg)

    def j(self, endpoint, ident):
        return self.api.repo.json(self.api.path(endpoint, ident))

    # ------------------------------------------------------------ ids
    def load_ids(self):
        """Gen 7's ids for what Gen 7 has, so a species, move, ability or item keeps its id across games; PKHeX's names slugged for the rest."""
        names = [n.replace("’", "'") for n in self.pk.lines("text/other/en/text_Species_en.txt")]
        from tgxdata import gen7_curated as C7
        forms7 = {f[0] for f in C7.FORMS}
        g7 = {x["dex"]: x for x in json.loads((GEN7_GAME / "species.json").read_text(encoding="utf-8"))["species"] if x["id"] not in forms7}
        self.species_num, self.species_name = OrderedDict(), {}
        for n in range(1, G.NATIONAL + 1):
            sid = g7[n]["id"] if n in g7 else slug(names[n])
            if n in g7 and slug(names[n]) != sid and norm(names[n]) != norm(g7[n]["name"].split(" (")[0]):
                raise SystemExit(f"species {n}: PKHeX {names[n]!r}, Gen 7 {sid!r}")
            self.species_num[sid] = n
            self.species_name[sid] = g7[n]["name"].split(" (")[0] if n in g7 else names[n]
        self.species_by_num = {n: s for s, n in self.species_num.items()}
        self.form_of = {}  # (dex, form index) → form id
        for fid, (base, idx, _api, name) in C.FORMS.items():
            self.form_of[(self.species_num[base], idx)] = fid
            region = "Galarian" if fid.endswith("_galar") else "Alolan" if fid.endswith("_alola") else None
            self.species_name[fid] = name or f"{self.species_name[base]} ({region})"
        for base, name in C.BASE_FORM_NAMES.items():
            self.species_name[base] = name

        g7m = {m["num"]: m for m in json.loads((GEN7_SHARED / "moves.json").read_text(encoding="utf-8"))["moves"]}
        self.gen7_moves = g7m
        mnames = [n.replace("’", "'") for n in self.pk.lines("text/other/en/text_Moves_en.txt")]
        self.move_by_num = {n: g7m[n]["id"] if n in g7m else slug(mnames[n]) for n in range(1, G.MOVES + 1)}
        self.move_names = mnames
        self.move_num = {m: n for n, m in self.move_by_num.items()}
        self.api_move_num = {name: n for name, n in self.api.index("move").items() if n <= G.MOVES}

        g7a = {a["num"]: a for a in json.loads((GEN7_SHARED / "abilities.json").read_text(encoding="utf-8"))["abilities"]}
        anames = [n.replace("’", "'") for n in self.pk.lines("text/other/en/text_Abilities_en.txt")]
        self.ability_by_num = {n: (g7a[n]["id"] if n in g7a else slug(anames[n])) for n in range(1, G.ABILITIES + 1)}
        self.ability_names = anames
        self.gen7_abilities = g7a

        g7i = {i["num"]: i for i in json.loads((GEN7_GAME / "items.json").read_text(encoding="utf-8"))["items"]}
        inames = [n.replace("’", "'") for n in self.pk.lines("text/items/text_Items_en.txt")]
        self.item_by_num, seen = {}, set()
        for n, name in enumerate(inames):
            if n == 0 or n > G.MAX_ITEM or not name.strip() or name.strip() in ("???", "(none)"):
                continue
            iid = g7i[n]["id"] if n in g7i and norm(g7i[n]["name"]) == norm(name) else slug(name)
            if iid in seen:  # a name listed twice (the Z-Crystals' leftovers, two Rotom Catalogs): one record
                self.item_by_num[n] = iid
                continue
            seen.add(iid)
            self.item_by_num[n] = iid
        self.item_names = inames
        self.gen7_items = g7i

    def api_species(self, name):
        """PokeAPI's kebab species or form name → our id."""
        for fid, f in C.FORMS.items():
            if name == f[2]:
                return fid
        sid = slug(name.replace("-", " "))
        if sid in self.species_num or sid in C.FORMS:
            return sid
        while "_" in sid and sid not in self.species_num and sid not in C.FORMS:
            sid = sid.rsplit("_", 1)[0]
        if sid not in self.species_num and sid not in C.FORMS:
            raise SystemExit(f"PokeAPI species {name!r} has no id")
        return sid

    def api_move(self, name):
        n = self.api_move_num.get(name)
        if n is None:
            raise SystemExit(f"PokeAPI move {name!r} is not a Gen 8 move")
        return self.move_by_num[n]

    def bp_species(self, name, form=None, ndex=None):
        """A Bulbapedia species name (and form words) → our id."""
        name = W.clean(name).replace("’", "'")
        sid = None
        if ndex:
            n = int(re.sub(r"\D", "", ndex) or 0)
            sid = self.species_by_num.get(n)
            if re.search(r"\d+G$", ndex.strip()):
                form = "Galarian"
            elif re.search(r"\d+A$", ndex.strip()):
                form = "Alolan"
        if sid is None:
            by = {norm(v.split(" (")[0]): k for k, v in self.species_name.items() if k in self.species_num}
            sid = by.get(norm(name)) or by.get(norm(name.split("(")[0]))
        if sid is None:
            raise SystemExit(f"Bulbapedia species {name!r} has no id")
        if form:
            for word in re.split(r",\s*", W.clean(form).lower()):
                suffix = {"galarian": "galar", "galar": "galar", "alolan": "alola", "alola": "alola", "low key form": "low_key",
                          "female": "female", "midnight form": "midnight", "dusk form": "dusk", "midnight": "midnight", "dusk": "dusk",
                          "low key": "low_key", "low key form": "low_key", "lowkey": "low_key"}.get(word.strip().lstrip("-").strip())
                if suffix and f"{sid}_{suffix}" in self.species_name:
                    return f"{sid}_{suffix}"
        return sid

    def move_by_name(self, name):
        n = norm(name)
        for i, m in enumerate(self.move_names):
            if 0 < i <= G.MOVES and norm(m) == n:
                return self.move_by_num[i]
        if slug(name) in self.move_by_num.values():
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
        order = self.vg_order[G.API_VG]
        vgs = [G.API_VG]
        moves, changed, left_out = [], [], []
        for n in range(1, G.MOVES + 1):
            d = self.j("move", n)
            gen = GENERATIONS[d["generation"]["name"]]
            if (gen == 7 and d["pp"] == 1) or (gen == 8 and d["name"].startswith(("max-", "g-max-"))):
                left_out.append(self.move_by_num[n])  # Z-Moves (not in these games) and Max Moves (Dynamax turns a move into one)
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
                              power=vals["power"] if vals["power"] is not None else (0 if d["damage_class"]["name"] == "status" else 1),
                              accuracy=vals["accuracy"] or 0, pp=vals["pp"], priority=d["priority"])
            if n in self.gen7_moves:
                old = self.gen7_moves[n]
                rec.update(target=old["target"], effect=old["effect"], effect_chance=vals["effect_chance"] or 0, flags=old["flags"])
                if [k for k in ("type", "power", "accuracy", "pp", "category") if rec[k] != old[k]]:
                    changed.append(mid)
            else:
                meta = d.get("meta") or {}
                plain_hit = ((meta.get("category") or {}).get("name") == "damage" and not d["stat_changes"] and not meta.get("drain")
                             and not meta.get("healing") and not meta.get("flinch_chance") and not meta.get("crit_rate")
                             and meta.get("min_hits") is None and d["priority"] == 0)
                rec.update(target=TARGETS[d["target"]["name"]], effect="hit" if plain_hit else mid,
                           effect_chance=vals["effect_chance"] or 0, flags=[])
            rec["description"] = flavor(d["flavor_text_entries"], vgs) or (self.gen7_moves[n]["description"] if n in self.gen7_moves else "")
            moves.append(rec)
        self.moves = moves
        self.move_by_id = {m["id"]: m for m in moves}
        self.left_out_moves = set(left_out)
        self.report["Z-Moves and Max Moves left out of moves.json"] = len(left_out)
        self.report["moves changed since Generation VII (PokeAPI)"] = len(changed)
        for m in moves:
            if m["type"] not in TYPES:
                raise SystemExit(f"move {m['id']} has type {m['type']}")

        self.abilities = []
        for n in range(1, G.ABILITIES + 1):
            d = self.j("ability", n)
            self.abilities.append(OrderedDict(id=self.ability_by_num[n], num=n, name=self.ability_names[n],
                                              description=flavor(d["flavor_text_entries"], vgs)
                                              or (self.gen7_abilities[n]["description"] if n in self.gen7_abilities else "")))
        self.natures = json.loads((GEN7_SHARED / "natures.json").read_text(encoding="utf-8"))["natures"]
        names = [n for n in self.pk.lines("text/other/en/text_Natures_en.txt") if n.strip()][:25]
        if [n["name"] for n in self.natures] != names:
            raise SystemExit("Gen 8's nature names differ from Gen 7's natures.json")
        self.types = [OrderedDict(id=t, name=t.capitalize(), num=i) for i, t in enumerate(TYPES)]

        # Items: PKHeX's names by the games' item numbers; PokeAPI (by its Gen 8 game index) for prices, pockets and text.
        api_items = {}
        for name, i in self.api.index("item").items():
            d = self.j("item", i)
            for g in d["game_indices"]:
                if g["generation"]["name"] == "generation-viii":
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
                elif re.fullmatch(r"t[mr]\d\d", iid):
                    pocket = "tm_case"
                elif cat in ("plot-advancement", "gameplay", "event-items") or self.item_names[n] in C.KEY_ITEM_NAMES:
                    pocket = "key_items"
                else:
                    pocket = "items"
            price = 0
            if d:
                price = next((p["purchase_price"] for p in d.get("prices", []) if p["version_group"]["name"] in vgs and p["purchase_price"]),
                             d.get("cost") or 0)
            desc = flavor(d["flavor_text_entries"], vgs, "text") if d else ""
            if not desc and n in self.gen7_items:
                desc = self.gen7_items[n]["description"]
            rec = OrderedDict(id=iid, num=n, name=self.item_names[n], price=price, pocket=pocket,
                              key_item=pocket in ("key_items", "tm_case"), description=desc)
            if iid in C.KEY_ITEM_UNLOCKS:
                rec["unlocks"] = C.KEY_ITEM_UNLOCKS[iid]
            items.append(rec)
        self.items = items
        self.item_by_id = {i["id"]: i for i in items}

        # TMs (TM00-TM99) and TRs (TR00-TR99): PKHeX's machine tables, checked against PokeAPI's.
        src = self.pk.text("PKHeX.Core/PersonalInfo/Info/PersonalInfo8SWSH.cs")
        tm_moves, tr_moves = cs_list(src, "MachineMovesTechnical"), cs_list(src, "MachineMovesRecord")
        if len(tm_moves) != 100 or len(tr_moves) != 100:
            raise SystemExit(f"PKHeX: {len(tm_moves)} TMs, {len(tr_moves)} TRs")
        self.type_tutor_moves = cs_list(src, "TypeTutorMoves")
        self.machines = ([OrderedDict(item=f"tm{i:02d}", kind="tm", number=i, move=self.move_by_num[m]) for i, m in enumerate(tm_moves)]
                         + [OrderedDict(item=f"tr{i:02d}", kind="tr", number=i, move=self.move_by_num[m]) for i, m in enumerate(tr_moves)])
        api_rows = {}
        for n in range(1, G.MOVES + 1):
            for m in self.j("move", n).get("machines", []):
                if m["version_group"]["name"] == G.API_VG:
                    api_rows[self.j("machine", tail_id(m["machine"]["url"]))["item"]["name"]] = self.move_by_num[n]
        diff = [r["item"] for r in self.machines if api_rows.get(r["item"]) != r["move"]]
        self.report["TMs and TRs: PokeAPI = PKHeX"] = f"{200 - len(diff)}/200" + (f" (differ or missing: {diff})" if diff else "")
        for m in self.machines:
            it = self.item_by_id.get(m["item"])
            if not it:
                raise SystemExit(f"no item {m['item']}")
            it["machine"] = OrderedDict(kind=m["kind"], number=m["number"], move=m["move"])
            it["pocket"], it["key_item"] = "tm_case", True

    def write_shared(self, d):
        dump(d / "types.json", OrderedDict(**header("types"), era="gen6_plus", types=self.types, chart=chart("gen6_plus")))
        dump(d / "moves.json", OrderedDict(**header("moves"), moves=self.moves,
                                           notes=("Generation VIII values (PokeAPI, past values rewound to Sword and Shield); names from PKHeX's "
                                                  "text. Moves Generation VII had keep its ids, targets, effects and flags; later moves carry "
                                                  "PokeAPI's target, no flags, and effect 'hit' when they only deal damage. Z-Moves and Max Moves "
                                                  "are left out: Dynamax turns a Pokémon's moves into Max Moves for three turns.")))
        dump(d / "machines.json", OrderedDict(**header("machines"), machines=self.machines,
                                              notes=("100 TMs (TM00-TM99), reusable, and 100 TRs (TR00-TR99), used up when taught. No HMs "
                                                     "(PKHeX's machine tables, checked against PokeAPI).")))
        dump(d / "abilities.json", OrderedDict(**header("abilities"), abilities=self.abilities))
        dump(d / "natures.json", OrderedDict(**header("natures"), natures=self.natures,
                                             notes="Same 25 natures as Generations III to VII. Mints change a Pokémon's stat nature."))

    # ------------------------------------------------------------ species
    def personal_index(self, dex, form):
        if form == 0:
            return dex
        p = self.personal[dex]
        start = int.from_bytes(p[0x1E:0x20], "little")
        if form >= p[0x20] or not start:
            raise SystemExit(f"species {dex} has no form {form}")
        return start + form - 1

    def build_species(self):
        self.personal = self.pk.personal()
        evos = self.pk.evolutions()
        out, pidx = [], {}
        for n in range(1, G.NATIONAL + 1):
            if not self.personal[n][0x21] & 0x40:  # not in Sword and Shield
                continue
            sid = self.species_by_num[n]
            pidx[sid] = n
            out.append(self.species_record(sid, n, self.personal[n], evos[n]))
            for fid, (base, idx, _api, _name) in C.FORMS.items():
                if base == sid:
                    i = self.personal_index(n, idx)
                    if not self.personal[i][0x21] & 0x40:
                        raise SystemExit(f"form {fid} is not in Sword and Shield")
                    pidx[fid] = i
                    out.append(self.species_record(fid, n, self.personal[i], evos[i]))
        ids = {x["id"] for x in out}
        prev = {}
        for x in out:
            x["evolutions"] = [e for e in x["evolutions"] if e["to"] in ids]
            for e in x["evolutions"]:
                prev.setdefault(e["to"], x["id"])

        def root(s):
            while s in prev:
                s = prev[s]
            return s

        for x in out:
            x["evolves_from"] = prev.get(x["id"])
            x["family"] = root(x["id"])
        self.species, self.pidx = out, pidx
        self.species_by_id = {x["id"]: x for x in out}
        self.report["species in Sword and Shield (PKHeX's personal table), forms included"] = len(out)

    def species_record(self, sid, dex, p, evos):
        u16 = lambda o: int.from_bytes(p[o:o + 2], "little")  # noqa: E731
        types = list(OrderedDict.fromkeys(GAME_TYPES[t] for t in (p[6], p[7])))
        abil = [self.ability_by_num[a] for a in OrderedDict.fromkeys((u16(0x18), u16(0x1A))) if a]
        ha = self.ability_by_num.get(u16(0x1C))
        g = p[0x12]
        female = None if g == 255 else 0.0 if g == 0 else 100.0 if g == 254 else {31: 12.5, 63: 25.0, 127: 50.0, 191: 75.0, 225: 87.5}.get(
            g, round(g * 100 / 256 * 2) / 2)
        held = OrderedDict()
        for k, off in (("common", 0x0C), ("rare", 0x0E), ("very_rare", 0x10)):
            if u16(off):
                held[k] = self.item_by_num[u16(off)]
        ev = u16(0x0A)
        evy = OrderedDict((k, (ev >> (2 * i)) & 3) for i, k in enumerate(STATS) if (ev >> (2 * i)) & 3)
        rec = OrderedDict(id=sid, dex=dex, name=self.species_name[sid], types=types,
                          base_stats=OrderedDict((k, p[{"hp": 0, "atk": 1, "def": 2, "spa": 4, "spd": 5, "spe": 3}[k]])
                                                 for k in ("hp", "atk", "def", "spa", "spd", "spe")),
                          abilities=abil)
        if ha and ha not in abil:
            rec["hidden_ability"] = ha
        eggs = list(OrderedDict.fromkeys(EGG_GROUPS[e] for e in (p[0x16], p[0x17])))
        rec.update(growth_rate=GROWTH[p[0x15]], catch_rate=p[8], base_exp=u16(0x22),
                   ev_yield=OrderedDict((k, evy[k]) for k in ("hp", "atk", "def", "spa", "spd", "spe") if k in evy),
                   female_percent=female, gender_ratio_byte=g, egg_groups=eggs, egg_cycles=p[0x13], base_friendship=p[0x14],
                   safari_flee_rate=0, held_items=held, evolutions=self.evolutions(sid, evos))
        return rec

    def evolutions(self, sid, evos):
        """Each distinct evolution once: Milcery's nine Sweets are one evolution into Alcremie, whose forms we fold."""
        out = []
        for rec in (self.evolution(sid, e) for e in evos):
            if rec and rec not in out:
                out.append(rec)
        return out

    def evolution(self, sid, e):
        kind, arg, sp, form, level = e
        if not sp:
            return None
        to = self.form_of.get((sp, form)) or self.species_by_num[sp]
        if (sp, form) not in self.form_of and form and to in {f[0] for f in C.FORMS.values()}:
            return None  # a form we fold into the base (Alcremie's sweets): the evolution is the base species once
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
        elif kind in (9, 10, 11, 12, 13, 15, 23, 24, 25, 26, 27, 28, 31, 32, 33, 34, 40, 46, 47):
            rec.update(lv)
            rec["condition"] = {9: "atk_gt_def", 10: "atk_eq_def", 11: "atk_lt_def", 12: "personality_silcoon", 13: "personality_cascoon",
                                15: "shedinja_spare_slot_and_ball", 23: "male", 24: "female", 34: "female", 25: "magnetic_field", 26: "moss_rock",
                                27: "ice_rock", 28: "upside_down", 31: "rain", 32: "day", 33: "night", 40: "dusk",
                                46: "nature_amped", 47: "nature_low_key"}[kind]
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
        elif kind in (36, 37, 38):
            rec.update(lv)
            if kind == 36:  # Cosmoem: Solgaleo in Sword, Lunala in Shield (the game version, 44 or 45)
                rec["_version"] = (arg - 44) % 2
            else:  # Rockruff: the form follows the time of day
                rec["condition"] = "day" if kind == 37 else "night"
        elif kind == 43:  # Galarian Farfetch'd: three critical hits in one battle
            rec.update(method="level", condition="critical_hits_3")
        elif kind == 44:  # Galarian Yamask: lose 49 HP without fainting, then pass under the Dusty Bowl's stone arch
            rec.update(method="level", condition="at_dusty_bowl_after_49_damage")
        elif kind == 45:  # Milcery: spin while it holds a Sweet
            rec.update(method="item", condition="spin_holding_sweet")
        elif kind in (48, 49):  # Kubfu: the Isle of Armor's towers
            rec.update(method="level", condition="at_tower_of_" + ("darkness" if kind == 48 else "waters"))
        else:
            raise SystemExit(f"unmapped evolution type {kind} → {to}")
        return rec

    # ------------------------------------------------------------ learnsets
    def build_learnsets(self):
        lvl, egg = self.pk.learnsets(), self.pk.egg_moves()
        out = OrderedDict()
        by = self.species_by_id
        egg_of = {sid: [self.move_by_num[m] for m in egg[i]] if i < len(egg) else [] for sid, i in self.pidx.items()}
        for x in self.species:
            i = self.pidx[x["id"]]
            p = self.personal[i]
            tms = [f"tm{k:02d}" for k in range(100) if p[0x28 + (k >> 3)] & (1 << (k & 7))]
            trs = [f"tr{k:02d}" for k in range(100) if p[0x3C + (k >> 3)] & (1 << (k & 7))]
            tutor = [self.move_by_num[m] for k, m in enumerate(self.type_tutor_moves) if p[0x38] & (1 << k)]
            rec = OrderedDict(level_up=[[lv, self.move_by_num[m]] for lv, m in lvl[i]], machines=tms + trs, tutor=tutor)
            stage, eggs = x["id"], egg_of.get(x["id"], [])
            if not eggs:
                for cand in self.chain(by, x["id"]):
                    if egg_of.get(cand):
                        eggs, stage = egg_of[cand], cand
                        break
            rec["egg"] = eggs
            if stage != x["id"] and eggs:
                rec["egg_moves_from"] = stage
            out[x["id"]] = rec
        self.learnsets = out
        self.crosscheck_learnsets(out)

    def chain(self, by, sid):
        out, s = [], by[sid]["evolves_from"]
        while s:
            out.insert(0, s)
            s = by[s]["evolves_from"]
        return out

    def crosscheck_learnsets(self, out):
        """PokeAPI's Sword and Shield learnsets against PKHeX's: the second source."""
        machine_of = {m["move"]: m["item"] for m in self.machines}
        lv_same = tm_same = egg_same = tutor_same = n = 0
        diffs = []
        for sid, rec in out.items():
            pid = C.FORMS[sid][2] if sid in C.FORMS else self.species_num[sid]
            p = self.j("pokemon", self.api.id_of("pokemon", pid) if isinstance(pid, str) else pid)
            rows = defaultdict(set)
            for m in p["moves"]:
                for v in m["version_group_details"]:
                    if v["version_group"]["name"] == G.API_VG and self.api_move_num.get(m["move"]["name"]):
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
            if {self.api_move(mv) for _, mv in rows["tutor"]} >= set(rec["tutor"]):
                tutor_same += 1
        self.report[f"learnsets: PokeAPI = PKHeX (level-up, TM/TR, egg, type tutor) of {n}"] = f"{lv_same}, {tm_same}, {egg_same}, {tutor_same}"
        if diffs:
            self.report["level-up differences (first 12)"] = diffs

    def default_moves(self, sid, level):
        known = []
        for lv, mv in self.learnsets[sid]["level_up"]:
            if lv <= level and mv not in known:
                known.append(mv)
        return known[-4:]

    # ------------------------------------------------------------ places and wild tables
    def load_areas(self):
        """PokeAPI's Galar areas by name, and each location's Max Raid den areas."""
        self.areas, self.dens = {}, defaultdict(list)
        for l in self.api.resource("region", G.REGION)["locations"]:
            loc = self.api.resource("location", tail_id(l["url"]))
            for a in loc["areas"]:
                d = self.api.resource("location-area", tail_id(a["url"]))
                self.areas[a["name"]] = d
                if "-max-den-" in a["name"]:
                    self.dens[loc["name"]].append(d)

    def rows(self, game, area):
        """An area's rows for one version: ``[(method, {conditions}, species id, chance, min, max)]``, before the Hall of Fame."""
        out = []
        for pe in area["pokemon_encounters"]:
            sid = self.api_species(pe["pokemon"]["name"])
            for vd in pe["version_details"]:
                if vd["version"]["name"] != G.VERSIONS[game]:
                    continue
                for e in vd["encounter_details"]:
                    conds = {c["name"] for c in e["condition_values"]}
                    if POST_HOF in conds:
                        continue
                    if (area["name"], e["method"]["name"]) in C.WILD_DROPS:
                        self.dropped_rows[(game, area["name"], e["method"]["name"])] += 1
                        continue
                    if e["method"]["name"] != "max-raid":
                        conds -= PRE_HOF
                    fix = C.WILD_FIXES.get((game, area["name"], sid))
                    if fix:
                        self.report.setdefault("wild species corrected from PKHeX's slots", []).append(f"{game} {area['name']}: {sid} → {fix}")
                        sid = fix
                    out.append((e["method"]["name"], conds, sid, e["chance"], e["min_level"], e["max_level"]))
        return out

    def build_places(self, game):
        locations, encounters, raw = [], [], []
        for pid in C.ORDER:
            name, kind, areas, requires, postgame = C.PLACES[pid]
            loc_areas, enc_areas = [], []
            location_name = None
            for api_area, suffix, aname, areq in areas:
                aid = pid if suffix is None else f"{pid}_{suffix}"
                d = self.areas.get(api_area)
                if d is None:
                    raise SystemExit(f"PokeAPI has no area {api_area}")
                location_name = location_name or d["location"]["name"]
                rows = self.rows(game, d)
                wild = defaultdict(list)
                for r in rows:
                    m = r[0]
                    if m in SPECIAL_METHODS or (kind != C._W and m in ("wanderer", "wanderer-water")):
                        raw.append(dict(place=pid, area=aid, method=m, conds=r[1], species=r[2], level=r[4], max_level=r[5], area_requires=areq))
                    elif m in METHODS:
                        wild[METHODS[m]].append(r)
                    else:
                        raise SystemExit(f"{api_area}: unmapped method {m}")
                tables = []
                for method in METHOD_ORDER:
                    if wild.get(method):
                        tables += self.method_tables(game, f"{api_area} {method}", method, wild[method])
                if suffix is None and kind == C._W:
                    tables += self.raid_tables(game, location_name)
                rec = OrderedDict(id=aid, name=aname or name, map=aname or name, has_wild_encounters=bool(tables))
                if areq:
                    rec["requires"] = list(areq)
                loc_areas.append(rec)
                if tables:
                    encounters.append(OrderedDict(area=aid, location=pid, variant="default", requires=list(areq), methods=tables))
                    enc_areas.append(aid)
            locations.append(OrderedDict(id=pid, name=name, region="galar", kind=kind, requires=list(requires), postgame=postgame,
                                         encounter_areas=enc_areas, areas=loc_areas))
        return locations, encounters, raw

    def method_tables(self, game, where, method, rows):
        """One method's tables: one per weather, or one without conditions when every weather has the same table."""
        by_weather = defaultdict(list)
        for m, conds, sid, chance, lo, hi in rows:
            w = [WEATHER[c] for c in conds if c in WEATHER]
            rest = [c for c in conds if c not in WEATHER]
            if rest or len(w) > 1:
                raise SystemExit(f"{where}: unexpected conditions {sorted(conds)}")
            by_weather[w[0] if w else None].append((sid, chance, lo, hi))
        tables = OrderedDict((w, self.table_species(where, method, rs)) for w, rs in by_weather.items())
        # A zone can have a table for every weather (Greedent by the Giant's Mirror's trees) beside its weather tables: it stays
        # the default table, and the weather ones are the zone's other spawns.
        weathered = [w for w in tables if w]
        if weathered:
            if set(weathered) != set(WEATHER_ORDER):
                self.warn(f"{game}: {where} has weathers {sorted(weathered)} only")
            if None not in tables and len({json.dumps(t) for t in tables.values()}) == 1:
                tables = OrderedDict([(None, next(iter(tables.values())))])
        out = []
        for w in sorted(tables, key=lambda w: -1 if w is None else WEATHER_ORDER.index(w)):
            species, approx = tables[w]
            rec = OrderedDict(method=method)
            if w:
                rec["conditions"] = [f"weather:{w}"]
            rec["requires"] = sorted(set(METHOD_REQUIRES.get(method, []) + (C.WEATHER_REQUIRES.get(w, []) if w else [])))
            rec["species"] = species
            if approx:
                rec["approximate"] = True
            extra = "In every weather, beside the weather's own table." if w is None and weathered and None in tables else None
            notes = " ".join(x for x in (METHOD_NOTES.get(method), extra, C.WEATHER_NOTES.get(w) if w else None) if x)
            if notes:
                rec["notes"] = notes
            out.append(rec)
        return out

    def table_species(self, where, method, rows):
        """``([{species, rate, min_level, max_level}], approximate)``: a species listed twice is one row; wanderers get equal shares."""
        agg = OrderedDict()
        for sid, chance, lo, hi in rows:
            a = agg.setdefault(sid, [0, lo, hi])
            a[0] += chance
            a[1], a[2] = min(a[1], lo), max(a[2], hi)
        approx = False
        if method.startswith("wanderer"):
            rates = apportion([1] * len(agg), 100)
            approx = True
        else:
            rates = [a[0] for a in agg.values()]
            if sum(rates) != 100:
                self.warn(f"{where}: rates sum to {sum(rates)}")
                rates, approx = apportion(rates, 100), True
        out = [OrderedDict(species=sid, rate=r, min_level=a[1], max_level=a[2]) for (sid, a), r in zip(agg.items(), rates)]
        out.sort(key=lambda r: (-r["rate"], r["species"]))
        return out, approx

    def raid_tables(self, game, location_name):
        """The zone's Max Raid dens: one table per star rating, each den's common and rare pool weighted the same."""
        pools = defaultdict(lambda: defaultdict(list))  # stars → (den, rarity) → rows
        for den in self.dens.get(location_name, []):
            for m, conds, sid, chance, lo, hi in self.rows(game, den):
                if m != "max-raid":
                    raise SystemExit(f"{den['name']}: method {m}")
                stars = [int(re.search(r"(\d)-star", c).group(1)) for c in conds if c.startswith("max-den-rating-")]
                rarity = [c for c in conds if c.startswith("max-den-rarity-")]
                if len(stars) != 1 or len(rarity) != 1:
                    raise SystemExit(f"{den['name']}: conditions {sorted(conds)}")
                pools[stars[0]][(den["name"], rarity[0])].append((sid, chance, lo, hi))
        out = []
        sixth = C.BADGES[game][5][0]
        for stars in sorted(pools):
            weight, levels = defaultdict(float), {}
            for rows in pools[stars].values():
                total = sum(r[1] for r in rows)
                for sid, chance, lo, hi in rows:
                    weight[sid] += chance / total
                    a, b = levels.get(sid, (lo, hi))
                    levels[sid] = (min(a, lo), max(b, hi))
            ids = sorted(weight, key=lambda s: (-weight[s], s))
            rates = apportion([weight[s] for s in ids], 100)
            species = sorted([OrderedDict(species=s, rate=r, min_level=levels[s][0], max_level=levels[s][1]) for s, r in zip(ids, rates)],
                             key=lambda r: (-r["rate"], r["species"]))
            req = [r.replace("{6}", sixth) for r in C.RAID_STARS[stars]]
            out.append(OrderedDict(method="max_raid", conditions=[f"stars:{stars}"], requires=req, species=species, approximate=True,
                                   notes=f"{stars}★ dens ({len(pools[stars]) // 2} dens). " + METHOD_NOTES["max_raid"]))
        return out

    # ------------------------------------------------------------ specials
    def load_pkhex_encounters(self):
        """PKHeX's gifts, statics and trades for one game: ``{game: [{species, form, level, location, trade, ability, nature, ivs}]}``."""
        src = self.pk.text(G.PKHEX_CODE[0])
        self.pk_static = defaultdict(list)
        for block, games in (("StaticSWSH", ("sword", "shield")), ("StaticSW", ("sword",)), ("StaticSH", ("shield",))):
            body = re.search(r"EncounterStatic8\[\] " + block + r"\s*=\s*\[(.*?)\n    \];", src, re.S).group(1)
            for m in re.finditer(r"new\([^)]*\)\s*\{(.*?)\},", body):
                kv = dict(re.findall(r"(\w+)\s*=\s*([^,]+?(?:\([^)]*\))?)\s*(?:,|$)", m.group(1)))
                rec = {"species": int(kv["Species"]), "form": int(kv.get("Form", "0")), "level": int(kv["Level"]),
                       "location": int(kv.get("Location", "0")), "trade": False}
                for g in games:
                    self.pk_static[g].append(rec)
        for block, games in (("TradeSWSH", ("sword", "shield")), ("TradeSW", ("sword",)), ("TradeSH", ("shield",))):
            body = re.search(r"EncounterTrade8\[\] " + block + r"\s*=\s*\[(.*?)\n    \];", src, re.S).group(1)
            for m in re.finditer(r"new\((TradeNames, \d+|TradeOT_R1),\s*\w+\s*,\s*(\d+),\s*(\d+),[^)]*\)\s*\{(.*?)\},", body):
                kv = dict(re.findall(r"(\w+)\s*=\s*([^,]+?(?:\([^)]*\))?)\s*(?:,|$)", m.group(4)))
                rec = {"species": int(m.group(2)), "form": int(kv.get("Form", "0")), "level": int(m.group(3)), "trade": True,
                       "dlc": m.group(1) == "TradeOT_R1", "ability": kv.get("Ability"), "nature": kv.get("Nature"), "ivs": kv.get("IVs")}
                for g in games:
                    self.pk_static[g].append(rec)

    def build_specials(self, game, raw, locations):
        loc_req = {l["id"]: l["requires"] for l in locations}
        out = OrderedDict()
        names = {}
        for s in raw:
            sid, pid = s["species"], s["place"]
            key = C.SPECIAL_ALIASES.get(sid, sid)
            spec = C.SPECIALS.get((pid, key)) or C.SPECIALS.get((pid, "*"))
            conds = sorted(s["conds"])
            if spec is None:
                if s["method"] == "npc-trade":
                    spec = (f"trade_{sid}", f"Trade for {self.species_name[sid]}", "trade", [], {})
                elif s["method"] in ("static", "wanderer", "wanderer-water"):
                    spec = (sid if sid not in names else f"{sid}_{pid}", self.species_name[sid], "static", [],
                            {"notes": "Stands in the overworld: one chance, it doesn't come back."})
                else:
                    raise SystemExit(f"{game}: {s['method']} {sid} at {pid} has no entry in gen8_curated.SPECIALS")
            xid, name, typ, req, opts = spec
            rec = out.get(xid)
            if rec is None:
                names[sid] = xid
                rec = OrderedDict(id=xid, type=typ, name=name, location=pid, area=s["area"] if s["area"] != pid else None, species=sid,
                                  level=s["level"])
                if opts.get("choice_group"):
                    rec["choice_group"] = opts["choice_group"]
                if typ == "trade":
                    asked = [c[len("trade-"):] for c in conds if c.startswith("trade-")]
                    if len(asked) != 1:
                        raise SystemExit(f"{game}: trade {sid} at {pid}: conditions {conds}")
                    rec["requested_species"] = self.api_species(asked[0])
                    self.trade_details(game, rec)
                elif [c for c in conds if not (typ == "fossil" and c.startswith("item-fossilized-"))]:
                    raise SystemExit(f"{game}: {typ} {sid} at {pid}: conditions {conds}")
                rec["requires"] = sorted(set(loc_req[pid] + list(s["area_requires"]) + list(req)))
                if opts.get("legendary"):
                    rec["legendary"] = True
                rec["notes"] = opts.get("notes", "")
                rec["source"] = {"pokeapi": f"location-area {s['area']} ({s['method']})"}
                out[xid] = rec
            elif sid != rec.get("species") and sid not in rec.get("species_options", []):
                opts_l = rec.pop("species_options", None) or [rec.pop("species")]
                rec["species_options"] = opts_l + [sid]
                rec["level"] = min(rec["level"], s["level"])
        fixed = []
        for rec in out.values():
            r2 = OrderedDict((k, rec[k]) for k in ("id", "type", "name", "location", "area", "species", "species_options") if k in rec)
            r2.update((k, v) for k, v in rec.items() if k not in r2)
            fixed.append(r2)
        for games, xid, name, typ, sp, lvl, loc, req, opts in C.EXTRA_SPECIALS:
            if game not in games:
                continue
            rec = OrderedDict(id=xid, type=typ, name=name, location=loc, area=None, species=sp, level=lvl,
                              requires=sorted(set(loc_req[loc] + list(req))), notes=opts["notes"],
                              source={"curated": "gen8_curated.EXTRA_SPECIALS (PKHeX, Bulbapedia)"})
            fixed.append(rec)
        order = {l["id"]: i for i, l in enumerate(locations)}
        fixed.sort(key=lambda r: order.get(r["location"], 10 ** 6))
        self.check_specials(game, fixed)
        return fixed

    def dex_of(self, sid):
        return (self.species_num[C.FORMS[sid][0]], C.FORMS[sid][1]) if sid in C.FORMS else (self.species_num[sid], 0)

    def trade_details(self, game, rec):
        """A trade's nature, ability and IVs, from PKHeX's trade list (matched by species and level)."""
        dex, form = self.dex_of(rec["species"])
        hits = [t for t in self.pk_static[game] if t["trade"] and not t["dlc"] and t["species"] == dex and t["level"] == rec["level"]]
        if not hits:  # PokeAPI's level is off (Yamask, 36 for the game's 35): the game's own trade table wins when it has one such trade
            hits = [t for t in self.pk_static[game] if t["trade"] and not t["dlc"] and t["species"] == dex]
            if len(hits) == 1:
                self.report.setdefault("trade levels corrected from PKHeX (PokeAPI → game)", set()).add(
                    f"{rec['species']} {rec['level']} → {hits[0]['level']}")
                rec["level"] = hits[0]["level"]
        if len(hits) != 1:
            self.warn(f"{game}: trade {rec['species']} Lv{rec['level']} matches {len(hits)} PKHeX trades")
            return
        t, x = hits[0], self.species_by_id[rec["species"]]
        ab = {"OnlyFirst": x["abilities"][0], "OnlySecond": x["abilities"][-1], "OnlyHidden": x.get("hidden_ability")}.get(t["ability"])
        if ab:
            rec["ability"] = ab
        if t["nature"]:
            rec["nature"] = t["nature"].split(".")[-1].lower()
        if t["ivs"] == "TradeIVs":
            rec["ivs"] = OrderedDict((k, 15) for k in ("hp", "atk", "def", "spe", "spa", "spd"))

    def check_specials(self, game, specials):
        """Every gift, static and trade against PKHeX's lists (species and level)."""
        pk = {(t["species"], t["level"]) for t in self.pk_static[game]}
        miss = []
        for r in specials:
            for sid in [r["species"]] if r.get("species") else r["species_options"]:
                dex, _form = self.dex_of(sid)
                if not any(k[0] == dex and k[1] == r["level"] for k in pk) and not (r["id"] == "motostoke_gym_mission" and any(k[0] == dex for k in pk)):
                    miss.append(f"{r['id']}:{sid} Lv{r['level']}")
        self.report[f"{game}: specials not in PKHeX's lists (species, level)"] = miss or 0

    # ------------------------------------------------------------ wild-table cross-check
    def crosscheck_wild(self, game, locations, encounters):
        """PokeAPI's tables against the games' own slots: each place's wild species against PKHeX's for that place, and back."""
        loc_names = self.pk.lines("text/locations/gen8/text_swsh_00000_en.txt")
        pk = defaultdict(set)
        for loc, _method, _weather, slots in self.pk.wild(game):
            if loc < len(loc_names):
                pk[norm(loc_names[loc].replace("’", "'"))] |= {self.form_of.get((sp, f)) or self.species_by_num[sp] for sp, f, _lo, _hi in slots if sp}
        ours = defaultdict(set)
        for e in encounters:
            for t in e["methods"]:
                if t["method"] not in ("max_raid", "wanderer", "wanderer_water"):  # PKHeX keeps wanderers apart from the slots
                    ours[e["location"]] |= {r["species"] for r in t["species"]}
        same, differ, missing, extra = 0, [], [], []
        for l in locations:
            if l["id"] not in ours:
                continue
            theirs = pk.get(norm(l["name"]))
            if theirs is None:
                missing.append(l["id"])
                continue
            if ours[l["id"]] <= theirs:
                same += 1
            else:
                differ.append(f"{l['id']} (+{sorted(ours[l['id']] - theirs)})")
            if theirs - ours[l["id"]]:
                extra.append(f"{l['id']} ({len(theirs - ours[l['id']])})")
        self.report[f"{game}: places whose wild species are all in PKHeX's slots for that place"] = (
            f"{same} of {same + len(differ)}" + (f"; not: {differ}" if differ else "") + (f"; no PKHeX place by that name: {missing}" if missing else ""))
        if extra:
            self.report[f"{game}: places where PKHeX has species PokeAPI's tables lack (count)"] = extra
        dropped = {f"{a} {m}": n for (g, a, m), n in sorted(self.dropped_rows.items()) if g == game}
        if dropped:
            self.report[f"{game}: PokeAPI rows left out (gen8_curated.WILD_DROPS)"] = dropped

    # ------------------------------------------------------------ bosses
    def parties(self, page, hints):
        """The ``{{Party}}`` teams in the sections of a page whose heading path has every hint, with Dynamax marks."""
        out = []
        for path, lines in W.sections(self.bp.text(page)):
            if not all(h in path for h in hints):
                continue
            cur = None
            for name, _pos, named, _ in W.templates("\n".join(lines), r"Party/end|Party|Pokémon"):
                if name == "Party":
                    m = re.search(r"\{\{PlayerChoice\|\d+\|([^|}]+)", named.get("caption", ""))
                    cur = {"class": W.clean(named.get("class", "")), "name": W.clean(named.get("name", "")), "game": W.clean(named.get("game", "")),
                           "choice": m.group(1).strip() if m else None, "pokemon": [], "path": path}
                    out.append(cur)
                elif name == "Party/end":
                    cur = None
                elif name == "Pokémon" and cur is not None:
                    c = W.pokemon_card(named)
                    c["max"] = W.clean(named.get("max", "")) or None
                    cur["pokemon"].append(c)
        return out

    def member(self, c):
        sid = self.bp_species(c["species"], c.get("form"), c.get("ndex"))
        moves = [self.move_by_name(m) for m in c["moves"] if norm(m) not in ("", "none")]
        moves = [m for m in moves if m not in self.left_out_moves]
        rec = OrderedDict(species=sid, level=c["level"])
        rec["moves"] = moves or self.default_moves(sid, c["level"])
        rec["moves_custom"] = bool(moves)
        rec["iv"] = None
        x = self.species_by_id[sid]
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
        if c.get("max"):
            rec["notes"] = "Gigantamaxes." if "giga" in c["max"].lower() else "Dynamaxes."
        return rec

    def build_bosses(self, game, locations):
        trainers, bosses = OrderedDict(), []
        for bid, name, kind, place, nz, (page, hints, tnames), opts in C.BOSSES:
            if opts.get("games") and game not in opts["games"]:
                continue
            parties = [p for p in self.parties(page, hints) if p["name"] in tnames and game in C.PARTY_GAMES.get(p["game"], set())]
            if not parties:
                raise SystemExit(f"{game}: boss {bid}: no {tnames} team on {page} under {hints}")
            choices = [p["choice"] for p in parties]
            if any(choices):
                if sorted(self.bp_species(c) for c in choices) != sorted(C.STARTERS):
                    raise SystemExit(f"{game}: boss {bid}: teams for {choices}")
                groups = [(self.bp_species(c), p) for c, p in zip(choices, parties)]
            else:
                if len(parties) != 1:
                    raise SystemExit(f"{game}: boss {bid}: {len(parties)} teams on {page} under {hints}")
                groups = [(None, parties[0])]
            variants = []
            for starter, p in groups:
                tid = bid if starter is None else f"{bid}_{starter}"
                members = [self.member(c) for c in p["pokemon"]]
                trainers[tid] = OrderedDict(id=tid, name=p["name"], class_id=kind, class_name=p["class"] or C.CLASS_NAME[kind], location=place,
                                            area=None, double_battle=bool(re.search(r"Double Battle", opts.get("notes", ""))), is_boss=True, items=[],
                                            max_level=max(m["level"] for m in members), party=members,
                                            source={"bulbapedia": f"{page} ({' / '.join(p['path'])})"})
                variants.append(OrderedDict(player_starter=starter, trainer=tid, max_level=trainers[tid]["max_level"], party_size=len(members)))
            rec = OrderedDict(id=bid, name=name, kind=kind, location=place, area=None)
            if opts.get("badge"):
                rec["badge"] = opts["badge"]
                rec["gym"] = place
            if opts.get("optional"):
                rec["optional"] = True
            rec["nzsav"] = nz
            rec["level_cap"] = max(v["max_level"] for v in variants)
            rec["variants"] = variants
            if opts.get("notes"):
                rec["notes"] = opts["notes"]
            rec["_after"] = opts.get("after")
            bosses.append(rec)
        self.crosscheck_league(game, bosses, trainers)
        return list(trainers.values()), bosses

    def crosscheck_league(self, game, bosses, trainers):
        """Each boss's teams against nuzlocke.app's league file, by nzsav id: species and levels."""
        known = {x["id"] for x in self.species}

        def sid(nm):  # "ponyta-galar>ponyta-galar", "morpeko-full-belly>morpeko"
            s = slug(nm.split(">")[0])
            if s.replace("_galar", "") + "_galar" in known and s.endswith("_galar"):
                return s
            while s not in known and "_" in s:
                s = s.rsplit("_", 1)[0]
            return s

        league = defaultdict(list)
        for sec, _, party in G.league(self.nz, "swsh"):
            for t in sorted({m["starter"] for m in party if m["starter"]}) or [None]:
                league[sec].append(sorted((sid(m["species"]), m["level"]) for m in party if m["starter"] in (None, t)))
        matched, unmatched = 0, []
        for b in bosses:
            if b["nzsav"] not in league:
                continue
            # nuzlocke.app writes some regional forms as the base species (Allister's Galarian Yamask is "yamask").
            ours = [sorted((m["species"], m["level"]) for m in trainers[v["trainer"]]["party"]) for v in b["variants"]]
            ours += [sorted((re.sub(r"_(galar|alola)$", "", s), lv) for s, lv in t) for t in ours]
            if any(t in ours for t in league[b["nzsav"]]):
                matched += 1
            else:
                unmatched.append(b["id"])
        self.report[f"{game}: boss teams matching nuzlocke.app's league (species and levels)"] = (
            f"{matched} of {matched + len(unmatched)}" + (f"; differ: {unmatched}" if unmatched else ""))

    # ------------------------------------------------------------ items
    def item_locations(self, game, locations, bosses):
        loc_req = {l["id"]: l["requires"] for l in locations}
        by_name = {norm(l["name"]): l["id"] for l in locations}
        boss_of = {norm(b["name"]): b["id"] for b in bosses}
        tag = C.GAMES[game]["tag"]
        out = []
        for item, place, req, hint in C.KEY_GIFTS:
            out.append(OrderedDict(item=item, quantity=1, method="gift", location=place, area=None, requires=sorted(set(loc_req[place] + req)),
                                   hint=hint, source={"curated": "gen8_curated.KEY_GIFTS (Bulbapedia)"}))
        unplaced = defaultdict(list)
        for kind, tmpl in (("tm", r"tmlist/loc8"), ("tr", r"trlist/loc8")):
            for _n, pos, _named, _ in W.templates(self.bp.text(C.TM_PAGE), tmpl):
                num, where, price = int(pos[0]), pos[7] if len(pos) > 7 else "", pos[8] if len(pos) > 8 else ""
                iid = f"{kind}{num:02d}"
                parts = re.split(r"<br\s*/?>", where)
                if len(parts) > 1:  # "[[Circhester]]{{sup/8|Sw}}<br>Prize for defeating [[Melony]]{{sup/8|Sh}}"
                    parts = [x for x in parts if "{{sup/8|" + tag + "}}" in x]
                where = re.sub(r"\{\{sup/8\|[^}]*\}\}", "", parts[0]) if parts else ""
                links = [f"Route {m}" for m in re.findall(r"\{\{rt\|(\d+)\|Galar\}\}", where)]
                links += re.findall(r"\{\{gal\|([^|}]+)\}\}", where) + [m.split("|")[0] for m in re.findall(r"\[\[([^\]]+)\]\]", where)]
                prize = re.match(r"\s*Prize for defeating", where)
                pid = boss = None
                if prize:
                    boss = boss_of.get(norm(links[0])) if links else None
                    pid = next((b["location"] for b in bosses if b["id"] == boss), None)
                else:
                    pid = next((by_name[norm(x)] for x in links if norm(x) in by_name), None)
                if pid is None:
                    unplaced[kind].append(f"{iid} ({W.clean(where) or '—'})")
                    continue
                digits = re.sub(r"\D", "", price) if "pdollar" in price else ""
                rec = OrderedDict(item=iid, quantity=1, method="gift" if boss else "mart" if digits else "item_ball", location=pid, area=None,
                                  requires=sorted(set(loc_req[pid] + ([f"boss:{boss}"] if boss else []))), hint=W.clean(where))
                if digits:
                    rec["price"] = int(digits)
                rec["source"] = {"bulbapedia": C.TM_PAGE}
                out.append(rec)
        placed = Counter(o["item"][:2] for o in out if re.fullmatch(r"t[mr]\d\d", o["item"]))
        self.report[f"{game}: TMs placed"] = f"{placed['tm']}/100" + (f"; not at a place in the data: {unplaced['tm']}" if unplaced["tm"] else "")
        self.report[f"{game}: TRs placed (found in the field; the rest come from raids and Watt Traders)"] = placed["tr"]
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
        out, missing = {}, []
        for x in self.species:
            sid = x["id"]
            pid = self.api.id_of("pokemon", C.FORMS[sid][2]) if sid in C.FORMS else self.species_num[sid]
            rec = OrderedDict()
            for kind, path in (("front", f"sprites/pokemon/{pid}.png"),
                               ("icon", f"sprites/pokemon/versions/generation-viii/sword-shield/icons/{pid}.png")):
                data = sp.get(path, missing_ok=True)
                if data is None:
                    missing.append(f"{sid} {kind}")
                    continue
                (store / kind).mkdir(parents=True, exist_ok=True)
                name = f"{sid}-{hashlib.sha256(data).hexdigest()[:8]}.png"
                (store / kind / name).write_bytes(data)
                rec[kind] = f"{SHARED}/sprites/{kind}/{name}"
            if "icon" not in rec and "front" in rec:
                rec["icon"] = rec["front"]
            out[sid] = rec
        if missing:
            self.report["sprites PokeAPI/sprites lacks (the front sprite stands in for an icon)"] = missing
        return out

    def build_sets_file(self, d):
        raw = G.smogon()
        known = {norm(i["name"]) for i in self.items}
        for formats in raw.values():
            for fmt in formats.values():
                for st in fmt.values():
                    if "item" in st:
                        items = st["item"] if isinstance(st["item"], list) else [st["item"]]
                        keep = [i for i in items if norm(i) in known or i == "No Item"]
                        if keep:
                            st["item"] = keep
                        else:
                            del st["item"]
        # Smogon names forms "Ponyta-Galar", "Indeedee-F" and default forms bare ("Toxtricity"); ours read "Ponyta (Galarian)",
        # "Toxtricity (Amped)". Match those by id.
        named = {norm(s["name"]) for s in self.species}
        by_id = {norm(s["id"]): s["name"] for s in self.species} | {norm(k): v for k, v in C.SMOGON_NAMES.items()}
        raw = {(by_id.get(norm(k), k) if norm(k) not in named else k): v for k, v in raw.items()}
        sets, warnings = build_sets(raw, self.species, self.moves, self.abilities, self.items, self.natures)
        self.warnings += warnings
        src = self.pin["smogon_sets"]
        dump(d / "sets.json", OrderedDict(**header("sets"), source={"name": "Smogon SS sets via pkmn/smogon", "url": src["url"],
                                                                    "commit": src["commit"], "path": src["path"], "license": src["license"]},
                                          species=sets))
        self.n_sets = sum(len(v) for v in sets.values())

    # ------------------------------------------------------------ games
    def finish_species(self, built, sprites):
        pools = {}
        for game, (locations, encounters, specials, *_rest) in built.items():
            got = set(C.STARTERS)
            for e in encounters:
                for m in e["methods"]:
                    if m["method"] != "max_raid":
                        got |= {s["species"] for s in m["species"]}
            for r in specials:
                got |= {r["species"]} if r.get("species") else set(r.get("species_options", []))
            pools[game] = got
        records, reach = {}, {}
        for game in built:
            slot = C.GAMES[game]["slot"]
            recs = json.loads(json.dumps(self.species))
            for x in recs:
                x["evolutions"] = [e for e in x["evolutions"] if e.pop("_version", slot) == slot]
            evo = {x["id"]: [e["to"] for e in x["evolutions"]] for x in recs}
            pre = defaultdict(set)
            for sid, tos in evo.items():
                for t in tos:
                    pre[t].add(sid)
            got, todo = set(), list(pools[game])
            while todo:  # backwards first (breeding)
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
                base = C.FORMS[x["id"]][0] if x["id"] in C.FORMS else x["id"]
                url = {"nidoran_f": "nidoran-f", "nidoran_m": "nidoran-m", "mr_mime": "mr-mime", "mime_jr": "mime-jr", "mr_rime": "mr-rime",
                       "porygon_z": "porygon-z", "type_null": "type-null", "jangmo_o": "jangmo-o", "hakamo_o": "hakamo-o", "kommo_o": "kommo-o",
                       "tapu_koko": "tapu-koko", "tapu_lele": "tapu-lele", "tapu_bulu": "tapu-bulu", "tapu_fini": "tapu-fini", "ho_oh": "ho-oh",
                       "sirfetchd": "sirfetchd", "farfetchd": "farfetchd"}.get(base, base.replace("_", "-"))
                x["pokemondb_url"] = f"https://pokemondb.net/pokedex/{url}"
                x["sprites"] = sprites[x["id"]]
            ids = {x["id"] for x in recs}
            for x in recs:
                x["evolutions"] = [e for e in x["evolutions"] if e["to"] in ids]
            self.game_species[game] = recs
        self.report["obtainable in the base game (Sword, Shield)"] = ", ".join(
            str(sum(x["obtainable"] for x in self.game_species[g])) for g in built)

    def game_json(self, game, locations, encounters, specials, bosses, trainers, timeline, item_locs):
        by_id = {b["id"]: b for b in bosses}
        badges = [OrderedDict(id=i, num=n + 1, name=nm, leader=leader, boss=boss if boss in by_id else None)
                  for n, (i, nm, leader, boss) in enumerate(C.BADGES[game])]
        field = OrderedDict((fm, OrderedDict(requires=req, badge=None, hm=None)) for fm, (req, _desc) in C.FIELD_MOVES.items())
        flags = [OrderedDict(id="champion", name="Champion", implies=[f"badge:{b[0]}" for b in C.BADGES[game]],
                             description="Win the Championship Match against Leon. The post-game opens: the Battle Tower, the Slumbering "
                                         "Weald's depths, Zacian or Zamazenta, fog in the Wild Area."),
                 OrderedDict(id="event", name="Event", implies=[], unobtainable=True,
                             description="A Mystery Gift, another game's save data or an event (Pikachu and Eevee from Let's Go).")]
        used = {t["method"] for e in encounters for t in e["methods"]}
        methods = [OrderedDict(id=m, requires=list(METHOD_REQUIRES.get(m, []))) for m in METHOD_ORDER if m in used]
        src, lk = self.pin, self.lock
        return OrderedDict(
            **header("game", game), id=game, name=C.GAMES[game]["name"], generation=GEN, region="galar", status="complete",
            version_group=VG, shared_data=f"shared/{VG}", counterpart=C.GAMES[game]["counterpart"], evil_team=C.EVIL_TEAM,
            starters=C.STARTERS, players=C.PLAYERS, badges=badges, field_moves=field, story_flags=flags, encounter_methods=methods,
            mechanics=OrderedDict(encounter_conditions=["weather", "stars"],
                                  breeding=OrderedDict(location="route_5", label="the Route 5 Pokémon Nursery", requires=[])),
            timeline=timeline,
            files=OrderedDict(species="species.json", learnsets="learnsets.json", tutors="tutors.json", locations="locations.json",
                              encounters="encounters.json", special_encounters="special_encounters.json", items="items.json",
                              item_locations="item_locations.json", trainers="trainers.json", bosses="bosses.json", sprites=f"../../{SHARED}/sprites/"),
            counts=OrderedDict(species=len(self.species), locations=len(locations), encounter_tables=sum(len(e["methods"]) for e in encounters),
                               special_encounters=len(specials), items=len(self.items), item_locations=len(item_locs), trainers=len(trainers),
                               bosses=len(bosses), tutors=0),
            notes=C.GAME_NOTES, rule_hints=C.RULE_HINTS,
            sources=[
                {"id": "pkhex", "url": src["pkhex"]["url"], "commit": src["pkhex"]["commit"],
                 "role": "the games' own tables, as PKHeX dumps them: species, forms, learnsets, TM, TR and tutor compatibility, evolutions, "
                         "item and move names; its gift, static and trade lists and wild slots (cross-checks, trade details)"},
                {"id": "pokeapi", "url": lk["pokeapi"]["url"], "commit": lk["pokeapi"]["commit"],
                 "role": "every Galar place's wild tables (method, weather, rates) and Max Raid dens; gifts, statics and trades; move data "
                         "(rewound to Sword and Shield) and text; the second learnset source; the TM and TR lists' check"},
                {"id": "bulbapedia", "url": "https://bulbapedia.bulbagarden.net",
                 "role": "boss teams, the TM list's places, gates (Wild Area, Rotom Bike, Badge), at the revisions in "
                         "tools/data/gen8_bulbapedia.lock.json (CC BY-NC-SA; facts, cited)"},
                {"id": "nuzlocke_data", "url": lk["nuzlocke_data"]["url"], "commit": lk["nuzlocke_data"]["commit"],
                 "role": "which battles are bosses, their order and nuzlocke.app ids; a check of the boss teams"},
                {"id": "pokeapi_sprites", "url": src["pokeapi_sprites"]["url"], "commit": src["pokeapi_sprites"]["commit"],
                 "role": "front sprites and Sword and Shield's box icons"},
                {"id": "smogon_sets", "url": src["smogon_sets"]["url"], "commit": src["smogon_sets"]["commit"],
                 "role": "recommended sets (data/sets/gen8.json)"},
            ])

    def write_game(self, game, data):
        d = OUT / "games" / game
        if d.exists():
            import shutil
            shutil.rmtree(d)
        d.mkdir(parents=True)
        locations, encounters, specials, trainers, bosses, timeline, item_locs = data
        dump(d / "species.json", OrderedDict(**header("species", game), species=self.game_species[game]))
        dump(d / "learnsets.json", OrderedDict(**header("learnsets", game), learnsets=self.learnsets))
        dump(d / "tutors.json", OrderedDict(**header("tutors", game), tutors=[]))
        dump(d / "locations.json", OrderedDict(**header("locations", game), regions=[{"id": "galar", "name": "Galar"}], locations=locations))
        dump(d / "encounters.json", OrderedDict(**header("encounters", game), encounters=encounters))
        dump(d / "special_encounters.json", OrderedDict(**header("special_encounters", game), special_encounters=specials))
        dump(d / "items.json", OrderedDict(**header("items", game), items=json.loads(json.dumps(self.items))))
        dump(d / "item_locations.json", OrderedDict(**header("item_locations", game), item_locations=item_locs))
        dump(d / "trainers.json", OrderedDict(**header("trainers", game), trainers=trainers))
        dump(d / "bosses.json", OrderedDict(**header("bosses", game), bosses=bosses))
        dump(d / "game.json", self.game_json(game, locations, encounters, specials, bosses, trainers, timeline, item_locs))


def main():
    import shutil
    b = Gen8()
    b.load_ids()
    b.build_shared()
    shared = OUT / "shared" / VG
    if shared.exists():
        shutil.rmtree(shared)
    shared.mkdir(parents=True)
    b.write_shared(shared)
    b.build_species()
    b.build_learnsets()
    b.load_areas()
    b.load_pkhex_encounters()
    built = OrderedDict()
    for game in C.GAMES:
        locations, encounters, raw = b.build_places(game)
        specials = b.build_specials(game, raw, locations)
        trainers, bosses = b.build_bosses(game, locations)
        item_locs = b.item_locations(game, locations, bosses)
        timeline = b.timeline(locations, bosses)
        b.crosscheck_wild(game, locations, encounters)
        built[game] = (locations, encounters, specials, trainers, bosses, timeline, item_locs)
    sprites = b.build_sprites(OUT / SHARED / "sprites")  # only adds files: Brilliant Diamond and Shining Pearl share the folder
    b.finish_species(built, sprites)
    for game, data in built.items():
        b.write_game(game, data)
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
