"use strict";
/* Eight-zone map for one policy. Presentation only: counts, vehicles and trips come from the state. */
(function () {
  const MX = window.MX;
  // Fixed schematic layout following the travel matrix: A-C bottom row, D-F middle row, G-H top row.
  const TW = 142, TH = 100, VW = 560;
  const POS = [[6, 274], [206, 274], [406, 274], [6, 141], [206, 141], [406, 141], [106, 8], [306, 8]];
  // Light red ramp for arrivals in the last step (0, 1, 2, 3, 4, 5 or more); light enough for dark text.
  const RAMP = ["#ffffff", "#fdecea", "#fbd5d0", "#f8bdb5", "#f4a39a", "#ef887d"];
  MX.DEMAND_RAMP = RAMP;
  const heat = v => RAMP[Math.max(0, Math.min(RAMP.length - 1, v))];
  const centre = i => [POS[i][0] + TW / 2, POS[i][1] + TH / 2];

  function edgePoint(c, d, sign) {                     // where the line from a tile centre leaves the tile
    const f = Math.min((TW / 2 + 2) / Math.max(Math.abs(d[0]), 1e-9), (TH / 2 + 2) / Math.max(Math.abs(d[1]), 1e-9));
    return [c[0] + sign * d[0] * f, c[1] + sign * d[1] * f];
  }
  function lane(from, to) {
    const c1 = centre(from), c2 = centre(to), d = [c2[0] - c1[0], c2[1] - c1[1]];
    const p1 = edgePoint(c1, d, 1), p2 = edgePoint(c2, d, -1), len = Math.hypot(d[0], d[1]) || 1;
    const bend = 22, m = [(p1[0] + p2[0]) / 2 - d[1] / len * bend, (p1[1] + p2[1]) / 2 + d[0] / len * bend];
    const at = f => [(1 - f) ** 2 * p1[0] + 2 * (1 - f) * f * m[0] + f * f * p2[0], (1 - f) ** 2 * p1[1] + 2 * (1 - f) * f * m[1] + f * f * p2[1]];
    let nx = -d[1] / len, ny = d[0] / len;                 // label side: to the right of / above the lane
    if (nx < -0.2 || (Math.abs(nx) <= 0.2 && ny > 0)) { nx = -nx; ny = -ny; }
    return { path: `M${p1[0].toFixed(1)},${p1[1].toFixed(1)} Q${m[0].toFixed(1)},${m[1].toFixed(1)} ${p2[0].toFixed(1)},${p2[1].toFixed(1)}`, at, nx, ny };
  }

  MX.activeShocks = (S, t) => S.meta.shocks.filter(s => t >= s.start && (t <= s.end || s.holds));

  MX.drawMap = function (svg, S, run, selectedZone) {
    const { NAVY, TEAL, RED, RED_DARK, GREEN, MUTED, INK } = MX.C;
    const st = MX.style(run.id), names = S.meta.zones, z = run.zones;
    const t = S.t - 1, last = S.demand[S.t - 1] || names.map(() => 0);
    const shocked = new Set(MX.activeShocks(S, t).flatMap(s => s.zones));
    const halo = `stroke="#fff" stroke-width="4" paint-order="stroke" stroke-linejoin="round"`;
    const mid = `mk-${svg.id}`;
    let tiles = "", lines = "", dots = "";
    names.forEach((name, i) => {
      const [x, y] = POS[i], hit = shocked.has(name), sel = i === selectedZone;
      const tip = `Zone ${name}\nrequests arriving this step: ${last[i]}\nwaiting now: ${z.pending[i]}\navailable ${z.idle[i]} · serving ${z.serving[i]} · inbound ${z.travelling[i]}\nserved so far: ${z.cum_served[i]} · unmet so far: ${z.cum_unmet[i]}`;
      tiles += `<g class="tile" data-zone="${i}" data-tip="${MX.esc(tip)}" style="cursor:pointer">`
        + `<rect x="${x}" y="${y}" width="${TW}" height="${TH}" rx="8" fill="${heat(last[i])}" stroke="${hit ? RED : sel ? TEAL : "#aab5c5"}" stroke-width="${hit ? 3.5 : sel ? 3 : 1.2}"/>`
        + MX.txt(x + 10, y + 25, name, `font-size="24" font-weight="700" fill="${NAVY}"`)
        + MX.txt(x + TW - 9, y + 22, `demand ${last[i]}`, `font-size="15" font-weight="700" fill="${RED_DARK}" text-anchor="end"`)
        + `<circle cx="${x + 16}" cy="${y + 45}" r="6" fill="${GREEN}"/>`
        + MX.txt(x + 28, y + 51, `${z.idle[i]} available`, `font-size="16" font-weight="700" fill="${GREEN}"`)
        + MX.txt(x + 9, y + 68, `serving ${z.serving[i]} · inbound ${z.travelling[i]}`, `font-size="12.5" fill="${MUTED}"`);
      if (z.pending[i]) tiles += `<rect x="${x + 8}" y="${y + TH - 24}" width="78" height="18" rx="9" fill="${RED}"/>` + MX.txt(x + 47, y + TH - 10.5, `${z.pending[i]} waiting`, `font-size="13" font-weight="700" fill="#fff" text-anchor="middle"`);
      if (z.cum_unmet[i]) tiles += MX.txt(x + TW - 9, y + TH - 10, `unmet ${z.cum_unmet[i]}`, `font-size="13" font-weight="700" fill="${RED_DARK}" text-anchor="end"`);
      tiles += `</g>`;
    });
    const lanes = {};
    for (const p of run.in_transit) {
      const key = `${p.kind}-${p.from}-${p.to}`;
      const l = lanes[key] = lanes[key] || { ...p, n: 0, first: p.arrive };
      l.n++; l.first = Math.min(l.first, p.arrive);
    }
    const labels = {};                                  // one label per origin-destination pair, whatever the trip kind
    for (const p of Object.values(lanes)) {
      const move = p.kind === "reposition", ln = lane(p.from, p.to), k = p.first - t;
      const frac = Math.min(Math.max((t - p.depart + 1) / Math.max(p.arrive - p.depart, 1), 0.15), 0.85);
      const [px, py] = ln.at(frac), to = names[p.to];
      const tip = `${p.n} vehicle(s) ${names[p.from]} → ${to}\n${move ? "repositioning ordered by the policy" : "dispatched to a waiting request (same rule for every policy)"}\nfirst arrives at step ${p.first} (in ${k} step${k === 1 ? "" : "s"})`;
      const colour = move ? st.color : "#6b7a90";
      lines += `<path d="${ln.path}" fill="none" stroke="${colour}" stroke-width="${move ? 3.5 : 2}" ${move ? "" : 'stroke-dasharray="5 4"'} marker-end="url(#${mid}-${move ? "r" : "d"})" opacity=".9" data-tip="${MX.esc(tip)}"/>`;
      dots += `<circle cx="${px}" cy="${py}" r="${move ? 7 : 5.5}" fill="#fff" stroke="${colour}" stroke-width="3" data-tip="${MX.esc(tip)}"/>`;
      const key = `${p.from}-${p.to}`, L = labels[key] = labels[key] || { ln, to, n: 0, k, tips: [] };
      L.n += p.n; L.k = Math.min(L.k, k); L.tips.push(tip);
    }
    const placed = [];                                  // simple collision avoidance: push a label outwards, else drop it
    const hits = (b) => placed.some(o => b.x < o.x + o.w && o.x < b.x + b.w && b.y < o.y + o.h && o.y < b.y + b.h);
    for (const L of Object.values(labels)) {
      const text = `${L.n > 1 ? "×" + L.n + " " : ""}→${L.to} in ${L.k}`, w = text.length * 7.4 + 4, h = 16;
      const [lx, ly] = L.ln.at(0.5), anchor = L.ln.nx > 0.3 ? "start" : L.ln.nx < -0.3 ? "end" : "middle";
      let box = null;
      for (const off of [12, 28, 44, -14, -30]) {
        const x = lx + L.ln.nx * off, y = ly + L.ln.ny * off + 4.5;
        const b = { x: anchor === "start" ? x : anchor === "end" ? x - w : x - w / 2, y: y - 12, w, h, tx: x, ty: y };
        if (!hits(b)) { box = b; break; }
      }
      if (!box) continue;                               // still visible as the lane and its tooltip
      placed.push(box);
      dots += `<g class="tl" data-tip="${MX.esc(L.tips.join("\n\n"))}">` + MX.txt(box.tx, box.ty, text, `font-size="13" font-weight="700" fill="${INK}" text-anchor="${anchor}" ${halo}`) + `</g>`;
    }
    const defs = `<defs>${[["r", st.color], ["d", "#6b7a90"]].map(([k, c]) => `<marker id="${mid}-${k}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10z" fill="${c}"/></marker>`).join("")}</defs>`;
    const clock = MX.txt(VW - 8, 26, S.t ? `step ${S.t - 1}` : "step –", `font-size="20" font-weight="700" fill="${NAVY}" text-anchor="end"`)
      + MX.txt(VW - 8, 46, `${S.t} of ${S.meta.horizon} done`, `font-size="14" fill="${MUTED}" text-anchor="end"`);
    svg.innerHTML = defs + tiles + lines + dots + clock;
  };

  MX.mapLegend = function () {
    const ramp = RAMP.map((c, i) => `<b style="background:${c}">${i === RAMP.length - 1 ? i + "+" : i}</b>`).join("");
    return `<span>Tile shade = requests arriving in the last step <i class="ramp">${ramp}</i></span>`
      + `<span><i class="dot" style="background:${MX.C.GREEN}"></i>available vehicles</span>`
      + `<span><i class="dot" style="background:${MX.C.RED}"></i>waiting requests</span>`
      + `<span><i class="ln dash" style="border-top-color:#6b7a90"></i>dispatch to a request (same rule for every policy)</span>`
      + `<span><i class="ln" style="border-top-color:${MX.C.NAVY}"></i>repositioning (in the policy's colour)</span>`
      + `<span>"×3 →F in 2": vehicles on that lane, destination, steps until the first arrives</span>`
      + `<span><i class="ln" style="border-top-color:${MX.C.RED}"></i>red outline: shock active (scenario ground truth, hidden from policies)</span>`
      + `<span><i class="ln" style="border-top-color:${MX.C.TEAL}"></i>teal outline: zone selected for the intelligence panel</span>`;
  };
})();
