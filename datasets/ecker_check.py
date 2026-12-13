"""7th public dataset: Ecker et al. 2015 (RWTH Aachen), Kokam SLPB75106100 7.5 Ah, measured 1C and 5C discharges
(file copies shipped inside PyBaMM 0.2.4, pybamm/input/discharge_data). Held-out test of the twin's resistance
structure V = OCV(z) - I*R_eff: OCV from the 1C curve, R_eff fitted on the first half of the 5C curve only,
then the second half of the 5C curve and its time-to-cutoff are predicted and scored."""
import numpy as np, json, sys
d = sys.argv[1]  # folder with Ecker_1C.csv / Ecker_5C.csv: pip download pybamm==0.2.4.post3, path pybamm/input/discharge_data
a = np.loadtxt(f"{d}/Ecker_1C.csv", delimiter=","); b = np.loadtxt(f"{d}/Ecker_5C.csv", delimiter=",")
Q = 7.5; I1, I5 = 7.5, 37.5
z1 = 1 - I1 * a[:, 0] / 3600 / Q; z5 = 1 - I5 * b[:, 0] / 3600 / Q
# OCV proxy from 1C (needs R_eff): OCV(z) = V1(z) + I1*R ; V5(z) = OCV(z) - I5*R  ->  V1 - V5 = (I5-I1)*R
order = np.argsort(z1)
V1_at = lambda z: np.interp(z, z1[order], a[order, 1])
fit = (z5 >= 0.5) & (z5 <= z1.max())                  # first half of the 5C discharge (fit)
test = (z5 < 0.5) & (z5 >= z1.min())                  # second half (held out)
R = np.mean((V1_at(z5[fit]) - b[fit, 1]) / (I5 - I1))
pred = V1_at(z5) - (I5 - I1) * R
err_fit = pred[fit] - b[fit, 1]; err_test = pred[test] - b[test, 1]
# time to the 5C cut-off (last measured voltage) predicted vs measured
vcut = b[-1, 1]; zz = np.linspace(z1.max(), z1.min(), 4000); vv = V1_at(zz) - (I5 - I1) * R
zc = zz[np.argmax(vv <= vcut)] if (vv <= vcut).any() else z1.min()
t_pred = (1 - zc) * Q * 3600 / I5
out = dict(dataset="Ecker 2015 Kokam SLPB75106100 7.5 Ah, 1C/5C (RWTH Aachen, Germany)",
           R_eff_mohm=round(R * 1e3, 3), rms_fit_mV=round(float(np.sqrt(np.mean(err_fit**2))) * 1e3, 1),
           rms_heldout_mV=round(float(np.sqrt(np.mean(err_test**2))) * 1e3, 1),
           max_heldout_mV=round(float(np.max(np.abs(err_test))) * 1e3, 1),
           bias_heldout_mV=round(float(np.mean(err_test)) * 1e3, 1),
           t_cutoff_measured_s=round(float(b[-1, 0]), 1), t_cutoff_pred_s=round(float(t_pred), 1),
           n_fit=int(fit.sum()), n_test=int(test.sum()))
print(json.dumps(out, indent=1))
json.dump(out, open("results_ecker.json", "w"), indent=1)
