#!/bin/bash
# Native fixture replaces only the final queue_draw import with a counting stub.
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
{
  printf '+.iMmemcmp; +.mvmemmove;\n'
  sed -n '/^:.iG /,$p' invalidation.z | sed 's/>.cq/\/.jQ/'
  cat graph-fixture.z
} | ../r11/zero > "$tmp/check"
chmod +x "$tmp/check"
"$tmp/check"
echo 'PASS: 12 exact graph-cache cases, including initial growth, saturation, changed history, graph switch and explicit invalidation'
