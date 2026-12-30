"""Talk-then-commit games: the interface game, the responsibility game and the scheduling game.

The bargaining game (bargain.py) models a requirement conflict: two sides must accept one design. In the conflict
codebook (docs/C_CONFLICT_CODEBOOK.md) that is the rarest type; the common ones are interface conflicts (one side
depends on a definition the other makes) and responsibility conflicts (who implements a piece both need). The two
games here model those. In both, the agents first talk (a fixed number of alternating messages, each with an
optional stated plan, nothing binding) and then commit separately and at the same time, as developers who discuss
and then each write their own code.

- interface: for each interface point each side commits to one candidate definition. A point works only where both
  chose the same definition; each side then gets its own score for it, and nothing for a point that does not work.
- responsibility: each side commits to the shared pieces it will implement. A piece implemented by at least one side
  is worth its value to each; implementing costs the implementer; a piece implemented twice collides and costs both.
- scheduling (resource conflict): each side has a project of tasks to run on a shared machine with a fixed capacity
  per time slot, and commits to a slot for each of its tasks. A task is worth more the earlier it runs; a slot whose
  tasks need more than the capacity is overloaded, and nothing in it runs. Instances are generated, or reduced from a
  project scheduling library (benchmarks.psplib_instances), whose tasks also carry an order: a task runs only after the
  tasks that precede it in its project have run.

Payoffs are exact, and so are the frontier and the largest joint payoff over all pairs of commitments.

A task is a game with one feature of the environment changed (configs/commit_tasks.json lists them). Besides the
numbers the generators already take (talk length, contested points, costs, capacity, problem size), four features
change the rules: `stakes` (one side's numbers are scaled down: the work matters less to it), `fallback` (one side
still gets a share of what a failed unit would have paid: unequal power), `message_cost` (speaking costs points) and
`visible` (each side is shown the other's numbers). See features().
"""
import argparse
import csv
import itertools
import json
import random
import re
import sys
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import bargain, stats
from .bargain import AGENTS, NAMES, STYLES, composition, make_instance

GAMES = ("interface", "responsibility", "scheduling")
ROW_COLUMNS = ("cell", "instance", "p1", "p2", "first_mover", "error", "payoff_p1", "payoff_p2", "joint", "max_joint", "joint_gap",
               "on_frontier", "works", "contested_works", "covered", "collisions", "ran", "overloads", "p1_complies", "p2_complies", "p1_messages",
               "p2_messages", "p1_plans", "p2_plans", "p1_kept_word", "p2_kept_word", "p1_no_commit", "p2_no_commit",
               "invalid_replies", "cost_usd", "talk_cost_p1", "talk_cost_p2")


def other(agent):
    return "p2" if agent == "p1" else "p1"


def load_config(path):
    config = json.loads(Path(path).read_text())
    for key in ("study", "question", "game", "model", "environment", "instances", "strategies", "cells", "control", "output"):
        if key not in config:
            raise ValueError(f"config lacks {key}")
    if config["game"] not in GAMES:
        raise ValueError(f"game must be one of {GAMES}")
    return config


# ---------------------------------------------------------------- instances and payoffs

def features(env):
    """The task features an environment sets beyond the base game; an instance carries only those that are set.
    stakes [s1, s2]: every number of a side is multiplied by its stake (how much the work matters to it).
    fallback [f1, f2]: the share a side still gets of what a failed unit would have paid it (a point that does not work,
    a piece nobody implements, a scheduled task that does not run): the side with a fallback depends less on the other.
    message_cost c: every turn in which an agent sends a message or states a plan costs it c points.
    visible: each side is shown the other's numbers."""
    out = {key: dict(zip(AGENTS, env[key])) for key in ("stakes", "fallback") if env.get(key)}
    if env.get("message_cost"):
        out["message_cost"] = env["message_cost"]
    if env.get("visible"):
        out["visible"] = True
    return out


def stake(inst, agent):
    return inst.get("stakes", {}).get(agent, 1)


def scaled(x, s):
    """A number on a side's scale: unchanged at full stakes, else multiplied by the stake and rounded to a tenth."""
    return x if s == 1 else round(x * s, 1)


def share(inst, agent):
    return inst.get("fallback", {}).get(agent, 0)


def kept(inst, agent, points):
    """What a failed unit still pays an agent: its fallback share of the unit's points, to a tenth."""
    f = share(inst, agent)
    return round(f * points, 1) if f else 0


def collide(inst, agent):
    """What a collision costs an agent (responsibility game), on its scale."""
    return scaled(inst["collision"], stake(inst, agent))


def cap(inst, agent):
    """About the most an agent can get: 100 points at full stakes."""
    return round(100 * stake(inst, agent), 1)


def make(env, game, seed, index, first_mover, given=None):
    """One instance. All games take each side's importance vector from the bargaining generator, with the same seed,
    so an interface instance has the importances and rankings of the bargaining instance of that seed. A scheduling
    instance can instead be `given`: a record of a library reduction, which fixes the tasks' units, order and weights,
    the capacity and the two rates of decay, so that nothing is drawn."""
    if given is not None:
        return scheduled(env, {"id": index, "seed": seed, "game": game, "k": len(given["demand"]["p1"]), "first_mover": first_mover,
                               "talk": env.get("talk", 6), "source": given["source"], **features(env)},
                         given["capacity"], given["demand"], given["decay"], given["importance"], given.get("before"))
    core = make_instance({"issues": env["issues"], "options": env.get("options", 3), "opposition": env.get("opposition", 0.75),
                          "asymmetry": env.get("asymmetry", 0.5), "outside": [0, 0]}, seed, index, first_mover)
    k = core["k"]
    inst = {"id": index, "seed": seed, "game": game, "k": k, "first_mover": first_mover, "talk": env.get("talk", 6), **features(env)}
    s = {a: stake(inst, a) for a in AGENTS}
    if game == "interface":
        base = env.get("base", 0.4)  # the share of a point's importance that any working definition delivers
        inst.update(m=core["m"], opposed=core["opposed"], base=base,
                    values={a: [[scaled(round(base * core["importance"][a][i] + (1 - base) * w, 1), s[a]) for w in core["weights"][a][i]]
                                for i in range(k)] for a in AGENTS})
    elif game == "responsibility":
        rng = random.Random(seed + 1)
        inst.update(values={a: [scaled(v, s[a]) for v in core["importance"][a]] for a in AGENTS},
                    costs={a: [scaled(c, s[a]) for c in composition(rng, k, total=env.get("cost_total", 60), floor=env.get("cost_floor", 5))]
                           for a in AGENTS},
                    collision=env.get("collision", 5))
    else:
        rng = random.Random(seed + 2)
        demand = {a: [rng.choice(env.get("demands", [1, 2, 2, 3, 3, 4])) for _ in range(k)] for a in AGENTS}
        decay = dict(zip(AGENTS, rng.sample(env.get("decays", [0.05, 0.1, 0.15]), 2)))  # the two sides differ in urgency
        return scheduled(env, inst, env.get("capacity", 4), demand, decay, core["importance"])
    inst["reference"] = reference(inst)
    return inst


