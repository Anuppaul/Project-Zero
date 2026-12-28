#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")/.."
[ "$#" -eq 2 ]
wheels=$(realpath "$1")
certifi=$(realpath "$2")
tmp=$(mktemp -d "$PWD/.r28bw-replay.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
python3 -B r28br/materialize.py "$tmp/source" "$wheels" "$certifi"
cmp r28br/materialized.json "$tmp/source/materialized.json"
site=$(find "$tmp/source/venv/lib" -type d -name site-packages -print -quit)
python3 -B r28bw/inventory.py "$site" "$tmp"
cmp r28bw/sbom.json "$tmp/sbom.json"
cmp r28bw/cyclonedx.json "$tmp/cyclonedx.json"
python3 -B r28bw/test.py "$site"
