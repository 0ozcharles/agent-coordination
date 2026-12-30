# Development

## Everyday commands

These use only the Python 3.9+ standard library:

```bash
python3 scripts/project.py census                # failure causes in M0 runs
python3 scripts/project.py census --export       # re-export results/m0_runs.csv from local M0 data
python3 -m unittest discover -s tests            # tests do not run Docker or call model APIs
```

## Setup

You need Git, uv, Python 3.12, and Docker. CooperBench is pinned to this commit:

```bash
git clone https://github.com/cooperbench/CooperBench.git experiments/m0/CooperBench
git -C experiments/m0/CooperBench checkout 63b9d44d9f39a02fccf5bf0052db48a917a011fd
cd experiments/m0/CooperBench
uv sync --locked --python 3.12
```

Experiments run with `experiments/m0/CooperBench/.venv/bin/python`.

Put the API key in `.env` at the repository root (it is gitignored):

```text
OPENAI_API_KEY=...
```

Never put keys in configs, scripts, or commits.

## Running S1

1. Start Redis (coop agents use it to message each other):

   ```bash
   docker run -d --name cooperbench-redis -p 6379:6379 redis:7
   ```

2. Preview: shows the job count, how many are done, and the command. Nothing runs.

   ```bash
   python3 scripts/project.py s1 configs/s1_main.json
   ```

3. Run (calls a paid API). `--workers` sets parallelism; 4 is a good choice with 8 GB of Docker memory.

   ```bash
   python3 scripts/project.py s1 configs/s1_main.json --execute --workers 4
   ```

4. Re-tally results without running Docker:

   ```bash
   python3 scripts/project.py s1 configs/s1_main.json --report
   ```

Docker images (`akhatua/cooperbench-<repo>:task<id>`, 1–3 GB each) are pulled automatically on first use.

Results go to the config's `output` directory (`runs/` is gitignored): raw CooperBench logs, per-agent scores, and the aggregated `rows.csv` and `summary.json`. Finished jobs are skipped, so an interrupted run can simply be restarted. Jobs that failed because of API errors are retried.

After screening, build the main task list with the rule written in the screening config:

```bash
python3 scripts/project.py s1 configs/s1_screen.json --freeze configs/s1_main.json
```

If the computer sleeps during a long run, jobs hang. On macOS, wrap the command in `caffeinate -is` and keep the machine plugged in.

## Offline merge test

Re-merges the patch pairs of S1 coop runs whose `git merge` conflicted, then tests the result against both features. No agent is re-run. The `llm` method calls gpt-6-luna once per conflicted file, so a full set costs cents. `--set dev` (20 screening runs) is for checking the pipeline and the prompt. `--set test` (all 88 conflicted main-run runs) is run once.

```bash
python3 scripts/project.py merge configs/merge_test.json --set dev --execute --workers 4
python3 scripts/project.py merge configs/merge_test.json --set test --report
```

Each run directory under `runs/merge_test/<set>/` keeps the conflicted files with diff3 markers, the merged patch per method, the model's prompts and replies, and `merge.json` with test results.

## Running S2

S2 runs every arm in `configs/s2.json` on the S1 main tasks. Each arm is an S1-style config: setting, agent config, and git flag. Results go to `runs/s2/<arm>/`. After each coop run whose `git merge` conflicts, the runner re-merges the two patches with the merge test's frozen llm method and saves `merge.json` in the run directory. The report labels runs on the re-merged result and also prints CooperBench's official score.

```bash
python3 scripts/project.py s2 configs/s2.json                          # preview
python3 scripts/project.py s2 configs/s2.json --execute --workers 4    # run (paid API)
python3 scripts/project.py s2 configs/s2.json --report                 # re-tally, no Docker
```

The own-feature arm's prompt, `configs/agents/luna_mini_swe_own_feature.yaml`, is CooperBench's coop prompt with the "Your Situation" block and two submission notes changed. CooperBench only logs an agent config it cannot load and then falls back to its defaults, so the S2 runner checks every arm's config before starting.

## Offline check on the paper's runs

`configs/upstream_check.json` points at the coop and solo runs behind the CooperBench paper on Hugging Face, pinned to a dataset revision. Files are downloaded on first use and cached under `runs/upstream/published/`. Three sets:

- `calibration` re-tests a random sample of clean-merge pairs with our harness and compares with the recorded results.
- `remerge` re-merges every pair that conflicted and failed the paper's pipeline, with the merge test's llm method (cents).
- `own` tests each agent's patch alone on the same pairs.

