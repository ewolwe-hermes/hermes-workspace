"""Skyirs: ZIRHLI ARACLAR, ROKET/SAM, OBUS, TANKERLER, TREN, DEPO TANKI, RAFINERI parcalari (yer araclari).
Blender 4.x prosedurel 3B -> ustten hafif egik (17 derece, ortografik) sprite. OZGUN tasarim (gercek siniflara benzer, bire bir degil,
ulus isareti yok). Vantor Sendikasi kimligi: koyu grafit/gri mat boya, turuncu-kirmizi serit, altigen amblem.
Yardimci fonksiyonlar world_objects.py'den (DEGISTIRMEDEN) yuklenir.

Kullanim:
  tools/blender/run_blender.sh tools/blender/vehicles.py [--out=DIR] [--fast] [--no-prev] [--only-final] [isim ...]
Cikti (blender_out/vehicles): <ad>_ok|hasar|yikik.png (tam, kule on), <ad>_govde_ok|hasar.png (kulesiz govde),
<ad>_kule[_hasar].png (doner parca; pivot canvas merkezinde), vehicles_manifest.json, sheet.jpg. Deterministik.
Tum sprite'lar SABIT 6.4 px/birim (256 px = 40 birim). Nesne ekranda yukari (+Y) bakar.
"""
import bpy, math, json, sys, os, types, zlib, random
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(globals().get("__file__", "/home/hermes/hermes-workspace/skyirs/tools/blender/vehicles.py")))


def _load_wo():
    p = os.path.join(HERE, "world_objects.py")
    src = open(p).read()
    i = src.rstrip().rfind("\nmain()")
    m = types.ModuleType("wo_helpers")
    m.__file__ = p
    exec(compile(src[:i], p, "exec"), m.__dict__)
    return m


WO = _load_wo() if "WO" not in globals() else WO
for _n in ("mat", "bx", "bxb", "cyl", "cylb", "sph", "surf", "prism", "prism_xz", "prism_yz", "frustum", "beam", "patch",
           "smoke", "flame", "crater", "scorch", "bent_metal", "rubble", "tri_hole", "T", "grp", "set_part", "lin",
           "finish", "glow_mat", "emat", "ragged_shell"):
    globals()[_n] = getattr(WO, _n)
STATE, META = WO.STATE, WO.META
TILT = WO.TILT
STATES = ("ok", "hasar", "yikik")
OUT = "/home/hermes/hermes-workspace/skyirs/blender_out/vehicles"
SAMPLES = 24


def RNG():
    return WO.RNG


# ======================= Vantor paleti =======================
ORANGE = "#e4531c"


def VP():
    return dict(
        body=mat("#565c62", 0.85, 0.05, var=0.38), body2=mat("#43484d", 0.85, 0.05, var=0.35),
        light=mat("#757c83", 0.8, 0.05, var=0.35), dark=mat("#23262a", 0.8, 0.2, var=0.2),
        steel=mat("#8b9197", 0.4, 0.65, var=0.25), rubber=mat("#16171a", 0.95, var=0.2),
        orange=mat(ORANGE, 0.7, var=0.25), glass=mat("#27404c", 0.1, 0.3, scorch=False),
        trk=mat("#2b2c30", 0.9, stripe=("#17171a", (0, 1, 0), 0.7, 0.5), var=0.3),
        rust=mat("#7a4b32", 0.8, 0.3, var=0.4), char=mat("#1b1816", 0.9, scorch=False),
        grille=mat("#33373b", 0.6, 0.3, stripe=("#101113", (0, 1, 0), 0.55, 0.5)),
        grillex=mat("#33373b", 0.6, 0.3, stripe=("#101113", (1, 0, 0), 0.55, 0.5)),
        canvas=mat("#5c5a45", 0.95, var=0.4), white=mat("#b8bcbf", 0.7, var=0.3),
        yellow=mat("#c9a227", 0.7, var=0.3))


def hexpoly(r, rot=0.0):
    return [(r * math.cos(rot + math.pi / 3 * i), r * math.sin(rot + math.pi / 3 * i)) for i in range(6)]


def emblem(x, y, z, r, V, rot=math.pi / 6):
    """Vantor altigen amblemi (ustten gorunur): turuncu altigen, koyu ic altigen, turuncu cekirdek."""
    prism([(x + a, y + b) for a, b in hexpoly(r, rot)], z, z + 0.07, V["orange"], shadow=False)
    prism([(x + a, y + b) for a, b in hexpoly(r * 0.68, rot)], z + 0.07, z + 0.14, V["dark"], shadow=False)
    prism([(x + a, y + b) for a, b in hexpoly(r * 0.3, rot)], z + 0.14, z + 0.2, V["orange"], shadow=False)


def hatch(x, y, z, r, V, opened=False, ring=True):
    cylb(x, y, z, r * 1.15, 0.22, V["body2"], seg=16)
    if opened:
        cylb(x, y, z + 0.22, r * 0.9, 0.05, V["char"], seg=14)
        bx((x, y + r * 0.9, z + 0.55), (r * 1.7, 0.12, r * 1.2), V["light"], rot=(0.9, 0, 0), bev=0.04)
    else:
        cylb(x, y, z + 0.22, r * 0.95, 0.14, V["light"], seg=16)
        bx((x, y, z + 0.42), (r * 0.3, r * 0.3, 0.1), V["dark"], bev=0.02)


def tracked(L, Wb, tw, th, st, V, broken=None, y0=0.0, sk_len=0.72, skirt=True):
    """Palet takimi: Wb = toplam genislik; tw = palet genisligi; th = palet yuksekligi. Kenarlari yuvarlak (tekerlek uclari)."""
    for sx in (-1, 1):
        cx = sx * (Wb / 2 - tw / 2)
        br = (broken == sx)
        ll = L * 0.55 if br else L
        yy = y0 - (L * 0.225 if br else 0.0)
        bx((cx, yy, th / 2), (tw, ll - th, th), V["trk"], bev=min(0.35, tw * 0.15))
        for ey in (-1, 1):
            if br and ey == 1:
                continue
            cyl((cx, yy + ey * (ll / 2 - th / 2), th / 2), th / 2, tw * 0.96, "X", V["trk"], seg=16)
            cyl((cx, yy + ey * (ll / 2 - th / 2), th / 2), th * 0.28, tw * 1.0, "X", V["steel"], seg=12)
        if skirt and not br:
            n = max(3, int(L * sk_len / 3.4))
            seg = L * sk_len / n
            for i in range(n):
                yv = yy - L * sk_len / 2 + seg * (i + 0.5)
                col = V["body"] if i % 2 == 0 else V["body2"]
                bx((cx + sx * tw * 0.12, yv, th + 0.18), (tw * 1.12, seg - 0.12, 0.34), col, bev=0.08)


def poly_shrink(poly, k):
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    return [(cx + (p[0] - cx) * k, cy + (p[1] - cy) * k) for p in poly]


def tool_kit(y, x, z, V, sx=1):
    bx((x, y, z + 0.08), (0.7, 3.0, 0.16), V["steel"], bev=0.03)
    bx((x + sx * 0.8, y + 0.4, z + 0.12), (0.28, 2.2, 0.2), V["rust"], bev=0.04)
    cyl((x + sx * 1.4, y - 0.2, z + 0.28), 0.28, 2.4, "Y", V["dark"], seg=8)


def hull_side_profile(L, z0, hh, glacis, rear_slope=0.6, nose_z=None):
    nz = z0 + (hh * 0.45 if nose_z is None else nose_z)
    return [(-L / 2, z0), (L / 2 - 0.2, z0), (L / 2, nz), (L / 2 - glacis, z0 + hh), (-L / 2 + rear_slope * 1.5, z0 + hh),
            (-L / 2, z0 + hh * 0.72)]


# ======================= TANKLAR =======================
TANKS = {
    # hafif: BMP-3 / Stryker sinifi (hull 7.1 m)  | orta: T-72 / Leopard 1 sinifi (hull 6.9 m) | agir: M1 / Leopard 2 / Challenger sinifi (hull 7.9-8.3 m)
    "tank_hafif": dict(L=17.0, W=8.4, tw=1.7, th=1.9, hh=1.6, gl=3.6, tr=2.6, bl=6.6, br=0.26, kind="ifv"),
    "tank_orta": dict(L=18.4, W=9.6, tw=2.2, th=2.2, hh=1.7, gl=3.6, tr=3.2, bl=10.8, br=0.42, kind="mbt"),
    "tank_agir": dict(L=21.0, W=10.0, tw=2.4, th=2.5, hh=1.85, gl=4.6, tr=3.6, bl=12.2, br=0.5, kind="hvy"),
}


