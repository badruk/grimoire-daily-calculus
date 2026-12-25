//! What the reader chose, and what a tap changes.

use crate::data::{Part, LEVELS, TOPICS};

pub const HIT_TOPIC: i32 = 1;
pub const HIT_LEVEL: i32 = 10;
pub const HIT_HINT: i32 = 20;
pub const HIT_ANSWER: i32 = 21;
pub const HIT_SOLUTION: i32 = 22;
pub const HIT_PREV: i32 = 30;
pub const HIT_NEXT: i32 = 31;
pub const HIT_DAY_BACK: i32 = 40;
pub const HIT_TODAY: i32 = 41;
pub const HIT_DAY_ON: i32 = 42;

const STATE_VERSION: u8 = 2;
/// Topic and level alone.
const OLD_VERSION: u8 = 1;
pub const STATE_LEN: usize = 11;
/// The farthest from today, in days.
const FAR: i64 = 365;

#[derive(Debug, Clone, PartialEq)]
pub struct Model {
    pub italian: bool,
    pub topic: usize,
    pub level: usize,
    /// The day it is, counted from 1970-01-01.
    pub today: i64,
    /// Days from today to the one shown.
    pub shift: i64,
    /// The part open under the question.
    pub open: Option<Part>,
    pub page: usize,
    /// Pages of the last drawing.
    pub pages: usize,
    /// The next drawing turns to the part just opened.
    pub seek: bool,
}

impl Model {
    pub fn new(italian: bool, state: &[u8]) -> Model {
        let (topic, level, today, shift) = match *state {
            [OLD_VERSION, t, l] => (t, l, 0, 0),
            [STATE_VERSION, t, l, a, b, c, d, e, f, g, h] => {
                let int = |b| i64::from(i32::from_le_bytes(b));
                (t, l, int([a, b, c, d]), int([e, f, g, h]))
            }
            _ => (0, 0, 0, 0),
        };
        if topic as usize >= TOPICS || level as usize >= LEVELS || shift.abs() > FAR {
            return Model::new(italian, &[]);
        }
        let (topic, level) = (topic as usize, level as usize);
        Model { italian, topic, level, today, shift, open: None, page: 0, pages: 1, seek: false }
    }

    pub fn state(&self) -> [u8; STATE_LEN] {
        let mut s = [STATE_VERSION, self.topic as u8, self.level as u8, 0, 0, 0, 0, 0, 0, 0, 0];
        s[3..7].copy_from_slice(&(self.today as i32).to_le_bytes());
        s[7..].copy_from_slice(&(self.shift as i32).to_le_bytes());
        s
    }

    /// The day shown.
    pub fn day(&self) -> i64 {
        self.today + self.shift
    }

    fn close(&mut self) {
        (self.open, self.page, self.seek) = (None, 0, false);
    }

    /// A new day closes what was open, and shows today again.
    pub fn set_today(&mut self, day: i64) {
        if day != self.today {
            (self.today, self.shift) = (day, 0);
            self.close();
        }
    }

    /// Whether the picture changed.
    pub fn tap(&mut self, id: i32) -> bool {
        let before = self.clone();
        let part = match id {
            HIT_HINT => Some(Part::Hint),
            HIT_ANSWER => Some(Part::Answer),
            HIT_SOLUTION => Some(Part::Solution),
            _ => None,
        };
        if part.is_some() {
            let again = self.open == part;
            self.close();
            if !again {
                (self.open, self.seek) = (part, true);
            }
        } else if (HIT_DAY_BACK..=HIT_DAY_ON).contains(&id) {
            let to = match id {
                HIT_DAY_BACK => (self.shift - 1).max(-FAR),
                HIT_DAY_ON => (self.shift + 1).min(FAR),
                _ => 0,
            };
            if to != self.shift {
                self.shift = to;
                self.close();
            }
        } else if id == HIT_PREV {
            self.page = self.page.saturating_sub(1);
        } else if id == HIT_NEXT {
            self.page = (self.page + 1).min(self.pages - 1);
        } else if (HIT_TOPIC..HIT_TOPIC + TOPICS as i32).contains(&id) {
            let t = (id - HIT_TOPIC) as usize;
            if t != self.topic {
                self.topic = t;
                self.close();
            }
        } else if (HIT_LEVEL..HIT_LEVEL + LEVELS as i32).contains(&id) {
            let l = (id - HIT_LEVEL) as usize;
            if l != self.level {
                self.level = l;
                self.close();
            }
        }
        *self != before
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parts_open_one_at_a_time_and_close() {
        let mut m = Model::new(false, &[]);
        assert!(m.tap(HIT_HINT));
        assert_eq!(m.open, Some(Part::Hint));
        assert!(m.tap(HIT_SOLUTION));
        assert_eq!(m.open, Some(Part::Solution));
        assert!(m.tap(HIT_SOLUTION));
        assert_eq!(m.open, None);
        assert!(!m.tap(-1));
    }

    #[test]
    fn another_problem_hides_the_solution() {
        let mut m = Model::new(false, &[]);
        m.set_today(5);
        m.tap(HIT_SOLUTION);
        assert!(m.tap(HIT_LEVEL + 2));
        assert_eq!((m.level, m.open), (2, None));
        m.tap(HIT_SOLUTION);
        m.set_today(5);
        assert!(m.open.is_some());
        m.set_today(6);
        assert!(m.open.is_none());
    }

    #[test]
    fn state_survives_and_garbage_does_not() {
        let mut m = Model::new(false, &[]);
        m.tap(HIT_TOPIC + 1);
        m.tap(HIT_LEVEL + 1);
        let n = Model::new(false, &m.state());
        assert_eq!((n.topic, n.level), (1, 1));
        for bad in [&[][..], &[1, 9, 9], &[2, 1, 1], &[3, 1, 1], &[1, 1]] {
            assert_eq!(Model::new(false, bad).topic, 0);
        }
    }

    #[test]
    fn another_day_lasts_until_the_day_changes() {
        let mut m = Model::new(false, &[]);
        m.set_today(100);
        m.tap(HIT_HINT);
        assert!(m.tap(HIT_DAY_ON));
        assert_eq!((m.day(), m.open), (101, None));
        let mut n = Model::new(false, &m.state());
        n.set_today(100);
        assert_eq!(n.day(), 101);
        n.set_today(101);
        assert_eq!((n.day(), n.shift), (101, 0));
        assert!(!n.tap(HIT_TODAY));
        n.tap(HIT_DAY_BACK);
        assert_eq!(n.day(), 100);
        assert!(n.tap(HIT_TODAY));
        assert_eq!(n.day(), 101);
    }

    #[test]
    fn the_first_versions_state_is_read() {
        let m = Model::new(false, &[1, 1, 2]);
        assert_eq!((m.topic, m.level, m.shift), (1, 2, 0));
    }

    #[test]
    fn pages_stay_in_range() {
        let mut m = Model::new(false, &[]);
        m.pages = 2;
        assert!(!m.tap(HIT_PREV));
        assert!(m.tap(HIT_NEXT));
        assert!(!m.tap(HIT_NEXT));
    }
}
