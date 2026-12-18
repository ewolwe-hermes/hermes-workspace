"""Skyirs: 'Vantor Sendikasi' DUSMAN UCAKLARI + PATRONLAR (OZGUN modeller, gercek sinif olculerine gore) -> ustten sprite.
Kullanim: tools/blender/run_blender.sh tools/blender/enemies.py [cikti_klasoru] [id ...] [--no-sheet] [--no-prev]
Cikti (varsayilan blender_out/enemies/): <id>.png (seffaf), <id>_hasar.png (yaralanmis), enemies_manifest.json, sheet.jpg
Koordinat: y = burundan geriye metre, x = sag, z = yukari. Kamera ortografik, 17 derece egim, ust-soldan gunes (aircraft.py ile ayni).
Olcek: ucaklar 19.69 px/m (256 px = 13 m, oyuncu standardi); 30 m ustu ucaklar ve patronlar daha kucuk px/m (manifest'te)."""
import bpy, bmesh, math, json, sys, os, random
import numpy as np
from mathutils import Vector

TILT = 17.0
PPM_STD = 256.0 / 13.0
HERE = os.path.dirname(os.path.abspath(__file__))
DEF_OUT = os.path.normpath(os.path.join(HERE, "..", "..", "blender_out", "enemies"))
G = dict(L=10.0, yc=5.0, dmg=False, cs=0.3, rng=None)


def lin(h):
    c = [int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    return tuple(v ** 2.2 for v in c) + (1.0,)


def W(x, y, z):
    return (x, G["yc"] - y, z)


# ---------------------------------------------------------------- malzeme
def mk_mat(base, alt, rough=0.72, metal=0.2, cs=None, dirt="#2b2824", dirt_amt=0.55, burn=True):
    cs = cs or G["cs"]
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.35
    tc = N.new("ShaderNodeTexCoord")
    n1 = N.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = cs
    n1.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], n1.inputs["Vector"])
    r1 = N.new("ShaderNodeValToRGB")
    r1.color_ramp.elements[0].position = 0.35
    r1.color_ramp.elements[0].color = lin(base)
    r1.color_ramp.elements[1].position = 0.65
    r1.color_ramp.elements[1].color = lin(alt)
    L.new(n1.outputs["Fac"], r1.inputs["Fac"])
    col = r1.outputs["Color"]
    # kir / is lekesi
    n2 = N.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = cs * 3.1
    n2.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], n2.inputs["Vector"])
    r2 = N.new("ShaderNodeValToRGB")
    r2.color_ramp.elements[0].position = 0.52
    r2.color_ramp.elements[0].color = (0, 0, 0, 1)
    r2.color_ramp.elements[1].position = 0.80
    r2.color_ramp.elements[1].color = (dirt_amt, dirt_amt, dirt_amt, 1)
    L.new(n2.outputs["Fac"], r2.inputs["Fac"])
    mx = N.new("ShaderNodeMixRGB")
    mx.inputs["Color2"].default_value = lin(dirt)
    L.new(r2.outputs["Color"], mx.inputs["Fac"])
    L.new(col, mx.inputs["Color1"])
    col = mx.outputs["Color"]
    if G["dmg"] and burn:
        n3 = N.new("ShaderNodeTexNoise")
        n3.inputs["Scale"].default_value = cs * 1.6
        n3.inputs["Detail"].default_value = 5
        n3.inputs["Distortion"].default_value = 0.8
        L.new(tc.outputs["Object"], n3.inputs["Vector"])
        r3 = N.new("ShaderNodeValToRGB")
        r3.color_ramp.elements[0].position = 0.44
        r3.color_ramp.elements[0].color = (0, 0, 0, 1)
        r3.color_ramp.elements[1].position = 0.60
        r3.color_ramp.elements[1].color = (0.93, 0.93, 0.93, 1)
        L.new(n3.outputs["Fac"], r3.inputs["Fac"])
        m3 = N.new("ShaderNodeMixRGB")
        m3.inputs["Color2"].default_value = lin("#0b0a09")
        L.new(r3.outputs["Color"], m3.inputs["Fac"])
        L.new(col, m3.inputs["Color1"])
        col = m3.outputs["Color"]
    L.new(col, b.inputs["Base Color"])
    return m


def flat(color, rough=0.5, metal=0.0, emit=0.0):
    m = bpy.data.materials.new("f")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color) if isinstance(color, str) else color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = lin(color)
        b.inputs["Emission Strength"].default_value = emit
    return m


