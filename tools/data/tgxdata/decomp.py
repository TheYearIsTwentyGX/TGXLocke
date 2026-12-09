"""Low-level readers for the pret/pokefirered decompilation.

Everything here is version-aware: a `Decomp` is opened for one game version
("FIRERED" or "LEAFGREEN") and every C header / asm script it reads is first run
through a tiny preprocessor that resolves `#if defined(X)` / `.ifdef X` blocks
for that version.
"""

import json
import re
from pathlib import Path


# ---------------------------------------------------------------- preprocessor

def _eval_cond(expr, defines):
    expr = expr.strip()
    expr = re.sub(r"defined\s*\(\s*(\w+)\s*\)", lambda m: "1" if m.group(1) in defines else "0", expr)
    expr = re.sub(r"defined\s+(\w+)", lambda m: "1" if m.group(1) in defines else "0", expr)
    expr = expr.replace("&&", " and ").replace("||", " or ")
    expr = re.sub(r"!(?!=)", " not ", expr)
    # Any identifier left over is an undefined macro → 0 (C semantics).
    expr = re.sub(r"\b[A-Za-z_]\w*\b", lambda m: m.group(0) if m.group(0) in ("and", "or", "not") else ("1" if m.group(0) in defines else "0"), expr)
    try:
        return bool(eval(expr, {"__builtins__": {}}, {}))
    except Exception:
        return False


def preprocess(text, defines):
    """Resolve #if/#ifdef/#elif/#else/#endif and .ifdef/.ifndef/.else/.endif."""
    out = []
    # stack of (parent_active, this_branch_active, any_branch_taken)
    stack = []
    active = True
    for line in text.split("\n"):
        s = line.strip()
        m = re.match(r"#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)", s) or re.match(r"\.(if|ifdef|ifndef|else|endif)\b(.*)", s)
        if m and not (s.startswith(".if") and m.group(1) == "if"):
            kw, rest = m.group(1), m.group(2).strip()
            if kw in ("if", "ifdef", "ifndef"):
                if kw == "ifdef":
                    cond = rest.split()[0] in defines
                elif kw == "ifndef":
                    cond = rest.split()[0] not in defines
                else:
                    cond = _eval_cond(rest, defines)
                stack.append([active, active and cond, cond])
                active = active and cond
            elif kw == "elif":
                parent, _, taken = stack[-1]
                cond = (not taken) and _eval_cond(rest, defines)
                stack[-1] = [parent, parent and cond, taken or cond]
                active = parent and cond
            elif kw == "else":
                parent, _, taken = stack[-1]
                stack[-1] = [parent, parent and not taken, True]
                active = parent and not taken
            elif kw == "endif":
                parent, _, _ = stack.pop()
                active = parent
            continue
        if active:
            out.append(line)
    return "\n".join(out)


def strip_c_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


# ---------------------------------------------------------------- C helpers

def split_top(s, sep=","):
    """Split on `sep` at nesting depth 0 (ignores (), {}, [] and strings)."""
    parts, depth, cur, q = [], 0, [], None
    for ch in s:
        if q:
            cur.append(ch)
            if ch == q:
                q = None
            continue
        if ch in "\"'":
            q = ch
        elif ch in "({[":
            depth += 1
        elif ch in ")}]":
            depth -= 1
        if ch == sep and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    tail = "".join(cur).strip()
    if tail:
        parts.append(tail)
    return parts


def match_brace(text, i):
    """Given text[i] == '{', return index just past the matching '}'."""
    depth = 0
    q = None
    for j in range(i, len(text)):
        ch = text[j]
        if q:
            if ch == q and text[j - 1] != "\\":
                q = None
            continue
        if ch in "\"'":
            q = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return j + 1
    raise ValueError("unbalanced braces")


def designated_entries(text, start_pattern=None):
    """Yield (key, body) for `[KEY] = { body }` or `[KEY] = expr,` entries.

    If start_pattern is given, only the initializer following its first match is
    scanned.
    """
    if start_pattern:
        m = re.search(start_pattern, text)
        if not m:
            raise ValueError(f"pattern not found: {start_pattern}")
        i = text.index("{", m.end())
        text = text[i + 1:match_brace(text, i) - 1]
    pos = 0
    rx = re.compile(r"\[\s*([A-Za-z_][\w\s+\-*()]*?)\s*\]\s*=\s*")
    while True:
        m = rx.search(text, pos)
        if not m:
            return
        key = m.group(1).strip()
        j = m.end()
        if text[j] == "{":
            k = match_brace(text, j)
            yield key, text[j + 1:k - 1]
            pos = k
        else:
            # scalar until the next top-level comma
            depth, k = 0, j
            while k < len(text):
                ch = text[k]
                if ch in "({[":
                    depth += 1
                elif ch in ")}]":
                    if depth == 0:
                        break
                    depth -= 1
                elif ch == "," and depth == 0:
                    break
                k += 1
            yield key, text[j:k].strip()
            pos = k


def struct_fields(body):
    """Parse `.a = 1, .b = {X, Y}, ...` into {a: '1', b: '{X, Y}'}."""
    fields = {}
    for part in split_top(body):
        m = re.match(r"\.(\w+)\s*=\s*(.*)$", part, re.S)
        if m:
            fields[m.group(1)] = m.group(2).strip()
    return fields


def brace_list(value):
    v = value.strip()
    if v.startswith("{") and v.endswith("}"):
        v = v[1:-1]
    return [x for x in split_top(v) if x]


def c_string(value):
    m = re.search(r'_\(\s*"(.*?)"\s*\)', value, re.S)
    return m.group(1) if m else None


# ---------------------------------------------------------------- Decomp