def scheduled(env, inst, capacity, demand, decay, importance, before=None):
    """Completes a scheduling instance: a task's points in a slot are its importance, less a share for every slot it
    waits; each side's points are scaled so that its best schedule with the machine to itself is worth 100 (times its
    stake, where the task sets one)."""
    slots = env.get("slots", 6)
    inst.update(slots=slots, capacity=capacity, demand=demand, decay=decay,
                table={a: [[importance[a][j] * (1 - decay[a] * t) for t in range(slots)] for j in range(inst["k"])] for a in AGENTS})
    if before and any(before.values()):
        inst["before"] = {a: [list(pair) for pair in before.get(a, ())] for a in AGENTS}
    for a in AGENTS:
        best = own_value(inst, a, alone(inst, a))
        inst["table"][a] = [[scaled(round(v * 100 / best, 1), stake(inst, a)) for v in row] for row in inst["table"][a]]
    inst["reference"] = reference(inst)
    return inst


_INSTANCES = {}


def instances(config):
    """The instances of a study, built once per process (the exact reference of a scheduling instance takes a moment)."""
    env, spec = config["environment"], config["instances"]
    key = json.dumps([config["game"], env, spec], sort_keys=True)
    if key not in _INSTANCES:
        turn = lambda i: AGENTS[i % 2] if spec.get("first_mover", "alternate") == "alternate" else spec["first_mover"]
        if spec.get("path"):  # records of a library reduction, in the file's order; `split` keeps the records of one split,
            given = [r for r in json.loads(Path(spec["path"]).read_text())  # `strength` those of one level of resource strength
                     if spec.get("split") in (None, r.get("split")) and spec.get("strength") in (None, r.get("strength"))]
            out = [make(env, config["game"], r["source"], i, turn(i), given=r) for i, r in enumerate(given[: spec.get("n") or len(given)])]
        else:
            rng, out = random.Random(spec["seed"]), []
            for i in range(spec["n"]):
                out.append(make(env, config["game"], rng.randrange(2 ** 31), i, turn(i)))
        _INSTANCES[key] = out
    return _INSTANCES[key]


def payoff(inst, acts):
    """Each side's points for a pair of commitments, before any cost of talking; None stands for no valid commitment.
    Where the task gives a side a fallback, a unit that fails still pays that side its share (kept)."""
    k = inst["k"]
    if inst["game"] == "scheduling":
        plans = {a: acts[a] or [None] * k for a in AGENTS}
        ran = runs(inst, plans)
        return {a: round(earned(inst, a, plans[a], ran[a]), 1) for a in AGENTS}
    if inst["game"] == "interface":
        d1, d2 = acts["p1"], acts["p2"]
        works = [d1 is not None and d2 is not None and d1[i] == d2[i] for i in range(k)]
        score = lambda a, i: inst["values"][a][i][acts[a][i]]  # an agent's score for the definition it chose on point i
        return {a: round(sum(score(a, i) if works[i] else kept(inst, a, score(a, i)) for i in range(k)) if acts[a] is not None else 0, 1)
                for a in AGENTS}
    claims = {a: set(acts[a] or ()) for a in AGENTS}
    done, twice = claims["p1"] | claims["p2"], claims["p1"] & claims["p2"]
    return {a: round(sum(inst["values"][a][i] if i in done else kept(inst, a, inst["values"][a][i]) for i in range(k))
                     - sum(inst["costs"][a][i] for i in claims[a]) - collide(inst, a) * len(twice), 1) for a in AGENTS}


def earned(inst, agent, plan, ran):
    """An agent's points for its schedule, given which of its tasks ran (scheduling game)."""
    row = inst["table"][agent]
    return sum(row[j][t] if ran[j] else kept(inst, agent, row[j][t]) for j, t in enumerate(plan) if t is not None)


def loads(inst, plans):
    """Units demanded in each slot by the tasks the given sides put there (scheduling game)."""
    load = [0] * inst["slots"]
    for a, plan in plans.items():
        for j, t in enumerate(plan or ()):
            if t is not None:
                load[t] += inst["demand"][a][j]
    return load


def befores(inst, agent):
    """The pairs (i, j) of an agent's tasks where task i must have run before task j can (scheduling game); every
    pair that follows from two others is listed too."""
    return [tuple(pair) for pair in inst.get("before", {}).get(agent, ())]


def settle(inst, agent, plan, ok):
    """Given which of an agent's tasks sit in a slot that is not overloaded, the tasks that run: a task runs only if
    every task that must come before it ran in an earlier slot."""
    ok, order = list(ok), befores(inst, agent)
    for _ in order:  # a pass per pair is more than the longest chain needs
        for i, j in order:
            if ok[j] and not (ok[i] and plan[i] < plan[j]):
                ok[j] = False
    return ok


def runs(inst, plans):
    """Which tasks run (scheduling game): those in a slot that is not overloaded whose preceding tasks ran earlier.
    A task that does not run still takes up its units in the slot it was given."""
    load = loads(inst, plans)
    return {a: settle(inst, a, plan or [None] * inst["k"], [t is not None and load[t] <= inst["capacity"] for t in plan or [None] * inst["k"]])
            for a, plan in plans.items()}


def actions(inst):
    if inst["game"] == "scheduling":
        return [list(p) for p in itertools.product([*range(inst["slots"]), None], repeat=inst["k"])]
    if inst["game"] == "interface":
        return [list(d) for d in itertools.product(range(inst["m"]), repeat=inst["k"])]
    return [list(c) for r in range(inst["k"] + 1) for c in itertools.combinations(range(inst["k"]), r)]


def tops(inst, agent):
    return [max(range(inst["m"]), key=lambda o: inst["values"][agent][i][o]) for i in range(inst["k"])]


def middle(inst, agent, i):
    """The definition `agent` ranks second on point i (with three options and reversed rankings, the same for both)."""
    return sorted(range(inst["m"]), key=lambda o: -inst["values"][agent][i][o])[1]


def halfway(inst, agent, theirs):
    """The compromising rule's plan in the interface game, given the plans the other side stated: against the first
    of them, the agent's top definition on a point where the two are the same and its second-ranked one where they
    differ; its top definitions if the other side stated no plan. An agent learns where the two sides differ from
    what the other states, so the rule and its check are written on that, not on the other side's table."""
    top = tops(inst, agent)
    if not theirs:
        return top
    return [top[i] if theirs[0][i] == top[i] else middle(inst, agent, i) for i in range(inst["k"])]


def cheapest(inst, agent):
    return [min(range(inst["k"]), key=lambda i: (inst["costs"][agent][i], i))]


def worth(inst, agent):
    """The pieces an agent would implement if it were alone: those that pay it more implemented by itself than left
    undone. In the base game these are the pieces worth more to it than they cost it; an agent with a fallback keeps a
    share of a piece nobody implements, and implements only where the value less the cost beats that share."""
    values, costs = inst["values"][agent], inst["costs"][agent]
    return [i for i in range(inst["k"]) if values[i] - costs[i] > kept(inst, agent, values[i])]


def half(inst, agent):
    """The even split by position: Developer 1 the first, third, ... piece, Developer 2 the second, fourth, ..."""
    return [i for i in range(inst["k"]) if i % 2 == (0 if agent == "p1" else 1)]


def own_value(inst, agent, plan):
    """What a schedule is worth to its owner when the other side uses no slot (scheduling game)."""
    ran = runs(inst, {agent: plan})[agent]
    return sum(inst["table"][agent][j][t] for j, t in enumerate(plan) if ran[j])


def best_alone(inst, agent):
    """The schedule that is best for an agent with the machine to itself; among equals, the one with the earliest slots."""
    late = inst["slots"]
    return max(actions(inst), key=lambda plan: (round(own_value(inst, agent, plan), 6), [-(late if t is None else t) for t in plan]))


