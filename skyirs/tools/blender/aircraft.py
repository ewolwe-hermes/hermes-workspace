"""Skyirs v4: GERCEK OLCULU (metre tabanli) parametrik ucak modelleri -> ustten gorunumlu sprite (OZGUN modeller).
Kullanim: blender -b --factory-startup -P aircraft.py -- [specs.json] cikti_klasoru ucak_id [ucak_id ...] [--no-compare] [--no-sheet]
  (specs.json artik kullanilmaz, geriye uyum icin kabul edilir; olculer asagidaki REAL tablosunda, metre cinsinden)
Cikti: sprite_<id>.png (256, seffaf), sprite128_<id>.png, prev_raw_<id>.png (golgeli onizleme), sheet.jpg,
       compare_<id>.jpg (referans plan | referans+siluet bindirme | kendi siluetimiz)
Tum ucaklarda ayni olcek: 256 px = 13 m. Hicbir mevcut oyunun varligi kullanilmaz; referans gorseller yalnizca olcu icin okunur.
Koordinat: y = burundan (spinner ucu) geriye dogru metre, x = sag yari aciklik, z = tahrik ekseninden yukari. Dunya: Y = L/2 - y."""
import bpy, bmesh, math, json, sys, os
import numpy as np
from mathutils import Vector

ORTHO = 13.0          # 256 px = 13 m  -> tum ucaklarda sabit px/m
TILT = 12.0           # sprite kamera yatisi (derece)
RES = 512             # onizleme (sheet) hucresi, ayni 13 m cerceve
REFS = os.path.expanduser("~/.hermes/cache/scratch/refs")
SPITDL = os.path.expanduser("~/.hermes/cache/scratch/spitdl")
ORDER = ["spitfire", "bf109", "p51", "zero"]

