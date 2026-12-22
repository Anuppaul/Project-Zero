#!/usr/bin/env bash
# Emit CSV on stdout only after every profile has passed the shared suite.
set -euo pipefail
export LC_ALL=C
cd "$(dirname "$0")"
root=$(realpath ../..)
direct="$root/pz002/calculator"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT

gcc --version | sed -n '1p' >&2
ld --version | sed -n '1p' >&2
(cd "$root" && sha256sum -c SHA256SUMS) >&2
libs=(-l:libgtk-3.so.0 -l:libgdk-3.so.0 -l:libgobject-2.0.so.0 -l:libglib-2.0.so.0)
build() {
    local name=$1
    shift
    gcc -Wall -Wextra "$@" calculator.c -o "$tmp/$name" "${libs[@]}"
}
build standard -O2
build stripped -O2 -s
build small -Os -s
build compact -Oz -s -no-pie -fno-asynchronous-unwind-tables \
    -Wl,-z,noseparate-code,--build-id=none,-z,nosectionheader
# Older linkers can warn and silently ignore -z nosectionheader.
python3 - "$tmp/compact" <<'PY'
import sys
with open(sys.argv[1], "rb") as f:
    header = f.read(64)
if header[:6] != b"\x7fELF\x02\x01" or header[40:48] != bytes(8):
    sys.exit("Compact profile requires an ELF64 linker supporting -z nosectionheader")
PY

ref=$(stat -c %s "$direct")
echo 'profile,bytes,pz002_reduction_pct,sha256' > "$tmp/results.csv"
for name in direct standard stripped small compact; do
    file="$tmp/$name"
    if [[ $name == direct ]]; then file=$direct; fi
    echo "Testing $name" >&2
    python3 "$root/tests/pz002.py" "$file" 30 >&2
    size=$(stat -c %s "$file")
    pct=$(awk -v r="$ref" -v s="$size" 'BEGIN {printf "%.2f", 100*(s-r)/s}')
    hash=$(sha256sum "$file")
    printf '%s,%s,%s,%s\n' "$name" "$size" "$pct" "${hash%% *}" >> "$tmp/results.csv"
done
cat "$tmp/results.csv"
