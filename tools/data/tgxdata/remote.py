"""Pinned, cached, rate-limited reads of files from public GitHub repositories.

Every non-decomp source the pipeline uses is a file in a git repository pinned to a commit
(PokeAPI/api-data, PokeAPI/sprites, pret/pokeplatinum, pkmn/smogon). Files are fetched from
``raw.githubusercontent.com/<repo>/<commit>/<path>``, so a commit fixes their bytes. Each file
is cached once under ``<cache>/remote/<owner>__<name>@<commit>/<path>`` (``<cache>`` from cachedir.py); later builds
run offline. Requests are spaced to at most ``rate`` per second and retried with backoff on
429 and 5xx. ``digest(paths)`` hashes the (path, sha256) pairs of a set of files, so a lock
file can record exactly what a build read.

Standard library only.
"""

import hashlib
import json
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (compatible; tgxlocke-data-pipeline/1.0)"
from .cachedir import CACHE as ROOT
CACHE = ROOT / "remote"


class OfflineError(RuntimeError):
    """A file is not cached and the fetcher was told not to use the network."""


class PinnedRepo:
    def __init__(self, repo, commit, rate=4.0, offline=False, cache=CACHE, verbose=False):
        if len(commit) != 40:
            raise ValueError(f"pin {repo} to a full commit sha, not {commit!r}")
        self.repo, self.commit, self.offline, self.verbose = repo, commit, offline, verbose
        self.min_interval = 1.0 / rate if rate > 0 else 0.0
        self.root = Path(cache) / f"{repo.replace('/', '__')}@{commit}"
        self._last = 0.0
        self._lock = threading.Lock()
        self.fetched = 0

    def url(self, path):
        return f"https://raw.githubusercontent.com/{self.repo}/{self.commit}/{urllib.parse.quote(path)}"

    def cached(self, path):
        return self.root / path

    def has(self, path):
        return self.cached(path).is_file()

    def get(self, path, missing_ok=False):
        """The file's bytes, from the cache or (once) from GitHub. None if missing and missing_ok."""
        dest = self.cached(path)
        miss = dest.with_name(dest.name + ".404")
        if dest.is_file():
            return dest.read_bytes()
        if miss.is_file():
            if missing_ok:
                return None
            raise FileNotFoundError(f"{self.repo}@{self.commit[:8]}: {path} does not exist")
        if self.offline:
            raise OfflineError(f"{path} from {self.repo} is not cached; run the fetch step with network")
        data = self._download(path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if data is None:
            miss.write_bytes(b"")
            if missing_ok:
                return None
            raise FileNotFoundError(f"{self.repo}@{self.commit[:8]}: {path} does not exist")
        tmp = dest.with_name(dest.name + ".part")
        tmp.write_bytes(data)
        tmp.replace(dest)
        return data

    def read_text(self, path):
        return self.get(path).decode("utf-8")

    def json(self, path, missing_ok=False):
        data = self.get(path, missing_ok=missing_ok)
        return None if data is None else json.loads(data)

    def _download(self, path):
        delay = 2.0
        for attempt in range(6):
            with self._lock:  # the rate is for all threads together
                wait = self._last + self.min_interval - time.monotonic()
                if wait > 0:
                    time.sleep(wait)
                self._last = time.monotonic()
            req = urllib.request.Request(self.url(path), headers={"User-Agent": UA})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    self.fetched += 1
                    if self.verbose and self.fetched % 100 == 0:
                        print(f"  {self.repo}: {self.fetched} files fetched", file=sys.stderr)
                    return r.read()
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None
                if e.code != 429 and e.code < 500:
                    raise
            except (urllib.error.URLError, TimeoutError):
                if attempt == 5:
                    raise
            time.sleep(delay)
            delay *= 2
        raise RuntimeError(f"giving up on {self.url(path)}")

    def get_many(self, paths, workers=6, missing_ok=True):
        """Caches many files with a few threads; the request rate stays capped at ``rate``."""
        from concurrent.futures import ThreadPoolExecutor
        todo = [p for p in paths if not self.has(p) and not self.cached(p).with_name(self.cached(p).name + ".404").is_file()]
        with ThreadPoolExecutor(workers) as pool:
            list(pool.map(lambda p: self.get(p, missing_ok=missing_ok), todo))
        return len(todo)

    def tree(self):
        """Every file path in the repository at the pinned commit (GitHub's tree API, one request, cached)."""
        dest = self.root / ".tree.json"
        if not dest.is_file():
            if self.offline:
                raise OfflineError(f"the file list of {self.repo} is not cached; run the fetch step with network")
            url = f"https://api.github.com/repos/{self.repo}/git/trees/{self.commit}?recursive=1"
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.loads(r.read())
            if data.get("truncated"):
                raise RuntimeError(f"{self.repo}: the tree listing is truncated")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(json.dumps(sorted(x["path"] for x in data["tree"] if x["type"] == "blob")))
        return json.loads(dest.read_text())

    def digest(self, paths):
        """sha256 over sorted 'path sha256' lines of the given cached files: what a lock records."""
        h = hashlib.sha256()
        for p in sorted(set(paths)):
            h.update(f"{p} {hashlib.sha256(self.get(p)).hexdigest()}\n".encode())
        return h.hexdigest()
