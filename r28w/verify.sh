#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
prior=1
strict=0
for arg do
 case "$arg" in
 --new-only) prior=0 ;;
 --require-local) strict=1 ;;
 *) echo "Unknown option: $arg" >&2; exit 1 ;;
 esac
done
tmp=$(mktemp -d "$PWD/.r28w-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28w/SOURCE-SHA256SUMS
(cd r28w && sha256sum -c SHA256SUMS)
python3 -B r28w/test.py "$tmp/work" "$tmp/report"
for n in author gui peer mouse-compatibility keyboard-compatibility transport deadline liveness export; do cmp "r28w/$n.txt" "$tmp/report/$n.txt"; done
set +e
python3 -B - "$tmp/report/local-gate.json" <<'PY'
import json,sys
g=json.load(open(sys.argv[1]));names=('actual_local_Xorg','filesystem_path_peer')
assert set(g)==set(names)|{'filesystem_gate_complete'}
for n in names:
 x=g[n];assert x['status'] in ('PASS','BLOCKED')
 if x['status']=='PASS':assert x['passing_groups']>0
 else:assert x['passing_groups']==0 and x['reason'].startswith('BLOCKED: AF_UNIX socket creation errno ')
assert g['filesystem_gate_complete']==all(g[n]['status']=='PASS' for n in names)
print('Independent filesystem gate:', 'PASS' if g['filesystem_gate_complete'] else 'BLOCKED')
sys.exit(0 if g['filesystem_gate_complete'] else 3)
PY
gate=$?
set -e
[ "$gate" -eq 0 ] || [ "$gate" -eq 3 ]
if [ "$prior" -eq 1 ]; then
 ./r28v/verify.sh > "$tmp/r28v-replay.txt"
 # In this lab the blocked prior result is byte-exact (a capable local host
 # may report PASS for previously blocked external checks).
 if [ "$gate" -eq 3 ]; then cmp r28v/verify.txt "$tmp/r28v-replay.txt"; fi
fi
echo 'R28-W bounded native explicit export sink and progress policy reproduced; frozen release unchanged; external production/physical/hosted gates open.'
if [ "$strict" -eq 1 ] && [ "$gate" -ne 0 ]; then exit 3; fi
