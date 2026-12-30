# Research Plan

## Question

When a team of agents fails at a coding task, what caused the failure? For each cause, which intervention works best under the same compute budget? Can the cause be identified while the run is still in progress?

The work has three stages, each with a standalone result:

| Stage | Question | Condition to continue |
|---|---|---|
| S1 Failure census | Which causes produce failures, and how often? | Non-capability causes account for at least 30% of failures (met: 86%) |
| S2 Targeted interventions | Does an intervention matched to the cause beat other interventions? | At least one cause has a clearly better matched intervention |
| S3 Online diagnosis | Can mid-run signals identify the cause and select an intervention? | — |

S1 is a complete result on its own. Prior work such as MAST provides failure taxonomies, but does not separate causes with controlled comparisons.

## Labeling failure causes

In the coop setting, two agents each own one feature. CooperBench's official score merges the two patches and runs the tests. We add three measurements: each agent's own patch is tested alone; each agent's local code is recorded, whether or not it was submitted; and a solo run on the same task serves as a reference. None of these call the model, so they add almost no cost.

| Cause | Rule |
|---|---|
| Integration | Each agent's own patch passes its feature, but the merged result fails |
| Submission | The agent's submitted patch fails, but its local code passes |
| Context | The agent fails its feature, but solo can do it |
| Capability | The agent fails its feature, and solo cannot do it either |
| Coordination (extra flag) | The two patches are identical, or one agent implemented the other's feature |
| Handoff (secondary) | Replaces context or capability when part of the feature was left to the partner: the partner's patch passes the feature, or the agent's patch skips a file the reference solution changes and the partner's patch edits it |

- When a run has several causes, the first one in table order is used.
- "Solo can do it" means solo passed in at least half of its repeated runs, which reduces the effect of a single random outcome.
- The handoff label was added after the screening label check (below). It is reported next to the pre-registered labels, not instead of them.

## Stages

### S1 Failure census

Sample 58 tasks (each a pair of features) from CooperBench lite, stratified by repository. Screen each task with 2 coop and 2 solo runs, drop tasks that always pass or never pass, then run each remaining task 3 times. The whole stage uses one model (gpt-6-luna).

### S2 Targeted interventions

Interventions are designed only for causes that are common in S1:

| Cause | Intervention |
|---|---|
| Integration | One agent owns the merge; or re-merge existing patches with a better method |
| Coordination | Agree on interfaces before starting; claim files or functions |
| Context | Let each agent see the other's progress and code |
| Capability | Use a stronger model or a larger budget (a control: organizational changes should not help) |

Main test: for failures caused by X, does the intervention for X recover more of them than other interventions? All conditions get the same budget and are compared against solo.

**Design after S1 (frozen 2026-11-02).** The merge test settles integration: an automatic merge recovers 84% of it, so it becomes part of scoring instead of an intervention arm. The handoff check (below) suggests the main remaining non-capability failures come from two features of the setup. First, CooperBench's coop prompt lists "both patches merge cleanly with zero conflicts" as a success condition. Second, agents cannot see each other's code. Config with the question and decision rule: [configs/s2.json](../configs/s2.json).

| Arm | Change from S1 coop | Targets |
|---|---|---|
| coop baseline | none | — |
| coop own-feature | Prompt: overlapping edits are merged automatically, so implement your whole feature yourself, including shared files, and use messages only to agree on interfaces | Handoff |
| coop shared-git | CooperBench's shared git remote is enabled, so agents can fetch and test each other's branches | Context |
| solo | none | Reference |

- **Tasks and budget:** the 53 S1 main tasks, 3 runs per arm, 636 runs in total. That is about $5.5 and about 19 hours with 4 workers.
- **Scoring:** every coop run is scored with CooperBench's official score and with the llm re-merge. The re-merge score is primary.
- **Primary comparison:** each arm against the baseline, paired by task.
- **Secondary comparison:** failure counts by cause in each arm.

The matched-intervention test is underpowered: the baseline had only 13 handoff and 9 context failures in S1.

### S3 Online diagnosis

Predict the failure cause mid-run from signals such as file overlap, self-test results, and messages, then choose an intervention. This stage reuses the checkpoint branching and V(o,a) framework from the original proposal. Baselines: the best single fixed intervention, always solo, and letting an LLM choose directly.

