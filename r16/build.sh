#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
r=../r11
p=../r12
q=../r13
v=../r14
cat "$r"/lib/*.api "$r"/app/resources.api "$p"/delta.api "$q"/lazy.api events.api invalidation.api "$v"/objects.z \
 "$r"/lib/base.z "$v"/cpu.z "$r"/lib/gpu.z "$p"/groups.z "$r"/lib/io.z plot.z "$v"/process.z "$p"/sensors.z \
 "$r"/lib/{store,system}.z "$p"/{rows,metrics}.z "$v"/lazy.z "$q"/pages.z "$v"/read.z events.z invalidation.z resources.z "$r"/app/style.z "$v"/ui.xml | "$r"/zero
