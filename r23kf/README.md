# R23-K-F native canonical USTAR reader

Direct literal x86-64 machine instructions, with existing pinned native SHA-256 reused. External Python is used only for constants/layout, fixtures, independent oracle, benchmark and validation. No compiler/assembler or shared runtime library.

From repository root:

```sh
./r23ke/gunzip-native < r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz > /tmp/pz-sdk.tar
./r23kf/ustar-native < /tmp/pz-sdk.tar
./r23kf/verify.sh
```

The example is a local frozen fixture, not a signature admission workflow. See [ABI](ABI.md), [plan](PLAN.md), [research](../research/R23-K-F.md), and `admission.py` for the real signed integration. No extraction occurs. Validation is exact for the pinned profile, not general USTAR.
