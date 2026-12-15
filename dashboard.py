"""
D4 Decision dashboard for the Mayor, built from the simulation outputs.
Run after scenarios.py and sensitivity.py:
    python dashboard.py
Saves designs/D4_Dashboard.png and designs/D4_Dashboard.pdf
"""
import csv, os, statistics as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from boss_sim import Scenario, run_day, clock

REPS = 30
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
C_S0, C_S1, C_S4 = "#257de0", "#f47230", "#00b894"     # validated categorical slots 1 to 3
GOOD, BAD = "#008a17", "#c62828"

def read(path):
    with open(path) as f: return list(csv.DictReader(f))
scen = {r["scenario"].split()[0]: r for r in read("results/scenario_summary.csv")}
sens = read("results/sensitivity.csv")

# --- assessment queue over the day (mean of 30 replications, every 5 min) ---
GRID_T = list(range(0, 601, 5))
def queue_curve(sc):
    curves = []
    for r in range(REPS):
        _, stations, _ = run_day(sc, 1000 + r)
        curves.append([stations["assessment"].queue_at(t) for t in GRID_T])
    return [st.mean(c[i] for c in curves) for i in range(len(GRID_T))]
qc = {"S0": queue_curve(Scenario()),
      "S1": queue_curve(Scenario(assessors=7)),
      "S4": queue_curve(Scenario(online_adoption=0.4, assessors=7))}
os.makedirs("results", exist_ok=True)
with open("results/queue_over_day.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["minute", "clock", "S0", "S1", "S4"])
    for i, t in enumerate(GRID_T): w.writerow([t, clock(t)] + [round(qc[k][i], 2) for k in ("S0", "S1", "S4")])

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
fig = plt.figure(figsize=(16.5, 11.7), dpi=150)   # A3 landscape
fig.patch.set_facecolor("white")
fig.text(0.035, 0.965, "D4. Decision Dashboard: Beat the January Rush at the San Gabriel BOSS", fontsize=20, weight="bold", color=INK, va="top")
fig.text(0.035, 0.935, "Simulation results, 30 replications per scenario, mean with 95% confidence interval. Targets: average 45 min or less, "
         "95% within 2 hours, last release by 5:00 PM.", fontsize=11, color=INK2, va="top")

# ---------- KPI tiles ----------
def f(k, s): return float(scen[s][k])
kpis = [
    ("Average time in BOSS", "avg_time_in_boss", lambda v: f"{v:.1f} min", lambda v: v <= 45, "Target: 45 min or less"),
    ("Finished within 2 hours", "pct_within_2h", lambda v: f"{v:.1f}%", lambda v: v >= 95, "Target: at least 95%"),
    ("Last permit released", "last_release_min", lambda v: clock(v), lambda v: v <= 540, "Target: by 5:00 PM"),
    ("Season cost (13 days)", "season_cost", lambda v: f"PHP {v:,.0f}", None, "Target: lowest reasonable cost"),
]
rows = [("Today (S0)", "S0"), ("S1: 7 assessors", "S1"), ("S4: e-BOSS + 7", "S4")]
x0, wt, gap = 0.035, 0.225, 0.0117
for i, (title, key, fmt, ok, tgt) in enumerate(kpis):
    x = x0 + i * (wt + gap)
    ax = fig.add_axes([x, 0.745, wt, 0.165]); ax.axis("off")
    ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.04", transform=ax.transAxes,
                                facecolor="#f6f8fa", edgecolor="#d0d7de", linewidth=1))
    ax.text(0.05, 0.88, title, fontsize=12, weight="bold", color=INK, transform=ax.transAxes, va="top")
    ax.text(0.05, 0.70, tgt, fontsize=9, color=INK2, transform=ax.transAxes, va="top")
    for j, (lbl, s) in enumerate(rows):
        y = 0.47 - j * 0.17
        v = f(key, s)
        ax.text(0.05, y, lbl, fontsize=9.5, color=INK2, transform=ax.transAxes, va="center")
        ax.text(0.74, y, fmt(v), fontsize=12 if s != "S0" else 11, weight="bold", color=INK, transform=ax.transAxes, va="center", ha="right")
        if ok:
            good = ok(v)
            ax.text(0.95, y, ("✓ Met" if good else "✗ Missed"), fontsize=9.5, weight="bold",
                    color=GOOD if good else BAD, transform=ax.transAxes, va="center", ha="right")

# ---------- Bar chart: scenario comparison ----------
ax = fig.add_axes([0.05, 0.40, 0.40, 0.28])
order = [("S0", "S0 Today\n6 assessors\nPHP 0"), ("S1", "S1 More\nassessors (7)\nPHP 11,700"), ("S2", "S2 Online\npre-assessment\nPHP 150,000"),
         ("S3", "S3 Appointment\nslots\nPHP 50,000"), ("S4", "S4 e-BOSS +\n7 assessors\nPHP 161,700")]
vals = [f("avg_time_in_boss", s) for s, _ in order]; cis = [f("avg_time_in_boss_ci", s) for s, _ in order]
xs = range(len(order))
ax.bar(xs, vals, width=0.6, color=C_S0, edgecolor="white", linewidth=2, zorder=2)
ax.errorbar(xs, vals, yerr=cis, fmt="none", ecolor=INK, elinewidth=1.4, capsize=6, zorder=3)
for x, v, c in zip(xs, vals, cis):
    ax.text(x, v + c + 2, f"{v:.1f}", ha="center", fontsize=10, weight="bold", color=INK, bbox=dict(facecolor="white", edgecolor="none", pad=1))
