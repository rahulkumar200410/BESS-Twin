#!/usr/bin/env python3
"""
BESS-Twin engine, v3.2
Configurable cell-to-module design checker: coupled electro-thermal model, cell-variation
Monte Carlo, end-of-life scenario, geometry and volume, BOM roll-up, requirement / conflict
checker, traceability table and sensitivity sweeps.

    python3 bess_platform.py                              5 reference designs, writes results.json
                                                          (calib.json in this folder is applied automatically)
    python3 bess_platform.py calib.json                   same, with an explicitly named calibration file
    BESS_CALIB=none python3 bess_platform.py              pre-bench reference: data-sheet and ASM values only
    python3 bess_platform.py --config my_design.json      your own designs (see configs/)
    python3 bess_platform.py --fast                       skip sweeps (a few seconds)

Every value carries a tag: DS = datasheet, ASM = assumption (not yet measured),
calibrated = replaced by a bench measurement through calib.json (see calibrate.py).
Calibration (Dec 2026): calib.json holds the 9 values fitted on one Molicel P28A (cell B-02, bench tests T1-T7,
BESS-Twin_Bench_Test_Report_T1-T7.pdf, Section 10). The coolant offset and cold-plate conductance stay ASM.
The browser dashboard (bess_dashboard.html) runs the same equations; test_parity.js checks it.
"""
import copy, json, math, os, sys, argparse

# ---- cell library -----------------------------------------------------------------------
# Values from manufacturer data sheets (DS) unless the cell's "asm" list says otherwise.
CELLS = {
    # P28A Ichg_max 6.0 A is a conservative team limit; data sheet v1.3 gives 8.4 A max (23-45 C), 2.8 A standard.
    "Molicel P28A": dict(fmt="18650", Q=2.8, Vnom=3.6, Vmax=4.2, Vmin=2.5, R25=0.020, Imax=35.0,
                         Ichg_max=6.0, m=0.046, D=18.6, H=65.2, Tchg=[0, 60], Tdis=[-40, 60], usd=4.5,
                         asm=["usd"],
                         src="Molicel INR-18650-P28A data sheet. DC resistance 20 mOhm at 10 A / 1 s. "
                             "One revision lists 8.4 A max charge; the lower 6 A is used."),
    "Molicel P42A": dict(fmt="21700", Q=4.2, Vnom=3.6, Vmax=4.2, Vmin=2.5, R25=0.016, Imax=45.0,
                         Ichg_max=4.2, m=0.070, D=21.7, H=70.2, Tchg=[0, 45], Tdis=[-40, 60], usd=5.0,
                         asm=["usd", "Ichg_max"],
                         src="Molicel INR-21700-P42A data sheet. DC 16 mOhm at 10 A / 1 s; 70 g max. "
                             "4.2 A is the standard charge current; a higher max was not confirmed."),
    "Samsung 30Q":  dict(fmt="18650", Q=3.0, Vnom=3.6, Vmax=4.2, Vmin=2.5, R25=0.026, Imax=15.0,
                         Ichg_max=4.0, m=0.048, D=18.4, H=65.0, Tchg=[0, 50], Tdis=[-20, 75], usd=5.0,
                         asm=["usd", "R25"],
                         src="Samsung SDI INR18650-30Q spec v1.0. 26 mOhm is the AC 1 kHz maximum; "
                             "no DC value is given, so it is used as an assumption."),
    "Samsung 40T":  dict(fmt="21700", Q=4.0, Vnom=3.6, Vmax=4.2, Vmin=2.5, R25=0.012, Imax=35.0,
                         Ichg_max=6.0, m=0.070, D=21.22, H=70.3, Tchg=[0, 45], Tdis=[-20, 60], usd=6.0,
                         asm=["usd"],
                         src="Samsung SDI INR21700-40T product spec (Dec 2017, piekarz.pl mirror), sec. 3/7: "
                             "4000 mAh standard / 3900 mAh rated, 12 mOhm initial impedance at AC 1 kHz "
                             "(cross-checked against an independent bench review on endless-sphere.com: "
                             "measured DC IR at 4 A was 12+-0.5 mOhm). 35 A continuous without a temperature "
                             "cut, 45 A with an 80 C cut -- the unrestricted 35 A figure is used here, matching "
                             "the convention for the other two cells. Cost is estimated from comparable Samsung "
                             "21700 high-drain cells listed on robu.in in late 2026 (50S ~Rs599, 50E ~Rs499); "
                             "no direct 40T listing price was found, so this is an assumption, not a quote."),
    "A123 ANR26650M1B": dict(fmt="26650", chem="LFP", Q=2.5, Vnom=3.3, Vmax=3.6, Vmin=2.0, R25=0.010, Imax=50.0,
                         Ichg_max=10.0, m=0.076, D=26.0, H=65.0, Tchg=[0, 55], Tdis=[-30, 55], usd=5.0,
                         asm=["usd", "R25", "Tchg", "ocv"],
                         ocv=[(0.0, 2.80), (0.05, 3.10), (0.10, 3.20), (0.20, 3.25), (0.40, 3.28),
                              (0.50, 3.29), (0.60, 3.30), (0.80, 3.32), (0.90, 3.34), (1.0, 3.45)],
                         src="A123 Systems ANR26650M1-B data sheet (MD100113-01): 26 x 65 mm, 76 g, 2.5 Ah nominal "
                             "(2.4 Ah min), 3.3 V nominal, 6 mOhm AC 1 kHz, 50 A max continuous, 120 A 10 s pulse, "
                             "fast charge 10 A to 3.6 V, operating -30 to 55 C, > 1,000 cycles at 20 A, 100 % DOD. "
                             "Assumptions (ASM): 10 mOhm DC resistance (the predecessor M1A lists 10 mOhm at 10 A / 1 s; "
                             "M1B gives only the AC value), 2.0 V cut-off, 0 C lower charge limit, a generic LFP OCV curve "
                             "and the price. LFP chemistry: the flat OCV and 55 C limit are handled per cell."),
}


# What each datasheet's upper discharge temperature refers to (audit, Dec 2026). The engine's hottest-cell
# screening ceiling is a PROJECT choice (T_CELL_CEILING_C, tag DES); T_MAX = min(60 C, the datasheet figure), so
# for the P28A the 60 C ceiling is not a datasheet cell limit: the P28A table labels 60 C as ambient temperature.
TDIS_BASIS = {
    "Molicel P28A": "ambient (data sheet table 'Ambient Temperature': discharge -40 to 60 C)",
    "Molicel P42A": "not confirmed (operating range; whether ambient or cell surface was not verified)",
    "Samsung 30Q": "cell surface (spec 3.11 'Operating temperature (surface temperature)': discharge -20 to 75 C)",
    "Samsung 40T": "cell surface (spec copy found lists discharge -20 to 80 C surface, re-discharge release < 60 C; the library keeps 60 C)",
    "A123 ANR26650M1B": "not stated on the data sheet (operating range -30 to 55 C)",
}
T_CELL_CEILING_C = 60.0   # DES: project hottest-cell screening ceiling, not a manufacturer cell limit

# ---- cycle-life anchors: one real measured (cycles, retention) point per cell, each from a -----
# ---- named datasheet or independent bench review, at the condition stated. Not a full fade ----
# ---- curve -- see cycles_to_retention() for how a single anchor is turned into a "cycles to ---
# ---- 80 %" estimate, and the design doc (5.11) for the honest caveats on doing that. -----------
CYCLE_LIFE_ANCHOR = {
    "Molicel P28A": dict(n=500, retention=0.80, cond="10 A continuous discharge, 23 C",
        src="INR-18650-P28A data sheet sec. 5.3: 'C500 >= 80%', 10 A cycling at 23 C to 500 cycles. "
            "An independent review (lygte-info.dk) found a shorter 400 cycles to 80% at a harsher 20 A "
            "discharge -- the datasheet's milder 10 A condition is used as the anchor."),
    "Molicel P42A": dict(n=500, retention=0.80, cond="10 A continuous discharge, 23 C",
        src="INR-21700-P42A data sheet (2018 spec) sec. 5.3: both the 4.2 A and the 10 A cycle-life "
            "conditions are rated 'C500 >= 80%' -- 500 cycles to 80% at either rate."),
    "Samsung 30Q": dict(n=300, retention=0.70, cond="4 A charge / 15 A discharge, 23 C",
        src="Independent bench review (lygte-info.dk, HKJ): 'Cycle life: 300 cycles to 70% (4A charge "
            "and 15A discharge)'. Samsung's own abridged spec quotes a harsher 22 A condition at fewer "
            "cycles; the milder, independently measured 15 A condition is used as the anchor."),
    "Samsung 40T": dict(n=250, retention=0.60, cond="6 A charge / 35 A discharge, 25 C",
        src="Samsung SDI INR21700-40T product spec (abridged version), sec. 3.9/3.1: capacity "
            ">= 2400 mAh after 250 cycles, i.e. 60% of the 4000 mAh standard capacity, at the cell's "
            "full rated 35 A continuous discharge."),
    "A123 ANR26650M1B": dict(n=1000, retention=0.80, cond="20 A discharge, 100 % DOD",
        src="A123 ANR26650M1-B data sheet: '> 1,000 cycles' at 20 A discharge, 100 % DOD. The sheet does not "
            "state the end-of-life capacity; 80 % is assumed (ASM), so 1,000 cycles to 80 % is a lower bound."),
}

def cycles_to_retention(cell_name, target=0.80, shape_p=0.5):
    """Cycles at which capacity fade reaches `target` fraction of initial, from a single real
    anchor point (n_anchor, retention_anchor) per cell, under a square-root-of-cycles fade law:
        retention(n) = 1 - a * n**shape_p
    The sqrt-of-time/cycles form is a widely used empirical approximation for SEI-growth-dominated
    capacity fade in Li-ion cells (see e.g. Attia et al., J. Electrochem. Soc. 167, 090535 (2020), DOI
    10.1149/1945-7111/ab8ce4, and the aging-model literature it surveys). This is a *single-anchor*
    extrapolation, not a fitted curve across many measured points, and the anchor's own test current
    does not match this platform's mission profile -- treat the result as an order-of-magnitude
    planning number (ASM), not a warrantied cycle-life spec (which stays DS, at its own stated
    condition and retention level).
    """
    a = CYCLE_LIFE_ANCHOR[cell_name]
    frac = (1.0 - a["retention"]) / (a["n"] ** shape_p)
    if frac <= 0:
        return float("inf")
    n_target = ((1.0 - target) / frac) ** (1.0 / shape_p)
    return n_target

# ---- model parameters: value, tag ----------------------------------------------------------
PARAMS = {
    "cp_cell":    (950.0,  "ASM"),   # J/kg/K
    "R_T_slope":  (0.015,  "ASM"),   # 1/K, resistance falls as the cell warms
    "R_floor":    (0.008,  "ASM"),   # ohm
    "soc_gain":   (0.6,    "ASM"),   # resistance rise near empty: 1 + gain*exp(-soc/width)
    "soc_width":  (0.08,   "ASM"),
    "R_p":        (0.008,  "ASM"),   # polarization branch, ohm
    "tau_p":      (30.0,   "ASM"),   # s
    "R_ic_Ni":    (0.0030, "ASM"),   # interconnect resistance per parallel branch, ohm
    "R_ic_CuNi":  (0.0008, "ASM"),
    "sink_offset_liquid": (5.0, "ASM"),   # coolant return above ambient, K
    "R_shunt":    (0.0005, "ASM"),   # BQ769x0 current-sense resistor, ohm
    "R_fet":      (0.0010, "ASM"),   # charge + discharge FET on-resistance, ohm
    "cell_sigma": (0.08,   "ASM"),   # cell-to-cell DC resistance spread (1 sigma)
    "branch_sigma": (0.15, "ASM"),   # spread of busbar resistance between parallel branches
    "maldist":    (None,   "ASM"),   # None = take the 95th percentile of the Monte Carlo per design
    "eol_cap":    (0.80,   "ASM"),   # end of life: 80 % capacity ...
    "eol_res":    (1.50,   "ASM"),   # ... and 1.5x resistance (common EOL definition)
    "pitch_gap":  (1.5,    "ASM"),   # mm between cells (holder or foam web)
    "pcm_rho":    (0.77,   "ASM"),   # g/cm3, paraffin when molten (largest volume)
    "foam_porosity": (0.90, "ASM"),
    "cool_scale": (1.0,    "ASM"),   # multiplier on every thermal conductance (used by the uncertainty study)
    "usd_inr":    (95.0,   "ASM"),   # planning exchange rate; part prices are small-quantity USD list prices converted to INR
}
CELL_KEYS = ("Q_cell", "R25")        # cell values a calibration file may override
CALIB_CELL = "Molicel P28A"          # the cell the bench tests are run on
P = {k: v[0] for k, v in PARAMS.items()}
CALIB = {}
CALIB_SOURCE = None                  # path of the calibration file in use (None = data-sheet and ASM values only)
CELLS_DS = copy.deepcopy(CELLS)      # the library exactly as the data sheets give it (the "before" of a calibration)

def load_calibration(src):
    """Apply a calibration (a calib.json path or a dict) on top of the data-sheet / ASM values.
    Every call starts from the data-sheet values, so loading twice never stacks, and an empty dict resets.
    Q_cell and R25 are written into the bench cell's library entry (CALIB_CELL), so code that scales a
    cell's resistance (uncertainty study, tornado, literature fit) scales the calibrated value.
    The other fitted values (cp_cell, R_p, tau_p, soc_gain, R_T_slope, R_ic_*) are module-wide model
    parameters, as before: they apply to every cell in the library (measured on the P28A, used as the best
    available value for the other cells, which have no bench data)."""
    global OCV, CALIB_SOURCE
    obj = json.load(open(src)) if isinstance(src, str) else dict(src or {})
    CALIB.clear(); P.clear(); P.update({k: v[0] for k, v in PARAMS.items()}); OCV = list(OCV_DS)
    CELLS[CALIB_CELL]["Q"] = CELLS_DS[CALIB_CELL]["Q"]; CELLS[CALIB_CELL]["R25"] = CELLS_DS[CALIB_CELL]["R25"]
    for k, v in obj.items():
        if k in P or k in CELL_KEYS or k == "OCV":
            CALIB[k] = v
            if k in P: P[k] = v
    if "Q_cell" in CALIB: CELLS[CALIB_CELL]["Q"] = CALIB["Q_cell"]
    if "R25" in CALIB: CELLS[CALIB_CELL]["R25"] = CALIB["R25"]
    if "OCV" in CALIB: OCV = [tuple(x) for x in CALIB["OCV"]]
    CALIB_SOURCE = (src if isinstance(src, str) else "inline") if CALIB else None
    _MC_CACHE.clear()

T_DERATE_BELOW = 5.0       # derate when the hot cell is within 5 K of the limit
MARGIN_K = 3.0
T_DESIGN_HOT = 40.0
BQ_OCD_MAX_V = 0.100       # BQ769x0 data sheet: highest OCD threshold across the sense resistor
BQ_SCALE_ERR = 0.10        # +-10 % scale error, +2.5 mV offset

# Round 6: thermal-runaway onset margin (supplementary evidence for R9's "over-temperature"
# hardware-protection requirement; not a new pass/fail gate the case study defines).
# THERMAL_RUNAWAY_ONSET_C is the most conservative (lowest) measured onset found in the
# literature for a cylindrical cell in this size class: Shelke et al. (J. Power Sources, 2022),
# combined numerical/experimental ARC study of a large-format 21700 Li-ion cell, found the
# thermal-runaway onset at 131-132 C. A wider literature range (150-220 C, depending on
# chemistry) is reported by Mallarapu et al., J. Electrochem. Soc. 171, 040514 (2024), NREL,
# and NCA cells are reported to enter runaway somewhat earlier than NMC (Ohneseit et al., 2023).
# Neither of our four cells' own manufacturer datasheets publishes an ARC onset temperature, so
# this stays a class-level literature bound (ASM), not a per-cell measured value -- using the
# lowest published figure is the conservative choice for a safety-margin check.
THERMAL_RUNAWAY_ONSET_C = 131.0

def thermal_runaway_margin(T_peak_c):
    """Margin (K) between a simulated peak hot-cell temperature and the conservative literature
    thermal-runaway onset bound. A large positive margin is reassuring but does not substitute for
    a per-cell ARC measurement -- see the design doc for the full caveat."""
    return THERMAL_RUNAWAY_ONSET_C - T_peak_c

OCV = [(0.0, 3.00), (0.05, 3.25), (0.10, 3.38), (0.20, 3.50), (0.40, 3.64),
       (0.50, 3.70), (0.60, 3.78), (0.80, 3.97), (0.90, 4.07), (1.0, 4.20)]  # generic NMC, ASM
OCV_DS = list(OCV)                   # kept when a calibration without an OCV table is loaded

def ocv(s, table=None):
    """Open-circuit voltage. `table` is a cell's own OCV curve (e.g. LFP); None uses the generic NMC table."""
    tab = table or OCV
    s = min(max(s, 0.0), 1.0)
    for (s0, v0), (s1, v1) in zip(tab, tab[1:]):
        if s <= s1:
            return v0 + (v1 - v0) * (s - s0) / (s1 - s0)
    return tab[-1][1]

# ---- cooling options, per 16 cells; scaled with cell count (all ASM) --------------------------
COOL = {
    "air":     dict(G_ca=0.29),
    "pcm":     dict(G_cp=3.1, G_pa=0.30, m=0.150, Ts=34.0, Tl=36.0, L=240e3, block=True),
    "liquid":  dict(G_ca=10.0, sink=True),
    "hbtms":   dict(G_cp=60.0, G_pa=12.0, m=0.100, Ts=34.0, Tl=36.0, L=240e3, sink=True, foam=True),
    "hbtms47": dict(G_cp=60.0, G_pa=12.0, m=0.100, Ts=45.0, Tl=47.0, L=170e3, sink=True, foam=True),
    "single_air": dict(G_ca=0.06 * 16),   # one cell alone in still air, 0.06 W/K (ASM); used for datasheet checks
}
COOL_LABEL = {"air": "natural air", "pcm": "PCM block (35 C)", "liquid": "liquid cold plates",
              "hbtms": "liquid + foam + PCM (35 C)", "hbtms47": "liquid + foam + PCM (47 C)",
              "single_air": "single cell in still air"}
CP_PCM = 2000.0

DEFAULT_MISSION = dict(burst=140.0, base=60.0, burst_s=20.0, period_s=300.0)
DEFAULT_REQ = dict(R5_s=480, R5_Wh=100.0, R6_kg=1.5, R7_inr=19000.0, R8_h=1.5, R12_L=1.0)

