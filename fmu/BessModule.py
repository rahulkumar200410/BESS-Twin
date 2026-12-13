"""FMI 2.0 co-simulation wrapper (PythonFMU) of the BESS-Twin module model: R-B 4S5P Molicel P28A, Cu-Ni busbar,
liquid cold plates, at a chosen plate conductance (default 10.7 W/K, the FEM design basis).

Input:   I_module (A, discharge > 0), held over each communication step.
Params:  T_amb (C), G_plate_W_per_K (W/K), eol (0/1), dt_internal (s; the engine's 0.25 s).
Outputs: T_hot (C, hottest-cell estimate), T_avg (C, lumped module), V_module (V), SOC (-), Wh_out (Wh),
         stopped (0/1: undervoltage or capacity cutoff reached; the state then stays frozen).
Physics: bess_platform.py, unchanged (fmu/module_stepper.py repeats sim()'s loop body); calib.json is applied on import
as in every other use of the engine (BESS_CALIB=none switches it off).
"""
import os, sys
from pythonfmu import Fmi2Causality, Fmi2Variability, Fmi2Slave, Real, Integer

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)

R_B = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")


class BessModule(Fmi2Slave):
    author = "Team BESS TWIN, NIT Raipur"
    description = "BESS-Twin module R-B (4S5P P28A, Cu-Ni, liquid plates): lumped thermal + 1RC electrical, hot-cell estimate"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.I_module = 0.0
        self.T_amb = 40.0
        self.G_plate_W_per_K = 10.7
        self.eol = 0
        self.dt_internal = 0.25
        self.T_hot = self.T_avg = 40.0
        self.V_module = 16.8
        self.SOC = 1.0
        self.Wh_out = 0.0
        self.stopped = 0
        self._m = None
        self.register_variable(Real("I_module", causality=Fmi2Causality.input))
        for n in ("T_amb", "G_plate_W_per_K", "dt_internal"):
            self.register_variable(Real(n, causality=Fmi2Causality.parameter, variability=Fmi2Variability.tunable))
        self.register_variable(Integer("eol", causality=Fmi2Causality.parameter, variability=Fmi2Variability.tunable))
        for n in ("T_hot", "T_avg", "V_module", "SOC", "Wh_out"):
            self.register_variable(Real(n, causality=Fmi2Causality.output))
        self.register_variable(Integer("stopped", causality=Fmi2Causality.output, variability=Fmi2Variability.discrete))

    def _start(self):
        import bess_platform as bp
        from module_stepper import ModuleStepper
        keep = bp.P["cool_scale"]
        try:
            bp.P["cool_scale"] = keep * self.G_plate_W_per_K / bp.FEM_G_TWIN
            d = bp.build(R_B)
        finally:
            bp.P["cool_scale"] = keep
        self._m = ModuleStepper(d, self.T_amb, eol=bool(self.eol))
        self._out()

    def _out(self):
        m = self._m
        self.T_hot, self.T_avg, self.V_module, self.SOC, self.Wh_out = m.Thot, m.th.Tc, m.V, m.soc, m.Wh
        self.stopped = 1 if m.stopped else 0

    def exit_initialization_mode(self):
        self._start()

    def do_step(self, current_time, step_size):
        if self._m is None: self._start()
        n = max(1, int(round(step_size / self.dt_internal)))
        for _ in range(n):
            if not self._m.step(self.I_module, step_size / n): break
        self._out()
        return True
