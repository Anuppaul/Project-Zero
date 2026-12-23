# R22-C — versioned local protocol

Native Linux x86-64 applications, directly authored instruction bytes.
[Wire contract](ABI.md) · [Plan](PLAN.md) · [Report](../research/R22-C.md)

Verified path: trusted broker-provided connected Unix stream. Standalone
abstract listener/client is pending a host permitting AF_UNIX socket and
bind. No change to previous TCP executables. Run from repository root:

```sh
bash r22c/verify.sh
```

The optional abstract test returns 77 if socket creation is denied. On a
supported host run `python3 r22c/abstract_test.py` explicitly; do not
interpret a skip as a pass.

The broker integration is demonstrated by `paired()` in test.py. It creates
a socketpair, launches server and client with `--fd FD BROKER_PID`,
passes only the corresponding descriptor to each process, and closes the
broker copies. The optional PID pins the credential snapshot to the broker,
not the other child. Never accept untrusted descriptors as authorization.

Rebuild uses Python only for byte packing/relative displacement and ELF
headers: `python3 r22c/layout.py /tmp/r22c-reconstructed`. The binary, hex
and label map are compared by verify.sh. No compiler/assembler generates
the native executables. Python test/benchmark scripts are external
infrastructure; GCC is used solely for conventional comparison:

```sh
mkdir -p /tmp/r22c-c
for mode in client server; do
  flags=()
  [ "$mode" != server ] || flags=(-DSERVER)
  cc -O3 -march=native -s "${flags[@]}" r22c/baseline.c -o /tmp/r22c-c/dynamic-$mode
  cc -O3 -march=native -s -static "${flags[@]}" r22c/baseline.c -o /tmp/r22c-c/static-$mode
done
python3 r22c/test.py /tmp/r22c-c
python3 r22c/bench.py /tmp/r22c-bench 36
python3 r22c/bench.py /tmp/r22c-bench summary
```

Use a new output directory for each benchmark. Recorded results: run/ and
repeat/. Linux socket/clock APIs required, no native shared-library
dependency. C comparisons require libc/GCC, and static libc for static C.
