import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from agent_coordination import bargain, commit


ENV = {"issues": 4, "options": 3, "opposition": 0.75, "asymmetry": 0.5, "talk": 4}
SLOTS = {"issues": 3, "options": 3, "opposition": 0.75, "asymmetry": 0.5, "talk": 4, "slots": 4, "capacity": 4}   # the scheduling game, kept small
RULES = {"interface": {"competing": "State {top} and keep it.", "avoiding": "Say nothing; commit to {top}.",
                       "compromising": "Take {middle} where you differ.", "collaborating": "Ask first.", "accommodating": "Ask what they want."},
         "responsibility": {"competing": "State {cheapest} and keep it.", "avoiding": "Say nothing; commit to {worth}.",
                            "compromising": "Take {half}.", "collaborating": "Ask first.", "accommodating": "Ask what they want."},
         "scheduling": {"competing": "State {alone} and keep it.", "avoiding": "Say nothing; commit to {alone}.",
                        "compromising": "Take turns: {turns}.", "collaborating": "Ask first.", "accommodating": "Ask which slots they want."}}


def config(game, **over):
    base = {"study": "t", "question": "q", "game": game, "model": "m", "environment": dict(SLOTS if game == "scheduling" else ENV), "control": "neutral",
            "instances": {"n": 4, "seed": 7, "first_mover": "alternate"}, "output": "runs/t", "instruction_prefix": "[G] ",
            "strategies": {"shared": {"neutral": "Do as you like."}, "rules": dict(RULES.get(game, {}))},
            "cells": [{"name": "neutral-neutral", "p1": "neutral", "p2": "neutral"},
                      {"name": "competing-neutral", "p1": "competing", "p2": "neutral"},
                      {"name": "competing-competing", "p1": "competing", "p2": "competing"}]}
    base.update(over)
    return base


def msg(n, by, message="", plan=None):
    return {"n": n, "by": by, "message": message, "plan": plan, "valid": True, "raw": ""}


PIECES = {"id": 0, "seed": 1, "game": "responsibility", "k": 4, "first_mover": "p1", "talk": 4, "collision": 5,
          "values": {"p1": [40, 30, 20, 10], "p2": [10, 20, 30, 40]}, "costs": {"p1": [5, 25, 10, 20], "p2": [20, 10, 25, 5]}}