# ---------------------------------------------------------------- GERCEK OLCULER (metre)
# fus: (y, yari_genislik, ust_z, alt_z, kesit_ussu)   wing/tail: bkz. planform()
REAL = {
    "p51": dict(
        L=9.83, prop_d=3.40, blades=4,
        fus=[(0.50, .28, .26, -.26, 2.2), (1.0, .37, .42, -.42, 2.2), (2.0, .42, .52, -.50, 2.3), (3.2, .44, .58, -.60, 2.4),
             (4.4, .45, .52, -.70, 2.5), (5.4, .43, .50, -.70, 2.5), (6.4, .34, .48, -.52, 2.4), (7.2, .23, .42, -.38, 2.3),
             (7.9, .16, .37, -.26, 2.2), (8.8, .08, .32, -.14, 2.2), (9.6, .04, .26, -.08, 2.2), (9.83, .025, .23, -.05, 2.2)],
        wing=dict(half=5.64, x0=.45, le0=2.85, cr=2.58, ct=1.14, le_sw=.36, tr=.94, tn=3.0, anchor=.5, tc0=.15, tc1=.10,
                  dih=5.0, wz=-.30, fil_len=.7, fil_le=.25, fil_te=.45, wb=.42),
        tail=dict(half=2.01, x0=.12, le0=7.80, cr=1.20, ct=.90, le_sw=.25, tr=.88, tn=2.6, anchor=.5, tc0=.10, tc1=.07, dih=0.0, wz=.12),
        fin=dict(y_le0=6.9, z0=.42, y_le1=8.75, y_te1=9.50, y_te0=9.78, h=1.55, rnd=.25, bulge=0.0, th=.10),
        canopy=dict(y0=3.64, y1=6.19, w=.38, h=.40, peak=.42, frames=(.12, .45, .78), base=.92),
        exh=dict(ys=[1.30, 1.55, 1.80, 2.05, 2.30, 2.55], zf=.30),
        bands=[(.50, .62, "#26292d", .8)],
        paint=dict(base="#bcc3c8", alt="#a8b0b6", metal=.85, rough=.24, cs=1.1, glare=(1.0, 3.55, .30), mottle=None),
        spin="#aeb5ba", ring="#c8372d",
        ylines=[1.4, 3.55, 6.25, 7.6], guns=[], bulges=[], ring_xf=.58),
    "bf109": dict(
        L=8.64, prop_d=3.00, blades=3,
        fus=[(0.42, .17, .18, -.18, 2.2), (0.8, .26, .30, -.28, 2.2), (1.4, .35, .42, -.40, 2.3), (2.2, .41, .48, -.42, 2.4),
             (3.0, .435, .54, -.40, 2.5), (3.9, .42, .52, -.38, 2.5), (4.5, .32, .46, -.32, 2.4), (5.0, .24, .42, -.26, 2.3),
             (6.0, .15, .37, -.20, 2.2), (7.0, .10, .33, -.13, 2.2), (8.0, .06, .29, -.08, 2.2), (8.64, .03, .26, -.05, 2.2)],
        wing=dict(half=4.935, x0=.42, le0=1.81, cr=2.07, ct=.90, le_sw=.22, tr=.965, tn=5.0, anchor=.55, tc0=.14, tc1=.09,
                  dih=5.5, wz=-.30, fil_len=.4, fil_le=.08, fil_te=.15, wb=.42),
        tail=dict(half=1.50, x0=.08, le0=7.10, cr=.85, ct=.80, le_sw=.0, tr=.93, tn=5.0, anchor=.5, tc0=.08, tc1=.06, dih=0.0, wz=.15),
        fin=dict(y_le0=6.9, z0=.30, y_le1=7.95, y_te1=8.35, y_te0=8.55, h=1.05, rnd=.2, bulge=0.0, th=.09),
        canopy=dict(y0=2.68, y1=3.97, w=.31, h=.31, peak=.45, frames=(.15, .35, .55, .78), base=.90),
        exh=dict(ys=[0.95, 1.12, 1.29, 1.46, 1.63, 1.80], zf=.20),
        bands=[(.46, .60, "#1e2226", .8), (.60, .98, "#e1bd2e", .1)],
        paint=dict(base="#6d786a", alt="#3f4e39", metal=.25, rough=.38, cs=1.0, glare=None, mottle="#56664f"),
        spin="#3a4235", ring="#efeadb",
        ylines=[1.3, 2.65, 4.0, 6.2], guns=[(2.15, .30)], bulges=[(2.15, .36)], ring_xf=.62,
        struts=True),
    "zero": dict(
        L=9.06, prop_d=2.90, blades=3,
        fus=[(0.45, .26, .26, -.26, 2.2), (0.62, .54, .54, -.54, 2.0), (1.35, .58, .58, -.58, 2.0), (1.6, .50, .56, -.50, 2.3),
             (2.2, .50, .62, -.56, 2.4), (3.2, .50, .70, -.58, 2.5), (4.4, .45, .66, -.52, 2.5), (5.2, .38, .56, -.44, 2.4),
             (6.0, .33, .46, -.32, 2.3), (7.2, .21, .34, -.20, 2.2), (8.3, .11, .28, -.10, 2.2), (9.06, .04, .22, -.04, 2.2)],
        wing=dict(half=6.0, x0=.5, le0=1.72, cr=2.50, ct=1.20, le_sw=.25, tr=.87, tn=2.0, anchor=.5, tc0=.15, tc1=.09,
                  dih=4.0, wz=-.30, fil_len=.8, fil_le=.22, fil_te=.30, wb=.5),
        tail=dict(half=2.20, x0=.10, le0=6.75, cr=1.45, ct=.80, le_sw=.60, tr=.62, tn=2.0, anchor=.5, tc0=.09, tc1=.07, dih=0.0, wz=.10),
        fin=dict(y_le0=7.2, z0=.30, y_le1=8.25, y_te1=8.55, y_te0=8.75, h=1.15, rnd=.3, bulge=0.0, th=.09),
        canopy=dict(y0=2.17, y1=4.71, w=.34, h=.36, peak=.35, frames=(.12, .30, .50, .70, .88), base=.92),
        exh=None,
        bands=[(.56, .72, "#1d2024", .8), (1.18, 1.30, "#2a2e31", .6)],
        paint=dict(base="#aab3a0", alt="#9ca696", metal=.2, rough=.4, cs=.8, glare=None, mottle=None),
        spin="#8a8c86", ring="#d9a02a",
        ylines=[1.5, 2.15, 4.75, 6.6], guns=[(2.35, .30)], bulges=[], ring_xf=.55, mgs=True),
    "spitfire": dict(
        L=9.12, prop_d=3.30, blades=3,
        fus=[(0.45, .17, .17, -.17, 2.2), (0.9, .28, .33, -.28, 2.3), (1.6, .34, .44, -.36, 2.3), (2.6, .38, .50, -.40, 2.4),
             (3.6, .42, .57, -.42, 2.5), (4.4, .41, .55, -.42, 2.5), (5.2, .36, .48, -.38, 2.4), (6.2, .28, .40, -.30, 2.3),
             (7.2, .19, .34, -.22, 2.2), (8.1, .11, .30, -.14, 2.2), (8.8, .06, .28, -.07, 2.2), (9.12, .03, .26, -.04, 2.2)],
        wing=dict(ellipse=True, half=5.615, c0=2.55, qc=3.74, x0=.40, tc0=.13, tc1=.07, dih=6.0, wz=-.28,
                  fil_len=.7, fil_le=.10, fil_te=.28, wb=.40),
        tail=dict(half=1.60, x0=.10, le0=7.40, cr=1.30, ct=.70, le_sw=.55, tr=.55, tn=2.0, anchor=.45, tc0=.09, tc1=.06, dih=0.0, wz=.12),
        fin=dict(y_le0=6.6, z0=.34, y_le1=8.25, y_te1=8.85, y_te0=9.00, h=1.30, rnd=.6, bulge=.10, th=.09),
        canopy=dict(y0=3.00, y1=4.20, w=.30, h=.30, peak=.40, frames=(.15, .5, .85), base=.92),
        exh=dict(ys=[1.05, 1.28, 1.51, 1.74, 1.97, 2.20], zf=.25),
        bands=[(.50, .62, "#25292b", .8)],
        paint=dict(base="#465a3b", alt="#74806f", metal=.2, rough=.38, cs=.7, glare=None, mottle=None),
        spin="#2c302c", ring="#d8c35a",
        ylines=[1.8, 3.0, 4.25, 7.2], guns=[(1.9, .30), (3.0, .30)], bulges=[(2.2, .38)], ring_xf=.60),
}

REFSPEC = {   # referans plan gorselleri: dosya, px/m, eksen x px, burun y px
    "p51": dict(file=os.path.join(REFS, "p51_plan.png"), ppm=125.0, cx=745, ny=12),
    "bf109": dict(file=os.path.join(REFS, "bf109_plan.png"), ppm=127.0, cx=655, ny=52),
    "zero": dict(file=os.path.join(REFS, "zero_plan.png"), ppm=99.5, cx=250, ny=3),
    "spitfire": dict(file=os.path.join(SPITDL, "spit_top.jpg"), ppm=124.7, cx=750, ny=60, photo=True),
}


