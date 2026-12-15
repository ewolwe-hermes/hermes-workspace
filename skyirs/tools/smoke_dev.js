// Skyirs duman testi: node tools/smoke_dev.js [index.html|index.template.html]
// Sahte document/navigator/AudioContext/rAF ile oyunu vm içinde çalıştırır.
const fs = require('fs'), vm = require('vm'), path = require('path');
const root = path.dirname(__dirname);
const file = process.argv[2] || (fs.existsSync(path.join(root, 'index.html')) ? 'index.html' : 'index.template.html');
const html = fs.readFileSync(path.join(root, file), 'utf8');
const m = html.match(/<script>([\s\S]*)<\/script>/);
if (!m) { console.error('script bulunamadı'); process.exit(1); }
const code = m[1];
fs.writeFileSync(path.join(process.env.TMPDIR || '/tmp', 'kh_script.js'), code);

const noop = new Proxy(function () {}, { get: (t, k) => (k === 'measureText' ? () => ({ width: 10 }) : noop), apply: () => noop, set: () => true });
const calls = { drawImage: 0, fillText: 0, fillRect: 0 };
function mkCtx() { return new Proxy({}, { get: (t, k) => { if (k in t) return t[k]; if (k in calls) return (...a) => { calls[k]++; }; return () => undefined; }, set: (t, k, v) => { t[k] = v; return true; } }); }
function mkCanvas() { const c = { width: 0, height: 0, getContext: () => mkCtx(), addEventListener() {}, getBoundingClientRect: () => ({ left: 0, top: 0, width: 1920, height: 1080 }) }; return c; }
const listeners = {};
let audioNodes = 0, maxConc = 0, live = 0, ctxTime = 0, oscStarts = 0;
function node() { return { connect() {}, disconnect() {}, gain: { value: 1, setValueAtTime() {}, linearRampToValueAtTime() {}, exponentialRampToValueAtTime() {} },
  frequency: { value: 1, setValueAtTime() {}, exponentialRampToValueAtTime() {} }, start() { oscStarts++; }, stop() {}, type: '' }; }
class FakeAC { constructor() { this.sampleRate = 8000; this.destination = {}; this.state = 'running'; }
  get currentTime() { return ctxTime; } resume() {} createGain() { return node(); } createOscillator() { return node(); }
  createBiquadFilter() { return node(); } createBufferSource() { return node(); }
  createBuffer(c, n) { return { getChannelData: () => new Float32Array(n) }; } }
let pads = [null];
const store = {};
const doc = { getElementById: () => canvas, createElement: () => mkCanvas(), addEventListener() {}, hidden: false };
const canvas = mkCanvas();
let rafCb = null;
const win = { AudioContext: FakeAC, requestAnimationFrame: cb => { rafCb = cb; },
  addEventListener: (n, f) => { (listeners[n] = listeners[n] || []).push(f); },
  navigator: { getGamepads: () => pads, vibrate: () => true }, document: doc, console, Math, JSON, Set, Date, Float32Array, Object, Array, String, Number, parseInt, isNaN, performance: { now: () => 0 },
  localStorage: { getItem: k => store[k] || null, setItem: (k, v) => { store[k] = v; } } };
win.globalThis = win; win.window = win;
const ctx = vm.createContext(win);
vm.runInContext(code, ctx, { filename: 'game.js' });
const T = win.__test; const S = T.state;
function assert(c, msg) { if (!c) { console.error('BAŞARISIZ:', msg); process.exit(1); } }
assert(T && S, '__test yok');
console.log('yedek kullanılan veri:', T.usedFallback.join(',') || 'yok (hepsi gerçek)', '| bölüm:', T.D.levels.length, 'uçak:', T.D.aircraft.length);

