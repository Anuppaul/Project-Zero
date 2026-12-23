# R21-A · Native framed binary records

[ABI and wire format](ABI.md) · [Research report](../research/R21-A.md)
· [Matched measurements](run/summary.csv)

Three CLI programs composed from the same direct-byte record component and
the original R20 CRC library. No source compiler or assembler creates the
native programs.

```sh
printf 'Project Zero\n' | ./r21/pack > /tmp/example.pzrf
./r21/verify < /tmp/example.pzrf
./r21/unpack < /tmp/example.pzrf
bash r21/verify.sh
```

Pack writes versioned, bounded, checksummed frames. Verify validates the
entire stream and exits 0 only on a valid terminal and EOF; it writes no
output. Unpack validates each frame before output; if a later frame fails,
previous verified prefix bytes may already have been written. Exit 1 is
reported for detected I/O or format failure; ordinary Linux SIGPIPE may
terminate a broken-pipe writer. None of these commands atomically replaces
a file or guarantees fsync durability. Use disposable output for unpack.

```sh
bash r21/build.sh pack > /tmp/pz-pack
chmod +x /tmp/pz-pack
python3 r21/bench.py r21/local-run
python3 r21/bench.py r21/local-run summary
```

The SDK produces executable bytes using literal machine records and
relocation. Linux syscalls are a current host adapter; libc remains a
NEEDED entry of the inherited loader although these apps import no libc
functions. The C compiler is used only for the conventional comparison.
