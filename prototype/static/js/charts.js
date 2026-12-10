"use strict";
/* Hand-written SVG charts (no library, nothing loaded from the internet).
   Presentation only: every value drawn is passed in from the server's state. */
const MX = window.MX = window.MX || {};

MX.C = {
  NAVY: "#14294b", TEAL: "#0f9488", RED: "#c62828", RED_DARK: "#a61b1b", GREEN: "#1f7a45",
  INK: "#17202e", MUTED: "#4e5a6c", GRID: "#e6ebf2", AXIS: "#b7c0cc", TRAVEL: "#5b7bb0", SERVE: "#14294b",
  VIOLET: "#6d3fd6", REF: "#5f6673",
};
/* One colour and one dash pattern per policy, fixed by identity (never by rank). Checked with the dataviz
   palette validator over ALL pairs: lightness, chroma, contrast and normal-vision separation pass; the
   closest colour-blind pair (A0_none / NominalPlanner, deltaE 6.7 protan) is in the band that requires a
   second encoding, so every line also has its own dash pattern and a direct label, and every chart has a
   legend. Red and green are kept for demand/shortage and for served/available. */
MX.POLICY_STYLE = {
  A0: { color: "#1f5fbf", dash: "7 4" },
  A0_none: { color: "#e0701f", dash: "2 3" },
  NominalPlanner: { color: "#8c6d1f", dash: "12 4 3 4" },
  A1: { color: "#0f9488", dash: "" },
  A1_cd: { color: "#8b5cf6", dash: "9 3" },
};
MX.style = id => MX.POLICY_STYLE[id] || { color: "#555", dash: "" };

MX.esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
MX.txt = (x, y, s, extra = "") => `<text x="${x}" y="${y}" ${extra}>${MX.esc(s)}</text>`;
MX.niceMax = v => {
  if (!(v > 1)) return 1;
  const p = Math.pow(10, Math.floor(Math.log10(v)));
  for (const m of [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]) if (m * p >= v) return m * p;
  return 10 * p;
};
MX.width = (el, min = 300) => Math.max(Math.floor(el.clientWidth || 520), min);
MX.fmt = (v, d = 0) => v === null || v === undefined ? "–" : Number(v).toFixed(d);

