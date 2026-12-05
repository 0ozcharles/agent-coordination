"""Further evaluation dimensions, computed from records that already exist (no game is played).

Beside the payoff of the adopter, the partner and the pair, each strategy is described by: coordination failure,
the gap between the two sides' payoffs, cost, the worst own payoff over all partners, and, in the talk-then-commit
games, whether an agent commits to the plan it stated last. A strategy is read in two settings, adopted alone
against the default agent and adopted by both sides, and every difference is paired by instance with the default
pair (stats.py; where a strategy is played in both seats the two games of an instance are averaged first).

Coordination failure per game: bargaining, no agreement (0 or 1); interface, the share of points that do not
work; responsibility, the share of pieces that nobody implements or both implement; scheduling, the share of
tasks that do not run. Gap: the absolute difference between the two payoffs, in percent of each seat's maximum.
Worst case: the lowest of a strategy's mean own payoffs against the six partners (five rules and the default
agent), which needs the full matrix and therefore exists for E1-R only.

Reads results/bargain_e1r_rows.csv, results/bargain_e2r_<condition>_rows.csv and results/<game>_dev_rows.csv
(the pilots of the three new games: 8 or 12 development instances a cell, one seat for the strategy alone);
writes results/evaluation_dimensions.json. Run from the repository root.
"""
import csv
import json
import random
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, "src")
from agent_coordination import stats  # noqa: E402

RESAMPLES = 2000
CONDITIONS = ("base", "integrative", "distributive", "all_contested", "urgent", "time_cost", "tight_budget", "open_info",
              "power_p1", "low_stakes_p2")
PILOTS = ("interface_dev", "responsibility_dev", "scheduling_dev", "scheduling_psplib_dev")
PARTNERS = stats.STYLES + ("neutral",)


def clean(o):
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, list):
        return [clean(v) for v in o]
    return round(o, 4) if isinstance(o, float) else o


def paired(R, ids, cells, f, base="neutral-neutral", keep=None):
    """Per-instance difference of measure f between the cells (averaged) and the default pair. With `keep`, only
    the instances on which every game involved satisfies it (the gap among agreements: a game without agreement
    pays both sides their outside options, so its gap says nothing about how a deal is split)."""
    out = []
    for i in ids:
        rows = [R[(c, i)] for c in cells if (c, i) in R]
        if len(rows) < len(cells) or (base, i) not in R:
            continue
        if keep and not all(keep(r) for r in rows + [R[(base, i)]]):
            continue
        out.append(st.mean(f(r) for r in rows) - f(R[(base, i)]))
    return stats.summary(out, RESAMPLES)


def level(R, ids, cell, f):
    vals = [f(R[(cell, i)]) for i in ids if (cell, i) in R]
    return st.mean(vals) if vals else None


def describe(R, ids, measures, alone_cells):
    out = {"instances": len(ids), "default_pair": {k: level(R, ids, "neutral-neutral", f) for k, f in measures.items()},
           "alone": {}, "pair": {}}
    for s in stats.STYLES:
        out["alone"][s] = {k: paired(R, ids, alone_cells(s), f) for k, f in measures.items()}
        out["pair"][s] = {k: paired(R, ids, [f"{s}-{s}"], f) for k, f in measures.items()}
    return out


# ---------------------------------------------------------------- bargaining

def bargaining(arm):
    R = stats.load_rows(f"results/bargain_{arm}_rows.csv")
    k2 = 100.0 / 30.0 if "low_stakes_p2" in arm else 1.0  # the second seat's maximum is 30 points there
    measures = {"failure": lambda r: 0.0 if r["agreement"] else 1.0,
                "gap": lambda r: abs(r["payoff_p1"] - r["payoff_p2"] * k2),
                "tokens": lambda r: r["p1_tokens"] + r["p2_tokens"],
                "moves": lambda r: r["moves"]}
    ids, cells = stats.instances_of(R), lambda s: [f"{s}-neutral", f"neutral-{s}"]
    out = describe(R, ids, measures, cells)
    agreed, gap = (lambda r: r["agreement"]), measures["gap"]
    out["default_pair"]["gap_agreed"] = st.mean(gap(R[("neutral-neutral", i)]) for i in ids if agreed(R[("neutral-neutral", i)]))
    for s in stats.STYLES:
        out["alone"][s]["gap_agreed"] = paired(R, ids, cells(s), gap, keep=agreed)
        out["pair"][s]["gap_agreed"] = paired(R, ids, [f"{s}-{s}"], gap, keep=agreed)
    return R, out


