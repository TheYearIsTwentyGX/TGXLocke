"""Readers for the Gen 2 decomps: pret/pokegold (Gold and Silver) and pret/pokecrystal.

Both are rgbds assembly. The data files are regular macro calls (`db 3, RATTATA`,
`move POUND, EFFECT_NORMAL_HIT, 40, NORMAL, 100, 35, 0`), so this module reads them with
regular expressions after a small preprocessor resolves pokegold's version blocks
(`IF DEF(_GOLD)` / `ELIF DEF(_SILVER)` / `ENDC`). Other `if` blocks (macro bodies) are kept.

Every reader returns decomp constants (`RATTATA`, `ROUTE_29`); `gen2_build.py` maps them
onto the contract's ids. Species and move ids are taken from the Gen 3 data by number,
which Gen 2 shares (species 1-251, moves 1-251), so the ids match across generations.
"""

import re
import struct
import zlib
from collections import OrderedDict, defaultdict
from pathlib import Path

from .sprites import read_indexed

VERSIONS = {"gold": ("pokegold", {"_GOLD"}), "silver": ("pokegold", {"_SILVER"}), "crystal": ("pokecrystal", set())}

_IF = re.compile(r"^\s*(if|elif)\s+(.*?)\s*(;.*)?$", re.I)
_ELSE = re.compile(r"^\s*else\b", re.I)
_ENDC = re.compile(r"^\s*endc\b", re.I)
_DEFCOND = re.compile(r"^(!?)\s*def\((\w+)\)$", re.I)


def gb_text(s):
    """Game Boy text to readable text: '#' is POKé, <PK><MN> is PKMN."""
    s = s.replace("<PK><MN>", "Pkmn").replace("<PKMN>", "Pkmn").replace("#", "POKé").replace("<PO><KE>", "POKé")
    s = s.replace("@", "").replace("<……>", "…")
    return s


def title(s):
    """'PARLYZ HEAL' -> 'Parlyz Heal'; 'POKé BALL' -> 'Poké Ball'; 'TM01' stays."""
    s = gb_text(s)
    if re.fullmatch(r"[TH]M\d\d", s):
        return s
    out = []
    for w in s.split(" "):
        if not w:
            continue
        if w in ("HP", "PP", "TM", "HM", "X", "S.S.", "GS"):
            out.append(w)
            continue
        out.append(w[0].upper() + w[1:].lower())
    s = " ".join(out)
    s = s.replace("Poké", "Poké").replace("Pokémon", "Pokémon")
    return re.sub(r"'S\b", "'s", s)