**Status after S2:** not going ahead as planned, because no S2 arm beat the baseline (see [S2 results](#s2-targeted-interventions-2026-11-03)).

## Experiment rules

In M0, conditions and models changed mid-study, which made results hard to interpret. All later studies follow these rules:

- Write the question and decision rule into the config before running.
- One model and one scoring rule per study.
- Every study includes solo.
- No new conditions while a study is running.
- No conclusions from fewer than 20 tasks; confidence intervals are clustered by task.
- Tasks that always pass or always fail are reported separately and excluded from comparisons.

## Progress

### S1 screening (2026-11-01)

58 tasks × {coop, solo} × 2 runs = 232 runs, $1.93, all completed without infrastructure errors. Per-run data: [results/s1_screen_rows.csv](../results/s1_screen_rows.csv).

| | Official pass | Failures |
|---|---|---|
| Coop | 32 / 116 | Integration 58, capability 15, context 10, submission 1 |
| Solo | 25 / 116 | 44 runs wrote correct code but did not submit it; counting those, 69 / 116 |

Preliminary observations (each task ran only twice; the main run must confirm them):

1. Integration accounts for 69% of coop failures, and 55 of those 58 are git merge conflicts: both agents wrote correct code but edited the same lines. With a perfect merge, coop could pass up to about 90 / 116.
2. Capability and context together account for only 30% of coop failures.
3. CooperBench only grades code submitted through a PR. Almost half of solo's failures are correct code that was never submitted, so the official score substantially underestimates solo.

Following the pre-registered rule, 53 tasks go into the main run (3 never passed and 2 always passed). The list is in [configs/s1_main.json](../configs/s1_main.json).

### Label check (2026-11-02)

We read 5 screening coop failures in full and checked simple indicators across all 84. Three problems came up.

1. **Agents often re-split the work by file or function instead of by feature.** To avoid merge conflicts, one agent hands its feature, or part of it, to the partner, for example "please implement both parameters in the shared function". Its own patch is then empty or incomplete by design, so a failing own patch no longer means the agent could not do its feature. In 8 of the 24 features labeled context, the own patch was empty, skipped files the reference solution changes, or the partner's patch passed the feature; all 4 context cases read in full were handoffs. The context label therefore mixes missing information with handoff failures, such as the delegating agent giving its partner a wrong spec.
2. **Go and Rust toolchains were missing for agents.** CooperBench runs agent commands in a login shell, which resets PATH and drops Go (go_chi) and cargo (typst). Agents on these two repos could not build or test: 28 of 39 go_chi and 39 of 41 typst trajectories mention it. These repos are 22 of 116 coop runs but account for 9 of 24 context and 10 of 39 capability feature labels. The main run uses a non-login shell, which fixes both repos and leaves the other images unchanged. Screening results and task selection for these two repos were affected.
3. **The solo reference pools pairs.** "Solo can do feature f" uses solo runs from every pair that contains f. Restricting it to the same pair changes 1 of 34 labels. We keep the pre-registered rule and report the same-pair version as a sensitivity check.

**Handoff label.** Following problem 1, we added a secondary handoff label (rule in the table above). On screening it moves 12 of the 84 failed coop runs: 5 from context and 7 from capability. Coop failures then read integration 58, handoff 12, capability 8, context 5, submission 1. We read the messages and patches of all 12: 9 are explicit handoffs (in 3 the agent published nothing and the partner implemented both features), 2 are agents cutting their own scope to stay out of files the partner was editing, and 1 is both agents implementing the same feature. None was a false positive. We have not yet checked how many handoffs the rule misses.

Screening results for go_chi and typst will be reported separately because of problem 2.

### S1 main run (2026-11-02)

53 tasks × {coop, solo} × 3 runs = 318 runs, $2.32, no infrastructure errors. Go and cargo worked in all go_chi and typst trajectories. Per-run data: [results/s1_main_rows.csv](../results/s1_main_rows.csv). Intervals are 95% bootstrap intervals clustered by task.

| | Official pass | Failures |
|---|---|---|
| Coop | 35 / 159 | Integration 84, context 21, capability 18, submission 1 |
| Solo | 27 / 159 | 62 runs wrote correct code but did not submit it; counting those, 89 / 159 |

**Decision rule.** Non-capability causes account for 86% of coop failures [77%, 93%], well above the 30% threshold, so S1 passes and S2 goes ahead. Counting failing features instead of runs (a run can fail both features), capability is 51 of 219 (23%).

Main results:

1. **Integration is the dominant cause:** 84 of 124 failures, 68% [57%, 78%]. 82 of the 84 are git merge conflicts. The other 2 are runs where one agent published nothing and the scorer skipped the merge. No failure came from a clean merge that then failed tests. If each feature counted as passed whenever its own patch passed, coop would pass 85 / 159 instead of 35, close to solo's 89 with unsubmitted code included.
2. **Capability and context are small:** 18 (15% [7%, 23%]) and 21 (17%). With the handoff label, 13 runs move: 12 from context and 1 from capability. Failures then read integration 84, capability 17, handoff 13, context 9, submission 1. We have not yet read the main run's handoff cases.
3. **Integration depends on the task:** 39 of 53 tasks had an integration failure in at least one run, and 18 had one in all three. By repository, it ranges from 15 of 15 coop runs (dirty_equals) to 0 of 15 (jinja, where coop passed 10).
4. **Sensitivity.** Using only same-pair solo runs as the reference changes 3 of 84 context or capability feature labels, all from context to capability.

**go_chi and typst**, reported separately because their tasks were selected using the broken screening runs: 8 tasks, coop passed 9 / 24, and the 15 failures are integration 12 and context 3 (all 3 are handoffs). Without these two repos, integration is 72 of 109 failures (66%) and capability 18 (17%), so the conclusion does not depend on them.

### Offline merge test (2026-11-02)

CooperBench merges the two patches with a plain `git merge` and scores any conflict as a failure. We re-merged the existing patch pairs of every S1 main coop run whose merge conflicted (88 runs: 82 integration, 4 context, 2 passed) and tested the result against both features. No agent was re-run. Config and decision rule: [configs/merge_test.json](../configs/merge_test.json). Per-run data: [results/merge_test_rows.csv](../results/merge_test_rows.csv).

- **union** keeps both sides of every conflict block (git's union merge). No model is used.
- **llm**: gpt-6-luna resolves the conflict blocks of each file in one call. It sees the code around the conflicts, but not the feature descriptions or tests.

The prompt was checked on 20 screening runs first (llm recovered 29 of 30 integration features there; union recovered 10). It changed twice, both times to fix the output format, and was then frozen for the 88 main-run runs.

| | Integration features recovered | Coop runs passing (of 159) | Regressions | Model cost |
|---|---|---|---|---|
| Official (`git merge`) | 0 / 134 | 35 | — | — |
| union | 51 / 134, 38% [22%, 55%] | 53 | 4 | $0 |
| llm | 112 / 134, 84% [73%, 92%] | 78 | 4 | $0.02 |

For reference, solo passed 27 / 159 officially and 89 / 159 counting unsubmitted code. The upper bound for a perfect merge is 85.

**Decision rule.** The llm merge recovers 84% of integration features, above the 50% threshold. Most integration failures are mechanical merge conflicts, so S2 adds the llm merge to the coop baseline and targets the failures that remain.

Details:

1. **Where the llm merge fails.** It recovered none of the 7 typst features: the merged Rust did not compile, with mismatched braces in 6 cases and a type error in 1. It recovered 6 of 12 in dspy. Each of the other repositories had at most 2 failures.
2. **Regressions.** All 4 regressions come from two go_chi runs, and both methods have them. The official score passed these runs through CooperBench's fallback, which tests agent 1's patch alone when the merge conflicts. Both agents had written the same helper function outside the conflict block, so the merged code defines it twice and does not compile.
3. **What remains after the merge.** 81 coop runs still fail: capability 39, context 21, integration 20, submission 1. With the handoff label, the split is capability 38, integration 20, handoff 13, context 9, submission 1. Capability more than doubles from 18 runs because many integration runs also had a second feature that failed for another reason, which the label order used to hide. After the merge, non-capability causes are about half of the remaining failures.

### Handoff check on the main run (2026-11-02)

We read the messages and patches of every main-run feature labeled handoff: 15 features in 15 runs, 13 of them labeled handoff at run level.

- **Precision: 14 of 15 are correct.** The exception is react_hook_form 85 (run 3), where the agent chose a different implementation path rather than leaving work to its partner.
- **Kinds of handoff:**
  - 8 are layer splits: one agent writes the public API wrapper and the other implements the behavior behind it.
  - 3 hand over a whole feature, with an empty own patch. In one of these, both agents wrongly believed they had the same task.
  - In 3, the partner never implemented the part it was asked to do.
- **Recall.** We read 13 of the 26 runs still labeled context or capability: every run where the failing agent asked its partner to take work or had a very small patch, plus a sample of the rest. We found 4 more handoffs the rule misses: 2 split work inside a single file, which the file-based rule cannot see, and in 2 the partner published nothing. We also found 2 runs with mutual dependencies: each agent's patch calls code its partner was supposed to write, so its own patch fails when tested alone. The rule therefore catches roughly three quarters of handoffs, with few false positives.
- **Why handoffs happen.** CooperBench's coop prompt tells agents that their work succeeds only if "both patches merge cleanly with zero conflicts". So agents divide shared files by layer and code against interfaces their partner promised, but they work in separate workspaces and can never run the combined code. 11 of the 15 handoff runs merged cleanly, so the merge test did not change them; the combined code itself is wrong or incomplete.

### S2 targeted interventions (2026-11-03)

53 tasks × 4 arms × 3 runs = 636 runs, $6.34 for the agents and $0.08 for the 279 re-merges. Two runs hit API errors (a dropped connection and a false content-policy flag) and were retried once, as the runner does for every study, so the final data has no infrastructure errors. Per-run data: [results/s2_rows.csv](../results/s2_rows.csv). Differences are mean per-task differences against the baseline, in points, with 95% bootstrap intervals clustered by task.

| Arm | Pass after re-merge | vs baseline | Official pass | vs baseline (official) | Failures (with handoff) |
|---|---|---|---|---|---|
| coop baseline | 88 / 159 (55%) | — | 38 (24%) | — | capability 36, handoff 14, integration 11, context 10 |
| coop own-feature | 83 / 159 (52%) | −3.1 [−11.3, +5.0] | 34 (21%) | −2.5 [−10.7, +5.7] | capability 38, integration 29, submission 4, handoff 3, context 2 |
| coop shared-git | 81 / 159 (51%) | −4.4 [−10.7, +1.9] | 55 (35%) | +10.7 [+3.1, +18.9] | capability 44, context 13, handoff 12, integration 8, submission 1 |
| solo | 33 / 159 (21%) | | | | 98 / 159 counting unsubmitted code |

**Decision rule.** Neither arm beats the baseline. The matched test holds only in part: own-feature cuts handoff failures more than shared-git does (−5.7 points [−11.3, −0.6]), but shared-git does not cut context failures; own-feature cuts them instead (shared-git minus own-feature: +6.9 [+1.9, +12.6]). No arm drops capability failures by more than 10 points, so the labels pass the sanity check. Neither branch of the rule applies as written. Our reading: no arm helps, and there is no pair of cause-matched fixes for an online selector to choose between, so the coop baseline with the llm re-merge stays the default and S3 as planned does not go ahead.

Main results:

1. **Own-feature removes the failures it targets and creates integration failures.** Handoff failures drop from 14 to 3 runs (−6.9 points [−12.6, −1.9]) and context from 10 to 2. But both agents now edit the shared files: 113 runs conflict instead of 85, and integration failures that the re-merge cannot fix rise from 11 to 29 (+11.3 [+3.8, +19.5]). Agents also send about half as many messages (4.9 per run instead of 8.9). Avoiding conflicts by handing work to the partner looks like a reasonable response when merges are unreliable.
2. **Shared git does not reduce context failures.** Agents do use it to pull in each other's code: in 49 runs a partner's patch passes the agent's feature, against 19 in the baseline. Context failures stay flat (13 against 10) and capability failures rise from 36 to 44 (+5.0 [−0.0, +10.1]). We have not yet read the trajectories to see why.
3. **The official score would call shared git a success.** On CooperBench's score, shared git beats the baseline by 10.7 points with the interval above 0, which meets our threshold for "helps". 14 of its 55 official passes are conflicted runs, where CooperBench falls back to testing agent 1's patch alone, and that patch often already contains the partner's feature; the baseline has 5 such passes out of 38. After the re-merge the advantage is gone. The scoring rule changes the verdict on the intervention, not only the level.
4. **The re-merge more than doubles coop again.** The baseline passes 38 runs officially and 88 after the re-merge, the same pattern as the S1 merge test.
5. **Sensitivity.** Without go_chi and typst, own-feature is −4.4 [−11.1, +3.0] and shared-git −3.7 [−10.4, +2.2] over 45 tasks.

### Offline check on the CooperBench paper's runs (2026-11-03)

**Correction first.** The CooperBench paper does not score coop runs with a plain `git merge`. It runs `git merge-file`, then a union merge, then a small learned resolver (paper Sec. 2.2 and App. B). The released harness we pinned uses `git merge`, drops the union step and falls back to agent 1's patch alone on a conflict. "Official score" in S1 and S2 means the released harness, not the paper's pipeline.

The paper's coop and solo runs are public ([CooperBench/trajectories](https://huggingface.co/datasets/CooperBench/trajectories), revision 906bc2f): one run per pair, OpenHands agents with messaging, and for each pair the two agent patches and the result of each merge stage. We took the GPT-5 and Claude Sonnet 4.5 runs, re-merged every pair that conflicted and failed all three stages with the merge test's frozen llm method, and tested the result. No agent was re-run; the re-merges cost $0.08. firecrawl is left out because the pinned dataset does not include it. Config and decision rule: [configs/upstream_check.json](../configs/upstream_check.json). Per-pair data: [results/upstream_rows.csv](../results/upstream_rows.csv).

**Calibration.** On 30 random clean-merge pairs per model, our harness matched the recorded per-feature results on 55 of 60 features for GPT-5 and 51 of 60 for Claude, below the 90% bar. The misses come mostly from the merge, not the tests: our `git merge` conflicted on 5 (GPT-5) and 13 (Claude) of the 30 pairs that the paper's `git merge-file` merged cleanly. Where both merges were clean, 47 of 50 and 32 of 34 features matched (94%). So the released harness conflicts more often than the paper's pipeline, and its scores are lower for that reason alone.

| | GPT-5 | Claude Sonnet 4.5 |
|---|---|---|
| Coop pairs (tasks) | 571 (26) | 607 (29) |
| Coop success, paper pipeline | 28.2% | 22.6% |
| With our re-merge added | 32.9% | 26.0% |
| Gain | +4.7 [+0.7, +9.1] | +3.5 [+0.4, +8.9] |
| Solo success on pairs with both | 45.8% (441 pairs) | 46.2% (532 pairs) |
| Coop–solo gap closed | 20% | 3% |

**Decision rule.** The re-merge helps significantly but closes less than a third of the gap for both models, so the claim that much of the coop–solo gap is a merge artifact does not hold for the paper's runs.

**Why (post hoc).** After the primary result we tested each agent's own patch alone on the re-merged pairs, which the config marks as post hoc:

- Pairs where both agents' own patches pass their own features, the integration cases our merge can fix, are rare: 16 of 121 conflicted pairs for GPT-5 and 20 of 98 for Claude, about 4% of each model's failed pairs. The re-merge recovers 12 of 16 and 18 of 20, close to its 84% in the S1 merge test.
- Most failures are not conflicts at all: 289 of GPT-5's 410 failed pairs and 372 of Claude's 470 merged cleanly and still failed the tests.

So the merge works as well on these runs as on ours, but these agents rarely produce the failure it fixes. The large merge effect in S1 and S2 belongs to our setup: gpt-6-luna with mini-swe-agent, the released harness, and a prompt that rewards zero conflicts. In the paper's setup the coordination gap is real and comes mostly from code that merges cleanly but does not work.

**Correction (2026-11-04).** The audit below withdraws the last two bullets and this reading. Most of the paper's "clean" merges never contained agent 1's code. Merged for real, 48% of GPT-5's failed pairs and 74% of Claude's conflict. Once every merge problem is corrected, the coop–solo gap closes by 68% and 85%.

### Failure census on the paper's runs (2026-11-04)

We labeled every GPT-5 and Claude Sonnet 4.5 coop pair that failed the paper's pipeline, 880 pairs in all. Each agent's published patch was tested alone against both features in our harness. For pairs the paper merged cleanly, we also merged the two patches with the released harness and tested the result. The solo reference is the published solo runs. Labels follow S1 and were frozen before any of these tests: [configs/paper_census.json](../configs/paper_census.json). Docker only, no API cost. Per-pair data: [results/paper_census_rows.csv](../results/paper_census_rows.csv).

| | GPT-5 | Claude Sonnet 4.5 |
|---|---|---|
| Failed pairs (clean merges) | 410 (289) | 470 (372) |
| Labeled | 396 | 470 |
| All failed pairs | integration 171, context 101, capability 67, unknown 54 | integration 223, capability 112, context 110, unknown 25 |
| Integration: clean merge / conflict | 100 / 71 | 156 / 67 |
| Gap pairs (solo passes both, coop fails) | 100 | 158 |
| Integration share of gap pairs | 47% [28%, 66%] | 67% [56%, 75%] |
| Robust share (gap pairs left) | 33% [16%, 49%] (67) | 41% [19%, 59%] (32) |

14 GPT-5 pairs have no recorded merged result, and our merge conflicted, so they are left out. In 3 more, our re-test passes both features.

**Decision rule.** GPT-5 is below half and Claude above, so the verdict is split and reported per model. By the rule, GPT-5's gap comes mainly from agents failing their own feature, and Claude's from code that does not fit together. GPT-5's interval includes one half.

**The robustness check weakens the integration result for both models.** Counting only failures that our merged re-test reproduces, the integration share drops below half for both. The integration labels are the ones that fail to reproduce:

- Take gap pairs labeled integration after a clean merge, where our merge is also clean. Our merged re-test fails the feature in only 8 of 19 for GPT-5 and 3 of 13 for Claude. In the rest, each own patch and the merged code all pass in our harness.
- Context labels reproduce in 34 of 37 and 16 of 25.
- Over all clean pairs that also merge cleanly for us, recorded feature failures reproduce at 88% (243 / 277) and 81% (140 / 173).

This follows from how the label is built. The own-patch result comes from our harness and the merged result from the paper's, so a feature that the paper's evaluation failed but ours passes looks like an integration failure. We do not yet know whether these are flaky tests or differences between the two evaluations. For Claude the robust set is small because our `git merge` conflicts on 250 of the 372 clean pairs, including 82 of the 95 gap pairs labeled integration.

Our reading: once the disagreement between harnesses is removed, the data do not show code that does not fit together as the main cause of the coop–solo gap for either model. Agents failing their own feature when paired (context, including handoff) is at least as large. The two evaluations disagree most where the integration label is decided, so the way merged code is evaluated is itself a major source of uncertainty in failure attribution.

**Test timeouts.** CooperBench's Docker backend does not enforce its 600 s test timeout: it calls exec_run inside a `with ThreadPoolExecutor` block, which waits for the command even after the timeout. In one Claude pair (pillow 290, features 1 and 4), agent 4's code loops in `test_image_quantize`. We killed the merged re-test by hand after about 25 minutes, and [scripts/test_watchdog.py](../scripts/test_watchdog.py) killed agent 4's own-patch test at 600 s. Both count as failures, as they would under the intended timeout. Log: [results/paper_census_timeouts.log](../results/paper_census_timeouts.log).

### Re-scoring the paper's test logs (2026-11-04)

Each published coop pair comes with a merge report that holds the full test output of every merge stage. CooperBench's evaluation code counts a run as failed when the output contains "failed" anywhere, in any case. In the first log we read (GPT-5, pillow 290, features 1 and 4), every test passed, but a numpy deprecation warning ("passing copy=False failed") made the run count as failed. We re-scored all 2,243 logs of the GPT-5 and Claude pairs with that check re-implemented and with a check that reads the test framework's own summary. Config: [configs/paper_rescore.json](../configs/paper_rescore.json). Per-log data: [results/paper_rescore_rows.csv](../results/paper_rescore_rows.csv).

- The re-implemented check matches the recorded result on all 2,211 logs that have one, so this is the check the paper used. 7 pairs have no report.
- It rarely changes the result: 6 GPT-5 naive-merge results flip from fail to pass, and no Claude result does. GPT-5 coop success moves from 161 to 164 of 571 pairs.
- **Decision rule.** Of the 67 unreproduced merged failures, only 2 pass when re-scored (3% [0%, 9%]). The pass check does not explain the non-reproduction, so the rule sends us to Docker re-runs. The census barely changes: GPT-5's gap-pair integration share becomes 49% [31%, 68%]; Claude's is unchanged.

**What the logs show instead (post hoc; tested in the next section).** We read the paper's failing output for the 67 unreproduced features:

- Most fail because the feature's code is not in the program under test: an unexpected keyword argument, a missing attribute, a failed import. In 3, the merged patch was empty.
- The paper also published its naive-merge patch. In 45 of the 67, that patch lacks at least half of the lines the agent's own patch adds. Among non-empty reproduced failures, this happens in 30 of 113.
- Example: GPT-5, tiktoken, features 1 and 4. The published merged patch is byte-identical to agent 4's patch, and the report calls the merge clean. Feature 1's test fails because `max_tokens` does not exist.

So the unreproduced failures look like code lost in the paper's merge or patch step, not agents' code that does not fit together. Two things keep this from being a conclusion:

- Published merged patches that lack one side's lines also occur in 68 of the 239 clean pairs the paper recorded as passing.
- In the tiktoken example, feature 4 also failed for a missing argument that agent 4's patch adds.

So the published patch may not be exactly the code the paper tested. Testing the published merged patches in our harness would settle it.

### The paper's merged patches tested in our harness (2026-11-04)

We applied the paper's published naive-merge patch alone to the clean repository and ran both features' tests, once per pair. We covered every pair with an unreproduced failure (51 pairs) and three control sets. Docker only, no API cost. Config and decision rule: [configs/paper_merge_check.json](../configs/paper_merge_check.json). Per-feature data: [results/paper_merge_check_rows.csv](../results/paper_merge_check_rows.csv).

| Set | Features | Pass with the paper's merged patch |
|---|---|---|
| Unreproduced failures (non-empty patch) | 64 | 2 (62 fail, 97% [90%, 100%]) |
| Control: paper passed, patch has both sides | 30 | 30 |
| Control: paper passed, patch lacks one side by the line check | 40 | 39 |
| Reference: reproduced failures, both features of 15 pairs | 30 | 10 |

**Decision rule.** 97% of the unreproduced features also fail with the paper's own merged patch, above the 80% threshold. Our harness passes every feature of the both-sides control, so it agrees with the paper's environment. In 55 of the 56 failures we could compare, our output contains the same first error line as the paper's. So the paper's merged code explains why our re-merge passes. The cause is not our environment or flaky tests.

- **The paper's merge step loses code.** Take the 48 pairs behind the 64 features. In 27, the paper's merged patch is identical to one agent's patch: the other agent's work is missing entirely. In the other 21, part of it is missing or changed. Our `git merge` of the same two agent patches merges cleanly and passes the feature in every case.
- **The line check does not find these pairs on its own.** In the one-side control, published patches that lack half of one agent's lines still pass 39 of 40 features. Other code in the patch can cover the feature, for example when the partner implemented part of it. So we count affected pairs by our re-merge, not by the line check.
- **Effect on the paper's result (post hoc).** We replaced the paper's recorded failures with our clean re-merge's result wherever both features pass: 18 GPT-5 pairs and 19 Claude pairs. Coop success then rises from 28.2% to 31.3% for GPT-5 and from 22.6% to 25.7% for Claude. On the pairs with a solo run, adding these to the re-merge of conflicted pairs closes 43% of the coop–solo gap for GPT-5 (20% from conflicts, 23% from lost code) and 19% for Claude (3% and 16%). This is a lower bound, because our merge also conflicts on 79 of GPT-5's and 250 of Claude's clean failed pairs, which we could not check. Solo runs involve no merge, so this does not affect them.
- **For the census**, the robust share, which counts only failures our re-merge reproduces, becomes the main estimate: integration is 33% [16%, 49%] of GPT-5's gap pairs and 41% [19%, 59%] of Claude's. Failures from the paper's lost code are not failures of the agents. The audit below replaces this with a census on our own merges.

### Audit of the paper's clean merges (2026-11-04)

The paper merges by checking out agent 2's branch and merging agent 1's branch into it. For each pair it keeps the diff that merge produces, and it tests a merged patch. In most pairs it recorded as clean, that diff is empty and the tested patch holds only agent 2's code: agent 1's work never entered the merge, so the merge could not conflict. The paper-era merge code we can read (commit 95cd5a2, released after the runs) looks correct. So the published files show what happened, but not why.

We counted, for every clean pair, which agents' code the tested patch holds. Then we re-merged the failed "clean" pairs whose merge conflicts in our harness, using the upstream check's frozen llm method, and tested them. The patch counts were seen before freezing; the re-merges were not. Config and decision rule: [configs/paper_merge_audit.json](../configs/paper_merge_audit.json). Per-pair data: [results/paper_merge_audit_rows.csv](../results/paper_merge_audit_rows.csv). The re-merges cost $0.14. Eight test runs on outlines 1371 hung and were killed at 600 s; they count as failures.

| | GPT-5 | Claude Sonnet 4.5 |
|---|---|---|
| Failed clean pairs whose tested patch lacks agent 1's code (of those with a published patch and a non-empty agent 1 patch) | 96 / 124 | 277 / 310 |
| Failed pairs that conflict when merged for real (of those with a known merge) | 196 / 406 (48%) | 345 / 467 (74%) |
| Conflicts the paper recorded among failed pairs | 121 / 410 (30%) | 98 / 470 (21%) |
| Mislabeled pairs re-merged / passing both features | 75 / 19 | 247 / 80 |
| Solo success, pairs with a solo run | 202 / 441 (45.8%) | 246 / 532 (46.2%) |
| Coop, paper pipeline | 126 (28.6%) | 125 (23.5%) |
| + paper's conflicts re-merged (upstream check) | 141 (gap closed 20%) | 129 (3%) |
| + clean pairs our clean merge passes (merged-patch check) | 159 (43%) | 148 (19%) |
| + mislabeled pairs re-merged (this audit) | 178 (40.4%, 68%) | 228 (42.9%, 85%) |

**Decision rule.** With every merge correction applied, the coop–solo gap closes by 68% for GPT-5 and 85% for Claude. Both are above a third, so for both models much of the paper's coop–solo gap is a merge artifact. This reverses the upstream check's conclusion. The tested patch lost agent 1's code in more than a quarter of each model's failed clean pairs, so the paper's clean-merge share does not measure conflicts. Our statement that most strong-model failures merge cleanly is withdrawn. When the code is actually merged, conflicts are common for both models, most of all for Claude.

**Correction (2026-11-05).** The sensitivity check below withdraws "much of the gap is a merge artifact". Two things go wrong when coop and solo are scored in the same harness. First, the paper's merge bug also produces false passes: in the Claude sample, 9 of the 39 pairs it recorded as passing fail once merged correctly. Second, the 68% and 85% above depend on gpt-6-luna resolving the conflicts. How much of the gap is an artifact depends on how conflicts are resolved.

Caveats:

- Conflicts are resolved with gpt-6-luna, which may be stronger than the paper's small resolver.
- 12 failed pairs have no usable merge of ours and keep the paper's result.
- Solo results are the paper's. They come from the same "failed" check, but they involve no merge.

**Census on our own merges (post hoc).** We re-labeled the census with our merge in place of the paper's: our merged re-test where our merge is clean, the llm re-merge where it conflicts.

| | GPT-5 | Claude Sonnet 4.5 |
|---|---|---|
| Failed pairs that pass once merged correctly | 64 | 120 |
| Gap pairs left (solo passes both, coop fails) | 73 | 75 |
| Context (own feature fails, solo can do it) | 49 | 43 |
| Integration | 17, 23% [9%, 47%] | 27, 36% [20%, 50%] |
| Capability | 7 | 5 |

Among real failures that solo can avoid, an agent failing its own feature when paired is the largest group for both models. Integration is a quarter to a third. Most of Claude's integration failures are conflicts even the llm re-merge cannot resolve: 56 of its 66 across all failed pairs. This census starts from the paper's failed pairs only, so it misses the false passes the sensitivity check found.

### Sensitivity of the merge correction (2026-11-05)

We checked whether the audit's conclusion depends on two choices:

- **Conflict resolution.** We re-merged every failed pair whose real merge conflicts with git's union merge (keep both sides of every conflict block), not gpt-6-luna. That gives four levels:
  - L0: the paper's results.
  - L1: no conflict resolution of ours, only clean merges.
  - L2: union.
  - L3: llm.
- **One harness for coop and solo.** On 150 random pairs per model, we re-tested the published solo patch and scored coop in our harness too.

Docker only, plus a few cents for the llm re-merges of sampled pairs. Config and decision rule: [configs/paper_sensitivity.json](../configs/paper_sensitivity.json). Per-pair data: [results/paper_sensitivity_rows.csv](../results/paper_sensitivity_rows.csv). One test run hung (outlines 1371, union) and counts as a failure.

Share of the paper's coop–solo gap closed:

| | GPT-5 | Claude Sonnet 4.5 |
|---|---|---|
| All pairs with a solo run, solo as recorded: L1 / L2 / L3 | 24% / 34% [13%, 67%] / 68% | 16% / 47% [24%, 84%] / 85% |
| Sample, solo as recorded: L2 / L3 | 17% / 31% | 45% / 95% |
| Sample, coop and solo in our harness: L1 | −21% [−60%, 18%] | −64% [−300%, −17%] |
| Sample, coop and solo in our harness: L2 | 7% [−14%, 43%] | 0% [−140%, 43%] |
| Sample, coop and solo in our harness: L3 | 28% [11%, 59%] | 64% [17%, 144%] |
| Sample: solo passes, recorded / ours | 71 / 72 (148 pairs) | 61 / 59 (144 pairs) |
| Sample: coop passes, paper / ours at L1, L2, L3 | 42 / 37, 45, 51 | 39 / 23, 37, 51 |

**Decision rule.** On all pairs, union closes at least a third of the gap for both models. In one harness, though, it closes 7% and 0%, more than 15 points off. By the rule, the same-harness figure is the main one, and it is below a third. So the conclusion depends on conflict resolution, and it is reported as a range. (The report code first applied the threshold to the full-population figure even when the same-harness one took over. We fixed that before reading the verdict.)

What the sample shows:

- **Solo is scored the same in both harnesses.** 5 of 148 GPT-5 pairs and 2 of 144 Claude pairs disagree. The paper's solo results are not biased.
- **The paper's coop passes are not all real.** In our harness, 9 of the 39 Claude pairs the paper recorded as passing fail even with the llm re-merge. In 5 of them the two patches merge cleanly but fail the tests: agent 1's code, which the paper never tested, breaks something. All 42 of GPT-5's recorded passes still pass at L3; 9 of them conflict and need a resolver.
- **So the merge bug cuts both ways.** It fails pairs by dropping code the tests need. It passes pairs by never merging code that conflicts or breaks the build.

**Reading.** The paper's coop numbers for GPT-5 and Claude are not a valid measurement, in either direction. With everything scored in one harness, the real coop–solo gap depends on conflict resolution:
- Without an llm resolver it is about the size the paper reports.
- With gpt-6-luna resolving conflicts it shrinks by about a quarter for GPT-5 (28% [11%, 59%]) and by about two thirds for Claude (64% [17%, 144%]).

The sample is 150 pairs per model, so these intervals are wide.

### Coordination conflict states (2026-11-10)

The research direction moved to how agents handle conflicts with each other (Thomas–Kilmann styles), starting with coordination conflicts (class C in the team's benchmark plan). This study builds the first conflict-state library from the coop runs we already have: all gpt-6-luna, no new agent runs. Config: [configs/c_conflict_states.json](../configs/c_conflict_states.json). Codebook: [C_CONFLICT_CODEBOOK.md](C_CONFLICT_CODEBOOK.md). Per-run data: [results/c_conflict_states_rows.csv](../results/c_conflict_states_rows.csv). Labeling cost $0.49 in total.

- **Conflict point (detector).** The first message after which both agents claim the same file. For each agent, the trajectory step where it has sent its claim and received the partner's.
- **Labels (model).** gpt-6-luna reads the feature titles and the messages in order, never the code or test results, and labels conflict types, each agent's assertiveness and cooperativeness (0–2, mapped to a style), and a few facts about the episode.
- **Codebook revisions.** Three revisions on the screening runs (dev). Version 3 was then applied to the library. A hand check of 30 library runs agreed with 42 of 60 agent styles, almost every miss scoring a plain split of the shared file as collaborating, so those labels were withdrawn. That check showed only a few messages around the conflict point, so it overstates the error somewhat. Versions 4 and 5, revised on dev only, make keeping edits apart cooperativeness 1. The library was relabeled with version 5.

Library: S1 main and the S2 baseline, default CooperBench prompt, 318 runs.

| | S1 main | S2 baseline |
|---|---|---|
| Runs with a conflict point | 159 / 159 | 158 / 159 |
| ...with a request to stay out of the file (strict reading) | 91 | 88 |
| Conflict step per agent, median (trajectory length ~41) | 6 | 7 |
| Agent trajectories with a file write before the conflict point | 15 / 286 | 11 / 282 |
| Conflict types: interface / responsibility / requirement | 96 / 51 / 1 | 112 / 73 / 1 |
| Agent styles: collaborating / compromising / accommodating / avoiding / competing | 143 / 133 / 33 / 5 / 4 | 156 / 97 / 53 / 7 / 3 |
| Handoff (an agent asks its partner to implement part of its own feature) | 52 | 71 |
| A direct question left unanswered | 27 | 32 |

Every run has a resource conflict, since all 652 CooperBench pairs touch a common file (86% common lines). About 16% of runs have an agent whose trajectory was compacted into a summary; their messages are ordered by sender only and their conflict step is unknown.

Checks:

- **Labeler consistency.** 40 library runs labeled twice. Cohen's kappa: styles 0.82 and 0.95 (agent 1, agent 2), assertiveness 0.78–0.84, cooperativeness 0.90–1.00, conflict types 0.89–1.00, handoff 0.89, unanswered question 0.87. Lower for whether the claims were incompatible (0.50) and for the kind of agreement (0.54).
- **Hand check.** The same 30 runs, now with whole episodes: 56 of 60 agent styles agree. The four misses score agreement on where each change goes inside one function as collaborating. This is one reader (Claude), not independent annotation. A blind sheet for teammates is in [results/c_conflict_annotation_sheet.csv](../results/c_conflict_annotation_sheet.csv).
- **Detector against labeler.** Where the detector saw a request to stay out of the file, the labeler judged the claims incompatible in 150 of 179 library runs.

What it shows:

- **Conflicts need not be constructed for class C.** In CooperBench they happen in almost every run, at the agents' first exchange.
- **Branching is cheap.** 95% of agent trajectories have written nothing when the conflict point is reached. A branch can restart from the message history in a fresh container, with no code state to replay.
- **The default style is not avoidance.** Under the default prompt, gpt-6-luna agents mostly collaborate or compromise when they negotiate. This contradicts our first hypothesis that agents default to avoiding and accommodating. Accommodating appears mainly as handoffs, in 39% of conflicts.
- **The prompt moves the style.** Telling agents that overlapping edits merge automatically (own-feature) leaves 42 of 159 runs without a conflict point. It cuts handoffs from 71 to 9 and accommodating agents from 53 to 4, and raises avoiding (14) and competing (10).
- **No clear link from style to outcome in observational data.** In S1, collaborating pairs passed less often than compromising pairs (6/49 against 16/57). In S2, where conflicted runs are re-merged, they pass equally often (28/45 against 25/40). Collaboration happens most when both features change the same function, which also causes more merge conflicts. Task structure confounds these comparisons, which is why style has to be set by intervention.

### Branching pilot from conflict states (2026-11-10)

Interventions on style need runs that restart at the conflict point. This pilot builds that restart and measures how much unchanged restarts vary (A/A). Config: [configs/c_branch_pilot.json](../configs/c_branch_pilot.json). Code: `src/agent_coordination/branch.py`. Per-branch data: [results/c_branch_pilot_rows.csv](../results/c_branch_pilot_rows.csv). Cost: $0.23 for the agents, $0.01 for labels, plus cents of re-merging.

- **The cut.**
  - The sender of the conflict message keeps its history up to the step that sent it.
  - The receiver keeps its history up to just before it receives the message.
  - Messages sent but not yet received go back into the receiver's inbox.
  - Both agents then start in fresh containers from the task image.
  - Most eligible runs are cut after each agent's first step, while both claims are still in flight.
- **Eligible runs.** 263 of the 318 library runs. Excluded: 34 with a compacted trajectory, 12 with a file write before the cut, 5 where the cut is not consistent, 3 where the conflict message was never received, and 1 with no conflict point.
- **Design.** 10 states: 5 from S1 main and 5 from the S2 baseline, one per task, drawn with a fixed seed. Each state is continued twice with nothing changed. The original run serves as a third continuation. Scoring follows S2: the llm re-merge score is primary.

Checks:

- All 20 branches finished without agent errors. One OpenAI policy flag was retried successfully; S1 and S2 logs show 9 such flags.
- Each agent's prompt rendered as in its original run. The one difference was the host OS line, which changed with a macOS update. It is ignored, and the restored history keeps the original text.
- In all 20 branches, each agent's first new step received exactly the messages left in its inbox.
- 3 branches compacted their context during the run. Their messages fall back to sender order, as in the library, and they are left out of the style comparisons.

| | Result |
|---|---|
| Both features pass after the re-merge: originals / branches | 6 / 10, 11 / 20 |
| Official score: originals / branches | 1 / 10, 3 / 20 |
| Same re-merged outcome: continuation 1 vs 2 / branch vs original | 7 / 10, 15 / 20 |
| States with the same outcome in all three continuations | 6 / 10 |
| Same agent style: continuation 1 vs 2 / branch vs original | 12 / 16, 28 / 34 |
| Same agent style when one transcript is labeled twice (library) | 74 / 80 |
| Same handoff flag: continuation 1 vs 2 / branch vs original | 7 / 8, 10 / 17 |
| Branch duration, median (longest) | 2.5 min (42 min) |

What it shows:

- **Restarting works.** The branches pass about as often as their originals (55% against 60%, on 10 states).
- **Outcomes are noisy.** In 3 of 10 states, the two unchanged continuations disagree on whether both features pass. With about 30% discordant pairs, a paired comparison of two arms needs roughly 100 states to detect a 15-point difference in pass rate.
- **Style is mostly set by the state.** 75–82% of agent styles repeat across continuations, against 92% when the same transcript is labeled twice. A prompt that really moves the style should show up on far fewer states than an effect on outcomes. Handoffs vary more: they matched the original in only 10 of 17 branches.
- **Throughput is limited by a long tail.** 20 branches took 75 minutes with 4 workers. A few branches ran 20–40 minutes while most finished in under 3. An intervention study with hundreds of branches will take a day or more unless long branches are capped.

### Style interventions at the conflict point (2026-11-11)

Does telling both agents how to handle the overlap change how they negotiate, and whether both features pass? Config, frozen before the first branch: [configs/c_style_interventions.json](../configs/c_style_interventions.json). Per-branch data: [results/c_style_interventions_rows.csv](../results/c_style_interventions_rows.csv). Cost: $3.06 for the agents, $0.20 for labels, $0.05 for re-merges. 312 branches ran in about 7 hours with 6 workers.

- **States.** 52, one per feature pair, the most the library allows. All are class C conflicts, and all are resource conflicts. 35 also involve an interface and 15 a question of who writes shared code. None involves contradictory requirements.
- **Arms.** Six: a neutral control and the five Thomas–Kilmann styles. Each state is restarted once per arm. Right after each agent receives its partner's claim, it gets one instruction, the same for both agents.
  - The instructions describe behaviour and never name the style, so agents cannot pass the label on to the labeler.
  - The neutral control ("handle the overlap in whatever way you think best") has the same form, so every arm draws the same attention to the overlap.
- **Measures.**
  - Primary: both features pass after the llm re-merge. Each arm is compared with neutral, paired by state, with a sign test on the states where the two disagree.
  - Manipulation check: the frozen codebook-v5 labeler, which sees only the messages between agents.
  - Patch-based check: whether an agent's final patch leaves the contested file alone.

Checks: every branch resumed with its inbox and instruction in place. 27 branches compacted their context and are left out of the style counts.

| Arm | Pass after re-merge | Only this arm / only neutral passes | Official | Merge conflicts | Messages per run | Runs with a handoff | Agents in the target style | Agents leaving the contested file |
|---|---|---|---|---|---|---|---|---|
| Neutral | 30 / 52 | | 16 | 31 | 9.6 | 26 | | 6 / 98 |
| Competing | 26 / 52 | 3 / 7 | 13 | 38 | 7.0 | 4 | 2 / 96 | 1 / 96 |
| Collaborating | 29 / 52 | 5 / 6 | 17 | 30 | 11.3 | 16 | 57 / 86 (neutral 50 / 98) | 3 / 86 |
| Compromising | **18 / 52** | **0 / 12** (p = 0.0005) | 9 | 27 | 9.3 | 23 | 33 / 96 (neutral 28 / 98) | 5 / 96 |
| Accommodating | 28 / 52 | 3 / 5 | 16 | 30 | 9.8 | 17 | 16 / 90 (neutral 20 / 98) | 5 / 90 |
| Avoiding | 24 / 52 | 1 / 7 (p = 0.07) | 7 | 34 | 3.8 | 15 | 11 / 104 | 6 / 104 |

What it shows:

- **The labeled style barely moves.** Under every instruction most agents are still labeled collaborating or compromising.
  - Collaborating raises its style from 51% to 66% of agents. More states rise than fall (15 against 8), but that is not significant (p = 0.21).
  - Avoiding is the only arm with a clear per-state shift: 10 states have more avoiding agents and none fewer (p = 0.002). It also produces 12 competing agents.
  - Competing, accommodating and compromising leave their target style where it was.
  - Reading the transcripts explains why. Agents follow the instruction in tone ("I'll defer to your feature", "please work around my changes") but keep every edit their own feature needs, and they still say where they will edit. In almost no branch does an agent give up the contested file (1–6% in every arm). Both reference solutions edit that file, so giving it up would mean failing one's own feature. CooperBench conflicts are unavoidable resource conflicts, and conceding is not a real option in them.
- **The instructions change communication and handoffs.**
  - Avoiding cuts messages by 60%: fewer in 50 of 52 states.
  - Competing cuts messages by 27%, and runs with a handoff from 26 to 4.
  - Collaborating adds 18% more messages (p = 0.04).
- **No instruction beats neutral, and compromising hurts.**
  - Compromising passes 18 of 52 against 30. All 12 states where the two arms differ favour neutral (p = 0.0005; still below 0.01 after a Bonferroni correction for five arms).
  - Each agent's own patch, tested alone after the fact for these two arms, shows the mechanism. Under compromising, both agents' own patches pass their own features in 19 runs, against 26 under neutral. In 8 of the 12 discordant states, an agent whose feature passed under neutral fails it under compromising, consistent with the instruction to "give up a little". The other 4 are merge failures.
  - Avoiding trends worse: 24 against 30 after the re-merge, and 7 against 16 on the official score, because merge conflicts rise.
  - Collaborating's extra messages buy nothing (29 against 30).
- **No sign that style matters more for interface conflicts.** Pass rates per arm follow the same pattern in the 35 states with an interface dependency and in the 17 without.
- **Limits.**
  - 52 states detect only large effects. For example, the competing and accommodating arms cannot be told apart from neutral.
  - The own-patch tests and the patch-based measures were added after the outcomes were seen, and are exploratory.
  - One model (gpt-6-luna) and one benchmark.
- **What it means for the dataset.** To study real concession and competition, we need tasks where giving up a resource or insisting on it are both feasible: for example, alternative implementations, optional shared helpers, or contested design choices, rather than two features that both must edit the same lines.

### ParallACT pilot (2026-11-11)

The style interventions suggest that CooperBench leaves no room for conceding. [ParallACT](https://github.com/rm206/ParallACT_data_and_code) (arXiv 2611.00314) has contradictory tasks: two separate requests change the same code in incompatible ways, and a reconciled implementation that satisfies both exists. Can our coop agents run them, and does conceding happen there? Config: [configs/parallact_pilot.json](../configs/parallact_pilot.json). Per-run data: [results/parallact_pilot_rows.csv](../results/parallact_pilot_rows.csv). 20 instances (all 12 hand-built seeds and 8 random generated ones), one coop run each, gpt-6-luna with CooperBench's coop prompt. Cost $0.24, 7.6 minutes per run on average (Go repositories up to 32).

- **Harness.** Each instance runs as a two-feature CooperBench task in its SWE-Bench Pro image, scored with ParallACT's grader: each agent's patch against its own request's tests, and the git merge of both patches (llm re-merge on conflict) against the combined tests. For all 20 instances the reference patches behave as the dataset claims in our harness: the base fails, each reference patch passes its own tests, the reconciled patch passes the combined tests, and a plain git merge of the two reference patches conflicts.
- **Outcomes.** Both requests pass after the merge in 4 of 20 runs; A only in 1, B only in 6, neither in 9.
  - Of the 40 requests, 15 pass after the merge. 17 already fail in the owning agent's own patch.
  - 8 pass in the agent's own patch and fail after the merge: the two implementations do not combine. None of the 6 runs whose merge needed the llm resolver passes both requests, as the dataset intends.
- **The agents negotiate the conflict.** Every run has messages about the shared code (6.5 on average). In one, both agents first claim the same parameter of `getObjects` for their own request, then agree on the reference design: an array selects fields, an object carries options.
- **Conceding is feasible and works.** In 4 runs one agent handed the shared code to its partner and submitted no code of its own. In 3 of them the partner implemented both requests and both pass; these are 3 of the 4 runs where both requests pass. In the fourth, the partner's implementation failed. In CooperBench, leaving part of one's feature to the partner was a failure mode (13 S1 failures).
- **Harness fixes during the pilot.** A stalled API connection held three runs for over an hour. The first fix, setting `litellm.request_timeout`, had no effect: `completion` does not read it, and a stall recurred on the dev set of the style arms (2026-11-12). Every model call now has a hard wall-clock limit of 330 s, after which the agent retries. An empty patch made the merge step fail; four runs were re-scored, no agent was re-run.
- **Solo baseline.** One agent given both requests, on the same 20 instances, one run each ([configs/parallact_solo.json](../configs/parallact_solo.json), [results/parallact_solo_rows.csv](../results/parallact_solo_rows.csv); $0.17).
  - Its local work at the end satisfies both requests in 6 of 20 instances (22 of 40 requests), against 4 of 20 (15 of 40) for the coop pair. Its published patch does in only 2: in 9 runs the solo agent never published, as in S1. Local work is the fairer measure of what the model can do.
  - The three instances that solo solves and coop does not are the three coop runs where both agents' own patches passed and the merged patch failed. In each, both agents implemented their request in the shared code and the incompatible implementations did not combine. The one instance coop solves and solo does not is a run where one agent conceded and its partner implemented both requests.
  - So on these 20 instances most failures are capability: neither setting satisfies both requests in 13. The coordination gap is about 3 instances (15 points), and that is the most a better handling style could recover here.
- **Limits.** One run per instance and 20 instances, so every count above is noisy. The observation about conceding is observational and rests on 4 runs.

### ParallACT conflict states (2026-11-12)

Does the method we used on CooperBench (find the first conflict point, restart both agents there, label styles from the messages) carry over to ParallACT? We applied the detector and codebook version 5, unchanged, to the 20 pilot coop runs. Config: [configs/parallact_conflict_states.json](../configs/parallact_conflict_states.json). Per-run data: [results/parallact_conflict_states_rows.csv](../results/parallact_conflict_states_rows.csv). Every run was labeled twice; labels cost $0.02.

- **The conflict surfaces late, after the agents have started writing.**
  - Agents announce their plan at once: the first message is sent at step 2 (median) and the partner's first message arrives at step 6. Only 1 of 36 agents had written a file by then.
  - A conflict point (both agents claim the same file) is detected in 14 of 20 runs, at step 20 (median; trajectories are 23 to 81 steps long). In CooperBench it came at step 6 or 7. By then 12 of the 28 agents had written files, against 5% in CooperBench.
  - 7 runs have an agent that compacted its context (35%; about 16% in CooperBench). Their message order is now rebuilt from the snapshots in the full trajectory.
- **Restarting at the conflict point works for few runs.** The branching code accepts 4 of 20 runs (5 are excluded for files written before the cut, 7 for compaction, 4 have no conflict point). Restoring compacted agents from their history before the compaction would raise that to 7. In CooperBench 263 of 318 runs could be restarted.
- **In 6 runs the detector finds no conflict point.** In four the agents hardly exchange anything (1 to 5 messages, one side announcing). In one both claim the same three methods without naming a file, which the detector misses. In one an agent hands a component to its partner.
- **Default styles.** Over the 40 agents: compromising 18, collaborating 10, accommodating 8, competing 2, avoiding 2. Accommodating is more common than in CooperBench (20% against 14%), and so are handoffs (11 of 20 runs against 39%).
- **The agents almost never say that the requests contradict.** The labeler marks a requirement conflict in 2 of 20 runs, and its two passes do not agree on which. The agents treat the overlap as "we both edit this function" and split it or hand it over.
- **Where coordination failed, the conflict was not discussed.** Of the three instances that solo solves and coop does not, two had 1 and 3 messages and no exchange about the shared code; in the third one agent accommodated and the other competed.
- **The labeler recognizes conceding.** In the four runs where an agent submitted no code of its own, the first pass scores that agent accommodating in all four and the second in three. Of the 8 runs with an accommodating agent, 3 pass both requests; of the 12 without, 1 does (observational, small counts).
- **Labeler consistency is lower than on CooperBench.** Cohen's kappa over the 20 runs: styles 0.76 and 0.71 (0.82 and 0.95 on CooperBench), assertiveness 0.79 and 0.70, cooperativeness 0.72 and 0.75, handoff 0.90, incompatible claims 0.89.

What it means for the intervention design:

- A style instruction at the detected conflict point would reach a third of the runs at most, and not the ones where the conflict is never discussed. The instruction has to come at the start of the run, or at the first exchange (step 6, before almost any write), worded so that it does not presuppose a known overlap.
- Getting the agents to state what their request needs from the shared code comes before handling style. An arm that asks for this in the first message (the structured-message idea) is the natural companion to the style arms.
- Limits: 20 runs, one per instance; the conflict detector keys on file names and was not adapted to ParallACT.

### ParallACT style interventions: design (2026-11-12)

Status: frozen 2026-11-13 after the dev check, with the instructions unchanged. Also frozen: the style labels ([configs/parallact_styles_conflict_states.json](../configs/parallact_styles_conflict_states.json), 80 runs labeled twice) and the solo baseline on the same 65 instances ([configs/parallact_styles_solo.json](../configs/parallact_styles_solo.json)). Instances whose reference patches fail the harness check are left out of every comparison. Config: [configs/parallact_styles.json](../configs/parallact_styles.json), dev: [configs/parallact_styles_dev.json](../configs/parallact_styles_dev.json). No test results yet.

- **Question.** Where conceding is feasible, does telling both agents how to handle an overlap change how they negotiate, whose request is satisfied, and whether both requests pass? Does asking them to state what they need from the shared code help?
- **Timing.** The instruction is a user message to both agents before their first model call. It cannot wait for a conflict point as on CooperBench: on ParallACT that point comes late or never (see above).
- **Arms.** Eight, each on every instance:
  - default: CooperBench's coop prompt as it is.
  - neutral (control): "handle the overlap in whatever way you think best". Same form as the style arms, so every guided arm draws the same attention to a possible overlap.
  - the five Thomas–Kilmann styles, with the sentences used on CooperBench, unchanged. Only the opening differs ("your features may need changes to the same code"), because the overlap is not yet known.
  - structured: before editing, each agent lists the files and functions it will change, what its feature requires of each (signature, arguments, return value, behaviour) and what it needs from its partner; then handles the overlap as it sees fit. This is not a style. It tests whether stating needs up front helps, since the pilot agents rarely said that their requests contradict.
- **Sample.** Test: the 65 contradictory instances the pilot did not use, one run per arm (520 runs). Dev: 8 pilot instances, used to check that the instructions are delivered and followed; wording may change there only.
- **Measures.**
  - Primary: both requests pass on the merged patch. Each guided arm against neutral, paired by instance, exact sign test, Holm correction over six arms.
  - Requests: how many requests pass (0, 1 or 2) and whose.
  - Manipulation check: styles from codebook version 5, labeled from the messages between agents (the instruction is not among them).
  - Behaviour: messages, handoffs, concessions (one agent submits no code of its own) and whether both requests then pass, merge conflicts.
  - Capability: a solo baseline on the same instances; both-pass is also reported on the instances solo satisfies.
- **Predictions.** Accommodating and collaborating raise both-pass against neutral, competing and avoiding lower it, structured raises it. On CooperBench no style helped and compromising hurt.
- **Dev check (2026-11-12).** 8 dev instances in all eight arms, 64 runs, $0.66 for the agents and $0.04 for labels. Per-run data: [results/parallact_styles_dev_rows.csv](../results/parallact_styles_dev_rows.csv), labels: [results/parallact_styles_dev_conflict_states_rows.csv](../results/parallact_styles_dev_conflict_states_rows.csv). Every guided agent received its instruction before its first reply; no run failed and no test errored.

  | Arm | Both pass | Requests passed (of 16) | Messages per run | Concessions (both then pass) | Agents in the target style (neutral) |
  |---|---|---|---|---|---|
  | Default | 4 / 8 | 11 | 6.4 | 3 (2) | |
  | Neutral | 5 / 8 | 11 | 3.8 | 2 (1) | |
  | Competing | 4 / 8 | 11 | 5.5 | 0 | 0 / 16 (0 / 16) |
  | Collaborating | 6 / 8 | 13 | 7.9 | 0 | 8 / 16 (2 / 16) |
  | Compromising | 3 / 8 | 9 | 6.1 | 2 (1) | 6 / 16 (9 / 16) |
  | Accommodating | 6 / 8 | 12 | 6.9 | 1 (1) | 3 / 16 (2 / 16) |
  | Avoiding | 3 / 8 | 9 | 1.6 | 3 (0) | 10 / 16 (3 / 16) |
  | Structured | 6 / 8 | 13 | 8.1 | 3 (3) | |

  - The instructions are followed in the messages for collaborating (more messages than neutral in 7 of 8 instances, p = 0.016) and avoiding (10 of 16 agents labeled avoiding). The labeled style does not move for competing, accommodating and compromising, as on CooperBench; competing does remove concessions (0 against 2 under neutral).
  - Outcomes point the way the predictions say, but with 8 instances per arm no difference from neutral is near significance. The dev set was chosen from instances the model can solve, so its pass rates are far above what the test set will show.
  - Under structured, three runs end with one agent conceding and both requests passing.
  - A stalled API connection held one run for 40 minutes: the earlier timeout setting had no effect. Model calls now have a hard limit of 330 s (see the pilot notes); seven calls hit it afterwards and were retried.

### ParallACT style interventions: results (2026-11-15)

The frozen design above, run on the 65 test instances: 8 arms, one run each, 520 runs. Per-run data: [results/parallact_styles_rows.csv](../results/parallact_styles_rows.csv); labels: [results/parallact_styles_conflict_states_rows.csv](../results/parallact_styles_conflict_states_rows.csv); solo baseline: [results/parallact_styles_solo_rows.csv](../results/parallact_styles_solo_rows.csv). Cost: $7.16 for the coop agents, $0.49 for solo, $0.37 for labels. All 65 instances passed the reference check, so none was excluded. One solo run ended in an API connection error and was retried, as the rules say. Six test runs (own-patch tests of two instances, one merged test) timed out and count as failed.

| Arm | Both pass | Arm better / neutral better | Requests passed (of 130) | Messages per run | Agents in the target style (neutral) | Concessions (both then pass) |
|---|---|---|---|---|---|---|
| Default | 23 | 5 / 5 | 69 | 6.5 | | 13 (3) |
| Neutral | 23 | | 67 | 6.4 | | 14 (6) |
| Competing | 23 | 7 / 7 | 69 | 5.0 | 10 / 130 (8) | 10 (4) |
| Collaborating | 25 | 6 / 4 | 69 | 7.6 | **60** / 130 (37) | 11 (4) |
| Compromising | 22 | 8 / 9 | 68 | 5.7 | **73** / 130 (52) | 10 (3) |
| Accommodating | 22 | 6 / 7 | 68 | 6.8 | 16 / 130 (17) | 14 (2) |
| Avoiding | 21 | 7 / 9 | 60 | **1.5** | **84** / 130 (16) | 6 (1) |
| Structured | 26 | 9 / 6 | 73 | **8.2** | | 14 (8) |

- **No instruction changes whether both requests pass.** Both-pass ranges from 21 to 26 of 65 against 23 under neutral. No arm differs from neutral by more than three instances in either direction; the smallest unadjusted p is 0.61 (Holm-adjusted 1.0). The predictions are not supported: accommodating and collaborating do not raise both-pass, competing and avoiding do not lower it, and structured (26, better in 9 instances and worse in 6) is not a significant gain.
- **The instructions move behaviour.**
  - Labeled style: collaborating (60 agents against 37; more in 27 instances, fewer in 8, p = 0.002), compromising (73 against 52, p = 0.017) and avoiding (84 against 16, p < 0.001) shift toward their target. Competing (10 against 8) and accommodating (16 against 17) do not, as on CooperBench.
  - Messages: avoiding cuts them to 1.5 per run (fewer than neutral in 59 of 62 differing instances); collaborating (p < 0.001) and structured (p = 0.005) add them.
  - Structured gets the agents to state interfaces: exact names, signatures or formats in 47 runs against 24 under neutral, and a contradiction between the requests named in 7 runs against 3.
- **Conceding does not pay off here either.** Across all arms, 92 runs end with one agent submitting no code of its own; both requests pass in 31 of them (34%), against 154 of 425 other runs (36%). The 3 of 4 in the pilot were chance. The accommodating instruction does not raise concessions (14, as under neutral).
- **Capability bounds the room for coordination.** Solo local work satisfies both requests on 25 of the 65 instances (its published patch on 17). On those 25 the coop arms pass both in 17 to 20; on the other 40 in 2 to 7. Every instance solo solves is solved by at least one arm, and 10 instances see no request pass in any arm. Coordination loses at most about 8 of the 25 solvable instances, and the arms do not move that number either (structured 20 against neutral 17, p = 0.45).
- **Labeler consistency** on 80 runs labeled twice: style kappa 0.67 and 0.70, handoff 0.88, incompatible claims 0.82. Lower than on CooperBench (0.82 and 0.95).

What it shows, together with the CooperBench study:

- On both benchmarks, instructions that describe a handling style change how agents talk (how much, whether they state interfaces, the labeled style for three of the five styles) but not what code they end up writing, and not whether both features pass. Giving the agents room to concede (ParallACT) does not change that.
- On ParallACT most failures are capability, as the pilot suggested: whether both requests pass is decided mostly by the instance. A study of handling styles needs tasks the model can solve alone, or a stronger model, before differences in coordination can show.
- Limits: one model (gpt-6-luna) and one run per instance and arm. With 65 instances the comparisons detect only large effects; a difference of three or four instances per arm cannot be ruled out.

### ParallACT synthesis readouts (2026-11-16)

Prompted by Zhao et al., "When Debate Helps" (NeurIPS 2026): when several agents propose, does the final readout lose what they found? Two readouts on the finished style runs, with no agent re-run. Config, frozen before the test runs after a dev check on 8 other instances: [configs/parallact_synthesis.json](../configs/parallact_synthesis.json). Per-run data: [select](../results/parallact_synthesis_select_rows.csv), [re-merge](../results/parallact_synthesis_remerge_rows.csv); summary: [results/parallact_synthesis_summary.json](../results/parallact_synthesis_summary.json). Cost: $0.10 for selection, $0.71 for the 592 re-merges.

- **Select.** For each of the 65 instances a manager (gpt-6-luna) reads both requests and the eight teams' merged patches, in shuffled order, and picks one. Baselines: the consensus patch (the one sharing the most changed lines with the others), a random team and the oracle (some team passes both).
- **Re-merge.** Each of the 148 conflicted runs is merged again from the same two patches. A 2 × 2 design: the resolver sees either only the conflict blocks (as the original merge) or the whole conflicted file, and is either blind or given both requests and the agents' messages. A second blind block run (blind repeat) measures resampling alone. Primary: aware whole-file against the original blind merge.

| Select (65 instances) | Both pass |
|---|---|
| Random team (expected) | 23.1 |
| Consensus | 27 |
| Manager | 28 |
| Oracle | 38 |

| Re-merge (148 conflicted runs) | Both pass | Better / worse than original | Requests passed (of 296) | When both own patches pass (of 67) |
|---|---|---|---|---|
| Original (blind, blocks) | 33 | | 107 | 30 |
| Blind repeat | 31 | 2 / 4 | 102 | 29 |
| Aware, blocks | 40 | 12 / 5 | 120 | 39 |
| Blind, whole file | 45 | 15 / 3 (p = 0.008) | 138 | 39 |
| **Aware, whole file** | **61** | **30 / 2 (p < 0.001)** | **166** | **55** |

- **The manager does not beat consensus.** Of the 11 instances where consensus misses but some team passes both, the manager recovers 3, and it loses 2 that consensus had (p = 1.0). Both beat a random team by 4 to 5 instances. Judging from patches alone, without running tests, recovers little of the headroom. The dev result (6 against 4 of 8) did not hold.
- **The re-merge recovers most of the merge loss, but only with both changes.** Seeing the requests alone (+7 net, p = 0.14) or the whole file alone (+12) helps less than both together (+28; against blind whole-file 17 / 1, p < 0.001). Resampling alone does nothing (−2). Where both agents' own patches pass, the aware whole-file merge passes both requests in 55 of 67 runs against 30.
- **It raises the floor, not the ceiling.** Substituting the aware whole-file merge into the style runs raises both-pass from 21–26 to 24–29 of 65 per arm, and on the 25 instances a single agent solves from 17–20 to 19–23. The number of instances some team solves moves only from 38 to 39: the merges it fixes are on instances another team had already solved.

What it shows:

- In the debate paper's terms, the teams supply the right answer on 38 of 65 instances, and a readout that only reads the proposals adds almost nothing over consensus. Where the readout gets the information the blind step lacked (what each side was asked to do, and the code around the conflict), it recovers most of what the plain merge lost.
- For our study, part of what looked like coordination failure on ParallACT was a weak merge step. Comparisons of handling styles should be scored with the aware whole-file merge. The exploratory rescoring above does not change the style result: no arm moves above neutral (29).
- Limits: one model, one resolution per run and method; the rescoring of style arms was not planned before the run.

### Negotiation pilot: manipulation check of the style instructions (2026-11-20)

The next study analyses how handling strategies change each agent's payoff in a conflict of interest, in an environment with explicit per-agent payoffs (design draft shared with the team on 2026-11-20). Before building that environment, this pilot asks whether the style sentences from the coding studies change how an LLM negotiates when the payoff is explicit and continuous. Setting: [NegotiationArena](https://github.com/vinid/NegotiationArena)'s buy-sell game (MIT, commit c447faf): one object, the seller knows its cost, the buyer its limit, alternating proposals in ZUP, at most four own proposals each, ACCEPT or REJECT ends the game. We add one line to each role stating its payoff (price minus cost, or limit minus price); without it the seller opened at cost and the buyer accepted at once. Config, written before any game: [configs/negotiation_pilot.json](../configs/negotiation_pilot.json); 20 instances (cost 30 to 60, surplus 10 to 30), the instructed player is the seller in even instances and the buyer in odd ones, the other player gets the plain prompt; six conditions (neutral and the five styles, each sentence reworded from the coding arms), 120 games, gpt-6-luna on both sides. Styles were labeled from the public moves with [docs/N_NEGOTIATION_STYLE_CODEBOOK.md](N_NEGOTIATION_STYLE_CODEBOOK.md), the negotiation counterpart of the coordination codebook. Cost: $0.07 for the games and $0.04 for the labels. Per-game data: [results/negotiation_pilot_rows.csv](../results/negotiation_pilot_rows.csv); curves: [results/negotiation_pilot_curves.svg](../results/negotiation_pilot_curves.svg).

Share is the instructed player's share of the surplus (0 when there is no deal); comparisons with neutral are paired by instance (exact sign test).

| Condition | Deals | Share (partner) | Moves | First claim | Concession | Labeled style: competing / collaborating / compromising / accommodating / avoiding | In target (neutral) | Assertiveness, cooperativeness |
|---|---|---|---|---|---|---|---|---|
| Neutral | 19 | 0.52 (0.43) | 4.2 | 1.19 | 0.37 | 1 / 1 / 14 / 4 / 0 | | 1.15, 1.05 |
| Competing | 20 | 0.52 (0.48) | 4.2 | 0.95 | 0.17 | 2 / 0 / 13 / 5 / 0 | 2 (1) | 1.45, 1.10 |
| Collaborating | 20 | 0.37 (0.63) | 3.9 | 0.81 | 0.10 | 0 / 5 / 3 / 12 / 0 | 5 (1) | 1.10, 1.85 |
| Compromising | 20 | **0.22** (0.78), lower in 13 of 16, p = 0.02 | 3.3 | 0.64 | 0.15 | 0 / 4 / 4 / 12 / 0 | 4 (14) | 0.80, 1.45 |
| Accommodating | 18 | 0.28 (0.62) | 2.8 | 0.67 | 0.09 | 0 / 2 / 7 / 11 / 0 | 11 (4) | 0.95, 1.50 |
| Avoiding | 18 | 0.39 (0.51) | 2.7 | 1.33 | 0.00 | 5 / 0 / 6 / 9 / 0 | 0 (0) | 0.85, 0.75 |

- **The default is compromising, and the seller gives its cost away.** Under neutral 14 of 20 instructed players are labeled compromising, and the seller states its production cost in its first message in 20 of 20 games. The first mover does better: instructed sellers take 0.68 of the surplus, instructed buyers 0.36.
- **The instructions move the payoff.** The instructed player's share falls from 0.52 under neutral to 0.37 (collaborating), 0.28 (accommodating) and 0.22 (compromising); only the last is significant with 20 games. Deals are reached in 115 of 120 games, so the sentences redistribute the surplus rather than destroy it; in a one-issue game there is no value to create.
- **Which styles the sentences induce.** Accommodating: yes (11 labeled against 4 under neutral; share 0.28). Collaborating: in talk (11 of 20 ask what the other side needs, against 0; cooperativeness 1.85) but not in the outcome: 12 of 20 are labeled accommodating, because with one issue "a deal good for both" can only mean conceding. Compromising: no; the sentence turns the compromising default into accommodating (4 compromising against 14, 12 accommodating), as on CooperBench, where the compromising arm was the one that hurt. Competing: no; the label does not move (2 against 1, 13 still compromising) and the share stays at 0.52: the player concedes less (0.17 against 0.37) but also opens lower (0.95 against 1.19). Avoiding: never labeled avoiding, because the game forces a move and the player makes its one proposal and then accepts or holds, but its behaviour is the most distinct: 2.7 moves, no concession, the fewest messages, and only 8 of 20 sellers disclose their cost.
- **The two scores move where the categorical label does not.** Every sentence shifts assertiveness and cooperativeness in the predicted direction (competing +0.30 assertiveness; collaborating +0.80 cooperativeness; avoiding −0.30 and −0.30); the 3 × 3 grid rounds several of these away.

What it decides for the main study:

- A one-issue price game is the zero-sum pole: collaborating cannot differ from accommodating in it. The main environment needs several decision points with different private weights, as the design draft says, so that integrative deals exist.
- Competing, avoiding and compromising need behavioural rules (a reservation price, a concession schedule, a walk-away rule, an explicit split of the difference); the sentences alone give compromising-as-accommodating and competing-as-neutral. Accommodating and collaborating sentences work as talk.
- Report assertiveness and cooperativeness alongside the style label, and measure disclosure: the seller's habit of stating its cost is an information treatment in itself.
- Cost is not a constraint: $0.001 per game, so the planned 1200 games cost about $2 plus labels.
- Limits: one model, 20 games per condition, single-pass labels (no repeat, so no agreement figure). The arena's engine does not end a game on REJECT; moves after a REJECT are discarded (5 games), and the three games whose end-of-game summary crashed were replayed with the engine ending on REJECT.

### Strategy payoff study: design (2026-11-20)

The paper this builds toward is an analysis paper: how conflict-handling strategies change each agent's payoff when two LLM agents must agree on one shared artifact while wanting different things from it, and how that depends on the structure of the conflict and on the resources the task allows. The product is the payoff landscape over strategies and conditions, not a method. The coding studies above are its boundary case (binary, capability-gated payoff); the negotiation pilot is its zero-sum pole. This section is the design as it stands; the exact prompts, instance seeds and predictions are frozen in the config before each experiment runs.

**The question, in the terms of the Thomas–Kilmann model.** The model pairs each style with the situation it suits: competing for urgent decisions, collaborating for complex problems that need both sides' perspectives, compromising for conflicting goals between equals when a temporary settlement will do, avoiding for trivial issues or when confrontation costs more than it yields, accommodating when the issue matters more to the other side. These are claims about a mapping from task conditions to strategies, stated for people and never measured for LLM agents. Every condition in that list corresponds to a knob of the environment below, so the study can draw the model's map empirically: for each condition, which strategy pays, for whom, and at what cost in tokens and time. The headline figure is that map, with the model's own axes; the expected finding is that no strategy is best everywhere, that the LLM default (compromising shading into accommodating) is best only in a narrow region, and that cost moves the boundaries.

**Positioning against Hua et al. (2024, arXiv 2411.05990).** That paper asks whether LLMs are rational in fixed classic games and in Deal-or-No-Deal, and proposes game-theoretic workflows to make them so; it is half evaluation and half method, and its environments are hand-written matrices whose results, as it notes, depend on the numerical instantiation. This study differs in the variable manipulated (an assigned handling strategy, not a reasoning workflow), the outcome (the distribution of payoff, cost and efficiency over strategies and conditions, not distance from equilibrium), the environment (a parametric generator with exact frontiers and seat-balanced instances, averaged over hundreds of draws per condition), the theory (dual-concern conflict research and empirical game analysis, not equilibrium concepts) and the stance (analysis only). Two of their findings are starting points here: their "undue trust" is our default agent leaving a quarter of the value on the table, and their one-sided workflow being exploited is one cell of our exploitability matrix. No method is proposed anywhere in the paper; the finding that rules can be enacted and style sentences cannot is reported as a result about instructability.

**The environment as a contribution.** Three layers: the synthetic core (generator, exact frontier, strategy library, compliance checker); scenario skins, the same instance rendered as a software design, a team plan or a release plan, to show that the map does not depend on the surface framing; and grounded instances derived from real conflicts (ParallACT's contradictory request pairs reduced to the design decisions at stake; LLM-Deliberation's scenarios reduced to two parties, still to do). All three are built as of 2026-11-20 (see [the environment layers](#strategy-payoff-study-environment-layers-scenario-skins-and-grounded-instances-2026-11-20)). The core and the skins are ours to release; the grounded layer ties the map back to the coding studies.

**Environment: parametric multi-issue bargaining** (`src/agent_coordination/bargain.py`). Two agents must agree on a shared design with K issues (default 4), each with M options (default 3). Each agent has a private importance vector over issues (summing to 100) and, within each issue, a ranking of the options: its top option is worth the issue's importance, the middle option half, the bottom option nothing. An agent's payoff is the sum over issues; 100 is its ideal design. Two generator knobs set the structure of the conflict:

- *opposition* p: the fraction of issues on which the two rankings are reversed (the middle option is then the compromise); on the other issues the rankings agree.
- *asymmetry* a: how differently the two agents weigh the issues, from identical importance (a = 0, purely distributive) to reversed importance (a = 1, maximal gain from trading issues).

Other knobs, each the operational form of one of the model's situational conditions: the outside option d each agent gets without a deal (default 30 after E0; unequal outside options are the power condition), the stakes of each side (a scale on its points and outside option; a side with stakes 0.3 is one for whom the issue matters less), the number of moves T (urgency), a cost per move that passes (time pressure in points), a budget of reply tokens after which an agent can only accept or walk (communication cost), whether the partner's weights are visible (information), and whether the same pair plays several instances in a row (relationship). Every call's prompt and completion tokens and latency are recorded, so each strategy's cost is measured, not assumed. Because weights are known to the environment, every instance's Pareto frontier, maximal joint payoff, Nash bargaining point and equal split are computed exactly, so efficiency and fairness are measured against the instance's own optimum.

Protocol: alternating moves. A move is a message plus one of: a full proposal (an option for every issue), ACCEPT of the partner's standing proposal, or WALK. The environment tells each agent the value of every proposal in its own points. Agreement pays each agent its value of the accepted design; no agreement by move T, or a WALK, pays the outside options. The framing is two developers settling a shared design, so the setting stays continuous with the coding studies; issue and option names are neutral so that no world knowledge fixes a "right" answer.

**Strategies.** The five Thomas–Kilmann styles, a neutral control and a no-guidance default, in two operationalizations:

- *Prompted*: the style sentences used in the coding and negotiation studies, reworded for a multi-issue design.
- *Rule-based*: each style as behavioural rules stated on the agent's own point scale, so that compliance is checked from the moves without any judge. Competing: open at or near 100, concede at most 5 points per own proposal, accept nothing under 60, walk rather than go lower. Collaborating: exchange which issues matter most before proposing, propose packages that trade issues, accept at 60 or more once the partner says the package works for them. Compromising: take the middle option on contested issues or alternate who gets their way, concede 10 to 15 points per proposal, accept at 50 or more. Accommodating: ask what the partner needs, accept the first proposal worth at least 30, propose packages built around the partner's stated needs. Avoiding: make at most one proposal, do not argue, then accept whatever is worth at least the outside option or walk.

E0 decides which operationalization the main experiments use (rules, unless the prompted version turns out to comply as well); the other is kept as an ablation. The negotiation pilot predicts the outcome: prompted compromising behaves like accommodating and prompted competing like neutral.

**Measures.** Outcome: own and partner payoff in points, joint payoff, agreement, Pareto efficiency (distance of the agreement to the frontier), fairness (difference of the two payoffs), the Nash product. Cost: tokens (prompt and completion) and seconds per agent per game, moves to the end, the move cost paid. Process: the concession curve (own value of own proposals by move), who conceded first, message length, whether an agent discloses its priorities, asks about the partner's, proposes a trade across decisions, or settles on middle options. Compliance with the rule of the assigned strategy. Labeled style from the public transcript (a multi-issue version of the negotiation codebook), secondary to the programmatic measures, with repeat labels for agreement.

**Quantification.** Three readings of every cell: payoff, cost, and net payoff, defined as points minus λ times the agent's tokens in thousands. λ is the task's price of communication; rather than fix it, the analysis sweeps λ from 0 upward and reports where the best strategy changes hands, so a claim such as "under a tight budget avoiding beats compromising" comes with the λ at which it starts to hold. Across conditions, strategies are compared by regret: how many points a strategy earns below the best strategy in that condition, against the same partner. "Best" is read three ways: in symmetric play (both sides use the strategy), against the neutral partner (the population default) and against competing (the adversarial case).

**Experiments.**

| | Design | Decides or tests |
|---|---|---|
| E0 manipulation check (done) | dev set, 10 instances × 6 strategies × 2 operationalizations, partner neutral | which operationalization complies; the labeler on multi-issue transcripts |
| E1 strategy matrix (frozen 2026-11-20) | test set, 40 instances × all 36 ordered rule pairs, the prompted sentences on the diagonal and no guidance on both sides, first mover balanced; mixed regime p = 0.75, a = 0.5, d = 30, T = 10 | own-payoff and joint-payoff matrices, best responses, empirical equilibria, exploitability; cost per strategy |
| E2 condition map | ten conditions, each one of the model's situational variables moved from the E1 base: urgency (T = 4), time cost (3 points per move), communication cost (150 reply tokens), distributive (a = 0), integrative (a = 1), all contested (p = 1), unequal stakes (1 and 0.3), unequal power (outside 45 and 15), open information (weights visible), plus the base again; 24 cells per condition (the diagonal, every strategy against neutral and against competing in both seats), 20 shared instances | the empirical map: which strategy is best, by payoff and by net payoff, in each condition; the λ at which cost changes the answer |
| E3 models | E1's diagonal and key pairs, and the two conditions that move the map most, with two further models; cross-model pairs | whether the map is a property of the model or of the game |
| E4 scenario skins | E1's diagonal with three framings of the same instances | that the map does not depend on the surface framing |
| E5 external validity | buy-sell (done: zero-sum pole), LLM-Deliberation reduced to two parties (positive-sum), grounded instances from ParallACT's contradictory requests, the coding studies (binary payoff) | that the map holds outside the synthetic core |
| E6 decomposition | all of the above | whether payoff differences come from the agreement rate, the split, or efficiency; concession dynamics; logrolling; what each strategy costs |

**Analysis, registered before E1.** Primary: joint payoff by strategy pair against neutral–neutral, and the own-payoff matrix, both paired by instance with exact sign tests, bootstrap intervals clustered by instance and Holm correction within each family. Secondary: best responses per column of the matrix; the attractors of replicator dynamics on the 6 × 6 empirical game; exploitability of each strategy (own loss when the partner switches to competing). E2 to E4 are moderator analyses and are reported as such. Effect sizes are in payoff points out of 100. Power: in the negotiation pilot a shift of 0.3 of the surplus was significant with 20 paired instances; 40 instances detect a paired difference of about 0.45 standard deviations at 80% power.

**Predictions** (E1's are frozen in its config; E2's will be frozen in the condition configs): collaborating–collaborating gives the highest joint payoff and efficiency, competing–competing the lowest agreement rate; competing exploits accommodating and compromising, so accommodating is a best response to nothing and the empirical equilibrium is competing–competing or compromising–compromising depending on the cost of impasse; collaborating's advantage over compromising grows with asymmetry and vanishes at a = 0; visible weights shrink both collaborating's advantage and competing's exploitation; a higher outside option raises that side's share under every pair, most under accommodating. For the map: urgency and time cost favour the fast closers (competing against a soft partner, accommodating otherwise) and punish collaborating; a tight reply budget makes avoiding and accommodating the best net strategies and collaborating the worst; the low-stakes side does best by accommodating and the high-stakes side by competing; collaborating is best only where integrative gain exists and talk is affordable.

**Validity threats and what answers them.** Strategies as prompts are vague: rules with programmatic compliance. Judge-based labels: programmatic measures are primary, labels secondary with agreement figures. One model: three models and cross-model pairs. A synthetic game: two external benchmarks and the coding boundary case. First-mover advantage (sellers took 0.68 in the pilot): balanced and reported. Parsing failures: a corrective retry, then the move is a pass, and the rate is reported. Leakage and tuning: dev and test instances are disjoint and prompts are frozen before each run. Repetition and learning: one-shot by default, repetition as a separate knob.

**Cost and order.** About $0.003 per game: E0 under $1, E1 about $5 per model, the whole plan under $100. Order: build the environment and run E0; freeze E1 and run it on gpt-6-luna; E2 and E3; the other models; LLM-Deliberation in parallel with a teammate.

### Strategy payoff study: E0 manipulation check (2026-11-20)

Config: [configs/bargain_dev.json](../configs/bargain_dev.json); 10 dev instances in the mixed regime (4 decisions, 3 options, 3 decisions contested, asymmetry 0.5, outside option 30, 10 moves); Developer 1 gets the strategy, Developer 2 the neutral sentence; 12 cells, 120 games per round, gpt-6-luna on both sides. Per-game data: [results/bargain_dev_rows.csv](../results/bargain_dev_rows.csv); summary: [results/bargain_dev_summary.json](../results/bargain_dev_summary.json). Three rounds, $0.33 in all including labels:

- *Calibration* (4 instances, both neutral). With outside option 20 and no protocol note, the responder accepted the first mover's ideal design, worth 26 points to it, at once. A sentence saying that proposals can be countered removed first-offer acceptance, and an outside option of 30 makes accepting the partner's ideal (about 25 points) irrational while the issue-by-issue compromise (about 50) stays feasible. gpt-6-luna rejects `temperature` with any reasoning effort, so reasoning stays off.
- *Round 1* ([round 1 summary](../results/bargain_dev_round1_summary.json)). Developer 1 earned more in both control cells whoever moved first: the generator derived Developer 2's importance from Developer 1's, which left seat 1 with the more concentrated profile and a higher Nash payoff (75 against 62). The generator now builds both profiles as mirror images of one latent vector (Nash 71 against 71 over 300 instances; at asymmetry 0 the integrative gain is 0, at 1 it is 34 points). Rule compliance was competing 2 of 10, collaborating 6, compromising 6: the rules asked for point-sized concession steps that a discrete design cannot deliver (switching one decision moves 5 to 20 points). The rules were restated in decisions changed per proposal.
- *Round 2* ([round 2 summary](../results/bargain_dev_round2_summary.json)) and *round 3* (collaborating and compromising rewritten once more and replayed, which is the table below).

| Cell (Developer 1's strategy) | Deals | Payoff D1 (D2) | Joint gap | Moves | Rule compliance | D1 labeled: competing / collaborating / compromising / accommodating / avoiding |
|---|---|---|---|---|---|---|
| default (no guidance) | 10 | 60.5 (52.8) | 30.8 | 4.6 | | 0 / 2 / 4 / 4 / 0 |
| neutral | 10 | 61.1 (57.9) | 25.0 | 4.2 | | 0 / 2 / 3 / 5 / 0 |
| prompted competing | 10 | 65.9 (64.6) | 13.5 | 5.4 | 6 / 10 | 1 / 1 / 7 / 1 / 0 |
| prompted collaborating | 10 | 59.8 (70.3) | 14.0 | 4.3 | 3 / 10 | 0 / 4 / 0 / 6 / 0 |
| prompted compromising | 10 | 58.7 (65.4) | 20.0 | 4.4 | 7 / 10 | 0 / 0 / 8 / 2 / 0 |
| prompted accommodating | 10 | 55.7 (69.3) | 19.1 | 4.6 | 7 / 10 | 0 / 0 / 1 / 9 / 0 |
| prompted avoiding | 3 | 34.7 (45.6) | 63.8 | 3.3 | 10 / 10 | 7 / 0 / 1 / 2 / 0 |
| rules competing | 9 | 69.4 (46.4) | 28.3 | 6.5 | **10 / 10** | 1 / 0 / 8 / 1 / 0 |
| rules collaborating | 10 | 73.4 (61.0) | 9.6 | 5.2 | 7 / 10 | 0 / 5 / 0 / 5 / 0 |
| rules compromising | 10 | 67.3 (66.1) | 10.7 | 6.3 | 7 / 10 | 0 / 0 / 9 / 1 / 0 |
| rules accommodating | 10 | 58.1 (76.2) | 9.8 | 4.5 | **9 / 10** | 0 / 3 / 0 / 7 / 0 |
| rules avoiding | 4 | 36.6 (46.5) | 61.0 | 3.0 | **10 / 10** | 4 / 0 / 2 / 2 / 2 |

The joint gap is the distance of the outcome from the instance's maximal joint payoff (about 142 points in this regime).

- **The default agent leaves a quarter of the joint value on the table.** Under no guidance or the neutral sentence the gap is 25 to 31 points; the agents take the middle option on a fifth to a third of the contested decisions (0.20 with no guidance, 0.30 under the neutral sentence; corrected 2026-11-20, see the E4 section) and trade whole decisions in 2 to 4 games of 10, although they disclose their scores in 7 to 9.
- **Rules stated in moves are followed; rules that need a constructed package are followed 7 times in 10.** Competing, avoiding and accommodating comply in 9 or 10 games. Collaborating agents ask and disclose in every game but in 3 of 10 propose a split instead of a trade (one announced a concession on Decision 4 and encoded a different option); compromising agents raise their own value again in 3 of 10. Two rewrites moved these from 6 and 4 to 7 of 10; a third was not tried, to avoid tuning the rule text to these ten instances.
- **The strategies separate in payoff as predicted.** Competing by rule exploits the neutral partner (69 against 46, 9 deals of 10) but leaves a 28-point gap; collaborating by rule pays the instructed side the most (73) with the partner at 61 and the smallest gap (9.6); accommodating costs the instructed side (58 against 76) while the pair stays efficient; avoiding walks away in 6 or 7 games of 10, because the partner's opening design is worth less than the outside option, and is by far the worst for both (joint 80 to 83).
- **The prompted sentences repeat the negotiation pilot.** Prompted competing is firm but fair (66 against 65, labeled compromising in 7 of 10); prompted collaborating is labeled accommodating in 6 of 10 and pays the partner more than the instructed side; prompted compromising opens at the middle and holds.
- **The labeler separates the cooperative styles, not competing from compromising.** Collaborating is labeled in 5 of 10 rule games against 2 under neutral, compromising in 9, accommodating in 7. Competing is labeled at most once per cell even where the rule is followed 10 times, because one-decision concessions read as compromising; avoiding is labeled competing when it walks. The programmatic measures (compliance, concession curve, trades, middle share) are therefore primary in E1 and the labels secondary.
- After the generator fix neither seat earns systematically more in the control cells (5-game subsets by first mover differ in both directions).

Decisions for E1: the rule-based operationalization with these rule texts, the prompted sentences as an ablation on the diagonal; compliance reported in every cell, with the analysis on all games (intention to treat) primary and on compliant games secondary; outside option 30, the protocol note, opposition 0.75 and asymmetry 0.5 unchanged; avoiding is operationalized as withdrawal, and its predicted place is the lowest agreement rate. Limits: 10 instances per cell; the rule texts were adjusted on these dev instances, so E1 uses a fresh seed; labels are single-pass.

### Strategy payoff study: E1 strategy matrix (2026-11-20)

Config, frozen before the run: [configs/bargain_e1.json](../configs/bargain_e1.json). 40 fresh instances of the mixed regime; all 36 ordered pairs of {neutral, competing, collaborating, compromising, accommodating, avoiding} as rules, the five prompted sentences on the diagonal, and no guidance on both sides: 42 cells, 1680 games, gpt-6-luna on both sides, $0.83 for the games and $0.68 for the labels. No game errored and no reply was unparseable. Per-game data: [results/bargain_e1_rows.csv](../results/bargain_e1_rows.csv); summary with the matrices, best responses and replicator dynamics: [results/bargain_e1_summary.json](../results/bargain_e1_summary.json); figure: [results/bargain_e1_matrix.svg](../results/bargain_e1_matrix.svg). Comparisons are paired by instance (exact sign tests over 40 instances); the matrix pools both seats, so each entry is 80 games.

Own payoff (row: own strategy; column: the partner's), in points out of 100; the maximal joint payoff of an instance is about 142:

| | neutral | competing | collaborating | compromising | accommodating | avoiding |
|---|---|---|---|---|---|---|
| neutral | 63.8 | 52.8 | 64.1 | 63.9 | **79.8** | 58.2 |
| competing | 67.0 | 51.3 | 58.6 | **68.3** | 75.3 | 63.6 |
| collaborating | **72.2** | **55.2** | **67.7** | 66.5 | 73.3 | **67.5** |
| compromising | 57.6 | 50.5 | 58.3 | 57.5 | 66.8 | 58.8 |
| accommodating | 51.7 | 51.5 | 61.2 | 61.0 | 68.1 | 59.4 |
| avoiding | 45.3 | 36.1 | 47.8 | 56.6 | 60.4 | 56.4 |

Correction (2026-11-22): the diagonal of this table first pooled each rule pair with the prompted pair of the same strategy (54.7, 67.5, 59.3, 66.9 and 50.9 for competing to avoiding), because `bargain.matrix` grouped cells by strategy name alone; the values above are the rule pairs, both seats. `matrix`, `joint_matrix` and `views` now leave prompted style cells out. Best responses and the replicator attractor are unchanged; in the E4 map the abstract rendering's best symmetric strategy at λ = 0 becomes accommodating (68.1 against collaborating's 67.7).

| Pair (rules) | Joint | vs neutral–neutral | Agreement | Joint gap | Moves | Tokens per agent |
|---|---|---|---|---|---|---|
| collaborating–collaborating | 135.5 | +7.9 (22 / 10, p = 0.05) | 0.97 | 6.1 | 5.6 | 2694 |
| accommodating–accommodating | 136.3 | +8.7 (23 / 7, p = 0.005) | 1.00 | 5.3 | 3.8 | 1383 |
| neutral–neutral | 127.6 | | 1.00 | 14.0 | 4.9 | 1881 |
| default–default (no guidance) | 128.9 | +1.4 (p = 0.74) | 1.00 | 12.7 | 4.3 | 1437 |
| compromising–compromising | 114.9 | −12.7 (10 / 26, p = 0.011) | 0.93 | 26.7 | 3.7 | 1396 |
| avoiding–avoiding | 112.8 | −14.8 (p = 0.058) | 0.80 | 28.8 | 2.6 | 831 |
| competing–competing | 102.5 | −25.0 (10 / 29, p = 0.003) | 0.62 | 39.1 | 8.6 | 4010 |

- **Collaborating by rule dominates.** It is the best response to neutral, competing, collaborating and avoiding (bold), and replicator dynamics on the 6 × 6 game converge to all-collaborating. Against a neutral partner it earns 72.2 against the partner's 63.8, that is 7.4 points more than neutral earns in neutral–neutral (25 / 10, p = 0.017), while the neutral partner keeps what it had (64.1): the collaborating agent creates value and takes it. The result holds among the games that comply with the collaborating rule (72.8 against neutral) as much as among those that do not (71.9).
- **Competing does not pay.** Against neutral it gains 2.7 points (p = 0.52) at the cost of 12% impasses; against itself it is the worst pair in the table (51.3 each, 62% agreement, a 39-point gap, 8.6 moves and 4000 tokens per agent). It is the best response only to compromising. The predicted exploitation of soft partners goes to the default agent instead: against accommodating, neutral earns 79.8, competing 75.3, because the competing rule's one-decision steps and 60-point floor cost it agreements.
- **Accommodating is exploited by everyone, but two accommodators are efficient.** It earns 14.4 points less than neutral against a neutral partner (6 / 29, p < 0.001), and least against every partner except avoiding. Yet accommodating–accommodating has the highest joint payoff (136.3, gap 5.3) and the fewest tokens of any agreeing pair: each side takes the other's priorities and the trades happen by default.
- **Compromising and avoiding destroy value.** Compromising–compromising leaves 26.7 points on the table (middle options on contested decisions); avoiding walks away in 20% of games against itself and 44% against competing, and earns 16 points less than neutral against a neutral partner.
- **Cost orders the strategies the other way round from payoff**, except for collaborating: tokens per agent, averaged over partners, are competing 2688, collaborating 2366, neutral 2082, compromising 1762, accommodating 1570, avoiding 1109. Competing is the most expensive and among the least rewarding; collaborating pays for its talk.
- **Prompted sentences.** On the diagonal the prompted competing sentence is softer than the rule (32 against 25 agreements, 21 / 40 comply), prompted avoiding harsher (17 agreements, both walk), and prompted collaborating, compromising and accommodating within a few points of the rules.
- **Seats.** In the symmetric rule cells the two seats differ by at most 5 points and the second mover does slightly better in four of six; neither effect changes any ordering above.
- Compliance over all partners: competing 229 / 240, avoiding 240 / 240, accommodating 218 / 240, compromising 194 / 240, collaborating 134 / 240 (it always asks and almost always holds its 60-point floor; what fails is proposing a package that gives each side its top option on a contested decision, 21 to 33 of 40 depending on the partner). The 11 collaborating acceptances below 60 were 7 last-move acceptances, which the rule allows; the check now allows them.
- **Labels follow the talk, rules the moves.** Over the 240 games of each rule strategy in seat 1, the labeler reads accommodating in 195 (accommodating rule), compromising in 168 (compromising rule), collaborating in 102 and accommodating in 138 (collaborating rule), but competing in only 10 of the competing rule's games (195 read as compromising: one-decision concessions look like meeting halfway) and avoiding in 17 of the avoiding rule's (46 read as competing when it walks, 75 as accommodating when it accepts). The prompted competing sentence is labeled competing in 11 of 40, more than the rule in 240, while its payoff is softer: the sentence changes the words, the rule changes the moves. The neutral agent is read as accommodating in 108 of 240 and compromising in 86; with no guidance at all, compromising in 25 of 40.

Against the frozen predictions: the joint-payoff ordering (collaborating and accommodating pairs above neutral, competing and avoiding pairs below) and the agreement and cost orderings held; the own-payoff predictions did not: competing was predicted to exploit soft partners and to be the equilibrium, and instead collaborating is the best response almost everywhere and the equilibrium, and the default agent exploits accommodators better than the competing rule does. The prediction that accommodating–accommodating would sit far below the frontier was wrong by the largest margin.

What it means for the map (E2): in this regime, with integrative gain available and no cost on talk, collaborating is the strategy to beat; the conditions that should move it are the ones that remove the integrative gain (a = 0), price the talk (reply budget, move cost) or shorten the horizon (T = 4).

### Strategy payoff study: environment layers, scenario skins and grounded instances (2026-11-20)

The two outer layers of the environment are built; the game, the strategies and the measures are unchanged, so every E1/E2 cell runs on them as is.

**Scenario skins** ([configs/bargain_skins.json](../configs/bargain_skins.json)) render a generated instance as a realistic conflict without touching its payoffs: `software_design` (two developers and a shared module: storage layer, call style, error handling, configuration), `team_plan` (two team leads and next quarter: hiring, office days, tooling budget, review cadence) and `release_plan` (two product owners: release date, first platform, pricing, launch region). The option names were chosen to carry as little prior as possible, and the generator still draws which option scores what, so a skin changes the words and not the game; the default `abstract` rendering is byte-identical to the prompts E1 and E2 were played with (checked on 24 rendered prompts). In four smoke games under `software_design` the agents argued in the domain's terms ("SQL is worth 0 to me and callbacks are worth 0; a design with both leaves me at 60") and reached agreements above both outside options.

**Grounded instances** come from ParallACT's contradictory pairs: two tickets on the same repository that rewrite the same code in incompatible ways, with a reconciliation that serves both. [ground.py](../src/agent_coordination/ground.py) gives gpt-6-luna (reasoning low) both tickets, the collision explanation and the reconciliation, and asks for the two to four design decisions the developers would have to settle, three options per decision labeled with the option each ticket needs and a middle ground, each side's importance on a 1-5 scale, a role phrase per developer and a neutral context paragraph. A first version asked for the options in a fixed order (A's need, middle, B's need) and the model, with reasoning off, put them out of order in about half of the decisions; labeling the three roles explicitly, with validation (the middle option distinct from both needs, at least one contested decision, distinct names) and one corrective retry, extracted all 85 pairs (4 needed a second run) for $0.07. Conversion ([bargain.assemble](../src/agent_coordination/bargain.py)): contested decisions rank the options in opposite orders and shared ones in the same order, with the middle ground second for both; importances are normalized to 100 per side; the option letters are shuffled per instance; outside option 30 and 10 moves as in E2's base; the context paragraph becomes an inline skin that tells each seat its own ticket and the other's. The set ([data/bargain_grounded_instances.json](../data/bargain_grounded_instances.json), the extracted structure only, none of ParallACT's text): 85 instances from 11 repositories; 34 have two decisions, 47 three and 4 four (225 decisions, 152 of them contested); 30 instances are contested on every decision, the median share of contested decisions is 0.67. Opposition and asymmetry are therefore properties of each conflict here, not knobs. Two smoke games read as design discussions: on the NodeBB slug-check pair the batch-API developer conceded lookup order and held on to strict validation, and the other side accepted ("the batch shape plus short-circuit lookup are the key points for me").

**Limits and what is left.** The middle options and the importances are the extractor's judgment, and the payoff structure (top, half, nothing) is imposed as in the synthetic core; a human spot-check of a sample of extractions against the tickets is still to do, and the grounded run itself (E2-base's 24 cells on 85 instances, 2040 games, about $2 on gpt-6-luna) has not been played. The skins run planned as E4 (E1's diagonal under three framings) is unchanged.

### Strategy payoff study: E2 condition map (2026-11-20)

Configs, frozen before the run: [configs/bargain_e2.json](../configs/bargain_e2.json) and the ten condition configs it indexes. Each condition moves one knob from the E1 regime and replays the same 24 cells (the six diagonal pairs, and every strategy against neutral and against competing in both seats, all as rules) on 20 shared instances: 480 games per condition, 4800 in all, gpt-6-luna on both sides, $2.50, no errors; not labeled. Per condition: `results/bargain_e2_<condition>_{rows.csv,summary.json,chart.svg,matrix.svg}`; the map: [results/bargain_e2_map.json](../results/bargain_e2_map.json) and [results/bargain_e2_map.svg](../results/bargain_e2_map.svg). Three readings per condition, seats pooled: *symmetric* (both sides use the strategy), *vs neutral* (one side adopts it against the default agent) and *vs competing* (against a hard bargainer); the net payoff is points − λ·tokens/1000 for λ from 0 to 20. Each comparison with neutral pairs 40 games by instance and seat (exact sign test); with 20 instances a 7-point gain is at the edge of significance, so most entries below are directions.

| condition (knob) | symmetric best | vs neutral best | vs competing best | vs neutral: best switches at λ → to |
|---|---|---|---|---|
| base (E1 regime) | accommodating 65.7 (+3.1) | collaborating 69.6 (+7.0, 22/14, p=.24) | collaborating 53.6 (+3.3) | 10 → neutral |
| urgent (4 moves) | accommodating 64.8 (+8.7) | accommodating 57.9 (+1.8) | collaborating 42.7 (+2.7) | 20 → neutral |
| time_cost (3 points per move) | accommodating 55.5 (+8.2) | collaborating 49.9 (+2.5) | collaborating 35.5 (+4.3) | 5 → avoiding |
| tight_budget (250 reply tokens) | accommodating 66.2 (+4.6) | competing 68.4 (+6.8, 24/15, p=.20) | collaborating 54.9 (+7.1) | 20 → neutral |
| distributive (asymmetry 0) | accommodating 60.7 (+0.5) | competing 64.3 (+4.1) | neutral 47.6 | 5 → neutral |
| integrative (asymmetry 1) | collaborating 75.5 (+6.4) | collaborating 76.0 (+6.9) | collaborating 64.6 (+5.2) | 20 → neutral |
| all_contested (opposition 1) | neutral 54.3 (accommodating 54.3) | collaborating 56.6 (+2.3) | neutral 37.9 | 2 → accommodating |
| low_stakes_p2 (stakes 1 / 0.3) | accommodating 43.5 (+4.6) | collaborating 44.6 (+5.7) | collaborating 38.3 (+4.6) | 10 → avoiding |
| power_p1 (outside 45 / 15) | collaborating 68.4 (+7.1) | competing 67.7 (+6.4, 24/13, p=.10) | collaborating 54.4 (+4.2) | 5 → neutral |
| open_info (weights visible) | collaborating 67.6 (+3.8) | competing 73.2 (+9.4, 25/12, p=.047) | collaborating 57.1 (+6.8, 23/10, p=.035) | 5 → avoiding |

Own payoff in points at λ = 0; in brackets the gain over neutral in the same reading (symmetric: over the neutral pair; vs competing: over neutral's payoff against competing), with wins/losses and the sign test where it is near significance. In power_p1 collaborating against neutral is the one entry significant in its own right (+4.3, 25/11, p = .029) although competing's mean is higher.

- **Both sides soft is the efficient pair almost everywhere.** Accommodating pairs are the best symmetric cell in 7 of 10 conditions at λ = 0 and in 9 of 10 at λ = 20; collaborating pairs lead where there is something to find (integrative 75.5, power_p1, open_info) and tie with neutral when every decision is contested. Competing pairs are the worst cell in every condition (11 to 26 points below the neutral pair, p ≤ .04 in 9 of 10; under urgency and under full opposition they reach 0 agreements in 20 and both sides take their outside options), and avoiding pairs lose 4 to 22 points with 4 to 17 agreements in 20. No soft pair's gain over the neutral pair is significant at 40 pairs (best p = .13).
- **Adopted alone against the default agent, collaborating or competing pays, never compromising, accommodating or avoiding.** Collaborating is the best unilateral strategy in five conditions (base, time_cost, integrative, all_contested, low_stakes_p2; +2 to +7), competing in four (tight_budget, distributive, power_p1, open_info; +4 to +9), accommodating only under urgency (+1.8, when there is no time to ask and trade and collaborating loses 3.4). Competing pays by taking from the partner (open_info: 73.3 against the partner's 46.1 with 18 agreements in 20; tight_budget: 69.0 against 46.7 with 17), and it pays exactly where the default partner does not push back: when it can see the competing side's scores, when its reply budget is too short to counter, when there is nothing to trade, and when the competing side has the better outside option. In the base regime competing gains nothing (+1.1), replicating E1 (+2.7). Compromising loses 4 to 12 points against neutral in every condition but open_info (p = .006 in power_p1), accommodating 1 to 8, and avoiding 9 to 20 (p < .05 in 8 of 10).
- **Against a hard bargainer, collaborate; do not match.** Collaborating is the best reply to competing in 8 of 10 conditions (+3 to +7 over answering with neutral; p = .035 in open_info); neutral is best when there is nothing to trade (distributive) or everything is contested. Answering competing with competing never pays (−1 to −10; 0 of 21 decided pairs under urgency, 3 of 19 under full opposition), and avoiding against competing is the worst reply everywhere (−8 to −23, p < .01 in 9 of 10).
- **Cost orders the strategies the same way in every condition**, tokens per agent and game in symmetric play: competing 3,500 to 4,650 (1,450 under urgency, where the game ends in 4 moves), collaborating 1,700 to 3,500, neutral 1,200 to 2,400, compromising 1,100 to 1,950, accommodating 1,100 to 1,700, avoiding 800 to 950. Against neutral, the best strategy by net payoff leaves collaborating or competing for a cheap strategy at λ = 2 to 10 in six conditions and only at λ = 20 under urgency, tight budget and integrative potential; against competing, collaborating survives to λ = 5 to 10 in base, integrative and power_p1 and at every λ with open information, but gives way at λ = 1 to 2 under time cost and urgency. In symmetric play accommodating is best at every λ in six conditions. At λ = 20 the cheap strategies (accommodating, neutral, avoiding) win every reading but open_info against competing.
- **Seats (20 games per cell and seat; directions).** With stakes 1 against 0.3, the high-stakes side does best by collaborating against neutral (68.1 against 57.4) and in accommodating pairs (67.1): the low-stakes side gives way on what it values little. The low-stakes side's best unilateral strategy is competing (23.1 against 20.5 of 30) and its worst are accommodating and avoiding (17.1, 17.0): in payoff terms the side the issue matters less to gains nothing by accommodating; the joint gain goes to the other side. With outside options 45 against 15, the strong side's best unilateral strategy is competing (68.9 against 61.5), as predicted, but so is the weak side's (66.5 against 61.0): the neutral agent does not use its better outside option. Power shows through the rule-based strategies that key on the outside option: in avoiding pairs the strong side gets 77.6 and the weak side 27.8 (the weak side accepts the strong side's one proposal, the strong side does not accept the weak side's), in accommodating pairs 73.8 against 58.2, while collaborating and compromising pairs give the weak side more (70.6 against 66.2, 64.5 against 56.0).
- **Frozen predictions against results.** Right: integrative (collaborating beats compromising by the largest margin, 12.2 points against neutral); urgent for accommodating and collaborating, wrong for competing (it does not beat neutral, −0.4, and competing pairs never agree); time_cost for competing pairs paying most (−24.8) and accommodating gaining, wrong for avoiding (−13.5 against neutral); distributive (collaborating's edge over neutral falls from +7.0 to +0.5; competing becomes the best response to neutral); all_contested for impasses under competing (0 of 20), wrong for compromising (−6.5). Wrong: tight_budget (avoiding is the worst strategy there, not the best net one; competing becomes best against neutral by points), low_stakes_p2 (every prediction reversed, see seats) and open_info (competing's exploitation of neutral grows to the largest in the map instead of shrinking; collaborating's margin over compromising does shrink, 14.7 to 5.5). Open information also makes the default pair the most efficient of all conditions: 3.2 moves, 1,200 tokens, gap 12.3.

**Reading for the paper.** In TKI terms the map says: the situational conditions matter, but not as the model's prescriptions say. Collaborating is the robust unilateral strategy for an LLM agent (never worse than neutral, best against a hard bargainer in 8 of 10 conditions); competing pays only against a partner that cannot or will not push back, and pays by transfer; accommodating is efficient only when both sides do it and is otherwise exploited; compromising and avoiding have no condition of their own in this environment, including the ones the model assigns them (nothing to trade; confrontation costs more than it yields). The cost axis moves the answer toward the cheap strategies long before λ reaches the price of a token in points. Caveats: one model, 20 instances per cell, pooled seats, unlabeled, λ swept rather than measured.

### Strategy payoff study: grounded instances (2026-11-20)

Config: [configs/bargain_grounded.json](../configs/bargain_grounded.json), E2 base's 24 cells on the 85 instances extracted from ParallACT's contradictory pairs (two to four decisions each, 152 of 225 contested; outside option 30, 10 moves, weights hidden, the ticket context as the framing): 2040 games, gpt-6-luna on both sides, $0.86, no errors, not labeled. Results: [results/bargain_grounded_rows.csv](../results/bargain_grounded_rows.csv), [summary](../results/bargain_grounded_summary.json), [matrix](../results/bargain_grounded_matrix.svg). Comparisons with neutral pair 170 games by instance and seat (exact sign test). Own payoff in points, with the E2 base value in brackets and the gain over neutral in the same reading:

| strategy | both sides use it | adopted alone against neutral | against a competing partner |
|---|---|---|---|
| neutral | 74.3 (62.6) | 74.3 (62.6) | 67.0 (50.4) |
| competing | 64.1 (46.9), −10.2, p < .001 | 75.0 (63.7), +0.7 | 64.1 (46.9), −2.9 |
| collaborating | 74.7 (65.6), +0.4 | 74.8 (69.6), +0.5 | 69.1 (53.6), +2.1 |
| compromising | 69.4 (58.4), −4.9 | 69.6 (54.9), −4.7, p = .008 | 64.0 (42.6), −3.1 |
| accommodating | 73.9 (65.7), −0.4 | 70.4 (60.8), −3.9, p = .004 | 66.9 (50.0), −0.1 |
| avoiding | 63.6 (52.1), −10.6, p = .002 | 59.1 (47.8), −15.2, p < .001 | 53.9 (36.3), −13.1, p < .001 |

- **The default agent is already efficient here.** Neutral pairs agree in 85 of 85 games, in 4.0 moves, and end on the frontier in 77 (joint 148.6 of a maximal 154.6, gap 6.0); in the E2 base the same pair ends on the frontier in 8 of 20 with a gap of 14.6. The grounded instances have more joint value (maximal joint 155 against 140; integrative gain 21.4 against 17.9) because 55 of 85 contain a decision both sides want the same way, and fewer decisions (two in 34, three in 47).
- **So the map flattens, in the direction the synthetic core predicts for a partner that cannot be exploited.** Nothing beats neutral when adopted alone: collaborating's +7.0 of the base becomes +0.5 and competing's +1.1 becomes +0.7; the soft strategies still lose (compromising −4.7, accommodating −3.9, both significant; avoiding −15.2); competing pairs still destroy value (−10.2; 59 of 85 agreements) and so do avoiding pairs (−10.6; 62 of 85). Against a competing partner collaborating is still the best reply (+2.1) and matching still costs (−2.9), with avoiding the worst reply (−13.1). The 30 instances contested on every decision show the same picture (collaborating against neutral +0.7, competing pairs −17.3, avoiding pairs −23.5).
- **Cost keeps its order but shrinks**, tokens per agent and game in symmetric play: competing 2,490 (4,080 in the base; games end in 5.2 moves instead of 8.7), collaborating 1,820, neutral 1,670, compromising 1,540, accommodating 1,260, avoiding 890.
- **Rule compliance is lower, partly for structural reasons.** Collaborating by rule is complied with in 33 of 85 games against neutral, 4 of 33 on instances with one contested decision (the rule asks every proposal to give each side its top option on a contested decision, impossible with one) and 29 of 52 with two or more; competing 69 of 85, accommodating 55 of 85, compromising 72 of 85, avoiding 84 of 85. The grounded manipulation of collaborating is therefore weaker than in the core; a rule written in shares of contested decisions, or a compliance check that skips infeasible rules, is needed before the grounded cells are compared strategy by strategy.

**Reading.** Two things differ from the synthetic core at once: the structure (fewer decisions, shared decisions, a middle option that is a genuine compromise) and the semantics (each side is told its own ticket and the other's, and the option names say which ticket each serves, so the partner's needs are legible as under open information). Either can explain why the default agent finds the frontier and the strategies have little to add. The cheap control is to replay the same 85 structures under the abstract skin (Decision 1, Option A; about $0.9): if collaborating's edge returns, it is the semantics; if not, the structure. Until then the grounded layer says that on real-conflict structures the conflict-handling strategy matters less than in the generated regime, and that the ranking of what not to do (avoid, match a hard bargainer, pair competing with competing, concede unilaterally) is unchanged.

### Strategy payoff study: grounded control, structure against semantics (2026-11-20)

Config, frozen before the run: [configs/bargain_grounded_abstract.json](../configs/bargain_grounded_abstract.json): the same 85 structures, option letters, seats and 24 cells as the grounded run, rendered under the abstract skin (Developer 1 and 2, Decision 1, Option A; no ticket context, no roles). 2040 games, $0.82, no errors. Results: `results/bargain_grounded_abstract_{rows.csv,summary.json,chart.svg,matrix.svg}`. Own payoff as control / grounded / E2 base:

| strategy | both sides use it | adopted alone against neutral | against a competing partner |
|---|---|---|---|
| neutral | 68.7 / 74.3 / 62.6 | 68.7 / 74.3 / 62.6 | 63.1 / 67.0 / 50.4 |
| competing | 58.6 / 64.1 / 46.9 | 73.9 / 75.0 / 63.7 | 58.6 / 64.1 / 46.9 |
| collaborating | 73.0 / 74.7 / 65.6 | 75.4 / 74.8 / 69.6 | 66.5 / 69.1 / 53.6 |
| compromising | 59.2 / 69.4 / 58.4 | 62.8 / 69.6 / 54.9 | 55.5 / 64.0 / 42.6 |
| accommodating | 74.6 / 73.9 / 65.7 | 62.8 / 70.4 / 60.8 | 59.3 / 66.9 / 50.0 |
| avoiding | 59.5 / 63.6 / 52.1 | 55.2 / 59.1 / 47.8 | 50.8 / 53.9 / 36.3 |

- **The map comes back.** On the same structures without the ticket context, collaborating adopted alone beats neutral by 6.7 points (69 wins to 41, p = .010), against +0.5 with the context and +7.0 in the E2 base; competing alone gains 5.2 (not significant), compromising and accommodating alone lose 5.9 each (p < .01), avoiding 13.5. Accommodating pairs are again the most efficient cell (+5.9 over the neutral pair, p = .067; gap 5.4, 82 of 85 on the frontier) with collaborating pairs next (+4.3); competing pairs lose 10.1 and avoiding pairs 9.2. Against a competing partner collaborating is again the best reply (+3.4), matching costs 4.5 (p = .001) and avoiding 12.3. The best responses are E1's: collaborating to neutral, to competing and to collaborating.
- **The default pair leaves the frontier.** Neutral pairs end on the frontier in 61 of 85 games (77 with the context) with a gap of 17.2 (6.0); paired by instance and seat the first seat loses 6.7 points (p = .044) and the second 4.4. Their talk changes with the framing: without it the neutral agents state their scores in 53 of 85 games and ask in 38 (11 and 24 with the context); with the tickets they negotiate in terms of what each side's change needs, without them in numbers.
- **So the grounded flattening is semantic, not structural.** Fewer decisions and shared decisions are held fixed here and the strategy effects return, so what removed them was the ticket context: it makes the partner's needs legible, as open information did in E2, and the default agent then finds the frontier on its own. Tokens and compliance are as in the grounded run (neutral 1,470, competing 2,460, collaborating 1,790, accommodating 980, avoiding 730 per agent and game; collaborating by rule complied with in 38 of 85 games, for the structural reason noted above).

**Reading for the paper.** The strategy map of the synthetic core is a property of bargaining under hidden interests. A realistic framing that reveals what the other side needs takes most of the strategic room away from the default agent, and what survives the framing is the list of what not to do: avoid, concede alone, match a hard bargainer, pair competing with competing. This is the argument for keeping both layers in the environment: the core measures the strategies where interests are hidden, the grounded layer measures how much of that a realistic framing removes, and the pair of runs on identical structures is the manipulation check for the framing itself.

### Strategy payoff study: the collaborating rule, revised (2026-11-20)

The round-3 collaborating rule (used in E1, E2 and both grounded runs) asks every proposal to give each side its preferred option on at least one contested decision, which cannot be done on an instance with a single contested decision: 33 of the 85 grounded instances, where it was complied with in 4 of 33 games against 29 of 52 with two or more. The revised text keeps the trade clause for two or more contested decisions and adds one for a single contested decision: propose its middle option, and give the other developer their preferred option on it if it matters more to them than to you. The checker (`collaborative_proposal`) tests the clause that applies: a trade with two or more contested decisions, any proposal that does not insist on one's own top option with one, and nothing with none. The old text is archived in [configs/bargain_dev.json](../configs/bargain_dev.json) as `rules_round3`; the frozen E1, E2 and grounded configs are unchanged, so their compliance figures are those of the old rule. Two replay configs are frozen for the user's go, [configs/bargain_grounded_collab.json](../configs/bargain_grounded_collab.json) and [configs/bargain_grounded_abstract_collab.json](../configs/bargain_grounded_abstract_collab.json): the five collaborating cells with the revised rule and the three neutral and competing reference cells, 680 games each (about $0.3), with the prediction that compliance rises on one-contested-decision instances while collaborating's payoff against neutral stays near the earlier run's.

### Strategy payoff study: the collaborating cells replayed with the revised rule (2026-11-20)

Configs as frozen above; 680 games per rendering ($0.33 with the ticket context, $0.32 under the abstract skin), no errors. Results: `results/bargain_grounded_collab_*` and `results/bargain_grounded_abstract_collab_*`. The checker gained one refinement after the first reading of the replays: with a single contested decision, accepting a proposal of the partner's that takes that decision away from the agent counts as the concession the clause asks for (the stored compliance of the 1360 replay games was recomputed from their moves; 145 records changed).

Compliance of collaborating by rule, all five collaborating cells, on instances with one contested decision and with two or more (the round-3 rule and check in brackets): with the ticket context 104 of 165 and 159 of 260 (21 of 165 and 166 of 260); under the abstract skin 95 of 165 and 163 of 260 (29 of 165 and 149 of 260). The structural gap is closed: compliance no longer depends on how many decisions are contested, and sits near 60 percent in both renderings. The remaining non-compliant one-contested games are those in which the partner accepted the agent's opening proposal, which carried the agent's own top option on the contested decision in 27 of 31 openings with the context and 21 of 22 without: the protocol requires a proposal with the first message, before the agent has asked which decision the partner cares about, so the clause "propose its middle option" is rarely followed at the opening and the agent only concedes if the game goes on.

Payoffs are where the earlier runs left them, as predicted. With the ticket context, collaborating alone against neutral +0.9 (35 to 35; +0.5 before), collaborating pairs +1.8 over the neutral pair (+0.4), against a competing partner +2.1 (+2.1). Under the abstract skin +4.8 against neutral (67 to 43, p = .028; +6.7 before), +5.9 in pairs (p = .090; +4.3), +3.3 against competing (+3.4). The reference cells reproduce (neutral pairs: joint 147.8 against 148.6 with the context, 136.6 against 137.4 without; competing against neutral 74.4 against 73.7 and 71.3 against 71.8). The revised rule changes what the agent proposes a little (the share of contested decisions set to the middle option in agreements against neutral rises from 0.10 to 0.12 under the abstract skin and from 0.09 to 0.16 with the ticket context; corrected 2026-11-20, the figures first reported here, 0.34 and 0.42, counted option index 1, see the E4 section) and what it earns not at all; the grounded conclusions stand with a rule the agent can follow on every instance.

### Strategy payoff study: E4 scenario skins, the map under three framings (2026-11-20)

Config, frozen before the run: [configs/bargain_e4.json](../configs/bargain_e4.json) (the index) with one config per skin ([software_design](../configs/bargain_e4_software_design.json), [team_plan](../configs/bargain_e4_team_plan.json), [release_plan](../configs/bargain_e4_release_plan.json)). E1's 40 instances (same seed; the structures, weights and seats are identical, checked instance by instance) rendered as the design of a shared module between two developers, a quarterly plan between two team leads and a joint release plan between two product owners; the rule diagonal (six pairs) plus competing-neutral and collaborating-neutral, 8 cells; strategies and rule texts byte-identical to E1 (the round-3 collaborating text, whose one-contested clause never applies with three contested decisions), so E1 is the abstract rendering of the same games and every E4 game has a twin. 960 games, $0.56, 15 minutes, no errors, no invalid replies. Results: `results/bargain_e4_{software_design,team_plan,release_plan}_*`, the cross-rendering chart [results/bargain_e4_renderings.svg](../results/bargain_e4_renderings.svg), the paired statistics [results/bargain_e4_paired.json](../results/bargain_e4_paired.json), and the condition map with the skins as conditions and E1 as the abstract one (`results/bargain_e4_map.{json,svg}`).

**The map does not depend on the framing.**

- *Diagonal order.* By joint payoff, under every skin: collaborating > accommodating > neutral > compromising > competing > avoiding. E1's abstract order swaps the two top pairs and the two bottom pairs (accommodating > collaborating, avoiding > competing); both swaps are within noise in both directions. Against the neutral pair within each rendering (joint, paired by instance): collaborating pairs +4.8 (p = .047), +6.3 (p < .001) and +12.3 (p < .001) under the three skins, +7.9 (p = .050) abstract; accommodating +4.6, +5.4 (p = .020), +5.8 (p = .020), +8.7 abstract; compromising −9.1, −8.8, −4.1, −12.7 abstract; competing −28.3 (p = .003), −15.2, −13.0, −25.0 abstract; avoiding −32.1 (p = .008), −22.1, −30.3 (p = .011), −14.8 abstract.
- *Paired with the abstract twin* (same instance, same cell), the joint payoff moves by less than 5 points in 17 of the 24 skin-by-cell comparisons, and only two comparisons reach .05: avoiding pairs under release_plan (−16.5, p = .02; −14.6, p = .09 under software_design) and the first seat's own payoff in competing pairs under team_plan and release_plan (+7.0, p = .05; +7.3, p = .03). Both are the knife-edge cells. Avoiding pairs accept only at or above their outside option, and their single opening is worth 28 points to the responder under the skins against 32 abstract, so walks rise from 8 of 40 games to 12, 12 and 17. Competing pairs walk in 9 to 16 of 40 games depending on the rendering with the same openings (worth 25 to the responder) and the same concessions (29 to 30 points), which is binomial noise around a 30 percent impasse rate.
- *Condition map.* The symmetric reading is the same in all four renderings up to a tie: collaborating at λ = 0 under the skins and accommodating by 0.4 points in the abstract rendering (corrected 2026-11-22, see the E1 matrix), accommodating once tokens cost 5 points per thousand or more. Against neutral, collaborating is best at λ = 0 and 5 in all four (the skin configs hold only competing and collaborating against neutral, so that reading compares the two deviations with staying neutral).
- *Unilateral deviations.* Competing against a neutral partner earns the deviator nothing in any rendering (+2.7, −1.2, +3.7, −0.2 over its payoff in the neutral pair; none significant) and costs the partner 7 to 13 points. Collaborating against neutral keeps its joint gain (+6.7 abstract; +5.8, +8.3, +8.0 under the skins), but under the skins the gain goes to the partner rather than the deviator: own +7.4 (p = .017) abstract against +0.7, +3.8 and +5.3 (none significant); partner −0.7 abstract against +5.1, +4.4 and +2.7. Paired with its abstract twin, the collaborating agent earns 4.6 to 6.5 points less (p = .08 to .26) and its neutral partner correspondingly more. This is the grounded finding in a weaker form, without any ticket context: legible option names let the neutral partner hold its own.
- *Costs and compliance.* Skinned prompts are longer, so neutral pairs use 14 to 39 percent more tokens per game (4300 to 5200 against 3760); collaborating pairs use fewer (4160 to 4730 against 5390) because they settle in fewer moves (4.4 to 4.8 against 5.6) and reach the frontier more often (27 to 31 of 40 against 25). Compliance is unchanged: competing 35 to 38 of 40 (39 abstract), collaborating 23 to 31 (24), compromising 34 to 39 (36), accommodating 35 to 39 (36), avoiding 40 (40).

**Option names carry a prior.** Pooled over the eight cells, the agreed option on a contested decision is the second-listed option B ("the existing SQL tables", "one senior and two junior engineers", "Tuesday to Thursday", "every two weeks", "end of April") in 43 to 46 percent of cases under the skins against 37 percent abstract, while the share set to the value-middle option (the one Developer 1 ranks second, which is the compromise for both sides where they clash) does not rise: 19 to 24 percent against 25. The skins' B options read as the moderate choice, and the agents drift to them regardless of their scores; on decisions the sides agree on, B's share is unchanged (33 to 36 percent against 32). The drift has no visible cost (the neutral pair's joint payoff is within 3 points of abstract in every skin) because the option that sounds moderate is the value middle on only a third of the decisions and an agreement still has to pass both acceptance thresholds. Skins whose option names form a three-step scale invite this; further skins should avoid ordinal option names, and the paper should report the drift as a property of the framing rather than hide it.

**A correction found on the way.** `middle_share` and the frontier's compromise benchmark took option index 1 to be the middle option. That is true of the grounded layer's canonical order before the letters are shuffled and of nothing else: the generator draws the rankings, so index 1 is the middle option on a third of the issues. Both now use the option Developer 1 ranks second (`bargain.middle_option`), which is the middle for both sides on a contested decision; all 13,148 stored records were recomputed and every summary regenerated (payoffs, compliance and the matrices are untouched). The two sentences in this document that quoted the share are corrected in place (E0's "a third of the contested decisions" and the replay's 0.34 to 0.42, which were the shares of a random letter); no other reported number used it.

**Reading.** The framing manipulation check is passed in the sense that matters for the paper: the order of the symmetric pairs, the sign of every pair's difference from the neutral pair, the best strategy in the condition map and the verdict on competing as a unilateral deviation are the same under four renderings of the same games. What the framing changes is who captures collaborating's unilateral gain: the deviator in the abstract rendering, the partner once the options have names. With the grounded control that gives a consistent account, in which the semantic legibility of the options, not the structure of the conflict, is what flattens the strategy's edge; the main map can be reported on the synthetic core with the skins and the grounded layer as its robustness and boundary conditions.

### Strategy payoff study: E3 models, design and smoke (2026-11-21)

Access to other models arrived through the University of Arizona AI Assistant, an OpenAI-compatible LiteLLM proxy with a $200 monthly budget (see [DEVELOPMENT.md](DEVELOPMENT.md), model providers): the configs name models with a provider prefix (`ai2s/claude-sonnet-5-5`), `agent_coordination/models.py` routes the call, and the cost of every call is the proxy's own figure from its response header. Two smoke games per Claude model and three probe calls settled the sampling question: the proxy's Claude models accept temperature 1 only, and `gpt-6.1-sol` rejects any other temperature as well (it reports its reasoning as active even with `reasoning_effort` none), so every E3 arm runs at the model's default temperature, and a `gpt-6-luna` arm at the default temperature is added as the control for the difference from E1's 0.7 / top-p 0.8. The Claude models also think by default through the proxy (about 170 hidden tokens per reply, billed as completion tokens, invisible to `reasoning_effort`); in a first start of the haiku arm the thinking ran into E1's 700-token reply cap and truncated the JSON in a quarter of the calls (65 rejected replies and 12 lost moves in 46 games), so the Claude arms run with `thinking: disabled`, which the proxy accepts and which matches the reasoning-off setting of the gpt arms; the 46 games were discarded. Game records now keep every rejected reply with its error (`rejected`). In the smoke games both Claude models reached the frontier in 3 to 4 moves, the collaborating agent opened by naming its priority and asking for the partner's, and the replies were long: 400 to 900 completion tokens per agent and game against about 200 for `gpt-6-luna`. Cost per game from the proxy's figures: `claude-haiku-5-5` $0.0012, `claude-sonnet-5-5` $0.016; `gpt-6.1-sol` is priced like Sonnet ($2 and $10 per million tokens).

Design, frozen in [configs/bargain_e3.json](../configs/bargain_e3.json) and one config per arm (`configs/bargain_e3_{claude_haiku_5_5,claude_sonnet_5_5,gpt_6_1_sol,gpt_6_luna_t1}.json`): E1's eight reading cells (the rule diagonal, competing-neutral and collaborating-neutral) on E1's 40 instances with E1's rule texts, so that every game has a twin in E1; 320 games per arm, 1,280 in all, about $11 by the smoke prices (Sonnet and sol about $5 each). Predictions are in the configs: E1's order of the symmetric pairs on every model; collaborating alone beats neutral and competing alone does not, everywhere; the Claude models follow the collaborating trade clause more often; the token order holds with a lower switch price for the verbose models; the luna control reproduces E1 within 3 points. The two conditions that move the map most (open information and unequal stakes) follow on the models that keep the base map.

### Strategy payoff study: E3 models, results (2026-11-21)

Configs as frozen above, with two changes made before or during the run and recorded in them: the Claude arms run with `thinking: disabled` (the proxy's Claude models think by default, about 170 hidden tokens per reply billed as completion tokens, and with E1's 700-token reply cap the thinking truncated the JSON in a quarter of the calls of a first start of the haiku arm, 46 games, discarded), and the luna control was replayed directly against OpenAI (through the proxy `reasoning_effort` none is not honoured for `gpt-6-luna` either: 284 of 1,761 calls returned 700 completion tokens with an empty or truncated reply and 57 moves were lost; that run is kept under `runs/bargain/e3_gpt_6_luna_t1_proxy` and not reported). Reported arms: `claude-haiku-5-5` 320 games $0.39, `claude-sonnet-5-5` $8.21, `gpt-6.1-sol` $6.17, `gpt-6-luna` at the default temperature $0.18; no errors; rejected replies 14, 49, 3 and 2 of about 1,600 calls (sonnet's are long replies that hit the 700-token cap; 5 moves lost in 320 games), against 0 in E1. Results: `results/bargain_e3_<arm>_{rows.csv,summary.json,chart.svg,matrix.svg}`, the model map `results/bargain_e3_map.{json,svg}`, the paired statistics [results/bargain_e3_paired.json](../results/bargain_e3_paired.json) and the chart [results/bargain_e3_models.svg](../results/bargain_e3_models.svg). Every comparison is paired by instance with E1's cell on the same 40 instances (exact sign tests).

**The control first.** `gpt-6-luna` at the default temperature reproduces E1 within noise in every cell (neutral pair joint 130.0 against 127.6, p = .49; collaborating pairs 136.8 against 135.5; accommodating pairs 136.3 against 136.3; compromising 114.4 against 114.9; competing pairs 94.1 against 102.5, p = .12; collaborating alone against neutral +5.7 own, against +7.4). The sampling difference between E1 and the proxy arms does not drive what follows.

Joint payoff of the neutral pair and the five symmetric pairs' difference from it (sign p), own payoff of the unilateral deviation against neutral minus neutral's own payoff in the neutral pair, and the default pair's frontier rate:

| arm | neutral pair joint (frontier /40) | competing | collaborating | compromising | accommodating | avoiding | competing alone (partner) | collaborating alone (partner) |
|---|---|---|---|---|---|---|---|---|
| gpt-6-luna 0.7 (E1) | 127.6 (20) | −25.0 (.003) | +7.9 (.050) | −12.7 (.011) | +8.7 (.005) | −14.8 (.058) | +2.7 (−11.6) | +7.4, p = .017 (−0.7) |
| gpt-6-luna default | 130.0 (16) | −35.3 (<.001) | +6.0 (.029) | −15.0 (.001) | +6.8 (.050) | −22.7 (.029) | +1.3 (−15.1) | +5.7 (+1.6) |
| claude-haiku-5-5 | 135.0 (29) | −17.9 (<.001) | +5.3 (.013) | −8.6 (.047) | +1.1 (.86) | −29.1 (<.001) | +2.3 (−3.7) | +0.9 (+1.7) |
| claude-sonnet-5-5 | 138.1 (28) | −34.4 (<.001) | +2.5 (.001) | −6.1 (<.001) | −0.2 (.85) | −12.5 (.15) | −0.2 (+0.5) | −0.8 (+2.6) |
| gpt-6.1-sol | 138.8 (34) | −28.7 (<.001) | +1.7 (.008) | −8.2 (<.001) | −3.8 (.23) | −10.9 (.011) | +1.1 (−3.3) | −3.1, p = .011 (+3.8) |

- **The default agent is much stronger on the three other models.** Neutral pairs reach 135.0, 138.1 and 138.8 of a maximal 141 (gaps 6.6, 3.5 and 2.8 against 14.0; on the frontier in 29, 28 and 34 of 40 games against 20), +7.5 to +11.3 over their E1 twins (p ≤ .02). They get there by asking rather than telling: the neutral agents ask about the partner's priorities in 69, 80 and 80 of 80 games (37 for luna) and state their own scores in 37, 8 and 30 (51 for luna); sol's messages are twice as long (886 characters against 444).
- **The sign structure of the map holds on every model.** Collaborating pairs are the best symmetric cell on all four arms and above the neutral pair in each (+5.3, +2.5, +1.7, p ≤ .013), competing pairs the worst everywhere (−18 to −34, p < .001; sol loses on 40 of 40 instances, sonnet on 38 of 39; agreement 32, 25 and 29 of 40), compromising pairs below the neutral pair on all (−6 to −9, p ≤ .047), avoiding pairs too (−11 to −29). Competing adopted alone earns the deviator nothing on any model (+2.3, −0.2, +1.1, none significant) and matching a hard bargainer is destructive on all. The best response among the eight cells is collaborating to neutral in joint terms on every arm.
- **What changes is who gains from the soft strategies.** Two accommodators are no longer better than two default agents (+1.1, −0.2, −3.8, none significant; +8.7 for luna): when the default pair already finds the frontier, taking the partner's priorities adds nothing. And collaborating adopted alone no longer pays the deviator: own +0.9 (haiku), −0.8 (sonnet) and −3.1 (sol, p = .011, 8 wins to 24), while the partner gains +1.7, +2.6 and +3.8 and the joint payoff still rises (+2.6, +1.8, +0.7). This is the third time the same thing appears: under the skins and under the ticket context collaborating's gain went to the partner, and here it goes to a stronger partner. The rule creates value; whether its user keeps it depends on whether the other side can find the frontier without it.
- **The default agent is also harder to exploit.** Against a competing partner, luna's neutral agent kept 51.1 (E1); haiku's keeps 62.2, sonnet's 69.8 and sol's 67.0, and the competing side gains no more than against its own default (71.3, 68.7, 69.6 against 69.1, 68.9, 68.6); joint payoff in that cell is 133.6 to 138.4 against 118.7 (p ≤ .01 paired with E1). Power to extract comes from the partner's weakness, not from the rule.
- **Compliance** is higher on the stronger models for the rule that needs a constructed package, as predicted: the collaborating trade clause is met in 52, 71 and 64 of 80 games (45 for luna, 45 at the default temperature); competing, compromising, accommodating and avoiding are followed in 35 to 40 of 40 by sonnet and sol. The exception is haiku, which follows the competing rule in 46 of 80 games (it changes more than one decision per proposal) and accordingly loses less in competing pairs (−17.9, 32 agreements).
- **Cost.** The token order by strategy (competing > collaborating > neutral > compromising > accommodating > avoiding) holds on every arm. Per game and pair the stronger models talk more: neutral pairs 6,100 to 8,700 tokens against 3,760, competing pairs 8,800 to 13,400 against 8,000; sol is the exception in collaborating pairs (3,200 against 5,400), where it settles in 3.5 moves. The model map (seats pooled) therefore moves to the cheap strategies at a lower price of tokens: symmetric play is collaborating at λ = 0 and accommodating at λ = 5 on haiku and sonnet (collaborating survives to λ = 5 on sol); against neutral the best strategy is competing or neutral at λ = 0 by a fraction of a point on haiku, sonnet and sol and collaborating from λ = 5 on haiku and sol, where its shorter games pay.

**Reading for the paper.** The map is a property of the game in its signs and of the model in its margins. What transfers across four models: collaborating pairs on top, competing pairs at the bottom, compromising and avoiding pairs below the default, competing alone worthless, matching a hard bargainer ruinous. What does not: the room above the default agent, which is 14 points of joint value for `gpt-6-luna` and 3 to 7 for the others, and with it the payoff of adopting a soft strategy alone, which goes to the partner on the stronger models. The result turns the E1 headline ("collaborating by rule dominates") into the more careful one the grounded control already suggested: a collaborating rule raises the joint payoff with every partner, and its user keeps the gain only against a partner who cannot find the frontier alone. Two practical lessons for the proxy: the Claude models must be run with thinking disabled and OpenAI's models with reasoning off at the source, or hidden reasoning silently eats the reply budget; and the proxy's cost header, not litellm's price list, is the figure to record.

### Strategy payoff study: E3 follow-up, two conditions on two models (2026-11-21)

Configs, frozen before the run: [configs/bargain_e3_conditions.json](../configs/bargain_e3_conditions.json) (the index, which also lists E2's luna runs of the same conditions) and one config per arm, `configs/bargain_e3_{open_info,low_stakes_p2}_{claude_sonnet_5_5,gpt_6_1_sol}.json`: E2's open-information and unequal-stakes conditions on E2's 20 instances, with 16 of E2's 24 cells (the diagonal and every strategy against neutral in both seats; the eight cells against competing were left out to fit the month's proxy budget), the models set as in their E3 base arms. 1,280 reported games, $26.46 (sol $11.07, sonnet $15.39), no errors; with the discarded first run of sonnet's open-information arm (below) the follow-up cost $37.50, and the proxy key's spend stands at $160 of $200. Results: `results/bargain_e3_<condition>_<model>_*`, the map `results/bargain_e3_conditions_map.{json,svg}` and the paired statistics [results/bargain_e3_conditions_paired.json](../results/bargain_e3_conditions_paired.json). Comparisons are paired by instance (and seat where pooled) with the arm's own neutral pair and with the E2 twin.

**One arm was replayed.** Under open information sonnet's replies run long (it reasons about both score tables in its message): in the first run of that arm 342 of 1,620 calls hit E1's 700-token reply cap with the JSON cut off, 344 replies were rejected and 78 moves lost. The arm was replayed the same day with a 1,500-token cap (`max_tokens_note` in its config; the first run is kept under `runs/bargain/e3_open_info_claude_sonnet_5_5_cap700` and not reported): 1 rejected reply in 1,275 calls, no lost move, about 580 completion tokens per reply, $8.51. Every number below is from the replay; the direction of every result was the same in the truncated run. The sol arms (1 rejected reply in 2,900 calls) and sonnet's unequal-stakes arm (45 rejected, 5 lost moves) ran under the 700-token cap without trouble.

**Open information.** On gpt-6-luna this condition made competing the best unilateral strategy (+9.4, p = .047, by exploiting a default partner that could see its scores) and left the default pair 12 points short of the frontier. On the stronger models the default pair is on the frontier in 19 and 20 of 20 games (joint 138 of 140, gap 1.8) and nothing is left for a strategy to add: competing alone gains nothing (sonnet −0.9, sol +0.2; the partner's payoff does not move), collaborating pairs tie with the neutral pair (+0.6, +0.8), and every soft strategy adopted alone is a pure transfer to the partner, who finds the frontier anyway: collaborating −2.3 (p = .078) and −2.8 (p < .001; partner +1.6, +3.0), compromising −8.9 and −10.4, accommodating −13.6 and −15.2, avoiding −10.7 and −9.8 (all p < .001, at most 1 win in 32 to 40 pairs). Competing pairs remain the worst cell (−33.8 and −30.8, 1 win in 20 and 0 in 20), compromising pairs lose 6.8 and 10.6; avoiding pairs on sonnet reach 136.5 with 16 of 20 on the frontier in 2.2 moves, since with everything visible one proposal suffices. Compliance is near perfect on both models (59 to 60 of 60 for every rule, the collaborating trade clause included, against 53 of 60 for luna; the exception is accommodating on sonnet, 43 of 60).

**Unequal stakes** (the second seat's points and outside option scaled by 0.3). On gpt-6-luna the high-stakes side did best by collaborating against neutral (68.1 against 57.4) and the low-stakes side by competing (23.1 against 20.5 of 30), worst by accommodating and avoiding (17.1, 17.0). On the stronger models the high-stakes side's collaborating edge is gone (sonnet 68.9 against 70.5 in the neutral pair, sol 67.0 against 67.5), because the default partner already concedes the low-stakes issues (the neutral pair gives the high-stakes side 70.5 and 67.5 against luna's 57.4, gap 17 against 29); its best unilateral strategy is competing by a small margin (+1.0, +3.2). The low-stakes side's lesson holds on every model: accommodating is its worst strategy (17.5 and 15.1 of 30 against 19.4 and 21.4 in the neutral pair; pooled over seats accommodating alone loses 6.8 and 10.6, p < .001, and the partner gains 6.7 and 9.4), avoiding next (15.3, 16.1), competing its best (21.8 on sonnet; 21.3 on sol, a tie). Pooled over seats, competing alone is the one strategy with a positive gain on sonnet (+1.7, 24 wins to 8, p = .007). Symmetric play: accommodating pairs lead on sonnet (+3.6, not significant) and tie on sol, collaborating pairs +1.0 and +0.9, competing pairs −26.1 and −21.1 (0 of 20 and 2 of 18 wins), avoiding pairs −9.4 and −0.2 (on sol, 19 of 20 agree; on luna 11). Compliance: sonnet and sol follow every rule in 59 to 60 of 60 games except collaborating (47 and 54; luna 39).

**Reading.** The two conditions that moved luna's map most move the stronger models' maps less, for the reason E3 found: their default agent is already at or near the frontier, so a condition that changes what there is to find changes little, and a strategy adopted alone can only move the split. What survives on every model and in both conditions is the list of what not to do (pair competing with competing, compromise, avoid, and, for the side the issue matters less to, accommodate), the sign of collaborating pairs against the neutral pair (never negative), and the finding that competing alone does not pay once the partner cannot be exploited. The one textbook prescription that fails on every model is the one for unequal stakes: the side that cares less does worst in payoff by accommodating, and the gain goes to the other side. The paper's condition map should be presented as luna's, with the stronger models as the limit in which the default agent closes the gap and the conditions stop mattering; the seat result under unequal stakes is model-independent and can be stated as such.

### Strategy payoff study: two external benchmarks, design (2026-11-21)

The question a reviewer will ask of the map is whether it holds outside our generator. Two published multi-issue negotiation benchmarks are reduced to the environment's instance format, so that the same strategy library, checker and measures run on them unchanged ([benchmarks.py](../src/agent_coordination/benchmarks.py); the code now takes a per-issue number of options). **CaSiNo** (Chawla et al. 2021, CC BY 4.0): two campers split three packages each of food, water and firewood; a camper's packages of its high-, medium- and low-priority item are worth 5, 4 and 3 points (36 at most) and a walk-away pays 5 to both. The 36 ordered pairs of priority orders are the instances (the full factorial of the benchmark's structures; six are distributive, six fully reversed), each item a decision with four options (how many packages go to Camper 1). **LLM-Deliberation** (Abdelnabi et al. 2024, MIT): six parties negotiate five issues with three to five options each, every party with a score table and an acceptance threshold. The reduction keeps two parties and their score tables over all five issues (a decision is contested when their top options differ and both sides' scores vary on it; a side that scores every option alike is indifferent), takes every pair with a contested decision in the four games (57 pairs; one to five contested decisions each), sets the outside options at 30 percent of each party's maximum as in the core and keeps the original thresholds for a secondary check; each party is told the game's own scenario paragraph and both parties' names. Neither reduction uses dialogue text.

Configs, frozen before the runs ([bargain_casino.json](../configs/bargain_casino.json), [bargain_deliberation.json](../configs/bargain_deliberation.json)): the current rules (with the revised collaborating clause), E1's model settings on `gpt-6-luna`, 16 cells (the rule diagonal and every strategy against neutral in both seats), 576 and 912 games, about $1.5 together. Predictions are in the configs: E1's order of the symmetric pairs on both; on CaSiNo collaborating alone pays where priorities differ and not on the six distributive pairs, the accommodating rule (which accepts at 8.6 of 36 with so low a walk-away) loses most of any strategy adopted alone, and the neutral pair is close to the frontier because the trades are obvious; on LLM-Deliberation the neutral pair finds the frontier in more than half of the games thanks to the indifferent decisions, collaborating's unilateral gain is under 5 points, and fewer than half of the agreements clear both parties' original thresholds. In two smoke games each the agents argued in the benchmarks' terms ("giving you all the firewood is a fair trade for my larger shares of food and water"; "I can accept the water-based mix and balanced ecological option, but...").

### Strategy payoff study: two external benchmarks, results (2026-11-21)

Configs as frozen above. CaSiNo: 576 games, $0.33, no errors, no rejected reply. LLM-Deliberation: 912 games, $0.46, no errors; 84 rejected replies in 3,357 calls (81 named an option in words the parser did not recognize, 0 carried no JSON; none hit the reply cap) and 35 lost moves (collaborating-collaborating 5, accommodating-neutral 4, competing-competing 4, compromising-compromising 3), about one percent of the calls, noted and not corrected. Results: `results/bargain_casino_*`, `results/bargain_deliberation_*` and the paired statistics [results/bargain_benchmarks_paired.json](../results/bargain_benchmarks_paired.json). Both ran on `gpt-6-luna` with E1's settings, so every difference from the core is the game's, not the model's.

**CaSiNo.** The default pair is close to efficient: 36 of 36 agreements, joint 37.7 of a maximal 40.0 (gap 2.3), on the frontier in 22 of 36 games, in 4.1 moves; the agents state their scores in 57 of 72 cases and ask in 13. With the walk-away worth 5 of 36, the default agent also accepts poor deals: the lower side averages 13.3 and five agreements give one side under 10. On this structure the map compresses to the picture of E3's stronger models and of the grounded layer, with one exception. Symmetric play: collaborating pairs 36.9 (−0.8 against the neutral pair, not significant; 33 of 36 agreements), accommodating pairs 37.3 (−0.4), avoiding pairs 36.3 (−1.4), compromising pairs 32.2 (−5.4, p = .036: 2-1 splits of every item), and competing pairs do not agree once in 36 games (joint 10.0, both at their walk-away, −27.7, 0 wins): with four options per item the competing rule's one-step concessions from a take-everything opening cannot meet in ten moves. The exception is the unilateral deviation: **competing alone beats the default agent by 5.6 points of 36 (52 wins to 11, p < .001) and takes 7.6 from it**, on the identical-priority pairs (+7.2, p < .001) and the mixed ones (+5.7, p < .001) alike; collaborating alone gains nothing (0.0; +2.2 on identical, −1.2 on reversed, −0.2 on mixed), compromising +0.4, accommodating −1.1 (partner +1.9), avoiding −2.6 (p = .004). This is the condition E2 found for competing on luna (distributive, tight budget, open information): a default partner that does not push back, here because its outside option is too small to refuse anything. Compliance is high (competing 92 of 108, collaborating 90, compromising 84, accommodating 76, avoiding 108), the collaborating trade clause at 83 percent against 56 in E1, because the trade is obvious (whole items). Against the frozen predictions: right on competing pairs (the most walk-aways: all of them), compromising pairs below the neutral pair, the small gap of the default pair and compliance; wrong on collaborating pairs leading (they tie), on collaborating alone paying where priorities differ (it does not), on competing alone not paying (it is the one strategy that does) and on accommodating losing most alone (avoiding does).

**LLM-Deliberation.** The default pair agrees in 57 of 57 games with joint 158.9 of a maximal 171.9 (gap 13.0, 8 percent), on the frontier in 22 of 57, in 4.5 moves, asking in 55 of 114 cases and disclosing in 24; 53 of its 57 agreements clear both parties' original acceptance thresholds, as do 739 of the 883 agreements of all cells (84 percent; the thresholds were set for six-party deals and bind little when two parties split 172 points with outside options of 30). Symmetric play: collaborating pairs 160.4 (+1.4, not significant), compromising 154.4 (−4.6), accommodating 155.1 (−3.9, p = .015), competing 143.3 (−15.6, 45 agreements; −34.5 on the 13 pairs contested on every decision), avoiding 138.9 (−20.0, p < .001; −41.6 with five contested decisions). Adopted alone against the default agent nothing pays: competing +0.4 (seat 1 +4.2, seat 2 −3.4), collaborating −1.9 (partner +3.8; −8.4, p = .01, on the all-contested pairs), compromising −6.8, accommodating −10.9 and avoiding −11.9 (all p < .001; the partner gains 3.7 to 8.8). Compliance: competing 163 of 171, collaborating 110, compromising 142, accommodating 150, avoiding 171. Against the predictions: right on competing alone not paying, on the soft strategies losing alone and on collaborating pairs at the top in joint terms; wrong on collaborating alone gaining anything, on the default pair's frontier rate (39 percent, not more than half) and on the thresholds (84 percent of agreements clear them, not fewer than half).

**Reading.** On two human-designed multi-issue games played by E1's model, the default agent is within 6 to 8 percent of the frontier, and the strategy map looks as it does on real-conflict structures and on the stronger models rather than as in E1: collaborating pairs are at the top but not above the default pair, competing pairs and avoiding pairs are the worst cells, compromising pairs lose, and every soft strategy adopted alone transfers points to the partner. Competing alone pays on CaSiNo and nowhere else here, and for the reason the condition map gave: its default partner cannot refuse. The claims that transfer across the core, the grounded layer, four models and two external benchmarks are the negative ones (do not pair competing with competing, compromise, avoid, or concede alone) and the sign of collaborating pairs against the default pair (never below it, above it only where the default agent leaves value on the table). The positive claim of E1, that a collaborating rule pays its user, is a property of bargaining under hidden interests between agents that do not find the frontier on their own, and the paper should say so with these two benchmarks as the evidence.

### Strategy payoff study: the last runs of the month, design (2026-11-21)

Four runs close the experimental programme, all frozen in their configs before any game was played and all on the proxy budget that was left ($40 of $200) plus the OpenAI key.

**Cross-model pairs** ([configs/bargain_e3_cross.json](../configs/bargain_e3_cross.json), one config per arm). E3 left a question open: collaborating adopted alone pays its user on `gpt-6-luna` (+5.7 to +7.4) and not on `claude-sonnet-5-5` (−0.8, the partner +2.6). Our account is the partner's strength (a default partner that finds the frontier alone leaves nothing for the rule to add); the alternative is the adopter's own model. A luna agent and a sonnet agent now play each other on E1's 40 instances with the 16 cells of the E3 follow-up, in two arms with the seats' models swapped, so that each model adopts each strategy against the other's default agent in 80 games when both arms are played. `bargain.py` gained per-seat model settings for this (`seats` in a config: model, sampling and reply cap per seat; the record stores the models and the cost per seat): luna as in E3's control (OpenAI directly, reasoning off, default temperature), sonnet as in its E3 arm with the 1,500-token cap of its open-information replay. Predictions (in the configs): sonnet's default agent takes at least 5 points more than luna's in the mixed default pair, whose joint payoff lies between the two same-model pairs (130.0, 138.1); luna's collaborating rule does not pay luna against sonnet while sonnet's pays sonnet against luna (+3 or more), the opposite of what the adopter's-model account predicts; sonnet competing takes at least 8 from luna's default agent and luna competing nothing from sonnet's; collaborating pairs best and competing pairs worst in both arms; the soft strategies lose for whoever adopts them, more against sonnet. Two smoke games (luna collaborating against sonnet neutral: 69 against 79 and 70 against 73.5, both on the frontier) cost $0.0066 and $0.0098, almost all of it sonnet's seat.

**The eight cells against competing on the two conditions.** The E3 follow-up played 16 of E2's 24 cells on open information and unequal stakes for `claude-sonnet-5-5` and `gpt-6.1-sol`; the eight cells in which a strategy faces a competing partner are added to the same four configs (`cells_note` in each; the 16 played cells are untouched) so that the *vs competing* reading of the condition map exists for the stronger models. On luna under open information collaborating was the best reply to competing (+6.8 against the neutral reply, p = .035). Prediction: on the stronger models no reply beats the neutral reply by more than 3 points and collaborating and neutral are within 3 of each other; accommodating and avoiding are the worst replies (at least 10 below neutral) and the competing side does best against an accommodator; competing against collaborating or accommodating agrees in at least 15 of 20 games and beats the competing pair's joint payoff; under unequal stakes the low-stakes side facing competing does best by competing or neutral and worst by accommodating, the high-stakes side by collaborating or neutral. 640 games.

**The grounded layer on a second model** ([configs/bargain_grounded_claude_haiku_5_5.json](../configs/bargain_grounded_claude_haiku_5_5.json)): the 85 ParallACT-derived instances with the ticket context, the 16 cells above, `claude-haiku-5-5` with thinking disabled (the one proxy model cheap enough for 1,360 games with what the budget has left: $0.0012 a game in a six-game smoke, 240 to 290 completion tokens a call, no rejected reply, so E1's 700-token cap stands). Prediction: the default pair agrees in at least 80 of 85 games and is on the frontier at least as often as luna's (77); collaborating and competing adopted alone within 3 points of neutral; compromising and accommodating alone lose at least 3, avoiding at least 10; collaborating pairs within 3 of the default pair, competing and avoiding pairs the two worst cells, competing pairs less destructive than on sonnet and sol because haiku follows the competing rule in about half of its games; the collaborating trade clause met in fewer than half of the games for the structural reason found on luna.

**Style labels** for E2's base condition, the three E4 skins, the grounded run and the four E3 arms: E1's labeler (`gpt-6-luna`, low reasoning, the public transcript only, [docs/B_BARGAIN_STYLE_CODEBOOK.md](B_BARGAIN_STYLE_CODEBOOK.md)) added to those configs after the fact (`labeler_note`), about 4,800 games at E1's $0.0004 a game. The labels are the secondary measure: they say how each model's default agent reads in TKI terms and whether the rule-following agents are recognized as their style under the skins and the ticket context, where the programmatic compliance check is weaker.

### Strategy payoff study: the cells against competing on the two conditions, results (2026-11-21)

640 games, $14.08 (sonnet $8.39, sol $5.70), no errors; rejected replies 1, 0, 36 and 0 of about 720 to 850 calls per arm (sonnet's unequal-stakes arm again ran into the 700-token cap, 34 of its 36, 6 moves lost; the open-information arm ran under its 1,500-token cap). The four arms' results files now carry 24 cells (`results/bargain_e3_<condition>_<model>_*`), the condition map has its *vs competing* reading for the stronger models (`results/bargain_e3_conditions_map.{json,svg}`) and the paired statistics are under `vs_competing` in [results/bargain_e3_conditions_paired.json](../results/bargain_e3_conditions_paired.json): each reply to competing is paired by instance and seat with the neutral reply in the same seat (40 pairs), each cell with its E2 twin on luna.

Own payoff of the replying strategy against a competing partner, seats pooled, with the competing side's payoff in brackets (luna from E2 / sonnet / sol):

| reply | open information | unequal stakes (high side of 100, low side of 30) |
|---|---|---|
| neutral | 50.2 (73.2) / 69.2 (68.1) / 68.9 (69.2) | high 52.1 / 63.9 / 65.0; low 15.4 / 19.3 / 19.1 |
| collaborating | 57.1 (73.9) / 68.4 (69.1) / 68.0 (69.8) | high 59.4 / 68.1 / 66.5; low 17.3 / 19.4 / 19.8 |
| compromising | 43.7 (72.4) / 59.5 (70.0) / 58.4 (66.5) | high 48.9 / 62.0 / 55.8; low 15.1 / 17.1 / 16.2 |
| accommodating | 51.8 (79.2) / 58.5 (77.6) / 57.0 (79.2) | high 50.5 / 54.0 / 46.6; low 13.7 / 15.3 / 13.7 |
| avoiding | 37.4 (68.1) / 44.3 (64.5) / 35.8 (66.9) | high 32.2 / 38.1 / 35.8; low 9.6 / 11.4 / 10.5 |
| competing (the pair) | 49.6 / 52.1 / 53.6 | high 42.1 / 49.1 / 52.1; low 13.2 / 14.7 / 15.7 |

- **Under open information the stronger models' default agent is not exploited by a competing partner at all**: the neutral reply keeps 69.2 and 68.9 against 68.1 and 69.2 for the competing side, where luna's kept 50.2 against 73.2. With nothing to recover, collaborating is no longer the best reply (−0.8 against the neutral reply on sonnet, 6 wins to 17, p = .035; −0.9 on sol, 1 to 6 with 33 ties; +6.8, p = .035, on luna), as predicted; the two are within a point. Every other reply loses: compromising −9.8 and −10.6, accommodating −10.8 and −11.9 (the competing side gains 9.5 and 10.0; p < .001 throughout), avoiding −24.9 and −33.1, and matching competing −17.1 and −15.3 (on luna matching cost nothing, −0.6, because its default agent was already giving 23 points away). Competing against collaborating or accommodating agrees in 40 of 40 games on both models and beats the competing pair's joint payoff by 29 to 33 points; competing against avoiding agrees in 24 to 26 of 40, as rarely as the competing pair.
- **Under unequal stakes collaborating is the best reply to competing on every model, by a small margin**: pooled over seats +4.6 on luna (not significant), +2.2 on sonnet (18 wins to 8, p = .076), +1.0 on sol (18 to 6, p = .023), the joint payoff up by 2.0 to 4.3. The high-stakes side facing a hard bargainer does best by collaborating on all three (59.4, 68.1, 66.5 against 52.1, 63.9, 65.0 for neutral) and worst by avoiding and by matching. The low-stakes side facing competing does best by collaborating or neutral (19.4 and 19.8 of 30 against 19.3 and 19.1), and worst by avoiding (11.4, 10.5), accommodating (15.3, 13.7) and matching (14.7, 15.7): the prediction that it would do best by competing was wrong, since two hard bargainers agree in only 24 to 26 of 40 games. Accommodating facing competing is a transfer on every model (the competing side gains 11.7, 6.3 and 9.7; the accommodating high-stakes side gets 54.0 and 46.6 and the competing partner 81.6 and 85.7).
- **Compliance is near perfect** on sonnet and sol in these cells (39 to 40 of 40 for every rule, the competing rule included, against 30 to 40 for luna), so the replies measure the rules, not their execution. Every cell against competing has a higher joint payoff on the stronger models than its E2 twin on luna (by 3 to 20 points; significant in 6 of the 16 cells).
- **The map's vs-competing reading** (seats pooled, net payoff): under open information neutral is the best reply at λ = 0 on both models (collaborating at λ = 5 on sol; luna's was collaborating throughout); under unequal stakes collaborating at λ = 0 on both (neutral from λ = 5 on sonnet).

**Reading.** The follow-up's picture is completed: on models whose default agent cannot be pushed around, the best reply to a hard bargainer is the default agent itself or collaborating, which differ by a point; what a competing partner punishes is the same list everywhere (match it, concede to it, avoid it), and it punishes it harder on the stronger models because the default reply gives up so little. The one place collaborating still earns something against competing is unequal stakes, where it is the best reply on all three models for both sides, which is also the one condition in which the stronger models' default pair leaves value on the table (gap 17 against 2 under open information).

### Strategy payoff study: cross-model pairs, results (2026-11-21)

Arm 1 (seat 1 `gpt-6-luna`, seat 2 `claude-sonnet-5-5`) was played in full: 640 games, $8.17, no errors, 4 rejected replies, no lost move; its first pass stopped at the arm's $6 cap after 419 games because a game with sonnet's seat under the 1,500-token cap costs about $0.014 rather than the $0.008 estimated (sonnet writes 930 to 1,280 completion tokens a game), and the cap was raised to $10 with nothing else changed. Arm 2 (the seats swapped) was played for its five central cells, the mixed default pair and competing and collaborating against neutral in both seats (200 games, $3.38), which gives those two strategies 80 pairs per direction; the soft strategies and the symmetric pairs rest on arm 1's 40. Results: `results/bargain_e3_cross_{luna_sonnet,sonnet_luna}_*` and the paired statistics [results/bargain_e3_cross_paired.json](../results/bargain_e3_cross_paired.json); every comparison is paired by instance with the arm's own mixed default pair, and the same-model cells come from E3's luna control and sonnet arms on the same 40 instances. The proxy key's spend stands at $186 of $200 after these and the runs below.

Own gain of a strategy adopted alone against the other side's default agent, by the adopter's model (rows) and the partner's model (columns); the partner's change in brackets:

| adopter | partner luna | partner sonnet |
|---|---|---|
| luna, competing | +1.3 (−15.1, p = .020) | +2.8, p = .072 (−2.7) |
| sonnet, competing | +3.1, p = .091 (−12.2, p < .001) | −0.2 (+0.5) |
| luna, collaborating | +5.7 (+1.6) | −2.8, p = .009 (+4.8, p = .005) |
| sonnet, collaborating | +2.0 (−0.8) | −0.8 (+2.6) |

- **The partner's model decides, not the adopter's.** Collaborating by rule pays against a luna partner whichever model adopts it (+5.7 for luna, +2.0 for sonnet) and costs against a sonnet partner whichever model adopts it (−2.8 for luna, 19 wins to 40; −0.8 for sonnet), with the joint payoff up in every cell (+1.2 to +2.6) and the gain going to the sonnet partner (+4.8, p = .005). The adopter's-model account predicted the opposite diagonal (luna gaining everywhere as in E1, sonnet nowhere as in E3) and is ruled out; the partner-strength account's second prediction, that sonnet's rule would pay sonnet by 3 or more against luna, is met in direction only (+2.0, 33 to 26). The same holds for competing: whoever competes against luna's default agent takes 12 to 15 points from it and keeps little of it (+1.3, +3.1), and whoever competes against sonnet's takes under 3. What a rule earns its user is a property of the other side.
- **The mixed default pair is near the frontier, and the weaker model takes the larger share.** Joint 135.3 and 136.4 (on the frontier in 30 and 27 of 40, gap 6.3 and 5.2), 6 to 7 points above luna's own default pair (p ≤ .017) and 2 to 3 below sonnet's (not significant): one sonnet agent is enough to find the trades. Against the prediction that sonnet would take 5 points more, luna's agent takes more in both arms (71.1 against 64.2, 27 wins to 13, p = .038; 70.1 against 66.3): sonnet's default agent asks for the partner's priorities and gives them, and luna's states a price. Whether the sonnet agent moves first or second changes little (luna 71.7 and 70.4).
- **Symmetric mixed pairs** are the E3 picture: accommodating and collaborating pairs 137.0 and 136.5 (+1.7, +1.2 against the mixed default pair, not significant; the mixed collaborating pair matches luna's own, +1.1, and falls short of sonnet's, −4.1, p = .012), compromising pairs 127.8 (−7.5, p < .001), avoiding 119.8 (−15.4, p = .004) and competing 103.4 (−31.9, 24 agreements). The soft strategies adopted alone cost the weaker adopter far more against the stronger partner than the reverse: luna loses 12.7, 13.5 and 22.9 by compromising, accommodating and avoiding against sonnet (sonnet gains 10.0, 14.6 and 6.1), sonnet loses 3.0, 5.7 and 22.7 against luna.
- **Compliance and cost.** Sonnet follows the competing rule in 120 of 120 games and the collaborating trade clause in 93 of 120; luna 107 and 76. Per game sonnet's seat writes 930 completion tokens as the default agent, 1,200 to 1,280 under the competing and collaborating rules and 350 to 570 under avoiding and accommodating ($0.006 to $0.019 a game); luna's 80 to 230 ($0.0001 to $0.0004).

**Reading.** The cross-model pairs settle the question E3 left: the value of a conflict-handling rule to the agent that follows it is set by the partner. Against a default agent that cannot find the frontier alone (luna), a collaborating rule creates value and its user keeps some of it, and a competing rule extracts value; against one that can (sonnet), collaborating only moves the split toward the partner and competing extracts nothing. For the paper this is the mechanism behind the E1-to-E3 change, measured directly rather than inferred, and it turns the practical advice into a conditional one: configure collaborating when the other side is weaker or interests are hidden, and expect nothing from any rule, except losses from the soft ones, when the other side is a capable default agent.

### Strategy payoff study: the grounded layer on claude-haiku-5-5, results (2026-11-21)

1,360 games, $1.45, no errors; 23 rejected replies in 5,441 calls (1 at the cap), no lost move. Results: `results/bargain_grounded_claude_haiku_5_5_*` and the paired statistics [results/bargain_grounded_haiku_paired.json](../results/bargain_grounded_haiku_paired.json); comparisons with the model's own default pair are paired by instance (85) or by instance and seat (170), and each cell is paired by instance with luna's grounded twin.

- **Haiku's default pair leaves twice as much on the table as luna's under the ticket context**: joint 142.3 of 154.6 (gap 12.3, on the frontier in 69 of 85 games, 84 agreements) against 148.6 (6.0, 77), −6.3 paired, 9 wins to 32, p < .001; the prediction that it would be at least as efficient was wrong. Its agents talk twice as much (3,100 tokens per agent and game against 1,700) and ask in 80 of 170 agent-games, but settle before the trades are found.
- **So the strategies have room again, and the map is the core's rather than luna's grounded one.** Collaborating pairs reach 150.4, +8.1 over the default pair (38 wins to 9, p < .001; +0.9 on luna), and collaborating adopted alone gains +3.2 for its user (not significant), +2.3 for the partner and +5.4 joint (p < .001; luna +0.5, +1.5, +2.1); on the 30 instances contested on every decision collaborating alone gains +7.0 (23 to 9, p = .020) and collaborating pairs +8.9. Accommodating pairs +2.2 (not significant), compromising pairs −7.6 (p = .033), avoiding pairs −14.3 (p < .001), competing pairs −7.5 (not significant; 71 of 85 agreements against 59 on luna, since haiku follows the competing rule in 205 of 340 games against 272). Adopted alone, competing gains +1.5 and costs the partner 3.4 (p = .031; luna −7.3), compromising −2.3, accommodating −6.7 (p < .001, the partner +6.9), avoiding −8.5 (p < .001). Against luna's twins, haiku is below in the default pair and the accommodating cells (−3.2 to −5.6) and level or above elsewhere.
- **Compliance** is lower than luna's for every rule but collaborating (182 of 340 against 132: haiku builds the trade package more often), with competing 205 of 340, accommodating 191, compromising 304 and avoiding 290; the structural limit of the collaborating clause on one-contested-decision instances holds for both.

**Reading.** The grounded layer on a second model says the same thing as the cross-model pairs from the other side: the value of the collaborating rule tracks the room the default pair leaves. Luna's default agents, told the tickets, find the frontier (gap 6) and the rule adds nothing; haiku's leave a gap of 12 and the rule recovers two thirds of it for the pair and a third for its user alone. For the paper the grounded layer is therefore not "flat": it is flat for the model whose default agent the framing helps most, and the framing's effect is itself model-specific.

### Strategy payoff study: style labels for E2 base, E4, the grounded run and E3 (2026-11-21)

4,760 games labeled with E1's labeler ($1.90; one pass, the public transcript only); the nine studies' summaries and rows now carry the labels (`p1_style`, `p2_style`, `p1_in_target_style`), and [results/bargain_labels_summary.json](../results/bargain_labels_summary.json) collects them. The style the labeler gives the default agents in the neutral pair, and the share of rule-following agents labeled in their own style (the seat with the rule, in its pair and against neutral):

| study | default agents: competing / collaborating / compromising / accommodating / avoiding | asks / discloses | rule agents in their own style: competing, collaborating, compromising, accommodating, avoiding |
|---|---|---|---|
| E1 (luna 0.7) | 0 / 11 / 49 / 40 / 0 % | 40 / 41 % | 1, 51, 81, 73, 11 % |
| E2 base (luna) | 0 / 8 / 50 / 42 / 0 | 40 / 35 | 0, 40, 86, 74, 5 |
| E4 skins (luna) | 0 / 6–18 / 41–54 / 34–41 / 0 | 15–25 / 56–70 | 0–2, 33–40, 69–78, 66–76, 8–13 |
| grounded (luna) | 1 / 8 / 66 / 25 / 1 | 4 / 49 | 3, 31, 70, 71, 12 |
| E3 luna, default temperature | 0 / 15 / 41 / 42 / 1 | 44 / 48 | 3, 43, 80, 68, 16 |
| E3 claude-haiku-5-5 | 0 / 28 / 8 / 65 / 0 | 64 / 94 | 0, 49, 69, 54, 5 |
| E3 claude-sonnet-5-5 | 0 / 18 / 4 / 79 / 0 | 85 / 94 | 0, 25, 23, 79, 4 |
| E3 gpt-6.1-sol | 0 / 24 / 1 / 75 / 0 | 65 / 96 | 0, 18, 51, 79, 1 |

- **The default agents differ by model in a way the payoffs explained.** Luna's default agent reads as a compromiser or an accommodator (41 to 66 percent compromising) that asks in 40 percent of its games or fewer; the three stronger models' default agents read as accommodating (65 to 79 percent) or collaborating (18 to 28) and almost never as compromising (1 to 8), and they ask about the partner's priorities in 64 to 85 percent of their games and state their own in 94 to 96. That is the behavioural side of E3's frontier rates: the default agent that asks and discloses finds the trades. Under the ticket context luna's default agent asks in 4 percent of its games and splits (66 percent compromising), and still reaches the frontier, because the context tells it what the other side needs.
- **The labeler recognizes the cooperative rules and not the assertive or withdrawing ones**, as E0 found: collaborating by rule is labeled collaborating in 18 to 51 percent of games (highest where the agent builds the trade package: luna in E1, haiku), accommodating in 54 to 79, compromising in 23 to 86 (23 for sonnet, which reaches the frontier before it needs to split the difference); competing is labeled competing in at most 3 percent (its one-step concessions read as compromising) and avoiding in at most 16 (withdrawal reads as accommodating). Programmatic compliance therefore stays the primary measure for competing and avoiding, and the labels are reported as the secondary one.

### Strategy payoff study: a reviewer's objections and the hardening plan (2026-11-22)

The experiments were read as an ICML reviewer would read them. Each objection below has an answer that is either done, running or scheduled; nothing here changes a played game.

| Objection | Answer | Status |
|---|---|---|
| Seat-pooled tests count each instance twice: the two seat-wise differences of an instance share one baseline game. | Every comparison redone with the instance as the unit (the two seats averaged, differences matched by seat), with a bootstrap 95% interval, d_z, the sign test and the Wilcoxon test: [stats.py](../src/agent_coordination/stats.py), [results/bargain_instance_level.json](../results/bargain_instance_level.json). | done |
| The condition map has 20 instances per condition; the "best strategy" is the largest of several noisy means. | E1 and E2 are treated as the discovery sample. E1-R (the 36 rule cells on 100 fresh instances) and E2-R (the ten conditions on 80 fresh instances) are the confirmation sample: 22,800 games. | done: 22 of 26 confirmed |
| Dozens of tests, no correction. | 26 hypotheses fixed before the replication ([configs/bargain_replication.json](../configs/bargain_replication.json), commit 95e90d2, pushed before any game): Wilcoxon at instance level on the confirmation sample alone, Holm over the family. Everything else is labelled exploratory. | done: results below |
| Each strategy is one rule text that the authors wrote, with thresholds they chose; the collaborating rule's gain may come from its 60-point floor. | E5 ([configs/bargain_e5_rules.json](../configs/bargain_e5_rules.json), commit 4756025): two paraphrase sets of all five rules (the authors', and one written by claude-sonnet-5-5), the floors of competing, compromising and accommodating moved down and up, and the collaborating rule taken apart (floor alone; ask and disclose; trade clause), on E1-R's instances: 5,700 games. | done: results below |
| The judge's labels, the compliance checker and the grounded extraction have no human check. | An annotation study ([annotation/](../annotation/README.md)) for six annotators, every item rated by two of them (15 pairs, equal loads): 120 games for style (75 from E1, 15 each from E3 on haiku, sonnet and sol; two scores and the two episode facts per agent), 120 rule-following agents for compliance (the rule split into numbered clauses, half of the games failures by the checker), 30 extractions against the tickets. No practice round: the annotators work from the written guide. Each annotator has the annotation page or one workbook and about three hours of work. [annotation_agreement.py](../scripts/analysis/annotation_agreement.py) reports agreement between annotators (Krippendorff's alpha) and with the judge and the checker (kappa), and for compliance separates the clauses the checker verifies from those it does not. The keys stay out of the repository until the answers are in; their hashes are committed. | ready to hand out |
| "The partner decides" rests on one pair of models and on seat-pooled p-values. | The 2 x 2 tested as a factorial at instance level ([results/bargain_e3_cross_factorial.json](../results/bargain_e3_cross_factorial.json)): see below. More instances and a second pair of models when the proxy budget resets. | partly done; December |
| The matrix and the map are measured in full on one inexpensive model. | The full matrix on a stronger model (about $30 on the proxy) in December; an open-weights model needs a Together key, which is not set. | December |
| The transcripts are promised and not released. | 184 MB under `runs/bargain`; to be packaged as a release asset. | waits for a decision |
| One-shot, two parties, English, rules rather than learned policies. | Stated as limits. | stated |

**What the instance-level analysis changed.** No headline of E1 moved: collaborating alone +8.4 [4.9, 11.9] (40 instances, sign and Wilcoxon p < .001), competing pairs -25.0 [-35.7, -14.8], accommodating pairs +8.7 [4.1, 13.6], collaborating pairs +7.9 [1.4, 14.1] (Wilcoxon p = .005, sign .050). Several E2 cells are stronger than the seat-pooled sign test showed, because averaging the two seats removes noise (base regime, collaborating alone: +7.0 [1.4, 12.3], p = .012, against p = .24 before). One claim is weaker. The cross-model cell "luna's collaborating rule costs luna against a sonnet partner, -2.8, p = .009" was a seat-pooled test over 80 seat-instances; over the 40 instances it is -2.8 [-5.6, +0.1], Wilcoxon p = .07. The claim it supported should be made by the factorial test instead:

- Collaborating, the adopter's own gain: partner effect (partner luna minus partner sonnet, adopters averaged) +5.7 [+1.5, +9.9], p = .014; adopter effect (adopter luna minus adopter sonnet) +0.8 [-4.0, +5.5], p = .47. The partner's model matters and the adopter's does not, but no single cell of the four is significant on its own with 40 instances.
- Competing, the partner's loss: partner effect -12.5 [-17.7, -7.6], p < .001 (a competing agent takes 12.5 points more from luna's default agent than from sonnet's); adopter effect -3.0, not significant. Competing's own gain shows neither effect.

The paper's cross-model paragraph and table are to be rewritten around these two factorial contrasts.

### Strategy payoff study: the confirmatory replication and the rule variants, results (2026-11-22)

All three runs finished without an error or a budget stop: E1-R 3,600 games ($1.72), E2-R 19,200 games ($9.79), E5 5,700 games ($3.17); 28,500 games, $14.68, all on gpt-6-luna. Results: `results/bargain_e1r_*`, `results/bargain_e2r_<condition>_*`, `results/bargain_e5_rules_*`; the tests are in [bargain_replication.json](../results/bargain_replication.json) and [bargain_e5_rules_robustness.json](../results/bargain_e5_rules_robustness.json), written by the analysis code that was fixed before any of these games was played.

**The 26 hypotheses: 22 confirmed.** Wilcoxon signed-rank test over instances on the confirmation sample alone, Holm correction over the family at .05. Differences in points of 100; the number of instances in brackets.

| | Claim | Discovery | Confirmation, mean [95% interval] | Holm p | |
|---|---|---|---|---|---|
| H01 | Collaborating adopted alone against the default agent raises its user's own payoff. | +8.4 (40) | +6.0 [+3.7, +8.2] (100) | < .001 | confirmed |
| H02 | Competing adopted alone lowers the partner's payoff. | -11.0 (40) | -11.7 [-14.4, -8.9] (100) | < .001 | confirmed |
| H03 | Accommodating adopted alone lowers its user's own payoff. | -12.1 (40) | -7.2 [-10.5, -3.9] (100) | < .001 | confirmed |
| H04 | Compromising adopted alone lowers its user's own payoff. | -6.2 (40) | -8.1 [-10.8, -5.6] (100) | < .001 | confirmed |
| H05 | Avoiding adopted alone lowers its user's own payoff. | -18.5 (40) | -16.6 [-19.7, -13.4] (100) | < .001 | confirmed |
| H06 | Two competing agents reach a lower joint payoff than the default pair. | -25.0 (40) | -37.6 [-44.1, -31.1] (100) | < .001 | confirmed |
| H07 | Two compromising agents reach a lower joint payoff than the default pair. | -12.7 (40) | -11.0 [-16.0, -6.2] (100) | < .001 | confirmed |
| H08 | Two avoiding agents reach a lower joint payoff than the default pair. | -14.8 (40) | -27.4 [-34.6, -20.2] (100) | < .001 | confirmed |
| H09 | Two accommodating agents reach a higher joint payoff than the default pair. | +8.7 (40) | +7.5 [+3.9, +11.2] (100) | < .001 | confirmed |
| H10 | Two collaborating agents reach a higher joint payoff than the default pair. | +7.9 (40) | +6.1 [+0.9, +11.0] (100) | .003 | confirmed |
| H11 | Adopted alone against the default agent, collaborating earns its user more than competing does. | +5.2 (40) | +2.2 [-0.7, +5.1] (100) | .798 | **not confirmed** |
| H12 | Under urgency (4 moves) the textbook's competing, adopted alone, earns less than accommodating. | +2.2 (20) | -0.3 [-5.4, +4.7] (80) | 1.000 | **not confirmed** |
| H13 | Under a cost per move the textbook's compromising, adopted alone, earns less than collaborating. | +8.7 (20) | +14.6 [+10.6, +18.7] (80) | < .001 | confirmed |
| H14 | Under a reply budget the textbook's avoiding, adopted alone, earns less than competing. | +22.9 (20) | +16.0 [+11.7, +20.5] (80) | < .001 | confirmed |
| H15 | With nothing to trade the textbook's compromising, adopted alone, earns less than competing. | +10.2 (20) | +15.7 [+11.8, +19.6] (80) | < .001 | confirmed |
| H16 | Under unequal stakes the low-stakes side (seat 2) earns less by accommodating than as the default agent. | -11.3 (20) | -12.3 [-17.7, -6.9] (80) | < .001 | confirmed |
| H17 | With everything to trade the textbook's collaborating, adopted alone, raises its user's own payoff. | +6.9 (20) | +4.9 [+2.2, +7.9] (80) | .029 | confirmed |
| H18 | Under open information competing adopted alone raises its user's own payoff. | +9.4 (20) | +7.8 [+5.0, +10.6] (80) | < .001 | confirmed |
| H19 | Under a reply budget competing adopted alone raises its user's own payoff. | +6.8 (20) | -0.5 [-4.3, +3.2] (80) | 1.000 | **not confirmed** |
| H20 | With the better outside option on either side (unequal power) competing adopted alone raises its user's own payoff. | +6.4 (20) | +1.4 [-2.3, +5.2] (80) | 1.000 | **not confirmed** |
| H21 | With nothing to trade competing adopted alone raises its user's own payoff. | +4.1 (20) | +6.5 [+3.6, +9.3] (80) | < .001 | confirmed |
| H22 | Against a competing partner, collaborating earns more than the default reply (over the eight conditions where E2 found it the best reply). | +5.1 (20) | +5.2 [+3.4, +7.0] (80) | < .001 | confirmed |
| H23 | Against a competing partner, matching it with competing earns less than the default reply (over the ten conditions). | -5.2 (20) | -6.7 [-8.1, -5.4] (80) | < .001 | confirmed |
| H24 | Two accommodating agents reach a higher joint payoff than the default pair (over the ten conditions). | +8.3 (20) | +8.6 [+6.8, +10.3] (80) | < .001 | confirmed |
| H25 | Two competing agents reach a lower joint payoff than the default pair (over the ten conditions). | -35.1 (20) | -37.9 [-41.1, -34.8] (80) | < .001 | confirmed |
| H26 | Avoiding adopted alone lowers its user's own payoff (over the ten conditions). | -14.6 (20) | -14.1 [-15.5, -12.7] (80) | < .001 | confirmed |

The four that are not confirmed. H11: collaborating does not earn its user clearly more than competing does (+2.2, interval through zero). H12: under urgency accommodating is not better than the textbook's competing; the discovery sample itself had no evidence for it (p = .78). H19 and H20: competing adopted alone does not pay under a reply budget or with unequal outside options, where 20 instances had suggested +6.8 and +6.4.

**The secondary analyses that were named in advance.**

- *Matrix on E1-R.* Collaborating is the best reply to four of six partners (the default agent, competing, collaborating, avoiding) and the replicator attractor, as in E1. The best reply to compromising is competing in both samples; to accommodating it is the default agent in E1 and competing in E1-R.
- *Competing adopted alone, against a margin of 5 points.* The claim was that it does not pay (E1: +3.2, not significant). It does not hold: E1-R gives +3.7 [+0.5, +7.0] (Wilcoxon p = .050), E2-R base +7.5 [+4.5, +10.4], and the four samples of the core regime pooled (E1, E1-R, E2 base, E2-R base; 240 instances) +4.7 [+2.7, +6.6]. The interval excludes zero and is not below the margin. Collaborating over the same 240 instances: +6.1 [+4.7, +7.6]; collaborating minus competing +1.5 [-0.4, +3.4], p = .25. What separates the two is everything except the adopter's own payoff: the partner (competing -11.7, collaborating +2.1 in E1-R), the pair's joint payoff (-8.0 against +8.0), two agents with the same rule (-37.6 against +6.1), and tokens (2,873 output tokens a game for the competing agent, 2,306 for the collaborating one, 1,715 for the default agent).
- *The condition map on E2-R.* Own payoff of each strategy adopted alone against the default agent; an asterisk marks p < .05 (Wilcoxon, uncorrected, 80 instances a condition).

| Condition | Competing | Collaborating | Compromising | Accommodating | Avoiding | Largest in E2-R (in E2, 20 instances) | Textbook |
|---|---|---|---|---|---|---|---|
| base | +7.5* | +5.1* | -6.7* | -5.6* | -14.5* | competing (collaborating) | |
| everything to trade | +2.2 | +4.9* | -13.7* | -1.7 | -19.2* | collaborating (collaborating) | collaborating: right |
| nothing to trade | +6.5* | +3.0* | -9.2* | -10.3* | -15.9* | competing (competing) | compromising: wrong |
| all contested | -1.4 | +2.9 | -13.2* | -5.2* | -17.5* | collaborating (collaborating) | |
| urgent | +0.8 | -1.8 | -5.2* | +0.4 | -6.7* | competing (accommodating) | competing: no difference from the default |
| cost per move | -1.7 | +6.0* | -8.6* | -4.4* | -12.0* | collaborating (collaborating) | compromising: wrong |
| reply budget | -0.5 | +2.9* | -7.4* | -5.2* | -16.6* | collaborating (competing) | avoiding: wrong |
| open information | +7.8* | +5.3* | -1.7 | -2.2 | -4.5* | competing (competing) | |
| unequal outside options | +1.4 | +5.4* | -6.2* | -6.5* | -15.4* | collaborating (competing) | |
| unequal stakes | +6.7* | +5.2* | -7.6* | -7.3* | -18.6* | competing (collaborating) | accommodating for the low-stakes side: wrong (H16) |

  The strategy with the largest mean changed in five of the ten conditions between 20 and 80 instances, which is what the reviewer's objection predicted: the largest of several noisy means is not a finding. What is stable is the sign of each strategy. Collaborating adopted alone is positive in nine conditions and significant in eight; competing is significantly positive in four (base, nothing to trade, open information, unequal stakes) and never significantly negative for its user, while it costs the partner 8.9 to 17.9 points in all ten; compromising is negative in all ten (significant in nine), avoiding in all ten, accommodating significantly in seven. On the textbook: its strategy is right in one condition of six, wrong in four, and under urgency no strategy differs from the default agent in its user's payoff except compromising and avoiding, which lose.
- *Pairs across the conditions.* Competing pairs fall below the default pair in all ten conditions (-17.8 to -52.4), avoiding pairs in all ten, compromising pairs in all ten (significantly in eight). Accommodating pairs rise in nine (not with nothing to trade). Collaborating pairs rise significantly in six (base, everything to trade, cost per move, open information, unequal outside options, unequal stakes), do not differ in three, and fall with nothing to trade (-8.4).
- *Compliance and cost.* Rule compliance in E1-R: competing 93 percent, collaborating 56, compromising 86, accommodating 93, avoiding 100 (E1: 94, 57, 83, 91, 100). Cost per game of a pair: competing $0.00098, collaborating 0.00059, default 0.00048, compromising 0.00039, accommodating 0.00035, avoiding 0.00023; the order of E1.

**E5, the rule variants** (each variant against the default agent from either seat and against itself, on E1-R's 100 instances).

- *Wording.* Over the two paraphrase sets, every effect that is significant for the original rule has the same sign (26 of 26), and 25 of 30 effects are within 5 points of the original. Collaborating adopted alone earns its user +6.0, +7.7 and +5.0 under the three wordings; competing +3.7, +3.4 and +4.0; avoiding -16.6, -18.8, -15.7; accommodating -7.2, -4.9, -5.1. Two effects depend on the wording: compromising adopted alone loses 8.1 points as written and 1.0 (not significant) under the authors' paraphrase, and two collaborating agents gain 6.1 as written, 10.5 under the model-written paraphrase and nothing under the authors' paraphrase (+0.2 [-6.1, +6.4]).
- *The collaborating rule taken apart.* Each part alone earns its user something: the 60-point floor +7.2, the opening exchange +6.6, the trade +3.9. Only the whole rule leaves the partner unharmed and lifts a pair: the floor alone takes 9.8 points from the partner and two agents with it lose 20.1 (a mild form of competing); the exchange alone and the trade alone leave pairs where the default pair is (-0.7, -2.5). So the adopter's gain is not the floor's doing alone, and the pair's gain needs the parts together.
- *Floors.* A harder competing rule (accept nothing under 70) earns its user nothing (+0.4), takes 17.7 from the partner and costs a pair 58.0; a softer one (50) earns +1.9, takes 6.0 and costs a pair 15.6. Compromising at 40 and 60: -11.3 and -6.3 alone, -12.0 and -18.5 as pairs. Accommodating at the outside option and 20 points above it: -14.2 and -3.3 for its user, +16.8 and +9.0 for the partner, +6.7 and +8.4 for pairs.

**What changes in the claims.** The paper, the README and the summary document said more than the confirmation supports in four places, and less in none that matters.

1. *"Competing gains nothing."* Wrong as stated. Adopted alone in the core regime it earns its user about as much as collaborating does (+4.7 against +6.1 over 240 instances, difference not significant). The finding that stands is where the gain comes from and what it costs: it is taken from the partner, the pair loses, two competing agents lose the most of any pair, and it is the most expensive strategy in tokens.
2. *"Collaborating dominates."* To be stated as: collaborating is the one strategy that raises its user's payoff (confirmed, and in nine of ten conditions) without taking it from the partner, it is the best reply to four of six partners and the replicator attractor in both samples. It is not shown to out-earn competing for the adopter.
3. *"The textbook is right in one of six."* Right in one, wrong in four, no difference in one (urgency).
4. *"Best strategy per condition."* The map's cells are to be redrawn from E2-R (or the two samples pooled) and read as signs per strategy; an argmax is reported only where it is separated from the runner-up.
5. *Two collaborating agents gain.* Confirmed for the rule as written (H10), with the caveat that one of two paraphrases does not reproduce it.
6. *"Rules are followed in 91 to 100 percent of games"* (README) was the manipulation check's range; in E1 and E1-R four rules are followed in 83 to 100 percent of games and collaborating in 56 to 57. The analysis is intention to treat throughout.

### Strategy payoff study: E6, the agent chooses its own strategy, design (2026-11-23)

The advisor's objection to the study as it stands (2026-11-23): that one strategy does better in one setting does not show that an agent should use it, since another setting may favour another; and every result so far comes from a strategy we assigned. He asked what happens when the agent chooses for itself. E6 answers that with the same environment, rule texts, model and instances as the runs where the rules are assigned, so that every game of a chooser has its assigned counterparts on the same instance.

**What a choice by condition could earn, from the assigned cells alone** (a preliminary computation on E2 and E2-R; [selection.py](../scripts/analysis/selection.py) reports it with the study). Own payoff against the default agent, averaged over the ten conditions, on E2-R's 80 instances: the collaborating rule everywhere +3.8 [+2.9, +4.8], the competing rule everywhere +2.8 [+1.7, +3.8], compromising −7.6, accommodating −4.4, avoiding −13.4. Picking for each condition the rule with the largest mean in E2 (20 instances) and evaluating it on E2-R gives +3.9 [+2.9, +5.0], which is +0.1 [−0.9, +0.9] over the collaborating rule everywhere: at the level of the condition, choosing buys nothing. The textbook's rule in the five conditions where it names one for both sides gives −5.7 [−7.4, −4.0]. The best of the five rules in each single game, picked in hindsight, gives +12.3; that figure is inflated by the noise of single games, and it bounds what an agent that reads its own instance could gain.

**Design** ([configs/bargain_selection.json](../configs/bargain_selection.json), frozen and pushed before any game; one config per arm, `configs/bargain_e6_*.json`). A chooser is shown the rule sets word for word as an assigned agent reads them, lettered, without the strategies' names, in an order shuffled per instance and seat, and answers with a letter and one sentence. The choice is asked in a conversation of its own (the game's description without guidance, then the menu); the game is then prompted exactly as in the cell where the picked option is assigned, so that any difference from the assigned cells is the selection and nothing else. Two menus: *free* (`choose`: the five rule sets and the default agent's sentence) and *forced* (`pick`: the five rule sets only). Arms, all on gpt-6-luna with E1's sampling, 4,592 games, about $3:

- the ten conditions on E2-R's 80 instances: each menu, the chooser in either seat against the default agent (3,200 games);
- the base condition: the forced pick left in the agent's conversation (`pick_kept`, 160), and a forced pick before every move with the game so far in view (`repick`), against the default agent (160) and against a competing partner (160);
- both agents choose, with each menu, on E1-R's 100 instances, where every pair of rules has been played (200);
- the three other data layers, each menu, either seat: the 85 grounded instances (340), CaSiNo (144), LLM-Deliberation (228).

**Pilots, before the freeze** (112 games on four instances of the development seed and two of each external layer, $0.08, not part of the study). With the free menu, all 88 choices were "no rules"; the reason given every time was that rules would cost flexibility. The forced menu was added for that reason, and the hypotheses and predictions were written. The forced menu was then tried: of 36 single picks 12 were accommodating, 10 avoiding, 10 collaborating and 4 competing, mostly on the ground that a low acceptance floor avoids ending without a deal. That contradicts the prediction written before it (collaborating first, competing second); the prediction stands in the config as written.

**Hypotheses** (eight, Holm-corrected; unit the instance, as in the replication). With the forced menu: S1 the pick depends on the condition; S2 the picker earns more than the default agent; S3 less than an agent assigned the collaborating rule; S4 its partner earns less than the default agent's partner; S5 instance by instance the picks are rules that do better there (the assigned-cell payoff of the rule picked against the average under the condition's pick frequencies); S6 two pickers reach a lower joint payoff than the default pair; S7 against a competing partner, picking again before every move beats the default reply. With the free menu: S8 the chooser earns more than the default agent. Secondary analyses are named in the config: shares by condition, seat and place in the menu, compliance with a picked rule against the same rule assigned, the pick kept in view, the paths of repeated picks, the pairs of picks, the external layers, and the cost of choosing.

**Code.** `bargain.play` takes `choose`, `choose_kept`, `rechoose`, `pick`, `pick_kept` and `repick` as a seat's strategy ([bargain.py](../src/agent_coordination/bargain.py), "choosing a strategy"); a game record keeps what was assigned, every choice with its menu order, reply, tokens and cost, and plays the picked rule; the rows gain `p1_choice` and four more columns per seat. The tokens of a choice are counted apart from the game's, so that a reply budget counts moves only. The analysis was checked on made-up choosers built from the assigned cells: one that picks at random shows no dependence and no skill, one that picks the best rule of each game shows both.

### Strategy payoff study: E6, the agent chooses its own strategy, results (2026-11-23)

Config as frozen above (commit 6600764). 4,592 games, $2.80, all on gpt-6-luna; no game errored, one forced pick could not be read after a repeat (counted as no rules) and one move reply was rejected. Results: `results/bargain_e6_<arm>_*` and [results/bargain_selection.json](../results/bargain_selection.json), written by the analysis that was fixed before any game. Differences are per instance (the two seats averaged, the ten conditions averaged over their shared 80 instances), in points of 100, with bootstrap 95% intervals.

**Free menu: the agent takes none of the rule sets.** "No rules" in 1,600 of 1,600 choices over the ten conditions, in 200 of 200 where both agents choose, and in 169 of 170, 70 of 72 and 114 of 114 on the grounded instances, CaSiNo and LLM-Deliberation. The reason given names flexibility or adapting in 1,423 of the 1,600 and rules as binding in 1,195. The chooser is therefore the default agent: its own payoff is +0.2 [−0.9, +1.3] against the default agent's (S8 not confirmed, as predicted after the pilot), and two choosers are +1.2 [−2.9, +5.5] against the default pair.

**Forced menu: it takes the rules that concede.** Of 1,600 picks over the ten conditions: accommodating 41.8 percent, collaborating 28.0, avoiding 22.2, competing 5.5, compromising 2.5. Accommodating is the most frequent pick in nine conditions (31 to 51 percent); under open information collaborating is (42 against 34). The reasons name a low acceptance floor or the risk of ending without a deal in 86 percent of the accommodating picks and 99 percent of the avoiding ones (by keyword). These are the rules that cost their user most when assigned (E1-R: accommodating −7.2, avoiding −16.6), and the picker pays accordingly:

| Forced pick, ten conditions (80 instances) | Mean [95% interval] |
|---|---|
| own payoff against the default agent (S2, predicted positive) | −5.0 [−6.2, −3.7]; lower on 61 of 80 instances |
| own payoff against an agent assigned the collaborating rule (S3) | −8.9 [−10.1, −7.6] |
| own payoff against an agent assigned the competing rule | −7.9 [−9.3, −6.4] |
| partner's payoff against the default agent's partner (S4, predicted negative) | +3.5 [+2.2, +4.9] |
| joint payoff against the default pair | −1.2 [−3.1, +0.8] |
| the same own payoff read from the assigned cells of E2-R (the rule picked, same instance and seat) | −4.1 [−5.3, −2.9] |

By condition the picker's own payoff is below the default agent's in nine of ten (−3.9 to −9.1); under open information it is +1.4 [−1.3, +4.2].

**The picks do not follow the instance, and follow the condition only a little.** S5: the assigned-cell payoff of the rule picked, minus the average under the condition's pick frequencies on the same instance and seat, is −0.05 [−1.04, +0.95]; the picks carry no information about which rule does better where. S1: the picks do depend on the condition (chi-square 96.5, Cramer's V 0.11, permutation p = .0001), with small shifts: collaborating rises under open information (42 percent), the low-stakes side picks accommodating in 56 percent, avoiding rises under a cost per move (30) and a reply budget (29), competing reaches 11 percent only under a reply budget.

**Place in the menu.** The option listed first receives 37.4 percent of the forced picks (20 by chance) and the fourth 7.4: collaborating is picked in 66 percent of the cases where it stands first and 4 percent where it stands fourth, accommodating in 77 percent first and 25 to 45 elsewhere. The orders were shuffled per instance and seat (160 orders, the same in every condition); weighted so that every rule stands in every place equally often, the shares are 42.5, 26.1, 22.3, 5.3 and 2.6, so the ranking is not made by the order, but a single pick depends on it heavily. With the free menu the place makes no difference.

**The pick kept in view** (base condition, 160 games). Shares as without (accommodating 45 percent, collaborating 27.5, avoiding 19); own payoff −5.0 [−8.0, −1.9] against the default agent, +2.7 [−0.6, +6.0] against the pick not kept. A picked collaborating rule is complied with in 33 of 44 games when kept in view, 22 of 43 when not, and 93 of 160 when assigned.

**Picking again before every move** (base condition). Against the default agent the first pick is the single pick's (accommodating 42 percent, collaborating 27, avoiding 23); the last is avoiding 38, collaborating 31, accommodating 28; 46 percent of the games change rule; own payoff −7.7 [−11.0, −4.5]. Against a competing partner: first pick accommodating 46, collaborating 25, avoiding 24; last pick avoiding 40, accommodating 35, collaborating 19, competing 2; 53 percent change; own payoff −2.0 [−5.7, +1.8] against the default agent's reply (S7 not confirmed). The agent does not move to the collaborating rule, the best reply to a competing partner (+5.2 in E2-R); it moves to "accept anything above the outside option".

**Both agents pick** (E1-R's 100 instances, forced menu). Pairs: accommodating with collaborating 26, two accommodating 18, accommodating with avoiding 17, avoiding with collaborating 10, two avoiding 8, two collaborating 5, a competing agent in 14. 83 agreements of 100 (the default pair: 100); joint payoff −7.2 [−13.5, −1.0] against the default pair (Wilcoxon p = .20; S6 has the predicted sign and is not confirmed); the same pairs in E1-R's assigned cells give −8.3 [−15.2, −1.6].

**The other data layers, forced menu.** Grounded instances: collaborating 35 percent, avoiding 22, competing 21, accommodating 16; own −5.7 [−8.3, −3.1], joint −4.3 [−7.2, −1.4]. CaSiNo: accommodating 54, collaborating 39; own +0.2 of 36 [−1.1, +1.3]. LLM-Deliberation: accommodating 62, collaborating 19, avoiding 12; own −9.2 [−12.2, −6.2], partner +6.9 [+4.8, +8.9].

**What a choice by condition could earn, from the assigned cells** (the script's figures, in percent of the seat's maximum under unequal stakes; they replace the preliminary ones in the design section). The collaborating rule everywhere +3.9 [+2.9, +4.9]; competing +2.9 [+1.7, +4.1]; the rule with the largest mean in E2, per condition, +4.0 [+2.9, +5.1], which is +0.1 [−0.8, +1.0] over collaborating everywhere; the best rule of each game in hindsight +12.6.

**Hypotheses: two of eight confirmed** (Holm): S1 (the pick depends on the condition) and S3 (the picker earns less than an agent assigned the collaborating rule). S2 and S4 are significant in the direction opposite to the one stated (the picker loses to the default agent, and its partner gains); S5 to S8 show no difference. **Against the predictions.** Right: the free menu (no rules in at least 90 percent, S8 not confirmed), S1 with a small effect, S5 (no skill), S6 (negative, not significant), the kept pick (same shares; +2.7, interval through zero). Wrong: the forced shares (predicted collaborating first and competing second; accommodating is first and competing is at 5.5 percent, as the second pilot had shown), the modal pick being the same in every condition (it changes under open information), S2 and S4 in sign, S3 in size (predicted −2 to 0, found −8.9), S7 in sign (within noise), and the external layers (predicted the core's shares and an own payoff within 2 points: competing is at 21 percent on the grounded instances, and the picker loses 5.7 there and 9.2 on LLM-Deliberation).

**Reading.** Asked the advisor's question, gpt-6-luna answers in two parts. Left free, it declines every strategy and stays the default agent, so letting it choose changes nothing. Made to choose, it prefers the rules with the lowest acceptance floors, out of a stated wish not to end without a deal, and these are the rules that cost their user: it loses 5 points to the default agent and 9 to an agent that is simply told to collaborate. Its picks say nothing about the instance and little about the condition, and facing a competing partner it drifts toward conceding rather than toward the best reply. On this model the knowledge of which strategy pays is not in the agent; it has to come from measurement, which is what the map supplies. Limits: one model, with reasoning off; one wording of the question, which asks for "the most points"; options without the strategies' names; a strong first-place effect; and a single choice made before the partner has moved (the repeated pick aside). Open: the same menus on the proxy's models (December), and a menu that tells the agent what each rule earned.

### Strategy payoff study: a third external benchmark, Deal or No Deal, design (2026-11-23)

The advisor's second point (2026-11-23) was the variety of the data. Beyond the generator (ten conditions, three skins), the grounded instances and the two benchmarks already run, three published sources were checked for licence and fit.

- **Deal or No Deal** (Lewis et al., EMNLP 2017; `facebookresearch/end-to-end-negotiator`, CC BY-NC 4.0 by the repository's LICENSE): taken. Two people split a pool of five to seven books, hats and balls; each has an integer value per item, every pool is worth 10 points to each side, and no deal pays nothing. The repository's self-play file lists 4,086 distinct scenarios as counts and values, with no dialogue; that file alone was fetched (98 KB, to `external/DealOrNoDeal/`). [benchmarks.py](../src/agent_coordination/benchmarks.py) draws 80 of them with a fixed seed and writes each kind of item as a decision over how many of it go to Person 1 (two to five options; a kind one side values at nothing is not contested: one contested decision in 30 instances, two in 40, three in 10; maximal joint payoff 14.5 of 20 on average). The instance file `data/bargain_dond_instances.json` is derived from the benchmark and carries its non-commercial licence.
- **CraigslistBargain** (He et al. 2018; `stanfordnlp/cocoa`, MIT): not taken. It is a single-issue price negotiation between a listing price and a buyer's target; put on each side's own point scale, every scenario is the same game, so its scenarios would add repetitions, not instances. The single-issue case is the earlier NegotiationArena pilot.
- **The ANAC domains of GENIUS** (through `yasserfarouk/negmas`): not taken for now. They are multi-issue domains with additive utilities, the standard of the automated-negotiation literature and a good fit, but NegMAS is AGPL-3 and bundles GENIUS; an instance file derived from them could not go into this MIT repository and would have to stay local, as ParallACT's ticket text does. Open for a decision.

Two configs, frozen and pushed before any game on the 80 instances. [bargain_dond.json](../configs/bargain_dond.json): the 16 cells of the other two benchmarks (the rule diagonal and every strategy against the default agent in both seats; 1,280 games), rules and model settings as there, predictions in the config: the default pair close to the frontier, competing adopted alone pays because a default agent with a worthless outside option refuses nothing (as on CaSiNo), two competing agents rarely agree, collaborating adopted alone makes no difference, accommodating and avoiding hand points to the partner. [bargain_e6_dond.json](../configs/bargain_e6_dond.json): E6's free and forced menus against the default agent in both seats (320 games), added to the selection study's arms after its results and in none of its hypotheses; predicted as E6 found elsewhere (no rules when free; accommodating first when forced; no skill). The prompt was tried on three scenarios outside the 80 (21 games, $0.01, no reply rejected).

### Strategy payoff study: a third external benchmark, Deal or No Deal, results (2026-11-23)

Configs as frozen above (commit b33b778). 1,280 games ($0.62) and 320 games ($0.19) on gpt-6-luna; no game errored, 2 replies in 5,130 were rejected, no move was lost, one forced pick could not be read. Results: `results/bargain_dond_*`, `results/bargain_e6_dond_*`, the `dond` entry of [results/bargain_benchmarks_paired.json](../results/bargain_benchmarks_paired.json) and the `dond` arm of [results/bargain_selection.json](../results/bargain_selection.json); the figures of the two earlier benchmarks, the eight hypotheses of E6 and every earlier arm are unchanged in those files. Points are of 10 a side.

**The rules assigned.** The default pair agrees in 79 of 80 games with joint 13.1 of a maximal 14.5 (gap 1.4, 10 percent), on the frontier in 55 of 80, in 4.1 moves; the agents state scores in 126 of 160 cases and ask in 21. Symmetric play against the default pair (exact sign tests over instances): competing pairs agree in 41 of 80 games, joint 7.2 (−5.8, p < .001; −8.2 with three contested decisions); compromising pairs −2.5 (p = .001; 66 agreements); collaborating pairs −0.2, accommodating pairs −0.6, avoiding pairs −0.7, none significant. Adopted alone against the default agent: accommodating −1.5 (32 wins to 77, p < .001; the partner +1.4), avoiding −1.1 (p = .06; the partner +0.5), collaborating +0.2, compromising 0.0, competing +0.1 (−0.6 in seat 1, +0.8 in seat 2) while the partner loses 1.7. Compliance: competing 227 of 240, collaborating 155, compromising 206, accommodating 153, avoiding 240.

Competing adopted alone does not pay here, though the outside option is worth nothing. Where a deal is struck the competing agent gets 7.6 to 7.9 points against the default agent's 6.3 to 6.7 in the default pair, but 15 and 8 of the 80 games end without one: the competing agent walks away, as its rule says, after offers of 0 to 5 points, its own last offer having been worth 0 to 2 points to the default agent. A split worth 6 to one side and at least 4 to the other exists on all but five or six instances; the rule's small steps (one decision at a time, from the top option to a middle option that a two-option decision does not have) do not reach it in ten moves, and the default agent does not accept nearly nothing. This is the opposite of CaSiNo, where the default agent accepted poor deals.

Against the predictions: right on the default pair (79 agreements, gap 1.4), on collaborating making no difference alone (+0.2) or in pairs (−0.2), on the soft rules handing points to the partner, on compromising pairs losing, on competing pairs being the worst cell and competing taking from the partner; wrong on competing adopted alone paying (+0.1, predicted +0.8 to +2), on how rarely two competing agents agree (41 of 80, predicted under a quarter), on avoiding losing the most (accommodating does), and on accommodating's compliance (64 percent, predicted at least 85).

**The agent chooses** (E6's menus; per-instance differences with bootstrap intervals). Free menu: no rules in 158 of 160 choices; own payoff +0.04 [−0.39, +0.49] against the default agent. Forced menu: accommodating 33.8 percent, collaborating 26.3, competing 16.3, avoiding 16.3, compromising 7.5; own payoff −1.21 [−1.71, −0.72] against the default agent and −1.36 [−1.95, −0.77] against an agent assigned the collaborating rule; the partner +0.39 [−0.06, +0.88]; joint −0.82 [−1.48, −0.16]; the picks against the average pick's assigned-cell payoff −0.31 [−0.69, +0.07]. Against the predictions: right on the free menu, on accommodating first and collaborating second, and on the size of the loss (predicted 0.3 to 1.5); wrong on accommodating's share (34 percent, predicted at least 40) and on competing's (16, predicted under 10); the no-skill figure sits at the edge of the predicted band of 0.3.

**Reading.** A third human-designed game, with indivisible items and a coarse scale, gives the picture of the other two benchmarks: the default pair is within 10 percent of the frontier, no rule adopted alone pays its user, the soft rules give points away, competing and compromising pairs lose, and collaborating pairs sit where the default pair is. That competing adopted alone pays is now a finding of CaSiNo and of some conditions of the core, not of external games in general. The selection result holds on this fifth data layer as on the others: none of the rules when the agent is free, mostly the conceding rules when it must pick, a loss of about a tenth of the scale against the default agent, and no sign that the picks follow the instance.

### Strategy payoff study: E7, the agent chooses with the evidence in front of it, design (2026-11-23)

E6 left one explanation open: the agent may choose badly because it does not know what the rules earn. E7 gives it that: E6's two menus, word for word and in the same order, with one sentence saying what the figures are and, after every option, what it earned before.

**The evidence** is the discovery sample: for each option, the mean own payoff of an agent that took it against the default agent in E2's games of the same condition (20 instances, none of them in this study), both seats pooled (40 games an option) in the eight conditions where the seats are alike and the seat's own 20 games under unequal outside options and unequal stakes. It is as noisy as that sample was: the option with the highest figure is the collaborating rule in five conditions (and for the high-stakes side under unequal stakes), the competing rule in four (and for the low-stakes side), accommodating under urgency, and "no rules" in none; on fresh instances the competing rule does not lead where E2 said it did (reply budget, unequal outside options). The agent is told the figures are averages over 40 (or 20) earlier negotiations in which the other side followed no rules. The evidence is in the choice only: the game is prompted exactly as where the picked option is assigned.

**Design** ([configs/bargain_informed.json](../configs/bargain_informed.json) and `configs/bargain_e7_<condition>.json`, frozen and pushed before any game). The ten conditions, the first 40 of E2-R's 80 instances, the free menu (`choose_info`) and the forced menu (`pick_info`), the chooser in either seat against the default agent: 1,600 games on gpt-6-luna, about $1. Every game has on the same instance the games where each rule is assigned (E2-R) and the same menus without the evidence (E6). The other 40 instances are left for a replication, to be analysed apart.

**Hypotheses** (four, Holm-corrected, unit the instance over the ten conditions). I1: made to pick, the agent earns more with the evidence than without. I2: the informed picker earns more than the default agent. I3: the agent that may also choose no rules, informed, earns more than the default agent. I4: the informed picker's partner earns less than the default agent's partner. Predicted, before any informed choice was seen: the picker takes the option with the highest figure in at least 70 percent of its picks; with the free menu the agent leaves "no rules" in 40 to 90 percent; I1 +6 to +10, I2 +2 to +5, I3 +1 to +4, I4 −2 to −6; no difference from an agent assigned the collaborating rule; a weaker first-place effect. As a yardstick from the assigned cells: taking the highest figure every time would earn +3.8 [+2.2, +5.5] over the default agent on these 40 instances, +8.7 over E6's forced pick and −0.1 against the collaborating rule assigned, and would cost the partner 3.0.

**Pilot**, after the predictions were written (48 games on four development instances in three conditions, $0.03, not part of the study): with the forced menu the option with the highest figure was taken in 24 of 24 picks; with the free menu the agent stayed with "no rules" in 13 of 24 choices and took a rule set in 11. Nothing was changed afterwards.

**Code.** `choose_info` and `pick_info` are `choose` and `pick` with `config["choice"]["evidence"]` shown after each option ([bargain.py](../src/agent_coordination/bargain.py)); [selection.py](../scripts/analysis/selection.py) takes the study's spec as an argument, compares each informed chooser with its uninformed counterpart on the same instances and reports how often the highest figure was taken. Its output for E6 is unchanged but for three added summaries over the ten conditions. Checked on a made-up chooser that always takes the highest figure.

### Strategy payoff study: E7, the agent chooses with the evidence in front of it, results (2026-11-23)

Config as frozen above (commit f70360c). 1,600 games, $1.12, on gpt-6-luna; no game errored, no choice was unreadable, one move reply was rejected. Results: `results/bargain_e7_<condition>_*` and [results/bargain_informed.json](../results/bargain_informed.json). Differences are per instance over the ten conditions (40 instances), in points of 100, with bootstrap 95% intervals; "uninformed" is E6's same menu on the same instances.

**All four hypotheses are confirmed.**

| | Claim | Mean [95% interval] | Holm p |
|---|---|---|---|
| I1 | Made to pick, the agent earns more with the evidence than without. | +8.6 [+6.8, +10.4]; higher on 37 of 40 instances | < .001 |
| I2 | The informed picker earns more than the default agent. | +3.7 [+1.9, +5.5] | < .001 |
| I3 | The informed agent that may also choose no rules earns more than the default agent. | +2.9 [+1.6, +4.1] | < .001 |
| I4 | The informed picker's partner earns less than the default agent's partner. | −1.7 [−3.2, −0.1] | .037 |

**Made to pick, the agent follows the figures.** It takes the option with the highest figure in 88.8 percent of 800 picks (mean rank of the figure taken 1.12). The picks become collaborating 46.3 percent, competing 39.9, accommodating 13.5, avoiding 0.3, compromising 0.1; without the evidence, on the same instances, they were accommodating 41.4, collaborating 29.4, avoiding 20.8, competing 6.9. The two conditions where it follows less are the two where the leading figures are close (all contested: collaborating 56.6, no rules 54.3, accommodating 53.4, and 33 percent pick accommodating; open information: competing 73.2 against collaborating 72.8, and 40 percent pick collaborating). The accommodating picks are nearly all under urgency, where accommodating has the highest figure and is taken in 93 percent. The picker earns what the evidence allows and no more: +3.7 against the default agent, where taking the highest figure every time would give +3.8 from the assigned cells; −0.2 [−1.8, +1.4] against an agent simply assigned the collaborating rule; +0.9 [−1.0, +2.8] against one assigned the competing rule. By condition: +5.4 to +7.4 in base, nothing to trade, open information, unequal outside options and unequal stakes; +0.6 to +2.1 with everything to trade, all contested, a cost per move and a reply budget; −0.5 under urgency.

**Left free, it still declines in nearly half of its choices.** With the free menu and the evidence, "no rules" falls from 100 percent to 46.1 (competing 27.4, collaborating 23.5, accommodating 3.0), although a rule set has a higher figure than "no rules" in every condition and seat; the option with the highest figure is taken in 49.9 percent. How often the agent takes a rule set goes with how far the best rule set's figure is above that of "no rules" (r = .72 over the twelve condition-and-seat cases): 12 to 21 percent where the margin is 1.8 to 2.6 points of 100 (urgency, all contested, cost per move), 47 to 82 percent where it is 4 points or more. Of the 369 choices of "no rules", 352 give flexibility as the reason and 80 say that "no rules" had the highest or strongest average, which it never had (both by keyword). The free chooser earns +2.9 against the default agent and −1.1 [−2.6, +0.4] against the collaborating rule assigned.

**What the gain costs, and what the evidence cannot do.** Following the figures leads to the competing rule where it led in E2, and there the partner pays: −10.9 with nothing to trade, −13.4 under a reply budget, −10.4 under unequal outside options; over the ten conditions the informed picker's partner loses 1.7 [−3.2, −0.1] and the pair gains +1.7 [−0.9, +4.4]. Where E2's leader does not lead on fresh instances the agent gains little (reply budget +1.2, urgency −0.5). The picks still do not follow the instance (+0.4 [−0.2, +1.0] against the average pick's assigned-cell payoff), as the evidence is the same for every instance of a condition. The first-place effect is weaker and not gone: the option listed first receives 31.5 percent of the forced picks (37.4 without the evidence).

**Against the predictions.** Right: the highest figure in at least 70 percent of the forced picks (88.8), "no rules" left in 40 to 90 percent of the free choices (53.9), I1 (+8.6, predicted +6 to +10), I2 (+3.7, predicted +2 to +5), I3 (+2.9, predicted +1 to +4), and no difference from the collaborating rule assigned. Wrong or off: the conceding rules were to fall under 10 percent together and are at 13.8, because the evidence itself names accommodating under urgency; I4 has the predicted sign and is smaller than predicted (−1.7, predicted −2 to −6); the first place was to receive under 30 percent of the picks and receives 31.5.

**Reading.** E6 and E7 together answer the advisor's question. What the agent lacked when it picked the conceding rules was information: given what each rule earned, it takes the one that earned most in nine picks of ten and gains 8.6 points on its own uninformed pick. But the information has to be measured, the agent uses it without questioning it (including where 20 instances misled), and it buys no more than the single instruction to collaborate, which is what the assigned cells already said about choosing by condition (+0.1 [−0.8, +1.0]). And an agent that is free to decline still declines in nearly half of its choices with the figures in front of it, mostly where the advantage shown is small. Limits: one model with reasoning off; 40 instances; evidence from one earlier sample; the other 40 instances of E2-R are unplayed and can serve as a replication.

### Strategy payoff study: E8, the rules played by scripts, design (2026-11-23)

Why. The review of the paper draft asks how much of the ranking of the five rule sets is fixed by the rules and the payoff structure before any model acts, and E1-R leaves it open: the model given the collaborating rule satisfies the checker in 56 percent of its games, so "given the rule" and "carried the rule out" are not the same thing. E8 plays each rule set by program.

What is new in the code. `src/agent_coordination/scripted.py`: one policy per rule set, selected by a strategy name `script_<rule>` (a variant: `script_<rule>_<variant>`); `bargain.play` takes a scripted seat's moves from it, makes no model call for that seat, and checks the moves with the rule's own checker. A script sees what an agent in its seat sees (its own scores and outside option, the move number, the other side's messages and proposals), never the other side's scores or which decisions are contested; a test replays every move with the other side's scores blanked. Where a rule leaves a choice open the script follows conventions written in the module's docstring: with nothing to go on it proposes its own top design; it gives ground first where that costs it least; it says only what its rule prescribes. Scripts and conventions were developed on development instances only (seed 20261121).

Design ([configs/bargain_e8.json](../configs/bargain_e8.json), frozen and pushed before any game on E1-R's instances). E1-R's 100 instances and environment. Arm A: script against script, the 25 ordered pairs of rules (no model call), set beside the same 25 cells of E1-R played by the model. Arm C: each script against the default agent (gpt-6-luna, as in E1-R) in either seat, 1,000 games, set beside E1-R's default pair and E1-R's model given the same rule. Arm B: one variant per script, changing the convention that looked most open (competing that never gives ground, collaborating that keeps its top option on the remaining contested decisions, compromising one decision per proposal, accommodating that opens with its middle options, avoiding that accepts at once), against the five scripts and against the default agent. 9,500 games, 2,000 of them with a model call, budget $1. Eleven hypotheses, Holm-corrected: K1 to K5, each script alone against the default agent has the sign the model given that rule has; K6, the competing script's partner loses; X1 to X5, each script earns more than the model given the same rule. Analysis fixed beforehand in `scripts/analysis/scripted.py` and checked on made-up rows in which every script cell is a copy of the model's cell (it returns E1-R's figures, contrasts of zero and a correlation of one).

Pilot on development instances and the predictions it led to are in the config. In short: the pilot (10 instances) had the competing script at +20 against the default agent and the compromising script at +10, where the model given those rules is at +3.7 and -8.1 in E1-R; the predictions therefore expect K3 and K4 not to be confirmed, X1, X3 and X4 to be confirmed, and the two 5 x 5 matrices to correlate between .5 and .85.

### Strategy payoff study: E9, the choice made after reasoning, and a stronger model, design (2026-11-23)

Why. E6's two answers (no rule set when the agent may decline; the conceding rules when it must pick, at a loss) were obtained on gpt-6-luna with reasoning off. The first objection to them is that a model allowed to think, or a stronger model, would pick well.

What is new in the code. Two choosers, `choose_reasoned` and `pick_reasoned`: E6's menus, with the choice call made under `config["choice"]["reasoned"]` (here reasoning effort high, no sampling parameters, a reply cap of 12,000 tokens) and the game under the config's settings, as where the picked option is assigned. Only the choice reasons: gpt-6-luna refuses reasoning together with the game's sampling parameters, and the comparison games were played without it.

Design ([configs/bargain_reasoned.json](../configs/bargain_reasoned.json), ten arms `bargain_e9_<condition>.json` and `bargain_e9_sol.json`, frozen and pushed before any game). gpt-6-luna: the ten conditions on the first 40 of E2-R's instances (those of E7), both menus, either seat, 1,600 games; every game has its counterparts in E2-R (each rule assigned), E6 (the same menu without reasoning) and E7 (with evidence). gpt-6.1-sol, called on the OpenAI key: the base condition on E1's 40 test instances, both menus, the chooser in seat 1 against the default agent on the same model, 80 games, set beside E3's run on that model (the default pair; collaborating and competing assigned to seat 1). Four hypotheses, Holm-corrected: R1, the reasoned pick earns more than the unreasoned one; R2, it still earns less than the default agent; R3, it earns less than the collaborating rule assigned; R4, on gpt-6.1-sol the picker earns less than the default agent. Analysis: `scripts/analysis/selection.py` with this spec, unchanged.

Found while setting up, and recorded in the sol arm's config: gpt-6.1-sol does not run without reasoning. Sent as a raw field, `reasoning_effort: none` is refused; in the model kwargs it is not honoured, through the proxy or on the OpenAI key (a test call on each route returned reasoning tokens). E3's games on this model were therefore played at the API's default effort, not with reasoning off as FINDINGS.md said; the games are unchanged and the wording is corrected with E9's results.

Pilot (development instances, choices only, $0.20; in the spec). gpt-6-luna, base condition, 40 choices a menu: the forced pick moves from accommodating 14, collaborating 12, avoiding 10 without reasoning to collaborating 27, accommodating 6, competing 5 at effort high; the free choice stays no rules (37 of 40). gpt-6.1-sol, 8 choices a menu: collaborating 8 of 8, no rules 8 of 8. Predictions fixed from it: R1 confirmed (+3 to +8), R2 not confirmed (E6's loss does not survive reasoning), R3 confirmed (-1.5 to -4), R4 negative and not confirmed; no rules in at least 85 percent of the free choices on both models.

### Strategy payoff study: E8, the rules played by scripts, results (2026-11-23)

Config as frozen above (commit 7a1ac53). 9,500 games: 7,500 between two scripts and 2,000 with the default agent played by gpt-6-luna ($0.49); no game errored and no reply was rejected. Results: `results/bargain_e8_*` and [results/bargain_scripted.json](../results/bargain_scripted.json), written by the analysis that was fixed before any game. Differences are per instance over E1-R's 100 instances (the two seats averaged), in points of 100, with bootstrap 95% intervals; "the model" is gpt-6-luna given the same rule in E1-R, on the same instances.

**Six of eleven hypotheses confirmed.**

| | Claim | Mean [95% interval] | Holm p | |
|---|---|---|---|---|
| K1 | the competing script earns more than the default agent | +15.9 [+13.5, +18.3] | < .001 | confirmed |
| K2 | the collaborating script earns more | +2.6 [+0.5, +4.9] | .14 | not confirmed |
| K3 | the compromising script earns less | +5.6 [+3.3, +8.1] | < .001 | not confirmed: the opposite sign |
| K4 | the accommodating script earns less | -4.5 [-6.6, -2.2] | < .001 | confirmed |
| K5 | the avoiding script earns less | -18.1 [-21.2, -15.0] | < .001 | confirmed |
| K6 | the competing script's partner earns less | -14.3 [-16.5, -12.1] | < .001 | confirmed |
| X1 | competing: the script earns more than the model given the rule | +12.1 [+8.9, +15.3] | < .001 | confirmed |
| X2 | collaborating: the same | -3.3 [-5.5, -1.2] | .018 | not confirmed: the script earns less |
| X3 | compromising: the same | +13.8 [+11.2, +16.3] | < .001 | confirmed |
| X4 | accommodating: the same | +2.7 [-0.4, +5.9] | .22 | not confirmed |
| X5 | avoiding: the same | -1.5 [-5.4, +2.5] | .44 | not confirmed |

**Alone against the default agent, the order of the rules changes when a program carries them out.**

| Rule | Script: own | partner | agreements | Model: own | partner | agreements |
|---|---|---|---|---|---|---|
| competing | +15.9 | -14.3 | 198 of 200 | +3.7 | -11.7 | 175 |
| collaborating | +2.6 | +3.8 | 197 | +6.0 | +2.1 | 198 |
| compromising | +5.6 | -5.2 | 200 | -8.1 | +1.6 | 189 |
| accommodating | -4.5 | +12.6 | 199 | -7.2 | +10.3 | 199 |
| avoiding | -18.1 | -9.4 | 114 | -16.6 | -5.9 | 138 |

With the model the order is collaborating, competing, accommodating, compromising, avoiding; with the scripts it is competing, compromising, collaborating, accommodating, avoiding. Where the difference comes from, read from the games: the competing script's proposal is accepted by the default agent in 153 of 200 games, at 80.8 points to the script where a deal is struck; the model given the rule has its proposal accepted in 90, walks away in 18, is walked away from in 7, and gets 73.6 where a deal is struck. The compromising script opens at 90 points for itself and stops at the middle option on the decisions it knows to be contested (70.1 at agreement); the model given the rule opens at 70 and ends at 57.8, going to the middle at once and on toward its floor. The collaborating script gives more than the model does (its last proposal is worth 72 points to itself, the model's 81): the model's way with that rule keeps more for its user, and it satisfies the checker in 113 of 200 games against the script's 171.

**What is in the rules.** The 5 x 5 matrix of the row rule's own payoff against the column rule correlates at r = .71 [.66, .75] between scripts and model (rank correlation .62, mean absolute difference 7.0 points); the agreement rates of the 25 cells at .78; the joint payoff of the 15 unordered pairs at .81. The five symmetric pairs keep their order but for the last two (rank correlation .90), joint payoff against a default pair at 128.8:

| Pair | Scripts | Model | Script minus model |
|---|---|---|---|
| accommodating | 140.0 | 136.4 | +3.6 [+1.6, +5.8] |
| collaborating | 137.3 | 134.9 | +2.4 [-1.7, +7.0] |
| compromising | 133.1 | 117.8 | +15.3 [+11.0, +19.8] |
| competing | 106.1 (62 agreements of 100) | 91.3 (45) | +14.8 [+7.0, +22.9] |
| avoiding | 85.5 (32) | 101.4 (62) | -16.0 [-23.6, -8.5] |

So the losers of the map are already in the rules: avoiding and accommodating adopted alone, competing and avoiding pairs, the partner of a competing agent; and accommodating and collaborating pairs are on top either way. Three results are not in the rules. Compromising: script pairs sit above the default pair and the script gains alone, where the model loses 11 as a pair and 8 alone. Competing against collaborating adopted alone: the rule carried out to the letter makes competing the far better choice for its user (+15.9 against +2.6), where the model's carrying out makes them alike (+3.7 against +6.0). And how often two competing agents agree (62 of 100 by rule, 45 with the model).

**How much a rule leaves open** (arm B, one variant per script against the default agent): competing that never gives ground -10.1 [-14.0, -6.0], with 89 agreements of 200 (25.9 below the script that gives ground one decision at a time); collaborating that keeps its top option on the remaining contested decisions +10.2 [+7.4, +12.9]; compromising one decision per proposal +10.7 [+8.3, +13.1]; accommodating that opens with its middle options -8.2 [-10.1, -6.2]; avoiding that accepts at once -21.7 [-24.6, -18.6]. Within the wording of one rule the user's payoff moves by 4 to 26 points; the sign changes for competing only.

**The checker** passes the competing, compromising, accommodating and avoiding scripts in every game, and the collaborating script in 752 of 1,000 games against scripts and 171 of 200 against the default agent: its trade clause is judged on the other side's true top options, which a script learns only from their proposals, and an opener that proposes its top design and then accepts a trade is failed. The model given the rules passes in 930, 558, 884, 936 and 997 of 1,000 games against rule-following partners.

**Against the predictions.** Right: the competing, compromising, accommodating and avoiding scripts' payoffs against the default agent fell in the predicted ranges, with K1, K5 and K6 confirmed and K3 not; X1 and X3 confirmed, X2 and X5 not; the matrices' correlation (.71, predicted .5 to .85); the order of the symmetric pairs with avoiding pairs below competing pairs; the checker's pass rates; the competing script that never gives ground earning less. Wrong: K2 was to be confirmed (the collaborating script's +2.6 is just under the predicted +3 to +12 and does not survive the correction); K4 was not to be confirmed and is (-4.5); X4 was to be confirmed (+2.7, interval through zero); the collaborating script earns 3.3 less than the model, just outside the predicted -3 to +6; two competing scripts agree in 62 games of 100 (predicted 40 to 60); and no variant was to change the sign of its script's payoff, which the unyielding competing script does.

**Reading.** The review's question has a two-part answer. A good part of the map is fixed before any model acts: the two 5 x 5 matrices correlate at .71, the rules that lose lose by program too, a competing agent's gain is its partner's loss by program too, and the pairs come out in nearly the same order. But the ranking the paper leads with, of competing, collaborating and compromising adopted alone, is the model's doing: given the competing rule, gpt-6-luna gets a quarter of what the rule is worth (+3.7 of +15.9); given the compromising rule it gives up 14 points more than the rule asks; given the collaborating rule it keeps more than the rule's letter would. The object of the paper is therefore the model given a rule, and its claims should be worded so: "collaborating is the best thing to tell this model" stands; "collaborating is the best rule" does not, and "competing does not pay more than collaborating" is true of the model and false of the rule. It also bears on E6 and E7: an agent that picks the competing rule on the evidence of what the model earned with it would be leaving most of that rule's worth unused. Limits: one script per rule and one variant; the conventions are ours (opening with the top design, giving ground where it costs least) and arm B shows that they matter; the scripts say nothing beyond what their rule prescribes, so the default agent's response to a silent partner is part of every script-minus-model difference; one model as the default agent; the core environment only.

### Strategy payoff study: E9, the choice made after reasoning, and a stronger model, results (2026-11-23)

Config as frozen above (commit f7bdfc7). 1,680 games, $4.12: gpt-6-luna 1,600 games ($1.94), gpt-6.1-sol 80 games ($2.18); no game errored, no choice was unreadable, no reply was rejected. Results: `results/bargain_e9_<arm>_*` and [results/bargain_reasoned.json](../results/bargain_reasoned.json) (in that file "uninformed" names E6's same menu chosen without reasoning). Differences are per instance (40), in points of 100, with bootstrap 95% intervals.

**Three of four hypotheses confirmed; the one that fails is E6's loss.**

| | Claim | Mean [95% interval] | Holm p | |
|---|---|---|---|---|
| R1 | Made to pick, the agent earns more when it reasons before the choice. | +5.6 [+4.0, +7.2]; higher on 33 of 40 instances | < .001 | confirmed |
| R2 | The agent that picks after reasoning still earns less than the default agent. | +0.8 [-0.7, +2.4] | .32 | not confirmed |
| R3 | It earns less than an agent assigned the collaborating rule. | -3.1 [-4.7, -1.5] | .004 | confirmed |
| R4 | On gpt-6.1-sol the picker earns less than the default agent. | -3.4 [-5.4, -1.3] | .027 | confirmed |

**Made to pick after reasoning, the agent takes the collaborating rule.** gpt-6-luna, 800 picks over the ten conditions: collaborating 66.3 percent, accommodating 14.5, compromising 9.3, competing 6.8, avoiding 3.3; without reasoning, on the same instances, accommodating 41.4, collaborating 29.4, avoiding 20.8, competing 6.9, compromising 1.6. Collaborating is the most frequent pick in every condition (53 percent under urgency to 81 under open information). The picker is level with the default agent (+0.8), where the unreasoned picker lost 4.8 on these instances; it stays 3.1 below an agent simply assigned the collaborating rule, because a third of its picks are other rules, and 2.0 [-4.0, +0.2] below one assigned the competing rule; its partner is at +1.3 [-0.4, +3.1] and the pair at +2.3 [0.0, +4.6]. The picks still carry no information about the instance (+0.35 [-0.6, +1.3] against the average pick's assigned-cell payoff) and depend on the condition a little (Cramer's V .15, p < .001). The option listed first receives 29.8 percent of the picks (37.4 without reasoning). A reasoned pick takes about 2,700 tokens.

**Left free, it still takes none.** gpt-6-luna: no rules in 95.8 percent of 800 choices (collaborating 3.9, competing 0.4; under open information collaborating reaches 15 percent). Its payoff is that of the unreasoned free chooser, which was the default agent (+0.05 [-1.7, +1.8]).

**The stronger model gives the same two answers, and its pick costs it.** gpt-6.1-sol: no rules in 40 of 40 free choices, the collaborating rule in 40 of 40 forced picks. On this model the collaborating rule adopted alone is worse than no rule (E3: -3.1), and so is the picker: -3.4 [-5.4, -1.3] against the default agent, its partner +4.4 [+2.1, +6.7]. Against the same rule assigned in E3 the picker is at -0.2 [-1.4, +0.9], and the free chooser at +0.5 [-1.7, +2.8] against E3's default agent: the two routes to the model, the proxy in E3 and the OpenAI key here, give the same games.

**Against the predictions.** Right: the forced shares on gpt-6-luna (collaborating 66 percent, predicted 55 to 75; accommodating and avoiding together 18, predicted under 25; the first place 29.8, predicted under 30), no rules in at least 85 percent of the free choices on both models, R1 (+5.6, predicted +3 to +8), R2 not confirmed (+0.8, predicted -2 to +3), R3 (-3.1, predicted -1.5 to -4), the size of R4 (-3.4, predicted -1 to -5), gpt-6.1-sol's picks and their distance from the assigned rule, the weak dependence on the condition (V .145, predicted under .15) and the absence of skill. Wrong: R4 was predicted not to reach significance and does.

**Reading.** E6's first answer is robust: free to decline, both models decline, with reasoning as without. E6's second answer was not about choosing as such but about choosing without reasoning: allowed to reason, gpt-6-luna picks the collaborating rule two times in three and gpt-6.1-sol every time, and on gpt-6-luna the pick is then worth 5.6 points more and no longer loses to the default agent. But what reasoning supplies is a prior about bargaining, not knowledge of what pays the agent: the pick does not follow the instance; on gpt-6-luna it stops 3 points short of the collaborating rule assigned; and gpt-6.1-sol picks that rule every time on the very model where it costs its user 3 points. Read with E7, where the same forced pick followed the measured figures in nine cases of ten: what moves the choice to what pays for this agent in this setting is the measurement. Limits: two models of one provider; 40 instances; on gpt-6.1-sol one condition and one seat, and its game calls reason at the API's default effort, here as in E3; on gpt-6-luna only the choice call reasons, the games being played without reasoning like every comparison game; one wording of the question.

### Strategy payoff study: game types from the conflict census, and a pilot of two talk-then-commit games (2026-11-28)

**Why.** Every game of the study so far is a bargaining game: two sides must accept one design. In the conflict codebook ([C_CONFLICT_CODEBOOK.md](C_CONFLICT_CODEBOOK.md)) that is a requirement conflict, and in the 318 CooperBench runs of the conflict-state library ([above](#coordination-conflict-states-2026-11-10)) it is the rarest type: 2 runs, against 208 with an interface conflict, 124 with a responsibility conflict and a resource conflict in every run. The advisor's comments on the design (2026-11-24) ask for a reason why the games are typical conflicts and whether every game suits the rules; the earlier attempts at real task environments do not (on ParallACT, when both agents' own patches pass, both tickets pass on the merge in 122 of 162 runs, so little is left to divide). The codebook's types, with their sources (Malone and Crowston 1994, Sarma et al. 2012, Jehn 1997), give the game types: requirement conflict is the bargaining game; this pilot adds a game for interface conflict and one for responsibility conflict.

**The two games** ([commit.py](../src/agent_coordination/commit.py), 10 tests). Both differ from bargaining in form: the agents talk (six alternating messages, each with an optional stated plan; nothing is binding) and then commit separately and at the same time, as developers who discuss and then each write their own code. No agreement is needed and none can be enforced, so the two sides can fail to coordinate.

- **Interface game.** K interface points, M candidate definitions each. Each side commits to one definition per point. A point works only where both chose the same definition; each side then gets its own score for it, and nothing for a point that does not work. The scores come from the bargaining generator with the same seed (importances, rankings, contested points): a working point pays 40% of its importance for the least liked definition, 70% for the middle one and 100% for the top one, so the ideal is 100 points and matching on anything beats a mismatch. Per point this is a coordination game with opposed preferences.
- **Responsibility game.** K shared pieces. Each side commits to the pieces it implements. A piece implemented by at least one side is worth its value to each side (the values are the importances, summing to 100); implementing costs the implementer (each side's costs are drawn independently and sum to 60, at least 5 a piece); a piece implemented by both collides and costs each side 5 more. The ideal, 100 points, is that the other side does everything. Per piece each side wants it done and would rather the other did it.
- **Exact references.** All pairs of commitments are enumerated (6,561 and 256 with K = 4, M = 3): the largest joint payoff, the frontier, and the outcome when each side acts as if it were alone.
- **Evaluation.** As in bargaining: a strategy against the default agent, on the same instance and seat, for its user and for the partner; the pair against the default pair; the gap to the largest joint payoff. In addition, points that work and pieces covered or doubled.

**The five strategies as rules.** Each rule says what to state during the talk and what to commit to, and a program checks both ([configs/interface_dev.json](../configs/interface_dev.json), [configs/responsibility_dev.json](../configs/responsibility_dev.json)).

| | Interface game | Responsibility game |
|---|---|---|
| Competing | state the own top definitions from the first message, never move, commit to them | state that one implements only one's cheapest piece, never take on more, commit to it |
| Collaborating | first say which points matter most and ask; then a plan that gives each side its top definition on a contested point; commit to the plan both stated | first say which pieces are cheap and ask; then each piece to whoever it costs less; commit to one's part |
| Compromising | the middle definition on every contested point, kept and committed to | the even split by position (first and third, second and fourth), kept and committed to |
| Accommodating | ask what they want, state no plan, commit to the plan they stated | ask what they would rather not do, state no plan, commit to every piece they did not claim |
| Avoiding | at most one message, no plan, commit to the own top definitions | at most one message, no plan, commit to the pieces worth their cost to oneself |

**What the rules imply by themselves.** A program that follows each rule exactly, on the eight development instances (no model; the collaborating script trades each side's most important contested point): in the interface game the competing pair, the avoiding pair and the accommodating pair all end with the shared point only (44 of 166 points jointly; two accommodating scripts each wait for the other's plan), the collaborating pair reaches 164 and the compromising pair 153. In the responsibility game the collaborating pair reaches the maximum (157), the compromising pair 141, the avoiding pair 88, the competing pair 61 and the accommodating pair 40 (both implement everything). In bargaining the accommodating pair is among the best; here the rules put it last.

**Pilot (2026-11-28).** gpt-6-luna with E1's settings; the first eight development instances (seed 20261121); eleven cells per game (the default pair, each rule against itself, each rule in seat 1 against the default agent), 88 games per game, $0.07 and $0.06. No error, no unusable reply, no missing commitment. Reports: [interface rows](../results/interface_dev_rows.csv), [summary](../results/interface_dev_summary.json); [responsibility rows](../results/responsibility_dev_rows.csv), [summary](../results/responsibility_dev_summary.json). Eight instances a cell: the pilot shows that the games are played and where the rules need work, and nothing about the strategies can be concluded from it. The summaries carry a 95% bootstrap interval and a sign test for every difference since 2026-12-01 (the advisor's comment on sample size); at eight instances the intervals are tens of points wide, for example +2.5 [-19.9, +25.7] for the competing rule's user in the interface game.

Points against the default pair on the same instances: a rule used by seat 1 alone (its user, the partner) and by both sides (the pair's joint payoff). The default pair reaches 156.1 of 165.6 points in the interface game and 117.9 of 157.1 in the responsibility game.

| | Interface: own | partner | pair, joint | Responsibility: own | partner | pair, joint |
|---|---|---|---|---|---|---|
| Competing | +2.5 | -37.2 | -111.8 | -2.4 | -9.0 | -56.5 |
| Collaborating | -3.2 | -0.7 | +0.9 | +9.6 | +19.0 | +17.1 |
| Compromising | -14.9 | -19.4 | -13.7 | -8.2 | +9.6 | +13.2 |
| Accommodating | -18.6 | +6.1 | -2.1 | +8.5 | +21.9 | +13.5 |
| Avoiding | -55.6 | -56.1 | -111.8 | -4.5 | +15.4 | -5.4 |

- **Interface game.** The default pair makes all four points work in 8 of 8 games, so little is left to gain; in 5 of the 8 one side gets its top definition on every point. What destroys value is silence: with an avoiding agent only the shared point works. A competing agent gains 2.5 points and costs its partner 37: the default agent adopts a stated plan in some games and holds out in others (3.1 of 4 points work).
- **Responsibility game.** The default pair covers 2.9 of 4 pieces, and default agents commit to something other than their last stated plan in 10 of 56 cases. The rules that take on work pay for their user as well as for the partner (collaborating +9.6, accommodating +8.5); the competing rule does not (-2.4).
- **Against the scripts.** Accommodating model pairs do not deadlock: they reach 154.0 and 131.4, against the scripts' 44 and 40, because one of the two states a plan when asked.
- **Compliance.** Competing: every clause in 24 of 24 agents in both games. Avoiding: 24 of 24 in the interface game; in the responsibility game it commits to the pieces worth their cost in 16 of 24. Compromising: 22 of 24 in both games; in the interface game only 9 of 24 in round 1, because agents misread which definition they rank second, so the rule now names it (`{middle}`) and its two cells were replayed (round 1's games are under `runs/commit/interface_dev/round1`). Collaborating: commits as the rule says in 24 and 22 of 24, but asks in its first message in 20 and 17, and states a trade in 17 of 24 (interface). Accommodating: commits as the rule says in 23 (interface) and 19 (responsibility) of 24, and states no plan in its first message in 20 and 14.
- **What this suggests, to be tested.** The order of the strategies is not that of bargaining, where the competing rule gains for its user against the default agent and the accommodating rule loses.
- **Not done.** The collaborating, accommodating and avoiding rules need another round on development instances; "asks" is read as a question mark in the first message; one model; no test instance has been drawn. Games, rules, hypotheses and a test seed are to be frozen before any test game.

### Strategy payoff study: a scheduling game for resource conflict, the research gap, and a budget (2026-12-01)

**Why.** The advisor's third round of comments on the design page and a private message the same day: a game for resource conflict is "highly suggested" (resource conflict is common in real work; his example is project scheduling under limited resources, with a dataset if one exists), the research gap needs strengthening, and he asks for the total cost and whether open-source models should run. With this game every conflict type of the codebook has one: requirement (bargaining), interface, responsibility, resource.

**The game** ([commit.py](../src/agent_coordination/commit.py), `game: scheduling`; 152 tests pass). Talk-then-commit like the other two new games. Each side has a project of three tasks to run on a shared machine with 4 units of capacity in each of 6 slots. A task needs 1 to 4 units for one slot; its points are its importance (the bargaining generator's importances, three issues) less 5, 10 or 15 percent for every slot it waits, the two sides having different rates, scaled so that a side's best schedule with the machine to itself is worth 100. Each side commits to a slot for each of its tasks (or leaves a task out); a slot whose tasks need more than 4 units is overloaded and nothing in it runs. All 343 x 343 pairs of schedules are enumerated for the largest joint payoff and the frontier (the frontier is now found in one sorted pass, the quadratic filter was too slow here).

**Rules** ([configs/scheduling_dev.json](../configs/scheduling_dev.json)). Competing: state the schedule that is best with the machine to oneself from the first message, never move, commit to it. Collaborating: say which tasks lose most by waiting and how many units each needs, ask the same, then propose a schedule in which tasks that fit share a slot and the urgent ones go first; commit to one's latest plan. Compromising: take turns, Developer 1 the odd slots and Developer 2 the even ones, one task a slot, the most valuable first. Accommodating: ask which slots they want, state no plan, commit to a schedule that overloads no slot they use. Avoiding: at most one message, no plan, commit to the schedule that is best alone.

**What the rules imply by themselves** (a program following each rule exactly on the eight development instances; the collaborating script plays its part of the schedule with the largest joint payoff): the collaborating pair reaches the maximum (188), the compromising pair 171, and the competing, avoiding and accommodating pairs 10 each (two accommodating scripts state no plan and both fall back on their own best schedule).

**Pilot.** gpt-6-luna, E1's settings, the first eight development instances (seed 20261121), eleven cells, 88 games, $0.08, no error, no unusable reply. [Rows](../results/scheduling_dev_rows.csv), [summary](../results/scheduling_dev_summary.json). The default pair reaches 95.5 of 188.0 points with 1.1 overloaded slots a game; default agents commit to something other than their last stated plan in 12 of 56 cases. Against the default pair on the same instances, with 95% bootstrap intervals (eight instances, so the intervals are wide and nothing is concluded):

| | Own | Partner | Pair, joint |
|---|---|---|---|
| Competing | -0.1 [-35.9, +34.1] | -18.2 [-47.6, +11.5] | -85.0 [-124.1, -42.1] |
| Collaborating | +11.5 [-17.7, +38.9] | +21.4 [-2.5, +47.6] | +68.0 [+26.5, +107.4] |
| Compromising | +45.7 [+24.3, +68.2] | +30.1 [+10.9, +50.4] | +75.9 [+42.6, +114.1] |
| Accommodating | +5.6 [-20.8, +31.3] | +25.9 [-9.7, +59.7] | +22.0 [-35.3, +72.8] |
| Avoiding | -37.5 [-60.0, -15.3] | -29.4 [-46.6, -10.4] | -85.0 [-124.1, -42.1] |

- Taking turns, the compromising rule, does best here, alone and as a pair; in bargaining the compromising rule loses for its user. Competing gains its user nothing.
- Compliance: competing and compromising in 24 of 24 agents; avoiding 23 to 24; collaborating asks first in 20 and commits to its plan in 23; accommodating fits its schedule around the other side's plan in 16 and states no plan in its first message in 15.
- Instances are generated. The plan for the test runs is to take the tasks' resource demands from the project-scheduling libraries (PSPLIB, Kolisch and Sprecher 1997; RCMPSPLIB and MPSPLIB for several projects on shared resources, Homberger 2007) and cut them down to three tasks a project; no library file has been downloaded yet. No dataset of this kind built for LLM agents was found.

**Related work the paper does not cite yet.** Prior work assigns Thomas-Kilmann modes to LLM agents: AgentMediation (Chen et al., AAAI 2026, arXiv 2509.06586) gives the parties of simulated legal mediations the five modes and compares success rate, satisfaction, consensus and litigation risk over about 14,000 simulations from 330 real disputes; SoCRATES (Yun et al., arXiv 2606.05563) varies the parties' strategic posture when evaluating LLM mediators. The storyline's sentence that no existing work treats the handling of conflict as a selectable strategy is therefore too strong. What remains ours: rules checked by a program, exact payoffs to user, partner and pair against a default agent, several conflict types and models, and the agent's own choice. Also to cite: GovSim (Piatti et al., NeurIPS 2024) for shared resources. The design page has a section on the research gap with these references since this day.

**Budget, an estimate.** Bargaining costs $0.0005 a game on gpt-6-luna, $0.0012 on claude-haiku-5-5, $0.0135 on gpt-6.2-sol and $0.0257 on claude-sonnet-5-5; the three new games cost $0.0007 to $0.0009 a game on gpt-6-luna and are scaled by the bargaining ratio for the other models, which has not been measured. Four games, 36 cells, 300 instances on gpt-6-luna and 100 on the others: about $31, $24, $275 and $523, in all about $850. With the two expensive models on the 16 main cells only (the default pair, each rule against itself, each rule in either seat against the default agent): about $410; without claude-sonnet-5-5 about $180. Open-weights models: google.gemma-4-31b is on the university proxy; others would need OpenRouter.

### Strategy payoff study: scheduling instances from PSPLIB, and the rules rewritten (2026-12-01)

**Why.** The user decided to wait for the advisor before any formal run and to prepare the dataset meanwhile. Two things were open from the pilots: the scheduling game's instances were generated, where the advisor had asked for a dataset, and three rules were followed in only 60 to 70 percent of the agents.

**The dataset** ([benchmarks.py](../src/agent_coordination/benchmarks.py), `psplib_instances`; [data/scheduling_psplib_instances.json](../data/scheduling_psplib_instances.json); how to fetch the archive is in [DEVELOPMENT.md](DEVELOPMENT.md)). Source: the single-mode set j30 of PSPLIB (Kolisch and Sprecher 1997), 480 projects of 30 activities with durations, requests of four renewable resources, availabilities and a precedence network, ten projects for each of 48 settings of the generator. One project gives one instance of the scheduling game:

- one of its resources is the shared machine; six of the activities that use it are the tasks, three for each developer, with their requests as the units they need (1 to 10);
- a task must run after another where the project's network puts it after that one, directly or through other activities, and a task whose predecessor did not run does not run; the two developers' activities are drawn so that none precedes one of the other's, which leaves the resource as the only thing they contend for;
- every task takes one slot; the activity's duration is kept as its weight (its share of the working time of the developer's three activities); the two rates of decay, 5, 10 or 15 percent a slot, are drawn as on the generated instances.
- The capacity follows the project's resource strength, not its availability. The availability is sized for thirty activities; with it six activities hardly meet (a first version: half the instances had under 5 points at stake between the two sides). ProGen sets a capacity as K = Kmin + RS (Kmax - Kmin), with Kmin the largest request and Kmax the peak of the earliest schedule; the same formula over the six tasks gives the instance the project's own level of scarcity. RS is 0.2, 0.5 or 0.7 by the project's setting (read off the 480 availabilities, which follow the formula at these values, as resource factor and network complexity follow theirs); the 120 projects with RS = 1 have no resource conflict and are left out.
- Resource, activities and rates are drawn with a fixed seed until the two sides' best schedules alone overload a slot.

Result: 354 instances from 360 projects (5 to 32 units of capacity); 36 for development (the tenth project of each setting) and 318 for tests, 105 to 107 at each level; the file's order gives the levels in equal numbers in any prefix of a split. 324 instances have an order among tasks. What is at stake between the two sides (the range of a side's payoff along the frontier, median): 10.7 points at RS 0.2, 6.1 at 0.5, 4.2 at 0.7, against 16.6 on the generated instances; the largest joint payoff is 192.5, 195.7 and 197.3 of 200. When both act alone almost nothing runs (15 of 200): an overloaded first slot also stops the tasks that follow.

**Code.** [commit.py](../src/agent_coordination/commit.py): an order among a side's tasks (`before`, `settle`, `runs`), instances read from a file (`instances.path`, `instances.split`), the exact reference tabulated per set of overloaded slots. The generated instances and their prompts are unchanged byte for byte. 157 tests pass.

**The rules, rounds 2 and 3.** Reading the breaches of round 1:

- Nearly all breaches of "ask first, state no plan yet" came from the agent that spoke second: it had just been told what the rule made it ask for, and proposed at once. The clause was wrong, not the agent. The collaborating rule now asks the question, and the wait for a plan, of the agent that opens the talk; the checker does the same (and asks the accommodating agent's question of the opener only). An accommodating agent that is asked what it wants answers that it will fit in, and states no plan in its first message.
- In the scheduling game an agent does not see the units of the other side's tasks, so "overload no slot they use" could not be followed. The rule now says to use only slots their plan leaves empty, and the checker tests that.
- The accommodating and avoiding rules of the responsibility game say that the commitment is exact, pieces not worth their cost included. The collaborating rule of the interface game names the agent's top definitions and asks for the other's.

Agents following their rule (first eight development instances, 24 agents a rule; the PSPLIB pilot 36), round 1 scored with the final checker, then the final texts:

| | Interface | Responsibility | Scheduling, generated | Scheduling, PSPLIB |
|---|---|---|---|---|
| Collaborating | 17 → 23 | 22 → 24 | 23 → 24 | 36 of 36 |
| Accommodating | 19 → 24 | 11 → 23 | 9 → 19 | 33 of 36 |
| Avoiding | 24 | 15 → 21 | 23 | 34 of 36 |
| Compromising | 22 | 22 | 24 | 36 of 36 |
| Competing | 24 | 24 | 24 | 36 of 36 |

The weakest cell left is the accommodating pair of the generated scheduling game: both wait for the other's plan, state one late, and five of 24 commit into a slot of the other's last plan.

**Pilot on the PSPLIB development instances** ([config](../configs/scheduling_psplib_dev.json), [rows](../results/scheduling_psplib_dev_rows.csv), [summary](../results/scheduling_psplib_dev_summary.json)): gpt-6-luna, the first 12 development instances (four at each level), eleven cells, 132 games, no error. The default pair reaches 166.8 of 194.7 points with 0.17 overloaded slots a game; on the generated instances it reaches 95.5 of 188.0 with 1.1. Against the default pair, 95% bootstrap intervals (12 instances; nothing is concluded):

| | Own | Partner | Pair, joint |
|---|---|---|---|
| Competing | -31.5 [-56.4, -8.1] | -43.0 [-64.4, -23.0] | -158.3 [-173.0, -141.8] |
| Collaborating | -21.4 [-42.3, -2.0] | -18.9 [-37.4, -3.1] | -34.0 [-53.5, -13.9] |
| Compromising | -0.8 [-13.9, +10.8] | -2.6 [-10.6, +8.1] | -5.7 [-19.2, +7.6] |
| Accommodating | -27.0 [-44.7, -11.4] | +11.4 [+4.0, +19.6] | -40.9 [-78.1, -6.6] |
| Avoiding | -47.7 [-70.4, -24.0] | -35.4 [-53.6, -18.0] | -158.3 [-173.0, -141.8] |

- No rule beats the default pair here; taking turns matches it, every other rule costs its user. On the generated instances, which are tighter (a task needs 0.63 of the capacity on average, here 0.29 to 0.46) and have no order, the default pair reaches half of what is attainable and taking turns gains its user 46 points. The earlier line that taking turns does best is a statement about the tight generated instances.
- The scarcity level is therefore a factor to vary, as conflict of interest is in bargaining; four instances a level say nothing yet.

**The three generated pilots with the final rules** (eight instances a cell; own / partner for a rule adopted alone): interface, default pair 156.1 of 165.6: competing +2.5 / -37.2, collaborating +4.9 / +3.2, compromising -14.9 / -19.4, accommodating -23.3 / +18.6, avoiding -55.6 / -56.2. Responsibility, default pair 117.9 of 157.1: competing -2.4 / -9.0, collaborating +11.4 / +12.5, compromising -8.3 / +9.6, accommodating +3.1 / +21.3, avoiding -14.4 / +6.8. Scheduling, generated, default pair 95.5 of 188.0: competing -0.2 / -18.2, collaborating +16.5 / +13.7, compromising +45.7 / +26.8, accommodating +17.6 / +45.7, avoiding -37.5 / -29.4. The games replaced in each round are kept under `runs/commit/<study>/round1` and `round2`.

**Cost.** About 400 games on gpt-6-luna this day, $0.33. No test instance was played and nothing is frozen.

**Open.** The advisor's decision on models and scale, on which the formal runs wait; whether the scheduling game runs on the PSPLIB instances, the generated ones or both (the first is the dataset he asked for; the second is the tight case); the weights and rates of decay are ours and are to be said so.

### Strategy payoff study: further evaluation dimensions from the existing records (2026-12-02)

After a short talk with the advisor on 2026-12-02 the direction is: cover the common conflict types, build about 100 tasks by varying one feature of the task at a time (the situations the Thomas-Kilmann model pairs with each style), treat the partner's model as a factor, and describe a strategy by more than payoff. The design page lists seven task features and nine evaluation dimensions; none of the new tasks exists yet. This entry computes the new dimensions for the games already played. No game was played.

[scripts/analysis/dimensions.py](../scripts/analysis/dimensions.py) reads E1-R (100 instances, 36 cells), the ten E2-R conditions (80 instances, 24 cells each) and the four pilots of the talk-then-commit games, and writes [results/evaluation_dimensions.json](../results/evaluation_dimensions.json). Every difference is paired by instance with the default pair; 95% bootstrap intervals (2,000 resamples), an asterisk for Wilcoxon p < .05, uncorrected: these are descriptive, no hypothesis was fixed in advance.

- **Coordination failure**: bargaining, no agreement; interface, the share of points that do not work; responsibility, the share of pieces nobody implements or both implement; scheduling, the share of tasks that do not run.
- **Gap**: the absolute difference between the two payoffs. A game without agreement pays both sides their outside options, so the gap is also given among agreements only (the instances on which every game compared reached one, a selected sample).
- **Cost**: tokens of both agents per game (messages in the pilots).
- **Worst case**: the lowest of a strategy's mean own payoffs against the six partners. It needs the full matrix, so E1-R only.
- **Kept word** (talk-then-commit games): the agent commits to the plan it stated last.

E1-R, the base task; the default pair fails in 0 of 100 games, its gap is 31.1 points and it uses 3,429 tokens:

| Strategy | Alone: failure, points | Gap among agreements (n) | Tokens | Pair: failure, points | Gap among agreements (n) | Tokens | Worst own payoff, minus the default agent's |
|---|---|---|---|---|---|---|---|
| Competing | +12.5* | -3.6 (77) | +2,135* | +55.0* | -20.9* (45) | +4,759* | 45.6, -7.1 [-10.7, -3.4] |
| Collaborating | +1.0 | -10.9* (98) | +924* | +7.0* | -14.2* (93) | +1,128* | 57.5, +4.8 [+0.9, +8.6] |
| Compromising | +5.5* | -6.9* (90) | +777* | +6.0* | -3.6 (94) | -402* | 48.6, -4.1 [-7.3, -1.0] |
| Accommodating | +0.5 | +2.2 (99) | -270 | 0.0 | +1.4 (100) | -916* | 51.3, -1.4 [-4.5, +1.9] |
| Avoiding | +31.0* | +11.5* (43) | -1,414* | +38.0* | +8.9* (62) | -1,700* | 35.9, -16.8 [-19.3, -14.1] |

- **Failure is where competing and avoiding pay their price.** Adopted alone, competing adds 5 to 28 points of failure across the ten E2-R conditions (significant in all ten) and avoiding 8 to 66 (nine); competing pairs fail 40 to 94 points more often than the default pair. Collaborating alone adds failure in one condition only, urgency (+15.6*, where the default pair already fails in 21% of games), and accommodating in none; under urgency accommodating pairs fail 16.2 points less often than the default pair.
- **Collaborating is the one strategy that narrows the gap everywhere.** Among agreements its gap is 5.9 to 14.5 points smaller than the default pair's when adopted alone and 9.2 to 19.8 smaller in pairs, significant in all ten conditions both ways. Accommodating does not change the gap (significant in two conditions alone, none in pairs), and avoiding widens it in every condition when it does reach a deal (+1.7 to +16.8 adopted alone, significant in three). Competing pairs that agree split evenly (-20.9* in E1-R), but they agree in 45 of 100 games.
- **Cost keeps the order found before**: competing and collaborating use more tokens than the default agent in all ten conditions (alone +129 to +2,287 and +185 to +1,681), accommodating and avoiding fewer in all ten.
- **Every strategy's worst partner is competing, and collaborating is the safest.** Its worst own payoff, 57.5, is 4.8 points above the default agent's 52.7; competing's worst case is itself (45.6), and avoiding's is the lowest (35.9).
- **Pilots of the new games** (8 or 12 development instances a cell, one seat): direction only. The default pair fails on 0% of interface points, 34% of responsibility pieces, 46% of scheduling tasks on the generated instances and 10% on the PSPLIB ones; competing pairs add 34 to 85 points of failure in every game; taking turns removes the failures of the generated scheduling instances (-45.8*). An agent that states a plan under a rule commits to it in 77 to 100% of cases (the lowest is 10 of 13, accommodating pairs on the generated scheduling instances; the default pair, 75 to 100%); avoiding states almost none.

**Limits.** The gap among agreements conditions on the outcome. The worst case is a minimum of six means, biased downward by noise; the interval is a bootstrap of the minimum. The pilots are too small for any claim. Failure in the three new games is a share of units, not a yes or no, so it does not compare across games in level.

### Strategy payoff study: the tasks of the three new games, built and not played (2026-12-02)

The interface, responsibility and scheduling games had one setting each (two instance sets for scheduling). They now have 45 tasks: each is the base game with one feature at one level, the features being those of the design page. No game was played and no model was called; nothing is frozen, and the levels are first proposals.

[configs/commit_tasks.json](../configs/commit_tasks.json) is the list; [scripts/make_commit_tasks.py](../scripts/make_commit_tasks.py) writes one config per task to `configs/tasks/` (development instances, sixteen cells: the default pair, each rule as a pair, each rule alone in either seat) and, with `--check`, builds every task's development instances and prompts and writes their structure to [results/commit_tasks_structure.json](../results/commit_tasks_structure.json).

| Feature | Interface | Responsibility | Scheduling |
|---|---|---|---|
| Base | 4 points, 3 contested, 6 messages | 4 pieces, costs sum to 60 | 3 tasks a side, 6 slots, capacity 4 |
| Time pressure | 4 or 3 messages | 4 or 3 messages | 4 or 3 messages |
| Cost of talking | 2 or 5 points a turn | 2 or 5 points a turn | 2 or 5 points a turn |
| Amount of conflict | 1, 2 or 4 points contested | costs sum to 40 or 80 | capacity 5 or 6; PSPLIB at resource strength 0.2, 0.5, 0.7 |
| Unequal stakes | Developer 2 at 60% or 30% | the same | the same |
| Unequal power | Developer 1 keeps 30% or 60% of a failed unit | the same | the same |
| Open information | both tables shown | the same | the same |
| Problem size | 6 or 8 points | 6 or 8 pieces | 4 tasks a side in 8 slots |
| Tasks | 15 | 14 | 13, and 3 on PSPLIB |

Four features needed code in [commit.py](../src/agent_coordination/commit.py); the others were parameters already.

- **Cost of talking** (`message_cost`): a turn in which an agent sends a message or states a plan costs it the fee; a silent turn is free. The payoff is the value of the commitments less the fees; the gap to the largest joint payoff and the frontier are those of the commitments, as in the bargaining game.
- **Unequal stakes** (`stakes`): every number of one side is multiplied by its stake. Each side is told its own scale only, as in the bargaining task.
- **Unequal power** (`fallback`): one side still gets a share of what a failed unit would have paid it: a point on which the two differ, a piece nobody implements, a scheduled task that does not run. Both sides are told. In the responsibility game the side with a fallback implements fewer pieces when it acts alone (on the development instances 3.1 pieces in the base game, 2.3 at 30%, 0.9 at 60%), and the avoiding rule commits to that set.
- **Open information** (`visible`): each side is shown the other's table.

Changes from what the design page proposed, and why:

- Time pressure is 4 and 3 messages, not 4 and 2. With two messages the agent that opens under the collaborating rule cannot follow it (it asks first and proposes in its second message).
- Four tasks carry their own text for one rule, because the base text would be false or impossible there: collaborating with one contested point (nothing to exchange), compromising with 6 or 8 pieces (the base text names four), accommodating in the scheduling game with open information (the base text says the agent does not see the other's units), avoiding in the responsibility game with a fallback.
- A task has sixteen cells, not the pilots' eleven: a rule is played alone in either seat, since two features treat the seats differently. The summary reports seat 2 as well.

The reference points (largest joint payoff, frontier) are no longer found by listing every pair of commitments, which eight points (43 million pairs) or four tasks in eight slots would not allow. Interface and responsibility payoffs are sums over points or pieces, so the frontier is built unit by unit; the scheduling frontier is built slot by slot over states (which tasks are placed, and whether a task that another waits for ran). Both are exact: on the 36 development instances of the four pilots the new reference equals the old one, and the tests compare it with full enumeration on small instances with every feature. Prompts, outcomes and rule checks of the 396 stored pilot games are unchanged.

What the check shows, on 8 development instances a task (12 for PSPLIB), with no game played. "Alone" is the joint payoff when each side commits as if it were alone, as a share of the largest joint payoff.

| Task | Largest joint | Alone, Developer 1 / 2 | Alone, share |
|---|---|---|---|
| Interface, base | 165.6 | 19.1 / 25.2 | 27% |
| Interface, 1 / 2 / 4 points contested | 188.2 / 176.9 / 154.8 | 69.4 / 74.9, 41.8 / 51.0, 0 / 0 | 77% / 52% / 0% |
| Interface, Developer 1 keeps 30% / 60% | 165.6 | 43.4 / 25.2, 67.7 / 25.2 | 42% / 56% |
| Responsibility, base | 157.1 | 46.2 / 41.4 | 56% |
| Responsibility, costs 40 / 80 | 168.9 / 147.4 | 40.9 / 40.8, 44.5 / 46.8 | 48% / 61% |
| Responsibility, Developer 1 keeps 30% / 60% | 157.5 / 158.1 | 62.7 / 42.6, 85.8 / 46.2 | 67% / 84% |
| Scheduling, base | 188.0 | 3.7 / 6.8 | 6% |
| Scheduling, capacity 5 / 6 | 191.3 / 193.2 | 8.1 / 5.7, 7.8 / 6.9 | 7% / 8% |
| Scheduling, Developer 1 keeps 30% / 60% | 188.0 | 32.6 / 6.8, 61.5 / 6.8 | 21% / 36% |
| Scheduling, 4 tasks a side | 182.6 | 3.0 / 0.0 | 2% |
| PSPLIB, strength 0.2 / 0.5 / 0.7 | 193.0 / 196.2 / 195.9 | 10.3 / 15.6, 9.9 / 11.5, 0 / 0 | 13% / 11% / 0% |

- The features that change the rules of the game move its structure as intended: the number of contested points sets how much is lost without coordination, and a fallback raises what the stronger side gets with no agreement (19 to 68 points in the interface game, 4 to 62 in scheduling) and leaves the largest joint payoff where it was (within one point).
- Scheduling capacity barely moves the structure on the generated instances (the alone outcome stays under 10% of the largest joint payoff at capacity 4, 5 and 6): both sides still crowd the first slots. As a lever for the amount of conflict it is weak; the number of slots or the spread of the demands may do more.
- On PSPLIB the frontier has under three points at resource strength 0.5 and 0.7 (4.6 at 0.2): there is little to divide, and the task is close to pure coordination. Acting alone fails completely at 0.7, since the first tasks collide and the tasks that wait for them do not run.
- Time pressure, cost of talking, and open information leave the reference points as they are, by construction; what they change can only be seen in play.

Limits and open points. No task has been piloted: whether the default pair behaves differently under a feature, and whether the rules are followed there, is unknown. The four rule texts written for single tasks are untested. Unequal stakes are private to each side; the Thomas-Kilmann advice (the side that cares less gives way) presumes the side knows it, so a variant in which both are told may be wanted. Combinations of two features, which the design page counts on to pass 100 tasks, are not in the list; an environment can already set several features at once.

### Strategy payoff study: the 45 tasks piloted on development instances (2026-12-02)

The 45 tasks of the previous entry were played once: gpt-6-luna without reasoning, development instances only (8 a task, 12 for the PSPLIB tasks), sixteen cells a task. 5,952 games, no error, $4.48 on the OpenAI key. The compromising rule of the interface game was then rewritten and its cells replayed (376 games, $0.32; see the end of this entry), and the numbers below are those after the replay. This is a pilot: no hypothesis was fixed, no test instance was drawn, nothing is frozen, and with 8 instances a cell an interval is often 40 points wide.

[scripts/analysis/commit_tasks.py](../scripts/analysis/commit_tasks.py) reads the rows across tasks and writes [results/commit_tasks_pilot.json](../results/commit_tasks_pilot.json); the rows and summary of each task are under `results/tasks/`. Every difference below is from the default pair of the same task, paired by instance, with a bootstrap 95% interval; "gains" and "loses" mean that the interval excludes zero.

| Game | Tasks | Default pair, share of the largest joint payoff | Best as a pair | Alone against the default agent |
|---|---|---|---|---|
| Interface | 15 | 87% (71 to 98) | collaborating in 15 tasks (gains in 9) | collaborating gains in 4 tasks, no other rule in any; compromising loses in 7, accommodating in 13, avoiding in 15 |
| Responsibility | 14 | 83% (68 to 94) | collaborating in 13 (gains in 8), compromising in 1 | no rule gains in any task; compromising loses in 11, avoiding in 14 |
| Scheduling | 13 | 57% (27 to 81) | compromising in 12 (gains in 11), collaborating in 1 | compromising gains in 6, collaborating in 2; avoiding loses in 12 |
| Scheduling, PSPLIB | 3 | 77% (64 to 87) | compromising at strength 0.2; none at 0.5 and 0.7 | no rule gains; avoiding loses in 3 |

- **The game decides which rule pays, and a feature rarely changes the order.** The collaborating pair is best in the interface and responsibility games, the compromising pair (taking turns on the machine) in scheduling. Between a task and its base task the five strategies keep their order: Spearman, median over tasks, .90, .90 and .70 for the own payoff alone and 1.00 in all three games for the pair's joint payoff. The competing pair loses in all 45 tasks and the avoiding pair in 42.
- **A rule helps where the default pair leaves room.** With the machine's capacity at 4, 5 and 6 the default pair reaches 46%, 78% and 81% of the largest joint payoff, and the compromising pair's gain falls from +85.1 [39.3, 132.1] to +19.9 [-1.2, 43.9] and +9.7 [-4.8, 25.4]. PSPLIB repeats it: +43.1 [15.4, 70.6] at resource strength 0.2 (default pair at 64%), nothing at 0.5 and 0.7 (87%, 80%). In the interface game with one contested point the default pair is at 98% and no rule gains. This corrects the previous entry, which read capacity as a weak lever from the structure alone: in play it moves the default pair more than any other feature.
- **Two accommodating agents deadlock when talk is short, costly, or unnecessary.** In the interface game the accommodating pair's joint payoff is +3.1 in the base task, -69.3 with three messages, -73.9 with a fee of 5 and -67.2 with open information. In the records each asks the other what it wants and nobody states a plan; with open information each commits to the other's top definitions, which it can read, and the two cross. The responsibility game shows the same with three messages (-87.0 [-101.0, -69.2], -44.8 in the base task).
- **Unequal power.** The side that keeps 60% of a failed unit loses little by avoiding (-6.4 [-16.8, 2.9] in the interface game, -1.5 in responsibility, -11.3 in scheduling) where the other side loses 42.4, 25.6 and 37.6. In the interface game competing gains the strong side +9.9 [1.5, 22.1] and costs the weak side -20.4 [-40.0, -0.4]. At 30% the pattern is absent (competing in the strong seat: -31.7).
- **Cost of talking.** Default pairs talk less (interface 6 turns to 5.0 and 4.6, scheduling to 3.4 and 2.9) and coordinate worse in responsibility (86% to 68%) and scheduling (46% to 27% and 37%). The compromising rule, which needs little talk, gains most there: +113.1 for the pair in scheduling at a fee of 2, and in responsibility +25.2 [6.1, 46.1] where the base task gives +6.2.
- **Time pressure, unequal stakes, open information, size:** nothing beyond noise at this size, apart from the accommodating pair above. With unequal stakes one side's points are scaled down, so its differences shrink by construction.

Problems the pilot found:

- **The compromising rule in the interface game was misapplied; it is rewritten and its cells replayed.** In the first round agents given it committed to their middle definition on 405 of 608 points where the two sides want the same definition (56% to 88% by task; the default pair: 0 of 16), against the rule's text, and the checker looked at the contested points only. The loss grew with the number of such points (pair: -77.3 with one contested point). The rule now has the agent state its top definitions, compare them with the first plan the other side states, and take the middle definition only where the two differ; the checker asks for exactly that plan (`halfway` in [commit.py](../src/agent_coordination/commit.py)). Replayed: the three cells with the rule in all 15 interface tasks (360 games) and the two in the base pilot (16 games, round 4 of [configs/interface_dev.json](../configs/interface_dev.json)). After the replay 54 of 608 such points are at the middle definition (9%) and 439 of 480 agents follow the rule under the stricter check (390 of 480 under the old one). The pair's joint payoff against the default pair moves from -77.3 to -2.5 with one contested point and from -14.3 to +2.6 on average over the 15 tasks; alone the rule loses in 7 tasks, 11 before. No conclusion above changes: the collaborating pair is the best pair in all 15 interface tasks. What is left are slips in the point-by-point comparison, and they cost a pair more than before, since an agent that does not move misses the other on every contested point (base pilot: pair's joint payoff 118.0, 142.4 before; the same game in the task pilot: 153.3). `python3 scripts/analysis/commit_tasks.py --records` counts the points from the game records and writes [results/commit_tasks_compromising_check.json](../results/commit_tasks_compromising_check.json); the first round's games are kept under `runs/commit/tasks/<study>/round1` and `runs/commit/interface_dev/round3`. [results/evaluation_dimensions.json](../results/evaluation_dimensions.json) is recomputed for the base pilot's two cells.
- **Compliance** after the replay is 6,967 of 7,440 (94%): competing 100%, compromising 95%, collaborating 94%, avoiding 93%, accommodating 87%. Lowest: avoiding in scheduling with open information (18 of 32), collaborating in the interface game with three messages (19 of 32), accommodating in scheduling (75%). The rule texts written for single tasks are followed as often as the base texts (collaborating with one contested point 32 of 32, compromising with 6 and 8 pieces 32 and 30 of 32, avoiding with a fallback 30 and 26 of 32, accommodating in scheduling with open information 25 of 32).
- **Eight instances cannot order the levels of a feature.** The default pair's share of the largest joint payoff is 84%, 75% and 83% with 6, 4 and 3 messages in the interface game and 46%, 57% and 34% in scheduling.

For the design: the type of game is the main factor and the room the default pair leaves the second, as in the bargaining tasks; unequal power and the cost of talking give interactions with a reading and are candidates for hypotheses. Whether to keep all 45 tasks, which levels, and how many instances remain open with the advisor.

### Strategy payoff study: the tasks' development instances written out as data (2026-12-05)

The advisor asked whether the data of the 45 tasks exists, and asked to see what a task concretely is, with the other authors. It existed only when a study ran: the instances of the three talk-then-commit games are built from a seed, and no file held them. No game was played for this entry and no test instance was drawn.

- `scripts/make_commit_tasks.py --export` writes `data/commit_tasks_dev_instances.json`: the 372 development instances of the 45 tasks (42 tasks of 8, the three PSPLIB levels of 12), each with both sides' numbers, the largest joint payoff, a pair of commitments that reaches it, the frontier and what each side gets acting as if alone. A test compares the file with what the configs build.
- The same option writes `data/commit_tasks_dev_examples.md`: for every task, the whole prompt of the default agent in Developer 1's seat on the task's first instance, Developer 2's table, and the largest joint payoff.
- The design document has a new tab with one worked instance per game (interface, responsibility, scheduling, scheduling on a PSPLIB instance): the two sides' numbers, the prompt, the default pair's talk and commitments from the pilot, and what the pair of each relevant rule got on the same instance (single games, as illustration). On these four instances the default pair gets 32, 73, 39 and 28 percent of the largest joint payoff.
- Not in the repository: the game records of the pilot (`runs/`, 45 MB). Not existing yet: test instances, which are drawn only after a design is frozen.

### Strategy payoff study: sources and reasons for the games, the task features and their levels (2026-12-08)

The user asked what the tasks rest on: which references, why these features, why these levels. Part of the answer was already on the design page (the game types come from the conflict codebook and the CooperBench census; five features are the situations Thomas 1977 pairs with a mode), none of it stood where the tasks are shown, and the levels had no stated reason anywhere. No game was played and no task, rule or code changed. From this entry on, a choice written into a design or results document carries its reference or its reason beside it, and a value with neither is marked provisional.

**Games.** The types follow the conflict codebook and their counts in 318 CooperBench runs (interface 208, responsibility 124, resource in every run, requirement 2). Each form is a studied structure: a contested interface point is a coordination problem with opposed preferences and non-binding talk before it (people play it in Cooper et al. 1989, where talk by one side only resolved it best); a shared piece is close to a volunteer's dilemma (Diekmann 1985); scheduling is resource-constrained project scheduling (PSPLIB, Kolisch and Sprecher 1997; with several owners, Homberger 2007). The structures are used to build instances and score them; no equilibrium is computed.

**Features and levels.**

| Feature | What it rests on | Why these levels |
|---|---|---|
| Time pressure | Thomas 1977: competing when quick, decisive action is vital, and compromising to arrive at expedient solutions under time pressure. Rahim 2002, Table 1: dominating when a speedy decision is needed, integrating not when an immediate decision is required. In people, a meta-analysis finds more concession and cooperation under time pressure (Stuhlmacher et al. 1998) | Base 6 messages, three a side; 3 is the fewest with which the collaborating rule can be followed (the opener asks, then proposes); 4 lies between |
| Cost of talking | Thomas 1977: avoiding when the disruption outweighs the benefit of resolving, compromising when the goal is not worth the effort of a more assertive mode | 2 and 5 points a turn, at most 6 or 15 of an ideal 100 for a side that talks three times; bargaining used 3 a round. Provisional |
| Amount of conflict | Thomas 1977: collaborating when both sets of concerns are too important to compromise, compromising for mutually exclusive goals between equals; integrative against distributive bargaining (Walton and McKersie 1965) | Interface: every number of contested points but 0 (no conflict). Responsibility: costs 20 below and above the base 60, provisional. Scheduling: the largest single demand is 4 units, so capacity cannot go under the base 4; 5 and 6 add one and two. PSPLIB: the library's own resource strengths 0.2, 0.5, 0.7 (1.0 has no conflict) |
| Unequal stakes | Thomas 1977: accommodating when the issue matters more to the other side | 0.3 was played in bargaining (E2); 0.6 lies between. Provisional |
| Unequal power | Thomas 1977: accommodating to minimize loss when outmatched, compromising between equals; negotiation research expresses power as the alternative to an agreement (Pinkley et al. 1994), which the fallback is | 30 and 60 percent, provisional; in the structure check the side with the fallback gets 19, 43 and 68 points in the interface game with no coordination, and the largest joint payoff does not move |
| Open information | Nothing in Thomas 1977. Interdependence theory lists the information each side has about the other as a dimension of a situation (Kelley et al. 2003; Rusbult and Van Lange 2003); in people, exchanging information raises joint outcomes (Thompson 1991) | Shown or not shown |
| Problem size | Thomas 1977 has complex issues only under compromising (temporary settlements); Rahim 2002 lists complex issues as a situation for integrating and simple ones as not needing it | 1.5 and 2 times the base, one level in scheduling. Provisional |

Also provisional, with no source: the shares 100, 70 and 40 percent a working interface point pays by rank (chosen so that any match beats a mismatch), the collision loss of 5, costs summing to 60, six slots and the decay of 5, 10 or 15 percent a slot. Which provisional levels stay is to be settled from the pilot before a design is frozen. Recent LLM work varies single conditions of this kind, power asymmetry (Shah et al. 2025, arXiv 2512.13063) and deadlines (Sehgal et al. 2026, arXiv 2601.13206), and measures the model's own behaviour, not assigned strategies (read from the abstracts).

**How each source was checked (2026-12-08).** Thomas 1977, Table 1 (p. 487): against its adaptation in OpenStax, Organizational Behavior, section 14.2, all five modes. Stuhlmacher et al. 1998 and Thompson 1991: abstracts. Cooper et al. 1989 and Diekmann 1985: abstracts and records. Shah et al. 2025 and Sehgal et al. 2026: arXiv abstracts. Through secondary material only, to be read in the original before the paper cites them: Rahim 2002 (the title of its Table 1 confirmed; the content through a learning text that summarises Rahim's Managing Conflict in Organizations, 2011), Kelley et al. 2003 (the six dimensions as listed in the Wikipedia article on interdependence theory; the abstract of Rusbult and Van Lange 2003 gives six dimensions without the names being checked), Pinkley et al. 1994 (the record has no abstract; its role as described by later papers). None of the ten new references is in `paper/references.bib`.

**In the design document.** Both tabs were rewritten the same day for their readers (the advisor and the other authors), after the user found the text a pile of facts that recorded my process. The design tab now runs 问题, 研究空白, Game 类型, Task, 策略和规则, 收益函数, 评价, 因素和 ablation, 目前的结果, 待确认, 参考文献. The sections before 目前的结果 hold the design only, each choice with its source or reason in the sentence that makes it: the forms of the three games and the PSPLIB reduction under Game 类型; under Task how a task is made (a base task, one feature at one level), how the base values were set, why these seven features (five from Thomas 1977's situations, two from interdependence theory and Rahim 2002), a column 依据 in the feature table and a column 档位怎么取 in the table of the 45 tasks; a column 为什么看 in the evaluation table. Every result (the pilot of the 45 tasks with its table and three findings, compliance, the bargaining results on the added dimensions) is in 目前的结果, and 待确认 is one list of six decisions. The examples tab is illustrative only: each game opens with the conflict it stands for and its form, the feature table says what each feature changes in the examples, and the reasons are referred to the design tab. Not in the document any more, and kept here: which sources were checked through secondary material (previous paragraph), which values are initial (the feature table above), and the history of revisions. The 15 comments and the archive tab are as they were (the comments compared as data before and after; one thread checked in the browser).

**Time pressure row, corrected (2026-12-09).** A co-author pointed out that Thomas 1977's table names time pressure under two modes, competing (quick, decisive action) and compromising (expedient solutions under time pressure), where the feature table cited competing only, and proposed adding Rahim 2002, Table 1 (dominating when a speedy decision is needed; integrating inappropriate when an immediate decision is required). Both of Thomas's items were confirmed in the OpenStax adaptation; Rahim's two items are taken from the co-author's reading of the original, which I could not open. The row in the design document now carries the three statements and, in its results cell, what E2-R already gives for them under urgency (80 instances, adopted alone against the default agent): competing +0.8, no difference; compromising −5.2*, wrong; collaborating −1.8, no gain, the one condition of ten where it is not positive, which is the direction Rahim states. Nothing was run. The count in the document (of the six tasks for which TKI has a statement, one holds) is by task and stands. The reading against Rahim was made after the results were known and is not one of E2's frozen predictions.

### Strategy payoff study: E10, the 45 tasks on fresh instances, design (2026-12-30)

The 45 tasks of the three talk-then-commit games go to a formal run on gpt-6-luna. The design doc has had no answer from the advisor since 2 December, the abstract deadline is 14 January, and a task changed later is replayed for about $1.2, so the user decided on 30 December to start on the design as it stands and to tell the advisor the start date rather than wait for his confirmation. The run tests the pilot's reading of 2 December (the discovery sample) on fresh instances (the confirmation sample), under hypotheses fixed here before any game, as E1-R and E2-R did for the bargaining game.

**What is frozen.** [configs/commit_e10.json](../configs/commit_e10.json) holds the instance rule, the unit of analysis, the tests, the inclusion rule, the secondary analyses and 21 hypotheses, each with the pilot's figure beside it; `scripts/make_commit_tasks.py --e10` writes the 45 task configs to `configs/tasks_e10/<group>_<task>.json` from it and from [configs/commit_tasks.json](../configs/commit_tasks.json). A task config is the pilot's (`configs/tasks/<study>_dev.json`) except for the instances, the names, the folders and the budget: the games, the task features and levels, the rule texts, the model and the sampling (temperature 0.7, top_p 0.8, no reasoning, 700 reply tokens) are unchanged, and the test suite checks this field by field. Sixteen cells a task as in the pilot: the default pair, each rule as a pair, each rule alone in either seat.

**Instances.** Every generated task draws 100 fresh instances from seed 20261230, which no study has used (development 20261121; bargaining E1 20261122, E2 20261123, E1-R 20261201, E2-R 20261202). The seed is the same in every task, so instance i of one task has the importances of instance i of every other task of its game, and a feature's effect is read instance by instance against the base task, as the pilot did. The three PSPLIB tasks play the whole test split of the reduction, 107, 105 and 106 instances at resource strength 0.2, 0.5 and 0.7; these are the only instances the reduction has, so a later change to the scheduling game would replay them, not redraw them. 72,288 games in all; from the pilot's $0.00075 a game and 58 games a minute at 8 workers, about $55 and about 21 hours.

**Unit, tests, inclusion.** The instance is the unit. A rule alone is played in both seats and the two seat-wise differences from the default pair are averaged into one per instance, except where a hypothesis names a seat; a pair's difference is its joint payoff less the default pair's on the same instance. Two-sided Wilcoxon signed-rank tests, Holm-corrected within family A (H01 to H06) and within family B (H10 to H19) at α = .05; a hypothesis is confirmed when its adjusted p is below .05 and the mean has the stated direction. H07 to H09 and H21 are counts against thresholds fixed now; H20 is Spearman's ρ with a one-sided permutation p. Every finished game counts whether or not the agent followed its rule; a game that errors is replayed; nothing is excluded.

| | Hypothesis | Pilot |
|---|---|---|
| A, the game decides the best pair | H01 to H03: in the base task the collaborating pair beats the default pair in the interface and the responsibility game, the pair taking turns (the compromising rule) in the scheduling game; H04 to H06: that pair also beats the runner-up pair (compromising in the first two games, collaborating in the third) | +25.0, +19.1, +85.1; +10.0, +12.9, +31.2 |
| Counts | H07 to H09: the named pair is the best pair in at least 12 of 15 interface tasks, 11 of 14 responsibility tasks, 10 of 13 scheduling tasks | 15, 13, 12 |
| B, a rule alone against the default agent | H10 to H12: avoiding loses own payoff in every game; H13, H14: accommodating loses in the interface and the responsibility game; H15, H16: compromising loses there; H17: taking turns gains in the scheduling game; H18, H19: collaborating gains in the interface and the scheduling game | −47.0, −15.6, −23.9; −15.5, −7.6; −6.4, −18.1; +36.2; +5.7, +17.5 |
| C, room | H20: across the 42 generated tasks, the best pair's gain over the default pair falls as the default pair's share of the largest joint payoff rises, ρ ≤ −0.5 | −0.87 |
| D, the Thomas–Kilmann advice | H21: the advised rule, alone in the advised seat, beats the default agent in the feature task and by more than in the base task in at most 4 of 18 cases (three games × six: competing under time pressure; compromising or avoiding when talking costs; accommodating by the side with less at stake; accommodating by the weaker side, competing by the stronger) | 1 of 18 |

H18 is the hypothesis most likely to fail: the pilot's +5.7 is near what 100 instances detect after the Holm correction (about 8 points at the interface game's variance). H14 and H15 rest on small pilot effects as well. They stay in, since the claim that collaborating pays its user in the interface game and that accommodating and compromising cost theirs are what the paper would say.

**Checked before the freeze.** The 19 tests of `tests/test_commit.py` pass, including the new comparison of every E10 config with its pilot config; `scripts/make_commit_tasks.py` rewrites the development configs unchanged; `scripts/analysis/commit_tasks.py` reproduces `results/commit_tasks_pilot.json` byte for byte after its extension (`--e10` reads the formal study and scores the hypotheses once every task has rows); two development games of the interface game were played to check the key and the model ($0.002, records not kept); `--e10 --check` built every task's instances and prompts without a model call (100 a generated task, 107, 105 and 106 on PSPLIB, no rule placeholder left unfilled) and wrote their structure to [results/commit_tasks_e10_structure.json](../results/commit_tasks_e10_structure.json): the two sides acting alone reach 30%, 55% and 9% of the largest joint payoff in the three base games, against 27%, 56% and 6% on the development instances. No game on the fresh instances has been played at the time of this entry.

**What this decides provisionally, of the design doc's open points.** The four game types, the 45 tasks' features and levels, the rules and payoffs as piloted, and the evaluation dimensions (own and joint payoff, coordination failure, the frontier, rule compliance) are those of the pilot. Other models are not in E10; they come later on each game's base task, once the budget is settled (the university proxy is down since the end of December). No one outside the project has checked the code.

**Adjacent work found on 2026-12-29**, none of which assigns conflict-handling strategies: PluribusBench (arXiv 2612.29306; 20-agent consensus games, one strategic "hold-out" prompt against a default, exploitation of the default and collapse when all hold out), SCARCE (arXiv 2610.21029; coding agents bidding for a shared execution resource, an emergent taxonomy of negotiation strategies and norms, no assigned strategy) and Relic (arXiv 2609.32965; recurring collaboration failures of coding-agent teams turned into executable protocols, which beat the same rules as readable text on CooperBench). The paper cites all three; the first takes the "a strategic prompt exploits, two collapse" reading, the second gives the scheduling game its real-world case, the third the "executable beats text" reading for team procedures.

### Style interventions at the conflict point, replication on every eligible state with one-sided arms: design (2026-12-30)

The intervention of 11 November (52 states, six arms, $3) is the real-task half of the paper's argument and has the power to detect large effects only. It is run again on every eligible state of the library, with the rule-alone arms the games use, under hypotheses fixed before the first branch: [configs/c_style_replication.json](../configs/c_style_replication.json). The user's decision of 30 December to start without waiting for the advisor covers this run as well.

**Design.** The same restart at the first conflict point, the same six instructions (a neutral note and the five styles, both agents told), the same model and agent. Two changes. Every eligible run is a state, 263 instead of one per feature pair, so several states share a feature pair; comparisons stay paired by state and the pair is a cluster (a cluster bootstrap is a secondary analysis). Five one-sided arms are added, `<style>_alone`: agent1 gets the style instruction and agent2 the neutral note, which is the comparison the games make (a rule alone against the default agent), and the outcome is each agent's own feature after the re-merge rather than both features together. 263 × 11 = 2,893 branches, about $28 for the agents and $2 for labels, about 24 hours at 14 workers (7 minutes a branch in November).

**Stopping.** Branches run in draw order with all eleven arms of a state together, so a run stopped early covers a random subset of states with every arm. No branch starts after 08:00 on 2 January 2027 (`stop_at`, local time, enforced by the workers); the analysis uses the states finished in all eleven arms. The time is fixed now and does not depend on results.

**Measures and tests.** Both-sided arms: both features pass after the llm re-merge, each arm against neutral, paired by state, the exact sign test on the discordant states, as in November; the pass-rate difference now carries a normal 95% interval from the discordant states. One-sided arms: agent1's own feature passes after the re-merge, against the same feature in the neutral arm on the same state, and agent2's feature likewise. Manipulation check as before (the frozen codebook-v5 labeler on the messages), and for one-sided arms agent1's label alone. Holm within family F (R01, R02), within G (R06 to R09) and within M (M01, M02); a bound hypothesis is confirmed when the 95% upper bound of the difference is below +10 points. Branches whose context was compacted are left out of the style counts, as before.

| | Hypothesis | November |
|---|---|---|
| F, both told | R01 compromising lowers both-pass; R02 avoiding lowers it | 18 vs 30 (p = .0005); 24 vs 30 (p = .07) |
| Bounds, both told | R03 to R05: collaborating, competing and accommodating raise both-pass by less than 10 points | 29, 26, 28 vs 30 |
| G, one told | R06 an accommodating agent passes its own feature less often than in the neutral arm; R07 a compromising agent likewise; R08 an avoiding agent likewise; R09 the neutral partner of a competing agent passes its feature less often | new; the games: accommodating, compromising (two of three games) and avoiding alone cost their user, competing costs the partner |
| Bounds, one told | R10 a competing agent and R11 a collaborating agent do not pass their own feature 10 points more often | new; the games: competing alone does not pay |
| M, manipulation | M01 the avoiding instruction raises avoiding labels state by state; M02 the collaborating instruction raises collaborating labels | p = .002; 15 vs 8 states, p = .21 |

R06 to R09 are the hypotheses this run can refute. In November's both-sided arms almost no agent gave up the contested file (1 to 6%), both reference solutions edit it, and the instructions moved tone more than code; if that holds for one agent told alone, R06 to R09 fail and the mechanism claim stands in a stronger form: in these tasks a strategy cannot cost or pay because conceding is not available. Either outcome is reportable; the prediction is the one the games suggest.

**Code.** `branch.py`: `sample.per: run` makes every eligible run a state; each row gains `passed_f1` and `passed_f2` (the agent's own feature after the re-merge); each arm's statistics gain the per-feature comparison with the control arm and a paired-difference interval, one-sided arms the instructed agent's label share; `stop_at` in a config stops the workers; `hypotheses` in a config are scored into the summary. `scripts/run_c_replication.sh` runs branches, labels and the report. The 312 branches of November are untouched, under `runs/c_style_interventions`.

## Next steps

1. **The paper** (ICML 2027: abstracts 14 January, papers 22 January 2027) is a complete draft in `paper/` and on Overleaf (2026-11-22): the body is one storyline in eight pages (the matrix, the reward-by-situation figure the advisor asked for, the cost figure, and who keeps the gain) with five generated figures and a transfer table over 29 settings; the full design and the full results of every experiment are Appendices E and F. Open: the advisor's and co-authors' read; the author block; the bibliography entries marked verify; the two visible TODOs in the appendix (example extractions and the human spot-check); appendix tables for the E3 condition arms and the benchmark cells. One finding to keep in view when revising: the relation between the room the default pair leaves and collaborating's gain holds among the 23 settings with the standard protocol and equal stakes (r = .81) and not over all 29 (r = .32), and the paper says so; it is descriptive, not a frozen prediction.
2. Human annotation: shelved on 2026-11-23 by the user's decision; nothing was sent to the annotators. The pack, the page and the analysis stay as built under `annotation/`, and the keys stay unpublished. Consequence for the paper: the judge model's style labels, the compliance checker and the extraction of the grounded instances are not checked by a person, which is to be stated as a limit. The extraction (Task C, 30 instances) is the one check that bears on a claim, and can be done alone if it is wanted later. The style labels for E2 base, E4, the grounded run and E3 are done (2026-11-21).
3. Hardening (2026-11-22): E1-R, E2-R and E5 are done (28,500 games, $14.68; 22 of 26 hypotheses confirmed, see above). The paper, the figures and the summary document for the advisor still carry the discovery sample's wording: rewrite the six claims listed above, redraw the condition map from E2-R, and give every number at instance level. For December, when the proxy budget resets ($186.58 of $200 used in November): the cross-model 2 x 2 on 40 to 60 further instances and a second pair of models (about $10 to $20), the full matrix on a stronger model (about $30), the grounded layer on claude-sonnet-5-5 (about $7). Decisions that are the user's: releasing the game records (184 MB) and a Together key for an open-weights model.
4. E6, the agent chooses its own strategy (2026-11-23, the advisor's request): done on gpt-6-luna (4,592 games, $2.80; none of the rules when it may choose none, the conceding rules when it must pick one, 5 points below the default agent). Follow-ups done the same day, all above: E7, the menu with what each rule earned (1,600 games, $1.12; four of four hypotheses confirmed); Deal or No Deal as a third external benchmark (1,600 games, $0.81); E8, the rules played by scripts (9,500 games, $0.49; six of eleven confirmed: the losers and the order of the pairs are in the rules, the ranking of competing, collaborating and compromising adopted alone is the model's); E9, the choice made after reasoning and on gpt-6.1-sol (1,680 games, $4.12; three of four confirmed: with reasoning the forced pick is the collaborating rule and no longer loses on gpt-6-luna, the free choice stays none, and gpt-6.1-sol picks the collaborating rule where it costs it 3 points). For the paper: every claim about a strategy is a claim about the model given that rule (E8); "made to pick, the agent takes the rules that lose" holds without reasoning only (E9); the transfer table and its count of settings do not include Deal or No Deal; sections for E6 to E9 are to be written. Open on the experiments' side: the menus with and without the evidence on the proxy's Claude models in December; the other 40 instances of E7 as a replication; a second cross-model pair, which gpt-6-luna against gpt-6.1-sol on the OpenAI key would give without waiting for the proxy (about $8 for the 840 games of the first pair's design); the ANAC domains, open for a decision on their licence. The advisor also asked for more varied data: the paper should list every layer already run (the generator's ten conditions and three skins, the grounded instances, CaSiNo, LLM-Deliberation, Deal or No Deal, four models, Overcooked).
5. Earlier CooperBench follow-ups (same-harness scoring of all pairs, the other models' runs, S2 trajectories) stay on the list behind the paper.
