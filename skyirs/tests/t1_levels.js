'use strict';
// (1) 6 bölümün hepsi, 7 uçakla otomatik (ölümsüz nişancı bot) baştan sona; bölüm bitiyor mu, patron ölüyor mu?
// Ayrıca smoke_dev.js 40000 kare bütçesinin neden yetmediğini ölçer.
const fs = require('fs'), path = require('path');
const { createGame, makeBot, playLevel, reporter, ROOT } = require('./harness');
const R = reporter('t1_levels');
const data = n => JSON.parse(fs.readFileSync(path.join(ROOT, 'data', n + '.json'), 'utf8'));

{ // gömülü veri == data/*.json (index.html güncel mi)
  const g = createGame();
  R.check('yedek veri kullanılmadı', g.T.usedFallback.length === 0, g.T.usedFallback.join(',') || 'hepsi gerçek');
  for (const k of ['levels', 'aircraft', 'enemies', 'weapons', 'scoring'])
    R.check('gömülü ' + k + ' == data/' + k + '.json', JSON.stringify(g.T.D[k]) === JSON.stringify(data(k)));
  R.check('6 bölüm, 7 uçak', g.T.D.levels.length === 6 && g.T.D.aircraft.length === 7, g.T.D.levels.length + '/' + g.T.D.aircraft.length);
}

const AC = createGame().T.D.aircraft.map(a => a.id);
const totals = [];
for (let a = 0; a < AC.length; a++) {
  const g = createGame(); g.begin(a);
  const bot = makeBot(g, { god: true });
  let total = 0, all = true; const row = [];
  for (let L = 0; L < g.T.D.levels.length; L++) {
    const st = playLevel(g, bot, 20000);
    total += st.frames + 1;
    const ok = st.outcome === 'levelend' && st.bossSpawn > 0 && st.bossDead > 0 && g.S.summary && g.S.summary.last === (L === 5);
    R.check(`${AC[a]} bölüm ${L + 1}: bitti + patron öldü`, ok,
      `sonuç=${st.outcome} bölümSüresi=${st.lvlT}kr(${(st.lvlT / 60).toFixed(0)}sn) patronGeliş=${st.bossSpawn} patronÖlüm=${st.bossDead} patronSüresi=${st.bossDead - st.bossSpawn}kr imha=${g.S.summary ? g.S.summary.kills + '/' + g.S.summary.spawned : '-'}`);
    if (!ok) { all = false; break; }
    row.push(st.lvlT);
    g.IN.edge.a = true; g.frame(false); total++; // özet ekranından geç → sonraki bölüm / win
  }
  if (all) {
    R.check(`${AC[a]}: son bölüm sonrası 'win' sahnesi`, g.S.scene === 'win', g.S.scene);
    g.IN.edge.a = true; g.frame(false);
    R.check(`${AC[a]}: win → menü`, g.S.scene === 'menu', g.S.scene);
    R.check(`${AC[a]}: localStorage skyirs_hi`, Number(g.store.skyirs_hi) === Math.floor(g.S.hi) && g.S.hi > 0, g.store.skyirs_hi);
  }
  totals.push({ ac: AC[a], total, row });
}
R.info('Uçak başına toplam kare (6 bölüm + özet geçişleri): ' + totals.map(t => t.ac + '=' + t.total).join(' '));
const need = Math.max(...totals.map(t => t.total));
R.info('smoke_dev.js bütçesi 40000 kare; ölümsüz botla tam oyun en çok ' + need + ' kare gerektiriyor');
R.info('SONUÇ: smoke_dev.js hatası ' + (need > 40000 ? 'TEST KARE BÜTÇESİ yetersizliğidir (tam oyun ' + need + ' kare > 40000); oyun kilitlenmiyor, patronlar ölüyor.' : 'bütçeyle açıklanamadı!'));
R.check('tam oyun makul sürede biter (≤ 120000 kare = 33 dk, ölümsüz bot)', need <= 120000, 'gereken=' + need + ' kare (' + (need / 3600).toFixed(1) + ' dk)');
R.done();
