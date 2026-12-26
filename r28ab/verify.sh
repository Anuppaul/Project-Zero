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
tmp=$(mktemp -d "$PWD/.r28ab-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28ab/SOURCE-SHA256SUMS
(cd r28ab && sha256sum -c SHA256SUMS)
python3 -B r28ab/test.py "$tmp"
unshare -Urn python3 -B r28ab/owner_test.py "$tmp"
for n in gate-audit.json audit-tests.txt owner-tests.txt; do cmp "r28ab/$n" "$tmp/$n"; done
if [ "$prior" -eq 1 ]; then
 ./r28aa/verify.sh > "$tmp/r28aa-replay.txt"
 if ! grep -q '^Prior external filesystem disposition changed;' "$tmp/r28aa-replay.txt"; then
  cmp r28aa/verify.txt "$tmp/r28aa-replay.txt"
 else
  echo 'Prior external filesystem disposition changed; preserve separate authorized-host evidence.'
 fi
fi
echo 'R28-AB 90 new audit/intake/bridge groups reproduced; DBES production NOT_ACCEPTED; external owner evidence required.'
if [ "$strict" -eq 1 ]; then exit 3; fi
