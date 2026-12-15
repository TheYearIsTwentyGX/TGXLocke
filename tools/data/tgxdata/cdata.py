"""Reading C data tables through the real C preprocessor.

pokeemerald-expansion's data headers are built from macros, `#if` blocks on config values
and X-macros (`FOREACH_TM`), which the small preprocessor in decomp.py cannot follow. Here
the system ``cpp`` (any GCC or Clang; the decomp's own build needs one) expands a source
file exactly as the hack's Makefile would, and this module parses what comes out:

- ``preprocess(root, src, ...)`` runs ``cpp`` from the decomp root. Headers the decomp's
  build generates (``map_groups.h``, ``layouts.h``) are stubbed empty in a scratch folder.
- ``tables(text, names)`` finds top-level initialised arrays (``gSpeciesInfo[] = {...}``).
- ``parse_init(text)`` turns a C initializer into Python: designated fields become dicts,
  ``[index] =`` entries become ``{index: value}`` maps, positional lists become lists, and
  every scalar is an :class:`Expr` (its tokens) until :meth:`Consts.eval` gives it a value.
- :class:`Consts` holds the integer value of every ``#define``/``enum`` constant the decomp
  declares, from one probe file run through the same ``cpp``.

Standard library plus a ``cpp`` executable on PATH. No code from the hack is executed.
"""

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

GENERATED_STUBS = ["map_groups.h", "constants/map_groups.h", "constants/layouts.h"]

TOKEN = re.compile(r"""
    (?P<ws>\s+)
  | (?P<str>"(?:\\.|[^"\\])*")
  | (?P<chr>'(?:\\.|[^'\\])*')
  | (?P<num>0[xX][0-9a-fA-F]+[uUlL]*|\d+\.\d*(?:[eE][-+]?\d+)?[fF]?|\.\d+|\d+[uUlL]*)
  | (?P<id>[A-Za-z_]\w*)
  | (?P<op><<=|>>=|\.\.\.|<<|>>|<=|>=|==|!=|&&|\|\||->|\+\+|--|[-+*/%&|^~!<>?:=,;.(){}\[\]#])
""", re.X)


def cpp_exe():
    exe = os.environ.get("TGX_CPP") or shutil.which("cpp")
    if not exe:
        raise SystemExit("the hack converters need a C preprocessor: install cpp (gcc) or set TGX_CPP")
    return exe


def preprocess(root, src, flags=(), extra_stubs=()):
    """`cpp` over one source file of a decomp at `root`; returns the expanded text (no line markers)."""
    root = Path(root).resolve()
    with tempfile.TemporaryDirectory(prefix="tgx-cpp-") as tmp:
        stubs = Path(tmp)
        for s in list(GENERATED_STUBS) + list(extra_stubs):
            p = stubs / s
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("")
        cmd = [cpp_exe(), "-P", "-Wno-trigraphs", "-iquote", "include", "-iquote", "gflib", "-iquote", str(stubs),
               *flags, str(root / src)]
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            raise SystemExit(f"cpp failed on {root / src}:\n{r.stderr[-2000:]}")
        return r.stdout


def preprocess_text(root, text, flags=()):
    """`cpp` over a probe written to a temporary file inside the scratch folder."""
    with tempfile.TemporaryDirectory(prefix="tgx-probe-") as tmp:
        probe = Path(tmp) / "probe.c"
        probe.write_text(text, encoding="utf-8")
        return preprocess(root, probe, flags)


# ---------------------------------------------------------------- tokens and expressions

