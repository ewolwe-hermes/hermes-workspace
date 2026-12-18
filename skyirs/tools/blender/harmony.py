# -*- coding: utf-8 -*-
"""SkyIRS gorsel uyum: zemin (blender_out/maps/map_N.png) + oyuncu ucaklari + yer nesneleri => compose_N.jpg,
palette.json (bolge paletleri + ortak renk derecelendirme) ve shadow.json (golge kurallari).

Kullanim: tools/blender/run_blender.sh tools/blender/harmony.py [-- --maps 1 2 ...]
Olcek (oyun): 1 dunya birimi = 2 ekran px. Oyuncu ucagi ~23 birim = 46 px kanat acikligi (alfa bbox'tan olceklenir);
yer nesneleri _meta/<ad>.json 'size' (birim) ve bbox_px'ten olceklenir (~0.29 px/px). Ekran 960x540, tek bakis 1:1.
Isik: ust-soldan (terrain.py ile ayni): golgeler SAG-ALTA duser.
"""
import sys, os, json, math, zlib, struct
import numpy as np

f32 = np.float32
HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
BO = os.path.join(ROOT, 'blender_out')
MAPS, STYLE, WORLD, V4 = [os.path.join(BO, d) for d in ('maps', 'style', 'world', 'v4')]
SW, SH = 960, 540
PLAYER_SPAN_UNITS = 23.0          # oyuncu ucagi ~23 birim
PX_PER_UNIT = 2.0
NAMES = {1: 'Sonbahar Tarlalari', 2: 'Kizil Col', 3: 'Mavi Bogaz', 4: 'Buzul Gecidi', 5: 'Volkan Hatti', 6: 'Son Sehir'}
PLANE = {1: 'p51', 2: 'zero', 3: 'spitfire', 4: 'bf109', 5: 'p51', 6: 'spitfire'}

# --- terrain.py ile ayni derecelendirme (palette.json 'grade' tek kaynak)
GRADE = dict(exposure=1.23, shadow_tint=[0.93, 0.98, 1.09], light_tint=[1.05, 1.0, 0.92], split_lo=0.12, split_hi=0.62,
             contrast=0.30, saturation=1.10, gamma=1.16, lift=0.012)
_PJ = os.path.join(STYLE, 'palette.json')
if os.path.exists(_PJ):
    try: GRADE.update(json.load(open(_PJ)).get('grade', {}))
    except Exception: pass

# golge kurali: gunes ust-sol, alt=36 => golge uzunlugu = yukseklik / tan(36)
SUN_AZ_DIR = (0.5, 0.866)         # golgenin dustugu yon (x sag, y asagi), birim vektor degil: normalize edilir
SUN_ALT = 36.0


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def grade(col, g=None, exposure=None):
    g = dict(g or GRADE)
    if exposure is not None: g['exposure'] = exposure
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


