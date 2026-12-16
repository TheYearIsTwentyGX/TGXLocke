"""Black, White, Black 2 and White 2: every trainer, item placement and shop, by place.

Black 2 and White 2 (pokebw2's ``res/field``): each zone has a header (its place and scripts file),
an events file (its NPCs, with trainers and item balls named by their scripts, and its hidden-item
spots) and a script file (gifts and shops). The ROM's own tables say what a ball holds
(``global_item_ball.s``, ``global_hidden_item.s``) and what each Poké Mart sells (``shops.json``).

Black and White (pokeblack's archives): the same record layouts, read straight from the cartridge's
files. ``a/0/1/2`` holds the zone headers, ``a/1/2/5`` the zones' events, ``a/0/5/7`` the scripts, and
``a/0/0/2`` the text (place, class and trainer names). A ball's item comes from the script archive's
item-ball entry, which is parsed with the command numbers Black 2's decompilation documents
(``tools/script/field_commands.json``) after checking that Black uses the same ones.

Trainer natures (Black 2 and White 2): ``TrainerUtil_LoadParty`` in ``src/pml/pml_trainer_tool.c``
seeds a 64-bit linear congruential generator (``MATH_Rand32``, in ``lib/nitro/include/nitro/math.h``)
with ``difficulty + level + species + trainerId``, steps it ``trainerClass`` times for a 16-bit value
``r``, and builds the personality value ``(r << 8) + pidBase``. ``pidBase`` is 0x78 for a female
trainer class and 0x88 for a male one, then changed by a Pokémon that asks for a sex or an ability
(and, by a bug the decompilation documents and keeps, never reset for the next Pokémon). The nature is
``(pid >> 8) % 25`` (``TrainerUtil_SetupPkm``). Black and White's decompilation does not cover this
routine yet; its trainer archives have the same record layout, so the same inputs are used there and
the data says so. Standard library only.
"""

import json
import re
import struct
from collections import OrderedDict

# ------------------------------------------------------------------ natures

MUL = (1566083941 << 32) + 1812433253
ADD = 2531011
MASK64 = (1 << 64) - 1
PID_BASE = {"female": 0x78, "male": 0x88}


def personality_roll(seed, steps):
    """``rnd`` after the class loop: the seed itself when the class number is 0, else the last ``MATH_Rand32(ctx, 0x10000)``."""
    x, rnd = seed & MASK64, seed & 0xFFFFFFFF
    for _ in range(steps):
        x = (MUL * x + ADD) & MASK64
        rnd = ((x >> 32) * 0x10000) >> 32
    return rnd


def trainer_party_pids(trainer_num, class_num, female_class, party, ratios):
    """The personality value of each party member, as TrainerUtil_LoadParty gives it.

    ``party``: ``[{species_num, level, difficulty, gender_ability}]``; ``ratios``: species number → its sex ratio byte
    (0 male only, 254 female only, 255 genderless). ``pidBase`` carries over from one Pokémon to the next."""
    base = PID_BASE["female" if female_class else "male"]
    out = []
    for m in party:
        ga = m["gender_ability"]
        sex, ability = ga & 0xF, (ga & 0xF0) >> 4
        if ga:
            if sex:
                base = ratios[m["species_num"]] + (2 if sex == 1 else -2)
            if ability == 1:
                base &= ~1
            elif ability == 2:
                base |= 1
        rnd = personality_roll(m["difficulty"] + m["level"] + m["species_num"] + trainer_num, class_num)
        out.append((((rnd << 8) + base) & 0xFFFFFFFF))
    return out


def nature_of(pid, natures):
    return natures[(pid >> 8) % 25]


def gender_of(pid, ratio):
    """'male', 'female' or None, as the personal-data sex ratio byte and the PID's low byte decide."""
    if ratio == 255:
        return None
    if ratio == 254:
        return "female"
    if ratio == 0:
        return "male"
    return "female" if (pid & 0xFF) < ratio else "male"


# ------------------------------------------------------------------ Black 2 and White 2

def read_constants(text, prefix):
    out, n = OrderedDict(), 0
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if "=" in line:
            line, num = (x.strip() for x in line.split("="))
            n = int(num, 0)
        out[line] = n
        n += 1
    return out


def class_sex(c_source):
    """TRAINER_CLASS_* → 0 (male) or 1 (female), from TRAINER_CLASS_RESOURCES in pml_trainer_tool.c."""
    return {m[0]: int(m[1]) for m in re.findall(r"\[(TRAINER_CLASS_\w+)\] = \{ \w+, (\d+),", c_source)}


