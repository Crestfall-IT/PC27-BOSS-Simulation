"""
PC27 Capstone - City of San Gabriel BOSS (Business One-Stop Shop) simulation.
Discrete-event simulation of one January day, built with SimPy.

Time unit: minutes after 8:00 AM (t=0 is 8:00 AM, t=480 is 4:00 PM gate close).
"""
import argparse, csv, math, random, statistics as st
from dataclasses import dataclass, field, asdict
import simpy

# ---------------- Input data (Tables 1 and 2 of the brief) ----------------
HOURLY_RATES = [50, 60, 55, 40, 25, 45, 35, 20]   # applicants per hour, 8 AM - 4 PM
GATE_CLOSE = 480                                   # 4:00 PM
STATIONS = ["screening", "assessment", "payment", "releasing"]

@dataclass
class Scenario:
    name: str = "S0 Baseline"
    screeners: int = 3
    assessors: int = 6
    tellers: int = 4
    releasers: int = 3
    missing_rate: float = 0.15            # walk-in applicants missing a document
    arrival_factor: float = 1.0           # multiply hourly rates (sensitivity)
    even_arrivals: bool = False           # Option C: ~41/hr evenly 8 AM - 4 PM
    even_rate: float = 41.0
    online_adoption: float = 0.0          # Option B: share who pre-assess online
    online_missing_rate: float = 0.05
    express_assessors: int = 0            # S4 idea: assessors moved to an express lane for online applicants
    season_cost: float = 0.0              # pesos, whole season

# Service-time distributions (minutes). random.triangular(low, high, mode)
def t_screen(r):  return r.uniform(1, 3)
def t_assess(r):  return r.triangular(4, 13, 7)
def t_assess_online(r): return r.triangular(2, 5, 3)
def t_missing(r): return r.uniform(15, 45)
def t_pay(r):     return r.triangular(2, 6, 4)
def t_release(r): return r.uniform(2, 4)


class Station:
    """A SimPy resource plus exact, time-weighted statistics on queue and busy servers."""
    def __init__(self, env, name, capacity):
        self.env, self.name, self.capacity = env, name, capacity
        self.res = simpy.Resource(env, capacity)
        self.q = 0; self.busy = 0
        self.q_max = 0
        self._last = 0.0; self.q_area = 0.0; self.busy_area = 0.0
        self.trace = [(0.0, 0)]           # (time, queue length) for the over-the-day chart

    def _update(self):
        now = self.env.now
        self.q_area += self.q * (now - self._last)
        self.busy_area += self.busy * (now - self._last)
        self._last = now

    def serve(self, duration):
        """Generator: wait in line, get served for `duration` minutes, leave."""
        self._update(); self.q += 1; self.q_max = max(self.q_max, self.q)
        self.trace.append((self.env.now, self.q))
        with self.res.request() as req:
            yield req
            self._update(); self.q -= 1; self.busy += 1
            self.trace.append((self.env.now, self.q))
            yield self.env.timeout(duration)
            self._update(); self.busy -= 1

    def finish(self, end):
        self.env_end = end
        self._update()
        return {
            "avg_queue": self.q_area / end,
            "max_queue": self.q_max,
            "utilization": self.busy_area / (self.capacity * end),
        }

    def queue_at(self, t):
        """Queue length at time t (from the trace)."""
        val = 0
        for (time, q) in self.trace:
            if time <= t: val = q
            else: break
        return val


