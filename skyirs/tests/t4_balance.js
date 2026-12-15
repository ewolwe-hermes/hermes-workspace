'use strict';
// (4) Denge ölçümü (SADECE rapor): 'orta' oyuncu botu (hep ateş eder, kısmen kaçınır, bazen hasar alır).
// Bölüm süresi hedefi ~90-120 sn; 7 uçak arasında belirgin aşırı güçlü/zayıf var mı?
const { createGame, makeBot, playLevel, reporter } = require('./harness');
const R = reporter('t4_balance');
const D = createGame().T.D, NL = D.levels.length;
const med = a => { const s = a.slice().sort((x, y) => x - y), n = s.length; return n ? (n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2) : NaN; };
const avg = a => a.length ? a.reduce((x, y) => x + y, 0) / a.length : NaN;

function run(label, MID, SEEDS) {
console.log('\n========== PROFİL: ' + label + ' ==========');
const res = {}; // ac -> {lvl:[{t,boss,dmg,hits,deaths}...], reached, over, score}
D.aircraft.forEach((ac, ai) => {
  res[ac.id] = { lv: Array.from({ length: NL }, () => []), over: 0, win: 0, score: [], deaths: [], wend: [] };
  for (const seed of SEEDS) {
    const g = createGame(); g.begin(ai); const bot = makeBot(g, Object.assign({ seed }, MID)); let dead = 0, ok = true;
    for (let L = 0; L < NL; L++) {
      const st = playLevel(g, bot, 30000);
      dead += st.deaths;
      if (st.outcome !== 'levelend') { res[ac.id].over++; ok = false; res[ac.id].lv[L].push({ fail: st.outcome, deaths: st.deaths, dmg: st.damage }); break; }
      res[ac.id].lv[L].push({ t: st.lvlT, boss: st.bossDead - st.bossSpawn, pre: st.bossSpawn, dmg: st.damage, hits: st.hits, deaths: st.deaths, kr: g.S.summary.kills / Math.max(1, g.S.summary.spawned), w: g.S.player.wid + g.S.player.wl });
      g.IN.edge.a = true; g.frame(false);
    }
    if (ok) res[ac.id].win++;
    res[ac.id].score.push(g.S.score); res[ac.id].deaths.push(dead);
  }
});

R.info(`Bot: ${JSON.stringify(MID)}, tohum=${SEEDS.join(',')}; her uçak × ${SEEDS.length} tam oyun (silah/hp bölümler arası taşınır)`);
console.log('\n  BÖLÜM SÜRESİ (sn, medyan; patron savaşı dahil) — uçak × bölüm');
console.log('  uçak       ' + Array.from({ length: NL }, (_, i) => ('B' + (i + 1)).padStart(6)).join('') + '   | patron süresi sn (B1..B6)');
const allT = Array.from({ length: NL }, () => []);
for (const ac of D.aircraft) {
  const r = res[ac.id];
  const row = r.lv.map((a, i) => { const t = a.filter(x => x.t).map(x => x.t / 60); if (t.length) allT[i].push(...t); return (t.length ? med(t).toFixed(0) : '—').padStart(6); }).join('');
  const bs = r.lv.map(a => { const b = a.filter(x => x.t).map(x => x.boss / 60); return b.length ? med(b).toFixed(0) : '—'; }).join(' ');
  console.log('  ' + ac.id.padEnd(10) + row + '   | ' + bs);
}
console.log('  medyan     ' + allT.map(a => med(a).toFixed(0).padStart(6)).join(''));
const overall = med(allT.flat());
R.info(`Tüm uçak/bölüm medyan süre: ${overall.toFixed(0)} sn (hedef 90-120 sn)`);
// Boss'a kadar (patron hariç) süre
const pre = []; for (const ac of D.aircraft) for (const a of res[ac.id].lv) for (const x of a) if (x.pre) pre.push(x.pre / 60);
R.info(`Patron gelişine kadar medyan ${med(pre).toFixed(0)} sn (GDD "son dalga+patron ≈ 5400-7000 kare" = 90-117 sn bu kısmı kasteder); patron savaşı bunun ÜSTÜNE biner.`);
const bossAll = []; for (const ac of D.aircraft) for (const a of res[ac.id].lv) for (const x of a) if (x.boss > 0) bossAll.push(x.boss / 60);
R.info(`Patron savaşı süresi: medyan ${med(bossAll).toFixed(0)} sn, en uzun ${Math.max(...bossAll).toFixed(0)} sn, en kısa ${Math.min(...bossAll).toFixed(0)} sn`);
const inBand = allT.map((a, i) => ({ i, m: med(a) }));
for (const { i, m } of inBand) { if (m < 75 || m > 150) R.warn(`Bölüm ${i + 1}: medyan ${m.toFixed(0)} sn — 90-120 sn hedefinin (±25%) dışında`); }
if (overall > 120 * 1.25) R.warn(`Genel medyan ${overall.toFixed(0)} sn hedefin üstünde: patron can değerleri (900/1300/1800 × hpScale 1-2.3) ve/veya oyuncu hasarı ayarlanmalı`);

console.log('\n  UÇAK KARŞILAŞTIRMASI (3 tohum)');
console.log('  uçak       hız  can  silah    tamOyun  gameover  ölüm/oyun  alınanHasar/bölüm  puan(medyan)  bölüm-süresi-medyan');
const stat = {};
for (const ac of D.aircraft) {
  const r = res[ac.id], dmg = r.lv.flat().filter(x => x.dmg !== undefined).map(x => x.dmg), ts = r.lv.flat().filter(x => x.t).map(x => x.t / 60);
  stat[ac.id] = { win: r.win, over: r.over, deaths: avg(r.deaths), dmg: avg(dmg), score: med(r.score), t: med(ts) };
  console.log(`  ${ac.id.padEnd(10)} ${String(ac.speed).padStart(3)} ${String(ac.hp).padStart(4)}  ${ac.weapon.padEnd(8)} ${(r.win + '/' + SEEDS.length).padStart(7)}  ${String(r.over).padStart(8)}  ${avg(r.deaths).toFixed(1).padStart(9)}  ${avg(dmg).toFixed(0).padStart(17)}  ${med(r.score).toFixed(0).padStart(12)}  ${med(ts).toFixed(0).padStart(6)} sn`);
}
const ids = D.aircraft.map(a => a.id), dm = med(ids.map(i => stat[i].dmg)), sm = med(ids.map(i => stat[i].score)), tm = med(ids.map(i => stat[i].t)), de = med(ids.map(i => stat[i].deaths));
for (const i of ids) {
  const s = stat[i];
  if (s.score > sm * 1.25) R.warn(`${i}: puan medyanın %${((s.score / sm - 1) * 100).toFixed(0)} üstünde → olası aşırı güçlü`);
  if (s.score < sm * 0.75) R.warn(`${i}: puan medyanın %${((1 - s.score / sm) * 100).toFixed(0)} altında → olası zayıf`);
  if (s.t < tm * 0.75) R.warn(`${i}: bölümleri medyandan %${((1 - s.t / tm) * 100).toFixed(0)} hızlı bitiriyor (aşırı güçlü olabilir)`);
  if (s.t > tm * 1.25) R.warn(`${i}: bölümleri medyandan %${((s.t / tm - 1) * 100).toFixed(0)} yavaş bitiriyor (zayıf olabilir)`);
  if (s.deaths > de + 1.5) R.warn(`${i}: oyun başına ${s.deaths.toFixed(1)} ölüm (medyan ${de.toFixed(1)}) → kırılgan`);
  if (s.over > 0) R.warn(`${i}: ${s.over}/${SEEDS.length} oyunda game over (bot 'orta' oyuncu için fazla zor)`);
}
const winsAll = ids.reduce((a, i) => a + stat[i].win, 0);
R.info(`Orta bot ile tam oyun bitirme: ${winsAll}/${ids.length * SEEDS.length}`);
// Silah kimliği kaybolması: bölüm sonunda hangi silahı taşıyorlar
const wsum = {}; for (const ac of D.aircraft) wsum[ac.id] = res[ac.id].lv.map(a => a.length ? a[0].w || '—' : '—').join(' → ');
for (const i of ids) R.info(`silah gidişi ${i}: ${wsum[i]}`);
// hasar tablosu bölüm bazında
console.log('\n  Alınan hasar (hp, uçak ortalaması) / bölüm: ' + Array.from({ length: NL }, (_, i) => 'B' + (i + 1) + '=' + avg(ids.flatMap(id => res[id].lv[i].filter(x => x.dmg !== undefined).map(x => x.dmg))).toFixed(0)).join('  '));
console.log('  Ölüm (uçak ortalaması) / bölüm: ' + Array.from({ length: NL }, (_, i) => 'B' + (i + 1) + '=' + avg(ids.flatMap(id => res[id].lv[i].filter(x => x.deaths !== undefined).map(x => x.deaths))).toFixed(2)).join('  '));
}
run('ORTA bot (kısmi kaçınma)', { dodge: 0.35, aimErr: 14, pick: true }, [11, 23, 37]);
run('İYİ bot (sık kaçınma, iyi nişan) — üst sınır kıyası', { dodge: 0.9, aimErr: 5, pick: true }, [11]);
R.info('Bu bölüm yalnız ÖLÇÜM raporudur; bot gerçek insan değildir (kaçınma/hedefleme basit, kaçınma sadece yatay). Kesin denge için gerçek oyuncu testi gerekir.');
R.done();
