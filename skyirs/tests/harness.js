'use strict';
// Skyirs test donanımı: bağımlılıksız. index.html içindeki <script> vm bağlamında sahte
// document / navigator.getGamepads / AudioContext / requestAnimationFrame / localStorage ile çalıştırılır.
const fs = require('fs'), vm = require('vm'), path = require('path');
const ROOT = path.dirname(__dirname);
const GAME_FILE = process.env.KH_FILE || 'index.html';

function readScript(file) {
  const html = fs.readFileSync(path.join(ROOT, file || GAME_FILE), 'utf8');
  const m = html.match(/<script>([\s\S]*)<\/script>/);
  if (!m) throw new Error('script bulunamadı: ' + file);
  return m[1];
}
const SRC = readScript();

function createGame(opts = {}) {
  const g = { clock: 0, nodes: [], calls: { drawImage: 0, fillText: 0, fillRect: 0, draw: 0 }, pads: [null], store: Object.assign({}, opts.store || {}),
    win: {}, doc: {}, canvasL: {}, docL: {}, winL: {}, rafCb: null, acSuspend: 0, acResume: 0, lsThrow: !!opts.lsThrow, noAudio: !!opts.noAudio };
  const mkCtx = () => new Proxy({}, { get: (t, k) => { if (k in t) return t[k]; if (k in g.calls) return () => { g.calls[k]++; }; if (k === 'measureText') return () => ({ width: 10 }); return () => undefined; }, set: (t, k, v) => { t[k] = v; return true; } });
  const mkCanvas = () => ({ width: 0, height: 0, getContext: () => mkCtx(), addEventListener(n, f) { (g.canvasL[n] = g.canvasL[n] || []).push(f); }, getBoundingClientRect: () => ({ left: 0, top: 0, width: 1920, height: 1080 }) });
  const canvas = mkCanvas(); g.canvas = canvas;
  function node(kind) {
    const n = { kind, out: [], start0: undefined, stop0: undefined,
      connect(d) { n.out.push(d); return d; }, disconnect() {},
      gain: { value: 1, setValueAtTime() {}, linearRampToValueAtTime() {}, exponentialRampToValueAtTime() {} },
      frequency: { value: 1, setValueAtTime() {}, linearRampToValueAtTime() {}, exponentialRampToValueAtTime() {} },
      start(t) { n.start0 = t === undefined ? g.clock : t; }, stop(t) { n.stop0 = t; }, type: '' };
    g.nodes.push(n); return n;
  }
  class FakeAC {
    constructor() { this.sampleRate = 8000; this.destination = { kind: 'dest' }; this.state = 'running'; g.ac = this; }
    get currentTime() { return g.clock; }
    resume() { g.acResume++; this.state = 'running'; } suspend() { g.acSuspend++; this.state = 'suspended'; }
    createGain() { return node('gain'); } createOscillator() { return node('osc'); } createBiquadFilter() { return node('filter'); } createBufferSource() { return node('buf'); }
    createBuffer(c, n) { return { getChannelData: () => new Float32Array(n) }; }
  }
  const doc = { getElementById: () => canvas, createElement: () => mkCanvas(), addEventListener(n, f) { (g.docL[n] = g.docL[n] || []).push(f); }, hidden: false };
  g.doc = doc;
  const win = { requestAnimationFrame: cb => { g.rafCb = cb; return 1; },
    addEventListener: (n, f) => { (g.winL[n] = g.winL[n] || []).push(f); },
    navigator: { getGamepads: () => g.pads, vibrate: () => true }, document: doc, console,
    localStorage: { getItem: k => (k in g.store ? g.store[k] : null), setItem: (k, v) => { if (g.lsThrow) throw new Error('kota doldu'); g.store[k] = String(v); } } };
  if (!g.noAudio) win.AudioContext = FakeAC;
  win.window = win; win.globalThis = win; g.win = win;
  const ctx = vm.createContext(win);
  vm.runInContext(SRC, ctx, { filename: 'game.js' });
  g.T = win.__test; g.S = g.T.state; g.IN = g.T.IN;
  // yardımcılar
  g.emitWin = (n, ev) => (g.winL[n] || []).forEach(f => f(ev || {}));
  g.emitDoc = (n, ev) => (g.docL[n] || []).forEach(f => f(ev || {}));
  g.emitCanvas = (n, ev) => (g.canvasL[n] || []).forEach(f => f(Object.assign({ preventDefault() {} }, ev || {})));
  g.key = (k, down = true) => g.emitWin(down ? 'keydown' : 'keyup', { key: k, repeat: false, preventDefault() {} });
  g.tap = k => { g.key(k, true); g.key(k, false); };
  // oyun koordinatı (320x240) → istemci piksel
  g.px = (x, y) => ({ clientX: 480 + x * 4, clientY: 60 + y * 4 });
  g.frame = (draw) => { g.clock += 1 / 60; g.T.step(); if (g.T.Aud.ctx) g.T.audioTick(); if (draw) g.T.draw(); };
  g.frames = n => { for (let i = 0; i < n; i++) g.frame(false); };
  g.padOf = (btns, axes) => ({ connected: true, axes: axes || [0, 0], buttons: Array.from({ length: 17 }, (_, i) => ({ pressed: (btns || []).includes(i), value: (btns || []).includes(i) ? 1 : 0 })) });
  // Menüden oyunu başlat: uçak idx, bölüm lvl
  g.begin = (acIdx = 0, lvl = 0) => { g.S.sel = acIdx; g.S.scene = 'menu'; g.key('Enter'); g.key('Enter', false); g.T.step(); if (lvl) g.T.startLevel(lvl); return g; };
  g.audioStats = () => {
    // süpürme çizgisi: toplam ve sfx eşzamanlı ses
    const ev = [], root = g.T.Aud;
    const reaches = (n, target, d = 0) => { if (n === target) return true; if (!n || d > 6 || !n.out) return false; return n.out.some(o => reaches(o, target, d + 1)); };
    let started = 0;
    for (const n of g.nodes) { if ((n.kind !== 'osc' && n.kind !== 'buf') || n.start0 === undefined) continue; started++;
      const stop = n.stop0 === undefined ? n.start0 + 5 : n.stop0, isMus = reaches(n, root.mus);
      ev.push([n.start0, 1, isMus ? 1 : 0], [stop, -1, isMus ? 1 : 0]); }
    ev.sort((a, b) => a[0] - b[0] || a[1] - b[1]); let tot = 0, mus = 0, maxTot = 0, maxSfx = 0;
    for (const [, d, m] of ev) { tot += d; mus += d * m; if (tot > maxTot) maxTot = tot; if (tot - mus > maxSfx) maxSfx = tot - mus; }
    return { started, maxTotal: maxTot, maxSfx, nodes: g.nodes.length };
  };
  return g;
}

