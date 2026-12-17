# 01 Uçak Tasarımı

Yöntem: `tools/blender/aircraft.py` (prosedürel 3B) + `tools/blender/specs.json`. Linux Blender: `~/tools/blender/blender-4.5.17-linux-x64`. Windows: `D:\YOUTUBE\00_SISTEM\apps\blender-4.5.17`.
Çıktı: `skyirs/blender_out/<sürüm>/` (repoya girmez).

## Ölçü kaynakları (yalnız ölçü referansı, kopyalanmaz)
- P-51D: ABD ordusu el kitabı 3 görünüş (AN 01-60-3, kamu malı). Açıklık 37'5/16" = 11,28 m, uzunluk 32'3-5/16" = 9,83 m, kuyruk açıklığı 13'2-1/8" = 4,02 m, pervane 11'2" = 3,40 m.
- Bf 109E, A6M2 Zero: Commons üç görünüş çizimleri (yalnız oran ölçümü). Spitfire: Mk I açıklık 11,23 m, uzunluk 9,12 m.

## Plan görünüşünden okunan oranlar (burun üstte, kutu yüzdesi değil; gerçek metreye çevrilmiş)
### P-51D
- Kanat: kök kirişi ≈ 2,58 m, uç kirişi ≈ 1,14 m, hücum kenarı kökte gövdenin %29'unda (burundan), uçlar yuvarlak, firar kenarı içe doğru süpürülü.
- Kokpit: gövdenin %37–%63'ü (kabarcık kanopi). Gövde genişliği ≈ 0,9 m. Burun kaportası uzun.
- Kuyruk düzlemi: açıklık ≈ 4,0 m, kiriş ≈ 1,2 m (kök) → 0,9 m (uç).
### Bf 109E
- Açıklık 9,87 m; kök kirişi ≈ 2,07 m, uç kirişi ≈ 0,9 m; **kare uçlu**, hücum kenarı neredeyse düz, firar kenarı belirgin süpürülü; hücum kenarı gövdenin %21'inde.
- Kokpit %31–%46. Gövde genişliği ≈ 0,87 m, kuyruğa doğru çok ince. Kuyruk düzlemi açıklığı ≈ 2,9–3,3 m, **dikdörtgen**, braketli; kanat altı radyatör.
### A6M2 Zero
- Açıklık 12,0 m, uzunluk 9,06 m; kök kirişi ≈ 2,5 m, uç kirişi ≈ 1,2 m, **yuvarlak/eliptik uç**, hücum kenarı düze yakın, firar kenarı süpürülü; hücum kenarı gövdenin %19'unda.
- Kaporta çapı ≈ 1,1 m (radyal motor), kısa; kokpit %24–%52. Kuyruk düzlemi geniş (≈ 4,5 m), uçları yuvarlak, firar kenarı düz.
### Spitfire (planlı görünüş referansı henüz yok)
- Eliptik kanat: kök kirişi ≈ 2,5 m, kanat 1/4 kiriş çizgisi dümdüz; hücum kenarı gövdenin ≈ %34'ünde; kuyruk düzlemi açıklığı ≈ 3,2 m, eliptik uçlu; uzun burun; büyük yuvarlak dümen; radyatörler kanat altında.

## Durum
- [x] v3: yaklaşık silüetle ilk 4 (kabul edilebilir ama "oyuncak gibi").
- [ ] v4: yukarıdaki ölçülerle baştan modelleme (bkz [[06 Ajan Görev Tahtası]]).
- [ ] Referansla yan yana karşılaştırma (vision) ve Ali onayı.
- [ ] Kalan 10 uçak.
