# R23-K-J · Native synchronized installation and activation
[Research report](../research/R23-K-J.md) · [ABI](ABI.md) · [Plan](PLAN.md)
 
The 79,772-byte static Linux x86-64 coordinator composes pinned KI (55,202 bytes), KD (16,253 bytes), and the KB canonical parser (604 bytes); all native runtime instructions are literal machine bytes. Existing signed lab-profile dependency chain remains unchanged. Python is external layout, test, and healthy comparison tooling only.
 
Run the complete verification:
```sh
./r23kj/verify.sh
```
Reproduce healthy timing separately: `python3 r23kj/bench.py`. The benchmark uses an external healthy-path comparator executing the same KI and KD; it is not a recovery implementation and does not claim equivalent hostile-path semantics. Test-only injected byte layouts are generated in temporary locations and never distributed as runtime.
 
Use a disposable private parent, authorized FD3, and the frozen lab release fixture from the test harness. The caller must retain stage and active acknowledgements, and use independent KD status to resolve uncertainty. Repeated installs must use the returned generation, not auto-increment guesses. See the ABI before operating on any non-disposable parent.
