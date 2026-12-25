"""A small algebra for tools/generate.py: an expression knows its LaTeX and its value.

What a problem shows is written from the same object that is checked, so the two cannot differ.
"""
from fractions import Fraction as F
from math import gcd

import mpmath as mp

mp.mp.dps = 40
TRIG = ("sin", "cos", "tan", "sec", "csc", "cot")


class E:
    def __add__(s, o): return add(s, o)
    def __radd__(s, o): return add(o, s)
    def __sub__(s, o): return add(s, mul(-1, o))
    def __rsub__(s, o): return add(o, mul(-1, s))
    def __mul__(s, o): return mul(s, o)
    def __rmul__(s, o): return mul(o, s)
    def __truediv__(s, o): return mul(s, power(o, -1))
    def __rtruediv__(s, o): return mul(o, power(s, -1))
    def __neg__(s): return mul(-1, s)
    def __pow__(s, n): return power(s, n)
    def __eq__(s, o): return isinstance(o, E) and s.key == o.key
    def __hash__(s): return hash(s.key)
    def __str__(s): return s.tex()


class Num(E):
    def __init__(s, c): s.c = F(c); s.key = ("n", s.c)
    def ev(s, env): return mp.mpf(s.c.numerator) / s.c.denominator
    def tex(s): return ftex(s.c)


class Sym(E):
    def __init__(s, name, value=None): s.name, s.value = name, value; s.key = ("s", name)
    def ev(s, env): return s.value() if s.value else env[s.name]
    def tex(s): return s.name


class Add(E):
    def __init__(s, ts): s.ts = ts; s.key = ("a", tuple(sorted((t.key for t in ts), key=repr)))
    def ev(s, env): return mp.fsum(t.ev(env) for t in s.ts)
    def tex(s):
        out = ""
        ts = [t.tex() for t in s.ts]
        if len(ts) == 2 and ts[0][0] == "-" != ts[1][0]: ts.reverse()
        for x in ts:
            out += x if not out else (" - " + x[1:] if x.startswith("-") else " + " + x)
        return out


class Fn(E):
    def __init__(s, name, arg): s.name, s.arg = name, arg; s.key = ("f", name, arg.key)
    def ev(s, env):
        v = s.arg.ev(env)
        if s.name == "abs": return abs(v)
        return getattr(mp, {"log": "log", "arctan": "atan", "arcsin": "asin"}.get(s.name, s.name))(v)
    def tex(s, n=1):
        if s.name == "abs": return r"\left|%s\right|" % s.arg
        up = "^{%s}" % ftex(F(n)) if n != 1 else ""
        if isinstance(s.arg, Sym) or (isinstance(s.arg, Num) and s.arg.c.denominator == 1 and s.arg.c >= 0):
            return r"\%s%s %s" % (s.name, up, s.arg)
        if isinstance(s.arg, Fn) and s.arg.name == "abs":
            return r"\%s%s%s" % (s.name, up, s.arg)
        return r"\%s%s%s" % (s.name, up, par(s.arg))


class Ex(E):
    """base^arg, for an arg that is not a number."""
    def __init__(s, base, arg): s.base, s.arg = base, arg; s.key = ("e", base.key, arg.key)
    def ev(s, env): return s.base.ev(env) ** s.arg.ev(env)
    def tex(s):
        b = s.base.tex() if isinstance(s.base, Sym) or (isinstance(s.base, Num) and s.base.c > 0 and s.base.c.denominator == 1) else par(s.base)
        return "%s^{%s}" % (b, s.arg)


