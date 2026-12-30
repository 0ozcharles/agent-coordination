"""The tasks of the three talk-then-commit games, read across tasks (no game is played).

One task is a base game with one feature set to one level (configs/commit_tasks.json). For every task whose rows
exist (results/tasks/<study>_rows.csv, written by `python -m agent_coordination.commit <config> --report`), each
strategy is read against the default pair of that task, paired by instance (stats.py):

  alone   the strategy on one side and the default agent on the other, both seats: the strategy's own payoff, its
          partner's and the pair's, the two games of an instance averaged first; and each seat by itself, because in
          the tasks with unequal stakes or unequal power the two seats are different positions;
  pair    the strategy on both sides: the joint payoff.

Beside the payoffs: the default pair's joint payoff as a share of the largest one, coordination failure (the share
of points that do not work, of pieces nobody implements or both implement, of tasks that do not run), and how often
an agent given a rule follows it. Payoffs are in points of the task itself: where one side's stakes are scaled down,
so are its differences. With `--changes`, each task's differences are also set against the base task's.

Writes results/commit_tasks_pilot.json. Run from the repository root.

With `--e10`, the same reading of the formal study's tasks (configs/tasks_e10, rows under results/e10), written to
results/commit_tasks_e10.json with the pre-registered hypotheses of configs/commit_e10.json scored under
'hypotheses' once every task has rows: Wilcoxon p-values Holm-adjusted within family, counts and the correlation
against their fixed thresholds.

With `--records`, and the game records under runs/ in place, it also counts, for the agents given the compromising
rule in the interface game, how many of their commitments on points where the two sides want the same definition take
the agent's second-ranked one, under the rule text of the first round (runs/commit/tasks/<study>/round1) and under
the present one, and writes results/commit_tasks_compromising_check.json.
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
CONTROL = "neutral-neutral"
SEATS = ("p1", "p2")


def clean(o):
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    return round(o, 4) if isinstance(o, float) else o


def units(config):
    """How many units a game of this task can realize: points, pieces, or the tasks of both sides."""
    env, spec = config["environment"], config["instances"]
    if config["game"] != "scheduling":
        return env["issues"]
    if spec.get("path"):
        return 2 * len(json.loads(Path(spec["path"]).read_text())[0]["demand"]["p1"])
    return 2 * env["issues"]


def load(path):
    R = {}
    with open(path) as handle:
        for r in csv.DictReader(handle):
            if r["error"] != "True":
                R[(r["cell"], int(r["instance"]))] = r
    return R


def num(r, k):
    return float(r[k]) if r[k] != "" else 0.0


def task(config):
    game, total = config["game"], units(config)
    R = load(config["results_prefix"] + "_rows.csv")
    ids = sorted(i for (c, i) in R if c == CONTROL)
    done = {"interface": lambda r: num(r, "works"), "responsibility": lambda r: num(r, "covered") - num(r, "collisions"),
            "scheduling": lambda r: num(r, "ran")}[game]
    failure = lambda r: 1.0 - done(r) / total
    joint = lambda r: num(r, "joint")
    other = {"p1": "p2", "p2": "p1"}

    def diffs(pairs, f):
        """pairs: (cell, seat) per game of an instance; f(row, seat) is averaged over them and the default pair's
        value in the same seat is taken off. One difference per instance."""
        return {i: st.mean(f(R[(c, i)], seat) - f(R[(CONTROL, i)], seat) for c, seat in pairs)
                for i in ids if all((c, i) in R for c, _ in pairs)}

    def paired(pairs, f):
        return stats.summary(list(diffs(pairs, f).values()), RESAMPLES)

    own = lambda r, seat: num(r, f"payoff_{seat}")
    partner = lambda r, seat: num(r, f"payoff_{other[seat]}")
    whole = lambda f: (lambda r, seat: f(r))

    def followed(cells):
        vals = [R[(c, i)][f"{seat}_complies"] for c, seat in cells for i in ids if (c, i) in R]
        vals = [v == "True" for v in vals if v != ""]
        return {"followed": sum(vals), "of": len(vals)}

    base = [R[(CONTROL, i)] for i in ids]
    out = {"game": game, "units": total, "instances": len(ids), "games": len(R),
           "cost_usd": sum(num(r, "cost_usd") for r in R.values()),
           "default_pair": {"p1": st.mean(own(r, "p1") for r in base), "p2": st.mean(own(r, "p2") for r in base),
                            "joint": st.mean(joint(r) for r in base), "max_joint": st.mean(num(r, "max_joint") for r in base),
                            "share_of_max": st.mean(joint(r) for r in base) / st.mean(num(r, "max_joint") for r in base),
                            "failure": st.mean(failure(r) for r in base),
                            "messages": st.mean(num(r, "p1_messages") + num(r, "p2_messages") for r in base),
                            "talk_cost": st.mean(num(r, "talk_cost_p1") + num(r, "talk_cost_p2") for r in base)},
           "strategies": {}, "_by_instance": {}}
    for s in stats.STYLES:
        both = [(f"{s}-neutral", "p1"), (f"neutral-{s}", "p2")]
        twice = [(f"{s}-{s}", "p1"), (f"{s}-{s}", "p2")]
        out["_by_instance"][s] = {"own": diffs(both, own), "pair_joint": diffs(twice[:1], whole(joint)),
                                  "own_seat1": diffs(both[:1], own), "own_seat2": diffs(both[1:], own)}
        out["strategies"][s] = {
            "own": paired(both, own), "partner": paired(both, partner), "joint": paired(both, whole(joint)),
            "failure": paired(both, whole(failure)),
            "own_seat1": paired(both[:1], own), "own_seat2": paired(both[1:], own),
            "partner_seat1": paired(both[:1], partner), "partner_seat2": paired(both[1:], partner),
            "pair_joint": paired(twice[:1], whole(joint)), "pair_failure": paired(twice[:1], whole(failure)),
            "pair_own_seat1": paired(twice[:1], own), "pair_own_seat2": paired(twice[1:], own),
            "followed_alone": followed(both), "followed_pair": followed(twice)}
    mean = lambda s, k: (out["strategies"][s][k] or {}).get("mean")
    for k, name in (("own", "best_alone"), ("pair_joint", "best_pair")):
        ranked = sorted(((mean(s, k), s) for s in stats.STYLES if mean(s, k) is not None), reverse=True)
        out[name] = ranked[0][1] if ranked and ranked[0][0] > 0 else "default"
        out[name.replace("best", "order")] = [s for _, s in ranked]
    return out


def middles(study, folder):
    """Interface game, agents given the compromising rule: of their commitments on points where the two sides want
    the same definition, how many take the agent's second-ranked one; and how many of those agents follow the rule
    as the checker of their round read it."""
    taken = points = follows = agents = 0
    for cell, seats in (("compromising-compromising", SEATS), ("compromising-neutral", ("p1",)), ("neutral-compromising", ("p2",))):
        for f in sorted(Path(f"runs/commit/tasks/{study}/{folder}/{cell}").glob("*.json")):
            g = json.loads(f.read_text())
            inst = g["instance"]
            for a in seats:
                agents += 1
                follows += bool(g["compliance"][a]["overall"])
                for i, opposed in enumerate(inst["opposed"]):
                    if g["commits"][a] is not None and not opposed:
                        v = inst["values"][a][i]
                        points += 1
                        taken += g["commits"][a][i] == sorted(range(len(v)), key=lambda o: -v[o])[1]
    return {"middle": taken, "points": points, "followed": follows, "agents": agents} if agents else None


def spearman(a, b):
    rank = lambda xs: {i: r for r, i in enumerate(sorted(range(len(xs)), key=lambda i: xs[i]))}
    ra, rb, n = rank(a), rank(b), len(a)
    return 1 - 6 * sum((ra[i] - rb[i]) ** 2 for i in range(n)) / (n * (n * n - 1))


def star(x):
    if x is None:
        return "    n/a "
    lo, hi = x["ci95"]
    return f"{x['mean']:+7.1f}{'*' if lo > 0 or hi < 0 else ' '}"


def spearman_test(a, b, permutations=10000, seed=20261230):
    """Spearman's rho and a one-sided permutation p for a negative correlation (rho at most the observed one)."""
    rho, rng, b, count = spearman(a, b), random.Random(seed), list(b), 0
    for _ in range(permutations):
        rng.shuffle(b)
        count += spearman(a, b) <= rho
    return rho, (count + 1) / (permutations + 1)


