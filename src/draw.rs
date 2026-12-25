//! Draws the widget's body.

use crate::data::{civil, of_day, Part, TOPICS};
use crate::flow::{heading, pages, set, Line};
use crate::kit::*;
use crate::math::{Cmd, Fonts};
use crate::model::*;

const TOPIC: [[&str; TOPICS]; 2] = [["Derivatives", "Integrals", "Limits"], ["Derivate", "Integrali", "Limiti"]];
const LEVEL: [[&str; 3]; 2] = [["Easy", "Medium", "Hard"], ["Facile", "Medio", "Difficile"]];
const PARTS: [[&str; 3]; 2] = [["Hint", "Answer", "Solution"], ["Aiuto", "Risposta", "Soluzione"]];
const MONTHS: [[&str; 12]; 2] = [
    [
        "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
        "December",
    ],
    [
        "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre",
    ],
];
const NOTE: [&str; 2] = ["Feldman, Rechnitzer, Yeager · CC BY-NC-SA 4.0 · log = ln", "MIT · log = ln"];

/// The set text, kept between drawings while nothing it depends on changes.
#[derive(Default)]
pub struct Cache {
    fonts: Option<([i32; 4], Fonts)>,
    text: Option<(TextKey, Vec<Line>, usize)>,
}

type TextKey = (&'static str, Option<Part>, bool, i32);

pub fn draw(k: &mut impl Kit, c: &mut Cache, m: &mut Model, w: i32, h: i32) {
    let look = [M_THEME, M_FONT, M_LINE_BODY, M_LINE_SMALL].map(|id| k.metric(id));
    if c.fonts.as_ref().map(|f| f.0) != Some(look) {
        *c = Cache { fonts: Some((look, Fonts::new(k))), text: None };
    }
    let f = &mut c.fonts.as_mut().unwrap().1;
    let lang = usize::from(m.italian);
    let gap = k.metric(M_GAP).clamp(8, 60);
    let (chip_h, button_h) = (k.metric(M_CHIP_H).max(60), k.metric(M_BUTTON_H).max(60));
    let (x, inner) = (gap, w - 2 * gap);
    let half = gap / 2;

    let mut y = half;
    let cell = |n: i32, i: i32| {
        let cw = (inner - (n - 1) * half) / n;
        (x + i * (cw + half), cw)
    };
    for (i, s) in TOPIC[lang].iter().enumerate() {
        let (cx, cw) = cell(TOPICS as i32, i as i32);
        k.chip(HIT_TOPIC + i as i32, cx, y, cw, chip_h, s, i == m.topic);
    }
    y += chip_h + half;
    for (i, s) in LEVEL[lang].iter().enumerate() {
        let (cx, cw) = cell(3, i as i32);
        k.chip(HIT_LEVEL + i as i32, cx, y, cw, chip_h, s, i == m.level);
    }
    y += chip_h + half;

    let p = of_day(m.topic, m.level, m.day());
    let (year, month, day) = civil(m.day());
    let source = match p.source() {
        Some((book, sec)) => format!("CLP-{book}, {} {sec}", ["section", "sezione"][lang]),
        None => ["Written for this widget", "Scritto per questo widget"][lang].to_string(),
    };
    let month = MONTHS[lang][month - 1];
    let side = chip_h * 5 / 4;
    k.chip(HIT_DAY_BACK, x, y, side, chip_h, "<", false);
    k.chip(HIT_DAY_ON, x + inner - side, y, side, chip_h, ">", false);
    let date = format!("{day} {month} {year}");
    // away from today, the date is a button back to it
    let label = if m.shift == 0 { format!("{}, {date}", ["Today", "Oggi"][lang]) } else { date };
    k.chip(HIT_TODAY, x + side + half, y, inner - 2 * (side + half), chip_h, &label, m.shift != 0);
    y += chip_h + half;
    k.text(x, y, inner, f.small, &source, ROLE_CAPTION, 0);
    y += f.small + half;
    k.divider(x, y, inner);
    y += gap;

    let foot = h - half - f.small;
    k.text(x, foot, inner, f.small, NOTE[usize::from(p.source().is_none())], ROLE_SMALL, TONE_MUTED);
    let buttons = foot - half - button_h;
    for (i, (s, part)) in PARTS[lang].iter().zip([Part::Hint, Part::Answer, Part::Solution]).enumerate() {
        let (cx, cw) = cell(3, i as i32);
        let style = if m.open == Some(part) { STYLE_SELECTED } else { STYLE_PLAIN };
        k.button(HIT_HINT + i as i32, cx, buttons, cw, button_h, s, style);
    }

    let key = (p.id, m.open, m.italian, inner);
    if c.text.as_ref().map(|t| t.0) != Some(key) {
        let mut lines = set(k, f, &p.part(Part::Question), inner);
        let at = lines.len();
        if let Some(part) = m.open {
            let title = PARTS[lang][part as usize - 1];
            lines.push(heading(k, f, title, inner));
            lines.extend(set(k, f, &p.part(part), inner));
        }
        c.text = Some((key, lines, at));
    }
    let (_, lines, part_at) = c.text.as_ref().unwrap();

    let mut room = buttons - half - y;
    let mut starts = pages(lines, room);
    if starts.len() > 1 {
        room -= PAGER_H + half;
        starts = pages(lines, room);
        m.page = m.page.min(starts.len() - 1);
    }
    m.pages = starts.len();
    if std::mem::take(&mut m.seek) {
        // a heading alone at a page's foot is no use: turn to its first line of text
        m.page = starts.iter().rposition(|&s| s <= part_at + 1).unwrap_or(0);
    }
    m.page = m.page.min(m.pages - 1);
    if m.pages > 1 {
        k.pager(HIT_PREV, HIT_NEXT, x, buttons - half - PAGER_H, inner, m.page as i32, m.pages as i32);
    }
    let from = starts[m.page];
    let to = starts.get(m.page + 1).copied().unwrap_or(lines.len());
    for (i, l) in lines[from..to].iter().enumerate() {
        y += l.bx.asc + if i == 0 { 0 } else { l.above };
        for c in &l.bx.cmds {
            match c.clone().moved(x, y) {
                Cmd::Text { x, y, w, s, role } => {
                    let lh = f.line(role);
                    // room to spare, so that a rounding never cuts the text short
                    k.text(x, y - lh / 2, w + lh, lh, &s, role, 0);
                }
                Cmd::Fill { x, y, w, h } => k.fill(x, y, w, h),
                Cmd::Line { p, w } => k.line(p[0], p[1], p[2], p[3], w),
            }
        }
        y += l.bx.desc;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::data::{problems, LEVELS};

    /// Counts what Grimoire limits, and checks that everything stays in the body.
    #[derive(Default)]
    struct Rec {
        w: i32,
        h: i32,
        cmds: usize,
        bytes: usize,
        outside: Vec<String>,
        texts: String,
    }

    impl Rec {
        fn cmd(&mut self, x: i32, y: i32, w: i32, h: i32, what: &str) {
            self.cmds += 1;
            if x < 0 || y < 0 || x + w > self.w || y + h > self.h {
                self.outside.push(format!("{what} at {x},{y} {w}x{h}"));
            }
        }
    }

    impl Kit for Rec {
        fn metric(&mut self, id: i32) -> i32 {
            match id {
                M_LINE_BODY => 54,
                M_LINE_SMALL => 42,
                M_BUTTON_H => 96,
                M_CHIP_H => 88,
                M_GAP => 24,
                _ => 0,
            }
        }
        fn text(&mut self, x: i32, y: i32, w: i32, h: i32, s: &str, role: i32, _f: i32) {
            self.bytes += s.len();
            assert!(s.len() <= 1024);
            self.texts.push_str(s);
            let real = self.measure_width(s, role).min(w);
            self.bytes -= s.len();
            self.cmd(x, y, real, h, s);
        }
        fn measure_width(&mut self, s: &str, role: i32) -> i32 {
            self.bytes += s.len();
            // a wide face: Terminess, half its size a letter
            s.chars().count() as i32 * if role == ROLE_BODY { 22 } else { 17 }
        }
        fn button(&mut self, _: i32, x: i32, y: i32, w: i32, h: i32, s: &str, _: i32) {
            self.bytes += s.len();
            self.cmd(x, y, w, h, s);
        }
        fn chip(&mut self, _: i32, x: i32, y: i32, w: i32, h: i32, s: &str, _: bool) {
            self.bytes += s.len();
            self.cmd(x, y, w, h, s);
        }
        fn divider(&mut self, x: i32, y: i32, w: i32) {
            self.cmd(x, y, w, 10, "divider");
        }
        fn pager(&mut self, _: i32, _: i32, x: i32, y: i32, w: i32, _: i32, _: i32) {
            self.cmd(x, y, w, PAGER_H, "pager");
        }
        fn fill(&mut self, x: i32, y: i32, w: i32, h: i32) {
            self.cmd(x, y, w, h, "fill");
        }
        fn line(&mut self, x0: f32, y0: f32, x1: f32, y1: f32, _: f32) {
            let (x, y) = (x0.min(x1), y0.min(y1));
            self.cmd(x as i32, y as i32, (x0 - x1).abs() as i32, (y0 - y1).abs() as i32, "line");
        }
    }

    /// Every page of every problem, at the smallest, default and largest body of package.yaml.
    #[test]
    fn everything_fits_and_keeps_grimoires_limits() {
        let mut most = 0;
        let mut wrong = Vec::new();
        for (w, h) in [(872, 914), (972, 1214), (1274, 1650)] {
            for topic in 0..TOPICS {
                for level in 0..LEVELS {
                    for d in 0..problems(topic, level).len() as i64 {
                        for open in [None, Some(HIT_HINT), Some(HIT_ANSWER), Some(HIT_SOLUTION)] {
                            let mut m = Model::new(false, &[1, topic as u8, level as u8]);
                            m.set_today(d);
                            open.map(|id| m.tap(id));
                            let mut c = Cache::default();
                            loop {
                                let mut r = Rec { w, h, ..Rec::default() };
                                draw(&mut r, &mut c, &mut m, w, h);
                                most = most.max(r.cmds);
                                assert!(r.cmds <= 512, "{} commands", r.cmds);
                                assert!(r.bytes <= 16_384, "{} bytes", r.bytes);
                                let id = of_day(topic, level, d).id;
                                wrong.extend(r.outside.iter().map(|o| format!("{w} {id} {open:?} p{}: {o}", m.page)));
                                if m.page == 0 || !m.tap(HIT_PREV) {
                                    break;
                                }
                            }
                            while m.tap(HIT_NEXT) {
                                let mut r = Rec { w, h, ..Rec::default() };
                                draw(&mut r, &mut c, &mut m, w, h);
                                assert!(r.cmds <= 512, "{} commands", r.cmds);
                                let id = of_day(topic, level, d).id;
                                wrong.extend(r.outside.iter().map(|o| format!("{w} {id} {open:?} p{}: {o}", m.page)));
                            }
                        }
                    }
                }
            }
        }
        println!("most commands in a pass: {most}");
        assert!(wrong.is_empty(), "{} outside the body:\n{}", wrong.len(), wrong[..wrong.len().min(40)].join("\n"));
    }

    #[test]
    fn the_solution_is_not_shown_until_asked() {
        let mut m = Model::new(true, &[]);
        let mut c = Cache::default();
        let mut shown = |m: &mut Model| {
            let mut r = Rec { w: 972, h: 1214, ..Rec::default() };
            draw(&mut r, &mut c, m, 972, 1214);
            r.texts.matches("Risposta").count()
        };
        assert_eq!(shown(&mut m), 0);
        m.tap(HIT_ANSWER);
        assert_eq!(shown(&mut m), 1);
    }
}
