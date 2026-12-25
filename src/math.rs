//! Lays maths out as boxes of texts and lines. A box's y = 0 is the middle of its line, where
//! Grimoire centres a text, so boxes of any size sit side by side on it.

use crate::kit::{Kit, ROLE_BODY, ROLE_SMALL};
use crate::tex::Node;
use std::collections::BTreeMap;
use std::rc::Rc;

#[derive(Debug, Clone)]
pub enum Cmd {
    /// A text whose line is centred at `y`.
    Text { x: i32, y: i32, w: i32, s: Rc<str>, role: i32 },
    Fill { x: i32, y: i32, w: i32, h: i32 },
    Line { p: [f32; 4], w: f32 },
}

#[derive(Debug, Clone, Default)]
pub struct Bx {
    pub w: i32,
    pub asc: i32,
    pub desc: i32,
    pub cmds: Vec<Cmd>,
}

impl Bx {
    /// Draws `o` in this box, moved by (dx, dy), and grows the height to hold it.
    pub fn put(&mut self, o: Bx, dx: i32, dy: i32) {
        self.asc = self.asc.max(o.asc - dy);
        self.desc = self.desc.max(o.desc + dy);
        self.w = self.w.max(dx + o.w);
        if self.cmds.is_empty() && (dx, dy) == (0, 0) {
            self.cmds = o.cmds;
        } else {
            self.cmds.extend(o.cmds.into_iter().map(|c| c.moved(dx, dy)));
        }
    }

    fn poly(&mut self, pts: &[(f32, f32)], w: f32) {
        for p in pts.windows(2) {
            self.cmds.push(Cmd::Line { p: [p[0].0, p[0].1, p[1].0, p[1].1], w });
        }
    }
}

impl Cmd {
    pub fn moved(self, dx: i32, dy: i32) -> Cmd {
        match self {
            Cmd::Text { x, y, w, s, role } => Cmd::Text { x: x + dx, y: y + dy, w, s, role },
            Cmd::Fill { x, y, w, h } => Cmd::Fill { x: x + dx, y: y + dy, w, h },
            Cmd::Line { p, w } => {
                let (dx, dy) = (dx as f32, dy as f32);
                Cmd::Line { p: [p[0] + dx, p[1] + dy, p[2] + dx, p[3] + dy], w }
            }
        }
    }
}

/// Text widths and line heights in the reader's font, each text measured once.
pub struct Fonts {
    /// By role.
    widths: [BTreeMap<Rc<str>, i32>; 2],
    pub body: i32,
    pub small: i32,
}

impl Fonts {
    pub fn new(k: &mut impl Kit) -> Fonts {
        use crate::kit::{M_LINE_BODY, M_LINE_SMALL};
        Fonts { widths: Default::default(), body: k.metric(M_LINE_BODY).max(20), small: k.metric(M_LINE_SMALL).max(16) }
    }

    pub fn line(&self, role: i32) -> i32 {
        if role == ROLE_BODY { self.body } else { self.small }
    }

    /// The text shared by all its uses, and its width.
    fn known(&mut self, k: &mut impl Kit, s: &str, role: i32) -> (Rc<str>, i32) {
        // headings are few and not kept
        let Some(widths) = self.widths.get_mut(role as usize) else {
            return (s.into(), k.measure_width(s, role).max(0));
        };
        if let Some((t, &w)) = widths.get_key_value(s) {
            return (t.clone(), w);
        }
        let (t, w): (Rc<str>, i32) = (s.into(), k.measure_width(s, role).max(0));
        widths.insert(t.clone(), w);
        (t, w)
    }

    pub fn width(&mut self, k: &mut impl Kit, s: &str, role: i32) -> i32 {
        self.known(k, s, role).1
    }

