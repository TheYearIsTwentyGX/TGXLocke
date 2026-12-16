"""Black, White, Black 2 and White 2: the pinned sources build_gen5.py reads.

There is no pret decomp of Generation 5, so the data comes from several pinned sources, each
fetched once into ``.cache/remote/`` (rate-limited by ``remote.PinnedRepo``) and read offline after:

- **fuddlesworth/pokebw2**, a byte-matching decomp of Black 2 and White 2 (GPL-3.0 for its code).
  Its ``res/`` tree holds the ROM's data as JSON, and its build checks that the archives it packs
  equal the cartridge's, so these are the game's own numbers: species (``res/pokemon/<x>/data.json``:
  stats, types, abilities and the hidden one, learnsets, evolutions), moves, abilities, items,
  every trainer (``res/trainers/data/``), the Hidden Grottoes (``res/field/hidden_hollows/``), the
  in-game trades and the raw wild tables, plus the battle sprites and icons. Only facts and
  Nintendo's sprites are used; none of its code.
- **PokeAPI/api-data** (BSD-3), pinned: the wild tables of all four games (methods, seasons,
  versions), Black and White's learnsets and the TM/HM list of both version groups.
- **squiddonaut/pokeblack**, a decomp of Black that commits the ROM's archives: the trainer data
  (``files/a/0/9/2`` and ``a/0/9/3``), the second source for Black and White's boss teams.
- **domtronn/nuzlocke.data** (no licence; facts with credit): nuzlocke.app's league files, which
  name Black and White's boss battles and give their order, and its route lists, a second source
  for the wild species.
- **pkmn/smogon** (MIT): the BW sets, ``data/sets/gen5.json``.

Bulbapedia (CC BY-NC-SA) is only cited by the spot checks, as facts. Standard library only.
"""

import hashlib
import json
import struct
import sys
import urllib.request
from pathlib import Path

if __package__:
    from .remote import UA, PinnedRepo
    from .pokeapi import PokeAPI, tail_id
else:  # run as a script: python3 -I tools/data/tgxdata/gen5.py
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tgxdata.remote import UA, PinnedRepo
    from tgxdata.pokeapi import PokeAPI, tail_id

LOCK = Path(__file__).resolve().parent.parent / "sources.lock.json"
VERSIONS = {"black": "black", "white": "white", "black_2": "black-2", "white_2": "white-2"}
VERSION_GROUPS = {"black_white": "black-white", "black_2_white_2": "black-2-white-2"}
NATIONAL = 649
MOVES = 559
ABILITIES = 164


def lock():
    return json.loads(LOCK.read_text())


def _pin(name, offline):
    pin = lock()[name]
    return PinnedRepo(pin["repo"], pin["commit"], offline=offline)


def bw2(offline=True):
    return _pin("pokebw2", offline)


def black(offline=True):
    return _pin("pokeblack", offline)


def nzdata(offline=True):
    return _pin("nuzlocke_data", offline)


def pokeapi(offline=True):
    return PokeAPI(lock()["pokeapi"]["commit"], offline=offline)


def listdir(repo, path):
    """The entry names of a directory at the pinned commit (GitHub's contents API, cached).

    pokebw2's tree is too large for one recursive listing, so each directory the build reads is
    listed on its own, once."""
    dest = repo.root / ".dirs" / (path.replace("/", "__") + ".json")
    if not dest.is_file():
        if repo.offline:
            raise RuntimeError(f"the listing of {path} in {repo.repo} is not cached; run gen5.py with network")
        url = f"https://api.github.com/repos/{repo.repo}/contents/{path}?ref={repo.commit}&per_page=1000"
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            names = sorted(x["name"] for x in json.loads(r.read()))
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(names))
    return json.loads(dest.read_text())


# ------------------------------------------------------------------ pokebw2

BW2_DIRS = {
    "res/pokemon": ("data.json", "front_single.png", "icon.png"),
    "res/moves": ("data.json",),
    "res/items": ("data.json",),
}
BW2_FLAT = ["res/abilities", "res/natures", "res/trainers/data", "res/field/hidden_hollows", "res/field/trades",
            "res/field/encounters"]
BW2_FILES = ["generated/species.txt", "generated/moves.txt", "generated/items.txt", "generated/abilities.txt",
             "generated/trainers.txt", "generated/trainer_classes.txt", "generated/hidden_hollows.txt",
             "generated/trades.txt", "generated/types.txt", "generated/natures.txt",
             "res/pokemon/black_white.json", "res/pokemon/forms.json"]


def bw2_paths(r):
    paths = list(BW2_FILES)
    for d, files in BW2_DIRS.items():
        for name in listdir(r, d):
            if "." not in name:
                paths += [f"{d}/{name}/{f}" for f in files]
    for d in BW2_FLAT:
        paths += [f"{d}/{n}" for n in listdir(r, d) if n.endswith(".json") and "schema" not in n]
    return paths


