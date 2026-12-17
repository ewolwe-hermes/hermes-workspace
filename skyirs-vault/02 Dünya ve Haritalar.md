# 02 Dünya ve Haritalar

## İstekler (Ali)
- Haritalar **uzun** (çabuk bitmesin). Hedef: bölüm başına ≈ 6–9 dakika oynanış.
- **Vurulabilir**: köprü, varil (patlayan), tanker (yakıt), ev, tank, uçaksavar, kamyon, depo.
- Raptor'daki gibi: gerçekçi zemin, ada/kıyı/nehir/çöl/buzul/volkan/şehir; yükseklik gölgeli arazi.
- Harita ve görseller için Game UI Database (gameuidatabase.com) örnekleri incelenecek.

## Teknik karar önerisi
- Zemin: Blender'da kabartmalı arazi (displacement) + malzeme, üstten ortografik render; dikey şerit hâlinde (genişlik 480 dünya birimi), uzunluk 10–16 ekran. Dikişsiz döşeme için şeritler uç uca eşleşir.
- Nesneler: ayrı sprite (Blender'da render) + 'hasarlı' hâli; Godot'ta `Destructible` verisi: can, patlama türü, puan, düşürdüğü şey.
- Yerleşim: `levels_v2.json` — şerit koordinatı, nesne türü, dalga zamanı. Köprü = iki uçlu hedef; vurulunca sular içinde kalan parçalar.

## Durum
- [ ] Referans araştırması (ajan)
- [ ] Nesne seti (ajan) — bkz [[06 Ajan Görev Tahtası]]
- [ ] 6 zemin şeridi (ajan)
- [ ] levels_v2 + entegrasyon
