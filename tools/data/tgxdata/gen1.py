"""Readers for the Gen 1 decomps: pret/pokered (Red and Blue) and pret/pokeyellow.

Both are rgbds assembly like the Gen 2 decomps, so this module reuses `gen2.Gen2Decomp`'s
preprocessor (pokered's `IF DEF(_RED)` / `IF DEF(_BLUE)` blocks) and line reader, and adds
what Gen 1 lays out differently:

- species have an internal index (`RHYDON` is 1) and a Pokédex number (`DEX_RHYDON`);
  base stats are in Pokédex order, the evolution/learnset pointers in internal order;
- maps are numbered `map_const`s, grouped into "indoor groups" (`end_indoor_group`) that the
  town map names; each map's objects (`data/maps/objects/<Label>.asm`) carry its trainers
  (`OPP_<CLASS>, <n>`), item balls and the wild Pokémon that stand in the overworld;
- wild tables are one pointer per map (`WildDataPointers`), ten grass and ten water slots;
- trainer parties are numbered within their class, in `data/trainers/parties.asm`.

Every reader returns decomp constants; `gen1_build.py` maps them onto the contract's ids.
"""

import re
from collections import OrderedDict
from pathlib import Path

from .gen2 import Gen2Decomp, _png, _read_gray2, _strip_comment, _transparent_background, gb_text

VERSIONS = {"red": ("pokered", {"_RED"}), "blue": ("pokered", {"_BLUE"}), "yellow": ("pokeyellow", set())}


def _int(s):
    s = s.strip()
    if s.startswith("$"):
        return int(s[1:], 16)
    if s.startswith("%"):
        return int(s[1:], 2)
    return int(s)


def _args(s):
    return [a.strip() for a in s.split(",")] if s.strip() else []


