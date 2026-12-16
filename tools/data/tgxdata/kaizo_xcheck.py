"""Emerald Kaizo's cross-checks: the recompiled tree against the other sources.

- **1.0 against the ROM dump** (Isotarge/emerald-kaizo-db). The recompilation keeps 1.0 behind
  ``#ifndef UPDATE1_1``, so the tree is built a second time without ``UPDATE1_1`` and compared
  with the dump field by field: every species' stats, types and abilities, its level-up and TM/HM
  learnset, every move's numbers, and every trainer the maps battle (species, level, held item,
  custom moves). This tests the recompilation itself; the 1.1 changes are then the tree's
  ``#ifdef UPDATE1_1`` blocks, few and explicit.
- **Wild tables against the dump's sheet** (encounters.json, from the wild tables spreadsheet):
  per place and method, the species, their rates and levels. The tree has no 1.0/1.1 switch in
  ``wild_encounters.json``, so this checks the shipped tables.
- **1.1 trainers against Kaizo Dex** (willhoop/kaizodex): species, level, held item, moves and
  nature of every trainer it lists that the build has.
- **Bosses and routes against nuzlocke.app** (emkaizo): each boss team by species and level, and
  each route's species list.

Each check returns its mismatches; ``run`` prints a summary and fails if a mismatch is not one of
``KNOWN`` (each with its reason).
"""

import json
import re
from collections import OrderedDict, defaultdict

from . import kaizo as K
from . import kaizo_curated as C


def norm(s):
    """Names compared loosely: case, accents, punctuation and spacing ignored."""
    s = (s or "").lower().replace("é", "e").replace("♂", "m").replace("♀", "f")
    s = re.sub(r"\bpkmn\b", "pokemon", s)
    return re.sub(r"[^a-z0-9]", "", s)


def plain_move(s):
    """A move name without the type the build adds to a typed Hidden Power or Weather Ball."""
    return norm(re.sub(r"\s*\([A-Za-z]+\)$", "", s or ""))


# Known differences, each with its reason. A key is (check, subject); the check fails on any
# other, and on a key here that no longer differs.
KNOWN = {
    ("moves", "future_sight"): "1.0 put Hidden Power (Fighting) in Future Sight's slot; 1.1 has both (Phoebe's Gardevoir "
                               "uses Future Sight, Kaizo Dex agrees), so the recompilation keeps Future Sight and moves "
                               "Hidden Power (Fighting) to Snatch's slot",
    ("moves", "hidden_power_fighting"): "the same swap, seen from Snatch's slot",
    ("trainers", "may_route_103_treecko"): "Kaizo Dex swaps the Route 103 Torchic's and Mudkip's moves and natures; the "
                                           "parties use default moves, which the build takes from the learnsets the ROM "
                                           "dump confirms, and the natures from the game's formula (1,288 of Kaizo Dex's "
                                           "other natures agree)",
    ("trainers", "may_route_103_torchic"): "as may_route_103_treecko",
    ("trainers", "brendan_route_103_treecko"): "as may_route_103_treecko",
    ("trainers", "brendan_route_103_torchic"): "as may_route_103_treecko",
    ("trainers", "celia"): "default moves: Gen 3 skips a level-up move the Pokémon already knows (Sand Attack again at "
                           "11), which Kaizo Dex does not",
    ("trainers", "Route 111 / Cooltrainer Wilton (Optional)"): "Kaizo Dex's scrape drops the Porygon2 line (the build has "
                                                               "Forretress, Gyarados and Porygon2)",
    ("trainers", "Route 120 / Cooltrainer Jennifer"): "Kaizo Dex's scrape drops the Porygon2 line",
    ("boss teams with a second source", "shf_meteor_falls/shf"): "1.1's superboss: Kaizo Dex and nuzlocke.app predate "
                                                                 "it, and the 1.0 ROM has no such trainer (its notes say so)",
}
for (_area, _method), _note in C.SHEET_DIFFERS.items():
    KNOWN[("wild tables", f"{_area}/{_method}")] = _note
# nuzlocke.app's routes come from the same sheet.
KNOWN[("route species", "Route 104 (South)")] = C.SHEET_DIFFERS[("route104", "super_rod")]
KNOWN[("route species", "Route 106")] = C.SHEET_DIFFERS[("route106", "super_rod")]


