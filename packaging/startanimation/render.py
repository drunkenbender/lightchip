"""Startanimation rendern (nur zum Neubau nötig, OpenMill selbst braucht Blender nicht).

Ablauf: Ein Lichtstrahl trifft einen Maul-Ringschlüssel, sein Schatten fällt auf
eine Schaumstoffmatte (oben 5 mm schwarz, darunter 35 mm rot). Ein Schaftfräser
fräst den Schatten als Tasche aus, dann gleitet der Schlüssel am Lichtstrahl
entlang in sein Fach.

Einrichten (Python 3.11):  pip install bpy==4.5.18 shapely
Aufruf:                    python render.py AUSGABEORDNER [Bild[-Bild] ...]
Danach:                    python pack.py AUSGABEORDNER
Maße in Zentimetern (1 Blender-Einheit = 1 cm).
"""

import itertools
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from shapely.affinity import rotate
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

FPS = 25
FRAMES = 120
SIZE = (960, 540)
PREVIEW = 100  # Prozent, zum Probieren kleiner
SAMPLES = 24

MAT = box(-12.5, -6.5, 12.5, 6.5)
BLACK, RED, DEPTH = 0.5, 3.5, 1.0
BEAM_FLAT = 0.42
R = 0.5  # Fräser D10
HOVER = Vector((-2.4, 6.2, 6.8))  # Schlüssel schwebt hier, Schatten liegt bei 0/0

# Zeitplan in Sekunden
T_LIGHT = (0.1, 0.7)
T_TOOL_IN = (0.6, 1.05)
T_MILL = (1.05, 3.25)
T_TOOL_OUT = (3.25, 3.6)
T_DROP = (3.45, 4.15)


def smooth(t, span):
    x = min(1.0, max(0.0, (t - span[0]) / (span[1] - span[0])))
    return x * x * (3 - 2 * x)


def camera_push(frame):
    """Kamerafahrt 0…1: heran, anhalten (Schlüssel bleibt im Bild), mit dem Ablegen weiter."""
    if frame <= 45:
        return smooth(frame, (0, 120))
    if frame <= 60:
        x, start, end = (frame - 45) / 15, smooth(45, (0, 120)), 0.376
        slope = (smooth(45.01, (0, 120)) - smooth(44.99, (0, 120))) / 0.02 * 15
        return (start * (2 * x**3 - 3 * x**2 + 1) + slope * (x**3 - 2 * x**2 + x)
                + end * (3 * x**2 - 2 * x**3))
    return 0.376 + 0.624 * smooth(frame, (82, 118))


# --- Formen -------------------------------------------------------------------
OPEN_C, RING_C = Point(-7.0, 0), Point(7.4, 0)


def wrench_parts():
    jaw = OPEN_C.buffer(2.0, 48)
    slot = unary_union([box(-4.0, -0.85, 0.35, 0.85), Point(0.35, 0).buffer(0.85, 24)])
    slot = rotate(slot, -15, origin=(0, 0))
    slot = Polygon([(x + OPEN_C.x, y) for x, y in slot.exterior.coords])
    jaw = jaw.difference(slot)
    ring = RING_C.buffer(1.5, 48)
    hexes = unary_union([
        Polygon([(RING_C.x + 0.98 * math.cos(math.radians(a + o)),
                  0.98 * math.sin(math.radians(a + o))) for a in range(0, 360, 60)])
        for o in (0, 30)])
    handle = Polygon([(-5.6, -0.85), (6.4, -0.62), (6.4, 0.62), (-5.6, 0.85)])
    handle = handle.difference(OPEN_C.buffer(1.2))
    # weiche Übergänge Kopf → Schaft
    whole = unary_union([jaw, ring, handle])
    fillet = whole.buffer(0.8, 24).buffer(-0.8, 24)
    necks = fillet.intersection(box(-5.9, -3, 6.5, 3)).difference(slot.buffer(0.3))
    return jaw, ring.difference(hexes), necks


JAW, RING, SHAFT = wrench_parts()
OUTLINE = unary_union([JAW, SHAFT, RING_C.buffer(1.5, 48)])
_grown = OUTLINE.buffer(0.1, 24)
POCKET = _grown.buffer(-R, 24).buffer(R, 24)
if isinstance(POCKET, MultiPolygon):
    POCKET = max(POCKET.geoms, key=lambda g: g.area)


