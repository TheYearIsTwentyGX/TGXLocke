#!/usr/bin/env python3
"""Build TGXLocke's bundled game data from the cached pret/pokefirered decomp.

    python3 tools/data/fetch.py     # once, needs network
    python3 tools/data/build.py     # offline, deterministic
    python3 tools/data/validate.py  # integrity + spot checks

Outputs (see docs/data-schema.md):
    data/shared/gen3/*.json (sets.json from the cached Smogon ADV sets)
    data/shared/gen2/*.json (Gold, Silver and Crystal; sets.json from Smogon's GSC sets)
    data/games/<game>/*.json and data/games/<game>/sprites/{front,icon}/*.png
"""

import json
import re
import shutil
import sys
from collections import OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from tgxdata import curated as C  # noqa: E402
from tgxdata.decomp import Decomp, const_to_id, titlecase  # noqa: E402
from tgxdata.pokemon import PokemonData, item_id, move_id, species_id  # noqa: E402
from tgxdata.smogon import build_sets  # noqa: E402
from tgxdata.sprites import build_sprites  # noqa: E402
from tgxdata.world import World, camel_words, map_id  # noqa: E402
from tgxdata.hoenn_build import build_hoenn  # noqa: E402
from tgxdata.gen2_build import build_gen2  # noqa: E402
from tgxdata.sprite_store import STORE as SPRITE_STORE, dedupe_sprites  # noqa: E402
from tgxdata.hack_build import build_hacks, overlay_hacks  # noqa: E402

REPO = HERE.parent.parent
from tgxdata.cachedir import CACHE  # noqa: E402
OUT = REPO / "data"
SCHEMA_VERSION = 1

GAMES = {
    # game id -> decomp version define, display name, status
    "leafgreen": ("LEAFGREEN", "Pokémon LeafGreen", "complete"),
    "firered": ("FIRERED", "Pokémon FireRed", "complete"),
}
COUNTERPART = {"leafgreen": "firered", "firered": "leafgreen"}


# ---------------------------------------------------------------- utilities

def decomp_root():
    lock = json.loads((HERE / "sources.lock.json").read_text())
    sha = lock["pokefirered"]["commit"]
    root = CACHE / "src" / f"pokefirered-{sha}"
    if not root.exists():
        sys.exit(f"missing {root}; run tools/data/fetch.py first")
    return root, lock


