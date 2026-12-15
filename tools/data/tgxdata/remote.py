"""Pinned, cached, rate-limited reads of files from public GitHub repositories.

Every non-decomp source the pipeline uses is a file in a git repository pinned to a commit
(PokeAPI/api-data, PokeAPI/sprites, pret/pokeplatinum, pkmn/smogon). Files are fetched from
``raw.githubusercontent.com/<repo>/<commit>/<path>``, so a commit fixes their bytes. Each file
is cached once under ``tools/data/.cache/remote/<owner>__<name>@<commit>/<path>``; later builds
run offline. Requests are spaced to at most ``rate`` per second and retried with backoff on
429 and 5xx. ``digest(paths)`` hashes the (path, sha256) pairs of a set of files, so a lock
file can record exactly what a build read.

Standard library only.
"""

import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (compatible; tgxlocke-data-pipeline/1.0)"
CACHE = Path(__file__).resolve().parent.parent / ".cache" / "remote"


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
        self.fetched = 0

    def url(self, path):
        return f"https://raw.githubusercontent.com/{self.repo}/{self.commit}/{path}"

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

    def json(self, path, missing_ok=False):
        data = self.get(path, missing_ok=missing_ok)
        return None if data is None else json.loads(data)

    def _download(self, path):
        delay = 2.0
        for attempt in range(6):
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

    def digest(self, paths):
        """sha256 over sorted 'path sha256' lines of the given cached files: what a lock records."""
        h = hashlib.sha256()
        for p in sorted(set(paths)):
            h.update(f"{p} {hashlib.sha256(self.get(p)).hexdigest()}\n".encode())
        return h.hexdigest()
