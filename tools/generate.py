#!/usr/bin/env python3
"""Write data/problems.txt: the problems of data/clp.txt and this widget's own, 365 in each list.

Needs mpmath. Every formula of a solution is checked with numbers: derivatives and antiderivatives against
numerical differentiation, integrals against quadrature, limits against values near the point.
"""
import itertools
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from algebra import *  # noqa: F403

ROOT = Path(__file__).resolve().parent.parent
PER_LIST = 365
SPARE = 12  # extra problems, for those that another list has too
FAMILIES = {}
POINTS = [mp.mpf(v) for v in ("0.137", "0.3712", "0.8391", "1.2203", "2.417", "-0.4417", "-1.3171", "5.313", "0.0213", "-0.0371", "0.0531")]


def family(key):
    def keep(f):
        FAMILIES.setdefault(key, []).append(f)
        return f
    return keep


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol * (1 + abs(a) + abs(b))


def real(f, *a):
    try:
        v = f(*a)
        return v if mp.im(v) == 0 and mp.isfinite(v) and abs(v) < 1e30 else None
    except (ZeroDivisionError, ValueError, OverflowError):
        return None


def same(a, b, v="x", need=3):
    """Two expressions agree wherever both are real."""
    n = 0
    for p in POINTS:
        q, r = real(lambda: val(a, **{v: p})), real(lambda: val(b, **{v: p}))
        if q is None or r is None: continue
        assert close(q, r), f"{a}  is not  {b}  at {p}: {q} {r}"
        n += 1
    assert n >= min(need, 1 if const(a) else need), f"too few points for {a}"


def derives(f, d, v="x"):
    n = 0
    for p in POINTS:
        q = real(lambda: mp.diff(lambda z: val(f, **{v: z}), p, h=mp.mpf(10) ** -12))
        r = real(lambda: val(d, **{v: p}))
        if q is None or r is None: continue
        assert close(q, r, 1e-7), f"derivative of {f} is not {d} at {p}: {q} {r}"
        n += 1
    assert n >= 2, f"too few points for {f}"


def m(e): return "$%s$" % e
def problem(q, hint, answer, *solution): return q, hint, answer, [s for s in solution if s]


def chain(lhs, *es):
    """`lhs = e1`, `= e2` ... as display lines, leaving out what repeats."""
    out, last = [], None
    for e in es:
        if str(e) != last:
            out.append("$$%s= %s" % (lhs + " " if last is None else "", e))
            last = str(e)
    return out


# ---- derivatives

def shorter(*es): return min(es, key=lambda e: len(str(e)))


def answer_line(f, *steps):
    for s in steps: derives(f, s)
    return chain("f'(x)", *steps)


ASK = ["Differentiate $f(x)=%s$.", "Find $f'(x)$ if $f(x)=%s$.", "Compute the derivative of $f(x)=%s$."]


def ask(f): return ASK[len(str(f)) % 3] % f


def by_sum(f, hint="Differentiate term by term."):
    d = D(f)
    return problem(ask(f), hint, "$f'(x)=%s$" % d, "The derivative of a sum is the sum of the derivatives:", *answer_line(f, d))


def by_product(a, b, final=None):
    f = a * b
    d = add(D(a) * b, a * D(b))
    g = final or shorter(d, factor(d))
    raw = "$$f'(x) = %s\\cdot %s + %s\\cdot %s" % tuple(par(e) if isinstance(e, Add) or str(e)[0] == "-" else e for e in (D(a), b, a, D(b)))
    derives(f, d)
    return problem(ask(f), "The function is a product: use $(uv)'=u'v+uv'$.", "$f'(x)=%s$" % g,
                   f"Let $u={a}$ and $v={b}$. Then $u'={D(a)}$ and $v'={D(b)}$.", "By the product rule,", raw, *chain("", *[e for e in (d, g)])[0:2] if not derives(f, g) else [])


def by_quotient(a, b):
    f = a / b
    top = add(D(a) * b, mul(-1, a, D(b)))
    n = factor(descending(expand(top)))
    d = n / b ** 2
    derives(f, d)
    pr = lambda e: par(e) if isinstance(e, Add) or str(e)[0] == "-" else str(e)
    raw = "$$f'(x) = \\frac{%s\\cdot %s - %s\\cdot %s}{%s}" % (pr(D(a)), pr(b), pr(a), pr(D(b)), b ** 2)
    return problem(ask(r"\frac{%s}{%s}" % (a, b)), r"The function is a quotient: use $\left(\frac{u}{v}\right)'=\frac{u'v-uv'}{v^2}$.",
                   "$f'(x)=%s$" % d, f"Let $u={a}$ and $v={b}$. Then $u'={D(a)}$ and $v'={D(b)}$.", "By the quotient rule,", raw, *chain("", d))


def by_chain(outer, inner, note=""):
    """outer is written in u."""
    f = subs(outer, u, inner)
    d = D(f)
    g = shorter(d, factor(d)) if isinstance(d, Add) else d
    derives(f, g)
    du = D(outer, u)
    return problem(ask(f), f"Use the chain rule. The inside function is $u={inner}$.", "$f'(x)=%s$" % g, note,
                   f"With $u={inner}$ the function is ${outer}$.", r"$\frac{d}{du}\{%s\}=%s$ and $u'=%s$." % (outer, du, D(inner)),
                   "Multiply the two, and put $u$ back:", *answer_line(f, g))


def grid(*ranges):
    """Every combination, in a fixed order that looks random, so that the first ones are varied."""
    out = list(itertools.product(*ranges))
    random.Random(len(out)).shuffle(out)
    return out


R = range
SIGNED = [-9, -8, -7, -6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6, 7, 8, 9]


@family("derivatives easy")
def d_poly():
    for a, n, b, k, c in grid(R(2, 8), R(3, 7), SIGNED, (1, 2), SIGNED): yield by_sum(a * x ** n + b * x ** k + c, "Use $(x^n)'=nx^{n-1}$ on each term.")
@family("derivatives easy")
def d_powers():
    for a, b, n, c in grid(R(2, 9), SIGNED, (1, 2, 3), (0, 1, 4)):
        yield by_sum(2 * a * sqrt(x) + b / x ** n + c * x, r"Write the terms as powers: $\sqrt{x}=x^{1/2}$ and $\frac{1}{x^n}=x^{-n}$.")
@family("derivatives easy")
def d_fraction_powers():
    for a, (p, q), b in grid(R(1, 8), ((1, 3), (2, 3), (4, 3), (3, 2), (5, 2), (3, 4), (5, 3)), SIGNED):
        yield by_sum(q * a * x ** F(p, q) + b * x, "The rule $(x^n)'=nx^{n-1}$ holds for fractional $n$ too.")
@family("derivatives easy")
def d_table():
    for a, b, g, k in grid(R(1, 9), SIGNED, (sin(x), cos(x), log(x), exp(x)), (exp(x), x ** 2, x ** 3, cos(x))):
        if g != k: yield by_sum(a * g + b * k, "Take each term by itself; the derivatives are in the table.")
@family("derivatives easy")
def d_product_table():
    for n, g, c in grid(R(1, 7), (sin(x), cos(x), exp(x), log(x), tan(x)), (1, 2, 3, 5)): yield by_product(c * x ** n, g)
@family("derivatives easy")
def d_linear_product():
    for a, b, g in grid(R(1, 7), SIGNED, (exp(x), sin(x), cos(x), log(x))): yield by_product(a * x + b, g)
@family("derivatives easy")
def d_quotient_linear():
    for a, b, c, d in grid(R(1, 6), SIGNED, R(1, 5), SIGNED):
        if a * d != b * c: yield by_quotient(a * x + b, c * x + d)
@family("derivatives easy")
def d_linear_power():
    for a, b, n in grid(R(2, 9), SIGNED, R(3, 9)): yield by_chain(u ** n, a * x + b)
@family("derivatives easy")
def d_linear_inside():
    for a, b, g, c in grid(R(2, 9), (-4, -1, 0, 1, 3, 5), (sin(u), cos(u), exp(u), log(u)), (1, 2, 4)):
        if g != log(u) or b: yield by_chain(c * g, a * x + b)
@family("derivatives easy")
def d_slope():
    for a, b, c, p in grid(R(1, 6), SIGNED, SIGNED, (-2, -1, 1, 2, 3)):
        f = a * x ** 3 + b * x + c
        s = val(D(f), x=p); derives(f, D(f))
        yield problem(f"Find the slope of the curve $y={f}$ at the point where $x={p}$.", "The slope of the curve is the value of the derivative there.", f"${int(s)}$",
                      "Differentiate:", f"$$y' = {D(f)}", f"At $x={p}$ this is ${3 * a}\\cdot {p * p} {'+' if b > 0 else '-'} {abs(b)} = {int(s)}$.")


@family("derivatives medium")
def d_power_exp():
    for n, a, g in grid(R(1, 6), (-4, -3, -2, -1, 2, 3, 4, 5), (exp, )): yield by_product(x ** n, g(a * x))
@family("derivatives medium")
def d_power_trig():
    for n, a, g in grid(R(1, 5), R(2, 7), (sin, cos)): yield by_product(x ** n, g(a * x))
@family("derivatives medium")
def d_quotient_square():
    for a, b, c in grid(R(1, 6), (-5, -3, -2, -1, 0, 1, 2, 4), (1, 2, 3, 4, 5, 9)): yield by_quotient(a * x + b, x ** 2 + c)
@family("derivatives medium")
def d_quotient_table():
    for g, n, c in grid((sin(x), cos(x), exp(x), log(x)), R(1, 6), (1, 3)): yield by_quotient(c * g, x ** n)
    for g, c, k in grid((sin(x), cos(x), exp(x)), (2, 3, 4, 5), (1, 2)): yield by_quotient(k * x, c + g)
