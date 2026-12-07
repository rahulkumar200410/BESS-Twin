# Cross-checks of the BESS-Twin lumped model

Everything here is simulation with stated assumptions. None of these tools has a published Molicel P28A
parameter set; published sets are scaled to 2.8 Ah so the mission runs at the same C-rate.
`results_crosscheck.json` is what the 3D Lab (`docs/lab.html`) and appendix Annexures 25–27 read.

| Script | Tool | What it checks |
|---|---|---|
| `crosscheck_pybamm.py` | PyBaMM (DFN, SPMe) | Heat, run time and energy per cell on the R-B mission at 25 and 40 °C; each set with its own resistance and matched to the 20 mΩ data sheet. Heat is fed through the twin's thermal network. |
| `crosscheck_liionpack.py` | liionpack 0.4.0 (needs Python 3.12, PyBaMM 25.1.1, pandas < 2.2) | 4S5P circuit with 8 % cell and 15 % branch resistance spread, 40 random packs: worst-cell heat factor vs the twin's static factor. |
| `battmo_p2d.jl`, `battmo_vs_pybamm.py` | BattMo.jl (Julia), PyBaMM | Code-to-code voltage agreement on the Chen2020 cell. |
| `battmo_p4d.jl` | BattMo.jl P4D cylindrical | Temperature spread inside one jelly roll (thermal properties added in `battmo_chen_thermal.json`, ASM). |
| `fem3d_module.py` | scikit-fem + pyamg | Transient 3D heat conduction of the whole module for eight cooling layouts; effective conductance G and per-cell temperatures. |
| `twin_G_sweep.py` | BESS-Twin engine | Twin peak against G, to place the FEM layouts on the twin's curve. |
| `../cfd/` (case files) | OpenFOAM v1912 | Laminar flow and heat transfer in one coolant-channel pass; gives the plate-side h used by the FEM. |
| `make_xc.py` | | Collects the outputs into `results_crosscheck.json`. |

Assumptions (ASM): cell radial conductivity 0.3 W/m·K, axial 30 W/m·K; potting 1 W/m·K, gap filler 3 W/m·K;
50/50 glycol properties; coolant 5 K above ambient (the bench test in Annexure 24 measures it).