class Mul(E):
    """c times powers with number exponents."""
    def __init__(s, c, fs): s.c, s.fs = c, fs; s.key = ("m", c, tuple(sorted(((b.key, n) for b, n in fs), key=repr)))
    def ev(s, env):
        v = mp.mpf(s.c.numerator) / s.c.denominator
        for b, n in s.fs:
            x = b.ev(env)
            if n.denominator % 2 and n.denominator > 1 and x < 0:
                r = -mp.root(-x, n.denominator)
                v *= r ** n.numerator
            else:
                v *= mp.sqrt(x) ** n.numerator if n.denominator == 2 else x ** (mp.mpf(n.numerator) / n.denominator)
        return v
    def tex(s):
        fs = sorted(s.fs, key=lambda f: rank(f[0]))
        up = [(b, n) for b, n in fs if n > 0]
        down = [(b, -n) for b, n in fs if n < 0]
        c = abs(s.c)
        sign = "-" if s.c < 0 else ""
        if down:
            return r"%s\frac{%s}{%s}" % (sign, prod(c.numerator, up, True), prod(c.denominator, down, True))
        if c.denominator > 1 and len(up) == 1 and up[0][1] == 1:
            return r"%s\frac{%s}{%d}" % (sign, prod(c.numerator, up, True), c.denominator)
        if c.denominator > 1:
            return sign + ftex(c) + prod(1, up, False)
        return sign + prod(c.numerator, up, False)


E_ = Sym("e", lambda: mp.e)
PI = Sym(r"\pi", lambda: mp.pi)
x, u, t, y, h = (Sym(n) for n in "xutyh")


def ftex(c):
    if c.denominator == 1: return str(c.numerator)
    return r"%s\frac{%d}{%d}" % ("-" if c < 0 else "", abs(c.numerator), c.denominator)


def par(e):
    s = str(e)
    return r"\left(%s\right)" % s if r"\frac" in s or r"\sqrt" in s or r"\left" in s or "^" in s else "(%s)" % s


def rank(b):
    if isinstance(b, Num): return 0
    if isinstance(b, Ex) and isinstance(b.base, Num): return 0.5
    if isinstance(b, Fn) and const(b): return 5.5
    if b is PI or b == PI: return 2
    if isinstance(b, Sym): return 3
    if isinstance(b, Ex): return 4
    if isinstance(b, Add): return 5
    return 6


def prod(c, fs, alone):
    bits = [] if c == 1 and fs else [str(c)]
    for b, n in fs:
        if n.denominator > 1 and n.numerator == 1:
            s = r"\sqrt%s{%s}" % ("" if n.denominator == 2 else "[%d]" % n.denominator, b)
        elif isinstance(b, Fn) and b.name in TRIG and n.denominator == 1 and n > 0:
            s = b.tex(n)
        elif n == 1:
            s = par(b) if isinstance(b, Add) and not (alone and len(fs) == 1 and c == 1) else str(b)
        else:
            e = "%d/%d" % (n.numerator, n.denominator) if n.denominator > 1 else str(n.numerator)
            if isinstance(b, Ex): s = "%s^{%s}" % (par(b), e)
            else: s = "%s^{%s}" % (b if isinstance(b, Sym) or isinstance(b, Num) and b.c.denominator == 1 else par(b), e)
        if bits and (s[0].isdigit() or s.startswith(r"\frac")):
            bits.append(r"\cdot ")
        bits.append(s + (" " if s[-1].isalpha() else ""))
    return "".join(bits).strip()


def wrap(e): return e if isinstance(e, E) else Num(e)


def add(*es):
    terms, order = {}, []
    def put(e, k):
        if isinstance(e, Add):
            for q in e.ts: put(q, k)
            return
        if isinstance(e, Mul) and len(e.fs) == 1 and isinstance(e.fs[0][0], Add) and e.fs[0][1] == 1:
            for q in e.fs[0][0].ts: put(q, k * e.c)
            return
        if isinstance(e, Num): c, b = e.c, Num(1)
        elif isinstance(e, Mul): c, b = e.c, mul(*(power(b, n) for b, n in e.fs))
        else: c, b = F(1), e
        if b not in terms: terms[b] = F(0); order.append(b)
        terms[b] += c * k
    for e in es: put(wrap(e), F(1))
    ts = [mul(terms[b], b) for b in order if terms[b]]
    return Num(0) if not ts else ts[0] if len(ts) == 1 else Add(ts)


