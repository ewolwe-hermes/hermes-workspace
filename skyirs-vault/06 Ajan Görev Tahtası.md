# 06 Ajan Görev Tahtası

Kural: Her ajan **ayrık dosyalara** yazar, commit/push yapmaz, çıktıyı vision ile iki tur kontrol eder, sonucu bu tahtaya ben işlerim.
Ortak: Blender Linux `~/tools/blender/blender-4.5.17-linux-x64/blender -b --factory-startup -P <betik> -- <args>`. Çıktı klasörü `~/hermes-workspace/skyirs/blender_out/<ad>/` (repoya girmez). Özgün tasarım; hiçbir mevcut oyun/film varlığı kullanılmaz.

| # | Görev | Sahip dosyalar | Durum |
|---|-------|----------------|-------|
| A | Yer nesneleri (tank, uçaksavar, ev, köprü, varil, tanker, kamyon, depo + yıkık hâlleri) | `skyirs/tools/blender/world_objects.py`, `blender_out/world/` | bekliyor |
| B | Düşman uçakları (6) + patronlar (3) | `skyirs/tools/blender/enemies.py`, `blender_out/enemies/` | bekliyor |
| C | Uzun harita zeminleri (6 şerit) + yerleşim çapaları | `skyirs/tools/blender/terrain.py`, `blender_out/maps/` | bekliyor |
| D | Araştırma: Game UI Database harita örnekleri, Raptor tarzı bölüm yapısı, ses skill'i; senaryo metinleri (5 dil) | `skyirs-vault/Referans/*`, `skyirs/godot/data/briefings.json` | bekliyor |
| E | Oyuncu uçakları v4 (ölçülere göre) | `skyirs/tools/blender/aircraft.py`, `specs.json` | ben |

## Kabul ölçütleri
- Her görsel çıktı için: sheet.jpg + vision analizi 2 tur; kusur listesi ve düzeltme.
- Aynı betik iki çalıştırmada aynı çıktıyı verir (tohumlu rastgelelik).
- Boyut standardı: oyun dünyasında 1 birim = 2 ekran pikseli; oyuncu uçağı ≈ 23 birim; tank ≈ 18; ev ≈ 26–34; köprü şerit genişliği 90–130.