@family("derivatives medium")
def d_root():
    for a, b, n in grid(R(1, 7), (1, 2, 3, 5, 7, -1, -4), (2, 3, 4)): yield by_chain(sqrt(u), a * x ** n + b)
@family("derivatives medium")
def d_log_inside():
    for a, b, n in grid(R(1, 5), (1, 2, 3, 5, 7), (2, 3, 4)): yield by_chain(log(u), a * x ** n + b)
@family("derivatives medium")
def d_trig_power():
    for n, a, g in grid(R(2, 7), R(1, 6), (sin, cos)): yield by_chain(u ** n, g(a * x))
@family("derivatives medium")
def d_exp_inside():
    for g, c in grid((x ** 2, -x ** 2, 3 * x ** 2, x ** 3, sin(x), cos(x), tan(x), sin(2 * x), cos(3 * x), sqrt(x), 1 / x, x ** 2 + x, x ** 3 - x), (1, 2, 5)): yield by_chain(c * exp(u), g)
@family("derivatives medium")
def d_inverse_trig():
    for a, g, c in grid(R(2, 8), (arctan(u), arcsin(u)), (1, 3)): yield by_chain(c * g, a * x)
    for n in (2, 3): yield by_chain(arctan(u), x ** n)
@family("derivatives medium")
def d_base():
    for b, i in grid((2, 3, 5, 7, 10), (3 * x, 2 * x, x ** 2, -x, x ** 3)): yield by_chain(Ex(Num(b), u), i)
@family("derivatives medium")
def d_poly_power():
    for a, b, c, n in grid((1, 2, 3), (-3, -1, 1, 2, 4), (1, 5), R(3, 8)): yield by_chain(u ** n, a * x ** 2 + b * x + c)
@family("derivatives medium")
def d_tangent():
    for g, a, b in grid((exp, sin, lambda e: log(1 + e)), R(1, 7), (-3, -2, 1, 2, 4, 5)):
        f = g(a * x) + b
        y0, s = int(mp.nint(val(f, x=0))), int(mp.nint(val(D(f), x=0)))
        derives(f, D(f)); assert close(val(f, x=0), y0) and close(val(D(f), x=0), s)
        yield problem(f"Find the tangent line to the curve $y={f}$ at the point where $x=0$.", "You need the value and the slope at $x=0$: the line is $y=f(0)+f'(0)x$.", f"$y={add(s * x, y0)}$",
                      f"At $x=0$ the value is $y={y0}$.", f"$$y' = {D(f)}", f"At $x=0$ the slope is ${s}$, so the tangent line is $y={add(s * x, y0)}$.")
@family("derivatives medium")
def d_second():
    fs = [x ** n * exp(a * x) for n, a in grid((1, 2), (1, 2, 3, -1, -2))] + [x * sin(a * x) for a in R(1, 5)] + [x * cos(a * x) for a in R(1, 5)]
    fs += [x ** n * log(x) for n in R(1, 6)] + [log(x ** 2 + c) for c in R(1, 7)] + [exp(a * x ** 2) for a in (1, 2, 3, -1, -2)]
    for f in fs:
        d = D(f); e = D(d); g = factor(expand(e)) if isinstance(e, Add) else e
        derives(f, d); derives(d, g)
        yield problem(f"Find the second derivative of $f(x)={f}$.", "Differentiate twice, simplifying in between.", f"$f''(x)={g}$", "The first derivative is", f"$$f'(x) = {d}", "Differentiate again:", f"$$f''(x) = {g}")


@family("derivatives hard")
def d_triple():
    for n, a, b, g in grid((1, 2, 3), (-3, -2, -1, 1, 2, 3), (1, 2, 3, 4), (sin, cos)):
        p, q, r = x ** n, exp(a * x), g(b * x); f = p * q * r
        d = D(f); k = p * q / x; inner = expand(d / k); final = mul(k, inner); derives(f, d); derives(f, final)
        yield problem(ask(f), "With three factors, $(uvw)'=u'vw+uv'w+uvw'$.", f"$f'(x)={final}$", f"Let $u={p}$, $v={q}$, $w={r}$.", f"Then $u'={D(p)}$, $v'={D(q)}$, $w'={D(r)}$.",
                      "Differentiate one factor at a time and add:", *chain("f'(x)", d, final))
@family("derivatives hard")
def d_nested():
    ins = [(sin(u), a * x) for a in (2, 3, 4)] + [(cos(u), a * x) for a in (2, 3, 4)] + [(exp(u), a * x) for a in (1, 2, 3)] + [(u ** 2 + 1, sin(x)), (u ** 2 + 3, cos(x)), (1 + exp(u), 2 * x), (2 + cos(u), 3 * x), (3 + sin(u), 2 * x)]
    for (mid, i), out in grid(ins, (log(u), sqrt(u), exp(u ** 2), arctan(u), sin(u), cos(u), u ** 5, 1 / u ** 2)):
        inner = subs(mid, u, i); f = subs(out, u, inner)
        if isinstance(inner, Ex) and out in (log(u), sqrt(u), exp(u ** 2), u ** 5, 1 / u ** 2) or real(lambda: val(f, x=mp.mpf("0.3712"))) is None: continue
        d = D(f); derives(f, d); a, b = D(out, u), D(inner)
        yield problem(ask(f), f"Apply the chain rule from the outside in; the first inside function is $u={inner}$.", f"$f'(x)={d}$", f"Let $u={inner}$, so that $f={out}$.",
                      r"$\frac{df}{du}=%s$." % a, f"$u$ is itself a composite function: $u'={b}$.", "Multiply, and put $u$ back:", *chain("f'(x)", d))
@family("derivatives hard")
def d_log_diff():
    bases = [x, sin(x), cos(x), x ** 2 + 1, log(x), 2 * x + 1, x ** 2 + 3]
    for b, e in grid(bases, (x, 2 * x, 3 * x, x ** 2, sin(x), sqrt(x), cos(x), 1 / x)):
        f = Ex(b, e); r = add(D(e) * log(b), e * D(b) / b); d = Mul(F(1), [(f, F(1)), (r, F(1))]); derives(f, d)
        yield problem(ask(f), r"Both the base and the exponent depend on $x$: take logarithms first.", f"$f'(x)={d}$", "Take the logarithm of both sides:", r"$$\log f(x) = %s" % (e * log(b)),
                      "Differentiate both sides:", r"$$\frac{f'(x)}{f(x)} = %s" % r, "Multiply by $f(x)$:", f"$$f'(x) = {d}")
@family("derivatives hard")
def d_implicit():
    for a, b, c, p, q in grid((1, 2, 3), (-3, -2, -1, 1, 2, 3), (1, 2, 4), (1, 2, -1), (1, 2, 3, -1)):
        k = a * p * p + b * p * q + c * q * q; top, bot = -(2 * a * p + b * q), b * p + 2 * c * q
        if bot == 0 or k <= 0: continue
        s = Num(F(top, bot)); left = a * x ** 2 + b * x * y + c * y ** 2
        # the curve through (p, q): move along it and compare
        g = lambda z: mp.findroot(lambda w: val(left, x=z, y=w) - k, q)
        assert close(mp.diff(g, p), s.ev({}), 1e-6)
        yield problem(f"The point $({p},{q})$ is on the curve ${left}={k}$. Find $y'$ there.", "Differentiate both sides with respect to $x$, remembering that $y$ depends on $x$.", f"$y'={s}$",
                      "Differentiate both sides:", "$$%s = 0" % add(2 * a * x, b * y).tex() + "" if False else "$$%s + %s y' = 0" % (add(2 * a * x, b * y), par(add(b * x, 2 * c * y))),
                      r"$$y' = -\frac{%s}{%s}" % (add(2 * a * x, b * y), add(b * x, 2 * c * y)), f"At $({p},{q})$:", r"$$y' = -\frac{%d}{%d}%s" % (-top, bot, "" if ftex(F(top, bot)) == r"-\frac{%d}{%d}" % (-top, bot) else " = %s" % s))
@family("derivatives hard")
def d_log_rules():
    for a, b, p, q, r in grid((1, 2, 3, 5), (-4, -2, 0, 1), (2, 3, 4), (2, 3), (1, 5)):
        A, B, C = x + a, x + b, x ** 2 + r
        if a == b: continue
        d = p / A + q / B - 2 * x / C; f = p * log(A) + q * log(B) - log(C); derives(f, d)
        yield problem(r"Differentiate $f(x)=\log\left(\frac{%s}{%s}\right)$, where the function is defined." % (A ** p * B ** q, C), "Simplify with the rules of logarithms before you differentiate.", f"$f'(x)={d}$",
                      "Products become sums, quotients differences and powers factors:", f"$$f(x) = {p}\\log{par(A)} + {q}\\log{par(B)} - \\log{par(C)}" if b else f"$$f(x) = {p}\\log{par(A)} + {q}\\log x - \\log{par(C)}", "Now each term is simple:", f"$$f'(x) = {d}")
@family("derivatives hard")
def d_quotient_exp():
    for a, b, c in grid((-3, -2, -1, 1, 2, 3), (1, 2, 3, 4), (0, 1, 2, 5)): yield by_quotient(exp(a * x), b * x + c) if c else by_quotient(exp(a * x), b * x)
    for a, c in grid(R(1, 6), (1, 2, 3)): yield by_quotient(a + exp(x), c + 2 * exp(x)) if 2 * a != c else by_quotient(a + 1 + exp(x), c + 2 * exp(x))