def alpha(color, a, rough=0.9, emit=0.0):
    m = flat(color, rough, 0.0, emit)
    m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = a
    return m


def glass():
    m = flat("#0b1d2a", 0.08, 0.5)
    return m


class Pal:
    """Vantor Sendikasi: koyu grafit govde, turuncu-kirmizi serit, altigen amblem, mat + hafif kirli."""

    def __init__(self, cs=None):
        self.hull = mk_mat("#3c4046", "#33363b", 0.74, 0.18, cs)
        self.hull2 = mk_mat("#2f3236", "#292b2f", 0.7, 0.25, cs)
        self.light = mk_mat("#51565c", "#464a50", 0.7, 0.2, cs)
        self.orange = mk_mat("#e2561c", "#c9461a", 0.62, 0.05, cs, dirt_amt=0.6)
        self.red = mk_mat("#b3321c", "#9c2b19", 0.62, 0.05, cs, dirt_amt=0.6)
        self.dark = flat("#17191c", 0.55, 0.3)
        self.metal = flat("#6a6f75", 0.35, 0.8)
        self.glass = glass()
        self.noz = flat("#2b1c15", 0.7, 0.5)
        self.hexc = mk_mat("#e2561c", "#d24d18", 0.55, 0.05, cs, burn=False)


# ---------------------------------------------------------------- geometri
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
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i]
            + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1])