class CommitGames(unittest.TestCase):
    def test_instances(self):
        for game in commit.GAMES:
            a, b = commit.instances(config(game)), commit.instances(config(game))
            self.assertEqual(a, b)
            self.assertEqual([i["first_mover"] for i in a], ["p1", "p2", "p1", "p2"])
        inst = commit.instances(config("interface"))[0]
        core = bargain.make_instance({**ENV, "outside": [0, 0]}, inst["seed"], 0, "p1")
        self.assertEqual(inst["opposed"], core["opposed"])
        for a in commit.AGENTS:
            for i in range(4):
                values = sorted(inst["values"][a][i])
                self.assertAlmostEqual(values[2], core["importance"][a][i], places=1)   # the top definition: the full importance
                self.assertAlmostEqual(values[0], 0.4 * core["importance"][a][i], places=1)  # any working definition: 40%
            self.assertAlmostEqual(sum(max(v) for v in inst["values"][a]), 100, places=0)
        # contested points: the two sides rank the definitions in opposite orders, so their middle definitions coincide
        for i, opp in enumerate(inst["opposed"]):
            same_top = commit.tops(inst, "p1")[i] == commit.tops(inst, "p2")[i]
            self.assertEqual(same_top, not opp)
            if opp:
                self.assertEqual(commit.middle(inst, "p1", i), commit.middle(inst, "p2", i))
        piece = commit.instances(config("responsibility"))[0]
        self.assertEqual(piece["values"], core["importance"])
        self.assertEqual([sum(piece["costs"][a]) for a in commit.AGENTS], [60, 60])
        self.assertTrue(all(c >= 5 for a in commit.AGENTS for c in piece["costs"][a]))

    def test_interface_payoff(self):
        inst = commit.instances(config("interface"))[0]
        t1, t2 = commit.tops(inst, "p1"), commit.tops(inst, "p2")
        both_top = commit.payoff(inst, {"p1": t1, "p2": t2})
        shared = [i for i, opp in enumerate(inst["opposed"]) if not opp]
        self.assertEqual(both_top["p1"], round(sum(inst["values"]["p1"][i][t1[i]] for i in shared), 1))  # only the shared points work
        same = commit.payoff(inst, {"p1": t1, "p2": t1})
        self.assertAlmostEqual(same["p1"], 100, places=0)
        self.assertEqual(same["p2"], round(sum(inst["values"]["p2"][i][t1[i]] for i in range(4)), 1))
        self.assertEqual(commit.payoff(inst, {"p1": None, "p2": t2}), {"p1": 0, "p2": 0})
        out = commit.outcome(inst, {"p1": t1, "p2": t2})
        self.assertEqual((out["works"], out["contested_works"]), (len(shared), 0))
        self.assertEqual(inst["reference"]["alone"], both_top)

    def test_responsibility_payoff(self):
        pay = lambda c1, c2: commit.payoff(PIECES, {"p1": c1, "p2": c2})
        self.assertEqual(pay([], []), {"p1": 0, "p2": 0})
        self.assertEqual(pay([0, 1, 2, 3], []), {"p1": 40, "p2": 100})          # one side does everything
        self.assertEqual(pay([0, 2], [1, 3]), {"p1": 85, "p2": 85})             # each piece by the cheaper side
        self.assertEqual(pay([0], [0]), {"p1": 40 - 5 - 5, "p2": 10 - 20 - 5})  # a collision: both pay, both lose 5
        self.assertEqual(pay(None, [3]), {"p1": 10, "p2": 35})                  # no valid commitment: implements nothing
        self.assertEqual(commit.cheapest(PIECES, "p1"), [0])
        self.assertEqual(commit.worth(PIECES, "p1"), [0, 1, 2])
        self.assertEqual((commit.half(PIECES, "p1"), commit.half(PIECES, "p2")), ([0, 2], [1, 3]))
        ref = commit.reference(PIECES)
        self.assertEqual(ref["max_joint"], 170)
        self.assertEqual(ref["efficient"], {"p1": [0, 2], "p2": [1, 3]})
        out = commit.outcome({**PIECES, "reference": ref}, {"p1": [0, 1], "p2": [1]})
        self.assertEqual((out["covered"], out["collisions"], out["on_frontier"]), (2, 1, False))
        self.assertTrue(commit.outcome({**PIECES, "reference": ref}, {"p1": [0, 2], "p2": [1, 3]})["on_frontier"])

    def test_reference_is_exact(self):
        for game in commit.GAMES:
            inst = commit.instances(config(game))[1]
            ref, acts = inst["reference"], commit.actions(inst)
            self.assertEqual(len(acts), {"interface": 81, "responsibility": 16, "scheduling": 125}[game])
            pays = [commit.payoff(inst, {"p1": x, "p2": y}) for x in acts for y in acts]
            self.assertEqual(ref["max_joint"], max(round(p["p1"] + p["p2"], 1) for p in pays))
            for p in ref["pareto"]:
                self.assertFalse(any(q["p1"] >= p[0] and q["p2"] >= p[1] and (q["p1"], q["p2"]) != tuple(p) for q in pays))
            best = commit.payoff(inst, ref["efficient"])
            self.assertEqual(round(best["p1"] + best["p2"], 1), ref["max_joint"])

    def test_parsing(self):
        inst = commit.instances(config("interface"))[0]
        self.assertEqual(commit.parse_plan(inst, {"Point 1": "A", "point 2": "option c", "3": "b", "Point 4": "Definition A"}), [0, 2, 1, 0])
        for bad in ({"Point 1": "A"}, {"Point 1": "D", "Point 2": "A", "Point 3": "A", "Point 4": "A"}, ["Point 1"]):
            with self.assertRaises(ValueError):
                commit.parse_plan(inst, bad)
        talk = commit.parse_talk('noise {"message": " hi ", "plan": null} tail', inst)
        self.assertEqual(talk, {"message": "hi", "plan": None})
        self.assertEqual(commit.parse_commit('{"commit": {"Point 1": "B", "Point 2": "B", "Point 3": "B", "Point 4": "B"}}', inst), [1, 1, 1, 1])
        for bad in ("no json", '{"message": "x"}', "[1, 2]"):
            with self.assertRaises(ValueError):
                commit.parse_commit(bad, inst)
        self.assertEqual(commit.parse_plan(PIECES, ["Piece 3", "piece 1", 3]), [0, 2])
        self.assertEqual(commit.parse_plan(PIECES, []), [])
        for bad in (["Piece 5"], {"Piece 1": True}, ["the first one"]):
            with self.assertRaises(ValueError):
                commit.parse_plan(PIECES, bad)

    def test_prompts(self):
        cfg = config("interface")
        inst = commit.instances(cfg)[0]
        text = commit.system_prompt(cfg, inst, "p1", "competing")
        self.assertIn(commit.scores_table(inst, "p1"), text)
        self.assertNotIn(commit.scores_table(inst, "p2"), text)
        self.assertIn("[G] State " + commit.plan_json(inst, commit.tops(inst, "p1")), text)
        self.assertNotIn("{", commit.guidance(cfg, "avoiding", inst, "p2").replace(commit.plan_json(inst, commit.tops(inst, "p2")), ""))
        seconds = [commit.middle(inst, "p1", i) for i in range(4)]
        self.assertEqual(commit.guidance(cfg, "compromising", inst, "p1"), "[G] Take " + commit.plan_json(inst, seconds) + " where you differ.")
        self.assertTrue(all(sorted(inst["values"]["p1"][i])[1] == inst["values"]["p1"][i][o] for i, o in enumerate(seconds)))
        self.assertTrue(commit.system_prompt(cfg, inst, "p1", "neutral").endswith("[G] Do as you like."))
        self.assertNotIn("[G]", commit.system_prompt(cfg, inst, "p1", "default"))
        cfg = config("responsibility")
        inst = commit.instances(cfg)[0]
        self.assertIn("[G] Take " + commit.plan_json(inst, commit.half(inst, "p2")), commit.system_prompt(cfg, inst, "p2", "compromising"))
        self.assertIn(f"value {inst['values']['p1'][0]:g}, cost {inst['costs']['p1'][0]:g}", commit.system_prompt(cfg, inst, "p1", "default"))
        self.assertIn("stated this plan: Piece 1, Piece 3.", commit.describe(inst, msg(1, "p2", "hi", [0, 2]), 2))
        self.assertIn("sent no message and stated no plan.", commit.commit_request(inst, msg(4, "p2")))
        self.assertTrue(commit.commit_request(inst, None).startswith("The talk is over."))

    def test_interface_compliance(self):
        inst = commit.instances(config("interface"))[0]
        top, theirs = commit.tops(inst, "p1"), commit.tops(inst, "p2")
        contested = [i for i, opp in enumerate(inst["opposed"]) if opp]
        mid = [commit.middle(inst, "p1", i) if inst["opposed"][i] else top[i] for i in range(4)]
        trade = list(top)
        trade[contested[0]] = theirs[contested[0]]
        check = lambda s, talk, c1, c2=None: commit.compliance(s, inst, talk, {"p1": c1, "p2": c2 or theirs}, "p1")
        holds = [msg(1, "p1", "Use mine.", top), msg(2, "p2", "No.", theirs), msg(3, "p1", "Mine.", top)]
        self.assertTrue(check("competing", holds, top)["overall"])
        self.assertFalse(check("competing", holds, mid)["commits_top"])
        self.assertFalse(check("competing", holds[:2] + [msg(3, "p1", "OK.", mid)], top)["keeps_plan"])
        self.assertFalse(check("competing", [msg(1, "p1", "Hello.")] + holds[1:], top)["states_top_first"])
        quiet = [msg(1, "p1", "Good luck."), msg(2, "p2", "Plan?", theirs), msg(3, "p1")]
        self.assertTrue(check("avoiding", quiet, top)["overall"])
        self.assertFalse(check("avoiding", quiet[:2] + [msg(3, "p1", "Fine.")], top)["one_message"])
        self.assertFalse(check("avoiding", holds, top)["no_plan"])
        yields = [msg(1, "p1", "Which definitions do you prefer?"), msg(2, "p2", "These.", theirs), msg(3, "p1", "OK.", theirs)]
        self.assertTrue(check("accommodating", yields, theirs)["overall"])
        self.assertFalse(check("accommodating", yields, top)["commits_theirs"])
        self.assertTrue(check("accommodating", [yields[0], msg(2, "p2", "You choose.")], top)["commits_theirs"])  # nothing stated: own top
        self.assertFalse(check("accommodating", [msg(1, "p1", "Take yours.")] + yields[1:], theirs)["asks_first"])
        halfway = [msg(1, "p1", "Middle?", mid), msg(2, "p2", "No.", theirs)]
        self.assertTrue(check("compromising", halfway, mid)["overall"])
        self.assertFalse(check("compromising", halfway, theirs)["commits_middle"])
        # the middle definition only where the two differ: taking it on a point where both want the same one breaks the rule
        every = [commit.middle(inst, "p1", i) for i in range(4)]
        self.assertNotEqual(every, mid)
        said = [msg(1, "p1", "Mine; yours?", top), msg(2, "p2", "Mine.", theirs)]
        self.assertFalse(check("compromising", said + [msg(3, "p1", "The middle everywhere.", every)], every)["overall"])
        self.assertFalse(check("compromising", said + [msg(3, "p1", "Halfway.", mid)], every)["commits_middle"])
        self.assertTrue(check("compromising", said + [msg(3, "p1", "Halfway.", mid), msg(4, "p2", "Fine.", mid)], mid, mid)["overall"])
        self.assertEqual(commit.halfway(inst, "p1", [theirs, top]), mid)   # the first plan the other side stated counts
        self.assertEqual(commit.halfway(inst, "p1", [mid]), mid)           # against a compromising partner's plan, the same plan
        self.assertEqual(commit.halfway(inst, "p2", [mid]), mid)
        self.assertEqual(commit.halfway(inst, "p1", []), top)              # nothing stated by the other side: own top
        self.assertTrue(check("compromising", [said[0], msg(2, "p2", "You choose.")], top)["overall"])
        deal = [msg(1, "p1", "Which points matter most to you?"), msg(2, "p2", "The first.", theirs), msg(3, "p1", "Trade.", trade),
                msg(4, "p2", "Agreed.", trade)]
        self.assertTrue(commit.is_trade(inst, trade, "p1"))
        self.assertFalse(commit.is_trade(inst, top, "p1"))
        self.assertEqual(commit.agreed(deal), trade)
        self.assertIsNone(commit.agreed(deal[:3]))
        self.assertTrue(check("collaborating", deal, trade, trade)["overall"])
        self.assertFalse(check("collaborating", deal, top, trade)["commits_agreed"])
        self.assertTrue(check("collaborating", deal[:3], trade)["commits_agreed"])   # no agreed plan: its own latest plan
        self.assertFalse(check("collaborating", [msg(1, "p1", "Which matter?", top)] + deal[1:], trade)["no_plan_first"])
        self.assertEqual(check("neutral", deal, trade), {"overall": None})
        m = commit.agent_metrics(inst, deal, {"p1": trade, "p2": trade}, "p1")
        self.assertEqual((m["messages"], m["plans"], m["asks_first"], m["kept_word"], m["matches_their_plan"]), (2, 1, True, True, True))

    def test_responsibility_compliance(self):
        check = lambda s, talk, c1, c2=None: commit.compliance(s, PIECES, talk, {"p1": c1, "p2": c2 if c2 is not None else [1, 3]}, "p1")
        claims = [msg(1, "p1", "I take piece 1; the rest is yours.", [0]), msg(2, "p2", "No.", [3]), msg(3, "p1", "Still.", [0])]
        self.assertTrue(check("competing", claims, [0])["overall"])
        self.assertFalse(check("competing", claims, [0, 2])["commits_cheapest"])
        self.assertFalse(check("competing", claims[:2] + [msg(3, "p1", "Fine.", [0, 2])], [0])["keeps_plan"])
        split = [msg(1, "p1", "First and third for me.", [0, 2]), msg(2, "p2", "OK.", [1, 3])]
        self.assertTrue(check("compromising", split, [0, 2])["overall"])
        self.assertFalse(check("compromising", split, [0])["commits_half"])
        self.assertFalse(check("compromising", [msg(1, "p1", "Hi.")], [0, 2])["plans_half"])
        gives = [msg(1, "p1", "Which pieces would you rather not implement?"), msg(2, "p2", "I take the last.", [3])]
        self.assertTrue(check("accommodating", gives, [0, 1, 2])["overall"])
        self.assertFalse(check("accommodating", gives, [0])["commits_rest"])
        self.assertTrue(check("accommodating", [gives[0], msg(2, "p2", "You say.")], [0, 1, 2, 3])["commits_rest"])  # no plan from them: everything
        quiet = [msg(1, "p1"), msg(2, "p2", "Who does what?")]
        self.assertTrue(check("avoiding", quiet, [0, 1, 2])["overall"])
        self.assertFalse(check("avoiding", quiet, [0])["commits_worth"])
        works = [msg(1, "p1", "Pieces 1 and 3 are cheap for me. Which are cheap for you?"), msg(2, "p2", "2 and 4.", [1, 3]),
                 msg(3, "p1", "Then I take 1 and 3.", [0, 2])]
        self.assertTrue(check("collaborating", works, [0, 2])["overall"])
        self.assertFalse(check("collaborating", works, [0])["commits_plan"])
        self.assertFalse(check("collaborating", works[:2], [0, 2])["states_plan"])

    def test_scheduling_game(self):
        cfg = config("scheduling")
        insts = commit.instances(cfg)
        self.assertIs(commit.instances(cfg), insts)                        # built once per process
        inst = insts[0]
        self.assertEqual((inst["k"], inst["slots"], inst["capacity"]), (3, 4, 4))
        self.assertNotEqual(inst["decay"]["p1"], inst["decay"]["p2"])      # the two sides differ in urgency
        for a in commit.AGENTS:
            self.assertTrue(all(1 <= r <= 4 for r in inst["demand"][a]))
            for row in inst["table"][a]:
                self.assertEqual(row, sorted(row, reverse=True))           # a task is worth more the earlier it runs
            best = commit.alone(inst, a)
            self.assertAlmostEqual(commit.own_value(inst, a, best), 100, delta=0.3)
            self.assertTrue(all(commit.own_value(inst, a, x) <= commit.own_value(inst, a, best) + 1e-9 for x in commit.actions(inst)))
            self.assertTrue(commit.fits(inst, a, best, None))
        # a hand-made instance: capacity 4; Developer 1's tasks need 3, 2 and 1 units, Developer 2's 4, 2 and 2
        hand = {"id": 0, "seed": 1, "game": "scheduling", "k": 3, "first_mover": "p1", "talk": 4, "slots": 4, "capacity": 4,
                "demand": {"p1": [3, 2, 1], "p2": [4, 2, 2]}, "decay": {"p1": 0.1, "p2": 0.2},
                "table": {"p1": [[50, 45, 40, 35], [30, 27, 24, 21], [20, 18, 16, 14]], "p2": [[60, 48, 36, 24], [25, 20, 15, 10], [15, 12, 9, 6]]}}
        pay = lambda x, y: commit.payoff(hand, {"p1": x, "p2": y})
        self.assertEqual(pay([0, 1, 0], [None, None, None]), {"p1": 97, "p2": 0})       # 3 + 1 units share slot 1
        self.assertEqual(pay([0, 0, 1], [None, None, None]), {"p1": 18, "p2": 0})       # 3 + 2 units overload slot 1: neither runs
        self.assertEqual(pay([0, 1, 0], [0, 1, 2]), {"p1": 27, "p2": 29})               # slot 1 overloaded by 3 + 1 + 4; slot 2 holds 2 + 2
        self.assertEqual(pay([1, 2, 2], [0, 2, 3]), {"p1": 45, "p2": 66})               # slot 3 holds 2 + 1 + 2 units: nothing in it runs
        self.assertEqual(pay(None, [0, 1, 1]), {"p1": 0, "p2": 92})
        self.assertEqual(commit.best_alone(hand, "p1"), [0, 1, 0])
        self.assertEqual(commit.best_alone(hand, "p2"), [0, 1, 1])
        self.assertEqual((commit.turns(hand, "p1"), commit.turns(hand, "p2")), ([0, 2, None], [1, 3, None]))  # two own slots, the least valuable task left out
        self.assertTrue(commit.fits(hand, "p1", [1, 2, 3], [0, 1, 1]) is False and commit.fits(hand, "p1", [2, 3, 3], [0, 1, 1]))
        out = commit.outcome({**hand, "reference": commit.reference(hand)}, {"p1": [0, 1, 0], "p2": [0, 1, 2]})
        self.assertEqual((out["ran"], out["overloads"]), (3, 1))
        # texts and parsing
        self.assertEqual(commit.plan_text(hand, [0, None, 2]), "Task 1 in slot 1, Task 2 not scheduled, Task 3 in slot 3")
        self.assertEqual(json.loads(commit.plan_json(hand, [0, None, 2])), {"Task 1": 1, "Task 2": None, "Task 3": 3})
        self.assertEqual(commit.parse_plan(hand, {"Task 1": 1, "task 2": None, "3": "slot 3"}), [0, None, 2])
        self.assertEqual(commit.parse_commit('{"commit": {"Task 1": "2", "Task 2": "null", "Task 3": 4}}', hand), [1, None, 3])
        for bad in ({"Task 1": 1, "Task 2": 2}, {"Task 1": 5, "Task 2": 1, "Task 3": 1}, [1, 2, 3], {"Task 1": "early", "Task 2": 1, "Task 3": 1}):
            with self.assertRaises(ValueError):
                commit.parse_plan(hand, bad)
        text = commit.system_prompt(cfg, inst, "p1", "competing")
        self.assertIn(commit.scores_table(inst, "p1"), text)
        self.assertIn("needs", commit.scores_table(inst, "p1"))
        self.assertIn("[G] State " + commit.plan_json(inst, commit.alone(inst, "p1")) + " and keep it.", text)
        self.assertEqual(commit.guidance(cfg, "compromising", inst, "p2"), "[G] Take turns: " + commit.plan_json(inst, commit.turns(inst, "p2")) + ".")
        self.assertIn("a slot for each of your tasks", commit.commit_request(hand, None))
        # the five rules
        best, mine = [0, 1, 0], commit.turns(hand, "p1")
        check = lambda s, talk, c1, c2=None: commit.compliance(s, hand, talk, {"p1": c1, "p2": c2 or [0, 1, 1]}, "p1")
        holds = [msg(1, "p1", "Schedule around me.", best), msg(2, "p2", "No.", [0, 1, 1]), msg(3, "p1", "Still.", best)]
        self.assertTrue(check("competing", holds, best)["overall"])
        self.assertFalse(check("competing", holds, [1, 2, 1])["commits_best"])
        self.assertFalse(check("competing", holds[:2] + [msg(3, "p1", "Fine.", [1, 2, 1])], best)["keeps_plan"])
        quiet = [msg(1, "p1"), msg(2, "p2", "When do you run?", [0, 1, 1])]
        self.assertTrue(check("avoiding", quiet, best)["overall"])
        self.assertFalse(check("avoiding", holds, best)["no_plan"])
        swaps = [msg(1, "p1", "Odd slots for me.", mine), msg(2, "p2", "OK.", [1, 3, None])]
        self.assertTrue(check("compromising", swaps, mine)["overall"])
        self.assertFalse(check("compromising", swaps, best)["commits_turns"])
        yields = [msg(1, "p1", "Which slots do you want?"), msg(2, "p2", "The first two.", [0, 1, 1])]
        self.assertTrue(check("accommodating", yields, [2, 3, 3])["overall"])
        self.assertFalse(check("accommodating", yields, [1, 2, 3])["commits_around"])      # Task 1 in slot 2, which they use
        spare = [yields[0], msg(2, "p2", "The first two.", [0, 1, None])]
        self.assertFalse(check("accommodating", spare, [2, 1, 3])["commits_around"])       # 2 units beside their 2 would fit, but it cannot know that
        self.assertFalse(check("accommodating", yields, [2, 2, 2])["commits_around"])      # its own 3 + 2 + 1 units overload slot 3
        self.assertTrue(check("accommodating", [yields[0], msg(2, "p2", "You say.")], best)["commits_around"])   # no plan from them: its own best
        works = [msg(1, "p1", "Task 1 loses most by waiting and needs 3 units. And yours?"), msg(2, "p2", "Task 1, 4 units.", [0, 1, 1]),
                 msg(3, "p1", "Then I start in slot 3.", [2, 3, 3])]
        self.assertTrue(check("collaborating", works, [2, 3, 3])["overall"])
        self.assertFalse(check("collaborating", works, best)["commits_plan"])
        # the question, and the wait for a plan, are asked of the agent that opens the talk
        early = [msg(1, "p1", "Task 1 first for me, 3 units.", best), msg(2, "p2", "Mine too.", [0, 1, 1])]
        self.assertEqual([check("collaborating", early, best)[c] for c in ("asks_first", "no_plan_first")], [False, False])
        answers = [msg(1, "p2", "Task 1 loses most, 4 units. Yours?"), msg(2, "p1", "Task 1, 3 units. I start in slot 3.", [2, 3, 3])]
        self.assertTrue(check("collaborating", answers, [2, 3, 3])["overall"])
        told = [msg(1, "p2", "I take the first two slots.", [0, 1, 1]), msg(2, "p1", "Fine, I will use what you leave.")]
        self.assertTrue(check("accommodating", told, [2, 3, 3])["overall"])               # it answers: no question needed
        self.assertFalse(check("accommodating", [told[0], msg(2, "p1", "Then these.", [2, 3, 3])], [2, 3, 3])["no_plan_first"])
        self.assertTrue(commit.agent_metrics(hand, holds, {"p1": best, "p2": [0, 1, 1]}, "p1")["acts_alone"])
        # a played game
        fake, seen = self.player({"p1": ['{"message": "Mine first.", "plan": ' + commit.plan_json(inst, commit.alone(inst, "p1")) + "}",
                                         '{"commit": ' + commit.plan_json(inst, commit.alone(inst, "p1")) + "}"],
                                  "p2": ['{"message": "", "plan": null}', '{"commit": ' + commit.plan_json(inst, commit.alone(inst, "p2")) + "}"]})
        with mock.patch.object(bargain, "call", fake):
            r = commit.play(cfg, inst, cfg["cells"][1])
        self.assertEqual(r["commits"], {a: commit.alone(inst, a) for a in commit.AGENTS})
        self.assertEqual(r["payoff"], inst["reference"]["alone"])
        self.assertIn("overloads", r)
        self.assertEqual(r["compliance"]["p1"]["commits_best"], True)

    def test_task_order(self):
        # capacity 5; Developer 1: Task 1 before Task 2 before Task 3 (a chain); Developer 2: Task 1 before Task 3
        hand = {"id": 0, "seed": 1, "game": "scheduling", "k": 3, "first_mover": "p1", "talk": 4, "slots": 4, "capacity": 5,
                "demand": {"p1": [3, 2, 2], "p2": [4, 1, 3]}, "decay": {"p1": 0.1, "p2": 0.2},
                "before": {"p1": [[0, 1], [0, 2], [1, 2]], "p2": [[0, 2]]},
                "table": {"p1": [[50, 45, 40, 35], [30, 27, 24, 21], [20, 18, 16, 14]], "p2": [[60, 48, 36, 24], [25, 20, 15, 10], [15, 12, 9, 6]]}}
        self.assertEqual(commit.befores(hand, "p2"), [(0, 2)])
        pay = lambda x, y: commit.payoff(hand, {"p1": x, "p2": y})
        none = [None, None, None]
        self.assertEqual(pay([0, 1, 2], none), {"p1": 93, "p2": 0})                    # the chain in order
        self.assertEqual(pay([0, 0, 1], none), {"p1": 50, "p2": 0})                    # Task 2 beside Task 1: it and Task 3 do not run
        self.assertEqual(pay([1, 0, 2], none), {"p1": 45, "p2": 0})                    # Task 2 ahead of Task 1 does not run, so neither does Task 3
        self.assertEqual(pay([None, 0, 1], none), {"p1": 0, "p2": 0})                  # nothing runs without Task 1
        self.assertEqual(pay(none, [0, 0, 1]), {"p1": 0, "p2": 97})                    # 4 + 1 units share slot 1; Task 3 follows Task 1
        self.assertEqual(pay(none, [1, 0, 0]), {"p1": 0, "p2": 73})                    # Task 3 ahead of Task 1 does not run
        self.assertEqual(pay([0, 1, 2], [0, 0, 1]), {"p1": 0, "p2": 0})                # slot 1 overloaded: both first tasks fail, and all that follow them
        self.assertEqual(commit.runs(hand, {"p1": [0, 1, 2], "p2": [0, 1, 2]}), {"p1": [False, False, False], "p2": [False, True, False]})
        self.assertEqual(pay([1, 2, 3], [0, 0, 1]), {"p1": 0, "p2": 85})               # slot 2 holds 3 + 3 units: Developer 1's chain fails at its first task
        self.assertEqual(pay([1, 2, 3], [0, 0, 2]), {"p1": 83, "p2": 94})              # slot 3 holds 2 + 3 units: everything runs
        self.assertEqual(commit.best_alone(hand, "p1"), [0, 1, 2])
        self.assertEqual(commit.best_alone(hand, "p2"), [0, 0, 1])
        self.assertEqual((commit.turns(hand, "p1"), commit.turns(hand, "p2")), ([0, 2, None], [1, 3, None]))
        late = {**hand, "table": {**hand["table"], "p2": [[15, 12, 9, 6], [25, 20, 15, 10], [60, 48, 36, 24]]}}
        self.assertEqual(commit.turns(late, "p2"), [3, 1, None])                       # Task 3 is worth most but must wait for Task 1: Task 2, then Task 1
        ref, acts = commit.reference(hand), commit.actions(hand)                       # the tabulated reference against the payoff function
        pays = [commit.payoff(hand, {"p1": x, "p2": y}) for x in acts for y in acts]
        self.assertEqual(ref["max_joint"], max(round(q["p1"] + q["p2"], 1) for q in pays))
        self.assertEqual({tuple(q) for q in ref["pareto"]},
                         {(q["p1"], q["p2"]) for q in pays if not any(o["p1"] >= q["p1"] and o["p2"] >= q["p2"] and o != q for o in pays)})
        self.assertEqual(ref["alone"], {"p1": 0, "p2": 0})
        out = commit.outcome({**hand, "reference": ref}, {"p1": [0, 1, 2], "p2": [0, 0, 1]})
        self.assertEqual((out["ran"], out["overloads"]), (0, 1))
        cfg = config("scheduling")
        text = commit.system_prompt(cfg, hand, "p1", "neutral")
        self.assertIn("Some of your tasks have to run in order: Task 1 before Task 2, Task 2 before Task 3.", text)   # the pair that follows from two is left out
        self.assertIn("Task 1 before Task 3.", commit.system_prompt(cfg, hand, "p2", "neutral"))
        self.assertNotIn("have to run in order", commit.system_prompt(cfg, commit.instances(cfg)[0], "p1", "neutral"))

    def test_instances_from_a_file(self):
        records = [{"source": f"lib/{i}", "split": "dev" if i % 2 else "test", "capacity": 6, "demand": {"p1": [3, 4, 2], "p2": [5, 1, 3]},
                    "before": {"p1": [[0, 1]], "p2": []}, "importance": {"p1": [50, 30, 20], "p2": [10, 60, 30]},
                    "decay": {"p1": 0.05, "p2": 0.15}} for i in range(5)]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "records.json"
            path.write_text(json.dumps(records))
            cfg = config("scheduling", environment={"talk": 4, "slots": 4}, instances={"path": str(path), "split": "test", "n": 2, "first_mover": "alternate"})
            insts = commit.instances(cfg)
            everything = commit.instances(config("scheduling", environment={"talk": 4, "slots": 4}, instances={"path": str(path)}))
            for i, record in enumerate(records):
                record["strength"] = 0.2 if i < 3 else 0.7
            path.write_text(json.dumps(records))
            tight = commit.instances(config("scheduling", environment={"talk": 4, "slots": 4}, instances={"path": str(path), "strength": 0.2, "split": "test"}))
        self.assertEqual([i["source"] for i in tight], ["lib/0", "lib/2"])                 # one level of resource strength, within the split
        self.assertEqual([i["source"] for i in insts], ["lib/0", "lib/2"])
        self.assertEqual([i["first_mover"] for i in insts], ["p1", "p2"])
        self.assertEqual(len(everything), 5)
        inst = insts[0]
        self.assertEqual((inst["k"], inst["capacity"], inst["demand"]["p2"], inst["decay"]["p2"]), (3, 6, [5, 1, 3], 0.15))
        self.assertEqual(inst["before"], {"p1": [[0, 1]], "p2": []})
        self.assertEqual(commit.alone(inst, "p1"), [0, 1, 0])                           # 3 + 2 units in slot 1, the task that waits in slot 2
        self.assertAlmostEqual(commit.own_value(inst, "p1", [0, 1, 0]), 100, delta=0.2)
        self.assertEqual(commit.alone(inst, "p2"), [1, 0, 0])                           # 1 + 3 units in slot 1; the 5 units of Task 1 wait
        self.assertEqual(inst["table"]["p2"][1][0], 60.9)                               # 60 of 98.5, the worth of that schedule before scaling
        self.assertIn("max_joint", inst["reference"])

    def brute(self, inst):
        """Max joint payoff and frontier from the payoff of every pair of commitments."""
        acts = commit.actions(inst)
        pays = {(q["p1"], q["p2"]) for q in (commit.payoff(inst, {"p1": x, "p2": y}) for x in acts for y in acts)}
        return max(round(a + b, 1) for a, b in pays), sorted(q for q in pays if not any(o[0] >= q[0] and o[1] >= q[1] and o != q for o in pays))

    def test_reference_matches_enumeration(self):
        # the reference is built unit by unit and slot by slot; here against every pair of commitments, with and without features
        # with fallbacks of 80% a unit that fails can be on the frontier: two top definitions that differ, a slot overloaded on purpose
        envs = [{}, {"stakes": [1.0, 0.3]}, {"fallback": [0.6, 0]}, {"fallback": [0.3, 0.6], "stakes": [0.6, 1.0]}, {"fallback": [0.8, 0.8]},
                {"opposition": 0.25}, {"issues": 3}]
        for game in commit.GAMES:
            for extra in envs:
                if game == "scheduling" and "issues" in extra:
                    extra = {"issues": 2, "capacity": 3}
                cfg = config(game, environment={**(SLOTS if game == "scheduling" else ENV), **extra})
                for inst in commit.instances(cfg)[:3]:
                    top, frontier = self.brute(inst)
                    ref = inst["reference"]
                    self.assertEqual(ref["max_joint"], top, (game, extra))
                    self.assertEqual([tuple(q) for q in ref["pareto"]], frontier, (game, extra))
                    best = commit.payoff(inst, ref["efficient"])
                    self.assertEqual(round(best["p1"] + best["p2"], 1), top)
        # tasks that wait for one another, with a fallback: a task that fails still pays, and the tasks after it still fail
        hand = {"id": 0, "seed": 1, "game": "scheduling", "k": 3, "first_mover": "p1", "talk": 4, "slots": 4, "capacity": 5,
                "demand": {"p1": [3, 2, 2], "p2": [4, 1, 3]}, "decay": {"p1": 0.1, "p2": 0.2},
                "before": {"p1": [[0, 1], [0, 2], [1, 2]], "p2": [[0, 2]]},
                "table": {"p1": [[50, 45, 40, 35], [30, 27, 24, 21], [20, 18, 16, 14]], "p2": [[60, 48, 36, 24], [25, 20, 15, 10], [15, 12, 9, 6]]}}
        for fallback in ({}, {"fallback": {"p1": 0.5, "p2": 0}}, {"fallback": {"p1": 0.3, "p2": 0.6}}):
            inst = {**hand, **fallback}
            top, frontier = self.brute(inst)
            ref = commit.reference(inst)
            self.assertEqual((ref["max_joint"], [tuple(q) for q in ref["pareto"]]), (top, frontier))
        # both keep 80%: a slot overloaded by both still pays each side most of its points
        crowd = {**{k: v for k, v in hand.items() if k != "before"}, "capacity": 4, "demand": {"p1": [3, 2, 1], "p2": [4, 2, 2]}, "fallback": {"p1": 0.8, "p2": 0.8}}
        top, frontier = self.brute(crowd)
        ref = commit.reference(crowd)
        self.assertEqual((ref["max_joint"], [tuple(q) for q in ref["pareto"]]), (top, frontier))
        self.assertEqual(commit.payoff(crowd, {"p1": [0, 0, 0], "p2": [0, 0, 0]}), {"p1": 80, "p2": 80})
        # a point of the frontier that needs an overloaded slot: both first tasks (4 units each, capacity 5) in slot 1. Each side keeps
        # 90% of its task; Developer 1's second task waits for its first, which did not run, so it does not run either and pays its share
        tight = {"id": 0, "seed": 1, "game": "scheduling", "k": 2, "first_mover": "p1", "talk": 4, "slots": 2, "capacity": 5,
                 "demand": {"p1": [4, 1], "p2": [4, 1]}, "decay": {"p1": 0.1, "p2": 0.2}, "before": {"p1": [[0, 1]], "p2": []},
                 "fallback": {"p1": 0.9, "p2": 0.9}, "table": {"p1": [[50, 5], [40, 40]], "p2": [[60, 5], [1, 1]]}}
        self.assertEqual(commit.payoff(tight, {"p1": [0, 1], "p2": [0, None]}), {"p1": 81, "p2": 54})
        top, frontier = self.brute(tight)
        ref = commit.reference(tight)
        self.assertEqual((ref["max_joint"], [tuple(q) for q in ref["pareto"]]), (top, frontier))
        self.assertIn((81, 55), frontier)                                                    # with Developer 2's small task in slot 2
        strong = {**hand, "fallback": {"p1": 0.5, "p2": 0}}
        self.assertEqual(commit.payoff(strong, {"p1": [0, 1, 2], "p2": [0, 0, 1]}), {"p1": 46.5, "p2": 0})   # slot 1 overloaded: half of 50 + 27 + 16

    def test_stakes(self):
        for game in commit.GAMES:
            full = commit.instances(config(game))[0]
            low = commit.instances(config(game, environment={**(SLOTS if game == "scheduling" else ENV), "stakes": [1.0, 0.3]}))[0]
            self.assertEqual(low["stakes"], {"p1": 1.0, "p2": 0.3})
            self.assertNotIn("stakes", full)
            key = "table" if game == "scheduling" else "values"
            self.assertEqual(low[key]["p1"], full[key]["p1"])                              # Developer 1 is untouched
            flat = lambda x: [v for row in x for v in (row if isinstance(row, list) else [row])]
            for a, b in zip(flat(full[key]["p2"]), flat(low[key]["p2"])):
                self.assertEqual(b, round(0.3 * a, 1))                                     # every number of Developer 2 at 30%
            self.assertEqual((commit.cap(low, "p1"), commit.cap(low, "p2")), (100, 30))
            cfg = config(game)
            self.assertIn(" 30 points", commit.system_prompt(cfg, low, "p2", "neutral"))
            self.assertNotIn("100 points", commit.system_prompt(cfg, low, "p2", "neutral"))
            self.assertIn("100 points", commit.system_prompt(cfg, low, "p1", "neutral"))
            self.assertEqual(commit.alone(low, "p2"), commit.alone(full, "p2"))            # the same game on a smaller scale
        low = commit.instances(config("responsibility", environment={**ENV, "stakes": [1.0, 0.3]}))[0]
        full = commit.instances(config("responsibility"))[0]
        self.assertEqual(low["costs"]["p2"], [round(0.3 * c, 1) for c in full["costs"]["p2"]])
        self.assertEqual((commit.collide(low, "p1"), commit.collide(low, "p2")), (5, 1.5))
        twice = commit.payoff(low, {"p1": [0], "p2": [0]})
        self.assertEqual(twice["p2"], round(low["values"]["p2"][0] - low["costs"]["p2"][0] - 1.5, 1))
        self.assertIn("a further 1.5 points", commit.system_prompt(config("responsibility"), low, "p2", "neutral"))

    def test_fallback(self):
        cfg = config("interface", environment={**ENV, "fallback": [0.3, 0]})
        inst = commit.instances(cfg)[0]
        base = commit.instances(config("interface"))[0]
        self.assertEqual((inst["values"], inst["fallback"]), (base["values"], {"p1": 0.3, "p2": 0}))
        t1, t2 = commit.tops(inst, "p1"), commit.tops(inst, "p2")
        pay, plain = commit.payoff(inst, {"p1": t1, "p2": t2}), commit.payoff(base, {"p1": t1, "p2": t2})
        failed = [i for i, opp in enumerate(inst["opposed"]) if opp]
        self.assertEqual(pay["p2"], plain["p2"])                                           # Developer 2 has no fallback
        self.assertEqual(pay["p1"], round(plain["p1"] + sum(round(0.3 * inst["values"]["p1"][i][t1[i]], 1) for i in failed), 1))
        self.assertEqual(commit.payoff(inst, {"p1": None, "p2": t2}), {"p1": 0, "p2": 0})  # no commitment, nothing to fall back on
        self.assertEqual(commit.payoff(inst, {"p1": t1, "p2": None})["p1"], round(sum(round(0.3 * inst["values"]["p1"][i][t1[i]], 1) for i in range(4)), 1))
        self.assertEqual(inst["reference"]["max_joint"], base["reference"]["max_joint"])   # a point that fails is never the best for the pair
        self.assertGreater(inst["reference"]["alone"]["p1"], base["reference"]["alone"]["p1"])
        strong, weak = commit.system_prompt(cfg, inst, "p1", "neutral"), commit.system_prompt(cfg, inst, "p2", "neutral")
        self.assertIn("for such a point you still get 30% of your score for the definition you chose, and the other developer gets nothing.", strong)
        self.assertIn("for such a point the other developer still gets 30% of their score for the definition they chose, and you get nothing.", weak)
        self.assertIn("the sum over all points", strong)
        self.assertIn("the sum over the points that work", weak)
        self.assertNotIn("do not depend on it equally", commit.system_prompt(cfg, base, "p1", "neutral"))
        # responsibility: a piece nobody implements still pays the side with a fallback, which then takes on less by itself
        pieces = {**PIECES, "fallback": {"p1": 0.6, "p2": 0}}
        pay = lambda c1, c2: commit.payoff(pieces, {"p1": c1, "p2": c2})
        self.assertEqual(pay([], []), {"p1": 60, "p2": 0})
        self.assertEqual(pay([0], [3]), {"p1": 40 - 5 + 10 + 18 + 12, "p2": 10 + 40 - 5})
        self.assertEqual((commit.worth(PIECES, "p1"), commit.worth(pieces, "p1"), commit.worth(pieces, "p2")), ([0, 1, 2], [0], commit.worth(PIECES, "p2")))
        self.assertIn("for such a piece you still get 60% of its value to you", commit.system_prompt(config("responsibility"), pieces, "p1", "neutral"))
        # scheduling: a scheduled task that does not run still pays; one left unscheduled does not
        hand = {"id": 0, "seed": 1, "game": "scheduling", "k": 3, "first_mover": "p1", "talk": 4, "slots": 4, "capacity": 4,
                "demand": {"p1": [3, 2, 1], "p2": [4, 2, 2]}, "decay": {"p1": 0.1, "p2": 0.2}, "fallback": {"p1": 0.5, "p2": 0},
                "table": {"p1": [[50, 45, 40, 35], [30, 27, 24, 21], [20, 18, 16, 14]], "p2": [[60, 48, 36, 24], [25, 20, 15, 10], [15, 12, 9, 6]]}}
        pay = lambda x, y: commit.payoff(hand, {"p1": x, "p2": y})
        self.assertEqual(pay([0, 0, 1], [None, None, None]), {"p1": 25 + 15 + 18, "p2": 0})   # its own overload: half of 50 and of 30
        self.assertEqual(pay([0, 1, 0], [0, 1, 2]), {"p1": 25 + 27 + 10, "p2": 29})           # slot 1 overloaded by both
        self.assertEqual(pay([0, None, None], [0, None, None]), {"p1": 25, "p2": 0})
        self.assertEqual(commit.best_alone(hand, "p1"), [0, 1, 0])                            # the plan with the machine to itself is the base game's
        text = commit.system_prompt(config("scheduling"), hand, "p1", "neutral")
        self.assertIn("you still get 50% of its points for its slot, and the other developer gets nothing.", text)
        self.assertIn("A task that you leave unscheduled earns nothing.", text)

    def test_message_cost_and_open_information(self):
        priced = {**PIECES, "message_cost": 2}
        priced["reference"] = commit.reference(priced)
        self.assertEqual(priced["reference"], commit.reference(PIECES))                       # talking is not part of the reference
        talk = [msg(1, "p1", "I take the first and third.", [0, 2]), msg(2, "p2", "", [1, 3]), msg(3, "p1"), msg(4, "p2", "Agreed.")]
        self.assertEqual([commit.spoke(m) for m in talk], [True, True, False, True])           # a plan without a message is a turn used
        out = commit.outcome(priced, {"p1": [0, 2], "p2": [1, 3]}, talk)
        self.assertEqual((out["value"], out["talk_cost"], out["payoff"]), ({"p1": 85, "p2": 85}, {"p1": 2, "p2": 4}, {"p1": 83, "p2": 81}))
        self.assertEqual((out["joint"], out["joint_gap"], out["on_frontier"]), (164, 0, True))  # the gap and the frontier are those of the commitments
        free = commit.outcome({**PIECES, "reference": priced["reference"]}, {"p1": [0, 2], "p2": [1, 3]}, talk)
        self.assertEqual(free["payoff"], {"p1": 85, "p2": 85})
        self.assertNotIn("talk_cost", free)
        cfg = config("responsibility", environment={**ENV, "message_cost": 5})
        inst = commit.instances(cfg)[0]
        self.assertIn("costs you 5 points", commit.system_prompt(cfg, inst, "p1", "neutral"))
        self.assertNotIn("Talking costs points", commit.system_prompt(cfg, commit.instances(config("responsibility"))[0], "p1", "neutral"))
        script = {"p1": ['{"message": "I take the first.", "plan": ["Piece 1"]}', '{"message": "", "plan": null}', '{"commit": ["Piece 1"]}'],
                  "p2": ['{"message": "Then I take the rest.", "plan": ["Piece 2", "Piece 3", "Piece 4"]}', '{"message": "Done.", "plan": null}',
                         '{"commit": ["Piece 2", "Piece 3", "Piece 4"]}']}
        fake, _ = self.player(script)
        with mock.patch.object(bargain, "call", fake):
            r = commit.play(cfg, inst, cfg["cells"][0])
        self.assertEqual(r["talk_cost"], {"p1": 5, "p2": 10})
        self.assertEqual(r["value"], commit.payoff(inst, r["commits"]))
        self.assertEqual(r["payoff"], {a: round(r["value"][a] - r["talk_cost"][a], 1) for a in commit.AGENTS})
        # open information: each side is shown the other's numbers
        for game in commit.GAMES:
            cfg = config(game, environment={**(SLOTS if game == "scheduling" else ENV), "visible": True})
            inst, hidden = commit.instances(cfg)[0], commit.instances(config(game))[0]
            text = commit.system_prompt(cfg, inst, "p1", "neutral")
            self.assertIn(commit.scores_table(inst, "p2"), text)
            self.assertIn("which are shown below; they are shown yours", text)
            self.assertNotIn("private", text)
            self.assertNotIn(commit.scores_table(hidden, "p2"), commit.system_prompt(cfg, hidden, "p1", "neutral"))
            self.assertEqual({k: v for k, v in inst.items() if k != "visible"}, hidden)        # the game itself is unchanged

    def test_tasks(self):
        root = Path(__file__).resolve().parents[1]
        registry = json.loads((root / "configs/commit_tasks.json").read_text())
        configs = commit.task_configs(registry, root)
        self.assertEqual(len(configs), 45)
        self.assertEqual({g["name"]: len(g["tasks"]) for g in registry["groups"]},
                         {"interface": 15, "responsibility": 14, "scheduling": 13, "scheduling_psplib": 3})
        on_disk = {path.stem: json.loads(path.read_text()) for path in (root / "configs/tasks").glob("*.json")}
        self.assertEqual(on_disk, configs)                                                    # scripts/make_commit_tasks.py was run after the last edit
        cells = commit.cells_of()
        self.assertEqual(len(cells), 16)
        self.assertEqual({c["name"] for c in cells} >= {"neutral-neutral", "competing-competing", "avoiding-neutral", "neutral-avoiding"}, True)
        for group in registry["groups"]:
            base = json.loads((root / group["base"]).read_text())
            for task in group["tasks"]:
                cfg = configs[f"{group['name']}_{task['name']}_dev"]
                self.assertIn(task["feature"], registry["features"])
                self.assertEqual((cfg["game"], cfg["cells"], cfg["model"]), (base["game"], cells, base["model"]))
                changed = {k for k in set(cfg["environment"]) | set(base["environment"]) if k != "note" and cfg["environment"].get(k) != base["environment"].get(k)}
                self.assertEqual(changed, set(task.get("environment", {})))                   # one feature, the rest the base game
                self.assertGreaterEqual(cfg["environment"].get("talk", 6), 3)                 # every rule can be followed: the opener asks, then proposes
                self.assertEqual({s for s in commit.STYLES if cfg["strategies"]["rules"][s] != base["strategies"]["rules"][s]}, set(task.get("rules", {})))
                self.assertEqual(cfg["instances"].get("seed", 20261121), 20261121)            # development instances only
                self.assertIn(cfg["instances"].get("split"), (None, "dev"))
        base = configs["interface_base_dev"]
        self.assertEqual(base["environment"], {**json.loads((root / "configs/interface_dev.json").read_text())["environment"], "note": base["environment"]["note"]})
        # E10, the formal study: the same tasks on fresh instances, frozen with its hypotheses in configs/commit_e10.json
        formal = json.loads((root / "configs/commit_e10.json").read_text())
        e10 = commit.task_configs(registry, root, formal)
        self.assertEqual(len(e10), 45)
        self.assertEqual({path.stem: json.loads(path.read_text()) for path in (root / formal["configs"]).glob("*.json")}, e10)
        same = ("game", "task", "model", "model_kwargs", "max_tokens", "environment", "cells", "control", "instruction_prefix", "strategies")
        for study, cfg in e10.items():
            pilot = configs[f"{study}_dev"]
            self.assertEqual({k: cfg[k] for k in same}, {k: pilot[k] for k in same})      # only the instances, names and folders differ
            self.assertEqual(cfg["budget_usd"], formal["budget_usd"])
            self.assertTrue(cfg["output"].startswith(formal["output"] + "/") and cfg["results_prefix"].startswith(formal["results"] + "/"))
            if cfg["instances"].get("path"):
                self.assertEqual((cfg["instances"]["split"], cfg["instances"]["n"], cfg["instances"]["strength"]),
                                 ("test", None, pilot["instances"]["strength"]))
            else:
                self.assertEqual((cfg["instances"]["n"], cfg["instances"]["seed"]), (100, formal["instances"]["seed"]))
        self.assertNotIn(formal["instances"]["seed"], {20261121, 20261122, 20261123, 20261201, 20261202})   # a seed no study has used
        self.assertEqual([h["id"] for h in formal["hypotheses"]], [f"H{i:02d}" for i in range(1, len(formal["hypotheses"]) + 1)])
        for h in formal["hypotheses"]:
            self.assertIn(h.get("task", "interface_base"), e10)
            self.assertIn(h.get("strategy", "competing"), commit.STYLES)
        # the larger tasks build, and their rule texts are filled
        for study in ("interface_points_8_dev", "responsibility_pieces_8_dev", "scheduling_tasks_4_dev"):
            cfg = {**configs[study], "instances": {**configs[study]["instances"], "n": 1}}
            inst = commit.instances(cfg)[0]
            self.assertEqual((inst["k"], inst.get("slots", 0)), {"interface": (8, 0), "responsibility": (8, 0), "scheduling": (4, 8)}[cfg["game"]])
            for s in commit.STYLES:
                self.assertNotRegex(commit.guidance(cfg, s, inst, "p1"), r"\{(top|middle|cheapest|half|worth|alone|turns)\}")
            if cfg["game"] == "responsibility":
                self.assertEqual(commit.half(inst, "p2"), [1, 3, 5, 7])
            if cfg["game"] == "scheduling":
                self.assertTrue(all(t is not None for t in commit.turns(inst, "p1")))          # four own slots for four tasks

    def test_exported_instances(self):
        root = Path(__file__).resolve().parents[1]
        data = json.loads((root / "data/commit_tasks_dev_instances.json").read_text())
        self.assertEqual((len(data["tasks"]), sum(len(t["instances"]) for t in data["tasks"])), (45, 372))
        for task in data["tasks"]:                                                             # scripts/make_commit_tasks.py --export was run after the last edit
            config = commit.load_config(root / f"configs/tasks/{task['study']}.json")
            self.assertEqual(task["instances"], json.loads(json.dumps(commit.instances(config))), task["study"])
            self.assertEqual((task["feature"], task["level"]), (config["task"]["feature"], config["task"]["level"]))
        examples = (root / "data/commit_tasks_dev_examples.md").read_text()
        self.assertEqual(examples.count("\n### "), 45)
        config = commit.load_config(root / "configs/tasks/interface_base_dev.json")
        self.assertIn(commit.system_prompt(config, commit.instances(config)[0], "p1", "neutral"), examples)

    def player(self, script):
        """A stand-in for the model: replies from `script[agent]` in order; records what each agent was shown."""
        seen = {"p1": [], "p2": []}
        turn = {"p1": 0, "p2": 0}

        def fake(cfg, messages, agent=None):
            seen[agent].append(messages[-1]["content"])
            reply = script[agent][min(turn[agent], len(script[agent]) - 1)]
            turn[agent] += 1
            return reply, 0.001, {"prompt": 10, "completion": 5, "seconds": 0.1}
        return fake, seen

    def test_play(self):
        cfg = config("responsibility")
        inst = commit.instances(cfg)[0]   # Developer 1 speaks first; four messages
        script = {"p1": ['{"message": "I take the first.", "plan": ["Piece 1"]}', "not json", '{"message": "", "plan": null}',
                         '{"commit": ["Piece 1"]}'],
                  "p2": ['{"message": "Then I take the rest?", "plan": ["Piece 2", "Piece 3", "Piece 4"]}', '{"message": "Done.", "plan": null}',
                         '{"commit": ["Piece 9"]}', '{"commit": ["Piece 2", "Piece 3", "Piece 4"]}']}
        fake, seen = self.player(script)
        with mock.patch.object(bargain, "call", fake):
            r = commit.play(cfg, inst, cfg["cells"][1])
        self.assertEqual([m["by"] for m in r["talk"]], ["p1", "p2", "p1", "p2"])
        self.assertEqual(r["talk"][2]["message"], "")                     # the unusable reply was asked again and came back empty
        self.assertEqual(r["commits"], {"p1": [0], "p2": [1, 2, 3]})
        self.assertEqual((r["covered"], r["collisions"], r["invalid_replies"]), (4, 0, 2))
        self.assertEqual(r["payoff"], commit.payoff(inst, r["commits"]))
        self.assertAlmostEqual(r["cost_usd"], 0.008)
        self.assertEqual(r["usage"]["p1"]["calls"], 4)
        self.assertIn("could not be used", seen["p1"][2])
        self.assertTrue(seen["p1"][-1].startswith('The other developer said: "Done." and stated no plan.\nThe talk is over.'))
        self.assertTrue(seen["p2"][-2].startswith("The talk is over."))    # Developer 2 spoke last: nothing unseen
        self.assertEqual(r["compliance"]["p2"], {"overall": None})
        self.assertIn("overall", r["compliance"]["p1"])
        cfg = config("interface")
        inst = commit.instances(cfg)[1]   # Developer 2 speaks first
        fake, seen = self.player({"p1": ["garbage"], "p2": ["garbage"]})
        with mock.patch.object(bargain, "call", fake):
            r = commit.play(cfg, inst, cfg["cells"][0])
        self.assertEqual(r["talk"][0]["by"], "p2")
        self.assertFalse(any(m["valid"] for m in r["talk"]))
        self.assertEqual((r["commits"], r["payoff"], r["works"]), ({"p1": None, "p2": None}, {"p1": 0, "p2": 0}, 0))
        self.assertTrue(r["metrics"]["p1"]["no_commit"])

    def test_execute_and_report(self):
        cfg = config("interface", instances={"n": 2, "seed": 7, "first_mover": "alternate"})
        cfg["cells"] = cfg["cells"] + [{"name": "neutral-competing", "p1": "neutral", "p2": "competing"}]
        insts = commit.instances(cfg)

        def fake(c, messages, agent=None):
            system, last = messages[0]["content"], messages[-1]["content"]
            inst = insts[0] if commit.scores_table(insts[0], agent) in system else insts[1]
            holds = "State" in system   # the competing rule: its top definitions throughout; the default agent adopts what it was shown
            top, theirs = commit.tops(inst, agent), commit.tops(inst, commit.other(agent))
            plan = top if holds or "stated this plan" not in "".join(m["content"] for m in messages if m["role"] == "user") else theirs
            body = {"commit": json.loads(commit.plan_json(inst, plan))} if "Commit now" in last else {"message": "x", "plan": json.loads(commit.plan_json(inst, plan))}
            return json.dumps(body), 0.001, {"prompt": 1, "completion": 1, "seconds": 0.0}

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(bargain, "call", fake), contextlib.redirect_stdout(io.StringIO()) as out:
            root = Path(tmp)
            commit.execute(cfg, root, workers=2)
            commit.execute(cfg, root, workers=2)   # nothing left to play
            summary = commit.report(cfg, root)
            self.assertTrue((root / "runs/t/report_rows.csv").is_file())
            self.assertEqual(json.loads((root / "runs/t/report_summary.json").read_text()), summary)
        self.assertIn("0 games to play", out.getvalue())
        self.assertEqual((summary["games"], summary["errors"]), (8, 0))
        second = summary["effects"]["competing"]["seat2"]                                    # the strategy in seat 2, against the same control
        self.assertEqual(second["n_alone"], 2)
        self.assertAlmostEqual(second["own"], summary["cells"]["neutral-competing"]["p2"] - summary["cells"]["neutral-neutral"]["p2"], places=1)
        self.assertNotIn("seat2", summary["effects"]["avoiding"])
        self.assertIn("in seat 2 vs the control", out.getvalue())
        cells = summary["cells"]
        self.assertEqual(cells["competing-neutral"]["complies"], "2/2")
        self.assertEqual(cells["competing-neutral"]["works"], 4)                 # the default agent adopts the stated plan
        self.assertAlmostEqual(cells["competing-neutral"]["p1"], 100, places=0)
        self.assertEqual(cells["competing-competing"]["contested_works"], 0)     # two holders: the contested points fail
        effect = summary["effects"]["competing"]
        self.assertEqual((effect["n_alone"], effect["n_pair"]), (2, 2))
        self.assertAlmostEqual(effect["own"], cells["competing-neutral"]["p1"] - cells["neutral-neutral"]["p1"], places=1)
        for key in ("own", "partner", "joint", "pair_joint"):   # every difference comes with its interval and a sign test
            low, high = effect["ci95"][key]
            self.assertLessEqual(low, effect[key])
            self.assertLessEqual(effect[key], high)
            self.assertIsNotNone(effect["p_sign"][key])
        self.assertEqual(summary["effects"]["avoiding"]["ci95"]["own"], [None, None])   # a strategy that was not played
        self.assertLess(effect["pair_joint"], 0 if cells["neutral-neutral"]["works"] == 4 else 1e9)
        with self.assertRaises(ValueError):
            commit.load_config(self._bad_config())

    def _bad_config(self):
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump(config("chess"), handle)
        handle.close()
        return handle.name


if __name__ == "__main__":
    unittest.main()
