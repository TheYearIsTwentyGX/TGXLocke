"""Maps, wild encounters, trainers and everything the map scripts hand out."""

import re
from collections import defaultdict

from .decomp import Decomp, match_brace, brace_list, c_string, const_to_id, designated_entries, struct_fields, titlecase
from .pokemon import item_id, move_id, species_id

VERSION_SUFFIX = {"FIRERED": "_FireRed", "LEAFGREEN": "_LeafGreen"}


def map_id(const):
    """MAP_MT_MOON_B1F -> 'mt_moon_b1f'."""
    return const_to_id(const, "MAP_")


def camel_words(s):
    """'CeladonCity_DepartmentStore_2F' -> 'Celadon City Department Store 2F'."""
    parts = []
    for chunk in s.split("_"):
        parts.extend(re.findall(r"[A-Z]{2,}\d+[A-Z]?(?![a-z])|[A-Z]\d+[A-Z](?![a-z])|\d+[A-Z]?(?![a-z])|[A-Z]+(?=[A-Z][a-z]|\d|$)|[A-Z]?[a-z]+|[A-Z]+|\d+", chunk))
    return " ".join(parts)


class World:
    def __init__(self, d: Decomp):
        self.d = d
        self.c = d.consts()
        self.maps = d.maps()
        self.items_json = {it["itemId"]: it for it in d.json("src/data/items.json")["items"]}

    # ------------------------------------------------------------ wild encounters
    def wild_tables(self):
        """List of raw tables for this version: {map, label, methods:{...}}."""
        data = self.d.json("src/data/wild_encounters.json")
        group = data["wild_encounter_groups"][0]
        fields = {f["type"]: f for f in group["fields"]}
        suffix = VERSION_SUFFIX[self.d.version]
        out = []
        for enc in group["encounters"]:
            if not enc["base_label"].endswith(suffix):
                continue
            t = {"map": enc["map"], "label": enc["base_label"], "methods": {}}
            for ftype, key in (("land_mons", "land"), ("water_mons", "surf"), ("rock_smash_mons", "rock_smash")):
                if ftype in enc:
                    rates = fields[ftype]["encounter_rates"]
                    t["methods"][key] = {
                        "encounter_rate": enc[ftype]["encounter_rate"],
                        "slots": [dict(slot=i, species=species_id(m["species"]), min_level=m["min_level"], max_level=m["max_level"], rate=rates[i])
                                  for i, m in enumerate(enc[ftype]["mons"])],
                    }
            if "fishing_mons" in enc:
                rates = fields["fishing_mons"]["encounter_rates"]
                mons = enc["fishing_mons"]["mons"]
                for rod, idxs in fields["fishing_mons"]["groups"].items():
                    t["methods"][rod] = {
                        "encounter_rate": enc["fishing_mons"]["encounter_rate"],
                        "slots": [dict(slot=n, species=species_id(mons[i]["species"]), min_level=mons[i]["min_level"], max_level=mons[i]["max_level"], rate=rates[i])
                                  for n, i in enumerate(idxs)],
                    }
            out.append(t)
        return out

    def unown_letters(self):
        """Tanoby chamber map const -> per-land-slot Unown letter."""
        text = self.d.read("src/wild_encounter.c")
        m = re.search(r"sUnownLetterSlots\[\]\[[^\]]*\]\s*=\s*\{(.*?)\};", text, re.S)
        rows = [[int(x) for x in re.findall(r"\d+", r)] for r in re.findall(r"\{([^{}]*)\}", m.group(1))]
        groups = self.d.json("data/maps/map_groups.json")
        chambers = []
        for g in groups["group_order"]:
            for name in groups[g]:
                if name.startswith("SevenIsland_TanobyRuins_") and name.endswith("Chamber"):
                    chambers.append(name)
        letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ!?"
        by_name = {m["name"]: k for k, m in self.maps.items()}
        return {by_name[ch]: [letters[i] for i in rows[n]] for n, ch in enumerate(chambers)}

    # ------------------------------------------------------------ map scripts
    def map_labels(self):
        """map const -> list of script labels that run on that map."""
        self.d.script_blocks()
        owner = self.d._cache["block_owner"]
        by_file = defaultdict(list)
        for label, f in owner.items():
            by_file[f].append(label)
        out = {}
        referenced = {}
        for const, m in self.maps.items():
            refs = set()
            for key in ("object_events", "bg_events", "coord_events"):
                for ev in m.get(key) or []:
                    if ev.get("script") and ev["script"] != "0x0":
                        refs.add(ev["script"])
            referenced[const] = refs
        ref_elsewhere = defaultdict(set)
        for const, refs in referenced.items():
            for r in refs:
                ref_elsewhere[r].add(const)
        for const, m in self.maps.items():
            # A label defined in this map's file but placed only on another map's
            # objects belongs to that other map (e.g. MtEmber_RubyPath_B5F_EventScript_Ruby).
            own = [l for l in by_file.get(f"data/maps/{m['name']}/scripts.inc", [])
                   if not (ref_elsewhere.get(l) and const not in ref_elsewhere[l])]
            entry = set(own) | referenced[const]
            labels = []
            seen = set()
            for l in sorted(entry):
                # follow into shared scripts (data/scripts, event_scripts) but not into other maps
                for r in self.d.reachable(l, stop=lambda x: owner.get(x, "").startswith("data/maps/") and x not in own):
                    o = owner.get(r, "")
                    if r in seen:
                        continue
                    if o.startswith("data/maps/") and r not in own and r not in entry:
                        continue
                    if r.startswith("EventScript_") and o == "data/event_scripts.s":
                        # generic helpers shared by every map (heal, pc, ...)
                        continue
                    seen.add(r)
                    labels.append(r)
            out[const] = labels
        return out

    def script_events(self):
        """Scan every map's scripts for things the app cares about."""
        blocks = self.d.script_blocks()
        labels = self.map_labels()
        ev = defaultdict(list)
        object_scripts = {}
        for const, m in self.maps.items():
            for o in m.get("object_events") or []:
                object_scripts.setdefault(const, {})[o.get("script")] = o
        for const, labs in labels.items():
            for l in labs:
                lines = blocks.get(l, [])
                for i, line in enumerate(lines):
                    toks = re.split(r"[\s,]+", line.strip())
                    cmd, args = toks[0], toks[1:]
                    rec = {"map": const, "label": l}
                    if cmd == "setwildbattle" and args[0].startswith("SPECIES_"):
                        ev["static"].append({**rec, "species": species_id(args[0]), "level": int(args[1]) if args[1].isdigit() else args[1]})
                    elif cmd == "seteventmon":
                        ev["static_event"].append({**rec, "species": species_id(args[0]), "level": int(args[1]) if args[1].isdigit() else args[1]})
                    elif cmd == "givemon":
                        ev["givemon"].append({**rec, "species": args[0], "level": int(args[1]) if args[1].isdigit() else args[1]})
                    elif cmd == "giveegg":
                        ev["egg"].append({**rec, "species": species_id(args[0])})
                    elif cmd.startswith("trainerbattle"):
                        tr = next((a for a in args if a.startswith("TRAINER_")), None)
                        if tr:
                            ev["trainer"].append({**rec, "trainer": tr, "command": cmd})
                    elif cmd in ("giveitem", "additem", "giveitem_msg", "finditem"):
                        item = next((a for a in args if a.startswith("ITEM_")), None)
                        if not item:
                            continue
                        qty = 1
                        rest = args[args.index(item) + 1:]
                        if rest and rest[0].isdigit():
                            qty = int(rest[0])
                        hint = None
                        if cmd == "giveitem_msg":
                            hint = args[0]
                        kind = "item_ball" if cmd == "finditem" else "gift"
                        ev["item"].append({**rec, "item": item, "quantity": qty, "kind": kind, "text": hint})
                    elif cmd == "pokemart":
                        mart = args[0]
                        items = [ln.split()[1] for ln in blocks.get(mart, []) if ln.startswith(".2byte ITEM_") and ln.split()[1] != "ITEM_NONE"]
                        ev["mart"].append({**rec, "mart": mart, "items": items})
                    elif cmd == "setvar" and len(args) >= 2 and args[1].startswith("MOVETUTOR_"):
                        ev["tutor"].append({**rec, "tutor": args[1]})
                    elif cmd == "setvar" and len(args) >= 2 and args[1].startswith("INGAME_TRADE_"):
                        ev["trade"].append({**rec, "trade": args[1]})
        # hidden items from bg_events
        for const, m in self.maps.items():
            for b in m.get("bg_events") or []:
                if b["type"] == "hidden_item":
                    ev["item"].append({"map": const, "label": b["flag"], "item": b["item"], "quantity": int(b.get("quantity", 1)),
                                       "kind": "hidden", "text": None, "x": b["x"], "y": b["y"]})
        return ev

    # ------------------------------------------------------------ game corner
    def prize_room(self):
        """Celadon Game Corner prizes: [{kind, species|item, coins, level?}]."""
        blocks = self.d.script_blocks()
        prefix = "CeladonCity_GameCorner_PrizeRoom_EventScript_"
        out = []
        give_level = {}
        for l, lines in blocks.items():
            if not l.startswith(prefix):
                continue
            for ln in lines:
                m = re.match(r"case (SPECIES_\w+),\s*(\w+)", ln)
                if m:
                    target = blocks.get(m.group(2), [])
                    for t in target:
                        mm = re.match(r"givemon VAR_TEMP_1, (\d+)", t)
                        if mm:
                            give_level[m.group(1)] = int(mm.group(1))
        for l, lines in blocks.items():
            if not l.startswith(prefix):
                continue
            prize = coins = None
            for ln in lines:
                m = re.match(r"setvar VAR_TEMP_1, ((SPECIES|ITEM)_\w+)", ln)
                if m:
                    prize = m.group(1)
                m = re.match(r"setvar VAR_TEMP_2, (\d+)", ln)
                if m:
                    coins = int(m.group(1))
            if prize and coins:
                if prize.startswith("SPECIES_"):
                    out.append({"kind": "pokemon", "species": species_id(prize), "level": give_level.get(prize), "coins": coins})
                else:
                    out.append({"kind": "item", "item": item_id(prize), "coins": coins})
        return out

    # ------------------------------------------------------------ trainers
    def charmap(self):
        if "_charmap" in self.__dict__:
            return self.__dict__["_charmap"]
        cm = {}
        for line in self.d.path("charmap.txt").read_text(encoding="utf-8").split("\n"):
            m = re.match(r"^'(.+?)'\s*=\s*([0-9A-Fa-f]{2})\s*$", line)
            if m and len(m.group(1)) == 1 or (m and m.group(1) == "\\'"):
                cm.setdefault(m.group(1).replace("\\'", "'"), int(m.group(2), 16))
        self.__dict__["_charmap"] = cm
        return cm

    def encode(self, s):
        cm = self.charmap()
        return [cm[ch] for ch in s]

    def trainers(self, species_names_raw, level_up, species_by_id):
        """All trainers with fully resolved parties."""
        c = self.c
        tp_text = self.d.read("src/data/trainer_parties.h")
        parties = {}
        for m in re.finditer(r"static const struct (TrainerMon\w+) (\w+)\[\]\s*=\s*\{", tp_text):
            i = tp_text.index("{", m.end() - 1)
            body = tp_text[i:match_brace(tp_text, i)]
            mons = [struct_fields(x.strip()[1:-1]) for x in brace_list(body) if x.strip().startswith("{")]
            parties[m.group(2)] = mons
        cls_names = {}
        for k, v in designated_entries(self.d.read("src/data/text/trainer_class_names.h"), r"gTrainerClassNames\[\]\[[^\]]*\]\s*="):
            cls_names[k] = c_string(v)
        out = {}
        for key, body in designated_entries(self.d.read("src/data/trainers.h"), r"gTrainers\[\]\s*="):
            if key == "TRAINER_NONE":
                continue
            f = struct_fields(body)
            pm = re.search(r"(NO_ITEM_DEFAULT_MOVES|NO_ITEM_CUSTOM_MOVES|ITEM_DEFAULT_MOVES|ITEM_CUSTOM_MOVES)\((\w+)\)", body)
            if not pm:
                continue
            party_sym = pm.group(2)
            if not parties.get(party_sym):
                continue
            name = c_string(f.get("trainerName", '_("")')) or ""
            gender_female = "F_TRAINER_FEMALE" in f.get("encounterMusic_gender", "")
            double = f.get("doubleBattle", "FALSE") == "TRUE"
            name_hash = 0
            mons = []
            for mon in parties[party_sym]:
                sp_const = mon["species"]
                sp = species_id(sp_const)
                lvl = int(mon["lvl"])
                iv_raw = int(mon["iv"])
                pers = 0x80 if double else (0x78 if gender_female else 0x88)
                name_hash += sum(self.encode(name))
                name_hash += sum(self.encode(species_names_raw[sp_const]))
                pers = (pers + (name_hash << 8)) & 0xFFFFFFFF
                if "moves" in mon:
                    moves = [move_id(x) for x in brace_list(mon["moves"]) if x != "MOVE_NONE"]
                    custom = True
                else:
                    moves = default_moves(level_up.get(sp, []), lvl)
                    custom = False
                spec = species_by_id[sp]
                abil = spec["abilities"][pers & 1] if len(spec["abilities"]) > 1 else spec["abilities"][0]
                gb = spec["gender_ratio_byte"]
                gender = None if gb == 255 else ("male" if gb == 0 else "female" if gb == 254 else ("female" if gb > (pers & 0xFF) else "male"))
                rec = {"species": sp, "level": lvl, "moves": moves, "moves_custom": custom,
                       "iv": iv_raw * 31 // 255, "ability": abil, "nature_index": pers % 25, "gender": gender}
                if mon.get("heldItem", "ITEM_NONE") != "ITEM_NONE":
                    rec["held_item"] = item_id(mon["heldItem"])
                mons.append(rec)
            items = [item_id(x) for x in brace_list(f.get("items", "{}")) if x != "ITEM_NONE"]
            cls = f["trainerClass"]
            out[key] = {
                "id": const_to_id(key, "TRAINER_"),
                "class": const_to_id(cls, "TRAINER_CLASS_"),
                "class_name": titlecase((cls_names.get(cls) or "").replace("{PKMN}", "PKMN")),
                "name": titlecase(name),
                "double_battle": double,
                "items": items,
                "party": mons,
            }
        return out


def default_moves(learnset, level):
    """Gen 3 default moveset: replay the level-up learnset up to `level`."""
    moves = []
    for lvl, mv in learnset:
        if lvl > level:
            break
        if mv in moves:
            continue
        if len(moves) == 4:
            moves.pop(0)
        moves.append(mv)
    return moves
