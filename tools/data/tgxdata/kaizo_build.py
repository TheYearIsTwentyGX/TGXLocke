"""Builds Emerald Kaizo as an overlay on Emerald.

Emerald Kaizo is a binary hack, but a recompilation of it in pret's pokeemerald layout is public
(``tgxdata/kaizo.py``). Its files are Emerald's with the hack's edits, so the build reads it with
the same Hoenn readers as Emerald (``KaizoBuild`` is a ``HoennGameBuild``), with ``UPDATE1_1``
defined, into a whole game in memory. ``hack_build.diff_patch`` then turns each file into the
smallest patch over Emerald, as for the other hacks (docs/multi-gen.md).

What the hack changes, all read from the tree:

- **Moves** (``src/data/battle_moves.h``, ``include/constants/moves.h``, the move name and
  description tables): 27 move slots become other moves (Comet Punch becomes Weather Ball (Water),
  Fissure becomes Earth Power, a Hidden Power per type), and others change numbers. The rules stay
  Gen 3's: the type decides physical or special, the chart and damage formula are Emerald's.
- **Machines** (``include/constants/tms_hms.h``): three TMs teach other moves.
- **Species** (``species_info.h``, ``pokemon.c``): base stats, types, abilities, held items, EV yields.
- **Learnsets** (level-up, TM and HM, tutor, egg moves) and **evolutions**.
- **Wild tables** (``wild_encounters.json``): every table, plus tables in nine towns.
- **Trainers** (``trainers.h``, ``trainer_parties.h``): every party, and the battles the hack adds
  (Red, the Trick House, Courtney, SHF). Bosses are ``kaizo_curated.BOSSES``.
- **Items and scripts**: marts, gifts and statics (Jirachi for Beldum, Mewtwo and Celebi for the
  Aqua Hideout's Electrode, the three Beasts in New Mauville), held items and prices.

    python3 -I tools/data/tgxdata/kaizo.py     # once, with network
    python3 -I tools/data/build_kaizo.py       # offline; rewrites data/games/emerald_kaizo only
"""

import json
import re
import shutil
from collections import OrderedDict

from . import hoenn_curated as HC
from . import kaizo as K
from . import kaizo_curated as C
from . import overlay as O
from .decomp import const_to_id, designated_entries, struct_fields, titlecase
from .hack_build import diff_patch
from .hoenn_build import HoennGameBuild
from .hoenn import HoennDecomp, HoennPokemonData, HoennWorld
from .pokemon import SPECIAL_TYPES, move_id, type_id

GAME = "emerald_kaizo"
BASE = "emerald"
PATCHABLE = ["species", "learnsets", "tutors", "locations", "encounters", "special_encounters", "items", "item_locations",
             "trainers", "bosses"]
SHARED = ["types", "moves", "abilities", "machines", "sets"]


