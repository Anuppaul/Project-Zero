#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
root=${1:-$(dirname "$here")}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$root"
root_abs=$(pwd)
printf '%s\n' \
'6cebef8720686b2b95f59788b2ff8864f6a6a4ed3b5bc72c60bdbe36723d02cb  r26a/pz-sdk' \
'665f9e559db192c1518dd8aa666fa0ef0fae43b5f2cdb1c613bf9fe957462e1e  r25g/pz-core' \
'670cb1cd47fae8692a12eb2034bd73c2283728fd41be5d5e77e4b2bbc366ad9e  r24a/byte_layout.py' \
'b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c  r26b/fixtures/services.pzc' | sha256sum -c -
cd "$here"
sha256sum -c SHA256SUMS
python3 build.py --root "$root_abs" --out "$tmp"
for name in utf8_count.bin utf8_count.hex text.pzc textcount.pzs textcount; do
    cmp "fixtures/$name" "$tmp/$name"
done
python3 test.py --root "$root_abs" --fixtures "$tmp" --report "$tmp/cases.csv"
cmp cases.csv "$tmp/cases.csv"
