# R22-D1 · Kernel-clock optimization
[Research report](../research/R22-D1.md) · [Frozen plan](PLAN.md) · [ABI extension](ABI.md)

Same public R22-D context and four exact entry offsets. Directly authored native clock adapter optionally uses kernel vDSO CLOCK_MONOTONIC; unbound image or vDSO error uses direct syscall. The trusted reference loader binds the kernel address before sealing RX; no runtime mutable slot. Standalone native reader/writer remain unbound.

```sh
bash r22d1/verify.sh
cc -O3 -march=native -shared -fPIC r22d/baseline.c -o /tmp/r22d1-c.so
python3 r22d1/bench.py /tmp/r22d1-samples.csv /tmp/r22d1-c.so
```

C compilation is solely for conventional comparison; Python performs byte packing, rel32 fixups, ELF layout, loading and test orchestration. The component instructions are literal bytes from R22-D plus the new adapter. Use unbound image if binding is not supported. Bound result is not standalone loader performance; binding is outside timing.
