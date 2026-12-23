#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in commit|get|check|recover) ;; *) exit 2;; esac
cat ../r20/lib/crc.z ../r21/lib/{io,record}.z lib/pack.z attempt1/store.z "app/$1.z" | ../r20b/zero-cli
