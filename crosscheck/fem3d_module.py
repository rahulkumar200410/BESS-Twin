"""3D transient finite-element heat model of the R-B module (4S5P, 5 x 4 grid of 18650 cells),
built with scikit-fem (open source). It checks the twin's single lumped conductance (cells to coolant)
and shows the cell-to-cell temperature spread the lumped model cannot see.
Geometry from the twin (pitch 20.1 mm, cell height 65.2 mm). Cooling either on the two long sides
(as the twin's envelope assumes) or under the cells (axial path). Material values are assumptions (ASM)."""
import os, sys, json, time, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla
from skfem import MeshHex, ElementHex1, Basis, FacetBasis, BilinearForm, LinearForm, asm
from skfem.helpers import dot, grad
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import bess_platform as B

c = B.CELLS["Molicel P28A"]; D, H = c["D"] / 1000, c["H"] / 1000; pitch = (c["D"] + B.P["pitch_gap"]) / 1000
NX, NY = 5, 4; R = D / 2
V_cell = np.pi * R ** 2 * H; rho_cell = c["m"] / V_cell; cp_cell = B.P["cp_cell"]
AL = dict(k=200.0, rhocp=2700 * 900)

def run(cooling="sides", k_r=0.3, k_z=30.0, filler="potting", h=1500.0, T_amb=40.0, offset=5.0, q_trace=None, dt_q=0.25,
        hot_factor=1.0, h_mm=1.25, nz=10, dt=2.0):
    fill = dict(air=dict(k=0.026, rhocp=1.2 * 1005), potting=dict(k=1.0, rhocp=1500 * 1000),
                gapfiller=dict(k=3.0, rhocp=2500 * 900))[filler]
    t_pl = 0.008                                             # 2 mm wall + 6 mm cold plate, aluminium
    bx, by = NX * pitch, NY * pitch
    if cooling == "sides":
        xs = np.linspace(-t_pl, bx + t_pl, int(round((bx + 2 * t_pl) / (h_mm / 1000))) + 1)
        ys = np.linspace(0, by, int(round(by / (h_mm / 1000))) + 1)
        zs = np.linspace(0, H, nz + 1)
    else:
        xs = np.linspace(0, bx, int(round(bx / (h_mm / 1000))) + 1)
        ys = np.linspace(0, by, int(round(by / (h_mm / 1000))) + 1)
        zs = np.concatenate([np.linspace(-t_pl, 0, 4)[:-1], np.linspace(0, H, nz + 1)])
        if cooling == "both":                                 # + 1.5 mm thermal pad and a top plate over the busbars
            zs = np.concatenate([zs, [H + 0.75e-3, H + 1.5e-3], np.linspace(H + 1.5e-3, H + 1.5e-3 + t_pl, 4)[1:]])
    m = MeshHex.init_tensor(xs, ys, zs)
    cen = m.p[:, m.t].mean(axis=1)                           # element centroids
    x, y, z = cen
    kx = np.full(m.nelements, fill["k"]); kz = kx.copy(); rc = np.full(m.nelements, fill["rhocp"])
    cell_id = -np.ones(m.nelements, int)
    for i in range(NX):
        for j in range(NY):
            cx, cy = (i + 0.5) * pitch, (j + 0.5) * pitch
            inside = ((x - cx) ** 2 + (y - cy) ** 2 <= R ** 2) & (z >= 0) & (z <= H)
            cell_id[inside] = i * NY + j
    isc = cell_id >= 0
    kx[isc] = k_r; kz[isc] = k_z; rc[isc] = rho_cell * cp_cell
    plate = (x < 0) | (x > bx) if cooling == "sides" else (z < 0)
    if cooling == "both":
        pad = (z > H) & (z < H + 1.5e-3)
        kx[pad] = kz[pad] = 3.0; rc[pad] = 2500 * 900
        plate |= z > H + 1.5e-3
    if cooling in ("ribbon", "both"):                                   # bottom plate + 1 mm aluminium fins between columns
        for i in range(1, NX):
            plate |= (np.abs(x - i * pitch) < 0.65e-3) & (z >= 0) & ~isc
    kx[plate] = kz[plate] = AL["k"]; rc[plate] = AL["rhocp"]
    # each cell's mesh volume, so the heat put in equals the heat asked for
    ib = Basis(m, ElementHex1(), intorder=2)
    vol_e = np.array(ib.dx.sum(axis=1))
    vcell = np.bincount(cell_id[isc], weights=vol_e[isc], minlength=NX * NY)
    @BilinearForm
    def kform(u, v, w):
        return w["kx"] * (u.grad[0] * v.grad[0] + u.grad[1] * v.grad[1]) + w["kz"] * u.grad[2] * v.grad[2]
    @BilinearForm
    def mform(u, v, w): return w["rc"] * u * v
    @LinearForm
    def lform(v, w): return w["q"] * v
    ev = lambda a: ib.interpolate(ib.zeros()).value * 0 + a[:, None]
    K = asm(kform, ib, kx=ev(kx), kz=ev(kz)); M = asm(mform, ib, rc=ev(rc))
    # Robin boundary on the cooled faces
    if cooling == "sides":
        facets = m.facets_satisfying(lambda p: (p[0] < -t_pl + 1e-9) | (p[0] > bx + t_pl - 1e-9))
    elif cooling == "both":
        facets = m.facets_satisfying(lambda p: (p[2] < -t_pl + 1e-9) | (p[2] > H + 1.5e-3 + t_pl - 1e-9))
    else:
        facets = m.facets_satisfying(lambda p: p[2] < -t_pl + 1e-9)
    fb = FacetBasis(m, ElementHex1(), facets=facets)
    @BilinearForm
    def rob(u, v, w): return h * u * v
    @LinearForm
    def robl(v, w): return h * v
    Hm = asm(rob, fb); Hl = asm(robl, fb)
    Tc = T_amb + offset
    # unit heat load per cell (1 W in each cell) -> load vector basis
    Fcell = []
    for k in range(NX * NY):
        qv = np.where(cell_id == k, 1.0 / vcell[k], 0.0)
        Fcell.append(asm(lform, ib, q=ev(qv)))
    Fcell = np.array(Fcell)                                  # (20, ndofs)
    w_hot = np.ones(NX * NY)
    centre = (NX // 2) * NY + 1                              # middle column, inner row: worst place
    w_hot[centre] = hot_factor
    A = (M / dt + K + Hm).tocsc(); lu = sla.splu(A)
    T = np.full(m.p.shape[1], T_amb)
    # per-cell mean temperature by element average
    P_e2c = sp.csr_matrix((vol_e[isc] / vcell[cell_id[isc]], (cell_id[isc], np.where(isc)[0])), shape=(NX * NY, m.nelements))
    nodes_to_el = sp.csr_matrix((np.full(m.t.size, 1 / 8), (np.repeat(np.arange(m.nelements), 8), m.t.T.ravel())), shape=(m.nelements, m.p.shape[1]))
    hist = []
    tq = np.arange(len(q_trace)) * dt_q
    t = 0.0
    while t < tq[-1]:
        q = float(np.interp(t + dt, tq, q_trace))
        rhs = M @ T / dt + (w_hot * q) @ Fcell + Hl * Tc
        T = lu.solve(rhs); t += dt
        Tcell = P_e2c @ (nodes_to_el @ T)
        hist.append((t, float(Tcell.mean()), float(Tcell.max()), float(T.max()), int(Tcell.argmax())))
    # steady-state effective conductance with 1 W per cell
    Ts = sla.spsolve((K + Hm).tocsc(), Fcell.sum(axis=0) + Hl * Tc)
    Tcs = P_e2c @ (nodes_to_el @ Ts)
    G_eff = NX * NY / (Tcs.mean() - Tc)
    hist = np.array(hist)
    return dict(n_nodes=int(m.p.shape[1]), n_el=int(m.nelements), G_eff=float(G_eff), spread_per_W=float((Tcs.max() - Tcs.min())),
                Tcell_mean_max=float(hist[:, 1].max()), Tcell_hot_max=float(hist[:, 2].max()), Tnode_max=float(hist[:, 3].max()),
                Tcells_final=(P_e2c @ (nodes_to_el @ T)).round(2).tolist(), hist=hist[::10].round(3).tolist())

if __name__ == "__main__":
    tw = np.load("trace_twin_40.npz"); q = tw["q"]           # twin per-cell heat at 40 C, every 0.25 s
    cases = [("sides", "potting", 0.3), ("sides", "gapfiller", 0.3), ("sides", "potting", 1.0),
             ("bottom", "air", 0.3), ("bottom", "potting", 0.3), ("ribbon", "potting", 0.3), ("ribbon", "gapfiller", 0.3)]
    hh = {}
    if len(sys.argv) > 1 and sys.argv[1] == "quick": cases = cases[1:2]
    if len(sys.argv) > 1 and sys.argv[1] == "more":
        cases = [("ribbon", "gapfiller", 0.3, 3000.0), ("both", "gapfiller", 0.3, 1500.0), ("both", "gapfiller", 0.3, 3000.0)]
    res = json.load(open("fem3d_results.json")) if len(sys.argv) > 1 and sys.argv[1] == "more" else {}
    for case in cases:
        cool, fill, kr = case[:3]; hcoef = case[3] if len(case) > 3 else 1500.0
        t0 = time.time()
        r = run(cooling=cool, filler=fill, k_r=kr, q_trace=q, h=hcoef)
        r2 = run(cooling=cool, filler=fill, k_r=kr, q_trace=q, hot_factor=1.25, h=hcoef)
        key = f"{cool}_{fill}_kr{kr}" + ("" if hcoef == 1500.0 else f"_h{int(hcoef)}")
        res[key] = dict(uniform=r, hot125=r2)
        print(key, "nodes", r["n_nodes"], "G_eff", round(r["G_eff"], 2), "spread K/W", round(r["spread_per_W"], 2),
              "mean max", round(r["Tcell_mean_max"], 2), "hot max", round(r["Tcell_hot_max"], 2),
              "hot125", None if r2 is None else round(r2["Tcell_hot_max"], 2), f"{time.time()-t0:.0f}s", flush=True)
    json.dump(res, open("fem3d_results.json", "w"))
