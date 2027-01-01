"""Startbild rendern (nur zum Neubau nötig, Lightchip selbst braucht Blender nicht).

Ein Maul-Ringschlüssel im Lichtstrahl wirft seinen Schatten auf eine
Schaumstoffmatte (oben 5 mm schwarz, darunter 35 mm rot), ein Schaftfräser
fräst die Kontur aus dem Schatten.

Einrichten (Python 3.11):  pip install bpy==4.5.18 shapely scikit-image scipy pillow
Aufruf:  python schluessel.py schluessel.npz
         python render.py schluessel.npz BILD.png [Breite] [Strahlen je Bildpunkt] [Kamera]
Maße in Zentimetern (1 Blender-Einheit = 1 cm).
"""

import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

STUDIO = Path(bpy.utils.resource_path("LOCAL")) / "datafiles/studiolights/world/studio.exr"

MAT = box(-13, -7, 13, 7)
BLACK, RED, DEPTH = 0.5, 3.5, 1.1
R = 0.5  # Fräser D10
LENGTH = 7.0  # Gesamtlänge des Fräsers
HOVER = Vector((-3.4, 6.4, 7.4))  # Lage des Schlüssels über der Matte, Schatten bei 0/0
CUT_SHARE = 0.80  # so weit ist der erste Umlauf der Kontur gefräst


def material(name, color, rough, metal=0.0, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    return m, m.node_tree.nodes, m.node_tree.links.new, b


def noise(n, link, coord, scale, detail=4, stretch=None):
    tex = n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = detail
    if stretch:
        mp = n.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = stretch
        link(coord, mp.inputs["Vector"])
        coord = mp.outputs["Vector"]
    link(coord, tex.inputs["Vector"])
    return tex.outputs["Fac"]


def remap(n, link, value, lo, hi, a=0.3, b=0.7):
    r = n.new("ShaderNodeMapRange")
    for key, v in (("From Min", a), ("From Max", b), ("To Min", lo), ("To Max", hi)):
        r.inputs[key].default_value = v
    link(value, r.inputs["Value"])
    return r.outputs["Result"]


def bump(n, link, bsdf, height, strength, distance, below=None):
    bp = n.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength
    bp.inputs["Distance"].default_value = distance
    link(height, bp.inputs["Height"])
    if below is not None:
        link(below, bp.inputs["Normal"])
    link(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return bp.outputs["Normal"]


def foam(name, color, light):
    """Geschlossenporiger PE-Schaum: feine Zellen, matter Glanz, leicht fleckig."""
    m, n, link, b = material(name, color, 0.75, spec=0.35)
    co = n.new("ShaderNodeTexCoord").outputs["Object"]
    cells = n.new("ShaderNodeTexVoronoi")
    cells.inputs["Scale"].default_value = 13
    link(co, cells.inputs["Vector"])
    first = bump(n, link, b, cells.outputs["Distance"], 0.55, 0.035)
    bump(n, link, b, noise(n, link, co, 3.0, 8), 0.25, 0.05, first)
    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value, mix.inputs[7].default_value = (*color, 1), (*light, 1)
    link(remap(n, link, cells.outputs["Distance"], 0.0, 1.0, 0.1, 0.75), mix.inputs[0])
    link(mix.outputs[2], b.inputs["Base Color"])
    return m


def chrome():
    """Mattverchromt mit feinen Schleifspuren und Handhabungsspuren."""
    m, n, link, b = material("Chrom", (0.60, 0.605, 0.61), 0.25, metal=1)
    co = n.new("ShaderNodeTexCoord").outputs["Object"]
    smudge = noise(n, link, co, 0.9, 6)
    link(remap(n, link, smudge, 0.20, 0.34), b.inputs["Roughness"])
    grain = noise(n, link, co, 22, 3, (0.25, 1, 1))
    first = bump(n, link, b, grain, 0.10, 0.004)
    bump(n, link, b, noise(n, link, co, 1.6, 3), 0.10, 0.02, first)
    return m


def link_object(name, data):
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    return ob


def solid(name, shape, z0, z1, mat, bevel=0.0):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode = "2D", "BOTH"
    cu.extrude = (z1 - z0) / 2 - bevel
    cu.bevel_depth, cu.bevel_resolution, cu.offset = bevel, 3, -bevel
    for poly in getattr(shape, "geoms", [shape]):
        for ring in [poly.exterior, *poly.interiors]:
            pts = list(ring.coords)[:-1]
            sp = cu.splines.new("POLY")
            sp.points.add(len(pts) - 1)
            for q, (x, y) in zip(sp.points, pts, strict=True):
                q.co = (x, y, 0, 1)
            sp.use_cyclic_u = True
    ob = link_object(name, cu)
    ob.location.z = (z0 + z1) / 2
    cu.materials.append(mat)
    return ob


def wrench(path, mat):
    data = np.load(path)
    v, f = data["v"], data["f"]
    me = bpy.data.meshes.new("Schluessel")
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.ravel())
    me.loops.add(f.size)
    me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, f.size, 3))
    me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    me.update(calc_edges=True)
    me.materials.append(mat)
    # Umriss für Schatten und Tasche: von oben auf die Matte gelegt
    step = 0.06
    cells = {(round(x / step), round(y / step)) for x, y in v[:, :2]}
    outline = unary_union([box((i - .6) * step, (j - .6) * step, (i + .6) * step, (j + .6) * step)
                           for i, j in cells])
    big = max(getattr(outline, "geoms", [outline]), key=lambda g: g.area)
    big = Polygon(big.exterior).buffer(0.12, 16).buffer(-0.12, 16).simplify(0.01)
    return link_object("Schluessel", me), big


