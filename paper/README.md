# Code and data for "When is a single elastic element enough?"

This folder holds everything needed to reproduce the numbers and Figures 2–5 of

> A. M. Varghese, *When is a single elastic element enough? A dimensionless bound on adjustable stiffness in resonant flapping flight* (submitted to Bioinspiration & Biomimetics).

All results are computational. The vehicle has not been built.

## Quick start

```sh
python3 -m pip install -r requirements.txt
./run_all.sh
```

A full run takes about three minutes on one CPU core. It was tested with Python 3.13, NumPy 2.5, SciPy 1.18 and Matplotlib 3.11, and a clean rerun reproduced every stored result exactly.

## Contents

| Path | What it is | Used in the paper |
| --- | --- | --- |
| `model/scripts/engine.py` | Four-bar inverse dynamics: exact linkage closure, generalised inertia of the 96 moving bodies, formed torsion-bar law, quasi-steady drag and added air | Section 3.4 |
| `model/scripts/study.py` | Nominal mission study, stiffness search, menus, 1000 perturbed scenarios and verification checks | Table 2, section 4.1, figure 3 |
| `model/inputs/` | CAD mass properties, body–motion map, four-bar constants and finite-element spring states | Table 1 |
| `model/results/` | Stored output of `study.py`, including the 20 Hz histories plotted in figure 3 | Table 2, figure 3 |
| `analysis/planform.py` | Blade-element integrals of the wing planform, added-mass integral and Reynolds numbers | Section 3.3, equations (7)–(8) |
| `analysis/sweep.py` | Repeats the study over C_N = 1.2–3.4 and κ_am = 2/π or 1 | Section 4.2, figure 4 |
| `analysis/designrule.py` | Benefit of adjustable stiffness for given N and spread s, with continuous Brent optimisation | Section 4.3 |
| `analysis/finalmap.py`, `analysis/insectmap.py` | The 114 four-bar cases (N = 0.5–10, s = 2–20%) | Figure 5 |
| `analysis/harmonic.py`, `analysis/harmonic_map.py` | Exact integration of the harmonic spring–wing model | Section 2, figure 5 |
| `analysis/minima.py` | Checks that the mission objective has a single minimum where the optimal spring shifts | Section 4.3 |
| `analysis/make_figs.py` | Draws Figures 2–5 from the stored results | Figures 2–5 |
| `results/` | Stored JSON output of the analysis scripts | Sections 4.2–4.3 |
| `figures/` | Figures 1–5 as submitted (PDF and PNG; Figure 1 is a CAD render) | — |

Running a script overwrites its file in `results/` (or `model/results/`). The sweep writes temporary copies of the model to `work/`, which can be deleted afterwards.

## Licences

Software is released under MIT, and data and figures under CC-BY-4.0, as described in `LICENSING.md` at the repository root.
