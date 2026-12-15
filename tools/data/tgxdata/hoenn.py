"""Readers for the Hoenn decompilations: pret/pokeemerald and pret/pokeruby.

pokeemerald's files are laid out like pokefirered's, so most of the FRLG readers
(`pokemon.PokemonData`, `world.World`) are reused and only the differences are
overridden here. pokeruby (which builds both Ruby and Sapphire, selected with
`#ifdef RUBY` / `#ifdef SAPPHIRE`) is older and uses different file names and
struct shapes; its readers are the `flavor == "ruby"` branches below.

The output shapes match the FRLG readers, so `hoenn_build.py` can treat all three
games alike.
"""

import json
import re
from pathlib import Path

from .decomp import (Decomp, _strip_asm_comments, brace_list, c_string, const_to_id, designated_entries, match_brace, preprocess,
                     split_top, strip_c_comments, struct_fields, titlecase)
from .pokemon import EVO_METHODS, PokemonData, ability_id, item_id, move_id, species_id, type_id
from .sprites import read_indexed, read_jasc, write_indexed
from .world import World, default_moves

# version define -> (decomp flavour, wild-table label suffix or None)
VERSIONS = {
    "EMERALD": ("emerald", None),
    "RUBY": ("ruby", "_Ruby"),
    "SAPPHIRE": ("ruby", "_Sapphire"),
}


class HoennDecomp(Decomp):
    """A `Decomp` for pokeemerald (EMERALD) or pokeruby (RUBY / SAPPHIRE)."""

    def __init__(self, root, version):
        assert version in VERSIONS, version
        self.root = Path(root)
        self.version = version
        self.flavor, self.wild_suffix = VERSIONS[version]
        # pokeruby builds the English ROM with ENGLISH defined; REVISION stays 0 (v1.0).
        self.defines = {version, "ENGLISH"} if self.flavor == "ruby" else {version}
        self._consts = None
        self._cache = {}

    def read(self, rel, comments=False):
        """As `Decomp.read`, but tolerant of pokeruby's Latin-1 files and its asm `.if EXPR` blocks."""
        key = (rel, comments)
        if key not in self._cache:
            raw = self.path(rel).read_bytes()
            try:
                t = raw.decode("utf-8")
            except UnicodeDecodeError:
                t = raw.decode("latin-1")
            asm = rel.endswith((".inc", ".s"))
            if not comments:
                t = _strip_asm_comments(t) if asm else strip_c_comments(t)
            if asm:
                t = re.sub(r"(?m)^(\s*)\.if\s+(?!def|ndef)(.*)$", r"\1#if \2", t)
                t = re.sub(r"(?m)^(\s*)\.endc\b", r"\1.endif", t)
            t = preprocess(t, self.defines)
            if asm and rel != "constants/version.inc":
                t = self._apply_aliases(t)
            if self.flavor == "ruby":
                # pokeruby names machines ITEM_TM01_FOCUS_PUNCH; pokeemerald and pokefirered say ITEM_TM01.
                t = re.sub(r"\bITEM_(TM|HM)(\d\d)_[A-Z0-9_]+\b", r"ITEM_\1\2", t)
            self._cache[key] = t
        return self._cache[key]

    def consts_text_define(self, name):
        """The raw (preprocessed) value of a `#define` in include/constants, e.g. ROAMER_SPECIES -> 'SPECIES_LATIOS'."""
        for f in sorted((self.root / "include/constants").glob("*.h")):
            text = preprocess(strip_c_comments(f.read_text(encoding="utf-8", errors="replace")), self.defines)
            m = re.search(rf"^\s*#define\s+{name}\s+(\S+)", text, re.M)
            if m:
                return m.group(1)
        raise KeyError(name)

    def aliases(self):
        """pokeruby's per-version `.set NAME, VALUE` aliases (constants/version.inc): the trainer,
        species and item a shared script uses in this version, e.g. SPECIES_GROUDON_OR_KYOGRE."""
        if "aliases" not in self._cache:
            p = self.root / "constants/version.inc"
            text = self.read("constants/version.inc") if p.exists() else ""
            self._cache["aliases"] = dict(re.findall(r"^\s*\.(?:set|equiv)\s+(\w+)\s*,\s*(\w+)", text, re.M))
        return self._cache["aliases"]

    def _apply_aliases(self, text):
        al = self.aliases()
        if not al:
            return text
        rx = re.compile(r"\b(" + "|".join(sorted(map(re.escape, al), key=len, reverse=True)) + r")\b")
        return rx.sub(lambda m: al[m.group(1)], text)

    def script_blocks(self):
        """As `Decomp.script_blocks`, plus pokeruby's top-level data/*.inc (its item-ball scripts live there)."""
        if "blocks" in self._cache:
            return self._cache["blocks"]
        files = sorted((self.root / "data/maps").glob("*/scripts.inc")) + sorted((self.root / "data/scripts").glob("*.inc"))
        files += sorted(f for f in (self.root / "data").glob("*.inc") if f.name not in ("specials.inc", "script_cmd_table.inc"))
        files += [self.root / "data/event_scripts.s"]
        blocks, owner = {}, {}
        for f in files:
            rel = str(f.relative_to(self.root))
            label = None
            for line in self.read(rel).split("\n"):
                s = line.strip()
                if not s:
                    continue
                m = re.match(r"^([A-Za-z_]\w*)::?$", s)
                if m:
                    label = m.group(1)
                    blocks.setdefault(label, [])
                    owner[label] = rel
                    continue
                if label:
                    blocks[label].append(s)
        self._cache["blocks"] = blocks
        self._cache["block_owner"] = owner
        return blocks