class Gen2Decomp:
    """One version of a Gen 2 decomp: `root` is the extracted tarball, `game` one of VERSIONS."""

    def __init__(self, root, game):
        self.root = Path(root)
        self.game = game
        self.defines = VERSIONS[game][1]
        self._cache = {}
        self._consts = None

    # -- text ---------------------------------------------------------------
    def raw(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def read(self, rel):
        if rel not in self._cache:
            self._cache[rel] = self._preprocess(self.raw(rel))
        return self._cache[rel]

    def exists(self, rel):
        return (self.root / rel).exists()

    def _preprocess(self, text):
        out = []
        # stack of frames: (kind, active, taken); kind 'ver' for DEF() blocks, 'keep' for others
        stack = []

        def active():
            return all(f[1] for f in stack if f[0] == "ver")

        for line in text.split("\n"):
            m = _IF.match(line)
            if m:
                cond = _DEFCOND.match(m.group(2).strip())
                if m.group(1).lower() == "if":
                    if cond:
                        v = (cond.group(2) in self.defines) != bool(cond.group(1))
                        stack.append(["ver", v, v])
                        continue
                    stack.append(["keep", True, True])
                    if active():
                        out.append(line)
                    continue
                # elif
                if stack and stack[-1][0] == "ver":
                    f = stack[-1]
                    if cond:
                        v = (cond.group(2) in self.defines) != bool(cond.group(1))
                    else:
                        v = False
                    f[1] = (not f[2]) and v
                    f[2] = f[2] or f[1]
                    continue
                if active():
                    out.append(line)
                continue
            if _ELSE.match(line) and stack:
                f = stack[-1]
                if f[0] == "ver":
                    f[1] = not f[2]
                    f[2] = True
                    continue
                if active():
                    out.append(line)
                continue
            if _ENDC.match(line) and stack:
                f = stack.pop()
                if f[0] == "keep" and active():
                    out.append(line)
                continue
            if active():
                out.append(line)
        return "\n".join(out)

    def lines(self, rel):
        """Non-empty lines with comments stripped."""
        for ln in self.read(rel).split("\n"):
            ln = _strip_comment(ln).strip()
            if ln:
                yield ln

    # -- constants ----------------------------------------------------------
    def enum(self, rel):
        """Ordered constants defined by `const`-style macros in one constants file."""
        vals = OrderedDict()
        cv, step = 0, 1
        tmhm = 1
        num_tms = num_hms = None
        map_value = 1
        trainer_class = 0
        in_macro = False
        for ln in self.lines(rel):
            if re.match(r"MACRO\b", ln, re.I):
                in_macro = True
                continue
            if in_macro:
                in_macro = not re.match(r"ENDM\b", ln, re.I)
                continue
            parts = ln.split(None, 1)
            op, arg = parts[0], (parts[1] if len(parts) > 1 else "")
            args = [a.strip() for a in arg.split(",")] if arg else []
            if op == "const_def":
                cv = _num(args[0]) if args else 0
                step = _num(args[1]) if len(args) > 1 else 1
            elif op == "const":
                vals[args[0]] = cv
                cv += step
            elif op == "const_skip":
                cv += step * (_num(args[0]) if args else 1)
            elif op == "const_next":
                cv = _num(args[0])
            elif op == "newgroup":
                cv += step
                vals["MAPGROUP_" + args[0]] = cv
                map_value = 1
            elif op == "map_const":
                vals["MAP_" + args[0]] = (cv, map_value)
                map_value += 1
            elif op == "trainerclass":
                vals[args[0]] = trainer_class
                trainer_class += 1
                cv, step = 1, 1
            elif op == "add_tm":
                vals["TM_" + args[0]] = cv
                vals[f"TM{tmhm:02d}_MOVE"] = args[0]
                vals[args[0] + "_TMNUM"] = tmhm
                cv += 1
                tmhm += 1
            elif op == "add_hm":
                if num_tms is None:
                    num_tms = tmhm - 1
                vals["HM_" + args[0]] = cv
                vals[f"HM{tmhm - num_tms:02d}_MOVE"] = args[0]
                vals[args[0] + "_TMNUM"] = tmhm
                cv += 1
                tmhm += 1
            elif op == "add_mt":
                if num_hms is None:
                    num_hms = tmhm - 1 - num_tms
                vals[f"MT{tmhm - num_tms - num_hms:02d}_MOVE"] = args[0]
                vals[args[0] + "_TMNUM"] = tmhm
                tmhm += 1
            elif op.upper() == "DEF":
                m = re.match(r"(\w+)\s+(?:EQU|=)\s+(.+)$", arg)
                if m:
                    try:
                        vals[m.group(1)] = _eval(m.group(2), vals, cv)
                    except Exception:
                        pass
        return vals

    def consts(self):
        if self._consts is None:
            c = OrderedDict()
            for rel in ("constants/pokemon_constants.asm", "constants/move_constants.asm", "constants/item_constants.asm",
                        "constants/type_constants.asm", "constants/map_constants.asm", "constants/landmark_constants.asm",
                        "constants/trainer_constants.asm"):
                c.update(self.enum(rel))
            self._consts = c
        return self._consts

    def species_consts(self):
        """SPECIES constants in dex order (1-251)."""
        e = self.enum("constants/pokemon_constants.asm")
        out = [k for k, v in e.items() if isinstance(v, int) and 1 <= v <= 251 and not k.startswith(("NUM_", "JOHTO_", "EGG"))
               and k == k.upper() and not k.startswith("UNOWN_")]
        # first constant for each number wins
        seen, res = set(), []
        for k in out:
            v = e[k]
            if v not in seen:
                seen.add(v)
                res.append(k)
        assert len(res) == 251, len(res)
        return sorted(res, key=lambda k: e[k])

    def move_consts(self):
        e = self.enum("constants/move_constants.asm")
        res = [k for k, v in e.items() if isinstance(v, int) and 1 <= v <= 251 and k not in ("NUM_ATTACKS",)]
        seen, out = set(), []
        for k in res:
            if e[k] not in seen:
                seen.add(e[k])
                out.append(k)
        return sorted(out, key=lambda k: e[k])

    # -- pokemon ------------------------------------------------------------
    def base_stats(self):
        """{SPECIES: record} from data/pokemon/base_stats/*.asm."""
        out = OrderedDict()
        for rel in re.findall(r'INCLUDE "(data/pokemon/base_stats/\w+\.asm)"', self.read("data/pokemon/base_stats.asm")):
            ls = list(self.lines(rel))
            dbs = [ln[3:] for ln in ls if ln.startswith("db ")]
            sp = dbs[0].strip()
            stats = [int(x) for x in dbs[1].split(",")]
            types = [x.strip() for x in dbs[2].split(",")]
            items = [x.strip() for x in dbs[5].split(",")]
            rec = dict(
                const=sp, stats=dict(zip(["hp", "atk", "def", "spe", "spa", "spd"], stats)), types=types,
                catch_rate=int(dbs[3]), base_exp=int(dbs[4]), items=items, gender=dbs[6].strip(), egg_cycles=int(dbs[8]),
                growth=dbs[10].strip(),
            )
            eggs = next(ln for ln in ls if ln.startswith("dn "))[3:]
            rec["egg_groups"] = [x.strip() for x in eggs.split(",")]
            tm = next((ln for ln in ls if ln.startswith("tmhm")), "tmhm")
            rec["tmhm"] = [x.strip() for x in tm[4:].split(",") if x.strip()]
            out[sp] = rec
        return out

    def names(self, rel, macro):
        return [gb_text(m) for m in re.findall(rf'^\s*{macro}\s+"([^"]*)"', self.read(rel), re.M)]

    def evos_attacks(self, species):
        """{SPECIES: (evolutions[], level_up[])} in pointer order."""
        ptrs = re.findall(r"dw (\w+)", self.read("data/pokemon/evos_attacks_pointers.asm"))
        text = self.read("data/pokemon/evos_attacks.asm")
        blocks = _label_blocks(text)
        out = OrderedDict()
        for sp, label in zip(species, ptrs):
            evos, moves, part = [], [], 0
            for ln in blocks[label]:
                if not ln.startswith("db "):
                    continue
                vals = [x.strip() for x in ln[3:].split(",")]
                if vals == ["0"]:
                    part += 1
                    if part == 2:
                        break
                    continue
                if part == 0:
                    evos.append(vals)
                else:
                    moves.append((int(vals[0]), vals[1]))
            out[sp] = (evos, moves)
        return out

    def egg_moves(self, species):
        ptrs = re.findall(r"dw (\w+)", self.read("data/pokemon/egg_move_pointers.asm"))
        blocks = _label_blocks(self.read("data/pokemon/egg_moves.asm"))
        out = {}
        for sp, label in zip(species, ptrs):
            if label == "NoEggMoves":
                continue
            mv = []
            for ln in blocks[label]:
                v = ln[3:].strip() if ln.startswith("db ") else None
                if v in ("-1", None):
                    if v == "-1":
                        break
                    continue
                mv.append(v)
            out[sp] = mv
        return out

    def menu_icons(self, species):
        icons = re.findall(r"db (ICON_\w+)", self.read("data/pokemon/menu_icons.asm"))
        return dict(zip(species, icons))

    # -- moves --------------------------------------------------------------
    def moves(self):
        rows = []
        for ln in self.lines("data/moves/moves.asm"):
            if ln.startswith("move ") and "," in ln:
                a = [x.strip() for x in ln[5:].split(",")]
                rows.append(dict(const=a[0], effect=a[1], power=_num(a[2]), type=a[3], accuracy=_num(a[4]),
                                 pp=_num(a[5]), effect_chance=_num(a[6])))
        return rows

    def move_descriptions(self):
        ptrs = re.findall(r"dw (\w+)", self.read("data/moves/descriptions.asm"))
        blocks = _label_blocks(self.read("data/moves/descriptions.asm"))
        out = []
        for p in ptrs:
            parts = []
            for ln in blocks.get(p, []):
                m = re.match(r'(?:db|next)\s+"([^"]*)"', ln)
                if m:
                    parts.append(m.group(1))
            out.append(_join_lines(parts))
        return out[:251]

    def move_priorities(self):
        out = {}
        for ln in self.lines("data/moves/effects_priorities.asm"):
            m = re.match(r"db (EFFECT_\w+),\s*(\d+)", ln)
            if m:
                out[m.group(1)] = int(m.group(2))
        return out

    # -- types --------------------------------------------------------------
    def type_matchups(self):
        """[(attacker, defender, mult, foresight)] in file order."""
        out, foresight = [], False
        for ln in self.lines("data/types/type_matchups.asm"):
            if ln.startswith("db -2"):
                foresight = True
                continue
            if ln.startswith("db -1"):
                break
            m = re.match(r"db (\w+),\s*(\w+),\s*(\w+)", ln)
            if m:
                mult = {"SUPER_EFFECTIVE": 2.0, "NOT_VERY_EFFECTIVE": 0.5, "NO_EFFECT": 0.0}[m.group(3)]
                out.append((m.group(1), m.group(2), mult, foresight))
        return out

    # -- items --------------------------------------------------------------
    def items(self):
        """[(ITEM const, id num, name, price, pocket, description)] for every real item."""
        consts = self.enum("constants/item_constants.asm")
        order = sorted(((k, v) for k, v in consts.items() if isinstance(v, int) and 1 <= v <= 0xF9
                        and not k.startswith(("NUM_", "DEF", "USE_", "ITEM_FROM", "TM0", "HM0", "MT0")) and not k.endswith(("_TMNUM", "_MOVE"))
                        and k not in ("TM01", "HM01", "MT01", "SAFARI_BALL", "MOON_STONE_RED", "FULL_HEAL_RED", "HM_VALUE", "MT_VALUE")),
                       key=lambda kv: kv[1])
        seen, items = set(), []
        for k, v in order:
            if v in seen:
                continue
            seen.add(v)
            items.append((k, v))
        names = re.findall(r'li "([^"]*)"', self.read("data/items/names.asm"))
        attrs = []
        for ln in self.lines("data/items/attributes.asm"):
            if ln.startswith("item_attribute"):
                a = [x.strip() for x in ln[len("item_attribute"):].split(",")]
                attrs.append(dict(price=_num(a[0]), held=a[1], param=a[2], pocket=a[4]))
        descs = self.item_descriptions()
        out = []
        for k, v in items:
            nm = names[v - 1] if v - 1 < len(names) else ""
            at = attrs[v - 1] if v - 1 < len(attrs) else None
            out.append(dict(const=k, num=v, name=nm, attr=at, description=descs[v - 1] if v - 1 < len(descs) else ""))
        return out

    def item_descriptions(self):
        text = self.read("data/items/descriptions.asm")
        ptrs = re.findall(r"dw (\w+)", text)
        blocks = _label_blocks(text)
        out = []
        for p in ptrs:
            parts = []
            for ln in blocks.get(p, []):
                m = re.match(r'(?:db|next)\s+"([^"]*)"', ln)
                if m:
                    parts.append(m.group(1))
            out.append(_join_lines(parts))
        return out

    # -- maps ---------------------------------------------------------------
    def maps(self):
        """OrderedDict MAP const -> {name (file stem), landmark, environment, fishgroup} in maps.asm order."""
        consts = self.enum("constants/map_constants.asm")
        by_group = defaultdict(list)
        for k, v in consts.items():
            if k.startswith("MAP_") and isinstance(v, tuple):
                by_group[v[0]].append((v[1], k))
        text = self.read("data/maps/maps.asm")
        groups = re.findall(r"dw MapGroup_(\w+)", text)
        out = OrderedDict()
        for gi, gname in enumerate(groups, 1):
            body = text[text.index(f"MapGroup_{gname}:"):]
            body = body[:body.index("assert_table_length")]
            rows = [ln for ln in (x.strip() for x in body.split("\n")) if ln.startswith("map ")]
            consts_ = [k for _, k in sorted(by_group[gi])]
            assert len(rows) == len(consts_), (gname, len(rows), len(consts_))
            for ln, const in zip(rows, consts_):
                a = [x.strip() for x in ln[4:].split(",")]
                out[const] = dict(name=a[0], environment=a[2], landmark=a[3], fishgroup=a[7], group=gname)
        return out

    def landmarks(self):
        e = self.enum("constants/landmark_constants.asm")
        return [k for k, v in sorted(((k, v) for k, v in e.items() if k.startswith("LANDMARK_") and isinstance(v, int)), key=lambda kv: kv[1])]

    def map_file(self, name):
        rel = f"maps/{name}.asm"
        return self.read(rel) if self.exists(rel) else ""

    # -- wild ---------------------------------------------------------------
    def grass(self, rel):
        """[{map, rates: [m, d, n], slots: {morn: [(lvl, SPECIES)]*7, day, nite}}]"""
        out = []
        cur = None
        tod = None
        for ln in self.lines(rel):
            m = re.match(r"def_grass_wildmons (\w+)|map_id (\w+)", ln)
            if m:
                cur = dict(map="MAP_" + (m.group(1) or m.group(2)), rates=None, slots={"morn": [], "day": [], "nite": []})
                out.append(cur)
                tod = "morn"
                continue
            if cur is None:
                continue
            if ln.startswith("db") and "percent" in ln:
                cur["rates"] = [int(x) for x in re.findall(r"(\d+) percent", ln)]
                continue
            mm = re.match(r"db (\d+),\s*(\w+)$", ln)
            if mm:
                bucket = cur["slots"]
                k = "morn" if len(bucket["morn"]) < 7 else ("day" if len(bucket["day"]) < 7 else "nite")
                bucket[k].append((int(mm.group(1)), mm.group(2)))
        return [t for t in out if t["rates"]]

    def water(self, rel):
        out, cur = [], None
        for ln in self.lines(rel):
            m = re.match(r"def_water_wildmons (\w+)|map_id (\w+)", ln)
            if m:
                cur = dict(map="MAP_" + (m.group(1) or m.group(2)), rate=None, slots=[])
                out.append(cur)
                continue
            if cur is None:
                continue
            if "percent" in ln and ln.startswith("db"):
                cur["rate"] = int(re.search(r"(\d+) percent", ln).group(1))
                continue
            mm = re.match(r"db (\d+),\s*(\w+)$", ln)
            if mm:
                cur["slots"].append((int(mm.group(1)), mm.group(2)))
        return [t for t in out if t["rate"] is not None]

    def grass_probabilities(self):
        return _cum_to_rates([int(x) for x in re.findall(r"mon_prob\s+(\d+),", self.read("data/wild/probabilities.asm"))][:7])

    def water_probabilities(self):
        return _cum_to_rates([int(x) for x in re.findall(r"mon_prob\s+(\d+),", self.read("data/wild/probabilities.asm"))][7:10])

    def fish(self):
        """{FISHGROUP const: {old/good/super: [(weight/256, SPECIES or ('time', idx), level)]}}, time groups."""
        text = self.read("data/wild/fish.asm")
        consts = self.enum("constants/map_data_constants.asm") if self.exists("constants/map_data_constants.asm") else {}
        groups = re.findall(r"fishgroup [^,]+,\s*\.(\w+)_Old,\s*\.(\w+)_Good,\s*\.(\w+)_Super", text)
        fg_names = [k for k, v in sorted(((k, v) for k, v in consts.items() if k.startswith("FISHGROUP_") and isinstance(v, int)
                                          and k not in ("FISHGROUP_NONE",) and not k.endswith("_LENGTH")), key=lambda kv: kv[1])]
        blocks = _label_blocks(text, local=True)
        pct = lambda expr: _eval(expr.replace("percent", "* 255 // 100").replace("$ff", "255"), {}, 0)  # noqa: E731
        out = OrderedDict()
        for name, (old, good, sup) in zip(fg_names, groups):
            rec = {}
            for rod, label in (("old_rod", old), ("good_rod", good), ("super_rod", sup)):
                rows, prev = [], -1
                for ln in blocks["." + label + "_" + {"old_rod": "Old", "good_rod": "Good", "super_rod": "Super"}[rod]]:
                    m = re.match(r"db\s+(.+?),\s*(?:time_group\s+(\d+)|(\w+),\s*(\d+))$", ln)
                    if not m:
                        continue
                    thr = pct(m.group(1))
                    w = thr - prev
                    prev = thr
                    if m.group(2) is not None:
                        rows.append((w, ("time", int(m.group(2))), None))
                    else:
                        rows.append((w, m.group(3), int(m.group(4))))
                rec[rod] = rows
            out[name] = rec
        tg = []
        tbody = text[text.index("TimeFishGroups:"):]
        for ln in tbody.split("\n")[1:]:
            m = re.match(r"\s*db (\w+),\s*(\d+),\s*(\w+),\s*(\d+)", ln)
            if m:
                tg.append(((m.group(1), int(m.group(2))), (m.group(3), int(m.group(4)))))
        return out, tg

    def treemons(self):
        """({set const: [common rows, rare rows]}, tree maps {MAP: set}, rock maps {MAP: set})."""
        text = self.read("data/wild/treemons.asm")
        ptrs = re.findall(r"dw (TreeMonSet_\w+)", text)
        enum = [k for k, v in sorted(((k, v) for k, v in self.enum("constants/pokemon_data_constants.asm").items()
                                      if k.startswith("TREEMON_SET_") and isinstance(v, int)), key=lambda kv: kv[1])]
        blocks = _label_blocks(text)
        sets = {}
        for const, label in zip(enum, ptrs):
            tables, cur = [], []
            for ln in blocks.get(label, []):
                if ln.startswith("db -1"):
                    tables.append(cur)
                    cur = []
                    continue
                m = re.match(r"db\s+(\d+),\s*(\w+),\s*(\d+)", ln)
                if m:
                    cur.append((int(m.group(1)), m.group(2), int(m.group(3))))
            sets[const] = tables
        maps_text = self.read("data/wild/treemon_maps.asm")
        tree, rock = {}, {}
        target = tree
        for ln in maps_text.split("\n"):
            if "RockMonMaps" in ln:
                target = rock
            m = re.match(r"\s*treemon_map (\w+),\s*(\w+)", ln)
            if m:
                target["MAP_" + m.group(1)] = m.group(2)
        return sets, tree, rock

    def contest_mons(self):
        rows = []
        for ln in self.lines("data/wild/bug_contest_mons.asm"):
            m = re.match(r"db\s+(-?\d+),\s*(\w+),\s*(\d+),\s*(\d+)", ln)
            if m and int(m.group(1)) > 0:
                rows.append((int(m.group(1)), m.group(2), int(m.group(3)), int(m.group(4))))
        return rows

    def roam_maps(self):
        return ["MAP_" + m for m in re.findall(r"^\s*roam_map (\w+)", self.read("data/wild/roammon_maps.asm"), re.M)]

    # -- trainers -----------------------------------------------------------
    def trainer_parties(self):
        """{(CLASS, index 1..): {name, type, party: [{level, species, item?, moves?}]}}"""
        tc = self.enum("constants/trainer_constants.asm")
        classes = [k for k, v in sorted(((k, v) for k, v in tc.items() if isinstance(v, int)), key=lambda kv: kv[1])
                   if k == k.upper()]
        text = self.read("data/trainers/parties.asm")
        ptrs = re.findall(r"dw (\w+Group)", self.read("data/trainers/party_pointers.asm"))
        blocks = _label_blocks(text)
        # trainerclass constant order == TrainerGroups order (class 1 = first pointer)
        class_order = self._trainer_classes()
        out = {}
        for cls, label in zip(class_order[1:], ptrs):
            idx, cur = 0, None
            for ln in blocks.get(label, []):
                m = re.match(r'db "([^"]*)",\s*(TRAINERTYPE_\w+)', ln)
                if m:
                    idx += 1
                    cur = dict(name=gb_text(m.group(1)), type=m.group(2), party=[])
                    out[(cls, idx)] = cur
                    continue
                if ln.startswith("db -1"):
                    cur = None
                    continue
                if cur is None or not ln.startswith("db "):
                    continue
                a = [x.strip() for x in ln[3:].split(",")]
                mon = dict(level=int(a[0]), species=a[1])
                rest = a[2:]
                if cur["type"] in ("TRAINERTYPE_ITEM", "TRAINERTYPE_ITEM_MOVES"):
                    mon["item"] = rest.pop(0)
                if cur["type"] in ("TRAINERTYPE_MOVES", "TRAINERTYPE_ITEM_MOVES"):
                    mon["moves"] = [x for x in rest if x not in ("NO_MOVE", "0")]
                cur["party"].append(mon)
        return out

    def _trainer_classes(self):
        cls = []
        for ln in self.lines("constants/trainer_constants.asm"):
            m = re.match(r"trainerclass (\w+)", ln)
            if m:
                cls.append(m.group(1))
        return cls

    def trainer_ids(self):
        """{(CLASS, n): 'CONST'} from the const lines under each trainerclass."""
        out, cls, n = {}, None, 0
        for ln in self.lines("constants/trainer_constants.asm"):
            m = re.match(r"trainerclass (\w+)", ln)
            if m:
                cls, n = m.group(1), 0
                continue
            m = re.match(r"const (\w+)", ln)
            if m and cls:
                n += 1
                out[(cls, n)] = m.group(1)
        return out

    def trainer_class_names(self):
        names = re.findall(r'li "([^"]*)"', self.read("data/trainers/class_names.asm"))
        return dict(zip(self._trainer_classes()[1:], [title(x) for x in names]))

    def trainer_dvs(self):
        out = []
        for ln in self.lines("data/trainers/dvs.asm"):
            m = re.match(r"dn\s+(\d+),\s*(\d+),\s*(\d+),\s*(\d+)", ln)
            if m:
                out.append(tuple(int(x) for x in m.groups()))
        return dict(zip(self._trainer_classes()[1:], out))

    def npc_trades(self):
        rows = []
        for ln in self.lines("data/events/npc_trades.asm"):
            if ln.startswith("npctrade "):
                a = [x.strip() for x in re.findall(r'"[^"]*"|[^,]+', ln[len("npctrade "):])]
                rows.append(dict(requested=a[1], species=a[2], nickname=gb_text(a[3].strip('"')), dvs=(a[4], a[5]), item=a[6],
                                 ot_id=int(a[7]), ot_name=gb_text(a[8].strip('"')), gender=a[9]))
        consts = [k for k, v in sorted(((k, v) for k, v in self.enum("constants/npc_trade_constants.asm").items()
                                        if k.startswith("NPC_TRADE_") and isinstance(v, int)), key=lambda kv: kv[1])]
        return dict(zip(consts, rows))

    def marts(self):
        text = self.read("data/items/marts.asm")
        ptrs = re.findall(r"dw (Mart\w+)", text)
        consts = [k for k, v in sorted(((k, v) for k, v in self.enum("constants/mart_constants.asm").items()
                                        if k.startswith("MART_") and isinstance(v, int)), key=lambda kv: kv[1])]
        blocks = _label_blocks(text)
        out = {}
        for const, label in zip(consts, ptrs):
            items = []
            for ln in blocks.get(label, [])[1:]:
                m = re.match(r"db (\w+)", ln)
                if m and m.group(1) not in ("-1",):
                    items.append(m.group(1))
            out[const] = items
        return out

    def odd_eggs(self):
        text = self.read("data/events/odd_eggs.asm")
        probs = [int(x) for x in re.findall(r"odd_egg_prob (\d+)", text)]
        body = text[text.index("OddEggs:"):]
        species = re.findall(r"^\s*db ([A-Z_]+)\s*$", body, re.M)
        species = [s for s in species if s not in ("NO_ITEM",)]
        return list(zip(species, probs))


# ---------------------------------------------------------------------- helpers

def _strip_comment(ln):
    out, q = [], False
    for ch in ln:
        if ch == '"':
            q = not q
        if ch == ";" and not q:
            break
        out.append(ch)
    return "".join(out)


def _num(s):
    s = s.strip()
    if s.startswith("$"):
        return int(s[1:], 16)
    if s.startswith("%"):
        return int(s[1:], 2)
    return int(s)


def _eval(expr, vals, cv):
    expr = expr.strip()
    expr = re.sub(r"\$([0-9a-fA-F]+)", lambda m: str(int(m.group(1), 16)), expr)
    expr = expr.replace("const_value", str(cv))

    def name(m):
        v = vals.get(m.group(0))
        if v is None:
            raise ValueError(m.group(0))
        return str(v)

    expr = re.sub(r"\b[A-Za-z_]\w*\b", name, expr)
    expr = expr.replace("/", "//").replace("////", "//")
    return int(eval(expr, {"__builtins__": {}}))  # noqa: S307 - numeric expressions from the decomp only


def _label_blocks(text, local=False):
    """label -> body lines (comments stripped). Global labels end with ':' or '::'; with
    local=True, '.Local:' labels start blocks too (keyed with the dot)."""
    blocks, cur = {}, None
    for raw in text.split("\n"):
        ln = _strip_comment(raw).strip()
        if not ln:
            continue
        m = re.match(r"^(\.?\w+)::?$", ln)
        if m and (local or not m.group(1).startswith(".")):
            cur = m.group(1)
            blocks.setdefault(cur, [])
            # consecutive labels share the next lines (fallthrough aliases)
            continue
        if cur is not None:
            for k in _pending(blocks, cur):
                blocks[k].append(ln)
    return blocks


def _pending(blocks, cur):
    # labels with no lines yet that directly precede cur share its lines (e.g. .Qwilfish_NoSwarm_Old: .Qwilfish_Old:)
    keys = list(blocks)
    i = keys.index(cur)
    res = [cur]
    j = i - 1
    while j >= 0 and not blocks[keys[j]] and keys[j] not in res:
        res.append(keys[j])
        j -= 1
    return res


def _join_lines(parts):
    s = ""
    for p in parts:
        p = gb_text(p)
        if s.endswith("-") and not s.endswith(" -"):
            s = s[:-1] + p
        else:
            s = (s + " " + p).strip()
    return s


def _cum_to_rates(cum):
    out, prev = [], 0
    for c in cum:
        out.append(c - prev)
        prev = c
    return out


def weights_to_percent(weights):
    """Integer percentages summing to 100 by largest remainder (ties to the earlier slot)."""
    total = sum(weights)
    raw = [w * 100 / total for w in weights]
    fl = [int(x) for x in raw]
    rest = 100 - sum(fl)
    order = sorted(range(len(raw)), key=lambda i: (-(raw[i] - fl[i]), i))
    for i in order[:rest]:
        fl[i] += 1
    return fl


# ---------------------------------------------------------------------- sprites

def _png(path, w, h, px, palette, transparent=True, depth=4):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        row = px[y]
        for x in range(0, w, 2):
            raw.append((row[x] << 4) | (row[x + 1] if x + 1 < w else 0))

    def chunk(t, body):
        return struct.pack(">I", len(body)) + t + body + struct.pack(">I", zlib.crc32(t + body) & 0xFFFFFFFF)

    data = b"\x89PNG\r\n\x1a\n"
    data += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 4, 3, 0, 0, 0))
    data += chunk(b"PLTE", b"".join(bytes(c) for c in palette))
    if transparent:
        data += chunk(b"tRNS", b"\x00")
    data += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    data += chunk(b"IEND", b"")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(data)


