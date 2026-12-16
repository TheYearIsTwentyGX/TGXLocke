"""Builds Run & Bun (dekzeh, v1.07) as an overlay on Emerald.

Run & Bun is closed source. ``tgxdata/runbun.py`` synthesizes a source tree from what the hack
publishes (its data headers dropped into the pokeemerald-expansion release they were cut from),
so ``hack_build.HackBuild`` reads the species, learnsets, evolutions, moves, abilities and wild
tables exactly as it does for the open hacks. What the tree cannot give, because the maps and
scripts are still Emerald's, comes from the hack's documents:

- every trainer, from ``Trainer Battles.txt`` (exact sets), cross-checked Pokémon by Pokémon
  against the two damage calculators (dekzeh/calc and SylmarDev/syl-rnb-calc), which also give
  the IVs the doc omits;
- the level caps and rules, from ``Mechanic Changes.txt``;
- the TM list, item placements and move tutors, from the ``Item Locations`` sheet;
- gifts, statics, trades, fossils, roamers and the Game Corner, from the ``Pokémon Locations``
  sheet, whose encounter tables are also compared with the wild table file;
- the story order and gates, from ``runbun_curated.py`` (the doc's order, checked against
  nuzlocke.app's ``emrunbun`` route list).

Emerald's script-read items, marts, trainers and gifts are dropped: they are not Run & Bun's.
Key items keep Emerald's placements (the docs do not move them), less the rods the hack removed.
"""

import difflib
import json
import re
from collections import Counter, OrderedDict, defaultdict

from . import cdata
from . import hoenn_curated as HC
from . import runbun as R
from . import runbun_curated as C
from .expansion import ExpansionSource, lower_id, machine_order
from .hack_build import GEN6_MECHANICS, HACK_BOSS_AFTER, HACK_BOSSES, HACK_NZSAV, HACKS, HackBuild
from .pokemon import item_id

GID = "run_and_bun"
STAT_KEYS = {"hp": "hp", "at": "atk", "df": "def", "sa": "spa", "sd": "spd", "sp": "spe"}
IV_ORDER = ["hp", "atk", "def", "spe", "spa", "spd"]


def snake(s):
    s = s.replace("♂", " m").replace("♀", " f").replace("&", " and ").replace("é", "e")
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


# --------------------------------------------------------------------------- source

class RunBunSource(ExpansionSource):
    """The synthesized tree. Machines come from the Item Locations sheet (the hack renumbered every TM);
    learnsets from the hack's teachable learnsets, which hold its TM, HM and tutor moves in one list."""

    def __init__(self, root, tm_labels):
        super().__init__(root, "legacy")
        self.tm_labels = tm_labels

    def tmhm(self):
        if "tmhm" in self._tu:
            return self._tu["tmhm"]
        consts = {}
        for n in sorted((n for n in self.c.values if re.match(r"ITEM_(TM|HM)\d+_\w+$", n)), key=lambda n: self.c.values[n]):
            m = re.match(r"ITEM_(TM|HM)(\d+)_", n)
            consts.setdefault(f"{m.group(1).lower()}{int(m.group(2)):02d}", n)
        names = {R.key(m["name"]): m["id"] for m in self.moves()}
        names.update({R.key(m["id"]): m["id"] for m in self.moves()})  # 1.3.0 abbreviates long names ("BreakngSwipe")
        out = []
        for label in self.tm_labels:
            m = re.match(r"(TM|HM)(\d+)\s+(.+?)\s*$", label)
            item = f"{m.group(1).lower()}{int(m.group(2)):02d}"
            mv = names.get(R.key(m.group(3)))
            if not mv or item not in consts:
                raise SystemExit(f"run & bun: Item Locations has {label!r}, which the data cannot place")
            out.append((item, mv, consts[item]))
        self._tu["tmhm"] = out
        return out

    def learnsets(self, consts):
        text = self.tu("src/pokemon.c")
        rev_m, rev_s = self.c.reverse("MOVE_"), self.c.reverse("SPECIES_")
        lu_tables = {n: cdata.parse_init(t) for n, t in cdata.all_tables(text, r"struct LevelUpMove").items()}
        u16 = cdata.all_tables(text, r"u16")

        def mv(e):
            n = rev_m.get(self.c.eval(e))
            return lower_id(n, "MOVE_") if n and n not in ("MOVE_NONE", "MOVE_UNAVAILABLE") else None

        def level_up(sym):
            out = []
            for x in lu_tables.get(sym, []):
                if isinstance(x, dict) and "move" in x:
                    m = mv(x["move"])
                    if m and self.c.eval(x["move"]) != 0xFFFF:
                        out.append([self.num(x["level"]), m])
            return out

        def pointers(table):
            return {rev_s.get(self.c.eval(k)): v.ident() for k, v in self.table("src/pokemon.c", table).items()}

        lu_ptr, teach_ptr = pointers("gLevelUpLearnsets"), pointers("gTeachableLearnsets")
        tm_moves = {m: item for item, m, _ in self.tmhm()}
        eggs = self._legacy_egg_moves()
        out = {}
        for const in consts:
            sym = teach_ptr.get(const)
            teach = [m for m in (mv(x) for x in cdata.parse_init(u16[sym])) if m] if sym in u16 else []
            machines = sorted({tm_moves[m] for m in teach if m in tm_moves}, key=machine_order)
            out[const] = OrderedDict(level_up=level_up(lu_ptr.get(const)), machines=machines,
                                     tutor=[m for m in teach if m not in tm_moves], egg=eggs.get(const, []))
        return out

    def parties(self):
        return {}  # Emerald's parties: every trainer comes from Trainer Battles.txt instead

    def starters(self):
        return ["SPECIES_" + s.upper() for s in C.STARTERS]


# --------------------------------------------------------------------------- the build

