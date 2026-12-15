> **Güncel durum:** BUG-1 (odak kaybında takılı tuş) ve BUG-2 (analog çubuk kademesiz) düzeltildi. Aşağıdaki can ve bölüm süresi sayıları yumuşatılmış eğriden ÖNCEKİ ölçümlerdir (boss2/boss3 canı artık 850/1100).

# Skyirs – test bulguları (tests/ altındaki Node testlerinden)

Kaynak dosyalara (index.template.html, data/) dokunulmadı. Tekrar: `node tests/run_all.js` (tam günlük: tests/last_run.log).
Test edilen dosya: index.html (gömülü veri == data/*.json doğrulandı, t1).

## Sonuç: smoke_dev.js hatası = TEST KARE BÜTÇESİ, oyun hatası değil
- Ölümsüz nişancı botla tam oyun (6 bölüm + özet geçişleri) 7 uçakta da biter: 51 337 – 58 305 kare.
  smoke_dev.js ise `for (i<40000)` ile sınırlı → 5. bölümde ("play:4") kesiliyor. Gözlenen "levelend:0..3, play:4" bununla birebir uyumlu.
- Patronlar her bölümde/uçakta ölüyor (t1: 42/42), takılma/stall yok, NaN yok, sahne geçişleri doğru (levelend → win → menu).
- Düzeltme önerisi (tools/smoke_dev.js, test aracı): döngüyü ≥ 80000 kare yap (ya da `S.scene==='win'` görülünce çık).
  Ek: smoke'taki `doc.addEventListener` boş fonksiyon → visibilitychange hiç test edilmiyor (tests/t5 bunu kapsar).

## BUG-1 (düşük-orta) Pencere odağı/sekme kaybında basılı tuş "takılı" kalıyor
- Dosya: index.template.html — `onKey`, `pause()`, `setupDOM` (blur / visibilitychange dinleyicileri)
- Belirti: Sol ok basılıyken pencere blur olur (tarayıcı keyup göndermez) → oyun duraklar; P ile devam edilince `IN.kb.l` hâlâ true, uçak kendiliğinden sola kayar (testte devamdan sonra 20 karede Δx=-54 px) ta ki oyuncu tuşa yeniden basıp bırakana dek.
- Tekrar: `node tests/t5_input.js` → "[FAIL] blur sonrası takılı tuş yok". Elle: ← basılı tut, Alt+Tab, geri dön, P.
- Olası neden: `pause()` ve blur/visibilitychange `IN.kb`'yi temizlemiyor.
- Öneri: `pause()` içinde (ve blur'da) `IN.kb = {}`, `IN.touch = false` yap.

## BUG-2 (düşük, kullanılabilirlik) Analog çubuk kademesiz (dijital gibi)
- Dosya: index.template.html — `pollPads` (l/r/u/d eşikle true yapılıyor) ve `updatePlay` (analog kolu `!dx && !dy` şartıyla)
- Belirti: eksen 0.3 ile 1.0 aynı hızda (10 karede 27 px). `updatePlay`'deki analog dalı hiç çalışmaz (ölü kod).
- Tekrar: `node tests/t5_input.js` → [UYARI] analog çubuk kademesiz.
- Olası neden: pollPads zaten ax>0.25 için `l/r` true döndürüyor, dx ±1 oluyor.
- Öneri: analog yalnız dx/dy'ye (ölü bölge sonrası ölçekli) uygulansın; l/r/u/d yalnız D-pad/klavye için kalsın.

## DENGE ÖLÇÜMLERİ (hata değil; karar için veri) — t4_balance.js
- GDD "bölüm ≈ 90-117 sn" son dalga+patron GELİŞİne kadar tutuyor (medyan 95 sn); patron savaşı üstüne biniyor.
  'Orta' bot (3 tohum × 7 uçak): bölüm medyanları B1=117, B2=148, B3=144, B4=153, B5=199 sn (tüm medyan 142 sn) → hedefin (90-120) üstünde.
- Patron savaşı: medyan 42 sn, 10–248 sn arası; ölümsüz bot ile bile B5/B6 patronları 98–126 sn sürüyor (boss2 1300×2.0, boss3 1800×2.3 can). İyi bot + F-35/F-86 B5'te 370 sn'ye çıktı (füze/hizalama; bot zayıflığı payı var).
- Zorluk eğrisi dik: ortalama alınan hasar B1=65 → B6=415 hp; ölüm/bölüm B1=0.05 → B6=3.2. 'Orta' bot 21 oyunun 0'ını bitirdi (21'inde de game over; ölümler B3'ten itibaren yoğunlaşıyor); 'iyi' bot (dodge 0.9) 7 uçaktan yalnız Typhoon'u bitirdi. Bot insan değildir; yine de B3+ "orta" için sert görünüyor.
- Uçaklar: belirgin aşırı güçlü yok. Orta botta F-16 (hız 5/can 80) puan medyanından %42 düşük (kırılgan, risk-ödül amaçlı olabilir); F-35 en çok hasarı yiyor ama ölüm sayısı benzer. Typhoon iyi botta öne çıktı (tek tohum, gürültü olabilir).
- Silah kimliği erimesi: silah kutusu 3. seviyeden sonra silahı döndürdüğü ve ölümde seviye düştüğü için, 6. bölüme gelindiğinde uçakların silahları birbirine benziyor (uçaklar arası fark fiilen hız/can). GDD "her uçağa farklı silah" planıyla ilgili.

## GÖZLEMLER (hata değil)
- Ses sınırı: sfx eşzamanlı en çok 12 (sözleşmeye uyuyor); müzik +4 pay → toplam ölçümde 12. 60 000 karede 35 743 sesten 3 642'si (%10) limit nedeniyle atıldı — yoğun sahnelerde bazı ateş/patlama sesleri duyulmayabilir.
- Kalkan hasarı emerken `hitTaken` işaretlenmez → "isabetsiz bonus" kalkanla korunur (tasarım kararı olabilir).
- Rekor (`skyirs_hi`) yalnız bölüm sonu / game over'da yazılır; bölüm ortasında sekme kapanırsa o ana kadarki puan kaydolmaz.
- Müzik duraklatmada çalmaya devam ediyor (audioTick duraklatmada da çalışır); yalnız sekme gizlenince ctx.suspend ediliyor.
- Bu ortamda TEST EDİLEMEZ: görüntü/çizim doğruluğu, gerçek ses, gerçek Xbox kolu/titreşim, gerçek dokunmatik, tarayıcı performansı (hepsi sahte nesnelerle yalnız mantık düzeyinde sınandı).
