const D = JSON.parse(document.getElementById("data").textContent);
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const ZC = ["#b98a2c", "#0f9f90", "#9d84e6"];
const fmt = v => Math.round(v).toLocaleString("en-US");
const hr = h => `${h % 12 || 12} ${h < 12 ? "AM" : "PM"}`;
const sum = a => a.reduce((x, y) => x + y, 0);
const PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4v16l13-8z"/></svg>', PAUSE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 4h4v16H6zM14 4h4v16h-4z"/></svg>';

function el(tag, attrs = {}, parent, text) {
  const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const k in attrs) n.setAttribute(k, attrs[k]);
  if (text != null) n.textContent = text;
  if (parent) parent.append(n);
  return n;
}

/* ---------- Reveal, progress, navigation ---------- */
const seen = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add("in"); seen.unobserve(e.target); } }), {rootMargin: "0px 0px -8%"});
$$(".rv,.go").forEach(n => seen.observe(n));
const prog = $("#prog");
const onScroll = () => { prog.style.transform = `scaleX(${scrollY / Math.max(1, document.documentElement.scrollHeight - innerHeight)})`; };
addEventListener("scroll", onScroll, {passive: true}); onScroll();
const spy = new IntersectionObserver(es => es.forEach(e => {
  if (e.isIntersecting) $$(".nav li a").forEach(a => a.getAttribute("href") === "#" + e.target.id ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current"));
}), {rootMargin: "-40% 0px -55%"});
$$("section[id]").forEach(s => spy.observe(s));
$$(".menu a").forEach(a => a.addEventListener("click", () => { a.closest("details").open = false; }));
$$(".copy").forEach(b => b.addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(b.closest(".code").querySelector("pre").textContent); b.textContent = "Copied"; } catch { b.textContent = "Select text"; }
  setTimeout(() => { b.textContent = "Copy"; }, 1600);
}));

