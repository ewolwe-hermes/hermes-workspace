#!/usr/bin/env python3
"""Oyun sprite'larindan README gorselleri (SVG) uretir. Bagimlilik yok.
Not: bunlar oyun ici ekran goruntusu degil, oyundaki sprite'lardan cizilmis tanitim gorselleridir.

Kullanim: python3 tools/gen_assets.py

Guvenceler (uretim sirasinda assert ile kontrol edilir, ihlalde script hata verir):
  * her sprite / metin / cubuk viewBox icinde kalir (kenar boslugu >= MARGIN),
  * metin genislikleri ~0.62*font-size*karakter (+letter-spacing) ile hesaplanir,
  * ogeler birbiriyle ve panel sinirlariyla cakismaz,
  * yazilan her SVG xml.dom.minidom ile ayristirilir.
Animasyonlar yalnizca prefers-reduced-motion: no-preference iken calisir.
"""
import json, os, re, random, html
from xml.dom import minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKY = f"{ROOT}/skyirs"
tpl = open(f"{SKY}/index.template.html", encoding="utf-8").read()
_m = re.search(r"const PAL = \[(.*?)\];", tpl, re.S)
assert _m, "PAL bulunamadi"
PAL = re.findall(r"'(#[0-9a-fA-F]{6})'", _m.group(1))
assert len(PAL) == 16, len(PAL)
SP = json.load(open(f"{SKY}/data/sprites.json"))
AIRCRAFT = {a["id"]: a for a in json.load(open(f"{SKY}/data/aircraft.json"))}
LEVELS = json.load(open(f"{SKY}/data/levels.json"))
FONT = "font-family=\"'Courier New',Courier,monospace\""
FONT_ATTR = "'Courier New',Courier,monospace"

# renkler (C64 paletinden)
YEL, AQUA, WHITE, GREEN, RED = PAL[7], PAL[3], "#ffffff", PAL[13], PAL[10]
CHAR_W = 0.62   # monospace karakter genisligi / font-size (0.6 + guvenlik payi)
MARGIN = 8      # viewBox kenarindan en az bosluk
SWAY = 4        # sallanma animasyonu icin ek pay (px)
W_ALL = 1280


# ---------------------------------------------------------------- sprite
def _rects(rows):
    """Satirlari renge gore dikdortgenlere birlestirir: {renk: [(x,y,w,h)]}."""
    out, open_ = {}, {}   # open_[(ch,x,w)] = baslangic satiri
    for r in range(len(rows) + 1):
        runs = set()
        if r < len(rows):
            row, c = rows[r], 0
            while c < len(row):
                if row[c] == ".":
                    c += 1
                    continue
                e = c
                while e < len(row) and row[e] == row[c]:
                    e += 1
                runs.add((row[c], c, e - c))
                c = e
        for k in [k for k in open_ if k not in runs]:
            ch, x, w = k
            y0 = open_.pop(k)
            out.setdefault(ch, []).append((x, y0, w, r - y0))
        for k in runs:
            open_.setdefault(k, r)
    return out


def sprite_paths(name):
    """Sprite'i renk basina tek <path> olarak dondurur (birim piksel koordinatlari)."""
    parts = []
    for ch, rs in sorted(_rects(SP[name]).items(), key=lambda kv: int(kv[0], 16)):
        d = "".join(f"M{x} {y}h{w}v{h}h-{w}z" for x, y, w, h in sorted(rs, key=lambda t: (t[1], t[0])))
        parts.append(f'<path fill="{PAL[int(ch, 16)]}" d="{d}"/>')
    return "".join(parts)


def size(name, s):
    return len(SP[name][0]) * s, len(SP[name]) * s


def sprite(name, x, y, s, extra=""):
    """(Eski API, korunur) tek bir sprite grubu."""
    return f'<g transform="translate({x},{y}) scale({s})" shape-rendering="crispEdges" {extra}>{sprite_paths(name)}</g>'


