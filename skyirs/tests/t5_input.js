'use strict';
// (5) Xbox uyumu & girdi: gamepaddisconnected, Start/duraklat, visibilitychange, butonlar, dokunmatik, klavye.
// NOT: gerçek kol/tarayıcı olayları test edilemez; burada Gamepad API'nin sahte (mock) hâli kullanılır.
const { createGame, reporter } = require('./harness');
const R = reporter('t5_input');
const BTN = { A: 0, B: 1, X: 2, Y: 3, LB: 4, RB: 5, LT: 6, RT: 7, VIEW: 8, START: 9, UP: 12, DOWN: 13, LEFT: 14, RIGHT: 15 };
const press = (g, btns, axes, n = 1) => { g.pads = [g.padOf(btns, axes)]; g.frames(n); };
const rel = (g, n = 1) => { g.pads = [g.padOf([], [0, 0])]; g.frames(n); };

// --- menü: LB/RB, D-pad, A ile başlama
{
  const g = createGame(), S = g.S; g.pads = [g.padOf([])]; g.frames(2); const s0 = S.sel;
  press(g, [BTN.RB]); rel(g); R.check('menü: RB sonraki uçak', S.sel === (s0 + 1) % 7, 'sel=' + S.sel);
  press(g, [BTN.LB]); rel(g); R.check('menü: LB önceki uçak', S.sel === s0, 'sel=' + S.sel);
  press(g, [BTN.RIGHT]); rel(g); R.check('menü: D-pad sağ → sonraki uçak', S.sel === (s0 + 1) % 7, 'sel=' + S.sel);
  press(g, [BTN.LEFT]); rel(g); press(g, [BTN.LEFT]); rel(g); R.check('menü: D-pad sol (2×) → geri sarma (7 uçak, 0 → 6)', S.sel === (s0 + 6) % 7, 'sel=' + S.sel);
  press(g, [BTN.RB], null, 30); R.check('menü: RB basılı tutmak tek seferlik (kenar tetikli)', S.sel === (s0 + 6 + 1) % 7, 'sel=' + S.sel); rel(g);
  press(g, [BTN.A]); R.check('menü: A → oyun başlar', S.scene === 'play', S.scene); rel(g);
  g.frames(3);
}
// --- oyun içi: hareket, ateş, Start duraklat/devam, View müzik
{
  const g = createGame(); g.pads = [g.padOf([])]; g.begin(0); const S = g.S, P = S.player; rel(g, 100); // koruma süresi geç
  const x0 = P.x; press(g, [BTN.RIGHT], null, 10); R.check('D-pad sağ → oyuncu sağa gider', P.x > x0 + 10, `Δx=${(P.x - x0).toFixed(1)}`);
  const y0 = P.y; press(g, [BTN.UP], null, 10); R.check('D-pad yukarı → oyuncu yukarı', P.y < y0 - 10, `Δy=${(P.y - y0).toFixed(1)}`);
  press(g, [BTN.LEFT, BTN.DOWN], null, 10); rel(g);
  const x1 = P.x; press(g, [], [-1, 0], 10); R.check('sol analog çubuk sola', P.x < x1 - 10, `Δx=${(P.x - x1).toFixed(1)}`);
  // analog kademe
  const ga = createGame(); ga.pads = [ga.padOf([])]; ga.begin(0); ga.pads = [ga.padOf([], [0, 0])]; ga.frames(5);
  const xa = ga.S.player.x; ga.pads = [ga.padOf([], [0.3, 0])]; ga.frames(10); const d03 = ga.S.player.x - xa;
  const gb = createGame(); gb.pads = [gb.padOf([])]; gb.begin(0); gb.pads = [gb.padOf([], [0, 0])]; gb.frames(5);
  const xb = gb.S.player.x; gb.pads = [gb.padOf([], [1, 0])]; gb.frames(10); const d10 = gb.S.player.x - xb;
  if (Math.abs(d03 - d10) < 0.5) R.warn(`analog çubuk kademesiz: eksen 0.3 → ${d03.toFixed(1)}px, eksen 1.0 → ${d10.toFixed(1)}px/10 kare (eşik üstü her değer tam hız; updatePlay'deki analog kolu hiç çalışmaz çünkü pollPads l/r/u/d'yi eşikle zaten true yapar)`);
  else R.info(`analog kademe var: 0.3→${d03.toFixed(1)}px, 1.0→${d10.toFixed(1)}px`);
  const dz = createGame(); dz.pads = [dz.padOf([])]; dz.begin(0); const xd = dz.S.player.x; dz.pads = [dz.padOf([], [0.2, 0.2])]; dz.frames(10);
  R.check('ölü bölge: eksen 0.2 hareket ettirmez', dz.S.player.x === xd && dz.S.player.y === dz.S.player.y, `Δx=${dz.S.player.x - xd}`);
  rel(g, 2); P.inv = 0; const b0 = S.bullets.length;
  press(g, [BTN.A], null, 3); R.check('A basılı → ateş', S.bullets.length > b0, 'mermi=' + S.bullets.length); rel(g, 100);
  S.bullets = []; P.cd = 0; press(g, [BTN.RT], null, 2); R.check('RT (buton 7) → ateş', S.bullets.length > 0, 'mermi=' + S.bullets.length); rel(g, 100);
  // Start → duraklat, tekrar Start → devam
  const t0 = S.t; press(g, [BTN.START]); rel(g); R.check('Start → duraklatıldı', S.scene === 'paused', S.scene);
  g.frames(60); R.check('duraklatmada oyun zamanı ilerlemez', S.t === t0 + 0 || S.t === t0 + 1, `S.t ${t0}→${S.t}`);
  const ex = S.enemies.map(e => e.y).join(); g.frames(30); R.check('duraklatmada düşmanlar donuk', S.enemies.map(e => e.y).join() === ex);
  press(g, [BTN.START]); rel(g); R.check('Start (tekrar) → devam', S.scene === 'play', S.scene);
  press(g, [BTN.START]); rel(g); press(g, [BTN.A]); rel(g); R.check('duraklatmada A → devam', S.scene === 'play', S.scene);
  press(g, [BTN.START], null, 120); rel(g); R.check('Start basılı tutmak sürekli açıp kapamaz (kenar tetikli)', S.scene === 'paused', S.scene); press(g, [BTN.START]); rel(g);
  // View → müzik
  const m0 = g.T.Aud.musicOn; press(g, [BTN.VIEW]); rel(g);
  R.check('View → müzik kapanır (Aud.musicOn, mus.gain=0)', g.T.Aud.musicOn === !m0 && g.T.Aud.mus.gain.value === 0, `musicOn=${g.T.Aud.musicOn} gain=${g.T.Aud.mus.gain.value}`);
  press(g, [BTN.VIEW]); rel(g); R.check('View tekrar → müzik açılır', g.T.Aud.musicOn === m0 && g.T.Aud.mus.gain.value > 0);
  // Müzik kapalıyken müzik düğümü planlanmamalı
  press(g, [BTN.VIEW]); rel(g); const n0 = g.nodes.length; g.frames(120); const grow = g.nodes.length - n0;
  press(g, [BTN.VIEW]); rel(g);
  R.info('müzik kapalıyken 120 karede yeni ses düğümü: ' + grow + ' (yalnız sfx beklenir)');
}
// --- kol kopması
{
  const g = createGame(); g.pads = [g.padOf([])]; g.begin(0); const S = g.S; g.frames(5);
  g.pads = [null]; g.emitWin('gamepaddisconnected', { gamepad: {} });
  R.check('oyun sırasında gamepaddisconnected → duraklat', S.scene === 'paused', S.scene);
  g.frames(10); R.check('kol yokken duraklama sürer (otomatik devam etmez)', S.scene === 'paused');
  g.tap('p'); g.frame(); R.check('klavye P ile devam edilebilir', S.scene === 'play', S.scene);
  const gm = createGame(); gm.emitWin('gamepaddisconnected', {}); R.check('menüde kol kopması: sahne değişmez/çökmez', gm.S.scene === 'menu');
  // getGamepads null / throw
  const gn = createGame(); gn.win.navigator.getGamepads = () => null; let ok = true; try { gn.frames(5); } catch (e) { ok = false; } R.check('getGamepads() null döndürürse çökmez', ok);
  const gt = createGame(); gt.win.navigator.getGamepads = () => { throw new Error('x'); }; ok = true; try { gt.frames(5); } catch (e) { ok = false; } R.check('getGamepads() hata fırlatırsa çökmez', ok);
  const gc = createGame(); gc.pads = [{ connected: false, axes: [1, 0], buttons: [] }, gc.padOf([BTN.RB])]; gc.frames(2); R.check('bağlı olmayan pad atlanır, 2. pad kullanılır', gc.S.sel === 1, 'sel=' + gc.S.sel);
  const gv = createGame(); gv.pads = [{ connected: true, axes: [], buttons: [{ value: 1 }, , ] }]; ok = true; try { gv.frames(3); } catch (e) { ok = false; } R.check('eksik/kısmi buton-eksen dizisi çökmez', ok);
}
// --- görünürlük / blur
{
  const g = createGame(); g.begin(0); const S = g.S; g.frames(5);
  g.doc.hidden = true; g.emitDoc('visibilitychange'); R.check('visibilitychange (gizli) → duraklat', S.scene === 'paused', S.scene);
  R.check('gizliyken AudioContext.suspend çağrıldı', g.acSuspend >= 1, 'suspend=' + g.acSuspend);
  g.doc.hidden = false; g.emitDoc('visibilitychange'); R.check('görünür olunca AudioContext.resume çağrıldı', g.acResume >= 1, 'resume=' + g.acResume);
  R.check('görünür olunca otomatik devam ETMEZ (kullanıcı Start ile devam eder)', S.scene === 'paused');
  g.tap('Escape'); g.frame(); R.check('Esc ile devam', S.scene === 'play', S.scene);
  g.emitWin('blur'); R.check('pencere blur → duraklat', S.scene === 'paused', S.scene);
  g.tap('p'); g.frame();
  // gizliyken menüde/oyun sonunda: çökme yok
  const m = createGame(); m.doc.hidden = true; let ok = true; try { m.emitDoc('visibilitychange'); } catch (e) { ok = false; } R.check('menüde gizlenme çökmez', ok && m.S.scene === 'menu');
  // rAF fixed-step: 1 sn gerçek zaman ≈ 60 güncelleme
  const r = createGame(); r.begin(0); const f = r.rafCb; r.S.player.inv = 1e9; let t = 1000; f(t); const f0 = r.S.frame;
  for (let i = 0; i < 60; i++) { t += 1000 / 60; r.rafCb(t); }
  R.check('rAF: 60 Hz sabit adım — 1 sn ≈ 60 güncelleme', Math.abs(r.S.frame - f0 - 60) <= 2, 'güncelleme=' + (r.S.frame - f0));
  const f1 = r.S.frame; t += 5000; r.rafCb(t); R.check('rAF: 5 sn takılma → en çok 5 adım yetişir (spiral yok)', r.S.frame - f1 <= 6, 'adım=' + (r.S.frame - f1));
  const f2 = r.S.frame; let t2 = t; for (let i = 0; i < 120; i++) { t2 += 8.33; r.rafCb(t2); } R.check('rAF: 120 Hz ekranda da ≈60 güncelleme/sn', Math.abs(r.S.frame - f2 - 60) <= 3, 'güncelleme(1sn)=' + (r.S.frame - f2));
}
// --- klavye
{
  const g = createGame(), S = g.S;
  g.tap('ArrowRight'); g.frame(); R.check('klavye: → menüde sonraki uçak', S.sel === 1, 'sel=' + S.sel);
  g.tap('ArrowLeft'); g.frame(); R.check('klavye: ← önceki uçak', S.sel === 0);
  g.tap(' '); g.frame(); R.check('klavye: Boşluk menüde başlatır', S.scene === 'play', S.scene);
  g.frames(100); const P = S.player, x0 = P.x;
  g.key('ArrowRight'); g.frames(10); R.check('klavye: → oyuncu sağa', P.x > x0 + 10, 'Δx=' + (P.x - x0).toFixed(1)); g.key('ArrowRight', false);
  const y0 = P.y; g.key('w'); g.frames(10); R.check('klavye: W yukarı', P.y < y0 - 10); g.key('w', false);
  const xa = P.x; g.key('a'); g.frames(10); R.check('klavye: A sola (menüdeki A ile karışmaz)', P.x < xa - 10); g.key('a', false);
  S.bullets = []; P.cd = 0; g.key(' '); g.frames(3); R.check('klavye: Boşluk basılı → ateş', S.bullets.length > 0); g.key(' ', false);
  const b = S.bullets.length; g.frames(3); g.key(' ', false); S.bullets = []; g.frames(30); R.check('Boşluk bırakılınca ateş durur', S.bullets.length === 0, 'mermi=' + S.bullets.length);
  g.tap('p'); g.frame(); R.check('klavye: P duraklat', S.scene === 'paused'); g.tap('p'); g.frame(); R.check('klavye: P devam', S.scene === 'play');
  const m0 = g.T.Aud.musicOn; g.tap('m'); g.frame(); R.check('klavye: M müzik aç/kapa', g.T.Aud.musicOn === !m0); g.tap('m'); g.frame();
  g.key('ArrowDown'); g.key('ArrowRight'); const px = P.x, py = P.y; g.frames(10); const dd = Math.hypot(P.x - px, P.y - py);
  R.check('çapraz hareket normalize (≤ tek eksen hızı × 10 × 1.01)', dd <= P.spd * 10 * 1.01 + 0.01, `mesafe=${dd.toFixed(1)} limit=${(P.spd * 10).toFixed(1)}`); g.key('ArrowDown', false); g.key('ArrowRight', false);
  // sınırlar
  g.key('ArrowLeft'); g.frames(200); R.check('sol sınır: x ≥ 10', P.x >= 10 && P.x <= 11 + P.spd, 'x=' + P.x); g.key('ArrowLeft', false);
  g.key('ArrowUp'); g.frames(200); R.check('üst sınır: y ≥ 12', P.y >= 12, 'y=' + P.y); g.key('ArrowUp', false);
  g.key('ArrowDown'); g.key('ArrowRight'); g.frames(300); R.check('alt/sağ sınır içinde', P.y <= 226 && P.x <= 310, `x=${P.x} y=${P.y}`); g.key('ArrowDown', false); g.key('ArrowRight', false);
  // takılı tuş: pencere odağı kaybı → keyup gelmez
  const h = createGame(); h.begin(0); h.frames(100); const Q = h.S.player; h.key('ArrowLeft'); h.frames(3);
  h.emitWin('blur'); // tarayıcı blur'da keyup göndermez
  h.tap('p'); h.frames(1); const qx = Q.x; h.frames(20);
  R.check('blur sonrası takılı tuş yok (basılı tuş devam sonrası kendiliğinden hareket ettirmemeli)', Math.abs(Q.x - qx) < 0.5, `devamdan sonra Δx=${(Q.x - qx).toFixed(1)} (IN.kb.l=${h.IN.kb.l})`);
}
// --- dokunmatik
{
  const g = createGame(), S = g.S;
  g.emitCanvas('pointerdown', g.px(30, 100)); g.frame(); R.check('dokunma: sol 1/3 → önceki uçak', S.sel === 6, 'sel=' + S.sel);
  g.emitCanvas('pointerdown', g.px(300, 100)); g.frame(); g.emitCanvas('pointerdown', g.px(300, 100)); g.frame(); R.check('dokunma: sağ 1/3 → sonraki uçak', S.sel === 1, 'sel=' + S.sel);
  g.emitCanvas('pointerdown', g.px(160, 100)); g.frame(); R.check('dokunma: orta → başlat', S.scene === 'play', S.scene);
  g.frames(100); const P = S.player; P.inv = 1e9;
  g.emitCanvas('pointerdown', g.px(160, 150)); R.check('dokunma: basılı → ateş (IN.touch)', g.IN.touch === true);
  const x0 = P.x, y0 = P.y; g.emitCanvas('pointermove', g.px(190, 130)); g.frame();
  R.check('sürükleme oyuncuyu kaydırır (göreli)', Math.abs(P.x - x0 - 30) < 2 && Math.abs(P.y - y0 + 20) < 2, `Δ=(${(P.x - x0).toFixed(1)},${(P.y - y0).toFixed(1)}) beklenen (30,-20)`);
  S.bullets = []; P.cd = 0; g.frames(5); R.check('dokunma sırasında otomatik ateş', S.bullets.length > 0);
  g.emitCanvas('pointerup'); R.check('parmak kalkınca ateş durur', g.IN.touch === false);
  g.emitCanvas('pointermove', g.px(100, 100)); const x2 = P.x; g.frame(); R.check('parmak kalktıktan sonra pointermove etkisiz', P.x === x2);
  g.emitCanvas('pointerdown', g.px(310, 4)); g.frame(); R.check('sağ üst köşe dokunma → duraklat', S.scene === 'paused', S.scene);
  g.emitCanvas('pointerdown', g.px(160, 120)); g.frame(); R.check('duraklatmada dokunma → devam', S.scene === 'play', S.scene);
  g.emitCanvas('pointercancel'); R.check('pointercancel ateşi bırakır', g.IN.touch === false);
}
// --- gamepad girişi sahne geçişlerinde (bölüm sonu A ile geçilir)
{
  const g = createGame(); g.pads = [g.padOf([])]; g.begin(0); const S = g.S; g.frames(3);
  g.T.levelComplete(); g.frames(1); R.check('levelend: sahne', S.scene === 'levelend');
  press(g, [BTN.A]); rel(g); R.check('levelend: A → sonraki bölüm', S.scene === 'play' && S.levelIdx === 1, S.scene + ' L' + S.levelIdx);
  S.player.inv = 0; S.continues = 0; g.T.hurt(1e6); R.check('game over sahnesi', S.scene === 'gameover');
  press(g, [BTN.START]); rel(g); R.check('game over: Start → menü', S.scene === 'menu', S.scene);
}
R.info('SINIRLAMA: gerçek Xbox kolu, titreşim motoru (vibrationActuator), gerçek tarayıcı odak/görünürlük olayları ve gerçek dokunmatik ekran bu ortamda test EDİLEMEZ; yalnız sahte nesnelerle mantık doğrulandı.');
R.done();
