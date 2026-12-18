"use strict";
// Static dashboard: reads data.json written by `python -m fundarb report`. No network calls other than data.json.
let D = null;
const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const num = (v, d = 2) => (typeof v === "number" && isFinite(v) ? v.toLocaleString(undefined, { minimumFractionDigits: d, maximumFractionDigits: d }) : "n/a");
const pct = (v, d = 2) => (typeof v === "number" && isFinite(v) ? (v * 100).toFixed(d) + "%" : "n/a");
const sgn = (v) => (typeof v === "number" ? (v > 0 ? "pos" : v < 0 ? "neg" : "") : "");
const time = (ms) => (ms ? new Date(ms).toISOString().replace("T", " ").slice(0, 16) + " UTC" : "n/a");
const SERIES = ["--series-1", "--series-2", "--series-3", "--series-4", "--series-5", "--series-6"];
const FAMILIES = ["spot_perp", "perp_perp", "mean_reversion", "momentum", "portfolio", "adaptive"]; // fixed colour order

function tile(k, v, cls = "") { return `<div class="tile"><div class="k">${esc(k)}</div><div class="v ${cls}">${v}</div></div>`; }
function table(rows, cols) {
  if (!rows || !rows.length) return `<p class="muted">No data yet.</p>`;
  const h = cols.map((c) => `<th class="${c.num ? "num" : ""}">${esc(c.h)}</th>`).join("");
  const b = rows.map((r) => "<tr>" + cols.map((c) => { const v = c.f(r); return `<td class="${c.num ? "num" : ""} ${c.cls ? c.cls(r) : ""}">${v}</td>`; }).join("") + "</tr>").join("");
  return `<div class="card"><table><thead><tr>${h}</tr></thead><tbody>${b}</tbody></table></div>`;
}
function pill(ok, yes = "pass", no = "fail") { return ok === null || ok === undefined ? `<span class="pill">n/a</span>` : `<span class="pill ${ok ? "good" : "bad"}">${ok ? "✓ " + yes : "✗ " + no}</span>`; }