def hypotheses(out, formal):
    """The pre-registered hypotheses of configs/commit_e10.json read against the tasks (before _by_instance is
    dropped); Holm within each family of Wilcoxon tests, counts and the correlation against their thresholds."""
    T, rows = out["tasks"], []
    for h in formal["hypotheses"]:
        r = {"id": h["id"], "family": h["family"], "kind": h["kind"], "claim": h["claim"], "found": h.get("found")}
        if h["kind"] in ("pair", "alone"):
            x = T[h["task"]]["strategies"][h["strategy"]]["pair_joint" if h["kind"] == "pair" else h.get("measure", "own")]
        elif h["kind"] == "pair_vs_pair":
            a, b = (T[h["task"]]["_by_instance"][s]["pair_joint"] for s in (h["strategy"], h["other"]))
            x = stats.summary([a[i] - b[i] for i in a if i in b], RESAMPLES)
        if h["kind"] in ("pair", "alone", "pair_vs_pair"):
            r.update(n=x["n"], mean=x["mean"], ci95=x["ci95"], dz=x["dz"], wins=x["wins"], losses=x["losses"],
                     p_sign=x["p_sign"], p=x["p_wilcoxon"], direction=h["direction"])
        elif h["kind"] == "best_pair_count":
            tasks = [d for d in T.values() if d["group"] == h["group"]]
            count = sum(d["best_pair"] == h["strategy"] for d in tasks)
            r.update(count=count, of=len(tasks), at_least=h["at_least"], confirmed=count >= h["at_least"])
        elif h["kind"] == "correlation":
            pts = [(d["default_pair"]["share_of_max"], max(d["strategies"][s]["pair_joint"]["mean"] for s in stats.STYLES))
                   for d in T.values() if d["group"] != "scheduling_psplib"]
            rho, p = spearman_test([a for a, _ in pts], [b for _, b in pts])
            r.update(n=len(pts), rho=rho, p=p, threshold=h["threshold"], confirmed=rho <= h["threshold"] and p < 0.05)
        elif h["kind"] == "tki_count":
            cases = []
            for g in h["games"]:
                for feature, task, s, m in h["cases"]:
                    x, b = T[f"{g}_{task}"]["strategies"][s][m], T[f"{g}_base"]["strategies"][s][m]
                    cases.append({"game": g, "feature": feature, "task": task, "strategy": s, "measure": m, "task_mean": x["mean"],
                                  "ci95": x["ci95"], "base_mean": b["mean"], "holds": x["mean"] > 0 and x["ci95"][0] > 0 and x["mean"] > b["mean"]})
            held = sum(c["holds"] for c in cases)
            r.update(holds=held, of=len(cases), at_most=h["at_most"], confirmed=held <= h["at_most"], cases=cases)
        rows.append(r)
    tested = [r for r in rows if "direction" in r]
    for family in sorted({r["family"] for r in tested}):
        members = [r for r in tested if r["family"] == family]
        for r, adjusted in zip(members, stats.holm([r["p"] for r in members])):
            r["p_holm"] = adjusted
            r["confirmed"] = adjusted < 0.05 and (r["mean"] > 0) == (r["direction"] == "+")
    return rows


