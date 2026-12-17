"""Skyirs: Blender 4.x ile prosedurel 3B ucak -> ustten gorunumlu sprite (Raptor benzeri on-render gorunum, OZGUN modeller).
Kullanim: blender -b --factory-startup -P aircraft.py -- specs.json cikti_klasoru ucak_id [ucak_id ...]
Cikti: <out>/sprite_<id>.png (256, seffaf), sprite128_<id>.png, preview_<id>.png (ggolgeli), sheet.jpg (karsilastirma sayfasi)
Silüetler tools/blender/specs.json (gen_art_v3.A tablosu: gercek olcekli kanat/govde/kuyruk planlari). Hicbir mevcut oyunun varligi kullanilmaz."""
import bpy, bmesh, math, json, sys, os
from mathutils import Vector
import numpy as np

S = 0.1            # spec birimi -> metre
CY = 16.0          # spec uzunlugunun merkezi
RES = 384          # preview cozunurlugu
ORTHO = 3.5        # tum ucaklarda ayni olcek (m)
TILT = 17.0        # kamera yatisi (derece)


def lin(h):
    c = [int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    return tuple(v ** 2.2 for v in c) + (1.0,)


def P(x, y, z=0.0):
    return (x * S, (CY - y) * S, z * S)


def new_obj(name, verts, faces, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if smooth:
        for f in bm.faces:
            f.smooth = True
    bm.to_mesh(me)
    bm.free()
    return ob


def interp_w(poly, y):
    pts = sorted(poly, key=lambda p: p[1])
    if y <= pts[0][1]:
        return pts[0][0]
    for a, b in zip(pts, pts[1:]):
        if a[1] <= y <= b[1]:
            t = (y - a[1]) / max(1e-6, b[1] - a[1])
            return a[0] + (b[0] - a[0]) * t
    return pts[-1][0]


def fuselage(body):
    ys = [p[1] for p in body]
    y0, y1 = min(ys), max(ys)
    M = 18
    N = 44
    verts, faces = [], []
    for i in range(N + 1):
        t = i / N
        t = 0.5 - 0.5 * math.cos(math.pi * t)      # uc kisimlarda daha sik
        y = y0 + (y1 - y0) * t
        w = max(0.0, interp_w(body, y))
        for j in range(M):
            a = 2 * math.pi * j / M
            z = math.sin(a) * w * 0.95
            if z < 0:
                z *= 0.8
            verts.append(P(math.cos(a) * w, y, z + w * 0.05))
    for i in range(N):
        for j in range(M):
            a, b = i * M + j, i * M + (j + 1) % M
            faces.append((a, b, b + M, a + M))
    return new_obj("fuselage", verts, faces, smooth=True), y0, y1


def slab(name, poly, t_root, t_tip, dihedral=0.0, mirror=True):
    xs = [abs(p[0]) for p in poly]
    xmin, xmax = min(xs), max(xs)
    objs = []
    for sgn in ((1, -1) if mirror else (1,)):
        verts = []
        n = len(poly)
        for (x, y) in poly:
            fr = (abs(x) - xmin) / max(1e-6, xmax - xmin)
            t = t_root + (t_tip - t_root) * fr
            z0 = dihedral * abs(x)
            verts.append(P(sgn * x, y, z0 + t * 0.6))
        for (x, y) in poly:
            fr = (abs(x) - xmin) / max(1e-6, xmax - xmin)
            t = t_root + (t_tip - t_root) * fr
            z0 = dihedral * abs(x)
            verts.append(P(sgn * x, y, z0 - t * 0.4))
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
        objs.append(new_obj(name + ("_r" if sgn > 0 else "_l"), verts, faces, smooth=False))
    return objs, xmin, xmax


def fin(tail, body_y1, h=4.2):
    ys = [p[1] for p in tail]
    r0 = min(ys) - 1.2
    r1 = min(max(ys) + 0.4, body_y1 - 0.2)
    base = 1.2
    pts = [(r0, base), (r1, base), (r1 - 0.5, base + h), (r1 - 2.6, base + h * 0.96)]
    t = 0.18
    verts = [(-t * S, (CY - y) * S, z * S) for (y, z) in pts] + [(t * S, (CY - y) * S, z * S) for (y, z) in pts]
    n = 4
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return new_obj("fin", verts, faces)


def canopy(can, body):
    xs = [p[0] for p in can]
    ys = [p[1] for p in can]
    cw = max(xs)
    cl = (max(ys) - min(ys)) / 2.0
    cy = (max(ys) + min(ys)) / 2.0
    w = interp_w(body, cy)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=14, radius=1.0, location=(0, (CY - cy) * S, (w * 0.62) * S))
    ob = bpy.context.active_object
    ob.name = "canopy"
    ob.scale = (cw * 0.95 * S, cl * S * 1.05, cw * 1.0 * S)
    bpy.ops.object.shade_smooth()
    return ob


def spinner(body, prop_r=5.6):
    y0 = min(p[1] for p in body)
    w = interp_w(body, y0 + 1.4)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=max(w, 1.0) * 0.95 * S, radius2=0.0, depth=2.6 * S,
                                    location=(0, (CY - (y0 + 1.4 - 1.3)) * S, w * 0.05 * S), rotation=(math.radians(-90), 0, 0))
    sp = bpy.context.active_object
    sp.name = "spinner"
    bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=prop_r * S, fill_type='NGON',
                                      location=(0, (CY - (y0 + 1.4)) * S, w * 0.05 * S), rotation=(math.radians(90), 0, 0))
    disc = bpy.context.active_object
    disc.name = "propdisc"
    return sp, disc


