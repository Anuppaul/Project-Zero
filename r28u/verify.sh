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
tmp=$(mktemp -d "$PWD/.r28u-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28u/SOURCE-SHA256SUMS
(cd r28u && sha256sum -c SHA256SUMS)
python3 -B r28u/test.py "$tmp/work" "$tmp/report"
for n in author gui peer mouse-compatibility keyboard-compatibility transport; do cmp "r28u/$n.txt" "$tmp/report/$n.txt"; done
# Environment-specific local-gate statuses are checked without demanding that
# a capable external host reproduce this sandbox's blocked observation.
set +e
python3 -B - "$tmp/report/local-gate.json" <<'PY'
import json,sys
g=json.load(open(sys.argv[1]))
names=('actual_local_Xorg','filesystem_path_peer')
assert set(g)==set(names)|{'milestone_complete'}
for n in names:
 x=g[n];assert x['status'] in ('PASS','BLOCKED')
 if x['status']=='PASS':assert x['passing_groups']>0
 else:assert x['passing_groups']==0 and x['reason'].startswith('BLOCKED: AF_UNIX socket creation errno ')
assert g['milestone_complete']==all(g[n]['status']=='PASS' for n in names)
print('Actual filesystem local gate:', 'PASS' if g['milestone_complete'] else 'BLOCKED')
sys.exit(0 if g['milestone_complete'] else 3)
PY
gate=$?
set -e
[ "$gate" -eq 0 ] || [ "$gate" -eq 3 ]
if [ "$prior" -eq 1 ]; then
 ./r28t/verify.sh > "$tmp/r28t-replay.txt"
 cmp r28u/r28t-replay.txt "$tmp/r28t-replay.txt"
fi
echo 'R28-U supported transport admission reproduced; frozen release unchanged; production/physical/hosted gates open.'
if [ "$strict" -eq 1 ] && [ "$gate" -ne 0 ]; then exit 3; fi