REFERENCE = {
    "Baseline":    dict(cell="Molicel P28A", NS=4, NP=4, busbar="Ni",   cooling="air",     bal="passive"),
    "Option 1":    dict(cell="Molicel P28A", NS=4, NP=4, busbar="Ni",   cooling="pcm",     bal="passive"),
    "Option 2":    dict(cell="Molicel P28A", NS=4, NP=4, busbar="CuNi", cooling="hbtms",   bal="active"),
    "Option 2b":   dict(cell="Molicel P28A", NS=4, NP=4, busbar="CuNi", cooling="hbtms47", bal="active"),
    "Ablation 2a": dict(cell="Molicel P28A", NS=4, NP=4, busbar="CuNi", cooling="liquid",  bal="active"),
}

# ---- seeded random numbers, identical in Python and in the dashboard's JavaScript ------------
M32 = 0xFFFFFFFF
def _imul(a, b): return (a * b) & M32
def mulberry32(seed):
    st = [seed & M32]
    def rnd():
        st[0] = (st[0] + 0x6D2B79F5) & M32
        a = st[0]
        t = _imul(a ^ (a >> 15), 1 | a)
        t = ((t + _imul(t ^ (t >> 7), 61 | t)) & M32) ^ t
        return ((t ^ (t >> 14)) & M32) / 4294967296.0
    return rnd
def gauss_factory(rnd):
    def g():
        u1 = rnd() or 1e-12
        u2 = rnd()
        return math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)
    return g

MC_N = 20000
def current_share_mc(R25, R_ic, NP, n=None, seed=1):
    """Parallel cells share one voltage, so current goes as 1/R. Draw each branch resistance from the
    cell spread plus the busbar-branch spread; report how much the worst cell carries vs the mean."""
    n = n or MC_N
    if NP < 2: return dict(mean=1.0, p95=1.0, p99=1.0, n=n)
    key = (R25, R_ic, NP, P["cell_sigma"], P["branch_sigma"], n, seed)
    if key in _MC_CACHE: return _MC_CACHE[key]
    g = gauss_factory(mulberry32(seed))
    worst = []
    for _ in range(n):
        cond = []
        for _ in range(NP):
            r = R25 * (1 + P["cell_sigma"] * g()) + R_ic * (1 + P["branch_sigma"] * g())
            cond.append(1.0 / r)
        worst.append(max(cond) / (sum(cond) / NP))
    worst.sort()
    out = dict(mean=sum(worst) / n, p95=worst[int(.95 * n)], p99=worst[int(.99 * n)], n=n)
    _MC_CACHE[key] = out
    return out
_MC_CACHE = {}

# ---- build a design from a configuration ---------------------------------------------------
def build(cfg, mission=None):
    c = dict(CELLS[cfg["cell"]])     # a calibration is already in the library entry (load_calibration)
    NS, NP = int(cfg["NS"]), int(cfg["NP"])
    N = NS * NP
    s = N / 16.0
    cool = dict(COOL[cfg["cooling"]])
    for k in ("G_ca", "G_cp", "G_pa", "m"):
        if k in cool: cool[k] *= s
    for k in ("G_ca", "G_cp", "G_pa"):
        if k in cool: cool[k] *= P["cool_scale"]
    ric = P["R_ic_" + cfg["busbar"]]
    mc = current_share_mc(c["R25"], ric, NP)
    f = P["maldist"] if P["maldist"] is not None else mc["p95"]
    bo = BMS_OPT[cfg.get("bms", "standard")]
    d = dict(cfg=cfg, cell=c, NS=NS, NP=NP, N=N, cool=cool, ric=ric, mc=mc, f=f,
             R_shunt=bo["R_shunt"] or P["R_shunt"], R_fet=bo["R_fet"] or P["R_fet"],
             mission=dict(mission or DEFAULT_MISSION),
             T_MAX=min(T_CELL_CEILING_C, c["Tdis"][1]))
    d["T_DERATE"] = d["T_MAX"] - T_DERATE_BELOW
    return d

class Thermal:
    """One lumped cell node, an optional PCM node (enthalpy method) and a sink."""
    def __init__(self, d, Tamb):
        c = d["cool"]; self.c = c
        self.Cc = d["N"] * d["cell"]["m"] * P["cp_cell"]
        self.Tsink = Tamb + (P["sink_offset_liquid"] if c.get("sink") else 0.0)
        self.Tc = Tamb
        self.m = c.get("m", 0.0)
        if self.m:   # PCM starts at ambient; above the melt window it is already molten (rule C9)
            Ts, Tl, L = c["Ts"], c["Tl"], c["L"]
            if Tamb <= Ts:   self.H = self.m * CP_PCM * (Tamb - Ts)
            elif Tamb < Tl:  self.H = self.m * L * (Tamb - Ts) / (Tl - Ts)
            else:            self.H = self.m * L + self.m * CP_PCM * (Tamb - Tl)
    def Tp(self):
        c, m = self.c, self.m
        if self.H <= 0:           return c["Ts"] + self.H / (m * CP_PCM)
        if self.H < m * c["L"]:   return c["Ts"] + (c["Tl"] - c["Ts"]) * self.H / (m * c["L"])
        return c["Tl"] + (self.H - m * c["L"]) / (m * CP_PCM)
    def step(self, q, dt):
        c = self.c
        qca = c.get("G_ca", 0.0) * (self.Tc - self.Tsink)
        qcp = 0.0
        if self.m:
            tp = self.Tp()
            qcp = c["G_cp"] * (self.Tc - tp)
            self.H += dt * (qcp - c["G_pa"] * (tp - self.Tsink))
        self.Tc += dt * (q - qcp - qca) / self.Cc

def hot(Tc, Tsink, f):
    """Hot-cell estimate. The worst parallel cell carries f times the mean current, so it makes f^2 the
    heat; its extra rise is (f^2-1) times the module's rise above the sink it rejects heat to."""
    return Tc + (f * f - 1.0) * max(0.0, Tc - Tsink)

def sim(d, profile, Tamb=25.0, t_limit=7200.0, dt=0.25, trace=False, eol=False, temp_stop=True, trace_wh=False, peak_time=False):
    th = Thermal(d, Tamb)
    c = d["cell"]; NS, NP, N, f = d["NS"], d["NP"], d["N"], d["f"]
    Q = c["Q"] * (P["eol_cap"] if eol else 1.0)
    R25 = c["R25"] * (P["eol_res"] if eol else 1.0)
    ric = d["ric"]; T_MAX, T_DER = d["T_MAX"], d["T_DERATE"]
    otab = c.get("ocv")
    soc, vp, t = 1.0, 0.0, 0.0
    Ah = Wh = Qloss = Tint = I2 = Eoc = 0.0
    Tmax = Thmax = Tamb
    Vmin = 99.0
    t_peak = 0.0
    t55 = t60 = None
    reason = "profile complete"
    curve = []
    while t < t_limit:
        I = profile(t)
        if I is None: break
        Ic = I / NP
        R = max(R25 * math.exp(-P["R_T_slope"] * (th.Tc - 25.0)), P["R_floor"])
        R *= 1.0 + P["soc_gain"] * math.exp(-soc / P["soc_width"])
        Reff = R + ric
        Vc = ocv(soc, otab) - Ic * Reff - vp
        if Vc < c["Vmin"]: reason = "undervoltage cutoff"; break
        if soc <= 0.0: reason = "capacity exhausted"; break
        q = N * (Ic * Ic * Reff + vp * vp / P["R_p"])
        Eoc += NS * ocv(soc, otab) * I * dt / 3600
        Wh += NS * Vc * I * dt / 3600; Ah += I * dt / 3600
        Qloss += q * dt; I2 += I * I * dt; Tint += th.Tc * dt
        th.step(q, dt)
        vp += dt * (Ic * P["R_p"] - vp) / P["tau_p"]
        soc -= Ic * dt / 3600 / Q
        Vmin = min(Vmin, NS * Vc)
        t += dt
        Th = hot(th.Tc, th.Tsink, f)
        Tmax = max(Tmax, th.Tc)
        if Th > Thmax: Thmax = Th; t_peak = t
        if trace and int(round(t / dt)) % 4 == 0:
            curve.append((round(t, 2), round(Th, 2), round(NS * Vc, 3)) + ((round(Wh, 3), I) if trace_wh else ()))
        if t55 is None and Th >= T_DER: t55 = t
        if Th >= T_MAX and t60 is None:
            t60 = t
            if temp_stop: reason = "hot-cell limit"; break
    out = dict(t=t, reason=reason, Ah=Ah, Wh=Wh, Eoc_Wh=Eoc, Qloss_kJ=Qloss / 1e3, Tavg_max=Tmax,
               Thot_max=Thmax, t55=t55, t60=t60, Vmin=Vmin,
               Tmean=Tint / max(t, 1e-9), Irms=math.sqrt(I2 / max(t, 1e-9)))
    if trace: out["curve"] = curve
    if peak_time: out["t_peak"] = t_peak
    return out

def mission_profile(m, k=1.0):
    b, B, bs, ps = m["burst"], m["base"], m["burst_s"], m["period_s"]
    return lambda t: k * (b if (t % ps) < bs else B)
CONST = lambda I: (lambda t: I)

def max_const_current(d, Tamb):
    top = d["mission"]["burst"]
    ok = lambda I: sim(d, CONST(I), Tamb, dt=0.5)["t60"] is None
    if ok(top): return top
    lo, hi = 1.0, top
    for _ in range(12):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return lo

def max_derate(d, Tamb, margin=0.0):
    """Largest scale k on the whole mission so the hot cell stays below the limit minus margin."""
    ok = lambda k: sim(d, mission_profile(d["mission"], k), Tamb, dt=0.5)["Thot_max"] <= d["T_MAX"] - margin
    lo, hi = 0.05, 1.0
    if ok(hi): return 1.0
    for _ in range(12):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return lo

def charge(d, crate=1.0, Tamb=25.0):
    """CC to 80 %, then a 0.5 h CV taper (both ASM, +-20 %). Returns time and hot-cell temperature."""
    c = d["cell"]; Q = d["NP"] * c["Q"]; I_mod = crate * Q
    f_cc, t_cv = 0.80, 0.5
    t_cc = f_cc / crate * 3600
    th = Thermal(d, Tamb); Ic = I_mod / d["NP"]
    q = d["N"] * Ic * Ic * (c["R25"] + d["ric"])
    t = 0.0
    while t < t_cc:
        th.step(q, 0.5); t += 0.5
    return dict(hours=t_cc / 3600 + t_cv, dT_cc=th.Tc - Tamb, heat_W=q, I_cell=Ic,
                Thot_end=hot(th.Tc, th.Tsink, d["f"]))

# ---- thermally coupled CC-CV charge and duty-cycle life (added 13 Dec 2026; additive: no verdict above uses it) ----
# charge() above stays the planning rule behind R8/C5/C6. charge_cccv() integrates the same cell model while
# charging: CC until the cell reaches Vmax, then CV with the current set by (Vmax - OCV - V_pol) / R, ending at
# C/20. The BMS limits the current by the hot-cell temperature: above the cell's fast-charge window it drops to
# the standard charge current, above the charge limit it stops. So charge time now depends on cooling,
# ambient, busbar, ageing and the parallel count, which the planning rule could not show.
CHG_RULES = {   # T_fast: top of the window for the cell's max charge current; I_std: standard charge current, A
    "Molicel P28A": dict(T_fast=45.0, I_std=2.8, tag="DS", src="P28A data sheet v1.3: max charge 8.4 A at 23-45 C, standard 2.8 A"),
}
# Slow (diffusion) branch used in charging only, so the CV taper is right: one RC pair at 17.6 s cannot hold the voltage
# up for the long CV phase. tau_d = 300 s (ASM, inside the usual 100-1,000 s of two-branch cell models); R_d fitted so the
# model gives the P28A data sheet's 79 min at 2.8 A (CC-CV to 4.2 V, 50 mA, 23 C). Checked, not fitted, at 5.6 A: 53 min.
CHG_DIFF = dict(R_d=0.0125, tau_d=300.0, tag="fitted to DS 2.8 A charge time; tau ASM")
def chg_rule(cell_name, c):
    r = CHG_RULES.get(cell_name)
    if r: return r
    return dict(T_fast=float(c["Tchg"][1]), I_std=0.5 * c["Q"], tag="ASM", src="no fast-charge window found: 0.5 C above it (ASM)")

def charge_cccv(d, crate=1.0, Tamb=25.0, soc0=0.10, T0=None, eol=False, dt=1.0, t_limit=6 * 3600.0, trace=False, i_end=None):
    c = d["cell"]; NS, NP, N, f = d["NS"], d["NP"], d["N"], d["f"]
    Q = c["Q"] * (P["eol_cap"] if eol else 1.0); R25 = c["R25"] * (P["eol_res"] if eol else 1.0)
    rule = chg_rule(d["cfg"]["cell"], c); otab = c.get("ocv")
    th = Thermal(d, Tamb)
    if T0 is not None: th.Tc = T0
    I_set = min(crate * Q, c["Ichg_max"]); capped = crate * Q > c["Ichg_max"] + 1e-12
    soc, vp, vd, t, cv = soc0, 0.0, 0.0, 0.0, False
    Rd, td = CHG_DIFF["R_d"] * (P["eol_res"] if eol else 1.0), CHG_DIFF["tau_d"]
    t_cv = t80 = None; t_slow = t_stop = 0.0; Ah = Wh = Qloss = 0.0; Thmax = hot(th.Tc, th.Tsink, f); curve = []
    I_end = Q / 20.0 if i_end is None else i_end
    while t < t_limit:
        Th = hot(th.Tc, th.Tsink, f)
        if Th >= c["Tchg"][1]: I_lim = 0.0
        elif Th > rule["T_fast"]: I_lim = min(I_set, rule["I_std"])
        else: I_lim = I_set
        R = max(R25 * math.exp(-P["R_T_slope"] * (th.Tc - 25.0)), P["R_floor"])
        R *= 1.0 + P["soc_gain"] * math.exp(-soc / P["soc_width"])
        Reff = R + d["ric"]
        if not cv and ocv(soc, otab) + I_lim * Reff + vp + vd >= c["Vmax"]:
            cv = True; t_cv = t
        Ic = min(I_lim, max(0.0, (c["Vmax"] - ocv(soc, otab) - vp - vd) / Reff)) if cv else I_lim
        if cv and Ic <= I_end and I_lim > I_end: break
        if soc >= 1.0: break
        if I_lim == 0.0: t_stop += dt
        elif I_lim < I_set: t_slow += dt
        Vc = ocv(soc, otab) + Ic * Reff + vp + vd
        q = N * (Ic * Ic * Reff + vp * vp / P["R_p"] + vd * vd / Rd)
        Ah += Ic * NP * dt / 3600; Wh += NS * Vc * Ic * NP * dt / 3600; Qloss += q * dt
        th.step(q, dt)
        vp += dt * (Ic * P["R_p"] - vp) / P["tau_p"]
        vd += dt * (Ic * Rd - vd) / td
        soc += Ic * dt / 3600 / Q
        t += dt
        Th = hot(th.Tc, th.Tsink, f); Thmax = max(Thmax, Th)
        if t80 is None and soc >= 0.80: t80 = t
        curve.append((t, Th, Ic, soc))
    out = dict(hours=t / 3600, t80_h=None if t80 is None else t80 / 3600, t_cv_h=None if t_cv is None else t_cv / 3600,
               soc_end=min(soc, 1.0), Thot_max=Thmax, slow_min=t_slow / 60, paused_min=t_stop / 60, Ah=Ah, Wh_in=Wh,
               loss_Wh=Qloss / 3600, I_cell_set=I_set, capped_by_cell_limit=capped, rule=rule)
    out["curve"] = curve if trace else None
    return out

# Arrhenius life over the duty cycle: ageing rate r = A exp(-Ea / kB T). Above about 25 C ageing speeds up with
# temperature (Waldmann et al. 2014, J. Power Sources 262, 129); below it other mechanisms take over, so no credit
# is given for running colder than 25 C. Ea band: 0.33 eV (Wang et al. 2011, J. Power Sources 196, 3942,
# graphite-LFP cycling, 31.7 kJ/mol) to 0.83 eV (Cloos et al. 2024, J. Electrochem. Soc. 171, 040538,
# NMC-LMO 18650, +-0.17 eV). The data-sheet anchor (cycles to 80 %) is taken as the 25 C rate: the anchor
# cells self-heat in their own test, so this is conservative. Planning number (ASM), not a warranty.
KB_EV = 8.617333262e-5
EA_BAND_EV = (0.33, 0.83)
EA_NOMINAL_EV = 0.38   # Waldmann et al. 2014, NMC/LMO 18650, 1C cycling, branch above 25 C (closest published match to the P28A duty)
T_AGE_REF_C = 25.0
def accel_factor(T_c, Ea):
    return math.exp(Ea / KB_EV * (1.0 / (T_AGE_REF_C + 273.15) - 1.0 / (max(T_c, T_AGE_REF_C) + 273.15)))

def duty_cycle_life(cfg, mission=None, Tamb=25.0, crate=1.0, eol=False):
    d = build(cfg, mission)
    run = sim(d, mission_profile(d["mission"]), Tamb, trace=True, eol=eol)
    Qc = d["cell"]["Q"] * (P["eol_cap"] if eol else 1.0)
    soc_end = max(0.0, 1.0 - run["Ah"] / d["NP"] / Qc)
    f2 = d["f"] ** 2; Tsink = Tamb + (P["sink_offset_liquid"] if d["cool"].get("sink") else 0.0)
    Th_end = run["curve"][-1][1] if run["curve"] else Tamb
    T0 = (Th_end + (f2 - 1.0) * Tsink) / f2 if Th_end > Tsink else Th_end   # module node at landing: charge starts hot
    ch = charge_cccv(d, crate, Tamb, soc0=soc_end, T0=T0, eol=eol, trace=True)
    seg = [(1.0, row[1]) for row in run["curve"]] + [(1.0, row[1]) for row in ch["curve"]]
    tt = sum(w for w, _ in seg)
    T_mean = sum(w * T for w, T in seg) / tt
    n_ds = cycles_to_retention(cfg["cell"], 0.80)
    band = {}
    for Ea in EA_BAND_EV + (EA_NOMINAL_EV,):
        af = sum(w * accel_factor(T, Ea) for w, T in seg) / tt
        band[f"{Ea:.2f}"] = dict(af=af, cycles=n_ds / af)
    return dict(Tamb=Tamb, crate=crate, mission_s=run["t"], mission_reason=run["reason"], charge_h=ch["hours"], charge_slow_min=ch["slow_min"],
                T_mean_hot=T_mean, T_peak_hot=max(T for _, T in seg), cycles_ds=n_ds, band=band,
                cycles_lo=min(band[f"{e:.2f}"]["cycles"] for e in EA_BAND_EV), cycles_hi=max(band[f"{e:.2f}"]["cycles"] for e in EA_BAND_EV),
                cycles_nom=band[f"{EA_NOMINAL_EV:.2f}"]["cycles"])

