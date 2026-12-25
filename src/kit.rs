//! The subset of Grimoire's `grimoire_kit` the widget draws with, as a trait so
//! drawing can be tested off the device.

pub const ROLE_BODY: i32 = 0;
pub const ROLE_SMALL: i32 = 1;
pub const ROLE_CAPTION: i32 = 3;

pub const TONE_MUTED: i32 = 1 << 4;

pub const STYLE_PLAIN: i32 = 0;
pub const STYLE_SELECTED: i32 = 1;

// Metric ids (KIT.md, Metrics).
pub const M_LINE_BODY: i32 = 5;
pub const M_LINE_SMALL: i32 = 6;
pub const M_BUTTON_H: i32 = 12;
pub const M_CHIP_H: i32 = 13;
pub const M_GAP: i32 = 21;
pub const M_THEME: i32 = 32;
pub const M_FONT: i32 = 33;

pub const PAGER_H: i32 = 90;

#[allow(clippy::too_many_arguments)]
pub trait Kit {
    fn metric(&mut self, id: i32) -> i32;
    fn text(&mut self, x: i32, y: i32, w: i32, h: i32, s: &str, role: i32, flags: i32);
    fn measure_width(&mut self, s: &str, role: i32) -> i32;
    fn button(&mut self, id: i32, x: i32, y: i32, w: i32, h: i32, label: &str, style: i32);
    fn chip(&mut self, id: i32, x: i32, y: i32, w: i32, h: i32, label: &str, selected: bool);
    fn divider(&mut self, x: i32, y: i32, w: i32);
    fn pager(&mut self, prev: i32, next: i32, x: i32, y: i32, w: i32, page: i32, pages: i32);
    fn fill(&mut self, x: i32, y: i32, w: i32, h: i32);
    fn line(&mut self, x0: f32, y0: f32, x1: f32, y1: f32, width: f32);
}