def end_mill(mat):
    """Dreischneider D10 für Schaumstoff: Spannuten, Rückenfase, Stirnschneiden."""
    seg, rows, flute = 360, 260, 3.9
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    u = (a * 3 / (2 * np.pi)) % 1.0
    # Querschnitt: Schneide bei u=0, Freifläche fällt ab, dann tiefe runde Nut
    core = 0.50
    prof = np.where(u < 0.07, 1.0, np.where(u < 0.30, 1.0 - 0.10 * ((u - 0.07) / 0.23), 0))
    w = np.clip((u - 0.30) / 0.70, 0, 1)
    groove = 0.90 - (0.90 - core) * np.sin(np.pi * np.minimum(w / 0.62, 1) / 2) ** 0.8
    rise = core + (1 - core) * np.clip((w - 0.62) / 0.38, 0, 1) ** 1.6
    prof = np.where(u >= 0.30, np.where(w < 0.62, groove, rise), prof)
    z = np.concatenate([np.linspace(0, flute + 0.8, rows), [LENGTH - 0.06, LENGTH]])
    run = np.clip((z - flute) / 0.7, 0, 1)
    run = run * run * (3 - 2 * run)
    rad = R * (prof[None] + (1 - prof[None]) * run[:, None])
    rad[-1] -= 0.06  # Fase am Schaftende
    ang = a[None] + np.minimum(z, flute + 0.8)[:, None] * math.tan(math.radians(30)) / R
    verts = np.stack([rad * np.cos(ang), rad * np.sin(ang),
                      np.repeat(z[:, None], seg, 1)], -1).reshape(-1, 3)
    faces = []
    for j in range(len(z) - 1):
        for i in range(seg):
            k = (i + 1) % seg
            faces.append((j * seg + i, j * seg + k, (j + 1) * seg + k, (j + 1) * seg + i))
    faces.append(tuple(reversed(range(seg))))
    faces.append(tuple(range((len(z) - 1) * seg, len(z) * seg)))
    me = bpy.data.meshes.new("Fraeser")
    me.from_pydata(verts.tolist(), [], faces)
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    me.set_sharp_from_angle(angle=math.radians(35))
    return link_object("Fraeser", me)


