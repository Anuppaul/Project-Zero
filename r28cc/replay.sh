#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")/.."
[ "$#" -eq 1 ]
output=$(realpath -m "$1")
[ ! -e "$output" ]
tmp=$(mktemp -d "$PWD/.r28cc-replay.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r28r/lab_setup.py "$tmp/fixture"
unshare -Urn python3 -B r28cc/test.py "$tmp/fixture" "$tmp/result.json"
python3 -B - "$tmp/fixture" <<'PY'
import sys,pathlib
sys.path.insert(0,'r28r')
import lab_setup
lab_setup.exact(pathlib.Path(sys.argv[1]))
PY
cp "$tmp/result.json" "$output"
