# Yıldız Avcısı – Oyun Tasarım Belgesi (GDD)

**Tür:** Commodore 64 tarzı, joystick ile oynanan yatay uzay oyunu (shoot'em up'ın kolay, şiddetsiz hali)
**Hedef kitle:** 5 yaş. **Platform:** Xbox (kol), PC. **Dil:** Türkçe (sesli sayı söyleme).

## Çekirdek döngü
Roket sol analog/D-pad ile her yöne uçar. Sağdan gelen **yıldızları** toplar (+1).
**A** ile balon atar; dost **uzaylıları** patlatınca +1 ve konfeti. Uzaylılar zarar vermez, sadece nazikçe iter.

## Kolaylık kuralları
- Can, süre, "game over" YOK. Oyun hiç bitmez.
- Her 10 yıldızda yeni **seviye**: arka plan/çerçeve rengi değişir, çerçeve gökkuşağı renklerinde yanıp söner, sesli "Aferin! Seviye N".
- Hız seviyeyle çok yavaş artar (üst sınır 1.6x), uzaylı sayısı en çok 3.
- Her toplamada sayı Türkçe okunur (sayı öğrenme).
- Kol titreşimi, kısa ve hafif.

## Retro görünüm
- Dahili çözünürlük 320x200, 5x büyütme (1600x1000), C64 16 renk paleti (pixel-art skill `C64`).
- C64 tarzı renkli çerçeve (border). SID benzeri kare/üçgen dalga müzik ve efektler.
- Şekiller `sprites.json` içinde elle çizilmiş piksel grid'leri. `python3 tools/build.py [--png out.png]` → `index.html`.

## Kontroller
- Sol çubuk / D-pad: hareket. A/B/X/Y/RB/RT: balon. Menu: duraklat. View: müzik aç/kapa.
- Klavye: oklar/WASD + Boşluk. Dokunmatik: parmakla sürükle (otomatik ateş).

## Sonraki sürümler
- Yeni düşmanlar/dostlar (balık, bulut), patron "dev uzaylı" her 5. seviyede (zararsız)
- Hayvan seçimi, renk/sayı öğreten mini seviyeler, başarımlar
- Unity portu (mağaza için), gerçek müzik/ses
