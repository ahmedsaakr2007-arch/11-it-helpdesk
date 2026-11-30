"""Regenerate the four ServeDesk diagrams (needs Graphviz `dot` and matplotlib).

    python docs/make_diagrams.py
"""

from __future__ import annotations

import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "DejaVu Sans"
HEAD = f'bgcolor="white"; node [fontname="{FONT}", fontsize=11]; edge [fontname="{FONT}", fontsize=9, color="#54657a"];'

USE_CASE = f"""digraph usecase {{ rankdir=LR; {HEAD}
  emp [label="Employee", shape=box, style="rounded,filled", fillcolor="#DDF3E6"];
  agt [label="Agent", shape=box, style="rounded,filled", fillcolor="#DDEEFA"];
  mgr [label="Manager", shape=box, style="rounded,filled", fillcolor="#E6E6E6"];
  node [shape=ellipse, style=filled, fillcolor="white", color="#14766B"];
  a1 [label="Report an issue"]; a2 [label="Order from the catalog"]; a3 [label="Read knowledge, rate tickets"];
  node [color="#032D42"];
  b1 [label="Work incidents and SLAs"]; b2 [label="Problems and root cause"]; b3 [label="Plan and approve changes"]; b4 [label="Fulfil requests"]; b5 [label="Manage assets and articles"];
  node [color="#F08A24"];
  c1 [label="Dashboard"]; c2 [label="Reports"]; c3 [label="SLA targets and settings"];
  emp -> a1; emp -> a2; emp -> a3; agt -> b1; agt -> b2; agt -> b3; agt -> b4; agt -> b5; mgr -> c1; mgr -> c2; mgr -> c3;
}}"""

DATA_FLOW = f"""digraph dfd {{ rankdir=LR; {HEAD}
  user [label="Employee, agent or manager", shape=box];
  web [label="Browser app\\n(HTML, CSS, JS)", shape=ellipse, style=filled, fillcolor="#DDF3E6"];
  api [label="JSON API", shape=ellipse, style=filled, fillcolor="#E6E6E6"];
  hub [label="ServeDeskHub\\nrules H1-H20", shape=ellipse, style=filled, fillcolor="#DDEEFA"];
  db [label="SQLite\\n24 tables", shape=cylinder, style=filled, fillcolor="#FFF1CC"];
  user -> web [label="clicks"]; web -> api [label="fetch"]; api -> hub [label="call"]; hub -> db [label="SQL"]; db -> hub; hub -> api; api -> web [label="JSON"];
}}"""

ACTIVITY = f"""digraph act {{ rankdir=TB; {HEAD} node [shape=box, style="rounded,filled", fillcolor="white", color="#14766B"];
  subgraph cluster_u {{ label="Employee and agent"; style=filled; fillcolor="#F4F4F4"; a1 [label="Report an issue"]; a2 [label="Assign and work it"]; a3 [label="Resolve with code and notes"]; a4 [label="Rate the result"]; }}
  subgraph cluster_s {{ label="System"; style=filled; fillcolor="#DDF3E6"; b1 [label="H1-H3: priority and SLA clocks"]; b2 [label="H4-H6: clocks pause, stop"]; b3 [label="H7: code and notes needed"]; b4 [label="H9, H19: auto-close, one rating"]; }}
  a1 -> b1 -> a2 -> b2 -> a3 -> b3 -> a4 -> b4;
}}"""

def render_dot(name: str, src: str) -> None:
    path = os.path.join(HERE, name + ".dot")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(src)
    subprocess.run(["dot", "-Tpng", "-Gdpi=130", path, "-o", os.path.join(HERE, name + ".png")], check=True)


def sequence() -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    actors = ["Agent", "Browser", "API", "ServeDeskHub", "SQLite"]
    msgs = [(0, 1, "click Resolve"), (1, 2, "POST /api/incident/state"), (2, 3, "set_state()"), (3, 4, "check code and notes (H7)"), (4, 3, "ok"), (3, 4, "UPDATE incident, stop clocks"), (3, 3, "cascade to children (H12)"), (3, 2, "incident"), (2, 1, "JSON"), (1, 0, "state ribbon moves to Resolved")]
    fig, ax = plt.subplots(figsize=(11, 7))
    for i, a in enumerate(actors):
        ax.text(i, 0.3, a, ha="center", fontsize=11, bbox=dict(boxstyle="round", fc="#DDF3E6", ec="#14766B"))
        ax.plot([i, i], [0, -len(msgs) - 0.5], color="#9ca3af", lw=1, ls="--")
    for n, (a, b, t) in enumerate(msgs):
        y = -n - 0.5
        ax.annotate("", xy=(b, y), xytext=(a, y), arrowprops=dict(arrowstyle="->", color="#14766B"))
        ax.text((a + b) / 2, y + 0.1, t, ha="center", fontsize=9)
    ax.set_xlim(-0.5, 4.5)
    ax.set_ylim(-len(msgs) - 1, 1)
    ax.axis("off")
    fig.savefig(os.path.join(HERE, "03-sequence-diagram.png"), dpi=130, bbox_inches="tight")


if __name__ == "__main__":
    render_dot("01-use-case-diagram", USE_CASE)
    render_dot("02-activity-diagram", ACTIVITY)
    render_dot("04-data-flow-diagram", DATA_FLOW)
    sequence()