def tool_path():
    """Fräsweg als Liste (x, y, z): außen herum, dann nach innen, dazwischen abheben."""
    rings, inset = [], R + 0.001
    while True:
        g = POCKET.buffer(-inset, 24)
        if g.is_empty:
            break
        for p in getattr(g, "geoms", [g]):
            if p.length > 0.3:
                rings.append(list(p.exterior.coords))
        inset += 0.42
    centre = POCKET.buffer(-R + 0.01)
    out = []
    left = rings[1:]
    todo = [rings[0]]
    while todo:
        ring = todo.pop()
        if out:
            x, y = out[-1][:2]
            i = min(range(len(ring)), key=lambda k: math.dist(ring[k], (x, y)))
            ring = ring[i:-1] + ring[: i + 1]
            if not centre.contains(LineString([(x, y), ring[0]])):
                out += [(x, y, 0.5), (*ring[0], 0.5)]
        out += [(px, py, -DEPTH) for px, py in ring]
        if left:
            here = Point(out[-1][:2])
            left.sort(key=lambda r: -LineString(r).distance(here))
            todo.append(left.pop())
    return out


PATH = tool_path()
_cum = [0.0]
for a, b in itertools.pairwise(PATH):
    _cum.append(_cum[-1] + math.dist(a, b))


def path_until(share):
    """Punkte bis zum Anteil 0…1 des Fräswegs."""
    goal, pts = share * _cum[-1], [PATH[0]]
    for i in range(1, len(PATH)):
        if _cum[i] <= goal:
            pts.append(PATH[i])
            continue
        f = (goal - _cum[i - 1]) / max(1e-9, _cum[i] - _cum[i - 1])
        pts.append(tuple(p + (q - p) * f for p, q in zip(PATH[i - 1], PATH[i], strict=False)))
        break
    return pts


def removed(pts):
    """Weggefräste Fläche für die Wegpunkte unter der Oberfläche."""
    runs, run = [], []
    for p in pts:
        if p[2] < -0.05:
            run.append(p[:2])
        elif run:
            runs.append(run)
            run = []
    if run:
        runs.append(run)
    shapes = [(LineString(r) if len(r) > 1 else Point(r[0])).buffer(R, 24) for r in runs]
    return unary_union(shapes).intersection(POCKET.buffer(0.01)).simplify(0.004)


