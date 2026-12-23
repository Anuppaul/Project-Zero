# R21-C2 · Standalone static transactional storage

[Research](../research/R21-C2.md) · [Original PZTV1 contract](../r21c/ABI.md) ·
[Run 1](run/summary.csv) · [Run 2](repeat/summary.csv)

Same five native commands and byte-identical data format as R21-C.
The executable is a standalone static syscall-only Linux x86-64 ELF
with an NX stack, no dynamic loader or shared-library dependency.
Requires SSE4.2 and the existing R21-C directory/stack constraints.

```sh
python3 r21c2/layout.py
bash r21c2/verify.sh
python3 r21c2/bench.py r21c2/local-run 48
python3 r21c2/bench.py r21c2/local-run summary
python3 r21c2/memory.py
```

The external Python layout tool parses literal byte directives, resolves
rel32 and writes ELF headers. It never selects or assembles instructions.
Only C comparison binaries are compiled. Original R21-C files remain frozen.

## VM power-cut gate — not executed here

A separate QEMU test on an authorized Debian/Ubuntu host is required.
After reviewing the scripts, install dependencies and use an existing
distribution kernel (the setup copies the kernel, never modifies boot settings):

```sh
bash r21c2/setup-vm.sh --install "$PWD/r21c2-vm-results"
```

Or use a supplied built-in-driver guest kernel:

```sh
python3 r21c2/powercut.py --kernel /path/to/kernel \
  --busybox /path/to/static-busybox --out /path/to/new-results
```

The optional --modules-version stages matching host virtio and ext4 module
dependencies in initramfs; it does not load modules into the host.
The previous R21-C QEMU runner is reused for disposable raw image creation,
checkpoint VM hard termination, reboot and native recovery assertions.
No external glibc is required in the guest now. The local prerequisite
attempt failed; setup has not been run on an actual Ubuntu host. A
QEMU hard-stop is not proof against electrical loss on physical drives.
