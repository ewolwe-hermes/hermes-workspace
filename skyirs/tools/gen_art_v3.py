#!/usr/bin/env python3
"""Skyirs sanat uretici v3 (bagimliliksiz, saf Python): 32x32 detayli ucaklar, 6 zemin karosu, mermiler, aleviler.
Cikti: art/*.png (RGBA, Godot'ya dogrudan aktarilir) + art/preview.png. Tum sekiller bu betikte cizilir (ozgun)."""
import os, math, random, zlib, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f'{ROOT}/art'
S = 32


def hx(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def lit(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def png(path, w, h, px):
    raw = b''.join(b'\x00' + b''.join(bytes(px[y][x]) if px[y][x] else b'\x00\x00\x00\x00' for x in range(w)) for y in range(h))
    def ch(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    # RGBA: px[y][x] = (r,g,b,a) veya None
    data = b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b'')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(data)


def blank(w, h):
    return [[None] * w for _ in range(h)]


def inside(poly, x, y):
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def fill(mask, poly, key):
    for y in range(S):
        for x in range(S):
            d = abs(x + 0.5 - 16)
            if inside(poly, d, y + 0.5):
                mask[y][x] = key


# ---------------- UCAKLAR ----------------
# parca sirasi: arkadan one cizilir. Poligonlar (dx, y): merkezden uzaklik, yukaridan asagi (burun ustte)
A = {
 'spitfire': dict(
   wing=[(2, 11.5), (8, 10.5), (12.5, 11.5), (15, 14), (15, 16.5), (11, 18.5), (2, 19.5)],
   tail=[(1.5, 24), (5.5, 24.5), (6.5, 26.5), (5, 27.5), (1.5, 27.5)],
   body=[(0, 3.5), (1.6, 4.5), (2.5, 9), (2.6, 14), (2.2, 21), (1.2, 27.5), (0, 28.5)],
   canopy=[(0, 10), (1.3, 11), (1.4, 14.5), (0, 15.5)], prop=True,
   cols=('#5a6b73', '#8f9ca3', '#2f3a40', '#d9d4c0'), camo=('#4b5a4a', '#7d8a86'), mark='round'),
 'p51': dict(
   wing=[(2.2, 12), (14.5, 12.8), (15, 16), (2.2, 18.2)],
   tail=[(1.5, 24.5), (5.5, 25), (6, 27), (1.5, 27.5)],
   body=[(0, 3), (1.4, 4), (2.2, 8), (2.4, 14), (2, 21), (1, 28), (0, 29)],
   canopy=[(0, 11), (1.4, 12), (1.4, 16.5), (0, 17.5)], prop=True,
   cols=('#b9c0c4', '#e8edf0', '#6d767b', '#d4a437'), camo=None, mark='star'),
 'f86': dict(
   wing=[(2.4, 10), (14.5, 18.5), (14.5, 21), (2.4, 19.5)],
   tail=[(1.6, 25), (6.5, 28), (6.5, 29.5), (1.6, 28.5)],
   body=[(0, 1), (1.6, 2.5), (2.6, 7), (2.6, 21), (1.8, 28), (0, 30.5)],
   canopy=[(0, 7), (1.3, 8.5), (1.3, 12.5), (0, 13)], intake=2.0,
   cols=('#aab4ba', '#dfe6ea', '#5f686e', '#cc3b2e'), camo=None, mark='round'),
 'f16': dict(
   wing=[(2.5, 13.5), (11, 19), (11, 22), (2.6, 23)],
   strake=[(2.2, 8), (4.8, 14.5), (2.5, 14.5)],
   tail=[(2.3, 24.5), (7, 27.5), (7, 29.5), (2.3, 28.5)],
   body=[(0, 0.5), (1.2, 3), (2.4, 9), (2.8, 20), (2.3, 29), (0, 30.5)],
   canopy=[(0, 6), (1.4, 8), (1.4, 13), (0, 14)], intake=1.0,
   cols=('#7e8a94', '#aab5be', '#434d56', '#e8a33c'), camo=('#6b7882', '#95a0a9'), mark='dot'),
 'f35': dict(
   wing=[(3, 11.5), (12.8, 19), (12.8, 22.5), (3, 22.5)],
   tail=[(2.6, 24.5), (7.5, 27), (7.5, 29.5), (2.6, 29)],
   body=[(0, 0.5), (1.8, 3.5), (3, 10), (3.2, 22), (2.2, 28.5), (0, 30)],
   canopy=[(0, 6), (1.6, 8), (1.6, 13), (0, 14)],
   cols=('#59636b', '#8a95a0', '#2c343b', '#c8ccd0'), camo=None, mark='dot'),
 'rafale': dict(
   wing=[(2.4, 13), (12.5, 26.5), (12.5, 28.5), (2.4, 28.5)],
   canard=[(1.6, 8), (6.2, 10.5), (6.2, 12), (1.8, 12.2)],
   tail=[(2.2, 27), (5, 29), (2.2, 30)],
   body=[(0, 0.5), (1.4, 3.5), (2.5, 10), (2.7, 24), (2, 30), (0, 31)],
   canopy=[(0, 6), (1.4, 8), (1.4, 13.5), (0, 14.5)], intake=1.5,
   cols=('#9aa7b3', '#cbd6df', '#505c68', '#2a5db0'), camo=None, mark='round'),
 'typhoon': dict(
   wing=[(2.6, 13), (13.5, 27), (13.5, 29), (2.6, 28.5)],
   canard=[(1.8, 7), (7.4, 9.8), (7.4, 11.4), (2, 11.8)],
   tail=[(2.4, 27), (5.5, 29), (2.4, 30.5)],
   body=[(0, 0.5), (1.5, 3.5), (2.7, 10), (3.3, 24), (2.8, 30.5), (0, 30)],
   canopy=[(0, 6), (1.5, 8), (1.5, 13), (0, 14)], intake=1.8,
   cols=('#8b9199', '#bcc3ca', '#41474f', '#d84b3a'), camo=('#767d86', '#a4abb3'), mark='round'),
 'bf109': dict(
   wing=[(2, 12), (12, 13), (12.6, 16), (2, 17.5)],
   tail=[(1.5, 24.5), (5, 25), (5, 27), (1.5, 27.5)],
   body=[(0, 3.5), (1.5, 4.5), (2.2, 9), (2.3, 14), (1.8, 21), (1, 28), (0, 29)],
   canopy=[(0, 10), (1.2, 11), (1.2, 14.5), (0, 15)], prop=True,
   cols=('#7a8a99', '#a9b8c4', '#3c4650', '#e6c33a'), camo=('#5d6e5a', '#8c9aa3'), mark='dot'),
 'zero': dict(
   wing=[(2, 11.5), (9, 11), (14.5, 12.5), (14.8, 15.5), (9, 17), (2, 18.5)],
   tail=[(1.5, 24.5), (5.5, 25), (6, 27), (1.5, 27.8)],
   body=[(0, 3), (1.8, 4), (2.5, 8), (2.4, 14), (1.8, 21), (1, 28), (0, 29)],
   canopy=[(0, 10.5), (1.3, 11.5), (1.3, 15.5), (0, 16.5)], prop=True,
   cols=('#b8c0b0', '#e2e8da', '#5a6350', '#d8352a'), camo=None, mark='dot'),
 'mosquito': dict(
   wing=[(2, 12), (14, 13.5), (14.3, 17), (2, 18.5)],
   nacelle=[(4.6, 7.5), (6.4, 8.5), (6.7, 17), (5.8, 22.5), (4.6, 21)],
   tail=[(1.5, 25), (5.5, 26), (5.8, 28), (1.5, 28.5)],
   body=[(0, 5), (1.3, 6.5), (1.8, 11), (1.6, 22), (0.9, 29), (0, 30)],
   canopy=[(0, 8), (1.1, 9), (1.1, 12.5), (0, 13)], prop2=True,
   cols=('#9aa6ad', '#cfd8dc', '#4a5560', '#d9c24a'), camo=('#6e7d68', '#b4bcb0'), mark='dot'),
 'f22': dict(
   wing=[(2.8, 12), (12.5, 23), (12.5, 26), (3, 26.5)],
   tail=[(2.6, 25), (8, 27), (8, 29.5), (2.6, 29)],
   body=[(0, 0.5), (1.5, 4), (2.8, 10), (3.2, 22), (2.4, 29), (0, 30)],
   canopy=[(0, 6), (1.5, 8), (1.5, 13.5), (0, 14.5)], intake=1.8,
   cols=('#6f7b86', '#98a4af', '#343c44', '#e0e4e8'), camo=None, mark='dot'),
 'su35': dict(
   wing=[(3.5, 11), (13.5, 22), (13.5, 25.5), (3.5, 26)],
   canard=[(2, 7), (6.5, 9), (6.5, 10.5), (2.2, 11)],
   tail=[(3, 26.5), (8, 28), (8, 30), (3, 30)],
   body=[(0, 0.5), (1.6, 3.5), (3, 9), (4, 22), (3.5, 29), (0, 30)],
   canopy=[(0, 6), (1.5, 8), (1.5, 13), (0, 14)], intake=1.8,
   fins=True,
   cols=('#7f98b3', '#a9c2da', '#3b4e63', '#e2c24a'), camo=('#5f7f9f', '#a7bdd3'), mark='dot'),
 'gripen': dict(
   wing=[(2.4, 14), (10.5, 26.5), (10.5, 28.5), (2.4, 28.5)],
   canard=[(1.5, 9), (5.2, 11), (5.2, 12.5), (1.6, 12.7)],
   tail=[(2, 27), (5, 29), (2, 30)],
   body=[(0, 0.5), (1.3, 3.5), (2.3, 10), (2.5, 24), (1.8, 30), (0, 30.5)],
   canopy=[(0, 6), (1.3, 8), (1.3, 13), (0, 14)], intake=1.4,
   cols=('#8e9aa4', '#b9c3cb', '#464f58', '#2e86c9'), camo=None, mark='round'),
 'mig29': dict(
   wing=[(3.2, 11.5), (12, 20), (12, 24), (3.4, 24.5)],
   strake=[(3, 8), (6, 13), (3.2, 13)],
   tail=[(3, 25), (8, 27.5), (8, 29.5), (3, 29)],
   body=[(0, 0.5), (1.6, 3.5), (3, 9), (3.6, 22), (3, 30), (0, 30.5)],
   canopy=[(0, 6), (1.5, 8), (1.5, 13), (0, 14)], intake=1.8,
   fins=True,
   cols=('#8a9484', '#b9c2b0', '#434b3f', '#d85a30'), camo=('#6f7a64', '#a3ad98'), mark='dot'),
}
PARTS = ['wing', 'strake', 'canard', 'tail', 'nacelle', 'body']


def aircraft(name):
    d = A[name]
    base, hi, lo, acc = (hx(c) for c in d['cols'])
    camo = [hx(c) for c in d['camo']] if d['camo'] else None
    mask = [[None] * S for _ in range(S)]
    for p in PARTS:
        if p in d:
            fill(mask, d[p], p)
    canopy = [[False] * S for _ in range(S)]
    if 'canopy' in d:
        tmp = [[None] * S for _ in range(S)]
        fill(tmp, d['canopy'], 'c')
        canopy = [[tmp[y][x] == 'c' for x in range(S)] for y in range(S)]
    rnd = random.Random(hash(name) & 0xffff)
    img = blank(S, S)
    for y in range(S):
        for x in range(S):
            part = mask[y][x]
            if not part:
                continue
            dx = (x + 0.5 - 16)
            col = base
            # kamuflaj
            if camo:
                v = math.sin(x * 0.9 + y * 0.35) + math.sin(y * 0.8 - x * 0.4) + rnd.random() * 0.3
                if v > 0.7:
                    col = camo[0]
                elif v < -0.9:
                    col = camo[1]
            f = 1.0 + (-dx / 16.0) * 0.28   # isik soldan
            if part == 'body':
                f += 0.22 * (1 - min(1, abs(dx) / 2.6))   # govde sirti parlak
            if part == 'nacelle':
                f += 0.12 * (1 - min(1, abs(abs(dx) - 5.6) / 1.2))
            if part in ('wing', 'canard', 'tail', 'strake'):
                f -= 0.06
            col = lit(col, f)
            img[y][x] = col
    # panel cizgileri (kanatlarda)
    for y in range(S):
        for x in range(S):
            if mask[y][x] == 'wing' and (y * 2 + int(abs(x - 15.5)) * 3) % 17 == 0:
                img[y][x] = lit(img[y][x], 0.78)
            if mask[y][x] == 'body' and (y % 7 == 3) and abs(x + 0.5 - 16) > 0.9:
                img[y][x] = lit(img[y][x], 0.8)
    # kokpit
    for y in range(S):
        for x in range(S):
            if canopy[y][x] and mask[y][x]:
                t = (x + 0.5 - 14.5) / 3.0
                img[y][x] = mix(hx('#2c6fa8'), hx('#bfe6ff'), max(0, min(1, 1.1 - t - (y % 4) * 0.08)))
    # hava giris (burun/govde altinda koyu)
    if 'intake' in d:
        iy = int(d['intake'] * 3 + 2)
        for x in (15, 16):
            if 0 <= iy < S and img[iy][x]:
                img[iy][x] = lit(lo, 0.8)
    # isaretler: kanatlarda yuvarlak, vurgu rengi
    wc = d.get('mark')
    cx_off = 8
    for side in (-1, 1):
        mx = int(16 + side * cx_off + (0 if side > 0 else -1))
        my = 17 if name in ('spitfire', 'p51', 'f86') else 22
        if mask[my][mx] == 'wing':
            if wc == 'star':
                for ddx, ddy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    img[my + ddy][mx + ddx] = hx('#2a4f9c')
                img[my][mx] = hx('#ffffff')
            elif wc == 'dot':
                img[my][mx] = acc
            else:
                for ddx, ddy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                    if mask[my + ddy][mx + ddx] == 'wing':
                        img[my + ddy][mx + ddx] = acc
                if mask[my][mx] == 'wing':
                    img[my][mx] = hx('#f4f0e0')
    # vurgu seridi: burun ucu/kuyruk ucu parlak renk
    ys = [y for y in range(S) for x in range(S) if mask[y][x] == 'body']
    top = min(ys)
    for x in (15, 16):
        if mask[top][x]:
            img[top][x] = acc
            if mask[top + 1][x]:
                img[top + 1][x] = acc
    # pervane
    if d.get('prop'):
        for x in range(10, 22):
            img[top - 1][x] = (200, 205, 210, 150) + () if False else mix(hx('#c9ced2'), hx('#7a8085'), abs(x - 15.5) / 7)
        for x in (15, 16):
            img[top - 1][x] = hx('#e8b04a')
    if d.get('fins'):
        for fx in (int(16 - 4.6), int(16 + 4.6)):
            for fy in range(21, 30):
                if 0 <= fx < S and img[fy][fx]:
                    img[fy][fx] = lit(img[fy][fx], 0.62)
    if d.get('prop2'):
        ny = int(min(p_[1] for p_ in d['nacelle'])) - 1
        for cxp in (int(16 - 5.6), int(16 + 5.6 - 1)):
            for x in range(cxp - 2, cxp + 3):
                if 0 <= x < S and 0 <= ny < S:
                    img[ny][x] = mix(hx('#c9ced2'), hx('#7a8085'), abs(x - cxp) / 3)
            img[ny][cxp] = hx('#e8b04a')
    # ucak dumani / egzoz
    # kenar parlak/koyu + kontur
    out = blank(S, S)
    for y in range(S):
        for x in range(S):
            c = img[y][x]
            if c:
                up = y == 0 or not img[y - 1][x]
                lf = x == 0 or not img[y][x - 1]
                dn = y == S - 1 or not img[y + 1][x]
                rt = x == S - 1 or not img[y][x + 1]
                if (up or lf) and not (dn or rt):
                    c = lit(c, 1.18)
                elif (dn or rt) and not (up or lf):
                    c = lit(c, 0.8)
                out[y][x] = c + (255,)
    for y in range(S):
        for x in range(S):
            if not img[y][x]:
                nb = [(x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                for nx, ny in nb:
                    if 0 <= nx < S and 0 <= ny < S and img[ny][nx]:
                        out[y][x] = lit(lo, 0.55) + (255,)
                        break
    return out


# ---------------- ZEMIN (32x32, dikissiz) ----------------
def pnoise(seed, n, x, y):
    """periyodik deger gurultusu (n: kafes boyutu, 32'ye bolunur)"""
    def h(ix, iy):
        ix %= n; iy %= n
        return random.Random(seed * 7919 + ix * 131 + iy * 1013).random()
    cs = S / n
    fx, fy = x / cs, y / cs
    ix, iy = int(fx), int(fy)
    tx, ty = fx - ix, fy - iy
    tx = tx * tx * (3 - 2 * tx); ty = ty * ty * (3 - 2 * ty)
    a = h(ix, iy) * (1 - tx) + h(ix + 1, iy) * tx
    b = h(ix, iy + 1) * (1 - tx) + h(ix + 1, iy + 1) * tx
    return a * (1 - ty) + b * ty


def tile(kind):
    t = blank(S, S)
    r = random.Random(kind.__hash__() & 0xffff)
    for y in range(S):
        for x in range(S):
            n1 = pnoise(1, 4, x, y); n2 = pnoise(2, 8, x, y); n3 = pnoise(3, 16, x, y)
            if kind == 'farm':   # sonbahar tarlalari: kahve/hardal/koyu zeytin
                col_ = 0 if (x % 32) < 13 else 1
                yy = y if col_ == 0 else (y - 6) % 32
                if col_ == 0:
                    row_ = 0 if y < 11 else (1 if y < 22 else 2)
                else:
                    row_ = 3 if yy < 13 else 4
                pal = [('#6d5a3a', '#7a6742'), ('#8f7a43', '#9c8750'), ('#55563a', '#616244'), ('#74583a', '#82653f'), ('#807040', '#8d7d49')]
                a, b = pal[row_]
                furrow = ((y if row_ % 2 else x) % 4 == 0)
                c = hx(b) if furrow else hx(a)
                c = lit(c, 0.95 + n3 * 0.12)
                edge = (x % 32) in (0, 12, 13) or (col_ == 0 and y in (0, 10, 11, 21, 22)) or (col_ == 1 and yy in (0, 12, 13))
                if edge:
                    c = hx('#3f3524')
                if x in (12, 13):
                    c = mix(hx('#a89d82'), hx('#8d8368'), n2)   # yol
            elif kind == 'desert':
                w = math.sin((x * 0.4 + y * 0.25 + n1 * 4)) * 0.5 + 0.5
                c = mix(hx('#dcb77c'), hx('#b8884a'), w * 0.6)
                c = lit(c, 0.9 + n3 * 0.25)
                if w > 0.93:
                    c = hx('#efd09a')
            elif kind == 'ocean':
                w = math.sin(x * 0.5 + n1 * 6) * math.cos(y * 0.5 + n2 * 4)
                c = mix(hx('#0f3d6e'), hx('#1c6aa8'), n2 * 0.7 + 0.15)
                if w > 0.82:
                    c = hx('#8fd0f0')
                elif w > 0.72:
                    c = hx('#3b8ac4')
            elif kind == 'arctic':
                c = mix(hx('#dbe9f3'), hx('#a9c6dc'), n2 * 0.7)
                crack = abs(pnoise(5, 4, x, y) - pnoise(6, 4, x + 2, y + 2))
                if crack < 0.02:
                    c = hx('#5f8fb4')
                elif n3 > 0.78:
                    c = hx('#f2f8fc')
            elif kind == 'lava':
                c = mix(hx('#2a2024'), hx('#46383c'), n2)
                v = abs(pnoise(7, 4, x, y) - pnoise(8, 8, x, y))
                if v < 0.018:
                    c = hx('#ffb02e')
                elif v < 0.038:
                    c = hx('#d6521a')
            elif kind == 'city':
                c = hx('#2b3036')
                if x % 16 in (0, 1, 2) or y % 16 in (0, 1, 2):
                    c = hx('#3c424a')
                    if (x % 16 == 1 and y % 8 == 0) or (y % 16 == 1 and x % 8 == 0):
                        c = hx('#caa94a')
                else:
                    c = mix(hx('#4a525c'), hx('#616a75'), n3)
                    if (x * 3 + y * 5) % 23 == 0:
                        c = hx('#ffd86b')
            t[y][x] = c + (255,)
    return t


def deco_png():
    pass


# ---------------- MERMI & ALEV ----------------
def bullet(w, h, core, glowc, shape='cap'):
    im = blank(w, h)
    cx = (w - 1) / 2
    for y in range(h):
        for x in range(w):
            d = abs(x - cx) / (w / 2)
            e = abs(y - (h - 1) / 2) / (h / 2)
            v = math.hypot(d, e * 0.6)
            if v < 0.35:
                im[y][x] = core + (255,)
            elif v < 0.62:
                im[y][x] = mix(core, glowc, 0.6) + (255,)
            elif v < 1.0:
                im[y][x] = glowc + (int(150 * (1 - v)) + 40,)
    return im


def flame(frame):
    im = blank(9, 14)
    L = 12 if frame == 0 else 9
    for y in range(L):
        wd = (1 - y / L) * (3.4 if frame == 0 else 2.8)
        for x in range(9):
            d = abs(x - 4)
            if d <= wd:
                t = y / L
                c = mix(hx('#fff6c8'), hx('#ff8a1f'), t) if d <= wd * 0.5 else mix(hx('#ffb02e'), hx('#c3301a'), t)
                im[y][x] = c + (255 - int(130 * t),)
    return im


def explosion(i):
    s = 24
    im = blank(s, s)
    rn = random.Random(40 + i)
    rad = (6, 9, 11)[i]
    for y in range(s):
        for x in range(s):
            d = math.hypot(x - 11.5, y - 11.5) + rn.random() * 2.2
            if d < rad * 0.45:
                im[y][x] = hx('#fff6c8') + (255,)
            elif d < rad * 0.75:
                im[y][x] = hx('#ffb02e') + (255,)
            elif d < rad:
                im[y][x] = hx('#d6521a') + (255,)
            elif d < rad + 2.2 and i == 2:
                im[y][x] = hx('#4a3a3a') + (200,)
    return im


# ---------------- ONIZLEME ----------------
def paste(canvas, spr, ox, oy):
    for y, row in enumerate(spr):
        for x, c in enumerate(row):
            if c and 0 <= oy + y < len(canvas) and 0 <= ox + x < len(canvas[0]):
                a = c[3] if len(c) > 3 else 255
                if a >= 255:
                    canvas[oy + y][ox + x] = c[:3] + (255,)
                elif a > 0:
                    o = canvas[oy + y][ox + x]
                    k = a / 255.0
                    canvas[oy + y][ox + x] = tuple(int(o[i] * (1 - k) + c[i] * k) for i in range(3)) + (255,)


def main():
    os.makedirs(OUT, exist_ok=True)
    spr = {}
    for n in A:
        spr['p_' + n] = aircraft(n)
    kinds = ['farm', 'desert', 'ocean', 'arctic', 'lava', 'city']
    tiles = {k: tile(k) for k in kinds}
    spr['b_twin'] = bullet(5, 11, hx('#fff6c8'), hx('#ffd23a'))
    spr['b_spread'] = bullet(5, 7, hx('#e8fff8'), hx('#37e0c8'))
    spr['b_missile'] = bullet(7, 15, hx('#ffffff'), hx('#ff6a3d'))
    spr['b_laser'] = bullet(5, 17, hx('#ffffff'), hx('#4aa8ff'))
    spr['e_shot'] = bullet(7, 7, hx('#fff0f0'), hx('#ff3b3b'))
    spr['flame_0'] = flame(0); spr['flame_1'] = flame(1)
    for i in range(3):
        spr[f'ex{i + 1}'] = explosion(i)
    for k, im in spr.items():
        png(f'{OUT}/{k}.png', len(im[0]), len(im), im)
    for k, im in tiles.items():
        png(f'{OUT}/tile_{k}.png', S, S, im)
    # onizleme: 6 zemin seridi + uclaklar
    SC = 4
    W, H = 6 * 64, 244
    cv = [[(0, 0, 0, 255)] * W for _ in range(H)]
    for zi, k in enumerate(kinds):
        for ty in range(0, H, S):
            for tx in range(zi * 64, zi * 64 + 64, S):
                paste(cv, tiles[k], tx, ty)
    for i, n in enumerate(A):
        x = 8 + (i % 7) * 52
        y = 128 if i < 7 else 190
        # farkli zeminlerde goster
        paste(cv, spr['p_' + n], x, y)
        paste(cv, spr['flame_0' if i % 2 else 'flame_1'], x + 11, y + 30)
    for i, n in enumerate(['b_twin', 'b_spread', 'b_missile', 'b_laser', 'e_shot']):
        for j in range(3):
            paste(cv, spr[n], 10 + i * 14, 100 - j * 18)
    for i in range(3):
        paste(cv, spr[f'ex{i + 1}'], 120 + i * 28, 100)
    big = blank(W * SC, H * SC)
    for y in range(H * SC):
        sy = y // SC
        for x in range(W * SC):
            big[y][x] = cv[sy][x // SC]
    png(f'{OUT}/preview.png', W * SC, H * SC, big)
    print('tamam:', len(spr), 'sprite,', len(tiles), 'zemin ->', OUT)


if __name__ == '__main__':
    main()
