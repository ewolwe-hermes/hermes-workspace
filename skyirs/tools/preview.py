#!/usr/bin/env python3
"""data/sprites.json -> data/sprites-preview.png (saf Python, 12x). Koyu gri zemin."""
import json, os, zlib, struct
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAL = {'0':(0,0,0),'1':(255,255,255),'2':(136,57,50),'3':(103,182,189),'4':(139,63,150),'5':(85,160,73),'6':(64,49,141),'7':(191,206,114),
       '8':(139,84,41),'9':(87,66,0),'A':(184,105,98),'B':(80,80,80),'C':(120,120,120),'D':(148,224,137),'E':(120,105,196),'F':(159,159,159)}
Z = 12; BG = (34, 40, 52); M = 6
S = json.load(open(os.path.join(ROOT, 'data', 'sprites.json')))
groups = [[k for k in S if k.startswith('p_')], ['e_prop','e_jet','e_bomber','g_tank','g_aa','g_turret'], ['boss1','boss2','boss3'],
          ['b_twin','b_spread','b_missile','b_laser','e_shot','e_missile','pw_weapon','pw_health','pw_shield','ex1','ex2','ex3'],
          ['tile_grass','tile_sand','tile_sea','tile_snow']]
# yerleşim: her grup bir satır, taşarsa sarar
MAXW = 1500
placed = []; y = M
for g in groups:
    x = M; rowh = 0
    for k in g:
        w, h = len(S[k][0]) * Z, len(S[k]) * Z
        if x + w > MAXW: x = M; y += rowh + M; rowh = 0
        placed.append((k, x, y)); x += w + M; rowh = max(rowh, h)
    y += rowh + M
W = MAXW + M; H = y
buf = [[BG] * W for _ in range(H)]
for k, ox, oy in placed:
    for j, row in enumerate(S[k]):
        for i, ch in enumerate(row):
            col = PAL.get(ch)
            if col:
                for dy in range(Z):
                    r = buf[oy + j * Z + dy]
                    for dx in range(Z): r[ox + i * Z + dx] = col
raw = b''.join(b'\x00' + bytes(v for p in r for v in p) for r in buf)
def chunk(t, d): c = struct.pack('>I', len(d)) + t + d; return c + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
open(os.path.join(ROOT, 'data', 'sprites-preview.png'), 'wb').write(png)
print('ok', W, H)
