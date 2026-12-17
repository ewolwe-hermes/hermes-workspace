"""Skyirs: yer nesneleri (tank, ucaksavar, kamyon, tanker, depo, varil, ev, kopru, yol, bunker, radar)
Blender 4.x ile prosedurel 3B model -> ustten (hafif egik, 17 derece, ortografik) sprite. OZGUN tasarim.

Kullanim:
  tools/blender/run_blender.sh tools/blender/world_objects.py [--out=DIR] [--fast] [--no-prev] [--only-final] [isim ...]
Isim verilmezse hepsi. Cikti (blender_out/world): <ad>_ok|hasar|yikik.png (seffaf), <ad>_namlu[_hasar].png (doner parca),
world_manifest.json, sheet.jpg. Deterministik (isim+durum'dan seed). Tum sprite'lar SABIT 6.4 px/birim (256 px = 40 birim).
Duzen: nesne ekranda yukari (+Y) bakar; isik/kamera aircraft.py ile ayni (ust-soldan gunes, egim 17 derece; yollar 0 derece = karo).
"""
import bpy, bmesh, math, json, sys, os, zlib, random
import numpy as np
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view

PPU = 6.4            # px / oyun birimi (256 px = 40 birim) - TUM nesnelerde sabit
TILT = 17.0
OUT = "/home/hermes/hermes-workspace/skyirs/blender_out/world"
SAMPLES = 24
SC = None
CAM = None
PARTS = {"body": [], "barrel": []}
CUR = "body"
MATS = {}
META = {}
RNG = random.Random(1)
GM = Matrix.Identity(4)
STATE = {"sc": 0.0, "base": 0.0, "R": 10.0, "hit": (0, 0, 0)}
IDM = Matrix.Identity(4)