# ---------------------------------------------------------------- tuval
CSS = (
    "<style>"
    ".tw0{opacity:.55}.tw1,.tw2,.tw3{opacity:.6}"
    "@media (prefers-reduced-motion:no-preference){"
    ".tw1{animation:tw 3.2s ease-in-out infinite alternate}"
    ".tw2{animation:tw 4.6s ease-in-out -1.6s infinite alternate}"
    ".tw3{animation:tw 5.8s ease-in-out -3.1s infinite alternate}"
    ".sw1{animation:sw 3.6s ease-in-out infinite alternate}"
    ".sw2{animation:sw 4.4s ease-in-out -2.2s infinite alternate}"
    ".sc{animation:sc 4s linear infinite}}"
    "@keyframes tw{from{opacity:.2}to{opacity:.9}}"
    "@keyframes sw{from{transform:translate(-2px,-3px)}to{transform:translate(2px,3px)}}"
    "@keyframes sc{from{transform:translateY(0)}to{transform:translateY(32px)}}"
    "</style>"
)


class Canvas:
    def __init__(self, name, w, h, label, seed):
        self.name, self.w, self.h, self.label, self.seed = name, w, h, label, seed
        self.defs, self.body = [], []
        self.items = []    # (tur, aciklama, x0, y0, x1, y1)
        self.panels = []   # (x0, y0, x1, y1)

    # -- kayit / kontrol
    def _reg(self, kind, desc, x0, y0, x1, y1, pad=0):
        self.items.append((kind, desc, x0 - pad, y0 - pad, x1 + pad, y1 + pad))

    def text(self, x, y, t, fs, fill=WHITE, anchor="middle", weight="bold", ls=0, stroke=None, sw=0):
        n = len(t)
        w = n * (CHAR_W * fs + ls)
        # letter-spacing son harften sonra da bosluk birakir: ortalamada ls/2 telafi
        xx = x + (ls / 2 if anchor == "middle" else 0)
        x0 = x - w / 2 if anchor == "middle" else x
        self._reg("text", t, x0, y - 0.78 * fs, x0 + w, y + 0.22 * fs, pad=sw / 2)
        extra = f' letter-spacing="{ls}"' if ls else ""
        if stroke:
            extra += f' stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" paint-order="stroke"'
        wt = "" if weight == "normal" else f' font-weight="{weight}"'
        self.body.append(f'<text x="{xx:g}" y="{y:g}" text-anchor="{anchor}" font-size="{fs}"{wt} fill="{fill}"{extra}>'
                         f'{html.escape(t, quote=False)}</text>')

    def sprite(self, name, x, y, s, sway=0):
        w, h = size(name, s)
        self._reg("sprite", name, x, y, x + w, y + h, pad=SWAY if sway else 0)
        g = f'<g transform="translate({x:g},{y:g}) scale({s})" shape-rendering="crispEdges">{sprite_paths(name)}</g>'
        self.body.append(f'<g class="sw{sway}">{g}</g>' if sway else g)

    def panel(self, x, y, w, h):
        self.panels.append((x, y, x + w, y + h))
        self._reg("panel", "panel", x, y, x + w, y + h)
        self.items.pop()   # paneller cakisma kontrolune girmez
        self.body.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="10" fill="#fff" fill-opacity=".06" stroke="#9db0ff" stroke-opacity=".28"/>')

    def bar(self, x, y, w, h, frac, color):
        self._reg("bar", "bar", x, y, x + w, y + h)
        self.body.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{h/2:g}" fill="#fff" fill-opacity=".16"/>'
                         f'<rect x="{x:g}" y="{y:g}" width="{w*frac:.1f}" height="{h:g}" rx="{h/2:g}" fill="{color}"/>')

    def raw(self, svg_, desc, x0, y0, x1, y1):
        self._reg("raw", desc, x0, y0, x1, y1)
        self.body.append(svg_)

    def header(self, title, sub, color=YEL, y=52):
        self.text(self.w / 2, y, title, 30, color, ls=3)
        self.text(self.w / 2, y + 26, sub, 13, AQUA, weight="normal")

    # -- dogrulama
    def check(self):
        W, H, nm = self.w, self.h, self.name
        for kind, d, x0, y0, x1, y1 in self.items:
            assert x0 >= MARGIN and y0 >= MARGIN and x1 <= W - MARGIN and y1 <= H - MARGIN, \
                f"{nm}: {kind} '{d}' viewBox disina tasiyor ({x0:.0f},{y0:.0f},{x1:.0f},{y1:.0f}) / {W}x{H}"
        it = self.items
        for i in range(len(it)):
            for j in range(i + 1, len(it)):
                a, b = it[i], it[j]
                if a[2] < b[4] and b[2] < a[4] and a[3] < b[5] and b[3] < a[5]:
                    raise AssertionError(f"{nm}: '{a[1]}' ile '{b[1]}' ust uste biniyor")
        for px0, py0, px1, py1 in self.panels:
            for kind, d, x0, y0, x1, y1 in it:
                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                if px0 < cx < px1 and py0 < cy < py1:
                    assert x0 >= px0 + 6 and x1 <= px1 - 6 and y0 >= py0 + 6 and y1 <= py1 - 6, \
                        f"{nm}: {kind} '{d}' panelden tasiyor"

    def stars(self, n):
        rnd = random.Random(self.seed)
        groups = [[], [], [], []]
        tries = 0
        while sum(map(len, groups)) < n and tries < n * 40:
            tries += 1
            s = rnd.choice([2, 2, 3])
            x, y = rnd.randint(MARGIN, self.w - MARGIN - s), rnd.randint(MARGIN, self.h - MARGIN - s)
            if any(x < i[4] + 6 and x + s > i[2] - 6 and y < i[5] + 6 and y + s > i[3] - 6 for i in self.items):
                continue
            groups[len(groups) and sum(map(len, groups)) % 4].append((x, y, s))
        out = []
        for k, g in enumerate(groups):
            if g:
                d = "".join(f"M{x} {y}h{s}v{s}h-{s}z" for x, y, s in g)
                out.append(f'<path class="tw{k}" fill="#fff" d="{d}"/>')
        return "".join(out)

    def render(self, nstars=60):
        self.check()
        W, H = self.w, self.h
        bg = (f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="url(#sky)" stroke="#5a6bd0" stroke-opacity=".55"/>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(self.label)}" font-family="{FONT_ATTR}">'
                f'<title>{html.escape(self.label)}</title>{CSS}'
                f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#05061a"/><stop offset=".6" stop-color="#101a4a"/><stop offset="1" stop-color="#26357d"/></linearGradient>{"".join(self.defs)}</defs>'
                f'{bg}{self.stars(nstars)}{"".join(self.body)}</svg>')


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    minidom.parseString(content.encode("utf-8"))   # gecerli XML degilse hata verir
    open(path, "w", encoding="utf-8").write(content)
    print("yazildi", os.path.relpath(path, ROOT), len(content.encode("utf-8")), "bayt (XML ok)")


