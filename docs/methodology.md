# Relay coordination study

[Project overview](../README.md) · [Network model](../src/grid.py) · [Case results](../reports/fault_sweep.csv)

## Follow a fault through the network

In the [Streamlit app](../app.py), select **Rolling mill**, a **three-phase fault** at **75%** of the feeder length, **500 MVA** source strength and **100%** demand. The calculated fault current is 7.994 kA. The [worked case](../reports/mill_case.csv) records both settings.

| Event | Baseline | Coordinated |
| --- | ---: | ---: |
| Primary relay issues a trip | 294.7 ms | 184.2 ms |
| Local breaker clears the fault | 354.7 ms | 244.2 ms |
| Backup operating time if current persists | 311.4 ms | 553.6 ms |
| Backup minus primary operating time | 16.7 ms | 369.4 ms |
| Load retained after switching | 0 MW | 7.2 MW |

The baseline backup command latches 43.3 ms before the fault clears. The main breaker then opens and disconnects all 13.2 MW. In the coordinated case the fault clears before the backup operates. Enable the stuck-breaker scenario to see the backup disconnect the main when the primary breaker fails.

The [offline viewer](../Demo.html) uses distances in 10% steps. Use the full app for the 75% case.

## Network and fault model

1. **Prefault load flow.** A regulated 33 kV slack supplies a 20 MVA transformer with 8% impedance and a 0.6% resistive component. Four constant-PQ branches connect to the 11 kV bus. The [feeder table](../data/feeders.csv) defines cable, load and pickup assumptions.
2. **Voltage solution.** The model forms a nodal admittance matrix on a 20 MVA base. SciPy solves active and reactive power mismatches in rectangular coordinates using a hybrid method. An independent radial current sweep checks the [load-flow results](../reports/load_flow.csv) at 50%, 100% and 120% demand.
3. **Short circuit.** Grid strength enters only the fault calculation. For a bolted three-phase fault the model uses `I₃ = V_LL / (√3 × |Z_source + Z_transformer + d × Z_cable|)`. Here `d` is the fraction of feeder length, all impedances refer to 11 kV and the source X/R ratio is 10. Equal positive and negative sequence impedances give `I_LL = (√3 / 2) × I₃`.
4. **Feeder identification.** The faulted branch carries the fault current. Other branches retain prefault currents. The algorithm requires a unique feeder pickup and rejects ambiguous cases. The relay comparison assumes both relays see the same series fault current.

## Relay settings and grading

Above pickup, the standard inverse operating time in seconds is `t = 0.14 × TMS / ((I / I_pickup)^0.02 − 1)`. TMS is the time multiplier setting. The main pickup is 1,100 A.

| Setting | Feeder TMS | Main TMS |
| --- | ---: | ---: |
| Baseline | 0.120 | 0.09 |
| Coordinated | 0.075 | 0.16 |

The **grading margin** is the backup operating time minus the primary operating time. A margin above 60 ms gives the local breaker time to open in this model. The study uses a larger 300 ms target. This distinction explains why 171 baseline cases avoid a main trip even though all 240 fall short of the target.

## Scope and interpretation

The [sweep](../study.py) combines four feeders, ten distances from 10% to 100%, two fault types and three grid strengths. Each of the 240 combinations runs under both settings, yielding 480 rows. All cases have equal weight and assume functioning breakers at nominal demand.

For an assumed 30-minute outage, mean unserved energy falls from 2.7375 to 1.6500 MWh per case. The calculation multiplies interrupted MW by outage hours. It excludes dependencies between production lines and cannot establish actual downtime, incident frequency or savings.

The model omits motor fault contribution, DC offset, CT saturation, transformer inrush, grounding, transients and breaker duty. The results apply only to this hypothetical network.

## Reproduce the study

Complete the [environment setup](../README.md#try-the-dashboard), stop Streamlit with Ctrl+C and run these commands from the repository root with the environment active.

```bash
python study.py
python scripts/plot_results.py
python scripts/export_demo.py
python -m unittest discover -s tests -v
```

The [test suite](../tests/) checks the voltage solution, fault equations, pickup logic, breaker travel, backup operation, sweep results and dashboard scenarios.
