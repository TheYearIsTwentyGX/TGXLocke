"""ROM-hack overlays: a game that is its base game's data plus patch files (docs/multi-gen.md).

This mirrors the app's ``OverlayResolver`` (app/src/main/.../data/json/OverlayResolver.kt), so
validate.py checks a hack exactly as the app will load it. The semantics:

- A hack's ``game.json`` has ``hack.base`` and is an RFC 7386 merge patch over its base's
  resolved ``game.json``. ``patches`` (logical file -> patch path) is per layer, not inherited.
  A base may itself be a hack (difficulty variants); cycles are refused.
- Other files are read from the root (non-hack) game, then each layer's patch for that file
  is applied, base first. A patch is ``{"kind": "patch", "target", "replace", "merge",
  "remove", "upsert", "append"}``, applied in that order.

Standard library only.
"""

import json
from pathlib import Path

SHARED_FILES = {"types", "moves", "machines", "abilities", "natures", "sets"}

# logical file -> (records array, key function)
RECORD_KEYS = {
    "species": ("species", lambda r: r.get("id")),
    "moves": ("moves", lambda r: r.get("id")),
    "abilities": ("abilities", lambda r: r.get("id")),
    "natures": ("natures", lambda r: r.get("id")),
    "types": ("types", lambda r: r.get("id")),
    "items": ("items", lambda r: r.get("id")),
    "locations": ("locations", lambda r: r.get("id")),
    "trainers": ("trainers", lambda r: r.get("id")),
    "bosses": ("bosses", lambda r: r.get("id")),
    "special_encounters": ("special_encounters", lambda r: r.get("id")),
    "machines": ("machines", lambda r: r.get("item")),
    "tutors": ("tutors", lambda r: f"{r.get('move')}@{r.get('location')}"),
    "encounters": ("encounters", lambda r: r.get("area") if r.get("variant", "default") == "default"
                   else f"{r.get('area')}#{r.get('variant')}"),
    "item_locations": ("item_locations", lambda r: None),
}
SIMPLE_KEY_FIELDS = {"species": "id", "moves": "id", "abilities": "id", "natures": "id", "types": "id", "items": "id",
                     "locations": "id", "trainers": "id", "bosses": "id", "special_encounters": "id", "machines": "item"}
MAP_FILES = {"learnsets": "learnsets", "sets": "species"}

# Mainline game id -> version group, for hacks whose root game.json does not name one.
VERSION_GROUPS = {
    "red": "red_blue", "blue": "red_blue", "yellow": "yellow", "gold": "gold_silver", "silver": "gold_silver",
    "crystal": "crystal", "ruby": "ruby_sapphire", "sapphire": "ruby_sapphire", "emerald": "emerald",
    "firered": "firered_leafgreen", "leafgreen": "firered_leafgreen", "diamond": "diamond_pearl", "pearl": "diamond_pearl",
    "platinum": "platinum", "heartgold": "heartgold_soulsilver", "soulsilver": "heartgold_soulsilver",
}


class OverlayError(ValueError):
    pass


def merge_patch(target, patch):
    """RFC 7386: objects merge key by key, None deletes, anything else (arrays too) replaces."""
    if not isinstance(patch, dict):
        return patch
    out = dict(target) if isinstance(target, dict) else {}
    for k, v in patch.items():
        if v is None:
            out.pop(k, None)
        else:
            out[k] = merge_patch(out.get(k), v)
    return out


