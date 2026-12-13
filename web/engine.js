/* BESS-Twin engine v3.2.0, JavaScript port of bess_platform.py (same equations, same order).
   test_parity.js runs both and compares. Works in the browser (window.BESS) and in node (require). */
(function (root) {
"use strict";
const CELLS = {
  // P28A Ichg_max 6.0 A = conservative team limit; data sheet v1.3: 8.4 A max (23-45 C), 2.8 A standard.
  "Molicel P28A": {fmt:"18650", Q:2.8, Vnom:3.6, Vmax:4.2, Vmin:2.5, R25:0.020, Imax:35.0, Ichg_max:6.0, m:0.046, D:18.6, H:65.2, Tchg:[0,60], Tdis:[-40,60], usd:4.5, asm:["usd"]},
  "Molicel P42A": {fmt:"21700", Q:4.2, Vnom:3.6, Vmax:4.2, Vmin:2.5, R25:0.016, Imax:45.0, Ichg_max:4.2, m:0.070, D:21.7, H:70.2, Tchg:[0,45], Tdis:[-40,60], usd:5.0, asm:["usd","Ichg_max"]},
  "Samsung 30Q":  {fmt:"18650", Q:3.0, Vnom:3.6, Vmax:4.2, Vmin:2.5, R25:0.026, Imax:15.0, Ichg_max:4.0, m:0.048, D:18.4, H:65.0, Tchg:[0,50], Tdis:[-20,75], usd:5.0, asm:["usd","R25"]},
  "Samsung 40T":  {fmt:"21700", Q:4.0, Vnom:3.6, Vmax:4.2, Vmin:2.5, R25:0.012, Imax:35.0, Ichg_max:6.0, m:0.070, D:21.22, H:70.3, Tchg:[0,45], Tdis:[-20,60], usd:6.0, asm:["usd"]},
  "A123 ANR26650M1B": {fmt:"26650", chem:"LFP", Q:2.5, Vnom:3.3, Vmax:3.6, Vmin:2.0, R25:0.010, Imax:50.0, Ichg_max:10.0, m:0.076, D:26.0, H:65.0, Tchg:[0,55], Tdis:[-30,55], usd:5.0, asm:["usd","R25","Tchg","ocv"],
    ocv:[[0.0,2.80],[0.05,3.10],[0.10,3.20],[0.20,3.25],[0.40,3.28],[0.50,3.29],[0.60,3.30],[0.80,3.32],[0.90,3.34],[1.0,3.45]]},
};
const CELLS_DS = JSON.parse(JSON.stringify(CELLS));   // the library as the data sheets give it (the "before" of a calibration)


// What each datasheet's upper discharge temperature refers to (audit, Dec 2026). The engine's hottest-cell
// screening ceiling is a PROJECT choice (T_CELL_CEILING_C, tag DES); it is min(60 C, the datasheet figure), so
// for the P28A the 60 C ceiling is not a datasheet cell limit: the P28A table labels 60 C as ambient.
const TDIS_BASIS = {
  "Molicel P28A": "ambient (data sheet table 'Ambient Temperature': discharge -40 to 60 C)",
  "Molicel P42A": "not confirmed (operating range; whether ambient or cell surface was not verified)",
  "Samsung 30Q":  "cell surface (spec 3.11 'Operating temperature (surface temperature)': discharge -20 to 75 C)",
  "Samsung 40T":  "cell surface (spec copy found lists discharge -20 to 80 C surface, re-discharge release < 60 C; the library keeps 60 C)",
  "A123 ANR26650M1B": "not stated on the data sheet (operating range -30 to 55 C)",
};
const T_CELL_CEILING_C = 60.0;   // DES: project hottest-cell screening ceiling, not a manufacturer cell limit

// Cycle-life: one real measured (cycles, retention) anchor per cell, from a named datasheet or
// independent bench review -- see bess_platform.py CYCLE_LIFE_ANCHOR for the full source strings.
const CYCLE_LIFE_ANCHOR = {
  "Molicel P28A": {n: 500, retention: 0.80},
  "Molicel P42A": {n: 500, retention: 0.80},
  "Samsung 30Q":  {n: 300, retention: 0.70},
  "Samsung 40T":  {n: 250, retention: 0.60},
  "A123 ANR26650M1B": {n: 1000, retention: 0.80},
};
// Square-root-of-cycles fade law (SEI-growth approximation, see design doc 5.11); single-anchor
// extrapolation, not a fitted curve -- an ASM planning number, not a warrantied spec.
function cyclesToRetention(cellName, target = 0.80, shapeP = 0.5) {
  const a = CYCLE_LIFE_ANCHOR[cellName];
  const frac = (1.0 - a.retention) / Math.pow(a.n, shapeP);
  if (frac <= 0) return Infinity;
  return Math.pow((1.0 - target) / frac, 1.0 / shapeP);
}

const PARAMS = {
  cp_cell:[950.0,"ASM"], R_T_slope:[0.015,"ASM"], R_floor:[0.008,"ASM"], soc_gain:[0.6,"ASM"], soc_width:[0.08,"ASM"],
  R_p:[0.008,"ASM"], tau_p:[30.0,"ASM"], R_ic_Ni:[0.0030,"ASM"], R_ic_CuNi:[0.0008,"ASM"], sink_offset_liquid:[5.0,"ASM"],
  R_shunt:[0.0005,"ASM"], R_fet:[0.0010,"ASM"], cell_sigma:[0.08,"ASM"], branch_sigma:[0.15,"ASM"], maldist:[null,"ASM"],
  eol_cap:[0.80,"ASM"], eol_res:[1.50,"ASM"], pitch_gap:[1.5,"ASM"], pcm_rho:[0.77,"ASM"], foam_porosity:[0.90,"ASM"],
  cool_scale:[1.0,"ASM"], usd_inr:[95.0,"ASM"],
};
const CALIB_CELL = "Molicel P28A";
const P = {}; for (const k in PARAMS) P[k] = PARAMS[k][0];
let CALIB = {};
let CALIB_SOURCE = null;   // label of the calibration in force (null = data-sheet and ASM values only)
const OCV0 = [[0.0,3.00],[0.05,3.25],[0.10,3.38],[0.20,3.50],[0.40,3.64],[0.50,3.70],[0.60,3.78],[0.80,3.97],[0.90,4.07],[1.0,4.20]];
let OCV = OCV0.slice();

// Twin of load_calibration() in bess_platform.py: always starts from the data-sheet values; Q_cell and R25 are
// written into the bench cell's library entry, so code that scales a cell's resistance scales the calibrated value.
function loadCalibration(obj, source) {
  CALIB = {};
  for (const k in PARAMS) P[k] = PARAMS[k][0];
  OCV = OCV0.slice();
  CELLS[CALIB_CELL].Q = CELLS_DS[CALIB_CELL].Q; CELLS[CALIB_CELL].R25 = CELLS_DS[CALIB_CELL].R25;
  for (const k in (obj || {})) {
    if (k in P || k === "Q_cell" || k === "R25" || k === "OCV") {
      CALIB[k] = obj[k];
      if (k in P) P[k] = obj[k];
    }
  }
  if ("Q_cell" in CALIB) CELLS[CALIB_CELL].Q = CALIB.Q_cell;
  if ("R25" in CALIB) CELLS[CALIB_CELL].R25 = CALIB.R25;
  if (CALIB.OCV) OCV = CALIB.OCV.map(x => [x[0], x[1]]);
  CALIB_SOURCE = Object.keys(CALIB).length ? (source || "inline") : null;
  MC_CACHE.clear();
}

const T_DERATE_BELOW = 5.0, MARGIN_K = 3.0, T_DESIGN_HOT = 40.0, BQ_OCD_MAX_V = 0.100, BQ_SCALE_ERR = 0.10;
// Round 6: conservative literature thermal-runaway onset bound -- see bess_platform.py
// THERMAL_RUNAWAY_ONSET_C for the full citation and caveat.
const THERMAL_RUNAWAY_ONSET_C = 131.0;
function thermalRunawayMargin(Tpeak) { return THERMAL_RUNAWAY_ONSET_C - Tpeak; }

function ocv(s, table) {
  const T = table || OCV;   // a cell's own OCV curve (e.g. LFP); otherwise the generic NMC table
  s = Math.min(Math.max(s, 0.0), 1.0);
  for (let i = 0; i < T.length - 1; i++) {
    const [s0, v0] = T[i], [s1, v1] = T[i + 1];
    if (s <= s1) return v0 + (v1 - v0) * (s - s0) / (s1 - s0);
  }
  return T[T.length - 1][1];
}

const COOL = {
  air:     {G_ca:0.29},
  pcm:     {G_cp:3.1, G_pa:0.30, m:0.150, Ts:34.0, Tl:36.0, L:240e3, block:true},
  liquid:  {G_ca:10.0, sink:true},
  hbtms:   {G_cp:60.0, G_pa:12.0, m:0.100, Ts:34.0, Tl:36.0, L:240e3, sink:true, foam:true},
  hbtms47: {G_cp:60.0, G_pa:12.0, m:0.100, Ts:45.0, Tl:47.0, L:170e3, sink:true, foam:true},
  single_air: {G_ca:0.06 * 16},
};
const COOL_LABEL = {air:"natural air", pcm:"PCM block (35 C)", liquid:"liquid cold plates", hbtms:"liquid + foam + PCM (35 C)", hbtms47:"liquid + foam + PCM (47 C)"};
const CP_PCM = 2000.0;
const DEFAULT_MISSION = {burst:140.0, base:60.0, burst_s:20.0, period_s:300.0};
const DEFAULT_REQ = {R5_s:480, R5_Wh:100.0, R6_kg:1.5, R7_inr:19000.0, R8_h:1.5, R12_L:1.0};
const REFERENCE = {
  "Baseline":    {cell:"Molicel P28A", NS:4, NP:4, busbar:"Ni",   cooling:"air",     bal:"passive"},
  "Option 1":    {cell:"Molicel P28A", NS:4, NP:4, busbar:"Ni",   cooling:"pcm",     bal:"passive"},
  "Option 2":    {cell:"Molicel P28A", NS:4, NP:4, busbar:"CuNi", cooling:"hbtms",   bal:"active"},
  "Option 2b":   {cell:"Molicel P28A", NS:4, NP:4, busbar:"CuNi", cooling:"hbtms47", bal:"active"},
  "Ablation 2a": {cell:"Molicel P28A", NS:4, NP:4, busbar:"CuNi", cooling:"liquid",  bal:"active"},
  "R-A 4S5P":    {cell:"Molicel P28A", NS:4, NP:5, busbar:"CuNi", cooling:"liquid",  bal:"active"},
  "R-B 4S5P low-loss": {cell:"Molicel P28A", NS:4, NP:5, busbar:"CuNi", cooling:"liquid", bal:"passive", bms:"lowloss"},
};
const BMS_OPT = {standard:{R_shunt:null, R_fet:null, g:0, usd:0.0}, lowloss:{R_shunt:0.00025, R_fet:0.0005, g:10, usd:8.0}};

function mulberry32(a) {
  return function () {
    a |= 0; a = a + 0x6D2B79F5 | 0;
    let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
function gaussFactory(rnd) {
  return function () { const u1 = rnd() || 1e-12, u2 = rnd(); return Math.sqrt(-2.0 * Math.log(u1)) * Math.cos(2.0 * Math.PI * u2); };
}
const MC_CACHE = new Map();
let MC_N = 20000;
function currentShareMC(R25, R_ic, NP, n, seed = 1) {
  n = n || MC_N;
  if (NP < 2) return {mean:1.0, p95:1.0, p99:1.0, n};
  const key = [R25, R_ic, NP, P.cell_sigma, P.branch_sigma, n, seed].join("|");
  if (MC_CACHE.has(key)) return MC_CACHE.get(key);
  const g = gaussFactory(mulberry32(seed));
  const worst = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    let sum = 0, mx = 0;
    for (let j = 0; j < NP; j++) {
      const r = R25 * (1 + P.cell_sigma * g()) + R_ic * (1 + P.branch_sigma * g());
      const c = 1.0 / r; sum += c; if (c > mx) mx = c;
    }
    worst[i] = mx / (sum / NP);
  }
  worst.sort();
  let s = 0; for (let i = 0; i < n; i++) s += worst[i];
  const out = {mean: s / n, p95: worst[Math.floor(0.95 * n)], p99: worst[Math.floor(0.99 * n)], n};
  MC_CACHE.set(key, out);
  return out;
}

function build(cfg, mission) {
  const c = Object.assign({}, CELLS[cfg.cell]);   // a calibration is already in the library entry (loadCalibration)
  const NS = cfg.NS | 0, NP = cfg.NP | 0, N = NS * NP, s = N / 16.0;
  const cool = Object.assign({}, COOL[cfg.cooling]);
  for (const k of ["G_ca", "G_cp", "G_pa", "m"]) if (k in cool) cool[k] *= s;
  for (const k of ["G_ca", "G_cp", "G_pa"]) if (k in cool) cool[k] *= P.cool_scale;
  const ric = P["R_ic_" + cfg.busbar];
  const mc = currentShareMC(c.R25, ric, NP);
  const f = P.maldist !== null && P.maldist !== undefined ? P.maldist : mc.p95;
  const bo = BMS_OPT[cfg.bms || "standard"];
  const d = {cfg, cell:c, NS, NP, N, cool, ric, mc, f, R_shunt: bo.R_shunt || P.R_shunt, R_fet: bo.R_fet || P.R_fet,
             mission: Object.assign({}, mission || DEFAULT_MISSION), T_MAX: Math.min(T_CELL_CEILING_C, c.Tdis[1])};
  d.T_DERATE = d.T_MAX - T_DERATE_BELOW;
  return d;
}

class Thermal {
  constructor(d, Tamb) {
    const c = d.cool; this.c = c;
    this.Cc = d.N * d.cell.m * P.cp_cell;
    this.Tsink = Tamb + (c.sink ? P.sink_offset_liquid : 0.0);
    this.Tc = Tamb;
    this.m = c.m || 0.0;
    if (this.m) {
      const Ts = c.Ts, Tl = c.Tl, L = c.L;
      if (Tamb <= Ts) this.H = this.m * CP_PCM * (Tamb - Ts);
      else if (Tamb < Tl) this.H = this.m * L * (Tamb - Ts) / (Tl - Ts);
      else this.H = this.m * L + this.m * CP_PCM * (Tamb - Tl);
    }
  }
  Tp() {
    const c = this.c, m = this.m;
    if (this.H <= 0) return c.Ts + this.H / (m * CP_PCM);
    if (this.H < m * c.L) return c.Ts + (c.Tl - c.Ts) * this.H / (m * c.L);
    return c.Tl + (this.H - m * c.L) / (m * CP_PCM);
  }
  step(q, dt) {
    const c = this.c;
    const qca = (c.G_ca || 0.0) * (this.Tc - this.Tsink);
    let qcp = 0.0;
    if (this.m) {
      const tp = this.Tp();
      qcp = c.G_cp * (this.Tc - tp);
      this.H += dt * (qcp - c.G_pa * (tp - this.Tsink));
    }
    this.Tc += dt * (q - qcp - qca) / this.Cc;
  }
}
function hot(Tc, Tsink, f) { return Tc + (f * f - 1.0) * Math.max(0.0, Tc - Tsink); }

function sim(d, profile, Tamb = 25.0, opt = {}) {
  const t_limit = opt.t_limit || 7200.0, dt = opt.dt || 0.25, trace = !!opt.trace, eol = !!opt.eol, tempStop = opt.temp_stop !== false; const traceWh = !!opt.trace_wh;
  const th = new Thermal(d, Tamb);
  const c = d.cell, NS = d.NS, NP = d.NP, N = d.N, f = d.f;
  const Q = c.Q * (eol ? P.eol_cap : 1.0), R25 = c.R25 * (eol ? P.eol_res : 1.0);
  const ric = d.ric, T_MAX = d.T_MAX, T_DER = d.T_DERATE;
  const otab = c.ocv;
  let soc = 1.0, vp = 0.0, t = 0.0, Ah = 0, Wh = 0, Qloss = 0, Tint = 0, I2 = 0, Eoc = 0;
  let Tmax = Tamb, Thmax = Tamb, Vmin = 99.0, t55 = null, t60 = null, reason = "profile complete";
  const peakTime = !!opt.peak_time; let tPeak = 0.0;
  const curve = [];
  while (t < t_limit) {
    const I = profile(t);
    if (I === null) break;
    const Ic = I / NP;
    let R = Math.max(R25 * Math.exp(-P.R_T_slope * (th.Tc - 25.0)), P.R_floor);
    R *= 1.0 + P.soc_gain * Math.exp(-soc / P.soc_width);
    const Reff = R + ric;
    const Vc = ocv(soc, otab) - Ic * Reff - vp;
    if (Vc < c.Vmin) { reason = "undervoltage cutoff"; break; }
    if (soc <= 0.0) { reason = "capacity exhausted"; break; }
    const q = N * (Ic * Ic * Reff + vp * vp / P.R_p);
    Eoc += NS * ocv(soc, otab) * I * dt / 3600;
    Wh += NS * Vc * I * dt / 3600; Ah += I * dt / 3600;
    Qloss += q * dt; I2 += I * I * dt; Tint += th.Tc * dt;
    th.step(q, dt);
    vp += dt * (Ic * P.R_p - vp) / P.tau_p;
    soc -= Ic * dt / 3600 / Q;
    Vmin = Math.min(Vmin, NS * Vc);
    t += dt;
    const Th = hot(th.Tc, th.Tsink, f);
    Tmax = Math.max(Tmax, th.Tc); if (Th > Thmax) { Thmax = Th; tPeak = t; }
    if (trace && Math.round(t / dt) % 4 === 0) curve.push(traceWh ? [t, Th, NS * Vc, Wh, I] : [t, Th, NS * Vc]);
    if (t55 === null && Th >= T_DER) t55 = t;
    if (Th >= T_MAX && t60 === null) { t60 = t; if (tempStop) { reason = "hot-cell limit"; break; } }
  }
  const out = {t, reason, Ah, Wh, Eoc_Wh:Eoc, Qloss_kJ:Qloss / 1e3, Tavg_max:Tmax, Thot_max:Thmax, t55, t60, Vmin,
               Tmean: Tint / Math.max(t, 1e-9), Irms: Math.sqrt(I2 / Math.max(t, 1e-9))};
  if (trace) out.curve = curve;
  if (peakTime) out.t_peak = tPeak;
  return out;
}

function missionProfile(m, k = 1.0) { return t => k * ((t % m.period_s) < m.burst_s ? m.burst : m.base); }
const CONST = I => (t => I);

function maxConstCurrent(d, Tamb) {
  const top = d.mission.burst;
  const ok = I => sim(d, CONST(I), Tamb, {dt:0.5}).t60 === null;
  if (ok(top)) return top;
  let lo = 1.0, hi = top;
  for (let i = 0; i < 12; i++) { const mid = (lo + hi) / 2; if (ok(mid)) lo = mid; else hi = mid; }
  return lo;
}
function maxDerate(d, Tamb, margin = 0.0) {
  const ok = k => sim(d, missionProfile(d.mission, k), Tamb, {dt:0.5}).Thot_max <= d.T_MAX - margin;
  let lo = 0.05, hi = 1.0;
  if (ok(hi)) return 1.0;
  for (let i = 0; i < 12; i++) { const mid = (lo + hi) / 2; if (ok(mid)) lo = mid; else hi = mid; }
  return lo;
}
function charge(d, crate = 1.0, Tamb = 25.0) {
  const c = d.cell, Q = d.NP * c.Q, I_mod = crate * Q, f_cc = 0.80, t_cv = 0.5;
  const t_cc = f_cc / crate * 3600;
  const th = new Thermal(d, Tamb), Ic = I_mod / d.NP;
  const q = d.N * Ic * Ic * (c.R25 + d.ric);
  let t = 0.0;
  while (t < t_cc) { th.step(q, 0.5); t += 0.5; }
  return {hours: t_cc / 3600 + t_cv, dT_cc: th.Tc - Tamb, heat_W: q, I_cell: Ic, Thot_end: hot(th.Tc, th.Tsink, d.f)};
}

// ---- thermally coupled CC-CV charge and duty-cycle life (twin of bess_platform.py charge_cccv / duty_cycle_life) ----
const CHG_RULES = {
  "Molicel P28A": {T_fast: 45.0, I_std: 2.8, tag: "DS", src: "P28A data sheet v1.3: max charge 8.4 A at 23-45 C, standard 2.8 A"},
};
const CHG_DIFF = {R_d: 0.0125, tau_d: 300.0, tag: "fitted to DS 2.8 A charge time; tau ASM"};   // slow branch, charging only (see bess_platform.py)
function chgRule(cellName, c) {
  const r = CHG_RULES[cellName];
  if (r) return r;
  return {T_fast: +c.Tchg[1], I_std: 0.5 * c.Q, tag: "ASM", src: "no fast-charge window found: 0.5 C above it (ASM)"};
}
function chargeCCCV(d, crate = 1.0, Tamb = 25.0, o = {}) {
  const soc0 = o.soc0 !== undefined ? o.soc0 : 0.10, iEnd = o.i_end, eol = !!o.eol, dt = o.dt || 1.0, tLimit = o.t_limit || 6 * 3600.0, trace = !!o.trace;
  const c = d.cell, NS = d.NS, NP = d.NP, N = d.N, f = d.f;
  const Q = c.Q * (eol ? P.eol_cap : 1.0), R25 = c.R25 * (eol ? P.eol_res : 1.0);
  const rule = chgRule(d.cfg.cell, c), otab = c.ocv;
  const th = new Thermal(d, Tamb);
  if (o.T0 !== undefined && o.T0 !== null) th.Tc = o.T0;
  const I_set = Math.min(crate * Q, c.Ichg_max), capped = crate * Q > c.Ichg_max + 1e-12;
  const Rd = CHG_DIFF.R_d * (eol ? P.eol_res : 1.0), td = CHG_DIFF.tau_d;
  let vd = 0.0;
  let soc = soc0, vp = 0.0, t = 0.0, cv = false, tCv = null, t80 = null, tSlow = 0.0, tStop = 0.0, Ah = 0.0, Wh = 0.0, Qloss = 0.0;
  let Thmax = hot(th.Tc, th.Tsink, f); const curve = [];
  const I_end = (iEnd === undefined || iEnd === null) ? Q / 20.0 : iEnd;
  while (t < tLimit) {
    let Th = hot(th.Tc, th.Tsink, f), I_lim;
    if (Th >= c.Tchg[1]) I_lim = 0.0;
    else if (Th > rule.T_fast) I_lim = Math.min(I_set, rule.I_std);
    else I_lim = I_set;
    let R = Math.max(R25 * Math.exp(-P.R_T_slope * (th.Tc - 25.0)), P.R_floor);
    R *= 1.0 + P.soc_gain * Math.exp(-soc / P.soc_width);
    const Reff = R + d.ric;
    if (!cv && ocv(soc, otab) + I_lim * Reff + vp + vd >= c.Vmax) { cv = true; tCv = t; }
    const Ic = cv ? Math.min(I_lim, Math.max(0.0, (c.Vmax - ocv(soc, otab) - vp - vd) / Reff)) : I_lim;
    if (cv && Ic <= I_end && I_lim > I_end) break;
    if (soc >= 1.0) break;
    if (I_lim === 0.0) tStop += dt; else if (I_lim < I_set) tSlow += dt;
    const Vc = ocv(soc, otab) + Ic * Reff + vp + vd;
    const q = N * (Ic * Ic * Reff + vp * vp / P.R_p + vd * vd / Rd);
    Ah += Ic * NP * dt / 3600; Wh += NS * Vc * Ic * NP * dt / 3600; Qloss += q * dt;
    th.step(q, dt);
    vp += dt * (Ic * P.R_p - vp) / P.tau_p;
    vd += dt * (Ic * Rd - vd) / td;
    soc += Ic * dt / 3600 / Q;
    t += dt;
    Th = hot(th.Tc, th.Tsink, f); Thmax = Math.max(Thmax, Th);
    if (t80 === null && soc >= 0.80) t80 = t;
    curve.push([t, Th, Ic, soc]);
  }
  return {hours: t / 3600, t80_h: t80 === null ? null : t80 / 3600, t_cv_h: tCv === null ? null : tCv / 3600,
          soc_end: Math.min(soc, 1.0), Thot_max: Thmax, slow_min: tSlow / 60, paused_min: tStop / 60, Ah, Wh_in: Wh,
          loss_Wh: Qloss / 3600, I_cell_set: I_set, capped_by_cell_limit: capped, rule, curve: trace ? curve : null};
}
const KB_EV = 8.617333262e-5, EA_BAND_EV = [0.33, 0.83], EA_NOMINAL_EV = 0.38, T_AGE_REF_C = 25.0;
const LIFE_SOURCES = [
  "Waldmann et al. 2014, J. Power Sources 262, 129: ageing speeds up above about 25 C (no credit below 25 C); apparent Ea 0.38 eV above 25 C for 1C cycling of NMC/LMO 18650 cells (nominal here)",
  "Wang et al. 2011, J. Power Sources 196, 3942: Ea 31.7 kJ/mol = 0.33 eV (graphite-LFP cycling), low end",
  "Cloos et al. 2024, J. Electrochem. Soc. 171, 040538: Ea 0.83 eV +-0.17 (NMC-LMO 18650), high end"];
function accelFactor(Tc, Ea) { return Math.exp(Ea / KB_EV * (1.0 / (T_AGE_REF_C + 273.15) - 1.0 / (Math.max(Tc, T_AGE_REF_C) + 273.15))); }
function dutyCycleLife(cfg, mission, Tamb = 25.0, crate = 1.0, eol = false) {
  const d = build(cfg, mission);
  const run = sim(d, missionProfile(d.mission), Tamb, {trace: true, eol});
  const rc = run.curve.map(r => [r[0], Math.round(r[1] * 100) / 100]);   // Python stores the trace rounded to 0.01 C
  const Qc = d.cell.Q * (eol ? P.eol_cap : 1.0);
  const socEnd = Math.max(0.0, 1.0 - run.Ah / d.NP / Qc);
  const f2 = d.f * d.f, Tsink = Tamb + (d.cool.sink ? P.sink_offset_liquid : 0.0);
  const ThEnd = rc.length ? rc[rc.length - 1][1] : Tamb;
  const T0 = ThEnd > Tsink ? (ThEnd + (f2 - 1.0) * Tsink) / f2 : ThEnd;
  const ch = chargeCCCV(d, crate, Tamb, {soc0: socEnd, T0, eol, trace: true});
  const seg = rc.map(r => r[1]).concat(ch.curve.map(r => r[1]));
  const tt = seg.length, Tmean = seg.reduce((a, T) => a + T, 0) / tt;
  const nDs = cyclesToRetention(cfg.cell, 0.80), band = {};
  for (const Ea of EA_BAND_EV.concat([EA_NOMINAL_EV])) { const af = seg.reduce((a, T) => a + accelFactor(T, Ea), 0) / tt; band[Ea.toFixed(2)] = {af, cycles: nDs / af}; }
  const cyc = EA_BAND_EV.map(e => band[e.toFixed(2)].cycles);
  return {Tamb, crate, mission_s: run.t, mission_reason: run.reason, charge_h: ch.hours, charge_slow_min: ch.slow_min,
          T_mean_hot: Tmean, T_peak_hot: Math.max(...seg), cycles_ds: nDs, band, cycles_lo: Math.min(...cyc), cycles_hi: Math.max(...cyc), cycles_nom: band[EA_NOMINAL_EV.toFixed(2)].cycles,
          mission_curve: rc, charge_curve: ch.curve};
}
function bmsChip(NS) {
  if (NS >= 3 && NS <= 5) return ["BQ76920", 45, 18.0];
  if (NS >= 6 && NS <= 10) return ["BQ76930", 55, 24.0];
  if (NS >= 9 && NS <= 15) return ["BQ76940", 65, 30.0];
  return [null, 45, 18.0];
}
function bom(d) {
  const cfg = d.cfg, N = d.N, NS = d.NS, s = N / 16.0, c = d.cell;
  const liq = ["liquid", "hbtms", "hbtms47"].includes(cfg.cooling);
  let [chip, g_bms, usd_bms] = bmsChip(NS);
  const bo = BMS_OPT[cfg.bms || "standard"]; g_bms += bo.g; usd_bms += bo.usd;
  const items = [[`${N} x ${cfg.cell} cells`, N * c.m * 1000, N * c.usd, false],
                 ["wiring and connector", 90, 12.0, false],
                 [`BMS (${chip || "no BQ769x0 fits"}, ${cfg.bms || "standard"} FETs and shunt)`, g_bms, usd_bms, false]];
  if (!liq) items.push(["cell holders", 60 * s, 4.0 * s, false]);
  items.push(cfg.busbar === "Ni" ? ["busbar, Ni strip", 30 * s, 5.0 * s, false] : ["busbar, Cu-Ni clad", 55 * s, 14.0 * s, false]);
  if (cfg.cooling === "pcm") items.push(["PCM block + container", 200 * s, 10.0 * s, false]);
  if (cfg.cooling === "hbtms" || cfg.cooling === "hbtms47") { items.push(["PCM", 100 * s, 3.0 * s, false]); items.push(["Al foam", 23 * s, 12.0 * s, false]); }
  if (cfg.bal === "active") items.push([`ETA3000 x${NS - 1} + inductors`, 5 * (NS - 1), 13.0 / 3 * (NS - 1), false]);
  if (liq) items.push(["cold plates x2", 120 * s, 24.0 * s, false], ["coolant, tubing, fittings", 100, 10.0, false],
                      ["enclosure and seals", 40 * s, 5.0 * s, false], ["pump (vehicle side)", 60, 15.0, true], ["radiator + reservoir", 250, 20.0, true]);
  let gm = 0, um = 0, gs = 0, us = 0;
  for (const [, g, u, loop] of items) { gs += g; us += u; if (!loop) { gm += g; um += u; } }
  const r0 = x => Math.floor(x + 0.5), fx = P.usd_inr;          // costs are reported in INR
  return {items: items.map(([item, g, usd, l]) => ({item, g: Math.floor(g * 10 + 0.5) / 10, inr: r0(usd * fx), vehicle_side: l})),
          mass_module: r0(gm), inr_module: r0(um * fx), mass_system: r0(gs), inr_system: r0(us * fx), chip};
}
function geometry(d) {
  const c = d.cell, N = d.N, cfg = d.cfg;
  const pitch = c.D + P.pitch_gap;
  const cols = Math.ceil(Math.sqrt(N)), rows = Math.ceil(N / cols);
  const bx = cols * pitch, by = rows * pitch, bh = c.H;
  const liq = ["liquid", "hbtms", "hbtms47"].includes(cfg.cooling);
  const wall = liq ? 2.0 : 1.5;
  let L = bx + 2 * wall, W = by + 2 * wall, H = bh + 2 * 4.0 + 12.0 + (liq ? 2 * 4.0 : 0.0);   // liquid: 4 mm plates under and over the cells
  const pcm = {needed_cm3:0.0, gap_cm3:0.0, overflow_cm3:0.0};
  const m_pcm = (d.cool.m || 0.0) * 1000;
  if (cfg.cooling === "pcm") { const vol = m_pcm / P.pcm_rho * 1.2; L += vol * 1000 / (W * H); pcm.needed_cm3 = m_pcm / P.pcm_rho; }
  if (d.cool.foam) {
    const gap = (bx * by * bh - N * Math.PI * (c.D / 2) ** 2 * bh) / 1000 * P.foam_porosity;
    const need = m_pcm / P.pcm_rho, over = Math.max(0.0, need - gap);
    H += over * 1000 / (bx * by);
    Object.assign(pcm, {needed_cm3: need, gap_cm3: gap, overflow_cm3: over});
  }
  const vol_L = L * W * H / 1e6, E = d.NS * d.NP * c.Q * c.Vnom;
  return {L_mm: L, W_mm: W, H_mm: H, volume_L: vol_L, Wh_per_L: E / vol_L, E_nom_Wh: E, grid: `${cols} x ${rows}`, cols, rows, pitch, pcm};
}
function balancing(d, imbalance = 0.05) {
  const q = imbalance * d.NP * d.cell.Q;
  if (d.cfg.bal === "passive") { const i = 0.075; return {hours: q / i, heat_W: i * 4.1, waste_Wh: q * 3.9}; }
  const i = 1.0; return {hours: q / i, heat_W: i * 3.9 * 0.08, waste_Wh: q * 3.9 * 0.08};
}

function thermalVerdict(run, T_MAX) {
  if (run.t60 !== null) return "FAIL";
  return (T_MAX - run.Thot_max < MARGIN_K) ? "MARGINAL" : "PASS";
}
const f0 = (x, n = 0) => Number(x).toFixed(n);
const inr = x => Math.round(x).toLocaleString("en-IN");
// The 40 C derate is computed only by the full evaluation; the fast rule check (quickEval) leaves it unknown. Unknown is never
// written as a number and never read as a pass.
const DERATE_NOT_COMPUTED = "derated mission k not computed for this rule check";
function deratePhrase(k) { return Number.isFinite(k) ? `derated mission k = ${f0(k, 2)} passes with 3 K margin` : DERATE_NOT_COMPUTED; }
function verdicts(d, r, REQ) {
  const c = d.cell, m = d.mission, m25 = r.mission25, m40 = r.mission40, eol = r.mission25_eol, b = r.bom, g = r.geom, TM = d.T_MAX;
  const v = [];
  v.push(["R3 / C1", `hot cell < ${f0(TM)} C, mission at 25 C`, thermalVerdict(m25, TM), `Thot ${f0(m25.Thot_max,1)} C, ran ${f0(m25.t)} s (${m25.reason})`]);
  v.push(["R4 / C1", `hot cell < ${f0(TM)} C, mission at 40 C`, thermalVerdict(m40, TM),
          `Thot ${f0(m40.Thot_max,1)} C, ran ${f0(m40.t)} s (${m40.reason}); ${deratePhrase(r.derate40_3K)}`]);
  const ok5 = x => x.t >= REQ.R5_s && x.Wh >= REQ.R5_Wh;
  v.push(["R5", `>= ${REQ.R5_s} s and >= ${f0(REQ.R5_Wh)} Wh at 25 C`, ok5(m25) ? "PASS" : "FAIL", `${f0(m25.t)} s, ${f0(m25.Wh)} Wh`]);
  v.push(["R11", "R5 still met at end of life (80 % capacity, 1.5x resistance)", (ok5(eol) && eol.t60 === null) ? "PASS" : "FAIL",
          `${f0(eol.t)} s, ${f0(eol.Wh)} Wh, Thot ${f0(eol.Thot_max,1)} C (${eol.reason})`]);
  const worst = m.burst / d.NP * d.f;
  v.push(["C2", `worst branch current <= ${f0(c.Imax)} A at ${f0(m.burst)} A burst`,
          m.burst / d.NP > c.Imax ? "FAIL" : (worst > c.Imax ? "WARN" : "PASS"),
          `mean ${f0(m.burst / d.NP,1)} A, worst ${f0(worst,1)} A (factor ${f0(d.f,3)}, 95th pct)`]);
  const pf = m.burst ** 2 * (d.R_shunt + d.R_fet);
  v.push(["C4", "BMS FET + shunt dissipation <= 15 W", pf > 15 ? "WARN" : "PASS", `${f0(pf)} W at ${f0(m.burst)} A`]);
  const v_ocd = m.burst * (1 + BQ_SCALE_ERR) * d.R_shunt + 0.0025;
  v.push(["C11", "BQ769x0 OCD threshold (max 100 mV) above burst + 10 % error", v_ocd <= BQ_OCD_MAX_V ? "PASS" : "FAIL",
          `needs ${f0(v_ocd * 1e3)} mV across ${f0(d.R_shunt * 1e3,2)} mOhm shunt`]);
  const cool = COOL[d.cfg.cooling];
  if (cool.m) v.push(["C9", `PCM melt window above ${f0(T_DESIGN_HOT)} C design ambient`, cool.Tl > T_DESIGN_HOT ? "PASS" : "FAIL", `melts ${f0(cool.Ts)}-${f0(cool.Tl)} C`]);
  if (cool.foam) { const p = g.pcm;
    v.push(["C12", "PCM fits in the foam between the cells", p.overflow_cm3 <= 0 ? "PASS" : "WARN",
            `needs ${f0(p.needed_cm3)} cm3 molten, gaps hold ${f0(p.gap_cm3)} cm3; ${f0(p.overflow_cm3)} cm3 overflows into a top layer`]); }
  const ch = r.charge1c, chh = r.charge1c_hot;
  v.push(["C5", `cell inside its charge window (${c.Tchg[0]}-${c.Tchg[1]} C), 1C charge at 40 C`,
          chh.Thot_end > c.Tchg[1] ? "FAIL" : (c.Tchg[1] - chh.Thot_end < MARGIN_K ? "MARGINAL" : "PASS"), `hot cell ${f0(chh.Thot_end,1)} C at end of CC phase`]);
  v.push(["C6", `charge current <= ${f0(c.Ichg_max,1)} A per cell at 1C`, ch.I_cell <= c.Ichg_max ? "PASS" : "FAIL", `${f0(ch.I_cell,1)} A per cell`]);
  v.push(["C8", "a BQ769x0 front end covers NS", b.chip ? "PASS" : "FAIL", `NS = ${d.NS} -> ${b.chip || "none (needs 3-15 cells)"}`]);
  v.push(["R6", `module mass <= ${REQ.R6_kg} kg`, b.mass_module / 1000 <= REQ.R6_kg ? "PASS" : "FAIL", `${b.mass_module} g (+${b.mass_system - b.mass_module} g vehicle-side loop)`]);
  v.push(["R7", `module BOM <= ₹${inr(REQ.R7_inr)}`, b.inr_module <= REQ.R7_inr ? "PASS" : "FAIL", `₹${inr(b.inr_module)} (+₹${inr(b.inr_system - b.inr_module)} loop)`]);
  v.push(["R8", `charge at 1C <= ${REQ.R8_h} h`, ch.hours <= REQ.R8_h ? "PASS" : "FAIL", `${f0(ch.hours,2)} h, CC rise ${f0(ch.dT_cc,1)} K`]);
  v.push(["R12", `module envelope <= ${REQ.R12_L} L`, Math.round(g.volume_L * 1000) / 1000 <= REQ.R12_L ? "PASS" : "FAIL",
          `${f0(g.L_mm,1)} x ${f0(g.W_mm,1)} x ${f0(g.H_mm,1)} mm = ${f0(g.volume_L,2)} L, ${f0(g.Wh_per_L)} Wh/L`]);
  const fails = v.filter(x => x[2] === "FAIL").map(x => x[0]);
  v.push(["C10", "all requirements and hard rules met", fails.length ? "FAIL" : "PASS", fails.length ? "fails: " + fails.join(", ") : "no FAIL"]);
  return v;
}
function trace(d, r) {
  const m25 = r.mission25, m40 = r.mission40, eol = r.mission25_eol, cfg = d.cfg;
  const tag = (...ks) => ks.every(k => k in CALIB) ? "calibrated" : "uncalibrated (ASM)";
  return [
    ["R1", `${d.N} x ${cfg.cell}, ${d.NS}S${d.NP}P`, "datasheet capacity at 25 C", "hand calculation",
     `${f0(d.NS * d.cell.Vnom,1)} V, ${f0(d.NP * d.cell.Q,1)} Ah, ${f0(r.geom.E_nom_Wh)} Wh`, "datasheet; test T1", "Q_cell" in CALIB ? "calibrated" : "datasheet"],
    ["R2 / C2", "busbar, parallel branches", `cell spread ${f0(P.cell_sigma*100)}%, branch spread ${f0(P.branch_sigma*100)}%`, "Monte Carlo + checker C2",
     `factor ${f0(d.f,3)}, worst branch ${f0(d.mission.burst / d.NP * d.f,1)} A`, "pulse-rating check; test T5", tag("cell_sigma", "branch_sigma")],
    ["R3", COOL_LABEL[cfg.cooling], "G values, sink offset, hot-cell factor", "thermal node model", `${f0(m25.Thot_max,1)} C hot cell, ${thermalVerdict(m25, d.T_MAX)}`, "heating test T2", tag("cp_cell")],
    ["R4", "cooling + derating rule", `sink at ambient + ${f0(P.sink_offset_liquid)} K`, "thermal model, derate sweep",
     `${thermalVerdict(m40, d.T_MAX)}; ${Number.isFinite(r.derate40_3K) ? `derate k = ${f0(r.derate40_3K,2)} with 3 K margin` : DERATE_NOT_COMPUTED}`, "warm-ambient test T3; radiator test", tag("sink_offset_liquid")],
    ["R5", "cells, busbar", "R(T, SOC), polarization, OCV table", "electrical model", `${f0(m25.Wh)} Wh in ${f0(m25.t)} s`, "tests T1, T4", tag("R_p", "tau_p", "R25")],
    ["R11", "cells at end of life", "80 % capacity, 1.5x resistance", "electrical + thermal model", `${f0(eol.Wh)} Wh in ${f0(eol.t)} s`, "cycling data or aged-cell test", tag("eol_cap", "eol_res")],
    ["R6", "BOM", "part masses", "roll-up", `${r.bom.mass_module} g`, "weighing the mock-up", "uncalibrated (ASM)"],
    ["R7", "BOM", "retail prices +-30 %", "roll-up", `₹${inr(r.bom.inr_module)}`, "vendor quotes", "uncalibrated (ASM)"],
    ["R8", "CC-CV charger", "CC to 80 %, 0.5 h CV", "charge model", `${f0(r.charge1c.hours,2)} h`, "test T6", "uncalibrated (ASM)"],
    ["R12", "layout, cold plates, enclosure", "1.5 mm pitch gap, 4 mm plates under and over the cells, 2 mm walls", "geometry roll-up",
     `${f0(r.geom.volume_L,2)} L, ${f0(r.geom.Wh_per_L)} Wh/L`, "measuring the mock-up", "uncalibrated (ASM)"],
  ];
}
function label(cfg) {
  return `${cfg.NS}S${cfg.NP}P ${cfg.cell}, ${cfg.busbar === "CuNi" ? "Cu-Ni" : "Ni"} busbar, ${cfg.bal} balancing, ${COOL_LABEL[cfg.cooling]}` + (cfg.bms === "lowloss" ? ", low-loss BMS" : "");
}
function evaluate(cfg, mission, REQ, opts = {}) {
  REQ = REQ || DEFAULT_REQ;
  const d = build(cfg, mission), mp = missionProfile(d.mission);
  const r = {config: cfg, label: label(cfg)};
  r.peak25 = sim(d, CONST(d.mission.burst), 25.0);
  r.mission25 = sim(d, mp, 25.0, {trace:true});
  r.mission40 = sim(d, mp, 40.0, {trace:true});
  r.mission25_eol = sim(d, mp, 25.0, {eol:true, trace: !!opts.traceEol});
  r.imax25 = maxConstCurrent(d, 25.0); r.imax40 = maxConstCurrent(d, 40.0);
  r.derate40 = maxDerate(d, 40.0); r.derate40_3K = maxDerate(d, 40.0, MARGIN_K);
  r.charge1c = charge(d, 1.0); r.charge2c = charge(d, 2.0); r.charge1c_hot = charge(d, 1.0, T_DESIGN_HOT);
  r.bom = bom(d); r.geom = geometry(d); r.bal = balancing(d);
  r.Wh_per_kg = r.geom.E_nom_Wh / (r.bom.mass_module / 1000);
  r.current_factor = d.f; r.mc = d.mc; r.T_MAX = d.T_MAX; r.T_DERATE = d.T_DERATE;
  r.ageing_index = 2 ** ((r.mission25.Tmean - 25) / 10);
  r.ageing_comparable = ["undervoltage cutoff", "capacity exhausted"].includes(r.mission25.reason);
  r.verdicts = verdicts(d, r, REQ);
  r.trace = trace(d, r);
  return r;
}


// ---- uncertainty propagation (same sampling order and seed as bess_platform.py) ----
const UQ_RANGES = {cp_cell:[850.0,1050.0], R_T_slope:[0.010,0.020], soc_gain:[0.3,0.9], R_p:[0.005,0.011], tau_p:[20.0,40.0],
  R_ic_CuNi:[0.0005,0.0012], R_ic_Ni:[0.002,0.004], sink_offset_liquid:[3.0,7.0], cell_sigma:[0.05,0.11], cool_scale:[0.75,1.25], R25_scale:[0.9,1.1]};
// Round 2: literature-conservative sink-offset bound (see bess_platform.py UQ_RANGES_LIT_CONSERVATIVE
// and design doc 5.10). Widens sink_offset_liquid to 3-15 K per the air-cooled-heat-exchanger approach
// temperature in Rules of Thumb for Chemical Engineers (Hall, 5th ed., 2012); everything else unchanged.
const UQ_RANGES_LIT_CONSERVATIVE = Object.assign({}, UQ_RANGES, {sink_offset_liquid: [3.0, 15.0]});
// Bench calibration: a calibrated parameter is drawn from a range around its fitted value (factors and basis:
// UQ_CAL_FACTORS in bess_platform.py); uncalibrated parameters keep their ASM ranges.
const UQ_CAL_FACTORS = {cp_cell:[0.76,1.00], R25_scale:[0.97,1.10], R_p:[0.84,1.68], tau_p:[0.68,1.70], soc_gain:[0.70,1.30],
  R_T_slope:[0.89,1.13], R_ic_Ni:[0.90,1.15], R_ic_CuNi:[0.86,1.17]};
function uqRanges(litConservative) {
  const r = Object.assign({}, litConservative ? UQ_RANGES_LIT_CONSERVATIVE : UQ_RANGES);
  for (const k in UQ_CAL_FACTORS) {
    const [lo, hi] = UQ_CAL_FACTORS[k];
    if (k === "R25_scale") { if ("R25" in CALIB) r[k] = [lo, hi]; }
    else if (k in CALIB) r[k] = [lo * CALIB[k], hi * CALIB[k]];
  }
  return r;
}
function uncertainty(cfg, n = 300, seed = 7, mission, ranges) {
  ranges = ranges || uqRanges();
  const rnd = mulberry32(seed), keep = Object.assign({}, P), keepR = CELLS[cfg.cell].R25, mcn = MC_N; MC_N = 4000;
  const out = [];
  const ok5 = z => z.t >= DEFAULT_REQ.R5_s && z.Wh >= DEFAULT_REQ.R5_Wh;
  try {
    for (let i = 0; i < n; i++) {
      const x = {}; for (const k in ranges) { const [lo, hi] = ranges[k]; x[k] = lo + (hi - lo) * rnd(); }
      for (const k in x) if (k in P) P[k] = x[k];
      CELLS[cfg.cell].R25 = keepR * x.R25_scale;
      const d = build(cfg, mission), mp = missionProfile(d.mission);
      const a = sim(d, mp, 25.0, {dt:0.5}), b = sim(d, mp, 40.0, {dt:0.5}), e = sim(d, mp, 25.0, {dt:0.5, eol:true});
      const oAll = a.t60 === null && b.t60 === null && ok5(a) && ok5(e) && e.t60 === null;
      out.push({R3: a.t60 === null, R4: b.t60 === null, R4m: b.t60 === null && d.T_MAX - b.Thot_max >= MARGIN_K, R5: ok5(a),
                R11: ok5(e) && e.t60 === null, all: oAll, T25: a.Thot_max, T40: b.Thot_max, Wh25: a.Wh, x});
    }
  } finally { Object.assign(P, keep); CELLS[cfg.cell].R25 = keepR; MC_N = mcn; MC_CACHE.clear(); }
  const pr = k => out.filter(o => o[k]).length / n;
  const q = (k, f) => out.map(o => o[k]).sort((a, b) => a - b)[Math.floor(f * (n - 1))];
  const corr = k => { const xs = out.map(o => o.x[k]), ys = out.map(o => o.T40); const mx = xs.reduce((a, b) => a + b) / n, my = ys.reduce((a, b) => a + b) / n;
    let sxy = 0, sxx = 0, syy = 0; for (let i = 0; i < n; i++) { sxy += (xs[i] - mx) * (ys[i] - my); sxx += (xs[i] - mx) ** 2; syy += (ys[i] - my) ** 2; }
    return sxx && syy ? sxy / Math.sqrt(sxx * syy) : 0; };
  const drivers = Object.keys(ranges).map(k => [k, corr(k)]).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0, 5);
  const ciKeys = ["R3", "R4", "R4m", "R5", "R11", "all"];
  const ci = bootstrapCi(out, ciKeys, n, 2000, seed + 100000);
  return {n, p_R3: pr("R3"), p_R4: pr("R4"), p_R4_margin: pr("R4m"), p_R5: pr("R5"), p_R11: pr("R11"),
          p_all: pr("all"),
          p_R3_ci95: ci.R3, p_R4_ci95: ci.R4, p_R4_margin_ci95: ci.R4m, p_R5_ci95: ci.R5, p_R11_ci95: ci.R11, p_all_ci95: ci.all,
          T25_p5_p50_p95: [q("T25", .05), q("T25", .5), q("T25", .95)], T40_p5_p50_p95: [q("T40", .05), q("T40", .5), q("T40", .95)],
          Wh25_p5_p50_p95: [q("Wh25", .05), q("Wh25", .5), q("Wh25", .95)], drivers_T40: drivers, T40_all: out.map(o => o.T40)};
}

// Non-parametric bootstrap 95% CI on the pass-rate for each key, by resampling the n Monte Carlo
// draws with replacement B times -- see bess_platform.py bootstrap_ci() for the full rationale.
function bootstrapCi(out, keys, n, B = 2000, seed = 0, loPct = 0.025, hiPct = 0.975) {
  const rnd = mulberry32(seed);
  const arrs = {}; for (const k of keys) arrs[k] = out.map(o => o[k] ? 1.0 : 0.0);
  const means = {}; for (const k of keys) means[k] = [];
  for (let r = 0; r < B; r++) {
    const idxs = []; for (let i = 0; i < n; i++) idxs.push(Math.min(Math.floor(rnd() * n), n - 1));
    for (const k of keys) {
      const arr = arrs[k]; let s = 0; for (const i of idxs) s += arr[i];
      means[k].push(s / n);
    }
  }
  const result = {};
  for (const k of keys) {
    const s = means[k].slice().sort((a, b) => a - b);
    result[k] = [s[Math.floor(loPct * (B - 1))], s[Math.floor(hiPct * (B - 1))]];
  }
  return result;
}

function normCdf(z) { return 0.5 * (1.0 + erf(z / Math.sqrt(2.0))); }
// Abramowitz & Stegun 7.1.26 approximation (max error ~1.5e-7), since JS has no built-in erf.
function erf(x) {
  const sign = x < 0 ? -1 : 1; x = Math.abs(x);
  const a1=0.254829592, a2=-0.284496736, a3=1.421413741, a4=-1.453152027, a5=1.061405429, p=0.3275911;
  const t = 1.0 / (1.0 + p * x);
  const y = 1.0 - (((((a5 * t + a4) * t) + a3) * t + a2) * t + a1) * t * Math.exp(-x * x);
  return sign * y;
}

// Pairwise Holm-Bonferroni corrected two-proportion z-test -- see bess_platform.py
// compare_designs_holm() for the full rationale.
function compareDesignsHolm(designsU, metric = "p_R4", alpha = 0.05) {
  const names = Object.keys(designsU);
  const ns = names.map(nm => designsU[nm].n);
  if (new Set(ns).size !== 1) throw new Error(`all designs must share the same N, got ${JSON.stringify(ns)}`);
  const n = ns[0];
  const pairs = [];
  for (let i = 0; i < names.length; i++) for (let j = i + 1; j < names.length; j++) pairs.push([names[i], names[j]]);
  const raw = pairs.map(([a, b]) => {
    const pa = designsU[a][metric], pb = designsU[b][metric];
    const pooled = (pa * n + pb * n) / (2 * n);
    let z = 0.0, pval = 1.0;
    if (pooled > 0.0 && pooled < 1.0) {
      const se = Math.sqrt(pooled * (1.0 - pooled) * (2.0 / n));
      z = (pa - pb) / se;
      pval = 2.0 * (1.0 - normCdf(Math.abs(z)));
    }
    return [a, b, pa, pb, z, pval];
  });
  const m = raw.length;
  const order = raw.map((_, i) => i).sort((i, j) => raw[i][5] - raw[j][5]);
  const holm = new Array(m);
  let runningMax = 0.0;
  order.forEach((i, rank) => { runningMax = Math.max(runningMax, (m - rank) * raw[i][5]); holm[i] = Math.min(runningMax, 1.0); });
  return raw.map((r, i) => ({a: r[0], b: r[1], p_a: r[2], p_b: r[3], z: r[4], p_raw: r[5], p_holm: holm[i], significant_holm: holm[i] < alpha}));
}

// ---- automatic design search (same space and rules as bess_platform.py) ----
// ---- AI co-pilot: GP surrogate + active learning of the safe cooling region (see bess_platform.py ai_copilot) ----
const AI_SPACE = {cool_scale: [0.5, 2.0], sink_offset_liquid: [2.0, 15.0]};
const AI_THRESHOLD_C = 60.0 - MARGIN_K;
const GP_LENGTHS = [0.15, 0.25, 0.4, 0.6, 1.0];
function aiT40(cfg, coolScale, sinkOffset, mission) {
  const keep = Object.assign({}, P);
  P.cool_scale = coolScale; P.sink_offset_liquid = sinkOffset;
  try { const d = build(cfg, mission), mp = missionProfile(d.mission); return sim(d, mp, 40.0, {dt: 0.5}).Thot_max; }
  finally { Object.assign(P, keep); }
}
function cholesky(A) {
  const n = A.length, L = Array.from({length: n}, () => new Array(n).fill(0));
  for (let i = 0; i < n; i++) for (let j = 0; j <= i; j++) {
    let s = A[i][j]; for (let k = 0; k < j; k++) s -= L[i][k] * L[j][k];
    if (i === j) { if (s <= 0) return null; L[i][i] = Math.sqrt(s); } else L[i][j] = s / L[j][j];
  }
  return L;
}
function cholSolve(L, b) {
  const n = L.length, y = new Array(n).fill(0), x = new Array(n).fill(0);
  for (let i = 0; i < n; i++) { let s = b[i]; for (let k = 0; k < i; k++) s -= L[i][k] * y[k]; y[i] = s / L[i][i]; }
  for (let i = n - 1; i >= 0; i--) { let s = y[i]; for (let k = i + 1; k < n; k++) s -= L[k][i] * x[k]; x[i] = s / L[i][i]; }
  return x;
}
function gpFit(X, y) {
  const n = X.length; let mu = 0; for (const v of y) mu += v; mu /= n;
  let vr = 0; for (const v of y) vr += (v - mu) ** 2; vr /= n;
  const sf2 = Math.max(vr, 1e-6), sn2 = 1e-4 * sf2 + 1e-8, yc = y.map(v => v - mu);
  let best = null;
  for (const l1 of GP_LENGTHS) for (const l2 of GP_LENGTHS) {
    const K = X.map((xi, i) => X.map((xj, j) => sf2 * Math.exp(-0.5 * (((xi[0] - xj[0]) / l1) ** 2 + ((xi[1] - xj[1]) / l2) ** 2)) + (i === j ? sn2 : 0)));
    const L = cholesky(K); if (!L) continue;
    const a = cholSolve(L, yc);
    let q = 0, ld = 0; for (let i = 0; i < n; i++) { q += yc[i] * a[i]; ld += Math.log(L[i][i]); }
    const lml = -0.5 * q - ld;
    if (best === null || lml > best.lml) best = {lml, l: [l1, l2], L, alpha: a};
  }
  return {X: X.map(x => x.slice()), mu, sf2, sn2, l: best.l, L: best.L, alpha: best.alpha, lml: best.lml};
}
function gpPredict(g, x) {
  const [l1, l2] = g.l, n = g.X.length;
  const k = g.X.map(xi => g.sf2 * Math.exp(-0.5 * (((x[0] - xi[0]) / l1) ** 2 + ((x[1] - xi[1]) / l2) ** 2)));
  let m = g.mu; for (let i = 0; i < n; i++) m += k[i] * g.alpha[i];
  const v = new Array(n).fill(0);
  for (let i = 0; i < n; i++) { let s = k[i]; for (let j = 0; j < i; j++) s -= g.L[i][j] * v[j]; v[i] = s / g.L[i][i]; }
  let vv = 0; for (const t of v) vv += t * t;
  return [m, Math.sqrt(Math.max(g.sf2 - vv, 1e-12))];
}
const aiUnscale = u => [AI_SPACE.cool_scale[0] + u[0] * (AI_SPACE.cool_scale[1] - AI_SPACE.cool_scale[0]),
                        AI_SPACE.sink_offset_liquid[0] + u[1] * (AI_SPACE.sink_offset_liquid[1] - AI_SPACE.sink_offset_liquid[0])];
// step-wise so a page can animate the loop: aiCopilotStart() then aiCopilotStep() n times, then aiCopilotFinish()
function aiCopilotStart(cfg, mission, grid = 31) {
  const U = [[0, 0], [1, 0], [0, 1], [1, 1], [0.5, 0.5]];
  const y = U.map(u => aiT40(cfg, ...aiUnscale(u), mission));
  const cand = []; for (let i = 0; i < grid; i++) for (let j = 0; j < grid; j++) cand.push([i / (grid - 1), j / (grid - 1)]);
  return {cfg, mission, grid, h: AI_THRESHOLD_C, U, y, cand, history: []};
}
function aiCopilotStep(st) {
  const g = gpFit(st.U, st.y), taken = new Set(st.U.map(u => u[0] + "," + u[1]));
  let best = null, bu = null;
  for (const u of st.cand) {
    if (taken.has(u[0] + "," + u[1])) continue;
    const [m, s] = gpPredict(g, u), sc = 1.96 * s - Math.abs(m - st.h);
    if (best === null || sc > best) { best = sc; bu = u; }
  }
  const t = aiT40(st.cfg, ...aiUnscale(bu), st.mission);
  st.history.push({iter: st.history.length + 1, u: bu.slice(), x: aiUnscale(bu), score: best, T40: t});
  st.U.push(bu); st.y.push(t);
  return st;
}
function aiCopilotFinish(st) {
  const g = gpFit(st.U, st.y), h = st.h;
  const map = st.cand.map(u => { const [m, s] = gpPredict(g, u); return [u[0], u[1], m, s]; });
  const u1 = (1.0 - AI_SPACE.cool_scale[0]) / (AI_SPACE.cool_scale[1] - AI_SPACE.cool_scale[0]);
  let lim = null;
  for (let j = 0; j <= 400; j++) { const v = j / 400; if (gpPredict(g, [u1, v])[0] <= h) lim = aiUnscale([u1, v])[1]; else break; }
  const [b0, b1] = AI_SPACE.sink_offset_liquid, spec = [];
  for (const so of [3.0, 5.0, 7.0, 10.0, 15.0]) {
    const v = (so - b0) / (b1 - b0); let need = null;
    for (let i = 0; i <= 400; i++) { const u = i / 400; if (gpPredict(g, [u, v])[0] <= h) { need = aiUnscale([u, v])[0]; break; } }
    spec.push({sink_offset_K: so, min_cool_scale: need});
  }
  return {space: AI_SPACE, threshold_C: h, n_physics_runs: st.U.length, supplier_spec: spec,
          samples: st.U.map((u, i) => ({u: u.slice(), x: aiUnscale(u), T40: st.y[i]})), history: st.history,
          lengths: g.l.slice(), lml: g.lml, grid: st.grid, map, max_sink_offset_at_nominal_cooling: lim, gp: g};
}
function aiCopilot(cfg, nIter = 16, grid = 31, mission) {
  const st = aiCopilotStart(cfg, mission, grid);
  for (let i = 0; i < nIter; i++) aiCopilotStep(st);
  return aiCopilotFinish(st);
}

const SEARCH_CELLS = ["Molicel P28A", "Molicel P42A", "Samsung 30Q", "Samsung 40T"];   // the 4 NMC cells of every published search
const SEARCH_SPACE = {cell: SEARCH_CELLS.slice(), NP: [3, 4, 5, 6], busbar: ["Ni", "CuNi"], cooling: ["air", "pcm", "liquid", "hbtms", "hbtms47"],
                      bal: ["passive", "active"], bms: ["standard", "lowloss"]};
function quickEval(cfg, mission, REQ) {
  REQ = REQ || DEFAULT_REQ;
  const d = build(cfg, mission), mp = missionProfile(d.mission);
  const r = {config: cfg, label: label(cfg)};
  r.mission25 = sim(d, mp, 25.0, {dt:0.5}); r.mission40 = sim(d, mp, 40.0, {dt:0.5}); r.mission25_eol = sim(d, mp, 25.0, {dt:0.5, eol:true});
  r.derate40_3K = NaN; r.charge1c = charge(d, 1.0); r.charge1c_hot = charge(d, 1.0, T_DESIGN_HOT);
  r.bom = bom(d); r.geom = geometry(d); r.verdicts = verdicts(d, r, REQ);
  r.margin40 = r.mission40.t60 === null ? d.T_MAX - r.mission40.Thot_max : 0.0;
  return r;
}
function designSearch(NS = 4, mission) {
  const S = SEARCH_SPACE, rows = [];
  for (const cell of S.cell) for (const NP of S.NP) for (const busbar of S.busbar) for (const cooling of S.cooling) for (const bal of S.bal) for (const bms of S.bms) {
    const cfg = {cell, NS, NP, busbar, cooling, bal, bms}, r = quickEval(cfg, mission);
    rows.push({cfg, fails: r.verdicts.filter(v => v[2] === "FAIL" && v[0] !== "C10").map(v => v[0]), warns: r.verdicts.filter(v => v[2] === "WARN").map(v => v[0]),
               marg: r.verdicts.filter(v => v[2] === "MARGINAL").map(v => v[0]), mass: r.bom.mass_module, inr: r.bom.inr_module, vol: r.geom.volume_L, Wh25: r.mission25.Wh, margin40: r.margin40, eolWh: r.mission25_eol.Wh});
  }
  const ok = rows.filter(x => !x.fails.length), clean = ok.filter(x => !x.warns.length);
  // n_clean (historical name) = no FAIL and no WARN; a MARGINAL thermal verdict is NOT a WARN, so "clean" designs can still be
  // thermally marginal. n_meet_every_target also excludes MARGINAL, i.e. it is the count that meets every selected target.
  const allTargets = clean.filter(x => !x.marg.length);
  const dominated = (a, pool) => pool.some(b => b !== a && b.inr <= a.inr && b.mass <= a.mass && b.margin40 >= a.margin40 &&
                                                (b.inr < a.inr || b.mass < a.mass || b.margin40 > a.margin40));
  const front = clean.filter(x => !dominated(x, clean)).sort((a, b) => a.inr - b.inr);
  const fail_count = {}; for (const x of rows) for (const f of x.fails) fail_count[f] = (fail_count[f] || 0) + 1;
  return {n: rows.length, n_pass: ok.length, n_clean: clean.length, n_no_fail: ok.length, n_no_fail_no_warn: clean.length, n_meet_every_target: allTargets.length, front, fail_count, rows};
}


// ---- selected operating condition: battery age x ambient (the finder's design target) ----
// age "new" = data-sheet cell; "eol" = the engine's end-of-life assumption (eol_cap 80 % capacity, eol_res 1.5x resistance).
// R11 stays defined at 25 C; an aged module at 40 C is an ADDITIONAL combined stress test, not a redefinition of R11.
const AGES = {new: "new cells", eol: "end-of-life cells (80 % capacity, 1.5x resistance)"};
function conditionRun(cfg, mission, amb, age, k = 1.0, opt = {}) {
  const d = build(cfg, mission);
  return sim(d, missionProfile(d.mission, k), amb, Object.assign({dt: 0.25}, opt, {eol: age === "eol"}));
}
// ---- ONE duration / energy / temperature verdict contract (finder, scenario outcome, what-ifs, rule display, export) ----
// Conventions (identical in bess_platform.py verdict_contract):
//   * thresholds are inclusive: t >= R5_s and Wh >= R5_Wh satisfy the floors; a run ending at 479.75 s fails a 480 s floor,
//     a run reaching 480.00 s satisfies the duration check (only that check). Comparisons use a 1e-9 guard, nothing coarser.
//   * reaching the hot-cell ceiling (estimated hottest cell >= T_MAX) at any step fails the mission, whatever else was met;
//     if the ceiling and the energy floor are reached in the same step, the ceiling wins.
//   * headroom = T_MAX - peak; the preferred headroom is met when headroom >= head (inclusive).
//   * an early stop is reported with its actual time and delivered Wh; nothing is extrapolated.
//   * horizon "endurance" = full run to cutoff (historical verdict); horizon "task" = the first R5_s seconds (task window).
const ENGINE_VERSION = "3.2.0";
const HORIZONS = {task: "First R5_s seconds (task window)", endurance: "Full run to cutoff (endurance)"};
const TOL = 1e-9;
function verdictContract(run, REQ, T_MAX, head = MARGIN_K, horizon = "endurance") {
  REQ = REQ || DEFAULT_REQ;
  const durOk = run.t >= REQ.R5_s - TOL, enOk = run.Wh >= REQ.R5_Wh - TOL, ceilOk = run.t60 === null, h = T_MAX - run.Thot_max, headOk = h >= head - TOL;
  const complete = durOk && enOk && ceilOk, meets = complete && headOk;
  const limiting = !ceilOk ? "thermal ceiling" : !durOk ? "duration" : !enOk ? "energy" : !headOk ? "thermal headroom" : null;
  const stop = run.reason === "hot-cell limit" ? "Thermal cutoff" : run.reason === "undervoltage cutoff" ? "Voltage cutoff" :
               run.reason === "capacity exhausted" ? "Capacity exhausted" : horizon === "task" ? "Task window ended" : "Profile ended";
  const need = `${REQ.R5_s} s and ${REQ.R5_Wh} Wh`;
  let code, text;
  if (!ceilOk) { code = "thermal_cutoff"; text = (durOk && enOk) ? `Thermal cutoff after ${need}; the hot cell reached the ceiling, so the mission does not qualify` : `Thermal cutoff before ${need}`; }
  else if (!(durOk && enOk)) { code = "short"; text = `${stop} before ${need}`; }
  else if (!headOk) { code = "marginal"; text = "Meets minimum duration and energy, misses preferred thermal margin"; }
  else { code = "met"; text = horizon === "task" ? `Meets ${need} with the preferred thermal margin in the task window` : `${stop} after meeting the minimum mission`; }
  return {horizon, deadline_s: REQ.R5_s, t: run.t, Wh: run.Wh, peak: run.Thot_max, t_peak: run.t_peak === undefined ? null : run.t_peak, Vmin: run.Vmin,
          headroom: h, reason: run.reason, duration_ok: durOk, energy_ok: enOk, ceiling_ok: ceilOk, headroom_ok: headOk, complete, meets, limiting, code, text};
}
// historical name and shape, kept for old callers and exports: same contract, endurance horizon
function missionOutcome(run, REQ, T_MAX, head = MARGIN_K) {
  const v = verdictContract(run, REQ, T_MAX, head, "endurance");
  return {code: v.code, complete: v.complete, headroom: v.headroom, text: v.text};
}
// one run for a horizon: "task" stops at the deadline (R5_s), "endurance" runs to cutoff (2 h cap)
function horizonRun(cfg, mission, amb, age, k = 1.0, horizon = "endurance", REQ, opt = {}) {
  REQ = REQ || DEFAULT_REQ; const d = build(cfg, mission);
  const o = Object.assign({dt: 0.25, peak_time: true}, opt, {eol: age === "eol"}); if (horizon === "task") o.t_limit = REQ.R5_s;
  return sim(d, missionProfile(d.mission, k), amb, o);
}
function horizonVerdict(cfg, mission, REQ, amb, age, head = MARGIN_K, k = 1.0, horizon = "endurance") {
  REQ = REQ || DEFAULT_REQ; const d = build(cfg, mission);
  return verdictContract(horizonRun(cfg, mission, amb, age, k, horizon, REQ), REQ, d.T_MAX, head, horizon);
}


// ---- two named verdicts and ONE qualification rule ---------------------------------------------------------------------
// (i)  selected mission: the scenario's ambient, battery age, current scale and horizon, judged by verdictContract
//      (duration, energy, thermal ceiling, preferred headroom).
// (ii) fixed design requirements: every rule of the checker at ITS OWN reference condition (R3 at 25 C, R4 at 40 C, R11 at
//      end of life and 25 C; new cells otherwise; original mission current; full run). They do not move with the scenario.
// Qualifies = (i) meets AND (ii) has no FAIL. Meets every target = qualifies AND (ii) has no WARN or MARGINAL.
// The budget rule R7 is part of (ii): module BOM <= budget, inclusive, in whole rupees. The aggregate C10 is never counted.
// The Studio card, the finder, the smallest-change search, the Quick Checker bar, the printed review and the JSON all use this.
const FIXED_SCOPE = "Fixed reference conditions: R3 at 25 °C, R4 at 40 °C, R11 end of life at 25 °C; new cells otherwise; original mission current; full run to cutoff. R7 = module BOM <= budget (inclusive).";
const QUAL_RULE = "Qualifies = the selected mission meets duration, energy, thermal ceiling and preferred headroom AND no fixed design requirement FAILs (R7 budget included, inclusive; aggregate C10 not counted). Meets every target = qualifies AND no fixed WARN or MARGINAL.";
function fixedFromVerdicts(vs) {
  const rows = vs.filter(v => v[0] !== "C10").map(v => ({id: v[0], requirement: v[1], verdict: v[2], detail: v[3]}));
  const by = c => rows.filter(r => r.verdict === c).map(r => r.id);
  const fails = by("FAIL"), warns = by("WARN"), marginal = by("MARGINAL");
  return {scope: FIXED_SCOPE, rows, fails, warns, marginal, no_fail: fails.length === 0,
          every_target: fails.length === 0 && warns.length === 0 && marginal.length === 0, code: fails.length ? "fail" : (warns.length || marginal.length) ? "flags" : "pass"};
}
function fixedRequirements(cfg, mission, REQ) { const r = evaluate(cfg, mission, REQ || DEFAULT_REQ), f = fixedFromVerdicts(r.verdicts); f.derate40_3K = Number.isFinite(r.derate40_3K) ? r.derate40_3K : null; return f; }
function qualification(mv, fx) {
  const mm = !!mv.meets, qualifies = mm && fx.no_fail;
  return {qualifies, every_target: qualifies && fx.every_target, mission_meets: mm, fixed_no_fail: fx.no_fail, fixed_every_target: fx.every_target,
          blocked_by: !mm && !fx.no_fail ? "selected mission and fixed requirement" : !fx.no_fail ? "fixed requirement" : !mm ? "selected mission" : null, rule: QUAL_RULE};
}
function decisionVerdict(s) {
  const q = s.req || DEFAULT_REQ, mv = horizonVerdict(s.cfg, s.mission, q, s.amb, s.age, s.head, s.k, s.horizon), fx = fixedRequirements(s.cfg, s.mission, q);
  return {mission: mv, fixed: fx, qualification: qualification(mv, fx)};
}

// ---- the two what-if actions, for the selected condition (ambient x age) ----
// meets = completes the requested mission (>= R5_s, >= R5_Wh, never at the ceiling) with the requested headroom.
const COOLANT_SUPPORTED_K = [2.0, 15.0];   // coolant offsets above ambient the project's own studies sweep (AI 2-15, UQ 3-7 and 3-15)
function whatIfMeets(run, REQ, T_MAX, head) { return missionOutcome(run, REQ, T_MAX, head).complete && T_MAX - run.Thot_max >= head - 1e-9; }
function whatIfCurrent(cfg, mission, REQ, amb, age, head = MARGIN_K) {
  REQ = REQ || DEFAULT_REQ; const T = build(cfg, mission).T_MAX;
  const ok = k => whatIfMeets(conditionRun(cfg, mission, amb, age, k), REQ, T, head);
  if (ok(1)) return {k: 1, already: true};
  if (!ok(0.05)) return {k: null};
  let lo = 0.05, hi = 1; for (let n = 0; n < 26; n++) { const mid = (lo + hi) / 2; if (ok(mid)) lo = mid; else hi = mid; }
  return {k: lo, boundary: !ok(Math.min(1, lo + 0.002))};
}
function withCoolantOffset(sK, f) { const old = P.sink_offset_liquid; P.sink_offset_liquid = sK; try { return f(); } finally { P.sink_offset_liquid = old; } }
// Searches only inside the supported range. If even the coolest supported coolant (2 K above ambient) misses the target, the result is
// "no supported solution"; the unsupported value that would be needed is reported separately and labelled as an extrapolation.
function whatIfCoolant(cfg, mission, REQ, amb, age, head = MARGIN_K) {
  REQ = REQ || DEFAULT_REQ;
  if (!COOL[cfg.cooling].sink) return {na: true};
  const T = build(cfg, mission).T_MAX, cur = P.sink_offset_liquid, [LO, HI] = COOLANT_SUPPORTED_K;
  const ok = sK => withCoolantOffset(sK, () => whatIfMeets(conditionRun(cfg, mission, amb, age, 1), REQ, T, head));
  if (ok(cur)) return {s: cur, cur, already: true, supported: true};
  const bis = (lo, hi) => { for (let n = 0; n < 30; n++) { const mid = (lo + hi) / 2; if (ok(mid)) lo = mid; else hi = mid; } return lo; };
  if (ok(LO)) return {s: bis(LO, Math.min(cur, HI)), cur, supported: true};
  const XLO = -30; const extrap = ok(XLO) ? bis(XLO, LO) : null;
  return {s: null, cur, supported: false, extrapolated_s: extrap};
}

// ---- target finder ("Find a design that meets my target"), shared by the Studio and target_finder() in Python ----
// Every configuration for the product is screened with quickEval (0.5 s step). Hard requirements are the checker's FAIL
// verdicts except R7 (budget is the user's own number). The selected condition (ambient, age) decides the thermal target:
// a design meets every target only if it has no FAIL, completes the mission (>= R5_s and >= R5_Wh, never reaching the
// ceiling) and keeps the requested headroom. Designs near the headroom boundary, the winner and the closest design are
// re-run at 0.25 s before anything is reported.
function targetFinder(spec, mission, REQ, amb, head, age = "new", horizon = "endurance") {
  const S = SEARCH_SPACE, rows = [], failCount = {}, eol = age === "eol", task = horizon === "task";
  const lim = task ? {t_limit: REQ.R5_s} : {};
  const complete = run => verdictContract(run, REQ, 0, -Infinity, horizon).complete;   // duration, energy and ceiling; headroom is checked separately
  const hardOf = vs => fixedFromVerdicts(vs).fails;   // the fixed-requirement half of the one qualification rule
  for (const cell of SEARCH_CELLS) for (const NP of spec.NP) for (const busbar of S.busbar) for (const cooling of S.cooling) for (const bal of S.bal) for (const bms of S.bms) {
    const cfg = {cell, NS: spec.NS, NP, busbar, cooling, bal, bms}, q = quickEval(cfg, mission, REQ), fails = hardOf(q.verdicts);
    const hard = fails.filter(id => id !== "R7"), row = {cfg, inr: q.bom.inr_module, inrSys: q.bom.inr_system, mass: q.bom.mass_module, fails, hard, over: fails.includes("R7"), head: null, done: false,
      nw: q.verdicts.filter(v => v[2] === "WARN" || v[2] === "MARGINAL").length};
    for (const id of hard) failCount[id] = (failCount[id] || 0) + 1;
    if (!hard.length) {
      const d = build(cfg, mission), run = (amb === 40 && !eol && !task) ? q.mission40 : sim(d, missionProfile(d.mission), amb, Object.assign({dt: 0.5, eol}, lim));
      row.head = d.T_MAX - run.Thot_max; row.done = complete(run); row.t = run.t;
    }
    rows.push(row);
  }
  const verify = row => {
    const r = evaluate(row.cfg, mission, REQ), d = build(row.cfg, mission), run = sim(d, missionProfile(d.mission), amb, Object.assign({dt: 0.25, eol}, lim));
    return {r, d, run, fails: hardOf(r.verdicts), head: d.T_MAX - run.Thot_max, done: complete(run)};
  };
  const apply = (row, v) => { row.fails = v.fails; row.hard = v.fails.filter(id => id !== "R7"); row.over = v.fails.includes("R7"); row.head = v.head; row.done = v.done; row.t = v.run.t; };
  for (const row of rows) if (row.head !== null && Math.abs(row.head - head) <= 0.1 && !row.over) apply(row, verify(row));
  const ok = r => !r.fails.length && r.done && r.head >= head - 1e-9;
  const pack = (row, v) => {
    const cnt = {PASS: 0, MARGINAL: 0, WARN: 0, FAIL: 0}; for (const x of v.r.verdicts) if (x[0] !== "C10") cnt[x[2]]++;
    const oc = verdictContract(v.run, REQ, v.d.T_MAX, head, horizon);
    return {cfg: row.cfg, label: label(row.cfg), inr: v.r.bom.inr_module, inr_system: v.r.bom.inr_system, mass_g: v.r.bom.mass_module, mass_system_g: v.r.bom.mass_system,
      vol: v.r.geom.volume_L, peak: v.run.Thot_max, head: v.head, t: v.run.t, Wh: v.run.Wh, reason: v.run.reason, done: v.done, T_MAX: v.d.T_MAX, cnt,
      warns: v.r.verdicts.filter(x => x[2] === "WARN").map(x => x[0]), marginal: v.r.verdicts.filter(x => x[2] === "MARGINAL").map(x => x[0]),
      fails: v.fails, outcome: oc.code, outcome_text: oc.text};
  };
  const byCost = (a, b) => a.inr - b.inr || b.head - a.head || a.mass - b.mass;
  let winner = null, nearest = null, cheapestHard = null;
  for (const row of rows.filter(ok).sort(byCost)) { const v = verify(row); apply(row, v); if (ok(row)) { winner = pack(row, v); break; } }
  if (!winner) {
    // closest = most headroom at the selected condition among designs with no FAIL; ties within 0.005 C go to fewer flags, then cost.
    // A design that does not complete the mission ranks after every design that does; among those, the longer run is closer.
    const pool = rows.filter(r => !r.fails.length).sort((a, b) => (b.done - a.done) || (!a.done && Math.abs(b.t - a.t) > 0.5 ? b.t - a.t : 0) ||
      (Math.abs(b.head - a.head) > 0.005 ? b.head - a.head : a.nw - b.nw || a.inr - b.inr));
    for (const row of pool.slice(0, 12)) { const v = verify(row); apply(row, v); if (!v.fails.length) { nearest = pack(row, v); break; } }
    if (!nearest) { const fewest = rows.slice().sort((a, b) => a.hard.length - b.hard.length || a.inr - b.inr)[0]; if (fewest) { const v = verify(fewest); nearest = pack(fewest, v); nearest.fewest = true; } }
    const hp = rows.filter(r => !r.hard.length).sort((a, b) => a.inr - b.inr)[0];
    if (hp) { const v = verify(hp); cheapestHard = pack(hp, v); }
  }
  const code = r => r.hard.length ? "x" : r.over ? "o" : ok(r) ? "q" : "s";
  return {age, amb, head, horizon, n: rows.length, nBudget: rows.filter(r => !r.over).length, nHardOk: rows.filter(r => !r.hard.length).length, nBoth: rows.filter(r => !r.fails.length).length,
    nComplete: rows.filter(r => !r.fails.length && r.done).length, nQual: rows.filter(ok).length, winner, nearest, cheapestHard, failCount, nHardFail: rows.filter(r => r.hard.length).length,
    pts: rows.filter(r => r.head !== null).map(r => ({inr: r.inr, inrSys: r.inrSys, mass: r.mass, h: r.head, s: code(r), done: r.done, fails: r.fails, cfg: r.cfg}))};
}

// ---- current range: which mission-current scales meet the battery-model targets? ------------------------------------
// Scans k (fraction of the original burst AND base current) on a fixed grid, then refines every boundary by bisection.
// Low current can fail the energy floor (task window) or nothing; high current fails the ceiling or the headroom. Feasibility
// is NOT assumed monotonic: zero, one or several intervals are reported, each edge with the constraint that binds there.
// Any k other than 1 is a REVISED mission: whether the application can fly on it is the owner's decision (unknown here).
const kr = x => Math.round(x * 1e6) / 1e6;
function currentRange(cfg, mission, REQ, amb, age, head = MARGIN_K, horizon = "task", o = {}) {
  REQ = REQ || DEFAULT_REQ;
  const lo = o.lo === undefined ? 0.30 : o.lo, hi = o.hi === undefined ? 1.00 : o.hi, step = o.step || 0.01, tol = o.tol || 0.0005, dt = o.dt || 0.25;
  const d = build(cfg, mission), T = d.T_MAX, m = d.mission, eol = age === "eol", cache = new Map();
  const ev = k => {
    k = kr(k); if (cache.has(k)) return cache.get(k);
    const opt = {dt, eol, peak_time: true}; if (horizon === "task") opt.t_limit = REQ.R5_s;
    const v = verdictContract(sim(d, missionProfile(m, k), amb, opt), REQ, T, head, horizon);
    const p = {k, burst_A: kr(k * m.burst), base_A: kr(k * m.base), t: v.t, Wh: v.Wh, peak: v.peak, t_peak: v.t_peak, headroom: v.headroom,
               reason: v.reason, ok: v.meets, limiting: v.limiting, code: v.code};
    cache.set(k, p); return p;
  };
  const n = Math.round((hi - lo) / step), pts = [];
  for (let i = 0; i <= n; i++) pts.push(ev(lo + i * step));
  const edge = (a, b) => {   // a.ok !== b.ok, a.k < b.k: bisect to tol, return [last ok k, first not-ok point]
    let x = a.k, y = b.k; while (y - x > tol) { const mid = (x + y) / 2; if (ev(mid).ok === a.ok) x = mid; else y = mid; }
    return a.ok ? {okK: kr(x), bad: ev(y)} : {okK: kr(y), bad: ev(x)};
  };
  const intervals = []; let cur = null;
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i], prev = pts[i - 1];
    if (p.ok && !cur) { if (prev) { const e = edge(prev, p); cur = {lo: e.okK, lo_binding: e.bad.limiting}; } else cur = {lo: p.k, lo_binding: "scan limit"}; }
    if (!p.ok && cur) { const e = edge(prev, p); cur.hi = e.okK; cur.hi_binding = e.bad.limiting; intervals.push(cur); cur = null; }
  }
  if (cur) { cur.hi = pts[pts.length - 1].k; cur.hi_binding = "scan limit"; intervals.push(cur); }
  for (const iv of intervals) { iv.at_lo = ev(iv.lo); iv.at_hi = ev(iv.hi); iv.width = kr(iv.hi - iv.lo); }
  const orig = ev(1.0);
  return {horizon, deadline_s: REQ.R5_s, amb, age, head, T_MAX: T, energy_floor_Wh: REQ.R5_Wh, headroom_ceiling_C: T - head,
          mission: Object.assign({}, m), scan: {lo, hi, step, refine_tol: tol, dt}, points: pts, intervals, n_intervals: intervals.length,
          original: orig, original_ok: orig.ok, binding_at_original: orig.limiting, application_min_current: o.appMin === undefined ? null : o.appMin,
          note: "Any current other than 100 % is a revised mission. The minimum current the application needs is not known to the model unless the owner supplies it."};
}

