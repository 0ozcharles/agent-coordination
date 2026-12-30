#!/bin/zsh
# E10, the formal run of the 45 tasks (configs/commit_e10.json, frozen 2026-12-30): play every task config of
# configs/tasks_e10 in order, report each, make a second pass that replays any game that errored, then read all
# tasks together and score the hypotheses. Resumable: a game already on disk without an error is not replayed.
#
#     nohup scripts/run_e10.sh > /dev/null 2>&1 &      # WORKERS=8 by default; progress in runs/commit/e10/run.log
set -u
cd "$(dirname "$0")/.."
PY=experiments/m0/CooperBench/.venv/bin/python
WORKERS=${WORKERS:-8}
LOG=runs/commit/e10/run.log
mkdir -p runs/commit/e10
BASES=(interface_base responsibility_base scheduling_base)
PSPLIB=(scheduling_psplib_strength_02 scheduling_psplib_strength_05 scheduling_psplib_strength_07)
REST=($(ls configs/tasks_e10 | sed 's/\.json$//' | grep -v -E '^(interface|responsibility|scheduling)_base$' | grep -v psplib))
ORDER=($BASES $REST $PSPLIB)
echo "== $(date '+%F %T') E10 start: ${#ORDER} tasks, $WORKERS workers" | tee -a $LOG
for pass in 1 2; do
  for study in $ORDER; do
    echo "== $(date '+%F %T') pass $pass $study" | tee -a $LOG
    PYTHONPATH=src $PY -m agent_coordination.commit configs/tasks_e10/$study.json --execute --workers $WORKERS >> $LOG 2>&1
    PYTHONPATH=src $PY -m agent_coordination.commit configs/tasks_e10/$study.json --report >> $LOG 2>&1
  done
done
echo "== $(date '+%F %T') reading all tasks" | tee -a $LOG
PYTHONPATH=src $PY scripts/analysis/commit_tasks.py --e10 >> $LOG 2>&1
echo "== $(date '+%F %T') E10 done" | tee -a $LOG