def build_tank(st, name):
    P = TANKS[name]
    V = VP()
    L, W, tw, th, hh, gl, tr = P["L"], P["W"], P["tw"], P["th"], P["hh"], P["gl"], P["tr"]
    kind = P["kind"]
    STATE["hit"] = (0.5, -L * 0.15, 3.5)
    STATE["R"] = L * 0.6
    rg = RNG()
    Wh = W - 2 * tw + 1.0
    z0 = th * 0.55
    ztop = z0 + hh
    tz = ztop
    ty = {"ifv": -0.6, "mbt": 0.7, "hvy": 0.2}[kind]
    yk = st == "yikik"
    if yk:
        crater((0, -0.5, 0), L * 0.58)
        scorch((0, 0), L * 1.1)
    tracked(L, W, tw, th, st, V, broken=(1 if yk else None), skirt=(kind != "ifv"), sk_len=0.8 if kind == "hvy" else 0.7)
    if kind == "ifv":                       # BMP: pare uzerinde fender + yuzme kanatcigi, 6 yol tekeri gorunur
        for sx in (-1, 1):
            if yk and sx == 1:
                continue
            bx((sx * (W / 2 - tw / 2), 0, th + 0.1), (tw * 1.05, L * 0.8, 0.28), V["body"], bev=0.08)
    # govde
    poly = hull_side_profile(L, z0, hh, gl, nose_z=hh * 0.5)
    prism_yz(poly, -Wh / 2, Wh / 2, V["body"], bev=0.22)
    # ust guverte detaylari
    bx((0, L * 0.30, ztop + 0.05), (Wh * 0.5, gl * 0.7, 0.12), V["body2"], rot=(-0.28, 0, 0), bev=0.04)   # surucu on plakasi
    for sx in (-1, 1):
        for i in range(3):                                                     # glacis uzerinde palet yedekleri/kablo
            bx((sx * (Wh * 0.33) + i * sx * 0.0, L * 0.34 + i * 0.5, ztop + 0.18 - i * 0.0), (0.9, 0.35, 0.1), V["steel"], bev=0.02)
        bx((sx * Wh * 0.3, L * 0.18, ztop + 0.2), (0.7, 1.2, 0.35), V["dark"], bev=0.08)          # far
    beam((-Wh * 0.38, L * 0.46, ztop + 0.15), (-Wh * 0.38, L * 0.28, ztop + 0.12), 0.12, V["dark"], seg=5)   # tow cable
    beam((Wh * 0.38, L * 0.46, ztop + 0.15), (Wh * 0.38, L * 0.28, ztop + 0.12), 0.12, V["dark"], seg=5)
    hatch(-Wh * 0.17, L * 0.26, ztop, 0.75, V, opened=(st == "hasar"))                          # surucu kapagi
    # motor guvertesi (arka)
    bx((0, -L * 0.34, ztop + 0.1), (Wh * 0.74, L * 0.26, 0.2), V["grille"], bev=0.04)
    bx((0, -L * 0.34, ztop + 0.12), (Wh * 0.74, 0.5, 0.22), V["body2"], bev=0.02)
    bx((0, -L * 0.45, ztop + 0.1), (Wh * 0.9, 0.7, 0.28), V["body2"], bev=0.06)
    emblem(0, -L * 0.28, ztop + 0.24, 1.35 if kind != "ifv" else 1.1, V)
    for sx in (-1, 1):
        cyl((sx * Wh * 0.3, -L * 0.49, ztop + 0.4), 0.38, 1.4, "X", V["dark"], seg=10, rot=(0, 0, 0))   # egzoz
        tool_kit(-L * 0.12, sx * (Wh / 2 + tw * 0.45), th + 0.35, V, sx=sx)
    if kind in ("mbt", "hvy"):                # arka yakit variller + kutuk
        for sx in (-1, 1):
            cyl((sx * (Wh * 0.3), -L * 0.5 - 0.4, ztop + 0.55), 0.55, 2.8, "X", V["body2"], seg=12)
        bx((0, -L * 0.49, ztop + 0.9), (Wh * 0.65, 0.4, 0.4), V["rust"], bev=0.1)
    if kind == "mbt":
        beam((-Wh * 0.45, L * 0.38, ztop + 0.5), (-Wh * 0.45, -L * 0.45, ztop + 0.5), 0.32, V["rust"], seg=8)   # kutuk
    # orange kimlik seridi (yan seritler yerine ust on kaporta kenari)
    bx((0, L * 0.5 - 0.5, ztop - 0.2), (Wh * 0.95, 0.35, 0.3), V["orange"], bev=0.04, shadow=False)
    # ---- kule + namlu (doner parca "barrel") ----
    def turret(live):
        set_part("barrel")
        piv = (0.0, ty, tz + 1.4)
        rch = 0
        if kind == "ifv":
            cyl((0, ty, tz + 0.2), tr, 0.4, "Z", V["dark"], seg=20)
            cyl((0, ty, tz + 1.2), tr * 0.98, 1.6, "Z", V["body"], seg=22, r2=tr * 0.8, bev=0.1)
            bx((0, ty + 0.2, tz + 1.4), (tr * 1.5, 1.9, 0.5), V["body2"], bev=0.1)
            for sx in (-1, 1):
                bx((sx * tr * 0.8, ty - 0.1, tz + 1.2), (0.7, 1.8, 0.6), V["dark"], bev=0.1)   # yan sensor
                for k in range(3):
                    cyl((sx * tr * 0.55, ty + 0.8 + k * 0.32, tz + 1.35 + 0.9), 0.14, 0.4, "Z", V["dark"], seg=6)
            cylb(-0.9, ty - 0.2, tz + 1.9, 0.6, 0.35, V["light"], seg=12)
            cyl((0.5, ty + 2.4, tz + 1.5), 0.28, 4.6, "Y", V["steel"], seg=12)          # 100mm/30mm topu
            cyl((1.4, ty + 3.2, tz + 1.55), 0.12, 3.8, "Y", V["steel"], seg=8)
            cyl((0.5, ty + 4.8, tz + 1.5), 0.36, 0.7, "Y", V["dark"], seg=10)
            emblem(0, ty - 0.6, tz + 2.04, 0.9, V)
            rch = 6.4
        elif kind == "mbt":
            cyl((0, ty, tz + 0.15), tr * 1.04, 0.3, "Z", V["dark"], seg=26)
            cyl((0, ty, tz + 0.3 + 0.7), tr, 1.4, "Z", V["body"], seg=26, r2=tr * 0.9, bev=0.1)
            cyl((0, ty, tz + 1.95), tr * 0.9, 0.5, "Z", V["light"], seg=26, r2=tr * 0.78, bev=0.1)
            bx((0, ty + tr * 0.85, tz + 1.15), (tr * 0.7, 1.4, 1.1), V["body"], bev=0.25)               # mantlet
            cyl((0, ty + 2.0 + P["bl"] / 2, tz + 1.15), P["br"], P["bl"], "Y", V["steel"], seg=16)
            cyl((0, ty + 2.0 + P["bl"] * 0.7, tz + 1.15), P["br"] * 1.45, P["bl"] * 0.28, "Y", V["body2"], seg=14)   # duman cekici
            cyl((0, ty + 2.0 + P["bl"] - 0.2, tz + 1.15), P["br"] * 1.1, 0.5, "Y", V["dark"], seg=12)
            for sx in (-1, 1):                                                                           # duman bombasi
                for k in range(4):
                    cyl((sx * tr * 0.95, ty + 0.9 - k * 0.0 + (k - 1.5) * 0.45, tz + 1.15), 0.19, 0.45, "X", V["dark"], seg=8, rot=(0, 0, 0))
            hatch(-0.75, ty - 0.6, tz + 1.95, 0.7, V, opened=(st == "hasar"))                           # komutan
            cylb(0.9, ty - 0.9, tz + 1.95, 0.5, 0.25, V["dark"], seg=10)                                  # nisanci
            bx((-1.3, ty + 0.1, tz + 2.25), (0.9, 0.55, 0.22), V["steel"], bev=0.04)
            cyl((0.2, ty + 0.2, tz + 2.4), 0.25, 1.6, "Y", V["dark"], seg=8)                             # 12.7 mm
            bx((0, ty - tr * 0.55, tz + 2.15), (tr * 1.1, 0.7, 0.14), V["orange"], bev=0.03, shadow=False)   # kimlik seridi
            emblem(0.4, ty + 0.55, tz + 2.2, 0.8, V)
            rch = 2.0 + P["bl"]
        else:
            # agir: genis acili kule (kama), kule arkasi bagaj, 120 mm cikinti
            tp = [(-tr * 0.98, ty - tr * 0.95), (tr * 0.98, ty - tr * 0.95), (tr * 1.05, ty + tr * 0.2), (tr * 0.72, ty + tr * 0.95),
                  (-tr * 0.72, ty + tr * 0.95), (-tr * 1.05, ty + tr * 0.2)]
            prism(tp, tz + 0.05, tz + 1.1, V["body"], bev=0.18)
            prism(poly_shrink(tp, 0.9), tz + 1.1, tz + 1.75, V["body"], bev=0.14)
            prism(poly_shrink(tp, 0.78), tz + 1.75, tz + 1.95, V["light"], bev=0.08)
            bx((0, ty - tr * 1.05, tz + 1.2), (tr * 1.5, 1.5, 1.1), V["body2"], bev=0.2)               # bagaj bolumu
            bx((0, ty + tr * 1.0, tz + 1.0), (tr * 0.95, 1.4, 1.25), V["body"], bev=0.28, rot=(0.0, 0, 0))   # mantlet
            cyl((0, ty + 2.5 + P["bl"] / 2, tz + 1.05), P["br"], P["bl"], "Y", V["steel"], seg=16)
            cyl((0, ty + 2.5 + P["bl"] * 0.42, tz + 1.05), P["br"] * 1.35, P["bl"] * 0.6, "Y", V["body2"], seg=14)   # isi kilifi
            cyl((0, ty + 2.5 + P["bl"] - 0.15, tz + 1.05), P["br"] * 1.1, 0.4, "Y", V["dark"], seg=12)
            for sx in (-1, 1):
                for k in range(4):
                    cyl((sx * tr * 1.0, ty + 0.3 + (k - 1.5) * 0.5, tz + 1.0), 0.19, 0.45, "X", V["dark"], seg=8)
                bx((sx * tr * 0.55, ty + 0.35, tz + 2.18), (0.9, 0.5, 0.28), V["dark"], bev=0.06)       # on sensorler
            hatch(0.95, ty - 0.55, tz + 1.95, 0.72, V, opened=(st == "hasar"))
            hatch(-1.05, ty + 0.1, tz + 1.95, 0.62, V)
            cyl((-0.2, ty - 1.4, tz + 2.2), 0.3, 1.5, "Y", V["dark"], seg=8)
            bx((0, ty - tr * 0.5, tz + 2.0), (tr * 1.0, 0.6, 0.12), V["orange"], bev=0.03, shadow=False)
            emblem(0, ty - 1.9, tz + 2.0, 0.95, V)
            for sx in (-1, 1):
                bx((sx * tr * 0.75, ty - tr * 0.95, tz + 1.95), (0.9, 1.0, 0.12), V["steel"], bev=0.03)
            rch = 2.5 + P["bl"]
        set_part("body")
        META["pivot"] = piv
        META["reach"] = max(rch, tr * 1.2) + 0.8

    if not yk:
        turret(True)
    else:
        tri_hole((0, ty, tz + 0.02), tr * 0.95, n=9)
        with grp(T(W * 0.5 + tr * 0.6, -L * 0.1, 0.4, rx=18, ry=-26, rz=35)):
            cyl((0, 0, 1.0), tr, 1.4, "Z", V["body"], seg=22, r2=tr * 0.88, bev=0.1)
            bx((0, -tr * 0.8, 1.0), (tr * 1.3, tr * 0.7, 1.2), V["body"], bev=0.3)
        beam((-W * 0.8, L * 0.2, 0.6), (-W * 0.5 - 3.0, L * 0.2 + P["bl"] * 0.8, 1.0), P["br"], V["steel"])
        bent_metal((-W * 0.2, -L * 0.55, 0), 3.0, 3.2, V["steel"], rz=0.6)
        bent_metal((W * 0.55, L * 0.45, 0), 2.4, 3.0, V["body"], rz=-0.4)
        rubble((0, 0), W * 0.9, L * 0.7, 6, 0.5, 1.2, [V["char"], V["body2"]])
        flame((0.5, -L * 0.3, ztop), 1.8, 0.8)
        smoke((0.3, -L * 0.3, ztop), n=4, h=6, r0=1.0, dark=0.15)
    if st == "hasar":
        tri_hole((1.2, -L * 0.2, ztop + 0.4), 1.1)
        patch((-1.5, -L * 0.15, ztop + 0.45), 2.2, "#0e0c0b", 2.0)
        smoke((0.3, -L * 0.32, ztop + 0.4), n=6, h=10, r0=1.2, drift=(0.1, 0.55))
        flame((0.5, -L * 0.30, ztop + 0.2), 1.6, 0.7)
        bx((-W * 0.5 - 0.7, 1.0, 0.4), (1.4, 4.5, 0.3), V["trk"], rot=(0, 0, 0.35), bev=0.1)    # sarkan palet


# ======================= UCAKSAVAR (ZSU-23-4 / Gepard sinifi) =======================
def hull_tracked_base(L, W, tw, th, hh, gl, st, V, broken=None, skirt=True):
    Wh = W - 2 * tw + 1.0
    z0 = th * 0.55
    ztop = z0 + hh
    tracked(L, W, tw, th, st, V, broken=broken, skirt=skirt)
    prism_yz(hull_side_profile(L, z0, hh, gl, nose_z=hh * 0.5), -Wh / 2, Wh / 2, V["body"], bev=0.22)
    bx((0, -L * 0.36, ztop + 0.1), (Wh * 0.74, L * 0.22, 0.2), V["grille"], bev=0.04)
    bx((0, L * 0.3, ztop + 0.05), (Wh * 0.5, gl * 0.7, 0.12), V["body2"], rot=(-0.28, 0, 0), bev=0.04)
    for sx in (-1, 1):
        bx((sx * Wh * 0.3, L * 0.2, ztop + 0.2), (0.7, 1.2, 0.35), V["dark"], bev=0.08)
        tool_kit(-L * 0.1, sx * (Wh / 2 + tw * 0.45), th + 0.35, V, sx=sx)
        cyl((sx * Wh * 0.3, -L * 0.49, ztop + 0.4), 0.36, 1.3, "X", V["dark"], seg=10)
    bx((0, L * 0.5 - 0.5, ztop - 0.2), (Wh * 0.95, 0.35, 0.3), V["orange"], bev=0.04, shadow=False)
    return Wh, ztop


