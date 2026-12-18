"""Skyirs: GEMILER (Mavi Bogaz bolumu) - devriye botu, korvet, firkateyn, muhrip, konteyner, petrol tanker gemisi, ikmal gemisi,
kiyi bataryasi iskelesi ve PATRON 'Vantor Dev Gemi' (ucak gemisi benzeri). Blender 4.x prosedurel 3B -> ustten hafif egik (17 derece,
ortografik) sprite. OZGUN tasarim (gercek siniflara benzer, bire bir degil, ulus isareti yok). Vantor kimligi: koyu grafit/gri mat boya,
turuncu-kirmizi serit, altigen amblem.

Kullanim:
  tools/blender/run_blender.sh tools/blender/ships.py [--out=DIR] [--fast] [--only-final] [isim ...]
Cikti (blender_out/ships): <ad>_ok|hasar|yikik.png (yikik = BATAN hal: yatik, suya gomulu, yangin, yag lekesi), <ad>_kopuk.png (seffaf
kopuk dalga/kic izi sprite'i; gemi sprite'inin ALTINA ayni capa noktasiyla cizilir), ships_manifest.json, sheet.jpg.
Gemi +Y (yukari) bakar (pruva yukari). Su cizgisi z=0: su altindaki govde 'holdout' ile kesilir (seffaf). px/birim: gemi basina
manifest'te (kucuk/orta gemiler 6.4, patron 4.8 -> oyunda olcek = 6.4/px_per_birim). Deterministik.
"""
import bpy, math, json, sys, os, zlib
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(globals().get("__file__", "/home/hermes/hermes-workspace/skyirs/tools/blender/ships.py")))
sys.path.insert(0, HERE)
import vehicles as VH            # world_objects yardimcilari + Vantor paleti (vehicles.py import'ta calismaz)

WO = VH.WO
for _n in ("mat", "bx", "cyl", "cylb", "sph", "surf", "prism", "frustum", "beam", "patch", "smoke", "flame", "scorch",
           "bent_metal", "rubble", "tri_hole", "T", "grp", "set_part", "glow_mat", "prism_xz", "prism_yz", "bxb"):
    globals()[_n] = getattr(WO, _n)
STATE, META = WO.STATE, WO.META
TILT = WO.TILT
COS = math.cos(math.radians(TILT))
OUT = "/home/hermes/hermes-workspace/skyirs/blender_out/ships"
SAMPLES = 24
STATES = ("ok", "hasar", "yikik")


def RNG():
    return WO.RNG


def SP():
    V = VH.VP()
    V.update(
        hull=mat("#353a3f", 0.85, 0.05, var=0.38), hull2=mat("#2a2e32", 0.85, 0.05, var=0.3),
        deck=mat("#5c636a", 0.92, 0.0, var=0.42, stripe=("#535a60", (1, 0, 0), 2.4, 0.5)),
        sup=mat("#6b727a", 0.8, 0.05, var=0.34), sup2=mat("#4d5359", 0.82, 0.05, var=0.3),
        mast=mat("#3c4146", 0.6, 0.4, var=0.2), helipad=mat("#3e4449", 0.9, var=0.35),
        white=mat("#c3c7c9", 0.7, var=0.3), safety=mat("#d9a521", 0.7, var=0.3),
        cg=[mat(c, 0.75, var=0.38) for c in ("#3a3f44", "#e4531c", "#6d7378", "#8a4a2c", "#a9adaf", "#4b5a63", "#c9681f", "#2e3236")])
    return V


# ======================= govde =======================
def outline(L, B, bf=0.26, ex=1.7, tr=0.8, sf=0.06, n=44):
    """Su cizgisi plani: +Y pruva. bf = pruva sivri bolum orani, ex = pruva ustu, tr = pupa genislik orani."""
    def w(t):
        if t < sf:
            return B / 2 * (tr + (1 - tr) * math.sin(t / sf * math.pi / 2))
        s0 = 1 - bf
        if t <= s0:
            return B / 2
        s = (t - s0) / bf
        return B / 2 * max(0.0, 1 - s ** ex) ** (1.0 / 1.0)
    ts = [i / n for i in range(n + 1)]
    ts = sorted(set(ts + [1 - bf + k * bf / 18 for k in range(19)] + [sf * k / 4 for k in range(5)]))
    R = [(w(t), -L / 2 + t * L) for t in ts]
    R[-1] = (0.15, R[-1][1])
    return [(x, y) for x, y in R] + [(-x, y) for x, y in reversed(R)]


def inset(pts, dx, dy=0.0):
    return [(p[0] - math.copysign(dx, p[0]) if abs(p[0]) > dx else 0.0, p[1]) for p in pts]


def hull(V, L, B, fb, bf=0.26, ex=1.7, tr=0.8, sf=0.06, deckcol=None, stripe=True, z0=-3.0, bul=0.5):
    pts = outline(L, B, bf, ex, tr, sf)
    prism(pts, z0, fb, V["hull"], bev=0.18)
    if stripe:                         # turuncu-kirmizi Vantor seridi (su cizgisinin ustu)
        sp = [(p[0] * 1.012 + math.copysign(0.05, p[0]), p[1]) for p in pts]
        prism(sp, 0.25, 0.25 + max(0.4, fb * 0.13), V["orange"], bev=0.04)
    prism(pts, fb - 0.05, fb + 0.4, V["hull2"], bev=0.08)          # parampet/korkuluk halkasi
    dk = inset(pts, bul)
    prism(dk, fb + 0.35, fb + 0.55, deckcol or V["deck"], bev=0.03)
    return pts, fb + 0.55


def deck_w(pts, y):
    """Verilen y'de guverte yarim genisligi (en yakin nokta)."""
    best = None
    for p in pts:
        if p[0] > 0 and (best is None or abs(p[1] - y) < abs(best[1] - y)):
            best = p
    return best[0] if best else 0.0


# ======================= donanim =======================
def gun(x, y, z, s, V, rz=0.0, twin=False, shield=True, col=None):
    col = col or V["sup"]
    cylb(x, y, z, 0.8 * s, 0.35 * s, V["dark"], seg=16)
    with grp(T(x, y, z + 0.35 * s, rz=rz)):
        bx((0, 0.15 * s, 0.38 * s), (1.5 * s, 1.9 * s, 0.76 * s), col, bev=0.25 * s)
        bx((0, 0.15 * s, 0.8 * s), (0.9 * s, 1.1 * s, 0.14 * s), V["light"], bev=0.02)
        for dx in ((-0.28 * s, 0.28 * s) if twin else (0.0,)):
            cyl((dx, 0.9 * s + 1.3 * s, 0.45 * s), 0.13 * s, 2.6 * s, "Y", V["steel"], seg=8)
            cyl((dx, 0.9 * s + 2.6 * s, 0.45 * s), 0.18 * s, 0.35 * s, "Y", V["dark"], seg=8)


def vls(x, y, z, nx, ny, c, V, col=None):
    w, l = nx * c, ny * c
    bx((x, y, z + 0.08), (w + 0.4, l + 0.4, 0.16), V["dark"], bev=0.03)
    for i in range(nx):
        for j in range(ny):
            bx((x - w / 2 + c * (i + 0.5), y - l / 2 + c * (j + 0.5), z + 0.19), (c * 0.78, c * 0.78, 0.08), col or V["steel"], bev=0.01, shadow=False)


def radar_mast(x, y, z, h, V, w=2.0):
    cylb(x, y, z, 0.28, h, V["mast"], seg=8, r2=0.18)
    bx((x, y, z + h * 0.62), (w, 0.28, 0.7), V["steel"], bev=0.04)
    bx((x, y, z + h * 0.8), (w * 0.7, 0.28, 0.55), V["steel"], bev=0.04)
    beam((x, y, z + h), (x, y, z + h + 1.6), 0.07, V["dark"], seg=4)


def dome(x, y, z, r, V):
    sph((x, y, z + r * 0.5), (r, r, r * 0.85), V["white"], seg=14)


def funnel(x, y, z, w, l, h, V, tw=0.7):
    frustum(x, y, z, w, l, w * tw, l * 0.9, h, V["sup2"], bev=0.18)
    bx((x, y, z + h + 0.05), (w * tw * 0.9, l * 0.82, 0.14), V["char"], bev=0.04)
    bx((x, y, z + h * 0.82), (w * 0.8, l * 0.92, 0.35), V["orange"], bev=0.03, shadow=False)


def rhib(x, y, z, V, s=1.0, rz=0.0):
    sph((x, y, z + 0.25 * s), (0.9 * s, 2.3 * s, 0.35 * s), V["dark"], seg=12, rot=(0, 0, rz))
    sph((x, y, z + 0.5 * s), (0.5 * s, 1.5 * s, 0.2 * s), V["light"], seg=10, rot=(0, 0, rz))


