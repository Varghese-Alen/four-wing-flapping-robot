# CAD renders for Figures 1 and 6

Renders are made directly from the STEP models in `models/` (repository root).

```sh
python3 -m pip install cadquery-ocp trimesh pyrender
cd paper/cad-renders
python3 load_step.py ../../models/aircraft-reference-DC1.step aircraft.pkl
python3 load_step.py ../../models/bench-assembly-FE1.step bench.pkl
PYOPENGL_PLATFORM=egl python3 fig1.py    # -> figure1_vehicle.png
PYOPENGL_PLATFORM=egl python3 fig6.py    # -> figure6_bench.png
```

`load_step.py` tessellates every part and keeps its name; `render.py` assigns colours by part name and renders offscreen on a white background.
