"use strict";
/* MAVRYX demonstration page. Presentation only: every number shown comes from the server's simulation
   state (or a saved session the server replays). Start/Pause/Resume is a browser-side timer that calls
   the existing step endpoint; nothing is computed here except differences between displayed numbers. */
const $ = id => document.getElementById(id);
const { esc, fmt } = MX;
const A1_FAMILY = ["a1", "a1_cd"];
const SPEEDS = [200, 300, 350, 500, 800, 1200];

let opts = null, S = null;
const ui = {
  playing: false, seeking: false, busy: false, timer: null, offline: false,
  left: null, right: null, focus: null, explain: null, zone: 0, ahead: 1, zoneChosen: false,
  note: "", shockStartEdited: false, seedError: "", libId: null,
};
const PRESENT = new URLSearchParams(location.search).get("present") === "1";

/* ------------------------------------------------------------------ server calls */
async function api(path, body) {
  let res;
  try {
    res = await fetch(path, body === undefined ? { cache: "no-store" } :
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  } catch (_) {
    const e = new Error("lost connection to the simulation server"); e.network = true; throw e;
  }
  let data;
  try { data = await res.json(); } catch (_) { data = { error: `unreadable reply from the server (HTTP ${res.status})` }; }
  if (!res.ok) { const e = new Error(data.error || res.statusText); e.status = res.status; throw e; }
  return data;
}

/* One request at a time. Returns true on success. */
async function request(fn) {
  if (ui.busy) return false;
  ui.busy = true; syncControls();
  try { await fn(); if (!(S && S.failed)) hideAlert(); return true; }
  catch (e) { await handleError(e); return false; }
  finally { ui.busy = false; syncControls(); }
}

async function handleError(e) {
  stopPlaying(); ui.seeking = false;
  if (e.network) {
    ui.offline = true;
    showAlert(`Lost connection to the simulation server at ${location.host}. Check that the start_demo window is still open (start it again if it closed), then press Reset.`);
  } else if (e.status === 409 || e.status === 500) {
    showAlert(`${e.message.replace(/\.?\s*Press Reset to start a new run\.?$/, "")}. Press Reset to start a new run.`);
    try { S = await api("/api/state"); render(); } catch (e2) { if (e2.network) { ui.offline = true; } }
  } else if (e.status === 400) {
    showAlert(`Not accepted by the server: ${e.message}`, false);
  } else {
    showAlert(`Unexpected error: ${e.message}. Press Reset to start a new run.`);
  }
}
function showAlert(msg, withReset = true) {
  $("alert-text").textContent = msg; $("alert-reset").hidden = !withReset; $("alert").hidden = false;
}
function hideAlert() { $("alert").hidden = true; $("alert-text").textContent = ""; }

/* ------------------------------------------------------------------ helpers */
const isLive = () => S && S.kind === "live";
const isReplay = () => S && S.kind === "recorded";
const recordedOnly = () => !!opts && opts.mode === "recorded_only";
const libItem = id => (opts && opts.library || []).find(x => x.id === id);
const runOf = id => S.policies.find(p => p.id === id);
const a1Family = () => S.policies.filter(p => A1_FAMILY.includes(p.kind));
const pct = v => (Math.round(v * 1000) / 10).toFixed(1) + "%";      // one decimal: 272 of 273 is 99.6%, not 100%
const na = reason => `<span class="na">– <small>(${esc(reason)})</small></span>`;
const show = (v, reason, f = x => x) => v === null || v === undefined ? na(reason) : esc(f(v));
const signed = v => v > 0 ? `+${v}` : v < 0 ? `−${-v}` : "0";
function minTick() {
  const T = opts.tick_ms, n = S ? S.policies.length : 2;
  if (S && S.backend.active === "networkx") return T.networkx;
  return n <= 2 ? T.two_policies : T.three_to_five_policies;
}
const interval = () => Math.max(Number($("speed").value), minTick());
function stopPlaying() { ui.playing = false; clearTimeout(ui.timer); ui.timer = null; }
const sleep = ms => new Promise(r => setTimeout(r, ms));

/* ------------------------------------------------------------------ running */
async function advance(n, until) {
  const body = { run_id: S.session.run_id, n };
  if (until) body.until = until;
  S = await api("/api/step", body);
  render();
  return S.reached;
}
async function tick() {
  ui.timer = null;
  if (!ui.playing) return;
  if (ui.busy) { ui.timer = setTimeout(tick, 40); return; }
  const ok = await request(() => advance(1));
  if (ui.playing && ok && !S.done && !S.failed) ui.timer = setTimeout(tick, interval());
  else { stopPlaying(); render(); }
}
function play() {
  if (!S || S.done || S.failed || ui.offline) return;
  ui.playing = true; render(); tick();
}
function pause() { stopPlaying(); ui.seeking = false; render(); }
async function seek(until) {
  if (ui.busy || ui.playing) return;
  ui.seeking = true; syncControls();
  await request(async () => {
    while (ui.seeking) {
      const reached = await advance(25, isReplay() ? undefined : until);
      if (reached || S.done) break;
      await sleep(0);
    }
  });
  if (ui.seeking && until === "a1_move" && S.done && !a1Family().some(p => p.moves.length)) ui.note = "No further A1-family repositioning before the run ended.";
  ui.seeking = false; render();
}

/* ------------------------------------------------------------------ setup */
function readSeed() {
  const raw = $("seed").value.trim();
  if (!/^\d+$/.test(raw) || Number(raw) > 2147483647) {
    ui.seedError = "Seed must be a whole number from 0 to 2147483647.";
    return null;
  }
  ui.seedError = "";
  return Number(raw);
}
function selectedPolicies() {
  const order = opts.policies.map(p => p.id);
  return [...document.querySelectorAll("#policies input:checked")].map(x => x.value).sort((a, b) => order.indexOf(a) - order.indexOf(b));
}
async function reset() {
  stopPlaying(); ui.seeking = false;
  if (recordedOnly()) return loadLibrary(ui.libId || (opts.library[0] || {}).id);
  const seed = readSeed(), policies = selectedPolicies();
  $("seed").setAttribute("aria-invalid", seed === null ? "true" : "false");
  $("seed-msg").textContent = ui.seedError;
  if (seed === null) { syncControls(); return false; }
  if (policies.length < 2 || policies.length > 5) { showAlert("Choose between 2 and 5 policies.", false); return false; }
  for (let k = 0; ui.busy && k < 600; k++) await sleep(50);
  const ok = await request(async () => {
    S = await api("/api/reset", { scenario: $("scenario").value, seed, policies });
    ui.offline = false; ui.left = ui.right = ui.focus = ui.explain = null; ui.zoneChosen = false;
    ui.shockStartEdited = false; ui.note = "";
    render();
  });
  if (ok) hideAlert();
  return ok;
}

/* ------------------------------------------------------------------ demo library (recorded sessions) */
async function loadLibrary(id) {
  if (!id) { showAlert("Choose a recorded session from the Demo library first.", false); return false; }
  stopPlaying(); ui.seeking = false;
  for (let k = 0; ui.busy && k < 600; k++) await sleep(50);
  const ok = await request(async () => {
    S = await api("/api/library/load", { id });
    ui.offline = false; ui.left = ui.right = ui.focus = ui.explain = null; ui.zoneChosen = false;
    ui.libId = id; ui.note = `Loaded recorded session: ${libItem(id) ? libItem(id).label : id}.`;
    render();
  });
  if (ok) hideAlert();
  return ok;
}

/* ------------------------------------------------------------------ export / import */
async function exportSession() {
  await request(async () => {
    const doc = await api("/api/export");
    const text = JSON.stringify(doc);
    const name = `mavryx_${doc.meta.scenario}_seed${doc.meta.seed}_step${doc.frames.length - 1}.json`;
    const url = URL.createObjectURL(new Blob([text], { type: "application/json" }));
    const a = document.createElement("a");
    a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
    ui.note = `Session exported to ${name} (${(text.length / 1e6).toFixed(2)} MB, ${doc.frames.length - 1} steps).`;
    render();
  });
}
async function importSession(file) {
  let doc;
  try { doc = JSON.parse(await file.text()); }
  catch (_) { showAlert(`${file.name} is not a JSON file saved by this page.`, false); return; }
  stopPlaying(); ui.seeking = false;
  await request(async () => {
    S = await api("/api/import", { recording: doc });
    ui.libId = null; ui.offline = false; ui.left = ui.right = ui.focus = ui.explain = null; ui.zoneChosen = false;
    ui.note = `Loaded ${file.name}.`;
    render();
  });
}

/* ------------------------------------------------------------------ what-if shock */
function readShock() {
  const zones = [...document.querySelectorAll("#shock-zones input:checked")].map(x => x.value);
  const m = Number($("shock-mult").value), start = Number($("shock-start").value), dur = Number($("shock-dur").value);
  const H = S.meta.horizon, maxM = opts.shock_limits.max_multiplier;
  if (!zones.length) return { error: "Choose at least one zone." };
  if (!Number.isFinite(m) || m <= 1 || m > maxM) return { error: `Multiplier must be above 1 and at most ${maxM}.` };
  if (!Number.isInteger(start) || start < S.t || start >= H) return { error: `Start step must be a whole number from ${S.t} (the next step) to ${H - 1}.` };
  if (!Number.isInteger(dur) || dur < 1 || dur > H - start) return { error: `Duration must be a whole number from 1 to ${H - start} steps.` };
  return { zones, multiplier: m, start, duration: dur };
}
async function applyShock() {
  const s = readShock();
  $("shock-msg").textContent = s.error || "";
  if (s.error) return;
  await request(async () => {
    S = await api("/api/shock", { run_id: S.session.run_id, ...s });
    const o = S.trace.overlays[S.trace.overlays.length - 1];
    ui.note = `What-if shock added: zone ${o.zones.join(", ")} ×${o.multiplier} from step ${o.start} to ${o.end}, ${o.extra_requests} extra request(s) drawn.`;
    ui.shockStartEdited = false;
    render();
  });
}

/* ------------------------------------------------------------------ rendering */
function chooseView() {
  const ids = S.policies.map(p => p.id);
  if (!ids.includes(ui.right)) ui.right = ids.includes("A1") ? "A1" : (a1Family()[0] || {}).id || ids[ids.length - 1];
  if (!ids.includes(ui.left) || ui.left === ui.right) ui.left = ids.find(x => x !== ui.right);
  if (!ids.includes(ui.focus)) ui.focus = ui.right;
  const fam = a1Family().map(p => p.id);
  if (!ids.includes(ui.explain)) ui.explain = fam.includes(ui.right) ? ui.right : fam[0] || ui.right;
  if (!ui.zoneChosen) {
    const s = S.meta.shocks.find(x => x.kind === "SPIKE");
    ui.zone = s ? S.meta.zones.indexOf(s.zones[0]) : 0; ui.zoneChosen = true;
  }
}
function options(sel, items, value) {
  const html = items.map(([v, label]) => `<option value="${esc(v)}">${esc(label)}</option>`).join("");
  if (sel.dataset.html !== html) { sel.innerHTML = html; sel.dataset.html = html; }
  sel.value = value;
}

function renderHeader() {
  const m = S.meta, b = S.backend;
  $("h-scenario").textContent = m.scenario + (m.evaluated_scenario ? "" : " + what-if");
  $("h-seed").textContent = `${m.seed} (${m.seed_set})`;
  $("h-backend").textContent = (b.solver_version || b.active) + (b.fallback ? " (FALLBACK)" : "");
  $("h-step").textContent = S.t ? String(S.t - 1) : "–";
  $("h-done").textContent = `${S.t} of ${m.horizon} done`;
  $("progress").max = m.horizon; $("progress").value = S.t;
}
function renderBanners() {
  const b = S.backend;
  $("b-fallback").hidden = !b.fallback;
  $("b-fallback").textContent = b.fallback ? `SOLVER FALLBACK: OR-Tools was requested but is not in use; this run uses NetworkX. Reason: ${b.reason}. The stored comparison figures come from OR-Tools runs.` : "";
  $("b-mode").hidden = !recordedOnly();
  $("b-mode").textContent = recordedOnly() ? `RECORDED SESSIONS ONLY: the live engine is not running (${opts.mode_reason}). Choose a session from the Demo library; Reset replays it from the start.` : "";
  $("b-recorded").hidden = !isReplay();
  $("b-recorded").textContent = isReplay() ? `RECORDED SESSION: ${S.banner.replace(/^RECORDED SESSION:\s*/, "")} ${recordedOnly() ? "Press Reset to replay it from the start." : "Press Reset to return to a live run."}` : "";
  const ov = S.trace.overlays || [];
  $("b-whatif").hidden = !S.trace.what_if;
  $("b-whatif").textContent = S.trace.what_if ? `WHAT-IF SHOCK, not an evaluated scenario: ` + ov.map(o => `zone ${o.zones.join(", ")} ×${o.multiplier} from step ${o.start} to ${o.end} (${o.extra_requests} extra requests)`).join("; ") + ". This run has no stored counterpart." : "";
  if (S.failed) showAlert(`This run stopped after an error (${S.failed}). Press Reset to start a new run.`);
}
function renderStatus() {
  let msg;
  if (S.failed) msg = "Run stopped after an error.";
  else if (ui.offline) msg = "Not connected.";
  else if (S.done && isReplay()) msg = `End of the recorded session: last step ${S.t - 1} (${S.t} of ${S.meta.horizon} steps)${S.session.complete ? "" : ", the recording stops here"}. ${recordedOnly() ? "Press Reset to replay it, or load another session from the Demo library." : "Press Reset for a live run."}`;
  else if (S.done) msg = `Run complete: steps 0 to ${S.meta.horizon - 1} processed. Press Reset to run again.`;
  else if (ui.playing) msg = `Running: one step every ${interval()} ms.`;
  else if (ui.seeking) msg = "Running ahead…";
  else if (S.t === 0) msg = "Ready. Press Start, or Step to process step 0.";
  else msg = `Paused after step ${S.t - 1}.`;
  $("status").textContent = msg + (ui.note ? "  " + ui.note : "");
}
function renderSetup() {
  const evaluated = opts.scenarios.filter(s => s.evaluated || s.name === S.meta.scenario);
  options($("scenario"), evaluated.map(s => [s.name, `${s.name} (${s.horizon} steps)${s.evaluated ? "" : ", not evaluated"}`]), S.meta.scenario);
  if (document.activeElement !== $("seed")) $("seed").value = S.meta.seed;
  const ids = S.policies.map(p => p.id);
  for (const box of document.querySelectorAll("#policies input")) box.checked = ids.includes(box.value);
  const p = opts.presets.find(x => x.scenario === S.meta.scenario && x.seed === S.meta.seed);
  options($("preset"), [["", "Custom settings"], ...opts.presets.map(x => [x.key, x.label])], p ? p.key : "");
  $("setup-note").textContent = p ? `Preset seed chosen by rule: ${p.rule}.` : "";
  options($("library"), [["", (opts.library || []).length ? "Choose a recorded session…" : "no recorded sessions found"], ...(opts.library || []).map(x => [x.id, x.label])], ui.libId && isReplay() ? ui.libId : "");
  const sp = $("speed"), min = minTick();
  for (const o of sp.options) { o.disabled = Number(o.value) < min; }
  if (Number(sp.value) < min) sp.value = String(SPEEDS.find(v => v >= min));
}
function metricsStrip(run) {
  const m = run.metrics, cell = (cls, v, label) => `<div class="metric ${cls}"><b>${v}</b><span>${label}</span></div>`;
  return cell("served", m.served, "served so far") + cell("unmet", m.unmet, "unmet (expired)") +
    cell("pending", m.pending, "waiting now") + cell("moved", m.units_moved, "vehicle trips");
}
function renderPanels() {
  const ids = S.policies.map(p => [p.id, p.id]);
  for (const side of ["left", "right"]) {
    const run = runOf(ui[side]), st = MX.style(run.id);
    options($(side), ids, run.id);
    $(`key-${side}`).style.background = st.color;
    $(`label-${side}`).textContent = run.label;
    MX.drawMap($(`map-${side}`), S, run, ui.zone);
    $(`m-${side}`).innerHTML = metricsStrip(run);
  }
  const L = runOf(ui.left).metrics, R = runOf(ui.right).metrics;
  const d = k => `<b>${signed(R[k] - L[k])}</b>`;
  $("diff").innerHTML = `${esc(ui.right)} minus ${esc(ui.left)}: served ${d("served")} · unmet ${d("unmet")} · waiting ${d("pending")} · vehicle trips ${d("units_moved")}`
    + `<span class="cap">Single run, not an evaluation: see stored 30-seed results.</span>`;
}
function renderTable() {
  const P = S.policies, m = S.meta;
  const stored = id => {
    if (m.modified) return na("what-if shock added: no stored counterpart");
    if (!S.recorded) return na(`no stored run for ${m.scenario} seed ${m.seed}`);
    return show(S.recorded[id], "not stored for this policy");
  };
  const rows = [
    ["Requests so far", p => p.metrics.requests],
    ["Served", p => p.metrics.served],
    ["Unmet (expired unserved)", p => p.metrics.unmet],
    ["Still waiting", p => p.metrics.pending],
    ["Unmet including waiting", p => p.metrics.unmet_incl_pending],
    ["Service rate (served ÷ resolved)", p => show(p.metrics.service_rate, "no request resolved yet", pct)],
    ["Mean response time (steps)", p => show(p.metrics.avg_response, "no request served yet", v => v.toFixed(2))],
    ["Dispatch trips", p => p.metrics.dispatch_trips],
    ["Repositioning trips", p => p.metrics.reposition_trips],
    ["Requests served per vehicle trip", p => show(p.metrics.served_per_move, "no trip yet", v => v.toFixed(2))],
    ["Fleet utilisation", p => show(p.metrics.utilisation, "no step processed yet", pct)],
    ["Stored full run, unmet incl. waiting (OR-Tools, this seed)", p => stored(p.id)],
  ];
  $("cmp").innerHTML = `<tr><th>${S.t ? `After step ${S.t - 1} (${S.t} of ${m.horizon} steps)` : "Before step 0"}</th>${P.map(p => `<th><i class="key" style="background:${MX.style(p.id).color}"></i>${esc(p.id)}</th>`).join("")}</tr>`
    + rows.map(([name, f]) => `<tr><td>${esc(name)}</td>${P.map(p => `<td>${f(p)}</td>`).join("")}</tr>`).join("");
  $("identical").textContent = `Every policy sees the same demand (seed ${m.seed}, ${m.seed_set}), the same start layout (${P[0].initial.join(", ")} vehicles in zones ${m.zones.join("")}), ${m.fleet} vehicles, wait limit ${m.max_wait} steps, service time ${m.service_duration} steps and the same dispatch rule.`;
  let note = "";
  if (S.done && !m.modified && S.recorded) {
    const same = P.filter(p => S.recorded[p.id] !== undefined && S.recorded[p.id] === p.metrics.unmet_incl_pending).map(p => p.id);
    const diff = P.filter(p => S.recorded[p.id] !== undefined && S.recorded[p.id] !== p.metrics.unmet_incl_pending).map(p => p.id);
    note = `At the end of the run, unmet including waiting matches the stored OR-Tools run for: ${same.join(", ") || "none"}.` + (diff.length ? ` Differs for: ${diff.join(", ")} (backend ${S.backend.active}).` : "");
  }
  if (S.backend.active === "networkx" && !m.modified)
    note = (note ? note + " " : "") + "The stored values are OR-Tools runs and this run uses NetworkX. The two solvers can return different plans for the same step, after which the runs diverge, so differences in this row are expected and are not errors.";
  $("recorded-note").textContent = note;
}
function cusumAlarms() {
  const cd = S.policies.find(p => p.kind === "a1_cd" && p.internals && p.internals.cusum);
  return cd ? cd.internals.cusum.detections.map(d => ({ x: d.step, zone: d.zone,
    label: `${cd.id} CUSUM alarm at step ${d.step}: zone ${d.zone}, ${d.direction === "up" ? "increase" : "decrease"} detected` })) : [];
}
function renderCharts() {
  const H = S.meta.horizon - 1, total = r => r.reduce((a, b) => a + b, 0);
  const marks = S.meta.shocks.map(s => ({ x: s.start, end: s.end, whatif: s.injected,
    label: `${s.injected ? "what-if " : ""}${s.kind.toLowerCase()} ${s.zones.join("")}${s.injected ? " ×" + s.multiplier : ""}` }));
  MX.lineChart($("c-demand"), [
    { name: "requests arriving", short: "arrivals", color: MX.C.RED, values: S.demand.map(total) },
    { name: "expected rate (scenario ground truth, hidden from policies)", short: "expected", color: "#e58f86", dash: "5 4", width: 2, values: S.true_rate.map(total) },
  ], { xMax: H, yLabel: "requests per step", marks, dp: 1, alarms: cusumAlarms() });
  const lines = S.policies.map(p => ({ name: p.id, color: MX.style(p.id).color, dash: MX.style(p.id).dash, values: p.series.map(x => x.cum_unmet) }));
  const R = S.reference;
  if (R) lines.push({ name: `Oracle: ${R.label}`, short: "Oracle", color: MX.C.REF, dash: "1 4", width: 3, values: R.series.map(x => x.cum_unmet) });
  MX.lineChart($("c-unmet"), lines, { xMax: H, yLabel: "unmet requests", marks });
  renderOracleNote();
  options($("focus"), S.policies.map(p => [p.id, p.id]), ui.focus);
  $("cap-fleet").textContent = `Vehicles per zone now: ${ui.focus}`;
  MX.fleetBars($("c-fleet"), S.meta.zones, runOf(ui.focus));
  MX.moveRaster($("c-moves"), S.policies, S.meta.horizon);
}
function renderOracleNote() {
  const R = S.reference, el = $("oracle-note");
  if (!R) { el.innerHTML = `Oracle reference: ${na(isReplay() ? "not in this saved session" : "not run in this session")}`; return; }
  let txt = `Grey dotted line: Oracle, ${esc(R.label)}. It is run alongside on the same demand trace (${esc(R.backend)}). So far: ${R.cum_unmet} unmet, ${R.pending} waiting. `;
  if (R.stored_unmet_incl_pending === null || R.stored_unmet_incl_pending === undefined) txt += `Stored full run for this seed: ${na(R.stored_reason)}.`;
  else {
    txt += `Stored full run for this seed, unmet including waiting: <b>${R.stored_unmet_incl_pending}</b> (${esc(R.stored_source)}).`;
    if (S.done) txt += R.cum_unmet + R.pending === R.stored_unmet_incl_pending ? " This run ends with the same value." : ` This run ends with ${R.cum_unmet + R.pending}: different from the stored value.`;
  }
  const below = S.policies.filter(p => p.metrics.unmet_incl_pending < R.cum_unmet + R.pending).map(p => p.id);
  txt += ` The Oracle plans with the future demand but is still a heuristic planner, not a guaranteed lower bound: on a single seed a policy can end below it${below.length ? ` (here: ${below.map(esc).join(", ")})` : ""}. Compare averages over seeds in the stored results below.`;
  el.innerHTML = txt;
}

/* ------------------------------------------------------------------ intelligence panel */
const DASH_ITEMS = ["Forecast and 80% interval per zone", "Running calibration", "Reliability per zone", "Marginal value (bid) of one more vehicle",
  "Coordinator decisions and approximate prices", "CUSUM change detection"];
function renderIntel() {
  options($("intel-policy"), S.policies.map(p => [p.id, p.id + (A1_FAMILY.includes(p.kind) ? "" : " (no internals)")]), ui.explain);
  options($("zone"), S.meta.zones.map((z, i) => [i, z]), ui.zone);
  options($("ahead"), [1, 2, 3, 4, 5, 6].map(h => [h, `${h} step${h > 1 ? "s" : ""}`]), ui.ahead);
  const run = runOf(ui.explain), E = run.internals;
  $("intel-title").textContent = `Intelligence panel: ${run.id}`;
  if (!A1_FAMILY.includes(run.kind)) {
    $("intel-body").hidden = true; $("intel-none").hidden = false;
    $("intel-note").textContent = `${run.label}.`;
    $("intel-none").innerHTML = `<table class="dash">${DASH_ITEMS.map(x => `<tr><td>${esc(x)}</td><td>${na(run.internals_reason || "not available for this policy")}</td></tr>`).join("")}</table>`;
    return;
  }
  $("intel-none").hidden = true;
  if (!E) { $("intel-body").hidden = true; $("intel-note").textContent = `${run.label}. No decision yet: ${run.internals_reason}.`; return; }
  $("intel-body").hidden = false;
  $("intel-note").textContent = `${run.label}. Decision made at step ${E.step} (the last completed step); its forecasts are for arrivals from step ${E.step + 1} on. Click a zone on either map to select it.`;
  $("why").innerHTML = run.why.length ? run.why.map(x => `<li>${esc(x)}</li>`).join("") : `<li>${na("no statement for this step")}</li>`;
  renderCalibration(run);
  renderZoneTable(run, E);
  renderHistory(run, E);
  renderDecisions(run, E);
  renderCusum(run, E);
  renderPipeline(run, E);
}
function renderCalibration(run) {
  const c = run.calibration;
  if (!c) { $("calib").innerHTML = na("no forecast history"); return; }
  const head = c.rate === null ? na(c.rate_reason)
    : `<b class="big">${pct(c.rate)}</b> of ${c.scored} scored one-step forecasts (${c.covered} covered) against the target of ${pct(c.target)}`;
  const zones = `<table class="mini"><tr><th>Zone</th>${c.per_zone.map(z => `<th>${z.zone}</th>`).join("")}</tr><tr><td>coverage</td>${c.per_zone.map(z => `<td>${z.rate === null ? "–" : pct(z.rate)}</td>`).join("")}</tr><tr><td>scored</td>${c.per_zone.map(z => `<td>${z.scored}</td>`).join("")}</tr></table>`;
  const hold = c.scored_on_hold ? `<p class="note">${c.scored_on_hold} of the scored forecasts were made by the fast-adapting belief, in zones on CUSUM hold.</p>` : "";
  $("calib").innerHTML = `<p>${head}</p>${zones}<p class="note">${esc(c.note)}. Interval ends are whole numbers of requests, which tends to push coverage above the nominal level.</p>${hold}`;
}
function renderZoneTable(run, E) {
  const A = run.allocation || [];
  $("intel-zones-title").textContent = `Per zone at the decision of step ${E.step}`;
  $("intel-zones").innerHTML = `<tr><th>Zone</th><th>waiting</th><th>available</th><th>busy or inbound</th><th>forecast for step ${E.step + 1} (80% interval)</th><th>reliability</th><th>value of one more vehicle (bid)</th><th>available after this step's moves</th><th title="${esc(E.price_note)}">approx. price<br><small>coordinator output (approximate), not an input to planning</small></th></tr>` +
    E.zones.map((z, i) => {
      const f = z.horizons[0], bid = f.bids[z.idle], a = A[i];
      const rel = z.change_hold ? `<span class="hold">fast-adapting belief (CUSUM hold)</span>`
        : z.reliability === null ? na(E.unavailable[`reliability.${z.zone}`] || "not scored yet") : `${fmt(z.reliability, 2)} <small>(${esc(z.reliability_flag)})</small>`;
      const after = a ? `${a.after}${a.received ? ` <small>(+${a.received} arriving)</small>` : ""}${a.sent ? ` <small>(−${a.sent} sent)</small>` : ""}` : na("no allocation");
      return `<tr class="${i === ui.zone ? "sel" : ""}"><td>${z.zone}</td><td>${z.pending}</td><td>${z.idle}</td><td>${z.busy_or_inbound}</td>`
        + `<td>${f.mean} (${f.lo}–${f.hi})${z.change_hold ? " <small>belief</small>" : ""}</td><td>${rel}</td>`
        + `<td>${bid === undefined ? na("beyond the bid curve") : bid}</td><td>${after}</td>`
        + `<td>${E.prices === null ? na("not computed") : z.price}</td></tr>`;
    }).join("");
}
function renderHistory(run, E) {
  const zi = ui.zone, Z = S.meta.zones[zi], fh = run.forecast_history, H = S.meta.horizon - 1;
  const n = Math.min(S.t + 1, S.meta.horizon), blank = () => new Array(n).fill(null);
  const cal = { m: blank(), lo: blank(), hi: blank() }, hold = { m: blank(), lo: blank(), hi: blank() };
  fh.steps.forEach((st, k) => {
    const x = st + 1; if (x >= n) return;
    const tgt = fh.hold && fh.hold[k][zi] ? hold : cal;
    tgt.m[x] = fh.mean[k][zi]; tgt.lo[x] = fh.lo[k][zi]; tgt.hi[x] = fh.hi[k][zi];
  });
  const real = blank(); for (let x = 0; x < S.t; x++) real[x] = S.demand[x][zi];
  const series = [
    { name: "realised arrivals", short: "realised", color: MX.C.RED, width: 2, values: real },
    { name: "forecast mean, 80% interval band (plotted at the step it forecasts)", short: "forecast", color: MX.style(run.id).color, values: cal.m, lo: cal.lo, hi: cal.hi },
  ];
  if (hold.m.some(v => v !== null)) series.push({ name: "fast-adapting belief while on CUSUM hold", short: "belief", color: MX.C.VIOLET, dash: "4 3", values: hold.m, lo: hold.lo, hi: hold.hi });
  const alarms = run.kind === "a1_cd" ? cusumAlarms().filter(a => a.zone === Z) : [];
  $("cap-fc").textContent = `Zone ${Z}: one-step-ahead forecast, its 80% interval and the arrivals that occurred (${run.id})`;
  MX.lineChart($("c-fc-history"), series, { xMax: H, yLabel: "requests", dp: 1, alarms });
}
function renderDecisions(run, E) {
  const moves = run.moves, log = run.move_log;
  let h = moves.length
    ? `<table class="mini"><tr><th>from</th><th>to</th><th>vehicles</th><th>travel (steps)</th><th>arrives at step</th><th>bid gained</th><th>bid given up</th></tr>${moves.map(m => `<tr><td>${m.from}</td><td>${m.to}</td><td>${m.units}</td><td>${m.travel}</td><td>${E.step + m.travel}</td><td>${show(m.benefit, "not recorded")}</td><td>${show(m.given_up, "not recorded")}</td></tr>`).join("")}</table>`
    : `<p>No repositioning proposed at step ${E.step} (solver: ${esc(E.solver.status)}).</p>`;
  h += `<p class="note">Plan: ${E.planning_horizon} steps ahead, move penalty ${E.move_penalty} per vehicle; only the first step's moves are executed.</p>`;
  h += E.prices === null ? `<p>Approximate prices: ${na("not computed at this step")}</p>`
    : `<p>Approximate prices <span class="tag">coordinator output (approximate), not an input to planning</span><br>${E.zones.map(z => `${z.zone} ${z.price}`).join(" · ")}</p>`;
  h += log.length ? `<p class="note">${run.id} repositioning so far: ${log.slice(-5).map(l => `step ${l.step}: ${l.moves.map(m => `${m.units} ${m.from}→${m.to}`).join(", ")}`).join("; ")}${log.length > 5 ? ` (latest 5 of ${log.length})` : ""}.</p>`
    : `<p class="note">${run.id} has not repositioned any vehicle so far in this run.</p>`;
  $("decisions").innerHTML = h;
}
function renderCusum(run, E) {
  const C = E.cusum;
  $("cusum-block").hidden = !C;
  if (!C) return;
  const el = $("c-cusum"), W = MX.width(el), Hh = 200, L = 44, B = 30, T = 16, zs = C.zones, bw = (W - L - 10) / zs.length;
  const top = MX.niceMax(Math.max(C.threshold * 1.25, ...zs.map(z => z.stat_up)));
  const Y = v => Hh - B - (Hh - B - T) * v / top;
  let g = "";
  for (let k = 0; k <= 4; k++) g += `<line x1="${L}" x2="${W - 10}" y1="${Y(top * k / 4)}" y2="${Y(top * k / 4)}" stroke="${MX.C.GRID}"/>` + MX.txt(L - 6, Y(top * k / 4) + 4, +(top * k / 4).toFixed(1), `font-size="12" fill="${MX.C.MUTED}" text-anchor="end"`);
  zs.forEach((z, i) => {
    const x = L + i * bw + 4, y = Y(z.stat_up);
    g += `<rect x="${x}" y="${y}" width="${bw - 8}" height="${Math.max(Y(0) - y, 0)}" rx="3" fill="${z.on_hold ? MX.C.VIOLET : "#b9a6ef"}" data-tip="${esc(`zone ${z.zone}: upward statistic ${z.stat_up}${z.on_hold ? `, on hold until step ${z.hold_until}` : ""}`)}"/>`
      + MX.txt(x + (bw - 8) / 2, Hh - B + 16, z.zone, `font-size="13" font-weight="700" fill="${MX.C.NAVY}" text-anchor="middle"`)
      + MX.txt(x + (bw - 8) / 2, y - 4, z.on_hold ? "hold" : z.stat_up, `font-size="11" fill="${MX.C.MUTED}" text-anchor="middle"`);
  });
  g += `<line x1="${L}" x2="${W - 10}" y1="${Y(C.threshold)}" y2="${Y(C.threshold)}" stroke="${MX.C.INK}" stroke-dasharray="6 4"/>` + MX.txt(W - 12, Y(C.threshold) - 4, `alarm threshold ${C.threshold}`, `font-size="12" fill="${MX.C.INK}" text-anchor="end"`);
  el.innerHTML = `<svg viewBox="0 0 ${W} ${Hh}" role="img" aria-label="CUSUM statistic per zone">${g}</svg>`;
  const held = zs.filter(z => z.on_hold);
  $("alarms").innerHTML = `<p><b>${C.detections.length}</b> alarm(s) so far${C.detections.length ? ":" : "."}</p>`
    + (C.detections.length ? `<ul class="alarms">${C.detections.map(d => `<li>step ${d.step}: zone ${d.zone}, ${d.direction === "up" ? "increase" : "decrease"}</li>`).join("")}</ul>` : "")
    + `<p>Zones using the fast-adapting belief now: ${held.length ? held.map(z => `${z.zone} (until step ${z.hold_until})`).join(", ") : "none"}.</p>`
    + `<p class="note">After an alarm the zone's forecast is replaced for ${C.hold_steps} steps by a fast Poisson rate; no reliability score is shown for it meanwhile. Alarms are also marked on the demand chart.</p>`;
}
function renderPipeline(run, E) {
  if (!$("pipeline-detail").open) return;                   // drawn only when opened
  const Z = E.zones[ui.zone], h = Z.horizons[ui.ahead - 1], raw = h.raw, moves = run.moves;
  const why = k => E.unavailable && E.unavailable[`${k}.${Z.zone}`];
  const next = h.bids[Z.idle];
  const stages = [
    ["1. Quantile forecast", raw ? `median ${fmt(raw[2], 2)}` : "Poisson fallback",
      raw ? `Zone ${Z.zone}, ${ui.ahead} step(s) ahead: ${E.quantile_levels.map((q, i) => `q${Math.round(q * 100)} ${fmt(raw[i], 1)}`).join(", ")}. Pooled linear model, ${E.refits} fit(s).` : (why("forecast") || "Cold start: not enough history to fit the quantile model yet.")],
    ["2. ACI calibration", `α = ${fmt(h.aci_alpha, 3)}`, `Adapted miscoverage level for this zone and horizon. Target coverage ${pct(E.coverage_target)}; recent coverage ${Z.coverage === null ? "– (not scored yet)" : pct(Z.coverage)} over ${Z.scored} scored forecasts.`],
    ["3. Reliability monitor", Z.reliability === null ? "r = –" : `r = ${fmt(Z.reliability, 2)}`, Z.reliability === null ? (why("reliability") || "not available yet") : `Forecast used = r × calibrated quantile + (1 − r) × Poisson fallback. Recent calibration error ${fmt(Z.calibration_error, 3)}.`],
    ["4. Marginal-value bid", next === undefined ? "–" : String(next), `Zone ${Z.zone}: probability that vehicle number ${Z.idle + 1} (one more than the ${Z.idle} available) has a request ${ui.ahead} step(s) ahead.`],
    ["5. Min-cost flow", E.solver.status === "no_idle" ? "no idle vehicle" : `${E.solver.status}, ${fmt(E.solver.ms, 1)} ms`, `${E.planning_horizon}-step plan, move penalty ${E.move_penalty} per vehicle moved. Solver fallbacks so far: ${E.solver.fallbacks}.`],
    ["6. Execute first step", `${moves.reduce((a, m) => a + m.units, 0)} vehicle(s) moved`, "Only this step's moves are sent. Vehicles in transit are never recalled."],
    ["7. Replan", `after step ${E.step}`, "New arrivals update forecast, calibration and reliability, then the flow is solved again."],
  ];
  $("pipeline").innerHTML = stages.map(([a, b, c]) => `<li><strong>${esc(a)}</strong><em>${esc(b)}</em>${esc(c)}</li>`).join("");
  MX.lineChart($("c-forecast"), [{ name: "mean arrivals", color: MX.C.TEAL, values: Z.horizons.map(x => x.mean), lo: Z.horizons.map(x => x.lo), hi: Z.horizons.map(x => x.hi) }],
    { x0: 1, xMax: Z.horizons.length, xLabel: "steps ahead", yLabel: "requests", dp: 2, direct: false, H: 200 });
  bidChart(h.bids, Z.idle);
}
function bidChart(u, idle) {
  const el = $("c-bids"), W = MX.width(el), H = 200, L = 44, B = 30, T = 14, bw = (W - L - 10) / u.length;
  let g = "";
  for (let k = 0; k <= 4; k++) {
    const y = H - B - (H - B - T) * k / 4;
    g += `<line x1="${L}" x2="${W - 10}" y1="${y}" y2="${y}" stroke="${MX.C.GRID}"/>` + MX.txt(L - 6, y + 4, (k / 4).toFixed(2), `font-size="12" fill="${MX.C.MUTED}" text-anchor="end"`);
  }
  u.forEach((v, i) => {
    const hh = (H - B - T) * v, x = L + i * bw + 4;
    g += `<rect x="${x}" y="${H - B - hh}" width="${bw - 8}" height="${Math.max(hh, 0)}" rx="3" fill="${i === idle ? MX.C.NAVY : MX.C.TEAL}" data-tip="vehicle ${i + 1}: ${v}"/>`;
    g += MX.txt(x + (bw - 8) / 2, H - B + 16, i + 1, `font-size="12" fill="${MX.C.MUTED}" text-anchor="middle"`) + MX.txt(x + (bw - 8) / 2, H - B - hh - 4, v.toFixed(2), `font-size="11" fill="${MX.C.MUTED}" text-anchor="middle"`);
  });
  g += MX.txt(W - 10, H - 1, `vehicle number (dark bar: one more than the ${idle} available)`, `font-size="12" fill="${MX.C.MUTED}" text-anchor="end"`);
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="bid values">${g}</svg>`;
}

/* ------------------------------------------------------------------ stored-results panel (read once, from /api/results) */
const f2 = v => v === null || v === undefined ? "–" : (Math.round(v * 100) / 100).toFixed(2);
const sgn2 = v => (v > 0 ? "+" : v < 0 ? "−" : "") + f2(Math.abs(v));
const ci = c => `${sgn2(c.diff)} [${sgn2(c.lo)}, ${sgn2(c.hi)}]`;
const srcLine = (o, extra = "") => `Source: ${o.files.map(esc).join(", ")}${o.backend ? ` · backend ${esc(o.backend)}` : ""}${o.seeds ? ` · ${esc(o.seeds)}` : ""}${o.note ? ` · ${esc(o.note)}` : ""}${extra}`;
function renderResults(R) {
  if (!R || R.error) {
    for (const id of ["r-scen", "r-oracle", "r-oracle-b", "r-day4"]) $(id).innerHTML = `<tr><td>${na(R && R.error ? R.error : "stored result files could not be read")}</td></tr>`;
    return;
  }
  const P = R.per_scenario, cmp = ["A0", "A0_none", "NominalPlanner"];
  const cell = c => `<td class="neutral">${ci(c)}<br><b>${esc(c.reading)}</b><br><small>per seed: A1 fewer ${c.seeds_a1_fewer} · equal ${c.seeds_equal} · A1 more ${c.seeds_a1_more} (of ${c.n_seeds})</small></td>`;
  const yn = v => v === null || v === undefined ? "–" : v ? "yes" : "no";
  $("r-scen").innerHTML = `<tr><th>Scenario</th><th>A1 mean unmet</th>${cmp.map(c => `<th>vs ${c}<br><small>difference [95% CI]</small></th>`).join("")}<th>Pre-set criterion met<br><small>C1 · C2</small></th></tr>`
    + P.rows.map(r => `<tr><td>${esc(r.scenario)}${r.tuning_scenario ? " <small>(tuning scenario)</small>" : ""}</td><td>${f2(r.a1_unmet)}</td>${cmp.map(c => cell(r.comparisons[c])).join("")}<td>${r.criterion ? `<b>${yn(r.criterion.met)}</b> <small>(${yn(r.criterion.c1)} · ${yn(r.criterion.c2)})</small>` : na("not in the criterion file")}</td></tr>`).join("")
    + `<tr class="sum"><td colspan="2">Readings over ${P.rows.length} scenarios</td>${cmp.map(c => `<td>${Object.entries(P.counts[c]).map(([k, v]) => `${esc(k)}: ${v}`).join("<br>")}</td>`).join("")}<td>met in <b>${P.criterion.met} of ${P.criterion.of}</b></td></tr>`;
  $("r-scen-src").innerHTML = `${esc(P.sign)}. Criterion: ${esc(P.criterion.rule)} (${esc(P.criterion.source)}).<br>` + srcLine(P.source);
  const O = R.oracle;
  $("r-oracle").innerHTML = `<tr><th>Scenario</th><th>A0</th><th>A1</th><th>Oracle</th><th>A1 − Oracle</th><th>share of the A0-to-Oracle gap closed by A1</th></tr>`
    + O.rows.map(r => `<tr><td>${esc(r.scenario)}</td><td>${f2(r.A0)}</td><td>${f2(r.A1)}</td><td>${f2(r.Oracle)}</td><td>${f2(r.a1_minus_oracle)}</td><td>${r.gap_closed === null ? na("A0 and Oracle equal") : pct(r.gap_closed)}</td></tr>`).join("");
  $("r-oracle-src").innerHTML = `Mean unmet requests per run, paired on the same seeds. The Oracle is a ${esc(opts.oracle_label || "clairvoyant benchmark (sees future demand), not a deployable policy")}. ${esc(O.gap_note)}.<br>` + srcLine(O.source);
  const BB = O.by_backend;
  $("r-oracle-b").innerHTML = `<tr><th>Scenario</th><th>Oracle mean unmet, NetworkX</th><th>Oracle mean unmet, OR-Tools</th></tr>`
    + BB.rows.map(r => `<tr><td>${esc(r.scenario)}</td><td>${f2(r.networkx)}</td><td>${f2(r.ortools)}</td></tr>`).join("");
  $("r-oracle-b-src").innerHTML = `${esc(BB.note)}.<br>Source: ${BB.files.map(esc).join(", ")}`;
  const D = R.day4;
  const parts = r => ["networkx", "ortools"].map(b => `<td>${r.parts[b] ? Object.entries(r.parts[b]).map(([k, c]) => `${esc(k)}: ${ci(c)} <small>${esc(c.outcome)}</small>`).join("<br>") : na("not in this backend's file")}</td>`).join("");
  $("r-day4").innerHTML = `<tr><th>Hypothesis</th><th>Verdict</th><th>NetworkX (primary)</th><th>OR-Tools (sensitivity)</th></tr>`
    + D.rows.map(r => `<tr><td><b>${esc(r.id)}</b> ${esc(r.claim)}</td><td><b>${esc(r.label)}</b></td>${parts(r)}</tr>`).join("");
  $("r-fa").innerHTML = `<p><b>Cost of false alarms</b> (${esc(D.false_alarm_note)}):</p><ul>${["networkx", "ortools"].map(b => { const f = D.false_alarm[b]; return f ? `<li>${b === "networkx" ? "NetworkX" : "OR-Tools"}: extra repositioning trips ${ci(f.extra_moves_no_shock)}; extra unmet requests ${ci(f.extra_unmet_shock)}</li>` : `<li>${b}: ${na("not in the file")}</li>`; }).join("")}</ul>`;
  $("r-day4-src").innerHTML = `${esc(D.source.note)}<br>Source: ${D.source.files.map(esc).join(", ")}; verdict text ${esc(D.source.text)} · ${esc(D.source.seeds)}`;
  $("claims-ok").innerHTML = R.claims.allowed.map(x => `<li>${esc(x)}</li>`).join("");
  $("claims-no").innerHTML = R.claims.not_allowed.map(x => `<li>${esc(x)}</li>`).join("");
  $("claims-scope").textContent = R.claims.scope;
  $("r-snapshot").hidden = !R.snapshot;
  if (R.snapshot) $("r-snapshot").textContent = `Recorded-only mode: this section is a ${R.snapshot.note.replace(/^snapshot/, "snapshot")} (taken ${R.snapshot.taken}).`;
}

function syncControls() {
  const moving = ui.playing || ui.seeking, ready = !!S && !ui.offline;
  const canStep = ready && !S.failed && !S.done;
  const set = (id, on, why = "") => { const el = $(id); el.disabled = !on; el.title = on ? "" : why; };
  const ended = S && S.done ? "the run has ended: press Reset" : S && S.failed ? "the run stopped after an error: press Reset" : ui.offline ? "not connected: press Reset" : "";
  set("start", canStep && !moving && !ui.busy && S.t === 0, ended || (S && S.t > 0 ? "already started: use Resume" : ""));
  set("pause", moving, "not running");
  set("resume", canStep && !moving && !ui.busy && S.t > 0, ended || (moving ? "already running" : "use Start"));
  set("step", canStep && !moving && !ui.busy, ended || "pause first");
  const laterShock = S && S.meta.shocks.some(s => !s.injected && s.kind !== "RAMP" && s.start > S.t);
  set("to-shock", canStep && !moving && !ui.busy && isLive() && laterShock, ended || (isReplay() ? "not available in a recorded session" : "no later scheduled shock"));
  set("to-move", canStep && !moving && !ui.busy && isLive() && a1Family().length > 0, ended || (isReplay() ? "not available in a recorded session" : "no A1-family policy in this run"));
  set("to-end", canStep && !moving && !ui.busy, ended || "pause first");
  set("export", ready && !moving && !ui.busy, "pause first");
  set("import", !moving && !ui.busy, "pause first");
  set("reset", true);
  const shockOk = canStep && !moving && !ui.busy && isLive();
  const shockWhy = isReplay() ? "what-if shocks can only be added to a live run" : moving ? "pause first: shocks can only be added while paused" : ended;
  for (const id of ["shock-go", "shock-mult", "shock-start", "shock-dur"]) set(id, shockOk, shockWhy);
  for (const box of document.querySelectorAll("#shock-zones input")) box.disabled = !shockOk;
  const n = document.querySelectorAll("#policies input:checked").length;
  for (const box of document.querySelectorAll("#policies input")) box.disabled = ui.busy || (box.checked ? n <= 2 : n >= 5);
  for (const id of ["scenario", "seed", "preset"]) $(id).disabled = ui.busy || recordedOnly();
  if (recordedOnly()) for (const box of document.querySelectorAll("#policies input")) box.disabled = true;
  set("lib-load", !moving && !ui.busy && !!(opts && opts.library && opts.library.length), moving ? "pause first" : "no recorded sessions");
  $("library").disabled = moving || ui.busy;
  if (S) {
    if (!ui.shockStartEdited || Number($("shock-start").value) < S.t) $("shock-start").value = Math.min(S.t, S.meta.horizon - 1);
    $("shock-start").min = S.t; $("shock-start").max = S.meta.horizon - 1;
    renderStatus();
  }
}

function render() {
  chooseView();
  renderHeader(); renderBanners(); renderSetup(); renderPanels(); renderTable(); renderCharts();
  renderIntel(); renderResultsNote(); syncControls();
}
function renderResultsNote() {
  const nx = S.backend.active === "networkx" && !isReplay();
  $("r-backend-note").hidden = !nx;
  $("r-backend-note").textContent = nx ? "This live run uses NetworkX (OR-Tools is not available here). Every stored figure in this section comes from OR-Tools runs, except the Oracle table that lists both backends; single runs on NetworkX can differ from them." : "";
}

/* ------------------------------------------------------------------ tooltips */
document.addEventListener("mousemove", e => {
  const t = e.target.closest && e.target.closest("[data-tip]"), tip = $("tip");
  if (!t) { tip.hidden = true; return; }
  tip.textContent = t.getAttribute("data-tip"); tip.hidden = false;
  tip.style.left = Math.max(4, Math.min(e.clientX + 14, window.innerWidth - tip.offsetWidth - 8)) + "px";
  tip.style.top = Math.min(e.clientY + 14, window.innerHeight - tip.offsetHeight - 6) + "px";
});

/* ------------------------------------------------------------------ start-up and wiring */
async function init() {
  $("speed").innerHTML = SPEEDS.map(v => `<option value="${v}">${v} ms per step</option>`).join("");
  $("speed").value = "300";
  $("map-legend").innerHTML = MX.mapLegend();
  const ok = await request(async () => {
    opts = await api("/api/options");
    $("policies").insertAdjacentHTML("beforeend", opts.policies.map(p =>
      `<label title="${esc(p.label)}"><input type="checkbox" value="${esc(p.id)}"><i class="key" style="background:${MX.style(p.id).color}"></i>${esc(p.id)}</label>`).join(""));
    $("shock-zones").insertAdjacentHTML("beforeend", opts.zones.map(z => `<label><input type="checkbox" value="${z}"${z === "B" ? " checked" : ""}>${z}</label>`).join(""));
    $("shock-mult").max = opts.shock_limits.max_multiplier;
    S = await api("/api/state");
    if (isReplay()) ui.libId = (await api("/api/library")).current;
    render();
  });
  if (ok) api("/api/results").then(renderResults, e => renderResults({ error: `stored results could not be loaded: ${e.message}` }));
  if (!ok && !opts) showAlert(`Could not load the page data from the simulation server at ${location.host}. Check that start_demo.bat is running, then reload this page.`, false);
}

if (PRESENT) document.body.classList.add("present");
$("lib-load").onclick = () => loadLibrary($("library").value);
/* keyboard shortcuts: Space = start / pause, N = one step, R = reset (not while typing in a field) */
document.addEventListener("keydown", e => {
  if (e.ctrlKey || e.altKey || e.metaKey || e.repeat) return;
  const t = e.target, tag = t && t.tagName;
  if (tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA" || (t && t.isContentEditable)) return;
  if (e.key === " " || e.code === "Space") {
    if (tag === "BUTTON" || tag === "SUMMARY") return;      // Space on a focused button presses that button
    e.preventDefault();
    if (ui.playing || ui.seeking) pause();
    else if (!$("start").disabled) play();
    else if (!$("resume").disabled) play();
  } else if (e.key === "n" || e.key === "N") {
    if (!$("step").disabled) { e.preventDefault(); request(() => advance(1)); }
  } else if (e.key === "r" || e.key === "R") {
    e.preventDefault(); reset();
  }
});
$("start").onclick = play;
$("resume").onclick = play;
$("pause").onclick = pause;
$("step").onclick = () => request(() => advance(1));
$("to-shock").onclick = () => seek("shock");
$("to-move").onclick = () => seek("a1_move");
$("to-end").onclick = () => seek("end");
$("reset").onclick = reset;
$("alert-reset").onclick = reset;
$("export").onclick = exportSession;
$("import").onclick = () => $("import-file").click();
$("import-file").onchange = e => { const f = e.target.files[0]; e.target.value = ""; if (f) importSession(f); };
$("shock-go").onclick = applyShock;
$("shock-start").oninput = () => { ui.shockStartEdited = true; };
$("speed").onchange = () => { if (S) renderStatus(); };
$("scenario").onchange = () => { $("preset").value = ""; reset(); };
$("seed").onchange = () => { reset(); };
$("seed").oninput = () => { if (readSeed() !== null) { $("seed-msg").textContent = ""; $("seed").setAttribute("aria-invalid", "false"); } };
$("seed").onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); $("seed").blur(); } };
$("policies").onchange = () => { syncControls(); reset(); };
$("preset").onchange = e => {
  const p = opts.presets.find(x => x.key === e.target.value);
  if (p) { $("scenario").value = p.scenario; $("seed").value = p.seed; reset(); }
};
$("left").onchange = e => { if (e.target.value === ui.right) ui.right = ui.left; ui.left = e.target.value; render(); };
$("right").onchange = e => { if (e.target.value === ui.left) ui.left = ui.right; ui.right = e.target.value; render(); };
$("focus").onchange = e => { ui.focus = e.target.value; render(); };
$("intel-policy").onchange = e => { ui.explain = e.target.value; render(); };
$("pipeline-detail").addEventListener("toggle", () => { if (S) render(); });
$("zone").onchange = e => { ui.zone = Number(e.target.value); render(); };
$("ahead").onchange = e => { ui.ahead = Number(e.target.value); render(); };
for (const id of ["map-left", "map-right"]) $(id).addEventListener("click", e => {
  const t = e.target.closest("[data-zone]");
  if (t && S) { ui.zone = Number(t.dataset.zone); render(); }
});
let resizing = null;
window.addEventListener("resize", () => { clearTimeout(resizing); resizing = setTimeout(() => { if (S) render(); }, 150); });
window.MAVRYX = { get state() { return S; }, ui };       // read-only hook for the automated UI test
init();
