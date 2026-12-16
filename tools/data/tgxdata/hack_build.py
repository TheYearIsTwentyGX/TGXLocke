"""Builds the Emerald ROM hacks (Emerald Imperium, Inclement Emerald) as overlays on Emerald.

A hack is first built as a whole game, exactly as ``hoenn_build.HoennGameBuild`` builds
Emerald: the maps, wild tables and map scripts come from the hack's own tree through the
Hoenn readers, and everything the expansion changed (species, moves, abilities, items,
learnsets, trainers, type chart) comes from ``tgxdata/expansion.py``. The curated Emerald
progression (locations, gates, bosses, timeline) is reused, with each hack's differences in
``HACKS`` below.

``overlay()`` then turns the whole game into what ships: a ``game.json`` merge patch over
Emerald's and one patch file per changed file (docs/multi-gen.md). A file whose records
mostly changed is a ``replace``; one that changed a little is ``remove`` + ``upsert``. Each
patch is checked by applying it with ``tgxdata/overlay.py`` and comparing with the whole file.

Difficulty and level-cap modes that change trainers are separate game ids whose base is the
hack, with ``trainers`` and ``bosses`` patches only.
"""

import json
import re
import shutil
from collections import OrderedDict, defaultdict
from pathlib import Path

from . import hoenn_curated as C
from . import overlay as O
from .decomp import titlecase
from .expansion import BATTLE_ONLY, REGION_WORD, ExpansionSource, lower_id, machine_order
from .hoenn import HoennDecomp, HoennWorld
from .hoenn_build import HoennGameBuild, _aggregate, pick
from .pokemon import item_id, species_id
from .world import default_moves, map_id

# --------------------------------------------------------------------------- per-hack facts

GEN6_MECHANICS = OrderedDict(category_split="per_move", type_chart="gen6_plus", damage_formula="gen6_plus", crit_multiplier=1.5)

# Imperium: src/caps.c sLevelCapFlagMap. The cap is the first entry whose flag is unset; each flag
# is set at a point of the timeline: after a boss, or after a location.
IMPERIUM_CAPS = [
    (("boss", "roxanne"), 15, "FLAG_BADGE01_GET"),
    (("boss", "rival_rustboro"), 20, "FLAG_DEFEATED_RIVAL_RUSTBORO"),
    (("boss", "brawly"), 25, "FLAG_BADGE02_GET"),
    (("boss", "grunts_oceanic_museum"), 30, "FLAG_HIDE_ROUTE_110_TEAM_AQUA"),
    (("boss", "rival_route_110"), 32, "FLAG_RIVAL_110"),
    (("boss", "wattson"), 34, "FLAG_BADGE03_GET"),
    (("boss", "maxie_mt_chimney"), 44, "FLAG_DEFEATED_EVIL_TEAM_MT_CHIMNEY"),
    (("boss", "flannery"), 47, "FLAG_BADGE04_GET"),
    (("location", "lavaridge_town"), 56, "FLAG_BEAT_TRICK_HOUSE_3"),
    (("boss", "norman"), 59, "FLAG_BADGE05_GET"),
    (("boss", "rival_route_119"), 64, "FLAG_RECEIVED_HM_FLY"),
    (("boss", "winona"), 68, "FLAG_BADGE06_GET"),
    (("boss", "dawn_lilycove"), 71, "FLAG_DAWN_LILYCOVE"),
    (("boss", "archie_aqua_hideout"), 74, "FLAG_TEAM_AQUA_ESCAPED_IN_SUBMARINE"),
    (("boss", "tate_and_liza"), 76, "FLAG_BADGE07_GET"),
    (("boss", "archie_seafloor_cavern"), 80, "FLAG_KYOGRE_ESCAPED_SEAFLOOR_CAVERN"),
    (("boss", "juan"), 82, "FLAG_BADGE08_GET"),
    (("boss", "wally_victory_road"), 84, "FLAG_DEFEATED_WALLY_VICTORY_ROAD"),
    (("boss", "champion"), 85, "FLAG_IS_CHAMPION"),
]

# Inclement: GetLevelCap (src/pokemon.c) indexes a table by the number of badges (9 after the
# Hall of Fame); 101 means no cap. The player picks the table in the options.
_INCLEMENT_GYMS = ["roxanne", "brawly", "wattson", "flannery", "norman", "winona", "tate_and_liza", "juan", "champion"]
INCLEMENT_TABLES = {
    "more": [16, 25, 38, 50, 54, 70, 85, 92, 95, 101],
    "strict": [14, 20, 30, 40, 45, 55, 60, 70, 80, 101],
    "standard": [16, 25, 38, 50, 101, 101, 101, 101, 101, 101],
}


def inclement_caps(table):
    t = INCLEMENT_TABLES[table]
    return [(("boss", b), t[i], f"{i} badges") for i, b in enumerate(_INCLEMENT_GYMS)]


HACKS = OrderedDict()
HACKS["emerald_imperium"] = dict(
    lock="emerald_imperium", flavor="modern", name="Pokémon Emerald Imperium",
    version="release branch", url="https://github.com/iriv24/pokeemerald-expansion",
    credits="Emerald Imperium by iriv24, built on rh-hideout's pokeemerald-expansion and pret's pokeemerald.",
    starter_map="MAP_NEW_BIRCHS_LAB",
    caps=IMPERIUM_CAPS, level_rule="imperium",
    variants={"emerald_imperium_easy": dict(name="Pokémon Emerald Imperium (Easy)", easy=True,
                                            note="Easy mode: boss trainers' Pokémon are 2 levels lower (CreateNPCTrainerPartyFromTrainer).")},
    nzsav=None,
)
HACKS["inclement_emerald"] = dict(
    lock="inclement_emerald", flavor="legacy", name="Pokémon Inclement Emerald",
    version="1.13", url="https://github.com/BuffelSaft/pokeemerald",
    credits="Inclement Emerald by BuffelSaft, built on the 2021 pokeemerald battle_engine and pokemon_expansion branches.",
    starter_map="MAP_ROUTE101",
    caps=inclement_caps("more"), level_rule="inclement",
    variants={"inclement_emerald_strict": dict(name="Pokémon Inclement Emerald (Strict caps)", caps=inclement_caps("strict"),
                                               note="Strict level caps (GetLevelCap levelCapsStrict); boss levels follow the caps.")},
    nzsav="incem",
)
# Closed source: built by tgxdata/runbun_build.py from the hack's published data files and documents.
HACKS["run_and_bun"] = dict(
    lock="run_and_bun", flavor="legacy", name="Pokémon Run & Bun", version="1.07",
    url="https://drive.google.com/drive/folders/1M-PdZrACBkGPpceTanCq_ltbGNT24lR8",  # sources.lock.json run_and_bun.docs.folder
    credits="Run & Bun by dekzeh, built on rh-hideout's pokeemerald-expansion and pret's pokeemerald.",
    starter_map="MAP_ROUTE101", caps=None, level_rule="runbun", variants={}, nzsav="emrunbun", builder="runbun",
)

# Maps whose MAPSEC the hack added, placed into the curated Emerald progression:
# (location id, name, [MAPSEC_* or MAP_*], region, requires, kind, after location id)
NEW_LOCATIONS = {
    "emerald_imperium": [
        ("new_birchs_lab", "Birch's new lab", ["MAP_NEW_BIRCHS_LAB"], "hoenn", [], "town", None),
        ("trick_house", "Trick House", ["MAPSEC_TRICK_HOUSE"], "hoenn", ["badge:stone"], "town", "route_110"),
        ("hot_house", "Hot House", ["MAPSEC_HOT_HOUSE"], "hoenn", ["badge:stone"], "town", "route_110"),
        ("rocky_slab", "Rocky Slab", ["MAPSEC_ROCKY_SLAB"], "hoenn", ["flag:champion"], "cave", None),
        ("grassy_slab", "Grassy Slab", ["MAPSEC_GRASSY_SLAB"], "hoenn", ["flag:champion"], "cave", None),
        ("floating_slab", "Floating Slab", ["MAPSEC_FLOATING_SLAB"], "hoenn", ["flag:champion"], "cave", None),
    ],
    "inclement_emerald": [
        ("seaspray_cave", "Seaspray Cave", ["MAPSEC_SEASPRAY_CAVE"], "hoenn", [], "cave", "petalburg_woods"),
        ("dewford_meadow", "Dewford Meadow", ["MAPSEC_DEWFORD_MEADOW"], "hoenn", ["badge:stone"], "route", "dewford_town"),
        ("dewford_manor", "Dewford Manor", ["MAPSEC_DEWFORD_MANOR"], "hoenn", ["badge:stone"], "town", "dewford_meadow"),
        ("verdanturf_meadow", "Verdanturf Glade", ["MAPSEC_VERDANTURF_MEADOW"], "hoenn", ["badge:stone"], "route", "verdanturf_town"),
        ("sandstrewn_ruins", "Sandstrewn Ruins", ["MAPSEC_SANDSTREWN_RUINS"], "hoenn", ["badge:dynamo", "item:go_goggles"], "cave", "route_111"),
        ("ember_path", "Ember Path", ["MAPSEC_EMBER_PATH"], "hoenn", ["badge:heat"], "cave", "jagged_pass"),
        ("ashen_woods", "Ashen Woods", ["MAPSEC_ASHEN_WOODS"], "hoenn", ["badge:heat"], "forest", "ember_path"),
    ],
}


def _hack_of(game):
    for h, cfg in HACKS.items():
        if game == h or game in cfg["variants"]:
            return h
    raise KeyError(game)


# --------------------------------------------------------------------------- readers

class ExpansionDecomp(HoennDecomp):
    """pokeemerald's file layout (maps, scripts, wild json) in a hack's tree, with the hack's constants."""

    def __init__(self, root, src: ExpansionSource):
        self.root = Path(root)
        self.version = "EMERALD"
        self.flavor = "emerald"
        self.wild_suffix = None
        self.defines = {"EMERALD"}
        self._consts = dict(src.c.values)
        self._cache = {}
        self.src = src


