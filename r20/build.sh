#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case "$1" in
 crc) lib=crc ;;
 stats) lib=stats ;;
 abi) lib=stats ;;
 *) exit 2 ;;
esac
case "$1" in
 abi) cat lib/stream.z lib/crc.z lib/stats.z app/abi.z ;;
 *) { printf '+Pdprintf;\n'; cat lib/stream.z "lib/$lib.z" "app/$1.z"; } ;;
esac | ../r11/zero