def build_aa(st, name):
    V = VP()
    L, W, tw, th, hh, gl = 18.0, 9.6, 2.0, 2.1, 1.5, 3.4
    yk = st == "yikik"
    STATE["hit"] = (0.8, -1, 4)
    STATE["R"] = 8
    if yk:
        crater((0, 0, 0), L * 0.55)
        scorch((0, 0), L * 1.0)
    Wh, ztop = hull_tracked_base(L, W, tw, th, hh, gl, st, V, broken=(1 if yk else None))
    emblem(0, -L * 0.36, ztop + 0.24, 1.3, V)
    ty = -1.0

    def turret():
        set_part("barrel")
        tz = ztop
        tp = [(-3.4, ty - 3.3), (3.4, ty - 3.3), (4.0, ty + 0.6), (2.6, ty + 3.1), (-2.6, ty + 3.1), (-4.0, ty + 0.6)]
        cyl((0, ty, tz + 0.2), 4.3, 0.4, "Z", V["dark"], seg=24)
        prism(tp, tz + 0.4, tz + 1.8, V["body"], bev=0.16)
        prism(poly_shrink(tp, 0.82), tz + 1.8, tz + 2.3, V["light"], bev=0.1)
        for sx in (-1, 1):                              # kule yan kasalari
            bx((sx * 4.0, ty - 0.4, tz + 1.1), (0.7, 3.6, 1.2), V["body2"], bev=0.12)
            for k in range(4):
                cyl((sx * 3.7, ty + 1.4 + k * 0.0 + (k - 1.5) * 0.45, tz + 2.0), 0.17, 0.45, "X", V["dark"], seg=8)
        # dort 23 mm namlu (2 + 2), on tarafa
        for sx in (-1, 1):
            for dx in (-0.55, 0.55):
                x = sx * 3.15 + dx * 0.9
                cyl((x, ty + 1.8 + 3.2, tz + 1.35), 0.2, 6.4, "Y", V["steel"], seg=8)
                cyl((x, ty + 1.6 + 6.4, tz + 1.35), 0.27, 0.9, "Y", V["dark"], seg=8)
            bx((sx * 3.15, ty + 2.0, tz + 1.35), (2.2, 2.6, 1.0), V["body2"], bev=0.15)
        # arama radari (arka, kule ustunde) ve takip radari (on)
        cyl((0, ty - 2.2, tz + 2.6), 0.5, 0.6, "Z", V["dark"], seg=10)
        cyl((0, ty - 2.2, tz + 3.4), 1.2, 0.18, "Z", V["steel"], seg=18, r2=1.55)
        bx((0, ty - 2.2, tz + 3.7), (3.6, 0.22, 1.1), V["body2"], bev=0.05, rot=(0, 0, 0.0))
        cyl((0, ty + 1.8, tz + 2.8), 1.3, 0.28, "Y", V["body2"], seg=20, rot=(0.0, 0, 0), r2=1.3)
        bx((0, ty + 1.8, tz + 2.3), (2.4, 0.9, 0.8), V["body"], bev=0.15)
        hatch(-1.6, ty - 0.4, tz + 2.3, 0.62, V, opened=(st == "hasar"))
        emblem(0.5, ty + 0.4, tz + 2.32, 0.9, V)
        bx((0, ty - 0.9, tz + 2.38), (3.0, 0.5, 0.1), V["orange"], bev=0.02, shadow=False)
        set_part("body")
        META["pivot"] = (0.0, ty, tz + 1.6)
        META["reach"] = 9.2

    if not yk:
        turret()
    else:
        tri_hole((0, ty, ztop + 0.02), 3.0, n=9)
        with grp(T(8.0, -3.0, 0.4, rx=14, ry=-22, rz=40)):
            bx((0, 0, 1.2), (7.0, 6.0, 2.0), V["body"], bev=0.3)
            cyl((0.6, 3.5, 1.9), 0.2, 6.0, "Y", V["steel"], seg=8)
        beam((-6.5, 1.0, 0.5), (-8.5, 9.0, 0.9), 0.22, V["steel"], seg=8)
        bent_metal((-3.5, -9.0, 0), 3.0, 3.2, V["steel"], rz=0.5)
        rubble((0, 0), W * 0.9, L * 0.6, 7, 0.5, 1.2, [V["char"], V["body2"]])
        flame((0.5, -L * 0.3, ztop), 1.8, 0.8)
        smoke((0.3, -L * 0.3, ztop), n=4, h=7, r0=1.0, dark=0.15)
    if st == "hasar":
        patch((1.5, -1, ztop + 2.3), 3.0, "#0c0a09", 1.8)
        smoke((1, -2, ztop + 2.5), n=7, h=11, r0=1.5)
        flame((1, -2, ztop + 0.3), 1.8, 0.8)


# ======================= SAM RAMPASI (SA-6 / Patriot sinifi) =======================
def build_sam(st, name):
    V = VP()
    L, W, tw, th, hh, gl = 20.0, 9.6, 2.0, 2.0, 1.5, 3.2
    yk = st == "yikik"
    STATE["hit"] = (0.8, -2, 4)
    STATE["R"] = 9
    if yk:
        crater((0, 0, 0), L * 0.55)
        scorch((0, 0), L * 1.0)
    Wh, ztop = hull_tracked_base(L, W, tw, th, hh, gl, st, V, broken=(1 if yk else None), skirt=False)
    # sabit ust kasa: kabin on, jenerator arka
    bx((0, L * 0.28, ztop + 0.7), (Wh * 0.84, 4.0, 1.4), V["body"], bev=0.25)
    bx((Wh * 0.1, L * 0.28, ztop + 1.5), (Wh * 0.5, 2.6, 0.12), V["glass"], bev=0.03, rot=(0.1, 0, 0))
    bx((0, -L * 0.34, ztop + 0.7), (Wh * 0.8, 4.2, 1.2), V["body2"], bev=0.2)
    bx((0, -L * 0.34, ztop + 1.36), (Wh * 0.6, 3.0, 0.14), V["grille"], bev=0.04)
    emblem(0, -L * 0.34, ztop + 1.5, 1.2, V)
    bx((0, L * 0.5 - 0.5, ztop - 0.2), (Wh * 0.95, 0.35, 0.3), V["orange"], bev=0.04, shadow=False)

    def launcher():
        set_part("barrel")
        pz = ztop + 1.1
        cyl((0, -0.6, pz + 0.1), 3.2, 0.5, "Z", V["dark"], seg=24)
        bx((0, -0.6, pz + 0.7), (4.8, 6.2, 1.2), V["body"], bev=0.2)
        bx((0, -0.6, pz + 1.35), (3.8, 4.8, 0.2), V["light"], bev=0.08)
        # ucuncu kol: uc fuze (yatay yakin, hafif yukselmis), uc nokta uzeri
        for k, x in enumerate((-1.9, 0.0, 1.9)):
            beam((x, -4.2, pz + 2.1), (x, 2.0, pz + 2.5), 0.2, V["dark"], seg=6)           # ray
            cyl((x, 0.6 + 0.0, pz + 2.6), 0.34, 9.0, "Y", V["white"], seg=14, rot=(-0.06, 0, 0))     # fuze gövdesi
            cyl((x, 5.2, pz + 2.95), 0.34, 1.4, "Y", V["orange"], seg=14, r2=0.0, rot=(-0.06, 0, 0))   # burun konisi
            for fy in (-3.4, 1.8):
                bx((x, fy, pz + 2.6 + (fy + 4) * 0.01), (1.45, 0.5, 0.06), V["steel"], bev=0.01, rot=(0, 0, 0))
            bx((x, -3.5, pz + 2.5), (0.7, 0.9, 0.6), V["dark"], bev=0.1)
            cyl((x, 2.3, pz + 2.7), 0.36, 0.5, "Y", V["orange"], seg=12)
        bx((0, 0.6, pz + 2.2), (6.0, 0.4, 0.3), V["body2"], bev=0.06)                 # kollar arasi bag
        bx((0, -3.2, pz + 2.2), (6.0, 0.4, 0.3), V["body2"], bev=0.06)
        # radar anteni (kucuk, kapak ustunde)
        cyl((-2.9, -2.6, pz + 1.6), 0.25, 0.6, "Z", V["dark"], seg=8)
        bx((-2.9, -2.6, pz + 2.1), (1.2, 0.2, 0.9), V["steel"], bev=0.03)
        set_part("body")
        META["pivot"] = (0.0, -0.6, pz + 1.0)
        META["reach"] = 8.4

    if not yk:
        launcher()
    else:
        tri_hole((0, -0.6, ztop + 1.0), 3.4, n=9)
        with grp(T(7.5, 2.0, 0.3, rx=10, ry=-18, rz=-35)):
            bx((0, 0, 0.6), (4.8, 6.0, 1.2), V["body"], bev=0.2)
            cyl((0.4, 2.0, 1.8), 0.34, 7.0, "Y", V["white"], seg=10, rot=(-0.3, 0, 0))
        cyl((-6.0, -5.0, 0.4), 0.34, 7.5, "Y", V["white"], seg=10, rot=(0, 0, 0.6))
        cyl((6.0, -8.0, 0.5), 0.34, 6.0, "Y", V["char"], seg=10, rot=(0, 0.2, -0.4))
        bent_metal((-3.5, -9.0, 0), 3.0, 3.2, V["steel"], rz=0.5)
        rubble((0, 0), W * 0.9, L * 0.6, 7, 0.5, 1.2, [V["char"], V["body2"]])
        flame((0.5, -L * 0.3, ztop), 1.8, 0.8)
        smoke((0.3, -L * 0.3, ztop), n=4, h=7, r0=1.0, dark=0.15)
    if st == "hasar":
        patch((1.5, 0, ztop + 3.8), 3.0, "#0c0a09", 1.8)
        smoke((1, -2, ztop + 3.5), n=7, h=11, r0=1.5)
        flame((1, -1, ztop + 1.5), 1.8, 0.8)


