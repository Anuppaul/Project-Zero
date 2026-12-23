# R22-B · Native absolute transaction deadline

[Research](../research/R22-B.md) · [Contract](ABI.md) · [Plan](PLAN.md)

Same R22-A wire protocol; monotonic one-second deadline for the complete
network exchange, rather than a renewed one-second inactivity timeout.

```text
client: stdin → deadline starts → connect → send → half-close → reply → EOF
server: listen → deadline starts → READY → accept → request → EOF → response
                         └──── all network I/O shares one budget ────┘
```

```sh
python3 r22b/layout.py
bash r22b/verify.sh
# only C comparison executables are compiled by the external benchmark:
python3 r22b/bench.py r22b/local-run 32
python3 r22b/bench.py r22b/local-run summary
```

Run native server `./r22b/server 12345` and client
`printf hello | ./r22b/client 12345 | xxd` in separate terminals. Local only.
Native application instructions are literal hex; Python performs byte packing
and relative relocations only. No compiler or assembler creates native apps.

The deadline tests can also compare the C binaries:
```sh
d=$(mktemp -d)
cc -O3 -march=native -s r22b/baseline.c -o "$d/dynamic-client"
cc -O3 -march=native -s -DSERVER r22b/baseline.c -o "$d/dynamic-server"
cc -O3 -march=native -s -static r22b/baseline.c -o "$d/static-client"
cc -O3 -march=native -s -static -DSERVER r22b/baseline.c -o "$d/static-server"
python3 r22b/test.py "$d"
```

[First benchmark](run/summary.csv) · [Repeat](repeat/summary.csv) ·
[Deadline cases](run/deadline.csv). No physical Ubuntu, production networking,
peer auth or OS acceptance is implied.
