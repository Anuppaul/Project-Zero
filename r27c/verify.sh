#!/bin/sh
# External tests only. A blocked physical/client gate is never a pass.
set -eu
cd "$(dirname "$0")/.."
mode=${1:-lab}
case "$mode" in lab|--require-thread) ;; *) echo "usage: $0 [--require-thread]" >&2; exit 2;; esac
tmp=$(mktemp -d "$PWD/.r27c-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
(cd r27c && sha256sum -c SHA256SUMS)
./r27b/verify.sh
python3 r26g/verify_archive.py r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz --archive-sha 0b8394461586c39d83f431b81268009c33bacd1f274c1e0f10ce3226968c021b --manifest-sha 181ce42d09a6874de9d49f8c0ea7725ffa568b10660a78b4063b7b4beab52035 --out "$tmp/kit"
node r27c/wire-client.mjs "$tmp/kit" "$tmp/node-output" "$(command -v python3)" > "$tmp/node.json"
python3 r27c/codex-client.py --kit "$tmp/kit" --work "$tmp/codex" --report "$tmp/codex.json"
python3 - "$tmp" "$mode" <<'PY'
from pathlib import Path
import json,sys
root=Path(sys.argv[1])
n=json.loads((root/'node.json').read_text())
c=json.loads((root/'codex.json').read_text())
old_n=json.loads(Path('r27c/node-evidence.json').read_text())
old_c=json.loads(Path('r27c/codex-evidence.json').read_text())
assert n['results']==old_n['results']
assert set(x['case'] for x in old_c['results']).issubset({x['case'] for x in c['results']})
assert all(x['status']=='PASS' for x in c['results'])
print(f"Node {len(n['results'])} groups PASS; Codex {len(c['results'])} groups PASS; thread {c['thread_acceptance']}")
if c['thread_acceptance']!='PASS':
 print('OPEN: actual Codex thread/tool calls. '+c['blocker'])
 if sys.argv[2]=='--require-thread':sys.exit(3)
print('OPEN: hosted model-generated workflow and physical Ubuntu desktop evidence are not certified by this test.')
PY
