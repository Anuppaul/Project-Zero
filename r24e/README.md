# CSV Profile — R24-E (bounded native Linux x86-64 application)

CSV Profile reads UTF-8 CSV on stdin, validates its defined dialect and
outputs compact JSON statistics. No arguments, no files created, no
runtime library or interpreter. The static native v2 executable is
2,724 bytes. Use the reviewed v2, not the intentionally defective v1
retained as research evidence.

```sh
printf 'item,qty\r\n"red,blue",2\n"",3\n' | ./r24e/fixtures/csv-profile-v2
```

The output is a one-line object with byte, row, field, empty-field,
quoted-field, minimum and maximum column counts, and number of rows
whose width differs from the first row. Empty input yields all zero.
Empty lines count as one empty field. There is no header inference,
numeric conversion or data modification.

Input is limited to 65,536 bytes, strict UTF-8, comma delimiters,
LF/CRLF separators (including mixtures), double-quoted fields and
doubled quote escaping. Quoted fields can include CR and LF. No bare
CR outside quotes, NUL, quotes in plain fields or spaces after closing
quotes. Final row separator optional. See [frozen contract](PLAN.md).

| Exit | Meaning |
| --- | --- |
| 0 | Success |
| 1 | Unexpected arguments |
| 2 | Input exceeds 65,536 bytes |
| 3 | I/O or resource acquisition failure |
| 4 | Invalid UTF-8 |
| 5 | Lifecycle/cleanup failure |
| 6 | Invalid CSV syntax |

No success output on error, except possible partial stdout on a
write failure. A blocked pipe or stdin source can block; the caller
owns deadlines. No header/schema inference, delimiter discovery,
arbitrary-length CSV, file mutation or physical desktop claim.

Reproduce from repository root with Python 3 and the observed optional
MCP SDK 1.29.0, Linux user namespace/chroot and seccomp support:

```sh
./r24e/verify.sh
python3 r24e/measure.py --exe r24e/fixtures/csv-profile-v2 --out ./r24e-local-measure
```

The first command checks all artifact hashes and byte-exact native
rebuild/maintenance, actual runtime tests and the frozen case matrix.
The second is an optional external native-only resource measurement,
not a C comparison. Runtime is standalone machine code, generated
from literal bytes and explicit relocations; Python is only external
layout/verification, MCP optional host transport.

[Research report](../research/R24-E.md) · [Case matrix](cases.csv) ·
[Raw timings](measurements.csv) · [Measurement summary](measurements.json).