def mk(name, verts, faces, mat, smooth=True, bev=0.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = smooth
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if mat is not None:
        ob.data.materials.append(mat)
    if bev:
        md = ob.modifiers.new("b", 'BEVEL')
        md.width = bev
        md.segments = 2
        md.limit_method = 'ANGLE'
    return ob


def loft(name, rings, mat, smooth=True, caps=True):
    nr, k = len(rings), len(rings[0])
    verts = [p for r in rings for p in r]
    faces = []
    for i in range(nr - 1):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k
            faces.append((a, b, b + k, a + k))
    if caps:
        faces.append(tuple(range(k)))
        faces.append(tuple(range((nr - 1) * k + k - 1, (nr - 1) * k - 1, -1)))
    return mk(name, verts, faces, mat, smooth)


def sec_at(secs, y):
    ys = [s[0] for s in secs]
    return tuple(pchip(ys, [s[i] for s in secs], y) for i in (1, 2, 3, 4))


def body(name, secs, mat, x=0.0, z=0.0, M=26, yr=None, infl=0.0, nstep=44, scale=1.0):
    """Govde/nacelle: kesit (y, yari_genislik, ust_z, alt_z, kesit_ussu) listesi y boyunca. Superelips halka."""
    y0, y1 = yr if yr else (secs[0][0], secs[-1][0])
    rings = []
    for t in np.linspace(0, 1, nstep):
        tt = 0.5 - 0.5 * math.cos(math.pi * t)
        y = y0 + (y1 - y0) * tt
        w, zt, zb, n = sec_at(secs, y)
        w, zt, zb = w * scale + infl, zt * scale + infl, zb * scale - infl
        e = 2.0 / max(n, 1.2)
        ring = []
        for j in range(M):
            a = 2 * math.pi * j / M
            c, s = math.cos(a), math.sin(a)
            xx = w * math.copysign(abs(c) ** e, c)
            zz = zt * abs(s) ** e if s > 0 else zb * abs(s) ** e
            ring.append(W(x + xx, y, z + zz))
        rings.append(ring)
    return loft(name, rings, mat)


def ytop(secs, y):
    return sec_at(secs, y)[1]


def thick(c):
    return 5 * (0.2969 * math.sqrt(max(c, 0)) - 0.126 * c - 0.3516 * c * c + 0.2843 * c ** 3 - 0.1015 * c ** 4) + 0.012 * c


class Wg:
    """Kanat/yuzey: st = [(x, le_y, te_y), ...] x artan (>=0, sag yari), tc kalinlik orani, dih derece, z0 koku z."""

    def __init__(self, st, tc=0.10, dih=0.0, z0=0.0):
        self.st, self.tc, self.dih, self.z0 = st, tc, dih, z0

    def le_te(self, x):
        x = abs(x)
        s = self.st
        if x <= s[0][0]:
            return s[0][1], s[0][2]
        for a, b in zip(s, s[1:]):
            if x <= b[0]:
                t = (x - a[0]) / max(b[0] - a[0], 1e-6)
                return a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
        return s[-1][1], s[-1][2]

    def zc(self, x):
        return self.z0 + abs(x) * math.tan(math.radians(self.dih))

    def top(self, x, c=0.3):
        le, te = self.le_te(x)
        return self.zc(x) + self.tc * (te - le) * thick(c)

    def y_at(self, x, c):
        le, te = self.le_te(x)
        return le + (te - le) * c


def wing(name, wg, mat, joined=True, xr=None, cw=(0.0, 1.0), infl=0.0, sides=(1, -1), smooth=True):
    st = wg.st
    xa, xb = xr if xr else (st[0][0], st[-1][0])
    xs = sorted(set([xa, xb] + [s[0] for s in st if xa < s[0] < xb]))
    cs0 = [0, .02, .08, .2, .38, .58, .78, .92, 1.0]
    cs = [cw[0] + (cw[1] - cw[0]) * c for c in cs0]
    outs = []

    def ring(x, sg):
        le, te = wg.le_te(x)
        ch = te - le
        zc = wg.zc(x)
        up = [W(sg * x, le + ch * c, zc + wg.tc * ch * thick(c) + infl) for c in cs]
        lo = [W(sg * x, le + ch * c, zc - wg.tc * ch * thick(c) * 0.85 - infl) for c in reversed(cs[1:-1])]
        return up + lo
    if joined and xa <= 1e-6:
        order = [(x, -1) for x in reversed(xs[1:])] + [(xs[0], 1)] + [(x, 1) for x in xs[1:]]
        outs.append(loft(name, [ring(x, sg) for x, sg in order], mat, smooth))
    else:
        for sg in sides:
            outs.append(loft(name + ("R" if sg > 0 else "L"), [ring(x, sg) for x in xs], mat, smooth))
    return outs


def prism(name, pts, z0, z1, mat, bev=0.0, smooth=False):
    """pts: yerel (x,y) cokgen; z0..z1 arasi."""
    n = len(pts)
    verts = [W(p[0], p[1], z0) for p in pts] + [W(p[0], p[1], z1) for p in pts]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    return mk(name, verts, faces, mat, smooth, bev)


def fin(name, poly, th, mat, x=0.0, z0=0.0, cant=0.0, bev=0.02):
    """Dikey yuzey: poly=(y,z) cokgen, yatay kalinlik th, cant derece."""
    c, s = math.cos(math.radians(cant)), math.sin(math.radians(cant))
    n = len(poly)
    verts = []
    for dx in (-th / 2, th / 2):
        for (y, z) in poly:
            dz = z - z0
            verts.append(W(x + dx * c + dz * s, y, z0 + dz * c - dx * s))
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    return mk(name, verts, faces, mat, False, bev)


def box(name, c, s, mat, rz=0.0, bev=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=W(*c))
    o = bpy.context.active_object
    o.name = name
    o.scale = (s[0], s[1], s[2])
    o.rotation_euler = (0, 0, math.radians(rz))
    if mat is not None:
        o.data.materials.append(mat)
    if bev:
        md = o.modifiers.new("b", 'BEVEL')
        md.width = bev
        md.segments = 2
        md.limit_method = 'ANGLE'
    return o


def cyl(name, p0, p1, r0, mat, r1=None, seg=14, smooth=True):
    a, b = Vector(W(*p0)), Vector(W(*p1))
    d = b - a
    r1 = r0 if r1 is None else r1
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r0, radius2=r1, depth=d.length, location=(a + b) / 2)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
    if mat is not None:
        o.data.materials.append(mat)
    if smooth:
        bpy.ops.object.shade_smooth()
    return o


def ell(name, c, s, mat, seg=18):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(8, seg // 2), radius=1.0, location=W(*c))
    o = bpy.context.active_object
    o.name = name
    o.scale = s
    if mat is not None:
        o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def hexagon(c, r, z, mats, rot=0.0):
    """Vantor amblemi: turuncu altigen, koyu ic altigen, turuncu cekirdek."""
    def hx(rr, ph=0.0):
        return [(c[0] + rr * math.cos(math.radians(60 * i + rot + ph)), c[1] + rr * math.sin(math.radians(60 * i + rot + ph)))
                for i in range(6)]
    prism("hexA", hx(r), z, z + 0.04 * max(r, 1) * 0.5, mats.hexc)
    prism("hexB", hx(r * 0.66), z + 0.02 * max(r, 1) * 0.5, z + 0.07 * max(r, 1) * 0.5, mats.dark)
    prism("hexC", hx(r * 0.30), z + 0.04 * max(r, 1) * 0.5, z + 0.10 * max(r, 1) * 0.5, mats.hexc)


def disc_z(name, c, r, mat, h=0.06, seg=40):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=h, location=W(*c))
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    return o


