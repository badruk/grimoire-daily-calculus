//! Reads the reduced LaTeX of data/problems.txt into a tree.

#[derive(Debug, Clone, PartialEq)]
pub enum Node {
    /// A run of characters drawn as it is.
    Sym(String),
    /// A relation (`=`, `<`, `→`): spaced, and a line may break before it.
    Rel(String),
    /// A binary operator: spaced unless it is a sign, and a line may break before it.
    Bin(String),
    /// A function name (`sin`), kept off its neighbours.
    Func(String),
    /// Space, in thousandths of the line height.
    Space(i32),
    Int,
    /// Drawn too: Gothic's stand-in for it reads as a п.
    Pi,
    Frac(Vec<Node>, Vec<Node>),
    Sqrt(Vec<Node>, Vec<Node>),
    /// `\left( … \right)`: the delimiters (0 for none) grow with the body.
    Fence(char, Vec<Node>, char),
    Script { base: Box<Node>, sup: Vec<Node>, sub: Vec<Node> },
    /// The second drawn small, above the first.
    Over(Vec<Node>, Vec<Node>),
    /// The first with a brace under it, and the second small under the brace.
    Under(Vec<Node>, Vec<Node>),
    Group(Vec<Node>),
}

struct P<'a> {
    s: &'a [u8],
    src: &'a str,
    i: usize,
}

type R<T> = Result<T, String>;

pub fn parse(src: &str) -> R<Vec<Node>> {
    let mut p = P { s: src.as_bytes(), src, i: 0 };
    let out = p.list(None)?;
    if p.i < p.s.len() {
        return Err(format!("unexpected input at {}: {src}", p.i));
    }
    Ok(out)
}

impl P<'_> {
    fn err<T>(&self, what: &str) -> R<T> {
        Err(format!("{what} at {}: {}", self.i, self.src))
    }

    fn peek(&self) -> Option<u8> {
        self.s.get(self.i).copied()
    }

    fn blanks(&mut self) {
        while self.peek().is_some_and(|c| c == b' ') {
            self.i += 1;
        }
    }

    /// The control word at the cursor, without moving.
    fn word(&self) -> Option<&str> {
        if self.peek() != Some(b'\\') {
            return None;
        }
        let rest = &self.src[self.i + 1..];
        let n = rest.bytes().take_while(u8::is_ascii_alphabetic).count();
        (n > 0).then(|| &rest[..n])
    }

    /// Nodes up to `}` (`Some('}')`), `\right` (`Some('r')`), or the end.
    fn list(&mut self, end: Option<char>) -> R<Vec<Node>> {
        let mut out: Vec<Node> = Vec::new();
        loop {
            self.blanks();
            match (self.peek(), end) {
                (None, None) => return Ok(out),
                (None, _) => return self.err("unclosed group"),
                (Some(b'}'), Some('}')) => {
                    self.i += 1;
                    return Ok(out);
                }
                (Some(b'}'), _) => return self.err("stray }"),
                _ => {}
            }
            if self.word() == Some("right") {
                if end == Some('r') {
                    self.i += 6;
                    return Ok(out);
                }
                return self.err("stray \\right");
            }
            match self.peek() {
                Some(c @ (b'^' | b'_')) => {
                    self.i += 1;
                    let arg = self.arg()?;
                    script(&mut out, c == b'^', arg);
                }
                Some(b'\'') => {
                    self.i += 1;
                    // the apostrophe of the line's own size is as high as a prime
                    match out.last_mut() {
                        Some(Node::Sym(s)) => s.push('\''),
                        _ => out.push(Node::Sym("'".into())),
                    }
                }
                _ => {
                    let n = self.atom()?;
                    out.push(n);
                }
            }
        }
    }

    /// A command's argument: a braced group or one atom.
    fn arg(&mut self) -> R<Vec<Node>> {
        self.blanks();
        if self.peek() == Some(b'{') {
            self.i += 1;
            return self.list(Some('}'));
        }
        // as in TeX, an unbraced number gives one digit: \frac12
        if let Some(d) = self.peek().filter(u8::is_ascii_digit) {
            self.i += 1;
            return Ok(vec![Node::Sym((d as char).into())]);
        }
        Ok(vec![self.atom()?])
    }

    fn delim(&mut self) -> R<char> {
        self.blanks();
        let c = match self.peek() {
            Some(b'\\') => {
                self.i += 1;
                self.peek().unwrap_or(b'?')
            }
            Some(c) => c,
            None => return self.err("missing delimiter"),
        };
        self.i += 1;
        match c {
            b'.' => Ok('\0'),
            b'(' | b')' | b'[' | b']' | b'{' | b'}' | b'|' => Ok(c as char),
            _ => self.err("unknown delimiter"),
        }
    }

    fn atom(&mut self) -> R<Node> {
        let Some(c) = self.src[self.i..].chars().next() else { return self.err("missing argument") };
        if c == '\\' {
            return self.command();
        }
        self.i += c.len_utf8();
        Ok(match c {
            '{' => Node::Group(self.list(Some('}'))?),
            '=' | '<' | '>' | ':' => Node::Rel(c.into()),
            '+' => Node::Bin("+".into()),
            '-' => Node::Bin("−".into()),
            '~' => Node::Space(250),
            '*' => Node::Bin("·".into()),
            '0'..='9' => {
                // digits, a decimal point and thousands commas stay together
                let start = self.i - 1;
                while let Some(d) = self.peek() {
                    let point = d == b'.' && self.s.get(self.i + 1).is_some_and(u8::is_ascii_digit);
                    if !d.is_ascii_digit() && !point {
                        break;
                    }
                    self.i += 1;
                }
                Node::Sym(self.src[start..self.i].into())
            }
            'a'..='z' | 'A'..='Z' | '(' | ')' | '[' | ']' | '|' | ',' | '.' | '/' | '!' | '?' | ';' | '–' => {
                Node::Sym(c.into())
            }
            _ => return self.err("unknown character"),
        })
    }

    fn command(&mut self) -> R<Node> {
        let Some(w) = self.word().map(str::to_string) else {
            let c = self.s.get(self.i + 1).copied().unwrap_or(0);
            self.i += 2;
            return Ok(match c {
                b',' | b';' | b':' => Node::Space(120),
                b' ' => Node::Space(250),
                b'{' | b'}' | b'%' | b'$' => Node::Sym((c as char).into()),
                _ => return self.err("unknown escape"),
            });
        };
        self.i += 1 + w.len();
        let sym = |s: &str| Ok(Node::Sym(s.into()));
        let rel = |s: &str| Ok(Node::Rel(s.into()));
        match w.as_str() {
            "int" => Ok(Node::Int),
            "frac" => Ok(Node::Frac(self.arg()?, self.arg()?)),
            "sqrt" => {
                self.blanks();
                let mut index = Vec::new();
                if self.peek() == Some(b'[') {
                    let Some(n) = self.src[self.i..].find(']') else { return self.err("unclosed index") };
                    index = parse(&self.src[self.i + 1..self.i + n])?;
                    self.i += n + 1;
                }
                Ok(Node::Sqrt(index, self.arg()?))
            }
            "left" => {
                let l = self.delim()?;
                let body = self.list(Some('r'))?;
                Ok(Node::Fence(l, body, self.delim()?))
            }
            "text" => {
                self.blanks();
                if self.peek() != Some(b'{') {
                    return self.err("\\text without a group");
                }
                let mut depth = 0;
                let start = self.i + 1;
                while let Some(c) = self.peek() {
                    self.i += 1;
                    match c {
                        b'{' => depth += 1,
                        b'}' => depth -= 1,
                        _ => {}
                    }
                    if depth == 0 {
                        break;
                    }
                }
                let t = &self.src[start..self.i - 1];
                // maths inside a \text goes back to maths
                let mut out = Vec::new();
                for (k, bit) in t.split('$').enumerate() {
                    if k % 2 == 1 {
                        out.extend(parse(bit)?);
                    } else if !bit.is_empty() {
                        if bit.contains(['\\', '{']) {
                            return self.err("command in \\text");
                        }
                        out.push(Node::Sym(bit.into()));
                    }
                }
                Ok(if out.len() == 1 { out.remove(0) } else { Node::Group(out) })
            }
            "underbrace" => {
                let body = self.arg()?;
                self.blanks();
                let mut label = Vec::new();
                if self.peek() == Some(b'_') {
                    self.i += 1;
                    label = self.arg()?;
                }
                Ok(Node::Under(body, label))
            }
            "stackrel" => {
                let over = self.arg()?;
                Ok(Node::Over(self.arg()?, over))
            }
            "quad" => Ok(Node::Space(800)),
            "sin" | "cos" | "tan" | "sec" | "csc" | "cot" | "log" | "arcsin" | "arccos" | "arctan" | "arcsec"
            | "arccsc" | "lim" => Ok(Node::Func(w)),
            "cdot" => Ok(Node::Bin("·".into())),
            "times" => Ok(Node::Bin("×".into())),
            "pm" => Ok(Node::Bin("±".into())),
            "cup" => Ok(Node::Bin("∪".into())),
            "leq" | "le" => rel("≤"),
            "geq" | "ge" => rel("≥"),
            "neq" => rel("≠"),
            "approx" => rel("≈"),
            "to" => rel("→"),
            "implies" => rel("⇒"),
            "iff" => rel("⇔"),
            "infty" => sym("∞"),
            "pi" => Ok(Node::Pi),
            "theta" => sym("θ"),
            "alpha" => sym("α"),
            "beta" => sym("β"),
            "gamma" => sym("γ"),
            "delta" => sym("δ"),
            _ => self.err("unknown command"),
        }
    }
}