```bash
python3 scripts/project.py upstream configs/upstream_check.json --set remerge                        # preview
python3 scripts/project.py upstream configs/upstream_check.json --set remerge --execute --workers 4  # Docker
python3 scripts/project.py upstream configs/upstream_check.json --report
```

The failure census (`configs/paper_census.json`) labels every failed GPT-5 and Claude pair. It reuses the upstream check's job directories and adds own-patch tests and a merged re-test for clean pairs. A full run takes a few hours with 4 workers. Pairs are split across workers in fixed shards, so the last worker can finish well after the others.

```bash
python3 scripts/project.py paper-census configs/paper_census.json                                       # preview
caffeinate -is python3 scripts/project.py paper-census configs/paper_census.json --execute --workers 4  # Docker
python3 scripts/test_watchdog.py runs/upstream/census/timeouts.log                                      # alongside, after the workers start
python3 scripts/project.py paper-census configs/paper_census.json --report
```

The re-scoring (`configs/paper_rescore.json`) downloads each pair's published merge report, re-scores every test log, and re-labels the census. It needs no Docker:

```bash
python3 scripts/project.py rescore configs/paper_rescore.json
```

The merged-patch check (`configs/paper_merge_check.json`) tests the paper's published naive-merge patches in our harness (Docker, about an hour with 4 workers):

```bash
caffeinate -is python3 scripts/project.py merge-check configs/paper_merge_check.json --execute --workers 4
python3 scripts/test_watchdog.py runs/upstream/merge_check/timeouts.log agent_coordination.merge_check   # alongside
python3 scripts/project.py merge-check configs/paper_merge_check.json --report
```

The merge audit (`configs/paper_merge_audit.json`) counts which agents' code each tested merged patch holds, and re-merges the failed "clean" pairs whose merge conflicts in our harness with the upstream check's llm method (Docker plus a few cents of API, about 2.5 hours with 4 workers). Its report also re-labels the census on our own merges:

```bash
caffeinate -is python3 scripts/project.py merge-audit configs/paper_merge_audit.json --execute --workers 4
python3 scripts/test_watchdog.py runs/upstream/merge_audit/timeouts.log agent_coordination.merge_audit   # alongside
python3 scripts/project.py merge-audit configs/paper_merge_audit.json --report
```

The sensitivity check (`configs/paper_sensitivity.json`) re-merges every failed pair whose real merge conflicts with git's union merge, and on 150 random pairs per model scores coop and solo in our harness (Docker, plus cents of API; about 8 hours with 4 workers):

```bash
caffeinate -is python3 scripts/project.py sensitivity configs/paper_sensitivity.json --execute --workers 4
python3 scripts/test_watchdog.py runs/upstream/sensitivity/timeouts.log agent_coordination.sensitivity   # alongside
python3 scripts/project.py sensitivity configs/paper_sensitivity.json --report
```

## Coordination conflict states

`configs/c_conflict_states.json` finds the first coordination conflict in every S1 and S2 coop run that has message logs: the first message after which both agents claim the same file, and the trajectory step at which each agent reaches it (the state a branch would resume from). A model labeler then reads only the messages and labels conflict types and each agent's handling style with [the codebook](C_CONFLICT_CODEBOOK.md). Building the state table needs no API; labeling costs well under a dollar for all sets.

```bash
python3 scripts/project.py conflict-states configs/c_conflict_states.json --set all --report              # state table and summary, no API
python3 scripts/project.py conflict-states configs/c_conflict_states.json --set library --execute --workers 8
python3 scripts/project.py conflict-states configs/c_conflict_states.json --set library --execute --repeat  # second labels for 40 runs
```

Sets: `dev` (S1 screening, where the codebook was revised), `library` (S1 main and the S2 baseline, default prompt), `conditions` (the two S2 interventions). A label is used only while the codebook text it was made with is unchanged, so editing the codebook makes every label stale until the set is labeled again. About 16% of runs have an agent whose trajectory was compacted into a summary; their messages are ordered by sender only and their conflict step is unknown.

## Branching from conflict states

`configs/c_branch_pilot.json` restarts library runs at their first conflict and continues them (`src/agent_coordination/branch.py`). The sender of the conflict message keeps its history up to the step that sent it. The receiver keeps its history up to just before it receives the message. Messages already sent but not yet received go back into the receiver's inbox. Each agent starts in a fresh container from the task image, so only runs whose agents wrote no file before the cut are eligible.

Before resuming, the runner checks that the prompt still renders as in the original run, apart from the host OS line CooperBench adds. It also holds both agents until both inboxes are filled. Needs Docker, Redis and the API key, like S1. Each branch costs well under a cent. Scoring is the same as in S2: CooperBench's merge, plus the llm re-merge when the merge conflicts.

