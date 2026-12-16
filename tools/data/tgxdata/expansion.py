"""Readers for ROM hacks built on pokeemerald-expansion (docs/multi-gen.md, "ROM hacks").

Two generations of the expansion are covered, picked by `flavor`:

- ``modern`` (expansion 1.7 and later; Emerald Imperium): one ``gSpeciesInfo`` table that
  holds stats, names, learnset and sprite pointers; ``gMovesInfo`` with a per-move
  ``category``; ``gAbilitiesInfo``; ``gItemsInfo``; a ``teachable`` list per species; and
  trainers as ``struct TrainerMon`` arrays with explicit natures and abilities.
- ``legacy`` (the 2021 battle_engine + pokemon_expansion branches; Inclement Emerald):
  ``gBaseStats``, ``gBattleMoves`` with ``.split``, ``gAbilityNames``, ``gItems``,
  ``gTMHMLearnsets`` bit arrays and ``sTutorLearnsets``, and trainers whose levels are
  offsets from the player's highest level, with spreads (``gSets``).

Every table is read from the hack's own sources after the system C preprocessor has expanded
them (``tgxdata/cdata.py``), so `#if` blocks on the hack's config resolve as its build does.
The records come out in the shapes ``hoenn_build.py`` writes (docs/data-schema.md), so the
hack build reuses the Hoenn world readers (maps, wild tables, map scripts) unchanged.
"""

import re
from collections import OrderedDict
from pathlib import Path

from . import cdata
from .cdata import Expr, Indexed
from .decomp import titlecase
from .sprites import read_indexed, read_jasc, write_indexed

FLAGS = ["-DMODERN=1", "-DTESTING=0"]

# Forms that only exist inside a battle, or are items' battle transformations: never a dex entry
# of their own unless the hack's data uses them directly (a wild slot, a trainer, a gift).
BATTLE_ONLY = re.compile(r"_(MEGA(_[XYZ])?|PRIMAL|GMAX|GIGANTAMAX|ULTRA|TOTEM(_\w+)?|ZEN(_MODE)?(_GALAR\w*)?|BLADE|PIROUETTE|SCHOOL|BUSTED"
                         r"|GULPING|GORGING|NOICE(_FACE)?|HANGRY(_MODE)?|COMPLETE|CORE(_\w+)?|SUNSHINE|SUNNY|RAINY|SNOWY|ASH|HERO"
                         r"|STELLAR|TERASTAL|ETERNAMAX|CROWNED|PARTNER|STARTER|BATTLE_BOND|DAWN_WINGS_ULTRA|ORIGINAL_CAP|\w*_CAP"
                         r"|RESOLUTE|CAP|ZEN_MODE_GALARIAN|BUSTED_TOTEM|DISGUISED_TOTEM)$")

REGION_WORD = {"ALOLA": "Alolan", "ALOLAN": "Alolan", "GALAR": "Galarian", "GALARIAN": "Galarian", "HISUI": "Hisuian",
               "HISUIAN": "Hisuian", "PALDEA": "Paldean", "PALDEAN": "Paldean"}

EVO = {
    "EVO_LEVEL": ("level", None), "EVO_LEVEL_FEMALE": ("level", "female"), "EVO_LEVEL_MALE": ("level", "male"),
    "EVO_LEVEL_DAY": ("level", "day"), "EVO_LEVEL_NIGHT": ("level", "night"), "EVO_LEVEL_DUSK": ("level", "dusk"),
    "EVO_LEVEL_RAIN": ("level", "rain"), "EVO_LEVEL_FOG": ("level", "fog"), "EVO_LEVEL_DARK_TYPE_MON_IN_PARTY": ("level", "dark_type_in_party"),
    "EVO_LEVEL_ATK_GT_DEF": ("level", "atk_gt_def"), "EVO_LEVEL_ATK_EQ_DEF": ("level", "atk_eq_def"),
    "EVO_LEVEL_ATK_LT_DEF": ("level", "atk_lt_def"), "EVO_LEVEL_SILCOON": ("level", "personality_silcoon"),
    "EVO_LEVEL_CASCOON": ("level", "personality_cascoon"), "EVO_LEVEL_NINJASK": ("level", None),
    "EVO_LEVEL_SHEDINJA": ("level", "shedinja_spare_slot_and_ball"), "EVO_LEVEL_NATURE_AMPED": ("level", "nature_amped"),
    "EVO_LEVEL_NATURE_LOW_KEY": ("level", "nature_low_key"), "EVO_LEVEL_FAMILY_OF_FOUR": ("level", None),
    "EVO_LEVEL_FAMILY_OF_THREE": ("level", None), "EVO_LEVEL_30_NATURE": ("level", None),
    "EVO_FRIENDSHIP": ("friendship", None), "EVO_FRIENDSHIP_DAY": ("friendship", "day"), "EVO_FRIENDSHIP_NIGHT": ("friendship", "night"),
    "EVO_FRIENDSHIP_MOVE_TYPE": ("friendship", "move_type"),
    "EVO_ITEM": ("item", None), "EVO_ITEM_MALE": ("item", "male"), "EVO_ITEM_FEMALE": ("item", "female"),
    "EVO_ITEM_DAY": ("item", "day"), "EVO_ITEM_NIGHT": ("item", "night"), "EVO_ITEM_HOLD": ("level", "held"),
    "EVO_ITEM_HOLD_DAY": ("level", "held_day"), "EVO_ITEM_HOLD_NIGHT": ("level", "held_night"), "EVO_LEVEL_ITEM": ("level", "held"),
    "EVO_TRADE": ("trade", None), "EVO_TRADE_ITEM": ("trade_item", None), "EVO_TRADE_SPECIFIC_MON": ("trade", "trade_partner"),
    "EVO_BEAUTY": ("beauty", None), "EVO_MOVE": ("level", "move"), "EVO_MOVE_TYPE": ("level", "move_type"),
    "EVO_SPECIFIC_MON_IN_PARTY": ("level", "in_party"), "EVO_MAPSEC": ("level", "place"), "EVO_SPECIFIC_MAP": ("level", "place"),
    "EVO_SPECIFIC_MAPSEC": ("level", "place"), "EVO_MOVE_TWO_SEGMENT": ("level", "move"), "EVO_MOVE_THREE_SEGMENT": ("level", "move"),
    "EVO_CRITICAL_HITS": ("level", "critical_hits"), "EVO_SCRIPT_TRIGGER_DMG": ("level", "damage_taken"),
    "EVO_DARK_SCROLL": ("item", None), "EVO_WATER_SCROLL": ("item", None), "EVO_LEVEL_RECOIL_DAMAGE_MALE": ("level", "recoil_male"),
    "EVO_LEVEL_RECOIL_DAMAGE_FEMALE": ("level", "recoil_female"), "EVO_USE_MOVE_TWENTY_TIMES": ("level", "move_used"),
    "EVO_DEFEAT_THREE_WITH_ITEM": ("level", "defeat_three"), "EVO_OVERWORLD_STEPS": ("level", "steps"),
}

