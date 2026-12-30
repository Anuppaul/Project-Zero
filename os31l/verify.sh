#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh os31k/verify.sh
python3 -B os31l/build_release.py "$work"
for f in RESIDENT-L.EFI deployment.img.gz install.img.gz update.img.gz rollback.img.gz; do
  cmp "$work/$f" "os31l/$f"
done
PYTHONPATH=os31l python3 -B - "$work" <<'PY'
import pathlib,sys,gzip
from release_oracle import audit_manager_pe,audit_esp
p=pathlib.Path(sys.argv[1])
payloads=(pathlib.Path('os31k/BOOTX64.EFI').read_bytes(),(p/'RESIDENT-L.EFI').read_bytes())
for name in ('deployment','install','update','rollback'):
 e=(p/(name+'.efi')).read_bytes()
 assert audit_manager_pe(e,payloads)==audit_esp(gzip.decompress((p/(name+'.img.gz')).read_bytes()),e,name=='deployment')
PY
python3 -B -u os31l/release_cpu_check.py
python3 -B -u os31l/manager_check.py
python3 -B -u os31l/qualification.py
python3 -B -u os31l/crash_check.py
python3 -B -u os31l/retry_check.py