class Expr:
    """An unevaluated C expression: its tokens."""
    __slots__ = ("toks",)

    def __init__(self, toks):
        self.toks = toks

    def __repr__(self):
        return "Expr(" + " ".join(self.toks) + ")"

    @property
    def text(self):
        return " ".join(self.toks)

    def ident(self):
        """The identifier this expression is, after stripping casts and `&`; None otherwise."""
        t = [x for x in self.toks]
        while t and t[0] in ("&", "("):
            if t[0] == "(" and len(t) > 2 and t[-1] == ")":
                t = t[1:-1]
            elif t[0] == "&":
                t = t[1:]
            else:
                break
        return t[0] if len(t) == 1 and re.match(r"[A-Za-z_]\w*$", t[0]) else None

    def string(self):
        """The C string this expression spells (`_("a" "b")`, `COMPOUND_STRING(...)` after cpp), or None."""
        parts = [unescape(t[1:-1]) for t in self.toks if t.startswith('"')]
        return "".join(parts) if parts else None


def tokenize(text):
    out = []
    for m in TOKEN.finditer(text):
        k = m.lastgroup
        if k == "ws":
            continue
        out.append(m.group())
    return out


def unescape(s):
    return (s.replace("\\n", "\n").replace("\\l", "\n").replace("\\p", "\n\n").replace('\\"', '"')
            .replace("\\'", "'").replace("\\\\", "\\"))


# ---------------------------------------------------------------- initializers

def match_close(text, i, open_ch="{", close_ch="}"):
    """Index just past the bracket matching text[i] (an opening one), skipping strings and chars."""
    depth, n, q = 0, len(text), None
    while i < n:
        c = text[i]
        if q:
            if c == "\\":
                i += 2
                continue
            if c == q:
                q = None
        elif c in "\"'":
            q = c
        elif c == open_ch:
            depth += 1
        elif c == close_ch:
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("unbalanced brackets")


def tables(text, names):
    """name -> initializer text (from `{` to its `}`) for each top-level `... name[...] = {` in `text`."""
    out = {}
    for name in names:
        m = re.search(r"\b" + re.escape(name) + r"\s*(?:\[[^\]=]*\])+\s*=\s*", text)
        if not m:
            continue
        i = m.end()
        while text[i] != "{":
            i += 1
        out[name] = text[i:match_close(text, i)]
    return out


def all_tables(text, type_pattern):
    """name -> initializer text for every array declared with a type matching `type_pattern`."""
    out = {}
    for m in re.finditer(r"(?:static\s+)?const\s+(?:" + type_pattern + r")\s+(\w+)\s*(?:\[[^\]=]*\])+\s*=\s*\{", text):
        i = m.end() - 1
        out[m.group(1)] = text[i:match_close(text, i)]
    return out


class _P:
    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < len(self.t) else None

    def take(self):
        self.i += 1
        return self.t[self.i - 1]


def parse_init(text):
    """A C initializer (`{ ... }` or an expression) as Python values; see the module doc."""
    p = _P(tokenize(text))
    return _value(p)


def _skip_cast(p):
    # `(const struct Evolution[]) { ... }` or `(const u8[]) _("...")`: drop the parenthesised type.
    if p.peek() == "(" and p.peek(1) in ("const", "struct", "u8", "u16", "u32", "s8", "s16", "s32", "enum"):
        depth = 0
        while True:
            t = p.take()
            depth += t == "("
            depth -= t == ")"
            if depth == 0:
                break


def _value(p):
    _skip_cast(p)
    if p.peek() == "{":
        return _brace(p)
    toks, depth = [], 0
    while p.peek() is not None:
        t = p.peek()
        if depth == 0 and t in (",", "}", ";"):
            break
        if t in "([":
            depth += 1
        elif t in ")]":
            depth -= 1
        elif t == "{" and depth == 0 and toks and toks[-1] == ")":
            # a compound literal after a cast inside an expression: parse it as a value
            return _brace(p)
        toks.append(p.take())
    return Expr(toks)


