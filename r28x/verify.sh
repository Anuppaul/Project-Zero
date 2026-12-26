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
tmp=$(mktemp -d "$PWD/.r28x-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28x/SOURCE-SHA256SUMS
(cd r28x && sha256sum -c SHA256SUMS)
python3 -B r28x/test.py "$tmp/work" "$tmp/report"
python3 -B r28x/test_audit.py "$tmp/report"
for n in native.txt workflow.txt sinks.txt audit.txt expected-snapshots.csv inventory-summary.elf.json csv-profile.elf.json gate-audit.json; do cmp "r28x/$n" "$tmp/report/$n"; done
if [ "$prior" -eq 1 ]; then
 ./r28w/verify.sh > "$tmp/r28w-replay.txt"
 if grep -q '^Independent filesystem gate: BLOCKED$' "$tmp/r28w-replay.txt"; then
  cmp r28w/verify.txt "$tmp/r28w-replay.txt"
 else
  echo 'Prior external filesystem disposition changed; preserve separate authorized-host evidence.'
 fi
fi
echo 'R28-X native application workflow and evidence ledger reproduced; frozen release unchanged; DBES production NOT_ACCEPTED.'
if [ "$strict" -eq 1 ]; then exit 3; fi