# ======================= OBUS (M109 / 2S19 sinifi) =======================
def build_obus(st, name):
    V = VP()
    L, W, tw, th, hh, gl = 21.0, 10.0, 2.2, 2.2, 1.6, 3.4
    yk = st == "yikik"
    STATE["hit"] = (0.8, -1, 4)
    STATE["R"] = 9
    if yk:
        crater((0, 0, 0), L * 0.55)
        scorch((0, 0), L * 1.0)
    Wh, ztop = hull_tracked_base(L, W, tw, th, hh, gl, st, V, broken=(1 if yk else None))
    # arka toprak sapasi (spade) 
    bx((0, -L * 0.5 - 0.6, ztop - 0.4), (Wh * 0.7, 1.0, 0.9), V["body2"], bev=0.15)
    emblem(0, L * 0.18, ztop + 0.24, 1.2, V)
    hatch(-Wh * 0.17, L * 0.30, ztop, 0.75, V)
    ty = -1.4

    def turret():
        set_part("barrel")
        tz = ztop
        cyl((0, ty, tz + 0.2), 4.7, 0.4, "Z", V["dark"], seg=26)
        tp = [(-4.0, ty - 4.6), (4.0, ty - 4.6), (4.3, ty + 1.6), (3.2, ty + 4.3), (-3.2, ty + 4.3), (-4.3, ty + 1.6)]
        prism(tp, tz + 0.4, tz + 2.0, V["body"], bev=0.18)
        prism(poly_shrink(tp, 0.88), tz + 2.0, tz + 2.5, V["light"], bev=0.12)
        bx((0, ty - 4.7, tz + 1.4), (6.2, 1.2, 1.9), V["body2"], bev=0.22)          # arka mühimmat kapisi
        bx((0, ty + 4.4, tz + 1.3), (3.0, 1.6, 1.8), V["body"], bev=0.3)          # mantlet
        cyl((0, ty + 4.0 + 9.2, tz + 1.3), 0.36, 18.4, "Y", V["steel"], seg=14)      # 155 mm namlu (uzun)
        cyl((0, ty + 4.0 + 3.0, tz + 1.3), 0.55, 4.2, "Y", V["body2"], seg=14)      # geri tepme kilifi
        cyl((0, ty + 4.0 + 17.4, tz + 1.3), 0.55, 1.4, "Y", V["dark"], seg=12)     # agiz freni
        bx((0, ty + 4.0 + 17.4, tz + 1.3), (1.5, 1.0, 0.25), V["dark"], bev=0.05)
        hatch(-1.4, ty - 0.2, tz + 2.5, 0.65, V, opened=(st == "hasar"))
        hatch(1.6, ty + 1.2, tz + 2.5, 0.6, V)
        cyl((0.3, ty + 0.2, tz + 2.9), 0.25, 1.7, "Y", V["dark"], seg=8)
        bx((2.0, ty - 2.5, tz + 2.55), (1.6, 0.9, 0.5), V["dark"], bev=0.08)
        bx((-2.4, ty + 1.8, tz + 2.55), (1.2, 1.2, 0.3), V["steel"], bev=0.05)
        emblem(0, ty - 2.6, tz + 2.58, 1.2, V)
        bx((0, ty + 2.6, tz + 2.6), (3.6, 0.5, 0.1), V["orange"], bev=0.02, shadow=False)
        for sx in (-1, 1):
            bx((sx * 3.5, ty - 2.2, tz + 2.6), (0.8, 1.6, 0.35), V["rust"], bev=0.08)
        set_part("body")
        META["pivot"] = (0.0, ty, tz + 1.3)
        META["reach"] = 4.0 + 18.4 + 1.5 + abs(ty)

    if not yk:
        turret()
    else:
        tri_hole((0, ty, ztop + 0.02), 3.4, n=9)
        with grp(T(9.0, -2.0, 0.4, rx=16, ry=-24, rz=30)):
            bx((0, 0, 1.2), (7.5, 8.0, 2.2), V["body"], bev=0.3)
            cyl((0.4, 4.0, 1.4), 0.5, 5.5, "Y", V["body2"], seg=10)
        beam((-7.0, 3.0, 0.5), (-10.0, 14.0, 1.0), 0.36, V["steel"], seg=10)
        bent_metal((-3.5, -9.0, 0), 3.0, 3.2, V["steel"], rz=0.5)
        rubble((0, 0), W * 0.9, L * 0.6, 8, 0.5, 1.3, [V["char"], V["body2"]])
        flame((0.5, -L * 0.3, ztop), 1.8, 0.8)
        smoke((0.3, -L * 0.3, ztop), n=4, h=7, r0=1.0, dark=0.15)
    if st == "hasar":
        patch((1.5, -1, ztop + 2.6), 3.2, "#0c0a09", 1.8)
        smoke((1, -2, ztop + 2.8), n=7, h=11, r0=1.5)
        flame((1, -1, ztop + 0.5), 1.8, 0.8)


# ======================= ZIRHLI PERSONEL TASIYICI (BTR-80 / Stryker sinifi, 8x8 tekerlekli) =======================
def wheel(x, y, r, wd, V, sx):
    cyl((x, y, r), r, wd, "X", V["rubber"], seg=18, bev=0.0)
    cyl((x + sx * wd * 0.2, y, r), r * 0.55, wd * 0.8, "X", V["steel"], seg=12)
    cyl((x + sx * wd * 0.48, y, r), r * 0.28, 0.1, "X", V["dark"], seg=8)


def build_zpt(st, name):
    V = VP()
    L, W = 19.0, 8.0
    yk = st == "yikik"
    STATE["hit"] = (0.5, -1, 3)
    STATE["R"] = 8
    if yk:
        crater((0, 0, 0), L * 0.55)
        scorch((0, 0), L * 1.0)
    r = 1.15
    wd = 1.1
    for sx in (-1, 1):
        for i, y in enumerate((-6.4, -2.2, 2.2, 6.4)):
            if yk and sx == 1 and i in (1, 2):
                continue
            wheel(sx * (W / 2 + 0.1), y, r, wd, V, sx)
    z0 = 1.0
    hh = 1.9
    # govde: on egimli, kosekli yan
    bp = [(-W / 2 + 1.2, -L / 2), (W / 2 - 1.2, -L / 2), (W / 2 - 0.8, L / 2 - 4.5), (W / 2 - 1.9, L / 2), (-W / 2 + 1.9, L / 2), (-W / 2 + 0.8, L / 2 - 4.5)]
    prism(bp, z0, z0 + hh, V["body"], bev=0.28)
    prism(poly_shrink(bp, 0.88), z0 + hh, z0 + hh + 0.55, V["body2"], bev=0.18)
    ztop = z0 + hh + 0.55
    for sx in (-1, 1):                                       # camurluk
        bx((sx * (W / 2 - 1.0), 0, z0 + 1.0), (0.9, L * 0.72, 0.28), V["body2"], bev=0.08)
    bx((0, L / 2 - 2.0, ztop + 0.12), (W * 0.62, 3.2, 0.2), V["glass"], bev=0.05, rot=(-0.22, 0, 0))   # on cam
    bx((0, -L * 0.34, ztop + 0.1), (W * 0.6, 4.6, 0.18), V["grille"], bev=0.04)
    emblem(0, -L * 0.1, ztop + 0.1, 1.15, V)
    for sx in (-1, 1):
        hatch(sx * 1.9, L * 0.18, ztop, 0.6, V, opened=(st == "hasar" and sx == 1))
        hatch(sx * 2.0, -L * 0.17, ztop, 0.55, V)
        bx((sx * 2.4, L * 0.3, ztop + 0.15), (0.35, 1.4, 0.18), V["dark"], bev=0.03)
    # kucuk kule (KPV tipi), doner parca
    set_part("barrel")
    ty = L * 0.2
    if not yk:
        cyl((0, ty - 3.0, ztop + 0.25), 1.8, 0.5, "Z", V["body"], seg=16, r2=1.5, bev=0.08)
        bx((0, ty - 3.0, ztop + 0.7), (2.8, 2.5, 0.8), V["body"], bev=0.28)
        bx((0, ty - 3.0, ztop + 1.2), (2.2, 1.8, 0.18), V["light"], bev=0.05)
        cyl((0.3, ty - 3.0 + 3.2, ztop + 0.8), 0.2, 4.2, "Y", V["steel"], seg=8)
        cyl((-0.3, ty - 3.0 + 3.0, ztop + 0.8), 0.13, 3.7, "Y", V["steel"], seg=8)
        hatch(-0.8, ty - 3.3, ztop + 1.2, 0.45, V)
        set_part("body")
        META["pivot"] = (0.0, ty - 3.0, ztop + 0.8)
        META["reach"] = 6.5
    set_part("body")
    bx((0, L / 2 + 0.5, z0 + 0.4), (W * 0.7, 0.7, 0.6), V["body2"], bev=0.18)       # tampon
    bx((0, -L / 2 - 0.3, z0 + 0.7), (W * 0.45, 0.5, 0.8), V["body2"], bev=0.1)
    bx((0, L / 2 - 0.4, ztop - 0.2), (W * 0.8, 0.35, 0.3), V["orange"], bev=0.04, shadow=False)
    if yk:
        tri_hole((0, ty - 3.0, ztop + 0.02), 1.7, n=8)
        with grp(T(7.0, 0.0, 0.3, rx=14, ry=-20, rz=40)):
            bx((0, 0, 0.5), (2.8, 2.5, 1.0), V["body"], bev=0.28)
        bent_metal((-2.5, -9.0, 0), 3.0, 3.2, V["steel"], rz=0.5)
        rubble((0, 0), W * 0.8, L * 0.6, 7, 0.4, 1.1, [V["char"], V["body2"]])
        flame((0.5, -L * 0.25, ztop), 1.7, 0.8)
        smoke((0.3, -L * 0.25, ztop), n=4, h=6, r0=1.0, dark=0.15)
    if st == "hasar":
        patch((0.5, -1, ztop + 1.2), 3.0, "#0c0a09", 1.8)
        smoke((1, -2, ztop + 1.3), n=6, h=10, r0=1.3)
        flame((1, -2, ztop + 0.3), 1.6, 0.7)
        tri_hole((-1.5, -4.5, ztop + 0.3), 1.0)


# ======================= TANKERLER =======================
def tank_cylinder(x, y, z, r, l, mt, V, rg_hatches=True):
    cyl((x, y, z), r, l, "Y", mt, seg=28)
    for ey in (-1, 1):
        cyl((x, y + ey * (l / 2 - 0.1), z), r * 1.02, 0.2, "Y", V["steel"], seg=28)       # cevre bantlari/dipler
    for k in range(5):                                                   # takviye bantlari
        yy = y - l / 2 + l * (k + 0.5) / 5
        cyl((x, yy, z), r * 1.02, 0.18, "Y", V["steel"], seg=28)


def truck_wheel(x, y, r, wd, V, sx, spare=False):
    cyl((x, y, r), r, wd, "X", V["rubber"], seg=14)
    cyl((x + sx * wd * 0.2, y, r), r * 0.55, wd * 0.8, "X", V["steel"], seg=10)