class KaizoBuild(HoennGameBuild):
    """Emerald's build, over the recompiled tree, with the hack's gifts, statics and bosses."""

    GIFTS = HC.GIFTS + C.GIFTS
    STATICS = HC.STATICS + C.STATICS

    def __init__(self, B, defines):
        self.B = B
        self.game = BASE  # the Hoenn curation is keyed by the base game
        self.lock_key, self.version, self.title, self.status = "emerald_kaizo", "EMERALD", C.NAME, C.STATUS
        self.lock = json.loads(K.LOCK.read_text())
        root = K.decomp_root()
        self.d = HoennDecomp(root, "EMERALD")
        self.d.defines = set(defines)
        self.p = HoennPokemonData(self.d)
        self.w = HoennWorld(self.d)
        self.emerald = None
        self.out = B.OUT / "games" / GAME
        self.warnings = []
        res = O.Resolver(B.OUT)
        self.base_r = res.resolve(BASE)
        self.res = res

    def base_file(self, logical):
        return self.res.file(self.base_r, logical)

    # -- species: the hack's numbers, Emerald's sprites -----------------------------------------
    def build_species(self, obtain):
        import tgxdata.hoenn_build as hb
        real = hb.build_hoenn_sprites
        hb.build_hoenn_sprites = lambda d, consts, out, em: __import__("collections").defaultdict(dict)
        try:
            super().build_species({BASE: obtain})
        finally:
            hb.build_hoenn_sprites = real
        sprites = {s["id"]: s["sprites"] for s in self.base_file("species")["species"]}
        for s in self.species:
            # The hack sets many second abilities to the first (Bulbasaur: Overgrow/Overgrow): one ability.
            s["abilities"] = list(dict.fromkeys(s["abilities"]))
            s["sprites"] = sprites[s["id"]]
            if s["id"] == "deoxys":
                s["note"] = C.DEOXYS_NOTE

    def build_locations(self):
        """Emerald's places, plus the Cave of Origin floors the hack links again (``build_all``
        builds with them taken off Emerald's unused maps)."""
        super().build_locations()
        for l in self.locations:
            for a in l["areas"]:
                if a["map"] in C.REUSED_MAPS:
                    a["name"] = C.REUSED_MAPS[a["map"]]

    def build_encounters(self):
        """Emerald's tables, with a note on each that the hack's encounter sheet gives otherwise."""
        super().build_encounters()
        todo = dict(C.SHEET_DIFFERS)
        for e in self.encounters:
            if e["variant"] != "default":
                continue
            for m in e["methods"]:
                note = todo.pop((e["area"], m["method"]), None)
                if note:
                    m["notes"] = (m["notes"] + " " + note) if m.get("notes") else note
        if todo:
            raise SystemExit(f"{GAME}: SHEET_DIFFERS names tables the build lacks: {sorted(todo)}")

    def prepare(self):
        super().prepare()
        # One slot has its levels reversed (Safari Zone NW, Good Rod Totodile 46-45); ChooseWildMonLevel
        # (src/wild_encounter.c) swaps them, so the table says what the game does.
        for t in self.wild:
            for m in t["methods"].values():
                for s in m["slots"]:
                    if s["min_level"] > s["max_level"]:
                        s["min_level"], s["max_level"] = s["max_level"], s["min_level"]

    def build_trainers(self):
        super().build_trainers()
        for t in self.trainers:
            const = "TRAINER_" + t["id"].upper()
            gone = {a for c, m in C.UNREACHABLE if c == const for a in [self.area_of(m)]}
            if gone and "other_areas" in t:
                t["other_areas"] = [a for a in t["other_areas"] if a not in gone]
                if not t["other_areas"]:
                    del t["other_areas"]

    # -- shared files ----------------------------------------------------------------------------
    def build_moves(self):
        """Every move as the hack has it. Names come from move_names.h, so a replaced slot gets the
        new move's id (MOVE_WEATHER_BALL_WATER -> weather_ball_water)."""
        d = self.d
        names = {k: v for k, v in self.p.move_names().items()}
        consts = d.consts()
        text = d.read("src/data/battle_moves.h")
        dtext = d.read("src/data/text/move_descriptions.h")
        desc_strings = {m.group(1): m.group(2) for m in re.finditer(r"const u8 (\w+)\[\]\s*=\s*_\(\s*((?:\"[^\"]*\"\s*)+)\)", dtext)}
        ptrs = {k.split("-")[0].strip(): v.strip() for k, v in designated_entries(dtext, r"gMoveDescriptionPointers\[[^\]]*\]\s*=")}
        base = {m["id"]: m for m in self.base_file("moves")["moves"]}
        out = []
        for key, body in designated_entries(text, r"gBattleMoves\[[^\]]*\]\s*="):
            if key == "MOVE_NONE":
                continue
            f = struct_fields(body)
            t = type_id(f["type"])
            flags = [const_to_id(x.strip(), "FLAG_") for x in f["flags"].split("|") if x.strip() not in ("0", "")]
            power = int(f["power"])
            mid = move_id(key)
            sym = ptrs.get(key)
            desc = " ".join(re.findall(r"\"([^\"]*)\"", desc_strings.get(sym, ""))).replace("\\n", " ") if sym else ""
            rec = OrderedDict(id=mid, num=consts[key], name=C.move_name(mid, titlecase(names[key])), type=t,
                              category="status" if power == 0 else ("special" if t in SPECIAL_TYPES else "physical"),
                              power=power, accuracy=int(f["accuracy"]), pp=int(f["pp"]), priority=int(f["priority"]),
                              target=const_to_id(f["target"], "MOVE_TARGET_"), effect=const_to_id(f["effect"], "EFFECT_"),
                              effect_chance=int(f["secondaryEffectChance"]), flags=flags,
                              description=self.B.clean_text(desc) or (base.get(mid) or {}).get("description", ""))
            out.append(rec)
        out.sort(key=lambda m: m["num"])
        self.moves = out
        self.move_ids = {m["id"] for m in out}

    def build_machines(self):
        tm = self.p.tmhm_order()
        out = []
        for item, mv in tm:
            kind = item[:2]
            out.append(OrderedDict(item=item, kind=kind, number=int(item[2:]), move=mv))
        out.sort(key=lambda r: (r["kind"] == "hm", r["number"]))
        self.machines = out

    def build_sets(self):
        """Smogon's ADV sets for Emerald, less the sets that use a move the hack replaced."""
        body = json.loads(json.dumps(self.base_file("sets")))
        gone = {m["id"] for m in self.base_file("moves")["moves"]} - self.move_ids
        dropped = 0
        for sp, sets in list(body["species"].items()):
            keep = [s for s in sets if not any(m in gone for slot in s.get("moves", []) for m in slot)]
            dropped += len(sets) - len(keep)
            if keep:
                body["species"][sp] = keep
            else:
                del body["species"][sp]
        self.sets = body
        self.sets_dropped = dropped

    # -- bosses -------------------------------------------------------------------------------------
    def boss_specs(self):
        return C.BOSSES

    def build_bosses(self):
        """As Emerald's, with the hack's boss list, notes and nuzlocke.app ids."""
        bosses = []
        for bid, name, kind, loc, tr, extra in C.BOSSES:
            specs = tr if isinstance(tr, list) else [(None, None, tr)]
            variants, area = [], None
            for starter, player, const in specs:
                t = self.trainer_by_const.get(const)
                if not t:
                    raise SystemExit(f"{GAME}: boss trainer {const} ({bid}) not found on any map")
                areas = [t["area"]] + t.get("other_areas", [])
                here = [a for a in areas if self.loc_of("MAP_" + a.upper()) == loc]
                if not here:
                    raise SystemExit(f"{GAME}: boss {bid}: {const} is not battled in {loc} ({areas})")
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
            if bid in C.NZSAV:
                rec["nzsav"] = C.NZSAV[bid]
            rec["level_cap"] = max(v["max_level"] for v in variants)
            rec["variants"] = variants
            bosses.append(rec)
        unknown = set(C.NZSAV) - {b["id"] for b in bosses}
        if unknown:
            raise SystemExit(f"{GAME}: NZSAV names unknown bosses {unknown}")
        self.bosses = bosses

    def build_timeline(self):
        from collections import defaultdict
        boss_after = defaultdict(list)
        for b in self.bosses:
            boss_after[C.BOSS_AFTER.get(b["id"], b["location"])].append(b["id"])
        timeline = []
        for l in self.locations:
            timeline.append({"type": "location", "id": l["id"]})
            for b in boss_after.pop(l["id"], []):
                timeline.append({"type": "boss", "id": b})
        if boss_after:
            raise SystemExit(f"{GAME}: bosses placed after unknown locations: {dict(boss_after)}")
        for i, t in enumerate(timeline):
            t["order"] = (i + 1) * 10
        order = {(t["type"], t["id"]): t["order"] for t in timeline}
        for l in self.locations:
            l["order"] = order[("location", l["id"])]
        for b in self.bosses:
            b["order"] = order[("boss", b["id"])]
        self.timeline = timeline

    # -- the whole game, in memory ------------------------------------------------------------------
    def files(self):
        B = self.B

        def doc(logical, **body):
            h = OrderedDict(schema_version=2, kind=logical)
            h.update(body)
            return h

        regions = [r for r in HC.REGION_NAMES if any(l["region"] == r for l in self.locations)]
        base_shared = {k: self.base_file(k) for k in SHARED}
        out = OrderedDict(
            species=doc("species", species=self.species),
            learnsets=doc("learnsets", learnsets=self.learnsets),
            tutors=doc("tutors", tutors=self.tutors),
            locations=doc("locations", regions=[{"id": r, "name": HC.REGION_NAMES[r]} for r in regions], locations=self.locations),
            encounters=doc("encounters", encounters=self.encounters),
            special_encounters=doc("special_encounters", special_encounters=self.special),
            items=doc("items", items=self.items),
            item_locations=doc("item_locations", item_locations=self.placements),
            trainers=doc("trainers", trainers=self.trainers),
            bosses=doc("bosses", bosses=self.bosses),
            types=base_shared["types"],
            moves=OrderedDict(list((k, v) for k, v in base_shared["moves"].items() if k != "moves") + [("moves", self.moves)]),
            abilities=base_shared["abilities"],
            machines=OrderedDict(list((k, v) for k, v in base_shared["machines"].items() if k != "machines") + [("machines", self.machines)]),
            sets=self.sets,
        )
        return out


