#!/usr/bin/env python3
"""Skyirs sprite uretici (bagimsiz). Kullanim: python3 tools/make_sprites.py -> data/sprites.json"""
import json, os, math
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = {}

def mirror(half):
    w = len(half[0])
    for r in half: assert len(r) == w, (r, w)
    return [r + r[::-1] for r in half]

# ---------- oyuncu uçakları: sol yarı + merkez sütunu (11 sütun -> 22 genişlik) ----------
P = {}
P['p_spitfire'] = """
..........C
..........7
.........55
.........55
........585
........55E
.....555D5E
...55555D55
.5555555855
55555555855
52655555855
62655555855
55555555855
.55555555D5
..5555555D5
....555558.
.......5585
.........55
.......5555
......55.55
..........5
..........8
""".split()
P['p_p51'] = """
..........C
..........7
.........C7
.........C8
........CCC
........CCE
........CCE
.CC..CCCCCC
CCCCCCCCCCC
C2CCCCCCCCC
CCCCCCCCCCC
CCCCCCCCCCC
.CCCCCCCCCC
..CCCCCCC8C
......CCCC8
.......CCCC
.......CCCC
....CCCCCCC
..CCCCCCCCC
..CCC..CCCC
..........C
..........8
""".split()
P['p_f86'] = """
..........F
..........F
.........FF
.........FF
........FFF
........FEE
.......FFEE
.......FFFF
...FFFFFFFF
..CFFFFFFFF
.CFFFFFFFFF
CCFFFFFFFFF
.CCFFFFFFFC
...CCFFFFFC
.....CFFFFF
......CFFFF
......FFFFF
.....FFFFFF
...FFFFFFFC
..FFFF.FFCB
..........B
..........B
""".split()
P['p_f16'] = """
..........C
..........C
.........CC
.........CC
.........CC
........CCE
........CEE
........CEE
.......CCCC
.......CCCC
......CCCCC
.....CCCCCC
...CCCCCCCC
..CCCCCCCCC
.CCCCCCCCCC
.CCCCBCCCCC
..CC.CCCCCC
......CCBCC
......CCBCC
.....CCCBCC
....CCC.CCB
....CC..CAA
""".split()
P['p_f35'] = """
..........B
..........B
.........BB
.........BC
.........CC
........CBE
........CBE
.......CCBB
......CCCCB
.....CCCCCB
....CCCCCCC
...CCCCCCCC
..BCCCCCCCC
.BBCCCCCCCC
BBCCCCCCCCC
BCCCCBCCCCC
.CCCCBCCCCC
..CCCCCCCCB
...CCCCCCBB
....CCCC.BB
.....BCC..B
......BA.AA
""".split()
P['p_rafale'] = """
..........F
..........F
.........FF
.........FF
.........FE
........FFE
....FFFFFEE
..FFFFFFFFF
.FFFFFFFFFF
...FFFFFFFF
....FFFFFFF
.....FFFFFF
....FFFFFFF
...FFFFFFFF
..FFFFFFCCF
.FFFFFFFCCF
FFFFFFFFCCF
F6FFFFFFCCF
FFFFFFFFFFF
FFFFFFFFBFF
.CCCCCFFBAF
........BAA
""".split()
P['p_typhoon'] = """
..........B
..........C
.........CC
.........CC
........CCE
...CCCCCCCE
.CCCCCCCCEE
CCCCCCCCCCC
..CCCCCCCCC
....CCCCCCC
....CCCCCCC
...CCCCCCCC
..CCCCCCCCC
.CCCCCCCCCB
CCCCCCCCCBC
CCBCCCCCCCC
CCCCCCCCCCC
CCCCCCCCCCC
.CCCCCCCCCC
..CCCCCBBCC
...CCC.BBAC
..........A
""".split()
for k, v in P.items(): S[k] = mirror(v)

