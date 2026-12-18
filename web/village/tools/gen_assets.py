#!/usr/bin/env python3
"""Placeholder meshes for EVERY <Inline> url that village.x3d names (70 .glb files).

village.x3d is the original scene, verbatim. Its meshes are unit-sized and centred on their origin (the scene scales them: a
house by 8.7, an animal by 1.7), so each placeholder here is normalised the same way: bounding box centred, longest side 1
(or a fixed box for the ground-scale pieces). Real files dropped into the output folder are never overwritten (--force to regenerate).

Usage: gen_assets.py <scene.x3d> <output-dir> [--force]
"""
import math, random, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_placeholders as G


def bbox(m):
    return [(min(p[i] for p in m.pos), max(p[i] for p in m.pos)) for i in range(3)]


def normalise(m, uniform=True, size=1.0, ground=False):
    b = bbox(m)
    c = [(lo + hi) / 2 for lo, hi in b]
    ext = [max(hi - lo, 1e-6) for lo, hi in b]
    s = [size / (max(ext) if uniform else e) for e in ext]
    m.pos = [tuple((p[i] - c[i]) * s[i] for i in range(3)) for p in m.pos]
    return m


def mk(fn, **kw):
    return lambda: normalise(fn(), **kw)


def limb(side):
    def f():
        m = G.Mesh()
        G.box(m, (0, 0, 0), (0.14, 0.5, 0.14), (0.36, 0.2, 0.2))
        G.octa(m, (0, -0.3, 0), (0.1, 0.1, 0.1), (0.88, 0.85, 0.78))
        return m
    return f


def slab(w, h, d, color):
    def f():
        m = G.Mesh(); G.box(m, (0, 0, 0), (w, h, d), color); return m
    return f


def flakes(seed, count, r, spread=40, height=9):
    def f():
        m = G.Mesh(); rnd = random.Random(seed)
        for _ in range(count):
            G.octa(m, (rnd.uniform(-spread, spread), rnd.uniform(0, height), rnd.uniform(-spread, spread)), (r, r * 0.6, r), (0.93, 0.96, 1.0))
        return m
    return f


def glow_deer():
    m = G.ANIMALS["deer"]()
    G.octa(m, (0, 1.0, 0.62), (0.11, 0.11, 0.11), (1.0, 0.15, 0.1))  # the big round glowing nose
    return m


def window_box():
    m = G.Mesh()
    G.box(m, (0, 0, 0), (1, 0.8, 0.5), (0.25, 0.17, 0.12))
    G.box(m, (0, 0, 0.2), (0.86, 0.66, 0.14), (1.0, 0.78, 0.42))
    return m


def porch():
    m = G.Mesh(); wood = (0.45, 0.32, 0.2)
    G.box(m, (0, -0.45, 0), (1, 0.1, 1), wood)
    G.box(m, (0, 0.45, 0), (1, 0.1, 1), (0.9, 0.93, 1.0))
    return m


def sign():
    m = G.Mesh(); G.box(m, (0, -0.4, 0), (0.08, 0.7, 0.08), (0.4, 0.28, 0.18)); G.box(m, (0, 0.2, 0), (0.9, 0.5, 0.08), (0.55, 0.4, 0.26)); return m


def post():
    m = G.Mesh(); G.box(m, (0, 0, 0), (0.12, 1, 0.12), (0.45, 0.32, 0.2)); return m


def pine():
    m = G.Mesh()
    for i in range(5):
        G.cone(m, (i * 0.18 - 0.36, 0, 0), 0.12, 0.5, (0.05, 0.3, 0.15), seg=5)
    G.box(m, (0, 0, 0), (1, 0.03, 0.03), (0.3, 0.2, 0.12)); return m


def hook():
    m = G.Mesh(); G.box(m, (0, 0.2, 0), (0.12, 0.6, 0.12), (0.2, 0.2, 0.22)); G.box(m, (0.15, -0.15, 0), (0.4, 0.12, 0.12), (0.2, 0.2, 0.22)); return m


def pan():
    m = G.Mesh(); G.cylinder(m, (0, 0, 0), 0.5, 0.12, (0.15, 0.15, 0.17), seg=12); return m


def nut():
    m = G.Mesh(); G.octa(m, (0, 0, 0), (0.5, 0.4, 0.5), (0.45, 0.25, 0.1)); return m


def cone_paper():
    m = G.Mesh(); G.cone(m, (0, -0.5, 0), 0.35, 1.0, (0.9, 0.85, 0.7), seg=8, flip=False); return m


def table():
    m = G.Mesh(); w = (0.5, 0.36, 0.22)
    G.box(m, (0, 0.4, 0), (1, 0.1, 0.8), w)
    for sx in (-1, 1):
        for sz in (-1, 1):
            G.box(m, (0.42 * sx, 0, 0.32 * sz), (0.1, 0.8, 0.1), w)
    return m


def harness():
    m = G.Mesh(); G.box(m, (0, 0, 0), (1, 0.08, 0.08), (0.45, 0.14, 0.12)); G.octa(m, (0.2, -0.15, 0), (0.09, 0.09, 0.09), (0.9, 0.7, 0.2)); return m