def mul(*es):
    c, fs, order, ex = F(1), {}, [], {}
    def put(e, n):
        nonlocal c
        if isinstance(e, Num):
            if n.denominator == 1: c *= e.c ** int(n); return
        if isinstance(e, Mul) and n == 1:
            c *= e.c
            for b, m in e.fs: put(b, m)
            return
        if isinstance(e, Ex) and n.denominator == 1:
            if e.base not in ex: ex[e.base] = Num(0); order.append(("ex", e.base))
            ex[e.base] = ex[e.base] + mul(n, e.arg)
            return
        if e not in fs: fs[e] = F(0); order.append(e)
        fs[e] += n
    for e in es: put(wrap(e), F(1))
    out = []
    for b in order:
        if isinstance(b, tuple):
            a = ex[b[1]]
            if isinstance(a, Num):
                p = power(b[1], a.c)
                if isinstance(p, Num): c *= p.c
                elif isinstance(p, Mul): c *= p.c; out += p.fs
                else: out.append((p, F(1)))
            else: out.append((Ex(b[1], a), F(1)))
        elif fs[b]:
            if isinstance(b, Num) and fs[b].denominator == 1: c *= b.c ** int(fs[b])
            else: out.append((b, fs[b]))
    if c == 0: return Num(0)
    roots = [(b, n) for b, n in out if isinstance(b, Num) and n in (F(1, 2), F(-1, 2))]
    if len(roots) > 1 or any(n < 0 for _, n in roots):
        r = F(1)
        for b, n in roots: r *= b.c if n > 0 else 1 / b.c
        k = power(Num(r), F(1, 2))
        out = [f for f in out if f not in roots]
        if isinstance(k, Num): c *= k.c
        else:
            if isinstance(k, Mul): c *= k.c; out = k.fs + out
    if not out: return Num(c)
    if c == 1 and len(out) == 1 and out[0][1] == 1: return out[0][0]
    return Mul(c, out)


def power(b, n):
    b = wrap(b)
    if isinstance(n, E) and not isinstance(n, Num): return Ex(b, n)
    n = n.c if isinstance(n, Num) else F(n)
    if n == 0: return Num(1)
    if n == 1: return b
    if isinstance(b, Num):
        if n.denominator == 1: return Num(b.c ** int(n))
        if n.denominator == 2:
            q = b.c ** abs(n.numerator)
            if n < 0: q = 1 / q
            k, m = 1, q.numerator * q.denominator
            d = 2
            while d * d <= m:
                while m % (d * d) == 0: m //= d * d; k *= d
                d += 1
            c = F(k, q.denominator)
            return Num(c) if m == 1 else Mul(c, [(Num(m), F(1, 2))])
        r = round(float(abs(b.c.numerator)) ** (1 / n.denominator)); d = round(float(b.c.denominator) ** (1 / n.denominator))
        if r ** n.denominator == abs(b.c.numerator) and d ** n.denominator == b.c.denominator and b.c > 0:
            return Num(F(r, d) ** n.numerator)
        return Mul(F(1), [(b, n)])
    if isinstance(b, Ex): return Ex(b.base, mul(n, b.arg))
    if isinstance(b, Mul) and n.denominator == 1:
        return mul(Num(b.c ** int(n)), *(power(q, m * n) if isinstance(q, Num) else Mul(F(1), [(q, m * n)]) if m * n != 1 else q for q, m in b.fs))
    if isinstance(b, Mul) and len(b.fs) == 1 and b.c == 1 and b.fs[0][1].denominator > 1:
        return power(b.fs[0][0], b.fs[0][1] * n)
    return Mul(F(1), [(b, n)])


def exp(a): return Ex(E_, a) if not isinstance(wrap(a), Num) else power(E_, a)
def sqrt(a): return power(a, F(1, 2))
def fn(name): return lambda a: Fn(name, wrap(a))


sin, cos, tan, sec, log, arctan, arcsin, Abs = map(fn, ("sin", "cos", "tan", "sec", "log", "arctan", "arcsin", "abs"))


