#!/usr/bin/env python3
"""index.template.html + data/*.json -> index.html (stdlib only).

Kullanım: python3 tools/build.py [--strict]
Eksik/bozuk veri dosyası: uyarı basılır, boş varsayılan gömülür (oyun içindeki
yedek veri devreye girer). --strict ile eksik dosyada hata verir.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = {  # anahtar: (dosya, boş varsayılan)
    "sprites": ("sprites.json", {}),
    "weapons": ("weapons.json", []),
    "aircraft": ("aircraft.json", []),
    "enemies": ("enemies.json", []),
    "levels": ("levels.json", []),
    "scoring": ("scoring.json", {}),
}


def main():
    strict = "--strict" in sys.argv
    tpl_path = os.path.join(ROOT, "index.template.html")
    if not os.path.exists(tpl_path):
        sys.exit("HATA: index.template.html bulunamadı: " + tpl_path)
    with open(tpl_path, encoding="utf-8") as f:
        tpl = f.read()
    data, missing = {}, []
    for key, (fn, default) in FILES.items():
        p = os.path.join(ROOT, "data", fn)
        try:
            with open(p, encoding="utf-8") as f:
                data[key] = json.load(f)
        except FileNotFoundError:
            missing.append(fn)
            data[key] = default
            print("UYARI: eksik veri dosyası, boş varsayılan kullanılıyor: data/" + fn, file=sys.stderr)
        except json.JSONDecodeError as e:
            missing.append(fn)
            data[key] = default
            print("UYARI: bozuk JSON data/%s (%s), boş varsayılan kullanılıyor" % (fn, e), file=sys.stderr)
    if strict and missing:
        sys.exit("HATA (--strict): eksik/bozuk: " + ", ".join(missing))
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    pat = re.compile(r"/\*DATA\*/.*?/\*END\*/", re.S)
    if not pat.search(tpl):
        sys.exit("HATA: şablonda /*DATA*/.../*END*/ işareti yok")
    out = pat.sub(lambda m: blob, tpl, count=1)
    out_path = os.path.join(ROOT, "index.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(out)
    print("yazıldı: %s (%d bayt), eksik: %s" % (out_path, len(out.encode("utf-8")), missing or "yok"))


if __name__ == "__main__":
    main()