class RunBunBuild(HackBuild):
    def __init__(self, B, lock):
        self.docs = R.docs()
        self.sheets = R.sheets()
        tm_rows = self.sheets["Item Locations"]["TMHMs and Move Tutors"]
        labels = [r[0] for r in tm_rows if r and re.match(r"(TM|HM)\d+ ", r[0])]
        root = R.tree()
        self.B = B
        self.gid = GID
        self.cfg = dict(HACKS[GID])
        self.game = "emerald"
        self.lock_key = "run_and_bun"
        self.title = self.cfg["name"]
        self.lock = lock
        self.src = RunBunSource(root, labels)
        from .hack_build import ExpansionDecomp, ExpansionWorld
        self.d = ExpansionDecomp(root, self.src)
        self.items_raw = self.src.items()
        self.w = ExpansionWorld(self.d, None)
        self.w.feebas = lambda: None  # no source places Feebas tiles in Run & Bun
        self.out = B.OUT / "games" / GID
        self.warnings = []
        self.legendary = set()
        self.report = OrderedDict()
        self.status = "complete"

    # -- prepare ---------------------------------------------------------------
    def prepare(self):
        super().prepare()
        s = self.src
        names = s.species_names()
        species = [{"id": s.species_id(c), "name": names.get(c) or ""} for c in s.species_table()]
        items = [{"id": s.item_id(c), "name": it["english"]} for c, it in self.items_raw.items() if it["english"]]
        self.N = R.Names(species, s.moves(), items, s.abilities())
        caps = R.parse_caps(self.docs["Mechanic Changes.txt"])
        unknown = [l for l, _ in caps if l not in C.CAP_LABELS]
        if unknown or len(caps) != len(C.CAP_LABELS):
            raise SystemExit(f"run & bun: level caps changed: {unknown or caps}")
        self.cfg["caps"] = [(("boss", C.CAP_LABELS[l]), lvl, l) for l, lvl in caps]
        self.caps_doc = caps
        HACK_BOSS_AFTER[GID] = {b: loc for loc, bs in C.ORDER for b in bs}
        HACK_NZSAV[GID] = {b[0]: b[6] for b in C.BOSSES}
        HACK_BOSSES[GID] = lambda build: build._specs

    # -- locations ---------------------------------------------------------------
    def build_locations(self):
        super().build_locations()
        ids = [l for l, _ in C.ORDER]
        missing = [l for l in ids if l not in self.loc_by_id]
        if missing:
            raise SystemExit(f"run & bun: ORDER names unknown locations {missing}")
        locs = [self.loc_by_id[i] for i in ids] + [l for l in self.locations if l["id"] not in ids]
        badge_of = {b[0]: b[5].get("badge") for b in C.BOSSES}
        gate = None
        for lid, bosses in C.ORDER:
            l = self.loc_by_id[lid]
            if lid in C.GATE_OVERRIDES:
                req = list(C.GATE_OVERRIDES[lid])
                if gate and not any(r.startswith(("badge:", "boss:")) for r in req):
                    req.insert(0, gate)
            else:
                req = ([gate] if gate else []) + [r for r in l["requires"] if not r.startswith("badge:")]
            l["requires"] = req
            if lid in C.POSTGAME_FALSE:
                l["postgame"] = False
            for b in bosses:
                gate = f"badge:{badge_of[b]}" if badge_of.get(b) else f"boss:{b}"
        self.locations = locs
        self.loc_order = {l["id"]: i for i, l in enumerate(locs)}

    # -- encounters ---------------------------------------------------------------
    def build_encounters(self):
        # Tables the hack blanked (one leftover species, the other slots SPECIES_NONE: Safari Zone's Emerald-only
        # areas, Artisan Cave, a Magma Hideout room, Altering Cave's Mystery Gift sets): none is on the sheet.
        blank = []
        for t in self.wild:
            for k in list(t["methods"]):
                if any(x["species"] == "none" for x in t["methods"][k]["slots"]):
                    del t["methods"][k]
                    blank.append(f"{t['map']} {k}")
        self.wild = [t for t in self.wild if t["methods"]]
        self.report["blanked_tables_dropped"] = blank
        super().build_encounters()
        for e in self.encounters:
            for m in e["methods"]:
                if m["method"] == "land" and any(self.map_of_area(e["area"]) == c for c in C.LAND_REQUIRES_DROP):
                    m["requires"] = [r for r in m["requires"] if r not in HC.LAND_REQUIRES.get(self.map_of_area(e["area"]), [])]
                    m.pop("notes", None)
                add = C.LAND_REQUIRES_ADD.get(self.map_of_area(e["area"]))
                if m["method"] == "land" and add:
                    m["requires"] = list(dict.fromkeys(m["requires"] + add[0]))
                    m["notes"] = add[1]
        self.cross_check_wild()

    def map_of_area(self, area):
        for l in self.locations:
            for a in l["areas"]:
                if a["id"] == area:
                    return a["map"]
        return None

    def cross_check_wild(self):
        """Compare every table of the hack's wild file with the official Pokémon Locations sheet. A sheet column
        that matches no table exactly is set beside the table it matches best, and each method where they
        differ gets a note naming what the sheet says."""
        sheet = R.parse_encounter_sheet(self.sheets["Pokémon Locations"]["Encounter Tables"])
        sheet_tabs = OrderedDict()
        for place, methods in sheet.items():
            t = {}
            for m, rows in methods.items():
                if m in ("other", "underwater"):
                    continue
                c = Counter()
                for rate, _, sp in rows:
                    c[self.N.sp(sp, f"Pokémon Locations: {place}")] += rate
                t[m] = {k: round(v) for k, v in c.items()}
            if t:
                sheet_tabs[place] = t
        mine = OrderedDict()
        for e in self.encounters:
            if e["variant"] != "default":
                continue
            mine[e["area"]] = {m["method"]: {x["species"]: x["rate"] for x in m["species"]} for m in e["methods"]}
        exact, near = 0, []
        for place, t in sheet_tabs.items():
            if any(v == t for v in mine.values()):
                exact += 1
                continue
            area, best = max(mine.items(), key=lambda kv: sum(1 for m in t if kv[1].get(m) == t[m]))
            same = sum(1 for m in t if best.get(m) == t[m])
            if not same:
                raise SystemExit(f"run & bun: the sheet's {place!r} table matches no wild table")
            for e in self.encounters:
                if e["area"] != area or e["variant"] != "default":
                    continue
                for m in e["methods"]:
                    if m["method"] in t and t[m["method"]] != best.get(m["method"]):
                        theirs = ", ".join(f"{self.species_by_id[s]['name']} {r}%" for s, r in sorted(t[m["method"]].items(), key=lambda kv: -kv[1]))
                        m["notes"] = (f"The official Pokémon Locations sheet gives {theirs}. These rates are the hack's own "
                                      "wild encounter file (dekzeh/runandbundex), released with 1.07.")
                        near.append(f"{place}: {m['method']}")
        self.N.check()
        self.report["wild_tables_matching_sheet"] = f"{exact} of {len(sheet_tabs)} sheet tables equal a wild table; differ: {near}"

    # -- species ---------------------------------------------------------------
    def obtainable(self):
        s = set()
        for t in self.wild:
            for m in t["methods"].values():
                s |= {x["species"] for x in m["slots"]}
        s |= set(C.STARTERS) | set(C.ROAMERS) | set(C.FOSSILS) | {"treecko", "torchic", "mudkip"}
        for opts in C.GAME_CORNER.values():
            s |= set(opts)
        for _, _, offered in C.TRADES:
            s |= set(offered)
        for place, kind, lvl, sp in self.sheet_specials():
            s.add(sp)
        return s

    def select_species(self):
        """Emerald's selection, plus every form a trainer in Trainer Battles.txt uses (Furfrou's trims and the like)."""
        super().select_species()
        s = self.src
        table, sprites = s.species_table(), s.sprite_sources()
        extra = []
        for sec in R.parse_trainer_battles(self.docs["Trainer Battles.txt"]):
            for b in sec["battles"]:
                for m in b["mons"]:
                    sid = self.N.sp(m["species"], f"{sec['place']}: {b['title']}")
                    const = "SPECIES_" + (sid or "").upper()
                    if sid and sid not in self.dex_ids and const in table and const in sprites and const not in extra:
                        extra.append(const)
        self.N.check()
        if extra:
            order = {c: i for i, c in enumerate(table)}
            natdex = s.natdex()
            self.species_consts = sorted(set(self.species_consts) | set(extra), key=lambda c: (natdex.get(c, 0), order[c]))
            self.dex_ids |= {s.species_id(c) for c in extra}
        self.report["forms_added_for_trainers"] = [s.species_id(c) for c in extra]

    def sheet_specials(self):
        """[(sheet place, gift/static, level, species id)] from the encounter sheet's "Other" rows."""
        out = []
        sheet = R.parse_encounter_sheet(self.sheets["Pokémon Locations"]["Encounter Tables"])
        for place, methods in sheet.items():
            for text in methods.get("other", []):
                m = re.match(r"^(\d+)(?:\.0)? (Gift|Static) (.+)$", text)
                if not m:
                    raise SystemExit(f"run & bun: cannot read the sheet's {place} entry {text!r}")
                sp = self.N.sp(m.group(3), place) if hasattr(self, "N") else None
                out.append((place, m.group(2).lower(), int(m.group(1)), sp))
        return out

    # -- trainers ---------------------------------------------------------------
    def split_title(self, title):
        for cls in sorted(C.CLASSES, key=len, reverse=True):
            if title == cls or title.startswith(cls + " "):
                name = title[len(cls):].strip()
                return cls, name or cls.split()[-1]
        raise SystemExit(f"run & bun: no trainer class for {title!r}")

    def calc_sets(self):
        """Doc line -> [(calc key, label, set)]: the calculators' sets for each Pokémon of Trainer Battles.txt.

        Both calculators list the trainers in the doc's order, so the two sequences of (species, level) are
        aligned first. A Pokémon the alignment misses (the calculators order some battles differently) is
        matched when a calculator has a set equal to it in every field the doc gives."""
        def canon(name):  # the calculators list a Mega or Primal by that form, the doc by the species holding the stone;
            base = re.sub(r"-(Mega(-[XY])?|Primal)$", "", name.strip())  # and they name other forms apart (Zygarde, Zygarde_50_Power_Construct):
            sid = self.N.sp(base)  # so Pokémon are aligned by National Dex number, and doc_mon notes what then differs
            self.N.unknown.pop(f"species {base!r}", None)
            if sid is None and "-" in base:  # a form the dex names otherwise (Calyrex-Ice, Aegislash-Blade): by its species
                head = base.split("-")[0]
                sid = self.N.sp(head)
                self.N.unknown.pop(f"species {head!r}", None)
            spec = self.species_by_id.get(sid)
            return spec["dex"] if spec else sid or R.key(base)

        def sig(sp, lvl, item, nature, ability, moves):
            return (canon(sp), lvl, R.key(item or ""), R.key(nature or ""), R.key(ability or ""),
                    tuple(self.N.mv(x) or R.key(x) for x in moves))

        doc = [m for s in self.sections for b in s["battles"] for m in b["mons"]]
        dsig = [(canon(m["species"]), m["level"]) for m in doc]
        out = defaultdict(list)
        for key in ("calc", "calc_fork"):
            cm = R.calc_mons(R.parse_setdex(R.repo_text(key, "src/js/data/sets/gen8.js")))
            csig = [(canon(sp), s["level"]) for _, _, sp, s in cm]
            hit = set()
            for a, b, n in difflib.SequenceMatcher(None, dsig, csig, autojunk=False).get_matching_blocks():
                for k in range(n):
                    out[doc[a + k]["line"]].append((key, cm[b + k][0], cm[b + k][3], cm[b + k][2]))
                    hit.add(a + k)
            exact = defaultdict(list)
            for label, _, sp, s in cm:
                exact[sig(sp, s["level"], s.get("item"), s.get("nature"), s.get("ability"), s.get("moves", []))].append((label, s, sp))
            extra = 0
            for i, m in enumerate(doc):
                if i in hit or not m["moves"]:
                    continue
                found = exact.get(sig(m["species"], m["level"], m["item"], m["nature"], m["ability"], m["moves"]))
                if found:
                    out[m["line"]].append((key, found[0][0], found[0][1], found[0][2]))
                    extra += 1
            self.report[f"{key}_matched"] = f"{len(hit)} aligned in order, {extra} more by an identical set, of {len(doc)}"
        return out

    def doc_mon(self, m, ctx, calc, notes):
        sp = self.N.sp(m["species"], ctx)
        spec = self.species_by_id.get(sp)
        if spec is None:
            raise SystemExit(f"run & bun: {ctx}: species {m['species']} ({sp}) is not in the dex")
        moves = [self.N.mv(x, ctx) for x in m["moves"]]
        rec = OrderedDict(species=sp, level_spec=("abs", m["level"]), moves=[x for x in moves if x], moves_custom=bool(moves))
        ivs = {k: 31 for k in IV_ORDER}
        sets = calc.get(m["line"], [])
        for key, label, s, calc_sp in sets:
            for k, v in (s.get("ivs") or {}).items():
                ivs[STAT_KEYS[k]] = v
            mega = "-Mega" in calc_sp or "-Primal" in calc_sp  # the calculator gives a Mega its Mega ability; the doc, the holder's own
            if not mega and R.key(s.get("ability") or "") != R.key(m["ability"]):
                notes.append(f"{spec['name']}'s ability is {m['ability']} in Trainer Battles.txt (used here) and "
                             f"{s.get('ability')} in the damage calculator.")
            if m["moves"] and [self.N.mv(x, ctx) for x in s.get("moves", [])] != rec["moves"]:
                notes.append(f"{spec['name']}'s moves differ in the damage calculator ({', '.join(s.get('moves', []))}).")
            if R.key(s.get("item") or "") != R.key(m["item"] or "") or R.key(s.get("nature") or "") != R.key(m["nature"]):
                notes.append(f"{spec['name']}'s item or nature differ in the damage calculator ({s.get('item')}, {s.get('nature')}).")
        if not moves and not self.learnsets[sp]["level_up"]:
            notes.append(f"{spec['name']} has no moves: the doc gives it level-up moves, and its level-up learnset is "
                         "empty in the hack's data, so it can only Struggle.")
        rec["iv"] = 31
        if len(set(ivs.values())) > 1:
            rec["ivs"] = ivs
        rec["ability"] = self.N.ability(m["ability"], ctx)
        rec["nature"] = snake(m["nature"])
        gb = spec["gender_ratio_byte"]
        rec["gender"] = None if gb == 255 else "male" if gb == 0 else "female" if gb == 254 else None
        if m["item"]:
            it = self.N.item(m["item"], ctx)
            if it:
                rec["held_item"] = it
        return rec, bool(sets)

    def cross_check_learnsets(self):
        """Compare each species' level-up moves with the official "Learnset, Evolution Methods and Abilities.txt"."""
        lines = self.docs["Learnset, Evolution Methods and Abilities.txt"].splitlines()
        doc, cur = {}, None
        for i, line in enumerate(lines):
            m = re.match(r"Lv\.\s*(\d+)\s+(.+)$", line.strip())
            if m and cur is not None:
                doc[cur].append((int(m[1]), m[2].strip()))
            elif line.strip() and i + 1 < len(lines) and lines[i + 1].strip().startswith("Lv."):
                cur = line.strip()
                doc[cur] = []
        same, differ = 0, []
        for name, moves in doc.items():
            sid = self.N.sp(name)
            self.N.unknown.pop(f"species {name!r}", None)
            if sid not in self.learnsets:
                differ.append(f"{name}: not in the data")
                continue
            theirs = sorted((lv, self.N.mv(mv, f"learnsets: {name}")) for lv, mv in moves)
            if theirs == sorted(tuple(x) for x in self.learnsets[sid]["level_up"]):
                same += 1
            else:
                differ.append(name)
        self.report["learnsets_matching_doc"] = f"{same} of {len(doc)} documented species have the doc's level-up moves; differ: {differ}"

    def build_trainers(self):
        self.cross_check_learnsets()
        self.sections = R.parse_trainer_battles(self.docs["Trainer Battles.txt"])
        calc = self.calc_sets()
        out, by_key, used = [], {}, set()
        self.allies = {}
        unchecked = 0
        for sec in self.sections:
            place = sec["place"]
            if place not in C.SECTION_MAPS:
                raise SystemExit(f"run & bun: Trainer Battles.txt section {place!r} has no map in runbun_curated.SECTION_MAPS")
            weather = place.split(", ", 1)[1] if ", " in place else None
            nth = Counter()
            for b in sec["battles"]:
                nth[b["title"]] += 1
                k = (place, b["title"], nth[b["title"]])
                if k in C.ALLIES:
                    self.allies[k] = b
                    continue
                mapc = C.BATTLE_MAPS.get(k, C.SECTION_MAPS[place])
                loc, area = self.loc_of(mapc), self.area_of(mapc)
                if loc is None:
                    raise SystemExit(f"run & bun: {mapc} ({place}) is on no location")
                cls, name = self.split_title(b["title"])
                notes, missing = [], []
                party = []
                for m in b["mons"]:
                    rec, ok = self.doc_mon(m, f"{place}: {b['title']}", calc, notes)
                    if not ok:
                        missing.append(self.species_by_id[rec["species"]]["name"])
                    party.append(rec)
                if len(missing) == len(party):
                    unchecked += 1
                    notes.append("Not in the damage calculators' trainer sets: from Trainer Battles.txt alone, with IVs of 31 assumed.")
                elif missing:
                    unchecked += 1
                    notes.append(f"Not in the damage calculators' trainer sets: {', '.join(missing)}, from Trainer Battles.txt alone "
                                 "with IVs of 31 assumed.")
                if b["partner"]:
                    pcls, pname = self.split_title(b["partner"])
                    name = f"{name} & {pname}"
                    notes.insert(0, f"A double battle against {b['title']} and {b['partner']} together (the second's Pokémon "
                                    f"from {self.species_by_id[party[b['split']]['species']]['name']} on).")
                if weather:
                    notes.append(f"{weather[0].upper()}{weather[1:]} ({place.split(',')[0]}).")
                notes = list(sec["notes"]) + b["notes"] + notes
                base = tid = snake(f"{name}_{area}")
                n = 2
                while tid in used:
                    tid, n = f"{base}_{n}", n + 1
                used.add(tid)
                rec = OrderedDict(id=tid, name=name, class_id=snake(cls), class_name=cls, location=loc, area=area,
                                  double_battle=b["double"], is_boss=False, items=[], max_level=max(m["level"] for m in b["mons"]),
                                  party=party)
                if notes:
                    rec["notes"] = " ".join(dict.fromkeys(notes))
                rec["_boss_trainer"] = b["boss"]
                rec["_class"] = cls
                rec["_doc"] = b
                out.append(rec)
                by_key[k] = rec
        self.report["trainers_unchecked"] = unchecked
        self.trainers = out
        self.trainer_by_key = by_key
        self._lu = {sid: [(l, m) for l, m in v["level_up"]] for sid, v in self.learnsets.items()}
        self.make_boss_specs()
        out.sort(key=lambda r: (self.loc_order[r["location"]], r["area"], r["id"]))
        for t in out:
            t.pop("_doc", None)

    def rival_starter(self, rec):
        """The player's starter for one of May's teams: the one whose line she leads against it."""
        for st, line in C.RIVAL_LINE.items():
            if any(m["species"] in line for m in rec["party"]):
                return st
        raise SystemExit(f"run & bun: rival team {rec['id']} has no starter line")

    def make_boss_specs(self):
        specs, self.trainer_by_const = [], {}
        marked = {k for k, t in self.trainer_by_key.items() if t["_doc"]["boss"]}
        claimed = set()
        for bid, name, kind, section, titles, extra, _nz in C.BOSSES:
            keys = [(section, t, 1) if isinstance(t, str) else (section, t[0], t[1]) for t in titles]
            for k in keys:
                if k not in self.trainer_by_key:
                    raise SystemExit(f"run & bun: boss {bid}: no battle {k} in Trainer Battles.txt")
            notes = []
            ext = {k: v for k, v in extra.items() if k in ("badge", "gym")}
            if extra.get("rival"):
                n = sum(1 for k in self.trainer_by_key if k[0] == section and k[1] == titles[0])
                variants = []
                for i in range(1, n + 1):
                    t = self.trainer_by_key[(section, titles[0], i)]
                    t["is_boss"] = True
                    claimed.add((section, titles[0], i))
                    const = f"RB:{t['id']}"
                    self.trainer_by_const[const] = t
                    variants.append((self.rival_starter(t), None, const))
                if sorted(v[0] for v in variants) != sorted(C.STARTERS):
                    raise SystemExit(f"run & bun: boss {bid}: rival teams for {[v[0] for v in variants]}")
                notes.append("You face Brendan or May, whichever you did not pick, with the same team.")
                tr = sorted(variants, key=lambda v: C.STARTERS.index(v[0]))
            else:
                parts = [self.trainer_by_key[k] for k in keys]
                claimed |= set(keys)
                for p in parts:
                    p["is_boss"] = True
                if len(parts) == 1:
                    const = f"RB:{parts[0]['id']}"
                    self.trainer_by_const[const] = parts[0]
                else:
                    rec = OrderedDict(parts[0])
                    rec["id"] = "_and_".join(p["id"] for p in parts)
                    rec["name"] = " & ".join(p["name"] for p in parts)
                    rec["party"] = [m for p in parts for m in p["party"]]
                    rec["max_level"] = max(p["max_level"] for p in parts)
                    rec["is_boss"] = True
                    if extra.get("multi"):
                        rec["double_battle"] = True
                        steven = next(b for k, b in self.allies.items() if k[0] == section)
                        team = ", ".join(f"{self.species_by_id[self.N.sp(m['species'])]['name']} Lv{m['level']}" for m in steven["mons"])
                        rec["notes"] = (f"A multi battle: {parts[0]['name']} and {parts[1]['name']} together against you and Steven "
                                        f"({team}).")
                    else:
                        rec["notes"] = ("Fought one after the other, with no healing in between: "
                                        + " and ".join(f"{p['class_name']} {p['name']}" for p in parts) + ".")
                    rec.pop("_doc", None)
                    self.trainers.append(rec)
                    const = f"RB:{rec['id']}"
                    self.trainer_by_const[const] = rec
                tr = const
            if extra.get("doubles_choice"):
                notes.append(C.DOUBLES_CHOICE_NOTE)
                ext["optional"] = True
            elif kind == "elite_four":
                notes.append(C.DOUBLES_CHOICE_NOTE)
            if extra.get("notes"):
                notes.append(extra["notes"])
            if notes:
                ext["notes"] = " ".join(notes)
            specs.append((bid, name, kind, None, tr, ext))
        unclaimed = sorted(marked - claimed)
        if unclaimed:
            raise SystemExit(f"run & bun: battles marked [Boss] that no boss uses: {unclaimed}")
        self._specs = specs
        self._boss_specs = specs

    def build_bosses(self):
        super().build_bosses()
        loc_of_boss = {}
        for b in self.bosses:
            loc_of_boss[b["id"]] = b["location"]

    # -- special encounters ---------------------------------------------------------------
    def main_area(self, loc):
        return self.loc_by_id[loc]["areas"][0]["id"]

    def place_of(self, text):
        """A location id for a place named in sheet text ("Route 119", "Lilycove City"), or None."""
        m = re.search(r"Routes? (\d{3})", text)
        hits = []
        if m:
            hits.append((m.start(), f"route_{m.group(1)}"))
        for word, lid in C.PLACE_WORDS.items():
            i = text.find(word)
            if i >= 0:
                hits.append((i - len(word) / 1000, lid))
        if not hits:
            return None
        return min(hits)[1]

    def build_special(self):
        out = []
        sm = self.cfg["starter_map"]
        start = self.loc_of(sm)

        def rec(id_, type_, name, loc, notes, requires=(), **kw):
            r = OrderedDict(id=id_, type=type_, name=name, location=loc, area=self.main_area(loc) if loc else None)
            r.update(kw)
            r["requires"] = list(dict.fromkeys(list(self.loc_by_id[loc]["requires"] if loc else []) + list(requires)))
            r["notes"] = notes
            return r

        names = lambda ids: ", ".join(self.species_by_id[x]["name"] for x in ids)  # noqa: E731
        out.append(rec("starter", "starter", "Starter Pokémon", start,
                       f"Chosen at the start of the game: {names(C.STARTERS)}. Lv. 5 as in Emerald (no document gives it).",
                       species_options=list(C.STARTERS), level=5, choice_group="starter",
                       source={"doc": "nuzlocke.app routes/emrunbun.txt (Starter)"}))
        ids = set()
        place_loc = {}
        for place, kind, lvl, sp in self.sheet_specials():
            loc = self.place_of(place)
            if loc is None or sp not in self.species_by_id:
                raise SystemExit(f"run & bun: special {kind} {sp} at {place!r} cannot be placed")
            place_loc[place] = loc
            sid = f"{sp}_{kind}_{loc}"
            nm = f"{self.species_by_id[sp]['name']} ({'gift' if kind == 'gift' else place})"
            req, notes = [], f"A {'gift' if kind == 'gift' else 'one-time static encounter'} at {place} (Pokémon Locations sheet)."
            if sp == "castform":
                req = ["boss:shelly_weather_institute"]
                notes += " It holds a Life Orb (Item Locations, Held Items)."
            r = rec(sid, kind, nm, loc, notes, req, species=sp, level=lvl, source={"doc": f"Pokémon Locations: Encounter Tables ({place})"})
            if self.species_by_id[sp].get("legendary") or sp in self.legendary:
                r["legendary"] = True
            out.append(r)
            ids.add(sid)
        out.append(rec("lavaridge_egg", "egg", "Egg (random Hoenn starter)", "lavaridge_town",
                       f"An Egg holding one of {names(['treecko', 'torchic', 'mudkip'])} at random (Pokémon Locations, Other). "
                       "It hatches at Lv. 5 (EGG_HATCH_LEVEL).",
                       species_options=["treecko", "torchic", "mudkip"], level=5, choice_group="lavaridge_egg",
                       source={"doc": "Pokémon Locations: Other (Gifts)"}))
        for badge, opts in C.GAME_CORNER.items():
            boss = next(b[0] for b in C.BOSSES if b[5].get("badge") == badge)
            out.append(rec(f"game_corner_{badge}", "game_corner", f"Game Corner prize ({badge.capitalize()} Badge)", "mauville_city",
                           f"Unlocked by the {badge.capitalize()} Badge; the prize is one of {names(opts)} at random "
                           "(Pokémon Locations, Game Corner). The sheet gives no price or level.",
                           [f"badge:{badge}"], species_options=list(opts), level=None, choice_group=f"game_corner_{badge}",
                           source={"doc": "Pokémon Locations: Game Corner"}))
            assert boss
        for loc, wanted, offered in C.TRADES:
            for want, give in zip(wanted, offered):
                out.append(rec(f"trade_{give}", "trade", f"Trade: {self.species_by_id[give]['name']}", loc,
                               f"Give {self.species_by_id[want]['name']}, get {self.species_by_id[give]['name']} "
                               "(Pokémon Locations, Other). The sheet gives no nickname, IVs or nature.",
                               species=give, level=None, requested_species=want, choice_group=f"trade_{loc}",
                               source={"doc": "Pokémon Locations: Other (Trades)"}))
        for sp in C.FOSSILS:
            r = rec(f"fossil_{sp}", "fossil", f"{self.species_by_id[sp]['name']} (fossil)", "rustboro_city",
                    "Revived at the Devon Corporation in Rustboro City. Mirage Tower holds one fossil at random; the Desert "
                    "Underpass holds every other one, but the Fossilized Drake and Dino (Pokémon Locations, Other). "
                    "No document gives the revived level.",
                    self.loc_by_id["desert_underpass"]["requires"], species=sp, level=None,
                    obtained_at="desert_underpass", source={"doc": "Pokémon Locations: Other (Fossils)"})
            out.append(r)
        routes = [f"route_{n}" for n in C.ROAM_ROUTES]
        for sp in C.ROAMERS:
            out.append(OrderedDict(id=f"roamer_{sp}", type="roamer", name=f"Roaming {self.species_by_id[sp]['name']}", location=None,
                                   roam_locations=routes, roam_areas=[self.main_area(r) for r in routes], species=sp, level=None,
                                   requires=["boss:archie_seafloor_cavern"], legendary=True,
                                   notes="Roams Routes 110, 111 and 117 to 134 after the story event at Sootopolis City "
                                         "(Pokémon Locations, Other). No document gives its level.",
                                   source={"doc": "Pokémon Locations: Other (Roaming)"}))
        order = lambda r: self.loc_order.get(r["location"], len(self.loc_order))  # noqa: E731
        out.sort(key=order)
        self.special = out

    # -- items ---------------------------------------------------------------
    def build_items(self):
        super().build_items()
        item_ids = {i["id"] for i in self.items}
        vanilla = self.placements
        keep_keys = {i["id"] for i in self.items if i["key_item"]} - {"old_rod", "good_rod", "super_rod"}
        out = [p for p in vanilla if p["item"] in keep_keys and p["method"] != "mart"]
        for p in out:
            p.setdefault("notes", "Placed as in Emerald: the Run & Bun documents do not move key items.")
        out.append(OrderedDict(item="super_rod", quantity=1, method="gift", location="dewford_town", area=self.main_area("dewford_town"),
                               requires=list(self.loc_by_id["dewford_town"]["requires"]),
                               hint="Assumed: the Dewford Town fisherman who gives the Old Rod in Emerald",
                               notes="No Run & Bun document says where the Super Rod is (the Old and Good Rods were removed); "
                                     "its fishing tables are listed from Littleroot Town on.",
                               source={"doc": "Mechanic Changes.txt (rods)"}))
        unplaced = []
        sh = self.sheets["Item Locations"]

        def add(item, text, tab, place_text=None, quantity=1):
            sentences = []
            for x in [x.strip() for x in re.split(r"(?<=\.)(?<!Mt\.)\s+", text) if x.strip()]:
                own = re.match(r"(Sold|Given|Trade|Held)\b", x) or self.place_of(x)
                if sentences and (place_text or not own):  # "Second Floor. Accessible by dropping down the holes."
                    sentences[-1] += " " + x
                else:
                    sentences.append(x)
            for sentence in sentences:
                if "Unavailable" in sentence or "Possible to permanently miss" == sentence.rstrip("."):
                    continue
                low = sentence.lower()
                method = "mart" if "sold at" in low else "gift" if any(w in low for w in ("given", "trade with", "swap", "held by")) \
                    else "hidden" if "(hidden" in low else "item_ball"
                req, giver = [], None
                for g, boss in C.GIVERS.items():
                    if g.lower() in low:
                        giver = boss
                        req.append(f"boss:{boss}" if not next(b for b in C.BOSSES if b[0] == boss)[5].get("badge")
                                   else f"badge:{next(b for b in C.BOSSES if b[0] == boss)[5]['badge']}")
                        break
                for m in re.finditer(r"\(([^)]*)\)", sentence):
                    for w, toks in C.REQUIRE_WORDS.items():
                        if w in m.group(1):
                            req += toks
                            break
                places = []
                if place_text:
                    places = [self.place_of(place_text)]
                elif method == "mart":
                    places = [self.place_of(p) for p in re.split(r",| and ", sentence) if self.place_of(p)]
                else:
                    p = self.place_of(sentence)
                    if p is None and giver:
                        p = self.trainer_by_const[next(v for b in self._specs if b[0] == giver for v in
                                                       ([b[4]] if isinstance(b[4], str) else [x[2] for x in b[4]]))]["location"]
                    places = [p] if p else []
                if not places or None in places:
                    unplaced.append(f"{tab}: {item} {sentence!r}")
                    continue
                if re.match(r"Surf\b", sentence):  # "Surf past the northern pond."
                    req.append("field_move:surf")
                if re.match(r"(Dive|Underwater)\b", sentence):
                    req.append("field_move:dive")
                if sentence.startswith("Underwater"):
                    places = [f"{p}_underwater" if f"{p}_underwater" in self.loc_by_id else p for p in places]
                for loc in dict.fromkeys(places):
                    pl = OrderedDict(item=item, quantity=None if method == "mart" else quantity, method=method, location=loc,
                                     area=self.main_area(loc))
                    if method == "mart":
                        pl["price"] = next(i["price"] for i in self.items if i["id"] == item)
                    pl["hint"] = sentence.rstrip(".")
                    pl["requires"] = list(dict.fromkeys(self.loc_by_id[loc]["requires"] + req))
                    if "permanently miss" in text:
                        pl["notes"] = "Possible to miss for good (Item Locations)."
                    pl["source"] = {"doc": f"Item Locations: {tab}"}
                    out.append(pl)

        def item_of(name, tab):
            if re.match(r"(TM|HM)\d+ ", name):
                return name.split()[0].lower()
            it = self.N.item(name.strip(), tab)
            if it and it not in item_ids:
                self.warnings.append(f"{tab}: {name} is not in the item catalogue")
                return None
            return it

        for tab, item in (("Heart Scales", "heart_scale"), ("Rare Candies", "rare_candy")):
            for r in sh[tab][1:]:
                if len(r) >= 2 and r[0].strip():
                    add(item, r[1], tab, place_text=r[0])
        for tab in ("Evolution Items", "Mega Stones"):
            for r in sh[tab]:
                if len(r) >= 2 and r[0].strip() and r[0] != "Item":
                    it = item_of(r[0], tab)
                    if it:
                        add(it, r[1], tab)
        for r in sh["Held Items"][1:]:
            if len(r) >= 2 and r[0].strip():
                it = item_of(r[0], "Held Items")
                if it:
                    add(it, r[1], "Held Items")
            if len(r) >= 5 and r[3].strip() and "Given" in r[4]:
                it = item_of(r[3], "Held Items")
                n = re.search(r"Given (\d+)x", r[4])
                if it:
                    add(it, r[4][r[4].index("Given"):], "Held Items", quantity=int(n.group(1)) if n else 1)
        tms = sh["TMHMs and Move Tutors"]
        for r in tms:
            if r and re.match(r"(TM|HM)\d+ ", r[0]) and len(r) >= 2:
                it = r[0].split()[0].lower()
                if it.startswith("hm"):
                    loc, req = C.HM_PLACES[it]
                    out.append(OrderedDict(item=it, quantity=1, method="gift", location=loc, area=self.main_area(loc), hint=r[1].rstrip("."),
                                           requires=list(dict.fromkeys(self.loc_by_id[loc]["requires"] + req)),
                                           source={"doc": "Item Locations: TMHMs and Move Tutors"}))
                else:
                    add(it, r[1], "TMHMs and Move Tutors")
        self.N.check()
        if unplaced:
            raise SystemExit("run & bun: item placements with no place:\n  " + "\n  ".join(unplaced))
        out.sort(key=lambda r: (self.loc_order[r["location"]], r["area"], r["method"], r["item"]))
        self.placements = out

    # -- tutors ---------------------------------------------------------------
    def build_tutors(self):
        out = []
        for r in self.sheets["Item Locations"]["TMHMs and Move Tutors"]:
            if len(r) >= 5 and r[3].strip() and r[3] != "Move":
                mv = self.N.mv(r[3], "move tutors")
                loc = self.place_of(r[4])
                if mv is None or loc is None:
                    raise SystemExit(f"run & bun: tutor {r[3]!r} at {r[4]!r} cannot be placed")
                req = list(self.loc_by_id[loc]["requires"])
                if "driving Team Aqua away" in r[4]:
                    req.append("boss:shelly_weather_institute")
                out.append(OrderedDict(move=mv, one_time=False, location=loc, area=self.main_area(loc), requires=req,
                                       notes=f"Move tutor: {r[4].rstrip('.')} (Item Locations).",
                                       source={"doc": "Item Locations: TMHMs and Move Tutors"}))
        self.N.check()
        self.tutors = out

    # -- write ---------------------------------------------------------------
    def badge_list(self):
        out = []
        for i, (bid, name, kind, *_rest) in enumerate(b for b in C.BOSSES if b[5].get("badge")):
            badge = next(b for b in C.BOSSES if b[0] == bid)[5]["badge"]
            out.append({"id": badge, "num": i + 1, "name": badge.capitalize() + " Badge", "leader": bid, "boss": bid})
        return out

    def game_mechanics(self):
        m = OrderedDict(GEN6_MECHANICS)
        m["max_ev"] = 0  # Mechanic Changes.txt: "EVs are removed from the game."
        m["badge_boosts"] = OrderedDict()  # Generation 8 rules: badges raise no stats
        return m

    def game_sources(self):
        src = self.lock["run_and_bun"]
        return [
            {"id": "run_and_bun_docs", "url": src["docs"]["folder"], "version": src["version"],
             "role": "authoritative for trainers, level caps, rules, TMs, items, tutors, gifts and statics: the official "
                     "documentation (Trainer Battles.txt, Mechanic Changes.txt, the Pokémon Locations and Item Locations sheets)"},
            {"id": "runandbundex", "url": f"https://github.com/{src['dex']['repo']}", "commit": src["dex"]["commit"],
             "role": "authoritative for species, learnsets, evolutions, moves, abilities and wild tables: the hack's own data "
                     "files, read in the pokeemerald-expansion 1.3.0 tree they were cut from"},
            {"id": "pokeemerald_expansion", "url": src["scaffold"]["url"], "commit": src["scaffold"]["commit"],
             "role": "the tree the hack's files are read in: types, items, sprites and Emerald's maps"},
            {"id": "dekzeh_calc", "url": f"https://github.com/{src['calc']['repo']}", "commit": src["calc"]["commit"],
             "role": "cross-check for every trainer set, and their IVs (MIT)"},
            {"id": "syl_rnb_calc", "url": f"https://github.com/{src['calc_fork']['repo']}", "commit": src["calc_fork"]["commit"],
             "role": "second cross-check for trainer sets (MIT)"},
            {"id": "nuzlocke_app", "url": f"https://github.com/{src['nuzlocke']['repo']}", "commit": src["nuzlocke"]["commit"],
             "role": "route order, starters, rival variants and boss ids (emrunbun)"},
            {"id": "pokeemerald", "url": self.lock["pokeemerald"]["url"], "commit": self.lock["pokeemerald"]["commit"],
             "role": "the base game this hack is an overlay on"},
        ]

    def write(self):
        super().write()
        p = self.out / "game.json"
        game = json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
        used = {m["method"] for e in self.encounters for m in e["methods"]}
        game["encounter_methods"] = [m for m in game["encounter_methods"] if m["id"] in used]
        game["evil_team"] = "Teams Aqua and Magma"
        self.B.dump(p, game)
        (self.B.CACHE / "run_and_bun").mkdir(parents=True, exist_ok=True)
        (self.B.CACHE / "run_and_bun" / "build_report.json").write_text(json.dumps(self.report, indent=1, ensure_ascii=False))


def build_runbun(B, lock):
    b = RunBunBuild(B, lock)
    b.prepare()
    b.build_shared()
    b.build_locations()
    obtain = b.obtainable()
    b.build_species(obtain)
    b.build_learnsets()
    b.build_encounters()
    b.build_special()
    b.build_trainers()
    b.build_items()
    b.build_tutors()
    b.build_bosses()
    b.build_timeline()
    b.write()
    print(f"{GID}: " + ", ".join(f"{k}={v}" for k, v in json.loads((b.out / 'game.json').read_text())["counts"].items()))
    for k, v in b.report.items():
        print(f"  {k}: {v}")
    for w in b.warnings:
        print("  warning:", w)
    return b