class ExpansionWorld(HoennWorld):
    def __init__(self, d: ExpansionDecomp, items_json):
        self.d = d
        self.flavor = "emerald"
        self.c = d.consts()
        self.maps = d.maps()
        self.items_json = items_json

    def wild_tables(self):
        tables = super().wild_tables()
        data = self.d.json("src/data/wild_encounters.json")
        group = data["wild_encounter_groups"][0]
        fields = {f["type"]: f for f in group["fields"]}
        if "honey_mons" not in fields:
            return tables
        rates = fields["honey_mons"]["encounter_rates"]
        for t, enc in zip(tables, group["encounters"]):
            if "honey_mons" in enc:
                t["methods"]["honey"] = {"encounter_rate": enc["honey_mons"].get("encounter_rate"),
                                         "slots": [dict(slot=i, species=species_id(m["species"]), min_level=m["min_level"],
                                                        max_level=m["max_level"], rate=rates[i]) for i, m in enumerate(enc["honey_mons"]["mons"])]}
        return tables

    def script_events(self):
        ev = super().script_events()
        blocks = self.d.script_blocks()
        extra = []
        for e in ev["trainer"]:
            if e["command"] in ("trainerbattle_two_trainers",):
                for line in blocks.get(e["label"], []):
                    toks = re.split(r"[\s,]+", line.strip())
                    if toks[0] == e["command"] and e["trainer"] in toks:
                        for a in toks[1:]:
                            if a.startswith("TRAINER_") and a != e["trainer"]:
                                extra.append({**e, "trainer": a, "partner_of": e["trainer"]})
        # multi_2_vs_2 A, textA, B, textB, ALLY, backpic: the player and an ally against A and B together.
        for const, labs in self.map_labels().items():
            for l in labs:
                for line in blocks.get(l, []):
                    toks = re.split(r"[\s,]+", line.strip())
                    if toks[0] == "multi_2_vs_2" and len(toks) >= 6:
                        rec = {"map": const, "label": l, "command": "multi_2_vs_2", "ally": toks[5]}
                        extra += [{**rec, "trainer": toks[1]}, {**rec, "trainer": toks[3], "partner_of": toks[1]}]
        ev["trainer"] += extra
        return ev

    def feebas(self):
        try:
            return super().feebas()
        except (AttributeError, ValueError):
            return None

    def roamer(self):
        try:
            return super().roamer()
        except (AttributeError, ValueError):
            return {"species": [], "level": None, "maps": []}

    def trades_raw(self):
        """sIngameTrades, read through the preprocessor (field order and spellings vary by expansion version)."""
        src = self.d.src
        rel = "src/trade.c" if "sIngameTrades" in src.tu("src/trade.c") else None
        if rel is None:
            return []
        out = []
        raw = src.table(rel, "sIngameTrades")
        for k, f in raw.items():
            if not isinstance(f, dict):
                continue
            key = k.ident() if k.ident() and k.ident().startswith("INGAME_TRADE_") else \
                src.c.reverse("INGAME_TRADE_").get(src.c.try_eval(k), f"INGAME_TRADE_{len(out)}")
            ivs = [src.num(x) for x in f.get("ivs") or []]
            held = src.name(f.get("heldItem"), "ITEM_")
            nick = f.get("nickname")
            ot = f.get("otName")
            out.append({"key": key, "species": src.species_id(src.name(f["species"], "SPECIES_")),
                        "requested": src.species_id(src.name(f["requestedSpecies"], "SPECIES_")),
                        "nickname": nick.string() if nick is not None else "", "ot_name": ot.string() if ot is not None else "",
                        "ot_id": src.num(f.get("otId")), "held_item": None if not held or held == "ITEM_NONE" else src.item_id(held),
                        "ivs": ivs, "ability_num": src.num(f.get("abilityNum")), "personality": src.num(f.get("personality"))})
        return out


# --------------------------------------------------------------------------- the build