    pub fn text(&mut self, k: &mut impl Kit, s: &str, role: i32) -> Bx {
        let (s, w) = self.known(k, s, role);
        let half = self.line(role) / 2;
        Bx { w, asc: half, desc: half, cmds: vec![Cmd::Text { x: 0, y: 0, w, s, role }] }
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Brk {
    No,
    /// Only when the line has no better place.
    Weak,
    /// At an operator inside brackets.
    Inside,
    Good,
}

/// A piece of a line that is never cut, and the space before it (dropped at a line's start).
#[derive(Debug, Clone)]
pub struct Unit {
    pub bx: Bx,
    pub gap: i32,
    pub brk: Brk,
}

#[derive(Clone, Copy)]
struct Size {
    role: i32,
    /// Inside a fraction already: the next one is small.
    nested: bool,
}

const SMALL: Size = Size { role: ROLE_SMALL, nested: true };

#[derive(Clone, Copy, PartialEq)]
enum Kind {
    Start,
    Ord,
    Open,
    Punct,
    Op,
    Func,
}

pub struct Math<'a, K: Kit> {
    pub k: &'a mut K,
    pub f: &'a mut Fonts,
    /// While a piece too wide for a line is set: the width at which its inner rows wrap.
    limit: i32,
}

impl<'a, K: Kit> Math<'a, K> {
    pub fn new(k: &'a mut K, f: &'a mut Fonts) -> Self {
        Math { k, f, limit: i32::MAX }
    }
}

impl<K: Kit> Math<'_, K> {
    /// The pieces of a formula set in a line at most `max` wide.
    pub fn units(&mut self, nodes: &[Node], max: i32) -> Vec<Unit> {
        self.row(nodes, Size { role: ROLE_BODY, nested: false }, max)
    }

    fn joined(&mut self, nodes: &[Node], z: Size) -> Bx {
        let mut out = Bx::default();
        let half = self.f.line(z.role) / 2;
        (out.asc, out.desc) = (half, half);
        let units = self.row(nodes, z, i32::MAX);
        if units.iter().map(|u| u.gap + u.bx.w).sum::<i32>() > self.limit {
            return stack(crate::flow::fill(units, self.limit, 0, half));
        }
        for u in units {
            let x = out.w + u.gap;
            out.put(u.bx, x, 0);
        }
        out
    }