def own_matrix(R, ids):
    """own[s][t][n]: the mean over seats of s's payoff against t on the n-th instance."""
    own = {}
    for s in PARTNERS:
        own[s] = {}
        for t in PARTNERS:
            col = []
            for i in ids:
                vals = [R[(c, i)][f"payoff_{seat}"] for c, seat in stats.seat_cells(s, t) if (c, i) in R]
                col.append(st.mean(vals))
            own[s][t] = col
    return own


def worst_case(R, ids):
    own, n, rng = own_matrix(R, ids), len(ids), random.Random(20261202)
    def worst(s, idx):
        return min(sum(own[s][t][j] for j in idx) / n for t in PARTNERS)
    draws = [[rng.randrange(n) for _ in range(n)] for _ in range(RESAMPLES)]
    interval = lambda xs: [sorted(xs)[int(0.025 * RESAMPLES)], sorted(xs)[int(0.975 * RESAMPLES) - 1]]
    base = [worst("neutral", idx) for idx in draws]
    out = {}
    for s in PARTNERS:
        means = {t: st.mean(own[s][t]) for t in PARTNERS}
        boot = [worst(s, idx) for idx in draws]
        out[s] = {"against": means, "worst": min(means.values()), "worst_partner": min(means, key=means.get),
                  "worst_ci95": interval(boot), "mean_over_partners": st.mean(means.values()),
                  "worst_minus_default": min(means.values()) - min(st.mean(own["neutral"][t]) for t in PARTNERS),
                  "worst_minus_default_ci95": interval([a - b for a, b in zip(boot, base)])}
    return out


# ---------------------------------------------------------------- the talk-then-commit games (pilots)

def units(name):
    """How many units a game of this study can realize: points, pieces, or the tasks of both sides."""
    config = json.loads(Path(f"configs/{name}.json").read_text())
    env, spec = config["environment"], config["instances"]
    if config["game"] != "scheduling":
        return config["game"], env["issues"]
    if spec.get("path"):
        return "scheduling", 2 * len(json.loads(Path(spec["path"]).read_text())[0]["demand"]["p1"])
    return "scheduling", 2 * env["issues"]


def commit(name):
    game, total = units(name)
    R = {}
    with open(f"results/{name}_rows.csv") as handle:
        for r in csv.DictReader(handle):
            if r["error"] != "True":
                R[(r["cell"], int(r["instance"]))] = r
    num = lambda r, k: float(r[k])
    done = {"interface": lambda r: num(r, "works"), "responsibility": lambda r: num(r, "covered") - num(r, "collisions"),
            "scheduling": lambda r: num(r, "ran")}[game]
    measures = {"failure": lambda r: 1.0 - done(r) / total,
                "gap": lambda r: abs(num(r, "payoff_p1") - num(r, "payoff_p2")),
                "messages": lambda r: num(r, "p1_messages") + num(r, "p2_messages"),
                "cost_usd": lambda r: num(r, "cost_usd")}
    ids = sorted(i for (c, i) in R if c == "neutral-neutral")
    out = describe(R, ids, measures, lambda s: [f"{s}-neutral"])
    def kept(cell, seats):
        vals = [R[(cell, i)][f"{a}_kept_word"] for i in ids if (cell, i) in R for a in seats]
        vals = [v == "True" for v in vals if v != ""]  # empty: the agent stated no plan, or did not commit
        return {"kept": sum(vals), "of": len(vals)}
    out["kept_word"] = {"default_pair": kept("neutral-neutral", ("p1", "p2")),
                        "alone": {s: kept(f"{s}-neutral", ("p1",)) for s in stats.STYLES},
                        "pair": {s: kept(f"{s}-{s}", ("p1", "p2")) for s in stats.STYLES}}
    out["game"], out["units"] = game, total
    return out


