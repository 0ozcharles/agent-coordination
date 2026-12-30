"""Write one config per task of the talk-then-commit games, and check the tasks without playing them.

    PYTHONPATH=src python3 scripts/make_commit_tasks.py            # configs/tasks/<study>.json from configs/commit_tasks.json
    PYTHONPATH=src python3 scripts/make_commit_tasks.py --check    # also build every task's development instances
    PYTHONPATH=src python3 scripts/make_commit_tasks.py --export   # also write the development instances as data

--check calls no model. For every task it builds the development instances and every prompt, and writes the structure
of the task to results/commit_tasks_structure.json: the largest joint payoff, the size of the frontier, and what two
pairs of fixed commitments pay as a share of the largest joint payoff: each side acting as if alone (what the avoiding
rule commits to; in the interface and the scheduling game also the competing rule), and each side taking the
compromising rule's part (the middle definitions, its half of the pieces, its turn of the slots). Costs of talking are
not in these figures.

--export calls no model either. The instances of these games are built from a seed when a study runs, so no file holds
them; --export writes the development instances of every task to data/commit_tasks_dev_instances.json, and to
data/commit_tasks_dev_examples.md the first instance of every task as the default agent in Developer 1's seat reads it,
with Developer 2's table.

    PYTHONPATH=src python3 scripts/make_commit_tasks.py --e10 --check   # the formal study (configs/commit_e10.json): configs/tasks_e10/

--e10 writes the same 45 tasks on the formal study's instances (fresh seeds, the PSPLIB test split), frozen with the
hypotheses in configs/commit_e10.json on 2026-12-30; its --check writes results/commit_tasks_e10_structure.json.
"""
import argparse
import json
import sys
import time
from pathlib import Path

from agent_coordination import commit

ROOT = Path(__file__).resolve().parents[1]
REGISTRY, OUT, STRUCTURE = ROOT / "configs/commit_tasks.json", ROOT / "configs/tasks", ROOT / "results/commit_tasks_structure.json"
FORMAL = ROOT / "configs/commit_e10.json"
DATA, EXAMPLES = ROOT / "data/commit_tasks_dev_instances.json", ROOT / "data/commit_tasks_dev_examples.md"
TITLES = {"interface": "Interface game", "responsibility": "Responsibility game", "scheduling": "Scheduling game"}


def compromise(inst, agent):
    """The commitment the compromising rule names."""
    if inst["game"] == "interface":
        top = commit.tops(inst, agent)
        return [commit.middle(inst, agent, i) if inst["opposed"][i] else top[i] for i in range(inst["k"])]
    return commit.half(inst, agent) if inst["game"] == "responsibility" else commit.turns(inst, agent)


def structure(config):
    started = time.time()
    insts = commit.instances(config)
    mean = lambda values: round(sum(values) / len(values), 1)
    joint = lambda inst, acts: sum(commit.payoff(inst, acts).values())
    for inst in insts:  # every prompt builds, and no placeholder of a rule text is left unfilled
        for agent in commit.AGENTS:
            for strategy in ("neutral", *commit.STYLES):
                text = commit.guidance(config, strategy, inst, agent)
                for key in ("top", "middle", "cheapest", "half", "worth", "alone", "turns"):
                    if "{" + key + "}" in text:
                        raise ValueError(f"{config['study']}: {{{key}}} is not filled in the {strategy} rule")
                commit.system_prompt(config, inst, agent, strategy)
    return {"game": config["game"], "feature": config["task"]["feature"], "level": config["task"]["level"],
            "instances": len(insts), "units": insts[0]["k"], "talk": insts[0]["talk"],
            "max_joint": mean([i["reference"]["max_joint"] for i in insts]),
            "frontier_points": mean([len(i["reference"]["pareto"]) for i in insts]),
            "alone_p1": mean([i["reference"]["alone"]["p1"] for i in insts]),
            "alone_p2": mean([i["reference"]["alone"]["p2"] for i in insts]),
            "alone_share": mean([100 * sum(i["reference"]["alone"].values()) / i["reference"]["max_joint"] for i in insts]),
            "compromise_share": mean([100 * joint(i, {a: compromise(i, a) for a in commit.AGENTS}) / i["reference"]["max_joint"] for i in insts]),
            "seconds": round(time.time() - started, 2)}


