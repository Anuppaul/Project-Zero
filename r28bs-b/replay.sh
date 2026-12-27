#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
[ "$#" -eq 2 ]
wheels=$(realpath "$1")
certifi=$(realpath "$2")
tmp=$(mktemp -d "$PWD/.r28bs-b-replay.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r28br/materialize.py "$tmp/env" "$wheels" "$certifi"
cmp r28br/materialized.json "$tmp/env/materialized.json"
unshare -Urn python3 -I -B r28bs-b/claims_matrix.py baseline > "$tmp/baseline.json"
unshare -Urn "$tmp/env/venv/bin/python" -I -B r28bs-b/claims_matrix.py candidate > "$tmp/candidate.json"
cmp r28bs-b/baseline.json "$tmp/baseline.json"
cmp r28bs-b/candidate.json "$tmp/candidate.json"
echo '224 actual local synthetic cases replayed; no network query, production deployment or gate promotion.'