/* ---------- Hero: a city lit by the real hourly averages ---------- */
(() => {
  const cv = $("#city"), g = cv.getContext("2d"), W = 660, H = 452, GROUND = 346, KWH = 250;
  const LIT = ["#f3d68f", "#9be0d4", "#cdbcf8"], RANGE = [[34, 286], [306, 452], [472, 626]];
  let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const peak = [0, 1, 2].map(z => Math.max(...D.hours.map(r => r[z])));
  const towers = [], windows = [[], [], []];
  RANGE.forEach(([a, b], z) => {
    let x = a; const mine = [];
    while (x < b - 26) {
      const cols = Math.min(3 + Math.floor(rnd() * 3), Math.floor((b - x - 6) / 10));
      if (cols < 2) break;
      mine.push({x, cols, rows: 6 + Math.floor(rnd() * 8), z}); x += cols * 10 + 10;
    }
    // Every district needs at least enough windows for its busiest hour
    const need = peak[z] / KWH * 1.12;
    while (sum(mine.map(t => t.cols * t.rows)) < need) mine[Math.floor(rnd() * mine.length)].rows += 1;
    for (const t of mine) {
      t.w = t.cols * 10 + 4; t.h = t.rows * 12 + 10; towers.push(t);
      for (let r = 0; r < t.rows; r++) for (let c = 0; c < t.cols; c++) windows[z].push([t.x + 5 + c * 10, GROUND - t.h + 8 + r * 12, rnd()]);
    }
    windows[z].sort((p, q) => p[2] - q[2]);
  });
  const stars = Array.from({length: 70}, () => [rnd() * W, rnd() * 200, rnd() * 1.1 + .4, rnd() * 6]);
  const hub = [330, 428], ends = RANGE.map(([a, b]) => (a + b) / 2);
  const curve = (z, t) => { // cable from the substation to a district
    const p = [hub, [hub[0], 372], [ends[z], 414], [ends[z], GROUND + 4]], u = 1 - t;
    return [0, 1].map(i => u ** 3 * p[0][i] + 3 * u * u * t * p[1][i] + 3 * u * t * t * p[2][i] + t ** 3 * p[3][i]);
  };
  const wire = (t, y) => [12 + 636 * t, y + 4 * 44 * t * (1 - t)];

  function pylon(x, top) {
    g.beginPath();
    g.moveTo(x - 17, GROUND); g.lineTo(x - 4, top); g.lineTo(x + 4, top); g.lineTo(x + 17, GROUND);
    for (let i = 0; i < 6; i++) { const f = i / 6, k = (i + 1) / 6, y1 = GROUND - (GROUND - top) * f, y2 = GROUND - (GROUND - top) * k, a = 17 - 13 * f, b = 17 - 13 * k; g.moveTo(x - a, y1); g.lineTo(x + b, y2); g.moveTo(x + a, y1); g.lineTo(x - b, y2); }
    for (const y of [top + 8, top + 28]) { g.moveTo(x - 24, y); g.lineTo(x + 24, y); }
    g.stroke();
  }
  function glow(x, y, r, color, a) {
    const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, color); q.addColorStop(1, "transparent");
    g.globalAlpha = a; g.fillStyle = q; g.fillRect(x - r, y - r, r * 2, r * 2); g.globalAlpha = 1;
  }
  let hour = 16, playing = !calm, visible = true, last = 0, clock = 0;
  const at = h => { const i = Math.floor(h) % 24, f = h - Math.floor(h); return D.hours[i].map((v, z) => v + (D.hours[(i + 1) % 24][z] - v) * f); };

  function draw() {
    const s = cv.width / W; g.setTransform(s, 0, 0, s, 0, 0); g.clearRect(0, 0, W, H);
    const load = at(hour), day = Math.max(0, Math.sin((hour - 6) / 13 * Math.PI)) * (hour > 6 && hour < 19 ? 1 : 0);
    g.fillStyle = "#e9f0ee";
    for (const [x, y, r, p] of stars) { g.globalAlpha = (1 - day) * (.35 + .35 * Math.sin(clock * 1.4 + p)) ; g.fillRect(x, y, r, r); }
    g.globalAlpha = 1;
    const sun = hour >= 6 && hour < 19, t = sun ? (hour - 6) / 13 : ((hour + 5) % 24) / 11, x = 40 + 580 * t, y = 236 - 186 * Math.sin(Math.PI * t);
    glow(x, y, sun ? 150 : 90, sun ? "rgba(220,196,141,.6)" : "rgba(197,178,242,.5)", .8);
    g.fillStyle = sun ? "#f6ebcd" : "#ddd3f7"; g.beginPath(); g.arc(x, y, sun ? 19 : 14, 0, 7); g.fill();
    // Transmission line
    g.lineWidth = 1.4; g.strokeStyle = "#48747a"; pylon(12, 96); pylon(648, 96);
    for (const y0 of [104, 124]) {
      g.beginPath(); for (let i = 0; i <= 40; i++) { const [a, b] = wire(i / 40, y0); i ? g.lineTo(a, b) : g.moveTo(a, b); }
      g.strokeStyle = "rgba(143,196,189,.4)"; g.lineWidth = 1; g.stroke();
      for (let k = 0; k < 2; k++) { const [a, b] = wire((clock * .16 + k / 2 + (y0 === 124 ? .25 : 0)) % 1, y0); glow(a, b, 11, "#f6ebcd", .95); }
    }
    ends.forEach((x, z) => glow(x, GROUND - 40, 170, LIT[z], .05 + .17 * load[z] / 44000));
    for (const b of towers) {
      const q = g.createLinearGradient(0, GROUND - b.h, 0, GROUND); q.addColorStop(0, "#2a4548"); q.addColorStop(1, "#0d1619");
      g.fillStyle = q; g.fillRect(b.x, GROUND - b.h, b.w, b.h);
    }
    windows.forEach((list, z) => {
      const n = load[z] / KWH;
      list.forEach(([x, y], i) => {
        const a = Math.min(1, Math.max(0, n - i));
        g.fillStyle = "rgba(3,5,6,.55)"; g.fillRect(x, y, 6, 7);
        if (a) { g.globalAlpha = a; g.fillStyle = LIT[z]; g.fillRect(x, y, 6, 7); g.globalAlpha = 1; }
      });
    });
    g.fillStyle = "#263e40"; g.fillRect(0, GROUND, W, 2);
    // Underground cables: more pulses when a zone uses more
    ends.forEach((_, z) => {
      g.beginPath(); for (let i = 0; i <= 30; i++) { const p = curve(z, i / 30); i ? g.lineTo(...p) : g.moveTo(...p); }
      g.strokeStyle = "rgba(143,196,189,.28)"; g.lineWidth = 3; g.stroke();
      for (let k = 0; k < 16; k++) { const a = Math.min(1, Math.max(0, load[z] / 2800 - k)); if (a) { const [px, py] = curve(z, ((k * 7 % 16) / 16 + clock * .2) % 1); glow(px, py, 8, LIT[z], a); } }
    });
    g.fillStyle = "#10191d"; g.strokeStyle = "#8fc4bd"; g.lineWidth = 1.500; g.beginPath(); g.roundRect(hub[0] - 21, hub[1] - 16, 42, 34, 8); g.fill(); g.stroke();
    g.fillStyle = "#f6ebcd"; g.beginPath(); [[3, -11], [-8, 3], [-1, 3], [-3, 13], [8, -2], [1, -2]].forEach(([a, b], i) => i ? g.lineTo(hub[0] + a, hub[1] + b) : g.moveTo(hub[0] + a, hub[1] + b)); g.fill();
  }
  const slider = $("#hour"), pp = $("#pp"); let shown = -1;
  function text() {
    const h = Math.floor(hour) % 24; if (h === shown) return; shown = h;
    $("#clock").textContent = hr(h); slider.value = h; slider.setAttribute("aria-valuetext", hr(h));
    D.hours[h].forEach((v, z) => { $("#l" + z).textContent = fmt(v); }); $("#l3").textContent = fmt(sum(D.hours[h]));
  }
  const btn = () => { pp.innerHTML = playing ? PAUSE : PLAY; pp.setAttribute("aria-label", playing ? "Pause the animation" : "Play the animation"); };
  function frame(now) {
    const dt = Math.min(.05, (now - last) / 1000); last = now;
    if (visible && playing) { clock += dt; hour = (hour + dt * .8) % 24; text(); draw(); }
    if (playing) requestAnimationFrame(frame);
  }
  const start = () => { last = performance.now(); requestAnimationFrame(frame); };
  pp.addEventListener("click", () => { playing = !playing; btn(); if (playing) start(); });
  slider.addEventListener("input", () => { hour = +slider.value; if (playing) { playing = false; btn(); } text(); draw(); });
  new ResizeObserver(() => { const w = cv.clientWidth * Math.min(2, devicePixelRatio || 1); cv.width = w; cv.height = w * H / W; draw(); }).observe(cv);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; }).observe(cv);
  if (calm) hour = 20;
  btn(); text(); if (playing) start();
})();

