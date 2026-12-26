#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28l-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28l/SOURCE-SHA256SUMS
(cd r28l && sha256sum -c SHA256SUMS)
python3 -B r28l/layout.py "$tmp"
cmp r28l/dbes-control-run "$tmp/dbes-control-run"
cmp r28l/dbes-control-run.hex "$tmp/dbes-control-run.hex"
python3 -B r28l/test_artifact.py "$tmp/artifact-cases.csv"
cmp r28l/artifact-cases.csv "$tmp/artifact-cases.csv"
python3 -B r28l/test_dispatch.py "$tmp/integration-cases.csv"
cmp r28l/integration-cases.csv "$tmp/integration-cases.csv"
python3 -B r28l/test_security.py "$tmp/security-cases.csv"
cmp r28l/security-cases.csv "$tmp/security-cases.csv"
echo 'R28-L verified native control-plane dispatch reproduced; public lab only.'
