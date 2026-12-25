//! Turns data/problems.txt into `$OUT_DIR/problems.rs`.

use std::fmt::Write as _;
use std::{env, fs, path::Path};

const LISTS: [&str; 9] = [
    "derivatives easy", "derivatives medium", "derivatives hard", "integrals easy", "integrals medium",
    "integrals hard", "limits easy", "limits medium", "limits hard",
];

fn main() {
    println!("cargo:rerun-if-changed=data/problems.txt");
    let text = fs::read_to_string("data/problems.txt").unwrap();
    let mut out = String::from("static LISTS: [&[(&str, &str)]; 9] = [\n");
    let groups: Vec<&str> = text.split("\n@").skip(1).collect();
    assert_eq!(groups.len(), LISTS.len());
    for (group, key) in groups.iter().zip(LISTS) {
        let mut problems = group.split("\n#");
        assert_eq!(problems.next(), Some(key), "data/problems.txt: lists out of order");
        out.push_str("&[\n");
        for p in problems {
            let (id, body) = p.split_once('\n').expect("a problem without text");
            writeln!(out, "({id:?}, {body:?}),").unwrap();
        }
        out.push_str("],\n");
    }
    out.push_str("];\n");
    fs::write(Path::new(&env::var("OUT_DIR").unwrap()).join("problems.rs"), out).unwrap();
}
