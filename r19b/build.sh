#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
case ${1:-plain} in
  plain) event=r19b/events.z ;;
  probe|control)
    event=r19b/events.z
    if [[ $1 = control ]]; then event=r18/events.z; fi
    ;;
  *) exit 2 ;;
esac
{
cat r11/lib/*.api r11/app/resources.api r12/delta.api r13/lazy.api r16/{events,invalidation}.api
if [[ ${1:-plain} != plain ]]; then
  echo '+.Zngtk_tree_model_iter_n_children;'
  cat r11/app/report.api
fi
cat r14/objects.z r11/lib/base.z r14/cpu.z r11/lib/gpu.z r12/groups.z r11/lib/io.z r16/plot.z r14/process.z r12/sensors.z r11/lib/{store,system}.z r12/{rows,metrics}.z r14/lazy.z
if [[ ${1:-plain} = control ]]; then cat r13/pages.z; else sed -f r19b/layout.sed r13/pages.z; fi
cat r14/read.z
if [[ ${1:-plain} = plain ]]; then
  cat "$event" r16/invalidation.z; sed "s|:.LZ |:.LZ /.jC |" r16/resources.z 
else
  sed 's#/.Fy /.jC#/.Fy /.jC /.Zf#;s#/.Fy #/.Zb /.Fy #;s/:\.EF /:.EF 53 \/.Zk 5B /;s/\$\.Vo >\.eR/$.Vo >.eR \/.Zf/' "$event"
  cat r16/invalidation.z r14/probe.z r18/key.z r19/timing.z
  sed 's#:\.TK 53 #:.TK 53 /.Zd #;s/:\.Ts /:.Ts \/.Zs /;s/\/\.EP BB/\/.EP \/.Zt BB/;s/:\.Ep \/\.ES /:.Ep \/.ES \/.Zu /' r16/resources.z | if [[ $1 = control ]]; then cat; else sed "s|:.LZ |:.LZ /.jC |"; fi
fi
cat r11/app/style.z r14/ui.xml
} | r11/zero