class HackBuild(HoennGameBuild):
    """One hack as a whole game. `self.game` stays "emerald" for the curated tables; the output id is `self.gid`."""

    def __init__(self, B, gid, lock, root):
        self.B = B
        self.gid = gid
        self.cfg = HACKS[gid]
        self.game = "emerald"
        self.lock_key = self.cfg["lock"]
        self.title = self.cfg["name"]
        self.status = "complete"
        self.lock = lock
        self.src = ExpansionSource(root, self.cfg["flavor"])
        self.d = ExpansionDecomp(root, self.src)
        self.items_raw = self.src.items()
        self.w = ExpansionWorld(self.d, None)
        self.out = B.OUT / "games" / gid
        self.warnings = []
        self.legendary = set()

    # -- prepare ---------------------------------------------------------------
    def prepare(self):
        s = self.src
        # Every spelling of an item resolves to one pseudo constant whose lowercase is the item id,
        # so the Hoenn readers' item_id() gives the hack's ids (ITEM_TM_FOCUS_PUNCH -> ITEM_TM01).
        canon = OrderedDict()
        for const, it in self.items_raw.items():
            if it["itemId"] == const:
                canon[const] = it
        self.item_alias = {const: "ITEM_" + s.item_id(it["itemId"]).upper() for const, it in self.items_raw.items()}
        self.w.items_json = {self.item_alias[c]: it for c, it in canon.items()}
        self.wild = [t for t in self.w.wild_tables() if t["map"] not in C.UNUSED_MAPS["emerald"]]
        self.events = self.w.script_events()
        canon = lambda sid: s.species_id(s.canon("SPECIES_" + sid.upper()))  # noqa: E731
        for t in self.wild:
            for m in t["methods"].values():
                for x in m["slots"]:
                    x["species"] = canon(x["species"])
        for k in ("static", "static_event", "givemon", "egg"):
            for e in self.events[k]:
                sp = e["species"]
                if sp.startswith("SPECIES_"):
                    e["species"] = s.canon(sp)
                elif not sp.startswith("VAR_"):
                    e["species"] = canon(sp)
        alias = self.item_alias
        for e in self.events["item"]:
            e["item"] = alias.get(e["item"], e["item"])
        for m in self.events["mart"]:
            m["items"] = [alias.get(x, x) for x in m["items"]]
        natures = json.loads((self.B.OUT / "shared" / "gen3" / "natures.json").read_text(encoding="utf-8"))["natures"]
        self.nature_ids = [n["id"] for n in natures]
        self.starter_consts = s.starters()
        self.machines = [(item, mv) for item, mv, _ in s.tmhm()]

    # -- locations ---------------------------------------------------------------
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
        wild_maps = {t["map"] for t in self.wild}
        unused = C.UNUSED_MAPS["emerald"]
        area_req = C.AREA_REQUIRES["emerald"]
        specs = [(lid, name, entries, region, req, kind, extra) for lid, name, entries, region, req, kind, extra in C.LOCATIONS
                 if not extra.get("games") or "emerald" in extra["games"]]
        new = NEW_LOCATIONS.get(self.gid, [])
        # Map-level entries of new locations claim their maps before the curated MAPSEC lists do.
        for lid, name, entries, region, req, kind, after in new:
            spec = (lid, name, entries, region, req, kind, {"new": True})
            if after is None:
                specs.insert(0 if entries[0].startswith("MAP_") else len(specs), spec)
            else:
                i = next(n for n, s in enumerate(specs) if s[0] == after)
                specs.insert(i + 1, spec)
        claimed = {e for _, _, entries, *_ in new for e in entries if e.startswith("MAP_")}
        self.map_to_loc, assigned, locs = {}, set(), []
        for lid, name, entries, region, req, kind, extra in specs:
            areas = []
            for entry in entries:
                consts = ([entry] if entry in maps else []) if entry.startswith("MAP_") else \
                    sorted(by_mapsec.get(entry, []), key=lambda c: map_order[maps[c]["name"]])
                for const in consts:
                    if const in assigned or const in unused or (const in claimed and not extra.get("new")):
                        continue
                    assigned.add(const)
                    self.map_to_loc[const] = lid
                    a = OrderedDict(id=map_id(const), name=C.AREA_NAMES_BY_GAME.get("emerald", {}).get(const) or C.AREA_NAMES.get(const)
                                    or self.nice(_camel(maps[const]["name"])), map=const, has_wild_encounters=const in wild_maps)
                    if area_req.get(const):
                        a["requires"] = area_req[const]
                    if const in C.AREA_NOTES:
                        a["notes"] = C.AREA_NOTES[const]
                    areas.append(a)
            if not areas:
                self.warnings.append(f"location {lid} has no maps in this hack; left out")
                continue
            postgame = region == "event" or lid in C.POSTGAME_LOCATIONS or "flag:champion" in req
            locs.append(OrderedDict(id=lid, name=name, region=region, kind=kind, requires=list(req), postgame=postgame,
                                    encounter_areas=[a["id"] for a in areas if a["has_wild_encounters"]], areas=areas))
        leftover = sorted(c for c, m in maps.items() if c not in assigned and c not in unused and m["region_map_section"] not in C.EXCLUDED_MAPSECS)
        if leftover:
            raise SystemExit(f"{self.gid}: maps not assigned to a location: {leftover}")
        self.locations = locs
        self.loc_by_id = {l["id"]: l for l in locs}
        self.loc_order = {l["id"]: i for i, l in enumerate(locs)}

    # -- encounters ---------------------------------------------------------------
    METHODS = ("land", "surf", "rock_smash", "old_rod", "good_rod", "super_rod", "honey")
    METHOD_REQUIRES = {**C.METHOD_REQUIRES, "honey": ["item:honey"]}

    def build_encounters(self):
        seen = defaultdict(int)
        out = []
        underwater = {l["id"] for l in self.locations if l["id"].endswith("_underwater")}
        feebas = self.w.feebas()
        for t in self.wild:
            const = t["map"]
            seen[const] += 1
            n = seen[const]
            loc = self.loc_of(const)
            if loc is None:
                raise SystemExit(f"{self.gid}: wild table on unassigned map {const}")
            entry = OrderedDict(area=self.area_of(const), location=loc, variant="default", requires=[])
            if n > 1:
                entry["variant"] = f"mystery_gift_{n}" if const == "MAP_ALTERING_CAVE" else f"table_{n}"
                entry["requires"] = ["flag:event"] if const == "MAP_ALTERING_CAVE" else []
                if const == "MAP_ALTERING_CAVE":
                    entry["notes"] = "Only after a Mystery Gift Altering Cave event changes the cave's species set."
            methods = []
            for key in self.METHODS:
                if key not in t["methods"]:
                    continue
                m = t["methods"][key]
                req = list(self.METHOD_REQUIRES[key])
                rec = OrderedDict(method=key)
                if key == "surf" and loc in underwater:
                    req.append("field_move:dive")
                    rec["notes"] = "Underwater: the seaweed encounters while diving."
                if key == "land":
                    req += C.LAND_REQUIRES.get(const, [])
                    if const in C.LAND_NOTES:
                        rec["notes"] = C.LAND_NOTES[const]
                if key == "honey":
                    rec["notes"] = "Spread Honey in the grass (ItemUseOutOfBattle_Honey, HoneyWildEncounter)."
                slots = [x for x in m["slots"] if x["species"] in self.dex_ids]
                if not slots:
                    continue
                rec.update(requires=req, encounter_rate=m["encounter_rate"], species=_aggregate(slots), slots=slots)
                methods.append(rec)
            entry["methods"] = methods
            out.append(entry)
            if const == "MAP_ROUTE119" and n == 1 and feebas:
                out.append(self.feebas_table(const, loc))
        self.encounters = out

    # -- species ---------------------------------------------------------------
    def select_species(self):
        """Species constants in the dex: every base species, forms that differ in battle, and any form the data uses."""
        s = self.src
        table = s.species_table()
        names = s.species_names()
        natdex = s.natdex()
        forms = s.form_tables()
        base_of = {}
        for base, members in forms.items():
            for m in members:
                if m:
                    base_of.setdefault(m, members[0] or base)
        sprites = s.sprite_sources()
        keep = []
        recs = {}

        def battle_fields(c):
            r = s.base_record(c)
            return r["types"], r["base_stats"], r["abilities"]

        for const in table:
            if natdex.get(const, 0) <= 0 or const not in sprites:
                continue
            nm = names.get(const)
            if not nm or nm.strip("?") == "":
                continue
            if BATTLE_ONLY.search(const[len("SPECIES_"):]):
                continue  # also a hack's own Megas, which no form table lists (Inclement's Mega Butterfree)
            base = base_of.get(const, const)
            if base != const:
                if s.species_flags(const):
                    continue
                if base in table and battle_fields(const) == battle_fields(base):
                    continue
            keep.append(const)
        used = set()
        for t in self.wild:
            for m in t["methods"].values():
                used |= {"SPECIES_" + x["species"].upper() for x in m["slots"]}
        for k in ("static", "static_event", "givemon", "egg"):
            for e in self.events[k]:
                sp = e["species"]
                if not sp.startswith("VAR_"):
                    used.add(sp if sp.startswith("SPECIES_") else "SPECIES_" + sp.upper())
        used |= set(self.starter_consts)
        for party in self.src.parties().values():
            for mon in party:
                if isinstance(mon, dict) and mon.get("species") is not None:
                    n = s.name(mon["species"], "SPECIES_")
                    if n:
                        used.add(n)
        evos = s.evolutions()
        sel = set(keep) | {u for u in used if u in table and u in sprites}
        changed = True
        while changed:  # evolution targets of anything kept (Galarian Linoone -> Obstagoon, etc.)
            changed = False
            for c in list(sel):
                for e in evos.get(c, []):
                    t = "SPECIES_" + e["to"].upper()
                    if t in table and t in sprites and t not in sel:
                        sel.add(t)
                        changed = True
        order = {c: i for i, c in enumerate(table)}
        self.species_consts = sorted(sel, key=lambda c: (natdex.get(c, 0), order[c]))
        self.dex_ids = {s.species_id(c) for c in sel}
        self.base_of = base_of
        missing = sorted(u for u in used if u not in sel and u not in ("SPECIES_NONE",))
        if missing:
            self.warnings.append(f"species the data uses but the hack has no data or sprite for: {missing[:12]}")

    def species_name(self, const, names):
        nm = names.get(const) or titlecase(const[len("SPECIES_"):].replace("_", " "))
        nm = titlecase(nm) if nm.isupper() else nm
        base = self.base_of.get(const, const)
        if base != const:
            suffix = const[len(base):].strip("_") if const.startswith(base) else const[len("SPECIES_"):]
            words = suffix.split("_")
            label = " ".join(REGION_WORD.get(w, w.capitalize()) for w in words)
            nm = f"{nm} ({label})"
        return nm

    def obtainable(self):
        s = set()
        for t in self.wild:
            if t["map"] == "MAP_ALTERING_CAVE" and t is not next(x for x in self.wild if x["map"] == t["map"]):
                continue
            for m in t["methods"].values():
                s |= {x["species"] for x in m["slots"]}
        for g in self.events["givemon"] + self.events["egg"] + self.events["static"]:
            sp = g["species"]
            if sp.startswith("VAR_"):
                continue
            s.add(species_id(sp) if sp.startswith("SPECIES_") else sp)
        s |= {self.src.species_id(c) for c in self.starter_consts}
        s |= {t["species"] for t in self.w.trades_raw()}
        return s

    def build_species(self, obtain):
        s = self.src
        self.select_species()
        names = s.species_names()
        natdex = s.natdex()
        evos = s.evolutions()
        ids = {c: s.species_id(c) for c in self.species_consts}
        present = set(ids.values())
        table = s.species_table()
        out = []
        for c in self.species_consts:
            rec = OrderedDict(id=ids[c], dex=natdex.get(c, 0), name=self.species_name(c, names))
            rec.update(s.base_record(c))
            evs = []
            for e in evos.get(c, []):
                if e["to"] in present:
                    evs.append(e)
            rec["evolutions"] = evs
            f = table[c]
            flags = f.get("flags")
            if any(s.num(f.get(k)) == 1 for k in ("isLegendary", "isMythical", "isUltraBeast")) or \
                    (flags is not None and "F_ULTRA_BEAST" in getattr(flags, "toks", [])):
                rec["legendary"] = True
            out.append(rec)
        by_id = {r["id"]: r for r in out}
        prev = {}
        for r in out:
            for e in r["evolutions"]:
                prev.setdefault(e["to"], r["id"])

        def root(sid):
            seen = set()
            while sid in prev and sid not in seen:
                seen.add(sid)
                sid = prev[sid]
            return sid

        mine = {root(x) for x in obtain if x in by_id}
        sprites = s.write_sprites(self.species_consts, self.out / "sprites", ids)
        for r in out:
            r["evolves_from"] = prev.get(r["id"])
            r["family"] = root(r["id"])
            r["version_exclusive"] = None
            r["obtainable"] = r["family"] in mine
            base = self.base_of.get("SPECIES_" + r["id"].upper(), "SPECIES_" + r["id"].upper())
            r["pokemondb_url"] = f"https://pokemondb.net/pokedex/{self.B.pokemondb_slug(s.species_id(base))}"
            r["sprites"] = {k: f"games/{self.gid}/sprites/{v}" for k, v in sprites[r["id"]].items()}
            if r.pop("legendary", False):
                self.legendary.add(r["id"])
        self.species = out
        self.species_by_id = by_id

    # -- learnsets ---------------------------------------------------------------
    def build_learnsets(self):
        s = self.src
        raw = s.learnsets(self.species_consts)
        moves = {m["id"] for m in self.moves}
        by_id = {s.species_id(c): v for c, v in raw.items()}
        out = OrderedDict()
        for sp in self.species:
            sid = sp["id"]
            r = by_id[sid]
            chain, x = [sid], sid
            while self.species_by_id[x]["evolves_from"]:
                x = self.species_by_id[x]["evolves_from"]
                chain.append(x)
            egg_src = next((c for c in reversed(chain) if by_id.get(c, {}).get("egg")), None)
            rec = OrderedDict(level_up=[[l, m] for l, m in r["level_up"] if m in moves],
                              machines=r["machines"], tutor=[m for m in r["tutor"] if m in moves],
                              egg=[m for m in by_id[egg_src]["egg"] if m in moves] if egg_src else [])
            if egg_src and egg_src != sid:
                rec["egg_moves_from"] = egg_src
            out[sid] = rec
        self.learnsets = out

    # -- shared files ---------------------------------------------------------------
    def build_shared(self):
        s = self.src
        self.moves = s.moves()
        self.abilities = s.abilities()
        types, chart = s.type_chart()
        gen3 = {"normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel"}
        self.types = [OrderedDict(id=lower_id(c, "TYPE_"), name=n, num=s.c.values[c],
                                  category="physical" if lower_id(c, "TYPE_") in gen3 else "special") for c, n in types]
        self.chart = chart
        self.machine_list = [OrderedDict(item=i, kind=i[:2], number=int(i[2:]), move=m) for i, m in self.machines]

    # -- special encounters ---------------------------------------------------------------
    def build_special(self):
        out = []
        s = self.src
        starters = [s.species_id(c) for c in self.starter_consts]
        smap = self.cfg["starter_map"]
        out.append(OrderedDict(id="starter", type="starter", name="Starter Pokémon", location=self.loc_of(smap), area=self.area_of(smap),
                               species_options=starters, level=5, choice_group="starter", requires=[],
                               notes=f"Chosen at the start of the game: {', '.join(self.species_by_id[x]['name'] for x in starters)}.",
                               source={"decomp": "src/starter_choose.c"}))
        blocks = self.d.script_blocks()
        team = C.TEAM["emerald"]

        def level_of(ev):
            if isinstance(ev.get("level"), int):
                return ev["level"], None
            body = " ".join(" ".join(blocks.get(l, [])) for l in self.d.reachable(ev["label"]))
            if "GetStaticEncounterLevel" in body:
                return None, "Its level is your party's highest level minus 3 (GetStaticEncounterLevel)."
            if "GetHighestLevelInPlayerParty" in body:
                return None, "Its level is your party's highest level (GetHighestLevelInPlayerParty)."
            return None, "Its level is set by the script."

        used_ids = {"starter"}

        def uid(base):
            i, x = 1, base
            while x in used_ids:
                i += 1
                x = f"{base}_{i}"
            used_ids.add(x)
            return x

        for ev in self.events["givemon"] + self.events["egg"]:
            sp = ev["species"]
            if sp.startswith("VAR_") or ev["map"] == smap:
                if ev["map"] != smap:
                    self.warnings.append(f"gift with a species from a variable ({ev['label']}): left out")
                continue
            sp = species_id(sp) if sp.startswith("SPECIES_") else sp
            if sp not in self.species_by_id or self.loc_of(ev["map"]) is None:
                continue
            cur = next((c for c in C.GIFTS if c["map"] == ev["map"] and c["species"] == sp), None)
            lvl, lnote = level_of(ev)
            if cur:
                rec = OrderedDict(id=uid(cur["id"]), type=cur["type"], name=cur["name"], location=self.loc_of(ev["map"]),
                                  area=self.area_of(ev["map"]), species=sp, level=lvl if lvl is not None else cur.get("level"))
                if "choice_group" in cur:
                    rec["choice_group"] = cur["choice_group"]
                if "obtained_at" in cur:
                    rec["obtained_at"] = pick(cur["obtained_at"], "emerald")
                rec["requires"] = self.requires_for(ev["map"], cur.get("requires", []))
                rec["notes"] = pick(cur["notes"], "emerald").replace("{team}", team)
            else:
                kind = "egg" if ev in self.events["egg"] else "gift"
                rec = OrderedDict(id=uid(f"{sp}_{kind}"), type=kind, name=f"{self.species_by_id[sp]['name']} ({kind})",
                                  location=self.loc_of(ev["map"]), area=self.area_of(ev["map"]), species=sp, level=lvl,
                                  requires=self.requires_for(ev["map"]),
                                  notes=f"Given in {self.area_name(ev['map'])}." + (f" {lnote}" if lnote else ""))
            rec["source"] = {"decomp": ev["label"]}
            out.append(rec)
        seen = set()
        statics = sorted(self.events["static"] + self.events["static_event"], key=lambda e: (self.loc_order.get(self.loc_of(e["map"]), 999), e["label"]))
        per_key = defaultdict(list)
        for ev in statics:
            key = (self.loc_of(ev["map"]), ev["label"], ev["species"])
            if key in seen or ev["species"] not in self.species_by_id or self.loc_of(ev["map"]) is None:
                continue
            seen.add(key)
            cands = [c for c in C.STATICS if c["map"] == ev["map"] and c["species"] == ev["species"]]
            cur = next((c for c in cands if c.get("label") and re.search(c["label"], ev["label"])), None) or \
                next((c for c in cands if not c.get("label")), None)
            per_key[cur["id"] if cur else f"{ev['species']}_{self.area_of(ev['map'])}"].append((ev, cur))
        for sid, evs in per_key.items():
            for i, (ev, cur) in enumerate(evs, 1):
                lvl, lnote = level_of(ev)
                sp = ev["species"]
                name = cur["name"] if cur else f"{self.species_by_id[sp]['name']} ({self.location_name(ev['map'])})"
                rec = OrderedDict(id=uid(sid if len(evs) == 1 else f"{sid}_{i}"), type="static", name=name if len(evs) == 1 else f"{name} #{i}",
                                  location=self.loc_of(ev["map"]), area=self.area_of(ev["map"]), species=sp, level=lvl,
                                  requires=self.requires_for(ev["map"], (cur or {}).get("requires", [])))
                for k in ("legendary", "uncatchable", "event_only"):
                    if (cur or {}).get(k):
                        rec[k] = cur[k]
                if sp in self.legendary:
                    rec["legendary"] = True
                if self.loc_by_id[rec["location"]]["region"] == "event":
                    rec["event_only"] = True
                notes = pick((cur or {}).get("notes"), "emerald") or f"A one-time encounter in {self.area_name(ev['map'])}."
                if lnote:
                    notes = f"{notes} {lnote}"
                rec["notes"] = notes
                rec["source"] = {"decomp": ev["label"]}
                out.append(rec)
        r = self.w.roamer()
        if r["species"]:
            roam_locs = sorted({self.loc_of(m) for m in r["maps"] if self.loc_of(m)}, key=lambda l: self.loc_order[l])
            for sp in r["species"]:
                if sp not in self.species_by_id:
                    continue
                rec = OrderedDict(id=uid(f"roamer_{sp}"), type="roamer", name=f"Roaming {self.species_by_id[sp]['name']}", location=None,
                                  roam_locations=roam_locs, roam_areas=[map_id(m) for m in r["maps"]], species=sp, level=r["level"])
                if len(r["species"]) > 1:
                    rec["choice_group"] = "eon_roamer"
                rec.update(requires=["flag:champion"], legendary=True, notes=pick(C.ROAMER_NOTES, "emerald"), source={"decomp": "src/roamer.c"})
                out.append(rec)
        table = {t["key"]: t for t in self.w.trades_raw()}
        for ev in self.events["trade"]:
            td = table.get(ev["trade"])
            if not td or td["species"] not in self.species_by_id:
                self.warnings.append(f"trade {ev['trade']} not in the trade table")
                continue
            abil = self.species_by_id[td["species"]]["abilities"] or [None]
            nick = titlecase(td["nickname"]) if td["nickname"].isupper() else td["nickname"]
            rec = OrderedDict(id=uid("trade_" + td["species"]), type="trade", name=f"Trade: {nick} ({self.species_by_id[td['species']]['name']})",
                              location=self.loc_of(ev["map"]), area=self.area_of(ev["map"]), species=td["species"], level=None,
                              requested_species=td["requested"], nickname=nick, ot_name=td["ot_name"], ot_id=td["ot_id"],
                              held_item=td["held_item"], ivs=dict(zip(["hp", "atk", "def", "spe", "spa", "spd"], td["ivs"])),
                              ability=abil[min(td["ability_num"], len(abil) - 1)], nature=self.nature_ids[td["personality"] % 25],
                              requires=self.requires_for(ev["map"]), notes=C.TRADE_NOTES, source={"decomp": "src/trade.c " + ev["trade"]})
            out.append(rec)
        out.sort(key=lambda x: self.loc_order.get(x["location"], len(self.loc_order)))
        self.special = out

    def location_name(self, const):
        return self.loc_by_id[self.loc_of(const)]["name"]

    # -- items ---------------------------------------------------------------
    def build_items(self):
        tm = dict(self.machines)
        catalog = []
        for const, it in sorted(self.w.items_json.items(), key=lambda kv: kv[1]["num"]):
            if it["english"] in ("????????", "") or it["num"] == 0:
                continue
            iid = item_id(const)
            name = titlecase(it["english"]) if it["english"].isupper() else it["english"]
            rec = OrderedDict(id=iid, num=it["num"], name=name, price=it["price"],
                              pocket=self.POCKETS.get(it["pocket"], it["pocket"][len("POCKET_"):].lower()),
                              key_item=it["pocket"] == "POCKET_KEY_ITEMS", description=self.B.clean_text(it.get("description_english", "")))
            if iid in tm:
                rec["machine"] = {"kind": iid[:2], "number": int(iid[2:]), "move": tm[iid]}
            if iid in C.KEY_ITEMS:
                rec["unlocks"] = C.KEY_ITEMS[iid]
            catalog.append(rec)
        self.items = catalog
        item_ids = {i["id"] for i in catalog}
        placements, seen = [], set()
        coins = self.game_corner_coins()
        for e in self.events["item"]:
            loc = self.loc_of(e["map"])
            if loc is None or not e["item"].startswith("ITEM_") or item_id(e["item"]) not in item_ids:
                continue
            iid = item_id(e["item"])
            key = (e["map"], iid, e["kind"], e.get("x"), e.get("y"), e["label"] if e["kind"] != "gift" else None)
            if key in seen:
                continue
            seen.add(key)
            rec = OrderedDict(item=iid, quantity=e["quantity"], method=e["kind"], location=loc, area=self.area_of(e["map"]))
            if (e["label"], iid) in coins:
                rec["method"] = "game_corner"
                rec["coins"] = coins[(e["label"], iid)]
            hint = self.text_hint(e.get("text"))
            if hint:
                rec["hint"] = hint
            rec["requires"] = self.requires_for(e["map"])
            if e["kind"] == "hidden":
                rec["coords"] = [e["x"], e["y"]]
            rec["source"] = {"decomp": e["label"]}
            placements.append(rec)
        for mrt in self.events["mart"]:
            loc = self.loc_of(mrt["map"])
            if loc is None:
                continue
            for it in mrt["items"]:
                iid = item_id(it)
                if iid not in item_ids or (mrt["map"], iid, "mart") in seen:
                    continue
                seen.add((mrt["map"], iid, "mart"))
                placements.append(OrderedDict(item=iid, quantity=None, method="mart", location=loc, area=self.area_of(mrt["map"]),
                                              price=self.w.items_json[it]["price"], requires=self.requires_for(mrt["map"]),
                                              source={"decomp": mrt["mart"]}))
        for pl in self.frontier_exchange():
            pl["item"] = item_id(self.item_alias.get("ITEM_" + pl["item"].upper(), "ITEM_" + pl["item"].upper()))
            if pl["item"] in item_ids:
                placements.append(pl)
        placements.sort(key=lambda r: (self.loc_order[r["location"]], r["area"], r["method"], r["item"]))
        self.placements = placements

    # -- tutors ---------------------------------------------------------------
    def build_tutors(self):
        out = []
        moves = {m["id"] for m in self.moves}
        for t in self.events["tutor"]:
            mv = t["tutor"][len("MOVETUTOR_"):].lower()
            if mv not in moves or self.loc_of(t["map"]) is None:
                continue
            out.append(OrderedDict(move=mv, one_time=False, location=self.loc_of(t["map"]), area=self.area_of(t["map"]),
                                   requires=self.requires_for(t["map"]), notes=f"Move tutor ({self.area_name(t['map'])}).",
                                   source={"decomp": t["label"]}))
        norm = {m.replace("_", ""): m for m in moves}
        lounge = "MAP_BATTLE_FRONTIER_LOUNGE7"
        if self.loc_of(lounge):
            for t in self.w.battle_frontier_tutors():
                mv = norm.get(t["move_name"].lower())
                if mv:
                    out.append(OrderedDict(move=mv, one_time=False, location=self.loc_of(lounge), area=self.area_of(lounge),
                                           requires=self.requires_for(lounge), cost={"bp": t["bp"]}, notes=C.FRONTIER_TUTOR_NOTES,
                                           source={"decomp": t["label"]}))
        seen, uniq = set(), []
        for t in out:
            k = (t["move"], t["location"])
            if k not in seen:
                seen.add(k)
                uniq.append(t)
        self.tutors = uniq

    # -- trainers ---------------------------------------------------------------
    def boss_specs(self):
        if not hasattr(self, "_boss_specs"):
            self._boss_specs = HACK_BOSSES[self.gid](self)
        return self._boss_specs

    def build_trainers(self):
        s = self.src
        table = s.trainer_table()
        parties = s.parties()
        classes = s.trainer_classes()
        spreads = s.spreads()
        names_raw = s.species_names()
        lu = {sid: [(l, m) for l, m in v["level_up"]] for sid, v in self.learnsets.items()}
        where = defaultdict(list)
        for e in self.events["trainer"]:
            if e["trainer"] in table and e["map"] not in where[e["trainer"]] and self.loc_of(e["map"]):
                where[e["trainer"]].append(e["map"])
        boss_consts = set()
        for b in self.boss_specs():
            boss_consts |= {v[2] for v in b[4]} if isinstance(b[4], list) else {b[4]}
        out = []
        for const, f in table.items():
            maps_ = sorted(where.get(const, []), key=lambda m: (self.loc_order[self.loc_of(m)], m))
            if not maps_:
                continue
            party_sym = f.get("party")
            if isinstance(party_sym, dict):  # legacy: .party = {.ItemCustomMoves = sParty_X}
                kind, sym = next(iter(party_sym.items()))
                party_sym = sym
            else:
                kind = None
            sym = party_sym.ident() if party_sym is not None else None
            if sym is None:
                toks = [t for t in (party_sym.toks if party_sym is not None else []) if re.match(r"sParty_\w+", t)]
                sym = toks[0] if toks else None
            raw = parties.get(sym)
            if not raw:
                continue
            name = f["trainerName"].string() if f.get("trainerName") is not None else ""
            double = s.num(f.get("doubleBattle")) == 1
            female = bool(s.num(f.get("encounterMusic_gender")) & 0x80)
            cls_num = s.num(f.get("trainerClass"))
            cls_const = s.c.reverse("TRAINER_CLASS_").get(cls_num, "TRAINER_CLASS_PKMN_TRAINER_1")
            mons = []
            name_hash = 0
            for mon in raw:
                if not isinstance(mon, dict):
                    continue
                sp_const = s.name(mon["species"], "SPECIES_")
                sp = s.species_id(sp_const)
                if sp not in self.species_by_id:
                    self.warnings.append(f"trainer {const}: species {sp} not in the dex; mon left out")
                    continue
                spec = self.species_by_id[sp]
                lvl_raw = s.num(mon.get("lvl"))
                mv_raw = _as_list(mon.get("moves"))
                if not isinstance(mon.get("moves"), list):  # `.moves = A, B`: brace elision fills moves[1..] positionally
                    mv_raw += list(mon.get("_") or [])[:3]
                moves = [s.name(x, "MOVE_") for x in mv_raw]
                moves = [lower_id(m, "MOVE_") for m in moves if m and m != "MOVE_NONE"]
                rec = OrderedDict(species=sp)
                if self.cfg["flavor"] == "modern":
                    rel = lvl_raw - 200 if lvl_raw >= 200 else None
                    nat = s.name(mon.get("nature"), "NATURE_") if mon.get("nature") is not None else "NATURE_HARDY"
                    ab = s.name(mon.get("ability"), "ABILITY_") if mon.get("ability") is not None else None
                    ability = lower_id(ab, "ABILITY_") if ab and ab != "ABILITY_NONE" else (spec["abilities"][0] if spec["abilities"] else None)
                    iv_packed = s.num(mon.get("iv"))
                    ivs = [(iv_packed >> (5 * i)) & 31 for i in range(6)]  # hp atk def spe spa spd
                    g = s.name(mon.get("gender"), "TRAINER_MON_") if mon.get("gender") is not None else None
                    gb = spec["gender_ratio_byte"]
                    gender = None if gb == 255 else "male" if gb == 0 else "female" if gb == 254 else \
                        ("male" if g == "TRAINER_MON_MALE" else "female" if g == "TRAINER_MON_FEMALE" else None)
                    evs_raw = mon.get("ev")
                    rec.update(level=None, level_spec=("minus", rel) if rel is not None else ("abs", lvl_raw))
                    nature = lower_id(nat, "NATURE_") if nat else "hardy"
                    evs = None
                    if isinstance(evs_raw, list) and evs_raw:
                        evs = dict(zip(["hp", "atk", "def", "spa", "spd", "spe"], [s.num(x) for x in evs_raw]))
                else:
                    custom = kind == "ItemCustomMoves"
                    if custom:  # TrainerMonItemCustomMoves: level offset, spread, ability slot
                        sp_ = spreads.get(s.num(mon.get("spread")), {"ivs": [31] * 6, "evs": [0] * 6, "nature": "NATURE_HARDY"})
                        lvl_off = lvl_raw - 256 if lvl_raw > 127 else lvl_raw
                        rec.update(level=None, level_spec=("plus", lvl_off))
                        nature = lower_id(sp_["nature"] or "NATURE_HARDY", "NATURE_")
                        ivs = sp_["ivs"]  # HP Atk Def Spe SpA SpD
                        evs = dict(zip(["hp", "atk", "def", "spe", "spa", "spd"], sp_["evs"]))
                        abil = spec["abilities"] or [None]
                        ability = abil[min(s.num(mon.get("ability")), len(abil) - 1)]
                        gender = None if spec["gender_ratio_byte"] == 255 else ("male" if spec["gender_ratio_byte"] == 0 else
                                                                                 "female" if spec["gender_ratio_byte"] == 254 else None)
                    else:  # Gen 3 personality from the trainer's and species' names
                        rec.update(level=None, level_spec=("abs", lvl_raw))
                        pers = 0x80 if double else (0x78 if female else 0x88)
                        name_hash += sum(self.w.encode(name))
                        name_hash += sum(self.w.encode(names_raw[sp_const].upper() if False else names_raw[sp_const]))
                        pers = (pers + (name_hash << 8)) & 0xFFFFFFFF
                        iv = s.num(mon.get("iv")) * 31 // 255
                        ivs = [iv] * 6
                        evs = None
                        nature = self.nature_ids[pers % 25]
                        abil = spec["abilities"][:2] or [None]
                        ability = abil[pers & 1] if len(abil) > 1 else abil[0]
                        gb = spec["gender_ratio_byte"]
                        gender = None if gb == 255 else ("male" if gb == 0 else "female" if gb == 254 else ("female" if gb > (pers & 0xFF) else "male"))
                rec["moves"] = moves
                rec["moves_custom"] = bool(moves)
                rec["iv"] = ivs[0]
                if len(set(ivs)) > 1:
                    rec["ivs"] = dict(zip(["hp", "atk", "def", "spe", "spa", "spd"], ivs))
                if evs and any(evs.values()):
                    rec["evs"] = {k: v for k, v in evs.items() if v}
                rec["ability"] = ability
                rec["nature"] = nature
                rec["gender"] = gender
                held = s.name(mon.get("heldItem"), "ITEM_") if mon.get("heldItem") is not None else None
                if held and held != "ITEM_NONE":
                    rec["held_item"] = item_id(self.item_alias.get(held, held))
                mons.append(rec)
            if not mons:
                continue
            items = [item_id(self.item_alias.get(n, n)) for n in (s.name(x, "ITEM_") for x in _as_list(f.get("items"))) if n and n != "ITEM_NONE"]
            cname = classes.get(cls_num, "")
            rec = OrderedDict(id=lower_id(const, "TRAINER_"), name=titlecase(name) if name.isupper() else name,
                              class_id=lower_id(cls_const, "TRAINER_CLASS_"),
                              class_name=(titlecase(cname) if cname.isupper() else cname).replace("{PKMN}", "PKMN"))
            rec.update(location=self.loc_of(maps_[0]), area=self.area_of(maps_[0]), double_battle=double,
                       is_boss=const in boss_consts or s.num(f.get("isBossTrainer")) == 1, items=items, max_level=0, party=mons)
            if len(maps_) > 1:
                rec["other_areas"] = [self.area_of(m) for m in maps_[1:]]
            rec["_boss_trainer"] = s.num(f.get("isBossTrainer")) == 1
            rec["_class"] = cls_const
            out.append(rec)
        by_const = {"TRAINER_" + r["id"].upper(): r for r in out}
        for b in self.boss_specs():  # a boss fought as two trainers at once ("TRAINER_A+TRAINER_B")
            for c in ([v[2] for v in b[4]] if isinstance(b[4], list) else [b[4]]):
                if "+" in c and c not in by_const:
                    parts = [by_const[x] for x in c.split("+")]
                    rec = OrderedDict(parts[0])
                    rec["id"] = "_and_".join(p["id"] for p in parts)
                    rec["name"] = " & ".join(p["name"] for p in parts)
                    rec["is_boss"] = True
                    rec["items"] = [i for p in parts for i in p["items"]]
                    rec["party"] = [m for p in parts for m in p["party"]]
                    pair = [e for e in self.events["trainer"] if e.get("partner_of") in c.split("+") and e["trainer"] in c.split("+")]
                    together = bool(pair)
                    ally = next((e["ally"] for e in pair if e.get("ally")), None)
                    rec["notes"] = ("Fought together in one double battle: " if together else "Fought one after the other: ") + \
                        " and ".join(f"{p['name']} ({p['id']})" for p in parts) + "."
                    if ally:
                        rec["notes"] += " A multi battle: " + ("Steven" if "STEVEN" in ally else "your rival") + " fights beside you."
                    rec["double_battle"] = together or any(p["double_battle"] for p in parts)
                    for p in parts:
                        p["is_boss"] = True
                    out.append(rec)
                    by_const[c] = rec
        out.sort(key=lambda r: (self.loc_order[r["location"]], r["area"], r["id"]))
        self.trainers = out
        self.trainer_by_const = by_const
        self._lu = lu

    def build_bosses(self):
        for t in self.trainers:  # provisional levels so the boss records can be built; resolve_levels sets them
            for m in t["party"]:
                m["level"] = m["level_spec"][1] if m["level_spec"][0] == "abs" else 50
            t["max_level"] = max(m["level"] for m in t["party"])
        bosses = []
        nz = HACK_NZSAV.get(self.gid, {})
        for bid, name, kind, loc, tr, extra in self.boss_specs():
            specs = tr if isinstance(tr, list) else [(None, None, tr)]
            variants, area = [], None
            for starter, player, const in specs:
                t = self.trainer_by_const.get(const)
                if not t:
                    raise SystemExit(f"{self.gid}: boss trainer {const} ({bid}) not found on any map")
                areas = [t["area"]] + t.get("other_areas", [])
                if loc is None:
                    loc = t["location"]
                here = [a for a in areas if self.loc_of("MAP_" + a.upper()) == loc]
                if not here:
                    raise SystemExit(f"{self.gid}: boss {bid}: {const} is not battled in {loc} ({areas})")
                area = area or here[0]
                v = OrderedDict(player_starter=starter)
                if player:
                    v["player"] = player
                v.update(trainer=t["id"], max_level=t["max_level"], party_size=len(t["party"]))
                variants.append(v)
            rec = OrderedDict(id=bid, name=name, kind=kind, location=loc, area=area)
            for k in ("badge", "gym", "optional", "postgame", "rematch", "notes"):
                if k in extra:
                    rec[k] = extra[k]
            if bid in nz:
                rec["nzsav"] = nz[bid]
            rec["level_cap"] = max(v["max_level"] for v in variants)
            picks = [(v["player_starter"], v.get("player")) for v in variants]
            if len(set(picks)) < len(picks):  # several teams for one player: the game picks one
                rec["alternate_teams"] = OrderedDict(rule="random", note=extra["alternate_note"])
            rec["variants"] = variants
            bosses.append(rec)
        self.bosses = bosses

    def build_timeline(self):
        after = HACK_BOSS_AFTER.get(self.gid, C.BOSS_AFTER["emerald"])
        boss_after = defaultdict(list)
        for b in self.bosses:
            boss_after[after.get(b["id"], b["location"])].append(b["id"])
        timeline = []
        for l in self.locations:
            timeline.append({"type": "location", "id": l["id"]})
            for b in boss_after.pop(l["id"], []):
                timeline.append({"type": "boss", "id": b})
        if boss_after:
            raise SystemExit(f"{self.gid}: bosses placed after unknown locations: {dict(boss_after)}")
        for i, t in enumerate(timeline):
            t["order"] = (i + 1) * 10
        order = {(t["type"], t["id"]): t["order"] for t in timeline}
        for l in self.locations:
            l["order"] = order[("location", l["id"])]
        for b in self.bosses:
            b["order"] = order[("boss", b["id"])]
        self.timeline = timeline
        self.order = order

    # -- levels ---------------------------------------------------------------
    def cap_at(self, order, caps):
        for point, cap, _ in caps:
            o = self.order.get(point)
            if o is None:
                raise SystemExit(f"{self.gid}: level cap point {point} is not in the timeline; warnings: {self.warnings}")
            if o >= order:
                return None if cap > 100 else cap
        return None

    def resolve_levels(self, caps, easy=False):
        """Fill every party level for one difficulty: relative levels assume the player is at the cap."""
        boss_order = {}
        for b in self.bosses:
            for v in b["variants"]:
                boss_order.setdefault(v["trainer"], b["order"])
        rule = self.cfg["level_rule"]
        trainers = json.loads(json.dumps(self.trainers))
        for t in trainers:
            order = boss_order.get(t["id"], self.order[("location", t["location"])])
            cap = self.cap_at(order, caps)
            top = cap or 100
            for m in t["party"]:
                kind, n = m.pop("level_spec")
                if kind == "abs":
                    lvl = n
                    if rule == "imperium" and easy and t["_boss_trainer"]:
                        lvl = n - 2
                elif kind == "minus":  # Imperium: lvl >= 200 is the player's highest level minus (lvl - 200)
                    lvl = top - n
                    if rule == "imperium" and easy and t["_boss_trainer"]:
                        lvl -= 2
                    if lvl <= 0 or lvl > 100:
                        lvl = top
                    m["level_scaling"] = {"relative_to": "highest_party_level", "offset": -n}
                else:  # Inclement: the player's highest level plus a signed offset, clamped to 1..100
                    lvl = max(1, min(100, top + n))
                    m["level_scaling"] = {"relative_to": "highest_party_level", "offset": n}
                m["level"] = lvl
                if not m["moves"]:
                    m["moves"] = default_moves(self._lu.get(m["species"], []), lvl)
                    m["moves_custom"] = False
                m.move_to_end("moves") if isinstance(m, OrderedDict) else None
            t["max_level"] = max(m["level"] for m in t["party"])
            t.pop("_boss_trainer", None)
            t.pop("_class", None)
            t["party"] = [_order_mon(m) for m in t["party"]]
        by_id = {t["id"]: t for t in trainers}
        bosses = json.loads(json.dumps(self.bosses))
        for b in bosses:
            for v in b["variants"]:
                v["max_level"] = by_id[v["trainer"]]["max_level"]
            b["level_cap"] = max(v["max_level"] for v in b["variants"])
            cap = self.cap_at(b["order"], caps)
            if cap is not None:
                b["enforced_level_cap"] = cap
            b = _order_boss(b)
        bosses = [_order_boss(b) for b in bosses]
        return [_order_trainer(t) for t in trainers], bosses

    # -- write ---------------------------------------------------------------
    def write(self):
        B, g = self.B, self.gid
        dump, header = B.dump, B.header
        trainers, bosses = self.resolve_levels(self.cfg["caps"])
        self.trainers_final, self.bosses_final = trainers, bosses
        dump(self.out / "species.json", OrderedDict(**header(g, "species"), species=self.species))
        dump(self.out / "learnsets.json", OrderedDict(**header(g, "learnsets"), learnsets=self.learnsets))
        dump(self.out / "tutors.json", OrderedDict(**header(g, "tutors"), tutors=self.tutors))
        regions = [r for r in C.REGION_NAMES if any(l["region"] == r for l in self.locations)]
        dump(self.out / "locations.json", OrderedDict(**header(g, "locations"), regions=[{"id": r, "name": C.REGION_NAMES[r]} for r in regions],
                                                      locations=self.locations))
        dump(self.out / "encounters.json", OrderedDict(**header(g, "encounters"), encounters=self.encounters))
        dump(self.out / "special_encounters.json", OrderedDict(**header(g, "special_encounters"), special_encounters=self.special))
        dump(self.out / "items.json", OrderedDict(**header(g, "items"), items=self.items))
        dump(self.out / "item_locations.json", OrderedDict(**header(g, "item_locations"), item_locations=self.placements))
        dump(self.out / "trainers.json", OrderedDict(**header(g, "trainers"), trainers=trainers))
        dump(self.out / "bosses.json", OrderedDict(**header(g, "bosses"), bosses=bosses))
        # the hack's own copies of the shared files, diffed against shared/gen3 by overlay()
        sh = self.out / "_shared"
        dump(sh / "moves.json", OrderedDict(**header(None, "moves"), moves=self.moves))
        dump(sh / "abilities.json", OrderedDict(**header(None, "abilities"), abilities=self.abilities))
        base_types = json.loads((B.OUT / "shared" / "gen3" / "types.json").read_text(encoding="utf-8"))
        dump(sh / "types.json", OrderedDict(**header(None, "types"), types=self.types, chart=self.chart,
                                            foresight_exceptions=base_types.get("foresight_exceptions", [])))
        dump(sh / "machines.json", OrderedDict(**header(None, "machines"), machines=self.machine_list))
        dump(sh / "sets.json", OrderedDict(**header(None, "sets"), source=None,
                                           notes="No competitive sets: Smogon's ADV sets assume Gen 3 rules and this hack's "
                                                 "Pokémon, moves and split differ. The app falls back to its in-game heuristic.",
                                           species=OrderedDict()))
        game = OrderedDict(**header(g, "game"))
        game.update(
            id=g, name=self.title, generation=3, region="hoenn", status=self.status, shared_data="shared/gen3", counterpart=None,
            evil_team="Teams Magma and Aqua", starters=[self.src.species_id(c) for c in self.starter_consts], players=C.PLAYERS,
            badges=self.badge_list(),
            encounter_methods=[{"id": k, "requires": v} for k, v in self.METHOD_REQUIRES.items()
                               if k in C.METHOD_REQUIRES or any(m["method"] == k for e in self.encounters for m in e["methods"])],
            timeline=self.timeline,
            files={"species": "species.json", "learnsets": "learnsets.json", "tutors": "tutors.json", "locations": "locations.json",
                   "encounters": "encounters.json", "special_encounters": "special_encounters.json", "items": "items.json",
                   "item_locations": "item_locations.json", "trainers": "trainers.json", "bosses": "bosses.json", "sprites": "sprites/"},
            counts={"species": len(self.species), "locations": len(self.locations), "encounter_tables": len(self.encounters),
                    "special_encounters": len(self.special), "items": len(self.items), "item_locations": len(self.placements),
                    "trainers": len(trainers), "bosses": len(bosses), "tutors": len(self.tutors), "moves": len(self.moves),
                    "abilities": len(self.abilities)},
            sources=self.game_sources(),
            hack=OrderedDict(base="emerald", version=self.cfg["version"], url=self.cfg["url"], credits=self.cfg["credits"]),
            mechanics=self.game_mechanics(),
        )
        dump(self.out / "game.json", game)

    def badge_list(self):
        leaders = C.BADGE_LEADERS["emerald"]
        return [{"id": b, "num": i + 1, "name": b.capitalize() + " Badge", "leader": leaders[i],
                 "boss": next(x["id"] for x in self.bosses if x.get("badge") == b)} for i, b in enumerate(C.BADGES)]

    def game_mechanics(self):
        return GEN6_MECHANICS

    def game_sources(self):
        src = self.lock[self.lock_key]
        return [
            {"id": self.lock_key, "url": src["url"], "commit": src["commit"],
             "role": "authoritative for all numeric data, scripts and sprites (facts extracted with credit; the repository has no licence)"},
            {"id": "pokeemerald", "url": self.lock["pokeemerald"]["url"], "commit": self.lock["pokeemerald"]["commit"],
             "role": "the base game this hack is an overlay on"},
            {"id": "bulbapedia", "url": "https://bulbapedia.bulbagarden.net/",
             "role": "human context only: notes and progression gates inherited from Emerald (tools/data/tgxdata/hoenn_curated.py)"},
        ]

    def write_variant(self, vid, vcfg):
        """A difficulty variant: game.json over the hack plus whole trainers/bosses files (overlay() makes them patches)."""
        B = self.B
        out = B.OUT / "games" / vid
        caps = vcfg.get("caps", self.cfg["caps"])
        trainers, bosses = self.resolve_levels(caps, easy=vcfg.get("easy", False))
        B.dump(out / "trainers.json", OrderedDict(**B.header(vid, "trainers"), trainers=trainers))
        B.dump(out / "bosses.json", OrderedDict(**B.header(vid, "bosses"), bosses=bosses))
        B.dump(out / "game.json", OrderedDict(schema_version=2, kind="game", game=vid, id=vid, name=vcfg["name"], status=self.status,
                                              hack=OrderedDict(base=self.gid, notes=vcfg["note"])))


