# Airflow, spring and wing bending simulations

These runs replace the original assumed air load with a computed one, then repeat the spring comparison and check whether the wing could stay rigid under that load. Every number below comes from a solver output in [`results/`](results).

![Vortices shed by one wing](../media/cfd-wake-poster-light.webp)

Videos: [vortices around the wing](../media/cfd-wake-light.mp4) and [a slice through the wake](../media/cfd-slice-light.mp4). Both show the last computed flap cycle at 60 times slower speed.

## What changed

| | Original formula | Airflow simulation |
| --- | ---: | ---: |
| Energy one wing gives the air per cycle, 20 Hz | 27.5 mJ | 72.0 mJ |
| Peak air torque on one wing, 20 Hz | 43 mN·m | about 124 mN·m |
| Drive power, no spring | 2.144 W | 4.85 W |
| Drive power, best fixed spring | 1.802 W | 4.63 W |
| Drive power, three settings | 1.798 W | 4.63 W |
| Saving from the fixed spring | 16.0% | **4.5%** |
| Extra saving from three settings | 0.20% | 0.05% |

Power is mean positive mechanical input for both drives, equally weighted at 17, 18.5 and 20 Hz, as in the original study. The three setting menu is still not worth its complexity. The fixed spring still helps, but by much less than first calculated.

The simulated drag coefficient is 5.4 on one half stroke and 4.1 on the other in the last cycle. The original value was 1.9, and the paper's sensitivity sweep covered 1.2 to 3.4, so the simulated load is outside the range the paper tested.

## Checks

| Check | Result |
| --- | --- |
| Three meshes, 120,308, 388,018 and 530,396 cells, cycle 2 | Energy per cycle 74.99, 74.73 and 73.33 mJ. Peak torque 114, 119 and 123 mN·m, still rising |
| Half the time step, coarse mesh | Energy per cycle changed by less than 0.1% |
| Repeating cycles, fine mesh | Energy fell 1.8% from cycle 2 to cycle 3 |
| Repeating cycles, coarse mesh | Energy changed 0.3% from cycle 3 to cycle 4 |
| 17 Hz run against 20 Hz scaled by frequency squared | Cycle energy agrees within about 0.1% |
| Spring saving across all meshes and cycles tried | 4.5% to 4.9% |
| Original formula put through the same MATLAB code | Returns the published 2.144, 1.802 and 1.798 W |
| Pressure mapped into ANSYS against the airflow solver | 1.428 N applied, 1.431 N from the pressure field |

The mesh change did not shrink on the finest mesh, so these are not fully converged values. Treat the peak torque as approximate. The largest Courant number on the fine mesh was 1.57, while the time step check was made on the coarse mesh.

## The wing would bend

![Leading edge deflection under the simulated peak load](../media/wing-bending-light-1600.webp)

ANSYS applied the peak pressure field to the leading edge and ribs. The carbon stiffness has not been measured, so two assumed values were run.

| Assumed carbon stiffness | Leading edge tip deflection | Leading edge stress | First bending frequency, no air / with air |
| --- | ---: | ---: | ---: |
| 50 GPa | 91 mm | 464 MPa | 32 / 22 Hz |
| 120 GPa | 55 mm | 560 MPa | 50 / 34 Hz |

On a 140 mm wing, those deflections are very large. The thin ribs fold back with only a few percent of the load applied. The model leaves out tension in the film, which would support the ribs to some extent. A finer beam mesh changed the 120 GPa deflection from 54.8 to 54.6 mm.

So the rigid wing used for the airflow is not what this wing would do. A real wing would bend, shed load and change its timing. The loads and powers above describe a rigid wing, and the main design finding is that the wing frame needs to be stiffer, or the bending has to be designed in.

## What this does not show

- One wing on its own. The front and rear wings do not interact, and neither does the body.
- The motion is prescribed and the wing is rigid. The air and the structure are not solved together.
- Laminar flow, with no turbulence model.
- No lift, hover, electrical power or endurance result.
- No comparison with a physical test. None has been made.

## Run it again

| Step | Software used | File |
| --- | --- | --- |
| Build and run an airflow case | OpenFOAM 12 (blueCFD-Core 2024-1) | [`cfd/make_case.py`](cfd/make_case.py), [`cfd/run_case.sh`](cfd/run_case.sh) |
| Extract torque and coefficients | Python, NumPy | [`post/fit_torque.py`](post/fit_torque.py) |
| Spring comparison | MATLAB R2026a | [`dynamics/spring_study.m`](dynamics/spring_study.m) |
| Map pressure, render frames | ParaView 6.2 (`pvpython`) | [`post/map_pressure.py`](post/map_pressure.py), [`post/render.py`](post/render.py) |
| Wing bending and modes | ANSYS Mechanical APDL Student 2026 R1 | [`structure/static.inp`](structure/static.inp), [`structure/modal.inp`](structure/modal.inp) |
| Charts | Python, Matplotlib | [`post/make_charts.py`](post/make_charts.py) |

`cfd/of-env.sh` holds the OpenFOAM paths for a default Windows install and may need editing. OpenFOAM cannot use a case folder with spaces in its path. The raw flow fields are many gigabytes and are not included. In the ANSYS files, replace the placeholders named in the first lines before running; the results here used 4 mm beam elements and a first load step count of 2000.

`spring_study.m` also writes `forced_response.csv`, an exploratory single wing calculation that is not used in the tables above.