def _brace(p):
    assert p.take() == "{"
    fields, items, indexed = {}, [], {}
    while p.peek() != "}":
        if p.peek() == ".":
            p.take()
            name = p.take()
            while p.peek() == ".":  # .a.b = x (rare)
                p.take()
                name += "." + p.take()
            assert p.take() == "=", name
            fields[name] = _value(p)
        elif p.peek() == "[":
            p.take()
            toks, depth = [], 0
            while not (p.peek() == "]" and depth == 0):
                t = p.take()
                depth += t == "["
                depth -= t == "]"
                toks.append(t)
            p.take()
            assert p.take() == "="
            indexed[Expr(toks)] = _value(p)
        else:
            items.append(_value(p))
        if p.peek() == ",":
            p.take()
    p.take()
    if indexed:
        return Indexed(indexed)
    if fields and not items:
        return fields
    if fields:
        fields["_"] = items
        return fields
    return items


class Indexed(dict):
    """`{ [KEY] = value, ... }`: Expr keys, in source order."""


# ---------------------------------------------------------------- constants

class Consts:
    """Integer values of a decomp's constants, from `#define`s and `enum`s, evaluated by cpp."""

    def __init__(self, values, order):
        self.values = values      # name -> int
        self.order = order        # name -> declaration index (for picking canonical names)
        self._rev = {}
        self.allowed = {}

    @classmethod
    def probe(cls, root, headers, names, flags=(), enum_text=""):
        """Value of each name in `names`: a probe file includes `headers` and spells `@@ "NAME" @@ NAME`."""
        body = "".join(f'#include "{h}"\n' for h in headers)
        body += "\n".join(f'@@ "{n}" @@ {n}' for n in names) + "\n"
        out = preprocess_text(root, body, flags)
        vals, order = {}, {}
        enums = _enum_values(out + "\n" + enum_text)
        tail = out[out.find("@@"):] if "@@" in out else ""
        c = cls(dict(enums), {n: i for i, n in enumerate(enums)})
        for i, m in enumerate(re.finditer(r'^@@ "(\w+)" @@ (.*)$', tail, re.M)):
            name, expr = m.group(1), m.group(2).strip()
            v = c.try_eval(Expr(tokenize(expr)))
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                vals[name] = int(v)
                order[name] = 100000 + i
        c.values.update(vals)
        c.order.update(order)
        return c

    def reverse(self, prefix):
        """value -> canonical name among constants starting with `prefix` (the first declared).

        `allow(prefix, set)` limits a prefix to the names one header declares, so that
        MOVE_EFFECT_* or ITEM_USE_* never stand in for a move or an item."""
        if prefix not in self._rev:
            ok = self.allowed.get(prefix)
            r = {}
            for n, v in sorted(((n, v) for n, v in self.values.items() if n.startswith(prefix) and (ok is None or n in ok)),
                               key=lambda x: self.order.get(x[0], 0)):
                r.setdefault(v, n)
            self._rev[prefix] = r
        return self._rev[prefix]

    def allow(self, prefix, names):
        self.allowed[prefix] = set(names)
        self._rev.pop(prefix, None)

    def name(self, value, prefix):
        v = self.eval(value) if isinstance(value, Expr) else value
        return self.reverse(prefix).get(v)

    def eval(self, e, env=None):
        v = self.try_eval(e, env)
        if v is None:
            raise ValueError(f"cannot evaluate {e}")
        return v

    def try_eval(self, e, env=None):
        if isinstance(e, (int, float)):
            return e
        if not isinstance(e, Expr) or not e.toks:
            return None
        try:
            return _Eval(e.toks, self.values if env is None else {**self.values, **env}).run()
        except (_Unknown, IndexError, ZeroDivisionError, ValueError, TypeError):
            return None


def _enum_values(text):
    out = {}
    for m in re.finditer(r"\benum\b\s*\w*\s*(?::\s*\w+\s*)?\{", text):
        i = m.end() - 1
        try:
            body = text[i + 1:match_close(text, i) - 1]
        except ValueError:
            continue
        nxt = 0
        for part in _split_commas(body):
            part = part.strip()
            if not part:
                continue
            if "=" in part:
                name, expr = part.split("=", 1)
                name = name.strip()
                try:
                    v = _Eval(tokenize(expr), out).run()
                except Exception:
                    v = None
                if not isinstance(v, (int, float)):
                    continue
                nxt = int(v)
            else:
                name = part
            if re.match(r"[A-Za-z_]\w*$", name):
                out[name] = nxt
                nxt += 1
    return out


