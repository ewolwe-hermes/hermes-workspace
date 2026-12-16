#!/usr/bin/env python3
"""sprites.json -> sprites_v2.json (daha canli): kontur, isik-golge, parlayan mermiler, motor alevi,
zengin arka plan karolari ve susler. Eski dosyaya dokunmaz. Bagimliliksiz.
Kullanim: python3 tools/enhance_sprites.py   (onizleme: data/preview-v2.png)"""
import json, os, random, zlib, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAL = ['#000000','#ffffff','#880000','#aaffee','#cc44cc','#00cc55','#0000aa','#eeee77',
       '#dd8855','#664400','#ff7777','#333333','#777777','#aaff66','#0088ff','#bbbbbb']
HEX = '0123456789ABCDEF'
LIGHT = {'C': 'F', 'B': 'C', 'F': '1', '5': 'D', '2': 'A', '6': 'E', '8': '7', '9': '8', 'E': '3', '7': '1', '4': 'A', 'D': '1', 'A': '1'}
DARK = {'F': 'C', 'C': 'B', '1': 'F', 'D': '5', 'A': '2', 'E': '6', '7': '8', '8': '9', '3': 'E', 'B': '0', '5': '6', '4': '6'}


def grid(rows):
    return [list(r) for r in rows]


def opaque(g, x, y):
    return 0 <= y < len(g) and 0 <= x < len(g[0]) and g[y][x] != '.'


def pad(g, n=1):
    w = len(g[0])
    e = ['.'] * (w + 2 * n)
    return [list(e) for _ in range(n)] + [['.'] * n + r + ['.'] * n for r in g] + [list(e) for _ in range(n)]