def helipad(x, y, z, r, V, big=True):
    cylb(x, y, z, r, 0.1, V["helipad"], seg=32)
    cylb(x, y, z + 0.1, r * 0.92, 0.04, V["orange"], seg=32)
    cylb(x, y, z + 0.14, r * 0.84, 0.04, V["helipad"], seg=32)
    bx((x - r * 0.28, y, z + 0.2), (r * 0.16, r * 0.8, 0.04), V["white"], bev=0.0, shadow=False)
    bx((x + r * 0.28, y, z + 0.2), (r * 0.16, r * 0.8, 0.04), V["white"], bev=0.0, shadow=False)
    bx((x, y, z + 0.2), (r * 0.6, r * 0.14, 0.04), V["white"], bev=0.0, shadow=False)


def pipes(x0, x1, y, z, V, r=0.3):
    beam((x0, y, z), (x1, y, z), r, V["steel"], seg=8)


def bollards(pts, zd, V, step, ymin, ymax):
    y = ymin
    while y < ymax:
        w = deck_w(pts, y) - 0.45
        for sx in (-1, 1):
            cylb(sx * w, y, zd, 0.22, 0.45, V["dark"], seg=6)
        y += step


def broken_apart(x, y, z, V):
    for k in range(3):
        bent_metal((x + RNG().uniform(-3, 3), y + RNG().uniform(-3, 3), z), 2.6, 3.0, V["steel"], rz=RNG().uniform(0, 6))


# ======================= efekt: batan gemi =======================
def sink_xform(L, B, fb, roll=14.0, pitch=3.5, drop=0.82):
    """Batan hal: yatik (roll, y ekseni etrafinda), pupa batik (pitch) ve suya gomulu (drop*freeboard)."""
    return T(0, 0, -(fb + 0.9) * drop, rx=pitch, ry=roll, pivot=(0, 0, 0))


def sink_fx(V, L, B, fb, zup, fires, big=1.0):
    """Su ustu: yag/kopuk lekeleri, yangin, duman, enkaz."""
    r = RNG()
    patch((0, 0, 0.03), max(L, B * 3) * 0.43, "#0d0b0a", 1.2)                     # yag lekesi
    patch((0, 0, 0.05), L * 0.30, "#cfd6d8", 0.9)                                   # kopuk/kopuren su
    for k in range(10):                                                              # enkaz
        x = r.uniform(-B * 0.85, B * 0.85)
        y = r.uniform(-L * 0.42, L * 0.42)
        bx((x, y, 0.2), (r.uniform(0.5, 1.8) * big, r.uniform(0.5, 1.8) * big, 0.25), r.choice([V["char"], V["rust"], V["body2"], V["orange"]]),
           rot=(0, 0, r.uniform(0, 6.3)), bev=0.03, shadow=False)
    for (fx, fy, fz, fh) in fires:
        flame((fx, fy, fz), fh, fh * 0.42)
    return


# ======================= GEMILER =======================
def ship_state_setup(st, L, B, fb, fires_hit):
    """Hasar ve batma icin ortak isleme: yikik'ta tum model donusturulur."""
    pass


def build_devriye(st, name):
    V = SP()
    L, B, fb = 30.0, 5.6, 1.6
    yk = st == "yikik"
    STATE["hit"] = (0, -4, 3)
    STATE["R"] = 8
    xf = sink_xform(L, B, fb, roll=16, pitch=3, drop=0.8) if yk else None
    with grp(xf or WO.IDM):
        pts, zd = hull(V, L, B, fb, bf=0.42, ex=1.5, tr=0.72, sf=0.1)
        # on top (30 mm)
        gun(0, L * 0.3, zd, 0.75, V)
        bx((0, L * 0.05, zd + 0.7), (B * 0.62, 5.4, 1.4), V["sup"], bev=0.3)         # kopru/pilot kabini
        bx((0, L * 0.05 + 1.6, zd + 1.25), (B * 0.54, 1.5, 0.12), V["glass"], bev=0.03, rot=(0.3, 0, 0))
        bx((0, L * 0.05, zd + 1.45), (B * 0.5, 4.2, 0.18), V["light"], bev=0.06)
        radar_mast(0, L * 0.02, zd + 1.5, 4.2, V, 1.8)
        VH.emblem(0, -L * 0.2, zd + 0.02, 1.4, V)
        bx((0, -L * 0.06, zd + 0.2), (B * 0.5, 1.7, 0.4), V["sup2"], bev=0.1)
        for sx in (-1, 1):
            cylb(sx * (B * 0.38), -L * 0.3, zd, 0.32, 0.7, V["dark"], seg=8)            # egzoz
            cyl((sx * B * 0.34, L * 0.17, zd + 0.7), 0.1, 1.2, "Y", V["steel"], seg=6)    # makineli
        rhib(0, -L * 0.40, zd + 0.1, V, 0.8)
        bx((0, -L / 2 + 0.3, zd + 0.1), (B * 0.5, 1.2, 0.4), V["dark"], bev=0.1)
    if yk:
        sink_fx(V, L, B, fb, zd, [(0, -2, 0.2, 2.4), (0.8, 4, 0.2, 1.6)], 0.7)
        smoke((0, -2, 1.5), n=5, h=10, r0=1.3, dark=0.1)
    if st == "hasar":
        patch((0, L * 0.05, zd + 1.6), 3.0, "#0c0a09", 1.8)
        tri_hole((0, -L * 0.17, zd + 0.03), 1.0)
        smoke((0, L * 0.03, zd + 1.8), n=6, h=10, r0=1.3)
        flame((0, -L * 0.2, zd + 0.1), 1.8, 0.8)


def build_korvet(st, name):
    V = SP()
    L, B, fb = 60.0, 9.2, 2.3
    yk = st == "yikik"
    STATE["hit"] = (0, -4, 4)
    STATE["R"] = 14
    xf = sink_xform(L, B, fb, roll=15, pitch=3.5, drop=0.8) if yk else None
    with grp(xf or WO.IDM):
        pts, zd = hull(V, L, B, fb, bf=0.34, ex=1.6, tr=0.78, sf=0.08)
        gun(0, L * 0.31, zd, 1.0, V)
        # gizli (stealth) kosegen govdeli ust yapi: tek kasa, yamuk kesit
        sp = [(-3.3, -12.0), (3.3, -12.0), (3.9, -4.0), (3.0, 12.0), (-3.0, 12.0), (-3.9, -4.0)]
        prism([(a, b + 1.0) for a, b in sp], zd, zd + 2.6, V["sup"], bev=0.35)
        prism(VH.poly_shrink([(a, b + 1.0) for a, b in sp], 0.84), zd + 2.6, zd + 3.4, V["sup2"], bev=0.25)
        bx((0, 11.2, zd + 3.4), (4.2, 2.4, 1.2), V["glass"], bev=0.2, rot=(0.3, 0, 0))        # kopru cami
        dome(0, 4.0, zd + 3.3, 1.5, V)
        radar_mast(0, 0.0, zd + 3.3, 5.5, V, 2.4)
        funnel(0, -6.5, zd + 3.3, 2.6, 3.0, 0.8, V)
        # fuze kovanlari (2 x 4)
        for sx in (-1, 1):
            for k in range(4):
                cyl((sx * 2.2, -10.0 + k * 1.8, zd + 0.6), 0.55, 1.6, "Y", V["steel"], seg=8, rot=(0.0, 0, 0))
        bx((0, -L * 0.33, zd + 0.3), (B * 0.45, 3.5, 0.6), V["sup2"], bev=0.1)
        helipad(0, -L * 0.37, zd + 0.02, 3.8, V)
        VH.emblem(0, L * 0.17, zd + 0.03, 2.2, V)
        for sx in (-1, 1):
            rhib(sx * 3.3, -L * 0.18, zd + 1.0, V, 0.9)
        bollards(pts, zd, V, 8.0, -L * 0.4, L * 0.38)
    if yk:
        sink_fx(V, L, B, fb, zd, [(0, -6, 0.3, 3.4), (1.5, 8, 0.3, 2.6), (-1, -16, 0.3, 2.0)], 0.9)
        smoke((0, -6, 2), n=8, h=17, r0=1.8, dark=0.1)
    if st == "hasar":
        for (x, y) in ((0, -8), (-1.5, 4)):
            patch((x, y, zd + 2.7), 3.6, "#0c0a09", 1.8)
        tri_hole((1.0, -4.0, zd + 3.4), 1.3)
        tri_hole((-1.5, -17, zd + 0.03), 1.4)
        smoke((0, -8, zd + 3.4), n=8, h=14, r0=1.8)
        flame((0, -8, zd + 3.0), 2.6, 1.1)
        flame((-1.5, -17, zd + 0.2), 1.8, 0.8)