/* ---------- Objective 1: one reading, step by step ---------- */
(() => {
  const chips = $$("#samples .chip"), max = Math.max(...D.samples.map(s => sum(s.z)));
  function show(i) {
    const s = D.samples[i], total = sum(s.z);
    chips.forEach((c, k) => c.setAttribute("aria-pressed", k === i));
    $("#stamp").textContent = s.t; $("#dow").textContent = s.d; $("#downame").textContent = DAYS[s.d]; $("#hh").textContent = s.h; $("#hhname").textContent = hr(s.h);
    s.z.forEach((v, z) => { $("#zb" + z).style.width = v / Math.max(...D.samples.flatMap(q => q.z)) * 100 + "%"; $("#zv" + z).textContent = v.toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2}); $("#sb" + z).style.width = v / max * 100 + "%"; });
    $("#sv").textContent = total.toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2});
  }
  chips.forEach((c, i) => c.addEventListener("click", () => show(i))); show(0);
})();

/* ---------- Objective 2: January, stacked by zone ---------- */
(() => {
  const svg = $("#january"), out = $("#janread"), chips = $$("#janzones .chip"), N = D.january.length, H = 380, L = 44, R = 6, T = 10, B = 30, MAX = 110000;
  let on = [true, true, true], pick = 17 * 24 + 18, w = 0, cross;
  const X = i => L + (w - L - R) * i / (N - 1), Y = v => T + (H - T - B) * (1 - v / MAX);
  const label = i => `${DAYS[(6 + Math.floor(i / 24)) % 7]}, January ${Math.floor(i / 24) + 1}, ${hr(i % 24)}`;
  function mark() {
    cross.setAttribute("x1", X(pick)); cross.setAttribute("x2", X(pick));
    const r = D.january[pick], names = [0, 1, 2].filter(z => on[z]);
    out.replaceChildren(); const b = document.createElement("b"); b.textContent = names.length ? `${fmt(sum(names.map(z => r[z])))} kWh` : "Pick a zone";
    out.append(b, names.length ? ` on ${label(pick)}` + (names.length > 1 ? ` (${names.map(z => `Zone ${z + 1}: ${fmt(r[z])}`).join(", ")})` : "") : "");
  }
  function draw() {
    w = svg.clientWidth; if (!w) return;
    svg.setAttribute("viewBox", `0 0 ${w} ${H}`); svg.replaceChildren();
    for (let v = 0; v <= 100000; v += 25000) { el("line", {x1: L, x2: w - R, y1: Y(v), y2: Y(v), stroke: "rgba(143,196,189,.16)"}, svg); el("text", {x: L - 8, y: Y(v) + 4, "text-anchor": "end"}, svg, v ? v / 1000 + "K" : "0"); }
    for (let d = 1; d < 31; d += w < 560 ? 14 : 7) el("text", {x: X(d * 24), y: H - 8, "text-anchor": X(d * 24) > w - 40 ? "end" : "middle"}, svg, "Mon Jan " + (d + 1));
    const area = el("g", {class: "wipe"}, svg); let base = new Array(N).fill(0);
    [0, 1, 2].forEach(z => {
      if (!on[z]) return;
      const top = base.map((b, i) => b + D.january[i][z]);
      el("path", {d: "M" + top.map((v, i) => `${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join("L") + "L" + base.map((v, i) => `${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).reverse().join("L") + "Z", fill: ZC[z], stroke: "#0a1115", "stroke-width": w < 700 ? 0 : 1.2, "stroke-linejoin": "round"}, area);
      base = top;
    });
    cross = el("line", {y1: T, y2: H - B, stroke: "#fff", "stroke-width": 1.500}, svg); mark();
  }
  const move = e => { const x = e.clientX - svg.getBoundingClientRect().left; pick = Math.max(0, Math.min(N - 1, Math.round((x - L) / (w - L - R) * (N - 1)))); mark(); };
  svg.addEventListener("pointermove", move); svg.addEventListener("pointerdown", move);
  svg.addEventListener("keydown", e => { const k = {ArrowRight: 1, ArrowLeft: -1, ArrowUp: 24, ArrowDown: -24}[e.key]; if (k) { e.preventDefault(); pick = Math.max(0, Math.min(N - 1, pick + k)); mark(); } });
  chips.forEach((c, z) => c.addEventListener("click", () => { on[z] = !on[z]; c.setAttribute("aria-pressed", on[z]); draw(); }));
  new ResizeObserver(draw).observe(svg);
})();

/* ---------- Objective 3: heatmap ---------- */
const flat = D.pivot.flat(), LO = Math.min(...flat), HI = Math.max(...flat);
const RAMP = ["#16292c", "#2b5557", "#48847f", "#8fc4bd", "#f6ebcd"].map(c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)));
const shade = v => { const t = (v - LO) / (HI - LO) * 4, i = Math.min(3, Math.floor(t)); return `rgb(${RAMP[i].map((c, k) => Math.round(c + (RAMP[i + 1][k] - c) * (t - i)))})`; };
(() => {
  const svg = $("#heat"), out = $("#heatread"), chips = $$("#heatmode .chip"); let names = true, pick = [3, 20], ring, w, L, cw; const CH = 40, T = 4;
  const day = d => names ? (w < 560 ? DAYS[d].slice(0, 3) : DAYS[d]) : d;
  function mark() {
    const [d, h] = pick; ring.setAttribute("x", L + h * cw); ring.setAttribute("y", T + d * CH);
    out.replaceChildren(); const b = document.createElement("b"); b.textContent = `${fmt(D.pivot[d][h])} kWh`; out.append(b, ` on average, ${DAYS[d]} at ${hr(h)}`);
  }
  function draw() {
    w = svg.clientWidth; if (!w) return; L = names ? (w < 560 ? 38 : 92) : 24; cw = (w - L) / 24; const H = T + 7 * CH + 26;
    svg.setAttribute("viewBox", `0 0 ${w} ${H}`); svg.replaceChildren();
    D.pivot.forEach((row, d) => {
      el("text", {x: L - 10, y: T + d * CH + CH / 2 + 4, "text-anchor": "end"}, svg, day(d));
      row.forEach((v, h) => el("rect", {class: "cell", x: L + h * cw + 1, y: T + d * CH + 1, width: cw - 2, height: CH - 2, rx: 3, fill: shade(v), style: `transition-delay:${h * 45 + d * 25}ms`}, svg));
    });
    for (let h = 0; h < 24; h += w < 760 ? 6 : 2) el("text", {x: L + (h + .5) * cw, y: H - 6, "text-anchor": "middle"}, svg, hr(h));
    ring = el("rect", {width: cw, height: CH, rx: 4, fill: "none", stroke: "#c5b2f2", "stroke-width": 3}, svg); mark();
  }
  const move = e => { const r = svg.getBoundingClientRect(), h = Math.floor((e.clientX - r.left - L) / cw), d = Math.floor((e.clientY - r.top - T) / CH); if (h >= 0 && h < 24 && d >= 0 && d < 7) { pick = [d, h]; mark(); } };
  svg.addEventListener("pointermove", move); svg.addEventListener("pointerdown", move);
  svg.addEventListener("keydown", e => { const k = {ArrowRight: [0, 1], ArrowLeft: [0, -1], ArrowUp: [-1, 0], ArrowDown: [1, 0]}[e.key]; if (k) { e.preventDefault(); pick = [Math.max(0, Math.min(6, pick[0] + k[0])), Math.max(0, Math.min(23, pick[1] + k[1]))]; mark(); } });
  chips.forEach((c, i) => c.addEventListener("click", () => { names = !i; chips.forEach((q, k) => q.setAttribute("aria-pressed", k === i)); draw(); }));
  new ResizeObserver(draw).observe(svg);
})();