def columns(n, total_w, pw, gap):
    """n panelin x baslangiclari (ortalanmis)."""
    span = n * pw + (n - 1) * gap
    x0 = (total_w - span) / 2
    return [x0 + i * (pw + gap) for i in range(n)]


# ---------------------------------------------------------------- Skyirs banner
def skyirs_banner():
    W, H = W_ALL, 392
    c = Canvas("banner", W, H, "Skyirs - vertical shoot'em up", 3)
    c.text(W / 2, 136, "SKYIRS", 112, YEL, ls=12, stroke=PAL[2], sw=10)
    c.text(W / 2, 190, "VERTICAL SHOOT'EM UP / 7 AIRCRAFT / 6 LEVELS / GAMEPAD READY", 22, AQUA, weight="normal")
    ids = ["p_spitfire", "p_p51", "p_f86", "p_f16", "p_f35", "p_rafale", "p_typhoon"]
    s, sw_ = 5, 110
    gap = (W - 2 * 60 - len(ids) * sw_) / (len(ids) - 1)
    for i, n in enumerate(ids):
        c.sprite(n, round(60 + i * (sw_ + gap)), 236 + (i % 2) * 16, s, sway=1 + i % 2)
    return c.render(80)


# ---------------------------------------------------------------- Ucak kadrosu
def aircraft_sheet():
    ids = ["spitfire", "p51", "f86", "f16", "f35", "rafale", "typhoon"]
    W, H = W_ALL, 392
    pw, gap, py, ph = 164, 12, 104, 262
    c = Canvas("aircraft", W, H, "Skyirs aircraft roster", 5)
    c.header("AIRCRAFT", "7 playable planes: 3 vintage, 4 modern")
    max_hp = max(a["hp"] for a in AIRCRAFT.values())
    for i, (k, px) in enumerate(zip(ids, columns(7, W, pw, gap))):
        a = AIRCRAFT[k]
        cx = px + pw / 2
        c.panel(px, py, pw, ph)
        c.sprite("p_" + k, round(cx - 55), py + 16, 5, sway=1 + i % 2)
        name = a["name"].upper().replace("FIGHTING FALCON", "FALCON").replace("EUROFIGHTER ", "EF ")
        c.text(cx, py + 154, name, 13, WHITE)
        c.text(cx, py + 174, f'{a["year"]} {"VINTAGE" if a["era"] == "eski" else "MODERN"}', 12, AQUA, weight="normal")
        c.text(px + 14, py + 200, "SPD", 12, WHITE, anchor="start", weight="normal")
        c.bar(px + 52, py + 192, 98, 8, a["speed"] / 5, YEL)
        c.text(px + 14, py + 222, "HP", 12, WHITE, anchor="start", weight="normal")
        c.bar(px + 52, py + 214, 98, 8, a["hp"] / max_hp, RED)
        c.text(cx, py + 248, a["weapon"].upper(), 13, GREEN)
    return c.render(60)


