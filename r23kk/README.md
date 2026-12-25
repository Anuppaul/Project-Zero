# R23-K-K · Native installation reconciliation and inventory
 
[ABI](ABI.md) · [Plan](PLAN.md) · [Research](../research/R23-K-K.md)
 
Static machine-byte authored Linux x86-64 inventory with independent exact frozen stage verification. No implicit promotion/deletion. For a disposable private parent:
 
```sh
./r23kk/inventory-native 3< /path/to/private-parent > inventory.bin
python3 r23kk/decode.py < inventory.bin
```
 
Require successful native exit before decoding. The report distinguishes observed current, previous, receipt-referenced, orphan and unresolved stages; each stage has independent integrity. See ABI for missing and ambiguous flags. Python only external human-view/layout/test tooling; the executable has no interpreter or shared runtime.
 
```sh
./r23kk/verify.sh
tmp=$(mktemp -d)
python3 r23kk/build_baseline.py "$tmp"
python3 r23kk/bench.py "$tmp"
rm -r "$tmp"
```
 
The GCC comparison builds C -O0 and -O3 only; not Project Zero runtime. Both use exact same pinned fixture and identical report ABI; raw results and dependency accounting retained. No physical power-loss or production release claim.