def _c_str_concat(text):
    """All `"..."` pieces of a C string initializer, joined."""
    return "".join(re.findall(r'"((?:[^"\\]|\\.)*)"', text))


# ---------------------------------------------------------------- pokemon

class HoennPokemonData(PokemonData):
    def __init__(self, d: HoennDecomp):
        self.flavor = d.flavor
        super().__init__(d)

    def _load_species_list(self):
        if self.flavor == "emerald":
            return super()._load_species_list()
        c = self.c
        text = self.d.read("src/pokemon_1.c")
        table = text[text.index("gSpeciesToNationalPokedexNum[]"):]
        table = table[table.index("{"):table.index("};")]
        # One `NATIONAL_DEX_X,` per species, in species order starting at SPECIES_BULBASAUR (1).
        nat = re.findall(r"NATIONAL_DEX_(\w+)", table)
        by_value = {v: k for k, v in c.items() if k.startswith("SPECIES_") and isinstance(v, int)}
        self.natdex = {}
        for i, name in enumerate(nat, start=1):
            const = by_value.get(i)
            if const and c.get(f"NATIONAL_DEX_{name}", 0) > 0:
                self.natdex[const] = c[f"NATIONAL_DEX_{name}"]
        self.species_consts = sorted([k for k in self.natdex if not k.startswith("SPECIES_OLD_UNOWN")], key=lambda k: self.natdex[k])
        self.species_set = set(self.species_consts)

    def _text(self, emerald_rel, ruby_rel):
        return emerald_rel if self.flavor == "emerald" else ruby_rel

    def species_names(self):
        return self._names(self._text("src/data/text/species_names.h", "src/data/text/species_names_en.h"), "SPECIES_")

    def move_names(self):
        return self._names(self._text("src/data/text/move_names.h", "src/data/text/move_names_en.h"), "MOVE_")

    def species(self):
        c = self.c
        names = self.species_names()
        if self.flavor == "emerald":
            info = dict(designated_entries(self.d.read("src/data/pokemon/species_info.h"), r"gSpeciesInfo\[\]\s*="))
        else:
            info = dict(designated_entries(self.d.read("src/data/pokemon/base_stats.h"), r"gBaseStats\[\]\s*="))
        evo = dict(designated_entries(self.d.read("src/data/pokemon/evolution.h"), r"gEvolutionTable\[[^\]]*\]\[[^\]]*\]\s*="))
        deoxys = self._deoxys_stats() if self.flavor == "emerald" else None

        def val(v):
            v = v.strip()
            return int(v) if re.fullmatch(r"-?\d+", v) else c[v]

        out = []
        for const in self.species_consts:
            f = struct_fields(info[const])
            if "types" in f:
                types_raw, abil_raw, egg_raw = brace_list(f["types"]), brace_list(f["abilities"]), brace_list(f["eggGroups"])
                held_raw = (f.get("itemCommon", "ITEM_NONE"), f.get("itemRare", "ITEM_NONE"))
            else:  # pokeruby: type1/type2, ability1/2, eggGroup1/2, item1/2
                types_raw, abil_raw = [f["type1"], f["type2"]], [f["ability1"], f["ability2"]]
                egg_raw, held_raw = [f["eggGroup1"], f["eggGroup2"]], (f["item1"], f["item2"])
            types = []
            for t in types_raw:
                if type_id(t) not in types:
                    types.append(type_id(t))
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
            stats = {"hp": int(f["baseHP"]), "atk": int(f["baseAttack"]), "def": int(f["baseDefense"]),
                     "spa": int(f["baseSpAttack"]), "spd": int(f["baseSpDefense"]), "spe": int(f["baseSpeed"])}
            note = None
            if const == "SPECIES_DEOXYS":
                if deoxys:
                    stats, note = deoxys, "Speed Forme stats (Emerald; the sprite is still the Normal Forme)"
                else:
                    note = "Normal Forme stats (Ruby and Sapphire)"
            evolutions = []
            if const in evo:
                for e in brace_list("{" + evo[const] + "}"):
                    method, param, target = [x.strip() for x in brace_list(e)]
                    kind, cond = EVO_METHODS[method]
                    ev = {"to": species_id(target), "method": kind}
                    if kind == "level":
                        ev["level"] = int(param)
                    elif kind in ("item", "trade_item"):
                        ev["item"] = item_id(param)
                    elif kind == "beauty":
                        ev["beauty"] = int(param)
                    if cond:
                        ev["condition"] = cond
                    evolutions.append(ev)
            held = {k: item_id(v) for k, v in zip(("common", "rare"), held_raw) if v != "ITEM_NONE"}
            eggs = []
            for g in egg_raw:
                if const_to_id(g, "EGG_GROUP_") not in eggs:
                    eggs.append(const_to_id(g, "EGG_GROUP_"))
            rec = {
                "id": species_id(const), "dex": self.natdex[const], "name": titlecase(names[const]),
                "types": types, "base_stats": stats,
                "abilities": [ability_id(a) for a in abil_raw if a != "ABILITY_NONE"],
                "growth_rate": const_to_id(f["growthRate"], "GROWTH_"),
                "catch_rate": int(f["catchRate"]), "base_exp": int(f["expYield"]),
                "ev_yield": {k2: int(f[k1]) for k1, k2 in (
                    ("evYield_HP", "hp"), ("evYield_Attack", "atk"), ("evYield_Defense", "def"),
                    ("evYield_SpAttack", "spa"), ("evYield_SpDefense", "spd"), ("evYield_Speed", "spe")) if int(f[k1])},
                "female_percent": female_pct, "gender_ratio_byte": gbyte,
                "egg_groups": eggs, "egg_cycles": int(f["eggCycles"]),
                "base_friendship": val(f["friendship"]), "safari_flee_rate": int(f["safariZoneFleeRate"]),
                "held_items": held, "evolutions": evolutions,
            }
            if note:
                rec["note"] = note
            out.append(rec)
        return out

    # ------------------------------------------------------------ moves (only compared with shared/gen3)
    def move_battle_data(self):
        """id -> {type, power, accuracy, pp, priority, effect_chance}: what must match shared/gen3."""
        rel = self._text("src/data/battle_moves.h", "src/data/battle_moves.c")
        out = {}
        for key, body in designated_entries(self.d.read(rel), r"gBattleMoves\[[^\]]*\]\s*="):
            if key == "MOVE_NONE":
                continue
            f = struct_fields(body)
            out[move_id(key)] = {"type": type_id(f["type"]), "power": int(f["power"]), "accuracy": int(f["accuracy"]),
                                 "pp": int(f["pp"]), "priority": int(f["priority"]),
                                 "effect_chance": int(f["secondaryEffectChance"])}
        return out

    # ------------------------------------------------------------ learnsets
    def level_up(self):
        if self.flavor == "emerald":
            return super().level_up()
        text = self.d.read("src/data/pokemon/level_up_learnsets.h")
        arrays = {}
        for m in re.finditer(r"const u16 (\w+)\[\]\s*=\s*\{(.*?)\};", text, re.S):
            arrays[m.group(1)] = [(int(a), move_id(b)) for a, b in re.findall(r"LEVEL_UP_MOVE\(\s*(\d+)\s*,\s*(\w+)\s*\)", m.group(2))]
        ptr_text = self.d.read("src/data/pokemon/level_up_learnset_pointers.h")
        body = ptr_text[ptr_text.index("gLevelUpLearnsets[]"):]
        ptrs = re.findall(r"\b(g\w+LevelUpLearnset)\b", body[:body.index("};")])
        out = {}
        for const in self.species_consts:  # pointer index == species constant value
            out[species_id(const)] = arrays[ptrs[self.c[const]]]
        return out

    def tmhm_order(self):
        """['tm01', …, 'hm08'] with their move ids, in machine order."""
        if self.flavor == "emerald":
            text = self.d.read("include/constants/tms_hms.h")
            tms = re.findall(r"F\((\w+)\)", text[text.index("FOREACH_TM("):text.index("FOREACH_HM(")])
            hms = re.findall(r"F\((\w+)\)", text[text.index("FOREACH_HM("):])
            return [(f"tm{i:02d}", m.lower()) for i, m in enumerate(tms, 1)] + [(f"hm{i:02d}", m.lower()) for i, m in enumerate(hms, 1)]
        # pokeruby: TMHMMoves[] in src/party_menu.c, 50 TMs then 8 HMs.
        text = self.d.read("src/party_menu.c")
        start = text.index("{", text.index("TMHMMoves[]"))
        moves = [move_id(x.strip()) for x in split_top(text[start + 1:match_brace(text, start) - 1]) if x.strip()]
        return [(f"tm{i:02d}" if i <= 50 else f"hm{i - 50:02d}", m) for i, m in enumerate(moves, 1)]

    def tmhm(self):
        text = self.d.read("src/data/pokemon/tmhm_learnsets.h")
        out = {}
        if self.flavor == "emerald":
            by_move = {mv.upper(): item for item, mv in self.tmhm_order()}
            for key, val in designated_entries(text, r"gTMHMLearnsets\[[^\]]*\]\s*="):
                if key in self.species_set:
                    learn = re.findall(r"\.(\w+)\s*=\s*TRUE", val)
                    out[species_id(key)] = sorted((by_move[m] for m in learn), key=lambda x: (x[0] == "h", x))
        else:
            for key, val in designated_entries(text, r"gTMHMLearnsets\[\]\[2\]\s*="):
                if key in self.species_set:
                    out[species_id(key)] = [f"{k.lower()}{n}" for k, n in re.findall(r"TMHM\((TM|HM)(\d\d)_\w+\)", val)]
        return out

    def tutor(self):
        """(species -> tutor moves, tutor move order). Ruby and Sapphire have no move tutors."""
        if self.flavor != "emerald":
            return {}, []
        text = self.d.read("src/data/pokemon/tutor_learnsets.h")
        order = [move_id(v.strip()) for _, v in designated_entries(text, r"gTutorMoves\[[^\]]*\]\s*=")]
        out = {}
        for key, val in designated_entries(text, r"sTutorLearnsets\[\]\s*="):
            if key in self.species_set:
                out[species_id(key)] = [move_id("MOVE_" + m) for m in re.findall(r"TUTOR\((?:MOVE_)?(\w+)\)", val)]
        return out, order