/* ---------- oyuncu botu ---------- */
function rng(seed) { let s = seed | 0 || 1; return () => { s = (Math.imul(s, 1664525) + 1013904223) | 0; return ((s >>> 8) % 100000) / 100000; }; }
// opts: god (ölümsüz), dodge (0..1 kaçınma olasılığı/kare), aimErr (px), fire (false => ateş etme), move (false => hareket etme)
function makeBot(g, opts = {}) {
  const r = rng(opts.seed || 7), T = g.T, S = g.S, kb = g.IN.kb;
  const o = Object.assign({ god: false, dodge: 0, aimErr: 0, fire: true, move: true, pick: true, holdY: 190 }, opts);
  let aim = 0, aimT = 0;
  return function botFrame() {
    const P = S.player;
    if (S.scene !== 'play' || !P) { kb.l = kb.r = kb.u = kb.d = kb.fire = false; return; }
    if (o.god) { P.inv = 99; P.hp = P.maxHp; }
    let tx = P.x;
    if (o.move) {
      let best = null, bd = 1e9;
      for (const e of S.enemies) { if (e.dead || e.y < 6) continue; const d = (e.boss ? -1000 : 0) + Math.abs(e.x - P.x) * 0.5 + Math.max(0, P.y - e.y) * 0.3 + (e.y > P.y ? 500 : 0); if (d < bd) { bd = d; best = e; } }
      if (best) { if (--aimT <= 0) { aim = (r() - 0.5) * 2 * o.aimErr; aimT = 20; } tx = best.x + aim; } else tx = 160;
      if (o.pick) for (const p of S.pickups) if (Math.abs(p.x - P.x) < 70 && p.y > 60) { tx = p.x; break; }
      if (o.dodge > 0 && r() < o.dodge) {
        for (const b of S.ebullets) { const dy = P.y - b.y; if (dy > 0 && dy < 55 && Math.abs(b.x + b.vx * dy / Math.max(0.5, b.vy) - P.x) < 16) { tx = P.x + (b.x >= P.x ? -40 : 40); break; } }
        for (const e of S.enemies) { if (e.kind === 'ground' || e.dead) continue; const dy = P.y - e.y; if (dy > -10 && dy < 35 && Math.abs(e.x - P.x) < 26) { tx = P.x + (e.x >= P.x ? -40 : 40); break; } }
      }
      kb.l = tx < P.x - 3; kb.r = tx > P.x + 3; kb.u = P.y > o.holdY + 4; kb.d = P.y < o.holdY - 4;
    } else kb.l = kb.r = kb.u = kb.d = false;
    kb.fire = !!o.fire;
  };
}

