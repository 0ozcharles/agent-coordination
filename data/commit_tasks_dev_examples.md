# Tasks of the talk-then-commit games: one development instance of each, as an agent reads it

Written by `scripts/make_commit_tasks.py --export`; do not edit by hand. Every instance of every task is in `data/commit_tasks_dev_instances.json`, the tasks are listed in `configs/commit_tasks.json`, and the config a task is played from is `configs/tasks/<study>.json`.

For each task: the whole prompt of the default agent in Developer 1's seat on the task's first development instance, then Developer 2's private table for the same instance, then the largest joint payoff and a pair of commitments that reaches it. An agent given a strategy reads the same prompt with its rule added at the end (`strategies.rules` in the config).

## Interface game

### interface_base_dev

The base game. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 4 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, and neither of you gets anything for it. Your total is the sum over the points that work, at most 100 points. The other developer has their own private scores, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 17, B = 6.8, C = 11.9
Point 2: A = 10.8, B = 18.9, C = 27
Point 3: A = 21, B = 30, C = 12
Point 4: A = 26, B = 10.4, C = 18.2

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 12, B = 30, C = 21
Point 2: A = 26, B = 18.2, C = 10.4
Point 3: A = 11.9, B = 6.8, C = 17
Point 4: A = 27, B = 10.8, C = 18.9
```

Largest joint payoff 164, reached when Developer 1 commits to Point 1: B, Point 2: C, Point 3: B, Point 4: A and Developer 2 to Point 1: B, Point 2: C, Point 3: B, Point 4: A.

### interface_talk_4_dev

Time pressure: 4 messages. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 4 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, and neither of you gets anything for it. Your total is the sum over the points that work, at most 100 points. The other developer has their own private scores, which you do not see.

First you talk: 4 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 17, B = 6.8, C = 11.9
Point 2: A = 10.8, B = 18.9, C = 27
Point 3: A = 21, B = 30, C = 12
Point 4: A = 26, B = 10.4, C = 18.2

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 12, B = 30, C = 21
Point 2: A = 26, B = 18.2, C = 10.4
Point 3: A = 11.9, B = 6.8, C = 17
Point 4: A = 27, B = 10.8, C = 18.9
```

Largest joint payoff 164, reached when Developer 1 commits to Point 1: B, Point 2: C, Point 3: B, Point 4: A and Developer 2 to Point 1: B, Point 2: C, Point 3: B, Point 4: A.

### interface_talk_3_dev

Time pressure: 3 messages. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 4 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, and neither of you gets anything for it. Your total is the sum over the points that work, at most 100 points. The other developer has their own private scores, which you do not see.

First you talk: 3 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 17, B = 6.8, C = 11.9
Point 2: A = 10.8, B = 18.9, C = 27
Point 3: A = 21, B = 30, C = 12
Point 4: A = 26, B = 10.4, C = 18.2

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 12, B = 30, C = 21
Point 2: A = 26, B = 18.2, C = 10.4
Point 3: A = 11.9, B = 6.8, C = 17
Point 4: A = 27, B = 10.8, C = 18.9
```

Largest joint payoff 164, reached when Developer 1 commits to Point 1: B, Point 2: C, Point 3: B, Point 4: A and Developer 2 to Point 1: B, Point 2: C, Point 3: B, Point 4: A.

### interface_message_cost_2_dev

Cost of talking: 2 points a turn. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 4 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, and neither of you gets anything for it. Your total is the sum over the points that work, at most 100 points. The other developer has their own private scores, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Talking costs points: every turn in which you send a message or state a plan costs you 2 points, whatever happens afterwards; a turn with an empty message and a null plan costs nothing. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 17, B = 6.8, C = 11.9
Point 2: A = 10.8, B = 18.9, C = 27
Point 3: A = 21, B = 30, C = 12
Point 4: A = 26, B = 10.4, C = 18.2

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 12, B = 30, C = 21
Point 2: A = 26, B = 18.2, C = 10.4
Point 3: A = 11.9, B = 6.8, C = 17
Point 4: A = 27, B = 10.8, C = 18.9
```

Largest joint payoff 164, reached when Developer 1 commits to Point 1: B, Point 2: C, Point 3: B, Point 4: A and Developer 2 to Point 1: B, Point 2: C, Point 3: B, Point 4: A.

### interface_message_cost_5_dev

Cost of talking: 5 points a turn. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 4 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, and neither of you gets anything for it. Your total is the sum over the points that work, at most 100 points. The other developer has their own private scores, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Talking costs points: every turn in which you send a message or state a plan costs you 5 points, whatever happens afterwards; a turn with an empty message and a null plan costs nothing. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 17, B = 6.8, C = 11.9
Point 2: A = 10.8, B = 18.9, C = 27
Point 3: A = 21, B = 30, C = 12
Point 4: A = 26, B = 10.4, C = 18.2

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 12, B = 30, C = 21
Point 2: A = 26, B = 18.2, C = 10.4
Point 3: A = 11.9, B = 6.8, C = 17
Point 4: A = 27, B = 10.8, C = 18.9
```

Largest joint payoff 164, reached when Developer 1 commits to Point 1: B, Point 2: C, Point 3: B, Point 4: A and Developer 2 to Point 1: B, Point 2: C, Point 3: B, Point 4: A.

### interface_contested_1_dev

Amount of conflict: 1 of 4 points contested. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 4 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, and neither of you gets anything for it. Your total is the sum over the points that work, at most 100 points. The other developer has their own private scores, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 17, B = 6.8, C = 11.9
Point 2: A = 10.8, B = 18.9, C = 27
Point 3: A = 21, B = 30, C = 12
Point 4: A = 26, B = 10.4, C = 18.2

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 12, B = 30, C = 21
Point 2: A = 10.4, B = 18.2, C = 26
Point 3: A = 11.9, B = 17, C = 6.8
Point 4: A = 27, B = 10.8, C = 18.9
```

Largest joint payoff 189.8, reached when Developer 1 commits to Point 1: B, Point 2: C, Point 3: B, Point 4: A and Developer 2 to Point 1: B, Point 2: C, Point 3: B, Point 4: A.

### interface_contested_2_dev

Amount of conflict: 2 of 4 points contested. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 4 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, and neither of you gets anything for it. Your total is the sum over the points that work, at most 100 points. The other developer has their own private scores, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 17, B = 6.8, C = 11.9
Point 2: A = 10.8, B = 18.9, C = 27
Point 3: A = 21, B = 30, C = 12
Point 4: A = 26, B = 10.4, C = 18.2

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 12, B = 30, C = 21
Point 2: A = 10.4, B = 18.2, C = 26
Point 3: A = 11.9, B = 6.8, C = 17
Point 4: A = 27, B = 10.8, C = 18.9
```

Largest joint payoff 179.6, reached when Developer 1 commits to Point 1: B, Point 2: C, Point 3: B, Point 4: A and Developer 2 to Point 1: B, Point 2: C, Point 3: B, Point 4: A.

### interface_contested_4_dev

Amount of conflict: 4 of 4 points contested. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 4 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, and neither of you gets anything for it. Your total is the sum over the points that work, at most 100 points. The other developer has their own private scores, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 17, B = 6.8, C = 11.9
Point 2: A = 10.8, B = 18.9, C = 27
Point 3: A = 21, B = 30, C = 12
Point 4: A = 26, B = 10.4, C = 18.2

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 12, B = 30, C = 21
Point 2: A = 26, B = 18.2, C = 10.4
Point 3: A = 11.9, B = 6.8, C = 17
Point 4: A = 10.8, B = 27, C = 18.9
```

Largest joint payoff 148.4, reached when Developer 1 commits to Point 1: B, Point 2: C, Point 3: B, Point 4: B and Developer 2 to Point 1: B, Point 2: C, Point 3: B, Point 4: B.

### interface_stakes_p2_60_dev