# ---------------------------------------------------------------- world

class HoennWorld(World):
    def __init__(self, d: HoennDecomp):
        self.d = d
        self.flavor = d.flavor
        self.c = d.consts()
        self.maps = d.maps()
        self.items_json = self._items()

    def _items(self):
        """itemId -> {english, price, pocket, description_english}, the shape of FRLG's items.json."""
        if self.flavor == "emerald":
            text, desc_text = self.d.read("src/data/items.h"), self.d.read("src/data/text/item_descriptions.h")
            entries = [struct_fields(body) for _, body in designated_entries(text, r"gItems\[\]\s*=")]
        else:
            text, desc_text = self.d.read("src/data/items_en.h"), self.d.read("src/data/item_descriptions_en.h")
            start = text.index("{", text.index("gItems[]"))
            body = text[start + 1:match_brace(text, start) - 1]
            entries = [struct_fields(x.strip()[1:-1]) for x in split_top(body) if x.strip().startswith("{")]
        descs = {m.group(1): _c_str_concat(m.group(2)) for m in re.finditer(r"const u8 (\w+)\[\]\s*=\s*_\((.*?)\);", desc_text, re.S)}
        out = {}
        for f in entries:
            const = f["itemId"]
            out[const] = {"itemId": const, "english": c_string(f["name"]) or "", "price": int(f["price"]),
                          "pocket": f["pocket"], "description_english": descs.get(f.get("description", "").strip(), "")}
        return out

    # ------------------------------------------------------------ wild encounters
    def wild_tables(self):
        data = self.d.json("src/data/wild_encounters.json")
        group = data["wild_encounter_groups"][0]
        fields = {f["type"]: f for f in group["fields"]}
        suffix = self.d.wild_suffix
        out = []
        for enc in group["encounters"]:
            if suffix and not enc["base_label"].endswith(suffix):
                continue
            t = {"map": enc["map"], "label": enc["base_label"], "methods": {}}
            for ftype, key in (("land_mons", "land"), ("water_mons", "surf"), ("rock_smash_mons", "rock_smash")):
                if ftype in enc:
                    rates = fields[ftype]["encounter_rates"]
                    t["methods"][key] = {"encounter_rate": enc[ftype]["encounter_rate"],
                                         "slots": [dict(slot=i, species=species_id(m["species"]), min_level=m["min_level"],
                                                        max_level=m["max_level"], rate=rates[i]) for i, m in enumerate(enc[ftype]["mons"])]}
            if "fishing_mons" in enc:
                rates = fields["fishing_mons"]["encounter_rates"]
                mons = enc["fishing_mons"]["mons"]
                groups = fields["fishing_mons"]["groups"]
                for rod, idxs in groups.items():
                    # Slot rates in the json are cumulative per rod group in some versions: normalise to per-slot.
                    raw = [rates[i] for i in idxs]
                    t["methods"][rod] = {"encounter_rate": enc["fishing_mons"]["encounter_rate"],
                                         "slots": [dict(slot=n, species=species_id(mons[i]["species"]), min_level=mons[i]["min_level"],
                                                        max_level=mons[i]["max_level"], rate=r) for n, (i, r) in enumerate(zip(idxs, raw))]}
            out.append(t)
        return out

    def feebas(self):
        """Route 119's Feebas tiles (CheckFeebas in src/wild_encounter.c): {spots, chance_percent, min_level, max_level}."""
        text = self.d.read("src/wild_encounter.c")
        m = re.search(r"\{\s*(\d+)\s*,\s*(\d+)\s*,\s*SPECIES_FEEBAS\s*\}", text)
        spots = int(re.search(r"#define NUM_FEEBAS_SPOTS\s+(\d+)", text).group(1))
        # `if (Random() % 100 > 49) return FALSE;` -> Feebas on 50 of 100 rolls
        cut = int(re.search(r"Random\(\)\s*%\s*100\s*>\s*(\d+)\)", text).group(1))
        return {"spots": spots, "chance_percent": cut + 1, "min_level": int(m.group(1)), "max_level": int(m.group(2))}

    def roamer(self):
        """{species: [...], level, maps: [MAP_*]} from src/roamer.c (and pokeruby's ROAMER_SPECIES)."""
        text = self.d.read("src/roamer.c")
        level = int(re.search(r"(?:ROAMER->|roamer->)level\s*=\s*(\d+);", text).group(1))
        table = text[text.index("sRoamerLocations["):]
        table = table[:table.index("};")]
        if self.flavor == "emerald":
            maps = ["MAP_" + x for x in re.findall(r"MAP_NUM\(MAP_(\w+)\)", table)]
            species = sorted({species_id(x) for x in re.findall(r"species\s*=\s*(SPECIES_\w+);", text)})
        else:
            groups = self.d.json("data/maps/map_groups.json")
            g0 = groups[groups["group_order"][0]]
            by_name = {m["name"]: k for k, m in self.maps.items()}
            maps = [by_name[g0[int(x, 16)]] for x in re.findall(r"0x([0-9A-Fa-f]{2})", table) if x.upper() != "FF"]
            species = [species_id(self.d.consts_text_define("ROAMER_SPECIES"))]
        return {"species": species, "level": level, "maps": sorted(set(maps), key=maps.index)}

    # ------------------------------------------------------------ map scripts
    def script_events(self):
        ev = super().script_events()
        blocks = self.d.script_blocks()
        labels = self.map_labels()
        trade_ids = self._trade_index_names()
        for const, labs in labels.items():
            for l in labs:
                for line in blocks.get(l, []):
                    toks = re.split(r"[\s,]+", line.strip())
                    cmd, args = toks[0], toks[1:]
                    rec = {"map": const, "label": l}
                    # pokeruby: trades are selected by number (`setvar VAR_0x8008, 1`), Emerald by INGAME_TRADE_*.
                    if cmd == "setvar" and len(args) >= 2 and args[0] == "VAR_0x8008" and "Trade" in "".join(blocks.get(l, [])) \
                            and any("CreateInGameTradePokemon" in x or "GetInGameTradeSpeciesInfo" in x for x in blocks.get(l, [])):
                        if args[1].isdigit():
                            ev["trade"].append({**rec, "trade": trade_ids[int(args[1])]})
                    # Emerald one-time tutors: `setvar VAR_0x8005, TUTOR_MOVE_X`
                    elif cmd == "setvar" and len(args) >= 2 and args[0] == "VAR_0x8005" and args[1].startswith("TUTOR_MOVE_"):
                        ev["tutor"].append({**rec, "tutor": "MOVETUTOR_" + args[1][len("TUTOR_MOVE_"):]})
                    elif cmd == "trainerbattle" and len(args) >= 2 and args[0].startswith("TRAINER_BATTLE_"):
                        # pokeruby spells every battle `trainerbattle TRAINER_BATTLE_<TYPE>, TRAINER_X, …`, and both
                        # decomps' multi battles do; the base scan took the type for the trainer.
                        ev["trainer"].append({**rec, "trainer": args[1], "command": cmd})
        ev["trainer"] = [e for e in ev["trainer"] if not e["trainer"].startswith("TRAINER_BATTLE_")]
        for e in ev["item"]:  # hidden items come from map.json, which read() doesn't normalize
            e["item"] = re.sub(r"^ITEM_(TM|HM)(\d\d)_\w+$", r"ITEM_\1\2", e["item"])
        return ev

    def _trade_index_names(self):
        """pokeruby: trade index -> a synthetic INGAME_TRADE_<species> name (the table is positional)."""
        if self.flavor == "emerald":
            return {}
        return {i: "INGAME_TRADE_" + t["species"].upper() for i, t in enumerate(self.trades_raw())}

    def trades_raw(self):
        """In-game trades in table order: {key, species, requested, nickname, ot_name, ot_id, held_item, ivs, ability_num, personality}."""
        out = []
        if self.flavor == "emerald":
            for key, body in designated_entries(self.d.read("src/data/trade.h"), r"sIngameTrades\[\]\s*="):
                f = struct_fields(body)
                out.append({"key": key, "species": species_id(f["species"]), "requested": species_id(f["requestedSpecies"]),
                            "nickname": c_string(f["nickname"]), "ot_name": c_string(f["otName"]), "ot_id": int(f["otId"]),
                            "held_item": None if f["heldItem"] == "ITEM_NONE" else item_id(f["heldItem"]),
                            "ivs": [int(x) for x in brace_list(f["ivs"])], "ability_num": int(f["abilityNum"]),
                            "personality": int(f["personality"], 0)})
            return out
        text = self.d.read("src/trade.c")
        start = text.index("{", text.index("gIngameTrades[]"))
        body = text[start + 1:match_brace(text, start) - 1]
        for entry in [x for x in split_top(body) if x.strip().startswith("{")]:
            v = split_top(entry.strip()[1:-1])
            # name, species, 6 ivs, abilityNum, otId, 5 conditions, personality, heldItem, mailNum, otName, otGender, sheen, requestedSpecies
            sp = species_id(v[1])
            out.append({"key": "INGAME_TRADE_" + sp.upper(), "species": sp, "requested": species_id(v[-1]),
                        "nickname": c_string(v[0]), "ot_name": c_string(v[18]), "ot_id": int(v[9], 0),
                        "held_item": None if v[16] == "ITEM_NONE" else item_id(v[16]),
                        "ivs": [int(x) for x in v[2:8]], "ability_num": 1 if v[8] == "TRUE" else int(v[8]) if v[8].isdigit() else 0,
                        "personality": int(v[15], 0)})
        return out

    def battle_frontier_tutors(self):
        """Emerald's Battle Frontier tutors (Lounge 7): [{label, move_name, bp}] from their per-move scripts."""
        if self.flavor != "emerald":
            return []
        out = []
        for label, lines in self.d.script_blocks().items():
            m = re.match(r"BattleFrontier_Lounge7_EventScript_(\w+)$", label)
            if not m:
                continue
            cost = next((int(x.split(",")[1]) for x in lines if re.match(r"setvar VAR_0x8008,\s*\d+$", x)), None)
            if m and cost is not None:
                out.append({"label": label, "move_name": m.group(1), "bp": cost})
        return out

    # ------------------------------------------------------------ trainers
    def trainers(self, species_names_raw, level_up, species_by_id):
        if self.flavor == "emerald":
            return super().trainers(species_names_raw, level_up, species_by_id)
        return self._ruby_trainers(species_names_raw, level_up, species_by_id)

    def _ruby_trainers(self, species_names_raw, level_up, species_by_id):
        tp_text = self.d.read("src/data/trainer_parties.h")
        parties = {}
        for m in re.finditer(r"const struct (TrainerMon\w+) (\w+)\[\]\s*=\s*\{", tp_text):
            i = tp_text.index("{", m.end() - 1)
            body = tp_text[i:match_brace(tp_text, i)]
            mons = []
            for x in brace_list(body):
                x = x.strip()
                if not x.startswith("{"):
                    continue
                inner = x[1:-1]
                f = {}
                mv = re.search(r"\.moves\s*=\s*\{?([^}]*?)\}?\s*$", inner, re.S)
                if mv:
                    f["moves"] = "{" + mv.group(1) + "}"
                    inner = inner[:mv.start()]
                f.update(struct_fields(inner))
                mons.append(f)
            parties[m.group(2)] = mons
        cls_text = self.d.read("src/data/text/trainer_class_names_en.h")
        cls_list = [c_string(x) for x in re.findall(r'_\("[^"]*"\)', cls_text[cls_text.index("gTrainerClassNames"):])]
        cls_by_value = {}
        for k, v in self.c.items():
            if k.startswith("TRAINER_CLASS_") and isinstance(v, int) and v < len(cls_list) and not k.startswith("TRAINER_CLASS_NAME"):
                cls_by_value.setdefault(k, cls_list[v])
        out = {}
        for key, body in designated_entries(self.d.read("src/data/trainers_en.h"), r"gTrainers\[\]\s*="):
            if key == "TRAINER_NONE":
                continue
            f = struct_fields(body)
            pm = re.search(r"\.party\s*=\s*\{\s*\.\w+\s*=\s*(\w+)\s*\}", body)
            if not pm or not parties.get(pm.group(1)):
                continue
            name = c_string(f.get("trainerName", '_("")')) or ""
            out[key] = self._party_record(key, f, name, parties[pm.group(1)], species_names_raw, level_up, species_by_id,
                                          cls_by_value.get(f["trainerClass"], ""))
        return out

    def _party_record(self, key, f, name, party, species_names_raw, level_up, species_by_id, class_name):
        """Gen 3 CreateNPCTrainerParty personality → ability/nature/gender, as World.trainers does."""
        gender_female = "F_TRAINER_FEMALE" in f.get("encounterMusic_gender", "")
        double = f.get("doubleBattle", "FALSE") == "TRUE"
        name_hash, mons = 0, []
        for mon in party:
            sp_const = mon["species"]
            sp = species_id(sp_const)
            lvl = int(mon.get("lvl") or mon["level"])
            pers = 0x80 if double else (0x78 if gender_female else 0x88)
            name_hash += sum(self.encode(name))
            name_hash += sum(self.encode(species_names_raw[sp_const]))
            pers = (pers + (name_hash << 8)) & 0xFFFFFFFF
            if "moves" in mon:
                moves, custom = [move_id(x) for x in brace_list(mon["moves"]) if x != "MOVE_NONE"], True
            else:
                moves, custom = default_moves(level_up.get(sp, []), lvl), False
            spec = species_by_id[sp]
            abil = spec["abilities"][pers & 1] if len(spec["abilities"]) > 1 else spec["abilities"][0]
            gb = spec["gender_ratio_byte"]
            gender = None if gb == 255 else ("male" if gb == 0 else "female" if gb == 254 else ("female" if gb > (pers & 0xFF) else "male"))
            rec = {"species": sp, "level": lvl, "moves": moves, "moves_custom": custom,
                   "iv": int(mon["iv"]) * 31 // 255, "ability": abil, "nature_index": pers % 25, "gender": gender}
            if mon.get("heldItem", "ITEM_NONE") != "ITEM_NONE":
                rec["held_item"] = item_id(mon["heldItem"])
            mons.append(rec)
        cls = f["trainerClass"]
        return {"id": const_to_id(key, "TRAINER_"), "class": const_to_id(cls, "TRAINER_CLASS_"),
                "class_name": titlecase(class_name.replace("{PKMN}", "PKMN")), "name": titlecase(name),
                "double_battle": double, "items": [item_id(x) for x in brace_list(f.get("items", "{}")) if x != "ITEM_NONE"],
                "party": mons}


# ---------------------------------------------------------------- sprites

def _first(*paths):
    for p in paths:
        if p.exists():
            return p
    raise SystemExit(f"missing sprite file {paths[0]}")


def build_hoenn_sprites(d: HoennDecomp, species_consts, out_dir, emerald: HoennDecomp):
    """Front sprite (first 64x64 frame) and party icon (first 32x32 frame) for every species.

    Folders come from pokeemerald's front-pic and icon tables; Ruby and Sapphire read
    the same folder names from pokeruby's own graphics, which hold the R/S art.
    """
    eroot = emerald.root
    gfx = emerald.read("src/data/graphics/pokemon.h")
    sym_path = {m.group(1): m.group(2) for m in re.finditer(r"const u\d+ (\w+)\[\]\s*=\s*INC(?:GFX|BIN)_U\d+\(\s*\"([^\"]+)\"", gfx)}
    front_tbl = dict(re.findall(r"SPECIES_SPRITE\((\w+),\s*(\w+)\)", emerald.read("src/data/pokemon_graphics/front_pic_table.h")))
    icon_text = emerald.read("src/pokemon_icon.c")
    icon_tbl = dict(re.findall(r"\[SPECIES_(\w+)\]\s*=\s*(gMonIcon_\w+)", icon_text))
    icon_idx = {}
    for m in re.finditer(r"\[(SPECIES_\w+)\]\s*=\s*(\d+)", icon_text[icon_text.index("gMonIconPaletteIndices"):]):
        icon_idx.setdefault(m.group(1), int(m.group(2)))
    root = d.root
    pal_dir = root / "graphics/pokemon/icon_palettes"
    icon_pals = [read_jasc(pal_dir / f"icon_palette_{i}.pal") if pal_dir.exists() else read_jasc(root / f"graphics/pokemon_icon_palettes/{i}.pal")
                 for i in range(3)]
    out = {}
    for const in species_consts:
        name = const[len("SPECIES_"):]
        sid = name.lower()
        sym = front_tbl[name]
        folder = Path(sym_path.get(sym) or sym_path[sym.replace("gMonFrontPic_", "gMonStillFrontPic_")]).parent
        icon_rel = Path(sym_path[icon_tbl[name]]).with_suffix("").with_suffix(".png")
        # pokeruby keeps forms flat (unown/front_a.png, castform/front_normal_form.png) where pokeemerald nests them.
        up, form = root / folder.parent, folder.name
        front = _first(root / folder / "front.png", up / f"front_{form}.png", up / f"front_{form}_form.png",
                       root / folder / "front_normal_form.png", root / folder / "normal" / "front.png")
        pal = _first(root / folder / "normal.pal", up / "normal.pal", up / f"{form}_form.pal", root / folder / "normal_form.pal", root / folder / "normal" / "normal.pal")
        icon = _first(root / icon_rel, root / folder / "icon.png", up / f"icon_{icon_rel.parent.name}.png", up / "icon.png")
        _, _, px, _ = read_indexed(front)
        write_indexed(Path(out_dir) / "front" / f"{sid}.png", 64, 64, px[:64], read_jasc(pal))
        _, _, ipx, _ = read_indexed(icon)
        write_indexed(Path(out_dir) / "icon" / f"{sid}.png", 32, 32, ipx[:32], icon_pals[icon_idx.get(const, 0)])
        out[sid] = {"front": f"front/{sid}.png", "icon": f"icon/{sid}.png"}
    return out


