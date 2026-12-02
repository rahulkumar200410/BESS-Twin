/* BESS-Twin engine v3.0, JavaScript port of bess_platform.py (same equations, same order).
   test_parity.js runs both and compares. Works in the browser (window.BESS) and in node (require). */
(function (root) {
"use strict";
const CELLS = {
  "Molicel P28A": {fmt:"18650", Q:2.8, Vnom:3.6, Vmax:4.2, Vmin:2.5, R25:0.020, Imax:35.0, Ichg_max:6.0, m:0.046, D:18.6, H:65.2, Tchg:[0,60], Tdis:[-40,60], usd:4.5, asm:["usd"]},
  "Molicel P42A": {fmt:"21700", Q:4.2, Vnom:3.6, Vmax:4.2, Vmin:2.5, R25:0.016, Imax:45.0, Ichg_max:4.2, m:0.070, D:21.7, H:70.2, Tchg:[0,45], Tdis:[-40,60], usd:5.0, asm:["usd","Ichg_max"]},
  "Samsung 30Q":  {fmt:"18650", Q:3.0, Vnom:3.6, Vmax:4.2, Vmin:2.5, R25:0.026, Imax:15.0, Ichg_max:4.0, m:0.048, D:18.4, H:65.0, Tchg:[0,50], Tdis:[-20,75], usd:5.0, asm:["usd","R25"]},
  "Samsung 40T":  {fmt:"21700", Q:4.0, Vnom:3.6, Vmax:4.2, Vmin:2.5, R25:0.012, Imax:35.0, Ichg_max:6.0, m:0.070, D:21.22, H:70.3, Tchg:[0,45], Tdis:[-20,60], usd:6.0, asm:["usd"]},
  "A123 ANR26650M1B": {fmt:"26650", chem:"LFP", Q:2.5, Vnom:3.3, Vmax:3.6, Vmin:2.0, R25:0.010, Imax:50.0, Ichg_max:10.0, m:0.076, D:26.0, H:65.0, Tchg:[0,55], Tdis:[-30,55], usd:5.0, asm:["usd","R25","Tchg","ocv"],
    ocv:[[0.0,2.80],[0.05,3.10],[0.10,3.20],[0.20,3.25],[0.40,3.28],[0.50,3.29],[0.60,3.30],[0.80,3.32],[0.90,3.34],[1.0,3.45]]},
};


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
const OCV0 = [[0.0,3.00],[0.05,3.25],[0.10,3.38],[0.20,3.50],[0.40,3.64],[0.50,3.70],[0.60,3.78],[0.80,3.97],[0.90,4.07],[1.0,4.20]];
let OCV = OCV0.slice();

function loadCalibration(obj) {
  CALIB = {};
  for (const k in PARAMS) P[k] = PARAMS[k][0];
  OCV = OCV0.slice();
  for (const k in obj) {
    if (k in P || k === "Q_cell" || k === "R25" || k === "OCV") {
      CALIB[k] = obj[k];
      if (k in P) P[k] = obj[k];
    }
  }
  if (CALIB.OCV) OCV = CALIB.OCV.map(x => [x[0], x[1]]);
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
  const c = Object.assign({}, CELLS[cfg.cell]);
  if (cfg.cell === CALIB_CELL) { if ("Q_cell" in CALIB) c.Q = CALIB.Q_cell; if ("R25" in CALIB) c.R25 = CALIB.R25; }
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
    Tmax = Math.max(Tmax, th.Tc); Thmax = Math.max(Thmax, Th);
    if (trace && Math.round(t / dt) % 4 === 0) curve.push(traceWh ? [t, Th, NS * Vc, Wh, I] : [t, Th, NS * Vc]);
    if (t55 === null && Th >= T_DER) t55 = t;
    if (Th >= T_MAX && t60 === null) { t60 = t; if (tempStop) { reason = "hot-cell limit"; break; } }
  }
  const out = {t, reason, Ah, Wh, Eoc_Wh:Eoc, Qloss_kJ:Qloss / 1e3, Tavg_max:Tmax, Thot_max:Thmax, t55, t60, Vmin,
               Tmean: Tint / Math.max(t, 1e-9), Irms: Math.sqrt(I2 / Math.max(t, 1e-9))};
  if (trace) out.curve = curve;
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
  let L = bx + 2 * wall + (liq ? 2 * 6.0 : 0.0), W = by + 2 * wall, H = bh + 2 * 4.0 + 12.0;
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
function verdicts(d, r, REQ) {
  const c = d.cell, m = d.mission, m25 = r.mission25, m40 = r.mission40, eol = r.mission25_eol, b = r.bom, g = r.geom, TM = d.T_MAX;
  const v = [];
  v.push(["R3 / C1", `hot cell < ${f0(TM)} C, mission at 25 C`, thermalVerdict(m25, TM), `Thot ${f0(m25.Thot_max,1)} C, ran ${f0(m25.t)} s (${m25.reason})`]);
  v.push(["R4 / C1", `hot cell < ${f0(TM)} C, mission at 40 C`, thermalVerdict(m40, TM),
          `Thot ${f0(m40.Thot_max,1)} C, ran ${f0(m40.t)} s (${m40.reason}); derated mission k = ${f0(r.derate40_3K,2)} passes with 3 K margin`]);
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
          `${f0(g.L_mm)} x ${f0(g.W_mm)} x ${f0(g.H_mm)} mm = ${f0(g.volume_L,2)} L, ${f0(g.Wh_per_L)} Wh/L`]);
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
     `${thermalVerdict(m40, d.T_MAX)}; derate k = ${f0(r.derate40_3K,2)} with 3 K margin`, "warm-ambient test T3; radiator test", tag("sink_offset_liquid")],
    ["R5", "cells, busbar", "R(T, SOC), polarization, OCV table", "electrical model", `${f0(m25.Wh)} Wh in ${f0(m25.t)} s`, "tests T1, T4", tag("R_p", "tau_p", "R25")],
    ["R11", "cells at end of life", "80 % capacity, 1.5x resistance", "electrical + thermal model", `${f0(eol.Wh)} Wh in ${f0(eol.t)} s`, "cycling data or aged-cell test", tag("eol_cap", "eol_res")],
    ["R6", "BOM", "part masses", "roll-up", `${r.bom.mass_module} g`, "weighing the mock-up", "uncalibrated (ASM)"],
    ["R7", "BOM", "retail prices +-30 %", "roll-up", `₹${inr(r.bom.inr_module)}`, "vendor quotes", "uncalibrated (ASM)"],
    ["R8", "CC-CV charger", "CC to 80 %, 0.5 h CV", "charge model", `${f0(r.charge1c.hours,2)} h`, "test T6", "uncalibrated (ASM)"],
    ["R12", "layout, cold plates, enclosure", "1.5 mm pitch gap, 6 mm plates, 2 mm walls", "geometry roll-up",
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
function uncertainty(cfg, n = 300, seed = 7, mission, ranges) {
  ranges = ranges || UQ_RANGES;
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
// Mission outcome of one run. A run that stops at the hot-cell ceiling never counts as complete, even if the
// stop happened after 480 s: the mission is judged on the whole requested profile, not on where the simulation stopped.
function missionOutcome(run, REQ, T_MAX, head = MARGIN_K) {
  REQ = REQ || DEFAULT_REQ;
  const reachedT = run.t >= REQ.R5_s - 1e-9, reachedE = run.Wh >= REQ.R5_Wh - 1e-9, h = T_MAX - run.Thot_max;
  const stop = run.reason === "hot-cell limit" ? "Thermal cutoff" : run.reason === "undervoltage cutoff" ? "Voltage cutoff" :
               run.reason === "capacity exhausted" ? "Capacity exhausted" : "Profile ended";
  const need = `${REQ.R5_s} s and ${REQ.R5_Wh} Wh`;
  if (run.t60 !== null) return {code: "thermal_cutoff", complete: false, headroom: h,
    text: (reachedT && reachedE) ? `Thermal cutoff after ${need}; the hot cell reached the ceiling, so the mission does not qualify` : `Thermal cutoff before ${need}`};
  if (!(reachedT && reachedE)) return {code: "short", complete: false, headroom: h, text: `${stop} before ${need}`};
  if (h < head - 1e-9) return {code: "marginal", complete: true, headroom: h, text: "Meets minimum duration and energy, misses preferred thermal margin"};
  return {code: "met", complete: true, headroom: h, text: `${stop} after meeting the minimum mission`};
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
function targetFinder(spec, mission, REQ, amb, head, age = "new") {
  const S = SEARCH_SPACE, rows = [], failCount = {}, eol = age === "eol";
  const complete = run => run.t60 === null && run.t >= REQ.R5_s - 1 && run.Wh >= REQ.R5_Wh - 1e-9;
  const hardOf = vs => vs.filter(v => v[2] === "FAIL" && v[0] !== "C10").map(v => v[0]);
  for (const cell of SEARCH_CELLS) for (const NP of spec.NP) for (const busbar of S.busbar) for (const cooling of S.cooling) for (const bal of S.bal) for (const bms of S.bms) {
    const cfg = {cell, NS: spec.NS, NP, busbar, cooling, bal, bms}, q = quickEval(cfg, mission, REQ), fails = hardOf(q.verdicts);
    const hard = fails.filter(id => id !== "R7"), row = {cfg, inr: q.bom.inr_module, inrSys: q.bom.inr_system, mass: q.bom.mass_module, fails, hard, over: fails.includes("R7"), head: null, done: false,
      nw: q.verdicts.filter(v => v[2] === "WARN" || v[2] === "MARGINAL").length};
    for (const id of hard) failCount[id] = (failCount[id] || 0) + 1;
    if (!hard.length) {
      const d = build(cfg, mission), run = (amb === 40 && !eol) ? q.mission40 : sim(d, missionProfile(d.mission), amb, {dt: 0.5, eol});
      row.head = d.T_MAX - run.Thot_max; row.done = complete(run); row.t = run.t;
    }
    rows.push(row);
  }
  const verify = row => {
    const r = evaluate(row.cfg, mission, REQ), d = build(row.cfg, mission), run = sim(d, missionProfile(d.mission), amb, {dt: 0.25, eol});
    return {r, d, run, fails: hardOf(r.verdicts), head: d.T_MAX - run.Thot_max, done: complete(run)};
  };
  const apply = (row, v) => { row.fails = v.fails; row.hard = v.fails.filter(id => id !== "R7"); row.over = v.fails.includes("R7"); row.head = v.head; row.done = v.done; row.t = v.run.t; };
  for (const row of rows) if (row.head !== null && Math.abs(row.head - head) <= 0.1 && !row.over) apply(row, verify(row));
  const ok = r => !r.fails.length && r.done && r.head >= head - 1e-9;
  const pack = (row, v) => {
    const cnt = {PASS: 0, MARGINAL: 0, WARN: 0, FAIL: 0}; for (const x of v.r.verdicts) if (x[0] !== "C10") cnt[x[2]]++;
    const oc = missionOutcome(v.run, REQ, v.d.T_MAX, head);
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
  return {age, amb, head, n: rows.length, nBudget: rows.filter(r => !r.over).length, nHardOk: rows.filter(r => !r.hard.length).length, nBoth: rows.filter(r => !r.fails.length).length,
    nComplete: rows.filter(r => !r.fails.length && r.done).length, nQual: rows.filter(ok).length, winner, nearest, cheapestHard, failCount, nHardFail: rows.filter(r => r.hard.length).length,
    pts: rows.filter(r => r.head !== null).map(r => ({inr: r.inr, inrSys: r.inrSys, mass: r.mass, h: r.head, s: code(r), done: r.done, fails: r.fails, cfg: r.cfg}))};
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
    design_id: id, engine_version: "3.0",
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

const API = {CELLS, PARAMS, P, COOL, COOL_LABEL, REFERENCE, BMS_OPT, DEFAULT_MISSION, DEFAULT_REQ, MARGIN_K,
             get CALIB() { return CALIB; }, get OCV() { return OCV; },
             loadCalibration, mulberry32, currentShareMC, build, sim, missionProfile, maxDerate, maxConstCurrent,
             charge, bom, geometry, inr, balancing, verdicts, trace, evaluate, label, uncertainty, designSearch, quickEval, targetFinder, conditionRun, missionOutcome, whatIfCurrent, whatIfCoolant, withCoolantOffset, COOLANT_SUPPORTED_K, AGES, TDIS_BASIS, T_CELL_CEILING_C, SEARCH_CELLS, UQ_RANGES, UQ_RANGES_LIT_CONSERVATIVE, SEARCH_SPACE, cyclesToRetention, CYCLE_LIFE_ANCHOR, bootstrapCi, compareDesignsHolm, thermalRunawayMargin, THERMAL_RUNAWAY_ONSET_C, AI_SPACE, AI_THRESHOLD_C, aiT40, gpFit, gpPredict, aiCopilot, aiCopilotStart, aiCopilotStep, aiCopilotFinish, CITY_CLIMATE, CLIMATE_SOURCE, climateCheck, climateAt, climateSummary, designId, passport};
if (typeof module !== "undefined" && module.exports) module.exports = API; else root.BESS = API;
})(typeof window !== "undefined" ? window : this);