class Decomp:
    def __init__(self, root, version):
        self.root = Path(root)
        assert version in ("FIRERED", "LEAFGREEN")
        self.version = version
        self.defines = {version}
        self._consts = None
        self._cache = {}

    def path(self, rel):
        return self.root / rel

    def read(self, rel, comments=False):
        key = (rel, comments)
        if key not in self._cache:
            t = self.path(rel).read_text(encoding="utf-8")
            if not comments:
                t = strip_c_comments(t) if not rel.endswith(".inc") and not rel.endswith(".s") else _strip_asm_comments(t)
            self._cache[key] = preprocess(t, self.defines)
        return self._cache[key]

    def json(self, rel):
        return json.loads(self.path(rel).read_text(encoding="utf-8"))

    # -- constants --------------------------------------------------------
    def consts(self):
        """name -> int for every #define/enum in include/constants we can evaluate."""
        if self._consts is not None:
            return self._consts
        c = {}
        files = sorted((self.root / "include/constants").glob("*.h"))
        for f in files:
            text = preprocess(strip_c_comments(f.read_text(encoding="utf-8")), self.defines)
            for m in re.finditer(r"^\s*#define\s+(\w+)\s+(.+)$", text, re.M):
                c.setdefault(m.group(1), m.group(2).strip())
            for m in re.finditer(r"enum\s*\w*\s*\{(.*?)\}", text, re.S):
                prev = None
                for item in split_top(m.group(1)):
                    if not item:
                        continue
                    if "=" in item:
                        name, val = [x.strip() for x in item.split("=", 1)]
                    else:
                        name, val = item.strip(), (f"({prev}) + 1" if prev else "0")
                    c.setdefault(name, val)
                    prev = name
        resolved = {}

        def ev(name, depth=0):
            if name in resolved:
                return resolved[name]
            v = c.get(name)
            if v is None or depth > 40:
                return None
            expr = re.sub(r"\b(\d+)u\b", r"\1", v, flags=re.I)

            def sub(m):
                tok = m.group(0)
                if tok in c:
                    r = ev(tok, depth + 1)
                    if r is None:
                        raise ValueError
                    return str(r)
                raise ValueError

            try:
                expr2 = re.sub(r"\b[A-Za-z_]\w*\b", sub, expr)
                expr2 = expr2.replace("/", "//")
                val = int(eval(expr2, {"__builtins__": {}}, {}))
            except Exception:
                return None
            resolved[name] = val
            return val

        for k in list(c):
            ev(k)
        self._consts = resolved
        return resolved

    def const(self, name):
        return self.consts()[name]

    # -- asm scripts --------------------------------------------------------
    def script_blocks(self):
        """label -> list of instruction lines, for every map/common script."""
        if "blocks" in self._cache:
            return self._cache["blocks"]
        files = sorted((self.root / "data/maps").glob("*/scripts.inc")) + sorted((self.root / "data/scripts").glob("*.inc"))
        files += [self.root / "data/event_scripts.s"]
        blocks = {}
        owner = {}
        for f in files:
            rel = str(f.relative_to(self.root))
            text = self.read(rel)
            label = None
            for line in text.split("\n"):
                s = line.strip()
                if not s:
                    continue
                m = re.match(r"^([A-Za-z_]\w*)::?$", s)
                if m:
                    label = m.group(1)
                    blocks.setdefault(label, [])
                    owner[label] = rel
                    continue
                if label:
                    blocks[label].append(s)
        self._cache["blocks"] = blocks
        self._cache["block_owner"] = owner
        return blocks

    def reachable(self, label, stop=lambda l: False):
        """Labels reachable from `label` through goto/call/case/etc."""
        blocks = self.script_blocks()
        seen, stack, order = set(), [label], []
        while stack:
            l = stack.pop()
            if l in seen or l not in blocks:
                continue
            seen.add(l)
            order.append(l)
            if stop(l) and l != label:
                continue
            for line in blocks[l]:
                for ref in re.findall(r"\b([A-Z][A-Za-z0-9]*_[A-Za-z0-9_]*EventScript_\w+|EventScript_\w+|[A-Z]\w*_EventScript\w*)\b", line):
                    if ref not in seen:
                        stack.append(ref)
        return order

    # -- maps ----------------------------------------------------------------
    def maps(self):
        if "maps" not in self._cache:
            out = {}
            for f in sorted((self.root / "data/maps").glob("*/map.json")):
                m = json.loads(f.read_text(encoding="utf-8"))
                out[m["id"]] = m
            self._cache["maps"] = out
        return self._cache["maps"]


def _strip_asm_comments(text):
    out = []
    for line in text.split("\n"):
        # '@' starts a comment in GNU as for ARM, but not inside strings
        if "@" in line and '"' not in line:
            line = line.split("@", 1)[0]
        out.append(line)
    return "\n".join(out)


def titlecase(name):
    """'MR. MIME' -> 'Mr. Mime', 'POKé BALL' -> 'Poké Ball', 'TM28' kept."""
    keep_upper = {"PP", "HP", "TM", "HM", "SS", "S.S.", "TV", "PC", "UFO", "EXP.", "X", "TMV", "HQ", "SP.", "LV.", "KO"}

    def word(w):
        if not w:
            return w
        if w in keep_upper or any(ch.isdigit() for ch in w):
            return w
        if w.upper() == "POKéMON" or w.upper() == "POKÉMON":
            return "Pokémon"
        out, cap = [], True
        for ch in w:
            if cap and ch.isalpha():
                out.append(ch.upper())
                cap = False
            else:
                out.append(ch.lower())
            if ch in "-.":
                cap = True
        return "".join(out)

    return " ".join(word(w) for w in name.split(" "))


def const_to_id(const, prefix):
    """SPECIES_MR_MIME -> 'mr_mime'."""
    assert const.startswith(prefix), (const, prefix)
    return const[len(prefix):].lower()