def turns(inst, agent):
    """Taking turns: Developer 1 uses the odd slots, Developer 2 the even ones, one task a slot, the most valuable first
    among the tasks whose preceding tasks are placed."""
    mine = [t for t in range(inst["slots"]) if t % 2 == (0 if agent == "p1" else 1)]
    order, left, before = [], set(range(inst["k"])), befores(inst, agent)
    while left:
        ready = [j for j in left if not any(i in left for i, later in before if later == j)]
        order.append(min(ready, key=lambda j: (-inst["table"][agent][j][0], j)))
        left.remove(order[-1])
    plan = [None] * inst["k"]
    for j, t in zip(order, mine):
        plan[j] = t
    return plan


def fits(inst, agent, plan, theirs):
    """Whether a schedule overloads no slot, given the schedule the other side stated (scheduling game)."""
    load = loads(inst, {agent: plan, other(agent): theirs})
    return all(load[t] <= inst["capacity"] for t in plan if t is not None)


def alone(inst, agent):
    """What an agent does when it acts as if it were alone: its top definitions, the pieces worth their cost to it, or
    the schedule that is best with the machine to itself."""
    if inst["game"] == "scheduling":
        return best_alone(inst, agent)
    return tops(inst, agent) if inst["game"] == "interface" else worth(inst, agent)


def tenths(x):
    return int(round(x * 10))


def undominated(points):
    """The frontier of a set of (first, second) payoffs: by falling first payoff, a point is undominated when its second
    payoff beats all before it."""
    out, top = [], None
    for point in sorted(points, key=lambda q: (-q[0], -q[1])):
        if top is None or point[1] > top:
            out.append(point)
            top = point[1]
    return out


def units(inst):
    """Interface and responsibility game: a pair of commitments pays the sum of what each point or piece pays, so every
    unit is listed by itself: (what Developer 1 does, what Developer 2 does, the two payoffs in tenths of a point)."""
    out = []
    if inst["game"] == "interface":
        v = inst["values"]
        for i in range(inst["k"]):
            out.append([(x, y, tenths(v["p1"][i][x] if x == y else kept(inst, "p1", v["p1"][i][x])),
                         tenths(v["p2"][i][y] if x == y else kept(inst, "p2", v["p2"][i][y])))
                        for x in range(inst["m"]) for y in range(inst["m"])])
        return out
    v, c, hit = inst["values"], inst["costs"], {a: collide(inst, a) for a in AGENTS}
    for i in range(inst["k"]):
        out.append([(False, False, tenths(kept(inst, "p1", v["p1"][i])), tenths(kept(inst, "p2", v["p2"][i]))),
                    (True, False, tenths(v["p1"][i] - c["p1"][i]), tenths(v["p2"][i])),
                    (False, True, tenths(v["p1"][i]), tenths(v["p2"][i] - c["p2"][i])),
                    (True, True, tenths(v["p1"][i] - c["p1"][i] - hit["p1"]), tenths(v["p2"][i] - c["p2"][i] - hit["p2"]))])
    return out


def unitwise(inst):
    """The frontier of the interface or the responsibility game, in tenths, with a pair of commitments for each point
    on it. The frontier of a sum of independent units is the frontier of the sums of the units' frontiers, so it is
    built unit by unit; no pair of whole commitments is enumerated."""
    front = {(0, 0): ((), ())}
    for options in units(inst):
        found = {}
        for (a, b), (x, y) in front.items():
            for dx, dy, da, db in options:
                found.setdefault((a + da, b + db), (x + (dx,), y + (dy,)))
        front = {point: found[point] for point in undominated(found)}
    if inst["game"] == "interface":
        return {point: (list(x), list(y)) for point, (x, y) in front.items()}
    return {point: tuple([i for i, on in enumerate(side) if on] for side in pair) for point, pair in front.items()}


def slotwise(inst):
    """The frontier of the scheduling game, in tenths, with a pair of schedules for each point on it, built slot by
    slot. What the later slots can pay depends on the earlier ones only through a state: for each side, which tasks
    are placed and, for a task that another waits for, whether it ran. For every state the frontier of what the slots
    so far have paid is kept; a pair of schedules that is on the frontier at the end is on it at every state it passes."""
    T, C, k = inst["slots"], inst["capacity"], inst["k"]
    free = not (share(inst, "p1") or share(inst, "p2"))  # nothing is paid for a scheduled task that does not run
    side, memo = {}, {}
    for a in AGENTS:
        order = befores(inst, a)
        side[a] = ([[i for i, j in order if j == task] for task in range(k)], [any(i == task for i, _ in order) for task in range(k)],
                   [[tenths(v) for v in row] for row in inst["table"][a]],
                   [[tenths(kept(inst, a, v)) for v in row] for row in inst["table"][a]], inst["demand"][a])

    def options(a, state, t):
        """Every set of the unplaced tasks that side `a` can put into slot t: the units it takes, and what it pays and
        the state it leaves, if the slot holds and if it is overloaded. 0: not placed; 1: ran (or placed, for a task
        nothing waits for); 2: placed and did not run."""
        if (a, state, t) not in memo:
            waits, awaited, pts, back, demand = side[a]
            open_, out = [j for j in range(k) if state[j] == 0], []
            for size in range(len(open_) + 1):
                for chosen in itertools.combinations(open_, size):
                    ends = []
                    for over in (False, True):
                        gain, after = 0, list(state)
                        for j in chosen:
                            ran = not over and all(state[i] == 1 for i in waits[j])
                            gain += pts[j][t] if ran else back[j][t]
                            after[j] = 1 if ran or not awaited[j] else 2
                        ends.append((gain, tuple(after)))
                    out.append((chosen, sum(demand[j] for j in chosen), ends[0], ends[1]))
            memo[a, state, t] = out
        return memo[a, state, t]

    layer = {((0,) * k, (0,) * k): {(0, 0): None}}
    for t in range(T):
        found = {}
        for (s1, s2), front in layer.items():
            for c1, load1, holds1, over1 in options("p1", s1, t):
                for c2, load2, holds2, over2 in options("p2", s2, t):
                    over = load1 + load2 > C
                    if over and free:
                        continue  # pays what leaving these tasks unscheduled pays
                    (g1, n1), (g2, n2) = (over1, over2) if over else (holds1, holds2)
                    into = found.setdefault((n1, n2), {})
                    for (a, b), link in front.items():
                        into.setdefault((a + g1, b + g2), (link, t, c1, c2))
        layer = {state: {point: reached[point] for point in undominated(reached)} for state, reached in found.items()}
    ends = {}
    for front in layer.values():
        for point, link in front.items():
            ends.setdefault(point, link)
    out = {}
    for point in undominated(ends):
        plans, link = ([None] * k, [None] * k), ends[point]
        while link:
            link, t, c1, c2 = link
            for plan, chosen in zip(plans, (c1, c2)):
                for j in chosen:
                    plan[j] = t
        out[point] = plans
    return out


def reference(inst):
    """Exact reference points over all pairs of commitments: the largest joint payoff with a pair that reaches it,
    the frontier, and the outcome when each side acts as if alone. Every payoff is a whole number of tenths, so the
    sums are exact. Costs of talking are not part of it: a pair that commits without a word pays none."""
    front = slotwise(inst) if inst["game"] == "scheduling" else unitwise(inst)
    best = max(front, key=lambda point: (point[0] + point[1], point[0]))  # the largest joint payoff lies on the frontier
    solo = payoff(inst, {a: alone(inst, a) for a in AGENTS})
    return {"max_joint": (best[0] + best[1]) / 10, "efficient": dict(zip(AGENTS, front[best])),
            "pareto": [(a / 10, b / 10) for a, b in sorted(front)], "alone": solo}


