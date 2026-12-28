"""Interactive industrial distribution and protection study."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from src.grid import BASE, MAIN_PICKUP, SETTINGS, F, idmt, power_flow, simulate

st.set_page_config(page_title="Feeder protection lab", layout="wide")
st.markdown(
    """<style>.block-container{padding-top:2.6rem;max-width:1400px}
[data-testid="stMetric"]{padding:12px 16px;border:1px solid #dde4eb;border-radius:12px}
[data-testid="stMetricValue"]{font-size:1.75rem} h1{letter-spacing:-1.3px}</style>""",
    unsafe_allow_html=True,
)
with st.sidebar:
    st.caption("POWER SYSTEMS   /   01")
    st.header("Fault scenario")
    feeder = st.selectbox("Faulted feeder", F.index)
    kind = st.radio("Short circuit", ["3-phase", "Line-line"], horizontal=True)
    pos = st.slider("Distance along feeder (%)", 5, 100, 75, 5)
    grid = st.select_slider(
        "Grid short-circuit capacity (MVA)", [250, 500, 750], value=500
    )
    factor = st.slider("Plant demand (%)", 50, 120, 100, 5) / 100
    mins = st.slider("Assumed outage (minutes)", 5, 120, 30, 5)
    plan = st.radio(
        "Relay settings", ["Coordinated", "Baseline", "Custom"], horizontal=True
    )
    if plan == "Custom":
        pair = (
            st.slider("Feeder TMS", 0.03, 0.30, 0.075, 0.005, format="%.3f"),
            st.slider("Incomer TMS", 0.03, 0.40, 0.16, 0.005, format="%.3f"),
        )
    else:
        pair = SETTINGS[plan]
    failed = st.checkbox("Simulate a stuck feeder breaker")
    st.caption("Educational simulation only. All plant parameters are hypothetical.")
pre, stats = power_flow(factor)


def run(tms):
    return simulate(feeder, pos, kind, grid, factor, tms, mins, failed)


r = run(pair)
base = run(SETTINGS["Baseline"])
main = r["trip"] == "Main incomer"
st.caption("INDUSTRIAL DISTRIBUTION     /     33 kV → 11 kV     /     20 MVA")
st.title("Feeder protection lab")
st.write(f"{feeder}  ·  {kind} fault at {pos}% of the route  ·  {plan} settings")
cols = st.columns(4)
for col, (label, key, unit, fmt) in zip(
    cols,
    [
        ("Fault current", "fault_kA", "kA", 2),
        ("Clearing time", "clear_ms", "ms", 0),
        ("Grading margin", "margin_ms", "ms", 0),
        ("Load retained", "retained_MW", "MW", 2),
    ],
):
    col.metric(label, f"{r[key]:.{fmt}f} {unit}")
tabs = st.tabs(
    ["Single-line diagram", "Relay coordination", "Load flow", "Study results"]
)
with tabs[0]:
    if failed:
        st.error(
            "Primary breaker failed. Backup protection disconnected all four feeders."
        )
    elif main:
        st.error(
            "The main trip was issued before the local breaker finished opening. All feeders lost supply."
        )
    elif r["graded"]:
        st.success(
            f"{feeder} isolated. All three healthy feeders stay energized. The 300 ms grading target is met."
        )
    else:
        st.warning(
            "The local breaker clears first, but the relay margin is below the 300 ms study target."
        )

    def line(x1, y1, x2, y2, c, w=3):
        return f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{c}" stroke-width="{w}"/>'

    def text(x, y, s, c="#18344b", size=15):
        return f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" text-anchor="middle" font-family="Arial" font-weight="600">{s}</text>'

    teal, gray, red = "#00796b", "#8596a6", "#bf4526"
    bus = gray if main else teal
    svg = '<svg viewBox="0 0 920 306" width="100%" style="background:#f4f8fb;border-radius:14px">'
    svg += text(460, 24, "33 kV  •  Grid") + line(460, 32, 460, 44, teal)
    for y in (56, 72):
        svg += f'<circle cx="460" cy="{y}" r="13" fill="none" stroke="{teal}" stroke-width="3"/>'
    svg += (
        text(564, 67, "T1  /  20 MVA")
        + line(460, 85, 460, 96, teal)
        + line(460, 96, 479 if main else 460, 116, bus)
    )
    svg += text(345, 110, "MAIN  /  " + ("OPEN" if main else "CLOSED"), bus, 13)
    svg += (
        line(460, 116, 460, 133, bus)
        + line(68, 133, 862, 133, bus, 6)
        + text(811, 119, "11 kV BUS", bus, 13)
    )
    for i, f in enumerate(F.index):
        x = 115 + 230 * i
        fault = f == r["feeder"]
        color = red if fault else bus
        opened = fault and not failed and r["primary_ms"] < r["backup_ms"] + 60
        svg += line(x, 136, x, 162, bus) + line(
            x, 162, x + 19 if opened else x, 186, color
        )
        svg += line(x, 186, x, 221, color) + text(
            x + 47,
            178,
            "STUCK" if fault and failed else ("OPEN" if opened else "CLOSED"),
            color,
            11,
        )
        if fault:
            svg += text(x, 218, "⚡", red, 27)
        svg += text(x, 247, f) + text(
            x, 271, ("FAULT" if fault else "OFFLINE" if main else "ONLINE"), color, 13
        )
        svg += text(x, 292, f"{pre.at[f, 'MW']:.2f} MW demand", size=12)
    st.markdown(svg + "</svg>", unsafe_allow_html=True)
    st.caption(
        "Post-trip state • Teal indicates supply, orange marks the fault and grey indicates a disconnected circuit."
    )
    st.write(
        f"Estimated unserved energy over {mins} minutes is **{r['unserved_MWh']:.2f} MWh**. "
        f"The baseline estimate is {base['unserved_MWh']:.2f} MWh under the same conditions."
    )
    report = pd.DataFrame([dict(plan="Baseline", **base), dict(plan="Selected", **r)])
    report["feeder_TMS"] = [SETTINGS["Baseline"][0], pair[0]]
    report["main_TMS"] = [SETTINGS["Baseline"][1], pair[1]]
    report["failed_breaker"] = failed
    report["minutes"] = mins
    report["demand_pct"] = factor * 100
    st.download_button(
        "Download case report", report.to_csv(index=False), "fault_case.csv"
    )
with tabs[1]:
    fig = go.Figure()
    for label, pick, tms, c in [
        ("Feeder", F.at[feeder, "pickup"], pair[0], teal),
        ("Incomer", MAIN_PICKUP, pair[1], red),
    ]:
        x = np.geomspace(pick * 1.08, 20000, 180)
        fig.add_scatter(
            x=x / 1000, y=[idmt(a, pick, tms) for a in x], name=label, line_color=c
        )
    fig.add_vline(x=r["fault_kA"], line_dash="dot", annotation_text="Fault")
    fig.update_xaxes(type="log", title="Current (kA)")
    fig.update_yaxes(type="log", title="Relay time (s)")
    fig.update_layout(height=365, margin=dict(t=30, b=45), legend_orientation="h")
    st.plotly_chart(fig, width="stretch")
    st.write(
        f"Local relay {r['primary_ms']:.1f} ms  ·  Backup relay {r['backup_ms']:.1f} ms  ·  Breaker travel 60 ms"
    )
    st.latex(r"t=\frac{0.14\,\mathrm{TMS}}{(I/I_p)^{0.02}-1}")
    st.caption(
        "The 300 ms design margin is a study assumption. The backup can latch during breaker travel even when its relay operates second."
    )
with tabs[2]:
    st.subheader("Before the fault")
    st.write(
        f"Bus {stats['bus_kV']:.3f} kV  ·  Transformer {stats['transformer_pct']:.1f}%  ·  Losses {stats['loss_kW']:.1f} kW"
    )
    st.dataframe(pre.round(3), width="stretch")
    if main:
        st.info("After tripping, all loads are disconnected.")
    else:
        st.subheader("After isolation")
        st.dataframe(power_flow(factor, [feeder])[0].round(3), width="stretch")
    with st.expander("Feeder input parameters"):
        st.dataframe(F)
with tabs[3]:
    st.write(
        "Fixed study at nominal demand with working breakers and a 30-minute interruption assumption. Sidebar settings apply only to the interactive case."
    )
    st.dataframe(pd.read_csv(BASE / "reports/summary.csv").round(3), hide_index=True)
    st.download_button(
        "Download all 480 scenario rows",
        (BASE / "reports/fault_sweep.csv").read_bytes(),
        "fault_sweep.csv",
    )
