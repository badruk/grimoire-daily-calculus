#!/bin/sh
# Install the built package into a fresh Grimoire data root and run tests/headless/NAME.qs (default daily) in
# Grimoire's headless runner. Needs a grimoire-scribe checkout (GRIMOIRE_SRC, default
# ../grimoire-scribe) with `make headless` built. Shots go to $CARGO_TARGET_DIR/shots.
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
src=${GRIMOIRE_SRC:-$here/../grimoire-scribe}
out=${CARGO_TARGET_DIR:-$here/target}
script=$here/tests/headless/${1:-daily}.qs
bin=$src/build/host/grimoire-headless
id=io.github.badruk.daily-calculus

[ -x "$bin" ] || { echo "no $bin: run 'make headless' in $src" >&2; exit 2; }
mkdir -p "$out"
out=$(cd "$out" && pwd)
root=$out/headless-root/${1:-daily}
shots=$out/shots/${1:-daily}
rm -rf "$root" "$shots"
dir=$root/packages/widgets/$id
mkdir -p "$dir" "$shots"
cp "$here/package.yaml" "$here/daily-calculus.bin" "$dir/"
sha=$(sha256sum "$here/daily-calculus.bin" | cut -d' ' -f1)
cat > "$root/packages/index.json" <<EOF
{"version": 1, "packages": [
  {"id":"$id","name":"Daily Calculus","version":"0.1.0","author":"Davide Barbieri","description":"","icon":"","path":"packages/widgets/$id/daily-calculus.bin","sha":"$sha","installed_at":1,"source_url":""}
]}
EOF
cd "$src"
GRIMOIRE_LANG=en TZ=UTC GRIMOIRE_ROOT="$root" GRIMOIRE_SCRIPT="$script" GRIMOIRE_SHOTS="$shots" "$bin"
