#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
[ "$#" -eq 1 ] || { echo "Usage: $0 OUTPUT_BINARY" >&2; exit 2; }
case "$1" in /*) output=$1 ;; *) output=$PWD/$1 ;; esac

tmp=$(mktemp -d)
trap 'rm -r "$tmp"' EXIT
git clone --depth 1 --branch v0.1.14 https://github.com/pbs05/an758x-stock2ubi.git "$tmp/source"
cd "$tmp/source"
[ "$(git rev-parse HEAD)" = 4fd1244f3b3f45c707e0517e278c3c1aa7c101ca ]
git apply "$here/stock2ubi.patch"
cargo test --locked --lib
cargo build --locked --release --target aarch64-unknown-linux-musl
cp "${CARGO_TARGET_DIR:-target}/aarch64-unknown-linux-musl/release/an758x-stock2ubi" "$output"