def build_firkateyn(st, name):
    V = SP()
    L, B, fb = 75.0, 10.8, 2.7
    yk = st == "yikik"
    STATE["hit"] = (0, -4, 4)
    STATE["R"] = 16
    xf = sink_xform(L, B, fb, roll=14, pitch=3.5, drop=0.8) if yk else None
    with grp(xf or WO.IDM):
        pts, zd = hull(V, L, B, fb, bf=0.30, ex=1.65, tr=0.8, sf=0.07)
        gun(0, L * 0.33, zd, 1.1, V)
        vls(0, L * 0.21, zd, 4, 4, 0.9, V)                              # 16 hucre
        # on ust yapi (kopru) + ana mast
        prism([(-4.2, 3.0), (4.2, 3.0), (4.0, 9.5), (2.8, 11.6), (-2.8, 11.6), (-4.0, 9.5)], zd, zd + 3.4, V["sup"], bev=0.3)
        prism([(-3.4, 3.4), (3.4, 3.4), (3.1, 9.0), (2.2, 10.6), (-2.2, 10.6), (-3.1, 9.0)], zd + 3.4, zd + 4.3, V["sup2"], bev=0.2)
        bx((0, 10.6, zd + 4.0), (4.6, 0.3, 0.9), V["glass"], bev=0.03, rot=(0.25, 0, 0))
        cylb(0, 6.5, zd + 4.3, 0.9, 7.5, V["mast"], seg=10, r2=0.7)                       # ana mast
        bx((0, 6.5, zd + 9.6), (3.4, 0.35, 1.0), V["steel"], bev=0.05)
        dome(0, 6.5, zd + 11.7, 1.1, V)
        # hangar + iki baca
        prism([(-4.4, -22.0), (4.4, -22.0), (4.4, -4.5), (-4.4, -4.5)], zd, zd + 3.1, V["sup"], bev=0.3)
        for sx in (-1, 1):
            funnel(sx * 2.4, -4.0 + (sx > 0) * -2.0, zd + 3.1, 2.4, 3.8, 1.2, V)
        bx((0, -5.5, zd + 3.15), (6.5, 2.5, 0.3), V["sup2"], bev=0.1)
        radar_mast(0, -9.0, zd + 3.1, 5.0, V, 2.0)
        # CIWS / fuze kovani
        gun(0, -L * 0.33, zd, 0.8, V, rz=3.14, col=V["white"])
        for sx in (-1, 1):
            for k in range(4):
                cyl((sx * 3.4, -3.0 + k * 1.2, zd + 3.55), 0.35, 1.2, "Y", V["steel"], seg=8)
        helipad(0, -L * 0.38 + 0.8, zd + 0.02, 4.3, V)
        VH.emblem(0, L * 0.05, zd + 0.03, 2.6, V)
        for sx in (-1, 1):
            rhib(sx * 3.5, -17.0, zd + 3.2, V, 0.9)
        bollards(pts, zd, V, 8.5, -L * 0.4, L * 0.36)
    if yk:
        sink_fx(V, L, B, fb, zd, [(0, -8, 0.3, 3.6), (1.5, 10, 0.3, 2.8), (-1, -22, 0.3, 2.2)], 1.0)
        smoke((0, -8, 2), n=8, h=18, r0=2.0, dark=0.1)
    if st == "hasar":
        patch((0, -12, zd + 3.2), 4.2, "#0c0a09", 1.8)
        patch((0, 6, zd + 4.4), 3.0, "#0c0a09", 1.8)
        tri_hole((1.5, -14.0, zd + 3.15), 1.5)
        tri_hole((-1.5, -28, zd + 0.03), 1.4)
        smoke((0, -12, zd + 3.5), n=8, h=16, r0=2.0)
        flame((0, -12, zd + 3.1), 2.8, 1.2)
        flame((-1.5, -28, zd + 0.2), 2.0, 0.9)


def build_muhrip(st, name):
    V = SP()
    L, B, fb = 90.0, 12.6, 3.0
    yk = st == "yikik"
    STATE["hit"] = (0, -4, 4)
    STATE["R"] = 18
    xf = sink_xform(L, B, fb, roll=13, pitch=3.5, drop=0.8) if yk else None
    with grp(xf or WO.IDM):
        pts, zd = hull(V, L, B, fb, bf=0.30, ex=1.7, tr=0.78, sf=0.06)
        gun(0, L * 0.33, zd, 1.3, V)
        vls(0, L * 0.215, zd, 3, 8, 0.85, V)                           # on VLS (24)
        # yuksek, egimli plakali ust yapi + piramit mast
        prism([(-5.4, 4.0), (5.4, 4.0), (4.6, 17.0), (-4.6, 17.0)], zd, zd + 4.4, V["sup"], bev=0.35)
        prism([(-4.3, 5.2), (4.3, 5.2), (3.6, 15.0), (-3.6, 15.0)], zd + 4.4, zd + 6.2, V["sup2"], bev=0.28)
        bx((0, 15.0, zd + 5.5), (6.6, 0.3, 1.0), V["glass"], bev=0.03, rot=(0.25, 0, 0))
        for k, y in enumerate((9.0, 12.0)):
            bx((0, y, zd + 7.0), (3.6 - k * 0.8, 2.2, 0.8), V["white"], bev=0.1)
        cylb(0, 4.0, zd + 6.2, 0.75, 7.5, V["mast"], seg=10, r2=0.5)
        bx((0, 4.0, zd + 11.5), (4.0, 0.35, 1.2), V["steel"], bev=0.05)
        for sx in (-1, 1):                                                              # radar plakalari (4 yuz)
            bx((sx * 4.7, 10.5, zd + 3.5), (0.3, 4.0, 3.6), V["dark"], bev=0.06, shadow=False)
            bx((sx * 4.2, 6.0, zd + 3.5), (0.3, 3.0, 3.2), V["white"], bev=0.04, shadow=False)
        # orta: iki baca arasinda hangar
        for k, y in enumerate((-2.0, -9.0)):
            funnel(0, y, zd, 4.0, 4.5, 3.2, V)
        bx((0, -5.5, zd + 0.8), (3.0, 3.5, 1.6), V["sup2"], bev=0.2)
        prism([(-4.3, -27.0), (4.3, -27.0), (4.3, -15.0), (-4.3, -15.0)], zd, zd + 2.8, V["sup"], bev=0.3)       # hangar
        # arka VLS + Phalanx + helipad
        vls(0, -L * 0.285 + 3.5, zd, 3, 6, 0.85, V)
        gun(0, -L * 0.2 + 2.0, zd + 2.8, 0.8, V, rz=3.14, col=V["white"])
        helipad(0, -L * 0.44 + 3.2, zd + 0.02, 4.6, V)
        VH.emblem(0, L * 0.06, zd + 0.03, 2.8, V)
        for sx in (-1, 1):
            rhib(sx * 4.2, -8.0, zd + 0.3, V, 1.0)
            for k in range(4):
                cyl((sx * 5.3, -20.0 + k * 1.2, zd + 0.8), 0.32, 1.1, "Y", V["steel"], seg=8)
        bollards(pts, zd, V, 8.5, -L * 0.42, L * 0.38)
    if yk:
        sink_fx(V, L, B, fb, zd, [(0, -6, 0.3, 4.0), (2, 12, 0.3, 3.0), (-1, -26, 0.3, 2.4)], 1.1)
        smoke((0, -6, 2), n=9, h=20, r0=2.2, dark=0.1)
    if st == "hasar":
        patch((0, 8, zd + 6.3), 4.2, "#0c0a09", 1.8)
        patch((0, -9, zd + 3.3), 4.4, "#0c0a09", 1.8)
        tri_hole((1.5, -3.0, zd + 3.25), 1.5)
        tri_hole((-1.5, -34, zd + 0.03), 1.6)
        smoke((0, -9, zd + 3.6), n=9, h=18, r0=2.2)
        flame((0, -9, zd + 3.3), 3.0, 1.3)
        flame((1.5, 8, zd + 6.3), 2.2, 1.0)
        flame((-1.5, -34, zd + 0.2), 2.2, 1.0)


def container_stack(x, y, z, nz, V, col, w=2.1, l=5.6):
    for k in range(nz):
        bx((x, y, z + k * 1.05 + 0.5), (w, l, 1.0), col, bev=0.06)
        bx((x, y, z + k * 1.05 + 1.02), (w * 0.9, l * 0.96, 0.05), V["dark"], bev=0.01, shadow=False)