class XCheck:
    def __init__(self, b10, b11):
        self.b10, self.b11 = b10, b11
        self.pkmn = K.dump_json("pkmn")
        self.dmoves = K.dump_json("moves")
        self.dtrainers = K.dump_json("trainers")
        self.denc = K.dump_json("encounters")
        self.dex_name = {p["dex"]: p["name"] for p in self.pkmn}
        self.species_by_norm = {}
        for s in b10.species:
            self.species_by_norm[norm(s["name"])] = s["id"]
        for p in self.pkmn:
            sid = next(s["id"] for s in b10.species if s["dex"] == p["dex"])
            self.species_by_norm[norm(p["name"])] = sid
        self.results = OrderedDict()
        self.dump_ok, self.kd_ok = set(), set()

    def report(self, check, compared, problems):
        self.results[check] = (compared, problems)

    # ------------------------------------------------------------------ species and moves (1.0)

    def species(self):
        b = self.b10
        by_dex = {p["dex"]: p for p in self.pkmn}
        probs, n = [], 0
        for s in b.species:
            p = by_dex.get(s["dex"])
            if p is None:
                probs.append((s["id"], "not in the dump"))
                continue
            n += 1
            st = s["base_stats"]
            mine = [st["hp"], st["atk"], st["def"], st["spe"], st["spa"], st["spd"]]
            theirs = [p["hp"], p["attack"], p["defense"], p["speed"], p["specialAttack"], p["specialDefense"]]
            if s["id"] == "deoxys":
                theirs = None  # the dump reads the species table; Emerald takes Deoxys's stats from pokemon.c
            if theirs and mine != theirs:
                probs.append((s["id"], f"stats {mine} vs {theirs}"))
            types = [norm(t) for t in dict.fromkeys([p["type1"], p["type2"]])]
            if [norm(t) for t in s["types"]] != types:
                probs.append((s["id"], f"types {s['types']} vs {types}"))
            abil = [norm(a) for a in dict.fromkeys([p["ability1"], p["ability2"]]) if a != "None"]
            if [norm(a) for a in s["abilities"]] != abil:  # the dump lists a repeated ability once
                probs.append((s["id"], f"abilities {s['abilities']} vs {abil}"))
            if s["catch_rate"] != p["catchRate"] or s["base_exp"] != p["EXPYield"]:
                probs.append((s["id"], "catch rate or exp yield"))
        self.report("species (1.0 vs ROM dump)", n, probs)

    def moves(self):
        b = self.b10
        probs = []
        for i, d in enumerate(self.dmoves):
            num = i + 1
            m = next((x for x in b.moves if x["num"] == num), None)
            if m is None:
                probs.append((num, "missing"))
                continue
            if plain_move(m["name"]) != plain_move(d["name"]):
                probs.append((m["id"], f"name {m['name']} vs {d['name']}"))
            for mine, theirs in (("power", "power"), ("accuracy", "accuracy"), ("pp", "pp"), ("priority", "priority"),
                                 ("effect_chance", "secondaryEffectChance")):
                if m[mine] != d[theirs]:
                    probs.append((m["id"], f"{mine} {m[mine]} vs {d[theirs]}"))
            if m["type"] != norm(d["type"]) and m["id"] != "curse":
                probs.append((m["id"], f"type {m['type']} vs {d['type']}"))
        self.report("moves (1.0 vs ROM dump)", len(self.dmoves), probs)

    def learnsets(self):
        b = self.b10
        name_of = {m["id"]: plain_move(m["name"]) for m in b.moves}
        machines = [m["item"] for m in b.machines]  # tm01..tm50, hm01..hm08: the ROM's bit order
        by_dex = {p["dex"]: p for p in self.pkmn}
        probs, n = [], 0
        for s in b.species:
            p = by_dex[s["dex"]]
            n += 1
            mine = [(lvl, name_of[mv]) for lvl, mv in b.learnsets[s["id"]]["level_up"]]
            theirs = [(x["level"], plain_move(x["move"])) for x in p["learnset"]]
            if mine != theirs:
                probs.append((s["id"], f"level-up differs: {sorted(set(mine) ^ set(theirs))[:6]}"))
            bits = int.from_bytes(bytes.fromhex(p["TMHM"]), "little")
            theirs_tm = {machines[i] for i in range(len(machines)) if bits >> i & 1}
            if set(b.learnsets[s["id"]]["machines"]) != theirs_tm:
                probs.append((s["id"], f"TM/HM differs: {sorted(set(b.learnsets[s['id']]['machines']) ^ theirs_tm)}"))
        self.report("learnsets (1.0 vs ROM dump)", n, probs)

    # ------------------------------------------------------------------ trainers (1.0)

    def _item_name(self, b, iid):
        if not iid:
            return ""
        return norm(next((i["name"] for i in b.items if i["id"] == iid), iid))

    def _team(self, b, party, with_moves):
        name_of = {m["id"]: plain_move(m["name"]) for m in b.moves}
        out = []
        for m in party:
            mon = [m["species"], m["level"], self._item_name(b, m.get("held_item"))]
            if with_moves:
                mon.append(tuple(name_of[x] for x in m.get("moves") or []) if m.get("moves_custom") else None)
            out.append(tuple(mon))
        return out

    def trainers_dump(self):
        b = self.b10
        cands = defaultdict(list)
        for t in self.dtrainers:
            key = norm(re.sub(r" \(\d+\)$", "", t["name"]))
            team = []
            for m in t["team"]:
                team.append((self.species_by_norm[norm(m["name"])], m["level"], norm(m.get("item", "")),
                             tuple(plain_move(x) for x in m["moves"]) if "moves" in m else None))
            cands[key].append(team)
        probs = []
        for t in b.trainers:
            key = norm(t["class_name"] + t["name"])
            mine = self._team(b, t["party"], True)
            options = cands.get(key, [])
            if not options:
                probs.append((t["id"], f"no trainer named {t['class_name']} {t['name']} in the dump"))
            elif not any(self._same_team(mine, o) for o in options):
                probs.append((t["id"], f"no team matches: {mine[:2]}"))
            else:
                self.dump_ok.add(t["id"])
        self.report("trainers (1.0 vs ROM dump)", len(b.trainers), probs)

    @staticmethod
    def _same_team(mine, theirs):
        if len(mine) != len(theirs):
            return False
        for a, b in zip(mine, theirs):
            if a[:3] != b[:3]:
                return False
            if a[3] is not None and b[3] is not None and a[3] != b[3]:
                return False
        return True

    # ------------------------------------------------------------------ wild tables (1.1 = 1.0)

    METHODS = {"grass": "land", "surf": "surf", "oldRod": "old_rod", "goodRod": "good_rod", "superRod": "super_rod"}
    PLACE = {"routeforeast": "route_104", "foretreecity": "fortree_city", "route104south": "route_104", "route112south": "route_112",
             "mtpyre": "mt_pyre", "caveoforigin": "cave_of_origin"}

    def _areas(self, b):
        loc_by_norm = {norm(l["name"]): l for l in b.locations}
        return loc_by_norm

    def _sheet_table(self, room, k):
        """One method of a sheet room: species -> (rate, (min, max)). The sheet gives one level (one
        the species is met at) or a range."""
        t = OrderedDict()
        for x in room.get(k) or []:
            sid = self.species_by_norm[norm(x["name"])]
            lv = (x["minLevel"], x["maxLevel"]) if "minLevel" in x else (x["level"], x["level"])
            t[sid] = (x["encounterChance"], lv)
        return t

    @staticmethod
    def _build_table(m):
        return OrderedDict((s["species"], (s["rate"], (s["min_level"], s["max_level"]))) for s in (m or {}).get("species", []))

    @staticmethod
    def _table_diff(mine, theirs):
        diff = {}
        for sid in set(mine) | set(theirs):
            a, z = mine.get(sid), theirs.get(sid)
            if a is None or z is None or a[0] != z[0] or not (a[1][0] <= z[1][0] and z[1][1] <= a[1][1]):
                diff[sid] = (a, z)
        return diff

    def wild(self):
        """Every sheet room against the build's table for it. A place with several rooms is paired
        room by room with its areas by species overlap: the sheet numbers rooms its own way (its
        Seafloor Cavern "Room 1" is the entrance)."""
        b = self.b11
        locs = self._areas(b)
        enc = defaultdict(dict)
        for e in b.encounters:
            if e["variant"] != "default":
                continue
            for m in e["methods"]:
                enc[e["area"]][m["method"]] = m
        probs, n = [], 0
        for place in self.denc:
            key = norm(place["name"])
            loc = locs.get(key) or next((l for k, l in locs.items() if self.PLACE.get(key) == l["id"]), None)
            if loc is None:
                probs.append((place["name"], "no such place"))
                continue
            areas = [a["id"] for a in loc["areas"] if a["id"] in enc]
            sheet = {r["name"]: {m: self._sheet_table(r, k) for k, m in self.METHODS.items()} for r in place["rooms"]}
            build = {a: {m: self._build_table(enc[a].get(m)) for m in self.METHODS.values()} for a in areas}
            for room, area in self._pair(sheet, build):
                if area is None:
                    probs.append((f"{loc['id']}/{room}", "a sheet room with no table in the build"))
                    continue
                for method in self.METHODS.values():
                    theirs, mine = sheet[room][method], build[area][method]
                    if not theirs and not mine:
                        continue
                    n += 1
                    diff = self._table_diff(mine, theirs)
                    if diff:
                        probs.append((f"{area}/{method}", f"build vs sheet {diff}"))
        self.report("wild tables (build vs the dump's sheet)", n, probs)

    @staticmethod
    def _pair(sheet, build):
        """Greedy pairing of sheet rooms with build areas by shared (method, species). A room left
        over pairs with the area whose tables it repeats, else with none."""
        def keys(t):
            return {(m, s) for m, tab in t.items() for s in tab}
        scores = sorted(((len(keys(sheet[r]) & keys(build[a])) / max(1, len(keys(sheet[r]) | keys(build[a]))), r, a)
                        for r in sheet for a in build), reverse=True)
        pairs, used_r, used_a = {}, set(), set()
        for sc, r, a in scores:
            if r in used_r or a in used_a or sc == 0:
                continue
            pairs[r] = a
            used_r.add(r)
            used_a.add(a)
        for r in sheet:
            if r not in pairs:
                same = [a for a in build if all(not XCheck._table_diff(build[a][m], sheet[r][m]) for m in sheet[r])]
                pairs[r] = same[0] if same else None
        return list(pairs.items())

    # ------------------------------------------------------------------ 1.1 trainers against Kaizo Dex

    HP_TYPES = {"fight": "fighting", "elec": "electric", "psy": "psychic"}

    def move_key(self, s):
        """A move as the documents write it, keyed as the build's names are: ``HP Fight`` is Hidden
        Power (Fighting), a plain Weather Ball any of the hack's three, X-Scissor X-Scissors."""
        s = re.sub(r"^@[^:]*:\s*", "", s.strip())
        s = re.sub(r"\s*\[[^\]]*\]$", "", s)
        m = re.match(r"(?i)^(?:hp|hidden power)[\s-]+\(?([a-z]+)\)?$", s)
        if m:
            t = m.group(1).lower()
            return "hiddenpower" + self.HP_TYPES.get(t, t)
        k = norm(s)
        if k.startswith("weatherball"):
            return "weatherball"
        return {"xscissor": "xscissors"}.get(k, k)

    def build_move_key(self, name):
        k = norm(name)
        return "weatherball" if k.startswith("weatherball") else k

    @staticmethod
    def _kd_nature(mon):
        """The nature, from its column or, where the document's columns slipped, from a
        ``[Nature]`` or ``[n|Nature]`` tag on the last move."""
        nat = mon.get("nat") or ""
        if nat.isalpha():
            return norm(nat)
        for x in mon.get("moves") or []:
            m = re.search(r"\[(?:\d+\|)?([A-Za-z]+)\]$", x)
            if m:
                return norm(m.group(1))
        return None

    MON_LINE = re.compile(r"^(?P<sp>[A-Za-z][A-Za-z0-9.' -]*?)\s*(?:\((?P<g>[mf])\))?\s*(?:Lv\.(?P<lv>\d+))?\s*"
                          r"(?:@(?P<item>[^:;]+))?\s*[:;]\s*(?P<moves>.*?)(?:\s*\+\d+)?$")

    def _kd_records(self):
        """Kaizo Dex's records, with the ones its scrape split rejoined: where a Pokémon's line
        ("Porygon2 Lv.42 @Starf Berry: Recover, ...") became a record's name, that Pokémon and the
        record's team belong to the trainer before it."""
        out = []
        for rec in K.read_json("kaizodex", "trainers.json"):
            m = self.MON_LINE.match(rec["name"])
            if m and out and (m.group("lv") or m.group("item")):
                mon = {"species": m.group("sp").strip(), "g": m.group("g") or "", "lv": int(m.group("lv")) if m.group("lv") else None,
                       "item": (m.group("item") or "").strip(), "nat": "", "moves": [x.strip() for x in m.group("moves").split(",")]}
                if len(out[-1]["team"]) + 1 + len(rec["team"]) <= 6:
                    out[-1]["team"] = out[-1]["team"] + [mon] + rec["team"]
                    continue
                # Too many for one party: the line opens the next trainer, whose name was lost.
                out.append(dict(rec, name=f"(unnamed, after {out[-1]['name']})", team=[mon] + rec["team"]))
                continue
            out.append(dict(rec))
        return out

    def trainers_kaizodex(self):
        """Kaizo Dex's 1.1 trainers. Each record is matched with the build's trainers that have the
        same species (its name breaks ties: the document names trainers loosely, "Team Magma Grunt
        #4"), then levels, held items, moves (those it lists) and natures are compared."""
        b = self.b11
        name_of = {m["id"]: self.build_move_key(m["name"]) for m in b.moves}
        by_species = defaultdict(list)
        for t in b.trainers:
            by_species[tuple(sorted(m["species"] for m in t["party"]))].append(t)
        probs, n, natures, ok = [], 0, [0, 0], set()
        for rec in self._kd_records():
            species = tuple(sorted(self._kd_species(m) for m in rec["team"]))
            cands = by_species.get(species, [])
            if not cands:
                probs.append((f"{rec['loc']} / {rec['name']}", f"no build trainer has these species {list(species)}"))
                continue
            n += 1
            words = set(re.findall(r"[a-z]+", rec["name"].lower()))
            results = []
            for t in cands:
                bad = self._kd_compare(b, name_of, rec, t)
                named = len(words & set(re.findall(r"[a-z]+", (t["class_name"] + " " + t["name"]).lower())))
                results.append((len(bad), -named, t["id"], bad))
            results.sort()
            _, _, tid, bad = results[0]
            natures[0] += sum(1 for theirs in rec["team"] if self._kd_nature(theirs))
            natures[1] += sum(1 for x in bad if "nature" in x)
            if bad:
                probs.append((tid, "; ".join(bad)))
            else:
                ok.add(tid)
        self.kd_natures, self.kd_ok = natures, ok
        self.report("trainers (1.1 vs Kaizo Dex)", n, probs)

    def _kd_compare(self, b, name_of, rec, t):
        bad = []
        pool = list(t["party"])
        for theirs in sorted(rec["team"], key=lambda m: m["lv"] is None):
            sid = self._kd_species(theirs)
            options = [x for x in pool if x["species"] == sid and (theirs["lv"] is None or x["level"] == theirs["lv"])]
            if not options:
                bad.append(f"{theirs['species']} level {theirs['lv']} not in the team")
                continue
            errs = []
            for mine in options:
                e = []
                item = theirs.get("item") or next((re.match(r"^@([^:]*):", x).group(1) for x in theirs.get("moves") or []
                                                   if x.startswith("@")), "")
                if norm(item) != self._item_name(b, mine.get("held_item")):
                    e.append(f"item {mine.get('held_item')} vs {item}")
                mm = {name_of[x] for x in mine.get("moves") or []}
                tm = {self.move_key(x) for x in theirs.get("moves") or []}
                # A build's plain Hidden Power (Unown's) is whichever type the document computed.
                tm = {"hiddenpower" if x.startswith("hiddenpower") and x not in mm and "hiddenpower" in mm else x for x in tm}
                if not tm <= mm:
                    e.append(f"moves {sorted(mm)} vs {sorted(tm)}")
                nat = self._kd_nature(theirs)
                if nat and nat != norm(mine.get("nature")):
                    e.append(f"nature {mine.get('nature')} vs {nat}")
                errs.append((len(e), e, mine))
            errs.sort(key=lambda x: x[0])
            pool.remove(errs[0][2])
            if errs[0][1]:
                bad.append(f"{theirs['species']} " + ", ".join(errs[0][1]))
        return bad

    def _kd_species(self, m):
        """Kaizo Dex writes Nidoran without its sign (the gender is in ``g``) and forms with a suffix."""
        name = m["species"]
        if name == "Nidoran":
            return "nidoran_" + (m.get("g") or "m")
        return self.species_by_norm[norm(re.sub(r"-[A-Z]$", "", name))]

    # ------------------------------------------------------------------ bosses and routes against nuzlocke.app

    STARTER_TYPE = {"treecko": "grass", "torchic": "fire", "mudkip": "water"}

    def _nz_teams(self):
        """leagues/emkaizo.txt: ``--id|Name||url`` heads a team; each line is
        ``species|level|moves|ability|item[|tag]``, where a tag (the player's starter's type) marks
        the rival's starter-dependent Pokémon. ``#`` lines are comments, ``==`` lines flags."""
        text = K.read_raw("nuzlocke_data", "leagues/emkaizo.txt")
        teams, cur = {}, None
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("--"):
                cur = line[2:].split("|")[0]
                teams[cur] = []
            elif line and not line.startswith(("==", "#")) and cur:
                f = line.split("|") + [""] * 6
                teams[cur].append(OrderedDict(species=f[0], level=int(f[1]), moves=[x for x in f[2].split(",") if x],
                                              item=f[4], tag=f[5]))
        return teams

    def _nz_move(self, s):
        return self.move_key(re.sub(r"^hp-", "hidden power ", s).replace("-", " "))

    def bosses_nuzlocke(self):
        """Every boss nuzlocke.app has, variant by variant: species, level, moves and item. A rival's
        team is the one nuzlocke.app files under the rival (``bN`` Brendan, ``rN`` May), less the
        Pokémon tagged for another starter.

        nuzlocke.app was last updated for 1.0 on some bosses (Sidney leads with Sableye) and copies
        May's sets onto Brendan's, so a difference is explained when the 1.0 build matches
        nuzlocke.app, when Kaizo Dex (1.1) lists the trainer and agrees with the build, or when the
        trainer is the same in 1.0 and 1.1 and the ROM dump agrees with it. Run after
        ``trainers_dump`` and ``trainers_kaizodex``."""
        teams = self._nz_teams()
        t11 = {t["id"]: t for t in self.b11.trainers}
        t10 = {t["id"]: t for t in self.b10.trainers}
        probs, n = [], 0
        for boss in self.b11.bosses:
            nz = boss.get("nzsav")
            if not nz:
                continue
            for v in boss["variants"]:
                tid = nz
                if re.fullmatch(r"r\d+", nz):
                    tid = ("b" if v.get("player") == "may" else "r") + nz[1:]
                subject = f"{boss['id']}/{v['trainer']}"
                if tid not in teams:
                    probs.append((subject, f"nuzlocke.app has no {tid}"))
                    continue
                tag = self.STARTER_TYPE.get(v.get("player_starter"))
                want = [m for m in teams[tid] if not m["tag"] or m["tag"] == tag]
                n += 1
                bad = self._nz_diff(self.b11, t11[v["trainer"]], want)
                if not bad:
                    continue
                if v["trainer"] in t10 and not self._nz_diff(self.b10, t10[v["trainer"]], want):
                    probs.append((subject, "; ".join(bad), "nuzlocke.app has 1.0's team (the 1.0 build matches it)"))
                elif v["trainer"] in self.kd_ok:
                    probs.append((subject, "; ".join(bad), "Kaizo Dex (1.1) agrees with the build on this trainer"))
                elif v["trainer"] in self.dump_ok and t10.get(v["trainer"]) == t11[v["trainer"]]:
                    probs.append((subject, "; ".join(bad), "unchanged in 1.1, and the 1.0 ROM dump agrees with the build"))
                else:
                    probs.append((subject, "; ".join(bad)))
        self.report("boss teams (1.1 vs nuzlocke.app)", n, probs)

    def bosses_covered(self):
        """Every boss variant has a second source that agrees with it whole: Kaizo Dex (1.1), the
        ROM dump (when 1.1 left the trainer as 1.0 had it) or nuzlocke.app. Run last."""
        t11 = {t["id"]: t for t in self.b11.trainers}
        t10 = {t["id"]: t for t in self.b10.trainers}
        nz_bad = {p[0].split("/", 1)[1] for p in self.results["boss teams (1.1 vs nuzlocke.app)"][1]}
        nz_seen = {b["id"] for b in self.b11.bosses if b.get("nzsav")}
        probs, n = [], 0
        for boss in self.b11.bosses:
            for v in boss["variants"]:
                tid = v["trainer"]
                n += 1
                if tid in self.kd_ok or (tid in self.dump_ok and t10.get(tid) == t11[tid]) or \
                        (boss["id"] in nz_seen and tid not in nz_bad):
                    continue
                probs.append((f"{boss['id']}/{tid}", "no second source agrees with this team"))
        self.report("boss teams with a second source", n, probs)

    def _nz_diff(self, b, trainer, want):
        name_of = {m["id"]: self.build_move_key(m["name"]) for m in b.moves}
        party = trainer["party"]
        theirs_team = sorted((self._nz_species(m["species"]), m["level"]) for m in want)
        mine_team = sorted((x["species"], x["level"]) for x in party)
        if theirs_team != mine_team:
            return [f"team {mine_team} vs {theirs_team}"]
        bad = []
        mine_by = {(x["species"], x["level"]): x for x in party}
        for m in want:
            x = mine_by[(self._nz_species(m["species"]), m["level"])]
            mine = sorted(name_of[y] for y in x.get("moves") or [])
            theirs = sorted(self._nz_move(y) for y in m["moves"])
            if theirs and mine != theirs:
                bad.append(f"{x['species']} moves {mine} vs {theirs}")
            if m["item"] and norm(m["item"]) != self._item_name(b, x.get("held_item")):
                bad.append(f"{x['species']} item {x.get('held_item')} vs {m['item']}")
        return bad

    def _nz_species(self, name):
        """nuzlocke.app's species slugs: ``nidoran-m``, ``mr-mime``, ``deoxys-attack`` (Emerald's Deoxys)."""
        return self.species_by_norm[norm(re.sub(r"-(attack|defense|speed|normal)$", "", name))]

    def routes_nuzlocke(self):
        b = self.b11
        text = K.read_raw("nuzlocke_data", "routes/emkaizo.txt")
        locs = self._areas(b)
        by_loc = defaultdict(set)
        for e in b.encounters:
            if e["variant"] != "default":
                continue
            for m in e["methods"]:
                by_loc[e["location"]] |= {s["species"] for s in m["species"]}
        probs, n = [], 0
        for line in text.splitlines():
            if not line or line.startswith("--") or "|" not in line:
                continue
            place, species = line.split("|", 1)
            key = norm(place)
            loc = locs.get(key) or next((l for l in locs.values() if self.PLACE.get(key) == l["id"]), None)
            if loc is None:
                continue
            n += 1
            theirs = {self.species_by_norm.get(norm(s.replace("-", ""))) for s in species.split(",") if s}
            missing = sorted(x for x in theirs - by_loc[loc["id"]] if x)
            if missing:
                probs.append((place, f"nuzlocke.app lists {missing}, not in the build's tables"))
        self.report("route species (1.1 vs nuzlocke.app)", n, probs)

    # ------------------------------------------------------------------ run

    def run(self, strict=True):
        for f in (self.species, self.moves, self.learnsets, self.trainers_dump, self.wild, self.trainers_kaizodex,
                  self.bosses_nuzlocke, self.routes_nuzlocke, self.bosses_covered):
            f()
        unexpected, stale = [], set(KNOWN)
        for check, (n, probs) in self.results.items():
            name = check.split(" (")[0]
            explained = 0
            for p in probs:
                if len(p) > 2 or (name, str(p[0])) in KNOWN:
                    explained += 1
                    stale.discard((name, str(p[0])))
                else:
                    unexpected.append((check, p))
            print(f"  {check}: {n} compared, {len(probs) - explained} differ" + (f" ({explained} explained)" if explained else ""))
        for check, p in unexpected[:80]:
            print(f"    {check}: {p[0]}: {p[1]}")
        for k in sorted(stale):
            print(f"    KNOWN difference no longer seen: {k}")
        if (unexpected or stale) and strict:
            raise SystemExit(f"emerald_kaizo: {len(unexpected)} unexpected cross-check differences, {len(stale)} stale")
        return self.results