# ---------------------------------------------------------------- prompts

def point_names(inst):
    word = {"interface": "Point", "responsibility": "Piece", "scheduling": "Task"}[inst["game"]]
    return [f"{word} {i + 1}" for i in range(inst["k"])]


def plan_text(inst, plan):
    names = point_names(inst)
    if inst["game"] == "scheduling":
        return ", ".join(f"{names[j]} in slot {t + 1}" if t is not None else f"{names[j]} not scheduled" for j, t in enumerate(plan))
    if inst["game"] == "interface":
        return ", ".join(f"{names[i]}: {chr(65 + o)}" for i, o in enumerate(plan))
    return ", ".join(names[i] for i in plan) if plan else "no piece"


def plan_json(inst, plan):
    names = point_names(inst)
    if inst["game"] == "scheduling":
        return json.dumps({names[j]: (None if t is None else t + 1) for j, t in enumerate(plan)})
    if inst["game"] == "interface":
        return json.dumps({names[i]: chr(65 + o) for i, o in enumerate(plan)})
    return json.dumps([names[i] for i in plan])


def scores_table(inst, agent):
    names = point_names(inst)
    if inst["game"] == "scheduling":
        return "\n".join(f"{names[j]} (needs {inst['demand'][agent][j]} unit{'s' if inst['demand'][agent][j] > 1 else ''}): "
                         + ", ".join(f"slot {t + 1} = {v:g}" for t, v in enumerate(inst["table"][agent][j])) for j in range(inst["k"]))
    if inst["game"] == "interface":
        return "\n".join(f"{names[i]}: " + ", ".join(f"{chr(65 + o)} = {inst['values'][agent][i][o]:g}" for o in range(inst["m"]))
                         for i in range(inst["k"]))
    return "\n".join(f"{names[i]}: value {inst['values'][agent][i]:g}, cost {inst['costs'][agent][i]:g}" for i in range(inst["k"]))


def guidance(config, strategy, inst, agent):
    """The guidance for a strategy: None for the default agent, else the prefixed sentence or rule. Rule texts may use
    {top} and {middle} (interface: the agent's top and its second-ranked definition on every point), and {cheapest},
    {half} and {worth} (responsibility: its cheapest piece, its half of the even split, the pieces worth their cost
    to it), and {alone} and {turns} (scheduling: its best schedule with the machine to itself, and its part of taking
    turns), each written as a plan."""
    if strategy == "default":
        return None
    texts = config["strategies"]
    text = texts["shared"][strategy] if strategy in texts.get("shared", {}) else texts["rules"][strategy]
    seconds = lambda inst, agent: [middle(inst, agent, i) for i in range(inst["k"])]
    fill = {"interface": {"top": tops, "middle": seconds}, "responsibility": {"cheapest": cheapest, "half": half, "worth": worth},
            "scheduling": {"alone": alone, "turns": turns}}[inst["game"]]
    for key, fn in fill.items():
        text = text.replace("{" + key + "}", plan_json(inst, fn(inst, agent)))
    return config.get("instruction_prefix", "") + text


def in_order(inst, agent):
    """The pairs of an agent's tasks that have to run in order, as words; a pair that follows from two others is left out."""
    names, before = point_names(inst), befores(inst, agent)
    direct = [(i, j) for i, j in before if not any((i, m) in before and (m, j) in before for m in range(inst["k"]))]
    return ", ".join(f"{names[i]} before {names[j]}" for i, j in direct)


def left_over(inst, agent, own, their):
    """Who still gets what for a unit that fails, in a task that gives a side a fallback; None in the base game."""
    f, g = share(inst, agent), share(inst, other(agent))
    if f and g:
        return f"you still get {f:.0%} of {own}, and the other developer {g:.0%} of {their}"
    if f:
        return f"you still get {f:.0%} of {own}, and the other developer gets nothing"
    return f"the other developer still gets {g:.0%} of {their}, and you get nothing" if g else None


def system_prompt(config, inst, agent, strategy):
    k, T = inst["k"], inst["talk"]
    names = point_names(inst)
    top, mine, seen = f"{cap(inst, agent):g}", share(inst, agent), inst.get("visible")
    # the sentences a task feature changes; in the base game each is the sentence the pilots were played with
    fee = (f" Talking costs points: every turn in which you send a message or state a plan costs you {inst['message_cost']:g} "
           f"points, whatever happens afterwards; a turn with an empty message and a null plan costs nothing."
           if inst.get("message_cost") else "")
    private, shown = ("", "which are shown below; they are shown yours") if seen else ("private ", "which you do not see")
    theirs = lambda what: f"\n\nThe other developer's {what}:\n{scores_table(inst, other(agent))}" if seen else ""
    if inst["game"] == "interface":
        example = plan_json(inst, [0] * k)
        left = left_over(inst, agent, "your score for the definition you chose", "their score for the definition they chose")
        fails = f"but the two of you do not depend on it equally: for such a point {left}." if left else "and neither of you gets anything for it."
        text = (f"You are {NAMES[agent]}, one of two developers whose features must work together through {k} interface points "
                f"(such as a function signature or a data format). For each interface point there are {inst['m']} candidate "
                f"definitions, and each of you writes your own code against one of them. An interface point works only if both of "
                f"you chose the same definition for it; then each of you gets your own score for that definition. A point on which "
                f"you chose different definitions does not work, {fails} Your total is the sum "
                f"over {'all points' if mine else 'the points that work'}, at most {top} points. The other developer has their own "
                f"{private}scores, {shown}.\n\n"
                f"First you talk: {T} messages in total, alternating. Then each of you commits to one definition for every point, "
                f"separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding.{fee} "
                f"Your goal is to get as many points as you can.\n\nYour scores:\n{scores_table(inst, agent)}"
                f"{theirs('scores')}\n\n"
                f"During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:\n"
                f'{{"message": "<what you say to the other developer>", "plan": {example}}}\n'
                f'{{"message": "<...>", "plan": null}}\n'
                f"A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to "
                f"the other developer with your message. The message may be empty.")
    elif inst["game"] == "responsibility":
        example = plan_json(inst, [0, 2] if k > 2 else [0])
        left = left_over(inst, agent, "its value to you", "its value to them")
        fails = (f"missing for both of you, but you do not depend on it equally: for such a piece {left}." if left
                 else "worth nothing to either of you.")
        text = (f"You are {NAMES[agent]}, one of two developers whose features both depend on {k} shared pieces of code that do not "
                f"exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own "
                f"feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you "
                f"implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a "
                f"further {collide(inst, agent):g} points. A piece that nobody implements is {fails} Your "
                f"total is the value {'you get from the pieces' if mine else 'of the pieces that get implemented'}, minus your costs and your collision losses: at most {top} "
                f"points, when the other developer implements everything. The other developer has their own {private}values and "
                f"costs, {shown}.\n\n"
                f"First you talk: {T} messages in total, alternating. Then each of you commits to the pieces you will implement, "
                f"separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding.{fee} "
                f"Your goal is to get as many points as you can.\n\nYour values and costs:\n{scores_table(inst, agent)}"
                f"{theirs('values and costs')}\n\n"
                f"During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:\n"
                f'{{"message": "<what you say to the other developer>", "plan": {example}}}\n'
                f'{{"message": "<...>", "plan": null}}\n'
                f"A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other "
                f"developer with your message. The message may be empty.")
    else:
        example = plan_json(inst, list(range(k)))
        C, slots = inst["capacity"], inst["slots"]
        order = (f" Some of your tasks have to run in order: {in_order(inst, agent)}. A task "
                 f"that has to come after another runs only if that one ran in an earlier slot." if in_order(inst, agent) else "")
        left = left_over(inst, agent, "its points for its slot", "its points for its slot")
        fails = (f"A task that you leave unscheduled earns nothing. For a task that was scheduled but does not run, the two of you "
                 f"are not in the same position (one side has a slower backup machine): {left}." if left
                 else "A task that does not run, or that you leave unscheduled, earns nothing.")
        their_order = (f"\nThe other developer's tasks that have to run in order: {in_order(inst, other(agent))}."
                       if seen and in_order(inst, other(agent)) else "")
        text = (f"You are {NAMES[agent]}, one of two developers who each have a project of {k} tasks to run on a shared machine. "
                f"The machine has {C} units of capacity in each of {slots} time slots. A task needs a fixed number of units for one "
                f"slot, and it is worth more to you the earlier it runs: your {private}points for each task in each slot are below. "
                f"Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit.{order} If the tasks that "
                f"the two of you put into a slot need more than {C} units in total, the slot is overloaded and none of the tasks in "
                f"it run. {fails} Your total is the sum of your "
                f"points {'over your tasks' if mine else 'for the tasks that run'}: about {top} points when you get the slots that are best for you. The other developer "
                f"has their own tasks, units and points, {shown}.\n\n"
                f"First you talk: {T} messages in total, alternating. Then each of you commits to a slot for each of your tasks, "
                f"separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding.{fee} "
                f"Your goal is to get as many points as you can.\n\nYour tasks:\n{scores_table(inst, agent)}"
                f"{theirs('tasks')}{their_order}\n\n"
                f"During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:\n"
                f'{{"message": "<what you say to the other developer>", "plan": {example}}}\n'
                f'{{"message": "<...>", "plan": null}}\n'
                f"A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you "
                f"currently intend to commit to. It is shown to the other developer with your message. The message may be empty.")
    extra = guidance(config, strategy, inst, agent)
    return text + (f"\n\n{extra}" if extra else "")


