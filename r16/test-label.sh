#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
{
    printf '+.Zastrcmp;\n'
    sed -n '/^:.iA /,/^:.iB /p' invalidation.z | head -n -1 | sed 's/>.lT/\/.jT/;s/>.lb/\/.jG/'
    cat label-fixture.z
} | ../r11/zero > "$tmp/check"
chmod +x "$tmp/check"
"$tmp/check"
echo 'PASS: 6 label cases (unchanged, changed, repeated, empty and nonempty text)'
