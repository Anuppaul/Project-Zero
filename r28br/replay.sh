#!/bin/sh
# Offline, actual candidate replay on the same historical host closure.
set -eu
cd "$(dirname "$0")/.."
[ "$#" -eq 2 ]
wheels=$(realpath "$1")
certifi=$(realpath "$2")
tmp=$(mktemp -d "$PWD/.r28br-replay.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r28br/materialize.py "$tmp/env" "$wheels" "$certifi"
cmp r28br/materialized.json "$tmp/env/materialized.json"
site=$(find "$tmp/env/venv/lib" -type d -name site-packages -print -quit)
python3 -B r28br/closure.py "$site" > "$tmp/closure.json"
cmp r28br/closure.json "$tmp/closure.json"
unshare -Urn python3 -I -B r28br/compatibility.py baseline > "$tmp/baseline.json"
unshare -Urn "$tmp/env/venv/bin/python" -I -B r28br/compatibility.py candidate > "$tmp/candidate.json"
cmp r28br/baseline-claims.json "$tmp/baseline.json"
cmp r28br/candidate-claims.json "$tmp/candidate.json"
python3 -B r28r/lab_setup.py "$tmp/fixture"
unshare -Urn node r28r/wire-client.mjs "$tmp/fixture" "$tmp/fixture/node-out" "$tmp/env/venv/bin/python" > "$tmp/wire.json"
python3 -B - "$tmp/wire.json" "$tmp/fixture" <<'PY'
import json,pathlib,sys
sys.path.insert(0,'r28r');import lab_setup
data=json.load(open(sys.argv[1]));recorded=json.load(open('r28br/wire-observation.json'))
assert data['results']==recorded['cases']
lab_setup.exact(pathlib.Path(sys.argv[2]))
print('63 actual isolated stdio cases and frozen native fixture reverified.')
PY
echo 'Actual isolated candidate replay passed; fresh OSV scan and production acceptance not performed.'
