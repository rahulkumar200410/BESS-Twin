// Quick calibration from bench logs in the browser. Same method as bench/calibrate.py for the
// parameters it fits here (Q_cell from T1, R25 / soc_gain / R_T_slope from T4 and T3 current edges);
// polarisation, OCV, heat capacity and the cell spread stay at their model values unless a calib.json
// from calibrate.py is loaded instead. Pure function: no DOM, no engine state.
function quickCalib(files, defaults) {
  const D = Object.assign({R_T_slope: 0.015, soc_width: 0.08, soc_gain: 0.6, Q_datasheet: 2.8}, defaults || {});
  const mean = x => x.reduce((a, b) => a + b, 0) / x.length;
  const std = x => { const m = mean(x); return Math.sqrt(x.reduce((a, b) => a + (b - m) * (b - m), 0) / Math.max(1, x.length - 1)); };
  const linfit = (x, y) => { const mx = mean(x), my = mean(y); let sxy = 0, sxx = 0; for (let i = 0; i < x.length; i++) { sxy += (x[i] - mx) * (y[i] - my); sxx += (x[i] - mx) * (x[i] - mx); } const b = sxx ? sxy / sxx : 0; return [my - b * mx, b]; };
  const parse = text => {
    const rows = []; let header = null, synthetic = false, first = true;
    for (const raw of String(text).split(/\r?\n/)) {
      const line = raw.trim();
      if (first && /SYNTHETIC/i.test(line)) synthetic = true;
      first = false;
      if (!line || line.startsWith("#")) continue;
      const parts = line.split(",").map(s => s.trim());
      if (!header) { header = parts; continue; }
      const r = {}; header.forEach((h, i) => { r[h] = parseFloat(parts[i]); }); rows.push(r);
    }
    const ok = header && ["t_s", "V", "I_A"].every(h => header.includes(h));
    return {rows, synthetic, ok, header: header || []};
  };
  const pulses = rows => {
    const t = rows.map(r => r.t_s), V = rows.map(r => r.V), I = rows.map(r => r.I_A), T = rows.map(r => isFinite(r.T_C) ? r.T_C : 25);
    const edges = []; for (let i = 1; i < I.length; i++) if (Math.abs(I[i] - I[i - 1]) > 0.5) edges.push(i);
    const qcum = [0]; for (let k = 1; k < t.length; k++) qcum.push(qcum[k - 1] + (Math.abs(I[k - 1]) > 0.05 ? I[k - 1] : 0) * (t[k] - t[k - 1]) / 3600);
    const R0 = [];
    for (const i of edges) {
      const dI = I[i] - I[i - 1], te = 0.5 * (t[i] + t[i - 1]);
      const bw = [], aw = [];
      for (let j = Math.max(0, i - 40); j < i; j++) if (te - t[j] <= 1.0) bw.push(j);
      for (let j = i; j < Math.min(t.length, i + 40); j++) if (t[j] - te <= 1.0 && Math.abs(I[j] - I[i]) < 0.3) aw.push(j);
      if (bw.length < 3 || aw.length < 3) continue;
      const pre = linfit(bw.map(j => t[j] - te), bw.map(j => V[j]))[0], post = linfit(aw.map(j => t[j] - te), aw.map(j => V[j]))[0];
      R0.push({R: (pre - post) / dI, dI: Math.abs(dI), q: qcum[i], T: T[i]});
    }
    const bigE = R0.filter(x => x.dI >= 4.0), use = bigE.length ? bigE : R0;
    if (!use.length) return null;
    const big = use.map(x => x.R);
    return {R0: mean(big), R0_sd: big.length > 1 ? std(big) / Math.sqrt(big.length) : NaN, n_edges: big.length, T: mean(T), edges: use};
  };
  const out = {fit: {}, notes: [], synthetic: false, errors: []};
  let Qref = D.Q_datasheet, t1 = null;
  const t4 = [];
  for (const f of files) {
    const p = parse(f.text); if (p.synthetic) out.synthetic = true;
    if (!p.ok) { out.errors.push(`${f.name}: needs the columns t_s, V, I_A (and T_C), as in BENCH_TEST_GUIDE.md.`); continue; }
    if (/T1_capacity/i.test(f.name)) t1 = p.rows;
    else { const m = f.name.match(/T4_soc(\d+)(?:_(\d+)C)?/i); if (m) { const a = pulses(p.rows); if (a) t4.push(Object.assign({soc: +m[1] / 100, amb: m[2] ? +m[2] : 25}, a)); else out.errors.push(`${f.name}: no current steps above 0.5 A found.`); }
      else out.errors.push(`${f.name}: name it T1_capacity.csv or T4_soc<NN>.csv (T4_soc<NN>_<TT>C.csv for another ambient).`); }
  }
  if (t1 && t1.length > 10) {
    let Ah = 0; for (let k = 1; k < t1.length; k++) Ah += t1[k - 1].I_A * (t1[k].t_s - t1[k - 1].t_s) / 3600;
    Qref = Ah; out.fit.Q_cell = Ah;
    out.notes.push({k: "Q_cell", test: "T1", value: Ah, pass: Math.abs(Ah / D.Q_datasheet - 1) <= 0.05, note: `${(Ah / D.Q_datasheet - 1) * 100 >= 0 ? "+" : ""}${((Ah / D.Q_datasheet - 1) * 100).toFixed(1)} % vs ${D.Q_datasheet} Ah data sheet (criterion ±5 %)`});
  }
  if (t4.length) {
    let slope = D.R_T_slope, gain = D.soc_gain; const w = D.soc_width;
    const at = (s, a) => t4.find(x => Math.abs(x.soc - s) < 1e-9 && x.amb === a);
    const hot = t4.find(x => x.amb !== 25 && at(x.soc, 25));
    if (hot) {
      const ref = at(hot.soc, 25), s = -Math.log(hot.R0 / ref.R0) / (hot.T - ref.T);
      const se = Math.hypot(hot.R0_sd / hot.R0, ref.R0_sd / ref.R0) / Math.abs(hot.T - ref.T);
      slope = s; out.fit.R_T_slope = s;
      out.notes.push({k: "R_T_slope", test: "T3", value: s, pass: se / Math.abs(s) < 0.3, note: `${(ref.R0 * 1e3).toFixed(2)} mΩ at ${ref.T.toFixed(1)} °C vs ${(hot.R0 * 1e3).toFixed(2)} at ${hot.T.toFixed(1)} °C`});
    }
    const mid = t4.filter(x => x.amb === 25 && x.soc >= 0.5);
    if (mid.length) {
      const Rmid = mean(mid.map(v => v.R0 * Math.exp(slope * (v.T - 25))));
      const low = t4.filter(x => x.amb === 25 && x.soc <= 0.2).sort((a, b) => a.soc - b.soc);
      if (low.length) {
        const v = low[0], gs = v.edges.map(e => { const se = v.soc - e.q / Qref, r = e.R * Math.exp(slope * (e.T - 25)) / Rmid; return (r - 1) / (Math.exp(-se / w) - r * Math.exp(-0.5 / w)); });
        const g = mean(gs), rel = std(gs) / Math.sqrt(gs.length) / Math.max(Math.abs(g), 1e-9);
        if (rel < 0.3) { gain = g; out.fit.soc_gain = g; }
        out.notes.push({k: "soc_gain", test: "T4", value: g, pass: rel < 0.3, note: `${gs.length} edges near ${Math.round(v.soc * 100)} % SOC; relative uncertainty ${Math.round(rel * 100)} %`});
      }
      const R25 = Rmid / (1 + gain * Math.exp(-0.5 / w));
      out.fit.R25 = R25;
      out.notes.push({k: "R25", test: "T4", value: R25, pass: true, note: `${mid.reduce((a, v) => a + v.n_edges, 0)} current edges ≥ 4 A at ≥ 50 % SOC`});
    } else out.errors.push("R25 needs at least one T4 file at 50 % SOC or more, at 25 °C.");
  }
  return out;
}
if (typeof module !== "undefined") module.exports = {quickCalib};
