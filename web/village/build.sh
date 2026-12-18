#!/usr/bin/env bash
# Build the village-square page: web/village/dist is a static site
# (serve it with any HTTP server, e.g. `python3 -m http.server -d web/village/dist`).
# Needs: rustup target add wasm32-unknown-unknown; wasm-bindgen 0.2.130 on PATH.
#
# village.x3d is the original scene. Placeholder meshes for all 70 Inlines are generated into dist/scenes/assets — files already there
# (your real .glb/.mp3 assets) are kept, so dropping real assets in survives rebuilds.
set -euo pipefail
cd "$(dirname "$0")/../.."
# Panic messages carry source paths: keep the builder's home directory out of the published module.
export RUSTFLAGS="${RUSTFLAGS:-} --remap-path-prefix=$HOME=/build"
cargo build -p x3d-web --target wasm32-unknown-unknown --profile web
out=web/village/dist
rm -rf "$out/pkg"
mkdir -p "$out/pkg" "$out/scenes/assets"
wasm-bindgen --target web --no-typescript --out-dir "$out/pkg" target/wasm32-unknown-unknown/web/x3d_web.wasm
cp web/village/index.html web/sound.mjs "$out/"
cp web/village/village.x3d "$out/scenes/"
python3 web/village/tools/gen_assets.py web/village/village.x3d "$out/scenes/assets"
ls -l "$out/pkg"