# ------------------------------------------------------------ PNG (stdlib) okuma, bpy'den bagimsiz
def read_png(p):
    d = open(p, 'rb').read(); i = 8; idat = b''
    while i < len(d):
        l, t = struct.unpack('>I4s', d[i:i + 8]); c = d[i + 8:i + 8 + l]
        if t == b'IHDR': w, h, bd, ct = struct.unpack('>IIBB', c[:10])
        if t == b'IDAT': idat += c
        i += 12 + l
    ch = {6: 4, 2: 3, 0: 1, 4: 2}[ct]; raw = zlib.decompress(idat); st = w * ch
    out = np.zeros((h, st), np.uint8); pr = np.zeros(st, np.int32); p0 = 0
    for y in range(h):
        f = raw[p0]; ln = np.frombuffer(raw[p0 + 1:p0 + 1 + st], np.uint8).astype(np.int32); p0 += 1 + st
        if f == 0: r = ln
        elif f == 2: r = (ln + pr) & 255
        else:
            r = ln.copy()
            for x in range(st):
                a = r[x - ch] if x >= ch else 0; b = pr[x]; c = pr[x - ch] if x >= ch else 0
                if f == 1: r[x] = (ln[x] + a) & 255
                elif f == 3: r[x] = (ln[x] + (a + b) // 2) & 255
                else:
                    pp = a + b - c; pa = abs(pp - a); pb = abs(pp - b); pc = abs(pp - c)
                    r[x] = (ln[x] + (a if pa <= pb and pa <= pc else (b if pb <= pc else c))) & 255
        out[y] = r; pr = r
    a = out.reshape(h, w, ch).astype(f32) / 255.0
    if ch == 3: a = np.concatenate([a, np.ones((h, w, 1), f32)], -1)
    return a


def read_map(path):
    import bpy
    im = bpy.data.images.load(path)
    w, h = im.size
    buf = np.empty(w * h * 4, f32); im.pixels.foreach_get(buf)
    arr = buf.reshape(h, w, 4)[::-1, :, :3].copy()
    bpy.data.images.remove(im)
    return arr


def write_img(path, arr, fmt='JPEG', quality=90):
    import bpy
    h, w = arr.shape[:2]
    img = bpy.data.images.new('t', w, h, alpha=False)
    img.colorspace_settings.name = 'sRGB'
    buf = np.ones((h, w, 4), f32); buf[..., :3] = np.clip(arr[::-1], 0, 1)
    img.pixels.foreach_set(buf.ravel())
    sc = bpy.context.scene
    sc.render.image_settings.file_format = fmt
    if fmt == 'JPEG': sc.render.image_settings.quality = quality
    else: sc.render.image_settings.color_mode = 'RGB'
    img.save_render(path, scene=sc)
    bpy.data.images.remove(img)


# ------------------------------------------------------------ goruntu araclari
def resize(a, s):
    """Alfa-onceli (premultiplied) bilineer/alan ortalamali yeniden boyutlandirma (numpy)."""
    h, w = a.shape[:2]; nh, nw = max(1, int(round(h * s))), max(1, int(round(w * s)))
    p = a.copy(); p[..., :3] *= p[..., 3:4]
    if s < 1:   # kutu filtresi, tamsayi olmayan oran icin once ince grid
        k = 1.0 / s; ys = (np.arange(nh + 1) * k).astype(int).clip(0, h); xs = (np.arange(nw + 1) * k).astype(int).clip(0, w)
        ii = np.pad(p.cumsum(0).cumsum(1), ((1, 0), (1, 0), (0, 0)))
        S = ii[ys[1:], :][:, xs[1:]] - ii[ys[:-1], :][:, xs[1:]] - ii[ys[1:], :][:, xs[:-1]] + ii[ys[:-1], :][:, xs[:-1]]
        n = ((ys[1:] - ys[:-1])[:, None] * (xs[1:] - xs[:-1])[None, :])[..., None].astype(f32)
        o = S / np.maximum(n, 1)
    else:
        yy = (np.arange(nh) + 0.5) / s - 0.5; xx = (np.arange(nw) + 0.5) / s - 0.5
        y0 = np.floor(yy).astype(int); x0 = np.floor(xx).astype(int); fy = (yy - y0)[:, None, None]; fx = (xx - x0)[None, :, None]
        y0c = y0.clip(0, h - 1); y1c = (y0 + 1).clip(0, h - 1); x0c = x0.clip(0, w - 1); x1c = (x0 + 1).clip(0, w - 1)
        o = (p[y0c][:, x0c] * (1 - fx) + p[y0c][:, x1c] * fx) * (1 - fy) + (p[y1c][:, x0c] * (1 - fx) + p[y1c][:, x1c] * fx) * fy
    al = o[..., 3:4]; rgb = np.where(al > 1e-4, o[..., :3] / np.maximum(al, 1e-4), 0)
    return np.concatenate([rgb, al], -1).astype(f32)


def rotate(a, deg):
    if abs(deg) < 0.01: return a
    h, w = a.shape[:2]; r = math.radians(deg); c, s = math.cos(r), math.sin(r)
    S = int(math.ceil(math.hypot(h, w))); out = np.zeros((S, S, 4), f32)
    yy, xx = np.mgrid[0:S, 0:S].astype(f32); yy -= S / 2; xx -= S / 2
    sx = xx * c + yy * s + w / 2; sy = -xx * s + yy * c + h / 2
    x0 = np.floor(sx).astype(int); y0 = np.floor(sy).astype(int); fx = (sx - x0)[..., None]; fy = (sy - y0)[..., None]
    ok = (x0 >= 0) & (x0 < w - 1) & (y0 >= 0) & (y0 < h - 1); x0c = x0.clip(0, w - 2); y0c = y0.clip(0, h - 2)
    p = a.copy(); p[..., :3] *= p[..., 3:4]
    o = (p[y0c, x0c] * (1 - fx) + p[y0c, x0c + 1] * fx) * (1 - fy) + (p[y0c + 1, x0c] * (1 - fx) + p[y0c + 1, x0c + 1] * fx) * fy
    o = o * ok[..., None]
    al = o[..., 3:4]; rgb = np.where(al > 1e-4, o[..., :3] / np.maximum(al, 1e-4), 0)
    return np.concatenate([rgb, al], -1).astype(f32)


def blur(m, r):
    if r <= 0.3: return m
    k = int(max(1, round(r * 2))); ker = np.exp(-0.5 * (np.arange(-k * 2, k * 2 + 1) / max(r, 0.01)) ** 2).astype(f32); ker /= ker.sum()
    pd = k * 2
    t = np.pad(m, ((0, 0), (pd, pd)), mode='constant'); m = sum(ker[i] * t[:, i:i + m.shape[1]] for i in range(len(ker)))
    t = np.pad(m, ((pd, pd), (0, 0)), mode='constant'); return sum(ker[i] * t[i:i + m.shape[0]] for i in range(len(ker)))


def paste(canvas, spr, cx, cy, opacity=1.0):
    """spr (RGBA, alfa duz) merkezi (cx,cy) olacak sekilde canvas'a (H,W,3) normal kaynastirma."""
    h, w = spr.shape[:2]; x0 = int(round(cx - w / 2)); y0 = int(round(cy - h / 2))
    X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(canvas.shape[1], x0 + w), min(canvas.shape[0], y0 + h)
    if X1 <= X0 or Y1 <= Y0: return
    s = spr[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; a = s[..., 3:4] * opacity
    canvas[Y0:Y1, X0:X1] = canvas[Y0:Y1, X0:X1] * (1 - a) + s[..., :3] * a


def shadow_layer(canvas, spr, cx, cy, dx, dy, opacity, blur_r, tint, stretch=1.0):
    h, w = spr.shape[:2]; pad = int(abs(dx) + abs(dy) + blur_r * 4 + 6)
    al = np.zeros((h + 2 * pad, w + 2 * pad), f32); al[pad:pad + h, pad:pad + w] = spr[..., 3]
    al = blur(al, blur_r)
    S = np.zeros((h + 2 * pad, w + 2 * pad, 4), f32); S[..., :3] = np.array(tint, f32); S[..., 3] = al
    paste_mul(canvas, S, cx + dx, cy + dy, opacity)


def paste_mul(canvas, S, cx, cy, opacity):
    h, w = S.shape[:2]; x0 = int(round(cx - w / 2)); y0 = int(round(cy - h / 2))
    X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(canvas.shape[1], x0 + w), min(canvas.shape[0], y0 + h)
    if X1 <= X0 or Y1 <= Y0: return
    s = S[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; a = (s[..., 3:4] * opacity)
    canvas[Y0:Y1, X0:X1] = canvas[Y0:Y1, X0:X1] * (1 - a) + canvas[Y0:Y1, X0:X1] * s[..., :3] * a   # carpma: zemin dokusu korunur


# ------------------------------------------------------------ palet cikarma
def kmeans(px, k=6, it=12, seed=3):
    rng = np.random.RandomState(seed); c = px[rng.choice(len(px), k, replace=False)].copy()
    for _ in range(it):
        d = ((px[:, None, :] - c[None]) ** 2).sum(-1); l = d.argmin(1)
        for j in range(k):
            m = l == j
            if m.any(): c[j] = px[m].mean(0)
    cnt = np.bincount(l, minlength=k) / len(l)
    o = np.argsort(-cnt); return c[o], cnt[o]


def hexc(c): return '#%02x%02x%02x' % tuple(int(round(float(v) * 255)) for v in c)


def hsv(c):
    r, g, b = [float(x) for x in c]; mx, mn = max(r, g, b), min(r, g, b); d = mx - mn
    h = 0 if d == 0 else (((g - b) / d) % 6 if mx == r else ((b - r) / d + 2 if mx == g else (r - g) / d + 4)) * 60
    return round(h, 1), round(0 if mx == 0 else d / mx, 3), round(mx, 3)


def analyse_map(n, arr):
    sub = arr[::12, ::6].reshape(-1, 3)
    cen, cnt = kmeans(sub, 6)
    lum = float((arr[::8, ::8] * np.array([0.3, 0.59, 0.11], f32)).sum(-1).mean())
    mean = arr[::8, ::8].reshape(-1, 3).mean(0)
    p = np.percentile((arr[::8, ::8] * np.array([0.3, 0.59, 0.11], f32)).sum(-1), [2, 50, 98])
    return dict(name=NAMES[n], swatches=[dict(hex=hexc(c), share=round(float(s), 3), hsv=hsv(c)) for c, s in zip(cen, cnt)],
                mean_hex=hexc(mean), mean_luma=round(lum, 3), luma_p2_p50_p98=[round(float(x), 3) for x in p],
                ambient_tint=[round(float(v), 3) for v in (mean / max(mean.max(), 1e-3))]), mean


# ------------------------------------------------------------ nesne / ucak
_cache = {}


def world_sprite(name, state='ok'):
    k = (name, state)
    if k not in _cache:
        a = read_png(os.path.join(WORLD, '%s_%s.png' % (name, state)))
        m = json.load(open(os.path.join(WORLD, '_meta', name + '.json')))
        bb = m['bbox_px'][state]; bw = bb[2] - bb[0] + 1
        sc = (m['size'][0] * PX_PER_UNIT) / bw if m['cat'] not in ('yol',) else (m['size'][0] * PX_PER_UNIT) / a.shape[1]
        _cache[k] = (a, m, sc)
    return _cache[k]


def player_sprite(name):
    k = ('p', name)
    if k not in _cache:
        a = read_png(os.path.join(V4, 'sprite_%s.png' % name))
        ys, xs = np.where(a[..., 3] > 0.04)
        sc = (PLAYER_SPAN_UNITS * PX_PER_UNIT) / (xs.max() - xs.min() + 1)
        _cache[k] = (a, sc)
    return _cache[k]


def harmonize(spr, mean, amb=0.10):
    """Sprite'i zemine uydur: ortak split-tone/kontrast (pozlama 1.0: sprite zaten isikli) + zemin renginden hafif ortam sizmasi."""
    rgb = spr[..., :3]
    rgb = grade(rgb, exposure=1.0)
    lum = (rgb * np.array([0.3, 0.59, 0.11], f32)).sum(-1, keepdims=True)
    tint = mean / max(float((mean * np.array([0.3, 0.59, 0.11], f32)).sum()), 1e-3)
    rgb = rgb * (1 - amb) + rgb * np.clip(tint, 0.6, 1.5) * amb * 1.0 + 0 * lum
    out = spr.copy(); out[..., :3] = np.clip(rgb, 0, 1); return out


def put_ground(canvas, name, x, y, mean, rot=0.0, state='ok', shadow=True):
    a, m, sc = world_sprite(name, state)
    s = resize(a, sc); s = rotate(s, rot) if rot else s
    s = harmonize(s, mean)
    hgt = {'yapi': 14, 'tank': 6, 'arac': 5, 'kopru': 9, 'yol': 0}.get(m['cat'], 6) if not name.startswith('varil') else 4
    if name in ('radar_kule', 'depo_tanki', 'ucaksavar'): hgt = {'radar_kule': 20, 'depo_tanki': 10, 'ucaksavar': 7}[name]
    if shadow and hgt:
        L = hgt / math.tan(math.radians(SUN_ALT)) * 0.5     # px: birim*2 / ... kisa tutulur (kamera ust)
        nrm = math.hypot(*SUN_AZ_DIR); dx, dy = SUN_AZ_DIR[0] / nrm * L, SUN_AZ_DIR[1] / nrm * L
        shadow_layer(canvas, s, x, y, dx, dy, 0.66, 1.2 + L * 0.12, (0.30, 0.34, 0.46))
    paste(canvas, s, x, y)


def put_player(canvas, name, x, y, mean, bank=0.0):
    a, sc = player_sprite(name)
    s = resize(a, sc); s = rotate(s, bank) if bank else s
    s = harmonize(s, mean, 0.06)
    # ucak golgesi: yuksek irtifa => daha uzak, daha yumusak ve silik
    dx, dy = SH_PLANE['offset_px']
    shadow_layer(canvas, s, x, y, dx, dy, SH_PLANE['opacity'], SH_PLANE['blur_px'], SH_PLANE['tint'])
    paste(canvas, s, x, y)


SH_PLANE = dict(offset_px=[13, 24], opacity=0.42, blur_px=2.0, tint=[0.30, 0.34, 0.46], scale=0.96)


def write_shadow_json():
    nrm = math.hypot(*SUN_AZ_DIR)
    j = {'sun': {'from': 'ust-sol', 'azimuth_note': 'isik (-0.5,-0.866) yonunden gelir; golge (+0.5,+0.866) yonune duser (x sag, y asagi)',
                 'shadow_dir': [round(SUN_AZ_DIR[0] / nrm, 4), round(SUN_AZ_DIR[1] / nrm, 4)], 'altitude_deg': SUN_ALT},
         'units': 'ekran px (1 birim = 2 px); oyuncu ucagi ~23 birim = 46 px kanat',
         'blend': 'multiply (zemin dokusu golgede gorunur kalir): out = bg * (1 - a) + bg * tint * a',
         'player': {'offset_px': SH_PLANE['offset_px'], 'opacity': SH_PLANE['opacity'], 'blur_px': SH_PLANE['blur_px'],
                    'tint_rgb': SH_PLANE['tint'], 'scale': SH_PLANE['scale'],
                    'note': 'sprite alfasinin kopyasi; ucak yukseldikce offset artar: offset = base * (1 + 0.5*altitude01)'},
         'enemy_air': {'offset_px': [9, 16], 'opacity': 0.30, 'blur_px': 2.2, 'tint_rgb': SH_PLANE['tint']},
         'ground': {'formula': 'length_px = height_units / tan(altitude) * 0.5; dir = shadow_dir; opacity 0.66; blur = 1.2 + 0.12*length',
                    'tint_rgb': [0.30, 0.34, 0.46], 'opacity': 0.66,
                    'height_units': {'yapi': 14, 'tank': 6, 'arac': 5, 'kopru': 9, 'varil': 4, 'radar_kule': 20, 'depo_tanki': 10, 'ucaksavar': 7, 'yol': 0}},
         'projectiles': {'offset_px': [4, 7], 'opacity': 0.25, 'blur_px': 1.0},
         'explosions': {'ground_flash_radius_mult': 1.6, 'tint_rgb': [1.0, 0.7, 0.4], 'opacity': 0.25}}
    json.dump(j, open(os.path.join(STYLE, 'shadow.json'), 'w'), indent=1, ensure_ascii=False)


# ------------------------------------------------------------ sahne dizilimleri (ekran px, 960x540 kirpma)
def interp(pairs, y):
    pairs = np.array(pairs, f32); return float(np.interp(y, pairs[:, 0], pairs[:, 1]))


def scene(n, A):
    """-> (y0, [(kind, name, x, y, rot)], player_xy). Koordinatlar KIRPMA icinde px."""
    P = []
    if n == 1:
        br = A['bridges_y_x_width']
        by, bx, bw = br[0][0], br[0][1], br[0][2]
        y0 = int(by * 2 - 300)
        P += [('g', 'kopru_orta_kemer', bx * 2, by * 2 - y0, 0), ('g', 'kopru_ayak_sol', bx * 2 - 62, by * 2 - y0, 0), ('g', 'kopru_ayak_sag', bx * 2 + 62, by * 2 - y0, 0)]
        for dy_, nm in ((-190, 'tank_orta'), (120, 'kamyon'), (240, 'tank_hafif')):
            yy = (y0 + 300 + dy_) / 2; xr = interp(A['road_center'], yy) * 2
            P.append(('g', nm, xr, 300 + dy_, 0))
        fs = A['farm_sites_x_y_r']
        for (sx, sy, r) in fs:
            if y0 < sy * 2 < y0 + 540: P += [('g', 'ev_kiremit', sx * 2 - 20, sy * 2 - y0, 8), ('g', 'ambar', sx * 2 + 36, sy * 2 - y0 - 24, 0), ('g', 'ev_duz', sx * 2 + 12, sy * 2 - y0 + 44, -10)]
        return y0, P, (480, 440)
    if n == 2:
        pads = A['oil_pads_x_y_size']; y0 = int(pads[0][1] * 2 - 180)
        px, py = pads[0][0] * 2, pads[0][1] * 2 - y0
        P += [('g', 'depo_tanki', px + 66, py - 8, 0), ('g', 'tanker', px - 8, py + 50, 90), ('g', 'varil_kirmizi', px - 52, py - 40, 0), ('g', 'varil_mavi', px - 38, py - 34, 0), ('g', 'varil_sari', px - 52, py - 22, 0), ('g', 'varil4_kirmizi', px - 46, py + 4, 0)]
        p2 = pads[1]; P += [('g', 'ucaksavar', p2[0] * 2 + 50, p2[1] * 2 - y0 - 30, 0), ('g', 'radar_kule', p2[0] * 2 - 70, p2[1] * 2 - y0 - 10, 0), ('g', 'kamyon', p2[0] * 2 + 10, p2[1] * 2 - y0 + 60, 30)]
        return y0, P, (400, 440)
    if n == 3:
        y0 = 2700; cl = A['coast_left_y_x']
        xl = interp([[a, b] for a, b in cl], (y0 + 250) / 2) * 2
        P += [('g', 'bunker_sahil', xl + 20, 250, 0), ('g', 'ucaksavar', xl + 60, 340, 0), ('g', 'tanker', xl + 34, 140, 0)]
        return y0, P, (520, 440)
    if n == 4:
        y0 = 3000; ax = A['glacier_axis_y_x']
        xa = interp(ax, (y0 + 270) / 2) * 2
        P += [('g', 'tank_orta', xa - 60, 150, 8), ('g', 'tank_hafif', xa + 30, 230, -6), ('g', 'ucaksavar', xa + 90, 120, 0), ('g', 'kamyon', xa - 100, 330, 0), ('g', 'bunker_sahil', xa + 110, 380, 0)]
        return y0, P, (xa, 440)
    if n == 5:
        y0 = 2600
        P += [('g', 'ucaksavar', 160, 200, 0), ('g', 'radar_kule', 790, 150, 0), ('g', 'depo_tanki', 120, 380, 0), ('g', 'tank_agir', 760, 360, 6), ('g', 'kamyon', 300, 90, 0), ('g', 'karargah', 220, 300, 0)]
        return y0, P, (480, 440)
    y0 = 3300
    hx = interp(A['highway_center_y_x'], (y0 + 270) / 2) * 2
    P += [('g', 'tank_orta', hx, 160, 0), ('g', 'kamyon', hx, 300, 0), ('g', 'tank_hafif', 140, 330, 0), ('g', 'ucaksavar', 820, 220, 0), ('g', 'depo_tanki', 700, 440, 0)]
    return y0, P, (480, 440)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    maps = [int(a) for a in args[1:]] if args and args[0] == '--maps' else [1, 2, 3, 4, 5, 6]
    os.makedirs(STYLE, exist_ok=True)
    pj = {}
    if os.path.exists(_PJ):
        try: pj = json.load(open(_PJ))
        except Exception: pj = {}
    maps_pal = pj.get('maps', {}); means = {}
    for n in maps:
        arr = read_map(os.path.join(MAPS, 'map_%d.png' % n))
        info, mean = analyse_map(n, arr); info['player_sprite'] = PLANE[n]; maps_pal[str(n)] = info; means[n] = mean
        A = json.load(open(os.path.join(MAPS, 'map_anchors_%d.json' % n)))
        y0, objs, (ppx, ppy) = scene(n, A)
        y0 = int(np.clip(y0, 0, arr.shape[0] - SH))
        canvas = arr[y0:y0 + SH].copy()
        order = sorted(objs, key=lambda o: ({'yol': 0}.get(o[1][:3], 1), o[3]))
        for (_, nm, x, y, rot) in order: put_ground(canvas, nm, x, y, mean, rot)
        put_player(canvas, PLANE[n], ppx, ppy, mean, bank=0)
        # ayni isik/olcek kontrolu icin: sagda olcek cetveli (46 px = 23 birim)
        canvas[SH - 14:SH - 12, 20:20 + 46] = 1.0
        write_img(os.path.join(STYLE, 'compose_%d.jpg' % n), np.clip(canvas, 0, 1), 'JPEG', 90)
        del arr; print('compose', n, 'y0', y0, flush=True)
    # palet ayrisikligi: bolgeler arasi ortalama renk uzakligi
    keys = sorted(means)
    pj['maps'] = maps_pal
    pj['grade'] = GRADE
    pj['scale'] = {'px_per_unit': PX_PER_UNIT, 'player_span_units': PLAYER_SPAN_UNITS, 'player_span_px': PLAYER_SPAN_UNITS * PX_PER_UNIT,
                   'ground_px_per_sprite_px': 'size_units*2 / meta.bbox_px.ok width (~0.29)'}
    if len(keys) > 1:
        pj['min_pairwise_mean_color_distance'] = round(min(float(np.linalg.norm(means[a] - means[b])) for a in keys for b in keys if a < b), 3)
    json.dump(pj, open(_PJ, 'w'), indent=1, ensure_ascii=False)
    write_shadow_json()
    print('ok')


main()