def lin(h):
    c = [int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    return tuple(v ** 2.2 for v in c) + (1.0,)


# ======================= malzemeler =======================
def _n(nt, typ):
    return nt.nodes.new(typ)


def mat(color, rough=0.6, metal=0.0, var=0.22, stripe=None, scorch=True):
    key = (color, rough, metal, var, stripe, scorch, STATE["sc"], STATE["base"], tuple(STATE["hit"]), STATE["R"])
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    geo = _n(nt, "ShaderNodeNewGeometry")
    nz = _n(nt, "ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.45
    nz.inputs["Detail"].default_value = 5
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    cur = None
    base = lin(color)
    if stripe:
        c2, dirv, period, duty = stripe
        dot = _n(nt, "ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = dirv
        L.new(geo.outputs["Position"], dot.inputs[0])
        dv = _n(nt, "ShaderNodeMath")
        dv.operation = "DIVIDE"
        dv.inputs[1].default_value = period
        L.new(dot.outputs["Value"], dv.inputs[0])
        fr = _n(nt, "ShaderNodeMath")
        fr.operation = "FRACT"
        L.new(dv.outputs[0], fr.inputs[0])
        gt = _n(nt, "ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = duty
        L.new(fr.outputs[0], gt.inputs[0])
        ms = _n(nt, "ShaderNodeMixRGB")
        ms.inputs["Color1"].default_value = base
        ms.inputs["Color2"].default_value = lin(c2)
        L.new(gt.outputs[0], ms.inputs["Fac"])
        cur = ms.outputs["Color"]
    # kir/doku: gri carpani
    sh = _n(nt, "ShaderNodeMixRGB")
    sd = max(0.2, 1 - var * 1.8)
    sh.inputs["Color1"].default_value = (1, 1, 1, 1)
    sh.inputs["Color2"].default_value = (sd, sd, sd, 1)
    L.new(nz.outputs["Fac"], sh.inputs["Fac"])
    mu = _n(nt, "ShaderNodeMixRGB")
    mu.blend_type = "MULTIPLY"
    mu.inputs["Fac"].default_value = 1.0
    if cur is None:
        mu.inputs["Color1"].default_value = base
    else:
        L.new(cur, mu.inputs["Color1"])
    L.new(sh.outputs["Color"], mu.inputs["Color2"])
    cur = mu.outputs["Color"]
    if scorch and (STATE["sc"] > 0 or STATE["base"] > 0):
        n2 = _n(nt, "ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = 0.9
        n2.inputs["Detail"].default_value = 6
        L.new(geo.outputs["Position"], n2.inputs["Vector"])
        vd = _n(nt, "ShaderNodeVectorMath")
        vd.operation = "DISTANCE"
        vd.inputs[1].default_value = tuple(STATE["hit"])
        L.new(geo.outputs["Position"], vd.inputs[0])
        mr = _n(nt, "ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = STATE["R"]
        mr.inputs["To Min"].default_value = 1.0
        mr.inputs["To Max"].default_value = 0.0
        L.new(vd.outputs["Value"], mr.inputs["Value"])
        a = _n(nt, "ShaderNodeMath")
        a.operation = "MULTIPLY"
        a.inputs[1].default_value = STATE["sc"]
        L.new(mr.outputs["Result"], a.inputs[0])
        b2 = _n(nt, "ShaderNodeMath")
        b2.operation = "ADD"
        b2.inputs[1].default_value = STATE["base"]
        L.new(a.outputs[0], b2.inputs[0])
        c = _n(nt, "ShaderNodeMath")
        c.operation = "MULTIPLY_ADD"
        c.inputs[1].default_value = 0.8
        c.inputs[2].default_value = -0.4
        L.new(n2.outputs["Fac"], c.inputs[0])
        d = _n(nt, "ShaderNodeMath")
        d.operation = "ADD"
        d.use_clamp = True
        L.new(b2.outputs[0], d.inputs[0])
        L.new(c.outputs[0], d.inputs[1])
        sm = _n(nt, "ShaderNodeMixRGB")
        sm.inputs["Color2"].default_value = (0.028, 0.024, 0.022, 1)
        L.new(d.outputs[0], sm.inputs["Fac"])
        L.new(cur, sm.inputs["Color1"])
        cur = sm.outputs["Color"]
    L.new(cur, b.inputs["Base Color"])
    MATS[key] = m
    return m


def _out_mix(nt, sh_a, sh_b, fac_sock, fac_val=None):
    """Mix(A=seffaf, B=shader) -> Material Output."""
    L = nt.links
    mo = nt.nodes["Material Output"]
    mx = _n(nt, "ShaderNodeMixShader")
    tr = _n(nt, "ShaderNodeBsdfTransparent")
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(sh_b, mx.inputs[2])
    if fac_sock is not None:
        L.new(fac_sock, mx.inputs["Fac"])
    else:
        mx.inputs["Fac"].default_value = fac_val
    L.new(mx.outputs[0], mo.inputs["Surface"])


def patch_mat(color, c, r, gain=1.7, rough=0.95):
    m = bpy.data.materials.new("patch")
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color)
    b.inputs["Roughness"].default_value = rough
    geo = _n(nt, "ShaderNodeNewGeometry")
    vd = _n(nt, "ShaderNodeVectorMath")
    vd.operation = "DISTANCE"
    vd.inputs[1].default_value = tuple(c)
    L.new(geo.outputs["Position"], vd.inputs[0])
    mr = _n(nt, "ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = r
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    L.new(vd.outputs["Value"], mr.inputs["Value"])
    nz = _n(nt, "ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.2 / max(r, 1.0) * 3.0
    nz.inputs["Detail"].default_value = 4
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    t1 = _n(nt, "ShaderNodeMath")
    t1.operation = "MULTIPLY_ADD"
    t1.inputs[1].default_value = 0.9
    t1.inputs[2].default_value = -0.45
    L.new(nz.outputs["Fac"], t1.inputs[0])
    t2 = _n(nt, "ShaderNodeMath")
    t2.operation = "MULTIPLY_ADD"
    t2.use_clamp = True
    t2.inputs[1].default_value = gain
    L.new(mr.outputs["Result"], t2.inputs[0])
    L.new(t1.outputs[0], t2.inputs[2])
    g = _n(nt, "ShaderNodeMath")
    g.operation = "MULTIPLY"
    g.use_clamp = True
    g.inputs[1].default_value = 4.0
    L.new(mr.outputs["Result"], g.inputs[0])
    t3 = _n(nt, "ShaderNodeMath")
    t3.operation = "MULTIPLY"
    t3.use_clamp = True
    L.new(t2.outputs[0], t3.inputs[0])
    L.new(g.outputs[0], t3.inputs[1])
    _out_mix(nt, None, b.outputs[0], t3.outputs[0])
    return m


def smoke_mat(dark):
    m = bpy.data.materials.new("smoke")
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links
    b = nt.nodes["Principled BSDF"]
    v = dark
    b.inputs["Base Color"].default_value = (v, v, v * 1.02, 1)
    b.inputs["Roughness"].default_value = 1.0
    lw = _n(nt, "ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    inv = _n(nt, "ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    L.new(lw.outputs["Facing"], inv.inputs[1])
    geo = _n(nt, "ShaderNodeNewGeometry")
    nz = _n(nt, "ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.9
    nz.inputs["Detail"].default_value = 5
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    nm = _n(nt, "ShaderNodeMath")
    nm.operation = "MULTIPLY_ADD"
    nm.inputs[1].default_value = 0.9
    nm.inputs[2].default_value = 0.45
    L.new(nz.outputs["Fac"], nm.inputs[0])
    al = _n(nt, "ShaderNodeMath")
    al.operation = "MULTIPLY"
    al.use_clamp = True
    L.new(inv.outputs[0], al.inputs[0])
    L.new(nm.outputs[0], al.inputs[1])
    a2 = _n(nt, "ShaderNodeMath")
    a2.operation = "MULTIPLY"
    a2.inputs[1].default_value = 0.8
    a2.use_clamp = True
    L.new(al.outputs[0], a2.inputs[0])
    _out_mix(nt, None, b.outputs[0], a2.outputs[0])
    return m


def glow_mat(color, strength=7.0):
    m = bpy.data.materials.new("glow")
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links
    for n in list(nt.nodes):
        if n.type == "BSDF_PRINCIPLED":
            nt.nodes.remove(n)
    em = _n(nt, "ShaderNodeEmission")
    em.inputs["Color"].default_value = lin(color)
    em.inputs["Strength"].default_value = strength
    lw = _n(nt, "ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.4
    inv = _n(nt, "ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.use_clamp = True
    inv.inputs[0].default_value = 1.15
    L.new(lw.outputs["Facing"], inv.inputs[1])
    _out_mix(nt, None, em.outputs[0], inv.outputs[0])
    return m


def emat(color, strength=3.0):
    m = bpy.data.materials.new("em")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color)
    b.inputs["Emission Color"].default_value = lin(color)
    b.inputs["Emission Strength"].default_value = strength
    return m


# ======================= geometri =======================
def finish(bm, m, name="o", bev=0.0, smooth=False, shadow=True, part=None):
    if GM != IDM:
        bm.transform(GM)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    SC.collection.objects.link(ob)
    if m is not None:
        me.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if bev > 0:
        md = ob.modifiers.new("b", "BEVEL")
        md.width = bev
        md.segments = 2
        md.limit_method = "ANGLE"
        md.angle_limit = math.radians(35)
    if not shadow:
        ob.visible_shadow = False
    PARTS[part or CUR].append(ob)
    return ob


class grp:
    """with grp(matrix): icindeki tum geometri matrisle donusturulur (yikik parcalar, ayna)."""
    def __init__(self, M):
        self.M = M

    def __enter__(self):
        global GM
        self.old = GM
        GM = self.M @ GM
        return self

    def __exit__(self, *a):
        global GM
        GM = self.old


def T(x=0, y=0, z=0, rx=0, ry=0, rz=0, pivot=None):
    """Oteleme + (rx,ry,rz derece) donme. pivot verilirse donme pivot etrafinda, sonra oteleme."""
    R = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix().to_4x4()
    if pivot:
        p = Vector(pivot)
        return Matrix.Translation((x, y, z)) @ Matrix.Translation(p) @ R @ Matrix.Translation(-p)
    return Matrix.Translation((x, y, z)) @ R


def bx(c, s, m, rot=(0, 0, 0), bev=0.12, shadow=True):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= s[0]
        v.co.y *= s[1]
        v.co.z *= s[2]
    bm.transform(Matrix.Translation(c) @ Euler(rot, "XYZ").to_matrix().to_4x4())
    return finish(bm, m, "bx", min(bev, min(s) * 0.45), shadow=shadow)


def bxb(x, y, z0, sx, sy, sz, m, rz=0.0, bev=0.12, rot=None, shadow=True):
    return bx((x, y, z0 + sz / 2), (sx, sy, sz), m, rot or (0, 0, rz), bev, shadow)


def cyl(c, r, h, axis, m, seg=24, r2=None, rot=None, bev=0.0, shadow=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                          radius2=(r if r2 is None else r2), depth=h)
    for f in bm.faces:
        f.smooth = len(f.verts) <= 4
    R = {"Z": (0, 0, 0), "X": (0, math.pi / 2, 0), "Y": (-math.pi / 2, 0, 0)}[axis]
    M = Matrix.Translation(c) @ Euler(rot or (0, 0, 0), "XYZ").to_matrix().to_4x4() @ Euler(R, "XYZ").to_matrix().to_4x4()
    bm.transform(M)
    return finish(bm, m, "cy", bev, shadow=shadow)


def cylb(x, y, z0, r, h, m, **k):
    return cyl((x, y, z0 + h / 2), r, h, "Z", m, **k)


def sph(c, r, m, seg=14, rot=None, shadow=True):
    if not isinstance(r, (tuple, list)):
        r = (r, r, r)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(4, seg // 2), radius=1.0)
    for f in bm.faces:
        f.smooth = True
    for v in bm.verts:
        v.co.x *= r[0]
        v.co.y *= r[1]
        v.co.z *= r[2]
    bm.transform(Matrix.Translation(c) @ Euler(rot or (0, 0, 0), "XYZ").to_matrix().to_4x4())
    return finish(bm, m, "sp", shadow=shadow)


def surf(nu, nv, fn, m, smooth=True, shadow=True, name="sf"):
    bm = bmesh.new()
    vs = []
    for i in range(nu + 1):
        row = []
        for j in range(nv + 1):
            row.append(bm.verts.new(fn(i / nu, j / nv)))
        vs.append(row)
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
            f.smooth = smooth
    return finish(bm, m, name, shadow=shadow)


def prism(poly, z0, z1, m, bev=0.0, shadow=True):
    bm = bmesh.new()
    vs = [bm.verts.new((p[0], p[1], z0)) for p in poly]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    nv = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nv, vec=(0, 0, z1 - z0))
    return finish(bm, m, "pr", bev, shadow=shadow)


def prism_xz(poly, y0, y1, m, bev=0.0):
    bm = bmesh.new()
    vs = [bm.verts.new((p[0], y0, p[1])) for p in poly]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    nv = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nv, vec=(0, y1 - y0, 0))
    return finish(bm, m, "pxz", bev)


def prism_yz(poly, x0, x1, m, bev=0.0):
    bm = bmesh.new()
    vs = [bm.verts.new((x0, p[0], p[1])) for p in poly]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    nv = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nv, vec=(x1 - x0, 0, 0))
    return finish(bm, m, "pyz", bev)


def frustum(x, y, z0, w0, l0, w1, l1, h, m, dy1=0.0, dx1=0.0, rz=0.0, bev=0.12):
    v = [(-w0 / 2, -l0 / 2, 0), (w0 / 2, -l0 / 2, 0), (w0 / 2, l0 / 2, 0), (-w0 / 2, l0 / 2, 0),
         (-w1 / 2 + dx1, -l1 / 2 + dy1, h), (w1 / 2 + dx1, -l1 / 2 + dy1, h),
         (w1 / 2 + dx1, l1 / 2 + dy1, h), (-w1 / 2 + dx1, l1 / 2 + dy1, h)]
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in v]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([vs[i] for i in f])
    bm.transform(Matrix.Translation((x, y, z0)) @ Euler((0, 0, rz), "XYZ").to_matrix().to_4x4())
    return finish(bm, m, "fr", min(bev, min(w1, l1, h) * 0.4))


def beam(p0, p1, r, m, seg=6, shadow=True):
    a, b = Vector(p0), Vector(p1)
    d = b - a
    ln = d.length
    if ln < 1e-4:
        return None
    up = "X" if abs(d.y) > 0.95 * ln else "Y"
    q = d.to_track_quat("Z", up)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=ln)
    bm.transform(Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4())
    return finish(bm, m, "bm", shadow=shadow)


# ======================= efektler =======================
def patch(c, r, color, gain=1.7, z=None):
    c = (c[0], c[1], c[2] if z is None else z)
    cap = STATE.get("half", 99.0) - math.hypot(c[0] - STATE.get("cx", 0.0), c[1] - STATE.get("cy", 0.0))
    r = max(1.0, min(r, cap))      # yanik/krater lekesi kadraji kesmesin
    s = r * 1.3
    bm = bmesh.new()
    vs = [bm.verts.new((c[0] + dx * s, c[1] + dy * s, c[2])) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(vs)
    return finish(bm, patch_mat(color, c, r, gain), "patch", shadow=False)


def smoke(c, n=7, h=12.0, r0=1.4, grow=0.35, drift=(0.12, 0.5), dark=0.1):
    mm = [smoke_mat(dark * 0.5), smoke_mat(dark * 1.3)]
    for i in range(n):
        t = i / max(1, n - 1)
        for k in range(2):
            z = c[2] + t * h + RNG.uniform(-0.4, 0.4)
            r = (r0 + t * h * grow) * RNG.uniform(0.7, 1.05) * 0.8
            j = r * 0.45
            px = c[0] + drift[0] * (z - c[2]) + RNG.uniform(-j, j)
            py = c[1] + drift[1] * (z - c[2]) + RNG.uniform(-j, j)
            hw, hh = STATE.get("hw", 99.0), STATE.get("hh", 99.0)       # duman kadraji kesmesin
            r = min(r, hw * 0.9, hh * 0.9)
            ymax = STATE.get("cy", 0.0) + (hh - 0.6 - r - z * 0.30) / 0.95
            ymin = STATE.get("cy", 0.0) - (hh - 0.6 - r) / 0.95
            py = max(ymin, min(py, ymax))
            px = max(STATE.get("cx", 0.0) - hw + 0.6 + r, min(px, STATE.get("cx", 0.0) + hw - 0.6 - r))
            sph((px, py, z), r, mm[(i + k) % 2], seg=12, shadow=False)


def flame(c, h=3.0, w=1.2):
    cyl((c[0], c[1], c[2] + h / 2), w, h, "Z", glow_mat("#ff6a12", 6.0), seg=10, r2=0.05, shadow=False,
        rot=(RNG.uniform(-0.2, 0.2), RNG.uniform(-0.2, 0.2), 0))
    cyl((c[0], c[1], c[2] + h * 0.35), w * 0.55, h * 0.7, "Z", glow_mat("#ffd23a", 8.0), seg=8, r2=0.05, shadow=False)


def crater(c, r):
    patch((c[0], c[1], 0.02), r * 1.55, "#4a3a2b", gain=1.5)
    n = 20
    for i in range(n):
        a = 2 * math.pi * i / n + RNG.uniform(-0.12, 0.12)
        rr = r * RNG.uniform(0.95, 1.2)
        sph((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr, 0.12),
            (r * 0.2 * RNG.uniform(0.8, 1.4), r * 0.1 * RNG.uniform(0.8, 1.3), 0.4), mat("#4a3a2a", 1.0, var=0.5, scorch=False),
            seg=8, rot=(0, 0, a + math.pi / 2))
    patch((c[0], c[1], 0.05), r * 1.0, "#14100d", gain=2.4)


def scorch(c, r, z=0.015, color="#1a1511", gain=1.3):
    patch((c[0], c[1], z), r, color, gain)


def bent_metal(c, w, l, m, rz=0.0, bend=1.0, lift=0.3):
    k = RNG.uniform(0.6, 1.4)

    def fn(u, v):
        x = (u - 0.5) * w
        y = (v - 0.5) * l
        z = lift + bend * (v ** 2) * l * 0.35 + 0.15 * math.sin(u * 5 * k) * (1 + v)
        return (x, y, z)
    with grp(T(c[0], c[1], c[2], rz=rz)):
        surf(6, 8, fn, m, smooth=False, name="bent")


def rubble(c, rx, ry, n, smin, smax, mats, zmax=1.4):
    for i in range(n):
        s = RNG.uniform(smin, smax)
        x = c[0] + RNG.uniform(-rx, rx)
        y = c[1] + RNG.uniform(-ry, ry)
        bx((x, y, s * 0.35), (s * RNG.uniform(0.7, 1.5), s * RNG.uniform(0.7, 1.5), s * RNG.uniform(0.5, 1.0)),
           mats[RNG.randrange(len(mats))], rot=(RNG.uniform(-0.3, 0.3), RNG.uniform(-0.3, 0.3), RNG.uniform(0, 6.28)), bev=0.08)


def ragged_shell(c, r, H, a0, a1, m, nseg=36, z0=0.0, thick_in=True):
    p1, p2, p3 = RNG.uniform(0, 6), RNG.uniform(0, 6), RNG.uniform(0, 6)

    def hu(a):
        return H * min(1.0, 0.18 + 0.82 * abs(math.sin(1.6 * a + p1) * 0.55 + math.sin(4.3 * a + p2) * 0.3 + math.sin(9 * a + p3) * 0.15))

    def fn(u, v):
        a = a0 + (a1 - a0) * u
        return (c[0] + r * math.cos(a), c[1] + r * math.sin(a), z0 + hu(a) * v)
    surf(nseg, 3, fn, m, smooth=True, name="shell")


def sandbags(pts, m, rot_off=0.0):
    for (x, y, a) in pts:
        bx((x, y, 0.45), (2.3, 1.3, 0.9), m, rot=(0, 0, a), bev=0.35)


def tri_hole(c, r, color="#0c0a09", z=None, n=7):
    poly = []
    for i in range(n):
        a = 2 * math.pi * i / n + RNG.uniform(-0.2, 0.2)
        rr = r * RNG.uniform(0.6, 1.1)
        poly.append((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr))
    z0 = c[2] if z is None else z
    prism(poly, z0, z0 + 0.06, mat(color, 0.9, scorch=False), shadow=False)


# ======================= sahne / render =======================
def setup(samples):
    global SC, CAM
    SC = bpy.context.scene
    SC.render.engine = "CYCLES"
    SC.cycles.device = "CPU"
    SC.cycles.samples = samples
    SC.cycles.use_denoising = True
    SC.cycles.max_bounces = 3
    SC.cycles.transparent_max_bounces = 14
    SC.render.film_transparent = True
    SC.render.image_settings.file_format = "PNG"
    SC.render.image_settings.color_mode = "RGBA"
    SC.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.62, 0.7, 0.8, 1)
    bg.inputs["Strength"].default_value = 0.5
    SC.world = w
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 4.6
    sun.angle = math.radians(11)
    so = bpy.data.objects.new("sun", sun)
    SC.collection.objects.link(so)
    d = Vector((0.55, -0.35, -0.75)).normalized()      # ust-soldan (aircraft.py ile ayni)
    so.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.clip_start = 1.0
    cam.clip_end = 600.0
    CAM = bpy.data.objects.new("cam", cam)
    SC.collection.objects.link(CAM)
    SC.camera = CAM


def aim(cx, cy, cz, w, h, tilt=TILT):
    t = math.radians(tilt)
    D = 120.0
    CAM.location = (cx, cy - D * math.sin(t), cz + D * math.cos(t))
    CAM.rotation_euler = (t, 0, 0)
    CAM.data.ortho_scale = max(w, h) / PPU
    SC.render.resolution_x = w
    SC.render.resolution_y = h
    SC.render.resolution_percentage = 100
    bpy.context.view_layer.update()


def project(p, w, h):
    v = world_to_camera_view(SC, CAM, Vector(p))
    return (round(v.x * w, 1), round((1 - v.y) * h, 1))


def render(path):
    SC.render.filepath = path
    bpy.ops.render.render(write_still=True)


def alpha_bbox(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[::-1, :, 3]
    bpy.data.images.remove(im)
    ys, xs = np.where(a > 0.04)
    if len(xs) == 0:
        return (0, 0, 0, 0), True
    bb = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    touch = bb[0] <= 0 or bb[1] <= 0 or bb[2] >= w - 1 or bb[3] >= h - 1
    return bb, touch


def reset(st, name, samples):
    global CUR, MATS, PARTS, RNG, GM
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PARTS = {"body": [], "barrel": []}
    CUR = "body"
    MATS = {}
    GM = IDM
    META.clear()
    RNG = random.Random(zlib.crc32((name + st).encode()))
    STATE.update(sc=0.0, base=0.0, R=10.0, hit=(0, 0, 0))
    if st == "hasar":
        STATE.update(sc=1.0, base=0.1)
    elif st == "yikik":
        STATE.update(sc=0.0, base=0.84)
    setup(samples)


def set_part(p):
    global CUR
    CUR = p


# ======================= nesneler =======================


# ---------- ortak paletler ----------
def pal():
    return dict(
        dark=mat("#2a2d2e", 0.7, 0.2), steel=mat("#5a6065", 0.4, 0.7), rubber=mat("#17181a", 0.95),
        glass=mat("#1a2a34", 0.1, 0.3, scorch=False), conc=mat("#9b988e", 0.9, 0.0, var=0.3),
        sand=mat("#b9a578", 0.9), wood=mat("#7a5a3a", 0.85, var=0.35), rust=mat("#7a4b32", 0.8, 0.3, var=0.4),
        char=mat("#1b1816", 0.9, scorch=False), earth=mat("#5a4632", 1.0, var=0.4, scorch=False))


# ======================= TANK =======================
TANKS = {
    "tank_hafif": dict(L=15, W=9, tw=2.2, hh=1.8, tr=2.9, th=1.4, bl=8.5, br=0.42, body="#8f8b58", acc="#e0cf86", mb=False, ant=False),
    "tank_orta": dict(L=18, W=11, tw=2.7, hh=2.2, tr=3.5, th=1.7, bl=10.5, br=0.55, body="#58693a", acc="#e0cf86", mb=False, ant=True),
    "tank_agir": dict(L=21, W=13.4, tw=3.2, hh=2.6, tr=4.4, th=2.1, bl=13.0, br=0.78, body="#41503a", acc="#d9a94a", mb=True, ant=True),
}


def build_tank(st, name):
    P = TANKS[name]
    L, W, tw, hh, tr, th = P["L"], P["W"], P["tw"], P["hh"], P["tr"], P["th"]
    STATE["hit"] = (0.5, -L * 0.18, 3.5)
    STATE["R"] = L * 0.55
    body = mat(P["body"], 0.55, 0.15, var=0.3)
    acc = mat(P["acc"], 0.6)
    p = pal()
    trk = mat("#25252a", 0.9, stripe=("#111113", (0, 1, 0), 0.9, 0.55), var=0.2)
    ty = 0.4
    Wh = W - 2 * tw + 0.8
    Hh = hh + 1.0
    z_top = 1.0 + Hh
    if st == "yikik":
        crater((0, -0.5, 0), L * 0.58)
        scorch((0, 0), L * 1.1)
    for sx in (-1, 1):
        cx = sx * (W / 2 - tw / 2)
        broken = (st == "yikik" and sx == 1)
        ll = L * 0.55 if broken else L
        yy = -L * 0.225 if broken else 0
        bx((cx, yy, 1.3), (tw, ll, 2.6), trk, bev=min(0.8, tw * 0.35))
        bx((cx + sx * tw * 0.36, yy, 2.75), (tw * 0.34, ll - 1.4, 0.3), body, bev=0.1)      # dis camurluk seridi
    if st == "yikik":
        for i in range(5):            # kopmus palet parcalari
            bx((W / 2 + RNG.uniform(-1, 3.5), L * RNG.uniform(0.0, 0.45), 0.25),
               (tw * 0.9, RNG.uniform(1.2, 2.6), 0.4), trk, rot=(0, 0, RNG.uniform(-0.8, 0.8)), bev=0.1)
    # govde
    frustum(0, 0, 1.0, Wh, L - 0.8, Wh * 0.9, L - 3.2, Hh, body, dy1=-0.3, bev=0.25)
    # on cam/ark plaka cizgisi + motor izgarasi
    bx((0, -L * 0.3, z_top + 0.12), (Wh * 0.72, L * 0.26, 0.3), mat("#3a3d3b", 0.6, 0.3, stripe=("#1a1b1b", (0, 1, 0), 0.7, 0.5)), bev=0.08)
    for sx in (-1, 1):
        bx((sx * Wh * 0.38, L * 0.1, z_top + 0.1), (0.9, 1.6, 0.35), p["dark"], bev=0.1)   # on far/lamba
        if P["mb"]:
            bx((sx * (W / 2 + 0.15), -L * 0.38, 3.2), (0.6, 3.0, 1.1), p["rust"], bev=0.1)   # yakit varili kutusu
    if P["ant"]:
        beam((-Wh * 0.35, -L * 0.36, z_top), (-Wh * 0.35 - 0.3, -L * 0.36 - 0.6, z_top + 6.0), 0.07, p["dark"], seg=5)
    # kule
    if st != "yikik":
        tz = z_top
        cyl((0, ty, tz + 0.2), tr * 1.04, 0.4, "Z", p["dark"], seg=22)
        cyl((0, ty, tz + 0.4 + th / 2), tr, th, "Z", body, seg=22, r2=tr * 0.86, bev=0.1)
        bx((0, ty - tr * 0.85, tz + 0.4 + th * 0.5), (tr * 1.5, tr * 0.8, th * 0.95), body, bev=0.35)
        roof = tz + 0.4 + th
        prism([(-tr * 0.28, ty + tr * 0.05), (tr * 0.28, ty + tr * 0.05), (0, ty + tr * 0.62)], roof, roof + 0.07, acc, shadow=False)
        cylb(tr * 0.40, ty - tr * 0.25, roof, tr * 0.26, 0.55, body, seg=14)
        cylb(tr * 0.40, ty - tr * 0.25, roof + 0.55, tr * 0.17, 0.08, p["dark"], seg=12)
        cylb(-tr * 0.42, ty - tr * 0.1, roof, tr * 0.2, 0.3, p["dark"], seg=12)
        if P["mb"]:
            cylb(-tr * 0.2, ty - tr * 0.62, roof, tr * 0.14, 0.7, body, seg=10)
        beam((tr * 0.4 + 0.2, ty - tr * 0.25, roof + 0.6), (tr * 0.4 + 0.2, ty - tr * 0.25 + 1.4, roof + 0.7), 0.1, p["steel"], seg=5)
        zb = tz + 0.4 + th * 0.55
        # --- namlu (doner parca) ---
        set_part("barrel")
        y0 = ty + tr * 0.85
        bx((0, y0 + 0.5, zb), (tr * 0.95, 1.8, th * 0.9), body, bev=0.3)
        cyl((0, y0 + 0.3 + P["bl"] / 2, zb), P["br"], P["bl"], "Y", p["steel"], seg=14)
        if name == "tank_orta":
            cyl((0, y0 + P["bl"] * 0.38, zb), P["br"] * 1.5, P["bl"] * 0.34, "Y", body, seg=14)
        if P["mb"]:
            bx((0, y0 + P["bl"] - 0.2, zb), (P["br"] * 3.0, 1.9, P["br"] * 2.4), p["dark"], bev=0.12)
        cyl((0, y0 + 0.3 + P["bl"] - 0.35, zb), P["br"] * 1.25, 0.7, "Y", p["dark"], seg=12)
        set_part("body")
        META["pivot"] = (0, ty, zb)
        META["reach"] = y0 + P["bl"] + 0.5
    else:
        # kule firlamis: yana dusmus, delik kule halkasi
        tz = z_top
        tri_hole((0, ty, tz + 0.02), tr * 0.95, n=9)
        with grp(T(W * 0.5 + tr * 0.5, -L * 0.1, 0.4, rx=18, ry=-26, rz=35)):
            cyl((0, 0, th / 2 + 0.2), tr, th, "Z", body, seg=22, r2=tr * 0.86, bev=0.1)
            bx((0, -tr * 0.85, th * 0.5 + 0.2), (tr * 1.5, tr * 0.8, th * 0.95), body, bev=0.35)
            cylb(tr * 0.40, -tr * 0.25, th + 0.2, tr * 0.26, 0.5, body, seg=12)
        beam((-W * 0.8, L * 0.2, 0.6), (-W * 0.55 - 3.0, L * 0.2 + P["bl"] * 0.8, 1.0), P["br"], p["steel"])
        bent_metal((-W * 0.2, -L * 0.55, 0), 3.0, 3.2, p["steel"], rz=0.6)
        bent_metal((W * 0.55, L * 0.45, 0), 2.4, 3.0, body, rz=-0.4)
        rubble((0, 0), W * 0.9, L * 0.7, 5, 0.5, 1.2, [p["char"], body])
        flame((0.5, -L * 0.3, z_top), 1.8, 0.8)
    if st == "hasar":
        tri_hole((1.2, -L * 0.2, z_top + 0.4), 1.1)
        patch((-1.5, -L * 0.15, z_top + 0.45), 2.2, "#0e0c0b", 2.0)
        smoke((0.3, -L * 0.32, z_top + 0.4), n=6, h=10, r0=1.2, drift=(0.1, 0.55))
        flame((0.5, -L * 0.30, z_top + 0.2), 1.6, 0.7)
    elif st == "yikik":
        smoke((0.3, -L * 0.3, z_top), n=4, h=6, r0=1.0, dark=0.15)


# ======================= UCAKSAVAR =======================
def build_aa(st, name):
    p = pal()
    STATE["hit"] = (0.8, -1, 3)
    STATE["R"] = 6
    bag = mat("#a8956a", 1.0, var=0.4)
    olive = mat("#566437", 0.55, 0.2, var=0.3)
    if st == "yikik":
        crater((0, 0, 0), 7.2)
        scorch((0, 0), 11)
    n = 16
    for i in range(n):
        a = 2 * math.pi * i / n
        if st == "yikik" and RNG.random() < 0.4:
            continue
        if abs(((a + math.pi / 2) + math.pi) % (2 * math.pi) - math.pi) < 0.35:
            continue      # on kapi: bosluk (ust-sol)
        for lay in (0, 1):
            aa_ = a + lay * 0.2
            if st == "yikik" and lay == 1 and RNG.random() < 0.5:
                continue
            bx((6.0 * math.cos(aa_), 6.0 * math.sin(aa_), 0.45 + lay * 0.85), (2.5, 1.5, 0.9), bag, rot=(0, 0, aa_ + math.pi / 2), bev=0.4)
    cylb(0, 0, 0, 4.4, 0.5, p["conc"], seg=18, bev=0.1)
    cylb(0, 0, 0.5, 2.0, 2.0, p["steel"], seg=14)
    bx((-2.4, -2.6, 0.9), (1.8, 1.0, 1.4), p["rust"], bev=0.15)      # mühimmat kutusu
    bx((2.6, -2.2, 0.9), (1.6, 1.0, 1.0), olive, bev=0.15)
    if st != "yikik":
        set_part("barrel")
        zp = 3.2
        cylb(0, 0, 2.5, 1.9, 1.0, olive, seg=16)
        # kalkan
        def fn(u, v):
            a = -0.9 + 1.8 * u
            return (3.0 * math.sin(a), 1.3 + 1.2 * math.cos(a) - 1.0, 3.4 + v * 2.4)
        surf(8, 1, fn, olive, smooth=True, name="shield")
        for sx in (-1, 1):
            cyl((sx * 2.7, -0.4, 4.0), 0.9, 1.6, "Z", p["dark"], seg=12)       # sarjor tamburu
            cyl((sx * 0.85, 4.6, 4.4), 0.34, 8.4, "Y", p["steel"], seg=10, rot=(0.35, 0, 0))   # elevasyonlu namlu
            cyl((sx * 0.85, 8.2, 5.7), 0.55, 1.1, "Y", p["dark"], seg=10, rot=(0.35, 0, 0))
        bx((0, -1.6, 3.0), (2.0, 1.4, 0.4), p["dark"], bev=0.1)      # koltuk
        bx((0, 1.0, 4.3), (2.6, 2.6, 1.3), olive, bev=0.3)           # kundak/muhafaza
        set_part("body")
        META["pivot"] = (0, 0, zp)
        META["reach"] = 10.0
    else:
        bent_metal((2.5, 2.0, 0), 2.6, 3.0, olive, rz=0.5)
        bx((-3, 2, 0.5), (3.0, 2.2, 1.0), olive, rot=(0.3, 0.2, 0.7), bev=0.3)
        beam((-4, -3, 0.5), (-1, 5.5, 0.9), 0.34, p["steel"])
        beam((3.5, -2, 0.4), (6.5, 4.5, 1.2), 0.34, p["steel"])
        rubble((0, 0), 4, 4, 5, 0.5, 1.2, [p["char"], olive])
        smoke((0, 0, 1), n=4, h=6, r0=1.0, dark=0.15)
    if st == "hasar":
        patch((0.5, 0, 5.4), 1.8, "#0e0c0b", 2.0)
        smoke((0.5, 0.5, 5.5), n=6, h=9, r0=1.2)
        flame((0.5, 0, 5.2), 1.5, 0.6)


# ======================= KAMYON / TANKER =======================
def truck_base(st, cabcol="#6d7b4b"):
    p = pal()
    cab = mat(cabcol, 0.55, 0.15, var=0.3)
    wheelpos = [(6.2, 0), (-3.4, 0), (-7.4, 0)]
    if st == "yikik":
        crater((0, -0.5, 0), 11)
        scorch((0, 0), 16)
    for ay, _ in wheelpos:
        for sx in (-1, 1):
            if st == "yikik" and ay < 0 and sx == 1:
                continue
            cyl((sx * 3.5, ay, 1.6), 1.6, 1.5, "X", p["rubber"], seg=16, bev=0.08)
            cyl((sx * 3.5, ay, 1.6), 0.7, 1.6, "X", p["steel"], seg=10)
    bx((0, -0.5, 1.7), (5.4, 19.5, 1.0), p["dark"], bev=0.2)
    if st == "yikik":
        cyl((-6.5, -1, 0.75), 1.6, 1.5, "Z", p["rubber"], seg=16)
        bent_metal((4.5, -5, 0), 2.6, 3.0, cab, rz=0.4)
        bent_metal((-5, 5.5, 0), 2.2, 3.0, cab, rz=1.2)
        bx((0, 4.0, 2.2), (6.0, 4.2, 2.0), cab, bev=0.3)           # cop kabin govdesi
        tri_hole((0, 4.0, 4.25), 2.0)
        bx((0, 7.8, 2.2), (5.4, 4.2, 1.2), cab, rot=(0.0, 0.25, 0.0), bev=0.3)
        rubble((0, 0), 3.5, 8, 6, 0.6, 1.3, [p["char"], cab])
        return cab
    # kaput + kabin
    bx((0, 8.0, 3.3), (5.6, 4.2, 2.4), cab, bev=0.5)
    frustum(0, 3.8, 2.2, 6.2, 4.2, 6.0, 3.0, 3.6, cab, dy1=-0.6, bev=0.35)
    bx((0, 5.28, 4.1 + 0.05), (5.2, 0.12, 2.0), p["glass"], rot=(math.radians(18.4), 0, 0), bev=0.02)
    for sx in (-1, 1):
        bx((sx * 3.12, 3.4, 4.5), (0.1, 2.4, 1.5), p["glass"], bev=0.02)
        bx((sx * 3.9, 6.0, 4.1), (0.7, 0.4, 0.9), p["dark"], bev=0.05)   # ayna
        bx((sx * 2.1, 10.2, 3.2), (1.0, 0.2, 0.8), mat("#f4e7a8", 0.2, scorch=False), bev=0.04)
        bx((sx * 2.9, -10.4, 2.4), (0.9, 0.2, 0.7), mat("#c22020", 0.3, scorch=False), bev=0.04)
    bx((0, 10.2, 2.6), (4.0, 0.25, 1.5), p["dark"], bev=0.05)
    bx((0, 10.4, 1.6), (6.4, 0.7, 0.7), p["steel"], bev=0.2)
    cylb(-3.4, 3.0, 2.8, 0.32, 5.0, p["steel"], seg=8)
    return cab


def build_truck(st, name):
    p = pal()
    STATE["hit"] = (0.5, 2, 4)
    STATE["R"] = 9
    cab = truck_base(st)
    tarp = mat("#7d845a", 0.9, var=0.3, stripe=("#6c7349", (0, 1, 0), 1.7, 0.88))
    if st == "yikik":
        for k in range(5):
            y = -9 + k * 2.4
            pts = [(-3.2, y, 2.3), (-2.4, y, 4.5), (0, y, 5.4), (2.4, y, 4.5), (3.2, y, 2.3)]
            for a, b in zip(pts, pts[1:]):
                beam(a, b, 0.14, p["char"], seg=5)
        bx((0, -4.5, 2.0), (6.6, 12.0, 0.5), p["char"], bev=0.1)
        bx((-1.5, -6, 2.6), (2.0, 1.8, 1.2), p["wood"], rot=(0, 0, 0.5))
        return
    bx((0, -4.8, 2.4), (6.6, 12.8, 0.5), p["wood"], bev=0.1)
    for sx in (-1, 1):
        bx((sx * 3.15, -4.8, 3.1), (0.3, 12.8, 1.0), cab, bev=0.08)
    bx((0, -10.5, 3.0), (6.6, 0.3, 1.2), cab, bev=0.08)

    def tarp_seg(y0, y1):
        def fn(u, v):
            a = math.pi * u
            return (3.3 * math.cos(a), y0 + (y1 - y0) * v, 2.6 + 2.9 * math.sin(a))
        surf(14, 6, fn, tarp, smooth=True, name="tarp")
    if st == "ok":
        tarp_seg(-10.2, 0.4)
    else:
        tarp_seg(-10.2, -6.8)
        tarp_seg(-3.0, 0.4)
        for y in (-5.8, -4.0):
            pts = [(-3.2, y, 2.6), (-2.4, y, 4.8), (0, y, 5.6), (2.4, y, 4.8), (3.2, y, 2.6)]
            for a, b in zip(pts, pts[1:]):
                beam(a, b, 0.14, p["char"], seg=5)
        bx((0.5, -4.8, 3.0), (3.2, 2.4, 1.0), p["wood"], rot=(0, 0, 0.25))
        bent_metal((1.8, -5.0, 4.0), 3.0, 3.0, tarp, rz=0.3, bend=1.6, lift=0.0)
        tri_hole((0, -4.9, 2.7), 1.8)
        smoke((0, 6.0, 5.2), n=6, h=10, r0=1.2)
        flame((0, 8.2, 4.5), 1.4, 0.6)


def build_tanker(st, name):
    p = pal()
    STATE["hit"] = (0.0, -4.5, 6.5)
    STATE["R"] = 10
    cab = truck_base(st, "#6d7b4b")
    silver = mat("#b9bec0", 0.38, 0.75, var=0.2)
    red = mat("#b02a22", 0.5, 0.2, var=0.2)
    yel = mat("#e0b020", 0.5, var=0.2)
    zc = 5.5
    if st == "yikik":
        # acilmis tank kabugu (alt yarim) + ayri kivrik parca
        def half(u, v):
            a = math.pi * (1.0 + 0.9 * u) + 0.0
            return (3.1 * math.cos(a), -9.5 + v * 8.0, 2.4 + 3.1 + 3.1 * math.sin(a) * 0.9)
        surf(14, 3, half, silver, smooth=True, name="halfshell")
        def rolled(u, v):
            a = math.pi * 1.1 * u
            return (6.5 + 2.2 * math.cos(a) * 0.7, -6 + v * 5.0, 0.5 + 2.2 * math.sin(a))
        surf(10, 3, rolled, silver, smooth=True, name="roll")
        bx((0, -10.5, 1.0), (3.6, 1.2, 1.8), p["char"], rot=(0, 0, 0.3))
        flame((0, -5.0, 2.6), 2.2, 1.0)
        flame((1.5, -8.0, 2.4), 1.5, 0.7)
        smoke((0, -5.0, 2.8), n=6, h=9, r0=1.3, dark=0.07)
        return
    for yy in (-8.4, -1.0):
        bx((0, yy, 3.0), (5.0, 1.2, 1.4), p["dark"], bev=0.1)
    cyl((0, -4.6, zc), 3.1, 12.0, "Y", silver, seg=32)
    for yy in (-10.6, 1.4):
        sph((0, yy + (0.45 if yy < 0 else -0.45), zc), (3.1, 0.9, 3.1), silver, seg=24)
    cyl((0, -4.6, zc), 3.15, 2.0, "Y", red, seg=32)
    for yy in (-9.0, 0.0):
        cyl((0, yy, zc), 3.14, 0.8, "Y", yel, seg=32)
    bx((0, -4.6, zc + 3.05), (1.3, 10.5, 0.35), p["dark"], bev=0.05)
    for yy in (-8.2, -4.6, -1.0):
        cylb(0, yy, zc + 3.0, 0.95, 0.6, silver, seg=14)
        cylb(0, yy, zc + 3.6, 0.75, 0.15, p["dark"], seg=12)
    bx((0, -11.0, 2.0 + 1.2), (3.8, 1.3, 2.4), p["steel"], bev=0.15)
    cyl((-1.0, -11.8, 3.0), 0.28, 2.4, "X", p["dark"], seg=8)
    beam((3.2, -9.0, 3.0), (3.2, -9.0, 7.0), 0.1, p["steel"], seg=4)       # merdiven
    beam((3.6, -9.0, 3.0), (3.6, -9.0, 7.0), 0.1, p["steel"], seg=4)
    if st == "hasar":
        patch((0.8, -4.6, zc + 3.1), 2.8, "#0b0908", 2.0)
        bx((-0.5, -2.0, zc + 3.15), (1.8, 1.4, 0.2), p["char"], rot=(0, 0, 0.4), bev=0.03)
        smoke((0.8, -4.2, zc + 3.2), n=7, h=11, r0=1.3, dark=0.07)
        flame((0.8, -4.6, zc + 3.1), 2.2, 0.9)
        flame((-0.5, -2.0, zc + 3.1), 1.4, 0.6)


# ======================= DEPO TANKI =======================
def build_depo(st, name):
    p = pal()
    R, H = 14.0, 11.0
    STATE["hit"] = (2, 1, 11)
    STATE["R"] = 13
    shell = mat("#a9aaa4", 0.55, 0.3, var=0.28, stripe=("#7e807b", (0, 0, 1), 2.75, 0.93))
    roofm = mat("#8f938f", 0.5, 0.4, var=0.3)
    pipe = mat("#a23a2e", 0.45, 0.5, var=0.25)
    pipe2 = mat("#3c5e86", 0.45, 0.5, var=0.25)
    if st == "yikik":
        crater((0, 0, 0), 11)
        scorch((0, 0), 24, color="#14100d")
        patch((0, 0, 0.1), 15, "#17130f", 3.0)
        ragged_shell((0, 0, 0), R, H, 0.2, 4.2, shell, nseg=40)
        ragged_shell((0, 0, 0), R - 0.1, H * 0.35, 4.2, 6.2, shell, nseg=16)
        bent_metal((7, -6, 0), 9, 8, roofm, rz=0.7, bend=0.8, lift=0.2)
        bent_metal((-8, 7, 0), 7, 6, roofm, rz=-0.5, bend=1.2, lift=0.3)
        beam((12, -3, 0.8), (22, 2, 1.0), 0.7, pipe)
        beam((-4, 14, 0.6), (4, 21, 0.9), 0.7, pipe2)
        rubble((0, 0), 11, 11, 7, 0.8, 1.8, [p["char"], p["rust"]])
        bx((17, 5, 0), (4, 3, 2.0), p["char"], rot=(0, 0, 0.4), bev=0.3)
        flame((-2, -3, 0.3), 3.0, 1.4)
        smoke((-2, -3, 1), n=6, h=10, r0=2.0, dark=0.07, grow=0.28)
        return
    cyl((0, 0, H / 2), R, H, "Z", shell, seg=64)
    cyl((0, 0, H - 0.3), R + 0.35, 0.6, "Z", p["steel"], seg=64)
    sph((0, 0, H), (R - 0.2, R - 0.2, 1.6), roofm, seg=48)
    # katwalk halkasi (cevre rayi)
    for i in range(48):
        a = 2 * math.pi * i / 48
        if 0.0 <= a < 0.0:
            continue
        beam((R * math.cos(a), R * math.sin(a), H + 0.2), (R * math.cos(a), R * math.sin(a), H + 1.2), 0.1, p["dark"], seg=4)
    cyl((0, 0, H + 1.2), R + 0.05, 0.2, "Z", p["dark"], seg=64, r2=R + 0.05, rot=None)
    # spiral merdiven
    for i in range(30):
        a = 0.2 + i * 0.105
        x, y = (R + 0.9) * math.cos(a), (R + 0.9) * math.sin(a)
        bx((x, y, 0.4 + i * (H - 0.4) / 30), (1.4, 1.8, 0.2), p["dark"], rot=(0, 0, a), bev=0.04)
    # ust borulari: ana hat X yonunde, dirsek asagi, yan hat
    zt = H + 1.9
    cyl((0, 3.0, zt), 0.75, 2 * R - 3, "X", pipe, seg=14)
    cyl((0, -6.0, zt), 0.5, 2 * R - 8, "X", pipe2, seg=12)
    cyl((R - 0.5, 3.0, zt), 0.75, 0.0001 + 1.0, "X", pipe, seg=14)
    sph((R - 1.2, 3.0, zt), 0.95, pipe, seg=12)
    cylb(R - 1.2, 3.0, 0.0, 0.75, zt, pipe, seg=14)                    # dikey iniş borusu
    cyl((R + 3.5, 3.0, 0.9), 0.75, 8.0, "X", pipe, seg=14)             # yer hatti
    sph((R + 7.5, 3.0, 0.9), 0.95, pipe, seg=12)
    cyl((R + 7.5, 1.0, 0.9), 0.7, 5.0, "Y", pipe, seg=12)
    bx((R + 6.8, -3.0, 1.2), (4.0, 3.2, 2.4), p["rust"], bev=0.2)      # pompa kutusu
    for k, xv in enumerate((-8, 0, 8)):
        cylb(xv, 3.0, zt + 0.7, 0.65, 0.18, mat("#c0281f", 0.5, scorch=False), seg=12)        # vana carki
        beam((xv, 3.0, zt), (xv, 3.0, zt + 0.7), 0.15, p["dark"], seg=5)
    cylb(-6, -6, H + 1.0, 0.9, 1.0, p["steel"], seg=14)
    cylb(6, -8, H + 0.5, 0.7, 0.7, p["steel"], seg=12)
    cylb(0, -2, H + 1.0, 1.4, 0.5, p["dark"], seg=16)                  # menhol
    if st == "hasar":
        tri_hole((-5, -5, H + 1.6), 4.0, z=H + 1.62)
        patch((-5, -5, H + 1.7), 5.5, "#0c0a09", 2.0)
        bent_metal((-9, 1, H + 1.4), 4.0, 4.0, roofm, rz=0.6, bend=1.4, lift=0.1)
        smoke((-5, -5, H + 1.8), n=8, h=14, r0=2.2, dark=0.06, grow=0.3)
        flame((-5, -5, H + 1.7), 3.6, 1.8)
        flame((-8, -3, H + 1.6), 2.2, 1.1)


# ======================= VARIL =======================
DRUMCOL = {"kirmizi": "#b8322a", "mavi": "#2e63a6", "sari": "#d9a826"}


def drum(x, y, col, st, rot=0.0, flat=False):
    p = pal()
    r, h = 2.3, 3.2
    cm = mat(col, 0.4, 0.55, var=0.25)
    dm = mat(col, 0.5, 0.5, var=0.3)
    lid = mat("#8e9498", 0.35, 0.8)
    if flat:
        return
    cylb(x, y, 0, r, h, cm, seg=22)
    for z in (h * 0.3, h * 0.65):
        cylb(x, y, z, r * 1.035, 0.28, dm, seg=22)
    cylb(x, y, h - 0.08, r * 1.04, 0.28, lid, seg=22)
    cylb(x, y, h + 0.1, r * 0.86, 0.1, dm, seg=22)
    for dx, dy in ((0.9, 0.6), (-0.9, -0.8)):
        cylb(x + dx * math.cos(rot) - dy * math.sin(rot), y + dx * math.sin(rot) + dy * math.cos(rot), h + 0.18, 0.34, 0.25, lid, seg=10)


def broken_drum(x, y, col, ang):
    cm = mat(col, 0.5, 0.4, var=0.3)
    ragged_shell((x, y), 2.3, 3.0, ang, ang + 4.2, cm, nseg=12)
    cyl((x + 2.6, y - 1.0, 0.08), 2.0, 0.12, "Z", mat("#6e7478", 0.5, 0.6), seg=16)


def build_varil(st, name, color, count):
    p = pal()
    col = DRUMCOL[color]
    STATE["hit"] = (0.3, 0.2, 2.5)
    STATE["R"] = 4.0 if count == 1 else 7
    pos = [(0, 0)] if count == 1 else [(-2.7, -2.7), (2.7, -2.6), (-2.6, 2.7), (2.8, 2.6)]
    if st == "yikik":
        fuel = color == "kirmizi"
        scorch((0, 0), 5.5 if count == 1 else 11, color="#120e0c")
        scorch((0.5, -0.5), 3.3 if count == 1 else 6.5, z=0.03, color="#0b0908", gain=2.0)
        if count == 1:
            broken_drum(0, 0, col, 0.3)
            bent_metal((-2.2, 1.8, 0), 2.0, 2.4, mat(col, 0.5, 0.4), rz=0.5)
        else:
            for k, (x, y) in enumerate(pos):
                if k % 2 == 0:
                    broken_drum(x, y, col, k * 1.3)
                else:
                    bent_metal((x, y, 0), 2.4, 2.8, mat(col, 0.5, 0.4), rz=k)
            for i in range(5):
                bx((RNG.uniform(-5, 5), RNG.uniform(-5, 5), 0.18), (RNG.uniform(3, 5), 0.8, 0.3), p["char"], rot=(0, 0, RNG.uniform(0, 3)))
        flame((0, 0, 0.2), 1.2, 0.6)
        return
    if count == 4:
        bx((0, 0, 0.3), (11.8, 11.8, 0.6), p["wood"], bev=0.1)
        for k in (-3.5, 0, 3.5):
            bx((0, k, 0.62), (11.8, 1.5, 0.12), mat("#6a4b2e", 0.9, scorch=True), bev=0.03)
    z0 = 0.6 if count == 4 else 0
    with grp(T(0, 0, z0)):
        for k, (x, y) in enumerate(pos):
            drum(x, y, col, st, rot=k)
    if st == "hasar":
        hp = (0.5, 0.2, 3.5 + z0)
        patch((hp[0], hp[1], 3.4 + z0), 1.6, "#0d0b0a", 2.0)
        if count == 1:
            smoke((0.3, 0.2, 3.5), n=5, h=6, r0=0.9, dark=0.08)
            flame((0.4, 0.2, 3.4), 1.6, 0.8)
        else:
            patch((-2.7, -2.7, 3.4 + z0), 1.5, "#0d0b0a", 2.0)
            smoke((0.3, 0.2, 3.7), n=6, h=8, r0=1.2, dark=0.08)
            flame((-2.7, -2.7, 3.4 + z0), 1.5, 0.7)
        scorch((0, 0), 4 if count == 1 else 8, z=0.01)



# ======================= EVLER =======================
def ruin(w, d, hmax, mw, mr, mroof, cx=0.0, cy=0.0, nrub=None):
    p = pal()
    bx((cx, cy, 0.12), (w, d, 0.25), p["conc"], bev=0.05)
    for side in range(4):
        horiz = side < 2
        Ln = w if horiz else d
        sgn = -1 if side % 2 == 0 else 1
        pos = -Ln / 2
        while pos < Ln / 2 - 1:
            seg = min(RNG.uniform(3.0, 7.0), Ln / 2 - pos)
            h = RNG.uniform(0.5, hmax * 0.6) if RNG.random() > 0.3 else 0.0
            mid = pos + seg / 2
            if h > 0.3:
                if horiz:
                    bx((cx + mid, cy + sgn * d / 2, h / 2), (seg, 0.8, h), mw, rot=(RNG.uniform(-0.05, 0.05), RNG.uniform(-0.08, 0.08), 0), bev=0.1)
                else:
                    bx((cx + sgn * w / 2, cy + mid, h / 2), (0.8, seg, h), mw, rot=(RNG.uniform(-0.08, 0.08), RNG.uniform(-0.05, 0.05), 0), bev=0.1)
            pos += seg + RNG.uniform(0.2, 1.8)
    n = nrub or int(w * d / 14)
    rubble((cx, cy), w * 0.45, d * 0.42, n, 0.8, 2.4, [mr, mw, p["char"]])
    for i in range(5):
        a = (cx + RNG.uniform(-w * 0.35, w * 0.35), cy + RNG.uniform(-d * 0.3, d * 0.3), 0.6)
        b = (a[0] + RNG.uniform(-5, 5), a[1] + RNG.uniform(-4, 4), RNG.uniform(0.9, 2.2))
        beam(a, b, 0.22, p["wood"], seg=5)
    if mroof is not None:
        for i in range(3):
            bx((cx + RNG.uniform(-w * 0.3, w * 0.3), cy + RNG.uniform(-d * 0.25, d * 0.25), 0.9),
               (w * 0.2, d * 0.17, 0.35), mroof, rot=(RNG.uniform(-0.3, 0.3), RNG.uniform(-0.3, 0.3), RNG.uniform(0, 3)), bev=0.06)
    flame((cx + RNG.uniform(-3, 3), cy + RNG.uniform(-2, 2), 0.4), 2.0, 0.9)
    smoke((cx, cy, 1.0), n=5, h=8, r0=1.4, dark=0.12)


def gable(W, D, Hw, rise, over, m_roof, m_end, corr=False):
    """Tepe X yonunde. Don: tepe z."""
    th = 0.45
    ang = math.atan(rise / (D / 2))
    hd = D / 2 + over
    zr = Hw + rise
    ze = Hw - rise * over / (D / 2)
    ln = hd / math.cos(ang)
    prism_yz([(-D / 2, Hw - 0.01), (D / 2, Hw - 0.01), (0, Hw + rise)], -W / 2, W / 2, m_end)
    for sgn in (-1, 1):
        n = Vector((0, sgn * math.sin(ang), math.cos(ang)))
        mid = Vector((0, sgn * hd / 2, (ze + zr) / 2)) + n * (th / 2)
        if not corr:
            bx(tuple(mid), (W + 2 * over, ln, th), m_roof, rot=(ang if sgn < 0 else -ang, 0, 0), bev=0.06)
        else:
            def fn(u, v, sgn=sgn):
                x = (u - 0.5) * (W + 2 * over)
                t = v * ln
                y = sgn * (hd - t * math.cos(ang))
                z = ze + (zr - ze) * (t / ln)
                return (x, y, z + 0.16 * math.sin(x * 2 * math.pi / 1.5) + 0.2)
            surf(int((W + 2 * over) / 0.4), 3, fn, m_roof, smooth=True, name="corr")
    return zr


def windows_south(y, xs, z, glass, trim, sz=(2.0, 2.2)):
    for x in xs:
        bx((x, y - 0.02, z), (sz[0] + 0.5, 0.1, sz[1] + 0.5), trim, bev=0.03)
        bx((x, y - 0.06, z), (sz[0], 0.1, sz[1]), glass, bev=0.02)


def build_ev_kiremit(st, name):
    p = pal()
    W, D, Hw = 26.0, 20.0, 6.5
    STATE["hit"] = (4, 3, Hw + 3)
    STATE["R"] = 13
    wall = mat("#dccfb0", 0.9, var=0.3)
    trim = mat("#b3a384", 0.9)
    tile = mat("#b8563b", 0.75, var=0.32, stripe=("#8a3a27", (0, 1, 0), 1.1, 0.84))
    if st == "yikik":
        crater((2, 0, 0), 6.0)
        scorch((0, 0), 20)
        ruin(W - 2, D - 2, Hw, wall, tile, tile)
        return
    bx((0, 0, 0.25), (W + 0.8, D + 0.8, 0.5), p["conc"], bev=0.05)
    bxb(0, 0, 0.5, W, D, Hw - 0.5, wall, bev=0.1)
    windows_south(-D / 2, (-9, -4.5, 4.5, 9), 3.8, p["glass"], trim)
    bx((0, -D / 2 - 0.05, 2.2), (2.8, 0.15, 4.0), p["wood"], bev=0.04)
    bx((0, -D / 2 - 1.2, 0.55), (4.0, 2.0, 0.3), p["conc"], bev=0.04)
    rise = 5.5
    zr = gable(W, D, Hw, rise, 1.4, tile, wall)
    bx((0, 0, zr + 0.15), (W + 2.8, 0.8, 0.5), mat("#8a3a27", 0.75, var=0.3), bev=0.08)
    brick = mat("#8e4a3a", 0.9, var=0.4)
    bxb(7, 3.2, Hw + rise * 0.62, 2.2, 2.2, 4.2, brick, bev=0.1)
    bxb(7, 3.2, Hw + rise * 0.62 + 4.2, 2.8, 2.8, 0.45, p["conc"], bev=0.05)
    if st == "hasar":
        ang = math.atan(rise / (D / 2))
        zc = Hw + rise * (1 - 4.2 / (D / 2)) + 0.5
        bx((-4, 4.2, zc), (7.5, 4.6, 0.12), p["char"], rot=(-ang, 0, 0), bev=0.02)
        for dx in (-6, -4, -2):
            beam((dx, 2.5, zc - 0.3), (dx + 0.5, 6.2, zc + 1.5 * 0.4 - 1.0), 0.16, p["wood"], seg=5)
        bent_metal((-8.5, 6.0, zc + 0.2), 2.8, 2.4, tile, rz=0.5, bend=1.0, lift=0.0)
        smoke((-4, 4.2, zc + 0.5), n=7, h=11, r0=1.5)
        flame((-4, 4.0, zc), 2.0, 0.9)
        scorch((-4, 4), 11, z=0.02)


def build_ev_duz(st, name):
    p = pal()
    W, D, Hw = 24.0, 18.0, 7.0
    STATE["hit"] = (-4, 2, Hw + 1)
    STATE["R"] = 12
    wall = mat("#c9b88f", 0.9, var=0.3)
    trim = mat("#a69772", 0.9)
    roof = mat("#6b6f72", 0.9, var=0.35)
    par = mat("#b8b4a8", 0.9, var=0.3)
    if st == "yikik":
        crater((-2, 1, 0), 6.0)
        scorch((0, 0), 18)
        ruin(W - 2, D - 2, Hw, wall, par, roof)
        return
    bx((0, 0, 0.2), (W + 0.8, D + 0.8, 0.4), p["conc"], bev=0.05)
    bxb(0, 0, 0.4, W, D, Hw - 0.4, wall, bev=0.1)
    bxb(0, 0, Hw, W + 0.4, D + 0.4, 0.35, par, bev=0.05)
    bxb(0, 0, Hw + 0.3, W - 1.6, D - 1.6, 0.12, roof, bev=0.02)
    for sy in (-1, 1):
        bxb(0, sy * (D / 2 - 0.2), Hw + 0.3, W, 0.6, 0.9, par, bev=0.05)
    for sx in (-1, 1):
        bxb(sx * (W / 2 - 0.2), 0, Hw + 0.3, 0.6, D, 0.9, par, bev=0.05)
    windows_south(-D / 2, (-8, -3.5, 7.5, 9.5)[:3] + (10.0,)[:0], 3.8, p["glass"], trim)
    bx((4.5, -D / 2 - 0.05, 2.2), (2.4, 0.15, 3.8), p["wood"], bev=0.04)
    bx((4.5, -D / 2 - 1.4, 4.4), (4.4, 2.6, 0.3), par, bev=0.05)             # kapi sundurmasi
    bxb(-6, 3, Hw + 0.4, 5.0, 4.0, 2.8, wall, bev=0.1)                       # cati cikisi
    bx((-6, 0.8, Hw + 1.8), (1.8, 0.15, 2.2), p["dark"], bev=0.02)
    cylb(5.5, 4.5, Hw + 0.4, 1.4, 2.0, mat("#8d9aa3", 0.4, 0.6), seg=16)   # su deposu
    cylb(5.5, 4.5, Hw + 2.4, 1.5, 0.2, p["dark"], seg=16)
    for k in range(3):
        bx((6 + k * 1.5, -3, Hw + 0.8), (1.2, 0.05, 1.1), mat("#1c2f55", 0.2, 0.5), rot=(-0.5, 0, 0), bev=0.01)   # panel
    bx((1.5, 0.5, Hw + 0.9), (2.8, 2.2, 1.0), p["steel"], bev=0.1)             # klima
    cylb(1.5, 0.5, Hw + 1.9, 0.9, 0.12, p["dark"], seg=14)
    if st == "hasar":
        tri_hole((-3.5, 2.0, Hw + 0.48), 3.6, z=Hw + 0.46)
        patch((-3.5, 2.0, Hw + 0.5), 5.5, "#0c0a09", 1.8)
        for i in range(4):
            beam((-6 + i * 1.6, 0.0, Hw + 0.6), (-5 + i * 1.6, 4.0, Hw + 1.3), 0.18, p["wood"], seg=5)
        rubble((-3.5, 2.0, Hw + 0.5), 4, 3, 4, 0.5, 1.1, [p["char"], par])
        smoke((-3.5, 2.0, Hw + 1.0), n=7, h=11, r0=1.6)
        flame((-3.5, 2.0, Hw + 0.5), 2.2, 1.0)


def build_ambar(st, name):
    p = pal()
    W, D, Hw = 34.0, 24.0, 7.5
    STATE["hit"] = (-5, 0, Hw + 3)
    STATE["R"] = 15
    wall = mat("#8f979c", 0.5, 0.5, var=0.3, stripe=("#6f777c", (1, 0, 0), 1.2, 0.5))
    roofm = mat("#9aa3a8", 0.45, 0.6, var=0.35, stripe=("#7f898f", (1, 0, 0), 1.5, 0.5))
    rust = mat("#8a5a3e", 0.8, 0.4, var=0.4)
    if st == "yikik":
        crater((0, 0, 0), 8)
        scorch((0, 0), 26)
        ruin(W - 2, D - 2, Hw, wall, rust, roofm)
        for k in range(3):
            bent_metal((RNG.uniform(-10, 10), RNG.uniform(-6, 6), 0), 5.0, 6.0, roofm, rz=RNG.uniform(0, 3), bend=0.8)
        return
    bx((0, 0, 0.2), (W + 0.6, D + 0.6, 0.4), p["conc"], bev=0.05)
    bxb(0, 0, 0.4, W, D, Hw - 0.4, wall, bev=0.1)
    rise = 5.0
    zr = gable(W, D, Hw, rise, 0.9, roofm, wall, corr=True)
    bx((0, 0, zr + 0.25), (W + 1.8, 1.0, 0.45), mat("#6f777c", 0.5, 0.6), bev=0.06)
    for k in (-11, 0, 11):
        sph((k, 0, zr + 0.4), (1.5, 1.5, 1.0), p["steel"], seg=12)
    for sy in (-1, 1):
        bx((-5.5, sy * 2.6, zr - 1.55 * 0.85 - 0.05), (12, 2.2, 0.15), mat("#a9c7b6", 0.3, 0.1, scorch=True), rot=(sy * 0.0 - sy * math.atan(rise / (D / 2)) * -1 * -1, 0, 0), bev=0.02)
    bx((0, -D / 2 - 0.08, 3.6), (9.0, 0.15, 6.6), mat("#5d6b73", 0.5, 0.6, stripe=("#4c5a62", (1, 0, 0), 1.5, 0.5)), bev=0.05)
    for sx in (-1, 1):
        bx((sx * 4.7, -D / 2 - 0.12, 3.6), (0.5, 0.2, 6.9), p["dark"], bev=0.03)
    for i in range(2):
        beam((-4.4, -D / 2 - 0.2, 0.6 + i * 6.0 * 0.0), (4.4, -D / 2 - 0.2, 6.6), 0.1, p["dark"], seg=4) if i == 0 else beam((4.4, -D / 2 - 0.2, 0.6), (-4.4, -D / 2 - 0.2, 6.6), 0.1, p["dark"], seg=4)
    bx((-13, -D / 2 - 0.9, 0.9), (2.4, 1.6, 1.8), rust, bev=0.15)
    for k in range(3):
        cylb(-9.5 + k * 2.2, -D / 2 - 1.5, 0, 0.85, 1.7, mat("#b8322a" if k != 1 else "#2e63a6", 0.4, 0.5), seg=14)
    if st == "hasar":
        ang = math.atan(rise / (D / 2))
        zc = zr - rise * 0.35
        bx((-7, 3.6, zc), (9, 5.0, 0.14), p["char"], rot=(-ang, 0, 0), bev=0.02)
        for k in range(4):
            beam((-10 + k * 2.2, 1.6, zc - 0.4), (-9 + k * 2.2, 5.6, zc + 0.2), 0.16, p["wood"], seg=5)
        bent_metal((-12, 6.5, zc + 0.3), 4.0, 3.5, roofm, rz=0.5, bend=1.4, lift=0.0)
        bent_metal((-2.5, 6.2, zc + 0.3), 3.0, 3.0, roofm, rz=-0.5, bend=1.2, lift=0.0)
        smoke((-7, 3.6, zc + 0.6), n=7, h=11, r0=1.6)
        flame((-7, 3.4, zc), 2.2, 1.0)


def build_karargah(st, name):
    p = pal()
    STATE["hit"] = (9, 0, 8)
    STATE["R"] = 14
    wall = mat("#d1c39b", 0.9, var=0.3)
    wall2 = mat("#b5a57c", 0.9, var=0.3)
    roof = mat("#6b6e6b", 0.9, var=0.35)
    green = mat("#43603f", 0.7, var=0.3, stripe=("#324a30", (0, 1, 0), 1.2, 0.85))
    red = mat("#9a2f26", 0.7)
    if st == "yikik":
        crater((8, -1, 0), 7)
        scorch((0, 0), 26)
        ruin(26, 16, 7.5, wall, wall2, roof, nrub=22)
        for sx in (-1, 1):
            ruin(8.5, 12, 4.5, wall, wall2, roof, cx=sx * 15.5, cy=-1, nrub=6)
        beam((-12, -9, 0.5), (-9.5, 2, 1.6), 0.25, p["steel"])
        bent_metal((11, 6, 0), 4, 4, green, rz=0.4)
        return
    bx((0, -1, 0.15), (36.0, 24.0, 0.3), p["conc"], bev=0.05)
    bxb(0, 1.5, 0.3, 26, 16, 7.2, wall, bev=0.1)
    bxb(0, 1.5, 7.5, 27, 17, 0.5, roof, bev=0.05)
    for sy in (-1, 1):
        bxb(0, 1.5 + sy * 8.2, 8.0, 27, 0.5, 0.7, wall2, bev=0.04)
    for sx in (-1, 1):
        bxb(sx * 13.2, 1.5, 8.0, 0.5, 17, 0.7, wall2, bev=0.04)
        bxb(sx * 15.5, 0.5, 0.3, 9.0, 13.0, 4.8, wall, bev=0.1)
        bxb(sx * 15.5, 0.5, 5.1, 9.6, 13.6, 0.45, roof, bev=0.04)
    bxb(0, 2.5, 8.0, 12, 9, 3.0, wall2, bev=0.1)
    frustum(0, 2.5, 11.0, 13.4, 10.4, 5.0, 2.6, 3.3, green, bev=0.12)
    windows_south(-6.5, (-9.5, -5.5, -1.7, 1.7, 5.5, 9.5), 4.3, p["glass"], wall2, sz=(1.8, 2.2))
    windows_south(-6.5, (-9.5, -5.5, -1.7, 1.7, 5.5, 9.5), 6.9 - 1.0, p["glass"], wall2, sz=(1.8, 1.4)) if False else None
    for sx in (-1, 1):
        windows_south(-6.0, (sx * 15.5 - 2.0, sx * 15.5 + 2.0), 2.7, p["glass"], wall2, sz=(1.6, 1.8))
    bx((0, -6.9, 2.2), (3.2, 0.2, 4.0), p["wood"], bev=0.04)
    bxb(0, -9.6, 5.1, 12.0, 5.0, 0.55, roof, bev=0.06)           # portico sundurmasi
    for sx in (-1, 1):
        for sy in (-1, 1):
            cylb(sx * 5.2, -11.6 if sy < 0 else -7.6, 0.3, 0.45, 4.8, wall2, seg=10)
    for i in range(3):
        bxb(0, -9.9 - i * 0.7, 0.3, 11.0 + i * 1.0, 0.8, 0.15 * (3 - i), p["conc"], bev=0.02)
    cylb(-10, -9.5, 0.3, 0.18, 15.0, p["steel"], seg=8)
    def flagfn(u, v):
        return (-10 + 0.1 + u * 5.0, -9.5 + math.sin(u * 5.0) * 0.4, 13.5 + 0.0 - v * 3.0 - 0.0 + 0.0)
    surf(10, 2, flagfn, mat("#c9a84a", 0.8, stripe=("#3f5e3c", (0, 0, 1), 1.0, 0.5), scorch=True), smooth=True, name="flag")
    cylb(11, 4.5, 8.0, 0.22, 12.0, p["steel"], seg=8)
    for k in range(3):
        beam((9.4, 4.5, 11.0 + k * 3.0), (12.6, 4.5, 11.0 + k * 3.0), 0.1, p["steel"], seg=5)
    sph((-9.5, 5, 9.0), (1.8, 1.8, 0.7), mat("#d8d8d2", 0.4, 0.3), seg=14, rot=(0.0, 0.0, 0.0))
    sandbags([(-4 + i * 2.3, -14.2, 0) for i in range(4)] + [(9 + i * 2.3, -13.6, 0.0) for i in range(2)], mat("#a8956a", 1.0, var=0.4))
    bx((13.5, -6.8, 1.1), (3.0, 1.6, 1.6), mat("#5a6a3c", 0.6, 0.2), bev=0.2)
    if st == "hasar":
        tri_hole((10, 1.5, 8.62), 4.6, z=8.62)
        patch((10, 1.5, 8.7), 6.5, "#0c0a09", 1.8)
        for i in range(4):
            beam((7 + i * 1.5, 0, 8.7), (8 + i * 1.5, 4, 9.5), 0.2, p["wood"], seg=5)
        bent_metal((14.5, 6.5, 8.6), 3.5, 3.0, roof, rz=0.7, bend=1.4, lift=0.0)
        smoke((10, 1.5, 9.0), n=8, h=13, r0=1.8)
        flame((10, 1.2, 8.7), 2.6, 1.2)
        flame((7.5, 3, 8.7), 1.6, 0.8)
        scorch((10, 1.5), 16, z=0.02)


# ======================= KOPRU =======================
def _prof(x):
    return max(0.0, min(4.8, (x + 10.0) * 0.4))


def slab_xz(xa, xb, o0, o1, y0, y1, m):
    xs = [xa] + ([2.0] if xa < 2.0 < xb else []) + [xb]
    top = [(x, _prof(x) + o1) for x in xs]
    bot = [(x, _prof(x) + o0) for x in reversed(xs)]
    prism_xz(top + bot, y0, y1, m, bev=0.0)


def bridge_mats():
    return dict(
        stone=mat("#a99f88", 0.9, var=0.3, stripe=("#7f765f", (0, 0, 1), 1.2, 0.92)),
        stone2=mat("#bfb59c", 0.85, var=0.25),
        road=mat("#4a4c50", 0.9, var=0.25),
        line=mat("#e6e2cc", 0.8, stripe=("#4a4c50", (1, 0, 0), 6.0, 0.55)),
        edge=mat("#d9d5c0", 0.8),
        steel=mat("#56636f", 0.45, 0.6, var=0.35),
        steel2=mat("#3d4852", 0.5, 0.6, var=0.3))


def build_foot(st, name, flip):
    p = pal()
    b = bridge_mats()
    STATE["hit"] = (1, 0, 5)
    STATE["R"] = 9
    with grp(Matrix.Scale(-1, 4, (1, 0, 0)) if flip else IDM):
        if st == "yikik":
            crater((-5.5, 0, 0), 5.5)
            scorch((0, 0), 15)
            prism_xz([(-10, -0.8), (-10, 0), (-4, 2.3), (-1.5, 1.6), (0.5, 2.5), (3, 1.3), (5.5, 2.4), (10, 1.6), (10, -0.8)], -10, 10, b["stone"])
            slab_xz(-10, -6, 0, 0.2, -8, 8, b["road"])
            bxb(8.5, 0, -0.8, 3.0, 21, 4.4, b["stone"], bev=0.1)
            bx((6, 0, 3.0), (5, 16, 0.8), b["road"], rot=(0, 0.45, 0), bev=0.05)
            bx((-3.5, -9.0, 1.4), (6, 1.8, 1.4), b["stone2"], rot=(0.2, 0.1, 0.3), bev=0.1)
            bx((1.5, 9.0, 1.8), (5, 1.8, 2.0), b["stone2"], rot=(0.1, 0.25, -0.2), bev=0.1)
            rubble((0, 0), 8, 8, 9, 0.8, 2.2, [b["stone"], p["char"], b["road"]])
            flame((2, 2, 1.8), 1.8, 0.8)
            smoke((2, 2, 2.0), n=4, h=6, r0=1.1, dark=0.14)
            return
        prism_xz([(-10, -0.8), (-10, 0), (2, 4.8), (10, 4.8), (10, -0.8)], -10, 10, b["stone"])
        slab_xz(-10, 10, 0.0, 0.2, -8.0, 8.0, b["road"])
        slab_xz(-10, 10, 0.2, 0.23, -0.17, 0.17, b["line"])
        for sy in (-1, 1):
            slab_xz(-10, 10, 0.2, 0.23, sy * 7.6 - 0.1, sy * 7.6 + 0.1, b["edge"])
        for sy in (-1, 1):
            y0, y1 = (8.2, 10.0) if sy > 0 else (-10.0, -8.2)
            if st == "hasar" and sy < 0:
                slab_xz(-10, 3.0, 0.0, 1.6, y0, y1, b["stone2"])
                slab_xz(7.0, 10, 0.0, 1.6, y0, y1, b["stone2"])
                bx((5.0, -9.4, 0.7), (2.0, 1.4, 1.0), b["stone2"], rot=(0.1, 0.2, 0.7), bev=0.1)
            else:
                slab_xz(-10, 10, 0.0, 1.6, y0, y1, b["stone2"])
                slab_xz(-10, 10, 1.6, 1.95, y0 - 0.2, y1 + 0.2, b["stone2"])
        bxb(8.5, 0, -0.8, 3.0, 21, 5.6, b["stone"], bev=0.1)
        bxb(8.5, 0, 4.8, 3.6, 21.6, 0.5, b["stone2"], bev=0.1)
        for sy in (-1, 1):
            cylb(7.0, sy * 9.1, 6.4, 0.18, 3.0, p["steel"], seg=8)
            bx((7.0, sy * 9.1, 9.5), (0.8, 0.8, 0.5), mat("#f2e7a8", 0.3, scorch=False), bev=0.05)
            bxb(-9.2, sy * 9.0, 0, 1.6, 1.6, 2.6, b["stone2"], bev=0.1)
        if st == "hasar":
            patch((2.5, 1.0, 5.1), 4.2, "#0c0a09", 1.8)
            tri_hole((2.0, 1.5, 5.3), 2.4, z=5.3)
            rubble((2.5, 1.0, 5.1), 3, 3, 4, 0.5, 1.2, [b["stone"], p["char"]])
            smoke((2.5, 1.0, 5.4), n=7, h=10, r0=1.4)
            flame((2.5, 1.0, 5.3), 1.8, 0.9)


def build_kemer(st, name):
    p = pal()
    b = bridge_mats()
    STATE["hit"] = (0, 0, 5)
    STATE["R"] = 12
    a, zs, bb = 17.0, 0.4, 3.0
    arc = [(a * math.cos(math.pi - math.pi * i / 24), zs + bb * math.sin(math.pi - math.pi * i / 24)) for i in range(25)]
    if st == "yikik":
        for sx in (-1, 1):
            ts = [math.pi - math.pi * i / 24 for i in range(8)]
            seg = [(a * math.cos(t), zs + bb * math.sin(t)) for t in ts]
            poly = [(-20, -0.8), (-17, -0.8), (-17, zs)] + seg[1:] + [(-12.2, 3.4), (-13.4, 4.2), (-16, 3.7), (-20, 4.2)]
            poly = [(sx * x, z) for x, z in poly]
            prism_xz(poly, -10, 10, b["stone"])
        for sx in (-1, 1):
            bxb(sx * 18.5, 0, -0.8, 3.0, 21, 5.0, b["stone"], bev=0.1)
            with grp(T(sx * 14.8, 0, 4.4, ry=sx * 38, pivot=(sx * 0 + 0, 0, 0))):
                bx((sx * 1.5, 0, 0), (5.0, 16, 0.8), b["road"], bev=0.05)
        bx((-5, -4, 0.8), (6, 1.8, 2.0), b["stone2"], rot=(0.1, 0.5, 0.9), bev=0.1)
        bx((4, 3, 0.6), (8, 7, 0.8), b["road"], rot=(0.25, 0.3, 0.6), bev=0.05)
        bx((9, -5, 0.9), (4, 3.0, 1.6), b["stone"], rot=(0.3, 0.2, 0.2), bev=0.1)
        rubble((0, 0), 12, 6, 12, 0.8, 2.0, [b["stone"], b["stone2"], p["char"]], zmax=1.4)
        scorch((0, 0), 14, z=0.015)
        return
    prism_xz([(-20, -0.8), (-17, -0.8), (-17, zs)] + arc[1:-1] + [(17, zs), (17, -0.8), (20, -0.8), (20, 4.2), (-20, 4.2)], -10, 10, b["stone"])

    def ring(u, v):
        t = math.pi * (1 - u)
        return ((a + v) * math.cos(t), -10.1, zs + (bb + v) * math.sin(t))
    surf(24, 1, ring, b["stone2"], smooth=False, name="ring")
    for sx in (-1, 1):
        bxb(sx * 18.5, 0, 3.0, 3.0, 21, 1.4, b["stone2"], bev=0.1)
    gap = st == "hasar"
    if gap:
        bxb(-12, 0, 4.2, 16, 16, 0.8, b["road"], bev=0.04)
        bxb(12.5, 0, 4.2, 15, 16, 0.8, b["road"], bev=0.04)
    else:
        bxb(0, 0, 4.2, 40, 16, 0.8, b["road"], bev=0.04)
        bx((0, 0, 5.03), (40, 0.35, 0.05), b["line"], bev=0.0)
    for sy in (-1, 1):
        bx((0, sy * 7.6, 5.03), (40, 0.2, 0.05), b["edge"], bev=0.0)
        if gap and sy < 0:
            for x0, x1 in ((-20, -3.0), (4.5, 20)):
                bxb((x0 + x1) / 2, sy * 9.1, 4.2, x1 - x0, 1.8, 2.2, b["stone2"], bev=0.08)
                bxb((x0 + x1) / 2, sy * 9.1, 6.4, x1 - x0, 2.1, 0.35, b["stone2"], bev=0.04)
            bx((0.5, -9.3, 4.8), (2.0, 1.4, 1.2), b["stone2"], rot=(0.1, 0.2, 0.7), bev=0.1)
        else:
            bxb(0, sy * 9.1, 4.2, 40, 1.8, 2.2, b["stone2"], bev=0.08)
            bxb(0, sy * 9.1, 6.4, 40, 2.1, 0.35, b["stone2"], bev=0.04)
        for sx in (-1, 1):
            bxb(sx * 19, sy * 9.1, 4.2, 2.4, 2.4, 3.3, b["stone2"], bev=0.1)
        bxb(0, sy * 9.1, 6.7, 0.01, 0.01, 0.01, b["stone2"]) if False else None
    for sx in (-1, 1):
        for sy in (-1, 1):
            cylb(sx * 11, sy * 9.1, 6.75, 0.18, 3.0, p["steel"], seg=8)
            bx((sx * 11, sy * 9.1, 9.9), (0.8, 0.8, 0.5), mat("#f2e7a8", 0.3, scorch=False), bev=0.05)
    if gap:
        patch((0.5, 0, 4.9), 6.0, "#0c0a09", 1.6)
        bxb(0.5, 0, 4.2, 9.0, 16.0, 0.6, mat("#5a5348", 0.95, var=0.4), bev=0.05)
        tri_hole((0.5, 0.5, 4.85), 3.2, z=4.87)
        rubble((0.5, 0, 4.9), 4, 6, 8, 0.6, 1.5, [b["stone"], p["char"], b["road"]])
        smoke((0.5, 0, 5.0), n=8, h=12, r0=1.6)
        flame((0.5, 0.5, 4.9), 2.0, 1.0)


def truss_side(y, b, hang=0, st="ok", missing=()):
    P = 5.0
    zb, zt = 5.2, 12.0
    xs = [-20 + P * k for k in range(9)]
    bm = b["steel"]
    bm2 = b["steel2"]
    bx((0, y, zb + 0.2), (40, 0.9, 0.9), bm2, bev=0.1)
    if "top" not in missing:
        bx((0, y, zt), (38.6, 1.0, 1.0), bm2, bev=0.1)
    for k, x in enumerate(xs):
        xx = max(-19.3, min(19.3, x))
        if ("v", k) not in missing:
            bx((xx, y, (zb + zt) / 2), (0.8, 0.8, zt - zb), bm, bev=0.05)
    for k in range(8):
        if ("d", k) in missing:
            continue
        x0, x1 = xs[k], xs[k + 1]
        if k % 2 == 0:
            beam((x0 + 0.3, y, zb + 0.2), (x1 - 0.3, y, zt - 0.1), 0.34, bm, seg=5)
        else:
            beam((x0 + 0.3, y, zt - 0.1), (x1 - 0.3, y, zb + 0.2), 0.34, bm, seg=5)


def build_kafes(st, name):
    p = pal()
    b = bridge_mats()
    STATE["hit"] = (4, -7, 8)
    STATE["R"] = 14
    if st == "yikik":
        for sx in (-1, 1):
            bxb(sx * 18.75, 0, -0.8, 2.5, 21, 5.0, b["stone"], bev=0.1)
            bxb(sx * 18.75, 0, 4.2, 2.8, 17, 0.8, b["road"], bev=0.04)
            for sy in (-1, 1):
                bx((sx * 18.4, sy * 9.2, 7.0), (0.8, 0.8, 5.0), b["steel"], bev=0.05)
        # iki ucta sarkan kirik kafes parcalari
        with grp(T(-17.5, 0, 5.0, ry=48, pivot=(0, 0, 0))):
            bx((3.5, 0, 0), (7, 17, 0.8), b["road"], bev=0.05)
            for sy in (-1, 1):
                bx((3.5, sy * 9.2, 0.5), (7.5, 0.9, 0.9), b["steel2"], bev=0.08)
                beam((0.5, sy * 9.2, 0.5), (6.5, sy * 9.2, 4.5), 0.34, b["steel"], seg=5)
        with grp(T(17.5, 0, 5.0, ry=-30, rz=0, pivot=(0, 0, 0))):
            bx((-2.5, 0, 0), (5, 17, 0.8), b["road"], bev=0.05)
            bx((-2.5, -9.2, 0.5), (5.5, 0.9, 0.9), b["steel2"], bev=0.08)
            beam((-4.5, -9.2, 0.5), (-1.0, -9.2, 4.0), 0.34, b["steel"], seg=5)
        bx((-3, 3, 0.9), (9, 7, 0.8), b["road"], rot=(0.3, 0.22, 0.5), bev=0.05)
        bx((6, -4, 0.7), (5.5, 0.9, 0.9), b["steel2"], rot=(0.5, 0.2, 0.9), bev=0.08)
        beam((-8, -6, 1.0), (1.5, -3, 2.2), 0.4, b["steel"])
        beam((3, 5, 0.7), (11, 1, 1.0), 0.4, b["steel2"])
        bent_metal((8.5, 4.5, 0), 4, 4, b["steel"], rz=0.8, bend=1.0)
        rubble((0, 0), 12, 6, 8, 0.7, 1.6, [b["stone"], p["char"]])
        scorch((0, 0), 14, z=0.012)
        return
    for sx in (-1, 1):
        bxb(sx * 18.75, 0, -0.8, 2.5, 21, 5.0, b["stone"], bev=0.1)
        bxb(sx * 18.75, 0, 4.2, 3.0, 21.4, 0.5, b["stone2"], bev=0.08)
    missing = ()
    if st == "hasar":
        missing = (("d", 4), ("d", 5), ("v", 5), "")
    bxb(0, 0, 4.2, 40, 17, 0.8, b["road"], bev=0.04) if st == "ok" else None
    if st == "hasar":
        bxb(-12.5, 0, 4.2, 15, 17, 0.8, b["road"], bev=0.04)
        bxb(13.5, 0, 4.2, 13, 17, 0.8, b["road"], bev=0.04)
        for x in range(-5, 8, 3):
            bx((x + 0.5, 0, 4.1), (0.7, 18.4, 0.6), b["steel2"], bev=0.05)      # enine kirisler (delikten gorunur)
        bx((0, -3.0, 4.4), (0.8, 0.8, 0.8), b["steel2"]) if False else None
    if st == "ok":
        bx((0, 0, 5.03), (40, 0.35, 0.05), b["line"], bev=0.0)
    for sy in (-1, 1):
        bx((0, sy * 7.7, 5.03), (40, 0.2, 0.05), b["edge"], bev=0.0)
    for sy in (-1, 1):
        truss_side(sy * 9.2, b, st=st, missing=missing if sy < 0 else ())
    for k in range(0, 9, 2):
        x = -20 + 5 * k + (0.7 if k == 0 else (-0.7 if k == 8 else 0))
        if st == "hasar" and k in (4, 6):
            continue
        bx((x, 0, 12.0), (0.8, 18.4, 0.7), b["steel2"], bev=0.08)
    for k in range(0, 8, 2):
        if st == "hasar" and k in (4,):
            continue
        beam((-20 + 5 * k + 0.4, -9.2, 12.0), (-20 + 5 * (k + 1) - 0.4, 9.2, 12.0), 0.2, b["steel"], seg=5)
        beam((-20 + 5 * k + 0.4, 9.2, 12.0), (-20 + 5 * (k + 1) - 0.4, -9.2, 12.0), 0.2, b["steel"], seg=5)
    if st == "hasar":
        # egilmis ust kord parcasi
        with grp(T(0, -9.2, 12.0, ry=0, rx=0, rz=0)):
            pass
        bx((8.5, -9.2, 10.3), (7.0, 1.0, 1.0), b["steel2"], rot=(0, 0.45, 0), bev=0.1)
        patch((1.5, 0, 5.1), 4.6, "#0c0a09", 1.6)
        rubble((1.5, 0, 5.0), 3, 5, 6, 0.5, 1.2, [b["stone"], p["char"], b["road"]])
        smoke((1.5, 0, 5.2), n=8, h=14, r0=1.6)
        flame((1.5, 0.5, 5.0), 2.0, 1.0)
        scorch((1.5, 0), 16, z=0.012)


# ======================= YOL =======================
def build_yol(st, name, curve):
    STATE["hit"] = (0, 0, 0)
    STATE["R"] = 10
    m = bpy.data.materials.new("road")
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.92
    geo = _n(nt, "ShaderNodeNewGeometry")
    sep = _n(nt, "ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], sep.inputs[0])

    def M(op, a=None, b_=None, clamp=False):
        n = _n(nt, "ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, b_)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def MR(v, a0, a1, b0, b1):
        n = _n(nt, "ShaderNodeMapRange")
        n.inputs["From Min"].default_value = a0
        n.inputs["From Max"].default_value = a1
        n.inputs["To Min"].default_value = b0
        n.inputs["To Max"].default_value = b1
        L.new(v, n.inputs["Value"])
        return n.outputs["Result"]

    def MIX(fac, c1, c2):
        n = _n(nt, "ShaderNodeMixRGB")
        L.new(fac, n.inputs["Fac"])
        for k, v in (("Color1", c1), ("Color2", c2)):
            if isinstance(v, tuple):
                n.inputs[k].default_value = v
            else:
                L.new(v, n.inputs[k])
        return n.outputs["Color"]

    X, Y = sep.outputs["X"], sep.outputs["Y"]
    if not curve:
        d, s = X, Y
    else:
        dx = M("SUBTRACT", X, 20.0)
        dy = M("ADD", Y, 20.0)
        r = M("SQRT", M("ADD", M("MULTIPLY", dx, dx), M("MULTIPLY", dy, dy)))
        d = M("SUBTRACT", r, 20.0)
        s = M("MULTIPLY", M("ARCTAN2", dy, dx), 20.0)
    ad = M("ABSOLUTE", d)
    asph = MR(ad, 7.7, 8.4, 1.0, 0.0)
    nz = _n(nt, "ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.35
    nz.inputs["Detail"].default_value = 6
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    nz2 = _n(nt, "ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = 4.0
    nz2.inputs["Detail"].default_value = 3
    L.new(geo.outputs["Position"], nz2.inputs["Vector"])
    ca = MIX(nz.outputs["Fac"], lin("#44464a"), lin("#5a5c60"))
    ca = MIX(M("MULTIPLY", nz2.outputs["Fac"], 0.35), ca, lin("#2f3134"))
    cd = MIX(nz.outputs["Fac"], lin("#8c7752"), lin("#a99269"))
    cd = MIX(M("MULTIPLY", nz2.outputs["Fac"], 0.5), cd, lin("#6d5c3f"))
    col = MIX(asph, cd, ca)
    edge = M("LESS_THAN", M("ABSOLUTE", M("SUBTRACT", ad, 6.9)), 0.17)
    ctr = M("MULTIPLY", M("LESS_THAN", ad, 0.2), M("LESS_THAN", M("FRACT", M("DIVIDE", s, 8.0)), 0.55))
    ln = M("MAXIMUM", edge, ctr)
    col = MIX(M("MULTIPLY", ln, asph), col, lin("#d9d5c0"))
    if st == "hasar":
        vor = _n(nt, "ShaderNodeTexVoronoi")
        vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = 0.35
        L.new(geo.outputs["Position"], vor.inputs["Vector"])
        crack = M("LESS_THAN", vor.outputs["Distance"], 0.035)
        gate = M("GREATER_THAN", nz.outputs["Fac"], 0.5)
        col = MIX(M("MULTIPLY", M("MULTIPLY", crack, gate), asph), col, (0.01, 0.01, 0.01, 1))
    cx0, cy0 = ((5.86, -5.86) if curve else (0.0, 2.0))
    if st == "yikik":
        dv = _n(nt, "ShaderNodeVectorMath")
        dv.operation = "DISTANCE"
        dv.inputs[1].default_value = (cx0, cy0, 0)
        L.new(geo.outputs["Position"], dv.inputs[0])
        nzz = M("MULTIPLY", nz2.outputs["Fac"], 2.2)
        dist = M("ADD", dv.outputs["Value"], nzz)
        hole = MR(dist, 8.0, 9.6, 1.0, 0.0)
        earth = MIX(nz2.outputs["Fac"], lin("#4b3a2a"), lin("#2c2118"))
        col = MIX(hole, col, earth)
        asph = M("MAXIMUM", asph, hole)
    L.new(col, b.inputs["Base Color"])
    shoulder = MR(ad, 10.5, 15.5, 1.0, 0.0)
    nsh = M("MULTIPLY_ADD" if False else "ADD", shoulder, M("MULTIPLY", M("SUBTRACT", nz2.outputs["Fac"], 0.5), 0.5))
    alpha = M("MAXIMUM", asph, nsh, clamp=True)
    _out_mix(nt, None, b.outputs[0], alpha)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0)) for x, y in ((-20, -20), (20, -20), (20, 20), (-20, 20))]
    bm.faces.new(vs)
    finish(bm, m, "road", shadow=False)
    if st == "hasar":
        for (x, y, r) in ([(-2.5, 8.5, 2.2), (2.8, -9, 1.7)] if not curve else [(2.5, -5.0, 2.0), (8, -8.5, 1.8)]):
            patch((x, y, 0.03), r, "#1a1815", 2.2)
            for i in range(7):
                a = i * 0.9 + RNG.uniform(-0.2, 0.2)
                sph((x + math.cos(a) * r * 0.85, y + math.sin(a) * r * 0.85, 0.12), (0.55, 0.5, 0.25), mat("#3c3f43", 1.0, scorch=False), seg=6)
        scorch((cx0, cy0), 6, z=0.02)
    if st == "yikik":
        crater((cx0, cy0, 0), 7.2)
        for i in range(9):
            a = RNG.uniform(0, 6.28)
            rr = RNG.uniform(8.2, 11.5)
            bx((cx0 + math.cos(a) * rr, cy0 + math.sin(a) * rr, 0.25), (RNG.uniform(1.5, 3.2), RNG.uniform(1.2, 2.5), 0.5),
               mat("#3a3c40", 1.0, var=0.3), rot=(RNG.uniform(-0.25, 0.25), RNG.uniform(-0.25, 0.25), RNG.uniform(0, 3.14)), bev=0.1)
        scorch((cx0, cy0), 13, z=0.025, color="#15110e")
        flame((cx0 + 1, cy0 - 1, 0.1), 1.3, 0.6)


# ======================= BUNKER / RADAR =======================
def build_bunker(st, name):
    p = pal()
    STATE["hit"] = (3, 2, 5)
    STATE["R"] = 11
    conc = mat("#8f8d86", 0.95, var=0.35)
    conc2 = mat("#a09e96", 0.95, var=0.3)
    sand = mat("#a8956a", 1.0, var=0.4)
    if st == "yikik":
        crater((0, 1, 0), 7)
        scorch((0, 0), 18)
    patch((0, 0, 0.01), 15, "#cdb98a", 2.2) if st != "yikik" else None
    if st == "yikik":
        frustum(0, -2, 0, 24, 14, 20, 11, 2.2, conc, dy1=0.0, rz=0.0, bev=0.25)
        bx((-4, 3, 1.4), (10, 8, 1.6), conc2, rot=(0.45, 0.15, 0.3), bev=0.2)
        bx((6, 0, 1.8), (8, 7, 1.4), conc2, rot=(-0.35, 0.25, -0.5), bev=0.2)
        beam((-6, -3, 2.0), (-3, -6, 3.6), 0.2, p["steel"], seg=5)
        beam((7, -4, 1.6), (9, -6.5, 3.2), 0.2, p["steel"], seg=5)
        rubble((0, 0), 10, 8, 10, 0.8, 2.2, [conc, conc2, p["char"]])
        sandbags([(-10, 7, 0.3), (-7.5, 7.8, 0.1), (9, 7.5, -0.2)], sand)
        return
    frustum(0, 0, 0, 24, 18, 21, 14.2, 5.2, conc, dy1=-0.4, bev=0.3)
    bx((0, -0.2, 5.5), (21.4, 14.6, 0.7), conc2, bev=0.2)
    for sy in (-1, 1):
        bx((-5.5, sy * 3.2, 6.0), (6, 3.0, 0.2), mat("#5b6a3c", 0.95, var=0.4), bev=0.03)   # kamuflaj
    for (x, y, r, c) in ((4.5, 1.0, 3.6, "#5b6a3c"), (-3, -2, 3.0, "#6b5a3c"), (6.5, -3.0, 2.2, "#454f33")):
        patch((x, y, 5.9), r, c, 2.4)
    # embrazur (on yuz +Y)
    ang = math.atan(2.5 / 5.2)
    bx((0, 7.5, 2.8), (9.0, 0.5, 1.2), p["dark"], rot=(ang, 0, 0), bev=0.04)
    cyl((0, 8.0, 2.7), 0.42, 4.0, "Y", p["steel"], seg=10, rot=(0.05, 0, 0))
    # gozetleme kulesi
    cylb(-6, -2.5, 5.8, 2.1, 1.2, conc, seg=18)
    cylb(-6, -2.5, 7.0, 2.3, 0.35, conc2, seg=18)
    bx((-6, -4.5, 6.5), (2.2, 0.3, 0.4), p["dark"], bev=0.02)
    bx((-6, -0.4, 6.5), (2.2, 0.3, 0.4), p["dark"], bev=0.02)
    # arka giris
    bx((4.5, -8.6, 1.7), (3.0, 0.4, 3.0), mat("#3d4a52", 0.5, 0.6), bev=0.04)
    bx((4.5, -8.4, 3.4), (3.8, 0.3, 0.4), conc2, bev=0.04)
    bxb(4.5, -10.2, 0, 3.4, 2.8, 0.45, conc2, bev=0.05)
    for x in (2.8, 5.0, 8.0):
        cylb(x, 0.5, 6.2, 0.3, 1.2, p["steel"], seg=8)
    cylb(8.5, 3, 6.2, 0.45, 1.4, p["steel"], seg=8)
    cylb(8.5, 3, 7.6, 0.6, 0.25, p["dark"], seg=8)
    beam((-4, -5, 6.2), (-4.3, -5.3, 12.0), 0.08, p["dark"], seg=4)
    sandbags([(-10.8, 7.5, 0.35), (-8.4, 8.6, 0.15), (-12.5, 5.0, 1.2), (10.8, 7.2, -0.3), (8.4, 8.6, -0.15), (12.6, 4.8, -1.2)], sand)
    if st == "hasar":
        patch((4, 1, 5.95), 4.4, "#0c0a09", 1.8)
        tri_hole((4, 1, 5.99), 2.6, z=5.99)
        patch((-9.5, 3, 0.02), 4, "#17130f", 2)
        bx((-11.8, 0.5, 2.6), (0.15, 4, 3.8), p["char"], rot=(0, 0.2, 0), bev=0.02)
        rubble((4, 1, 5.9), 3, 3, 5, 0.5, 1.2, [conc, p["char"]])
        smoke((4, 1, 6.3), n=7, h=10, r0=1.4)
        flame((4, 1, 6.0), 1.8, 0.9)


def build_radar(st, name):
    p = pal()
    STATE["hit"] = (0, 0, 14)
    STATE["R"] = 14
    leg = mat("#b5392b", 0.55, 0.3, var=0.3, stripe=("#d4d0c4", (0, 0, 1), 5.5, 0.5))
    steel = mat("#5c6670", 0.45, 0.6, var=0.3)
    dishm = mat("#d8d8d0", 0.4, 0.3, var=0.25)
    conc = pal()["conc"]

    def legx(z):
        return 5.0 - (5.0 - 2.5) * (z - 0.5) / 20.5
    if st == "yikik":
        crater((0, -1, 0), 7)
        scorch((0, 0), 20)
        bxb(0, 0, 0, 14, 14, 0.4, conc, bev=0.1)
        bxb(-3.5, -3.5, 0.4, 5, 4, 3, conc, bev=0.1)
        bx((-3.5, -3.5, 4.0), (5.4, 4.4, 0.5), conc, rot=(0.3, -0.2, 0.2), bev=0.05)
        for i in range(4):          # yatan kafes bacaklari
            sx = (-1, 1)[i % 2]
            sy = (-1, 1)[i // 2]
            a = (sx * 3 + 1, sy * 2 + 2, 0.7)
            b = (a[0] + 6 + RNG.uniform(0, 5), a[1] + RNG.uniform(-8, 8), 0.5 + RNG.uniform(0, 1.2))
            beam((a[0], a[1], a[2]), b, 0.45, leg)
        for k in range(5):
            x0 = RNG.uniform(-5, 9)
            y0 = RNG.uniform(-8, 6)
            beam((x0, y0, 0.5), (x0 + RNG.uniform(-3, 3), y0 + RNG.uniform(-4, 4), 0.9), 0.2, steel, seg=5)
        with grp(T(8, 7, 0.9, rx=10, ry=170, rz=30)):
            def fn(u, v):
                a = 2 * math.pi * u
                r = v * 5.5
                return (r * math.cos(a), r * math.sin(a), r * r / 24)
            surf(24, 5, fn, dishm, smooth=True, name="dish")
        rubble((0, 0), 7, 7, 6, 0.6, 1.4, [conc, p["char"]])
        flame((0, -1, 0.3), 1.8, 0.8)
        smoke((0, -1, 1), n=5, h=8, r0=1.4, dark=0.12)
        return
    bxb(0, 0, 0, 14, 14, 0.5, conc, bev=0.1)
    bxb(-3.8, -4.2, 0.5, 5.0, 4.0, 3.0, mat("#a9a79c", 0.9, var=0.3), bev=0.12)
    bx((-3.8, -6.26, 1.5), (1.6, 0.15, 2.4), p["dark"], bev=0.02)
    zs = (0.5, 5.5, 10.5, 15.5, 21.0)
    hasarmiss = (st == "hasar")
    for sx in (-1, 1):
        for sy in (-1, 1):
            beam((sx * 5.0, sy * 5.0, 0.5), (sx * 2.5, sy * 2.5, 21.0), 0.5, leg, seg=6)
    for i, z in enumerate(zs):
        xx = legx(z)
        for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            if hasarmiss and i == 2 and a == (1, -1):
                continue
            beam((a[0] * xx, a[1] * xx, z), (b[0] * xx, b[1] * xx, z), 0.22, steel, seg=5)
    for i in range(4):
        z0, z1 = zs[i], zs[i + 1]
        x0, x1 = legx(z0), legx(z1)
        for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            if hasarmiss and i == 1 and a == (-1, -1):
                continue
            beam((a[0] * x0, a[1] * x0, z0), (b[0] * x1, b[1] * x1, z1), 0.17, steel, seg=4)
    bxb(0, 0, 21.0, 7.6, 7.6, 0.45, mat("#3b434b", 0.6, 0.5), bev=0.08)
    for sx in (-1, 1):
        bxb(sx * 3.7, 0, 21.45, 0.15, 7.6, 1.1, steel, bev=0.02)
        bxb(0, sx * 3.7, 21.45, 7.6, 0.15, 1.1, steel, bev=0.02)
    cylb(0, 0, 21.45, 1.0, 2.2, steel, seg=14)
    tilt = -42.0 if st == "ok" else -15.0
    rzz = 0.0 if st == "ok" else 22.0
    with grp(T(0, 0.3, 24.0, rx=tilt, rz=rzz)):
        def fn(u, v):
            a = 2 * math.pi * u
            r = v * 5.6
            return (r * math.cos(a), r * math.sin(a), r * r / 22)
        surf(28, 6, fn, dishm, smooth=True, name="dish")
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.5
            beam((5.6 * math.cos(a), 5.6 * math.sin(a), 1.4), (0, 0, 3.4), 0.12, steel, seg=4)
        cylb(0, 0, 2.8, 0.4, 1.2, p["dark"], seg=8)
    sph((0, 0, 22.5 + 0.0), 0.0001, steel, seg=4)
    beam((-3.0, 3.0, 21.5), (-3.2, 3.2, 27.0), 0.07, p["dark"], seg=4)
    sph((-3.2, 3.2, 27.2), 0.35, emat("#ff3a2a", 6.0), seg=8, shadow=False)
    if st == "hasar":
        patch((1.5, -1, 21.5), 3.2, "#0c0a09", 1.8)
        smoke((1, 0, 24.5), n=8, h=11, r0=1.5)
        flame((1, 0, 22.0), 1.8, 0.8)
        patch((-3.8, -4.2, 3.55), 2.6, "#0c0a09", 1.8)
        scorch((-3, -3), 8, z=0.02)


# ======================= KAYIT / ANA AKIS =======================
def ent(fn, canvas, center, size, hit, hp, expl, pts, cat, ground="grass", tilt=TILT, **kw):
    return dict(fn=fn, canvas=canvas, center=center, size=size, hit=hit, hp=hp, expl=expl, pts=pts, cat=cat,
                ground=ground, tilt=tilt, **kw)


REG = {
    "tank_hafif": ent(build_tank, (160, 160), (0, 0), (9, 15), 7, 40, "kucuk", 100, "tank", barrel=True),
    "tank_orta": ent(build_tank, (192, 192), (0, 0), (11, 18), 9, 75, "kucuk", 160, "tank", barrel=True),
    "tank_agir": ent(build_tank, (224, 224), (0, 0), (13.4, 21), 11, 130, "buyuk", 280, "tank", barrel=True),
    "ucaksavar": ent(build_aa, (160, 160), (0, 0), (14, 14), 7, 50, "kucuk", 150, "ucaksavar", barrel=True),
    "kamyon": ent(build_truck, (192, 192), (0, 0), (8, 20), 8, 35, "kucuk", 80, "arac"),
    "tanker": ent(build_tanker, (192, 192), (0, 0), (8, 21), 9, 45, "yakit", 140, "arac"),
    "depo_tanki": ent(build_depo, (256, 288), (4, 0), (28, 28), 15, 220, "yakit", 400, "yapi"),
    "varil_kirmizi": ent(lambda s, n: build_varil(s, n, "kirmizi", 1), (96, 96), (0, 0), (4.6, 4.6), 3, 10, "yakit", 25, "varil"),
    "varil_mavi": ent(lambda s, n: build_varil(s, n, "mavi", 1), (96, 96), (0, 0), (4.6, 4.6), 3, 10, "kucuk", 15, "varil"),
    "varil_sari": ent(lambda s, n: build_varil(s, n, "sari", 1), (96, 96), (0, 0), (4.6, 4.6), 3, 10, "buyuk", 30, "varil"),
    "varil4_kirmizi": ent(lambda s, n: build_varil(s, n, "kirmizi", 4), (160, 160), (0, 0), (11.8, 11.8), 7, 35, "yakit", 90, "varil"),
    "varil4_mavi": ent(lambda s, n: build_varil(s, n, "mavi", 4), (160, 160), (0, 0), (11.8, 11.8), 7, 35, "kucuk", 60, "varil"),
    "varil4_sari": ent(lambda s, n: build_varil(s, n, "sari", 4), (160, 160), (0, 0), (11.8, 11.8), 7, 35, "buyuk", 110, "varil"),
    "ev_kiremit": ent(build_ev_kiremit, (224, 224), (0, 0), (26, 20), 12, 60, "kucuk", 50, "yapi"),
    "ev_duz": ent(build_ev_duz, (224, 224), (0, 0), (24, 18), 11, 60, "kucuk", 50, "yapi"),
    "ambar": ent(build_ambar, (256, 224), (0, 0), (34, 24), 15, 100, "buyuk", 120, "yapi"),
    "karargah": ent(build_karargah, (256, 256), (0, -1), (36, 24), 16, 200, "buyuk", 500, "yapi"),
    "kopru_ayak_sol": ent(lambda s, n: build_foot(s, n, False), (160, 192), (0, 0), (20, 22), 11, 160, "buyuk", 150, "kopru", ground="bankL"),
    "kopru_orta_kemer": ent(build_kemer, (256, 192), (0, 0), (40, 22), 20, 220, "buyuk", 300, "kopru", ground="water"),
    "kopru_orta_kafes": ent(build_kafes, (256, 192), (0, 0), (40, 22), 20, 200, "buyuk", 300, "kopru", ground="water"),
    "kopru_ayak_sag": ent(lambda s, n: build_foot(s, n, True), (160, 192), (0, 0), (20, 22), 11, 160, "buyuk", 150, "kopru", ground="bankR"),
    "yol_duz": ent(lambda s, n: build_yol(s, n, False), (256, 256), (0, 0), (40, 40), 9, 80, "kucuk", 0, "yol", tilt=0.0),
    "yol_kavis": ent(lambda s, n: build_yol(s, n, True), (256, 256), (0, 0), (40, 40), 9, 80, "kucuk", 0, "yol", tilt=0.0),
    "bunker_sahil": ent(build_bunker, (224, 208), (0, 0), (26, 20), 13, 180, "buyuk", 250, "yapi", ground="sand"),
    "radar_kule": ent(build_radar, (224, 256), (0, 4), (14, 14), 8, 120, "buyuk", 300, "yapi"),
}

STATES = ("ok", "hasar", "yikik")


def do_object(name, out, samples, prev):
    R = REG[name]
    cw, ch = R["canvas"]
    cx, cy = R["center"]
    tilt = R["tilt"]
    os.makedirs(os.path.join(out, "_meta"), exist_ok=True)
    os.makedirs(os.path.join(out, "_preview"), exist_ok=True)
    meta = {"ad": name, "dosyalar": {}, "bbox_px": {}}
    for st in STATES:
        reset(st, name, samples)
        STATE["half"] = min(cw, ch) / 2.0 / PPU - 0.8
        STATE["cx"], STATE["cy"] = cx, cy
        STATE["hw"], STATE["hh"] = cw / 2.0 / PPU, ch / 2.0 / PPU
        R["fn"](st, name)
        has_b = bool(PARTS["barrel"])
        for o in PARTS["barrel"]:
            o.hide_render = True
        aim(cx, cy, 0.0, cw, ch, tilt)
        path = os.path.join(out, "%s_%s.png" % (name, st))
        render(path)
        bb, touch = alpha_bbox(path)
        meta["dosyalar"][st] = os.path.basename(path)
        meta["bbox_px"][st] = bb
        if touch:
            print("UYARI: %s %s kadraj kenarina degiyor %s" % (name, st, bb))
        if st == "ok":
            meta["capa_px"] = project((0, 0, 0), cw, ch)
        if has_b and st in ("ok", "hasar"):
            piv = META["pivot"]
            if st == "ok":
                meta["namlu_pivot_px"] = project(piv, cw, ch)
                reach = META["reach"]
                bs = int(math.ceil(2 * (reach + 1.0) * PPU / 8.0) * 8)
                meta["namlu_canvas_px"] = [bs, bs]
                meta["namlu_uzunluk_birim"] = round(reach, 1)
            bs = meta["namlu_canvas_px"][0]
            for o in PARTS["body"]:
                o.hide_render = True
            for o in PARTS["barrel"]:
                o.hide_render = False
            aim(piv[0], piv[1], piv[2], bs, bs, tilt)
            bp = os.path.join(out, "%s_namlu%s.png" % (name, "" if st == "ok" else "_hasar"))
            render(bp)
            meta["dosyalar"]["namlu" if st == "ok" else "namlu_hasar"] = os.path.basename(bp)
            for o in PARTS["body"]:
                o.hide_render = False
        if prev:
            for o in PARTS["barrel"] + PARTS["body"]:
                o.hide_render = False
            bpy.ops.mesh.primitive_plane_add(size=500, location=(cx, cy, -0.06))
            pl = bpy.context.active_object
            pl.is_shadow_catcher = True
            SC.cycles.samples = max(8, samples // 2)
            aim(cx, cy, 0.0, cw, ch, tilt)
            render(os.path.join(out, "_preview", "%s_%s.png" % (name, st)))
    R2 = {k: v for k, v in R.items() if k != "fn"}
    meta.update(R2)
    json.dump(meta, open(os.path.join(out, "_meta", name + ".json"), "w"), indent=1)
    print("TAMAM", name)


# ======================= manifest + sheet =======================
def _img_arr(path):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1].copy()      # ustten asagi


def _bg(kind, h, w, seed):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    grass = np.zeros((h, w, 3), np.float32)
    grass[..., 0] = 0.30 + 0.02 * np.sin(xx / 7.0 + yy / 11.0)
    grass[..., 1] = 0.42 + 0.03 * np.sin(xx / 9.0 - yy / 5.0)
    grass[..., 2] = 0.20
    water = np.zeros((h, w, 3), np.float32)
    water[..., 0] = 0.12 + 0.015 * np.sin(xx / 9.0 + yy / 13.0)
    water[..., 1] = 0.34 + 0.02 * np.sin(xx / 11.0 - yy / 7.0)
    water[..., 2] = 0.44 + 0.02 * np.sin(xx / 8.0 + yy / 15.0)
    sand = grass * 0 + np.array([0.76, 0.69, 0.5], np.float32)
    if kind == "water":
        base = water
    elif kind == "sand":
        base = sand
        base[: h // 5] = water[: h // 5] * 0.0 + base[: h // 5]
    elif kind in ("bankL", "bankR"):
        m = (xx < w * 0.58) if kind == "bankL" else (xx > w * 0.42)
        base = np.where(m[..., None], grass, water)
    else:
        base = grass
    base = base + (rng.random((h, w, 1)).astype(np.float32) - 0.5) * 0.04
    return base


def finalize(out):
    metas = []
    for n in REG:
        pth = os.path.join(out, "_meta", n + ".json")
        if os.path.exists(pth):
            metas.append(json.load(open(pth)))
    items = []
    for m in metas:
        cw, ch = m["canvas"]
        items.append({
            "ad": m["ad"], "kategori": m["cat"], "dosyalar": m["dosyalar"],
            "boyut_px": {"w": cw, "h": ch},
            "birim_olcegi": {"px_per_birim": PPU, "aciklama": "256 px = 40 birim (tum nesnelerde sabit)"},
            "boyut_birim": {"genislik": m["size"][0], "uzunluk": m["size"][1]},
            "capa_px": list(m["capa_px"]),
            "capa_aciklama": "nesne yer-merkezi (0,0,0) pikseli; ekran konumu = dunya konumu - capa. Nesne +Y(yukari) bakar.",
            "kamera_egim_derece": m["tilt"],
            "vurma_yaricapi_birim": m["hit"], "can": m["hp"], "patlama": m["expl"], "puan": m["pts"],
            "icerik_bbox_px": m["bbox_px"],
            "ground": m["ground"],
            **({"namlu": {"pivot_px_govde_icinde": list(m["namlu_pivot_px"]), "canvas_px": m["namlu_canvas_px"],
                          "capa_px": [m["namlu_canvas_px"][0] / 2, m["namlu_canvas_px"][1] / 2],
                          "uzunluk_birim": m["namlu_uzunluk_birim"],
                          "not": "namlu sprite'i pivot canvas merkezinde; yukari (+Y) bakar, pivot etrafinda dondur. yikik halinde namlu yok."}}
               if "namlu_pivot_px" in m else {}),
            "duman": "hasar sprite'ina pisirilmis (bake); oyunda ek parcacik istege bagli",
        })
    notes = {
        "genel": "Tum sprite'lar 6.4 px/birim. 'ok' hasarsiz, 'hasar' dumanli/kararmis, 'yikik' enkaz+krater (seffaf). Yol karolari tilt=0 (tam ustten, 40x40 birim, 16 birim serit).",
        "kopru": "Kopru dogu-bati yonunde: kopru_ayak_sol(20) + kopru_orta_kemer(40) + kopru_orta_kafes(40) + kopru_ayak_sag(20) = 120 birim; merkezler x=-50,-20,+20,+50. Orta yikikta seffaf (su gorunur).",
        "patlama": "kucuk | buyuk | yakit (yakit = sarj/zincir patlama + yanik leke)",
    }
    json.dump({"surum": 1, "px_per_birim": PPU, "notlar": notes, "nesneler": items}, open(os.path.join(out, "world_manifest.json"), "w"), indent=1, ensure_ascii=False)
    # ---- sheet ----
    MAXW = 1500
    cells = []      # (grp_index, arr_top_down, ground, w, h)
    for gi, m in enumerate(metas):
        for st in STATES:
            pv = os.path.join(out, "_preview", "%s_%s.png" % (m["ad"], st))
            if os.path.exists(pv):
                cells.append((gi, _img_arr(pv), m["ground"], m["ad"] + st))
        if "namlu" in m["dosyalar"]:
            cells.append((gi, _img_arr(os.path.join(out, m["dosyalar"]["namlu"])), m["ground"], m["ad"] + "n"))
    rows, cur, curw = [], [], 0
    lastg = None
    for c in cells:
        w = c[1].shape[1] + 4
        newgrp = c[0] != lastg
        if curw + w > MAXW and cur:
            rows.append(cur)
            cur, curw = [], 0
        cur.append(c)
        curw += w
        lastg = c[0]
    if cur:
        rows.append(cur)
    H = sum(max(c[1].shape[0] for c in r) + 4 for r in rows)
    W = max(sum(c[1].shape[1] + 4 for c in r) for r in rows)
    sheet = _bg("grass", H, W, 1) * 0.55
    y = 0
    for r in rows:
        rh = max(c[1].shape[0] for c in r)
        x = 0
        for (gi, a, ground, tag) in r:
            h, w = a.shape[:2]
            bg = _bg(ground, h, w, zlib.crc32(tag.encode()) & 0xffff)
            al = a[..., 3:4]
            comp = bg * (1 - al) + a[..., :3] * al
            comp[0, :, :] *= 0.6
            comp[-1, :, :] *= 0.6
            comp[:, 0, :] *= 0.6
            comp[:, -1, :] *= 0.6
            sheet[y:y + h, x:x + w] = comp
            x += w + 4
        y += rh + 4
    img = bpy.data.images.new("sheet", W, H, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    rgba = np.ones((H, W, 4), np.float32)
    rgba[..., :3] = np.clip(sheet, 0, 1)
    img.pixels.foreach_set(rgba[::-1].ravel())
    img.filepath_raw = os.path.join(out, "sheet.jpg")
    img.file_format = "JPEG"
    img.save()
    # kisimlar halinde (inceleme icin): 4 parca
    nrow = len(rows)
    print("SHEET", W, H, "satir", nrow, "nesne", len(metas))


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = OUT
    fast = "--fast" in a
    for x in a:
        if x.startswith("--out="):
            out = x[6:]
    names = [x for x in a if not x.startswith("--")]
    os.makedirs(out, exist_ok=True)
    if "--only-final" not in a:
        for n in (names or list(REG)):
            do_object(n, out, 8 if fast else SAMPLES, "--no-prev" not in a)
    if "--no-final" not in a:
        reset("ok", "sheet", 8)
        finalize(out)


main()