def _as_list(v):
    return v if isinstance(v, list) else [] if v is None else [v]


def _camel(name):
    from .world import camel_words
    return camel_words(name)


MON_KEYS = ["species", "level", "level_scaling", "moves", "moves_custom", "iv", "ivs", "evs", "ability", "nature", "gender", "held_item"]


def _order_mon(m):
    return OrderedDict((k, m[k]) for k in MON_KEYS if k in m)


def _order_trainer(t):
    keys = ["id", "name", "class_id", "class_name", "location", "area", "other_areas", "double_battle", "is_boss", "items", "max_level",
            "notes", "party"]
    return OrderedDict((k, t[k]) for k in keys if k in t)


def _order_boss(b):
    keys = ["id", "name", "kind", "location", "area", "order", "badge", "gym", "optional", "postgame", "rematch", "nzsav",
            "level_cap", "enforced_level_cap", "alternate_teams", "notes", "variants"]
    return OrderedDict((k, b[k]) for k in keys if k in b)


# --------------------------------------------------------------------------- bosses per hack

def _rivals(stem, starters, index_of):
    """Rival variants keyed by the player's starter; the trainer constant keeps Emerald's Treecko/Torchic/Mudkip name
    for the starter's slot (0 grass, 1 fire, 2 water: VAR_STARTER_MON)."""
    names = ["TREECKO", "TORCHIC", "MUDKIP"]
    return [(st, player, f"TRAINER_{rival}_{stem}_{names[index_of[st]]}") for player, rival in C.PLAYER_RIVAL for st in starters]


