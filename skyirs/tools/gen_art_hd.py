#!/usr/bin/env python3
"""Skyirs HD ucak cizimleri (64x64, ustten gorunum): kontrol yuzeyleri, panel cizgileri, kokpit kafesi, nozul isigi,
kanat alti mühimmati, pervane bulaniklugi. Silüetler gen_art_v3.A tablosundaki gercek olculu planlardan 2x olceklenir.
Cikti: art_hd/p_<ucak>.png (RGBA) + art_hd/contact.png. Bagimliliksiz, ozgun cizim."""
import os, sys, math, random, zlib, struct

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gen_art_v3 import A, hx, mix, lit, inside  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = f'{ROOT}/art_hd'
K = 2
S = 32 * K
C = S / 2.0

NOZ = {'f86': 1, 'f16': 1, 'f35': 1, 'gripen': 1, 'rafale': 2, 'typhoon': 2, 'su35': 2, 'mig29': 2, 'f22': 2}
STORES = {'f86': 0, 'f16': 2, 'f35': 0, 'gripen': 2, 'rafale': 3, 'typhoon': 3, 'su35': 3, 'mig29': 2, 'f22': 0}


def poly_k(p):
    return [(x * K, y * K) for x, y in p]


def fill(mask, poly, key):
    pk = poly_k(poly)
    for y in range(S):
        for x in range(S):
            if inside(pk, abs(x + 0.5 - C), y + 0.5):
                mask[y][x] = key


def png(path, w, h, px):
    raw = b''.join(b'\x00' + b''.join(bytes(px[y][x]) if px[y][x] else b'\x00\x00\x00\x00' for x in range(w)) for y in range(h))

    def ch(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))