    fn row(&mut self, nodes: &[Node], z: Size, max: i32) -> Vec<Unit> {
        let l = self.f.line(z.role);
        let small = z.role != ROLE_BODY;
        let mut out: Vec<Unit> = Vec::new();
        let mut prev = Kind::Start;
        let mut space = 0;
        // brackets open so far
        let mut depth = 0;
        let mut i = 0;
        while i < nodes.len() {
            let n = &nodes[i];
            i += 1;
            let head = match n {
                Node::Script { base, .. } => base,
                n => n,
            };
            match n {
                Node::Space(m) => {
                    space += if prev == Kind::Start { 0 } else { l * m / 1000 };
                    continue;
                }
                Node::Sym(first) => {
                    // neighbours drawn as one text; a comma keeps a space after it
                    let mut s = first.clone();
                    while let Some(Node::Sym(t)) = nodes.get(i) {
                        if s.ends_with(',') {
                            s.push(' ');
                        }
                        s.push_str(t);
                        i += 1;
                    }
                    if s == "," && i < nodes.len() {
                        s.push(' ');
                    }
                    let opened = s.matches(['(', '[', '{']).count() as i32 - s.matches([')', ']', '}']).count() as i32;
                    depth = (depth + opened).max(0);
                    let gap = if prev == Kind::Func && !s.starts_with(['(', '[']) { l / 8 } else { 0 };
                    let closing = s.starts_with([')', ']', ',', '.', '!']);
                    let mut brk = if closing || prev == Kind::Open || prev == Kind::Func { Brk::No } else { Brk::Weak };
                    prev = match s.trim_end().chars().last() {
                        Some('(' | '[' | '{') => Kind::Open,
                        Some(',') => Kind::Punct,
                        _ => Kind::Ord,
                    };
                    let mut g = gap + std::mem::take(&mut space);
                    // words of a \text can part
                    let words: Vec<&str> = if s.contains(' ') && !small { s.split_inclusive(' ').collect() } else { vec![&s] };
                    for w in words {
                        let bx = self.f.text(self.k, w, z.role);
                        out.push(Unit { bx, gap: std::mem::take(&mut g), brk });
                        brk = Brk::Good;
                    }
                    continue;
                }
                _ => {}
            }
            let (gap, brk, kind) = match head {
                // `=` with a `?` over it is a relation as well
                n if relation(n) => (if small { l / 10 } else { l / 4 }, Brk::Good, Kind::Op),
                Node::Bin(_) if matches!(prev, Kind::Ord) => (if small { l / 14 } else { l / 6 }, Brk::Good, Kind::Op),
                // a sign
                Node::Bin(_) => (0, Brk::No, Kind::Open),
                Node::Func(_) => (if prev == Kind::Ord || prev == Kind::Func { l / 8 } else { 0 }, Brk::Weak, Kind::Func),
                Node::Int => (if prev == Kind::Ord { l / 8 } else { 0 }, Brk::Weak, Kind::Open),
                Node::Fence(..) => (0, Brk::Weak, Kind::Ord),
                _ => (if prev == Kind::Func { l / 8 } else { 0 }, Brk::Weak, Kind::Ord),
            };
            let brk = if brk == Brk::Weak && matches!(prev, Kind::Open | Kind::Func | Kind::Start) { Brk::No } else { brk };
            // an operator's space stands on both sides
            let brk = if brk == Brk::Good && depth > 0 { Brk::Inside } else { brk };
            let after = if relation(head) || matches!(head, Node::Bin(_)) { gap } else { 0 };
            let gap = gap + std::mem::take(&mut space);
            prev = kind;
            space = after;
            let bx = self.node(n, z);
            if bx.w <= max {
                out.push(Unit { bx, gap, brk });
                continue;
            }
            // Too wide for a line: open a fence so its body can break, or make the piece small.
            let Node::Fence(a, body, b) = head else {
                let mut bx = self.node(n, SMALL);
                if bx.w > max {
                    self.limit = max - 2 * l;
                    bx = self.node(n, SMALL);
                    self.limit = i32::MAX;
                }
                out.push(Unit { bx, gap, brk });
                continue;
            };
            let whole = self.joined(body, z);
            let open = self.delim(*a, whole.asc, whole.desc, z);
            let mut close = self.delim(*b, whole.asc, whole.desc, z);
            if let Node::Script { sup, sub, .. } = n {
                close = self.scripts(close, sup, sub, false);
            }
            out.push(Unit { bx: open, gap, brk });
            let mut inner = self.row(body, z, max);
            for u in inner.iter_mut().filter(|u| u.brk == Brk::Good) {
                u.brk = Brk::Inside;
            }
            if let Some(u) = inner.first_mut() {
                u.brk = Brk::No;
            }
            out.append(&mut inner);
            out.push(Unit { bx: close, gap: 0, brk: Brk::No });
        }
        out
    }

