# R23-K-T — FD-native profile verification, no procfs

New standalone static Linux x86-64 verifier of the frozen R23-A extracted profile. Use a previously verified extraction in a private directory:

```sh
./r23kt/verify-profile-fd 3<profile
```

Require exit 0, no output. Exact catalog, 31 files/seven directories. No procfs or shared library. Does not change published R23-B or its path ABI, nor integrate into lifecycle stages yet. See [ABI](ABI.md) for important stable-namespace limitations, especially name re-open versus procfs FD re-open. [Report](../research/R23-K-T.md) · [Cases](run/cases.csv) · [Timings](run/benchmark.csv).

Reproduce with `./r23kt/verify.sh` (requires permitted user/mount namespace and chroot for lab tests).