class BW2Field:
    def __init__(self, r):
        from . import gen5 as G
        self.r = r
        self.zone_names = G.zone_names(r)
        self.zones = {z: r.json(f"res/field/zones/{z}.json") for z in self.zone_names}
        self.events = {z: r.json(f"res/field/events/{z}.json") for z in self.zone_names}
        self.places = {}
        for n in G.listdir(r, "res/field/places"):
            if n.endswith(".json") and "schema" not in n:
                self.places[n[:-5]] = r.json(f"res/field/places/{n}")["name"]
        self.trainer_nums = read_constants(r.read_text("generated/trainers.txt"), "TRAINER_")
        self.class_nums = read_constants(r.read_text("generated/trainer_classes.txt"), "TRAINER_CLASS_")
        self.class_sex = class_sex(r.read_text("src/pml/pml_trainer_tool.c"))
        self.items_by_num = {}
        for c, n in read_constants(r.read_text("generated/items.txt"), "ITEM_").items():
            self.items_by_num[n] = c[5:].lower()
        self.zone_scripts = {z: r.read_text(f"res/field/scripts/{self.zones[z]['scripts'].removeprefix('SCRIPTS_').lower()}.s")
                             for z in self.zone_names}

    def place_name(self, zone):
        return self.places.get(self.zones[zone]["place"].removeprefix("PLACE_").lower(), self.zones[zone]["place"])

    def trainer_file(self, const):
        return const.removeprefix("TRAINER_").lower()

    def trainer(self, const):
        return self.r.json(f"res/trainers/data/{self.trainer_file(const)}.json")

    def class_name(self, const):
        return self.r.json(f"res/trainers/classes/{const.removeprefix('TRAINER_CLASS_').lower()}.json")["name"]

    def npc_trainers(self):
        """``[(zone, trainer const)]`` of every trainer NPC, in zone order (a pair's second member is the same record)."""
        out = []
        for z in self.zone_names:
            for n in self.events[z]["npcs"]:
                s = n["script"]
                if isinstance(s, dict) and "trainer" in s:
                    out.append((z, s["trainer"]))
        return out

    def script_trainers(self):
        """``[(zone, trainer const)]`` of every battle a script starts (CallTrainerBattle), which no NPC stands for."""
        out = []
        for z in self.zone_names:
            for m in re.finditer(r"CallTrainerBattle (TRAINER_\w+)", self.zone_scripts[z]):
                out.append((z, m.group(1)))
        return out

    def global_entries(self, name, pattern_item, pattern_qty):
        """A global script file's entries: ``{label: (item const or number, quantity)}``."""
        text = self.r.read_text(f"res/field/scripts/global_{name}.s")
        out, label = OrderedDict(), None
        for line in text.splitlines():
            m = re.match(r"^(\w+):$", line)
            if m:
                label = m.group(1)
                continue
            mi = re.match(pattern_item, line)
            if mi and label:
                out.setdefault(label, [mi.group(1), 1])
            mq = re.match(pattern_qty, line)
            if mq and label in out:
                out[label][1] = int(mq.group(1))
        return {k: tuple(v) for k, v in out.items()}

    def balls(self):
        """``[(zone, label, item id, quantity)]``: every item ball NPC."""
        table = self.global_entries("item_ball", r"\s+WorkSetConst 0x800c, ITEM_(\w+)", r"\s+WorkSetConst 0x800d, (\d+)")
        out = []
        for z in self.zone_names:
            for n in self.events[z]["npcs"]:
                s = n["script"]
                if isinstance(s, str) and s.startswith("ItemBall_"):
                    item, q = table[s]
                    out.append((z, s, item.lower(), q))
        return out

    def hidden_items(self):
        """``[(zone, label, item id, quantity, (x, y))]``: every hidden item spot."""
        table = self.global_entries("hidden_item", r"\s+WorkSet 0x8000, ITEM_(\w+)", r"\s+WorkSet 0x8001, (\d+)")
        out = []
        for z in self.zone_names:
            for b in self.events[z]["bg_events"]:
                s = b["script"]
                if isinstance(s, str) and s.startswith("HiddenItem_"):
                    item, q = table[s]
                    out.append((z, s, item.lower(), q, [b["grid"]["x"], b["grid"]["y"]] if "grid" in b else None))
        return out

    def gifts(self):
        """``[(zone, entry label, item id, quantity)]``: items scripts hand over (``WorkSet 0x8000, <item>`` before ItemGet)."""
        out = []
        for z in self.zone_names:
            lines = self.zone_scripts[z].splitlines()
            entries = set(re.findall(r"^\s+ScriptEntry (\w+)", self.zone_scripts[z], re.M))
            entry = None
            for i, line in enumerate(lines):
                m = re.match(r"^(\w+):$", line)
                if m and m.group(1) in entries:
                    entry = m.group(1)
                mi = re.match(r"\s+WorkSet 0x8000, (\d+)$", line)
                if mi and i + 2 < len(lines):
                    mq = re.match(r"\s+WorkSet 0x8001, (\d+)$", lines[i + 1])
                    if mq and "ItemGet_Global" in lines[i + 2]:
                        item = self.items_by_num.get(int(mi.group(1)))
                        if item:
                            out.append((z, entry, item, int(mq.group(1))))
        return out

    def shops(self):
        """``[(zone, shop id, kind)]`` for every clerk (shop ids: 255 the badge mart, 253 and 254 Battle Point shops)."""
        out = []
        for z in self.zone_names:
            lines = self.zone_scripts[z].splitlines()
            for i, line in enumerate(lines):
                if "RTCallGlobal SCRIPT_ID(Shop_Global_ClerkMenu)" in line:
                    a = re.match(r"\s+WorkSet 0x8000, (\d+)", lines[i - 2])
                    b = re.match(r"\s+WorkSet 0x8001, (\d+)", lines[i - 1])
                    if a and b:
                        out.append((z, int(a.group(1)), int(b.group(1))))
        return out


