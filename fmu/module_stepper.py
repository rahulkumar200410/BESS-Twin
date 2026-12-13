"""One step at a time of the engine's module model, for co-simulation (FMU) use.

bess_platform.sim() integrates a whole run in one loop. A co-simulation master needs the same model advanced step
by step with a current it chooses each step. ModuleStepper repeats sim()'s loop body line for line (same order of
updates, same parameters read from bess_platform.P at every step), so for the same current it gives the same numbers;
tests/test_challengers.py checks this against sim() itself. The engine is not changed or imported differently.
"""
import math
import bess_platform as bp


class ModuleStepper:
    def __init__(self, d, Tamb=25.0, eol=False):
        self.d = d; self.th = bp.Thermal(d, Tamb); c = d["cell"]; self.c = c
        self.Q = c["Q"] * (bp.P["eol_cap"] if eol else 1.0)
        self.R25 = c["R25"] * (bp.P["eol_res"] if eol else 1.0)
        self.otab = c.get("ocv")
        self.soc, self.vp, self.t, self.Wh, self.Ah = 1.0, 0.0, 0.0, 0.0, 0.0
        self.Thot = self.Thot_max = Tamb
        self.V = d["NS"] * bp.ocv(1.0, self.otab)
        self.stopped = None

    def step(self, I, dt=0.25):
        """Advance by dt at module current I (A, discharge > 0). Returns False (state unchanged) at a cutoff."""
        if self.stopped: return False
        d, th, P = self.d, self.th, bp.P
        NS, NP, N, f = d["NS"], d["NP"], d["N"], d["f"]
        Ic = I / NP
        R = max(self.R25 * math.exp(-P["R_T_slope"] * (th.Tc - 25.0)), P["R_floor"])
        R *= 1.0 + P["soc_gain"] * math.exp(-self.soc / P["soc_width"])
        Reff = R + d["ric"]
        Vc = bp.ocv(self.soc, self.otab) - Ic * Reff - self.vp
        if Vc < self.c["Vmin"]: self.stopped = "undervoltage cutoff"; return False
        if self.soc <= 0.0: self.stopped = "capacity exhausted"; return False
        q = N * (Ic * Ic * Reff + self.vp * self.vp / P["R_p"])
        self.Wh += NS * Vc * I * dt / 3600; self.Ah += I * dt / 3600
        th.step(q, dt)
        self.vp += dt * (Ic * P["R_p"] - self.vp) / P["tau_p"]
        self.soc -= Ic * dt / 3600 / self.Q
        self.V = NS * Vc
        self.t += dt
        self.Thot = bp.hot(th.Tc, th.Tsink, f)
        self.Thot_max = max(self.Thot_max, self.Thot)
        return True