def _emerald_bosses_for(build):
    starters = [build.src.species_id(c) for c in build.starter_consts]
    index_of = {sp: i % 3 for i, sp in enumerate(starters)}
    out = []
    for b in C.bosses("emerald"):
        bid, name, kind, loc, tr, extra = b
        if isinstance(tr, list):
            stem = re.match(r"TRAINER_(?:MAY|BRENDAN)_(\w+)_(?:TREECKO|TORCHIC|MUDKIP)$", tr[0][2]).group(1)
            tr = _rivals(stem, starters, index_of)
        out.append((bid, name, kind, loc, tr, extra))
    return out


def _battled_only(build, specs):
    """Drop rival variants (and whole bosses) whose trainer no map script battles in this hack."""
    battled = {e["trainer"] for e in build.events["trainer"]}
    out = []
    for bid, name, kind, loc, tr, extra in specs:
        if isinstance(tr, list):
            keep = [v for v in tr if all(x in battled for x in v[2].split("+"))]
            if not keep:
                build.warnings.append(f"boss {bid}: no variant is battled in this hack; left out")
                continue
            tr = keep
        elif not all(x in battled for x in tr.split("+")):
            build.warnings.append(f"boss {bid}: {tr} is not battled in this hack; left out")
            continue
        out.append((bid, name, kind, loc, tr, extra))
    return out