def prop_y(c, r, mats, blades=4, th=0.35, mn=None):
    """Yatay eksenli (burun yonu) pervane: ustten ince bant + yari seffaf disk."""
    a, b = (c[0], c[1] - th / 2, c[2]), (c[0], c[1] + th / 2, c[2])
    cyl("pdisc", a, b, r, alpha("#8a9096", 0.16), seg=36, smooth=False)
    cyl("hub", (c[0], c[1] - 0.45, c[2]), (c[0], c[1] + 0.25, c[2]), r * 0.11, mats.metal, r1=r * 0.04, seg=12)
    for i in range(blades):
        ang = math.radians(25 + 360 * i / blades)
        for sg in (1,):
            ex, ez = r * math.cos(ang), r * math.sin(ang)
            cyl("bl", c, (c[0] + ex, c[1], c[2] + ez), r * 0.035, mats.dark, r1=r * 0.02, seg=6)


def rotor_z(c, r, mats, blades=4, ang0=20.0, a=0.12):
    """Dikey eksenli rotor: yari seffaf disk + bulanik kanatlar."""
    cyl("rdisc", (c[0], c[1], c[2] - 0.02), (c[0], c[1], c[2] + 0.02), r, alpha("#9aa2a8", a), seg=56, smooth=False)
    for i in range(blades):
        ang = math.radians(ang0 + 360 * i / blades)
        ex, ey = c[0] + r * math.cos(ang), c[1] + r * math.sin(ang)
        box("blade", ((c[0] + ex) / 2, (c[1] + ey) / 2, c[2]), (r, 0.12 + 0.03 * r, 0.05), mats.dark,
            rz=-math.degrees(ang), bev=0)
    cyl("mast", (c[0], c[1], c[2] - 0.6), (c[0], c[1], c[2] + 0.2), r * 0.04, mats.metal, seg=10)


def turret(c, r, mats, ang=90.0, barrels=2, blen=None, mat_dome=None):
    """Taret: taban silindir + kubbe + cift namlu. ang: namlu yonu (derece, yerel xy, 90=burun yonu(-y world))."""
    blen = blen or r * 2.2
    cyl("tbase", (c[0], c[1], c[2] - 0.05), (c[0], c[1], c[2] + r * 0.45), r, mats.hull2, r1=r * 0.9, seg=20)
    ell("tdome", (c[0], c[1], c[2] + r * 0.45), (r * 0.75, r * 0.75, r * 0.42), mats.light)
    a = math.radians(ang)
    dx, dy = math.cos(a), -math.sin(a)   # yerel y burundan geri: burun yonu = -y
    for k in range(barrels):
        off = (k - (barrels - 1) / 2) * r * 0.55
        px, py = -dy * off, dx * off
        p0 = (c[0] + px + dx * r * 0.3, c[1] + py + dy * r * 0.3, c[2] + r * 0.55)
        p1 = (c[0] + px + dx * blen, c[1] + py + dy * blen, c[2] + r * 0.55)
        cyl("bar", p0, p1, r * 0.13, mats.dark, seg=8)
        cyl("mz", p1, (p1[0] + dx * r * 0.25, p1[1] + dy * r * 0.25, p1[2]), r * 0.19, mats.metal, seg=8)


def missile(c, mats, ln=2.2, r=0.13, col=None):
    """Yatay fuze: c = govde merkezi (burun -y yonu)."""
    cyl("msl", (c[0], c[1] - ln / 2, c[2]), (c[0], c[1] + ln / 2, c[2]), r, col or mats.light, seg=8)
    cyl("mnose", (c[0], c[1] - ln / 2 - r * 2.5, c[2]), (c[0], c[1] - ln / 2, c[2]), 0.01, mats.hull2, r1=r, seg=8)
    for sg in (-1, 1):
        box("mfin", (c[0] + sg * r * 1.4, c[1] + ln / 2 - r * 2, c[2]), (r * 2, r * 3.5, 0.03), mats.dark, bev=0)