```bash
python3 scripts/project.py branch configs/c_branch_pilot.json                                     # preview
caffeinate -is python3 scripts/project.py branch configs/c_branch_pilot.json --execute --workers 4
python3 scripts/project.py branch configs/c_branch_pilot.json --label --execute                   # label branches (cents)
python3 scripts/project.py branch configs/c_branch_pilot.json --report                            # no Docker or API
```

`configs/c_style_interventions.json` uses the same runner with several arms. Each arm's `instruction` is added as a user message just before each agent's first new model call, after the messages it receives at that step. `instruction_agent1` and `instruction_agent2` override it for one agent. Workers share one queue through `claims/` in the output directory; the CLI clears it before starting workers. With `score_agents: false` each agent's own patch is not tested during the run. Backfill those tests for chosen arms with Docker only:

```bash
caffeinate -is python3 scripts/project.py branch configs/c_style_interventions.json --execute --workers 6
python3 scripts/project.py branch configs/c_style_interventions.json --score-agents neutral,compromising --execute --workers 5
python3 scripts/project.py branch configs/c_style_interventions.json --label --execute
python3 scripts/project.py branch configs/c_style_interventions.json --report
```

**Replication with one-sided arms (frozen 2026-12-30).** `configs/c_style_replication.json` runs the same intervention on every eligible run of the library (`sample.per: run`, 263 states) with eleven arms: the six of November and five `<style>_alone` arms in which agent1 gets the style instruction and agent2 the neutral note. Rows carry `passed_f1` and `passed_f2` (each agent's own feature after the re-merge), every arm's statistics include the per-feature comparison with the control and a paired-difference interval, `stop_at` (local time) stops the workers from starting new branches, and the config's `hypotheses` are scored into `branch_summary.json`. `scripts/run_c_replication.sh` runs the branches, labels them and writes the report (`WORKERS=14` by default; log in `runs/c_style_replication/run.log`).

## ParallACT tasks

[ParallACT](https://github.com/rm206/ParallACT_data_and_code) (arXiv 2611.00314) gives two agents separate requests on one repository. In its contradictory instances the two requests change the same code in incompatible ways, and a reconciled implementation that satisfies both exists. Clone it at the pinned commit (`external/` is gitignored; the repository states no license, so its data is not copied into this one):

```bash
git clone https://github.com/rm206/ParallACT_data_and_code external/ParallACT
git -C external/ParallACT checkout c212deb174fbc8980212cc1bde5b3f047941f332
```

`src/agent_coordination/parallact.py` turns each instance into a two-feature CooperBench task (feature 1 is request A, feature 2 is request B) and runs CooperBench's coop agents on it, with CooperBench's coop prompt (or, with `"setting": "solo"`, one agent given both requests). The agents work in the instance's SWE-Bench Pro image (`jefzda/sweap-images`, about 2 GB each, linux/amd64, so Docker emulates it on Apple silicon); the repository at `/app` is reset to the base commit and linked to `/workspace/repo`. Scoring follows ParallACT's grader, loaded from the checkout: each agent's patch against its own request's tests, then a git merge of the two patches in the image (conflicted files resolved with the merge test's llm method) against the combined tests.

```bash
python3 scripts/project.py parallact configs/parallact_pilot.json --gold --execute --workers 4   # reference patches, Docker only
python3 scripts/project.py parallact configs/parallact_pilot.json --execute --workers 3          # coop runs (paid API)
python3 scripts/project.py parallact configs/parallact_pilot.json --report
python3 scripts/project.py parallact configs/parallact_solo.json --execute --workers 3            # one agent, both requests
```

A config can define `arms`. Every arm runs each sampled instance; an arm's `instruction` (after `instruction_prefix`) is given to both agents as a user message before their first model call, and `instruction_agent1` / `instruction_agent2` override it for one agent. Runs go to `<output>/<arm>/logs/`. `sample.instances` lists instance ids, `sample.exclude` leaves out the instances another config samples, and `extends` reuses another config in the same folder:

```bash
python3 scripts/project.py parallact configs/parallact_styles_dev.json --execute --workers 3     # 8 dev instances x 8 arms
python3 scripts/project.py parallact configs/parallact_styles.json                               # preview of the test set
```

Conflict points and style labels for these runs use the conflict-state module with its own config. A source there names its `dataset` folder (for the request titles) and sets `segments`, which rebuilds a compacted agent's message history from the snapshots in its full trajectory:

```bash
python3 scripts/project.py conflict-states configs/parallact_conflict_states.json --set pilot --report            # no API
python3 scripts/project.py conflict-states configs/parallact_conflict_states.json --set pilot --execute --workers 6
python3 scripts/project.py conflict-states configs/parallact_conflict_states.json --set pilot --execute --repeat
```

The reference check confirms, per instance, that the base commit fails the combined tests, each reference patch passes its own tests, the reconciled patch passes the combined tests, and a plain git merge of the two reference patches does not.

## Negotiation games

`src/agent_coordination/negotiation.py` runs [NegotiationArena](https://github.com/vinid/NegotiationArena)'s buy-sell game (MIT) with our style instructions: one player gets an instruction, the other the plain prompt, and every condition plays the same instances. The games need no Docker and cost about $0.001 each. Clone the arena at the pinned commit:

```bash
git clone https://github.com/vinid/NegotiationArena external/NegotiationArena
git -C external/NegotiationArena checkout c447fafd439a20b84cdedeb2f8a85c4fad764745
python3 scripts/project.py negotiation configs/negotiation_pilot.json                       # preview
python3 scripts/project.py negotiation configs/negotiation_pilot.json --execute --workers 8  # play (paid API)
python3 scripts/project.py negotiation configs/negotiation_pilot.json --label --workers 8    # style labels (paid API)
python3 scripts/project.py negotiation configs/negotiation_pilot.json --report               # no API
```

Each game's record (proposals, messages, payoffs, label) is under `runs/negotiation/<study>/games/<condition>/`; the arena's own logs are next to them. The style labeler uses `docs/N_NEGOTIATION_STYLE_CODEBOOK.md`, the negotiation counterpart of the coordination codebook. The arena's `agents` package imports the `anthropic` SDK unconditionally; the module stubs it when the package is missing, since only the litellm agent is used. The players get an explicit payoff line (price minus cost, or limit minus price); without it the seller opened at cost and the buyer accepted at once.

## Multi-issue bargaining

`src/agent_coordination/bargain.py` is our own environment for the strategy payoff study (design in the research plan): two agents agree on a design with K decisions and M options under private weights, generated from a seed with the conflict's opposition and asymmetry as knobs; payoffs, the Pareto frontier and the Nash point are computed exactly. A config lists `cells`, each assigning a strategy to Developer 1 and Developer 2 in a prompted or rule-based operationalization; rule compliance is checked from the moves. No Docker; about $0.001 to $0.003 per game.

```bash
python3 scripts/project.py bargain configs/bargain_dev.json                        # preview
python3 scripts/project.py bargain configs/bargain_dev.json --execute --workers 8   # play (paid API)
python3 scripts/project.py bargain configs/bargain_dev.json --label --workers 8     # style labels (paid API)
python3 scripts/project.py bargain configs/bargain_dev.json --report                # no API
```

Records are under `runs/bargain/<study>/games/<cell>/`; the labeler uses `docs/B_BARGAIN_STYLE_CODEBOOK.md`. gpt-6-luna rejects `temperature` when `reasoning_effort` is anything but `none`, so reasoning stays off in these games.

The environment's knobs live under `environment` in a config: `issues`, `options`, `moves`, `opposition`, `asymmetry`, `outside` (per seat), `stakes` (per seat, scales a side's points and outside option), `move_cost` (points per move that passes), `output_budget` (reply tokens per agent, after which it can only accept or walk), `visible_weights` and `protocol_note`. Rule texts take `{max}`, `{t60}`, `{t50}`, `{outside}` and `{outside10}`, filled on each agent's own scale. The studies: `configs/bargain_e1.json` is the 42-cell strategy matrix; `configs/bargain_e2.json` indexes ten condition configs that each move one knob from the E1 base. The condition map across them needs no API:

```bash
for c in configs/bargain_e2_*.json; do python3 scripts/project.py bargain $c --execute --workers 10; done
python3 scripts/project.py bargain configs/bargain_e2.json --map      # results/bargain_e2_map.{json,svg}
```

Two more layers change where an instance comes from or how it is shown, not the game. **Scenario skins** (`configs/bargain_skins.json`, selected by `environment.skin`) render a generated instance as a software design (`software_design`), a quarterly plan for two teams (`team_plan`) or a joint release plan (`release_plan`), with named decisions and options ("Storage layer: A (an in-process cache) = 23"); the default `abstract` rendering (Decision 1, Option A) is unchanged, and agents may name an option by its letter, "Option B", its name or "B (name)". **Grounded instances** (`configs/bargain_grounded.json`, read from `instances.path`): `src/agent_coordination/ground.py` takes ParallACT's contradictory pairs (two tickets that rewrite the same code incompatibly; `external/ParallACT`, see above) and asks gpt-6-luna, with low reasoning, for the two to four design decisions behind each conflict, three options per decision labeled with the option each ticket needs and a middle ground, and each side's importance; the reply is validated and converted (contested decisions rank the options in opposite orders, shared ones in the same order, importances normalized to 100, letters shuffled per instance), with the ticket context as an inline skin that tells each seat its own ticket and the other's. `data/bargain_grounded_instances.json` holds only that structure and the model's context paragraph, none of ParallACT's text: 85 instances from 11 repositories; 34 have two decisions, 47 three and 4 four (225 decisions, 152 of them contested); 30 instances are contested on every decision, the median share of contested decisions is 0.67. Extraction cost $0.07; it skips instances already extracted.

The collaborating rule has a clause for instances with a single contested decision (revised 2026-11-20; the earlier text is archived as `rules_round3` in `configs/bargain_dev.json`), and the compliance checker tests whichever clause applies (with one contested decision, accepting a partner's proposal that concedes it also counts). `configs/bargain_grounded_collab.json` and `configs/bargain_grounded_abstract_collab.json` replay the collaborating cells with it. The E4 skins study is `configs/bargain_e4.json` (an index for `--map`) with one playable config per skin, `configs/bargain_e4_{software_design,team_plan,release_plan}.json`, each E1's instances and rules under `environment.skin`. Option indices carry no order anywhere: the generator draws the rankings and the grounded layer shuffles the letters, so the middle option of a decision is `bargain.middle_option` (the option Developer 1 ranks second), which `middle_share` and the frontier's compromise benchmark use (fixed 2026-11-20; stored records were recomputed).

**Choosers.** A seat's strategy may be `choose`, `choose_kept`, `rechoose` (the menu is the five rule sets and the default agent's sentence) or `pick`, `pick_kept`, `repick` (the five rule sets only): the agent picks its own strategy once before the game, once with the pick left in its conversation, or before each of its moves. The wording of the question is in the config under `choice` (`once`, `again`, `once_forced`, `again_forced`, `kept`; `{prefix}` and `{menu}` are filled in), the options are lettered in an order fixed by the instances' seed, the instance, the seat and the move (`menu_order`), and a choice is asked in a conversation of its own. After a single choice the game is prompted exactly as in the cell where that rule is assigned. A record keeps `assigned` (the cell's strategies), `strategies` (what was played) and `choice` (every choice with its order, letter, reason, reply, tokens and cost); the tokens of a choice are not in the seat's game tokens. `configs/bargain_e6_*.json` are the selection study, indexed by `configs/bargain_selection.json` and analysed by `scripts/analysis/selection.py`. `choose_info` and `pick_info` are `choose` and `pick` with the menu's options each followed by `choice.evidence_line`, its `{points}` taken from `choice.evidence[seat][option]` (the wording keys gain `_info`); `configs/bargain_e7_*.json` are the informed-choice study, indexed by `configs/bargain_informed.json` and analysed by `python3 scripts/analysis/selection.py configs/bargain_informed.json results/bargain_informed.json`. `choose_reasoned` and `pick_reasoned` are `choose` and `pick` with the choice call made under `choice.reasoned` (`model_kwargs`, `max_tokens`, optionally `model`) in place of the config's: a choice made with reasoning switched on before a game played with the config's settings. `configs/bargain_e9_*.json` are the reasoned-choice study, indexed by `configs/bargain_reasoned.json` and analysed by `selection.py` with that spec. gpt-6.1-sol does not run without reasoning: `reasoning_effort: none` is refused as a raw field and not honoured in `model_kwargs`, through the proxy or on the OpenAI key.

**Scripted policies.** A seat's strategy may be `script_<rule>` or `script_<rule>_<variant>` (`src/agent_coordination/scripted.py`): its moves come from a program, no model is called for that seat, and the moves are checked with the rule's own checker. A script is given the instance, its seat, the moves so far and the move number, and uses only what an agent in its seat sees: its own scores and outside option and the other side's messages and proposals (a test replays every move with the other side's scores blanked). The conventions it follows where a rule leaves a choice open are in the module's docstring; the variants (`firm`, `keep`, `one`, `middle`, `quiet`) each change one of them. A game between two scripts costs nothing and its record has `models` set to `script`. `configs/bargain_e8.json` is the study, analysed by `scripts/analysis/scripted.py`, which reads E1-R's rows for the model's games on the same instances.

**Paired analyses.** The statistics files `results/bargain_*_paired.json` and `results/bargain_labels_summary.json` are written by the scripts in `scripts/analysis/` (one per study, listed in its README), run from the repository root; they read the game records under `runs/bargain/` and reproduce the committed files exactly.

**Model providers.** A config's `model` may carry a provider prefix, resolved by `agent_coordination/models.py`: none or `openai/` is OpenAI with `OPENAI_API_KEY`; `ai2s/<name>` is the University of Arizona AI Assistant (an OpenAI-compatible LiteLLM proxy; `AI2S_BASE_URL` and `AI2S_API_KEY` in `.env`; $200 a month; `curl $AI2S_BASE_URL/models -H "Authorization: Bearer $AI2S_API_KEY"` lists the names, among them `claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`, `gpt-6-luna`, `gpt-6.1-sol`); `together/<org>/<model>` is Together with `TOGETHER_API_KEY`. The cost of a call is the proxy's `x-litellm-response-cost` header when present, else litellm's price for the bare name. The proxy's Claude models accept no sampling parameters (temperature 1 only; `model_kwargs` must be `{}`), and `gpt-6.1-sol` rejects any temperature but 1 as well (the proxy treats its reasoning as active even with `reasoning_effort` none), so every proxy model runs at the default temperature. `bargain.call` and `merge.ask_model` route this way; litellm loads `.env` on import, so the keys need no exporting. A bargaining config may give the two seats different models: `seats` maps `p1` and `p2` to their own `model`, `model_kwargs` and `max_tokens` (anything not given falls back to the config's), every game record stores `models` per seat and the cost per seat under `usage`, and the rows carry `p1_model` and `p2_model`; `configs/bargain_e3_cross_*.json` play gpt-6-luna against claude-sonnet-5-5 this way.

**External benchmarks.** `agent_coordination/benchmarks.py` reduces two published negotiation benchmarks to the instance format (`python3 -m agent_coordination.benchmarks` writes `data/bargain_casino_instances.json` and `data/bargain_deliberation_instances.json`; no API calls). CaSiNo (CC BY 4.0) becomes the 36 ordered pairs of priority orders over food, water and firewood with the benchmark's points (5, 4, 3 a package; walk-away 5 of 36; four options per item, the number of packages to Camper 1); LLM-Deliberation (MIT; `external/LLM-Deliberation/games_descriptions`, fetched from the repository) becomes every pair of parties with a contested decision in its four games, with the parties' own score tables over the five issues (three to five options each), outside options 30 percent of each party's maximum and the original acceptance thresholds kept on the instance. Instances given as `weights` are built by `bargain.from_weights`, and the code takes a per-issue option count (`inst["options"]`, `bargain.n_opts`); `middle_share` is defined for three-option issues only. Studies: `configs/bargain_casino.json` (576 games) and `configs/bargain_deliberation.json` (912 games), 16 cells each. A third reduction, Deal or No Deal (`dond_instances`), reads the scenario contexts in `external/DealOrNoDeal/selfplay.txt` (`src/data/negotiate/selfplay.txt` of `facebookresearch/end-to-end-negotiator`, CC BY-NC 4.0), draws 80 with a fixed seed and writes `data/bargain_dond_instances.json`, each kind of item a decision over how many of it go to Person 1; the module leaves that file alone when the source file is absent. `configs/bargain_dond.json` plays the same 16 cells as the other two, and `scripts/analysis/benchmarks.py` covers all three.

**Paper.** The ICML 2027 draft lives in `paper/` (official style files from icml.cc; `main.tex`, `references.bib`). `main.tex` holds the preamble, the title block and one `\input` per section; the text is in `paper/sections/`, one file per section, numbered in the order of the paper (`00_abstract`, `01_introduction` to `09_reproducibility`, and the appendices as `A_prompts` to `G_additional_results`, the letters they carry in the paper). Each section file ends with a blank line, so that reading it leaves no stray space at the end of its last paragraph. Build locally with [tectonic](https://tectonic-typesetting.github.io) (`brew install tectonic`; `cd paper && tectonic main.tex` runs BibTeX and the reruns itself and writes `main.pdf`, which is gitignored); `brew install poppler` gives `pdftoppm` for rendering pages. `\tbd{}` is an inline red marker that is safe inside floats and the title block; `\todo[inline]{}` is for block notes (todonotes' margin notes are marginpars and get lost inside floats). The user's Overleaf project is on the free plan, so there is no git bridge: upload `paper/` as a zip (New Project, Upload Project) and replace `main.tex` and `references.bib` there after each change; edits made on Overleaf come back through Menu, Download Source. Figures: convert `results/*.svg` to PDF before including them (see `paper/figures/README.md`). The data figures and the transfer table are generated, not drawn: `python3 paper/figures/make_figures.py` reads `results/*_rows.csv` and `results/*.json` and writes `paper/figures/generated.tex` (one macro per figure: `\FigOverview`, `\FigMatrix`, `\FigReward`, `\FigCost`, `\FigGap`, and `\TransferRows`) and `paper/figures/settings.json` (the per-setting statistics and claim counts the text quotes); rerun it after any report is regenerated. The body is one storyline in eight pages; the full design and every experiment's full results are Appendices E and F. Overleaf (free plan, no git bridge) is synced from the pushed commit: with the project open in the app's browser, the editor's document is replaced by the file fetched from `raw.githubusercontent.com` at that commit and the SHA-1 compared.

```bash
python3 scripts/project.py bargain configs/bargain_grounded.json --ground --execute --workers 6   # extract (paid API)
python3 scripts/project.py bargain configs/bargain_grounded.json --execute --workers 8            # play E2-base's cells on them
```

## Talk-then-commit games

`src/agent_coordination/commit.py` holds three games for the conflict types other than requirement conflict (`game: interface`, `responsibility` or `scheduling` in the config): the agents exchange six messages, each with an optional stated plan that binds nothing, then commit separately and at the same time. Payoffs are exact, and so are the largest joint payoff and the frontier: interface and responsibility payoffs are sums over points or pieces, so the frontier is built unit by unit, and the scheduling frontier slot by slot; the tests compare both with every pair of commitments on small instances. Each config carries its own rule texts; the evaluation is the bargaining one (a strategy against the default pair on the same instances).

```bash
PYTHONPATH=src python3 -m agent_coordination.commit configs/scheduling_dev.json --execute --workers 8   # play the missing games (paid API)
PYTHONPATH=src python3 -m agent_coordination.commit configs/scheduling_dev.json --report                # rows, summary, the table
```

`--cells a,b` plays a subset of cells and `--limit n` the first n missing games. `configs/{interface,responsibility,scheduling}_dev.json` are pilots on development instances (seed 20261121); nothing here is frozen.

**Tasks.** A task is a game with one feature at one level. `configs/commit_tasks.json` lists the 45 tasks (15 interface, 14 responsibility, 13 scheduling, 3 on the PSPLIB instances by resource strength) with, per task, the environment keys it changes and any rule text of its own; nothing in it is frozen. Every task was piloted once on development instances (2026-12-02, gpt-6-luna, 5,952 games); no test instance has been played.

```bash
PYTHONPATH=src python3 scripts/make_commit_tasks.py            # configs/tasks/<group>_<task>_dev.json, one per task
PYTHONPATH=src python3 scripts/make_commit_tasks.py --check    # also builds every task's development instances and prompts (no model call)
PYTHONPATH=src python3 scripts/make_commit_tasks.py --export   # also writes the development instances as data (no model call)
```

**E10, the formal run (frozen 2026-12-30).** `configs/commit_e10.json` fixes, before any game, the instances (100 fresh a generated task from seed 20261230, the same seed in every task; the whole test split of the PSPLIB reduction), the unit of analysis, the tests and 21 hypotheses with the pilot's figures beside them. `scripts/make_commit_tasks.py --e10` writes the 45 configs to `configs/tasks_e10/<group>_<task>.json`, identical to the pilot configs except for the instances, names, folders and budget (`--e10 --check` builds their instances without a model call); `scripts/run_e10.sh` plays them in order with a replay pass for errors, and `scripts/analysis/commit_tasks.py --e10` reads them together and scores the hypotheses into `results/commit_tasks_e10.json`. Games go under `runs/commit/e10/<study>/games/` (gitignored), rows and summaries under `results/e10/`.

```bash
PYTHONPATH=src python3 scripts/make_commit_tasks.py --e10 --check   # configs/tasks_e10/, and every task's instances built (no model call)
nohup scripts/run_e10.sh > /dev/null 2>&1 &                        # all 45 tasks, 8 workers (WORKERS=n), log in runs/commit/e10/run.log
PYTHONPATH=src python3 scripts/analysis/commit_tasks.py --e10      # results/commit_tasks_e10.json with the hypotheses scored
```

To play a task's missing games and report it, then read all tasks together (the venv python has litellm):

```bash
PYTHONPATH=src experiments/m0/CooperBench/.venv/bin/python -m agent_coordination.commit configs/tasks/<study>.json --execute --workers 8
PYTHONPATH=src experiments/m0/CooperBench/.venv/bin/python -m agent_coordination.commit configs/tasks/<study>.json --report
PYTHONPATH=src python3 scripts/analysis/commit_tasks.py --seats --changes    # results/commit_tasks_pilot.json
```

Run the script after any edit of the list or of a base config: a test compares `configs/tasks/` with the list. `--export` writes `data/commit_tasks_dev_instances.json` (the 372 development instances of the 45 tasks, which are otherwise built from a seed when a study runs) and `data/commit_tasks_dev_examples.md` (the first instance of every task as the default agent reads it, for a person to read); a test compares the data file with what the configs build, so run it after any change to the generators too. No test instance is in either file. `--check` writes `results/commit_tasks_structure.json`. A task config has sixteen cells (the default pair, each rule as a pair, each rule alone in either seat), and the report gives a rule's effect in seat 2 under `seat2`. Environment keys beyond the generators' own: `talk` (messages), `message_cost` (points per turn in which an agent sends a message or states a plan), `stakes` `[s1, s2]` (each side's numbers multiplied by its stake), `fallback` `[f1, f2]` (the share a side still gets of what a failed unit would have paid it), `visible` (each side is shown the other's table); `instances.strength` keeps the PSPLIB records of one resource strength.

**Scheduling instances from PSPLIB.** The scheduling game's instances are generated from a seed, or read from `data/scheduling_psplib_instances.json` (`instances.path`, with `instances.split` set to `dev` or `test`). That file is a reduction of the single-mode j30 set of the project scheduling library [PSPLIB](https://www.om-db.wi.tum.de/psplib/) (Kolisch and Sprecher 1997): download "Single Mode Data Sets, j30, ZIP" from the library's download page to `external/psplib/j30.sm.zip` (459 KB, 480 files; `external/` is gitignored and the archive is not copied into this repository) and run `python3 -m agent_coordination.benchmarks`, which also rewrites the three bargaining benchmark files and leaves the PSPLIB file alone when the archive is absent. One project gives one instance: one of its four resources is the shared machine; six of the activities that use it are the tasks, three for each developer, with their requests as units; a task must run after another where the project's network puts it after that one, and a task whose predecessor did not run does not run; the two developers' activities are chosen so that none precedes one of the other's. Every task takes one slot and an activity's duration becomes its weight (its share of the working time of the developer's three activities). The capacity is set by ProGen's formula at the project's resource strength, K = Kmin + RS (Kmax - Kmin), over the six tasks; the project's own availability, sized for thirty activities, leaves six of them almost free of each other (with it, half the instances had under 5 points at stake between the two sides). RS is 0.2, 0.5 or 0.7; the 120 projects with RS = 1 have no resource conflict and are left out. Draws repeat with a fixed seed until the two sides' best schedules alone overload a slot. Result: 354 instances from 360 projects, 36 for development (the tenth project of each setting) and 318 for tests, about 106 at each level of resource strength, ordered so that the first n of a split hold the levels in equal numbers. `configs/scheduling_psplib_dev.json` is the pilot on development instances.

## Notes

- CooperBench's 600 s test timeout does not work with the Docker backend: `exec_run` runs inside a `with ThreadPoolExecutor` block, which waits for the command after the timeout. A test that loops forever hangs its worker. `scripts/test_watchdog.py` kills tests that run longer than 600 s and logs each kill; the feature then fails, as it would under the intended timeout.

- gpt-6-luna call parameters are in `configs/agents/luna_mini_swe.yaml` and match M0. `reasoning_effort` must be passed through `extra_body`; otherwise litellm drops it and the API rejects requests that include tools.
- CooperBench issue: when a coop agent finishes without opening a PR, it is told to keep going and submit, but the `exit` message left in its history makes the next API call fail. The S1 runner fixes that message before each request (`s1.api_messages`) without modifying CooperBench.
- CooperBench runs agent commands with `bash -lc`. The login shell resets PATH and drops Go and cargo in the go_chi and typst images, so agents there could not build or test. The S1 runner switches agents to `bash -c` (`s1.keep_image_path`); other images get the same environment either way. The fix applies from the S1 main run on; screening ran without it.
- Code in `experiments/m0/` is tied to completed batches; do not modify it. New code goes in `src/agent_coordination/`.

## Resuming M0 batches

M0 batches depend on local artifacts and Docker snapshots, so they can only be resumed on the original machine. By default the commands only print what they would do:

```bash
python3 scripts/project.py show early-roles
python3 scripts/project.py run early-roles
```

Add `--execute` to continue an interrupted batch. This runs only the unfinished parts and never adds new repeats. Add `--mode offline` to restore state and score without calling a model API.