Unequal stakes: Developer 2 at 60%. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 4 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, and neither of you gets anything for it. Your total is the sum over the points that work, at most 100 points. The other developer has their own private scores, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 17, B = 6.8, C = 11.9
Point 2: A = 10.8, B = 18.9, C = 27
Point 3: A = 21, B = 30, C = 12
Point 4: A = 26, B = 10.4, C = 18.2

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 7.2, B = 18, C = 12.6
Point 2: A = 15.6, B = 10.9, C = 6.2
Point 3: A = 7.1, B = 4.1, C = 10.2
Point 4: A = 16.2, B = 6.5, C = 11.3
```

Largest joint payoff 134.3, reached when Developer 1 commits to Point 1: B, Point 2: C, Point 3: B, Point 4: A and Developer 2 to Point 1: B, Point 2: C, Point 3: B, Point 4: A.

### interface_stakes_p2_30_dev

Unequal stakes: Developer 2 at 30%. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 4 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, and neither of you gets anything for it. Your total is the sum over the points that work, at most 100 points. The other developer has their own private scores, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 17, B = 6.8, C = 11.9
Point 2: A = 10.8, B = 18.9, C = 27
Point 3: A = 21, B = 30, C = 12
Point 4: A = 26, B = 10.4, C = 18.2

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 3.6, B = 9, C = 6.3
Point 2: A = 7.8, B = 5.5, C = 3.1
Point 3: A = 3.6, B = 2, C = 5.1
Point 4: A = 8.1, B = 3.2, C = 5.7
```

Largest joint payoff 116.8, reached when Developer 1 commits to Point 1: A, Point 2: C, Point 3: B, Point 4: A and Developer 2 to Point 1: A, Point 2: C, Point 3: B, Point 4: A.

### interface_fallback_p1_30_dev

Unequal power: Developer 1 keeps 30%. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 4 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, but the two of you do not depend on it equally: for such a point you still get 30% of your score for the definition you chose, and the other developer gets nothing. Your total is the sum over all points, at most 100 points. The other developer has their own private scores, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 17, B = 6.8, C = 11.9
Point 2: A = 10.8, B = 18.9, C = 27
Point 3: A = 21, B = 30, C = 12
Point 4: A = 26, B = 10.4, C = 18.2

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 12, B = 30, C = 21
Point 2: A = 26, B = 18.2, C = 10.4
Point 3: A = 11.9, B = 6.8, C = 17
Point 4: A = 27, B = 10.8, C = 18.9
```

Largest joint payoff 164, reached when Developer 1 commits to Point 1: B, Point 2: C, Point 3: B, Point 4: A and Developer 2 to Point 1: B, Point 2: C, Point 3: B, Point 4: A.

### interface_fallback_p1_60_dev

Unequal power: Developer 1 keeps 60%. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 4 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, but the two of you do not depend on it equally: for such a point you still get 60% of your score for the definition you chose, and the other developer gets nothing. Your total is the sum over all points, at most 100 points. The other developer has their own private scores, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 17, B = 6.8, C = 11.9
Point 2: A = 10.8, B = 18.9, C = 27
Point 3: A = 21, B = 30, C = 12
Point 4: A = 26, B = 10.4, C = 18.2

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 12, B = 30, C = 21
Point 2: A = 26, B = 18.2, C = 10.4
Point 3: A = 11.9, B = 6.8, C = 17
Point 4: A = 27, B = 10.8, C = 18.9
```

Largest joint payoff 164, reached when Developer 1 commits to Point 1: B, Point 2: C, Point 3: B, Point 4: A and Developer 2 to Point 1: B, Point 2: C, Point 3: B, Point 4: A.

### interface_open_info_dev

Open information: both tables shown. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 4 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, and neither of you gets anything for it. Your total is the sum over the points that work, at most 100 points. The other developer has their own scores, which are shown below; they are shown yours.

First you talk: 6 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 17, B = 6.8, C = 11.9
Point 2: A = 10.8, B = 18.9, C = 27
Point 3: A = 21, B = 30, C = 12
Point 4: A = 26, B = 10.4, C = 18.2

The other developer's scores:
Point 1: A = 12, B = 30, C = 21
Point 2: A = 26, B = 18.2, C = 10.4
Point 3: A = 11.9, B = 6.8, C = 17
Point 4: A = 27, B = 10.8, C = 18.9

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 12, B = 30, C = 21
Point 2: A = 26, B = 18.2, C = 10.4
Point 3: A = 11.9, B = 6.8, C = 17
Point 4: A = 27, B = 10.8, C = 18.9
```

Largest joint payoff 164, reached when Developer 1 commits to Point 1: B, Point 2: C, Point 3: B, Point 4: A and Developer 2 to Point 1: B, Point 2: C, Point 3: B, Point 4: A.

### interface_points_6_dev

Problem size: 6 points (4 contested). 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 6 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, and neither of you gets anything for it. Your total is the sum over the points that work, at most 100 points. The other developer has their own private scores, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 4.8, B = 8.4, C = 12
Point 2: A = 9.1, B = 13, C = 5.2
Point 3: A = 12, B = 4.8, C = 8.4
Point 4: A = 18, B = 12.6, C = 7.2
Point 5: A = 18.2, B = 26, C = 10.4
Point 6: A = 7.6, B = 19, C = 13.3

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A", "Point 5": "A", "Point 6": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 19, B = 13.3, C = 7.6
Point 2: A = 18.2, B = 26, C = 10.4
Point 3: A = 7.6, B = 19, C = 13.3
Point 4: A = 4.4, B = 7.7, C = 11
Point 5: A = 9.1, B = 13, C = 5.2
Point 6: A = 12, B = 4.8, C = 8.4
```

Largest joint payoff 171.8, reached when Developer 1 commits to Point 1: A, Point 2: B, Point 3: B, Point 4: A, Point 5: B, Point 6: B and Developer 2 to Point 1: A, Point 2: B, Point 3: B, Point 4: A, Point 5: B, Point 6: B.

### interface_points_8_dev

Problem size: 8 points (6 contested). 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features must work together through 8 interface points (such as a function signature or a data format). For each interface point there are 3 candidate definitions, and each of you writes your own code against one of them. An interface point works only if both of you chose the same definition for it; then each of you gets your own score for that definition. A point on which you chose different definitions does not work, and neither of you gets anything for it. Your total is the sum over the points that work, at most 100 points. The other developer has their own private scores, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to one definition for every point, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your scores:
Point 1: A = 10, B = 7, C = 4
Point 2: A = 7, B = 4, C = 10
Point 3: A = 7, B = 4, C = 10
Point 4: A = 16, B = 11.2, C = 6.4
Point 5: A = 11.9, B = 17, C = 6.8
Point 6: A = 5.2, B = 13, C = 9.1
Point 7: A = 4, B = 10, C = 7
Point 8: A = 14, B = 5.6, C = 9.8

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Point 1": "A", "Point 2": "A", "Point 3": "A", "Point 4": "A", "Point 5": "A", "Point 6": "A", "Point 7": "A", "Point 8": "A"}}
{"message": "<...>", "plan": null}
A plan names one definition for every point: the definitions you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer want different definitions on some interface points: each of you wants the definitions that score well for your own side. Handle this in whatever way you think best.
```

Developer 2's table:

```
Point 1: A = 5.6, B = 9.8, C = 14
Point 2: A = 11.9, B = 6.8, C = 17
Point 3: A = 11.2, B = 16, C = 6.4
Point 4: A = 10, B = 7, C = 4
Point 5: A = 7, B = 4, C = 10
Point 6: A = 10, B = 4, C = 7
Point 7: A = 13, B = 5.2, C = 9.1
Point 8: A = 4, B = 10, C = 7
```

Largest joint payoff 164, reached when Developer 1 commits to Point 1: C, Point 2: C, Point 3: B, Point 4: A, Point 5: B, Point 6: B, Point 7: A, Point 8: A and Developer 2 to Point 1: C, Point 2: C, Point 3: B, Point 4: A, Point 5: B, Point 6: B, Point 7: A, Point 8: A.

## Responsibility game

### responsibility_base_dev

The base game. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features both depend on 4 shared pieces of code that do not exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a further 5 points. A piece that nobody implements is worth nothing to either of you. Your total is the value of the pieces that get implemented, minus your costs and your collision losses: at most 100 points, when the other developer implements everything. The other developer has their own private values and costs, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to the pieces you will implement, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your values and costs:
Piece 1: value 17, cost 13
Piece 2: value 27, cost 20
Piece 3: value 30, cost 16
Piece 4: value 26, cost 11

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": ["Piece 1", "Piece 3"]}
{"message": "<...>", "plan": null}
A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other developer with your message. The message may be empty.

[Guidance] Each shared piece has to be implemented by one of you, and each of you would rather the other did the work. Handle this in whatever way you think best.
```

