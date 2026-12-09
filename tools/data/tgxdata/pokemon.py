"""Species, moves, learnsets, abilities, natures and the type chart."""

import re

from .decomp import (Decomp, brace_list, c_string, const_to_id, designated_entries,
                     struct_fields, titlecase)

TYPE_ORDER = ["normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel",
              "fire", "water", "grass", "electric", "psychic", "ice", "dragon", "dark"]
# Gen 3: the damage category is decided by the move's type.
SPECIAL_TYPES = {"fire", "water", "grass", "electric", "psychic", "ice", "dragon", "dark"}

EVO_METHODS = {
    "EVO_FRIENDSHIP": ("friendship", None),
    "EVO_FRIENDSHIP_DAY": ("friendship", "day"),
    "EVO_FRIENDSHIP_NIGHT": ("friendship", "night"),
    "EVO_LEVEL": ("level", None),
    "EVO_TRADE": ("trade", None),
    "EVO_TRADE_ITEM": ("trade_item", None),
    "EVO_ITEM": ("item", None),
    "EVO_LEVEL_ATK_GT_DEF": ("level", "atk_gt_def"),
    "EVO_LEVEL_ATK_EQ_DEF": ("level", "atk_eq_def"),
    "EVO_LEVEL_ATK_LT_DEF": ("level", "atk_lt_def"),
    "EVO_LEVEL_SILCOON": ("level", "personality_silcoon"),
    "EVO_LEVEL_CASCOON": ("level", "personality_cascoon"),
    "EVO_LEVEL_NINJASK": ("level", None),
    "EVO_LEVEL_SHEDINJA": ("level", "shedinja_spare_slot_and_ball"),
    "EVO_BEAUTY": ("beauty", None),
}


def species_id(const):
    return const_to_id(const, "SPECIES_")


def move_id(const):
    return const_to_id(const, "MOVE_")


def item_id(const):
    return const_to_id(const, "ITEM_")


def type_id(const):
    return const_to_id(const, "TYPE_")


def ability_id(const):
    return const_to_id(const, "ABILITY_")


def _int(v, consts):
    v = v.strip()
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if v in ("TRUE", "FALSE"):
        return v == "TRUE"
    if v in consts:
        return consts[v]
    raise ValueError(v)


