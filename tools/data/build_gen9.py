#!/usr/bin/env python3
"""Builds data/games/{scarlet,violet}, data/shared/scarlet_violet and the Scarlet and Violet sprites in data/shared/gen9.

    python3 -I tools/data/tgxdata/gen9.py    # once: caches the pinned sources (resumable)
    python3 -I tools/data/build_gen9.py      # offline from then on

Sources (tgxdata/gen9.py says what each is used for): PKHeX's dumps of the games' tables for
species, forms, learnsets, TM compatibility, evolutions, the wild slots (a check), the fixed spawns
(a check), the Tera Raid Battles and the gifts and statics; Bulbapedia (pinned revisions) for every
place's spawns by biome, terrain, time and weight, its fixed spawns, the boss teams with their Tera
Types and the TM list's places; PokeAPI for move data (rewound to Scarlet and Violet), text and the
second learnset source; nuzlocke.app's files for boss ids and a second check of the boss teams.
Places, gates and bosses are curated in tgxdata/gen9_curated.py. The output is contract v2
(docs/data-schema.md). Standard library only.

The Teal Mask and the Indigo Disk are not built: their places, raids and bosses are left out, though
their species stay in species.json (the games' personal table has them).
"""

import hashlib
import json
import re
import shutil
import struct
import sys
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from build_gen7 import (EGG_GROUPS, GAME_TYPES, GROWTH, STATS, TARGETS, apportion, cs_list, dump, flavor, header,  # noqa: E402
                        norm, slug)
from tgxdata import gen9 as G  # noqa: E402
from tgxdata import gen9_curated as C  # noqa: E402
from tgxdata import gen9_wiki as W9  # noqa: E402
from tgxdata import gen7_wiki as W  # noqa: E402
from tgxdata.smogon import build_sets  # noqa: E402
from tgxdata.typechart import chart, types as chart_types  # noqa: E402

REPO = HERE.parent.parent
OUT = REPO / "data"
SHARED = "shared/gen9"
VG = G.VERSION_GROUP
GEN = 9
TYPES = chart_types("gen6_plus")
GEN8_SHARED = OUT / "shared" / "sword_shield"
GEN8_GAME = OUT / "games" / "sword"
GEN7_SHARED = OUT / "shared" / "ultra_sun_ultra_moon"
GEN7_GAME = OUT / "games" / "ultra_sun"

TIME_TOKEN = {"morning": "morning", "day": "day", "evening": "dusk", "night": "night"}
METHOD_ORDER = ["overworld", "overworld_water", "fixed", "fixed_tera", "tera_raid"]
METHOD_NOTES = {
    "overworld": "Seen walking on land or flying before the battle. Rates are the biome's spawn weights, so they are approximate.",
    "overworld_water": "Seen on or under the water. Rates are the biome's spawn weights, so they are approximate.",
    "fixed": "Fixed spawns: each always stands at the same spot. Listed with equal odds.",
    "fixed_tera": "Terastallized Pokémon standing at a fixed spot, with their Tera Type: one chance each. Listed with equal odds.",
    "tera_raid": ("Tera Raid Battles: the raid Pokémon is fought with up to three partners and can then be caught. Rates are the game's "
                  "own weights for this star rating; the crystal's place doesn't change them."),
}
# Bulbapedia's wild rows the games' own slots contradict, left out: (page, species) → why. Each is a fixed spawn Bulbapedia
# also lists among the area's random spawns; PKHeX has it only as the fixed spawn (encounter_fixed_paldea), which stays.
WILD_DROPS = {
    ("South Province (Area Four)", "grumpig"): "the fixed Grumpig (Lv32); no Grumpig slot in South Province (Area Four)",
    ("West Province (Area Three)", "lilligant"): "the fixed Lilligant (Lv35); Bulbapedia's row has no weight ('rarely appears')",
}


