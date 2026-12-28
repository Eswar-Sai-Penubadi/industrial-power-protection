import pandas as pd
from src.grid import BASE, SETTINGS, power_flow, simulate, sweep

if __name__ == "__main__":
    out = BASE / "reports"
    out.mkdir(exist_ok=True)
    pre, metrics = power_flow()
    pre.to_csv(out / "load_flow.csv")
    df = sweep()
    df.to_csv(out / "fault_sweep.csv", index=False)
    summary = df.groupby("plan").agg(
        cases=("graded", "size"),
        main_trips=("healthy_out", lambda x: (x > 0).sum()),
        passed=("graded", "sum"),
        min_margin_ms=("margin_ms", "min"),
        mean_retained_MW=("retained_MW", "mean"),
        mean_unserved_MWh=("unserved_MWh", "mean"),
        max_clear_ms=("clear_ms", "max"),
    )
    summary.to_csv(out / "summary.csv")
    pd.DataFrame(
        [dict(plan=k, **simulate(settings=p)) for k, p in SETTINGS.items()]
    ).to_csv(out / "mill_case.csv", index=False)
    print(pre, metrics, summary.to_string(), sep="\n")
