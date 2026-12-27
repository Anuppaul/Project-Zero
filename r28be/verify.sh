#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
prior=1
strict=0
for arg do
 case "$arg" in
 --new-only) prior=0 ;;
 --require-external) strict=1 ;;
 *) echo "Unknown option" >&2; exit 1 ;;
 esac
done
tmp=$(mktemp -d "$PWD/.r28be-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28be/SOURCE-SHA256SUMS
(cd r28be && sha256sum -c SHA256SUMS)
unshare -Urn python3 -B r28be/workflow.py "$tmp/workflow.txt"
cmp r28be/workflow.txt "$tmp/workflow.txt"
if [ "$prior" -eq 1 ]; then
 ./r28bd/verify.sh > "$tmp/prior.txt"
 cmp r28bd/verify.txt "$tmp/prior.txt"
fi
echo 'R28-BE: 16 actual private Xorg workflows, 32 native outcome chains; no external acceptance promotion.'
if [ "$strict" -eq 1 ]; then exit 3; fi
