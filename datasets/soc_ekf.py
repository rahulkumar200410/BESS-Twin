"""Extended Kalman filter for state of charge, built on the same cell model (OCV(z) + R(T) I + one RC branch)."""
import numpy as np
import ecm_fit as E


def ekf(d, model, Q, z_init, sig_v=0.010, q_z=1e-7, q_vp=1e-6, p0=0.1):
    zk, vp = z_init, 0.0
    P = np.diag([p0, 1e-4])
    a = np.exp(-1.0 / model["tau_p"])
    ocv = np.array(model["ocv"]); kn = E.Z_KNOTS
    slope = np.diff(ocv) / np.diff(kn)
    out = np.empty(len(d["I"]))
    for i, (I, V, T) in enumerate(zip(d["I"], d["V"], d["T"])):
        # predict
        zk = zk + I / 3600.0 / Q
        vp = a * vp + (1 - a) * model["R_p"] * I
        P = np.array([[1, 0], [0, a]]) @ P @ np.array([[1, 0], [0, a]]) + np.diag([q_z, q_vp])
        # update
        zc = min(max(zk, 0.0), 1.0)
        j = min(max(np.searchsorted(kn, zc, side="right") - 1, 0), len(kn) - 2)
        Vp = np.interp(zc, kn, ocv) + model["R25"] * np.exp(-model["k"] * (T - 25.0)) * I + vp
        H = np.array([slope[j], 1.0])
        S = H @ P @ H + sig_v ** 2
        K = P @ H / S
        r = V - Vp
        zk, vp = zk + K[0] * r, vp + K[1] * r
        P = (np.eye(2) - np.outer(K, H)) @ P
        out[i] = zk
    return out
