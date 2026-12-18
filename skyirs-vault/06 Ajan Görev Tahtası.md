# 06 Ajan Görev Tahtası

Kural: Her ajan **ayrık dosyalara** yazar, commit/push yapmaz, çıktıyı vision ile iki tur kontrol eder, sonucu bu tahtaya ben işlerim.
Ortak: Blender Linux `~/tools/blender/blender-4.5.17-linux-x64/blender -b --factory-startup -P <betik> -- <args>`. Çıktı klasörü `~/hermes-workspace/skyirs/blender_out/<ad>/` (repoya girmez). Özgün tasarım; hiçbir mevcut oyun/film varlığı kullanılmaz.

| # | Görev | Sahip dosyalar | Durum |
|---|-------|----------------|-------|
| A | Yer nesneleri (25 nesne × ok/hasar/yıkık) | `world_objects.py`, `blender_out/world/` | **bitti** (3 vision turu; kalan: karargâh kenara değiyor, duman sprite'a pişmiş) |
| B | Düşman uçakları (6) + patronlar (3) | `enemies.py`, `blender_out/enemies/` | **sıradaki** |
| C | Uzun harita zeminleri (6 şerit) + yerleşim çapaları | `terrain.py`, `blender_out/maps/` | **v2 bitti** (kalan: orman topu gibi, buzul dağ kabarcık, lav ince, koyu) |
| D | Araştırma + senaryo metinleri (5 dil) | `Referans/*`, `briefings.json` | **bitti** |
| E | Oyuncu uçakları v4 (ölçülere göre) ilk 4 | `aircraft.py` | **bitti** (Ali onayı bekleniyor; kalan 10 uçak sırada) |

## Kabul ölçütleri
- Her görsel çıktı için: sheet.jpg + vision analizi 2 tur; kusur listesi ve düzeltme.
- Aynı betik iki çalıştırmada aynı çıktıyı verir (tohumlu rastgelelik).
- Boyut standardı: oyun dünyasında 1 birim = 2 ekran pikseli; oyuncu uçağı ≈ 23 birim; tank ≈ 18; ev ≈ 26–34; köprü şerit genişliği 90–130.

## Güncelleme 2026-12-18 (sabah)
- Gece limit (5 saat) nedeniyle ajanlar durmuştu; 08:07'de yeniden başlatıldı.
- [x] Düşman: 9 (hafif avcı, saldırı jeti, bombardıman, helikopter, İHA, nakliye + 3 patron) — `blender_out/enemies`
- [x] Araç: tank x3, uçaksavar, SAM, obüs, ZPT, tanker kamyonlar, tren vagonları, depo, rafineri — `blender_out/vehicles`
- [x] Gemi: devriye, korvet, firkateyn, muhrip, konteyner, tanker, ikmal, batarya iskelesi, patron gemi — `blender_out/ships`
- [x] Sinematik 6 kare + hangar zemini + brifing masası — `blender_out/intro` (f3 deniz dikişi kusuru kaldı)
- [x] Harita v3 + `style/` uyum (palette, compose, shadow). Kalan: orman tüylü/gürültülü, genel koyu.
- [ ] SIRADA: F7 Godot entegrasyonu (sprite hattı, Destructible, uzun levels, sinematik, briefings).
- [ ] Oyuncu uçakları kalan 10.
