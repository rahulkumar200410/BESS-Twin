"""Post-process the OpenFOAM channel run: local Nusselt number and heat-transfer coefficient along the
heated (cell-side) wall, mixing-cup bulk temperature, pressure drop."""
import numpy as np, re, json, sys
import os
case = sys.argv[1] if len(sys.argv) > 1 else "case"
dirs = sorted([d for d in os.listdir(case) if d.isdigit() and d != "0"], key=int)
tdir = [d for d in dirs if os.path.exists(f"{case}/{d}/T")][-1]; pdir = [d for d in dirs if os.path.exists(f"{case}/{d}/p")][-1]
bm = open(f"{case}/system/blockMeshDict").read(); vv = re.findall(r"\(80 ([\d.]+) ([\d.]+)\)", bm)
W_mm, H_mm = float(vv[-1][0]), float(vv[-1][1])
nu = float(re.search(r"nu\s+([\deE.+-]+);", open(f"{case}/constant/transportProperties").read()).group(1))
nx, ny, nz = 200, 40, 24
def read_list(path, vec=False):
    s = open(path).read(); i = s.index("internalField"); s = s[i:]
    n = int(re.search(r"\n(\d+)\n\(", s).group(1)); body = s[s.index("(") + 1:]
    if vec:
        a = np.array(re.findall(r"\(([-\deE.+]+) ([-\deE.+]+) ([-\deE.+]+)\)", body[:n * 60 + 100])[:n], float)
    else:
        a = np.array(body.split(")")[0].split(), float)[:n]
    return a
pts_s = open(f"{case}/constant/polyMesh/points").read()
pts = np.array(re.findall(r"\(([-\deE.+]+) ([-\deE.+]+) ([-\deE.+]+)\)", pts_s), float)
P = pts.reshape(nz + 1, ny + 1, nx + 1, 3)
C = 0.125 * sum(P[a:a + nz, b:b + ny, c:c + nx] for a in (0, 1) for b in (0, 1) for c in (0, 1))
T = read_list(f"{case}/{tdir}/T").reshape(nz, ny, nx)
U = read_list(f"{case}/{tdir}/U", vec=True).reshape(nz, ny, nx, 3)
p = read_list(f"{case}/{pdir}/p").reshape(nz, ny, nx)
dy = np.diff(P[0, :, 0, 1]); dz = np.diff(P[:, 0, 0, 2]); dA = dz[:, None] * dy[None, :]
x = C[0, 0, :, 0]
k, q = 0.40, 1000.0
W, H = W_mm / 1000, H_mm / 1000; Dh = 4 * W * H / (2 * (W + H))
ux = U[..., 0]
Tb = (ux * T * dA[..., None]).sum((0, 1)) / (ux * dA[..., None]).sum((0, 1))
# wall temperature on the heated wall: first cell centre + gradient correction (T_w = T_c + q/k * dz/2)
Tw_line = T[0] + q / k * (dz[0] / 2)
Tw = (Tw_line * dy[:, None]).sum(0) / W
h = q / (Tw - Tb); Nu = h * Dh / k
um = (ux * dA[..., None]).sum((0, 1)) / (W * H); Re = um.mean() * Dh / nu
dp = (p[..., 2] * dA).sum() / (W * H) - (p[..., -3] * dA).sum() / (W * H)
L = x[-3] - x[2]; rho = 1065.0
res = dict(case=case, W_mm=W_mm, H_mm=H_mm, Re=float(Re), um=float(um.mean()), Dh_mm=Dh * 1e3, h_mean=float(np.mean(h[10:-5])), h_fd=float(np.mean(h[-40:-10])),
           Nu_fd=float(np.mean(Nu[-40:-10])), Nu_entry=float(np.mean(Nu[5:25])), dp_Pa_per_m=float(dp * rho / L),
           x_mm=(x * 1e3)[::5].round(2).tolist(), h_x=h[::5].round(1).tolist())
print(json.dumps({k: v for k, v in res.items() if k not in ("x_mm", "h_x")}, indent=1))
json.dump(res, open(f"cfd_{case}.json", "w"), indent=1)