# The field: where every trainer, ball, hidden item, gift and shop is. Zone headers name a place and
# the zone's scripts file; events list the zone's NPCs (trainers, item balls) and hidden-item spots;
# the scripts hold gifts and shops. Read in two steps, as the zone list says which files exist.
BW2_FIELD_FILES = ["generated/zones.txt", "generated/places.txt", "generated/script_text_banks.txt", "generated/field_scripts.txt",
                   "res/field/shops/shops.json", "res/field/item_collectors/item_collectors.json"]
BW2_GLOBAL_SCRIPTS = ["item_ball", "hidden_item", "move_tutor", "shop", "item_get", "item_collector", "fossil_revival", "dropped_item",
                      "dream_world_items", "trainer", "npc_wild_battle", "move_reminder", "daycare"]


def zone_names(r):
    """Every zone's file stem, in the zone list's order."""
    out = []
    for line in r.read_text("generated/zones.txt").splitlines():
        line = line.split("#", 1)[0].strip()
        if line.startswith("ZONE_"):
            out.append(line.split("=")[0].strip()[5:].lower())
    return out


def bw2_field_paths(r):
    """The files of the first step: zone headers, events and places (the zones' scripts follow, ``bw2_script_paths``)."""
    paths = list(BW2_FIELD_FILES)
    for z in zone_names(r):
        paths += [f"res/field/zones/{z}.json", f"res/field/events/{z}.json"]
    paths += [f"res/field/places/{n}" for n in listdir(r, "res/field/places") if n.endswith(".json") and "schema" not in n]
    paths += [f"res/field/scripts/global_{g}.s" for g in BW2_GLOBAL_SCRIPTS]
    paths += [f"res/trainers/classes/{n}" for n in listdir(r, "res/trainers/classes") if n.endswith(".json") and "schema" not in n]
    paths += ["generated/trainer_classes.txt", "generated/trainers.txt", "src/pml/pml_trainer_tool.c"]
    return paths


def bw2_script_paths(r):
    """Each zone's own script file, from its header."""
    paths = []
    for z in zone_names(r):
        h = r.json(f"res/field/zones/{z}.json")
        paths.append(f"res/field/scripts/{h['scripts'].removeprefix('SCRIPTS_').lower()}.s")
    return sorted(set(paths))


# ------------------------------------------------------------------ pokeblack

BLACK_TRDATA, BLACK_TRPOKE = "files/a/0/9/2", "files/a/0/9/3"


def narc(data):
    """The member files of a Nitro archive (NARC)."""
    if data[:4] != b"NARC":
        raise ValueError("not a NARC")
    off = struct.unpack_from("<H", data, 12)[0]
    blocks = {}
    for _ in range(struct.unpack_from("<H", data, 14)[0]):
        tag, size = data[off:off + 4], struct.unpack_from("<I", data, off + 4)[0]
        blocks[tag] = off
        off += size
    btaf, gmif = blocks[b"BTAF"], blocks[b"GMIF"]
    n = struct.unpack_from("<H", data, btaf + 8)[0]
    out = []
    for i in range(n):
        start, end = struct.unpack_from("<II", data, btaf + 12 + 8 * i)
        out.append(data[gmif + 8 + start:gmif + 8 + end])
    return out


def black_trainers(r):
    """Black's trainers as ``[{index, class, double, items, party: [{species, level, form, gender, ability, item?, moves?}]}]``.

    The layout is pml_trainer_tool.h's (the same in Black and White 2): a 20-byte record in
    ``a/0/9/2`` (party kind, class, battle style, count, four items, AI flags, …) and the party in
    ``a/0/9/3``, 8 bytes a Pokémon (IV level, gender and ability nibbles, level, species, form),
    then the held item when the kind has bit 1, then four moves when it has bit 0."""
    td, tp = narc(r.get(BLACK_TRDATA)), narc(r.get(BLACK_TRPOKE))
    out = []
    for i, (d, p) in enumerate(zip(td, tp)):
        if len(d) < 20:
            continue
        kind, cls, style, n = d[0], d[1], d[2], d[3]
        items = [x for x in struct.unpack_from("<4H", d, 4) if x]
        size = 8 + (2 if kind & 2 else 0) + (8 if kind & 1 else 0)
        party = []
        for k in range(n):
            e = p[k * size:(k + 1) * size]
            diff, ga, level, species, form = struct.unpack_from("<BBHHH", e)
            mon = {"species": species, "level": level, "form": form, "iv": diff * 31 // 255,
                   "gender": ga & 0xF, "ability": ga >> 4}
            rest = 8
            if kind & 2:
                mon["item"] = struct.unpack_from("<H", e, rest)[0]
                rest += 2
            if kind & 1:
                mon["moves"] = [m for m in struct.unpack_from("<4H", e, rest) if m]
            party.append(mon)
        out.append({"index": i, "class": cls, "double": style != 0, "items": items, "party": party})
    return out


# ------------------------------------------------------------------ nuzlocke.data

