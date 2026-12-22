#!/usr/bin/env bash
# External regression tests only. Use in an isolated checkout on Linux x86-64.
set -euo pipefail
export LC_ALL=C
cd "$(dirname "$0")"
d=$(mktemp -d ./test.XXXXXX)
trap 'rm -rf "$d"' EXIT
sha256sum -c SHA256SUMS
basenc --base16 -d zero.hex | cmp - zero
./zero --contract | cmp - contract.txt
cat lib/*.api app/resources.api app/objects.z lib/*.z app/resources.z app/style.z app/ui.xml | ./zero | cmp - resources
cat lib/{base,system,cpu}.api app/report.api lib/{base,system,cpu,io}.z app/report.z| ./zero | cmp - report
echo 'SDK mirror, contract, GTK and CLI reconstruction PASS'
for s in ':E /.BA C3' ':E :.AA C3 :.AA 00' ':E $.ab' ':E &.AA' ':E /.x' ':E /.1y' ':E @.x1'; do
    rc=0
    printf %s "$s" >"$d/request"
    ./zero <"$d/request" >"$d/out" 2>"$d/err" || rc=$?
    [[ $rc == 2 && ! -s "$d/out" ]]
done
echo '7 invalid symbol requests rejected'
./report >"$d/metrics"
awk '/^cpu[0-9]+ / {print substr($1,4)}' /proc/stat | head -1024 >"$d/ids"
awk '/^CPU [0-9]+ / {print $2}' "$d/metrics" | cmp - "$d/ids"
awk '/^CPU / {v=$3; if(NR==1) v=$2; if(v+0>100 || v+0<0) exit 1}' "$d/metrics"
echo "CPU IDs and range PASS ($(wc -l <"$d/ids") processors)"
grep -q '^lo ' "$d/metrics"
echo 'Loopback interface present'
cat >"$d/test.z" <<'END'
:E 53 BF@.Sd /.SE 4889C2 BF01000000 BE@.fx 31C0 >.xx 31C0 5B C3
:.fx "%s"00
END
printf '84\n' >"$d/sensor3"
sed "s@/sys/class/drm/card%d/device/gpu_busy_percent@$d/sensor%d@" lib/sensors.z >"$d/sensors"
cat lib/base.api app/report.api lib/base.z "$d/sensors" "$d/test.z" | ./zero >"$d/sense"
chmod +x "$d/sense"
[[ $("$d/sense") == 84 ]]
rm "$d/sensor3"
[[ $("$d/sense") == Unavailable ]]
echo 'Sensor lookup fixture and missing-device fallback PASS'
