#!/bin/zsh
# c_style_replication (configs/c_style_replication.json, frozen 2026-12-30): branch every eligible CooperBench
# conflict state into eleven arms, in draw order, until all are done or the config's stop_at; then label the
# finished branches with the conflict codebook and write the report (runs/c_style_replication/branch_summary.json,
# with the hypotheses scored). Resumable: a finished branch is not replayed.
#
#     nohup scripts/run_c_replication.sh > /dev/null 2>&1 &      # WORKERS=14 by default; log in runs/c_style_replication/run.log
set -u
cd "$(dirname "$0")/.."
WORKERS=${WORKERS:-14}
CFG=configs/c_style_replication.json
LOG=runs/c_style_replication/run.log
mkdir -p runs/c_style_replication
echo "== $(date '+%F %T') start: $WORKERS workers, stop_at $(python3 -c "import json;print(json.load(open('$CFG'))['stop_at'])")" | tee -a $LOG
python3 scripts/project.py branch $CFG --execute --workers $WORKERS >> $LOG 2>&1
echo "== $(date '+%F %T') branches ended (exit $?); labeling" | tee -a $LOG
python3 scripts/project.py branch $CFG --label --execute >> $LOG 2>&1
python3 scripts/project.py branch $CFG --report >> $LOG 2>&1
echo "== $(date '+%F %T') done" | tee -a $LOG