def build_all(B, defines=None, bosses=True):
    """The whole game for the given defines (the lock's by default), in memory. The 1.0 build the
    cross-check reads has no SHF, so it is built without bosses."""
    L = K.lock()
    unused = HC.UNUSED_MAPS[BASE]
    HC.UNUSED_MAPS[BASE] = unused - set(C.REUSED_MAPS)
    try:
        return _build_all(B, defines or L["decomp"]["defines"], bosses)
    finally:
        HC.UNUSED_MAPS[BASE] = unused


def _build_all(B, defines, bosses):
    b = KaizoBuild(B, defines)
    b.prepare()
    b.build_locations()
    b.build_moves()
    b.build_machines()
    b.build_sets()
    obtain = b.obtainable()
    b.build_species(obtain)
    b.build_learnsets()
    b.build_encounters()
    b.build_special()
    b.build_items()
    b.build_tutors()
    b.build_trainers()
    if bosses:
        b.build_bosses()
        b.build_timeline()
    return b


def build(B):
    from .kaizo_xcheck import XCheck
    b = build_all(B)
    print(f"{GAME}: cross-checks")
    XCheck(build_all(B, ["EMERALD"], bosses=False), b).run(strict=True)
    files = b.files()
    out = B.OUT / "games" / GAME
    if out.exists():
        shutil.rmtree(out)
    (out / "patches").mkdir(parents=True)
    patches, ops = OrderedDict(), OrderedDict()
    for logical in PATCHABLE + SHARED:
        patch = diff_patch(logical, b.base_file(logical), files[logical])
        if patch is None:
            continue
        B.dump(out / "patches" / f"{logical}.json", patch)
        patches[logical] = f"patches/{logical}.json"
        ops[logical] = "replace" if "replace" in patch else "upsert"
    B.dump(out / "game.json", C.game_json(b, patches))
    print(f"{GAME}: patches " + ", ".join(f"{k}={v}" for k, v in ops.items()))
    print(f"{GAME}: species={len(b.species)}, encounter_tables={len(b.encounters)}, special={len(b.special)}, "
          f"trainers={len(b.trainers)}, bosses={len(b.bosses)}, items={len(b.items)}, item_locations={len(b.placements)}; "
          f"{b.sets_dropped} Smogon sets dropped for replaced moves")
    for w in b.warnings:
        print("  warning:", w)
    return b
