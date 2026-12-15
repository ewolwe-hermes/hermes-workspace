#!/usr/bin/env python3
"""Animasyonlu GitHub profil SVG'leri uretir (contribution karesi tarzi, dark/light uyumlu, JS yok)."""
import json, random, os
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
random.seed(7)
FONT = {
 "E": ["11111","10000","10000","11110","10000","10000","11111"],
 "W": ["10001","10001","10001","10101","10101","11011","10001"],
 "O": ["01110","10001","10001","10001","10001","10001","01110"],
 "L": ["10000","10000","10000","10000","10000","10000","11111"],
}
STYLE = """<style>
:root{--e:#ebedf0;--l1:#9be9a8;--l2:#40c463;--l3:#30a14e;--l4:#216e39;--bg:#ffffff;--tx:#24292f}
@media (prefers-color-scheme: dark){:root{--e:#161b22;--l1:#0e4429;--l2:#006d32;--l3:#26a641;--l4:#39d353;--bg:#0d1117;--tx:#c9d1d9}}
.s{fill:var(--e)} .a{fill:var(--e);animation:on .6s ease-out forwards,pulse 3s ease-in-out infinite}
.t{fill:var(--e);animation:tw 4s ease-in-out infinite}
@keyframes on{to{fill:var(--l4)}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.72}}
@keyframes tw{0%,100%{fill:var(--e)}50%{fill:var(--l2)}}
@media (prefers-reduced-motion: reduce){.a,.t{animation:none}.a{fill:var(--l4)}}
text{font-family:'Courier New',monospace;fill:var(--tx)}
</style>"""

def header():
    C, R, S, G = 53, 7, 14, 4          # 53 hafta x 7 gun, GitHub grafigi gibi
    word = "EWOLWE"
    cols = len(word) * 5 + (len(word) - 1)
    c0 = (C - cols) // 2
    on = {}
    for i, ch in enumerate(word):
        for r, row in enumerate(FONT[ch]):
            for c, v in enumerate(row):
                if v == "1": on[(c0 + i * 6 + c, r)] = True
    W = C * (S + G) + G + 40; H = R * (S + G) + G + 120
    ox, oy = 20, 20
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="ewolwe">', STYLE,
           f'<rect width="{W}" height="{H}" rx="12" fill="var(--bg)"/>']
    n = 0
    for c in range(C):
        for r in range(R):
            x = ox + G + c * (S + G); y = oy + G + r * (S + G)
            if (c, r) in on:
                d = round(0.5 + (c - c0) * 0.09 + r * 0.012, 2)  # soldan saga kare kare yanar
                out.append(f'<rect class="a" x="{x}" y="{y}" width="{S}" height="{S}" rx="3" style="animation-delay:{d}s,{d+1}s"/>')
            elif random.random() < .12:
                out.append(f'<rect class="t" x="{x}" y="{y}" width="{S}" height="{S}" rx="3" style="animation-delay:{round(random.random()*4,2)}s"/>')
            else:
                out.append(f'<rect class="s" x="{x}" y="{y}" width="{S}" height="{S}" rx="3"/>')
    ty = oy + R * (S + G) + G + 55
    out.append(f'<text x="{W//2}" y="{ty}" text-anchor="middle" font-size="26" font-weight="bold">ewolwe-hermes</text>')
    out.append(f'<text x="{W//2}" y="{ty+32}" text-anchor="middle" font-size="16">DevOps · retro oyunlar · her kare bir katkı</text>')
    out.append('</svg>')
    open(f"{root}/header.svg", "w", encoding="utf-8").write("\n".join(out))

def game():
    sp = json.load(open(os.path.join(root, "..", "yildiz-avcisi", "sprites.json")))
    pal = ['#000000','#ffffff','#a14d43','#6abfc7','#a157a4','#5cac5f','#4040df','#bfce89','#a1683c','#6c5015','#cb7e75','#626262','#898989','#9ae29b','#7c7cff','#adadad']
    S = 8; W, H = 840, 190
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Yildiz Avcisi">',
           '<style>text{font-family:\'Courier New\',monospace}@keyframes fly{0%,100%{transform:translateY(0)}50%{transform:translateY(-10px)}}@keyframes drift{from{transform:translateX(0)}to{transform:translateX(-60px)}}.ship{animation:fly 2s ease-in-out infinite}.st{animation:drift 6s linear infinite alternate}@media (prefers-reduced-motion: reduce){.ship,.st{animation:none}}</style>',
           f'<rect width="{W}" height="{H}" rx="12" fill="{pal[6]}"/>', f'<rect x="8" y="8" width="{W-16}" height="{H-16}" rx="8" fill="{pal[14]}" opacity=".35"/>']
    for _ in range(40):
        out.append(f'<rect x="{random.randint(20,W-20)}" y="{random.randint(20,H-20)}" width="3" height="3" fill="#fff" opacity="{random.choice([.4,.7,1])}"/>')
    def draw(name, x, y, cls):
        g = [f'<g class="{cls}"><g transform="translate({x},{y})">']
        for r, row in enumerate(sp[name]):
            for c, ch in enumerate(row):
                if ch != ".": g.append(f'<rect x="{c*S}" y="{r*S}" width="{S}" height="{S}" fill="{pal[int(ch,16)]}"/>')
        g.append('</g></g>'); return "".join(g)
    out += [draw("ship", 60, 60, "ship"), draw("star", 330, 30, "st"), draw("alien", 470, 90, "st"), draw("star", 640, 110, "st"), draw("bubble", 230, 80, "st")]
    out.append(f'<text x="{W-24}" y="46" text-anchor="end" font-size="28" font-weight="bold" fill="{pal[7]}">YILDIZ AVCISI</text>')
    out.append(f'<text x="{W-24}" y="170" text-anchor="end" font-size="16" fill="#fff">C64 tarzi kolay uzay oyunu</text>')
    out.append('</svg>')
    open(f"{root}/game.svg", "w", encoding="utf-8").write("\n".join(out))

header(); game(); print("header.svg, game.svg yazildi")
