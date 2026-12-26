#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH= cd -- "${1:-$(dirname "$here")}" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd "$root" && printf '%s\n' \
'6cebef8720686b2b95f59788b2ff8864f6a6a4ed3b5bc72c60bdbe36723d02cb  r26a/pz-sdk' \
'665f9e559db192c1518dd8aa666fa0ef0fae43b5f2cdb1c613bf9fe957462e1e  r25g/pz-core' \
'670cb1cd47fae8692a12eb2034bd73c2283728fd41be5d5e77e4b2bbc366ad9e  r24a/byte_layout.py' | sha256sum -c -)
cd "$here"
sha256sum -c SHA256SUMS
python3 build.py --root "$root" --out "$tmp"
for f in fixtures/*; do cmp "$f" "$tmp/${f##*/}"; done
python3 test.py --root "$root" --fixtures "$tmp" --report "$tmp/cases.csv"
cmp cases.csv "$tmp/cases.csv"
unshare -Urn python3 gui_test.py "$tmp/signal-panel" "$tmp/live.txt"
cmp live.txt "$tmp/live.txt"
test -s "$tmp/live.png"