def build_konteyner(st, name):
    V = SP()
    L, B, fb = 95.0, 14.6, 3.4
    yk = st == "yikik"
    STATE["hit"] = (0, 4, 4)
    STATE["R"] = 18
    xf = sink_xform(L, B, fb, roll=12, pitch=-2.5, drop=0.75) if yk else None
    r = RNG()
    with grp(xf or WO.IDM):
        pts, zd = hull(V, L, B, fb, bf=0.16, ex=2.0, tr=0.84, sf=0.05)
        # pruva baca/forecastle
        bx((0, L * 0.4, zd + 0.3), (B * 0.5, 4.0, 0.6), V["sup2"], bev=0.1)
        for sx in (-1, 1):
            cylb(sx * 2.0, L * 0.38, zd + 0.6, 0.8, 0.5, V["dark"], seg=10)
        # konteyner bayleri: 6 sira (3+3 arada kapak), 10 bay, ust uste 1..3
        ys = [L * 0.30 - i * 6.0 for i in range(9)]
        for i, y in enumerate(ys):
            if y < -L * 0.10:
                continue
            for j, x in enumerate((-5.4, -3.2, -1.0, 1.2, 3.4, 5.6)):
                if abs(x) + 1.0 > deck_w(pts, y) - 0.3:
                    continue
                nz = 1 + (i + j * 2 + int(r.random() * 3)) % 3
                col = V["cg"][(i * 3 + j * 5 + int(r.random() * 8)) % 8]
                container_stack(x, y, zd, nz, V, col)
        # arka konaklama blogu (kopru ve baca) ~ %78
        prism([(-5.6, -37.0), (5.6, -37.0), (5.6, -29.0), (-5.6, -29.0)], zd, zd + 7.8, V["white"], bev=0.3)
        prism([(-5.6, -34.0), (5.6, -34.0), (5.6, -30.0), (-5.6, -30.0)], zd + 7.8, zd + 9.6, V["sup"], bev=0.25)
        bx((0, -29.2, zd + 8.9), (10.0, 0.3, 0.8), V["glass"], bev=0.03, rot=(0.2, 0, 0))
        bx((0, -38.0, zd + 0.7), (B * 0.5, 2.0, 1.4), V["sup2"], bev=0.1)
        funnel(0, -35.0, zd + 9.6, 3.4, 4.0, 2.4, V)
        radar_mast(2.5, -32.0, zd + 9.6, 5.0, V, 2.0)
        VH.emblem(0, -33.0, zd + 12.1 + 0.01, 1.4, V)
        for sx in (-1, 1):
            bx((sx * 6.5, -10.0, zd + 2.1), (0.7, 7.0, 0.22), V["safety"], bev=0.02, shadow=False)      # kapak sarisi
        # gantri vincleri 2
        for y in (26.0, 13.0):
            cylb(0, y, zd, 0.25, 0.1, V["dark"], seg=6)
    if yk:
        sink_fx(V, L, B, fb, zd, [(0, 3, 0.3, 3.4), (1.5, 20, 0.3, 2.8)], 1.3)
        for k in range(14):                       # yuzen konteynerler
            bx((r.uniform(-B * 1.1, B * 1.1), r.uniform(-L * 0.45, L * 0.45), 0.5), (2.1, 5.6, 1.0), V["cg"][k % 8],
               rot=(r.uniform(-0.2, 0.2), r.uniform(-0.2, 0.2), r.uniform(0, 6)), bev=0.05)
        smoke((0, 3, 2), n=8, h=18, r0=2.0, dark=0.1)
    if st == "hasar":
        for (x, y) in ((1.0, 6), (-2.2, -8)):
            patch((x, y, zd + 3.2), 5.0, "#0c0a09", 1.8)
        for (x, y) in ((-2.2, -10), (1.2, 8)):
            flame((x, y, zd + 3.3), 3.0, 1.3)
        smoke((-2.2, -9, zd + 3.5), n=8, h=17, r0=2.0)
        smoke((1.0, 8, zd + 3.5), n=6, h=12, r0=1.6)
        tri_hole((0, -26.0, zd + 8.0), 1.4)


def build_tanker_gemi(st, name):
    V = SP()
    L, B, fb = 110.0, 17.0, 3.2
    yk = st == "yikik"
    STATE["hit"] = (0, 0, 4)
    STATE["R"] = 22
    xf = sink_xform(L, B, fb, roll=10, pitch=-2.0, drop=0.72) if yk else None
    r = RNG()
    tank = mat("#6a2f1b", 0.8, var=0.4)
    with grp(xf or WO.IDM):
        pts, zd = hull(V, L, B, fb, bf=0.13, ex=2.2, tr=0.86, sf=0.04, deckcol=mat("#4f565c", 0.9, var=0.45, stripe=("#454b51", (1, 0, 0), 2.8, 0.5)))
        # tank kapaklari: iki sira, 7 bolum; orta boru hatti (manifold), korkuluk
        for k in range(8):
            y = L * 0.34 - k * 9.0
            for sx in (-1, 1):
                cyl((sx * 4.6, y, zd + 0.1), 1.7, 0.2, "Z", V["steel"], seg=16)
                cyl((sx * 4.6, y, zd + 0.3), 0.9, 0.2, "Z", V["dark"], seg=14)
            bx((0, y, zd + 0.14), (B * 0.82, 0.25, 0.14), V["dark"], bev=0.02, shadow=False)     # bolum cizgisi
            bx((0, y - 4.5, zd + 0.9), (0.4, 0.4, 1.4), V["steel"], bev=0.02)
            for sx in (-1, 1):
                beam((sx * 2.6, y, zd + 0.7), (sx * 6.8, y, zd + 0.7), 0.2, V["rust"], seg=6)
        beam((0, L * 0.40, zd + 1.0), (0, -L * 0.18, zd + 1.0), 0.45, V["steel"], seg=10)           # ana boru
        beam((1.2, L * 0.40, zd + 1.0), (1.2, -L * 0.18, zd + 1.0), 0.3, V["orange"], seg=8)
        bx((0, L * 0.4, zd + 0.25), (0.9, L * 0.58 + 0.2, 0.3), V["light"], bev=0.02, shadow=False)   # gecit
        bx((0, 0, zd + 0.95), (2.0, 0.5, 0.5), V["dark"], bev=0.02)
        for y in (-10, 10, 28):
            bx((0, y, zd + 1.5), (0.35, 0.35, 1.2), V["steel"], bev=0.02)
        # pruva: capa/vinc/forecastle
        bx((0, L * 0.43, zd + 0.5), (B * 0.5, 3.0, 1.0), V["sup2"], bev=0.1)
        cylb(0, L * 0.45, zd + 1.0, 0.9, 0.6, V["dark"], seg=12)
        # kopru/yasam blogu en arkada: ~ %80
        bx((0, -39.0, zd + 3.4), (B * 0.62, 12.0, 6.8), V["white"], bev=0.3)
        bx((0, -39.0, zd + 7.4), (B * 0.58, 9.0, 1.6), V["sup"], bev=0.2)
        bx((0, -34.2, zd + 7.6), (B * 0.55, 0.3, 0.9), V["glass"], bev=0.03, rot=(0.25, 0, 0))
        for sx in (-1, 1):                                                         # kopru kanatlari
            bx((sx * (B * 0.5 + 0.6), -35.0, zd + 8.2), (1.4, 3.0, 0.2), V["sup2"], bev=0.04)
        funnel(0, -42.0, zd + 8.2, 3.6, 5.0, 2.8, V)
        radar_mast(0, -36.0, zd + 8.2, 5.5, V, 2.2)
        VH.emblem(0, -39.0, zd + 8.62, 1.6, V)
        # yan kornalar, kisa vinc, filika
        bx((0, -22.0, zd + 1.8), (0.5, 8.0, 0.3), V["dark"], bev=0.03)
        cylb(0, -21.0, zd, 0.3, 4.0, V["safety"], seg=8)
        beam((0, -21.0, zd + 4.0), (6.0, -22.0, zd + 3.0), 0.15, V["safety"], seg=5)
        for sx in (-1, 1):
            sph((sx * 5.6, -34.0, zd + 1.0), (1.0, 2.6, 0.7), V["orange"], seg=10)     # filika
        # turuncu kuşak: tank blogu seridi
        for yy in (L * 0.08,):
            bx((0, yy, zd + 0.12), (B * 0.9, 0.5, 0.05), V["orange"], bev=0.0, shadow=False)
        bollards(pts, zd, V, 9.0, -L * 0.43, L * 0.40)
    if yk:
        sink_fx(V, L, B, fb, zd, [(0, 10, 0.3, 4.2), (2, -4, 0.3, 3.4), (-2, 28, 0.3, 3.0), (0, -20, 0.3, 3.0)], 1.5)
        patch((0, 0, 0.04), 55, "#080706", 1.0)            # buyuk yanan petrol lekesi
        smoke((0, 8, 2), n=10, h=24, r0=2.6, dark=0.1)
    if st == "hasar":
        for y in (22, 6, -10):
            tri_hole((1.5, y, zd + 0.4), 2.0)
            patch((1.0, y, zd + 0.45), 5.5, "#0c0a09", 2.0)
        for y in (22, 6):
            flame((1.5, y, zd + 0.5), 3.8, 1.8)
        smoke((1.5, 14, zd + 1), n=10, h=22, r0=2.4, dark=0.1)
        flame((0, -30, zd + 3.0), 2.0, 1.0)