// ---- cost boundary: module only vs dedicated loop vs host-supplied loop --------------------------------------------
function costScope(cfg, mission) {
  const b = bom(build(cfg, mission)), loop = b.items.filter(x => x.vehicle_side);
  return {module: {inr: b.inr_module, g: b.mass_module}, installed: {inr: b.inr_system, g: b.mass_system},
          loop: {inr: b.inr_system - b.inr_module, g: b.mass_system - b.mass_module, items: loop.map(x => ({item: x.item, inr: x.inr, g: x.g}))},
          has_loop: loop.length > 0,
          host: {inr: b.inr_module, g: b.mass_module, assumed_capability: "coolant held at the modelled offset above ambient (ASM, 5 C nominal)",
                 incremental_cost: "unknown", parasitic_power: "unknown"}};
}

// ---- one deterministic ordering, shared by every list of alternatives -----------------------------------------------
// 1 lower incremental cost in the selected scope, 2 more headroom, 3 lower module mass, 4 label (alphabetical).
function altOrder(a, b) { return (a.extra - b.extra) || (b.head - a.head) || (a.mass - b.mass) || (a.label < b.label ? -1 : a.label > b.label ? 1 : 0); }
const CFG_KEYS = ["cell", "NP", "busbar", "cooling", "bal", "bms"];
const cfgKey = c => CFG_KEYS.map(x => c[x]).join("|") + "|" + c.NS;

