#!/usr/bin/env python3
"""Extract the problems of data/selection.txt from the CLP sources into data/problems.txt.

usage: clp.py DIR   (DIR holds checkouts of arechnitzer/CLP1 and arechnitzer/CLP2)

The output keeps CLP's text in a reduced LaTeX: paragraphs one per line, `$...$` inline maths, a line
`$$...` for one display line, macros expanded. src/tex.rs reads it; what it cannot read fails here or in
`cargo test`.
"""
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = ("question", "hint", "answer", "solution")
MATH_ENVS = r"(align\*?|alignat\*?|equation\*?)"
KNOWN = set("""int frac sqrt left right cdot times pm leq geq neq le ge to infty approx implies iff cup lim
sin cos tan sec csc cot log arcsin arccos arctan arcsec arccsc text underbrace stackrel quad
pi theta alpha beta gamma delta""".split())


def group(s, i):
    """The argument at s[i:] (a braced group or one token) and where it ends."""
    while i < len(s) and s[i].isspace():
        i += 1
    if s[i] == "{":
        depth, j = 0, i
        while True:
            c = s[j]
            if c == "\\":
                j += 1
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return s[i + 1:j], j + 1
            j += 1
    m = re.compile(r"\\[A-Za-z]+|\\.|.", re.S).match(s, i)
    return m[0], m.end()


def macro(s, name, nargs, fn):
    """Replace every \\name with its nargs arguments by fn(*args)."""
    pat = re.compile(r"\\%s(?![A-Za-z])" % name)
    while m := pat.search(s):
        args, i = [], m.end()
        for _ in range(nargs):
            a, i = group(s, i)
            args.append(a)
        s = s[:m.start()] + fn(*args) + s[i:]
    return s


def refs(s):
    """`Example~\\ref{..} in the CLP-2 text` as `an example in the CLP-2 text`: the numbers mean nothing here."""
    ref = r"\\(?:eref\{[^}]*\}|ref\*?)\{[^}]*\}"
    many = r"(?:\s*(?:,|and|through|or|,\s*and)\s*%s)*" % ref
    noun = r"(Example|Question|Theorem|Section|Definition|Corollary|Equation|Lemma)"

    def one(m):
        w = m[1].lower()
        if m[2]:
            return "other %ss" % w if w != "corollary" else "other corollaries"
        if w in ("question", "section"):
            return "another " + w
        return ("the " if w == "definition" else "an " if w[0] in "aeiou" else "a ") + w

    s = re.sub(noun + r"(s?)[~\s]*(?:\\ )?" + ref + many + r"(?:\.[a-e]\b)?", one, s)
    s = s.replace("'' a theorem", "'' theorem")
    s = re.sub(r"\b([Tt])he (an?|another) (?=example|question|theorem|section)", r"\1he ", s)
    return re.sub(r"([.:]\s+|\A\s*|\n\s*\n\s*)(an? |the |another |other )(?=(?:example|question|theorem|section|definition|equation|lemma|coroll))",
                  lambda m: m[1] + m[2].capitalize(), s)


def expand(s):
    s = refs(s)
    s = re.sub(r"\\label\{[^}]*\}", "", s)
    s = macro(s, "textcolor", 2, lambda c, x: x)
    s = macro(s, "color", 1, lambda c: "")
    s = macro(s, "smash", 1, lambda x: x)
    s = macro(s, "emph", 1, lambda x: x)
    s = macro(s, "dee", 1, lambda x: r"\,d%s " % x)
    s = macro(s, "ddiff", 3, lambda n, y, x: r"\frac{d^{%s}%s}{d%s^{%s}}" % (n, y, x, n))
    s = macro(s, "diff", 2, lambda y, x: r"\frac{d%s}{d%s}" % (y, x))
    s = re.sub(r"\\ne(?![A-Za-z])", r"\\neq", s)
    s = re.sub(r"\\ln(?![A-Za-z])", r"\\log", s)
    s = re.sub(r"\\(hskip|vskip)\s*[\d.]+\s*(in|pt|cm|em)|\\vphantom\{[^{}]*\}", " ", s)
    s = macro(s, "textbf", 1, lambda x: x)
    s = macro(s, "textit", 1, lambda x: x)
    s = macro(s, "half", 0, lambda: r"\frac{1}{2}")
    s = macro(s, "tag", 1, lambda x: r"\quad\text{(%s)}" % x.strip("$"))
    s = macro(s, "hspace", 1, lambda x: r"\quad ")
    for a in ("mbox", "textrm", "mathrm"):
        s = macro(s, a, 1, lambda x: r"\text{%s}" % x)
    s = re.sub(r"\\[dt]frac(?![A-Za-z])", r"\\frac", s)
    s = re.sub(r"\\(displaystyle|ds|limits|hfill|noindent|smallskip|medskip|[bB]igg?[lr]?)(?![A-Za-z])", " ", s)
    s = re.sub(r"\\rightarrow(?![A-Za-z])", r"\\to ", s)
    s = re.sub(r"\\Rightarrow(?![A-Za-z])", r"\\implies ", s)
    s = re.sub(r"\\qquad(?![A-Za-z])", r"\\quad\\quad ", s)
    s = s.replace(r"\!", "")
    return re.sub(r"(?:(?:\\[, ]|~)\s*)+(?=\\,d)", "", s)  # CLP's own space before a dx


def squash(s):
    return " ".join(s.split())