    fn node(&mut self, n: &Node, z: Size) -> Bx {
        let l = self.f.line(z.role);
        match n {
            Node::Sym(s) | Node::Rel(s) | Node::Bin(s) | Node::Func(s) => self.f.text(self.k, s, z.role),
            Node::Space(m) => Bx { w: l * m / 1000, ..Bx::default() },
            Node::Group(g) => self.joined(g, z),
            Node::Int => integral(l),
            Node::Pi => pi(l),
            Node::Frac(a, b) => {
                let c = if z.nested { SMALL } else { Size { role: z.role, nested: true } };
                let (a, b) = (self.joined(a, c), self.joined(b, c));
                let pad = l / 10;
                let mut out = Bx { w: a.w.max(b.w) + 2 * pad, ..Bx::default() };
                let (ax, bx) = ((out.w - a.w) / 2, (out.w - b.w) / 2);
                // the axis is a little under the line's middle; a line has room of its own above and below
                let axis = l / 16;
                let (up, down) = (axis - a.desc + l / 14, axis + b.asc - l / 24);
                out.put(a, ax, up);
                out.put(b, bx, down);
                out.cmds.push(Cmd::Fill { x: pad / 2, y: axis - 1, w: out.w - pad, h: 3 });
                out.w += pad / 2;
                out
            }
            Node::Sqrt(index, body) => {
                let b = self.joined(body, z);
                let sign = l * 45 / 100;
                let ix = if index.is_empty() { Bx::default() } else { self.joined(index, SMALL) };
                let x0 = (ix.w - sign / 3).max(0);
                let (top, bot) = (-(b.asc as f32), b.desc as f32 - l as f32 * 0.1);
                let (x, s) = (x0 as f32, sign as f32);
                let mut out = Bx::default();
                let mid = bot - (l as f32) * 0.42;
                out.poly(&[(x + s * 0.05, mid + 4.0), (x + s * 0.25, mid)], 2.5);
                out.poly(&[(x + s * 0.25, mid), (x + s * 0.55, bot)], 4.5);
                out.poly(&[(x + s * 0.55, bot), (x + s, top + 1.0)], 2.5);
                out.cmds.push(Cmd::Fill { x: x0 + sign - 1, y: -b.asc, w: b.w + l / 12, h: 3 });
                if !index.is_empty() {
                    out.put(ix, 0, mid as i32 - self.f.small / 2);
                }
                out.put(b, x0 + sign, 0);
                out.asc += l / 8;
                out.w += l / 10;
                out
            }
            Node::Fence(a, body, b) => {
                let mut inner = self.joined(body, z);
                let (asc, desc) = (inner.asc, inner.desc);
                let mut out = self.delim(*a, asc, desc, z);
                let x = out.w;
                inner.w += self.delim(*b, asc, desc, z).w;
                let close = self.delim(*b, asc, desc, z);
                let cx = x + inner.w - close.w;
                out.put(inner, x, 0);
                out.put(close, cx, 0);
                out
            }
            Node::Script { base, sup, sub } => {
                if matches!(&**base, Node::Func(s) if s == "lim") {
                    let b = self.node(base, z);
                    let s = self.joined(sub, SMALL);
                    let w = b.w.max(s.w);
                    let mut out = Bx::default();
                    let (bx, sx, dy) = ((w - b.w) / 2, (w - s.w) / 2, b.desc + s.asc - l / 4);
                    out.put(b, bx, 0);
                    out.put(s, sx, dy);
                    out.w += l / 8;
                    return out;
                }
                let b = self.node(base, z);
                let int = matches!(**base, Node::Int);
                self.scripts(b, sup, sub, int)
            }
            Node::Over(base, over) => {
                let (b, o) = (self.joined(base, z), self.joined(over, SMALL));
                let w = b.w.max(o.w);
                let (bx, ox, dy) = ((w - b.w) / 2, (w - o.w) / 2, -(b.asc + o.desc - l / 4));
                let mut out = Bx::default();
                out.put(b, bx, 0);
                out.put(o, ox, dy);
                out
            }
            Node::Under(body, label) => {
                let (b, u) = (self.joined(body, z), self.joined(label, SMALL));
                let w = b.w.max(u.w);
                let (bx, ux, y, bw) = ((w - b.w) / 2, (w - u.w) / 2, b.desc, b.w);
                let mut out = Bx::default();
                out.put(b, bx, 0);
                let t = l / 8;
                out.cmds.push(Cmd::Fill { x: bx, y: y + t, w: bw, h: 3 });
                out.cmds.push(Cmd::Fill { x: bx, y, w: 3, h: t });
                out.cmds.push(Cmd::Fill { x: bx + bw - 3, y, w: 3, h: t });
                if label.is_empty() {
                    out.desc += t + 3;
                } else {
                    let dy = y + t + 3 + u.asc;
                    out.put(u, ux, dy);
                }
                out
            }
        }
    }

    /// `b` with its superscript and subscript beside it.
    fn scripts(&mut self, b: Bx, sup: &[Node], sub: &[Node], int: bool) -> Bx {
        let s = self.f.small;
        let (asc, desc, w) = (b.asc, b.desc, b.w);
        let mut out = Bx::default();
        out.put(b, 0, 0);
        if !sup.is_empty() {
            let u = self.joined(sup, SMALL);
            let dy = -(asc - s * 3 / 10) - (u.desc - s / 2);
            out.put(u, w, dy);
        }
        if !sub.is_empty() {
            let u = self.joined(sub, SMALL);
            let dy = desc - s * 3 / 10 + (u.asc - s / 2);
            // an integral's lower limit tucks under its slant
            out.put(u, if int { w * 6 / 10 } else { w }, dy);
        }
        out.w += s / 16;
        out
    }

