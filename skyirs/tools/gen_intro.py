#!/usr/bin/env python3
"""Skyirs acilis filmi storyboard'u v2 (kurgusal catisma, 1919 tarzi cift kanatli ucaklar, hedef: depo/karargah, insan yok).
480x270 katmanli piksel sahneler: titresimli gokyuzu, kontur/golge/isik, gercekci patlama asamalari.
Bagimliliksiz saf Python. Cikti: intro/frame_1..6.png (960x540) ve intro/storyboard.png. Tum sekiller bu betikte cizilir (ozgun)."""
import os, math, random, zlib, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f'{ROOT}/intro'
W, H = 480, 270
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def hx(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def lit(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


class Surf:
    def __init__(s, w, h, bg=None):
        s.w, s.h = w, h
        s.p = [[bg] * w for _ in range(h)]

    def px(s, x, y, c, a=1.0):
        x = int(x); y = int(y)
        if 0 <= x < s.w and 0 <= y < s.h:
            o = s.p[y][x]
            s.p[y][x] = c if (a >= 1 or o is None) else mix(o, c, a)

    def rect(s, x, y, w, h, c, a=1.0):
        for j in range(int(y), int(y + h)):
            for i in range(int(x), int(x + w)):
                s.px(i, j, c, a)

    def ell(s, cx, cy, rx, ry, c, a=1.0):
        for j in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for i in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((i + .5 - cx) / rx) ** 2 + ((j + .5 - cy) / ry) ** 2 <= 1:
                    s.px(i, j, c, a)

    def poly(s, pts, c, c2=None, a=1.0):
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(len(pts)):
                xa, ya = pts[i]; xb, yb = pts[(i + 1) % len(pts)]
                if (ya <= y + .5 < yb) or (yb <= y + .5 < ya):
                    xs.append(xa + (y + .5 - ya) * (xb - xa) / (yb - ya))
            xs.sort()
            col = c if c2 is None else mix(c, c2, (y - y0) / max(1, y1 - y0))
            for k in range(0, len(xs) - 1, 2):
                for x in range(int(round(xs[k])), int(round(xs[k + 1]))):
                    s.px(x, y, col, a)

    def line(s, x1, y1, x2, y2, c, a=1.0):
        n = int(max(abs(x2 - x1), abs(y2 - y1))) + 1
        for i in range(n + 1):
            t = i / max(1, n)
            s.px(round(x1 + (x2 - x1) * t), round(y1 + (y2 - y1) * t), c, a)

    def sky(s, top, bot, y0, y1, bands=16):
        for y in range(y0, y1):
            t = (y - y0) / max(1, y1 - y0) * (bands - 1)
            lo = int(t); fr = t - lo
            for x in range(s.w):
                k = lo + (1 if fr > BAYER[y % 4][x % 4] / 16 else 0)
                s.p[y][x] = mix(top, bot, k / (bands - 1))

    def outline(s, c):
        src = [r[:] for r in s.p]
        for y in range(s.h):
            for x in range(s.w):
                if src[y][x] is None:
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < s.w and 0 <= ny < s.h and src[ny][nx] is not None:
                            s.p[y][x] = c
                            break

    def blit(s, b, ox, oy, flip=False, scale=1.0, a=1.0):
        nw, nh = int(b.w * scale), int(b.h * scale)
        for dy in range(nh):
            for dx in range(nw):
                sx = int(dx / scale); sy = int(dy / scale)
                if flip:
                    sx = b.w - 1 - sx
                c = b.p[sy][sx]
                if c is not None:
                    s.px(ox + dx, oy + dy, c, a)


def noise(x, y, seed=0):
    return (math.sin(x * 12.9898 + y * 78.233 + seed * 37.719) * 43758.5453) % 1.0


def mountains(cv, base, col, amp, seed, freq, top_light, y_floor=None):
    r = random.Random(seed)
    ph = [r.random() * 6.28 for _ in range(4)]
    hs = []
    for x in range(W):
        hs.append(amp * (0.55 + 0.25 * math.sin(x * freq + ph[0]) + 0.15 * math.sin(x * freq * 2.1 + ph[1]) + 0.08 * math.sin(x * freq * 4.7 + ph[2])))
    for x in range(W):
        top = int(base - hs[x])
        sl = (hs[min(W - 1, x + 4)] - hs[max(0, x - 4)]) / 8.0
        face = max(-.14, min(.14, -sl * .35))
        for y in range(top, int(y_floor or H)):
            d = (y - top) / max(8.0, amp)
            c = lit(col, 1.0 + face - min(.22, d * .22))
            if y - top < 2:
                c = mix(c, top_light, .55)
            elif y - top < 9 and BAYER[y % 4][x % 4] < 5 + (9 - (y - top)):
                c = mix(c, top_light, .12)
            if ((x * 2 + y * 3) // 5) % 7 == 0 and d < .8:
                c = lit(c, 1.04)
            if noise(x, y, 3) > .95:
                c = lit(c, .93)
            cv.px(x, y, c)


def cloud(cv, x, y, s, base=(244, 246, 252), shade=(176, 190, 218), a=1.0):
    blobs = [(0, 2, 13), (14, -4, 17), (32, 0, 14), (46, 3, 11), (18, 6, 15), (34, 7, 12)]
    for dx, dy, r in blobs:
        cv.ell(x + (dx + 3) * s, y + (dy + 4) * s, r * s, r * s * .62, shade, a)
    for dx, dy, r in blobs:
        cv.ell(x + dx * s, y + dy * s, r * s, r * s * .62, base, a)
    for dx, dy, r in blobs[:4]:
        cv.ell(x + (dx - 3) * s, y + (dy - 4) * s, r * s * .55, r * s * .3, lit(base, 1.05), a * .8)


def vignette(cv, k=0.55):
    for y in range(H):
        for x in range(W):
            d = math.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2))
            f = 1 - max(0, d - .75) * k
            c = cv.p[y][x] or (0, 0, 0)
            cv.p[y][x] = tuple(int(v * f) for v in c)


# ---------------- UCAK (yandan, cift kanatli) ----------------
def plane_buf(body=(120, 132, 88), wing=(196, 176, 122), accent=(30, 52, 120)):
    b = Surf(84, 50)
    ox, oy = 42, 24
    X = lambda v: ox + v
    Y = lambda v: oy + v
    dark = lit(body, .45)
    # kuyruk
    b.poly([(X(-27), Y(-1)), (X(-31), Y(-13)), (X(-24), Y(-11)), (X(-21), Y(-4))], lit(wing, 1.0), lit(wing, .8))
    b.poly([(X(-31), Y(-13)), (X(-29), Y(-12)), (X(-26), Y(-2)), (X(-28), Y(-1))], lit(body, .8))
    b.poly([(X(-30), Y(0)), (X(-16), Y(0)), (X(-15), Y(2.5)), (X(-30), Y(2.5))], wing, lit(wing, .75))
    # govde
    b.poly([(X(-27), Y(-1)), (X(-18), Y(-4.5)), (X(-4), Y(-6)), (X(9), Y(-6)), (X(19), Y(-4)), (X(22), Y(0)), (X(19), Y(4)), (X(7), Y(5.5)), (X(-8), Y(3.5)), (X(-27), Y(1))],
           lit(body, 1.18), lit(body, .72))
    b.line(X(-26), Y(-1), X(20), Y(-1.5), lit(body, 1.3), 0.35)
    for lx in (-16, -6, 5, 13):
        b.line(X(lx), Y(-5), X(lx), Y(4), lit(body, .6))
    # kaporta (motor)
    b.poly([(X(14), Y(-5)), (X(22), Y(-4)), (X(24), Y(0)), (X(22), Y(4)), (X(14), Y(5))], (170, 175, 182), (96, 100, 108))
    b.line(X(15), Y(-4), X(22), Y(-3), (225, 228, 235))
    for k in range(3):
        b.px(X(17 + k * 2), Y(1), (60, 60, 66))
    b.rect(X(9), Y(2), 4, 2, (70, 70, 72)); b.px(X(8), Y(3), (40, 40, 40))
    # kokpit + pilot
    b.rect(X(-3), Y(-8), 9, 3, dark)
    b.ell(X(1.5), Y(-7), 2.6, 2.6, (226, 188, 150))
    b.poly([(X(-1), Y(-10)), (X(4), Y(-10)), (X(4.5), Y(-7)), (X(-1.5), Y(-7))], (80, 56, 40))
    b.rect(X(0), Y(-8), 4, 1, (190, 220, 235))
    b.line(X(6), Y(-9), X(7), Y(-6), (160, 200, 225))
    # isaret (kurgusal): koyu mavi disk + sari eskenar dortgen
    b.ell(X(-11), Y(0), 3.4, 3.4, accent)
    b.poly([(X(-11), Y(-2)), (X(-9), Y(0)), (X(-11), Y(2)), (X(-13), Y(0))], (240, 200, 60))
    # alt kanat
    b.poly([(X(-11), Y(5)), (X(13), Y(5)), (X(15), Y(7)), (X(-13), Y(7))], lit(wing, 1.0), lit(wing, .6))
    # payandalar + teller
    for sx in (-8, 9):
        b.line(X(sx), Y(-10), X(sx), Y(5), dark); b.line(X(sx + 1), Y(-10), X(sx + 1), Y(5), lit(dark, 1.4))
    b.line(X(-8), Y(-10), X(9), Y(5), dark, .7); b.line(X(9), Y(-10), X(-8), Y(5), dark, .7)
    # ust kanat
    b.poly([(X(-13), Y(-12)), (X(15), Y(-12)), (X(17), Y(-9.5)), (X(-15), Y(-9.5))], lit(wing, 1.15), lit(wing, .7))
    for lx in range(-12, 15, 5):
        b.line(X(lx), Y(-12), X(lx), Y(-10), lit(wing, .55))
    b.line(X(-13), Y(-12), X(15), Y(-12), lit(wing, 1.35))
    # tekerlek takimi
    b.line(X(3), Y(5), X(0), Y(13), dark); b.line(X(8), Y(5), X(9), Y(13), dark); b.line(X(0), Y(13), X(9), Y(13), dark)
    b.ell(X(4.5), Y(13.5), 3.8, 3.8, (36, 36, 40)); b.ell(X(4.5), Y(13.5), 1.4, 1.4, (150, 150, 155))
    b.outline(lit(body, .22))
    return b


PLANES = {}


def biplane(cv, x, y, facing=1, scale=1.0, prop=0, variant=0, a=1.0):
    cols = [((120, 132, 88), (196, 176, 122), (30, 52, 120)), ((132, 110, 84), (206, 186, 132), (120, 40, 40)), ((92, 110, 138), (190, 192, 150), (30, 52, 120))][variant % 3]
    if variant not in PLANES:
        PLANES[variant] = plane_buf(*cols)
    b = PLANES[variant]
    cv.blit(b, int(x - 42 * scale), int(y - 24 * scale), flip=(facing < 0), scale=scale, a=a)
    px_ = x + facing * 24 * scale
    cv.ell(px_, y, 1.8 * scale, 9 * scale, (230, 232, 236), .35)
    cv.rect(px_ - 0.5, y - (8 - prop * 2) * scale, 1.2 * scale, (16 - prop * 4) * scale, (70, 70, 74), .7)


def bomb(cv, x, y, tilt=0.0, trail=True, s=1.0):
    if trail:
        for k in range(1, 16):
            cv.px(x - tilt * k * .6, y - k * 2.6 * s, (255, 255, 255), max(.02, .34 - k * .02))
            if k < 8:
                cv.px(x - tilt * k * .6 + 1, y - k * 2.6 * s, (255, 255, 255), max(.02, .2 - k * .02))
    cv.ell(x, y, 3.2 * s, 7 * s, (50, 52, 58)); cv.ell(x - 1.2 * s, y - 1.5 * s, 1.2 * s, 3.8 * s, (128, 132, 140))
    cv.ell(x, y + 5.5 * s, 1.6 * s, 1.6 * s, (170, 60, 40))
    cv.poly([(x - 4 * s, y - 9 * s), (x + 4 * s, y - 9 * s), (x + 2 * s, y - 5 * s), (x - 2 * s, y - 5 * s)], (86, 88, 96))
    cv.line(x - 4 * s, y - 9 * s, x - 2 * s, y - 5 * s, (30, 30, 34)); cv.line(x + 4 * s, y - 9 * s, x + 2 * s, y - 5 * s, (30, 30, 34))

# ---------------- BINALAR ----------------
def barracks(w=76, h=30):
    b = Surf(w + 10, h + 26)
    ox, gy = 5, h + 22
    wall = (190, 176, 142)
    b.poly([(ox - 3, gy - h), (ox + w + 3, gy - h), (ox + w - 7, gy - h - 14), (ox + 7, gy - h - 14)], (150, 70, 52), (104, 44, 36))
    for r in range(0, 14, 3):
        b.line(ox - 3 + r * .7, gy - h - r, ox + w + 3 - r * .7, gy - h - r, (86, 36, 30), .8)
    b.line(ox + 7, gy - h - 14, ox + w - 7, gy - h - 14, (200, 110, 84))
    for y in range(int(gy - h), int(gy)):
        for x in range(ox, ox + w):
            n = noise(x, y, 1)
            b.px(x, y, lit(wall, 1.06 - (y - (gy - h)) / h * .26 + (n - .5) * .1))
    b.rect(ox, gy - 5, w, 5, (110, 104, 92))
    for x in range(ox, ox + w, 6):
        b.line(x, gy - 5, x, gy - 1, (84, 80, 72))
    b.rect(ox, gy - h, w, 2, (140, 128, 100))
    for i in range(4):
        wx = ox + 8 + i * 17
        if i == 2:
            b.rect(wx - 1, gy - 20, 12, 20, (74, 48, 34)); b.ell(wx + 5, gy - 20, 6, 4, (74, 48, 34))
            b.rect(wx + 1, gy - 16, 8, 16, (96, 64, 44)); b.rect(wx + 4, gy - 13, 2, 3, (200, 170, 80))
        else:
            b.rect(wx - 1, gy - 22, 11, 14, (82, 70, 58))
            b.rect(wx, gy - 21, 9, 12, (250, 214, 110) if i != 1 else (110, 150, 182))
            b.line(wx + 4, gy - 21, wx + 4, gy - 9, (82, 70, 58)); b.line(wx, gy - 15, wx + 9, gy - 15, (82, 70, 58))
            b.rect(wx - 3, gy - 22, 2, 14, (96, 112, 70)); b.rect(wx + 10, gy - 22, 2, 14, (96, 112, 70))
    b.rect(ox + w - 18, gy - h - 22, 6, 12, (120, 100, 84)); b.rect(ox + w - 19, gy - h - 23, 8, 2, (84, 70, 60))
    b.outline((44, 30, 26))
    return b



def warehouse(w=68, h=34):
    b = Surf(w + 8, h + 22)
    ox, gy = 4, h + 18
    for y in range(int(gy - h), int(gy)):
        for x in range(w):
            c = (146, 152, 150) if x % 4 < 2 else (118, 124, 124)
            b.px(ox + x, y, lit(c, 1.1 - (y - (gy - h)) / h * .35))
    b.poly([(ox - 3, gy - h), (ox + w + 3, gy - h), (ox + w - 8, gy - h - 12), (ox + 8, gy - h - 12)], (110, 116, 118), (74, 80, 84))
    b.line(ox + 8, gy - h - 12, ox + w - 8, gy - h - 12, (190, 196, 198))
    for x in range(ox + 6, ox + w - 4, 7):
        b.line(x, gy - h - 12 + 1, x - 1, gy - h, (60, 66, 70), .6)
    mx = ox + w // 2
    b.rect(mx - 15, gy - 24, 30, 24, (66, 56, 48)); b.rect(mx - 13, gy - 22, 26, 22, (96, 82, 66))
    b.line(mx, gy - 22, mx, gy, (60, 52, 44))
    b.line(mx - 13, gy - 22, mx, gy, (70, 60, 50), .7); b.line(mx + 13, gy - 22, mx, gy, (70, 60, 50), .7)
    for vx in (ox + 8, ox + w - 14):
        b.rect(vx, gy - h + 6, 6, 4, (50, 56, 60)); b.rect(vx, gy - h + 6, 6, 1, (170, 176, 180))
    b.rect(ox + 4, gy - 6, 10, 6, (122, 98, 60)); b.rect(ox + 6, gy - 11, 9, 5, (136, 108, 66))
    b.outline((38, 42, 46))
    return b


def fuel_tank(w=28, h=42):
    b = Surf(w + 6, h + 14)
    ox, gy = 3, h + 10
    for x in range(w):
        t = x / (w - 1)
        c = mix((226, 224, 214), (96, 100, 108), t ** .8)
        b.rect(ox + x, gy - h + 4, 1, h - 4, c)
    b.ell(ox + w / 2, gy - h + 4, w / 2, 5, (230, 230, 224)); b.ell(ox + w / 2 - 2, gy - h + 3, w / 3, 2.2, (250, 250, 246))
    for yy in (gy - h + 14, gy - h // 2 + 4, gy - 8):
        b.rect(ox, yy, w, 2, (70, 74, 80)); b.rect(ox, yy, w, 1, (150, 154, 160))
    for k in range(5):
        b.px(ox + 3 + k * 5, gy - h + 12, (60, 64, 70))
    b.rect(ox + w - 7, gy - h + 4, 2, h - 8, (60, 64, 70)); b.line(ox + w - 7, gy - h + 8, ox + w - 5, gy - 6, (60, 64, 70))
    b.rect(ox + 4, gy - 1, w - 8, 3, (70, 66, 60)); b.rect(ox - 2, gy + 1, w + 4, 2, (60, 56, 52))
    b.rect(ox + 4, gy - 22, 10, 7, (196, 60, 44)); b.rect(ox + 6, gy - 20, 6, 1, (245, 220, 210))
    b.outline((40, 42, 46))
    return b


def tower(h=60):
    b = Surf(32, h + 8)
    ox, gy = 16, h + 6
    for s_ in (-1, 1):
        b.line(ox + s_ * 10, gy, ox + s_ * 5, gy - h + 16, (92, 70, 48)); b.line(ox + s_ * 10 + 1, gy, ox + s_ * 5 + 1, gy - h + 16, (126, 100, 70))
    for k in range(3):
        yy = gy - 6 - k * 14
        b.line(ox - 9 + k * 1.2, yy, ox + 9 - k * 1.2, yy - 12, (78, 60, 42)); b.line(ox + 9 - k * 1.2, yy, ox - 9 + k * 1.2, yy - 12, (78, 60, 42))
    b.rect(ox - 11, gy - h + 6, 22, 11, (130, 104, 74)); b.rect(ox - 9, gy - h + 8, 18, 5, (250, 220, 120))
    b.poly([(ox - 13, gy - h + 6), (ox + 13, gy - h + 6), (ox + 7, gy - h), (ox - 7, gy - h)], (96, 48, 40), (70, 34, 30))
    b.rect(ox + 8, gy - h + 9, 6, 2, (210, 210, 200))
    b.outline((40, 30, 24))
    return b


def aa_gun():
    b = Surf(34, 28)
    b.ell(14, 22, 12, 5, (90, 84, 70)); b.rect(5, 18, 18, 5, (110, 104, 86)); b.rect(5, 18, 18, 1, (160, 152, 124))
    b.rect(10, 12, 9, 8, (72, 78, 82)); b.rect(10, 12, 9, 1, (140, 146, 150))
    b.line(16, 14, 29, 4, (50, 54, 58)); b.line(16, 15, 29, 5, (90, 96, 100)); b.line(17, 12, 30, 3, (50, 54, 58))
    b.outline((30, 30, 32))
    return b


def sandbags(w=26):
    b = Surf(w + 2, 12)
    for row, n in enumerate((w // 7, w // 7 - 1)):
        for i in range(n):
            b.ell(4 + i * 7 + row * 3.5, 9 - row * 4, 3.8, 2.6, (178, 156, 108)); b.ell(3 + i * 7 + row * 3.5, 8 - row * 4, 2.6, 1.2, (210, 190, 140))
    b.outline((70, 58, 40))
    return b


def flames(cv, x, y, w, seed, t=1.0):
    r = random.Random(seed)
    for k in range(int(w / 3)):
        fx = x + r.random() * w
        fh = (6 + r.random() * 20) * t
        for lvl, (c1, c2) in enumerate(((hx('#d6521a'), hx('#ffb02e')), (hx('#ff9a22'), hx('#fff0a0')))):
            ww = (4 - lvl * 2) * (0.6 + r.random() * .6)
            cv.poly([(fx - ww, y), (fx + ww, y), (fx + r.uniform(-2, 2), y - fh * (1 - lvl * .4))], c1, c2)


# ---------------- PATLAMA ----------------
def smoke_column(cv, x, y, R, seed, n=46, dark=1.0, wind=.35):
    r = random.Random(seed)
    for k in range(n - 1, -1, -1):          # en eski (ust) once, en yeni (alt) en son
        t = k / (n - 1)
        px_ = x + wind * R * k * .12 + math.sin(k * .7 + seed) * R * .2 * (t + .3) + r.uniform(-.14, .14) * R * (.4 + t)
        py_ = y - R * .45 - k * R * .145 + r.uniform(-.05, .05) * R
        pr = R * (.26 + .5 * t ** .75) * r.uniform(.7, 1.25)
        warm = max(0.0, 1 - t * 2.2)
        base = mix((86, 84, 88), (44, 40, 42), 1 - t)
        base = mix(base, (120, 78, 56), warm * .55)
        for j in range(int(py_ - pr), int(py_ + pr) + 1):
            for i in range(int(px_ - pr * 1.1), int(px_ + pr * 1.1) + 1):
                u = (i - px_) / (pr * 1.1); v = (j - py_) / pr
                if u * u + v * v <= 1:
                    hl = -u * .55 - v * .6
                    c = lit(base, 1.0 + hl * .55 + (noise(i, j, seed) - .5) * .18)
                    if BAYER[j % 4][i % 4] / 16 < max(0, hl - .3):
                        c = lit(c, 1.25)
                    cv.px(i, j, c, .9 * dark)


def fireball(cv, x, y, R, seed, glow=True):
    if glow:
        for k in (4, 3, 2, 1):
            cv.ell(x, y, R * (1.0 + k * .55), R * (.8 + k * .45), (255, 140, 50), .045)
    stops = [(255, 250, 220), (255, 226, 120), (255, 176, 52), (236, 110, 28), (190, 64, 24), (110, 40, 24)]
    for j in range(int(y - R * 1.6), int(y + R * 1.2)):
        for i in range(int(x - R * 1.6), int(x + R * 1.6)):
            dx = (i - x) / R; dy = (j - y) / R * 1.08
            d = math.hypot(dx, dy)
            if d > 1.5:
                continue
            ang = math.atan2(dy, dx)
            edge = 1 + .09 * math.sin(ang * 3 + seed) + .06 * math.sin(ang * 6 + seed * 2.1) + .05 * math.sin(i * .5 + seed * 1.7) * math.sin(j * .45 + seed)
            edge *= 1.0 + max(0, -dy) * .12
            v = d / edge
            if v >= 1.0:
                continue
            lvl = v * (len(stops) - 1) * 0.98 + (BAYER[j % 4][i % 4] / 16 - .5) * .9 + (noise(i, j, seed) - .5) * .5
            k = max(0, min(len(stops) - 1, int(lvl + .5)))
            c = stops[k]
            if dy > .5:
                c = lit(c, .88)
            cv.px(i, j, c)


def debris(cv, x, y, R, seed, n=34):
    r = random.Random(seed)
    for _ in range(n):
        a = r.uniform(.2, 2.94); sp = r.uniform(.8, 2.1)
        dx = math.cos(a) * sp * R; dy = -math.sin(a) * sp * R * .95 + (sp * sp * R * .2)
        c = r.choice([(36, 32, 30), (92, 58, 34), (255, 170, 50), (66, 66, 72)])
        sz = r.choice([1, 1, 2])
        cv.rect(x + dx, y + dy, sz, sz, c)
        if r.random() < .5:
            cv.line(x + dx * .72, y + dy * .72, x + dx, y + dy, (255, 190, 80), .55)


def shockwave(cv, x, y, R, a=.35):
    for k in range(2):
        cv.ell(x, y, R * (1 + k * .07), R * .16 * (1 + k * .07), (255, 236, 200), a * (1 - k * .5))


def explosion(cv, x, y, R, seed, wind=.35):
    smoke_column(cv, x, y, R, seed, wind=wind)
    shockwave(cv, x, y + R * .55, R * 1.7)
    fireball(cv, x, y - R * .15, R, seed)
    debris(cv, x, y - R * .15, R, seed + 5)

# ---------------- ZEMIN / ORTAK ----------------
def ground(cv, y0, c1, c2, seed, tex=(.10, 1.0)):
    for y in range(y0, H):
        t = (y - y0) / max(1, H - y0)
        for x in range(W):
            c = mix(c1, c2, t)
            n = noise(x // 2, y // 2, seed)
            c = lit(c, 1 + (n - .5) * tex[0] * 2)
            if noise(x, y, seed + 2) > .985:
                c = lit(c, 1.25)
            cv.p[y][x] = c



def grass_fg(cv, seed, y0, col, n=140):
    r = random.Random(seed)
    for _ in range(n):
        x = r.randrange(W); y = r.randrange(y0, H)
        hh = r.randrange(5, 12)
        for k in range(hh):
            cv.px(x + (k * (r.random() - .5)) * .3, y - k, lit(col, .55 + k / hh * .6))


def shadow(cv, x, y, w, a=.35):
    cv.ell(x, y, w, max(1.5, w * .12), (0, 0, 0), a)


def mist(cv, y0, y1, col, a):
    for y in range(y0, y1):
        t = 1 - abs((y - (y0 + y1) / 2) / ((y1 - y0) / 2))
        for x in range(W):
            cv.px(x, y, col, a * t)


def sun(cv, x, y, r, c1, c2, glow):
    for k in range(7, 0, -1):
        cv.ell(x, y, r + k * 9, r + k * 9, glow, .035)
    cv.ell(x, y, r, r, c2); cv.ell(x, y, r * .78, r * .78, c1)


def rays(cv, x, y, n, a, col):
    for k in range(n):
        ang = -math.pi + (k + .5) * math.pi / n
        w = .035
        L = 260
        pts = [(x, y), (x + math.cos(ang - w) * L, y + math.sin(ang - w) * L), (x + math.cos(ang + w) * L, y + math.sin(ang + w) * L)]
        cv.poly(pts, col, None, a)


# ---------------- SAHNELER ----------------
def f1():
    c = Surf(W, H)
    c.sky(hx('#1c2b66'), hx('#f6a45a'), 0, 190, 20)
    r = random.Random(3)
    for _ in range(34):
        c.px(r.randrange(W), r.randrange(80), (255, 255, 255), r.choice([.5, .8, 1.0]))
    sun(c, 360, 188, 34, hx('#fff0c0'), hx('#ffc878'), hx('#ffb060'))
    mountains(c, 196, hx('#7a6a98'), 62, 1, .022, hx('#ffd8a8'))
    mountains(c, 210, hx('#5a4e78'), 40, 2, .034, hx('#f0b890'))
    mist(c, 176, 214, hx('#f6c898'), .28)
    ground(c, 212, hx('#5a5238'), hx('#3a3424'), 5)
    for y in range(232, 262):
        for x in range(W):
            c.px(x, y, lit(hx('#8d8368'), .94 + noise(x, y, 8) * .12 - (y - 232) / 30 * .12))
    for i in range(0, W, 36):
        c.rect(i, 246, 18, 2, hx('#e0d8b8'), .85)
    wh = warehouse(); c.blit(wh, 10, 232 - wh.h + 2)
    shadow(c, 54, 233, 46, .3)
    c.line(440, 233, 440, 196, hx('#5a4a38'))
    c.poly([(440, 197), (462, 201), (462, 207), (440, 207)], hx('#d8603a'), hx('#a43a26'))
    for xx in (446, 452, 458):
        c.rect(xx, 198, 2, 9, hx('#f4f0e0'), .8)
    for i, xx in enumerate((170, 262, 354)):
        shadow(c, xx + 2, 234, 28, .4)
        biplane(c, xx, 218, 1, 1.0, prop=i, variant=i)
    mist(c, 236, 262, hx('#f4c090'), .15)
    grass_fg(c, 11, 262, hx('#6a6a3a'), 180)
    vignette(c)
    return c


def f2():
    c = Surf(W, H)
    c.sky(hx('#3b6cc0'), hx('#f7d49a'), 0, 200, 18)
    cloud(c, 40, 50, 1.2); cloud(c, 300, 34, 1.6); cloud(c, 190, 100, .9, a=.9)
    mountains(c, 208, hx('#7390b4'), 48, 4, .028, hx('#e4eef8'))
    mountains(c, 220, hx('#56784f'), 30, 5, .05, hx('#9cbf7e'))
    ground(c, 220, hx('#5c7a46'), hx('#3d5430'), 6)
    for y in range(238, 268):
        for x in range(W):
            c.px(x, y, lit(hx('#9a9070'), .94 + noise(x, y, 9) * .12))
    for i in range(0, W, 36):
        c.rect(i, 252, 18, 2, hx('#ebe4c8'), .85)
    for k in range(14):
        c.ell(150 - k * 12, 242 - k * .9 - (noise(k, 1, 2) * 3), 7 + k * 1.3, 5 + k * .9, (196, 180, 144), max(.05, .5 - k * .03))
    shadow(c, 160, 240, 30, .4)
    biplane(c, 166, 224, 1, 1.0, prop=1, variant=0)
    shadow(c, 308, 244, 22, .2)
    biplane(c, 306, 160, 1, 1.0, prop=2, variant=1)
    biplane(c, 420, 100, 1, .75, prop=0, variant=2)
    for k in range(10):
        c.line(250 - k * 3, 168 + k * .5, 276 - k * 3, 168 + k * .5, (255, 255, 255), .08)
    grass_fg(c, 12, 262, hx('#4a6a36'), 120)
    vignette(c, .45)
    return c


def f3():
    c = Surf(W, H)
    c.sky(hx('#2a64cc'), hx('#d6eaff'), 0, 270, 22)
    sun(c, 100, 56, 20, hx('#fffbe0'), hx('#fff0b0'), hx('#fff0c0'))
    rays(c, 100, 56, 7, .035, hx('#fff6d0'))
    for x, y, s in ((300, 40, .9), (30, 100, .7), (400, 120, .8)):
        cloud(c, x, y, s, a=.85)
    for x, y, s, sh in ((-20, 190, 3.0, (150, 172, 214)), (150, 200, 3.4, (150, 172, 214)), (330, 196, 3.0, (150, 172, 214)), (60, 240, 3.6, (132, 156, 204)), (260, 252, 3.8, (132, 156, 204)), (420, 244, 3.4, (132, 156, 204))):
        cloud(c, x, y, s, shade=sh)
    for k in range(6):
        c.line(40 + k * 4, 124 + k * 2.4, 190, 118 + k * 1.2, (255, 255, 255), .05)
    biplane(c, 330, 104, 1, 1.0, prop=0, variant=0)
    biplane(c, 250, 130, 1, .82, prop=1, variant=1)
    biplane(c, 188, 154, 1, .7, prop=2, variant=2)
    biplane(c, 262, 70, 1, .66, prop=1, variant=1)
    biplane(c, 130, 90, 1, .5, prop=0, variant=0)
    biplane(c, 70, 138, 1, .42, prop=2, variant=2)
    vignette(c, .4)
    return c


def depot(c):
    ground(c, 216, hx('#6a7348'), hx('#3e4630'), 14)
    c.rect(0, 226, W, 5, hx('#b8aa84'))
    bk = barracks(); c.blit(bk, 214, 226 - bk.h + 4)
    wh = warehouse(); c.blit(wh, 300, 226 - wh.h + 4)
    for xx in (378, 402):
        ft = fuel_tank(); c.blit(ft, xx, 226 - ft.h + 4)
    tw = tower(); c.blit(tw, 440, 226 - tw.h + 4)
    c.line(466, 226, 466, 150, hx('#5a5a5a')); c.px(466, 148, hx('#ff3030'))
    for yy in range(160, 226, 11):
        c.line(463, yy, 469, yy - 7, hx('#6a6a6a'), .8)
    sb = sandbags(); c.blit(sb, 196, 222)
    ag = aa_gun(); c.blit(ag, 340, 226 - ag.h + 4)
    for xx in range(200, 470, 14):
        c.line(xx, 226, xx, 218, hx('#5a4a38'))
    c.line(200, 220, 470, 220, hx('#403a30'), .8)
    shadow(c, 252, 227, 42, .3); shadow(c, 334, 227, 40, .3)


def river_bridge(c):
    WL = 234
    for y in range(WL - 6, 270):
        shore = int(207 + 7 * math.sin(y * .31) + noise(y, 1, 5) * 4)
        t = max(0.0, (y - WL) / (270 - WL))
        for x in range(0, shore):
            n = noise(x // 2, y, 21)
            col = lit(mix(hx('#2c6fa6'), hx('#123660'), t), .95 + n * .12)
            if (x + y * 3) % 19 == 0:
                col = lit(col, 1.45)
            c.px(x, y, col)
        for k in range(12):                      # islak kum -> cimen gecisi
            c.px(shore + k, y, mix(hx('#9a8e68'), hx('#6a7348'), k / 11.0) if k else hx('#cfe8f4'), 1.0 if k else .7)
    r = random.Random(2)
    for _ in range(14):
        rx = r.randrange(204, 232); ry = r.randrange(WL, 262)
        c.ell(rx, ry, r.randrange(2, 5), 2, lit(hx('#8a8470'), .7 + r.random() * .4))
    # kopru govdesi
    c.rect(10, 206, 192, 28, hx('#8c8676'))
    for yy in range(207, 234, 4):
        c.line(10, yy, 202, yy, hx('#767060'), .55)
    for xx in range(10, 202, 9):
        c.line(xx + (yy % 2) * 4, 206, xx, 234, hx('#6c6658'), .35)
    # kemerler: yalnizca su cizgisinin ustu (yari elips)
    for k in range(4):
        cx_ = 40 + k * 44
        for y in range(210, WL):
            for x in range(cx_ - 19, cx_ + 20):
                if ((x - cx_) / 18.0) ** 2 + ((y - WL) / 24.0) ** 2 <= 1:
                    shade = (y - 210) / 24.0
                    c.px(x, y, mix(hx('#1a1c24'), hx('#2a4e72'), shade * .8))
        for x in range(cx_ - 19, cx_ + 20):                       # kemer tasi sirasi
            yy = WL - 24 * math.sqrt(max(0, 1 - ((x - cx_) / 18.0) ** 2)) if abs(x - cx_) <= 18 else None
            if yy is not None:
                c.px(x, int(yy) - 1, hx('#b4ae9a'))
    # korkuluk + yol
    c.rect(10, 200, 192, 6, hx('#9a9484')); c.rect(10, 200, 192, 1, hx('#d4cebc'))
    for xx in range(10, 202, 6):
        c.rect(xx, 194, 2, 6, hx('#847e6e'))
    c.rect(10, 193, 192, 2, hx('#aaa496'))
    for xx in (12, 188):
        c.rect(xx, 206, 14, 28, hx('#807a6a'))
    # su yansimasi ve kopuk
    for k in range(4):
        c.rect(30 + k * 44, WL + 2 + k % 2 * 2, 20, 1, (255, 255, 255), .22)
        c.rect(34 + k * 44, WL + 8, 12, 1, (255, 255, 255), .12)
    for k in range(4):
        c.rect(22 + k * 44 - 2, WL - 1, 5, 2, (240, 248, 255), .4)


def f4():
    c = Surf(W, H)
    c.sky(hx('#6e87ab'), hx('#ecd9b6'), 0, 216, 18)
    cloud(c, 40, 36, 1.0, a=.9); cloud(c, 360, 22, 1.2, a=.9)
    mountains(c, 214, hx('#7c8aa2'), 70, 7, .02, hx('#f0e8d0'))
    mountains(c, 222, hx('#586a52'), 34, 8, .045, hx('#94b078'))
    depot(c)
    river_bridge(c)
    # ucaksavar dumani (kucuk, hafif)
    r = random.Random(8)
    for xx, yy, s in ((236, 84, 4), (258, 72, 5), (286, 98, 4), (214, 60, 4), (262, 112, 3)):
        for k in range(5):
            ax = xx + r.uniform(-s, s); ay = yy + r.uniform(-s * .7, s * .7)
            c.ell(ax, ay, s * .9, s * .7, (72, 72, 78), .5); c.ell(ax - 1, ay - 1, s * .5, s * .4, (150, 150, 156), .45)
    biplane(c, 120, 62, 1, 1.0, prop=0, variant=0)
    biplane(c, 52, 36, 1, .82, prop=1, variant=1)
    bomb(c, 156, 84, .35, s=1.0); bomb(c, 188, 124, .4, s=1.1); bomb(c, 214, 164, .4, s=1.2)
    mist(c, 214, 232, hx('#e8d8b8'), .2)
    grass_fg(c, 15, 268, hx('#58704a'), 160)
    vignette(c)
    return c


def f5():
    c = Surf(W, H)
    c.sky(hx('#46365a'), hx('#e98a52'), 0, 216, 18)
    sun(c, 90, 150, 26, hx('#ffe0a8'), hx('#ffb868'), hx('#ff9048'))
    mountains(c, 214, hx('#5a4a66'), 70, 7, .02, hx('#d89870'))
    mountains(c, 222, hx('#3a3a38'), 34, 8, .045, hx('#8a6a4a'))
    depot(c)
    river_bridge(c)
    flames(c, 70, 198, 40, 1, .8)
    explosion(c, 118, 202, 16, 7, .3)                  # kopruye kucuk isabet
    explosion(c, 252, 206, 24, 1, .3)                  # baraka
    explosion(c, 330, 212, 18, 2, .3)                  # depo
    explosion(c, 392, 214, 40, 3, .3)                  # yakit tanklari (ikincil patlama)
    flames(c, 222, 198, 60, 4, 1.0); flames(c, 306, 194, 46, 5, .9); flames(c, 446, 186, 22, 6, .9)
    for gx, gy, gr in ((252, 222, 60), (392, 224, 80)):
        c.ell(gx, gy, gr, gr * .22, (255, 130, 50), .16)
    biplane(c, 122, 58, -1, 1.0, prop=1, variant=0)
    biplane(c, 196, 36, -1, .82, prop=2, variant=1)
    biplane(c, 56, 100, -1, .7, prop=0, variant=2)
    mist(c, 200, 232, hx('#4a3a38'), .2)
    grass_fg(c, 16, 268, hx('#3a3a28'), 160)
    vignette(c, .6)
    return c


G = {'S': ['01111', '10000', '10000', '01110', '00001', '00001', '11110'], 'K': ['10001', '10010', '10100', '11000', '10100', '10010', '10001'],
     'Y': ['10001', '10001', '01010', '00100', '00100', '00100', '00100'], 'I': ['11111', '00100', '00100', '00100', '00100', '00100', '11111'],
     'R': ['11110', '10001', '10001', '11110', '10100', '10010', '10001']}


def title(c, text, x, y, s):
    cx = x
    for ch in text:
        for r, row in enumerate(G[ch]):
            for k, v in enumerate(row):
                if v == '1':
                    c.rect(cx + k * s - 3, y + r * s - 3, s + 6, s + 6, hx('#2a0a14'))
        cx += 6 * s
    cx = x
    for ch in text:
        for r, row in enumerate(G[ch]):
            for k, v in enumerate(row):
                if v == '1':
                    c.rect(cx + k * s, y + r * s + 3, s, s, hx('#8a1a1a'))
                    c.rect(cx + k * s, y + r * s, s, s, mix(hx('#fff4a8'), hx('#e0902a'), r / 6))
                    c.rect(cx + k * s, y + r * s, s, 2, hx('#ffffff'), .6)
        cx += 6 * s


def f6():
    c = Surf(W, H)
    c.sky(hx('#0a1030'), hx('#7a3a60'), 0, 250, 22)
    r = random.Random(4)
    for _ in range(110):
        c.px(r.randrange(W), r.randrange(150), (255, 255, 255) if r.random() < .7 else (255, 224, 150), r.choice([.4, .7, 1]))
    c.ell(390, 62, 22, 22, hx('#f6f0d8')); c.ell(384, 58, 18, 18, hx('#fffaf0'))
    for k in range(4):
        c.ell(390, 62, 22 + k * 9, 22 + k * 9, hx('#fff0c0'), .04)
    mountains(c, 214, hx('#2c2248'), 70, 9, .018, hx('#8a6a9a'))
    mountains(c, 232, hx('#1a1230'), 50, 10, .03, hx('#5a4a78'))
    mountains(c, 250, hx('#0e0a1c'), 30, 11, .05, hx('#3a2a50'))
    for k in range(5):
        c.ell(240, 118, 150 + k * 25, 46 + k * 10, hx('#ff9060'), .03)
    title(c, 'SKYIRS', 62, 84, 11)
    biplane(c, 90, 40, 1, .8, prop=1, variant=2, a=.95)
    biplane(c, 400, 156, -1, .8, prop=0, variant=2, a=.95)
    vignette(c, .55)
    return c


def png_bytes(w, h, rows):
    raw = b''.join(b'\x00' + r for r in rows)

    def ch(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b'')


def to_rows(cv, sc):
    rows = []
    for y in range(H):
        row = b''.join(bytes(cv.p[y][x] or (255, 0, 255)) * sc for x in range(W))
        rows.extend([row] * sc)
    return rows


def save(path, cv, sc):
    open(path, 'wb').write(png_bytes(W * sc, H * sc, to_rows(cv, sc)))


def sheet(frames, path, cols=2):
    pad = 6
    rows_n = (len(frames) + cols - 1) // cols
    TW, TH = cols * W + (cols + 1) * pad, rows_n * H + (rows_n + 1) * pad
    big = [[(20, 20, 24)] * TW for _ in range(TH)]
    for i, f in enumerate(frames):
        ox = pad + (i % cols) * (W + pad); oy = pad + (i // cols) * (H + pad)
        for y in range(H):
            for x in range(W):
                big[oy + y][ox + x] = f.p[y][x] or (255, 0, 255)
    rows = [b''.join(bytes(c) for c in row) for row in big]
    open(path, 'wb').write(png_bytes(TW, TH, rows))


def main():
    os.makedirs(OUT, exist_ok=True)
    frames = [f1(), f2(), f3(), f4(), f5(), f6()]
    for i, f in enumerate(frames, 1):
        save(f'{OUT}/frame_{i}.png', f, 2)
    sheet(frames, f'{OUT}/storyboard.png', 2)
    print('storyboard v2:', OUT)


if __name__ == '__main__':
    main()
