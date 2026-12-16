#!/usr/bin/env python3
"""Download the raw sources into the shared source cache (tgxdata/cachedir.py: ~/.cache/tgxlocke/data, or $TGX_DATA_CACHE).

    python3 tools/data/fetch.py              # decomp tarballs and Smogon ADV/GSC sets (pinned in sources.lock.json)
    python3 tools/data/fetch.py --pokemondb  # also the pokemondb.net pages validate.py cross-checks

After this, build.py and validate.py run fully offline.
"""

import argparse
import hashlib
import json
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tgxdata.cachedir import CACHE  # noqa: E402
UA = "Mozilla/5.0 (compatible; tgxlocke-data-pipeline/1.0)"

# Species whose learnsets validate.py compares with pokemondb.net (every Gen 3 game's tab).
POKEMONDB_SAMPLE = ["bulbasaur", "charmander", "squirtle", "pidgey", "pikachu", "sandshrew", "vulpix", "nidoran-f",
                    "abra", "geodude", "gastly", "onix", "slowpoke", "magikarp", "lapras", "eevee", "snorlax",
                    "dratini", "mewtwo", "dugtrio", "chansey", "pinsir", "hitmonlee", "deoxys",
                    # Hoenn (Ruby/Sapphire and Emerald tabs): starters, early routes, tutor-heavy and Emerald-changed species.
                    "treecko", "torchic", "mudkip", "zigzagoon", "wurmple", "ralts", "shroomish", "slakoth", "makuhita",
                    "aron", "electrike", "roselia", "carvanha", "wailmer", "numel", "trapinch", "swablu", "feebas",
                    "castform", "absol", "bagon", "beldum", "kecleon", "spheal", "mew", "gengar"]

# Species whose Gen 2 learnsets validate.py compares with pokemondb.net's /moves/2 pages (Gold/Silver and Crystal tabs).
POKEMONDB_SAMPLE_GEN2 = ["chikorita", "cyndaquil", "totodile", "sentret", "hoothoot", "spinarak", "mareep", "togepi", "marill",
                         "sudowoodo", "hoppip", "aipom", "sunkern", "yanma", "wooper", "murkrow", "misdreavus", "girafarig",
                         "dunsparce", "gligar", "snubbull", "qwilfish", "heracross", "sneasel", "teddiursa", "larvitar",
                         "pikachu", "gengar", "dratini", "eevee", "lugia", "ho-oh"]

# Species whose Platinum learnsets validate.py compares with pokemondb.net's /moves/4 pages (Platinum tab).
POKEMONDB_SAMPLE_GEN4 = ["turtwig", "chimchar", "piplup", "starly", "bidoof", "kricketot", "shinx", "budew", "cranidos", "shieldon",
                         "combee", "pachirisu", "buizel", "cherubi", "drifloon", "buneary", "glameow", "stunky", "bronzor", "gible",
                         "riolu", "hippopotas", "skorupi", "croagunk", "snover", "eevee", "gastly", "geodude", "magikarp", "togepi"]
# More /moves/4 pages for the HeartGold/SoulSilver tab: Johto species, whose tutor and egg moves differ most.
POKEMONDB_SAMPLE_GEN4 += ["chikorita", "cyndaquil", "totodile", "sentret", "hoothoot", "ledyba", "spinarak", "mareep", "sudowoodo",
                          "wooper", "murkrow", "misdreavus", "dunsparce", "snubbull", "heracross", "sneasel", "teddiursa", "swinub",
                          "skarmory", "houndour", "phanpy", "larvitar", "tyrogue", "dratini"]

# Species whose Gen 1 learnsets validate.py compares with pokemondb.net's /moves/1 pages (Red/Blue and Yellow tabs).
POKEMONDB_SAMPLE_GEN1 = ["bulbasaur", "charmander", "squirtle", "caterpie", "pidgey", "rattata", "pikachu", "nidoran-m", "clefairy",
                         "jigglypuff", "zubat", "oddish", "diglett", "meowth", "psyduck", "mankey", "abra", "machop", "geodude",
                         "gastly", "onix", "magikarp", "lapras", "eevee", "snorlax", "articuno", "dratini", "mewtwo", "mew", "jynx"]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


