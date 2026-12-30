#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
out=$1
mkdir -p "$out"
for task in historical_early fonts lines bidi widgets; do
    echo "Historical replay $task"
    timeout 120 /usr/bin/python3 -B "r30s/test_$task.py" r30r/expanded.pzc > "$out/$task.log"
    grep -E '^(PASS|Passed|[[:space:]]*"(checked_call_count|oracle_check_count|valid_calls|refusals|positive_calls)")' "$out/$task.log" | head -30
done
