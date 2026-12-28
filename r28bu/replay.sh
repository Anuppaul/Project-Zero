#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")/.."
[ "$#" -eq 2 ]
wheels=$(realpath "$1")
certifi=$(realpath "$2")
tmp=$(mktemp -d "$PWD/.r28bu-replay.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r28br/materialize.py "$tmp/source" "$wheels" "$certifi"
cmp r28br/materialized.json "$tmp/source/materialized.json"
site=$(find "$tmp/source/venv/lib" -type d -name site-packages -print -quit)
python3 -B r28bu/test.py "$site" "$tmp" "$tmp/observation.json"
if [ -f r28bu/observation.json ]; then cmp r28bu/observation.json "$tmp/observation.json"; else cat "$tmp/observation.json"; fi
