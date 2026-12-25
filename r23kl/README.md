# R23-K-L · Explicit native generation-guarded stage quarantine
 
[ABI](ABI.md) · [Plan](PLAN.md) · [Research report](../research/R23-K-L.md)
 
Read-only verification plus a single explicit non-overwriting directory rename, preserving source inode and all bytes. A verified unreferenced stage is eligible only under the exact current generation and no ambiguity. Current, previous, receipt-referenced stages and all foreign namespace data remain protected. Never automatically delete/promote.
 
Use only on a disposable private parent after inspecting the ABI and independently determining the desired generation and candidate:
 
```sh
./r23kl/quarantine-native EXPECTED STAGE_BASENAME 3< /path/to/private-parent
./r23kl/quarantine-native inspect EXPECTED STAGE_BASENAME 3< /path/to/private-parent
```
 
Replace EXPECTED and STAGE_BASENAME with actual canonical values. Require exit 0 and full acknowledgement. Inspect is read-only observation, not recovery by retry. Reproduce:
 
```sh
./r23kl/verify.sh
tmp=$(mktemp -d)
python3 r23kl/build_baseline.py "$tmp"
python3 r23kl/bench.py "$tmp"
rm -r "$tmp"
```
 
Only C comparison binaries are compiled. Native code is literal machine bytes and frozen data, rebuilt and compared byte-for-byte. Benchmark fixture reset is external and isolated, never runtime behavior.
