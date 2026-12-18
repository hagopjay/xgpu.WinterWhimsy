#!/usr/bin/env python3
"""Generate ../village.x3d: a centuries-old European village square at dusk in winter.

Reconstructed for the web demo from the original scene's structure (its meshes
were not available): same viewpoints, walking crowd, falling-snow switch,
flickering chestnut fire, spatial sounds. Meshes are ./assets/*.glb placeholders
from gen_placeholders.py; drop the real files over those names to use them.

Run: python3 tools/gen_village.py writes web/village/village.x3d
"""

import math
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "village.x3d"


def n(v):
    return f"{v:.4g}"


def vec(p):
    return " ".join(n(x) for x in p)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def norm(a):
    l = math.sqrt(sum(x * x for x in a)) or 1.0
    return tuple(x / l for x in a)


def yaw_toward(frm, to):
    """Yaw about Y so +Z faces from frm to to (xz)."""
    return math.atan2(to[0] - frm[0], to[2] - frm[2])


def look(pos, target):
    """X3D axis-angle orientation for a Viewpoint at pos looking at target."""
    f = norm(sub(target, pos))
    beta = math.asin(max(-1.0, min(1.0, f[1])))
    alpha = math.atan2(-f[0], -f[2])
    sy, cy = math.sin(alpha / 2), math.cos(alpha / 2)
    sx, cx = math.sin(beta / 2), math.cos(beta / 2)
    q = (cy * sx, sy * cx, -sy * sx, cy * cx)  # qY(alpha) * qX(beta)
    ln = math.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2)
    if ln < 1e-9:
        return "0 1 0 0"
    return f"{n(q[0]/ln)} {n(q[1]/ln)} {n(q[2]/ln)} {n(2 * math.acos(max(-1.0, min(1.0, q[3]))))}"


def circle_keys(center, radius, y, phase, direction, steps=16):
    """Position + heading keys for one full walk around a circle (closed loop)."""
    fracs, poss, rots = [], [], []
    prev_yaw = None
    for i in range(steps + 1):
        t = i / steps
        phi = phase + direction * 2 * math.pi * t
        p = (center[0] + radius * math.sin(phi), y, center[2] + radius * math.cos(phi))
        # velocity direction (analytic)
        v = (direction * radius * math.cos(phi), 0, -direction * radius * math.sin(phi))
        yaw = math.atan2(v[0], v[2])
        if prev_yaw is not None:  # keep the spin continuous across the +-pi seam
            while yaw - prev_yaw > math.pi:
                yaw -= 2 * math.pi
            while yaw - prev_yaw < -math.pi:
                yaw += 2 * math.pi
        prev_yaw = yaw
        fracs.append(n(t))
        poss.append(vec(p))
        rots.append(f"0 1 0 {n(yaw)}")
    return " ".join(fracs), ", ".join(poss), ", ".join(rots)


def walker(idx, name, period, phase, direction, radius, bob_period, bob_amp, y=0.0):
    keys, poss, rots = circle_keys((0, 0, 0), radius, y, phase, direction)
    bob_keys = "0 0.25 0.5 0.75 1"
    bob_vals = f"0 0 0, 0 {n(bob_amp)} 0, 0 0 0, 0 {n(bob_amp)} 0, 0 0 0"
    return f"""    <!-- {name}: walks the square (path + heading + stride routed from one clock pair) -->
    <Transform DEF="obj_{idx}_{name}">
      <Transform DEF="obj_{idx}_stride">
        <Inline url='"./assets/{name}.glb"'/>
      </Transform>
    </Transform>
    <TimeSensor DEF="obj_{idx}_walkClock" cycleInterval="{n(period)}" loop="true"/>
    <PositionInterpolator DEF="obj_{idx}_path" key="{keys}" keyValue="{poss}"/>
    <OrientationInterpolator DEF="obj_{idx}_heading" key="{keys}" keyValue="{rots}"/>
    <ROUTE fromNode="obj_{idx}_walkClock" fromField="fraction_changed" toNode="obj_{idx}_path" toField="set_fraction"/>
    <ROUTE fromNode="obj_{idx}_walkClock" fromField="fraction_changed" toNode="obj_{idx}_heading" toField="set_fraction"/>
    <ROUTE fromNode="obj_{idx}_path" fromField="value_changed" toNode="obj_{idx}_{name}" toField="translation"/>
    <ROUTE fromNode="obj_{idx}_heading" fromField="value_changed" toNode="obj_{idx}_{name}" toField="rotation"/>
    <TimeSensor DEF="obj_{idx}_strideClock" cycleInterval="{n(bob_period)}" loop="true"/>
    <PositionInterpolator DEF="obj_{idx}_strideAnim" key="{bob_keys}" keyValue="{bob_vals}"/>
    <ROUTE fromNode="obj_{idx}_strideClock" fromField="fraction_changed" toNode="obj_{idx}_strideAnim" toField="set_fraction"/>
    <ROUTE fromNode="obj_{idx}_strideAnim" fromField="value_changed" toNode="obj_{idx}_stride" toField="translation"/>"""