# ------------------------------------------------------------------ Black and White (pokeblack archives)

BG_REC = struct.Struct("<HHHH12s")
NPC_REC = struct.Struct("<12HI8s")
WARP_REC = struct.Struct("<HHBBH12s")
TRIGGER_REC = struct.Struct("<5H10sH")
ZONE_HEADER = struct.Struct("<BBHHHHH4HHHHHHHHHiii")


def narc_members(data):
    off = struct.unpack_from("<H", data, 12)[0]
    blocks = {}
    for _ in range(struct.unpack_from("<H", data, 14)[0]):
        blocks[data[off:off + 4]] = off
        off += struct.unpack_from("<I", data, off + 4)[0]
    btaf, gmif = blocks[b"BTAF"], blocks[b"GMIF"]
    n = struct.unpack_from("<H", data, btaf + 8)[0]
    return [data[gmif + 8 + s:gmif + 8 + e] for s, e in (struct.unpack_from("<II", data, btaf + 12 + 8 * i) for i in range(n))]


def _decrypt(chars):
    chars = list(chars)
    if not chars:
        return chars
    key = chars[-1] ^ 0xFFFF
    for i in reversed(range(len(chars))):
        chars[i] ^= key
        key = ((key >> 3) | (key << 13)) & 0xFFFF
    return chars


def _decompress(chars):
    if not chars or chars[0] != 0xF100:
        return chars
    bits = count = 0
    out = []
    for w in chars[1:]:
        bits |= w << count
        count += 16
        while count >= 9:
            c = bits & 0x1FF
            if c == 0x1FF:
                return out
            out.append(c)
            bits >>= 9
            count -= 9
    return out


def text_lines(data):
    """The messages of one file of a text archive (the game's own: encrypted, some packed)."""
    n_lines = struct.unpack_from("<H", data, 2)[0]
    section = struct.unpack_from("<I", data, 12)[0]
    out = []
    for i in range(n_lines):
        off, length, _ = struct.unpack_from("<IHH", data, section + 4 + 8 * i)
        chars = _decompress(_decrypt(struct.unpack_from(f"<{length}H", data, section + off)))
        s = ""
        for c in chars:
            if c == 0xFFFF:
                break
            s += "\n" if c == 0xFFFE else ("" if c >= 0xF000 else chr(c))
        out.append(s)
    return out


def events_of(data):
    """One zone's events: ``{bg: [(script, condition, x, y, z)], npc: [{...}]}``."""
    offset = struct.unpack_from("<I", data)[0]
    counts = data[4:8]
    pos = 8
    out = {"bg": [], "npc": []}
    for _ in range(counts[0]):
        script, cond, _d, _rail, u = BG_REC.unpack_from(data, pos)
        x, y, z = struct.unpack_from("<iii", u)
        out["bg"].append((script, cond, x, y, z))
        pos += BG_REC.size
    for _ in range(counts[1]):
        uid, model, _mv, kind, flag, script, direction, p0, p1, p2, _w, _h, _rail, u = NPC_REC.unpack_from(data, pos)
        x, z, _y = struct.unpack_from("<HHi", u)
        out["npc"].append({"id": uid, "type": kind, "script": script, "x": x, "z": z})
        pos += NPC_REC.size
    pos += WARP_REC.size * counts[2] + TRIGGER_REC.size * counts[3]
    if pos != 4 + offset:
        raise ValueError("the zone's entities do not end where its header says")
    return out
