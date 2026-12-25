//! What the reader chose, and what a tap changes.

use crate::data::{Part, LEVELS, TOPICS};

pub const HIT_TOPIC: i32 = 1;
pub const HIT_LEVEL: i32 = 10;
pub const HIT_HINT: i32 = 20;
pub const HIT_ANSWER: i32 = 21;
pub const HIT_SOLUTION: i32 = 22;
pub const HIT_PREV: i32 = 30;
pub const HIT_NEXT: i32 = 31;

const STATE_VERSION: u8 = 1;

#[derive(Debug, Clone, PartialEq)]
pub struct Model {
    pub italian: bool,
    pub topic: usize,
    pub level: usize,
    pub day: i64,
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
        let (topic, level) = match *state {
            [STATE_VERSION, t, l] if (t as usize) < TOPICS && (l as usize) < LEVELS => (t as usize, l as usize),
            _ => (0, 0),
        };
        Model { italian, topic, level, day: 0, open: None, page: 0, pages: 1, seek: false }
    }

    pub fn state(&self) -> [u8; 3] {
        [STATE_VERSION, self.topic as u8, self.level as u8]
    }

    fn close(&mut self) {
        (self.open, self.page, self.seek) = (None, 0, false);
    }

    /// A new day closes what was open.
    pub fn set_day(&mut self, day: i64) {
        if day != self.day {
            self.day = day;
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
        m.set_day(5);
        m.tap(HIT_SOLUTION);
        assert!(m.tap(HIT_LEVEL + 2));
        assert_eq!((m.level, m.open), (2, None));
        m.tap(HIT_SOLUTION);
        m.set_day(5);
        assert!(m.open.is_some());
        m.set_day(6);
        assert!(m.open.is_none());
    }

    #[test]
    fn state_survives_and_garbage_does_not() {
        let mut m = Model::new(false, &[]);
        m.tap(HIT_TOPIC + 1);
        m.tap(HIT_LEVEL + 1);
        let n = Model::new(false, &m.state());
        assert_eq!((n.topic, n.level), (1, 1));
        for bad in [&[][..], &[1, 9, 9], &[2, 1, 1], &[1, 1]] {
            assert_eq!(Model::new(false, bad).topic, 0);
        }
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
