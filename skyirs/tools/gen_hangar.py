#!/usr/bin/env python3
"""Skyirs hangar (ucak secim) ekran taslagi: ustten gorunumlu hangar zemini, donen platform, 6'li ucak seridi,
kilitli ucaklar (silüet + kilit), istatistik paneli. Cikti: hangar/hangar_start.png (4 ucak acik) ve hangar/hangar_mid.png (8 ucak acik).
Bagimliliksiz saf Python; ucaklar art_hd/*.png (64x64) dosyalarindan okunur. Tum cizimler ozgun."""
import os, sys, math, random, zlib, struct, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = f'{ROOT}/hangar'
W, H = 480, 270

FONT = {
 'A': '01110,10001,10001,11111,10001,10001,10001', 'B': '11110,10001,10001,11110,10001,10001,11110', 'C': '01110,10001,10000,10000,10000,10001,01110',
 'D': '11110,10001,10001,10001,10001,10001,11110', 'E': '11111,10000,10000,11110,10000,10000,11111', 'F': '11111,10000,10000,11110,10000,10000,10000',
 'G': '01110,10001,10000,10111,10001,10001,01111', 'H': '10001,10001,10001,11111,10001,10001,10001', 'I': '01110,00100,00100,00100,00100,00100,01110',
 'J': '00111,00010,00010,00010,00010,10010,01100', 'K': '10001,10010,10100,11000,10100,10010,10001', 'L': '10000,10000,10000,10000,10000,10000,11111',
 'M': '10001,11011,10101,10101,10001,10001,10001', 'N': '10001,11001,10101,10011,10001,10001,10001', 'O': '01110,10001,10001,10001,10001,10001,01110',
 'P': '11110,10001,10001,11110,10000,10000,10000', 'Q': '01110,10001,10001,10001,10101,10010,01101', 'R': '11110,10001,10001,11110,10100,10010,10001',
 'S': '01111,10000,10000,01110,00001,00001,11110', 'T': '11111,00100,00100,00100,00100,00100,00100', 'U': '10001,10001,10001,10001,10001,10001,01110',
 'V': '10001,10001,10001,10001,10001,01010,00100', 'W': '10001,10001,10001,10101,10101,11011,10001', 'X': '10001,10001,01010,00100,01010,10001,10001',
 'Y': '10001,10001,01010,00100,00100,00100,00100', 'Z': '11111,00001,00010,00100,01000,10000,11111',
 '0': '01110,10001,10011,10101,11001,10001,01110', '1': '00100,01100,00100,00100,00100,00100,01110', '2': '01110,10001,00001,00010,00100,01000,11111',
 '3': '11110,00001,00001,01110,00001,00001,11110', '4': '00010,00110,01010,10010,11111,00010,00010', '5': '11111,10000,11110,00001,00001,10001,01110',
 '6': '00110,01000,10000,11110,10001,10001,01110', '7': '11111,00001,00010,00100,01000,01000,01000', '8': '01110,10001,10001,01110,10001,10001,01110',
 '9': '01110,10001,10001,01111,00001,00010,01100', '-': '00000,00000,00000,11111,00000,00000,00000', ' ': '00000,00000,00000,00000,00000,00000,00000',
 '<': '00010,00100,01000,10000,01000,00100,00010', '>': '01000,00100,00010,00001,00010,00100,01000', ':': '00000,00100,00000,00000,00100,00000,00000',
 '/': '00001,00010,00010,00100,01000,01000,10000', '.': '00000,00000,00000,00000,00000,00000,00100', '+': '00000,00100,00100,11111,00100,00100,00000',
}


SHORT = {'p51': 'P-51', 'f86': 'F-86', 'f16': 'F-16', 'typhoon': 'TYPHOON', 'zero': 'ZERO'}