def shade_outline(rows, outline='0'):
    """isik sol-ustten: ust/sol kenar parlak, alt/sag kenar koyu, disarida 1px kontur."""
    g = pad(grid(rows))
    src = [r[:] for r in g]
    for y in range(len(g)):
        for x in range(len(g[0])):
            c = src[y][x]
            if c == '.':
                if any(opaque(src, x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    g[y][x] = outline
                continue
            if c in '0':
                continue
            up = not opaque(src, x, y - 1) or src[y - 1][x] == '.'
            lf = not opaque(src, x - 1, y)
            dn = not opaque(src, x, y + 1)
            rt = not opaque(src, x + 1, y)
            if (up or lf) and not (dn or rt):
                g[y][x] = LIGHT.get(c, c)
            elif (dn or rt) and not (up or lf):
                g[y][x] = DARK.get(c, c)
    # kokpit parlamasi
    for y in range(len(g)):
        for x in range(len(g[0])):
            if src[y][x] in 'E3' and not opaque(src, x - 1, y - 1) is False:
                pass
    return [''.join(r) for r in g]


def glow(rows, ring):
    g = pad(grid(rows))
    src = [r[:] for r in g]
    for y in range(len(g)):
        for x in range(len(g[0])):
            if src[y][x] == '.' and any(opaque(src, x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                g[y][x] = ring
    return [''.join(r) for r in g]


def flame(frame):
    a = ['..7..', '.787.', '.8A8.', '..A..'] if frame == 0 else ['.....', '..7..', '.7A7.', '..A..']
    return a


def make_tile(base, dots, seed, extra=None):
    rnd = random.Random(seed)
    t = [[base] * 16 for _ in range(16)]
    for c, n in dots:
        for _ in range(n):
            t[rnd.randrange(16)][rnd.randrange(16)] = c
    if extra:
        extra(t, rnd)
    # dikissiz: kenarlari tekrar karistirma yok (mod 16 deseni)
    return [''.join(r) for r in t]


def grass_extra(t, rnd):
    for _ in range(1):
        x, y = rnd.randrange(1, 14), rnd.randrange(1, 14)
        t[y][x] = 'D'; t[y][x + 1] = 'D'


def sea_extra(t, rnd):
    for y in (3, 11):
        x = rnd.randrange(0, 10)
        for i in range(4):
            t[y][(x + i) % 16] = '3' if i in (1, 2) else '1'


def snow_extra(t, rnd):
    for _ in range(1):
        x, y = rnd.randrange(16), rnd.randrange(16)
        t[y][x] = '3'


def sand_extra(t, rnd):
    for y in (5,):
        x = rnd.randrange(0, 8)
        for i in range(7):
            t[y + (i % 2)][x + i] = 'F'


def deco():
    cloud = ['....1111......', '..11111111.1..', '.1111111111111', '1111111111111F', '.FFFFFFFFFFFF.', '..FFFFFFFF....']
    tree = ['...5D...', '..5DD5..', '.5DD5D5.', '5D5DD5D5', '.5D5D5..', '...9....', '...9....']
    pine = ['...1...', '..131..', '.13311.', '..131..', '.133311', '1333311', '...9...']
    rock = ['.CCC..', 'CFCCC.', 'CCCCCB', '.BBBB.']
    palm = ['.5D.D5.', '5D5D5D5', '..595..', '...9...', '...9...', '...9...']
    wave = ['.11..11.', '1..11..1']
    crater = ['..BBB..', '.B000B.', 'B00B00B', '.B000B.', '..BBB..']
    return {'bg_cloud': cloud, 'bg_tree': tree, 'bg_pine': pine, 'bg_rock': rock, 'bg_palm': palm, 'bg_wave': wave, 'bg_crater': crater}


def main():
    src = json.load(open(f'{ROOT}/data/sprites.json'))
    out = {}
    for k, v in src.items():
        if k.startswith('tile_'):
            continue
        if k.startswith('b_') or k.startswith('e_shot') or k.startswith('e_missile'):
            ring = {'b_twin': '7', 'b_spread': '3', 'b_missile': 'A', 'b_laser': '3', 'e_shot': 'A', 'e_missile': '8'}.get(k, '7')
            out[k] = glow(v, ring)
        elif k.startswith('ex') or k.startswith('pw_'):
            out[k] = shade_outline(v) if k.startswith('pw_') else v
        else:
            out[k] = shade_outline(v)
    out['flame_0'] = flame(0)
    out['flame_1'] = flame(1)
    out['tile_grass'] = make_tile('5', [('D', 5)], 1, grass_extra)
    out['tile_sand'] = make_tile('7', [('F', 4)], 2, sand_extra)
    out['tile_sea'] = make_tile('E', [('3', 3), ('6', 3)], 3, sea_extra)
    out['tile_snow'] = make_tile('1', [('F', 4), ('3', 1)], 4, snow_extra)
    out.update(deco())
    for k, v in out.items():
        assert len({len(r) for r in v}) == 1, k
    json.dump(out, open(f'{ROOT}/data/sprites_v2.json', 'w'), indent=0)
    print('sprites_v2.json:', len(out), 'sprite')
    preview(out)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def preview(S, path=None):
    path = path or f'{ROOT}/data/preview-v2.png'
    SC = 3
    W, H = 320, 240
    buf = [[(0, 0, 0)] * W for _ in range(H)]
    rnd = random.Random(7)

    def put(name, x, y, alpha=None):
        for r, row in enumerate(S[name]):
            for c, ch in enumerate(row):
                if ch != '.' and 0 <= y + r < H and 0 <= x + c < W:
                    buf[y + r][x + c] = rgb(PAL[HEX.index(ch)])

    # arka plan: 4 bolge (sol-sag 80px)
    zones = [('tile_grass', ['bg_tree', 'bg_rock']), ('tile_sand', ['bg_crater', 'bg_palm']), ('tile_sea', ['bg_wave', 'bg_wave']), ('tile_snow', ['bg_pine', 'bg_rock'])]
    for zi, (t, dec) in enumerate(zones):
        for ty in range(0, H, 16):
            for tx in range(zi * 80, zi * 80 + 80, 16):
                put(t, tx, ty)
        for i in range(5):
            put(dec[i % 2], zi * 80 + rnd.randrange(4, 66), rnd.randrange(8, H - 14))
        # golge bulut
        for i in range(2):
            cx, cy = zi * 80 + rnd.randrange(0, 60), rnd.randrange(0, H - 10)
            for r, row in enumerate(S['bg_cloud']):
                for c, ch in enumerate(row):
                    if ch != '.':
                        x, y = cx + c + 6, cy + r + 8
                        if 0 <= x < W and 0 <= y < H:
                            o = buf[y][x]
                            buf[y][x] = tuple(int(v * 0.65) for v in o)
    # ucaklar + motor alevi
    ids = ['p_spitfire', 'p_p51', 'p_f86', 'p_f16', 'p_f35', 'p_rafale', 'p_typhoon']
    for i, n in enumerate(ids):
        x = 20 + i * 42
        put(n, x, 170)
        fw = len(S[n][0])
        put('flame_0' if i % 2 else 'flame_1', x + fw // 2 - 2, 170 + len(S[n]))
    # dusmanlar
    for i, n in enumerate(['e_prop', 'e_jet', 'e_bomber']):
        put(n, 30 + i * 60, 90 - i * 10)
    put('g_tank', 220, 110)
    put('g_aa', 250, 60)
    put('boss1', 245, 8)
    # mermiler
    for i, n in enumerate(['b_twin', 'b_spread', 'b_missile', 'b_laser']):
        for j in range(3):
            put(n, 40 + i * 14, 150 - j * 14)
    for j in range(3):
        put('e_shot', 200, 40 + j * 12)
        put('e_missile', 215, 40 + j * 12)
    put('pw_weapon', 150, 30); put('pw_health', 170, 30); put('pw_shield', 190, 30)
    put('ex1', 130, 100); put('ex2', 150, 100); put('ex3', 170, 100)
    rows = []
    for y in range(H):
        for _ in range(SC):
            rows.append(b'\x00' + b''.join(bytes(buf[y][x]) * SC for x in range(W)))
    raw = b''.join(rows)

    def ch(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    png = b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', W * SC, H * SC, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b'')
    open(path, 'wb').write(png)
    print('onizleme:', path, len(png), 'bayt')


if __name__ == '__main__':
    main()
