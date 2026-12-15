"""Content-addressed sprite store: one copy of each distinct sprite PNG across every game.

The game builds write their sprites to data/games/<id>/sprites/{front,icon}/<species>.png.
FireRed's are LeafGreen's byte for byte, and many Hoenn ones repeat across Ruby, Sapphire
and Emerald, so the APK would carry each one up to three times. This step moves every
sprite to data/shared/gen3/sprites/<kind>/<species>-<sha8>.png (sha8: the first eight hex
digits of the file's SHA-256), points each species' `sprites` paths there, and deletes the
per-game folders. Two games share a file exactly when their PNGs are identical.

Each game's store sits in its own shared folder (game.json `shared_data`): Gold, Silver and
Crystal use data/shared/gen2/sprites.
"""

import hashlib
import json
import shutil
from collections import OrderedDict

STORE = "shared/gen3/sprites"


def store_of(game):
    """The store path (relative to data/) for a game.json: <shared_data>/sprites."""
    return f"{game.get('shared_data') or 'shared/gen3'}/sprites"


def dedupe_sprites(out, dump):
    """Move every game's sprites under data/games into its shared store. Returns (files before, files after)."""
    before, written = 0, set()
    for game_dir in sorted(p for p in (out / "games").iterdir() if (p / "species.json").exists()):
        game_path = game_dir / "game.json"
        game = json.loads(game_path.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
        if game.get("shared_data") not in ("shared/gen3", "shared/gen2"):
            continue  # a game with its own store, written by its own builder (build_platinum.py)
        rel_store = store_of(game)
        store = out / rel_store
        species_path = game_dir / "species.json"
        doc = json.loads(species_path.read_text(encoding="utf-8"), object_pairs_hook=OrderedDict)
        for s in doc["species"]:
            for kind, rel in list(s["sprites"].items()):
                if rel.startswith(rel_store + "/"):
                    continue
                data = (out / rel).read_bytes()
                before += 1
                name = f"{s['id']}-{hashlib.sha256(data).hexdigest()[:8]}.png"
                dest = store / kind / name
                if dest.exists():
                    if dest.read_bytes() != data:
                        raise SystemExit(f"sprite store collision at {dest}")
                else:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(data)
                written.add(dest)
                s["sprites"][kind] = f"{rel_store}/{kind}/{name}"
        dump(species_path, doc)
        game["files"]["sprites"] = f"../../{rel_store}/"
        dump(game_path, game)
        if (game_dir / "sprites").exists():
            shutil.rmtree(game_dir / "sprites")
    return before, len(written)