def math_lines(body):
    """A display environment as output lines."""
    out = []
    pos = 0
    chunks = []
    for m in re.finditer(r"\\intertext(?![A-Za-z])", body):
        if m.start() < pos:
            continue
        arg, end = group(body, m.end())
        chunks += [("m", body[pos:m.start()]), ("t", arg)]
        pos = end
    chunks.append(("m", body[pos:]))
    for kind, c in chunks:
        if kind == "t":
            out += text_lines(c)
            continue
        for row in re.split(r"\\\\(?:\s*\[[^\]]*\])?", c):
            row = squash(row.replace("&", " "))
            # a sentence after the formula takes its own line
            m = re.fullmatch(r"(.+?)\s*\\text\{([^{}]{30,})\}", row)
            if m and m[2].count("$") % 2 == 0:
                out += ["$$" + m[1], *paragraphs(m[2])]
            elif row:
                out.append("$$" + row)
    return out


def text_lines(s):
    """Prose with maths as output lines: paragraphs, and `$$` display lines."""
    s = re.sub(r"\\(begin|end)\{quote\}", "\n\n", s)
    s = re.sub(r"\\begin\{(itemize|description)\}(\[[^\]]*\])?(.*?)\\end\{\1\}", bullets, s, flags=re.S)
    s = re.sub(r"\\begin\{enumerate\}(\[[^\]]*\])?(.*?)\\end\{enumerate\}", enum, s, flags=re.S)
    out = []
    pos = 0
    pat = re.compile(r"\\\[(.*?)\\\]|\\begin\{%s\}(.*?)\\end\{\2\}" % MATH_ENVS, re.S)
    for m in pat.finditer(s):
        out += paragraphs(s[pos:m.start()])
        if m[2]:
            body = m[3]
            if m[2].startswith("alignat"):
                body = re.sub(r"^\s*\{\d+\}", "", body)
            out += math_lines(body)
        else:
            out += math_lines(m[1])
        pos = m.end()
    return out + paragraphs(s[pos:])


def enum(m):
    items = re.split(r"\\item(?![A-Za-z])", m[2])[1:]
    return "\n\n" + "\n\n".join("(%s) %s" % ("abcdefghij"[i], x.strip()) for i, x in enumerate(items)) + "\n\n"


def bullets(m):
    items = re.split(r"\\item(?![A-Za-z])", m[3])[1:]
    items = [re.sub(r"^\s*\[([^\]]*)\]", r"\1", x) for x in items]
    return "\n\n" + "\n\n".join("- " + x.strip() for x in items) + "\n\n"


def paragraphs(s):
    out = []
    for p in re.split(r"\n\s*\n|\\\\(?:\s*\[[^\]]*\])?", s):
        # outside maths: quotes, dashes, ties and escapes
        bits = re.split(r"(\$[^$]*\$)", p.replace(r"\$", "\x01"))
        for i in range(0, len(bits), 2):
            b = bits[i].replace("``", '"').replace("''", '"').replace("---", "–").replace("--", "–")
            b = re.sub(r"\\(quad|,|;| )(?![A-Za-z])", " ", b).replace("~", " ").replace("`", "'")
            b = b.replace(r"\%", "%").replace("{", "").replace("}", "")
            if "\\" in b:
                raise ValueError("command in prose: " + squash(b)[:120])
            bits[i] = b
        p = squash("".join(bits)).replace("\x01", "＄")
        if p and p != ".":
            out.append(p)
    return out


def convert(tex):
    lines = text_lines(expand(tex))
    for l in lines:
        for c in re.findall(r"\\([A-Za-z]+)", l):
            if c not in KNOWN:
                raise ValueError("unknown \\%s in %s" % (c, l[:120]))
    return lines


def section(root, book, sec, cache={}):
    key = (book, sec)
    if key not in cache:
        f = root / f"CLP{book}/latex/problembook/problems/prob_s{sec}.tex"
        t = re.sub(r"(?<!\\)%.*", "", f.read_text(encoding="utf-8"))
        pat = r"\\begin\{(M?question)\}(.*?)\\end\{\1\}(.*?)(?=\\begin\{M?question\}|\\subsection|\Z)"
        cache[key] = [(m[2], m[3]) for m in re.finditer(pat, t, re.S)]
    return cache[key]


def main():
    root = Path(sys.argv[1])
    out = ["# Generated by tools/clp.py from CLP-1 and CLP-2 (Feldman, Rechnitzer, Yeager), CC BY-NC-SA 4.0.",
           "# Adapted: macros expanded, layout simplified, colours dropped. See LICENSE-CONTENT.md."]
    bad = 0
    for line in (ROOT / "data/selection.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        head, ids = line.split(":")
        ids = ids.split()
        assert len(ids) == len(set(ids)), head
        random.Random(head).shuffle(ids)  # fixed order of days, the same at every run
        out.append(f"@{head}")
        for pid in ids:
            book, a, b, n = pid.split(".")
            q, rest = section(root, book, f"{a}.{b}")[int(n) - 1]
            parts = [re.sub(r"^\s*\[(?:\w+ )?(?:\d{4}\w+|test)\]", "", q)]
            for k in PARTS[1:]:
                parts.append(re.search(r"\\begin\{%s\}(.*?)\\end\{%s\}" % (k, k), rest, re.S)[1])
            try:
                conv = [convert(p) for p in parts]
            except (ValueError, IndexError) as e:
                print(pid, repr(e), file=sys.stderr)
                bad += 1
                continue
            out.append(f"#{pid}")
            for k, ls in zip("qhas", conv):
                assert ls, (pid, k)
                out += [k + l for l in ls]
    (ROOT / "data/problems.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(sum(l.startswith("#") for l in out) - 2, "problems,", bad, "failed")
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
