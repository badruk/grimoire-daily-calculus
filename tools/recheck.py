#!/usr/bin/env python3
"""Reads the LaTeX of data/problems.txt again, with none of generate.py's code, and compares each of this
widget's own questions with its answer, and both sides of every `=` in its solution, numerically. Needs mpmath."""
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mpmath as mp

mp.mp.dps = 50
FUN = {"sin": mp.sin, "cos": mp.cos, "tan": mp.tan, "sec": mp.sec, "log": mp.log, "arctan": mp.atan, "arcsin": mp.asin}
TOK = re.compile(r"\\left|\\right|\\[a-z]+|\d+|[a-zA-Z]|\S")


SKIP = "--skipped" in sys.argv  # show the lines that are not compared


class Bad(Exception): pass


class Tex:
    def __init__(s, src, env):
        s.t = [t for t in TOK.findall(src.replace(r"\,", " ")) if t not in (r"\left", r"\right")]; s.i = 0; s.env = env; s.bars = 0
    def peek(s): return s.t[s.i] if s.i < len(s.t) else None
    def eat(s, want=None):
        t = s.peek()
        if t is None or (want and t != want): raise Bad(f"{want} not {t}")
        s.i += 1; return t
    def all(s):
        v = s.sum()
        if s.peek() is not None: raise Bad(s.peek())
        return v
    def sum(s):
        v = mp.mpf(0); sign = 1
        if s.peek() in "+-": sign = -1 if s.eat() == "-" else 1
        while True:
            v += sign * s.product()
            if s.peek() not in ("+", "-"): return v
            sign = -1 if s.eat() == "-" else 1
    def product(s):
        v = s.factor()
        while True:
            t = s.peek()
            if t == r"\cdot": s.eat(); v *= s.factor()
            elif t == "/": s.eat(); v /= s.factor()
            elif t is None or t in "+-)}]=" or (t == "|" and s.bars): return v
            else: v *= s.factor()
    def script(s):
        if s.peek() == "{": return s.group()
        t = s.eat(); return mp.mpf(t[0]) if t.isdigit() else s.env[t]
    def group(s): s.eat("{"); b, s.bars = s.bars, 0; v = s.sum(); s.bars = b; s.eat("}"); return v
    def factor(s):
        v = s.atom()
        if s.peek() == "^":
            s.eat(); v = power(v, s.script())
        return v
    def atom(s):
        t = s.eat()
        if t.isdigit(): return mp.mpf(t)
        if t == "(": b, s.bars = s.bars, 0; v = s.sum(); s.bars = b; s.eat(")"); return v
        if t == "|": s.bars += 1; v = s.sum(); s.bars -= 1; s.eat("|"); return abs(v)
        if t == r"\frac": a = s.group(); return a / s.group()
        if t == r"\sqrt":
            n = 2
            if s.peek() == "[": s.eat(); n = int(s.eat()); s.eat("]")
            return power(s.group(), mp.mpf(1) / n)
        if t == r"\pi": return mp.pi
        if t == "e": return mp.e
        if t in s.env: return s.env[t]
        if t[1:] in FUN:
            n = 1
            if s.peek() == "^": s.eat(); n = s.script()
            # the argument: brackets, bars, or one symbol or number
            a = s.atom(); return FUN[t[1:]](a) ** n
        raise Bad(t)


def power(b, e):
    if mp.im(b): raise ValueError("not real")
    b = mp.re(b)
    if b < 0 and e != int(e):
        q = round(1 / abs(float(e % 1 or 1)))
        for d in (3, 5, 7):
            if abs(e * d - mp.nint(e * d)) < 1e-30: return (-1) ** int(mp.nint(e * d)) * (-b) ** e
        raise ValueError("root of a negative number")
    return b ** e


def ev(src, **env): return Tex(src, {k: mp.mpf(v) for k, v in env.items()}).all()
def close(a, b, tol): return abs(a - b) <= tol * (1 + abs(a) + abs(b))


PTS = [mp.mpf(p) for p in ("0.137", "0.3712", "0.8391", "1.2203", "2.417", "-0.4417", "-1.3171", "5.313", "0.0213", "-0.0371", "0.0531", "-7.13", "9.77")]


def compare(f, g, tol=1e-9, pts=PTS):
    n = 0
    for p in pts:
        try: a, b = f(p), g(p)
        except (ZeroDivisionError, ValueError, OverflowError): continue
        if mp.im(a) or mp.im(b) or abs(a) > 1e30: continue
        assert close(a, b, tol), f"at {p}: {mp.nstr(a, 9)} {mp.nstr(b, 9)}"
        n += 1
    assert n, "no point to compare at"


def diff(src, p): return mp.diff(lambda z: ev(src, x=z), p, h=mp.mpf(10) ** -15)


def limit(l, v):
    to, f = re.fullmatch(r"\\lim_\{x \\to (.*?)\} (.*)", l).groups()
    side = {"+": 1, "-": -1}.get(to[-1]) if to[-2:-1] == "^" else 0
    old, mp.mp.dps = mp.mp.dps, 90
    try:
        if "infty" in to: at = [mp.mpf(10) ** k * (-1 if to[0] == "-" else 1) for k in ((2, 2.3) if "e^" in f else (11, 13))]
        else: a = ev(to[:-2] if side else to); at = [a + s * mp.mpf(10) ** -k for k in (9, 10) for s in ((side,) if side else (1, -1))]
        got = [ev(f, x=z) for z in at]
    finally: mp.mp.dps = old
    if "infty" in v: assert all((g < -1e3) if v[0] == "-" else (g > 1e3) for g in got), got
    else: assert all(close(g, ev(v), 1e-5) for g in got), f"{[mp.nstr(g, 8) for g in got]} {v}"