// ---- "What is the smallest change that meets my original mission?" --------------------------------------------------
// Anchored at a configuration. Locked inputs keep the anchor value. maxExtra (INR, in scope "module" or "installed") caps
// the incremental cost; null = no cap. A qualifying design has no FAIL (budget R7 included), completes the mission in the
// selected horizon without reaching the ceiling, and keeps the requested headroom. Better cooling than the modelled coolant
// offset is not a component in this space: its cost is unknown, so it can never count as a budget-feasible fix.
function smallestChange(anchor, mission, REQ, amb, age, head = MARGIN_K, o = {}) {
  REQ = REQ || DEFAULT_REQ;
  const locks = o.locks || [], scope = o.scope || "module", maxExtra = o.maxExtra === undefined ? null : o.maxExtra, horizon = o.horizon || "endurance";
  const space = Object.assign({}, SEARCH_SPACE, {cell: SEARCH_CELLS.slice()}, o.space || {});
  const eol = age === "eol", lim = horizon === "task" ? {t_limit: REQ.R5_s} : {};
  const costOf = b => scope === "installed" ? b.inr_system : b.inr_module;
  const A = Object.assign({bms: "standard"}, anchor), aB = bom(build(A, mission)), aCost = costOf(aB);
  const memo = new Map();
  const screen = cfg => {
    const key = cfgKey(cfg); if (memo.has(key)) return memo.get(key);
    const q = quickEval(cfg, mission, REQ), d = build(cfg, mission);
    const fails = q.verdicts.filter(v => v[2] === "FAIL" && v[0] !== "C10").map(v => v[0]);
    const run = sim(d, missionProfile(d.mission), amb, Object.assign({dt: 0.5, eol}, lim)), v = verdictContract(run, REQ, d.T_MAX, head, horizon);
    const x = {cfg, label: label(cfg), inr: q.bom.inr_module, inr_system: q.bom.inr_system, mass: q.bom.mass_module, extra: costOf(q.bom) - aCost,
               fails, nw: q.verdicts.filter(v => v[2] === "WARN").length, head: v.headroom, v, fine: false};
    memo.set(key, x); return x;
  };
  const verify = x => {   // full evaluate + 0.25 s run, the same as the finder's final check
    if (x.fine) return x;
    const r = evaluate(x.cfg, mission, REQ), d = build(x.cfg, mission), run = sim(d, missionProfile(d.mission), amb, Object.assign({dt: 0.25, eol, peak_time: true}, lim));
    x.fails = r.verdicts.filter(v => v[2] === "FAIL" && v[0] !== "C10").map(v => v[0]); x.v = verdictContract(run, REQ, d.T_MAX, head, horizon); x.head = x.v.headroom; x.fine = true; return x;
  };
  const capOk = x => maxExtra === null || x.extra <= maxExtra + TOL;
  const qual = x => !x.fails.length && x.v.meets && capOk(x);
  const changed = c => CFG_KEYS.filter(k => c[k] !== A[k]);
  const pub = x => ({cfg: x.cfg, label: x.label, changed: changed(x.cfg).map(k => ({input: k, from: A[k], to: x.cfg[k]})), inr: x.inr, inr_system: x.inr_system,
                     mass_g: x.mass, extra_inr: x.extra, scope, fails: x.fails, peak: x.v.peak, headroom: x.head, t: x.v.t, Wh: x.v.Wh,
                     outcome: x.v.code, outcome_text: x.v.text, limiting: x.fails.length ? x.fails.join(", ") : x.v.limiting, warnings: x.nw, within_cap: capOk(x),
                     shortfall: shortfall(x)});
  const shortfall = x => {
    if (x.fails.length === 1 && x.fails[0] === "R7") return {what: "module budget (R7)", value: x.inr - REQ.R7_inr, unit: "INR"};
    if (x.fails.length) return {what: "rule FAIL", value: x.fails.join(", ")};
    if (!capOk(x)) return {what: "incremental cost over cap", value: x.extra - maxExtra, unit: "INR"};
    const v = x.v;
    if (!v.ceiling_ok) return {what: "reaches the hot-cell ceiling", value: v.t, unit: "s"};
    if (!v.duration_ok) return {what: "duration", value: REQ.R5_s - v.t, unit: "s"};
    if (!v.energy_ok) return {what: "energy", value: REQ.R5_Wh - v.Wh, unit: "Wh"};
    if (!v.headroom_ok) return {what: "thermal headroom", value: head - v.headroom, unit: "C"};
    return null;
  };
  const anchorX = verify(screen(A));
  // (1) one-component substitutions, ordered by incremental cost
  const singles = [];
  for (const k of CFG_KEYS) {
    if (locks.includes(k)) continue;
    for (const val of space[k]) { if (val === A[k]) continue; const c = Object.assign({}, A, {[k]: val}); singles.push(screen(c)); }
  }
  // re-check the near ones at the fine step so a coarse step never decides
  for (const x of singles) if (!x.fails.length && x.v.complete && Math.abs(x.head - head) <= 0.15) verify(x);
  const singleQual = singles.filter(qual).map(verify).filter(qual).sort(altOrder);
  // (2) least-cost qualifying configuration anywhere in the supported set (locked inputs kept)
  const all = [];
  for (const cell of space.cell) for (const NP of space.NP) for (const busbar of space.busbar) for (const cooling of space.cooling) for (const bal of space.bal) for (const bms of space.bms) {
    const c = {cell, NS: A.NS, NP, busbar, cooling, bal, bms}; if (locks.some(k => c[k] !== A[k])) continue; all.push(screen(c));
  }
  for (const x of all) if (!x.fails.length && x.v.complete && Math.abs(x.head - head) <= 0.15) verify(x);
  let best = null;
  for (const x of all.filter(qual).sort(altOrder)) { verify(x); if (qual(x)) { best = x; break; } }
  // (3) nothing qualifies: the two nearest alternatives (not the anchor), ranked like the finder's closest design
  let nearest = [];
  if (!best) {
    const pool = all.filter(x => cfgKey(x.cfg) !== cfgKey(A) && !x.fails.filter(f => f !== "R7").length)
      .sort((a, b) => (a.fails.length > 0) - (b.fails.length > 0) || (b.v.complete - a.v.complete) || (!a.v.complete && Math.abs(b.v.t - a.v.t) > 0.5 ? b.v.t - a.v.t : 0) ||
                      (Math.abs(b.head - a.head) > 0.005 ? b.head - a.head : 0) || (a.nw - b.nw) || altOrder(a, b));   // like the finder: ties within 0.005 C go to fewer warnings
    nearest = pool.slice(0, 2).map(verify).map(pub);
  }
  const revised = (anchorX.v.meets) ? null : currentRange(A, mission, REQ, amb, age, head, horizon, {step: 0.02});
  const revisedPick = revised && revised.intervals.length ? revised.intervals[revised.intervals.length - 1] : null;
  return {anchor: pub(anchorX), anchor_meets: qual(anchorX), locks, scope, max_extra_inr: maxExtra, horizon, amb, age, head,
          singles_checked: singles.length, singles: singleQual.map(pub), searched: all.length, least_cost: best ? pub(best) : null, nearest,
          revised_mission: revisedPick ? {label: "Revised mission (not a design fix)", k: revisedPick.hi, burst_A: revisedPick.at_hi.burst_A, base_A: revisedPick.at_hi.base_A,
                                          interval: [revisedPick.lo, revisedPick.hi], Wh: revisedPick.at_hi.Wh, peak: revisedPick.at_hi.peak, headroom: revisedPick.at_hi.headroom} : null,
          cooling_upgrade: "Better coolant than modelled is not counted: its cost is unknown, so it is never a budget-feasible fix.",
          tie_break: "incremental cost, then headroom (higher first), then module mass, then label; nearest alternatives: completes first, then headroom (ties within 0.005 C to fewer warnings), then the same order"};
}

