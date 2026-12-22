#!/usr/bin/env bash
# External verification only. Run against reviewed fixtures on Linux x86-64.
set -euo pipefail
cd "$(dirname "$0")"
export LC_ALL=C.UTF-8 G_DEBUG=fatal-warnings GSETTINGS_BACKEND=memory NO_AT_BRIDGE=1
tmp=$(mktemp -d ./verify.XXXXXX)
pid=
cleanup() { if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || :; fi; rm -rf "$tmp"; }
trap cleanup EXIT
sha256sum -c SHA256SUMS
tail -c 4096 zero-pack | cmp - zero.core
for f in zero.core zero-pack hello.pza count.pza ink.pza thermo.pza; do
  basenc --base16 -d <"$f.hex" | cmp - "$f"
done
./zero-pack --contract | grep 'Project Zero'
for f in hello count ink thermo; do
  ./zero-pack <"$f.pza" | cmp - "$f"
  ./zero-pack --hex <"$f.pza.hex" | cmp - "$f"
  tr A-F a-f <"$f.pza.hex" | ./zero-pack --hex | cmp - "$f"
  tail -c +4097 "$f" | cmp - "$f.pza"
  cmp -n 208 zero.core "$f"
  cmp -i 224:224 -n 3872 zero.core "$f"
  echo "$f raw, hex, payload and common core OK"
done
printf 'Hello, Zero!\n' | cmp - <(./hello)
[[ $(./count </dev/null) == '0 bytes  /  0 LF' ]]
[[ $(printf 'abc\nxyz'| ./count) == '7 bytes  /  1 LF' ]]
[[ $(printf 'é\n\0\n' | ./count) == '5 bytes  /  2 LF' ]]
[[ $({ head -c 150000 /dev/zero; printf '\n'; }| ./count) == '150001 bytes  /  1 LF' ]]
echo 'CLI output, empty, partial line, UTF-8/NUL and multi-read OK'
reject() {
  local rc=0
  ./zero-pack "$@" <"$tmp/in" >"$tmp/out" 2>"$tmp/error" || rc=$?
  [[ $rc == 2 && ! -s "$tmp/out" && -s "$tmp/error" ]]
}
change() {
  cp "$1.pza" "$tmp/in"
  printf '%b' "$3" | dd of="$tmp/in" bs=1 seek="$2" conv=notrunc status=none
}
head -c 31 count.pza >"$tmp/in"; reject
head -c 16777217 /dev/zero >"$tmp/in"; reject
for pair in '0 X' '4 X' '8 \x00' '12 X' '16 \xff\xff\xff\xff' '28 X' '79 X'; do
  change count $pair; reject
done
for pair in '8 \x00\x04' '12 \x00\x00' '20 \x00' '560 X' '564 \x00\x04' '4095 X'; do
  change ink $pair; reject
done
cp hello.pza "$tmp/in"; reject --unknown
for c in a z : / @; do
  { cat hello.pza.hex; printf %s "$c"; } >"$tmp/in"; reject --hex
done
echo '21 invalid pack requests rejected with status 2 and empty output'
startup_error() {
  local rc=0
  change "$1" "$2" "$3"
  ./zero-pack <"$tmp/in" >"$tmp/app"
  chmod +x "$tmp/app"
  timeout 8 "$tmp/app" 2>"$tmp/error" || rc=$?
  [[ $rc == 3 ]]
  grep -F "$4" "$tmp/error"
}
startup_error count 32 X 'Missing import'
DISPLAY= WAYLAND_DISPLAY= GDK_BACKEND=x11 startup_error ink 32 g 'No display'
if [[ ${1:-} != --gui ]]; then echo 'PASS (desktop checks omitted)'; exit 0; fi
startup_error ink 1024 X 'Bad UI layout'
startup_error ink 368 X 'Missing object'
startup_error ink 572 X 'Unknown signal'
start() {
  ./"$1" & pid=$!
  window=$(timeout 15 xdotool search --sync --onlyvisible --pid "$pid" --name "$2" | head -1)
  xdotool windowfocus "$window"
}
expect() {
  for i in {1..50}; do
    title=$(xdotool getwindowname "$window")
    if [[ $title == "$1" ]]; then echo "$title"; return; fi
    sleep .05
  done
  echo "Unexpected title $title" >&2
  exit 1
}
stop() { kill "$pid"; wait "$pid" || :; pid=; }
start ink 'Ink'
expect 'Ink   /   Characters  0    Lines  1'
xdotool mousemove --window "$window" 120 130 click 1 type 'Project Zero'
xdotool key Return
xdotool type 'One runtime, three native applications.'
expect 'Ink   /   Characters  52    Lines  2'
xdotool key ctrl+k
expect 'Ink   /   Characters  0    Lines  1'
stop
start thermo '°C'
expect '22.0 °C    /    71.6 °F'
xdotool key F1
expect '0.0 °C    /    32.0 °F'
xdotool key F3
expect '100.0 °C    /    212.0 °F'
xdotool key F2
expect '22.0 °C    /    71.6 °F'
xdotool key Home
expect '-40.0 °C    /    -40.0 °F'
stop
echo 'PASS including desktop'
