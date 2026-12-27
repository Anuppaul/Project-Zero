#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
prior=1
strict=0
source_file=
while [ "$#" -gt 0 ]; do
 case "$1" in
 --new-only) prior=0 ;;
 --require-external) strict=1 ;;
 --source-file) shift; [ "$#" -gt 0 ] || exit 1; source_file=$1 ;;
 *) echo "Unknown option" >&2; exit 1 ;;
 esac
 shift
done
tmp=$(mktemp -d "$PWD/.r28bm-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28bm/SOURCE-SHA256SUMS
(cd r28bm && sha256sum -c SHA256SUMS)
python3 -B r28bm/test.py "$tmp/tests.txt"
cmp r28bm/tests.txt "$tmp/tests.txt"
if [ -n "$source_file" ]; then
 python3 -B r28bm/dependency_review.py source "$source_file" > "$tmp/source.json"
 cmp r28bm/source-observation.json "$tmp/source.json"
fi
if [ "$prior" -eq 1 ]; then
 ./r28bl/verify.sh > "$tmp/prior.txt"
 cmp r28bl/verify.txt "$tmp/prior.txt"
fi
echo 'R28-BM: 7 dependency evidence groups; source observation only; wheel and authorization unverified; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
