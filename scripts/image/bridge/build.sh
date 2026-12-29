#!/bin/bash
# The bridge that shows the windows of X11 programs, and so of all Windows programs, on the desktop: xwayland-satellite with
# satellite.patch (what that is for: README.md beside this file).
#   build.sh OUT [FOLDER TO WORK IN]
# Runs as root in Debian with Rust; scripts/image/build.sh starts it in a container. Takes some minutes. The program runs with the
# libraries that lie beside it in every container of the system.
set -euo pipefail
VERSION=0.8.3
SOURCE=https://github.com/Supreeeme/xwayland-satellite/archive/refs/tags/v$VERSION.tar.gz
SUM=8b32873d7d740143ce9efa3cfb43c17d0176b89d2e8ffaa497db709f154fc478
HERE=$(cd "$(dirname "$0")" && pwd) OUT=$(realpath -m "$1") WORK=${2:-$(mktemp -d)}
ROOT=/run/pc-x11

export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q --no-install-recommends ca-certificates curl patch patchelf binutils pkg-config python3 clang libclang-dev \
    libxcb1-dev libxcb-cursor-dev

cd "$WORK"
curl -fsSL -o source.tar.gz "$SOURCE"
echo "$SUM  source.tar.gz" | sha256sum -c
rm -rf source && mkdir source
tar -C source --strip-components=1 -xzf source.tar.gz
patch -d source -p1 <"$HERE/satellite.patch"
cd source
# Its own tests, which need no screen.
export VERGEN_GIT_DESCRIBE=v$VERSION-barq
cargo test --locked --lib >../tests.log 2>&1 || { grep -v DEBUG ../tests.log | tail -40; exit 1; }
grep '^test result' ../tests.log
cargo build --release --locked
cp target/release/xwayland-satellite "$OUT.part"
strip "$OUT.part"
patchelf --set-interpreter "$ROOT/lib/ld-linux-x86-64.so.2" --set-rpath "$ROOT/lib" "$OUT.part"
chmod 755 "$OUT.part"
mv "$OUT.part" "$OUT"
ls -la "$OUT"