@family("derivatives hard")
def d_root_product():
    for a, c, n in grid((1, 2, 3, 4), (1, 2, 3, 5, 9), (1, 2, 3)):
        p, q = x ** n, sqrt(a * x ** 2 + c); f = p * q; d = add(D(p) * q, p * D(q)); top = factor(descending(expand(add(D(p) * q ** 2, p * a * x)))); g = top / q; derives(f, d); derives(f, g)
        yield problem(ask(f), "Use the product rule, then put everything over the root.", f"$f'(x)={g}$", f"Let $u={p}$ and $v={q}$.", f"Then $u'={D(p)}$ and, by the chain rule, $v'={D(q)}$.", *chain("f'(x)", d, g))
@family("derivatives hard")
def d_parameter():
    for a, b, p in grid(R(2, 9), R(1, 9), (1, 2, 3, -1, -2)):
        # y = x^2 + kx + b with slope a at p
        k = a - 2 * p
        if k == 0: continue
        yv = p * p + k * p + b
        yield problem(f"Find $k$ and $c$ so that the line $y={a}x+c$ is tangent to the curve $y=x^2+kx+{b}$ at the point where $x={p}$.", "At the point of tangency the slopes are equal, and so are the values.",
                      f"$k={k}$, $c={yv - a * p}$", f"The slope of the curve is $y'=2x+k$. At $x={p}$ it must be ${a}$:", f"$${2 * p} + k = {a}", f"so $k={k}$.", f"The curve has $y={yv}$ at $x={p}$, and the line must have the same value:", f"$${a * p} + c = {yv}", f"so $c={yv - a * p}$.")


# ---- integrals

def dx(f, v=x):
    """`f dx`, a sum in brackets."""
    s = "" if f == Num(1) else str(f)
    if not s: return "d%s" % v
    return (par(f) if isinstance(f, Add) else s) + r"\,d%s" % v


def indefinite(f, G, hint, *steps, ways=("Evaluate $%s$.", "Find $%s$.", "Calculate $%s$.")):
    derives(G, f)
    i = r"\int %s" % dx(f)
    return problem(ways[len(i) % 3] % i, hint, f"${i}={G}+C$", *steps, "$$%s = %s + C" % (i, G))


def definite(f, G, a, b, hint, *steps):
    derives(G, f)
    a, b = wrap(a), wrap(b)
    v = add(subs(G, x, b), -subs(G, x, a))
    n = mp.quad(lambda z: val(f, x=z), [val(a), val(b)])
    assert close(n, val(v), 1e-9), f"{f} {a} {b}: {n} {v}"
    i = r"\int_{%s}^{%s} %s" % (a, b, dx(f))
    return problem(f"Evaluate ${i}$.", hint, f"${v}$", *steps, f"An antiderivative is $F(x)={G}$.", f"By the fundamental theorem of calculus the integral is $F({b})-F({a})$:", r"$$%s = %s" % (i, v))


@family("integrals easy")
def i_poly():
    for a, n, b, c in grid(R(1, 8), (2, 3, 4, 5), SIGNED, SIGNED):
        f = a * x ** n + b * x + c; yield indefinite(f, a * x ** (n + 1) / (n + 1) + b * x ** 2 / 2 + c * x, r"Integrate term by term: $\int x^n\,dx=\frac{x^{n+1}}{n+1}+C$.", "Raise each exponent by one and divide by the new exponent:")
@family("integrals easy")
def i_powers():
    for a, b, n in grid(R(1, 9), SIGNED, (2, 3, 4)):
        yield indefinite(3 * a * sqrt(x) + b / x ** n, 2 * a * x ** F(3, 2) - b / ((n - 1) * x ** (n - 1)), r"Write the terms as powers of $x$.", r"$\sqrt{x}=x^{1/2}$ and $\frac{1}{x^{%d}}=x^{-%d}$. Raise each exponent by one and divide by the new exponent:" % (n, n))
@family("integrals easy")
def i_exp_linear():
    for a, b, c in grid(R(1, 9), (-5, -4, -3, -2, 2, 3, 4, 5), (0, 1, 3)):
        yield indefinite(a * exp(b * x) + c, a * exp(b * x) / b + c * x, r"What do you have to differentiate to get $e^{%s}$?" % (b * x), r"The derivative of $e^{%s}$ is $%s$, so divide by $%d$:" % (b * x, D(exp(b * x)), b))
@family("integrals easy")
def i_trig_linear():
    for a, b, g in grid(R(1, 8), R(2, 8), (sin, cos)):
        G = -a * cos(b * x) / b if g is sin else a * sin(b * x) / b
        yield indefinite(a * g(b * x), G, "Guess the function, differentiate it, and correct the constant.", f"The derivative of ${(cos if g is sin else sin)(b * x)}$ is ${D((cos if g is sin else sin)(b * x))}$. Correct the constant:")
@family("integrals easy")
def i_reciprocal():
    for a, b, c in grid(R(1, 8), R(1, 7), SIGNED):
        yield indefinite(Num(a) / (b * x + c), F(a, b) * log(Abs(b * x + c)), r"The antiderivative of $\frac{1}{u}$ is $\log|u|$.", f"The derivative of $\\log|{b * x + c}|$ is ${Num(b) / (b * x + c)}$. Correct the constant:")
@family("integrals easy")
def i_linear_power():
    for a, b, n in grid(R(2, 8), SIGNED, (2, 3, 4, 5, 6, 7)):
        yield indefinite((a * x + b) ** n, (a * x + b) ** (n + 1) / (a * (n + 1)), f"Try the power ${(a * x + b) ** (n + 1)}$, or substitute $u={a * x + b}$.", f"The derivative of ${(a * x + b) ** (n + 1)}$ is ${D((a * x + b) ** (n + 1))}$, so divide by ${a * (n + 1)}$:")
@family("integrals easy")
def i_def_poly():
    for a, b, p, q in grid(R(1, 7), SIGNED, (-1, 0, 1), (2, 3)):
        yield definite(3 * a * x ** 2 + b, a * x ** 3 + b * x, p, q, "Find an antiderivative and subtract its values at the ends.")
@family("integrals easy")
def i_def_table():
    for a, (f, G, p, q) in grid(R(1, 9), ((sin(x), -cos(x), 0, PI), (cos(x), sin(x), 0, PI / 2), (cos(x), sin(x), 0, PI / 6), (exp(x), exp(x), 0, 1), (exp(x), exp(x), 0, log(3)), (1 / x, log(x), 1, E_), (1 / x, log(x), 1, 5), (1 / x, log(x), 2, 6), (sec(x) ** 2, tan(x), 0, PI / 4), (1 / (1 + x ** 2), arctan(x), 0, 1))):
        yield exact(a * f, a * G, p, q, "The integrand is in the table of antiderivatives.")
@family("integrals easy")
def i_table():
    for a, b, g in grid(R(1, 8), SIGNED, ((1 / (1 + x ** 2), arctan(x)), (sec(x) ** 2, tan(x)), (1 / sqrt(1 - x ** 2), arcsin(x)), (1 / x, log(Abs(x))))):
        yield indefinite(a * g[0] + b * x, a * g[1] + b * x ** 2 / 2, "Both terms are in the table of antiderivatives.", f"The derivative of ${g[1]}$ is ${g[0]}$. Term by term:")


TABLE = {}
for name, vals in {"sin": (0, F(1, 2), None, None, 1, 0), "cos": (1, None, None, F(1, 2), 0, -1), "tan": (0, None, 1, None, None, 0)}.items():
    for ang, v in zip((0, F(1, 6), F(1, 4), F(1, 3), F(1, 2), 1), vals): TABLE[name, ang] = v
TABLE.update({("sin", F(1, 4)): sqrt(Num(2)) / 2, ("cos", F(1, 4)): sqrt(Num(2)) / 2, ("sin", F(1, 3)): sqrt(Num(3)) / 2, ("cos", F(1, 6)): sqrt(Num(3)) / 2, ("tan", F(1, 3)): sqrt(Num(3)), ("tan", F(1, 6)): sqrt(Num(3)) / 3})


def tidy(e):
    """Known values put in: sin(pi/6), log e, arctan 1, e^{log 3} ..."""
    if isinstance(e, Add): return add(*map(tidy, e.ts))
    if isinstance(e, Mul): return mul(e.c, *(power(tidy(b), n) for b, n in e.fs))
    if isinstance(e, Ex):
        a = tidy(e.arg); k = a / log(wrap(1) * 1) if False else None
        if e.base == E_:
            if isinstance(a, Fn) and a.name == "log": return a.arg
            if isinstance(a, Mul) and len(a.fs) == 1 and isinstance(a.fs[0][0], Fn) and a.fs[0][0].name == "log" and a.fs[0][1] == 1: return power(a.fs[0][0].arg, a.c)
        return power(e.base, a)
    if isinstance(e, Fn):
        a = tidy(e.arg)
        r = F(0) if a == Num(0) else F(1) if a == PI else a.c if isinstance(a, Mul) and a.fs == [(PI, F(1))] else None
        if r is not None and TABLE.get((e.name, r)) is not None: return wrap(TABLE[e.name, r])
        if e.name == "sec" and r is not None and TABLE.get(("cos", r)): return 1 / wrap(TABLE["cos", r])
        if e.name == "log":
            if a == Num(1): return Num(0)
            if a == E_: return Num(1)
            if isinstance(a, Mul) and a.c == 1 and a.fs[0][0] == E_ and len(a.fs) == 1: return Num(a.fs[0][1])
        if e.name == "abs" and const(a): return a if val(a) >= 0 else -a
        if e.name == "arctan":
            for v, r in ((0, 0), (1, F(1, 4)), (sqrt(Num(3)), F(1, 3)), (sqrt(Num(3)) / 3, F(1, 6))):
                if a == wrap(v): return r * PI
        if e.name == "arcsin":
            for v, r in ((0, 0), (1, F(1, 2)), (F(1, 2), F(1, 6))):
                if a == wrap(v): return r * PI
        return Fn(e.name, a)
    return e