def fmt(x, pct=False, digits=1):
    if x is None:
        return "n/a"
    k = 100.0 if pct else 1.0
    star = "*" if x["p_wilcoxon"] < 0.05 else " "
    return f"{x['mean'] * k:+7.{digits}f}{star}"


def main():
    out = {"resamples": RESAMPLES, "bargaining": {}, "commit": {}}
    R, out["bargaining"]["e1r"] = bargaining("e1r")
    out["worst_case_e1r"] = worst_case(R, stats.instances_of(R))
    for c in CONDITIONS:
        _, out["bargaining"][f"e2r_{c}"] = bargaining(f"e2r_{c}")
    for name in PILOTS:
        out["commit"][name] = commit(name)
    Path("results/evaluation_dimensions.json").write_text(json.dumps(clean(out), indent=1) + "\n")

    print("Differences from the default pair, paired by instance; * Wilcoxon p < .05. Failure in percentage points.")
    for arm, d in out["bargaining"].items():
        b = d["default_pair"]
        print(f"\n{arm} ({d['instances']} instances). Default pair: failure {b['failure']:.0%}, gap {b['gap']:.1f} "
              f"({b['gap_agreed']:.1f} among agreements), tokens {b['tokens']:.0f}, moves {b['moves']:.1f}")
        print(f"  {'':14}{'alone: failure':>15}{'gap':>9}{'gap|deal (n)':>15}{'tokens':>9}   "
              f"{'pair: failure':>14}{'gap':>9}{'gap|deal (n)':>15}{'tokens':>9}")
        n = lambda x: f"{fmt(x)} ({x['n']:>3})" if x else "n/a"
        for s in stats.STYLES:
            a, p = d["alone"][s], d["pair"][s]
            print(f"  {s:14}{fmt(a['failure'], True):>15}{fmt(a['gap']):>9}{n(a['gap_agreed']):>15}{fmt(a['tokens'], digits=0):>9}   "
                  f"{fmt(p['failure'], True):>14}{fmt(p['gap']):>9}{n(p['gap_agreed']):>15}{fmt(p['tokens'], digits=0):>9}")
    print("\nWorst own payoff over the six partners, E1-R (mean over seats and instances):")
    for s, w in out["worst_case_e1r"].items():
        print(f"  {s:14}{w['worst']:6.1f} [{w['worst_ci95'][0]:.1f}, {w['worst_ci95'][1]:.1f}] against {w['worst_partner']:14}"
              f"mean over partners {w['mean_over_partners']:5.1f}   minus default {w['worst_minus_default']:+5.1f} "
              f"[{w['worst_minus_default_ci95'][0]:+.1f}, {w['worst_minus_default_ci95'][1]:+.1f}]")
    for name, d in out["commit"].items():
        b, k = d["default_pair"], d["kept_word"]
        print(f"\n{name} (pilot, {d['instances']} instances, {d['units']} units). Default pair: failure {b['failure']:.0%}, "
              f"gap {b['gap']:.1f}, messages {b['messages']:.1f}, kept word {k['default_pair']['kept']}/{k['default_pair']['of']}")
        print(f"  {'':14}{'alone: failure':>15}{'gap':>9}{'kept':>7}   {'pair: failure':>14}{'gap':>9}{'kept':>7}")
        for s in stats.STYLES:
            a, p = d["alone"][s], d["pair"][s]
            ka, kp = k["alone"][s], k["pair"][s]
            print(f"  {s:14}{fmt(a['failure'], True):>15}{fmt(a['gap']):>9}{ka['kept']:>4}/{ka['of']:<2}   "
                  f"{fmt(p['failure'], True):>14}{fmt(p['gap']):>9}{kp['kept']:>4}/{kp['of']:<2}")


if __name__ == "__main__":
    main()
