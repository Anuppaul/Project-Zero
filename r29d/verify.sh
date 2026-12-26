#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -B layout.py "$tmp"
cmp dbes-transition-keyring "$tmp/dbes-transition-keyring"
cmp dbes-transition-keyring.hex "$tmp/dbes-transition-keyring.hex"
python3 -B test_artifacts.py "$tmp/artifacts.csv"
cmp run/artifacts-cases.csv "$tmp/artifacts.csv"
python3 -B test_lifecycle.py "$tmp/lifecycle.csv"
cmp run/lifecycle-cases.csv "$tmp/lifecycle.csv"
python3 -B test_recovery.py "$tmp/recovery.csv"
cmp run/recovery-cases.csv "$tmp/recovery.csv"
