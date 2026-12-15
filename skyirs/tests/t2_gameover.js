'use strict';
// (2) Hiç vurmadan / hareket etmeden oynayan oyuncu devam hakları bitince game over'a ulaşıyor mu?
const { createGame, reporter } = require('./harness');
const R = reporter('t2_gameover');

function idle(label, opts) {
  const g = createGame(); g.begin(opts.ac || 0);
  const S = g.S, ev = [];
  let prevCont = S.continues, over = -1, lvlEnd = -1;
  for (let i = 0; i < 60000; i++) {
    if (S.scene === 'gameover') { over = i; break; }
    if (S.scene === 'levelend') { lvlEnd = i; break; }
    if (opts.fire) g.IN.kb.fire = true;
    g.frame(i % 1500 === 0);
    if (S.continues < prevCont) { ev.push(i); prevCont = S.continues; }
  }
  // Yumuşatılmış eğri: 1. bölüm çok kolay, hareketsiz ama ateş eden oyuncu bölümü bitirebilir (kasıtlı). Ateşsiz oyuncu yine game over olmalı.
  const okEnd = !!opts.fire && lvlEnd >= 0;
  R.check(`${label}: game over'a ulaşıldı` + (opts.fire ? ' (ya da kolay 1. bölümü bitirdi)' : ''), over >= 0 || okEnd, over >= 0 ? `kare=${over} (${(over / 60).toFixed(0)}sn) ölüm kareleri=${ev.join(',')}` : `ULAŞILAMADI sahne=${S.scene} bölümEnd=${lvlEnd} devam=${S.continues} hp=${S.player && S.player.hp}`);
  if (over >= 0) {
    R.check(`${label}: 3 devam hakkı tükendi (3 ölüm + 1 final)`, ev.length === 3 && S.continues === 0, 'devam düşüşleri=' + ev.length + ' kalan=' + S.continues);
    R.check(`${label}: gameover sahnesinde oyun donuk (düşman/mermi güncellenmiyor)`, (() => { const n = S.enemies.length, t = S.t; g.frames(30); return S.t === t && S.enemies.length === n; })());
    const sc = S.score; g.IN.edge.a = true; g.frame(false);
    R.check(`${label}: A ile menüye dönüş`, S.scene === 'menu', S.scene);
    g.IN.edge.a = true; g.frame(false);
    R.check(`${label}: yeniden başla: puan/devam sıfırlandı`, S.scene === 'play' && S.score === 0 && S.continues === 3 && S.player.hp === S.player.maxHp, `sahne=${S.scene} puan=${S.score} devam=${S.continues}`);
    return { over, sc };
  }
  return null;
}
idle('hareketsiz+ateşsiz (Spitfire)', {});
idle('hareketsiz+ateşsiz (F-35, en dayanıklı)', { ac: 4 });
idle('hareketsiz ama ateş eden (Spitfire)', { fire: true });

// Hiç vurmayan oyuncuda patron/bölüm sonu: bölüm kendi kendine bitmemeli (patron ölmeden)
{
  const g = createGame(); g.begin(0); const S = g.S; g.T.startLevel(0);
  S.player.inv = 99999; let bossAt = -1;
  for (let i = 0; i < 9000; i++) { S.player.inv = 99999; S.player.hp = S.player.maxHp; g.frame(false); if (S.bossState === 2 && bossAt < 0) bossAt = i; }
  R.check('ateşsiz+ölümsüz: patron gelir, bölüm kendiliğinden bitmez', bossAt > 0 && S.scene === 'play', `patronGeliş=${bossAt} sahne=${S.scene}`);
}
// ölümsüz olmayan ateşsiz oyuncu: ilk ölümde devam hakkı mesajı + canlanma korumaları
{
  const g = createGame(); g.begin(3); const S = g.S; // F-16, 80 hp
  let first = -1;
  for (let i = 0; i < 20000 && first < 0; i++) { g.frame(false); if (S.continues < 3) first = i; }
  R.check('ilk ölüm: hp doluyor, koruma (inv) var, mermiler temizlenmiş', first > 0 && S.player.hp === S.player.maxHp && S.player.inv > 100 && S.ebullets.length === 0, `kare=${first} hp=${S.player.hp} inv=${S.player.inv} eb=${S.ebullets.length}`);
}
R.done();