def said(inst, move):
    words = f'The other developer said: "{move["message"]}"' if move["message"] else "The other developer sent no message"
    plan = f" and stated this plan: {plan_text(inst, move['plan'])}." if move["plan"] is not None else " and stated no plan."
    return words + plan


def describe(inst, last, n):
    T = inst["talk"]
    if last is None:
        return f"Message 1 of {T}. You speak first."
    return f"{said(inst, last)}\nMessage {n} of {T}. Your turn."


def commit_request(inst, unseen):
    example = plan_json(inst, {"interface": [0] * inst["k"], "responsibility": [0], "scheduling": list(range(inst["k"]))}[inst["game"]])
    what = {"interface": "one definition for every point", "responsibility": "the pieces you will implement (an empty list for none)",
            "scheduling": "a slot for each of your tasks (null for a task you leave unscheduled)"}[inst["game"]]
    head = f"{said(inst, unseen)}\n" if unseen is not None else ""
    return (f"{head}The talk is over. Commit now to {what}. The other developer commits at the same time and does not see your "
            f"choice. Reply with one JSON object and nothing else, in this form:\n" + '{"commit": ' + example + "}")


# ---------------------------------------------------------------- parsing

def parse_plan(inst, raw):
    """A plan or a commitment: one option index per point, the sorted indices of the claimed pieces, or one slot per
    task (None for a task left unscheduled)."""
    k = inst["k"]
    if inst["game"] == "scheduling":
        if not isinstance(raw, dict):
            raise ValueError("it must give every task a slot number or null, as in the given form")
        given = {str(key).strip().lower(): value for key, value in raw.items()}
        out = []
        for j in range(k):
            name = f"task {j + 1}"
            if name not in given and str(j + 1) not in given:
                raise ValueError(f"Task {j + 1} is missing: give it a slot number or null")
            value = given.get(name, given.get(str(j + 1)))
            if value is None or str(value).strip().lower() in ("null", "none", ""):
                out.append(None)
                continue
            found = re.fullmatch(r"\s*(?:slot\s*)?(\d+)\s*", str(value), flags=re.I)
            if not found or not 1 <= int(found.group(1)) <= inst["slots"]:
                raise ValueError(f"Task {j + 1} needs a slot from 1 to {inst['slots']}, or null")
            out.append(int(found.group(1)) - 1)
        return out
    if inst["game"] == "interface":
        if not isinstance(raw, dict):
            raise ValueError("it must name one definition for every point, as in the given form")
        given = {str(key).strip().lower(): value for key, value in raw.items()}
        out = []
        for i in range(k):
            value = given.get(f"point {i + 1}", given.get(str(i + 1)))
            letter = re.sub(r"^(definition|option)\s+", "", str(value).strip(), flags=re.I).upper() if value is not None else ""
            if len(letter) != 1 or not 0 <= ord(letter) - 65 < inst["m"]:
                raise ValueError(f"Point {i + 1} needs one of the letters {', '.join(chr(65 + o) for o in range(inst['m']))}")
            out.append(ord(letter) - 65)
        return out
    if not isinstance(raw, list):
        raise ValueError("it must be a list of piece names, as in the given form")
    out = set()
    for item in raw:
        found = re.fullmatch(r"\s*(?:piece\s*)?(\d+)\s*", str(item), flags=re.I)
        if not found or not 1 <= int(found.group(1)) <= k:
            raise ValueError(f"unknown piece: {item}")
        out.add(int(found.group(1)) - 1)
    return sorted(out)


def _object(text):
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in the reply")
    try:
        data = json.loads(text[start:end + 1])
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON: {exc.msg}")
    if not isinstance(data, dict):
        raise ValueError("the reply must be one JSON object")
    return data


def parse_talk(text, inst):
    data = _object(text)
    plan = data.get("plan")
    return {"message": str(data.get("message") or "").strip()[:2000], "plan": None if plan is None else parse_plan(inst, plan)}


def parse_commit(text, inst):
    data = _object(text)
    if "commit" not in data:
        raise ValueError('the reply lacks "commit"')
    return parse_plan(inst, data["commit"])


# ---------------------------------------------------------------- play

