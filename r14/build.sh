#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
r=../r11
p=../r12
q=../r13
cat "$r"/lib/*.api "$r"/app/resources.api "$p"/delta.api "$q"/lazy.api events.api objects.z \
 "$r"/lib/base.z cpu.z "$r"/lib/gpu.z "$p"/groups.z "$r"/lib/{io,plot}.z process.z "$p"/sensors.z \
 "$r"/lib/{store,system}.z "$p"/{rows,metrics}.z lazy.z "$q"/pages.z read.z events.z resources.z "$r"/app/style.z ui.xml | "$r/zero"
