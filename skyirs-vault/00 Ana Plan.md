---
proje: Skyirs
guncelleme: 2026-12-18
durum: aktif
---
# Skyirs Ana Plan

Hedef: Raptor havasında (ama tamamen özgün) dikey kaydırmalı uçak savaş oyunu. Godot 4.8, GDScript. Hedef platform: Xbox/Steam.

Bağlantılar: [[01 Uçak Tasarımı]] · [[02 Dünya ve Haritalar]] · [[03 Senaryo]] · [[04 Ses]] · [[05 Takılma Notları]] · [[06 Ajan Görev Tahtası]] · [[Günlük]]

## Kararlar (Ali)
- Senaryo: **A** — paralı pilot filosu, Vantor Sendikası'na karşı (bkz [[03 Senaryo]]).
- Görsel stil: Blender ile ön-render uçaklar/nesneler + Blender zemin (Raptor benzeri), **özgün** modeller. Raptor varlıkları kullanılmaz.
- Uçak açılışı: 4 uçakla başla, bölüm geçtikçe yenisi açılır, bölüm arası hangarda uçak değiştirilir.
- Haritalar **uzun** olacak. Köprü, varil, tanker, ev, tank, uçaksavar **vurulabilir** olacak.
- Önce uçak tasarımı (ölçülere göre), sonra oyuna oranlama, sonra düşmanlar, nesneler, haritalar.
- Çalışma kuralı: önce kontrol, sonra yap; her şey testle doğrulanır; Ali'nin tam yetkisi var (2026-12-17).

## Fazlar
- [ ] **F0 Takılma** — son test: yumuşak filtre + ANGLE sürücüsü (bkz [[05 Takılma Notları]]). Ali'nin geri bildirimi bekleniyor.
- [~] **F1 Oyuncu uçakları (14)** — ilk 4 bitti (v4), kalan 10 sırada; — gerçek ölçülere göre Blender modeli → sprite. İlk 4: Spitfire, Bf 109, P-51, Zero. Kabul: referans çizimle yan yana karşılaştırma (vision) + Ali onayı. → [[01 Uçak Tasarımı]]
- [x] **F2 Düşman uçakları** (9 adet: 6 uçak + 3 patron) — hafif avcı, bombardıman, gunship, 3 patron. Ajan.
- [x] **F3 Yer nesneleri** (25 nesne + araçlar + gemiler; tanker gemi/patron gemi render sürüyor) — tank, uçaksavar, ev, köprü, varil, tanker, kamyon, depo + yıkık hâlleri. Ajan.
- [~] **F4 Haritalar** — 6 şerit v3 hazır, orman/koyuluk iyileştirilecek; — 6 uzun bölge, Blender zemin, vurulabilir nesne yerleşimi, level verisi. Game UI Database örnekleri. Ajan. → [[02 Dünya ve Haritalar]]
- [~] **F5 Senaryo ve sinematik** — metinler ve 6 kare hazır, oyuna bağlanmadı; — Vantor Sendikası, görev özetleri (5 dil), yeni intro. → [[03 Senaryo]]
- [ ] **F6 Ses** — skill kararı bekliyor (elevenlabs-sound-design ücretli); — en çok kullanılan güvenli ses skill'i; efekt+müzik kalitesi. → [[04 Ses]]
- [ ] **F7 Oyuna entegrasyon** — sprite hattı (Blender→Godot), yıkılabilir nesneler, uzun bölümler, 5 dil, testler, Windows doğrulaması.
- [ ] **F8 Xbox hazırlığı** — paketleme, gamepad, mağaza listesi.

## Her faz için kural
1. Plan notu güncellenir. 2. Ajan görevleri ayrık dosyalarla verilir ([[06 Ajan Görev Tahtası]]). 3. Çıktı testle ve görselle doğrulanır. 4. Günlüğe yazılır. 5. Commit + push + PC pull.
