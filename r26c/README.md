# R26-C — Native NoteMirror
A direct-binary SDK consumer copies an object between two separate persistent stores through the previously verified local network SDK. The 2,551-byte native application uses R26-B read_some, write_all, pread_some via unchanged native selector and three exact R23-A standalone tools. See [ABI](ABI.md), [report](../research/R26-C.md), [cases](run/cases.csv).

From repository root, build and verify with the retained trusted catalog pin:
```sh
PIN=b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c
r26a/pz-sdk "$PIN" < r26c/fixtures/mirror.pzs > /tmp/note-mirror
cmp /tmp/note-mirror r26c/fixtures/mirror.elf
r25g/pz-core inspect < /tmp/note-mirror
chmod +x /tmp/note-mirror
python3 r26c/provision.py /tmp/mirror-sdk
mkdir -m 700 /tmp/mirror-source /tmp/mirror-destination
```
Use a new dedicated directory for each store. For example, create a source value with the prior NoteVault frontend (SDK path is the bin directory):
```sh
r24c/app/notevault-v2 /tmp/mirror-sdk/bin /tmp/mirror-source put 1 42 'Mirror this note'
python3 -c 'import struct,sys;sys.stdout.buffer.write(struct.pack("<8sQQQ",b"PZMIRR01",1,1,42))' |
  /tmp/note-mirror /tmp/mirror-sdk/bin/store-get /tmp/mirror-sdk/bin/local-exchange /tmp/mirror-sdk/bin/store-commit /tmp/mirror-sdk/lib/network-sdk-v1.0.bin /tmp/mirror-source /tmp/mirror-destination > /tmp/mirror-receipt
r24c/app/notevault-v2 /tmp/mirror-sdk/bin /tmp/mirror-destination get 1 42
```
The Python commands are external provisioning/request packaging, not application runtime. Check every exit status; an error after the commit may still leave the destination generation published. See ABI for constraints. `sh r26c/verify.sh` reruns isolated no-library/no-procfs functional acceptance (Linux user/PID/mount namespaces, chroot, SSE4.2, Python for external tests). No C performance comparison.