// ---- "Which assumption would change this decision?" (coolant temperature rise above ambient) ------------------------
// Everything else is pinned (design, age, current scale, horizon, ambient, limits). Scans the supported 2-15 K range,
// bisects every change of verdict, and reports the verdict either side. Outside the range nothing is claimed.
function assumptionCrossing(cfg, mission, REQ, amb, age, head = MARGIN_K, o = {}) {
  REQ = REQ || DEFAULT_REQ; const horizon = o.horizon || "endurance", k = o.k === undefined ? 1.0 : o.k;
  if (!COOL[cfg.cooling].sink) return {na: true, reason: "This design has no coolant loop; the coolant assumption does not apply."};
  const [LO, HI] = COOLANT_SUPPORTED_K, assumed = P.sink_offset_liquid, d = build(cfg, mission), step = o.step || 0.5;
  const at = s => withCoolantOffset(s, () => verdictContract(horizonRun(cfg, mission, amb, age, k, horizon, REQ), REQ, d.T_MAX, head, horizon));
  const brief = (s, v) => ({offset_K: kr(s), meets: v.meets, code: v.code, peak: v.peak, headroom: v.headroom, t: v.t, Wh: v.Wh, limiting: v.limiting});
  const grid = []; for (let s = LO; s <= HI + 1e-9; s += step) grid.push(brief(s, at(s)));
  const crossings = [];
  for (let i = 1; i < grid.length; i++) if (grid[i].meets !== grid[i - 1].meets) {
    let x = grid[i - 1].offset_K, y = grid[i].offset_K, mx = grid[i - 1].meets;
    for (let n = 0; n < 30; n++) { const mid = (x + y) / 2; if (at(mid).meets === mx) x = mid; else y = mid; }
    const c = (x + y) / 2, e = 0.25;
    crossings.push({offset_K: kr(c), below: brief(Math.max(LO, c - e), at(Math.max(LO, c - e))), above: brief(Math.min(HI, c + e), at(Math.min(HI, c + e)))});
  }
  const atAssumed = brief(assumed, at(assumed)), h = 0.1, dPeak = (at(assumed + h).peak - at(assumed - h).peak) / (2 * h);
  const status = crossings.length ? "crossing in supported range" : grid.every(g => g.meets) ? "meets across the supported range" :
                 grid.every(g => !g.meets) ? "no supported solution" : "inconclusive";
  return {assumption: "coolant temperature rise above ambient", unit: "K", tag: "ASM", assumed_K: assumed, supported_K: [LO, HI], at_assumed: atAssumed,
          crossings, status, dpeak_doffset: dPeak, horizon, k, age, amb, head, cfg: Object.assign({}, cfg),
          applies_to: `${label(cfg)}, ${age === "eol" ? "end-of-life" : "new"} cells, ${kr(k * 100)} % current, ${amb} C ambient, ${horizon === "task" ? "first " + REQ.R5_s + " s" : "full run to cutoff"}`,
          why: crossings.length ? `The verdict changes at a coolant rise of ${kr(crossings[0].offset_K).toFixed(2)} K; the model assumes ${assumed} K. Measuring this one value can change the decision.` :
               status === "no supported solution" ? "No coolant rise inside the supported 2-15 K range meets the target; cooling alone cannot change this verdict within the model's range." :
               "The verdict does not change anywhere in the supported range, so this assumption alone cannot change it."};
}

