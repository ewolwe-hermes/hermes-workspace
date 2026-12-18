"""Skyirs: yeni acilis sinematigi + hangar zemini + gorev masasi (Blender / Cycles).

Kullanim (SIRALI, tek kare / calistirma):
  tools/blender/run_blender.sh tools/blender/intro.py <sahne> [ornek] [cikis_klasoru]
sahne: f1 f2 f3 f4 f5 f6 hangar_bg briefing_table
Cikti: blender_out/intro/intro_<n>.png  (960x540), hangar_bg.png, briefing_table.png

Her sey ozgun: sprite'lar yalniz blender_out/v4 (oyuncu ucaklari) ve blender_out/maps (zemin)
dosyalarindan okunur. Vantor ekipmani (grafit gri + turuncu serit) burada ilkellerle uretilir.
Insan figuru yok. aircraft.py / world_objects.py / terrain.py'ye dokunulmaz.
"""
import bpy, sys, os, math, random
import numpy as np
from mathutils import Vector, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "blender_out", "intro")
V4 = os.path.join(ROOT, "blender_out", "v4")
MAPS = os.path.join(ROOT, "blender_out", "maps")
RW, RH = 960, 540
SUN_DIR = Vector((0.55, -0.40, -0.73)).normalized()   # sprite golgeleriyle ayni yon (sag-asagi)

# ---------------------------------------------------------------- sayisal yardimcilar
def srgb(h):
    h = h.lstrip('#')
    if len(h) == 3: h = ''.join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

def lin(h):
    return tuple(c ** 2.2 for c in srgb(h)) + (1.0,)

def up(a, H, W):
    h, w = a.shape[:2]
    ys = np.linspace(0, h - 1, H); xs = np.linspace(0, w - 1, W)
    y0 = np.floor(ys).astype(int); y1 = np.minimum(y0 + 1, h - 1)
    x0 = np.floor(xs).astype(int); x1 = np.minimum(x0 + 1, w - 1)
    ex = (1,) * (a.ndim - 2)
    fy = (ys - y0).reshape((H, 1) + ex); fx = (xs - x0).reshape((1, W) + ex)
    r0 = a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx
    r1 = a[y1][:, x0] * (1 - fx) + a[y1][:, x1] * fx
    return r0 * (1 - fy) + r1 * fy

def fbm(H, W, seed, octs=((6, .5), (20, .3), (70, .2))):
    rng = np.random.RandomState(seed)
    o = np.zeros((H, W), np.float32)
    for g, wt in octs:
        gh = max(2, int(g * H / max(H, W))); gw = max(2, int(g * W / max(H, W)))
        o += wt * up(rng.rand(gh, gw).astype(np.float32), H, W)
    return o

def boxblur(a, r, n=2):
    a = a.astype(np.float32)
    for _ in range(n):
        for ax in (0, 1):
            c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(a.ndim)], mode='edge'), axis=ax)
            sl_hi = [slice(None)] * a.ndim; sl_lo = [slice(None)] * a.ndim
            sl_hi[ax] = slice(2 * r + 1, None); sl_lo[ax] = slice(0, -(2 * r + 1))
            a = (c[tuple(sl_hi)] - c[tuple(sl_lo)]) / (2 * r + 1)
    return a