# ---- bill of materials (g, USD; small-quantity retail, +-30 %, ASM) ------------------------------
BMS_OPT = {   # sense resistor and FET path (both ASM); low-loss = 4 parallel FETs per direction, 0.25 mOhm shunt
    "standard": dict(R_shunt=None, R_fet=None, g=0, usd=0.0),
    "lowloss":  dict(R_shunt=0.00025, R_fet=0.0005, g=10, usd=8.0),
}

def bms_chip(NS):
    if 3 <= NS <= 5:   return "BQ76920", 45, 18.0
    if 6 <= NS <= 10:  return "BQ76930", 55, 24.0
    if 9 <= NS <= 15:  return "BQ76940", 65, 30.0
    return None, 45, 18.0

def bom(d):
    cfg, N, NS = d["cfg"], d["N"], d["NS"]; s = N / 16.0; c = d["cell"]
    liq = cfg["cooling"] in ("liquid", "hbtms", "hbtms47")
    chip, g_bms, usd_bms = bms_chip(NS)
    bo = BMS_OPT[cfg.get("bms", "standard")]; g_bms += bo["g"]; usd_bms += bo["usd"]
    items = [(f"{N} x {cfg['cell']} cells", N * c["m"] * 1000, N * c["usd"], False),
             ("wiring and connector", 90, 12.0, False),
             (f"BMS ({chip or 'no BQ769x0 fits'}, {cfg.get('bms','standard')} FETs and shunt)", g_bms, usd_bms, False)]
    if not liq:
        items.append(("cell holders", 60 * s, 4.0 * s, False))
    items.append(("busbar, Ni strip", 30 * s, 5.0 * s, False) if cfg["busbar"] == "Ni"
                 else ("busbar, Cu-Ni clad", 55 * s, 14.0 * s, False))
    if cfg["cooling"] == "pcm":
        items.append(("PCM block + container", 200 * s, 10.0 * s, False))
    if cfg["cooling"] in ("hbtms", "hbtms47"):
        items += [("PCM", 100 * s, 3.0 * s, False), ("Al foam", 23 * s, 12.0 * s, False)]
    if cfg["bal"] == "active":
        items.append((f"ETA3000 x{NS-1} + inductors", 5 * (NS - 1), 13.0 / 3 * (NS - 1), False))
    if liq:
        items += [("cold plates x2", 120 * s, 24.0 * s, False), ("coolant, tubing, fittings", 100, 10.0, False),
                  ("enclosure and seals", 40 * s, 5.0 * s, False),
                  ("pump (vehicle side)", 60, 15.0, True), ("radiator + reservoir", 250, 20.0, True)]
    mod = [(g, u) for _, g, u, loop in items if not loop]
    r0 = lambda x: int(math.floor(x + 0.5))                     # round half up, as the dashboard does
    r1 = lambda x: math.floor(x * 10 + 0.5) / 10
    r2 = lambda x: math.floor(x * 100 + 0.5) / 100
    fx = P["usd_inr"]                                           # costs are reported in INR
    return dict(items=[dict(item=i, g=r1(g), inr=r0(u * fx), vehicle_side=l) for i, g, u, l in items],
                mass_module=r0(sum(g for g, _ in mod)), inr_module=r0(sum(u for _, u in mod) * fx),
                mass_system=r0(sum(g for _, g, _, _ in items)), inr_system=r0(sum(u for _, _, u, _ in items) * fx),
                chip=chip)

# ---- geometry: envelope, volume, PCM fit (all dimensions ASM except the cell size) ------------
def geometry(d):
    c, N, cfg = d["cell"], d["N"], d["cfg"]
    pitch = c["D"] + P["pitch_gap"]
    cols = math.ceil(math.sqrt(N)); rows = math.ceil(N / cols)
    bx, by, bh = cols * pitch, rows * pitch, c["H"]                 # cell block, mm
    liq = cfg["cooling"] in ("liquid", "hbtms", "hbtms47")
    wall = 2.0 if liq else 1.5                                       # enclosure wall or holder rim
    L = bx + 2 * wall
    W = by + 2 * wall
    H = bh + 2 * 4.0 + 12.0 + (2 * 4.0 if liq else 0.0)             # busbar + holder layers, BMS board; liquid: 4 mm
                                                                     # cold plates under and over the cells (axial
                                                                     # cooling; side plates cannot reach G, see crosscheck/)
    pcm = dict(needed_cm3=0.0, gap_cm3=0.0, overflow_cm3=0.0)
    m_pcm = d["cool"].get("m", 0.0) * 1000                          # g
    if cfg["cooling"] == "pcm":                                      # separate block on one side
        vol = m_pcm / P["pcm_rho"] * 1.2                             # +20 % container
        L += vol * 1000 / (W * H)
        pcm["needed_cm3"] = m_pcm / P["pcm_rho"]
    if d["cool"].get("foam"):                                        # PCM in foam between the cells
        gap = (bx * by * bh - N * math.pi * (c["D"] / 2) ** 2 * bh) / 1000 * P["foam_porosity"]
        need = m_pcm / P["pcm_rho"]
        over = max(0.0, need - gap)
        H += over * 1000 / (bx * by)                                  # overflow sits as a layer on top
        pcm.update(needed_cm3=need, gap_cm3=gap, overflow_cm3=over)
    vol_L = L * W * H / 1e6
    E = d["NS"] * d["NP"] * c["Q"] * c["Vnom"]
    return dict(L_mm=round(L, 1), W_mm=round(W, 1), H_mm=round(H, 1), volume_L=round(vol_L, 3),
                Wh_per_L=round(E / vol_L, 1), E_nom_Wh=round(E, 1), grid=f"{cols} x {rows}", pcm=pcm)

def balancing(d, imbalance=0.05):
    q = imbalance * d["NP"] * d["cell"]["Q"]                          # Ah to move in one series group
    if d["cfg"]["bal"] == "passive":
        i = 0.075                                                     # 50-100 mA bleed, ASM
        return dict(hours=q / i, heat_W=i * 4.1, waste_Wh=q * 3.9)
    i = 1.0                                                           # 1 A planning value, 2 A vendor peak
    return dict(hours=q / i, heat_W=i * 3.9 * 0.08, waste_Wh=q * 3.9 * 0.08)

# ---- requirements and checker ---------------------------------------------------------------------
def thermal_verdict(run, T_MAX):
    if run["t60"] is not None: return "FAIL"
    return "MARGINAL" if T_MAX - run["Thot_max"] < MARGIN_K else "PASS"

# The 40 C derate is computed only by the full evaluation; the fast rule check (quick_eval) leaves it unknown. Unknown is never
# written as a number and never read as a pass.
DERATE_NOT_COMPUTED = "derated mission k not computed for this rule check"
def derate_phrase(k):
    return f"derated mission k = {k:.2f} passes with 3 K margin" if (k is not None and math.isfinite(k)) else DERATE_NOT_COMPUTED

def verdicts(d, r, REQ):
    c, m = d["cell"], d["mission"]; m25, m40, eol = r["mission25"], r["mission40"], r["mission25_eol"]
    b, g = r["bom"], r["geom"]; TM = d["T_MAX"]
    v = []
    v.append(("R3 / C1", f"hot cell < {TM:.0f} C, mission at 25 C", thermal_verdict(m25, TM),
              f"Thot {m25['Thot_max']:.1f} C, ran {m25['t']:.0f} s ({m25['reason']})"))
    v.append(("R4 / C1", f"hot cell < {TM:.0f} C, mission at 40 C", thermal_verdict(m40, TM),
              f"Thot {m40['Thot_max']:.1f} C, ran {m40['t']:.0f} s ({m40['reason']}); " + derate_phrase(r["derate40_3K"])))
    ok5 = lambda x: x["t"] >= REQ["R5_s"] and x["Wh"] >= REQ["R5_Wh"]
    v.append(("R5", f">= {REQ['R5_s']} s and >= {REQ['R5_Wh']:.0f} Wh at 25 C", "PASS" if ok5(m25) else "FAIL",
              f"{m25['t']:.0f} s, {m25['Wh']:.0f} Wh"))
    v.append(("R11", "R5 still met at end of life (80 % capacity, 1.5x resistance)",
              "PASS" if ok5(eol) and eol["t60"] is None else "FAIL",
              f"{eol['t']:.0f} s, {eol['Wh']:.0f} Wh, Thot {eol['Thot_max']:.1f} C ({eol['reason']})"))
    worst = m["burst"] / d["NP"] * d["f"]
    v.append(("C2", f"worst branch current <= {c['Imax']:.0f} A at {m['burst']:.0f} A burst",
              "FAIL" if m["burst"] / d["NP"] > c["Imax"] else ("WARN" if worst > c["Imax"] else "PASS"),
              f"mean {m['burst']/d['NP']:.1f} A, worst {worst:.1f} A (factor {d['f']:.3f}, 95th pct)"))
    pf = m["burst"] ** 2 * (d["R_shunt"] + d["R_fet"])
    v.append(("C4", "BMS FET + shunt dissipation <= 15 W", "WARN" if pf > 15 else "PASS",
              f"{pf:.0f} W at {m['burst']:.0f} A"))
    v_ocd = m["burst"] * (1 + BQ_SCALE_ERR) * d["R_shunt"] + 0.0025
    v.append(("C11", "BQ769x0 OCD threshold (max 100 mV) above burst + 10 % error",
              "PASS" if v_ocd <= BQ_OCD_MAX_V else "FAIL",
              f"needs {v_ocd*1e3:.0f} mV across {d['R_shunt']*1e3:.2f} mOhm shunt"))
    cool = COOL[d["cfg"]["cooling"]]
    if cool.get("m"):
        v.append(("C9", f"PCM melt window above {T_DESIGN_HOT:.0f} C design ambient",
                  "PASS" if cool["Tl"] > T_DESIGN_HOT else "FAIL", f"melts {cool['Ts']:.0f}-{cool['Tl']:.0f} C"))
    if cool.get("foam"):
        p = g["pcm"]
        v.append(("C12", "PCM fits in the foam between the cells", "PASS" if p["overflow_cm3"] <= 0 else "WARN",
                  f"needs {p['needed_cm3']:.0f} cm3 molten, gaps hold {p['gap_cm3']:.0f} cm3; "
                  f"{p['overflow_cm3']:.0f} cm3 overflows into a top layer"))
    ch = r["charge1c"]; chh = r["charge1c_hot"]
    v.append(("C5", f"cell inside its charge window ({c['Tchg'][0]}-{c['Tchg'][1]} C), 1C charge at 40 C",
              "FAIL" if chh["Thot_end"] > c["Tchg"][1] else ("MARGINAL" if c["Tchg"][1] - chh["Thot_end"] < MARGIN_K else "PASS"),
              f"hot cell {chh['Thot_end']:.1f} C at end of CC phase"))
    v.append(("C6", f"charge current <= {c['Ichg_max']:.1f} A per cell at 1C", "PASS" if ch["I_cell"] <= c["Ichg_max"] else "FAIL",
              f"{ch['I_cell']:.1f} A per cell"))
    v.append(("C8", "a BQ769x0 front end covers NS", "PASS" if b["chip"] else "FAIL",
              f"NS = {d['NS']} -> {b['chip'] or 'none (needs 3-15 cells)'}"))
    v.append(("R6", f"module mass <= {REQ['R6_kg']} kg", "PASS" if b["mass_module"] / 1000 <= REQ["R6_kg"] else "FAIL",
              f"{b['mass_module']} g (+{b['mass_system']-b['mass_module']} g vehicle-side loop)"))
    v.append(("R7", f"module BOM <= ₹{REQ['R7_inr']:,.0f}", "PASS" if b["inr_module"] <= REQ["R7_inr"] else "FAIL",
              f"₹{b['inr_module']:,} (+₹{b['inr_system']-b['inr_module']:,} loop)"))
    v.append(("R8", f"charge at 1C <= {REQ['R8_h']} h", "PASS" if ch["hours"] <= REQ["R8_h"] else "FAIL",
              f"{ch['hours']:.2f} h, CC rise {ch['dT_cc']:.1f} K"))
    v.append(("R12", f"module envelope <= {REQ['R12_L']} L", "PASS" if g["volume_L"] <= REQ["R12_L"] else "FAIL",
              f"{g['L_mm']:.1f} x {g['W_mm']:.1f} x {g['H_mm']:.1f} mm = {g['volume_L']:.2f} L, {g['Wh_per_L']:.0f} Wh/L"))
    fails = [x[0] for x in v if x[2] == "FAIL"]
    v.append(("C10", "all requirements and hard rules met", "FAIL" if fails else "PASS",
              ("fails: " + ", ".join(fails)) if fails else "no FAIL"))
    return v

def plausibility(Tmodel, Tsensor, thr=5.0, hold=10, dt=1.0):
    run = 0
    for i, (a, b) in enumerate(zip(Tmodel, Tsensor)):
        run = run + 1 if abs(a - b) > thr else 0
        if run * dt >= hold: return i * dt
    return None

def sensor_selftest():
    """Thermistor reads 12 K low from t = 100 s. Tests the checker logic, not the model."""
    d = build(REFERENCE["Option 2"]); th = Thermal(d, 25.0); f = mission_profile(d["mission"])
    Tm, Ts = [], []
    for k in range(600):
        for j in range(4):
            Ic = f(k + j * 0.25) / d["NP"]
            th.step(d["N"] * Ic * Ic * (d["cell"]["R25"] + d["ric"]), 0.25)
        Tm.append(th.Tc); Ts.append(th.Tc - (12 if k >= 100 else 0))
    return plausibility(Tm, Ts)

# ---- traceability: requirement -> component -> assumption -> model -> result -> evidence -> status ---
def trace(d, r):
    m25, m40, eol = r["mission25"], r["mission40"], r["mission25_eol"]
    def tag(*ks):
        return "calibrated" if all(k in CALIB for k in ks) else "uncalibrated (ASM)"
    cfg = d["cfg"]
    return [
        ("R1", f"{d['N']} x {cfg['cell']}, {d['NS']}S{d['NP']}P", "datasheet capacity at 25 C", "hand calculation",
         f"{d['NS']*d['cell']['Vnom']:.1f} V, {d['NP']*d['cell']['Q']:.1f} Ah, {r['geom']['E_nom_Wh']:.0f} Wh",
         "datasheet; test T1", "calibrated" if "Q_cell" in CALIB else "datasheet"),
        ("R2 / C2", "busbar, parallel branches", f"cell spread {P['cell_sigma']:.0%}, branch spread {P['branch_sigma']:.0%}",
         "Monte Carlo + checker C2", f"factor {d['f']:.3f}, worst branch {d['mission']['burst']/d['NP']*d['f']:.1f} A",
         "pulse-rating check; test T5", tag("cell_sigma", "branch_sigma")),
        ("R3", COOL_LABEL[cfg["cooling"]], "G values, sink offset, hot-cell factor", "thermal node model",
         f"{m25['Thot_max']:.1f} C hot cell, {thermal_verdict(m25, d['T_MAX'])}", "heating test T2", tag("cp_cell")),
        ("R4", "cooling + derating rule", f"sink at ambient + {P['sink_offset_liquid']:.0f} K", "thermal model, derate sweep",
         f"{thermal_verdict(m40, d['T_MAX'])}; " + (f"derate k = {r['derate40_3K']:.2f} with 3 K margin" if math.isfinite(r["derate40_3K"]) else DERATE_NOT_COMPUTED),
         "warm-ambient test T3; radiator test", tag("sink_offset_liquid")),
        ("R5", "cells, busbar", "R(T, SOC), polarization, OCV table", "electrical model",
         f"{m25['Wh']:.0f} Wh in {m25['t']:.0f} s", "tests T1, T4", tag("R_p", "tau_p", "R25")),
        ("R11", "cells at end of life", "80 % capacity, 1.5x resistance", "electrical + thermal model",
         f"{eol['Wh']:.0f} Wh in {eol['t']:.0f} s", "cycling data or aged-cell test", tag("eol_cap", "eol_res")),
        ("R6", "BOM", "part masses", "roll-up", f"{r['bom']['mass_module']} g", "weighing the mock-up", "uncalibrated (ASM)"),
        ("R7", "BOM", "retail prices +-30 %", "roll-up", f"₹{r['bom']['inr_module']:,}", "vendor quotes", "uncalibrated (ASM)"),
        ("R8", "CC-CV charger", "CC to 80 %, 0.5 h CV", "charge model", f"{r['charge1c']['hours']:.2f} h", "test T6", "uncalibrated (ASM)"),
        ("R12", "layout, cold plates, enclosure", "1.5 mm pitch gap, 4 mm plates under and over the cells, 2 mm walls", "geometry roll-up",
         f"{r['geom']['volume_L']:.2f} L, {r['geom']['Wh_per_L']:.0f} Wh/L", "measuring the mock-up", "uncalibrated (ASM)"),
    ]

# ---- one design, end to end -----------------------------------------------------------------------
def evaluate(name, cfg, mission=None, REQ=None, fast=False):
    REQ = REQ or DEFAULT_REQ
    d = build(cfg, mission)
    mp = mission_profile(d["mission"])
    r = dict(config=cfg, label=label(cfg))
    r["peak25"] = sim(d, CONST(d["mission"]["burst"]), 25.0)
    r["mission25"] = sim(d, mp, 25.0, trace=True)
    r["mission40"] = sim(d, mp, 40.0, trace=True)
    r["mission25_eol"] = sim(d, mp, 25.0, eol=True)
    if fast:
        r["imax25"] = r["imax40"] = r["derate40"] = float("nan"); r["derate40_3K"] = float("nan")
    else:
        r["imax25"], r["imax40"] = max_const_current(d, 25.0), max_const_current(d, 40.0)
        r["derate40"], r["derate40_3K"] = max_derate(d, 40.0), max_derate(d, 40.0, MARGIN_K)
    r["charge1c"], r["charge2c"] = charge(d, 1.0), charge(d, 2.0)
    r["charge1c_hot"] = charge(d, 1.0, T_DESIGN_HOT)
    r["bom"], r["geom"], r["bal"] = bom(d), geometry(d), balancing(d)
    r["Wh_per_kg"] = r["geom"]["E_nom_Wh"] / (r["bom"]["mass_module"] / 1000)
    r["current_factor"] = d["f"]; r["mc"] = d["mc"]; r["T_MAX"] = d["T_MAX"]
    r["ageing_index"] = 2 ** ((r["mission25"]["Tmean"] - 25) / 10)
    r["ageing_comparable"] = r["mission25"]["reason"] in ("undervoltage cutoff", "capacity exhausted")
    r["verdicts"] = verdicts(d, r, REQ)
    r["trace"] = trace(d, r)
    return r

def label(cfg):
    return (f"{cfg['NS']}S{cfg['NP']}P {cfg['cell']}, {'Cu-Ni' if cfg['busbar']=='CuNi' else 'Ni'} busbar, "
            f"{cfg['bal']} balancing, {COOL_LABEL[cfg['cooling']]}" + (", low-loss BMS" if cfg.get("bms") == "lowloss" else ""))

