#!/usr/bin/env python3
"""Stanford parallel-string dataset (Piombo et al., Data in Brief 53:110227, 2024; Mendeley zh58byr53c v2, CC BY 4.0):
measured branch currents of 4-cell ladder modules -> datasets/processed/stanford_parallel_25C.json (committed).

Raw files (datasets/raw/stanford_zh58byr53c/, git-ignored; downloaded in a browser because Mendeley refuses scripted
downloads from this machine, checked against the SHA-256 values the Mendeley API lists):
  M1_NMC_Unaged_R0_T25.mat  M1_NMC_Unaged_R3_T25.mat  M1_NCA_Unaged_R0_T25.mat  M1_NCA_Unaged_R3_T25.mat
  M2_NMC_Unaged_R1_T25.mat  M2_NCA_Unaged_R1_T25.mat
Each holds a MATLAB table (read with datasets/mcos_tables.py): module current, and per-cell currents from calibrated
Hall sensors (CurrentA_Cell_1..4, position 1 nearest the module terminals; ladder layout, terminals on one side).
Interconnection resistance added between positions: R0 = 0, R1 = 1, R3 = 3 mOhm (paper's test matrix).
Kept: the 0.75C constant-current discharge step, 1 s samples, thinned to 10 s. Nothing else is changed; the Hall
closure (sum of the four cell currents / module current) is recorded because it is not 1.
"""
import hashlib, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mcos_tables as mt

RAW = os.path.join(HERE, "raw", "stanford_zh58byr53c")
OUT = os.path.join(HERE, "processed", "stanford_parallel_25C.json")
SHA = {"M1_NCA_Unaged_R0_T25.mat": "1ff6ed4a77def422afa5162128a4e340e552c660b68f72c322004693ef442f34",
       "M1_NCA_Unaged_R3_T25.mat": "c0d69b559a054f7fd84bb3680ef62a16148d10a5a2938998c78e2e0b71d5880d",
       "M1_NMC_Unaged_R0_T25.mat": "fa9e2344a40bf796fbb5aadec0aaf61885472ac16798023604f9dc3e45650f84",
       "M1_NMC_Unaged_R3_T25.mat": "85076072c6057d11e3ddb793b5ae47d8d0065d3148fbd208de968f65a4a6cb1b",
       "M2_NCA_Unaged_R1_T25.mat": "e58a1c65700f542097cd337ebaae37e80795f8594cbe7b05918188042be5c0ef",
       "M2_NMC_Unaged_R1_T25.mat": "c109366da87621d0bae46511fabd8ea8638399060360fb1a96716592183b9b81"}


def main():
    mods = []
    for name, sha in SHA.items():
        p = os.path.join(RAW, name)
        assert hashlib.sha256(open(p, "rb").read()).hexdigest() == sha, name
        t = mt.tables(p)[0]
        I, st = t["CurrentA"], t["Step_Index"].astype(int)
        dis = I < -1.0
        step = max(set(st[dis]), key=lambda s: int(np.sum((st == s) & dis)))      # the long CC discharge step
        m = np.flatnonzero((st == step) & dis)
        C = np.vstack([t[f"CurrentA_Cell_{k}"][m] for k in range(1, 5)])
        tt = t["Test_Times"][m] - t["Test_Times"][m[0]]
        keep = np.arange(0, len(m), 10)
        cfg, chem, age, R, T = name[:-4].split("_")
        mods.append(dict(file=name, sha256=sha, config=cfg, chemistry=chem, age=age, R_added_mOhm=int(R[1:]), T_C=int(T[1:]),
                         step=int(step), I_module_A=round(float(np.mean(I[m])), 4),
                         closure_p5_p50_p95=[round(float(q), 4) for q in np.percentile(C.sum(0) / I[m], [5, 50, 95])],
                         t_s=[round(float(x), 1) for x in tt[keep]],
                         I_cell_A=[[round(float(x), 4) for x in C[k, keep]] for k in range(4)],
                         V_module=[round(float(x), 4) for x in t["VoltageV"][m][keep]]))
        print(name, "step", step, "n", len(m), "closure p50", mods[-1]["closure_p5_p50_p95"][1])
    json.dump(dict(source="Piombo et al. 2024, Data in Brief 53:110227; Mendeley zh58byr53c v2 (CC BY 4.0)",
                   layout="4 cells in parallel, ladder (terminals on one side), position 1 nearest the terminals",
                   R_added="interconnection resistance added between positions: 0, 1, 3 mOhm", modules=mods), open(OUT, "w"))


if __name__ == "__main__":
    main()