class PokemonData:
    def __init__(self, d: Decomp):
        self.d = d
        self.c = d.consts()
        self._load_species_list()

    # ------------------------------------------------------------ species list
    def _load_species_list(self):
        c = self.c
        text = self.d.read("src/pokemon.c")
        self.natdex = {}
        table = text[text.index("sSpeciesToNationalPokedexNum["):]
        table = table[:table.index("};")]
        for m in re.finditer(r"SPECIES_TO_NATIONAL\((\w+)\)", table):
            if f"NATIONAL_DEX_{m.group(1)}" in c and c[f"NATIONAL_DEX_{m.group(1)}"] > 0:
                self.natdex[f"SPECIES_{m.group(1)}"] = c[f"NATIONAL_DEX_{m.group(1)}"]
        # Real species only (drops SPECIES_NONE, OLD_UNOWN_* placeholders, EGG).
        self.species_consts = sorted(
            [k for k in self.natdex if not k.startswith("SPECIES_OLD_UNOWN")],
            key=lambda k: self.natdex[k])
        self.species_set = set(self.species_consts)

    # ------------------------------------------------------------ names
    def _names(self, rel, prefix):
        out = {}
        for key, val in designated_entries(self.d.read(rel), r"\w+\s*\[[^\]]*\]\s*(\[[^\]]*\])?\s*=\s*"):
            s = c_string(val)
            if s is not None:
                out[key] = s
        return out

    def species_names(self):
        return self._names("src/data/text/species_names.h", "SPECIES_")

    def move_names(self):
        return self._names("src/data/text/move_names.h", "MOVE_")

    # ------------------------------------------------------------ species
    def species(self):
        c = self.c
        names = self.species_names()
        info = dict(designated_entries(self.d.read("src/data/pokemon/species_info.h"), r"gSpeciesInfo\[\]\s*="))
        evo = dict(designated_entries(self.d.read("src/data/pokemon/evolution.h"), r"gEvolutionTable\[[^\]]*\]\[[^\]]*\]\s*="))
        deoxys = self._deoxys_stats()
        out = []
        for const in self.species_consts:
            f = struct_fields(info[const])
            types = []
            for t in brace_list(f["types"]):
                if type_id(t) not in types:
                    types.append(type_id(t))
            abilities = [ability_id(a) for a in brace_list(f["abilities"]) if a != "ABILITY_NONE"]
            gr = f["genderRatio"]
            if gr == "MON_GENDERLESS":
                female_pct, gbyte = None, 255
            elif gr == "MON_MALE":
                female_pct, gbyte = 0.0, 0
            elif gr == "MON_FEMALE":
                female_pct, gbyte = 100.0, 254
            else:
                pct = float(re.search(r"PERCENT_FEMALE\(([\d.]+)\)", gr).group(1))
                female_pct, gbyte = pct, min(254, int(pct * 255 / 100))
            stats = {
                "hp": int(f["baseHP"]), "atk": int(f["baseAttack"]), "def": int(f["baseDefense"]),
                "spa": int(f["baseSpAttack"]), "spd": int(f["baseSpDefense"]), "spe": int(f["baseSpeed"]),
            }
            note = None
            if const == "SPECIES_DEOXYS" and deoxys:
                stats = deoxys
                note = {"FIRERED": "Attack Forme stats (FireRed)", "LEAFGREEN": "Defense Forme stats (LeafGreen)"}[self.d.version]
            evolutions = []
            if const in evo:
                for e in brace_list("{" + evo[const] + "}"):
                    method, param, target = [x.strip() for x in brace_list(e)]
                    kind, cond = EVO_METHODS[method]
                    ev = {"to": species_id(target), "method": kind}
                    if kind in ("level",):
                        ev["level"] = int(param)
                    elif kind in ("item", "trade_item"):
                        ev["item"] = item_id(param)
                    elif kind == "beauty":
                        ev["beauty"] = int(param)
                    if cond:
                        ev["condition"] = cond
                    evolutions.append(ev)
            held = {}
            for k, key in (("itemCommon", "common"), ("itemRare", "rare")):
                if f.get(k, "ITEM_NONE") != "ITEM_NONE":
                    held[key] = item_id(f[k])
            rec = {
                "id": species_id(const),
                "dex": self.natdex[const],
                "name": titlecase(names[const]),
                "types": types,
                "base_stats": stats,
                "abilities": abilities,
                "growth_rate": const_to_id(f["growthRate"], "GROWTH_"),
                "catch_rate": int(f["catchRate"]),
                "base_exp": int(f["expYield"]),
                "ev_yield": {k2: int(f[k1]) for k1, k2 in (
                    ("evYield_HP", "hp"), ("evYield_Attack", "atk"), ("evYield_Defense", "def"),
                    ("evYield_SpAttack", "spa"), ("evYield_SpDefense", "spd"), ("evYield_Speed", "spe")) if int(f[k1])},
                "female_percent": female_pct,
                "gender_ratio_byte": gbyte,
                "egg_groups": sorted(set(const_to_id(g, "EGG_GROUP_") for g in brace_list(f["eggGroups"])), key=lambda g: brace_list(f["eggGroups"]).index("EGG_GROUP_" + g.upper())),
                "egg_cycles": int(f["eggCycles"]),
                "base_friendship": int(f["friendship"]),
                "safari_flee_rate": int(f["safariZoneFleeRate"]),
                "held_items": held,
                "evolutions": evolutions,
            }
            if note:
                rec["note"] = note
            out.append(rec)
        return out

    def _deoxys_stats(self):
        text = self.d.read("src/pokemon.c")
        m = re.search(r"sDeoxysBaseStats\[\]\s*=\s*\{(.*?)\}", text, re.S)
        if not m:
            return None
        v = {k: int(x) for k, x in re.findall(r"\[STAT_(\w+)\]\s*=\s*(\d+)", m.group(1))}
        return {"hp": v["HP"], "atk": v["ATK"], "def": v["DEF"], "spa": v["SPATK"], "spd": v["SPDEF"], "spe": v["SPEED"]}

    # ------------------------------------------------------------ moves
    def moves(self):
        names = self.move_names()
        text = self.d.read("src/data/battle_moves.h")
        descs_text = self.d.read("src/move_descriptions.c")
        desc_strings = {m.group(1): m.group(2) for m in re.finditer(r"const u8 (gMoveDescription_\w+)\[\]\s*=\s*_\(\s*\"(.*?)\"\s*\)", descs_text, re.S)}
        ptrs = {}
        for key, val in designated_entries(descs_text, r"gMoveDescriptionPointers\[[^\]]*\]\s*="):
            ptrs[key.split("-")[0].strip()] = desc_strings.get(val.strip())
        out = []
        for key, body in designated_entries(text, r"gBattleMoves\[[^\]]*\]\s*="):
            if key == "MOVE_NONE":
                continue
            f = struct_fields(body)
            t = type_id(f["type"])
            flags = [const_to_id(x.strip(), "FLAG_") for x in f["flags"].split("|") if x.strip() not in ("0", "")]
            power = int(f["power"])
            rec = {
                "id": move_id(key),
                "num": self.c[key],
                "name": titlecase(names[key]),
                "type": t,
                "category": "status" if power == 0 else ("special" if t in SPECIAL_TYPES else "physical"),
                "power": power,
                "accuracy": int(f["accuracy"]),
                "pp": int(f["pp"]),
                "priority": int(f["priority"]),
                "target": const_to_id(f["target"], "MOVE_TARGET_"),
                "effect": const_to_id(f["effect"], "EFFECT_"),
                "effect_chance": int(f["secondaryEffectChance"]),
                "flags": flags,
                "description": (ptrs.get(key) or "").replace("\\n", " "),
            }
            out.append(rec)
        out.sort(key=lambda m: m["num"])
        return out

    # ------------------------------------------------------------ machines
    def machines(self):
        """TM/HM number -> move, from the ITEM_TMxx_MOVE aliases in constants/items.h."""
        text = self.d.read("include/constants/items.h")
        out = []
        for m in re.finditer(r"#define ITEM_(TM|HM)(\d\d)_(\w+)\s+ITEM_(TM|HM)\d\d\b", text):
            kind, num, mv = m.group(1), int(m.group(2)), m.group(3)
            out.append({"item": f"{kind.lower()}{num:02d}", "kind": kind.lower(), "number": num, "move": mv.lower()})
        out.sort(key=lambda r: (r["kind"] == "hm", r["number"]))
        return out

    # ------------------------------------------------------------ learnsets
    def level_up(self):
        text = self.d.read("src/data/pokemon/level_up_learnsets.h")
        arrays = {}
        for m in re.finditer(r"static const u16 (\w+)\[\]\s*=\s*\{(.*?)\};", text, re.S):
            arrays[m.group(1)] = [(int(a), move_id(b)) for a, b in re.findall(r"LEVEL_UP_MOVE\(\s*(\d+)\s*,\s*(\w+)\s*\)", m.group(2))]
        ptrs = dict(designated_entries(self.d.read("src/data/pokemon/level_up_learnset_pointers.h"), r"gLevelUpLearnsets\[[^\]]*\]\s*="))
        return {species_id(k): arrays[v.strip()] for k, v in ptrs.items() if k in self.species_set}

    def tmhm(self):
        text = self.d.read("src/data/pokemon/tmhm_learnsets.h")
        out = {}
        for key, val in designated_entries(text, r"sTMHMLearnsets\[\]\[2\]\s*="):
            if key not in self.species_set:
                continue
            items = re.findall(r"TMHM\((TM|HM)(\d\d)_\w+\)", val)
            out[species_id(key)] = [f"{k.lower()}{n}" for k, n in items]
        return out

    def tutor(self):
        text = self.d.read("src/data/pokemon/tutor_learnsets.h")
        out = {}
        for key, val in designated_entries(text, r"sTutorLearnsets\[\]\s*="):
            if key not in self.species_set:
                continue
            out[species_id(key)] = [move_id(m) for m in re.findall(r"TUTOR\((MOVE_\w+)\)", val)]
        tutor_moves = [move_id(v.strip()) for _, v in designated_entries(text, r"sTutorMoves\[[^\]]*\]\s*=")]
        return out, tutor_moves

    def egg_moves(self):
        text = self.d.read("src/data/pokemon/egg_moves.h")
        out = {}
        for m in re.finditer(r"egg_moves\(\s*(\w+)\s*,(.*?)\)", text, re.S):
            out[m.group(1).lower()] = [move_id(x) for x in re.findall(r"MOVE_\w+", m.group(2))]
        return out

    def starter_ultimate_moves(self):
        """FRLG Cape Brink tutor: (species prefix, move) pairs from party_menu.c."""
        text = self.d.read("src/party_menu.c")
        found = re.findall(r"(MOVE_FRENZY_PLANT|MOVE_BLAST_BURN|MOVE_HYDRO_CANNON)", text)
        return sorted(set(move_id(x) for x in found))

    # ------------------------------------------------------------ misc tables
    def abilities(self):
        text = self.d.read("src/data/text/abilities.h")
        descs = {m.group(1): m.group(2) for m in re.finditer(r"static const u8 (s\w+Description)\[\]\s*=\s*_\(\"(.*?)\"\)", text)}
        names = {k: c_string(v) for k, v in designated_entries(text, r"gAbilityNames\[[^\]]*\]\[[^\]]*\]\s*=")}
        dptr = {k: v.strip() for k, v in designated_entries(text, r"gAbilityDescriptionPointers\[[^\]]*\]\s*=")}
        out = []
        for k, n in names.items():
            if k == "ABILITY_NONE":
                continue
            out.append({"id": ability_id(k), "num": self.c[k], "name": titlecase(n), "description": descs.get(dptr.get(k), "")})
        out.sort(key=lambda a: a["num"])
        return out

    def natures(self):
        text = self.d.read("src/pokemon.c")
        m = re.search(r"sNatureStatTable\[[^\]]*\]\[[^\]]*\]\s*=\s*\{(.*?)\n\};", text, re.S)
        rows = re.findall(r"\[NATURE_(\w+)\]\s*=\s*\{([^}]*)\}", m.group(1))
        if not rows:
            rows = [(None, r) for r in re.findall(r"\{([^{}]*)\}", m.group(1))]
        # order of columns: Atk, Def, Speed, SpAtk, SpDef
        cols = ["atk", "def", "spe", "spa", "spd"]
        names_text = self.d.read("src/data/text/nature_names.h")
        name_by_const = {}
        for key, val in designated_entries(names_text, r"gNatureNamePointers\[[^\]]*\]\s*="):
            sym = val.strip()
            mm = re.search(rf"static const u8 {sym}\[\]\s*=\s*_\(\"(.*?)\"\)", names_text)
            name_by_const[key] = mm.group(1)
        order = sorted(name_by_const, key=lambda k: self.c[k])
        out = []
        for i, k in enumerate(order):
            vals = [int(x) for x in re.findall(r"-?\d+", rows[i][1])]
            up = next((cols[j] for j, v in enumerate(vals) if v > 0), None)
            down = next((cols[j] for j, v in enumerate(vals) if v < 0), None)
            out.append({"id": const_to_id(k, "NATURE_"), "num": i, "name": titlecase(name_by_const[k]), "increased": up, "decreased": down})
        return out

    def type_chart(self):
        text = self.d.read("src/battle_main.c")
        m = re.search(r"gTypeEffectiveness\[\d+\]\s*=\s*\{(.*?)\};", text, re.S)
        body = m.group(1)
        mul = {"TYPE_MUL_SUPER_EFFECTIVE": 2.0, "TYPE_MUL_NOT_EFFECTIVE": 0.5, "TYPE_MUL_NO_EFFECT": 0.0, "TYPE_MUL_NORMAL": 1.0}
        toks = [t.strip() for t in body.split(",") if t.strip()]
        entries, foresight = [], False
        i = 0
        while i + 2 < len(toks) + 1 and i < len(toks):
            a, b, x = toks[i:i + 3]
            i += 3
            if a == "TYPE_FORESIGHT":
                foresight = True
                continue
            if a == "TYPE_ENDTABLE":
                break
            entries.append({"attack": type_id(a), "defend": type_id(b), "multiplier": mul[x], "ignored_by_foresight": foresight})
        return entries