def nozzle(c, r, ln, mats):
    cyl("noz", (c[0], c[1], c[2]), (c[0], c[1] + ln, c[2]), r, mats.noz, r1=r * 0.82, seg=18)
    cyl("nozin", (c[0], c[1] + ln - 0.02, c[2]), (c[0], c[1] + ln + 0.02, c[2]), r * 0.7, mats.dark, seg=16)


def canopy(secs_y0, y1, x, z, w, h, mats, secs=None):
    ell("canopy", (x, (secs_y0 + y1) / 2, z), (w, (y1 - secs_y0) / 2, h), mats.glass, seg=20)


# ---------------------------------------------------------------- sahne
def setup_scene(res, ppm, shadow=False, samples=28, shadow_z=-2.0):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.seed = 11
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 16
    sc.render.film_transparent = True
    sc.render.resolution_x = res
    sc.render.resolution_y = res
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
    cam.ortho_scale = res / ppm
    cam.clip_start = 1.0
    cam.clip_end = 400.0
    co = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(co)
    t = math.radians(TILT)
    co.location = (0.0, -120 * math.sin(t), 120 * math.cos(t))
    co.rotation_euler = (t, 0, 0)
    sc.camera = co
    if shadow:
        bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, shadow_z))
        bpy.context.active_object.is_shadow_catcher = True


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------- hasar efektleri
def smoke(c, n=7, r0=0.8, grow=0.35, drift=(0.35, 1.0), dark=0.08, rise=0.5):
    rg = G["rng"]
    for i in range(n):
        t = i / max(n - 1, 1)
        cc = (c[0] + drift[0] * i * r0 * 1.3 + rg.uniform(-.15, .15) * r0,
              c[1] + drift[1] * i * r0 * 1.3 + rg.uniform(-.15, .15) * r0,
              c[2] + rise * i * r0 * 0.6 + 0.4)
        r = r0 * (1 + grow * i * 1.6)
        g = dark + 0.22 * t
        col = (g, g * 0.97, g * 0.94, 1)
        ell("smk", cc, (r, r, r * 0.8), alpha(col, 0.62 - 0.38 * t, 1.0), seg=14)


def fire(c, r):
    ell("fire", c, (r, r, r * 0.6), flat("#ff6a1a", 0.5, 0, emit=9.0), seg=12)
    ell("fire2", (c[0], c[1], c[2] + r * 0.4), (r * 0.5, r * 0.5, r * 0.45), flat("#ffd070", 0.5, 0, emit=12.0), seg=10)


def hole(c, r, mats):
    rg = G["rng"]
    pts = []
    for i in range(9):
        a = 2 * math.pi * i / 9
        rr = r * rg.uniform(0.65, 1.15)
        pts.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a)))
    prism("hole", pts, c[2], c[2] + 0.05, flat("#0a0908", 0.9))
    pts2 = [(c[0] + (p[0] - c[0]) * 1.25, c[1] + (p[1] - c[1]) * 1.25) for p in pts]
    prism("holeR", pts2, c[2] - 0.01, c[2] + 0.02, flat("#2a1d14", 0.8))


def apply_damage(items, mats):
    for it in items:
        k = it[0]
        if k == "smoke":
            smoke(it[1], *it[2:3], **(it[3] if len(it) > 3 else {}))
        elif k == "fire":
            fire(it[1], it[2])
        elif k == "hole":
            hole(it[1], it[2], mats)


# ================================================================ MODELLER
def band(name, secs, y0, y1, mat, x=0.0, z=0.0, scale=1.0, infl=0.012):
    return body(name, secs, mat, x=x, z=z, yr=(y0, y1), infl=infl, nstep=8, scale=scale)