def _rival(build, stem):
    starters = [build.src.species_id(c) for c in build.starter_consts]
    return _rivals(stem, starters, {sp: i % 3 for i, sp in enumerate(starters)})


def _gyms():
    return {b[0]: b for b in C.bosses("emerald") if b[2] == "gym_leader"}


def _e4():
    return {b[0]: b for b in C.bosses("emerald") if b[2] == "elite_four"}


E4_DRAW = "The room's script draws one of two teams at random each challenge (`random 2`)."


def _imperium_bosses(build):
    g = _gyms()
    E = "evil_team"
    specs = [
        ("rival_route_103", "Rival (Route 103)", "rival", None, _rival(build, "ROUTE_103"), {}),
        ("dawn_route_104", "Dawn (Route 104)", "rival", None, "TRAINER_DAWN_ROUTE_104", {}),
        ("grunt_petalburg_woods", "Aqua Grunt (Petalburg Woods)", E, None, "TRAINER_GRUNT_PETALBURG_WOODS", {}),
        g["roxanne"],
        ("rival_rustboro", "Rival (Rustboro City)", "rival", None, _rival(build, "RUSTBORO"), {}),
        g["brawly"],
        ("grunts_oceanic_museum", "Aqua Grunts (Oceanic Museum)", E, None, "TRAINER_GRUNT_MUSEUM_1+TRAINER_GRUNT_MUSEUM_2", {}),
        ("rival_route_110", "Rival (Route 110)", "rival", None, _rival(build, "ROUTE_110"), {}),
        ("wally_route_110", "Wally (Route 110)", "rival", None, "TRAINER_WALLY_ROUTE_110", {}),
        ("wally_mauville", "Wally (Mauville City)", "rival", None, "TRAINER_WALLY_MAUVILLE", {}),
        g["wattson"],
        ("dawn_route_111", "Dawn (Route 111)", "rival", None, "TRAINER_DAWN_ROUTE_111", {}),
        ("tabitha_mt_chimney", "Tabitha (Mt. Chimney)", E, None, "TRAINER_TABITHA_MT_CHIMNEY", {}),
        ("courtney_mt_chimney", "Courtney (Mt. Chimney)", E, None, "TRAINER_COURTNEY_MT_CHIMNEY", {}),
        ("maxie_mt_chimney", "Maxie (Mt. Chimney)", E, None, "TRAINER_MAXIE_MT_CHIMNEY", {}),
        ("courtney_meteor_falls", "Courtney & Grunt (Meteor Falls, with your rival)", E, None,
         "TRAINER_COURTNEY_METEOR_FALLS+TRAINER_GRUNT_METEOR_FALLS", {}),
        g["flannery"], g["norman"],
        ("shelly_weather_institute", "Shelly (Weather Institute)", E, None, "TRAINER_SHELLY_WEATHER_INSTITUTE", {}),
        ("matt_weather_institute", "Matt (Weather Institute)", E, None, "TRAINER_MATT_WEATHER_INST", {}),
        ("rival_route_119", "Rival (Route 119)", "rival", None, _rival(build, "ROUTE_119"), {}),
        g["winona"],
        ("dawn_lilycove", "Dawn (Lilycove City)", "rival", None, "TRAINER_DAWN_LILYCOVE", {}),
        ("tabitha_magma_hideout", "Tabitha (Magma Hideout)", E, None, "TRAINER_TABITHA_MAGMA_HIDEOUT", {}),
        ("courtney_magma_hideout", "Courtney (Magma Hideout)", E, None, "TRAINER_COURTNEY", {}),
        ("maxie_magma_hideout", "Maxie (Magma Hideout)", E, None, "TRAINER_MAXIE_MAGMA_HIDEOUT", {}),
        ("archie_aqua_hideout", "Archie (Aqua Hideout)", E, None, "TRAINER_ARCHIE_HIDEOUT", {}),
        ("tate_and_liza", "Tate & Liza", "gym_leader", "mossdeep_city", "TRAINER_TATE+TRAINER_LIZA", {"badge": "mind", "gym": 7}),
        ("matt_seafloor_cavern", "Matt (Seafloor Cavern)", E, None, "TRAINER_MATT_SEAFLOOR_CAVERN", {}),
        ("shelly_seafloor_cavern", "Shelly (Seafloor Cavern)", E, None, "TRAINER_SHELLY_SEAFLOOR_CAVERN", {}),
        ("archie_seafloor_cavern", "Archie (Seafloor Cavern)", E, None, "TRAINER_ARCHIE", {}),
        g["juan"],
        ("rival_ever_grande", "Rival (Ever Grande City)", "rival", None, _rival(build, "EVERGRANDE"), {}),
        ("dawn_ever_grande", "Dawn (Ever Grande City)", "rival", None, "TRAINER_DAWN_EVERGRANDE", {}),
        ("wally_victory_road", "Wally (Victory Road)", "rival", None, "TRAINER_WALLY_VR_1", {}),
        # `random 2` picks one of two teams for each of the first three (EverGrandeCity_*Room/scripts.inc)
        ("sidney", "Sidney", "elite_four", "ever_grande_city", [(None, None, "TRAINER_SIDNEY1"), (None, None, "TRAINER_SIDNEY2")], {"alternate_note": E4_DRAW}),
        ("phoebe", "Phoebe", "elite_four", "ever_grande_city", [(None, None, "TRAINER_PHOEBE1"), (None, None, "TRAINER_PHOEBE2")], {"alternate_note": E4_DRAW}),
        ("glacia", "Glacia", "elite_four", "ever_grande_city", [(None, None, "TRAINER_GLACIA1"), (None, None, "TRAINER_GLACIA2")], {"alternate_note": E4_DRAW}),
        ("cynthia", "Cynthia", "elite_four", "ever_grande_city", "TRAINER_CYNTHIA", {}),
        ("champion", "Champions Steven & Wallace", "champion", "ever_grande_city", "TRAINER_STEVEN_WITH_WALLACE+TRAINER_WALLACE_WITH_STEVEN", {}),
    ]
    return _battled_only(build, specs)