def build_yakit_kamyon(st, name):
    """Cok akslı (8x8) yakit tanker kamyonu: kabin on, uzun silindirik tank, kapak/vana, hortum, merdiven."""
    V = VP()
    L, W = 23.0, 7.4
    yk = st == "yikik"
    STATE["hit"] = (0.8, -2, 3)
    STATE["R"] = 9
    if yk:
        crater((0, -1, 0), 11)
        scorch((0, 0), 16)
    r, wd = 1.15, 1.2
    ys = (-7.6, -3.9, 3.0, 6.7)
    for sx in (-1, 1):
        for i, y in enumerate(ys):
            if yk and sx == 1 and i == 1:
                continue
            truck_wheel(sx * (W / 2 - wd * 0.3), y, r, wd, V, sx)
    # sasi
    bx((0, 0, 1.2), (W * 0.7, L - 1.0, 0.7), V["dark"], bev=0.1)
    # kabin (on)
    cab_y = L / 2 - 3.2
    bx((0, cab_y, 3.0), (W * 0.88, 5.2, 3.2), V["body"], bev=0.35)
    bx((0, cab_y + 2.3, 3.4), (W * 0.8, 0.6, 1.2), V["body2"], bev=0.2, rot=(0.25, 0, 0))
    bx((0, cab_y + 0.9, 4.65), (W * 0.74, 2.0, 0.14), V["glass"], bev=0.04, rot=(-0.28, 0, 0))
    bx((0, cab_y - 0.8, 4.75), (W * 0.82, 2.6, 0.18), V["light"], bev=0.1)
    bx((0, cab_y - 2.65, 3.4), (W * 0.72, 0.18, 1.2), V["glass"], bev=0.03)
    bx((0, L / 2 + 0.2, 1.3), (W * 0.9, 0.7, 0.8), V["body2"], bev=0.15)          # tampon
    for sx in (-1, 1):
        bx((sx * (W / 2 + 0.2), cab_y + 1.2, 3.6), (0.3, 0.55, 1.0), V["dark"], bev=0.05)    # ayna
        bx((sx * (W / 2 - 0.4), ys[3] + 0.0, 1.9), (1.4, 5.6, 0.25), V["body2"], bev=0.06)       # camurluk
    emblem(0, cab_y - 0.8, 4.95, 1.0, V)
    # tank
    ty = -L / 2 + 8.8
    rt = 2.5
    ln = 14.2
    tank_cylinder(0, -2.0 + 0.0, 3.0 + rt * 0.55, rt, ln, V["body"], V)
    cyl((0, -2.0 + 0.0, 3.0 + rt * 0.55 + rt * 0.9), 0.0001, 0.001, "Y", V["body"], seg=3)
    bx((0, -2.0, 3.0 + rt * 1.6), (rt * 0.45, ln * 0.8, 0.28), V["light"], bev=0.08)      # ust gecit
    for yy in (-6.5, -2.0, 2.4):
        cylb(0, yy, 3.0 + rt * 1.55, 0.7, 0.3, V["steel"], seg=14)                          # menhol
        cylb(0, yy, 3.0 + rt * 1.55 + 0.3, 0.45, 0.15, V["dark"], seg=12)
    bx((0, -2.0, 3.0 + rt * 1.55 + 0.25), (rt * 0.05, ln * 0.8, 0.2), V["steel"], bev=0.02)
    # kirmizi-turuncu serit tankin etrafinda
    cyl((0, -9.1, 3.0 + rt * 0.55), rt * 1.03, 0.9, "Y", V["orange"], seg=28)
    cyl((0, 5.0, 3.0 + rt * 0.55), rt * 1.03, 0.9, "Y", V["orange"], seg=28)
    # arka vana kabini, hortum
    bx((0, -L / 2 + 0.8, 2.3), (W * 0.65, 1.8, 2.0), V["body2"], bev=0.18)
    cyl((rt + 0.1, -9.0, 2.4), 0.3, 3.6, "Y", V["dark"], seg=8)
    cyl((-rt - 0.1, -9.0, 2.4), 0.3, 3.6, "Y", V["dark"], seg=8)
    bx((rt + 0.55, -3.4, 3.8), (0.14, 0.5, 1.4), V["rust"], bev=0.03)
    for sx in (-1, 1):
        bx((sx * (rt + 0.5), 1.0, 1.4), (0.8, 3.2, 0.5), V["body2"], bev=0.08)               # alet kutusu
    bx((0, L / 2 - 6.4, 4.5), (W * 0.52, 0.5, 0.55), V["steel"], bev=0.05)       # sirt bağlantı
    if yk:
        with grp(T(8.0, 0.0, 0.3, rx=14, ry=-20, rz=40)):
            tank_cylinder(0, 0, 1.6, 2.3, 6.5, V["body"], V)
        bent_metal((-4.0, -9.0, 0), 3.0, 3.2, V["steel"], rz=0.5)
        rubble((0, 0), 4.5, 8.0, 6, 0.5, 1.2, [V["char"], V["body2"]])
        for p in ((0, -3), (1, 2), (-1, -8)):
            flame((p[0], p[1], 4.5), 3.0, 1.4)
        smoke((0, -3, 6), n=6, h=13, r0=1.6, dark=0.1)
    if st == "hasar":
        tri_hole((0.5, -3.0, 3.0 + rt * 1.6), 1.3)
        patch((0, -2.5, 3.0 + rt * 1.7), 3.5, "#0c0a09", 2.0)
        smoke((0.5, -3, 3.0 + rt * 1.8), n=7, h=12, r0=1.6)
        flame((0.5, -3, 3.0 + rt * 1.7), 2.8, 1.1)


def build_yakit_dingil(st, name):
    """Dingilli (yari romork) yakit tankeri: cekici + 3 akslı oval tank romork, 5. teker. Sahada uzun; oyun icin kisaltilmis."""
    V = VP()
    L, W = 36.0, 7.2
    yk = st == "yikik"
    STATE["hit"] = (0.8, -4, 3)
    STATE["R"] = 12
    if yk:
        crater((0, -3, 0), 13)
        scorch((0, 0), 20)
    r, wd = 1.15, 1.1
    rear = (-12.0, -9.0, -6.0)     # romork 3 aks
    trac = (6.6, 10.0)             # cekici on aks + 1 arka aks (cekici)
    axs = list(rear) + [2.0, 6.5]
    for sx in (-1, 1):
        for i, y in enumerate(axs):
            if yk and sx == 1 and i == 1:
                continue
            truck_wheel(sx * (W / 2 - wd * 0.3), y, r, wd, V, sx)
        truck_wheel(sx * (W / 2 - wd * 0.3), 13.4, r, wd, V, sx)
    # cekici
    cab_y = 14.0
    bx((0, 7.0, 1.4), (W * 0.65, 14.0, 0.7), V["dark"], bev=0.1)
    bx((0, cab_y, 3.0), (W * 0.86, 5.0, 3.2), V["body"], bev=0.35)
    bx((0, cab_y + 2.2, 3.4), (W * 0.8, 0.6, 1.2), V["body2"], bev=0.2, rot=(0.25, 0, 0))
    bx((0, cab_y + 0.9, 4.65), (W * 0.72, 2.0, 0.14), V["glass"], bev=0.04, rot=(-0.28, 0, 0))
    bx((0, cab_y - 0.8, 4.75), (W * 0.8, 2.6, 0.18), V["light"], bev=0.1)
    bx((0, cab_y - 2.65, 3.4), (W * 0.7, 0.18, 1.2), V["glass"], bev=0.03)
    emblem(0, cab_y - 0.8, 4.95, 1.0, V)
    bx((0, 16.8, 1.3), (W * 0.9, 0.7, 0.8), V["body2"], bev=0.15)
    bx((0, 8.5, 2.3), (W * 0.52, 3.5, 0.8), V["body2"], bev=0.1)             # ust plaka
    cyl((0, 8.5, 2.75), 1.2, 0.2, "Z", V["steel"], seg=14)                  # 5. teker
    # romork tank (oval) + sasi
    bx((0, -4.0, 1.6), (W * 0.55, 21.0, 0.5), V["dark"], bev=0.08)
    rx, rz = 2.9, 2.6
    tcen = 3.2 + rz * 0.5
    cyl((0, -4.0, tcen), 1.0, 0.01, "Y", V["body"], seg=3)
    for k in range(2):
        pass
    # oval tank: silindir + yassilastirilmis
    bm = None
    cyl((0, -3.5, tcen), rz, 20.0, "Y", V["body"], seg=28)
    for k in range(7):
        yy = -3.5 - 10 + 20 * (k + 0.5) / 7
        cyl((0, yy, tcen), rz * 1.025, 0.18, "Y", V["steel"], seg=28)
    for ey in (-1, 1):
        cyl((0, -3.5 + ey * 9.9, tcen), rz * 1.03, 0.3, "Y", V["steel"], seg=28)
    for yy in (-9.0, -3.5, 2.0):
        cylb(0, yy, tcen + rz * 0.95, 0.75, 0.3, V["steel"], seg=14)
        cylb(0, yy, tcen + rz * 0.95 + 0.3, 0.45, 0.15, V["dark"], seg=12)
    bx((0, -3.5, tcen + rz * 0.98), (0.55, 17.0, 0.18), V["steel"], bev=0.02)
    for yy in (-12.5, 5.0):
        cyl((0, yy, tcen), rz * 1.03, 1.0, "Y", V["orange"], seg=28)
    bx((0, -14.5, 2.6), (W * 0.65, 1.2, 1.6), V["body2"], bev=0.18)          # arka vana kutusu
    for sx in (-1, 1):
        bx((sx * (rz + 0.3), -4.0, 2.4), (0.9, 6.0, 0.9), V["body2"], bev=0.08)
        bx((sx * (W / 2 - 0.3), -9.0, 1.9), (1.4, 8.0, 0.25), V["body2"], bev=0.06)
    if yk:
        with grp(T(8.5, 4.0, 0.3, rx=14, ry=-20, rz=40)):
            cyl((0, 0, 2.2), 2.2, 7.5, "Y", V["body"], seg=22)
        bent_metal((-4.5, -17.0, 0), 3.0, 3.2, V["steel"], rz=0.5)
        rubble((0, -2), 4.5, 12.0, 8, 0.5, 1.2, [V["char"], V["body2"]])
        for p in ((0, -4), (1, 2), (-1, -9)):
            flame((p[0], p[1], 5.0), 3.2, 1.5)
        smoke((0, -4, 6), n=6, h=13, r0=1.7, dark=0.1)
    if st == "hasar":
        tri_hole((0.5, -3.0, tcen + rz), 1.4)
        patch((0, -3.5, tcen + rz + 0.1), 3.6, "#0c0a09", 2.0)
        smoke((0.5, -3, tcen + rz + 0.3), n=7, h=12, r0=1.7)
        flame((0.5, -3, tcen + rz + 0.1), 2.8, 1.1)


