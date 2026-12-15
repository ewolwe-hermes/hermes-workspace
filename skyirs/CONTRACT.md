# Skyirs – ajanlar arası sözleşme (orijinal oyun)
Dikey kaydırmalı uçak oyunu, tek HTML dosya, Xbox kolu (Gamepad API) uyumlu. Palet: C64 16 renk (index 0-F). Ekran 320x240 iç çözünürlük, 1920x1080'e tamsayı büyütme yok → 4.5x yerine 4x + siyah kenar.

## data/sprites.json  (SANATÇI) — {"isim": ["satır", ...]}  karakter: '.'=saydam, 0-9A-F=palet. Yukarı bakan, üstten görünüm. Satır genişlikleri eşit.
Zorunlu isimler: oyuncu uçakları p_spitfire p_p51 p_f86 p_f16 p_f35 p_rafale p_typhoon (20-24px);
düşman havada e_prop e_jet e_bomber; yerde g_tank g_aa (uçaksavar) g_turret; patronlar boss1 boss2 boss3 (40-56px genişlik);
mermiler b_twin b_spread b_missile b_laser e_shot e_missile; kutular pw_weapon pw_health pw_shield; patlama ex1 ex2 ex3; arka plan karoları tile_grass tile_sand tile_sea tile_snow (16x16).

## data/weapons.json (TASARIMCI) — [{id,name_tr,levels:[{cooldown,damage,speed,bullets:[{dx,angle,sprite}]}]}]
id'ler: twin, spread, missile, laser. Her biri 3 seviye (güçlendirme kutusuyla artar). cooldown=kare (60Hz), speed=px/kare, angle=derece (0=yukarı, +sağ), dx=namlu ofseti px, sprite=sprites.json adı.

## data/aircraft.json (TASARIMCI) — [{id,name,era:"eski"|"gunumuz",year,country,speed(1-5),hp,weapon,sprite,desc_tr}]
Gerçek uçak adları: Spitfire, P-51 Mustang, F-86 Sabre, F-16 Fighting Falcon, F-35 Lightning II, Rafale, Eurofighter Typhoon. id = sprite adındaki p_ sonrası.

## data/enemies.json (TASARIMCI) — [{id,kind:"air"|"ground"|"boss",name_tr,hp,speed,score,sprite,fire:{cooldown,speed,pattern:"aimed"|"straight"|"ring"|"spread3",damage}|null}]
Yerdeki düşmanlar (kind=ground) arka planla birlikte kayar, y'de hareket etmez, yerden ateş eder. id'ler: e_prop e_jet e_bomber g_tank g_aa g_turret boss1 boss2 boss3.

## data/levels.json (TASARIMCI) — [{id,name_tr,tile,scrollSpeed,hpScale,fireScale,waves:[{t,type,x,count,gap,movement:"straight"|"sine"|"dive"}],boss}]
t=bölüm başından kare, x=0..1 yatay konum, type=enemies id, boss=enemies id. En az 5 bölüm; hpScale ve fireScale bölüm ilerledikçe artar. tile=tile_* adı.

## GELİŞTİRİCİ: index.template.html + tools/build.py → data/*.json dosyalarını /*DATA*/ yerine gömerek index.html üretir (bağımlılıksız, pip yok).
Kontroller: sol çubuk/D-pad hareket, A/RT ateş, Start duraklat, View müzik, LB/RB uçak değiştir (menüde), klavye + dokunmatik. 60Hz sabit adım, visibilitychange'de duraklat, kol bağlantısı kopunca duraklat, titreşim. Zorluk: ORTA (can çubuğu var, çarpışma hasar verir, game over var ama 3 devam hakkı).
Test için window.__test = {state, update, ...} dışa aç.

## data/scoring.json (TASARIMCI) — {comboWindow(kare), comboMax, comboStep, killBonus:{air,ground,boss}, noHitLevelBonus, levelClearBonus, pickupScore, medals:[{id,name_tr,minScore}], extraLifeEvery}
Puan: düşman score alanı × kombo çarpanı. Art arda vurunca kombo artar, süre dolunca/hasar alınca sıfırlanır. Bölüm sonunda "isabet almadan" bonusu + özet ekranı (puan, imha, madalya). En yüksek puan localStorage'da (anahtar "skyirs_hi").

## SES (GELİŞTİRİCİ) — tamamen WebAudio ile üretilir, dosya yok, indie/chiptune savaş sesleri:
twin/spread/missile/laser için ayrı ateş sesi, düşman ateşi, patlama (noise burst, küçük/büyük), isabet, güç kutusu, uyarı sireni (patron), bölüm müziği (bölüm başına farklı kısa döngü), menü müziği. Ses seviyesi kısık, çok sesli sınırı (ör. en çok 12 eşzamanlı), View ile müzik kapatma.
