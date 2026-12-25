# R24-A — Native AI authoring to a working application

[Contract](ABI.md) · [Frozen plan](PLAN.md) · [Application specification](app/SPEC.md) · [Research evidence](../research/R24-A.md)

The native Linux x86-64 receiver is **1,526 bytes**. It expands exact PZ-BGF/1 h/z/c records and checks basic ELF structure. It is not a compiler, does not assemble or interpret algorithms, and never executes the artifact. Output is exclusive and non-executable (0600). The optional Python host adapter only frames existing JSON records; it does not expand any bytes.

## Run the actual application

From the repository root (Linux x86-64):

    cd r24a
    sha256sum -c SHA256SUMS
    ./pz-decode /tmp/logcount-demo < app/logcount-v2.pzb
    sha256sum /tmp/logcount-demo app/logcount-v2
    chmod 700 /tmp/logcount-demo
    printf 'INFO start\nDEBUG check\nERROR stop\n' | /tmp/logcount-demo

Choose a free output pathname; an existing file is refused. Expected:

    info=1
    warn=0
    error=1
    debug=1
    other=0

Only grant execute permission and run software after independent inspection and in a suitable isolated environment. Basic ELF checks are not proof of safe behavior. JSON variant: python3 transport.py app/logcount-v2.json | ./pz-decode /tmp/logcount-json-demo.

The app v1 (806 B) and v2 (877 B) are emitted from newly authored literal instruction bytes and explicit layout fixups, represented by exact manifests; the saved executable is obtained through the native receiver. [Maintenance byte evidence](app/maintenance.json). No compiled C code or prebuilt application dictionary used in these native artifacts.

## Reproduce

Run ./verify.sh from this directory. Requires Linux x86-64, Python 3 (external test/layout/host adapter only), GCC (comparison only), unprivileged user/network namespace and chroot support, and the historical framework/bridge.py reference. Native execution and decoding require no shared libraries. Benchmark regeneration: python3 build_baseline.py /tmp/r24-c && python3 bench.py /tmp/r24-c. Timings are fresh process results, not universal performance. No provider token usage or external AI-client integration measurement.
