# R28-AE receipt ABI v2

The strict producer retains v7 X11 fd3/cookie/CSV row format and admission
limits, with the following incompatible failure-policy change: any terminal
zero-byte or partial-export failure permanently disables further exports,
displays a restart warning, and returns 6 on normal close. No retry is possible
within a failed session. Normal successful/empty sessions still return 0;
other v7 exit statuses and cancellation semantics are preserved.

Publisher selectors, explicit fds, canonical timeout/name parsing, output
directory requirements, recovery policy and exit codes follow R28-AA/ABI.md.
Receipt length 129..640, little-endian fields and offsets are unchanged except:

| Field | v2 value |
|---|---|
| magic (0..7) | PZWRCP02 |
| version (8..11) | 2 |
| producer SHA-256 (32..63) | e82e0a5b663296f2a4ae889084765e245737ca9353e79f350ab758571d02dc57 |

Summary and profile consumer SHA-256 and report SHA-256 semantics are unchanged.
Both raw child wait statuses must be zero; a latched producer exit 6 leads to
publisher failure code 5 (or consumer failure 6 if a partial row causes the
consumer to fail first); no published receipt. Resync and inspector reject v1
and probe domains, and old v1 tools reject v2. The test-only probe domain
PZWRCT02 has a distinct test-only producer pin; it cannot be admitted by
inspect-v2, and is not a release artifact.

As with v1, successful integrity validation does not authenticate origin,
prove that all operator intentions were executed, prove physical witness, or
constitute production acceptance.