NZ_FILES = ["leagues/bw.txt", "leagues/b2w2.txt", "routes/bl.txt", "routes/wh.txt", "routes/bl2.txt", "routes/wh2.txt"]


def league(r, name):
    """nuzlocke.app's league file: ``[(id, name, [{species, level, moves, ability, item, starter}])]`` in file order.

    A party line is ``species|level|moves|ability|item|starter``; ``starter`` is the type of the
    player's starter the line is for (``grass``, ``fire``, ``water``), when the team depends on it."""
    out, cur = [], None
    for line in r.read_text(f"leagues/{name}.txt").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("--"):
            head = line[2:].split("|")
            cur = (head[0], head[1], [])
            out.append(cur)
            continue
        f = line.split("|") + [""] * 6
        cur[2].append({"species": f[0], "level": int(f[1]), "moves": [m for m in f[2].split(",") if m],
                       "ability": f[3] or None, "item": f[4] or None, "starter": f[5] or None})
    return out


def route_list(r, name):
    """nuzlocke.app's route list: ``[(place, [species])]`` for the lines that list species."""
    out = []
    for line in r.read_text(f"routes/{name}.txt").splitlines():
        if line.startswith("--") or "|" not in line:
            continue
        place, species = line.split("|", 1)
        out.append((place.strip(), [s for s in species.strip().split(",") if s]))
    return out


# ------------------------------------------------------------------ PokeAPI

def pokeapi_paths(api):
    """Every PokeAPI file the build reads: Unova's places and wild tables, species 1-649, moves 1-559, their machines."""
    paths = [api.path("region", 5)]
    region = api.repo.json(api.path("region", 5))
    for loc in region["locations"]:
        paths.append(api.path("location", tail_id(loc["url"])))
    paths += [api.path("pokemon", i) for i in range(1, NATIONAL + 1)]
    paths += [api.path("move", i) for i in range(1, MOVES + 1)]
    return paths


def pokeapi_second_paths(api):
    """Files known only once the first ones are cached: location areas and machines."""
    paths = []
    region = api.repo.json(api.path("region", 5))
    for loc in region["locations"]:
        for a in api.repo.json(api.path("location", tail_id(loc["url"])))["areas"]:
            paths.append(api.path("location-area", tail_id(a["url"])))
    for i in range(1, MOVES + 1):
        for m in api.repo.json(api.path("move", i)).get("machines", []):
            if m["version_group"]["name"] in VERSION_GROUPS.values():
                paths.append(api.path("machine", tail_id(m["machine"]["url"])))
    return paths


def smogon(offline=True):
    pin = lock()["smogon_sets_gen5"]
    r = PinnedRepo("pkmn/smogon", pin["commit"], offline=offline)
    data = r.get(pin["path"])
    got = hashlib.sha256(data).hexdigest()
    if got != pin["sha256"]:
        raise SystemExit(f"smogon gen5.json sha256 {got} does not match the lock")
    return json.loads(data)


BLACK_FIELD = ["files/a/0/1/2", "files/a/1/2/5", "files/a/0/5/7", "files/a/0/0/2"]


def fetch_field(verbose=True):
    """Caches the field sources (Black 2 and White 2's zones, events and scripts; Black's zone, event, script and text archives)."""
    r = PinnedRepo(lock()["pokebw2"]["repo"], lock()["pokebw2"]["commit"], rate=12.0)
    r.get_many(bw2_field_paths(r))
    scripts = bw2_script_paths(r)
    n = r.get_many(scripts)
    b = PinnedRepo(lock()["pokeblack"]["repo"], lock()["pokeblack"]["commit"], rate=4.0)
    b.get_many(BLACK_FIELD, missing_ok=False)
    if verbose:
        print(f"pokebw2 field: {len(scripts)} script files ({n} fetched); pokeblack: {len(BLACK_FIELD)} archives", file=sys.stderr)


def fetch(verbose=True):
    """Caches every file a build needs (about 5,000 small files; resumable)."""
    r = bw2(offline=False)
    paths = bw2_paths(r)
    n = r.get_many(paths)
    if verbose:
        print(f"pokebw2: {len(paths)} files, {n} fetched", file=sys.stderr)
    b = black(offline=False)
    b.get_many([BLACK_TRDATA, BLACK_TRPOKE], missing_ok=False)
    z = nzdata(offline=False)
    z.get_many(NZ_FILES, missing_ok=False)
    api = PokeAPI(lock()["pokeapi"]["commit"], offline=False, verbose=verbose)
    first = pokeapi_paths(api)
    api.repo.get_many(first)
    second = pokeapi_second_paths(api)
    api.repo.get_many(second)
    if verbose:
        print(f"PokeAPI: {len(first) + len(second)} files", file=sys.stderr)
    smogon(offline=False)


if __name__ == "__main__":
    if sys.argv[1:] == ["field"]:
        fetch_field()
    else:
        fetch()
        fetch_field()
