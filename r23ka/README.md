# R23-K-A — Native staged activation
[Plan](PLAN.md) · [ABI](ABI.md) · [Research](../research/R23-K-A.md)

On Linux x86-64 with the frozen R23-F staged release and a private parent:
```sh
./r23ka/activate-native /absolute/private/parent activate 0 .pz-stage-<32-lowercase-hex-digits>
```
Use the actual stage basename returned by staging (do not enter the placeholder).
Later replacement supplies the current generation, not the next one.
Successful stdout is the exact committed canonical record. On refusal or uncertain acknowledgement inspect with the unchanged R23-G status/recover commands; do not blindly retry. Only activation is native here.

Reproduce: `./r23ka/verify.sh`, `python r23ka/bench.py`, `python r23ka/footprint.py`. Test uses disposable parent directories. Python is an external layout/fixture/measurement tool, not an instruction compiler or native runtime dependency. Test-only probes deliberately stop at transaction boundaries; never use them for routine activation. See [raw evidence](run/).