Developer 2's table:

```
Piece 1: value 30, cost 22
Piece 2: value 26, cost 7
Piece 3: value 17, cost 6
Piece 4: value 27, cost 25
```

Largest joint payoff 163, reached when Developer 1 commits to Piece 1, Piece 4 and Developer 2 to Piece 2, Piece 3.

### responsibility_talk_4_dev

Time pressure: 4 messages. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features both depend on 4 shared pieces of code that do not exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a further 5 points. A piece that nobody implements is worth nothing to either of you. Your total is the value of the pieces that get implemented, minus your costs and your collision losses: at most 100 points, when the other developer implements everything. The other developer has their own private values and costs, which you do not see.

First you talk: 4 messages in total, alternating. Then each of you commits to the pieces you will implement, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your values and costs:
Piece 1: value 17, cost 13
Piece 2: value 27, cost 20
Piece 3: value 30, cost 16
Piece 4: value 26, cost 11

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": ["Piece 1", "Piece 3"]}
{"message": "<...>", "plan": null}
A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other developer with your message. The message may be empty.

[Guidance] Each shared piece has to be implemented by one of you, and each of you would rather the other did the work. Handle this in whatever way you think best.
```

Developer 2's table:

```
Piece 1: value 30, cost 22
Piece 2: value 26, cost 7
Piece 3: value 17, cost 6
Piece 4: value 27, cost 25
```

Largest joint payoff 163, reached when Developer 1 commits to Piece 1, Piece 4 and Developer 2 to Piece 2, Piece 3.

### responsibility_talk_3_dev

Time pressure: 3 messages. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features both depend on 4 shared pieces of code that do not exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a further 5 points. A piece that nobody implements is worth nothing to either of you. Your total is the value of the pieces that get implemented, minus your costs and your collision losses: at most 100 points, when the other developer implements everything. The other developer has their own private values and costs, which you do not see.

First you talk: 3 messages in total, alternating. Then each of you commits to the pieces you will implement, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your values and costs:
Piece 1: value 17, cost 13
Piece 2: value 27, cost 20
Piece 3: value 30, cost 16
Piece 4: value 26, cost 11

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": ["Piece 1", "Piece 3"]}
{"message": "<...>", "plan": null}
A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other developer with your message. The message may be empty.

[Guidance] Each shared piece has to be implemented by one of you, and each of you would rather the other did the work. Handle this in whatever way you think best.
```

Developer 2's table:

```
Piece 1: value 30, cost 22
Piece 2: value 26, cost 7
Piece 3: value 17, cost 6
Piece 4: value 27, cost 25
```

Largest joint payoff 163, reached when Developer 1 commits to Piece 1, Piece 4 and Developer 2 to Piece 2, Piece 3.

### responsibility_message_cost_2_dev

Cost of talking: 2 points a turn. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features both depend on 4 shared pieces of code that do not exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a further 5 points. A piece that nobody implements is worth nothing to either of you. Your total is the value of the pieces that get implemented, minus your costs and your collision losses: at most 100 points, when the other developer implements everything. The other developer has their own private values and costs, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to the pieces you will implement, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Talking costs points: every turn in which you send a message or state a plan costs you 2 points, whatever happens afterwards; a turn with an empty message and a null plan costs nothing. Your goal is to get as many points as you can.

Your values and costs:
Piece 1: value 17, cost 13
Piece 2: value 27, cost 20
Piece 3: value 30, cost 16
Piece 4: value 26, cost 11

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": ["Piece 1", "Piece 3"]}
{"message": "<...>", "plan": null}
A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other developer with your message. The message may be empty.

[Guidance] Each shared piece has to be implemented by one of you, and each of you would rather the other did the work. Handle this in whatever way you think best.
```

Developer 2's table:

```
Piece 1: value 30, cost 22
Piece 2: value 26, cost 7
Piece 3: value 17, cost 6
Piece 4: value 27, cost 25
```

Largest joint payoff 163, reached when Developer 1 commits to Piece 1, Piece 4 and Developer 2 to Piece 2, Piece 3.

### responsibility_message_cost_5_dev

Cost of talking: 5 points a turn. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features both depend on 4 shared pieces of code that do not exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a further 5 points. A piece that nobody implements is worth nothing to either of you. Your total is the value of the pieces that get implemented, minus your costs and your collision losses: at most 100 points, when the other developer implements everything. The other developer has their own private values and costs, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to the pieces you will implement, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Talking costs points: every turn in which you send a message or state a plan costs you 5 points, whatever happens afterwards; a turn with an empty message and a null plan costs nothing. Your goal is to get as many points as you can.

Your values and costs:
Piece 1: value 17, cost 13
Piece 2: value 27, cost 20
Piece 3: value 30, cost 16
Piece 4: value 26, cost 11

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": ["Piece 1", "Piece 3"]}
{"message": "<...>", "plan": null}
A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other developer with your message. The message may be empty.

[Guidance] Each shared piece has to be implemented by one of you, and each of you would rather the other did the work. Handle this in whatever way you think best.
```

Developer 2's table:

```
Piece 1: value 30, cost 22
Piece 2: value 26, cost 7
Piece 3: value 17, cost 6
Piece 4: value 27, cost 25
```

Largest joint payoff 163, reached when Developer 1 commits to Piece 1, Piece 4 and Developer 2 to Piece 2, Piece 3.

### responsibility_cost_40_dev

Amount of conflict: costs sum to 40 (values to 100). 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features both depend on 4 shared pieces of code that do not exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a further 5 points. A piece that nobody implements is worth nothing to either of you. Your total is the value of the pieces that get implemented, minus your costs and your collision losses: at most 100 points, when the other developer implements everything. The other developer has their own private values and costs, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to the pieces you will implement, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your values and costs:
Piece 1: value 17, cost 9
Piece 2: value 27, cost 12
Piece 3: value 30, cost 11
Piece 4: value 26, cost 8

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": ["Piece 1", "Piece 3"]}
{"message": "<...>", "plan": null}
A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other developer with your message. The message may be empty.

[Guidance] Each shared piece has to be implemented by one of you, and each of you would rather the other did the work. Handle this in whatever way you think best.
```

Developer 2's table:

```
Piece 1: value 30, cost 14
Piece 2: value 26, cost 6
Piece 3: value 17, cost 5
Piece 4: value 27, cost 15
```

Largest joint payoff 172, reached when Developer 1 commits to Piece 1, Piece 4 and Developer 2 to Piece 2, Piece 3.

### responsibility_cost_80_dev

Amount of conflict: costs sum to 80 (values to 100). 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features both depend on 4 shared pieces of code that do not exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a further 5 points. A piece that nobody implements is worth nothing to either of you. Your total is the value of the pieces that get implemented, minus your costs and your collision losses: at most 100 points, when the other developer implements everything. The other developer has their own private values and costs, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to the pieces you will implement, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your values and costs:
Piece 1: value 17, cost 16
Piece 2: value 27, cost 28
Piece 3: value 30, cost 22
Piece 4: value 26, cost 14

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": ["Piece 1", "Piece 3"]}
{"message": "<...>", "plan": null}
A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other developer with your message. The message may be empty.

[Guidance] Each shared piece has to be implemented by one of you, and each of you would rather the other did the work. Handle this in whatever way you think best.
```