def hx(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def lit(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def noise(x, y, seed=0):
    return (math.sin(x * 12.9898 + y * 78.233 + seed * 37.719) * 43758.5453) % 1.0


class Cv:
    def __init__(s):
        s.p = [[(0, 0, 0)] * W for _ in range(H)]

    def px(s, x, y, c, a=1.0):
        x = int(x); y = int(y)
        if 0 <= x < W and 0 <= y < H:
            s.p[y][x] = c if a >= 1 else mix(s.p[y][x], c, a)

    def rect(s, x, y, w, h, c, a=1.0):
        for j in range(int(y), int(y + h)):
            for i in range(int(x), int(x + w)):
                s.px(i, j, c, a)

    def ell(s, cx, cy, rx, ry, c, a=1.0):
        for j in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for i in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((i + .5 - cx) / rx) ** 2 + ((j + .5 - cy) / ry) ** 2 <= 1:
                    s.px(i, j, c, a)

    def ring(s, cx, cy, r0, r1, c, a=1.0):
        for j in range(int(cy - r1) - 1, int(cy + r1) + 2):
            for i in range(int(cx - r1) - 1, int(cx + r1) + 2):
                d = math.hypot(i + .5 - cx, j + .5 - cy)
                if r0 <= d <= r1:
                    s.px(i, j, c, a)

    def line(s, x1, y1, x2, y2, c, a=1.0):
        n = int(max(abs(x2 - x1), abs(y2 - y1))) + 1
        for i in range(n + 1):
            t = i / max(1, n)
            s.px(round(x1 + (x2 - x1) * t), round(y1 + (y2 - y1) * t), c, a)

    def text(s, x, y, t, scale=1, c=(255, 255, 255), shadow=None, align='l'):
        w = len(t) * 6 * scale - scale
        if align == 'c':
            x -= w // 2
        elif align == 'r':
            x -= w
        for sh in ([(1, 1, shadow)] if shadow else []) + [(0, 0, c)]:
            cx = x
            for ch in t.upper():
                g = FONT.get(ch, FONT[' ']).split(',')
                for r, row in enumerate(g):
                    for k, v in enumerate(row):
                        if v == '1':
                            s.rect(cx + k * scale + sh[0] * scale, y + r * scale + sh[1] * scale, scale, scale, sh[2])
                cx += 6 * scale

    def blit(s, spr, ox, oy, scale=1, silhouette=None, alpha=1.0):
        h = len(spr); w = len(spr[0])
        for y in range(h):
            for x in range(w):
                c = spr[y][x]
                if c and c[3] > 8:
                    col = silhouette if silhouette else c[:3]
                    a = alpha * c[3] / 255.0
                    for dy in range(scale):
                        for dx in range(scale):
                            s.px(ox + x * scale + dx, oy + y * scale + dy, col, a)


def load_png(path):
    d = open(path, 'rb').read()
    w, h = struct.unpack('>II', d[16:24])
    i = 33; idat = b''
    while i < len(d):
        n = struct.unpack('>I', d[i:i + 4])[0]; t = d[i + 4:i + 8]
        if t == b'IDAT':
            idat += d[i + 8:i + 8 + n]
        i += 12 + n
    raw = zlib.decompress(idat)
    stride = 1 + w * 4
    out = []
    for y in range(h):
        row = raw[y * stride + 1:(y + 1) * stride]
        out.append([tuple(row[x * 4:x * 4 + 4]) if row[x * 4 + 3] else None for x in range(w)])
    return out


# ---------------- HANGAR ZEMINI ----------------
def floor(c):
    base = hx('#59616a')
    for y in range(H):
        for x in range(W):
            n = noise(x, y, 1)
            col = lit(base, .9 + n * .12)
            if x % 48 == 0 or y % 48 == 0:
                col = lit(col, .72)
            elif (x % 48 == 1 or y % 48 == 1):
                col = lit(col, 1.08)
            c.p[y][x] = col
    r = random.Random(5)
    for _ in range(9):                      # yag lekeleri
        c.ell(r.randrange(20, 460), r.randrange(40, 250), r.randrange(6, 16), r.randrange(3, 8), (28, 30, 34), .22)
    for _ in range(40):                     # catlak/cizik
        x = r.randrange(W); y = r.randrange(H); c.line(x, y, x + r.randrange(-8, 8), y + r.randrange(3, 10), lit(base, .6), .5)


def hazard(c, x, y, w, h):
    for j in range(h):
        for i in range(w):
            c.px(x + i, y + j, hx('#e8b82a') if ((i + j) // 5) % 2 == 0 else hx('#1c1c1e'))
    c.rect(x, y, w, 1, (0, 0, 0)); c.rect(x, y + h - 1, w, 1, (0, 0, 0))


def barrel(c, x, y, col):
    c.ell(x, y + 2, 9, 9, (20, 20, 24), .5)
    c.ell(x, y, 8, 8, lit(col, .7)); c.ell(x, y, 7, 7, col); c.ring(x, y, 4.5, 6, lit(col, 1.25)); c.ell(x - 2, y - 2, 2, 2, lit(col, 1.5))
    c.ring(x, y, 7, 8, (20, 20, 24)); c.px(x + 3, y + 2, (30, 30, 30)); c.px(x - 3, y + 3, (30, 30, 30))


def crate(c, x, y, w, h, col=(150, 110, 60)):
    c.rect(x + 2, y + 3, w, h, (20, 20, 24), .45)
    c.rect(x, y, w, h, col); c.rect(x, y, w, 2, lit(col, 1.25)); c.rect(x, y + h - 2, w, 2, lit(col, .7))
    c.rect(x, y, 2, h, lit(col, 1.15)); c.rect(x + w - 2, y, 2, h, lit(col, .7))
    c.line(x + 2, y + 2, x + w - 3, y + h - 3, lit(col, .6)); c.line(x + w - 3, y + 2, x + 2, y + h - 3, lit(col, .6))
    c.rect(x, y, w, 1, (0, 0, 0), .5)


def toolchest(c, x, y):
    c.rect(x + 2, y + 3, 40, 22, (20, 20, 24), .45)
    c.rect(x, y, 40, 22, (170, 44, 36)); c.rect(x, y, 40, 3, (214, 84, 70)); c.rect(x, y + 19, 40, 3, (110, 28, 24))
    for k in range(4):
        c.rect(x + 3 + k * 9, y + 5, 7, 12, (130, 34, 28)); c.rect(x + 3 + k * 9, y + 5, 7, 1, (214, 100, 84)); c.rect(x + 5 + k * 9, y + 10, 3, 1, (220, 220, 220))
    c.rect(x, y, 40, 1, (0, 0, 0), .5)


def tires(c, x, y):
    for k in range(3):
        c.ell(x + 1, y + 2 + k, 9, 9, (16, 16, 18), .5)
    c.ell(x, y, 9, 9, (26, 26, 30)); c.ring(x, y, 3, 6.5, (44, 44, 50)); c.ell(x, y, 3, 3, (170, 170, 176)); c.ell(x - 1, y - 1, 1.4, 1.4, (230, 230, 236))


def workbench(c, x, y, w):
    c.rect(x + 2, y + 3, w, 18, (20, 20, 24), .45)
    c.rect(x, y, w, 18, (96, 72, 46)); c.rect(x, y, w, 2, (140, 108, 70)); c.rect(x, y + 16, w, 2, (60, 44, 30))
    for k in range(0, w, 6):
        c.line(x + k, y + 2, x + k, y + 16, (84, 62, 40), .6)
    c.rect(x + 6, y + 5, 8, 8, (80, 84, 90)); c.rect(x + 7, y + 6, 6, 2, (160, 164, 170))       # mengene
    c.rect(x + w - 22, y + 5, 14, 6, (200, 190, 80)); c.rect(x + w - 21, y + 6, 12, 1, (240, 232, 140))   # alet seti
    c.ell(x + w // 2, y + 9, 3, 3, (40, 40, 44))


def hose(c, pts, col):
    for a, b in zip(pts, pts[1:]):
        c.line(a[0], a[1], b[0], b[1], col); c.line(a[0], a[1] + 1, b[0], b[1] + 1, lit(col, .6))


def hangar_bg(c):
    floor(c)
    # tavan kirisi golgeleri (ustten isik)
    for x in range(0, W, 120):
        c.rect(x, 0, 14, H, (0, 0, 0), .08)
    # ust duvar seridi
    for y in range(0, 30):
        for x in range(W):
            col = (74, 80, 88) if (x // 3) % 2 == 0 else (62, 68, 76)
            c.px(x, y, lit(col, 1.1 - y / 30 * .35))
    c.rect(0, 28, W, 2, (20, 22, 26))
    hazard(c, 0, 30, W, 5)
    # duvar lambalari
    for x in (60, 190, 330, 440):
        c.rect(x - 12, 4, 24, 4, (30, 30, 34)); c.rect(x - 10, 5, 20, 2, (255, 246, 200))
        c.ell(x, 20, 40, 18, (255, 244, 200), .06)
    # sol/sag kenar esyalar
    toolchest(c, 8, 44); toolchest(c, 8, 70)
    workbench(c, 6, 108, 60)
    barrel(c, 22, 150, hx('#b6402e')); barrel(c, 40, 152, hx('#3a6aa6')); barrel(c, 31, 166, hx('#c8a42a'))
    crate(c, 8, 186, 22, 18); crate(c, 34, 190, 18, 16, (130, 96, 56))
    tires(c, 460, 56); tires(c, 448, 76)
    hose(c, [(470, 100), (440, 112), (410, 108), (380, 120)], (210, 150, 40))
    hose(c, [(290, 36), (300, 52), (296, 68)], (40, 40, 46))


def platform(c, cx, cy, r):
    c.ell(cx + 3, cy + 5, r + 4, r + 2, (10, 10, 14), .4)
    for j in range(int(cy - r), int(cy + r) + 1):
        for i in range(int(cx - r), int(cx + r) + 1):
            d = math.hypot(i - cx, j - cy)
            if d <= r:
                n = noise(i, j, 9)
                c.px(i, j, lit(hx('#6f7882'), .92 + n * .1 - d / r * .12))
    c.ring(cx, cy, r - 3, r, hx('#e8b82a')); c.ring(cx, cy, r - 5, r - 4, (24, 24, 28))
    for k in range(24):                              # zemin cizgileri
        a = k * math.pi / 12
        if k % 2 == 0:
            for t in range(r - 14, r - 5):
                c.px(cx + math.cos(a) * t, cy + math.sin(a) * t, hx('#e8b82a'))
    c.ring(cx, cy, 16, 17, (240, 240, 240), .5)
    c.ell(cx - 14, cy - 18, r * .85, r * .5, (255, 248, 214), .06)


def spot(c, cx, cy, r):
    for k in range(6, 0, -1):
        c.ell(cx, cy, r + k * 14, r * .9 + k * 12, (255, 244, 210), .03)


def lock_icon(c, cx, cy, col=(230, 200, 80)):
    c.rect(cx - 6, cy - 1, 12, 9, col); c.rect(cx - 6, cy - 1, 12, 1, lit(col, 1.3)); c.rect(cx - 6, cy + 7, 12, 1, lit(col, .6))
    c.ring(cx, cy - 2, 3, 5, col); c.rect(cx - 5, cy - 3, 2, 3, col); c.rect(cx + 3, cy - 3, 2, 3, col)
    c.rect(cx - 1, cy + 2, 2, 3, (50, 40, 20))


def bar(c, x, y, v, vmax, col, segs=10):
    n = int(round(v / vmax * segs))
    for i in range(segs):
        on = i < n
        c.rect(x + i * 10, y, 8, 6, lit(col, 1.0) if on else (34, 38, 46))
        if on:
            c.rect(x + i * 10, y, 8, 2, lit(col, 1.35)); c.rect(x + i * 10, y + 4, 8, 2, lit(col, .7))


def star(c, x, y, on):
    col = (250, 214, 70) if on else (60, 64, 72)
    for dy in range(-3, 4):
        w = 3 - abs(dy)
        c.rect(x - w, y + dy, w * 2 + 1, 1, col)


def screen(sel, unlocked_level, sprites, data, title):
    c = Cv()
    hangar_bg(c)
    cx, cy = 150, 108
    platform(c, cx, cy, 66)
    spot(c, cx, cy, 60)
    a = data[sel]
    locked = a['unlock'] > unlocked_level
    spr = sprites[a['id']]
    # buyuk ucak (2x), golgeli
    c.blit(spr, cx - 64 + 5, cy - 64 + 8, 2, silhouette=(14, 16, 20), alpha=.45)
    if locked:
        c.blit(spr, cx - 64, cy - 64, 2, silhouette=(30, 34, 42))
        lock_icon(c, cx, cy - 6, (230, 200, 80))
        c.text(cx, cy + 12, 'LOCKED', 2, (255, 120, 100), (0, 0, 0), 'c')
    else:
        c.blit(spr, cx - 64, cy - 64, 2)
    # ust serit
    c.text(10, 8, 'HANGAR', 2, (255, 244, 170), (60, 30, 10))
    c.text(W - 10, 8, title, 1, (230, 236, 244), (0, 0, 0), 'r')
    c.text(W - 10, 18, 'AIRCRAFT %d/%d' % (sum(1 for d in data if d['unlock'] <= unlocked_level), len(data)), 1, (170, 210, 255), (0, 0, 0), 'r')
    # panel
    px, py, pw, ph = 296, 40, 176, 142
    c.rect(px, py, pw, ph, (16, 20, 28), .9)
    c.rect(px, py, pw, 1, (120, 140, 170)); c.rect(px, py + ph - 1, pw, 1, (50, 60, 76)); c.rect(px, py, 1, ph, (96, 112, 140)); c.rect(px + pw - 1, py, 1, ph, (50, 60, 76))
    c.rect(px + 1, py + 1, pw - 2, 3, (60, 90, 140))
    c.text(px + 8, py + 10, a['label'], 2, (255, 230, 120), (50, 24, 8))
    c.text(px + 8, py + 28, '%d  %s  %s' % (a['year'], a['country'], a['era'].upper()), 1, (160, 190, 220))
    rows = [('SPEED', a['speed'], 10, (90, 200, 255)), ('ARMOR', a['armor'], 160, (120, 220, 120)), ('FIRE RATE', a['fire'], 10, (255, 210, 80)),
            ('DAMAGE', a['damage'], 14, (255, 120, 90)), ('BOMB', a['bomb'], 5, (220, 130, 255))]
    for i, (lab, v, vm, col) in enumerate(rows):
        yy = py + 44 + i * 15
        c.text(px + 8, yy - 1, lab, 1, (210, 220, 235))
        bar(c, px + 70, yy, v, vm, col)
    # ucak seviyesi + yakit/bomba gostergesi
    c.text(px + 8, py + 122, 'LEVEL', 1, (210, 220, 235))
    lvl = 1 if not locked else 0
    for k in range(5):
        star(c, px + 52 + k * 12, py + 125, k < lvl)
    c.text(px + 116, py + 122, 'BOMB', 1, (210, 220, 235))
    c.rect(px + 142, py + 121, 28, 7, (34, 38, 46)); c.rect(px + 143, py + 122, 0 if locked else 4, 5, (220, 130, 255))
    # seritteki ucaklar (6 gorunur)
    n = len(data)
    start = max(0, min(n - 6, sel - 2))
    c.rect(0, 186, W, 68, (12, 14, 20), .55)
    for k in range(6):
        i = start + k
        d = data[i]
        x0 = 12 + k * 76
        lk = d['unlock'] > unlocked_level
        c.rect(x0 + 2, 190, 68, 64, (20, 26, 36), .8)
        if lk:
            c.blit(sprites[d['id']], x0 + 4, 190, 1, silhouette=(40, 46, 56))
            lock_icon(c, x0 + 36, 214, (180, 160, 80))
            c.text(x0 + 36, 236, 'LV %d' % d['unlock'], 1, (255, 150, 120), (0, 0, 0), 'c')
        else:
            c.blit(sprites[d['id']], x0 + 4, 190, 1)
        if i == sel:
            col = (255, 230, 90)
            for (ax, ay) in ((x0 + 2, 190), (x0 + 70, 190), (x0 + 2, 254), (x0 + 70, 254)):
                pass
            c.rect(x0 + 1, 189, 70, 2, col); c.rect(x0 + 1, 253, 70, 2, col); c.rect(x0 + 1, 189, 2, 66, col); c.rect(x0 + 69, 189, 2, 66, col)
        c.rect(x0 + 2, 243, 68, 11, (10, 12, 18), .88)
        c.text(x0 + 36, 246, SHORT.get(d['id'], d['label']), 1, (200, 210, 225) if not lk else (110, 118, 130), (0, 0, 0), 'c') if not lk or True else None
    if start > 0:
        c.text(4, 214, '<', 2, (255, 230, 120))
    if start + 6 < n:
        c.text(W - 14, 214, '>', 2, (255, 230, 120))
    c.text(W // 2, 259, '< >  SELECT      A  CONFIRM      B  BACK      OPTIONS: MENU', 1, (190, 200, 215), (0, 0, 0), 'c')
    # vignette
    for y in range(H):
        for x in range(W):
            d = math.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2))
            f = 1 - max(0, d - .8) * .5
            c.p[y][x] = tuple(int(v * f) for v in c.p[y][x])
    return c


def save(c, path, sc=2):
    rows = []
    for y in range(H):
        row = b''.join(bytes(c.p[y][x]) * sc for x in range(W))
        rows.extend([row] * sc)
    raw = b''.join(b'\x00' + r for r in rows)

    def ch(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', W * sc, H * sc, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))


def main():
    os.makedirs(OUT, exist_ok=True)
    data = json.load(open(f'{ROOT}/data/aircraft_v2.json'))
    sprites = {d['id']: load_png(f'{ROOT}/art_hd/p_{d["id"]}.png') for d in data}
    bgc = Cv(); hangar_bg(bgc); platform(bgc, 150, 108, 66); spot(bgc, 150, 108, 60)
    os.makedirs(f'{ROOT}/godot/assets', exist_ok=True)
    save(bgc, f'{ROOT}/godot/assets/hangar_bg.png')
    save(screen(0, 0, sprites, data, 'GAME START'), f'{OUT}/hangar_start.png')
    save(screen(6, 2, sprites, data, 'LEVEL 2 CLEARED'), f'{OUT}/hangar_mid.png')
    save(screen(10, 2, sprites, data, 'LEVEL 2 CLEARED'), f'{OUT}/hangar_locked.png')
    print('hangar ekranlari ->', OUT)


if __name__ == '__main__':
    main()