# ---- sensitivity of the recommended design to the two assumptions that matter most -------------------
def sensitivity(cfg, mission=None):
    out = dict(sink_offset=[], current_factor=[])
    keep_s, keep_f = P["sink_offset_liquid"], P["maldist"]
    for s in (0.0, 2.0, 3.0, 5.0, 8.0):
        P["sink_offset_liquid"] = s
        d = build(cfg, mission); m = sim(d, mission_profile(d["mission"]), 40.0)
        out["sink_offset"].append(dict(offset_K=s, t40=m["t"], Wh40=m["Wh"], reason=m["reason"],
                                       k3=max_derate(d, 40.0, MARGIN_K)))
    P["sink_offset_liquid"] = keep_s
    for f in (1.00, 1.10, 1.15, 1.20):
        P["maldist"] = f
        d = build(cfg, mission)
        out["current_factor"].append(dict(f=f, Thot25=sim(d, mission_profile(d["mission"]), 25.0)["Thot_max"],
                                          k3=max_derate(d, 40.0, MARGIN_K)))
    P["maldist"] = keep_f
    return out

# ---- model self-checks (no bench data needed) ----------------------------------------------------------
def verify():
    out = {}
    q, G, t_end = 100.0, 0.29, 120.0
    d = build(REFERENCE["Baseline"]); th = Thermal(d, 25.0)
    for _ in range(int(t_end / 0.25)): th.step(q, 0.25)
    exact = 25.0 + q / G * (1 - math.exp(-G * t_end / th.Cc))
    out["thermal_vs_closed_form"] = dict(model=th.Tc, exact=exact, err_K=th.Tc - exact)
    d = build(REFERENCE["Ablation 2a"]); mp = mission_profile(d["mission"])
    a, b = sim(d, mp, 25.0, dt=0.25), sim(d, mp, 25.0, dt=0.05)
    out["dt_convergence_2a"] = dict(Wh_025=a["Wh"], Wh_005=b["Wh"], Thot_025=a["Thot_max"], Thot_005=b["Thot_max"])
    lost = a["Eoc_Wh"] - a["Wh"]; heat = a["Qloss_kJ"] * 1e3 / 3600
    out["energy_balance_2a"] = dict(Eoc_minus_delivered_Wh=lost, heat_Wh=heat, residual_Wh=lost - heat)
    d2 = build(REFERENCE["Option 2"]); mp2 = mission_profile(d2["mission"])
    out["repeatable"] = sim(d2, mp2, 25.0)["Wh"] == sim(d2, mp2, 25.0)["Wh"]
    # scaling check: 4S8P with twice the cells, cooling and capacity should run the same mission at half
    # the per-cell current, so it must deliver more energy and run cooler than 4S4P
    d8 = build(dict(REFERENCE["Ablation 2a"], NP=8)); m8 = sim(d8, mission_profile(d8["mission"]), 25.0)
    out["scaling_4s8p_vs_4s4p"] = dict(Wh_4s4p=a["Wh"], Wh_4s8p=m8["Wh"], Thot_4s4p=a["Thot_max"],
                                       Thot_4s8p=m8["Thot_max"], ok=m8["Wh"] > a["Wh"] and m8["Thot_max"] < a["Thot_max"])
    return out


# ---- India climate check: one design, every city's real summer ------------------------------------
# Hottest-month mean daily maximum and all-time record high per city, from each city's IMD climate table
# (1991-2020 normals, extremes as listed) as reproduced on the city's Wikipedia page. Coordinates are only
# used to place the dot on the page; no map boundary is drawn. Every verdict below comes from sim(), the
# same physics as the 25 C / 40 C requirement runs -- nothing is interpolated.
CITY_CLIMATE = [   # city, lat, lon, hottest month, mean daily max C, record high C
    ("Raipur", 21.25, 81.63, "May", 41.8, 47.9), ("Nagpur", 21.15, 79.09, "May", 43.1, 47.9),
    ("Jaipur", 26.91, 75.79, "May", 41.1, 49.0), ("Jodhpur", 26.24, 73.02, "May", 41.2, 48.8),
    ("Ahmedabad", 23.02, 72.57, "May", 41.8, 48.0), ("Bhopal", 23.26, 77.41, "May", 41.1, 46.0),
    ("Delhi", 28.61, 77.21, "May", 39.9, 47.2), ("Lucknow", 26.85, 80.95, "May", 39.9, 47.7),
    ("Patna", 25.59, 85.14, "May", 37.5, 46.6), ("Bhubaneswar", 20.30, 85.82, "Apr-May", 37.7, 46.7),
    ("Hyderabad", 17.39, 78.49, "May", 38.8, 45.5), ("Pune", 18.52, 73.86, "Apr", 37.9, 44.4),
    ("Chennai", 13.08, 80.27, "May", 37.1, 45.0), ("Kolkata", 22.57, 88.36, "May", 35.5, 43.9),
    ("Mumbai", 19.08, 72.88, "May", 33.7, 42.2), ("Bengaluru", 12.97, 77.59, "Apr", 34.1, 39.2),
    ("Guwahati", 26.14, 91.74, "Aug", 33.2, 40.6),
]
CLIMATE_SOURCE = ("India Meteorological Department climate tables (1991-2020 normals; extremes as listed), "
                  "via each city's Wikipedia climate box, read 28 Nov 2026")

def _level(run, T_MAX):
    if run["t60"] is not None: return "FAIL"
    return "MARGINAL" if T_MAX - run["Thot_max"] < MARGIN_K else "PASS"

def climate_check(cfg, mission=None, cities=None):
    """Run the full mission, the 3 K-margin derate and a 1C charge at each city's hottest-month normal
    maximum and at its record high. Returns one row per city per scenario."""
    d = build(cfg, mission); mp = mission_profile(d["mission"]); c = d["cell"]
    rows = []
    for city, lat, lon, month, tn, tr in (cities or CITY_CLIMATE):
        for scen, T in (("normal", tn), ("record", tr)):
            m = sim(d, mp, T)
            ch = charge(d, 1.0, T)
            rows.append(dict(city=city, lat=lat, lon=lon, month=month, scenario=scen, T_amb=T,
                             Thot=round(m["Thot_max"], 2), margin_K=round(d["T_MAX"] - m["Thot_max"], 2),
                             level=_level(m, d["T_MAX"]), t=round(m["t"], 2), Wh=round(m["Wh"], 2),
                             k3=round(max_derate(d, T, MARGIN_K), 4),
                             charge_Thot=round(ch["Thot_end"], 2),
                             charge_ok=ch["Thot_end"] <= c["Tchg"][1] and T <= c["Tchg"][1]))
    return rows

def record_heat_scan(T=49.0, mission=None):
    """Every design in the 640-design search space, full mission at the hottest record in CITY_CLIMATE
    (Jaipur, 49.0 C). Which designs keep the hot cell under the limit at full power, and what do they weigh
    and cost? Answers 'can a bigger battery replace derating?'"""
    S = SEARCH_SPACE; keep = []
    for cell in S["cell"]:
        for NP in S["NP"]:
            for busbar in S["busbar"]:
                for cooling in S["cooling"]:
                    for bal in S["bal"]:
                        for bms in S["bms"]:
                            cfg = dict(cell=cell, NS=4, NP=NP, busbar=busbar, cooling=cooling, bal=bal, bms=bms)
                            d = build(cfg, mission); m = sim(d, mission_profile(d["mission"]), T, dt=0.5)
                            if m["t60"] is None:
                                b = bom(d); keep.append(dict(cfg=cfg, Thot=round(m["Thot_max"], 2), mass_g=b["mass_module"],
                                                             inr=b["inr_module"]))
    n = len(S["cell"]) * len(S["NP"]) * len(S["busbar"]) * len(S["cooling"]) * len(S["bal"]) * len(S["bms"])
    within = [k for k in keep if k["mass_g"] <= DEFAULT_REQ["R6_kg"] * 1000 and k["inr"] <= DEFAULT_REQ["R7_inr"]]
    return dict(T_amb=T, n_designs=n, n_survive=len(keep), n_survive_within_mass_and_cost=len(within),
                lightest=min(keep, key=lambda k: k["mass_g"]) if keep else None,
                cheapest=min(keep, key=lambda k: k["inr"]) if keep else None)

def climate_summary(rows):
    out = {}
    for scen in ("normal", "record"):
        r = [x for x in rows if x["scenario"] == scen]
        out[scen] = dict(n=len(r), PASS=sum(x["level"] == "PASS" for x in r),
                         MARGINAL=sum(x["level"] == "MARGINAL" for x in r), FAIL=sum(x["level"] == "FAIL" for x in r),
                         worst=min(r, key=lambda x: (x["k3"], -x["Thot"]))["city"], k3_min=min(x["k3"] for x in r))
    return out

# ---- Battery Pack Aadhaar (BPAN) ready data sheet ----------------------------------------------------
# MoRTH's draft "Guidelines for Implementation of Battery Pack Aadhaar System" (30 Dec 2025) groups the data
# behind the 21-character BPAN into six sections: Battery Manufacturer Identifier (BMI), Battery Descriptor
# Section (BDS), Battery Identifier (BI), Battery Material Composition Section (BMCS), Battery Carbon
# Footprint (BCF) and Battery Dynamic Data (BDD). The platform fills what a design tool honestly knows and
# marks the rest as the producer's job. It never issues a BPAN: that is assigned by the producer.
def design_id(cfg):
    """Stable design reference: FNV-1a (32-bit) over the sorted, compact JSON of the configuration.
    Identical in engine.js, so the Studio and the CLI print the same ID for the same design."""
    key = json.dumps({k: cfg[k] for k in sorted(cfg) if not k.startswith("_")}, sort_keys=True, separators=(",", ":"))
    h = 0x811C9DC5
    for ch in key.encode():
        h = ((h ^ ch) * 0x01000193) & 0xFFFFFFFF
    return f"BT-{h:08X}"

def passport(cfg, mission=None, r=None):
    r = r or evaluate("passport", cfg, mission)
    d = build(cfg, mission); c = d["cell"]; g = r["geom"]; b = r["bom"]
    cyc = cycles_to_retention(cfg["cell"], 0.80)
    by = lambda word: round(sum(i["g"] for i in b["items"] if word in i["item"] and not i["vehicle_side"]), 1)
    worst = [v[2] for v in r["verdicts"] if v[0] != "C10"]   # C10 is shown separately, as in the Studio
    return {
        "design_id": design_id(cfg), "engine_version": ENGINE_VERSION,
        "calibrated_parameters": sorted(k for k in CALIB if k != "OCV"),
        "status": "design-stage draft: BPAN not issued (assigned by the producer at manufacture)",
        "BMI": {"producer": "to be assigned by the producer on the BPAN portal"},
        "BDS": {"chemistry": ("Li-ion LFP" if c.get("chem") == "LFP" else "Li-ion") + f", {c['fmt']} cylindrical", "cell": cfg["cell"], "configuration": f"{d['NS']}S{d['NP']}P",
                "nominal_voltage_V": round(d["NS"] * c["Vnom"], 1), "rated_capacity_Ah": round(d["NP"] * c["Q"], 2),
                "nominal_energy_Wh": g["E_nom_Wh"], "mass_g": b["mass_module"],
                "dimensions_mm": [g["L_mm"], g["W_mm"], g["H_mm"]], "volume_L": g["volume_L"],
                "cooling": COOL_LABEL[cfg["cooling"]], "bms_front_end": b["chip"],
                "max_continuous_A_25C": round(r["imax25"], 1),
                "discharge_window_C": list(c["Tdis"]), "charge_window_C": list(c["Tchg"])},
        "BI": {"serial": "per unit at manufacture", "design_reference": design_id(cfg)},
        "BMCS": {"cells_g": by("cells"), "busbar_g": by("busbar"), "cold_plates_g": by("cold plates"),
                 "bms_g": by("BMS"), "note": "cell material split from the supplier's declaration (pending)"},
        "BCF": {"kgCO2e": None, "note": "needs the supplier's LCA; not estimated by this tool"},
        "BDD_baseline": {"note": "design predictions the vehicle's logged data is compared against",
                         "mission_Wh_25C_new": round(r["mission25"]["Wh"], 1),
                         "mission_Wh_25C_end_of_life": round(r["mission25_eol"]["Wh"], 1),
                         "hot_cell_peak_25C": round(r["mission25"]["Thot_max"], 1),
                         "hot_cell_peak_40C": round(r["mission40"]["Thot_max"], 1),
                         "cycles_to_80pct_planning": round(cyc), "SOH_at_issue_pct": 100},
        "verification": {"PASS": worst.count("PASS"), "MARGINAL": worst.count("MARGINAL"),
                         "WARN": worst.count("WARN"), "FAIL": worst.count("FAIL")},
    }

# ---- Round 9: cooling bounded by the FEM, AIS-156 readiness and sensing offset ------------------------
# The 3D FEM (crosscheck/fem3d_module.py) gives 8.0-10.7 W/K cell-to-coolant conductance for the 4S5P
# top+bottom cold-plate layout, against the twin's 12.5 W/K (10 W/K per 16 cells, ASM). FEM_G_RATIO is that
# range divided by the twin's value; it is applied as a cold-plate multiplier, liquid designs only.
FEM_G_RANGE = (8.0, 10.7)
FEM_G_TWIN = 12.5
FEM_G_RATIO = (FEM_G_RANGE[0] / FEM_G_TWIN, FEM_G_RANGE[1] / FEM_G_TWIN)
AFE_TS_INPUTS = {"BQ76920": 1, "BQ76930": 2, "BQ76940": 3}   # external thermistor inputs (TI datasheets)
THERMISTORS_PER_GROUP = 2                                    # design choice, section 8 (two per cell group)
AIS156_MIN_SENSORS = 4                                       # AIS-156 Phase 2: four temperature sensors in the BMS
SOC_RESERVE = 0.05                                           # ASM: energy held back for SOC-estimate error

def fem_bounded(cfg, mission=None):
    """40 C mission with the cold-plate conductance at the FEM's low and high ends. Liquid designs only."""
    if cfg["cooling"] != "liquid": return None
    keep = P["cool_scale"]; out = []
    try:
        for lab, ratio in (("FEM low", FEM_G_RATIO[0]), ("FEM high", FEM_G_RATIO[1])):
            P["cool_scale"] = keep * ratio
            d = build(cfg, mission)
            m = sim(d, mission_profile(d["mission"]), 40.0)
            out.append(dict(case=lab, G_W_per_K=round(FEM_G_TWIN * ratio * d["N"] / 20.0, 2), cool_scale=round(P["cool_scale"], 4),
                            Thot=round(m["Thot_max"], 2), t=round(m["t"]), reason=m["reason"],
                            level=_level(m, d["T_MAX"]), k3=round(max_derate(d, 40.0, MARGIN_K), 4)))
    finally:
        P["cool_scale"] = keep
    return out

def ais156_readiness(cfg, mission=None, r=None):
    """Design-stage readiness against AIS-156 (Amd. 2/3) pack and BMS items. MET means the design covers it on
    paper; GAP means the design lacks it; OPEN means only a test or a supplier document can close it."""
    r = r or evaluate("ais156", cfg, mission)
    d = build(cfg, mission); NS = d["NS"]; b = r["bom"]; m40 = r["mission40"]; eol = r["mission25_eol"]
    chip = b["chip"]; ts = AFE_TS_INPUTS.get(chip, 0); n_th = THERMISTORS_PER_GROUP * NS
    offset = m40["Thot_max"] - m40["Tavg_max"]
    fuse = any("fuse" in i["item"].lower() for i in b["items"])
    usable = eol["Wh"] * (1.0 - SOC_RESERVE)
    rows = [
        dict(id="A1", item="Microcontroller BMS with OV, UV, OC, short-circuit and over-temperature cut-off",
             status="MET" if chip else "GAP", evidence=f"{chip or 'no BQ769x0 fits'} front end + MCU; rule C11 checks the trip thresholds"),
        dict(id="A2", item=f"At least {AIS156_MIN_SENSORS} temperature sensors in the BMS",
             status="MET" if n_th >= AIS156_MIN_SENSORS else "GAP",
             evidence=f"{n_th} thermistors ({THERMISTORS_PER_GROUP} per cell group x {NS})"),
        dict(id="A3", item="Every thermistor has a BMS input",
             status="GAP" if n_th > ts else "MET",
             evidence=f"{chip} has {ts} thermistor input(s); {max(0, n_th - ts)} must go to MCU ADC channels (add a mux or a larger MCU)"),
        dict(id="A4", item="Sensor reads the hottest cell (sensing vs thermal interface)",
             status="GAP" if offset > 1.0 else "MET",
             evidence=f"at 40 °C a sensor on an average cell reads {offset:.1f} K below the hottest cell; trip at {d['T_MAX'] - offset:.1f} °C on the sensor, or put one sensor where the FEM map shows the hottest cell"),
        dict(id="A5", item="Additional safety fuse in the pack",
             status="MET" if fuse else "GAP", evidence="fuse in BOM" if fuse else "no fuse in the BOM: add a pack fuse sized above the 140 A burst, and consider cell-level fusing"),
        dict(id="A6", item="Cell-to-cell spacing", status="MET", evidence="1.5 mm pitch gap between cells (R12 geometry); confirm against the clause value"),
        dict(id="A7", item="Pack traceability (RFID or BPAN)", status="MET", evidence=f"design reference {design_id(cfg)}; BPAN-ready passport (5.14)"),
        dict(id="A8", item="Cells tested to IS 16893 at a NABL lab", status="OPEN", evidence=f"{cfg['cell']}: certificate to be requested from the supplier"),
        dict(id="A9", item="BMS EMC to AIS 004 Part 3", status="OPEN", evidence="needs a lab test of the built BMS"),
        dict(id="A10", item="Thermal propagation test and warning at least 5 min before fire", status="OPEN",
             evidence="not simulated; the gap to a class-level runaway onset is context only (5.12)"),
        dict(id="A11", item="Energy after SOC-estimate reserve (energy management)",
             status="MET" if usable >= DEFAULT_REQ["R5_Wh"] else "GAP",
             evidence=f"end of life {eol['Wh']:.0f} Wh, {usable:.0f} Wh after a {SOC_RESERVE*100:.0f} % reserve, against {DEFAULT_REQ['R5_Wh']:.0f} Wh"),
    ]
    cnt = {k: sum(1 for x in rows if x["status"] == k) for k in ("MET", "GAP", "OPEN")}
    return dict(design_id=design_id(cfg), rows=rows, count=cnt, sensor_offset_K=round(offset, 2),
                note="Design-stage readiness only. Type approval needs the AIS-156 tests at an accredited lab.")

