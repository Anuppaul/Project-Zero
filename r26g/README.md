# R26-G — Integrated native SDK 1.1.0-lab.1

Versioned Linux x86-64 developer kit (bounded laboratory release).
[Archive](dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz) ·
[Manifest](dist/manifest.json) · [Trusted hashes](dist/SHA256SUMS) ·
[Usage](KIT.md) · [Research report](../research/R26-G.md).

The kit includes frozen native Core/selector, 20-entry canonical catalog and
five legacy snapshots, ten independent application/test examples with
literal requests, exact R23-A static local storage/exchange tools, ABIs,
and license inventory. It does not replace DBES release candidates.

From repository root, use explicitly trusted pins from the committed
SHA256SUMS (not an untrusted archive):
Verification/extraction from repository root:
```sh
(cd r26g/dist && sha256sum -c SHA256SUMS)
archive=r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz
archive_pin=$(awk 'NR==1 {print $1}' r26g/dist/SHA256SUMS)
manifest_pin=$(awk 'NR==2 {print $1}' r26g/dist/SHA256SUMS)
# Choose a fresh directory in an exclusively controlled parent.
python3 r26g/verify_archive.py "$archive" --archive-sha "$archive_pin" \
  --manifest-sha "$manifest_pin" --out ./sdk-lab-verified
```
External archive verifier does not execute code. See KIT.md for native
build/inspect and separate authorization to execute examples. Python is
external layout/package/verification tooling only.

Full regression and deterministic rebuild from repository root:
```sh
sh r26g/verify.sh
```
Requires Linux x86-64, 4 KiB pages, SSE4.2, user/PID/mount/network namespaces
and chroot, Python 3, /proc visibility, seccomp errno filters, Xorg dummy
driver with fixed font and X11/XTest libraries for external live tests.
No compiler, assembler, new C benchmark or production signing. Physical,
hosted and production gates remain open.
