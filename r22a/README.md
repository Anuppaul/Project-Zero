# R22-A · Native loopback TCP digest

[ABI and protocol](ABI.md) · [Frozen plan](PLAN.md) · [Research](../research/R22-A.md)

Two original, static direct-byte ELF apps for Linux x86-64, sharing a
byte-identical 673-byte socket/span/digest component. The service listens
only on IPv4 127.0.0.1, handles one bounded request, and exits. Start the server and client as a coordinated local pair (the shell must
start the client within the one-second accept inactivity window). Example
using Bash and an unused port:

```sh
coproc PZ { ./r22a/server 49221; }
pz_pid=$PZ_PID
read -r status <&"${PZ[0]}"
if [ "$status" = READY ]; then
    printf hello | ./r22a/client 49221 | od -An -tx1
fi
wait "$pz_pid"
```

Expected response bytes: 00 00 00 05 a4 30 d8 46 80 aa bd 0b.
For reliable automated verification:

```sh
sh r22a/verify.sh
cd r22a
gcc -O3 -march=native -s baseline.c -o run/c-client
gcc -O3 -march=native -s -DSERVER baseline.c -o run/c-server
python3 test.py run/c-client run/c-server
python3 interop.py
python3 bench.py local-run
python3 client_memory.py
# Secondary comparison to remove dynamic-loader dependence
gcc -O3 -march=native -static -s baseline.c -o run/c-static-client
gcc -O3 -march=native -static -s -DSERVER baseline.c -o run/c-static-server
python3 test.py run/c-static-client run/c-static-server
python3 bench.py local-static --static
```

Use a disposable copy to rerun tools writing `run/` so the original raw
observations are not overwritten. Only the conventional C programs are
compiled. `layout.py` is external literal byte/relative displacement and
ELF packing tooling, not an assembler/compiler; `client.hex` and
`server.hex` are full exact binary images. `verify.sh` reconstructs in a
temporary directory, compares exact bytes/maps and runs independent tests.

FNV-1a is **not** cryptographic security. This service is an isolated
component experiment, not a production networking SDK or an OS service.
The one-second inactivity timeout is not a total deadline; local clients
are not authenticated. See [ABI](ABI.md) for limitations.