# ---- external evidence: model against the manufacturer's specification and independent tests ------------
# Molicel INR-18650-P28A product specification, section 5.2: minimum capacity to 2.5 V after a standard
# charge, single cell at 23 C (and at 2.8 A for 45 C and 0 C). Independent test (Battery Mooch): four cells
# delivered 2.745-2.787 Ah at 0.56 A. These are real published numbers, not our assumptions.
SPEC_MIN = [(0.56, 23.0, 2.70), (2.8, 23.0, 2.60), (10.0, 23.0, 2.55), (15.0, 23.0, 2.50), (20.0, 23.0, 2.50),
            (2.8, 45.0, 2.60), (2.8, 0.0, 2.10)]
INDEP_056 = (2.745, 2.787)

def datasheet_check():
    cfg = dict(cell="Molicel P28A", NS=1, NP=1, busbar="CuNi", cooling="single_air", bal="passive")
    keep = P["R_ic_CuNi"]; P["R_ic_CuNi"] = 0.0                  # bare cell, no busbar
    d = build(cfg)
    rows = []
    for I, T, mn in SPEC_MIN:
        r = sim(d, CONST(I), T, dt=0.5 if I < 3 else 0.25, t_limit=8 * 3600, temp_stop=False)
        rows.append(dict(I_A=I, Tamb_C=T, spec_min_Ah=mn, model_Ah=r["Ah"], Tmax_C=r["Tavg_max"],
                         verdict="model >= spec minimum" if r["Ah"] >= mn else "model BELOW spec minimum"))
    r25 = sim(d, CONST(25.0), 23.0, temp_stop=False)
    P["R_ic_CuNi"] = keep
    # the model keeps the full 2.8 Ah at any current, the specification guarantees only 2.50 Ah at 15-20 A.
    # So re-run the finalists with a cell that has only the guaranteed minimum capacity.
    worst = {}
    keepQ = CELLS["Molicel P28A"]["Q"]; CELLS["Molicel P28A"]["Q"] = 2.50
    for name, cfg in (("Ablation 2a", REFERENCE["Ablation 2a"]),
                      ("R-B", dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss"))):
        dd = build(cfg); mp = mission_profile(dd["mission"])
        a, b, e = sim(dd, mp, 25.0), sim(dd, mp, 40.0), sim(dd, mp, 25.0, eol=True)
        worst[name] = dict(t25=a["t"], Wh25=a["Wh"], T25=a["Thot_max"], t40=b["t"], Wh40=b["Wh"], T40=b["Thot_max"], r40=b["reason"],
                           t_eol=e["t"], Wh_eol=e["Wh"], R5=a["t"] >= 480 and a["Wh"] >= 100, R11=e["t"] >= 480 and e["Wh"] >= 100 and e["t60"] is None)
    CELLS["Molicel P28A"]["Q"] = keepQ
    return dict(spec=rows, indep_056=dict(measured_Ah=INDEP_056, model_Ah=rows[0]["model_Ah"]),
                at_25A=dict(Ah=r25["Ah"], Tmax_C=r25["Tavg_max"], t_s=r25["t"]), spec_min_capacity_runs=worst,
                cycle_life="spec: >= 80 % capacity after 500 cycles at 10 A, 23 C; review of the spec: 400 cycles to 80 % at 20 A")

# ---- uncertainty propagation: how likely is each verdict, given the ranges of all assumptions? -------------
UQ_RANGES = {   # (low, high), uniform; spreads chosen to cover typical datasheet-to-cell and model-form error
    "cp_cell": (850.0, 1050.0), "R_T_slope": (0.010, 0.020), "soc_gain": (0.3, 0.9), "R_p": (0.005, 0.011),
    "tau_p": (20.0, 40.0), "R_ic_CuNi": (0.0005, 0.0012), "R_ic_Ni": (0.002, 0.004),
    "sink_offset_liquid": (3.0, 7.0), "cell_sigma": (0.05, 0.11), "cool_scale": (0.75, 1.25), "R25_scale": (0.9, 1.1),
}
# A second, more conservative range for the one assumption flagged (by UQ_RANGES' own sensitivity
# ranking) as the single largest driver of the hot-day margin: the liquid-cooling sink offset.
# UQ_RANGES' 3-7 K band was an engineering guess (ASM) with no outside source. Rules of Thumb for
# Chemical Engineers (S. Hall, 5th ed., Butterworth-Heinemann 2012) gives 10-15 C (18-27 F) as the
# typical approach temperature -- how close the cooled stream gets to ambient -- for a generic
# air-cooled heat exchanger; that is the literature anchor for the upper end here. The lower end
# keeps the original 3 K, since a small, well-matched radiator (as seen in sub-300 W PC liquid-cooling
# loops, which commonly run only a few K above ambient) can still beat the generic industrial figure.
# This is not a replacement for bench measurement, only a wider, source-backed bound to stress-test
# R-B against before committing to the 3-7 K figure.
UQ_RANGES_LIT_CONSERVATIVE = dict(UQ_RANGES, sink_offset_liquid=(3.0, 15.0))
# Bench calibration (Dec 2026): a parameter that calib.json sets is no longer drawn from its pre-bench ASM range
# above, but from a range around the fitted value. Factors multiply the fitted value; R25_scale multiplies the
# calibrated R25. Basis (bench report BESS-Twin_Bench_Test_Report_T1-T7.pdf, cell B-02):
#   cp_cell   0.76-1.00  the single-node T2 fit (1246 J/kg/K) includes the lag of the can-mounted NTC, which
#                        inflates the apparent heat capacity; 0.76 x 1246 = 947, the pre-bench value and the
#                        published 0.96-1.04 J/g/K of an 18650 (Maleki et al. 1999)
#   R25_scale 0.97-1.10  -3 %: logger current +0.45 %, meter; +10 %: B-02's 1 s (18.2 mOhm) and 2 s (19.0 mOhm)
#                        DC drops, which the edge-extrapolated 17.08 mOhm plus one RC branch do not reproduce
#   R_p       0.84-1.68  3.0-6.0 mOhm: the 30 s loaded drop in T4 needs about 5-6 mOhm effective
#   tau_p     0.68-1.70  12-30 s: one RC branch averages two relaxation modes (report section 8)
#   soc_gain  0.70-1.30  calibrate.py's own acceptance bound (relative uncertainty < 30 %)
#   R_T_slope 0.89-1.13  fit 0.0124 /K vs two-point 0.0133 /K over a 15.8 K gap (T3)
#   R_ic_Ni   0.90-1.15, R_ic_CuNi 0.86-1.17  strip-only drops (4 and 2 strips); welds and contacts add resistance
# Ranges that no bench test touched (coolant offset, cold-plate conductance, cell spread) keep their ASM ranges.
UQ_CAL_FACTORS = {"cp_cell": (0.76, 1.00), "R25_scale": (0.97, 1.10), "R_p": (0.84, 1.68), "tau_p": (0.68, 1.70),
                  "soc_gain": (0.70, 1.30), "R_T_slope": (0.89, 1.13), "R_ic_Ni": (0.90, 1.15), "R_ic_CuNi": (0.86, 1.17)}
def uq_ranges(lit_conservative=False):
    """Uncertainty ranges in force: ASM ranges, with every calibrated parameter replaced by its bench range."""
    r = dict(UQ_RANGES_LIT_CONSERVATIVE if lit_conservative else UQ_RANGES)
    for k, (lo, hi) in UQ_CAL_FACTORS.items():
        if k == "R25_scale":
            if "R25" in CALIB: r[k] = (lo, hi)
        elif k in CALIB:
            r[k] = (lo * CALIB[k], hi * CALIB[k])
    return r
def uncertainty(cfg, n=300, seed=7, mission=None, ranges=None, keep_draws=False):
    ranges = ranges or uq_ranges()
    rnd = mulberry32(seed); keep = dict(P); keepR = CELLS[cfg["cell"]]["R25"]
    global MC_N; mcn = MC_N; MC_N = 4000
    out = []
    for _ in range(n):
        x = {k: lo + (hi - lo) * rnd() for k, (lo, hi) in ranges.items()}
        for k, v in x.items():
            if k in P: P[k] = v
        CELLS[cfg["cell"]]["R25"] = keepR * x["R25_scale"]
        d = build(cfg, mission); mp = mission_profile(d["mission"])
        a, b, e = sim(d, mp, 25.0, dt=0.5), sim(d, mp, 40.0, dt=0.5), sim(d, mp, 25.0, dt=0.5, eol=True)
        ok5 = lambda z: z["t"] >= DEFAULT_REQ["R5_s"] and z["Wh"] >= DEFAULT_REQ["R5_Wh"]
        o_all = a["t60"] is None and b["t60"] is None and ok5(a) and ok5(e) and e["t60"] is None
        out.append(dict(R3=a["t60"] is None, R4=b["t60"] is None, R4m=b["t60"] is None and d["T_MAX"] - b["Thot_max"] >= MARGIN_K,
                        R5=ok5(a), R11=ok5(e) and e["t60"] is None, all=o_all,
                        T25=a["Thot_max"], T40=b["Thot_max"], Wh25=a["Wh"], x=x))
    P.clear(); P.update(keep); CELLS[cfg["cell"]]["R25"] = keepR; MC_N = mcn; _MC_CACHE.clear()
    pr = lambda k: sum(o[k] for o in out) / n
    q = lambda k, f: sorted(o[k] for o in out)[int(f * (n - 1))]
    # which assumption drives the hot-day temperature? rank by correlation with T40
    def corr(k):
        xs = [o["x"][k] for o in out]; ys = [o["T40"] for o in out]
        mx, my = sum(xs) / n, sum(ys) / n
        sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys)); sxx = sum((a - mx) ** 2 for a in xs); syy = sum((b - my) ** 2 for b in ys)
        return sxy / math.sqrt(sxx * syy) if sxx and syy else 0.0
    drivers = sorted(((k, corr(k)) for k in ranges), key=lambda z: -abs(z[1]))
    ci_keys = ["R3", "R4", "R4m", "R5", "R11", "all"]
    ci = bootstrap_ci(out, ci_keys, n, seed=seed + 100000)
    if keep_draws:
        _UQ_DRAWS[:] = [dict(x=o["x"], R4=o["R4"], R4m=o["R4m"], T40=o["T40"]) for o in out]
    return dict(n=n, p_R3=pr("R3"), p_R4=pr("R4"), p_R4_margin=pr("R4m"), p_R5=pr("R5"), p_R11=pr("R11"),
                p_all=pr("all"),
                p_R3_ci95=ci["R3"], p_R4_ci95=ci["R4"], p_R4_margin_ci95=ci["R4m"],
                p_R5_ci95=ci["R5"], p_R11_ci95=ci["R11"], p_all_ci95=ci["all"],
                T25_p5_p50_p95=(q("T25", .05), q("T25", .5), q("T25", .95)), T40_p5_p50_p95=(q("T40", .05), q("T40", .5), q("T40", .95)),
                Wh25_p5_p50_p95=(q("Wh25", .05), q("Wh25", .5), q("Wh25", .95)), drivers_T40=drivers[:5])

def bootstrap_ci(out, keys, n, B=2000, seed=0, lo_pct=0.025, hi_pct=0.975):
    """Non-parametric bootstrap 95% CI (default) on the pass-rate for each key in `keys`, by
    resampling the n Monte Carlo draws with replacement B times. This quantifies how much the
    reported probability could plausibly move given sampling noise in the N draws themselves --
    a different, narrower source of uncertainty than the N draws' own spread over the ASM
    assumption ranges (which is what p5/p50/p95 already report). Deterministic for a fixed seed."""
    rnd = mulberry32(seed)
    arrs = {k: [1.0 if o[k] else 0.0 for o in out] for k in keys}
    means = {k: [] for k in keys}
    for _ in range(B):
        idxs = [min(int(rnd() * n), n - 1) for _ in range(n)]
        for k in keys:
            arr = arrs[k]
            means[k].append(sum(arr[i] for i in idxs) / n)
    result = {}
    for k in keys:
        s = sorted(means[k])
        result[k] = (s[int(lo_pct * (B - 1))], s[int(hi_pct * (B - 1))])
    return result

def _norm_cdf(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))

def compare_designs_holm(designs_u, metric="p_R4", alpha=0.05):
    """Pairwise two-proportion z-test between every pair of designs in `designs_u` (a dict of
    name -> uncertainty() result, all run at the same N), on the given metric, with a
    Holm-Bonferroni step-down correction across every pairwise comparison actually made. This is
    the standard fix for the multiple-comparisons problem: reporting several pairwise comparisons
    (e.g. R-B vs R-C, R-B vs v2 pick, R-C vs v2 pick) without correction inflates the chance that
    at least one "significant" difference is just sampling noise. Returns one row per pair, with
    both the raw and the Holm-corrected p-value, so a reader can see what correction changed."""
    names = list(designs_u)
    ns = {nm: designs_u[nm]["n"] for nm in names}
    if len(set(ns.values())) != 1:
        raise ValueError(f"all designs must share the same N for a fair comparison, got {ns}")
    n = ns[names[0]]
    pairs = [(names[i], names[j]) for i in range(len(names)) for j in range(i + 1, len(names))]
    raw = []
    for a, b in pairs:
        pa, pb = designs_u[a][metric], designs_u[b][metric]
        pooled = (pa * n + pb * n) / (2 * n)
        if 0.0 < pooled < 1.0:
            se = math.sqrt(pooled * (1.0 - pooled) * (2.0 / n))
            z = (pa - pb) / se
            pval = 2.0 * (1.0 - _norm_cdf(abs(z)))
        else:
            z, pval = 0.0, 1.0  # both 0% or both 100%: no evidence of a difference
        raw.append([a, b, pa, pb, z, pval])
    # Holm step-down: sort ascending by raw p-value, inflate by (m - rank), enforce monotonicity
    m = len(raw)
    order = sorted(range(m), key=lambda i: raw[i][5])
    holm = [None] * m
    running_max = 0.0
    for rank, i in enumerate(order):
        running_max = max(running_max, (m - rank) * raw[i][5])
        holm[i] = min(running_max, 1.0)
    return [dict(a=raw[i][0], b=raw[i][1], p_a=raw[i][2], p_b=raw[i][3], z=raw[i][4],
                 p_raw=raw[i][5], p_holm=holm[i], significant_holm=holm[i] < alpha) for i in range(m)]

_UQ_DRAWS = []   # filled by uncertainty(keep_draws=True); used by test_value_ranking()

# ---- Which bench test first? Value of information for the design decision -------------------------------
# Optimal experimental design for batteries usually asks which test best identifies a model parameter
# (Fisher information; e.g. Park, Kato, Gima, Klein, Moura 2018). Here we ask the decision-level question:
# which bench test, if it pinned its inputs down exactly, removes the most uncertainty about the VERDICT
# that matters (R-B keeps its 3 K hot-day margin)? Measure: mutual information between each uncertain input
# and the pass/fail outcome over the Monte Carlo draws, inputs binned into quintiles. A test that fits several
# inputs is credited with the largest of them (a lower bound: their joint effect is not claimed).
BENCH_TESTS = {   # test -> (inputs it pins down, indicative cost in INR, what it needs)  -- costs are ASM
    "Radiator / coolant-loop test": (("sink_offset_liquid",), 1500, "pump + radiator loop, 2 thermometers"),
    "Cold-plate conductance test": (("cool_scale",), 2500, "one cold plate, heater block, 2 thermocouples"),
    "T4 pulse test": (("R_p", "tau_p", "soc_gain", "R25_scale"), 800, "1 cell, e-load, ESP32 + INA226"),
    "T5 cell spread + busbar": (("cell_sigma", "R_ic_CuNi"), 9000, ">= 30 cells, mV meter"),
    "T3 warm-ambient pulses": (("R_T_slope",), 300, "cardboard warm box"),
    "T2 heating test": (("cp_cell",), 200, "1 cell, 2 thermistors"),
}
def _entropy(p):
    return 0.0 if p <= 0 or p >= 1 else -(p * math.log2(p) + (1 - p) * math.log2(1 - p))
def test_value_ranking(cfg, n=1000, seed=11, outcome="R4m", bins=5):
    uncertainty(cfg, n=n, seed=seed, keep_draws=True)
    draws = list(_UQ_DRAWS)
    y = [1.0 if d[outcome] else 0.0 for d in draws]
    H = _entropy(sum(y) / len(y))
    mi = {}
    for k in draws[0]["x"]:
        xs = sorted((d["x"][k], yi) for d, yi in zip(draws, y))
        size = len(xs) / bins; cond = 0.0
        for b in range(bins):
            seg = xs[int(b * size):int((b + 1) * size)]
            cond += len(seg) / len(xs) * _entropy(sum(v for _, v in seg) / len(seg))
        mi[k] = max(0.0, H - cond)
    rows = []
    for test, (keys, inr, kit) in BENCH_TESTS.items():
        best = max(keys, key=lambda k: mi.get(k, 0.0))
        v = mi.get(best, 0.0)
        rows.append(dict(test=test, inputs=list(keys), driver=best, info_bits=v, share=v / H if H else 0.0,
                         inr=inr, bits_per_1000inr=v / inr * 1000, kit=kit))
    rows.sort(key=lambda r: -r["info_bits"])
    return dict(outcome=outcome, n=n, p_pass=sum(y) / len(y), entropy_bits=H, per_input=mi, tests=rows)

# ---- AI co-pilot: a Gaussian-process surrogate that learns the safe cooling region -----------------------
# The physics engine is exact but each run costs time; a Gaussian process (GP) is a small machine-learning
# model that predicts the hot-day peak temperature anywhere in a continuous design space, with an error bar,
# after seeing only a few physics runs. Active learning then picks the next run where the GP is least sure
# which side of the safety threshold it is on (the "straddle" rule for level-set estimation: Bryan et al.,
# NeurIPS 2005; Gotovos et al., IJCAI 2013). GP surrogates are a standard tool in battery-thermal-management
# design optimisation (e.g. Li, Garg, Xiao, Gao, liquid-cooled cylindrical BTMS optimised with GP models).
# The two inputs are the two assumptions the uncertainty study ranks as the largest drivers of the hot-day
# margin: the cooling-conductance multiplier and the coolant (sink) temperature above ambient. The AI never
# issues a verdict: every point it proposes is simulated by the physics engine, and the deterministic checker
# remains the only source of PASS/FAIL. Everything here is seeded and deterministic (no random numbers).
AI_SPACE = dict(cool_scale=(0.5, 2.0), sink_offset_liquid=(2.0, 15.0))
AI_THRESHOLD_C = 60.0 - MARGIN_K          # 57 C = 60 C cell limit - 3 K margin, the MARGINAL line for R4

def ai_t40(cfg, cool_scale, sink_offset, mission=None):
    """Physics engine: hot-cell peak on the 40 C mission with the two cooling knobs overridden."""
    keep = dict(P)
    P["cool_scale"], P["sink_offset_liquid"] = cool_scale, sink_offset
    try:
        d = build(cfg, mission); mp = mission_profile(d["mission"])
        r = sim(d, mp, 40.0, dt=0.5)
    finally:
        P.clear(); P.update(keep)
    return r["Thot_max"]