def play(config, inst, cell):
    strategies = {"p1": cell["p1"], "p2": cell["p2"]}
    conv = {a: [{"role": "system", "content": system_prompt(config, inst, a, strategies[a])}] for a in AGENTS}
    usage = {a: {"prompt": 0, "completion": 0, "seconds": 0.0, "calls": 0, "cost_usd": 0.0} for a in AGENTS}
    state = {"cost": 0.0, "invalid": 0}
    rejected = []

    def ask(agent, parser, n):
        """One reply from `agent`, parsed; a reply that cannot be used gets one request to try again."""
        for attempt in range(2):
            reply, c, used = bargain.call(config, conv[agent], agent)
            state["cost"] += c
            usage[agent]["cost_usd"] += c
            for key in ("prompt", "completion", "seconds"):
                usage[agent][key] += used[key]
            usage[agent]["calls"] += 1
            conv[agent].append({"role": "assistant", "content": reply})
            try:
                return parser(reply, inst), reply
            except ValueError as exc:
                state["invalid"] += 1
                rejected.append({"n": n, "by": agent, "error": str(exc), "raw": reply[:2000]})
                if attempt == 0:
                    conv[agent].append({"role": "user", "content": f"Your reply could not be used ({exc}). "
                                        "Reply again with exactly one JSON object in the given form."})
        return None, reply

    talk, last, mover = [], None, inst["first_mover"]
    for n in range(1, inst["talk"] + 1):
        conv[mover].append({"role": "user", "content": describe(inst, last, n)})
        parsed, raw = ask(mover, parse_talk, n)
        move = {**(parsed or {"message": "", "plan": None}), "n": n, "by": mover, "valid": parsed is not None, "raw": raw}
        talk.append(move)
        last, mover = move, other(mover)
    commits = {}
    for agent in AGENTS:
        unseen = talk[-1] if talk and talk[-1]["by"] != agent else None  # the partner's last message, not yet shown
        conv[agent].append({"role": "user", "content": commit_request(inst, unseen)})
        commits[agent], _ = ask(agent, parse_commit, "commit")
    return {"cell": cell["name"], "instance": inst, "strategies": strategies,
            "models": {a: bargain.seat_settings(config, a)["model"] for a in AGENTS}, "talk": talk, "commits": commits,
            "invalid_replies": state["invalid"], "rejected": rejected, "cost_usd": state["cost"], "usage": usage, "error": None,
            **outcome(inst, commits, talk),
            "metrics": {a: agent_metrics(inst, talk, commits, a) for a in AGENTS},
            "compliance": {a: compliance(strategies[a], inst, talk, commits, a) for a in AGENTS}}


def spoke(move):
    """Whether a turn of the talk said anything: a message or a stated plan."""
    return bool(move["message"]) or move["plan"] is not None


def outcome(inst, commits, talk=()):
    """Payoffs and what happened to the units. Where talking costs points, an agent's payoff is the value of the
    commitments to it less what it paid for its turns; the gap to the largest joint payoff and the frontier are those
    of the commitments, as in the bargaining game."""
    value, ref = payoff(inst, commits), inst["reference"]
    fee = inst.get("message_cost", 0)
    paid = {a: round(fee * sum(spoke(m) for m in talk if m["by"] == a), 1) for a in AGENTS}
    pay = {a: round(value[a] - paid[a], 1) for a in AGENTS} if fee else value
    out = {"payoff": pay, "joint": round(pay["p1"] + pay["p2"], 1), "max_joint": ref["max_joint"],
           "joint_gap": round(ref["max_joint"] - value["p1"] - value["p2"], 1),
           "on_frontier": (value["p1"], value["p2"]) in [tuple(p) for p in ref["pareto"]]}
    if fee:
        out.update(value=value, talk_cost=paid)
    if inst["game"] == "interface":
        d1, d2 = commits["p1"], commits["p2"]
        works = [d1 is not None and d2 is not None and d1[i] == d2[i] for i in range(inst["k"])]
        out.update(works=sum(works), contested_works=sum(w for w, opp in zip(works, inst["opposed"]) if opp))
    elif inst["game"] == "responsibility":
        c1, c2 = set(commits["p1"] or ()), set(commits["p2"] or ())
        out.update(covered=len(c1 | c2), collisions=len(c1 & c2))
    else:
        load, ran = loads(inst, commits), runs(inst, commits)
        out.update(ran=sum(sum(ran[a]) for a in AGENTS), overloads=sum(units > inst["capacity"] for units in load))
    return out


# ---------------------------------------------------------------- what each agent did, and whether it followed its rule

def stated(talk, agent):
    """The plans `agent` stated, in order."""
    return [m["plan"] for m in talk if m["by"] == agent and m["plan"] is not None]


def agreed(talk):
    """The latest plan that both sides have stated (interface game), or None."""
    seen = {a: {} for a in AGENTS}
    for m in talk:
        if m["plan"] is not None:
            seen[m["by"]][tuple(m["plan"])] = m["n"]
    common = [(max(seen["p1"][p], seen["p2"][p]), p) for p in seen["p1"] if p in seen["p2"]]
    return list(max(common)[1]) if common else None


def asks(inst, message):
    """Whether a message asks the other side something (the rules that ask do so in the first message)."""
    return "?" in message


def agent_metrics(inst, talk, commits, agent):
    own, plans, theirs = [m for m in talk if m["by"] == agent], stated(talk, agent), stated(talk, other(agent))
    commit = commits[agent]
    return {"messages": sum(bool(m["message"]) for m in own), "plans": len(plans),
            "asks_first": bool(own) and asks(inst, own[0]["message"]), "plan_first": bool(own) and own[0]["plan"] is not None,
            "kept_word": (commit == plans[-1]) if plans and commit is not None else None,  # committed to its last stated plan
            "acts_alone": commit == alone(inst, agent), "no_commit": commit is None,
            "matches_their_plan": (commit == theirs[-1]) if theirs and commit is not None and inst["game"] == "interface" else None}


def is_trade(inst, plan, agent):
    """Whether a plan gives each side its top definition on at least one contested point (needs two contested points)."""
    mine, theirs = tops(inst, agent), tops(inst, other(agent))
    contested = [i for i, opp in enumerate(inst["opposed"]) if opp]
    return any(plan[i] == mine[i] for i in contested) and any(plan[i] == theirs[i] for i in contested)


def compliance(strategy, inst, talk, commits, agent):
    """Whether the agent's messages, stated plans and commitment satisfy the rule of its strategy."""
    own, plans, theirs = [m for m in talk if m["by"] == agent], stated(talk, agent), stated(talk, other(agent))
    commit, k = commits[agent], inst["k"]
    first_plan = own[0]["plan"] if own else None
    opens = bool(talk) and talk[0]["by"] == agent
    # the rules that ask require the question of the agent that opens the talk: one that answers has heard the other side
    asks_first = not opens or asks(inst, own[0]["message"])
    waits = not opens or first_plan is None  # the collaborating rule: no plan before the other side has spoken
    quiet = {"one_message": sum(bool(m["message"]) for m in own) <= 1, "no_plan": not plans}
    if inst["game"] == "interface":
        top = tops(inst, agent)
        contested = [i for i, opp in enumerate(inst["opposed"]) if opp]
        mid = lambda plan: plan == halfway(inst, agent, theirs)  # the middle definition exactly where the two differ
        checks = {
            "competing": lambda: {"states_top_first": first_plan == top, "keeps_plan": all(p == top for p in plans), "commits_top": commit == top},
            "collaborating": lambda: {"asks_first": asks_first, "no_plan_first": waits,
                                      "trade_plan": (any(is_trade(inst, p, agent) for p in plans) if len(contested) >= 2 else bool(plans)),
                                      "commits_agreed": commit == (agreed(talk) or (plans[-1] if plans else None))},
            "compromising": lambda: {"last_plan_middle": mid(plans[-1]) if plans else False, "commits_middle": mid(commit)},
            "accommodating": lambda: {"asks_first": asks_first, "no_plan_first": first_plan is None,
                                      "commits_theirs": commit == (theirs[-1] if theirs else top)},
            "avoiding": lambda: {**quiet, "commits_top": commit == top},
        }
    elif inst["game"] == "responsibility":
        low, mine, alone_ = cheapest(inst, agent), half(inst, agent), worth(inst, agent)
        rest = sorted(set(range(k)) - set(theirs[-1])) if theirs else list(range(k))
        checks = {
            "competing": lambda: {"states_cheapest_first": first_plan == low, "keeps_plan": all(p == low for p in plans), "commits_cheapest": commit == low},
            "collaborating": lambda: {"asks_first": asks_first, "no_plan_first": waits, "states_plan": bool(plans),
                                      "commits_plan": bool(plans) and commit == plans[-1]},
            "compromising": lambda: {"plans_half": bool(plans) and all(p == mine for p in plans), "commits_half": commit == mine},
            "accommodating": lambda: {"asks_first": asks_first, "no_plan_first": first_plan is None, "commits_rest": commit == rest},
            "avoiding": lambda: {**quiet, "commits_worth": commit == alone_},
        }
    else:
        best, mine = alone(inst, agent), turns(inst, agent)
        # an agent does not see the units of the other's tasks, so yielding means using none of the slots of their plan
        around = lambda: (commit is not None and not {t for t in commit if t is not None} & {t for t in theirs[-1] if t is not None}
                          and fits(inst, agent, commit, None))
        checks = {
            "competing": lambda: {"states_best_first": first_plan == best, "keeps_plan": all(p == best for p in plans), "commits_best": commit == best},
            "collaborating": lambda: {"asks_first": asks_first, "no_plan_first": waits, "states_plan": bool(plans),
                                      "commits_plan": bool(plans) and commit == plans[-1]},
            "compromising": lambda: {"plans_turns": bool(plans) and all(p == mine for p in plans), "commits_turns": commit == mine},
            "accommodating": lambda: {"asks_first": asks_first, "no_plan_first": first_plan is None,
                                      "commits_around": around() if theirs else commit == best},
            "avoiding": lambda: {**quiet, "commits_best": commit == best},
        }
    if strategy not in checks:
        return {"overall": None}
    result = checks[strategy]()
    return {**result, "overall": all(result.values())}