def logs(e):
    """a log p - a log q as a log(p/q)."""
    if not isinstance(e, Add): return e
    k = [(q.c, q.fs[0][0].arg) if isinstance(q, Mul) and len(q.fs) == 1 and q.fs[0][1] == 1 and isinstance(q.fs[0][0], Fn) and q.fs[0][0].name == "log" else (F(1), q.arg) if isinstance(q, Fn) and q.name == "log" else None for q in e.ts]
    if len(k) == 2 and all(k) and k[0][0] == -k[1][0] and all(isinstance(a, Num) for _, a in k):
        (c, p), (_, q) = k if k[0][1].c > k[1][1].c else k[::-1]
        return c * log(Num(p.c / q.c))
    return e


def exact(f, G, a, b, hint, *steps):
    derives(G, f)
    a, b = wrap(a), wrap(b)
    B, A = tidy(subs(G, x, b)), tidy(subs(G, x, a))
    v = logs(add(B, -A))
    n = mp.quad(lambda z: val(f, x=z), mp.linspace(val(a), val(b), 5))
    assert close(n, val(v), 1e-9), f"{f} {a} {b}: {n} {v}"
    i = r"\int_{%s}^{%s} %s" % (a, b, dx(f))
    return problem(f"Evaluate ${i}$.", hint, f"${v}$", *steps, f"An antiderivative is $F(x)={G}$.", f"Its values at the ends are $F{par(b)}={B}$ and $F{par(a)}={A}$.", r"$$%s = %s" % (i, v))


def definite(f, G, a, b, hint, *steps): return exact(f, G, a, b, hint, *steps)


def bare(e, w):
    """|w| as w."""
    if isinstance(e, Mul): return mul(e.c, *(power(bare(b, w), n) for b, n in e.fs))
    if isinstance(e, Fn): return w if e.name == "abs" and e.arg == w else Fn(e.name, bare(e.arg, w))
    return e


def substitution(f, w, g, G, hint=None):
    """f dx = g(u) du with u = w; G' = g."""
    derives(subs(G, u, w), f)
    derives(G, g, "u")
    H = subs(G, u, w)
    if isinstance(w, Add) and min(-1 if q is None else q for q in (real(lambda: val(w, x=p)) for p in POINTS + [mp.mpf(0)])) > 0: H = bare(H, w)
    i = r"\int %s" % dx(f)
    return problem(f"Evaluate ${i}$.", hint or f"Substitute $u={w}$.", f"${i}={H}+C$", f"Let $u={w}$, so that $du={D(w)}\\,dx$." if not isinstance(D(w), Add) else f"Let $u={w}$, so that $du={par(D(w))}\\,dx$.",
                   "The integral becomes", r"$$\int %s = %s + C" % (dx(g, u), G), "Put $u$ back:", "$$%s = %s + C" % (i, H))


@family("integrals medium")
def i_sub_power():
    for a, b, n, k in grid(R(1, 5), (-4, -3, -1, 1, 2, 3, 5), (2, 3, 4, 5, 6), (1, 3)): yield substitution(k * x * (a * x ** 2 + b) ** n, a * x ** 2 + b, F(k, 2 * a) * u ** n, F(k, 2 * a * (n + 1)) * u ** (n + 1))
@family("integrals medium")
def i_sub_exp():
    for a, n, k in grid((-4, -3, -2, -1, 1, 2, 3, 4), (2, 3, 4), (1, 5)): yield substitution(k * x ** (n - 1) * exp(a * x ** n), a * x ** n, F(k, a * n) * exp(u), F(k, a * n) * exp(u))
@family("integrals medium")
def i_sub_log():
    for a, n, k in grid(R(1, 8), (2, 3, 4), (1, 2, 5)): yield substitution(k * x ** (n - 1) / (x ** n + a), x ** n + a, F(k, n) / u, F(k, n) * log(Abs(u)))
@family("integrals medium")
def i_sub_trig():
    for a, n in grid(R(1, 6), R(2, 7)):
        yield substitution(cos(a * x) * sin(a * x) ** n, sin(a * x), F(1, a) * u ** n, F(1, a * (n + 1)) * u ** (n + 1))
        yield substitution(sin(a * x) * cos(a * x) ** n, cos(a * x), F(-1, a) * u ** n, F(-1, a * (n + 1)) * u ** (n + 1))
@family("integrals medium")
def i_sub_logs():
    for n, k in grid(R(1, 8), (1, 2, 3)): yield substitution(k * log(x) ** n / x, log(x), k * u ** n, F(k, n + 1) * u ** (n + 1))
    for n in (2, 3, 4): yield substitution(1 / (x * log(x) ** n), log(x), u ** -n, F(-1, n - 1) * u ** (1 - n))
@family("integrals medium")
def i_sub_exp_log():
    for a, b in grid(R(1, 6), R(1, 8)): yield substitution(exp(a * x) / (exp(a * x) + b), exp(a * x) + b, F(1, a) / u, F(1, a) * log(Abs(u)))
@family("integrals medium")
def i_sub_root():
    for a, k in grid(R(1, 10), (1, 3)):
        yield substitution(k * x * sqrt(x ** 2 + a), x ** 2 + a, F(k, 2) * sqrt(u), F(k, 3) * u ** F(3, 2))
        yield substitution(k * x / sqrt(x ** 2 + a), x ** 2 + a, F(k, 2) / sqrt(u), k * sqrt(u))


def parts(f, a, dv, b, rest, G, *more):
    """u=a, dv=b' dx; rest = b a' is what is left to integrate."""
    derives(b, dv); derives(G, f); same(rest, b * D(a))
    i = r"\int %s" % dx(f)
    return problem(f"Evaluate ${i}$.", r"Integrate by parts, $\int u\,dv=uv-\int v\,du$, with $u=%s$." % a, f"${i}={G}+C$", f"Let $u={a}$ and $dv={dx(dv)}$. Then $du={dx(D(a))}$ and $v={b}$.",
                   r"$$%s = %s %s \int %s" % (i, a * b, "+" if str(rest)[0] == "-" else "-", dx(-rest if str(rest)[0] == "-" else rest)), *(more or ["The integral that is left is simple:"]), "$$%s = %s + C" % (i, G))


@family("integrals medium")
def i_parts_exp():
    for a, b, c in grid((-4, -3, -2, -1, 1, 2, 3, 4), (0, 1, 2, 3, -1), (1, 2)):
        p, g = c * x + b, exp(a * x); yield parts(p * g, p, g, g / a, c * g / a, factor(add(*(q * g for q in (p / a - F(c, a * a)).ts))) if False else mul(g, p / a - Num(F(c, a * a))))
@family("integrals medium")
def i_parts_trig():
    for a, c, g in grid(R(1, 7), (1, 2, 3, 5), (sin, cos)):
        b = -cos(a * x) / a if g is sin else sin(a * x) / a; f = c * x
        yield parts(f * g(a * x), f, g(a * x), b, c * b, f * b + (c * sin(a * x) / a ** 2 if g is sin else c * cos(a * x) / a ** 2))
@family("integrals medium")
def i_parts_log():
    for n, c in grid((0, 1, 2, 3, 4, 5, F(1, 2), -2, -3), (1, 2, 3)):
        w = c * x ** n; k = c * x ** (n + 1) / (n + 1); yield parts(w * log(x), log(x), w, k, k / x, k * log(x) - k / (n + 1))
@family("integrals medium")
def i_square_trig():
    for a, c, g in grid(R(1, 8), (1, 2, 3), (sin, cos)):
        s = -1 if g is sin else 1
        yield indefinite(c * g(a * x) ** 2, F(c, 2) * x + F(s * c, 4 * a) * sin(2 * a * x), r"Use $\%s^2 t=\frac{1%s\cos(2t)}{2}$." % (("sin", "-") if g is sin else ("cos", "+")), "The double-angle formula lowers the power:", r"$$%s = %s" % (g(a * x) ** 2, F(1, 2) + F(s, 2) * cos(2 * a * x)), "Integrate term by term:")
@family("integrals medium")
def i_arctan():
    for a, k in grid((2, 3, 4, 5, 6, 7), (1, 2, 3, 5)):
        yield indefinite(Num(k) / (x ** 2 + a * a), F(k, a) * arctan(x / a), r"Bring it to the form $\frac{1}{1+u^2}$ with $u=\frac{x}{%d}$." % a, r"Take $%d$ out of the denominator, and let $u=\frac{x}{%d}$, $dx=%d\,du$:" % (a * a, a, a), r"$$\int \frac{%d}{x^2+%d}\,dx = \int %s" % (k, a * a, dx(F(k, a) / (1 + u ** 2), u)), "So")
@family("integrals medium")
def i_partial():
    for a, b, k in grid(R(-5, 6), R(-5, 6), (1, 2)):
        if a >= b: continue
        A = F(k, b - a); f = Num(k) / ((x + a) * (x + b)) if a * b else Num(k) / (x * (x + (a or b)))
        P, Q = x + a, x + b
        yield indefinite(f, A * log(Abs(P)) - A * log(Abs(Q)), "Split the fraction into two simple fractions.", r"Look for constants with", r"$$%s = \frac{A}{%s} + \frac{B}{%s}" % (f, P, Q), f"Multiply out: ${k}=A{par(Q) if b else 'x'}+B{par(P) if a else 'x'}$.", f"At $x={-a}$ this gives $A={ftex(A)}$; at $x={-b}$ it gives $B={ftex(-A)}$.", "Integrate the two fractions:")