def _cholesky(A):
    n = len(A); L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = A[i][j]
            for k in range(j): s -= L[i][k] * L[j][k]
            if i == j:
                if s <= 0.0: raise ValueError("matrix not positive definite")
                L[i][i] = math.sqrt(s)
            else:
                L[i][j] = s / L[j][j]
    return L

def _chol_solve(L, b):
    n = len(L); y = [0.0] * n
    for i in range(n):
        s = b[i]
        for k in range(i): s -= L[i][k] * y[k]
        y[i] = s / L[i][i]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        s = y[i]
        for k in range(i + 1, n): s -= L[k][i] * x[k]
        x[i] = s / L[i][i]
    return x

GP_LENGTHS = (0.15, 0.25, 0.4, 0.6, 1.0)   # candidate length-scales on inputs scaled to 0..1

def gp_fit(X, y):
    """Fit a zero-mean-after-centring GP with a squared-exponential kernel, one length-scale per input.
    Length-scales are chosen from GP_LENGTHS by maximum log marginal likelihood (grid search, so the
    fit is deterministic and identical in Python and JavaScript)."""
    n = len(X); mu = sum(y) / n
    var = sum((v - mu) ** 2 for v in y) / n
    sf2 = max(var, 1e-6); sn2 = 1e-4 * sf2 + 1e-8
    yc = [v - mu for v in y]
    best = None
    for l1 in GP_LENGTHS:
        for l2 in GP_LENGTHS:
            K = [[sf2 * math.exp(-0.5 * (((X[i][0] - X[j][0]) / l1) ** 2 + ((X[i][1] - X[j][1]) / l2) ** 2))
                  + (sn2 if i == j else 0.0) for j in range(n)] for i in range(n)]
            try:
                L = _cholesky(K)
            except ValueError:
                continue
            a = _chol_solve(L, yc)
            lml = -0.5 * sum(yc[i] * a[i] for i in range(n)) - sum(math.log(L[i][i]) for i in range(n))
            if best is None or lml > best[0]:
                best = (lml, l1, l2, L, a)
    lml, l1, l2, L, a = best
    return dict(X=[list(x) for x in X], mu=mu, sf2=sf2, sn2=sn2, l=(l1, l2), L=L, alpha=a, lml=lml)

def gp_predict(g, x):
    l1, l2 = g["l"]
    k = [g["sf2"] * math.exp(-0.5 * (((x[0] - xi[0]) / l1) ** 2 + ((x[1] - xi[1]) / l2) ** 2)) for xi in g["X"]]
    m = g["mu"] + sum(k[i] * g["alpha"][i] for i in range(len(k)))
    n = len(k); v = [0.0] * n
    for i in range(n):          # forward solve L v = k
        s = k[i]
        for j in range(i): s -= g["L"][i][j] * v[j]
        v[i] = s / g["L"][i][i]
    s2 = max(g["sf2"] - sum(t * t for t in v), 1e-12)
    return m, math.sqrt(s2)

def _ai_unscale(u):
    (a0, a1), (b0, b1) = AI_SPACE["cool_scale"], AI_SPACE["sink_offset_liquid"]
    return a0 + u[0] * (a1 - a0), b0 + u[1] * (b1 - b0)

def ai_copilot(cfg, n_iter=16, grid=31, h=AI_THRESHOLD_C, mission=None, truth_grid=0):
    """Active-learning loop. Starts from 5 fixed points (4 corners + centre), then n_iter times: fit the GP,
    score every candidate on a grid x grid lattice with the straddle rule 1.96*sigma - |mu - h|, simulate the
    best unsampled candidate with the physics engine, add it. Returns every sample, the final GP map and,
    if truth_grid > 0, a check of the GP's safe/unsafe call against a full physics sweep."""
    U = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0), (0.5, 0.5)]
    y = [ai_t40(cfg, *_ai_unscale(u), mission) for u in U]
    cand = [(i / (grid - 1), j / (grid - 1)) for i in range(grid) for j in range(grid)]
    history = []
    for it in range(n_iter):
        g = gp_fit(U, y)
        best, bu = None, None
        taken = set(U)
        for u in cand:
            if u in taken: continue
            m, s = gp_predict(g, u)
            sc = 1.96 * s - abs(m - h)
            if best is None or sc > best:
                best, bu = sc, u
        t = ai_t40(cfg, *_ai_unscale(bu), mission)
        history.append(dict(iter=it + 1, u=list(bu), x=list(_ai_unscale(bu)), score=best, T40=t))
        U.append(bu); y.append(t)
    g = gp_fit(U, y)
    gmap = []
    for u in cand:
        m, s = gp_predict(g, u)
        gmap.append([u[0], u[1], m, s])
    # engineering read-out: at nominal cooling (cool_scale 1.0), the warmest coolant the GP says still keeps 3 K
    a0, a1 = AI_SPACE["cool_scale"]; u1 = (1.0 - a0) / (a1 - a0)
    lim = None
    for j in range(401):
        v = j / 400
        if gp_predict(g, (u1, v))[0] <= h: lim = _ai_unscale((u1, v))[1]
        else: break
    # supplier spec: for each coolant offset, the smallest cooling multiplier the GP says keeps the 3 K margin
    (b0, b1) = AI_SPACE["sink_offset_liquid"]
    spec = []
    for so in (3.0, 5.0, 7.0, 10.0, 15.0):
        v = (so - b0) / (b1 - b0); need = None
        for i in range(401):
            u = i / 400
            if gp_predict(g, (u, v))[0] <= h: need = _ai_unscale((u, v))[0]; break
        spec.append(dict(sink_offset_K=so, min_cool_scale=need))
    out = dict(space=AI_SPACE, threshold_C=h, n_physics_runs=len(U), supplier_spec=spec, samples=[dict(u=list(u), x=list(_ai_unscale(u)), T40=t)
               for u, t in zip(U, y)], history=history, lengths=list(g["l"]), lml=g["lml"], grid=grid, map=gmap,
               max_sink_offset_at_nominal_cooling=lim)
    if truth_grid:
        agree, n, se = 0, 0, 0.0
        for i in range(truth_grid):
            for j in range(truth_grid):
                u = (i / (truth_grid - 1), j / (truth_grid - 1))
                t = ai_t40(cfg, *_ai_unscale(u), mission)
                m, _ = gp_predict(g, u)
                agree += (t <= h) == (m <= h); n += 1; se += (t - m) ** 2
        out["validation"] = dict(grid=truth_grid, physics_runs=n, safe_call_agreement=agree / n, rmse_C=math.sqrt(se / n))
    return out

# ---- automatic design search: every combination, then the trade-off front --------------------------------
SEARCH_CELLS = ["Molicel P28A", "Molicel P42A", "Samsung 30Q", "Samsung 40T"]   # the 4 NMC cells of every published search
SEARCH_SPACE = dict(cell=list(SEARCH_CELLS), NP=[3, 4, 5, 6], busbar=["Ni", "CuNi"], cooling=["air", "pcm", "liquid", "hbtms", "hbtms47"],
                    bal=["passive", "active"], bms=["standard", "lowloss"])
def quick_eval(cfg, mission=None, REQ=None):
    REQ = REQ or DEFAULT_REQ
    d = build(cfg, mission); mp = mission_profile(d["mission"])
    r = dict(config=cfg, label=label(cfg))
    r["mission25"], r["mission40"] = sim(d, mp, 25.0, dt=0.5), sim(d, mp, 40.0, dt=0.5)
    r["mission25_eol"] = sim(d, mp, 25.0, dt=0.5, eol=True)
    r["derate40_3K"] = float("nan")
    r["charge1c"], r["charge1c_hot"] = charge(d, 1.0), charge(d, 1.0, T_DESIGN_HOT)
    r["bom"], r["geom"] = bom(d), geometry(d)
    r["verdicts"] = verdicts(d, r, REQ)
    lv = {v[0]: v[2] for v in r["verdicts"]}
    r["n_fail"] = sum(1 for k, v in lv.items() if v == "FAIL" and k != "C10")
    r["n_warn"] = sum(1 for v in lv.values() if v == "WARN")
    r["margin40"] = d["T_MAX"] - r["mission40"]["Thot_max"] if r["mission40"]["t60"] is None else 0.0
    return r

def design_search(NS=4, mission=None):
    import itertools
    S = SEARCH_SPACE; rows = []
    for cell, NP, bus, cool, bal, bms in itertools.product(S["cell"], S["NP"], S["busbar"], S["cooling"], S["bal"], S["bms"]):
        cfg = dict(cell=cell, NS=NS, NP=NP, busbar=bus, cooling=cool, bal=bal, bms=bms)
        r = quick_eval(cfg, mission)
        rows.append(dict(cfg=cfg, fails=[v[0] for v in r["verdicts"] if v[2] == "FAIL" and v[0] != "C10"],
                         warns=[v[0] for v in r["verdicts"] if v[2] == "WARN"],
                         marg=[v[0] for v in r["verdicts"] if v[2] == "MARGINAL"], mass=r["bom"]["mass_module"], inr=r["bom"]["inr_module"],
                         vol=r["geom"]["volume_L"], Wh25=r["mission25"]["Wh"], margin40=r["margin40"], eolWh=r["mission25_eol"]["Wh"]))
    ok = [x for x in rows if not x["fails"]]
    clean = [x for x in ok if not x["warns"]]
    # n_clean (historical name) = no FAIL and no WARN. A MARGINAL thermal verdict is not a WARN, so "clean" designs can still be
    # thermally marginal; n_meet_every_target also excludes MARGINAL.
    all_targets = [x for x in clean if not x["marg"]]
    def dominated(a, pool):   # lower cost, lower mass, higher hot-day margin are all better
        return any(b is not a and b["inr"] <= a["inr"] and b["mass"] <= a["mass"] and b["margin40"] >= a["margin40"]
                   and (b["inr"] < a["inr"] or b["mass"] < a["mass"] or b["margin40"] > a["margin40"]) for b in pool)
    front = sorted([x for x in clean if not dominated(x, clean)], key=lambda z: z["inr"])
    fail_count = {}
    for x in rows:
        for f in x["fails"]: fail_count[f] = fail_count.get(f, 0) + 1
    return dict(n=len(rows), n_pass=len(ok), n_clean=len(clean), n_no_fail=len(ok), n_no_fail_no_warn=len(clean),
                n_meet_every_target=len(all_targets), front=front, fail_count=fail_count, rows=rows)

# ---- selected operating condition (ambient x battery age), the target finder and the two what-if actions ----------
# Same logic as targetFinder / missionOutcome / whatIfCurrent / whatIfCoolant in web/engine.js (test_parity_finder.js
# compares them). R11 stays defined at 25 C; an aged module at 40 C is an ADDITIONAL combined stress test.
AGES = {"new": "new cells", "eol": "end-of-life cells (80 % capacity, 1.5x resistance)"}
COOLANT_SUPPORTED_K = (2.0, 15.0)   # coolant offsets above ambient the project's own studies sweep

def condition_run(cfg, mission, amb, age, k=1.0, dt=0.25, trace=False):
    d = build(cfg, mission)
    return sim(d, mission_profile(d["mission"], k), amb, dt=dt, trace=trace, eol=(age == "eol"))

# ---- ONE duration / energy / temperature verdict contract (twin of verdictContract in web/engine.js) ----
# Thresholds inclusive (t >= R5_s, Wh >= R5_Wh, headroom >= head) with a 1e-9 guard only; reaching the ceiling at any step
# fails, and wins over a floor reached in the same step; early stops keep their actual time and energy.
# horizon "endurance" = full run to cutoff (historical verdict); "task" = the first R5_s seconds.
ENGINE_VERSION = "3.2.0"
HORIZONS = {"task": "First R5_s seconds (task window)", "endurance": "Full run to cutoff (endurance)"}
TOL = 1e-9

def verdict_contract(run, REQ, T_MAX, head=MARGIN_K, horizon="endurance"):
    REQ = REQ or DEFAULT_REQ
    dur_ok, en_ok, ceil_ok = run["t"] >= REQ["R5_s"] - TOL, run["Wh"] >= REQ["R5_Wh"] - TOL, run["t60"] is None
    h = T_MAX - run["Thot_max"]; head_ok = h >= head - TOL
    complete = dur_ok and en_ok and ceil_ok; meets = complete and head_ok
    limiting = ("thermal ceiling" if not ceil_ok else "duration" if not dur_ok else "energy" if not en_ok
                else "thermal headroom" if not head_ok else None)
    stop = {"hot-cell limit": "Thermal cutoff", "undervoltage cutoff": "Voltage cutoff",
            "capacity exhausted": "Capacity exhausted"}.get(run["reason"], "Task window ended" if horizon == "task" else "Profile ended")
    need = f"{REQ['R5_s']} s and {_num(REQ['R5_Wh'])} Wh"
    if not ceil_ok:
        code = "thermal_cutoff"
        text = (f"Thermal cutoff after {need}; the hot cell reached the ceiling, so the mission does not qualify"
                if dur_ok and en_ok else f"Thermal cutoff before {need}")
    elif not (dur_ok and en_ok): code, text = "short", f"{stop} before {need}"
    elif not head_ok: code, text = "marginal", "Meets minimum duration and energy, misses preferred thermal margin"
    else:
        code = "met"
        text = (f"Meets {need} with the preferred thermal margin in the task window" if horizon == "task"
                else f"{stop} after meeting the minimum mission")
    return dict(horizon=horizon, deadline_s=REQ["R5_s"], t=run["t"], Wh=run["Wh"], peak=run["Thot_max"], t_peak=run.get("t_peak"),
                Vmin=run["Vmin"], headroom=h, reason=run["reason"], duration_ok=dur_ok, energy_ok=en_ok, ceiling_ok=ceil_ok,
                headroom_ok=head_ok, complete=complete, meets=meets, limiting=limiting, code=code, text=text)

def mission_outcome(run, REQ, T_MAX, head=MARGIN_K):
    """Historical name and shape: the same contract, endurance horizon."""
    v = verdict_contract(run, REQ, T_MAX, head, "endurance")
    return dict(code=v["code"], complete=v["complete"], headroom=v["headroom"], text=v["text"])

def horizon_run(cfg, mission, amb, age, k=1.0, horizon="endurance", REQ=None, dt=0.25):
    REQ = REQ or DEFAULT_REQ; d = build(cfg, mission)
    kw = dict(dt=dt, eol=(age == "eol"), peak_time=True)
    if horizon == "task": kw["t_limit"] = REQ["R5_s"]
    return sim(d, mission_profile(d["mission"], k), amb, **kw)

def horizon_verdict(cfg, mission, REQ, amb, age, head=MARGIN_K, k=1.0, horizon="endurance"):
    REQ = REQ or DEFAULT_REQ; d = build(cfg, mission)
    return verdict_contract(horizon_run(cfg, mission, amb, age, k, horizon, REQ), REQ, d["T_MAX"], head, horizon)

def _num(x):
    return str(int(x)) if float(x).is_integer() else str(x)

# ---- two named verdicts and ONE qualification rule (mirror of engine.js; see the comment there) -------------------------
FIXED_SCOPE = ("Fixed reference conditions: R3 at 25 °C, R4 at 40 °C, R11 end of life at 25 °C; new cells otherwise; "
               "original mission current; full run to cutoff. R7 = module BOM <= budget (inclusive).")
QUAL_RULE = ("Qualifies = the selected mission meets duration, energy, thermal ceiling and preferred headroom AND no fixed design "
             "requirement FAILs (R7 budget included, inclusive; aggregate C10 not counted). Meets every target = qualifies AND no "
             "fixed WARN or MARGINAL.")
def fixed_from_verdicts(vs):
    rows = [dict(id=v[0], requirement=v[1], verdict=v[2], detail=v[3]) for v in vs if v[0] != "C10"]
    by = lambda c: [r["id"] for r in rows if r["verdict"] == c]
    fails, warns, marginal = by("FAIL"), by("WARN"), by("MARGINAL")
    return dict(scope=FIXED_SCOPE, rows=rows, fails=fails, warns=warns, marginal=marginal, no_fail=not fails,
                every_target=not fails and not warns and not marginal,
                code="fail" if fails else ("flags" if (warns or marginal) else "pass"))
def fixed_requirements(cfg, mission=None, REQ=None):
    r = evaluate("", cfg, mission, REQ or DEFAULT_REQ); f = fixed_from_verdicts(r["verdicts"])
    k = r.get("derate40_3K"); f["derate40_3K"] = k if (k is not None and math.isfinite(k)) else None
    return f
def qualification(mv, fx):
    mm = bool(mv["meets"]); q = mm and fx["no_fail"]
    blocked = ("selected mission and fixed requirement" if (not mm and not fx["no_fail"]) else
               "fixed requirement" if not fx["no_fail"] else "selected mission" if not mm else None)
    return dict(qualifies=q, every_target=q and fx["every_target"], mission_meets=mm, fixed_no_fail=fx["no_fail"],
                fixed_every_target=fx["every_target"], blocked_by=blocked, rule=QUAL_RULE)
def decision_verdict(s):
    q = s.get("req") or DEFAULT_REQ
    mv = horizon_verdict(s["cfg"], s["mission"], q, s["amb"], s["age"], s["head"], s["k"], s["horizon"])
    fx = fixed_requirements(s["cfg"], s["mission"], q)
    return dict(mission=mv, fixed=fx, qualification=qualification(mv, fx))

def _meets(run, REQ, T_MAX, head):
    return mission_outcome(run, REQ, T_MAX, head)["complete"] and T_MAX - run["Thot_max"] >= head - 1e-9

def what_if_current(cfg, mission, REQ, amb, age, head=MARGIN_K):
    REQ = REQ or DEFAULT_REQ; T = build(cfg, mission)["T_MAX"]
    ok = lambda k: _meets(condition_run(cfg, mission, amb, age, k), REQ, T, head)
    if ok(1.0): return dict(k=1.0, already=True)
    if not ok(0.05): return dict(k=None)
    lo, hi = 0.05, 1.0
    for _ in range(26):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return dict(k=lo, boundary=not ok(min(1.0, lo + 0.002)))

def with_coolant_offset(s_k, f):
    old = P["sink_offset_liquid"]; P["sink_offset_liquid"] = s_k
    try: return f()
    finally: P["sink_offset_liquid"] = old

def what_if_coolant(cfg, mission, REQ, amb, age, head=MARGIN_K):
    REQ = REQ or DEFAULT_REQ
    if not COOL[cfg["cooling"]].get("sink"): return dict(na=True)
    T = build(cfg, mission)["T_MAX"]; cur = P["sink_offset_liquid"]; LO, HI = COOLANT_SUPPORTED_K
    ok = lambda s_k: with_coolant_offset(s_k, lambda: _meets(condition_run(cfg, mission, amb, age, 1.0), REQ, T, head))
    if ok(cur): return dict(s=cur, cur=cur, already=True, supported=True)
    def bis(lo, hi):
        for _ in range(30):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if ok(mid) else (lo, mid)
        return lo
    if ok(LO): return dict(s=bis(LO, min(cur, HI)), cur=cur, supported=True)
    return dict(s=None, cur=cur, supported=False, extrapolated_s=bis(-30.0, LO) if ok(-30.0) else None)