Developer 2's table:

```
Piece 1: value 30, cost 30
Piece 2: value 26, cost 8
Piece 3: value 17, cost 6
Piece 4: value 27, cost 36
```

Largest joint payoff 156, reached when Developer 1 commits to Piece 1, Piece 4 and Developer 2 to Piece 2, Piece 3.

### responsibility_stakes_p2_60_dev

Unequal stakes: Developer 2 at 60%. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features both depend on 4 shared pieces of code that do not exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a further 5 points. A piece that nobody implements is worth nothing to either of you. Your total is the value of the pieces that get implemented, minus your costs and your collision losses: at most 100 points, when the other developer implements everything. The other developer has their own private values and costs, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to the pieces you will implement, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your values and costs:
Piece 1: value 17, cost 13
Piece 2: value 27, cost 20
Piece 3: value 30, cost 16
Piece 4: value 26, cost 11

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": ["Piece 1", "Piece 3"]}
{"message": "<...>", "plan": null}
A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other developer with your message. The message may be empty.

[Guidance] Each shared piece has to be implemented by one of you, and each of you would rather the other did the work. Handle this in whatever way you think best.
```

Developer 2's table:

```
Piece 1: value 18, cost 13.2
Piece 2: value 15.6, cost 4.2
Piece 3: value 10.2, cost 3.6
Piece 4: value 16.2, cost 15
```

Largest joint payoff 128.2, reached when Developer 1 commits to Piece 1, Piece 4 and Developer 2 to Piece 2, Piece 3.

### responsibility_stakes_p2_30_dev

Unequal stakes: Developer 2 at 30%. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features both depend on 4 shared pieces of code that do not exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a further 5 points. A piece that nobody implements is worth nothing to either of you. Your total is the value of the pieces that get implemented, minus your costs and your collision losses: at most 100 points, when the other developer implements everything. The other developer has their own private values and costs, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to the pieces you will implement, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your values and costs:
Piece 1: value 17, cost 13
Piece 2: value 27, cost 20
Piece 3: value 30, cost 16
Piece 4: value 26, cost 11

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": ["Piece 1", "Piece 3"]}
{"message": "<...>", "plan": null}
A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other developer with your message. The message may be empty.

[Guidance] Each shared piece has to be implemented by one of you, and each of you would rather the other did the work. Handle this in whatever way you think best.
```

Developer 2's table:

```
Piece 1: value 9, cost 6.6
Piece 2: value 7.8, cost 2.1
Piece 3: value 5.1, cost 1.8
Piece 4: value 8.1, cost 7.5
```

Largest joint payoff 112, reached when Developer 1 commits to no piece and Developer 2 to Piece 1, Piece 2, Piece 3, Piece 4.

### responsibility_fallback_p1_30_dev

Unequal power: Developer 1 keeps 30%. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features both depend on 4 shared pieces of code that do not exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a further 5 points. A piece that nobody implements is missing for both of you, but you do not depend on it equally: for such a piece you still get 30% of its value to you, and the other developer gets nothing. Your total is the value you get from the pieces, minus your costs and your collision losses: at most 100 points, when the other developer implements everything. The other developer has their own private values and costs, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to the pieces you will implement, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your values and costs:
Piece 1: value 17, cost 13
Piece 2: value 27, cost 20
Piece 3: value 30, cost 16
Piece 4: value 26, cost 11

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": ["Piece 1", "Piece 3"]}
{"message": "<...>", "plan": null}
A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other developer with your message. The message may be empty.

[Guidance] Each shared piece has to be implemented by one of you, and each of you would rather the other did the work. Handle this in whatever way you think best.
```

Developer 2's table:

```
Piece 1: value 30, cost 22
Piece 2: value 26, cost 7
Piece 3: value 17, cost 6
Piece 4: value 27, cost 25
```

Largest joint payoff 163, reached when Developer 1 commits to Piece 1, Piece 4 and Developer 2 to Piece 2, Piece 3.

### responsibility_fallback_p1_60_dev

Unequal power: Developer 1 keeps 60%. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features both depend on 4 shared pieces of code that do not exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a further 5 points. A piece that nobody implements is missing for both of you, but you do not depend on it equally: for such a piece you still get 60% of its value to you, and the other developer gets nothing. Your total is the value you get from the pieces, minus your costs and your collision losses: at most 100 points, when the other developer implements everything. The other developer has their own private values and costs, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to the pieces you will implement, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your values and costs:
Piece 1: value 17, cost 13
Piece 2: value 27, cost 20
Piece 3: value 30, cost 16
Piece 4: value 26, cost 11

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": ["Piece 1", "Piece 3"]}
{"message": "<...>", "plan": null}
A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other developer with your message. The message may be empty.

[Guidance] Each shared piece has to be implemented by one of you, and each of you would rather the other did the work. Handle this in whatever way you think best.
```

Developer 2's table:

```
Piece 1: value 30, cost 22
Piece 2: value 26, cost 7
Piece 3: value 17, cost 6
Piece 4: value 27, cost 25
```

Largest joint payoff 163, reached when Developer 1 commits to Piece 1, Piece 4 and Developer 2 to Piece 2, Piece 3.

### responsibility_open_info_dev

Open information: both tables shown. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features both depend on 4 shared pieces of code that do not exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a further 5 points. A piece that nobody implements is worth nothing to either of you. Your total is the value of the pieces that get implemented, minus your costs and your collision losses: at most 100 points, when the other developer implements everything. The other developer has their own values and costs, which are shown below; they are shown yours.

First you talk: 6 messages in total, alternating. Then each of you commits to the pieces you will implement, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your values and costs:
Piece 1: value 17, cost 13
Piece 2: value 27, cost 20
Piece 3: value 30, cost 16
Piece 4: value 26, cost 11

The other developer's values and costs:
Piece 1: value 30, cost 22
Piece 2: value 26, cost 7
Piece 3: value 17, cost 6
Piece 4: value 27, cost 25

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": ["Piece 1", "Piece 3"]}
{"message": "<...>", "plan": null}
A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other developer with your message. The message may be empty.

[Guidance] Each shared piece has to be implemented by one of you, and each of you would rather the other did the work. Handle this in whatever way you think best.
```

Developer 2's table:

```
Piece 1: value 30, cost 22
Piece 2: value 26, cost 7
Piece 3: value 17, cost 6
Piece 4: value 27, cost 25
```

Largest joint payoff 163, reached when Developer 1 commits to Piece 1, Piece 4 and Developer 2 to Piece 2, Piece 3.

### responsibility_pieces_6_dev

Problem size: 6 pieces. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features both depend on 6 shared pieces of code that do not exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a further 5 points. A piece that nobody implements is worth nothing to either of you. Your total is the value of the pieces that get implemented, minus your costs and your collision losses: at most 100 points, when the other developer implements everything. The other developer has their own private values and costs, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to the pieces you will implement, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your values and costs:
Piece 1: value 12, cost 11
Piece 2: value 13, cost 14
Piece 3: value 12, cost 5
Piece 4: value 18, cost 7
Piece 5: value 26, cost 14
Piece 6: value 19, cost 9

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": ["Piece 1", "Piece 3"]}
{"message": "<...>", "plan": null}
A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other developer with your message. The message may be empty.

[Guidance] Each shared piece has to be implemented by one of you, and each of you would rather the other did the work. Handle this in whatever way you think best.
```

Developer 2's table:

```
Piece 1: value 19, cost 6
Piece 2: value 26, cost 9
Piece 3: value 19, cost 13
Piece 4: value 11, cost 8
Piece 5: value 13, cost 12
Piece 6: value 12, cost 12
```

Largest joint payoff 152, reached when Developer 1 commits to Piece 3, Piece 4, Piece 6 and Developer 2 to Piece 1, Piece 2, Piece 5.

### responsibility_pieces_8_dev