# --- Blender-Helfer -------------------------------------------------------------
def material(name, color, rough, metal=0.0, bump=0.0, scale=60.0, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    if bump:
        co = n.new("ShaderNodeTexCoord")
        tex = n.new("ShaderNodeTexVoronoi")
        tex.inputs["Scale"].default_value = scale
        bp = n.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.02
        link(co.outputs["Object"], tex.inputs["Vector"])
        link(tex.outputs["Distance"], bp.inputs["Height"])
        link(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def solid(name, shape, z0, z1, mat, bevel=0.0):
    """Shapely-Fläche als Körper zwischen z0 und z1."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode = "2D", "BOTH"
    cu.extrude = (z1 - z0) / 2 - bevel
    cu.bevel_depth, cu.bevel_resolution, cu.offset = bevel, 3, -bevel
    for poly in getattr(shape, "geoms", [shape]):
        for ring in [poly.exterior, *poly.interiors]:
            pts = list(ring.coords)[:-1]
            sp = cu.splines.new("POLY")
            sp.points.add(len(pts) - 1)
            for q, (x, y) in zip(sp.points, pts, strict=False):
                q.co = (x, y, 0, 1)
            sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu)
    ob.location.z = (z0 + z1) / 2
    cu.materials.append(mat)
    bpy.context.collection.objects.link(ob)
    return ob


def end_mill(steel, carbide):
    """Schaftfräser D10, drei Schneiden, Spitze bei z = 0."""
    verts, faces, seg, rows, length = [], [], 96, 90, 4.4
    for j in range(rows + 1):
        z = length * j / rows
        twist = z * math.tan(math.radians(33)) / R
        run = max(0.0, (z - 3.7) / 0.7)  # Auslauf der Nuten
        for i in range(seg):
            a = 2 * math.pi * i / seg
            u = (a * 3 / (2 * math.pi)) % 1.0
            # Schneide mit Fase, dann tiefe Spannut, dann Rücken
            if u < 0.16:
                r = 1.0
            elif u < 0.62:
                r = 1.0 - 0.5 * math.sin(math.pi * (u - 0.16) / 0.46 / 1.35) ** 0.9
            else:
                k = (u - 0.62) / 0.38
                r = 1.0 - 0.5 * math.sin(math.pi / 1.35) ** 0.9 * (1 - k ** 5)
            r = R * (r + (1 - r) * run ** 2)
            verts.append((r * math.cos(a + twist), r * math.sin(a + twist), z))
    for j in range(rows):
        for i in range(seg):
            k = (i + 1) % seg
            faces.append((j * seg + i, j * seg + k, (j + 1) * seg + k, (j + 1) * seg + i))
    faces.append(tuple(reversed(range(seg))))
    me = bpy.data.meshes.new("Fraeser")
    me.from_pydata(verts, [], faces)
    me.materials.append(carbide)
    for p in me.polygons[:-1]:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(38))
    ob = bpy.data.objects.new("Fraeser", me)
    bpy.context.collection.objects.link(ob)
    shank = solid("Schaft", Point(0, 0).buffer(R, 48), length, 8.6, steel, bevel=0.06)
    for p in shank.data.splines:
        p.use_smooth = True
    shank.parent = ob
    return ob


def light_beam(axis):
    """Sichtbarer Lichtkegel: Zylinder, zum Rand hin weich und durchsichtig."""
    m = bpy.data.materials.new("Strahl")
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    add, tr = n.new("ShaderNodeAddShader"), n.new("ShaderNodeBsdfTransparent")
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.9, 0.72, 1)
    lw = n.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    inv = n.new("ShaderNodeMath")
    inv.operation, inv.inputs[0].default_value = "SUBTRACT", 1.0
    pw = n.new("ShaderNodeMath")
    pw.operation, pw.inputs[1].default_value = "POWER", 2.2
    co, sep = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ")
    ramp = n.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.0, 24.0
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 0.25, 1.0
    m1, power = n.new("ShaderNodeMath"), n.new("ShaderNodeMath")
    m1.operation = power.operation = "MULTIPLY"
    power.name = "Staerke"
    link(lw.outputs["Facing"], inv.inputs[1])
    link(inv.outputs[0], pw.inputs[0])
    link(co.outputs["Object"], sep.inputs[0])
    link(sep.outputs["Z"], ramp.inputs["Value"])
    link(pw.outputs[0], m1.inputs[0])
    link(ramp.outputs[0], m1.inputs[1])
    # unterhalb der Mattenoberfläche ist kein Strahl mehr zu sehen
    geo, sep2 = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeSeparateXYZ")
    above, m2 = n.new("ShaderNodeMath"), n.new("ShaderNodeMath")
    above.operation, above.inputs[1].default_value = "GREATER_THAN", 0.0
    m2.operation = "MULTIPLY"
    link(geo.outputs["Position"], sep2.inputs[0])
    link(sep2.outputs["Z"], above.inputs[0])
    link(m1.outputs[0], m2.inputs[0])
    link(above.outputs[0], m2.inputs[1])
    link(m2.outputs[0], power.inputs[0])
    link(power.outputs[0], em.inputs["Strength"])
    link(em.outputs[0], add.inputs[0])
    link(tr.outputs[0], add.inputs[1])
    link(add.outputs[0], out.inputs["Surface"])
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=10.5, depth=60,
                                        end_fill_type="NOTHING")
    ob = bpy.context.object
    for v in ob.data.vertices:
        v.co.z += 22
    ob.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    ob.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    ob.scale = (1, BEAM_FLAT, 1)
    ob.visible_shadow = ob.visible_glossy = ob.visible_diffuse = False
    return ob, power


def area(loc, target, size, power, color=(1, 1, 1)):
    la = bpy.data.lights.new("Flaeche", "AREA")
    la.shape, la.size, la.size_y = "RECTANGLE", *size
    la.energy, la.color = power, color
    ob = bpy.data.objects.new("Flaeche", la)
    ob.location = loc
    ob.rotation_euler = (Vector(loc) - Vector(target)).to_track_quat("Z", "Y").to_euler()
    bpy.context.collection.objects.link(ob)
    return ob


class Scene:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = self.sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.samples = SAMPLES
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.adaptive_threshold = 0.03
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 4
        sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
        sc.render.use_persistent_data = True
        sc.render.resolution_x, sc.render.resolution_y = SIZE
        sc.render.resolution_percentage = PREVIEW
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
        w = sc.world = bpy.data.worlds.new("Welt")
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (0.010, 0.013, 0.02, 1)

        self.black = material("Schwarz", (0.020, 0.020, 0.022), 0.85, bump=0.5, scale=14, spec=0.25)
        self.red = material("Rot", (0.80, 0.014, 0.012), 0.8, bump=0.5, scale=14, spec=0.25)
        chrome = material("Chrom", (0.62, 0.64, 0.67), 0.18, metal=0.86)
        dark = material("Gravur", (0.05, 0.05, 0.06), 0.5, metal=0.4)
        steel = material("Schaft", (0.80, 0.81, 0.84), 0.09, metal=0.88)
        carbide = material("Schneide", (0.80, 0.81, 0.84), 0.16, metal=0.85)
        ground = material("Tisch", (0.018, 0.021, 0.028), 0.32)

        bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -(BLACK + RED)))
        bpy.context.object.data.materials.append(ground)
        solid("Rot unten", MAT, -(BLACK + RED), -DEPTH, self.red)
        self.cut = []
        self.crumbs = []

        self.wrench = bpy.data.objects.new("Schluessel", None)
        bpy.context.collection.objects.link(self.wrench)
        txt = bpy.data.curves.new("19", "FONT")
        txt.body, txt.size, txt.extrude = "19   CHROM-VANADIUM", 0.62, 0.01
        txt.align_x, txt.align_y = "CENTER", "CENTER"
        txt.materials.append(dark)
        label = bpy.data.objects.new("19", txt)
        label.location.z = 0.215
        bpy.context.collection.objects.link(label)
        for ob in (solid("Maul", JAW, -0.4, 0.4, chrome, 0.09),
                   solid("Ring", RING, -0.4, 0.4, chrome, 0.09),
                   solid("Griff", SHAFT, -0.21, 0.21, chrome, 0.12), label):
            ob.parent = self.wrench

        self.mill = end_mill(steel, carbide)

        axis = HOVER.normalized()
        spot = bpy.data.lights.new("Strahler", "SPOT")
        self.spot, self.spot_power = spot, 8.5e7
        spot.color, spot.shadow_soft_size = (1.0, 0.93, 0.82), 3.5
        spot.spot_size, spot.spot_blend = 2 * math.atan(11.5 / 600), 0.25
        ob = bpy.data.objects.new("Strahler", spot)
        ob.location = axis * 600
        ob.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
        ob.visible_glossy = False  # sonst spiegelt sich der Strahler grellweiß im Chrom
        ob.scale = (1, BEAM_FLAT, 1)  # flacher Lichtstreifen quer über den Schlüssel
        bpy.context.collection.objects.link(ob)
        self.beam, self.beam_power = light_beam(axis)

        area((-26, -6, 16), (0, 0, 0), (6, 22), 1500, (0.55, 0.72, 1.0))
        area((24, -12, 14), (0, 0, 0), (5, 18), 1100, (1.0, 0.86, 0.7))
        area((0, -30, 20), (0, 0, 0), (30, 4), 1900)
        area((-14, -16, 26), (0, 0, 4), (3, 16), 1500)
        area((4, 26, 30), (0, 0, 3), (26, 5), 1300, (1.0, 0.93, 0.85))

        cam = bpy.data.cameras.new("Kamera")
        cam.lens = 50
        self.cam = bpy.data.objects.new("Kamera", cam)
        bpy.context.collection.objects.link(self.cam)
        sc.camera = self.cam
        random.seed(7)
        self.seeds = []
        for _ in range(170):
            s = random.uniform(0.0, 0.97)
            a, v = random.uniform(0, 2 * math.pi), random.uniform(3, 11)
            self.seeds.append((s, a, v, random.uniform(9, 20), random.uniform(0.04, 0.10),
                               random.random() < 0.3))

    def crumb_objects(self, t):
        """Schaumstoffkrümel fliegen kurz vom Fräser weg."""
        for s, a, v, up, size, dark in self.seeds:
            start = T_MILL[0] + s * (T_MILL[1] - T_MILL[0])
            age = t - start
            if not 0 <= age < 0.55:
                continue
            x, y, z = path_until(self.share(start))[-1]
            if z > -0.05:
                continue
            pos = (x + math.cos(a) * v * age, y + math.sin(a) * v * age,
                   0.1 + up * age - 45 * age * age)
            if pos[2] < 0.02:
                continue
            me = bpy.data.meshes.get(f"Kruemel{dark}")
            if me is None:
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1)
                me = bpy.context.object.data
                me.name = f"Kruemel{dark}"
                me.materials.append(self.black if dark else self.red)
                bpy.data.objects.remove(bpy.context.object)
            ob = bpy.data.objects.new("Kruemel", me)
            ob.location, ob.scale = pos, (size, size * 0.8, size * 0.7)
            ob.rotation_euler = (age * 20 + a, age * 13, a)
            bpy.context.collection.objects.link(ob)
            self.crumbs.append(ob)

    @staticmethod
    def share(t):
        x = min(1.0, max(0.0, (t - T_MILL[0]) / (T_MILL[1] - T_MILL[0])))
        return x + 0.05 * math.sin(2 * math.pi * x) * -1  # sanft anlaufen und auslaufen

    def pose(self, frame):
        t = frame / FPS
        on = smooth(t, T_LIGHT)
        self.spot.energy = self.spot_power * on
        self.beam_power.inputs[1].default_value = 0.10 * on * (1 - 0.75 * smooth(t, T_DROP))

        drop = smooth(t, T_DROP)
        sway = 0.12 * math.sin(t * 1.7) * (1 - drop)
        rest = Vector((0, 0, -DEPTH + 0.4))
        self.wrench.location = HOVER.lerp(rest, drop) + HOVER.normalized() * sway

        for ob in self.cut + self.crumbs:
            data = ob.data
            bpy.data.objects.remove(ob)
            if isinstance(data, bpy.types.Curve):
                bpy.data.curves.remove(data)
        self.cut, self.crumbs = [], []
        pts = path_until(self.share(t)) if t >= T_MILL[0] else []
        hole = removed(pts) if pts else Polygon()
        rest_area = MAT.difference(hole)
        self.cut = [solid("Schwarz", rest_area, -BLACK, 0, self.black),
                    solid("Rot oben", rest_area, -DEPTH, -BLACK, self.red)]
        if T_MILL[0] <= t <= T_MILL[1] + 0.6:
            self.crumb_objects(t)

        x, y, z = pts[-1] if pts else PATH[0]
        away = (1 - smooth(t, T_TOOL_IN)) + smooth(t, T_TOOL_OUT)
        self.mill.location = (x + 3 * away, y - 1.0 * away, z + 17 * away)
        self.mill.rotation_euler.z = -frame * math.radians(47)
        hide = away > 0.995
        for ob in (self.mill, *self.mill.children):
            ob.hide_render = hide

        push = camera_push(frame)
        loc = Vector((4.5 - 3.5 * push, -40.0 + 9.5 * push, 32.0 - 2.0 * push))
        look = Vector((-0.6 + 0.6 * push, 2.4 - 2.6 * push, 2.3 - 2.3 * push))
        self.cam.location = loc
        self.cam.rotation_euler = (loc - look).to_track_quat("Z", "Y").to_euler()


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    frames = []
    for a in sys.argv[2:] or [f"0-{FRAMES - 1}"]:
        lo, _, hi = a.partition("-")
        frames += range(int(lo), int(hi or lo) + 1)
    s = Scene()
    for f in frames:
        s.pose(f)
        s.sc.render.filepath = str(out / f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