def apply_patch(doc, patch, logical, where="patch"):
    """One patch file over one logical file (``doc`` may be None when the base has none)."""
    doc = patch.get("replace") if patch.get("replace") is not None else (doc if doc is not None else {})
    if not isinstance(doc, dict):
        raise OverlayError(f"{where}: {logical} is not an object")
    if "merge" in patch:
        doc = merge_patch(doc, patch["merge"])
    remove = patch.get("remove") or []
    upsert = patch.get("upsert")
    append = patch.get("append")
    if not remove and upsert is None and append is None:
        return doc
    if logical in MAP_FILES:
        if append is not None:
            raise OverlayError(f"{where}: append needs a list file, and {logical} is a map")
        key = MAP_FILES[logical]
        m = dict(doc.get(key) or {})
        for k in remove:
            m.pop(k, None)
        for k, v in (upsert or {}).items():
            if v is None:
                m.pop(k, None)
            else:
                m[k] = merge_patch(m.get(k), v)
        return {**doc, key: m}
    if logical not in RECORD_KEYS:
        raise OverlayError(f"{where}: cannot patch records of {logical}")
    array, key_of = RECORD_KEYS[logical]
    records = [r for r in (doc.get(array) or []) if key_of(r) not in remove]
    for k, v in (upsert or {}).items():
        i = next((n for n, r in enumerate(records) if key_of(r) == k), None)
        if v is None:
            if i is not None:
                records.pop(i)
        elif i is not None:
            records[i] = merge_patch(records[i], v)
        else:
            created = merge_patch({}, v)
            simple = SIMPLE_KEY_FIELDS.get(logical)
            if simple and simple not in created:
                created[simple] = k
            if key_of(created) != k:
                raise OverlayError(f"{where}: new record {k!r} has the key {key_of(created)!r}")
            records.append(created)
    records += list(append or [])
    return {**doc, array: records}


class Resolved:
    def __init__(self, layers, game):
        self.layers = layers          # [(id, own game.json)], root first
        self.game = game              # resolved game.json

    @property
    def root(self):
        return self.layers[0][0]

    @property
    def is_hack(self):
        return len(self.layers) > 1


class Resolver:
    """Resolves games under one or more data roots; earlier roots win (a fixture folder over data/)."""

    def __init__(self, *roots):
        self.roots = [Path(r) for r in roots]

    def _path(self, rel):
        for r in self.roots:
            if (r / rel).is_file():
                return r / rel
        return None

    def read(self, rel):
        p = self._path(rel)
        if p is None:
            raise FileNotFoundError(rel)
        return json.loads(p.read_text(encoding="utf-8"))

    def games(self):
        ids = set()
        for r in self.roots:
            if (r / "games").is_dir():
                ids |= {d.name for d in (r / "games").iterdir() if (d / "game.json").is_file()}
        return sorted(ids)

    def resolve(self, game_id):
        chain, nxt = [], game_id
        while nxt is not None:
            if any(i == nxt for i, _ in chain):
                raise OverlayError("hack base chain loops: " + " -> ".join([i for i, _ in chain] + [nxt]))
            own = self.read(f"games/{nxt}/game.json")
            chain.insert(0, (nxt, own))
            nxt = (own.get("hack") or {}).get("base")
        game = dict(chain[0][1])
        if "version_group" not in game and chain[0][0] in VERSION_GROUPS:
            game["version_group"] = VERSION_GROUPS[chain[0][0]]
        for _, own in chain[1:]:
            game = merge_patch(game, {k: v for k, v in own.items() if k != "patches"})
        return Resolved(chain, game)

    def base_path(self, r, logical):
        if logical in SHARED_FILES:
            return f"{r.game['shared_data']}/{logical}.json"
        name = (r.layers[0][1].get("files") or {}).get(logical, f"{logical}.json")
        return f"games/{r.root}/{name}"

    def file(self, r, logical, default=None):
        """A logical file with every layer's patches applied; ``default`` if no layer has it."""
        p = self._path(self.base_path(r, logical))
        doc = json.loads(p.read_text(encoding="utf-8")) if p else None
        for gid, own in r.layers[1:]:
            name = (own.get("patches") or {}).get(logical)
            if name:
                doc = apply_patch(doc, self.read(f"games/{gid}/{name}"), logical, f"{gid}/{name}")
        return default if doc is None else doc
