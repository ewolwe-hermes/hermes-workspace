'use strict';
// (3) Puanlama: kombo, comboMax, isabetsiz bonusu, madalya eşikleri, localStorage 'skyirs_hi', ekstra can, kutu puanı.
const { createGame, reporter } = require('./harness');
const R = reporter('t3_scoring');
const near = (a, b) => Math.abs(a - b) < 1e-6;

function fresh(opts) {
  const g = createGame(opts); g.begin(0); const S = g.S;
  S.events = [{ t: 1e9, type: 'e_prop', x: 0.5, mv: 'straight' }]; S.evIdx = 0; S.enemies = []; S.ebullets = [];
  S.player.inv = 1e9; S.player.x = 20; S.player.y = 220; S.banner = ''; S.bannerT = 0;
  return g;
}
// düşmanı oluştur, tek mermiyle öldür; puan farkı döner
function kill(g, type, x = 200, y = 100) {
  const S = g.S, e = g.T.spawnEnemy(type, 0.5, 'straight'); e.x = x; e.y = y; e.cd = 1e9; e.hp = 1; e.def = Object.assign({}, e.def, { fire: null });
  const before = S.score;
  S.bullets.push({ x, y, vx: 0, vy: 0, dmg: 9999, w: 3, h: 8, sprite: 'b_twin', pierce: false, homing: false, hit: null, ang: 0 });
  g.T.update(); g.IN.edge = {};
  return { d: S.score - before, e };
}
const SC = createGame().T.SCO;
R.info('scoring: ' + JSON.stringify({ w: SC.comboWindow, max: SC.comboMax, step: SC.comboStep, kb: SC.killBonus, nohit: SC.noHitLevelBonus, clear: SC.levelClearBonus, pick: SC.pickupScore, life: SC.extraLifeEvery }));

