# -*- coding: utf-8 -*-
"""SkyIRS uzun harita zeminleri (6 bolge, dikey serit, dikissiz).

Kullanim:
  tools/blender/run_blender.sh tools/blender/terrain.py                 # 6 harita, tam cozunurluk
  tools/blender/run_blender.sh tools/blender/terrain.py -- --maps 1 3   # secili haritalar
  tools/blender/run_blender.sh tools/blender/terrain.py -- --sc 4 --out /tmp/x   # hizli onizleme (1/4)

Yontem: heightfield + biyom albedosu tamamen KOORDINAT TABANLI (global piksel x,y -> deterministik tohumlu
gurultu), 12 parca (960x540) halinde uretilir, golge/isik her parcada komsu satirlarla (pad) hesaplanir
=> parcalar arasi dikis yok. Blender yalniz PNG/JPG yazmak icin (bpy.data.images) ve numpy icin kullanilir.
Isik: ust-soldan sert gunes (egim + yayilan golge). 1 dunya birimi = 2 px; y=0 serit UCU (boss), y artinca BASLANGIC.
"""
import sys, os, json, math, time
import numpy as np

f32 = np.float32
W, HT, CH = 960, 6480, 540
HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'blender_out', 'maps')
ALT_TAN = math.tan(math.radians(36))

# ortak renk derecelendirme (style/palette.json ile ayni; harmony.py ayni formulu sprite'lara uygular)
GRADE = dict(exposure=1.23, shadow_tint=[0.93, 0.98, 1.09], light_tint=[1.05, 1.0, 0.92], split_lo=0.12, split_hi=0.62,
             contrast=0.30, saturation=1.10, gamma=1.16, lift=0.012)
_PJ = os.path.join(ROOT, 'blender_out', 'style', 'palette.json')
if os.path.exists(_PJ):
    try:
        GRADE.update(json.load(open(_PJ)).get('grade', {}))
    except Exception:
        pass


def grade(col, g=None):
    """Hafif LUT: golge mavi / isik sicak (split-tone) + pozlama (yumusak omuz) + S-egrisi + doygunluk."""
    g = g or GRADE
    col = np.clip(col, 0, 4) * g['exposure']
    col = np.where(col > 0.82, 0.82 + 0.18 * np.tanh((col - 0.82) / 0.18), col)
    lum = (col * np.array([0.3, 0.59, 0.11], f32)).sum(-1, keepdims=True)
    t = sstep(g['split_lo'], g['split_hi'], lum)
    col = col * (np.array(g['shadow_tint'], f32) * (1 - t) + np.array(g['light_tint'], f32) * t)
    col = np.clip(col, 0, 1)
    col = col * col * (3 - 2 * col) * g['contrast'] + col * (1 - g['contrast'])
    lum = (col * np.array([0.3, 0.59, 0.11], f32)).sum(-1, keepdims=True)
    col = np.clip(lum + (col - lum) * g['saturation'], 0, 1)
    return np.clip(col + g['lift'], 0, 1) ** (1.0 / g['gamma'])


# ----------------------------------------------------------------- gurultu
def _h(ix, iy, seed):
    a = np.asarray(ix).astype(np.int64).astype(np.uint32)
    b = np.asarray(iy).astype(np.int64).astype(np.uint32)
    n = a * np.uint32(374761393) + b * np.uint32(668265263) + np.uint32((seed * 2246822519 + 1013904223) % (2 ** 32))
    n = (n ^ (n >> np.uint32(13))) * np.uint32(1274126177)
    n = n ^ (n >> np.uint32(16))
    return (n & np.uint32(0xFFFFFF)).astype(f32) * f32(1.0 / 16777216.0)


def vnoise(x, y, seed):
    xi = np.floor(x); yi = np.floor(y)
    fx = (x - xi).astype(f32); fy = (y - yi).astype(f32)
    u = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
    v = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    a = _h(xi, yi, seed); b = _h(xi + 1, yi, seed); c = _h(xi, yi + 1, seed); d = _h(xi + 1, yi + 1, seed)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def fbm(x, y, seed, octv=5, gain=0.5):
    a = 1.0; s = 0; n = 0.0
    for o in range(octv):
        s = s + a * vnoise(x, y, seed + o * 17)
        n += a; a *= gain
        x, y = (x * 0.8 - y * 0.6) * 2.0 + 31.7, (x * 0.6 + y * 0.8) * 2.0 - 17.3
    return s / n


def ridged2(x, y, seed, octv=5, gain=0.5, pw=1.0):
    """Keskin sirtli (V-kret) gurultu: pw=1 => ridged()'in yuvarlak karesi yerine keskin hatlar."""
    a = 1.0; s_ = 0; n = 0.0
    x, y = x * 0.8776 - y * 0.4794 + 3.3, x * 0.4794 + y * 0.8776 - 5.1
    for o in range(octv):
        r = 1.0 - np.abs(2.0 * vnoise(x, y, seed + o * 23) - 1.0)
        s_ = s_ + a * (r ** pw)
        n += a; a *= gain
        x, y = (x * 0.8 - y * 0.6) * 2.0 + 11.3, (x * 0.6 + y * 0.8) * 2.0 + 7.1
    return s_ / n


def ridged(x, y, seed, octv=5, gain=0.5):
    a = 1.0; s = 0; n = 0.0
    x, y = x * 0.8776 - y * 0.4794 + 3.3, x * 0.4794 + y * 0.8776 - 5.1
    for o in range(octv):
        r = 1.0 - np.abs(2.0 * vnoise(x, y, seed + o * 23) - 1.0)
        s = s + a * r * r
        n += a; a *= gain
        x, y = (x * 0.8 - y * 0.6) * 2.0 + 11.3, (x * 0.6 + y * 0.8) * 2.0 + 7.1
    return s / n


def worley(x, y, seed):
    xi = np.floor(x); yi = np.floor(y)
    f1 = np.full(np.broadcast(x, y).shape, 9.0, f32); f2 = f1.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx = xi + dx; cy = yi + dy
            px = cx + _h(cx, cy, seed); py = cy + _h(cx, cy, seed + 7)
            d = np.hypot(x - px, y - py)
            f2 = np.minimum(f2, np.maximum(f1, d)); f1 = np.minimum(f1, d)
    return f1, f2


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def C(r, g, b):
    return np.array([r, g, b], f32) / 255.0


def lerp(A, B, t):
    return A + (B - A) * t[..., None]


def ramp(t, stops):
    p = [s[0] for s in stops]
    return np.stack([np.interp(t, p, [s[1][i] for s in stops]) for i in range(3)], -1).astype(f32)


def pal(idx, colors):
    return np.asarray(colors, f32)[np.clip(idx.astype(np.int32), 0, len(colors) - 1)]


