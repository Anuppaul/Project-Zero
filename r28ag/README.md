# R28-AG — native receipt replay and source binding

Independent 5,125-byte native verifier for existing R28-AF v3 receipts.
It accepts an explicit receipt on stdin and CSV source on fd3, validates the
entire receipt using the exact shared v3 grammar and SHA-256 checks, validates
each fixed 21-byte CSV row, then recomputes the report's relevant metrics from
the supplied bytes. No external application is executed at native runtime.
Only on success does it output a fixed 128-byte replay record binding the exact
receipt digest, supplied CSV digest and exact report digest.

Example after checking the executable identity and providing actual local files:

```sh
./r28ag/fixtures/receipt-replay.elf 3<source.csv <report.receipt >replay.bin
```

The caller owns input/output authority, pacing, deadlines, EOF, and must
discard output on nonzero exit. The native verifier never opens a pathname.
It uses a 72 KiB stack frame (including 65,536 bytes of raw-source workspace),
no runtime interpreter or new native component. Source maximum 65,520 bytes.
Both streams must reach EOF. Borrowed flags are unchanged; nonblocking
EAGAIN is an I/O failure, not a spin.

Replay is **content binding**, not authenticated attestation. The data may have
been supplied or fabricated after receipt creation, and different CSVs can
have the same aggregate report. The proof differentiates these CSVs by their
digests but does not prove which was actually consumed by the original
publisher. The actual private Xorg tests independently capture native producer
stdout in one run and compare with receipts from separate matching runs;
they do not claim same-session capture. A hostile caller can fabricate the
unkeyed record. Existing publisher, inspector, producer, consumers, catalogs,
releases and external gate dispositions remain unchanged.

## Replay the lab tests

Run `./r28ag/verify.sh` from repo root. Requires existing private Xorg, native
MCP lab fixture, Python, chroot/user/network namespaces, and prior verifier
dependencies. `--new-only` skips prior replay; `--require-external` returns 3
because external acceptance remains blocked.
