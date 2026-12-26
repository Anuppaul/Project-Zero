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
tmp=$(mktemp -d "$PWD/.r28y-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28y/SOURCE-SHA256SUMS
(cd r28y && sha256sum -c SHA256SUMS)
python3 -B r28y/test.py "$tmp/work" "$tmp/report"
for n in native.txt supervisor.txt fault.txt xorg.txt summary-report.json profile-report.json; do cmp "r28y/$n" "$tmp/report/$n"; done
if [ "$prior" -eq 1 ]; then
 ./r28x/verify.sh > "$tmp/r28x-replay.txt"
 if ! grep -q '^Prior external filesystem disposition changed;' "$tmp/r28x-replay.txt"; then
  cmp r28x/verify.txt "$tmp/r28x-replay.txt"
 else
  echo 'Prior external filesystem disposition changed; preserve separate authorized-host evidence.'
 fi
fi
echo 'R28-Y sealed native workflow supervision reproduced; frozen release unchanged; DBES production NOT_ACCEPTED.'
if [ "$strict" -eq 1 ]; then exit 3; fi
