#!/usr/bin/env python3
"""Keep package.yaml's artifact.sha256/size in step with daily-calculus.bin.

Default: rewrite those two lines. --check: exit 1 if they do not match.
"""
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "package.yaml"
BIN = ROOT / "daily-calculus.bin"


def main() -> int:
    check = "--check" in sys.argv[1:]
    if not BIN.is_file():
        print(f"missing {BIN.name}", file=sys.stderr)
        return 1
    data = BIN.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    size = len(data)
    lines = MANIFEST.read_text(encoding="utf-8").split("\n")
    in_artifact = False
    out = []
    for line in lines:
        if re.match(r"^\S", line):
            in_artifact = line.startswith("artifact:")
        elif in_artifact:
            if re.match(r"^\s+sha256:", line):
                line = f"  sha256: {digest}"
            elif re.match(r"^\s+size:", line):
                line = f"  size: {size}"
        out.append(line)
    new = "\n".join(out)
    old = MANIFEST.read_text(encoding="utf-8")
    if check:
        if new != old:
            print("package.yaml does not match daily-calculus.bin", file=sys.stderr)
            return 1
        return 0
    MANIFEST.write_text(new, encoding="utf-8")
    print(f"sha256 {digest}\nsize {size}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