def has(e, v):
    if isinstance(e, Sym): return e == v
    if isinstance(e, Add): return any(has(q, v) for q in e.ts)
    if isinstance(e, Mul): return any(has(b, v) for b, _ in e.fs)
    if isinstance(e, Fn): return has(e.arg, v)
    if isinstance(e, Ex): return has(e.base, v) or has(e.arg, v)
    return False


def const(e): return not any(has(e, v) for v in (x, u, t, y, h))


def subs(e, v, w):
    if isinstance(e, Sym): return w if e == v else e
    if isinstance(e, Add): return add(*(subs(q, v, w) for q in e.ts))
    if isinstance(e, Mul): return mul(e.c, *(power(subs(b, v, w), n) for b, n in e.fs))
    if isinstance(e, Fn): return Fn(e.name, subs(e.arg, v, w))
    if isinstance(e, Ex): return power(subs(e.base, v, w), subs(e.arg, v, w))
    return e


OUTER = {
    "sin": lambda a: cos(a), "cos": lambda a: -sin(a), "tan": lambda a: sec(a) ** 2, "sec": lambda a: sec(a) * tan(a),
    "log": lambda a: 1 / a, "arctan": lambda a: 1 / (1 + a ** 2), "arcsin": lambda a: 1 / sqrt(1 - a ** 2),
}


def D(e, v=x):
    if not has(e, v): return Num(0)
    if isinstance(e, Sym): return Num(1)
    if isinstance(e, Add): return add(*(D(q, v) for q in e.ts))
    if isinstance(e, Fn): return OUTER[e.name](e.arg) * D(e.arg, v)
    if isinstance(e, Ex):
        if not has(e.base, v): return (e if e.base == E_ else log(e.base) * e) * D(e.arg, v)
        return e * (D(e.arg, v) * log(e.base) + e.arg * D(e.base, v) / e.base)
    out = []
    for i, (b, n) in enumerate(e.fs):
        if has(b, v):
            out.append(mul(e.c * n, *(power(q, m) for j, (q, m) in enumerate(e.fs) if j != i), power(b, n - 1), D(b, v)))
    return add(*out)


def expand(e):
    """Products and whole powers of sums multiplied out."""
    if isinstance(e, Add): return add(*map(expand, e.ts))
    if isinstance(e, Mul):
        sums = [Num(e.c)]
        for b, n in e.fs:
            for _ in range(int(n) if isinstance(b, Add) and n > 0 and n.denominator == 1 else 1):
                b1 = expand(b) if isinstance(b, Add) and n > 0 and n.denominator == 1 else power(b, n)
                sums = [mul(p, q) for p in sums for q in (b1.ts if isinstance(b1, Add) else [b1])]
        return add(*sums)
    return e


def factor(e):
    """The common factors of a sum taken out."""
    if not isinstance(e, Add): return e
    ms = [(t.c, dict(t.fs)) if isinstance(t, Mul) else (t.c, {}) if isinstance(t, Num) else (F(1), {t: F(1)}) for t in e.ts]
    n = d = 0
    for c, _ in ms: n = gcd(n, abs(c.numerator)); d = d * c.denominator // gcd(d, c.denominator) if d else c.denominator
    k = F(n, d) * (-1 if all(c < 0 for c, _ in ms) else 1)
    com = [Num(k)]
    for b in ms[0][1]:
        ns = [fs.get(b, F(0)) for _, fs in ms]
        if min(ns) > 0 or max(ns) < 0 or (min(ns) < 0): com.append(power(b, min(ns)))
    com = mul(*com)
    return mul(com, descending(add(*(expand(q / com) for q in e.ts))))


def descending(e):
    """A polynomial with its highest power first."""
    def deg(q):
        if isinstance(q, Num): return 0
        if isinstance(q, Sym): return 1
        if isinstance(q, Mul) and len(q.fs) == 1 and isinstance(q.fs[0][0], Sym): return q.fs[0][1]
    if isinstance(e, Add) and all(deg(q) is not None for q in e.ts): return Add(sorted(e.ts, key=lambda q: -deg(q)))
    return e


def val(e, **env): return wrap(e).ev({k: mp.mpf(v) if not isinstance(v, mp.mpf) else v for k, v in env.items()})