def build_avci(P):
    """Hafif savunma avcisi: delta kanat + tek motor + yan hava alıklari (MiG-21/Mirage sinifi, ozgun)."""
    F = [(1.0, .03, .03, -.03, 2), (1.5, .2, .2, -.2, 2.2), (2.6, .4, .42, -.38, 2.3), (4.2, .55, .6, -.48, 2.4),
         (6.2, .62, .68, -.52, 2.5), (8.5, .6, .62, -.5, 2.5), (11, .5, .5, -.44, 2.4), (13, .44, .42, -.4, 2.3),
         (14.4, .4, .36, -.36, 2.2), (15.0, .34, .3, -.3, 2.2)]
    body("fus", F, P.hull)
    cyl("probe", (0, 0.0, 0), (0, 1.1, 0), 0.035, P.metal, r1=0.05, seg=8)
    wg = Wg([(0.6, 6.2, 11.8), (2.2, 7.8, 11.6), (3.8, 9.3, 11.1)], tc=.05, dih=-1.5, z0=-.08)
    wing("wing", wg, P.hull, joined=True)
    wing("wstripe", wg, P.orange, xr=(2.9, 3.8), infl=0.02)
    wing("wstripe2", wg, P.orange, xr=(2.3, 2.6), infl=0.02)
    tp = Wg([(0.5, 11.7, 13.6), (2.4, 12.7, 13.9)], tc=.04, dih=0, z0=0.0)
    wing("tail", tp, P.hull2, joined=True)
    fin("fin", [(11.2, .4), (14.4, .4), (14.8, 2.5), (13.5, 2.6)], .12, P.hull, z0=.4)
    fin("finstripe", [(13.1, 1.2), (14.2, 1.2), (14.5, 2.3), (13.6, 2.35)], .14, P.orange, z0=1.2, bev=0)
    ell("spine", (0, 11.6, .6), (.2, 3.0, .16), P.hull)
    for sg in (1, -1):
        body("intake", [(4.2, .02, .02, -.02, 2), (4.7, .3, .34, -.3, 2.2), (7.2, .3, .32, -.3, 2.2), (9.0, .12, .14, -.12, 2)],
             P.hull2, x=sg * .86, z=-.04)
        cyl("lip", (sg * .86, 4.62, -.04), (sg * .86, 4.7, -.04), .28, P.dark, seg=14, smooth=False)
        missile((sg * 3.6, 8.6, -.32), P, 2.7, .12)
        ell("tank", (sg * 1.9, 9.0, -.5), (.26, 1.4, .24), P.light)
    ell("canopy", (0, 4.5, .62), (.36, 1.3, .3), P.glass)
    band("fband", F, 9.4, 10.0, P.orange)
    band("fband2", F, 12.2, 12.5, P.red)
    nozzle((0, 14.7, 0), .34, .55, P)
    for sg in (1, -1):
        hexagon((sg * 2.15, 10.15), .5, wg.top(2.15, .55) + .01, P, rot=0)
    return dict(dmg=[("hole", (2.4, 10.6, wg.top(2.4, .6) + .02), .32), ("smoke", (0.2, 14.0, .5), 6, dict(r0=.55, drift=(.15, .95))),
                     ("fire", (0.3, 13.3, .45), .35), ("smoke", (-2.9, 10.8, .2), 4, dict(r0=.4, drift=(-.2, .9))),
                     ("hole", (-3.0, 10.4, wg.top(3.0, .55) + .02), .22)])


