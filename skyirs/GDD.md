# Skyirs – Tasarım Belgesi (GDD)

Orijinal dikey kaydırmalı uçak savaş oyunu. Zorluk: **orta**. Tüm kod, sanat, ses ve seviyeler özgündür.

## Uçaklar
| Uçak | Dönem | Hız | Can | Silah | Gerekçe |
|---|---|---|---|---|---|
| Spitfire | eski | 3 | 100 | twin | dengeli başlangıç |
| P-51 Mustang | eski | 4 | 90 | spread | hızlı, geniş ama zayıf vuruş |
| F-86 Sabre | eski | 3 | 120 | missile | sağlam gövde, yavaş ağır atış |
| F-16 | günümüz | 5 | 80 | laser | en hızlı/en kırılgan: yüksek risk-ödül |
| F-35 | günümüz | 3 | 140 | missile | en dayanıklı, hız bedeli |
| Rafale | günümüz | 4 | 110 | spread | çok yönlü orta yol |
| Typhoon | günümüz | 4 | 100 | twin | güçlü motor, standart ateş |

Denge: hız ile can ters orantılı (5/80 … 3/140). 7 uçak, 4 silah olduğundan bazı silahlar tekrar eder; fark hız/can birleşiminden gelir.

## Silahlar (3 seviye, kutuyla yükselir)
- **twin**: hızlı, dar, güvenilir (seviye arttıkça namlu sayısı 2→5).
- **spread**: geniş yelpaze, düşük hasar; kalabalığa karşı.
- **missile**: yavaş ateş, mermi başına yüksek hasar; zırhlılara/patrona karşı.
- **laser**: çok yüksek ateş hızı, düşük hasar, hızlı mermi.

## Düşmanlar
Havada: pervaneli avcı (zayıf, düz ateş), jet avcı (nişanlı ateş), bombardıman (çok can, 3'lü yelpaze). Yerde: tank (nişanlı), uçaksavar (hızlı nişanlı), kule (halka ateş). Üç patron: Demir Kartal (3'lü yelpaze), Çelik Kaplan (sık nişanlı), Fırtına Kalesi (halka). Hasar değerleri (6-10) orta zorlukta 80-140 canla ~10-15 isabet toleransı sağlar.

## Bölümler (6)
Bölüm başına ~90-117 sn (son dalga + patron ≈ 5400-7000 kare). hpScale 1.0→2.3, fireScale 1.0→1.8.
1. Yeşil Vadi (çimen): yalnız pervaneli + tank – öğretici.
2. Kızıl Çöl (kum): jet ve uçaksavar tanıtılır.
3. Mavi Boğaz (deniz): bombardıman ve kule (halka ateş) tanıtılır.
4. Buzul Geçidi (kar): hepsi karışık.
5. Fırtınalı Ova (çimen): yoğun karışım, çift taraflı baskı.
6. Son Kale (kar): en yoğun dalgalar.
Patronlar: boss1, boss2, boss3, boss1, boss2, boss3. Sonraki turlarda ölçek çarpanı onları güçlendirir.

## Puanlama
Düşman puanı × kombo çarpanı. Kombo her imhada +0.25 (en çok ×5), 120 kare (2 sn) içinde yeni imha yoksa veya hasar alınırsa sıfırlanır. Ek: imha bonusları, bölüm bitirme 2000, isabetsiz bölüm 5000, kutu 100. Madalya: bronz 30k, gümüş 90k, altın 200k. Her 50.000 puanda ekstra can.

## Notlar
- Bölüm süresini `levels.json`'da son dalganın `t` değeri + patron belirler (şemada ayrı uzunluk alanı yok).
- Veri denetimi: `python3 -I tools/check_data.py`.

## Sonra değiştiririz
- Silah/uçak sayıları ve hasar değerleri (oyun testinden sonra).
- Patron can değerleri ve ateş sıklığı.
- Dalga yerleşimleri, bölüm uzunlukları.
- comboStep/comboWindow, madalya eşikleri.
- Her uçağa farklı silah (şu an 4 silah / 7 uçak).
- Güdümlü füze, bölüm ortası mini patron.

## Zorluk eğrisi (yumuşatıldı)
- hpScale: 0.6 → 0.8 → 1.1 → 1.5 → 1.9 → 2.3 (bölüm 1-6); fireScale: 0.5 → 0.7 → 0.95 → 1.25 → 1.55 → 1.8.
- Patron canı: boss1 600, boss2 850, boss3 1100 (bölüm ölçeğiyle çarpılır).
- Hedef: 1-2. bölüm kolay, sonra kademeli artış, 6. bölüm zor. Gerçek oyuncu testinden sonra tekrar ayarlanır.
- Düzeltmeler: odak kaybında takılı tuş sıfırlanır; analog çubuk kademeli hız verir.
