#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in commit|get|check|recover|snapshot) ;; *) exit 2;; esac
{ cat ../r21/lib/io.z; sed '/^:.dC /,$d' ../r21b/lib/store.z; cat lib/txn.z "app/$1.z"; } | ../r20b/zero-cli
