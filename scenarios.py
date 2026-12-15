"""
Part 5: Scenario experiments S0 to S4.
Run:  python scenarios.py
Every scenario uses the same 30 seeds (common random numbers).
"""
import csv, os
from boss_sim import Scenario, run_scenario, summarize, clock

REPS = 30
ASSESSOR_DAY, DAYS = 900, 13

def extra(n):  # job-order assessors above the current 6
    return max(0, n - 6) * ASSESSOR_DAY * DAYS

def targets(s):
    t1 = s["avg_time_in_boss"][0] <= 45
    t2 = s["pct_within_2h"][0] >= 95
    t3 = s["last_release_min"][0] <= 540
    return t1, t2, t3

def evaluate(sc):
    s = summarize(run_scenario(sc, REPS))
    return s, targets(s)

# S1 search: smallest number of assessors that meets all targets
print("S1 search (assessors 6 to 10)")
s1_n = None
for n in range(6, 11):
    s, t = evaluate(Scenario(name=f"{n} assessors", assessors=n))
    print(f"  {n} assessors: avg {s['avg_time_in_boss'][0]:5.1f} min, within 2 h {s['pct_within_2h'][0]:5.1f}%, "
          f"last {clock(s['last_release_min'][0])}, overtime days {100*s['overtime_day'][0]:3.0f}%  targets {t}")
    if all(t) and s1_n is None:
        s1_n = n

scenarios = [
    Scenario(name="S0 Baseline (6 assessors)"),
    Scenario(name=f"S1 More assessors ({s1_n})", assessors=s1_n, season_cost=extra(s1_n)),
    Scenario(name="S2 Online pre-assessment (40%)", online_adoption=0.40, season_cost=150_000),
    Scenario(name="S3 Appointment slots (41/hr even)", even_arrivals=True, season_cost=50_000),
    Scenario(name="S4 e-BOSS 40% + 7 assessors (chosen)", online_adoption=0.40, assessors=7, season_cost=150_000 + extra(7)),
    # Other S4 combinations tested before choosing
    Scenario(name="Alt A: 7 assessors + appointments", assessors=7, even_arrivals=True, season_cost=extra(7) + 50_000),
    Scenario(name="Alt B: e-BOSS 40% + express lane (1 of 6)", online_adoption=0.40, assessors=5, express_assessors=1, season_cost=150_000),
    Scenario(name="Alt C: e-BOSS 40% + appointments", online_adoption=0.40, even_arrivals=True, season_cost=200_000),
]

os.makedirs("results", exist_ok=True)
rows_out = []
print()
hdr = f"{'Scenario':40s}{'Avg time':>15s}{'<=2h %':>14s}{'Last release':>14s}{'OT days':>8s}{'Assess util':>12s}{'Max A-queue':>12s}{'Cost':>10s}  T1 T2 T3"
print(hdr); print("-" * len(hdr))
for sc in scenarios:
    s, t = evaluate(sc)
    m = lambda k: s[k][0]; h = lambda k: s[k][1]
    print(f"{sc.name:40s}{m('avg_time_in_boss'):7.1f} ± {h('avg_time_in_boss'):4.1f}{m('pct_within_2h'):7.1f} ± {h('pct_within_2h'):3.1f}"
          f"{clock(m('last_release_min')):>14s}{100*m('overtime_day'):7.0f}%{100*m('assessment_utilization'):11.0f}%"
          f"{m('assessment_max_queue'):12.1f}{sc.season_cost:>10,.0f}  " + "  ".join("Y" if x else "N" for x in t))
    row = {"scenario": sc.name, "season_cost": sc.season_cost, "T1": t[0], "T2": t[1], "T3": t[2]}
    for k, (mean, hw) in s.items():
        row[k] = round(mean, 3); row[k + "_ci"] = round(hw, 3)
    rows_out.append(row)

with open("results/scenario_summary.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows_out for k in r))); w.writeheader(); w.writerows(rows_out)
print("\nSaved results/scenario_summary.csv")