class Canvas:
    """Metre koordinatli numpy tuval. Merkez (0,0); +y yukari. Satir 0 = ust."""
    def __init__(self, wm, hm, ppm, base):
        self.ppm = ppm; self.W = int(wm * ppm); self.H = int(hm * ppm)
        self.a = np.zeros((self.H, self.W, 3), np.float32); self.a[:] = base
        self.wm, self.hm = wm, hm
        yy, xx = np.mgrid[0:self.H, 0:self.W]
        self.X = (xx + .5) / ppm - wm / 2.0; self.Y = hm / 2.0 - (yy + .5) / ppm

    def mix(self, mask, color, alpha=1.0):
        m = (mask * alpha)[..., None]
        self.a = self.a * (1 - m) + np.array(color, np.float32) * m

    def seg(self, p0, p1, w, color, alpha=1.0, dash=None, soft=0.04):
        p0 = np.array(p0, float); p1 = np.array(p1, float); d = p1 - p0; L = np.hypot(*d); u = d / L; n = np.array([-u[1], u[0]])
        pad = w + 1
        xa, xb = min(p0[0], p1[0]) - pad, max(p0[0], p1[0]) + pad; ya, yb = min(p0[1], p1[1]) - pad, max(p0[1], p1[1]) + pad
        c0 = max(0, int((xa + self.wm / 2) * self.ppm)); c1 = min(self.W, int((xb + self.wm / 2) * self.ppm) + 1)
        r0 = max(0, int((self.hm / 2 - yb) * self.ppm)); r1 = min(self.H, int((self.hm / 2 - ya) * self.ppm) + 1)
        if c1 <= c0 or r1 <= r0: return
        X = self.X[r0:r1, c0:c1] - p0[0]; Y = self.Y[r0:r1, c0:c1] - p0[1]
        t = X * u[0] + Y * u[1]; s = X * n[0] + Y * n[1]
        m = np.clip((w / 2 - np.abs(s)) / soft + .5, 0, 1) * ((t >= 0) & (t <= L))
        if dash:
            m = m * (np.mod(t, dash[0] + dash[1]) < dash[0])
        sub = self.a[r0:r1, c0:c1]; mm = (m * alpha)[..., None]
        self.a[r0:r1, c0:c1] = sub * (1 - mm) + np.array(color, np.float32) * mm

    def hazard(self, p0, p1, w, c1=(.95, .72, .08), c2=(.08, .08, .08), period=1.0):
        # sari-siyah alti cizgili serit (yatay/dikey)
        self.seg(p0, p1, w, c2)
        p0 = np.array(p0, float); p1 = np.array(p1, float); d = p1 - p0; L = np.hypot(*d); u = d / L; n = np.array([-u[1], u[0]])
        k = 0.0
        while k < L:
            a = p0 + u * k; b = p0 + u * min(L, k + period * .5)
            self.seg(a - n * w * .5, b + n * w * .5, period * .22, c1) if False else self.seg(a, b, w, c1, soft=0.03)
            k += period

    def blob(self, cx, cy, rx, ry, color, alpha, seed=0):
        m = np.exp(-(((self.X - cx) / rx) ** 2 + ((self.Y - cy) / ry) ** 2) * 2.0)
        self.mix(m, color, alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        m = ((self.X >= x0) & (self.X <= x1) & (self.Y >= y0) & (self.Y <= y1)).astype(np.float32)
        self.mix(m, color, alpha)

def to_bpy(arr, name, alpha=None):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    if alpha is not None:
        rgba = np.dstack([arr, alpha])
    else:
        rgba = np.dstack([arr, np.ones((h, w), np.float32)])
    img.pixels.foreach_set(np.ascontiguousarray(np.clip(rgba[::-1], 0, 1).astype(np.float32)).ravel())
    img.pack()
    return img

def load_arr(path):
    img = bpy.data.images.load(path); w, h = img.size
    a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[::-1].copy()
    bpy.data.images.remove(img)
    return a

# ---------------------------------------------------------------- sahne kurulumu
def init(samples=28, world=(0.5, 0.55, 0.6), wstr=0.6, exposure=0.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'; sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transparent_max_bounces = 10; sc.cycles.transmission_bounces = 2
    sc.render.resolution_x = RW; sc.render.resolution_y = RH; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = exposure
    sc.render.film_transparent = False
    w = bpy.data.worlds.new('w'); w.use_nodes = True; sc.world = w
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = world + (1,); bg.inputs[1].default_value = wstr
    return sc

def M(color, rough=0.6, metal=0.0, emit=None, es=0.0):
    m = bpy.data.materials.new('m'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(color) if isinstance(color, str) else tuple(color) + (1,)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit is not None:
        b.inputs['Emission Color'].default_value = lin(emit) if isinstance(emit, str) else tuple(emit) + (1,)
        b.inputs['Emission Strength'].default_value = es
    return m

def EM(color, strength=8.0):
    m = bpy.data.materials.new('e'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial')
    e.inputs[0].default_value = lin(color) if isinstance(color, str) else tuple(color) + (1,)
    e.inputs[1].default_value = strength; nt.links.new(e.outputs[0], o.inputs[0])
    return m

def _tex_mat(img, kind, tint=(1, 1, 1), bright=1.0, rough=0.9, alpha_tex=None):
    m = bpy.data.materials.new('t'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Linear'; t.extension = 'EXTEND'
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 1.0; mul.inputs[7].default_value = tuple(c * bright for c in tint) + (1,)
    L.new(t.outputs['Color'], mul.inputs[6])
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    if kind == 'diffuse':
        s = nt.nodes.new('ShaderNodeBsdfDiffuse'); L.new(mul.outputs[2], s.inputs['Color']); L.new(s.outputs[0], o.inputs[0])
    elif kind == 'emit':
        s = nt.nodes.new('ShaderNodeEmission'); L.new(mul.outputs[2], s.inputs['Color']); L.new(s.outputs[0], o.inputs[0])
    elif kind == 'sprite':       # yayilan isik yok; saydam kenar
        s = nt.nodes.new('ShaderNodeEmission'); L.new(mul.outputs[2], s.inputs['Color'])
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
        L.new(t.outputs['Alpha'], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(s.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
    elif kind == 'shadow':
        s = nt.nodes.new('ShaderNodeBsdfDiffuse'); s.inputs['Color'].default_value = (0, 0, 0, 1)
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
        L.new(t.outputs['Alpha'], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(s.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
    return m

def plane(img, loc, size, kind='diffuse', rot=(0, 0, 0), tint=(1, 1, 1), bright=1.0, order='XYZ', shadow_ray=False):
    bpy.ops.mesh.primitive_plane_add(size=1)
    ob = bpy.context.active_object
    ob.scale = (size[0], size[1], 1); ob.location = loc
    ob.rotation_mode = order; ob.rotation_euler = rot
    ob.data.materials.append(_tex_mat(img, kind, tint, bright))
    if kind in ('sprite', 'shadow', 'emit'):
        ob.visible_shadow = False
    return ob

def box(loc, size, mat, rot=(0, 0, 0), bev=0.0, parent=None, shadow=True):
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.active_object
    ob.scale = size; ob.location = loc; ob.rotation_euler = rot
    ob.data.materials.append(mat)
    if bev > 0:
        md = ob.modifiers.new('b', 'BEVEL'); md.width = bev; md.segments = 2; md.limit_method = 'ANGLE'
    if parent: ob.parent = parent
    ob.visible_shadow = shadow
    return ob

def cyl(loc, r, h, mat, rot=(0, 0, 0), seg=20, parent=None, r2=None, bev=0.0):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=seg)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, vertices=seg)
    ob = bpy.context.active_object
    ob.location = loc; ob.rotation_euler = rot; ob.data.materials.append(mat)
    for p in ob.data.polygons: p.use_smooth = True
    if bev > 0:
        md = ob.modifiers.new('b', 'BEVEL'); md.width = bev; md.segments = 2
    if parent: ob.parent = parent
    return ob

def sphere(loc, r, mat, scale=(1, 1, 1), seg=16, shadow=True):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2)
    ob = bpy.context.active_object; ob.location = loc; ob.scale = scale
    for p in ob.data.polygons: p.use_smooth = True
    ob.data.materials.append(mat); ob.visible_shadow = shadow
    return ob

def torus(loc, R, r, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=28, minor_segments=10)
    ob = bpy.context.active_object; ob.location = loc; ob.rotation_euler = rot
    for p in ob.data.polygons: p.use_smooth = True
    ob.data.materials.append(mat); return ob

def empty(loc, rotz=0.0):
    e = bpy.data.objects.new('g', None); bpy.context.scene.collection.objects.link(e)
    e.location = loc; e.rotation_euler = (0, 0, rotz); return e

def sun(strength=3.0, color=(1, .95, .85), d=SUN_DIR, angle=0.03):
    ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = strength; ld.color = color; ld.angle = angle
    o = bpy.data.objects.new('sun', ld); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return o

def plight(loc, power, color=(1, .6, .3), r=0.5):
    ld = bpy.data.lights.new('p', 'POINT'); ld.energy = power; ld.color = color; ld.shadow_soft_size = r
    o = bpy.data.objects.new('p', ld); bpy.context.scene.collection.objects.link(o); o.location = loc; return o

def camera(loc, tilt=0.0, yaw=0.0, lens=28, ortho=None):
    cd = bpy.data.cameras.new('c')
    if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho
    else: cd.lens = lens
    cd.clip_end = 2000
    o = bpy.data.objects.new('c', cd); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (tilt, 0, yaw); bpy.context.scene.camera = o; return o

def render(path):
    sc = bpy.context.scene; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    print("YAZILDI", path)

# ---------------------------------------------------------------- ucak sprite + golge
_sprite_cache = {}
def sprite_img(name):
    if name not in _sprite_cache:
        a = load_arr(os.path.join(V4, "sprite_%s.png" % name))
        rgb = a[..., :3].copy(); al = a[..., 3].copy()
        img = to_bpy(rgb, "spr_" + name, al)
        al2 = boxblur(al, 3, 3) * 0.62
        sh = to_bpy(np.zeros_like(rgb), "sh_" + name, al2)
        _sprite_cache[name] = (img, sh)
    return _sprite_cache[name]

def aircraft(name, x, y, z=0.0, yaw=0.0, roll=0.0, pitch=0.0, span=15.0, bright=1.0, tint=(1, 1, 1), shadow_z=None, shadow=True, ground_z=0.0):
    """name: p51|spitfire|bf109|zero. yaw: 0 = burun +Y (yukari); + sol (saat yonu tersi)."""
    img, sh = sprite_img(name)
    S = span * 256.0 / 190.0 * 0.96
    ob = plane(img, (x, y, z), (S, S), 'sprite', rot=(pitch, roll, yaw), tint=tint, bright=bright, order='YXZ')
    if shadow:
        h = z - ground_z if shadow_z is None else shadow_z
        k = h / -SUN_DIR.z
        sx, sy = x + SUN_DIR.x * k, y + SUN_DIR.y * k
        plane(sh, (sx, sy, ground_z + 0.03), (S, S), 'shadow', rot=(0, 0, yaw))
    return ob

# ---------------------------------------------------------------- Vantor ekipmani (grafit gri + turuncu serit)
GRAPH = '#3a3e43'; GRAPH2 = '#2b2e32'; ORG = '#f0791a'; TYRE = '#101112'
def vantor_truck(x, y, rotz, tank=False, z0=0.0, burning=False):
    g = empty((x, y, z0), rotz)
    mg = M(GRAPH, .55, .25); mo = M(ORG, .5, .1); mt = M(TYRE, .9); md = M(GRAPH2, .5, .3)
    # kamyon +Y'ye bakar
    box((0, 3.1, 1.55), (2.5, 2.4, 2.1), mg, bev=.15, parent=g)           # kabin
    box((0, 3.95, 1.9), (2.1, .15, 0.9), M('#1b2a33', .1, .0), parent=g)   # cam
    box((0, 3.1, 2.64), (1.0, 2.1, 0.08), mo, parent=g)                    # kabin cati seridi
    box((0, 0.0, 0.85), (2.1, 8.0, 0.4), md, parent=g)                     # sasi
    if tank:
        cyl((0, -0.6, 2.1), 1.15, 5.6, mg, rot=(math.pi / 2, 0, 0), parent=g)
        for yy in (-2.6, -0.6, 1.4):
            cyl((0, yy, 2.1), 1.17, 0.35, mo, rot=(math.pi / 2, 0, 0), parent=g)
        cyl((0, -0.6, 3.3), .45, .25, md, parent=g)
    else:
        box((0, -1.0, 2.1), (2.6, 5.4, 2.2), mg, bev=.12, parent=g)       # kasa
        box((0, -1.0, 3.25), (0.7, 5.4, 0.1), mo, parent=g)                # tavan seridi
        box((1.31, -1.0, 2.1), (.06, 5.4, .5), mo, parent=g); box((-1.31, -1.0, 2.1), (.06, 5.4, .5), mo, parent=g)
    for wy in (3.1, -0.5, -3.2):
        for wx in (-1.2, 1.2):
            cyl((wx, wy, 0.75), .75, .55, mt, rot=(0, math.pi / 2, 0), parent=g)
    return g

def vantor_tank(x, y, rotz):
    g = empty((x, y, 0), rotz); mg = M(GRAPH, .6, .3); mo = M(ORG, .5, .1); md = M(GRAPH2, .7, .3)
    box((0, 0, 1.2), (3.6, 7.2, 1.4), mg, bev=.2, parent=g)
    box((-1.95, 0, 0.9), (.7, 7.6, 1.2), md, parent=g); box((1.95, 0, 0.9), (.7, 7.6, 1.2), md, parent=g)
    box((0, -.5, 2.4), (2.6, 3.0, 1.1), mg, bev=.2, parent=g)
    cyl((0, 3.8, 2.5), .22, 5.0, md, rot=(math.pi / 2, 0, 0), parent=g)
    box((0, -.5, 3.0), (.8, 2.4, .08), mo, parent=g)
    return g

def vantor_bridge(L=44.0, Wd=9.0, z=3.0, broken=False, gap=14.0, ang=0.30):
    """Dogu-bati dogrultusunda celik kafes kopru. Merkez (0,0). broken: orta kopuk, iki parca suya sarkar."""
    mg = M(GRAPH, .55, .35); mo = M(ORG, .45, .2); md = M('#232527', .8, .0); mc = M('#8a867d', .9)
    # ayaklar
    for s in (-1, 1):
        box((s * (L / 2 + 2.5), 0, z / 2 - .1), (7.0, Wd + 3, z + .6), mc, bev=.2)
    def span_piece(parent, x0, x1, broken_end=False):
        l = x1 - x0; cx = (x0 + x1) / 2
        box((cx, 0, z), (l, Wd, 0.8), md, parent=parent)
        n = max(2, int(l / 5.5))
        for i in range(n):
            xx = x0 + (i + .5) * l / n
            if (i % 2) == 0: box((xx, 0, z + .42), (1.8, .22, .03), M('#d8d6cf', .8), parent=parent)
        for s in (-1, 1):
            box((cx, s * (Wd / 2 + .15), z + 2.6), (l, .5, .5), mg, parent=parent)           # ust kusak
            box((cx, s * (Wd / 2 + .15), z + .95), (l, .35, 1.0), mo, parent=parent)         # turuncu korkuluk
        m = max(2, int(l / 5.0))
        for i in range(m + 1):
            xx = x0 + i * l / m
            for s in (-1, 1): box((xx, s * (Wd / 2 + .15), z + 1.6), (.4, .4, 2.6), mg, parent=parent)
            box((xx, 0, z + 2.6), (.5, Wd + .3, .45), mo if i % 2 == 0 else mg, parent=parent)
        return parent
    if not broken:
        g = empty((0, 0, 0)); span_piece(g, -L / 2, L / 2)
        return [g]
    out = []
    ga = empty((-L / 2, 0, 0)); ga.rotation_euler = (0.0, ang, 0.0)          # sol parca: ic uc asagi
    # parca yerelinde: x0=0.. (L-gap)/2, dondurme ekseni sol ayak
    pa = empty((0, 0, 0)); pa.parent = ga
    span_piece(pa, 0.0, (L - gap) / 2); out.append(ga)
    gb = empty((L / 2, 0, 0)); gb.rotation_euler = (0.0, -ang * 1.2, 0.0)
    pb = empty((0, 0, 0)); pb.parent = gb
    span_piece(pb, -(L - gap) / 2 * 0.85, 0.0); out.append(gb)
    return out

def fireball(loc, r, flash=True):
    sphere(loc, r * 1.2, EM('#a82a08', 3), (1.05, 1, .7), seg=20)
    sphere((loc[0] - r * .08, loc[1] + r * .05, loc[2] + r * .55), r * .85, EM('#e8601a', 7), (1, 1, .8), seg=20)
    sphere((loc[0] - r * .12, loc[1] + r * .1, loc[2] + r * 1.1), r * .55, EM('#ffb23a', 14), (1, 1, .8), seg=20)
    sphere((loc[0] - r * .15, loc[1] + r * .14, loc[2] + r * 1.55), r * .3, EM('#fff1b8', 30), (1, 1, .8), seg=16)
    if flash: plight((loc[0], loc[1], loc[2] + r * 2.5), r * r * 500, (1, .6, .25), r)

def smoke(loc, n, r0, spread, drift=(0, 0), rise=1.2, seed=1, dark=0.05):
    rng = random.Random(seed)
    for i in range(n):
        t = i / max(1, n - 1)
        p = (loc[0] + drift[0] * t * spread + rng.uniform(-1, 1) * r0 * (.6 + t), loc[1] + drift[1] * t * spread + rng.uniform(-1, 1) * r0 * (.6 + t), loc[2] + t * spread * rise + r0)
        d = dark + rng.random() * .06
        sphere(p, r0 * (0.8 + t * 1.8) * rng.uniform(.8, 1.2), M((d, d * 0.98, d * .96), 1.0), (1, 1, .8), seg=14)

def debris(loc, n, spread, seed=3, zmax=10):
    rng = random.Random(seed); mg = M(GRAPH, .6, .3); mo = M(ORG, .5)
    for i in range(n):
        a = rng.uniform(0, 6.283); d = rng.uniform(.3, 1) * spread
        p = (loc[0] + math.cos(a) * d, loc[1] + math.sin(a) * d, loc[2] + rng.uniform(.5, zmax))
        s = rng.uniform(.3, 1.4)
        box(p, (s, s * rng.uniform(.4, 2.2), s * .3), mg if rng.random() < .7 else mo, rot=(rng.random() * 3, rng.random() * 3, rng.random() * 3))

# ---------------------------------------------------------------- yer dokulari
def map_crop(n, r0, r1, c0, c1):
    return load_arr(os.path.join(MAPS, "map_%d.png" % n))[r0:r1, c0:c1, :3]

def sea_pad(a, left, seed=5):
    """Haritanin solundaki deniz kenarini sola uzat (dalga cizgileriyle)."""
    edge = a[:, :3, :].mean(axis=1)                     # (H,3)
    H = a.shape[0]
    edge_raw = edge
    edge = boxblur(edge[:, None, :], 120, 4)[:, 0, :]    # satirlar arasi seritleme olmasin
    n = fbm(H, left, seed, ((10, .5), (40, .3), (120, .2)))
    k = np.linspace(.88, 1.0, left)[None, :, None]       # uzakta biraz koyu
    w = (np.linspace(0, 1, left) ** 10)[None, :, None]    # haritaya yakin yerde ham kenar rengi (dikis gorunmesin)
    base = edge[:, None, :] * (1 - w) + edge_raw[:, None, :] * w
    pad = base * k * (0.88 + 0.24 * n[..., None])
    return np.concatenate([pad, a], axis=1)

def tone(a, mul=(1, 1, 1), gamma=1.0, vig=0.0):
    a = np.clip(a, 0, 1) ** gamma * np.array(mul, np.float32)
    if vig > 0:
        H, W = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]
        d = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)); a = a * (1 - vig * np.clip(d - .35, 0, 1.2) ** 2)[..., None]
    return np.clip(a, 0, 1)

def concrete(wm, hm, ppm, seed, base=(.52, .51, .48), slab=5.0, wear=1.0):
    c = Canvas(wm, hm, ppm, base)
    n1 = fbm(c.H, c.W, seed); n2 = fbm(c.H, c.W, seed + 1, ((30, .5), (150, .5)))
    rng = np.random.RandomState(seed)
    sx = np.floor((c.X + 100) / slab).astype(int); sy = np.floor((c.Y + 100) / slab).astype(int)
    h = ((sx * 73856093) ^ (sy * 19349663)) % 1000 / 1000.0
    c.a = c.a * (0.86 + 0.16 * h + 0.14 * (n1 - .5) * 2)[..., None] * (0.97 + 0.06 * n2)[..., None]
    fx = np.abs(np.mod(c.X + 100, slab)); fy = np.abs(np.mod(c.Y + 100, slab))
    seam = np.minimum(np.minimum(fx, slab - fx), np.minimum(fy, slab - fy))
    c.a *= (1 - 0.35 * np.clip(1 - seam / 0.06, 0, 1))[..., None]
    st = np.clip((fbm(c.H, c.W, seed + 9, ((5, .6), (18, .4))) - .62) * 5, 0, 1) * wear   # yag lekeleri
    c.mix(st, (.15, .14, .13), .55)
    return c

def asphalt(wm, hm, ppm, seed, base=(.20, .20, .21)):
    c = Canvas(wm, hm, ppm, base)
    n1 = fbm(c.H, c.W, seed); n2 = fbm(c.H, c.W, seed + 2, ((60, .5), (260, .5)))
    c.a = c.a * (0.82 + .3 * n1)[..., None] * (0.92 + .16 * n2)[..., None]
    # lastik izleri
    for k in range(6):
        y = (np.random.RandomState(seed + k).rand() - .5) * hm * .5
        c.seg((-wm / 2, y), (wm / 2, y + 2), .9, (.12, .12, .125), .35, soft=.4)
    return c

def finish_canvas(c, name):
    return to_bpy(np.clip(c.a, 0, 1), name)

# ================================================================ SAHNELER
def scene_hangar_bg(samples):
    """Ustten hangar zemini: beton, sari seritler, alet dolaplari, varil, lastik, hortum. Orta bos (ucak secimi)."""
    sc = init(samples, world=(.8, .82, .86), wstr=.9)
    ppm = 40
    c = concrete(46, 26, ppm, 11)
    # sari guvenlik cizgileri
    c.hazard((-15.5, -7.4), (15.5, -7.4), .34); c.hazard((-15.5, 7.2), (15.5, 7.2), .34)
    c.hazard((-15.5, -7.4), (-15.5, 7.2), .34); c.hazard((15.5, -7.4), (15.5, 7.2), .34)
    yel = (.93, .70, .06)
    c.seg((-23, -2.4), (-15.9, -2.4), .22, yel, dash=(1.6, .9)); c.seg((15.9, -2.4), (23, -2.4), .22, yel, dash=(1.6, .9))
    c.seg((-19.5, -13), (-19.5, 13), .26, yel); c.seg((19.5, -13), (19.5, 13), .26, yel)
    c.rect(-10, -.15, 10, .15, (.9, .88, .8), .0)
    c.blob(-12, -3.5, 2.5, 1.4, (.1, .1, .1), .35); c.blob(13, 4.2, 2.0, 1.1, (.12, .1, .08), .3)
    # beyaz park kutulari (ucak yeri) hafifce
    for x0 in (-7, 0, 7):
        c.seg((x0 - 3.2, -5.6), (x0 + 3.2, -5.6), .1, (.85, .85, .82), .5); c.seg((x0 - 3.2, 5.6), (x0 + 3.2, 5.6), .1, (.85, .85, .82), .5)
    img = finish_canvas(c, 'hangar_floor')
    plane(img, (0, 0, 0), (46, 26), 'diffuse')
    sun(3.2, (1, .96, .9), Vector((0.25, -0.2, -0.95)).normalized(), angle=0.12)
    # alet dolaplari (ust duvar boyunca) + tezgah
    red = M('#b3262b', .45, .2); gray = M('#8a9096', .4, .6); dark = M('#2d3033', .6, .2); wood = M('#7b5a3a', .7)
    for i in range(7):
        x = -17 + i * 1.35
        box((x, 11.4, .8), (1.2, .8, 1.6), red, bev=.04)
        box((x, 11.4, 1.62), (1.1, .7, .06), gray)
        for k in range(4): box((x, 10.99, .35 + k * .38), (.9, .03, .3), M('#8e1b20', .4, .3))
    for i in range(3):
        x = -17.5 + i * 1.5
        box((x, 9.95, .45), (1.3, .7, .9), M('#c9c4b6', .5, .4), bev=.04); box((x, 9.95, .95), (1.35, .75, .06), dark)
    box((15.5, 11.2, .55), (5.0, 1.2, 1.1), wood, bev=.05); box((15.5, 11.2, 1.12), (5.1, 1.3, .08), gray)
    box((14.4, 11.1, 1.35), (.5, .35, .4), M('#d9a21b', .5), bev=.04); box((16.2, 11.3, 1.2), (.3, .5, .14), dark)
    # varillar (sol alt)
    cols = ['#c0392b', '#2b5fb0', '#d9a21b', '#5d6670', '#c0392b', '#2b5fb0']
    pos = [(-19.0, -10.4), (-17.9, -10.9), (-18.4, -9.3), (-20.1, -10.0), (-17.1, -9.6), (-19.6, -8.7)]
    for col, (x, y) in zip(cols, pos):
        m = M(col, .35, .5); cyl((x, y, .55), .36, 1.1, m, bev=.02)
        cyl((x, y, 1.12), .30, .04, M('#222426', .4, .6)); torus((x, y, .55), .36, .03, M('#222426', .4, .6)); torus((x, y, .85), .36, .03, M('#222426', .4, .6))
    cyl((-21.5, -10.8, .02), 1.0, .02, M('#14110e', .9))                              # yag lekesi
    # lastikler (sag alt)
    rub = M('#171717', .85)
    for i in range(3): torus((19.0 + (i % 2) * .15, -10.0, .2 + i * .36), .46, .19, rub)
    torus((20.3, -8.6, .2), .46, .19, rub); torus((17.7, -11.0, .2), .46, .19, rub, rot=(.0, 0, 0))
    torus((21.1, -10.5, .55), .46, .19, rub, rot=(1.45, 0.1, 0))
    # hortum (sari-turuncu helezon + kuyruk), kompresor
    mh = M('#e0a010', .5)
    pts = []
    for i in range(80):
        t = i / 79.0; a = t * 6.283 * 2.6; r = 1.5 - t * .9
        pts.append((-12 + math.cos(a) * r, -10.2 + math.sin(a) * r * .85, .09 + t * .1))
    for i in range(1, 22):
        pts.append((-12 + i * .45, -10.2 + math.sin(i * .5) * .6, .09))
    cd = bpy.data.curves.new('hose', 'CURVE'); cd.dimensions = '3D'; cd.bevel_depth = .09; cd.bevel_resolution = 3
    sp = cd.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (q[0], q[1], q[2], 1)
    ho = bpy.data.objects.new('hose', cd); sc.collection.objects.link(ho); ho.data.materials.append(mh)
    box((-3.8, -10.4, .55), (1.6, .9, 1.1), M('#2c6f9c', .4, .3), bev=.08); cyl((-3.8, -10.4, 1.25), .3, .3, dark)
    # varillar / kasalar sag ust, forklift paleti
    for i in range(4): box((11.5 + (i % 2) * 1.2, -10.5 + (i // 2) * 1.2, .35), (1.0, 1.0, .7), M('#7a6a4a', .8), rot=(0, 0, .1 * i))
    box((20.6, 7.6, .09), (1.8, 1.2, .18), wood); box((20.6, 7.6, .55), (1.4, 1.0, .7), M('#6e6552', .8), bev=.04)
    box((-20.5, 6.5, .11), (2.2, 1.3, .22), wood); cyl((-20.4, 6.4, .62), .5, .8, M('#d9a21b', .35, .5), bev=.02)
    camera((0, 0, 40), ortho=36.0)
    render(os.path.join(OUT, "hangar_bg.png"))

def scene_table(samples):
    """Gorev masasi: ustten ahsap masa, uzerinde sepya bolge haritasi, igneler, ip, pusula, kalem, kupa."""
    sc = init(samples, world=(.35, .3, .26), wstr=.35)
    ppm = 30
    # ahsap masa
    c = Canvas(40, 22.5, ppm, (.36, .22, .12))
    rng = np.random.RandomState(4)
    grain = up(rng.rand(1, c.W).astype(np.float32), c.H, c.W)
    gr2 = fbm(c.H, c.W, 4, ((3, .5), (9, .3), (40, .2)))
    plank = np.floor((c.Y + 50) / 2.2).astype(int)
    ph = ((plank * 2654435761) % 1000) / 1000.0
    streak = np.sin((c.X * 3.5 + gr2 * 30 + ph * 12)) * .5 + .5
    c.a = c.a * (0.75 + .4 * ph + .25 * streak)[..., None] * (.9 + .2 * grain)[..., None]
    sm = np.minimum(np.abs(np.mod(c.Y + 50, 2.2)), 2.2 - np.abs(np.mod(c.Y + 50, 2.2)))
    c.a *= (1 - .55 * np.clip(1 - sm / .05, 0, 1))[..., None]
    table = finish_canvas(c, 'wood')
    plane(table, (0, 0, 0), (40, 22.5), 'diffuse')
    # sepya harita: 6 bolge seridi yan yana + izgara + eski kagit
    strips = []
    for n in range(1, 7):
        a = map_crop(n, 0, 6480, 0, 960)
        s = up(a, 1080, 180)
        strips.append(s)
    big = np.concatenate(strips, axis=1)                                   # 1080 x 1080
    big = up(big, 600, 960)                                                # 960 x 600 (yatay)
    g = big.mean(axis=2, keepdims=True)
    sep = np.clip((g * 0.75 + big * 0.25) * np.array([1.12, .95, .72]) + .04, 0, 1)
    H, W = sep.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    for k in range(1, 6): sep[:, int(k * W / 6) - 1:int(k * W / 6) + 1] *= .45            # bolge ayirici katlama cizgisi
    sep[::60, :] *= .8; sep[:, ::60] *= .8                                                # izgara
    fold = np.exp(-((yy - H / 2) / 3.0) ** 2)[..., None] * .12; sep = sep * (1 - fold)
    edge = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)) / 22.0
    sep *= (0.55 + .45 * np.clip(edge, 0, 1))[..., None]
    sep *= (.9 + .14 * fbm(H, W, 3))[..., None]
    mp = to_bpy(sep, 'sepia')
    plane(mp, (0, .6, .03), (24.0, 15.0), 'diffuse')
    # kagit kenari golgesi icin alt kagit
    box((0, .6, .012), (24.6, 15.6, .02), M('#d8c9a2', .9))
    # igneler (bolge basina) + kirmizi ip
    pins = [(-9.9, 1.8), (-6.0, -1.6), (-2.0, 3.5), (2.0, -2.8), (6.0, 2.0), (9.9, -3.6)]
    red = M('#c0261b', .35, .1); org = M('#f07a1a', .35, .1); stringm = M('#a3201a', .8)
    for i, (x, y) in enumerate(pins):
        cyl((x, y, .55), .12, 1.0, M('#cfd2d6', .3, .9))
        sphere((x, y, 1.15), .32, org if i == 5 else red)
    for (a, b) in zip(pins[:-1], pins[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
        o = cyl(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, .95), .03, L, stringm)
        o.rotation_euler = Euler((0, math.pi / 2, math.atan2(dy, dx)), 'XYZ')
    # kucuk ucak jetonlari (sprite) haritanin ustunde
    aircraft('p51', -4.2, -4.4, .35, yaw=.6, span=2.2, shadow_z=.35)
    aircraft('spitfire', 3.8, 4.7, .35, yaw=-.5, span=2.2, shadow_z=.35)
    aircraft('zero', 11.3, -.4, .35, yaw=.2, span=2.2, shadow_z=.35)
    # pusula
    cyl((-13.2, -6.2, .35), 1.5, .7, M('#8a6d2b', .35, .9), bev=.05)
    cyl((-13.2, -6.2, .72), 1.25, .06, M('#e8e2cf', .6))
    box((-13.2, -6.2, .8), (.12, 2.1, .04), M('#c0261b', .4)); box((-13.2, -6.2, .79), (.12, 1.0, .04), M('#222', .4)).rotation_euler = (0, 0, 0)
    # cetvel, kalem, kupa, not kagitlari
    box((8.4, -7.3, .2), (11.0, .9, .1), M('#d9a21b', .5), rot=(0, 0, .03))
    for i in range(24): box((3.2 + i * .45, -7.0, .27), (.03, .4 if i % 5 == 0 else .25, .03), M('#222', .6), rot=(0, 0, .03))
    box((-9.5, -8.0, .22), (6.5, .22, .22), M('#d6402a', .4), rot=(0, 0, .25), bev=.04)
    box((-6.5, -7.3, .22), (.3, .22, .22), M('#d0b080', .5), rot=(0, 0, .25))
    cyl((14.3, 6.6, .75), .85, 1.5, M('#2f3a40', .35, .1), bev=.04); cyl((14.3, 6.6, 1.47), .68, .04, M('#201006', .2))
    torus((15.3, 6.6, .75), .45, .08, M('#2f3a40', .35, .1), rot=(1.5708, 0, 0))
    box((-14.0, 5.5, .06), (4.2, 3.0, .04), M('#e8e2cf', .9), rot=(0, 0, .12)); box((-14.3, 5.5, .1), (3.6, 2.5, .02), M('#d4cdb4', .9), rot=(0, 0, -.1))
    box((-13.9, 5.8, .14), (3.0, .06, .01), M('#6a655a', .9), rot=(0, 0, .12)); box((-14.0, 5.2, .14), (2.6, .06, .01), M('#6a655a', .9), rot=(0, 0, .12))
    box((12.5, -5.4, .08), (3.2, 2.2, .04), M('#e8e2cf', .9), rot=(0, 0, -.2))
    # ust lamba: sicak isik havuzu
    sun(2.6, (1, .86, .62), Vector((0.3, -0.25, -0.92)).normalized(), angle=.2)
    plight((-2, 3, 14), 12000, (1, .75, .45), 2.0)
    camera((0, 0, 30), ortho=36.0)
    render(os.path.join(OUT, "briefing_table.png"))

# ---- kare 1: gece hangar onu, ucaklar piste cikmaya hazirlaniyor
def scene_f1(samples):
    sc = init(samples, world=(.03, .05, .10), wstr=1.0)
    ppm = 14
    c = concrete(150, 100, ppm, 21, base=(.5, .5, .52))
    c.hazard((-60, -22), (60, -22), .7, period=2.4)
    for x in (-36, -12, 12, 36): c.seg((x, -22), (x, -50), .35, (.9, .7, .1), dash=(3, 2))
    c.seg((-75, 24), (75, 24), .35, (.9, .88, .8), .6)
    # isik havuzlari (kubbe lambalari) + ay isigi: pisti kararta, sicak havuzlar ekle
    L = np.full(c.a.shape[:2], .16, np.float32)
    lamps = [(-40, 6), (-12, 6), (16, 6), (44, 6), (-26, -26), (2, -26), (30, -26)]
    for (lx, ly) in lamps:
        L += 1.15 * np.exp(-(((c.X - lx) / 15) ** 2 + ((c.Y - ly) / 13) ** 2) * 1.4)
    c.a = c.a * L[..., None] * np.array([1.0, .9, .72], np.float32) * np.array([.9, 1, 1.12]) ** (1.5 - np.clip(L, 0, 1.5))[..., None]
    img = finish_canvas(c, 'apron')
    plane(img, (0, 0, 0), (150, 100), 'emit')
    # hangar binasi (ust): koyu govde, nervurlu cati, sicak isikli kapi
    wall = M('#1b2230', .8, .1); rib = M('#2a3447', .6, .2); door = EM('#ffb04a', 7)
    box((0, 40, 4), (150, 20, 8), wall)
    for x in range(-70, 71, 7): box((x, 40, 8.4), (.9, 20.5, .9), rib)
    for x in (-36, -2, 32): box((x, 29.6, 3.4), (24, .5, 6.4), door)
    for x in (-24, 10, 44): cyl((x, 29.9, 1.6), .5, .3, EM('#ff8a2a', 4))
    cyl((0, 0, 0), 0.01, 0.01, wall)
    sun(.35, (.55, .65, 1), Vector((.3, -.5, -.8)).normalized(), angle=.1)
    # ucaklar: iki sira, burunlari piste dogru (asagi? hayir: yukari = pist yonu)
    brt = .75; wm = (1.0, .92, .78)
    plan = [('p51', -36, 4, .12), ('spitfire', -12, 2, -.05), ('bf109', 16, 4, .08), ('zero', 44, 2, -.1),
            ('p51', -26, -24, .0), ('zero', 2, -26, .06), ('spitfire', 30, -24, -.08)]
    for nm, x, y, yaw in plan:
        aircraft(nm, x, y, 0.3, yaw=yaw, span=17, bright=brt, tint=wm, shadow_z=1.2)
    # yakit arabasi ve varil siralari (Filo: gri-kirmizi, Vantor degil)
    for (x, y, r) in [(-58, -12, .0), (60, -8, .0)]:
        box((x, y, 1.2), (3.2, 6.2, 2.0), M('#8a2d23', .6, .2), bev=.12); cyl((x, y - .5, 2.6), 1.2, 4.2, M('#6a1f19', .5, .3), rot=(math.pi / 2, 0, 0))
    for i in range(6): cyl((-62 + i * 1.5, -34, .6), .55, 1.2, M(['#c0392b', '#2b5fb0', '#d9a21b'][i % 3], .5, .5))
    # sicak lamba diskleri
    camera((0, -4, 92), tilt=.18, lens=30)
    render(os.path.join(OUT, "intro_1.png"))

# ---- kare 2: safak, pist; ucaklar kalkiyor
def scene_f2(samples):
    sc = init(samples, world=(.95, .62, .45), wstr=.9)
    ppm = 12
    c = Canvas(150, 150, ppm, (.42, .55, .24))
    gr = fbm(c.H, c.W, 31, ((8, .4), (30, .3), (140, .3))); c.a = c.a * (.7 + .6 * gr)[..., None] * np.array([1.0, .96, .82])
    rw = asphalt(30, 150, ppm, 33); c2 = rw
    # pist seridi tuval icine (25 m genislik) yaz
    c.rect(-13, -75, 13, 75, (.30, .30, .32), 1.0)
    pn = fbm(c.H, c.W, 34, ((50, .5), (300, .5))); inside = (np.abs(c.X) <= 13)
    c.a[inside] *= (.9 + .22 * pn[inside])[..., None]
    c.seg((0, -72), (0, 72), .6, (.92, .9, .84), dash=(9, 7))
    c.seg((-12, -72), (-12, 72), .35, (.92, .9, .84)); c.seg((12, -72), (12, 72), .35, (.92, .9, .84))
    for k in range(-5, 6):
        x = k * 2.0
        if k: c.seg((x, 58), (x, 66), 1.0, (.92, .9, .84))
    c.a *= np.array([1.05, 1.0, .88], np.float32)
    img = finish_canvas(c, 'runway')
    plane(img, (0, 0, 0), (150, 150), 'diffuse')
    # sicak tonlu alcak gunes, uzun golge: SUN_DIR yatay
    low = Vector((0.7, -0.5, -0.32)).normalized()
    sun(4.2, (1, .62, .35), low, angle=.03)
    # yan taraftaki isik direkleri
    for y in (-30, -10, 10, 30):
        for s in (-1, 1):
            cyl((s * 15, y, 1.5), .25, 3, M('#44484d', .5, .5)); sphere((s * 15, y, 3.2), .35, EM('#ffcf9a', 8))
    # ucaklar: onde ikisi havalaniyor, arkada pistte
    global SUN_DIR
    old = SUN_DIR; SUN_DIR = low
    try:
        aircraft('p51', -2.0, 28, 9, yaw=.0, pitch=.0, span=13.5, bright=1.12, tint=(1, .88, .72), shadow_z=9)
        aircraft('spitfire', 3.5, 5, 3.0, yaw=.0, span=13.5, bright=1.1, tint=(1, .88, .72), shadow_z=3)
        aircraft('zero', -3.5, -14, .8, yaw=.0, span=13.5, bright=1.1, tint=(1, .88, .72), shadow_z=.8)
        aircraft('bf109', 3.0, -34, .35, yaw=.0, span=13.5, bright=1.1, tint=(1, .88, .72), shadow_z=.35)
    finally:
        SUN_DIR = old
    camera((0, -38, 92), tilt=.5, lens=30)
    render(os.path.join(OUT, "intro_2.png"))

# ---- kare 3: kiyiya ucus (deniz + kiyi)
def _coast_tex():
    a = map_crop(1, 4900, 5500, 0, 560)
    a = sea_pad(a, 260, 7)
    a = np.rot90(a, 1)                        # sol (deniz) -> alt
    return tone(a, (1.0, .97, .92), 1.0)

def scene_f3(samples):
    sc = init(samples, world=(.55, .7, .85), wstr=1.0)
    a = _coast_tex(); H, W = a.shape[:2]       # W=600 H=820
    img = to_bpy(a, 'coast')
    wm = W / 2.0; hm = H / 2.0                  # 2 px/m
    plane(img, (0, 100, 0), (wm, hm), 'diffuse')
    sun(3.4, (1, .95, .88))
    ys = [(-5, -62, 'p51', 22, 0.00), (-30, -92, 'spitfire', 20, -.02), (24, -86, 'bf109', 20, .02), (-4, -126, 'zero', 18, 0.0)]
    for x, y, nm, z, yaw in [(0, -25, 'p51', 26, .0), (-26, -52, 'spitfire', 24, -.03), (26, -50, 'bf109', 24, .03), (-12, -80, 'zero', 22, 0), (14, -82, 'p51', 22, .0)]:
        aircraft(nm, x, y + 40, z, yaw=yaw, span=16, bright=1.0, shadow_z=z)
    camera((0, -62, 95), tilt=.66, lens=34)
    render(os.path.join(OUT, "intro_3.png"))

# ---- kare 4/5: Vantor konvoyu + kopru
def _bridge_ground(n=1):
    a = map_crop(1, 4100, 5100, 0, 960)      # 1000 x 960
    a = tone(a, (1, .98, .93))
    return a

def _bridge_scene(samples, broken, out, cam):
    sc = init(samples, world=(.6, .72, .88), wstr=.9)
    a = _bridge_ground(); H, W = a.shape[:2]
    img = to_bpy(a, 'ground')
    wm, hm = W / 2.0, H / 2.0                 # 300 x 260 m
    # nehir merkezi crop icinde ~x=230..250 (px), bu yuzden zemini ofsetle merkezle
    plane(img, (0, 0, 0), (wm, hm), 'diffuse')
    sun(3.4, (1, .95, .86))
    # yol seridi + kopru (nehir y ekseninde, kopru dogu-bati)
    road = M('#2a2b2d', .9); edge = M('#bdb7a6', .9)
    for xs0, xs1 in ((-70, -24), (24, 70)):
        box(((xs0 + xs1) / 2, 0, .06), (xs1 - xs0, 7.6, .12), road)
        box(((xs0 + xs1) / 2, 3.9, .08), (xs1 - xs0, .25, .12), edge); box(((xs0 + xs1) / 2, -3.9, .08), (xs1 - xs0, .25, .12), edge)
    pieces = vantor_bridge(L=44, Wd=9, z=3.0, broken=broken)
    # konvoy
    if not broken:
        spots = [(-58, -2.0, 'c'), (-47, -2.0, 't'), (-36, -2.0, 'c'), (-14, 2.0, 't'), (8, 2.0, 'c'), (32, 2.0, 'c'), (47, 2.0, 't'), (58, -2.0, 'c')]
        for x, y, k in spots:
            rz = -math.pi / 2 if y < 0 else math.pi / 2       # sagdan sola/soldan saga
            vantor_truck(x, y, rz, tank=(k == 't'), z0=3.45 if abs(x) < 22 else 0.05)
        vantor_tank(-66, 6.5, -math.pi / 2); vantor_tank(62, -6.5, math.pi / 2)
    else:
        for x, y, k, rz in [(-58, -2.0, 'c', -math.pi / 2), (-46, -2, 't', -math.pi / 2), (50, 2, 'c', math.pi / 2), (60, 2.2, 't', math.pi / 2)]:
            vantor_truck(x, y, rz, tank=(k == 't'))
        vantor_truck(-26, -1.0, -math.pi / 2 + .3, z0=0.3, tank=False)
    return sc

def scene_f4(samples):
    sc = _bridge_scene(samples, False, None, None)
    # ucaklar ve bombalar
    for x, y, nm, z in [(-4, -48, 'p51', 34), (-22, -74, 'spitfire', 31), (14, -72, 'bf109', 31)]:
        aircraft(nm, x, y, z, yaw=0.0, span=14, shadow_z=z)
    for bx_, by_, bz in [(-6.4, -37, 24), (-1.6, -37, 24)]:
        o = cyl((bx_, by_, bz), .28, 1.5, M('#3f4a2e', .5, .4), rot=(math.pi / 2, 0, 0)); box((bx_, by_ - .8, bz), (.6, .05, .5), M('#3f4a2e', .6, .3))
    camera((0, -52, 105), tilt=.5, lens=30)
    render(os.path.join(OUT, "intro_4.png"))

def scene_f5(samples):
    sc = _bridge_scene(samples, True, None, None)
    fireball((-1, 0, 3.5), 6)
    for (x, y) in [(-8, 4), (5, -5), (-18, 1), (14, 3)]:
        fireball((x, y, 2.0), 2.0, flash=False)
    smoke((-6, 4, 6), 22, 1.8, 36, drift=(-.9, .55), rise=.7, seed=2, dark=.14)
    smoke((8, -3, 6), 14, 1.6, 28, drift=(.6, .7), rise=.6, seed=7, dark=.14)
    for (x, y) in [(-26, -1), (60, 2.2), (-46, -2)]:
        fireball((x, y, 1.8), 2.0, flash=False); smoke((x, y, 2), 6, 1.8, 20, drift=(-.4, .5), seed=int(x) + 100)
    debris((-1, 0, 3), 30, 24, zmax=16)
    # ucaklar yukari-saga yatarak kacis
    for x, y, nm, z, yaw, roll in [(-30, 22, 'p51', 34, -.45, -.55), (8, 30, 'spitfire', 32, -.4, -.5), (-8, 8, 'bf109', 38, -.5, -.6)]:
        aircraft(nm, x, y, z, yaw=yaw, roll=roll, span=14, shadow_z=z)
    camera((-4, -42, 100), tilt=.45, lens=30)
    render(os.path.join(OUT, "intro_5.png"))

# ---- kare 6: baslik karti
def scene_f6(samples):
    sc = init(samples, world=(.12, .1, .14), wstr=.8)
    a = map_crop(3, 3200, 3800, 40, 640)
    a = tone(a, (.55, .5, .62), 1.2, vig=.0)
    H, W = a.shape[:2]
    img = to_bpy(a, 'sea')
    plane(img, (0, 0, 0), (W / 2.0, H / 2.0), 'diffuse')
    sun(2.2, (1, .62, .38), Vector((0.55, -0.15, -0.35)).normalized(), angle=.04)
    old = globals()['SUN_DIR']; globals()['SUN_DIR'] = Vector((0.55, -0.15, -0.35)).normalized()
    try:
        for x, y, nm, z, yaw in [(0, 14, 'p51', 28, 0), (-24, 5, 'spitfire', 27, 0), (24, 5, 'bf109', 27, 0), (-46, -1, 'zero', 26, 0), (46, -1, 'zero', 26, 0)]:
            aircraft(nm, x, y, z, yaw=yaw, span=14, bright=.85, tint=(1, .8, .7), shadow_z=z)
    finally:
        globals()['SUN_DIR'] = old
    # logo: kirmizi metal 3B metin + altin kenar cizgisi + kanatli halka
    fd = bpy.data.curves.new('t', 'FONT'); fd.body = "KIZIL KUŞAK"; fd.size = 15; fd.extrude = 1.6; fd.bevel_depth = .35; fd.bevel_resolution = 3
    fd.align_x = 'CENTER'; fd.align_y = 'CENTER'
    to = bpy.data.objects.new('title', fd); sc.collection.objects.link(to)
    to.location = (0, 34, 6)
    to.data.materials.append(M('#c4281c', .28, .8, emit='#7a0f08', es=.6))
    fd2 = bpy.data.curves.new('t2', 'FONT'); fd2.body = "KIZIL KUŞAK"; fd2.size = 15; fd2.extrude = .05; fd2.bevel_depth = .7; fd2.bevel_resolution = 2
    fd2.align_x = 'CENTER'; fd2.align_y = 'CENTER'
    to2 = bpy.data.objects.new('title_edge', fd2); sc.collection.objects.link(to2); to2.location = (0, 34, 4.6)
    to2.data.materials.append(M('#e8a830', .3, .9))
    # amblem: halka + iki kanat (ucuk)
    mg = M('#e8a830', .3, .9); mr = M('#c4281c', .3, .8)
    torus((0, 56, 6), 5.0, .7, mr, rot=(0, 0, 0))
    for s in (-1, 1):
        for k in range(3):
            box((s * (9 + k * 3.2), 56 - k * 1.2, 6), (7.0 - k * 1.2, 1.1, .7), mg, rot=(0, 0, s * (.18 + k * .06)), bev=.1)
    plight((0, 20, 70), 200000, (1, .7, .45), 8)
    plight((0, 60, 55), 90000, (1, .8, .6), 6)
    camera((0, 12, 120), tilt=.12, lens=30)
    render(os.path.join(OUT, "intro_6.png"))

SCENES = {'f1': scene_f1, 'f2': scene_f2, 'f3': scene_f3, 'f4': scene_f4, 'f5': scene_f5, 'f6': scene_f6,
          'hangar_bg': scene_hangar_bg, 'briefing_table': scene_table}

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    name = args[0] if args else 'f1'
    samples = int(args[1]) if len(args) > 1 else 28
    if len(args) > 2: OUT = args[2]
    os.makedirs(OUT, exist_ok=True)
    SCENES[name](samples)
