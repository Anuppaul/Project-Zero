# R23-K-Q — native lifecycle kit staging and publication

Static Linux x86-64 machine-byte authored installer for the exact frozen KP laboratory release. No compiler, assembler, shell, interpreter, dynamic linker or external program required at runtime. The two embedded native executables are sealed before execution; Python is external layout/reproduction/testing only; C is comparison only.

Use an owned private parent (0700), opened as FD3. All paths are relative to that FD; stdin must reach EOF for stage.

```sh
mkdir -m 700 installation
./r23kq/kit-install-native stage 3<installation <r23kp/dist/project-zero-sdk-lifecycle-lab-1.0.0-linux-x86_64.tar.gz
./r23kq/kit-install-native inspect 3<installation
./r23kq/kit-install-native publish 3<installation
./r23kq/kit-install-native inspect 3<installation
```

See [ABI](ABI.md), [report](../research/R23-K-Q.md), [cases](run/cases.csv), and [benchmark](run/benchmark.csv). Reproduce with `./r23kq/verify.sh`. No automatic deletion, repair or promotion. Do not use a shared or attacker-controlled parent.