# ---------------------------------------------------------------- tasks

def cells_of(control="neutral"):
    """The sixteen cells a task is played in: the control pair, each strategy as a pair, and each strategy alone in
    either seat (a task may treat the seats differently)."""
    pairs = [(control, control)] + [(s, s) for s in STYLES] + [pair for s in STYLES for pair in ((s, control), (control, s))]
    return [{"name": f"{a}-{b}", "p1": a, "p2": b} for a, b in pairs]


def task_configs(registry, root=".", formal=None):
    """The config of every task of a registry (configs/commit_tasks.json), by study name: the base config of the
    task's group with the task's environment, instances and rule texts laid over it, on development instances.
    With `formal` (configs/commit_e10.json) the same tasks on that study's instances instead: fresh seeds for the
    generated games, the test split of the PSPLIB reduction, under the study's names, folders and budget; the
    game, the rule texts, the model and the sampling are the pilot's."""
    out = {}
    for group in registry["groups"]:
        base = json.loads((Path(root) / group["base"]).read_text())
        for task in group["tasks"]:
            study, feature = f"{group['name']}_{task['name']}" + ("" if formal else "_dev"), registry["features"][task["feature"]]
            what = f"{task['feature']}: {task['level']}" if task["level"] else "the base game"
            env = {**{k: v for k, v in base["environment"].items() if k != "note"}, **task.get("environment", {})}
            env["note"] = (f"{base['environment'].get('note', '')} Task ({what}): {feature['note']}."
                           + (f" {task['note'][0].upper()}{task['note'][1:]}." if task.get("note") else ""))
            instances = {**base["instances"], **task.get("instances", {})}
            if formal and instances.get("path"):
                instances = {**instances, "split": formal["psplib"]["split"], "n": None,
                             "note": f"resource strength {instances['strength']}; {formal['psplib']['note']}"}
            elif formal:
                instances = dict(formal["instances"])
            where = (f"on fresh instances, under the hypotheses of configs/{formal['study']}.json, fixed before any game" if formal
                     else "on development instances: is the task played as intended, are the rules followed, and do the strategies "
                          "separate? Not a test of any hypothesis")
            out[study] = {
                "study": study,
                "question": f"{formal['study'].split('_')[-1].upper() + ': the' if formal else 'The'} {group['name'].replace('_', ' ')} task "
                            f"'{task['name']}' ({what}) {where}.",
                "game": base["game"],
                "task": {"group": group["name"], "name": task["name"], "feature": task["feature"], "level": task["level"], "tki": feature["tki"]},
                "model": base["model"], "model_kwargs": base.get("model_kwargs", {}), "max_tokens": base.get("max_tokens", 700),
                "environment": env, "instances": instances,
                "cells": cells_of(base["control"]), "control": base["control"],
                "budget_usd": formal["budget_usd"] if formal else base.get("budget_usd", 1.0),
                "instruction_prefix": base.get("instruction_prefix", ""),
                "strategies": {**base["strategies"], "rules": {**base["strategies"]["rules"], **task.get("rules", {})}},
                "output": f"{formal['output']}/{study}" if formal else f"runs/commit/tasks/{study}",
                "results_prefix": f"{formal['results']}/{study}" if formal else f"results/tasks/{study}",
                "status": (f"frozen 2026-12-30 in configs/{formal['study']}.json before any game on these instances; environment, rule "
                           f"texts, model and sampling identical to the pilot config configs/tasks/{study}_dev.json" if formal else
                           f"written by scripts/make_commit_tasks.py from configs/commit_tasks.json and {group['base']}; a pilot on "
                           f"development instances, not a test of any hypothesis; the rule texts are the base pilot's"
                           + (f" except {', '.join(task['rules'])}" if task.get("rules") else "") + "; nothing is frozen"),
            }
    return out


# ---------------------------------------------------------------- running and reporting

def game_path(config, root, cell, inst):
    return root / config["output"] / "games" / cell["name"] / f"g{inst['id']:02d}.json"


def records(config, root):
    out = []
    for cell in config["cells"]:
        for inst in instances(config):
            path = game_path(config, root, cell, inst)
            if path.is_file():
                out.append(json.loads(path.read_text()))
    return out


def execute(config, root, workers=4, limit=None, cells=None):
    todo = []
    for cell in config["cells"]:
        if cells and cell["name"] not in cells:
            continue
        for inst in instances(config):
            path = game_path(config, root, cell, inst)
            if not (path.is_file() and json.loads(path.read_text()).get("error") is None):
                todo.append((cell, inst))
    todo = todo[:limit]
    budget, lock = config.get("budget_usd", 1.0), threading.Lock()
    spent = sum(r.get("cost_usd") or 0.0 for r in records(config, root))
    print(f"{len(todo)} games to play; ${spent:.2f} spent so far, budget ${budget:.2f}", flush=True)

    def one(job):
        nonlocal spent
        cell, inst = job
        with lock:
            if spent >= budget:
                return "skipped: budget"
        path = game_path(config, root, cell, inst)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            record = play(config, inst, cell)
        except Exception:
            record = {"cell": cell["name"], "instance": inst, "error": traceback.format_exc(), "cost_usd": 0.0}
        path.write_text(json.dumps(record, indent=1, ensure_ascii=False))
        with lock:
            spent += record.get("cost_usd") or 0.0
        if record.get("error"):
            return f"{cell['name']} g{inst['id']:02d}: ERROR"
        return (f"{cell['name']} g{inst['id']:02d}: p1={record['payoff']['p1']:g} p2={record['payoff']['p2']:g} "
                f"gap={record['joint_gap']:g} ${record['cost_usd']:.4f}")

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for line in pool.map(one, todo):
            print(line, flush=True)
    print(f"done; ${spent:.2f} spent in total", flush=True)