def _inclement_bosses(build):
    g = _gyms()
    e4 = _e4()
    E = "evil_team"
    specs = [
        ("rival_route_103", "Rival (Route 103)", "rival", "route_103", _rival(build, "ROUTE_103"), {}),
        ("grunt_petalburg_woods", "Aqua Grunt (Petalburg Woods)", E, None, "TRAINER_GRUNT_PETALBURG_WOODS", {}),
        ("rival_rustboro", "Rival (Rustboro City)", "rival", "rustboro_city", _rival(build, "RUSTBORO"), {}),
        g["roxanne"], g["brawly"],
        ("grunts_oceanic_museum", "Aqua Grunts (Oceanic Museum)", E, None, "TRAINER_GRUNT_MUSEUM_1+TRAINER_GRUNT_MUSEUM_2", {}),
        ("archie_slateport", "Archie (Oceanic Museum)", E, None, "TRAINER_ARCHIE_SLATEPORT", {}),
        ("rival_route_110", "Rival (Route 110)", "rival", None, _rival(build, "ROUTE_110"), {}),
        ("wally_mauville", "Wally (Mauville City)", "rival", None, "TRAINER_WALLY_MAUVILLE", {}),
        g["wattson"],
        ("tabitha_mt_chimney", "Tabitha (Mt. Chimney)", E, None, "TRAINER_TABITHA_MT_CHIMNEY", {}),
        ("maxie_mt_chimney", "Maxie (Mt. Chimney)", E, None, "TRAINER_MAXIE_MT_CHIMNEY", {}),
        ("courtney_meteor_falls", "Courtney & Grunt (Meteor Falls, with your rival)", E, None,
         "TRAINER_COURTNEY_METEOR_FALLS+TRAINER_GRUNT_METEOR_FALLS", {}),
        g["flannery"], g["norman"],
        ("shelly_weather_institute", "Shelly (Weather Institute)", E, None, "TRAINER_SHELLY_WEATHER_INSTITUTE", {}),
        ("rival_route_119", "Rival (Route 119)", "rival", None, _rival(build, "ROUTE_119"), {}),
        g["winona"],
        ("matt_mt_pyre", "Matt (Mt. Pyre)", E, None, "TRAINER_MATT_MT_PYRE", {}),
        ("tabitha_magma_hideout", "Tabitha (Magma Hideout)", E, None, "TRAINER_TABITHA_MAGMA_HIDEOUT", {}),
        ("courtney_magma_hideout", "Courtney (Magma Hideout)", E, None, "TRAINER_COURTNEY_MAGMA_HIDEOUT", {}),
        ("maxie_magma_hideout", "Maxie (Magma Hideout)", E, None, "TRAINER_MAXIE_MAGMA_HIDEOUT", {}),
        ("rival_lilycove", "Rival (Lilycove City)", "rival", "lilycove_city", _rival(build, "LILYCOVE"), {}),
        ("matt_aqua_hideout", "Matt (Aqua Hideout)", E, None, "TRAINER_MATT", {}),
        g["tate_and_liza"],
        ("tabitha_space_center", "Tabitha (Space Center)", E, None, "TRAINER_TABITHA_MOSSDEEP", {}),
        ("maxie_courtney_space_center", "Maxie & Courtney (Space Center, with Steven)", E, None,
         "TRAINER_MAXIE_MOSSDEEP+TRAINER_COURTNEY_MOSSDEEP", {}),
        ("shelly_seafloor_cavern", "Shelly (Seafloor Cavern)", E, None, "TRAINER_SHELLY_SEAFLOOR_CAVERN", {}),
        ("archie_seafloor_cavern", "Archie (Seafloor Cavern)", E, None, "TRAINER_ARCHIE", {}),
        g["juan"],
        ("wally_victory_road", "Wally (Victory Road)", "rival", None, "TRAINER_WALLY_VR_1", {}),
        e4["sidney"], e4["phoebe"], e4["glacia"], e4["drake"],
        ("champion", "Champion Wallace", "champion", "ever_grande_city", "TRAINER_WALLACE", {}),
        ("steven_meteor_falls", "Steven (Meteor Falls)", "champion", None, "TRAINER_STEVEN", {"optional": True, "postgame": True}),
    ]
    return _battled_only(build, specs)


