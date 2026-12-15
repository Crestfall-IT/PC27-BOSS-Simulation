# BOSS January Rush Simulation (PC27 Capstone)

Discrete-event simulation of the City of San Gabriel Business One-Stop Shop (BOSS), built in Python with SimPy.

## How to run

```bash
pip install -r requirements.txt
python boss_sim.py --reps 30   # baseline (S0), 30 replications
python verify.py               # Part 4: verification checks and validation vs Table 3
python scenarios.py            # Part 5: scenarios S0 to S4 and the assessor search
python sensitivity.py          # Part 5: sensitivity analysis
python dashboard.py            # D4 dashboard (run after scenarios.py and sensitivity.py)
```

On Windows, use `py` in place of `python`.

## Files

| File | Purpose |
| --- | --- |
| `boss_sim.py` | The simulation model and output analysis |
| `verify.py` | Verification checks (V1 to V6) and validation against the observed weekday |
| `scenarios.py` | Scenarios S0 to S4, other S4 combinations tested, season costs, target checks |
| `sensitivity.py` | Missing-documents rate, arrival volume and online adoption tests |
| `dashboard.py` | Builds the D4 dashboard (PNG and PDF) from the results files |
| `designs/` | Design files (D1 to D4) |
| `results/` | CSV outputs, created when the scripts run |
| `AI_USE_LOG.md` | Declaration of AI tool use |

## What the model covers

- One day. Arrivals run from 8:00 AM to the 4:00 PM gate close, and the run continues until the last applicant is released.
- Arrivals are Poisson, with a different rate each hour (50, 60, 55, 40, 25, 45, 35, 20 per hour).
- There are four staffed stations: Screening (3), Assessment (6), Payment (4) and Releasing (3). The service times follow Table 2 of the brief.
- Missing-documents loop: 15% of applicants leave after their first assessment and come back after Uniform(15, 45) minutes. They then go through a second assessment, which always passes.

## Outputs

- Average and maximum time in BOSS
- Percent of applicants who finish within 2 hours
- Time the last applicant is released
- Queue length waiting for assessment at 10:00 AM
- For each station: time-weighted average queue, maximum queue and utilization

## Assumptions

- Applicants who come back with the missing document rejoin the normal assessment line. They get no priority.
- Every queue is first-in, first-out, with no balking (leaving because the line is long) or reneging (giving up while waiting).
- Lunch breaks are staggered, so every station has full staff all day.
- Utilization is measured from 8:00 AM to the end of the day: the later of 4:00 PM or the last release.
- Walking time between stations is ignored.
- Every replication uses a fixed seed (1000, 1001, …), so results can be reproduced. The same seeds are reused across scenarios (common random numbers), which makes the comparisons fairer.

## Scenario settings

The `Scenario` class in `boss_sim.py` already supports the later experiments:

- Number of assessors (Option A)
- Express lane: assessors set aside for online applicants
- Online pre-assessment adoption (Option B)
- Even appointment arrivals (Option C)
- Missing-documents rate and arrival volume (for the sensitivity analysis)
