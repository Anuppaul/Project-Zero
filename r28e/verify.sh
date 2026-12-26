#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -B install_layout.py deploy "$tmp/deploy"
cmp dbes-deploy-rc2 "$tmp/deploy"
python3 -B install_layout.py recovery "$tmp/recovery"
cmp dbes-recovery-rc2 "$tmp/recovery"
python3 -B transition_layout.py "$tmp/transition"
cmp dbes-transition "$tmp/transition"
python3 -B test_package.py "$tmp/package.csv"
cmp run/package-cases.csv "$tmp/package.csv"
python3 -B test_lifecycle.py "$tmp/lifecycle.csv"
cmp run/lifecycle-cases.csv "$tmp/lifecycle.csv"
python3 -B test_recovery.py "$tmp/recovery.csv"
cmp run/recovery-cases.csv "$tmp/recovery.csv"