// ---- reviewer comparison of two designs under the SAME scenario ("Break my design", R-B vs R-C) ---------------------
function designDelta(cfgA, cfgB, mission, REQ, amb, age, head = MARGIN_K, k = 1.0, horizon = "endurance") {
  REQ = REQ || DEFAULT_REQ;
  const one = c => { const r = evaluate(c, mission, REQ), v = horizonVerdict(c, mission, REQ, amb, age, head, k, horizon);
    return {cfg: c, label: label(c), inr: r.bom.inr_module, inr_system: r.bom.inr_system, mass_g: r.bom.mass_module, peak: v.peak, headroom: v.headroom, t: v.t, Wh: v.Wh,
            outcome: v.code, outcome_text: v.text, meets: v.meets, verdicts: Object.fromEntries(r.verdicts.filter(x => x[0] !== "C10").map(x => [x[0], x[2]]))}; };
  const a = one(cfgA), b = one(cfgB);
  return {a, b, changed: CFG_KEYS.filter(x => cfgA[x] !== cfgB[x]), d_inr: b.inr - a.inr, d_inr_system: b.inr_system - a.inr_system, d_mass_g: b.mass_g - a.mass_g,
          d_peak: b.peak - a.peak, d_headroom: b.headroom - a.headroom, status_changes: Object.keys(a.verdicts).filter(x => a.verdicts[x] !== b.verdicts[x]).map(x => ({rule: x, from: a.verdicts[x], to: b.verdicts[x]})),
          verdict_changed: a.outcome !== b.outcome};
}