ax.axhline(45, color=BAD, linestyle="--", linewidth=1.5, zorder=1)
ax.text(4.45, 46.5, "Target 45 min", color=BAD, fontsize=9, ha="right")
ax.set_xticks(list(xs)); ax.set_xticklabels([l for _, l in order], fontsize=9)
ax.set_ylim(0, 90); ax.set_ylabel("Average time in BOSS (minutes)")
ax.grid(axis="y", color=GRID, zorder=0)
ax.set_title("Average time in BOSS by scenario (error bars: 95% CI)", loc="left", fontsize=12, weight="bold", color=INK, pad=10)

# ---------- Line chart: assessment queue over the day ----------
ax = fig.add_axes([0.54, 0.40, 0.42, 0.28])
for k, c, nm in [("S0", C_S0, "Today (S0)"), ("S1", C_S1, "S1: 7 assessors"), ("S4", C_S4, "S4: e-BOSS + 7")]:
    ax.plot(GRID_T, qc[k], color=c, linewidth=2, label=nm, zorder=3)
    peak = max(range(len(GRID_T)), key=lambda i: qc[k][i])
    ax.plot(GRID_T[peak], qc[k][peak], "o", color=c, markersize=7, markeredgecolor="white", markeredgewidth=2, zorder=4)
    ax.text(GRID_T[peak] + 8, qc[k][peak] + 1.2, f"peak {qc[k][peak]:.0f}", color=INK, fontsize=9)
ax.axvline(480, color=INK2, linestyle=":", linewidth=1.2)
ax.text(486, 30, "Gate closes\n4:00 PM", fontsize=8.5, color=INK2, va="top")
ticks = list(range(0, 601, 60)); ax.set_xticks(ticks); ax.set_xticklabels([clock(t).replace(":00", "") for t in ticks])
ax.set_xlim(0, 600); ax.set_ylim(bottom=0)
ax.set_ylabel("People waiting for assessment"); ax.set_xlabel("Time of day")
ax.grid(color=GRID, zorder=0); ax.legend(frameon=False, loc="upper right", fontsize=9)
ax.set_title("Assessment queue over the day (mean of 30 days)", loc="left", fontsize=12, weight="bold", color=INK, pad=10)

# ---------- Sensitivity small multiples ----------
def panel(rect, test, sc_names, colors, xlabels, title):
    ax = fig.add_axes(rect)
    for sc, col in zip(sc_names, colors):
        pts = [r for r in sens if r["test"] == test and r["scenario"] == sc]
        y = [float(r["avg_time"]) for r in pts]; e = [float(r["ci"]) for r in pts]
        xs = range(len(pts))
        ax.errorbar(xs, y, yerr=e, color=col, linewidth=2, marker="o", markersize=6, markeredgecolor="white",
                    markeredgewidth=1.5, capsize=4, label=sc, zorder=3)
    ax.axhline(45, color=BAD, linestyle="--", linewidth=1.3, zorder=1)
    ax.set_xticks(range(len(xlabels))); ax.set_xticklabels(xlabels, fontsize=8.5)
    ax.set_ylim(0, 130); ax.grid(axis="y", color=GRID, zorder=0)
    ax.set_title(title, loc="left", fontsize=11, weight="bold", color=INK)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    return ax
a1 = panel([0.05, 0.075, 0.255, 0.20], "Missing-documents rate", ["S0 (6 assessors)", "S1 (7 assessors)"], [C_S0, C_S1],
           ["5%", "10%", "15%", "20%", "25%"], "Missing-documents rate")
a1.set_ylabel("Average time in BOSS (min)")
panel([0.35, 0.075, 0.255, 0.20], "Arrival volume", ["S0 (6 assessors)", "S1 (7 assessors)"], [C_S0, C_S1],
      ["−20%", "−10%", "as given", "+10%", "+20%"], "Arrival volume (+20% = deadline day)")
panel([0.65, 0.075, 0.13, 0.20], "Online adoption", ["S2 (6 assessors)", "S4 (7 assessors)"], ["#6a4ce2", C_S4],
      ["20%", "40%", "60%"], "Online adoption")
fig.text(0.05, 0.322, "Sensitivity: average time in BOSS as one input changes (dashed line: 45-min target)",
         fontsize=12, weight="bold", color=INK)

# ---------- Uncertainty note ----------
ax = fig.add_axes([0.81, 0.075, 0.155, 0.225]); ax.axis("off")
ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.04", transform=ax.transAxes,
                            facecolor="#fff8e1", edgecolor="#f2a600", linewidth=1.2))
note = ("\n\n"
        "• Each value is the mean of 30\n  simulated days, ± 95% CI.\n"
        "• The model matched one observed\n  day within 4.9% on average time.\n"
        "• On a +20% deadline day, S1\n  rises to 74.7 min. S4 stays at\n  30.8 min.\n"
        "• 6% to 10% of days still end\n  after 5:00 PM at any staffing,\n  from late missing documents.\n"
        "• Pilot the first 3 days to\n  confirm before full rollout.")
ax.text(0.06, 0.95, note, fontsize=8.8, color=INK, va="top", transform=ax.transAxes, linespacing=1.35)
ax.text(0.06, 0.95, "How sure are these numbers?", fontsize=9.5, weight="bold", color=INK, va="top", transform=ax.transAxes)

os.makedirs("designs", exist_ok=True)
fig.savefig("designs/D4_Dashboard.png", dpi=150, facecolor="white")
fig.savefig("designs/D4_Dashboard.pdf", facecolor="white")
print("Saved designs/D4_Dashboard.png and designs/D4_Dashboard.pdf")
