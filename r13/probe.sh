#!/bin/bash
# Test-only builds with direct timestamp calls. The production ELFs are untouched.
set -euo pipefail
cd "$(dirname "$0")"
r=../r11
p=../r12
d=$(mktemp -d ./probes.XXXXXX)
trap 'rm -rf "$d"' EXIT
for app in r12 r13; do
  if [[ $app == r12 ]]; then
    dir=$p
    api=("$r/app/objects.z")
    body=()
    layout="$r/app/ui.xml"
  else
    dir=.
    api=(lazy.api objects.z)
    sed 's/^:.Ls 4889DF >.lR/:.Ls 4889DF >.lR \/.Qw/;s/ >.lN 4889C3/ \/.Qt >.lN 4889C3/' lazy.z >"$d/lazy"
    body=("$d/lazy" pages.z)
    layout=ui.xml
  fi
  sed '1s/:E 53 /:E 53 \/.Qx /;2s@/.XK /.TK @/.XK /.Qy /.TK /.Qz @' "$dir/resources.z" >"$d/start"
  cat "$r"/lib/*.api "$r"/app/{resources,report}.api "$p"/delta.api "${api[@]}" \
    "$r"/lib/{base,cpu,gpu}.z "$p"/groups.z "$r"/lib/{io,plot}.z "$p"/{process,sensors}.z \
    "$r"/lib/{store,system}.z "$p"/{rows,metrics}.z "${body[@]}" probe.z "$d/start" "$r"/app/style.z "$layout" | "$r/zero" >"$d/$app"
  chmod +x "$d/$app"
done
python3 phases.py "$d"