@family("integrals medium")
def i_def_sub():
    for a, b in grid(R(1, 7), (1, 2, 3)):
        yield exact(2 * a * x * exp(a * x ** 2), exp(a * x ** 2), 0, b if a < 3 else 1, f"Substitute $u={a * x ** 2}$.", f"The factor ${2 * a * x}$ is the derivative of ${a * x ** 2}$.")
        yield exact(2 * x / (x ** 2 + a), log(x ** 2 + a), 0, b, f"Substitute $u={x ** 2 + a}$.", f"The numerator is the derivative of ${x ** 2 + a}$.")
        yield exact(a * sin(x) ** b * cos(x), F(a, b + 1) * sin(x) ** (b + 1), 0, PI / 2, r"Substitute $u=\sin x$.", r"The factor $\cos x$ is the derivative of $\sin x$.")


@family("integrals hard")
def i_parts_twice_exp():
    for a, b, c in grid((-3, -2, -1, 1, 2, 3), (0, 1, 2, -3), (0, 1, 5)):
        p, g = x ** 2 + b * x + c, exp(a * x); q = D(p)
        inner = expand(q / a - Num(F(2, a * a))); G = mul(g, descending(expand(p / a - inner / a)))
        yield parts(p * g, p, g, g / a, q * g / a, G, "Integrate by parts once more, now with $u=%s$:" % q, r"$$\int %s = %s + C" % (dx(q * g), chk(q * g, mul(g, inner))))
@family("integrals hard")
def i_parts_twice_trig():
    for a, c, g in grid(R(1, 7), (1, 2, 3), (sin, cos)):
        S, C = sin(a * x), cos(a * x); f = c * x ** 2
        if g is sin: b, left = -C / a, c * (2 * x * S / a + F(2, a * a) * C); G = -f * C / a + c * F(2, a * a) * x * S + c * F(2, a ** 3) * C; w = C
        else: b, left = S / a, c * (-2 * x * C / a + F(2, a * a) * S); G = f * S / a + c * F(2, a * a) * x * C - c * F(2, a ** 3) * S; w = S
        yield parts(f * g(a * x), f, g(a * x), b, 2 * c * x * b, G, "Integrate by parts once more:", r"$$\int %s = %s + C" % (dx(2 * c * x * w), chk(2 * c * x * w, expand(left))))


def chk(f, G): derives(G, f); return G


@family("integrals hard")
def i_cyclic():
    for a, b, g in grid((-4, -3, -2, -1, 1, 2, 3, 4), (1, 2, 3, 4), (sin, cos)):
        X, S, C = exp(a * x), sin(b * x), cos(b * x); n = a * a + b * b; f = X * g(b * x)
        G = mul(X, F(1, n), add(a * S, -b * C) if g is sin else add(a * C, b * S)); derives(G, f)
        one = X * g(b * x) / a; other = C if g is sin else S; s = -1 if g is sin else 1
        two = X * g(b * x) / a + F(s * b, a) * X * other / a
        i = r"\int %s" % dx(f)
        same(D(two) + F(-b * b, a * a) * f, f)
        yield problem(f"Evaluate ${i}$.", "Integrate by parts twice: the integral you started from comes back, and you can solve for it.", f"${i}={G}+C$", f"Call the integral $I$. By parts, with $u={g(b * x)}$ and $dv={X}\\,dx$:",
                      r"$$I = %s %s \int %s" % (one, "-" if (s * F(b, a)) < 0 else "+", dx(abs(F(b, a)) * X * other)), f"By parts again, with $u={other}$:", r"$$I = %s - %s I" % (two, ftex(F(b * b, a * a)) if b * b != a * a else "") if b * b != a * a else "$$I = %s - I" % two,
                      f"Bring $I$ to one side, so that ${ftex(1 + F(b * b, a * a))} I$ is alone, and divide:", f"$$I = {G} + C")
@family("integrals hard")
def i_partial_top():
    for p, q, a, b in grid((1, 2, 3, 5), (-3, -1, 1, 2, 4), R(-4, 5), R(-4, 5)):
        if a >= b or not a * b: continue
        A, B = F(q - p * a, b - a), F(q - p * b, a - b)
        if not A or not B: continue
        P, Q = x + a, x + b; den = descending(expand(P * Q)); f = (p * x + q) / den
        yield indefinite(f, A * log(Abs(P)) + B * log(Abs(Q)), "Factor the denominator and use partial fractions.", f"The denominator is ${P * Q}$, so look for", r"$$%s = \frac{A}{%s} + \frac{B}{%s}" % (f, P, Q), f"Multiply out: ${p * x + q}=A{par(Q)}+B{par(P)}$.", f"At $x={-a}$ this gives $A={ftex(A)}$; at $x={-b}$ it gives $B={ftex(B)}$.", "Integrate the two fractions:")
@family("integrals hard")
def i_partial_quad():
    for a, b, k, l in grid((-3, -2, -1, 1, 2, 3), (1, 2, 3), (1, 2), (-2, -1, 1, 3)):
        # k/(x+a) + (l x)/(x^2+b^2)
        P, Q = x + a, x ** 2 + b * b; top = descending(expand(k * Q + l * x * P))
        if not isinstance(top, Add): continue
        yield indefinite(top / (P * Q), k * log(Abs(P)) + F(l, 2) * log(Q), r"Use partial fractions, with $\frac{A}{%s}+\frac{Bx+C}{%s}$." % (P, Q), "Look for constants with", r"$$%s = A%s + %s%s" % (top, par(Q), "(Bx+C)", par(P)), f"At $x={-a}$ this gives $A={k}$. Comparing the coefficients of $x^2$ and the constants gives $B={l}$ and $C=0$.", r"So the integrand is $%s$, and" % chk2(Num(k) / P + l * x / Q, top / (P * Q)))


def chk2(a, b): same(a, b); return a


