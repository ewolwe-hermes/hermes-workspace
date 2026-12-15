#!/usr/bin/env python3
"""Depo ana gorselleri: assets/banner.svg, assets/card-*.svg, assets/social-preview.png.
Bagimlilik yok (stdlib). Kullanim: python3 tools/gen_cards.py"""
import json, os, re, html, zlib, struct, random
from xml.dom import minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f"{ROOT}/assets"
tpl = open(f"{ROOT}/skyirs/index.template.html", encoding="utf-8").read()
_m = re.search(r"const PAL = \[(.*?)\];", tpl, re.S)
PAL_SKY = re.findall(r"'(#[0-9a-fA-F]{6})'", _m.group(1))
assert len(PAL_SKY) == 16
PAL_C64 = ['#000000', '#ffffff', '#a14d43', '#6abfc7', '#a157a4', '#5cac5f', '#4040df', '#bfce89',
           '#a1683c', '#6c5015', '#cb7e75', '#626262', '#898989', '#9ae29b', '#7c7cff', '#adadad']
SKY = json.load(open(f"{ROOT}/skyirs/data/sprites.json"))
YA = json.load(open(f"{ROOT}/yildiz-avcisi/sprites.json"))

# meyve-bahcesi icin kendi piksel cizimlerimiz (palet: harf -> renk)
FP = {'r': '#e0453a', 'R': '#a82a2a', 'g': '#4caf50', 'G': '#2e7d32', 'b': '#7a4a1e', 'y': '#f5d442',
      'Y': '#c9a227', 'p': '#8e44ad', 'P': '#5e2a7a', 'w': '#ffffff', 'k': '#1a1a1a', 'o': '#f29b38',
      'O': '#c9701a', 'n': '#f2b48a', 'h': '#ff8fa3'}
FRUIT = {
    'apple': ["....bg....", "...bgg....", ".rrrbrrr..", "rrwrrrrrr.", "rwrrrrrrR.", "rrrrrrrrR.",
              "rrrrrrrRR.", ".rrrrrrR..", "..RrrrR...", "....RR...."],
    'banana': ["..........", "......bb..", ".....yyY..", "....yyyY..", "...yyyY...", "..yyyyY...",
               ".yyyyYY...", "yyyyYY....", "yyYY......", "bY........"],
    'grapes': ["....bg....", "...gggg...", ".pp.pp.pp.", ".pwpppwpp.", "..pppppP..", "..pwppPP..",
               "...pppP...", "...pwpP...", "....pP....", ".....P...."],
    'orange': ["....g.....", "...ggg....", "..oooooo..", ".owooooOo.", ".oooooooO.", ".oooooooO.",
               ".oooooOOO.", "..ooooOO..", "...OOOO...", ".........."],
}
CAT = ["..o......o..", ".ooo....ooo.", ".oooooooooo.", "oooooooooooo", "ookkooookkoo", "ookwooookwoo",
       "oooooooooooo", "ooooonnooooo", "oooonknnoooo", "owoooknoooow", ".oooooooooo.", "..oooooooo.."]
CAT = [r.replace('n', 'h') if i == 7 else r for i, r in enumerate(CAT)]

BG = "#0b0e24"
FONT = "font-family=\"'Courier New',Courier,monospace\""
CW = 0.62  # guvenli monospace genislik orani (Courier New 0.60, DejaVu Mono 0.602)
CHECKS = []


def fit(name, t, size, x0, x1, spacing=0, anchor="start"):
    """metin genisligini tahmin edip [x0,x1] sinirinda mi dogrular."""
    w = len(t) * (size * CW + spacing)
    CHECKS.append((name, t, round(w), x1 - x0))
    assert w <= x1 - x0, f"TASMA {name}: {w:.0f} > {x1-x0}"


def text(x, y, t, size, fill, anchor="start", weight="bold", extra=""):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" {FONT} {extra}>{html.escape(t, quote=False)}</text>')


def grid(rows, x, y, s, pal, extra=""):
    out = [f'<g transform="translate({x},{y})" shape-rendering="crispEdges" {extra}>']
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            ch = row[c]
            if ch == '.':
                c += 1
                continue
            e = c
            while e < len(row) and row[e] == ch:
                e += 1
            col = pal[int(ch, 16)] if isinstance(pal, list) else pal[ch]
            out.append(f'<rect x="{c*s}" y="{r*s}" width="{(e-c)*s}" height="{s}" fill="{col}"/>')
            c = e
    out.append('</g>')
    return "".join(out)


def dims(rows, s):
    return len(rows[0]) * s, len(rows) * s


def stars(w, h, n, seed, y0=0):
    rnd = random.Random(seed)
    return "".join(
        f'<rect x="{rnd.randint(4,w-6)}" y="{rnd.randint(y0,h-6)}" width="{s}" height="{s}" fill="#fff" opacity="{o}"/>'
        for s, o in ((rnd.choice([2, 2, 3]), rnd.choice([.25, .4, .7])) for _ in range(n)))