// ---- line chart with crosshair tooltip (one axis; legend + end labels when >= 2 series) ----
function lineChart(series, { yFmt = (v) => num(v, 0), title = "" } = {}) {
  series = series.filter((s) => s.points && s.points.length > 1);
  if (!series.length) return `<p class="muted">No curve recorded.</p>`;
  const W = 900, H = 260, L = 64, R = series.length > 1 ? 110 : 16, T = 10, B = 28;
  const xs = series.flatMap((s) => s.points.map((p) => p[0])), ys = series.flatMap((s) => s.points.map((p) => p[1]));
  const x0 = Math.min(...xs), x1 = Math.max(...xs); let y0 = Math.min(...ys), y1 = Math.max(...ys);
  if (y0 === y1) { y0 -= 1; y1 += 1; }
  const pad = (y1 - y0) * 0.08; y0 -= pad; y1 += pad;
  const X = (v) => L + ((v - x0) / (x1 - x0 || 1)) * (W - L - R), Y = (v) => T + (1 - (v - y0) / (y1 - y0)) * (H - T - B);
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((f) => y0 + f * (y1 - y0));
  const id = "c" + Math.random().toString(36).slice(2, 8);
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(title)}" id="${id}"><g class="grid">`;
  s += ticks.map((t) => `<line x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}"/>`).join("") + `</g><g class="axis">`;
  s += ticks.map((t) => `<text x="${L - 6}" y="${Y(t) + 4}" text-anchor="end">${esc(yFmt(t))}</text>`).join("");
  s += [0, 0.5, 1].map((f) => { const v = x0 + f * (x1 - x0); return `<text x="${X(v)}" y="${H - 8}" text-anchor="${f === 0 ? "start" : f === 1 ? "end" : "middle"}">${x1 - x0 < 2 * 864e5 ? new Date(v).toISOString().slice(11, 16) + " UTC" : new Date(v).toISOString().slice(0, 10)}</text>`; }).join("") + `</g>`;
  series.forEach((sr, i) => {
    const d = sr.points.map((p, j) => (j ? "L" : "M") + X(p[0]).toFixed(1) + "," + Y(p[1]).toFixed(1)).join("");
    s += `<path d="${d}" fill="none" stroke="var(${sr.color || SERIES[i]})" stroke-width="2" stroke-linejoin="round"/>`;
  });
  if (series.length > 1) {   // end labels: series ending within 12px share one label so text never overlaps
    const ends = series.map((sr) => { const p = sr.points[sr.points.length - 1]; return { x: X(p[0]), y: Y(p[1]), name: sr.name }; }).sort((a, b) => a.y - b.y);
    const groups = [];
    for (const e of ends) { const g = groups[groups.length - 1]; if (g && e.y - g.y < 12) g.names.push(e.name); else groups.push({ x: e.x, y: e.y, names: [e.name] }); }
    let prev = -Infinity;
    for (const g of groups) { const y = Math.max(g.y + 4, prev + 13); prev = y; s += `<text x="${g.x + 6}" y="${y}" class="axis" style="fill:var(--text-secondary);font-size:11px">${esc(g.names[0] + (g.names.length > 1 ? ` +${g.names.length - 1}` : ""))}</text>`; }
  }
  s += `<line class="xh" x1="0" x2="0" y1="${T}" y2="${H - B}" stroke="var(--text-secondary)" stroke-dasharray="3 3" visibility="hidden"/>`;
  s += `<rect x="${L}" y="${T}" width="${W - L - R}" height="${H - T - B}" fill="transparent"/></svg>`;
  const legend = series.length > 1 ? `<div class="legend">${series.map((sr, i) => `<span><i style="background:var(${sr.color || SERIES[i]})"></i>${esc(sr.name)}</span>`).join("")}</div>` : "";
  setTimeout(() => wire(id, series, { X, x0, x1, L, R, W, yFmt }), 0);
  return `<div class="chart">${title ? `<h3>${esc(title)}</h3>` : ""}${legend}${s}</div>`;
}
function wire(id, series, g) {
  const svg = document.getElementById(id); if (!svg) return;
  const tip = $("#tooltip"), xh = svg.querySelector(".xh");
  svg.addEventListener("mousemove", (e) => {
    const r = svg.getBoundingClientRect(), vx = ((e.clientX - r.left) / r.width) * g.W;
    const t = g.x0 + ((vx - g.L) / (g.W - g.L - g.R)) * (g.x1 - g.x0);
    const rows = series.map((sr) => { let best = sr.points[0]; for (const p of sr.points) if (Math.abs(p[0] - t) < Math.abs(best[0] - t)) best = p; return [sr.name, best]; });
    xh.setAttribute("x1", g.X(rows[0][1][0])); xh.setAttribute("x2", g.X(rows[0][1][0])); xh.setAttribute("visibility", "visible");
    tip.innerHTML = `<b>${time(rows[0][1][0])}</b><br>` + rows.map(([n, p]) => `${esc(n)}: ${esc(g.yFmt(p[1]))}`).join("<br>");
    tip.hidden = false; tip.style.left = e.clientX + 14 + "px"; tip.style.top = e.clientY + 10 + "px";
  });
  svg.addEventListener("mouseleave", () => { tip.hidden = true; xh.setAttribute("visibility", "hidden"); });
}

