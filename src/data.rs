//! The problems, compiled in from data/problems.txt (written by tools/generate.py).

// `LISTS`: for each topic and level, the problems' (id, text). Written by build.rs, so that a
// drawing, whose instructions Grimoire counts, need not search the whole text.
include!(concat!(env!("OUT_DIR"), "/problems.rs"));

pub const TOPICS: usize = 3;
pub const LEVELS: usize = 3;

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Part {
    Question,
    Hint,
    Answer,
    Solution,
}

#[derive(Debug, Clone, Copy)]
pub struct Problem {
    /// `<book>.<section>.<n>`, or `0.<n>` for this widget's own
    pub id: &'static str,
    body: &'static str,
}

impl Problem {
    pub fn part(&self, p: Part) -> Vec<&'static str> {
        let c = match p {
            Part::Question => 'q',
            Part::Hint => 'h',
            Part::Answer => 'a',
            Part::Solution => 's',
        };
        self.body.lines().filter_map(|l| l.strip_prefix(c)).collect()
    }

    /// The CLP book (`1` or `2`) and the section (`2.9`) it comes from; nothing for this widget's own.
    pub fn source(&self) -> Option<(&'static str, &'static str)> {
        let (book, rest) = self.id.split_once('.').unwrap_or((self.id, ""));
        (book != "0").then(|| (book, rest.rsplit_once('.').map_or(rest, |(s, _)| s)))
    }
}

pub fn problems(topic: usize, level: usize) -> impl ExactSizeIterator<Item = Problem> {
    LISTS[topic * LEVELS + level].iter().map(|&(id, body)| Problem { id, body })
}

/// The problem of a day: the list in its fixed order, one a day, again from its start at the end.
pub fn of_day(topic: usize, level: usize, day: i64) -> Problem {
    let list = LISTS[topic * LEVELS + level];
    let (id, body) = list[day.rem_euclid(list.len() as i64) as usize];
    Problem { id, body }
}

/// The calendar date (year, month 1 to 12, day) of a day counted from 1970-01-01.
pub fn civil(day: i64) -> (i64, usize, i64) {
    let z = day + 719_468;
    let era = z.div_euclid(146_097);
    let doe = z.rem_euclid(146_097);
    let yoe = (doe - doe / 1460 + doe / 36_524 - doe / 146_096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    (yoe + era * 400 + i64::from(m <= 2), m as usize, doy - (153 * mp + 2) / 5 + 1)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::tex::parse;

    fn all() -> impl Iterator<Item = Problem> {
        (0..TOPICS).flat_map(|t| (0..LEVELS).flat_map(move |l| problems(t, l)))
    }

    #[test]
    fn a_year_of_problems_in_each_list_and_none_twice() {
        for t in 0..TOPICS {
            for l in 0..LEVELS {
                assert_eq!(problems(t, l).len(), 365, "{t} {l}");
            }
        }
        let ids: std::collections::HashSet<_> = all().map(|p| p.id).collect();
        assert_eq!(ids.len(), 9 * 365);
        // the same question, however it is worded
        let asked: std::collections::HashSet<String> = all()
            .map(|p| {
                let q = p.part(Part::Question).join(" ");
                let kind = ["second", "tangent", "slope"].map(|w| q.contains(w));
                let formulas: String = q.split('$').skip(1).step_by(2).filter(|m| *m != "f'(x)").collect();
                // CLP asks several things in words only
                let what = if p.source().is_some() { q.clone() } else { formulas.replace(' ', "") };
                format!("{kind:?}{what}")
            })
            .collect();
        assert_eq!(asked.len(), 9 * 365, "a question is there twice");
    }

    #[test]
    fn every_formula_parses() {
        for p in all() {
            for part in [Part::Question, Part::Hint, Part::Answer, Part::Solution] {
                let lines = p.part(part);
                assert!(!lines.is_empty(), "{} {part:?}", p.id);
                for l in lines {
                    if let Some(m) = l.strip_prefix("$$") {
                        parse(m).unwrap_or_else(|e| panic!("{}: {e}", p.id));
                        continue;
                    }
                    assert_eq!(l.matches('$').count() % 2, 0, "{}: {l}", p.id);
                    for m in l.split('$').skip(1).step_by(2) {
                        parse(m).unwrap_or_else(|e| panic!("{}: {e}", p.id));
                    }
                }
            }
        }
    }

    #[test]
    fn no_repeat_until_the_list_ends() {
        let n = problems(1, 0).len() as i64;
        let ids: std::collections::HashSet<_> = (20_000..20_000 + n).map(|d| of_day(1, 0, d).id).collect();
        assert_eq!(ids.len() as i64, n);
        assert_eq!(of_day(1, 0, 20_000).id, of_day(1, 0, 20_000 + n).id);
    }

    #[test]
    fn dates() {
        assert_eq!(civil(0), (1970, 1, 1));
        assert_eq!(civil(20_812), (2026, 12, 25));
        assert_eq!(civil(11_016), (2000, 2, 29));
    }
}