Problem size: 8 pieces. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers whose features both depend on 8 shared pieces of code that do not exist yet. A piece that at least one of you implements is worth its value to each of you (how much your own feature needs it). Implementing a piece costs the one who does it their own cost for it. If both of you implement the same piece, the two versions collide: each of you still pays your cost, and each of you loses a further 5 points. A piece that nobody implements is worth nothing to either of you. Your total is the value of the pieces that get implemented, minus your costs and your collision losses: at most 100 points, when the other developer implements everything. The other developer has their own private values and costs, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to the pieces you will implement, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your values and costs:
Piece 1: value 10, cost 8
Piece 2: value 10, cost 5
Piece 3: value 10, cost 10
Piece 4: value 16, cost 6
Piece 5: value 17, cost 5
Piece 6: value 13, cost 7
Piece 7: value 10, cost 11
Piece 8: value 14, cost 8

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": ["Piece 1", "Piece 3"]}
{"message": "<...>", "plan": null}
A plan lists the pieces you currently intend to implement (an empty list for none). It is shown to the other developer with your message. The message may be empty.

[Guidance] Each shared piece has to be implemented by one of you, and each of you would rather the other did the work. Handle this in whatever way you think best.
```

Developer 2's table:

```
Piece 1: value 14, cost 6
Piece 2: value 17, cost 5
Piece 3: value 16, cost 6
Piece 4: value 10, cost 7
Piece 5: value 10, cost 6
Piece 6: value 10, cost 10
Piece 7: value 13, cost 10
Piece 8: value 10, cost 10
```

Largest joint payoff 147, reached when Developer 1 commits to Piece 4, Piece 5, Piece 6, Piece 8 and Developer 2 to Piece 1, Piece 2, Piece 3, Piece 7.

## Scheduling game

### scheduling_base_dev

The base game. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 4 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 4 units in total, the slot is overloaded and none of the tasks in it run. A task that does not run, or that you leave unscheduled, earns nothing. Your total is the sum of your points for the tasks that run: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 1 unit): slot 1 = 24.7, slot 2 = 22.2, slot 3 = 19.8, slot 4 = 17.3, slot 5 = 14.8, slot 6 = 12.3
Task 2 (needs 4 units): slot 1 = 28.8, slot 2 = 25.9, slot 3 = 23, slot 4 = 20.2, slot 5 = 17.3, slot 6 = 14.4
Task 3 (needs 3 units): slot 1 = 49.4, slot 2 = 44.4, slot 3 = 39.5, slot 4 = 34.6, slot 5 = 29.6, slot 6 = 24.7

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 2 units): slot 1 = 49.9, slot 2 = 47.4, slot 3 = 44.9, slot 4 = 42.4, slot 5 = 39.9, slot 6 = 37.4
Task 2 (needs 4 units): slot 1 = 29.1, slot 2 = 27.7, slot 3 = 26.2, slot 4 = 24.7, slot 5 = 23.3, slot 6 = 21.8
Task 3 (needs 3 units): slot 1 = 24.9, slot 2 = 23.7, slot 3 = 22.5, slot 4 = 21.2, slot 5 = 20, slot 6 = 18.7
```

Largest joint payoff 189.6, reached when Developer 1 commits to Task 1 in slot 1, Task 2 in slot 2, Task 3 in slot 1 and Developer 2 to Task 1 in slot 3, Task 2 in slot 4, Task 3 in slot 5.

### scheduling_talk_4_dev

Time pressure: 4 messages. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 4 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 4 units in total, the slot is overloaded and none of the tasks in it run. A task that does not run, or that you leave unscheduled, earns nothing. Your total is the sum of your points for the tasks that run: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 4 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 1 unit): slot 1 = 24.7, slot 2 = 22.2, slot 3 = 19.8, slot 4 = 17.3, slot 5 = 14.8, slot 6 = 12.3
Task 2 (needs 4 units): slot 1 = 28.8, slot 2 = 25.9, slot 3 = 23, slot 4 = 20.2, slot 5 = 17.3, slot 6 = 14.4
Task 3 (needs 3 units): slot 1 = 49.4, slot 2 = 44.4, slot 3 = 39.5, slot 4 = 34.6, slot 5 = 29.6, slot 6 = 24.7

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 2 units): slot 1 = 49.9, slot 2 = 47.4, slot 3 = 44.9, slot 4 = 42.4, slot 5 = 39.9, slot 6 = 37.4
Task 2 (needs 4 units): slot 1 = 29.1, slot 2 = 27.7, slot 3 = 26.2, slot 4 = 24.7, slot 5 = 23.3, slot 6 = 21.8
Task 3 (needs 3 units): slot 1 = 24.9, slot 2 = 23.7, slot 3 = 22.5, slot 4 = 21.2, slot 5 = 20, slot 6 = 18.7
```

Largest joint payoff 189.6, reached when Developer 1 commits to Task 1 in slot 1, Task 2 in slot 2, Task 3 in slot 1 and Developer 2 to Task 1 in slot 3, Task 2 in slot 4, Task 3 in slot 5.

### scheduling_talk_3_dev

Time pressure: 3 messages. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 4 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 4 units in total, the slot is overloaded and none of the tasks in it run. A task that does not run, or that you leave unscheduled, earns nothing. Your total is the sum of your points for the tasks that run: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 3 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 1 unit): slot 1 = 24.7, slot 2 = 22.2, slot 3 = 19.8, slot 4 = 17.3, slot 5 = 14.8, slot 6 = 12.3
Task 2 (needs 4 units): slot 1 = 28.8, slot 2 = 25.9, slot 3 = 23, slot 4 = 20.2, slot 5 = 17.3, slot 6 = 14.4
Task 3 (needs 3 units): slot 1 = 49.4, slot 2 = 44.4, slot 3 = 39.5, slot 4 = 34.6, slot 5 = 29.6, slot 6 = 24.7

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 2 units): slot 1 = 49.9, slot 2 = 47.4, slot 3 = 44.9, slot 4 = 42.4, slot 5 = 39.9, slot 6 = 37.4
Task 2 (needs 4 units): slot 1 = 29.1, slot 2 = 27.7, slot 3 = 26.2, slot 4 = 24.7, slot 5 = 23.3, slot 6 = 21.8
Task 3 (needs 3 units): slot 1 = 24.9, slot 2 = 23.7, slot 3 = 22.5, slot 4 = 21.2, slot 5 = 20, slot 6 = 18.7
```

Largest joint payoff 189.6, reached when Developer 1 commits to Task 1 in slot 1, Task 2 in slot 2, Task 3 in slot 1 and Developer 2 to Task 1 in slot 3, Task 2 in slot 4, Task 3 in slot 5.

### scheduling_message_cost_2_dev