// ---- pages ----
const pages = {
  overview() {
    const p = D.paper && D.paper.report, conn = D.connectivity;
    const fams = Object.values(D.backtests_latest || {});
    const ok = conn ? Object.entries(conn.summary || {}) : [];
    let h = `<h2>System status</h2><div class="tiles">`;
    h += tile("Connected exchanges", conn ? `${ok.filter(([, v]) => v === "ok").length} ok / ${ok.length}` : "not tested");
    h += tile("Strategy versions", (D.versions.versions || []).length);
    h += tile("Validated versions", (D.versions.versions || []).filter((v) => v.status === "validated").length);
    h += tile("Experiments", (D.experiments || []).length);
    h += tile("Paper balance", p ? num(p.equity) : "no session");
    h += tile("Paper net P&L", p ? num(p.net_pnl) : "n/a", p ? sgn(p.net_pnl) : "");
    h += tile("Funding received (paper)", p ? num(p.funding_received) : "n/a");
    h += tile("Funding paid (paper)", p ? num(p.funding_paid) : "n/a");
    h += tile("Net funding (paper)", p ? num(p.funding_received - p.funding_paid) : "n/a");
    h += tile("Open paper positions", p ? p.open_positions : 0) + `</div>`;
    if (conn) h += `<h2>Exchange connectivity <span class="muted">(${time(conn.tested_at)})</span></h2>` + table(ok.map(([k, v]) => ({ k, v, e: conn.exchanges[k] })), [
      { h: "Exchange", f: (r) => esc(r.k) }, { h: "Status", f: (r) => pill(r.v === "ok", "ok", r.v) },
      { h: "Contracts", f: (r) => r.e.contracts?.contracts ?? "-", num: true }, { h: "REST p50 ms", f: (r) => num(r.e.http?.latency_ms_p50, 0), num: true },
      { h: "WebSocket", f: (r) => r.e.websocket ? (r.e.websocket.connected ? `${r.e.websocket.snapshots} msgs` : esc(r.e.websocket.error)) : "-" },
      { h: "Errors", f: (r) => esc(Object.entries(r.e).filter(([, x]) => x && x.ok === false).map(([k, x]) => k + ": " + (x.category || "")).join("; ")) }]);
    h += `<h2>Active strategies (latest backtests)</h2>` + btTable(fams);
    return h;
  },
  scanner() {
    const sc = D.scanner;
    if (!sc) return `<h2>Funding scanner</h2><p class="muted">No scan saved. Run the "Funding scanner" workflow or <code>python -m fundarb scan</code>.</p>`;
    let h = `<h2>Funding scanner <span class="muted">${time(sc.ts)}</span></h2><div class="row"><label>Category <select id="cat"><option value="">all</option>${[...new Set(sc.opportunities.map((o) => o.category))].map((c) => `<option>${esc(c)}</option>`).join("")}</select></label></div><div id="opps"></div>`;
    h += `<h3>Live funding by contract</h3>` + table(sc.snapshots.slice().sort((a, b) => (b.rate / b.interval_h) - (a.rate / a.interval_h)), [
      { h: "Asset", f: (s) => esc(s.asset) }, { h: "Exchange", f: (s) => esc(s.exchange) }, { h: "Contract", f: (s) => esc(s.native) },
      { h: "Funding", f: (s) => pct(s.rate, 4), num: true, cls: (s) => sgn(s.rate) }, { h: "Kind", f: (s) => esc(s.rate_kind) },
      { h: "Direction", f: (s) => (s.rate > 0 ? "longs pay shorts" : s.rate < 0 ? "shorts pay longs" : "flat") },
      { h: "Interval", f: (s) => s.interval_h + "h", num: true }, { h: "Next settlement", f: (s) => time(s.next_funding_ts) + (s.next_ts_source === "reconstructed" ? " *" : "") },
      { h: "8h-equiv", f: (s) => pct(s.rate / s.interval_h * 8, 4), num: true }, { h: "APR-equiv", f: (s) => pct(s.rate / s.interval_h * 8760, 1), num: true },
      { h: "Basis bps", f: (s) => num(s.mark && s.index ? (s.mark / s.index - 1) * 1e4 : null, 1), num: true },
      { h: "24h vol $M", f: (s) => num(s.volume_24h_usd / 1e6, 1), num: true }]) + `<p class="muted">* next settlement derived from the venue's interval grid (exchange does not publish it).</p>`;
    setTimeout(() => { const draw = () => { const c = $("#cat").value; $("#opps").innerHTML = oppTable(sc.opportunities.filter((o) => !c || o.category === c)); }; $("#cat").onchange = draw; draw(); });
    return h;
  },
  research() {
    let h = `<h2>Strategy versions</h2>` + table(D.versions.versions, [
      { h: "Version", f: (v) => esc(v.id) }, { h: "Status", f: (v) => `<span class="pill ${v.status === "validated" ? "good" : v.status === "rejected" ? "bad" : v.status === "baseline" ? "warn" : ""}">${esc(v.status)}</span>` },
      { h: "Parent", f: (v) => esc(v.parent || "") }, { h: "Change", f: (v) => esc(JSON.stringify(v.rule_changes || {})) }, { h: "Reason", f: (v) => esc((v.reason || "").slice(0, 90)) }]);
    if (D.rules) h += `<h2>Extracted rules (${D.rules.rules.length})</h2>` + table(D.rules.rules, [
      { h: "ID", f: (r) => esc(r.id) }, { h: "Rule", f: (r) => esc(r.text) }, { h: "Source", f: (r) => esc(r.source) }, { h: "Implementation", f: (r) => esc((r.implementation || []).join(", ")) }]);
    for (const [k, v] of Object.entries(D.docs || {})) h += `<details class="card"><summary>${esc(k)}</summary><div class="md">${esc(v)}</div></details>`;
    return h;
  },
  backtests() {
    const fams = Object.values(D.backtests_latest || {});
    let h = `<h2>Strategy comparison</h2>` + btTable(fams);
    h += lineChart(FAMILIES.filter((f) => D.backtests_latest[f]).map((f) => ({ name: f, color: SERIES[FAMILIES.indexOf(f)], points: (D.backtests_latest[f].curve || []).map((c) => [c[0], (c[1] / D.backtests_latest[f].metrics.capital - 1) * 100]) })),
      { title: "Net return on capital, % (after all costs)", yFmt: (v) => v.toFixed(2) + "%" });
    for (const b of fams) {
      h += `<h3>${esc(b.family)} - ${esc(b.version)} ${b.synthetic_data ? '<span class="pill bad">SYNTHETIC</span>' : ""}</h3>`;
      h += table(b.trades.slice(-60).reverse(), [
        { h: "Type", f: (t) => esc(t.type) }, { h: "Asset", f: (t) => esc(t.asset) }, { h: "Legs", f: (t) => esc(t.legs.join(" / ")) },
        { h: "Open", f: (t) => time(t.open_ts) }, { h: "Hold h", f: (t) => num(t.hold_h, 0), num: true }, { h: "Notional", f: (t) => num(t.notional, 0), num: true },
        { h: "Funding", f: (t) => num(t.net_funding), num: true, cls: (t) => sgn(t.net_funding) }, { h: "Fees+slip", f: (t) => num(t.fees + t.slippage), num: true },
        { h: "Basis", f: (t) => num(t.basis_pnl), num: true, cls: (t) => sgn(t.basis_pnl) }, { h: "Liq", f: (t) => t.liquidated_legs || "", num: true },
        { h: "Net", f: (t) => num(t.net_pnl), num: true, cls: (t) => sgn(t.net_pnl) }, { h: "Exit", f: (t) => esc(t.exit_reason) }]);
    }
    if (D.liquidation) h += `<h2>Liquidation simulations</h2>` + table(D.liquidation.rows, [
      { h: "Position", f: (r) => esc(r.kind) }, { h: "Leverage", f: (r) => r.leverage + "x", num: true }, { h: "Approx. liq. move", f: (r) => pct(r.approx_liq_move, 1), num: true },
      { h: "Scenarios that liquidate a leg", f: (r) => esc(r.scenarios.filter((s) => s.liquidated.length).map((s) => s.scenario + (s.one_leg_liquidated ? " (one leg)" : "")).join(", ") || "none") }]);
    const v = D.validation || {};
    if (Object.keys(v).length) h += `<h2>Validation gates</h2>` + table(Object.values(v), [
      { h: "Family", f: (r) => esc(r.family) }, ...["1_correctness", "2_costs", "3_data_quality", "4_out_of_sample", "5_walk_forward", "6_risk", "7_sensitivity"].map((g) => ({ h: g.slice(2), f: (r) => pill(r.gates[g]?.pass) })),
      { h: "WF positive", f: (r) => pct(r.walk_forward.positive_share, 0), num: true }, { h: "Test net", f: (r) => num(r.windows.test.net_profit), num: true, cls: (r) => sgn(r.windows.test.net_profit) }]);
    return h;
  },
  learning() {
    const f = D.failures || [];
    const byCat = {}; f.forEach((x) => (byCat[x.category] = (byCat[x.category] || 0) + 1));
    let h = `<h2>Failure categories (all time)</h2><div class="tiles">${Object.entries(byCat).sort((a, b) => b[1] - a[1]).map(([k, v]) => tile(k, v)).join("")}</div>`;
    h += `<h2>Experiments</h2>` + table((D.experiments || []).slice().reverse(), [
      { h: "ID", f: (e) => esc(e.id) }, { h: "Family", f: (e) => esc(e.family) }, { h: "Type", f: (e) => esc(e.type) }, { h: "Hypothesis", f: (e) => esc(e.hypothesis_text || e.version || "") },
      { h: "Decision", f: (e) => e.decision ? pill(e.decision === "validated", "validated", e.decision) : "" }, { h: "Reason", f: (e) => esc((e.reason || "").slice(0, 100)) },
      { h: "Data", f: (e) => (e.synthetic_data ? '<span class="pill bad">SYNTHETIC</span>' : esc(e.data_fingerprint || "")) }]);
    h += `<h2>Root-cause analysis (latest failures)</h2>` + table(f.slice(-80).reverse(), [
      { h: "ID", f: (x) => esc(x.id) }, { h: "Version", f: (x) => esc(x.strategy_version) }, { h: "Category", f: (x) => esc(x.category) },
      { h: "Severity", f: (x) => `<span class="pill ${x.severity === "high" ? "bad" : x.severity === "medium" ? "warn" : ""}">${esc(x.severity)}</span>` },
      { h: "Root cause", f: (x) => esc((x.root_cause || "").slice(0, 110)) }, { h: "Loss $", f: (x) => num(x.evidence?.loss_usd), num: true },
      { h: "Corrective", f: (x) => esc((x.corrective_action || []).join(", ")) }, { h: "Status", f: (x) => esc(x.validation_status) }]);
    const fc = D.forecast;
    if (fc) h += `<h2>Funding forecast errors (out-of-sample, walk-forward)</h2>` + table(Object.entries(fc.series).filter(([, v]) => v.next_settlement.best), [
      { h: "Series", f: ([k]) => esc(k) }, { h: "Best model", f: ([, v]) => esc(v.next_settlement.best) },
      { h: "MAE last (bp/h)", f: ([, v]) => num(v.next_settlement.last.mae * 1e4, 3), num: true }, { h: "MAE best", f: ([, v]) => num(v.next_settlement[v.next_settlement.best].mae * 1e4, 3), num: true },
      { h: "Skill vs last", f: ([, v]) => pct(v.next_settlement[v.next_settlement.best].skill_vs_last, 1), num: true },
      { h: "Direction acc.", f: ([, v]) => pct(v.next_settlement[v.next_settlement.best].direction_acc, 0), num: true },
      { h: "Next-day best", f: ([, v]) => esc(v.next_day.best || "") }, { h: "Reversal model beats base rate", f: ([, v]) => pill(v.reversal.improves_on_base, "yes", "no") }]);
    h += `<h2>Lessons learned</h2><div class="card md">${esc(D.lessons || "none yet")}</div><h2>Research journal</h2><div class="card md">${esc(D.journal || "none yet")}</div>`;
    return h;
  },
  paper() {
    if (!D.paper) return `<h2>Paper trading</h2><p class="muted">No paper session saved yet. Run the "Paper trading" workflow.</p>`;
    const st = D.paper.state, r = D.paper.report;
    let h = `<h2>Paper trading <span class="badge">SIMULATED</span></h2><div class="tiles">` + tile("Equity", num(r.equity)) + tile("Net P&L", num(r.net_pnl), sgn(r.net_pnl)) + tile("Cash", num(r.cash))
      + tile("Funding received", num(r.funding_received)) + tile("Funding paid", num(r.funding_paid)) + tile("Settlements", r.settlements)
      + tile("Expected vs realised funding", `${num(r.expected_vs_realised.expected)} / ${num(r.expected_vs_realised.realised)}`) + tile("Liquidations", r.liquidations, r.liquidations ? "neg" : "") + `</div>`;
    h += lineChart([{ name: "equity", points: st.equity_curve }], { title: "Paper equity (USD)", yFmt: (v) => num(v, 0) });
    h += `<h3>Open positions</h3>` + table(st.open_positions.flatMap((p) => p.legs.map((l) => ({ p, l }))), [
      { h: "Position", f: (x) => esc(x.p.id) }, { h: "Leg", f: (x) => esc(`${x.l.exchange}:${x.l.market}`) }, { h: "Qty", f: (x) => num(x.l.qty, 6), num: true },
      { h: "Entry", f: (x) => num(x.l.entry_fill, 2), num: true }, { h: "Margin", f: (x) => num(x.l.margin), num: true },
      { h: "Funding +/-", f: (x) => num(x.l.funding_received - x.l.funding_paid), num: true }, { h: "Next settlement", f: (x) => time((x.p.meta.next_settle || {})[x.l.exchange]) }]);
    h += `<h3>Funding events</h3>` + table(st.funding_events.slice(-50).reverse(), [
      { h: "Time", f: (e) => time(e.ts) }, { h: "Exchange", f: (e) => esc(e.exchange) }, { h: "Rate", f: (e) => pct(e.rate, 4), num: true }, { h: "Source", f: (e) => esc(e.rate_source) },
      { h: "Payment", f: (e) => num(e.payment, 4), num: true, cls: (e) => sgn(e.payment) }, { h: "Expected", f: (e) => num(e.expected_payment, 4), num: true }]);
    h += `<h3>Warnings</h3>` + table(st.warnings.slice(-30).reverse(), [{ h: "Time", f: (w) => time(w.ts) }, { h: "Warning", f: (w) => esc(w.warning || w.error) }]);
    return h;
  },
  portfolio() {
    const b = D.backtests_latest.portfolio || Object.values(D.backtests_latest)[0];
    let h = `<h2>Portfolio</h2>`;
    if (b) {
      const m = b.metrics;
      h += `<div class="tiles">` + tile("Capital utilisation", pct(m.capital_utilisation, 1)) + tile("Time in market", pct(m.time_in_market, 1)) + tile("Max residual delta $", num(m.residual_directional_exposure_max_usd)) + tile("Min margin ratio", num(m.margin_ratio_min)) + `</div>`;
      h += `<h3>Exchange exposure (traded notional, ${esc(b.family)})</h3>` + table(Object.entries(m.exchange_exposure_notional || {}), [{ h: "Exchange", f: ([k]) => esc(k) }, { h: "Notional", f: ([, v]) => num(v, 0), num: true }]);
      const assets = {}; (b.trades || []).forEach((t) => (assets[t.asset] = (assets[t.asset] || 0) + t.net_pnl));
      h += `<h3>Net P&L by asset</h3>` + table(Object.entries(assets), [{ h: "Asset", f: ([k]) => esc(k) }, { h: "Net P&L", f: ([, v]) => num(v), num: true, cls: ([, v]) => sgn(v) }]);
    }
    if (D.scanner) h += `<h3>Expected funding income: top actionable opportunities now</h3>` + oppTable(D.scanner.opportunities.filter((o) => o.actionable).slice(0, 10));
    h += `<h3>Constraints</h3><div class="card md">${esc(JSON.stringify(D.config.portfolio, null, 1))}</div>`;
    return h;
  },
  reports() {
    let h = `<h2>Reports</h2><div class="card"><ul>${(D.reports || []).map((r) => `<li><a href="reports/${encodeURIComponent(r)}">${esc(r)}</a></li>`).join("")}</ul></div>`;
    h += `<h2>Historical data coverage</h2>` + table(Object.entries(D.coverage || {}), [
      { h: "Series", f: ([k]) => esc(k) }, { h: "Rows", f: ([, v]) => v.rows, num: true }, { h: "From", f: ([, v]) => time(v.first) }, { h: "To", f: ([, v]) => time(v.last) },
      { h: "Gaps", f: ([, v]) => v.gaps, num: true }, { h: "Missing points", f: ([, v]) => v.missing_points, num: true }, { h: "Source", f: ([, v]) => esc(Object.keys(v.sources || {}).join(",")) }, { h: "Price", f: ([, v]) => esc(v.price_kind || "") }]);
    return h;
  },
};
function btTable(fams) {
  return table(fams, [
    { h: "Family", f: (b) => esc(b.family) }, { h: "Version", f: (b) => esc(b.version) }, { h: "Data", f: (b) => (b.synthetic_data ? '<span class="pill bad">SYNTHETIC</span>' : "exchange") },
    { h: "Net profit", f: (b) => num(b.metrics.net_profit), num: true, cls: (b) => sgn(b.metrics.net_profit) }, { h: "ROI", f: (b) => pct(b.metrics.net_roi), num: true },
    { h: "Ann.", f: (b) => pct(b.metrics.annualised_return), num: true }, { h: "Funding recv", f: (b) => num(b.metrics.total_funding_received), num: true },
    { h: "Funding paid", f: (b) => num(b.metrics.total_funding_paid), num: true }, { h: "Fees", f: (b) => num(b.metrics.total_fees), num: true },
    { h: "Slippage", f: (b) => num(b.metrics.total_slippage), num: true }, { h: "Basis P&L", f: (b) => num(b.metrics.basis_pnl), num: true },
    { h: "Max DD", f: (b) => pct(b.metrics.max_drawdown), num: true }, { h: "Sharpe", f: (b) => num(b.metrics.sharpe), num: true },
    { h: "Trades", f: (b) => b.metrics.trades, num: true }, { h: "Liq.", f: (b) => b.metrics.liquidation_events, num: true }]);
}
function oppTable(o) {
  return table(o, [
    { h: "Type", f: (x) => esc(x.type) }, { h: "Asset", f: (x) => esc(x.asset) }, { h: "Exchange", f: (x) => esc(x.exchange) }, { h: "Side", f: (x) => esc(x.side) },
    { h: "Category", f: (x) => `<span class="pill ${x.actionable ? "good" : ""}">${esc(x.category)}</span>` },
    { h: "Exp. funding $", f: (x) => num(x.expected_funding), num: true }, { h: "Costs $", f: (x) => num(x.total_cost), num: true },
    { h: "Net $", f: (x) => num(x.net_expected), num: true, cls: (x) => sgn(x.net_expected) }, { h: "Break-even settl.", f: (x) => (x.break_even_settlements != null && isFinite(x.break_even_settlements) ? x.break_even_settlements : "∞"), num: true },
    { h: "Net APR on capital", f: (x) => pct(x.net_apr_on_capital, 1), num: true }, { h: "Basis bps", f: (x) => num(x.basis_bps, 1), num: true },
    { h: "Score", f: (x) => num(x.score, 3), num: true }, { h: "Tags", f: (x) => esc((x.tags || []).join(", ")) }]);
}
function route() {
  const k = (location.hash || "#overview").slice(1);
  document.querySelectorAll("#nav a").forEach((a) => a.classList.toggle("active", a.getAttribute("href") === "#" + k));
  $("#page").innerHTML = (pages[k] || pages.overview)();
}
$("#theme").onclick = () => { const r = document.documentElement; const dark = r.dataset.theme ? r.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches; r.dataset.theme = dark ? "light" : "dark"; };
fetch("data.json").then((r) => r.json()).then((d) => {
  D = d;
  const synth = Object.values(d.backtests_latest || {}).some((b) => b.synthetic_data);
  $("#notice").textContent = `Data generated ${d.generated}.` + (synth ? " Some backtests ran on SYNTHETIC data (engine checks only, not market evidence)." : "");
  addEventListener("hashchange", route); route();
}).catch((e) => { $("#page").innerHTML = `<p>Could not load data.json (${esc(e)}). Build it with <code>python -m fundarb report</code>.</p>`; });
