# European village square — x3d.wgpu on the web

A centuries-old European village square at dusk in winter (X3D 4.0, CC BY 4.0),
rendered in the browser by this repository's Rust renderer compiled to
WebAssembly — the same `x3d-render` the desktop viewer uses, no JavaScript
renderer. WebGPU first, WebGL2 as a fallback.

```sh
web/village/build.sh                              # wasm + page + scene + meshes into web/village/dist
python3 -m http.server -d web/village/dist        # then open http://localhost:8000
```

Needs `rustup target add wasm32-unknown-unknown` and `wasm-bindgen` 0.2.130 on
PATH, like the other web builds. WebGPU needs a secure context (localhost or
HTTPS) and a compatible browser.

## The scene and its meshes

`village.x3d` is the original scene, unmodified apart from `DEF="vp_start"` on its first Viewpoint. It names its buildings, animals and decorations as `<Inline url='"./assets/*.glb"'/>`. An Inline naming a `.glb` loads on every host: the page fetches each mesh from `scenes/` and hands it to the parser (`Viewer.provide_file`) before `load_scene`. Vertex colours (`COLOR_0`) multiply the shape's material; glTF materials, images and animations are not carried over.

`tools/gen_assets.py village.x3d <dir>` writes a placeholder for every Inline (70 files); existing files are kept. Placeholders are normalised to unit size and centred, matching how the scene scales the real meshes. Drop the real `.glb` and `.mp3` files into `dist/scenes/assets/` and reload.

## Controls

Drag to orbit, right-drag or Shift-drag to pan, wheel to zoom. Buttons (or keys
`1`–`8`) jump to the scene's viewpoints. Shadows, ACES/AgX tone mapping and
bloom are live, as in `web/index.html`; the backend (WebGPU/WebGL2) can be
switched without reloading the page's other state. The status panel reports
the adapter, the scene's triangle/route counts, how many mesh files were
handed over and any node the renderer could not draw (`Viewer.losses()`).

## Not verified here

The meshes' own materials/textures (dropped, above), the three mp3s (absent —
sound reports them missing rather than failing), and ParticleSystem snow on
the WebGL2 fallback lane (the page says which backend drew; the mesh-layer
choice shows the same snowfall everywhere).