# Decomp tarballs in sources.lock.json: FRLG, the Hoenn games (Emerald; Ruby and Sapphire), Gen 2
# (pokegold builds Gold and Silver; pokecrystal), then the ROM hacks built on pokeemerald (tgxdata/expansion.py).
DECOMPS = ["pokefirered", "pokeemerald", "pokeruby", "pokegold", "pokecrystal", "pokered", "pokeyellow", "emerald_imperium", "inclement_emerald"]

# Smogon set files in sources.lock.json: lock key -> generation.
SMOGON = {"smogon_sets": 3, "smogon_sets_gen2": 2, "smogon_sets_gen1": 1}


def fetch_decomp(lock, allow_mismatch, name="pokefirered"):
    src = lock[name]
    tar = CACHE / f"{name}.tar.gz"
    dest = CACHE / "src" / src.get("dir", f"{name}-{src['commit']}")
    if dest.exists():
        print(f"decomp already extracted at {dest}")
        return
    if not tar.exists():
        print(f"downloading {src['tarball']}")
        tar.write_bytes(get(src["tarball"]))
    digest = hashlib.sha256(tar.read_bytes()).hexdigest()
    if digest != src["sha256"]:
        msg = f"sha256 mismatch for {tar}: {digest} != {src['sha256']}"
        if not allow_mismatch:
            sys.exit(msg + " (re-run with --allow-hash-mismatch if GitHub re-packed the archive)")
        print("warning:", msg)
    (CACHE / "src").mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar) as tf:
        tf.extractall(CACHE / "src", filter="data")
    print(f"extracted to {dest}")


def smogon_path(lock, key="smogon_sets"):
    return CACHE / "smogon" / f"gen{SMOGON[key]}-{lock[key]['commit']}.json"