def build_ikmal(st, name):
    V = SP()
    L, B, fb = 100.0, 14.6, 3.6
    yk = st == "yikik"
    STATE["hit"] = (0, 0, 4)
    STATE["R"] = 20
    xf = sink_xform(L, B, fb, roll=12, pitch=-2.5, drop=0.75) if yk else None
    r = RNG()
    with grp(xf or WO.IDM):
        pts, zd = hull(V, L, B, fb, bf=0.22, ex=1.8, tr=0.85, sf=0.05)
        # on: kopru blogu (%70)
        prism([(-5.2, 18.0), (5.2, 18.0), (5.2, 30.0), (-5.2, 30.0)], zd, zd + 5.0, V["sup"], bev=0.3)
        prism([(-4.6, 19.0), (4.6, 19.0), (4.4, 29.0), (-4.4, 29.0)], zd + 5.0, zd + 6.6, V["sup2"], bev=0.25)
        bx((0, 29.1, zd + 5.8), (9.0, 0.3, 0.8), V["glass"], bev=0.03, rot=(0.2, 0, 0))
        radar_mast(0, 22.0, zd + 6.6, 6.0, V, 2.4)
        funnel(0, 14.0, zd, 4.0, 5.5, 5.0, V)
        gun(0, 40.0, zd, 0.9, V, col=V["white"])
        # orta: ikmal istasyonlari: 3 jambon (kingpost) + bomlar yana + hortumlar
        for k, y in enumerate((4.0, -9.0, -22.0)):
            cylb(0, y, zd, 0.65, 6.0, V["mast"], seg=10, r2=0.45)
            for sx in (-1, 1):
                beam((0, y, zd + 5.6), (sx * (B / 2 + 3.0), y + 0.5, zd + 3.8), 0.18, V["safety"], seg=6)
                beam((sx * (B / 2 + 3.0), y + 0.5, zd + 3.8), (sx * (B / 2 + 3.0), y + 0.5, zd + 1.2), 0.05, V["dark"], seg=4)
                for q in range(6):                                     # hortum
                    t = (q + 0.5) / 6
                    sph((sx * (B / 2 * t + 1), y + 0.5 - 1.5 * t, zd + 0.5 + 0.1), 0.35, V["dark"], seg=6)
            bx((0, y, zd + 0.2), (B * 0.4, 3.0, 0.4), V["sup2"], bev=0.1)
        for sx in (-1, 1):
            beam((sx * 3.2, 38, zd + 0.6), (sx * 3.2, -34, zd + 0.6), 0.3, V["steel"], seg=8)     # yakit boru hatti
        # konteyner/palet yuk sahasi
        for i in range(3):
            for j in (-1, 1):
                container_stack(j * 3.2, -3.0 - i * 6 - 4, zd, 1 + (i + (j > 0)) % 2, V, V["cg"][(i * 2 + (j > 0) * 3) % 8], w=2.1, l=5.6) if False else None
        # arka: ucus pisti ve hangar
        prism([(-4.8, -37.0), (4.8, -37.0), (4.8, -31.0), (-4.8, -31.0)], zd, zd + 3.2, V["sup"], bev=0.3)         # hangar
        helipad(0, -43.5, zd + 0.02, 4.8, V)
        bx((0, -29.4, zd + 3.3), (6.0, 0.4, 0.5), V["orange"], bev=0.02, shadow=False)
        for sx in (-1, 1):
            cylb(sx * 4.8, -38.0, zd, 0.3, 4.0, V["safety"], seg=8)
            beam((sx * 4.8, -38.0, zd + 4.0), (sx * 7.2, -38.0, zd + 2.4), 0.14, V["safety"], seg=5)
        VH.emblem(0, 8.0, zd + 0.04, 2.6, V)
        for sx in (-1, 1):
            rhib(sx * 5.4, 12.0, zd + 0.5, V, 0.9)
        bollards(pts, zd, V, 9.0, -L * 0.42, L * 0.38)
    if yk:
        sink_fx(V, L, B, fb, zd, [(0, 4, 0.3, 3.6), (2, -22, 0.3, 3.0)], 1.3)
        smoke((0, 4, 2), n=9, h=20, r0=2.2, dark=0.1)
    if st == "hasar":
        for (x, y, z) in ((0, 14, zd + 5.2), (1, -10, zd + 1.2)):
            patch((x, y, z), 4.8, "#0c0a09", 1.8)
        tri_hole((1.5, -22, zd + 0.4), 1.8)
        smoke((0, 14, zd + 5.5), n=9, h=18, r0=2.1)
        flame((0, 14, zd + 5.2), 3.0, 1.3)
        flame((1, -10, zd + 1.3), 2.6, 1.2)


def build_iskele(st, name):
    """Kiyi bataryasi iskelesi: beton iskele (pruva = denize dogru +Y), uc kisimda cift namlulu 2 kazamat topu, bunker, radar, vinc."""
    V = SP()
    yk = st == "yikik"
    STATE["hit"] = (0, 6, 4)
    STATE["R"] = 14
    conc = mat("#8b8d8a", 0.92, var=0.45, scorch=True)
    conc2 = mat("#6f716f", 0.92, var=0.45)
    plat = [(-7.0, -25.0), (7.0, -25.0), (7.0, 10.0), (14.0, 12.0), (14.0, 26.0), (-14.0, 26.0), (-14.0, 12.0), (-7.0, 10.0)]
    prism(plat, -3.0, 1.4, conc2, bev=0.18)
    prism(VH.poly_shrink(plat, 0.97), 1.35, 1.7, conc, bev=0.05)
    r = RNG()
    # usta kisim: sedye, kazamat, bunker
    for sx in (-1, 1):
        for k in range(8):
            y = -22.0 + k * 4.0
            cylb(sx * 6.5, y, 1.7, 0.3, 0.5, V["dark"], seg=6)
        beam((sx * 6.7, -24.0, 2.6), (sx * 6.7, 9.0, 2.6), 0.1, V["steel"], seg=4)
    # sivri kazamat siperlikleri iki top
    st_gun = [(-8.5, 19.0), (8.5, 19.0)]
    for (gx, gy) in st_gun:
        prism([(gx - 3.8, gy - 4.0), (gx + 3.8, gy - 4.0), (gx + 3.8, gy + 3.0), (gx, gy + 5.0), (gx - 3.8, gy + 3.0)], 1.7, 3.3, V["body"], bev=0.25) if not yk else None
    bx((0, 2.0, 3.6), (8.0, 11.0, 3.8), V["body2"], bev=0.3) if not yk else None            # bunker
    if not yk:
        bx((0, 8.2, 4.4), (6.0, 0.9, 0.55), V["dark"], bev=0.05)
        for (gx, gy) in st_gun:
            cylb(gx, gy, 3.3, 2.1, 0.5, V["dark"], seg=20)
            bx((gx, gy, 4.3), (3.4, 3.8, 1.2), V["body"], bev=0.35)
            for dx in (-0.6, 0.6):
                cyl((gx + dx, gy + 6.0, 4.6), 0.27, 6.4, "Y", V["steel"], seg=10)
                cyl((gx + dx, gy + 9.1, 4.6), 0.38, 0.7, "Y", V["dark"], seg=10)
        radar_mast(0, -8.0, 5.5, 5.0, V, 2.6)
        dome(0, 2.0, 5.5, 1.8, V)
        VH.emblem(0, -14.0, 1.75, 3.2, V)
        # vinc + depo kutulari + gozetleme
        cylb(4.0, -20.0, 1.7, 0.5, 6.0, V["safety"], seg=8)
        beam((4.0, -20.0, 7.7), (4.0, -10.0, 4.4), 0.18, V["safety"], seg=6)
        for k in range(3):
            bx((-4.0, -22.0 + k * 3.0, 2.5), (2.0, 2.4, 1.6), V["cg"][k], bev=0.06)
        sph((0, -26.0, 1.9), (1.0, 2.6, 0.4), V["orange"], seg=8) if False else None
        rhib(10.5, -3.0, 1.0, V, 1.1)
    else:
        rubble((0, 8), 12, 28, 14, 0.8, 2.0, [V["char"], V["body2"], conc, V["rust"]])
        for (gx, gy) in st_gun:
            if gx > 0:
                with grp(T(gx, gy, 0.3, rx=12, ry=-18, rz=25)):
                    bx((0, 0, 1.2), (3.6, 4.0, 1.6), V["body"], bev=0.35)
                    cyl((0.5, 5.5, 1.5), 0.27, 6.4, "Y", V["steel"], seg=10)
            else:
                prism([(gx - 3.8, gy - 4.0), (gx + 3.8, gy - 4.0), (gx + 3.8, gy + 1.0), (gx - 3.8, gy + 1.0)], 1.7, 2.2, conc2, bev=0.2)
        flame((0, 4, 2.0), 4.5, 2.0)
        flame((9, 20, 2.0), 3.5, 1.5)
        smoke((0, 6, 2.5), n=9, h=18, r0=2.2, dark=0.1)
        patch((0, 4, 1.75), 12.0, "#0e0b09", 1.6)
    if st == "hasar":
        tri_hole((3.0, 2.0, 5.5), 1.8)
        patch((0, 4.0, 5.5), 4.5, "#0c0a09", 1.8)
        patch((8.5, 19.0, 4.9), 3.5, "#0c0a09", 1.8)
        smoke((0, 4, 6), n=9, h=16, r0=2.0)
        flame((8.5, 19, 5.0), 2.4, 1.1)
        flame((0, 3.0, 5.6), 2.2, 1.0)