# ---------- çizim ilkelleri (tuval) ----------
class C:
    def __init__(s, w, h): s.w, s.h = w, h; s.g = [['.'] * w for _ in range(h)]
    def px(s, x, y, c):
        if 0 <= x < s.w and 0 <= y < s.h: s.g[y][x] = c
    def sym(s, x, y, c): s.px(x, y, c); s.px(s.w - 1 - x, y, c)
    def rect(s, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1): s.px(x, y, c)
    def symrect(s, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1): s.sym(x, y, c)
    def ell(s, cx, cy, rx, ry, c, sym=False):
        for y in range(s.h):
            for x in range(s.w):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                    (s.sym if sym else s.px)(x, y, c)
    def out(s): return [''.join(r) for r in s.g]

def outline(c, col='0'):
    g = [r[:] for r in c.g]
    for y in range(c.h):
        for x in range(c.w):
            if c.g[y][x] == '.':
                for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    nx, ny = x+dx, y+dy
                    if 0 <= nx < c.w and 0 <= ny < c.h and c.g[ny][nx] not in '.':
                        g[y][x] = col; break
    c.g = g

def mirror2(h):
    sub = {'C':'B','B':'2','E':'A','A':'7'}
    return mirror([''.join(sub.get(ch,ch) for ch in r) for r in h])

# ---------- düşman havada (kırmızı/gri) ----------
e = mirror("""
..........B
..........2
.........A2
.........22
........2B2
........22E
.......2222
..222.2222A
.22222222A2
2222222222A
2222222222A
.2222.22222
......22222
.......2222
.........22
........2.2
...........
""".split()[0:0] or """
..........C
..........7
.........A2
.........22
........2B2
........22E
.......2222
...2222222A
.222222222A
2222222222A
2222222222A
.222.2222A2
......222A2
.......222B
.........22
........22.
""".split())
S['e_prop'] = e
S['e_jet'] = mirror2("""
..........B
.........BC
.........CC
.........CC
........CCE
........CBE
.......CCCC
......CCCCC
.....CCCCCC
....BCCCCCB
...BCCCCCCC
..BBCCCCCCC
..BBCCCCCCC
....CCBCCCC
....CCBCCCC
.....CCBCCA
.......CCAA
""".split())
# bomber 32x28
c = C(32, 28)
c.symrect(14, 0, 15, 3, 'C'); c.symrect(13, 4, 15, 22, 'C')
c.symrect(14, 6, 15, 8, 'E')
c.symrect(2, 9, 13, 13, 'C'); c.symrect(0, 10, 3, 12, 'B')
c.symrect(5, 8, 12, 8, 'F')
c.symrect(11, 22, 14, 26, 'C'); c.symrect(4, 21, 12, 24, 'C')
for x in (5, 9, 22, 26): c.rect(x, 7, x, 8, 'B'); c.rect(x, 9, x, 10, 'A')
c.symrect(15, 14, 15, 20, 'B')
c.symrect(6, 9, 6, 13, '2'); c.symrect(3, 11, 3, 11, '2')
outline(c); S['e_bomber'] = c.out()

# ---------- yer düşmanları ----------
c = C(16, 18)
c.symrect(1, 2, 3, 15, 'B'); c.symrect(0, 3, 0, 14, '0')
for y in range(3, 15, 3): c.symrect(1, y, 3, y, '0')
c.symrect(4, 3, 11, 15, '8'); c.symrect(5, 4, 6, 14, '9')
c.rect(5, 6, 10, 12, '9'); c.rect(6, 7, 9, 11, '8'); c.rect(7, 8, 8, 10, 'C')
c.rect(7, 0, 8, 7, 'B'); c.rect(7, 0, 8, 0, '0')
S['g_tank'] = c.out()
c = C(16, 16)
c.ell(7.5, 7.5, 7, 7, 'B'); c.ell(7.5, 7.5, 5.5, 5.5, '9'); c.ell(7.5, 7.5, 3.5, 3.5, '8')
c.rect(5, 2, 5, 8, 'C'); c.rect(10, 2, 10, 8, 'C'); c.rect(5, 1, 5, 1, '7'); c.rect(10, 1, 10, 1, '7')
c.rect(7, 7, 8, 8, '2'); c.rect(3, 13, 12, 13, '9')
S['g_aa'] = c.out()
c = C(16, 16)
c.ell(7.5, 7.5, 7.5, 7.5, 'B'); c.ell(7.5, 7.5, 5.5, 5.5, 'C')
c.ell(7.5, 7.5, 3.5, 3.5, 'B'); c.rect(6, 6, 9, 9, '2'); c.rect(7, 0, 8, 6, '0'); c.rect(7, 1, 8, 5, 'B')
c.rect(1, 1, 1, 1, 'F'); c.rect(14, 14, 14, 14, '0')
S['g_turret'] = c.out()

