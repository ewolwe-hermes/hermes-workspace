#!/usr/bin/env python3
"""Skyirs -> Godot proje varliklari: veri JSON'lari + PNG'ler (art_hd, art, intro, hangar arka plani, eski sprite'lardan dusman/mermi).
Kullanim: python3 tools/export_godot.py   (cikti: godot/assets, godot/data). Bagimliliksiz."""
import os, sys, json, shutil, struct, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
G = f'{ROOT}/godot'
sys.path.insert(0, HERE)

WEAPON = {'spitfire': 'twin', 'bf109': 'twin', 'p51': 'spread', 'zero': 'twin', 'mosquito': 'missile', 'f86': 'missile', 'f16': 'laser',
          'mig29': 'twin', 'gripen': 'spread', 'rafale': 'spread', 'typhoon': 'twin', 'su35': 'missile', 'f35': 'missile', 'f22': 'laser'}
# her ucagin ozgun atis deseni game.gd 'shots()' tablosunda id ile tanimli; WEAPON taban silah (hasar/ates hizi butcesi) ve silah kutusu dongusu icindir
PAL = ['#000000', '#ffffff', '#880000', '#aaffee', '#cc44cc', '#00cc55', '#0000aa', '#eeee77', '#dd8855', '#664400', '#ff7777', '#333333', '#777777', '#aaff66', '#0088ff', '#bbbbbb']


def hx(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def write_png(path, w, h, px):
    raw = b''.join(b'\x00' + b''.join(bytes(px[y][x]) if px[y][x] else b'\x00\x00\x00\x00' for x in range(w)) for y in range(h))

    def ch(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))


def old_sprite_png(rows, scale=2):
    """eski sprites_v2.json (palet indeksli) -> RGBA piksel matrisi, scale kat buyutme"""
    h, w = len(rows), len(rows[0])
    px = [[None] * (w * scale) for _ in range(h * scale)]
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != '.':
                c = hx(PAL[int('0123456789ABCDEF'.index(ch.upper()))]) + (255,)
                for dy in range(scale):
                    for dx in range(scale):
                        px[y * scale + dy][x * scale + dx] = c
    return w * scale, h * scale, px


def main():
    os.makedirs(f'{G}/assets', exist_ok=True)
    os.makedirs(f'{G}/data', exist_ok=True)
    # --- veri ---
    air = json.load(open(f'{ROOT}/data/aircraft_v2.json'))
    for a in air:
        a['weapon'] = WEAPON[a['id']]
        a['shot'] = a['id']   # ucaga ozgun atis deseni: godot/scripts/game.gd SHOTS[id]
    json.dump(air, open(f'{G}/data/aircraft.json', 'w'), indent=1)
    for n in ('weapons', 'enemies', 'levels', 'scoring'):
        shutil.copy(f'{ROOT}/data/{n}.json', f'{G}/data/{n}.json')
    # --- ucaklar (HD) ---
    n = 0
    for a in air:
        shutil.copy(f'{ROOT}/art_hd/p_{a["id"]}.png', f'{G}/assets/p_{a["id"]}.png'); n += 1
    # --- zemin, alev, patlama, mermi (art/) ---
    for f in os.listdir(f'{ROOT}/art'):
        if f.endswith('.png') and f != 'preview.png' and not f.startswith('p_'):
            shutil.copy(f'{ROOT}/art/{f}', f'{G}/assets/{f}'); n += 1
    # --- eski sprite'lardan dusman / kutu / patron (gecici, HD ile degistirilecek) ---
    sp = json.load(open(f'{ROOT}/data/sprites_v2.json'))
    for name in ('e_prop', 'e_jet', 'e_bomber', 'g_tank', 'g_aa', 'g_turret', 'boss1', 'boss2', 'boss3', 'pw_weapon', 'pw_health', 'pw_shield', 'e_missile'):
        w, h, px = old_sprite_png(sp[name], 2)
        write_png(f'{G}/assets/{name}.png', w, h, px); n += 1
    # --- sinematik ve hangar ---
    for i in range(1, 7):
        shutil.copy(f'{ROOT}/intro/frame_{i}.png', f'{G}/assets/intro_{i}.png'); n += 1
    print('varlik sayisi:', n, '->', G)


if __name__ == '__main__':
    main()