HACK_BOSSES = {"emerald_imperium": _imperium_bosses, "inclement_emerald": _inclement_bosses}
# Bosses fought after a later location than their own (the rest follow their own location).
HACK_BOSS_AFTER = {
    "emerald_imperium": {"norman": "lavaridge_town", "tate_and_liza": "mossdeep_city", "juan": "sky_pillar",
                         "wally_victory_road": "victory_road", "rival_ever_grande": "victory_road", "dawn_ever_grande": "victory_road",
                         "sidney": "victory_road", "phoebe": "victory_road", "glacia": "victory_road", "cynthia": "victory_road",
                         "champion": "victory_road", "winona": "route_120", "wattson": "mauville_city"},
    "inclement_emerald": {"norman": "lavaridge_town", "tate_and_liza": "mossdeep_city", "juan": "sky_pillar",
                          "wally_victory_road": "victory_road", "sidney": "victory_road", "phoebe": "victory_road",
                          "glacia": "victory_road", "drake": "victory_road", "champion": "victory_road",
                          "steven_meteor_falls": "artisan_cave", "winona": "route_120", "wattson": "mauville_city"},
}
# nuzlocke.app's boss ids for Inclement Emerald (domtronn/nuzlocke.data routes/incem.txt). Rivals there are
# r1b/r1m (Brendan or May); the importer reads both as r1. It lists no Route 103 rival and no Steven.
HACK_NZSAV = {"inclement_emerald": {
    "grunt_petalburg_woods": "g1", "rival_rustboro": "r1", "roxanne": "1", "brawly": "2", "grunts_oceanic_museum": "g2",
    "archie_slateport": "aa1", "rival_route_110": "r2", "wally_mauville": "w1", "wattson": "3", "tabitha_mt_chimney": "mt1",
    "maxie_mt_chimney": "mm1", "courtney_meteor_falls": "mc1", "flannery": "4", "norman": "5", "shelly_weather_institute": "as1", "rival_route_119": "r3",
    "winona": "6", "matt_mt_pyre": "am1", "tabitha_magma_hideout": "mtc", "maxie_magma_hideout": "mtm", "rival_lilycove": "r4",
    "matt_aqua_hideout": "am2", "tate_and_liza": "7", "tabitha_space_center": "mt2", "maxie_courtney_space_center": "mmc",
    "shelly_seafloor_cavern": "as2", "archie_seafloor_cavern": "aa2", "juan": "8", "wally_victory_road": "w2",
    "sidney": "e1", "phoebe": "e2", "glacia": "e3", "drake": "e4", "champion": "c"}}


# --------------------------------------------------------------------------- overlay

PATCHABLE = ["species", "learnsets", "tutors", "locations", "encounters", "special_encounters", "items", "item_locations",
             "trainers", "bosses"]
SHARED = ["types", "moves", "abilities", "machines", "sets"]
HEADER_KEYS = {"schema_version", "kind", "game", "generated_by", "generated_at"}


def _records(logical, doc):
    if logical in O.MAP_FILES:
        return dict(doc.get(O.MAP_FILES[logical]) or {})
    array, key_of = O.RECORD_KEYS[logical]
    return OrderedDict((key_of(r), r) for r in doc.get(array) or [])


def _strip(doc):
    return {k: v for k, v in doc.items() if k not in HEADER_KEYS}


def diff_patch(logical, base, full):
    """The smallest correct patch from `base` to `full`: remove+upsert when it reproduces `full` and is under half
    its size, else replace."""
    full_body = _strip(full)
    size_full = len(json.dumps(full_body, separators=(",", ":")))
    patch = OrderedDict(schema_version=2, kind="patch", target=logical)
    keyed = logical in O.MAP_FILES or (logical in O.RECORD_KEYS and logical != "item_locations")
    if keyed and base is not None:
        b, f = _records(logical, base), _records(logical, full)
        if None not in b and None not in f:
            remove = [k for k in b if k not in f]
            upsert = OrderedDict()
            for k, v in f.items():
                if k not in b:
                    upsert[k] = v
                elif b[k] != v:
                    upsert[k] = _merge_diff(b[k], v)
            others = {k: v for k, v in full_body.items() if k != (O.MAP_FILES.get(logical) or O.RECORD_KEYS[logical][0])}
            base_others = {k: v for k, v in _strip(base).items() if k != (O.MAP_FILES.get(logical) or O.RECORD_KEYS[logical][0])}
            merge = _merge_diff(base_others, others) if others != base_others else None
            cand = OrderedDict(patch)
            if merge:
                cand["merge"] = merge
            if remove:
                cand["remove"] = remove
            if upsert:
                cand["upsert"] = upsert
            size = len(json.dumps({k: cand[k] for k in ("merge", "remove", "upsert") if k in cand}, separators=(",", ":")))
            if size * 2 < size_full and _same(O.apply_patch(json.loads(json.dumps(base)), json.loads(json.dumps(cand)), logical), full, logical):
                return cand if len(cand) > 3 else None
    patch["replace"] = full
    return patch


def _same(a, b, logical):
    return _strip(a) == _strip(json.loads(json.dumps(b)))


def _merge_diff(a, b):
    """An RFC 7386 merge patch that turns `a` into `b`."""
    if not isinstance(a, dict) or not isinstance(b, dict):
        return b
    out = OrderedDict()
    for k in a:
        if k not in b:
            out[k] = None
    for k, v in b.items():
        if k not in a:
            out[k] = v
        elif a[k] != v:
            out[k] = _merge_diff(a[k], v) if isinstance(a[k], dict) and isinstance(v, dict) else v
    return out


def overlay(B, gid, base_gid="emerald"):
    """Turn data/games/<gid> (a whole game) into a hack overlay over `base_gid`. Returns {logical: op}."""
    out = B.OUT / "games" / gid
    res = O.Resolver(B.OUT)
    r = res.resolve(base_gid)
    full_game = json.loads((out / "game.json").read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
    ops, patches = OrderedDict(), OrderedDict()
    (out / "patches").mkdir(exist_ok=True)
    for logical in PATCHABLE + SHARED:
        p = out / "_shared" / f"{logical}.json" if logical in SHARED else out / f"{logical}.json"
        if not p.exists():
            continue
        full = json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
        base = res.file(r, logical)
        patch = diff_patch(logical, base, full)
        p.unlink()
        if patch is None:
            continue
        ops[logical] = "replace" if "replace" in patch else "upsert"
        B.dump(out / "patches" / f"{logical}.json", patch)
        patches[logical] = f"patches/{logical}.json"
    if (out / "_shared").exists():
        shutil.rmtree(out / "_shared")
    if (full_game.get("hack") or {}).get("base") != "emerald":  # a variant: its game.json is already a patch
        own = OrderedDict(full_game)
    else:
        base_game = r.game
        own = OrderedDict((k, full_game[k]) for k in ("schema_version", "kind", "game"))
        own["schema_version"] = 2
        for k, v in full_game.items():  # keys the whole game leaves out are inherited, never deleted
            if k in HEADER_KEYS or k in ("files", "patches"):
                continue
            if base_game.get(k) != v or k == "status":  # status always: the app's bundler reads it from the hack's own game.json
                own[k] = _merge_diff(base_game[k], v) if isinstance(base_game.get(k), dict) and isinstance(v, dict) and k != "hack" else v
    own["patches"] = patches
    B.dump(out / "game.json", own)
    return ops


# --------------------------------------------------------------------------- entry points

def build_hacks(B, lock):
    """Build every hack in HACKS as a whole game under data/games (before the sprite store step)."""
    builds = {}
    for gid, cfg in HACKS.items():
        if cfg.get("builder") == "runbun":
            from .runbun_build import build_runbun
            builds[gid] = build_runbun(B, lock)
            continue
        src = lock[cfg["lock"]]
        root = B.CACHE / "src" / src.get("dir", f"{cfg['lock']}-{src['commit']}")
        if not root.exists():
            raise SystemExit(f"missing {root}; run tools/data/fetch.py first")
        b = HackBuild(B, gid, lock, root)
        b.prepare()
        b.build_shared()
        b.build_locations()
        obtain = b.obtainable()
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
        for vid, vcfg in cfg["variants"].items():
            b.write_variant(vid, vcfg)
        print(f"{gid}: " + ", ".join(f"{k}={v}" for k, v in json.loads((b.out / 'game.json').read_text())["counts"].items()))
        for w in b.warnings:
            print("  warning:", w)
        builds[gid] = b
    return builds


def overlay_hacks(B, builds):
    """After the sprite store step: replace each hack's whole files with patches over its base."""
    for gid, b in builds.items():
        ops = overlay(B, gid)
        print(f"{gid}: patches " + ", ".join(f"{k}={v}" for k, v in ops.items()))
        for vid in b.cfg["variants"]:
            vops = overlay(B, vid, base_gid=gid)
            print(f"{vid}: patches " + ", ".join(f"{k}={v}" for k, v in vops.items()))
