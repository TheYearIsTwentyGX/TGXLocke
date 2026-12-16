"""Builds Pokémon Unbound (Expert) and its Difficult and Insane variants as overlays on FireRed.

Unbound replaces FireRed's region, so every place-keyed file is replaced; it keeps FireRed's
version group (natures, the Gen 3 sprite store, the overlay machinery). The build reads
(``tgxdata/unbound.py``):

- species, learnsets, TM and tutor compatibility, egg moves and evolutions from the Dynamic Pokémon
  Expansion's Unbound branch, with the expansion records the other hacks ship for names, sprites
  and Pokédex links (Unbound's own forms use their base form's sprite);
- moves (as the engine compiles them for Unbound: ``UNBOUND`` and ``FROSTBITE`` on, the Gen 6
  power nerfs off, as the Unbound Pokédex reads them), abilities, items, the type chart, the
  night and morning tables, swarms and raid dens from the Complete Fire Red Upgrade;
- the day and night wild tables from the Unbound Pokédex's ``encounters.json`` (read from the ROM);
- Borrius, its order, gates, gifts and bosses from ``unbound_curated.py``, and boss teams and
  level caps from the trainer documentation of each difficulty.

Expert is the base game (``unbound``); Difficult and Insane differ only in trainers and bosses.
"""

import json
import re
import shutil
from collections import Counter, OrderedDict, defaultdict

from . import overlay as O
from . import typechart
from . import unbound as U
from . import unbound_curated as C
from .decomp import designated_entries, preprocess, split_top, strip_c_comments, struct_fields
from .hack_build import _merge_diff, _same, diff_patch
from .radred_build import key, snake

GAME = "unbound"
VARIANTS = OrderedDict([("unbound", "bosses_expert"), ("unbound_difficult", "bosses_difficult"), ("unbound_insane", "bosses_insane")])
DIFFICULTY = {"unbound": "Expert", "unbound_difficult": "Difficult", "unbound_insane": "Insane"}
NZ_SUFFIX = {"unbound": "_exp", "unbound_difficult": "", "unbound_insane": None}
BASE = "firered"
EXPANSION = ("radical_red", "emerald_imperium", "run_and_bun", "inclement_emerald")  # resolved records: ids, names, sprites
PATCHABLE = ["species", "learnsets", "tutors", "locations", "encounters", "special_encounters", "items", "item_locations",
             "trainers", "bosses"]
