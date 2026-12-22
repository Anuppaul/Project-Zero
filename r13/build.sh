#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
r=../r11
p=../r12
cat "$r"/lib/*.api "$r"/app/resources.api "$p"/delta.api lazy.api objects.z \
 "$r"/lib/{base,cpu,gpu}.z "$p"/groups.z "$r"/lib/{io,plot}.z "$p"/{process,sensors}.z \
 "$r"/lib/{store,system}.z "$p"/{rows,metrics}.z lazy.z pages.z resources.z "$r"/app/style.z ui.xml | "$r/zero"