def target_finder(NS, NPs, mission=None, REQ=None, amb=40.0, head=MARGIN_K, age="new", horizon="endurance"):
    """Python twin of targetFinder() in web/engine.js (the Studio's 'Find a design that meets my target')."""
    import itertools
    REQ = dict(REQ or DEFAULT_REQ); S = SEARCH_SPACE; eol = age == "eol"; rows = []; fail_count = {}
    task = horizon == "task"; lim = dict(t_limit=REQ["R5_s"]) if task else {}
    complete = lambda run: verdict_contract(run, REQ, 0.0, float("-inf"), horizon)["complete"]   # duration, energy, ceiling
    hard_of = lambda vs: [v[0] for v in vs if v[2] == "FAIL" and v[0] != "C10"]
    for cell, NP, bus, cool, bal, bms in itertools.product(SEARCH_CELLS, NPs, S["busbar"], S["cooling"], S["bal"], S["bms"]):
        cfg = dict(cell=cell, NS=NS, NP=NP, busbar=bus, cooling=cool, bal=bal, bms=bms)
        q = quick_eval(cfg, mission, REQ); fails = hard_of(q["verdicts"]); hard = [x for x in fails if x != "R7"]
        row = dict(cfg=cfg, inr=q["bom"]["inr_module"], mass=q["bom"]["mass_module"], fails=fails, hard=hard, over="R7" in fails,
                   head=None, done=False, t=0.0, nw=sum(1 for v in q["verdicts"] if v[2] in ("WARN", "MARGINAL")))
        for x in hard: fail_count[x] = fail_count.get(x, 0) + 1
        if not hard:
            d = build(cfg, mission)
            run = q["mission40"] if (amb == 40 and not eol and not task) else sim(d, mission_profile(d["mission"]), amb, dt=0.5, eol=eol, **lim)
            row["head"] = d["T_MAX"] - run["Thot_max"]; row["done"] = complete(run); row["t"] = run["t"]
        rows.append(row)
    def verify(row):
        r = evaluate("", row["cfg"], mission, REQ); d = build(row["cfg"], mission)
        run = sim(d, mission_profile(d["mission"]), amb, dt=0.25, eol=eol, **lim)
        return dict(r=r, d=d, run=run, fails=hard_of(r["verdicts"]), head=d["T_MAX"] - run["Thot_max"], done=complete(run))
    def apply(row, v):
        row.update(fails=v["fails"], hard=[x for x in v["fails"] if x != "R7"], over="R7" in v["fails"], head=v["head"], done=v["done"], t=v["run"]["t"])
    for row in rows:
        if row["head"] is not None and abs(row["head"] - head) <= 0.1 and not row["over"]: apply(row, verify(row))
    ok = lambda r: not r["fails"] and r["done"] and r["head"] >= head - 1e-9
    def pack(row, v):
        cnt = dict(PASS=0, MARGINAL=0, WARN=0, FAIL=0)
        for x in v["r"]["verdicts"]:
            if x[0] != "C10": cnt[x[2]] += 1
        oc = verdict_contract(v["run"], REQ, v["d"]["T_MAX"], head, horizon)
        b = v["r"]["bom"]
        return dict(cfg=row["cfg"], label=label(row["cfg"]), inr=b["inr_module"], inr_system=b["inr_system"], mass_g=b["mass_module"],
                    mass_system_g=b["mass_system"], vol=v["r"]["geom"]["volume_L"], peak=v["run"]["Thot_max"], head=v["head"], t=v["run"]["t"],
                    Wh=v["run"]["Wh"], reason=v["run"]["reason"], done=v["done"], T_MAX=v["d"]["T_MAX"], cnt=cnt,
                    warns=[x[0] for x in v["r"]["verdicts"] if x[2] == "WARN"], marginal=[x[0] for x in v["r"]["verdicts"] if x[2] == "MARGINAL"],
                    fails=v["fails"], outcome=oc["code"], outcome_text=oc["text"])
    import functools
    def cmp_cost(a, b):
        return (a["inr"] - b["inr"]) or (b["head"] - a["head"]) or (a["mass"] - b["mass"])
    winner = nearest = cheapest_hard = None
    for row in sorted([r for r in rows if ok(r)], key=functools.cmp_to_key(cmp_cost)):
        v = verify(row); apply(row, v)
        if ok(row): winner = pack(row, v); break
    if winner is None:
        def cmp_near(a, b):
            c = int(b["done"]) - int(a["done"])
            if c: return c
            if not a["done"] and abs(b["t"] - a["t"]) > 0.5: return b["t"] - a["t"]
            if abs(b["head"] - a["head"]) > 0.005: return b["head"] - a["head"]
            return (a["nw"] - b["nw"]) or (a["inr"] - b["inr"])
        pool = sorted([r for r in rows if not r["fails"]], key=functools.cmp_to_key(cmp_near))
        for row in pool[:12]:
            v = verify(row); apply(row, v)
            if not v["fails"]: nearest = pack(row, v); break
        if nearest is None:
            few = sorted(rows, key=lambda a: (len(a["hard"]), a["inr"]))
            if few: v = verify(few[0]); nearest = pack(few[0], v); nearest["fewest"] = True
        hp = sorted([r for r in rows if not r["hard"]], key=lambda a: a["inr"])
        if hp: v = verify(hp[0]); cheapest_hard = pack(hp[0], v)
    return dict(age=age, amb=amb, head=head, horizon=horizon, n=len(rows), nBudget=sum(1 for r in rows if not r["over"]),
                nHardOk=sum(1 for r in rows if not r["hard"]), nBoth=sum(1 for r in rows if not r["fails"]),
                nComplete=sum(1 for r in rows if not r["fails"] and r["done"]), nQual=sum(1 for r in rows if ok(r)),
                winner=winner, nearest=nearest, cheapestHard=cheapest_hard, failCount=fail_count,
                nHardFail=sum(1 for r in rows if r["hard"]))

# ---- Round-2 final: current range, cost boundary, smallest change, assumption crossing, design delta, scenario payload ----
# Python twins of the same-named functions in web/engine.js (web/test_parity_decision.js compares them).
import functools as _ft

def _kr(x): return math.floor(x * 1e6 + 0.5) / 1e6

def current_range(cfg, mission, REQ, amb, age, head=MARGIN_K, horizon="task", lo=0.30, hi=1.00, step=0.01, tol=0.0005, dt=0.25, app_min=None):
    """Mission-current scales (k x burst and base) that meet the battery-model targets. Scan, then bisect every edge.
    Zero, one or several intervals; each edge names the constraint that binds there. k != 1 is a revised mission."""
    REQ = REQ or DEFAULT_REQ
    d = build(cfg, mission); T = d["T_MAX"]; m = d["mission"]; eol = age == "eol"; cache = {}
    def ev(k):
        k = _kr(k)
        if k in cache: return cache[k]
        kw = dict(dt=dt, eol=eol, peak_time=True)
        if horizon == "task": kw["t_limit"] = REQ["R5_s"]
        v = verdict_contract(sim(d, mission_profile(m, k), amb, **kw), REQ, T, head, horizon)
        p = dict(k=k, burst_A=_kr(k * m["burst"]), base_A=_kr(k * m["base"]), t=v["t"], Wh=v["Wh"], peak=v["peak"], t_peak=v["t_peak"],
                 headroom=v["headroom"], reason=v["reason"], ok=v["meets"], limiting=v["limiting"], code=v["code"])
        cache[k] = p; return p
    n = int(math.floor((hi - lo) / step + 0.5)); pts = [ev(lo + i * step) for i in range(n + 1)]
    def edge(a, b):
        x, y = a["k"], b["k"]
        while y - x > tol:
            mid = (x + y) / 2
            if ev(mid)["ok"] == a["ok"]: x = mid
            else: y = mid
        return (_kr(x), ev(y)) if a["ok"] else (_kr(y), ev(x))
    intervals = []; cur = None
    for i, p in enumerate(pts):
        prev = pts[i - 1] if i else None
        if p["ok"] and cur is None:
            if prev is not None: k0, bad = edge(prev, p); cur = dict(lo=k0, lo_binding=bad["limiting"])
            else: cur = dict(lo=p["k"], lo_binding="scan limit")
        if not p["ok"] and cur is not None:
            k1, bad = edge(prev, p); cur["hi"] = k1; cur["hi_binding"] = bad["limiting"]; intervals.append(cur); cur = None
    if cur is not None: cur["hi"] = pts[-1]["k"]; cur["hi_binding"] = "scan limit"; intervals.append(cur)
    for iv in intervals: iv["at_lo"] = ev(iv["lo"]); iv["at_hi"] = ev(iv["hi"]); iv["width"] = _kr(iv["hi"] - iv["lo"])
    orig = ev(1.0)
    return dict(horizon=horizon, deadline_s=REQ["R5_s"], amb=amb, age=age, head=head, T_MAX=T, energy_floor_Wh=REQ["R5_Wh"],
                headroom_ceiling_C=T - head, mission=dict(m), scan=dict(lo=lo, hi=hi, step=step, refine_tol=tol, dt=dt), points=pts,
                intervals=intervals, n_intervals=len(intervals), original=orig, original_ok=orig["ok"], binding_at_original=orig["limiting"],
                application_min_current=app_min,
                note="Any current other than 100 % is a revised mission. The minimum current the application needs is not known to the model unless the owner supplies it.")

def cost_scope(cfg, mission=None):
    b = bom(build(cfg, mission)); loop = [x for x in b["items"] if x["vehicle_side"]]
    return dict(module=dict(inr=b["inr_module"], g=b["mass_module"]), installed=dict(inr=b["inr_system"], g=b["mass_system"]),
                loop=dict(inr=b["inr_system"] - b["inr_module"], g=b["mass_system"] - b["mass_module"],
                          items=[dict(item=x["item"], inr=x["inr"], g=x["g"]) for x in loop]),
                has_loop=bool(loop),
                host=dict(inr=b["inr_module"], g=b["mass_module"], assumed_capability="coolant held at the modelled offset above ambient (ASM, 5 C nominal)",
                          incremental_cost="unknown", parasitic_power="unknown"))

def _alt_cmp(a, b):
    for x in (a["extra"] - b["extra"], b["head"] - a["head"], a["mass"] - b["mass"]):
        if x: return -1 if x < 0 else 1
    return -1 if a["label"] < b["label"] else (1 if a["label"] > b["label"] else 0)
CFG_KEYS = ["cell", "NP", "busbar", "cooling", "bal", "bms"]
def _cfg_key(c): return "|".join(str(c[k]) for k in CFG_KEYS) + "|" + str(c["NS"])

def smallest_change(anchor, mission, REQ, amb, age, head=MARGIN_K, locks=(), scope="module", max_extra=None, horizon="endurance", space=None):
    """'What is the smallest change that meets my original mission?' Twin of smallestChange() in web/engine.js."""
    REQ = REQ or DEFAULT_REQ; locks = list(locks)
    S = dict(SEARCH_SPACE, cell=list(SEARCH_CELLS)); S.update(space or {})
    eol = age == "eol"; lim = dict(t_limit=REQ["R5_s"]) if horizon == "task" else {}
    cost_of = lambda b: b["inr_system"] if scope == "installed" else b["inr_module"]
    A = dict(dict(bms="standard"), **anchor); a_cost = cost_of(bom(build(A, mission))); memo = {}
    def screen(cfg):
        key = _cfg_key(cfg)
        if key in memo: return memo[key]
        q = quick_eval(cfg, mission, REQ); d = build(cfg, mission)
        fails = [v[0] for v in q["verdicts"] if v[2] == "FAIL" and v[0] != "C10"]
        v = verdict_contract(sim(d, mission_profile(d["mission"]), amb, dt=0.5, eol=eol, **lim), REQ, d["T_MAX"], head, horizon)
        x = dict(cfg=cfg, label=label(cfg), inr=q["bom"]["inr_module"], inr_system=q["bom"]["inr_system"], mass=q["bom"]["mass_module"],
                 extra=cost_of(q["bom"]) - a_cost, fails=fails, nw=sum(1 for y in q["verdicts"] if y[2] == "WARN"), head=v["headroom"], v=v, fine=False)
        memo[key] = x; return x
    def verify(x):
        if x["fine"]: return x
        r = evaluate("", x["cfg"], mission, REQ); d = build(x["cfg"], mission)
        run = sim(d, mission_profile(d["mission"]), amb, dt=0.25, eol=eol, peak_time=True, **lim)
        x["fails"] = [v[0] for v in r["verdicts"] if v[2] == "FAIL" and v[0] != "C10"]
        x["v"] = verdict_contract(run, REQ, d["T_MAX"], head, horizon); x["head"] = x["v"]["headroom"]; x["fine"] = True; return x
    cap_ok = lambda x: max_extra is None or x["extra"] <= max_extra + TOL
    qual = lambda x: not x["fails"] and x["v"]["meets"] and cap_ok(x)
    def shortfall(x):
        if x["fails"] == ["R7"]: return dict(what="module budget (R7)", value=x["inr"] - REQ["R7_inr"], unit="INR")
        if x["fails"]: return dict(what="rule FAIL", value=", ".join(x["fails"]))
        if not cap_ok(x): return dict(what="incremental cost over cap", value=x["extra"] - max_extra, unit="INR")
        v = x["v"]
        if not v["ceiling_ok"]: return dict(what="reaches the hot-cell ceiling", value=v["t"], unit="s")
        if not v["duration_ok"]: return dict(what="duration", value=REQ["R5_s"] - v["t"], unit="s")
        if not v["energy_ok"]: return dict(what="energy", value=REQ["R5_Wh"] - v["Wh"], unit="Wh")
        if not v["headroom_ok"]: return dict(what="thermal headroom", value=head - v["headroom"], unit="C")
        return None
    def pub(x):
        return dict(cfg=x["cfg"], label=x["label"], changed=[dict(input=k, **{"from": A[k]}, to=x["cfg"][k]) for k in CFG_KEYS if x["cfg"][k] != A[k]],
                    inr=x["inr"], inr_system=x["inr_system"], mass_g=x["mass"], extra_inr=x["extra"], scope=scope, fails=x["fails"],
                    peak=x["v"]["peak"], headroom=x["head"], t=x["v"]["t"], Wh=x["v"]["Wh"], outcome=x["v"]["code"], outcome_text=x["v"]["text"],
                    limiting=", ".join(x["fails"]) if x["fails"] else x["v"]["limiting"], warnings=x["nw"], within_cap=cap_ok(x), shortfall=shortfall(x))
    anchor_x = verify(screen(A))
    singles = []
    for k in CFG_KEYS:
        if k in locks: continue
        for val in S[k]:
            if val == A[k]: continue
            singles.append(screen(dict(A, **{k: val})))
    for x in singles:
        if not x["fails"] and x["v"]["complete"] and abs(x["head"] - head) <= 0.15: verify(x)
    single_q = sorted([x for x in [verify(y) for y in singles if qual(y)] if qual(x)], key=_ft.cmp_to_key(_alt_cmp))
    allx = []
    for cell in S["cell"]:
        for NP in S["NP"]:
            for bus in S["busbar"]:
                for cool in S["cooling"]:
                    for bal in S["bal"]:
                        for bms in S["bms"]:
                            c = dict(cell=cell, NS=A["NS"], NP=NP, busbar=bus, cooling=cool, bal=bal, bms=bms)
                            if any(c[k] != A[k] for k in locks): continue
                            allx.append(screen(c))
    for x in allx:
        if not x["fails"] and x["v"]["complete"] and abs(x["head"] - head) <= 0.15: verify(x)
    best = None
    for x in sorted([y for y in allx if qual(y)], key=_ft.cmp_to_key(_alt_cmp)):
        verify(x)
        if qual(x): best = x; break
    nearest = []
    if best is None:
        def cmp_near(a, b):
            c = int(bool(a["fails"])) - int(bool(b["fails"]))   # within budget (no FAIL at all) first, as in the finder
            if c: return c
            c = int(b["v"]["complete"]) - int(a["v"]["complete"])
            if c: return c
            if not a["v"]["complete"] and abs(b["v"]["t"] - a["v"]["t"]) > 0.5: return -1 if b["v"]["t"] - a["v"]["t"] < 0 else 1
            if abs(b["head"] - a["head"]) > 0.005: return -1 if b["head"] - a["head"] < 0 else 1
            if a["nw"] != b["nw"]: return -1 if a["nw"] < b["nw"] else 1
            return _alt_cmp(a, b)
        pool = sorted([x for x in allx if _cfg_key(x["cfg"]) != _cfg_key(A) and not [f for f in x["fails"] if f != "R7"]], key=_ft.cmp_to_key(cmp_near))
        nearest = [pub(verify(x)) for x in pool[:2]]
    revised = None if anchor_x["v"]["meets"] else current_range(A, mission, REQ, amb, age, head, horizon, step=0.02)
    rp = revised["intervals"][-1] if revised and revised["intervals"] else None
    return dict(anchor=pub(anchor_x), anchor_meets=qual(anchor_x), locks=locks, scope=scope, max_extra_inr=max_extra, horizon=horizon, amb=amb, age=age,
                head=head, singles_checked=len(singles), singles=[pub(x) for x in single_q], searched=len(allx),
                least_cost=pub(best) if best else None, nearest=nearest,
                revised_mission=(dict(label="Revised mission (not a design fix)", k=rp["hi"], burst_A=rp["at_hi"]["burst_A"], base_A=rp["at_hi"]["base_A"],
                                      interval=[rp["lo"], rp["hi"]], Wh=rp["at_hi"]["Wh"], peak=rp["at_hi"]["peak"], headroom=rp["at_hi"]["headroom"]) if rp else None),
                cooling_upgrade="Better coolant than modelled is not counted: its cost is unknown, so it is never a budget-feasible fix.",
                tie_break="incremental cost, then headroom (higher first), then module mass, then label; nearest alternatives: completes first, then headroom (ties within 0.005 C to fewer warnings), then the same order")