def integral(i, G):
    m = re.fullmatch(r"\\int(?:_\{(.*?)\}\^\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\})? (.*?)(?:\\,)?d([xuw])", i)
    if not m: raise Bad(i)
    a, b, f, v = m.groups(); f = f or "1"
    if a is None: compare(lambda p: mp.diff(lambda z: ev(G.replace("+C", "").replace("+ C", ""), **{v: z}), p, h=mp.mpf(10) ** -15), lambda p: ev(f, **{v: p}), 1e-8)
    elif b == r"\infty": assert close(mp.quad(lambda z: ev(f, x=z), [ev(a), ev(a) + 1, ev(a) + 4, ev(a) + 20, mp.inf]), ev(G), 1e-7), "improper"
    else: assert close(mp.quad(lambda z: ev(f, x=z), mp.linspace(ev(a), ev(b), 4)), ev(G), 1e-9), "definite"


def check(p):
    """What was compared, or an error."""
    pid, *ls = p.split("\n")
    part = {c: [l[1:] for l in ls if l[0] == c] for c in "qhas"}
    q, a = part["q"][0], part["a"][0]
    fs = re.findall(r"\$(.*?)\$", q); ans = re.findall(r"\$(.*?)\$", a)
    mp.mp.dps = 50
    done = []
    try:
        if m := re.match(r"f\(x\)=(.*)", next((f for f in fs if f.startswith("f(x)=")), "")):
            f = m[1]
            if "second" in q: compare(lambda x: mp.diff(lambda z: ev(f, x=z), x, 2, h=mp.mpf(10) ** -12), lambda x: ev(ans[0].split("=", 1)[1], x=x), 1e-8)
            else: compare(lambda x: diff(f, x), lambda x: ev(ans[0].split("=", 1)[1], x=x), 1e-8)
            done.append("derivative")
        elif "slope" in q: assert close(diff(fs[0][2:], ev(fs[1].split("=")[1])), ev(ans[0]), 1e-9); done.append("slope")
        elif "tangent line to" in q:
            f, t = fs[0][2:], ans[0][2:]
            assert close(ev(f, x=0), ev(t, x=0), 1e-9) and close(diff(f, 0), diff(t, 0), 1e-9); done.append("tangent")
        elif "is on the curve" in q:
            px, py = eval(fs[0]); l, r = fs[1].split("="); g = lambda x, y: ev(l, x=x, y=y)
            assert close(g(px, py), ev(r), 1e-12)
            s = -mp.diff(lambda x: g(x, py), px) / mp.diff(lambda y: g(px, y), py); assert close(s, ev(ans[0][3:]), 1e-9); done.append("implicit")
        elif "is tangent to" in q:
            k, c = (int(v.split("=")[1]) for v in ans); at = int(fs[-1][2:]); line = fs[2][2:]; cur = fs[3][2:]
            assert ev(line, x=at, c=c) == ev(cur, x=at, k=k) and close(mp.diff(lambda x: ev(cur, x=x, k=k), at), ev(re.match(r"(-?\d+)x", line)[1]), 1e-9); done.append("parameter")
        elif "Find the constant" in q: limit(re.sub("k", "(%s)" % ans[0][2:], fs[1]), ans[1]); done.append("constant")
        elif fs[0].startswith(r"\lim"): limit(fs[0], ans[0]); done.append("limit")
        elif fs[0].startswith(r"\int"):
            if "+C" in ans[0]: i, G = ans[0].split("=", 1); assert i == fs[0]; integral(i, G); done.append("antiderivative")
            else: integral(fs[0], ans[0]); done.append("definite")
        # the display lines of the solution
        left = None
        for l in part["s"]:
            if not l.startswith("$$"): left = None; continue
            sides = [x.strip() for x in l[2:].split(" = ")] if not l[2:].strip().startswith("=") else [left, l[2:].strip()[1:].strip()]
            if len(sides) < 2 or sides[0] is None: continue
            for r in sides[1:]:
                lhs = sides[0]
                try:
                    if lhs == "f'(x)": compare(lambda x: diff(f, x), lambda x: ev(r, x=x), 1e-8)
                    elif lhs.startswith(r"\lim"): limit(lhs, r)
                    elif lhs.startswith(r"\int") and r"\int" not in r and "lim" not in r: integral(lhs, r)
                    elif not set("ABCkI'") & set(re.sub(r"\\[a-z]+", "", l)) and r"\int" not in l and "t" not in re.sub(r"\\[a-z]+", "", l): compare(lambda x: ev(lhs, x=x), lambda x: ev(r, x=x),
                        pts=[p for p in PTS if p < 0 or r"\to -\infty" not in q])  # a step towards minus infinity is for negative x
                    else: done.append("step skipped"); SKIP and print(l); continue
                    done.append("step")
                except Bad as e: done.append("step skipped"); SKIP and print("unread", e, l)
            left = sides[0]
        return pid, done, None
    except (Bad, AssertionError, KeyError, ValueError, AttributeError, IndexError, TypeError, SyntaxError) as e:
        return pid, done, f"{type(e).__name__} {e} | {q} | {a}"


if __name__ == "__main__":
    text = (Path(__file__).resolve().parent.parent / "data/problems.txt").read_text(encoding="utf-8")
    own = [re.sub(r"\n@.*", "", p).strip() for p in text.split("\n#")[1:] if p.startswith("0.")]
    kinds, bad = Counter(), []
    with ProcessPoolExecutor(6) as ex:
        for pid, done, err in ex.map(check, own, chunksize=20):
            kinds.update(done)
            if err: bad.append(f"{pid}: {err}")
    print(len(own), "problems;", dict(kinds)); print(len(bad), "wrong"); print("\n".join(bad[:25]))
    sys.exit(bool(bad))
