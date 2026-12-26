#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
prior=1
strict=0
for arg do
 case "$arg" in
 --new-only) prior=0 ;;
 --require-production) strict=1 ;;
 *) echo "Unknown option: $arg" >&2; exit 1 ;;
 esac
done
tmp=$(mktemp -d "$PWD/.r28aa-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28aa/SOURCE-SHA256SUMS
(cd r28aa && sha256sum -c SHA256SUMS)
python3 -B r28aa/test.py "$tmp/work" "$tmp/report"
for n in native.txt publication.txt fault.txt xorg.txt summary-report.json profile-report.json summary-report.receipt profile-report.receipt inspect.txt; do cmp "r28aa/$n" "$tmp/report/$n"; done
if [ "$prior" -eq 1 ]; then
 ./r28z/verify.sh > "$tmp/r28z-replay.txt"
 if ! grep -q '^Prior external filesystem disposition changed;' "$tmp/r28z-replay.txt"; then
  cmp r28z/verify.txt "$tmp/r28z-replay.txt"
 else
  echo 'Prior external filesystem disposition changed; preserve separate authorized-host evidence.'
 fi
fi
echo 'R28-AA native atomic admission receipts and independent inspection reproduced; frozen release unchanged; DBES production NOT_ACCEPTED.'
if [ "$strict" -eq 1 ]; then exit 3; fi
