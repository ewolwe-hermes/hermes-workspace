# 05 Takılma Notları

Şikâyet: Bölüm 1 patronu hareket ederken ve patlama olunca takılma.

## Ölçümler (Ali'nin PC'si, Intel Iris Xe, 60 Hz, pilde, Dengeli güç planı)
- Bot ile gerçek akış: ort 16,66 ms, en kötü 23,9 ms, 33 ms üstü kare yok; fizik adımı/kare her zaman 1.
- Patron ölüm anı: 220–230 ms tek donma (oyun kodu dışı; script süreleri normal).
- Hangar/özet geçişleri: 34–254 ms tek donma.

## Yapılan düzeltmeler
- Esc menüsü çizim sırası, patron gölgesi kaldırıldı, yumuşak ekran sarsıntısı, ses sıklık sınırı, ses tamponu 45 ms, efektler/müzik arka planda üretilir, ısınma çizimi, doğrusal doku filtresi, ANGLE sürücü testi.
- Bilinen: kesin neden yazı/doku değil. Şüphe: sürücü/ses katmanı. Ali "takılma devam" dedi.

## Sonraki adımlar
- [ ] ANGLE (`--rendering-driver opengl3_angle`) sonucu Ali'den.
- [ ] Gerekirse: güç planı "En iyi performans", fişte test, 720p iç çözünürlük, ses kapalı karşılaştırma.
- [ ] Ekran kaydı/FPS (F3) bilgisi.