# ---------- patronlar ----------
# boss1: 48x44 ağır bombardıman gemisi (gri/kırmızı)
c = C(48, 44)
c.ell(23.5, 22, 7.5, 21, 'C', True)
c.symrect(0, 14, 23, 24, 'B'); c.symrect(2, 15, 23, 22, 'C'); c.symrect(0, 17, 5, 21, '2')
c.symrect(6, 12, 20, 14, 'F'); c.symrect(9, 25, 20, 30, 'B')
c.symrect(14, 3, 23, 8, 'C'); c.symrect(14, 28, 23, 40, 'B')
c.ell(23.5, 22, 5.5, 13, 'B', True); c.ell(23.5, 20, 3.5, 9, '2', True); c.ell(23.5, 18, 2, 4, 'A', True)
c.symrect(21, 4, 23, 7, 'F')
for x in (4, 10, 16): c.symrect(x, 22, x+1, 26, '9'); c.symrect(x, 27, x+1, 28, 'A')
c.symrect(16, 38, 19, 43, '2'); c.symrect(17, 41, 18, 43, '7')
c.symrect(2, 24, 2, 25, '7')
outline(c); S['boss1'] = c.out()
# boss2: 52x48 zırhlı kale-helikopter benzeri, mor/koyu
c = C(52, 48)
c.symrect(21, 2, 25, 44, 'B'); c.symrect(15, 8, 25, 38, '4'); c.symrect(11, 14, 25, 34, 'B')
c.symrect(3, 18, 25, 28, '4'); c.symrect(0, 20, 10, 25, 'B'); c.symrect(0, 22, 4, 24, 'C')
c.symrect(5, 12, 12, 16, 'B'); c.symrect(5, 30, 12, 35, 'B')
c.symrect(17, 36, 25, 46, 'B'); c.symrect(21, 44, 25, 47, '4')
c.ell(25.5, 22, 7.5, 7.5, 'C', True); c.ell(25.5, 22, 5.5, 5.5, 'F', True); c.ell(25.5, 22, 3, 3, '2', True)
c.symrect(24, 22, 25, 22, 'A')
for x in (3, 8): c.symrect(x, 11, x+1, 12, '7'); c.symrect(x, 36, x+1, 37, '7')
c.symrect(16, 6, 17, 10, 'C'); c.symrect(16, 38, 17, 41, 'C')
c.symrect(22, 0, 25, 6, '6'); 
outline(c); S['boss2'] = c.out()
# boss3: 56x56 dev mekanik uçan kale, kırmızı/siyah/sarı
c = C(56, 56)
c.ell(27.5, 28, 27, 12, 'B', True); c.ell(27.5, 28, 23, 10, 'C', True)
c.symrect(14, 4, 27, 51, 'B'); c.symrect(18, 6, 27, 47, 'C'); c.symrect(22, 2, 27, 8, 'B')
c.symrect(0, 24, 18, 32, '2'); c.symrect(1, 26, 18, 30, 'A'); c.symrect(2, 28, 12, 28, '7')
for x in (2, 8, 14): c.symrect(x, 33, x+2, 40, '0'); c.symrect(x+1, 33, x+1, 40, 'B'); c.symrect(x+1, 41, x+1, 43, '7')
for x in (2, 8, 14): c.symrect(x, 16, x+2, 23, '0'); c.symrect(x+1, 16, x+1, 23, 'B')
c.ell(27.5, 26, 6.5, 9, '0', True); c.ell(27.5, 26, 5, 7.5, '2', True); c.ell(27.5, 25, 3, 4, 'A', True); c.ell(27.5, 24, 1.5, 2, '7', True)
c.symrect(20, 44, 27, 55, 'B'); c.symrect(22, 48, 27, 55, '2'); c.symrect(25, 52, 27, 55, '7')
c.symrect(22, 10, 24, 12, '7'); c.symrect(18, 40, 20, 42, '7')
outline(c); S['boss3'] = c.out()