def aircraft_hd(name):
    d = A[name]
    base, hi, lo, acc = (hx(c) for c in d['cols'])
    camo = [hx(c) for c in d['camo']] if d['camo'] else None
    parts = ['wing', 'strake', 'canard', 'tail', 'nacelle', 'body']
    mask = [[None] * S for _ in range(S)]
    for p in parts:
        if p in d:
            fill(mask, d[p], p)
    can = [[None] * S for _ in range(S)]
    if 'canopy' in d:
        fill(can, d['canopy'], 'c')
    rnd = random.Random(sum(map(ord, name)))
    img = [[None] * S for _ in range(S)]
    for y in range(S):
        for x in range(S):
            part = mask[y][x]
            if not part:
                continue
            dx = x + 0.5 - C
            col = base
            if camo:
                v = math.sin(x * .45 + y * .17) + math.sin(y * .4 - x * .2) + math.sin((x + y) * .13) + rnd.random() * .25
                if v > .9:
                    col = camo[0]
                elif v < -1.0:
                    col = camo[1]
            f = 1.0 - (dx / C) * .26
            if part == 'body':
                f += .26 * (1 - min(1, abs(dx) / (2.8 * K)))
            elif part == 'nacelle':
                f += .14 * (1 - min(1, abs(abs(dx) - 5.6 * K) / (1.3 * K)))
            else:
                f -= .05
            img[y][x] = lit(col, f + (rnd.random() - .5) * .04)
    # kanat: kontrol yuzeyi cizgileri + panel dikisleri
    cols_te = {}
    for x in range(S):
        ys = [y for y in range(S) if mask[y][x] == 'wing']
        if ys:
            cols_te[x] = (min(ys), max(ys))
    for x, (y0, y1) in cols_te.items():
        span = abs(x + .5 - C) / (15.0 * K)
        if y1 - y0 > 5:
            if 0.12 < span < 0.95:
                img[y1 - 4][x] = lit(img[y1 - 4][x], .74)        # flap/aileron cizgisi
            if span > .35 and span < .38 or .62 < span < .64:
                for y in range(y0, y1 + 1):
                    if mask[y][x] == 'wing':
                        img[y][x] = lit(img[y][x], .8)
    for y in range(S):
        for x in range(S):
            if mask[y][x] == 'wing' and abs(x + .5 - C) in (4.5, 5.5) and (y % 3 != 0):
                pass
    # govde panelleri, sirt cizgisi
    ys = [y for y in range(S) for x in range(S) if mask[y][x] == 'body']
    top, bot = min(ys), max(ys)
    for y in range(S):
        for x in range(S):
            if mask[y][x] == 'body':
                if (y - top) % (7 * K // 2 + 3) == 0 and abs(x + .5 - C) > 1.2:
                    img[y][x] = lit(img[y][x], .78)
                if abs(x + .5 - C) < .6:
                    img[y][x] = lit(img[y][x], 1.12)
    # kokpit: cam gradyani + kafes
    cy = [y for y in range(S) for x in range(S) if can[y][x]]
    if cy:
        c0, c1 = min(cy), max(cy)
        for y in range(S):
            for x in range(S):
                if can[y][x] and mask[y][x]:
                    t = (y - c0) / max(1, c1 - c0)
                    g = mix(hx('#bfe6ff'), hx('#1f5f98'), t * .9 + abs(x + .5 - C) / 8.0 * .3)
                    img[y][x] = g
                    if abs(x + .5 - C) < .5 or (y - c0) % max(3, (c1 - c0) // 2) == 0:
                        img[y][x] = lit(lo, 1.05)
                    elif (y - c0) == 1 and x < int(C):
                        img[y][x] = (235, 248, 255)
    # hava girisi (jetlerde govde on-alt golgesi)
    if 'intake' in d:
        iy = int(d['intake'] * 3 * K + 4)
        for yy in range(iy, iy + 4):
            for x in range(int(C - 4), int(C + 4)):
                if 0 <= yy < S and mask[yy][x] == 'body':
                    img[yy][x] = lit(lo, .65 + (yy - iy) * .07)
    # kanat alti mühimmat / roket kapsulleri
    st = STORES.get(name, 0)
    for i in range(st):
        off = (6.2 + i * 2.6) * K
        wy = None
        for y in range(S):
            if mask[y][int(C + off)] == 'wing':
                wy = y
                break
        if wy is None:
            continue
        for side in (-1, 1):
            x0 = int(C + side * off - (1 if side < 0 else 0))
            for yy in range(wy + 1, min(S - 1, wy + 9)):
                for xx in (x0, x0 + 1):
                    img[yy][xx] = lit((200, 205, 210), .9 if xx == x0 else .7)
            img[wy + 1][x0] = (210, 60, 40); img[wy + 1][x0 + 1] = (160, 40, 30)
            img[wy + 9][x0] = lit(lo, 1.1) if wy + 9 < S else None
    # isaretler
    mk = d.get('mark')
    my = int((17 if name in ('spitfire', 'p51', 'f86', 'bf109', 'zero', 'mosquito') else 22) * K)
    for side in (-1, 1):
        mx = int(C + side * 8.3 * K)
        if 0 <= my < S and mask[my][mx] == 'wing':
            r = 3
            for yy in range(-r, r + 1):
                for xx in range(-r, r + 1):
                    if xx * xx + yy * yy <= r * r + 1 and mask[my + yy][mx + xx] == 'wing':
                        img[my + yy][mx + xx] = acc
            if mk != 'dot':
                for yy in (-1, 0, 1):
                    for xx in (-1, 0, 1):
                        if xx * xx + yy * yy <= 1:
                            img[my + yy][mx + xx] = (244, 240, 224)
    # burun/kuyruk vurgu
    for x in (int(C) - 1, int(C)):
        for yy in range(top, top + 3):
            if mask[yy][x]:
                img[yy][x] = acc
    # nozul + isik
    n = NOZ.get(name, 0)
    if n:
        offs = [0] if n == 1 else [-2.1 * K * .55, 2.1 * K * .55]
        for o in offs:
            nx = int(round(C + o))
            for yy in range(bot - 1, bot + 1):
                for xx in range(nx - 2, nx + 2):
                    if 0 <= yy < S:
                        img[yy][xx] = lit(lo, .5 if (yy == bot) else .8)
            for xx in (nx - 1, nx):
                if bot + 1 < S:
                    img[bot + 1][xx] = (255, 150, 50)
    # pervane bulaniklik halkasi
    out = [[None] * S for _ in range(S)]
    for y in range(S):
        for x in range(S):
            if img[y][x]:
                out[y][x] = tuple(img[y][x]) + (255,)
    if d.get('prop') or d.get('prop2'):
        centers = [(C, top - 1.5)] if d.get('prop') else []
        if d.get('prop2'):
            ny = int(min(p_[1] for p_ in d['nacelle']) * K) - 2
            centers += [(C - 5.6 * K, ny), (C + 5.6 * K, ny)]
        for (pcx, pcy) in centers:
            for x in range(int(pcx - 8), int(pcx + 8)):
                for y in range(int(pcy - 2), int(pcy + 2)):
                    if 0 <= x < S and 0 <= y < S:
                        dd = abs(x + .5 - pcx) / 8.0
                        a = int(150 * (1 - dd) * (1 - abs(y + .5 - pcy) / 2.0))
                        if a > 8 and not out[y][x]:
                            out[y][x] = (205, 210, 214, a)
            for x in (int(pcx) - 1, int(pcx)):
                if 0 <= pcy < S:
                    out[int(pcy)][x] = hx('#e8b04a') + (255,)
    # kenar parlak/koyu + kontur
    res = [[None] * S for _ in range(S)]
    for y in range(S):
        for x in range(S):
            c = out[y][x]
            if c and c[3] == 255:
                def empty(xx, yy):
                    return not (0 <= xx < S and 0 <= yy < S) or out[yy][xx] is None or out[yy][xx][3] < 255
                up = empty(x, y - 1); lf = empty(x - 1, y); dn = empty(x, y + 1); rt = empty(x + 1, y)
                cc = c[:3]
                if (up or lf) and not (dn or rt):
                    cc = lit(cc, 1.2)
                elif (dn or rt) and not (up or lf):
                    cc = lit(cc, .78)
                res[y][x] = cc + (255,)
            elif c:
                res[y][x] = c
    src = [r[:] for r in res]          # kopyadan oku: kontur yayilmasin
    for y in range(S):
        for x in range(S):
            if src[y][x] is None:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < S and 0 <= yy < S and src[yy][xx] and src[yy][xx][3] == 255:
                        res[y][x] = lit(lo, .42) + (255,)
                        break
    return res


def main():
    os.makedirs(OUT, exist_ok=True)
    names = list(A)
    for n in names:
        png(f'{OUT}/p_{n}.png', S, S, aircraft_hd(n))
    # iletisim sayfasi (zemin: ucak ustten beton)
    SC = 3
    cols = 7
    cw = S + 8
    W = cols * cw + 8
    rows = (len(names) + cols - 1) // cols
    H = rows * cw + 8
    bg = []
    for y in range(H):
        row = []
        for x in range(W):
            n = math.sin(x * 12.9898 + y * 78.233) * 43758.5453 % 1.0
            row.append(tuple(int(v * (0.92 + n * .1)) for v in hx('#59616a')))
        bg.append(row)
    for i, n in enumerate(names):
        im = aircraft_hd(n)
        ox = 8 + (i % cols) * cw; oy = 8 + (i // cols) * cw
        for y in range(S):
            for x in range(S):
                c = im[y][x]
                if c:
                    a = c[3] / 255.0
                    if oy + y < H and ox + x < W:
                        o = bg[oy + y][ox + x]
                        bg[oy + y][ox + x] = tuple(int(o[k] * (1 - a) + c[k] * a) for k in range(3))
    big = []
    for y in range(H):
        row = b''.join(bytes(bg[y][x]) * SC for x in range(W))
        big.extend([row] * SC)
    raw = b''.join(b'\x00' + r for r in big)

    def ch(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(f'{OUT}/contact.png', 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', W * SC, H * SC, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))
    print('tamam:', len(names), 'ucak (64x64) ->', OUT)


if __name__ == '__main__':
    main()
