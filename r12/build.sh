#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
r=../r11
cat "$r"/lib/*.api "$r"/app/resources.api delta.api "$r"/app/objects.z \
  "$r"/lib/{base,cpu,gpu}.z groups.z "$r"/lib/{io,plot}.z process.z sensors.z \
  "$r"/lib/{store,system}.z rows.z metrics.z resources.z "$r"/app/{style.z,ui.xml} | "$r/zero"
