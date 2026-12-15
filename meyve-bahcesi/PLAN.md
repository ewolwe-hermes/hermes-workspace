# Meyve Bahçesi – 5 yaş oyunu planı

## Hedef
5 yaşındaki çocuğun Xbox kolu ile tek başına oynayabileceği, kaybetme/ölme olmayan, sevimli bir oyun.

## Oyun fikri
Sevimli bir hayvan karakter (🐱🐶🦊🐼🦄🐸) ekranda gezer; gökten düşen meyveleri ve yükselen balonları toplar.
Her toplamada ses + sayı Türkçe sesli söylenir (sayı öğrenme). Her 10'da konfeti + "Aferin!".

## Tasarım kuralları (5 yaş)
- Kaybetme, süre, puan baskısı yok
- Büyük görseller, az yazı, sesli geri bildirim (Türkçe)
- Kontrol: sol analog / D-pad = hareket, A = hızlan (hop), X/Y = karakter değiştir
- Klavye (oklar+boşluk) ve dokunmatik de çalışır (test için)

## Teknoloji
HTML5 Canvas + JavaScript, tek dosya (index.html), bağımlılık yok, Gamepad API, WebAudio, speechSynthesis (tr-TR).

## Xbox'a yükleme yolları
1. **En kolay (kurulum yok):** GitHub Pages ile yayınla → Xbox'ta Microsoft Edge aç → adresi gir → kolla oyna. Kol Gamepad API ile çalışır.
2. **Uygulama olarak (Dev Mode):** Xbox'ta "Xbox Dev Mode" etkinleştir (Partner Center geliştirici hesabı gerekir, tek seferlik ücretli) → oyunu UWP/WebView2 uygulamasına (PWABuilder ile .msix) paketle → Xbox Device Portal'dan yükle.
3. **Mağaza:** ID@Xbox / Partner Center üzerinden sertifikasyon (gerekirse sonra).

## Yol haritası
- [x] v0.1 prototip (bu klasör). Ana oyun artık ../yildiz-avcisi/
- [ ] Çocukla oyun testi, geri bildirim (favori hayvan/meyve?)
- [ ] v0.2 yeni modlar: renk eşleştirme, harf/sayı balonları
- [ ] PWABuilder ile paket (.msix), Dev Mode kurulumu