def dump(path, obj):
    """Compact but diff-friendly JSON: one record per line inside top-level arrays/maps."""
    path.parent.mkdir(parents=True, exist_ok=True)

    def enc(o):
        return json.dumps(o, ensure_ascii=False, separators=(",", ":"))

    lines = ["{"]
    items = list(obj.items())
    for i, (k, v) in enumerate(items):
        comma = "," if i < len(items) - 1 else ""
        if isinstance(v, list) and v and isinstance(v[0], (dict, list)):
            lines.append(f"{enc(k)}:[")
            lines += [enc(x) + ("," if j < len(v) - 1 else "") for j, x in enumerate(v)]
            lines.append("]" + comma)
        elif isinstance(v, dict) and v and all(isinstance(x, (dict, list)) for x in v.values()):
            lines.append(f"{enc(k)}:{{")
            ks = list(v.items())
            lines += [f"{enc(kk)}:{enc(vv)}" + ("," if j < len(ks) - 1 else "") for j, (kk, vv) in enumerate(ks)]
            lines.append("}" + comma)
        else:
            lines.append(f"{enc(k)}:{enc(v)}{comma}")
    lines.append("}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def header(game, kind):
    h = OrderedDict(schema_version=SCHEMA_VERSION, kind=kind)
    if game:
        h["game"] = game
    return h


def clean_text(s):
    s = s.replace("POKéMON", "Pokémon").replace("POKé BALL", "Poké Ball").replace("POKé", "Poké")
    s = s.replace("\\n", " ").replace("\\l", " ").replace("\\p", " ")
    return re.sub(r"\s+", " ", s).strip()


def pokemondb_slug(sid):
    special = {"nidoran_f": "nidoran-f", "nidoran_m": "nidoran-m", "mr_mime": "mr-mime", "ho_oh": "ho-oh", "farfetchd": "farfetchd"}
    return special.get(sid, sid.replace("_", "-"))


NAME_FIXES = [(r"\bMt\b", "Mt."), (r"\bPokemon\b", "Pokémon"), (r"\bSS Anne\b", "S.S. Anne"), (r"\bDigletts\b", "Diglett's"),
              (r"\bProfessor Oaks\b", "Professor Oak's"), (r"\bPlayers\b", "Player's"), (r"\bRivals\b", "Rival's"),
              (r"\bBills\b", "Bill's"), (r"\bWardens\b", "Warden's"), (r"\bMr Psychics\b", "Mr. Psychic's"), (r"\bMr Fuji\b", "Mr. Fuji"),
              (r"\bLoreleis\b", "Lorelei's"), (r"\bBrunos\b", "Bruno's"), (r"\bAgathas\b", "Agatha's"), (r"\bLances\b", "Lance's"),
              (r"\bChampions\b", "Champion's"), (r"\bCaptains\b", "Captain's"), (r"\bCopycats\b", "Copycat's"), (r"\bPoke\b", "Poké")]


def nice(name):
    for a, b in NAME_FIXES:
        name = re.sub(a, b, name)
    return name


def text_hint(label):
    """'PewterCity_Gym_Text_ReceivedTM39FromBrock' -> 'Received TM39 from Brock'."""
    if not label or "_Text_" not in label:
        return None
    t = nice(camel_words(label.split("_Text_", 1)[1]))
    return re.sub(r"\b(From|For|The|A|In|On|To|Of)\b", lambda m: m.group(1).lower(), t)


# ---------------------------------------------------------------- shared gen3

def build_shared(p: PokemonData, lock):
    out = OUT / "shared" / "gen3"
    types = [t for t in ["normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel", "mystery",
                         "fire", "water", "grass", "electric", "psychic", "ice", "dragon", "dark"]]
    chart_entries = p.type_chart()
    real = [t for t in types if t != "mystery"]
    matrix = {a: {d: 1.0 for d in real} for a in real}
    for e in chart_entries:
        matrix[e["attack"]][e["defend"]] = e["multiplier"]
    special = {"fire", "water", "grass", "electric", "psychic", "ice", "dragon", "dark"}
    dump(out / "types.json", OrderedDict(**header(None, "types"),
         types=[{"id": t, "name": "???" if t == "mystery" else t.capitalize(), "num": i,
                 "category": None if t == "mystery" else ("special" if t in special else "physical")} for i, t in enumerate(types)],
         chart={a: matrix[a] for a in real},
         foresight_exceptions=[{"attack": e["attack"], "defend": e["defend"]} for e in chart_entries if e["ignored_by_foresight"]],
         notes="chart[attacker][defender] = damage multiplier. Dual types multiply. 'mystery' (???) is only used by Curse and has no matchups."))
    dump(out / "natures.json", OrderedDict(**header(None, "natures"), natures=p.natures(),
         notes="increased/decreased stat gets x1.1 / x0.9; null on neutral natures. A wild/trainer Pokémon's nature = personality % 25 = num."))
    abilities = p.abilities()
    for a in abilities:
        a["description"] = clean_text(a["description"])
    dump(out / "abilities.json", OrderedDict(**header(None, "abilities"), abilities=abilities))
    moves = p.moves()
    for m in moves:
        m["description"] = clean_text(m["description"])
    dump(out / "moves.json", OrderedDict(**header(None, "moves"), moves=moves))
    dump(out / "machines.json", OrderedDict(**header(None, "machines"), machines=p.machines()))
    return {"moves": moves, "abilities": abilities}


# ---------------------------------------------------------------- per game

class GameBuild:
    def __init__(self, game, root, lock, shared):
        self.game = game
        self.version, self.title, self.status = GAMES[game]
        self.d = Decomp(root, self.version)
        self.p = PokemonData(self.d)
        self.w = World(self.d)
        self.lock = lock
        self.shared = shared
        self.out = OUT / "games" / game
        self.warnings = []

    # -- locations ------------------------------------------------------------
    def build_locations(self):
        maps = self.w.maps
        groups = self.d.json("data/maps/map_groups.json")
        map_order = {}
        for g in groups["group_order"]:
            for name in groups[g]:
                map_order[name] = len(map_order)
        by_mapsec = defaultdict(list)
        for const, m in maps.items():
            by_mapsec[m["region_map_section"]].append(const)
        self.map_to_loc = {}
        wild_maps = {t["map"] for t in self.wild}
        locs = []
        seen_secs = set()
        for i, (lid, name, secs, region, req, kind) in enumerate(C.LOCATIONS):
            areas = []
            for sec in secs:
                seen_secs.add(sec)
                for const in sorted(by_mapsec.get(sec, []), key=lambda c: map_order[maps[c]["name"]]):
                    self.map_to_loc[const] = lid
                    a = OrderedDict(id=map_id(const), name=C.AREA_NAMES.get(const) or nice(camel_words(maps[const]["name"])),
                                    map=const, has_wild_encounters=const in wild_maps)
                    if const in C.AREA_REQUIRES:
                        a["requires"] = C.AREA_REQUIRES[const]
                    areas.append(a)
            if not areas:
                raise SystemExit(f"location {lid} has no maps")
            postgame = region in ("sevii_4_7", "event") or lid in C.POSTGAME_LOCATIONS
            locs.append(OrderedDict(id=lid, name=name, region=region, kind=kind, requires=req, postgame=postgame,
                                    encounter_areas=[a["id"] for a in areas if a["has_wild_encounters"]],
                                    areas=areas))
        unassigned = set(by_mapsec) - seen_secs - C.EXCLUDED_MAPSECS
        if unassigned:
            raise SystemExit(f"mapsecs not assigned to a location: {sorted(unassigned)}")
        self.locations = locs
        self.loc_by_id = {l["id"]: l for l in locs}

    def area_name(self, map_const):
        aid = map_id(map_const)
        for l in self.locations:
            for a in l["areas"]:
                if a["id"] == aid:
                    return a["name"]
        return aid

    def area_of(self, map_const):
        return map_id(map_const)

    def loc_of(self, map_const):
        return self.map_to_loc.get(map_const)

    # -- encounters -----------------------------------------------------------
    def build_encounters(self):
        unown = self.w.unown_letters()
        variants_seen = defaultdict(int)
        out = []
        for t in self.wild:
            const = t["map"]
            variants_seen[const] += 1
            n = variants_seen[const]
            entry = OrderedDict(area=self.area_of(const), location=self.loc_of(const), variant="default", requires=[])
            if const == "MAP_SIX_ISLAND_ALTERING_CAVE" and n > 1:
                entry["variant"] = f"mystery_gift_{n}"
                entry["requires"] = ["flag:event"]
                entry["notes"] = "Only after a Mystery Gift Altering Cave event changes the cave's species set."
            methods = []
            for key in ("land", "surf", "rock_smash", "old_rod", "good_rod", "super_rod"):
                if key not in t["methods"]:
                    continue
                m = t["methods"][key]
                req = list(C.METHOD_REQUIRES[key])
                if key == "land":
                    req += C.LAND_REQUIRES.get(const, [])
                slots = m["slots"]
                if const in unown and key == "land":
                    for s, letter in zip(slots, unown[const]):
                        s["form"] = letter
                agg = OrderedDict()
                for s in slots:
                    a = agg.setdefault(s["species"], {"species": s["species"], "rate": 0, "min_level": s["min_level"], "max_level": s["max_level"]})
                    a["rate"] += s["rate"]
                    a["min_level"] = min(a["min_level"], s["min_level"])
                    a["max_level"] = max(a["max_level"], s["max_level"])
                    if "form" in s:
                        a.setdefault("forms", [])
                        if s["form"] not in a["forms"]:
                            a["forms"].append(s["form"])
                methods.append(OrderedDict(method=key, requires=req, encounter_rate=m["encounter_rate"],
                                           species=sorted(agg.values(), key=lambda a: -a["rate"]), slots=slots))
            entry["methods"] = methods
            out.append(entry)
        self.encounters = out

    # -- species --------------------------------------------------------------
    def build_species(self, obtainable_lg_fr):
        sp = self.p.species()
        by_id = {s["id"]: s for s in sp}
        prev = {}
        for s in sp:
            for e in s["evolutions"]:
                prev.setdefault(e["to"], s["id"])

        def root(sid):
            while sid in prev:
                sid = prev[sid]
            return sid

        mine, theirs = obtainable_lg_fr[self.game], obtainable_lg_fr[COUNTERPART[self.game]]
        fam_mine = {root(x) for x in mine}
        fam_theirs = {root(x) for x in theirs}
        sprites = build_sprites(self.d, self.p.species_consts, self.out / "sprites")
        for s in sp:
            s["evolves_from"] = prev.get(s["id"])
            s["family"] = root(s["id"])
            for e in s["evolutions"]:
                tgt = by_id[e["to"]]
                if tgt["dex"] > 151:
                    e["requires_national_dex"] = True
                if e.get("condition") in ("day", "night"):
                    e["possible"] = False
                    e["impossible_reason"] = "FRLG has no clock; time-of-day evolutions never trigger (src/pokemon.c)."
                if e["method"] == "beauty":
                    e["possible"] = False
                    e["impossible_reason"] = "FRLG has no Pokéblocks, so Beauty cannot be raised."
            f = s["family"]
            if f in fam_mine and f not in fam_theirs:
                s["version_exclusive"] = self.game
            elif f in fam_theirs and f not in fam_mine:
                s["version_exclusive"] = COUNTERPART[self.game]
            else:
                s["version_exclusive"] = None
            s["obtainable"] = f in fam_mine
            s["pokemondb_url"] = f"https://pokemondb.net/pokedex/{pokemondb_slug(s['id'])}"
            s["sprites"] = {k: f"games/{self.game}/sprites/{v}" for k, v in sprites[s["id"]].items()}
        self.species = sp
        self.species_by_id = by_id
        self.species_root = root

    # -- learnsets ------------------------------------------------------------
    def build_learnsets(self):
        lu = self.p.level_up()
        tm = self.p.tmhm()
        tut, _ = self.p.tutor()
        egg = self.p.egg_moves()
        ult = C.ULTIMATE_TUTOR["moves"]
        out = OrderedDict()
        for s in self.species:
            sid = s["id"]
            # egg moves belong to the line's earliest stage that has an entry
            chain, x = [sid], sid
            while self.species_by_id[x]["evolves_from"]:
                x = self.species_by_id[x]["evolves_from"]
                chain.append(x)
            egg_src = next((c for c in reversed(chain) if c in egg), None)
            rec = OrderedDict(level_up=[[lvl, mv] for lvl, mv in lu.get(sid, [])],
                              machines=tm.get(sid, []), tutor=tut.get(sid, []),
                              egg=egg.get(egg_src, []) if egg_src else [])
            if egg_src and egg_src != sid:
                rec["egg_moves_from"] = egg_src
            special = [mv for mv, who in ult.items() if sid in who]
            if special:
                rec["special_tutor"] = special
            out[sid] = rec
        self.learnsets = out

    # -- scripts --------------------------------------------------------------
    def requires_for(self, map_const, extra=()):
        loc = self.loc_by_id.get(self.loc_of(map_const))
        req = list(loc["requires"]) if loc else []
        req += C.AREA_REQUIRES.get(map_const, [])
        for r in extra:
            if r not in req:
                req.append(r)
        return req

    def build_special(self):
        ev = self.events
        out = []
        trade_data = self.parse_trades()
        # gifts
        for g in ev["givemon"] + ev["egg"]:
            label = g["label"]
            if label.startswith("CeladonCity_GameCorner_PrizeRoom_"):
                continue  # handled with prize data
            cur = C.GIFTS.get(label)
            if not cur:
                raise SystemExit(f"uncurated gift script {label} on {g['map']}")
            rec = OrderedDict(id=cur["id"], type=cur["type"], name=cur["name"], location=cur["location"], area=self.area_of(g["map"]))
            sp = g["species"]
            if "species_options" in cur:
                rec["species_options"] = cur["species_options"]
            else:
                rec["species"] = sp if not sp.startswith("SPECIES_") else species_id(sp)
            rec["level"] = g.get("level") if isinstance(g.get("level"), int) else cur.get("level")
            for k in ("choice_group", "cost", "obtained_at"):
                if k in cur:
                    rec[k] = cur[k]
            rec["requires"] = self.requires_for(g["map"], cur.get("requires", []))
            rec["notes"] = cur["notes"]
            rec["source"] = {"decomp": label}
            assert self.loc_of(g["map"]) == cur["location"], (label, self.loc_of(g["map"]), cur["location"])
            out.append(rec)
        # statics
        for s in ev["static"] + ev["static_event"]:
            cur = C.STATICS.get(s["label"])
            if not cur:
                raise SystemExit(f"uncurated static {s['label']}")
            assert self.loc_of(s["map"]) == cur["location"], (s["label"], self.loc_of(s["map"]))
            rec = OrderedDict(id=cur["id"], type="static", name=cur["name"], location=cur["location"], area=self.area_of(s["map"]),
                              species=s["species"], level=s["level"], requires=self.requires_for(s["map"], cur["requires"]))
            for k in ("legendary", "uncatchable", "event_only", "notes"):
                if k in cur:
                    rec[k] = cur[k]
            rec["source"] = {"decomp": s["label"]}
            out.append(rec)
        # roamers
        roamer_text = self.d.read("src/roamer.c")
        m = re.search(r"GetRoamerSpecies\(\).*?switch.*?\{(.*?)\}\\?\s*\n", roamer_text, re.S)
        cases = re.findall(r"(default|case SPECIES_(\w+)):\\?\s*a = SPECIES_(\w+);", roamer_text)
        starters = ["bulbasaur", "charmander", "squirtle"]
        explicit = {c[1].lower(): c[2].lower() for c in cases if c[1]}
        default = next(c[2].lower() for c in cases if c[0] == "default")
        table = roamer_text[roamer_text.index("sRoamerLocations["):]
        table = table[:table.index("};")]
        roam_maps = [("MAP_" + x) for x in re.findall(r"MAP_NUM\(MAP_(\w+)\)", table) if ("MAP_" + x) in self.w.maps]
        routes = sorted({map_id(x) for x in roam_maps})
        route_locs = sorted({self.loc_of(x) for x in roam_maps},
                            key=lambda l: [x["id"] for x in self.locations].index(l))
        lvl = int(re.search(r"ROAMER->level = (\d+);", roamer_text).group(1))
        for st in starters:
            sp = explicit.get(st, default)
            out.append(OrderedDict(id=f"roamer_{sp}", type="roamer", name=f"Roaming {titlecase(sp.upper())}", location=None,
                                   roam_locations=route_locs, roam_areas=routes, species=sp, level=lvl,
                                   condition={"player_starter": st}, requires=["flag:sevii_quest_complete"],
                                   legendary=True, notes=C.ROAMERS["notes"], source={"decomp": "src/roamer.c"}))
        # trades
        for t in ev["trade"]:
            td = trade_data[t["trade"]]
            out.append(OrderedDict(id="trade_" + const_to_id(t["trade"], "INGAME_TRADE_"), type="trade",
                                   name=f"Trade: {titlecase(td['nickname'])} ({self.species_by_id[td['species']]['name']})",
                                   location=self.loc_of(t["map"]), area=self.area_of(t["map"]),
                                   species=td["species"], level=None, requested_species=td["requested"],
                                   nickname=titlecase(td["nickname"]), ot_name=titlecase(td["ot_name"]), ot_id=td["ot_id"],
                                   held_item=td["held_item"], ivs=td["ivs"], ability=td["ability"], nature=td["nature"],
                                   requires=self.requires_for(t["map"]), notes=C.TRADE_NOTES,
                                   source={"decomp": "src/data/ingame_trades.h " + t["trade"]}))
        # game corner
        prize_map = "MAP_CELADON_CITY_GAME_CORNER_PRIZE_ROOM"
        self.prizes = self.w.prize_room()
        for pr in self.prizes:
            if pr["kind"] != "pokemon":
                continue
            out.append(OrderedDict(id=f"game_corner_{pr['species']}", type="game_corner", name=f"Game Corner prize: {self.species_by_id[pr['species']]['name']}",
                                   location="celadon_city", area=self.area_of(prize_map), species=pr["species"], level=pr["level"],
                                   cost={"coins": pr["coins"]}, requires=self.requires_for(prize_map, ["item:coin_case"]),
                                   notes="Bought with Game Corner coins (Coin Case required). Not a wild encounter.",
                                   source={"decomp": "data/maps/CeladonCity_GameCorner_PrizeRoom/scripts.inc"}))
        order = {l["id"]: i for i, l in enumerate(self.locations)}
        out.sort(key=lambda r: order.get(r["location"], len(order)))
        self.special = out

    def parse_trades(self):
        from tgxdata.decomp import designated_entries, struct_fields, brace_list, c_string
        text = self.d.read("src/data/ingame_trades.h")
        out = {}
        for key, body in designated_entries(text, r"sInGameTrades\[\]\s*="):
            f = struct_fields(body)
            ivs = [int(x) for x in brace_list(f["ivs"])]
            sp = species_id(f["species"])
            abil_slot = int(f["abilityNum"])
            abil = self.species_by_id[sp]["abilities"]
            pers = int(f["personality"], 16)
            out[key] = {"species": sp, "requested": species_id(f["requestedSpecies"]), "nickname": c_string(f["nickname"]),
                        "ot_name": c_string(f["otName"]), "ot_id": int(f["otId"]),
                        "held_item": None if f["heldItem"] == "ITEM_NONE" else item_id(f["heldItem"]),
                        "ivs": dict(zip(["hp", "atk", "def", "spe", "spa", "spd"], ivs)),
                        "ability": abil[min(abil_slot, len(abil) - 1)],
                        "nature": self.nature_ids[pers % 25]}
        return out

    # -- items ----------------------------------------------------------------
    def build_items(self):
        items_json = self.w.items_json
        machines = {m["item"]: m for m in self.p.machines()}
        catalog = []
        for const, it in sorted(items_json.items(), key=lambda kv: self.d.consts().get(kv[0], 9999)):
            if const == "ITEM_NONE" or it["english"] in ("????????", ""):
                continue
            iid = item_id(const)
            rec = OrderedDict(id=iid, num=self.d.consts().get(const), name=titlecase(it["english"]), price=it["price"],
                              pocket=const_to_id(it["pocket"], "POCKET_") if isinstance(it["pocket"], str) else None,
                              key_item=it["pocket"] == "POCKET_KEY_ITEMS",
                              description=clean_text(it.get("description_english", "")))
            if iid in machines:
                rec["machine"] = {"kind": machines[iid]["kind"], "number": machines[iid]["number"], "move": machines[iid]["move"]}
            if iid in C.KEY_ITEMS:
                rec["unlocks"] = C.KEY_ITEMS[iid]
            catalog.append(rec)
        self.items = catalog
        item_ids = {i["id"] for i in catalog}

        placements = []
        seen = set()
        for e in self.events["item"]:
            loc = self.loc_of(e["map"])
            if loc is None or e["item"] == "ITEM_NONE":  # ITEM_NONE = hidden Game Corner coins
                continue
            iid = item_id(e["item"])
            key = (e["map"], iid, e["kind"], e.get("x"), e.get("y"), e["label"] if e["kind"] != "gift" else None)
            if key in seen:
                continue
            seen.add(key)
            rec = OrderedDict(item=iid, quantity=e["quantity"], method=e["kind"], location=loc, area=self.area_of(e["map"]))
            hint = text_hint(e.get("text"))
            if hint:
                rec["hint"] = hint
            if e["kind"] == "hidden":
                rec["requires"] = self.requires_for(e["map"])
                rec["coords"] = [e["x"], e["y"]]
            else:
                rec["requires"] = self.requires_for(e["map"])
            rec["source"] = {"decomp": e["label"]}
            placements.append(rec)
        # Thirsty girl on the Celadon roof: item handed out via VAR_0x8009
        blocks = self.d.script_blocks()
        for label, lines in blocks.items():
            for ln in lines:
                mm = re.match(r"setvar VAR_0x8009, (ITEM_\w+)", ln)
                if mm and label.startswith("CeladonCity_DepartmentStore_Roof_"):
                    drink = next((re.match(r"setvar VAR_0x8008, (ITEM_\w+)", x).group(1) for x in lines if x.startswith("setvar VAR_0x8008")), None)
                    placements.append(OrderedDict(item=item_id(mm.group(1)), quantity=1, method="gift", location="celadon_city",
                                                  area="celadon_city_department_store_roof",
                                                  hint=f"Give the thirsty girl a {titlecase(items_json[drink]['english'])}" if drink else None,
                                                  requires=self.requires_for("MAP_CELADON_CITY_DEPARTMENT_STORE_ROOF"),
                                                  source={"decomp": label}))
        # marts
        for mrt in self.events["mart"]:
            loc = self.loc_of(mrt["map"])
            if loc is None:
                continue
            for it in mrt["items"]:
                iid = item_id(it)
                key = (mrt["map"], iid, "mart")
                if key in seen:
                    continue
                seen.add(key)
                placements.append(OrderedDict(item=iid, quantity=None, method="mart", location=loc, area=self.area_of(mrt["map"]),
                                              price=items_json[it]["price"], requires=self.requires_for(mrt["map"]),
                                              source={"decomp": mrt["mart"]}))
        # game corner item prizes
        for pr in self.prizes:
            if pr["kind"] == "item":
                placements.append(OrderedDict(item=pr["item"], quantity=1, method="game_corner", location="celadon_city",
                                              area="celadon_city_game_corner_prize_room", coins=pr["coins"],
                                              requires=self.requires_for("MAP_CELADON_CITY_GAME_CORNER_PRIZE_ROOM", ["item:coin_case"]),
                                              source={"decomp": "data/maps/CeladonCity_GameCorner_PrizeRoom/scripts.inc"}))
        for pl in placements:
            if pl.get("hint") is None:
                pl.pop("hint", None)
            assert pl["item"] in item_ids, pl
        order = {l["id"]: i for i, l in enumerate(self.locations)}
        placements.sort(key=lambda r: (order[r["location"]], r["area"], r["method"], r["item"]))
        placements += self.pickup_placements(item_ids)
        self.placements = placements

    def pickup_placements(self, item_ids):
        """Items a party Pokémon with Pickup can find after any battle (sPickupItems).

        Not tied to a location, so location/area are null. Per battle, each Pickup
        holder with no held item has a 10% trigger chance; then the item is drawn by
        the cumulative table (Cmd_pickup in src/battle_script_commands.c). The loop only
        scans the first 15 entries, so the last entry takes whatever remains of 100.
        """
        text = self.d.read("src/battle_script_commands.c")
        body = re.search(r"sPickupItems\[\]\s*=\s*\{(.*?)\};", text, re.S).group(1)
        rows = [(m.group(1), int(m.group(2))) for m in re.finditer(r"\{\s*(ITEM_\w+)\s*,\s*(\d+)\s*\}", body)]
        trigger = int(re.search(r"ABILITY_PICKUP.*?Random\(\) % (\d+)", text, re.S).group(1))
        out, prev = [], 0
        for i, (const, cum) in enumerate(rows):
            chance = (100 - prev) if i == len(rows) - 1 else cum - prev
            prev = cum if i < len(rows) - 1 else prev
            iid = item_id(const)
            assert iid in item_ids, iid
            out.append(OrderedDict(item=iid, quantity=1, method="pickup", location=None, area=None,
                                   chance_percent=chance, trigger_percent=round(100 / trigger),
                                   requires=[], hint="Found by a party Pokémon with the Pickup ability after a battle",
                                   source={"decomp": "sPickupItems / Cmd_pickup in src/battle_script_commands.c",
                                           "other": "Bulbapedia TM010: FRLG obtainable only via Pickup"}))
        assert sum(r["chance_percent"] for r in out) == 100
        return out

    # -- tutors ---------------------------------------------------------------
    def build_tutors(self):
        _, tutor_moves = self.p.tutor()
        out = []
        for t in self.events["tutor"]:
            mv = const_to_id(t["tutor"], "MOVETUTOR_")
            out.append(OrderedDict(move=mv, one_time=True, location=self.loc_of(t["map"]), area=self.area_of(t["map"]),
                                   requires=self.requires_for(t["map"]),
                                   notes=C.TUTOR_NOTES.get(mv) or f"One-time tutor ({self.area_name(t['map'])}); teaches one Pokémon, once per save.",
                                   source={"decomp": t["label"]}))
        got = {t["move"] for t in out}
        missing = set(tutor_moves) - got
        if missing:
            raise SystemExit(f"tutor moves without a location: {missing}")
        out.sort(key=lambda t: tutor_moves.index(t["move"]))
        u = C.ULTIMATE_TUTOR
        for mv, who in u["moves"].items():
            out.append(OrderedDict(move=mv, one_time=False, location=u["location"], area=u["area"],
                                   requires=self.requires_for("MAP_TWO_ISLAND_CAPE_BRINK_HOUSE"), species=who,
                                   notes=u["notes"], source={"decomp": "src/party_menu.c", "other": "Bulbapedia: Cape Brink"}))
        self.tutors = out

    # -- trainers & bosses ----------------------------------------------------
    def build_trainers(self):
        raw = self.w.trainers(self.p.species_names(), self.p.level_up(), self.species_by_id)
        where = defaultdict(list)
        for e in self.events["trainer"]:
            if e["trainer"] in raw and e["map"] not in where[e["trainer"]]:
                where[e["trainer"]].append(e["map"])
        boss_consts = set()
        for b in C.BOSSES:
            tr = b[4]
            boss_consts |= set(tr.values()) if isinstance(tr, dict) else {tr}
        out = []
        order = {l["id"]: i for i, l in enumerate(self.locations)}
        for const, t in raw.items():
            maps_ = [m for m in where.get(const, []) if self.loc_of(m)]
            if not maps_:
                continue
            for mon in t["party"]:
                mon["nature"] = self.nature_ids[mon.pop("nature_index")]
            rec = OrderedDict(id=t["id"], name=t["name"], class_id=t["class"], class_name=t["class_name"])
            if t["class"] in ("rival_early", "rival_late", "champion"):
                rec["name"] = "Rival"
                rec["rom_name"] = t["name"]
            rec.update(location=self.loc_of(maps_[0]), area=self.area_of(maps_[0]), double_battle=t["double_battle"],
                       is_boss=const in boss_consts, items=t["items"], max_level=max(m["level"] for m in t["party"]),
                       party=t["party"])
            if len(maps_) > 1:
                rec["other_areas"] = [self.area_of(m) for m in maps_[1:]]
            out.append(rec)
        out.sort(key=lambda r: (order[r["location"]], r["area"], r["id"]))
        self.trainers = out
        self.trainer_by_const = {("TRAINER_" + r["id"].upper()): r for r in out}

    def build_bosses(self):
        bosses = []
        for bid, name, kind, loc, tr, extra in C.BOSSES:
            variants = []
            if isinstance(tr, dict):
                for starter, const in tr.items():
                    t = self.trainer_by_const.get(const)
                    if not t:
                        raise SystemExit(f"boss trainer {const} not found on any map")
                    variants.append(OrderedDict(player_starter=starter, trainer=t["id"], max_level=t["max_level"], party_size=len(t["party"])))
            else:
                t = self.trainer_by_const.get(tr)
                if not t:
                    raise SystemExit(f"boss trainer {tr} not found on any map")
                variants.append(OrderedDict(player_starter=None, trainer=t["id"], max_level=t["max_level"], party_size=len(t["party"])))
            t0 = self.trainer_by_const["TRAINER_" + variants[0]["trainer"].upper()]
            assert t0["location"] == loc, (bid, t0["location"], loc)
            rec = OrderedDict(id=bid, name=name, kind=kind, location=loc, area=t0["area"])
            for k in ("badge", "gym", "optional", "postgame", "rematch"):
                if k in extra:
                    rec[k] = extra[k]
            rec["level_cap"] = max(v["max_level"] for v in variants)
            rec["variants"] = variants
            bosses.append(rec)
        self.bosses = bosses

    def build_timeline(self):
        timeline = []
        boss_after = defaultdict(list)
        for b in self.bosses:
            boss_after[C.BOSS_AFTER.get(b["id"], b["location"])].append(b["id"])
        for l in self.locations:
            timeline.append({"type": "location", "id": l["id"]})
            for b in boss_after.pop(l["id"], []):
                timeline.append({"type": "boss", "id": b})
        assert not boss_after, boss_after
        for i, t in enumerate(timeline):
            t["order"] = (i + 1) * 10
        order = {(t["type"], t["id"]): t["order"] for t in timeline}
        for l in self.locations:
            l["order"] = order[("location", l["id"])]
        for b in self.bosses:
            b["order"] = order[("boss", b["id"])]
        self.timeline = timeline

    # -- obtainable species (for exclusives) ------------------------------------
    def obtainable(self):
        s = set()
        for t in self.wild:
            if t["map"] == "MAP_SIX_ISLAND_ALTERING_CAVE" and t is not next(x for x in self.wild if x["map"] == t["map"]):
                continue
            for m in t["methods"].values():
                s |= {x["species"] for x in m["slots"]}
        for g in self.events["givemon"] + self.events["egg"] + self.events["static"]:
            sp = g["species"]
            if sp.startswith("SPECIES_"):
                s.add(species_id(sp))
            elif not sp.startswith(("VAR_", "PLAYER_")):
                s.add(sp)
        s |= {"bulbasaur", "charmander", "squirtle", "hitmonlee", "hitmonchan"}
        s |= {p["species"] for p in self.w.prize_room() if p["kind"] == "pokemon"}
        for key, body in __import__("tgxdata.decomp", fromlist=["x"]).designated_entries(self.d.read("src/data/ingame_trades.h"), r"sInGameTrades\[\]\s*="):
            s.add(species_id(re.search(r"\.species\s*=\s*(SPECIES_\w+)", body).group(1)))
        return s

    def prepare(self):
        self.wild = self.w.wild_tables()
        self.events = self.w.script_events()
        self.nature_ids = [n["id"] for n in self.p.natures()]

    # -- write ------------------------------------------------------------------
    def write(self):
        g = self.game
        src = self.lock["pokefirered"]
        dump(self.out / "species.json", OrderedDict(**header(g, "species"), species=self.species))
        dump(self.out / "learnsets.json", OrderedDict(**header(g, "learnsets"), learnsets=self.learnsets))
        dump(self.out / "tutors.json", OrderedDict(**header(g, "tutors"), tutors=self.tutors))
        dump(self.out / "locations.json", OrderedDict(**header(g, "locations"), regions=[{"id": k, "name": v} for k, v in C.REGION_NAMES.items()],
                                                      locations=self.locations))
        dump(self.out / "encounters.json", OrderedDict(**header(g, "encounters"), encounters=self.encounters))
        dump(self.out / "special_encounters.json", OrderedDict(**header(g, "special_encounters"), special_encounters=self.special))
        dump(self.out / "items.json", OrderedDict(**header(g, "items"), items=self.items))
        dump(self.out / "item_locations.json", OrderedDict(**header(g, "item_locations"), item_locations=self.placements))
        dump(self.out / "trainers.json", OrderedDict(**header(g, "trainers"), trainers=self.trainers))
        dump(self.out / "bosses.json", OrderedDict(**header(g, "bosses"), bosses=self.bosses))
        c = self.d.consts()
        field_moves = OrderedDict()
        hm_for = {"cut": "hm01", "fly": "hm02", "surf": "hm03", "strength": "hm04", "flash": "hm05", "rock_smash": "hm06", "waterfall": "hm07"}
        for fm in ["flash", "cut", "fly", "strength", "surf", "rock_smash", "waterfall"]:
            badge = C.BADGES[c[f"FIELD_MOVE_{fm.upper()}"]]
            field_moves[fm] = {"requires": [f"item:{hm_for[fm]}", f"badge:{badge}"], "badge": badge, "hm": hm_for[fm]}
        game = OrderedDict(**header(g, "game"))
        game.update(
            id=g, name=self.title, generation=3, region="kanto", status=self.status,
            shared_data="shared/gen3", counterpart=COUNTERPART[g],
            starters=["bulbasaur", "charmander", "squirtle"],
            badges=[{"id": b, "num": i + 1, "name": b.capitalize() + " Badge", "leader": C.BADGE_LEADERS[i], "boss": next(x["id"] for x in self.bosses if x.get("badge") == b)}
                    for i, b in enumerate(C.BADGES)],
            field_moves=field_moves,
            story_flags=C.STORY_FLAGS,
            encounter_methods=[{"id": k, "requires": v} for k, v in C.METHOD_REQUIRES.items()],
            timeline=self.timeline,
            files={"species": "species.json", "learnsets": "learnsets.json", "tutors": "tutors.json", "locations": "locations.json",
                   "encounters": "encounters.json", "special_encounters": "special_encounters.json", "items": "items.json",
                   "item_locations": "item_locations.json", "trainers": "trainers.json", "bosses": "bosses.json",
                   "sprites": "sprites/"},
            counts={"species": len(self.species), "locations": len(self.locations), "encounter_tables": len(self.encounters),
                    "special_encounters": len(self.special), "items": len(self.items), "item_locations": len(self.placements),
                    "trainers": len(self.trainers), "bosses": len(self.bosses), "tutors": len(self.tutors)},
            sources=[
                {"id": "pokefirered", "url": src["url"], "commit": src["commit"], "role": "authoritative for all numeric data, scripts, sprites"},
                {"id": "bulbapedia", "url": "https://bulbapedia.bulbagarden.net/", "role": "human context only: tutor/gift descriptions, progression gates (tools/data/tgxdata/curated.py)"},
            ],
        )
        dump(self.out / "game.json", game)


def main():
    root, lock = decomp_root()
    # Only this script's games, shared/gen3 and shared/gen2: other builders (build_platinum.py) own their folders.
    from tgxdata.hoenn_build import GAMES as HOENN_GAMES
    from tgxdata.gen2_build import GAMES as GEN2_GAMES
    from tgxdata.hack_build import HACKS
    hack_games = [g for gid, cfg in HACKS.items() for g in (gid, *cfg["variants"])]
    for d in [OUT / "games" / g for g in (*GAMES, *HOENN_GAMES, *GEN2_GAMES, *hack_games)] + [OUT / "shared" / "gen3", OUT / "shared" / "gen2"]:
        if d.exists():
            shutil.rmtree(d)
    p_lg = PokemonData(Decomp(root, "LEAFGREEN"))
    p_fr = PokemonData(Decomp(root, "FIRERED"))
    assert p_lg.moves() == p_fr.moves() and p_lg.machines() == p_fr.machines(), "shared gen3 data differs between versions"
    shared = build_shared(p_lg, lock)
    builds = {g: GameBuild(g, root, lock, shared) for g in GAMES}
    for b in builds.values():
        b.prepare()
        b.build_locations()
    obtain = {g: b.obtainable() for g, b in builds.items()}
    for g, b in builds.items():
        b.build_species(obtain)
        b.build_learnsets()
        b.build_encounters()
        b.build_special()
        b.build_items()
        b.build_tutors()
        b.build_trainers()
        b.build_bosses()
        b.build_timeline()
        b.write()
        print(f"{g}: " + ", ".join(f"{k}={v}" for k, v in json.loads((b.out / 'game.json').read_text())["counts"].items()))
        for w in b.warnings:
            print("  warning:", w)
    build_competitive_sets(lock, shared, builds["leafgreen"])
    build_hoenn(sys.modules[__name__], lock, shared["moves"], p_lg.machines())
    build_gen2(sys.modules[__name__], lock)
    hacks = build_hacks(sys.modules[__name__], lock)  # whole games first; overlay_hacks turns them into patches
    before, after = dedupe_sprites(OUT, dump)
    print(f"sprites: {before} files across games -> {after} in the shared stores ({SPRITE_STORE}, shared/gen2/sprites)")
    overlay_hacks(sys.modules[__name__], hacks)


def build_competitive_sets(lock, shared, ref):
    """data/shared/gen3/sets.json: Smogon's ADV sets keyed by our species, move, item and ability ids."""
    src = lock["smogon_sets"]
    path = CACHE / "smogon" / f"gen3-{src['commit']}.json"
    if not path.exists():
        sys.exit(f"missing {path}; run tools/data/fetch.py first")
    raw = json.loads(path.read_text(encoding="utf-8"))
    natures = json.loads((OUT / "shared" / "gen3" / "natures.json").read_text(encoding="utf-8"))["natures"]
    sets, warnings = build_sets(raw, ref.species, shared["moves"], shared["abilities"], ref.items, natures)
    dump(OUT / "shared" / "gen3" / "sets.json", OrderedDict(
        **header(None, "sets"),
        source={"name": "Smogon ADV sets via pkmn/smogon", "url": src["url"], "commit": src["commit"],
                "path": src["path"], "license": src["license"]},
        notes="Competitive sets, not in-game advice: treat them as a strong signal. moves[] is one list per slot; "
              "more than one id is a choice. hidden_power_<type> is Hidden Power of that type.",
        species=sets))
    print(f"sets: {len(sets)} species, {sum(len(v) for v in sets.values())} sets")
    for w in warnings:
        print("  warning:", w)


if __name__ == "__main__":
    main()
