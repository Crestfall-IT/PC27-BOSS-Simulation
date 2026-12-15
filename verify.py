"""
Part 4: Verification and validation checks for the BOSS model.
Run:  python verify.py
"""
import statistics as st
from boss_sim import Scenario, run_day, run_scenario, summarize, clock

REPS = 30
print("=" * 70)
print("VERIFICATION")
print("=" * 70)

# V1. Conservation: every arrival leaves with a permit
rows = run_scenario(Scenario(), REPS)
bad = [i + 1 for i, r in enumerate(rows) if r["arrived"] != r["served"]]
print(f"\nV1 Arrivals = departures in all {REPS} replications: {'PASS' if not bad else 'FAIL ' + str(bad)}")
print(f"   Replication 1: arrived {rows[0]['arrived']}, served {rows[0]['served']}")

# V2. Trace one applicant step by step (one without and one with the missing-documents loop)
out, stations, log = run_day(Scenario(), seed=1000, trace_people=True)
by_id = {}
for t, i, ev, note in log["trace"]:
    by_id.setdefault(i, []).append((t, ev, note))
normal = next(i for i, evs in sorted(by_id.items()) if len(evs) == 5)
looped = next(i for i, evs in sorted(by_id.items()) if len(evs) == 7)
for label, i in [("no missing document", normal), ("missing document", looped)]:
    print(f"\nV2 Trace of applicant #{i} ({label}):")
    prev = None
    for t, ev, note in by_id[i]:
        step = "" if prev is None else f"  (+{t - prev:5.1f} min)"
        print(f"   {clock(t):>8}  {ev:24s}{note}{step}")
        prev = t
    total = by_id[i][-1][0] - by_id[i][0][0]
    print(f"   Time in BOSS: {total:.1f} min")

# V3. Missing-documents rate 0% -> loop never used
rows0 = run_scenario(Scenario(missing_rate=0.0), REPS)
loops = sum(r["loops"] for r in rows0)
print(f"\nV3 Missing-documents rate 0%: loop used {loops} times in {REPS} replications: {'PASS' if loops == 0 else 'FAIL'}")

# V4. Very few arrivals -> almost no waiting. Expected time = sum of mean service times
expected = 2 + 8 + 4 + 3 + 0.15 * (30 + 8)
rowsL = run_scenario(Scenario(arrival_factor=0.05), REPS)
sL = summarize(rowsL)
print(f"\nV4 Arrivals cut to 5% (about {sL['arrived'][0]:.0f} applicants per day):")
print(f"   Expected time with zero waiting: {expected:.1f} min")
print(f"   Model average time in BOSS:      {sL['avg_time_in_boss'][0]:.1f} ± {sL['avg_time_in_boss'][1]:.1f} min")
print(f"   Average assessment queue:        {sL['assessment_avg_queue'][0]:.3f} people")
ok = abs(sL['avg_time_in_boss'][0] - expected) < 3
print(f"   {'PASS' if ok else 'FAIL'}")

# V5. Sanity of statistics: utilization between 0 and 1, no negative queues
util_ok = all(0 <= r[f"{s}_utilization"] <= 1 for r in rows for s in ["screening", "assessment", "payment", "releasing"])
q_ok = all(q >= 0 for s in stations.values() for _, q in s.trace)
print(f"\nV5 Utilization within 0 to 100% and no negative queue lengths: {'PASS' if util_ok and q_ok else 'FAIL'}")

# V6. Missing-documents share matches the 15% input
share = st.mean(r["loops"] / r["arrived"] for r in rows) * 100
print(f"\nV6 Share of applicants using the loop: {share:.1f}% (input 15%)")

print("\n" + "=" * 70)
print("VALIDATION (baseline vs Table 3 observed weekday)")
print("=" * 70)
s = summarize(rows)
obs = {"served": 334, "avg_time_in_boss": 76, "assess_queue_10am": 31, "last_release_min": 550}
names = {"served": "Applicants served", "avg_time_in_boss": "Average time in BOSS (min)",
         "assess_queue_10am": "Waiting for assessment at 10 AM", "last_release_min": "Last release (min after 8 AM)"}
print(f"\n{'Measure':34s}{'Observed':>10s}{'Model mean':>12s}{'95% CI':>20s}{'Error %':>10s}")
for k, o in obs.items():
    m, hw = s[k]
    err = abs(m - o) / o * 100
    inside = "yes" if m - hw <= o <= m + hw else "no"
    print(f"{names[k]:34s}{o:>10}{m:>12.1f}{f'[{m-hw:.1f}, {m+hw:.1f}]':>20s}{err:>9.1f}%   observed inside CI: {inside}")
print(f"\nLast release: model {clock(s['last_release_min'][0])}, observed 5:10 PM")
