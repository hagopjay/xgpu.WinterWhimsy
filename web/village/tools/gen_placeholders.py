#!/usr/bin/env python3
"""Placeholder .glb meshes for the village demo (web/village).

Writes one low-poly, vertex-coloured GLB per asset the scene names, so the page
runs before the real meshes exist. Files that already exist are kept (pass
--force to regenerate): drop the real .glb files over these names and rebuilds
will not overwrite them.

Every part is a box, prism, cone, cylinder or octahedron with flat shading and
a COLOR_0 colour; faces are auto-oriented away from their part's centre, so
winding is right by construction. Standard library only.

Usage: gen_placeholders.py <output-dir> [--force]
"""

import json
import math
import random
import struct
import sys
from pathlib import Path


class Mesh:
    def __init__(self):
        self.pos = []
        self.nor = []
        self.col = []
        self.idx = []

    def face(self, pts, color, center):
        a, b, c = pts[0], pts[1], pts[2]
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        cz = sum(p[2] for p in pts) / len(pts)
        if nx * (cx - center[0]) + ny * (cy - center[1]) + nz * (cz - center[2]) < 0:
            pts = pts[::-1]
            nx, ny, nz = -nx, -ny, -nz
        length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        n = (nx / length, ny / length, nz / length)
        base = len(self.pos)
        for p in pts:
            self.pos.append(p)
            self.nor.append(n)
            self.col.append(color)
        if len(pts) == 3:
            self.idx += [base, base + 1, base + 2]
        else:
            self.idx += [base, base + 1, base + 2, base, base + 2, base + 3]


def box(m, c, size, color):
    x, y, z = c
    w, h, d = size[0] / 2, size[1] / 2, size[2] / 2
    q = [
        [(-w, -h, -d), (w, -h, -d), (w, h, -d), (-w, h, -d)],
        [(-w, -h, d), (w, -h, d), (w, h, d), (-w, h, d)],
        [(-w, -h, -d), (-w, -h, d), (-w, h, d), (-w, h, -d)],
        [(w, -h, -d), (w, -h, d), (w, h, d), (w, h, -d)],
        [(-w, -h, -d), (w, -h, -d), (w, -h, d), (-w, -h, d)],
        [(-w, h, -d), (w, h, -d), (w, h, d), (-w, h, d)],
    ]
    for quad in q:
        m.face([(x + px, y + py, z + pz) for px, py, pz in quad], color, c)


def prism(m, c, w, d, y0, y1, color):
    """Gabled roof: ridge along X, eaves at y0, ridge at y1 (c is the plan centre)."""
    cx, _, cz = c
    hw, hd = w / 2, d / 2
    ctr = (cx, (y0 + y1) / 2, cz)

    def P(x, y, z):
        return (cx + x, y, cz + z)

    m.face([P(-hw, y0, hd), P(hw, y0, hd), P(hw, y1, 0), P(-hw, y1, 0)], color, ctr)
    m.face([P(-hw, y0, -hd), P(hw, y0, -hd), P(hw, y1, 0), P(-hw, y1, 0)], color, ctr)
    m.face([P(-hw, y0, -hd), P(-hw, y0, hd), P(-hw, y1, 0)], color, ctr)
    m.face([P(hw, y0, -hd), P(hw, y0, hd), P(hw, y1, 0)], color, ctr)


def cone(m, c_base, r, h, color, seg=8, rot=0.0, flip=False):
    cx, y0, cz = c_base
    apex = (cx, y0 - h if flip else y0 + h, cz)
    ctr = (cx, y0 + h * 0.35 if not flip else y0 - h * 0.35, cz)
    ring = [
        (cx + r * math.cos(rot + 2 * math.pi * i / seg), y0, cz + r * math.sin(rot + 2 * math.pi * i / seg))
        for i in range(seg)
    ]
    for i in range(seg):
        m.face([ring[i], ring[(i + 1) % seg], apex], color, ctr)