function axes(W, H, L, R, T, B, top, x0, xMax, X, Y, yLabel, xLabel, dp = 0) {
  const { GRID, MUTED, AXIS } = MX.C;
  let g = "";
  for (let k = 0; k <= 4; k++) {
    const v = top * k / 4;
    g += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="${k ? GRID : AXIS}"/>`
      + MX.txt(L - 6, Y(v) + 4, +v.toFixed(dp), `font-size="12" fill="${MUTED}" text-anchor="end"`);
  }
  const span = Math.max(xMax - x0, 1), gap = span <= 8 ? 1 : MX.niceMax(span / 6);
  for (let v = Math.ceil(x0 / gap) * gap; v <= xMax; v += gap)
    g += MX.txt(X(v), H - B + 16, v, `font-size="12" fill="${MUTED}" text-anchor="middle"`);
  g += MX.txt(W - R, H - 2, xLabel, `font-size="12" fill="${MUTED}" text-anchor="end"`);
  g += MX.txt(L - 30, T - 8, yLabel, `font-size="12" fill="${MUTED}"`);
  return g;
}

/* Vertical marks (shocks). Scheduled shocks: red dashed; what-if shocks: red solid band. */
function shockMarks(marks, X, T, Hb, x0, xMax) {
  const { RED, RED_DARK } = MX.C;
  let g = "";
  marks.forEach((m, k) => {
    if (m.x > xMax || m.x < x0) return;
    const x = X(m.x), x2 = X(Math.min(m.end ?? m.x, xMax));
    if (m.whatif) g += `<rect x="${x}" y="${T}" width="${Math.max(x2 - x, 2)}" height="${Hb - T}" fill="${RED}" opacity=".08"/>`;
    g += `<line x1="${x}" x2="${x}" y1="${T}" y2="${Hb}" stroke="${RED}" stroke-width="${m.whatif ? 2 : 1.5}" ${m.whatif ? "" : 'stroke-dasharray="4 3"'}/>`;
    g += MX.txt(x + 4, T + 12 + 13 * (k % 3), m.label, `font-size="12" font-weight="600" fill="${RED_DARK}"`);
  });
  return g;
}

/* Contiguous runs of non-null values, as [[i, v], ...] lists. */
function runsOf(values) {
  const out = []; let cur = null;
  values.forEach((v, i) => {
    if (v === null || v === undefined) { cur = null; return; }
    if (!cur) { cur = []; out.push(cur); }
    cur.push([i, v]);
  });
  return out;
}

/* Line chart. series: [{name, short, color, dash, width, values, lo, hi}] where values may contain null
   (no value at that step: the line breaks). x runs from x0 to xMax (fixed domain).
   alarms: [{x, label}] drawn as violet triangles on the top edge; hlines: [{y, label}] dashed reference lines. */
MX.lineChart = function (el, series, { xMax, x0 = 0, xLabel = "step", yLabel = "", marks = [], dp = 0, direct = true, H = 230, alarms = [], hlines = [] } = {}) {
  const n = Math.max(0, ...series.map(s => s.values.length));
  if (!n || series.every(s => s.values.every(v => v === null || v === undefined))) { el.innerHTML = `<div class="empty">No steps processed yet: press Start or Step.</div>`; return; }
  const W = MX.width(el), L = 44, R = direct ? 96 : 14, T = 22, B = 30;
  const all = series.flatMap(s => (s.hi || []).concat(s.values)).concat(hlines.map(h => h.y)).filter(v => v !== null && v !== undefined);
  let top = MX.niceMax(Math.max(1, ...all));
  if (dp === 0) top = Math.max(4, top);
  if (top >= 4) top = Math.ceil(top / 4) * 4;                      // five ticks, all whole numbers
  const span = Math.max(xMax - x0, 1);
  const X = i => L + (W - L - R) * (i - x0) / span, Y = v => H - B - (H - B - T) * v / top;
  let g = axes(W, H, L, R, T, B, top, x0, xMax, X, Y, yLabel, xLabel, top >= 4 ? 0 : 2);
  g += shockMarks(marks, X, T, H - B, x0, xMax);
  for (const h of hlines) g += `<line x1="${L}" x2="${W - R}" y1="${Y(h.y)}" y2="${Y(h.y)}" stroke="${MX.C.MUTED}" stroke-dasharray="6 4"/>`
    + MX.txt(L + 4, Y(h.y) - 4, h.label, `font-size="12" fill="${MX.C.MUTED}"`);
  for (const s of series) {
    if (s.lo) for (const run of runsOf(s.values)) {
      const idx = run.map(([i]) => i).filter(i => s.lo[i] !== null && s.lo[i] !== undefined);
      if (!idx.length) continue;
      g += `<polygon points="${idx.map(i => `${X(x0 + i)},${Y(s.hi[i])}`).join(" ")} ${idx.map(i => `${X(x0 + i)},${Y(s.lo[i])}`).reverse().join(" ")}" fill="${s.color}" opacity=".15"/>`;
    }
    for (const run of runsOf(s.values)) {
      if (run.length === 1) { g += `<circle cx="${X(x0 + run[0][0])}" cy="${Y(run[0][1])}" r="3" fill="${s.color}"/>`; continue; }
      g += `<polyline points="${run.map(([i, v]) => `${X(x0 + i)},${Y(v)}`).join(" ")}" fill="none" stroke="${s.color}" stroke-width="${s.width || 2.5}" stroke-linejoin="round" ${s.dash ? `stroke-dasharray="${s.dash}"` : ""}/>`;
    }
  }
  alarms.forEach((a, k) => {
    if (a.x < x0 || a.x > xMax) return;
    const x = X(a.x);
    g += `<line x1="${x}" x2="${x}" y1="${T}" y2="${H - B}" stroke="${MX.C.VIOLET}" stroke-width="1.5" stroke-dasharray="2 3"/>`
      + `<path d="M${x - 6},${T - 10} L${x + 6},${T - 10} L${x},${T} Z" fill="${MX.C.VIOLET}" stroke="#fff" stroke-width="1.5" data-tip="${MX.esc(a.label)}"/>`;
  });
  if (direct) {                                     // direct labels beside each line's newest point, nudged apart
    const ends = series.map(s => {
      const r = runsOf(s.values), last = r.length ? r[r.length - 1][r[r.length - 1].length - 1] : null;
      return last && { s, i: last[0], v: last[1], y: Y(last[1]) + 4 };
    }).filter(Boolean).sort((a, b) => a.y - b.y);
    for (let i = 1; i < ends.length; i++) ends[i].y = Math.max(ends[i].y, ends[i - 1].y + 14);
    const over = ends.length ? ends[ends.length - 1].y - (H - B + 4) : 0;
    if (over > 0) ends.forEach(e => e.y -= over);
    for (const e of ends) {
      const x = X(x0 + e.i) + 8;
      g += `<circle cx="${x - 8}" cy="${Y(e.v)}" r="3.5" fill="${e.s.color}"/>`
        + MX.txt(x, e.y, `${e.s.short || e.s.name} ${MX.fmt(e.v, dp)}`, `font-size="12" font-weight="600" fill="${MX.C.INK}" stroke="#fff" stroke-width="3" paint-order="stroke"`);
    }
  }
  const step = (W - L - R) / span;                // hover layer: one hit target per step
  for (let i = 0; i < n; i++) {
    const tip = `${xLabel} ${x0 + i}\n` + series.map(s => `${s.name}: ${MX.fmt(s.values[i], dp)}${s.lo && s.lo[i] !== null && s.lo[i] !== undefined ? ` (${s.lo[i]} to ${s.hi[i]})` : ""}`).join("\n");
    g += `<rect x="${X(x0 + i) - step / 2}" y="${T}" width="${step}" height="${H - B - T}" fill="transparent" data-tip="${MX.esc(tip)}"/>`;
  }
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${MX.esc(yLabel)} by ${MX.esc(xLabel)}">${g}</svg>` + MX.legend(series.concat(alarms.length ? [{ name: "CUSUM alarm (A1_cd)", color: MX.C.VIOLET, tri: true }] : []));
};

MX.legend = items => items.length < 2 ? "" : `<div class="chart-legend">${items.map(s =>
  s.tri ? `<span><svg width="14" height="10" aria-hidden="true"><path d="M1,1 L13,1 L7,9 Z" fill="${s.color}"/></svg>${MX.esc(s.name)}</span>` :
  s.box ? `<span><i class="box" style="background:${s.color}"></i>${MX.esc(s.name)}</span>`
        : `<span><svg width="34" height="10" aria-hidden="true"><line x1="1" x2="33" y1="5" y2="5" stroke="${s.color}" stroke-width="3" ${s.dash ? `stroke-dasharray="${s.dash}"` : ""}/></svg>${MX.esc(s.name)}</span>`).join("")}</div>`;

/* Stacked bars per zone: idle (green), inbound (blue-grey), serving (navy). */
MX.fleetBars = function (el, zones, run) {
  const { GREEN, TRAVEL, SERVE, GRID, MUTED, AXIS, NAVY } = MX.C;
  const W = MX.width(el), H = 230, L = 40, R = 10, T = 18, B = 30, group = (W - L - R) / zones.length;
  const parts = [["idle", "available", GREEN], ["travelling", "inbound (travelling here)", TRAVEL], ["serving", "serving", SERVE]];
  const totals = zones.map((_, i) => parts.reduce((s, [k]) => s + run.zones[k][i], 0));
  const top = Math.ceil(Math.max(4, ...totals) / 4) * 4;              // whole-number ticks
  const Y = v => H - B - (H - B - T) * v / top;
  let g = "";
  for (let k = 0; k <= 4; k++) {
    const v = top * k / 4;
    g += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="${k ? GRID : AXIS}"/>` + MX.txt(L - 6, Y(v) + 4, +v.toFixed(1), `font-size="12" fill="${MUTED}" text-anchor="end"`);
  }
  zones.forEach((z, i) => {
    const bw = Math.min(group * .6, 46), x = L + i * group + (group - bw) / 2;
    let acc = 0;
    for (const [k, name, c] of parts) {
      const v = run.zones[k][i];
      if (!v) continue;
      const y1 = Y(acc + v), h = Y(acc) - y1;
      g += `<rect x="${x}" y="${y1 + 1}" width="${bw}" height="${Math.max(h - 2, 1)}" rx="2" fill="${c}" data-tip="${MX.esc(`zone ${z}, ${run.id}\n${name}: ${v}`)}"/>`;
      acc += v;
    }
    g += MX.txt(x + bw / 2, Y(totals[i]) - 4, totals[i], `font-size="12" fill="${MX.C.INK}" text-anchor="middle"`);
    g += MX.txt(x + bw / 2, H - B + 17, z, `font-size="14" font-weight="700" fill="${NAVY}" text-anchor="middle"`);
  });
  g += MX.txt(L - 30, T - 6, "vehicles", `font-size="12" fill="${MUTED}"`);
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="vehicles per zone">${g}</svg>` +
    MX.legend(parts.map(([, name, color]) => ({ name, color, box: true })));
};

/* Movement history: one row per policy, one column per step. Shade = trips started that step
   (dispatch + repositioning, one sequential navy ramp); a teal mark above a cell = the policy
   repositioned at least one unit that step. */
MX.moveRaster = function (el, runs, horizon) {
  const { NAVY, TEAL, MUTED, GRID, INK } = MX.C;
  if (!runs.length || !runs[0].series.length) { el.innerHTML = `<div class="empty">No steps processed yet: press Start or Step.</div>`; return; }
  const W = MX.width(el), L = 150, R = 10, T = 8, rowH = 30, B = 30, H = T + rowH * runs.length + B;
  const cw = (W - L - R) / horizon;
  const maxMoves = Math.max(1, ...runs.flatMap(r => r.series.map(s => s.dispatch_moves + s.reposition_moves)));
  const shade = v => v ? `rgba(20,41,75,${(0.18 + 0.82 * v / maxMoves).toFixed(3)})` : "#ffffff";
  let g = "";
  runs.forEach((r, j) => {
    const y = T + j * rowH, st = MX.style(r.id);
    g += `<rect x="${L}" y="${y + 4}" width="${W - L - R}" height="${rowH - 10}" fill="#fff" stroke="${GRID}"/>`;
    g += `<rect x="8" y="${y + rowH / 2 - 3}" width="16" height="6" rx="3" fill="${st.color}"/>` + MX.txt(30, y + rowH / 2 + 5, r.id, `font-size="13" font-weight="600" fill="${INK}"`);
    r.series.forEach((s, i) => {
      const v = s.dispatch_moves + s.reposition_moves;
      const x = L + i * cw, tip = `${r.id}, step ${i}\ndispatch trips: ${s.dispatch_moves}\nrepositioning: ${s.reposition_moves} unit(s)`;
      g += `<rect x="${x}" y="${y + 4}" width="${Math.max(cw, 1)}" height="${rowH - 10}" fill="${shade(v)}" data-tip="${MX.esc(tip)}"/>`;
      if (s.reposition_moves) g += `<rect x="${x}" y="${y}" width="${Math.max(cw, 2)}" height="4" fill="${TEAL}" data-tip="${MX.esc(tip)}"/>`;
    });
  });
  const gap = MX.niceMax(horizon / 6), yb = T + rowH * runs.length;
  for (let v = 0; v <= horizon; v += gap) g += MX.txt(L + v * cw, yb + 14, v, `font-size="12" fill="${MUTED}" text-anchor="middle"`);
  g += MX.txt(W - R, H - 2, "step", `font-size="12" fill="${MUTED}" text-anchor="end"`);
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="vehicle trips per step by policy">${g}</svg>` +
    `<div class="chart-legend"><span><i class="box" style="background:rgba(20,41,75,.25)"></i>few trips started</span><span><i class="box" style="background:${NAVY}"></i>most trips in this run (${maxMoves})</span><span><i class="box" style="background:${TEAL};height:4px"></i>step with repositioning</span></div>`;
};