def fetch_smogon(lock, allow_mismatch, key="smogon_sets"):
    """Smogon's sets (ADV, GSC) from the pkmn/smogon repo, pinned to a commit."""
    src = lock[key]
    dest = smogon_path(lock, key)
    if not dest.exists():
        print(f"downloading {src['raw']}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(get(src["raw"]))
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    if digest != src["sha256"]:
        msg = f"sha256 mismatch for {dest}: {digest} != {src['sha256']}"
        if not allow_mismatch:
            dest.unlink()
            sys.exit(msg)
        print("warning:", msg)

# Species whose Gen 5 learnsets validate.py compares with pokemondb.net's /moves/5 pages (Black/White and Black 2/White 2 tabs).
POKEMONDB_SAMPLE_GEN5 = ["snivy", "tepig", "oshawott", "patrat", "lillipup", "purrloin", "pidove", "blitzle", "roggenrola", "woobat",
                         "drilbur", "timburr", "tympole", "sewaddle", "venipede", "cottonee", "sandile", "darumaka", "dwebble", "scraggy",
                         "zorua", "minccino", "gothita", "solosis", "ducklett", "vanillite", "deerling", "karrablast", "foongus", "joltik",
                         "ferroseed", "klink", "litwick", "axew", "cubchoo", "mienfoo", "golett", "pawniard", "rufflet", "deino",
                         "larvesta", "riolu", "eevee", "magikarp", "gible"]


# Species whose Gen 6 learnsets validate.py compares with pokemondb.net's /moves/6 pages (X/Y and Omega Ruby/Alpha Sapphire tabs).
POKEMONDB_SAMPLE_GEN6 = ["chespin", "fennekin", "froakie", "bunnelby", "fletchling", "scatterbug", "litleo", "flabebe", "skiddo",
                         "pancham", "espurr", "honedge", "spritzee", "swirlix", "inkay", "binacle", "skrelp", "clauncher",
                         "helioptile", "tyrunt", "amaura", "hawlucha", "dedenne", "carbink", "goomy", "klefki", "phantump",
                         "pumpkaboo", "bergmite", "noibat", "treecko", "torchic", "mudkip", "zigzagoon", "ralts", "aron",
                         "eevee", "riolu", "magikarp", "beldum"]


# Species whose Brilliant Diamond and Shining Pearl learnsets validate.py compares with pokemondb.net's /moves/8 pages.
POKEMONDB_SAMPLE_GEN8_BDSP = ["turtwig", "chimchar", "piplup", "starly", "bidoof", "kricketot", "shinx", "budew", "cranidos",
                              "shieldon", "burmy", "combee", "pachirisu", "buizel", "cherubi", "shellos", "drifloon", "buneary",
                              "glameow", "chingling", "stunky", "bronzor", "bonsly", "happiny", "chatot", "spiritomb", "gible",
                              "munchlax", "hippopotas", "skorupi", "croagunk", "carnivine", "finneon", "snover", "abra", "geodude",
                              "zubat", "ponyta", "machop", "togepi", "feebas", "larvitar", "eevee", "riolu", "magikarp"]

# Species whose Gen 8 learnsets validate.py compares with pokemondb.net's /moves/8 pages (Sword/Shield tab, with TRs).
POKEMONDB_SAMPLE_GEN8 = ["grookey", "scorbunny", "sobble", "skwovet", "rookidee", "blipbug", "nickit", "gossifleur", "wooloo",
                         "chewtle", "yamper", "rolycoly", "applin", "silicobra", "cramorant", "arrokuda", "toxel", "sizzlipede",
                         "clobbopus", "sinistea", "hatenna", "impidimp", "milcery", "falinks", "pincurchin", "snom", "stonjourner",
                         "eiscue", "morpeko", "cufant", "dracozolt", "duraludon", "dreepy", "zigzagoon", "corsola", "sirfetchd",
                         "eevee", "magikarp", "charmander", "riolu"]

# Species whose Scarlet and Violet learnsets validate.py compares with pokemondb.net's /moves/9 pages (Scarlet/Violet tab).
POKEMONDB_SAMPLE_GEN9 = ["sprigatito", "fuecoco", "quaxly", "lechonk", "tarountula", "nymble", "pawmi", "tandemaus", "fidough",
                         "smoliv", "squawkabilly", "nacli", "charcadet", "tadbulb", "wattrel", "maschiff", "shroodle", "bramblin",
                         "toedscool", "klawf", "capsakid", "rellor", "flittle", "tinkatink", "wiglett", "bombirdier", "finizen",
                         "varoom", "cyclizar", "orthworm", "glimmet", "greavard", "flamigo", "cetoddle", "veluza", "dondozo",
                         "tatsugiri", "frigibax", "gimmighoul", "eevee", "magikarp", "riolu"]


def fetch_pokemondb(delay):
    out = CACHE / "pokemondb"
    out.mkdir(parents=True, exist_ok=True)
    for slug, gen in [(x, 3) for x in POKEMONDB_SAMPLE] + [(x, 2) for x in POKEMONDB_SAMPLE_GEN2] + [(x, 4) for x in POKEMONDB_SAMPLE_GEN4] + [(x, 1) for x in POKEMONDB_SAMPLE_GEN1] + [(x, 5) for x in POKEMONDB_SAMPLE_GEN5] + [(x, 6) for x in POKEMONDB_SAMPLE_GEN6] + [(x, 8) for x in POKEMONDB_SAMPLE_GEN8_BDSP] + [(x, 8) for x in POKEMONDB_SAMPLE_GEN8] + [(x, 9) for x in POKEMONDB_SAMPLE_GEN9]:
        f = out / f"{slug}-moves-{gen}.html"
        if f.exists():
            continue
        url = f"https://pokemondb.net/pokedex/{slug}/moves/{gen}"
        print("fetching", url)
        f.write_bytes(get(url))
        time.sleep(delay)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pokemondb", action="store_true", help="also fetch pokemondb.net learnset pages for validation")
    ap.add_argument("--delay", type=float, default=2.0, help="seconds between pokemondb requests")
    ap.add_argument("--allow-hash-mismatch", action="store_true")
    a = ap.parse_args()
    CACHE.mkdir(exist_ok=True)
    lock = json.loads((HERE / "sources.lock.json").read_text())
    for name in DECOMPS:
        fetch_decomp(lock, a.allow_hash_mismatch, name)
    for key in SMOGON:
        fetch_smogon(lock, a.allow_hash_mismatch, key)
    if a.pokemondb:
        fetch_pokemondb(a.delay)


if __name__ == "__main__":
    main()
