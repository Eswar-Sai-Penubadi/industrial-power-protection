# Industrial power protection and relay coordination

**[Download offline demo](https://github.com/Eswar-Sai-Penubadi/industrial-power-protection/raw/refs/heads/main/Demo.html)** · [Methodology](docs/methodology.md) · [All fault cases](reports/fault_sweep.csv) · [Tests](tests/)

Can a rolling-mill fault shut down the rest of a plant? This Python simulation compares two relay settings on a hypothetical 33/11 kV network serving four industrial feeders.

Across **240 simulated faults**, the main breaker tripped **69 times with the baseline settings and zero times after coordination**. The comparison assumes nominal demand and functioning breakers.

![The minimum grading margin rises above the 300 ms study target on all four feeders. The rolling mill has the smallest coordinated margin at 331.4 ms.](docs/relay-margins.svg)

## What changes when the relays coordinate?

For a [three-phase fault 75% along the rolling-mill feeder](reports/mill_case.csv), the baseline backup relay sends a trip command while the local breaker is still opening. Delaying the backup and speeding up the primary keeps **7.2 MW** of cooling pumps, conveyors and auxiliaries online.

| Across the full [fault study](reports/summary.csv) | Baseline | Coordinated |
| --- | ---: | ---: |
| Cases meeting the 300 ms target | 0 / 240 | 240 / 240 |
| Minimum relay margin | 8.17 ms | 331.43 ms |
| Mean load retained | 7.725 MW | 9.900 MW |

## Try the dashboard

**Without Python** — Save [Demo.html](Demo.html) using GitHub’s download button and open it in a browser. Change the feeder, fault type, distance or source strength to compare the two settings.

**Full simulation** — Use Python 3.13 on macOS or Linux. The Streamlit app also lets you vary demand, simulate a stuck breaker and inspect time–current curves.

```bash
git clone https://github.com/Eswar-Sai-Penubadi/industrial-power-protection.git
cd industrial-power-protection
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.port 8571
```

## Explore the project

| Start here | What to inspect |
| --- | --- |
| [Feeder data](data/feeders.csv) · [Network model](src/grid.py) | Load flow, fault currents and relay timing |
| [Study runner](study.py) · [Reports](reports/) | Parameter sweep, summary statistics and worked example |
| [Dashboard](app.py) · [Presentation scripts](scripts/) | Interactive scenarios, offline viewer and chart generation |
| [Reproduction guide](docs/methodology.md#reproduce-the-study) | Commands to rebuild outputs and run the tests |

The equipment values and timing targets are illustrative. Field settings require a site-specific protection study.