CSS = ('<style>.bob{animation:bob 3s ease-in-out infinite}.b2{animation-delay:-1s}.b3{animation-delay:-2s}'
       '@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}'
       '@media (prefers-reduced-motion:reduce){.bob{animation:none}}</style>')


def bob(inner, x, y, cls):
    # dis g: konum, ic g: animasyon (transform cakismasin)
    return f'<g transform="translate({x},{y})"><g class="bob {cls}">{inner}</g></g>'


def svg(w, h, body, label, accent):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{html.escape(label)}">{CSS}'
            f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b0e24"/>'
            f'<stop offset="1" stop-color="#151a40"/></linearGradient></defs>'
            f'<rect width="{w}" height="{h}" rx="14" fill="url(#bg)"/>'
            f'<rect x="1.5" y="1.5" width="{w-3}" height="{h-3}" rx="13" fill="none" stroke="{accent}" stroke-opacity=".45" stroke-width="3"/>'
            f'{body}</svg>')


def card(name, title, desc, accent, items, label):
    """items: [(svg_icerik_(0,0 orijinli), w, h)] alt hizali, soldan saga."""
    W, H = 560, 240
    PADX = 28
    fit(name + " baslik", title, 30, PADX, W - PADX, 2)
    fit(name + " aciklama", desc, 13, PADX, W - PADX)
    b = [stars(W, H, 28, hash(name) % 1000 if False else sum(map(ord, name)))]
    b.append(text(PADX, 52, title, 30, accent, extra='letter-spacing="2"'))
    b.append(f'<rect x="{PADX}" y="62" width="48" height="4" fill="{accent}"/>')
    b.append(text(PADX, 88, desc, 13, "#c9cff5", weight="normal"))
    gap = 26
    total = sum(i[1] for i in items) + gap * (len(items) - 1)
    assert PADX + total <= W - PADX, f"{name}: sprite seridi sigmiyor {total}"
    x = PADX
    base = H - 22
    top = H
    for k, (g, w, h) in enumerate(items):
        y = base - h
        assert y >= 100, f"{name}: sprite metne cok yakin y={y}"
        b.append(bob(g, x, y, ["", "b2", "b3"][k % 3]))
        x += w + gap
    return svg(W, H, "".join(b), label, accent)


def item(rows, s, pal):
    w, h = dims(rows, s)
    return (grid(rows, 0, 0, s, pal), w, h)


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    minidom.parseString(content.encode("utf-8"))  # gecerli XML mi
    assert len(content.encode()) < 60000
    open(path, "w", encoding="utf-8").write(content)
    print("yazildi", os.path.relpath(path, ROOT), len(content.encode()), "bayt")