def lamp(x, z):
    return f"""    <Transform translation="{n(x)} 0 {n(z)}">
      <Shape>
        <Appearance><Material diffuseColor="0.16 0.16 0.18"/></Appearance>
        <Transform translation="0 1.8 0"><Cylinder radius="0.07" height="3.6"/></Transform>
      </Shape>
      <Shape>
        <Appearance><Material diffuseColor="0.2 0.18 0.16" emissiveColor="1 0.72 0.35"/></Appearance>
        <Transform translation="0 3.78 0"><Box size="0.36 0.46 0.36"/></Transform>
      </Shape>
      <Shape>
        <Appearance><Material diffuseColor="0.14 0.14 0.16"/></Appearance>
        <Transform translation="0 4.18 0"><Cone radius="0.36" height="0.34"/></Transform>
      </Shape>
      <PointLight color="1 0.72 0.38" intensity="1.15" attenuation="1 0.07 0.008" radius="34" location="0 3.78 0"/>
    </Transform>"""


def snow_layer(idx, count, size, lifetime, top):
    cube = [(-45, 1, -45), (45, 1, -45), (45, top, -45), (-45, top, -45),
            (-45, 1, 45), (45, 1, 45), (45, top, 45), (-45, top, 45)]
    points = ", ".join(vec(p) for p in cube)
    return f"""        <ParticleSystem DEF="SnowFlakes_{idx}" maxParticles="{count}" particleLifetime="{n(lifetime)}" particleSize="{n(size)} {n(size)}" geometryType="QUAD">
          <VolumeEmitter speed="0.12" variation="0.05" direction="0 -1 0" coordIndex="0 1 2 3 -1 7 6 5 4 -1 0 4 5 1 -1 1 5 6 2 -1 2 6 7 3 -1 3 7 4 0 -1">
            <Coordinate point="{points}"/>
          </VolumeEmitter>
          <ForcePhysicsModel force="0 -0.45 0"/>
          <WindPhysicsModel direction="1 0 0.25" speed="0.65"/>
          <Appearance><Material diffuseColor="0.95 0.96 1" emissiveColor="0.5 0.53 0.6" transparency="0.12"/></Appearance>
        </ParticleSystem>"""


def viewpoint(defname, pos, target, desc):
    return (f'<Viewpoint DEF="{defname}" position="{vec(pos)}" orientation="{look(pos, target)}" '
            f'fieldOfView="0.98" description="{desc}"/>')


