# R21-C · Versioned multi-object transactional storage

[Contract](ABI.md) · [Research](../research/R21-C.md) · [Raw benchmark](run/samples.csv) · [Power-cut status](run/powercut-status.txt)

Five direct-byte native apps: commit, get, snapshot, check, recover.

```text
transaction (generation, 1–15 object changes, CRC32C)
       │
 locked compare-and-swap + validate history
       │
 pending full image → fsync file → atomic rename → fsync directory
       │
 immutable snapshot [v1][v2]...[vN]
       ├─ get at version
       ├─ snapshot all objects/history
       └─ check/recover
```

Example (Python is just the external data fixture encoder):

```sh
mkdir /tmp/pz-version-example
python3 -c 'import sys;sys.path.insert(0,"r21c");from test import rec;sys.stdout.buffer.write(rec(1,{1:b"hello",2:b"world"}))' | ./r21c/commit /tmp/pz-version-example
python3 -c 'import sys,struct;sys.stdout.buffer.write(struct.pack("<QQ",1,2))' | ./r21c/get /tmp/pz-version-example
./r21c/check /tmp/pz-version-example
./r21c/recover /tmp/pz-version-example
bash r21c/verify.sh
```

Reproduce with `bash r21c/build.sh commit > /tmp/pz-commit`. Native instructions
are literal machine bytes; only the conventional C comparison is compiled.
The source label index is in labels.txt. R21-A and R21-B files are unchanged.

## Power loss

Native checkpoint SIGKILL, simulated syscall returns, and synthetic persisted
namespace recovery are verified locally; **not physical power loss**.
An opt-in QEMU runner creates its own temporary raw ext4 image and kills
the VM process at exact guest-native checkpoints. It never opens host
block devices. It requires a supplied x86-64 kernel with built-in guest
drivers (see powercut.py) and static BusyBox, QEMU, mkfs.ext4 and enough
disk/memory. Run from a trusted Linux x86-64 host:

```sh
python3 r21c/powercut.py --kernel /path/to/test-kernel \
  --busybox /path/to/static-busybox --out /path/to/new-results
```

The VM runner was not executed here (missing QEMU); its actual recovery
assertions are unverified until run. VM hard termination is not equivalent
to electrically removing power from a physical drive.

Benchmark with `python3 r21c/bench.py r21c/local-run` then
`python3 r21c/bench.py r21c/local-run summary`. Use a fresh output directory.
