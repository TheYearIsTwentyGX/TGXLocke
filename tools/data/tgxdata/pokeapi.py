"""PokeAPI, read from PokeAPI/api-data: the static mirror of the REST API, pinned to a commit.

``api-data`` holds the REST API's JSON as files (``data/api/v2/<endpoint>/<id>/index.json``),
so pinning its commit pins the data, and the same JSON the live API serves is fetched from
GitHub's raw host, rate-limited and cached by ``remote.PinnedRepo``. PokeAPI is BSD-3.

The helpers here are generic: they take a version group or version name and return records
already shaped towards the contract's ids (``snake_case``). Game builders combine them with a
better source where one exists (a decomp), and use them alone where none does.
"""

from .remote import PinnedRepo

REPO = "PokeAPI/api-data"
ROOT = "data/api/v2"

# The 18 types in PokeAPI's id order, which is also the chart's order in docs.
TYPES = ["normal", "fighting", "flying", "poison", "ground", "rock", "bug", "ghost", "steel",
         "fire", "water", "grass", "electric", "psychic", "ice", "dragon", "dark", "fairy"]

GENERATIONS = {f"generation-{r}": i for i, r in enumerate(
    ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix"], start=1)}


def snake(name):
    """PokeAPI's kebab-case names → the contract's snake_case ids."""
    return name.replace("-", "_")


def tail_id(url):
    return int(url.rstrip("/").rsplit("/", 1)[1])


class PokeAPI:
    def __init__(self, commit, **kw):
        self.repo = PinnedRepo(REPO, commit, **kw)
        self._index = {}

    def path(self, endpoint, ident=None):
        return f"{ROOT}/{endpoint}/index.json" if ident is None else f"{ROOT}/{endpoint}/{ident}/index.json"

    def resource(self, endpoint, ident):
        """One resource by numeric id or by name (names resolve through the endpoint's index)."""
        if isinstance(ident, str) and not ident.isdigit():
            ident = self.id_of(endpoint, ident)
        return self.repo.json(self.path(endpoint, ident))

    def index(self, endpoint):
        """name → id for an endpoint, from its index file."""
        if endpoint not in self._index:
            data = self.repo.json(self.path(endpoint))
            self._index[endpoint] = {r["name"]: tail_id(r["url"]) for r in data["results"]}
        return self._index[endpoint]

    def id_of(self, endpoint, name):
        try:
            return self.index(endpoint)[name]
        except KeyError:
            raise KeyError(f"PokeAPI has no {endpoint} named {name!r}") from None

    def paths_read(self):
        """Every cached file of this pin: for the lock digest."""
        root = self.repo.root
        return sorted(str(p.relative_to(root)) for p in root.rglob("index.json"))

    # ------------------------------------------------------------ type chart

    def type_chart(self, generation):
        """``chart[attacker][defender]`` for a generation, from each type's (past) damage relations.

        ``past_damage_relations[].generation`` is the last generation a type had those relations,
        so a generation reads the earliest past entry at or after it, else the current ones.
        Types introduced later than ``generation`` are left out.
        """
        records = {t: self.resource("type", t) for t in TYPES}
        present = [t for t in TYPES if GENERATIONS[records[t]["generation"]["name"]] <= generation]
        chart = {}
        for t in present:
            rel = records[t]["damage_relations"]
            past = sorted(
                (p for p in records[t].get("past_damage_relations", []) if GENERATIONS[p["generation"]["name"]] >= generation),
                key=lambda p: GENERATIONS[p["generation"]["name"]],
            )
            if past:
                rel = past[0]["damage_relations"]
            row = {d: 1.0 for d in present}
            for key, mult in (("double_damage_to", 2.0), ("half_damage_to", 0.5), ("no_damage_to", 0.0)):
                for d in rel[key]:
                    if d["name"] in row:
                        row[d["name"]] = mult
            chart[t] = row
        return chart