def build():
    L = []
    A = L.append
    A('<?xml version="1.0" encoding="UTF-8"?>')
    A('<!DOCTYPE X3D PUBLIC "ISO//Web3D//DTD X3D 4.0//EN" "https://www.web3d.org/specifications/x3d-4.0.dtd">')
    A('<X3D profile="Immersive" version="4.0" xmlns:xsd="http://www.w3.org/2001/XMLSchema-instance" xsd:noNamespaceSchemaLocation="https://www.web3d.org/specifications/x3d-4.0.xsd">')
    A("  <head>")
    A('    <meta name="title" content="centuries-old european village square, evening, winter, snow"/>')
    A('    <meta name="generator" content="reconstructed for the x3d.wgpu web demo (web/village); meshes are placeholders, see web/village/README.md"/>')
    A("  </head>")
    A("  <Scene>")
    A('    <WorldInfo title="centuries-old european village square, evening, winter, snow" info=\'"Licensed under the Creative Commons Attribution 4.0 International (CC BY 4.0) license. " "Music (Pixabay, sonican / cyberwave): sonican-nordic-choir-loop-633615.mp3, sonican-holiday-swing-upbeat-christmas-jazz-loop-645900.mp3, cyberwave-orchestra-north-pole-magical-mysterious-christmas-music-loop-250748.mp3."\'/>')
    A('    <Background groundColor="0.16 0.15 0.2, 0.09 0.09 0.13, 0.04 0.04 0.07" groundAngle="0 0.6 1.5708" skyColor="0.03 0.05 0.13, 0.1 0.14 0.3, 0.36 0.29 0.36, 0.55 0.4 0.35" skyAngle="0 0.4 1.1 1.5708"/>')
    A('    <Fog fogType="LINEAR" visibility="306.1" color="0.34 0.31 0.38"/>')
    A('    <NavigationInfo type=\'"FLY" "WALK" "EXAMINE"\' transitionType=\'"LINEAR"\' transitionTime="1.2" visibilityLimit="0"/>')

    # ---- viewpoints (default + the seven named shots; vp_added_1 is by Santa's bench)
    saloon = (18.0, 0.0, 9.0)
    saloon_yaw = yaw_toward(saloon, (0, 0, 0))
    front = (math.sin(saloon_yaw), 0, math.cos(saloon_yaw))
    santa = (saloon[0] + 4.9 * front[0], 0.9, saloon[2] + 4.9 * front[2])
    santa_cam = (santa[0] + 2.7 * front[0], 1.8, santa[2] + 2.7 * front[2])
    A(viewpoint("default", (13.5, 1.8, 18.5), (0, 2.8, 0), "Village square"))
    A(viewpoint("vp_area_1", (-15, 2.6, 15), (0, 2.5, 0), "Square from the north-west"))
    A(viewpoint("vp_area_2", (17, 3.4, -13), (0, 2.5, 0), "Square from the north-east"))
    A(viewpoint("vp_area_5", (-19, 2.2, -3), (2, 2, 2), "From the west lane"))
    A(viewpoint("vp_area_4", (19, 2.0, 5), (-2, 2, 2), "From the east lane"))
    A(viewpoint("vp_roof_1", (-6, 13.5, 9), (2, 0, 0), "Over the rooftops"))
    A(viewpoint("vp_area_3", (-7, 1.7, -19), (0, 2.2, 0), "From the north"))
    A(viewpoint("vp_added_1", santa_cam, santa, "Santa asleep on the saloon porch"))

    # ---- global lights: moon and dusk sky (lamps and the fire are local)
    A('    <DirectionalLight color="0.5 0.62 0.9" intensity="0.55" ambientIntensity="0.2" direction="-0.45 -1 -0.35" global="true"/>')
    A('    <DirectionalLight color="0.38 0.4 0.55" intensity="0.3" ambientIntensity="0.1" direction="0.4 -1 0.6" global="true"/>')
    A('    <SpotLight color="1 0.85 0.6" intensity="0.9" beamWidth="0.5" cutOffAngle="0.95" attenuation="1 0.01 0" radius="60" location="9 11 9" direction="-0.5 -0.62 -0.5" global="true"/>')

    # ---- ground: snow field, slushy cross paths, the plaza disc, snow mounds
    A("""    <Shape>
      <Appearance><Material diffuseColor="0.84 0.88 0.96"/></Appearance>
      <Transform translation="0 -0.25 0"><Box size="260 0.5 260"/></Transform>
    </Shape>
    <Shape>
      <Appearance><Material diffuseColor="0.5 0.5 0.56"/></Appearance>
      <Transform translation="0 0.012 0"><Box size="52 0.025 3.4"/></Transform>
      <Transform translation="0 0.013 0" rotation="0 1 0 1.5708"><Box size="52 0.025 3.4"/></Transform>
      <Transform translation="0 0.02 0"><Cylinder radius="9.5" height="0.04"/></Transform>
    </Shape>""")
    for i, (x, z, sx, sz) in enumerate([(-14, 20, 3.2, 2.0), (21, -14, 2.6, 1.8), (16, 21, 3.8, 2.4),
                                        (-22, -8, 2.8, 2.2), (7, -21, 3.4, 2.0), (-19, 12, 2.4, 1.6)]):
        A(f"""    <Shape>
      <Appearance><Material diffuseColor="0.88 0.91 0.98"/></Appearance>
      <Transform translation="{n(x)} 0 {n(z)}" scale="{n(sx)} 0.55 {n(sz)}"><Sphere radius="1"/></Transform>
    </Shape>""")

    # ---- the half-timbered house, defined once and used around the square
    A("""    <Group DEF="House_79">
      <Transform><Inline url='"./assets/house.glb"'/></Transform>
    </Group>""")
    for hx, hz in [(-24, -16), (-16, -24), (2, -27), (20, -19), (26, 2), (22, 18), (-4, 27), (-22, 14)]:
        hyaw = yaw_toward((hx, 0, hz), (0, 0, 0))
        A(f'    <Transform translation="{n(hx)} 0 {n(hz)}" rotation="0 1 0 {n(hyaw)}"><Group USE="House_79"/></Transform>')

    # ---- clock tower, market stall, chestnut stand, saloon (with Santa), sleigh
    tx, tz = -17.5, -13.0
    A(f'    <Transform translation="{n(tx)} 0 {n(tz)}" rotation="0 1 0 {n(yaw_toward((tx,0,tz),(0,0,0)))}"><Inline url=\'"./assets/clock_tower.glb"\'/></Transform>')
    mx, mz = 12.5, -9.5
    A(f'    <Transform translation="{n(mx)} 0 {n(mz)}" rotation="0 1 0 {n(yaw_toward((mx,0,mz),(0,0,0)))}"><Inline url=\'"./assets/market_stall.glb"\'/></Transform>')
    cx, cz = -11.0, 8.0
    chest_yaw = yaw_toward((cx, 0, cz), (0, 0, 0))
    A(f"""    <Transform translation="{n(cx)} 0 {n(cz)}" rotation="0 1 0 {n(chest_yaw)}">
      <Inline url='"./assets/chestnut_stand.glb"'/>
      <Transform translation="-0.45 1.85 0">
        <Shape><Appearance><Material diffuseColor="0.4 0.12 0.02" emissiveColor="1 0.42 0.08"/></Appearance><Cone radius="0.17" height="0.55"/></Shape>
        <Shape><Appearance><Material diffuseColor="0.45 0.16 0.02" emissiveColor="1 0.6 0.15"/></Appearance><Transform translation="0.35 0.08 0.1"><Cone radius="0.12" height="0.4"/></Transform></Shape>
      </Transform>
    </Transform>""")
    A(f"""    <Transform translation="{n(saloon[0])} 0 {n(saloon[2])}" rotation="0 1 0 {n(saloon_yaw)}">
      <Inline url='"./assets/saloon.glb"'/>
      <Transform translation="0 0.28 4.9"><Inline url='"./assets/santa.glb"'/></Transform>
    </Transform>""")
    A('    <Transform translation="-8 0 13" rotation="0 1 0 0.7"><Inline url=\'"./assets/sleigh.glb"\'/></Transform>')

    # ---- street lamps (primitive-built geometry + a warm PointLight each)
    for ang in range(0, 360, 60):
        r = 11.5
        A(lamp(r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang))))

    # ---- the Christmas tree and its decorations
    A("""    <Group DEF="OrnamentUnit">
      <Transform><Inline url='"./assets/ornament.glb"'/></Transform>
    </Group>
    <Transform><Inline url='"./assets/christmas_tree.glb"'/></Transform>
    <Transform translation="0 5.4 0"><Inline url='"./assets/garland.glb"'/></Transform>
    <Transform translation="0 2.1 2.5"><Inline url='"./assets/wreath.glb"'/></Transform>""")
    for i in range(12):
        t = i / 11
        ang = t * 4 * math.pi + 0.6
        rr = 2.5 * (1 - t) + 0.85 * t
        A(f'    <Transform translation="{n(rr*math.cos(ang))} {n(1.3 + 5.4*t)} {n(rr*math.sin(ang))}"><Group USE="OrnamentUnit"/></Transform>')
    for ang in (45, 135, 225, 315):
        a = math.radians(ang)
        A(f'    <Transform translation="{n(2.35*math.cos(a))} 1.55 {n(2.35*math.sin(a))}"><Inline url=\'"./assets/lantern.glb"\'/></Transform>')
    A("""    <Shape>
      <Appearance><Material diffuseColor="0.6 0.45 0.1" emissiveColor="1 0.8 0.3"/></Appearance>
      <Transform translation="0 8.62 0"><Sphere radius="0.3"/></Transform>
    </Shape>
    <PointLight color="1 0.8 0.45" intensity="0.9" attenuation="1 0.05 0" radius="22" location="0 8.4 0"/>""")

    # ---- falling snow: particle systems (the switch's first choice), GLB layers if not
    A('    <Switch DEF="FallingSnow" whichChoice="0">')
    A("      <Group>")
    A(snow_layer(1, 2600, 0.07, 46, 30))
    A(snow_layer(2, 1800, 0.11, 38, 26))
    A(snow_layer(3, 1200, 0.16, 30, 22))
    A("      </Group>")
    A("""      <Group>
        <Transform translation="0 18 0"><Inline url='"./assets/falling_snow_1.glb"'/></Transform>
        <Transform translation="0 12 0"><Inline url='"./assets/falling_snow_2.glb"'/></Transform>
        <Transform translation="0 6 0"><Inline url='"./assets/falling_snow_3.glb"'/></Transform>
        <Inline url='"./assets/snow_on_the_ground.glb"'/>
      </Group>""")
    A("    </Switch>")

    # ---- the walking crowd: nine animals on the square, the ram conducting
    walkers = [
        (0, "fox", 46, 0.0, 1, 7.0, 0.52, 0.055),
        (1, "wolf", 58, 2.1, -1, 10.0, 0.62, 0.05),
        (2, "deer", 66, 4.0, 1, 13.0, 0.56, 0.05),
        (3, "rabbit", 34, 1.2, 1, 5.5, 0.38, 0.1),
        (4, "bear", 84, 5.3, -1, 15.5, 0.72, 0.045),
        (5, "cat", 52, 3.3, 1, 8.5, 0.48, 0.045),
        (6, "dog", 60, 0.7, -1, 11.8, 0.54, 0.05),
        (7, "goat", 56, 5.9, 1, 9.2, 0.5, 0.05),
        (8, "owl", 96, 2.8, 1, 17.0, 0.85, 0.06),
    ]
    for idx, name, period, phase, direction, radius, bobp, boba in walkers:
        y = 3.4 if name == "owl" else 0.0  # the owl circles above the square
        A(walker(idx, name, period, phase, direction, radius, bobp, boba, y))

    ram_base = yaw_toward((6, 0, 6), (0, 0, 0))
    ram_keys = [(0.0, ram_base - 0.55), (0.3, ram_base + 0.5), (0.5, ram_base + 0.65),
                (0.8, ram_base - 0.4), (1.0, ram_base - 0.55)]
    A(f"""    <Shape>
      <Appearance><Material diffuseColor="0.55 0.53 0.5"/></Appearance>
      <Transform translation="6 0.48 6"><Cylinder radius="1.15" height="0.95"/></Transform>
    </Shape>
    <Transform DEF="obj_16_ram" translation="6 0.95 6">
      <Inline url='"./assets/ram.glb"'/>
    </Transform>
    <TimeSensor DEF="obj_16_conductClock" cycleInterval="3.4" loop="true"/>
    <OrientationInterpolator DEF="obj_16_conduct" key="{' '.join(n(k) for k, _ in ram_keys)}" keyValue="{', '.join(f'0 1 0 {n(v)}' for _, v in ram_keys)}"/>
    <ROUTE fromNode="obj_16_conductClock" fromField="fraction_changed" toNode="obj_16_conduct" toField="set_fraction"/>
    <ROUTE fromNode="obj_16_conduct" fromField="value_changed" toNode="obj_16_ram" toField="rotation"/>""")

    # ---- chestnut fire flicker and its steam (routed lights/materials)
    A(f"""    <PointLight DEF="chestnutFire" color="1 0.55 0.2" intensity="1.3" attenuation="1 0.12 0.01" radius="20" location="{n(cx)} 2.1 {n(cz)}"/>
    <TimeSensor DEF="fireClock" cycleInterval="0.7" loop="true"/>
    <ScalarInterpolator DEF="fireFlicker" key="0 0.22 0.45 0.7 1" keyValue="1.3 1.75 0.95 1.65 1.3"/>
    <ROUTE fromNode="fireClock" fromField="fraction_changed" toNode="fireFlicker" toField="set_fraction"/>
    <ROUTE fromNode="fireFlicker" fromField="value_changed" toNode="chestnutFire" toField="intensity"/>
    <Transform DEF="steamPuff" translation="{n(cx)} 2.0 {n(cz)}">
      <Shape>
        <Appearance><Material DEF="steamMat" diffuseColor="0.9 0.92 0.96" transparency="0.55"/></Appearance>
        <Sphere radius="0.3"/>
      </Shape>
    </Transform>
    <TimeSensor DEF="steamClock" cycleInterval="2.8" loop="true"/>
    <PositionInterpolator DEF="steamRise" key="0 1" keyValue="0 0 0, 0.5 1.3 -0.3"/>
    <ScalarInterpolator DEF="steamFade" key="0 1" keyValue="0.55 0.93"/>
    <ROUTE fromNode="steamClock" fromField="fraction_changed" toNode="steamRise" toField="set_fraction"/>
    <ROUTE fromNode="steamClock" fromField="fraction_changed" toNode="steamFade" toField="set_fraction"/>
    <ROUTE fromNode="steamRise" fromField="value_changed" toNode="steamPuff" toField="translation"/>
    <ROUTE fromNode="steamFade" fromField="value_changed" toNode="steamMat" toField="transparency"/>""")

    # ---- spatial music: choir by the tree, jazz at the saloon, orchestra at the market
    def sound(x, y, z, url, desc, intensity):
        return f"""    <Transform translation="{n(x)} {n(y)} {n(z)}">
      <Sound direction="0 0 -1" intensity="{n(intensity)}" minFront="1" minBack="1" maxFront="42" maxBack="42" spatialize="true">
        <AudioClip description="{desc}" url='"./assets/{url}"' loop="true"/>
      </Sound>
    </Transform>"""

    A(sound(0, 4, 0, "sonican-nordic-choir-loop-633615.mp3", "Nordic choir loop by the tree", 0.55))
    A(sound(saloon[0] + 5 * front[0], 2.2, saloon[2] + 5 * front[2],
            "sonican-holiday-swing-upbeat-christmas-jazz-loop-645900.mp3", "Holiday swing at the saloon", 0.5))
    A(sound(mx, 2.4, mz, "cyberwave-orchestra-north-pole-magical-mysterious-christmas-music-loop-250748.mp3", "North Pole orchestra at the market", 0.5))

    A("  </Scene>")
    A("</X3D>")
    return "\n".join(L) + "\n"


def main():
    text = build()
    OUT.write_text(text)
    print(f"wrote {OUT} ({len(text.splitlines())} lines)")


if __name__ == "__main__":
    main()
