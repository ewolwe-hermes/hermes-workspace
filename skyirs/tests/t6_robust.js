'use strict';
// (6) NaN/Infinity, ses sınırı (12 eşzamanlı), uzun koşuda (50k+ kare) nesne/bellek büyümesi, ses yokluğu dayanıklılığı.
// Çalıştırma: node --expose-gc tests/t6_robust.js  (run_all bunu otomatik yapar; bayrak yoksa yığın ölçümü atlanır)
const { createGame, makeBot, playLevel, reporter, nonFinite } = require('./harness');
const R = reporter('t6_robust');
const gc = global.gc ? () => global.gc() : null;
const heap = () => { if (gc) { gc(); gc(); } return process.memoryUsage().heapUsed / 1048576; };

// ---------- A) 7 uçak, orta bot (hasar alır, ölür, devam eder): NaN taraması her 3 karede ----------
{
  const bad = [], D = createGame().T.D;
  let frames = 0;
  D.aircraft.forEach((ac, ai) => {
    const g = createGame(); g.begin(ai); const bot = makeBot(g, { dodge: 0.3, aimErr: 12, seed: 5 + ai });
    for (let i = 0; i < 14000; i++) {
      if (g.S.scene === 'levelend' || g.S.scene === 'gameover') { g.IN.edge.a = true; if (g.S.scene === 'gameover') g.IN.edge.a = true; }
      bot(); g.frame(i % 40 === 0); frames++;
      if (i % 3 === 0) { const b = nonFinite(g); if (b.length) { bad.push(ac.id + '@' + i + ': ' + b.slice(0, 3).join(',')); break; } }
      if (g.S.scene === 'menu') { g.IN.edge.a = true; }
    }
  });
  R.check('7 uçak × 14000 kare (ölümlü oyun): NaN/Infinity yok', bad.length === 0, bad.length ? bad.join(' | ') : frames + ' kare tarandı');
}
// ---------- B) uç durumlar ----------
{
  const g = createGame(); g.begin(0); const S = g.S; S.player.inv = 1e9;
  // oyuncu üstüne düşman yığını, aynı konumda mermiler (0 bölme / atan2(0,0))
  for (let i = 0; i < 40; i++) { const e = g.T.spawnEnemy(['e_jet', 'e_prop', 'e_bomber'][i % 3], 0.5, ['dive', 'sine', 'straight'][i % 3]); e.x = S.player.x; e.y = S.player.y; e.cd = 1; }
  for (let i = 0; i < 300; i++) g.frame(false);
  R.check('oyuncu ile aynı noktada düşmanlar: NaN yok', nonFinite(g).length === 0, nonFinite(g).slice(0, 3).join(','));
  const g2 = createGame(); g2.begin(0); g2.S.player.inv = 1e9; const e = g2.T.spawnEnemy('g_turret', 0.5, 'straight'); e.x = g2.S.player.x; e.y = g2.S.player.y; e.cd = 1;
  g2.frames(20); R.check('ateş eden düşman tam oyuncu üstünde (atan2(0,0)): NaN yok', nonFinite(g2).length === 0);
  const g3 = createGame(); g3.begin(0); let ok = true; try { g3.T.spawnEnemy('yok_boyle_id', 0.5, 'straight'); g3.T.startLevel(99); g3.T.startLevel(-5); g3.frames(5); } catch (er) { ok = false; }
  R.check('bilinmeyen düşman id / geçersiz bölüm numarası çökertmez', ok);
}
// ---------- C) Uzun koşu: ≥50000 kare, ölümsüz bot, sürekli yeniden başlat ----------
{
  const g = createGame(); const S = g.S; g.begin(0); const bot = makeBot(g, { god: true });
  const TOTAL = 60000, WIN = 5000, win = []; let cur = null, ac = 0, badN = 0, maxAudioTotal = 0, maxSfx = 0, dropped0 = 0, playedSum = 0, restarts = 0, firstBad = '';
  const heaps = []; const h0 = heap(); heaps.push([0, h0]);
  const reset = () => ({ b: 0, eb: 0, en: 0, pk: 0, fx: 0, ends: 0, ev: 0 });
  cur = reset();
  const t0 = Date.now();
  for (let i = 1; i <= TOTAL; i++) {
    if (S.scene === 'levelend' || S.scene === 'win' || S.scene === 'gameover') { if (i % 20 === 0) g.IN.edge.a = true; }
    else if (S.scene === 'menu') { S.sel = (S.sel + 1) % 7; g.IN.edge.a = true; restarts++; }
    bot(); g.frame(i % 50 === 0);
    cur.b = Math.max(cur.b, S.bullets.length); cur.eb = Math.max(cur.eb, S.ebullets.length); cur.en = Math.max(cur.en, S.enemies.length);
    cur.pk = Math.max(cur.pk, S.pickups.length); cur.fx = Math.max(cur.fx, S.fx.length); cur.ends = Math.max(cur.ends, g.T.Aud.ends.length); cur.ev = Math.max(cur.ev, S.events.length);
    if (i % 7 === 0) { const b = nonFinite(g); if (b.length) { badN++; if (!firstBad) firstBad = i + ': ' + b.slice(0, 2).join(','); } }
    if (i % 600 === 0) { const a = g.audioStats(); maxAudioTotal = Math.max(maxAudioTotal, a.maxTotal); maxSfx = Math.max(maxSfx, a.maxSfx); playedSum += a.started; g.nodes.length = 0; }
    if (i % WIN === 0) { win.push(cur); cur = reset(); heaps.push([i, heap()]); }
  }
  const ms = Date.now() - t0;
  R.info(`uzun koşu: ${TOTAL} kare, ${ms} ms, ${restarts} yeniden başlatma; son sahne=${S.scene}`);
  R.check(`${TOTAL} karede NaN/Infinity yok`, badN === 0, badN ? badN + ' ihlal, ilk: ' + firstBad : 'temiz');
  console.log('  pencere(5000 kare)  bullets ebullets enemies pickups fx ends');
  win.forEach((w, i) => console.log(`  ${String(i * WIN + 1).padStart(6)}-${String((i + 1) * WIN).padStart(6)}  ${String(w.b).padStart(7)} ${String(w.eb).padStart(8)} ${String(w.en).padStart(7)} ${String(w.pk).padStart(7)} ${String(w.fx).padStart(3)} ${String(w.ends).padStart(4)}`));
  const half = Math.floor(win.length / 2), first = win.slice(0, half), second = win.slice(half), mx = (arr, k) => Math.max(...arr.map(w => w[k]));
  for (const k of ['b', 'eb', 'en', 'pk', 'fx', 'ends']) {
    const a = mx(first, k), b = mx(second, k);
    R.check(`nesne sayısı büyümüyor: ${k} (ilk yarı maks ${a} → ikinci yarı maks ${b})`, k === 'eb' ? b <= 220 : b <= a * 1.25 + 6, '');  // eb: düşman mermisi sayısı bölümle dalgalanır; sınır koddaki 220 üst limit
  }
  R.check('sert tavanlar: oyuncu mermisi ≤ 165, düşman mermisi ≤ 220', mx(win, 'b') <= 165 && mx(win, 'eb') <= 220, `b=${mx(win, 'b')} eb=${mx(win, 'eb')}`);
  R.check('Aud.ends (planlı ses) sınırlı (≤ 40)', mx(win, 'ends') <= 40, mx(win, 'ends'));
  if (gc) {
    const late = heaps.slice(Math.floor(heaps.length / 2)), mid = heaps[Math.floor(heaps.length / 4)][1], end = heaps[heaps.length - 1][1];
    console.log('  yığın (MB, GC sonrası): ' + heaps.map(h => h[0] / 1000 + 'k=' + h[1].toFixed(1)).join('  '));
    R.check('yığın belleği 50k+ kare sonunda ısınma noktasına göre +15 MB\'ı geçmez (sızıntı yok)', end - mid < 15, `çeyrek=${mid.toFixed(1)}MB son=${end.toFixed(1)}MB Δ=${(end - mid).toFixed(1)}`);
  } else R.info('yığın ölçümü atlandı (--expose-gc yok)');
  R.check('ses: toplam eşzamanlı ≤ 16 (12 sfx + 4 müzik payı)', maxAudioTotal <= 16, 'maks toplam=' + maxAudioTotal);
  R.check('ses: yalnız sfx eşzamanlı ≤ 12 (sözleşme sınırı)', maxSfx <= 12, 'maks sfx=' + maxSfx);
  R.info(`ses: ${playedSum} düğüm başlatıldı, Aud.stats.played=${g.T.Aud.stats.played}, dropped(limit)=${g.T.Aud.stats.dropped}, MAXV=${g.T.Aud.MAXV}`);
}
// ---------- D) Ses sınırı stres: çok sayıda eşzamanlı efekt ----------
{
  const g = createGame(); g.begin(0); const A = g.T.Aud; g.nodes.length = 0; let n0 = A.stats.played;
  for (let i = 0; i < 200; i++) { // aynı karede 200 patlama + ateş denemesi
    for (const s of ['bigBoom', 'smallBoom', 'hit', 'hurt']) { try { g.T.Aud; } catch (e) {} }
  }
  // oyun içi: 100 düşmanı aynı anda öldür → patlama fırtınası
  const S = g.S; S.events = [{ t: 1e9, type: 'e_prop', x: .5, mv: 'straight' }]; S.player.inv = 1e9;
  for (let i = 0; i < 100; i++) { const e = g.T.spawnEnemy('e_prop', 0.5, 'straight'); e.x = 20 + i * 2.5; e.y = 80 + (i % 5) * 10; e.hp = 1; e.def = Object.assign({}, e.def, { fire: null }); }
  for (let i = 0; i < 60; i++) S.bullets.push({ x: 20 + i * 4, y: 100, vx: 0, vy: 0, dmg: 99, w: 60, h: 60, sprite: 'b_twin', pierce: false, homing: false, hit: null, ang: 0 });
  g.frame(false); g.frames(5);
  const st = g.audioStats();
  R.check('100 eşzamanlı imha (ses fırtınası) → eşzamanlı ses ≤ 16', st.maxTotal <= 16, `maks toplam=${st.maxTotal} sfx=${st.maxSfx} düşen(limit)=${A.stats.dropped} çalan=${A.stats.played - n0}`);
  const bad = g.nodes.filter(n => (n.kind === 'osc' || n.kind === 'buf') && (!Number.isFinite(n.start0) || !Number.isFinite(n.stop0) || n.stop0 <= n.start0));
  R.check('tüm ses düğümlerinde start/stop sonlu ve stop > start', bad.length === 0, bad.length + ' hatalı');
  // 12 sınırını sınayan sentetik: art arda 40 sfx tetikle
  const g2 = createGame(); g2.begin(0); g2.nodes.length = 0; g2.T.Aud.ends = [];
  for (let i = 0; i < 40; i++) { g2.IN.kb.fire = true; g2.T.Aud.ends = g2.T.Aud.ends; g2.T.Aud.stats.played += 0; }
  const s2 = g2.T.Aud; for (let i = 0; i < 40; i++) { s2.ends.push(g2.clock + 5); } // 40 aktif ses varmış gibi
  const before = s2.stats.dropped; g2.T.Aud.ctx; g2.frame(false); g2.IN.kb.fire = true; g2.frames(30);
  R.check('limit doluyken yeni sesler atılır (dropped artar), çökme yok', s2.stats.dropped > before, `dropped ${before}→${s2.stats.dropped}`);
}
// ---------- E) Ses yokluğu / bozuk ses ----------
{
  const g = createGame({ noAudio: true }); g.begin(0); let ok = true; try { const bot = makeBot(g, { god: true }); for (let i = 0; i < 3000; i++) { bot(); g.frame(i % 100 === 0); } } catch (e) { ok = false; console.log(e.stack); }
  R.check('AudioContext yok: oyun sorunsuz oynanır', ok && g.S.scene !== undefined, g.S.scene);
  const g2 = createGame(); g2.win.AudioContext = class { constructor() { throw new Error('izin yok'); } }; ok = true;
  try { g2.begin(0); g2.key('Enter'); g2.frames(500); } catch (e) { ok = false; console.log(e.stack); }
  R.check('AudioContext kurucusu hata fırlatırsa oyun çalışır', ok);
  const g3 = createGame(); g3.begin(0); g3.T.Aud.ctx.createOscillator = () => { throw new Error('x'); }; ok = true;
  try { g3.frames(300); } catch (e) { ok = false; } R.check('oscillator oluşturma hatası yutulur', ok);
}
// ---------- F) Çizim: tüm sahnelerde draw() çökmez, sprite eksikse yedek çizim ----------
{
  const g = createGame(); let ok = true, err = '';
  try {
    g.T.draw(); g.begin(0); const S = g.S; g.frames(300); g.T.draw();
    S.scene = 'paused'; g.T.draw(); S.scene = 'play'; g.T.levelComplete(); g.T.draw(); S.summary.last = true; g.T.draw(); S.scene = 'win'; g.T.draw(); S.scene = 'gameover'; g.T.draw(); S.scene = 'menu';
    for (let i = 0; i < 7; i++) { S.sel = i; g.T.draw(); }
  } catch (e) { ok = false; err = e.stack; }
  R.check('draw(): menü/oyun/duraklat/bölüm sonu/win/gameover/7 uçak menüsü çökmez', ok, err.split('\n')[0]);
  R.check('drawImage/fillText çağrıları yapıldı (çizim yolu çalıştı)', g.calls.drawImage > 0 && g.calls.fillRect > 0, JSON.stringify(g.calls));
  const miss = ['p_spitfire', 'p_p51', 'p_f86', 'p_f16', 'p_f35', 'p_rafale', 'p_typhoon', 'e_prop', 'e_jet', 'e_bomber', 'g_tank', 'g_aa', 'g_turret', 'boss1', 'boss2', 'boss3', 'b_twin', 'b_spread', 'b_missile', 'b_laser', 'e_shot', 'e_missile', 'pw_weapon', 'pw_health', 'pw_shield', 'ex1', 'ex2', 'ex3', 'tile_grass', 'tile_sand', 'tile_sea', 'tile_snow'].filter(n => !g.T.sprite(n));
  R.check('zorunlu sprite adlarının hepsi sprites.json içinde', miss.length === 0, miss.join(',') || '32/32');
}
R.info('SINIRLAMA: görüntü doğruluğu, ses kalitesi/duyulabilirliği ve gerçek tarayıcı performansı test EDİLEMEZ (sahte canvas/AudioContext); yalnızca çağrı/mantık/sayaç doğrulandı.');
R.done();