def seg(X, Y, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    t = np.clip(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(X - x0 - t * dx, Y - y0 - t * dy), t


def ndist(X, xc, Y, fn):
    """Egri x=fn(Y) icin yaklasik dik mesafe."""
    s = (fn(Y + 2.0) - fn(Y - 2.0)) / 4.0
    return np.abs(X - xc) / np.sqrt(1 + s * s)


def grain(X, Y, s=900):
    return (vnoise(X / 2.3, Y / 2.3, s) - 0.5) * 0.5 + (vnoise(X / 5.1, Y / 5.1, s + 1) - 0.5) * 0.5


def crowns(X, Y, cell, seed, dens, rmin=0.36, rmax=0.66, wob=0.0):
    """Agac tepeleri: her hucrede jitterli kubbe; dens (0..1) yaricapi olcekler. wob>0: duzensiz (dalgali) kenar."""
    xs = X / cell; ys = Y / cell
    xi = np.floor(xs); yi = np.floor(ys)
    shp = np.broadcast(X, Y).shape
    dome = np.zeros(shp, f32); cid = np.zeros(shp, f32); ox = np.zeros(shp, f32); oy = np.zeros(shp, f32)
    scale = 0.05 + dens
    wv = (vnoise(xs * 3.3, ys * 3.3, seed + 31) - 0.5) * 2.0 * wob if wob else 0.0
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx = xi + dx; cy = yi + dy
            px = cx + 0.12 + 0.76 * _h(cx, cy, seed); py = cy + 0.12 + 0.76 * _h(cx, cy, seed + 7)
            r = (rmin + (rmax - rmin) * _h(cx, cy, seed + 13)) * scale
            d = np.hypot(xs - px, ys - py) / r * (1.0 + wv)
            dm = np.sqrt(np.clip(1 - d * d, 0, 1)) * (0.85 + 0.3 * _h(cx, cy, seed + 19))
            b = dm > dome
            dome = np.where(b, dm, dome); cid = np.where(b, _h(cx, cy, seed + 23), cid)
            ox = np.where(b, (xs - px) / r, ox); oy = np.where(b, (ys - py) / r, oy)
    return dome, cid, ox, oy


def _canopy(X, Y, cell, sd, dens):
    """Iki katmanli kanopi (buyuk + kucuk agaclar); (dome, cid, ox, oy)."""
    dome, cid, ox, oy = crowns(X, Y, cell, sd, dens, 0.34, 0.62, 0.28)
    dome2, cid2, ox2, oy2 = crowns(X + 37.0, Y + 19.0, cell * 0.58, sd + 50, dens * 0.85, 0.30, 0.55, 0.35)
    sm = dome2 * 0.72 > dome
    return (np.where(sm, dome2 * 0.72, dome), np.where(sm, cid2, cid), np.where(sm, ox2, ox), np.where(sm, oy2, oy))


def forest(X, Y, sd, dens, hue, stops, under, cell=10.0, hgt=12.0):
    """Orman kanopisi: kucuk, duzensiz, golgeli tepeler (renk, yukseklik, ortu). Eski 'top' kubbeleri yerine."""
    cell = cell * 0.50
    dome, cid, ox, oy = _canopy(X, Y, cell, sd, dens)
    lit = -(ox * 0.5 + oy * 0.866)                      # tepenin gunese bakan yuzu (ust-sol)
    shade = 0.46 + 0.52 * dome + 0.34 * lit * dome   # koyu aralik, parlak tepe
    leaf = vnoise(X / 1.25, Y / 1.25, sd + 3) - 0.5      # yaprak dokusu
    leaf2 = vnoise(X / 2.6, Y / 2.6, sd + 4) - 0.5
    hueN = np.clip(hue + (cid - 0.5) * 0.45, 0, 1)
    tc = ramp(hueN, stops) * (shade * (1 + 0.30 * leaf + 0.22 * leaf2))[..., None]
    uc = under * (0.62 + 0.4 * vnoise(X / 3.0, Y / 3.0, sd + 5))[..., None]
    cov = sstep(0.04, 0.34, dome)
    # tepe golgesi (gunes ust-solda => golge sag-alta dusen): kaydirilmis kanopi
    sd_, _, _, _ = _canopy(X - 2.3, Y - 3.8, cell, sd, dens)
    sh = sstep(0.12, 0.5, sd_) * (1 - sstep(0.30, 0.8, dome))
    clump = vnoise(X / 17.0, Y / 17.0, sd + 9)
    tc = tc * (0.84 + 0.30 * clump)[..., None]
    col = lerp(uc, tc, cov)
    col = col * (1 - 0.52 * sh)[..., None] * np.array([0.92, 0.98, 1.08], f32)[None, None, :] ** sh[..., None]
    return col.astype(f32), (cov * hgt * (0.55 + 0.25 * clump) + dome * hgt * 0.35 * (0.7 + 0.6 * cid)).astype(f32), cov


# =================================================================== HARITA 1
def m1_river(Y): return 480 + 150 * np.sin(Y / 880 + 1.0) + 40 * np.sin(Y / 270 + 2.0)
def m1_rw(Y): return 20 + 7 * np.sin(Y / 190 + 1.0) + 4 * np.sin(Y / 67.0)
def m1_off(Y): return 200 * np.sin((Y - 1900) / 700.0)
def m1_road(Y): return np.clip(m1_river(Y) + m1_off(Y), 250, 900)
def m1_coast(Y):
    return 100 + 90 * np.sin(Y / 950 + 0.6) + 40 * np.sin(Y / 330) + 70 * (vnoise(Y / 140.0, Y * 0, 101) - 0.5)
M1_BOSS = (480.0, 430.0, 230.0)


def m1_sites():
    rng = np.random.RandomState(11)
    out = []
    for n in range(8):
        y0 = 900 + n * 700 + rng.randint(-120, 120)
        for off in (95, -95, 140, -140, 190, -190):
            xs = float(m1_road(np.array(y0, f32))) + off
            xc = float(m1_coast(np.array(y0, f32))); xr = float(m1_river(np.array(y0, f32)))
            if 130 < xs < 880 and xs > xc + 90 and abs(xs - xr) > 110 and y0 < HT - 150:
                out.append((xs, float(y0), 40.0)); break
    return out


def build1(X, Y):
    sd = 100
    xr = m1_river(Y); rw = m1_rw(Y); dr = ndist(X, xr, Y, m1_river)
    xo = m1_road(Y); do = ndist(X, xo, Y, m1_road)
    xc = m1_coast(Y); d = X - xc
    # parcel gridi (dondurulmus)
    ca, sa = math.cos(0.22), math.sin(0.22)
    wx = X + (fbm(X / 170, Y / 170, sd + 3, 3) - 0.5) * 50
    wy = Y + (fbm(X / 170, Y / 170, sd + 5, 3) - 0.5) * 50
    u = wx * ca + wy * sa; v = -wx * sa + wy * ca
    cw, chh = 150.0, 210.0
    row = np.floor(v / chh); colf = (u + _h(row, row * 0, sd + 9) * cw) / cw
    col = np.floor(colf); fu = colf - col; fv = v / chh - row
    split = _h(col, row, sd + 11) > 0.45
    s = 0.35 + 0.3 * _h(col, row, sd + 12)
    right = fu > s
    lo = np.where(split & right, s, 0.0); hi = np.where(split & ~right, s, 1.0)
    edge = np.minimum(np.minimum(fu - lo, hi - fu) * cw, np.minimum(fv, 1 - fv) * chh)
    pid = _h(col * 2 + (split & right), row, sd + 13)
    pid2 = _h(col * 2 + (split & right), row, sd + 14)
    ptype = np.floor(pid * 6).astype(np.int32)
    base = np.array([C(214, 168, 62), C(112, 70, 42), C(204, 172, 98), C(128, 140, 60), C(178, 98, 44), C(150, 150, 70)], f32)
    fc = base[ptype]
    vert = pid2 > 0.5
    pcoord = np.where(vert, u, v)
    period = 4.5 + pid2 * 3.5
    amp = np.where(ptype == 1, 0.26, np.where(ptype == 0, 0.10, 0.07))
    fc = fc * (1 + (amp * np.sin(pcoord * 2 * math.pi / period))[..., None])
    fc = fc * (1 + ((pid2 - 0.5) * 0.25)[..., None])
    fc = fc * (1 + (0.35 * (fbm(X / 40, Y / 40, sd + 20, 3) - 0.5))[..., None])
    # orchard noktalari (tip 5)
    orch = (ptype == 5) & (vnoise(u / 9.0, v / 9.0, sd + 21) > 0.6)
    fc = np.where(orch[..., None], C(86, 100, 40), fc)
    hedge = sstep(2.4, 0.8, edge) * (pid2 < 0.78)
    ftrack = sstep(2.6, 0.9, edge) * (pid2 >= 0.78)   # bazi parsel sinirlari toprak ciftlik yolu
    fc = lerp(fc, C(52, 58, 28), hedge * 0.85)
    fc = lerp(fc, C(190, 150, 80), sstep(7, 3, edge) * 0.2)
    fc = lerp(fc, C(176, 146, 100) * (1 + 0.08 * grain(X, Y)[..., None]), ftrack * 0.9)
    # orman: yumusak kanopi kumeleri (koyu yesil + turuncu/pas)
    bx, by, br = M1_BOSS
    rr = np.hypot(X - bx, (Y - by))
    rrw = rr + 18 * (fbm(X / 90, Y / 90, sd + 70, 3) - 0.5) * 2
    band = sstep(br + 3, br + 9, rrw) * sstep(br + 30, br + 20, rrw) * sstep(0.30, 0.5, fbm(X / 40, Y / 40, sd + 73, 3))
    fm0 = sstep(0.55, 0.64, fbm(X / 230, Y / 230, sd + 30, 4))
    fm = np.maximum(fm0, band)
    dens = np.clip(0.50 + 0.9 * (fbm(X / 60, Y / 60, sd + 34, 3) - 0.35), 0.35, 1.0)
    hue = fbm(X / 110, Y / 110, sd + 33, 3)
    fcol, Hf, cov = forest(X, Y, sd + 35, dens, hue,
                           [(0, (0.17, 0.27, 0.12)), (0.30, (0.27, 0.36, 0.14)), (0.44, (0.66, 0.44, 0.13)), (0.58, (0.78, 0.40, 0.11)), (0.75, (0.56, 0.22, 0.11)), (1, (0.38, 0.22, 0.12))],
                           C(60, 64, 32), 12.0, 7.0)
    can = cov
    # ciftlik avlulari
    sites = m1_sites()
    yard = np.zeros(np.broadcast(X, Y).shape, f32)
    for (sx, sy, r) in sites:
        dd = np.hypot(X - sx, (Y - sy) * 1.0)
        yard = np.maximum(yard, sstep(r + 8, r - 6, dd))
        pd, _ = seg(X, Y, sx, sy, float(m1_road(np.array(sy, f32))), sy)
        yard = np.maximum(yard, sstep(4.5, 2.5, pd) * 0.9)
    # boss: hasat tarlasi (duz orak seritleri + yari bicilmis, duzensiz sinir, balyalar, toprak yol)
    bm = sstep(br + 6, br - 4, rrw)
    cb, sb = math.cos(0.5), math.sin(0.5)
    uu2 = X * cb + Y * sb; vv2 = -X * sb + Y * cb
    swath = np.floor(vv2 / 15.0); st = _h(swath, swath * 0, sd + 71)
    fvs = vv2 / 15.0 - swath
    harv = sstep(-10, 10, uu2 - (bx * cb + by * sb) + 90 * (fbm(X / 130, Y / 130, sd + 72, 3) - 0.5))
    stub = C(196, 168, 100) * (1 + (st - 0.5) * 0.12)[..., None] * (1 + 0.06 * np.sin(vv2 * 2 * math.pi / 4.2))[..., None]
    stub = stub * (0.9 + 0.2 * fbm(X / 14, Y / 14, sd + 74, 3))[..., None]
    wheat = C(206, 158, 60) * (0.9 + 0.2 * fbm(X / 7, Y / 7, sd + 75, 3))[..., None] * (1 + 0.07 * np.sin(vv2 * 2 * math.pi / 3.0))[..., None]
    wheat = wheat * (1 + (st - 0.5) * 0.12)[..., None]
    bc = lerp(wheat, stub, harv)
    wind = sstep(0.18, 0.0, np.abs(fvs - 0.5)) * harv
    bc = lerp(bc, C(214, 186, 112), wind * 0.4)
    tram = sstep(1.3, 0.3, np.minimum(fvs, 1 - fvs) * 15.0) * 0.28
    bc = lerp(bc, bc * 0.7, tram * (1 - harv * 0.5))
    bu = np.floor(uu2 / 30.0); bf = (uu2 / 30.0 - bu)
    bale = (_h(bu, swath, sd + 76) > 0.84) & (harv > 0.5)
    bdd = np.hypot((bf - 0.5) * 30.0, (fvs - 0.5) * 15.0)
    bm_b = bale & (bdd < 3.6) & (rrw < br - 14)
    bc = np.where(bm_b[..., None], C(186, 150, 78) * (1.1 - 0.35 * (bdd / 3.6))[..., None], bc)
    trk = sstep(3.5, 1.2, np.abs(rrw - (br + 1))) * 0.85
    bc = lerp(bc, C(150, 118, 74) * (1 + 0.1 * grain(X, Y)[..., None]), trk)
    land = fc
    land = lerp(land, fcol, fm * (1 - yard))
    land = lerp(land, C(172, 136, 84) * (1 + 0.08 * grain(X, Y)[..., None]), yard)
    land = lerp(land, bc, bm)
    # nehir kiyisi / sazlik
    bank = sstep(rw + 34, rw + 8, dr)
    reed = lerp(C(96, 96, 44), C(66, 80, 36), fbm(X / 18, Y / 18, sd + 40, 3))
    land = lerp(land, reed, bank * 0.8 * (1 - bm))
    land = lerp(land, C(138, 112, 72), sstep(rw + 9, rw + 2, dr))
    # yol
    roadm = sstep(8.5, 6.5, do); shoul = sstep(12, 9, do)
    rc = C(112, 104, 94) * (1 + 0.12 * grain(X, Y)[..., None])
    land = lerp(land, C(168, 148, 112), shoul * 0.8)
    land = lerp(land, rc, roadm)
    dash = ((Y % 34) < 18) & (do < 0.9)
    land = np.where(dash[..., None], C(222, 212, 150), land)
    # nehir suyu
    tt = np.clip(dr / rw, 0, 1)
    streak = vnoise(X / 22.0, Y / 70.0, sd + 41)
    wc = ramp(tt, [(0, (0.08, 0.28, 0.36)), (0.6, (0.15, 0.42, 0.46)), (1, (0.42, 0.6, 0.5))])
    wc = wc * (0.92 + 0.16 * streak)[..., None]
    # akinti: nehir boyunca uzanan ince akis cizgileri + kenarlarda kopuk + ic kivrimlarda kum adaciklari
    fl1 = vnoise(X / 5.0 + 6 * np.sin(Y / 45.0), Y / 30.0, sd + 80)
    flow_l = sstep(0.62, 0.8, fl1) * sstep(0.25, 0.7, tt) * 0.35
    wc = lerp(wc, C(190, 224, 216), flow_l)
    wc = lerp(wc, wc * 0.80, sstep(0.55, 0.75, vnoise(X / 9.0 + 4 * np.sin(Y / 31.0), Y / 55.0, sd + 81)) * 0.35)
    wc = lerp(wc, C(214, 206, 170), sstep(0.62, 0.74, fbm(X / 14.0, Y / 40.0, sd + 82, 3)) * sstep(0.55, 0.9, tt) * 0.7)
    wc = lerp(wc, C(210, 232, 224), sstep(0.82, 1.0, tt) * 0.35)
    land = lerp(land, wc, sstep(rw + 0.5, rw - 1.5, dr))
    # kiyi
    sand = ramp(np.clip(d / 70.0, 0, 1), [(0, (0.60, 0.52, 0.38)), (0.12, (0.87, 0.79, 0.6)), (0.55, (0.86, 0.78, 0.58)), (1, (0.55, 0.55, 0.3))])
    sand = sand * (1 + 0.1 * grain(X, Y)[..., None])
    land = lerp(land, sand, sstep(80, 6, d) * (1 - bm) * sstep(-2, 1, d))
    dep = np.clip(-d / 150.0, 0, 1)
    sea = ramp(dep, [(0, (0.46, 0.72, 0.66)), (0.12, (0.2, 0.55, 0.6)), (0.4, (0.09, 0.32, 0.46)), (1, (0.03, 0.15, 0.28))])
    wav = fbm(X / 50, Y / 16, sd + 50, 3)
    sea = sea * (0.94 + 0.12 * wav)[..., None]
    foam = sstep(0.5, 0.9, np.sin((d + 6 * vnoise(X / 30, Y / 30, sd + 51) * 4) / 5.0 + 1.5)) * sstep(-34, -3, d) * sstep(0, -4, -d - 0.0)
    sea = lerp(sea, C(226, 238, 232), foam * 0.35)
    A = lerp(land, sea, sstep(1.0, -1.5, d))
    A = lerp(A, C(236, 244, 238), sstep(2.5, 0, np.abs(d + 0.5)) * 0.55)
    A = A * (1 + 0.10 * grain(X, Y)[..., None] * (d > 0)[..., None])
    # yukseklik
    hb = 2 + 20 * np.clip(fbm(X / 380, Y / 380, sd + 60, 4) - 0.3, 0, 1) + 4 * (fbm(X / 60, Y / 60, sd + 61, 3) - 0.5)
    hb = hb + Hf * fm * (1 - yard) + hedge * 3.5 * (1 - fm)
    hb = hb * (1 - bm) + 1.5 * bm + bm_b * 4.5
    hb = hb * sstep(rw - 2, rw + 14, dr) * sstep(-3, 16, d)
    hb = hb * (0.35 + 0.65 * sstep(0, 70, d))
    hb = hb * (1 - 0.7 * roadm)
    return hb.astype(f32), A, None


def anchors1():
    ys = np.arange(0, HT + 1, 90.0, dtype=f32)
    riv = m1_river(ys); rw = m1_rw(ys)
    # kopru: yol-nehir kesisimi
    off = m1_off(np.arange(0, HT, 1.0, dtype=f32))
    idx = np.where(np.sign(off[:-1]) != np.sign(off[1:]))[0]
    bridges = []
    for i in idx:
        y = float(i); x = float(m1_river(np.array(y, f32)))
        if 40 < y < HT - 40:
            bridges.append([y / 2, x / 2, float(m1_rw(np.array(y, f32))) * 2 / 2 * 1 + 14])
    return {
        'river_center': [[float(y) / 2, float(x) / 2] for y, x in zip(ys, riv)],
        'river_halfwidth': [[float(y) / 2, float(w) / 2] for y, w in zip(ys, rw)],
        'road_center': [[float(y) / 2, float(x) / 2] for y, x in zip(ys, m1_road(ys))],
        'coast_line': [[float(y) / 2, float(x) / 2] for y, x in zip(ys, m1_coast(ys))],
        'bridges_y_x_width': [[round(a, 1), round(b, 1), round(c * 2 + 6, 1)] for a, b, c in bridges],
        'farm_sites_x_y_r': [[x / 2, y / 2, r / 2] for x, y, r in m1_sites()],
        'boss_area_x_y_r': [M1_BOSS[0] / 2, M1_BOSS[1] / 2, M1_BOSS[2] / 2],
        'notes': 'Yol nehri gectigi yerde SUYUN ustunde cizilmez (kopru bosluk); kopruyu bridges ile yerlestir. sea x < coast_line.',
    }


# =================================================================== HARITA 2
RUNWAYS2 = [(130, 2480, 830, 2620, 36, 1), (200, 3560, 780, 3420, 26, 0)]
PADS2 = [(180, 2900), (480, 2880), (770, 2960), (250, 3250), (560, 3150), (810, 3230)]
PIPES2 = [(180, 2900, 480, 2880), (480, 2880, 770, 2960), (480, 2880, 560, 3150), (250, 3250, 560, 3150), (560, 3150, 810, 3230), (180, 2900, 250, 3250)]
OIL2 = (60, 2300, 840, 1500)  # x,y,w,h px
M2_BOSS = (480.0, 430.0, 270.0, 190.0)  # cx cy rx ry


def build2(X, Y):
    sd = 200
    ca, sa = math.cos(0.35), math.sin(0.35)
    wp = (fbm(X / 300, Y / 300, sd + 1, 4) - 0.5) * 5.0 + (fbm(X / 90, Y / 90, sd + 2, 3) - 0.5) * 0.8
    ph = (X * ca + Y * sa) / (105 + 30 * np.sin(Y / 700.0)) + wp
    f = ph - np.floor(ph)
    prof = np.where(f < 0.72, (f / 0.72) ** 1.4, ((1 - f) / 0.28) ** 1.1)
    amp = 3 + 4.5 * sstep(0.42, 0.58, fbm(X / 520, Y / 520, sd + 3, 3))   # sakin kumul
    dune = prof * amp + 0.12 * np.sin(ph * 9 + 5 * fbm(X / 60, Y / 60, sd + 4, 2))
    # mesa/kaya
    mm = fbm(X / 280 + 0.3 * np.sin(Y / 330), Y / 280, sd + 5, 5)
    mesa = sstep(0.585, 0.615, mm)
    rockH = 6 * fbm(X / 45, Y / 45, sd + 6, 2)
    # petrol sahasi duzluk + boss playa
    ox, oy, ow, oh = OIL2
    Xn = X + 90 * (fbm(X / 150, Y / 150, sd + 40, 3) - 0.5); Yn = Y + 90 * (fbm(X / 150, Y / 150, sd + 41, 3) - 0.5)
    oilrect = sstep(ox - 20, ox + 50, Xn) * sstep(ox + ow + 20, ox + ow - 50, Xn) * sstep(oy - 60, oy + 60, Yn) * sstep(oy + oh + 60, oy + oh - 60, Yn)
    # yerel duz alanlar: pad cevresi (duzensiz), servis yollari, pistler
    loc = np.zeros(np.broadcast(X, Y).shape, f32)
    for (px, py) in PADS2:
        pq_ = np.hypot(X - px, Y - py) + 16 * (fbm(X / 40, Y / 40, sd + 42, 3) - 0.5)
        loc = np.maximum(loc, sstep(92, 46, pq_))
    for (x0, y0, x1, y1) in PIPES2:
        dd_, _ = seg(X, Y, x0, y0, x1, y1)
        loc = np.maximum(loc, sstep(26, 10, dd_ + 6 * (vnoise(X / 30, Y / 30, sd + 43) - 0.5)))
    for (x0, y0, x1, y1, wd, asph) in RUNWAYS2:
        dd_, _ = seg(X, Y, x0, y0, x1, y1)
        loc = np.maximum(loc, sstep(wd / 2 + 44, wd / 2 + 6, dd_ + 10 * (fbm(X / 50, Y / 50, sd + 44, 2) - 0.5)))
    oil = np.maximum(oilrect * 0.55, loc)
    bx, by, brx, bry = M2_BOSS
    br = np.hypot((X - bx) / brx, (Y - by) / bry) + 0.12 * (fbm(X / 60, Y / 60, sd + 7, 3) - 0.5)
    pl = sstep(1.08, 0.92, br)
    flat = np.maximum(np.maximum(oilrect * 0.62, loc), pl)
    Hh = (dune * (1 - flat) + 3 * flat) * (1 - mesa * (1 - flat)) + mesa * (1 - flat) * (46 + rockH + np.floor(mm * 40) * 0.0)
    # kaya basamaklari: kademeli
    terr = np.floor(Hh / 9.0) * 9.0
    Hh = np.where(mesa > 0.5, lerp_s(Hh, terr, 0.55), Hh)
    # boulder
    bo = fbm(X / 11.0, Y / 11.0, sd + 8, 2)
    boulder = sstep(0.74, 0.80, bo) * (1 - flat) * (1 - mesa) * 0.35
    Hh = Hh + boulder * 3
    # --- renk
    t = np.clip(prof, 0, 1)
    sandc = ramp(t, [(0, (0.60, 0.26, 0.15)), (0.4, (0.78, 0.40, 0.20)), (0.8, (0.92, 0.60, 0.34)), (1, (0.96, 0.70, 0.44))])
    patch = fbm(X / 260, Y / 260, sd + 9, 3)
    sandc = lerp(sandc, C(130, 52, 34), sstep(0.5, 0.7, patch) * 0.45)
    sandc = lerp(sandc, C(222, 160, 104), sstep(0.46, 0.3, patch) * 0.4)
    rip = np.sin((X * 0.2 + Y * 0.97) / 2.6 + 6 * fbm(X / 30, Y / 30, sd + 10, 2))
    sandc = sandc * (1 + 0.010 * rip[..., None]) * (1 + 0.025 * grain(X, Y)[..., None]) * (1 + 0.05 * (fbm(X / 70, Y / 70, sd + 50, 2) - 0.5))[..., None]
    # kaya
    st = np.sin(Hh * 0.5 + mm * 90 + 3 * fbm(X / 80, Y / 80, sd + 11, 2))
    rockc = ramp(0.5 + 0.5 * st, [(0, (0.42, 0.20, 0.14)), (0.5, (0.64, 0.33, 0.20)), (1, (0.78, 0.50, 0.30))])
    rockc = rockc * (1 + 0.06 * grain(X, Y, 910)[..., None]) * (0.88 + 0.24 * fbm(X / 40, Y / 40, sd + 31, 2))[..., None]
    rf1, rf2 = worley(X / 60.0, Y / 60.0, sd + 32)
    rockc = lerp(rockc, C(70, 36, 26), sstep(0.05, 0.01, rf2 - rf1) * 0.25)
    top = sstep(40, 46, Hh)
    rockc = lerp(rockc, C(184, 126, 82), top * 0.45)
    A = lerp(sandc, rockc, mesa * (1 - flat))
    A = lerp(A, C(92, 48, 34), boulder * 0.6)
    # petrol sahasi zemini
    oilc = C(150, 104, 74) * (1 + 0.07 * grain(X, Y, 920)[..., None]) * (0.85 + 0.3 * fbm(X / 50, Y / 50, sd + 12, 3))[..., None]
    A = lerp(A, oilc, oil)
    # piste: kum yollari
    for (px, py) in PADS2:
        pass
    for (x0, y0, x1, y1, wd, asph) in RUNWAYS2:
        dd, tt = seg(X, Y, x0, y0, x1, y1)
        L = math.hypot(x1 - x0, y1 - y0)
        along = tt * L
        rc = C(52, 52, 56) if asph else C(176, 128, 92)
        rcol = rc * (1 + 0.18 * grain(X, Y, 930)[..., None])
        m = sstep(wd / 2 + 1.0, wd / 2 - 1.0, dd)
        A = lerp(A, C(190, 160, 120), sstep(wd / 2 + 12, wd / 2 + 2, dd) * 0.5 * oil)
        A = lerp(A, rcol, m)
        if asph:
            dash = ((along % 40) < 22) & (dd < 1.0)
            A = np.where(dash[..., None], C(236, 232, 214), A)
            A = np.where((((dd > wd / 2 - 3.5) & (dd < wd / 2 - 2.3)) & (m > 0.5))[..., None], C(224, 220, 200), A)
            A = np.where(((along < 26) & (along > 8) & (dd < wd / 2 - 4) & (np.floor(dd / 3) % 2 == 0))[..., None], C(232, 228, 210), A)
        Hh = Hh * (1 - m) + 3 * m
    for (px, py) in PADS2:
        sq = (np.abs(X - px) ** 4 + np.abs(Y - py) ** 4) ** 0.25 + 3.0 * (vnoise(X / 9.0, Y / 9.0, sd + 45) - 0.5)
        m = sstep(31, 29, sq)
        A = lerp(A, C(150, 148, 142) * (1 + 0.08 * grain(X, Y, 940)[..., None]), m)
        A = lerp(A, C(60, 58, 56), sstep(2.0, 0.6, np.abs(sq - 26)) * 0.7)
        Hh = Hh * (1 - m) + 4 * m
        # petrol havuzu
        pq = np.hypot(X - px - 44, Y - py + 34) + 14 * (vnoise(X / 14, Y / 14, sd + 13) - 0.5)
        pm = sstep(17, 12, pq)
        A = lerp(A, C(20, 16, 14) * (1 + 0.5 * np.maximum(0, 0.6 - pq / 20))[..., None] * 1.0, pm)
        A = lerp(A, C(60, 40, 34), sstep(30, 16, pq) * 0.4 * (1 - pm))
    for (x0, y0, x1, y1) in PIPES2:
        dd, _ = seg(X, Y, x0, y0, x1, y1)
        m = sstep(2.4, 1.2, dd)
        A = lerp(A, C(42, 40, 40), m)
        A = lerp(A, C(190, 150, 110) * (1 + 0.1 * grain(X, Y, 947)[..., None]), sstep(3.4, 2.0, np.abs(dd - 7.0)) * 0.7 * (1 - m))
        Hh = Hh + m * 2.0
        # boru destekleri (duzenli kucuk golgeli direkler) + buyuk vana kutusu
        dd2, tp = seg(X, Y, x0, y0, x1, y1)
        Lp = math.hypot(x1 - x0, y1 - y0)
        post = (np.abs(((tp * Lp) % 22.0) - 11.0) < 1.5) & (dd2 < 4.4)
        A = np.where(post[..., None], C(150, 140, 130), A)
        A = lerp(A, A * 0.55, sstep(3.2, 1.4, np.abs(dd2 - 2.6 - 0.0)) * 0.0)
    # pad ayrintilari: kilit cizgileri, kucuk tank halkalari, cukur
    for (px, py) in PADS2:
        gx_ = np.abs(((X - px) % 12.0) - 6.0); gy_ = np.abs(((Y - py) % 12.0) - 6.0)
        inpad = sstep(30, 28, np.maximum(np.abs(X - px), np.abs(Y - py)))
        A = lerp(A, A * 0.86, ((gx_ > 5.4) | (gy_ > 5.4)).astype(f32) * inpad * 0.5)
        for (ox_, oy_) in ((-16, -14), (-16, 4), (-2, -14)):
            rr_ = np.hypot(X - px - ox_, Y - py - oy_)
            A = lerp(A, C(206, 200, 190) * (1.1 - 0.4 * rr_ / 7.0)[..., None], sstep(7.2, 6.4, rr_) * 0.9)
            A = lerp(A, C(60, 56, 52), sstep(0.8, 0.2, np.abs(rr_ - 7.4)) * 0.6)
    # petrol sahasi dokusu: lekeler, tekerlek izleri
    for (a_, b_, c_, d_) in ((150, 40, 410, 0.3), (300, 55, 530, 1.9), (520, 35, 370, 4.1), (700, 50, 460, 2.6), (860, 30, 300, 5.0)):
        tx = a_ + b_ * np.sin(Y / (c_ / 3.0) + d_)
        tm = sstep(2.4, 0.9, np.abs(X - tx)) * oil
        A = lerp(A, A * 0.62, tm * 0.7)
        Hh = Hh - tm * 0.8
    stain = sstep(0.62, 0.72, fbm(X / 45, Y / 45, sd + 33, 3)) * oil
    A = lerp(A, C(62, 44, 34), stain * 0.65)
    gr6 = fbm(X / 5.0, Y / 5.0, sd + 34, 2)
    A = A * (1 + 0.18 * (gr6 - 0.5) * oil)[..., None]
    # iz yollari
    trk = sstep(2.8, 1.0, np.abs(np.sin((Y + 40 * np.sin(X / 130)) / 90.0) * 4 + 0 * X) * 0 + np.abs((X - 480) - 280 * np.sin(Y / 620.0)))
    A = lerp(A, A * 0.78, trk * 0.35 * (1 - mesa))
    # boss playa
    cf1, cf2 = worley(X / 34.0, Y / 34.0, sd + 14)
    crack = sstep(0.07, 0.015, cf2 - cf1)
    pc = lerp(C(226, 206, 170), C(240, 232, 214), fbm(X / 25, Y / 25, sd + 15, 3))
    pc = pc * (1 + 0.04 * grain(X, Y, 950)[..., None])
    pc = lerp(pc, C(120, 90, 66), crack * 0.8)
    pc = lerp(pc, C(244, 240, 228), sstep(0.62, 0.8, fbm(X / 120, Y / 120, sd + 16, 3)) * 0.4)
    A = lerp(A, pc, sstep(1.0, 0.86, br))
    A = lerp(A, C(120, 60, 40), sstep(1.05, 0.98, br) * sstep(0.92, 1.02, br) * 0.4)
    return Hh.astype(f32), A.astype(f32), None


def lerp_s(a, b, t): return a + (b - a) * t


def anchors2():
    ox, oy, ow, oh = OIL2
    return {
        'oil_field_rect_x_y_w_h': [ox / 2, oy / 2, ow / 2, oh / 2],
        'runways_x0_y0_x1_y1_width_asphalt': [[a / 2, b / 2, c / 2, d / 2, w / 2, ast] for a, b, c, d, w, ast in RUNWAYS2],
        'oil_pads_x_y_size': [[x / 2, y / 2, 30.0] for x, y in PADS2],
        'pipelines_x0_y0_x1_y1': [[a / 2, b / 2, c / 2, d / 2] for a, b, c, d in PIPES2],
        'boss_area_cx_cy_rx_ry': [M2_BOSS[0] / 2, M2_BOSS[1] / 2, M2_BOSS[2] / 2, M2_BOSS[3] / 2],
        'notes': 'Kizil col: kumul alani her yerde; mesalar kayalik (yer hedefleri kuma/petrol sahasina koy). Boss = playa (tuz tavasi).',
    }


# =================================================================== HARITA 3
def e3(X, Y):
    sd = 300
    c = 480 + 110 * np.sin(Y / 1100.0)
    side = sstep(0.50, 0.95, np.abs(X - c) / 480.0)
    f = fbm(X / 330.0, Y / 330.0, sd + 1, 6)
    f2 = fbm(X / 110.0, Y / 110.0, sd + 2, 3)
    e = (f - 0.5) * 3.0 + (f2 - 0.5) * 0.5 + side * 1.1 - 0.36
    e = e + 0.34 * sstep(0.56, 0.7, fbm(X / 120.0, Y / 120.0, sd + 20, 3)) * (1 - side)
    e = e - 0.55 * sstep(1100, 600, Y) * (1 - side)
    return e


def build3(X, Y):
    sd = 300
    e = e3(X, Y)
    dep = np.maximum(-e, 0)
    # su
    wc = ramp(dep, [(0, (0.60, 0.88, 0.80)), (0.05, (0.34, 0.76, 0.76)), (0.16, (0.10, 0.58, 0.72)), (0.40, (0.05, 0.38, 0.62)), (0.8, (0.03, 0.24, 0.48)), (1.4, (0.02, 0.15, 0.34))])
    wc = wc * (0.86 + 0.28 * fbm(X / 170.0, Y / 170.0, sd + 22, 3))[..., None]
    wv = fbm(X / 70.0, Y / 24.0, sd + 3, 4)
    wc = wc * (0.93 + 0.14 * wv)[..., None]
    rip = np.sin((Y * 0.9 + X * 0.45) / 4.5 + 7 * vnoise(X / 38, Y / 38, sd + 4))
    shal = sstep(0.22, 0.03, dep)
    wc = wc * (1 + 0.07 * (rip * shal)[..., None])
    bar = sstep(0.55, 0.68, fbm(X / 55, Y / 55, sd + 5, 3)) * sstep(0.12, 0.02, dep)
    wc = lerp(wc, C(190, 210, 160), bar * 0.55)
    # kopuk/dalga
    fo = sstep(0.045, 0.0, np.abs(e + 0.012 + 0.02 * np.sin(Y / 9.0 + 5 * vnoise(X / 20, Y / 20, sd + 6)) ))
    fo2 = sstep(0.5, 0.9, np.sin((e * 160) + 4 * vnoise(X / 16, Y / 16, sd + 7))) * sstep(0.2, 0.02, dep) * 0.5
    wc = lerp(wc, C(240, 248, 244), np.clip(fo * 0.8 + fo2 * 0.4, 0, 0.85))
    # kara
    land = np.maximum(e, 0)
    gr = grain(X, Y, 960)
    tn = 0.6 * vnoise(X / 9, Y / 9, sd + 8) + 0.4 * vnoise(X / 4.5, Y / 4.5, sd + 9)
    hh = 40 * land + 7 * np.clip(land * 6, 0, 1) * (fbm(X / 40, Y / 40, sd + 10, 3)) + 3 * (fbm(X / 12, Y / 12, sd + 11, 2) - 0.5)
    hh = hh + 34 * sstep(0.22, 0.6, land) * ridged(X / 110.0, Y / 110.0, sd + 23, 4)
    gy, gx = np.gradient(hh)
    slope = np.hypot(gx, gy)
    lc = ramp(land, [(0, (0.66, 0.58, 0.42)), (0.012, (0.84, 0.77, 0.58)), (0.07, (0.93, 0.87, 0.67)), (0.12, (0.72, 0.72, 0.44)), (0.22, (0.30, 0.46, 0.24)), (0.6, (0.24, 0.40, 0.21)), (1.0, (0.36, 0.40, 0.24))])
    lc = lerp(lc, C(138, 124, 78), sstep(0.52, 0.7, fbm(X / 60.0, Y / 60.0, sd + 24, 3)) * sstep(0.14, 0.3, land) * 0.7)
    treem = sstep(0.14, 0.2, land) * sstep(0.9, 0.6, land)
    fdens = np.clip(0.45 + 1.0 * (fbm(X / 50, Y / 50, sd + 26, 3) - 0.3), 0.3, 1.0) * treem
    fcol3, Hf3, cov3 = forest(X, Y, sd + 27, fdens, fbm(X / 120, Y / 120, sd + 28, 3),
                              [(0, (0.10, 0.24, 0.12)), (0.4, (0.16, 0.33, 0.15)), (0.7, (0.27, 0.42, 0.16)), (1, (0.40, 0.46, 0.20))],
                              C(34, 58, 30), 11.0, 6.0)
    can = cov3 * sstep(0.02, 0.2, treem)
    lc = lerp(lc, fcol3, can)
    lc = lerp(lc, C(122, 112, 100) * (0.7 + 0.5 * fbm(X / 25.0, Y / 25.0, sd + 25, 3))[..., None], sstep(1.1, 2.4, slope) * 0.85 * sstep(0.05, 0.15, land))
    lc = lc * (1 + 0.2 * gr[..., None])
    Hh = hh + Hf3 * can
    A = lerp(wc, lc, sstep(-0.004, 0.006, e))
    # ince islak kum cizgisi
    A = lerp(A, A * 0.82, sstep(0.0, 0.012, e) * sstep(0.03, 0.012, e) * 0.5)
    Hh = Hh * sstep(0.0, 0.03, e)
    return Hh.astype(f32), A.astype(f32), None


def _label(mask):
    lab = np.zeros(mask.shape, np.int32); n = 0
    H_, W_ = mask.shape
    for sy in range(H_):
        for sx in range(W_):
            if mask[sy, sx] and lab[sy, sx] == 0:
                n += 1; st = [(sy, sx)]; lab[sy, sx] = n
                while st:
                    y, x = st.pop()
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        yy, xx = y + dy, x + dx
                        if 0 <= yy < H_ and 0 <= xx < W_ and mask[yy, xx] and lab[yy, xx] == 0:
                            lab[yy, xx] = n; st.append((yy, xx))
    return lab, n


def anchors3():
    S = 10
    Xs = (np.arange(0, W, S, dtype=f32) + S / 2)[None, :]; Ys = (np.arange(0, HT, S, dtype=f32) + S / 2)[:, None]
    e = e3(Xs, Ys)
    lab, n = _label(e > 0)
    islets = []; left = right = None
    for k in range(1, n + 1):
        yy, xx = np.where(lab == k)
        if len(yy) < 12:
            continue
        touchL = xx.min() == 0; touchR = xx.max() == lab.shape[1] - 1
        if touchL and not touchR: left = k; continue
        if touchR and not touchL: right = k; continue
        if touchL and touchR: continue
        islets.append([float(xx.mean() * S + S / 2) / 2, float(yy.mean() * S + S / 2) / 2, float(math.sqrt(len(yy) / math.pi) * S) / 2])
    islets.sort(key=lambda a: a[1])
    # ana kara: sahil cizgileri (bolunmus olabilir -> tum sol-kenar bilesenleri)
    coastL, coastR = [], []
    land = e > 0
    for j in range(0, lab.shape[0], 9):
        row = land[j]
        # soldan: ilk su hucresine kadar
        xs = np.where(~row)[0]
        xl = (xs.min() if len(xs) else lab.shape[1]) * S
        xr = (xs.max() if len(xs) else -1) * S + S
        coastL.append([j * S / 2, xl / 2]); coastR.append([j * S / 2, xr / 2])
    lab2, n2 = _label((e < 0) & (e > -0.1))
    shoals = []
    for k in range(1, n2 + 1):
        yy, xx = np.where(lab2 == k)
        if len(yy) >= 60:
            shoals.append([float(xx.mean() * S) / 2, float(yy.mean() * S) / 2, float(math.sqrt(len(yy) / math.pi) * S) / 2])
    shoals.sort(key=lambda a: a[1])
    return {'islets_x_y_r': islets[:60], 'shoals_x_y_r': shoals[:60], 'coast_left_y_x': coastL, 'coast_right_y_x': coastR,
            'boss_area_x_y_w_h': [150, 40, 180, 160], 'notes': 'Deniz hedefleri su (e<0) uzerinde; islets/coast kara. Boss: acik deniz.'}


# =================================================================== HARITA 4
def m4_axis(Y): return 480 + 120 * np.sin(Y / 1000 + 0.5) + 50 * np.sin(Y / 330)
def m4_hw(Y): return 175 + 80 * np.sin(Y / 1500 + 0.3)
M4_LAKE = (480.0, 420.0, 250.0, 170.0)


def slits(X, Y, ang, su, sv, seed, w, dens=0.5):
    """Kisa, duz-yari egri catlak yarikleri (kapali dongu yok)."""
    ca, sa = math.cos(ang), math.sin(ang)
    u = (X * ca + Y * sa) / su; v = (-X * sa + Y * ca) / sv
    cu = np.floor(u); cv = np.floor(v)
    hid = _h(cu, cv, seed)
    vc = cv + 0.2 + 0.6 * _h(cu, cv, seed + 1)
    lenh = 0.22 + 0.22 * _h(cu, cv, seed + 2)
    dv = np.abs(v - vc - 0.05 * np.sin(u * 5 + hid * 6)) * sv
    du = np.abs(u - cu - 0.5)
    taper = np.clip(1 - du / lenh, 0, 1)
    return sstep(w * taper + 0.3, w * taper * 0.3, dv) * sstep(lenh, lenh * 0.8, du) * (hid > dens)


def build4(X, Y):
    sd = 400
    xg = m4_axis(Y); hw = m4_hw(Y)
    dx = np.abs(X - xg) + 60 * (fbm(X / 150, Y / 150, sd + 1, 3) - 0.5)
    mm = sstep(hw - 50, hw + 80, dx)
    # keskin kaya hatlari: warp'li V-sirtlar + aranti (erozyon) yarmalari; 'kabarcik' lob yok
    Xw = X + 26 * (fbm(X / 230, Y / 230, sd + 52, 3) - 0.5); Yw = Y + 26 * (fbm(X / 230, Y / 230, sd + 53, 3) - 0.5)
    R = ridged2(Xw / 280.0, Yw / 340.0, sd + 2, 6, 0.52, 1.9)   # keskin sirtlar + ince kaya kirigi
    mount = 16 + (R ** 1.4) * 300 * (0.6 + 0.8 * fbm(X / 500, Y / 500, sd + 3, 2))
    gul = 1 - np.abs(2 * vnoise((Xw * 0.8 + Yw * 0.6) / 34.0, (Yw * 0.8 - Xw * 0.6) / 90.0, sd + 54) - 1)
    gul2 = 1 - np.abs(2 * vnoise((Xw * 0.6 - Yw * 0.8) / 22.0, (Yw * 0.6 + Xw * 0.8) / 60.0, sd + 55) - 1)
    mount = mount - 4 * (gul ** 9) * (0.3 + R) - 0 * gul2
    mount = mount + 5.0 * ridged2(Xw / 80.0, Yw / 100.0, sd + 50, 3, 0.5, 2.2) * (0.4 + R) + 0.8 * fbm(X / 14, Y / 14, sd + 51, 2)
    # buzul yuzeyi
    fl = fbm(X / 26.0, Y / 120.0, sd + 4, 4)
    gl = 11 * fl + 8 * fbm(X / 160, Y / 160, sd + 5, 3)
    # buzul dalgalari (ogive), basinc sirtlari ve seraklar (buz bloklari)
    ogv = np.sin(Y / 21.0 + 5 * fbm(X / 200, Y / 200, sd + 30, 3) + X / 260.0)
    gl = gl + 1.6 * ogv * sstep(0.35, 0.65, fbm(X / 400, Y / 400, sd + 31, 3))
    gl = gl + 15 * (ridged(X / 140.0, Y / 70.0, sd + 32, 4) ** 1.6) * sstep(0.45, 0.7, fbm(X / 330, Y / 330, sd + 33, 3))
    serac = sstep(0.5, 0.75, fbm(X / 160, Y / 160, sd + 35, 3)) * (ridged(X / 26.0, Y / 26.0, sd + 36, 3) ** 2.0)
    gl = gl + serac * 11
    # catlaklar
    wx = X + 22 * (fbm(X / 200, Y / 200, sd + 6, 3) - 0.5)
    wy = Y + 22 * (fbm(X / 200, Y / 200, sd + 7, 3) - 0.5)
    cr = np.maximum(1 - np.abs(2 * vnoise((wx * 0.8 + wy * 0.6) / 55.0, (wy * 0.8 - wx * 0.6) / 14.0, sd + 8) - 1) * 14.0 * 0 - 0, 0)
    # catlaklar: bolgesel degisen aci + guclu warp => duzenli izgara yok
    ar = 1.1 * (fbm(X / 260, Y / 260, sd + 66, 3) - 0.5)
    X4 = X + 40 * (fbm(X / 110, Y / 110, sd + 64, 3) - 0.5); Y4 = Y + 40 * (fbm(X / 110, Y / 110, sd + 65, 3) - 0.5)
    X4, Y4 = X4 * np.cos(ar) - Y4 * np.sin(ar), X4 * np.sin(ar) + Y4 * np.cos(ar)
    cr1 = 1 - np.abs(2 * vnoise((wx * 0.93 + wy * 0.36) / 120.0, (wy * 0.93 - wx * 0.36) / 24.0, sd + 8) - 1)
    cr2 = 1 - np.abs(2 * vnoise((wx * 0.8 - wy * 0.6) / 150.0, (wy * 0.8 + wx * 0.6) / 30.0, sd + 9) - 1)
    cm = np.clip(sstep(0.40, 0.56, fbm(X / 300, Y / 300, sd + 10, 3)) + 0.7 * sstep(hw - 150, hw - 50, dx) * sstep(0.30, 0.55, fbm(X / 80, Y / 80, sd + 67, 3)), 0, 1) * (1 - mm)
    crev = np.maximum(slits(X4, Y4, 0.42, 70.0, 15.0, sd + 60, 2.2, 0.74), 0.9 * slits(X4, Y4, -0.55, 120.0, 25.0, sd + 63, 1.9, 0.80)) * cm * (0.6 + 0.6 * vnoise(X / 33.0, Y / 33.0, sd + 68))
    crev_soft = np.maximum(slits(X4, Y4, 0.42, 70.0, 15.0, sd + 60, 5.0, 0.62), 0.8 * slits(X4, Y4, -0.55, 120.0, 25.0, sd + 63, 4.5, 0.74)) * cm
    # buz golu (boss)
    lx, ly, lrx, lry = M4_LAKE
    lr = np.hypot((X - lx) / lrx, (Y - ly) / lry) + 0.1 * (fbm(X / 70, Y / 70, sd + 11, 3) - 0.5)
    lm = sstep(1.05, 0.9, lr)
    Hh = mount * mm + gl * (1 - mm) - crev * 3 - crev_soft * 1.0
    Hh = Hh * (1 - lm) + 2 * lm
    gy, gx = np.gradient(Hh)
    slope = np.hypot(gx, gy)
    # renk
    snow = ramp(np.clip(fl * 1.4, 0, 1), [(0, (0.62, 0.74, 0.86)), (0.5, (0.78, 0.86, 0.93)), (1, (0.90, 0.93, 0.97))])
    ice = ramp(fbm(X / 90, Y / 220, sd + 12, 3), [(0, (0.44, 0.68, 0.84)), (0.5, (0.62, 0.80, 0.91)), (1, (0.78, 0.89, 0.96))])
    blue = sstep(0.4, 0.62, fbm(X / 150, Y / 330, sd + 13, 3))
    gcol = lerp(snow, ice, blue * 0.8)
    gcol = gcol * (1 + 0.07 * grain(X, Y, 970)[..., None])
    # kirli buz seritleri (ortanca morenler), erime suyu kanallari, sastrugi
    dirt = sstep(0.66, 0.8, vnoise(X / 14.0, Y / 220.0, sd + 37)) * sstep(0.35, 0.6, fbm(X / 260, Y / 600, sd + 38, 3))
    gcol = lerp(gcol, C(120, 118, 116), dirt * 0.45)
    melt = sstep(0.04, 0.0, np.abs(fbm(X / 90, Y / 90, sd + 39, 3) - 0.5)) * sstep(0.5, 0.7, fbm(X / 400, Y / 400, sd + 40, 2))
    gcol = lerp(gcol, C(120, 176, 208), melt * 0.12)
    sas = np.sin((X * 0.35 + Y * 0.94) / 3.1 + 5 * fbm(X / 40, Y / 40, sd + 41, 2))
    gcol = gcol * (1 + 0.035 * sas)[..., None]
    gcol = lerp(gcol, gcol * 0.86, sstep(0.45, 0.7, fbm(X / 70, Y / 70, sd + 42, 3)) * 0.8)
    # morenler (karli buzulun yanlarinda koyu seritler)
    mor = sstep(0.7, 0.76, vnoise(X / 9.0, Y / 150.0, sd + 14)) * sstep(hw - 20, hw + 10, dx) * 0.7
    gcol = lerp(gcol, C(98, 94, 92), mor * (1 - mm))
    # kaya
    strat = fbm(X / 70, Y / 70, sd + 15, 3)
    rc = ramp(np.clip(0.5 + (strat - 0.5) * 1.4 + 0.35 * np.clip(slope * 0.25, 0, 1), 0, 1), [(0, (0.26, 0.25, 0.27)), (0.5, (0.42, 0.40, 0.40)), (1, (0.60, 0.56, 0.52))])
    rc = rc * (1 + 0.12 * grain(X, Y, 980)[..., None] + 0.30 * (fbm(X / 18, Y / 18, sd + 16, 3) - 0.5)[..., None])
    snowcap = sstep(1.35, 0.8, slope) * sstep(35, 70, Hh) + sstep(130, 170, Hh) * 0.35
    snowcap = np.clip((snowcap * (0.75 + 0.5 * fbm(X / 30, Y / 30, sd + 17, 3)) - 0.15) * 2.0, 0, 1)
    mc = lerp(rc, C(236, 242, 248) * (0.9 + 0.1 * grain(X, Y, 990)[..., None]), snowcap)
    A = lerp(gcol, mc, mm)
    # catlak rengi
    cc = ramp(np.clip(cr1, 0, 1), [(0.85, (0.20, 0.45, 0.62)), (1, (0.02, 0.10, 0.22))])
    A = lerp(A, C(26, 80, 120), crev * 0.7)
    A = lerp(A, C(206, 226, 240), sstep(0.6, 0.95, crev_soft) * (1 - crev) * 0.35 * sstep(0.05, 0.4, cm))
    A = lerp(A, C(120, 172, 206), crev_soft * (1 - crev) * 0.5)
    # buz golu
    f1, f2 = worley(X / 46.0, Y / 46.0, sd + 18)
    lc = ramp(fbm(X / 60, Y / 60, sd + 19, 3), [(0, (0.46, 0.70, 0.84)), (1, (0.66, 0.86, 0.95))])
    lc = lerp(lc, C(18, 70, 110), sstep(0.05, 0.01, f2 - f1) * 0.6)
    lc = lerp(lc, C(236, 246, 252), sstep(0.5, 0.8, vnoise(X / 7, Y / 7, sd + 20)) * 0.25)
    A = lerp(A, lc, lm)
    A = lerp(A, C(230, 240, 248), sstep(1.12, 1.0, lr) * sstep(0.88, 1.0, lr) * 0.5)
    return Hh.astype(f32), A.astype(f32), None


def anchors4():
    ys = np.arange(0, HT + 1, 90.0, dtype=f32)
    return {'glacier_axis_y_x': [[float(y) / 2, float(x) / 2] for y, x in zip(ys, m4_axis(ys))],
            'glacier_halfwidth_y_hw': [[float(y) / 2, float(h) / 2] for y, h in zip(ys, m4_hw(ys))],
            'boss_ice_lake_cx_cy_rx_ry': [M4_LAKE[0] / 2, M4_LAKE[1] / 2, M4_LAKE[2] / 2, M4_LAKE[3] / 2],
            'notes': 'Glacier alani eksen+-halfwidth icinde duz; disinda kayalik daglar (yer hedefi koyma). Catlaklar rastgele (koordinat noise).'}


# =================================================================== HARITA 5
M5_CAL = (480.0, 520.0, 250.0, 150.0)


def m5_q(X, Y):
    sd = 500
    wx = X + 90 * (fbm(X / 260, Y / 260, sd + 1, 3) - 0.5)
    wy = Y + 90 * (fbm(X / 260, Y / 260, sd + 2, 3) - 0.5)
    return fbm(wx / 330.0, wy / 520.0, sd + 3, 4)


def build5(X, Y):
    sd = 500
    R = ridged(X / 190.0, Y / 190.0, sd + 4, 5)
    base = 6 + 26 * R + 5 * fbm(X / 40, Y / 40, sd + 5, 3)
    q = m5_q(X, Y)
    gy, gx = np.gradient(q)
    gq = np.hypot(gx, gy) + 1e-5
    # SC bagimsiz: np.gradient birim = ornek; ana akista SC global
    gq = gq / SC
    dist = np.abs(q - 0.5) / gq
    hwid = 20 + 20 * fbm(X / 120, Y / 120, sd + 6, 3) + 30 * sstep(0.50, 0.72, fbm(X / 300, Y / 300, sd + 7, 2))
    lavaz = 1 - dist / hwid
    # kaldera
    cx, cy, crx, cry = M5_CAL
    cr = np.hypot((X - cx) / crx, (Y - cy) / cry)
    ringH = 60 * np.exp(-((cr - 1.0) / 0.22) ** 2)
    inside = sstep(0.82, 0.7, cr)
    outer = sstep(1.25, 1.0, cr)
    lavaz = np.where(inside > 0.5, 1.0, lavaz * (1 - outer * 0.0))
    lava = sstep(0.0, 0.14, lavaz)
    Hh = base + ringH * (1 - inside)
    Hh = Hh * (1 - inside) + 0 * inside
    Hh = Hh - 8 * lava * (1 - inside) + 3 * sstep(0.2, 0.0, lavaz) * sstep(-0.5, 0.0, lavaz)
    # kabuk plakalari
    f1, f2 = worley(X / 38.0, Y / 38.0, sd + 8)
    crack = sstep(0.09, 0.02, f2 - f1)
    crustp = fbm(X / 22, Y / 22, sd + 9, 3)
    # kaya rengi
    hh = np.clip(Hh / 60.0, 0, 1)
    rock = ramp(hh, [(0, (0.075, 0.065, 0.065)), (0.4, (0.15, 0.13, 0.125)), (1, (0.30, 0.25, 0.22))])
    rock = rock * (1 + 0.45 * grain(X, Y, 1000)[..., None]) * (0.8 + 0.4 * fbm(X / 20, Y / 20, sd + 10, 3))[..., None]
    ash = sstep(0.54, 0.7, fbm(X / 330, Y / 330, sd + 11, 4)) * sstep(30, 8, Hh)
    ashc = lerp(C(88, 86, 86), C(122, 120, 118), fbm(X / 14, Y / 14, sd + 12, 3)) * (1 + 0.2 * grain(X, Y, 1010)[..., None])
    A = lerp(rock, ashc, ash * 0.85)
    red = sstep(0.55, 0.75, fbm(X / 200, Y / 200, sd + 13, 3)) * 0.5
    A = lerp(A, C(92, 34, 22), red * (1 - ash))
    # lav: koyu kabuk plakalari + catlaklarda parlayan kor, yalniz cekirdekte acik eriyik
    lt = np.clip(lavaz, 0, 1)
    flow = fbm(X / 12.0, Y / 46.0, sd + 14, 4)
    temp = np.clip(lt * (0.75 + 0.55 * flow), 0, 1)
    glowr = lambda t: ramp(np.clip(t, 0, 1), [(0, (0.04, 0.015, 0.012)), (0.30, (0.30, 0.05, 0.02)), (0.55, (0.58, 0.12, 0.03)),
                                               (0.80, (0.78, 0.24, 0.05)), (1, (0.86, 0.36, 0.08))])
    lf1, lf2 = worley(X / 30.0 + 0.5 * fbm(X / 60, Y / 60, sd + 17, 2), Y / 26.0 + 0.3 * fbm(X / 70, Y / 70, sd + 21, 2), sd + 18)
    seam = sstep(0.30, 0.04, lf2 - lf1)
    plate = sstep(0.0, 0.7, lf1)   # plaka merkezi daha koyu/kalin, kenarlar catlak
    openl = sstep(0.62, 0.86, temp + 0.2 * (flow - 0.5))
    crustc = lerp(C(18, 12, 11), C(58, 34, 28), crustp) * (1 + 0.22 * grain(X, Y, 1005)[..., None]) * (0.75 + 0.5 * plate)[..., None]
    crustc = crustc + glowr(temp) * (0.16 * temp * (1 - plate * 0.6))[..., None]
    gl_amt = np.clip(seam * sstep(0.10, 0.45, temp) * 1.0 + openl * 0.9, 0, 1)
    lcore = lerp(crustc, glowr(temp * 0.95 + 0.05) * (0.8 + 0.3 * flow)[..., None], gl_amt)
    A = lerp(A, lcore * 0.9, lava * (1 - inside))
    # kuruyan kenarlarda kor-kirmizi parlama (cok hafif)
    edgeg = sstep(0.0, 0.25, lavaz) * sstep(0.5, 0.15, lavaz) * (1 - inside)
    # kaldera ici
    cl = lerp(C(24, 14, 12), C(66, 30, 22), crustp)
    cl = cl * (1 + 0.4 * grain(X, Y, 1020)[..., None])
    cf1, cf2 = worley(X / 17.0, Y / 17.0, sd + 19)
    cseam = sstep(0.18, 0.02, cf2 - cf1) * (0.35 + 0.65 * sstep(0.3, 0.7, fbm(X / 70, Y / 70, sd + 20, 3)))
    lk = sstep(0.64, 0.78, fbm(X / 80, Y / 80, sd + 16, 3))
    cl = lerp(cl, cl * 0.6, crack * 0.8)
    cl = lerp(cl, glowr(0.42 + 0.4 * flow), np.clip(cseam * 0.8, 0, 1) * (1 - lk))
    cl = lerp(cl, glowr(0.72 + 0.28 * flow) * (0.85 + 0.2 * flow)[..., None], lk)
    A = lerp(A, cl, inside)
    # emissive: kendi isigi (golgeleme yok), tepe ~0.6 => neon degil
    E = (lava * (1 - inside) * gl_amt * (0.24 + 0.46 * temp))[..., None] * np.array([1.0, 0.38, 0.08], f32)
    E = E + (edgeg * 0.09 * (0.5 + flow))[..., None] * np.array([1.0, 0.3, 0.05], f32)
    near = np.exp(-np.maximum(dist - hwid, 0) / 30.0) * (1 - lava) * 0.07
    E = E + near[..., None] * np.array([1.0, 0.36, 0.05], f32)
    E = E + (inside * (cseam * (1 - lk) * 0.25 + lk * 0.45))[..., None] * np.array([1.0, 0.40, 0.09], f32)
    return Hh.astype(f32), A.astype(f32), E


def anchors5():
    S = 10
    Xs = (np.arange(0, W, S, dtype=f32) + S / 2)[None, :]; ys = np.arange(0, HT, 90, dtype=f32)
    rows = []
    for y in ys:
        Yv = np.array([[y]], f32)
        q = m5_q(Xs, Yv)
        lav = np.abs(q - 0.5) < 0.015
        xs = np.where(lav[0])[0]
        runs = []
        if len(xs):
            st = xs[0]; pv = xs[0]
            for x in xs[1:]:
                if x != pv + 1: runs.append([st * S / 2, (pv + 1) * S / 2]); st = x
                pv = x
            runs.append([st * S / 2, (pv + 1) * S / 2])
        rows.append([float(y) / 2, runs])
    return {'lava_runs_y_then_[x0,x1]': rows,
            'boss_caldera_cx_cy_rx_ry': [M5_CAL[0] / 2, M5_CAL[1] / 2, M5_CAL[2] / 2, M5_CAL[3] / 2],
            'notes': 'lava_runs yaklasik (|q-0.5|<0.015 esigi, render genislikten biraz dar/genis olabilir). Lav tehlikeli bolge; kul alanlari duz.'}


# =================================================================== HARITA 6
def m6_hwy(Y): return 480 + 170 * np.sin(Y / 1300 + 2.0) + 40 * np.sin(Y / 410)
M6_PLAZA = (480.0, 450.0, 235.0)
M6_IND = (0, 3050, 960, 1950)
BW6, BH6, SWV, SHH = 176.0, 210.0, 20.0, 22.0
HWID6 = 36.0
ROOFS = [C(108, 112, 120), C(132, 134, 138), C(150, 146, 138), C(96, 104, 116), C(160, 162, 166), C(120, 100, 92), C(84, 90, 98), C(172, 150, 120)]
CONT = [C(168, 62, 46), C(52, 88, 132), C(196, 140, 52), C(62, 108, 82), C(150, 150, 146), C(122, 96, 76)]


def build6(X, Y):
    sd = 600
    sh = np.broadcast(X, Y).shape
    xh = m6_hwy(Y)
    dh = ndist(X, xh, Y, m6_hwy)
    row = np.floor(Y / BH6); off = _h(row, row * 0, sd + 1) * BW6
    uu = X + off; col = np.floor(uu / BW6)
    fu = uu - col * BW6; fv = Y - row * BH6
    sv = fu < SWV; shz = fv < SHH
    street = sv | shz
    walk = (fu < SWV + 4) | (fv < SHH + 4) | (fu > BW6 - 4) | (fv > BH6 - 4)
    lx = fu - (SWV + 4); ly = fv - (SHH + 4)
    iw = BW6 - SWV - 8; ih = BH6 - SHH - 8
    # bolge agirliklari
    ind = sstep(3000, 3250, Y) * (1 - sstep(4950, 5200, Y))
    sub = sstep(5000, 5400, Y)
    bid = _h(col, row, sd + 2)
    bt = _h(col, row, sd + 3)
    nxx = np.where(ind > 0.5, 1 + np.floor(bid * 2), 1 + np.floor(bid * 3))
    nyy = np.where(ind > 0.5, 1 + np.floor(_h(col, row, sd + 4) * 2), 1 + np.floor(_h(col, row, sd + 4) * 3))
    # duzensiz bolunme: her blokta farkli oranlar
    def split(nn, h1, h2):
        B1 = np.where(nn == 1, 1.0, np.where(nn == 2, 0.35 + 0.3 * h1, 0.2 + 0.2 * h1))
        B2 = np.where(nn == 3, 0.6 + 0.2 * h2, 1.0)
        return B1, B2
    ub = np.clip(lx / iw, 0, 0.9999); vb = np.clip(ly / ih, 0, 0.9999)
    B1x, B2x = split(nxx, _h(col, row, sd + 41), _h(col, row, sd + 42))
    B1y, B2y = split(nyy, _h(col, row, sd + 43), _h(col, row, sd + 44))
    lcx = (ub >= B1x).astype(f32) + (ub >= B2x).astype(f32); lry = (vb >= B1y).astype(f32) + (vb >= B2y).astype(f32)
    lo_x = np.where(lcx == 0, 0.0, np.where(lcx == 1, B1x, B2x)); hi_x = np.where(lcx == 0, B1x, np.where(lcx == 1, B2x, 1.0))
    lo_y = np.where(lry == 0, 0.0, np.where(lry == 1, B1y, B2y)); hi_y = np.where(lry == 0, B1y, np.where(lry == 1, B2y, 1.0))
    ex = np.minimum(ub - lo_x, hi_x - ub) * iw; ey = np.minimum(vb - lo_y, hi_y - vb) * ih
    ledge = np.minimum(ex, ey)
    # bina izi kenar yumusatma: kose kirpma
    lid = _h(col * 5 + lcx, row * 5 + lry, sd + 5)
    lid2 = _h(col * 5 + lcx, row * 5 + lry, sd + 6)
    lid3 = _h(col * 5 + lcx, row * 5 + lry, sd + 7)
    hmax = (18 + 85 * lid ** 1.8) * (1 - ind) * (1 - sub) + (10 + 24 * lid) * ind + (5 + 14 * lid) * sub
    bld = (ledge > 2.2)
    # blok tipleri
    park = (bt < 0.09) & (ind < 0.5)
    lotp = (bt >= 0.09) & (bt < 0.19) & (ind < 0.5)
    empty = (sub > 0.5) & (lid3 < 0.28)
    tank = (ind > 0.5) & (bt < 0.28)
    cont = (ind > 0.5) & (bt >= 0.28) & (bt < 0.5)
    bld = bld & ~park & ~lotp & ~empty & ~tank & ~cont
    # otoyol temizligi
    hclear = sstep(HWID6 / 2 + 20, HWID6 / 2 + 12, dh)
    # plaza
    px, py, pr = M6_PLAZA
    prr = np.hypot(X - px, Y - py)
    plaza = sstep(pr + 2, pr - 2, prr)
    ringrd = sstep(pr + 26, pr + 24, prr) * sstep(pr, pr + 2, prr)
    pclear = sstep(pr + 34, pr + 28, prr)
    street = street & (pclear < 0.5)
    bld = bld & (pclear < 0.5) & (hclear < 0.5)
    # zemin
    conc = C(112, 112, 108) * (1 + 0.16 * grain(X, Y, 1030)[..., None]) * (0.9 + 0.2 * fbm(X / 40, Y / 40, sd + 8, 3))[..., None]
    A = np.broadcast_to(conc, sh + (3,)).copy()
    Hh = np.zeros(sh, f32)
    wlk = walk & ~street
    A = np.where(wlk[..., None], C(156, 154, 148) * (1 + 0.1 * grain(X, Y, 1031)[..., None]), A)
    # sokak
    asph = C(46, 46, 50) * (1 + 0.2 * grain(X, Y, 1032)[..., None])
    A = np.where(street[..., None], asph, A)
    cl = (((Y % 28) < 15) & (np.abs(fu - SWV / 2) < 0.7) & sv & ~shz) | (((X % 28) < 15) & (np.abs(fv - SHH / 2) < 0.7) & shz & ~sv)
    A = np.where(cl[..., None], C(214, 196, 120), A)
    # arabalar
    cyc = np.floor(Y / 17.0); cxc = np.floor(X / 17.0)
    lane = np.where(fu < SWV / 2, 0.28, 0.72) * SWV
    carv = sv & ~shz & (_h(cyc, np.floor(fu / (SWV / 2)) + col * 3, sd + 9) < 0.28) & (np.abs(fu - lane) < 2.4) & ((Y % 17) > 3) & ((Y % 17) < 13)
    laneh = np.where(fv < SHH / 2, 0.28, 0.72) * SHH
    carh = shz & ~sv & (_h(cxc, np.floor(fv / (SHH / 2)) + row * 3, sd + 10) < 0.28) & (np.abs(fv - laneh) < 2.4) & ((X % 17) > 3) & ((X % 17) < 13)
    car = (carv | carh) & (pclear < 0.5)
    A = np.where(car[..., None], pal(_h(cxc + cyc * 31, cxc, sd + 11) * 6, CONT), A)
    Hh = np.where(car, 1.5, Hh)
    # bina: cati rengi + detay (parapet, HVAC, seritler, cakil, lekeler, aydinlatma penceresi)
    broof = pal(lid2 * 8, ROOFS)
    broof = lerp(broof, C(140, 84, 64), (sub * (lid3 > 0.5)).astype(f32) * 0.8)
    broof = lerp(broof, C(190, 96, 58), (ind * (lid3 > 0.6)).astype(f32) * 0.55)
    gravel = (vnoise(X / 1.4, Y / 1.4, sd + 20) - 0.5) * 0.14 + (vnoise(X / 4.0, Y / 4.0, sd + 21) - 0.5) * 0.10
    stain = (fbm(X / 24, Y / 24, sd + 22, 3) - 0.5) * 0.34
    ang = lid3 * math.pi
    ca_, sa_ = np.cos(ang), np.sin(ang)
    sm = (X * ca_ + Y * sa_)
    seamr = (np.abs(((sm / 5.0) % 1.0) - 0.5) > 0.45) & (lid2 > 0.45)
    rc2 = broof * (1 + gravel + stain)[..., None]
    rc2 = np.where(seamr[..., None], rc2 * 0.84, rc2)
    # HVAC kutulari (kucuk hucreler)
    hcx = np.floor((X + lid * 40) / 15.0); hcy = np.floor((Y + lid2 * 40) / 15.0)
    hu = ((X + lid * 40) / 15.0 - hcx) * 15.0; hv = ((Y + lid2 * 40) / 15.0 - hcy) * 15.0
    hid = _h(hcx, hcy, sd + 23)
    hvac = (hid > 0.72) & (hu > 3) & (hu < 3 + 5 + 4 * hid) & (hv > 3) & (hv < 3 + 4 + 3 * _h(hcx, hcy, sd + 24)) & (ledge > 5.5)
    hfan = hvac & (np.hypot(hu - 5.5, hv - 5.0) < 2.0)
    rc2 = np.where(hvac[..., None], C(176, 178, 180) * (0.95 + 0.1 * hid)[..., None], rc2)
    rc2 = np.where(hfan[..., None], C(64, 66, 70), rc2)
    skyl = (lid2 > 0.6) & (lid3 > 0.3) & (np.abs(lx - iw * 0.5) < 9) & (np.abs(ly - ih * 0.5) < 6) & (ledge > 8)
    rc2 = np.where(skyl[..., None], C(110, 150, 168), rc2)
    gren = (lid3 < 0.1) & (ind < 0.5) & (ledge > 6)
    rc2 = np.where(gren[..., None], lerp(C(86, 120, 64), C(60, 96, 52), sstep(0.4, 0.6, vnoise(X / 5, Y / 5, sd + 25))) * (1 + gravel * 1.5)[..., None], rc2)
    tier = (ledge > 11) & (lid > 0.55) & (ind < 0.5)
    rc2 = np.where(tier[..., None], rc2 * 1.10, rc2)
    hb = hmax + tier * hmax * 0.35 + (hvac * 3.0) + skyl * 1.5
    # parapet: acik kenar seridi + golge icte
    para = (ledge < 2.9) & (ledge >= 1.2)
    rc2 = np.where(para[..., None], rc2 * 1.18 + 0.03, rc2)
    rc2 = np.where((ledge < 4.6)[..., None] & (ledge >= 2.9)[..., None], rc2 * 0.88, rc2)
    A = np.where(bld[..., None], rc2, A)
    A = np.where((ledge < 1.8)[..., None] & bld[..., None], rc2 * 0.62, A)
    Hh = np.where(bld, hb, Hh)
    # park
    parkm = park & (pclear < 0.5) & (hclear < 0.5)
    tn = 0.6 * vnoise(X / 8, Y / 8, sd + 13) + 0.4 * vnoise(X / 4, Y / 4, sd + 14)
    pdens = np.clip(0.55 + 0.7 * (fbm(X / 30, Y / 30, sd + 16, 3) - 0.4), 0.3, 1.0)
    pcol, pH, pcov = forest(X, Y, sd + 17, pdens, fbm(X / 80, Y / 80, sd + 18, 2),
                            [(0, (0.14, 0.30, 0.14)), (0.5, (0.22, 0.40, 0.16)), (1, (0.34, 0.46, 0.18))],
                            lerp(C(92, 124, 64), C(70, 104, 52), np.full(sh, 0.5, f32)), 10.0, 6.0)
    pm_ = parkm & ~walk
    A = np.where(pm_[..., None], pcol, A)
    Hh = np.where(pm_, pH, Hh)
    # otopark
    lot = lotp & ~walk & (pclear < 0.5) & (hclear < 0.5)
    stall = (np.abs(((lx % 9.0) - 4.5)) > 4.0) & (np.abs(((ly % 44.0) - 22.0)) < 18) & (np.abs(((ly % 44.0) - 22.0)) > 1.0)
    A = np.where(lot[..., None], np.where(stall[..., None], C(190, 190, 184), C(66, 66, 70)), A)
    # sokak agaclari (kaldirim) + yaya gecitleri
    tyc = np.floor(Y / 26.0); tyf = Y / 26.0 - tyc
    trv = (fu > SWV + 0.2) & (fu < SWV + 4.2) & ~street & (_h(tyc, col, sd + 30) > 0.45) & (ind < 0.5) & \
          (np.hypot((fu - (SWV + 2.2)) * 1.0, (tyf - 0.5) * 26.0) < 3.6)
    trv = trv & (pclear < 0.5) & (hclear < 0.5)
    tdome = np.sqrt(np.clip(1 - (np.hypot((fu - (SWV + 2.2)), (tyf - 0.5) * 26.0) / 3.6) ** 2, 0, 1))
    A = np.where(trv[..., None], lerp(C(44, 82, 40), C(84, 120, 56), tdome) * (0.7 + 0.5 * tdome)[..., None], A)
    Hh = np.where(trv, 8 * tdome + 4, Hh)
    zv = shz & ~sv & (fu > BW6 - 16) & (fu < BW6 - 4) & (np.floor(fv / 2.4) % 2 == 0) & (fv > 2) & (fv < SHH - 2)
    zh = sv & ~shz & (fv > SHH + 2) & (fv < SHH + 14) & (np.floor(fu / 2.4) % 2 == 0) & (fu > 2) & (fu < SWV - 2)
    A = np.where(((zv | zh) & (pclear < 0.5) & (hclear < 0.5))[..., None], C(206, 204, 196), A)
    # bos arsa (banliyo)
    emp = empty & ~walk & (pclear < 0.5) & (hclear < 0.5)
    A = np.where(emp[..., None], lerp(C(120, 104, 78), C(92, 100, 60), sstep(0.4, 0.6, fbm(X / 30, Y / 30, sd + 15, 3))) * (1 + 0.2 * grain(X, Y, 1034)[..., None]), A)
    # tanklar
    tcx = (lx / 56.0); tcy = (ly / 56.0)
    tr = np.hypot((tcx - np.floor(tcx) - 0.5), (tcy - np.floor(tcy) - 0.5)) * 56.0
    tk = tank & ~walk & (tr < 22) & (pclear < 0.5) & (hclear < 0.5)
    tshade = 0.7 + 0.5 * (1 - tr / 22.0)
    tcol = lerp(C(200, 204, 208), C(176, 128, 100), (_h(np.floor(tcx) + col * 3, np.floor(tcy) + row * 3, sd + 16) > 0.7).astype(f32))
    A = np.where((tank & ~walk & (pclear < 0.5) & (hclear < 0.5))[..., None], C(86, 84, 82), A)
    A = np.where(tk[..., None], tcol * tshade[..., None] * (1 - 0.15 * (tr > 19.5))[..., None], A)
    Hh = np.where(tk, 22.0 + 3 * (tr < 8), Hh)
    # konteyner
    cu = lx / 30.0; cv = ly / 13.0
    cid = _h(np.floor(cu) + col * 7, np.floor(cv) + row * 11, sd + 17)
    cin = (cu - np.floor(cu) > 0.06) & (cu - np.floor(cu) < 0.94) & (cv - np.floor(cv) > 0.1) & (cv - np.floor(cv) < 0.9) & (cid > 0.12)
    ck = cont & ~walk & cin & (pclear < 0.5) & (hclear < 0.5)
    A = np.where((cont & ~walk & (pclear < 0.5) & (hclear < 0.5))[..., None], C(80, 80, 78), A)
    A = np.where(ck[..., None], pal(cid * 7, CONT) * (0.85 + 0.3 * ((np.sin(cu * 30 * 1.2) * 0.5 + 0.5)))[..., None], A)
    Hh = np.where(ck, 8 + 8 * (cid > 0.7), Hh)
    # plaza
    pang = np.arctan2(Y - py, X - px)
    pcc = C(176, 174, 166) * (1 + 0.1 * grain(X, Y, 1035)[..., None])
    ringp = 0.5 + 0.5 * np.sin(prr / 6.5)
    pcc = pcc * (0.9 + 0.12 * ringp)[..., None]
    star = sstep(0.12, 0.0, np.abs(np.sin(pang * 8) * prr / 60.0)) * sstep(40, 60, prr) * sstep(pr - 14, pr - 40, prr)
    pcc = lerp(pcc, C(110, 108, 100), star * 0.55)
    pcc = lerp(pcc, C(116, 150, 120), sstep(120, 118, prr) * sstep(100, 102, prr) * 0.8)
    pcc = lerp(pcc, C(74, 128, 160), sstep(30, 26, prr))
    A = lerp(A, pcc, plaza)
    A = lerp(A, C(52, 52, 56), ringrd)
    Hh = np.where(plaza > 0.5, 0.0, Hh)
    Hh = np.where(prr < 8, 4.0, Hh)
    # otoyol
    hm = sstep(HWID6 / 2 + 1, HWID6 / 2 - 1, dh)
    A = lerp(A, C(60, 60, 62) * (1 + 0.1 * grain(X, Y, 1036)[..., None]), sstep(HWID6 / 2 + 12, HWID6 / 2 + 6, dh) * 0.0)
    hc = C(40, 40, 44) * (1 + 0.12 * grain(X, Y, 1037)[..., None])
    A = lerp(A, hc, hm)
    A = lerp(A, C(150, 148, 142), sstep(1.3, 0.2, np.abs(dh - HWID6 / 2)) * 0.9)
    dsh = ((Y % 30) < 17)
    for k in (-0.5, 0.5):
        A = np.where((np.abs(dh - HWID6 * 0.25 * (1 + k * 0)) < 0.7 + 0 * k)[..., None] & dsh[..., None] & (hm > 0.5)[..., None], C(220, 220, 214), A)
    A = np.where(((dh < 1.6) & (dh > 0.2) & (hm > 0.5))[..., None], C(216, 170, 60), A)
    A = np.where(((np.abs(dh - (HWID6 / 2 - 3.2)) < 0.6) & (hm > 0.5))[..., None], C(228, 228, 222), A)
    Hh = Hh * (1 - hm) + 16 * hm + 1.8 * sstep(1.3, 0.2, np.abs(dh - HWID6 / 2))
    # otoyol golge zemini
    return Hh.astype(f32), A.astype(f32), None


def anchors6():
    ys = np.arange(0, HT + 1, 90.0, dtype=f32)
    return {'highway_center_y_x': [[float(y) / 2, float(x) / 2] for y, x in zip(ys, m6_hwy(ys))],
            'highway_width': HWID6 / 2,
            'industrial_rect_x_y_w_h': [a / 2 for a in M6_IND],
            'boss_plaza_cx_cy_r': [M6_PLAZA[0] / 2, M6_PLAZA[1] / 2, M6_PLAZA[2] / 2],
            'street_grid_block_w_h_street_w': [BW6 / 2, BH6 / 2, SWV / 2],
            'notes': 'Sokak/bina kademeli; binalar ustten gorunumlu catilar. Otoyol egriligi highway_center ile. Yer hedefleri sokak/plaza uzerine.'}


# ----------------------------------------------------------------- YERLESIM ONERILERI
# Hepsi dunya birimi (px/2). Aksi belirtilmedikce [x, y, ...] (x soldan, y serit sonundan). Koprular [y, x, genislik] (mevcut format).
def _poly(fx, y0, y1, step=270.0, lim=(60, 900)):
    ys = np.arange(y0, y1, step, dtype=f32)
    return [[round(float(np.clip(v, *lim)) / 2, 1), round(float(y) / 2, 1)] for y, v in zip(ys, fx(ys))]


def sugg1():
    rng = np.random.RandomState(5)
    bridges = anchors1()['bridges_y_x_width']
    houses = []; clusters = []
    for (sx, sy, r) in m1_sites():
        hs = []
        for k in range(5):
            a_ = rng.uniform(0, 2 * math.pi); d_ = rng.uniform(8, r * 0.8)
            hs.append([round((sx + d_ * math.cos(a_)) / 2, 1), round((sy + d_ * math.sin(a_)) / 2, 1), round(float(rng.uniform(0, 90)), 0)])
        clusters.append({'center_x_y': [sx / 2, sy / 2], 'radius': r / 2, 'houses_x_y_rot': hs, 'barn_x_y': [round((sx + 14) / 2, 1), round((sy - 12) / 2, 1)]})
    fields = []
    for (sx, sy, r) in m1_sites():
        for sgn in (-1, 1):
            fx_ = sx + sgn * (r + 70)
            if 120 < fx_ < 880:
                fields.append([round(fx_ / 2, 1), round(sy / 2, 1), 70.0, 90.0])
    ys = np.arange(300, HT - 100, 300.0, dtype=f32)
    return {'format': 'x_y unless noted; units=px/2',
            'bridges_y_x_width_length': [[b[0], b[1], b[2], round(float(m1_rw(np.array(b[0] * 2, f32))) * 2 / 2 + 14, 1)] for b in bridges],
            'house_clusters': clusters,
            'field_clusters_x_y_w_h': fields,
            'tank_roads_x_y': {'main_road': _poly(m1_road, 100, HT - 40, 240.0),
                               'west_track': _poly(lambda y: m1_road(y) - 80, 100, HT - 40, 240.0, (150, 880)),
                               'east_track': _poly(lambda y: m1_road(y) + 90, 100, HT - 40, 240.0, (150, 900))},
            'ground_target_lanes_x': [[round(float(m1_road(np.array(y, f32)) + o) / 2, 1), y / 2] for y in ys[::2] for o in (-50, 50)]}


def sugg2():
    out = {'format': 'x_y unless noted; units=px/2', 'oil_site': {}}
    tankers = []; barrels = []; depots = []
    for i, (px, py) in enumerate(PADS2):
        x, y = px / 2, py / 2
        tankers += [[x - 8, y + 20, 90], [x + 6, y + 20, 90], [x + 20, y + 20, 90]]
        barrels += [[x - 20 + 4 * j, y - 18 + (j % 2) * 4] for j in range(6)]
        depots.append([x + 22, y - 12, 16.0, 10.0])
    out['oil_site'] = {'tankers_x_y_heading': tankers, 'barrels_x_y': barrels, 'depots_x_y_w_h': depots,
                       'derricks_x_y': [[px / 2 + 3, py / 2 + 3] for px, py in PADS2]}
    out['tank_roads_x_y'] = {'pipeline_service_tracks': [[[a / 2, b / 2], [c / 2, d / 2]] for a, b, c, d in PIPES2],
                             'runway_edges': [[[a / 2, b / 2], [c / 2, d / 2]] for a, b, c, d, w, ast in RUNWAYS2],
                             'desert_loop': [[60, 560], [240, 590], [430, 560], [440, 1100], [420, 1700], [200, 1920], [50, 1700], [40, 1000], [60, 560]]}
    out['flat_zones_x_y_r'] = [[px / 2, py / 2, 55.0] for px, py in PADS2] + [[240, 215, 120]]
    out['note'] = 'duz alanlar: pad cevreleri + servis yollari + pistler + boss playa; arada alcak kumul (yer hedefi icin uygun)'
    return out


def sugg3():
    a3 = anchors3()
    S = 24
    pts = []
    for yy in range(300, HT - 200, 300):
        for xx in range(120, 860, 150):
            if e3(np.array(xx, f32), np.array(yy, f32)) < -0.35:
                pts.append([xx / 2, yy / 2])
    return {'format': 'x_y unless noted; units=px/2',
            'naval_groups_x_y': pts[:40],
            'coast_batteries_x_y_r': [[i[0], i[1], i[2]] for i in a3['islets_x_y_r'] if i[2] > 6][:20],
            'shoal_mines_x_y_r': a3['shoals_x_y_r'][:20],
            'tank_roads_x_y': {'beach_road_left': [[r[1] + 14, r[0]] for r in a3['coast_left_y_x'][::3]],
                               'beach_road_right': [[r[1] - 14, r[0]] for r in a3['coast_right_y_x'][::3]]}}


def sugg4():
    ys = np.arange(150, HT - 100, 270.0, dtype=f32)
    ax = m4_axis(ys); hw = m4_hw(ys)
    return {'format': 'x_y unless noted; units=px/2',
            'tank_paths_x_y': {'glacier_center': [[round(float(x) / 2, 1), round(float(y) / 2, 1)] for x, y in zip(ax, ys)],
                               'glacier_west': [[round(float(x - 0.6 * h) / 2, 1), round(float(y) / 2, 1)] for x, h, y in zip(ax, hw, ys)],
                               'glacier_east': [[round(float(x + 0.6 * h) / 2, 1), round(float(y) / 2, 1)] for x, h, y in zip(ax, hw, ys)]},
            'bunkers_x_y': [[round(float(x + s_ * h * 0.95) / 2, 1), round(float(y) / 2, 1)] for x, h, y in zip(ax[::2], hw[::2], ys[::2]) for s_ in (-1, 1)],
            'ice_airfield_x_y_r': [M4_LAKE[0] / 2, M4_LAKE[1] / 2 + 160, 60.0],
            'note': 'catlak alanlari yer hedefi icin uygun degil (anchors: glacier_axis +/- 0.7*halfwidth guvenli)'}


def sugg5():
    ys = np.arange(300, HT - 100, 180.0, dtype=f32)
    sites = []
    for y in ys:
        for x in np.arange(80, 900, 80.0, dtype=f32):
            q = float(m5_q(np.array([[x]], f32), np.array([[y]], f32))[0, 0])
            if abs(q - 0.5) > 0.075 and len(sites) < 60 and (hash((int(x), int(y))) % 7 == 0):
                sites.append([round(float(x) / 2, 1), round(float(y) / 2, 1)])
    return {'format': 'x_y unless noted; units=px/2',
            'turret_sites_ash_x_y': sites,
            'tank_paths_x_y': {'ash_road_west': _poly(lambda y: 180 + 60 * np.sin(y / 700.0), 650, HT - 60, 240.0),
                               'ash_road_east': _poly(lambda y: 760 - 70 * np.sin(y / 650.0 + 1), 650, HT - 60, 240.0)},
            'depot_x_y_w_h': [[80, 1400, 40, 30], [380, 2300, 40, 30], [90, 2900, 40, 30]],
            'note': 'lav kenarindan >= 40px uzak ash zeminler (|q-0.5|>0.075); lav icine nesne koyma'}


def sugg6():
    streets_h = [[round((r * BH6 + SHH / 2) / 2, 1)] for r in range(1, HT // int(BH6))]
    ind_blocks = []
    for r in range(int(3100 // BH6), int(4900 // BH6)):
        off = float(_h(np.array(r), np.array(0), 601)) * BW6
        for c in range(-1, int(W // BW6) + 1):
            if float(_h(np.array(c), np.array(r), 603)) < 0.5:
                ind_blocks.append([round((c * BW6 - off + SWV + 4) / 2, 1), round((r * BH6 + SHH + 4) / 2, 1), round((BW6 - SWV - 8) / 2, 1), round((BH6 - SHH - 8) / 2, 1)])
    return {'format': 'x_y unless noted; units=px/2',
            'tank_roads_x_y': {'horizontal_street_y': [y[0] for y in streets_h], 'highway': anchors6()['highway_center_y_x']},
            'industrial_block_rects_x_y_w_h': [b for b in ind_blocks if 0 <= b[0] < 480][:80],
            'plaza_x_y_r': [M6_PLAZA[0] / 2, M6_PLAZA[1] / 2, M6_PLAZA[2] / 2],
            'note': 'yatay sokaklar y degerleriyle tank gecidi; endustri bolgesi y=1525..2500 birim'}


SUGG = {1: sugg1, 2: sugg2, 3: sugg3, 4: sugg4, 5: sugg5, 6: sugg6}


# ----------------------------------------------------------------- IS AKISI
BUILD = {1: build1, 2: build2, 3: build3, 4: build4, 5: build5, 6: build6}
ANCH = {1: anchors1, 2: anchors2, 3: anchors3, 4: anchors4, 5: anchors5, 6: anchors6}
NAMES = {1: 'Sonbahar Tarlalari', 2: 'Kizil Col', 3: 'Mavi Bogaz', 4: 'Buzul Gecidi', 5: 'Volkan Hatti', 6: 'Son Sehir'}
SC = 1
SUN_AMB = {1: 0.36, 2: 0.32, 3: 0.34, 4: 0.40, 5: 0.30, 6: 0.32}
SUN_GAIN = {1: 0.78, 2: 0.78, 3: 0.74, 4: 0.58, 5: 0.74, 6: 0.74}   # dogrudan gunes; kar beyaza tasmasin
BUMP = {1: 0.20, 2: 0.035, 3: 0.0, 4: 0.12, 5: 0.55, 6: 0.10}          # ince doku (mikro kabartma) sadece golgelemede
SHD = {1: 1.0, 2: 0.72, 3: 1.0, 4: 0.85, 5: 1.0, 6: 1.0}   # golge siddeti (col/buz: yumusak)
AOS = {1: 0.5, 2: 0.45, 3: 0.4, 4: 0.5, 5: 0.5, 6: 0.55}             # ortam tikanikligi


def render_chunk(n, j0, rows):
    """j0: ilk satir (ornek indeksi), rows: satir sayisi. SC global."""
    K = max(10, 40 // SC)
    pt = 2 * K; pl = K + 4
    wn = W // SC
    Xi = (np.arange(-pl, wn + 12) * SC).astype(f32)[None, :]
    Yi = ((np.arange(j0 - pt, j0 + rows + 12)) * SC).astype(f32)[:, None]
    Hh, A, E = BUILD[n](Xi, Yi)
    r0, c0 = pt, pl
    Hc = Hh[r0:r0 + rows, c0:c0 + wn]
    Hb = Hh
    if BUMP[n] > 0:
        mic = (vnoise(Xi / 1.7, Yi / 1.7, 7001) - 0.5) * 0.6 + (vnoise(Xi / 4.3, Yi / 4.3, 7002) - 0.5) * 0.9 + (vnoise(Xi / 11.0, Yi / 11.0, 7003) - 0.5) * 1.6
        Hb = Hh + BUMP[n] * mic
    gx = (Hb[r0:r0 + rows, c0 + 1:c0 + wn + 1] - Hb[r0:r0 + rows, c0 - 1:c0 + wn - 1]) / (2.0 * SC)
    gy = (Hb[r0 + 1:r0 + rows + 1, c0:c0 + wn] - Hb[r0 - 1:r0 + rows - 1, c0:c0 + wn]) / (2.0 * SC)
    # ortam tikanikligi: cevre yuksekligi - kendi yuksekligi
    ao = np.zeros((rows, wn), f32)
    for (ddx, ddy, wgt) in ((4, 0, 1), (-4, 0, 1), (0, 4, 1), (0, -4, 1), (8, 0, 1), (-8, 0, 1), (0, 8, 1), (0, -8, 1), (6, 6, 1), (-6, -6, 1), (6, -6, 1), (-6, 6, 1)):
        ddx //= SC if SC > 1 else 1; ddy //= SC if SC > 1 else 1
        ao += np.clip(Hh[r0 + ddy:r0 + ddy + rows, c0 + ddx:c0 + ddx + wn] - Hc, 0, 14) / 14.0
    ao = np.clip(ao / 6.0, 0, 1)
    Rr = 1.5
    nx, ny = -gx * Rr, -gy * Rr
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + 1)
    alt = math.radians(36)
    hx, hy = -0.5, -0.866
    diff = (nx * hx * math.cos(alt) + ny * hy * math.cos(alt) + math.sin(alt)) * inv / math.sin(alt)
    shadow = np.zeros((rows, wn), f32)
    dstep = math.sqrt(5.0) * SC
    for k in range(1, K + 1):
        Hs = Hh[r0 - 2 * k:r0 - 2 * k + rows, c0 - k:c0 - k + wn]
        occ = Hs - (Hc + k * dstep * ALT_TAN)
        shadow = np.maximum(shadow, np.clip(occ / 2.5, 0, 1))
    # hafif yumusatma
    sp = np.pad(shadow, 1, mode='edge')
    shadow = (sp[:-2, 1:-1] + sp[2:, 1:-1] + sp[1:-1, :-2] + sp[1:-1, 2:] + 4 * shadow) / 8.0
    amb = SUN_AMB[n]
    lit = np.clip(diff, 0, 1.7) * (1 - shadow * SHD[n])
    ao_f = (1 - AOS[n] * ao)
    Ac = A[r0:r0 + rows, c0:c0 + wn]
    light = (amb * ao_f)[..., None] * np.array([0.90, 0.97, 1.12], f32) + SUN_GAIN[n] * (lit * (1 - 0.25 * ao))[..., None] * np.array([1.06, 1.0, 0.88], f32)
    if n == 5 and E is not None:
        light = light  # lav kendi isigini E ile verir
    col = Ac * light
    if E is not None:
        col = col + E[r0:r0 + rows, c0:c0 + wn]
    col = np.clip(col, 0, 1)
    # ortak derecelendirme (pozlama +0.3EV, split-tone, S-egrisi) + cok ince film greni
    col = grade(col)
    fg = (vnoise(Xi[:, c0:c0 + wn] / 0.9, Yi[r0:r0 + rows] / 0.9, 7100) - 0.5) * 0.022
    col = np.clip(col + fg[..., None], 0, 1)
    return (col * 255 + 0.5).astype(np.uint8)


def write_png(path, arr, fmt='PNG', quality=88):
    import bpy
    h, w = arr.shape[:2]
    img = bpy.data.images.new('t', w, h, alpha=False)
    img.colorspace_settings.name = 'sRGB'
    buf = np.ones((h, w, 4), f32)
    buf[..., :3] = arr[::-1].astype(f32) / 255.0
    img.pixels.foreach_set(buf.ravel())
    img.filepath_raw = path
    img.file_format = fmt
    if fmt == 'JPEG':
        img.save_render if False else None
        sc = bpy.context.scene
        sc.render.image_settings.file_format = 'JPEG'
        sc.render.image_settings.quality = quality
        img.save_render(path, scene=sc)
    else:
        sc = bpy.context.scene
        sc.render.image_settings.file_format = 'PNG'
        sc.render.image_settings.color_mode = 'RGB'
        sc.render.image_settings.compression = 70
        img.save_render(path, scene=sc)
    bpy.data.images.remove(img)


def down(a, f):
    h, w = a.shape[0] // f * f, a.shape[1] // f * f
    return a[:h, :w].reshape(h // f, f, w // f, f, 3).astype(np.float32).mean((1, 3)).astype(np.uint8)


def main():
    global SC, OUT
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    maps = [1, 2, 3, 4, 5, 6]
    i = 0
    while i < len(args):
        if args[i] == '--sc': SC = int(args[i + 1]); i += 2
        elif args[i] == '--out': OUT = args[i + 1]; i += 2
        elif args[i] == '--maps':
            maps = []; i += 1
            while i < len(args) and not args[i].startswith('--'): maps.append(int(args[i])); i += 1
        else: i += 1
    os.makedirs(OUT, exist_ok=True)
    t00 = time.time()
    for n in maps:
        t0 = time.time()
        full = np.zeros((HT // SC, W // SC, 3), np.uint8)
        rows = CH // SC
        for c in range(HT // CH):
            full[c * rows:(c + 1) * rows] = render_chunk(n, c * rows, rows)
        write_png(os.path.join(OUT, 'map_%d.png' % n), full)
        # onizleme: 3 ekran (baslangic/orta/son), 480x270'e kucultulmus
        f = max(1, 2 // SC) if SC <= 2 else 1
        crops = []
        for y0 in (HT - CH, 3000, 0):
            cr = full[y0 // SC:(y0 + CH) // SC]
            crops.append(down(cr, f) if SC <= 2 else cr)
        write_png(os.path.join(OUT, 'map_%d_preview.jpg' % n), np.concatenate(crops, 1), 'JPEG', 85)
        a = ANCH[n]()
        a['placement_suggestions'] = SUGG[n]()
        a = dict(map=n, name=NAMES[n], size_px=[W, HT], size_units=[W / 2, HT / 2], px_per_unit=2,
                 coord_note='anchors dunya birimi (px/2); y=0 serit sonu (boss), y buyudukce baslangica gider; x soldan', **a)
        with open(os.path.join(OUT, 'map_anchors_%d.json' % n), 'w') as fh:
            json.dump(a, fh, ensure_ascii=False, indent=1)
        np.save(os.path.join(os.environ.get('TMPDIR', '/tmp'), 'strip_%d_sc%d.npy' % (n, SC)), full) if os.environ.get('KEEPNPY') else None
        print('map %d done %.1fs' % (n, time.time() - t0), flush=True)
    # sheet
    strips = []
    for n in range(1, 7):
        p = os.path.join(OUT, 'map_%d.png' % n)
        if os.path.exists(p):
            import bpy
            im = bpy.data.images.load(p)
            w, h = im.size
            buf = np.empty(w * h * 4, f32); im.pixels.foreach_get(buf)
            arr = (buf.reshape(h, w, 4)[::-1, :, :3] * 255 + 0.5).astype(np.uint8)
            bpy.data.images.remove(im)
            strips.append(down(arr, 4))
    if strips:
        gap = np.full((strips[0].shape[0], 8, 3), 20, np.uint8)
        parts = []
        for s in strips: parts += [s, gap]
        write_png(os.path.join(OUT, 'maps_sheet.jpg'), np.concatenate(parts[:-1], 1), 'JPEG', 85)
    print('total %.1fs' % (time.time() - t00))


main()