def _split_commas(s):
    parts, depth, cur = [], 0, []
    for ch in s:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return parts


class _Unknown(Exception):
    pass


class _Eval:
    """Pratt parser over C constant-expression tokens: ints, floats, ?:, casts, sizeof-free."""
    BIN = {"||": 1, "&&": 2, "|": 3, "^": 4, "&": 5, "==": 6, "!=": 6, "<": 7, ">": 7, "<=": 7, ">=": 7,
           "<<": 8, ">>": 8, "+": 9, "-": 9, "*": 10, "/": 10, "%": 10}
    TYPES = {"u8", "u16", "u32", "s8", "s16", "s32", "int", "unsigned", "signed", "long", "char", "short", "bool8", "bool32",
             "const", "float", "uint8_t", "uint16_t", "uint32_t"}

    def __init__(self, toks, env):
        self.t, self.i, self.env = toks, 0, env

    def run(self):
        v = self.expr(0)
        if self.i != len(self.t):
            raise _Unknown(self.t[self.i:])
        return v

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def expr(self, minp):
        lhs = self.unary()
        while True:
            op = self.peek()
            if op == "?" and minp == 0:
                self.i += 1
                a = self.expr(0)
                assert self.t[self.i] == ":"
                self.i += 1
                b = self.expr(0)
                lhs = a if lhs else b
                continue
            p = self.BIN.get(op)
            if p is None or p <= minp:
                return lhs
            self.i += 1
            rhs = self.expr(p)
            lhs = self.apply(op, lhs, rhs)

    @staticmethod
    def apply(op, a, b):
        if op == "/":
            return a / b if isinstance(a, float) or isinstance(b, float) else int(a / b)
        if op == "%":
            return int(a % b)
        return {"||": lambda: int(bool(a) or bool(b)), "&&": lambda: int(bool(a) and bool(b)), "|": lambda: a | b,
                "^": lambda: a ^ b, "&": lambda: a & b, "==": lambda: int(a == b), "!=": lambda: int(a != b),
                "<": lambda: int(a < b), ">": lambda: int(a > b), "<=": lambda: int(a <= b), ">=": lambda: int(a >= b),
                "<<": lambda: a << b, ">>": lambda: a >> b, "+": lambda: a + b, "-": lambda: a - b, "*": lambda: a * b}[op]()

    def unary(self):
        t = self.peek()
        if t is None:
            raise _Unknown("end")
        self.i += 1
        if t == "-":
            return -self.unary()
        if t == "+":
            return self.unary()
        if t == "!":
            return int(not self.unary())
        if t == "~":
            return ~self.unary()
        if t == "(":
            # a cast: (u8) x
            j = self.i
            while j < len(self.t) and (self.t[j] in self.TYPES or self.t[j].endswith("_t")):
                j += 1
            if j > self.i and j < len(self.t) and self.t[j] == ")":
                self.i = j + 1
                return self.unary()
            v = self.expr(0)
            if self.peek() != ")":
                raise _Unknown("paren")
            self.i += 1
            return v
        if t[0].isdigit() or (t[0] == "." and len(t) > 1):
            s = t.rstrip("uUlLfF") if not t.lower().startswith("0x") else t.rstrip("uUlL")
            if s.lower().startswith("0x"):
                return int(s, 16)
            if "." in s or "e" in s.lower():
                return float(s)
            return int(s, 8) if len(s) > 1 and s.startswith("0") else int(s)
        if t.startswith("'"):
            return ord(unescape(t[1:-1]))
        if t in ("TRUE", "true"):
            return 1
        if t in ("FALSE", "false", "NULL"):
            return 0
        if t in self.env:
            return self.env[t]
        raise _Unknown(t)
