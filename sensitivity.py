"""
Part 5: Sensitivity analysis. Effect on average time in BOSS.
Run:  python sensitivity.py
"""
import csv, os
from boss_sim import Scenario, run_scenario, summarize, clock

REPS = 30
rows = []
def run(test, level, sc):
    s = summarize(run_scenario(sc, REPS))
    m, hw = s["avg_time_in_boss"]
    rows.append({"test": test, "level": level, "scenario": sc.name, "avg_time": round(m, 2), "ci": round(hw, 2),
                 "pct_within_2h": round(s["pct_within_2h"][0], 2), "last_release": clock(s["last_release_min"][0])})
    print(f"  {test:22s} {level:>8s}  {sc.name:22s} avg {m:6.1f} ± {hw:4.1f} min  within 2 h {s['pct_within_2h'][0]:5.1f}%  last {clock(s['last_release_min'][0])}")

print("Missing-documents rate (S0 baseline and S1 recommended, 7 assessors)")
for r in [0.05, 0.10, 0.15, 0.20, 0.25]:
    run("Missing-documents rate", f"{r:.0%}", Scenario(name="S0 (6 assessors)", missing_rate=r))
    run("Missing-documents rate", f"{r:.0%}", Scenario(name="S1 (7 assessors)", assessors=7, missing_rate=r))

print("\nArrival volume")
for f in [0.8, 0.9, 1.0, 1.1, 1.2]:
    lvl = "as given" if f == 1.0 else f"{(f-1):+.0%}"
    run("Arrival volume", lvl, Scenario(name="S0 (6 assessors)", arrival_factor=f))
    run("Arrival volume", lvl, Scenario(name="S1 (7 assessors)", assessors=7, arrival_factor=f))

print("\nOnline adoption")
for a in [0.20, 0.40, 0.60]:
    run("Online adoption", f"{a:.0%}", Scenario(name="S2 (6 assessors)", online_adoption=a))
    run("Online adoption", f"{a:.0%}", Scenario(name="S4 (7 assessors)", online_adoption=a, assessors=7))

os.makedirs("results", exist_ok=True)
with open("results/sensitivity.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("\nSaved results/sensitivity.csv")
