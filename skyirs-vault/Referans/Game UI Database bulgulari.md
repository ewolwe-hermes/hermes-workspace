---
etiketler: [referans, arayuz, ui]
tarih: 2026-12-17
---
# Game UI Database bulguları

Kaynak: [Game UI Database](https://www.gameuidatabase.com/) (Edd Coates). Bağlantılı notlar: [[02 Dünya ve Haritalar]], [[Harita ritim onerisi]], [[Raptor bolum yapisi]].

## Erişim durumu (dürüst not)
- Site JS ağırlıklı; `web_extract` yalnızca sayfa iskeletini ve oyun adı listelerini döndürdü. Görsellerin kendisi okunamadı, bu yüzden **tek tek shmup ekranı doğrulanmadı**. Aşağıdakiler kategori yapısı ve etiketlerden çıkarılan bulgulardır.
- Site kuralı: içerik yapay zekâ varlık üretimi / makine öğrenmesi için kullanılamaz. Bu projede **hiçbir görsel kopyalanmaz veya modele verilmez**; yalnızca düzen fikirleri not edildi.
- Sitenin ana sayfası ~1.489 oyun, ~61.500 ekran listeliyor.

## Faydalı kategori sayfaları
- Seviye seçimi: [Stage/Level Select](https://www.gameuidatabase.com/index.php?scrn=42) ("harita ya da liste olarak sunulan seçim menüsü").
- Harita biçimli seviye seçimi: [Level Select: World Map](https://www.gameuidatabase.com/index.php?scrn=6).
- HUD: [All Gameplay & HUD Screens](https://www.gameuidatabase.com/index.php?set=0&tag=6&scrn=904).
- Filtreler: Genre (Shooter), Camera (Top-Down), Aesthetic (Pixel/Retro). Top-Down + Shooter etiketli örnek: [Hotline Miami 2](https://www.gameuidatabase.com/gameData.php?id=70) (Stage/Level Select, Stage Intro, Failure & Game Over, Scoring & Combos ekranları var). Dikey shmup'a en yakın aranacak adlar: Galak-Z (siteye kayıtlı), Jets'n'Guns, Sky Force (kayıt durumu doğrulanmadı).
- Ek shmup başlangıç menüsü referansı: [r/shmupdev iş parçacığı](https://www.reddit.com/r/shmupdev/comments/14gddpd/shmup_front_end_uiux_design_reference/) (16 oyunun menü videosu).

## Ekran türlerine göre tasarım çıkarımları (genel örüntüler)
| Ekran | Örüntü | Skyirs için öneri |
|---|---|---|
| Harita / seviye seçimi | Dünya haritası üstünde düğüm; kilitli düğümler soluk; seçili düğümde kısa özet paneli | 6 bölge düğümü, kilit/yıldız durumu, seçilince `briefings.json` özeti |
| Hangar / mağaza | Sol liste, sağ detay + karşılaştırma; para ve toplam her yerde görünür | Raptor'daki gibi "hangar → tedarik odası → göreve çık" üç seçenek |
| HUD | Kenarda minimal: can/kalkan, silah, skor, ilerleme; merkez boş | Alt kenar kalkan+silah, üst kenar skor, ince bölüm ilerleme çubuğu |
| Bölüm sonu | Skor dökümü: vurulan hedef %, bonus, kazanılan para, sonraki adım düğmesi | Yer hedefi %'si ve para toplamı, "Hangara dön" birincil düğme |

## Notlar
- Okunabilirlik: dikey ekranda parmak/başparmak bölgesi alt yarı; HUD üst kenarda sade tutulmalı.
- Renk körlüğü filtresi site araçlarında var; kendi HUD'umuzu da protanopi/deuteranopi için denemek mantıklı.
