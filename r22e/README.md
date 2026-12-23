# R22-E · Independent native framed-data transfer
[Protocol](PROTOCOL.md) · [Frozen plan](PLAN.md) · [Research](../research/R22-E.md)

Two actual direct-machine-byte static ELF applications transfer arbitrary binary stdin (0..1 MiB) over a broker-provided connected Unix stream. Server emits validated exact payload to stdout, client emits binary receipt. Both embed identical R22-D2 bootstrap; no host dynamic linker or external user-space library required. Native optional b/f mode controls vDSO requirement/fallback. One process per connection. A broker or test harness owns socket establishment; no external listening service.

```sh
bash r22e/verify.sh
mkdir -p /tmp/r22e-c
for role in client server; do
  flags=()
  [ "$role" != client ] || flags=(-DCLIENT)
  cc -O3 -march=native -s "${flags[@]}" r22e/baseline.c -o /tmp/r22e-c/dynamic-$role
  cc -O3 -march=native -s -static "${flags[@]}" r22e/baseline.c -o /tmp/r22e-c/static-$role
done
python3 r22e/test.py /tmp/r22e-c
python3 r22e/bench.py /tmp/r22e-results /tmp/r22e-c
```

C compiler used only for conventional comparison executables. No compiler/assembler generated native instructions. Python packs literal bytes/rel32/ELF and runs external oracle/tests. Data bound, wire, failure and local I/O limitations in PROTOCOL.md. FNV receipt is noncryptographic. Test and benchmark data generated deterministically; no personal inputs. Not production software.