def _read_gray2(path):
    """2-bit grayscale PNG (the menu icons) -> (w, h, rows of 0..3 where 3 is white)."""
    data = Path(path).read_bytes()
    i, idat = 8, b""
    while i < len(data):
        n, t = struct.unpack(">I4s", data[i:i + 8])
        body = data[i + 8:i + 8 + n]
        if t == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
        elif t == b"IDAT":
            idat += body
        i += 12 + n
    assert ctype == 0 and depth == 2, path
    raw = zlib.decompress(idat)
    stride = (w * 2 + 7) // 8
    rows, prev, pos = [], bytearray(stride), 0
    for _ in range(h):
        f = raw[pos]
        line = bytearray(raw[pos + 1:pos + 1 + stride])
        pos += 1 + stride
        for x in range(stride):
            a = line[x - 1] if x >= 1 else 0
            b = prev[x]
            c = prev[x - 1] if x >= 1 else 0
            if f == 1:
                line[x] = (line[x] + a) & 0xFF
            elif f == 2:
                line[x] = (line[x] + b) & 0xFF
            elif f == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 0xFF
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else (b if pb <= pc else c))) & 0xFF
        rows.append(bytes(line))
        prev = line
    px = []
    for r in rows:
        out = []
        for byte in r:
            out += [(byte >> 6) & 3, (byte >> 4) & 3, (byte >> 2) & 3, byte & 3]
        px.append(out[:w])
    return w, h, px