def build_tren(st, name):
    """3 vagonluk yakit tren dizisi (kuzey-guney hatti), ray + traversler. Ray: 1.435 m ray araligi, vagon basina ~10 m (oyun olcegi)."""
    V = VP()
    yk = st == "yikik"
    WL = 27.0
    GAP = 1.6
    L = 3 * WL + 2 * GAP
    ys = [-(WL + GAP), 0.0, (WL + GAP)]
    STATE["hit"] = (0.8, 0, 3)
    STATE["R"] = 14
    ballast = mat("#6b655c", 1.0, var=0.5, scorch=False)
    sleeper = mat("#4a3a2c", 0.95, var=0.4, scorch=False)
    rail = mat("#7f7a73", 0.5, 0.6, var=0.3)
    bx((0, 0, 0.06), (6.4, L + 14, 0.14), ballast, bev=0.05)
    n = int((L + 14) / 1.5)
    for i in range(n):
        y = -(L + 14) / 2 + 0.75 + i * 1.5
        bx((0, y, 0.2), (5.4, 0.5, 0.22), sleeper, bev=0.03)
    for sx in (-1, 1):
        bx((sx * 1.6, 0, 0.4), (0.28, L + 14, 0.28), rail, bev=0.04)
    if yk:
        crater((0, -4, 0), 9)
        scorch((0, 0), 22)
    for wi, y in enumerate(ys):
        wreck = yk and wi != 0
        dead = yk and wi == 0
        yy = y
        r = 2.2
        col = V["body"]
        # boggi
        for by in (-9.5, 9.5):
            if dead and by == 9.5:
                continue
            bx((0, yy + by, 1.0), (4.8, 4.6, 0.8), V["dark"], bev=0.1)
            for sx in (-1, 1):
                for k in (-1.0, 1.0):
                    cyl((sx * 1.6, yy + by + k, 1.0), 0.7, 0.5, "X", V["steel"], seg=12)
        bx((0, yy, 1.8), (3.6, WL - 2.0, 0.5), V["dark"], bev=0.08)       # sasi
        # tank govdesi
        if dead:
            with grp(T(2.0, yy, 0.0, rx=6, rz=3)):
                cyl((0, 0, 4.0), 2.45, WL - 3.5, "Y", V["char"], seg=24)
            rubble((0, yy), 4.5, 12, 5, 0.5, 1.2, [V["char"], V["body2"]])
            flame((0.5, yy - 3, 4.5), 3.2, 1.5)
            flame((-0.5, yy + 4, 4.5), 2.6, 1.2)
            smoke((0, yy, 6), n=5, h=11, r0=1.5, dark=0.1)
            continue
        cyl((0, yy, 4.0), 2.45, WL - 3.5, "Y", col, seg=28)
        for k in range(7):
            cyl((0, yy - (WL - 3.5) / 2 + (WL - 3.5) * (k + 0.5) / 7, 4.0), 2.5, 0.16, "Y", V["steel"], seg=28)
        for ey in (-1, 1):
            cyl((0, yy + ey * (WL - 3.5) / 2, 4.0), 2.5, 0.3, "Y", V["steel"], seg=28)
        cyl((0, yy, 4.0), 2.51, 3.2, "Y", V["orange"], seg=28)
        bx((0, yy, 6.5), (0.8, WL - 6, 0.22), V["light"], bev=0.04)
        cylb(0, yy + 1.0, 6.4, 0.95, 0.4, V["steel"], seg=14)
        cylb(0, yy + 1.0, 6.8, 0.6, 0.14, V["dark"], seg=12)
        bx((0, yy - WL / 2 + 0.3, 5.0), (2.0, 0.3, 0.2), V["dark"], bev=0.04)
        bx((0, yy + WL / 2 - 0.1, 2.5), (1.2, 1.6, 0.9), V["dark"], bev=0.1)        # tampon
        bx((0, yy - WL / 2 + 0.1, 2.5), (1.2, 1.6, 0.9), V["dark"], bev=0.1)
        emblem(0, yy - 8.5, 6.75, 1.0, V)
        if wreck:                                    # hasarli bitisik vagonlar: yangin
            patch((0, yy, 6.5), 6.0, "#0c0a09", 2.0)
            flame((0, yy - 1, 6.5), 3.0, 1.3)
            smoke((0, yy, 6.6), n=6, h=12, r0=1.6, dark=0.1)
    if st == "hasar":
        for yy_ in (ys[1] - 4, ys[2] + 3):
            tri_hole((0.5, yy_, 6.5), 1.3)
            patch((0.5, yy_, 6.6), 4.2, "#0c0a09", 2.0)
            flame((0.5, yy_, 6.5), 2.6, 1.1)
        smoke((0.5, ys[1], 6.8), n=8, h=14, r0=1.8, dark=0.1)


# ======================= DEPO TANKI (yuzer catili) =======================
def build_depo_yc(st, name):
    V = VP()
    R = 13.0
    H = 6.0
    yk = st == "yikik"
    STATE["hit"] = (0, 0, 6)
    STATE["R"] = 15
    shell = mat("#7d8489", 0.7, 0.15, var=0.4)
    shell2 = mat("#6a7176", 0.7, 0.15, var=0.4)
    deck = mat("#9aa0a4", 0.7, 0.2, var=0.45)
    oil = mat("#14100d", 0.2, 0.0, var=0.1, scorch=False)
    if yk:
        crater((0, 0, 0), R * 1.0)
        scorch((0, 0), R * 1.6)
    # cekirdek: kabuk halkasi (yukseltilmis), 3 renkte seritler
    ring = int(1)
    nseg = 8
    a_start = 0
    def shell_ring(zlo, zhi, m, a0=0.0, a1=2 * math.pi, n=48, rr=R):
        def fn(u, v):
            a = a0 + (a1 - a0) * u
            return (math.cos(a) * rr, math.sin(a) * rr, zlo + (zhi - zlo) * v)
        surf(n, 2, fn, m, smooth=True, name="shell")
        def fi(u, v):
            a = a0 + (a1 - a0) * u
            return (math.cos(a) * (rr - 0.18), math.sin(a) * (rr - 0.18), zlo + (zhi - zlo) * v)
        surf(n, 2, fi, V["dark"], smooth=True, name="shell_i")
    if not yk:
        shell_ring(0.0, H * 0.34, shell2)
        shell_ring(H * 0.34, H * 0.67, shell)
        shell_ring(H * 0.67, H, shell2)
        # ust ruzgar kirisi (kat halkasi) + dis halka
        cyl((0, 0, H + 0.02), R + 0.25, 0.2, "Z", V["steel"], seg=48, r2=R + 0.25)
        cyl((0, 0, H - 0.15), R + 0.35, 0.3, "Z", V["light"], seg=48)
        # icerideki yuzer cati (hasar: eğik, ok: duz)
        tilt = 0.0 if st == "ok" else 0.10
        zr = H - (1.0 if st == "ok" else 1.6)
        with grp(T(0, 0, 0, rx=math.degrees(tilt) * 0.5, ry=math.degrees(tilt) * 0.8, pivot=(0, 0, zr))):
            cyl((0, 0, zr), R - 0.6, 0.35, "Z", deck, seg=48)
            cyl((0, 0, zr + 0.3), R - 1.1, 0.1, "Z", V["light"], seg=48)
            for k in range(14):                                  # duba (ponton) halkasi
                a = 2 * math.pi * k / 14
                bx((math.cos(a) * (R - 1.7), math.sin(a) * (R - 1.7), zr + 0.4), (2.8, 1.5, 0.45), V["steel"], rot=(0, 0, a + math.pi / 2), bev=0.1)
            for k in range(9):                                   # destek ayaklari/duba paneli
                a = 2 * math.pi * k / 9 + 0.2
                bx((math.cos(a) * (R * 0.48), math.sin(a) * (R * 0.48), zr + 0.45), (1.5, 1.5, 0.5), V["dark"], bev=0.1)
            cylb(2.5, -3, zr + 0.3, 1.5, 0.3, V["dark"], seg=16)    # cati tahliye
            cylb(-5, 4, zr + 0.3, 1.2, 0.3, V["steel"], seg=16)
            cylb(-2, -6, zr + 0.3, 0.8, 0.4, V["steel"], seg=12)
            emblem(-1.0, 0.5, zr + 0.4, 3.8, V)
            # yuvarlanan merdiven (kenardan merkeze), ustten gorunur
            beam((R - 0.6, 0.0, H + 0.4), (R * 0.25, -1.5, zr + 0.6), 0.2, V["steel"], seg=5)
            beam((R - 0.6, 0.9, H + 0.4), (R * 0.25, -0.6, zr + 0.6), 0.2, V["steel"], seg=5)
            for k in range(8):
                t = (k + 0.5) / 8
                bx((R - 0.6 + (R * 0.25 - R + 0.6) * t, 0.45 - 1.05 * t, H + 0.4 + (zr + 0.6 - H - 0.4) * t), (0.15, 1.2, 0.1), V["steel"], bev=0.01)
        # spiral merdiven (dis, sag taraf)
        for k in range(30):
            a = -0.5 + k * 0.045
            z = 0.3 + k * (H - 0.4) / 30
            bx((math.cos(a) * (R + 1.0), math.sin(a) * (R + 1.0), z), (1.2, 1.5, 0.14), V["light"], rot=(0, 0, a + math.pi / 2), bev=0.02)
        cyl((R + 1.0, 0, H / 2), 0.18, H, "Z", V["steel"], seg=6)
        # kopuk odasi, borular
        for a in (2.2, 3.6, 5.2):
            bx((math.cos(a) * (R + 0.35), math.sin(a) * (R + 0.35), H - 0.9), (1.4, 1.4, 1.2), V["orange"], rot=(0, 0, a), bev=0.12)
        cyl((-R - 1.0, -3.0, 0.6), 0.45, 6.0, "Y", V["steel"], seg=10)
        bx((-R - 1.6, -6.2, 0.35), (1.6, 1.6, 0.7), V["dark"], bev=0.1)
        # dis boru sehpasi
        for sx in (-1,):
            beam((-R - 0.9, 2.0, 0.5), (-R - 4.6, 6.0, 0.5), 0.4, V["steel"], seg=8)
    else:
        # yikik: yanmis/catlak kabuk, cokmus cati, yanik yagi havuzu
        shell_ring(0.0, 1.6, shell2, 0.0, 2 * math.pi)
        shell_ring(1.6, H * 0.8, shell2, 0.3, 2.3)
        shell_ring(1.6, H * 0.45, shell, 3.9, 5.7)
        shell_ring(0.0, 0.9, V["char"], 2.3, 3.9)
        cyl((0, 0, 0.7), R - 0.8, 0.3, "Z", oil, seg=40)
        with grp(T(0, 0, 0, rx=7, ry=-9, pivot=(0, 0, 1.0))):
            cyl((0, 0, 1.0), R - 1.8, 0.4, "Z", deck, seg=40)
            emblem(-1.0, 0.5, 1.3, 3.4, V)
        bent_metal((R * 0.5, -R * 0.2, 0.8), 4.0, 5.0, V["steel"], rz=0.9, bend=1.1)
        rubble((0, 0), R * 0.8, R * 0.8, 9, 0.6, 1.5, [V["char"], V["body2"], V["rust"]])
        for p in ((-4, 3), (3, -4), (6, 5), (-6, -5), (0, 0)):
            flame((p[0], p[1], 1.2), 4.0 + (p[0] % 3), 1.8)
        smoke((0, 0, 4), n=9, h=20, r0=2.4, drift=(0.05, 0.6), dark=0.1)
    if st == "hasar":
        # kenar mühür yangini (halka ates), duman
        for a in (0.4, 1.0, 1.7, 2.5, 3.3):
            flame((math.cos(a) * (R - 1.2), math.sin(a) * (R - 1.2), H - 0.6), 3.0, 1.2)
        patch((R * 0.3, R * 0.2, H - 0.4), 5.0, "#0c0a09", 2.0)
        scorch((0, 0), R * 1.35, z=0.02)
        smoke((R * 0.2, 0, H + 0.2), n=8, h=16, r0=2.2, drift=(0.05, 0.55), dark=0.1)


# ======================= RAFINERI PARCALARI =======================
def pipe_run(p0, p1, r, m):
    return beam(p0, p1, r, m, seg=8)