class Gen1Decomp(Gen2Decomp):
    """One version of a Gen 1 decomp: `root` is the extracted tarball, `game` one of VERSIONS."""

    def __init__(self, root, game):
        self.root = Path(root)
        self.game = game
        self.defines = VERSIONS[game][1]
        self._cache = {}
        self._consts = None
        self._memo = {}

    def _once(self, key, fn):
        if key not in self._memo:
            self._memo[key] = fn()
        return self._memo[key]

    # -- constants ----------------------------------------------------------
    def consts(self):
        if self._consts is None:
            c = OrderedDict()
            for rel in ("constants/pokemon_constants.asm", "constants/pokedex_constants.asm", "constants/move_constants.asm",
                        "constants/item_constants.asm", "constants/type_constants.asm", "constants/script_constants.asm"):
                c.update(self.enum(rel))
            self._consts = c
        return self._consts

    def species_index(self):
        """Internal index -> SPECIES constant (1-190, with MissingNo. gaps skipped)."""
        def f():
            out, cv = {}, 0
            for ln in self.lines("constants/pokemon_constants.asm"):
                parts = ln.split(None, 1)
                if parts[0] == "const_def":
                    cv = _int(parts[1]) if len(parts) > 1 else 0
                elif parts[0] == "const":
                    out[cv] = parts[1].split()[0]
                    cv += 1
                elif parts[0] == "const_skip":
                    cv += _int(parts[1]) if len(parts) > 1 else 1
            return out
        return self._once("species_index", f)

    def dex_of(self):
        """SPECIES -> Pokédex number."""
        def f():
            c = self.enum("constants/pokedex_constants.asm")
            return {k[4:]: v for k, v in c.items() if k.startswith("DEX_") and isinstance(v, int) and 1 <= v <= 151}
        return self._once("dex_of", f)

    def species_by_dex(self):
        dex = self.dex_of()
        out = sorted(dex, key=lambda k: dex[k])
        assert len(out) == 151, len(out)
        return out

    def trainer_classes(self):
        """Trainer class constants in order (1-based: YOUNGSTER is 1)."""
        def f():
            out = []
            for ln in self.lines("constants/trainer_constants.asm"):
                m = re.match(r"trainer_const (\w+)", ln)
                if m:
                    out.append(m.group(1))
            return out[1:] if out and out[0] == "NOBODY" else out
        return self._once("trainer_classes", f)

    # -- pokemon ------------------------------------------------------------
    def base_stats(self):
        """{SPECIES: record} from data/pokemon/base_stats/*.asm (and Mew's, kept apart)."""
        def f():
            out = OrderedDict()
            files = re.findall(r'INCLUDE "(data/pokemon/base_stats/\w+\.asm)"', self.read("data/pokemon/base_stats.asm"))
            if "data/pokemon/base_stats/mew.asm" not in files:
                files.append("data/pokemon/base_stats/mew.asm")
            for rel in files:
                ls = list(self.lines(rel))
                dbs = [ln[3:] for ln in ls if ln.startswith("db ")]
                dex = dbs[0].strip()
                assert dex.startswith("DEX_"), (rel, dex)
                stats = [_int(x) for x in dbs[1].split(",")]
                types = _args(dbs[2])
                lvl1 = [m for m in _args(dbs[5]) if m != "NO_MOVE"]
                tm = []
                it = iter(ls)
                for ln in it:
                    if ln.startswith("tmhm"):
                        body = ln[4:]
                        while body.rstrip().endswith("\\"):
                            body = body.rstrip()[:-1] + "," + next(it)
                        # UNUSED is the 56th bit after 50 TMs and 5 HMs, which Mew sets with all the rest
                        tm = [x.strip() for x in body.split(",") if x.strip() and x.strip() != "UNUSED"]
                        break
                out[dex[4:]] = dict(stats=dict(zip(["hp", "atk", "def", "spe", "spc"], stats)), types=types,
                                    catch_rate=_int(dbs[3]), base_exp=_int(dbs[4]), level1=lvl1, growth=dbs[6].strip(), tmhm=tm)
            return out
        return self._once("base_stats", f)

    def evos_moves(self):
        """{SPECIES: (evolutions[], level_up[(level, MOVE)])}, read through the pointer table (internal order)."""
        def f():
            text = self.read("data/pokemon/evos_moves.asm")
            head = text[text.index("EvosMovesPointerTable:"):]
            ptrs = re.findall(r"^\s*dw (\w+)", head[:head.index("assert_table_length")], re.M)
            blocks = _blocks(text)
            idx = self.species_index()
            out = OrderedDict()
            for i, label in enumerate(ptrs, 1):
                sp = idx.get(i)
                if not sp or sp not in self.dex_of():
                    continue
                evos, moves, part = [], [], 0
                for ln in blocks[label]:
                    if not ln.startswith("db "):
                        continue
                    vals = _args(ln[3:])
                    if vals == ["0"]:
                        part += 1
                        if part == 2:
                            break
                        continue
                    if part == 0:
                        evos.append(vals)
                    else:
                        moves.append((_int(vals[0]), vals[1]))
                out[sp] = (evos, moves)
            return out
        return self._once("evos_moves", f)

    def monster_names(self):
        """Internal-index species names as the game prints them (NIDORAN♂)."""
        names = re.findall(r'dname "([^"]*)"', self.read("data/pokemon/names.asm"))
        idx = self.species_index()
        return {idx[i]: n for i, n in enumerate(names, 1) if i in idx}

    # -- moves --------------------------------------------------------------
    def moves(self):
        rows = []
        for ln in self.lines("data/moves/moves.asm"):
            if ln.startswith("move ") and "," in ln:
                a = _args(ln[5:])
                rows.append(dict(const=a[0], effect=a[1], power=_int(a[2]), type=a[3], accuracy=_int(a[4]), pp=_int(a[5])))
        return rows

    def move_consts(self):
        """Move constants by number (1-165)."""
        c = self.enum("constants/move_constants.asm")
        out = {}
        for k, v in c.items():
            if isinstance(v, int) and 1 <= v <= 165 and k == k.upper() and not k.startswith("NUM_") and v not in out:
                out[v] = k
        return out

    def type_matchups(self):
        out = []
        for ln in self.lines("data/types/type_matchups.asm"):
            if ln.startswith("db ") and "," in ln:
                a, d, eff = _args(ln[3:])
                out.append((a, d, {"SUPER_EFFECTIVE": 2.0, "NOT_VERY_EFFECTIVE": 0.5, "NO_EFFECT": 0.0}[eff]))
        return out

    def tmhm_moves(self):
        """TM01..TM50, HM01..HM05 -> MOVE (from item_constants' add_tm/add_hm)."""
        tms, hms = [], []
        for ln in self.lines("constants/item_constants.asm"):
            m = re.match(r"add_(tm|hm) (\w+)", ln)
            if m:
                (tms if m.group(1) == "tm" else hms).append(m.group(2))
        return tms, hms

    # -- items --------------------------------------------------------------
    def items(self):
        """[(num, CONST, name, price, key_item)] for the real items (not the elevator floors)."""
        def f():
            text = self.read("constants/item_constants.asm")
            consts = []
            for ln in self.lines("constants/item_constants.asm"):
                m = re.match(r"const (\w+)", ln)
                if m:
                    consts.append(m.group(1))
                if ln.startswith("DEF NUM_ITEMS"):
                    break
            consts = [c for c in consts if c != "NO_ITEM"]
            names = [gb_text(x) for x in re.findall(r'li "([^"]*)"', self.read("data/items/names.asm"))]
            prices = [_int(x) for x in re.findall(r"bcd3 (\d+)", self.read("data/items/prices.asm"))]
            keys = re.findall(r"dbit (TRUE|FALSE)", self.read("data/items/key_items.asm"))
            del text
            out = []
            for i, c in enumerate(consts):
                if c.startswith("FLOOR_"):
                    break
                out.append((i + 1, c, names[i], prices[i], keys[i] == "TRUE" if i < len(keys) else False))
            return out
        return self._once("items", f)

    def tm_prices(self):
        return [int(x) * 1000 for x in re.findall(r"nybble (\d+)", self.read("data/items/tm_prices.asm"))]

    def marts(self):
        """{label: [ITEM, ...]} from data/items/marts.asm."""
        out = OrderedDict()
        label = None
        for ln in self.lines("data/items/marts.asm"):
            m = re.match(r"(\w+)::?", ln)
            if m and not ln.startswith("script_mart"):
                label = m.group(1)
                continue
            if ln.startswith("script_mart") and label:
                out[label] = _args(ln[len("script_mart"):])
        return out

    # -- maps ---------------------------------------------------------------
    def maps(self):
        """OrderedDict CONST -> {num, label, group, tileset} for every map with a header."""
        def f():
            out = OrderedDict()
            num, pending = 0, []
            first_indoor = None
            groups = set()
            for ln in self.lines("constants/map_constants.asm"):
                m = re.match(r"map_const (\w+),", ln)
                if m:
                    out[m.group(1)] = dict(num=num, label=None, group=None, tileset=None)
                    pending.append(m.group(1))
                    num += 1
                    continue
                if ln.startswith("DEF FIRST_INDOOR_MAP"):
                    first_indoor = num
                    for c in pending:
                        out[c]["group"] = c
                    pending = []
                m = re.match(r"end_indoor_group (\w+)", ln)
                if m:
                    # ROUTE_12_2 continues ROUTE_12's group; ROUTE_2 is a group of its own.
                    g = m.group(1)
                    base = re.sub(r"_\d$", "", g)
                    if base != g and base in groups:
                        g = base
                    groups.add(g)
                    for c in pending:
                        out[c]["group"] = g
                    pending = []
            assert first_indoor
            for p in sorted((self.root / "data/maps/headers").glob("*.asm")):
                m = re.search(r"map_header (\w+), (\w+), (\w+)", p.read_text(encoding="utf-8"))
                if m and m.group(2) in out:
                    out[m.group(2)]["label"] = m.group(1)
                    out[m.group(2)]["tileset"] = m.group(3)
            return OrderedDict((k, v) for k, v in out.items() if v["label"])
        return self._once("maps", f)

    def map_objects(self, label):
        """object_events of a map: [{x, y, sprite, text, args[]}] (args: OPP_CLASS, n / SPECIES, level / ITEM)."""
        rel = f"data/maps/objects/{label}.asm"
        if not self.exists(rel):
            return []
        out = []
        for ln in self.lines(rel):
            if ln.startswith("object_event"):
                a = _args(ln[len("object_event"):])
                out.append(dict(x=_int(a[0]), y=_int(a[1]), sprite=a[2], text=a[5] if len(a) > 5 else None, args=a[6:]))
        return out

    def script_text(self, label):
        """A map's script file(s): pokeyellow splits long ones into <Label>_2.asm and so on."""
        parts = []
        for p in [self.root / "scripts" / f"{label}.asm"] + sorted((self.root / "scripts").glob(f"{label}_[0-9].asm")):
            if p.exists():
                parts.append(self._preprocess(p.read_text(encoding="utf-8")))
        return "\n".join(parts)

    def wild(self):
        """{MAP: {"grass": (rate, [(level, SPECIES)]), "water": (rate, [...])}} for maps with a table."""
        def f():
            text = self.read("data/wild/grass_water.asm")
            head = text[text.index("WildDataPointers:"):]
            ptrs = re.findall(r"^\s*dw (\w+)", head, re.M)
            nums = {v["num"]: k for k, v in self.maps().items()}
            tables = {}
            for rel in re.findall(r'INCLUDE "(data/wild/maps/\w+\.asm)"', text):
                label, kind, rate, slots = None, None, 0, []
                for ln in self.lines(rel):
                    m = re.match(r"(\w+):$", ln)
                    if m:
                        label = m.group(1)
                        tables.setdefault(label, {})
                        continue
                    m = re.match(r"def_(grass|water)_wildmons (\d+)", ln)
                    if m:
                        kind, rate, slots = m.group(1), int(m.group(2)), []
                        continue
                    if ln.startswith("end_") and kind:
                        tables[label][kind] = (rate, slots)
                        kind = None
                        continue
                    if kind and ln.startswith("db "):
                        lvl, sp = _args(ln[3:])
                        slots.append((_int(lvl), sp))
            out = OrderedDict()
            for i, label in enumerate(ptrs):
                const = nums.get(i)
                t = tables.get(label)
                if not const or not t:
                    continue
                rec = {k: v for k, v in t.items() if v[0] and v[1]}
                if rec:
                    out[const] = rec
            return out
        return self._once("wild", f)

    def wild_probabilities(self):
        return [_int(x) for x in re.findall(r"wild_chance\s+(\d+)", self.read("data/wild/probabilities.asm"))]

    def good_rod(self):
        return [(_int(a), b) for a, b in re.findall(r"db\s+(\d+),\s*(\w+)", self.read("data/wild/good_rod.asm"))]

    def super_rod(self):
        """{MAP: [(weight, level, SPECIES)]}: pokered's fishing groups (each fish equally likely), or
        pokeyellow's four slots per map (40/30/20/10%, `GenerateRandomFishingEncounter`)."""
        text = self.read("data/wild/super_rod.asm")
        out = OrderedDict()
        if "SuperRodFishingSlots" in text:
            for ln in self.lines("data/wild/super_rod.asm"):
                if ln.startswith("db ") and "," in ln:
                    a = _args(ln[3:])
                    slots = [(a[i], _int(a[i + 1])) for i in range(1, 9, 2)]
                    out[a[0]] = [(w, lvl, sp) for w, (sp, lvl) in zip((102, 76, 51, 27), slots)]
            return out
        groups = {}
        for label, body in re.findall(r"^\.(Group\d+):\n((?:\s*db[^\n]*\n)+)", text, re.M):
            rows = re.findall(r"db\s+(\d+),\s*(\w+)", body)
            groups[label] = [(1, _int(a), b) for a, b in rows]
        for m in re.finditer(r"dbw (\w+),\s*\.(Group\d+)", text):
            out[m.group(1)] = groups[m.group(2)]
        return out

    # -- trainers -----------------------------------------------------------
    def trainer_parties(self):
        """{(CLASS, n): [(level, SPECIES)]} with n counted from 1 within the class, and the comment above each."""
        def f():
            text = self.read("data/trainers/parties.asm")
            head = text[text.index("TrainerDataPointers:"):]
            ptrs = re.findall(r"^\s*dw (\w+)", head[:head.index("assert_table_length")], re.M)
            classes = self.trainer_classes()
            out = OrderedDict()
            where = {}
            raw = self.raw("data/trainers/parties.asm")
            for cls, label in zip(classes, ptrs):
                start = re.search(rf"^{label}:", raw, re.M).start()
                nxt = re.search(r"^\w+Data:", raw[start + len(label) + 1:], re.M)
                body = raw[start:start + len(label) + 1 + (nxt.start() if nxt else len(raw))]
                n, note = 0, None
                for line in self._preprocess(body).split("\n")[1:]:
                    c = re.match(r"\s*;\s*(.+)$", line)
                    if c:
                        note = c.group(1).strip()
                        continue
                    ln = _strip_comment(line).strip()
                    if not ln.startswith("db "):
                        continue
                    vals = _args(ln[3:])
                    n += 1
                    if vals[0] == "$FF":
                        vals = vals[1:]
                        party = [(_int(vals[i]), vals[i + 1]) for i in range(0, len(vals) - 1, 2) if vals[i] != "0"]
                    else:
                        lvl = _int(vals[0])
                        party = [(lvl, s) for s in vals[1:] if s != "0"]
                    out[(cls, n)] = party
                    where[(cls, n)] = note
            return out, where
        return self._once("parties", f)

    def trainer_class_names(self):
        names = [gb_text(x) for x in re.findall(r'li "([^"]*)"', self.read("data/trainers/names.asm"))]
        return dict(zip(self.trainer_classes(), names))

    def lone_moves(self):
        """pokered: gym leader number -> (party index, MOVE), and TeamMoves {CLASS: MOVE}."""
        text = self.read("data/trainers/special_moves.asm")
        lone = re.findall(r"db (\d+), (\w+)", text[text.index("LoneMoves:"):text.index("TeamMoves:")])
        team = dict(re.findall(r"db (\w+),\s+(\w+)", text[text.index("TeamMoves:"):]))
        return [(int(a), b) for a, b in lone], {k: v for k, v in team.items() if k != "-1"}

    def special_trainer_moves(self):
        """pokeyellow: {(CLASS, n): [(mon 1-based, slot 1-based, MOVE)]}."""
        out, key = {}, None
        for ln in self.lines("data/trainers/special_moves.asm"):
            if not ln.startswith("db "):
                continue
            a = _args(ln[3:])
            if a == ["0"]:
                key = None
            elif a == ["-1"] or a == ["$ff"]:
                break
            elif key is None and len(a) == 2:
                key = (a[0], _int(a[1]))
                out[key] = []
            elif key and len(a) == 3:
                out[key].append((_int(a[0]), _int(a[1]), a[2]))
        return out

    # -- events -------------------------------------------------------------
    def trades(self):
        """[(give, get, nickname)] in TRADE_FOR_* order."""
        return [(a, b, n) for a, b, _, n in re.findall(r'npctrade (\w+),\s*(\w+),\s*(\w+),\s*"([^"]*)"', self.read("data/events/trades.asm"))]

    def trade_constants(self):
        out = []
        for ln in self.lines("constants/script_constants.asm"):
            m = re.match(r"const (TRADE_FOR_\w+)", ln)
            if m:
                out.append(m.group(1))
        return out

    def prizes(self):
        """[(SPECIES, coins, level)] and [(TM, coins)] from the Celadon prize room."""
        text = self.read("data/events/prizes.asm")

        def block(label, rx):
            body = text[text.index(label + ":"):]
            body = body[:body.index('db "@"')]
            return re.findall(rx, body)

        levels = dict((a, int(b)) for a, b in re.findall(r"db (\w+),\s+(\d+)", self.read("data/events/prize_mon_levels.asm")))
        mons = block("PrizeMenuMon1Entries", r"db (\w+)") + block("PrizeMenuMon2Entries", r"db (\w+)")
        costs = block("PrizeMenuMon1Cost", r"bcd2 (\d+)") + block("PrizeMenuMon2Cost", r"bcd2 (\d+)")
        tms = block("PrizeMenuTMsEntries", r"db (\w+)")
        tm_costs = block("PrizeMenuTMsCost", r"bcd2 (\d+)")
        return [(m, int(c), levels[m]) for m, c in zip(mons, costs)], [(t, int(c)) for t, c in zip(tms, tm_costs)]

    def hidden_items(self):
        """[(MAP, x, y, ITEM)] from data/events/hidden_events.asm (HiddenItems entries)."""
        out, cur = [], None
        for ln in self.lines("data/events/hidden_events.asm"):
            m = re.match(r"hidden_events_for (\w+)", ln)
            if m:
                cur = m.group(1)
                continue
            m = re.match(r"hidden_event\s+(\d+),\s*(\d+),\s*HiddenItems,\s*(\w+)", ln)
            if m and cur:
                out.append((cur, int(m.group(1)), int(m.group(2)), m.group(3)))
        return out

    def palettes(self):
        """{SPECIES: [(r, g, b) x 4]}: each species' SGB palette (white, light, dark, black), 8-bit."""
        def f():
            pal_of = re.findall(r"db (PAL_\w+)\s*;\s*(\S+)", self.read("data/pokemon/palettes.asm"))
            pals = {}
            for ln in self.read("data/sgb/sgb_palettes.asm").split("\n"):
                m = re.match(r"\s*RGB ([\d, ]+);\s*(PAL_\w+)", ln)
                if m:
                    v = [int(x) for x in re.findall(r"\d+", m.group(1))]
                    pals.setdefault(m.group(2), [tuple(c * 255 // 31 for c in v[i:i + 3]) for i in range(0, 12, 3)])
            names = {re.sub(r"[^A-Z0-9]", "", s.upper()): s for s in self.dex_of()}
            out = {}
            for pal, name in pal_of:
                key = re.sub(r"[^A-Z0-9]", "", name.upper().replace("♀", "F").replace("♂", "M"))
                sp = names.get(key) or names.get(key.replace("NIDORANF", "NIDORANF"))
                if sp:
                    out[sp] = pals[pal]
            return out
        return self._once("palettes", f)

    def menu_icons(self):
        """{SPECIES: ICON_*} in Pokédex order."""
        icons = re.findall(r"nybble (ICON_\w+)", self.read("data/pokemon/menu_icons.asm"))
        return dict(zip(self.species_by_dex(), icons))


def _blocks(text):
    """label -> stripped lines until the next global label."""
    out, cur = {}, None
    for line in text.split("\n"):
        ln = _strip_comment(line).strip()
        m = re.match(r"^(\w+)::?$", ln)
        if m:
            cur = m.group(1)
            out[cur] = []
            continue
        if cur and ln:
            out[cur].append(ln)
    return out


# ---------------------------------------------------------------------- sprites

# The 16x16 party icon of each ICON_* kind: (file, first tile, tiles). 16-wide sprite sheets keep
# a frame's four tiles two by two; the 8-wide icon files hold the left half, which the game mirrors.
_ICON_SOURCES = {
    "ICON_MON": ("gfx/sprites/monster.png", 12, 4), "ICON_BALL": ("gfx/sprites/poke_ball.png", 0, 4),
    "ICON_HELIX": ("gfx/sprites/fossil.png", 0, 4),  # PokeBallSprite loads 8 tiles: the ball, then FossilSprite
    "ICON_FAIRY": ("gfx/sprites/fairy.png", 12, 4), "ICON_BIRD": ("gfx/sprites/bird.png", 12, 4),
    "ICON_WATER": ("gfx/sprites/seel.png", 0, 4), "ICON_PIKACHU": ("gfx/sprites/pikachu.png", 0, 4),
    "ICON_BUG": ("gfx/icons/bug.png", 0, 2), "ICON_GRASS": ("gfx/icons/plant.png", 0, 2),
    "ICON_SNAKE": ("gfx/icons/snake.png", 0, 2), "ICON_QUADRUPED": ("gfx/icons/quadruped.png", 0, 2),
}


def _icon_pixels(root, kind):
    rel, tile, n = _ICON_SOURCES[kind]
    w, h, px = _read_gray2(root / rel)
    out = [[3] * 16 for _ in range(16)]
    if n == 4:
        # tiles t, t+1 on one row, t+2, t+3 on the next, of a 16-wide sheet
        y0 = (tile // 2) * 8
        for y in range(16):
            for x in range(16):
                out[y][x] = px[y0 + y][x]
    else:
        y0 = tile * 8
        for y in range(16):
            for x in range(8):
                out[y][x] = px[y0 + y][x]
                out[y][15 - x] = px[y0 + y][x]
    return out


def build_gen1_sprites(d, species_consts, species_ids, out_dir):
    """front/<id>.png (56x56: transparent background, then the species' four SGB colours) and
    icon/<id>.png (32x32: the 16x16 party icon doubled, in the same colours).

    The front is this decomp's own pic (pokered's for Red and Blue, pokeyellow's for Yellow),
    bottom-aligned and centred on a 56x56 canvas as the game draws it."""
    root = d.root
    pals = d.palettes()
    icons = d.menu_icons()
    out = {}
    for const, sid in zip(species_consts, species_ids):
        name = {"NIDORAN_F": "nidoranf", "NIDORAN_M": "nidoranm", "MR_MIME": "mr.mime", "FARFETCHD": "farfetchd"}.get(const, const.lower())
        path = root / "gfx" / "pokemon" / "front" / f"{name}.png"
        if not path.exists():
            cands = [p for p in (root / "gfx" / "pokemon" / "front").glob("*.png")
                     if re.sub(r"[^a-z]", "", p.stem) == re.sub(r"[^a-z]", "", const.lower())]
            if len(cands) != 1:
                raise SystemExit(f"{d.game}: no front sprite for {const}")
            path = cands[0]
        w, h, px = _read_gray2(path)
        bg = _transparent_background(px, w, h, 3)
        S = 56
        ox, oy = (S - w) // 2, S - h
        canvas = [[0] * S for _ in range(S)]
        for y in range(h):
            for x in range(w):
                canvas[oy + y][ox + x] = 0 if (x, y) in bg else {3: 1, 2: 2, 1: 3, 0: 4}[px[y][x]]
        pal = [(255, 255, 255)] + list(pals[const])
        _png(Path(out_dir) / "front" / f"{sid}.png", S, S, canvas, pal)
        ipx = _icon_pixels(root, icons[const])
        ibg = _transparent_background(ipx, 16, 16, 3)
        icanvas = [[0] * 32 for _ in range(32)]
        for y in range(16):
            for x in range(16):
                v = 0 if (x, y) in ibg else {3: 1, 2: 2, 1: 3, 0: 4}[ipx[y][x]]
                for dy in (0, 1):
                    for dx in (0, 1):
                        icanvas[2 * y + dy][2 * x + dx] = v
        _png(Path(out_dir) / "icon" / f"{sid}.png", 32, 32, icanvas, pal)
        out[sid] = {"front": f"front/{sid}.png", "icon": f"icon/{sid}.png"}
    return out