def run_day(sc: Scenario, seed: int, trace_people=False):
    rng = random.Random(seed)
    env = simpy.Environment()
    st_ = {
        "screening":  Station(env, "screening",  sc.screeners),
        "assessment": Station(env, "assessment", sc.assessors),
        "payment":    Station(env, "payment",    sc.tellers),
        "releasing":  Station(env, "releasing",  sc.releasers),
    }
    if sc.express_assessors > 0:
        st_["express"] = Station(env, "express", sc.express_assessors)
    log = {"arrived": 0, "done": 0, "loops": 0, "times": [], "last": 0.0, "trace": []}

    def applicant(i):
        t0 = env.now
        online = rng.random() < sc.online_adoption
        missing = rng.random() < (sc.online_missing_rate if online else sc.missing_rate)
        assess = t_assess_online if online else t_assess
        a_st = st_["express"] if (online and "express" in st_) else st_["assessment"]
        ev = [(t0, i, "arrive", "online" if online else "walk-in")]

        yield from st_["screening"].serve(t_screen(rng));           ev.append((env.now, i, "screened", ""))
        yield from a_st.serve(assess(rng));                         ev.append((env.now, i, "assessed #1", ""))
        if missing:
            log["loops"] += 1
            yield env.timeout(t_missing(rng));                      ev.append((env.now, i, "back with missing doc", ""))
            yield from a_st.serve(assess(rng));                     ev.append((env.now, i, "assessed #2 (pass)", ""))
        yield from st_["payment"].serve(t_pay(rng));                ev.append((env.now, i, "paid", ""))
        yield from st_["releasing"].serve(t_release(rng));          ev.append((env.now, i, "permit released", ""))

        log["done"] += 1
        log["times"].append(env.now - t0)
        log["last"] = max(log["last"], env.now)
        if trace_people: log["trace"].extend(ev)

    def arrivals():
        """Non-homogeneous Poisson arrivals, piecewise-constant hourly rates."""
        i = 0
        if sc.even_arrivals:
            periods = [(0, GATE_CLOSE, sc.even_rate * sc.arrival_factor)]
        else:
            periods = [(h * 60, (h + 1) * 60, r * sc.arrival_factor) for h, r in enumerate(HOURLY_RATES)]
        for start, end, rate in periods:
            if env.now < start: yield env.timeout(start - env.now)
            while True:
                gap = rng.expovariate(rate / 60.0)
                if env.now + gap >= end:
                    yield env.timeout(end - env.now); break
                yield env.timeout(gap)
                i += 1; log["arrived"] += 1
                env.process(applicant(i))

    env.process(arrivals())
    env.run()
    end = max(env.now, GATE_CLOSE)
    out = {
        "arrived": log["arrived"], "served": log["done"], "loops": log["loops"],
        "avg_time_in_boss": st.mean(log["times"]) if log["times"] else 0.0,
        "pct_within_2h": 100 * sum(t <= 120 for t in log["times"]) / max(1, len(log["times"])),
        "max_time_in_boss": max(log["times"]) if log["times"] else 0.0,
        "last_release_min": log["last"],
        "overtime_day": 1.0 if log["last"] > 540 else 0.0,
        "assess_queue_10am": st_["assessment"].queue_at(120),
    }
    for name, s in st_.items():
        for k, v in s.finish(end).items():
            out[f"{name}_{k}"] = v
    return out, st_, log


# ---------------- Output analysis ----------------
T975 = {2:12.706,3:4.303,4:3.182,5:2.776,6:2.571,7:2.447,8:2.365,9:2.306,10:2.262,
        11:2.228,12:2.201,13:2.179,14:2.160,15:2.145,20:2.093,25:2.064,30:2.045}
def t_crit(n):
    keys = sorted(k for k in T975 if k <= n)
    return T975[keys[-1]] if keys else 1.96

def summarize(rows):
    n = len(rows); res = {}
    for k in rows[0]:
        vals = [r[k] for r in rows]
        m = st.mean(vals); sd = st.stdev(vals) if n > 1 else 0.0
        hw = t_crit(n) * sd / math.sqrt(n)
        res[k] = (m, hw)
    return res

def clock(minutes):
    total = 8 * 60 + minutes
    h, m = divmod(int(round(total)), 60)
    return f"{(h - 1) % 12 + 1}:{m:02d} {'AM' if h < 12 else 'PM'}"

def run_scenario(sc, reps=30, base_seed=1000):
    """Seeds base_seed+0..reps-1 are reused across scenarios (common random numbers)."""
    return [run_day(sc, base_seed + r)[0] for r in range(reps)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Run the BOSS baseline simulation")
    ap.add_argument("--reps", type=int, default=30)
    ap.add_argument("--out", default="results/baseline_replications.csv")
    a = ap.parse_args()

    sc = Scenario()
    rows = run_scenario(sc, a.reps)
    import os; os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["rep"] + list(rows[0])); w.writeheader()
        for i, r in enumerate(rows): w.writerow({"rep": i + 1, **r})

    s = summarize(rows)
    print(f"{sc.name}: {a.reps} replications, mean ± 95% CI half-width\n")
    for k, (m, hw) in s.items():
        print(f"  {k:28s} {m:9.2f} ± {hw:.2f}")
    print(f"\n  Last release ≈ {clock(s['last_release_min'][0])}")
