#!/usr/bin/env python3
"""sprites.json + index.template.html -> index.html ; ayrica onizleme PNG (pixel-art skill C64 paleti)."""
import json, sys, os, re
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.expanduser("~/.hermes/skills/creative/pixel-art/scripts"))
from palettes import PALETTES
PAL = PALETTES["C64"]
sp = json.load(open(f"{root}/sprites.json"))
for k, rows in sp.items():
    assert len({len(r) for r in rows}) == 1, f"{k}: satir genislikleri esit degil"
    assert all(re.fullmatch(r"[.0-9A-Fa-f]+", r) for r in rows), f"{k}: gecersiz karakter"
tpl = open(f"{root}/index.template.html", encoding="utf-8").read()
pal_js = json.dumps(['#%02x%02x%02x' % c for c in PAL])
out = tpl.replace("/*SPRITES*/", json.dumps(sp, indent=1)).replace("/*PALETTE*/", pal_js)
open(f"{root}/index.html", "w", encoding="utf-8").write(out)
print("index.html yazildi", len(out), "bayt")
if "--png" in sys.argv:
    import zlib, struct
    S = 12; pad = 2
    W = (sum(len(r[0]) + pad for r in sp.values()) + 1) * S
    H = (max(len(r) for r in sp.values()) + 2) * S
    px = [[PAL[6]] * W for _ in range(H)]; x0 = S
    for rows in sp.values():
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch != ".":
                    c = PAL[int(ch, 16)]
                    for dy in range(S):
                        for dx in range(S):
                            px[S + y * S + dy][x0 + x * S + dx] = c
        x0 += (len(rows[0]) + pad) * S
    raw = b"".join(b"\x00" + bytes(v for c in row for v in c) for row in px)
    def ch_(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    png = b"\x89PNG\r\n\x1a\n" + ch_(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) + ch_(b"IDAT", zlib.compress(raw)) + ch_(b"IEND", b"")
    p = sys.argv[sys.argv.index("--png") + 1]
    open(p, "wb").write(png); print("png", p)
