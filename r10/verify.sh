#!/usr/bin/env bash
# External checks only. Use a disposable X11 display for --gui.
set -euo pipefail
cd "$(dirname "$0")"
export LC_ALL=C.UTF-8 G_DEBUG=fatal-warnings GSETTINGS_BACKEND=memory NO_AT_BRIDGE=1
d=$(mktemp -d ./checks.XXXXXX)
pid=
cleanup() { if [[ -n $pid ]]; then kill "$pid" 2>/dev/null || :; fi; rm -rf "$d"; }
trap cleanup EXIT
sha256sum -c SHA256SUMS
basenc --base16 -d zero-sdk.hex | cmp - zero-sdk
./zero-sdk --contract | cmp - contract.txt
for a in hello count tally; do
  ./zero-sdk <"$a.z" | cmp - "$a"
  tail -c +4097 "$a" | ../r9/zero-pack | cmp - "$a"
  echo "$a SDK and R9 pack parity OK"
done
cmp hello ../r9/hello
printf 'Hello, Zero!\n' | cmp - <(./hello)
for n in 0 1 65535 65536 65537 150000; do
  head -c "$n" /dev/zero >"$d/input"
  printf 'é\n\0\n' >>"$d/input"
  ./count <"$d/input" | cmp - <(../r9/count <"$d/input")
  [[ $(./count <"$d/input") == "$((n+5)) bytes  /  2 LF" ]]
done
echo 'Greeting and 6 UTF-8/binary stream comparisons OK'
printf ':E 53 /A 5B C3 :A 31C0 C3' | ./zero-sdk | tail -c 11 | cmp - <(printf '\x53\xe8\x02\0\0\0\x5b\xc3\x31\xc0\xc3')
sed 's/FF1425@P/>P/g;s/>P/FF1425@P/g;s/\$W/488B3C25@W/g' tally.z | ./zero-sdk | cmp - tally
sed 's/:E/:E 9090/' count.z | ./zero-sdk >"$d/moved"
chmod +x "$d/moved"
[[ $(printf 'foo\n' | "$d/moved") == '4 bytes  /  1 LF' ]]
echo 'Relative call, expanded forms and moved code OK'
bad=0
reject() {
  local rc=0
  ./zero-sdk "$@" >"$d/out" 2>"$d/err" || rc=$?
  [[ $rc == 2 && ! -s "$d/out" && -s "$d/err" ]]
  bad=$((bad+1))
}
for s in '' '31C0C3' ':E' ':E :E C3' ':E %X' ':E @X' ':E >X' ':E $X' ':E /X' ':E &0' ':E @' ':E Z1' ':E f' ':E "' '+P; :E C3' '+Aabcdef' '+Pputs; :E %P' '+Pputs; :E $P' '-Wwin; :E >W |x' '-Wwin; +Aputs; |x' '-Wwin; !XH1clicked; :H C3 |x' '-Wwin; !WH1clicked; |x' '-Wwin; !WHxclicked; :H C3 |x' '-Wwin; !WH0; :H C3 |x' ':E C3 +Pputs;' ':E C3 |x' '-Wwin; :E C3' '+P123456789012345678901234567890123456789012345678; :E C3'; do
  printf %s "$s" | cat >"$d/s"
  reject <"$d/s"
done
reject --bad </dev/null
reject --contract extra </dev/null
head -c 1048577 /dev/zero >"$d/large"
reject <"$d/large"
echo "$bad malformed requests rejected with status 2 and no ELF"
if [[ ${1:-} != --gui ]]; then echo 'PASS (GUI skipped)'; exit 0; fi
./tally & pid=$!
w=$(timeout 15 xdotool search --sync --onlyvisible --pid "$pid" --name Tally | head -1)
xdotool windowfocus "$w"
check() {
  for i in {1..50}; do
    if [[ $(xdotool getwindowname "$w") == "Tally   /   $1" ]]; then echo "Tally $1"; return; fi
    sleep .05
  done
  exit 1
}
check 000
xdotool key F1; check 000
xdotool key F2; check 001
xdotool key F3 F3; check 011
xdotool key F1; check 010
xdotool key --repeat 200 --delay 12 F3; check 999
xdotool key F4; check 000
echo 'PASS including GTK'