def cylinder(m, c, r, h, color, seg=10, axis="y", caps=True):
    cx, cy, cz = c

    def T(p):
        dx, dy, dz = p[0] - cx, p[1] - cy, p[2] - cz
        if axis == "z":
            dx, dy, dz = dx, dz, dy
        elif axis == "x":
            dx, dy, dz = dy, dz, dx
        return (cx + dx, cy + dy, cz + dz)

    top = [(cx + r * math.cos(2 * math.pi * i / seg), cy + h / 2, cz + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    bot = [(p[0], cy - h / 2, p[2]) for p in top]
    for i in range(seg):
        j = (i + 1) % seg
        m.face([T(bot[i]), T(bot[j]), T(top[j]), T(top[i])], color, c)
    if caps:
        tc = T((cx, cy + h / 2, cz))
        bc = T((cx, cy - h / 2, cz))
        for i in range(seg):
            j = (i + 1) % seg
            m.face([tc, T(top[i]), T(top[j])], color, c)
            m.face([bc, T(bot[j]), T(bot[i])], color, c)


def octa(m, c, radii, color):
    cx, cy, cz = c
    rx, ry, rz = radii
    T = (cx, cy + ry, cz)
    B = (cx, cy - ry, cz)
    PX, NX = (cx + rx, cy, cz), (cx - rx, cy, cz)
    PZ, NZ = (cx, cy, cz + rz), (cx, cy, cz - rz)
    for f in [(T, PX, PZ), (T, PZ, NX), (T, NX, NZ), (T, NZ, PX), (B, PZ, PX), (B, NX, PZ), (B, NZ, NX), (B, PX, NZ)]:
        m.face(list(f), color, c)


def shade(color, k):
    return tuple(max(0.0, min(1.2, v * k)) for v in color)


# ---------------------------------------------------------------- animals

def animal(body, belly, ears="cone", tail="cone", antlers=False, beard=False):
    """A standing critter ~1.5 m tall, facing +Z, feet at y=0."""
    m = Mesh()
    dark = shade(body, 0.72)
    # legs and feet
    for sx in (-1, 1):
        box(m, (0.16 * sx, 0.26, 0), (0.17, 0.52, 0.2), dark)
        box(m, (0.16 * sx, 0.045, 0.06), (0.2, 0.09, 0.3), dark)
    # body and belly
    octa(m, (0, 0.82, 0), (0.35, 0.5, 0.31), body)
    octa(m, (0, 0.76, 0.11), (0.25, 0.38, 0.23), belly)
    # arms
    for sx in (-1, 1):
        octa(m, (0.38 * sx, 0.92, 0.04), (0.09, 0.3, 0.11), body)
    # head, muzzle, nose
    octa(m, (0, 1.38, 0.02), (0.27, 0.28, 0.26), body)
    box(m, (0, 1.3, 0.25), (0.2, 0.16, 0.18), belly)
    box(m, (0, 1.33, 0.35), (0.08, 0.06, 0.05), (0.12, 0.1, 0.1))
    if ears == "cone":
        for sx in (-1, 1):
            cone(m, (0.16 * sx, 1.58, 0), 0.1, 0.24, dark, seg=5)
    elif ears == "round":
        for sx in (-1, 1):
            octa(m, (0.24 * sx, 1.58, 0), (0.1, 0.1, 0.06), dark)
    elif ears == "long":
        for sx in (-1, 1):
            cone(m, (0.13 * sx, 1.6, -0.02), 0.07, 0.42, body, seg=5)
    elif ears == "floppy":
        for sx in (-1, 1):
            octa(m, (0.28 * sx, 1.42, 0.02), (0.08, 0.2, 0.12), dark)
    if antlers:
        for sx in (-1, 1):
            cone(m, (0.14 * sx, 1.6, -0.04), 0.04, 0.34, (0.75, 0.68, 0.55), seg=5)
    if beard:
        cone(m, (0, 1.24, 0.3), 0.07, 0.18, belly, seg=5, flip=True)
    if tail == "cone":
        octa(m, (0, 0.88, -0.38), (0.1, 0.12, 0.28), body)
    elif tail == "bushy":
        octa(m, (0, 0.9, -0.44), (0.15, 0.17, 0.4), body)
        octa(m, (0, 0.92, -0.78), (0.11, 0.12, 0.16), belly)
    elif tail == "ball":
        octa(m, (0, 0.98, -0.34), (0.11, 0.11, 0.11), belly)
    elif tail == "up":
        octa(m, (0, 1.12, -0.3), (0.055, 0.34, 0.055), dark)
    return m


def owl():
    m = Mesh()
    body = (0.48, 0.34, 0.2)
    belly = (0.88, 0.74, 0.52)
    octa(m, (0, 0.72, 0), (0.4, 0.56, 0.36), body)
    octa(m, (0, 0.66, 0.14), (0.29, 0.42, 0.26), belly)
    octa(m, (0, 1.3, 0.06), (0.34, 0.3, 0.3), body)  # head merged into the plump body
    for sx in (-1, 1):
        box(m, (0.12 * sx, 1.34, 0.3), (0.13, 0.13, 0.05), (0.95, 0.93, 0.85))  # eye discs
        box(m, (0.12 * sx, 1.34, 0.33), (0.055, 0.055, 0.03), (0.1, 0.09, 0.08))
        octa(m, (0.42 * sx, 0.82, 0), (0.11, 0.36, 0.24), shade(body, 0.8))  # wings
        cone(m, (0.2 * sx, 1.52, 0.02), 0.07, 0.14, shade(body, 0.85), seg=4)  # ear tufts
    octa(m, (0, 1.18, 0.34), (0.06, 0.05, 0.09), (0.9, 0.55, 0.15))  # beak
    return m


def ram():
    m = Mesh()
    wool = (0.88, 0.85, 0.78)
    dark = (0.36, 0.29, 0.23)
    for sx in (-1, 1):
        for sz in (-1, 1):
            box(m, (0.2 * sx, 0.22, 0.22 * sz), (0.13, 0.44, 0.15), dark)
    octa(m, (0, 0.82, 0), (0.42, 0.48, 0.4), wool)
    octa(m, (0, 1.2, 0.05), (0.3, 0.26, 0.27), wool)  # woolly topknot
    box(m, (0, 1.08, 0.4), (0.27, 0.34, 0.3), dark)  # head
    box(m, (0, 0.98, 0.58), (0.18, 0.16, 0.12), shade(dark, 1.25))
    for sx in (-1, 1):
        cone(m, (0.2 * sx, 1.22, 0.34), 0.07, 0.3, (0.72, 0.66, 0.55), seg=6)  # horns
        octa(m, (0.3 * sx, 1.08, 0.36), (0.09, 0.06, 0.12), dark)  # ears
    octa(m, (0, 0.95, -0.42), (0.12, 0.12, 0.12), wool)  # tail
    return m


# ---------------------------------------------------------------- buildings

def house():
    m = Mesh()
    cream = (0.88, 0.8, 0.68)
    timber = (0.3, 0.2, 0.12)
    warm = (1.0, 0.78, 0.42)
    box(m, (0, 1.6, 0), (8, 3.2, 6), cream)
    prism(m, (0, 0, 0), 8.8, 6.8, 3.2, 5.3, (0.48, 0.24, 0.18))
    fz = 3.03
    for x in (-3.2, 0.0, 3.2):
        box(m, (x, 1.6, fz), (0.2, 3.2, 0.08), timber)
    for y in (0.35, 1.75, 3.05):
        box(m, (0, y, fz), (8, 0.2, 0.08), timber)
    box(m, (0, 1.0, fz + 0.02), (0.95, 2.0, 0.1), timber)  # door
    box(m, (0, 0.09, fz + 0.3), (1.3, 0.18, 0.6), (0.5, 0.48, 0.45))  # step
    for sx in (-1, 1):
        box(m, (2.1 * sx, 2.15, fz + 0.01), (0.9, 1.05, 0.09), warm)
        box(m, (2.1 * sx, 2.15, fz + 0.06), (0.08, 1.05, 0.04), timber)
        box(m, (2.1 * sx, 2.15, fz + 0.06), (0.9, 0.08, 0.04), timber)
    return m


def clock_tower():
    m = Mesh()
    stone = (0.58, 0.55, 0.5)
    cream = (0.95, 0.9, 0.75)
    box(m, (0, 3.5, 0), (3.4, 7, 3.4), stone)
    box(m, (0, 8.9, 0), (3.9, 2.4, 3.9), cream)
    for sx, sz, w, d in [(0, 1.98, 1.7, 0.12), (0, -1.98, 1.7, 0.12), (1.98, 0, 0.12, 1.7), (-1.98, 0, 0.12, 1.7)]:
        box(m, (sx, 9.1, sz), (w, 1.7, d), (0.92, 0.9, 0.82))  # clock faces
    cone(m, (0, 10.1, 0), 2.9, 4.2, (0.26, 0.3, 0.42), seg=4, rot=math.pi / 4)
    box(m, (0, 1.15, 1.73), (1.1, 2.3, 0.1), (0.3, 0.2, 0.12))  # door
    for sx in (-1, 1):
        box(m, (1.73, 4.6, 0.9 * sx), (0.1, 1.1, 0.85), (1.0, 0.78, 0.42))
    return m


def market_stall():
    m = Mesh()
    wood = (0.52, 0.36, 0.22)
    for sx in (-1, 1):
        for sz in (-1, 1):
            box(m, (1.7 * sx, 1.3, 0.85 * sz), (0.14, 2.6, 0.14), wood)
    box(m, (0, 0.5, 0), (3.6, 1.0, 1.8), wood)  # counter
    prism(m, (0, 0, 0), 4.2, 2.6, 2.6, 3.4, (0.62, 0.27, 0.22))
    for i, c in enumerate([(0.9, 0.55, 0.2), (0.4, 0.65, 0.3), (0.6, 0.35, 0.55)]):
        box(m, (-1.1 + 1.1 * i, 1.2, 0.25), (0.62, 0.4, 0.62), c)
        octa(m, (-1.1 + 1.1 * i, 1.52, 0.25), (0.24, 0.16, 0.24), shade(c, 1.2))
    box(m, (2.2, 0.35, 0.6), (0.7, 0.7, 0.7), shade(wood, 0.85))
    return m


def chestnut_stand():
    m = Mesh()
    wood = (0.5, 0.34, 0.2)
    box(m, (0, 0.55, 0), (2.4, 1.1, 1.3), wood)
    box(m, (0, 1.14, 0), (2.55, 0.1, 1.45), shade(wood, 1.2))
    cylinder(m, (-0.45, 1.45, 0), 0.44, 0.55, (0.28, 0.27, 0.3), seg=12)  # roasting drum
    cone(m, (0.75, 1.2, -0.3), 0.3, 0.5, shade(wood, 0.9), seg=8)  # hood
    box(m, (0.9, 0.95, 0.45), (0.5, 0.4, 0.4), shade(wood, 1.15))  # chestnut crate
    octa(m, (0.9, 1.22, 0.45), (0.2, 0.1, 0.2), (0.45, 0.28, 0.16))
    for sx in (-1, 1):
        cylinder(m, (1.32 * sx, 0.38, 0), 0.38, 0.1, (0.25, 0.18, 0.12), seg=12, axis="x")
    return m


def saloon():
    m = Mesh()
    wood = (0.52, 0.36, 0.22)
    warm = (1.0, 0.78, 0.42)
    box(m, (0, 2.25, 0), (10, 4.5, 7), wood)
    prism(m, (0, 0, 0), 10.6, 7.6, 4.5, 6.1, (0.38, 0.24, 0.16))
    for sx in (-1, 1):
        box(m, (2.6 * sx, 1.5, 3.53), (1.2, 1.4, 0.1), warm)  # windows
    box(m, (0, 1.25, 3.53), (1.3, 2.5, 0.1), (0.3, 0.2, 0.12))  # door
    # porch: deck, posts, roof slab and sign board on the +Z front
    box(m, (0, 0.14, 4.6), (9.6, 0.28, 2.3), shade(wood, 0.85))
    for x in (-4.4, -2.2, 0.0, 2.2, 4.4):
        box(m, (x, 1.65, 5.55), (0.16, 2.8, 0.16), wood)
    box(m, (0, 3.15, 4.7), (10, 0.18, 2.7), shade(wood, 0.9))
    box(m, (0, 2.72, 5.82), (3.6, 0.75, 0.12), (0.78, 0.64, 0.42))
    return m


def santa_on_bench():
    m = Mesh()
    wood = (0.5, 0.36, 0.24)
    box(m, (0, 0.5, 0), (2.4, 0.12, 0.6), wood)  # bench seat
    for sx in (-1, 1):
        box(m, (1.0 * sx, 0.25, 0), (0.14, 0.5, 0.55), shade(wood, 0.85))
    red = (0.72, 0.16, 0.16)
    octa(m, (-0.15, 0.82, 0), (0.88, 0.3, 0.32), red)  # asleep, lying along X
    octa(m, (0.88, 0.84, 0), (0.23, 0.21, 0.21), (0.9, 0.7, 0.55))  # head
    octa(m, (1.02, 0.72, 0), (0.14, 0.16, 0.16), (0.95, 0.94, 0.9))  # beard
    cylinder(m, (0.88, 0.98, 0), 0.2, 0.07, (0.95, 0.94, 0.9), seg=10)  # hat brim
    cone(m, (0.88, 1.0, 0), 0.17, 0.3, red, seg=8)
    for sz in (-1, 1):
        box(m, (-1.12, 0.78, 0.13 * sz), (0.22, 0.14, 0.13), (0.16, 0.12, 0.1))  # boots
    return m


def christmas_tree():
    m = Mesh()
    cylinder(m, (0, 0.45, 0), 0.22, 0.9, (0.4, 0.27, 0.16), seg=8)
    green = (0.1, 0.34, 0.17)
    for y, r, h in [(0.7, 2.5, 2.8), (2.7, 1.9, 2.5), (4.6, 1.3, 2.3), (6.3, 0.8, 2.1)]:
        cone(m, (0, y, 0), r, h, shade(green, 1.0 + 0.06 * y), seg=10)
    rnd = random.Random(23)
    cols = [(0.85, 0.15, 0.15), (0.95, 0.7, 0.25), (0.3, 0.5, 0.9), (0.9, 0.5, 0.75)]
    for i in range(26):
        t = i / 25
        ang = t * 9.0 + rnd.uniform(-0.2, 0.2)
        y = 1.3 + 6.4 * t
        r = 2.55 * (1 - t) + 0.55 * t
        octa(m, (r * math.cos(ang), y, r * math.sin(ang)), (0.1, 0.1, 0.1), cols[i % 4])
    return m


def ring(m, center, radius, count, bead, bead_r, tilt="xz"):
    cx, cy, cz = center
    for i in range(count):
        a = 2 * math.pi * i / count
        if tilt == "xz":
            p = (cx + radius * math.cos(a), cy, cz + radius * math.sin(a))
        else:
            p = (cx + radius * math.cos(a), cy + radius * math.sin(a), cz)
        octa(m, p, (bead_r, bead_r, bead_r), bead)


def garland():
    m = Mesh()
    ring(m, (0, 0, 0), 1.15, 16, (0.12, 0.36, 0.18), 0.17, "xz")
    for i in range(0, 16, 4):
        a = 2 * math.pi * i / 16
        octa(m, (1.15 * math.cos(a), 0.16, 1.15 * math.sin(a)), (0.1, 0.1, 0.1), (0.85, 0.15, 0.15))
    return m


def wreath():
    m = Mesh()
    ring(m, (0, 0, 0), 0.5, 12, (0.12, 0.36, 0.18), 0.14, "xy")
    octa(m, (0, -0.58, 0.05), (0.16, 0.12, 0.08), (0.8, 0.15, 0.15))  # bow
    return m


def lantern():
    m = Mesh()
    dark = (0.16, 0.16, 0.18)
    box(m, (0, 0.03, 0), (0.27, 0.06, 0.27), dark)
    box(m, (0, 0.22, 0), (0.24, 0.32, 0.24), (1.0, 0.74, 0.34))
    cone(m, (0, 0.38, 0), 0.25, 0.2, dark, seg=4, rot=math.pi / 4)
    return m


def ornament():
    m = Mesh()
    octa(m, (0, 0, 0), (0.14, 0.16, 0.14), (0.95, 0.7, 0.25))
    cylinder(m, (0, 0.19, 0), 0.045, 0.07, (0.7, 0.55, 0.3), seg=6)
    return m


def sleigh():
    m = Mesh()
    red = (0.58, 0.16, 0.16)
    dark = (0.22, 0.18, 0.16)
    box(m, (0, 0.5, 0), (1.15, 0.22, 2.7), red)
    for sx in (-1, 1):
        box(m, (0.58 * sx, 0.75, 0), (0.1, 0.55, 2.7), red)
        box(m, (0.62 * sx, 0.09, 0), (0.09, 0.12, 3.1), dark)  # runner
        for sz in (-0.9, 0.0, 0.9):
            box(m, (0.6 * sx, 0.3, sz), (0.08, 0.35, 0.12), dark)
    box(m, (0, 0.95, -1.25), (1.15, 0.9, 0.16), red)  # seat back
    box(m, (0, 0.85, 1.3), (1.15, 0.7, 0.14), red)  # dash
    box(m, (0, 1.16, 1.3), (1.2, 0.1, 0.16), (0.85, 0.65, 0.3))  # gold trim
    return m


def snow_layer(seed, count, r):
    m = Mesh()
    rnd = random.Random(seed)
    for _ in range(count):
        x = rnd.uniform(-45, 45)
        z = rnd.uniform(-45, 45)
        octa(m, (x, rnd.uniform(-0.4, 0.4), z), (r, r * 0.6, r), (0.93, 0.96, 1.0))
    return m


def snow_ground():
    m = Mesh()
    box(m, (0, -0.16, 0), (130, 0.32, 130), (0.89, 0.92, 0.98))
    return m


ANIMALS = {
    "fox": lambda: animal((0.85, 0.45, 0.15), (0.95, 0.9, 0.82), ears="cone", tail="bushy"),
    "wolf": lambda: animal((0.46, 0.48, 0.54), (0.82, 0.82, 0.84), ears="cone", tail="cone"),
    "deer": lambda: animal((0.62, 0.42, 0.25), (0.9, 0.8, 0.65), ears="floppy", tail="ball", antlers=True),
    "rabbit": lambda: animal((0.76, 0.73, 0.69), (0.95, 0.94, 0.9), ears="long", tail="ball"),
    "bear": lambda: animal((0.36, 0.23, 0.14), (0.62, 0.46, 0.3), ears="round", tail="none"),
    "cat": lambda: animal((0.32, 0.32, 0.36), (0.85, 0.83, 0.78), ears="cone", tail="up"),
    "dog": lambda: animal((0.56, 0.39, 0.23), (0.86, 0.76, 0.61), ears="floppy", tail="cone"),
    "goat": lambda: animal((0.8, 0.78, 0.72), (0.9, 0.88, 0.82), ears="floppy", tail="up", beard=True),
    "owl": owl,
    "ram": ram,
}

SPECS = {
    **{f"{name}.glb": fn for name, fn in ANIMALS.items()},
    "house.glb": house,
    "clock_tower.glb": clock_tower,
    "market_stall.glb": market_stall,
    "chestnut_stand.glb": chestnut_stand,
    "saloon.glb": saloon,
    "santa.glb": santa_on_bench,
    "christmas_tree.glb": christmas_tree,
    "garland.glb": garland,
    "wreath.glb": wreath,
    "lantern.glb": lantern,
    "ornament.glb": ornament,
    "sleigh.glb": sleigh,
    "falling_snow_1.glb": lambda: snow_layer(101, 520, 0.055),
    "falling_snow_2.glb": lambda: snow_layer(202, 380, 0.075),
    "falling_snow_3.glb": lambda: snow_layer(303, 260, 0.1),
    "snow_on_the_ground.glb": snow_ground,
}


def write_glb(path, m):
    def floats(rows):
        return b"".join(struct.pack("<3f", *r) for r in rows)

    pos, nor, col = floats(m.pos), floats(m.nor), floats(m.col)
    wide = max(m.idx) >= 65536
    ind = struct.pack("<%d%s" % (len(m.idx), "I" if wide else "H"), *m.idx)
    parts = [pos, nor, col, ind]
    views = []
    binbody = bytearray()
    for part in parts:
        while len(binbody) % 4:
            binbody.append(0)
        views.append((len(binbody), len(part)))
        binbody += part
    mins = [min(p[i] for p in m.pos) for i in range(3)]
    maxs = [max(p[i] for p in m.pos) for i in range(3)]
    js = {
        "asset": {"version": "2.0", "generator": "x3d.wgpu web/village placeholder meshes"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "COLOR_0": 2}, "indices": 3}]}],
        "buffers": [{"byteLength": len(binbody)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": o, "byteLength": n} for o, n in views
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(m.pos), "type": "VEC3", "min": mins, "max": maxs},
            {"bufferView": 1, "componentType": 5126, "count": len(m.nor), "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": len(m.col), "type": "VEC3"},
            {"bufferView": 3, "componentType": 5125 if wide else 5123, "count": len(m.idx), "type": "SCALAR"},
        ],
    }
    j = json.dumps(js, separators=(",", ":")).encode()
    while len(j) % 4:
        j += b" "
    while len(binbody) % 4:
        binbody.append(0)
    total = 12 + 8 + len(j) + 8 + len(binbody)
    out = bytearray()
    out += b"glTF" + struct.pack("<II", 2, total)
    out += struct.pack("<I", len(j)) + b"JSON" + j
    out += struct.pack("<I", len(binbody)) + b"BIN\x00" + binbody
    path.write_bytes(bytes(out))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    if not args:
        print("usage: gen_placeholders.py <output-dir> [--force]", file=sys.stderr)
        return 2
    outdir = Path(args[0])
    outdir.mkdir(parents=True, exist_ok=True)
    for name, fn in sorted(SPECS.items()):
        path = outdir / name
        if path.exists() and not force:
            print(f"kept      {name}")
            continue
        write_glb(path, fn())
        print(f"wrote     {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