// ---- versioned scenario payload, shared by Studio, Checker, export and import -------------------------------------------
// v2 fields: product, cfg, mission (actual duty cycle), req (limits), amb, age, horizon, k, head, scope. Canonical text has a
// fixed key order and fixed number formatting, so the same scenario gives the same ID in JavaScript and Python.
const SCENARIO_VERSION = 2;
const SC_PRODUCTS = ["drone", "scooter", "backup"];
const cnum = x => { let s = (Math.round(Number(x) * 1e6) / 1e6).toFixed(6).replace(/0+$/, "").replace(/\.$/, ""); return s === "-0" ? "0" : s; };
function scenarioCanonical(s) {
  const c = s.cfg, m = s.mission, q = s.req;
  const parts = [["v", String(SCENARIO_VERSION)], ["product", JSON.stringify(s.product)],
    ["cfg", "{" + ["cell", "NS", "NP", "busbar", "cooling", "bal", "bms"].map(k => JSON.stringify(k) + ":" + (typeof c[k] === "number" ? cnum(c[k]) : JSON.stringify(c[k]))).join(",") + "}"],
    ["mission", "{" + ["burst", "base", "burst_s", "period_s"].map(k => JSON.stringify(k) + ":" + cnum(m[k])).join(",") + "}"],
    ["req", "{" + ["R5_s", "R5_Wh", "R6_kg", "R7_inr", "R8_h", "R12_L"].map(k => JSON.stringify(k) + ":" + cnum(q[k])).join(",") + "}"],
    ["amb", cnum(s.amb)], ["age", JSON.stringify(s.age)], ["horizon", JSON.stringify(s.horizon)], ["k", cnum(s.k)], ["head", cnum(s.head)], ["scope", JSON.stringify(s.scope)]];
  return "{" + parts.map(([k, v]) => JSON.stringify(k) + ":" + v).join(",") + "}";
}
function scenarioId(s) {   // FNV-1a 32-bit over the canonical text
  const t = scenarioCanonical(s); let h = 0x811c9dc5;
  for (let i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return "S2-" + h.toString(16).padStart(8, "0");
}
const b64e = t => typeof btoa === "function" ? btoa(unescape(encodeURIComponent(t))) : Buffer.from(t, "utf8").toString("base64");
const b64d = t => typeof atob === "function" ? decodeURIComponent(escape(atob(t))) : Buffer.from(t, "base64").toString("utf8");
// Review constraints (locks, incremental cap, installed budget, owner's minimum burst current) are NOT part of the simulation:
// the scenario ID stays the same when only they change. The review ID covers scenario + constraints, so two searches with the
// same simulation but different locks or caps are distinguishable.
const REVIEW_LOCKS = ["cell", "NP", "busbar", "cooling", "bal", "bms"];
function reviewNormalize(r) {
  r = r || {}; const num = x => (x === null || x === undefined || x === "" || !isFinite(+x) || +x < 0) ? null : +x;
  return {locks: REVIEW_LOCKS.filter(k => (r.locks || []).includes(k)), max_extra_inr: num(r.max_extra_inr), search_scope: r.search_scope === "installed" ? "installed" : "module",
          installed_budget_inr: num(r.installed_budget_inr), app_min_burst_A: num(r.app_min_burst_A)};
}
function reviewCanonical(r) {
  r = reviewNormalize(r); const n = x => x === null ? "null" : cnum(x);
  return "{" + [["locks", JSON.stringify(r.locks)], ["max_extra_inr", n(r.max_extra_inr)], ["search_scope", JSON.stringify(r.search_scope)],
                ["installed_budget_inr", n(r.installed_budget_inr)], ["app_min_burst_A", n(r.app_min_burst_A)]].map(([k, v]) => JSON.stringify(k) + ":" + v).join(",") + "}";
}
function fnv(t) { let h = 0x811c9dc5; for (let i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return h.toString(16).padStart(8, "0"); }
function reviewId(s, r) { return "R2-" + fnv(scenarioCanonical(s) + "|" + reviewCanonical(r)); }
function encodeReview(r) { return b64e(reviewCanonical(r)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); }
function decodeReview(t) { try { let u = String(t).replace(/-/g, "+").replace(/_/g, "/"); while (u.length % 4) u += "="; return {ok: true, review: reviewNormalize(JSON.parse(b64d(u)))}; } catch (e) { return {ok: false, review: reviewNormalize({})}; } }
function encodeScenario(s) { return b64e(scenarioCanonical(s)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); }
// Validates a payload (v2 object, base64 text, legacy "#p=" passport object {p,c,m} or a legacy Studio JSON export) and fills
// any missing field from the product defaults. Every filled default is listed in notes, so nothing is silently nominal.
function validateScenario(input, defaults) {
  const notes = []; let o = input, legacy = false;
  try { if (typeof o === "string") { let t = o.replace(/-/g, "+").replace(/_/g, "/"); while (t.length % 4) t += "="; o = JSON.parse(b64d(t)); } }
  catch (e) { return {ok: false, error: "The scenario text could not be decoded.", notes}; }
  if (!o || typeof o !== "object") return {ok: false, error: "No scenario found.", notes};
  if (o.v === undefined && o.c && (o.p || o.m)) { legacy = true; notes.push("Legacy passport link (v1): age, horizon, current, headroom and cost scope were not stored; defaults applied."); o = {product: o.p, cfg: o.c, mission: o.m}; }
  else if (o.v === undefined && (o.design || o.config || o.battery_condition)) {
    legacy = true; notes.push("Legacy Studio export (v1): fields that were not stored take their defaults.");
    o = {product: o.product, cfg: o.config || (o.design && o.design.config) || o.cfg, mission: o.mission, req: o.requirements || o.req, amb: o.ambient_C, age: o.battery_condition === "eol" ? "eol" : o.battery_condition};
  } else if (o.v !== undefined && o.v !== SCENARIO_VERSION) {
    if (o.v > SCENARIO_VERSION) return {ok: false, error: `Scenario version ${o.v} is newer than this page (v${SCENARIO_VERSION}).`, notes};
  }
  const product = SC_PRODUCTS.includes(o.product) ? o.product : (notes.push("Product missing or unknown: drone used."), "drone");
  const D = (defaults && defaults[product]) || {cfg: REFERENCE["R-B 4S5P low-loss"] || {}, mission: DEFAULT_MISSION, req: DEFAULT_REQ};
  const c = o.cfg || {};
  const okCfg = CELLS[c.cell] && Number.isInteger(+c.NS) && +c.NS >= 1 && +c.NS <= 30 && Number.isInteger(+c.NP) && +c.NP >= 1 && +c.NP <= 40 &&
                ["Ni", "CuNi"].includes(c.busbar) && COOL[c.cooling] && ["passive", "active"].includes(c.bal) && (c.bms === undefined || BMS_OPT[c.bms]);
  if (!okCfg) return {ok: false, error: "The design in this scenario is not a supported configuration.", notes};
  const cfg = {cell: c.cell, NS: +c.NS, NP: +c.NP, busbar: c.busbar, cooling: c.cooling, bal: c.bal, bms: c.bms || (notes.push("BMS stage not stored: standard used."), "standard")};
  const fin = (x, lo, hi) => typeof x === "number" ? isFinite(x) && x >= lo && x <= hi : (x !== undefined && x !== null && x !== "" && isFinite(+x) && +x >= lo && +x <= hi);
  const pick = (name, x, def, lo, hi) => { if (fin(x, lo, hi)) return +x; if (x !== undefined) notes.push(`${name} out of range: default used.`); else notes.push(`${name} not stored: default ${def} used.`); return def; };
  const mi = o.mission || {}, dm = D.mission;
  const mission = {burst: pick("Burst current", mi.burst, dm.burst, 0, 2000), base: pick("Base current", mi.base, dm.base, 0, 2000),
                   burst_s: pick("Burst length", mi.burst_s, dm.burst_s, 0, 36000), period_s: pick("Period", mi.period_s, dm.period_s, 1, 36000)};
  const rq = o.req, dr = D.req, req = {};
  if (!rq) { notes.push("Limits not stored: the product's own limits used."); Object.assign(req, dr); }
  else for (const k of ["R5_s", "R5_Wh", "R6_kg", "R7_inr", "R8_h", "R12_L"]) req[k] = pick(k, rq[k], dr[k], 0, 1e8);
  const s = {v: SCENARIO_VERSION, product, cfg, mission, req,
    amb: pick("Ambient", o.amb, 40, -20, 60), age: ["new", "eol"].includes(o.age) ? o.age : (notes.push(`Battery age ${o.age === undefined ? "not stored" : "unknown"}: new used.`), "new"),
    horizon: ["task", "endurance"].includes(o.horizon) ? o.horizon : (notes.push(`Horizon ${o.horizon === undefined ? "not stored" : "unknown"}: full run to cutoff used.`), "endurance"),
    k: pick("Current scale", o.k, 1, 0.05, 1.5), head: pick("Headroom", o.head, MARGIN_K, 0, 20),
    scope: ["module", "installed", "host"].includes(o.scope) ? o.scope : (notes.push(`Cost scope ${o.scope === undefined ? "not stored" : "unknown"}: module used.`), "module")};
  return {ok: true, scenario: s, id: scenarioId(s), legacy, notes, version_in: o.v === undefined ? 1 : o.v};
}

// ---- India climate check + BPAN-ready passport (same as bess_platform.py) ----
const CITY_CLIMATE = [
  ["Raipur",21.25,81.63,"May",41.8,47.9],["Nagpur",21.15,79.09,"May",43.1,47.9],["Jaipur",26.91,75.79,"May",41.1,49.0],
  ["Jodhpur",26.24,73.02,"May",41.2,48.8],["Ahmedabad",23.02,72.57,"May",41.8,48.0],["Bhopal",23.26,77.41,"May",41.1,46.0],
  ["Delhi",28.61,77.21,"May",39.9,47.2],["Lucknow",26.85,80.95,"May",39.9,47.7],["Patna",25.59,85.14,"May",37.5,46.6],
  ["Bhubaneswar",20.30,85.82,"Apr-May",37.7,46.7],["Hyderabad",17.39,78.49,"May",38.8,45.5],["Pune",18.52,73.86,"Apr",37.9,44.4],
  ["Chennai",13.08,80.27,"May",37.1,45.0],["Kolkata",22.57,88.36,"May",35.5,43.9],["Mumbai",19.08,72.88,"May",33.7,42.2],
  ["Bengaluru",12.97,77.59,"Apr",34.1,39.2],["Guwahati",26.14,91.74,"Aug",33.2,40.6]];
const CLIMATE_SOURCE = "India Meteorological Department climate tables (1991-2020 normals; extremes as listed), via each city's Wikipedia climate box, read 28 Nov 2026";
const rnd = (x, n) => { const f = 10 ** n; return Math.round(x * f) / f; };
function climateRow(d, mp, city, lat, lon, month, scen, T) {
  const m = sim(d, mp, T), ch = charge(d, 1.0, T), c = d.cell;
  const level = m.t60 !== null ? "FAIL" : (d.T_MAX - m.Thot_max < MARGIN_K ? "MARGINAL" : "PASS");
  return {city, lat, lon, month, scenario: scen, T_amb: T, Thot: rnd(m.Thot_max, 2), margin_K: rnd(d.T_MAX - m.Thot_max, 2), level,
          t: rnd(m.t, 2), Wh: rnd(m.Wh, 2), k3: rnd(maxDerate(d, T, MARGIN_K), 4), charge_Thot: rnd(ch.Thot_end, 2),
          charge_ok: ch.Thot_end <= c.Tchg[1] && T <= c.Tchg[1]};
}
function climateCheck(cfg, mission, cities) {
  const d = build(cfg, mission), mp = missionProfile(d.mission), rows = [];
  for (const [city, lat, lon, month, tn, tr] of (cities || CITY_CLIMATE)) {
    rows.push(climateRow(d, mp, city, lat, lon, month, "normal", tn));
    rows.push(climateRow(d, mp, city, lat, lon, month, "record", tr));
  }
  return rows;
}
function climateAt(cfg, T, mission) { const d = build(cfg, mission); return climateRow(d, missionProfile(d.mission), "custom", 0, 0, "", "custom", T); }
function climateSummary(rows) {
  const out = {};
  for (const scen of ["normal", "record"]) {
    const r = rows.filter(x => x.scenario === scen);
    out[scen] = {n: r.length, PASS: r.filter(x => x.level === "PASS").length, MARGINAL: r.filter(x => x.level === "MARGINAL").length,
                 FAIL: r.filter(x => x.level === "FAIL").length, worst: r.reduce((a, b) => (b.k3 < a.k3 || (b.k3 === a.k3 && b.Thot > a.Thot)) ? b : a).city,
                 k3_min: Math.min(...r.map(x => x.k3))};
  }
  return out;
}
function designId(cfg) {
  const keys = Object.keys(cfg).filter(k => !k.startsWith("_")).sort();
  const o = {}; for (const k of keys) o[k] = cfg[k];
  const key = JSON.stringify(o);
  let h = 0x811C9DC5;
  for (const b of new TextEncoder().encode(key)) { h ^= b; h = Math.imul(h, 0x01000193) >>> 0; }
  return "BT-" + h.toString(16).toUpperCase().padStart(8, "0");
}
function passport(cfg, mission, r) {
  r = r || evaluate(cfg, mission);
  const d = build(cfg, mission), c = d.cell, g = r.geom, b = r.bom;
  const by = w => rnd(b.items.filter(i => i.item.includes(w) && !i.vehicle_side).reduce((a, i) => a + i.g, 0), 1);
  const lv = r.verdicts.filter(v => v[0] !== "C10").map(v => v[2]), cnt = x => lv.filter(v => v === x).length, id = designId(cfg);
  return {
    design_id: id, engine_version: ENGINE_VERSION,
    calibrated_parameters: Object.keys(CALIB).filter(k => k !== "OCV").sort(),
    status: "design-stage draft: BPAN not issued (assigned by the producer at manufacture)",
    BMI: {producer: "to be assigned by the producer on the BPAN portal"},
    BDS: {chemistry: (c.chem === "LFP" ? "Li-ion LFP" : "Li-ion") + `, ${c.fmt} cylindrical`, cell: cfg.cell, configuration: `${d.NS}S${d.NP}P`,
          nominal_voltage_V: rnd(d.NS * c.Vnom, 1), rated_capacity_Ah: rnd(d.NP * c.Q, 2), nominal_energy_Wh: rnd(g.E_nom_Wh, 1),
          mass_g: b.mass_module, dimensions_mm: [rnd(g.L_mm, 1), rnd(g.W_mm, 1), rnd(g.H_mm, 1)], volume_L: rnd(g.volume_L, 3),
          cooling: COOL_LABEL[cfg.cooling], bms_front_end: b.chip, max_continuous_A_25C: rnd(r.imax25, 1),
          discharge_window_C: c.Tdis.slice(), charge_window_C: c.Tchg.slice()},
    BI: {serial: "per unit at manufacture", design_reference: id},
    BMCS: {cells_g: by("cells"), busbar_g: by("busbar"), cold_plates_g: by("cold plates"), bms_g: by("BMS"),
           note: "cell material split from the supplier's declaration (pending)"},
    BCF: {kgCO2e: null, note: "needs the supplier's LCA; not estimated by this tool"},
    BDD_baseline: {note: "design predictions the vehicle's logged data is compared against",
                   mission_Wh_25C_new: rnd(r.mission25.Wh, 1), mission_Wh_25C_end_of_life: rnd(r.mission25_eol.Wh, 1),
                   hot_cell_peak_25C: rnd(r.mission25.Thot_max, 1), hot_cell_peak_40C: rnd(r.mission40.Thot_max, 1),
                   cycles_to_80pct_planning: Math.round(cyclesToRetention(cfg.cell, 0.80)), SOH_at_issue_pct: 100},
    verification: {PASS: cnt("PASS"), MARGINAL: cnt("MARGINAL"), WARN: cnt("WARN"), FAIL: cnt("FAIL")},
  };
}

// ---- Round 9: cooling bounded by the FEM, AIS-156 readiness and sensing offset (same as bess_platform.py) ----
const FEM_G_RANGE = [8.0, 10.7], FEM_G_TWIN = 12.5, FEM_G_RATIO = [FEM_G_RANGE[0] / FEM_G_TWIN, FEM_G_RANGE[1] / FEM_G_TWIN];
const AFE_TS_INPUTS = {BQ76920: 1, BQ76930: 2, BQ76940: 3}, THERMISTORS_PER_GROUP = 2, AIS156_MIN_SENSORS = 4, SOC_RESERVE = 0.05;
const lvl = (m, d) => m.t60 !== null ? "FAIL" : (d.T_MAX - m.Thot_max < MARGIN_K ? "MARGINAL" : "PASS");
function femBounded(cfg, mission) {
  if (cfg.cooling !== "liquid") return null;
  const keep = P.cool_scale, out = [];
  try {
    for (const [lab, ratio] of [["FEM low", FEM_G_RATIO[0]], ["FEM high", FEM_G_RATIO[1]]]) {
      P.cool_scale = keep * ratio;
      const d = build(cfg, mission), m = sim(d, missionProfile(d.mission), 40.0);
      out.push({case: lab, G_W_per_K: rnd(FEM_G_TWIN * ratio * d.N / 20.0, 2), cool_scale: rnd(P.cool_scale, 4), Thot: rnd(m.Thot_max, 2),
                t: Math.round(m.t), reason: m.reason, level: lvl(m, d), k3: rnd(maxDerate(d, 40.0, MARGIN_K), 4)});
    }
  } finally { P.cool_scale = keep; }
  return out;
}
function ais156Readiness(cfg, mission, r) {
  r = r || evaluate(cfg, mission);
  const d = build(cfg, mission), NS = d.NS, b = r.bom, m40 = r.mission40, eol = r.mission25_eol;
  const chip = b.chip, ts = AFE_TS_INPUTS[chip] || 0, nTh = THERMISTORS_PER_GROUP * NS;
  const off = m40.Thot_max - m40.Tavg_max, fuse = b.items.some(i => i.item.toLowerCase().includes("fuse"));
  const usable = eol.Wh * (1 - SOC_RESERVE), f1 = x => x.toFixed(1), f0 = x => x.toFixed(0);
  const rows = [
    {id: "A1", item: "Microcontroller BMS with OV, UV, OC, short-circuit and over-temperature cut-off", status: chip ? "MET" : "GAP",
     evidence: `${chip || "no BQ769x0 fits"} front end + MCU; rule C11 checks the trip thresholds`},
    {id: "A2", item: `At least ${AIS156_MIN_SENSORS} temperature sensors in the BMS`, status: nTh >= AIS156_MIN_SENSORS ? "MET" : "GAP",
     evidence: `${nTh} thermistors (${THERMISTORS_PER_GROUP} per cell group x ${NS})`},
    {id: "A3", item: "Every thermistor has a BMS input", status: nTh > ts ? "GAP" : "MET",
     evidence: `${chip} has ${ts} thermistor input(s); ${Math.max(0, nTh - ts)} must go to MCU ADC channels (add a mux or a larger MCU)`},
    {id: "A4", item: "Sensor reads the hottest cell (sensing vs thermal interface)", status: off > 1.0 ? "GAP" : "MET",
     evidence: `at 40 °C a sensor on an average cell reads ${f1(off)} K below the hottest cell; trip at ${f1(d.T_MAX - off)} °C on the sensor, or put one sensor where the FEM map shows the hottest cell`},
    {id: "A5", item: "Additional safety fuse in the pack", status: fuse ? "MET" : "GAP",
     evidence: fuse ? "fuse in BOM" : "no fuse in the BOM: add a pack fuse sized above the 140 A burst, and consider cell-level fusing"},
    {id: "A6", item: "Cell-to-cell spacing", status: "MET", evidence: "1.5 mm pitch gap between cells (R12 geometry); confirm against the clause value"},
    {id: "A7", item: "Pack traceability (RFID or BPAN)", status: "MET", evidence: `design reference ${designId(cfg)}; BPAN-ready passport (5.14)`},
    {id: "A8", item: "Cells tested to IS 16893 at a NABL lab", status: "OPEN", evidence: `${cfg.cell}: certificate to be requested from the supplier`},
    {id: "A9", item: "BMS EMC to AIS 004 Part 3", status: "OPEN", evidence: "needs a lab test of the built BMS"},
    {id: "A10", item: "Thermal propagation test and warning at least 5 min before fire", status: "OPEN",
     evidence: "not simulated; the gap to a class-level runaway onset is context only (5.12)"},
    {id: "A11", item: "Energy after SOC-estimate reserve (energy management)", status: usable >= DEFAULT_REQ.R5_Wh ? "MET" : "GAP",
     evidence: `end of life ${f0(eol.Wh)} Wh, ${f0(usable)} Wh after a ${f0(SOC_RESERVE * 100)} % reserve, against ${f0(DEFAULT_REQ.R5_Wh)} Wh`},
  ];
  const count = {MET: 0, GAP: 0, OPEN: 0}; rows.forEach(x => count[x.status]++);
  return {design_id: designId(cfg), rows, count, sensor_offset_K: rnd(off, 2),
          note: "Design-stage readiness only. Type approval needs the AIS-156 tests at an accredited lab."};
}

// Per-cell thermal network: a port of thermal_network_study.network_run (same layout, same seeded draws, same steps).
// Each cell has its own resistance (cell + busbar joint, drawn from cell_sigma / branch_sigma), its own current share in
// its parallel group and its own polarisation; heat goes to the cold plate (G_ca / N each) and to the 4 neighbours (G_cc).
// Returns the cell temperatures every `sample` seconds so a page can colour each cell from it.
function cellNetwork(d, Tamb, opt = {}) {
  const c = d.cell, NS = d.NS, NP = d.NP, N = d.N, dt = opt.dt || 0.25, G_cc = opt.G_cc === undefined ? 0.1 : opt.G_cc;
  const cols = Math.ceil(Math.sqrt(N)), rows = Math.ceil(N / cols);
  const pos = [], group = [];
  for (let k = 0; k < N; k++) { pos.push([Math.floor(k / rows), k % rows]); group.push((k % rows) % NS); }
  const nb = pos.map(([i, j]) => pos.map((q, m) => Math.abs(q[0] - i) + Math.abs(q[1] - j) === 1 ? m : -1).filter(m => m >= 0));
  let Rc, Ri;
  if (opt.spread === false) { Rc = new Array(N).fill(c.R25); Ri = new Array(N).fill(d.ric); }
  else { const g = gaussFactory(mulberry32(opt.seed === undefined ? 7 : opt.seed)); Rc = []; Ri = [];
         for (let k = 0; k < N; k++) Rc.push(c.R25 * (1 + P.cell_sigma * g())); for (let k = 0; k < N; k++) Ri.push(d.ric * (1 + P.branch_sigma * g())); }
  const eol = !!opt.eol, Q = c.Q * (eol ? P.eol_cap : 1.0), Rscale = eol ? P.eol_res : 1.0, Cc = c.m * P.cp_cell;
  const G_plate = d.cool.G_ca / N, Tsink = Tamb + (d.cool.sink ? P.sink_offset_liquid : 0.0), R_bms = d.R_shunt + d.R_fet;
  const prof = missionProfile(d.mission, opt.k || 1.0), groups = []; for (let gi = 0; gi < NS; gi++) groups.push(pos.map((_, k) => k).filter(k => group[k] === gi));
  let T = new Array(N).fill(Tamb), vp = new Array(N).fill(0.0), soc = 1.0, t = 0.0, Wh = 0.0, Tmax = Tamb, TavgMax = Tamb, hot = 0, reason = "profile complete", t60 = null;
  const every = opt.sample || 2, frames = []; let nextS = 0;
  const tLimit = opt.t_limit || 7200.0, tEnd = opt.t_end || Infinity;
  while (t < tLimit && t <= tEnd) {
    const I = prof(t);
    if (I === null) break;
    if (soc <= 0.0) { reason = "capacity exhausted"; break; }
    const fsoc = 1.0 + P.soc_gain * Math.exp(-soc / P.soc_width), o = ocv(soc, c.ocv);
    const Reff = T.map((Tk, k) => Math.max(Rc[k] * Rscale * Math.exp(-P.R_T_slope * (Tk - 25.0)), P.R_floor) * fsoc + Ri[k]);
    const Ik = new Array(N).fill(0.0); let Vmod = 0.0;
    for (const g of groups) { let inv = 0, sv = 0; for (const k of g) { inv += 1.0 / Reff[k]; sv += (o - vp[k]) / Reff[k]; } const V = (sv - I) / inv; for (const k of g) Ik[k] = (o - vp[k] - V) / Reff[k]; Vmod += V; }
    if (Vmod / NS < c.Vmin) { reason = "undervoltage cutoff"; break; }
    Wh += Vmod * I * dt / 3600;
    const qb = opt.bms_heat ? I * I * R_bms / N : 0.0, newT = T.slice(), qPlate = new Array(N);
    for (let k = 0; k < N; k++) {
      qPlate[k] = G_plate * (T[k] - Tsink);
      let q = Ik[k] * Ik[k] * Reff[k] + vp[k] * vp[k] / P.R_p + qb - qPlate[k];
      for (const m of nb[k]) q -= G_cc * (T[k] - T[m]);
      newT[k] = T[k] + dt * q / Cc;
      vp[k] += dt * (Ik[k] * P.R_p - vp[k]) / P.tau_p;
    }
    if (t >= nextS - 1e-9) { frames.push({t, T: T.slice(), q: qPlate, I: Ik.slice()}); nextS += every; }
    T = newT; soc -= I / NP * dt / 3600 / Q; t += dt;
    const tm = Math.max(...T), avg = T.reduce((a, b) => a + b, 0) / N;
    if (tm > Tmax) { Tmax = tm; hot = T.indexOf(tm); }
    if (avg > TavgMax) TavgMax = avg;
    if (tm >= d.T_MAX && t60 === null) { t60 = t; reason = "hot-cell limit"; if (opt.temp_stop !== false) break; }
  }
  return {t: Math.round(t * 100) / 100, reason, Wh: Math.round(Wh * 100) / 100, Thot_max: Math.round(Tmax * 1000) / 1000, Tavg_max: Math.round(TavgMax * 1000) / 1000,
          hot_cell: hot, hot_cell_pos: pos[hot], hot_cell_group: group[hot] + 1, t60, pos, group, cols, rows, frames};
}

const API = {CELLS, PARAMS, P, COOL, COOL_LABEL, REFERENCE, BMS_OPT, DEFAULT_MISSION, DEFAULT_REQ, MARGIN_K,
             get CALIB() { return CALIB; }, get OCV() { return OCV; }, get CALIB_SOURCE() { return CALIB_SOURCE; }, CELLS_DS, uqRanges, UQ_CAL_FACTORS,
             loadCalibration, mulberry32, currentShareMC, cellNetwork, build, sim, missionProfile, maxDerate, maxConstCurrent,
             charge, bom, geometry, inr, balancing, verdicts, trace, evaluate, label, uncertainty, designSearch, quickEval, targetFinder, conditionRun, missionOutcome, whatIfCurrent, whatIfCoolant, withCoolantOffset, COOLANT_SUPPORTED_K, AGES, TDIS_BASIS, T_CELL_CEILING_C, SEARCH_CELLS, UQ_RANGES, UQ_RANGES_LIT_CONSERVATIVE, SEARCH_SPACE, cyclesToRetention, CYCLE_LIFE_ANCHOR, bootstrapCi, compareDesignsHolm, thermalRunawayMargin, THERMAL_RUNAWAY_ONSET_C, AI_SPACE, AI_THRESHOLD_C, aiT40, gpFit, gpPredict, aiCopilot, aiCopilotStart, aiCopilotStep, aiCopilotFinish, CITY_CLIMATE, CLIMATE_SOURCE, climateCheck, climateAt, climateSummary, designId, passport, femBounded, ais156Readiness, FEM_G_RANGE, FEM_G_RATIO,
             ENGINE_VERSION, HORIZONS, verdictContract, horizonRun, horizonVerdict, currentRange, costScope, smallestChange, assumptionCrossing, designDelta,
             altOrder, SCENARIO_VERSION, scenarioCanonical, scenarioId, encodeScenario, validateScenario,
             FIXED_SCOPE, QUAL_RULE, DERATE_NOT_COMPUTED, fixedFromVerdicts, fixedRequirements, qualification, decisionVerdict,
             REVIEW_LOCKS, reviewNormalize, reviewCanonical, reviewId, encodeReview, decodeReview,
             CHG_RULES, CHG_DIFF, chgRule, chargeCCCV, KB_EV, EA_BAND_EV, EA_NOMINAL_EV, T_AGE_REF_C, LIFE_SOURCES, accelFactor, dutyCycleLife};
if (typeof module !== "undefined" && module.exports) module.exports = API; else root.BESS = API;
})(typeof window !== "undefined" ? window : this);