def _gbc(c):
    """A GBC 5-bit colour (as pret's PNGs carry it, already 8-bit) is kept as is."""
    return tuple(c)


def _transparent_background(px, w, h, white):
    """Index 0 for the white pixels connected to the edge; the rest keep their colour."""
    out = [[None] * w for _ in range(h)]
    stack = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
    seen = set()
    while stack:
        x, y = stack.pop()
        if (x, y) in seen or not (0 <= x < w and 0 <= y < h) or px[y][x] != white:
            continue
        seen.add((x, y))
        out[y][x] = 0
        stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return seen


def build_gen2_sprites(d, species_consts, species_ids, out_dir):
    """front/<id>.png (56x56, 5 colours: transparent background, white, two palette colours, black)
    and icon/<id>.png (32x32: the 16x16 menu icon doubled, coloured with the species' palette).

    The front is the decomp's own pic for this version: pokegold's front_gold.png or
    front_silver.png, pokecrystal's front.png (first animation frame). Each PNG's palette is the
    game's normal palette for that species.
    """
    root = d.root
    icons = d.menu_icons(species_consts)
    out = {}
    for const, sid in zip(species_consts, species_ids):
        folder = const.lower().replace("__", "_")
        folder = {"nidoran_f": "nidoran_f", "nidoran_m": "nidoran_m", "mr_mime": "mr__mime", "farfetch_d": "farfetch_d"}.get(folder, folder)
        gdir = root / "gfx" / "pokemon" / (folder if (root / "gfx" / "pokemon" / folder).exists() else const.lower())
        if const == "UNOWN":
            gdir = root / "gfx" / "pokemon" / "unown_a"
        # pokegold keeps one front.png when Gold's and Silver's pics are the same, else front_gold/front_silver.png
        path = gdir / {"gold": "front_gold.png", "silver": "front_silver.png"}.get(d.game, "front.png")
        if not path.exists():
            path = gdir / "front.png"
        w, h, px, plte = read_indexed(path)
        side = w
        frame = px[:side]
        white_idx = 0
        colors = [tuple(plte[i]) for i in range(4)]
        # index 0 transparent, 1 white, 2 light, 3 dark, 4 black
        bg = _transparent_background(frame, side, side, white_idx)
        S = 56
        ox, oy = (S - side) // 2, S - side
        canvas = [[0] * S for _ in range(S)]
        for y in range(side):
            for x in range(side):
                c = frame[y][x]
                canvas[oy + y][ox + x] = 0 if (x, y) in bg else c + 1
        pal = [(255, 255, 255), colors[0], colors[1], colors[2], colors[3]]
        _png(Path(out_dir) / "front" / f"{sid}.png", S, S, canvas, pal)
        # icon
        icon_file = root / "gfx" / "icons" / (icons[const][len("ICON_"):].lower() + ".png")
        iw, ih, ipx = _read_gray2(icon_file)
        first = ipx[:16]
        ibg = _transparent_background(first, 16, 16, 3)
        icanvas = [[0] * 32 for _ in range(32)]
        for y in range(16):
            for x in range(16):
                g = first[y][x]  # 3 white, 2 light, 1 dark, 0 black
                v = 0 if (x, y) in ibg else {3: 1, 2: 2, 1: 3, 0: 4}[g]
                for dy in (0, 1):
                    for dx in (0, 1):
                        icanvas[2 * y + dy][2 * x + dx] = v
        _png(Path(out_dir) / "icon" / f"{sid}.png", 32, 32, icanvas, pal)
        out[sid] = {"front": f"front/{sid}.png", "icon": f"icon/{sid}.png"}
    return out


