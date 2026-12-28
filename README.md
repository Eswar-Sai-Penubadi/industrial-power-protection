# Industrial power distribution and selective fault isolation

A short circuit on a rolling-mill feeder can also stop conveyors, cooling pumps and auxiliaries when protection overlaps. This project quantifies when that happens in a hypothetical plant. All equipment and load values are study assumptions.

## Main result

Across **240 simulated faults**, coordinated relay settings reduced main-incomer trips from 69 to zero with functioning breakers. The minimum grading margin was **331 ms** against a 300 ms study target. [Summary](reports/summary.csv) · [All cases](reports/fault_sweep.csv)

## Run locally

For an offline demonstration, download [Demo.html](https://raw.githubusercontent.com/Eswar-Sai-Penubadi/industrial-power-protection/main/Demo.html) and open the saved file in a browser. It contains the original study results and needs no server.

For the full dashboard, use Python 3.13. The following commands work in a macOS or Linux shell.

```bash
git clone https://github.com/Eswar-Sai-Penubadi/industrial-power-protection.git
cd industrial-power-protection
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python study.py
python export_demo.py
python -m unittest discover -s tests -v
python -m streamlit run app.py --server.port 8571
```

## A 90-second interview demonstration

1. Select the rolling mill, a three-phase fault 75% along the feeder, 500 MVA grid capacity and 100% demand.
2. Show Baseline. The primary issues a trip at 294.7 ms. The backup issues a trip at 311.4 ms while the primary breaker is still travelling. The latched backup opens the main, dropping all 13.2 MW.
3. Select Coordinated. The margin increases from 16.7 to 369.4 ms. The local breaker clears at 244.2 ms. Healthy feeders retain 7.2 MW.
4. Simulate a stuck breaker. The backup now disconnects the main. Compare the fault clearing time with the healthy-breaker case.
5. Change the source strength, switch to line-line and inspect the time-current curves. Export the case report.

## Engineering model

- The balanced AC load flow uses a 33 kV ideal slack, 20 MVA transformer with 8% impedance and 0.6% resistive component, an 11 kV bus and four constant-PQ branches. Cable and pickup assumptions are in data/feeders.csv. The source in the prefault calculation is regulated. Grid strength enters the short-circuit model only.
- src/grid.py builds a nodal admittance matrix on a 20 MVA base. SciPy solves the rectangular active and reactive mismatches with a Newton-type hybrid method. The tests independently reproduce voltages using radial current sweeps at 50%, 100% and 120% demand.
- Each fault is bolted. At nominal voltage the three-phase current is V_LL / (sqrt(3) × |Z_source + Z_transformer + distance × Z_cable|). All ohms refer to 11 kV. Source X/R is 10. The line-line result is sqrt(3)/2 of that value for equal positive and negative sequence impedances. Motor contribution, DC offset, CT saturation, transformer inrush, grounding, transients and breaker duty studies are excluded.
- The simulator injects fault current on one branch and uses pre-fault values elsewhere. A unique pickup identifies the faulted branch. Ambiguous pickups are rejected. Both relays see the same series fault current, neglecting other load contributions.
- Standard inverse form in seconds is 0.14 × TMS / ((I / pickup)^0.02 − 1) above pickup. The main pickup is 1,100 A. Feeder/main time multipliers are 0.12/0.09 for baseline and 0.075/0.16 for coordinated. The study assumes 60 ms breaker travel and a 300 ms relay margin target. These are illustrative settings, unsuitable for field use.
- The margin is backup time minus primary time. A margin above 60 ms may avoid an immediate main trip yet still miss the 300 ms design target. A failed local breaker requires backup. Unserved energy equals disconnected MW times assumed outage hours. The estimate excludes operational dependencies between production lines.

## Results at nominal demand

| Measure | Baseline | Coordinated |
| --- | ---: | ---: |
| Cases meeting the grading target | 0/240 | 240/240 |
| Cases with a main trip | 69 | 0 |
| Worst grading margin | 8.17 ms | 331.43 ms |
| Mean retained load | 7.725 MW | 9.900 MW |
| Mean unserved energy per assumed 30 min outage | 2.7375 MWh | 1.6500 MWh |

The 240 cases combine four feeders, ten distances from 10% through 100%, two fault types and three grid strengths. Each combination is weighted equally and assumes functioning breakers. Results describe a sensitivity study, not a forecast of outage frequency, financial savings or downtime at a real plant. Use reports/fault_sweep.csv for individual rows and reports/mill_case.csv for the worked example.