class Gen9:
    def __init__(self):
        self.warnings = []
        self.report = OrderedDict()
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
        """Gen 8's ids (then Gen 7's) for what those games have, so a species, move, ability or item keeps its id across games;
        PKHeX's names slugged for the rest."""
        names = [n.replace("’", "'") for n in self.pk.lines("text/other/en/text_Species_en.txt")]
        from tgxdata import gen8_curated as C8
        from tgxdata import gen7_curated as C7
        forms8, forms7 = set(C8.FORMS), {f[0] for f in C7.FORMS}
        g8 = {x["dex"]: x for x in json.loads((GEN8_GAME / "species.json").read_text(encoding="utf-8"))["species"] if x["id"] not in forms8}
        g7 = {x["dex"]: x for x in json.loads((GEN7_GAME / "species.json").read_text(encoding="utf-8"))["species"] if x["id"] not in forms7}
        self.species_num, self.species_name = OrderedDict(), {}
        for n in range(1, G.NATIONAL + 1):
            old = g8.get(n) or g7.get(n)
            sid = old["id"] if old else slug(names[n])
            if old and slug(names[n]) != sid and norm(names[n]) != norm(old["name"].split(" (")[0]):
                raise SystemExit(f"species {n}: PKHeX {names[n]!r}, earlier games {sid!r}")
            self.species_num[sid] = n
            self.species_name[sid] = old["name"].split(" (")[0] if old else names[n]
        self.species_by_num = {n: s for s, n in self.species_num.items()}
        self.form_of = {}  # (dex, form index) → form id
        for fid, (base, idx, _api, name) in C.FORMS.items():
            self.form_of[(self.species_num[base], idx)] = fid
            region = {"_alola": "Alolan", "_galar": "Galarian", "_hisui": "Hisuian"}.get(fid[fid.rfind("_"):])
            self.species_name[fid] = name or f"{self.species_name[base]} ({region})"
        for base, name in C.BASE_FORM_NAMES.items():
            self.species_name[base] = name

        old_moves = {m["num"]: m for m in json.loads((GEN7_SHARED / "moves.json").read_text(encoding="utf-8"))["moves"]}
        old_moves.update({m["num"]: m for m in json.loads((GEN8_SHARED / "moves.json").read_text(encoding="utf-8"))["moves"]})
        self.old_moves = old_moves
        mnames = [n.replace("’", "'") for n in self.pk.lines("text/other/en/text_Moves_en.txt")]
        self.move_by_num = {n: old_moves[n]["id"] if n in old_moves else slug(mnames[n]) for n in range(1, G.MOVES + 1)}
        self.move_names = mnames
        self.move_num = {m: n for n, m in self.move_by_num.items()}
        self.api_move_num = {name: n for name, n in self.api.index("move").items() if n <= G.MOVES}

        old_ab = {a["num"]: a for a in json.loads((GEN7_SHARED / "abilities.json").read_text(encoding="utf-8"))["abilities"]}
        old_ab.update({a["num"]: a for a in json.loads((GEN8_SHARED / "abilities.json").read_text(encoding="utf-8"))["abilities"]})
        anames = [n.replace("’", "'") for n in self.pk.lines("text/other/en/text_Abilities_en.txt")]
        self.ability_by_num = {n: (old_ab[n]["id"] if n in old_ab else slug(anames[n])) for n in range(1, G.ABILITIES + 1)}
        self.ability_names = anames
        self.old_abilities = old_ab

        # Items: the ones Scarlet and Violet's bag holds (PKHeX's pouch lists, the TM materials and picnic ingredients left out).
        src = self.pk.text("PKHeX.Core/Items/ItemStorage9SV.cs")
        valid = set()
        for pouch in ("Medicine", "Balls", "Battle", "Berry", "Other", "Machine", "Treasure", "Event"):
            valid |= set(cs_list(src, pouch))
        old_items = {i["num"]: i for i in json.loads((GEN7_GAME / "items.json").read_text(encoding="utf-8"))["items"]}
        old_items.update({i["num"]: i for i in json.loads((GEN8_GAME / "items.json").read_text(encoding="utf-8"))["items"]})
        inames = [n.replace("’", "'") for n in self.pk.lines("text/items/text_Items_en.txt")]
        # The Machine pouch lists the TMs in number order (TM001 first); PKHeX's names for those item numbers are older games'.
        machines = cs_list(src, "Machine")
        tm_num = {n: k + 1 for k, n in enumerate(machines)}
        valid -= {n for n, k in tm_num.items() if k > G.TMS}
        for n, k in tm_num.items():
            inames[n] = f"TM{k:03d}"
        self.item_by_num, seen = {}, set()
        for n in sorted(valid):
            name = inames[n]
            if not name.strip() or name.strip() in ("???", "(none)"):
                continue
            iid = old_items[n]["id"] if n in old_items and norm(old_items[n]["name"]) == norm(name) else slug(name)
            self.item_by_num[n] = iid
            seen.add(iid)
        self.item_names = inames
        self.old_items = old_items

    def bp_species(self, name, form=None, ndex=None):
        """A Bulbapedia species name (and form words or the ``0194-Paldea`` dex suffix) → our id."""
        name = W.clean(name).replace("’", "'")
        sid = None
        if ndex:
            n = int(re.sub(r"\D", "", ndex.split("-")[0]) or 0)
            sid = self.species_by_num.get(n)
        if sid is None:
            by = {norm(v.split(" (")[0]): k for k, v in self.species_name.items() if k in self.species_num}
            sid = by.get(norm(name)) or by.get(norm(name.split("(")[0]))
        if sid is None:
            raise SystemExit(f"Bulbapedia species {name!r} has no id")
        words = []
        if form:
            words += [w.strip().lstrip("-").strip().lower() for w in re.split(r",\s*", W.clean(form).replace("‑", "-").replace("\xa0", " "))]
        if ndex and "-" in ndex:
            words.append(ndex.split("-", 1)[1].strip().lower() + " form")
        for w in words:
            suffix = (C.FORM_WORDS.get(w) or C.FORM_WORDS.get(w.replace(" form", "")) or C.FORM_WORDS.get(w + " form")
                      or C.FORM_WORDS.get(w + " style")) or {"paldea form": "paldea", "alola form": "alola",
                                                                                            "galar form": "galar", "hisui form": "hisui"}.get(w)
            if suffix and f"{sid}_{suffix}" in self.species_name:
                return f"{sid}_{suffix}"
        return sid

    def move_by_name(self, name):
        n = norm(name)
        for i, m in enumerate(self.move_names):
            if 0 < i <= G.MOVES and norm(m) == n:
                return self.move_by_num[i]
        raise SystemExit(f"move {name!r} has no id")

    def item_by_name(self, name):
        n = norm(name)
        for i, iid in self.item_by_num.items():
            if norm(self.item_names[i]) == n:
                return iid
        return None

    def ability_by_name(self, name):
        n = norm(name)
        for i, a in enumerate(self.ability_names):
            if 0 < i <= G.ABILITIES and norm(a) == n:
                return self.ability_by_num[i]
        return None

    # ------------------------------------------------------------ shared
    def dummied_moves(self):
        """MoveInfo9's DummiedMoves bit array: the moves Scarlet and Violet can't use."""
        src = self.pk.text("PKHeX.Core/Moves/MoveInfo9.cs")
        body = re.search(r"DummiedMoves\s*=>.*?\[(.*?)\];", src, re.S).group(1)
        bits = [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})", body)]
        return {n for n in range(1, G.MOVES + 1) if (n >> 3) < len(bits) and bits[n >> 3] & (1 << (n & 7))}

    def build_shared(self):
        order = self.vg_order[G.API_VG]
        vgs = [G.API_VG]
        dummied = self.dummied_moves()
        moves, changed, new = [], [], 0
        for n in range(1, G.MOVES + 1):
            if n in dummied:
                continue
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
            rec = OrderedDict(id=mid, num=n, name=self.move_names[n], type=vals["type"], category=d["damage_class"]["name"],
                              power=vals["power"] if vals["power"] is not None else (0 if d["damage_class"]["name"] == "status" else 1),
                              accuracy=vals["accuracy"] or 0, pp=vals["pp"], priority=d["priority"])
            if n in self.old_moves:
                old = self.old_moves[n]
                rec.update(target=old["target"], effect=old["effect"], effect_chance=vals["effect_chance"] or 0, flags=old["flags"])
                if [k for k in ("type", "power", "accuracy", "pp", "category") if rec[k] != old[k]]:
                    changed.append(mid)
            else:
                new += 1
                meta = d.get("meta") or {}
                plain_hit = ((meta.get("category") or {}).get("name") == "damage" and not d["stat_changes"] and not meta.get("drain")
                             and not meta.get("healing") and not meta.get("flinch_chance") and not meta.get("crit_rate")
                             and meta.get("min_hits") is None and d["priority"] == 0)
                rec.update(target=TARGETS.get(d["target"]["name"], "selected"), effect="hit" if plain_hit else mid,
                           effect_chance=vals["effect_chance"] or 0, flags=[])
            rec["description"] = flavor(d["flavor_text_entries"], vgs) or (self.old_moves[n]["description"] if n in self.old_moves else "")
            moves.append(rec)
        self.moves = moves
        self.move_by_id = {m["id"]: m for m in moves}
        self.usable_moves = set(self.move_by_id)
        self.report["moves usable in Scarlet and Violet (PKHeX's dummied list left out)"] = len(moves)
        self.report["moves changed since Generation VIII (PokeAPI)"] = len(changed)
        self.report["moves new since Generation VIII"] = new
        for m in moves:
            if m["type"] not in TYPES:
                raise SystemExit(f"move {m['id']} has type {m['type']}")

        self.abilities = []
        for n in range(1, G.ABILITIES + 1):
            d = self.j("ability", n)
            self.abilities.append(OrderedDict(id=self.ability_by_num[n], num=n, name=self.ability_names[n],
                                              description=flavor(d["flavor_text_entries"], vgs)
                                              or (self.old_abilities[n]["description"] if n in self.old_abilities else "")))
        self.natures = json.loads((GEN8_SHARED / "natures.json").read_text(encoding="utf-8"))["natures"]
        names = [n for n in self.pk.lines("text/other/en/text_Natures_en.txt") if n.strip()][:25]
        if [n["name"] for n in self.natures] != names:
            raise SystemExit("Gen 9's nature names differ from Gen 8's natures.json")
        self.types = [OrderedDict(id=t, name=t.capitalize(), num=i) for i, t in enumerate(TYPES)]

        # Items: PKHeX's names by the games' item numbers; PokeAPI (by name) for prices, pockets and text.
        api_items = self.api.index("item")
        items, done = [], set()
        for n, iid in sorted(self.item_by_num.items()):
            if iid in done:
                continue
            done.add(iid)
            name = self.item_names[n]
            api_id = api_items.get(iid.replace("_", "-"))
            d = self.j("item", api_id) if api_id else None
            cat = d["category"]["name"] if d else ""
            pocket = {"standard-balls": "poke_balls", "special-balls": "poke_balls", "apricorn-balls": "poke_balls",
                      "all-machines": "tm_case"}.get(cat)
            if pocket is None:
                if iid.endswith("_berry"):
                    pocket = "berries"
                elif cat in ("healing", "status-cures", "revival", "pp-recovery", "vitamins"):
                    pocket = "medicine"
                elif re.fullmatch(r"tm\d\d\d", iid):
                    pocket = "tm_case"
                elif cat in ("plot-advancement", "gameplay", "event-items") or name in C.KEY_ITEM_NAMES:
                    pocket = "key_items"
                else:
                    pocket = "items"
            price = 0
            if d:
                price = next((p["purchase_price"] for p in d.get("prices", []) if p["version_group"]["name"] in vgs and p["purchase_price"]),
                             d.get("cost") or 0)
            desc = flavor(d["flavor_text_entries"], vgs, "text") if d else ""
            if not desc and n in self.old_items:
                desc = self.old_items[n]["description"]
            rec = OrderedDict(id=iid, num=n, name=name, price=price, pocket=pocket, key_item=pocket in ("key_items", "tm_case"),
                              description=desc)
            if iid in C.KEY_ITEM_UNLOCKS:
                rec["unlocks"] = C.KEY_ITEM_UNLOCKS[iid]
            items.append(rec)
        self.items = items
        self.item_by_id = {i["id"]: i for i in items}

        # TMs (TM001-TM171): PKHeX's machine table (index = TM number), checked against PokeAPI's.
        src = self.pk.text("PKHeX.Core/PersonalInfo/Info/PersonalInfo9SV.cs")
        tm_moves = cs_list(src, "MachineMoves")
        if len(tm_moves) < G.TMS + 1:
            raise SystemExit(f"PKHeX: {len(tm_moves)} machine moves")
        self.machines = [OrderedDict(item=f"tm{i:03d}", kind="tm", number=i, move=self.move_by_num[tm_moves[i]]) for i in range(1, G.TMS + 1)]
        api_rows = {}
        for n in range(1, G.MOVES + 1):
            for m in self.j("move", n).get("machines", []):
                if m["version_group"]["name"] == G.API_VG:
                    item = self.j("machine", m["machine"]["url"].rstrip("/").rsplit("/", 1)[1])["item"]["name"]
                    if re.fullmatch(r"tm\d+", item):  # PokeAPI writes tm01…tm99 with two digits
                        api_rows[int(item[2:])] = self.move_by_num[n]
        diff = [r["item"] for r in self.machines if api_rows.get(r["number"]) != r["move"]]
        self.report["TMs: PokeAPI = PKHeX"] = f"{G.TMS - len(diff)}/{G.TMS}" + (f" (differ or missing: {diff})" if diff else "")
        for m in self.machines:
            it = self.item_by_id.get(m["item"])
            if not it:
                raise SystemExit(f"no item {m['item']}")
            it["machine"] = OrderedDict(kind=m["kind"], number=m["number"], move=m["move"])
            it["pocket"], it["key_item"] = "tm_case", True

    def write_shared(self, d):
        dump(d / "types.json", OrderedDict(**header("types"), era="gen6_plus", types=self.types, chart=chart("gen6_plus")))
        dump(d / "moves.json", OrderedDict(**header("moves"), moves=self.moves,
                                           notes=("Generation IX values (PokeAPI, past values rewound to Scarlet and Violet); names from PKHeX's "
                                                  "text. Moves the games can't use (PKHeX's dummied list: Z-Moves, Max Moves and many older "
                                                  "moves) are left out. Moves earlier games had keep their ids, targets, effects and flags; "
                                                  "later moves carry PokeAPI's target, no flags, and effect 'hit' when they only deal damage.")))
        dump(d / "machines.json", OrderedDict(**header("machines"), machines=self.machines,
                                              notes=(f"{G.TMS} TMs (TM001-TM{G.TMS}), used up when taught and crafted again at a TM Machine "
                                                     "from League Points and materials. No HMs (PKHeX's machine table, checked against PokeAPI). "
                                                     "The Teal Mask and the Indigo Disk's TMs are left out.")))
        dump(d / "abilities.json", OrderedDict(**header("abilities"), abilities=self.abilities))
        dump(d / "natures.json", OrderedDict(**header("natures"), natures=self.natures,
                                             notes="Same 25 natures as Generations III to VIII. Mints change a Pokémon's stat nature."))

    # ------------------------------------------------------------ species
    def personal_index(self, dex, form):
        if form == 0:
            return dex
        p = self.personal[dex]
        start = int.from_bytes(p[0x18:0x1A], "little")
        if form >= p[0x1A] or not start:
            raise SystemExit(f"species {dex} has no form {form}")
        return start + form - 1

    def build_species(self):
        self.personal = self.pk.personal()
        evos = self.pk.evolutions()
        out, pidx = [], {}
        for n in range(1, G.NATIONAL + 1):
            if not self.personal[n][0x1C]:  # not in Scarlet and Violet
                continue
            sid = self.species_by_num[n]
            pidx[sid] = n
            out.append(self.species_record(sid, n, self.personal[n], evos[n]))
            for fid, (base, idx, _api, _name) in C.FORMS.items():
                if base == sid:
                    i = self.personal_index(n, idx)
                    if not self.personal[i][0x1C]:
                        raise SystemExit(f"form {fid} is not in Scarlet and Violet")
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
        self.report["species in Scarlet and Violet (PKHeX's personal table, the DLCs' included), forms included"] = len(out)

    def species_record(self, sid, dex, p, evos):
        u16 = lambda o: int.from_bytes(p[o:o + 2], "little")  # noqa: E731
        types = list(OrderedDict.fromkeys(GAME_TYPES[t] for t in (p[6], p[7])))
        abil = [self.ability_by_num[a] for a in OrderedDict.fromkeys((u16(0x12), u16(0x14))) if a]
        ha = self.ability_by_num.get(u16(0x16))
        g = p[0x0C]
        female = None if g == 255 else 0.0 if g == 0 else 100.0 if g == 254 else {31: 12.5, 63: 25.0, 127: 50.0, 191: 75.0, 225: 87.5}.get(
            g, round(g * 100 / 256 * 2) / 2)
        ev = u16(0x0A)
        evy = OrderedDict((k, (ev >> (2 * i)) & 3) for i, k in enumerate(STATS) if (ev >> (2 * i)) & 3)
        rec = OrderedDict(id=sid, dex=dex, name=self.species_name[sid], types=types,
                          base_stats=OrderedDict((k, p[{"hp": 0, "atk": 1, "def": 2, "spa": 4, "spd": 5, "spe": 3}[k]])
                                                 for k in ("hp", "atk", "def", "spa", "spd", "spe")),
                          abilities=abil)
        if ha and ha not in abil:
            rec["hidden_ability"] = ha
        eggs = list(OrderedDict.fromkeys(EGG_GROUPS[e] for e in (p[0x10], p[0x11])))
        rec.update(growth_rate=GROWTH[p[0x0F]], catch_rate=p[8], base_exp=u16(0x4C),
                   ev_yield=OrderedDict((k, evy[k]) for k in ("hp", "atk", "def", "spa", "spd", "spe") if k in evy),
                   female_percent=female, gender_ratio_byte=g, egg_groups=eggs, egg_cycles=p[0x0D], base_friendship=p[0x0E],
                   safari_flee_rate=0, held_items=OrderedDict(), evolutions=self.evolutions(sid, evos))
        return rec

    def evolutions(self, sid, evos):
        """Each distinct evolution once (Maushold's family of three or four, Dudunsparce's segments: one evolution each)."""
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
        rec = OrderedDict(to=to)
        item = lambda: self.item_by_num.get(arg) or slug(self.item_names[arg])  # noqa: E731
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
        elif kind == 36:  # Cosmoem: Solgaleo in Scarlet, Lunala in Violet (the game version, 50 or 51)
            rec.update(lv)
            rec["_version"] = (arg - 50) % 2
        elif kind in (37, 38):
            rec.update(lv)
            rec["condition"] = "day" if kind == 37 else "night"
        elif kind == 39:  # Crabrawler: an Ice Stone in Scarlet and Violet (Bulbapedia, Crabrawler)
            rec.update(method="item", item="ice_stone")
        elif kind == 45:  # Milcery: spin while it holds a Sweet
            rec.update(method="item", condition="spin_holding_sweet")
        elif kind in (48, 49):  # Kubfu: the scrolls (the Indigo Disk), towers before
            rec.update(method="level", condition="scroll_of_" + ("darkness" if kind == 48 else "waters"))
        elif kind == 50:  # Pawmo, Bramblin, Rellor: walk 1000 steps with it out in Let's Go, then level up
            rec.update(method="level", condition="lets_go_steps_1000")
        elif kind == 51:  # Finizen: level 38 in a Union Circle
            rec.update(lv)
            rec["condition"] = "union_circle"
        elif kind in (52, 53):  # Tandemaus: level 25 (a family of three or four, at random)
            rec.update(lv)
        elif kind == 54:  # Gimmighoul: 999 Gimmighoul Coins in the Bag
            rec.update(method="level", condition="gimmighoul_coins_999")
        elif kind == 55:  # Bisharp: defeat three Bisharp holding a Leader's Crest
            rec.update(method="level", condition="defeat_3_leaders_crest_bisharp")
        elif kind == 56:  # Primeape: use Rage Fist 20 times
            rec.update(method="level", condition="rage_fist_20")
        elif kind in (57, 58):  # Dunsparce: level up knowing Hyper Drill
            rec.update(method="level", condition="knows_hyper_drill")
        elif kind in (59, 60):  # White-Striped Basculin: 294 recoil damage without fainting
            rec.update(method="level", condition="recoil_294")
        else:
            raise SystemExit(f"unmapped evolution type {kind} → {to}")
        return rec

    # ------------------------------------------------------------ learnsets
    def build_learnsets(self):
        lvl, egg = self.pk.learnsets(), self.pk.egg_moves()
        out = OrderedDict()
        by = self.species_by_id
        ok = lambda m: self.move_by_num[m] in self.usable_moves  # noqa: E731
        egg_of = {sid: [self.move_by_num[m] for m in egg[i] if ok(m)] if i < len(egg) else [] for sid, i in self.pidx.items()}
        for x in self.species:
            i = self.pidx[x["id"]]
            p = self.personal[i]
            tms = [f"tm{k:03d}" for k in range(1, G.TMS + 1) if p[0x2C + (k >> 3)] & (1 << (k & 7))]
            rec = OrderedDict(level_up=[[lv, self.move_by_num[m]] for lv, m in lvl[i] if ok(m)], machines=tms, tutor=[])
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
        """PokeAPI's Scarlet and Violet learnsets against PKHeX's: the second source."""
        machine_of = {m["move"]: m["item"] for m in self.machines}
        lv_same = tm_same = egg_same = n = 0
        diffs = []
        for sid, rec in out.items():
            pid = C.FORMS[sid][2] if sid in C.FORMS else self.species_num[sid]
            try:
                p = self.j("pokemon", self.api.id_of("pokemon", pid) if isinstance(pid, str) else pid)
            except (KeyError, FileNotFoundError):
                continue
            rows = defaultdict(set)
            for m in p["moves"]:
                for v in m["version_group_details"]:
                    n_ = self.api_move_num.get(m["move"]["name"])
                    if v["version_group"]["name"] == G.API_VG and n_ and self.move_by_num[n_] in self.usable_moves:
                        rows[v["move_learn_method"]["name"]].add((v["level_learned_at"], self.move_by_num[n_]))
            if not any(rows.values()):
                continue
            n += 1
            api_lv = sorted(rows["level-up"])
            ours = sorted(tuple(r) for r in rec["level_up"])
            if api_lv == ours:
                lv_same += 1
            elif len(diffs) < 12:
                diffs.append(sid)
            if {machine_of.get(mv) for _, mv in rows["machine"]} - {None} == set(rec["machines"]):
                tm_same += 1
            if {mv for _, mv in rows["egg"]} == set(rec["egg"] if "egg_moves_from" not in rec else []):
                egg_same += 1
        self.report[f"learnsets: PokeAPI = PKHeX (level-up, TM, egg) of {n}"] = f"{lv_same}, {tm_same}, {egg_same}"
        if diffs:
            self.report["level-up differences (first 12)"] = diffs

    def default_moves(self, sid, level):
        known = []
        for lv, mv in self.learnsets[sid]["level_up"]:
            if lv <= level and mv not in known:
                known.append(mv)
        return known[-4:]

    # ------------------------------------------------------------ places and wild tables
    def load_wild(self):
        self.biomes = W9.biome_names(self.bp.text(C.BIOME_PAGE))
        self.pages = {pid: W9.wild_rows(self.bp.text(p[3])) for pid, p in C.PLACES.items() if p[3]}
        self.pk_wild = self.pk.wild()
        self.unknown_weights = []
        self.dropped = set()
        self.clamped = defaultdict(list)
        self.trade_rows = defaultdict(list)
        self.trades_checked = Counter()
        self.bp_gimmighoul = defaultdict(set)
        self.not_fixed = defaultdict(list)
        self.disjoint = defaultdict(list)
        self.level_rows = Counter()
        self._pk_levels = {}

    def build_places(self, game):
        locations, encounters = [], []
        for pid in C.ORDER:
            name, kind, region, page, _pk, requires, postgame = C.PLACES[pid]
            rows = self.pages.get(pid, {})
            subs = [s for s, v in rows.items() if v["wild"]] or list(rows)[:1] or [None]
            area_of = {s: (pid if i == 0 else f"{pid}_{slug(s)}") for i, s in enumerate(subs)}
            loc_areas, enc_areas = [], []
            tables_of = OrderedDict((area_of[s], []) for s in subs)
            fixed_of = defaultdict(lambda: {"fixed": [], "tera": []})
            for s, v in rows.items():
                aid = area_of.get(s, area_of[subs[0]])
                if s in area_of:
                    tables_of[aid] += self.wild_tables(game, pid, f"{page} {s or ''}".strip(), v["wild"])
                fixed_of[aid]["fixed"] += [r for r in v["fixed"] if self.fixed_spawn(game, pid, r)]
                fixed_of[aid]["tera"] += [r for r in v["tera"] if self.fixed_spawn(game, pid, r)]
            if pid == "tera_raids":
                tables_of = OrderedDict([(pid, self.raid_tables(game))])
            for i, s in enumerate(subs):
                aid = area_of[s]
                tables = tables_of[aid]
                for method, key in (("fixed", "fixed"), ("fixed_tera", "tera")):
                    t = self.fixed_table(game, method, fixed_of[aid][key])
                    if t:
                        tables.append(t)
                aname = name if i == 0 else f"{name} ({s})"
                rec = OrderedDict(id=aid, name=aname, map=aname, has_wild_encounters=bool(tables))
                loc_areas.append(rec)
                if tables:
                    encounters.append(OrderedDict(area=aid, location=pid, variant="default", requires=[], methods=tables))
                    enc_areas.append(aid)
            locations.append(OrderedDict(id=pid, name=name, region=region, kind=kind, requires=list(requires), postgame=postgame,
                                         encounter_areas=enc_areas, areas=loc_areas))
        return locations, encounters

    def fixed_spawn(self, game, pid, r):
        """Whether a ``{{Catch/entry9/special}}`` row is a Pokémon standing at its spot. The rest are kept elsewhere:
        in-game trades become trade specials, the starters and the Former Titans are PKHeX's gifts and statics, and
        Gimmighoul's chests are PKHeX's statics, one per place."""
        where = r["where"]
        if where == "Trade":
            self.trade_rows[game].append((pid, r))
            why = "an in-game trade (a trade special)"
        elif where == "Gift":
            why = "a gift (PKHeX's gift list)"
        elif "Titan Pokémon" in where:
            why = "a Former Titan (PKHeX's statics)"
        elif r["dex"].split("-")[0].lstrip("0") == "999":
            self.bp_gimmighoul[game].add(pid)
            why = "a Gimmighoul chest (PKHeX's statics, one per place)"
        else:
            return True
        self.not_fixed[game].append(f"{pid} {r['name']}: {why}")
        return False

    def row_species(self, r):
        return self.bp_species(r["name"], r.get("form"), r["dex"])

    def pk_levels(self, pid):
        """PKHeX's level range per species over a place's own slots: ``{species: (lo, hi)}``."""
        out = {}
        for x in C.PLACES[pid][4]:
            for sp, form, lo, hi, _t in self.pk_wild.get(x, []):
                sid = self.form_of.get((sp, form)) or self.species_by_num[sp]
                a = out.get(sid, (99, 0))
                out[sid] = (min(a[0], lo), max(a[1], hi))
        return out

    def clamp_levels(self, game, pid, sid, lo, hi):
        """Bulbapedia's levels kept inside the games' own range for that species and place (PKHeX's slots); its range
        alone where the two do not overlap."""
        if pid not in self._pk_levels:
            self._pk_levels[pid] = self.pk_levels(pid)
        pk = self._pk_levels[pid]
        self.level_rows[game] += 1
        t = pk.get(sid) or next((v for k, v in pk.items() if (C.FORMS[k][0] if k in C.FORMS else k) == (C.FORMS[sid][0] if sid in C.FORMS else sid)), None)
        if t is None or (t[0] <= lo and hi <= t[1]):
            return lo, hi
        new = (max(lo, t[0]), min(hi, t[1]))
        if new[0] > new[1]:  # no overlap: keep Bulbapedia's, and say so
            self.disjoint[game].append(f"{pid} {sid} {lo}-{hi} (PKHeX {t[0]}-{t[1]})")
            return lo, hi
        self.clamped[game].append(f"{pid} {sid} {lo}-{hi} → {new[0]}-{new[1]}")
        return new

    def wild_tables(self, game, pid, where, rows):
        """An area's wild tables for one version: one per (terrain, biome), split by time of day where the spawns differ."""
        version = "scarlet" if game == "scarlet" else "violet"
        by = OrderedDict()  # (method, biome) → [(species, {time: weight}, lo, hi)]
        for r in rows:
            if not r[version]:
                continue
            sid = self.row_species(r)
            page = where.split(" (")[0] if where not in C.place_pages() else where
            if (where, sid) in WILD_DROPS or (page, sid) in WILD_DROPS:
                self.dropped.add(f"{where} {sid}: {WILD_DROPS.get((where, sid)) or WILD_DROPS[(page, sid)]}")
                continue
            weights = {}
            for t, w in r["weights"].items():
                if w is None:
                    self.unknown_weights.append(f"{where}: {sid}")
                    w = 1
                weights[t] = w
            for method, terr in (("overworld", W9.LAND), ("overworld_water", W9.WATER)):
                if any(r["terrain"][k] for k in terr):
                    by.setdefault((method, r["biome"]), []).append((sid, weights, *self.clamp_levels(game, pid, sid, *r["levels"])))
        out = []
        for method in ("overworld", "overworld_water"):
            for (m, biome), rs in by.items():
                if m != method:
                    continue
                per_time = OrderedDict()
                for t in W9.TIMES:
                    agg = OrderedDict()
                    for sid, weights, lo, hi in rs:
                        if weights[t] <= 0:
                            continue
                        a = agg.setdefault(sid, [0, lo, hi])
                        a[0] += weights[t]
                        a[1], a[2] = min(a[1], lo), max(a[2], hi)
                    per_time[t] = agg
                biome_cond = [f"biome:{slug(self.biomes[biome])}"] if biome else []
                if biome and biome not in self.biomes:
                    raise SystemExit(f"{where}: unknown biome code {biome}")
                # Times with the same spawns share one table ("Town, Morning, Day, Dusk"); no time at all when all four agree.
                groups = OrderedDict()
                for t, agg in per_time.items():
                    groups.setdefault(json.dumps(list(agg.items())), (agg, []))[1].append(t)
                for agg, times in groups.values():
                    if not agg:
                        continue
                    ids = sorted(agg, key=lambda s: (-agg[s][0], s))
                    rates = apportion([agg[s][0] for s in ids], 100)
                    species = sorted([OrderedDict(species=s, rate=r_, min_level=agg[s][1], max_level=agg[s][2]) for s, r_ in zip(ids, rates)],
                                     key=lambda x: (-x["rate"], x["species"]))
                    conds = biome_cond + ([f"time:{TIME_TOKEN[t]}" for t in times] if len(times) < len(W9.TIMES) else [])
                    rec = OrderedDict(method=method)
                    if conds:
                        rec["conditions"] = conds
                    rec.update(requires=[], species=species, approximate=True, notes=METHOD_NOTES[method])
                    out.append(rec)
        return out

    def fixed_table(self, game, method, rows):
        version = "scarlet" if game == "scarlet" else "violet"
        agg = OrderedDict()
        for r in rows:
            if not r[version] or r["levels"] is None:
                continue
            sid = self.row_species(r)
            lo, hi = r["levels"]
            a = agg.setdefault(sid, [lo, hi])
            a[0], a[1] = min(a[0], lo), max(a[1], hi)
        if not agg:
            return None
        ids = sorted(agg)
        rates = apportion([1] * len(ids), 100)
        species = sorted([OrderedDict(species=s, rate=r_, min_level=agg[s][0], max_level=agg[s][1]) for s, r_ in zip(ids, rates)],
                         key=lambda x: (-x["rate"], x["species"]))
        return OrderedDict(method=method, requires=[], species=species, approximate=True, notes=METHOD_NOTES[method])

    def raid_tables(self, game):
        """Paldea's Tera Raid Battles: one table per star rating, the game's own weights for this version."""
        slot = C.GAMES[game]["slot"]
        by = defaultdict(OrderedDict)
        for sp, form, level, stars, rate, in_s, in_v in self.pk.tera_raids():
            if not (in_s if slot == 0 else in_v):
                continue
            sid = self.form_of.get((sp, form)) or self.species_by_num[sp]
            a = by[stars].setdefault(sid, [0, level, level])
            a[0] += rate
            a[1], a[2] = min(a[1], level), max(a[2], level)
        out = []
        for stars in sorted(by):
            agg = by[stars]
            ids = sorted(agg, key=lambda s: (-agg[s][0], s))
            rates = apportion([agg[s][0] for s in ids], 100)
            species = sorted([OrderedDict(species=s, rate=r_, min_level=agg[s][1], max_level=agg[s][2]) for s, r_ in zip(ids, rates)],
                             key=lambda x: (-x["rate"], x["species"]))
            note = f"{stars}★ raids ({len(ids)} Pokémon). " + METHOD_NOTES["tera_raid"]
            if stars in C.RAID_NOTES:
                note += " " + C.RAID_NOTES[stars]
            out.append(OrderedDict(method="tera_raid", conditions=[f"stars:{stars}"], requires=list(C.RAID_STARS[stars]), species=species,
                                   approximate=True, notes=note))
        return out

    # ------------------------------------------------------------ wild-table cross-check
    def crosscheck_wild(self, game, locations, encounters):
        """Bulbapedia's spawns against the games' own slots: each place's wild species and levels against PKHeX's for that place."""
        ours = defaultdict(dict)
        for e in encounters:
            for t in e["methods"]:
                if t["method"] in ("overworld", "overworld_water"):
                    for r in t["species"]:
                        lo, hi = ours[e["location"]].get(r["species"], (r["min_level"], r["max_level"]))
                        ours[e["location"]][r["species"]] = (min(lo, r["min_level"]), max(hi, r["max_level"]))
        same = level_ok = n_rows = 0
        differ, levels_off, no_pk, extra = [], [], [], []
        for l in locations:
            pks = C.PLACES[l["id"]][4]
            if l["id"] not in ours:
                if any(self.pk_wild.get(x) for x in pks):
                    no_pk.append(l["id"])
                continue
            theirs = defaultdict(lambda: [99, 0])
            for x in pks:
                for sp, form, lo, hi, _t in self.pk_wild.get(x, []):
                    sid = self.form_of.get((sp, form)) or self.species_by_num[sp]
                    a = theirs[sid]
                    a[0], a[1] = min(a[0], lo), max(a[1], hi)
            base = lambda s: C.FORMS[s][0] if s in C.FORMS else s  # noqa: E731
            missing = [s for s in ours[l["id"]] if s not in theirs and base(s) not in {base(t) for t in theirs}]
            if missing:
                differ.append(f"{l['id']} (+{sorted(missing)})")
            else:
                same += 1
            for s, (lo, hi) in ours[l["id"]].items():
                t = theirs.get(s) or next((v for k, v in theirs.items() if base(k) == base(s)), None)
                if t is None:
                    continue
                n_rows += 1
                if t[0] <= lo and hi <= t[1]:
                    level_ok += 1
                elif len(levels_off) < 15:
                    levels_off.append(f"{l['id']} {s} {lo}-{hi} (PKHeX {t[0]}-{t[1]})")
            gone = sorted({base(t) for t in theirs} - {base(s) for s in ours[l["id"]]})
            if gone:
                extra.append(f"{l['id']} ({len(gone)})")
        self.report[f"{game}: places whose wild species (Bulbapedia) are all in PKHeX's slots for that place"] = (
            f"{same} of {same + len(differ)}" + (f"; not: {differ}" if differ else ""))
        self.report[f"{game}: wild level ranges (after clamping) inside PKHeX's for that species and place (no-overlap rows kept)"] = (
            f"{level_ok} of {n_rows}" + (f"; first outside: {levels_off}" if levels_off else ""))
        if no_pk:
            self.report[f"{game}: places with PKHeX slots but no Bulbapedia table"] = no_pk
        if extra:
            self.report[f"{game}: places where PKHeX has species Bulbapedia's tables lack (count; slots shared across sub-areas)"] = extra
        if differ:
            raise SystemExit(f"{game}: Bulbapedia species not in PKHeX's slots: {differ}")

    # ------------------------------------------------------------ specials
    def load_pkhex_statics(self):
        """PKHeX's base-game gifts and statics per game: ``{game: [(species, form, level, location)]}`` (the DLCs' regions cut)."""
        src = self.pk.text(G.PKHEX_CODE[0])
        self.pk_static = defaultdict(list)
        for block, games in (("Encounter_SV", ("scarlet", "violet")), ("StaticSL", ("scarlet",)), ("StaticVL", ("violet",))):
            body = re.search(r"EncounterStatic9\[\] " + block + r"\s*=\s*\[(.*?)\n    \];", src, re.S).group(1)
            body = body.split("#region Sudachi")[0]
            for m in re.finditer(r"new\((?:SV|SL|VL)\)\s*\{(.*?)\}", body):
                kv = dict(re.findall(r"(\w+)\s*=\s*([^,]+?(?:\([^)]*\))?)\s*(?:,|$)", m.group(1)))
                rec = (int(kv["Species"]), int(kv.get("Form", "0")), int(kv["Level"]), int(kv.get("Location", "0")))
                for g in games:
                    self.pk_static[g].append(rec)

    def place_of_pkhex(self, loc):
        for pid, p in C.PLACES.items():
            if loc in p[4]:
                return pid
        raise SystemExit(f"PKHeX location {loc} is in no place of gen9_curated.PLACES")

    def gimmighoul_static(self, out, game, level, loc, loc_req):
        """Gimmighoul's Chest Form: one chest per place, at PKHeX's level for it (Encounters9.cs)."""
        pid = self.place_of_pkhex(loc)
        xid = f"gimmighoul_{pid}"
        if xid in out:
            raise SystemExit(f"{game}: two Gimmighoul chests at {pid}")
        out[xid] = OrderedDict(id=xid, type="static", name="Gimmighoul (chest)", location=pid, area=None, species="gimmighoul",
                               level=level, requires=list(loc_req[pid]),
                               notes="A Gimmighoul in its Chest Form, hiding in a treasure chest here (on a watchtower, a cliff "
                                     "or a ruin): one battle.",
                               source={"pkhex": "Encounters9.cs (Chest Form Gimmighoul)"})

    def pk_trades(self):
        """PKHeX's in-game trades: ``{(species, form, level): {ability, nature, ivs}}`` (TradeGift_SV)."""
        src = self.pk.text(G.PKHEX_CODE[0])
        body = re.search(r"EncounterTrade9\[\] TradeGift_SV\s*=\s*\[(.*?)\n    \];", src, re.S).group(1)
        out = {}
        for m in re.finditer(r"new\(TradeNames, \d+, SV, (\d+), (\d+)\)\s*\{(.*?)\}\s*,", body):
            kv = m.group(3)
            ivs = [int(x) for x in re.search(r"IVs = new\(([^)]*)\)", kv).group(1).split(",")]
            form = int(re.search(r"Form = (\d+)", kv).group(1)) if "Form =" in kv else 0
            out[(int(m.group(1)), form, int(m.group(2)))] = {
                "ability": re.search(r"Ability = (\w+)", kv).group(1), "nature": re.search(r"Nature = Nature\.(\w+)", kv).group(1).lower(),
                # PKHeX's IV order: HP, Atk, Def, Spe, SpA, SpD.
                "ivs": OrderedDict(zip(("hp", "atk", "def", "spe", "spa", "spd"), ivs))}
        return out

    def trade_specials(self, out, game, loc_req):
        """The in-game trades Bulbapedia lists on the places' pages, each checked against PKHeX's trade list."""
        pk = self.pk_trades()
        version = "scarlet" if game == "scarlet" else "violet"
        for pid, r in self.trade_rows[game]:
            if not r[version]:
                continue
            sid = self.row_species(r)
            want = self.bp_species(r["tradename"], None, r["tradenum"])
            lo, _hi = r["levels"]
            num = self.species_num[sid]
            form = next((f for (s, f) in self.form_of if self.form_of[(s, f)] == sid), 0) if sid in C.FORMS else 0
            t = pk.get((num, form, lo))
            if t is None:
                raise SystemExit(f"{game}: Bulbapedia's trade of {want} for {sid} Lv{lo} at {pid} is not in PKHeX's TradeGift_SV")
            x = self.species_by_id[sid]
            ab = {"OnlyFirst": x["abilities"][0], "OnlySecond": x["abilities"][-1], "OnlyHidden": x.get("hidden_ability"),
                  "Any12": x["abilities"][0] if len(x["abilities"]) == 1 else None}.get(t["ability"])
            xid = f"trade_{sid}"
            out[xid] = OrderedDict(id=xid, type="trade", name=f"Trade for {self.species_name[sid]}", location=pid, area=None, species=sid,
                                   level=lo, requested_species=want, ability=ab, nature=t["nature"], ivs=t["ivs"],
                                   requires=list(loc_req[pid]), notes=f"Give a {self.species_name[want]} for it, once.",
                                   source={"bulbapedia": C.PLACES[pid][3], "pkhex": "Encounters9.cs (TradeGift_SV)"})
            self.trades_checked[game] += 1

    def build_specials(self, game, locations):
        loc_req = {l["id"]: l["requires"] for l in locations}
        out = OrderedDict()
        left_out = []
        for sp, form, level, loc in self.pk_static[game]:
            if sp == 999 and loc < G.DLC_LOCATION:
                self.gimmighoul_static(out, game, level, loc, loc_req)
                continue
            if loc >= G.DLC_LOCATION or loc in C.SKIP_STATIC_LOCATIONS or sp == 999 or (sp in (1007, 1008) and loc == 70) or sp >= 1020:
                left_out.append(f"{self.species_by_num[sp]} Lv{level} @{loc}")
                continue
            spec = C.SPECIALS.get(sp)
            if spec is None:
                raise SystemExit(f"{game}: PKHeX static {self.species_by_num[sp]} Lv{level} at {loc} has no entry in gen9_curated.SPECIALS")
            xid, name, typ, place, req, opts = spec
            sid = self.form_of.get((sp, form)) or self.species_by_num[sp]
            rec = out.get(xid)
            if rec is None:
                rec = OrderedDict(id=xid, type=typ, name=name, location=place, area=None, species=sid, level=level)
                if opts.get("choice_group"):
                    rec["choice_group"] = opts["choice_group"]
                rec["requires"] = sorted(set(loc_req[place] + list(req)))
                if opts.get("legendary"):
                    rec["legendary"] = True
                rec["notes"] = opts.get("notes", "")
                rec["source"] = {"pkhex": "Encounters9.cs"}
                out[xid] = rec
            elif sid != rec.get("species") and sid not in rec.get("species_options", []):
                opts_l = rec.pop("species_options", None) or [rec.pop("species")]
                rec["species_options"] = opts_l + [sid]
        self.trade_specials(out, game, loc_req)
        chests = {r["location"] for r in out.values() if r["id"].startswith("gimmighoul_")}
        if self.bp_gimmighoul[game] - chests:
            raise SystemExit(f"{game}: Bulbapedia's Gimmighoul chests at {sorted(self.bp_gimmighoul[game] - chests)} are not PKHeX's")
        self.report[f"{game}: Gimmighoul chests (PKHeX statics; Bulbapedia's {len(self.bp_gimmighoul[game])} places all among them)"] = len(chests)
        fixed = []
        for rec in out.values():
            r2 = OrderedDict((k, rec[k]) for k in ("id", "type", "name", "location", "area", "species", "species_options") if k in rec)
            r2.update((k, v) for k, v in rec.items() if k not in r2)
            fixed.append(r2)
        order = {l["id"]: i for i, l in enumerate(locations)}
        fixed.sort(key=lambda r: order.get(r["location"], 10 ** 6))
        self.report[f"{game}: PKHeX statics left out (DLC, ride form, staff-room gift)"] = len(left_out)
        return fixed

    # ------------------------------------------------------------ bosses
    def section_calls(self, page, hint):
        """The ``{{Party}}`` and ``{{Pokémon}}`` calls of the sections of a page whose heading path has every hint word."""
        out = []
        for path, lines in W.sections(self.bp.text(page)):
            if all(h in path for h in hint):
                out.append((path, W.templates("\n".join(lines), r"Party/end|Party|Pokémon")))
        return out

    def parties(self, page, hints):
        out = []
        for path, calls in self.section_calls(page, hints):
            cur = None
            for name, _pos, named, _ in calls:
                if name == "Party":
                    m = re.search(r"\{\{PlayerChoice\|\d+\|([^|}]+)", named.get("caption", ""))
                    cur = {"class": W.clean(named.get("class", "")), "name": W.clean(named.get("name", "")), "game": W.clean(named.get("game", "")),
                           "choice": m.group(1).strip() if m else None, "pokemon": [], "path": path}
                    out.append(cur)
                elif name == "Party/end":
                    cur = None
                elif name == "Pokémon" and cur is not None:
                    c = W.pokemon_card(named)
                    c["tera"] = W.clean(named.get("tera", "")) or None
                    cur["pokemon"].append(c)
        return out

    def titan_party(self, game, page, heading):
        """A Titan's Pokémon: the cards of its section outside any team (Arven's), those of the other version left out."""
        tag = "{{sup/9|" + C.GAMES[game]["tag"] + "}}"
        cards = []
        for path, calls in self.section_calls(page, (heading,)):
            depth = 0
            for name, _pos, named, _ in calls:
                if name == "Party":
                    depth = 1
                elif name == "Party/end":
                    depth = 0
                elif name == "Pokémon" and not depth:
                    cap = named.get("caption", "")
                    if "{{sup/9|" in cap and tag not in cap:
                        continue
                    c = W.pokemon_card(named)
                    c["tera"] = W.clean(named.get("tera", "")) or None
                    cards.append(c)
        best = OrderedDict()
        for c in cards:  # Dondozo is fought twice: keep each species once, at its highest level
            sid = self.bp_species(c["species"], c.get("form"), c.get("ndex"))
            if sid not in best or c["level"] > best[sid]["level"]:
                best[sid] = c
        return list(best.values())

    def member(self, c):
        sid = self.bp_species(c["species"], c.get("form"), c.get("ndex"))
        moves = [self.move_by_name(m) for m in c["moves"] if norm(m) not in ("", "none")]
        moves = [m for m in moves if m in self.usable_moves]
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
        tera = (c.get("tera") or "").strip().lower()
        if tera:
            if tera not in TYPES and tera != "stellar":
                raise SystemExit(f"{sid}: Tera Type {tera!r}")
            rec["tera_type"] = tera
        return rec

    def build_bosses(self, game, locations):
        trainers, bosses = OrderedDict(), []
        for bid, name, kind, place, nz, src, opts in C.BOSSES:
            if opts.get("games") and game not in opts["games"]:
                continue
            name = opts.get("names", {}).get(game, name)
            nz = opts.get("nzsav", {}).get(game, nz)
            if src[0] == "titan":
                _, page, heading = src
                cards = self.titan_party(game, page, heading)
                if not cards:
                    raise SystemExit(f"{game}: boss {bid}: no Titan cards under {heading}")
                groups = [(None, {"class": C.CLASS_NAME["titan"], "name": name.split(",")[0], "pokemon": cards,
                                  "path": ("Challenges", heading)})]
            else:
                page, hints, tnames = src
                if opts.get("pages"):
                    page, tname = opts["pages"][game]
                    tnames = (tname,)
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
                page_ = src[1] if src[0] == "titan" else (opts["pages"][game][0] if opts.get("pages") else src[0])
                trainers[tid] = OrderedDict(id=tid, name=p["name"], class_id=kind, class_name=p["class"] or C.CLASS_NAME[kind], location=place,
                                            area=None, double_battle=bool(re.search(r"Double Battle", opts.get("notes", ""))), is_boss=True, items=[],
                                            max_level=max(m["level"] for m in members), party=members,
                                            source={"bulbapedia": f"{page_} ({' / '.join(p['path'])})"})
                variants.append(OrderedDict(player_starter=starter, trainer=tid, max_level=trainers[tid]["max_level"], party_size=len(members)))
            rec = OrderedDict(id=bid, name=name, kind=kind, location=place, area=None)
            if opts.get("badge"):
                rec["badge"] = opts["badge"]
                rec["gym"] = place
            if opts.get("optional"):
                rec["optional"] = True
            if opts.get("requires"):
                rec["requires"] = list(opts["requires"])
            if opts.get("before_gym"):
                rec["before_gym"] = opts["before_gym"]
            rec["nzsav"] = nz
            rec["level_cap"] = max(v["max_level"] for v in variants)
            rec["variants"] = variants
            if opts.get("notes"):
                rec["notes"] = opts["notes"]
            rec["_after"] = opts.get("after")
            bosses.append(rec)
        self.crosscheck_league(game, bosses, trainers)
        self.crosscheck_titans(game, bosses, trainers)
        return list(trainers.values()), bosses

    def crosscheck_league(self, game, bosses, trainers):
        """Each boss's teams against nuzlocke.app's league file, by nzsav id: species and levels."""
        known = {x["id"] for x in self.species}

        def sid(nm):  # "wooper-paldea", "lycanroc-midday", "tauros-paldea-combat-breed"
            s = slug(nm.split(">")[0])
            for k, f in C.FORMS.items():
                if slug(f[2]) == s:
                    return k
            while s not in known and "_" in s:
                s = s.rsplit("_", 1)[0]
            return s

        league = defaultdict(list)
        for sec, _, party in G.league(self.nz, "sv"):
            for t in sorted({m["starter"] for m in party if m["starter"]}) or [None]:
                league[sec].append(sorted((sid(m["species"]), m["level"]) for m in party if m["starter"] in (None, t)))
        matched, unmatched, absent = 0, [], []
        for b in bosses:
            if b["nzsav"] not in league:
                absent.append(b["id"])
                continue
            ours = [sorted((m["species"], m["level"]) for m in trainers[v["trainer"]]["party"]) for v in b["variants"]]
            ours += [sorted((C.FORMS[s][0] if s in C.FORMS else s, lv) for s, lv in t) for t in ours]
            if any(t in ours for t in league[b["nzsav"]]):
                matched += 1
            else:
                unmatched.append(b["id"])
        unexplained = [b for b in unmatched if b not in C.LEAGUE_EXPLAINED]
        if unexplained:
            raise SystemExit(f"{game}: boss teams differ from nuzlocke.app's league, unexplained: {unexplained}")
        self.report[f"{game}: boss teams matching nuzlocke.app's league (species and levels)"] = (
            f"{matched} of {matched + len(unmatched)}" + (f"; differ, explained (gen9_curated.LEAGUE_EXPLAINED): {unmatched}" if unmatched else "")
            + (f"; not in its file: {absent}" if absent else ""))

    def crosscheck_titans(self, game, bosses, trainers):
        """Each Titan's species and level against PKHeX's Former Titan statics (the games' own encounter data)."""
        pk = {(sp, lv) for sp, _f, lv, _loc in self.pk_static[game]}
        ok, bad = 0, []
        for b in bosses:
            if b["kind"] != "titan":
                continue
            ace = max(trainers[b["variants"][0]["trainer"]]["party"], key=lambda m: m["level"])
            if (self.species_num[ace["species"]], ace["level"]) in pk:
                ok += 1
            else:
                bad.append(f"{b['id']} {ace['species']} Lv{ace['level']}")
        self.report[f"{game}: Titans matching PKHeX's Former Titans (species, level)"] = f"{ok} of {ok + len(bad)}" + (f"; differ: {bad}" if bad else "")

    # ------------------------------------------------------------ items
    def item_locations(self, game, locations, bosses):
        loc_req = {l["id"]: l["requires"] for l in locations}
        by_name = {norm(l["name"]): l["id"] for l in locations}
        by_name.update({norm(k): v for k, v in C.TM_PLACE_ALIASES.items()})
        boss_of = {norm(b["name"]): b["id"] for b in bosses}
        out = []
        for item, place, req, hint in C.KEY_GIFTS:
            out.append(OrderedDict(item=item, quantity=1, method="gift", location=place, area=None, requires=sorted(set(loc_req[place] + req)),
                                   hint=hint, source={"curated": "gen9_curated.KEY_GIFTS (Bulbapedia)"}))
        unplaced, placed, recipes = [], set(), 0
        for num, _move, places, bosses_ in W9.tm_rows(self.bp.text(C.TM_PAGE)):
            if num > G.TMS:
                continue
            iid = f"tm{num:03d}"
            for p in places:
                if p in C.DLC_PLACES:
                    continue
                pid = by_name.get(norm(p))
                if pid is None:
                    unplaced.append(f"{iid} ({p})")
                    continue
                out.append(OrderedDict(item=iid, quantity=1, method="item_ball", location=pid, area=None, requires=list(loc_req[pid]),
                                       hint=f"On the ground in {p}.", source={"bulbapedia": C.TM_PAGE}))
                placed.add(iid)
            for bname in bosses_:
                bid = boss_of.get(norm(bname))
                if bid is None:
                    unplaced.append(f"{iid} (recipe: {bname})")
                    continue
                b = next(b for b in bosses if b["id"] == bid)
                out.append(OrderedDict(item=iid, quantity=1, method="gift", location=b["location"], area=None,
                                       requires=sorted(set(loc_req[b["location"]] + [f"boss:{bid}"])),
                                       hint=f"Its TM Machine recipe, for beating {bname}: craft it at a Pokémon Center from League Points "
                                            f"and materials.", source={"bulbapedia": C.TM_PAGE}))
                recipes += 1
        self.report[f"{game}: TMs with a place on the map (the rest are TM Machine recipes from the start or League Points)"] = (
            f"{len(placed)}/{G.TMS}; recipes from bosses: {recipes}" + (f"; names with no place here: {len(unplaced)}" if unplaced else ""))
        if unplaced:
            self.report[f"{game}: TM-list places not in the data (first 10)"] = sorted(set(unplaced))[:10]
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
                               ("icon", f"sprites/pokemon/versions/generation-ix/scarlet-violet/icons/{pid}.png")):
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
            if "front" not in rec and "icon" in rec:
                rec["front"] = rec["icon"]
            out[sid] = rec
        if missing:
            self.report["sprites PokeAPI/sprites lacks (the other kind stands in)"] = len(missing)
        return out

    def build_sets_file(self, d):
        from tgxdata.smogon import FORMAT_ORDER
        # The standard Scarlet and Violet tiers only: National Dex and the other metagames use moves and items the games lack.
        raw = {k: {f: v for f, v in fmts.items() if f in FORMAT_ORDER} for k, fmts in G.smogon().items()}
        raw = {k: v for k, v in raw.items() if v}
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
        named = {norm(s["name"]) for s in self.species}
        by_id = {norm(s["id"]): s["name"] for s in self.species} | {norm(k): v for k, v in C.SMOGON_NAMES.items()}
        raw = {(by_id.get(norm(k), k) if norm(k) not in named else k): v for k, v in raw.items()}
        sets, warnings = build_sets(raw, self.species, self.moves, self.abilities, self.items, self.natures)
        self.report["Smogon sets left out (moves, items or species the games lack)"] = len(warnings)
        src = self.pin["smogon_sets"]
        dump(d / "sets.json", OrderedDict(**header("sets"), source={"name": "Smogon SV sets via pkmn/smogon", "url": src["url"],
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
                    if m["method"] != "tera_raid":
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
                       "wo_chien": "wo-chien", "chien_pao": "chien-pao", "ting_lu": "ting-lu", "chi_yu": "chi-yu"}.get(base, base.replace("_", "-"))
                x["pokemondb_url"] = f"https://pokemondb.net/pokedex/{url}"
                x["sprites"] = sprites[x["id"]]
            ids = {x["id"] for x in recs}
            for x in recs:
                x["evolutions"] = [e for e in x["evolutions"] if e["to"] in ids]
            self.game_species[game] = recs
        self.report["obtainable in the base game (Scarlet, Violet)"] = ", ".join(
            str(sum(x["obtainable"] for x in self.game_species[g])) for g in built)

    def game_json(self, game, locations, encounters, specials, bosses, trainers, timeline, item_locs):
        by_id = {b["id"]: b for b in bosses}
        badges = [OrderedDict(id=i, num=n + 1, name=nm, leader=leader, boss=boss if boss in by_id else None)
                  for n, (i, nm, leader, boss) in enumerate(C.BADGES)]
        field = OrderedDict((fm, OrderedDict(requires=req, badge=None, hm=None)) for fm, (req, _desc) in C.FIELD_MOVES.items())
        flags = [OrderedDict(id="champion", name="Champion", implies=list(C.ALL_BADGES),
                             description="Pass the Champion Assessment: beat the Elite Four and Geeta."),
                 OrderedDict(id="event", name="Event", implies=[], unobtainable=True,
                             description="A Mystery Gift, Pokémon HOME, another game's save data or an event.")]
        used = {t["method"] for e in encounters for t in e["methods"]}
        methods = [OrderedDict(id=m, requires=[]) for m in METHOD_ORDER if m in used]
        src, lk = self.pin, self.lock
        return OrderedDict(
            **header("game", game), id=game, name=C.GAMES[game]["name"], generation=GEN, region="paldea", status="complete",
            version_group=VG, shared_data=f"shared/{VG}", counterpart=C.GAMES[game]["counterpart"], evil_team=C.EVIL_TEAM,
            free_order=True, starters=C.STARTERS, players=C.PLAYERS, badges=badges, field_moves=field, story_flags=flags,
            encounter_methods=methods,
            mechanics=OrderedDict(encounter_conditions=["biome", "time", "stars"],
                                  breeding=OrderedDict(location=None, label="a picnic", requires=[])),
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
                 "role": "the games' own tables, as PKHeX dumps them: species, forms, learnsets, TM compatibility, evolutions, item and move "
                         "names, the Tera Raid Battles; its wild slots, fixed spawns and Former Titans (cross-checks), gifts and statics"},
                {"id": "bulbapedia", "url": "https://bulbapedia.bulbagarden.net",
                 "role": "every place's spawns by biome, terrain, time and weight, fixed spawns, boss teams with Tera Types and the TM list's "
                         "places, at the revisions in tools/data/gen9_bulbapedia.lock.json (CC BY-NC-SA; facts, cited)"},
                {"id": "pokeapi", "url": lk["pokeapi"]["url"], "commit": lk["pokeapi"]["commit"],
                 "role": "move data (rewound to Scarlet and Violet) and text; the second learnset source; the TM list's check"},
                {"id": "nuzlocke_data", "url": lk["nuzlocke_data"]["url"], "commit": lk["nuzlocke_data"]["commit"],
                 "role": "which battles are bosses and their nuzlocke.app ids; a check of the boss teams"},
                {"id": "pokeapi_sprites", "url": src["pokeapi_sprites"]["url"], "commit": src["pokeapi_sprites"]["commit"],
                 "role": "front sprites and Scarlet and Violet's box icons"},
                {"id": "smogon_sets", "url": src["smogon_sets"]["url"], "commit": src["smogon_sets"]["commit"],
                 "role": "recommended sets (data/sets/gen9.json)"},
            ])

    def write_game(self, game, data):
        d = OUT / "games" / game
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
        locations, encounters, specials, trainers, bosses, timeline, item_locs = data
        regions = [OrderedDict(id=k, name=v) for k, v in C.REGIONS.items() if any(l["region"] == k for l in locations)]
        dump(d / "species.json", OrderedDict(**header("species", game), species=self.game_species[game]))
        dump(d / "learnsets.json", OrderedDict(**header("learnsets", game), learnsets=self.learnsets))
        dump(d / "tutors.json", OrderedDict(**header("tutors", game), tutors=[]))
        dump(d / "locations.json", OrderedDict(**header("locations", game), regions=regions, locations=locations))
        dump(d / "encounters.json", OrderedDict(**header("encounters", game), encounters=encounters))
        dump(d / "special_encounters.json", OrderedDict(**header("special_encounters", game), special_encounters=specials))
        dump(d / "items.json", OrderedDict(**header("items", game), items=json.loads(json.dumps(self.items))))
        dump(d / "item_locations.json", OrderedDict(**header("item_locations", game), item_locations=item_locs))
        dump(d / "trainers.json", OrderedDict(**header("trainers", game), trainers=trainers))
        dump(d / "bosses.json", OrderedDict(**header("bosses", game), bosses=bosses))
        dump(d / "game.json", self.game_json(game, locations, encounters, specials, bosses, trainers, timeline, item_locs))