def build_ref_kolon(st, name):
    """Damitma kolonu grubu: 2 uzun kolon + kucuk ayirici, borular, platformlar, merdiven kafesi."""
    V = VP()
    yk = st == "yikik"
    STATE["hit"] = (0, 0, 8)
    STATE["R"] = 12
    cm = mat("#8d9398", 0.55, 0.3, var=0.35)
    cm2 = mat("#6f767b", 0.6, 0.3, var=0.35)
    if yk:
        crater((0, 0, 0), 8)
        scorch((0, 0), 14)
    bx((0, 0, 0.3), (24, 14, 0.6), mat("#6b6a62", 1.0, var=0.5, scorch=False), bev=0.1)      # beton plak
    cols = [(-5.5, 1.0, 2.2, 22.0), (3.2, 1.0, 1.8, 18.0), (9.0, -1.5, 1.2, 9.0)]
    for i, (x, y, r, h) in enumerate(cols):
        if yk and i == 0:
            cylb(x, y, 0.6, r, h * 0.28, cm2, seg=20)
            with grp(T(0, 0, 0, rx=-80, rz=-30, pivot=(x, y, 0.6 + h * 0.28))):
                cylb(x, y, 0.6 + h * 0.28, r, h * 0.72, cm, seg=20)
            continue
        cylb(x, y, 0.6, r, h, cm if i % 2 == 0 else cm2, seg=24)
        sph((x, y, 0.6 + h), (r, r, r * 0.7), cm, seg=16)
        for k in range(1, int(h / 4)):                               # takviye halkalari / platformlar
            zz = 0.6 + k * 4.0
            cyl((x, y, zz), r * 1.05, 0.2, "Z", V["steel"], seg=24)
            cyl((x, y, zz + 0.1), r + 1.0, 0.12, "Z", V["dark"], seg=20, r2=r + 1.0)
        cyl((x, y - r - 0.5, 0.6 + h / 2), 0.15, h, "Z", V["steel"], seg=5)
        bx((x + r + 0.3, y, 0.6 + h * 0.5), (0.4, 0.4, h * 0.8), V["body2"], bev=0.05)
        if i == 0:
            emblem(x, y, 0.6 + h + r * 0.7, 1.5, V)
        else:
            cyl((x, y, 0.6 + h + r * 0.68), 0.2, 2.0, "Z", V["steel"], seg=6)
    # borular
    pr = V["steel"]
    pipe_run((-5.5, 3.5, 17.0), (3.2, 2.5, 15.0), 0.45, pr)
    pipe_run((3.2, 3.0, 12.0), (9.0, 0.0, 8.0), 0.35, pr)
    pipe_run((-3.0, -2.0, 2.0), (9.0, -3.0, 2.0), 0.45, V["rust"])
    pipe_run((-3.0, 2.5, 4.0), (7.0, 2.5, 4.0), 0.35, V["orange"])
    for k in range(5):
        bx((-8.5 + k * 4.5, -4.8, 1.3), (1.6, 1.0, 1.4), V["body2"], bev=0.12)       # pompalar
    cylb(-9.5, 4.8, 0.6, 1.2, 5.0, V["body"], seg=14)                                   # yan kap
    if yk:
        rubble((0, 0), 9, 5, 9, 0.6, 1.6, [V["char"], V["body2"], V["rust"]])
        for p in ((-5.5, 1.0), (3.2, 1.0), (9, -1.5)):
            flame((p[0], p[1], 1.0), 4.5, 1.8)
        smoke((-3, 1, 5), n=8, h=18, r0=2.0, dark=0.1)
    if st == "hasar":
        tri_hole((-3.2, 1.0, 12.0), 1.2)
        flame((-3.2, 1.0, 12.4), 3.2, 1.3)
        patch((3.2, 1.0, 14.0), 3.4, "#0c0a09", 1.8)
        smoke((-3.2, 1.0, 13), n=8, h=15, r0=1.6)
        scorch((0, 0), 12, z=0.7)


def build_ref_flare(st, name):
    """Mesale kulesi: ince dikme, ust meşale ucu (ok: kucuk alev + duman), baglantilar."""
    V = VP()
    yk = st == "yikik"
    STATE["hit"] = (0, 0, 8)
    STATE["R"] = 8
    if yk:
        crater((0, 0, 0), 5)
    bx((0, 0, 0.3), (10, 10, 0.6), mat("#6b6a62", 1.0, var=0.5, scorch=False), bev=0.1)
    H = 28.0
    if not yk:
        cylb(0, 0, 0.6, 0.9, H, mat("#8a9096", 0.5, 0.4, var=0.3), seg=14, r2=0.5)
        for k in range(1, 7):
            cyl((0, 0, 0.6 + k * 4.0), 1.0, 0.2, "Z", V["steel"], seg=14)
        for a in (0.5, 2.6, 4.7):
            xx, yy = math.cos(a) * 5.5, math.sin(a) * 5.5
            beam((xx, yy, 0.6), (0, 0, 0.6 + H * 0.7), 0.1, V["dark"], seg=4)          # dengeleme halatlari
        cylb(0, 0, 0.6 + H, 0.7, 1.6, V["steel"], seg=12)
        cyl((0, 0, 0.6 + H + 2.0), 1.0, 0.8, "Z", V["dark"], seg=10, r2=0.6)
        emblem(0, 0, 0.7, 2.6, V)
        fl = 3.0 if st == "ok" else 4.0
        flame((0, 0, 0.6 + H + 2.4), fl, 1.0)
        if st == "hasar":
            smoke((0, 0, H * 0.7), n=7, h=12, r0=1.2)
            patch((0, 0, 3.0), 3.0, "#0c0a09", 1.8)
    else:
        rubble((0, 0), 2.2, 2.2, 5, 0.4, 1.0, [V["char"], V["steel"]])
        with grp(T(0, 0, 0.9, rx=-92, rz=25)):
            cylb(0, 0, 0.0, 0.9, H * 0.6, mat("#6a7176", 0.5, 0.4, var=0.3), seg=12, r2=0.6)
        flame((0, 0, 1.0), 3.0, 1.2)
        smoke((0, 0, 4), n=5, h=10, r0=1.5, dark=0.12)


def build_ref_kure(st, name):
    """Kure tanklari: 3 kuresel LPG tanki + borulu kaide."""
    V = VP()
    yk = st == "yikik"
    STATE["hit"] = (0, 0, 6)
    STATE["R"] = 12
    sm = mat("#a7adb1", 0.35, 0.5, var=0.3)
    bx((0, 0, 0.3), (36, 16, 0.6), mat("#6b6a62", 1.0, var=0.5, scorch=False), bev=0.1)
    pos = [(-10.5, 0.5, 5.0), (0.0, 0.5, 5.0), (10.5, 0.5, 5.0)]
    if yk:
        crater((0, 0, 0), 9)
        scorch((0, 0), 20)
    for i, (x, y, r) in enumerate(pos):
        if yk and i == 1:
            rubble((x, y), 5, 5, 7, 0.6, 1.5, [V["char"], V["steel"]])
            flame((x, y, 1), 4.5, 2.0)
            continue
        for k in range(6):                                  # ayaklar
            a = 2 * math.pi * k / 6
            cyl((x + math.cos(a) * r * 0.75, y + math.sin(a) * r * 0.75, r * 0.7), 0.28, r * 1.4, "Z", V["dark"], seg=6)
        sph((x, y, r * 1.5), r, sm, seg=24)
        cyl((x, y, r * 1.5), r * 1.0, 0.25, "Z", V["steel"], seg=32)           # ekvator seridi
        cyl((x, y, r * 2.4), r * 0.0001 + 0.8, 0.5, "Z", V["steel"], seg=10)
        cylb(x, y, r * 2.5 - 0.1, 0.9, 0.5, V["dark"], seg=12)
        bx((x + r * 0.3, y - r * 0.2, r * 2.45), (r * 0.9, 0.5, 0.14), V["light"], bev=0.02, rot=(0, 0, 0.5))
        if i == 0:
            emblem(x - r * 0.2, y + r * 0.2, r * 2.45, 1.6, V)
    pipe_run((-10.5, -6.5, 1.0), (10.5, -6.5, 1.0), 0.5, V["orange"])
    pipe_run((-10.5, -5.0, 0.9), (10.5, -5.0, 0.9), 0.4, V["steel"])
    for x in (-10.5, 0, 10.5):
        pipe_run((x, -6.5, 1.0), (x, -2.0, 3.0), 0.35, V["steel"])
    if st == "hasar":
        tri_hole((-10.5, 0.5, 11), 1.5, n=8)
        flame((-10.5, 0.5, 11.2), 3.5, 1.4)
        smoke((-10.5, 0.5, 11.0), n=8, h=15, r0=1.8)
        patch((-10.5, 0.5, 10.6), 4.0, "#0c0a09", 1.8)


def build_ref_boru(st, name):
    """Boru rafı: uzun boru koprusu (doğu-batı), 4 boru, cerceveler, vana grubu."""
    V = VP()
    yk = st == "yikik"
    STATE["hit"] = (0, 0, 4)
    STATE["R"] = 10
    L = 34.0
    if yk:
        crater((2, 0, 0), 6)
        scorch((0, 0), 12)
    for k in range(5):
        x = -L / 2 + 2 + k * (L - 4) / 4
        if yk and k in (2, 3):
            continue
        for sx in (-1, 1):
            bx((x, sx * 3.5, 2.4), (0.7, 0.7, 4.8), V["body2"], bev=0.06)
        bx((x, 0, 4.9), (1.0, 8.0, 0.5), V["body"], bev=0.08)
        bx((x, 0, 4.4), (0.3, 0.3, 0.9), V["dark"], bev=0.02)
    cols = (V["steel"], V["orange"], V["rust"], V["body"])
    for j, y in enumerate((-2.4, -0.8, 0.8, 2.4)):
        brk = yk
        if not brk:
            beam((-L / 2, y, 5.5), (L / 2, y, 5.5), 0.5, cols[j], seg=10)
            for k in range(8):
                xx = -L / 2 + 2 + k * 4.2
                cyl((xx, y, 5.5), 0.62, 0.25, "X", V["dark"], seg=10)
        else:
            beam((-L / 2, y, 5.5), (-L * 0.1, y, 5.5 - j * 0.2), 0.5, cols[j], seg=10)
            beam((L * 0.12, y, 4.0), (L / 2, y, 3.0 - j * 0.3), 0.5, cols[j], seg=10)
            beam((-L * 0.1, y, 5.3), (0, y + 0.5, 1.0), 0.5, cols[j], seg=10)
    cylb(-5, 5.5, 0.0, 0.9, 1.1, V["steel"], seg=14)
    for k in range(3):                                        # vana kolu
        x = -9 + k * 9
        cyl((x, 5.2, 6.4), 0.9, 0.18, "Z", V["orange"], seg=12)
        bx((x, 5.2, 6.0), (0.25, 0.25, 0.9), V["steel"], bev=0.02)
    emblem(10.5, 0.0, 6.2, 1.3, V)
    if yk:
        rubble((0, 0), 6, 4, 7, 0.5, 1.2, [V["char"], V["rust"], V["steel"]])
        flame((0, 0, 1.0), 3.5, 1.5)
        smoke((0, 0, 3), n=5, h=11, r0=1.4, dark=0.12)
    if st == "hasar":
        flame((-1.5, 0, 6.0), 3.0, 1.2)
        patch((-1.5, 0, 6.1), 3.6, "#0c0a09", 1.8)
        smoke((-1.5, 0, 6.5), n=7, h=12, r0=1.5)


# ======================= KAYIT =======================
def ent(fn, canvas, size, hit, hp, expl, pts, cat, gercek, on_water=False, center=(0, 0), ppu=6.4, tilt=TILT, **kw):
    return dict(fn=fn, canvas=canvas, center=center, size=size, hit=hit, hp=hp, expl=expl, pts=pts, cat=cat, gercek=gercek,
                su=on_water, ppu=ppu, tilt=tilt, ground="grass", **kw)