# ---------- mermiler ----------
S['b_twin'] = ["7.7", "7.7", "A.A"] if False else [".7.", "777", "7A7", "7A7"] if False else ["7", "7", "A"] if False else ["77", "77", "A.".replace('.', 'A')]
S['b_twin'] = ["71", "77", "7A"]
S['b_twin'] = ["77", "77", "AA"]
S['b_spread'] = [".7.", "717", ".7."]
S['b_missile'] = [".F.", ".F.", "FEF", "FEF", ".C.", ".A.", ".7."]
S['b_laser'] = ["3", "E", "1", "1", "1", "1", "E", "3"] 
S['b_laser'] = [".E.", "E1E", "E1E", "E1E", "E1E", "E1E", ".E."]
S['e_shot'] = [".2.", "2A2", ".2."]
S['e_shot'] = [".7.", "7A7", ".7."] if False else [".A.", "A7A", ".A."]
S['e_missile'] = [".C.", "CBC", ".B.", ".2.", ".A.", ".7."]

# ---------- kutular 14x14 ----------
def box(col, glyph):
    c = C(14, 14)
    c.rect(0, 0, 13, 13, '0'); c.rect(1, 1, 12, 12, col); c.rect(2, 2, 11, 11, '1' if False else col)
    c.rect(1, 1, 12, 1, 'F'); c.rect(1, 1, 1, 12, 'F'); c.rect(12, 2, 12, 12, 'B'); c.rect(2, 12, 12, 12, 'B')
    for (x, y) in glyph: c.px(x, y, '1')
    return c.out()
cross = [(x, y) for x in (6, 7) for y in range(3, 11)] + [(x, y) for y in (6, 7) for x in range(3, 11)]
S['pw_health'] = box('2', cross)
# silah: sarı kutu, mermi sembolü
S['pw_weapon'] = box('8', [(6,3),(7,3),(5,4),(6,4),(7,4),(8,4),(5,5),(6,5),(7,5),(8,5),(5,6),(6,6),(7,6),(8,6),(5,7),(6,7),(7,7),(8,7),(4,9),(5,9),(8,9),(9,9),(4,10),(9,10)])
sh = [(x, 3) for x in range(3, 11)] + [(x, y) for y in range(4, 8) for x in (3, 10)] + [(4,8),(9,8),(5,9),(8,9),(6,10),(7,10)] + [(6,y) for y in range(4,9)] + [(7,y) for y in range(4,9)]
S['pw_shield'] = box('6', sh)

# ---------- patlama 24x24, 3 kare ----------
def burst(r, cols, spikes, seed):
    c = C(24, 24); cx = cy = 11.5
    for y in range(24):
        for x in range(24):
            d = math.hypot(x - cx, y - cy); a = math.atan2(y - cy, x - cx)
            wob = 1 + 0.25 * math.sin(a * spikes + seed) + 0.12 * math.sin(a * 5 + seed * 2)
            R = r * wob
            if d <= R:
                t = d / R
                c.px(x, y, cols[min(len(cols) - 1, int(t * len(cols)))])
    return c.out()
