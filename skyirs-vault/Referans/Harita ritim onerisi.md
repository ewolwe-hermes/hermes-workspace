---
etiketler: [referans, ritim, harita, tasarim]
tarih: 2026-12-17
---
# Uzun harita ritim önerisi

Girdi: [[Raptor bolum yapisi]], [[Game UI Database bulgulari]], mevcut `skyirs/data/levels.json` (dalga zamanı `t` kare cinsinden; birim varsayımı: 60 kare/sn, doğrulanmadı).

## Hedef
- Bölüm süresi: **6-9 dk** (360-540 sn). Önerilen: B1-B2 ≈ 6 dk, B3-B4 ≈ 7 dk, B5 ≈ 8 dk, B6 ≈ 9 dk.
- Ölü bölge yok: kaydırma boyunca her ~8 sn'de oyuncunun yapacağı bir şey olmalı (düşman, yer hedefi ya da bonus).

## 5 bölümlü zaman çizelgesi (9 dk örneği)
| Dilim | Süre | İçerik |
|---|---|---|
| Giriş | 0:00-0:45 | Hafif hava dalgaları, ilk yer hedefleri (öğretici ritim) |
| Bölüm A | 0:45-3:00 | Dalga + yer hedefi karışık, her 20-25 sn'de bir dalga, arada kopru/varil kümesi |
| **Ara patron** | ~3:30 | Küçük patron, 30-45 sn; sonrasında kısa soluk + bonus yağmuru |
| Bölüm B | 3:30-7:00 | Yoğunluk artar, yer hedefi kümeleri (tanker/ev/kule), eş zamanlı iki hat |
| Hazırlık | 7:00-7:30 | Bonus dolu "kalkan toplama" koridoru |
| **Final patron** | 7:30-9:00 | Ana patron, 60-90 sn |

Oran: dalga %55, yer hedefi %30, patron/ara patron %15. Ardışık iki yoğun dilim arasında 5-8 sn'lik "nefes" şeridi (sadece bonus nesne/varil).

## Vurulabilir nesne yerleştirme kuralları
- **Köprü:** Tek parça, yola dik; vurulunca hasarlı karoya dönüşür; mutlaka bir hava dalgasıyla aynı anda değil, hemen öncesinde (oyuncu aşağı bakarken boşta kalsın). Ödül büyük, en az 1 bonus.
- **Varil:** 3-6'lık kümeler; zincirleme patlar. Yoldan **en az 1 şerit boşluk** bırakılır, patlama alanı oyuncu güvenli koridorunu kapatmaz. Uçan dalganın geçtiği yere koyma.
- **Tanker:** Uzun çizgi hâlinde (3-5 araç); her biri para; sonuncu bonus bırakır. Patlama yarıçapı yan şeritlere taşmaz.
- **Ev/kulübe:** Dağınık, tek tek; %30'u gizli ödül. Büyük yerleşim = yer hedefi kümesi.
- **Kule/taret:** Yerleştirmeyi dalga ile eşleştir: taret ateşi + hava dalgası aynı anda olmasın.
- Ekran dışına uzanan yapılar (uzun tesis) sürekli patlayabilir; ödül sınırı koy (örn. 4 patlama).
- Her yer hedefi görünür olmalı: koyu zeminde açık kontur.

## Ölü bölge denetimi (otomatik kontrol önerisi)
- `levels.json` dalga listesinden boş aralık (>8 sn'de yeni nesne yok) uyarısı.
- Haritadaki yer hedefi koordinatlarını da dalga zaman çizelgesine ekleyerek birleşik kontrol.
- Not: mevcut Yeşil Vadi yaklaşık 5100 karede bitiyor (60 kare/sn ise ~85 sn); hedefe göre 4-6 katı uzatma gerekir.

## Bölgeye özgü tema
Bkz. [[03 Senaryo]]. 1 köprü, 2 tanker, 3 şamandıra/batarya, 4 radar kuleleri, 5 fabrika hatları, 6 kale halkaları.