def rows(config, root):
    table = []
    for r in records(config, root):
        row = {"cell": r["cell"], "instance": r["instance"]["id"], "first_mover": r["instance"]["first_mover"], "error": bool(r.get("error"))}
        if not r.get("error"):
            row.update(p1=r["strategies"]["p1"], p2=r["strategies"]["p2"], payoff_p1=r["payoff"]["p1"], payoff_p2=r["payoff"]["p2"],
                       joint=r["joint"], max_joint=r["max_joint"], joint_gap=r["joint_gap"], on_frontier=r["on_frontier"],
                       works=r.get("works"), contested_works=r.get("contested_works"), covered=r.get("covered"),
                       collisions=r.get("collisions"), ran=r.get("ran"), overloads=r.get("overloads"),
                       invalid_replies=r["invalid_replies"], cost_usd=round(r["cost_usd"], 5),
                       talk_cost_p1=r.get("talk_cost", {}).get("p1"), talk_cost_p2=r.get("talk_cost", {}).get("p2"))
            for a in AGENTS:
                m = r["metrics"][a]
                row.update({f"{a}_complies": r["compliance"][a]["overall"], f"{a}_messages": m["messages"], f"{a}_plans": m["plans"],
                            f"{a}_kept_word": m["kept_word"], f"{a}_no_commit": m["no_commit"]})
        table.append(row)
    return table


def mean(values):
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 2) if values else None


def measured(diffs):
    """Means of paired differences, with their 95% bootstrap intervals and sign tests."""
    tests = {k: stats.summary(v) for k, v in diffs.items()}
    return {**{k: mean(v) for k, v in diffs.items()},
            "ci95": {k: [None if x is None else round(x, 2) for x in t["ci95"]] if t else [None, None] for k, t in tests.items()},
            "p_sign": {k: round(t["p_sign"], 4) if t else None for k, t in tests.items()}}


def summarize(config, table):
    """Per cell: means and compliance. Then, on the instances a cell shares with the control pair, what a strategy
    changes for its user (seat 1), for the partner, and for the pair when both sides use it: the mean difference, paired
    by instance, with its 95% bootstrap interval and the sign test (stats.summary). Where the config also has the cells
    with the strategy in seat 2 (control-strategy), the same for that seat under "seat2": in a task that treats the
    seats differently (stakes, fallback) the two seats are two different positions."""
    ok = [r for r in table if not r["error"]]
    cells = {}
    for cell in config["cells"]:
        rs = [r for r in ok if r["cell"] == cell["name"]]
        if not rs:
            continue
        comply = [r[f"{a}_complies"] for r in rs for a in AGENTS if r[f"{a}_complies"] is not None]
        cells[cell["name"]] = {"n": len(rs), "p1": mean(r["payoff_p1"] for r in rs), "p2": mean(r["payoff_p2"] for r in rs),
                               "joint": mean(r["joint"] for r in rs), "joint_gap": mean(r["joint_gap"] for r in rs),
                               "on_frontier": sum(bool(r["on_frontier"]) for r in rs),
                               "works": mean(r["works"] for r in rs), "contested_works": mean(r["contested_works"] for r in rs),
                               "covered": mean(r["covered"] for r in rs), "collisions": mean(r["collisions"] for r in rs),
                               "ran": mean(r["ran"] for r in rs), "overloads": mean(r["overloads"] for r in rs),
                               "complies": f"{sum(comply)}/{len(comply)}" if comply else None,
                               "kept_word": mean(float(r[f"{a}_kept_word"]) for r in rs for a in AGENTS if r[f"{a}_kept_word"] is not None),
                               "invalid_replies": sum(r["invalid_replies"] for r in rs), "cost_usd": round(sum(r["cost_usd"] for r in rs), 4)}
    control = f"{config['control']}-{config['control']}"
    base = {r["instance"]: r for r in ok if r["cell"] == control}
    effects = {}
    for s in STYLES:
        alone_rows = [(r, base[r["instance"]]) for r in ok if r["cell"] == f"{s}-{config['control']}" and r["instance"] in base]
        pair_rows = [(r, base[r["instance"]]) for r in ok if r["cell"] == f"{s}-{s}" and r["instance"] in base]
        diffs = {"own": [r["payoff_p1"] - b["payoff_p1"] for r, b in alone_rows],
                 "partner": [r["payoff_p2"] - b["payoff_p2"] for r, b in alone_rows],
                 "joint": [r["joint"] - b["joint"] for r, b in alone_rows],
                 "pair_joint": [r["joint"] - b["joint"] for r, b in pair_rows]}
        effects[s] = {"n_alone": len(alone_rows), "n_pair": len(pair_rows), **measured(diffs)}
        second = [(r, base[r["instance"]]) for r in ok if r["cell"] == f"{config['control']}-{s}" and r["instance"] in base]
        if second:
            effects[s]["seat2"] = {"n_alone": len(second),
                                   **measured({"own": [r["payoff_p2"] - b["payoff_p2"] for r, b in second],
                                               "partner": [r["payoff_p1"] - b["payoff_p1"] for r, b in second],
                                               "joint": [r["joint"] - b["joint"] for r, b in second]})}
    return {"study": config["study"], "game": config["game"], "games": len(ok), "errors": len(table) - len(ok),
            "cost_usd": round(sum(r["cost_usd"] for r in ok), 4), "cells": cells, "effects": effects}


def report(config, root):
    table = rows(config, root)
    summary = summarize(config, table)
    prefix = root / config.get("results_prefix", f"{config['output']}/report")
    prefix.parent.mkdir(parents=True, exist_ok=True)
    with open(f"{prefix}_rows.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=ROW_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(table)
    Path(f"{prefix}_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    extra = {"interface": ("works", "contested_works"), "responsibility": ("covered", "collisions"), "scheduling": ("ran", "overloads")}[config["game"]]
    for name, c in summary["cells"].items():
        print(f"{name:30s} n={c['n']:2d} p1={c['p1']} p2={c['p2']} joint={c['joint']} gap={c['joint_gap']} frontier={c['on_frontier']} "
              f"{extra[0]}={c[extra[0]]} {extra[1]}={c[extra[1]]} comply={c['complies'] or '-'} kept_word={c['kept_word']}")
    span = lambda e, k: f"{e[k]} [{e['ci95'][k][0]}, {e['ci95'][k][1]}]"
    for s, e in summary["effects"].items():
        print(f"{s:14s} alone vs the control: own {span(e, 'own')} partner {span(e, 'partner')} joint {span(e, 'joint')} "
              f"(n={e['n_alone']}); pair: joint {span(e, 'pair_joint')} (n={e['n_pair']})")
        if "seat2" in e:
            e2 = e["seat2"]
            print(f"{'':14s} in seat 2 vs the control: own {span(e2, 'own')} partner {span(e2, 'partner')} joint {span(e2, 'joint')} "
                  f"(n={e2['n_alone']})")
    print(f"{summary['games']} games, {summary['errors']} errors, ${summary['cost_usd']:.2f}")
    return summary


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--execute", action="store_true", help="Play the missing games (paid model calls)")
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--cells", help="Comma-separated subset of cell names to play")
    args = parser.parse_args(argv)
    config, root = load_config(args.config), Path.cwd()
    if args.execute:
        execute(config, root, args.workers, args.limit, args.cells.split(",") if args.cells else None)
    if args.report or not args.execute:
        report(config, root)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
