#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in pack|unpack|verify|abi) ;; *) exit 2;; esac
cat ../r20/lib/crc.z lib/io.z lib/record.z "app/$1.z" | ../r20b/zero-cli