    /// A delimiter for a body of this height: the font's own when it is one line high, else drawn.
    fn delim(&mut self, c: char, asc: i32, desc: i32, z: Size) -> Bx {
        let l = self.f.line(z.role);
        if c == '\0' {
            return Bx::default();
        }
        if asc + desc <= l * 5 / 4 {
            return self.f.text(self.k, &c.to_string(), z.role);
        }
        let w = l * 3 / 10;
        let mut out = Bx { w, asc, desc, cmds: Vec::new() };
        let (t, h) = (-(asc as f32) + 2.0, (asc + desc) as f32 - 4.0);
        // points of the left-hand form in the unit square, mirrored for the right-hand one
        let pts: &[(f32, f32)] = match c {
            '(' | ')' => &[(0.85, 0.0), (0.42, 0.13), (0.2, 0.33), (0.2, 0.67), (0.42, 0.87), (0.85, 1.0)],
            '[' | ']' => &[(0.8, 0.0), (0.3, 0.0), (0.3, 1.0), (0.8, 1.0)],
            '{' | '}' => &[
                (0.9, 0.0), (0.6, 0.03), (0.5, 0.1), (0.5, 0.42), (0.15, 0.5), (0.5, 0.58), (0.5, 0.9), (0.6, 0.97),
                (0.9, 1.0),
            ],
            _ => &[(0.5, 0.0), (0.5, 1.0)],
        };
        let mirror = matches!(c, ')' | ']' | '}');
        let pts: Vec<(f32, f32)> =
            pts.iter().map(|&(x, y)| ((if mirror { 1.0 - x } else { x }) * w as f32, t + y * h)).collect();
        out.poly(&pts, 3.0);
        out
    }
}

fn relation(n: &Node) -> bool {
    match n {
        Node::Rel(_) => true,
        Node::Over(base, _) => matches!(base[..], [Node::Rel(_)]),
        _ => false,
    }
}

/// A π as high as an x, on the line's baseline.
fn pi(l: i32) -> Bx {
    let l1 = l as f32;
    let (w, top, base, t) = (l1 * 0.44, -l1 * 0.13, l1 * 0.24, (l1 * 0.075).max(2.5));
    let mut out = Bx { w: (l1 * 0.5) as i32, asc: l / 2, desc: l / 2, cmds: Vec::new() };
    let x = l1 * 0.03;
    out.poly(&[(x, top + t), (x + w * 0.14, top), (x + w, top)], t);
    out.poly(&[(x + w * 0.34, top), (x + w * 0.24, base)], t);
    out.poly(&[(x + w * 0.7, top), (x + w * 0.7, base - t), (x + w * 0.9, base)], t);
    out
}

/// Rows one under the other, as one box about its middle.
fn stack(rows: Vec<Bx>) -> Bx {
    let h: i32 = rows.iter().map(|r| r.asc + r.desc).sum();
    let mut out = Bx::default();
    let mut y = -h / 2;
    for r in rows {
        let (dy, bottom) = (y + r.asc, y + r.asc + r.desc);
        out.put(r, 0, dy);
        y = bottom;
    }
    out
}

/// The integral sign, which no font of Grimoire has.
fn integral(l: i32) -> Bx {
    let (w, h) = (l as f32 * 0.52, l as f32 * 1.6);
    let mut out = Bx { w: w as i32 + l / 12, asc: (h / 2.0) as i32 + 2, desc: (h / 2.0) as i32 + 2, cmds: Vec::new() };
    let at = |x: f32, y: f32| (x * w, (y - 0.5) * h);
    out.poly(&[at(1.0, 0.07), at(0.9, 0.0), at(0.75, 0.02), at(0.63, 0.16)], 3.0);
    out.poly(&[at(0.63, 0.16), at(0.37, 0.84)], 4.5);
    out.poly(&[at(0.37, 0.84), at(0.25, 0.98), at(0.1, 1.0), at(0.0, 0.93)], 3.0);
    out
}
