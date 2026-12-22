#!/bin/bash
# Validate the exact reader used in both process paths, including the large-file fallback.
set -euo pipefail
cd "$(dirname "$0")"
d=$(mktemp -d ./fixture.XXXXXX)
trap 'rm -rf "$d"' EXIT
cat >"$d/test.z" <<'END'
:E 53 488B7E08 /.ER 4889C3 4889C2 BF01000000 BE@.Za 31C0 >.xx 4889DF >.fr 31C0 5B C3
:.Za "%s"00
END
cat ../r11/lib/base.api ../r11/app/report.api events.api ../r11/lib/base.z read.z "$d/test.z" | ../r11/zero >"$d/read"
chmod +x "$d/read"
for n in 0 1 2048 4094 4095 4096 16385; do
    head -c "$n" /dev/zero | tr '\0' 'Z' > "$d/input"
    "$d/read" "$d/input" | cmp - "$d/input"
done
"$d/read" "$d/absent" | cmp - /dev/null
echo 'Read path and fallback PASS for 7 lengths and missing path'
