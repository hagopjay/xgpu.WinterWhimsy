# xgpu.WinterWhimsy

A centuries-old European village square at dusk in winter, rendered in the browser by a Rust renderer compiled to WebAssembly (WebGPU first, WebGL2 fallback). `web/village/village.x3d` is the **original scene, verbatim** (X3D 4.0, CC BY 4.0): 172 Transforms, 124 ROUTEs (the walking crowd, the conductor ram's arm joints, the chestnut fire and steam), 35 PositionInterpolators, 3 snow ParticleSystems plus a mesh-layer fallback on a `FallingSnow` Switch, 3 spatial Sound nodes, Fog, 7 lights and 8 viewpoints.

![Village with placeholder meshes](docs/village-placeholders.png)

```sh
rustup target add wasm32-unknown-unknown
cargo install wasm-bindgen-cli --version 0.2.130 --locked
web/village/build.sh
python3 -m http.server -d web/village/dist      # open http://localhost:8000
```

WebGPU needs a secure context (localhost or HTTPS). Pushing to `main` builds and deploys the page to GitHub Pages (`.github/workflows/pages.yml`; enable Pages with source "GitHub Actions").

## What is in here

| Path | What |
|---|---|
| `web/village/` | the page, the scene (`village.x3d`), the generators (`tools/gen_village.py`, `tools/gen_placeholders.py`) and `build.sh` |
| `crates/x3d-web` | the wasm entry point (`Viewer`) |
| `crates/x3d-render`, `x3d-scene`, `x3d-physics` | the renderer, the X3D parser and scene graph, physics, taken from [x3d.wgpu](https://github.com/hagopjay/x3d.wgpu) |

## Real meshes and music

The scene `<Inline>`s 70 distinct `./assets/*.glb` meshes (90 references) and three `.mp3` loops that are **not** in this repository. `web/village/tools/gen_assets.py` reads the scene, and writes a unit-sized vertex-coloured placeholder for every one of them (animals, the ram and its 16 arm segments, buildings, props, the three snow layers), so the page runs and every node and route is live. To use the real ones, put the `.glb` files and `.mp3` files into `web/village/dist/scenes/assets/` and reload; `build.sh` never overwrites files already there. GLB materials and textures are not carried over (vertex colours are); a textured export wants converting to X3D.

Checked with the native viewer: `x3d-view info` loads all 131 shapes, 124 routes, 8 viewpoints and 90 inlines; the only approximation reported is the three `VolumeEmitter`s past 8192 particles. The first viewpoint was given `DEF="vp_start"` so the page's viewpoint buttons can address it; nothing else in the scene was changed. The earlier reconstruction generator lives in `web/village/tools/legacy/`.

## Licence

Code: MIT OR Apache-2.0 (as x3d.wgpu). The village scene: CC BY 4.0. The music loops (Pixabay, sonican / cyberwave) are not covered by that licence and are not included.
