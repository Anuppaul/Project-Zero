# R23-D · laboratory SDK release envelope

**Public test key only. Not production release authorization.**

From the repository root:

```sh
bash r23d/verify.sh
cat r23d/release.envelope r23a/profile.json \
    r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz \
    r23b/verify-profile r23c/launch-static | r23d/verify-release
python3 r23d/test.py bench
```

The verifier returns zero only for the exact authenticated 59,326-byte input record. The final command updates local benchmark CSV. Native verifier needs Linux x86-64, glibc loader/libc and libsodium.so.23 (ISC); Python and cryptography are external test/schema and signing-oracle tools only. Existing release artifacts remain frozen. The test-signing key is not a credential. See [ABI](ABI.md), [plan](PLAN.md), [report](../research/R23-D.md) and [raw evidence](run/).