MOVE_FLAG_FIELDS = ["makesContact", "soundMove", "punchingMove", "bitingMove", "pulseMove", "ballisticMove", "powderMove",
                    "danceMove", "windMove", "slicingMove", "healingMove", "ignoresProtect", "ignoresSubstitute", "thawsUser",
                    "minimizeDoubleDamage", "damagesUnderground", "damagesUnderwater", "damagesAirborne", "alwaysCriticalHit"]


def snake(name):
    return re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", name).lower()


def lower_id(const, prefix):
    return const[len(prefix):].lower()


class ExpansionSource:
    """A hack's sources at `root`. `flavor` is "modern" or "legacy" (see the module doc)."""

    def __init__(self, root, flavor, extra_flags=()):
        assert flavor in ("modern", "legacy"), flavor
        self.root = Path(root)
        self.flavor = flavor
        self.flags = FLAGS + list(extra_flags)
        self._tu = {}
        self.c = self._consts()

    # -- translation units ------------------------------------------------------------
    def tu(self, src):
        """The preprocessed text of one source file (cached)."""
        if src not in self._tu:
            self._tu[src] = cdata.preprocess(self.root, src, self.flags)
        return self._tu[src]

    def table(self, src, name):
        t = cdata.tables(self.tu(src), [name]).get(name)
        if t is None:
            raise SystemExit(f"{self.root.name}: no {name} in {src}")
        v = cdata.parse_init(t)
        if isinstance(v, Indexed) and any("..." in k.toks for k in v):
            # GNU range designators: [A ... B] = x
            out = Indexed()
            for k, x in v.items():
                if "..." in k.toks:
                    i = k.toks.index("...")
                    lo, hi = self.c.eval(Expr(k.toks[:i])), self.c.eval(Expr(k.toks[i + 1:]))
                    for n in range(lo, hi + 1):
                        out[Expr([str(n)])] = x
                else:
                    out[k] = x
            v = out
        return v

    def strings(self, *srcs):
        """symbol -> text for every `static const u8 sX[] = _("...")` in the given units."""
        out = {}
        for src in srcs:
            for m in re.finditer(r"\bconst u8 (\w+)\[\w*\]\s*=\s*(?:\(const u8\[\]\)\s*)?_\(((?:\s*\"(?:\\.|[^\"\\])*\")+)\s*\)", self.tu(src)):
                out[m.group(1)] = Expr(cdata.tokenize(m.group(2))).string()
        return out

    def _consts(self):
        names = {}  # in declaration order: the first name declared for a value is its canonical one
        for d in ("include/constants", "include/config"):
            for f in sorted((self.root / d).glob("*.h")):
                for m in re.finditer(r"^\s*#\s*define\s+([A-Z][A-Z0-9_]+)(?=[ \t])", f.read_text(encoding="utf-8", errors="replace"), re.M):
                    names.setdefault(m.group(1), None)
        headers = ["global.h", "constants/species.h", "constants/moves.h", "constants/abilities.h", "constants/items.h",
                   "constants/pokemon.h", "constants/trainers.h", "constants/opponents.h", "constants/battle_move_effects.h",
                   "constants/hold_effects.h", "constants/battle.h", "constants/trade.h"]
        headers = [h for h in headers if (self.root / "include" / h).exists()]
        for h in ("constants/spreads.h", "item.h"):
            if (self.root / "include" / h).exists():
                headers.append(h)
        c = cdata.Consts.probe(self.root, headers, list(names), self.flags)
        for prefix, header in (("MOVE_", "constants/moves.h"), ("SPECIES_", "constants/species.h"), ("ABILITY_", "constants/abilities.h"),
                               ("ITEM_", "constants/items.h"), ("TYPE_", "constants/pokemon.h"), ("NATURE_", "constants/pokemon.h"),
                               ("TRAINER_", "constants/opponents.h")):
            declared = self._declared(header, prefix)
            if prefix == "ITEM_":
                declared |= {n for n in c.values if re.match(r"ITEM_(TM|HM)_\w+$", n)}
            if declared:
                c.allow(prefix, declared)
        # A species value's id is its shortest name: SPECIES_BURMY over SPECIES_BURMY_PLANT, SPECIES_DEOXYS over
        # SPECIES_DEOXYS_NORMAL (the base form keeps the plain name the scripts and other games use).
        ok = c.allowed.get("SPECIES_")
        rev = {}
        for n, v in c.values.items():
            if n.startswith("SPECIES_") and (ok is None or n in ok):
                cur = rev.get(v)
                if cur is None or (len(n), n) < (len(cur), cur):
                    rev[v] = n
        c._rev["SPECIES_"] = rev
        return c

    def canon(self, const, prefix="SPECIES_"):
        """The canonical name of a constant (an alias resolves to the name reverse() gives its value)."""
        v = self.c.values.get(const)
        return self.c.reverse(prefix).get(v, const) if v is not None else const

    def _declared(self, header, prefix):
        """Names a header declares with the prefix: `#define NAME` and enum members."""
        p = self.root / "include" / header
        if not p.exists():
            return set()
        text = p.read_text(encoding="utf-8", errors="replace")
        rx = re.escape(prefix)
        return set(re.findall(r"^\s*#\s*define\s+(" + rx + r"\w+)", text, re.M)) | \
            set(re.findall(r"^\s*(" + rx + r"\w+)\s*(?:=[^,\n]*)?,", text, re.M))

    def name(self, e, prefix):
        """The constant an expression names: the identifier itself when it has the prefix, else by value."""
        if isinstance(e, Expr):
            i = e.ident()
            if i and i.startswith(prefix):
                return self.canon(i, prefix) if prefix in ("SPECIES_",) else i
        v = self.c.try_eval(e)
        return None if v is None else self.c.reverse(prefix).get(int(v))

    def num(self, e, default=0):
        if e is None:
            return default
        v = self.c.try_eval(e)
        return default if v is None else v

    # -- species ----------------------------------------------------------------------
    def species_table(self):
        """const -> raw fields dict (Expr values), for every species constant with data."""
        if "species" in self._tu:
            return self._tu["species"]
        if self.flavor == "modern":
            raw = self.table("src/pokemon.c", "gSpeciesInfo")
        else:
            raw = self.table("src/pokemon.c", "gBaseStats")
        rev = self.c.reverse("SPECIES_")
        out = OrderedDict()
        for k, v in raw.items():
            const = rev.get(self.c.eval(k))
            if const and const not in ("SPECIES_NONE", "SPECIES_EGG") and isinstance(v, dict) and v:
                out[const] = v
        self._tu["species"] = out
        return out

    def species_names(self):
        """const -> display name as the game spells it."""
        if self.flavor == "modern":
            return {k: v["speciesName"].string() if "speciesName" in v else None for k, v in self.species_table().items()}
        raw = self.table("src/data.c", "gSpeciesNames")
        rev = self.c.reverse("SPECIES_")
        return {rev.get(self.c.eval(k)): v.string() for k, v in raw.items() if rev.get(self.c.eval(k))}

    def natdex(self):
        """const -> National Dex number (forms share their base's)."""
        if self.flavor == "modern":
            return {k: self.num(v.get("natDexNum")) for k, v in self.species_table().items()}
        name = "gSpeciesToNationalPokedexNum" if "gSpeciesToNationalPokedexNum[" in self.tu("src/pokemon.c") \
            else "sSpeciesToNationalPokedexNum"  # expansion 1.3 (Run & Bun's base) made the table static
        raw = self.table("src/pokemon.c", name)
        rev = self.c.reverse("SPECIES_")
        out = {}
        for k, v in raw.items():
            const = rev.get(self.c.eval(k) + 1)
            if const:
                out[const] = self.num(v)
        return out

    def form_tables(self):
        """const -> [form consts], base first, for species with forms."""
        text = self.tu("src/pokemon.c")
        rev = self.c.reverse("SPECIES_")
        tables = {n: [rev.get(self.c.eval(x)) for x in cdata.parse_init(t) if isinstance(x, Expr) and self.c.eval(x) != 0xFFFF]
                  for n, t in cdata.all_tables(text, r"u16").items() if n.endswith("FormSpeciesIdTable")}
        out = {}
        if self.flavor == "modern":
            for const, v in self.species_table().items():
                sym = v.get("formSpeciesIdTable")
                if isinstance(sym, Expr) and sym.ident() in tables:
                    out[const] = tables[sym.ident()]
        else:
            for k, v in self.table("src/pokemon.c", "gFormSpeciesIdTables").items():
                const = rev.get(self.c.eval(k))
                if const and v.ident() in tables:
                    out[const] = tables[v.ident()]
        return out

    def species_flags(self, const):
        f = self.species_table()[const]
        return {k for k in ("isMegaEvolution", "isGigantamax", "isPrimalReversion", "isUltraBurst", "isTotem")
                if self.num(f.get(k)) == 1}

    def base_record(self, const):
        """A species record in the contract's shape, without the fields the build derives."""
        f = self.species_table()[const]
        if self.flavor == "modern":
            types_raw, abil_raw, eggs_raw = f["types"], f["abilities"], f["eggGroups"]
            held = (f.get("itemCommon"), f.get("itemRare"))
        else:
            types_raw, abil_raw = [f["type1"], f["type2"]], f["abilities"]
            eggs_raw, held = [f["eggGroup1"], f["eggGroup2"]], (f.get("itemCommon"), f.get("itemRare"))
        types = []
        for t in types_raw:
            tid = lower_id(self.name(t, "TYPE_"), "TYPE_")
            if tid not in types:
                types.append(tid)
        abilities = []
        for a in abil_raw if isinstance(abil_raw, list) else [abil_raw]:
            n = self.name(a, "ABILITY_")
            if n and n != "ABILITY_NONE" and lower_id(n, "ABILITY_") not in abilities:
                abilities.append(lower_id(n, "ABILITY_"))
        gbyte = int(self.num(f.get("genderRatio")))
        if gbyte == 255:
            female = None
        elif gbyte == 0:
            female = 0.0
        elif gbyte >= 254:
            female, gbyte = 100.0, 254
        else:
            female = round(gbyte * 100 / 255 / 12.5) * 12.5
        eggs = []
        for g in eggs_raw:
            n = self.name(g, "EGG_GROUP_")
            gid = lower_id(n, "EGG_GROUP_") if n else "undiscovered"
            gid = {"no_eggs_discovered": "undiscovered", "none": "undiscovered"}.get(gid, gid)
            if gid not in eggs:
                eggs.append(gid)
        stats = {"hp": self.num(f.get("baseHP")), "atk": self.num(f.get("baseAttack")), "def": self.num(f.get("baseDefense")),
                 "spa": self.num(f.get("baseSpAttack")), "spd": self.num(f.get("baseSpDefense")), "spe": self.num(f.get("baseSpeed"))}
        ev = {k2: self.num(f.get(k1)) for k1, k2 in (("evYield_HP", "hp"), ("evYield_Attack", "atk"), ("evYield_Defense", "def"),
                                                     ("evYield_SpAttack", "spa"), ("evYield_SpDefense", "spd"), ("evYield_Speed", "spe"))
              if self.num(f.get(k1))}
        growth = self.name(f.get("growthRate"), "GROWTH_")
        held_items = {}
        for k, e in zip(("common", "rare"), held):
            n = self.name(e, "ITEM_") if e is not None else None
            if n and n != "ITEM_NONE":
                held_items[k] = self.item_id(n)
        return OrderedDict(
            types=types, base_stats=stats, abilities=abilities,
            growth_rate=lower_id(growth, "GROWTH_") if growth else "medium_fast",
            catch_rate=self.num(f.get("catchRate")), base_exp=self.num(f.get("expYield")), ev_yield=ev,
            female_percent=female, gender_ratio_byte=gbyte, egg_groups=eggs or ["undiscovered"],
            egg_cycles=self.num(f.get("eggCycles")), base_friendship=self.num(f.get("friendship")),
            safari_flee_rate=self.num(f.get("safariZoneFleeRate")), held_items=held_items,
        )

    def evolutions(self):
        """const -> [contract evolution dicts]."""
        out = {}
        if self.flavor == "modern":
            src = {k: v.get("evolutions") for k, v in self.species_table().items() if v.get("evolutions")}
        else:
            rev = self.c.reverse("SPECIES_")
            src = {rev.get(self.c.eval(k)): v for k, v in self.table("src/pokemon.c", "gEvolutionTable").items()}
        for const, evos in src.items():
            lst = []
            for e in evos if isinstance(evos, list) else []:
                if isinstance(e, dict):  # modern {.method, .param, .targetSpecies}
                    parts = [e.get("method"), e.get("param"), e.get("targetSpecies")]
                elif isinstance(e, list) and len(e) >= 3:
                    parts = e[:3]
                else:
                    continue
                method = self.name(parts[0], "EVO_")
                if not method or method in ("EVO_NONE", "EVOLUTIONS_END") or (self.num(parts[0]) or 0) >= 0xFFFD:
                    continue  # 0xFFFD-0xFFFF: Mega Evolution and Primal Reversion, battle forms rather than evolutions
                target = self.name(parts[2], "SPECIES_")
                if not target or target == "SPECIES_NONE":
                    continue
                kind, cond = EVO.get(method, ("level", lower_id(method, "EVO_")))
                ev = OrderedDict(to=self.species_id(target), method=kind)
                param = parts[1]
                if kind == "level" and cond is None or (kind == "level" and cond in ("female", "male", "day", "night", "dusk", "rain", "fog",
                                                                                     "atk_gt_def", "atk_eq_def", "atk_lt_def",
                                                                                     "personality_silcoon", "personality_cascoon",
                                                                                     "dark_type_in_party", "shedinja_spare_slot_and_ball",
                                                                                     "nature_amped", "nature_low_key")):
                    lvl = self.num(param)
                    if lvl:
                        ev["level"] = lvl
                elif kind in ("item", "trade_item") or cond in ("held", "held_day", "held_night"):
                    n = self.name(param, "ITEM_")
                    if n and n != "ITEM_NONE":
                        ev["item"] = self.item_id(n)
                    # Levelling up while holding it: the contract's level + item (Gligar's Razor Fang).
                    if cond in ("held", "held_day", "held_night"):
                        cond = {"held": None, "held_day": "day", "held_night": "night"}[cond]
                # The contract's Gen 4 tokens where they fit (knows_<move>, party_<species>), and like-shaped new ones.
                elif cond == "move":
                    n = self.name(param, "MOVE_")
                    cond = f"knows_{lower_id(n, 'MOVE_')}" if n else "move"
                elif cond == "in_party":
                    n = self.name(param, "SPECIES_")
                    cond = f"party_{self.species_id(n)}" if n else "in_party"
                elif cond == "move_type":
                    n = self.name(param, "TYPE_")
                    cond = f"knows_type_{lower_id(n, 'TYPE_')}" if n else "move_type"
                elif cond == "place":
                    n = self.name(param, "MAPSEC_")
                    cond = f"at_{lower_id(n, 'MAPSEC_')}" if n else "place"
                elif cond == "trade_partner":
                    n = self.name(param, "SPECIES_")
                    cond = f"trade_for_{self.species_id(n)}" if n else "trade_partner"
                if cond:
                    ev["condition"] = cond
                lst.append(ev)
            if const:
                out[const] = lst
        return out

    # -- ids ------------------------------------------------------------------------
    def species_id(self, const):
        return lower_id(const, "SPECIES_")

    def item_id(self, const):
        return self.item_alias().get(const, lower_id(const, "ITEM_"))

    def item_alias(self):
        """ITEM_TM_FOCUS_PUNCH / ITEM_TM01_FOCUS_PUNCH -> tm01; other items keep their lowercase name."""
        if "alias" not in self._tu:
            al = {}
            for item, move, const in self.tmhm():
                al[const] = item
            self._tu["alias"] = al
        return self._tu["alias"]

    # -- machines -----------------------------------------------------------------------
    def tmhm(self):
        """[(tmNN or hmNN, move id, item const)] in machine order."""
        if "tmhm" in self._tu:
            return self._tu["tmhm"]
        out = []
        if self.flavor == "modern":
            text = (self.root / "include/constants/tms_hms.h").read_text(encoding="utf-8")
            text = re.sub(r"//[^\n]*", "", text)
            tms = re.findall(r"F\((\w+)\)", text[text.index("FOREACH_TM("):text.index("FOREACH_HM(")])
            hms = re.findall(r"F\((\w+)\)", text[text.index("FOREACH_HM("):text.index("FOREACH_TMHM(")])
            out = [(f"tm{i:02d}", m.lower(), f"ITEM_TM_{m}") for i, m in enumerate(tms, 1)] + \
                  [(f"hm{i:02d}", m.lower(), f"ITEM_HM_{m}") for i, m in enumerate(hms, 1)]
        else:
            consts = sorted((n for n in self.c.values if re.match(r"ITEM_(TM|HM)\d+_\w+$", n)), key=lambda n: self.c.values[n])
            for n in consts:
                m = re.match(r"ITEM_(TM|HM)(\d+)_(\w+)$", n)
                out.append((f"{m.group(1).lower()}{int(m.group(2)):02d}", None, n))
            moves = self._legacy_tmhm_moves()
            out = [(i, moves.get(i) or c_.split("_", 2)[2].lower(), c_) for i, _, c_ in out]
        self._tu["tmhm"] = out
        return out

    def _legacy_tmhm_moves(self):
        rev = self.c.reverse("MOVE_")
        try:
            raw = self.table("src/party_menu.c", "sTMHMMoves")
        except SystemExit:
            return {}
        out = {}
        n_tm = sum(1 for n in self.c.values if re.match(r"ITEM_TM\d+_\w+$", n))
        for i, e in enumerate(raw):
            mv = rev.get(self.c.eval(e))
            if mv:
                key = f"tm{i + 1:02d}" if i < n_tm else f"hm{i - n_tm + 1:02d}"
                out[key] = lower_id(mv, "MOVE_")
        return out

    # -- learnsets ------------------------------------------------------------------------
    def learnsets(self, consts):
        """const -> {level_up, machines, tutor, egg} for the given species constants."""
        text = self.tu("src/pokemon.c")
        rev_m = self.c.reverse("MOVE_")
        lu_tables = {n: cdata.parse_init(t) for n, t in cdata.all_tables(text, r"struct LevelUpMove").items()}

        def mv(e):
            n = rev_m.get(self.c.eval(e))
            return lower_id(n, "MOVE_") if n and n not in ("MOVE_NONE", "MOVE_UNAVAILABLE") else None

        def level_up(sym):
            out = []
            for x in lu_tables.get(sym, []):
                if isinstance(x, dict) and "move" in x:
                    m = mv(x["move"])
                    if m and self.c.eval(x["move"]) not in (0xFFFF,):
                        out.append([self.num(x["level"]), m])
            return out

        tm_moves = {m: item for item, m, _ in self.tmhm()}
        out = {}
        if self.flavor == "modern":
            u16 = cdata.all_tables(text, r"u16")
            info = self.species_table()
            for const in consts:
                f = info[const]
                lu = level_up((f.get("levelUpLearnset") or Expr([])).ident())
                teach_sym = (f.get("teachableLearnset") or Expr([])).ident()
                teach = [mv(x) for x in cdata.parse_init(u16[teach_sym])] if teach_sym in u16 else []
                teach = [m for m in teach if m]
                egg_sym = (f.get("eggMoveLearnset") or Expr([])).ident()
                egg = [m for m in (mv(x) for x in cdata.parse_init(u16[egg_sym])) if m] if egg_sym in u16 else []
                machines = sorted({tm_moves[m] for m in teach if m in tm_moves}, key=machine_order)
                out[const] = OrderedDict(level_up=lu, machines=machines, tutor=[m for m in teach if m not in tm_moves], egg=egg)
            return out
        # legacy
        rev_s = self.c.reverse("SPECIES_")
        ptr = {rev_s.get(self.c.eval(k)): v.ident() for k, v in self.table("src/pokemon.c", "gLevelUpLearnsets").items()}
        tm_text = (self.root / "src/data/pokemon/tmhm_learnsets.h").read_text(encoding="utf-8")
        tmhm = {}
        for m in re.finditer(r"\[(SPECIES_\w+)\]\s*=\s*TMHM_LEARNSET\s*\(", tm_text):
            i = m.end() - 1
            body = tm_text[i:cdata.match_close(tm_text, i, "(", ")")]
            tmhm[m.group(1)] = sorted({f"{k.lower()}{int(n):02d}" for k, n in re.findall(r"TMHM[12]\((TM|HM)(\d+)_\w+\)", body)},
                                      key=machine_order)
        tutor_order = [mv(v) for _, v in self.table("src/party_menu.c", "gTutorMoves").items()]
        tutor_bits = {rev_s.get(self.c.eval(k)): [self.num(x) for x in v] for k, v in self.table("src/party_menu.c", "sTutorLearnsets").items()}
        eggs = self._legacy_egg_moves()
        for const in consts:
            bits = tutor_bits.get(const, [])
            tut = [tutor_order[w * 32 + b] for w, word in enumerate(bits) for b in range(32)
                   if word >> b & 1 and w * 32 + b < len(tutor_order) and tutor_order[w * 32 + b]]
            out[const] = OrderedDict(level_up=level_up(ptr.get(const)), machines=tmhm.get(const, []), tutor=tut, egg=eggs.get(const, []))
        return out

    def _legacy_egg_moves(self):
        raw = self.table("src/daycare.c", "gEggMoves")
        rev_s, rev_m = self.c.reverse("SPECIES_"), self.c.reverse("MOVE_")
        out, cur = {}, None
        for e in raw:
            v = self.c.eval(e)
            if v == 0xFFFF:
                break
            if v > 20000:
                cur = rev_s.get(v - 20000)
                out.setdefault(cur, [])
            elif cur and rev_m.get(v):
                out[cur].append(lower_id(rev_m[v], "MOVE_"))
        return out

    # -- moves, abilities, types ---------------------------------------------------------
    def moves(self):
        rev_t, rev_m = self.c.reverse("TYPE_"), self.c.reverse("MOVE_")
        out = []
        if self.flavor == "modern":
            raw = self.table("src/pokemon.c", "gMovesInfo")
            for k, f in raw.items():
                num = self.c.eval(k)
                const = rev_m.get(num)
                if not const or const == "MOVE_NONE" or not isinstance(f, dict) or "name" not in f:
                    continue
                cat = self.name(f.get("category"), "DAMAGE_CATEGORY_")
                category = lower_id(cat, "DAMAGE_CATEGORY_") if cat else "status"
                chance = 0
                for ae in f.get("additionalEffects") or []:
                    if isinstance(ae, dict):
                        chance = max(chance, self.num(ae.get("chance")))
                flags = [snake(x) for x in MOVE_FLAG_FIELDS if self.num(f.get(x)) == 1]
                eff = self.name(f.get("effect"), "EFFECT_")
                tgt = self.name(f.get("target"), "MOVE_TARGET_") or self.name(f.get("target"), "TARGET_")
                out.append(OrderedDict(id=lower_id(const, "MOVE_"), num=num, name=f["name"].string(),
                                       type=lower_id(rev_t.get(self.c.eval(f["type"]), "TYPE_NORMAL"), "TYPE_"), category=category,
                                       power=self.num(f.get("power")), accuracy=self.num(f.get("accuracy")), pp=self.num(f.get("pp")),
                                       priority=self.num(f.get("priority")),
                                       target=lower_id(tgt, "MOVE_TARGET_") if tgt and tgt.startswith("MOVE_TARGET_") else (tgt or "selected").lower(),
                                       effect=lower_id(eff, "EFFECT_") if eff else "hit", effect_chance=chance, flags=flags,
                                       description=(f.get("description").string() if isinstance(f.get("description"), Expr) else "") or ""))
            return out
        raw = self.table("src/pokemon.c", "gBattleMoves")
        names = {rev_m.get(self.c.eval(k)): v.string() for k, v in self.table("src/data.c", "gMoveNamesLong").items()} \
            if "gMoveNamesLong" in self.tu("src/data.c") else {}
        short = {rev_m.get(self.c.eval(k)): v.string() for k, v in self.table("src/data.c", "gMoveNames").items()}
        descs_sym = {rev_m.get(self.c.eval(k) + 1): v.ident() for k, v in self.table("src/pokemon_summary_screen.c", "gMoveDescriptionPointers").items()} \
            if "gMoveDescriptionPointers" in self.tu("src/pokemon_summary_screen.c") else {}
        strings = self.strings("src/pokemon_summary_screen.c")
        flag_bits = {v: lower_id(n, "FLAG_") for n, v in self.c.values.items() if n.startswith("FLAG_") and v and v & (v - 1) == 0 and v < (1 << 24)
                     and n in ("FLAG_MAKES_CONTACT", "FLAG_PROTECT_AFFECTED", "FLAG_MAGIC_COAT_AFFECTED", "FLAG_SNATCH_AFFECTED",
                               "FLAG_MIRROR_MOVE_AFFECTED", "FLAG_KINGS_ROCK_AFFECTED", "FLAG_HIGH_CRIT", "FLAG_RECKLESS_BOOST",
                               "FLAG_IRON_FIST_BOOST", "FLAG_SHEER_FORCE_BOOST", "FLAG_STRONG_JAW_BOOST", "FLAG_MEGA_LAUNCHER_BOOST",
                               "FLAG_STAT_STAGES_IGNORED", "FLAG_DMG_MINIMIZE", "FLAG_DMG_UNDERGROUND", "FLAG_DMG_UNDERWATER",
                               "FLAG_SOUND", "FLAG_BALLISTIC", "FLAG_PROTECTION_MOVE", "FLAG_POWDER", "FLAG_TARGET_ABILITY_IGNORED",
                               "FLAG_DANCE", "FLAG_DMG_2X_IN_AIR", "FLAG_DMG_IN_AIR", "FLAG_DMG_UNGROUNDED_IGNORE_TYPE_IF_FLYING",
                               "FLAG_THAW_USER", "FLAG_HIT_IN_SUBSTITUTE", "FLAG_TWO_STRIKES", "FLAG_WIND_MOVE", "FLAG_SLICING_MOVE")}
        for k, f in raw.items():
            num = self.c.eval(k)
            const = rev_m.get(num)
            if not const or const == "MOVE_NONE" or not isinstance(f, dict):
                continue
            split = self.name(f.get("split"), "SPLIT_")
            power = self.num(f.get("power"))
            category = lower_id(split, "SPLIT_") if split else ("status" if power == 0 else "physical")
            fl = self.num(f.get("flags"))
            eff = self.name(f.get("effect"), "EFFECT_")
            tgt = self.name(f.get("target"), "MOVE_TARGET_")
            nm = names.get(const) or short.get(const) or titlecase(lower_id(const, "MOVE_").replace("_", " ").upper())
            out.append(OrderedDict(id=lower_id(const, "MOVE_"), num=num, name=titlecase(nm) if nm.isupper() else nm,
                                   type=lower_id(rev_t.get(self.c.eval(f["type"]), "TYPE_NORMAL"), "TYPE_"), category=category,
                                   power=power, accuracy=self.num(f.get("accuracy")), pp=self.num(f.get("pp")), priority=self.num(f.get("priority")),
                                   target=lower_id(tgt, "MOVE_TARGET_") if tgt else "selected", effect=lower_id(eff, "EFFECT_") if eff else "hit",
                                   effect_chance=self.num(f.get("secondaryEffectChance")),
                                   flags=[n for b, n in sorted(flag_bits.items()) if fl & b],
                                   description=strings.get(descs_sym.get(const), "")))
        return out

    def abilities(self):
        rev = self.c.reverse("ABILITY_")
        out = []
        if self.flavor == "modern":
            for k, f in self.table("src/pokemon.c", "gAbilitiesInfo").items():
                num = self.c.eval(k)
                const = rev.get(num)
                if const and const != "ABILITY_NONE" and isinstance(f, dict) and "name" in f:
                    out.append(OrderedDict(id=lower_id(const, "ABILITY_"), num=num, name=f["name"].string(),
                                           description=(f["description"].string() if isinstance(f.get("description"), Expr) else "") or ""))
            return out
        names = self.table("src/battle_main.c", "gAbilityNames")
        descs = {self.c.eval(k): v.ident() for k, v in self.table("src/battle_main.c", "gAbilityDescriptionPointers").items()}
        strings = self.strings("src/battle_main.c")
        for k, v in names.items():
            num = self.c.eval(k)
            const = rev.get(num)
            if const and const != "ABILITY_NONE":
                out.append(OrderedDict(id=lower_id(const, "ABILITY_"), num=num, name=v.string(), description=strings.get(descs.get(num), "")))
        return out

    def type_chart(self):
        """(types [(const, name)], chart {atk: {def: mult}}) for the real types (not None, Mystery or Stellar)."""
        rev = self.c.reverse("TYPE_")
        if self.flavor == "modern":
            info = self.table("src/battle_main.c", "gTypesInfo")
            names = {rev.get(self.c.eval(k)): v["name"].string() for k, v in info.items() if isinstance(v, dict) and "name" in v}
            table = self.table("src/battle_main.c", "gTypeEffectivenessTable")
            rows = {rev.get(self.c.eval(k)): [self.c.eval(x) / 4096 for x in v] for k, v in table.items()}
            consts = [c for c in sorted(rows, key=lambda c: self.c.values[c]) if c not in ("TYPE_NONE", "TYPE_MYSTERY", "TYPE_STELLAR")]
            chart = {}
            for a in consts:
                chart[lower_id(a, "TYPE_")] = {lower_id(d, "TYPE_"): _mult(rows[a][self.c.values[d]]) for d in consts}
            return [(c, names.get(c) or titlecase(lower_id(c, "TYPE_").upper())) for c in consts], chart
        # legacy: sTypeEffectivenessTable[attacker][defender] in UQ 4.12, and gTypeNames
        table = self.table("src/battle_util.c", "sTypeEffectivenessTable")
        names_raw = self.table("src/battle_main.c", "gTypeNames")
        names = {rev.get(self.c.eval(k)): v.string() for k, v in names_raw.items()}
        rows = table if isinstance(table, list) else [table[k] for k in sorted(table, key=self.c.eval)]
        n_types = len(rows)
        consts = [rev.get(i) for i in range(n_types)]
        keep = [c for c in consts if c and c not in ("TYPE_NONE", "TYPE_MYSTERY")]
        chart = {lower_id(a, "TYPE_"): {lower_id(d, "TYPE_"): _mult(self.c.eval(rows[self.c.values[a]][self.c.values[d]]) / 4096) for d in keep}
                 for a in keep}
        return [(c, titlecase((names.get(c) or lower_id(c, "TYPE_")).upper())) for c in keep], chart

    # -- items ------------------------------------------------------------------------------
    def items(self):
        """ITEM const -> {itemId, english, price, pocket, description_english, num}: World.items_json's shape."""
        if "items" in self._tu:
            return self._tu["items"]
        rev = self.c.reverse("ITEM_")
        strings = self.strings("src/item.c")
        out = OrderedDict()
        if self.flavor == "modern":
            for k, f in self.table("src/item.c", "gItemsInfo").items():
                num = self.c.eval(k)
                const = rev.get(num)
                if not const or not isinstance(f, dict):
                    continue
                d = f.get("description")
                desc = d.string() if isinstance(d, Expr) and d.string() else strings.get(d.ident() if isinstance(d, Expr) else None, "")
                pocket = self.name(f.get("pocket"), "POCKET_") or "POCKET_ITEMS"
                out[const] = {"itemId": const, "num": num, "english": (f.get("name").string() if isinstance(f.get("name"), Expr) else "") or "",
                              "price": self.num(f.get("price")), "pocket": pocket, "description_english": desc or "",
                              "importance": self.num(f.get("importance"))}
        else:
            for k, f in self.table("src/item.c", "gItems").items():
                num = self.c.eval(k)
                const = rev.get(num)
                if not const or not isinstance(f, dict):
                    continue
                d = f.get("description")
                pocket = self.name(f.get("pocket"), "POCKET_") or "POCKET_ITEMS"
                out[const] = {"itemId": const, "num": num, "english": (f.get("name").string() if isinstance(f.get("name"), Expr) else "") or "",
                              "price": self.num(f.get("price")), "pocket": pocket,
                              "description_english": strings.get(d.ident() if isinstance(d, Expr) else None, "") or "",
                              "importance": self.num(f.get("importance"))}
        # TM/HM items under every spelling the scripts use resolve to the machine's canonical constant
        for item, move, const in self.tmhm():
            if const in out:
                for alias in (f"ITEM_{item.upper()}", f"ITEM_{item[:2].upper()}_{(move or '').upper()}"):
                    if alias != const and alias in self.c.values and self.c.values[alias] == self.c.values[const]:
                        out.setdefault(alias, out[const])
        self._tu["items"] = out
        return out

    # -- starters ---------------------------------------------------------------------------
    def starters(self):
        """[species const] the player picks from, in menu order (every region's trio where the hack offers several)."""
        text = self.tu("src/starter_choose.c")
        rev = self.c.reverse("SPECIES_")
        out = []
        for name, body in cdata.all_tables(text, r"u16").items():
            if name.startswith("sStarterMon"):
                for e in cdata.parse_init(body):
                    s = rev.get(self.c.eval(e))
                    if s and s not in out:
                        out.append(s)
        return out

    # -- trainers -----------------------------------------------------------------------------
    def trainer_table(self):
        raw = self.table("src/data.c", "gTrainers")
        out = OrderedDict()
        for k, v in raw.items():
            n = self.c.eval(k)
            const = self.c.reverse("TRAINER_").get(n)
            if const and const != "TRAINER_NONE" and isinstance(v, dict):
                out[const] = v
        return out

    def trainer_classes(self):
        """class value -> display name."""
        if self.flavor == "modern":
            raw = self.table("src/battle_main.c", "gTrainerClasses")
            return {self.c.eval(k): (v[0].string() if isinstance(v, list) and v else v.get("name").string()) for k, v in raw.items()}
        raw = self.table("src/data.c", "gTrainerClassNames")
        return {self.c.eval(k): v.string() for k, v in raw.items()}

    def parties(self):
        """party symbol -> list of raw mon dicts."""
        text = self.tu("src/data.c")
        return {n: cdata.parse_init(t) for n, t in cdata.all_tables(text, r"struct TrainerMon\w*").items()}

    def spreads(self):
        """legacy: spread value -> {ivs[6], evs[6], nature const} (gSets: HP, Atk, Def, Spe, SpA, SpD)."""
        out = {}
        try:
            raw = self.table("src/pokemon.c", "gSets")
        except SystemExit:
            return out
        for k, v in raw.items():
            ivs = [self.num(x) for x in v.get("IVs") or []] + [0] * 6
            evs = [self.num(x) for x in v.get("EVs") or []] + [0] * 6
            out[self.c.eval(k)] = {"ivs": ivs[:6], "evs": evs[:6], "nature": self.name(v.get("nature"), "NATURE_")}
        return out

    # -- sprites -----------------------------------------------------------------------------
    def sprite_sources(self):
        """const -> (front png, palette, icon png, icon palette index)."""
        incbin = {}
        for src in ("src/pokemon.c", "src/data.c", "src/graphics.c", "src/pokemon_icon.c"):
            p = self.root / src
            if not p.exists():
                continue
            for m in re.finditer(r"\b(g\w+)\[\]\s*=\s*INCBIN_U\d+\(\s*\"([^\"]+)\"", self.tu(src)):
                incbin.setdefault(m.group(1), m.group(2))
        out = {}
        if self.flavor == "modern":
            for const, f in self.species_table().items():
                fp, pal, icon = (f.get(x).ident() if isinstance(f.get(x), Expr) else None for x in ("frontPic", "palette", "iconSprite"))
                if fp in incbin and pal in incbin and icon in incbin:
                    out[const] = (incbin[fp], incbin[pal], incbin[icon], self.num(f.get("iconPalIndex")))
            return out
        rev = self.c.reverse("SPECIES_")

        def by_species(src, name):
            res = {}
            for k, v in self.table(src, name).items():
                s = rev.get(self.c.eval(k))
                if s:
                    res[s] = v
            return res
        fronts = by_species("src/data.c", "gMonFrontPicTable")
        pals = by_species("src/data.c", "gMonPaletteTable")
        icons = by_species("src/pokemon_icon.c", "gMonIconTable")
        idx = by_species("src/pokemon_icon.c", "gMonIconPaletteIndices")
        for const in self.species_table():
            fr, pa, ic = fronts.get(const), pals.get(const), icons.get(const)
            fsym = (fr[0] if isinstance(fr, list) else (fr or {}).get("data")) if fr is not None else None
            psym = (pa[0] if isinstance(pa, list) else (pa or {}).get("data")) if pa is not None else None
            fsym = fsym.ident() if isinstance(fsym, Expr) else None
            psym = psym.ident() if isinstance(psym, Expr) else None
            isym = ic.ident() if isinstance(ic, Expr) else None
            if fsym in incbin and psym in incbin and isym in incbin:
                out[const] = (incbin[fsym], incbin[psym], incbin[isym], self.num(idx.get(const)))
        return out

    def write_sprites(self, consts, out_dir, ids):
        """Front (first 64x64 frame) and icon (first 32x32 frame) PNGs, 4-bit; returns {sid: {front, icon}}."""
        src = self.sprite_sources()
        pal_dir = self.root / "graphics/pokemon/icon_palettes"
        icon_pals = [read_jasc(pal_dir / f"pal{i}.pal") for i in range(6)]
        out = {}
        for const in consts:
            if const not in src:
                continue
            front, pal, icon, pidx = src[const]
            fpng = _png(self.root, front)
            ppal = _pal(self.root, pal)
            ipng = _png(self.root, icon)
            if not (fpng and ppal and ipng):
                continue
            sid = ids[const]
            w, h, px, _ = read_indexed(fpng)
            frame = [row[:64] + [0] * (64 - len(row[:64])) for row in px[:64]]
            frame += [[0] * 64] * (64 - len(frame))
            write_indexed(Path(out_dir) / "front" / f"{sid}.png", 64, 64, frame, read_jasc(ppal))
            iw, ih, ipx, _ = read_indexed(ipng)
            iframe = [row[:32] for row in ipx[:32]]
            write_indexed(Path(out_dir) / "icon" / f"{sid}.png", 32, 32, iframe, icon_pals[pidx if 0 <= pidx < 6 else 0])
            out[sid] = {"front": f"front/{sid}.png", "icon": f"icon/{sid}.png"}
        return out


def machine_order(item):
    """tm01 < tm02 < … < tm100 < hm01."""
    return item[0] == "h", int(item[2:])


def _png(root, rel):
    base = re.sub(r"\.(4bpp|8bpp)(\.lz|\.smol|\.fastSmol)?$", "", rel)
    p = Path(root) / f"{base}.png"
    return p if p.exists() else None


def _pal(root, rel):
    base = re.sub(r"\.gbapal(\.lz|\.smol)?$", "", rel)
    p = Path(root) / f"{base}.pal"
    return p if p.exists() else None


def _mult(x):
    for v in (0, 0.5, 1, 2):
        if abs(x - v) < 0.01:
            return int(v) if v in (0, 1, 2) else v
    return round(x, 3)