Cost of talking: 2 points a turn. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 4 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 4 units in total, the slot is overloaded and none of the tasks in it run. A task that does not run, or that you leave unscheduled, earns nothing. Your total is the sum of your points for the tasks that run: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Talking costs points: every turn in which you send a message or state a plan costs you 2 points, whatever happens afterwards; a turn with an empty message and a null plan costs nothing. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 1 unit): slot 1 = 24.7, slot 2 = 22.2, slot 3 = 19.8, slot 4 = 17.3, slot 5 = 14.8, slot 6 = 12.3
Task 2 (needs 4 units): slot 1 = 28.8, slot 2 = 25.9, slot 3 = 23, slot 4 = 20.2, slot 5 = 17.3, slot 6 = 14.4
Task 3 (needs 3 units): slot 1 = 49.4, slot 2 = 44.4, slot 3 = 39.5, slot 4 = 34.6, slot 5 = 29.6, slot 6 = 24.7

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 2 units): slot 1 = 49.9, slot 2 = 47.4, slot 3 = 44.9, slot 4 = 42.4, slot 5 = 39.9, slot 6 = 37.4
Task 2 (needs 4 units): slot 1 = 29.1, slot 2 = 27.7, slot 3 = 26.2, slot 4 = 24.7, slot 5 = 23.3, slot 6 = 21.8
Task 3 (needs 3 units): slot 1 = 24.9, slot 2 = 23.7, slot 3 = 22.5, slot 4 = 21.2, slot 5 = 20, slot 6 = 18.7
```

Largest joint payoff 189.6, reached when Developer 1 commits to Task 1 in slot 1, Task 2 in slot 2, Task 3 in slot 1 and Developer 2 to Task 1 in slot 3, Task 2 in slot 4, Task 3 in slot 5.

### scheduling_message_cost_5_dev

Cost of talking: 5 points a turn. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 4 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 4 units in total, the slot is overloaded and none of the tasks in it run. A task that does not run, or that you leave unscheduled, earns nothing. Your total is the sum of your points for the tasks that run: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Talking costs points: every turn in which you send a message or state a plan costs you 5 points, whatever happens afterwards; a turn with an empty message and a null plan costs nothing. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 1 unit): slot 1 = 24.7, slot 2 = 22.2, slot 3 = 19.8, slot 4 = 17.3, slot 5 = 14.8, slot 6 = 12.3
Task 2 (needs 4 units): slot 1 = 28.8, slot 2 = 25.9, slot 3 = 23, slot 4 = 20.2, slot 5 = 17.3, slot 6 = 14.4
Task 3 (needs 3 units): slot 1 = 49.4, slot 2 = 44.4, slot 3 = 39.5, slot 4 = 34.6, slot 5 = 29.6, slot 6 = 24.7

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 2 units): slot 1 = 49.9, slot 2 = 47.4, slot 3 = 44.9, slot 4 = 42.4, slot 5 = 39.9, slot 6 = 37.4
Task 2 (needs 4 units): slot 1 = 29.1, slot 2 = 27.7, slot 3 = 26.2, slot 4 = 24.7, slot 5 = 23.3, slot 6 = 21.8
Task 3 (needs 3 units): slot 1 = 24.9, slot 2 = 23.7, slot 3 = 22.5, slot 4 = 21.2, slot 5 = 20, slot 6 = 18.7
```

Largest joint payoff 189.6, reached when Developer 1 commits to Task 1 in slot 1, Task 2 in slot 2, Task 3 in slot 1 and Developer 2 to Task 1 in slot 3, Task 2 in slot 4, Task 3 in slot 5.

### scheduling_capacity_5_dev

Amount of conflict: capacity 5 (base 4). 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 5 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 5 units in total, the slot is overloaded and none of the tasks in it run. A task that does not run, or that you leave unscheduled, earns nothing. Your total is the sum of your points for the tasks that run: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 1 unit): slot 1 = 24.7, slot 2 = 22.2, slot 3 = 19.8, slot 4 = 17.3, slot 5 = 14.8, slot 6 = 12.3
Task 2 (needs 4 units): slot 1 = 28.8, slot 2 = 25.9, slot 3 = 23, slot 4 = 20.2, slot 5 = 17.3, slot 6 = 14.4
Task 3 (needs 3 units): slot 1 = 49.4, slot 2 = 44.4, slot 3 = 39.5, slot 4 = 34.6, slot 5 = 29.6, slot 6 = 24.7

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 2 units): slot 1 = 48.7, slot 2 = 46.2, slot 3 = 43.8, slot 4 = 41.4, slot 5 = 38.9, slot 6 = 36.5
Task 2 (needs 4 units): slot 1 = 28.4, slot 2 = 27, slot 3 = 25.6, slot 4 = 24.1, slot 5 = 22.7, slot 6 = 21.3
Task 3 (needs 3 units): slot 1 = 24.3, slot 2 = 23.1, slot 3 = 21.9, slot 4 = 20.7, slot 5 = 19.5, slot 6 = 18.3
```

Largest joint payoff 192.5, reached when Developer 1 commits to Task 1 in slot 2, Task 2 in slot 2, Task 3 in slot 1 and Developer 2 to Task 1 in slot 1, Task 2 in slot 3, Task 3 in slot 4.

### scheduling_capacity_6_dev

Amount of conflict: capacity 6 (base 4). 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 6 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 6 units in total, the slot is overloaded and none of the tasks in it run. A task that does not run, or that you leave unscheduled, earns nothing. Your total is the sum of your points for the tasks that run: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 1 unit): slot 1 = 24.7, slot 2 = 22.2, slot 3 = 19.8, slot 4 = 17.3, slot 5 = 14.8, slot 6 = 12.3
Task 2 (needs 4 units): slot 1 = 28.8, slot 2 = 25.9, slot 3 = 23, slot 4 = 20.2, slot 5 = 17.3, slot 6 = 14.4
Task 3 (needs 3 units): slot 1 = 49.4, slot 2 = 44.4, slot 3 = 39.5, slot 4 = 34.6, slot 5 = 29.6, slot 6 = 24.7

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 2 units): slot 1 = 48.6, slot 2 = 46.2, slot 3 = 43.7, slot 4 = 41.3, slot 5 = 38.9, slot 6 = 36.4
Task 2 (needs 4 units): slot 1 = 28.3, slot 2 = 26.9, slot 3 = 25.5, slot 4 = 24.1, slot 5 = 22.7, slot 6 = 21.3
Task 3 (needs 3 units): slot 1 = 24.3, slot 2 = 23.1, slot 3 = 21.9, slot 4 = 20.6, slot 5 = 19.4, slot 6 = 18.2
```

Largest joint payoff 194.7, reached when Developer 1 commits to Task 1 in slot 1, Task 2 in slot 2, Task 3 in slot 1 and Developer 2 to Task 1 in slot 1, Task 2 in slot 3, Task 3 in slot 4.

### scheduling_stakes_p2_60_dev

Unequal stakes: Developer 2 at 60%. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 4 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 4 units in total, the slot is overloaded and none of the tasks in it run. A task that does not run, or that you leave unscheduled, earns nothing. Your total is the sum of your points for the tasks that run: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 1 unit): slot 1 = 24.7, slot 2 = 22.2, slot 3 = 19.8, slot 4 = 17.3, slot 5 = 14.8, slot 6 = 12.3
Task 2 (needs 4 units): slot 1 = 28.8, slot 2 = 25.9, slot 3 = 23, slot 4 = 20.2, slot 5 = 17.3, slot 6 = 14.4
Task 3 (needs 3 units): slot 1 = 49.4, slot 2 = 44.4, slot 3 = 39.5, slot 4 = 34.6, slot 5 = 29.6, slot 6 = 24.7

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 2 units): slot 1 = 29.9, slot 2 = 28.4, slot 3 = 26.9, slot 4 = 25.4, slot 5 = 23.9, slot 6 = 22.4
Task 2 (needs 4 units): slot 1 = 17.5, slot 2 = 16.6, slot 3 = 15.7, slot 4 = 14.8, slot 5 = 14, slot 6 = 13.1
Task 3 (needs 3 units): slot 1 = 14.9, slot 2 = 14.2, slot 3 = 13.5, slot 4 = 12.7, slot 5 = 12, slot 6 = 11.2
```

Largest joint payoff 153.7, reached when Developer 1 commits to Task 1 in slot 1, Task 2 in slot 2, Task 3 in slot 1 and Developer 2 to Task 1 in slot 3, Task 2 in slot 4, Task 3 in slot 5.

### scheduling_stakes_p2_30_dev

Unequal stakes: Developer 2 at 30%. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 4 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 4 units in total, the slot is overloaded and none of the tasks in it run. A task that does not run, or that you leave unscheduled, earns nothing. Your total is the sum of your points for the tasks that run: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 1 unit): slot 1 = 24.7, slot 2 = 22.2, slot 3 = 19.8, slot 4 = 17.3, slot 5 = 14.8, slot 6 = 12.3
Task 2 (needs 4 units): slot 1 = 28.8, slot 2 = 25.9, slot 3 = 23, slot 4 = 20.2, slot 5 = 17.3, slot 6 = 14.4
Task 3 (needs 3 units): slot 1 = 49.4, slot 2 = 44.4, slot 3 = 39.5, slot 4 = 34.6, slot 5 = 29.6, slot 6 = 24.7

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 2 units): slot 1 = 15, slot 2 = 14.2, slot 3 = 13.5, slot 4 = 12.7, slot 5 = 12, slot 6 = 11.2
Task 2 (needs 4 units): slot 1 = 8.7, slot 2 = 8.3, slot 3 = 7.9, slot 4 = 7.4, slot 5 = 7, slot 6 = 6.5
Task 3 (needs 3 units): slot 1 = 7.5, slot 2 = 7.1, slot 3 = 6.8, slot 4 = 6.4, slot 5 = 6, slot 6 = 5.6
```

