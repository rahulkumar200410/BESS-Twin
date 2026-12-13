"""Fit and replay the BESS-Twin cell model on measured drive-cycle data.

Model (same structure as bess_platform.Pack.step):
    V = OCV(z) + R(T) * I + v_p ,   dv_p/dt = (R_p * I - v_p) / tau_p
    R(T) = R25 * exp(-k * (T - 25))          (k is the engine's R_T_slope)
I > 0 is charge. OCV(z) is piecewise linear on a fixed SOC grid. For a given
tau_p and k the model is linear in (OCV knots, R25, R_p), so it is fitted by
least squares and tau_p by a grid search.
"""
import numpy as np

Z_KNOTS = np.array([0.0, 0.03, 0.06, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0])
TAU_GRID = np.array([4, 6, 8, 10, 13, 16, 20, 25, 30, 40, 50, 65, 80, 100, 130])


def soc_trace(d, Q, z0=1.0):
    z0 = d.get("z0", z0)          # a trace may carry its own starting state of charge
    return np.clip(z0 + np.cumsum(d["I"]) / 3600.0 / Q, 0.0, 1.0)


def hat_basis(z, knots=Z_KNOTS):
    B = np.zeros((len(z), len(knots)))
    j = np.clip(np.searchsorted(knots, z, side="right") - 1, 0, len(knots) - 2)
    w = (z - knots[j]) / (knots[j + 1] - knots[j])
    B[np.arange(len(z)), j] = 1 - w
    B[np.arange(len(z)), j + 1] += w
    return B


def rc_state(I, tau, dt=1.0):
    """x with dx/dt = (I - x)/tau, exact zero-order hold."""
    a = np.exp(-dt / tau)
    x = np.empty_like(I)
    s = 0.0
    for n, i in enumerate(I):
        x[n] = s
        s = a * s + (1 - a) * i
    return x


def _cols(d, z, tau, k, ocv=None):
    g = np.exp(-k * (d["T"] - 25.0))
    cols = [d["I"] * g, rc_state(d["I"], tau)]
    if ocv is None:
        return np.column_stack([hat_basis(z)] + cols)
    return np.column_stack(cols), np.interp(z, Z_KNOTS, ocv)


def fit(train, Q, k, z_min=0.05, ocv=None):
    """Fit OCV knots (unless given), R25, R_p and tau_p on one or more traces."""
    if isinstance(train, dict):
        train = [train]
    best = None
    for tau in TAU_GRID:
        A, y = [], []
        for d in train:
            z = soc_trace(d, Q)
            m = (z >= z_min) & d.get("fit_mask", True)   # a trace may restrict which samples the fit sees
            if ocv is None:
                A.append(_cols(d, z, tau, k)[m]); y.append(d["V"][m])
            else:
                Ac, base = _cols(d, z, tau, k, ocv)
                A.append(Ac[m]); y.append(d["V"][m] - base[m])
        A, y = np.vstack(A), np.concatenate(y)
        p, *_ = np.linalg.lstsq(A, y, rcond=None)
        r = float(np.sqrt(np.mean((A @ p - y) ** 2)))
        if best is None or r < best["rmse"]:
            best = {"tau_p": float(tau), "rmse": r, "p": p}
    p = best.pop("p")
    if ocv is None:
        best["ocv"] = p[:len(Z_KNOTS)].tolist(); p = p[len(Z_KNOTS):]
    else:
        best["ocv"] = list(map(float, ocv))
    best["R25"], best["R_p"], best["k"] = float(p[0]), float(p[1]), float(k)
    return best


def predict(d, model, Q, R_scale=1.0, Rp_scale=None):
    """Replay a fitted model on another trace.

    Rp_scale=None keeps R_p fixed (the engine's form); Rp_scale="T" also scales the RC branch
    with the same exp(-k (T - 25)) factor as R0 (a test variant, not the engine).
    """
    z = soc_trace(d, Q)
    g = np.exp(-model["k"] * (d["T"] - 25.0))
    if Rp_scale == "T":
        vp = model["R_p"] * rc_state(d["I"] * g, model["tau_p"])
    else:
        vp = model["R_p"] * rc_state(d["I"], model["tau_p"])
    return np.interp(z, Z_KNOTS, model["ocv"]) + R_scale * model["R25"] * g * d["I"] + vp, z


def rmse_mv(d, model, Q, z_min=0.05, **kw):
    v, z = predict(d, model, Q, **kw)
    m = z >= z_min
    e = v[m] - d["V"][m]
    return {"rmse_mV": float(1000 * np.sqrt(np.mean(e ** 2))), "max_mV": float(1000 * np.max(np.abs(e))),
            "n": int(m.sum()), "hours": round(float(m.sum()) / 3600, 2)}


# ---- variant with two RC branches (not the engine's form; used to show what a second branch buys in the cold) ----
TAU1_GRID = np.array([4, 6, 10, 16, 25])
TAU2_GRID = np.array([40, 65, 100, 160, 250, 400])


def fit2(train, Q, k, z_min=0.05):
    best = None
    z = soc_trace(train, Q); m = z >= z_min; g = np.exp(-k * (train["T"] - 25.0))
    B = hat_basis(z)
    for t1 in TAU1_GRID:
        x1 = rc_state(train["I"], t1)
        for t2 in TAU2_GRID:
            A = np.column_stack([B, train["I"] * g, x1, rc_state(train["I"], t2)])[m]
            p, *_ = np.linalg.lstsq(A, train["V"][m], rcond=None)
            r = float(np.sqrt(np.mean((A @ p - train["V"][m]) ** 2)))
            if best is None or r < best["rmse"]:
                best = {"rmse": r, "p": p, "tau1": float(t1), "tau2": float(t2)}
    p = best.pop("p"); n = len(Z_KNOTS)
    best.update(ocv=p[:n].tolist(), R25=float(p[n]), R1=float(p[n + 1]), R2=float(p[n + 2]), k=float(k))
    return best


def rmse2_mv(d, m2, Q, z_min=0.05):
    z = soc_trace(d, Q); g = np.exp(-m2["k"] * (d["T"] - 25.0))
    v = np.interp(z, Z_KNOTS, m2["ocv"]) + m2["R25"] * g * d["I"] + m2["R1"] * rc_state(d["I"], m2["tau1"]) + m2["R2"] * rc_state(d["I"], m2["tau2"])
    mm = z >= z_min
    return float(1000 * np.sqrt(np.mean((v[mm] - d["V"][mm]) ** 2)))
