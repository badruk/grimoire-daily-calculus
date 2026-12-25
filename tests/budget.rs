//! Runs the built module (`make package`) as Grimoire does, in the same interpreter, and checks the
//! budget of 20,000,000 a call for every problem. The host's own charges are KIT.md's, a little rounded up.

use wasmi::{Caller, Config, Engine, Extern, Instance, Linker, Module, Store};

const BUDGET: u64 = 20_000_000;
/// Other fonts and Grimoire versions may cost more than this estimate.
const ALLOWED: u64 = BUDGET / 2;

#[derive(Default)]
struct Host {
    now: i64,
    charges: u64,
    status: String,
}

type C<'a> = Caller<'a, Host>;

fn read(c: &C, ptr: i32, len: i32) -> String {
    let Some(Extern::Memory(m)) = c.get_export("memory") else { panic!("no memory") };
    let mut b = vec![0; len as usize];
    m.read(c, ptr as usize, &mut b).unwrap();
    String::from_utf8(b).expect("text is not UTF-8")
}

fn linker(e: &Engine) -> Linker<Host> {
    let mut l = Linker::new(e);
    let kit = "grimoire_kit";
    l.func_wrap(kit, "metric", |mut c: C, id: i32| -> i32 {
        c.data_mut().charges += 500;
        match id {
            5 => 54,
            6 => 42,
            12 => 96,
            13 => 88,
            21 => 24,
            _ => 0,
        }
    })
    .unwrap();
    #[rustfmt::skip]
    l.func_wrap(kit, "text", |mut c: C, _x: i32, _y: i32, _w: i32, _h: i32, p: i32, n: i32, role: i32, _f: i32| -> i32 {
        read(&c, p, n);
        let bold = if role == 3 { 700 } else { 0 };
        c.data_mut().charges += 500 + n as u64 * (32 * 44 + bold);
        0
    }).unwrap();
    l.func_wrap(kit, "measure_width", |mut c: C, p: i32, n: i32, role: i32| -> i32 {
        c.data_mut().charges += 500 + 32 * n as u64;
        read(&c, p, n).chars().count() as i32 * if role == 0 { 22 } else { 17 }
    })
    .unwrap();
    #[rustfmt::skip]
    l.func_wrap(kit, "button", |mut c: C, _i: i32, _x: i32, _y: i32, _w: i32, _h: i32, _p: i32, _n: i32, _q: i32, _m: i32, _s: i32| -> i32 {
        c.data_mut().charges += 60_000;
        0
    }).unwrap();
    #[rustfmt::skip]
    l.func_wrap(kit, "chip", |mut c: C, _i: i32, _x: i32, _y: i32, _w: i32, _h: i32, _p: i32, _n: i32, _s: i32| -> i32 {
        c.data_mut().charges += 60_000;
        0
    }).unwrap();
    l.func_wrap(kit, "divider", |mut c: C, _x: i32, _y: i32, _w: i32| c.data_mut().charges += 10_000).unwrap();
    #[rustfmt::skip]
    l.func_wrap(kit, "pager", |mut c: C, _a: i32, _b: i32, _x: i32, _y: i32, _w: i32, _p: i32, _n: i32| -> i32 {
        c.data_mut().charges += 200_000;
        0
    }).unwrap();
    l.func_wrap(kit, "fill", |mut c: C, _x: i32, _y: i32, w: i32, h: i32, _g: i32| {
        c.data_mut().charges += 500 + (w * h / 32) as u64;
    })
    .unwrap();
    l.func_wrap(kit, "line", |mut c: C, _x0: f32, y0: f32, _x1: f32, y1: f32, w: f32, _g: i32| {
        c.data_mut().charges += 500 + ((y0 - y1).abs() + w + 2.0) as u64 * 60;
    })
    .unwrap();
    let g = "grimoire";
    l.func_wrap(g, "status", |mut c: C, p: i32, n: i32| {
        let s = read(&c, p, n);
        c.data_mut().status = s;
    })
    .unwrap();
    l.func_wrap(g, "setting", |_: C, _: i32, _: i32, _: i32, _: i32| -> i32 { 0 }).unwrap();
    l.func_wrap(g, "state_get", |_: C, _: i32, _: i32| -> i32 { 0 }).unwrap();
    l.func_wrap(g, "state_set", |_: C, _: i32, _: i32| {}).unwrap();
    l.func_wrap(g, "now", |c: C| -> i64 { c.data().now }).unwrap();
    l
}

struct Widget {
    store: Store<Host>,
    inst: Instance,
}

impl Widget {
    fn start(&mut self) {
        self.store.set_fuel(BUDGET).unwrap();
        self.store.data_mut().charges = 0;
    }

    fn used(&self) -> u64 {
        BUDGET - self.store.get_fuel().unwrap() + self.store.data().charges
    }

    fn draw(&mut self) -> u64 {
        self.start();
        let f = self.inst.get_typed_func::<(i32, i32, i32), ()>(&self.store, "widget_draw").unwrap();
        f.call(&mut self.store, (972, 1214, 1000)).unwrap_or_else(|e| panic!("{}: {e}", self.store.data().status));
        self.used()
    }

    fn tap(&mut self, id: i32) -> i32 {
        self.start();
        let f = self.inst.get_typed_func::<(i32, i32, i32, i32, i32), i32>(&self.store, "kit_event").unwrap();
        f.call(&mut self.store, (1, id, 0, 0, 0)).unwrap()
    }
}

#[test]
fn every_problem_keeps_the_budget() {
    let path = concat!(env!("CARGO_MANIFEST_DIR"), "/daily-calculus.bin");
    let bin = std::fs::read(path).expect("no daily-calculus.bin: run `make package`");
    let mut config = Config::default();
    config.consume_fuel(true);
    let engine = Engine::new(&config);
    let module = Module::new(&engine, &bin[..]).unwrap();
    let linker = linker(&engine);
    let mut costs: Vec<(u64, String)> = Vec::new();
    for topic in 0..3 {
        for level in 0..3 {
            let days = grimoire_daily_calculus::data::problems(topic, level).len() as i64;
            for day in 0..days {
                // a new instance for each, so that nothing is measured or set yet
                let mut store = Store::new(&engine, Host { now: day * 86_400, ..Host::default() });
                store.set_fuel(BUDGET).unwrap();
                let inst = linker.instantiate_and_start(&mut store, &module).unwrap();
                let mut w = Widget { store, inst };
                w.tap(1 + topic as i32);
                w.tap(10 + level as i32);
                w.tap(22);
                loop {
                    let used = w.draw();
                    costs.push((used, w.store.data().status.clone()));
                    if w.tap(31) == 0 {
                        break;
                    }
                }
            }
        }
    }
    costs.sort();
    for (n, s) in costs.iter().rev().take(5) {
        println!("{n:>10}  {s}");
    }
    let (most, what) = costs.last().unwrap();
    assert!(*most < ALLOWED, "{what} takes {most}, more than {ALLOWED}");
}
