"""Balanced radial AC study. All impedances referred to the 11 kV side."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import root

BASE = Path(__file__).resolve().parents[1]
F = pd.read_csv(BASE / "data/feeders.csv").set_index("name")
KV, MVA = 11.0, 20.0
ZBASE = KV**2 / MVA
ZTR = ZBASE * complex(0.006, np.sqrt(0.08**2 - 0.006**2))
CABLE = (F.r_km + 1j * F.x_km) * F.km
MAIN_PICKUP = 1100
GRADING = 0.30
BREAKER = 0.06
SETTINGS = {"Baseline": (0.12, 0.09), "Coordinated": (0.075, 0.16)}


def power_flow(factor=1.0, offline=()):
    """Newton hybrid solve of rectangular PQ mismatches with a 33 kV slack."""
    if not 0 <= factor <= 1.5:
        raise ValueError("Demand factor outside study range")
    demand = factor * F.mw.where(~F.index.isin(offline), 0)
    loads = demand * (1 + 1j * np.tan(np.arccos(F.pf)))
    z = np.r_[ZTR, CABLE.to_numpy()] / ZBASE
    parents = np.array([0] + [1] * len(F))
    n = len(z)
    incidence = np.eye(n + 1)[parents] - np.eye(n + 1)[1:]
    Y = incidence.T @ np.diag(1 / z) @ incidence

    def volts(x):
        return np.r_[1, x[:n] + 1j * x[n:]]

    def mismatch(x):
        v = volts(x)
        s = (v * np.conj(Y @ v))[1:] + np.r_[0, loads] / MVA
        return np.r_[s.real, s.imag]

    sol = root(mismatch, np.r_[np.ones(n), np.zeros(n)], tol=1e-11)
    if np.max(np.abs(sol.fun)) > 1e-8 or not np.isfinite(sol.fun).all():
        raise ArithmeticError("Load flow failed to converge")
    v = volts(sol.x)
    amps = np.abs((incidence @ v) / z) * MVA * 1000 / (np.sqrt(3) * KV)
    losses = 3 * (amps / 1000) ** 2 * z.real * ZBASE
    frame = pd.DataFrame(
        dict(
            MW=demand,
            kV=np.abs(v[2:]) * KV,
            A=amps[1:],
            loading_pct=100 * amps[1:] / F.ampacity,
            loss_kW=losses[1:] * 1000,
        )
    )
    frame.loc[frame.MW == 0, "kV"] = np.nan
    source = np.conj((Y @ v)[0]) * MVA
    return frame, dict(
        bus_kV=abs(v[1]) * KV,
        transformer_pct=abs(source) / MVA * 100,
        source_MW=source.real,
        loss_kW=losses.sum() * 1000,
        demand_MW=demand.sum(),
        residual=max(abs(sol.fun)),
        main_A=amps[0],
    )


def idmt(amps, pickup, tms):
    if pickup <= 0 or tms <= 0:
        raise ValueError("Positive pickup and time multiplier required")
    return 0.14 * tms / ((amps / pickup) ** 0.02 - 1) if amps > pickup else np.inf


def fault_current(feeder, percent, kind, grid_mva):
    if not (0 <= percent <= 100 and grid_mva > 0 and kind in ["3-phase", "Line-line"]):
        raise ValueError("Invalid fault case")
    # Nominal voltage, equal positive and negative sequence impedance, X/R = 10.
    zg = (KV**2 / grid_mva) * (1 + 10j) / np.sqrt(101)
    z = zg + ZTR + CABLE[feeder] * percent / 100
    return (
        1000 * KV / (np.sqrt(3) * abs(z)) * (1 if kind == "3-phase" else np.sqrt(3) / 2)
    )


def identify(currents):
    candidates = [k for k, a in currents.items() if a > F.at[k, "pickup"]]
    return candidates[0] if len(candidates) == 1 else None


def simulate(
    feeder="Rolling mill",
    percent=75,
    kind="3-phase",
    grid_mva=500,
    factor=1.0,
    settings=SETTINGS["Coordinated"],
    minutes=30,
    failed=False,
):
    if minutes < 0 or not 0 < factor <= 1.2:
        raise ValueError(
            "Use nonnegative outage duration and a demand factor above 0 and at most 1.2"
        )
    pre, totals = power_flow(factor)
    amps = fault_current(feeder, percent, kind, grid_mva)
    readings = pre.A.copy()
    readings.loc[feeder] = amps
    detected = identify(readings)
    if detected is None:
        raise ValueError("Ambiguous pickup. Check loading or source strength.")
    local = idmt(amps, F.at[detected, "pickup"], settings[0])
    main = idmt(amps, MAIN_PICKUP, settings[1])
    # A latched backup command during primary breaker travel also trips the main.
    isolated = not failed and local + BREAKER < main
    clear = (main if failed else min(main, local)) + BREAKER
    if not np.isfinite(clear):
        raise ValueError("Fault is not cleared by this scheme")
    retained = totals["demand_MW"] - pre.at[detected, "MW"] if isolated else 0.0
    lost = totals["demand_MW"] - retained
    return dict(
        feeder=detected,
        location_pct=percent,
        fault=kind,
        source_MVA=grid_mva,
        fault_kA=amps / 1000,
        primary_ms=1000 * local,
        backup_ms=1000 * main,
        margin_ms=(main - local) * 1000,
        graded=bool(main - local >= GRADING and not failed and np.isfinite(main)),
        trip=detected if isolated else "Main incomer",
        clear_ms=clear * 1000,
        retained_MW=retained,
        interrupted_MW=lost,
        unserved_MWh=lost * minutes / 60,
        healthy_out=0 if isolated else len(F) - 1,
    )


def sweep():
    rows = []
    for feeder in F.index:
        for position in range(10, 101, 10):
            for fault in ("3-phase", "Line-line"):
                for grid in (250, 500, 750):
                    for name, pair in SETTINGS.items():
                        rows.append(
                            dict(
                                plan=name,
                                **simulate(
                                    feeder, position, fault, grid, settings=pair
                                ),
                            )
                        )
    return pd.DataFrame(rows)