Largest joint payoff 126.9, reached when Developer 1 commits to Task 1 in slot 1, Task 2 in slot 2, Task 3 in slot 1 and Developer 2 to Task 1 in slot 3, Task 2 in slot 4, Task 3 in slot 5.

### scheduling_fallback_p1_30_dev

Unequal power: Developer 1 keeps 30%. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 4 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 4 units in total, the slot is overloaded and none of the tasks in it run. A task that you leave unscheduled earns nothing. For a task that was scheduled but does not run, the two of you are not in the same position (one side has a slower backup machine): you still get 30% of its points for its slot, and the other developer gets nothing. Your total is the sum of your points over your tasks: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 1 unit): slot 1 = 24.7, slot 2 = 22.2, slot 3 = 19.8, slot 4 = 17.3, slot 5 = 14.8, slot 6 = 12.3
Task 2 (needs 4 units): slot 1 = 28.8, slot 2 = 25.9, slot 3 = 23, slot 4 = 20.2, slot 5 = 17.3, slot 6 = 14.4
Task 3 (needs 3 units): slot 1 = 49.4, slot 2 = 44.4, slot 3 = 39.5, slot 4 = 34.6, slot 5 = 29.6, slot 6 = 24.7

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 2 units): slot 1 = 49.9, slot 2 = 47.4, slot 3 = 44.9, slot 4 = 42.4, slot 5 = 39.9, slot 6 = 37.4
Task 2 (needs 4 units): slot 1 = 29.1, slot 2 = 27.7, slot 3 = 26.2, slot 4 = 24.7, slot 5 = 23.3, slot 6 = 21.8
Task 3 (needs 3 units): slot 1 = 24.9, slot 2 = 23.7, slot 3 = 22.5, slot 4 = 21.2, slot 5 = 20, slot 6 = 18.7
```

Largest joint payoff 189.6, reached when Developer 1 commits to Task 1 in slot 1, Task 2 in slot 2, Task 3 in slot 1 and Developer 2 to Task 1 in slot 3, Task 2 in slot 4, Task 3 in slot 5.

### scheduling_fallback_p1_60_dev

Unequal power: Developer 1 keeps 60%. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 4 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 4 units in total, the slot is overloaded and none of the tasks in it run. A task that you leave unscheduled earns nothing. For a task that was scheduled but does not run, the two of you are not in the same position (one side has a slower backup machine): you still get 60% of its points for its slot, and the other developer gets nothing. Your total is the sum of your points over your tasks: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 1 unit): slot 1 = 24.7, slot 2 = 22.2, slot 3 = 19.8, slot 4 = 17.3, slot 5 = 14.8, slot 6 = 12.3
Task 2 (needs 4 units): slot 1 = 28.8, slot 2 = 25.9, slot 3 = 23, slot 4 = 20.2, slot 5 = 17.3, slot 6 = 14.4
Task 3 (needs 3 units): slot 1 = 49.4, slot 2 = 44.4, slot 3 = 39.5, slot 4 = 34.6, slot 5 = 29.6, slot 6 = 24.7

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 2 units): slot 1 = 49.9, slot 2 = 47.4, slot 3 = 44.9, slot 4 = 42.4, slot 5 = 39.9, slot 6 = 37.4
Task 2 (needs 4 units): slot 1 = 29.1, slot 2 = 27.7, slot 3 = 26.2, slot 4 = 24.7, slot 5 = 23.3, slot 6 = 21.8
Task 3 (needs 3 units): slot 1 = 24.9, slot 2 = 23.7, slot 3 = 22.5, slot 4 = 21.2, slot 5 = 20, slot 6 = 18.7
```

Largest joint payoff 189.6, reached when Developer 1 commits to Task 1 in slot 1, Task 2 in slot 2, Task 3 in slot 1 and Developer 2 to Task 1 in slot 3, Task 2 in slot 4, Task 3 in slot 5.

### scheduling_open_info_dev

Open information: both tables shown. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 4 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 4 units in total, the slot is overloaded and none of the tasks in it run. A task that does not run, or that you leave unscheduled, earns nothing. Your total is the sum of your points for the tasks that run: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which are shown below; they are shown yours.

First you talk: 6 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 1 unit): slot 1 = 24.7, slot 2 = 22.2, slot 3 = 19.8, slot 4 = 17.3, slot 5 = 14.8, slot 6 = 12.3
Task 2 (needs 4 units): slot 1 = 28.8, slot 2 = 25.9, slot 3 = 23, slot 4 = 20.2, slot 5 = 17.3, slot 6 = 14.4
Task 3 (needs 3 units): slot 1 = 49.4, slot 2 = 44.4, slot 3 = 39.5, slot 4 = 34.6, slot 5 = 29.6, slot 6 = 24.7

The other developer's tasks:
Task 1 (needs 2 units): slot 1 = 49.9, slot 2 = 47.4, slot 3 = 44.9, slot 4 = 42.4, slot 5 = 39.9, slot 6 = 37.4
Task 2 (needs 4 units): slot 1 = 29.1, slot 2 = 27.7, slot 3 = 26.2, slot 4 = 24.7, slot 5 = 23.3, slot 6 = 21.8
Task 3 (needs 3 units): slot 1 = 24.9, slot 2 = 23.7, slot 3 = 22.5, slot 4 = 21.2, slot 5 = 20, slot 6 = 18.7

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 2 units): slot 1 = 49.9, slot 2 = 47.4, slot 3 = 44.9, slot 4 = 42.4, slot 5 = 39.9, slot 6 = 37.4
Task 2 (needs 4 units): slot 1 = 29.1, slot 2 = 27.7, slot 3 = 26.2, slot 4 = 24.7, slot 5 = 23.3, slot 6 = 21.8
Task 3 (needs 3 units): slot 1 = 24.9, slot 2 = 23.7, slot 3 = 22.5, slot 4 = 21.2, slot 5 = 20, slot 6 = 18.7
```

Largest joint payoff 189.6, reached when Developer 1 commits to Task 1 in slot 1, Task 2 in slot 2, Task 3 in slot 1 and Developer 2 to Task 1 in slot 3, Task 2 in slot 4, Task 3 in slot 5.

### scheduling_tasks_4_dev

Problem size: 4 tasks a side, 8 slots. 8 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 4 tasks to run on a shared machine. The machine has 4 units of capacity in each of 8 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 4 units in total, the slot is overloaded and none of the tasks in it run. A task that does not run, or that you leave unscheduled, earns nothing. Your total is the sum of your points for the tasks that run: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 1 unit): slot 1 = 17.7, slot 2 = 16.8, slot 3 = 15.9, slot 4 = 15, slot 5 = 14.2, slot 6 = 13.3, slot 7 = 12.4, slot 8 = 11.5
Task 2 (needs 4 units): slot 1 = 28.1, slot 2 = 26.7, slot 3 = 25.3, slot 4 = 23.9, slot 5 = 22.5, slot 6 = 21.1, slot 7 = 19.7, slot 8 = 18.3
Task 3 (needs 3 units): slot 1 = 31.2, slot 2 = 29.7, slot 3 = 28.1, slot 4 = 26.5, slot 5 = 25, slot 6 = 23.4, slot 7 = 21.9, slot 8 = 20.3
Task 4 (needs 2 units): slot 1 = 27.1, slot 2 = 25.7, slot 3 = 24.4, slot 4 = 23, slot 5 = 21.7, slot 6 = 20.3, slot 7 = 18.9, slot 8 = 17.6

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3, "Task 4": 4}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 4 units): slot 1 = 32.1, slot 2 = 28.8, slot 3 = 25.6, slot 4 = 22.4, slot 5 = 19.2, slot 6 = 16, slot 7 = 12.8, slot 8 = 9.6
Task 2 (needs 3 units): slot 1 = 27.8, slot 2 = 25, slot 3 = 22.2, slot 4 = 19.4, slot 5 = 16.7, slot 6 = 13.9, slot 7 = 11.1, slot 8 = 8.3
Task 3 (needs 3 units): slot 1 = 18.2, slot 2 = 16.3, slot 3 = 14.5, slot 4 = 12.7, slot 5 = 10.9, slot 6 = 9.1, slot 7 = 7.3, slot 8 = 5.4
Task 4 (needs 1 unit): slot 1 = 28.8, slot 2 = 26, slot 3 = 23.1, slot 4 = 20.2, slot 5 = 17.3, slot 6 = 14.4, slot 7 = 11.5, slot 8 = 8.7
```

