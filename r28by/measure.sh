#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")/.."
[ "$#" -eq 3 ]
wheels=$(realpath "$1")
certifi=$(realpath "$2")
output=$(realpath -m "$3")
[ ! -e "$output" ]
tmp=$(mktemp -d "$PWD/.r28by-measure.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r28br/materialize.py "$tmp/source" "$wheels" "$certifi"
cmp r28br/materialized.json "$tmp/source/materialized.json"
site=$(find "$tmp/source/venv/lib" -type d -name site-packages -print -quit)
python3 -B r28bw/inventory.py "$site" "$tmp"
cmp r28bw/sbom.json "$tmp/sbom.json"
python3 -B r28r/lab_setup.py "$tmp/fixture"
# Native and optional paths run in the same isolated network namespace.
unshare -Urn python3 -B r28by/measure.py "$tmp/fixture" "$tmp/source/venv/bin/python" "$tmp/observation.json"
python3 -B - "$tmp/fixture" <<'PY'
import sys,pathlib
sys.path.insert(0,'r28r')
import lab_setup
lab_setup.exact(pathlib.Path(sys.argv[1]))
PY
python3 -B r28bw/inventory.py "$site" "$tmp"
cmp r28bw/sbom.json "$tmp/sbom.json"
cp "$tmp/observation.json" "$output"
