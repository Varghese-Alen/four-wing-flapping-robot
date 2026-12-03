#!/bin/sh
# Re-run every calculation in the paper and regenerate Figures 2-5 (about 3 minutes on one core).
set -e
cd "$(dirname "$0")"
(cd model && python3 scripts/study.py)     # nominal four-bar study: Table 2, figure 3, 1000 scenarios
python3 analysis/planform.py               # blade-element integrals, added mass, Reynolds numbers
python3 analysis/sweep.py                  # C_N and added-mass sweep (figure 4)
python3 analysis/finalmap.py               # 90 four-bar cases, N 0.5-4 (figure 5)
python3 analysis/insectmap.py              # 24 four-bar cases, N 5-10 (figure 5)
python3 analysis/harmonic_map.py           # 25 exact harmonic-model cases (figure 5)
python3 analysis/minima.py                 # single-minimum check near N = 1.8-2.3
python3 analysis/make_figs.py              # Figures 2-5 -> figures/