@family("integrals hard")
def i_odd_trig():
    for a, n, k in grid((1, 2, 3), (0, 2, 3, 4, 5), (3, 5)):
        S, C = sin(a * x), cos(a * x)
        for w, o, s in ((S, C, 1), (C, S, -1)):
            g = expand(u ** n * (1 - u ** 2) ** ((k - 1) // 2)) if n else expand((1 - u ** 2) ** ((k - 1) // 2)); G = add(*(antipower(q) for q in g.ts)); f = w ** n * o ** k; H = expand(F(s, a) * subs(G, u, w)); i = r"\int %s" % dx(f); derives(H, f); derives(G, g, "u")
            yield problem(f"Evaluate ${i}$.", f"The power of ${o}$ is odd: keep one factor for $du$ and turn the others into ${w}$.", f"${i}={H}+C$", f"Let $u={w}$, so that $du={dx(D(w))}$, and use ${o ** 2}=1-u^2$.", r"$$%s = %s\int %s" % (i, "" if s * a == 1 else "-" if s * a == -1 else ftex(F(s, a)), dx(g, u)), "Integrate the polynomial and put $u$ back:", f"$${i} = {H} + C")


def antipower(q):
    c, n = (q.c, 0) if isinstance(q, Num) else (F(1), 1) if isinstance(q, Sym) else (q.c, q.fs[0][1])
    return c * u ** (n + 1) / (n + 1)


@family("integrals hard")
def i_square():
    for b, c, p, q in grid((1, 2, 3, -1, -2, -3), (1, 2, 3), (0, 1, 2), (1, 2, 5, -1)):
        den = descending(expand((x + b) ** 2 + c * c)); W = x + b; r = q - p * b; f = (p * x + q) / den; G = add(F(p, 2) * log(den), F(r, c) * arctan(W / c if c > 1 else W))
        if not r: continue
        yield indefinite(f, G, "Complete the square in the denominator.", f"The denominator is ${den}={W ** 2}+{c * c}$. Let $u={W}$, so that $x={u - b}$:", r"$$\int %s = \int %s" % (dx(f), dx(add(p * u, r) / (u ** 2 + c * c), u)), "One part gives a logarithm, the other an arctangent:" if p else "This is an arctangent:")


def improper(f, G, a, v, hint, *steps):
    derives(G, f); n = mp.quad(lambda z: val(f, x=z), [a, a + 1, a + 5, a + 20, mp.inf]); assert close(n, val(v), 1e-7), f"{f}: {n} {v}"
    i = r"\int_{%s}^{\infty} %s" % (a, dx(f))
    return problem(f"Evaluate ${i}$, or show that it diverges.", hint, f"${v}$", *steps, f"An antiderivative is $F(x)={G}$.", r"$$%s = \lim_{R \to \infty} \left(F(R) - F(%s)\right)" % (i, a), f"$F(R)$ tends to ${tidy(add(v, tidy(subs(G, x, wrap(a)))))}$ and $F({a})={tidy(subs(G, x, wrap(a)))}$, so the integral converges to ${v}$.")


@family("integrals hard")
def i_improper():
    for a, k in grid(R(1, 7), (1, 2, 3, 5)):
        g = exp(-a * x); yield improper(k * x * g, mul(g, -F(k, a) * x - Num(F(k, a * a))), 0, Num(F(k, a * a)), r"Integrate up to $R$ by parts, then let $R\to\infty$.", f"By parts, with $u={k * x}$ and $dv={g}\\,dx$.")
    for a, k in grid((1, 2, 3, 4, 5), (1, 3)): yield improper(Num(k) / (x ** 2 + a * a), F(k, a) * arctan(x / a if a > 1 else x), 0, F(k, 2 * a) * PI, r"Integrate up to $R$, then let $R\to\infty$.", r"This is an arctangent: $\arctan$ tends to $\frac{\pi}{2}$ at infinity.")
    for a, n in grid((1, 2, 3), (2, 3, 4, 5)): yield improper(x ** -n, F(-1, n - 1) * x ** (1 - n), a, Num(F(1, (n - 1) * a ** (n - 1))), r"Integrate up to $R$, then let $R\to\infty$.")
    for a in R(1, 8): yield improper(x * exp(-a * x ** 2), F(-1, 2 * a) * exp(-a * x ** 2), 0, Num(F(1, 2 * a)), f"Substitute $u={a * x ** 2}$.")
@family("integrals hard")
def i_parts_inverse():
    for a in R(1, 8):
        A = arctan(a * x); yield parts(A, A, Num(1), x, x * D(A), x * A - F(1, 2 * a) * log(1 + a * a * x ** 2), f"In the integral that is left the numerator is, up to a constant, the derivative of ${1 + a * a * x ** 2}$:")
        if a < 6: B = arcsin(a * x); yield parts(B, B, Num(1), x, x * D(B), x * B + F(1, a) * sqrt(1 - a * a * x ** 2), f"For the integral that is left substitute $w={1 - a * a * x ** 2}$:")
        k = a + 1; yield parts(log(x ** 2 + a * a), log(x ** 2 + a * a), Num(1), x, 2 * x ** 2 / (x ** 2 + a * a), x * log(x ** 2 + a * a) - 2 * x + 2 * a * arctan(x / a if a > 1 else x), r"Write $%s=%s$ and integrate:" % (2 * x ** 2 / (x ** 2 + a * a), chk2(2 - Num(2 * a * a) / (x ** 2 + a * a), 2 * x ** 2 / (x ** 2 + a * a))))
@family("integrals hard")
def i_root_sub():
    for a, k in grid(R(1, 7), (1, 2)):
        r = sqrt(x); G = mul(exp(a * r), F(2 * k, a) * r - Num(F(2 * k, a * a))); f = k * exp(a * r); derives(G, f); i = r"\int %s" % dx(f)
        yield problem(f"Evaluate ${i}$.", r"Substitute $w=\sqrt{x}$, then integrate by parts.", f"${i}={G}+C$", r"Let $w=\sqrt{x}$, so that $x=w^2$ and $dx=2w\,dw$:", r"$$%s = \int %sw e^{%s}\,dw" % (i, 2 * k, "w" if a == 1 else f"{a}w"), "By parts, and then with $x$ back:", f"$${i} = {G} + C")
@family("integrals hard")
def i_trig_sub():
    for a in R(2, 8):
        q = sqrt(a * a - x ** 2)
        for f, G, s in ((q, x * q / 2 + F(a * a, 2) * arcsin(x / a), r"\int %d\cos^2 \theta\,d\theta" % (a * a)), (x ** 2 / q, F(a * a, 2) * arcsin(x / a) - x * q / 2, r"\int %d\sin^2 \theta\,d\theta" % (a * a))):
            i = r"\int %s" % dx(f); derives(G, f); yield problem(f"Evaluate ${i}$.", r"Substitute $x=%d\sin\theta$." % a, f"${i}={G}+C$", r"Let $x=%d\sin \theta$, so that $dx=%d\cos \theta\,d\theta$ and $%s=%d\cos \theta$:" % (a, a, q, a), f"$${i} = {s}", r"Use the double-angle formula, then go back with $\theta=\arcsin\left(\frac{x}{%d}\right)$ and $\sin(2\theta)=2\sin \theta\cos \theta$:" % a, f"$${i} = {G} + C")


# ---- limits

INF = object()


def near(f, a, side=0):
    """The value the limit seems to have, from points close to a."""
    if a is INF or a == "-inf":
        s = 1 if a is INF else -1
        zs = [s * mp.mpf(10) ** k for k in (12, 14)]
    else: zs = [val(a) + d * mp.mpf(10) ** -k for k in (8, 9) for d in ((1, -1) if not side else (side,))]
    old = mp.mp.dps; mp.mp.dps = 80
    try: return [val(f, x=z) for z in zs]
    finally: mp.mp.dps = old


def limit(f, a, v, hint, *steps, show=None, side=0):
    """v: an expression, or "\\infty" / "-\\infty"."""
    got = near(f, a, side)
    if isinstance(v, str):
        assert all((g > 1000) if v[0] != "-" else (g < -1000) for g in got), f"{f} at {a}: {got} {v}"
    else:
        v = wrap(v)
        assert all(abs(g - val(v)) < 1e-4 * (1 + abs(val(v))) for g in got), f"{f} at {a}: {[mp.nstr(g) for g in got]} not {v}"
    to = r"\infty" if a is INF else r"-\infty" if a == "-inf" else str(wrap(a)) + ("^+" if side > 0 else "^-" if side < 0 else "")
    l = r"\lim_{x \to %s} %s" % (to, show or (par(f) if isinstance(f, Add) else f))
    n = sum(map(ord, l)) % 3
    return problem(("Evaluate $%s$.", "Find $%s$.", "Calculate $%s$.")[n] % l, hint, f"${v}$", *steps, f"$${l} = {v}")


@family("limits easy")
def l_direct():
    for a, b, c, p in grid(R(1, 6), SIGNED, SIGNED, (-2, -1, 1, 2, 3)):
        f = a * x ** 2 + b * x + c; yield limit(f, p, Num(a * p * p + b * p + c), "The function is continuous there.", f"A polynomial is continuous, so put $x={p}$:")
@family("limits easy")
def l_direct_quotient():
    for a, b, c, p in grid(R(1, 6), SIGNED, SIGNED, (-1, 0, 1, 2, 3)):
        if p + c: yield limit((a * x + b) / (x + c), p, Num(F(a * p + b, p + c)), "Is the denominator zero there?", f"The denominator is ${p + c}$ at $x={p}$, not zero, so the function is continuous there:")


def quad(r, s): return descending(expand((x - r) * (x - s)))


@family("limits easy")
def l_factor():
    for r, s in grid(SIGNED, R(-7, 8)):
        if r != s: yield limit(quad(r, s) / (x - r), r, Num(r - s), f"At $x={r}$ both parts are zero, so ${x - r}$ divides the numerator.", f"Factor the numerator: ${quad(r, s)}={(x - r) * (x - s) if s else (x - r) * x}$.", f"Cancel ${x - r}$. What is left is ${x - s}$, and at $x={r}$:")
@family("limits easy")
def l_factor_both():
    for r, s, q in grid((-4, -3, -2, -1, 1, 2, 3, 4, 5), (-5, -3, -1, 0, 2, 6), (-6, -2, 1, 7)):
        if len({r, s, q}) == 3: yield limit(quad(r, s) / quad(r, q), r, Num(F(r - s, r - q)), "Factor both the numerator and the denominator.", f"Both are zero at $x={r}$, so both have the factor ${x - r}$:", r"$$%s = \frac{%s}{%s}" % (quad(r, s) / quad(r, q), "%s%s" % (par(x - r), par(x - s) if s else "x"), "%s%s" % (par(x - r), par(x - q))), f"Cancel ${x - r}$ and put $x={r}$:")
@family("limits easy")
def l_inf_same():
    for a, b, c, d, n in grid(R(1, 8), SIGNED, R(2, 8), SIGNED, (2, 3)):
        f = (a * x ** n + b * x) / (c * x ** n + d); yield limit(f, INF, Num(F(a, c)), f"Divide everything by $x^{n}$, the highest power.", f"Divide the numerator and the denominator by $x^{n}$:", r"$$%s = \frac{%s}{%s}" % (f, a + b / x ** (n - 1), c + d / x ** n), "The fractions with $x$ below tend to zero:")
@family("limits easy")
def l_inf_lower():
    for a, b, c, n in grid(R(1, 8), SIGNED, R(1, 6), (2, 3, 4)):
        f = (a * x + b) / (c * x ** n + 1); yield limit(f, INF, Num(0), "Compare the highest powers above and below.", f"Divide the numerator and the denominator by $x^{n}$. The numerator tends to $0$ and the denominator to ${c}$:")
    for a, b, c in grid(R(1, 8), (1, 2, 3, 5), (1, 4)): f = (a * x ** 3 + b) / (x ** 2 + c); yield limit(f, INF, r"\infty", "Compare the highest powers above and below.", f"Divide the numerator and the denominator by $x^2$. The numerator behaves like ${a * x}$ and grows without bound; the denominator tends to $1$:")
@family("limits easy")
def l_sine():
    for a, b, g in grid(R(1, 9), R(1, 9), (sin, )):
        if a != b: yield limit(g(a * x) / (b * x), 0, Num(F(a, b)), r"Use $\lim_{t\to 0}\frac{\sin t}{t}=1$.", f"Let $t={a * x}$, which tends to $0$ with $x$:", r"$$%s = %s\cdot \frac{\sin t}{t}" % (g(a * x) / (b * x), ftex(F(a, b))) if a > 1 else r"$$%s = %s\cdot \frac{\sin x}{x}" % (g(x) / (b * x), ftex(F(1, b))), "The last fraction tends to $1$:")
@family("limits easy")
def l_one_sided():
    for a, k, s, n in grid((-3, -2, -1, 1, 2, 3, 4), (-3, -1, 1, 2, 5), (1, -1), (1, 3)):
        up = (k > 0) == (s > 0); yield limit(Num(k) / (x - a) ** n, a, r"\infty" if up else r"-\infty", "Which sign does the denominator have on that side?", f"For $x$ just {'above' if s > 0 else 'below'} ${a}$ the denominator is {'positive' if s > 0 else 'negative'} and tends to zero, while the numerator is ${k}$. The fraction grows in size without bound and is {'positive' if up else 'negative'}:", side=s)
@family("limits easy")
def l_exp_inf():
    for a, b, c in grid(R(2, 8), R(1, 7), (1, 2, 3)):
        f = (a * exp(c * x) + b) / (exp(c * x) + 1); w = exp(c * x)
        got = [val(f, x=z) for z in (100, 200)]; assert all(close(g, a) for g in got)
        yield problem(r"Evaluate $\lim_{x \to \infty} %s$." % f, f"Divide by ${w}$, the largest term.", f"${a}$", f"Divide the numerator and the denominator by ${w}$:", r"$$%s = \frac{%s}{%s}" % (f, a + b * exp(-c * x), 1 + exp(-c * x)), f"${exp(-c * x)}$ tends to zero, so the limit is ${a}$.")
@family("limits easy")
def l_increment():
    for a, n in grid((1, 2, 3, 4, 5, -1, -2, -3), (2, 3)):
        top = descending(expand((x + a) ** n)); f = add((x + a) ** n, -a ** n) / x; rest = descending(expand(expand(add((x + a) ** n, -a ** n)) / x)); same(f, rest)
        yield limit(f, 0, Num(n * a ** (n - 1)), "Expand the power; then $x$ cancels.", f"${(x + a) ** n}={top}$, so", f"$${f} = {rest}", "Now put $x=0$:")


@family("limits medium")
def l_conjugate():
    for b, c in grid(R(2, 9), (-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6)):
        a = b * b - c; f = add(sqrt(x + a), -b) / (x - c) if c else add(sqrt(x + a), -b) / x; g = 1 / add(sqrt(x + a), b); same(f, g, need=2)
        yield limit(f, c, Num(F(1, 2 * b)), f"Multiply above and below by ${add(sqrt(x + a), b)}$.", f"The numerator becomes $({x + a})-{b * b}={x - c}$, which cancels:", f"$${f} = {g}", f"Now put $x={c}$:")
@family("limits medium")
def l_root_inf():
    for a, c in grid(SIGNED + [10, 12], (0, 1, 3, 7)):
        f = add(sqrt(x ** 2 + a * x + c), -x); yield limit(f, INF, Num(F(a, 2)), f"Multiply and divide by ${add(sqrt(x ** 2 + a * x + c), x)}$.", "This gives", r"$$%s = \frac{%s}{%s}" % (f, a * x + c, add(sqrt(x ** 2 + a * x + c), x)), r"Divide above and below by $x$. The root divided by $x$ tends to $1$, so the denominator tends to $2$:")
@family("limits medium")
def l_two_roots():
    for a, b, c in grid(R(-6, 9), R(-6, 9), (0, 1)):
        if a > b and a * b: f = add(sqrt(x ** 2 + a * x + c), -sqrt(x ** 2 + b * x)); yield limit(f, INF, Num(F(a - b, 2)), "Multiply and divide by the sum of the two roots.", "This gives", r"$$%s = \frac{%s}{%s}" % (f, add((a - b) * x, c), add(sqrt(x ** 2 + a * x + c), sqrt(x ** 2 + b * x))), "Divide above and below by $x$. Each root divided by $x$ tends to $1$:")
@family("limits medium")
def l_cos():
    for a, b in grid(R(1, 8), (1, 2, 3, 5)):
        w = 1 - cos(a * x); yield limit(w / (b * x ** 2), 0, Num(F(a * a, 2 * b)), r"Multiply above and below by $%s$, or use $\lim_{t\to 0}\frac{1-\cos t}{t^2}=\frac{1}{2}$." % (1 + cos(a * x)), r"Since $(1-\cos t)(1+\cos t)=\sin^2 t$, the fraction $\frac{1-\cos t}{t^2}$ is $\left(\frac{\sin t}{t}\right)^2\cdot \frac{1}{1+\cos t}$, which tends to $\frac{1}{2}$.", f"Here $t={a * x}$ and $t^2={a * a if a > 1 else ''}x^2$:")
@family("limits medium")
def l_tan_sin():
    for a, b, g in grid(R(1, 9), R(1, 9), (tan, sin)):
        if a != b: yield limit(g(a * x) / sin(b * x), 0, Num(F(a, b)), r"Divide above and below by $x$ and use $\lim_{t\to 0}\frac{\sin t}{t}=1$.", f"Near $0$, $\\frac{{{g(a * x)}}}{{x}}$ tends to ${a}$ and $\\frac{{{sin(b * x)}}}{{x}}$ tends to ${b}$. Divide the two:")
@family("limits medium")
def l_exp_log():
    for a, b in grid((-5, -4, -3, -2, 2, 3, 4, 5, 6, 7), R(1, 8)):
        if a != b: yield limit(add(exp(a * x), -1) / (b * x), 0, Num(F(a, b)), r"Use $\lim_{t\to 0}\frac{e^t-1}{t}=1$.", f"Let $t={a * x}$, so that ${b * x}={ftex(F(b, a))}t$:", r"$$%s = %s\cdot \frac{e^t-1}{t}" % (add(exp(a * x), -1) / (b * x), ftex(F(a, b))), "The last fraction tends to $1$:")
        if a > 0 and a != b: yield limit(log(1 + a * x) / (b * x), 0, Num(F(a, b)), r"Use $\lim_{t\to 0}\frac{\log(1+t)}{t}=1$.", f"Let $t={a * x}$, so that ${b * x}={ftex(F(b, a))}t$:", r"$$%s = %s\cdot \frac{\log(1+t)}{t}" % (log(1 + a * x) / (b * x), ftex(F(a, b))), "The last fraction tends to $1$:")
@family("limits medium")
def l_e():
    for a, b in grid((-5, -3, -2, -1, 1, 2, 3, 4, 5), R(1, 7)):
        f = Ex(1 + a / x, b * x); yield limit(f, INF, exp(Num(a * b)) if a * b != 1 else E_, r"Compare with $\lim_{x\to\infty}\left(1+\frac{a}{x}\right)^x=e^a$.", r"$\left(%s\right)^x$ tends to $e^{%d}$. The function is the power ${%d}$ of this:" % (1 + a / x, a, b) if b > 1 else r"This is the limit $e^a$ with $a=%d$:" % a)
@family("limits medium")
def l_find_constant():
    for r, s in grid((-4, -3, -2, -1, 1, 2, 3, 4), (-5, -4, -3, -2, 1, 2, 3, 5, 6)):
        # x^2 + kx + rs over x - r
        k = -(r + s)
        if r == s or not k: continue
        f = quad(r, s) / (x - r); near_ok = near(f, r); assert all(abs(g - (r - s)) < 1e-6 for g in near_ok)
        c = r * s; top = "x^2+kx%+d" % c
        yield problem(r"Find the constant $k$ for which $\lim_{x \to %d} \frac{%s}{%s}$ exists, and the limit." % (r, top, x - r), "The denominator tends to zero: what must the numerator do?", f"$k={k}$, and the limit is ${r - s}$",
                      f"The denominator is zero at $x={r}$, so the limit can only exist if the numerator is zero there too:", f"$${r * r + c} {'+' if r > 0 else '-'} {abs(r) if abs(r) > 1 else ''}k = 0", f"so $k={k}$. Then the numerator is ${(x - r) * (x - s)}$. Cancel ${x - r}$: the limit is ${r}{'-' if s > 0 else '+'}{abs(s)}={r - s}$.")
@family("limits medium")
def l_minus_inf():
    for a, b, c in grid(R(1, 8), SIGNED, R(1, 6)):
        f = (b * x + 1) / sqrt(a * a * x ** 2 + c); yield limit(f, "-inf", Num(F(-b, a)), r"For negative $x$, $\sqrt{x^2}=-x$.", r"Divide above and below by $-x$, which is positive and equals $\sqrt{x^2}$:", r"$$%s = \frac{%s}{%s}" % (f, -b - 1 / x, sqrt(a * a + c / x ** 2)), "The fractions with $x$ below tend to zero:")
@family("limits medium")
def l_root_diff():
    for a, b in grid(R(1, 9), R(-7, 8)):
        if a > b and b: f = add(sqrt(1 + a * x), -sqrt(1 + b * x)) / x; yield limit(f, 0, Num(F(a - b, 2)), "Multiply above and below by the sum of the two roots.", "The numerator becomes $%s$, and $x$ cancels:" % ((a - b) * x), r"$$%s = \frac{%d}{%s}" % (f, a - b, add(sqrt(1 + a * x), sqrt(1 + b * x))), "At $x=0$ the denominator is $2$:")


@family("limits hard")
def l_e_quotient():
    for a, b, c in grid(R(-4, 6), R(-4, 6), (1, 2, 3, 4)):
        if a - b and abs(a - b) < 7: f = Ex((x + a) / (x + b) if a and b else x / (x + b) if b else (x + a) / x, c * x); k = c * (a - b); yield limit(f, INF, exp(Num(k)) if k != 1 else E_, "Take the logarithm, or write the base as $1$ plus something small.", r"The base is $%s$. The logarithm of the function is" % chk2(1 + (a - b) / (x + b if b else x), (x + a if a else x) / (x + b if b else x)), r"$$%s\log\left(%s\right)" % (c * x, 1 + (a - b) / (x + b if b else x)), r"Since $\log(1+t)$ is close to $t$ for small $t$, this has the same limit as $%s$, which tends to $%d$. So" % (k * x / (x + b if b else x), k))
@family("limits hard")
def l_hopital_exp2():
    for a, b in grid((-5, -4, -3, -2, -1, 1, 2, 3, 4, 5), (1, 2, 3)):
        top = add(exp(a * x), -1, -a * x); yield hopital(top, b * x ** 2, Num(F(a * a, 2 * b)))
    for a, b in grid(R(1, 7), (1, 2)): yield hopital(add(sin(a * x), -a * x), b * x ** 3, Num(F(-a ** 3, 6 * b)))
    for a, b in grid(R(1, 6), (1, 2)): yield hopital(add(a * x, -log(1 + a * x)), b * x ** 2, Num(F(a * a, 2 * b)))


def hopital(top, bot, v, a=0):
    """0/0: differentiate above and below until the denominator is not zero."""
    steps, p, q = [], top, bot
    for i in R(5):
        assert close(val(p, x=a), 0) and close(val(q, x=a), 0)
        p, q = D(p), D(q)
        steps += ["Both are zero at $x=%s$, so by l'Hopital's rule the limit is that of" % a if not i else "This is again zero over zero. Differentiate once more:", r"$$\frac{%s}{%s}" % (p, q)]
        if abs(val(q, x=a)) > 1e-20: break
    assert close(val(p, x=a) / val(q, x=a), val(v)), f"{top} {bot}"
    return limit(top / bot, a, v, "Zero over zero: use l'Hopital's rule, more than once if needed.", *steps, f"Now put $x={a}$:", show=r"\frac{%s}{%s}" % (top, bot))


@family("limits hard")
def l_exp_diff():
    for a, b, c, g in grid(R(-3, 7), R(-3, 6), (1, 2, 3, 4), (sin, lambda e: e, tan, lambda e: log(1 + e))):
        if a > b and a * b: yield hopital(add(exp(a * x), -exp(b * x)), g(c * x), Num(F(a - b, c)))
@family("limits hard")
def l_cos_diff():
    for a, b, c in grid(R(1, 8), R(1, 8), (1, 2, 3)):
        if a < b: yield hopital(add(cos(a * x), -cos(b * x)), c * x ** 2, Num(F(b * b - a * a, 2 * c)))
@family("limits hard")
def l_one_power():
    for a, b, g in grid(R(1, 7), R(1, 6), (lambda e: 1 + e, lambda e: 1 + sin(e), exp_plus := (lambda e: exp(e) + e))):
        base = g(a * x); s = a if g is not exp_plus else 2 * a; f = Ex(base, b / x); v = exp(Num(s * b)) if s * b != 1 else E_
        same_d = D(base); assert close(val(same_d, x=0), s)
        yield limit(f, 0, v, "Take the logarithm of the function first.", "The logarithm of the function is", r"$$%s" % (b * log(base) / x), f"At $x=0$ it is zero over zero. By l'Hopital's rule its limit is that of ${b * D(log(base))}$, that is ${s * b}$. So")
@family("limits hard")
def l_cos_power():
    for a, b in grid(R(1, 7), (1, 2, 3)):
        yield limit(Ex(cos(a * x), b / x ** 2), 0, exp(Num(F(-a * a * b, 2))), "Take the logarithm of the function first.", "The logarithm of the function is", r"$$%s" % (b * log(cos(a * x)) / x ** 2), r"Near $0$, $\cos t$ is close to $1-\frac{t^2}{2}$ and $\log(1+s)$ is close to $s$, so $%s$ is close to $%s$. The logarithm tends to $%s$, and" % (log(cos(a * x)), -F(a * a, 2) * x ** 2, ftex(F(-a * a * b, 2))))
@family("limits hard")
def l_log_diff():
    for a, b, c in grid(R(-4, 7), R(-4, 7), (1, 2, 3)):
        if a > b and a * b: f = mul(c * x, Add([log(x + a), -log(x + b)])); yield limit(f, INF, Num(c * (a - b)), "Join the logarithms into one.", r"The function is $%s\log\left(\frac{%s}{%s}\right)$, and $\frac{%s}{%s}=%s$." % (c * x, x + a, x + b, x + a, x + b, chk2(1 + (a - b) / (x + b), (x + a) / (x + b))), r"Since $\log(1+t)$ is close to $t$ for small $t$, the limit is that of $%s$:" % (c * (a - b) * x / (x + b)))
@family("limits hard")
def l_cube_root():
    for a, k in grid((1, 2, 3, 4, 5), (1, 2, 3, 4, 5, 6)):
        r = power(k * x + a ** 3, F(1, 3)); f = add(r, -a) / x
        yield limit(f, 0, Num(F(k, 3 * a * a)), r"Use $p^3-q^3=(p-q)(p^2+pq+q^2)$.", f"Let $p={r}$ and $q={a}$. Then $p^3-q^3={k * x}$, so the fraction is", r"$$\frac{%d}{p^2+pq+q^2}" % k, f"As $x$ tends to $0$, $p$ tends to ${a}$ and the denominator to ${3 * a * a}$:")
@family("limits hard")
def l_power_diff():
    for a, b, c in grid((2, 3, 4, 5, 6, 7, 8), (2, 3, 4, 5, 6, 7), (1, 2, 3)):
        if a > b: v = log(Num(F(a, b))) / c; yield limit(add(Ex(Num(a), x), -Ex(Num(b), x)) / (c * x), 0, v, r"Use $\lim_{x\to 0}\frac{a^x-1}{x}=\log a$.", "Subtract and add $1$ in the numerator%s:" % (f", and leave out the factor ${ftex(F(1, c))}$ for now" if c > 1 else ""), r"$$\frac{%d^x-1}{x} - \frac{%d^x-1}{x}" % (a, b), r"The two fractions tend to $\log %d$ and $\log %d$.%s" % (a, b, f" With the factor ${ftex(F(1, c))}$:" if c > 1 else " So:"))
@family("limits hard")
def l_squeeze():
    for n, a, g in grid((1, 2, 3, 4), (1, 2, 3, 5), (sin, cos)):
        f = x ** n * g(a / x); w = Abs(x) if n % 2 else x ** n; b = ("|x|" if n == 1 else f"|x|^{n}") if n % 2 else f"x^{n}"
        yield limit(f, 0, Num(0), "The sine and the cosine stay between $-1$ and $1$, whatever is inside.", f"Since $-1\\leq {g(a / x)}\\leq 1$,", f"$$-{b} \\leq {f} \\leq {b}", "Both ends tend to $0$, so by the squeeze theorem")
@family("limits hard")
def l_hopital_at():
    for a, n, k in grid((1, 2, 3), R(2, 8), (1, 2, 3)):
        yield hopital(add(x ** n, -a ** n), k * log(x / a if a > 1 else x), Num(F(n * a ** n, k)), a) if a < 3 or n < 5 else hopital(add(x ** n, -1), (k + 3) * log(x), Num(F(n, k + 3)), 1)


# ---- writing

def readable(s):
    """What every line must keep: balanced dollars and braces, no doubled signs."""
    assert s.count("$") % 2 == 0 or s.startswith("$$"), s
    assert s.count("{") == s.count("}"), s
    s = re.sub(r"(?<![\d.^{/])1(?=[a-z])", "", s).replace(r"-1\cdot ", "-").replace("du=1\\,dx", "du=dx")
    for bad in ("--", "+-", "+ -", "- -", "None", "object"): assert bad not in s.replace(r"\to -", "").replace("^{-", ""), f"{bad!r} in {s}"
    assert not re.search(r"(?<![\d.])0x|(?<![\d^{/])1x", s), s
    return s


def formulas(q):
    """What a question asks, whatever its wording and spacing."""
    body = "".join(re.sub(r"\\left|\\right|\\,|\\cdot|[ {}()]", "", m) for m in re.findall(r"\$(.*?)\$", q))
    return ("second" in q, "tangent" in q, "slope" in q, re.sub(r"^f'x|fx=|^y=", "", body))


def pick(key, n, taken):
    rnd = random.Random(key)
    fams = []
    for f in FAMILIES[key]:
        ps = list(itertools.islice(f(), 120)); rnd.shuffle(ps); fams.append((f.__name__, ps))
    out, used, i = [], set(taken), 0
    while len(out) < n:
        assert any(ps for _, ps in fams), f"{key}: only {len(out)} of {n}"
        name, ps = fams[i % len(fams)]; i += 1
        while ps:
            p = ps.pop()
            if formulas(p[0]) not in used: used.add(formulas(p[0])); out.append((name, p)); break
    print(key, n, "of", {k: sum(a == k for a, _ in out) for k in dict.fromkeys(a for a, _ in out)}, file=sys.stderr)
    return out


def spread(items, key):
    """A fixed order that looks random, with no family two days running (also from the last day to the first)."""
    rnd = random.Random(key)
    while True:
        left, out, last = {}, [], None
        for name, text in items: left.setdefault(name, []).append(text)
        for ts in left.values(): rnd.shuffle(ts)
        while names := [k for k in left if left[k] and k != last]:
            last = rnd.choices(names, [len(left[k]) ** 2 for k in names])[0]
            out.append((last, left[last].pop()))
        if len(out) == len(items) and out[0][0] != last: return [t for _, t in out]


def main():
    from concurrent.futures import ProcessPoolExecutor
    head, *groups = (ROOT / "data/clp.txt").read_text(encoding="utf-8").strip().split("\n@")
    clp = {g.split("\n", 1)[0]: g.split("\n#")[1:] for g in groups}
    taken = [formulas(" ".join(l[1:] for l in p.split("\n") if l[0] == "q")) for ps in clp.values() for p in ps]
    with ProcessPoolExecutor(5) as ex: lists = list(ex.map(pick, clp, [PER_LIST - len(ps) + SPARE for ps in clp.values()], [taken] * len(clp)))
    out = ["# Written by tools/generate.py: the problems of data/clp.txt (ids 1. and 2., CC BY-NC-SA 4.0)",
           "# and this widget's own (ids 0., MIT), %d in each list." % PER_LIST]
    seen, n = set(), 0
    for (key, old), new in zip(clp.items(), lists):
        items = [("clp", p) for p in old]
        for name, (q, hint, a, s) in new:
            if formulas(q) in seen or len(items) == PER_LIST: continue  # already in another list
            seen.add(formulas(q)); n += 1
            items.append((name, "\n".join([f"0.{n}"] + [c + readable(" ".join(l.split())) for c, ls in zip("qhas", ([q], [hint], [a], s)) for l in ls])))
        assert len(items) == PER_LIST, f"{key}: {len(items)}"
        out.append(f"@{key}")
        out += ["#" + t for t in spread(items, key)]
    (ROOT / "data/problems.txt").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