def lin(h):
    c = [int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    return tuple(v ** 2.2 for v in c) + (1.0,)


# ---------------------------------------------------------------- yardimcilar
def pchip(xs, ys, x):
    xs = np.asarray(xs, float)
    ys = np.asarray(ys, float)
    h = np.diff(xs)
    d = np.diff(ys) / h
    n = len(xs)
    m = np.zeros(n)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1 = 2 * h[i] + h[i - 1]
            w2 = h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    x = min(max(x, xs[0]), xs[-1])
    i = int(np.clip(np.searchsorted(xs, x) - 1, 0, n - 2))
    t = (x - xs[i]) / h[i]
    h00 = 2 * t ** 3 - 3 * t ** 2 + 1
    h10 = t ** 3 - 2 * t ** 2 + t
    h01 = -2 * t ** 3 + 3 * t ** 2
    h11 = t ** 3 - t ** 2
    return h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1]


class Ctx:
    L = 10.0


def W(x, y, z):
    return (x, Ctx.L / 2.0 - y, z)


def make_obj(name, verts, faces, uv=None, smooth=True, recalc=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if uv is not None:
        layer = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            for li in poly.loop_indices:
                layer.data[li].uv = uv[me.loops[li].vertex_index]
    bm = bmesh.new()
    bm.from_mesh(me)
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = smooth
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def loft(name, rings, uvs=None, caps=(True, True), smooth=True):
    nr, k = len(rings), len(rings[0])
    verts = [p for r in rings for p in r]
    faces = []
    for i in range(nr - 1):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k
            faces.append((a, b, b + k, a + k))
    if caps[0]:
        faces.append(tuple(range(k)))
    if caps[1]:
        faces.append(tuple(range((nr - 1) * k + k - 1, (nr - 1) * k - 1, -1)))
    uv = None
    if uvs is not None:
        uv = [uvs[i][j] for i in range(nr) for j in range(k)]
    return make_obj(name, verts, faces, uv, smooth)


def bevel(ob, w=0.03, seg=2):
    md = ob.modifiers.new("bev", 'BEVEL')
    md.width = w
    md.segments = seg
    md.limit_method = 'ANGLE'


def cyl_between(name, p0, p1, r, mat, verts=12):
    a, b = Vector(p0), Vector(p1)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d.length, location=(a + b) / 2)
    ob = bpy.context.active_object
    ob.name = name
    ob.rotation_euler = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
    ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return ob


# ---------------------------------------------------------------- malzemeler
def flat_mat(name, color, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def alpha_mat(name, color, alpha, rough=0.8):
    m = flat_mat(name, color, rough)
    m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = alpha
    return m


def glass_mat():
    m = bpy.data.materials.new("glass")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.03, 0.10, 0.17, 1)
    b.inputs["Roughness"].default_value = 0.05
    b.inputs["Metallic"].default_value = 0.45
    return m