def build_saldiri(P):
    """Yer saldiri jeti: cift motor yan nacelle + duz yuksek kanat + zirhli kokpit (Su-25/A-10 sinifi, ozgun)."""
    F = [(1.0, .03, .03, -.03, 2), (1.8, .3, .32, -.3, 2.2), (3.0, .5, .56, -.5, 2.3), (4.6, .62, .82, -.56, 2.5),
         (6.5, .6, .74, -.56, 2.5), (9.0, .5, .62, -.5, 2.4), (11.5, .42, .52, -.42, 2.3), (13.5, .3, .42, -.32, 2.2),
         (15.0, .2, .34, -.24, 2.2), (15.6, .14, .3, -.2, 2.2)]
    body("fus", F, P.hull)
    cyl("probe", (0, 0, .1), (0, 1.1, .1), .035, P.metal, r1=.05, seg=8)
    cyl("gun", (0, 1.7, -.38), (0, 4.4, -.34), .2, P.hull2, r1=.28, seg=14)
    N = [(5.0, .02, .02, -.02, 2), (5.5, .52, .54, -.5, 2.2), (7.6, .58, .6, -.56, 2.2), (12.0, .52, .54, -.5, 2.2), (13.6, .46, .48, -.44, 2.2)]
    wg = Wg([(1.4, 6.4, 10.2), (4.0, 6.7, 9.9), (7.2, 7.2, 9.2)], tc=.12, dih=0.0, z0=.55)
    for sg in (1, -1):
        body("nac", N, P.hull2, x=sg * 1.18, z=.12)
        cyl("intk", (sg * 1.18, 5.42, .12), (sg * 1.18, 5.52, .12), .48, P.dark, seg=16, smooth=False)
        nozzle((sg * 1.18, 13.4, .12), .45, .9, P)
        # kanat ucu ECM kapsulu
        cyl("pod", (sg * 7.2, 6.6, .56), (sg * 7.2, 9.4, .56), .24, P.light, r1=.12, seg=12)
        for xx in (2.8, 4.5, 6.0):
            cyl("rpod", (sg * xx, 4.5, .25), (sg * xx, 7.0, .25), .27, P.hull2, seg=12)
            cyl("rpn", (sg * xx, 4.2, .25), (sg * xx, 4.5, .25), .02, P.dark, r1=.27, seg=12)
        ell("bomb", (sg * 3.5, 7.4, -.05), (.18, 1.0, .18), P.light)
    wing("wing", wg, P.hull, joined=True)
    wing("wstripeA", wg, P.orange, xr=(6.0, 7.2), infl=0.02)
    wing("wstripeB", wg, P.orange, xr=(1.7, 2.0), infl=0.02)
    tp = Wg([(0.6, 13.2, 14.9), (2.4, 13.7, 15.2)], tc=.05, dih=0, z0=.55)
    wing("tail", tp, P.hull2, joined=True)
    fin("fin", [(11.8, .45), (14.8, .45), (15.2, 3.4), (13.4, 3.5)], .13, P.hull, z0=.45)
    fin("finstripe", [(14.0, 1.3), (15.0, 1.3), (15.1, 3.2), (14.1, 3.3)], .15, P.orange, z0=1.3, bev=0)
    ell("canopy", (0, 4.3, .98), (.4, 1.35, .34), P.glass)
    box("armor", (0, 6.0, .86), (.8, 1.4, .1), P.hull2)
    band("fband", F, 10.2, 10.9, P.orange)
    for sg in (1, -1):
        hexagon((sg * 3.5, 8.4), .62, wg.top(3.5, .5) + .01, P)
    return dict(dmg=[("hole", (-4.6, 8.3, wg.top(4.6, .5) + .02), .4), ("smoke", (1.18, 14.0, .5), 6, dict(r0=.55, drift=(.12, .95))),
                     ("fire", (1.1, 13.3, .45), .4), ("smoke", (-4.6, 8.8, .6), 4, dict(r0=.45, drift=(-.1, .9))),
                     ("hole", (3.4, 9.0, wg.top(3.4, .6) + .02), .26)])


# ================================================================ KAYIT / ANA
# id: (fn, gercek sinif, ppm, ext_w_m, ext_h_m, yc, hit_r_m, hp, puan, ates deseni, kaynaklar)
ENEMIES = {}


def reg(i, fn, cls, ppm, ew, eh, yc, hitr, hp, pts, fire_pat, cs, role, srcs, size_cap=None):
    ENEMIES[i] = dict(fn=fn, cls=cls, ppm=ppm, ew=ew, eh=eh, yc=yc, hitr=hitr, hp=hp, pts=pts, fire=fire_pat, cs=cs, role=role,
                      srcs=srcs)


def canvas_of(e):
    px = max(e["ew"], e["eh"]) * e["ppm"] * 1.08
    return int(math.ceil(px / 16.0) * 16)


reg("e_avci", build_avci, "MiG-21 / Mirage III sinifi hafif savunma avcisi (delta kanat, tek motor)", PPM_STD, 7.8, 15.6, 7.7, 2.4, 3, 150,
    "2 atimlik kisa ani vurus + hedefe kilitli tekli fuze; dalis yaparken 3'lu tarama", 0.30, "Hafif Savunma Avcisi", [])
reg("e_saldiri", build_saldiri, "Su-25 / A-10 sinifi yer saldiri jeti (cift motor, duz kanat)", PPM_STD, 14.8, 15.8, 7.9, 4.6, 8, 300,
    "genis 5'li roket yelpazesi + 2 top yan yana seri; yavas ilerler", 0.30, "Yer Saldiri Jeti", [])



def build_one(i, dmg, out, shadow):
    e = ENEMIES[i]
    fresh()
    G["dmg"] = dmg
    G["yc"] = e["yc"]
    G["cs"] = e["cs"]
    G["rng"] = random.Random(abs(hash(i)) % 1000 if False else sum(map(ord, i)))
    res = canvas_of(e)
    setup_scene(res, e["ppm"], shadow=shadow, samples=30 if shadow else 28, shadow_z=-(0.12 * max(e["ew"], e["eh"])) - 1.0)
    P = Pal(e["cs"])
    r = e["fn"](P) or {}
    if dmg:
        apply_damage(r.get("dmg", []), P)
    render(out)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    flags = [a for a in args if a.startswith("--")]
    args = [a for a in args if not a.startswith("--")]
    out = args[0] if args and (os.sep in args[0] or args[0].startswith(".")) else DEF_OUT
    ids = [a for a in args if a in ENEMIES] or list(ENEMIES)
    os.makedirs(out, exist_ok=True)
    for i in ids:
        build_one(i, False, os.path.join(out, i + ".png"), False)
        build_one(i, True, os.path.join(out, i + "_hasar.png"), False)
        if "--no-prev" not in flags:
            build_one(i, False, os.path.join(out, "_prev_%s.png" % i), True)
        print("TAMAM", i, canvas_of(ENEMIES[i]))
    write_manifest(out)
    if "--no-sheet" not in flags:
        fresh()
        make_sheet(out)