def assumption_crossing(cfg, mission, REQ, amb, age, head=MARGIN_K, horizon="endurance", k=1.0, step=0.5):
    """'Which assumption would change this decision?' for the coolant rise above ambient. Twin of assumptionCrossing()."""
    REQ = REQ or DEFAULT_REQ
    if not COOL[cfg["cooling"]].get("sink"):
        return dict(na=True, reason="This design has no coolant loop; the coolant assumption does not apply.")
    LO, HI = COOLANT_SUPPORTED_K; assumed = P["sink_offset_liquid"]; d = build(cfg, mission)
    at = lambda s_k: with_coolant_offset(s_k, lambda: verdict_contract(horizon_run(cfg, mission, amb, age, k, horizon, REQ), REQ, d["T_MAX"], head, horizon))
    brief = lambda s_k, v: dict(offset_K=_kr(s_k), meets=v["meets"], code=v["code"], peak=v["peak"], headroom=v["headroom"], t=v["t"], Wh=v["Wh"], limiting=v["limiting"])
    grid = []; s_k = LO
    while s_k <= HI + 1e-9: grid.append(brief(s_k, at(s_k))); s_k += step
    crossings = []
    for i in range(1, len(grid)):
        if grid[i]["meets"] != grid[i - 1]["meets"]:
            x, y, mx = grid[i - 1]["offset_K"], grid[i]["offset_K"], grid[i - 1]["meets"]
            for _ in range(30):
                mid = (x + y) / 2
                if at(mid)["meets"] == mx: x = mid
                else: y = mid
            c = (x + y) / 2; e = 0.25
            crossings.append(dict(offset_K=_kr(c), below=brief(max(LO, c - e), at(max(LO, c - e))), above=brief(min(HI, c + e), at(min(HI, c + e)))))
    at_assumed = brief(assumed, at(assumed)); h = 0.1
    dpeak = (at(assumed + h)["peak"] - at(assumed - h)["peak"]) / (2 * h)
    status = ("crossing in supported range" if crossings else "meets across the supported range" if all(g["meets"] for g in grid)
              else "no supported solution" if not any(g["meets"] for g in grid) else "inconclusive")
    return dict(assumption="coolant temperature rise above ambient", unit="K", tag="ASM", assumed_K=assumed, supported_K=[LO, HI],
                at_assumed=at_assumed, crossings=crossings, status=status, dpeak_doffset=dpeak, horizon=horizon, k=k, age=age, amb=amb, head=head, cfg=dict(cfg))

def design_delta(cfg_a, cfg_b, mission, REQ, amb, age, head=MARGIN_K, k=1.0, horizon="endurance"):
    REQ = REQ or DEFAULT_REQ
    def one(c):
        r = evaluate("", c, mission, REQ); v = horizon_verdict(c, mission, REQ, amb, age, head, k, horizon)
        return dict(cfg=c, label=label(c), inr=r["bom"]["inr_module"], inr_system=r["bom"]["inr_system"], mass_g=r["bom"]["mass_module"],
                    peak=v["peak"], headroom=v["headroom"], t=v["t"], Wh=v["Wh"], outcome=v["code"], outcome_text=v["text"], meets=v["meets"],
                    verdicts={x[0]: x[2] for x in r["verdicts"] if x[0] != "C10"})
    a, b = one(cfg_a), one(cfg_b)
    return dict(a=a, b=b, changed=[x for x in CFG_KEYS if cfg_a.get(x) != cfg_b.get(x)], d_inr=b["inr"] - a["inr"], d_inr_system=b["inr_system"] - a["inr_system"],
                d_mass_g=b["mass_g"] - a["mass_g"], d_peak=b["peak"] - a["peak"], d_headroom=b["headroom"] - a["headroom"],
                status_changes=[dict(rule=x, **{"from": a["verdicts"][x]}, to=b["verdicts"][x]) for x in a["verdicts"] if a["verdicts"][x] != b["verdicts"].get(x)],
                verdict_changed=a["outcome"] != b["outcome"])

SCENARIO_VERSION = 2
def _cnum(x):
    s = ("%.6f" % (math.floor(float(x) * 1e6 + 0.5) / 1e6)).rstrip("0").rstrip(".")
    return "0" if s == "-0" else s
def scenario_canonical(s):
    c, m, q = s["cfg"], s["mission"], s["req"]
    js = lambda x: json.dumps(x)
    val = lambda x: _cnum(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else js(x)
    parts = [("v", str(SCENARIO_VERSION)), ("product", js(s["product"])),
             ("cfg", "{" + ",".join(js(k) + ":" + val(c[k]) for k in ("cell", "NS", "NP", "busbar", "cooling", "bal", "bms")) + "}"),
             ("mission", "{" + ",".join(js(k) + ":" + _cnum(m[k]) for k in ("burst", "base", "burst_s", "period_s")) + "}"),
             ("req", "{" + ",".join(js(k) + ":" + _cnum(q[k]) for k in ("R5_s", "R5_Wh", "R6_kg", "R7_inr", "R8_h", "R12_L")) + "}"),
             ("amb", _cnum(s["amb"])), ("age", js(s["age"])), ("horizon", js(s["horizon"])), ("k", _cnum(s["k"])), ("head", _cnum(s["head"])), ("scope", js(s["scope"]))]
    return "{" + ",".join(js(k) + ":" + v for k, v in parts) + "}"
def scenario_id(s):
    h = 0x811c9dc5
    for ch in scenario_canonical(s):
        h ^= ord(ch); h = (h * 0x01000193) & 0xFFFFFFFF
    return "S2-%08x" % h

# Review constraints are not part of the simulation; the review ID covers scenario + constraints (mirror of engine.js).
REVIEW_LOCKS = ["cell", "NP", "busbar", "cooling", "bal", "bms"]
def review_normalize(r):
    r = r or {}
    def num(x):
        try:
            if x is None or x == "": return None
            x = float(x); return x if math.isfinite(x) and x >= 0 else None
        except (TypeError, ValueError): return None
    return dict(locks=[k for k in REVIEW_LOCKS if k in (r.get("locks") or [])], max_extra_inr=num(r.get("max_extra_inr")),
                search_scope="installed" if r.get("search_scope") == "installed" else "module",
                installed_budget_inr=num(r.get("installed_budget_inr")), app_min_burst_A=num(r.get("app_min_burst_A")))
def review_canonical(r):
    r = review_normalize(r); n = lambda x: "null" if x is None else _cnum(x); js = json.dumps
    parts = [("locks", "[" + ",".join(js(k) for k in r["locks"]) + "]"), ("max_extra_inr", n(r["max_extra_inr"])), ("search_scope", js(r["search_scope"])),
             ("installed_budget_inr", n(r["installed_budget_inr"])), ("app_min_burst_A", n(r["app_min_burst_A"]))]
    return "{" + ",".join(js(k) + ":" + v for k, v in parts) + "}"
def review_id(s, r):
    h = 0x811c9dc5
    for ch in scenario_canonical(s) + "|" + review_canonical(r):
        h ^= ord(ch); h = (h * 0x01000193) & 0xFFFFFFFF
    return "R2-%08x" % h

# ---- markdown tables for the design document ----------------------------------------------------------
def tables_md(res, extra):
    n = list(res)
    L = []
    row = lambda name, f: L.append(f"| {name} | " + " | ".join(f(res[k]) for k in n) + " |")
    L.append("| | " + " | ".join(n) + " |"); L.append("|---" * (len(n) + 1) + "|")
    row("25 C: run time", lambda r: f"{r['mission25']['t']:.0f} s")
    row("Stopped by", lambda r: r["mission25"]["reason"])
    row("Energy delivered", lambda r: f"{r['mission25']['Wh']:.0f} Wh")
    row("Hot cell, maximum", lambda r: f"{r['mission25']['Thot_max']:.1f} C")
    row("First above derate line", lambda r: f"{r['mission25']['t55']:.0f} s" if r['mission25']['t55'] else "never")
    row("40 C: run time", lambda r: f"{r['mission40']['t']:.0f} s")
    row("40 C: energy", lambda r: f"{r['mission40']['Wh']:.0f} Wh")
    row("40 C: stopped by", lambda r: r["mission40"]["reason"])
    row("End of life, 25 C: run time", lambda r: f"{r['mission25_eol']['t']:.0f} s")
    row("End of life: energy", lambda r: f"{r['mission25_eol']['Wh']:.0f} Wh")
    row("End of life: hot cell", lambda r: f"{r['mission25_eol']['Thot_max']:.1f} C")
    row("k at 40 C, below limit", lambda r: f"{r['derate40']:.2f}")
    row("k at 40 C, 3 K margin", lambda r: f"{r['derate40_3K']:.2f}")
    row("Max constant current 25 C", lambda r: f"{r['imax25']:.0f} A")
    row("Max constant current 40 C", lambda r: f"{r['imax40']:.0f} A")
    row("P1 140 A: time / energy", lambda r: f"{r['peak25']['t']:.0f} s / {r['peak25']['Wh']:.0f} Wh")
    row("Current factor (p95)", lambda r: f"{r['current_factor']:.3f}")
    row("Charge 1C", lambda r: f"{r['charge1c']['hours']:.2f} h")
    row("2C CC rise", lambda r: f"{r['charge2c']['dT_cc']:.1f} K")
    row("Hot cell end of 1C CC at 40 C", lambda r: f"{r['charge1c_hot']['Thot_end']:.1f} C")
    row("Balance 5 %", lambda r: f"{r['bal']['hours']:.2f} h")
    row("Module mass", lambda r: f"{r['bom']['mass_module']} g")
    row("Module cost", lambda r: f"₹{r['bom']['inr_module']:,}")
    row("Envelope", lambda r: f"{r['geom']['L_mm']:.1f} x {r['geom']['W_mm']:.1f} x {r['geom']['H_mm']:.1f} mm")
    row("Volume", lambda r: f"{r['geom']['volume_L']:.2f} L")
    row("Wh/kg, Wh/L (nominal)", lambda r: f"{r['Wh_per_kg']:.0f}, {r['geom']['Wh_per_L']:.0f}")
    row("Ageing index", lambda r: f"{r['ageing_index']:.2f}" + ("" if r["ageing_comparable"] else "*"))
    L.append("\nVerdicts\n")
    ids = [v[0] for v in res[n[0]]["verdicts"]]
    allids = []
    for k in n:
        for v in res[k]["verdicts"]:
            if v[0] not in allids: allids.append(v[0])
    L.append("| Check | " + " | ".join(n) + " |"); L.append("|---" * (len(n) + 1) + "|")
    for i in allids:
        cells = []
        for k in n:
            m = [v for v in res[k]["verdicts"] if v[0] == i]
            cells.append(m[0][2] if m else "n/a")
        L.append(f"| {i} | " + " | ".join(cells) + " |")
    return "\n".join(L) + "\n\n```\n" + json.dumps(extra, indent=1) + "\n```\n"

def main():
    ap = argparse.ArgumentParser(description="BESS-Twin engine")
    ap.add_argument("calib", nargs="?", help="calibration JSON from calibrate.py")
    ap.add_argument("--config", help="design file: {mission, requirements, designs: {name: cfg}}")
    ap.add_argument("--out", default="results.json")
    ap.add_argument("--tables", default="results_tables.md")
    ap.add_argument("--fast", action="store_true", help="skip derate, constant-current and sensitivity sweeps")
    ap.add_argument("--evidence", action="store_true", help="model against the P28A specification and independent tests")
    ap.add_argument("--uq", metavar="DESIGN", help="uncertainty propagation for one design name (300 samples)")
    ap.add_argument("--uq-lit-conservative", metavar="DESIGN",
                     help="same as --uq, but with the sink-offset range widened to the literature-sourced "
                          "3-15 K bound (UQ_RANGES_LIT_CONSERVATIVE) instead of the original 3-7 K guess")
    ap.add_argument("--search", action="store_true", help="search every cell x NP x busbar x cooling x balancing x BMS combination")
    ap.add_argument("--ai", metavar="DESIGN", help="AI co-pilot: GP surrogate + active learning of the safe cooling region "
                    "for one design, validated against a 21 x 21 physics sweep")
    ap.add_argument("--climate", metavar="DESIGN", help="India climate check + BPAN-ready passport for one design "
                    "(full mission, 3 K derate and 1C charge at 17 cities' IMD normal and record temperatures)")
    ap.add_argument("--ais", metavar="DESIGN", help="AIS-156 readiness, FEM-bounded cooling and sensing offset for one design")
    a = ap.parse_args()
    if a.calib: load_calibration(a.calib)    # before every study below (calib.json in this folder is already loaded)
    if a.ais:
        cfgs = dict(REFERENCE); cfgs.update(json.load(open("configs/recommended.json"))["designs"])
        res = dict(design=a.ais, ais156=ais156_readiness(cfgs[a.ais]), fem_bounded=fem_bounded(cfgs[a.ais]))
        json.dump(res, open(a.out if a.out != "results.json" else "results_ais156.json", "w"), indent=1)
        for x in res["ais156"]["rows"]: print(f"{x['id']:<4}{x['status']:<6}{x['item']}  [{x['evidence']}]")
        print(res["ais156"]["count"]); print(json.dumps(res["fem_bounded"], indent=1))
        return
    if a.climate:
        cfgs = dict(REFERENCE); cfgs.update(json.load(open("configs/recommended.json"))["designs"])
        rows = climate_check(cfgs[a.climate])
        res = dict(design=a.climate, source=CLIMATE_SOURCE, rows=rows, summary=climate_summary(rows),
                   passport=passport(cfgs[a.climate]), record_heat_scan=record_heat_scan())
        json.dump(res, open(a.out if a.out != "results.json" else "results_climate.json", "w"), indent=1)
        print(f"{'city':<12}{'scen':<8}{'T amb':>6}{'hot cell':>9}{'margin':>8}  {'verdict':<9}{'k3K':>6}{'charge':>8}")
        for x in rows:
            print(f"{x['city']:<12}{x['scenario']:<8}{x['T_amb']:6.1f}{x['Thot']:9.1f}{x['margin_K']:8.1f}  {x['level']:<9}{x['k3']:6.2f}{'ok' if x['charge_ok'] else 'NO':>8}")
        print(json.dumps(res["summary"], indent=1)); print(json.dumps(res["record_heat_scan"], indent=1))
        return
    if a.evidence or a.uq or a.uq_lit_conservative or a.search or a.ai:
        extra_designs = dict(REFERENCE)
        if a.config: extra_designs.update(json.load(open(a.config))["designs"])
        out = {}
        if a.evidence: out["evidence"] = datasheet_check(); print(json.dumps(out["evidence"], indent=1))
        if a.uq:
            out["uncertainty"] = {a.uq: uncertainty(extra_designs[a.uq])}
            print(json.dumps(out["uncertainty"], indent=1))
        if a.uq_lit_conservative:
            out["uncertainty_lit_conservative"] = {a.uq_lit_conservative:
                uncertainty(extra_designs[a.uq_lit_conservative], ranges=uq_ranges(lit_conservative=True))}
            print(json.dumps(out["uncertainty_lit_conservative"], indent=1))
        if a.search:
            s_ = design_search(); out["search"] = {k: v for k, v in s_.items() if k != "rows"}
            out["search"]["all"] = s_["rows"]
            print(json.dumps({k: v for k, v in s_.items() if k not in ("rows",)}, indent=1))
        if a.ai:
            r_ = ai_copilot(extra_designs[a.ai], truth_grid=21)
            out["ai_copilot"] = {a.ai: {k: v for k, v in r_.items() if k != "map"}}
            print(json.dumps(out["ai_copilot"][a.ai]["validation"], indent=1))
        json.dump(out, open(a.out if a.out != "results.json" else "results_extra.json", "w"), indent=1)
        return
    designs, mission, REQ, sens_for = REFERENCE, None, dict(DEFAULT_REQ), "Ablation 2a"
    if a.config:
        spec = json.load(open(a.config))
        designs = spec["designs"]; mission = spec.get("mission"); REQ.update(spec.get("requirements", {}))
        sens_for = spec.get("sensitivity_for")
    res = {name: evaluate(name, cfg, mission, REQ, a.fast) for name, cfg in designs.items()}
    out = {"version": ENGINE_VERSION, "calibration": CALIB_SOURCE and os.path.basename(CALIB_SOURCE),
           "parameters": {k: dict(value=P[k], tag=("calibrated" if k in CALIB else PARAMS[k][1])) for k in P},
           "cells": CELLS, "calibrated": sorted(CALIB), "mission": mission or DEFAULT_MISSION,
           "requirements": REQ, "designs": res}
    out["sensor_fault_detect_s"] = sensor_selftest()
    out["verify"] = verify()
    out["cycle_life"] = {
        c: dict(anchor=CYCLE_LIFE_ANCHOR[c], cycles_to_80pct=round(cycles_to_retention(c, 0.80), 1))
        for c in CELLS
    }
    out["thermal_runaway_margin_K"] = {
        name: dict(T_peak_40C=round(r["mission40"]["Thot_max"], 1),
                   margin_K=round(thermal_runaway_margin(r["mission40"]["Thot_max"]), 1),
                   onset_C=THERMAL_RUNAWAY_ONSET_C)
        for name, r in res.items()
    }
    if sens_for and not a.fast:
        out["sensitivity"] = {"design": sens_for, **sensitivity(designs[sens_for], mission)}
    json.dump(out, open(a.out, "w"), indent=1)
    extra = {k: out[k] for k in ("sensor_fault_detect_s", "verify") }
    if "sensitivity" in out: extra["sensitivity"] = out["sensitivity"]
    open(a.tables, "w").write(tables_md(res, extra))

    print("design         t25   Wh25  Thot25 | t40   Wh40 | EOL t Wh  | k40   k3K  | Imax25 Imax40 | g     Rs     L     | f")
    for n, r in res.items():
        x, y, e = r["mission25"], r["mission40"], r["mission25_eol"]
        print(f"{n:<13} {x['t']:5.0f} {x['Wh']:6.1f} {x['Thot_max']:6.1f} | {y['t']:5.0f} {y['Wh']:5.1f} | "
              f"{e['t']:4.0f} {e['Wh']:5.1f} | {r['derate40']:.2f}  {r['derate40_3K']:.2f} | {r['imax25']:5.0f}  {r['imax40']:5.0f}  | "
              f"{r['bom']['mass_module']:4d} {r['bom']['inr_module']:6d} {r['geom']['volume_L']:.2f} | {r['current_factor']:.3f}")
    for n, r in res.items():
        print("\n" + n + ": " + r["label"])
        for rid, rule, lvl, why in r["verdicts"]: print(f"  {rid:<8}{lvl:<9}{rule}: {why}")
    print("\nverify:", json.dumps(out["verify"], indent=1))
    print("sensor fault flagged at", out["sensor_fault_detect_s"], "s (injected at 100 s)")
    if "sensitivity" in out: print("sensitivity:", json.dumps(out["sensitivity"], indent=1))

# ---- bench calibration in force ---------------------------------------------------------------------------
# calib.json next to this file is applied on import, so the CLI, every study script and the tests' committed
# results all describe the calibrated module. BESS_CALIB=<path> names another file; BESS_CALIB=none gives the
# pre-bench reference (data-sheet and ASM values only), which the unit tests pin (tests/conftest.py).
def _auto_calibration():
    p = os.environ.get("BESS_CALIB")
    if p is None:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calib.json")
        if not os.path.exists(p): return
    if p.strip().lower() in ("", "none", "0", "off"): return
    load_calibration(p)
_auto_calibration()

if __name__ == "__main__":
    main()