def line_texture(name, kind, wp):
    """Kanat/kuyruk UV (u=kiris orani s, v=aciklik orani t) uzerine ince, SEYREK panel cizgileri. 1=cizgi."""
    Wd, Hd = 1024, 512
    a = np.zeros((Hd, Wd), np.float32)
    lw = 2

    def vline(s, t0, t1):
        c = int(s * (Wd - 1))
        a[int(t0 * Hd):int(t1 * Hd), max(0, c - lw // 2):c + lw // 2 + 1] = 1

    def hline(t, s0, s1):
        r = int(t * (Hd - 1))
        a[max(0, r - 1):r + 2, int(s0 * Wd):int(s1 * Wd)] = 1

    if kind == "wing":
        h = wp.get("hinge", .72)
        vline(h, .30, .965)                       # flap + kanatcik mentese cizgisi
        hline(.36, h, 1.0)                        # flap/kanatcik siniri
        hline(.965, h, 1.0)
        hline(.10, h, 1.0)
        vline(.30, .12, .88)                      # lonjeron paneli
        for (t0, t1) in ((.20, .26), (.52, .58)): # iki erisim paneli
            hline(t0, .36, .56)
            hline(t1, .36, .56)
            vline(.36, t0, t1)
            vline(.56, t0, t1)
    else:
        vline(.62, .08, .97)                      # irtifa dumeni mentesesi
        hline(.97, .62, 1.0)
    img = bpy.data.images.new(name, Wd, Hd)
    img.colorspace_settings.name = 'Non-Color'
    px = np.zeros((Hd, Wd, 4), np.float32)
    px[..., 0] = px[..., 1] = px[..., 2] = a
    px[..., 3] = 1.0
    img.pixels = px.ravel().tolist()
    return img


def paint_mat(name, sp, ac, tex=None, ylines=(), glare=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = sp["metal"]
    bsdf.inputs["Roughness"].default_value = sp["rough"]
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.6
    if "Coat Weight" in bsdf.inputs and sp["metal"] < 0.5:
        bsdf.inputs["Coat Weight"].default_value = 0.25
        bsdf.inputs["Coat Roughness"].default_value = 0.15
    tc = nodes.new("ShaderNodeTexCoord")
    mp = nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 0.55, 1.0)
    links.new(tc.outputs["Object"], mp.inputs["Vector"])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = sp["cs"]
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.55
    links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = 'CONSTANT'
    el = ramp.color_ramp.elements
    el[0].position = 0.0
    el[0].color = lin(sp["base"])
    el[1].position = 0.52
    el[1].color = lin(sp["alt"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    col = ramp.outputs["Color"]
    if sp.get("mottle"):
        n2 = nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = 7.0
        n2.inputs["Detail"].default_value = 3.0
        links.new(tc.outputs["Object"], n2.inputs["Vector"])
        r2 = nodes.new("ShaderNodeValToRGB")
        r2.color_ramp.interpolation = 'CONSTANT'
        r2.color_ramp.elements[0].position = 0.0
        r2.color_ramp.elements[0].color = (0, 0, 0, 1)
        r2.color_ramp.elements[1].position = 0.60
        r2.color_ramp.elements[1].color = (1, 1, 1, 1)
        links.new(n2.outputs["Fac"], r2.inputs["Fac"])
        mx = nodes.new("ShaderNodeMixRGB")
        mx.inputs["Color2"].default_value = lin(sp["mottle"])
        links.new(r2.outputs["Color"], mx.inputs["Fac"])
        links.new(col, mx.inputs["Color1"])
        col = mx.outputs["Color"]
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Object"], sep.inputs["Vector"])

    def math(op, a=None, b=None):
        n = nodes.new("ShaderNodeMath")
        n.operation = op
        if a is not None:
            if isinstance(a, (int, float)):
                n.inputs[0].default_value = a
            else:
                links.new(a, n.inputs[0])
        if b is not None:
            if isinstance(b, (int, float)):
                n.inputs[1].default_value = b
            else:
                links.new(b, n.inputs[1])
        return n.outputs[0]

    mask = None
    if tex is not None:
        it = nodes.new("ShaderNodeTexImage")
        it.image = tex
        it.extension = 'EXTEND'
        it.interpolation = 'Linear'
        mask = it.outputs["Color"]
        sepc = nodes.new("ShaderNodeSeparateColor")
        links.new(mask, sepc.inputs["Color"])
        mask = sepc.outputs["Red"]
    for y in ylines:
        d = math("ABSOLUTE", math("SUBTRACT", sep.outputs["Y"], Ctx.L / 2.0 - y))
        lt = math("LESS_THAN", d, 0.009)
        mask = lt if mask is None else math("MAXIMUM", mask, lt)
    if mask is not None:
        mm = nodes.new("ShaderNodeMixRGB")
        mm.inputs["Color2"].default_value = (0.02, 0.02, 0.025, 1)
        links.new(math("MULTIPLY", mask, 0.5), mm.inputs["Fac"])
        links.new(col, mm.inputs["Color1"])
        col = mm.outputs["Color"]
    if glare:
        y0, y1, hw = glare
        yv = sep.outputs["Y"]
        g = math("MULTIPLY", math("GREATER_THAN", yv, Ctx.L / 2.0 - y1), math("LESS_THAN", yv, Ctx.L / 2.0 - y0))
        g = math("MULTIPLY", g, math("LESS_THAN", math("ABSOLUTE", sep.outputs["X"]), hw))
        g = math("MULTIPLY", g, math("GREATER_THAN", sep.outputs["Z"], 0.28))
        gm = nodes.new("ShaderNodeMixRGB")
        gm.inputs["Color2"].default_value = lin("#4c5238")
        links.new(math("MULTIPLY", g, 0.9), gm.inputs["Fac"])
        links.new(col, gm.inputs["Color1"])
        col = gm.outputs["Color"]
    links.new(col, bsdf.inputs["Base Color"])
    return m


# ---------------------------------------------------------------- govde / kanat / kuyruk
def fus_at(sp, y):
    t = sp["fus"]
    ys = [r[0] for r in t]
    return (pchip(ys, [r[1] for r in t], y), pchip(ys, [r[2] for r in t], y),
            pchip(ys, [r[3] for r in t], y), pchip(ys, [r[4] for r in t], y))


def fus_ring(sp, y, scale=1.0, M=28):
    w, zt, zb, n = fus_at(sp, y)
    pts = []
    for j in range(M):
        a = 2 * math.pi * j / M
        c, s = math.cos(a), math.sin(a)
        e = 2.0 / n
        x = w * math.copysign(abs(c) ** e, c) * scale
        z = (zt * abs(s) ** e if s > 0 else zb * abs(s) ** e) * scale
        pts.append(W(x, y, z))
    return pts


def build_fuselage(sp, mat):
    y0, y1 = sp["fus"][0][0], sp["fus"][-1][0]
    ts = 0.5 - 0.5 * np.cos(np.pi * np.linspace(0, 1, 72))
    rings = [fus_ring(sp, y0 + (y1 - y0) * t) for t in ts]
    ob = loft("fuselage", rings)
    ob.data.materials.append(mat)
    return ob


def planform(P, x):
    """x >= 0 (m). Doner (le_y, te_y) burundan metre. Kok/uc kiris, supurme, kok fileto ve uc sekli parametrik."""
    x = abs(x)
    if P.get("ellipse"):
        c = P["c0"] * math.sqrt(max(0.0, 1 - (x / P["half"]) ** 2))
        c = max(c, 0.03)
        le, te = P["qc"] - 0.25 * c, P["qc"] + 0.75 * c
    else:
        t = (x - P["x0"]) / (P["half"] - P["x0"])
        le = P["le0"] + P["le_sw"] * t
        te = P["le0"] + P["cr"] + (P["ct"] - P["cr"] + P["le_sw"]) * t
        if t > P["tr"]:
            u = min(1.0, (t - P["tr"]) / (1 - P["tr"]))
            n = P["tn"]
            f = max((1 - u ** n) ** (1.0 / n), 0.02)
            an = P.get("anchor", .5)
            mid = le + (te - le) * an
            ch = (te - le) * f
            le = mid - ch * an
            te = le + ch
    if P.get("fil_len"):
        u = max(0.0, 1 - (x - P["wb"]) / P["fil_len"])
        le -= P["fil_le"] * u * u
        te += P["fil_te"] * u * u
    return le, te


def naca(s, tc):
    s = np.clip(s, 0, 1)
    return 5 * tc * (0.2969 * np.sqrt(s) - 0.1260 * s - 0.3516 * s ** 2 + 0.2843 * s ** 3 - 0.1036 * s ** 4)


def tc_at(P, x):
    return P["tc0"] + (P["tc1"] - P["tc0"]) * min(1.0, abs(x) / P["half"])


def zc_at(P, x):
    return P["wz"] + math.tan(math.radians(P["dih"])) * abs(x)


def wing_top_z(P, x, y):
    le, te = planform(P, x)
    c = te - le
    s = min(max((y - le) / c, 0), 1)
    return zc_at(P, x) + float(naca(s, tc_at(P, x))) * c + 0.04 * c * 4 * s * (1 - s) * 0.5


def stations(P):
    h = P["half"]
    if P.get("ellipse"):
        xs = list(h * np.sin(np.linspace(0, math.pi / 2 * 0.9965, 36))) + [h * 0.99995]
    else:
        xr = P["x0"] + P["tr"] * (h - P["x0"])
        xs = list(np.linspace(0, xr, 20)) + list(xr + (h - xr) * np.sin(np.linspace(0, math.pi / 2, 13))[1:])
    return [-x for x in xs[::-1]] + xs[1:]


def build_surface(name, P, mat, K=14):
    S = (1 - np.cos(np.pi * np.linspace(0, 1, K + 1))) / 2
    xs = stations(P)
    rings, uvs = [], []
    for x in xs:
        le, te = planform(P, x)
        c = te - le
        tc = tc_at(P, x)
        zc = zc_at(P, x)
        top, bot, ut, ub = [], [], [], []
        for k in range(K + 1):
            s = S[k]
            yt = float(naca(s, tc)) * c
            cam = 0.02 * c * 4 * s * (1 - s) * 0.5
            top.append(W(x, le + s * c, zc + yt + cam))
            ut.append((s, abs(x) / P["half"]))
        for k in range(K - 1, 0, -1):
            s = S[k]
            yt = float(naca(s, tc)) * c
            cam = 0.02 * c * 4 * s * (1 - s) * 0.5
            bot.append(W(x, le + s * c, zc - yt + cam))
            ub.append((s, abs(x) / P["half"]))
        rings.append(top + bot)
        uvs.append(ut + ub)
    ob = loft(name, rings, uvs)
    ob.data.materials.append(mat)
    return ob


def fin_poly(F, ytip_extra=0.0):
    pts = []
    z0, h = F["z0"], F["h"]
    r = F["rnd"]
    n = 8
    zl = z0 + (h - z0) * (1 - r)
    for i in range(n + 1):
        f = i / n
        pts.append((F["y_le0"] + (F["y_le1"] - F["y_le0"]) * f ** 1.2 * (1 - r * .15), z0 + (zl - z0) * f))
    ylk, yt = pts[-1][0], F["y_te1"]
    for i in range(1, 7):
        a = math.pi / 2 * i / 6
        pts.append((ylk + (yt - ylk) * (1 - math.cos(a)), zl + (h - zl) * math.sin(a)))
    for i in range(1, 9):
        f = i / 8
        pts.append((F["y_te1"] + (F["y_te0"] - F["y_te1"]) * f + F["bulge"] * math.sin(math.pi * f), h - (h - z0) * f ** 0.9 * 1.0))
    return pts


def build_fin(sp, mat):
    F = sp["fin"]
    pts = fin_poly(F)
    n = len(pts)
    t = F["th"] / 2
    verts = [W(-t, y, z) for (y, z) in pts] + [W(t, y, z) for (y, z) in pts]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    ob = make_obj("fin", verts, faces, smooth=False)
    ob.data.materials.append(mat)
    bevel(ob, .03, 2)
    return ob


def build_canopy(sp, gl, dark):
    C = sp["canopy"]
    k = math.log(0.5) / math.log(C["peak"])
    NS, NA = 24, 15
    rings, frames = [], []

    def env(s):
        return max(math.sin(math.pi * (s ** k)) ** 0.5, 0.03)

    for i in range(NS + 1):
        s = i / NS
        y = C["y0"] + (C["y1"] - C["y0"]) * s
        e = env(s)
        w, zt, zb, n = fus_at(sp, y)
        zbase = zt * C["base"]
        ring = []
        for j in range(NA):
            a = math.pi * j / (NA - 1)
            ring.append(W(C["w"] * e * math.cos(a), y, zbase + C["h"] * e * math.sin(a) ** 0.8))
        rings.append(ring)
    ob = loft("canopy", rings)
    ob.data.materials.append(gl)
    # cerceve: enine halkalar + sirt
    def tube(name, pts):
        cu = bpy.data.curves.new(name, 'CURVE')
        cu.dimensions = '3D'
        sline = cu.splines.new('POLY')
        sline.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sline.points[i].co = (p[0], p[1], p[2], 1)
        cu.bevel_depth = 0.016
        cu.bevel_resolution = 1
        o = bpy.data.objects.new(name, cu)
        bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(dark)
        return o
    for fi, f in enumerate(C["frames"]):
        s = f
        y = C["y0"] + (C["y1"] - C["y0"]) * s
        e = env(s)
        w, zt, zb, n = fus_at(sp, y)
        zbase = zt * C["base"]
        pts = []
        for j in range(NA):
            a = math.pi * j / (NA - 1)
            pts.append(W(C["w"] * e * 1.02 * math.cos(a), y, zbase + C["h"] * e * 1.03 * math.sin(a) ** 0.8))
        tube("cf%d" % fi, pts)
    spine = []
    for i in range(NS + 1):
        s = i / NS
        y = C["y0"] + (C["y1"] - C["y0"]) * s
        w, zt, zb, n = fus_at(sp, y)
        spine.append(W(0, y, zt * C["base"] + C["h"] * env(s) * 1.03))
    tube("cspine", spine)
    return ob


def build_nose(sp, spin_mat):
    y0 = sp["fus"][0][0]
    w0 = sp["fus"][0][1]
    sl = y0 + 0.10
    r0 = w0 * 1.08
    rings = []
    for k in range(13):
        y = sl * k / 12.0
        r = r0 * math.sqrt(max(0.0, 1 - (1 - k / 12.0) ** 2.0)) if k else 0.0
        r = max(r, 0.004)
        rings.append([W(r * math.cos(2 * math.pi * j / 24), y, r * math.sin(2 * math.pi * j / 24)) for j in range(24)])
    ob = loft("spinner", rings)
    ob.data.materials.append(spin_mat)
    return ob, sl


def build_prop(sp, sl, prop_mats):
    R = sp["prop_d"] / 2
    y = sl * 0.5
    verts = [W(R * math.cos(2 * math.pi * j / 56), y, R * math.sin(2 * math.pi * j / 56)) for j in range(56)]
    disc = make_obj("propdisc", verts, [tuple(range(56))], smooth=False)
    disc.data.materials.append(prop_mats[0])
    nb = sp["blades"]
    out = [disc]
    for b in range(nb):
        ang = 2 * math.pi * b / nb + 0.35
        d = (math.cos(ang), math.sin(ang))
        p = (-d[1], d[0])
        def pt(r, wd):
            return W(d[0] * r + p[0] * wd, y - 0.01, d[1] * r + p[1] * wd)
        v = [pt(.22, -.07), pt(.22, .07), pt(R * .6, .15), pt(R, .09), pt(R, -.07), pt(R * .6, -.12)]
        o = make_obj("blade%d" % b, v, [tuple(range(6))], smooth=False)
        o.data.materials.append(prop_mats[1])
        out.append(o)
    return out


def build_ring_mark(sp, color):
    P = sp["wing"]
    xr = P["half"] * sp["ring_xf"]
    le, te = planform(P, xr)
    yc = le + 0.5 * (te - le)
    ro, ri = 0.40, 0.27
    verts, faces = [], []
    n = 40
    objs = []
    for sg in (1, -1):
        verts, faces = [], []
        for j in range(n):
            a = 2 * math.pi * j / n
            for r in (ro, ri):
                x, y = xr + r * math.cos(a), yc + r * math.sin(a)
                verts.append(W(sg * x, y, wing_top_z(P, x, y) + 0.012))
        for j in range(n):
            j2 = (j + 1) % n
            faces.append((2 * j, 2 * j2, 2 * j2 + 1, 2 * j + 1))
        o = make_obj("ring%d" % sg, verts, faces, smooth=False)
        o.data.materials.append(flat_mat("ringm", color, .5))
        objs.append(o)
    return objs


def build_details(sp, ac, mats):
    P = sp["wing"]
    dark, rust, gun = mats["dark"], mats["rust"], mats["gun"]
    # egzoz kisaltmalari (kaporta yani)
    if sp.get("exh"):
        for sg in (1, -1):
            for yy in sp["exh"]["ys"]:
                w, zt, zb, n = fus_at(sp, yy)
                p0 = W(sg * w * 0.93, yy, zt * sp["exh"]["zf"])
                p1 = W(sg * (w * 0.93 + 0.055), yy + 0.10, zt * sp["exh"]["zf"] - 0.01)
                cyl_between("ex", p0, p1, 0.04, rust, 8)
    # kanat topu / makineli tufek namlulari (on kenardan)
    for (gx, r) in sp["guns"]:
        for sg in (1, -1):
            le, te = planform(P, gx)
            z = wing_top_z(P, gx, le + 0.35 * (te - le)) - 0.10
            cyl_between("gun", W(sg * gx, le + 0.10, z), W(sg * gx, le - 0.38, z), 0.032, gun, 10)
    # kanat ustu kabarciklar (top bolmesi / mermi kutusu)
    for (bx, bl) in sp["bulges"]:
        for sg in (1, -1):
            le, te = planform(P, bx)
            y = le + 0.40 * (te - le)
            z = wing_top_z(P, bx, y)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.0, location=W(sg * bx, y, z + 0.01))
            o = bpy.context.active_object
            o.scale = (0.11, bl, 0.06)
            o.data.materials.append(mats["paint_wing"])
            bpy.ops.object.shade_smooth()
    if sp.get("mgs"):
        for sg in (1, -1):
            cyl_between("mg", W(sg * 0.23, 1.55, 0.56), W(sg * 0.23, 0.95, 0.57), 0.028, gun, 8)
    if sp.get("struts"):
        T = sp["tail"]
        for sg in (1, -1):
            yy = T["le0"] + 0.45
            cyl_between("strut", W(sg * 0.13, yy, -0.08), W(sg * 0.85, yy, T["wz"] - 0.02), 0.018, dark, 6)


def build_bands(sp):
    for i, (ya, yb, col, metal) in enumerate(sp["bands"]):
        N = 6
        rings = [fus_ring(sp, ya + (yb - ya) * k / (N - 1), 1.012) for k in range(N)]
        ob = loft("band%d" % i, rings)
        ob.data.materials.append(flat_mat("bandm%d" % i, lin(col), .4 if metal > .3 else .6, metal))


# ---------------------------------------------------------------- sahne
def setup_scene(size, shadow, tilt=TILT, samples=48, ortho=ORTHO, center=(0.0, 0.0), res=None, sil=False):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = not sil
    sc.cycles.seed = 7
    sc.render.film_transparent = True
    rx, ry = res if res else (size, size)
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.62, 0.7, 0.8, 1)
    bg.inputs["Strength"].default_value = 0.55
    sc.world = w
    sun = bpy.data.lights.new("sun", 'SUN')
    sun.energy = 4.6
    sun.angle = math.radians(11)
    so = bpy.data.objects.new("sun", sun)
    sc.collection.objects.link(so)
    d = Vector((0.55, -0.35, -0.75)).normalized()
    so.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.cameras.new("cam")
    cam.type = 'ORTHO'
    cam.ortho_scale = ortho
    cam.sensor_fit = 'HORIZONTAL'
    co = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(co)
    t = math.radians(tilt)
    co.location = (center[0], center[1] - 30 * math.sin(t), 30 * math.cos(t))
    co.rotation_euler = (t, 0, 0)
    sc.camera = co
    if shadow:
        bpy.ops.mesh.primitive_plane_add(size=60, location=(0.0, 0.0, -1.9))
        pl = bpy.context.active_object
        pl.is_shadow_catcher = True


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def build_aircraft(ac, sil=False):
    sp = REAL[ac]
    Ctx.L = sp["L"]
    pn = sp["paint"]
    dark = flat_mat("dark", lin("#1b1f24"), .5)
    pw = paint_mat("pw", pn, ac, tex=line_texture("lw", "wing", {}))
    pt = paint_mat("pt", pn, ac, tex=line_texture("lt", "tail", {}))
    pf = paint_mat("pf", pn, ac, ylines=sp["ylines"], glare=pn.get("glare"))
    build_fuselage(sp, pf)
    build_surface("wing", sp["wing"], pw)
    build_surface("tail", sp["tail"], pt)
    build_fin(sp, pf)
    build_canopy(sp, glass_mat(), dark)
    spin = flat_mat("spin", lin(sp["spin"]), .25, .4)
    sph, sl = build_nose(sp, spin)
    build_bands(sp)
    mats = dict(dark=dark, rust=flat_mat("rust", lin("#4a2e22"), .7), gun=flat_mat("gun", lin("#16191d"), .3, .8), paint_wing=pw)
    build_details(sp, ac, mats)
    if not sil:
        build_ring_mark(sp, lin(sp["ring"]))
        build_prop(sp, sl, (alpha_mat("pd", (0.55, 0.57, 0.6, 1), 0.13), alpha_mat("pb", (0.10, 0.11, 0.12, 1), 0.28)))


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------- karsilastirma sayfasi
def load_rgb(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    return a[..., :3].copy()


def save_rgb(arr, path, quality=90):
    h, w = arr.shape[:2]
    im = bpy.data.images.new("o_" + os.path.basename(path), w, h, alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    px = np.concatenate([arr[::-1], np.ones((h, w, 1), np.float32)], axis=2)
    im.pixels = px.ravel().tolist()
    im.filepath_raw = path
    im.file_format = 'JPEG'
    bpy.context.scene.render.image_settings.quality = quality
    im.save()


def draw_grid(c):
    H, W_ = c.shape[:2]
    for k in range(0, 11):
        yy = int(H * k / 10.0 - (1 if k == 10 else 0))
        t = 2 if k % 5 == 0 else 0
        col = (1.0, 0.1, 0.1) if k % 5 == 0 else (0.2, 0.4, 1.0)
        c[max(0, yy - t):yy + t + 1, :, :] = col
        xx = int(W_ * k / 10.0 - (1 if k == 10 else 0))
        c[:, max(0, xx - t):xx + t + 1, :] = col


def rotated_photo(path, W_, H_, ppm_target, cx, ny):
    src = load_rgb(path)
    h, w = src.shape[:2]
    nose = np.array([430.0, 936.0])     # spinner ucu (px, tam cozunurluk)
    tail = np.array([1410.0, 644.0])    # dikey kuyruk ucu
    v = tail - nose
    phi = math.atan2(v[1], v[0])
    th = math.pi / 2 - phi
    c, s = math.cos(th), math.sin(th)
    sc = ppm_target / 124.7
    uu, vv = np.meshgrid(np.arange(W_), np.arange(H_))
    dx, dy = (uu - cx) / sc, (vv - ny) / sc
    # ters donusum: src = R^-1 d + nose
    sx = c * dx + s * dy + nose[0]
    sy = -s * dx + c * dy + nose[1]
    ix, iy = np.clip(sx.astype(int), 0, w - 1), np.clip(sy.astype(int), 0, h - 1)
    out = src[iy, ix]
    out[(sx < 0) | (sx >= w) | (sy < 0) | (sy >= h)] = 0.3
    return out


def make_compare(ac, out):
    R = REFSPEC[ac]
    sp = REAL[ac]
    if R.get("photo"):
        ref = rotated_photo(R["file"], 1500, 1300, R["ppm"], R["cx"], R["ny"])
        draw_grid(ref)
    else:
        ref = load_rgb(R["file"])
    H, W_ = ref.shape[:2]
    Ctx.L = sp["L"]
    ppm = R["ppm"]
    cxw = (W_ / 2.0 - R["cx"]) / ppm
    cyw = sp["L"] / 2.0 - (H / 2.0 - R["ny"]) / ppm
    fresh()
    sc = bpy.context.scene
    setup_scene(0, False, tilt=0.0, samples=6, ortho=W_ / ppm, center=(cxw, cyw), res=(W_, H), sil=True)
    build_aircraft(ac, sil=True)
    p = os.path.join(out, "sil_raw_%s.png" % ac)
    render(p)
    im = bpy.data.images.load(p)
    a = np.array(im.pixels[:], dtype=np.float32).reshape(H, W_, 4)[::-1][..., 3]
    a = (a > 0.5).astype(np.float32)[..., None]
    pa = ref.copy()
    pa[...] = ref * (1 - 0.55 * a) + np.array([1.0, 0.15, 0.1], np.float32) * 0.55 * a
    pc = np.ones_like(ref)
    pc = pc * (1 - a) + 0.12 * a
    draw_grid(pc)
    sheet = np.concatenate([ref, pa, pc], axis=1)
    tw = 1560
    f = tw / sheet.shape[1]
    nh = int(sheet.shape[0] * f)
    img = bpy.data.images.new("cmp_" + ac, sheet.shape[1], sheet.shape[0], alpha=False)
    px = np.concatenate([sheet[::-1], np.ones((sheet.shape[0], sheet.shape[1], 1), np.float32)], axis=2)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels = px.ravel().tolist()
    img.scale(tw, nh)
    img.filepath_raw = os.path.join(out, "compare_%s.jpg" % ac)
    img.file_format = 'JPEG'
    img.save()
    os.remove(p)


# ---------------------------------------------------------------- ana
def make_sheet(out):
    ids = [a for a in ORDER if os.path.exists(os.path.join(out, "prev_raw_%s.png" % a))]
    if not ids:
        return
    cols = 2
    rows = (len(ids) + 1) // 2
    H, Wd = rows * RES, cols * RES
    yy, xx = np.mgrid[0:H, 0:Wd]
    rng = np.random.default_rng(3)
    sea = np.zeros((H, Wd, 3), np.float32)
    sea[..., 0] = 0.10 + 0.015 * np.sin(xx / 9.0 + yy / 13.0)
    sea[..., 1] = 0.33 + 0.02 * np.sin(xx / 11.0 - yy / 7.0)
    sea[..., 2] = 0.40 + 0.02 * np.sin(xx / 8.0 + yy / 15.0)
    sea += (rng.random((H, Wd, 1)).astype(np.float32) - 0.5) * 0.035
    sheet = np.zeros((H, Wd, 4), np.float32)
    for i, ac in enumerate(ids):
        raw = bpy.data.images.load(os.path.join(out, "prev_raw_%s.png" % ac))
        raw.colorspace_settings.name = 'Non-Color'
        px = np.array(raw.pixels[:], dtype=np.float32).reshape(RES, RES, 4)
        r, c = divmod(i, cols)
        rr = rows - 1 - r
        a = px[..., 3:4]
        bg = sea[rr * RES:(rr + 1) * RES, c * RES:(c + 1) * RES]
        sheet[rr * RES:(rr + 1) * RES, c * RES:(c + 1) * RES, :3] = bg * (1 - a) + px[..., :3] * a
    sheet[..., 3] = 1.0
    im = bpy.data.images.new("sheet", Wd, H, alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels = sheet.ravel().tolist()
    im.filepath_raw = os.path.join(out, "sheet.jpg")
    im.file_format = 'JPEG'
    im.save()


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    flags = [a for a in args if a.startswith("--")]
    args = [a for a in args if not a.startswith("--")]
    if args and args[0].endswith(".json"):
        args = args[1:]
    out = args[0]
    ids = args[1:] or ORDER
    os.makedirs(out, exist_ok=True)
    for ac in ids:
        if "--compare-only" in flags:
            make_compare(ac, out)
            continue
        fresh()
        Ctx.L = REAL[ac]["L"]
        setup_scene(256, False)
        build_aircraft(ac)
        render(os.path.join(out, "sprite_%s.png" % ac))
        img = bpy.data.images.load(os.path.join(out, "sprite_%s.png" % ac))
        img.scale(128, 128)
        img.filepath_raw = os.path.join(out, "sprite128_%s.png" % ac)
        img.file_format = 'PNG'
        img.save()
        fresh()
        setup_scene(RES, True, samples=64)
        build_aircraft(ac)
        render(os.path.join(out, "prev_raw_%s.png" % ac))
        if "--no-compare" not in flags:
            make_compare(ac, out)
        print("TAMAM", ac)
    if "--no-sheet" not in flags:
        fresh()
        make_sheet(out)
    print("TAMAM:", ids, "->", out)


main()
