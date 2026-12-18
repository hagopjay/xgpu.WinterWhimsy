# xgpu.WinterWhimsy

A centuries-old European village square at dusk in winter, rendered in the browser by a Rust renderer compiled to WebAssembly (WebGPU first, WebGL2 fallback). The scene is plain X3D 4.0 (CC BY 4.0): eight viewpoints, routed walking animals, a flickering chestnut fire, three snow layers and spatial music.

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

The scene `<Inline>`s 73 `./assets/*.glb` meshes and three `.mp3` loops that are **not** in this repository. Placeholder vertex-coloured meshes are generated so the page runs. To use the real ones, drop `village.x3d`, the `.glb` files and the `.mp3` files into `web/village/dist/scenes/` (assets under `assets/`) and reload; `build.sh` never overwrites files already there. GLB materials and textures are not carried over (vertex colours are); a textured export wants converting to X3D.

## Licence

Code: MIT OR Apache-2.0 (as x3d.wgpu). The village scene: CC BY 4.0. The music loops (Pixabay, sonican / cyberwave) are not covered by that licence and are not included.