# ---------------------------------------------------------------------- map scripts

_EV = {
    "givepoke": re.compile(r"^givepoke (\w+),\s*(\w+)"),
    "giveegg": re.compile(r"^giveegg (\w+),\s*(\w+)"),
    "loadwildmon": re.compile(r"^loadwildmon (\w+),\s*(\d+)"),
    "trainer": re.compile(r"^trainer (\w+),\s*(\w+),\s*(\w+)"),
    "loadtrainer": re.compile(r"^loadtrainer (\w+),\s*(\w+)"),
    "trade": re.compile(r"^trade (NPC_TRADE_\w+)"),
    "giveitem": re.compile(r"^(?:verbosegiveitem|giveitem) (\w+)(?:,\s*(\d+))?"),
    "pokemart": re.compile(r"^pokemart (\w+),\s*(\w+)"),
    "itemball": re.compile(r"^itemball (\w+)(?:,\s*(\d+))?"),
    "hiddenitem": re.compile(r"^hiddenitem (\w+),\s*(\w+)"),
    "special": re.compile(r"^special (\w+)"),
    "takecoins": re.compile(r"^takecoins (\w+)"),
}


def map_events(d, name):
    """Events in maps/<name>.asm, in file order: [{kind, label, args, ...}].

    `label` is the enclosing global script label. Item balls and hidden items are
    resolved through the object/bg events that point at their labels; `coins` is the
    price of a Game Corner prize (the `takecoins` that follows it in the same block).
    """
    text = d.map_file(name)
    if not text:
        return []
    consts = {}
    for m in re.finditer(r"^DEF (\w+)\s+EQU\s+(\d+)", text, re.M):
        consts[m.group(1)] = int(m.group(2))
    out = []
    label = None
    # pokegold picks the version at run time: `checkver` / `iftrue .Silver` runs the fall-through
    # lines in Gold and the `.Silver` block in Silver. `side` is the version the current line
    # belongs to (None: both); a Silver block runs until a label outside its prefix.
    side, silver_label, prev = None, None, ""
    for raw in text.split("\n"):
        ln = _strip_comment(raw).strip()
        if not ln:
            continue
        m = re.match(r"^(\.?\w+)::?$", ln)
        if m:
            name = m.group(1)
            if not name.startswith("."):
                label = name
                side, silver_label = None, None
            elif silver_label and name == silver_label:
                side = "silver"
            elif side == "silver" and not name.startswith(silver_label.split("_")[0]):
                side, silver_label = None, None
            continue
        mm = re.match(r"^iftrue (\.\w+)$", ln)
        if prev == "checkver" and mm:
            side, silver_label = "gold", mm.group(1)
        prev = ln
        for kind, rx in _EV.items():
            mm = rx.match(ln)
            if mm:
                if side and d.game in ("gold", "silver") and side != d.game:
                    break
                out.append(dict(kind=kind, label=label, args=[g for g in mm.groups()]))
                break
    # Game Corner prices: the takecoins after a prize in the same label
    for i, e in enumerate(out):
        if e["kind"] in ("givepoke", "giveitem"):
            nxt = next((x for x in out[i + 1:i + 4] if x["kind"] == "takecoins" and x["label"] == e["label"]), None)
            if nxt and nxt["args"][0] in consts:
                e["coins"] = consts[nxt["args"][0]]
    # object and bg events pointing at item labels
    objs = re.findall(r"object_event\s+(\d+),\s*(\d+),\s*(\w+),[^\n]*?(OBJECTTYPE_\w+),\s*\w+,\s*(\w+),\s*(-?\w+)", text)
    bgs = re.findall(r"bg_event\s+(\d+),\s*(\d+),\s*(BGEVENT_\w+),\s*(\w+)", text)
    ball_labels = {o[4] for o in objs if o[3] == "OBJECTTYPE_ITEMBALL"}
    hidden_labels = {b[3]: (int(b[0]), int(b[1])) for b in bgs if b[2] == "BGEVENT_ITEM"}
    ball_flags = {o[4]: o[5] for o in objs if o[3] == "OBJECTTYPE_ITEMBALL"}
    for e in out:
        if e["kind"] == "itemball" and e["label"] not in ball_labels:
            e["orphan"] = True
        # The event flag that marks the item taken: two maps can share one (a contest copy of a map).
        if e["kind"] == "itemball" and ball_flags.get(e["label"], "-1") != "-1":
            e["flag"] = ball_flags[e["label"]]
        if e["kind"] == "hiddenitem":
            e["coords"] = hidden_labels.get(e["label"])
            if len(e["args"]) > 1 and (e["args"][1] or "").startswith("EVENT_"):
                e["flag"] = e["args"][1]
    e_objs = [dict(x=int(o[0]), y=int(o[1]), sprite=o[2], type=o[3], script=o[4], flag=o[5]) for o in objs]
    return out, e_objs