def banner():
    W, H = 1280, 300
    b = [stars(W, H, 70, 7)]
    title, sub = "GAME LAB", "small indie games - hand-drawn pixel art - built for gamepad and Xbox"
    fit("banner baslik", title, 96, 40, W - 40, 14)
    fit("banner alt", sub, 22, 40, W - 40)
    b.append(text(W // 2, 118, title, 96, "#eeee77", "middle",
                  extra='letter-spacing="14" stroke="#880000" stroke-width="10" paint-order="stroke"'))
    b.append(text(W // 2, 168, sub, 22, "#aaffee", "middle", "normal"))
    strip = [(SKY['p_spitfire'], 3, PAL_SKY), (SKY['p_f16'], 3, PAL_SKY), (SKY['e_jet'], 3, PAL_SKY),
             (YA['ship'], 5, PAL_C64), (YA['star'], 5, PAL_C64), (YA['alien'], 5, PAL_C64),
             (YA['bubble'], 5, PAL_C64), (FRUIT['apple'], 5, FP), (FRUIT['banana'], 5, FP),
             (FRUIT['grapes'], 5, FP), (CAT, 4, FP)]
    its = [item(r, s, p) for r, s, p in strip]
    gap = 44
    total = sum(i[1] for i in its) + gap * (len(its) - 1)
    assert total <= W - 80, total
    x = (W - total) // 2
    base = 280
    for k, (g, w, h) in enumerate(its):
        assert base - h >= 190
        b.append(bob(g, x, base - h, ["", "b2", "b3"][k % 3]))
        x += w + gap
    write(f"{OUT}/banner.svg", svg(W, H, "".join(b), "GAME LAB - small indie games", "#eeee77"))


def cards():
    sk = [item(SKY[n], 3, PAL_SKY) for n in ('p_f16', 'p_spitfire', 'e_jet')] + [item(SKY['boss1'], 2, PAL_SKY)]
    write(f"{OUT}/card-skyirs.svg", card(
        "skyirs", "SKYIRS", "Vertical shoot'em up: 7 aircraft, 6 levels, gamepad ready", "#eeee77", sk,
        "Skyirs - vertical shoot'em up"))
    ya = [item(YA[n], 6, PAL_C64) for n in ('ship', 'star', 'alien', 'bubble')]
    write(f"{OUT}/card-yildiz-avcisi.svg", card(
        "yildiz-avcisi", "YILDIZ AVCISI", "Easy C64-style space game for 5-year-olds", "#7c7cff", ya,
        "Yildiz Avcisi - easy C64-style space game"))
    mb = [item(FRUIT[n], 6, FP) for n in ('apple', 'banana', 'grapes', 'orange')] + [item(CAT, 7, FP)]
    write(f"{OUT}/card-meyve-bahcesi.svg", card(
        "meyve-bahcesi", "MEYVE BAHCESI", "First emoji prototype: a fruit garden with a cute cat", "#ff8fa3", mb,
        "Meyve Bahcesi - first emoji prototype"))


# ---------------- social preview PNG (saf Python) ----------------
F57 = {
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    ' ': ["00000"] * 7,
}


def png_write(path, W, H, px):
    raw = b"".join(b"\x00" + bytes(px[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def ch(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    data = (b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
            ch(b"IDAT", zlib.compress(raw, 9)) + ch(b"IEND", b""))
    open(path, "wb").write(data)
    print("yazildi", os.path.relpath(path, ROOT), len(data), "bayt")


def hex2rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def social():
    W, H = 1280, 640
    px = bytearray(W * H * 3)
    for y in range(H):  # dikey gradyan
        t = y / H
        c = (int(11 + 10 * t), int(14 + 12 * t), int(36 + 30 * t))
        px[y * W * 3:(y + 1) * W * 3] = bytes(c) * W

    def rect(x, y, w, h, c):
        x0, x1, y0, y1 = max(0, x), min(W, x + w), max(0, y), min(H, y + h)
        if x1 <= x0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            px[(yy * W + x0) * 3:(yy * W + x1) * 3] = row

    rnd = random.Random(5)
    for _ in range(110):
        v = rnd.choice([70, 110, 200])
        rect(rnd.randint(0, W - 4), rnd.randint(0, H - 4), rnd.choice([2, 3, 4]), 3, (v, v, v + 30))

    def spr(rows, x, y, s, pal):
        for r, row in enumerate(rows):
            for c, chv in enumerate(row):
                if chv != '.':
                    col = pal[int(chv, 16)] if isinstance(pal, list) else pal[chv]
                    rect(x + c * s, y + r * s, s, s, hex2rgb(col))

    def size(rows, s):
        return len(rows[0]) * s, len(rows) * s

    # baslik 5x7 font
    title, S = "GAME LAB", 16
    cols = len(title) * 6 - 1
    tw = cols * S
    tx, ty = (W - tw) // 2, 60
    for pas, off, col in ((0, S // 2, (136, 0, 0)), (1, 0, (238, 238, 119))):
        for i, chv in enumerate(title):
            for r, line in enumerate(F57[chv]):
                for c, bit in enumerate(line):
                    if bit == '1':
                        rect(tx + (i * 6 + c) * S + off, ty + r * S + off, S, S, col)
    rect(tx, ty + 7 * S + 40, tw, 6, (170, 255, 238))
    # sprite kompozisyonu
    row1 = [(SKY['p_spitfire'], 6, PAL_SKY), (SKY['p_f16'], 6, PAL_SKY), (SKY['boss1'], 4, PAL_SKY),
            (SKY['e_jet'], 6, PAL_SKY)]
    row2 = [(YA['ship'], 10, PAL_C64), (YA['star'], 10, PAL_C64), (YA['alien'], 10, PAL_C64),
            (YA['bubble'], 10, PAL_C64), (FRUIT['apple'], 8, FP), (FRUIT['banana'], 8, FP),
            (FRUIT['grapes'], 8, FP), (CAT, 8, FP)]
    for rowitems, base, gap in ((row1, 440, 50), (row2, 600, 40)):
        tot = sum(size(r, s)[0] for r, s, _ in rowitems) + gap * (len(rowitems) - 1)
        assert tot <= W - 80, tot
        x = (W - tot) // 2
        for r, s, p in rowitems:
            w, h = size(r, s)
            assert base - h >= ty + 7 * S + 60, (base - h)
            spr(r, x, base - h, s, p)
            x += w + gap
    os.makedirs(OUT, exist_ok=True)
    png_write(f"{OUT}/social-preview.png", W, H, px)


if __name__ == "__main__":
    banner()
    cards()
    social()
    print("metin sigma kontrolleri (ad, tahmini px, kullanilabilir px):")
    for c in CHECKS:
        print("  ", c[0], c[2], "/", c[3])
