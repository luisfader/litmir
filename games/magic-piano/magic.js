/* «Волшебный рояль» (sec.style "magic-piano") — рояль, который сам играет MIDI и зажигает клавиши.
   Данные: novels/<slug>/<file>.json —
   {title, subtitle, about, pieces:[{id, title, sub, midi:"novels/<slug>/midi/x.mid",
     hands:[{track:1, name:"Наталья", color:"#f4c46a"}, …]}], ui:{play,pause,again,tap,now}}
   MIDI читается прямо в браузере (формат 0/1, карта темпов, педаль CC64, панорама CC10, громкость CC7, реверб CC91).
   Звук — синтезированный рояль Web Audio с ревербом. Клавиши горят ровно пока нажаты (без учёта педали),
   над клавиатурой падают ноты. Можно и самому нажимать клавиши. */
(function () {
"use strict";
const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const fmtT = s => { s = Math.max(0, Math.floor(s)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };
const isBlack = m => [1, 3, 6, 8, 10].includes(m % 12);

/* ---------- MIDI ---------- */
function parseMidi(buf) {
  const d = new Uint8Array(buf); let p = 0;
  const u32 = () => (d[p++] << 24 | d[p++] << 16 | d[p++] << 8 | d[p++]) >>> 0, u16 = () => d[p++] << 8 | d[p++];
  const str = n => { let s = ""; for (let i = 0; i < n; i++) s += String.fromCharCode(d[p + i]); return s; };
  if (str(4) !== "MThd") throw new Error("not midi");
  p += 4; const hl = u32(), start = p; u16(); const nt = u16(), div = u16(); p = start + hl;
  if (div & 0x8000) throw new Error("SMPTE");
  const tracks = [], tempos = [];
  for (let t = 0; t < nt && p < d.length; t++) {
    const id = str(4); p += 4; const len = u32(), end = p + len;
    if (id !== "MTrk") { p = end; continue; }
    const ev = []; let tick = 0, rs = 0, name = "";
    const vlq = () => { let v = 0, b; do { b = d[p++]; v = v << 7 | (b & 127); } while (b & 128 && p < end); return v; };
    while (p < end) {
      tick += vlq(); let s = d[p];
      if (s === 0xFF) { const ty = d[p + 1]; p += 2; const l = vlq();
        if (ty === 0x51) tempos.push([tick, d[p] << 16 | d[p + 1] << 8 | d[p + 2]]);
        if (ty === 0x03) { try { name = new TextDecoder().decode(d.slice(p, p + l)); } catch (e) {} }
        p += l; continue; }
      if (s === 0xF0 || s === 0xF7) { p++; p += vlq(); continue; }
      if (s & 0x80) { rs = s; p++; } else s = rs;
      const st = s >> 4, ch = s & 15; let a = d[p++], b = 0;
      if (st !== 0xC && st !== 0xD) b = d[p++];
      ev.push({ tick, st, ch, a, b });
    }
    p = end; tracks.push({ name, ev });
  }
  tempos.sort((x, y) => x[0] - y[0]); if (!tempos.length || tempos[0][0] > 0) tempos.unshift([0, 500000]);
  const segs = []; let sec = 0; // tick → секунды
  tempos.forEach(([tk, us], i) => { if (i) { const [pt, pu] = tempos[i - 1]; sec += (tk - pt) * pu / 1e6 / div; } segs.push([tk, sec, us]); });
  const T = tk => { let s = segs[0]; for (let i = 1; i < segs.length && segs[i][0] <= tk; i++) s = segs[i]; return s[1] + (tk - s[0]) * s[2] / 1e6 / div; };
  const notes = [], pedals = {}, ctl = {}; let dur = 0;
  tracks.forEach((tr, ti) => {
    const open = {};
    tr.ev.forEach(e => {
      const t = T(e.tick); dur = Math.max(dur, t);
      const c = ctl[e.ch] || (ctl[e.ch] = { vol: 100, pan: 64, rev: 40 });
      if (e.st === 0xB) {
        if (e.a === 64) (pedals[e.ch] || (pedals[e.ch] = [])).push([t, e.b >= 64]);
        if (e.a === 7 && e.tick === 0) c.vol = e.b; if (e.a === 10 && e.tick === 0) c.pan = e.b; if (e.a === 91 && e.tick === 0) c.rev = e.b;
      }
      const k = e.ch * 128 + e.a;
      if (e.st === 0x9 && e.b > 0) { (open[k] || (open[k] = [])).push({ m: e.a, v: e.b, t0: t, track: ti, ch: e.ch }); }
      else if (e.st === 0x8 || (e.st === 0x9 && e.b === 0)) { const q = open[k]; if (q && q.length) { const n = q.shift(); n.t1 = Math.max(t, n.t0 + 0.03); notes.push(n); } }
    });
    Object.values(open).forEach(q => q.forEach(n => { n.t1 = n.t0 + 0.5; notes.push(n); }));
  });
  // звучание с педалью: если клавишу отпустили при нажатой педали — звук до снятия педали
  notes.forEach(n => {
    n.s1 = n.t1; const pe = pedals[n.ch]; if (!pe) return;
    let down = false; for (const [t, on] of pe) { if (t > n.t1) break; down = on; }
    if (down) { const up = pe.find(([t, on]) => t > n.t1 && !on); n.s1 = up ? up[0] : dur + 2; }
    n.s1 = Math.max(n.t1, Math.min(n.s1, n.t0 + 12));
  });
  notes.sort((a, b) => a.t0 - b.t0);
  return { notes, ctl, dur: Math.max(dur, ...notes.map(n => n.t1)), names: tracks.map(t => t.name) };
}

/* ---------- Синтезированный рояль ---------- */
let AC = null, master, wet, dry, wave;
function audio() {
  if (AC) { if (AC.state === "suspended") AC.resume(); return AC; }
  AC = new (window.AudioContext || window.webkitAudioContext)();
  master = AC.createGain(); master.gain.value = 0.55;
  const comp = AC.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 3;
  master.connect(comp); comp.connect(AC.destination);
  dry = AC.createGain(); dry.connect(master);
  const conv = AC.createConvolver(), len = AC.sampleRate * 2.8, ir = AC.createBuffer(2, len, AC.sampleRate);
  for (let c = 0; c < 2; c++) { const b = ir.getChannelData(c); for (let i = 0; i < len; i++) b[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 3.2) * (i < 400 ? i / 400 : 1); }
  conv.buffer = ir; wet = AC.createGain(); wet.gain.value = 0.32; wet.connect(conv); conv.connect(master);
  const N = 24, re = new Float32Array(N), im = new Float32Array(N);
  for (let h = 1; h < N; h++) im[h] = (h === 1 ? 1 : 0.62 / Math.pow(h, 1.35)) * (h % 7 === 0 ? 0.3 : 1);
  wave = AC.createPeriodicWave(re, im);
  return AC;
}
function voice(m, vel, t0, t1, pan, vol, rev) {
  const f = 440 * Math.pow(2, (m - 69) / 12), v = Math.pow(vel / 127, 1.6) * vol;
  const g = AC.createGain(), lp = AC.createBiquadFilter(), pn = AC.createStereoPanner ? AC.createStereoPanner() : null;
  lp.type = "lowpass"; const bright = Math.min(16000, f * (3 + vel / 18));
  lp.frequency.setValueAtTime(bright, t0); lp.frequency.exponentialRampToValueAtTime(Math.max(f * 1.6, 300), t0 + 1.2 + (100 - m) / 40);
  const tau = Math.max(0.35, 2.6 - (m - 30) / 32); // низкие ноты звучат дольше
  g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(v * 0.33, t0 + 0.006);
  g.gain.setTargetAtTime(v * 0.12, t0 + 0.006, 0.18); g.gain.setTargetAtTime(0.0001, t0 + 0.35, tau);
  const end = Math.max(t1, t0 + 0.05); g.gain.cancelScheduledValues(end); g.gain.setTargetAtTime(0, end, 0.09);
  const o1 = AC.createOscillator(), o2 = AC.createOscillator();
  o1.setPeriodicWave(wave); o2.setPeriodicWave(wave); o1.frequency.value = f; o2.frequency.value = f; o1.detune.value = -2.5; o2.detune.value = 3;
  const mix = AC.createGain(); mix.gain.value = 0.5; o1.connect(mix); o2.connect(mix); mix.connect(lp); lp.connect(g);
  let out = g; if (pn) { pn.pan.value = pan; g.connect(pn); out = pn; }
  out.connect(dry); const s = AC.createGain(); s.gain.value = rev; out.connect(s); s.connect(wet);
  const stop = end + 0.6; o1.start(t0); o2.start(t0); o1.stop(stop); o2.stop(stop);
  return { g, o1, o2, end: stop };
}

/* ---------- Стили ---------- */
function css() {
  if (document.getElementById("mp-css")) return;
  const st = document.createElement("style"); st.id = "mp-css";
  st.textContent = `
.mp{--m-bg:#0c0918;--m-bg2:#161127;--m-ink:#f6eedf;--m-mute:#a99fbd;--m-gold:#f2c46d;--m-line:#2b2342;background:radial-gradient(120% 80% at 50% 0%,#2a1838 0%,var(--m-bg) 60%);color:var(--m-ink);border-radius:18px;padding:18px clamp(10px,3vw,24px) 22px;font-family:var(--sans,system-ui,sans-serif)}
.mp *{box-sizing:border-box;min-width:0}
.mp-head{text-align:center;margin-bottom:14px}
.mp-head h3{margin:0;font:700 clamp(26px,4.6vw,38px)/1.1 var(--display,var(--serif,Georgia,serif));color:var(--m-gold);letter-spacing:.01em}
.mp-head p{margin:6px auto 0;color:var(--m-mute);font-size:15px;max-width:600px;line-height:1.5}
.mp-pieces{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;margin:0 0 14px}
.mp-piece{display:flex;gap:12px;align-items:center;text-align:left;padding:12px 14px;border-radius:14px;border:1px solid var(--m-line);background:var(--m-bg2);color:var(--m-ink);cursor:pointer;font:inherit;min-height:56px}
.mp-piece b{display:block;font:700 17px/1.2 var(--serif,Georgia,serif)}
.mp-piece small{display:block;color:var(--m-mute);font-size:13px;margin-top:3px;line-height:1.35}
.mp-piece i{flex:none;width:36px;height:36px;border-radius:50%;display:grid;place-items:center;background:#241c38;color:var(--m-gold);font-style:normal;font-size:15px}
.mp-piece[aria-pressed=true]{border-color:var(--m-gold);box-shadow:0 0 0 1px var(--m-gold),0 0 22px #f2c46d33}
.mp-piece[aria-pressed=true] i{background:var(--m-gold);color:#1a1226}
.mp-stage{position:relative;border-radius:16px;overflow:hidden;border:1px solid var(--m-line);background:#07050f}
.mp-stage canvas{display:block;width:100%;touch-action:none;cursor:pointer}
.mp-legend{position:absolute;left:12px;top:10px;display:flex;flex-wrap:wrap;gap:6px 14px;font-size:13px;color:var(--m-mute);pointer-events:none}
.mp-legend span::before{content:"";display:inline-block;width:10px;height:10px;border-radius:50%;background:var(--c);box-shadow:0 0 8px var(--c);margin-right:6px;vertical-align:-1px}
.mp-ctrl{display:flex;align-items:center;gap:12px;margin-top:14px}
.mp-play{flex:none;width:52px;height:52px;border-radius:50%;border:0;background:var(--m-gold);color:#1a1226;font-size:20px;cursor:pointer;box-shadow:0 0 18px #f2c46d55}
.mp-again{flex:none;min-height:44px;padding:0 14px;border-radius:999px;border:1px solid var(--m-line);background:var(--m-bg2);color:var(--m-ink);font:600 14px var(--sans,sans-serif);cursor:pointer}
.mp-bar{flex:1;display:flex;flex-direction:column;gap:5px}
.mp-bar input{width:100%;accent-color:var(--m-gold);height:24px}
.mp-time{display:flex;justify-content:space-between;color:var(--m-mute);font-size:12.5px;font-variant-numeric:tabular-nums}
.mp-now{color:var(--m-ink);font:600 14px var(--sans,sans-serif)}
.mp button:focus-visible,.mp input:focus-visible{outline:3px solid var(--m-gold);outline-offset:2px}
.mp-about{color:var(--m-mute);font-size:14.5px;max-width:640px;margin:16px auto 0;text-align:center;line-height:1.55}
.mp-about b{color:var(--m-ink)}
.mp-tap{color:var(--m-mute);font-size:13px;text-align:center;margin-top:8px}
@media (max-width:520px){.mp-again span{display:none}}`;
  document.head.appendChild(st);
}

/* ---------- Монтирование ---------- */
function mount(pane, opt) {
  css();
  const D = opt.data || {}, ui = Object.assign({ play: "Играть", pause: "Пауза", again: "С начала", tap: "Клавиши можно нажимать и самому.", loading: "Рояль настраивается…", err: "Не удалось загрузить ноты." }, D.ui || {});
  const pieces = D.pieces || [];
  pane.innerHTML = `<div class="mp">
    <div class="mp-head"><h3>${esc(D.title || "Волшебный рояль")}</h3>${D.subtitle ? `<p>${esc(D.subtitle)}</p>` : ""}</div>
    <div class="mp-pieces">${pieces.map((p, i) => `<button type="button" class="mp-piece" data-i="${i}" aria-pressed="${i ? "false" : "true"}"><i>♪</i><span><b>${esc(p.title)}</b>${p.sub ? `<small>${esc(p.sub)}</small>` : ""}</span></button>`).join("")}</div>
    <div class="mp-stage"><canvas></canvas><div class="mp-legend"></div></div>
    <div class="mp-ctrl"><button type="button" class="mp-play" aria-label="${esc(ui.play)}">▶</button>
      <div class="mp-bar"><div class="mp-now"></div><input type="range" min="0" max="1000" value="0" aria-label="позиция"><div class="mp-time"><span class="a">0:00</span><span class="b">0:00</span></div></div>
      <button type="button" class="mp-again">↺ <span>${esc(ui.again)}</span></button></div>
    <div class="mp-tap">${esc(ui.tap)}</div>
    ${D.about ? `<div class="mp-about">${D.about}</div>` : ""}</div>`;
  const $ = s => pane.querySelector(s), cv = $("canvas"), cx = cv.getContext("2d"), playB = $(".mp-play"), range = $(".mp-bar input");
  const cache = {};
  let cur = null, piece = null, playing = false, startAt = 0, offset = 0, nextIdx = 0, voices = [], timer = 0, raf = 0, lo = 21, hi = 108, W = 0, H = 0, dpr = 1;
  const sparks = [], userOn = {};

  const load = async i => {
    piece = pieces[i]; stop(); offset = 0; cur = null; $(".mp-now").textContent = ui.loading;
    pane.querySelectorAll(".mp-piece").forEach((b, k) => b.setAttribute("aria-pressed", k === i ? "true" : "false"));
    const hands = piece.hands || [];
    $(".mp-legend").innerHTML = hands.map(h => `<span style="--c:${esc(h.color)}">${esc(h.name)}</span>`).join("");
    try {
      if (!cache[piece.midi]) { const r = await fetch(piece.midi); if (!r.ok) throw 0; cache[piece.midi] = parseMidi(await r.arrayBuffer()); }
      if (pieces[i] !== piece) return;
      cur = cache[piece.midi];
      const col = {}; hands.forEach(h => col[h.track] = h.color);
      cur.notes.forEach(n => n.c = col[n.track] || hands[0] && hands[0].color || "#f2c46d");
      let mn = 127, mx = 0; cur.notes.forEach(n => { mn = Math.min(mn, n.m); mx = Math.max(mx, n.m); });
      lo = Math.max(21, mn - 2); hi = Math.min(108, mx + 2); while (isBlack(lo)) lo--; while (isBlack(hi)) hi++;
      $(".mp-now").textContent = piece.title; $(".mp-time .b").textContent = fmtT(cur.dur); size(); draw(0);
    } catch (e) { $(".mp-now").textContent = ui.err; }
  };

  // геометрия клавиатуры
  let keys = [];
  function size() {
    dpr = Math.min(2, window.devicePixelRatio || 1); W = cv.clientWidth || pane.clientWidth || 600;
    H = Math.round(Math.min(460, Math.max(280, W * 0.52)));
    cv.width = W * dpr; cv.height = H * dpr; cv.style.height = H + "px"; cx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const whites = []; for (let m = lo; m <= hi; m++) if (!isBlack(m)) whites.push(m);
    const ww = W / whites.length, kh = Math.round(Math.min(150, Math.max(78, H * 0.3))); keys = [];
    whites.forEach((m, i) => keys[m] = { x: i * ww, w: ww, b: false, top: H - kh, h: kh });
    for (let m = lo; m <= hi; m++) if (isBlack(m) && keys[m - 1]) { const w = ww * 0.6; keys[m] = { x: keys[m - 1].x + ww - w / 2, w, b: true, top: H - kh, h: kh * 0.62 }; }
  }
  const keyAt = (x, y) => { let hit = null; for (let m = lo; m <= hi; m++) { const k = keys[m]; if (k && k.b && x >= k.x && x <= k.x + k.w && y >= k.top && y <= k.top + k.h) return m; }
    for (let m = lo; m <= hi; m++) { const k = keys[m]; if (k && !k.b && x >= k.x && x <= k.x + k.w && y >= k.top) hit = m; } return hit; };

  const now = () => playing ? AC.currentTime - startAt : offset;
  function schedule() {
    if (!playing || !cur) return;
    const t = now(), ahead = t + 0.45;
    while (nextIdx < cur.notes.length && cur.notes[nextIdx].t0 < ahead) {
      const n = cur.notes[nextIdx++]; if (n.t0 < t - 0.05) continue;
      const c = cur.ctl[n.ch] || { vol: 100, pan: 64, rev: 40 };
      voices.push(voice(n.m, n.v, startAt + n.t0, startAt + n.s1, (c.pan - 64) / 64 * 0.7, c.vol / 110, 0.25 + c.rev / 127 * 0.6));
    }
    const ct = AC.currentTime; voices = voices.filter(v => v.end > ct);
    if (t > cur.dur + 1.2) { stop(); offset = 0; draw(0); }
  }
  function play() {
    if (!cur) return; audio(); playing = true; startAt = AC.currentTime + 0.08 - offset;
    nextIdx = cur.notes.findIndex(n => n.t0 >= offset - 0.01); if (nextIdx < 0) nextIdx = cur.notes.length;
    playB.textContent = "❚❚"; playB.setAttribute("aria-label", ui.pause);
    clearInterval(timer); timer = setInterval(schedule, 40); schedule(); loop();
  }
  function stop() {
    if (playing) offset = now(); playing = false; clearInterval(timer);
    if (AC) { const t = AC.currentTime; voices.forEach(v => { try { v.g.gain.cancelScheduledValues(t); v.g.gain.setTargetAtTime(0, t, 0.05); v.o1.stop(t + 0.3); v.o2.stop(t + 0.3); } catch (e) {} }); }
    voices = []; playB.textContent = "▶"; playB.setAttribute("aria-label", ui.play);
  }
  function loop() {
    cancelAnimationFrame(raf);
    const step = () => {
      if (!pane.isConnected) { stop(); return; }
      const t = now(); draw(t);
      if (cur) { range.value = Math.round(t / cur.dur * 1000); $(".mp-time .a").textContent = fmtT(Math.min(t, cur.dur)); }
      if (playing || sparks.length || Object.keys(userOn).length) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
  }

  // отрисовка
  const VIEW = 3.2; // секунд падения
  let lastLit = {};
  function draw(t) {
    if (!W) size();
    cx.clearRect(0, 0, W, H);
    const kt = keys[lo] ? keys[lo].top : H - 100;
    const g = cx.createLinearGradient(0, 0, 0, kt); g.addColorStop(0, "#07050f"); g.addColorStop(1, "#1a1030"); cx.fillStyle = g; cx.fillRect(0, 0, W, kt);
    cx.strokeStyle = "rgba(242,196,109,.06)"; cx.lineWidth = 1; // нотный стан на фоне
    for (let m = lo; m <= hi; m++) if (m % 12 === 0 && keys[m]) { cx.beginPath(); cx.moveTo(keys[m].x + .5, 0); cx.lineTo(keys[m].x + .5, kt); cx.stroke(); }
    const lit = {};
    if (cur) {
      // падающие ноты
      for (const n of cur.notes) {
        if (n.t0 > t + VIEW) break; if (n.t1 < t) continue;
        const k = keys[n.m]; if (!k) continue;
        const y1 = kt - (n.t0 - t) / VIEW * kt, y0 = kt - (n.t1 - t) / VIEW * kt;
        const top = Math.max(0, y0), bot = Math.min(kt, y1); if (bot <= top) { if (n.t0 <= t) lit[n.m] = n.c; continue; }
        const pad = k.b ? 1 : Math.max(1, k.w * 0.14);
        cx.globalAlpha = 0.25 + n.v / 127 * 0.65; cx.fillStyle = n.c; cx.shadowColor = n.c; cx.shadowBlur = 10;
        rr(k.x + pad, top, k.w - pad * 2, bot - top, Math.min(5, k.w / 3)); cx.fill();
        cx.shadowBlur = 0; cx.globalAlpha = 1;
        if (n.t0 <= t && n.t1 > t) lit[n.m] = n.c;
      }
    }
    Object.keys(userOn).forEach(m => lit[m] = "#fff3c9");
    // искры при новом ударе
    Object.keys(lit).forEach(m => { if (!lastLit[m] && keys[m]) for (let i = 0; i < 5; i++) sparks.push({ x: keys[m].x + keys[m].w / 2, y: kt, vx: (Math.random() - .5) * 1.6, vy: -1 - Math.random() * 2.2, l: 1, c: lit[m] }); });
    lastLit = lit;
    for (let i = sparks.length - 1; i >= 0; i--) { const s = sparks[i]; s.x += s.vx; s.y += s.vy; s.vy += 0.03; s.l -= 0.025; if (s.l <= 0) { sparks.splice(i, 1); continue; }
      cx.globalAlpha = s.l; cx.fillStyle = s.c; cx.beginPath(); cx.arc(s.x, s.y, 1.6, 0, 7); cx.fill(); }
    cx.globalAlpha = 1;
    // светящаяся линия над клавиатурой
    const lg = cx.createLinearGradient(0, 0, W, 0); lg.addColorStop(0, "rgba(242,196,109,.1)"); lg.addColorStop(.5, "rgba(242,196,109,.8)"); lg.addColorStop(1, "rgba(242,196,109,.1)");
    cx.fillStyle = lg; cx.fillRect(0, kt - 2, W, 2);
    // клавиатура
    for (let m = lo; m <= hi; m++) { const k = keys[m]; if (!k || k.b) continue;
      const c = lit[m]; const kg = cx.createLinearGradient(0, k.top, 0, k.top + k.h);
      if (c) { kg.addColorStop(0, "#fff"); kg.addColorStop(1, c); } else { kg.addColorStop(0, "#fbf6ea"); kg.addColorStop(1, "#ddd3bf"); }
      cx.fillStyle = kg; rr(k.x + .5, k.top, k.w - 1, k.h, Math.min(5, k.w / 4), true); cx.fill();
      if (c) { cx.shadowColor = c; cx.shadowBlur = 18; cx.fillStyle = c; cx.globalAlpha = .55; cx.fillRect(k.x + 1, k.top, k.w - 2, 6); cx.globalAlpha = 1; cx.shadowBlur = 0; }
      if (m % 12 === 0 && k.w > 13) { cx.fillStyle = "rgba(60,40,70,.55)"; cx.font = "600 " + Math.min(11, k.w * .45) + "px system-ui"; cx.textAlign = "center"; cx.fillText("C" + (m / 12 - 1), k.x + k.w / 2, k.top + k.h - 7); }
    }
    for (let m = lo; m <= hi; m++) { const k = keys[m]; if (!k || !k.b) continue;
      const c = lit[m]; const kg = cx.createLinearGradient(0, k.top, 0, k.top + k.h);
      if (c) { kg.addColorStop(0, "#2a2133"); kg.addColorStop(1, c); } else { kg.addColorStop(0, "#2c2538"); kg.addColorStop(1, "#0b0811"); }
      cx.fillStyle = kg; if (c) { cx.shadowColor = c; cx.shadowBlur = 16; } rr(k.x, k.top, k.w, k.h, Math.min(3, k.w / 4), true); cx.fill(); cx.shadowBlur = 0;
    }
  }
  function rr(x, y, w, h, r, bottomOnly) {
    cx.beginPath(); const R = Math.max(0, Math.min(r, w / 2, h / 2));
    if (bottomOnly) { cx.moveTo(x, y); cx.lineTo(x + w, y); cx.lineTo(x + w, y + h - R); cx.quadraticCurveTo(x + w, y + h, x + w - R, y + h); cx.lineTo(x + R, y + h); cx.quadraticCurveTo(x, y + h, x, y + h - R); cx.closePath(); return; }
    cx.moveTo(x + R, y); cx.arcTo(x + w, y, x + w, y + h, R); cx.arcTo(x + w, y + h, x, y + h, R); cx.arcTo(x, y + h, x, y, R); cx.arcTo(x, y, x + w, y, R); cx.closePath();
  }

  // управление
  playB.onclick = () => { if (playing) { stop(); loop(); } else play(); };
  $(".mp-again").onclick = () => { stop(); offset = 0; play(); };
  range.oninput = () => { if (!cur) return; const was = playing; stop(); offset = range.value / 1000 * cur.dur; draw(offset); $(".mp-time .a").textContent = fmtT(offset); if (was) play(); };
  pane.querySelectorAll(".mp-piece").forEach(b => b.onclick = () => { load(+b.dataset.i).then(() => { if (cur) play(); }); });
  // играть самому
  const held = {};
  cv.addEventListener("pointerdown", e => {
    const r = cv.getBoundingClientRect(), m = keyAt(e.clientX - r.left, e.clientY - r.top); if (m == null) return;
    audio(); const t = AC.currentTime; held[e.pointerId] = { m, v: voice(m, 90, t, t + 30, 0, 1, 0.4) }; userOn[m] = 1; loop();
    try { cv.setPointerCapture(e.pointerId); } catch (x) {}
  });
  const up = e => { const h = held[e.pointerId]; if (!h) return; delete held[e.pointerId]; delete userOn[h.m];
    const t = AC.currentTime; try { h.v.g.gain.cancelScheduledValues(t); h.v.g.gain.setTargetAtTime(0, t, 0.12); h.v.o1.stop(t + 0.8); h.v.o2.stop(t + 0.8); } catch (x) {} loop(); };
  cv.addEventListener("pointerup", up); cv.addEventListener("pointercancel", up);
  let rt = 0; const onR = () => { clearTimeout(rt); rt = setTimeout(() => { if (!pane.isConnected) { window.removeEventListener("resize", onR); return; } size(); draw(now()); }, 120); };
  window.addEventListener("resize", onR);
  document.addEventListener("visibilitychange", () => { if (document.hidden && playing) { stop(); } });
  if (pieces.length) load(0);
}
window.LitmirMagicPiano = { mount, parseMidi };
})();