S['ex1'] = burst(6, ['1', '7', 'A'], 5, 0.3)
S['ex2'] = burst(10, ['7', '7', 'A', '2'], 6, 1.1)
S['ex3'] = burst(11.5, ['.', '.', 'B', 'B', '9'], 7, 2.0)
# ex3: dağılan duman/kıvılcım halkası
c = C(24, 24)
for i in range(16):
    a = i * math.pi / 8 + 0.2; r = 8 + (i % 3) * 2
    x, y = int(round(11.5 + r * math.cos(a))), int(round(11.5 + r * math.sin(a)))
    c.px(x, y, ['A', '7', 'B'][i % 3]); c.px(x + 1, y, ['2', 'A', '9'][i % 3])
c.ell(11.5, 11.5, 5, 5, 'B'); c.ell(11.5, 11.5, 3, 3, '9'); c.px(11, 11, 'A')
S['ex3'] = c.out()

# ---------- karolar 16x16 (mod 16 dikişsiz) ----------
def tile(base, spots):
    c = C(16, 16); c.rect(0, 0, 15, 15, base)
    for x, y, col, shp in spots:
        for dx, dy in shp: c.px((x + dx) % 16, (y + dy) % 16, col)
    return c.out()
blade = [(0,0),(0,-1)]
S['tile_grass'] = tile('5', [(1,2,'D',blade),(5,6,'D',blade),(10,1,'D',blade),(13,9,'D',blade),(3,12,'D',blade),(8,10,'D',blade),
                             (2,8,'9',[(0,0)]),(12,4,'9',[(0,0)]),(7,14,'9',[(0,0)]),(15,13,'D',blade),(6,3,'9',[(0,0)]),(11,12,'9',[(0,0)])])
S['tile_sand'] = tile('7', [(2,3,'8',[(0,0)]),(9,1,'8',[(0,0)]),(13,6,'8',[(0,0),(1,0)]),(5,9,'8',[(0,0),(1,0)]),(1,13,'8',[(0,0)]),(11,12,'8',[(0,0)]),
                            (6,5,'F',[(0,0)]),(14,14,'F',[(0,0)]),(3,7,'F',[(0,0)]),(10,9,'F',[(0,0)])])
S['tile_sea'] = tile('6', [(1,2,'E',[(0,0),(1,0),(2,0)]),(9,2,'3',[(0,0),(1,0)]),(5,7,'E',[(0,0),(1,0),(2,0)]),(13,8,'3',[(0,0),(1,0)]),
                           (2,12,'3',[(0,0),(1,0),(2,0)]),(10,13,'E',[(0,0),(1,0)]),(7,4,'B' if False else '3',[(0,0)])])
S['tile_snow'] = tile('1', [(2,2,'F',[(0,0),(1,0)]),(9,4,'F',[(0,0),(1,0),(0,1)]),(5,8,'E',[(0,0)]),(13,10,'F',[(0,0),(1,0)]),
                            (1,12,'E',[(0,0),(1,0)]),(8,13,'F',[(0,0),(0,1)]),(12,1,'E',[(0,0)]),(15,6,'F',[(0,0)])])

REQ = "p_spitfire p_p51 p_f86 p_f16 p_f35 p_rafale p_typhoon e_prop e_jet e_bomber g_tank g_aa g_turret boss1 boss2 boss3 b_twin b_spread b_missile b_laser e_shot e_missile pw_weapon pw_health pw_shield ex1 ex2 ex3 tile_grass tile_sand tile_sea tile_snow".split()
for k in REQ:
    assert k in S, k
    w = len(S[k][0]); assert all(len(r) == w for r in S[k]), k
    assert all(ch in '.0123456789ABCDEF' for r in S[k] for ch in r), k
out = {k: S[k] for k in REQ}
os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
with open(os.path.join(ROOT, 'data', 'sprites.json'), 'w') as f:
    json.dump(out, f, indent=0)
for k in REQ: print(k, len(S[k][0]), 'x', len(S[k]))