def crumbs(centre, mats):
    """Unregelmäßige Schaumstoffkrümel, die meisten liegen, ein paar fliegen."""
    random.seed(11)
    shapes = []
    for k in range(6):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
        ob = bpy.context.object
        for v in ob.data.vertices:
            p = v.co * 1.7 + Vector((k * 9, 0, 0))
            q = math.sin(p.x * 2.1) * math.cos(p.y * 2.7 + k) + math.sin(p.z * 3.1 + p.x)
            v.co *= 1 + 0.22 * q
        shapes.append(ob.data)
        bpy.data.objects.remove(ob)
    for _ in range(150):
        me = random.choice(shapes).copy()
        me.materials.append(mats[random.random() < 0.6])
        ob = link_object("Kruemel", me)
        size = random.uniform(0.025, 0.075)
        ob.scale = [size * random.uniform(0.6, 1.3) for _ in range(3)]
        ob.rotation_euler = [random.uniform(0, 6.3) for _ in range(3)]
        a, far = random.uniform(0, 2 * math.pi), 0.65 + abs(random.gauss(0, 1.3))
        fly = random.random() < 0.16
        ob.location = (centre[0] + far * math.cos(a), centre[1] + far * math.sin(a),
                       random.uniform(0.2, 1.3) if fly else size * 0.6)
        if not fly and not MAT.contains(Point(ob.location[:2])):
            bpy.data.objects.remove(ob)


