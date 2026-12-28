"""Build the README chart from the published fault sweep using the standard library."""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
with (ROOT / "reports/fault_sweep.csv").open(encoding="utf-8") as source:
    rows = list(csv.DictReader(source))


def position(ms):
    return 212 + 1.72 * ms


def minimum(feeder, plan):
    return min(
        float(row["margin_ms"])
        for row in rows
        if row["feeder"] == feeder and row["plan"] == plan
    )


feeders = sorted(
    {r["feeder"] for r in rows}, key=lambda name: minimum(name, "Baseline")
)
parts = [
    """<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="330" viewBox="0 0 1000 330" role="img" aria-labelledby="title">
<title id="title">Minimum backup minus primary relay operating time, by feeder</title>
<rect width="1000" height="330" rx="16" fill="#f2f6fa"/>
<g font-family="Arial, sans-serif" fill="#142e46">
<text x="32" y="42" font-weight="bold" font-size="23">Minimum relay margin by feeder</text>
<text x="32" y="70" font-size="16" fill="#48647b">60 fault conditions per feeder  ·  Time in milliseconds</text>
<circle cx="657" cy="41" r="7" fill="#bd492b"/><text x="673" y="47" font-size="17">Baseline</text>
<circle cx="802" cy="41" r="7" fill="#007668"/><text x="818" y="47" font-size="17">Coordinated</text>"""
]
for tick in range(0, 401, 100):
    x = position(tick)
    parts.append(
        f'<path d="M{x} 110V284" stroke="#d0dce7"/><text x="{x}" y="308" font-size="16" fill="#48647b" text-anchor="middle">{tick}</text>'
    )
for i, name in enumerate(feeders):
    y = 133 + 44 * i
    a, b = (minimum(name, plan) for plan in ("Baseline", "Coordinated"))
    x, z = position(a), position(b)
    parts.append(
        f'<text x="32" y="{y + 6}" font-size="18" font-weight="bold">{name}</text><path d="M{x} {y}H{z}" stroke="#b9cbd9" stroke-width="4"/>'
    )
    for point, value, colour, offset, anchor in [
        (x, a, "#bd492b", -15, "end"),
        (z, b, "#007668", 15, "start"),
    ]:
        parts.append(
            f'<circle cx="{point}" cy="{y}" r="8" fill="{colour}"/><text x="{point + offset}" y="{y + 6}" text-anchor="{anchor}" font-weight="bold" font-size="17" fill="{colour}">{value:.1f}</text>'
        )
target = position(300)
parts.append(
    f'<path d="M{target} 108V284" stroke="#25455f" stroke-width="2" stroke-dasharray="5,5"/><text x="{target}" y="98" font-size="16" text-anchor="middle" font-weight="bold">300 ms target</text></g></svg>'
)
(ROOT / "docs/relay-margins.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")
