//! Breaks a problem's paragraphs into lines, and the lines into pages.

use crate::kit::*;
use crate::math::{Brk, Bx, Cmd, Fonts, Math, Unit};
use crate::tex::{parse, Node};

/// One set line and the room above it.
#[derive(Debug, Clone)]
pub struct Line {
    pub bx: Bx,
    pub above: i32,
}

/// The most drawing commands of the text on one page; Grimoire stops a pass at 512.
pub const PAGE_CMDS: usize = 440;

/// Sets the lines of data/problems.txt's text in the width `w`.
pub fn set(k: &mut impl Kit, f: &mut Fonts, paras: &[&str], w: i32) -> Vec<Line> {
    let mut out = Vec::new();
    for p in paras {
        let l = f.body;
        if let Some(m) = p.strip_prefix("$$") {
            let nodes = parse(m).unwrap_or_else(|e| vec![Node::Sym(e)]);
            // the later steps of a calculation begin with their relation, further in
            let indent = if matches!(nodes.first(), Some(Node::Rel(_))) { l } else { l / 2 };
            let units = Math::new(k, f).units(&nodes, w - 2 * l);
            wrap(units, w, indent, l * 2, l / 5, &mut out);
        } else {
            let units = prose(k, f, p, w);
            wrap(units, w, 0, 0, l * 2 / 5, &mut out);
        }
    }
    out
}

fn prose(k: &mut impl Kit, f: &mut Fonts, p: &str, w: i32) -> Vec<Unit> {
    let mut units: Vec<Unit> = Vec::new();
    let blank = (f.width(k, "a b", ROLE_BODY) - f.width(k, "ab", ROLE_BODY)).max(4);
    let mut space = false;
    for (i, bit) in p.split('$').enumerate() {
        if i % 2 == 1 {
            let nodes = parse(bit).unwrap_or_else(|e| vec![Node::Sym(e)]);
            let set = Math::new(k, f).units(&nodes, w);
            for (j, mut u) in set.into_iter().enumerate() {
                if j == 0 {
                    u.gap += if space { blank } else { 0 };
                    u.brk = if space { Brk::Good } else { Brk::No };
                }
                units.push(u);
            }
            space = false;
            continue;
        }
        for (j, word) in bit.split(' ').enumerate() {
            space |= j > 0;
            if word.is_empty() {
                continue;
            }
            // `＄` is a dollar sign of the text
            let bx = f.text(k, &word.replace('＄', "$"), ROLE_BODY);
            let brk = if space { Brk::Good } else { Brk::No };
            units.push(Unit { bx, gap: if space { blank } else { 0 }, brk });
            space = false;
        }
    }
    units
}

fn wrap(units: Vec<Unit>, w: i32, first: i32, rest: i32, above: i32, out: &mut Vec<Line>) {
    for (i, bx) in fill(units, w, first, rest).into_iter().enumerate() {
        out.push(Line { bx, above: if i == 0 { above } else { 2 } });
    }
}

/// Fills lines `w` wide: the first from `first`, the others from `rest`.
pub fn fill(mut units: Vec<Unit>, w: i32, first: i32, rest: i32) -> Vec<Bx> {
    let mut out = Vec::new();
    let mut start = 0;
    let mut indent = first;
    while start < units.len() {
        let (mut x, mut end) = (indent, start);
        while end < units.len() {
            let gap = if end == start { 0 } else { units[end].gap };
            if end > start && x + gap + units[end].bx.w > w {
                break;
            }
            x += gap + units[end].bx.w;
            end += 1;
        }
        if end < units.len() {
            let back = |b: Brk| (start + 1..=end).rev().find(|&i| units[i].brk == b);
            end = back(Brk::Good).or_else(|| back(Brk::Inside)).or_else(|| back(Brk::Weak)).unwrap_or(end);
        }
        let mut bx = Bx::default();
        let mut x = indent;
        for (i, u) in units[start..end].iter_mut().enumerate() {
            x += if i == 0 { 0 } else { u.gap };
            let w = u.bx.w;
            bx.put(std::mem::take(&mut u.bx), x, 0);
            x += w;
        }
        out.push(bx);
        (start, indent) = (end, rest);
    }
    out
}

/// A small bold heading under a rule.
pub fn heading(k: &mut impl Kit, f: &mut Fonts, s: &str, w: i32) -> Line {
    let mut bx = f.text(k, s, ROLE_CAPTION);
    let top = bx.asc + f.body / 4;
    bx.cmds.push(Cmd::Fill { x: 0, y: -top, w, h: 2 });
    bx.asc = top + 2;
    Line { bx, above: f.body / 2 }
}

/// Where each page starts, in lines, for pages `h` high; never empty.
pub fn pages(lines: &[Line], h: i32) -> Vec<usize> {
    let mut starts = vec![0];
    let (mut y, mut cmds) = (0, 0);
    for (i, l) in lines.iter().enumerate() {
        let lh = l.bx.asc + l.bx.desc;
        let first = *starts.last().unwrap() == i;
        let need = lh + if first { 0 } else { l.above };
        if !first && (y + need > h || cmds + l.bx.cmds.len() > PAGE_CMDS) {
            starts.push(i);
            (y, cmds) = (lh, l.bx.cmds.len());
        } else {
            y += need;
            cmds += l.bx.cmds.len();
        }
    }
    starts
}

#[cfg(test)]
mod tests {
    use super::*;

    fn unit(w: i32, brk: Brk) -> Unit {
        Unit { bx: Bx { w, ..Bx::default() }, gap: 0, brk }
    }

    #[test]
    fn a_line_breaks_outside_brackets_first() {
        let u = vec![unit(40, Brk::No), unit(20, Brk::Good), unit(20, Brk::Inside), unit(40, Brk::No)];
        let w: Vec<i32> = fill(u, 100, 0, 0).iter().map(|b| b.w).collect();
        assert_eq!(w, [40, 80]);
    }

    #[test]
    fn pages_hold_every_line_once() {
        let line = || Line { bx: Bx { asc: 20, desc: 20, ..Bx::default() }, above: 10 };
        assert_eq!(pages(&[line(), line(), line()], 90), [0, 2]);
        assert_eq!(pages(&[], 90), [0]);
    }
}
