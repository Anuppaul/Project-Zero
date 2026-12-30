#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
sh os31l/verify.sh
python3 -B os31m/build_provision.py "$w"
for f in provision.img.gz claimed-target.img.gz; do
 cmp "$w/$f" "os31m/$f"
done
python3 -B -u os31m/oracle_check.py
python3 -B -u os31m/provision_cpu_check.py
python3 -B -u os31m/manager_check.py
python3 -B -u os31m/qualification.py
python3 -B -u os31m/crash_check.py
python3 -B -u os31m/subset_check.py
python3 -B -u os31m/io_failure_check.py