def write_manifest(out):
    items = []
    for i, e in ENEMIES.items():
        c = canvas_of(e)
        items.append(dict(id=i, ad=e["role"], real_class=e["cls"], size_px=[c, c], px_per_m=round(e["ppm"], 3),
                          extent_m=[round(e["ew"], 1), round(e["eh"], 1)], hit_radius_m=e["hitr"],
                          hit_radius_px=round(e["hitr"] * e["ppm"], 1), hp=e["hp"], fire_pattern=e["fire"], score=e["pts"],
                          sprite=i + ".png", sprite_damaged=i + "_hasar.png", nose="up(-Y ekran), oyunda 180 derece cevrilir",
                          faction="Vantor Sendikasi", sources=e["srcs"]))
    json.dump(dict(faction="Vantor Sendikasi", generator="tools/blender/enemies.py", note="ucaklar 19.69 px/m (256 px = 13 m); "
                   "30 m ustu ucaklar ve patronlar daha kucuk px/m", enemies=items),
              open(os.path.join(out, "enemies_manifest.json"), "w"), indent=1, ensure_ascii=False)


def make_sheet(out):
    ids = [i for i in ENEMIES if os.path.exists(os.path.join(out, "_prev_%s.png" % i))]
    if not ids:
        return
    CELL = 512
    cols = 3
    rows = (len(ids) + cols - 1) // cols
    H, Wd = rows * CELL, cols * CELL
    yy, xx = np.mgrid[0:H, 0:Wd]
    rng = np.random.default_rng(5)
    bg = np.zeros((H, Wd, 3), np.float32)
    for k, i in enumerate(ids):
        r, c = divmod(k, cols)
        rr = rows - 1 - r
        sl = (slice(rr * CELL, (rr + 1) * CELL), slice(c * CELL, (c + 1) * CELL))
        sea = (k + r) % 2 == 0
        X, Y = xx[sl], yy[sl]
        if sea:
            bg[sl][..., 0] = 0.10 + 0.015 * np.sin(X / 9.0 + Y / 13.0)
            bg[sl][..., 1] = 0.33 + 0.02 * np.sin(X / 11.0 - Y / 7.0)
            bg[sl][..., 2] = 0.40 + 0.02 * np.sin(X / 8.0 + Y / 15.0)
        else:
            bg[sl][..., 0] = 0.36 + 0.03 * np.sin(X / 17.0 + Y / 23.0)
            bg[sl][..., 1] = 0.40 + 0.03 * np.sin(X / 13.0 - Y / 19.0)
            bg[sl][..., 2] = 0.24 + 0.02 * np.sin(X / 21.0 + Y / 11.0)
    bg += (rng.random((H, Wd, 1)).astype(np.float32) - 0.5) * 0.035
    for k, i in enumerate(ids):
        im = bpy.data.images.load(os.path.join(out, "_prev_%s.png" % i))
        im.colorspace_settings.name = 'Non-Color'
        w, h = im.size
        px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
        r, c = divmod(k, cols)
        rr = rows - 1 - r
        oy, ox = rr * CELL + (CELL - h) // 2, c * CELL + (CELL - w) // 2
        a = px[..., 3:4]
        reg_ = bg[oy:oy + h, ox:ox + w]
        bg[oy:oy + h, ox:ox + w] = reg_ * (1 - a) + px[..., :3] * a
    out_im = np.concatenate([bg, np.ones((H, Wd, 1), np.float32)], axis=2)
    img = bpy.data.images.new("sheet", Wd, H, alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels = out_im.ravel().tolist()
    img.filepath_raw = os.path.join(out, "sheet.jpg")
    img.file_format = 'JPEG'
    bpy.context.scene.render.image_settings.quality = 88
    img.save()


main()
