#!/bin/sh
# Manual build helper for lmi. Requires: Rust 1.100 + Android NDK r29 + cargo-ndk,
# and a copy of the lmi base image (skyward-lmi-0.6.2.img from Releases).
set -e
BASE=${1:-skyward-lmi-0.6.2.img}
SRC=${2:-skyward}
OUT=${3:-skyward-lmi-latest.img}

[ -f "$BASE" ] || { echo "missing base image: $BASE"; exit 1; }
[ -d "$SRC" ] || { echo "missing Skyward source: $SRC"; exit 1; }
[ -x "$SRC/target/aarch64-linux-android/release/skyward" ] || { echo "build Skyward first (cargo ndk ...)"; exit 1; }

python3 scripts/repack.py "$BASE" "$SRC/target/aarch64-linux-android/release/skyward" "$OUT" devices/lmi.toml
sha256sum "$OUT"