# ---------------------------------------------------------------- Dusmanlar
def enemy_sheet():
    W, H = W_ALL, 358
    pw, gap, py, ph = 192, 12, 104, 228
    c = Canvas("enemies", W, H, "Skyirs enemies", 9)
    c.header("ENEMIES", "3 air units and 3 ground units", color=RED)
    items = [("e_prop", "PROP FIGHTER"), ("e_jet", "JET FIGHTER"), ("e_bomber", "HEAVY BOMBER"),
             ("g_tank", "TANK"), ("g_aa", "AA GUN"), ("g_turret", "TURRET")]
    for i, ((n, label), px) in enumerate(zip(items, columns(6, W, pw, gap))):
        w_, h_ = size(n, 5)
        cx = px + pw / 2
        air = n.startswith("e_")
        c.panel(px, py, pw, ph)
        c.sprite(n, round(cx - w_ / 2), py + 16 + (140 - h_) // 2, 5, sway=(1 + i % 2) if air else 0)
        c.text(cx, py + 188, label, 14, WHITE)
        c.text(cx, py + 210, "AIR" if air else "GROUND", 12, AQUA if air else GREEN, weight="normal")
    return c.render(60)


def boss_sheet():
    W, H = W_ALL, 438
    gap, py, ph = 16, 104, 312
    pw = (W - 2 * 30 - 2 * gap) // 3
    c = Canvas("bosses", W, H, "Skyirs bosses", 11)
    c.header("BOSSES", "one per level pair, tougher every time", color=RED)
    names = {"boss1": "IRON EAGLE", "boss2": "STEEL TIGER", "boss3": "STORM FORTRESS"}
    for i, (n, label) in enumerate(names.items()):
        px = 30 + i * (pw + gap)
        cx = px + pw / 2
        w_, h_ = size(n, 4)
        lv = ", ".join(str(j + 1) for j, l in enumerate(LEVELS) if l["boss"] == n)
        c.panel(px, py, pw, ph)
        c.sprite(n, round(cx - w_ / 2), py + 16 + (224 - h_) // 2, 4, sway=1 + i % 2)
        c.text(cx, py + 272, label, 18, YEL)
        c.text(cx, py + 294, f"LEVELS {lv}", 13, AQUA, weight="normal")
    return c.render(60)


# ---------------------------------------------------------------- Bolumler
LEVEL_EN = {"l1": "GREEN VALLEY", "l2": "RED DESERT", "l3": "BLUE STRAIT",
            "l4": "GLACIER PASS", "l5": "STORMY PLAINS", "l6": "LAST FORTRESS"}
BOSS_EN = {"boss1": "IRON EAGLE", "boss2": "STEEL TIGER", "boss3": "STORM FORTRESS"}


def levels_sheet():
    W, H = W_ALL, 372
    pw, gap, py, ph = 192, 12, 104, 244
    c = Canvas("levels", W, H, "Skyirs levels", 15)
    c.header("6 LEVELS", "tiles scroll, enemies get tougher")
    # her karo bir kez <pattern> olarak tanimlanir, onizlemelerde <use> yerine dolgu olarak tekrar eder
    for t in sorted({l["tile"] for l in LEVELS}):
        c.defs.append(f'<pattern id="{t}" width="32" height="32" patternUnits="userSpaceOnUse">'
                      f'<g transform="scale(2)" shape-rendering="crispEdges">{sprite_paths(t)}</g></pattern>')
    cols = ["#00cc55", "#00cc55", "#eeee77", "#eeee77", "#cc4444", "#ff3333"]
    for i, (l, px) in enumerate(zip(LEVELS, columns(6, W, pw, gap))):
        cx = px + pw / 2
        c.panel(px, py, pw, ph)
        vx, vy = round(cx - 48), py + 16
        c.raw(f'<svg x="{vx}" y="{vy}" width="96" height="128" overflow="hidden"><g class="sc"><rect y="-32" width="96" height="160" fill="url(#{l["tile"]})"/></g></svg>'
              f'<rect x="{vx-.5}" y="{vy-.5}" width="97" height="129" fill="none" stroke="#fff" stroke-opacity=".3"/>',
              "preview " + l["id"], vx - 1, vy - 1, vx + 97, vy + 129)
        c.text(cx, py + 172, f'{i+1}. {LEVEL_EN[l["id"]]}', 13, WHITE)
        c.text(cx, py + 192, f'HP x{l["hpScale"]} FIRE x{l["fireScale"]}', 12, AQUA, weight="normal")
        c.text(cx, py + 210, "BOSS " + BOSS_EN[l["boss"]], 12, YEL, weight="normal")
        c.bar(cx - 50, py + 222, 100, 8, (i + 1) / 6, cols[i])
    return c.render(0)


# ---------------------------------------------------------------- Silahlar / kutular
def weapons_sheet():
    W, H = W_ALL, 328
    py, ph = 104, 204
    lw, rw, gap = 700, 504, 16
    lx = (W - lw - rw - gap) / 2
    rx = lx + lw + gap
    c = Canvas("weapons", W, H, "Skyirs weapons and pickups", 13)
    c.header("WEAPONS & PICKUPS", "4 weapons, 3 levels each, upgraded by pickups")
    c.panel(lx, py, lw, ph)
    c.panel(rx, py, rw, ph)
    c.text(lx + 16, py + 28, "WEAPONS", 12, AQUA, anchor="start", ls=2)
    c.text(rx + 16, py + 28, "PICKUPS", 12, AQUA, anchor="start", ls=2)
    ws = [("b_twin", "TWIN", "reliable, narrow"), ("b_spread", "SPREAD", "wide cone, low dmg"),
          ("b_missile", "MISSILE", "slow, heavy hits"), ("b_laser", "LASER", "rapid, fast shots")]
    cw = lw / 4
    for i, (n, t, d) in enumerate(ws):
        cx = lx + cw * i + cw / 2
        w_, h_ = size(n, 8)
        c.sprite(n, round(cx - w_ / 2), py + 44 + (70 - h_) // 2 + 0, 8)
        c.text(cx, py + 144, t, 14, WHITE)
        c.text(cx, py + 166, d, 12, AQUA, weight="normal")
        c.text(cx, py + 186, "LV 1-3", 12, GREEN, weight="normal")
    ps = [("pw_weapon", "WEAPON UP", "+1 level"), ("pw_health", "REPAIR", "repairs 35% HP"), ("pw_shield", "SHIELD", "absorbs 1 hit")]
    cw = rw / 3
    for i, (n, t, d) in enumerate(ps):
        cx = rx + cw * i + cw / 2
        c.sprite(n, round(cx - 35), py + 44, 5)
        c.text(cx, py + 144, t, 14, WHITE)
        c.text(cx, py + 166, d, 12, AQUA, weight="normal")
    return c.render(50)


# ================================================================ ESKI API (geriye uyumluluk)
# Asagidakiler onceki surumden korundu; baska araclar iceri aktarabilir. skyirs/docs bunlari kullanmaz.
def stars(w, h, n, seed):
    rnd = random.Random(seed)
    return "".join(
        f'<rect x="{rnd.randint(0,w)}" y="{rnd.randint(0,h)}" width="{s}" height="{s}" fill="#fff" opacity="{o}"/>'
        for s, o in ((rnd.choice([2, 2, 3]), rnd.choice([.3, .5, .8])) for _ in range(n))
    )


def svg(w, h, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(label)}">'
            f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#05061a"/><stop offset=".6" stop-color="#101a4a"/><stop offset="1" stop-color="#26357d"/></linearGradient></defs>'
            f'<rect width="{w}" height="{h}" rx="14" fill="url(#sky)"/>{body}</svg>')


def text(x, y, t, size_, fill="#fff", anchor="middle", weight="bold", extra=""):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size_}" font-weight="{weight}" fill="{fill}" {FONT} {extra}>{html.escape(t, quote=False)}</text>'


def repo_banner():
    W, H = 1280, 300
    b = [stars(W, H, 80, 21), text(W // 2, 120, "GAME LAB", 96, "#eeee77", extra='letter-spacing="10" stroke="#880000" stroke-width="8" paint-order="stroke"'),
         text(W // 2, 168, "small indie games  -  hand-drawn pixel art  -  built for gamepad & Xbox", 22, "#aaffee")]
    row = [("p_f16", 4), ("p_spitfire", 4), ("e_jet", 4), ("boss1", 2), ("e_jet", 4), ("p_f35", 4), ("p_p51", 4)]
    total = sum(size(n, s)[0] for n, s in row) + 40 * (len(row) - 1)
    x = (W - total) // 2
    for n, s in row:
        w_, h_ = size(n, s)
        b.append(sprite(n, x, 235 - h_ // 2 - 10 if h_ > 80 else 205, s))
        x += w_ + 40
    return svg(W, H, "".join(b), "Game Lab")


def card(path_name, title, sub, sprites_list, bg=("#101a4a", "#26357d")):
    W, H = 560, 240
    b = [f'<rect x="0" y="0" width="{W}" height="{H}" rx="14" fill="{bg[0]}"/>', stars(W, H, 30, sum(map(ord, title))),
         text(W // 2, 56, title, 36, "#eeee77"), text(W // 2, 86, sub, 15, "#aaffee", weight="normal")]
    total = sum(size(n, s)[0] for n, s in sprites_list) + 30 * (len(sprites_list) - 1)
    x = (W - total) // 2
    for n, s in sprites_list:
        w_, h_ = size(n, s)
        b.append(sprite(n, x, 120 + (90 - h_) // 2, s))
        x += w_ + 30
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(title)}">{"".join(b)}</svg>'


if __name__ == "__main__":
    write(f"{SKY}/docs/banner.svg", skyirs_banner())
    write(f"{SKY}/docs/aircraft.svg", aircraft_sheet())
    write(f"{SKY}/docs/enemies.svg", enemy_sheet())
    write(f"{SKY}/docs/bosses.svg", boss_sheet())
    write(f"{SKY}/docs/levels.svg", levels_sheet())
    write(f"{SKY}/docs/weapons.svg", weapons_sheet())