# ======================= PATRON: Vantor Dev Gemi =======================
def build_patron(st, name):
    """Ucak gemisi benzeri patron: genis (egik pistli) guverte, sag tarafta kule, 4 agir taret, SAM/CIWS kovanlari, buyuk altigen amblem."""
    V = SP()
    L, B, fb = 210.0, 36.0, 7.0
    yk = st == "yikik"
    STATE["hit"] = (6, -10, 10)
    STATE["R"] = 40
    xf = sink_xform(L, B + 14, fb, roll=9, pitch=-2.0, drop=0.7) if yk else None
    r = RNG()
    deckm = mat("#4a5158", 0.92, var=0.45, stripe=("#434a50", (1, 0, 0), 3.0, 0.5))
    with grp(xf or WO.IDM):
        pts, zd0 = hull(V, L, B, fb, bf=0.30, ex=1.7, tr=0.86, sf=0.05, deckcol=deckm, bul=0.8)
        # ucus guvertesi: yuksek, asimetrik cok kose (kenarlardan tasan sponson)
        fd = [(-12.0, -104.0), (17.5, -104.0), (23.0, -62.0), (23.0, 8.0), (16.0, 52.0), (7.0, 96.0), (0.0, 105.0), (-7.0, 96.0), (-16.0, 52.0), (-19.0, 8.0), (-19.0, -62.0)]
        zf = zd0 + 3.8
        prism(fd, zd0 + 0.4, zf, V["hull2"], bev=0.3)
        prism(VH.poly_shrink(fd, 0.985), zf, zf + 0.3, deckm, bev=0.04)
        zt = zf + 0.3
        # pist isaretleri
        def line(p0, p1, w, col, z=0.04):
            a, b = Vector(p0), Vector(p1)
            d = b - a
            ln = d.length
            ang = math.atan2(d.y, d.x) - math.pi / 2
            bx(((a.x + b.x) / 2, (a.y + b.y) / 2, zt + z), (w, ln, 0.05), col, rot=(0, 0, ang), bev=0.0, shadow=False)
        line((-2.0, -98.0), (-2.0, 96.0), 0.7, V["orange"])                                      # merkez hat
        line((-17.0, -90.0), (6.0, -90.0), 0.5, V["white"])
        for k in range(10):
            line((20.5, -60.0 + k * 6.8), (20.5, -57.0 + k * 6.8), 0.5, V["white"])               # dis kenar bolumu
        ang = math.radians(9.0)
        # acili inis pisti: soldan sag arkaya
        a0, a1 = (-12.0, -100.0), (6.0, 26.0)
        line((-14.5, -98.0), (4.5, 30.0), 0.55, V["orange"])
        line((-8.8, -98.0), (10.7, 34.0), 0.55, V["white"], 0.045)
        for k in range(4):                                                                     # arrester telleri
            y = -70.0 + k * 5.2
            bx((-9.5 + (y + 100) * 0.145, y, zt + 0.06), (11.0, 0.22, 0.05), V["dark"], rot=(0, 0, 0.0), bev=0.0, shadow=False)
        # pruva: iki firlatma pisti (kayis/ski + kızak izi)
        for xx in (-4.0, 5.0):
            bx((xx, 66.0, zt + 0.04), (0.6, 60.0, 0.05), V["dark"], bev=0.0, shadow=False)
            bx((xx, 36.0, zt + 0.06), (0.9, 6.0, 0.06), V["safety"], bev=0.0, shadow=False)
        line((-6.0, 98.0), (7.0, 98.0), 0.7, V["orange"])
        # asansor 3: turuncu cerceveli
        for (ex, ey) in ((18.0, 14.0), (-10.0, 18.0), (18.0, -45.0)):
            bx((ex, ey, zt + 0.05), (11.0, 15.5, 0.1), V["dark"], bev=0.02)
            bx((ex, ey, zt + 0.08), (9.8, 14.2, 0.1), V["helipad"], bev=0.02)
            for sx in (-1, 1):
                bx((ex + sx * 5.5, ey, zt + 0.1), (0.5, 16.0, 0.08), V["orange"], bev=0.0, shadow=False)
            for sy in (-1, 1):
                bx((ex, ey + sy * 7.7, zt + 0.1), (11.5, 0.5, 0.08), V["orange"], bev=0.0, shadow=False)
        # kule (sag): koyu gri kule, radar kubbeleri, mast, baca
        ix = 17.5
        prism([(ix - 5.0, -12.0), (ix + 4.5, -12.0), (ix + 5.0, 18.0), (ix - 5.0, 18.0)], zt, zt + 8.0, V["sup"], bev=0.5)
        prism([(ix - 4.4, -9.0), (ix + 4.0, -9.0), (ix + 4.0, 14.0), (ix - 4.4, 14.0)], zt + 8.0, zt + 12.0, V["sup2"], bev=0.4)
        prism([(ix - 3.6, -3.0), (ix + 3.2, -3.0), (ix + 3.2, 10.0), (ix - 3.6, 10.0)], zt + 12.0, zt + 14.0, V["sup"], bev=0.3)
        bx((ix - 0.2, 14.1, zt + 10.0), (8.2, 0.4, 1.4), V["glass"], bev=0.04, rot=(0.2, 0, 0))
        cylb(ix, 4.0, zt + 14.0, 0.9, 11.0, V["mast"], seg=12, r2=0.5)
        bx((ix, 4.0, zt + 21.0), (7.0, 0.5, 1.4), V["steel"], bev=0.05)
        dome(ix + 0.5, -6.0, zt + 12.0, 2.4, V)
        dome(ix - 1.0, 12.0, zt + 14.0, 1.8, V)
        funnel(ix + 0.0, -16.0, zt, 6.0, 8.0, 6.0, V) if False else None
        for sx in (-1, 1):
            bx((ix + sx * 4.8, 4.0, zt + 7.0), (0.5, 9.0, 3.0), V["dark"], bev=0.05, shadow=False)
        VH.emblem(ix, -1.0, zt + 14.05, 2.8, V)
        funnel(ix + 1.0, -22.0, zt, 6.0, 9.0, 5.0, V)
        # agir taretler: 2 pruva sponsonda (on-kuvet), 2 pupa
        for (gx, gy, rz) in ((-17.5, 60.0, 0.3), (-15.0, -78.0, 3.3), (21.5, 72.0, -0.3), (22.0, -82.0, 3.0)):
            bx((gx, gy, zt - 0.05), (7.0, 7.0, 0.5), V["hull2"], bev=0.1)
            gun(gx, gy, zt + 0.1, 2.4, V, rz=rz, twin=True)
        # CIWS + SAM kovanlari + kucuk toplar kenarlarda
        for (gx, gy) in ((-17.5, 20.0), (-18.0, -30.0), (22.0, 36.0), (22.0, -30.0), (-17.0, 96.0)):
            gun(gx, gy, zt + 0.1, 0.9, V, col=V["white"])
        vls(-14.0, 45.0, zt, 2, 6, 1.1, V)
        vls(18.0, 52.0, zt, 2, 4, 1.1, V)
        for k in range(6):                       # yaya/arac/kutu guverte ekipmani
            bx((-15.0 + k * 2.2, -62.0 + (k % 2) * 1.2, zt + 0.5), (1.8, 2.8, 1.0), V["dark"], bev=0.08)
        for k in range(4):                       # park etmis insansiz hava araclari (siluet)
            x = -12.0 + k * 4.0
            bx((x, -80.0, zt + 0.3), (0.5, 4.2, 0.35), V["light"], bev=0.04)
            bx((x, -80.4, zt + 0.35), (3.6, 1.0, 0.1), V["light"], bev=0.02)
        # buyuk amblem (guverte), turuncu enlemesine serit
        VH.emblem(-3.5, 80.0, zt + 0.07, 8.0, V)
        bx((0, 6.0, zt + 0.06), (B * 1.0, 0.8, 0.05), V["orange"], bev=0.0, shadow=False)
        for sx in (-1, 1):
            for k in range(4):
                rhib(sx * (B / 2 - 3.0), -30.0 - k * 7, zd0 - 0.5, V, 1.2) if False else None
    if yk:
        sink_fx(V, L, B + 14, fb, zd0, [(0, 0, 0.3, 5.4), (10, 40, 0.3, 4.0), (-8, -50, 0.3, 4.4), (4, -90, 0.3, 3.8)], 2.2)
        patch((0, 0, 0.04), 125, "#0a0807", 1.0)
        smoke((0, 0, 4), n=12, h=34, r0=3.4, dark=0.1)
    if st == "hasar":
        for (x, y, z) in ((17.5, 4.0, zt + 14.2), (-4.0, 30.0, zt + 0.1), (14.0, -70.0, zt + 0.1)):
            patch((x, y, z), 8.0, "#0c0a09", 1.8)
        tri_hole((10.0, -40.0, zt + 0.06), 3.0)
        tri_hole((-8.0, 8.0, zt + 0.06), 2.6)
        for (x, y, z, h) in ((17.5, 4.0, zt + 14.0, 5.0), (-4.0, 30.0, zt + 0.2, 4.0), (14.0, -70.0, zt + 0.2, 3.6)):
            flame((x, y, z), h, h * 0.4)
        smoke((17.5, 4.0, zt + 14.0), n=11, h=28, r0=3.2)
        smoke((14.0, -70.0, zt + 1.0), n=8, h=18, r0=2.4)