SHARED = ["types", "moves", "abilities", "machines", "sets"]
DEFINES = {"UNBOUND", "FROSTBITE", "DYNAMAX_FEATURE", "GEN_7_POWER_NERFS", "TIME_ENABLED", "EXPAND_LEARNSETS"}
SLOT_RATES = {
    12: [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
    5: [60, 30, 5, 4, 1],
}
FISH = [("old_rod", 0, 2, [70, 30]), ("good_rod", 2, 5, [60, 20, 20]), ("super_rod", 5, 10, [40, 40, 15, 4, 1])]
METHOD_GATE = {"surf": ["field_move:surf"], "rock_smash": ["field_move:rock_smash"], "old_rod": ["item:old_rod"],
               "good_rod": ["item:good_rod"], "super_rod": ["item:super_rod"], "land": [], "raid": []}
STAT_FIELDS = [("hp", "baseHP"), ("atk", "baseAttack"), ("def", "baseDefense"), ("spa", "baseSpAttack"),
               ("spd", "baseSpDefense"), ("spe", "baseSpeed")]
EV_FIELDS = [("hp", "evYield_HP"), ("atk", "evYield_Attack"), ("def", "evYield_Defense"), ("spa", "evYield_SpAttack"),
             ("spd", "evYield_SpDefense"), ("spe", "evYield_Speed")]
# Forms that only exist in battle, or never as a Pokémon you meet: left out (a reference to one is its base form).
BATTLE_ONLY = re.compile(r"_(MEGA(_[XYZ])?|GIGA|PRIMAL|BLADE|SUN|NOICE|HANGRY|GULPING|GORGING|BUSTED|ULTRA|COMPLETE|CELL|CORE|"
                         r"ETERNAMAX|CROWNED|ZEN|S|ORIGIN_DIALGA)$|^(DARMANITANZEN|ASHGRENINJA|SHADOW_WARRIOR|EGG|MANAPHY_EGG|"
                         r"MISSINGNO|FARFETCHED|NONE|WISHIWASHI_S)$")
SUFFIX = {"_A": "_alola", "_G": "_galar", "_H": "_hisui"}
SPECIES_ALIASES = {
    "ORICORIO_Y": "oricorio_pom_pom", "ORICORIO_P": "oricorio_pau", "ORICORIO_S": "oricorio_sensu", "LYCANROC_N": "lycanroc_midnight",
    "URSHIFU_SINGLE": "urshifu", "URSHIFU_RAPID": "urshifu_rapid_strike", "BASCULIN_RED": "basculin", "BASCULIN_BLUE": "basculin_blue_striped",
    "BASCULIN_H": "basculin_white_striped", "BASCULEGION_M": "basculegion", "MINIOR_SHIELD": "minior",
    **{f"MINIOR_{c}": None for c in ("RED", "BLUE", "ORANGE", "YELLOW", "INDIGO", "GREEN", "VIOLET")},  # its core: in battle only "DARMANITAN_G": "darmanitan_galar",
    "FLOETTE_ETERNAL": "floette_eternal", "PUMPKABOO_XL": "pumpkaboo_super", "PUMPKABOO_L": "pumpkaboo_large",
    "PUMPKABOO_M": "pumpkaboo", "GOURGEIST_XL": "gourgeist_super", "GOURGEIST_L": "gourgeist_large", "GOURGEIST_M": "gourgeist",
    "PUMPKABOO": "pumpkaboo_small", "GOURGEIST": "gourgeist_small", "ARCEUS_FIGHT": "arceus_fighting", "SILVALLY_FIGHT": "silvally_fighting",
}
# Forms the expansion data gives their own (and odd) stats, gender or abilities, but that are the same Pokémon in
# play: one entry with their base form.
COSMETIC = {"UNFEZANT_F": "unfezant", "FRILLISH_F": "frillish", "JELLICENT_F": "jellicent", "PICHU_SPIKY": "pichu",
            "PIKACHU_COSPLAY": "pikachu", **{f"ALCREMIE_{x}": "alcremie" for x in ("STRAWBERRY", "BERRY", "CLOVER", "FLOWER", "LOVE",
                                                                                     "RIBBON", "STAR")}}
NEW_FORM_NAMES = {"_alola": "Alolan", "_galar": "Galarian", "_hisui": "Hisuian"}
GROWTH = {"GROWTH_MEDIUM_FAST": "medium_fast", "GROWTH_ERRATIC": "erratic", "GROWTH_FLUCTUATING": "fluctuating",
          "GROWTH_MEDIUM_SLOW": "medium_slow", "GROWTH_FAST": "fast", "GROWTH_SLOW": "slow"}
EGG = {"HUMAN_LIKE": "human_like", "WATER_1": "water1", "WATER_2": "water2", "WATER_3": "water3", "NO_EGGS_DISCOVERED": "undiscovered",
       "UNDISCOVERED": "undiscovered"}
SPLITS = {"SPLIT_PHYSICAL": "physical", "SPLIT_SPECIAL": "special", "SPLIT_STATUS": "status"}


def ints(s):
    s = s.strip()
    m = re.fullmatch(r"\(?\s*(-?(?:0x[0-9A-Fa-f]+|\d+))\s*\)?", s)
    return int(m.group(1), 0) if m else None


def defines(text, prefix):
    """{CONST (without prefix): value} for `#define PREFIXX value` with a numeric value."""
    out = OrderedDict()
    for m in re.finditer(r"^#define\s+%s(\w+)\s+(0x[0-9A-Fa-f]+|\d+)\b" % prefix, text, re.M):
        out[m.group(1)] = int(m.group(2), 0)
    return out


def string_table(text):
    """{label: text} from a .string file (`#org @LABEL` then the text)."""
    out, label, body = OrderedDict(), None, []

    def flush():
        if label:
            b = re.sub(r"\\[nlp]", " ", "\n".join(body))
            out[label] = re.sub(r"\s+", " ", b).strip()

    for line in text.splitlines():
        m = re.match(r"#org @(\w+)", line.strip())
        if m:
            flush()
            label, body = m.group(1), []
        elif label and not re.match(r"(MAX_LENGTH|FILL_FF)=", line):
            body.append(line)
    flush()
    return out


def camel_words(s):
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", s).replace(" Of ", " of ")


class Build:
    def __init__(self, B, offline=True):
        self.B = B
        self.offline = offline
        self.lock = U.lock()
        res = O.Resolver(B.OUT)
        r = res.resolve(BASE)
        self.base_game = r.game
        self.base = {k: res.file(r, k) for k in PATCHABLE + SHARED}
        self.exp = defaultdict(list)
        for g in EXPANSION:
            rg = res.resolve(g)
            for k in ("species", "moves", "abilities", "items", "types"):
                self.exp[k].append(res.file(rg, k))
        self.files = {}
        self.warnings = []
        self.t = lambda key_, path: U.text(key_, path, offline)

    def doc(self, logical, body, game=GAME):
        base = self.base[logical]
        h = OrderedDict((k, base[k]) for k in ("schema_version", "kind") if k in base)
        h["schema_version"] = 2
        if "game" in base:
            h["game"] = game
        h.update(body)
        self.files[logical] = h
        return h

    def exp_records(self, kind):
        """The expansion records by id; where the hacks disagree on a name, the longest (some cut names short)."""
        out = OrderedDict()
        for f in self.exp[kind]:
            for x in f[kind]:
                have = out.get(x["id"])
                if have is None:
                    out[x["id"]] = x
                elif kind != "species" and len(x["name"]) > len(have["name"]):
                    out[x["id"]] = OrderedDict(have, name=x["name"])
        return out

    @staticmethod
    def name_index(recs):
        idx = {}
        for r in recs.values():
            idx.setdefault(key(r["id"]), r["id"])
        for r in recs.values():
            idx.setdefault(key(r["name"]), r["id"])
        return idx

    # ------------------------------------------------------------------ types

    def build_types(self):
        exp = self.exp["types"][0]
        order = [t["id"] for t in exp["types"]]
        g6 = typechart.chart("gen6_plus")
        # the engine's chart: only the entries that differ from x1
        txt = preprocess(strip_c_comments(self.t("cfru", "src/Tables/type_tables.h")), DEFINES)
        mul = {"TYPE_MUL_NOT_EFFECTIVE": 0.5, "TYPE_MUL_NO_EFFECT": 0.0, "TYPE_MUL_SUPER_EFFECTIVE": 2.0, "TYPE_MUL_NORMAL": 1.0}
        engine = {}
        for atk, body in designated_entries(txt, r"gTypeEffectiveness"):
            a = atk[5:].lower()
            for d, v in designated_entries(body):
                engine[(a, d[5:].lower())] = mul[v.strip()]
        for a in order:
            for d in order:
                got = engine.get((a, d), 1.0)
                if got != g6[a][d]:
                    raise SystemExit(f"type chart: the engine has {a} -> {d} x{got}, Gen 6 has x{g6[a][d]}")
        dex = json.loads(self.t("dex", "src/typeChart.json"))
        for a, row in dex.items():
            for d, v in row.items():
                a_, d_ = a[5:].lower(), d[5:].lower()
                if a_ in g6 and d_ in g6[a_] and float(v) != g6[a_][d_]:
                    raise SystemExit(f"type chart: the Unbound dex has {a_} -> {d_} x{v}, Gen 6 has x{g6[a_][d_]}")
        body = OrderedDict((k, v) for k, v in exp.items() if k not in ("schema_version", "kind", "game"))
        body["chart"] = OrderedDict((a, OrderedDict((d, float(g6[a][d])) for d in order)) for a in order)
        self.doc("types", body)
        self.type_ids = set(order)

    def ty(self, const):
        t = const.strip()[5:].lower()
        if t not in self.type_ids:
            raise SystemExit(f"unknown type {const}")
        return t

    # ------------------------------------------------------------------ moves

    def build_moves(self):
        consts = defines(self.t("cfru", "include/constants/moves.h"), "MOVE_")
        first_z = consts["BREAKNECK_BLITZ_P"]
        self.move_const = {c: v for c, v in consts.items() if 0 < v < first_z and c != "NAME_LENGTH"}
        battle = dict(designated_entries(preprocess(strip_c_comments(self.t("cfru", "src/Tables/battle_moves.c")), DEFINES),
                                         r"gBattleMoves\[\]"))
        # the name table is in move order (its labels do not always match the constants: STEELYHIT is Metal Bash)
        names = [v for k, v in string_table(self.t("cfru", "strings/attack_name_table.string")).items() if k.startswith("NAME_")]
        if names[consts["POUND"]] != "Pound" or names[consts["LEECHFANG"]] != "Leech Fang":
            raise SystemExit("moves: the name table is not in move order")
        descs = {key(k[len("DESC_"):]): v for k, v in
                 string_table(preprocess(self.t("cfru", "strings/attack_descriptions.string"), DEFINES)).items()}
        exp = self.exp_records("moves")
        idx = self.name_index(exp)
        out, self.move_id = [], {}
        seen = {}
        for c, num in sorted(self.move_const.items(), key=lambda kv: kv[1]):
            if num in seen:
                self.move_id[c] = seen[num]
                continue
            f = struct_fields(battle.get(f"MOVE_{c}", ""))
            if not f:
                raise SystemExit(f"moves: no battle data for MOVE_{c}")
            mid = {"VICEGRIP": "vise_grip"}.get(c) or idx.get(key(c))
            e = exp.get(mid) if mid else None
            name = e["name"] if e else names[num]
            if e is None:
                mid = snake(name)
            self.move_id[c] = mid
            seen[num] = mid
            pr = ints(f.get("priority", "0")) or 0
            typ = e["type"] if f["type"].strip() == "TYPE_MYSTERY" and e else "normal" if f["type"].strip() == "TYPE_MYSTERY" else self.ty(f["type"])
            rec = OrderedDict(id=mid, num=num, name=name, type=typ, category=SPLITS[f["split"].strip()],
                              power=ints(f.get("power", "0")) or 0, accuracy=ints(f.get("accuracy", "0")) or 0,
                              pp=ints(f.get("pp", "0")) or 0, priority=pr - 256 if pr > 127 else pr)
            rec["target"] = e["target"] if e else "selected"
            if e and e.get("effect"):
                rec["effect"] = e["effect"]
            rec["effect_chance"] = ints(f.get("secondaryEffectChance", "0")) or 0
            rec["flags"] = e.get("flags", []) if e else (["makes_contact"] if "FLAG_MAKES_CONTACT" in f.get("flags", "") else [])
            rec["description"] = descs.get(key(c)) or (e or {}).get("description", "")
            if e is None:
                rec["notes"] = "One of Unbound's own moves."
            out.append(rec)
        dupes = [k for k, v in Counter(r["id"] for r in out).items() if v > 1]
        if dupes:
            raise SystemExit(f"moves: two engine moves map to one id: {dupes}")
        self.moves = out
        self.move_rec = {m["id"]: m for m in out}
        body = OrderedDict((k, v) for k, v in self.base["moves"].items() if k not in ("schema_version", "kind", "game", "moves"))
        body["moves"] = out
        self.doc("moves", body)

    def mv(self, const):
        c = const.strip()
        c = c[len("MOVE_"):] if c.startswith("MOVE_") else c
        if c in ("NONE", "0"):
            return None
        m = self.move_id.get(c)
        if m is None:
            raise SystemExit(f"unknown move {const}")
        return m

    # ------------------------------------------------------------------ abilities

    def build_abilities(self):
        consts = defines(self.t("cfru", "include/constants/abilities.h"), "ABILITY_")
        names = {key(k[len("NAME_"):]): v for k, v in string_table(self.t("cfru", "strings/ability_name_table.string")).items()}
        descs = {key(k[len("DESC_"):]): v for k, v in
                 string_table(preprocess(self.t("cfru", "strings/ability_descriptions.string"), DEFINES)).items()}
        exp = self.exp_records("abilities")
        idx = self.name_index(exp)
        out, self.ability_id, seen = [], {}, {}
        for c, num in sorted(consts.items(), key=lambda kv: kv[1]):
            if num == 0 or c in ("UNUSED",):
                continue
            if num in seen:
                self.ability_id[c] = seen[num]
                continue
            aid = idx.get(key(c))
            e = exp.get(aid) if aid else None
            name = e["name"] if e else names.get(key(c)) or c.title()
            if e is None:
                aid = snake(name)
                if aid in self.ability_id.values():
                    aid = snake(c)
            self.ability_id[c] = aid
            seen[num] = aid
            rec = OrderedDict(id=aid, num=num, name=name, description=descs.get(key(c)) or (e or {}).get("description", ""))
            if e is None:
                rec["notes"] = "One of Unbound's own abilities."
            out.append(rec)
        # Per-species names of one ability (CFRU's GetAbilityNameOverride, as the Unbound dex lists them)
        alias_names = {key(n): camel_words(n) for n in re.findall(r"gText_AbilityName_(\w+)\[\]", self.t("cfru", "src/ability_util.c"))}
        self.ability_alias = {}  # (species const, base ability const) -> alias id
        dup = json.loads(self.t("dex", "src/abilities/duplicate_abilities.json"))
        by_id = {r["id"]: r for r in out}
        for base, aliases in dup.items():
            base_c = base[len("ABILITY_"):]
            if base_c not in self.ability_id:
                raise SystemExit(f"duplicate abilities: unknown {base}")
            for alias, species in aliases.items():
                ac = {"BELOW": "BELLOW"}.get(alias[len("ABILITY_"):], alias[len("ABILITY_"):])  # the dex's typo; the engine says Bellow
                aid = idx.get(key(ac))
                e = exp.get(aid) if aid else None
                name = e["name"] if e else alias_names.get(key(ac))
                if not name:
                    raise SystemExit(f"duplicate abilities: no name for {alias}")
                if e is None:
                    aid = snake(name)
                if aid not in by_id:
                    b = by_id[self.ability_id[base_c]]
                    rec = OrderedDict(id=aid, num=b["num"], name=name,
                                      description=f"{b['description']} The same ability as {b['name']} in Unbound.")
                    if e and e.get("description"):
                        rec["description"] = f"{e['description']} (In Unbound it works exactly like {b['name']}.)"
                    out.append(rec)
                    by_id[aid] = rec
                for s in species:
                    self.ability_alias[(s[len("SPECIES_"):], base_c)] = aid
        self.abilities = out
        body = OrderedDict((k, v) for k, v in self.base["abilities"].items() if k not in ("schema_version", "kind", "game", "abilities"))
        body["abilities"] = out
        self.doc("abilities", body)

    def ab(self, const, species=None):
        c = const.strip()[len("ABILITY_"):]
        if c == "NONE":
            return None
        if species and (species, c) in self.ability_alias:
            return self.ability_alias[(species, c)]
        a = self.ability_id.get(c)
        if a is None:
            raise SystemExit(f"unknown ability {const}")
        return a

    # ------------------------------------------------------------------ machines

    def build_machines(self):
        txt = strip_c_comments(self.t("dpe", "src/TM_Tutor_Tables.c"))
        m = re.search(r"gTMHMMoves\[[^\]]*\]\s*=\s*\{(.*?)\};", txt, re.S)
        tms = [x for x in split_top(m.group(1)) if x]
        m = re.search(r"gMoveTutorMoves\[[^\]]*\]\s*=\s*\{(.*?)\};", txt, re.S)
        self.tutor_moves = [self.mv(x) for x in split_top(m.group(1)) if x]
        if len(tms) != 128:
            raise SystemExit(f"machines: {len(tms)} TMs and HMs, expected 128")
        out, self.tm_item = [], {}
        for i, c in enumerate(tms):
            kind, num = ("tm", i + 1) if i < 120 else ("hm", i - 119)
            item = f"hm{num:02d}" if kind == "hm" else (f"tm{num:02d}" if num < 100 else f"tm{num}")
            out.append(OrderedDict(item=item, kind=kind, number=num, move=self.mv(c)))
            self.tm_item[i + 1] = item
        self.machines = out
        body = OrderedDict((k, v) for k, v in self.base["machines"].items() if k not in ("schema_version", "kind", "game", "machines"))
        body["machines"] = out
        self.doc("machines", body)

    # ------------------------------------------------------------------ items

    def build_items(self):
        txt = self.t("cfru", "include/constants/items.h")
        consts = defines(txt, "ITEM_")
        for body in re.findall(r"enum\s*\{(.*?)\};", strip_c_comments(txt), re.S):  # the Z-Crystals
            n = None
            for part in split_top(body):
                m = re.fullmatch(r"ITEM_(\w+)(?:\s*=\s*(0x[0-9A-Fa-f]+|\d+))?", part.strip())
                if m:
                    n = int(m.group(2), 0) if m.group(2) else n + 1
                    consts[m.group(1)] = n
        exp = self.exp_records("items")
        idx = self.name_index(exp)
        out, self.item_id, have = [], {}, set()
        alias = {"HEALTH_WING": "health_feather", "MUSCLE_WING": "muscle_feather", "RESIST_WING": "resist_feather",
                 "GENIUS_WING": "genius_feather", "CLEVER_WING": "clever_feather", "SWIFT_WING": "swift_feather",
                 "PRETTY_WING": "pretty_feather"}
        for c, num in sorted(consts.items(), key=lambda kv: kv[1]):
            if num == 0 or re.fullmatch(r"[0-9A-F]{3}", c) or c in ("N_A", "ENIGMA_BERRY_OLD") or c.startswith(("TM", "HM")):
                continue
            iid = alias.get(c) or idx.get(key(c))
            e = exp.get(iid) if iid else None
            if e is None:
                iid = c.lower()
            self.item_id.setdefault(c, iid)
            if iid in have:
                continue
            have.add(iid)
            if e:
                rec = OrderedDict(e)
                rec["num"] = num
                rec.pop("machine", None)
            else:
                rec = OrderedDict(id=iid, num=num, name=c.replace("_", " ").title().replace("Poke ", "Poké "), price=0,
                                  pocket="items", key_item=False, description="")
            out.append(rec)
        for m in self.machines:
            e = exp.get(m["item"])
            rec = OrderedDict(e) if e else OrderedDict(id=m["item"], name=m["item"].upper(), price=0, pocket="tm_case", key_item=False)
            rec["name"] = m["item"].upper() if m["number"] < 100 or m["kind"] == "hm" else f"TM{m['number']}"
            rec["machine"] = OrderedDict(kind=m["kind"], number=m["number"], move=m["move"])
            rec["description"] = self.move_rec[m["move"]]["description"]
            out.append(rec)
            have.add(m["item"])
        for iid in ("old_rod", "good_rod", "super_rod"):
            if iid not in have:
                raise SystemExit(f"items: no record for {iid}")
        self.items = out
        self.item_ids = have
        self.item_by_name = {key(r["name"]): r["id"] for r in out}
        self.doc("items", OrderedDict(items=out))

    def it(self, const):
        c = const.strip()
        c = c[len("ITEM_"):] if c.startswith("ITEM_") else c
        if c in ("NONE", "0"):
            return None
        i = self.item_id.get(c)
        if i is None:
            raise SystemExit(f"unknown item {const}")
        return i

    # ------------------------------------------------------------------ species

    def build_species(self):
        self.species_const = defines(self.t("dpe", "include/species.h"), "SPECIES_")
        base = dict(designated_entries(preprocess(strip_c_comments(self.t("dpe", "src/Base_Stats.c")), DEFINES)))
        self.stats = {k[len("SPECIES_"):]: struct_fields(v) for k, v in base.items() if k.startswith("SPECIES_")}
        names = string_table(self.t("dpe", "strings/Pokemon_Name_Table.string"))
        names = {k[len("NAME_"):]: v for k, v in names.items()}
        natdex = {m.group(1): int(m.group(2)) for m in re.finditer(r"#define NATIONAL_DEX_(\w+)\s+(\d+)", self.t("dpe", "include/pokedex.h"))}
        self.natdex = {m.group(1): natdex.get(m.group(2), 0) for m in
                       re.finditer(r"\[SPECIES_(\w+)\s*-\s*1\]\s*=\s*NATIONAL_DEX_(\w+)", self.t("dpe", "src/Species_To_Pokdex_Table.c"))}
        exp = self.exp_records("species")
        self.exp_species = exp
        evo_txt = preprocess(strip_c_comments(self.t("dpe", "src/Evolution Table.c")), DEFINES)
        self.evo_raw = {k[len("SPECIES_"):]: v for k, v in designated_entries(evo_txt, r"gEvolutionTable") if k.startswith("SPECIES_")}

        # ids: the expansion's where it has the form; cosmetic forms (the same stats, types and abilities as their base)
        # are one entry with their base; in-battle forms are left out.
        self.sid, self.fallback = {}, {}
        consts = [c for c, v in sorted(self.species_const.items(), key=lambda kv: kv[1]) if c in self.stats]
        bases = {}
        for c in consts:
            if c in COSMETIC and c != "ALCREMIE_STRAWBERRY":
                bases[c] = COSMETIC[c].upper() if COSMETIC[c].upper() in self.stats else "ALCREMIE_STRAWBERRY"
                continue
            if c == "ALCREMIE_STRAWBERRY":
                self.sid[c] = "alcremie"
                continue
            if c in SPECIES_ALIASES:
                self.sid[c] = SPECIES_ALIASES[c]
                if self.sid[c] is None:
                    self.fallback[c] = "minior"
                continue
            if BATTLE_ONLY.search(c):
                self.sid[c] = None
                continue
            n = c.lower()
            for suf, rep in SUFFIX.items():
                if c.endswith(suf) and not c.startswith("UNOWN_"):  # Unown G and H are letters
                    n = c[: -len(suf)].lower() + rep
            parts = c.split("_")
            base_c = next(("_".join(parts[:k]) for k in range(len(parts) - 1, 0, -1) if "_".join(parts[:k]) in self.stats), None)
            if base_c and self.same_mon(c, base_c) and not (c.endswith(tuple(SUFFIX)) and not c.startswith("UNOWN_")):
                bases[c] = base_c
                continue
            self.sid[c] = n
        for c, b in bases.items():
            self.sid[c] = self.sid.get(b) or b.lower()
        for c in consts:
            if self.sid.get(c) is None and c not in self.fallback:
                parts = c.split("_")
                while parts and not self.sid.get("_".join(parts)):
                    parts.pop()
                self.fallback[c] = self.sid["_".join(parts)] if parts else None
        out, emitted = [], {}
        self.const_of = {}
        for c in consts:
            sid = self.sid.get(c)
            if not sid:
                continue
            if sid in emitted:
                have = {e["to"] for e in emitted[sid]["evolutions"]}
                emitted[sid]["evolutions"] += [e for e in self.evolutions(c) if e["to"] not in have]
                continue
            f = self.stats[c]
            e = exp.get(sid)
            base_id = re.sub(r"_(alola|galar|hisui)$", "", sid)
            art = e or exp.get(base_id)
            rec = OrderedDict(id=sid, dex=self.natdex.get(c) or (art["dex"] if art else 0))
            if e:
                rec["name"] = e["name"]
            else:
                form = next((v for k, v in NEW_FORM_NAMES.items() if sid.endswith(k)), None)
                bn = art["name"] if art else names.get(c, c.title())
                rec["name"] = f"{bn} ({form})" if form else bn
            t1, t2 = self.ty(f["type1"]), self.ty(f["type2"])
            rec["types"] = [t1] if t1 == t2 else [t1, t2]
            rec["base_stats"] = OrderedDict((k, int(f[v])) for k, v in STAT_FIELDS)
            abil = [self.ab(f.get(k, "ABILITY_NONE"), c) for k in ("ability1", "ability2", "hiddenAbility")]
            rec["abilities"] = [a for j, a in enumerate(abil) if a and a not in abil[:j]]
            rec["growth_rate"] = GROWTH[f["growthRate"].strip()]
            rec["catch_rate"] = int(f["catchRate"])
            rec["base_exp"] = int(f["expYield"])
            rec["ev_yield"] = OrderedDict((k, int(f[v])) for k, v in EV_FIELDS if int(f.get(v, "0")))
            g = f["genderRatio"].strip()
            m = re.fullmatch(r"PERCENT_FEMALE\(([\d.]+)\)", g)
            if m:
                pct = float(m.group(1))
                rec["female_percent"] = pct
                rec["gender_ratio_byte"] = min(254, int(pct * 255 / 100))
            else:
                byte = {"MON_MALE": 0, "MON_FEMALE": 254, "MON_GENDERLESS": 255}[g]
                rec["female_percent"] = {0: 0.0, 254: 100.0, 255: None}[byte]
                rec["gender_ratio_byte"] = byte
            eggs = [f[k].strip()[len("EGG_GROUP_"):] for k in ("eggGroup1", "eggGroup2")]
            rec["egg_groups"] = list(OrderedDict.fromkeys(EGG.get(x, x.lower()) for x in eggs))
            rec["egg_cycles"] = int(f["eggCycles"])
            rec["base_friendship"] = int(f["friendship"])
            rec["safari_flee_rate"] = int(f.get("safariZoneFleeRate", "0"))
            common, rare = self.it(f.get("item1", "ITEM_NONE")), self.it(f.get("item2", "ITEM_NONE"))
            rec["held_items"] = OrderedDict((k, v) for k, v in (("common", common), ("rare", rare)) if v)
            rec["evolutions"] = self.evolutions(c)
            rec["evolves_from"] = None
            rec["family"] = None
            rec["version_exclusive"] = None
            rec["obtainable"] = True
            rec["pokemondb_url"] = art.get("pokemondb_url") if art else None
            rec["sprites"] = art["sprites"] if art and art.get("sprites") else {}
            if not e and art:
                rec["notes"] = f"One of Unbound's own forms; shown with {art['name']}'s sprite."
            out.append(rec)
            emitted[sid] = rec
            self.const_of[sid] = c
        missing_art = [s["id"] for s in out if not s["sprites"]]
        if missing_art:
            self.warnings.append(f"species with no sprite: {missing_art}")
        by_id = {s["id"]: s for s in out}
        for s in out:
            s["evolutions"] = [ev for ev in s["evolutions"] if ev["to"] in by_id and ev["to"] != s["id"]]
            for ev in s["evolutions"]:
                if by_id[ev["to"]]["evolves_from"] is None:
                    by_id[ev["to"]]["evolves_from"] = s["id"]
        for s in out:
            root, seen = s, set()
            while root["evolves_from"] and root["evolves_from"] not in seen:
                seen.add(root["id"])
                root = by_id[root["evolves_from"]]
            s["family"] = root["id"]
        self.species = out
        self.sp_rec = by_id

    def same_mon(self, a, b):
        fa, fb = self.stats[a], self.stats[b]
        ks = [v for _, v in STAT_FIELDS] + ["type1", "type2", "ability1", "ability2"]  # Unown's letters lack its hidden ability
        return all(fa.get(k, "").strip() == fb.get(k, "").strip() for k in ks)

    def sp(self, const):
        c = const.strip()
        c = c[len("SPECIES_"):] if c.startswith("SPECIES_") else c
        if c in ("NONE", "0"):
            return None
        if c in self.sid:
            return self.sid[c] or self.fallback.get(c)
        raise SystemExit(f"unknown species {const}")

    def evolutions(self, c):
        out = []
        for ev in split_top(self.evo_raw.get(c, "").strip()):
            parts = [p.strip() for p in split_top(ev.strip()[1:-1])]
            if len(parts) < 3:
                continue
            method, param, target = parts[0], parts[1], parts[2]
            extra = parts[3] if len(parts) > 3 else "0"
            if method in ("EVO_MEGA", "EVO_GIGANTAMAX"):
                continue
            to = self.sp(target)
            if not to:
                continue
            e = OrderedDict(to=to)
            lvl = lambda: int(param, 0)  # noqa: E731
            if method in ("EVO_FRIENDSHIP", "EVO_FRIENDSHIP_DAY", "EVO_FRIENDSHIP_NIGHT"):
                e["method"] = "friendship"
                if method != "EVO_FRIENDSHIP":
                    e["condition"] = "day" if method.endswith("DAY") else "night"
            elif method == "EVO_MOVE_TYPE":
                e["method"] = "friendship"
                e["condition"] = f"knows_type_{self.ty(param)}"
            elif method in ("EVO_ITEM", "EVO_ITEM_NIGHT", "EVO_ITEM_LOCATION", "EVO_ITEM_HOLD_ITEM"):
                e["method"] = "item"
                e["item"] = self.it(param)
                cond = {"EVO_ITEM_NIGHT": "night", "EVO_ITEM_LOCATION": "standing_in_shallow_water"}.get(method)
                if method == "EVO_ITEM_HOLD_ITEM":
                    cond = f"holding_{self.it(extra)}"
                if cond:
                    e["condition"] = cond
            elif method == "EVO_TRADE":
                e["method"] = "trade"
            elif method == "EVO_TRADE_ITEM":
                e["method"] = "trade_item"
                e["item"] = self.it(param)
            elif method == "EVO_BEAUTY":
                e["method"] = "beauty"
            elif method in ("EVO_HOLD_ITEM_DAY", "EVO_HOLD_ITEM_NIGHT"):
                e["method"] = "level"
                e["item"] = self.it(param)
                e["condition"] = "day" if method.endswith("DAY") else "night"
            else:
                e["method"] = "level"
                cond = None
                if method == "EVO_MAP":
                    cond = f"at_{C.MAPSEC_PLACE[param[len('MAPSEC_'):]]}"
                elif method == "EVO_MOVE" or method in ("EVO_MOVE_MALE", "EVO_MOVE_FEMALE"):
                    cond = f"knows_{self.mv(param)}"
                elif method == "EVO_OTHER_PARTY_MON":
                    cond = f"party_{self.sp(param)}"
                elif method == "EVO_CRITICAL_HIT":
                    cond = "three_critical_hits_in_one_battle"
                else:
                    e["level"] = lvl()
                    cond = {"EVO_LEVEL_ATK_GT_DEF": "atk_gt_def", "EVO_LEVEL_ATK_EQ_DEF": "atk_eq_def",
                            "EVO_LEVEL_ATK_LT_DEF": "atk_lt_def", "EVO_LEVEL_SILCOON": "personality_silcoon",
                            "EVO_LEVEL_CASCOON": "personality_cascoon", "EVO_LEVEL_SHEDINJA": "shedinja_spare_slot_and_ball",
                            "EVO_RAINY_FOGGY_OW": "rain", "EVO_MALE_LEVEL": "male", "EVO_FEMALE_LEVEL": "female",
                            "EVO_LEVEL_NIGHT": "night", "EVO_LEVEL_DAY": "day", "EVO_NATURE_HIGH": "nature_amped",
                            "EVO_NATURE_LOW": "nature_low_key", "EVO_LEVEL_SPECIFIC_TIME_RANGE": "dusk"}.get(method)
                    if method == "EVO_TYPE_IN_PARTY":
                        cond = "dark_type_in_party" if self.ty(extra) == "dark" else f"type_in_party_{self.ty(extra)}"
                    if method == "EVO_LEVEL_HOLD_ITEM":
                        e["item"] = self.it(extra)
                    if cond is None and method not in ("EVO_LEVEL", "EVO_LEVEL_NINJASK", "EVO_LEVEL_HOLD_ITEM", "EVO_TYPE_IN_PARTY"):
                        raise SystemExit(f"{c}: unknown evolution method {method}")
                if cond:
                    e["condition"] = cond
            out.append(e)
        return out

    # ------------------------------------------------------------------ learnsets

    def build_learnsets(self):
        txt = preprocess(strip_c_comments(self.t("dpe", "src/Learnsets.c")), DEFINES)
        arrays = {}
        for m in re.finditer(r"struct LevelUpMove (\w+)\[\]\s*=\s*\{(.*?)\};", txt, re.S):
            arrays[m.group(1)] = [(int(a), b) for a, b in re.findall(r"LEVEL_UP_MOVE\(\s*(\d+)\s*,\s*(MOVE_\w+)\s*\)", m.group(2))]
        table = {k[len("SPECIES_"):]: v.strip() for k, v in designated_entries(txt, r"gLevelUpLearnsets\[") if k.startswith("SPECIES_")}
        eggs = {}
        etxt = strip_c_comments(self.t("dpe", "src/Egg_Moves.c"))
        for m in re.finditer(r"egg_moves\(\s*(\w+)\s*,(.*?)\)", etxt, re.S):
            eggs[m.group(1)] = [x.strip() for x in m.group(2).split(",") if x.strip()]
        tms = U.compat_lists("tm_compatibility", self.offline)
        tutors = U.compat_lists("tutor_compatibility", self.offline)
        tm_of = defaultdict(list)
        for num, (name, sps) in sorted(tms.items()):
            if num not in self.tm_item:
                raise SystemExit(f"TM compatibility: no machine {num}")
            mv = self.move_rec[self.machines[num - 1]["move"]]
            if key(mv["name"]) != key(name) and key(mv["id"]) != key(name):
                self.warnings.append(f"TM compatibility file {num} is {name!r}, the machine teaches {mv['name']}")
            for s in sps:
                tm_of[s[len("SPECIES_"):]].append(self.tm_item[num])
        tut_of = defaultdict(list)
        for num, (name, sps) in sorted(tutors.items()):
            mv = self.tutor_moves[num - 1]
            if key(self.move_rec[mv]["name"]) != key(name) and key(mv) != key(name):
                self.warnings.append(f"tutor compatibility file {num} is {name!r}, the tutor table has {mv}")
            for s in sps:
                tut_of[s[len("SPECIES_"):]].append(mv)
        known = set(self.const_of.values()) | set(table)
        stray = sorted(c for c in set(tm_of) | set(tut_of) if c not in known)
        if stray:
            raise SystemExit(f"TM or tutor compatibility names unknown species: {stray[:10]}")
        out = OrderedDict()
        for s in self.species:
            c = self.const_of[s["id"]]
            ls = OrderedDict()
            ls["level_up"] = [[lv, self.mv(m)] for lv, m in arrays.get(table.get(c, ""), []) if self.mv(m)]
            ls["machines"] = list(OrderedDict.fromkeys(tm_of.get(c, [])))
            ls["tutor"] = list(OrderedDict.fromkeys(tut_of.get(c, [])))
            ls["egg"] = list(OrderedDict.fromkeys(self.mv(m) for m in eggs.get(c, []) if self.mv(m)))
            if not ls["level_up"]:
                self.warnings.append(f"{s['id']}: no level-up learnset")
            out[s["id"]] = ls
        self.learnsets = out
        self.doc("learnsets", OrderedDict(learnsets=out))

    # ------------------------------------------------------------------ places

    def build_locations(self):
        self.enc = U.encounters(self.offline)
        by_name = {e["mapName"]: e for e in self.enc if e["mapName"] != "Unknown"}
        by_num = {(e["mapGroup"], e["mapNum"]): e for e in self.enc}
        locs, self.map_area = [], {}
        used = set()
        for pid, name, kind, gate, maps in C.PLACES:
            areas = []
            for m in maps:
                e = by_num[m] if isinstance(m, tuple) else by_name[m]
                k = (e["mapGroup"], e["mapNum"])
                if k in used:
                    raise SystemExit(f"map {k} in two places")
                used.add(k)
                aid = e["mapName"].lower() if e["mapName"] != "Unknown" else f"{pid}_{k[0]}_{k[1]}"
                a = OrderedDict(id=aid, name=C.AREA_NAMES.get(aid) or self.area_name(e["mapName"], name, len(areas) + 1))
                if aid in C.AREA_GATES:
                    a["requires"] = C.AREA_GATES[aid]
                areas.append(a)
                self.map_area[k] = (pid, aid)
            if not areas:
                areas.append(OrderedDict(id=pid, name=name))
            rec = OrderedDict(id=pid, name=name, region="borrius", kind=kind, requires=list(gate),
                              postgame="flag:champion" in gate, areas=areas)
            if kind == "sea":
                rec["requires"] = list(OrderedDict.fromkeys(rec["requires"] + ["field_move:surf"]))
            locs.append(rec)
        left = [k for k in by_num if k not in used and k not in C.UNNAMED_LEFT_OUT]
        if left:
            raise SystemExit(f"encounters.json maps with no place: {[(k, by_num[k]['mapName']) for k in left]}")
        self.locations = locs
        self.loc_by_id = {l["id"]: l for l in locs}

    @staticmethod
    def area_name(map_name, place_name, n):
        if map_name == "Unknown":
            return f"{place_name} ({n})"
        words = []
        for w in map_name.split("_"):
            if re.fullmatch(r"B?\d+F|[A-Z]", w):
                words.append(w)
            elif w in ("MT", "ROV", "KBT"):
                words.append({"MT": "Mt.", "ROV": "Ruins of Void", "KBT": "KBT"}[w])
            else:
                words.append(w.capitalize())
        s = " ".join(words)
        s = re.sub(r" ([A-Z])$", r" (\1)", s)
        return s.replace(" Of ", " of ")

    # ------------------------------------------------------------------ encounters

    def table(self, slots, rates):
        sp = OrderedDict()
        for s, r in zip(slots, rates):
            sid = self.sp(s["species"])
            if not sid:
                continue
            x = sp.setdefault(sid, dict(rate=0, min_level=s["minLevel"], max_level=s["maxLevel"]))
            x["rate"] += r
            x["min_level"] = min(x["min_level"], s["minLevel"])
            x["max_level"] = max(x["max_level"], s["maxLevel"])
        if sum(x["rate"] for x in sp.values()) != 100:
            raise SystemExit("rates do not sum to 100")
        return [OrderedDict(species=k, rate=v["rate"], min_level=v["min_level"], max_level=v["max_level"])
                for k, v in sorted(sp.items(), key=lambda kv: -kv[1]["rate"])]

    def engine_tables(self):
        """CFRU's morning and night land tables for Unbound: {(header kind, MAP_X): [slots]}."""
        txt = preprocess(strip_c_comments(self.t("cfru", "src/Tables/wild_encounter_tables.c")), DEFINES)
        arrays = {}
        for m in re.finditer(r"WildPokemon (\w+)\[\]\s*=\s*\{(.*?)\};", txt, re.S):
            arrays[m.group(1)] = [dict(minLevel=int(a), maxLevel=int(b), species=s)
                                  for a, b, s in re.findall(r"\{\s*(\d+)\s*,\s*(\d+)\s*,\s*(SPECIES_\w+)\s*\}", m.group(2))]
        infos = {m.group(1): m.group(2) for m in re.finditer(r"WildPokemonInfo (\w+)\s*=\s*\{\s*\d+\s*,\s*(\w+)\s*\}", txt)}
        out = {}
        for kind in ("Morning", "Night"):
            m = re.search(r"gWildMon%sHeaders\[\]\s*=\s*\{(.*?)\n\};" % kind, txt, re.S)
            for h in re.finditer(r"\.mapGroup = MAP_GROUP\((\w+)\).*?\.landMonsInfo = &?(\w+)", m.group(1), re.S):
                if h.group(2) != "NULL":
                    out[(kind.lower(), h.group(1))] = arrays[infos[h.group(2)]]
        # the swarm table
        m = re.search(r"gSwarmTable\[\]\s*=\s*\{(.*?)\n\};", txt, re.S)
        self.swarms = [(a, b) for a, b in re.findall(r"\.mapName\s*=\s*MAPSEC_(\w+),\s*\.species\s*=\s*(SPECIES_\w+)", m.group(1))]
        return out

    def build_encounters(self):
        engine = self.engine_tables()
        by_name = {e["mapName"]: e for e in self.enc}
        # cross-check: the engine's night tables against the ROM's
        for (kind, mapc), slots in engine.items():
            e = by_name.get(mapc)
            if e is None:
                self.warnings.append(f"engine {kind} table for {mapc}: no such map in encounters.json")
                continue
            if kind == "night":
                rom = e["encounters"].get("grassNight", {}).get("slots")
                if rom is None or [s["species"] for s in rom] != [s["species"] for s in slots]:
                    self.xcheck.append(f"{mapc} night table: the 2.1.1 engine source and the 2.1.1.1 ROM differ (the ROM's is used)")
        out = OrderedDict()
        for e in self.enc:
            k = (e["mapGroup"], e["mapNum"])
            if k not in self.map_area:
                continue
            loc, area = self.map_area[k]
            underwater = e["mapGroup"] == 32  # the seabed maps
            methods = []
            enc = e["encounters"]

            def land(slots):
                return self.table(slots, SLOT_RATES[len(slots)])

            if "grassAnytime" in enc:
                t = land(enc["grassAnytime"]["slots"])
                if underwater:
                    methods.append(OrderedDict(method="surf", requires=["field_move:surf", "field_move:dive"], species=t,
                                               notes="Underwater, in the seaweed (Dive)."))
                else:
                    methods.append(OrderedDict(method="land", requires=[], species=t))
            if "grassDay" in enc:
                td, tn = land(enc["grassDay"]["slots"]), land(enc["grassNight"]["slots"])
                morning = engine.get(("morning", e["mapName"]))
                if morning:
                    methods.append(OrderedDict(method="land", conditions=["time:morning"], requires=[], species=land(morning),
                                               notes="4:00 to 7:59, from the engine's morning table."))
                if td == tn and not morning:
                    methods.append(OrderedDict(method="land", requires=[], species=td))
                else:
                    methods.append(OrderedDict(method="land", conditions=["time:day"], requires=[], species=td))
                    methods.append(OrderedDict(method="land", conditions=["time:night"], requires=[], species=tn))
            if "water" in enc:
                methods.append(OrderedDict(method="surf", requires=list(METHOD_GATE["surf"]), species=self.table(enc["water"]["slots"], SLOT_RATES[5])))
            if "rockSmash" in enc:
                methods.append(OrderedDict(method="rock_smash", requires=list(METHOD_GATE["rock_smash"]),
                                           species=self.table(enc["rockSmash"]["slots"], SLOT_RATES[5])))
            if "fishing" in enc:
                slots = enc["fishing"]["slots"]
                for rod, a, b, rates in FISH:
                    methods.append(OrderedDict(method=rod, requires=list(METHOD_GATE[rod]), species=self.table(slots[a:b], rates)))
            if area in out:
                out[area]["methods"] += methods
            else:
                out[area] = OrderedDict(area=area, location=loc, variant="default", requires=[], methods=methods)
        self.add_swarms(out)
        self.add_raids(out)
        for area, rec in out.items():
            seen = Counter((m["method"], tuple(m.get("conditions", []))) for m in rec["methods"])
            if any(v > 1 for v in seen.values()):
                raise SystemExit(f"{area}: two tables for one method")
        self.encounters = [r for r in out.values() if r["methods"]]
        enc = defaultdict(list)
        for e in self.encounters:
            enc[e["location"]].append(e["area"])
        for l in self.locations:
            l["encounter_areas"] = [a["id"] for a in l["areas"] if a["id"] in enc[l["id"]]]

    def add_swarms(self, out):
        places = defaultdict(list)
        for mapsec, s in self.swarms:
            places[C.MAPSEC_PLACE[mapsec]].append(self.sp(s))
        if sorted(sum(places.values(), [])) != sorted(set(sum(places.values(), []))) or len(self.swarms) != 24:
            raise SystemExit(f"swarms: expected 24 species, one hour each, got {self.swarms}")
        for pid, species in places.items():
            for rec in out.values():
                if rec["location"] != pid:
                    continue
                base = next((m for m in rec["methods"] if m["method"] == "land" and m.get("conditions", []) in ([], ["time:day"])), None)
                if base is None:
                    continue
                for s in species:
                    others = [x for x in base["species"] if x["species"] != s]
                    total = sum(x["rate"] for x in others)
                    raw = [x["rate"] * 50 / total for x in others]
                    rates = [int(r) for r in raw]
                    for j in sorted(range(len(raw)), key=lambda j: -(raw[j] - rates[j]))[: 50 - sum(rates)]:
                        rates[j] += 1
                    lo = min(x["min_level"] for x in base["species"])
                    hi = max(x["max_level"] for x in base["species"])
                    sp = [OrderedDict(species=s, rate=50, min_level=lo, max_level=hi)] + \
                         [OrderedDict(species=x["species"], rate=r, min_level=x["min_level"], max_level=x["max_level"])
                          for x, r in zip(others, rates) if r]
                    rec["methods"].append(OrderedDict(
                        method="land", conditions=[f"swarm:{s}"], requires=list(base["requires"]), species=sp,
                        notes=f"Swarm: one of 24 Pokémon swarms each hour on a fixed weekly schedule; while {self.sp_rec[s]['name']} "
                              f"swarms here, half the grass encounters are {self.sp_rec[s]['name']} at the slot's level. The rest "
                              "follows the time of day's table; the daytime one is shown.",
                        approximate=True))

    def add_raids(self, out):
        txt = preprocess(strip_c_comments(self.t("cfru", "src/Tables/raid_encounters.h")), DEFINES)
        arrays = {m.group(1): re.findall(r"\.species\s*=\s*(SPECIES_\w+)", m.group(2))
                  for m in re.finditer(r"struct Raid (\w+)\[\]\s*=\s*\{(.*?)\n\};", txt, re.S)}
        m = re.search(r"gRaidsByMapSection\[[^\]]*\]\[[^\]]*\]\s*=\s*\{(.*)\};", txt, re.S)
        dens = OrderedDict()
        for sec, body in designated_entries(m.group(1)):
            mapsec = re.match(r"MAPSEC_(\w+)", sec).group(1)
            pid = C.MAPSEC_PLACE.get(mapsec)
            if pid is None:
                raise SystemExit(f"raid dens at MAPSEC_{mapsec}: no place")
            stars, sp = dens.setdefault(pid, (set(), []))
            for star, arr in re.findall(r"\[(\w+)_STAR_RAID\]\s*=\s*\{\s*(\w+)", body):
                stars.add({"ONE": 1, "TWO": 2, "THREE": 3, "FOUR": 4, "FIVE": 5, "SIX": 6}[star])
                sp += [self.sp(s) for s in arrays[arr]]
        for pid, (stars, sp) in dens.items():
            sp = [s for s in OrderedDict.fromkeys(sp) if s]
            loc = self.loc_by_id[pid]
            area = next((r["area"] for r in out.values() if r["location"] == pid), loc["areas"][0]["id"])
            lvl = self.stage_cap(loc["requires"])
            rates = [100 // len(sp) + (1 if j < 100 % len(sp) else 0) for j in range(len(sp))]
            rec = out.setdefault(area, OrderedDict(area=area, location=pid, variant="default", requires=[], methods=[]))
            rec["methods"].append(OrderedDict(
                method="raid", requires=[], species=[OrderedDict(species=s, rate=r, min_level=lvl, max_level=lvl) for s, r in zip(sp, rates)],
                notes=f"Raid den ({', '.join(f'{n}★' for n in sorted(stars))}), needs the Dynamax Band. Which Pokémon appears "
                      "is random, the stars on offer grow with your badges and levels follow the stars. Shown at the level cap with "
                      "equal chances.",
                approximate=True))

    def stage_cap(self, gates):
        """The Difficult/Expert/Insane level cap while a place first opens (its latest badge gate)."""
        order = [b for b, _, _ in C.CAP_STEPS]
        beaten = [g.split(":")[1] for g in gates if g.startswith("badge:") or g.startswith("boss:")]
        idx = max((order.index(b) + 1 for b in beaten if b in order), default=0)
        if "flag:champion" in gates:
            idx = len(order) - 1
        return C.CAP_STEPS[min(idx, len(order) - 1)][2]

    # ------------------------------------------------------------------ specials

    def place_area(self, pid):
        loc = self.loc_by_id[pid]
        return pid, loc["areas"][0]["id"]

    def build_special(self):
        out = []
        for s in C.SPECIALS:
            loc, area = self.place_area(s["place"])
            rec = OrderedDict(id=s["id"], type=s["type"], name=s["name"], location=loc, area=area)
            if s.get("options"):
                rec["species_options"] = s["options"]
            else:
                rec["species"] = s["species"]
            rec["level"] = s.get("level")
            if s.get("choice_group"):
                rec["choice_group"] = s["choice_group"]
            if s.get("cost"):
                rec["cost"] = s["cost"]
            rec["requires"] = list(OrderedDict.fromkeys(self.loc_by_id[loc]["requires"] + s.get("extra", [])))
            if s.get("notes"):
                rec["notes"] = s["notes"]
            rec["source"] = {"doc": "Location Guide v2.1.1.1, Gift & Static Encounters"}
            out.append(rec)
        for pid, give, got in C.TRADES:
            loc, area = self.place_area(pid)
            out.append(OrderedDict(id=f"trade_{got}", type="trade", name=f"Trade: {self.sp_rec[got]['name']}", location=loc, area=area,
                                   species=got, level=None, requested_species=give, requires=list(self.loc_by_id[loc]["requires"]),
                                   source={"doc": "Location Guide v2.1.1.1, In-game trades"}))
        loc, area = self.place_area(C.GAME_CORNER_PLACE)
        for s, coins in C.GAME_CORNER:
            out.append(OrderedDict(id=f"game_corner_{s}", type="game_corner", name=self.sp_rec[s]["name"], location=loc, area=area,
                                   species=s, level=None, cost={"coins": coins}, choice_group="dehara_game_corner",
                                   requires=list(self.loc_by_id[loc]["requires"]),
                                   source={"doc": "Location Guide v2.1.1.1, Game Corner"}))
        out += self.legendaries()
        for s in out:
            for x in s.get("species_options") or [s["species"]]:
                if x not in self.sp_rec:
                    raise SystemExit(f"special {s['id']}: unknown species {x}")
        self.special = out

    def legendaries(self):
        """The Location Guide's legendary tab: a grid of name / (requires, location) cells."""
        rows = U.sheet("locations", "Legend/Mythical & Ultra Beasts", self.offline)
        names = {key(s["name"]): s["id"] for s in self.species}
        out = []
        for i, r in enumerate(rows):
            if i + 3 >= len(rows) or not rows[i + 1] or rows[i + 1][:2] != ["Requires", "Location"] and "Requires" not in rows[i + 1]:
                continue
            hdr = rows[i + 1]
            for j, cell in enumerate(r):
                if not cell.strip() or j >= len(hdr) or hdr[j] != "Requires":
                    continue
                req1, place1 = rows[i + 2][j].strip(), rows[i + 2][j + 1].strip() if j + 1 < len(rows[i + 2]) else ""
                group = C.LEGEND_GROUPS.get(cell.strip()) or [names.get(key(cell.strip()))]
                if None in group:
                    self.warnings.append(f"legendary tab: unknown Pokémon {cell!r}")
                    continue
                if req1 in ("Mystery Gift",) or place1 in ("Pokémon Center",):
                    continue
                pid = C.LEGEND_PLACES.get(place1)
                if place1 == "Roaming" or req1 == "Roaming":
                    pid = None
                if place1 in C.LEGEND_LEFT_OUT and req1 != "Roaming":
                    continue
                if pid is None:
                    if place1 not in ("Roaming",) and req1 != "Roaming":
                        self.warnings.append(f"legendary tab: {cell} at {place1!r}: no place")
                        continue
                req = ["flag:champion"] if req1 in ("Post-Game", "Post-game") else []
                detail = " ".join(x for x in (rows[i + 3][j].strip(), rows[i + 3][j + 1].strip() if j + 1 < len(rows[i + 3]) else "") if x)
                for s in group:
                    rec = OrderedDict(id=f"legendary_{s}", type="roamer" if pid is None else "static", name=self.sp_rec[s]["name"])
                    if pid is None:
                        rec["location"] = None
                        rec["roam_locations"] = list(C.ROAM_PLACES)
                        rec["roam_areas"] = [self.place_area(p)[1] for p in C.ROAM_PLACES]
                        req = ["flag:champion"]
                    else:
                        rec["location"], rec["area"] = self.place_area(pid)
                        req = list(OrderedDict.fromkeys(self.loc_by_id[pid]["requires"] + req))
                    rec["species"] = s
                    rec["level"] = None
                    rec["requires"] = req
                    notes = [f"{req1}." if req1 and req1 not in ("Post-Game", "Post-game") else "",
                             f"{detail}." if detail and not re.fullmatch(r"[0-9A-Z]{12}( [0-9A-Z]{12})*", detail) else ""]
                    if any(notes):
                        rec["notes"] = " ".join(n for n in notes if n)
                    rec["source"] = {"doc": "Location Guide v2.1.1.1, Legend/Mythical & Ultra Beasts"}
                    out.append(rec)
        seen, uniq = set(), []
        for r in out:
            if r["id"] not in seen:
                seen.add(r["id"])
                uniq.append(r)
        return uniq

    # ------------------------------------------------------------------ items and tutors

    def build_item_locations(self):
        out = []
        for fm, (hm, pid, gate, hint) in C.HMS.items():
            loc, area = self.place_area(pid)
            out.append(OrderedDict(item=hm, quantity=1, method="gift", location=loc, area=area,
                                   requires=list(OrderedDict.fromkeys(self.loc_by_id[pid]["requires"] + gate)), hint=hint))
        for rod, pid, hint in C.RODS:
            loc, area = self.place_area(pid)
            out.append(OrderedDict(item=rod, quantity=1, method="gift", location=loc, area=area,
                                   requires=list(self.loc_by_id[pid]["requires"]), hint=hint))
        rows = U.sheet("locations", "TM & HM", self.offline)
        names = sorted(((p[1], p[0]) for p in C.PLACES), key=lambda x: -len(x[0]))
        names += [(k, v) for k, v in list(C.LEGEND_PLACES.items()) + list(C.TM_PLACES.items())]
        for r in rows[1:121]:
            num = int(r[0])
            text = next((c for c in r[5:] if c.strip()), "").strip()
            if not text:
                continue
            for part in re.split(r"\s*/\s*(?=[A-Z])|\s*\n\s*", text):
                if part.startswith(C.TM_LEFT_OUT):
                    continue
                pid = next((p for n, p in names if part.startswith(n)), None)
                if pid is None:
                    self.warnings.append(f"TM{num:02d}: no place in {part!r}")
                    continue
                loc, area = self.place_area(pid)
                hint = re.sub(r"^[^(]*\((.*)\)\s*$", r"\1", part)
                m = re.search(r"for ([\d,]+)\s*₽", part)
                method = "mart" if m and "urchase" in part else "gift" if "eceive" in hint or "eward" in hint else "item_ball"
                rec = OrderedDict(item=self.tm_item[num], quantity=None if method == "mart" else 1, method=method, location=loc, area=area,
                                  requires=list(self.loc_by_id[pid]["requires"]))
                if method == "mart":
                    rec["price"] = int(m.group(1).replace(",", ""))
                rec["hint"] = hint
                out.append(rec)
        self.item_locations = out

    def build_tutors(self):
        flags = json.loads(self.t("dex", "src/moves/tutor_flags.json"))
        out = []
        loc, area = self.place_area("kbt_expressway")
        for c in flags.get("KBT Tutor", []):
            out.append(OrderedDict(move=self.mv(c), one_time=False, location=loc, area=area, requires=list(self.loc_by_id[loc]["requires"]),
                                   notes="The KBT Expressway move tutor."))
        self.tutors = out

    # ------------------------------------------------------------------ bosses

    def sheet_sections(self, doc, tab):
        rows = U.sheet(doc, tab, self.offline)
        heads = [i for i, r in enumerate(rows) if r and r[0].strip() in ("Name", "Name (event)", "Location", "Location / Event")]
        out = []
        for n, i in enumerate(heads):
            end = heads[n + 1] if n + 1 < len(heads) else len(rows)
            out.append(rows[i:end])
        return out

    def parse_team(self, block, cols, where):
        rows = {}
        moves_at = None
        for n, r in enumerate(block):
            label = r[0].strip()
            if label == "Moves":
                moves_at = n
            if label and label not in rows:
                rows[label] = r
        names = rows["Pokemon Names"]
        self.last_cols = []
        lv = rows.get("Level at Cap") or rows.get("Level at cap") or rows.get("Minimum Level")
        party = []
        for j in cols:
            if j >= len(names) or not names[j].strip():
                continue
            raw = names[j].strip()
            sid, mega = self.sheet_species(raw, where)
            mon = OrderedDict(species=sid, level=int(lv[j]))
            mvs = [block[moves_at + k][j].strip() for k in range(4) if j < len(block[moves_at + k]) and block[moves_at + k][j].strip()]
            if any(x.lower().startswith("default") for x in mvs):
                # the game's default: the last four moves it learns by level up to its level
                learned = [m for lv_, m in self.learnsets[sid]["level_up"] if lv_ <= mon["level"]]
                mon["moves"] = list(OrderedDict.fromkeys(reversed(learned)))[:4][::-1]
            else:
                mon["moves"] = [self.move_by_name(x, where) for x in mvs if x not in ("-", "--")]
            ab = rows["Ability"][j].strip()
            ab = re.split(r"\s*(?:→|->)\s*", ab)[0]
            if "/" in ab:
                mon["ability_options"] = [self.ability_by_name(x, where) for x in ab.split("/")]
                mon["ability"] = mon["ability_options"][0]
            elif ab:
                mon["ability"] = self.ability_by_name(ab, where)
            nat = rows.get("Nature", [""] * 20)[j].strip() if j < len(rows.get("Nature", [])) else ""
            if nat:
                mon["nature"] = nat.lower()
            item = rows["Held Item"][j].strip() if j < len(rows["Held Item"]) else ""
            if item:
                mon["held_item"] = self.item_by(item, where)
            evs = OrderedDict()
            for k, lab in (("hp", "HP EVs"), ("atk", "Attack EVs"), ("def", "Defense EVs"), ("spa", "Special Attack EVs"),
                           ("spd", "Special Defense EVs"), ("spe", "Speed EVs")):
                v = rows.get(lab, [])
                if j < len(v) and v[j].strip() and int(v[j]):
                    evs[k] = int(v[j])
            if evs:
                mon["evs"] = evs
            mon["iv"] = 31
            notes = []
            if mega:
                notes.append(f"{'Primal Reversion' if raw.startswith('Primal') else 'Mega Evolves'} in battle.")
            notes += [x.strip()[0].upper() + x.strip()[1:] + "." for x in re.findall(r"[\[(](.*?)[\])]", raw)]
            if notes:
                mon["notes"] = " ".join(notes)
            party.append(mon)
            self.last_cols.append((j, sid, mon["level"]))
        return party

    def sheet_species(self, raw, where):
        n = re.sub(r"\s*[\[(].*?[\])]", "", raw).strip()
        mega = n.startswith(("Mega ", "Primal "))
        if mega:
            n = n.split(" ", 1)[1]
        n = re.sub(r" [XY]$", "", n) if mega else n
        if n in C.SHEET_SPECIES:
            return C.SHEET_SPECIES[n], mega
        m = re.match(r"(Alolan|Galarian|Hisuian) (.*)", n)
        if m:
            sid = self.species_by_name.get(key(m.group(2)))
            sid = f"{sid}_{C.REGIONAL[m.group(1)]}" if sid else None
        else:
            sid = self.species_by_name.get(key(n))
        if not sid or sid not in self.sp_rec:
            self.unknown.add(f"species {raw!r}")
            return (None, False)
        return sid, mega

    def move_by_name(self, n, where):
        n = "Hidden Power" if n.startswith("Hidden Power") else n  # the sheets name its type
        m = self.move_by_key.get(key({"FeatherDance": "Feather Dance", "Vice Grip": "Vise Grip", "Hi Jump Kick": "High Jump Kick", "Bad Tantrum": "Stomping Tantrum"}.get(n, n)))
        if m is None:
            self.unknown.add(f"move {n!r}")
            return None
        return m

    def ability_by_name(self, n, where):
        a = self.ability_by_key.get(key(n.strip()))
        if a is None:
            self.unknown.add(f"ability {n!r}")
            return None
        return a

    def item_by(self, n, where):
        n = re.sub(r"\s*\(.*\)$", "", n.strip())
        n = {"Houndoomite": "Houndoominite", "Kangaskhite": "Kangaskhanite", "Aerodactite": "Aerodactylite"}.get(n, n)  # the sheet's spelling
        i = self.item_by_name.get(key(n)) or self.item_by_name.get(key(n.replace("Never Melt", "NeverMelt")))
        if i is None:
            self.unknown.add(f"item {n!r}")
            return None
        return i

    def build_trainers_bosses(self, gid, doc):
        self.species_by_name = {}
        for s in self.species:
            self.species_by_name.setdefault(key(s["name"]), s["id"])
        self.move_by_key = {key(m["name"]): m["id"] for m in self.moves}
        self.move_by_key.update({key(m["id"]): m["id"] for m in self.moves})
        self.ability_by_key = {key(a["name"]): a["id"] for a in self.abilities}
        caps = self.cap_table()
        tabs = {}
        trainers, bosses = [], []
        for b in C.BOSSES:
            secs = tabs.setdefault(b["tab"], self.sheet_sections(doc, b["tab"]))
            hits = [s for s in secs if b["section"] in s[0][1]]
            if len(hits) != 1:
                raise SystemExit(f"{doc} / {b['tab']}: {len(hits)} sections match {b['section']!r}")
            block = hits[0]
            where = f"{DIFFICULTY[gid]} {b['id']}"
            loc, area = self.place_area(b["place"])
            variants = []
            if b["kind"] == "rival":
                hdr = U.sheet(doc, "Rival", self.offline)[0]
                for col, label in enumerate(hdr):
                    m = re.match(r"PLAYER CHOSE (\w+)", label.strip())
                    if not m:
                        continue
                    starter = m.group(1).lower()
                    party = self.parse_team(block, range(col, col + 6), where)
                    tid = f"{b['id']}_{starter}"
                    trainers.append(self.trainer(tid, b, party, loc, area, double=False))
                    variants.append(OrderedDict(player_starter=starter, trainer=tid, max_level=max(p["level"] for p in party),
                                                party_size=len(party)))
            else:
                party = self.parse_team(block, range(1, 7), where)
                labels = next((r for r in reversed(block) if not r[0].strip() and any(" - " in c for c in r)), [])
                for j, sid, lv in self.last_cols:
                    if j < len(labels) and labels[j].strip():
                        self.sheet_labels[(DIFFICULTY[gid], labels[j].strip())].append((key(self.sp_rec[sid]["name"]), lv))
                gim = next((r[1].strip() for r in block if r[0].strip() == "Fight Gimmicks" and r[1].strip()), "")
                double = bool(re.search(r"Double|Tag", gim, re.I)) or len(party) > 6
                trainers.append(self.trainer(b["id"], b, party, loc, area, double=double, gimmick=gim))
                variants.append(OrderedDict(player_starter=None, trainer=b["id"], max_level=max(p["level"] for p in party),
                                            party_size=len(party)))
                ally = self.ally(block, where)
                if ally:
                    trainers[-1]["notes"] = (trainers[-1].get("notes", "") + f" Your partner's team: {ally}.").strip()
            rec = OrderedDict(id=b["id"], name=b["name"], kind=b["kind"], location=loc, area=area)
            if b.get("badge"):
                rec["badge"] = b["badge"]
            if b.get("optional"):
                rec["optional"] = True
            if b.get("postgame"):
                rec["postgame"] = True
            rec["level_cap"] = max(v["max_level"] for v in variants)
            rec["enforced_level_cap"] = caps[b["id"]]
            suf = NZ_SUFFIX[gid]
            if suf is not None:
                rec["nzsav"] = b["nzsav"] + suf
            rec["variants"] = variants
            if b.get("notes"):
                rec["notes"] = b["notes"]
            bosses.append(rec)
        return trainers, bosses

    def ally(self, block, where):
        names = next((r for r in block if r[0].strip() == "Pokemon Names"), None)
        if names is None or len(names) <= 8:
            return None
        team = [re.sub(r"\s*\[.*?\]", "", x).strip() for x in names[8:14] if x.strip()]
        return ", ".join(team) if team else None

    def trainer(self, tid, b, party, loc, area, double, gimmick=""):
        rec = OrderedDict(id=tid, name=b["name"], class_name={"gym_leader": "Leader", "elite_four": "Elite Four", "champion": "Champion",
                                                              "rival": "Rival", "evil_team": "Boss"}[b["kind"]],
                          location=loc, area=area, double_battle=double, is_boss=True, items=[],
                          max_level=max(p["level"] for p in party), party=party)
        if gimmick:
            rec["notes"] = f"{gimmick}."
        return rec

    def cap_table(self):
        """{boss id: the enforced level cap while it is the next boss}: the LEVEL CAPS tab's cap for the next
        milestone not yet beaten (milestones are the gyms, Maxima and the League)."""
        rows = U.sheet("trainer_doc", "LEVEL CAPS", self.offline)
        sheet = {}
        for r in rows:
            cells = [c.strip() for c in r if c.strip()]
            if len(cells) >= 3 and cells[1].isdigit() and cells[2].isdigit():
                sheet[key(cells[0])] = (int(cells[1]), int(cells[2]))
        for b, van, hard in C.CAP_STEPS:
            k = next((k for k in sheet if key(b.replace("jax", "elite four")) in k or key(b) in k), None)
            if k is None or sheet[k] != (van, hard):
                raise SystemExit(f"LEVEL CAPS tab: {b} is {sheet.get(k)}, curated ({van}, {hard}); tab rows {sheet}")
        order = [b for b, _, _ in C.CAP_STEPS]
        out, nxt = {}, 0
        for b in C.BOSSES:
            if nxt < len(order):
                out[b["id"]] = C.CAP_STEPS[nxt][2]
            else:
                out[b["id"]] = C.CAP_STEPS[-1][2]
            if b["id"] in order and order.index(b["id"]) == nxt:
                nxt += 1
            if b["kind"] in ("elite_four",):
                out[b["id"]] = C.CAP_STEPS[-1][2]
        return out

    # ------------------------------------------------------------------ timeline

    def build_timeline(self, bosses):
        locs = [l["id"] for l in self.locations]
        done, seq = set(), []

        def emit_through(n):
            for l in locs[: n + 1]:
                if l not in done:
                    done.add(l)
                    seq.append(("location", l))

        for b in bosses:
            emit_through(locs.index(b["location"]))
            if b["id"] in C.BOSS_AFTER:
                emit_through(locs.index(C.BOSS_AFTER[b["id"]]))
            seq.append(("boss", b["id"]))
        emit_through(len(locs) - 1)
        tl = [OrderedDict(type=t, id=i, order=(n + 1) * 10) for n, (t, i) in enumerate(seq)]
        order = {(e["type"], e["id"]): e["order"] for e in tl}
        for l in self.locations:
            l["order"] = order[("location", l["id"])]
        for b in bosses:
            b["order"] = order[("boss", b["id"])]
        self.locations.sort(key=lambda l: l["order"])
        self.timeline = tl

    # ------------------------------------------------------------------ sets

    def build_sets(self):
        body = OrderedDict((k, v) for k, v in self.base["sets"].items() if k not in ("schema_version", "kind", "game", "species"))
        body["notes"] = ("Unbound: no Smogon sets; its moves, abilities and learnsets differ from any generation's, so recommended "
                         "sets use the in-game heuristic.")
        body["species"] = OrderedDict()
        self.doc("sets", body)

    def obtainable(self):
        got = set()
        for e in self.encounters:
            for m in e["methods"]:
                got |= {s["species"] for s in m["species"]}
        for s in self.special:
            got |= set(s.get("species_options") or [s["species"]])
        fams = {self.sp_rec[s]["family"] for s in got if s in self.sp_rec}
        return {s["id"] for s in self.species if s["family"] in fams}


def build(B, offline=True):
    b = Build(B, offline)
    b.xcheck = []
    b.build_types()
    b.build_moves()
    b.build_abilities()
    b.build_machines()
    b.build_items()
    b.build_species()
    b.build_learnsets()
    b.build_locations()
    b.build_encounters()
    b.build_special()
    b.build_item_locations()
    b.build_tutors()
    b.build_sets()
    whole = {}
    b.unknown = set()
    b.sheet_labels = defaultdict(list)
    by_game = {}
    for gid, doc in VARIANTS.items():
        trainers, bosses = b.build_trainers_bosses(gid, doc)
        if b.unknown:
            raise SystemExit(f"{doc}: names in the sheet with no record: {sorted(b.unknown)}")
        by_game[gid] = (trainers, bosses)
        if gid == GAME:
            b.build_timeline(bosses)
        else:
            order = {x["id"]: x["order"] for x in whole[GAME]["bosses"]["bosses"]}
            for x in bosses:
                x["order"] = order[x["id"]]
        b.doc("trainers", OrderedDict(trainers=trainers), gid)
        b.doc("bosses", OrderedDict(bosses=bosses), gid)
        if gid == GAME:
            got = b.obtainable()
            sp = json.loads(json.dumps(b.species), object_pairs_hook=OrderedDict)
            for s in sp:
                s["obtainable"] = s["id"] in got
            b.doc("species", OrderedDict(species=sp))
            b.doc("locations", OrderedDict(regions=[OrderedDict(id="borrius", name="Borrius")], locations=b.locations))
            b.doc("encounters", OrderedDict(encounters=b.encounters))
            b.doc("special_encounters", OrderedDict(special_encounters=b.special))
            b.doc("item_locations", OrderedDict(item_locations=b.item_locations))
            b.doc("tutors", OrderedDict(tutors=b.tutors))
        whole[gid] = {k: json.loads(json.dumps(v), object_pairs_hook=OrderedDict) for k, v in b.files.items()}
    from . import unbound_xcheck as X
    sp_name = {s["id"]: s["name"] for s in b.species}
    b.xcheck_counts = {}
    for name, (n, ok, lines) in (("wild tables vs the Location Guide", X.wild(b)),
                                 ("boss teams vs the 2.0.3.2 pastes", X.bosses_vs_pastes(b.sheet_labels, offline)),
                                 ("boss teams vs nuzlocke.app", X.bosses_vs_league(
                                     {g: v for g, v in by_game.items() if g != "unbound_insane"}, sp_name, offline))):
        b.xcheck_counts[name] = (n, ok)
        b.xcheck.append(f"{name}: {ok} of {n} agree")
        b.xcheck += ["  " + l for l in lines]
    for w in b.warnings:
        print("  warning:", w)
    for w in b.xcheck:
        print("  cross-check:", w)
    write(B, b, whole)
    return b


def game_json(b, counts):
    src = b.lock
    g = OrderedDict(schema_version=2, kind="game", game=GAME, id=GAME, name="Pokémon Unbound (Expert)", status="preview")
    g["region"] = "borrius"
    g["evil_team"] = "Team Shadow"
    g["starters"] = list(C.STARTERS)
    g["badges"] = [OrderedDict(id=bid, num=n + 1, name=f"{leader}'s Badge", leader=bid, boss=bid) for n, (bid, leader, _) in enumerate(C.GYMS)]
    g["field_moves"] = OrderedDict((fm, OrderedDict(requires=[f"item:{hm}"], badge=None, hm=hm)) for fm, (hm, _, _, _) in C.HMS.items())
    g["story_flags"] = [f for f in b.base_game["story_flags"] if f["id"] == "champion"]
    g["encounter_methods"] = b.base_game["encounter_methods"] + [OrderedDict(id="raid", requires=[])]
    g["hack"] = OrderedDict(base=BASE, version=src["version"], url=src["hack_url"],
                            credits="Pokémon Unbound by Skeli, on his Complete Fire Red Upgrade engine and Dynamic Pokémon Expansion. "
                                    "Data from those sources (Unbound branches), the Unbound Pokédex by ydarissep (wild tables read "
                                    "from the ROM), the community's 2.1.1.1 trainer documentation and Location Guide, and "
                                    "nuzlocke.app's lists; sprites from the expansion data the other hacks ship.")
    g["mechanics"] = OrderedDict(category_split="per_move", type_chart="gen6_plus", damage_formula="gen6_plus", crit_multiplier=1.5,
                                 max_ev=252, badge_boosts={})
    g["timeline"] = b.timeline
    g["counts"] = counts
    sh = "https://docs.google.com/spreadsheets/d/"
    g["sources"] = [
        OrderedDict(id="unbound_dpe", url="https://github.com/" + src["dpe"]["repo"], commit=src["dpe"]["commit"],
                    role="primary: species, stats, abilities, learnsets, TM/tutor compatibility, egg moves, evolutions"),
        OrderedDict(id="unbound_cfru", url="https://github.com/" + src["cfru"]["repo"], commit=src["cfru"]["commit"],
                    role="moves, abilities, items, type chart, morning and night tables, swarms, raid dens"),
        OrderedDict(id="unbound_dex", url="https://github.com/" + src["dex"]["repo"], commit=src["dex"]["commit"],
                    role="day and night wild tables read from the 2.1.1.1 ROM; per-species ability names; the KBT tutor"),
        OrderedDict(id="unbound_trainer_docs", url=sh + src["sheets"]["trainer_doc"]["id"],
                    role="level caps; boss teams for Expert, Difficult and Insane (one sheet each)"),
        OrderedDict(id="unbound_location_guide", url=sh + src["sheets"]["locations"]["id"],
                    role="gifts, statics, trades, Game Corner, legendaries, TM and HM locations; cross-check of the wild tables"),
        OrderedDict(id="nuzlocke_data", url="https://github.com/" + src["nuzlocke_data"]["repo"], commit=src["nuzlocke_data"]["commit"],
                    role="story order, nuzlocke.app boss ids, a second source for Difficult and Expert boss teams"),
        *b.base_game["sources"],
    ]
    return g


def write(B, b, whole):
    res = O.Resolver(B.OUT)
    r = res.resolve(BASE)
    main = whole[GAME]
    counts = OrderedDict(species=len(main["species"]["species"]), locations=len(main["locations"]["locations"]),
                         encounter_tables=len(main["encounters"]["encounters"]),
                         special_encounters=len(main["special_encounters"]["special_encounters"]), items=len(main["items"]["items"]),
                         item_locations=len(main["item_locations"]["item_locations"]), trainers=len(main["trainers"]["trainers"]),
                         bosses=len(main["bosses"]["bosses"]), tutors=len(main["tutors"]["tutors"]),
                         moves=len(main["moves"]["moves"]), abilities=len(main["abilities"]["abilities"]))
    out = B.OUT / "games" / GAME
    if out.exists():
        shutil.rmtree(out)
    (out / "patches").mkdir(parents=True)
    patches, ops = OrderedDict(), OrderedDict()
    for logical in PATCHABLE + SHARED:
        patch = diff_patch(logical, res.file(r, logical), main[logical])
        if patch is None:
            continue
        B.dump(out / "patches" / f"{logical}.json", patch)
        patches[logical] = f"patches/{logical}.json"
        ops[logical] = "replace" if "replace" in patch else "upsert"
    g = game_json(b, counts)
    base_game = r.game
    own = OrderedDict((k, g[k]) for k in ("schema_version", "kind", "game", "id", "name", "status", "region", "hack", "mechanics"))
    for k in ("evil_team", "starters", "badges", "field_moves", "story_flags", "encounter_methods", "timeline", "counts", "sources"):
        if base_game.get(k) != g[k]:
            own[k] = _merge_diff(base_game[k], g[k]) if isinstance(g[k], dict) else g[k]
    own["patches"] = patches
    B.dump(out / "game.json", own)
    print(f"{GAME}: patches " + ", ".join(f"{k}={v}" for k, v in ops.items()))
    res = O.Resolver(B.OUT)
    ub = res.resolve(GAME)
    for gid in VARIANTS:
        if gid == GAME:
            continue
        v = whole[gid]
        out = B.OUT / "games" / gid
        if out.exists():
            shutil.rmtree(out)
        (out / "patches").mkdir(parents=True)
        patches = OrderedDict()
        for logical in ("trainers", "bosses"):
            have = res.file(ub, logical)
            if _same(have, v[logical], logical):
                continue
            B.dump(out / "patches" / f"{logical}.json", diff_patch(logical, have, v[logical]))
            patches[logical] = f"patches/{logical}.json"
        cg = OrderedDict(schema_version=2, kind="game", game=gid, id=gid, name=f"Pokémon Unbound ({DIFFICULTY[gid]})", status="preview",
                         hack=OrderedDict(base=GAME, notes=f"{DIFFICULTY[gid]} difficulty: its own boss teams, from the "
                                                           f"{DIFFICULTY[gid]} sheet of the 2.1.1.1 trainer documentation; the "
                                                           "level caps are the same as Expert's."),
                         patches=patches)
        B.dump(out / "game.json", cg)
        print(f"{gid}: patches " + ", ".join(patches))
    print(f"{GAME}: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
