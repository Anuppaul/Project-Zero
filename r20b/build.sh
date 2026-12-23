#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case "$1" in
 crc|stats) { printf '+Pdprintf;\n'; cat ../r20/lib/stream.z "../r20/lib/$1.z" "../r20/app/$1.z"; } ;;
 abi) cat ../r20/lib/{stream,crc,stats}.z ../r20/app/abi.z ;;
 entry) cat entry.z ;;
 *) exit 2 ;;
esac | ./zero-cli