def export(configs):
    """The development instances of every task as data, and the first of each as an agent reads it."""
    tasks = [(study, config, commit.instances(config)) for study, config in configs.items()]
    lines = ["{", ' "note": ' + json.dumps(
        "The development instances of the 45 tasks of the talk-then-commit games, as built by "
        "agent_coordination.commit.instances from each config in configs/tasks (scripts/make_commit_tasks.py --export). "
        "values, costs and table are each side's private numbers; reference holds the largest joint payoff, a pair of "
        "commitments that reaches it, the frontier and what each side gets acting as if alone. Development instances "
        "only: no test instance is drawn until a design is frozen.") + ",", ' "tasks": [']
    for n, (study, config, insts) in enumerate(tasks):
        head = {"study": study, "game": config["game"], "feature": config["task"]["feature"], "level": config["task"]["level"],
                "environment": config["environment"], "drawn_from": config["instances"]}
        lines.append("  " + json.dumps(head, ensure_ascii=False)[:-1] + ', "instances": [')
        lines += ["   " + json.dumps(inst) + ("," if i + 1 < len(insts) else "") for i, inst in enumerate(insts)]
        lines.append("  ]}" + ("," if n + 1 < len(tasks) else ""))
    DATA.write_text("\n".join([*lines, " ]", "}"]) + "\n")
    json.loads(DATA.read_text())
    text = ["# Tasks of the talk-then-commit games: one development instance of each, as an agent reads it", "",
            "Written by `scripts/make_commit_tasks.py --export`; do not edit by hand. Every instance of every task is in "
            "`data/commit_tasks_dev_instances.json`, the tasks are listed in `configs/commit_tasks.json`, and the config a "
            "task is played from is `configs/tasks/<study>.json`.", "",
            "For each task: the whole prompt of the default agent in Developer 1's seat on the task's first development "
            "instance, then Developer 2's private table for the same instance, then the largest joint payoff and a pair of "
            "commitments that reaches it. An agent given a strategy reads the same prompt with its rule added at the end "
            "(`strategies.rules` in the config).", ""]
    last = None
    for study, config, insts in tasks:
        inst, game = insts[0], config["game"]
        group = TITLES[game] + (", instances reduced from PSPLIB" if inst.get("source") else "")
        if group != last:
            text += [f"## {group}", ""]
            last = group
        task = config["task"]
        ref = inst["reference"]
        order = commit.in_order(inst, "p2")
        text += [f"### {study}", "",
                 ("The base game" if task["feature"] == "base" else f"{task['feature'].capitalize()}: {task['level']}")
                 + f". {len(insts)} development instances.", "",
                 "Developer 1 reads:", "", "```", commit.system_prompt(config, inst, "p1", "neutral"), "```", "",
                 "Developer 2's table:", "", "```", commit.scores_table(inst, "p2") + (f"\nIn order: {order}." if order else ""), "```", "",
                 f"Largest joint payoff {ref['max_joint']:g}, reached when Developer 1 commits to "
                 f"{commit.plan_text(inst, ref['efficient']['p1'])} and Developer 2 to {commit.plan_text(inst, ref['efficient']['p2'])}.", ""]
    EXAMPLES.write_text("\n".join(text))
    print(f"{sum(len(insts) for _, _, insts in tasks)} instances of {len(tasks)} tasks in {DATA.relative_to(ROOT)}; "
          f"one of each as read in {EXAMPLES.relative_to(ROOT)}")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="Build every task's development instances (no model call)")
    parser.add_argument("--export", action="store_true", help="Write every task's development instances as data (no model call)")
    parser.add_argument("--e10", action="store_true", help="The formal study's configs instead (configs/commit_e10.json): fresh "
                                                           "instances, written to configs/tasks_e10; --check builds them, --export is refused")
    args = parser.parse_args(argv)
    formal = json.loads(FORMAL.read_text()) if args.e10 else None
    out = ROOT / formal["configs"] if formal else OUT
    structure_path = STRUCTURE.with_name("commit_tasks_e10_structure.json") if formal else STRUCTURE
    configs = commit.task_configs(json.loads(REGISTRY.read_text()), ROOT, formal)
    out.mkdir(parents=True, exist_ok=True)
    for stale in set(out.glob("*.json")) - {out / f"{study}.json" for study in configs}:
        stale.unlink()
    for study, config in configs.items():
        (out / f"{study}.json").write_text(json.dumps(config, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(configs)} task configs in {out.relative_to(ROOT)}")
    if args.check:
        table = {}
        for study, config in configs.items():
            row = table[study] = structure(commit.load_config(out / f"{study}.json"))
            print(f"{study:42s} n={row['instances']:3d} units={row['units']} talk={row['talk']} max joint={row['max_joint']:6.1f} "
                  f"frontier={row['frontier_points']:5.1f} alone={row['alone_p1']:5.1f}/{row['alone_p2']:5.1f} ({row['alone_share']:5.1f}%) "
                  f"compromise={row['compromise_share']:5.1f}% {row['seconds']:.2f}s")
        structure_path.write_text(json.dumps(table, indent=1) + "\n")
        print(f"structure of {len(table)} tasks in {structure_path.relative_to(ROOT)}")
    if args.export:
        if formal:
            raise SystemExit("--export writes development instances only; the formal study's instances are not written out")
        export({study: commit.load_config(out / f"{study}.json") for study in configs})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
