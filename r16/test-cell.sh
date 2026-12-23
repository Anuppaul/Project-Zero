#!/bin/bash
# The exact native renderer body uses a mocked GTK model getter and text setter.
# The real libc snprintf/strcmp run. The stub checks bytes and setter call counts.
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
{
    printf '+.iSsnprintf; +.Zastrcmp;\n'
    sed -n '/^:.XC /,/^:.KY /p' resources.z | head -n -1 | sed 's/>.Wg/\/.jW/;s/>.go/\/.jG/'
    cat cell-fixture.z
} | ../r11/zero > "$tmp/check"
chmod +x "$tmp/check"
"$tmp/check"
echo 'PASS: 12 renderer cases (exact formatted bytes, cache hits, distinct renderers, signed value and full-table fallback)'