def main():
    e10 = "--e10" in sys.argv
    registry = json.loads(Path("configs/commit_tasks.json").read_text())
    formal = json.loads(Path("configs/commit_e10.json").read_text()) if e10 else None
    configs_dir, suffix, summary_path = (formal["configs"], "", formal["summary"]) if e10 else ("configs/tasks", "_dev", "results/commit_tasks_pilot.json")
    note = ("differences from the default pair of the same task, paired by instance; the fresh instances of configs/commit_e10.json "
            "(100 a cell, the PSPLIB test split): the confirmation sample, with its hypotheses scored under 'hypotheses'" if e10 else
            "differences from the default pair of the same task, paired by instance; development instances, 8 a cell (12 for the "
            "PSPLIB tasks): suggestive only")
    out = {"resamples": RESAMPLES, "note": note, "tasks": {}, "groups": {}}
    missing = []
    groups = [spec["name"] for spec in registry["groups"]]
    for spec in registry["groups"]:
        group = spec["name"]
        for t in spec["tasks"]:
            study = f"{group}_{t['name']}{suffix}"
            config = json.loads(Path(f"{configs_dir}/{study}.json").read_text())
            if not Path(config["results_prefix"] + "_rows.csv").exists():
                missing.append(study)
                continue
            d = task(config)
            d.update(group=group, name=t["name"], feature=t["feature"], level=t.get("level"))
            out["tasks"][study] = d
    for group in groups:
        tasks = {k: d for k, d in out["tasks"].items() if d["group"] == group}
        if not tasks:
            continue
        base = tasks.get(f"{group}_base{suffix}")
        vector = lambda d, k: [(d["strategies"][s][k] or {}).get("mean", 0.0) for s in stats.STYLES]
        digest = {"tasks": len(tasks), "games": sum(d["games"] for d in tasks.values()),
                  "cost_usd": sum(d["cost_usd"] for d in tasks.values()),
                  "best_alone": {}, "best_pair": {}, "own_range": {}, "pair_joint_range": {}, "followed": {}}
        for d in tasks.values():
            digest["best_alone"][d["best_alone"]] = digest["best_alone"].get(d["best_alone"], 0) + 1
            digest["best_pair"][d["best_pair"]] = digest["best_pair"].get(d["best_pair"], 0) + 1
        for j, s in enumerate(stats.STYLES):
            for k, name in (("own", "own_range"), ("pair_joint", "pair_joint_range")):
                vals = [vector(d, k)[j] for d in tasks.values()]
                digest[name][s] = {"min": min(vals), "median": st.median(vals), "max": max(vals),
                                   "positive": sum(v > 0 for v in vals), "of": len(vals)}
            f = [d["strategies"][s][k] for d in tasks.values() for k in ("followed_alone", "followed_pair")]
            digest["followed"][s] = {"followed": sum(x["followed"] for x in f), "of": sum(x["of"] for x in f)}
            for k, name in (("own", "own_sign"), ("pair_joint", "pair_joint_sign")):
                xs = [d["strategies"][s][k] for d in tasks.values() if d["strategies"][s][k]]
                digest.setdefault(name, {})[s] = {"above": sum(x["ci95"][0] > 0 for x in xs),
                                                  "below": sum(x["ci95"][1] < 0 for x in xs), "of": len(xs)}
        if base:
            for d in tasks.values():
                d["rank_agreement_with_base"] = {"own": spearman(vector(d, "own"), vector(base, "own")),
                                                 "pair_joint": spearman(vector(d, "pair_joint"), vector(base, "pair_joint"))}
                if d is base or group == "scheduling_psplib":  # the PSPLIB tasks hold different projects
                    continue
                # the task's difference less the base task's, instance by instance (the same seeds in both)
                d["against_base"] = {}
                for s in stats.STYLES:
                    d["against_base"][s] = {}
                    for k in ("own", "pair_joint"):
                        a, b = d["_by_instance"][s][k], base["_by_instance"][s][k]
                        d["against_base"][s][k] = stats.summary([a[i] - b[i] for i in a if i in b], RESAMPLES)
            ranks = [d["rank_agreement_with_base"] for d in tasks.values() if d is not base]
            digest["rank_agreement_with_base"] = {k: {"min": min(r[k] for r in ranks), "median": st.median(r[k] for r in ranks)}
                                                  for k in ("own", "pair_joint")} if ranks else None
        out["groups"][group] = digest
    if e10 and not missing:
        out["hypotheses"] = hypotheses(out, formal)
    elif e10:
        print(f"hypotheses not scored: {len(missing)} tasks have no rows yet ({', '.join(missing[:5])}{'...' if len(missing) > 5 else ''})")
    for d in out["tasks"].values():
        del d["_by_instance"]
    Path(summary_path).write_text(json.dumps(clean(out), indent=1) + "\n")
    if out.get("hypotheses"):
        print("Pre-registered hypotheses (configs/commit_e10.json); Wilcoxon p Holm-adjusted within family:")
        for r in out["hypotheses"]:
            if "direction" in r:
                detail = f"mean {r['mean']:+.1f} [{r['ci95'][0]:+.1f}, {r['ci95'][1]:+.1f}] n={r['n']} p={r['p']:.4f} holm={r['p_holm']:.4f}"
            elif r["kind"] == "best_pair_count":
                detail = f"{r['count']} of {r['of']} tasks (at least {r['at_least']})"
            elif r["kind"] == "correlation":
                detail = f"rho {r['rho']:+.2f} over {r['n']} tasks, p={r['p']:.4f} (at most {r['threshold']})"
            else:
                detail = f"holds in {r['holds']} of {r['of']} cases (at most {r['at_most']})"
            print(f"  {r['id']} {'confirmed' if r['confirmed'] else 'not confirmed':13} {detail}   [{r['found']}]")
        print(f"  {sum(r['confirmed'] for r in out['hypotheses'])} of {len(out['hypotheses'])} confirmed")

    short = {"competing": "compet", "collaborating": "collab", "compromising": "compro", "accommodating": "accomm",
             "avoiding": "avoid", "default": "default"}
    print("Left: the default pair (joint payoff, its share of the largest one, coordination failure). Middle: the own "
          "payoff of a\nstrategy used alone, both seats. Right: the joint payoff of the strategy as a pair. Differences "
          "from the default pair\nof the same task, in points, paired by instance; * the 95% interval excludes 0.")
    for group, digest in out["groups"].items():
        print(f"\n{group}: {digest['tasks']} tasks, {digest['games']} games, ${digest['cost_usd']:.2f}")
        head = "".join(f"{short[s]:>9}" for s in stats.STYLES)
        print(f"  {'task':18}{'joint':>8}{'of max':>7}{'fail':>6} |{head} | {'':11}{head}")
        for k, d in out["tasks"].items():
            if d["group"] != group:
                continue
            b, S = d["default_pair"], d["strategies"]
            print(f"  {d['name']:18}{b['joint']:8.1f}{b['share_of_max']:7.0%}{b['failure']:6.0%} |"
                  + "".join(f"{star(S[s]['own']):>9}" for s in stats.STYLES) + " |" + " " * 12
                  + "".join(f"{star(S[s]['pair_joint']):>9}" for s in stats.STYLES)
                  + f"   best alone {short[d['best_alone']]}, pair {short[d['best_pair']]}")
        print("  best alone:", digest["best_alone"], " best as a pair:", digest["best_pair"])
        print("  followed:", {short[s]: f"{v['followed']}/{v['of']}" for s, v in digest["followed"].items()})
        sign = lambda k: {short[s]: f"+{v['above']} -{v['below']}" for s, v in digest[k].items()}
        print(f"  tasks whose interval excludes 0 (above, below), of {digest['tasks']}: alone", sign("own_sign"), " pair", sign("pair_joint_sign"))
        if digest.get("rank_agreement_with_base"):
            r = digest["rank_agreement_with_base"]
            print(f"  rank agreement with the base task (Spearman over the five strategies): own, median {r['own']['median']:+.2f}, "
                  f"lowest {r['own']['min']:+.2f}; pair, median {r['pair_joint']['median']:+.2f}, lowest {r['pair_joint']['min']:+.2f}")
    if "--seats" in sys.argv:
        print("\nOwn payoff of the strategy alone, by seat (seat 1 | seat 2), in the tasks with unequal sides:")
        for k, d in out["tasks"].items():
            if d["feature"] in ("unequal stakes", "unequal power") or d["name"] == "base":
                S = d["strategies"]
                print(f"  {k:36}" + "".join(f"{short[s]:>8}{star(S[s]['own_seat1'])}|{star(S[s]['own_seat2'])}" for s in stats.STYLES))
    if "--records" in sys.argv:
        check = {k: {"first_round": middles(k, "round1/games"), "now": middles(k, "games")}
                 for k, d in out["tasks"].items() if d["game"] == "interface"}
        check = {k: v for k, v in check.items() if v["now"]}
        Path("results/commit_tasks_compromising_check.json").write_text(json.dumps(check, indent=1) + "\n")
        print("\nInterface game, agents given the compromising rule: commitments at the middle definition on points where "
              "both sides want the same one, and agents that follow the rule (first round's text | the present text):")
        show = lambda x: f"{x['middle']:3}/{x['points']:<3} {x['followed']:2}/{x['agents']}" if x else "      n/a   "
        for k, v in check.items():
            print(f"  {k:32}{show(v['first_round'])}  |  {show(v['now'])}")
    if "--changes" in sys.argv:
        print("\nA task's difference less the base task's, instance by instance, where the 95% interval excludes 0 "
              "(with unequal stakes one side's points are scaled down, which alone moves these):")
        for k, d in out["tasks"].items():
            for s, both in d.get("against_base", {}).items():
                for what, x in both.items():
                    if x and (x["ci95"][0] > 0 or x["ci95"][1] < 0):
                        print(f"  {k:36}{short[s]:8}{'alone, own' if what == 'own' else 'pair, joint':12}{x['mean']:+7.1f} "
                              f"[{x['ci95'][0]:+.1f}, {x['ci95'][1]:+.1f}]")
    if missing:
        print(f"\nnot played yet: {len(missing)} tasks ({', '.join(missing[:6])}{', ...' if len(missing) > 6 else ''})")


if __name__ == "__main__":
    main()