def main():
    source, target = sys.argv[1:3]
    width = int(sys.argv[3]) if len(sys.argv) > 3 else 1920
    samples = int(sys.argv[4]) if len(sys.argv) > 4 else 400
    view = sys.argv[5] if len(sys.argv) > 5 else "bild"

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, 0.01
    c.use_denoising, c.max_bounces, c.volume_bounces = True, 8, 0
    c.caustics_reflective = c.caustics_refractive = False
    sc.render.resolution_x, sc.render.resolution_y = width, round(width * 9 / 16)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"

    black = foam("Schwarz", (0.008, 0.008, 0.009), (0.014, 0.014, 0.015))
    red = foam("Rot", (0.45, 0.006, 0.008), (0.62, 0.014, 0.013))
    metal = chrome()
    carbide, n, link, b = material("Hartmetall", (0.78, 0.78, 0.80), 0.17, metal=1)
    co = n.new("ShaderNodeTexCoord").outputs["Object"]
    bump(n, link, b, noise(n, link, co, 30, 2, (1, 1, 0.2)), 0.06, 0.003)
    table, n, link, b = material("Tisch", (0.02, 0.022, 0.026), 0.45)
    co = n.new("ShaderNodeTexCoord").outputs["Object"]
    link(remap(n, link, noise(n, link, co, 0.25, 6), 0.35, 0.6), b.inputs["Roughness"])

    tool, outline = wrench(source, metal)
    tool.location = HOVER

    # Tasche: Kontur mit 1 mm Luft, erster Umlauf zum Teil gefräst
    pocket = outline.buffer(0.1, 24).buffer(-R, 24).buffer(R, 24)
    if isinstance(pocket, MultiPolygon):
        pocket = max(pocket.geoms, key=lambda g: g.area)
    path = pocket.buffer(-R - 0.001, 24)
    path = max(getattr(path, "geoms", [path]), key=lambda g: g.area).exterior
    pts = list(path.coords)[:-1]
    # am Ringende rechts oben beginnen, der Fräser steht vorn auf dem Rückweg
    first = max(range(len(pts)), key=lambda i: -abs(pts[i][0] - 4.8) + (5 if pts[i][1] > 0 else 0))
    pts = pts[first:] + pts[:first]
    if LineString(pts[:40]).coords[-1][0] > pts[0][0]:
        pts = [pts[0], *reversed(pts[1:])]
    line = LineString(pts)
    done = LineString([line.interpolate(k / 1500 * CUT_SHARE, normalized=True)
                       for k in range(1501)])
    tip = done.coords[-1]
    cut = done.buffer(R, 32).intersection(pocket.buffer(0.01)).simplify(0.003)
    # Maulseite ist schon fertig ausgeräumt
    cut = unary_union([cut, pocket.intersection(box(-20, -9, -2, 9))]).buffer(0.002)
    rest = MAT.difference(cut)
    solid("Schwarz", rest, -BLACK, 0, black, 0.015)
    solid("Rot oben", rest, -DEPTH, -BLACK, red)
    solid("Rot unten", MAT, -(BLACK + RED), -DEPTH, red)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -(BLACK + RED)))
    bpy.context.object.data.materials.append(table)

    mill = end_mill(carbide)
    mill.location = (*tip, -DEPTH)
    mill.rotation_euler.z = 0.5
    crumbs(tip, (black, red))

    # Licht: ein Strahler (macht Strahl und Schatten), dazu schwach die Studio-Umgebung
    axis = HOVER.normalized()
    spot = bpy.data.lights.new("Strahler", "SPOT")
    spot.energy, spot.color, spot.shadow_soft_size = 1.9e7, (1.0, 0.94, 0.85), 2.2
    spot.spot_size, spot.spot_blend = 2 * math.atan(12.5 / 300), 0.35
    ob = link_object("Strahler", spot)
    ob.location = axis * 300
    ob.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    ob.scale = (1, 0.45, 1)
    # zwei schmale Lichtwannen: Glanzkanten auf Fräser und Schlüssel
    for place, size, power in (((-13, -17, 11), (7, 22), 3600), ((21, -9, 12), (2, 20), 2200),
                               ((2, -20, 40), (24, 3), 2200)):
        la = bpy.data.lights.new("Lichtwanne", "AREA")
        la.shape, la.size, la.size_y, la.energy = "RECTANGLE", *size, power
        box_light = link_object("Lichtwanne", la)
        box_light.location = place
        aim = Vector(place) - Vector((3, 0, 3))
        box_light.rotation_euler = aim.to_track_quat("Z", "Y").to_euler()
        box_light.visible_volume_scatter = False
    w = sc.world = bpy.data.worlds.new("Welt")
    w.use_nodes = True
    n, link = w.node_tree.nodes, w.node_tree.links.new
    env = n.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(STUDIO))
    mp, tc = n.new("ShaderNodeMapping"), n.new("ShaderNodeTexCoord")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(60))
    link(tc.outputs["Generated"], mp.inputs["Vector"])
    link(mp.outputs["Vector"], env.inputs["Vector"])
    link(env.outputs["Color"], n["Background"].inputs["Color"])
    lp, mul = n.new("ShaderNodeLightPath"), n.new("ShaderNodeMath")
    mul.operation, mul.inputs[1].default_value = "MULTIPLY_ADD", 0.75
    mul.inputs[2].default_value = 0.60
    link(lp.outputs["Is Glossy Ray"], mul.inputs[0])
    link(mul.outputs[0], n["Background"].inputs["Strength"])
    w.cycles_visibility.scatter = False  # der Dunst leuchtet nur im Strahl

    if view == "bild":
        # feiner Dunst: der Strahl wird sichtbar und der Schlüssel schattet ihn ab
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 8, 13))
        haze = bpy.context.object
        haze.scale = (70, 34, 33.9)
        m = bpy.data.materials.new("Dunst")
        m.use_nodes = True
        n = m.node_tree.nodes
        n.clear()
        sca, out = n.new("ShaderNodeVolumeScatter"), n.new("ShaderNodeOutputMaterial")
        sca.inputs["Density"].default_value = 0.009
        sca.inputs["Anisotropy"].default_value = 0.2
        m.node_tree.links.new(sca.outputs[0], out.inputs["Volume"])
        haze.data.materials.append(m)

    cam = bpy.data.cameras.new("Kamera")
    camera = link_object("Kamera", cam)
    sc.camera = camera
    if view == "bild":
        loc, look, cam.lens, stop = Vector((5.5, -36, 32)), Vector((-0.4, 1.5, 2.1)), 46, 0.25
        focus = Vector((*tip, 0.5))
    else:  # Nahaufnahme des Schlüssels zum Prüfen
        loc, look, cam.lens, stop = HOVER + Vector((4, -26, 24)), HOVER, 50, 5
        focus = look
    camera.location = loc
    camera.rotation_euler = (loc - look).to_track_quat("Z", "Y").to_euler()
    cam.dof.use_dof, cam.dof.aperture_fstop = True, stop
    cam.dof.focus_distance = (focus - loc).length
    sc.render.filepath = str(Path(target).resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