(listeners.keydown||[]).forEach(f=>f({key:'ArrowLeft',repeat:false,preventDefault(){}})); assert(T.Aud.ctx,'ses başlatılamadı'); T.update();
// 1) menü: uçak değiştir
const n = T.D.aircraft.length; S.sel = 0;
for (let i = 0; i < n; i++) { T.IN.edge.right = true; T.update(); T.draw(); }
assert(S.sel === n % n, 'uçak seçimi dönmedi: ' + S.sel);
// 2) her bölümü botla oyna
function bot(frames, godmode) {
  for (let i = 0; i < frames; i++) {
    const P = S.player;
    if (S.scene === 'play' && P) {
      const tgt = S.enemies.filter(e => e.y > 0)[0];
      T.IN.kb.fire = true; const x = tgt ? tgt.x : 160;
      T.IN.kb.l = x < P.x - 3; T.IN.kb.r = x > P.x + 3; T.IN.kb.u = false; T.IN.kb.d = P.y < 200;
      if (godmode) P.inv = 99;
    } else if (S.scene === 'levelend' || S.scene === 'gameover' || S.scene === 'win') { if (i % 5 === 0) T.IN.edge.a = true; }
    ctxTime += 1 / 60; T.pollInput(); T.update(); if (i % 2 === 0) T.draw();
    for (const f of [S.score]) assert(Number.isFinite(f), 'puan NaN');
    if (S.player) assert(Number.isFinite(S.player.x + S.player.y + S.player.hp), 'oyuncu NaN');
    if (S.scene === 'play') ctxTime += 0; if (T.Aud.ctx) audioTick();
  }
}
function audioTick() { T.audioTick(); }
// tam oyun: godmode ile tüm bölümler
S.scene = 'menu'; T.IN.edge.a = true; T.update();
assert(S.scene === 'play', 'oyun başlamadı');
const seen = new Set(); let maxEn = 0;
for (let i = 0; i < 40000; i++) {
  bot(1, true); seen.add(S.scene + ':' + S.levelIdx); maxEn = Math.max(maxEn, S.enemies.length);
  if (i % 600 === 0 && rafCb) { rafCb(i * 16.7); }
  if (S.scene === 'menu') break;
}
console.log('görülen sahneler:', [...seen].join(' '), '| maxEnemies', maxEn, '| puan', Math.floor(S.score), '| en yüksek (localStorage)', store.skyirs_hi);
assert(seen.has('win:' + (T.D.levels.length - 1)) || S.scene === 'menu', 'oyun bitişine ulaşılmadı: ' + S.scene);
// 3) godmode kapalı: ölüm, devam, game over
T.IN.edge.a = true; T.update(); T.IN.kb = {};
let over = false; for (let i = 0; i < 20000 && !over; i++) { T.pollInput(); T.IN.fire = false; T.update(); if (S.scene === 'play') S.player.x = 160; if (S.scene === 'gameover') over = true; }
console.log('gameover ulaşıldı:', over, '| kalan devam', S.continues);
// 4) duraklatma olayları
T.IN.edge.a = true; T.update(); T.update();
(listeners.gamepaddisconnected || []).forEach(f => f({})); assert(S.scene === 'paused' || S.scene !== 'play', 'pad kopunca duraklamadı'); 
// 5) gamepad girişi
S.scene = 'menu'; pads = [{ connected: true, axes: [0.9, 0], buttons: Array.from({ length: 17 }, (_, i) => ({ pressed: i === 5, value: 0 })) }];
const before = S.sel; T.pollInput(); T.update(); assert(S.sel !== before || T.D.aircraft.length === 1, 'RB uçak değiştirmedi');
// 6) ses
console.log('maks eşzamanlı sınır', T.Aud.MAXV);
console.log('ses: osc/noise başlatma', oscStarts, 'çalınan', T.Aud.stats.played, 'atılan(limit)', T.Aud.stats.dropped);
// 7) eksik sprite → çökme yok (zaten sprites boşsa kutu çizildi)
console.log('drawImage', calls.drawImage, 'fillRect', calls.fillRect);
console.log('TAMAM');