def wing_top_z(x, t_root, t_tip, xmin, xmax, dih):
    fr = (abs(x) - xmin) / max(1e-6, xmax - xmin)
    t = t_root + (t_tip - t_root) * fr
    return dih * abs(x) + t * 0.6


def disc(name, x, y, z, r, color, depth=0.05):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r * S, depth=depth * S, location=(x * S, (CY - y) * S, z * S))
    ob = bpy.context.active_object
    ob.name = name
    ob.data.materials.append(flat_mat(name + "_m", color))
    return ob


# ---------------- malzemeler ----------------
def flat_mat(name, color, rough=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    return m


def paint_mat(name, base, hi, lo, camo, rough=0.38, metal=0.22):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    for k in ("Specular IOR Level",):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = 0.6
    tc = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.4 if camo else 9.0
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.6
    links.new(tc.outputs["Object"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    if camo:
        ramp.color_ramp.interpolation = 'CONSTANT'
        c0, c1 = lin(camo[0]), lin(camo[1])
        el = ramp.color_ramp.elements
        el[0].position = 0.0
        el[0].color = base
        el[1].position = 0.46
        el[1].color = c0
        e3 = el.new(0.68)
        e3.color = c1
    else:
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[0].color = base
        ramp.color_ramp.elements[1].position = 0.65
        ramp.color_ramp.elements[1].color = hi
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    # panel cizgileri
    brick = nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 2.6
    brick.inputs["Mortar Size"].default_value = 0.012
    brick.inputs["Brick Width"].default_value = 0.8
    brick.inputs["Row Height"].default_value = 0.35
    brick.inputs["Color1"].default_value = (1, 1, 1, 1)
    brick.inputs["Color2"].default_value = (1, 1, 1, 1)
    brick.inputs["Mortar"].default_value = (0, 0, 0, 1)
    links.new(tc.outputs["Object"], brick.inputs["Vector"])
    mul = nodes.new("ShaderNodeMix")
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs["Factor"].default_value = 1.0
    links.new(ramp.outputs["Color"], mul.inputs["A"])
    links.new(brick.outputs["Color"], mul.inputs["B"])
    links.new(mul.outputs["Result"], bsdf.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.01
    links.new(brick.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def glass_mat():
    m = bpy.data.materials.new("glass")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.02, 0.08, 0.16, 1)
    b.inputs["Roughness"].default_value = 0.04
    b.inputs["Metallic"].default_value = 0.4
    return m


def prop_mat():
    m = bpy.data.materials.new("propblur")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.55, 0.57, 0.6, 1)
    b.inputs["Alpha"].default_value = 0.16
    b.inputs["Roughness"].default_value = 0.8
    return m


# ---------------- sahne ----------------
def setup_scene(size, shadow):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.render.resolution_x = size
    sc.render.resolution_y = size
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.62, 0.7, 0.8, 1)
    bg.inputs["Strength"].default_value = 0.85
    sc.world = w
    sun = bpy.data.lights.new("sun", 'SUN')
    sun.energy = 3.6
    sun.angle = math.radians(5)
    so = bpy.data.objects.new("sun", sun)
    bpy.context.scene.collection.objects.link(so)
    d = Vector((0.55, -0.35, -0.75)).normalized()       # ust-soldan, saga-asagi
    so.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.cameras.new("cam")
    cam.type = 'ORTHO'
    cam.ortho_scale = ORTHO
    co = bpy.data.objects.new("cam", cam)
    bpy.context.scene.collection.objects.link(co)
    t = math.radians(TILT)
    co.location = (0, -12 * math.sin(t), 12 * math.cos(t))
    co.rotation_euler = (t, 0, 0)
    sc.camera = co
    if shadow:
        bpy.ops.mesh.primitive_plane_add(size=30, location=(0.0, 0.0, -1.1))
        pl = bpy.context.active_object
        pl.is_shadow_catcher = True


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def build_aircraft(ac, spec):
    base, hi, lo, acc = (lin(c) for c in spec["cols"])
    paint = paint_mat("paint_" + ac, base, hi, lo, spec.get("camo"))
    paint_wing = paint_mat("paintw_" + ac, base, hi, lo, spec.get("camo"))
    fus, y0, y1 = fuselage(spec["body"])
    fus.data.materials.append(paint)
    # govde ustu hafif sirt cizgisi: yok; kanat
    objs = []
    wings, wx0, wx1 = slab("wing", spec["wing"], 1.25, 0.45, dihedral=0.05)
    for w in wings:
        w.data.materials.append(paint_wing)
        objs.append(w)
    if "strake" in spec:
        st, _, _ = slab("strake", spec["strake"], 0.5, 0.3)
        for s_ in st:
            s_.data.materials.append(paint_wing)
    if "canard" in spec:
        cn, _, _ = slab("canard", spec["canard"], 0.4, 0.25)
        for s_ in cn:
            s_.data.materials.append(paint_wing)
    if "nacelle" in spec:
        pass
    tl, _, _ = slab("tail", spec["tail"], 0.55, 0.28, dihedral=0.0)
    for tt in tl:
        tt.data.materials.append(paint)
    f = fin(spec["tail"], y1)
    f.data.materials.append(paint)
    c = canopy(spec["canopy"], spec["body"])
    c.data.materials.append(glass_mat())
    if spec.get("prop"):
        sp, dc = spinner(spec["body"])
        sp.data.materials.append(flat_mat("spin", lin("#2c3238"), 0.3))
        dc.data.materials.append(prop_mat())
        dc.data.materials[0].blend_method = 'BLEND' if hasattr(dc.data.materials[0], "blend_method") else None
    # kanat isaretleri: ozgun filo amblemi (halka)
    my = 17.0
    for sgn in (1, -1):
        mx = 8.4
        tz = wing_top_z(mx, 1.25, 0.45, wx0, wx1, 0.05) + 0.03
        disc("mk_o_%d" % sgn, sgn * mx, my, tz, 2.7, acc)
        disc("mk_i_%d" % sgn, sgn * mx, my, tz + 0.03, 1.7, lin("#f2eee0"))
        disc("mk_c_%d" % sgn, sgn * mx, my, tz + 0.06, 0.8, acc)
    # burun bandi
    return fus


def composite_preview(sprite_arr_list):
    pass


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    specs = json.load(open(args[0]))
    out = args[1]
    ids = args[2:]
    os.makedirs(out, exist_ok=True)
    previews = []
    for ac in ids:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        setup_scene(256, shadow=False)
        build_aircraft(ac, specs[ac])
        render(os.path.join(out, "sprite_%s.png" % ac))
        # golge yakalayicili onizleme
        bpy.ops.wm.read_factory_settings(use_empty=True)
        setup_scene(RES, shadow=True)
        build_aircraft(ac, specs[ac])
        render(os.path.join(out, "prev_raw_%s.png" % ac))
        img = bpy.data.images.load(os.path.join(out, "sprite_%s.png" % ac))
        img.scale(128, 128)
        img.filepath_raw = os.path.join(out, "sprite128_%s.png" % ac)
        img.file_format = 'PNG'
        img.save()
        raw = bpy.data.images.load(os.path.join(out, "prev_raw_%s.png" % ac))
        raw.colorspace_settings.name = 'Non-Color'
        px = np.array(raw.pixels[:], dtype=np.float32).reshape(RES, RES, 4)
        previews.append(px)
    # karsilastirma sayfasi: deniz zemini uzerine
    n = len(previews)
    cols = 2 if n > 1 else 1
    rows = (n + cols - 1) // cols
    H, W = rows * RES, cols * RES
    yy, xx = np.mgrid[0:H, 0:W]
    rng = np.random.default_rng(3)
    sea = np.zeros((H, W, 3), dtype=np.float32)
    sea[..., 0] = 0.13 + 0.03 * np.sin(xx / 29.0 + yy / 41.0)
    sea[..., 1] = 0.36 + 0.04 * np.sin(xx / 23.0 - yy / 37.0)
    sea[..., 2] = 0.42 + 0.04 * np.sin(xx / 31.0 + yy / 19.0)
    sea += (rng.random((H, W, 1)).astype(np.float32) - 0.5) * 0.035
    sheet = np.zeros((H, W, 4), dtype=np.float32)
    for i, px in enumerate(previews):
        r, c = divmod(i, cols)
        # blender piksel satirlari alttan baslar: sayfa da ayni duzende
        rr = rows - 1 - r
        a = px[..., 3:4]
        bg = sea[rr * RES:(rr + 1) * RES, c * RES:(c + 1) * RES]
        sheet[rr * RES:(rr + 1) * RES, c * RES:(c + 1) * RES, :3] = bg * (1 - a) + px[..., :3] * a
    sheet[..., 3] = 1.0
    out_img = bpy.data.images.new("sheet", W, H, alpha=False)
    out_img.colorspace_settings.name = 'Non-Color'
    out_img.pixels = sheet.ravel().tolist()
    out_img.filepath_raw = os.path.join(out, "sheet.jpg")
    out_img.file_format = 'JPEG'
    out_img.save()
    print("TAMAM:", ids, "->", out)


main()