// --- kombo çarpanı artışı
{
  const g = fresh(), S = g.S, mult = [], gains = [];
  for (let i = 1; i <= 20; i++) { const r = kill(g, 'e_prop'); mult.push(g.T.multiplier()); gains.push(r.d); }
  const exp = i => Math.min(SC.comboMax, 1 + i * SC.comboStep); // i. imha sonrası
  R.check('çarpan her imhada +comboStep artar', mult.slice(0, 5).every((m, i) => near(m, exp(i + 1))), 'ilk 5: ' + mult.slice(0, 5).join(', '));
  R.check('puan = düşman puanı × çarpan + killBonus.air', gains.slice(0, 5).every((d, i) => near(d, 100 * exp(i + 1) + SC.killBonus.air)), 'ilk 5: ' + gains.slice(0, 5).join(', '));
  const maxM = Math.max(...mult);
  R.check('çarpan comboMax (×' + SC.comboMax + ') sınırını aşmaz', maxM <= SC.comboMax && near(mult[19], SC.comboMax), 'maks=' + maxM + ', 20. imha=' + mult[19]);
  R.check('sınırda puan sabit (×5 → ' + (100 * 5 + 50) + ')', near(gains[19], 100 * SC.comboMax + SC.killBonus.air), gains[19]);
  R.info('S.combo sayacı sınırsız büyür (20 imha → ' + S.combo + '), yalnız çarpan sınırlı; HUD "(' + S.combo + ')" gösterir');
}
// --- kombo süre dolumu
{
  const g = fresh(), S = g.S; kill(g, 'e_prop'); kill(g, 'e_prop');
  R.check('2 imha → kombo 2', S.combo === 2 && S.comboT === SC.comboWindow, `combo=${S.combo} comboT=${S.comboT}`);
  let n = 0; while (S.combo > 0 && n < 500) { g.T.update(); g.IN.edge = {}; n++; }
  R.check(`kombo ${SC.comboWindow} kare sonra sıfırlanır`, n >= SC.comboWindow - 1 && n <= SC.comboWindow + 1, 'sıfırlanma: ' + n + ' kare sonra');
  const r = kill(g, 'e_prop'); R.check('süre dolduktan sonra çarpan baştan (×1.25)', near(r.d, 125 + 50), r.d);
  // pencere içinde devam
  for (let i = 0; i < SC.comboWindow - 5; i++) { g.T.update(); g.IN.edge = {}; }
  kill(g, 'e_prop'); R.check('pencere içindeki imha kombo sürdürür', S.combo === 2, 'combo=' + S.combo);
}
// --- hasar kombo sıfırlar; kalkan hasar sayılmaz
{
  const g = fresh(), S = g.S; kill(g, 'e_prop'); kill(g, 'e_prop'); kill(g, 'e_prop');
  S.player.inv = 0; g.T.hurt(5);
  R.check('hasar → kombo=0, comboT=0, hitTaken=true', S.combo === 0 && S.comboT === 0 && S.hitTaken === true, `combo=${S.combo} hit=${S.hitTaken}`);
  const g2 = fresh(), S2 = g2.S; kill(g2, 'e_prop'); S2.player.inv = 0; S2.player.shield = 500; g2.T.hurt(5);
  R.info('kalkan varken hasar: kombo=' + S2.combo + ' hitTaken=' + S2.hitTaken + ' (kalkan kombo/isabetsiz bonusunu korur)');
  R.check('kalkan hp düşürmez', S2.player.hp === S2.player.maxHp && S2.player.shield === 0);
}
// --- kill bonusları
{
  const g = fresh(); const a = kill(g, 'g_tank'); g.S.combo = 0; g.S.comboT = 0;
  R.check('yer düşmanı: killBonus.ground', near(a.d, 150 * 1.25 + SC.killBonus.ground), a.d);
  const g2 = fresh(); const b = g2.T.spawnEnemy('boss1', 0.5, 'boss'); b.x = 160; b.y = 60; b.hp = 1; b.cd = 1e9; b.def = Object.assign({}, b.def, { fire: null }); const s0 = g2.S.score;
  g2.S.bullets.push({ x: 160, y: 60, vx: 0, vy: 0, dmg: 99999, w: 3, h: 8, sprite: 'b_twin', pierce: false, homing: false, hit: null, ang: 0 }); g2.T.update();
  R.check('patron: puan×çarpan + killBonus.boss', near(g2.S.score - s0, 5000 * 1.25 + SC.killBonus.boss), g2.S.score - s0);
  R.check('patron ölümü → bossState=3 ve düşman mermileri temizlendi', g2.S.bossState === 3 && g2.S.ebullets.length === 0);
}
// --- bölüm sonu: isabetsiz bonusu + madalya eşikleri
{
  const g = fresh(), S = g.S; S.score = 0; S.hitTaken = false; g.T.levelComplete();
  R.check('isabetsiz bölüm: +levelClear +noHit', S.summary.clearBonus === SC.levelClearBonus && S.summary.noHitBonus === SC.noHitLevelBonus && S.score === SC.levelClearBonus + SC.noHitLevelBonus, JSON.stringify(S.summary));
  const h = fresh(); h.S.score = 0; h.S.hitTaken = true; h.T.levelComplete();
  R.check('isabet alınan bölüm: yalnız levelClear, noHit=0', h.S.summary.noHitBonus === 0 && h.S.score === SC.levelClearBonus, JSON.stringify(h.S.summary));
  R.check('levelComplete → sahne levelend', S.scene === 'levelend');
  const meds = SC.medals.slice().sort((a, b) => a.minScore - b.minScore);
  const cases = [[0, '-']]; let prev = '-';
  for (const m of meds) { cases.push([m.minScore - 1, prev]); cases.push([m.minScore, m.name_tr]); prev = m.name_tr; }
  cases.push([meds[meds.length - 1].minScore + 1e6, prev]);
  for (const [target, expect] of cases) {
    const k = fresh(); k.S.hitTaken = true; k.S.score = Math.max(0, target - SC.levelClearBonus); k.T.levelComplete();
    R.check(`madalya @${target} → ${expect}`, k.S.summary.medal === expect && Math.floor(k.S.score) === Math.max(target, SC.levelClearBonus), `özet=${k.S.summary.medal} puan=${k.S.score}`);
  }
}
// --- localStorage skyirs_hi
{
  let g = fresh({ store: { skyirs_hi: '12345' } });
  R.check('başlangıçta skyirs_hi okunur', g.S.hi === 12345, g.S.hi);
  g.S.score = 20000; g.S.hitTaken = true; g.T.levelComplete();
  R.check('yeni rekor kaydedilir (bölüm sonu)', g.store.skyirs_hi === String(Math.floor(g.S.score)) && g.S.hi === Math.floor(g.S.score), g.store.skyirs_hi);
  const rec = g.store.skyirs_hi;
  g.IN.edge.a = true; g.frame(false); // bölüm 2
  g.S.score = 100; g.S.player.inv = 0; g.S.continues = 0; g.T.hurt(1e6);
  R.check('daha düşük puanlı game over rekoru DÜŞÜRMEZ', g.S.scene === 'gameover' && g.store.skyirs_hi === rec, g.S.scene + ' ' + g.store.skyirs_hi);
  g = fresh({ store: { skyirs_hi: '100' } }); g.S.score = 5000; g.S.continues = 0; g.S.player.inv = 0; g.T.hurt(1e6);
  R.check('game over → rekor kaydedilir', g.store.skyirs_hi === '5000', g.store.skyirs_hi);
  g = fresh({ store: { skyirs_hi: 'bozuk' } }); R.check('bozuk localStorage değeri → hi=0, çökme yok', g.S.hi === 0);
  g = fresh({ lsThrow: true }); g.S.score = 999; g.S.hitTaken = true; let ok = true; try { g.T.levelComplete(); } catch (e) { ok = false; }
  R.check('localStorage.setItem hata fırlatırsa oyun çökmez', ok && g.S.scene === 'levelend');
  g = fresh(); R.check('boş localStorage → hi=0', g.S.hi === 0);
  g = fresh({ store: { skyirs_hi: '500' } }); g.S.score = 400; g.S.hitTaken = true; g.T.levelComplete();
  R.info('NOT: rekor yalnız bölüm sonu / game over / son bölümde kaydedilir; bölüm ortasında menüye çıkış/sekme kapama puanı kaydetmez (menüye çıkış yolu yok, tasarım gereği).');
}
// --- ekstra can & kutu puanı
{
  const g = fresh(), S = g.S, c0 = S.continues, per = SC.extraLifeEvery;
  S.score = per - 10; kill(g, 'e_jet');
  R.check(`${per} puan eşiğini geçince +1 devam hakkı`, S.continues === c0 + 1 && S.nextLife === 2 * per, `devam=${S.continues} nextLife=${S.nextLife}`);
  const g2 = fresh(); g2.S.score = per * 3 - 1; kill(g2, 'e_bomber');
  R.check('birden çok eşik aynı anda (50k,100k,150k) → 3 hak eklenir', g2.S.continues === 6, g2.S.continues);
  const g2b = fresh(); g2b.S.continues = 9; g2b.S.score = per - 1; kill(g2b, 'e_jet'); R.check('devam hakkı en çok 9', g2b.S.continues === 9, g2b.S.continues);
  const g3 = fresh(), S3 = g3.S; S3.pickups.push({ type: 'pw_shield', x: S3.player.x, y: S3.player.y, age: 0 }); const s0 = S3.score; g3.T.update();
  R.check('güç kutusu +pickupScore ve efekt', near(S3.score - s0, SC.pickupScore) && S3.player.shield > 0, `Δ=${S3.score - s0} kalkan=${S3.player.shield}`);
  const g4 = fresh(), S4 = g4.S; S4.player.hp = 10; S4.pickups.push({ type: 'pw_health', x: S4.player.x, y: S4.player.y, age: 0 }); g4.T.update();
  R.check('can kutusu hp artırır (≤ maxHp)', S4.player.hp > 10 && S4.player.hp <= S4.player.maxHp, S4.player.hp);
  const g5 = fresh(), S5 = g5.S; for (let i = 0; i < 3; i++) { S5.pickups.push({ type: 'pw_weapon', x: S5.player.x, y: S5.player.y, age: 0 }); g5.T.update(); }
  R.check('silah kutusu: twin L1→L2→L3, 3. kutuda sonraki silaha (spread L2) geçer', S5.player.wid === 'spread' && S5.player.wl === 2, S5.player.wid + ' L' + S5.player.wl);
  R.info('NOT: silah kutusu 3. seviyeden sonra silahı döndürdüğü için uçağın kendi silah kimliği (ör. F-16 lazer) oyun ilerledikçe kaybolur; uçaklar arası fark yalnız hız/can kalır (bkz. t4).');
}
R.done();