REG = {
    "tank_hafif": ent(build_tank, (160, 224), (8.4, 17.0), 8, 45, "kucuk", 120, "tank", "hafif tank/IFV (BMP-3, Stryker sinifi)", turret=True),
    "tank_orta": ent(build_tank, (192, 288), (9.6, 18.4), 9.5, 80, "kucuk", 180, "tank", "orta tank (T-72, Leopard 1 sinifi)", turret=True),
    "tank_agir": ent(build_tank, (224, 320), (10.0, 21.0), 11, 140, "buyuk", 320, "tank", "agir tank (M1 Abrams, Leopard 2, Challenger sinifi)", turret=True),
    "ucaksavar_ozyurur": ent(build_aa, (192, 256), (9.6, 18.0), 9, 55, "kucuk", 200, "ucaksavar", "kendi yurur ucaksavar (ZSU-23-4, Gepard sinifi)", turret=True),
    "sam_rampa": ent(build_sam, (192, 288), (9.6, 20.0), 10, 60, "buyuk", 260, "fuze", "SAM rampasi (SA-6 Kub / Patriot sinifi, paletli TEL)", turret=True),
    "obus": ent(build_obus, (224, 352), (10.0, 21.0), 10.5, 90, "buyuk", 260, "topcu", "kendi yurur obus 155/152 mm (M109, 2S19 sinifi)", turret=True),
    "zpt": ent(build_zpt, (192, 256), (7.6, 19.0), 8, 45, "kucuk", 90, "tank", "zirhli personel tasiyici 8x8 (BTR-80, Stryker sinifi)", turret=True),
    "yakit_kamyon": ent(build_yakit_kamyon, (160, 288), (7.4, 23.0), 9, 45, "yakit", 160, "arac", "cok aksli (8x8) yakit tanker kamyonu (Ural/KrAZ sinifi)"),
    "yakit_dingil": ent(build_yakit_dingil, (160, 320), (7.2, 36.0), 10, 55, "yakit", 200, "arac", "dingilli yari romork yakit tankeri (cekici + 3 akslı tanker)", center=(0, -2)),
    "tren_yakit": ent(build_tren, (128, 640), (6.4, 88.0), 18, 160, "yakit", 450, "tren", "tren yakit vagon dizisi (3 vagon, ray)", ),
    "depo_yuzer_cati": ent(build_depo_yc, (256, 256), (28.0, 28.0), 15, 220, "yakit", 420, "yapi", "petrol depolama tanki, yuzer catili (dis yuzer cati, d~26 birim)"),
    "rafineri_kolon": ent(build_ref_kolon, (192, 256), (24.0, 14.0), 12, 200, "yakit", 380, "yapi", "rafineri damitma kolonlari grubu", center=(0, 3)),
    "rafineri_flare": ent(build_ref_flare, (96, 224), (10.0, 10.0), 6, 90, "yakit", 200, "yapi", "rafineri mesale kulesi (flare)", center=(0, 3)),
    "rafineri_kure": ent(build_ref_kure, (256, 224), (36.0, 16.0), 13, 180, "yakit", 350, "yapi", "rafineri kuresel LPG tanklari (3)", center=(0, 3)),
    "rafineri_boru": ent(build_ref_boru, (256, 128), (34.0, 8.0), 8, 70, "yakit", 150, "yapi", "rafineri boru rafi / boru koprusu", center=(0, 2)),
}


# ======================= render akisi =======================
def project(p, w, h):
    return WO.project(p, w, h)


def render_obj(REGd, name, out, samples, prev, bg_ground=None):
    R = REGd[name]
    cw, ch = R["canvas"]
    cx, cy = R["center"]
    tilt = R["tilt"]
    WO.PPU = R["ppu"]
    ppu = R["ppu"]
    os.makedirs(os.path.join(out, "_meta"), exist_ok=True)
    os.makedirs(os.path.join(out, "_preview"), exist_ok=True)
    meta = {"ad": name, "dosyalar": {}, "bbox_px": {}}
    for st in STATES:
        WO.reset(st, name, samples)
        STATE["half"] = min(cw, ch) / 2.0 / ppu - 0.8
        STATE["cx"], STATE["cy"] = cx, cy
        STATE["hw"], STATE["hh"] = cw / 2.0 / ppu, ch / 2.0 / ppu
        R["fn"](st, name)
        P = WO.PARTS
        has_t = bool(P["barrel"])
        WO.aim(cx, cy, 0.0, cw, ch, tilt)
        path = os.path.join(out, "%s_%s.png" % (name, st))
        WO.render(path)
        bb, touch = WO.alpha_bbox(path)
        meta["dosyalar"][st] = os.path.basename(path)
        meta["bbox_px"][st] = bb
        if touch:
            print("UYARI: %s %s kadraj kenarina degiyor %s" % (name, st, bb))
        if st == "ok":
            meta["capa_px"] = WO.project((0, 0, 0), cw, ch)
        if has_t and st in ("ok", "hasar"):
            piv = META["pivot"]
            if st == "ok":
                reach = META["reach"]
                bs = int(math.ceil(2 * (reach + 1.0) * ppu / 8.0) * 8)
                meta["kule_canvas_px"] = [bs, bs]
                meta["kule_pivot_px"] = WO.project(piv, cw, ch)
                meta["kule_uzunluk_birim"] = round(reach, 1)
            bs = meta["kule_canvas_px"][0]
            for o in P["barrel"]:
                o.hide_render = True
            WO.aim(cx, cy, 0.0, cw, ch, tilt)
            gp = os.path.join(out, "%s_govde_%s.png" % (name, st))
            WO.render(gp)
            meta["dosyalar"]["govde_" + st] = os.path.basename(gp)
            for o in P["barrel"]:
                o.hide_render = False
            for o in P["body"]:
                o.hide_render = True
            WO.aim(piv[0], piv[1], piv[2], bs, bs, tilt)
            kp = os.path.join(out, "%s_kule%s.png" % (name, "" if st == "ok" else "_hasar"))
            WO.render(kp)
            meta["dosyalar"]["kule" if st == "ok" else "kule_hasar"] = os.path.basename(kp)
            for o in P["body"]:
                o.hide_render = False
        if prev:
            for o in P["barrel"] + P["body"]:
                o.hide_render = False
            if not R["su"]:
                bpy.ops.mesh.primitive_plane_add(size=500, location=(cx, cy, -0.06))
                pl = bpy.context.active_object
                pl.is_shadow_catcher = True
            WO.SC.cycles.samples = max(8, samples // 2)
            WO.aim(cx, cy, 0.0, cw, ch, tilt)
            WO.render(os.path.join(out, "_preview", "%s_%s.png" % (name, st)))
    meta.update({k: v for k, v in R.items() if k != "fn"})
    json.dump(meta, open(os.path.join(out, "_meta", name + ".json"), "w"), indent=1, default=str)
    print("TAMAM", name)


def sheet(out, metas, states=STATES, maxw=1500, extra_cells=None):
    cells = []
    for gi, m in enumerate(metas):
        for st in states:
            pv = os.path.join(out, "_preview", "%s_%s.png" % (m["ad"], st))
            if os.path.exists(pv):
                cells.append((gi, WO._img_arr(pv), m["ground"] if not m.get("su") else "water", m["ad"] + st))
        if extra_cells:
            for pth in extra_cells(m):
                if os.path.exists(pth):
                    cells.append((gi, WO._img_arr(pth), "water" if m.get("su") else m["ground"], pth))
    rows, cur, curw = [], [], 0
    for c in cells:
        w = c[1].shape[1] + 4
        if curw + w > maxw and cur:
            rows.append(cur)
            cur, curw = [], 0
        cur.append(c)
        curw += w
    if cur:
        rows.append(cur)
    H = sum(max(c[1].shape[0] for c in r) + 4 for r in rows)
    W = max(sum(c[1].shape[1] + 4 for c in r) for r in rows)
    sh = WO._bg("grass", H, W, 1) * 0.55
    y = 0
    for r in rows:
        rh = max(c[1].shape[0] for c in r)
        x = 0
        for (gi, a, ground, tag) in r:
            h, w = a.shape[:2]
            bg = WO._bg(ground, h, w, zlib.crc32(tag.encode()) & 0xffff)
            al = a[..., 3:4]
            comp = bg * (1 - al) + a[..., :3] * al
            comp[0, :, :] *= 0.6
            comp[-1, :, :] *= 0.6
            comp[:, 0, :] *= 0.6
            comp[:, -1, :] *= 0.6
            sh[y:y + h, x:x + w] = comp
            x += w + 4
        y += rh + 4
    img = bpy.data.images.new("sheet", W, H, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    rgba = np.ones((H, W, 4), np.float32)
    rgba[..., :3] = np.clip(sh, 0, 1)
    img.pixels.foreach_set(rgba[::-1].ravel())
    img.filepath_raw = os.path.join(out, "sheet.jpg")
    img.file_format = "JPEG"
    img.save()
    print("SHEET", W, H, "satir", len(rows), "nesne", len(metas))


def manifest(out, REGd, fname, extra_notes):
    items, metas = [], []
    for n in REGd:
        pth = os.path.join(out, "_meta", n + ".json")
        if not os.path.exists(pth):
            continue
        m = json.load(open(pth))
        metas.append(m)
        cw, ch = m["canvas"]
        d = m["dosyalar"]
        it = {
            "ad": m["ad"], "gercek_sinif": m["gercek"], "kategori": m["cat"], "dosyalar": d,
            "boyut_px": {"w": cw, "h": ch}, "px_per_birim": m["ppu"],
            "boyut_birim": {"genislik": m["size"][0], "uzunluk": m["size"][1]},
            "capa_px": [round(v, 1) for v in m["capa_px"]],
            "capa_aciklama": "nesne yer-merkezi (0,0,0) pikseli; ekran konumu = dunya konumu - capa. Nesne +Y (yukari) bakar.",
            "kamera_egim_derece": m["tilt"], "vurma_yaricapi_birim": m["hit"], "can": m["hp"], "patlama": m["expl"],
            "puan_onerisi": m["pts"], "su_ustunde_mi": bool(m["su"]), "icerik_bbox_px": m["bbox_px"],
        }
        if "kule_pivot_px" in m:
            it["kule"] = {"pivot_px_govde_icinde": [round(v, 1) for v in m["kule_pivot_px"]], "canvas_px": m["kule_canvas_px"],
                          "uzunluk_birim": m["kule_uzunluk_birim"],
                          "not": "kule sprite'i pivot canvas merkezinde; yukari (+Y) bakar, pivot etrafinda dondur. Govde icin <ad>_govde_ok|hasar.png (kulesiz) ustune ciz. yikik halinde kule yok (tam sprite kullan)."}
        items.append(it)
    json.dump({"surum": 1, "px_per_birim_varsayilan": 6.4, "notlar": extra_notes, "nesneler": items},
              open(os.path.join(out, fname), "w"), indent=1, ensure_ascii=False)
    return metas


def run(REGd, out, fname, notes, a, water=False):
    fast = "--fast" in a
    names = [x for x in a if not x.startswith("--")]
    for x in a:
        if x.startswith("--out="):
            out = x[6:]
    os.makedirs(out, exist_ok=True)
    if "--only-final" not in a:
        for n in (names or list(REGd)):
            render_obj(REGd, n, out, 8 if fast else SAMPLES, "--no-prev" not in a)
    if "--no-final" not in a:
        WO.reset("ok", "sheet", 8)
        metas = manifest(out, REGd, fname, notes)
        sheet(out, metas)


NOTES = {
    "genel": "Tum yer araclari 6.4 px/birim (256 px = 40 birim). 'ok' hasarsiz, 'hasar' dumanli/yanik, 'yikik' enkaz+krater (seffaf). Arac +Y (yukari) bakar; ground shadow sprite'a pisirilmemis (oyun kendi golgesini cizer).",
    "kule": "Tank/ucaksavar/SAM/obus/ZPT: <ad>_ok.png tam sprite (kule one bakar). Doner kule icin <ad>_govde_ok|hasar.png (kulesiz) + <ad>_kule[_hasar].png (pivot=canvas merkezi) kullan.",
    "olcek": "Arac boyutlari ~2.6 birim/metre (tank govdesi ~7 m = 18 birim). Tren/dingilli tanker oyun icin kisaltilmistir.",
    "patlama": "kucuk | buyuk | yakit (yakit = sarj/zincir patlama + yanik leke)",
}

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    run(REG, OUT, "vehicles_manifest.json", NOTES, argv)