/* ---------- Small charts ---------- */
function small(id, H, paint) { const svg = $("#" + id); new ResizeObserver(() => { const w = svg.clientWidth; if (!w) return; svg.setAttribute("viewBox", `0 0 ${w} ${H}`); svg.replaceChildren(); paint(svg, w, H); }).observe(svg); }
function columns(svg, w, H, values, {hot, labels, tops = {}}) {
  const n = values.length, step = w / n, bw = Math.min(24, step * .68), max = Math.max(...values), base = H - 24;
  el("line", {x1: 0, x2: w, y1: base, y2: base, stroke: "rgba(143,196,189,.35)"}, svg);
  values.forEach((v, i) => {
    const h = (base - 24) * v / max, x = i * step + (step - bw) / 2, r = Math.min(4, bw / 2);
    el("path", {d: `M${x} ${base}v${-(h - r)}q0 ${-r} ${r} ${-r}h${bw - 2 * r}q${r} 0 ${r} ${r}v${h - r}z`, fill: hot.includes(i) ? "#dcc48d" : "#48747a"}, svg);
    if (labels[i]) el("text", {x: i ? x + bw / 2 : 0, y: H - 6, "text-anchor": i ? "middle" : "start"}, svg, labels[i]);
    if (tops[i]) el("text", {class: "on", x: Math.max(24, Math.min(w - 24, x + bw / 2)), y: base - h - 8, "text-anchor": "middle"}, svg, tops[i]);
  });
}
const byHour = D.hours.map(sum);
small("f-evening", 210, (s, w, H) => columns(s, w, H, byHour, {hot: [20], labels: {0: "12 AM", 6: "6 AM", 12: "12 PM", 20: "8 PM"}, tops: {6: fmt(byHour[6]), 20: fmt(byHour[20])}}));
small("f-sunday", 210, (s, w, H) => {
  const rest = D.hours.map((_, h) => sum(D.pivot.slice(0, 6).map(r => r[h])) / 6), sun = D.pivot[6], L = 38, X = h => L + (w - L - 6) * h / 23, Y = v => 12 + (H - 40) * (1 - v / 110000);
  for (const v of [0, 50000, 100000]) { el("line", {x1: L, x2: w, y1: Y(v), y2: Y(v), stroke: "rgba(143,196,189,.18)"}, s); el("text", {x: L - 6, y: Y(v) + 4, "text-anchor": "end"}, s, v ? v / 1000 + "K" : "0"); }
  [0, 8, 16].forEach(h => el("text", {x: X(h), y: H - 6, "text-anchor": h ? "middle" : "start"}, s, hr(h)));
  [[rest, "#8fc4bd"], [sun, "#dcc48d"]].forEach(([v, c]) => el("path", {d: "M" + v.map((y, h) => `${X(h)} ${Y(y)}`).join("L"), fill: "none", stroke: c, "stroke-width": 2.500, "stroke-linejoin": "round", class: "wipe"}, s));
  el("text", {class: "on", x: X(8.5), y: Y(sun[8]) + 26}, s, "Sunday"); el("text", {class: "on", x: X(8.5), y: Y(rest[10]) - 14, "text-anchor": "middle"}, s, "Mon to Sat");
});
small("f-friday", 210, (s, w, H) => {
  const ch = D.pivot.map(r => r[12] - r[11]), step = w / 7, zero = 150, k = 118 / Math.max(...ch);
  ch.forEach((v, d) => { const bw = Math.min(24, step * .5), x = d * step + (step - bw) / 2, h = Math.abs(v) * k; el("rect", {x, y: v > 0 ? zero - h : zero, width: bw, height: h, rx: 3, fill: v > 0 ? "#48747a" : "#dcc48d"}, s);
    el("text", {class: v < 0 ? "on" : "", x: x + bw / 2, y: v > 0 ? zero - h - 7 : zero + h + 17, "text-anchor": "middle"}, s, (v > 0 ? "+" : "−") + fmt(Math.abs(v)));
    el("text", {x: x + bw / 2, y: H - 6, "text-anchor": "middle"}, s, DAYS[d].slice(0, 3)); });
  el("line", {x1: 0, x2: w, y1: zero, y2: zero, stroke: "rgba(143,196,189,.5)"}, s);
});
small("f-summer", 210, (s, w, H) => {
  const step = w / 12, bw = Math.min(24, step * .6), base = H - 24, k = (base - 20) / Math.max(...D.months.map(sum));
  D.months.forEach((m, i) => { let y = base; const x = i * step + (step - bw) / 2; m.forEach((v, z) => { const h = v * k; el("rect", {x, y: y - h, width: bw, height: h - 2, rx: z === 2 ? 3 : 0, fill: ZC[z]}, s); y -= h; });
    if (i === 6 || i === 11) el("text", {class: "on", x: Math.min(w - 22, x + bw / 2), y: y - 6, "text-anchor": "middle"}, s, fmt(sum(m)));
    el("text", {x: x + bw / 2, y: H - 6, "text-anchor": "middle"}, s, w < 420 ? MON[i][0] : MON[i]); });
});
small("monday", 230, (s, w, H) => columns(s, w, H, D.pivot[0], {hot: [1], labels: w < 560 ? {1: "1 AM", 8: "8 AM", 14: "2 PM", 20: "8 PM"} : {1: "1 AM", 4: "4 AM", 8: "8 AM", 12: "12 PM", 16: "4 PM", 20: "8 PM"}, tops: {1: fmt(D.pivot[0][1])}}));

/* ---------- Dataset preview ---------- */
$$("#rowpick .chip").forEach((c, i, all) => c.addEventListener("click", () => {
  all.forEach((q, k) => q.setAttribute("aria-pressed", k === i));
  $("#rows-first").hidden = i === 1; $("#rows-last").hidden = i === 0;
}));