/// Puts a superscript or subscript on the last node.
fn script(out: &mut Vec<Node>, up: bool, arg: Vec<Node>) {
    let base = out.pop().unwrap_or(Node::Group(Vec::new()));
    let (base, mut sup, mut sub) = match base {
        Node::Script { base, sup, sub } => (base, sup, sub),
        n => (Box::new(n), Vec::new(), Vec::new()),
    };
    if up { &mut sup } else { &mut sub }.extend(arg);
    out.push(Node::Script { base, sup, sub });
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sym(s: &str) -> Node {
        Node::Sym(s.into())
    }

    #[test]
    fn scripts_join_one_base() {
        let want = Node::Script { base: Box::new(sym("x")), sup: vec![sym("12")], sub: vec![sym("a")] };
        assert_eq!(parse("x_a^{12}").unwrap(), vec![want]);
        assert_eq!(parse("f'(x)").unwrap()[0], sym("f'"));
    }

    #[test]
    fn unbraced_arguments_take_one_token() {
        assert_eq!(parse(r"\frac ab").unwrap(), vec![Node::Frac(vec![sym("a")], vec![sym("b")])]);
        assert_eq!(parse(r"\frac12").unwrap(), vec![Node::Frac(vec![sym("1")], vec![sym("2")])]);
    }

    #[test]
    fn fences_nest() {
        let n = parse(r"\left(\left[x\right]+1\right.").unwrap();
        assert!(matches!(&n[0], Node::Fence('(', b, '\0') if matches!(b[0], Node::Fence('[', _, ']'))));
    }

    #[test]
    fn errors_not_panics() {
        for bad in ["{x", "x}", r"\frac", r"\left(x", r"\foo", "x^", r"\right)"] {
            assert!(parse(bad).is_err(), "{bad}");
        }
    }
}