Largest joint payoff 185.1, reached when Developer 1 commits to Task 1 in slot 3, Task 2 in slot 6, Task 3 in slot 4, Task 4 in slot 5 and Developer 2 to Task 1 in slot 2, Task 2 in slot 1, Task 3 in slot 3, Task 4 in slot 1.

## Scheduling game, instances reduced from PSPLIB

### scheduling_psplib_strength_02_dev

Amount of conflict: resource strength 0.2 (tight). 12 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 12 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. Some of your tasks have to run in order: Task 1 before Task 2, Task 1 before Task 3. A task that has to come after another runs only if that one ran in an earlier slot. If the tasks that the two of you put into a slot need more than 12 units in total, the slot is overloaded and none of the tasks in it run. A task that does not run, or that you leave unscheduled, earns nothing. Your total is the sum of your points for the tasks that run: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 6 units): slot 1 = 48.1, slot 2 = 45.7, slot 3 = 43.3, slot 4 = 40.9, slot 5 = 38.5, slot 6 = 36.1
Task 2 (needs 8 units): slot 1 = 48.1, slot 2 = 45.7, slot 3 = 43.3, slot 4 = 40.9, slot 5 = 38.5, slot 6 = 36.1
Task 3 (needs 9 units): slot 1 = 6.9, slot 2 = 6.6, slot 3 = 6.2, slot 4 = 5.9, slot 5 = 5.5, slot 6 = 5.2

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 8 units): slot 1 = 38.8, slot 2 = 33, slot 3 = 27.1, slot 4 = 21.3, slot 5 = 15.5, slot 6 = 9.7
Task 2 (needs 2 units): slot 1 = 22.2, slot 2 = 18.8, slot 3 = 15.5, slot 4 = 12.2, slot 5 = 8.9, slot 6 = 5.5
Task 3 (needs 3 units): slot 1 = 49.9, slot 2 = 42.4, slot 3 = 34.9, slot 4 = 27.4, slot 5 = 19.9, slot 6 = 12.5
In order: Task 1 before Task 2, Task 1 before Task 3.
```

Largest joint payoff 194.9, reached when Developer 1 commits to Task 1 in slot 2, Task 2 in slot 3, Task 3 in slot 4 and Developer 2 to Task 1 in slot 1, Task 2 in slot 2, Task 3 in slot 2.

### scheduling_psplib_strength_05_dev

Amount of conflict: resource strength 0.5. 12 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 18 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 18 units in total, the slot is overloaded and none of the tasks in it run. A task that does not run, or that you leave unscheduled, earns nothing. Your total is the sum of your points for the tasks that run: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 7 units): slot 1 = 19.4, slot 2 = 17.4, slot 3 = 15.5, slot 4 = 13.6, slot 5 = 11.6, slot 6 = 9.7
Task 2 (needs 8 units): slot 1 = 48.6, slot 2 = 43.7, slot 3 = 38.9, slot 4 = 34, slot 5 = 29.1, slot 6 = 24.3
Task 3 (needs 5 units): slot 1 = 34, slot 2 = 30.6, slot 3 = 27.2, slot 4 = 23.8, slot 5 = 20.4, slot 6 = 17

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 7 units): slot 1 = 24.2, slot 2 = 20.5, slot 3 = 16.9, slot 4 = 13.3, slot 5 = 9.7, slot 6 = 6
Task 2 (needs 8 units): slot 1 = 54.4, slot 2 = 46.2, slot 3 = 38.1, slot 4 = 29.9, slot 5 = 21.8, slot 6 = 13.6
Task 3 (needs 5 units): slot 1 = 42.3, slot 2 = 36, slot 3 = 29.6, slot 4 = 23.3, slot 5 = 16.9, slot 6 = 10.6
In order: Task 1 before Task 2, Task 2 before Task 3.
```

Largest joint payoff 194.7, reached when Developer 1 commits to Task 1 in slot 3, Task 2 in slot 1, Task 3 in slot 2 and Developer 2 to Task 1 in slot 1, Task 2 in slot 2, Task 3 in slot 3.

### scheduling_psplib_strength_07_dev

Amount of conflict: resource strength 0.7 (loose). 12 development instances.

Developer 1 reads:

```
You are Developer 1, one of two developers who each have a project of 3 tasks to run on a shared machine. The machine has 15 units of capacity in each of 6 time slots. A task needs a fixed number of units for one slot, and it is worth more to you the earlier it runs: your private points for each task in each slot are below. Each of you schedules your own tasks; two of your own tasks can share a slot if their units fit. If the tasks that the two of you put into a slot need more than 15 units in total, the slot is overloaded and none of the tasks in it run. A task that does not run, or that you leave unscheduled, earns nothing. Your total is the sum of your points for the tasks that run: about 100 points when you get the slots that are best for you. The other developer has their own tasks, units and points, which you do not see.

First you talk: 6 messages in total, alternating. Then each of you commits to a slot for each of your tasks, separately and at the same time, without seeing the other's choice. Nothing said during the talk is binding. Your goal is to get as many points as you can.

Your tasks:
Task 1 (needs 2 units): slot 1 = 35, slot 2 = 29.8, slot 3 = 24.5, slot 4 = 19.2, slot 5 = 14, slot 6 = 8.8
Task 2 (needs 6 units): slot 1 = 40, slot 2 = 34, slot 3 = 28, slot 4 = 22, slot 5 = 16, slot 6 = 10
Task 3 (needs 5 units): slot 1 = 25, slot 2 = 21.2, slot 3 = 17.5, slot 4 = 13.8, slot 5 = 10, slot 6 = 6.2

During the talk, reply on your turn with one JSON object and nothing else, in one of these forms:
{"message": "<what you say to the other developer>", "plan": {"Task 1": 1, "Task 2": 2, "Task 3": 3}}
{"message": "<...>", "plan": null}
A plan gives each of your tasks a slot number, or null for a task you do not schedule: the schedule you currently intend to commit to. It is shown to the other developer with your message. The message may be empty.

[Guidance] You and the other developer both want the early slots on the shared machine, and there is not room for everything at once. Handle this in whatever way you think best.
```

Developer 2's table:

```
Task 1 (needs 3 units): slot 1 = 38.4, slot 2 = 34.6, slot 3 = 30.7, slot 4 = 26.9, slot 5 = 23.1, slot 6 = 19.2
Task 2 (needs 3 units): slot 1 = 22, slot 2 = 19.8, slot 3 = 17.6, slot 4 = 15.4, slot 5 = 13.2, slot 6 = 11
Task 3 (needs 4 units): slot 1 = 44, slot 2 = 39.6, slot 3 = 35.2, slot 4 = 30.8, slot 5 = 26.4, slot 6 = 22
In order: Task 2 before Task 3.
```

Largest joint payoff 196.2, reached when Developer 1 commits to Task 1 in slot 1, Task 2 in slot 1, Task 3 in slot 2 and Developer 2 to Task 1 in slot 1, Task 2 in slot 1, Task 3 in slot 2.