/* Bir bölümü baştan sona oynat. Dönüş: istatistik. */
function playLevel(g, bot, maxFrames, hooks) {
  const S = g.S, st = { frames: 0, ended: false, outcome: null, bossSpawn: -1, bossDead: -1, damage: 0, hits: 0, deaths: 0, kills0: 0, stall: false, maxEn: 0, maxEb: 0, lvlT: 0 };
  let prevHp = S.player ? S.player.hp : 0, prevCont = S.continues, prevBS = S.bossState, prog = 0, lastProg = 0, sig = '', bossRef = null, sceneFrames = 0;
  for (let i = 0; i < maxFrames; i++) {
    st.frames = i;
    if (S.scene === 'levelend') { st.ended = true; st.outcome = 'levelend'; st.summary = S.summary; st.lvlT = S.t; return st; }
    if (S.scene === 'gameover') { st.outcome = 'gameover'; st.lvlT = S.t; return st; }
    if (S.scene === 'paused') { g.IN.edge.start = true; }
    bot();
    g.frame(i % 997 === 0);
    if (hooks) hooks(g, i);
    const P = S.player;
    if (P) { if (P.hp < prevHp && S.continues === prevCont) { st.damage += prevHp - P.hp; st.hits++; } prevHp = P.hp; }
    if (S.continues < prevCont) st.deaths++; prevCont = S.continues;
    if (S.bossState !== prevBS) { if (S.bossState === 2 && st.bossSpawn < 0) { st.bossSpawn = S.t; bossRef = S.boss; } if (S.bossState === 3 && st.bossDead < 0) st.bossDead = S.t; prevBS = S.bossState; }
    if (S.boss && !bossRef) bossRef = S.boss;
    st.maxEn = Math.max(st.maxEn, S.enemies.length); st.maxEb = Math.max(st.maxEb, S.ebullets.length);
    const s2 = [S.kills, S.evIdx, S.bossState, S.boss ? S.boss.hp : 0, S.scene].join('|');
    if (s2 !== sig) { sig = s2; lastProg = i; }
    if (i - lastProg > 2400) { st.stall = true; st.outcome = 'stall'; st.lvlT = S.t; return st; }
  }
  st.outcome = 'timeout'; st.lvlT = S.t; return st;
}

/* ---------- raporlama ---------- */
function reporter(name) {
  const R = { name, pass: 0, fail: 0, lines: [] };
  R.check = (label, cond, detail) => { const ok = !!cond; ok ? R.pass++ : R.fail++; console.log((ok ? '[PASS] ' : '[FAIL] ') + label + (detail !== undefined ? '  → ' + detail : '')); return ok; };
  R.info = msg => console.log('[INFO] ' + msg);
  R.warn = msg => { R.warns = (R.warns || 0) + 1; console.log('[UYARI] ' + msg); };
  R.done = () => { console.log(`[ÖZET] ${name}: ${R.pass} geçti, ${R.fail} kaldı`); process.exitCode = R.fail ? 1 : 0; };
  return R;
}
const num = v => typeof v === 'number';
function nonFinite(g) {
  const S = g.S, bad = [];
  const chk = (o, tag) => { for (const k in o) { const v = o[k]; if (num(v) && !Number.isFinite(v)) bad.push(tag + '.' + k + '=' + v); } };
  if (S.player) chk(S.player, 'player');
  chk({ score: S.score, combo: S.combo, comboT: S.comboT, scrollY: S.scrollY, t: S.t, continues: S.continues, kills: S.kills }, 'S');
  S.enemies.forEach(e => chk(e, 'enemy')); S.bullets.forEach(e => chk(e, 'bullet')); S.ebullets.forEach(e => chk(e, 'ebullet')); S.pickups.forEach(e => chk(e, 'pickup')); S.fx.forEach(e => chk(e, 'fx'));
  return bad;
}
module.exports = { createGame, makeBot, playLevel, reporter, nonFinite, ROOT, GAME_FILE, rng };
