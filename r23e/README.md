# R23-E · authenticated sealed release handoff

**Public lab signing key; not production admission.**

```sh
bash r23e/verify.sh
python3 r23e/test.py bench
```

Run from repository root. Test harness creates a trusted AF_UNIX socket pair and passes the record to the native producer. It receives the sealed FD, then runs the native consumer with that FD as stdin for each artifact. Native commands cannot be used as a simple pipe from producer to consumer: the producer sends SCM_RIGHTS ancillary data, not archive bytes. The independent Python test harness is the reference receiver; it is not required for either native executable.

The producer uses the unchanged R23-D Ed25519/SHA verifier after sealing; the consumer independently verifies the same immutable record before copying one selected artifact. No artifact is launched or installed. See [ABI](ABI.md), [plan](PLAN.md), [research](../research/R23-E.md), [evidence](run/).

Requirements: Linux x86-64, executable loader and libc (glibc LGPL), libsodium.so.23 (ISC), Unix socket pair and noexec memfd with six seals. Python cryptography is an external test oracle, not a native runtime dependency.
