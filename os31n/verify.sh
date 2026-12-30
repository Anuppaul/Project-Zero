#!/bin/sh
set -eu
unset PYTHONOPTIMIZE
cd "$(dirname "$0")/.."
python os31n/fixture_tool.py
python os31n/crypto_check.py
python os31n/native_sign_check.py
python os31n/sign_vm_check.py
python os31n/authority_cpu_check.py
python os31n/repro_check.py
python os31n/verify_n.py
python os31n/crash_n.py