def bow():
    m = G.Mesh(); r = (0.78, 0.08, 0.1)
    G.octa(m, (-0.28, 0, 0), (0.3, 0.2, 0.1), r); G.octa(m, (0.28, 0, 0), (0.3, 0.2, 0.1), r); G.octa(m, (0, 0, 0), (0.12, 0.12, 0.12), G.shade(r, 0.8)); return m


# name fragment (first match wins) -> builder
RULES = [
    ("ram_orchestra_conductor_wearing_loo_7a7d84a1.body", mk(G.ram)),
    ("ram_orchestra_conductor", limb(0)),
    ("reindeer_with_a_big_round_glowing", mk(glow_deer)),
    ("anthropomorphic_reindeer", mk(G.ANIMALS["deer"])),
    ("anthropomorphic_fox", mk(G.ANIMALS["fox"])),
    ("anthropomorphic_rabbit", mk(G.ANIMALS["rabbit"])),
    ("anthropomorphic_badger", mk(lambda: G.animal((0.38, 0.38, 0.4), (0.92, 0.92, 0.9), ears="round", tail="none"))),
    ("anthropomorphic_hedgehog", mk(lambda: G.animal((0.5, 0.38, 0.28), (0.9, 0.8, 0.65), ears="round", tail="none"))),
    ("anthropomorphic_otter", mk(lambda: G.animal((0.45, 0.3, 0.18), (0.8, 0.7, 0.55), ears="round", tail="cone"))),
    ("anthropomorphic_squirrel", mk(lambda: G.animal((0.7, 0.36, 0.16), (0.95, 0.9, 0.8), ears="cone", tail="bushy"))),
    ("anthropomorphic_bear", mk(G.ANIMALS["bear"])),
    ("anthropomorphic_mouse", mk(lambda: G.animal((0.62, 0.6, 0.62), (0.95, 0.92, 0.9), ears="round", tail="cone"))),
    ("anthropomorphic_owl", mk(G.ANIMALS["owl"])),
    ("anthropomorphic_sheep", mk(lambda: G.animal((0.93, 0.92, 0.88), (0.96, 0.95, 0.92), ears="floppy", tail="ball"))),
    ("anthropomorphic_lamb", mk(lambda: G.animal((0.95, 0.94, 0.9), (0.97, 0.96, 0.94), ears="floppy", tail="ball"))),
    ("anthropomorphic_raccoon", mk(lambda: G.animal((0.45, 0.45, 0.48), (0.8, 0.8, 0.8), ears="round", tail="bushy"))),
    ("half_timbered_building", mk(G.house)),
    ("saloon_building", mk(G.saloon)),
    ("town_clock_tower", mk(G.clock_tower)),
    ("wooden_market_stall", mk(G.market_stall)),
    ("roasted_chestnut_stand", mk(G.chestnut_stand)),
    ("christmas_tree", mk(G.christmas_tree)),
    ("thick_round_evergreen_wreath", mk(G.wreath)),
    ("evergreen_garland", mk(G.garland, uniform=False)),
    ("big_puffy_red_velvet_bow", mk(bow)),
    ("shallow_diorama_box", mk(window_box, uniform=False)),
    ("cobblestone_street", slab(26, 0.04, 30, (0.46, 0.45, 0.5))),
    ("falling_snow_1", flakes(101, 700, 0.05)),
    ("falling_snow_2", flakes(202, 480, 0.07)),
    ("falling_snow_3", flakes(303, 320, 0.1)),
    ("snow_on_the_ground", G.snow_ground),
    ("front_porch", mk(porch, uniform=False)),
    ("porch_roof", mk(lambda: slab(1, 0.08, 1, (0.88, 0.9, 0.96))(), uniform=False)),
    ("porch_post", mk(post, uniform=False)),
    ("santa_asleep", mk(G.santa_on_bench)),
    ("sleigh", mk(G.sleigh)),
    ("harness", mk(harness)),
    ("lantern", mk(G.lantern)),
    ("ornament", mk(G.ornament)),
    ("small_wooden_table", mk(table)),
    ("roasting_pan", mk(pan)),
    ("roasted_nut", mk(nut)),
    ("paper_cone", mk(cone_paper)),
    ("pine_bough", mk(pine, uniform=False)),
    ("hook", mk(hook)),
    ("handwritten_sign", mk(sign)),
    ("wooden_sign", mk(sign)),
    ("sign", mk(sign)),
]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    if len(args) != 2:
        print(__doc__, file=sys.stderr); return 2
    xml = Path(args[0]).read_text(encoding="utf8")
    out = Path(args[1]); out.mkdir(parents=True, exist_ok=True)
    urls = sorted(set(re.findall(r"""<Inline[^>]*\burl=['"]+\s*([^'"]+?\.glb)""", xml)))
    miss = []
    for u in urls:
        name = u.split("/")[-1]
        path = out / name
        if path.exists() and not force:
            print("kept     ", name); continue
        stem = name[:-4]
        fn = next((f for k, f in RULES if k in stem), None)
        if fn is None:
            miss.append(name); continue
        G.write_glb(path, fn()); print("wrote    ", name)
    if miss:
        print("no placeholder rule for:", *miss, sep="\n  "); return 1
    print(f"{len(urls)} meshes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
