"""Where the pipeline caches its fetched sources.

Every source is pinned by a lock file (``sources.lock.json`` and the ``*_bulbapedia.lock.json`` page
pins), so one cache can serve every checkout and worktree. It defaults to ``~/.cache/tgxlocke/data``;
set ``TGX_DATA_CACHE`` to use another directory (``TGX_DATA_CACHE=tools/data/.cache`` keeps the old
per-checkout cache). A relative path is taken from the current directory. ``python3 -I`` keeps the
environment variable: it only ignores ``PYTHON*`` ones.

Standard library only.
"""

import os
from pathlib import Path

ENV = "TGX_DATA_CACHE"


def cache_root():
    env = os.environ.get(ENV)
    if env:
        return Path(env).expanduser().resolve()
    return Path.home() / ".cache" / "tgxlocke" / "data"


CACHE = cache_root()