def main():
    b = Gen9()
    b.load_ids()
    b.build_shared()
    shared = OUT / "shared" / VG
    if shared.exists():
        shutil.rmtree(shared)
    shared.mkdir(parents=True)
    b.write_shared(shared)
    b.build_species()
    b.build_learnsets()
    b.load_wild()
    b.load_pkhex_statics()
    built = OrderedDict()
    for game in C.GAMES:
        locations, encounters = b.build_places(game)
        specials = b.build_specials(game, locations)
        trainers, bosses = b.build_bosses(game, locations)
        item_locs = b.item_locations(game, locations, bosses)
        timeline = b.timeline(locations, bosses)
        b.crosscheck_wild(game, locations, encounters)
        built[game] = (locations, encounters, specials, trainers, bosses, timeline, item_locs)
    if b.dropped:
        b.report["Bulbapedia wild rows left out (build_gen9.WILD_DROPS)"] = sorted(b.dropped)
    for game in C.GAMES:
        b.report[f"{game}: Bulbapedia special rows that are not fixed spawns, kept out of the fixed tables"] = b.not_fixed[game]
        b.report[f"{game}: in-game trades (Bulbapedia) matching PKHeX's TradeGift_SV (species, form, level)"] = b.trades_checked[game]
        c = b.clamped[game]
        b.report[f"{game}: Bulbapedia wild rows whose levels leave PKHeX's range, clamped to it"] = (
            f"{len(c)} of {b.level_rows[game]}" + (f"; first: {c[:8]}" if c else ""))
        if b.disjoint[game]:
            b.report[f"{game}: Bulbapedia wild levels outside PKHeX's range with no overlap, kept as Bulbapedia gives them"] = b.disjoint[game]
    if b.unknown_weights:
        b.report["spawns Bulbapedia gives no weight (\"?\", rare): weighted 1"] = sorted(set(b.unknown_weights))
    store = OUT / SHARED / "sprites"
    if store.exists():
        shutil.rmtree(store)
    sprites = b.build_sprites(store)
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
