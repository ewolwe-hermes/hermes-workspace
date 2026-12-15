'use strict';
// Tüm testleri çalıştırır ve geç/kal raporu verir.  Kullanım: node tests/run_all.js [--verbose]
// --verbose: her testin tam çıktısını yazar (varsayılan: yalnız KAL/UYARI/INFO satırları + özet). Tam günlük: tests/last_run.log
// Bağımlılık yok. Oyun dosyası: KH_FILE=index.template.html ile değiştirilebilir (varsayılan index.html).
const { spawnSync } = require('child_process'), fs = require('fs'), path = require('path');
const verbose = process.argv.includes('--verbose');
const tests = [
  ['t1_levels.js', '1) 6 bölüm × 7 uçak baştan sona, patron ölümü'],
  ['t2_gameover.js', '2) Pasif oyuncu → game over, devam hakları'],
  ['t3_scoring.js', '3) Puanlama: kombo, madalya, localStorage'],
  ['t4_balance.js', '4) Denge ölçümü (yalnız rapor)'],
  ['t5_input.js', '5) Xbox/klavye/dokunmatik, duraklatma'],
  ['t6_robust.js', '6) NaN, ses sınırı, 50k+ kare sızıntı'],
];
const log = [], rows = [];
let totalPass = 0, totalFail = 0, totalWarn = 0;
const t00 = Date.now();
for (const [file, title] of tests) {
  const t0 = Date.now();
  const r = spawnSync(process.execPath, ['--expose-gc', path.join(__dirname, file)], { encoding: 'utf8', maxBuffer: 1 << 26, env: process.env, timeout: 900000 });
  const out = (r.stdout || '') + (r.stderr ? '\n[STDERR]\n' + r.stderr : '');
  const lines = out.split('\n');
  const pass = lines.filter(l => l.startsWith('[PASS]')).length, fail = lines.filter(l => l.startsWith('[FAIL]')), warn = lines.filter(l => l.startsWith('[UYARI]'));
  const crashed = r.status === null || (r.status !== 0 && fail.length === 0);
  const sec = ((Date.now() - t0) / 1000).toFixed(1);
  log.push(`\n======== ${file} — ${title} ========\n${out}`);
  console.log(`\n======== ${file} — ${title} (${sec} sn) ========`);
  for (const l of lines) {
    if (verbose || l.startsWith('[FAIL]') || l.startsWith('[UYARI]') || l.startsWith('[INFO]') || l.startsWith('[ÖZET]') || l.startsWith('[STDERR]') || l.startsWith('  ') || l.startsWith('=') || l.trim() === '') { if (l.trim() !== '' || verbose) console.log(l); }
  }
  if (crashed) console.log(`[ÇÖKTÜ] ${file}: çıkış kodu ${r.status}, sinyal ${r.signal}`);
  totalPass += pass; totalFail += fail.length + (crashed ? 1 : 0); totalWarn += warn.length;
  rows.push({ file, title, pass, fail: fail.length + (crashed ? 1 : 0), warn: warn.length, sec });
}
fs.writeFileSync(path.join(__dirname, 'last_run.log'), log.join('\n'));
console.log('\n================ GEÇ / KAL RAPORU ================');
console.log('test'.padEnd(18) + 'geçti'.padStart(7) + 'kaldı'.padStart(7) + 'uyarı'.padStart(7) + '  durum   açıklama');
for (const r of rows) console.log(r.file.padEnd(18) + String(r.pass).padStart(7) + String(r.fail).padStart(7) + String(r.warn).padStart(7) + '  ' + (r.fail ? 'KALDI ' : 'GEÇTİ ') + '  ' + r.title);
console.log('-'.repeat(60));
console.log(`TOPLAM: ${totalPass} geçti, ${totalFail} kaldı, ${totalWarn} uyarı  (${((Date.now() - t00) / 1000).toFixed(0)} sn)  tam günlük: tests/last_run.log`);
console.log(totalFail ? 'GENEL SONUÇ: KALDI (bkz. [FAIL] satırları ve tests/BUGS.md)' : 'GENEL SONUÇ: GEÇTİ');
console.log('SINIRLAMA: görüntü, ses ve gerçek Xbox kolu/dokunmatik bu testlerle doğrulanamaz (sahte nesneler).');
process.exitCode = totalFail ? 1 : 0;