# ======================= KOPUK (kic izi / pruva dalgasi) =======================
def vnoise(h, w, cell, rng):
    gh, gw = int(h / cell) + 3, int(w / cell) + 3
    g = rng.random((gh, gw)).astype(np.float32)
    ys = np.linspace(0, gh - 3, h)
    xs = np.linspace(0, gw - 3, w)
    y0 = ys.astype(int)
    x0 = xs.astype(int)
    fy = (ys - y0)[:, None]
    fx = (xs - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy)
    fx = fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]
    b = g[y0][:, x0 + 1]
    c = g[y0 + 1][:, x0]
    d = g[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def make_foam(R, out, name, rng_seed):
    """Seffaf kopuk sprite: pruva dalgasi (govdeye yapisik) + kic izi (turbulans + V seklinde kollar)."""
    L, B = R["size"][1], R["size"][0]
    ppu = R["ppu"]
    pts = R["outline"]
    wake = R.get("wake", 1.0)
    kind = R.get("foam", "gemi")
    wake = R.get("wake", 1.0)
    ww = int(math.ceil((B * 2 + 26 * wake) * ppu / 8.0) * 8)
    ymax = L / 2 + 5.0
    ymin = -L / 2 - L * 0.95 * wake
    if kind == "iskele":
        ymax, ymin = R["foam_y"]
        ww = int(math.ceil((R["foam_w"]) * ppu / 8.0) * 8)
    wh = int(math.ceil((ymax - ymin) * ppu * COS / 8.0) * 8)
    ox, oy = ww / 2.0, ymax * ppu * COS
    rng = np.random.default_rng(rng_seed)
    jj, ii = np.meshgrid(np.arange(ww, dtype=np.float32), np.arange(wh, dtype=np.float32))
    X = (jj - ox) / ppu
    Y = (oy - ii) / (ppu * COS)
    n1 = vnoise(wh, ww, 5.0, rng)
    n2 = vnoise(wh, ww, 11.0, rng)
    n3 = vnoise(wh, ww, 2.6, rng)
    tur = 0.5 * n1 + 0.3 * n2 + 0.2 * n3
    # taban sekil: gemi plani ic mesafesi (hull dis kenarina uzaklik)
    ys = np.array([p[1] for p in pts if p[0] > 0])
    xs = np.array([p[0] for p in pts if p[0] > 0])
    order = np.argsort(ys)
    ys, xs = ys[order], xs[order]
    hw = np.interp(Y, ys, xs, left=0.0, right=0.0)
    hw = np.where((Y < ys.min()) | (Y > ys.max()), 0.0, hw)
    dx = np.abs(X) - hw                                   # >0: govde disinda
    alpha = np.zeros((wh, ww), np.float32)
    if kind == "iskele":
        # iskele kenarlarinda calkantili kopuk halkasi
        d = R["foam_dist"](X, Y)
        band = np.clip(1 - np.abs(d - 0.6) / 2.2, 0, 1)
        alpha = band * (0.35 + 0.8 * tur) * (d > -0.5)
    else:
        # pruva dalgasi: ilk %60'ta govde kenarinda, pruvada yoğun
        t = (Y + L / 2) / L
        bow = np.clip((t - 0.45) / 0.55, 0, 1)
        side = np.clip(1 - dx / (1.2 + 2.2 * bow), 0, 1) * (dx > -0.25) * np.clip((Y + L / 2) / (L * 0.9), 0, 1)
        side = side * (0.25 + 0.75 * bow) * (0.4 + 0.9 * tur)
        # pruva burnu sicramasi
        nose = np.clip(1 - np.hypot(X, (Y - L / 2 - 0.3) * 0.9) / (2.6 + B * 0.25), 0, 1) ** 1.2 * (0.6 + 0.6 * tur)
        # kic izi: turbulans
        s = -(Y + L / 2)                                  # kicin gerisine mesafe
        sw = B * 0.46 + np.clip(s, 0, None) * 0.11
        core = np.clip(1 - np.abs(X) / sw, 0, 1) ** 0.6 * (s > -1.5)
        fade = np.clip(1 - s / (L * 0.95 * wake), 0, 1) ** 1.35
        trail = core * fade * (0.35 + 0.95 * tur) * (s > -2.0)
        # V seklinde kollar (Kelvin ~19 derece)
        arm = np.zeros_like(trail)
        for sg in (-1, 1):
            ln = sg * (B * 0.5 + np.clip(s, 0, None) * 0.34)
            arm = np.maximum(arm, np.clip(1 - np.abs(X - ln) / (0.9 + s * 0.05 + 0.2), 0, 1) * (s > 1.0) * np.clip(1 - s / (L * 0.8 * wake), 0, 1))
        arm = arm * (0.25 + 0.8 * n3) * 0.8
        # govde ic kisminda alfa yok (gemi sprite'i zaten ustte): yine de hafif tut
        alpha = np.clip(np.maximum.reduce([side, nose, trail, arm]) * 1.05, 0, 1)
        alpha = np.where(dx < -0.4, alpha * 0.0 + np.clip(trail, 0, 1) * 0.6 * (Y < -L / 2 + 2), alpha)
    alpha = np.clip(alpha, 0, 0.92) * 0.9
    rgba = np.zeros((wh, ww, 4), np.float32)
    rgba[..., 0] = 0.94 + 0.04 * n3
    rgba[..., 1] = 0.97
    rgba[..., 2] = 1.0
    rgba[..., 3] = alpha
    path = os.path.join(out, "%s_kopuk.png" % name)
    img = bpy.data.images.new("foam", ww, wh, alpha=True)
    img.pixels.foreach_set(rgba[::-1].ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return path, (ww, wh), (ox, oy)


# ======================= kayit =======================
def ent(fn, canvas, size, hit, hp, expl, pts, gercek, ppu=6.4, bf=0.26, ex=1.7, tr=0.8, sf=0.06, center=(0, 0), wake=1.0, cat="gemi", **kw):
    return dict(fn=fn, canvas=canvas, center=center, size=size, hit=hit, hp=hp, expl=expl, pts=pts, cat=cat, gercek=gercek,
                su=True, ppu=ppu, tilt=TILT, ground="water", bf=bf, ex=ex, tr=tr, sf=sf, wake=wake, **kw)


REG = {
    "devriye_botu": ent(build_devriye, (128, 256), (5.6, 30.0), 6, 45, "kucuk", 100, "hizli devriye botu (Cyclone/Mk.VI sinifi)", bf=0.42, ex=1.5, tr=0.72, sf=0.1, wake=1.6),
    "korvet": ent(build_korvet, (160, 448), (9.2, 60.0), 9, 150, "buyuk", 250, "gizli korvet (Visby sinifi, 72 m)", bf=0.34, ex=1.6, tr=0.78, sf=0.08, wake=1.2),
    "firkateyn": ent(build_firkateyn, (192, 544), (10.8, 75.0), 11, 220, "buyuk", 350, "firkateyn (FREMM sinifi, ~140 m olcekli)", bf=0.30, ex=1.65, tr=0.8, sf=0.07),
    "muhrip": ent(build_muhrip, (224, 640), (12.6, 90.0), 13, 320, "buyuk", 500, "muhrip (Arleigh Burke sinifi, ~155 m olcekli)", bf=0.30, ex=1.7, tr=0.78, sf=0.06),
    "konteyner": ent(build_konteyner, (224, 672), (14.6, 95.0), 14, 280, "buyuk", 300, "konteyner gemisi (Panamax alti, ~290 m olcekli)", bf=0.16, ex=2.0, tr=0.84, sf=0.05, wake=0.8),
    "tanker_gemi": ent(build_tanker_gemi, (256, 768), (17.0, 110.0), 16, 400, "yakit", 600, "petrol tanker gemisi (VLCC benzeri, uzun-dar olcekli)", bf=0.13, ex=2.2, tr=0.86, sf=0.04, wake=0.7),
    "ikmal_gemisi": ent(build_ikmal, (224, 704), (14.6, 100.0), 14, 300, "yakit", 450, "ikmal/akaryakit gemisi (Henry J. Kaiser sinifi)", bf=0.22, ex=1.8, tr=0.85, sf=0.05, wake=0.85),
    "vantor_dev_gemi": ent(build_patron, (448, 1024), (46.0, 210.0), 40, 2500, "buyuk", 5000, "PATRON: ucak gemisi benzeri Vantor Dev Gemi (CdG/Queen Elizabeth sinifi)", ppu=4.8, bf=0.30, ex=1.7, tr=0.86, sf=0.05, wake=0.6, cat="patron"),
    "kiyi_bataryasi_iskele": ent(build_iskele, (256, 448), (28.0, 51.0), 16, 350, "buyuk", 400, "kiyi bataryasi iskelesi (beton iskele + cift namlulu kazamat topu)", bf=0.1, ex=2, tr=1.0, sf=0.04, center=(0, 5), wake=0.0,
                                  foam="iskele"),
}


def _iskele_dist(X, Y):
    # beton plani: (±7,-25..10) + (±14, 12..26): isaretli mesafe (dis >0)
    def rect(cx, cy, hx, hy):
        return np.maximum(np.abs(X - cx) - hx, np.abs(Y - cy) - hy)
    return np.minimum(rect(0, -7.5, 7.0, 17.5), rect(0, 19.0, 14.0, 7.0))


REG["kiyi_bataryasi_iskele"]["foam_dist"] = _iskele_dist
REG["kiyi_bataryasi_iskele"]["foam_y"] = (36.0, -30.0)
REG["kiyi_bataryasi_iskele"]["foam_w"] = 44.0


def holdout_plane():
    bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, 0))
    pl = bpy.context.active_object
    m = bpy.data.materials.new("hold")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    ho = nt.nodes.new("ShaderNodeHoldout")
    nt.links.new(ho.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    pl.data.materials.append(m)
    pl.visible_shadow = False


def render_ship(name, out, samples):
    R = REG[name]
    cw, ch = R["canvas"]
    cx, cy = R["center"]
    ppu = R["ppu"]
    WO.PPU = ppu
    os.makedirs(os.path.join(out, "_meta"), exist_ok=True)
    meta = {"ad": name, "dosyalar": {}, "bbox_px": {}}
    R["outline"] = outline(R["size"][1], R["size"][0], R["bf"], R["ex"], R["tr"], R["sf"])
    for st in STATES:
        WO.reset(st, name, samples)
        if st == "yikik":
            STATE.update(sc=0.0, base=0.5)
        STATE["half"] = min(cw, ch) / 2.0 / ppu - 0.8
        STATE["cx"], STATE["cy"] = cx, cy
        STATE["hw"], STATE["hh"] = cw / 2.0 / ppu, ch / 2.0 / ppu
        R["fn"](st, name)
        holdout_plane()
        WO.aim(cx, cy, 0.0, cw, ch, R["tilt"])
        path = os.path.join(out, "%s_%s.png" % (name, st))
        WO.render(path)
        bb, touch = WO.alpha_bbox(path)
        meta["dosyalar"][st] = os.path.basename(path)
        meta["bbox_px"][st] = bb
        if touch:
            print("UYARI: %s %s kadraj kenarina degiyor %s" % (name, st, bb))
        if st == "ok":
            meta["capa_px"] = WO.project((0, 0, 0), cw, ch)
    meta.update({k: v for k, v in R.items() if k not in ("fn", "foam_dist")})
    if "--no-foam" not in sys.argv:
        pth, wsz, org = make_foam(R, out, name, zlib.crc32(name.encode()))
        meta["dosyalar"]["kopuk"] = os.path.basename(pth)
        meta["kopuk_canvas_px"] = list(wsz)
        meta["kopuk_capa_px"] = [round(org[0], 1), round(org[1], 1)]
    meta.pop("outline", None)
    json.dump(meta, open(os.path.join(out, "_meta", name + ".json"), "w"), indent=1, default=str)
    print("TAMAM", name)


def manifest(out):
    items, metas = [], []
    for n in REG:
        pth = os.path.join(out, "_meta", n + ".json")
        if not os.path.exists(pth):
            continue
        m = json.load(open(pth))
        metas.append(m)
        cw, ch = m["canvas"]
        it = {
            "ad": m["ad"], "gercek_sinif": m["gercek"], "kategori": m["cat"], "dosyalar": m["dosyalar"],
            "boyut_px": {"w": cw, "h": ch}, "px_per_birim": m["ppu"],
            "oyun_olcek_katsayisi": round(6.4 / m["ppu"], 4),
            "boyut_birim": {"genislik": m["size"][0], "uzunluk": m["size"][1]},
            "capa_px": [round(v, 1) for v in m["capa_px"]],
            "capa_aciklama": "gemi su-cizgisi merkezi (0,0,0) pikseli; pruva ekranda yukari (+Y). Kopuk sprite'i ayni dunya noktasini kopuk capa_px'inde tasir.",
            "kamera_egim_derece": m["tilt"], "vurma_yaricapi_birim": m["hit"], "can": m["hp"], "patlama": m["expl"],
            "puan_onerisi": m["pts"], "su_ustunde_mi": True, "icerik_bbox_px": m["bbox_px"],
            "yikik_aciklama": "yikik = BATAN hal (yatik, suya gomulu, yangin+yag lekesi); oyun sonrasinda yavasca solarak yok edilebilir",
        }
        if "kopuk_canvas_px" in m:
            it["kopuk"] = {"dosya": m["dosyalar"]["kopuk"], "canvas_px": m["kopuk_canvas_px"], "capa_px": m["kopuk_capa_px"],
                           "not": "Seffaf beyaz kopuk (pruva dalgasi + kic izi V). Gemi sprite'inin ALTINA, capa noktalari ust uste gelecek sekilde ciz; hizla alfa/uzunluk degistir."}
        items.append(it)
    notes = {
        "genel": "Gemiler +Y (yukari) pruva. Su cizgisi z=0; su alti govde seffaf (holdout) - sprite'lar deniz zemini uzerine cizilir, golge yok.",
        "olcek": "Kucuk/orta gemiler 6.4 px/birim (256 px = 40 birim); patron gemi 4.8 px/birim (1024 px = 213 birim) -> oyunda 1.333 ile buyut. "
                 "Birim boylari: devriye 30, korvet 60, firkateyn 75, muhrip 90, konteyner 95, ikmal 100, tanker 110, patron 210.",
        "patlama": "kucuk | buyuk | yakit",
        "iskele": "kiyi_bataryasi_iskele denize uzanan iskele: pruva (+Y) denize bakar; kopuk sprite'i iskele kenarinda kopuk halkasidir.",
    }
    json.dump({"surum": 1, "px_per_birim_varsayilan": 6.4, "notlar": notes, "nesneler": items}, open(os.path.join(out, "ships_manifest.json"), "w"),
              indent=1, ensure_ascii=False)
    return metas


def sheet(out, metas):
    """Su zemini uzerinde: gemi + kopuk birlikte (ok, hasar, yikik)."""
    rows = []
    for m in metas:
        cells = []
        fo = None
        if "kopuk" in m["dosyalar"]:
            fo = WO._img_arr(os.path.join(out, m["dosyalar"]["kopuk"]))
        for st in STATES:
            a = WO._img_arr(os.path.join(out, "%s_%s.png" % (m["ad"], st)))
            cells.append((st, a))
        rows.append((m, fo, cells))
    gap = 4
    Wt = 0
    rowh = []
    for m, fo, cells in rows:
        h = max([c[1].shape[0] for c in cells] + ([fo.shape[0]] if fo is not None else []))
        w = sum(max(c[1].shape[1], fo.shape[1] if (fo is not None and c[0] == "ok") else 0) + gap for c in cells)
        rowh.append(h)
        Wt = max(Wt, w)
    H = sum(rowh) + gap * len(rows)
    sh = np.zeros((H, Wt, 3), np.float32)
    y = 0
    for (m, fo, cells), rh in zip(rows, rowh):
        x = 0
        for st, a in cells:
            h, w = a.shape[:2]
            cw = w
            if fo is not None and st == "ok":
                cw = max(w, fo.shape[1])
            ch_ = rh
            bg = WO._bg("water", ch_, cw, zlib.crc32((m["ad"] + st).encode()) & 0xffff)
            comp = bg
            if fo is not None and st != "yikik":
                # kopuk, gemi capa noktasina hizali
                fy = int(round(m["capa_px"][1] - m["kopuk_capa_px"][1]))
                fx = int(round(m["capa_px"][0] - m["kopuk_capa_px"][0]))
                fh, fw = fo.shape[:2]
                y0, x0 = max(0, fy), max(0, fx)
                y1, x1 = min(ch_, fy + fh), min(cw, fx + fw)
                if y1 > y0 and x1 > x0:
                    sub = fo[y0 - fy:y1 - fy, x0 - fx:x1 - fx]
                    al = sub[..., 3:4]
                    comp[y0:y1, x0:x1] = comp[y0:y1, x0:x1] * (1 - al) + sub[..., :3] * al
            ox = (cw - w) // 2 if cw > w else 0
            oy = 0
            al = a[..., 3:4]
            reg = comp[oy:oy + h, ox:ox + w]
            comp[oy:oy + h, ox:ox + w] = reg * (1 - al) + a[..., :3] * al
            comp[0, :, :] *= 0.6
            comp[-1, :, :] *= 0.6
            comp[:, 0, :] *= 0.6
            comp[:, -1, :] *= 0.6
            sh[y:y + ch_, x:x + cw] = comp
            x += cw + gap
        y += rh + gap
    img = bpy.data.images.new("sheet", Wt, H, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    rgba = np.ones((H, Wt, 4), np.float32)
    rgba[..., :3] = np.clip(sh, 0, 1)
    img.pixels.foreach_set(rgba[::-1].ravel())
    img.filepath_raw = os.path.join(out, "sheet.jpg")
    img.file_format = "JPEG"
    img.save()
    print("SHEET", Wt, H, "gemi", len(rows))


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
            render_ship(n, out, 8 if fast else SAMPLES)
    if "--no-final" not in a:
        WO.reset("ok", "sheet", 8)
        metas = manifest(out)
        if metas:
            sheet(out, metas)


if __name__ == "__main__":
    main()
