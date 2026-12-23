# R20-A · Streaming components

[Research](../research/R20-A.md) · [Byte ABI](ABI.md) · [Raw benchmark](run/samples.csv) · [Summary](run/summary.csv)

Two independently runnable Linux x86-64 programs composed from native byte fragments. CRC prints the standard IEEE CRC-32 in lowercase hexadecimal. Stats prints byte count, LF count and ASCII whitespace-delimited word count. Both accept stdin only, reject additional arguments, and return 1 on I/O or output failure. CRC is accidental-corruption detection and must not be used as a cryptographic integrity guarantee.

```sh
printf 123456789 | ./r20/crc
# cbf43926
printf 'a b\nc\n' | ./r20/stats
# 6 2 3
bash r20/verify.sh
```

Use Linux x86-64 with the R11 loader dependencies (glibc 2.34+, GTK 3, SQLite 3). No display is needed. The SDK is only needed to reproduce binaries, not run them.

```sh
bash r20/build.sh crc > /tmp/pz-crc
bash r20/build.sh stats > /tmp/pz-stats
chmod +x /tmp/pz-crc /tmp/pz-stats
```

The output destinations above must be fresh. Review native code before executing in an isolated environment.

Repeat the optional conventional C comparison with Python 3, a C compiler, GNU readelf and ldd. Use a fresh output directory. The C compiler is used exclusively for the comparison programs.

```sh
python3 r20/bench.py r20/local-run
python3 r20/summarize.py r20/local-run/samples.csv
```
